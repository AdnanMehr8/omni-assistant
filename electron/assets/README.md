# OMNI App Icons

Place the following icon files in this directory before packaging:

- `icon.ico` — 256×256 Windows icon (multi-res ICO)
- `icon.icns` — 512×512 macOS icon (Apple ICNS)
- `icon.png` — 512×512 Linux icon (PNG)
- `tray.png` — 22×22 tray icon (PNG, 2x for HiDPI)

## Generate from SVG

The source vector icon is in `icon.svg`. Convert it using:

**Windows (ico):**
```
npx @aspect-build/ico-cli icon.svg icon.ico --sizes 16,24,32,48,64,128,256
```

**macOS (icns):**
```
npx icon-gen -i icon.svg -o . --icns
```

**Linux / tray (png):**
```
npx icon-gen -i icon.svg -o . --png --sizes 22,512
```

Or use any online converter — just make sure the output matches the filenames
above exactly.
