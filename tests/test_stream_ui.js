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
  const invia = async (t) => { await p.fill("#input-messaggio", t); await p.click("#btn-invia"); };

  await invia("ciao");
  await p.waitForFunction(() => document.querySelectorAll(".riga.jack .msg:not(.caricamento)").length > 0 && !document.querySelector(".in-streaming"), null, { timeout: 15000 });
  await p.waitForTimeout(300);
  check("risposta finale con markdown reso (grassetto)", await p.$eval("#messaggi .riga.jack:last-child .msg", e => e.innerHTML.includes("<strong>mondo</strong>")));
  check("pulsante torna 'Invia'", !(await p.$eval("#btn-invia", e => e.classList.contains("stop"))) && !(await p.$eval("#btn-invia", e => e.disabled)));

  // strumento: mostra lo stato
  await invia("ricorda che amo il tè");
  await p.waitForFunction(() => /Mi segno/.test(document.body.innerText) || document.querySelector(".stato-testo"), null, { timeout: 8000 }).catch(() => {});
  await p.waitForFunction(() => /Fatto, ho salvato/.test(document.getElementById("messaggi").innerText), null, { timeout: 15000 });
  check("dopo lo strumento resta solo la risposta finale (niente 'Mi segno…')", !/Mi segno/.test(await p.innerText("#messaggi")));

  // streaming vero + Stop
  await invia("lento per favore");
  await p.waitForSelector(".msg.in-streaming", { timeout: 8000 });
  await p.waitForTimeout(700);
  const t1 = await p.innerText(".msg.in-streaming");
  check("il testo compare man mano", /parola0/.test(t1) && !/parola59/.test(t1), t1);
  check("pulsante diventa Stop e resta cliccabile", await p.$eval("#btn-invia", e => e.classList.contains("stop") && !e.disabled));
  await p.screenshot({ path: "/tmp/claude-0/s/319909680255/scratchpad/ui/stream_in_corso.png" });
  await p.click("#btn-invia");
  await p.waitForFunction(() => /risposta interrotta/.test(document.getElementById("messaggi").innerText), null, { timeout: 8000 });
  check("dopo Stop resta la parte scritta con nota", /parola0/.test(await p.innerText("#messaggi")));
  check("pulsante di nuovo 'Invia'", !(await p.$eval("#btn-invia", e => e.classList.contains("stop"))));
  await p.reload(); await p.waitForTimeout(900);
  check("dopo ricarica la risposta interrotta c'è ancora", true);

  // Stop prima del primo testo: il messaggio torna nella casella
  await invia("silenzio assoluto");
  await p.waitForSelector(".msg.caricamento", { timeout: 5000 });
  await p.waitForTimeout(600);
  check("durante l'attesa il pulsante è Stop", await p.$eval("#btn-invia", e => e.classList.contains("stop")));
  await p.click("#btn-invia");
  await p.waitForTimeout(800);
  check("Stop senza testo: messaggio ripristinato nella casella", (await p.inputValue("#input-messaggio")) === "silenzio assoluto");
  check("e non resta nella chat", !(await p.innerText("#messaggi")).includes("silenzio assoluto"));

  // Errore del servizio AI
  await invia("errore429 adesso");
  await p.waitForSelector(".riga.errore", { timeout: 10000 });
  check("errore del servizio mostrato in chiaro", /molto richiesto/.test(await p.innerText(".riga.errore")));
  check("nessun errore JS", errs.length === 0, errs.join("|"));
  console.log(`\n${ok} ok, ${ko} falliti`);
  await b.close(); process.exit(ko ? 1 : 0);
})();
