import contextlib
import logging
import os
import sys

# isort:imports-localfolder
from .log_color_fmt import ColorFormatter

# Name of logger used by unit tests
plugin_tests_logger_name = "yarss2_unit_tests"
logging_console_handler_name = "console_handler"

DEFAULT_CONSOL_LOG_LEVEL = logging.CRITICAL

# Set the environment variable YARSS2_TESTS_LOG_LEVEL to a proper log level to output
# the log statements of the tests logger (plugin_tests_logger_name)
env_yarss2_tests_log_level = os.environ.get("YARSS2_TESTS_LOG_LEVEL", "")

# Set the environment variable YARSS2_LOG_LEVEL and DELUGE_LOG_LEVEL to a proper level to get
# the log statements from the deluge and deluge_yarss2 plugin
env_yarss2_log_level = os.environ.get("YARSS2_LOG_LEVEL", "warning")
env_deluge_log_level = os.environ.get("DELUGE_LOG_LEVEL", "error")

default_log_format = "%(asctime)s - %(name)-29s %(filename)35s:%(lineno)-3s - [%(levelname)-7s] %(message)s"
log_format = os.environ.get("TESTS_LOG_FORMAT", default_log_format)


log_str_to_levels = {
    "critial": logging.CRITICAL,
    "error": logging.ERROR,
    "warning": logging.WARNING,
    "warn": logging.WARNING,
    "info": logging.INFO,
    "debug": logging.DEBUG,
    "notset": logging.NOTSET,
}


def get_log_level_from_string(str_level, default="info"):
    default_level = log_str_to_levels.get(default, logging.INFO)
    return log_str_to_levels.get(str_level.lower(), default_level)


def get_str_from_log_level(level):
    if level == logging.NOTSET:
        return "unset"
    for k, v in log_str_to_levels.items():
        if level == v:
            return k
    raise Exception(f"No level with value {level}")


def setup_tests_logging():
    setup_tests_loggers(env_yarss2_tests_log_level, env_yarss2_log_level, env_deluge_log_level, log_format)


def setup_tests_loggers(yarss2_tests_log_level_str, yarss2_log_level_str, deluge_log_level_str, log_format):
    yarss2_tests_log_level = DEFAULT_CONSOL_LOG_LEVEL
    yarss2_log_level = DEFAULT_CONSOL_LOG_LEVEL
    deluge_log_level = DEFAULT_CONSOL_LOG_LEVEL

    def get_level(str_level):
        log_level = get_log_level_from_string(str_level, "notset")
        if log_level == logging.NOTSET:
            raise Exception(f"Bad log level given: '{str_level}'")
        return log_level

    if yarss2_tests_log_level_str:
        yarss2_tests_log_level = get_level(yarss2_tests_log_level_str)

    if yarss2_log_level_str:
        yarss2_log_level = get_level(yarss2_log_level_str)

    if deluge_log_level_str:
        deluge_log_level = get_level(deluge_log_level_str)

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.set_name(logging_console_handler_name)
    formatter = ColorFormatter(fmt=log_format)
    console_handler.setFormatter(formatter)

    class ConsoleFilter(logging.Filter):
        def filter(self, rec):
            if rec.name == plugin_tests_logger_name:
                return rec.levelno >= yarss2_tests_log_level
            if rec.name.startswith("deluge_yarss2."):
                return rec.levelno >= yarss2_log_level
            elif rec.name.startswith("deluge."):
                return rec.levelno >= deluge_log_level

    console_handler.addFilter(ConsoleFilter())

    root.addHandler(console_handler)


class _RecordingHandler(logging.Handler):
    def __init__(self, level):
        super().__init__(level)
        self.records = []

    def emit(self, record):
        self.records.append(record)


@contextlib.contextmanager
def assert_no_logs(testcase, logger_name, level):
    """Fails `testcase` if `logger_name` logs at `level` or above inside the block.

    Stand-in for `TestCase.assertNoLogs`, which needs Python 3.10.
    `level` is a level name such as "WARNING" or a number.
    """
    if isinstance(level, str):
        level = logging.getLevelName(level)
    logger = logging.getLogger(logger_name)
    handler = _RecordingHandler(level)
    old_handlers, old_level, old_propagate = logger.handlers, logger.level, logger.propagate
    logger.handlers = [handler]
    logger.setLevel(level)
    logger.propagate = False
    try:
        yield
    finally:
        logger.handlers, logger.level, logger.propagate = old_handlers, old_level, old_propagate
    if handler.records:
        formatter = logging.Formatter(logging.BASIC_FORMAT)
        testcase.fail("Unexpected logs found: " + repr([formatter.format(record) for record in handler.records]))
