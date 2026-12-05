const { chromium } = require("playwright");
const fs = require("fs");
let ok = 0, ko = 0;
const check = (n, c, e) => { if (c) { ok++; console.log("OK  ", n); } else { ko++; console.log("FAIL", n, e ?? ""); } };
(async () => {
  const b = await chromium.launch();
  const p = await (await b.newContext({ viewport: { width: 1280, height: 800 }, acceptDownloads: true })).newPage();
  const errs = []; p.on("pageerror", (e) => errs.push(e.message));
  await p.goto("http://127.0.0.1:8131/");
  await p.fill('input[name="username"]', "lorenzo.cruciani"); await p.fill('input[name="password"]', "testpass");
  await p.click('button[type="submit"]'); await p.waitForURL("**/chat"); await p.waitForTimeout(800);
  await p.click("#btn-nuova-chat"); await p.waitForTimeout(300);
  await p.fill("#input-messaggio", "ciao per esportare"); await p.click("#btn-invia");
  await p.waitForFunction(() => document.querySelectorAll(".riga.jack .btn-copia-risposta").length > 0, null, { timeout: 15000 });
  await p.waitForTimeout(500);
  const voce = p.locator(".voce-conversazione").first();
  await voce.hover();
  await voce.locator(".btn-menu-conv, .btn-altro, button").last().click();
  await p.click('#menu-contestuale .voce-menu:has-text("Esporta")');
  const dl = await p.waitForEvent("download", { timeout: 8000 }).catch(() => null);
  check("parte il download", !!dl);
  if (dl) {
    const path = "/tmp/export_test.md"; await dl.saveAs(path);
    const t = fs.readFileSync(path, "utf8");
    check("nome file .md", /\.md$/.test(dl.suggestedFilename()), dl.suggestedFilename());
    check("contiene titolo, 'Tu', 'Jack' e i testi", t.startsWith("# ") && t.includes("## Tu") && t.includes("ciao per esportare") && t.includes("## Jack") && t.includes("Ciao, **mondo**!"), t);
  }
  check("nessun errore JS", errs.length === 0, errs.join("|"));
  console.log(`\n${ok} ok, ${ko} falliti`); await b.close(); process.exit(ko ? 1 : 0);
})();
