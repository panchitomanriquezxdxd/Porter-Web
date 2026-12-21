"""Logger setup for the web build.

The desktop version wrote to a file under ``logs/`` and to the Qt window.
Here every record is forwarded to a JavaScript callback (the log panel on the
page) and also kept in memory so it can be downloaded as a .log file.
"""

import logging

from time import strftime

# Python 3.13+ may drop the deprecated alias that this code base still uses.
if not hasattr(logging, 'warn'):
    logging.warn = logging.warning


class LogMem():
    def __init__(self, log):
        self.current_log_file = log
        self.lines = []

logMemory = LogMem('in-memory')


class CallbackHandler(logging.Handler):
    """Sends every formatted record to `callback(level, text)`."""

    def __init__(self, callback):
        super().__init__()
        self.callback = callback

    def emit(self, record):
        entry = self.format(record)
        logMemory.lines.append(entry)
        try:
            self.callback(record.levelname, entry)
        except Exception:
            pass


def setup(callback=None) -> logging.RootLogger:
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    log_format = logging.Formatter("%(asctime)s: [%(filename)s:%(lineno)d] [%(levelname)s] %(message)s", "%H:%M:%S")

    logMemory.lines.clear()
    logMemory.current_log_file = f"""fnf-porter-{strftime("%Y-%m-%d_%H-%M-%S")}.log"""

    logger.handlers.clear()
    if callback is not None:
        handler = CallbackHandler(callback)
        handler.setFormatter(log_format)
        logger.addHandler(handler)

    logger.info("Logger initialized!")
    return logger
