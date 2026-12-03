"""Extend the frozen v1 observer with remaining cleanup/continuation phases.

Never execute UI or alter product files. The existing oracle exit substitution
is preserved, not added or changed. Its source exit-site marker is not exit proof.
"""
import argparse
import difflib
import importlib.util
import json
from pathlib import Path


def generate(oracle: Path, production: Path, output: Path) -> dict:
    spec = importlib.util.spec_from_file_location(
        "frozen_phase_v1", Path(__file__).with_name("creation_emergency_phase_probe.py"))
    v1 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(v1)
    baseline = v1.generate(oracle, production, output)
    (output / "baseline-generation-before.json").write_text(json.dumps(baseline, indent=2) + "\n")
    baseline_source = (output / "runtime-observed-CreateNexus.ps1").read_text()
    baseline_test = Path(baseline["instrumented_oracle"]).read_text()
    source, test = baseline_source, baseline_test
    names = list(baseline["fixed_markers"])
    source_changes, test_changes = [], []

    def mark(name):
        if name in names:
            raise ValueError("duplicate_v2_marker")
        names.append(name)
        return ("[IO.File]::AppendAllText(" + v1.literal(baseline["phase_log"]) + "," +
                v1.literal(name) + "+[Environment]::NewLine)")

    def change_source(old, new):
        nonlocal source
        if source.count(old) != 1:
            raise ValueError("v2_source_seam_not_unique")
        source = source.replace(old, new)
        source_changes.append((old, new))

    def change_test(old, new):
        nonlocal test
        if test.count(old) != 1:
            raise ValueError("v2_oracle_seam_not_unique")
        test = test.replace(old, new)
        test_changes.append((old, new))

    condition = "if([NexusCreationV1.Child]::CustodyCount -eq 0)"
    cleanup = condition + "{$poll.Stop();$poll.Dispose();$fallback.Dispose()}"
    observed = (
        mark("EMERGENCY_FINALLY_ENTER") + "\n                " +
        mark("EMERGENCY_BEFORE_CUSTODY_CONDITION") + "\n                " +
        condition + "{" + mark("EMERGENCY_CUSTODY_CONDITION_TRUE") + ";\n" +
        mark("EMERGENCY_BEFORE_POLL_STOP") + ";$poll.Stop();" + mark("EMERGENCY_AFTER_POLL_STOP") + ";\n" +
        mark("EMERGENCY_BEFORE_POLL_DISPOSE") + ";$poll.Dispose();" + mark("EMERGENCY_AFTER_POLL_DISPOSE") + ";\n" +
        mark("EMERGENCY_BEFORE_FALLBACK_DISPOSE") + ";$fallback.Dispose();" + mark("EMERGENCY_AFTER_FALLBACK_DISPOSE") + "}\n" +
        mark("EMERGENCY_AFTER_CUSTODY_CONDITION") + "\n" + mark("EMERGENCY_FINALLY_EXIT")
    )
    change_source(cleanup, observed)
    # Keep the literal original line intact: the oracle's pre-existing $tail
    # substitution still operates exactly as before.
    exit_line = "        exit 1\n"
    change_source(exit_line, "        " + mark("WRAPPER_CATCH_TAIL_BEFORE_ORIGINAL_EXIT_SITE") +
                  "\n" + exit_line)
    assignment = "$original=[IO.File]::ReadAllText((Join-Path $Bundle 'CreateNexus.ps1'))"
    additions = "\n".join("$original=$original.Replace(" + v1.literal(old) + "," + v1.literal(new) + ")"
                          for old, new in source_changes)
    change_test(assignment, assignment + "\n" + additions)

    entry = ". ([scriptblock]::Create($entry))"
    change_test(entry, mark("ORACLE_BEFORE_ENTRY") + "\n            " + entry +
                "\n            " + mark("ORACLE_AFTER_ENTRY"))
    driver = "}finally{$driver.Stop();$driver.Dispose()}"
    change_test(driver, "}finally{" + mark("ORACLE_DRIVER_FINALLY_ENTER") + ";\n" +
                mark("ORACLE_BEFORE_DRIVER_STOP") + ";$driver.Stop();" + mark("ORACLE_AFTER_DRIVER_STOP") + ";\n" +
                mark("ORACLE_BEFORE_DRIVER_DISPOSE") + ";$driver.Dispose();" + mark("ORACLE_AFTER_DRIVER_DISPOSE") + ";\n" +
                mark("ORACLE_DRIVER_FINALLY_EXIT") + "}")
    outer_catch = "}catch{\n        # A real gate failure"
    change_test(outer_catch, "}catch{\n        " + mark("ORACLE_OUTER_CATCH_ENTER") +
                "\n        # A real gate failure")

    def guard(line, prefix, error):
        # Only add markers around and inside the existing true branch.
        # No predicate or throw is changed and nothing is swallowed.
        needle = "{throw " + v1.literal(error) + "}"
        if line.count(needle) != 1:
            raise ValueError("guard_shape_changed")
        inside = "{" + mark(prefix + "_FAILURE_TRUE") + ";throw " + v1.literal(error) + "}"
        change_test(line, mark(prefix + "_BEFORE") + "\n    " + line.replace(needle, inside) +
                    "\n    " + mark(prefix + "_AFTER"))

    guard("if($probe.Failure -or $probe.Phase -ne 9 -or [NexusCreationV1.Child]::CustodyCount -ne 0){throw 'gui_broader_case_failed'}",
          "ORACLE_CRITICAL_CUSTODY_ASSERT", "gui_broader_case_failed")
    events = "$events=@(Get-Content -LiteralPath (Join-Path $fixture 'events.txt')|Where-Object {$_})"
    change_test(events, mark("ORACLE_BEFORE_EVENTS_READ") + "\n    " + events +
                "\n    " + mark("ORACLE_AFTER_EVENTS_READ"))
    guard("if(($events -join '|') -cne $expected){throw 'fixture_event_population_wrong'}",
          "ORACLE_EVENT_POPULATION_ASSERT", "fixture_event_population_wrong")
    guard("if($probe.Attempts -ne $expectedAttempts -or @($probe.FactoryCalls|Where-Object {$_ -eq 'CREATE'}).Count -ne $expectedAttempts){throw 'duplicate_fixture_creation'}",
          "ORACLE_ATTEMPT_POPULATION_ASSERT", "duplicate_fixture_creation")
    record_start = "$records.Add(@{case=$mode;pass=$true;"
    record_end = "timer_deliveries=$probe.Ticks;zero_Read_login_browser_token_clipboard=$true})"
    start, end = test.index(record_start), test.index(record_end) + len(record_end)
    record = test[start:end]
    change_test(record, mark("ORACLE_BEFORE_RECORD_ADD") + "\n    " + record +
                "\n    " + mark("ORACLE_AFTER_RECORD_ADD"))
    partial = ("@{outcome='PARTIAL_SYNTHETIC_GUI';results=$records.ToArray()}|ConvertTo-Json -Depth 10|\n"
               "        Set-Content -LiteralPath (Join-Path $Root 'partial-result.json')")
    change_test(partial, mark("ORACLE_BEFORE_PARTIAL_RESULT_WRITE") + "\n    " + partial +
                "\n    " + mark("ORACLE_AFTER_PARTIAL_RESULT_WRITE"))
    final_start = "@{outcome=if($gateFailure){'HOLD_GATE_CHANGED_STOPPED'}else{'PASS_SCOPED_SYNTHETIC_GUI'}"
    final_end = "}|ConvertTo-Json -Depth 10|Set-Content -LiteralPath (Join-Path $Root 'result.json')"
    start, end = test.index(final_start), test.index(final_end) + len(final_end)
    final = test[start:end]
    change_test(final, mark("ORACLE_BEFORE_FINAL_RESULT_WRITE") + "\n" + final +
                "\n" + mark("ORACLE_AFTER_FINAL_RESULT_WRITE"))

    recovered_source, recovered_test = source, test
    for old, new in reversed(source_changes):
        assert recovered_source.count(new) == 1
        recovered_source = recovered_source.replace(new, old)
    for old, new in reversed(test_changes):
        assert recovered_test.count(new) == 1
        recovered_test = recovered_test.replace(new, old)
    assert recovered_source == baseline_source and recovered_test == baseline_test
    # v1 already proved exact reverse recovery from the baseline to originals.
    assert baseline["reverse_recovery_both_exact"]
    Path(baseline["instrumented_oracle"]).write_bytes(test.encode())
    (output / "runtime-observed-CreateNexus.ps1").write_bytes(source.encode())
    for filename, before, after in (
        ("oracle-phase.diff", oracle.read_text(), test),
        ("runtime-phase.diff", production.read_text(), source),
    ):
        (output / filename).write_text("".join(difflib.unified_diff(
            before.splitlines(True), after.splitlines(True),
            fromfile="original/" + filename, tofile="instrumented-v2/" + filename)),
            encoding="utf-8", newline="\n")
    result = {
        **baseline, "version": 2, "fixed_markers": names,
        "instrumented_oracle_sha256": v1.digest(test.encode()),
        "runtime_reference_sha256": v1.digest(source.encode()),
        "reverse_recovery_both_exact": True,
        "condition_boolean": "Single original evaluation. TRUE marker inside branch; FALSE derivable only if AFTER reached without TRUE.",
        "baseline_exit_substitution": "Original ad253 oracle already substitutes exit1 with Phase=9. Preserved exactly, no new override; exit-site marker is not executed-exit proof.",
        "diff_sha256": {name: v1.digest((output / name).read_bytes())
                        for name in ("oracle-phase.diff", "runtime-phase.diff")},
        "remaining_call_coverage": ["emergency condition/poll Stop/poll Dispose/fallback Dispose",
                                    "source wrapper exit site/oracle entry return",
                                    "oracle driver Stop/Dispose/critical predicates/events read",
                                    "record add/partial and final JSON write"],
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
