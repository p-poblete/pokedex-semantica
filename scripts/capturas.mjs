// Capturas y figuras reproducibles para el informe (spec corte 6b).
// Uso: node scripts/capturas.mjs [capturas|figuras]   (sin argumento: ambas)
// Requiere la app en http://localhost:8000 y Fuseki dev en http://127.0.0.1:3030 (make dev).
import { chromium } from "../web/node_modules/playwright-core/index.mjs";
import { existsSync, mkdirSync, readdirSync } from "node:fs";
import { homedir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const RAIZ = join(dirname(fileURLToPath(import.meta.url)), "..");
const APP = process.env.APP_URL ?? "http://localhost:8000";
const FUSEKI = process.env.FUSEKI_UI ?? "http://127.0.0.1:3030";
const CAP = join(RAIZ, "docs/informe/capturas");
const FIG = join(RAIZ, "docs/informe/figuras");
const DIAG = join(RAIZ, "docs/informe/diagramas");
const ALTO_MAX = 1800; // recorte de páginas muy largas

function ejecutable() {
  const base = join(homedir(), ".cache/ms-playwright");
  for (const [d, r] of [["chromium_headless_shell", "chrome-headless-shell-linux64/chrome-headless-shell"], ["chromium", "chrome-linux64/chrome"]]) {
    for (const v of existsSync(base) ? readdirSync(base).filter((x) => x.startsWith(d + "-")).sort().reverse() : []) {
      const p = join(base, v, r);
      if (existsSync(p)) return p;
    }
  }
  throw new Error("No hay Chromium en ~/.cache/ms-playwright");
}

const CARGANDO = /Cargando|Calculando|Consultando|Ejecutando|Sin datos en vivo/;
async function listo(page, extra) {
  await page.waitForLoadState("networkidle");
  await page.waitForFunction((re) => {
    const t = [...document.querySelectorAll(".estado")].map((e) => e.textContent).join(" ");
    return !new RegExp(re).test(t);
  }, CARGANDO.source, { timeout: 30000 });
  if (extra) await extra();
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(400);
}

async function foto(page, nombre, dir = CAP) {
  const alto = await page.evaluate(() => document.documentElement.scrollHeight);
  await page.screenshot({ path: join(dir, nombre), fullPage: true, clip: { x: 0, y: 0, width: 1280, height: Math.min(alto, ALTO_MAX) } });
  console.log("ok", nombre);
}

// La app desplaza el contenido dentro de .lcd (alto fijo = ventana): para ver todo se agranda la ventana
// hasta el alto de .vista + el marco, y se ensancha si una tabla desborda (cabecera mínima: 1280 px).
// Solo en la captura: celdas sin partir, tabla de resultados a todo el ancho y sin recorte de alto (la app no cambia).
const SIN_PARTIR = ".vista td,.vista th,.vista code{white-space:nowrap!important;word-break:normal!important;overflow-wrap:normal!important}"
  + ".qcuerpo{grid-template-columns:minmax(0,1fr)!important}.vista .scroll{max-height:none!important;overflow:visible!important}";
async function ajustarVentana(page, { anchoMin = 1280, anchoMax = 3200 } = {}) {
  let ancho = anchoMin;
  for (let i = 0; i < 2; i++) {
    await page.setViewportSize({ width: ancho, height: 900 });
    const extra = await page.evaluate(() => { const v = document.querySelector(".vista").getBoundingClientRect().right; return Math.max(0, ...[...document.querySelectorAll(".vista table")].map((t) => t.getBoundingClientRect().right - v + 24)); });
    if (!extra) break;
    ancho = Math.min(anchoMax, ancho + extra + 8);
  }
  const marco = await page.evaluate(() => innerHeight - document.querySelector("main.lcd").clientHeight);
  const alto = await page.evaluate(() => document.querySelector(".vista").scrollHeight);
  await page.setViewportSize({ width: ancho, height: Math.min(alto + marco, ALTO_MAX + marco) });
  await page.waitForTimeout(300);
}

async function capturas(browser) {
  mkdirSync(CAP, { recursive: true });
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1, locale: "es-ES" });
  const page = await ctx.newPage();
  const ir = async (hash) => { await page.goto(`${APP}/#${hash}`); await page.reload(); };

  // Pokédex con filtros: tipo Fuego y generación 1
  await ir("/pokedex");
  await page.getByRole("button", { name: "fuego", exact: true }).click();
  await page.locator('label:has-text("Generación") select').selectOption("1");
  await listo(page, () => page.waitForSelector(".activos"));
  await foto(page, "pokedex.png");

  // Ficha de Charizard con el panel en vivo
  await ir("/especie/6");
  await listo(page, () => page.waitForSelector(".vivo img.arte"));
  await foto(page, "ficha.png");

  await ir("/equipos/equipo-demo");
  await listo(page);
  await foto(page, "equipos.png");

  // Análisis: solo el bloque de cobertura defensiva (matriz completa + leyenda), sin el resto de la página
  await ir("/equipos/equipo-demo");
  await listo(page, () => page.waitForSelector("#b-def"));
  await ajustarVentana(page);
  await page.locator("section.bloque:has(#b-def)").screenshot({ path: join(CAP, "analisis.png") });
  console.log("ok", "analisis.png");
  await page.setViewportSize({ width: 1280, height: 900 });

  await ir("/razonamiento");
  await listo(page, () => page.waitForSelector("#b-deduc"));
  await foto(page, "razonamiento.png");

  // Consultas 1..10 con el equipo demo
  await ir("/consultas");
  await listo(page, () => page.waitForSelector(".cons .lista button"));
  await page.addStyleTag({ content: SIN_PARTIR });
  const n = await page.locator(".cons .lista button").count();
  for (let i = 0; i < n; i++) {
    await page.setViewportSize({ width: 1600, height: 900 });
    await page.locator(".cons .lista button").nth(i).click();
    const sel = page.locator(".qcab select");
    if (await sel.count()) await sel.selectOption("equipo-demo");
    const ejecutar = page.locator(".qcab .btn.prim");
    if (await ejecutar.count()) {
      await ejecutar.click();
      await page.waitForFunction(() => document.querySelector(".qcab .btn.prim")?.textContent?.includes("Ejecutar ·"), null, { timeout: 60000 });
      await page.waitForFunction(() => !document.querySelector("#b-res")?.closest("section")?.querySelector(".estado:not(.error)"), null, { timeout: 60000 });
    }
    await listo(page);
    await ajustarVentana(page, { anchoMin: 1600 });
    await page.screenshot({ path: join(CAP, `consulta-${String(i + 1).padStart(2, "0")}.png`) });
    console.log("ok", `consulta-${String(i + 1).padStart(2, "0")}.png`);
  }
  await page.setViewportSize({ width: 1280, height: 900 });

  // UI de Fuseki: conteo de triples por grafo
  await page.goto(`${FUSEKI}/#/dataset/pokedex/query`);
  await page.waitForSelector(".CodeMirror");
  const q = "SELECT ?grafo (COUNT(*) AS ?triples)\nWHERE { GRAPH ?grafo { ?s ?p ?o } }\nGROUP BY ?grafo\nORDER BY ?grafo";
  await page.evaluate((t) => document.querySelector(".CodeMirror").CodeMirror.setValue(t), q);
  await page.locator(".yasqe_queryButton").click();
  await page.waitForSelector(".yasr_results tbody tr", { timeout: 30000 });
  await page.addStyleTag({ content: ".toast-container{display:none!important}" }); // oculta el aviso 403 del UI de Fuseki
  await page.waitForTimeout(600);
  await foto(page, "fuseki.png");
  await ctx.close();
}

async function figuras(browser) {
  mkdirSync(FIG, { recursive: true });
  for (const n of ["arquitectura", "ontologia", "grafo"]) {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 2 });
    const page = await ctx.newPage();
    await page.goto(pathToFileURL(join(DIAG, `${n}.svg`)).href);
    await page.locator("svg").first().screenshot({ path: join(FIG, `${n}.png`) });
    console.log("ok", `${n}.png`);
    await ctx.close();
  }
}

const modo = process.argv[2];
const browser = await chromium.launch({ executablePath: ejecutable() });
try {
  if (!modo || modo === "figuras") await figuras(browser);
  if (!modo || modo === "capturas") await capturas(browser);
} finally {
  await browser.close();
}
