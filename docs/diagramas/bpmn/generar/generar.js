// Genera las imágenes PNG y los PDF (diagrama + narración) de los diagramas BPMN.
// Dibuja cada .bpmn con bpmn-js (el motor de Camunda Modeler) en Chrome sin interfaz.
// Uso: ver README.md de esta carpeta.
const fs = require("fs");
const path = require("path");
const puppeteer = require("puppeteer");

const BASE = path.resolve(__dirname, "..");
const SALIDA_PDF = path.join(BASE, "pdf");
const datos = JSON.parse(fs.readFileSync(path.join(__dirname, "narraciones.json"), "utf8"));
const TOTAL = datos.diagramas.length;

const visor = fs.readFileSync(require.resolve("bpmn-js/dist/bpmn-viewer.production.min.js"), "utf8");
const estilosVisor = ["diagram-js.css", "bpmn-js.css"]
  .map((f) => fs.readFileSync(require.resolve("bpmn-js/dist/assets/" + f), "utf8")).join("\n");

const esc = (t) => t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const md = (t) => esc(t).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");

const CSS = `
  @page { size: 420mm 297mm; margin: 0; }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: "Helvetica Neue", Arial, sans-serif; color: #18222e; }
  .hoja { width: 420mm; height: 297mm; padding: 14mm 16mm; display: flex; flex-direction: column; page-break-after: always; overflow: hidden; }
  .hoja:last-child { page-break-after: auto; }
  header { display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 1.2pt solid #0a3f6e; padding-bottom: 3mm; margin-bottom: 6mm; }
  header h1 { margin: 0; font-size: 22pt; color: #0a3f6e; }
  header p { margin: 1.5mm 0 0; font-size: 11pt; color: #5b6776; }
  header .meta { text-align: right; font-size: 8.5pt; color: #5b6776; line-height: 1.5; }
  .diagrama { flex: 1; display: flex; align-items: center; justify-content: center; min-height: 0; }
  .diagrama svg { width: 100%; height: 100%; }
  .narracion { flex: 1; display: grid; grid-template-columns: 1.55fr 1fr; gap: 10mm; font-size: 10.5pt; line-height: 1.55; }
  h2 { font-size: 10.5pt; letter-spacing: .06em; text-transform: uppercase; color: #0a3f6e; margin: 0 0 2.5mm; }
  .bloque { margin-bottom: 6mm; }
  .bloque p { margin: 0; }
  .chips span { display: inline-block; border: 1px solid #9fb0c3; border-radius: 99px; padding: .6mm 3mm; margin: 0 2mm 2mm 0; font-size: 9pt; }
  ol { margin: 0; padding-left: 6mm; } ol li { margin-bottom: 1.8mm; }
  .reglas { background: #eef3f9; border-left: 3pt solid #0a3f6e; padding: 6mm 7mm; align-self: start; }
  .reglas ul { margin: 0; padding-left: 5mm; } .reglas li { margin-bottom: 2.5mm; }
  .portada { justify-content: center; padding: 30mm 40mm; }
  .portada h1 { font-size: 40pt; color: #0a3f6e; margin: 0; }
  .portada .sub { font-size: 15pt; color: #5b6776; margin: 3mm 0 14mm; }
  .portada ol { font-size: 13pt; line-height: 1.7; }
  .portada .nota { margin-top: 14mm; font-size: 10pt; color: #5b6776; max-width: 260mm; line-height: 1.5; }
`;

function cabecera(n, titulo, sub, tipo) {
  return `<header><div><h1>${n}. ${esc(titulo)}</h1><p>${esc(sub)}</p></div>
    <div class="meta">Sistema WorkFlow Matrícula · UNACH<br>Diagrama ${n} de ${TOTAL} · ${tipo}</div></header>`;
}

