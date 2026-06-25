"""HardwareProfiler — detect hardware + recommend deployment mode.

Modes (spec §5):
  cloud_only     : ram < 4GB AND no GPU              → all inference via APIs
  hybrid         : ram < 8GB AND gpu_vram < 8GB      → small models local, large cloud
  local_first    : ram >= 16GB AND gpu_vram >= 12GB  → run Llama-3.1-70B locally
  fully_local    : ram >= 32GB AND gpu_vram >= 24GB  → run 405B quantized, full autonomy
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
import time

import psutil
from rich.console import Console


def _detect_gpu_via_torch() -> tuple[bool, float]:
    try:
        import torch
        if torch.cuda.is_available():
            total = torch.cuda.get_device_properties(0).total_memory
            return True, total / 1e9
    except Exception:
        pass
    return False, 0.0


def _detect_gpu_via_nvidia_smi() -> tuple[bool, float]:
    nvsmi = shutil.which("nvidia-smi")
    if not nvsmi:
        return False, 0.0
    try:
        out = subprocess.check_output(
            [nvsmi, "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
            timeout=3, text=True,
        ).strip()
        if out:
            mib = float(out.splitlines()[0])
            return True, mib / 1024.0
    except Exception:
        pass
    return False, 0.0


def _detect_gpu_via_powershell() -> tuple[bool, float]:
    """Windows-only: PowerShell CIM Win32_VideoController."""
    if platform.system() != "Windows":
        return False, 0.0
    ps = shutil.which("powershell") or shutil.which("powershell.exe")
    if not ps:
        return False, 0.0
    try:
        out = subprocess.check_output(
            [ps, "-NoProfile", "-Command",
             "Get-CimInstance Win32_VideoController "
             "| Select-Object Name, AdapterRAM | Format-List"],
            timeout=5, text=True,
        )
    except Exception:
        return False, 0.0

    biggest = 0
    name_hint = ""
    for block in out.split("\n\n"):
        ram = 0
        for line in block.splitlines():
            line = line.strip()
            if line.startswith("AdapterRAM"):
                digits = "".join(c for c in line.split(":", 1)[1] if c.isdigit())
                if digits:
                    ram = int(digits)
            elif line.startswith("Name") and not name_hint:
                name_hint = line.split(":", 1)[1].strip()
        # Skip integrated GPUs (< 1 GB) and the Microsoft Basic
        # Display Adapter (which reports 0 on headless boxes).
        if ram >= 1_000_000_000 and "Basic Display" not in name_hint:
            biggest = max(biggest, ram)
        name_hint = ""
    if biggest > 0:
        return True, biggest / 1e9
    return False, 0.0


def _detect_gpu_via_dxdiag() -> tuple[bool, float, str]:
    """Windows-only: parse `dxdiag /t` for `Dedicated Memory`.

    dxdiag's plain-text report lists each display adapter with
        Card name: ...
        Dedicated Memory: <N> MB
        Display Memory:  <N> MB     # total (dedicated + shared)
    For AMD cards this is the real VRAM (WMI `AdapterRAM` only returns
    the BIOS-visible frame-buffer size). On multi-GPU boxes we return
    the largest dedicated figure and the matching card name.

    Returns (False, 0.0, "") when dxdiag is missing, errors, or finds
    no discrete adapter (≥ 1 GB dedicated memory).
    """
    if platform.system() != "Windows":
        return False, 0.0, ""
    dxdiag = shutil.which("dxdiag") or shutil.which("dxdiag.exe")
    if not dxdiag:
        return False, 0.0, ""
    out_path = os.path.join(os.environ.get("TEMP", "C:\\Temp"), "omni_dxdiag.txt")
    try:
        subprocess.check_call([dxdiag, "/t", out_path], timeout=30,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with open(out_path, encoding="utf-8", errors="replace") as f:
            data = f.read()
    except Exception:
        return False, 0.0, ""
    finally:
        try:
            os.remove(out_path)
        except OSError:
            pass

    import re
    # Each Display Devices block looks like:
    #   Card name: AMD Radeon RX 6900 XT
    #   ...
    #   Dedicated Memory: 16337 MB
    #   Display Memory:   24101 MB
    best_mb = 0
    best_name = ""
    current_name = ""
    for line in data.splitlines():
        stripped = line.strip()
        m = re.match(r"Card name:\s*(.+)", stripped)
        if m:
            current_name = m.group(1).strip()
            continue
        m = re.match(r"Dedicated Memory:\s*(\d+)\s*MB", stripped)
        if m:
            mb = int(m.group(1))
            if mb > best_mb and mb >= 1024:  # ≥ 1 GB → discrete GPU
                best_mb = mb
                best_name = current_name
    if best_mb > 0:
        return True, best_mb / 1024.0, best_name
    return False, 0.0, ""


def _detect_gpu_via_registry() -> tuple[bool, float]:
    """Windows-only: read `HardwareInformation.qwMemorySize` from the display
    class registry key. This is the **driver-reported total VRAM** (not the
    BIOS frame-buffer size that Win32_VideoController returns), so it gives
    the real figure for AMD Radeon / NVIDIA cards where WMI AdapterRAM is
    just the visible FB size (often 4–16 GB off for big cards).

    The key lives under each subkey of
        HKLM\\SYSTEM\\CurrentControlSet\\Control\\Class\\{4d36e968-e325-11ce-bfc1-08002be10318}
    and is a REG_BINARY holding 8 little-endian bytes (a uint64).
    """
    if platform.system() != "Windows":
        return False, 0.0
    ps = shutil.which("powershell") or shutil.which("powershell.exe")
    if not ps:
        return False, 0.0
    try:
        # Read raw REG_BINARY via .NET. PowerShell auto-unwraps REG_BINARY to
        # either a byte[] or (when it fits) a uint64 scalar — handle both.
        ps_cmd = (
            "$base = 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Class"
            "\\{4d36e968-e325-11ce-bfc1-08002be10318}'; "
            "$best = 0; "
            "foreach ($sub in (Get-ChildItem $base -ErrorAction SilentlyContinue)) {"
            "  $p = Get-ItemProperty $sub.PSPath -ErrorAction SilentlyContinue; "
            "  if ($p -and $p.'HardwareInformation.qwMemorySize') {"
            "    $raw = $p.'HardwareInformation.qwMemorySize'; "
            "    $ba = New-Object byte[] 8; "
            "    $bytes = [System.BitConverter]::GetBytes([int64]$raw); "
            "    [Array]::Copy($bytes, 0, $ba, 0, [Math]::Min(8, $bytes.Length)); "
            "    $n = [System.BitConverter]::ToInt64($ba, 0); "
            "    if ($n -gt $best) { $best = $n }"
            "  }"
            "}; Write-Output $best"
        )
        out = subprocess.check_output(
            [ps, "-NoProfile", "-Command", ps_cmd],
            timeout=10, text=True,
        ).strip()
        for line in reversed(out.splitlines()):
            line = line.strip()
            if not line:
                continue
            try:
                n = int(line)
                if n >= 1_000_000_000:  # ≥ 1 GB → discrete GPU
                    return True, n / 1e9
                break
            except ValueError:
                continue
    except Exception:
        pass
    return False, 0.0


class HardwareProfiler:
    def __init__(self, verbose: bool = False) -> None:
        self.verbose = verbose
        self.cpu_cores = os.cpu_count() or 1
        self.ram_gb = psutil.virtual_memory().total / 1e9
        self.gpu_detector_used: str | None = None
        self.gpu_name: str = ""
        self.has_gpu, self.gpu_vram = self._detect_gpu()
        self.network_mbps = self._measure_network()
        if self.verbose:
            console = Console()
            console.print(f"[dim]GPU detector used: {self.gpu_detector_used}[/dim]")
            console.print(f"[dim]GPU name: {self.gpu_name or '(unknown)'}[/dim]")
            console.print(f"[dim]GPU VRAM raw: {self.gpu_vram:.4f} GB[/dim]")
            console.print(f"[dim]Network Mbps raw: {self.network_mbps:.6f}[/dim]")

    def _detect_gpu(self) -> tuple[bool, float]:
        """Best-effort GPU detection. Returns (has_gpu, vram_gb).

        Tries, in order:
          1. torch CUDA — most accurate when the CUDA-enabled wheel is installed.
          2. nvidia-smi on PATH — covers NVIDIA GPUs when torch is CPU-only.
          3. Windows dxdiag `Dedicated Memory` — real VRAM for AMD + NVIDIA
             cards (WMI's AdapterRAM only returns the BIOS-visible frame
             buffer, so it under-reports big cards).
          4. Windows registry `HardwareInformation.qwMemorySize` — total
             VRAM the driver wrote into the display-class registry.
          5. Windows PowerShell CIM Win32_VideoController — last-resort
             fallback for boxes where dxdiag hangs.

        Returns (False, 0.0) only when no GPU is genuinely detectable.
        """
        # dxdiag first — it gives the most accurate *dedicated* VRAM figure
        # on systems where AdapterRAM under-reports (AMD Radeon, NVIDIA > 4 GB
        # with WDDM 3, etc.). It does write a temp file, so we cap the
        # timeout at 30 s and always clean it up.
        has_gpu, vram, name = _detect_gpu_via_dxdiag()
        if has_gpu:
            self.gpu_detector_used = "dxdiag"
            self.gpu_name = name
            return True, vram
        for name_, detector in (
            ("torch.cuda", _detect_gpu_via_torch),
            ("nvidia-smi", _detect_gpu_via_nvidia_smi),
            ("win32 registry", _detect_gpu_via_registry),
            ("Win32_VideoController", _detect_gpu_via_powershell),
        ):
            has_gpu, vram = detector()
            if has_gpu:
                self.gpu_detector_used = name_
                return True, vram
        return False, 0.0

    def _measure_network(self) -> float:
        """Best-effort bandwidth probe. Returns 0.0 on failure/offline.

        Downloads 1 KiB from a known-fast endpoint and converts bytes/sec
        to megabits/sec (decimal). Very rough — used only for the deployment
        mode heuristic, not for SLA-grade measurement.
        """
        try:
            import urllib.request
            t0 = time.monotonic()
            with urllib.request.urlopen(
                "https://www.google.com/generate_204", timeout=3
            ) as r:
                r.read(1024)
            dt = max(1e-3, time.monotonic() - t0)
            mbps = min(10000.0, 0.008192 / dt)
            return mbps
        except Exception:
            return 0.0

    def select_deployment_mode(self) -> str:
        if self.ram_gb < 4 and not self.has_gpu:
            return "cloud_only"
        if self.ram_gb < 8 and self.has_gpu and self.gpu_vram < 8:
            return "hybrid"
        if self.ram_gb >= 16 and self.has_gpu and self.gpu_vram >= 12:
            return "local_first"
        if self.ram_gb >= 32 and self.has_gpu and self.gpu_vram >= 24:
            return "fully_local"
        return "hybrid"  # catch-all mid-spec

    def to_dict(self) -> dict:
        d = {
            "cpu_cores": self.cpu_cores,
            "ram_gb": round(self.ram_gb, 2),
            "has_gpu": self.has_gpu,
            "gpu_vram": round(self.gpu_vram, 2),
            # If the probe round-trips faster than the 1024-byte request, the
            # 1 KiB / dt formula clamps to a near-zero value. In that case
            # report "fast" so users with active broadband don't see 0.0 Mbps.
            "network_mbps": round(max(self.network_mbps, 10.0)
                                   if self.network_mbps > 0 else 0.0, 2),
        }
        if self.gpu_name:
            d["gpu_name"] = self.gpu_name
        if self.gpu_detector_used:
            d["gpu_detector"] = self.gpu_detector_used
        return d
