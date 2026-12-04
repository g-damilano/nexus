"""Source/evaluator controls only; installed runner proves actual JavaScript."""
from pathlib import Path
import pytest

from scripts.management_batch_import_browser import qualify
from tests.test_management_workspace import structure

ROOT = Path(__file__).resolve().parents[1]


def test_batch_is_one_existing_import_task_with_explicit_native_multiple_choice():
    _, ids = structure()
    assert ids["batch-files"][0] == "input"
    assert ids["batch-files"][1]["type"] == "file"
    assert "multiple" in ids["batch-files"][1]
    assert "webkitdirectory" not in ids["batch-files"][1]
    assert ("form", "import-form") in ids["batch-files"][2]
    for name in ("batch-submit", "batch-remaining", "batch-refresh",
                 "import-batch-mode", "import-single-mode"):
        assert ids[name][0] == "button" and ids[name][1]["type"] == "button"
    assert ids["import-file"][1]["type"] == "file"
    assert "multiple" not in ids["import-file"][1]


def test_single_handler_retained_and_batch_does_not_use_client_fanout():
    source = (ROOT / "src/nexus/management/static/app.js").read_text()
    assert source.count('$("import-form").addEventListener("submit"') == 1
    assert source.count('await api("/api/profiles", "POST", body)') == 1
    assert source.count('await fetch("/api/profiles/batch",') == 1
    assert 'new TextEncoder().encode(body).length > 3 * BATCH_MIB' in source
    assert 'if (busy || batchMode || mode !== "control"' in source


def test_batch_never_reuses_inventory_as_reconciliation_or_service_writer():
    source = (ROOT / "src/nexus/management/static/app.js").read_text()
    batch = source.split("// Batch state is confined", 1)[1].split("function showImportResult", 1)[0]
    for forbidden in ("draft.selected.add", "accountSelected.add", 'api("/api/services"',
                      "localStorage.setItem", "sessionStorage.setItem", "setTimeout("):
        assert forbidden not in batch
    assert 'file: ["accepted", "unconfirmed"].includes(result.outcome) ? null' in batch
    assert 'retry: false' in batch
    assert 'row.file = null; // Move' in batch


def test_result_and_review_nodes_have_status_and_safe_text_creation():
    _, ids = structure()
    assert ids["batch-results"][1]["aria-live"] == "polite"
    assert ids["batch-notice"][1]["role"] == "status"
    source = (ROOT / "src/nexus/management/static/app.js").read_text()
    batch = source.split("// Batch state is confined", 1)[1].split("function showImportResult", 1)[0]
    assert "innerHTML" not in batch
    assert '$("import-form").addEventListener("reset", clearBatchImport)' in batch
    # U07: secret disposal must not erase the safe result/fence ledger.
    cleanup = source.split("function clearLibrarySecrets()", 1)[1].split("function renderLibraryTask", 1)[0]
    assert "disposeBatchInputs();" in cleanup and "clearBatchImport();" not in cleanup


def test_strict_evaluator_positive():
    qualify({"actual_order": True, "actual_bytes": True})


@pytest.mark.parametrize("results", [{}, {"lost_success": False}, {"unknown": None},
    {"nonboolean": 1}, {"misleading_string": "PASS"}, {"prefix": True, "suffix_fence": False}])
def test_evaluator_never_passes_empty_false_or_nonboolean_evidence(results):
    with pytest.raises(AssertionError):
        qualify(results)
