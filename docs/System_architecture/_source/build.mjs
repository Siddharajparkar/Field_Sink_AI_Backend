// Builds the System_architecture PDFs from Markdown (Mermaid diagrams are drawn in Chromium).
// Usage: node build.mjs <contentDir> <outDir> [onlyFileStem]
import { readFileSync, readdirSync, mkdirSync, writeFileSync } from 'node:fs';
import { join, basename } from 'node:path';
import { pathToFileURL } from 'node:url';
import { marked } from 'marked';
import { PDFDocument } from 'pdf-lib';
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');

const [contentDir, outDir, only] = process.argv.slice(2);
mkdirSync(outDir, { recursive: true });
const MERMAID = pathToFileURL(join(import.meta.dirname, 'node_modules/mermaid/dist/mermaid.min.js')).href;
const PAGE_PX = 986, MAX_PAGES = 5;

const CSS = `
@page { size: A4; margin: 18mm 18mm 20mm 18mm; }
* { box-sizing: border-box; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 11pt; line-height: 1.45; color: #1b2430; margin: 0; }
h1 { font-size: 21pt; margin: 0 0 4px; color: #12305f; } .sub { color: #5b6675; font-size: 10pt; margin: 0 0 14px; }
h2 { font-size: 15pt; margin: 18px 0 6px; color: #12305f; border-bottom: 2px solid #dbe5f3; padding-bottom: 3px; break-after: avoid; }
h3 { font-size: 12pt; margin: 12px 0 4px; color: #1f4f99; break-after: avoid; }
p { margin: 5px 0 7px; } ul, ol { margin: 4px 0 8px; padding-left: 22px; } li { margin: 2px 0; }
code { font-family: Consolas, "Courier New", monospace; font-size: 9.5pt; background: #eef2f8; padding: 0 3px; border-radius: 3px; overflow-wrap: anywhere; }
pre { background: #f3f5f9; border: 1px solid #dbe1ea; border-radius: 5px; padding: 8px 10px; font-size: 9pt; white-space: pre-wrap; overflow-wrap: anywhere; break-inside: avoid; }
pre code { background: none; padding: 0; font-size: 9pt; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 10px; font-size: 10pt; table-layout: fixed; }
th, td { border: 1px solid #cfd8e6; padding: 4px 6px; vertical-align: top; text-align: left; overflow-wrap: anywhere; word-break: break-word; }
th { background: #e8eef8; } tr { break-inside: avoid; }
.mermaid { text-align: center; margin: 10px 0 12px; break-inside: avoid; }
.mermaid svg { max-width: 100%; height: auto; }
blockquote { margin: 6px 0; padding: 4px 10px; border-left: 4px solid #f0b429; background: #fff8e6; }
.sec { break-inside: auto; }
`;

function mdToHtml(md) {
  const r = new marked.Renderer();
  r.code = ({ text, lang }) => lang === 'mermaid'
    ? `<div class="mermaid">${text.replace(/&/g, '&amp;').replace(/</g, '&lt;')}</div>`
    : `<pre><code>${text.replace(/&/g, '&amp;').replace(/</g, '&lt;')}</code></pre>`;
  return marked.parse(md, { renderer: r, gfm: true });
}

function units(body) {
  // sections by "## "; a section taller than the budget is cut at "### "
  const secs = body.split(/^(?=## )/m).filter((s) => s.trim());
  return secs;
}

async function render(browser, html) {
  const page = await browser.newPage({ viewport: { width: 658, height: 1000 } });
  await page.setContent(html, { waitUntil: 'load' });
  await page.addScriptTag({ path: join(import.meta.dirname, 'node_modules/mermaid/dist/mermaid.min.js') });
  await page.evaluate(async () => {
    window.mermaid.initialize({ startOnLoad: false, theme: 'default', securityLevel: 'loose', flowchart: { htmlLabels: true, useMaxWidth: true }, sequence: { useMaxWidth: true }, themeVariables: { fontSize: '14px' } });
    await window.mermaid.run({ querySelector: '.mermaid' });
  });
  return page;
}

const shell = (title, inner) => `<!doctype html><html><head><meta charset="utf-8"><style>${CSS}</style></head><body>${inner}</body></html>`;

async function heights(browser, secs) {
  const html = shell('m', secs.map((s, i) => `<div class="sec" id="s${i}">${mdToHtml(s)}</div>`).join(''));
  const page = await render(browser, html);
  const h = await page.evaluate(() => [...document.querySelectorAll('.sec')].map((e) => e.getBoundingClientRect().height));
  await page.close();
  return h;
}

function chunk(secs, hs, budget) {
  const parts = []; let cur = [], used = 0;
  secs.forEach((s, i) => {
    if (cur.length && used + hs[i] > budget) { parts.push(cur); cur = []; used = 0; }
    cur.push(s); used += hs[i];
  });
  if (cur.length) parts.push(cur);
  return parts;
}

async function pdfOf(browser, title, parts, idx, total) {
  const head = `<h1>${title}</h1><p class="sub">FieldServe AI system architecture${total > 1 ? ` · Part ${idx + 1} of ${total}` : ''}</p>`;
  const html = shell(title, head + parts.map((s) => `<div class="sec">${mdToHtml(s)}</div>`).join(''));
  const page = await render(browser, html);
  const overflow = await page.evaluate(() => [...document.querySelectorAll('pre, table, svg')].filter((e) => e.scrollWidth > e.clientWidth + 2 || e.getBoundingClientRect().right > 660).map((e) => e.tagName + ':' + (e.textContent || '').slice(0, 40)));
  const buf = await page.pdf({ format: 'A4', printBackground: true, displayHeaderFooter: true, margin: { top: '18mm', bottom: '20mm', left: '18mm', right: '18mm' },
    headerTemplate: '<span></span>', footerTemplate: `<div style="font-size:8pt;width:100%;text-align:center;color:#778">${title.replace(/</g, '&lt;')}${total > 1 ? ` · Part ${idx + 1}/${total}` : ''} · page <span class="pageNumber"></span> of <span class="totalPages"></span></div>` });
  await page.close();
  const pages = (await PDFDocument.load(buf)).getPageCount();
  return { buf, pages, overflow };
}

const browser = await chromium.launch();
const files = readdirSync(contentDir).filter((f) => f.endsWith('.md') && (!only || f.startsWith(only))).sort();
const report = [];
for (const f of files) {
  const stem = basename(f, '.md');
  const md = readFileSync(join(contentDir, f), 'utf8');
  const title = (md.match(/^# (.+)$/m) || [, stem])[1];
  const body = md.replace(/^# .+\n/, '');
  const secs = units(body);
  const hs = await heights(browser, secs);
  let budget = PAGE_PX * 4.2, parts, out;
  for (let tries = 0; tries < 6; tries++) {
    parts = chunk(secs, hs, budget);
    const results = [];
    for (let i = 0; i < parts.length; i++) results.push(await pdfOf(browser, title, parts[i], i, parts.length));
    if (results.every((r) => r.pages <= MAX_PAGES)) { out = results; break; }
    budget *= 0.85;
  }
  if (!out) throw new Error('could not fit ' + stem);
  out.forEach((r, i) => {
    const name = parts.length > 1 ? `${stem}_Part${i + 1}.pdf` : `${stem}.pdf`;
    writeFileSync(join(outDir, name), r.buf);
    report.push(`${name}: ${r.pages} pages${r.overflow.length ? ' OVERFLOW ' + JSON.stringify(r.overflow) : ''}`);
  });
}
await browser.close();
console.log(report.join('\n'));
