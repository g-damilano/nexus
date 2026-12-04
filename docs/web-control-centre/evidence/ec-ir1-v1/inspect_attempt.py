"""Sanitized own-attempt diagnostics; never print raw responses/private values."""
from pathlib import Path
import json
import re

root = Path(__file__).resolve().parent
raw = (root / "attempt1-private.log").read_bytes()
text = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
frames = [dict(file=Path(p).name, line=int(n)) for p, n in
          re.findall(r'File "([^"]+)", line (\d+)', text)]
print(json.dumps(dict(
    traceback_frames=frames, winerrors=re.findall(r"WinError \d+", text),
    summary_27_passed="27 passed" in text, any_FAILED="FAILED" in text,
    guard_zero="Offline guard blocked events: []" in text,
    permission_summaries=[l.split(": '")[0].strip() for l in text.splitlines() if "PermissionError:" in l],
    progress_runs=[len(s) for s in re.findall(r"\.{9,}", text)],
    reached_100_percent="[100%]" in text,
    sharing_failure_suffixes=[Path(s).suffix for s in re.findall(r"PermissionError: [^\r\n]*: '([^']+)'", text)],
    outcomes={p.stem: json.loads(p.read_bytes())["outcome"] for p in (root / "output").glob("E*.json")},
), indent=2))
