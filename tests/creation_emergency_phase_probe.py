"""Generate, never execute, a phase-only copy of the original emergency oracle.

No product file is changed. Reverse-removal must recover both original byte
streams exactly. Markers contain fixed enums only; no state/error payload.
"""
import argparse
import difflib
import hashlib
import json
from pathlib import Path


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def generate(oracle: Path, production: Path, output: Path) -> dict:
    if output.drive.upper() != "G:" or output.exists():
        raise ValueError("fresh_g_phase_probe_required")
    at = output.parent
    while True:
        if not at.is_dir() or at.lstat().st_file_attributes & 0x400:
            raise ValueError("existing_nonreparse_parent_required")
        if at == at.parent:
            break
        at = at.parent
    original_oracle = oracle.read_bytes()
    if digest(original_oracle) != "ad2537439101f986556fd36396967b2e01b49d69e2e8ace9c57197f3c92d0671":
        raise ValueError("original_oracle_custody_failed")
    original_production = production.read_bytes()
    source = original_production.decode("utf-8")
    test = original_oracle.decode("utf-8")
    if "\r" in source or "\r" in test:
        raise ValueError("raw_git_lf_required")
    output.mkdir()
    phase_log = output / "phases.txt"
    phase_log.write_bytes(b"")
    markers = {}

    def mark(name: str) -> str:
        if name in markers:
            raise ValueError("duplicate_marker")
        code = ("[IO.File]::AppendAllText(" + literal(str(phase_log)) + ", " +
                literal(name) + "+[Environment]::NewLine)")
        markers[name] = code
        return code

    changes = []

    def change(old: str, new: str):
        nonlocal source
        if source.count(old) != 1:
            raise ValueError("runtime_phase_seam_not_unique")
        source = source.replace(old, new)
        changes.append((old, new))

    modal = "[void]$form.ShowDialog()"
    change(modal, mark("PRIMARY_BEFORE_MODAL") + "; " + modal + "; " + mark("PRIMARY_MODAL_RETURN"))
    finally_anchor = "}finally{\n        # A failing modal"
    change(finally_anchor, "}finally{\n        " + mark("PRIMARY_FINALLY_ENTER") + "\n        # A failing modal")
    timer = "if($timer){$timer.Stop();$timer.Dispose()}"
    change(timer, mark("PRIMARY_BEFORE_CALLBACK_STOP") + "\n        " + timer +
           "\n        " + mark("PRIMARY_AFTER_CALLBACK_STOP"))
    catch_anchor = "catch{\n        # No raw payload/exception/console fallback."
    change(catch_anchor, "catch{\n        " + mark("WRAPPER_CATCH_ENTER") +
           "\n        # No raw payload/exception/console fallback.")
    create_form = "$fallback=New-Object Windows.Forms.Form"
    change(create_form, mark("EMERGENCY_BEFORE_FORM_CREATE") + "\n            " + create_form +
           "\n            " + mark("EMERGENCY_FORM_CREATED"))
    emergency_modal = "[void]$fallback.ShowDialog()"
    change(emergency_modal, mark("EMERGENCY_BEFORE_MODAL") + "; " + emergency_modal +
           "; " + mark("EMERGENCY_MODAL_RETURN"))
    recovered = source
    for old, new in reversed(changes):
        if recovered.count(new) != 1:
            raise ValueError("runtime_reverse_seam_failed")
        recovered = recovered.replace(new, old)
    assert recovered.encode() == original_production

    # Keep the original AST extraction/entry and timer observer exactly as-is.
    # Only append literal replacements to its already existing source variable.
    assignment = "$original=[IO.File]::ReadAllText((Join-Path $Bundle 'CreateNexus.ps1'))"
    if test.count(assignment) != 1:
        raise ValueError("oracle_source_read_seam_failed")
    added = "\n".join("$original=$original.Replace(" + literal(old) + "," + literal(new) + ")"
                      for old, new in changes)
    test = test.replace(assignment, assignment + "\n" + added)
    dispose = "$form.Dispose();$probe.Phase=2;return"
    if test.count(dispose) != 1:
        raise ValueError("original_disposal_seam_failed")
    observed_dispose = (mark("TEST_BEFORE_ORIGINAL_DISPOSE") + "; $form.Dispose(); " +
                        mark("TEST_AFTER_ORIGINAL_DISPOSE") + ";$probe.Phase=2;return")
    test = test.replace(dispose, observed_dispose)
    restored = test.replace(observed_dispose, dispose).replace(assignment + "\n" + added, assignment)
    assert restored.encode() == original_oracle
    instrumented = output / oracle.name
    instrumented.write_bytes(test.encode())
    reference = output / "runtime-observed-CreateNexus.ps1"
    reference.write_bytes(source.encode())
    for filename, before, after in (
        ("oracle-phase.diff", original_oracle.decode(), test),
        ("runtime-phase.diff", original_production.decode(), source),
    ):
        diff = "".join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                                          fromfile="original/" + filename, tofile="instrumented/" + filename))
        (output / filename).write_text(diff, encoding="utf-8", newline="\n")
    result = {
        "state": "FROZEN_UNEXECUTED_PHASE_COPY",
        "original_oracle_sha256": digest(original_oracle),
        "original_production_sha256": digest(original_production),
        "instrumented_oracle": str(instrumented), "instrumented_oracle_sha256": digest(test.encode()),
        "runtime_reference_sha256": digest(source.encode()),
        "phase_log": str(phase_log), "fixed_markers": list(markers),
        "reverse_recovery_both_exact": True,
        "production_file_written": False,
        "no_new_native_pending_query": True,
        "native_pending": "Original guards preserved; no new private field/public-pending API query",
        "diff_sha256": {name: digest((output / name).read_bytes())
                        for name in ("oracle-phase.diff", "runtime-phase.diff")},
        "constraints": "Fixed synchronous AppendAllText only. No new yield/timer/handler/guard/close/catch/state policy.",
    }
    (output / "phase-manifest-before.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--oracle", type=Path, required=True)
    parser.add_argument("--production", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(generate(args.oracle, args.production, args.output), indent=2))
