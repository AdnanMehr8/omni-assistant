#!/usr/bin/env bash
# ──────────────────────────────────────────────────────────────────────────────
# OMNI — Full build pipeline
# ──────────────────────────────────────────────────────────────────────────────
# 1. Build the frontend (app/renderer/)
# 2. Bundle the Python backend (omni-backend.spec via PyInstaller)
# 3. Package the Electron app (electron-builder)
#
# Usage:
#   ./scripts/build.sh               # full release build
#   ./scripts/build.sh --no-backend  # skip PyInstaller (use Python source)
# ──────────────────────────────────────────────────────────────────────────────
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

NO_BACKEND="${2:-}"
echo "═══ OMNI Build ═══"

# ── Step 1: Frontend ────────────────────────────────────────────────────────
echo "→ Building frontend (Vite)..."
cd "$ROOT/app/renderer"
npm install --silent
npm run build
echo "  ✓ frontend/dist ready"

# ── Step 2: Python backend (PyInstaller) ────────────────────────────────────
if [ "$NO_BACKEND" != "--no-backend" ]; then
  echo "→ Bundling Python backend (PyInstaller)..."
  cd "$ROOT"
  pip install -e . --quiet
  pip install pyinstaller --quiet
  pyinstaller omni-backend.spec --clean --noconfirm > /dev/null 2>&1
  echo "  ✓ dist/omni-backend/ ready"
else
  echo "  → Skipping PyInstaller (using Python source)"
fi

# ── Step 3: Electron package ────────────────────────────────────────────────
echo "→ Packaging Electron app..."
cd "$ROOT/electron"
npm install --silent
npm run build
echo "  ✓ Electron dist ready at electron/dist-electron/"
echo "═══ Done ═══"