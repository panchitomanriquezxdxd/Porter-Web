#!/usr/bin/env bash
# Builds V-Script (the Lua -> HScript converter of V-Converter, MIT) to WebAssembly.
# Needs Emscripten on PATH (https://emscripten.org). Output: web/vendor/vscript/vscript.js (+ .wasm embedded).
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
src="$here/native/v-script"
out="$here/vendor/vscript"
mkdir -p "$out"

obj="$(mktemp -d)"
trap 'rm -rf "$obj"' EXIT

# Miniz is C: it must not get -std=c++17, so it is compiled on its own.
emcc -O2 -c "$src/src/Miniz.c" -o "$obj/Miniz.o"

objs=("$obj/Miniz.o")
for f in "$src"/src/*.cpp; do
  o="$obj/$(basename "$f" .cpp).o"
  emcc -std=c++17 -O2 -fexceptions -I"$src/src" -I"$src/include" -c "$f" -o "$o"
  objs+=("$o")
done

emcc -O2 -fexceptions "${objs[@]}" \
  -sMODULARIZE=1 -sEXPORT_NAME=createVScript -sENVIRONMENT=web \
  -sALLOW_MEMORY_GROWTH=1 -sSTACK_SIZE=8MB -sSINGLE_FILE=1 \
  -sEXPORTED_FUNCTIONS=_vscript_version,_vscript_convert_lua,_vscript_fix_lua,_vscript_free,_malloc,_free \
  -sEXPORTED_RUNTIME_METHODS=ccall,UTF8ToString \
  -o "$out/vscript.js"
echo "built $out/vscript.js"
