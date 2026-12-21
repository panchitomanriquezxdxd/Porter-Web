"""Regenerates web/py/vendor/vendor_files.json (the page fetches these files into Pyodide's filesystem)."""
import json
from pathlib import Path

vendor = Path(__file__).resolve().parent.parent / 'py' / 'vendor'
files = sorted(str(p.relative_to(vendor)) for p in vendor.rglob('*.py'))
(vendor / 'vendor_files.json').write_text(json.dumps(files, indent=1))
print(len(files), 'files')
