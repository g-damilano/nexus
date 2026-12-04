"""Cross-route guard source controls, not a Python UI behavior model."""
from pathlib import Path

SOURCE=Path(__file__).resolve().parents[1]/"src/nexus/management/static/app.js"


def test_shared_target_helper_is_read_only_and_ascii_only_not_body_normalization():
    text=SOURCE.read_text(encoding="utf-8")
    helper=text.split("function retainedImportTargetFenced(",1)[1].split("function batchResultCount(",1)[0]
    assert '["accepted", "unconfirmed"].includes(row.outcome)' in helper
    assert "fold(row.region) === fold(region)" in helper
    assert "fold(row.filename) === fold(filename)" in helper
    assert "replace(/[A-Z]/g" in helper
    for forbidden in ("batchAttempts =", ".trim(", "localStorage", "sessionStorage", "fetch(", "await ", ".file"):
        # row.filename is metadata, not a raw File pointer.
        if forbidden==".file":
            assert "row.file " not in helper
        else:
            assert forbidden not in helper


def test_single_target_guard_precedes_read_and_legacy_request_is_still_unique():
    text=SOURCE.read_text(encoding="utf-8")
    single=text.split('$("import-form").addEventListener("submit"',1)[1]
    assert single.index('retainedImportTargetFenced($("import-region").value, file.name)') < single.index("file.arrayBuffer()")
    assert single.count('api("/api/profiles", "POST", body)')==1
    assert 'region: $("import-region").value, filename: file.name, content_base64: btoa(binary)' in single
    assert 'if ($("import-managed-account").checked) body.credential_mode = "managed"' in single
    assert text.count('$("import-form").addEventListener("submit"')==1


def test_batch_guard_not_only_disabled_dom_precedes_reads_and_capacity_is_retained():
    text=SOURCE.read_text(encoding="utf-8")
    submit=text.split('$("batch-submit").addEventListener("click"',1)[1].split("function showImportResult",1)[0]
    assert submit.index("retainedImportTargetFenced(row.region, row.filename)") < submit.index("row.file.arrayBuffer()")
    assert submit.index("batchHasCapacity(batchFiles.length)") < submit.index("row.file.arrayBuffer()")
    assert "const MAX_BATCH_RESULT_ROWS = 512;" in text


def test_fence_blocker_is_fixed_and_does_not_reconcile_or_disable_all_single_imports():
    text=SOURCE.read_text(encoding="utf-8")
    single=text.split('$("import-form").addEventListener("submit"',1)[1]
    guarded=single.split("if (retainedImportTargetFenced",1)[1].split("if (file.size",1)[0]
    assert "No file was read or request sent." in guarded
    assert "Inventory identity alone cannot reconcile" in guarded
    assert "return;" in guarded
    assert 'api("/api/profiles", "POST", body)' in single.split("if (file.size",1)[1]
