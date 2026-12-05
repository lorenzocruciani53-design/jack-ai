const { chromium } = require("playwright");
let ok = 0, ko = 0;
const check = (n, c, e) => { if (c) { ok++; console.log("OK  ", n); } else { ko++; console.log("FAIL", n, e ?? ""); } };
(async () => {
  const b = await chromium.launch();
  const p = await (await b.newContext({ viewport: { width: 1280, height: 800 } })).newPage();
  const errs = []; p.on("pageerror", (e) => errs.push(e.message));
  await p.goto("http://127.0.0.1:8131/");
  await p.fill('input[name="username"]', "lorenzo.cruciani"); await p.fill('input[name="password"]', "testpass");
  await p.click('button[type="submit"]'); await p.waitForURL("**/chat"); await p.waitForTimeout(800);
  const apri = async () => { await p.click("#btn-utente"); await p.click('#menu-contestuale .voce-menu:has-text("Impostazioni")'); await p.waitForTimeout(250); await p.click('#impostazioni-nav [data-sezione="funzioni"]'); await p.waitForTimeout(400); };
  await apri();
  await p.fill("#pref-istruzioni_personali", "Dammi del tu e usa esempi."); await p.click("#impostazioni-nav [data-sezione='funzioni']"); await p.waitForTimeout(700);
  await p.screenshot({ path: "/tmp/claude-0/s/319909680255/scratchpad/ui/istruzioni.png" });
  await p.reload(); await p.waitForTimeout(900); await apri();
  check("istruzioni salvate e ritrovate dopo la ricarica", (await p.inputValue("#pref-istruzioni_personali")) === "Dammi del tu e usa esempi.");
  check("nessun errore JS", errs.length === 0, errs.join("|"));
  console.log(`\n${ok} ok, ${ko} falliti`); await b.close(); process.exit(ko ? 1 : 0);
})();
