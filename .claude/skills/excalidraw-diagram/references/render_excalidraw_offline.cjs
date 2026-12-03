// Node port of the skill's render_excalidraw.py (same template, same screenshot approach)
const { chromium } = require(process.env.PLAYWRIGHT_PATH || "playwright");
const fs = require("fs"), path = require("path"), url = require("url");
(async () => {
  const inp = process.argv[2], tpl = process.argv[3];
  const data = JSON.parse(fs.readFileSync(inp, "utf8"));
  let [x0,y0,x1,y1] = [1e9,1e9,-1e9,-1e9];
  for (const e of data.elements) { const pts = e.points ? e.points.map(p=>[e.x+p[0],e.y+p[1]]) : [[e.x,e.y],[e.x+e.width,e.y+e.height]];
    for (const [x,y] of pts) { x0=Math.min(x0,x); y0=Math.min(y0,y); x1=Math.max(x1,x); y1=Math.max(y1,y); } }
  const b = await chromium.launch({ headless: true });
  const p = await b.newPage({ viewport: { width: Math.min(Math.ceil(x1-x0+160), 2400), height: Math.max(Math.ceil(y1-y0+160), 600) }, deviceScaleFactor: 2 });
  await p.goto(url.pathToFileURL(tpl).href, { waitUntil: "commit", timeout: 120000 });
  await p.waitForFunction("window.__moduleReady === true", null, { timeout: 90000 });
  const r = await p.evaluate(d => window.renderDiagram(d), data);
  if (!r.success) { console.error(r.error); process.exit(1); }
  const out = inp.replace(/\.excalidraw$/, ".png");
  await (await p.$("#root svg")).screenshot({ path: out });
  await b.close(); console.log(out);
})();
