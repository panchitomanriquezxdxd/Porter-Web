#!/usr/bin/env bash
# Builds V-Script (the Lua -> HScript converter of V-Converter, MIT) to WebAssembly.
# Needs Emscripten on PATH (https://emscripten.org). Output: web/vendor/vscript/vscript.js (+ .wasm embedded).
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
src="$here/native/v-script"
out="$here/vendor/vscript"
mkdir -p "$out"

objs=()
for f in "$src"/src/*.cpp; do objs+=("$f"); done

emcc -std=c++17 -O2 -fexceptions -I"$src/src" -I"$src/include" \
  "${objs[@]}" "$src/src/Miniz.c" \
  -sMODULARIZE=1 -sEXPORT_NAME=createVScript -sENVIRONMENT=web \
  -sALLOW_MEMORY_GROWTH=1 -sSINGLE_FILE=1 \
  -sEXPORTED_FUNCTIONS=_vscript_version,_vscript_convert_lua,_vscript_fix_lua,_vscript_free,_malloc,_free \
  -sEXPORTED_RUNTIME_METHODS=ccall,UTF8ToString \
  -o "$out/vscript.js"
echo "built $out/vscript.js"
