// Pin-slice custody check for the Option B workspace independent review.
// Extracts named function bodies (brace-matched) from HEAD and the working
// tree and asserts byte equality. Read-only; writes no files.
"use strict";
const { execSync } = require("child_process");
const fs = require("fs");
const path = require("path");

const repo = path.resolve(__dirname, "..", "..", "..", "..");
const rel = "src/nexus/management/static/app.js";
const head = execSync(`git show HEAD:${rel}`, { cwd: repo, encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
const work = fs.readFileSync(path.join(repo, rel), "utf8");

function extract(source, name) {
  const marker = `function ${name}(`;
  const start = source.indexOf(marker);
  if (start === -1) return null;
  const open = source.indexOf("{", start);
  let depth = 0;
  for (let i = open; i < source.length; i += 1) {
    const ch = source[i];
    if (ch === "{") depth += 1;
    else if (ch === "}") {
      depth -= 1;
      if (depth === 0) return source.slice(start, i + 1);
    }
  }
  return null;
}

// The working tree uses CRLF; git blobs store LF. Normalize before comparison so
// the check measures content equality, not checkout convention.
const norm = (s) => s.replace(/\r\n/g, "\n");
const headN = norm(head);
const workN = norm(work);

let failures = 0;
for (const name of ["servicePresentations", "controlBlocker", "requestControl", "renderEndpoints"]) {
  const a = extract(headN, name);
  const b = extract(workN, name);
  if (!a || !b) { console.log(`MISSING ${name} (head=${Boolean(a)} work=${Boolean(b)})`); failures += 1; continue; }
  const same = a === b;
  console.log(`${same ? "BYTE-EQUAL" : "DIFFERS"} ${name} (head ${a.length} bytes, work ${b.length} bytes)`);
  if (!same) failures += 1;
}
console.log(failures === 0 ? "all checked slices byte-equal" : `${failures} slice(s) differ`);
process.exit(0);