function hojas(d, n, svg) {
  const diagrama = `<section class="hoja">${cabecera(n, d.titulo, d.subtitulo, "BPMN 2.0")}
    <div class="diagrama">${svg}</div></section>`;
  const narracion = `<section class="hoja">${cabecera(n, d.titulo + " — narración", "Cómo se lee el diagrama, paso a paso.", "Narración")}
    <div class="narracion"><div>
      <div class="bloque"><h2>Propósito</h2><p>${md(d.proposito)}</p></div>
      <div class="bloque"><h2>Participantes (carriles)</h2><div class="chips">${d.participantes.map((p) => `<span>${esc(p)}</span>`).join("")}</div></div>
      <div class="bloque"><h2>Paso a paso</h2><ol>${d.pasos.map((p) => `<li>${md(p)}</li>`).join("")}</ol></div>
    </div>
    <div class="reglas"><h2>Reglas y casos especiales</h2><ul>${d.reglas.map((r) => `<li>${md(r)}</li>`).join("")}</ul></div>
    </div></section>`;
  return diagrama + narracion;
}

function portada() {
  const p = datos.portada;
  return `<section class="hoja portada"><h1>${esc(p.titulo)}</h1><p class="sub">${esc(p.subtitulo)}</p>
    <ol>${datos.diagramas.map((d) => `<li><strong>${esc(d.titulo)}</strong> — ${esc(d.subtitulo)}</li>`).join("")}</ol>
    <p class="nota">${esc(p.nota)}</p></section>`;
}

const documento = (cuerpo) => `<!doctype html><html><head><meta charset="utf-8"><style>${CSS}</style></head><body>${cuerpo}</body></html>`;

(async () => {
  const navegador = await puppeteer.launch({ args: ["--no-sandbox"] });
  const pagina = await navegador.newPage();
  await pagina.setContent(`<!doctype html><html><head><meta charset="utf-8"><style>${estilosVisor}</style>
    <script>${visor}</script></head><body><div id="lienzo" style="width:3000px;height:2000px"></div></body></html>`);

  const svgs = [];
  for (const d of datos.diagramas) {
    const xml = fs.readFileSync(path.join(BASE, d.archivo + ".bpmn"), "utf8");
    const { svg, avisos } = await pagina.evaluate(async (xml) => {
      document.getElementById("lienzo").innerHTML = "";
      const visor = new BpmnJS({ container: "#lienzo" });
      const { warnings } = await visor.importXML(xml);
      const { svg } = await visor.saveSVG();
      visor.destroy();
      return { svg, avisos: warnings.map((w) => w.message) };
    }, xml);
    if (avisos.length) console.warn(d.archivo, "avisos:", avisos);
    svgs.push(svg);

    // PNG de vista previa (fondo blanco, escala 2)
    const m = svg.match(/width="([\d.]+)" height="([\d.]+)"/);
    const [w, h] = [Math.ceil(+m[1]), Math.ceil(+m[2])];
    const png = await navegador.newPage();
    await png.setViewport({ width: w, height: h, deviceScaleFactor: 2 });
    await png.setContent(`<!doctype html><html><body style="margin:0;background:#fff">${svg}</body></html>`);
    await png.screenshot({ path: path.join(BASE, d.archivo + ".png"), clip: { x: 0, y: 0, width: w, height: h } });
    await png.close();
    console.log("png", d.archivo, w + "x" + h);
  }

  // El SVG se ajusta a su recuadro en el PDF
  const ajustar = (svg) => svg.replace(/width="[\d.]+" height="[\d.]+"/, 'width="100%" height="100%" preserveAspectRatio="xMidYMid meet"');

  const pdf = await navegador.newPage();
  const imprimir = async (html, archivo) => {
    await pdf.setContent(html, { waitUntil: "load" });
    await pdf.pdf({ path: archivo, width: "420mm", height: "297mm", printBackground: true });
    console.log("pdf", path.relative(BASE, archivo));
  };
  let todo = portada();
  for (const [i, d] of datos.diagramas.entries()) {
    const html = hojas(d, i + 1, ajustar(svgs[i]));
    todo += html;
    await imprimir(documento(html), path.join(SALIDA_PDF, d.archivo + ".pdf"));
  }
  await imprimir(documento(todo), path.join(SALIDA_PDF, "diagramas-bpmn-workflow.pdf"));
  await navegador.close();
})();
