const { chromium } = require("playwright");
const fs = require("fs");
const OUT = "/tmp/claude-0/s/319909680255/scratchpad/ui/";
const URL = "http://127.0.0.1:8126";
let ok = 0, ko = 0;
const check = (n, c, e) => { if (c) { ok++; console.log("OK  ", n); } else { ko++; console.log("FAIL", n, e ?? ""); } };
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1280, height: 800 } });
  const p = await ctx.newPage();
  const errs = [];
  p.on("pageerror", (e) => errs.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/(423|400|401|501)/.test(m.text())) errs.push(m.text()); });
  await p.goto(URL + "/");
  await p.fill('input[name="username"]', "lorenzo.cruciani"); await p.fill('input[name="password"]', "testpass");
  await p.click('button[type="submit"]'); await p.waitForURL("**/chat"); await p.waitForTimeout(800);
  const vis = (s) => p.isVisible(s);
  const invia = async (t, attesa = "card") => {
    await p.fill("#input-messaggio", t); await p.click("#btn-invia");
    if (attesa === "card") await p.waitForSelector(".card-pc", { timeout: 20000 });
    else await p.waitForFunction(() => !document.querySelector(".msg.caricamento") && document.querySelectorAll(".riga.jack").length > 0, null, { timeout: 20000 });
    await p.waitForTimeout(400);
  };
  const apriImp = async (sez) => { await p.click("#btn-utente"); await p.click('#menu-contestuale .voce-menu:has-text("Impostazioni")'); await p.waitForTimeout(250); await p.click(`#impostazioni-nav [data-sezione="${sez}"]`); await p.waitForTimeout(300); };

  // Impostazioni -> Computer e app
  await apriImp("app");
  check("sezione PC disponibile in locale", await vis("#pc-blocco") && /Disponibile/.test(await p.innerText("#pc-nota")));
  check("interruttore spento all'inizio", !(await p.isChecked("#pref-controllo_pc")));
  check("cartelle predefinite mostrate come tali", (await p.innerText("#pc-cartelle-nota")).includes("Per ora"));
  check("browser e profili elencati", /Google Chrome: Lorenzo \(lorenzo@example.com\)/.test(await p.innerText("#pc-browser")), await p.innerText("#pc-browser"));
  await p.fill("#cartella-nuova", "/tmp/jackpc/nonesiste"); await p.click("#btn-aggiungi-cartella"); await p.waitForTimeout(500);
  check("cartella inesistente: errore chiaro", await vis("#cartella-errore") && /non è una cartella valida/.test(await p.innerText("#cartella-errore")));
  await p.fill("#cartella-nuova", "/"); await p.click("#btn-aggiungi-cartella"); await p.waitForTimeout(400);
  check("radice del disco rifiutata", await vis("#cartella-errore"));
  await p.fill("#cartella-nuova", "/tmp/jackpc/Documenti"); await p.click("#btn-aggiungi-cartella"); await p.waitForTimeout(600);
  check("cartella valida aggiunta come chip", (await p.$$eval("#elenco-cartelle-pc .chip", e => e.map(x => x.dataset.cartella))).join() === "/tmp/jackpc/Documenti");
  check("errore sparito", !(await vis("#cartella-errore")));
  await p.click("#btn-scegli-cartella"); await p.waitForTimeout(1500);
  check("'Scegli' senza schermo: messaggio utile, nessun crash", await vis("#cartella-errore"));
  await p.evaluate(() => document.getElementById("pref-controllo_pc").click()); await p.waitForTimeout(500);
  check("interruttore acceso e salvato", await p.isChecked("#pref-controllo_pc"));
  await p.click('#pref-pc_conferma [data-val="sempre"]'); await p.waitForTimeout(300);
  check("nota cambia con il livello", /ogni azione/.test(await p.innerText("#pc-conferma-nota")));
  await p.click('#pref-pc_conferma [data-val="rischiose"]'); await p.waitForTimeout(300);
  await p.screenshot({ path: OUT + "pc_impostazioni.png" });
  await p.reload(); await p.waitForTimeout(900);
  await apriImp("app");
  check("dopo ricarica le scelte restano", await p.isChecked("#pref-controllo_pc") && (await p.$$("#elenco-cartelle-pc .chip")).length === 1 && await p.$eval('#pref-pc_conferma [data-val="rischiose"]', e => e.classList.contains("selezionato")));
  await p.click("#btn-chiudi-impostazioni");

  // Modifica file: rifiuto, poi consenso
  await invia("modifica il voto di matematica nel file voti");
  const testoCard = await p.innerText(".card-pc");
  check("riquadro di conferma con descrizione e pulsanti", /Modificare/.test(testoCard) && /Matematica: 8/.test(testoCard) && await vis('.card-pc button:has-text("Consenti")') && await vis('.card-pc button:has-text("Non ora")'), testoCard);
  check("le azioni di lettura già fatte sono elencate", /Già fatto/.test(testoCard));
  check("file ancora intatto mentre si aspetta", fs.readFileSync("/tmp/jackpc/Documenti/voti.txt", "utf8").startsWith("Matematica: 6"));
  await p.screenshot({ path: OUT + "pc_card.png" });
  await p.click('.card-pc button:has-text("Non ora")');
  await p.waitForFunction(() => !document.querySelector(".msg.caricamento"), null, { timeout: 20000 }); await p.waitForTimeout(400);
  check("rifiuto: file intatto e Jack risponde", fs.readFileSync("/tmp/jackpc/Documenti/voti.txt", "utf8").startsWith("Matematica: 6") && (await p.innerText("#messaggi")).includes("Fatto: ho alzato"));
  check("il riquadro mostra 'Non consentito' e niente pulsanti", /Non consentito/.test(await p.innerText(".card-pc")) && !(await vis(".card-pc-azioni")));

  await p.click("#btn-nuova-chat"); await p.waitForTimeout(500);
  await invia("modifica il voto di matematica nel file voti");
  await p.click('.card-pc button:has-text("Consenti")');
  await p.waitForFunction(() => !document.querySelector(".msg.caricamento") && [...document.querySelectorAll(".riga.jack .msg")].some(m => /Azioni sul PC/.test(m.textContent)), null, { timeout: 20000 }); await p.waitForTimeout(400);
  check("consenso: file davvero modificato", fs.readFileSync("/tmp/jackpc/Documenti/voti.txt", "utf8") === "Matematica: 8\nItaliano: 7\n");
  const t = await p.innerText("#messaggi");
  check("la risposta elenca le azioni eseguite", /Azioni sul PC/.test(t) && /Modificato voti.txt/.test(t));
  check("backup creato", fs.readdirSync("/tmp/jackpc/dati/backup_pc").some(f => f.endsWith("voti.txt")));
  check("la chat prende un titolo", (await p.$$eval(".voce-conversazione .titolo-conv", e => e.map(x => x.textContent))).includes("Voti scuola"));
  await p.screenshot({ path: OUT + "pc_dopo.png" });
  await p.reload(); await p.waitForTimeout(900);
  check("dopo ricarica la risposta c'è ancora", (await p.innerText("#messaggi")).includes("Azioni sul PC"));

  // Browser con account: nessuna conferma
  await p.click("#btn-nuova-chat"); await p.waitForTimeout(500);
  await invia("aprimi chrome con il mio account e cerca offerte lavoro", "risposta");
  const log = fs.readFileSync("/tmp/jackpc/lanciati.log", "utf8").trim().split("\n").map(JSON.parse);
  const l = log[log.length - 1];
  check("Chrome aperto col profilo giusto e la ricerca, senza conferma", !(await vis(".card-pc:has(.card-pc-azioni)")) && l[0] === "/bin/chrome" && l[1] === "--profile-directory=Profile 1" && l[2].includes("offerte+lavoro"), JSON.stringify(l));
  check("risposta con riepilogo", /Azioni sul PC/.test(await p.innerText("#messaggi")) && /Google Chrome/.test(await p.innerText("#messaggi")));

  // Mobile: il riquadro è usabile
  const m = await b.newContext({ viewport: { width: 390, height: 780 }, storageState: await ctx.storageState() });
  const mp = await m.newPage(); mp.on("pageerror", (e) => errs.push("mobile: " + e.message));
  await mp.goto(URL + "/chat"); await mp.waitForTimeout(900);
  await mp.fill("#input-messaggio", "modifica il voto di nuovo"); await mp.click("#btn-invia");
  await mp.waitForSelector(".card-pc", { timeout: 15000 }); await mp.waitForTimeout(300);
  const w = await mp.$eval(".card-pc", e => e.getBoundingClientRect().width);
  check("mobile: riquadro entra nello schermo", w > 250 && w <= 390);
  await mp.screenshot({ path: OUT + "pc_mobile_card.png" });

  check("nessun errore JS", errs.length === 0, errs.join(" | "));
  console.log(`\n${ok} ok, ${ko} falliti`);
  await b.close(); process.exit(ko ? 1 : 0);
})();
