// Evaluate deriveFormulas() from the KaTeX scene with a tagger that writes [[pid:...]] markers,
// so the real-LaTeX version compiles exactly the same formulas. Usage: node dump_formulas.mjs > formulas.json
import fs from "node:fs";
import vm from "node:vm";
const src = fs.readFileSync(new URL("../eigen-derive/derive.js", import.meta.url), "utf8");
const ctx = { window: {}, E: { tag: () => (pid, tex) => `[[${pid}:${tex}]]` }, M: {} };
vm.createContext(ctx);
vm.runInContext(src + "\nthis.__f = deriveFormulas();", ctx);
const out = {};
for (const [id, d] of Object.entries(ctx.__f)) out[id] = { tex: d.tex, x: d.x, y: d.y, size: d.size, color: d.color || null };
process.stdout.write(JSON.stringify(out, null, 1));
