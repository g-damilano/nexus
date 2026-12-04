"""Read-only pytest observation for the LOG-R installed fixture boundary.

Returns capsys results unchanged; emits only allowlisted counts/booleans/hashes.
Does not configure/remove handlers, emit logs, or modify test assertions.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import pytest
from loguru._simple_sinks import StreamSink


_facts = {"tests": []}


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    cap = item.funcargs.get("capsys")
    row = {
        "logger_module_present_before_call": "nexus.utilities.logger" in sys.modules,
        "capture_reads": [],
    }
    _facts["tests"].append(row)
    original = cap.readouterr if cap is not None else None
    if original is not None:
        def observed_read():
            result = original()
            # Observer never prints or persists captured strings. Same exact
            # CaptureResult is returned, not reconstructed or filtered.
            row["capture_reads"].append({
                "stderr_nonempty": bool(result.err),
                "logging_error_markers": result.err.count("Logging error in Loguru Handler"),
                "local_pickle_error_markers": result.err.count("Can't pickle local object"),
                "closed_stream_error_markers": result.err.count("I/O operation on closed file."),
            })
            return result
        cap.readouterr = observed_read
    try:
        yield
    finally:
        if original is not None:
            cap.readouterr = original
        module = sys.modules.get("nexus.utilities.logger")
        streams = [] if module is None else [
            handler._sink._stream for handler in module._logger._core.handlers.values()
            if type(handler._sink) is StreamSink
        ]
        row["stream_sink_count_after_call"] = len(streams)
        row["stream_is_current_stdout_after_call"] = [
            stream is sys.stdout for stream in streams
        ]
        row["stream_closed_after_call"] = [stream.closed for stream in streams]
        capture_stream = (
            cap._capture.out.tmpfile
            if cap is not None and cap._capture is not None else None
        )
        row["stream_is_capsys_stdout_after_call"] = [
            stream is capture_stream for stream in streams
        ]
        # References are process-local only; never serialized or stringified.
        item._logr_observed_streams = streams
        item._logr_observation_row = row
        runtime = sys.modules.get("nexus.observability.runtime_logs")
        if runtime is not None:
            path = Path(runtime.__file__).resolve()
            expected = Path(os.environ["LOGR_INSTALLED_MODULE"]).resolve()
            row["runtime_import_is_exact_installed_module"] = path == expected
            row["runtime_import_sha256"] = sha256(path.read_bytes()).hexdigest()


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_teardown(item, nextitem):
    yield
    row = getattr(item, "_logr_observation_row", None)
    streams = getattr(item, "_logr_observed_streams", [])
    if row is not None:
        row["stream_closed_after_teardown"] = [stream.closed for stream in streams]
        row["stream_is_current_stdout_after_teardown"] = [
            stream is sys.stdout for stream in streams
        ]


def pytest_unconfigure(config):
    Path(os.environ["LOGR_FIXTURE_FACTS"]).write_text(
        json.dumps(_facts, indent=2) + "\n", encoding="utf-8"
    )
