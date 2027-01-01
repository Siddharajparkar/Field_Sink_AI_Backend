# How these PDFs are built

The PDFs in the parent folder are generated from the markdown files in `content/`.
Each markdown file starts with `# Title`; every `## ` heading starts a section; fenced `mermaid` blocks become diagram images.
A file that needs more than about 4.2 A4 pages is split automatically into `_Part1`, `_Part2` and so on (at most 5 pages each, text size kept).

Rebuild (needs Node 22 and a Chromium that Playwright can start):

```powershell
cd docs\System_architecture\_source
npm install
npm install playwright
npx playwright install chromium
node build.mjs content ..\ 
```

`node diag.mjs content` prints how large the text of each diagram will be on the page (it warns below 70 percent).
If Playwright is installed somewhere else, set `PLAYWRIGHT_MODULE` to a `file:///` URL of its `index.mjs`.
`03_Backend_Config_Registry.md` was generated from `config/registry.yaml`; regenerate it when the registry changes.
