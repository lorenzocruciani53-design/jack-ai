const { chromium } = require("playwright");
const OUT = "/tmp/claude-0/s/319909680255/scratchpad/faseb/";
const URL = "http://127.0.0.1:8125";
let ok = 0, ko = 0;
const check = (nome, cond, extra) => { if (cond) { ok++; console.log("OK  ", nome); } else { ko++; console.log("FAIL", nome, extra ?? ""); } };

(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 });
  await ctx.grantPermissions(["notifications"], { origin: URL });
  const p = await ctx.newPage();
  const errs = [];
  p.on("pageerror", (e) => errs.push("pageerror: " + e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/(423|400|401|403|429)/.test(m.text())) errs.push("console: " + m.text()); });
  p.on("dialog", (d) => d.accept());

  await p.goto(URL + "/");
  await p.fill('input[name="username"]', "lorenzo.cruciani");
  await p.fill('input[name="password"]', "testpass");
  await p.click('button[type="submit"]');
  await p.waitForURL("**/chat"); await p.waitForTimeout(700);
  if (await p.isVisible("#overlay-nuova-password")) { await p.fill("#nuova-password", "testpass"); await p.click("#btn-nuova-password-ok"); await p.waitForTimeout(400); if (await p.isVisible("#btn-email-dopo")) await p.click("#btn-email-dopo"); }

  const invia = async (t) => { await p.fill("#input-messaggio", t); await p.click("#btn-invia"); await p.waitForFunction(() => !document.querySelector(".msg.caricamento"), null, { timeout: 60000 }); await p.waitForTimeout(300); };
  const apriImp = async (sez) => { await p.click("#btn-utente"); await p.click('#menu-contestuale .voce-menu:has-text("Impostazioni")'); await p.waitForTimeout(250); if (sez) await p.click(`#impostazioni-nav [data-sezione="${sez}"]`); await p.waitForTimeout(250); };
  const chiudiImp = async () => { await p.click("#btn-chiudi-impostazioni"); await p.waitForTimeout(150); };
  const prefs = async () => (await (await p.request.get(URL + "/api/preferenze")).json()).preferenze;

  // 1) Struttura e navigazione
  await apriImp();
  const sezioni = await p.$$eval("#impostazioni-nav button", bs => bs.map(x => x.dataset.sezione));
  check("8 sezioni nel menu delle impostazioni", sezioni.length === 8, sezioni.join(","));
  let tutte = true;
  for (const s of sezioni) { await p.click(`#impostazioni-nav [data-sezione="${s}"]`); const visibili = await p.$$eval(".pannello-sezione:not([hidden])", e => e.map(x => x.dataset.sezione)); if (visibili.length !== 1 || visibili[0] !== s) tutte = false; }
  check("ogni voce mostra solo la sua sezione", tutte);
  await p.click('#impostazioni-nav [data-sezione="account"]');
  check("account: nome utente", (await p.innerText("#account-utente")) === "lorenzo.cruciani");
  await p.screenshot({ path: OUT + "1_account.png" });

  // 2) Aspetto
  await p.click('#impostazioni-nav [data-sezione="aspetto"]');
  await p.click('.tema-swatch:has-text("Scuro")'); await p.waitForTimeout(200);
  const sfondo = await p.evaluate(() => getComputedStyle(document.body).backgroundColor);
  check("tema Scuro cambia lo sfondo", sfondo !== "rgb(247, 244, 238)", sfondo);
  await p.screenshot({ path: OUT + "2_aspetto_scuro.png" });
  await p.click('#scelta-larghezza [data-val="piena"]');
  check("larghezza 'piena' = 1200px", (await p.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue("--larghezza-chat"))).trim() === "1200px");
  await p.selectOption("#scelta-font-risposte", "monospazio");
  check("carattere risposte impostato", (await p.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue("--font-risposte"))).includes("monospace"));
  await p.selectOption("#scelta-font", "elegante");
  check("carattere interfaccia impostato", (await p.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue("--font-corpo"))).includes("Georgia"));
  await p.uncheck("#opt-animazioni", { force: true }).catch(async () => { await p.click("#opt-animazioni"); });
  check("animazioni spente", (await p.evaluate(() => document.documentElement.dataset.animazioni)) === "off");
  await p.reload(); await p.waitForTimeout(700);
  check("l'aspetto resta dopo ricarica", (await p.evaluate(() => document.documentElement.dataset.animazioni)) === "off" && (await p.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue("--larghezza-chat"))).trim() === "1200px");
  await apriImp("aspetto"); await p.click("#btn-ripristina"); await p.waitForTimeout(200);
  check("ripristina riporta i predefiniti", (await p.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue("--larghezza-chat"))).trim() === "720px" && (await p.evaluate(() => document.documentElement.dataset.animazioni)) === "on");
  await chiudiImp();

  // 3) Funzioni: immagini/video spenti -> Jack non genera
  await apriImp("funzioni");
  await p.click("#pref-immagini_video"); await p.waitForTimeout(400);
  check("funzione 'immagini e video' salvata sul server", (await prefs()).immagini_video === false);
  await p.click('#pref-stile_risposte [data-val="breve"]'); await p.waitForTimeout(300);
  check("stile 'brevi' salvato", (await prefs()).stile_risposte === "breve");
  await chiudiImp();
  await invia("fammi una immagine di una macchina");
  const imgs = await p.$$(".riga.jack img.media-generato");
  check("con immagini spente Jack non genera nulla", imgs.length === 0);
  await apriImp("funzioni"); await p.click("#pref-immagini_video"); await p.waitForTimeout(300);
  check("riaccesa", (await prefs()).immagini_video === true);
  await p.reload(); await p.waitForTimeout(600); await apriImp("funzioni");
  check("le preferenze restano dopo ricarica (stile breve, immagini on)", (await p.isChecked("#pref-immagini_video")) && (await p.$eval('#pref-stile_risposte [data-val="breve"]', e => e.classList.contains("selezionato"))));
  await p.screenshot({ path: OUT + "3_funzioni.png" });

  // 4) Siti consentiti
  await p.click('#impostazioni-nav [data-sezione="internet"]');
  check("nessun sito: messaggio 'nessun limite'", /Nessun limite/.test(await p.innerText("#elenco-siti")));
  await p.fill("#sito-nuovo", "non un sito"); await p.click("#btn-aggiungi-sito"); await p.waitForTimeout(300);
  check("sito non valido → errore", await p.isVisible("#sito-errore"));
  await p.fill("#sito-nuovo", "https://www.Wikipedia.org/wiki/Roma"); await p.press("#sito-nuovo", "Enter"); await p.waitForTimeout(400);
  check("sito aggiunto e normalizzato", (await p.$$eval(".chip", c => c.map(x => x.dataset.sito))).join() === "wikipedia.org");
  await p.screenshot({ path: OUT + "4_internet.png" });
  await p.click('.chip[data-sito="wikipedia.org"] button'); await p.waitForTimeout(400);
  check("sito rimosso", (await prefs()).siti_consentiti.length === 0);
  await p.click("#pref-ricerca_web"); await p.waitForTimeout(300);
  check("ricerca web spenta", (await prefs()).ricerca_web === false);
  await p.click("#pref-ricerca_web"); await p.waitForTimeout(300);
  await chiudiImp();

  // 5) Memoria in Privacy
  await invia("ricorda che il mio colore preferito è il blu");
  await apriImp("privacy");
  check("memoria visibile in Privacy", (await p.$$eval(".voce-memoria", v => v.map(x => x.innerText))).some(t => t.includes("blu")));
  await p.screenshot({ path: OUT + "5_privacy.png" });
  await p.click(".voce-memoria button"); await p.waitForTimeout(400);
  check("ricordo eliminato", /non ricorda ancora nulla/.test(await p.innerText("#elenco-memoria")));
  const dl = await p.request.get(URL + "/api/esporta");
  check("esporta i dati (download JSON)", dl.status() === 200 && /attachment/.test(dl.headers()["content-disposition"]) && (await dl.json()).account.utente === "lorenzo.cruciani");
  check("il pulsante 'Scarica i miei dati' punta all'export", (await p.getAttribute("#btn-esporta", "href")) === "/api/esporta");
  await chiudiImp();

  // 6) Markdown nelle risposte
  await invia("mostrami un esempio di markdown");
  const md = p.locator(".riga.jack .markdown").last();
  check("titolo", (await md.locator(".md-titolo").first().innerText()) === "Titolo grande");
  check("grassetto/corsivo/codice inline", (await md.locator("strong").count()) >= 1 && (await md.locator("em").count()) >= 1 && (await md.locator("p code").count()) >= 1);
  check("elenchi (puntato e numerato)", (await md.locator("ul li").count()) === 2 && (await md.locator("ol li").count()) === 2);
  check("citazione", (await md.locator("blockquote").count()) === 1);
  check("tabella", (await md.locator("table th").count()) === 2 && (await md.locator("table td").count()) === 2);
  const links = await md.locator("a").evaluateAll(a => a.map(x => [x.getAttribute("href"), x.target, x.rel]));
  check("link: solo http(s), si aprono in una scheda nuova e protetti", links.length === 2 && links.every(l => /^https?:/.test(l[0]) && l[1] === "_blank" && /noopener/.test(l[2])), JSON.stringify(links));
  check("blocco di codice con intestazione e Copia", (await md.locator(".blocco-codice .blocco-codice-testa span").innerText()) === "python" && (await md.locator("pre code").innerText()) === 'print("ciao")');
  await md.locator(".btn-copia-codice").click(); await p.waitForTimeout(250);
  check("tasto Copia → 'Copiato!'", (await md.locator(".btn-copia-codice").innerText()) === "Copiato!");
  const xss = await p.evaluate(() => window.__xss);
  check("HTML nel testo non viene eseguito (niente XSS)", xss === undefined && (await md.locator("img[src='x']").count()) === 0 && (await md.locator("script").count()) === 0);
  check("il testo '<script>' resta visibile come testo", (await md.innerText()).includes("<script>"));
  check("javascript: non diventa un link", !links.some(l => /javascript/i.test(l[0])));
  await p.screenshot({ path: OUT + "6_markdown.png", fullPage: false });
  await p.reload(); await p.waitForTimeout(800);
  check("dopo ricarica la risposta resta formattata", (await p.locator(".riga.jack .markdown .blocco-codice").count()) >= 1);
  check("i messaggi dell'utente NON sono formattati", (await p.locator(".riga.utente .markdown").count()) === 0);

  // 7) Notifiche
  await p.evaluate(() => {
    window.__notifiche = [];
    window.Notification = class { constructor(t, o) { window.__notifiche.push([t, o.body]); } static requestPermission() { return Promise.resolve("granted"); } };
    Object.defineProperty(window.Notification, "permission", { get: () => "granted" });
    Object.defineProperty(document, "hidden", { get: () => window.__nascosta === true, configurable: true });
  });
  await apriImp("notifiche");
  await p.click("#opt-notifiche"); await p.waitForTimeout(300);
  check("notifiche attivate", (await p.evaluate(() => localStorage.getItem("jack_notifiche"))) === "1");
  await p.evaluate(() => { window.__nascosta = false; window.notificaRisposta("pagina in primo piano"); });
  check("pagina visibile → nessuna notifica", (await p.evaluate(() => window.__notifiche.length)) === 0);
  await p.evaluate(() => { window.__nascosta = true; window.notificaRisposta("Ecco **fatto**, `ok`"); });
  const n = await p.evaluate(() => window.__notifiche);
  check("pagina in background → notifica con testo pulito", n.length === 1 && n[0][0] === "Jack ha risposto" && n[0][1] === "Ecco fatto, ok", JSON.stringify(n));
  await p.evaluate(() => { window.__nascosta = false; });
  await p.click("#opt-notifiche"); await p.waitForTimeout(200);
  await p.evaluate(() => { window.__nascosta = true; window.notificaRisposta("x"); });
  check("notifiche spente → nessun avviso", (await p.evaluate(() => window.__notifiche.length)) === 1);
  await p.evaluate(() => { window.__nascosta = false; });
  await chiudiImp();

  // 8) Benessere
  await apriImp("benessere");
  await p.selectOption("#opt-pausa", "30"); await p.waitForTimeout(200);
  await p.evaluate(() => window.contaPausaSecondi(1700));
  check("prima del tempo nessun promemoria", !(await p.isVisible("#avviso")));
  await p.evaluate(() => window.contaPausaSecondi(120));
  check("dopo 30 minuti compare il promemoria", /pausa/.test(await p.innerText("#avviso")));
  await p.selectOption("#opt-pausa", "0");
  check("utilizzo di oggi mostrato", /Oggi hai usato Jack/.test(await p.innerText("#benessere-oggi")));
  await chiudiImp();

  // 9) Computer e app
  await apriImp("app");
  check("sezione app: spiega di usare l'icona sul desktop", /icona/.test(await p.innerText("#app-stato")));
  check("sezione app: avvisa che i dati non sono permanenti (nessun database nel test)", /Attenzione/.test(await p.innerText("#app-dati")));
  check("controllo del PC non disponibile su un server non locale (comandi nascosti, motivo mostrato)", !(await p.isVisible("#pc-blocco")) && /Non disponibile/.test(await p.innerText("#pc-nota")));
  await p.screenshot({ path: OUT + "7_app.png" });
  await chiudiImp();

  // 10) Voce condivisa col menu laterale
  await apriImp("funzioni");
  await p.click("#opt-voce"); await p.waitForTimeout(200);
  check("lettura a voce: interruttore e pulsante del menu sono sincronizzati", await p.$eval("#btn-voce", e => e.classList.contains("attivo")));
  await p.click("#opt-voce"); await chiudiImp();

  // 11) Password: errori, pausa, cambio
  await apriImp("account");
  await p.fill("#pw-attuale", "sbagliata"); await p.fill("#pw-nuova", "nuovapass1"); await p.click("#btn-cambia-password"); await p.waitForTimeout(400);
  check("password attuale errata → messaggio", /errata/i.test(await p.innerText("#pw-errore")));
  await p.fill("#pw-attuale", "testpass"); await p.fill("#pw-nuova", "ab"); await p.click("#btn-cambia-password"); await p.waitForTimeout(300);
  check("nuova password troppo corta → messaggio", /corta/i.test(await p.innerText("#pw-errore")));
  await p.fill("#pw-nuova", "nuovapass1"); await p.click("#btn-cambia-password");
  await p.waitForFunction(() => /Password cambiata/.test(document.getElementById("avviso").textContent), null, { timeout: 8000 }).catch(() => {});
  check("password cambiata", /Password cambiata/.test(await p.innerText("#avviso")));
  await chiudiImp();

  // 12) PIN dalle impostazioni
  await apriImp("account");
  check("PIN: pulsante 'Imposta PIN'", (await p.innerText("#btn-gestisci-pin")) === "Imposta PIN");
  await p.click("#btn-gestisci-pin"); await p.fill("#pin-input-1", "4821"); await p.click("#btn-pin-ok"); await p.waitForTimeout(500);
  check("PIN creato dalle impostazioni → 'Cambia PIN'", (await p.innerText("#btn-gestisci-pin")) === "Cambia PIN");
  await chiudiImp();

  // 13) Cancella tutte le chat (con password)
  const prima = await p.$$eval(".voce-conversazione", v => v.length);
  await apriImp("privacy");
  await p.click("#btn-cancella-chat"); await p.waitForTimeout(200);
  await p.fill("#password-campo", "sbagliata"); await p.click("#btn-password-ok"); await p.waitForTimeout(400);
  check("cancella chat: password errata → resta aperto l'errore", await p.isVisible("#password-errore") && (await p.$$eval(".voce-conversazione", v => v.length)) === prima);
  await p.fill("#password-campo", "nuovapass1"); await p.click("#btn-password-ok"); await p.waitForTimeout(900);
  check(`cancella chat: eliminate (prima ${prima}), resta una chat nuova vuota (non in elenco)`, (await p.$$eval(".voce-conversazione", v => v.length)) === 0 && (await p.$$eval(".riga", r => r.length)) === 0);
  await p.screenshot({ path: OUT + "8_dopo_cancella.png" });

  // 14) Mobile
  const m = await b.newContext({ viewport: { width: 390, height: 780 }, deviceScaleFactor: 1, storageState: await ctx.storageState() });
  const mp = await m.newPage();
  mp.on("pageerror", (e) => errs.push("mobile pageerror: " + e.message));
  await mp.goto(URL + "/chat"); await mp.waitForTimeout(900);
  await mp.click("#btn-menu"); await mp.waitForTimeout(300); await mp.click("#btn-utente"); await mp.click('#menu-contestuale .voce-menu:has-text("Impostazioni")'); await mp.waitForTimeout(400);
  await mp.screenshot({ path: OUT + "9_mobile_impostazioni.png" });
  check("mobile: impostazioni a tutto schermo con schede in alto", await mp.isVisible("#impostazioni-nav") && (await mp.$eval(".pannello-impostazioni", e => e.getBoundingClientRect().width)) >= 389);
  await mp.click('#impostazioni-nav [data-sezione="funzioni"]'); await mp.waitForTimeout(200);
  check("mobile: si può cambiare sezione", await mp.isVisible("#pref-memoria"));

  check("nessun errore JS", errs.length === 0, errs.join(" | "));
  console.log(`\n${ok} ok, ${ko} falliti`);
  await b.close();
  process.exit(ko ? 1 : 0);
})();
