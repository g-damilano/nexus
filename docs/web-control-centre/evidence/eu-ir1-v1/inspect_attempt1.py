"""Sanitized own attempt exception identity, not raw browser/auth values."""
import json
from pathlib import Path
import re

root = Path(__file__).resolve().parent
raw = (root / "browser-attempt1-private.log").read_bytes()
text = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
print(json.dumps(dict(
    exception_types=sorted(set(re.findall(r"\b[A-Za-z]+Error\b", text))),
    frames=[dict(file=Path(p).name, line=int(n)) for p, n in
            re.findall(r'File "([^"]+)", line (\d+)', text)],
    no_raw_trace_or_values_printed=True), indent=2))
