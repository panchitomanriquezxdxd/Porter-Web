"""Entry point used by the page (app.js) to run a conversion inside Pyodide."""

import copy
import json
import logging
import sys

from src import Constants, log


def _merge(base, extra):
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _merge(base[key], value)
        else:
            base[key] = value
    return base


def run(mod_dir, out_dir, options_json, log_callback, vscript=None):
    """
    Converts the Psych Engine mod in `mod_dir` into `out_dir/<mod name>/`.

    Returns a JSON string with the Vocal Split jobs still to be done by ffmpeg.wasm.
    """
    log.setup(log_callback)

    # Imported here so the logger is already configured when main.py runs its imports.
    import main

    # Same shape the desktop window built: start from the defaults, apply the user's choices.
    options = _merge(copy.deepcopy(Constants.DEFAULT_OPTIONS), json.loads(options_json))

    main.vscript = vscript
    try:
        main.convert(mod_dir, out_dir, options)
    except Exception:
        logging.exception('The conversion stopped because of an unexpected error')
        raise

    return json.dumps(main.splitJobs)


def log_text():
    return '\n'.join(log.logMemory.lines)


def log_name():
    return log.logMemory.current_log_file


def version():
    return Constants.VERSION
