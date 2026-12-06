// Make a CommonJS copy of the KaTeX that a Markdown previewer bundles, for katex_check.js.
//
// Usage: node katex_cjs_from_bundle.js <bundled katex.js> <out.cjs>
//
// The editor's markdown-math extension ships KaTeX inside an ES-module bundle for its notebook renderer
// (notebook-out/katex.js). The bundle wraps KaTeX's UMD build in a lazy module function and ends with an export of
// the renderer's activate function. This script finds the variable that holds KaTeX's lazy module, drops the final
// export statement and exports KaTeX instead, so that require() returns the katex object with renderToString. The
// bundle itself is only read. The KaTeX version is printed so that the check can state it.
const fs = require("fs");

const [bundlePath, outPath] = process.argv.slice(2);
let src = fs.readFileSync(bundlePath, "utf8");
const lazy = src.match(/var (\w+)=\w+\(\((\w+),(\w+)\)=>\{\(function\(\w+,\w+\)\{typeof \2=="object"&&typeof \3=="object"\?\3\.exports=/);
if (!lazy) {
  throw new Error("KaTeX's module wrapper was not found in the bundle");
}
const exportAt = src.lastIndexOf("export{");
if (exportAt < 0) {
  throw new Error("no final export statement in the bundle");
}
src = src.slice(0, exportAt) + `module.exports=${lazy[1]}();\n`;
// The renderer part refers to document only inside its activate function, which is never called here; its stylesheet
// URL is built from import.meta.url, which CommonJS lacks, so that becomes an empty string.
src = src.replace(/import\.meta\.url/g, '""');
fs.writeFileSync(outPath, src);
const katex = require(require("path").resolve(outPath));
console.log(`KaTeX ${katex.version} exported from ${lazy[1]}() to ${outPath}`);
