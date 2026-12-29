import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
const pw = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
const chromium = pw.chromium ?? pw.default.chromium;
const dir = process.argv[2]; const only = process.argv[3];
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 658, height: 1000 } });
await page.setContent('<html><body></body></html>');
await page.addScriptTag({ path: join(import.meta.dirname, 'node_modules/mermaid/dist/mermaid.min.js') });
for (const f of readdirSync(dir).filter(f => f.endsWith('.md') && (!only || f.startsWith(only)))) {
  const md = readFileSync(join(dir, f), 'utf8');
  const blocks = [...md.matchAll(/```mermaid\n([\s\S]*?)```/g)].map(m => m[1]);
  let i = 0;
  for (const b of blocks) {
    i++;
    const r = await page.evaluate(async (code) => {
      window.mermaid.initialize({ startOnLoad: false, theme: 'default', securityLevel: 'loose', flowchart: { htmlLabels: true, useMaxWidth: true }, sequence: { useMaxWidth: true }, themeVariables: { fontSize: '14px' } });
      try { const { svg } = await window.mermaid.render('d' + Math.random().toString(36).slice(2), code);
        const d = document.createElement('div'); d.innerHTML = svg; const s = d.querySelector('svg'); const vb = s.viewBox.baseVal; return { w: Math.round(vb.width), h: Math.round(vb.height) }; }
      catch (e) { return { err: String(e).slice(0, 120) }; }
    }, b);
    if (r.err) console.log(f, i, 'ERROR', r.err);
    else { const scale = Math.min(1, 658 / r.w); console.log(f, i, r.w + 'x' + r.h, 'scale', scale.toFixed(2), 'text', (14 * scale).toFixed(1) + 'px', scale < 0.7 ? '  <-- TOO SMALL' : ''); }
  }
}
await browser.close();
