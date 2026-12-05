const { chromium } = require("playwright");
let ok = 0, ko = 0;
const check = (n, c, e) => { if (c) { ok++; console.log("OK  ", n); } else { ko++; console.log("FAIL", n, e ?? ""); } };
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1280, height: 800 }, permissions: ["clipboard-read", "clipboard-write"] });
  const p = await ctx.newPage();
  const errs = []; p.on("pageerror", (e) => errs.push(e.message));
  await p.goto("http://127.0.0.1:8131/");
  await p.fill('input[name="username"]', "lorenzo.cruciani"); await p.fill('input[name="password"]', "testpass");
  await p.click('button[type="submit"]'); await p.waitForURL("**/chat"); await p.waitForTimeout(800);
  await p.click("#btn-nuova-chat"); await p.waitForTimeout(400);
  check("4 suggerimenti visibili nella chat vuota", (await p.$$eval("#suggerimenti button", e => e.filter(x => x.offsetParent).length)) === 4);
  await p.screenshot({ path: "/tmp/claude-0/s/319909680255/scratchpad/ui/benvenuto.png" });
  await p.click('#suggerimenti button:has-text("email formale")');
  await p.waitForFunction(() => document.querySelectorAll(".riga.jack").length > 0 && !document.querySelector(".in-streaming") && !document.querySelector(".msg.caricamento"), null, { timeout: 15000 });
  await p.waitForTimeout(300);
  check("il suggerimento viene inviato", (await p.innerText("#messaggi")).includes("email formale"));
  check("chat non più vuota: suggerimenti nascosti", !(await p.isVisible("#suggerimenti")));
  // copia risposta
  await p.hover(".riga.jack:last-child .msg");
  await p.click(".riga.jack:last-child .btn-copia-risposta");
  await p.waitForTimeout(300);
  const clip = await p.evaluate(() => navigator.clipboard.readText());
  check("Copia mette la risposta negli appunti", clip.includes("Ciao, **mondo**!"), clip);
  check("feedback 'Copiato'", /Copiato/.test(await p.innerText(".btn-copia-risposta")));
  // incolla immagine
  await p.evaluate(() => {
    const dt = new DataTransfer();
    dt.items.add(new File([new Uint8Array([137, 80, 78, 71])], "foto.png", { type: "image/png" }));
    document.getElementById("input-messaggio").dispatchEvent(new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true }));
  });
  await p.waitForTimeout(300);
  check("incolla: allegato mostrato", await p.isVisible("#allegato-anteprima") && /foto\.png/.test(await p.innerText("#allegato-nome")));
  await p.click("#btn-rimuovi-allegato");
  // trascina
  await p.evaluate(() => {
    const dt = new DataTransfer();
    dt.items.add(new File(["ciao"], "nota.txt", { type: "text/plain" }));
    for (const t of ["dragenter", "drop"]) document.dispatchEvent(new DragEvent(t, { dataTransfer: dt, bubbles: true, cancelable: true }));
  });
  await p.waitForTimeout(300);
  check("trascina: allegato mostrato", await p.isVisible("#allegato-anteprima") && /nota\.txt/.test(await p.innerText("#allegato-nome")));
  check("niente bordo di trascinamento rimasto", !(await p.evaluate(() => document.body.classList.contains("trascinando"))));
  check("nessun errore JS", errs.length === 0, errs.join("|"));
  console.log(`\n${ok} ok, ${ko} falliti`); await b.close(); process.exit(ko ? 1 : 0);
})();
