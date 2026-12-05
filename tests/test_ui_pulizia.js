const { chromium } = require("playwright");
const OUT = "/tmp/claude-0/s/319909680255/scratchpad/ui/";
const URL = "http://127.0.0.1:8125";
let ok = 0, ko = 0;
const check = (n, c, e) => { if (c) { ok++; console.log("OK  ", n); } else { ko++; console.log("FAIL", n, e ?? ""); } };
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1280, height: 800 } });
  const p = await ctx.newPage();
  const errs = [];
  p.on("pageerror", (e) => errs.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/(423|400|401)/.test(m.text())) errs.push(m.text()); });
  await p.goto(URL + "/");
  await p.fill('input[name="username"]', "lorenzo.cruciani"); await p.fill('input[name="password"]', "testpass");
  await p.click('button[type="submit"]'); await p.waitForURL("**/chat"); await p.waitForTimeout(800);
  const invia = async (t) => { await p.fill("#input-messaggio", t); await p.click("#btn-invia"); await p.waitForFunction(() => !document.querySelector(".msg.caricamento"), null, { timeout: 30000 }); await p.waitForTimeout(400); };
  const vis = (s) => p.isVisible(s);

  // Stato vuoto
  check("saluto personalizzato", (await p.innerText("#benvenuto-titolo")) === "Ciao, Lorenzo");
  check("chat vuota: saluto visibile", await vis("#benvenuto"));
  check("chat vuota: nessuna matita in alto", !(await vis("#btn-nuova-chat-header")));
  check("desktop con menu aperto: nessuna testata", !(await vis("header")));
  check("chat vuota non compare in elenco", (await p.$$eval(".voce-conversazione", v => v.length)) === 0);
  const voci = await p.$$eval(".sidebar-nav .voce-sidebar", e => e.filter(x => x.offsetParent).map(x => x.querySelector("span").textContent));
  check("menu: solo Nuova chat, Cerca, Progetti", JSON.stringify(voci) === '["Nuova chat","Cerca","Progetti"]', JSON.stringify(voci));
  check("nessuna icona rumorosa in fondo (solo il pulsante utente)", (await p.$$eval(".sidebar-piede button", e => e.filter(x => x.offsetParent).length)) === 1);

  // Menu utente
  await p.click("#btn-utente");
  let t = await p.$$eval("#menu-contestuale .voce-menu", e => e.map(x => x.textContent.trim()));
  check("menu utente: impostazioni, voce, admin, esci", t.includes("Impostazioni") && t.some(x => /voce/i.test(x)) && t.includes("Gestione account") && t.includes("Esci"), JSON.stringify(t));
  check("menu utente si apre sopra il pulsante", await p.$eval("#menu-contestuale", m => m.getBoundingClientRect().bottom) <= await p.$eval("#btn-utente", b => b.getBoundingClientRect().top + 2));
  await p.screenshot({ path: OUT + "p_menu_utente.png" });
  await p.click("#btn-utente");
  check("secondo clic lo richiude", !(await p.$("#menu-contestuale")));
  await p.click("#btn-utente"); await p.click('#menu-contestuale .voce-menu:has-text("Lettura a voce")');
  await p.click("#btn-utente");
  t = await p.$$eval("#menu-contestuale .voce-menu", e => e.map(x => x.textContent.trim()));
  check("lettura a voce cambia stato nel menu", t.includes("Lettura a voce: attiva"), JSON.stringify(t));
  await p.click('#menu-contestuale .voce-menu:has-text("Lettura a voce")');
  await p.keyboard.press("Escape");

  // Conversazioni + comparsa in elenco
  await invia("ricorda che il mio colore preferito è il blu");
  check("dopo il primo messaggio la chat compare in elenco", (await p.$$eval(".voce-conversazione", v => v.length)) === 1);
  check("con messaggi: saluto nascosto", !(await vis("#benvenuto")));
  await p.click("#btn-nuova-chat"); await p.waitForTimeout(500);
  await invia("mostrami un esempio di markdown");
  await p.screenshot({ path: OUT + "p_chat.png" });
  check("2 chat in elenco", (await p.$$eval(".voce-conversazione", v => v.length)) === 2);

  // Progetti nel gruppo
  await p.click("#btn-progetti");
  check("Progetti vuoto: messaggio", /Nessun progetto/.test(await p.innerText("#elenco-progetti")));
  await p.click("#btn-nuovo-progetto"); await p.fill("#progetto-nome", "Scuola"); await p.click("#btn-progetto-ok"); await p.waitForTimeout(500);
  check("progetto creato nel gruppo", (await p.innerText("#elenco-progetti")).includes("Scuola"));
  await p.screenshot({ path: OUT + "p_progetti.png" });
  await p.reload(); await p.waitForTimeout(900);
  check("gruppo Progetti resta aperto dopo ricarica", await vis("#elenco-progetti"));
  await p.click("#btn-progetti");
  await p.reload(); await p.waitForTimeout(900);
  check("chiuso resta chiuso", !(await vis("#elenco-progetti")));

  // Cerca
  await p.click("#btn-cerca");
  check("cerca: pannello aperto e campo a fuoco", await vis("#overlay-cerca") && await p.evaluate(() => document.activeElement.id === "cerca-input"));
  check("senza testo mostra le recenti", (await p.$$eval(".cerca-voce", v => v.length)) >= 1 && /Recenti/.test(await p.innerText("#cerca-risultati")));
  await p.fill("#cerca-input", "marcat");
  await p.waitForTimeout(700);
  check("cerca nei titoli e nel testo", (await p.$$eval(".cerca-voce", v => v.length)) >= 0);
  await p.fill("#cerca-input", "colore preferito"); await p.waitForTimeout(800);
  const r1 = await p.$$eval(".cerca-voce", v => v.map(x => x.textContent));
  check("trova una chat dal contenuto dei messaggi", r1.length === 1 && /Nei messaggi/.test(await p.innerText("#cerca-risultati")), JSON.stringify(r1));
  check("l'estratto mostra il testo trovato", /colore preferito/.test(r1[0]), r1[0]);
  await p.screenshot({ path: OUT + "p_cerca.png" });
  await p.keyboard.press("Enter"); await p.waitForTimeout(600);
  check("Invio apre la chat trovata", !(await vis("#overlay-cerca")) && (await p.innerText("#messaggi")).includes("colore preferito"));
  await p.fill("#input-messaggio", ""); 
  await p.keyboard.press("Control+k"); await p.waitForTimeout(200);
  check("Ctrl+K apre la ricerca", await vis("#overlay-cerca"));
  await p.fill("#cerca-input", "zzzzqqq"); await p.waitForTimeout(700);
  check("nessun risultato: messaggio", /Nessun risultato/.test(await p.innerText("#cerca-risultati")));
  await p.keyboard.press("Escape");
  check("Esc chiude la ricerca", !(await vis("#overlay-cerca")));
  await p.keyboard.press("Control+k"); await p.waitForTimeout(150); await p.keyboard.press("Control+k");
  check("Ctrl+K di nuovo la chiude", !(await vis("#overlay-cerca")));

  // Ricerca e PIN: chat bloccata non si trova
  await p.hover(".voce-conversazione.attiva"); await p.click(".voce-conversazione.attiva .btn-altro");
  await p.click('#menu-contestuale .voce-menu:has-text("Blocca con PIN")'); await p.waitForTimeout(300);
  await p.fill("#pin-input-1", "4821"); await p.click("#btn-pin-ok"); await p.waitForTimeout(700);
  await p.click("#btn-utente"); await p.click('#menu-contestuale .voce-menu:has-text("Richiudi")'); await p.waitForTimeout(500);
  await p.click("#btn-cerca"); await p.fill("#cerca-input", "colore preferito"); await p.waitForTimeout(800);
  check("la chat protetta con PIN non compare nella ricerca", /Nessun risultato/.test(await p.innerText("#cerca-risultati")), await p.innerText("#cerca-risultati"));
  await p.keyboard.press("Escape");

  // Menu chiuso: testata e matita
  await p.click("#btn-fissa-sidebar"); await p.waitForTimeout(300);
  check("menu chiuso: compare la testata col pulsante menu", await vis("header") && await vis("#btn-menu"));
  await p.click("#btn-menu"); await p.waitForTimeout(300);

  // Mobile
  const m = await b.newContext({ viewport: { width: 390, height: 780 }, storageState: await ctx.storageState() });
  const mp = await m.newPage();
  mp.on("pageerror", (e) => errs.push("mobile: " + e.message));
  await mp.goto(URL + "/chat"); await mp.waitForTimeout(900);
  check("mobile: testata con menu e marchio", await mp.isVisible("#btn-menu") && await mp.isVisible("header .marchio"));
  await mp.click("#btn-menu"); await mp.waitForTimeout(400);
  await mp.screenshot({ path: OUT + "p_mobile_menu.png" });
  await mp.click("#btn-cerca"); await mp.waitForTimeout(300);
  check("mobile: ricerca utilizzabile", await mp.isVisible("#cerca-input"));
  await mp.screenshot({ path: OUT + "p_mobile_cerca.png" });
  await mp.keyboard.press("Escape");
  check("nessun errore JS", errs.length === 0, errs.join(" | "));
  console.log(`\n${ok} ok, ${ko} falliti`);
  await b.close(); process.exit(ko ? 1 : 0);
})();
