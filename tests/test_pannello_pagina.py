"""Il pannello di Jack Code nella pagina vera (static/pannello-browser.js + jackcode.js), con un programma per Windows finto dietro:
sezioni, schede del browser, indirizzo, posto del riquadro, menu sopra, terminale e attivita' in background."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pagina_vera  # noqa: E402

SCENARI = r'''
const J = (d, s = 200) => new Response(JSON.stringify(d), { status: s, headers: { "Content-Type": "application/json" } });
S.su["/api/code/pc"] = () => J({ pc: [{ id: "p1", nome: "PC", acceso: true, versione: "20" }] });
S.su["/api/code/file"] = () => J({ file: [], cartelle: [] });
S.su["/api/code/modifiche"] = () => J({ file: [] });
const prog = {}; let nP = 0;
S.su["/api/code/editor"] = async (init) => {
  const b = JSON.parse(init.body);
  if (b.azione === "attivita_avvia") { prog[++nP] = { n: nP, comando: b.comando, accesa: true, codice: null, fermata: false, secondi: 1, ultima: "", indirizzo: b.comando.includes("server") ? "http://localhost:4567/" : "", testo: "ciao\n" }; return J({ ok: true, ...prog[nP], da: 0, a: 5 }); }
  if (b.azione === "attivita_elenco") return J({ ok: true, attivita: Object.values(prog) });
  const p = prog[b.numero];
  if (!p) return J({ ok: true, voci: [], file: [], testo: "" });
  if (b.azione === "attivita_ferma") { p.accesa = false; p.fermata = true; return J({ ok: true, ...p }); }
  if (b.azione === "attivita_scrivi") { p.testo += "letto " + b.testo + "\n"; return J({ ok: true }); }
  await pausa(30);
  if (p.comando === "echo ciao") { p.accesa = false; p.codice = 0; }
  return J({ ok: true, ...p, testo: p.testo.slice(b.da), da: b.da, a: p.testo.length });
};
// il programma per Windows
const W = window.W = { chiesti: [], schede: {}, n: 0 };
const manda = (n, x = {}) => { Object.assign(W.schede[n], x); window.jackBrowser({ che: "scheda", ...W.schede[n] }); };
let chatW = "";
const ponte = { collega_pc: 1, stato_pc: async () => ({ pc_id: "p1", configurato: true, stato: "collegato", utente: "" }), browser: async (c) => {
  W.chiesti.push(c);
  if (c.fai === "sessione") { chatW = c.chat; const s = Object.values(W.schede).filter((x) => x.chat === c.chat); return { ok: true, davanti: s.at(-1)?.n || 0 }; }
  if (c.fai === "nuova") { const n = ++W.n; for (const x of Object.values(W.schede)) x.davanti = false;
    W.schede[n] = { n, chat: chatW, titolo: "", url: "", icona: "", carica: false, errore: "", indietro: false, avanti: false, davanti: true, jack: false };
    manda(n, { url: c.url || "" }); return { ok: true, n }; }
  if (c.fai === "vai") manda(c.n, { url: "https://www.google.com/search?q=" + encodeURIComponent(c.url), titolo: c.url + " - Cerca", indietro: true });
  if (c.fai === "scegli") { for (const x of Object.values(W.schede)) x.davanti = x.n === c.n; manda(c.n); }
  if (c.fai === "chiudi") { const s = W.schede[c.n]; delete W.schede[c.n]; window.jackBrowser({ che: "chiusa", n: c.n, chat: s.chat, davanti: Object.values(W.schede).at(-1)?.n || 0 }); }
  if (c.fai === "svuota") { for (const n of Object.keys(W.schede)) await ponte.browser({ fai: "chiudi", n: +n }); return { ok: !W.rotto }; }
  if (c.fai === "foto") return { ok: true, foto: "data:image/gif;base64,R0lGODlhAQABAAAAACw=" };
  return { ok: true };
} };
const ultimo = (fai) => W.chiesti.filter((c) => c.fai === fai).at(-1);

await finche(() => document.body.classList.contains("code-home") && S.mandate !== null, 5000);
const voci = () => tutti("#menu-contestuale .voce-menu").map((b) => b.textContent.trim());
const menu = async (apre, voce) => { apre.click(); await finche(() => voci().length); const tutte = voci(); if (voce) tutti("#menu-contestuale .voce-menu").find((b) => b.textContent.trim() === voce).click(); return tutte; };
await pausa(1500);  // la pagina ha finito di aprirsi: adesso si entra in una sessione
uno("#novita")?.remove();
const mc = await menu(uno("#btn-pannello-pc"), "File");
ver(mc.join() === "Browser,Modifiche,File,Terminale,Attività in background" && await finche(() => !uno("#pannello-pc").hidden), "nella schermata iniziale ci sono gia' tutte le sezioni", mc);
ver(!tutti("button").some((b) => /accanto/i.test(b.title + (b.getAttribute("aria-label") || "") + (b.dataset.tip || ""))), "niente pulsante per una sessione accanto");
const pCasa = uno("#pannello-pc");
for (const [v, parte] of [["Browser", ".pp-anteprima"], ["Modifiche", ".pp-modifiche"], ["Terminale", ".pt"], ["Attività in background", ".pa"]]) {
  await menu(uno("#btn-pannello-pc"), v);
  ver(await finche(() => !pCasa.hidden && !pCasa.querySelector(parte).hidden && pCasa.querySelector(parte).textContent.trim()), "si apre anche prima di scrivere: " + v, pCasa.querySelector(parte).textContent);
}
// il primo comando nel terminale fa nascere la sessione, e quello che scrivevi a Jack resta
let nata = null;
S.su["/api/code/sessioni"] = (init) => { nata = JSON.parse(init.body); return J({ id: "s0", name: "echo ciao", tipo: "codice", code: "sessione", luogo: { pc: "p1", pc_nome: "PC", cartella: "C:\\spazio", tipo: "sessione" } }); };
const nuovaVera = window.nuovaConversazione;
window.nuovaConversazione = async (id) => { conversazioneAttivaId = "Z"; uno("#input-messaggio").value = ""; window.dispatchEvent(new CustomEvent("jack-progetto", { detail: { id, nome: "echo ciao", luogo: { pc: "p1", pc_nome: "PC", cartella: "C:\\spazio", tipo: "sessione" } } })); };
await menu(uno("#btn-pannello-pc"), "Terminale");
uno("#input-messaggio").value = "stavo scrivendo";
pCasa.querySelector(".pt-riga input").value = "echo ciao";
pCasa.querySelector(".pt-riga").requestSubmit();
ver(await finche(() => pCasa.querySelector(".pt-uscita").textContent.includes("ciao\n")), "un comando dalla schermata iniziale parte subito", [nata, pCasa.querySelector(".pt-uscita").textContent]);
ver(nata?.pc === "p1" && !pCasa.hidden && !pCasa.querySelector(".pt").hidden && uno("#input-messaggio").value === "stavo scrivendo", "nella sua sessione, col terminale ancora aperto", [nata, uno("#input-messaggio").value]);
window.nuovaConversazione = nuovaVera;
uno("#input-messaggio").value = "";
delete prog[nP]; nP = 0;
pCasa.querySelector('[data-vista="attivita"]').click();
await menu(uno("#btn-pannello-pc"), "Terminale");
conversazioneAttivaId = "A";
window.dispatchEvent(new CustomEvent("jack-progetto", { detail: { id: "s1", nome: "Prova", luogo: { pc: "p1", pc_nome: "PC", cartella: "C:\\prova", tipo: "cartella" } } }));
await pausa(300);
document.documentElement.dataset.animazioni = "off";
uno("#novita")?.remove();  // il giro delle novita' starebbe davanti a tutto (e il browser, giustamente, si toglierebbe)
const pan = uno("#pannello-pc"), vista = (v) => pan.querySelector(`[data-vista="${v}"]`);
ver(!uno("#btn-editor-code") && !document.querySelector("header").textContent.includes("Editor"), "niente piu' Editor in alto");
if (!pan.hidden) pan.querySelector(".pp-chiudi").click();
const m = await menu(uno("#btn-pannello-pc"), "File");
ver(m.join() === "Browser,Modifiche,File,Terminale,Attività in background", "un pulsante solo, col menu delle sezioni", m);
ver(await finche(() => !pan.hidden && vista("codice").closest(".selezionato")), "e si apre quella scelta");
await menu(uno("#btn-pannello-pc"), "File");
ver(await finche(() => pan.hidden), "scelta di nuovo si richiude");
await menu(uno("#btn-pannello-pc"), "Browser");
await finche(() => !pan.hidden);
ver(uno("#btn-schermo-code").hidden, "un PC solo: niente schermo da guardare");
window.dispatchEvent(new CustomEvent("jack-schermo-pc", { detail: JSON.stringify({ pc: "p1", nome: "PC" }) }));
await pausa(50);
ver(!uno(".code-tendina"), "e al computer non si apre da solo");
S.su["/api/code/pc"] = () => J({ pc: [{ id: "p1", nome: "PC", acceso: true, versione: "20" }, { id: "p2", nome: "Ufficio", acceso: true, versione: "20" }] });
S.su["/api/code/schermo"] = () => J({ img: "", h: "x" });
await JackCode.caricaPc();
ver(await finche(() => !uno("#btn-schermo-code").hidden), "con un altro PC acceso c'e'");
uno("#btn-schermo-code").click();
ver(await finche(() => uno(".code-tendina")), "si apre quando lo chiedi");
uno(".ct-chiudi").click();
ver(await finche(() => !uno(".code-tendina")), "e la x lo chiude");
ver([...pan.querySelectorAll("[data-vista]")].map((b) => b.textContent.trim()).join() === "Browser,Modifiche,File,Terminale,Attività", "le sezioni, tutte da subito", [...pan.querySelectorAll("[data-vista]")].map((b) => b.textContent));
ver(!pan.classList.contains("browser-vero") && getComputedStyle(pan.querySelector(".pp-foglio")).display !== "none", "senza il programma: l'anteprima di prima");

vista("anteprima").click();
window.pywebview = { api: ponte };
window.dispatchEvent(new Event("pywebviewready"));
ver(await finche(() => pan.classList.contains("browser-vero")), "col programma: il browser vero");
uno("#btn-schermo-code").click();
ver(await finche(() => uno(".code-tendina .ct-pc")?.textContent === "Ufficio"), "nel programma si sa qual e' il tuo: resta solo l'altro", uno(".code-tendina .ct-pc")?.textContent);
uno(".ct-chiudi").click();
await finche(() => !uno(".code-tendina"));
ver(await finche(() => !pan.querySelector(".pb-casa").hidden), "nessuna scheda: si puo' subito cercare");
const campo = pan.querySelector(".pb-barra input");
campo.value = "meteo domani";
pan.querySelector(".pb-barra").requestSubmit();
ver(await finche(() => W.schede[1]), "scrivo e parte una scheda", W.chiesti);
ver(ultimo("nuova").url === "meteo domani", "con quello che ho scritto", ultimo("nuova"));
manda(1, { url: "https://www.google.com/search?q=meteo", titolo: "meteo domani", indietro: true });
ver(await finche(() => campo.value.includes("google.com") && pan.querySelector(".pb-scheda .pb-nome").textContent === "meteo domani"), "titolo e indirizzo", campo.value);
ver(!pan.querySelector('[data-fai="indietro"]').disabled && pan.querySelector('[data-fai="avanti"]').disabled, "frecce giuste");
await pausa(400);
const r = pan.querySelector(".pb-area").getBoundingClientRect(), p = ultimo("posto");
ver(p && Math.abs(p.x - r.left) < 1 && Math.abs(p.w - r.width) < 1 && Math.abs(p.h - r.height) < 1 && !p.coperto && r.height > 200, "il motore sta esattamente nel riquadro", [p, r.toJSON()]);
await finche(() => ultimo("foto"));
await pausa(50);

const mb = await menu(pan.querySelector('[data-fai="altro"]'));
ver(mb.join() === "Apri nel tuo browser,Esci da tutti i siti", "il menu del Browser: due voci", mb);
ver(await finche(() => ultimo("posto").coperto === true), "menu aperto sopra: il motore si toglie", ultimo("posto"));
ver(pan.querySelector(".pb-area").classList.contains("coperta"), "e al suo posto c'e' la foto");
document.body.dispatchEvent(new PointerEvent("pointerdown", { bubbles: true })); document.body.click(); document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
ver(await finche(() => ultimo("posto").coperto === false), "chiuso il menu: torna", ultimo("posto"));
const guidaAccesa = (si) => { window.GuidaJack.attiva = si; window.dispatchEvent(new Event("jack-guida-stato")); };
guidaAccesa(true);
ver(await finche(() => ultimo("posto").coperto === true, 150), "una guida sui pulsanti di Jack: il riquadro e la scritta passerebbero sotto al sito, che si toglie subito", ultimo("posto"));
guidaAccesa(false);
ver(await finche(() => ultimo("posto").coperto === false, 150), "finita la guida: torna", ultimo("posto"));

pan.querySelector(".pb-piu").click();
ver(await finche(() => tutti(".pb-scheda").length === 2), "una seconda scheda");
tutti(".pb-scheda")[0].click();
ver(await finche(() => ultimo("scegli")?.n === 1), "si torna alla prima");
tutti(".pb-scheda")[1].querySelector(".pb-x").click();
ver(await finche(() => tutti(".pb-scheda").length === 1), "e l'altra si chiude");
window.jackBrowser({ che: "scheda", n: 9, chat: "B", titolo: "altra chat", url: "https://a.it", davanti: true });
await pausa(100);
ver(tutti(".pb-scheda").length === 1, "le schede di un'altra chat non si vedono");

await menu(pan.querySelector('[data-fai="altro"]'), "Esci da tutti i siti");
await finche(() => uno(".finestra-app .btn-confermo"));
uno(".finestra-app .btn-confermo").click();
ver(await finche(() => ultimo("svuota") && !tutti(".pb-scheda").length && !pan.querySelector(".pb-casa").hidden), "Esci: niente piu' schede aperte", tutti(".pb-scheda").length);
ver(await finche(() => uno("#avviso")?.textContent.includes("Sei uscito")), "e lo dice", uno("#avviso")?.textContent);
pan.querySelector(".pb-piu").click();
await finche(() => tutti(".pb-scheda").length === 1);

vista("terminale").click();
ver(await finche(() => ultimo("posto").w === 0), "in un'altra sezione il motore sparisce", ultimo("posto"));
const comando = async (t) => { pan.querySelector(".pt-riga input").value = t; pan.querySelector(".pt-riga").requestSubmit(); };
const scritto = () => pan.querySelector(".pt-uscita").textContent;
comando("echo ciao");
ver(await finche(() => scritto().includes("ciao\n") && pan.querySelector(".pt-stop").hidden), "un comando nel terminale", scritto());
comando("python server.py");
ver(await finche(() => !pan.querySelector(".pt-stop").hidden), "un programma che resta acceso si puo' fermare");
comando("si");
ver(await finche(() => scritto().includes("letto si")), "e gli si risponde", scritto());

const nomi = tutti("#pannello-pc .pp-scheda-vista").map((x) => x.textContent.replace(/\d+$/, ""));
ver(nomi.join() === "Browser,Modifiche,File,Terminale,Attività" && !pan.querySelector(".pp-scheda-vista button + button"), "nel pannello le cinque sezioni si leggono sempre tutte, e nessuna ha una x per toglierla", nomi);
vista("attivita").click();
ver(await finche(() => tutti(".pa-voce").length === 2), "attivita' in background", pan.querySelector(".pa").textContent);
ver(vista("attivita").querySelector(".pp-conta")?.textContent === "1", "quante sono accese");
uno(".pa-voce.accesa .pa-azioni button").click();
ver(await finche(() => ultimo("nuova").url === "http://localhost:4567/"), "un server si apre nel browser", ultimo("nuova"));
ver(await finche(() => vista("anteprima").closest(".selezionato")), "e il browser viene davanti");
vista("attivita").click();
await pausa(50);
ver(vista("attivita").closest(".selezionato") && vista("anteprima") && !vista("anteprima").closest(".selezionato"), "una sezione aperta non fa sparire le altre");

// Jack apre da solo una sezione, e riparte quando un programma e' finito
const apri = (x) => window.dispatchEvent(new CustomEvent("jack-sezione", { detail: JSON.stringify(x) }));
pan.querySelector(".pp-chiudi").click();
apri({ sezione: "modifiche" });
ver(await finche(() => !pan.hidden && vista("modifiche").closest(".selezionato")), "Jack apre le modifiche, anche a pannello chiuso");
apri({ sezione: "terminale", numero: 2 });
ver(await finche(() => vista("terminale").closest(".selezionato") && scritto().includes("letto si")), "e il terminale con le scritte di quel programma", scritto());
let volte = 0; const partiti = [], mandaVero = window.inviaMessaggioJack;
window.inviaMessaggioJack = (t) => partiti.push(t);
S.su["/api/code/risveglio"] = () => J({ testo: volte++ ? "" : "🔔 Il programma 2 è finito." });
uno("#input-messaggio").value = "stavo scrivendo";
S.fonte.onmessage?.({ data: JSON.stringify({ t: "risveglio", c: "B" }) });
S.fonte.onmessage?.({ data: JSON.stringify({ t: "risveglio", c: "A" }) });
S.fonte.onmessage?.({ data: JSON.stringify({ t: "risveglio", c: "A" }) });
await finche(() => volte === 2);
await pausa(50);
ver(partiti.length === 1 && partiti[0].includes("finito") && S.dette("/api/code/risveglio").filter((x) => x.chat === "B").length === 0, "programma finito: Jack riparte, una volta e solo in quella chat", [partiti, volte]);
ver(uno("#input-messaggio").value === "stavo scrivendo", "e quello che scrivevi resta li'");
uno("#input-messaggio").value = "";
window.inviaMessaggioJack = mandaVero;

vista("modifiche").click();
window.jackBrowser({ che: "apri", chat: "A" });
ver(await finche(() => vista("anteprima").closest(".selezionato")), "Jack naviga: si vede");
// «riassumi questa pagina»: titolo e indirizzo di quella che ha davanti partono col messaggio, e solo se si vede davvero
const rispondeS = S.su["/api/chat"];
let partito = null;
S.su["/api/chat"] = (init) => { partito = init.body; return rispondeS(init); };
const mandata = async () => { partito = null; window.inviaMessaggioJack("riassumi questa pagina"); await finche(() => partito); S.finisci("Ecco."); await finche(() => !inviandoOra); return partito && partito.get("guardata"); };
const nD = Object.values(W.schede).at(-1).n;
manda(nD, { chat: "A", davanti: true, url: "https://utente:segreta@posta-verdolini.it/accesso?chiave=segreta#z", titolo: "Accedi - Posta" });
let g = await mandata();
ver(g === JSON.stringify({ titolo: "Accedi - Posta", indirizzo: "posta-verdolini.it/accesso" }), "la pagina davanti parte col messaggio, senza quello che puo' essere una chiave", g);
manda(nD, { url: "", titolo: "" });
ver(partito && (g = await mandata()) === null, "una scheda vuota no", g);
manda(nD, { url: "https://posta-verdolini.it/", titolo: "Posta" });
vista("modifiche").click();
ver((g = await mandata()) === null && partito, "in un'altra sezione no", g);
vista("anteprima").click();
pan.querySelector(".pp-chiudi").click();
ver((g = await mandata()) === null && partito, "a pannello chiuso no", g);
await menu(uno("#btn-pannello-pc"), "Browser");
ver((g = await mandata())?.includes("posta-verdolini.it"), "riaperto si'", g);
// una chiave da un sito a un altro: le due schede dicono «1 Copia» e «2 Incolla», e la striscia a che punto si e'
const passi = (d) => window.dispatchEvent(new CustomEvent("jack-passi", { detail: JSON.stringify({ da: "modelli.example", a: "nuvola.example", ...d }) })), via = pan.querySelector(".pb-via"), form = uno("#form-invio");
const linguette = () => [...pan.querySelectorAll(".pb-scheda")].filter((b) => b.querySelector(".pb-nome").textContent !== "Nuova scheda").map((b) => [b.querySelector(".pb-num").textContent, b.querySelector(".pb-nome").textContent, b.classList.contains("passo") ? b.classList.contains("fatto") ? "fatto" : "ora" : "-"].join(" ").trim()).join(" | ");
const strada = () => via.hidden ? "via" : [...via.querySelectorAll(".pbv")].map((x) => x.dataset.come || "poi").join(" ") + (via.classList.contains("finita") ? " finita" : "") + " · " + via.querySelector("small").textContent;
const nE = ++W.n;
W.schede[nE] = { ...W.schede[nD], n: nE, davanti: false, jack: false };
manda(nE, { url: "https://cruscotto.nuvola.example/web/1/env", titolo: "Environment" });
manda(nD, { url: "https://www.modelli.example/keys", titolo: "API Keys", jack: true, davanti: true });
ver(via.hidden && await finche(() => linguette() === "API Keys - | Environment -"), "di solito le schede hanno il titolo del sito, e la striscia non c'e'", [linguette(), strada()]);
passi({ fatti: 0 });
ver(await finche(() => linguette() === "1 Copia ora | Environment -") && strada() === "ora poi poi · modelli.example", "la scheda dove si copia si chiama «1 Copia»; l'altra, finche' Jack non ci va, resta com'era", [linguette(), strada()]);
await pausa(400);
const sottoVia = ultimo("posto"), rVia = via.getBoundingClientRect();
ver(rVia.height > 20 && sottoVia.y >= rVia.bottom - 1, "il sito comincia sotto la striscia, e non la copre", [sottoVia, rVia]);
manda(nD, { jack: false, davanti: false }); manda(nE, { jack: true, davanti: true }); passi({ fatti: 1 });
ver(await finche(() => linguette() === "1 Copia fatto | 2 Incolla ora") && strada() === "fatto ora poi · nuvola.example", "copiata: «2 Incolla» e' la scheda di adesso, e la prima tiene il suo nome", [linguette(), strada()]);
passi({ fatti: 2 });
ver(await finche(() => linguette() === "1 Copia fatto | 2 Incolla fatto") && strada() === "fatto fatto ora · nuvola.example", "incollata: resta da salvare", [linguette(), strada()]);
passi({ fatti: 3 });
ver(await finche(() => strada() === "fatto fatto fatto finita · nuvola.example"), "salvata: la striscia e' finita", strada());
passi({ fatti: 1, resta: true });
form.classList.add("occupata"); await pausa(30); form.classList.remove("occupata"); await pausa(1900);
ver(strada() === "fatto ora poi · nuvola.example", "Jack ha risposto, ma la pagina aspetta l'utente: la striscia resta", strada());
passi({ fatti: 1 });
form.classList.add("occupata"); await pausa(30); form.classList.remove("occupata");
ver(await finche(() => via.hidden, 4000) && await finche(() => linguette() === "API Keys - | Environment -"), "finita la risposta se ne va, e le schede riprendono il loro titolo", [linguette(), strada()]);
await ponte.browser({ fai: "chiudi", n: nE });
manda(nD, { url: "https://posta-verdolini.it/", titolo: "Posta", davanti: true });
window.dispatchEvent(new CustomEvent("jack-progetto", { detail: { id: "s3", nome: "Ufficio", luogo: { pc: "p2", pc_nome: "Ufficio", cartella: "C:\\prova", tipo: "cartella" } } }));
await pausa(100);
manda(nD, { davanti: true });
ver((g = await mandata()) === null && partito, "una sessione su un altro computer no: li' Jack non la vede", g);
S.su["/api/chat"] = rispondeS;
W.chiesti.length = 0;
conversazioneAttivaId = "B";
window.dispatchEvent(new CustomEvent("jack-progetto", { detail: { id: "s2", nome: "Altra", luogo: { pc: "p1", pc_nome: "PC", cartella: "C:\\altra", tipo: "cartella" } } }));
ver(await finche(() => ultimo("sessione")?.chat === "B"), "altra sessione: le sue schede", W.chiesti);
ver(!scritto().includes("ciao"), "e un terminale pulito", scritto());
const prima = W.chiesti.length; await pausa(1500);
ver(W.chiesti.slice(prima).filter((c) => c.fai === "posto").length <= 1, "fermo non chiede niente", W.chiesti.slice(prima));
'''

righe = pagina_vera.prova(SCENARI, miei=("pannello-browser.js", "jackcode.js", "chat-invio.js"), code=True)
if righe is None:
    print("SALTATA  nessun browser utilizzabile")
    sys.exit(0)
print("\n".join(righe))
ok = not any(r.startswith("FAIL") for r in righe) and any(r.endswith("arrivato in fondo") for r in righe)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
