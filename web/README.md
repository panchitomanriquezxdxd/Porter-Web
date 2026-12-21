# FNF Porter Web

Browser version of FNF Porter (Psych Engine → Base Game). The original Python converter runs unchanged-in-spirit inside the page via [Pyodide](https://pyodide.org); no server, nothing is uploaded.

## Use it
Serve this folder with any static server and open it:

    cd web && python3 -m http.server 8000   # then http://localhost:8000

Drop a Psych Engine mod folder (or .zip), choose what to convert, press Convert and download the zip. Unzip it into the base game's `mods` folder.

It is also deployable as-is on GitHub Pages (see `.github/workflows/pages.yml`).

## What changed from the desktop app
- `py/main.py`, `py/src/*`: same converter. Removed the PyQt window, file logging and threads. `web_bridge.py` is the entry point the page calls.
- Vocal Split: `VocalSplit.py` now only computes *when* each side sings; the audio is cut in the browser by ffmpeg.wasm (downloaded from a CDN only when needed). It is on by default again, since it no longer needs a local ffmpeg.
- `StageLuaParse.py`: decodes Lua strings (luaparser 4.x returns bytes), which otherwise broke stage conversion.
- `py/vendor/`: luaparser, antlr4 and multimethod bundled (pure Python). Run `python3 tools/build_vendor_list.py` after changing them.
- `vendor/ffmpeg/`: ffmpeg.wasm wrapper (MIT), kept same-origin because browsers block cross-origin Workers.

## Dependencies loaded from jsDelivr
Pyodide (+ Pillow), ffmpeg core (~30 MB, only for Vocal Split) and JSZip. Change `js/config.js` to self-host them.

## Limits
The mod is held in memory (the page only loads the folders needed for the options you choose), so very large mods may be slow on low-RAM devices. File names are case-sensitive here, unlike on Windows.
