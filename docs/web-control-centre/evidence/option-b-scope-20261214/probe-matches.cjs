// throwaway probe: step-trace matchesSimple for "h3" vs an H3 node
const fs = require("fs");
const src = fs.readFileSync("docs/web-control-centre/option-b-scope-harness-20261214.js", "utf8");
const start = src.indexOf("function matchesSimple");
const end = src.indexOf("\n}", start) + 2;
const fn = src.slice(start, end);
console.log("full fn:", JSON.stringify(fn));
eval(fn);
const node = { nodeType: 1, tagName: "H3", className: "", open: false, id: "", dataset: {}, getAttribute: () => null };
console.log("tag check:", /^([a-zA-Z]+)/.exec("h3")[1].toUpperCase() === node.tagName);
console.log("class regex hits:", [..."h3".matchAll(/\.([A-Za-z][\w-]*)/g)].length);
console.log("attr regex hits:", [..."h3".matchAll(/\[([a-zA-Z-]+)(?:="([^"]*)")?\]/g)].length);
console.log("isolated:", matchesSimple(node, "h3"));
console.log("upper H3:", matchesSimple({ ...node, tagName: "H3" }, "H3"));