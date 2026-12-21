// Where the heavy dependencies come from. Override window.PORTER_CONFIG before app.js loads to self-host them.
window.PORTER_CONFIG = Object.assign({
  pyodideBase: 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/',
  ffmpegBase: 'vendor/ffmpeg/', // same-origin on purpose: browsers refuse cross-origin Workers
  ffmpegCoreBase: 'https://cdn.jsdelivr.net/npm/@ffmpeg/core@0.12.10/dist/umd/',
  jszipUrl: 'https://cdn.jsdelivr.net/npm/jszip@3.10.2/dist/jszip.min.js',
  vscriptUrl: 'vendor/vscript/vscript.js', // built by tools/build_vscript_wasm.sh
  loadPillow: true,
}, window.PORTER_CONFIG || {});
