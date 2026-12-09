// Genera docs/informe/informe.pdf desde docs/informe/.informe.html (lo crea `make informe` con pandoc).
// Uso: node scripts/informe.mjs   (necesita Chromium de Playwright en ~/.cache/ms-playwright, igual que capturas.mjs)
import { chromium } from "../web/node_modules/playwright-core/index.mjs";
import { existsSync, readdirSync } from "node:fs";
import { homedir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const RAIZ = join(dirname(fileURLToPath(import.meta.url)), "..");
const HTML = join(RAIZ, "docs/informe/.informe.html");
const PDF = join(RAIZ, "docs/informe/informe.pdf");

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

const navegador = await chromium.launch({ executablePath: ejecutable() });
const page = await navegador.newPage();
await page.goto(pathToFileURL(HTML).href, { waitUntil: "load" });
await page.evaluate(() => Promise.all([document.fonts.ready, ...[...document.images].map((i) => i.decode().catch(() => {}))]));
const rotos = await page.evaluate(() => [...document.images].filter((i) => !i.naturalWidth).map((i) => i.getAttribute("src")));
if (rotos.length) throw new Error("Imágenes sin cargar: " + rotos.join(", "));
const pie = `<div style="font:8px 'DejaVu Sans',sans-serif;color:#555;width:100%;text-align:center;padding:0 16mm">`
  + `Pokédex semántica · Web Semántica y Ontologías · <span class="pageNumber"></span> / <span class="totalPages"></span></div>`;
await page.pdf({ path: PDF, format: "A4", printBackground: true, displayHeaderFooter: true,
  headerTemplate: "<div></div>", footerTemplate: pie, margin: { top: "18mm", bottom: "20mm", left: "16mm", right: "16mm" } });
await navegador.close();
console.log("ok", PDF);
