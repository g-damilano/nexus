"""U07 source-only boundaries; actual installed tasks prove behavior separately."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src/nexus/management/static/app.js"


def block(name, next_name):
    text = SOURCE.read_text(encoding="utf-8")
    return text.split("function "+name+"(", 1)[1].split("function "+next_name+"(", 1)[0]


def test_ordinary_disposal_drops_every_file_retry_but_retains_nonsecret_attempts():
    cleanup = block("disposeBatchInputs", "clearBatchImport")
    assert "batchFiles = []" in cleanup
    assert "for (const attempt of batchAttempts)" in cleanup
    assert "row.file = null" in cleanup and "row.retry = false" in cleanup
    assert '$("batch-files").value = ""' in cleanup
    assert "batchAttempts = []" not in cleanup
    assert "renderBatchResults()" in cleanup


def test_full_existing_form_reset_still_clears_all_metadata_without_new_reset_feature():
    text = SOURCE.read_text(encoding="utf-8")
    full = block("clearBatchImport", "renderBatchReview")
    assert "disposeBatchInputs();" in full
    assert "batchAttempts = []" in full and "renderBatchResults();" in full
    assert '$("import-form").addEventListener("reset", clearBatchImport);' in text
    assert text.count("batchAttempts = []") == 2  # Initial state plus full reset only.
    ordinary = text.split('$("import-single-mode").addEventListener', 1)[1].split('$("batch-files").addEventListener', 1)[0]
    assert "disposeBatchInputs();" in ordinary and "clearBatchImport();" not in ordinary


def test_complete_reviewed_count_capacity_guard_precedes_any_file_read_or_request():
    text = SOURCE.read_text(encoding="utf-8")
    submit = text.split('$("batch-submit").addEventListener', 1)[1].split("function showImportResult", 1)[0]
    assert "const MAX_BATCH_RESULT_ROWS = 512;" in text
    capacity = block("batchHasCapacity", "updateBatchControls")
    assert "count >= 1 && count <= 32" in capacity
    assert "batchResultCount() + count <= MAX_BATCH_RESULT_ROWS" in capacity
    assert submit.index("if (!batchHasCapacity(batchFiles.length))") < submit.index("row.file.arrayBuffer()") < submit.index('fetch("/api/profiles/batch"')
    assert "let recorded = false" in submit and "if (sent && !recorded)" in submit
    assert "batchAttempts.shift" not in text and "batchAttempts.splice" not in text


def test_retained_metadata_has_no_persistence_and_reselection_is_explained():
    text = SOURCE.read_text(encoding="utf-8")
    batch = text.split("// Batch state is confined", 1)[1].split("function showImportResult", 1)[0]
    for forbidden in ("localStorage", "sessionStorage", "history.pushState", "history.replaceState",
                      "URLSearchParams", "indexedDB"):
        assert forbidden not in batch
    assert "Reselect the file for a new explicit reviewed intent" in batch
    assert '["accepted", "unconfirmed"].includes(row.outcome)' in batch
    assert "retainedImportTargetFenced(file.region, file.filename)" in batch
