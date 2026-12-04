"""One real-backend differential; only callback counts leave the private process."""
import json
import os
from pathlib import Path
from uuid import uuid4

from nexus.observability.runtime_logs import RuntimeLogSource


def test_foreign_exception_no_additional_format_callbacks(capsys):
    from nexus.utilities.logger import _logger, get_logger

    facade = get_logger("IndependentForeign")
    counts = {"str": 0, "repr": 0}
    private_value = uuid4().hex

    class InstrumentedError(Exception):
        def __str__(self):
            counts["str"] += 1
            return private_value

        def __repr__(self):
            counts["repr"] += 1
            return private_value

    error = InstrumentedError()
    source = RuntimeLogSource()
    _logger.complete()
    capsys.readouterr()

    def emit():
        counts.update(str=0, repr=0)
        facade.error("Foreign synthetic event", exception=error)
        _logger.complete()
        captured = capsys.readouterr()
        return {**counts, "stderr_nonempty": bool(captured.err)}

    baseline = emit()
    source.attach(_logger)
    try:
        attached = emit()
        snapshot = source.snapshot()
        facts = {
            "baseline": baseline,
            "attached": attached,
            "additional_str": attached["str"] - baseline["str"],
            "additional_repr": attached["repr"] - baseline["repr"],
            "rows": len(snapshot["rows"]),
            "ignored": snapshot["ignored"],
            "observer_failures": snapshot["observer_failures"],
            "phase": "real_foreign_record_handler_preformat",
        }
        Path(os.environ["LOGR_FACTS"]).write_text(json.dumps(facts, indent=2))
        assert attached == baseline, facts
    finally:
        source.close()
