"""One pure child-local logger lock/closure probe, no management/API/data."""
import importlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = Path("G:/NexusQualification/management-events-core-runtime/candidate2-source")


def test_actual_owned_Nexus_sink_lock_then_unchanged_hook_closure():
    logger = importlib.import_module("nexus.utilities.logger")
    files = [getattr(getattr(h, "_sink", None), "_file", None)
             for h in logger._logger._core.handlers.values()]
    files = [f for f in files if f is not None]
    facts = dict(own_file_sink_count=len(files), open_owned_sink_association=False,
                 fixed_nonsecret_log_line_only=True, rename_locked_count=0,
                 unchanged_hook_called=False, closed_file_count=0, rename_after_close_count=0,
                 raw_handler_or_path_values_exported=False)
    try:
        owned_base = ROOT / "local/Temp/opencode"
        paths = [Path(f.name).resolve() for f in files]
        association = (len(files) == 2 and all(not f.closed for f in files)
            and all(p.is_relative_to(owned_base) for p in paths)
            and {p.name for p in paths} == {"nexus_debug.log", "nexus_info.log"}
            and Path(logger.__file__).resolve() == (SOURCE / "src/nexus/utilities/logger.py").resolve())
        facts["open_owned_sink_association"] = association
        assert association, "actual own-process sink association required before hook use"
        private = ROOT / "output/owned-sink-probe-private.json"
        assert not private.exists()
        private.write_text(json.dumps(dict(
            guard_owned_temp=str(logger.DEFAULT_LOG_DIR),
            actual_process_sink_paths=[str(p) for p in paths]), indent=2) + "\n")
        logger.default_logger.info("OWNED_SYNTHETIC_SINK_PROBE")
        for path in paths:
            moved = path.with_name(path.name + ".owned-rename-probe")
            assert not moved.exists()
            try:
                path.rename(moved)
            except PermissionError as error:
                assert error.winerror == 32, "only actual Windows sharing violation is this probe"
                facts["rename_locked_count"] += 1
            else:
                moved.rename(path)
        assert facts["rename_locked_count"] == 2, "both actual own Loguru sinks must be locked"
        helper = SOURCE / "scripts/egress_diagnostic_test_cleanup.py"
        spec = importlib.util.spec_from_file_location("unchanged_child_cleanup", helper)
        hook = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hook)
        hook.pytest_unconfigure(None)
        facts["unchanged_hook_called"] = True
        facts["closed_file_count"] = sum(f.closed for f in files)
        assert facts["closed_file_count"] == 2
        for path in paths:
            moved = path.with_name(path.name + ".owned-rename-probe")
            path.rename(moved)
            moved.rename(path)
            facts["rename_after_close_count"] += 1
        assert facts["rename_after_close_count"] == 2
    finally:
        out = ROOT / "output/owned-sink-probe.json"
        assert not out.exists()
        out.write_text(json.dumps(facts, indent=2) + "\n")
