// Convierte las fuentes de docs/diagramas a PNG.
//
//   node herramientas/render.mjs [carpeta_diagramas]
//
// Requiere (solo para regenerar las imágenes):
//   npm install @hpcc-js/wasm-graphviz @resvg/resvg-js railroad-diagrams
//
// *.dot          -> Graphviz (versión WebAssembly) -> SVG -> PNG
// sintaxis.json  -> railroad-diagrams -> SVG -> PNG  (un diagrama sintáctico por regla)

import { Graphviz } from "@hpcc-js/wasm-graphviz";
import { Resvg } from "@resvg/resvg-js";
import fs from "fs";
import path from "path";
import { createRequire } from "module";

const require = createRequire(import.meta.url);
const rr = require("railroad-diagrams");

const carpeta = process.argv[2] || path.join(path.dirname(new URL(import.meta.url).pathname.replace(/^\/(\w:)/, "$1")), "..", "docs", "diagramas");
const ESCALA = 3;

function aPng(svg, destino, escala = ESCALA) {
  const png = new Resvg(svg, {
    fitTo: { mode: "zoom", value: escala },
    background: "white",
    font: { loadSystemFonts: true, defaultFontFamily: "Arial", monospaceFamily: "Consolas" },
  }).render().asPng();
  fs.writeFileSync(destino, png);
}

// ---------------------------------------------------------------- Graphviz
const gv = await Graphviz.load();
for (const f of fs.readdirSync(carpeta).filter((f) => f.endsWith(".dot"))) {
  const dot = fs.readFileSync(path.join(carpeta, f), "utf8");
  const svg = gv.dot(dot);
  fs.writeFileSync(path.join(carpeta, f.replace(".dot", ".svg")), svg);
  aPng(svg, path.join(carpeta, f.replace(".dot", ".png")));
  console.log("png:", f);
}

// ---------------------------------------------------------------- railroad
function construir(n) {
  const [k, ...r] = n;
  switch (k) {
    case "T": return rr.Terminal(r[0]);
    case "N": return rr.NonTerminal(r[0]);
    case "S": return rr.Sequence(...r.map(construir));
    case "C": return rr.Choice(0, ...r.map(construir));
    case "O": return rr.Optional(construir(r[0]), "skip");
    case "R": return r[1] ? rr.OneOrMore(construir(r[0]), construir(r[1])) : rr.OneOrMore(construir(r[0]));
    case "Z": return r[1] ? rr.ZeroOrMore(construir(r[0]), construir(r[1]), "skip") : rr.ZeroOrMore(construir(r[0]), undefined, "skip");
  }
  throw new Error("nodo desconocido " + k);
}

const ESTILO = `
  path { stroke-width: 2; stroke: #1F3864; fill: none; }
  text { font-family: Consolas, monospace; font-weight: bold; font-size: 14px; text-anchor: middle; fill: #000; }
  rect { stroke-width: 2; }
`;

const reglas = JSON.parse(fs.readFileSync(path.join(carpeta, "sintaxis.json"), "utf8"));
const destinoRR = path.join(carpeta, "sintaxis");
fs.mkdirSync(destinoRR, { recursive: true });
for (const [nombre, regla] of reglas) {
  let svg = rr.Diagram(construir(regla)).toString();
  // terminales: rectángulo redondeado verde; no terminales: rectángulo azul
  svg = svg.replace(/<rect([^>]*?)rx="10"([^>]*)>/g, '<rect$1rx="10"$2 fill="#E2EFDA" stroke="#548235">');
  svg = svg.replace(/<rect((?:(?!rx=)[^>])*)>/g, '<rect$1 fill="#D9E2F3" stroke="#1F3864">');
  const ancho = Number(/width="([\d.]+)"/.exec(svg)[1]);
  const alto = Number(/height="([\d.]+)"/.exec(svg)[1]);
  const titulo = `&lt;${nombre}&gt;`;
  const interno = svg.replace(/^<svg[^>]*>/, "").replace(/<\/svg>\s*$/, "");
  const completo = `<svg xmlns="http://www.w3.org/2000/svg" width="${ancho + 10}" height="${alto + 30}" viewBox="0 0 ${ancho + 10} ${alto + 30}">
<style>${ESTILO}</style>
<rect x="0" y="0" width="${ancho + 10}" height="${alto + 30}" fill="white" stroke="none"/>
<text x="8" y="18" style="text-anchor:start; font-family: Arial; font-size: 15px; fill:#1F3864">${titulo}</text>
<g transform="translate(5 24)">${interno}</g></svg>`;
  fs.writeFileSync(path.join(destinoRR, `${nombre}.svg`), completo);
  aPng(completo, path.join(destinoRR, `${nombre}.png`), 2.5);
  console.log("railroad:", nombre);
}
