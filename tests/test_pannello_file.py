"""Jack Code, le sezioni File e Modifiche del pannello (static/jackcode.js) nella pagina vera, con un PC finto dietro: due cartelle, i loro
file, quello che Jack ci ha cambiato. Ogni gruppo di scenari si apre in una pagina sua."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pagina_vera  # noqa: E402

# Il PC finto: PC.disco[sessione][file] = testo; PC.mod[sessione] = quello che dice Modifiche. PC.passa: quanto ci mette a rispondere.
MONDO = r'''
const J = (d, s = 200) => new Response(JSON.stringify(d), { status: s, headers: { "Content-Type": "application/json" } });
const in64 = (t) => { const b = t instanceof Uint8Array ? t : new TextEncoder().encode(t); let s = ""; for (const x of b) s += String.fromCharCode(x); return btoa(s); };
const impronta = (t) => (t instanceof Uint8Array ? "b" + t.length : "i" + t.length + ":" + t.slice(0, 40) + t.slice(-40));
const PC = window.PC = { acceso: true, passa: 5, chieste: [], disco: {
  s1: { "app.js": "uno\ndue\ntre\n", "stile.css": "body{}\n", "index.html": "<h1>ciao</h1>\n" }, s2: { "main.py": "print(1)\n", "app.js": "altro\n" } },
  mod: { s1: ["app.js", "stile.css"], s2: ["main.py"] } };
const mio = (corpo, extra = {}) => ({ progetto: corpo.progetto, azione: corpo.azione, percorso: corpo.percorso, chat: corpo.chat, ...extra });
S.su["/api/code/pc"] = () => J({ pc: [{ id: "p1", nome: "PC", acceso: PC.acceso, versione: "24" }] });
S.su["/api/code/file"] = () => J({ file: [], cartelle: [] });
const spento = () => J({ error: "PC non è collegato: deve essere acceso con Jack aperto." }, 400);
S.su["/api/code/modifiche"] = async (init) => {
  const b = JSON.parse(init.body), azione = b.azione || "modifiche";
  PC.chieste.push(mio(b, { azione }));
  const voce = (p) => ({ percorso: p, stato: "modificato", piu: 1, meno: 1, ...(PC.come?.[p] || {}) });
  const adesso = ((PC.modDi?.[b.chat]) || PC.mod[b.progetto] || []).map(voce); // quello che c'e' quando il PC guarda, anche se poi la risposta tarda
  await pausa(PC.passa);
  if (!PC.acceso) return spento();
  if (azione === "modifiche") return J({ ok: true, file: adesso, mancano: PC.vecchio ? undefined : !!PC.mancano }); // vecchio: un Jack.exe di prima
  if (azione === "differenze") return J({ ok: true, ...voce(b.percorso), righe: PC.righe?.(b.percorso) || ["@@ -1,1 +1,1 @@", "-prima", "+" + (PC.disco[b.progetto][b.percorso] || "").split("\n")[0]] });
  return PC.fai ? PC.fai(b) : J({ ok: true, esito: "tornato com'era" });
};
S.su["/api/code/editor"] = async (init) => {
  const b = JSON.parse(init.body), disco = PC.disco[b.progetto] ||= {};
  PC.chieste.push(mio(b, b.azione.startsWith("attivita") ? { comando: b.comando } : { contenuto: b.contenuto }));
  await pausa(b.azione === "attivita_leggi" ? 100 : PC.passa);
  if (!PC.acceso) return spento();
  if (b.azione === "voci") return J({ ok: true, voci: Object.keys(disco).map((x) => ({ nome: x, percorso: x, cartella: false })) });
  if (b.azione === "apri") {
    if (!(b.percorso in disco)) return J({ error: b.percorso + " non esiste." }, 400);
    const t = disco[b.percorso];
    return J(b.vista === impronta(t) ? { ok: true, uguale: true, impronta: b.vista } : { ok: true, percorso: b.percorso, b64: in64(t), impronta: impronta(t) });
  }
  // Come il server: usata la prima volta senza messaggi, la sessione ha un nome (segna_usata in app/collegamento_pc.py).
  const usata = (nome) => { const c = S.elenco.find((x) => x.id === b.chat); return !c || c.usata || S.chat[c.id]?.length ? {} : (Object.assign(c, { usata: true, title: nome }), { usata: nome }); };
  if (b.azione === "salva") {
    if (PC.nonSalva === b.percorso) return J({ error: "Windows non mi da' il permesso su questo file." }, 400);
    if (b.vista === "" && b.percorso in disco) return J({ error: "C'è già.", conflitto: "esiste" }, 409);
    if (b.vista && !(b.percorso in disco) && !b.forza) return J({ error: b.percorso + " non c'e' piu'.", conflitto: "eliminato" }, 409);
    disco[b.percorso] = b.contenuto;
    return J({ ok: true, impronta: impronta(b.contenuto), nuovo: true, ...usata(b.percorso.split("/").pop()) });
  }
  if (b.azione === "attivita_avvia" && b.comando.includes("dormi")) return J({ ok: true, n: 5, comando: PC.dorme = b.comando });
  if (b.azione === "attivita_avvia" && PC.genera) { PC.genera(); return J({ ok: true, n: 7, accesa: true, comando: PC.dorme = b.comando }); }
  if (b.azione === "attivita_leggi" && b.numero === 7) { const testo = PC.scrive || ""; PC.scrive = ""; return J({ ok: true, n: 7, comando: PC.dorme, accesa: !!PC.lento, codice: 0, testo, da: b.da, a: b.da + testo.length }); }
  if (b.azione === "attivita_leggi" && b.numero === 5) return PC.sparita ? J({ error: "Quell'attività non c'è più." }, 400) : J({ ok: true, n: 5, comando: PC.dorme, accesa: true, testo: "", da: 0, a: 0 });
  if (b.azione === "attivita_avvia") return J({ ok: true, n: 0, accesa: false, codice: 0, testo: "fatto " + b.comando, ...usata(b.comando.split(" ")[0]) });
  if (b.azione === "attivita_elenco") return J({ ok: true, attivita: [] });
  return J({ ok: true, testo: "" });
};
S.su["/api/code/anteprima"] = async (init) => {
  const b = JSON.parse(init.body);
  PC.chieste.push(mio(b, { azione: "anteprima" }));
  await pausa(PC.passa);
  if (!PC.acceso) return J({ base: "/code/anteprima/prova." + b.progetto + ".9.f/", pagine: [], acceso: false, errore: "spento" });
  return J({ base: `/code/anteprima/prova.${b.progetto}.${PC.gettone || 9}.f/`, pagine: Object.keys(PC.disco[b.progetto]).filter((x) => x.endsWith(".html")), acceso: true });
};
const posto = (cartella, tipo = "cartella") => ({ pc: "p1", pc_nome: "PC", cartella, tipo });
const PROGETTI = [{ id: "s1", name: "uno", tipo: "codice", code: "cartella", luogo: posto("C:\\uno") }, { id: "s2", name: "due", tipo: "codice", code: "cartella", luogo: posto("C:\\due") }];
S.elenco = [["A", "s1"], ["A2", "s1"], ["B", "s2"]].map(([id, p]) => ({ id, title: "Sessione " + id, project_id: p, created_at: new Date(Date.now() - 6e4).toISOString(), updated_at: new Date().toISOString() }));
for (const id of ["A2"]) S.chat[id] = [{ role: "user", content: "ciao " + id, created_at: new Date().toISOString() }, { role: "assistant", content: "eccomi", created_at: new Date().toISOString() }];
S.su["/api/conversations"] = (init) => (init.method === "POST" ? S.nasce(JSON.parse(init.body)) : J({ conversations: S.elenco.map((c) => ({ ...c })), projects: [...PROGETTI], pin_impostato: false, sbloccato: false }));
// Una chat nuova: N1, N2… S.cancellate: quelle che la pagina ha chiesto di togliere («?» = solo se vuota, e li' il server non tocca le usate).
S.cancellate = [];
S.nasce = ({ project_id = null }) => {
  const id = "N" + (S.nate = (S.nate || 0) + 1), c = { id, title: "Nuova chat", project_id, created_at: new Date().toISOString(), updated_at: new Date().toISOString() };
  S.elenco = [c, ...S.elenco];
  S.su["/api/conversations/" + id] = (init, q) => {
    if (init.method !== "DELETE") return J({ ok: true });
    S.cancellate.push(id + (q.has("solo_vuota") ? "?" : ""));
    if (q.has("solo_vuota") && c.usata) return J({ ok: false });
    S.elenco = S.elenco.filter((x) => x !== c);
    return J({ ok: true });
  };
  return J({ ...c });
};
S.su["/api/code/sessioni"] = (init) => {
  const { testo } = JSON.parse(init.body), id = "s" + (PROGETTI.length + 1);
  PROGETTI.push({ id, name: testo, tipo: "codice", code: "sessione", luogo: posto("C:\\Jack Code\\" + testo, "sessione") });
  return J({ id, name: testo });
};
await finche(() => document.body.classList.contains("code-home") && window.JackCode, 5000);
await pausa(1200); // la pagina ha finito di aprirsi
uno("#novita")?.remove();
document.documentElement.dataset.animazioni = "off";
await ricaricaElenco();
await JackCode.caricaPc();
const pan = uno("#pannello-pc"), vista = (v) => pan.querySelector(`[data-vista="${v}"]`), davanti = (v) => !pan.hidden && !!vista(v)?.closest(".selezionato");
const voci = () => tutti("#menu-contestuale .voce-menu").map((b) => b.textContent.trim());
const menu = async (voce) => { uno("#btn-pannello-pc").click(); await finche(() => voci().length); tutti("#menu-contestuale .voce-menu").find((b) => b.textContent.trim() === voce).click(); };
const vai = async (id) => { const s = S.elenco.find((x) => x.id === id).project_id; await apriConversazione(id); await finche(() => conversazioneAttivaId === id && JackCode.stato().sessione?.id === s); await pausa(60); };
const casella = pan.querySelector(".ed textarea"), schede = () => [...pan.querySelectorAll(".ec-scheda")].map((s) => s.title + (s.classList.contains("sporca") ? "*" : "") + (s.classList.contains("attiva") ? "!" : "")).join(" ");
const statoFile = () => pan.querySelector(".ec-salvato").textContent, albero = () => pan.querySelector(".ec-albero").textContent;
const batti = (t, dove = casella.value.length) => { casella.setRangeText(t, dove, dove, "end"); casella.dispatchEvent(new Event("input")); };
const apriFile = async (p) => { await finche(() => [...pan.querySelectorAll(".ec-voce")].some((b) => b.title === p)); [...pan.querySelectorAll(".ec-voce")].find((b) => b.title === p).click(); return finche(() => schede().includes(p + "!")); };
const chiediDiUscire = () => { const e = new Event("beforeunload", { cancelable: true }); window.dispatchEvent(e); return e.defaultPrevented; };
const daSolo = (nome, d) => window.dispatchEvent(new CustomEvent(nome, { detail: JSON.stringify(d) }));
const finestra = () => tutti(".finestra-app:not(.esce)").at(-1);
const nuovoFile = async (nome) => { pan.querySelector(".ec-nuovo").click(); await finche(finestra); finestra().querySelector("input").value = nome; finestra().querySelector(".btn-confermo").click(); return finche(() => schede().includes(nome + "!") && !document.body.classList.contains("file-da-salvare")); };
const nelMenu = () => tutti("#elenco-conversazioni .voce-conversazione").map((v) => v.dataset.id + ":" + v.querySelector(".titolo-conv").textContent);
'''

# ---------------------------------------------------------------- F0: le modifiche non salvate
NON_SALVATI = r'''
await vai("A");
await menu("File");
ver(await apriFile("app.js") && await apriFile("stile.css") && casella.value === "body{}\n", "si aprono due file", schede());
await apriFile("app.js");
batti("mia riga\n");
ver(schede() === "app.js*! stile.css" && statoFile().startsWith("Non salvato"), "una riga nuova: non salvato", [schede(), statoFile()]);
ver(document.body.classList.contains("file-da-salvare") && JackRiquadro.libero() === false, "la pagina sa di non potersi ricaricare da sola");
await vai("B");
ver(await finche(() => albero().includes("main.py")) && !schede().includes("stile.css"), "un'altra sessione ha i suoi file", [albero(), schede()]);
ver(chiediDiUscire(), "chiudendo la pagina da qui si chiede lo stesso");
await vai("A");
ver(await finche(() => schede() === "app.js*! stile.css") && casella.value === "uno\ndue\ntre\nmia riga\n", "tornando ci sono le schede e quello che avevi scritto", [schede(), casella.value]);
[...pan.querySelectorAll(".ec-scheda")][1].click();
ver(await finche(() => casella.value === "body{}\n" && schede() === "app.js* stile.css!"), "le schede salvate si rileggono quando le tocchi", [schede(), casella.value]);
await vai("B");
await vai("A");
ver(await finche(() => casella.value === "body{}\n" && schede() === "app.js* stile.css!"), "e torna davanti quella che avevi davanti", [schede(), casella.value]);
[...pan.querySelectorAll(".ec-scheda")][0].click();
await finche(() => casella.value.includes("mia riga"));

await JackCode.apriHome();
await finche(() => pan.hidden);
await menu("File");
await finche(() => !pan.hidden);
await vai("A");
ver(await finche(() => schede() === "app.js*! stile.css") && casella.value.includes("mia riga"), "anche passando dalla schermata iniziale con File aperto", [schede(), casella.value]);

PC.passa = 250;
casella.dispatchEvent(new KeyboardEvent("keydown", { key: "s", ctrlKey: true, bubbles: true, cancelable: true }));
await pausa(20);
vai("B");
ver(await finche(() => PC.disco.s1["app.js"].includes("mia riga")) && PC.disco.s2["app.js"] === "altro\n", "un salvataggio in corso finisce nella sua sessione", PC.disco);
ver(await finche(() => !document.body.classList.contains("file-da-salvare")) && !chiediDiUscire(), "e poi non c'e' piu' niente da salvare");
PC.passa = 5;
await vai("A");
ver(await finche(() => schede() === "app.js! stile.css" && statoFile() === "Salvato") && casella.value.includes("mia riga"), "tornando risulta salvato", [schede(), statoFile()]);

batti("ancora\n");
const via = JSON.parse(JSON.stringify(JackCode.portaVia?.() || null));
await vai("B");
await apriFile("main.py");
batti("print(2)\n");
await vai("A");
pan.querySelector(".ec-scheda.sporca .ec-scheda-x").click();
await finche(finestra);
finestra().querySelector(".btn-confermo").click();
await finche(() => schede() === "stile.css!");
JackCode.rimetti?.(via);
ver(await finche(() => schede().includes("app.js*!")) && casella.value.endsWith("ancora\n"), "le schede di un riquadro passano alla pagina, col testo non salvato", [schede(), casella.value]);
await vai("B");
ver(await finche(() => schede() === "main.py*!") && casella.value.endsWith("print(2)\n"), "e quelle delle altre sessioni restano", [schede(), casella.value]);

S.elenco = S.elenco.filter((c) => c.project_id !== "s1");
await ricaricaElenco();
casella.dispatchEvent(new KeyboardEvent("keydown", { key: "s", ctrlKey: true, bubbles: true, cancelable: true }));
ver(await finche(() => statoFile() === "Salvato") && !document.body.classList.contains("file-da-salvare") && !chiediDiUscire(), "una sessione eliminata non chiede piu' niente");
'''

# ---------------------------------------------------------------- F1: una sessione usata senza scrivere a Jack
USATE = r'''
const inElenco = (id) => conversazioni.some((c) => c.id === id);
await menu("File");
ver(await nuovoFile("gioco.py"), "«Nuovo file» dalla schermata iniziale", schede());
ver(await finche(() => nelMenu().some((x) => x === "N1:gioco.py")), "la sessione e' subito nel menu, col nome del file", nelMenu());
await vai("A2");
await pausa(300);
ver(inElenco("N1") && !S.cancellate.length && nelMenu().includes("N1:gioco.py"), "aprendone un'altra resta", [nelMenu(), S.cancellate]);
await vai("N1");
ver(await finche(() => schede() === "gioco.py!"), "ci si torna, e il file e' li'", schede());
await JackCode.apriHome();
await pausa(300);
ver(inElenco("N1") && !S.cancellate.length, "resta anche andando alla schermata iniziale", S.cancellate);

await vai("N1");
const primaDi = S.nate;
await nuovaConversazione("s3");
ver(S.nate === primaDi + 1 && conversazioneAttivaId === "N2", "«Nuova sessione» nello stesso posto ne apre una nuova", [S.nate, conversazioneAttivaId]);
ver(!nelMenu().some((x) => x.startsWith("N2")), "che finche' non la usi non e' nel menu", nelMenu());
await vai("A2");
ver(await finche(() => S.cancellate.join() === "N2?") && !inElenco("N2") && inElenco("N1"), "e se non la usi sparisce", S.cancellate);

// Il comando che accende un programma, e un'altra sessione aperta prima che il PC abbia risposto.
await nuovaConversazione("s2");
await menu("Terminale");
PC.passa = 400;
pan.querySelector(".pt-riga input").value = "npm run dev";
pan.querySelector(".pt-riga").requestSubmit();
await pausa(30);
await vai("A2");
ver(inElenco("N3") && !S.cancellate.includes("N3?"), "un comando partito, poi subito un'altra sessione: resta", S.cancellate);
PC.passa = 5;
ver(await finche(() => nelMenu().includes("N3:npm")), "e prende il nome del comando", nelMenu());

// Un salvataggio che non riesce non basta.
await nuovaConversazione("s2");
await menu("Terminale");
PC.acceso = false;
pan.querySelector(".pt-riga input").value = "dir";
pan.querySelector(".pt-riga").requestSubmit();
await finche(() => pan.querySelector(".pt-uscita").textContent.includes("non è collegato"));
PC.acceso = true;
await vai("A2");
ver(await finche(() => S.cancellate.includes("N4?")) && !inElenco("N4"), "se il comando non e' partito la sessione vuota sparisce come prima", S.cancellate);
'''

# ---------------------------------------------------------------- una sessione mai usata, con dentro un file scritto e non salvato
MAI_USATE = r'''
const inElenco = (id) => conversazioni.some((c) => c.id === id), cE = (id) => nelMenu().some((x) => x.startsWith(id + ":"));
const senzaSalvare = async () => { pan.querySelector(".ec-scheda.sporca .ec-scheda-x").click(); await finche(finestra); finestra().querySelector(".btn-confermo").click(); return finche(() => !schede().includes("*")); };
PROGETTI.push({ id: "s3", name: "Sito", tipo: "codice", code: "progetto", luogo: posto("C:\\Jack Code\\Sito", "progetto") });
PC.disco.s3 = { "app.js": "uno\n", "stile.css": "body{}\n" };
await ricaricaElenco();
await nuovaConversazione("s3");
await finche(() => JackCode.stato().sessione?.id === "s3");
await menu("File");
ver(await apriFile("app.js") && !cE("N1"), "aperto un file e basta, la sessione non e' ancora nel menu", nelMenu());
batti("mezz'ora di lavoro\n");
ver(cE("N1"), "scritto qualcosa si', anche se non e' salvato", nelMenu());
await vai("B");
await pausa(300);
ver(inElenco("N1") && cE("N1") && !S.cancellate.length, "aprendone un'altra resta", [nelMenu(), S.cancellate]);
ver(document.body.classList.contains("file-da-salvare") && chiediDiUscire(), "la pagina non si ricarica da sola, e chiudendola si chiede");
await vai("N1");
ver(await finche(() => schede() === "app.js*!") && casella.value === "uno\nmezz'ora di lavoro\n", "tornandoci c'e' quello che avevi scritto", [schede(), casella.value]);
await JackCode.apriHome();
await pausa(300);
ver(inElenco("N1") && !S.cancellate.length, "resta anche andando alla schermata iniziale", S.cancellate);

await vai("N1");
await nuovaConversazione("s3");
ver(conversazioneAttivaId === "N2" && !cE("N2"), "«Nuova sessione» nello stesso progetto ne apre una nuova", [conversazioneAttivaId, nelMenu()]);
await vai("N1");
ver(await finche(() => S.cancellate.join() === "N2?") && inElenco("N1"), "e quella dove non hai toccato niente sparisce, come sempre", S.cancellate);
ver(await senzaSalvare() && !cE("N1"), "chiuso il file senza salvare la sessione e' di nuovo vuota", nelMenu());
await vai("B");
ver(await finche(() => S.cancellate.join() === "N2?,N1?") && !chiediDiUscire(), "e se ne va anche lei", S.cancellate);

// ---- una temporanea: con la chat se ne andrebbe anche la copia sul PC
let buttate = 0;
S.su["/api/code/temporanea/butta"] = () => { buttate++; return J({ ok: true }); };
S.su["/api/temporanee/chiudi"] = () => J({ ok: true });
PROGETTI.push({ id: "t1", name: "Negozio", tipo: "codice", code: "cartella", temporaneo: true, copia: "C:\\Negozio", luogo: posto("C:\\copie\\t1") });
PC.disco.t1 = { "listino.csv": "pane;1\n" }; PC.mod.t1 = ["listino.csv"];
await ricaricaElenco();
await JackTemporanee.apriVuota({ progetto: "t1" });
await finche(() => JackCode.stato().sessione?.id === "t1");
const tmp = conversazioneAttivaId;
await menu("File");
await apriFile("listino.csv");
batti("uova;3\n");
await vai("B");
await pausa(500);
ver(!buttate && cE(tmp) && chiediDiUscire(), "una temporanea con qualcosa di non salvato resta, con la sua copia", [buttate, nelMenu()]);
await apriConversazione(tmp);
ver(await finche(() => schede() === "listino.csv*!") && casella.value === "pane;1\nuova;3\n", "e tornandoci c'e' tutto", [schede(), casella.value]);
await senzaSalvare();
await vai("B");
ver(await finche(() => buttate === 1) && !cE(tmp), "chiuso senza salvare, mai usata: se ne va con la copia", [buttate, nelMenu()]);
'''

# ---------------------------------------------------------------- F2: l'anteprima segue i file senza coprire niente
ANTEPRIMA = r'''
const cornice = pan.querySelector(".pp-anteprima iframe"), segno = () => uno("#btn-pannello-pc").classList.contains("novita-file"), testoVuoto = () => pan.querySelector(".pp-anteprima .pp-vuoto").textContent;
const cambia = (percorso, extra = {}) => daSolo("jack-file-pc", { azione: extra.nuovo ? "scrivi_file" : "modifica_file", percorso, ...extra }), finita = () => window.dispatchEvent(new Event("jack-invio-finito"));
PC.gettone = Math.round(Date.now() / 1000) + 9000;

// ---- nel browser normale: una cornice sola
await vai("B");
await menu("Browser");
ver(await finche(() => testoVuoto().includes("Ancora nessuna pagina")), "un progetto senza pagine web lo dice", testoVuoto());
cambia("app.js");
await pausa(600);
ver(cornice.hidden && !cornice.src && testoVuoto().includes("Ancora nessuna pagina"), "e continua a dirlo quando Jack cambia un file", cornice.src);
await vai("A");
ver(await finche(() => cornice.src.includes("/index.html?v=")), "dove c'e' una pagina si vede", cornice.src);
let prima = cornice.src;
cambia("stile.css");
ver(await finche(() => cornice.src !== prima) && cornice.src.includes("/index.html?v="), "cambia lo stile: si ricarica sul posto", cornice.src);
cambia("chi-siamo.html", { nuovo: true });
await pausa(600);
ver(cornice.src.includes("/index.html?v="), "una seconda pagina nuova non prende il posto di quella che guardi", cornice.src);
const scegliPagina = async (p) => { pan.querySelector(".pp-pagina").click(); await finche(() => voci().length); tutti("#menu-contestuale .voce-menu").find((b) => b.textContent.trim() === p).click(); };
await scegliPagina("chi-siamo.html");
await finche(() => cornice.src.includes("/chi-siamo.html?v="));
prima = cornice.src;
await pausa(50);
cambia("stile.css");
daSolo("jack-anteprima", { percorso: "index.html" });
await pausa(600);
ver(cornice.src.includes("/chi-siamo.html?v=") && cornice.src !== prima, "hai scelto tu un'altra pagina: Jack rimostra la prima dopo ogni modifica, e si ricarica la tua", cornice.src);
cambia("prezzi.html", { nuovo: true });
daSolo("jack-anteprima", { percorso: "prezzi.html" });
ver(await finche(() => cornice.src.includes("/prezzi.html?v=")), "una pagina appena nata la vedi lo stesso", cornice.src);
cambia("index.html");
daSolo("jack-anteprima", { percorso: "index.html" });
ver(await finche(() => cornice.src.includes("/index.html?v=")), "quella che ti aveva fatto vedere Jack lascia il posto alla prossima", cornice.src);
await scegliPagina("chi-siamo.html");
await finche(() => cornice.src.includes("/chi-siamo.html?v="));
cambia("chi-siamo.html", { azione: "elimina_file" });
daSolo("jack-anteprima", { percorso: "index.html" });
ver(await finche(() => cornice.src.includes("/index.html?v=")), "anche quella che avevi scelto, se non c'e' piu'", cornice.src);

pan.querySelector(".pp-chiudi").click();
finita();
cambia("index.html");
await pausa(600);
ver(pan.hidden && segno(), "pannello chiuso da te: Jack cambia la pagina e resta chiuso, col segno", [pan.hidden, segno()]);
cambia("contatti.html", { nuovo: true });
daSolo("jack-anteprima", { percorso: "contatti.html" });
await pausa(300);
ver(pan.hidden && segno(), "anche per una pagina nuova, e quando la vuole mostrare", [pan.hidden, segno()]);
await menu("Browser");
ver(await finche(() => cornice.src.includes("/contatti.html?v=")) && !segno(), "riaprendolo c'e' quella", cornice.src);
pan.querySelector(".pp-chiudi").click();
finita();
daSolo("jack-anteprima", { percorso: "index.html" });
ver(await finche(() => !pan.hidden && cornice.src.includes("/index.html?v=")), "se gliela chiedi (non ha cambiato niente) il pannello si apre");
ver(localStorage.getItem("jack_code_pannello") === "0", "ma la prossima volta lo trovi come l'avevi lasciato");
await vai("B");
ver(pan.hidden, "infatti nell'altra sessione e' chiuso");
cambia("nuova.html", { nuovo: true });
ver(await finche(() => davanti("anteprima")), "dove non l'hai chiuso tu una pagina nuova si apre da sola");

// ---- nel programma per Windows: schede vere
let W = { chiesti: [], schede: {}, n: 0 }, chatW = "";
const sue = () => Object.values(W.schede).filter((x) => x.chat === chatW), messa = () => sue().find((x) => x.davanti)?.n || 0;
const dillo = (n, x = {}) => { Object.assign(W.schede[n], x); window.jackBrowser({ che: "scheda", ...W.schede[n] }); };
const porta = (n) => { for (const x of sue()) x.davanti = x.n === n; };
const fatti = () => { const t = W.chiesti.filter((c) => !["posto", "foto", "sessione"].includes(c.fai)).map((c) => c.fai + (c.n || "") + (c.url ? " " + c.url.replace(/^.*\.f\//, "") : "") + (c.quieta ? " quieta" : "")); W.chiesti = []; return t.join(", "); };
window.pywebview = { api: { collega_pc: 1, stato_pc: async () => ({ pc_id: "p1", configurato: true, stato: "collegato", utente: "" }), browser: async (c) => {
  W.chiesti.push(c);
  if (c.fai === "sessione") { chatW = c.chat; return { ok: true, davanti: messa() }; }
  if (c.fai === "nuova") { const n = ++W.n; W.schede[n] = { n, chat: chatW, titolo: "", url: c.url || "", icona: "", carica: false, errore: "", davanti: true }; porta(n); dillo(n); return { ok: true, n }; }
  if (c.fai === "vai") dillo(c.n, { url: c.url });
  if (c.fai === "scegli") porta(c.n);
  return { ok: true };
} } };
await vai("A");
await menu("Browser");
window.dispatchEvent(new Event("pywebviewready"));
await finche(() => pan.classList.contains("browser-vero") && chatW === "A");
await window.pywebview.api.browser({ fai: "nuova", url: "http://localhost:5173/" });
await finche(() => pan.querySelector(".pb-scheda"));
finita(); fatti();
cambia("stile.css"); cambia("package.json"); cambia("index.html");
await pausa(700);
ver(fatti() === "" && messa() === 1, "con un tuo sito nel Browser, i file che cambiano non aprono niente", [W.schede]);
await vai("B");
await window.pywebview.api.browser({ fai: "nuova", url: "http://localhost:5173/" });
PC.disco.s2 = { "main.py": "" };
finita(); fatti();
await vai("A"); await vai("B"); // cosi' B non ha ancora nessuna pagina
fatti();
PC.disco.s2["index.html"] = "";
cambia("index.html", { nuovo: true });
ver(await finche(() => messa() === 3), "una pagina nuova si apre, davanti", W.schede);
ver(fatti() === "nuova index.html", "nella sua scheda");
pan.querySelectorAll(".pb-scheda")[0].click(); // torni al tuo sito
await finche(() => messa() === 2);
fatti();
cambia("index.html");
await pausa(500);
daSolo("jack-anteprima", { percorso: "index.html" });
await pausa(200);
let f = fatti();
ver(messa() === 2 && /^ricarica3(, ricarica3)*$/.test(f), "Jack la cambia e la rimostra: si ricarica, e davanti resta il tuo sito", [f, messa()]);
finita();
daSolo("jack-anteprima", { percorso: "index.html" });
await finche(() => messa() === 3);
await pausa(100);
ver(messa() === 3 && (f = fatti()) === "scegli3, ricarica3", "se gliela chiedi passa davanti", f);
daSolo("jack-anteprima", { percorso: "altra.html" });
await pausa(100);
ver((f = fatti()) === "scegli3, vai3 altra.html quieta", "un'altra pagina va nella stessa scheda, senza prendersi la tastiera", f);

// Rientrando l'indirizzo e' un altro: la scheda e' sempre quella.
await vai("A"); PC.gettone += 1000; await vai("B");
fatti(); finita();
cambia("index.html");
await pausa(600);
ver((f = fatti()) === "ricarica3", "tornando nella sessione la scheda di prima si riconosce", f);
const scaduta = W.schede[3].url.replace(/\.\d{9,}\./, ".1000000000.");
dillo(3, { url: scaduta });
cambia("index.html");
await pausa(600);
ver((f = fatti()) === "vai3 altra.html quieta" && W.schede[3].url.includes("." + PC.gettone + "."), "se il suo indirizzo e' scaduto ci va con quello nuovo", [f, W.schede[3].url]);

// La guida ti mette davanti un sito: in quella risposta l'anteprima non lo copre.
finita();
porta(2); dillo(2);
window.jackBrowser({ che: "apri", chat: "B" });
await pausa(50);
fatti();
cambia("terza.html", { nuovo: true });
daSolo("jack-anteprima", { percorso: "terza.html" });
await pausa(600);
ver(messa() === 2 && !/scegli|nuova|vai/.test(f = fatti()), "quello che ti sta facendo vedere Jack non si copre", [f, messa()]);

// Mentre guardi un'altra sezione: si ricarica quando torni al Browser.
finita();
await menu("File");
fatti();
cambia("index.html");
await pausa(600);
ver((f = fatti()) === "", "da un'altra sezione non si ricarica niente", f);
await menu("Browser");
ver(await finche(() => W.chiesti.some((c) => c.fai === "ricarica" && c.n === 3)), "tornando al Browser si'", W.chiesti);

// Nell'anteprima sei andato tu su un'altra pagina del sito, coi suoi link.
const dov_e = () => W.schede[3].url.replace(/^.*\.f\//, ""), tocca = (p) => dillo(3, { url: W.schede[3].url.replace(/[^/]*$/, p) });
const lavora = async (p, extra) => { fatti(); if (extra) cambia(p, extra); else cambia("stile.css"); daSolo("jack-anteprima", { percorso: p }); await pausa(600); return fatti(); };
finita();
daSolo("jack-anteprima", { percorso: "index.html" });
await finche(() => messa() === 3 && dov_e() === "index.html");
tocca("contatti.html");
pan.querySelectorAll(".pb-scheda")[0].click(); // e poi torni al tuo sito
await finche(() => messa() === 2);
f = await lavora("index.html");
ver(messa() === 2 && dov_e() === "contatti.html" && /^ricarica3(, ricarica3)*$/.test(f), "Jack rimostra la prima: davanti resta il tuo sito, e l'anteprima si ricarica dov'e'", [f, messa(), dov_e()]);
f = await lavora("prezzi.html", { nuovo: true });
ver(messa() === 2 && dov_e() === "prezzi.html" && !f.includes("scegli"), "una pagina appena nata la trovi nell'anteprima, e davanti resta il tuo sito", [f, messa(), dov_e()]);
pan.querySelectorAll(".pb-scheda")[1].click();
await finche(() => messa() === 3);
f = await lavora("index.html");
ver(messa() === 3 && dov_e() === "index.html", "se nell'anteprima c'e' una pagina che ti ha fatto vedere lui, ci va quella nuova", [f, dov_e()]);
tocca("contatti.html");
f = await lavora("index.html");
ver(messa() === 3 && dov_e() === "contatti.html" && /^ricarica3(, ricarica3)*$/.test(f), "se la stai leggendo tu resti dov'eri", [f, dov_e()]);
finita();
daSolo("jack-anteprima", { percorso: "index.html" });
await finche(() => dov_e() === "index.html");
await window.pywebview.api.browser({ fai: "nuova", url: W.schede[3].url.replace("index.html", "contatti.html") }); // un'altra pagina del sito in una scheda tua
f = await lavora("prezzi.html");
ver(messa() === 4 && dov_e() === "index.html" && !/scegli|vai/.test(f), "anche se la leggi in un'altra scheda", [f, messa(), dov_e()]);
'''

# ---------------------------------------------------------------- F3: la tastiera resta dove stai scrivendo
TASTIERA = r'''
const chatIn = uno("#input-messaggio"), term = pan.querySelector(".pt-riga input"), dove = () => (document.activeElement === chatIn ? "chat" : document.activeElement === casella ? "file" : document.activeElement === term ? "terminale" : document.activeElement?.className || document.activeElement?.tagName);
const programmi = [{ n: 3, comando: "npm run dev", accesa: true, secondi: 4, ultima: "" }], editorVero = S.su["/api/code/editor"];
S.su["/api/code/editor"] = async (init) => { const b = JSON.parse(init.body); if (b.azione === "attivita_elenco") return J({ ok: true, attivita: programmi }); if (b.azione === "attivita_leggi") { await pausa(300); return J({ ok: true, ...programmi[0], testo: "", da: b.da, a: b.da }); } return editorVero(init); };
PC.disco.s1["tris.py"] = "print('tris')\n"; PC.disco.s1["gara.py"] = "print('gara')\n";
ver(document.hasFocus(), "(la pagina ha la tastiera)");

// ---- scrivi in chat: qualunque cosa apra Jack il cursore resta li'
await vai("A");
chatIn.focus();
chatIn.value = "e poi fammi anche";
daSolo("jack-file-pc", { azione: "scrivi_file", percorso: "tris.py", nuovo: true });
daSolo("jack-editor", { percorso: "tris.py" });
ver(await finche(() => davanti("codice") && schede() === "tris.py!"), "Jack apre un programma nell'editor", schede());
await pausa(100);
ver(dove() === "chat" && casella.value === "print('tris')\n", "e il cursore resta nel messaggio", dove());
daSolo("jack-sezione", { sezione: "terminale" });
ver(await finche(() => davanti("terminale")), "Jack apre il Terminale");
await pausa(100);
ver(dove() === "chat", "anche qui", dove());
daSolo("jack-sezione", { sezione: "terminale", numero: 3 });
ver(await finche(() => pan.querySelector(".pt-scheda.selezionata")?.textContent.includes("npm run dev")), "le scritte di un programma");
await pausa(100);
ver(dove() === "chat", "e anche qui", dove());
await vai("B");
await pausa(100);
ver(davanti("terminale") && dove() === "chat", "entrare in una sessione col Terminale davanti", dove());
await vai("A2");
await vai("A");
await pausa(100);
ver(davanti("terminale") && dove() === "chat", "e in un'altra dello stesso progetto", dove());

// ---- lo apri tu: il cursore ci va
await menu("File");
await menu("Terminale");
ver(await finche(() => dove() === "terminale"), "dal menu delle sezioni", dove());
vista("codice").click(); chatIn.focus(); vista("terminale").click();
ver(await finche(() => dove() === "terminale"), "dalla linguetta", dove());
chatIn.focus(); [...pan.querySelectorAll(".pt-schede button")].at(-1).click();
ver(dove() === "terminale", "col +", dove());
chatIn.focus(); pan.querySelector(".pt-scheda").click();
ver(dove() === "terminale", "scegliendo una scheda", dove());
await menu("Attività in background");
await finche(() => pan.querySelector(".pa-voce"));
[...pan.querySelectorAll(".pa-voce .pa-azioni button")].find((b) => b.dataset.tip === "Vedi le scritte").click();
ver(await finche(() => davanti("terminale") && dove() === "terminale"), "con «Vedi le scritte»", dove());
await menu("File");
await apriFile("stile.css");
ver(dove() === "file", "un file dell'elenco", dove());
await nuovoFile("note.txt");
ver(await finche(() => dove() === "file"), "un file nuovo", dove());

// ---- stai scrivendo nel pannello: non cambia niente sotto le dita
await apriFile("app.js");
batti("mia\n");
daSolo("jack-file-pc", { azione: "scrivi_file", percorso: "gara.py", nuovo: true });
daSolo("jack-editor", { percorso: "gara.py" });
ver(await finche(() => schede().includes("gara.py")), "Jack apre un altro file: e' una scheda in piu'", schede());
await pausa(600);
ver(schede().includes("app.js*!") && casella.value === "uno\ndue\ntre\nmia\n" && dove() === "file", "ma davanti resta il tuo", [schede(), casella.value, dove()]);
const nuova = () => [...pan.querySelectorAll(".ec-scheda")].find((s) => s.title === "gara.py");
ver(nuova().classList.contains("novita"), "con un segno su quella nuova");
daSolo("jack-sezione", { sezione: "terminale", numero: 3 });
daSolo("jack-sezione", { sezione: "modifiche" });
await pausa(300);
ver(davanti("codice") && dove() === "file", "una sezione che apre Jack non copre quella dove scrivi", dove());
ver(vista("modifiche").closest(".novita") && vista("terminale").closest(".novita"), "ma si vede dov'e' la novita'");
vista("modifiche").click();
ver(!vista("modifiche").closest(".novita") && vista("terminale").closest(".novita"), "e guardandola il segno se ne va");
vista("codice").click();
nuova().click();
ver(await finche(() => casella.value === "print('gara')\n") && !nuova().classList.contains("novita"), "anche quello sul file");

// ---- la risposta finisce mentre scrivi nel pannello
chatIn.focus();
chatIn.value = "cambia il titolo";
uno("#form-invio").requestSubmit();
await finche(() => S.manda && inviandoOra);
S.manda({ t: "testo", d: "Fatto" });
casella.focus();
S.finisci("Fatto.");
await finche(() => !inviandoOra);
await pausa(200);
ver(dove() === "file", "il cursore non torna in chat", dove());
chatIn.focus();
chatIn.value = "e il colore";
uno("#form-invio").requestSubmit();
await finche(() => inviandoOra);
S.finisci("Ecco.");
await finche(() => !inviandoOra);
await pausa(200);
ver(dove() === "chat", "se stavi in chat si'", dove());

// ---- la schermata iniziale: il primo comando fa nascere la sessione, e il cursore resta nel Terminale
await JackCode.apriHome();
await menu("Terminale");
await finche(() => dove() === "terminale");
term.value = "dir";
pan.querySelector(".pt-riga").requestSubmit();
await finche(() => JackCode.stato().sessione?.id === "s3" && pan.querySelector(".pt-uscita").textContent.includes("fatto dir"));
ver(await finche(() => dove() === "terminale"), "il primo comando dalla schermata iniziale", dove());
'''

# ---------------------------------------------------------------- F5: il confronto che stai leggendo
MODIFICHE = r'''
const elenco = pan.querySelector(".pp-elenco"), diff = pan.querySelector(".pp-diff"), corpo = () => diff.querySelector(".pd-corpo"), chieste = (azione) => PC.chieste.filter((x) => x.azione === azione).length;
const righeDi = (n, testo) => ["@@ -1," + n + " +1," + n + " @@", ...Array.from({ length: n }, (_, i) => (i === 3 ? "+" : " ") + testo + " " + i)];
const conto = () => vista("modifiche").querySelector(".pp-conta")?.textContent || "", nomi = () => [...elenco.querySelectorAll(".pp-file-nome")].map((x) => x.textContent).join(" ");
const leggo = (p) => !diff.hidden && elenco.hidden && diff.querySelector(".pd-nome").textContent === p;
PC.righe = (p) => righeDi(300, p);
await vai("A");
await menu("Modifiche");
await finche(() => nomi() === "app.js stile.css");
elenco.querySelector(".pp-file").click();
ver(await finche(() => leggo("app.js") && corpo().children.length === 301), "si apre il confronto di un file");
corpo().scrollTop = 1500;

// ---- Jack cambia altri file
let prima = [chieste("modifiche"), chieste("differenze")], lampi = 0;
new MutationObserver(() => { lampi += pan.classList.contains("in-caricamento"); }).observe(pan, { attributes: true, attributeFilter: ["class"] });
for (const p of ["a.css", "b.css", "c.css"]) { PC.mod.s1 = [...PC.mod.s1, p]; daSolo("jack-file-pc", { azione: "scrivi_file", percorso: p, nuovo: true }); await pausa(30); }
ver(await finche(() => conto() === "5"), "il numero si aggiorna", conto());
ver(leggo("app.js") && corpo().scrollTop === 1500 && nomi().endsWith("c.css"), "e il confronto resta dov'eri", [leggo("app.js"), corpo()?.scrollTop, nomi()]);
ver(chieste("modifiche") - prima[0] === 1 && chieste("differenze") === prima[1] && !lampi, "con una richiesta sola, senza lampeggiare", [chieste("modifiche") - prima[0], chieste("differenze") - prima[1], lampi]);

// ---- cambia proprio quello
PC.righe = (p) => righeDi(320, "nuovo");
daSolo("jack-file-pc", { azione: "modifica_file", percorso: "app.js" });
ver(await finche(() => corpo()?.children.length === 321) && leggo("app.js") && corpo().scrollTop === 1500, "se cambia quello che leggi si ridisegna, alla stessa riga", [corpo()?.children.length, corpo()?.scrollTop]);
PC.mod.s1 = PC.mod.s1.filter((x) => x !== "app.js");
daSolo("jack-file-pc", { azione: "ripristina_file", percorso: "app.js" });
ver(await finche(() => diff.hidden && !elenco.hidden && !nomi().includes("app.js")), "se torna com'era si torna all'elenco", nomi());

// ---- le risposte arrivate alla rovescia
PC.passa = 900;
PC.mod.s1 = ["stile.css"];
daSolo("jack-file-pc", { azione: "modifica_file", percorso: "stile.css" });
await pausa(450);
PC.passa = 5;
PC.mod.s1 = ["stile.css", "app.js"];
daSolo("jack-file-pc", { azione: "modifica_file", percorso: "app.js" });
await finche(() => nomi() === "stile.css app.js");
await pausa(700);
ver(nomi() === "stile.css app.js" && conto() === "2", "una risposta vecchia non copre quella nuova", [nomi(), conto()]);

// ---- il PC non risponde per un momento
PC.acceso = false;
daSolo("jack-file-pc", { azione: "modifica_file", percorso: "stile.css" });
await pausa(600);
ver(nomi() === "stile.css app.js", "se il PC non risponde l'elenco resta", elenco.textContent);
PC.acceso = true;

// ---- quando si torna all'elenco
const apri = async () => { [...elenco.querySelectorAll(".pp-file")].at(-1).click(); return finche(() => leggo("app.js")); };
await apri();
pan.querySelector(".pp-ricarica").click();
ver(await finche(() => diff.hidden && !elenco.hidden), "con Ricarica");
await apri();
diff.querySelector(".pd-indietro").click();
ver(diff.hidden && !elenco.hidden, "con la freccia");
await apri();
vista("codice").click(); vista("modifiche").click();
ver(await finche(() => diff.hidden && !elenco.hidden), "riaprendo la sezione");
await apri();
diff.querySelector(".pd-annulla").click();
await finche(finestra);
finestra().querySelector(".btn-confermo").click();
ver(await finche(() => diff.hidden && !elenco.hidden), "dopo «Annulla»");
await apri();
PC.modDi = { A2: ["sua.js"] };
await vai("A2");
ver(await finche(() => diff.hidden && nomi() === "sua.js"), "cambiando chat", nomi());
PC.passa = 200;
elenco.querySelector(".pp-file").click();
await pausa(50);
pan.querySelector(".pp-ricarica").click();
await pausa(500);
ver(diff.hidden && !elenco.hidden, "e un confronto arrivato tardi non copre l'elenco");
'''

# ---------------------------------------------------------------- F12: il numero delle modifiche e l'elenco dei file sono di questa chat
NUMERI = r'''
const conto = () => vista("modifiche").querySelector(".pp-conta")?.textContent || "", chieste = () => PC.chieste.filter((x) => x.azione === "modifiche").length;
const sue = Array.from({ length: 11 }, (_, i) => "f" + i + ".js");
PC.modDi = { A: sue, A2: ["sua.js"], B: ["main.py"] };
await vai("B");
await menu("Terminale");
ver(await finche(() => conto() === "1"), "aprendo il pannello il numero c'e' subito, anche col Terminale davanti", conto());
let prima = chieste();
await vai("A");
ver(await finche(() => conto() === "11") && davanti("terminale"), "entrando in una sessione", conto());
await pausa(200);
ver(chieste() - prima === 1, "con una richiesta sola", chieste() - prima);
daSolo("jack-file-pc", { azione: "modifica_file", percorso: "f3.js" });
daSolo("jack-file-pc", { azione: "scrivi_file", percorso: "f11.js", nuovo: true });
ver(conto() === "12", "Jack ne cambia uno di prima e uno nuovo", conto());
await vai("A2");
ver(await finche(() => conto() === "1"), "un'altra chat della stessa cartella ha il suo", conto());
await menu("File");
ver(await finche(() => albero().includes("sua.js")), "e i suoi file", albero());
await vai("A");
ver(await finche(() => albero().includes("f10.js") && !albero().includes("sua.js")) && conto() === "11", "anche con File davanti", [albero(), conto()]);
prima = chieste();
await vai("A2");
await finche(() => albero().includes("sua.js"));
await pausa(200);
ver(conto() === "1" && chieste() - prima === 1, "l'elenco dei file e il numero li da' la stessa richiesta", [conto(), chieste() - prima]);
await nuovoFile("mio.txt");
ver(await finche(() => conto() === "2"), "un file che salvi tu conta anche lui", conto());
pan.querySelector(".pp-chiudi").click();
prima = chieste();
await vai("A");
await pausa(200);
ver(chieste() === prima, "col pannello chiuso non si chiede niente", chieste() - prima);
await menu("Terminale");
ver(await finche(() => conto() === "11"), "e si chiede quando lo apri", conto());
PC.passa = 300;
vai("A2");
await pausa(150);
await vai("B");
await pausa(700);
ver(conto() === "1" && davanti("terminale"), "la risposta di una chat lasciata non conta", conto());
'''

# ---------------------------------------------------------------- F10: il PC spento, e quando torna
SPENTO = r'''
const vuoto = () => pan.querySelector(".pp-foglio .pp-vuoto"), chieste = () => PC.chieste.length;
const giro = async (acceso = PC.acceso) => { PC.acceso = acceso; await pausa(320); await JackCode.caricaPc(); }; // il giro di controllo, che entro 300 ms non si rifa'
await giro(false);
await vai("A");
await menu("File");
ver(await finche(() => albero().includes("non è collegato")) && !albero().includes("Ancora nessun file"), "col PC spento File lo dice", albero());
await menu("Browser");
ver(await finche(() => vuoto().textContent.includes("PC non risponde")), "e anche il Browser", vuoto().textContent);
vista("codice").click(); vista("anteprima").click();
await pausa(300);
ver(vuoto().textContent.includes("PC non risponde"), "e lo dice ancora tornandoci", vuoto().textContent);
await giro(true);
ver(await finche(() => vuoto().hidden && pan.querySelector(".pp-pagina").textContent.includes("index.html")), "il PC torna: la pagina compare da sola", vuoto().textContent);
vista("codice").click();
ver(await finche(() => albero().includes("app.js")), "e i file", albero());

await apriFile("app.js");
await giro(false);
pan.querySelector(".pp-ricarica").click();
ver(await finche(() => albero().includes("non è collegato")) && schede() === "app.js!" && casella.value.startsWith("uno"), "con Ricarica si legge che e' spento, e le schede aperte restano", [albero(), schede()]);
PC.mod.s1 = ["stile.css"];
await giro(true);
ver(await finche(() => albero().includes("stile.css") && albero().includes("app.js")), "e torna l'elenco", albero());

await giro(false);
vista("modifiche").click();
await finche(() => pan.querySelector(".pp-elenco").textContent.includes("non è collegato"));
await giro(true);
ver(await finche(() => pan.querySelector(".pp-file")), "anche in Modifiche");
pan.querySelector(".pp-file").click();
await finche(() => !pan.querySelector(".pp-diff").hidden);
const prima = chieste();
for (let i = 0; i < 3; i++) await giro();
await pausa(200);
ver(!pan.querySelector(".pp-diff").hidden && chieste() === prima, "e finche' resta acceso non si rilegge niente", chieste() - prima);

// ---- un programma acceso nel Terminale: il PC manca, e il programma e' ancora li'
const riga = pan.querySelector(".pt-riga"), scritte = () => pan.querySelector(".pt-uscita").textContent, manda = (t) => { riga.querySelector("input").value = t; riga.requestSubmit(); };
const agganciato = () => !!pan.querySelector(".pt-scheda.accesa") && !pan.querySelector(".pt-stop").hidden, letture = () => PC.chieste.filter((x) => x.azione === "attivita_leggi").length;
await menu("Terminale");
manda("dormi");
await finche(agganciato);
await menu("File");
await pausa(300);
PC.acceso = false;
await pausa(4500);
PC.acceso = true;
await pausa(500);
await menu("Terminale");
await pausa(1000);
ver(agganciato() && !scritte().includes("non è collegato"), "il PC manca un attimo mentre guardi File: tornando il programma e' ancora agganciato", [scritte(), agganciato()]);
PC.acceso = false;
await finche(() => scritte().includes("non è collegato"), 8000);
const lette = letture();
await pausa(20000);
ver(agganciato() && scritte().split("non è collegato").length === 2 && letture() - lette < 5, "se manca a lungo lo dice una volta, e riprova sempre piu' di rado", [scritte(), letture() - lette]);
PC.acceso = true;
await pausa(20000);
PC.chieste = [];
manda("si");
ver(await finche(() => PC.chieste.some((x) => x.azione === "attivita_scrivi")) && !PC.chieste.some((x) => x.azione === "attivita_avvia"), "quello che scrivi va al programma, non parte come un comando nuovo", PC.chieste.map((x) => x.azione));
PC.sparita = true;
ver(await finche(() => !agganciato()) && scritte().includes("Quell'attività non c'è più."), "se il programma non c'e' piu' lo dice, e il Terminale torna libero", scritte());
'''

# ---------------------------------------------------------------- F8: una risposta chiesta dal telefono, o ripresa tornando nella sessione
SEGUITA = r'''
const cornice = pan.querySelector(".pp-anteprima iframe"), segno = () => uno("#btn-pannello-pc").classList.contains("novita-file"), conto = () => vista("modifiche").querySelector(".pp-conta")?.textContent || "";
const elenco = pan.querySelector(".pp-elenco"), diff = pan.querySelector(".pp-diff"), leggo = (p) => !diff.hidden && diff.querySelector(".pd-nome").textContent === p, chatIn = uno("#input-messaggio");
const novita = (v) => !!vista(v).closest(".novita"), chieste = () => PC.chieste.length, riga = (role, content) => ({ role, content, created_at: new Date().toISOString() });
let ora = 100, invii = 0;
window.addEventListener("jack-invio-finito", () => invii++);
S.arriva({ t: "pronto", in_corso: [], attese: [] });
const comincia = async (c, testo) => { S.inCorso[c] = { in_corso: true, testo, parziale: "", g: 0, n: 0, passi: [] }; S.arriva({ t: "inizio", c, u: testo }); if (c === conversazioneAttivaId) await finche(() => inviandoOra && chatSeguita === c); };
const succede = (c, t, d) => S.arriva({ t, c, d: JSON.stringify(d) });
const suPc = (p, testo, x = {}) => { PC.disco.s1[p] = testo; PC.come = { ...PC.come, [p]: { quando: ++ora, ...x } }; if (!PC.mod.s1.includes(p)) PC.mod.s1 = [...PC.mod.s1, p]; };
const cambia = (p, testo, x) => { suPc(p, testo, x); succede("A", "file-pc", { azione: "scrivi_file", percorso: p, nuovo: x?.stato === "nuovo" }); };
const finisce = async (c) => { S.chat[c] = [...S.chat[c], riga("user", S.inCorso[c].testo), riga("assistant", "Fatto.")]; delete S.inCorso[c]; S.arriva({ t: "fine", c, nuova: true }); await finche(() => !inviandoOra && !chatSeguita); await pausa(900); };

// ---- il PC e' aperto su quella sessione, e scrivi dal telefono
await vai("A");
await menu("Modifiche");
await finche(() => elenco.querySelector(".pp-file"));
elenco.querySelector(".pp-file").click();
await finche(() => leggo("app.js"));
await comincia("A", "fammi il sito");
for (const p of ["menu.css", "orari.js", "foto.js"]) cambia(p, "x\n", { stato: "nuovo" });
ver(await finche(() => conto() === "5") && leggo("app.js"), "il numero segue i file che cambia, e il confronto resta", [conto(), diff.hidden]);
await finisce("A");
ver(conto() === "5" && leggo("app.js") && elenco.textContent.includes("orari.js"), "anche quando finisce", [conto(), diff.hidden]);
ver(uno("#messaggi").textContent.includes("Fatto.") && !invii, "la risposta e' in chat, e per la voce e la coda non e' un invio di questa pagina", invii);

await menu("File");
await apriFile("app.js");
await comincia("A", "cambia app.js");
cambia("app.js", "nuovo\n");
ver(await finche(() => casella.value === "nuovo\n") && statoFile() === "Salvato", "l'editor mostra il testo nuovo", casella.value);
chatIn.focus();
suPc("tris.py", "print('tris')\n");
succede("A", "editor", { percorso: "tris.py" });
ver(await finche(() => schede() === "app.js tris.py!") && document.activeElement === chatIn, "un file che Jack apre si apre, senza prendersi la tastiera", [schede(), document.activeElement?.id]);
succede("A", "sezione", { sezione: "modifiche", numero: 0 });
ver(await finche(() => davanti("modifiche")), "e una sezione anche");
await finisce("A");

await menu("Browser");
await finche(() => cornice.src.includes("/index.html?v="));
await comincia("A", "colori");
let prima = cornice.src;
cambia("stile.css", "body{color:red}\n");
ver(await finche(() => cornice.src !== prima), "l'anteprima si ricarica");
await pausa(600);
prima = cornice.src;
await finisce("A");
ver(cornice.src === prima, "una volta sola: alla fine non si ricarica di nuovo");
prima = [cornice.src, chieste()];
await comincia("A", "ciao");
await finisce("A");
ver(cornice.src === prima[0] && chieste() - prima[1] === 1, "due chiacchiere: una richiesta al PC e l'anteprima resta ferma", chieste() - prima[1]);

// ---- quello che e' successo mentre non ascoltavi
await comincia("A", "rifai tutto");
suPc("app.js", "tutto nuovo\n"); suPc("chi-siamo.html", "<p>noi</p>\n", { stato: "nuovo" }); suPc("stile.css", "body{color:blue}\n");
await finisce("A");
ver(cornice.src !== prima[0] && conto() === "7", "gli avvisi persi si recuperano alla fine: l'anteprima e il numero", [cornice.src === prima[0], conto()]);
await menu("File");
ver(await finche(() => albero().includes("chi-siamo.html")), "l'elenco dei file", albero());
await apriFile("app.js");
ver(await finche(() => casella.value === "tutto nuovo\n"), "e l'editor", casella.value);
await menu("Modifiche");
await finche(() => elenco.querySelector(".pp-file"));
elenco.querySelector(".pp-file").click();
await finche(() => leggo("app.js"));
await comincia("A", "ancora");
suPc("app.js", "terza volta\n");
await finisce("A");
ver(leggo("app.js") && diff.textContent.includes("terza volta"), "il confronto che leggi si rifa' li' dov'e'", diff.textContent);
S.arriva({ t: "pronto", in_corso: [], attese: [] });
suPc("ultimo.js", "x\n");
S.chat.A = [...S.chat.A, riga("user", "dal telefono"), riga("assistant", "Fatto anche questo.")];
S.arriva({ t: "pronto", in_corso: [], attese: [] });
ver(await finche(() => conto() === "8") && leggo("app.js"), "anche una risposta finita mentre il collegamento mancava", conto());

// ---- vai in un'altra sessione mentre Jack lavora, e torni
await comincia("A", "lavoro lungo");
await vai("B");
ver(!inviandoOra && await finche(() => conto() === "1"), "andando in un'altra sessione la pagina e' subito libera, e il pannello e' il suo", [inviandoOra, conto()]);
cambia("lontano.js", "x\n");
succede("A", "sezione", { sezione: "terminale", numero: 0 });
await pausa(600);
ver(conto() === "1" && davanti("modifiche"), "le cose di un'altra sessione qui non entrano", [conto(), davanti("modifiche")]);
Object.assign(S.inCorso.A, { parziale: "Intanto ho", n: 1 });
await vai("A");
ver(await finche(() => inviandoOra && uno("#messaggi").textContent.includes("Intanto ho")), "tornando subito la risposta continua sotto i tuoi occhi", uno("#messaggi").textContent.slice(-60));
ver(await finche(() => conto() === "9"), "e il numero e' quello giusto", conto());
cambia("vicino.js", "x\n");
ver(await finche(() => conto() === "10"), "e continua a salire", conto());
await finisce("A");

// ---- il pannello che hai chiuso resta chiuso
await menu("Browser");
pan.querySelector(".pp-chiudi").click();
await comincia("A", "apri le modifiche");
succede("A", "sezione", { sezione: "modifiche", numero: 0 });
succede("A", "editor", { percorso: "tris.py" });
succede("A", "anteprima", { percorso: "chi-siamo.html" });
await pausa(500);
ver(pan.hidden && segno(), "chiuso da te, resta chiuso col segno", [pan.hidden, segno()]);
suPc("a-pannello-chiuso.js", "x\n");
await finisce("A");
await menu("Browser");
ver(await finche(() => cornice.src.includes("/chi-siamo.html?v=")) && await finche(() => conto() === "11"), "riaprendolo c'e' tutto", [cornice.src, conto()]);
await vai("B"); await vai("A");
pan.querySelector(".pp-chiudi").click();
await vai("B"); await vai("A"); // entrandoci di nuovo non l'hai chiuso tu, adesso
await comincia("A", "fammi vedere il gioco");
succede("A", "editor", { percorso: "tris.py" });
ver(await finche(() => davanti("codice") && schede().includes("tris.py!")), "se non l'hai chiuso tu si apre", [pan.hidden, schede()]);
await finisce("A");

// ---- la risposta dopo, scritta da qui, riparte pulita
pan.querySelector(".pp-chiudi").click();
chatIn.value = "mostrami la pagina";
uno("#form-invio").requestSubmit();
await finche(() => S.manda && inviandoOra);
S.manda({ t: "anteprima", d: JSON.stringify({ percorso: "index.html" }) });
ver(await finche(() => davanti("anteprima") && cornice.src.includes("/index.html?v=")), "chiesta da qui si apre anche se il pannello era chiuso", pan.hidden);
S.finisci("Eccola.");
await finche(() => !inviandoOra);

// ---- nel programma per Windows, con un sito nel Browser
let W = { schede: {}, n: 0 }, chatW = "";
const sue = () => Object.values(W.schede).filter((x) => x.chat === chatW), messa = () => sue().find((x) => x.davanti);
window.pywebview = { api: { collega_pc: 1, stato_pc: async () => ({ pc_id: "p1", configurato: true, stato: "collegato", utente: "" }), browser: async (c) => {
  if (c.fai === "sessione") { chatW = c.chat; return { ok: true, davanti: messa()?.n || 0 }; }
  const porta = (n) => { for (const x of sue()) x.davanti = x.n === n; };
  if (c.fai === "nuova") { const n = ++W.n; W.schede[n] = { n, chat: chatW, titolo: "", url: c.url || "", icona: "", carica: false, errore: "", davanti: true }; porta(n); window.jackBrowser({ che: "scheda", ...W.schede[n] }); return { ok: true, n }; }
  if (c.fai === "scegli") porta(c.n);
  if (c.fai === "vai") { W.schede[c.n].url = c.url; window.jackBrowser({ che: "scheda", ...W.schede[c.n] }); }
  return { ok: true };
} } };
window.dispatchEvent(new Event("pywebviewready"));
await finche(() => pan.classList.contains("browser-vero") && chatW === "A");
await window.pywebview.api.browser({ fai: "nuova", url: "https://esempio.it/orari" });
await finche(() => pan.querySelector(".pb-scheda"));
await comincia("A", "crea la galleria e aprila");
cambia("galleria.html", "<p>foto</p>\n", { stato: "nuovo" });
succede("A", "editor", { percorso: "tris.py" });
succede("A", "sezione", { sezione: "terminale", numero: 0 });
succede("A", "anteprima", { percorso: "galleria.html" });
await pausa(800);
ver(davanti("anteprima") && messa().url === "https://esempio.it/orari", "il sito che guardi resta davanti", [messa().url, JackCode.stato().vista]);
ver(novita("codice") && novita("terminale"), "con un segno sulle altre sezioni");
await finisce("A");
ver(davanti("anteprima") && messa().url === "https://esempio.it/orari", "anche alla fine", [messa().url, JackCode.stato().vista]);
await menu("File");
ver(!novita("codice") && schede().includes("tris.py!"), "andandoci c'e' quello che voleva mostrarti", schede());
'''

# ---------------------------------------------------------------- F6: ogni file si riapre dov'eri
POSTO = r'''
const righe = (n, testo = "riga") => Array.from({ length: n }, (_, i) => testo + " " + (i + 1)).join("\n") + "\n", pos = () => pan.querySelector(".ec-pos").textContent;
const riga = () => casella.value.slice(casella.value.lastIndexOf("\n", casella.selectionStart - 1) + 1).split("\n")[0], su = () => Math.round(casella.scrollTop);
const cursore = (n) => { const p = casella.value.split("\n").slice(0, n - 1).join("\n").length + (n > 1 ? 1 : 0); casella.setSelectionRange(p + 2, p + 4); casella.dispatchEvent(new Event("keyup")); };
const colori = () => pan.querySelector(".ed-colori").style.transform.replace(/ /g, "");
const tocca = async (p) => { [...pan.querySelectorAll(".ec-scheda")].find((s) => s.title === p).click(); await finche(() => schede().includes(p + "!")); await pausa(60); };
PC.disco.s1["lungo.js"] = righe(300); PC.disco.s2["app.js"] = righe(120, "altra");
PC.mod.s1 = ["lungo.js", "app.js", "stile.css"]; PC.mod.s2 = ["app.js", "main.py"];
await vai("A");
await menu("File");
await apriFile("lungo.js");
await pausa(60);
ver(pos() === "Riga 1, col 1" && casella.selectionStart === 0 && su() === 0, "un file si apre col cursore all'inizio, dove guardi", [pos(), casella.selectionStart, su()]);

cursore(180);
casella.scrollTop = 3000;
await pausa(60);
const giu = su();
ver(giu > 1000 && pos().startsWith("Riga 180"), "(alla riga 180)", [giu, pos()]);
let scritte = 0;
casella.addEventListener("select", () => scritte++);
await tocca("lungo.js");
ver(su() === giu && pos().startsWith("Riga 180"), "toccando la scheda che hai davanti non si muove niente", [su(), pos()]);
await apriFile("stile.css");
await pausa(60);
ver(pos() === "Riga 1, col 1" && su() === 0, "un altro file parte dall'inizio", [pos(), su()]);
await tocca("lungo.js");
ver(su() === giu && casella.selectionEnd - casella.selectionStart === 2 && pos().startsWith("Riga 180"), "e tornando si e' dov'eri, con la selezione", [su(), pos()]);
ver(colori() === `translate(0px,${-giu}px)`, "i colori e i numeri sono allineati", colori());

// Jack ci aggiunge delle righe sopra mentre guardi un altro file.
await tocca("stile.css");
PC.disco.s1["lungo.js"] = "nuova 1\nnuova 2\nnuova 3\n" + PC.disco.s1["lungo.js"];
daSolo("jack-file-pc", { azione: "modifica_file", percorso: "lungo.js" });
await pausa(500);
await tocca("lungo.js");
ver(riga() === "riga 180" && pos().startsWith("Riga 183"), "se intanto Jack aggiunge righe sopra, il cursore resta sulla sua", [riga(), pos()]);
PC.disco.s1["lungo.js"] = "corto\n";
await tocca("stile.css");
daSolo("jack-file-pc", { azione: "modifica_file", percorso: "lungo.js" });
await pausa(500);
await tocca("lungo.js");
ver(casella.value === "corto\n" && casella.selectionStart <= 6, "e se lo accorcia, in fondo", casella.selectionStart);

// Un'altra sessione, con un file che si chiama uguale.
await apriFile("app.js");
cursore(2);
await vai("B");
await apriFile("app.js");
cursore(100);
casella.scrollTop = 1200;
await pausa(60);
const laggiu = su();
await vai("A");
ver(await finche(() => casella.value.startsWith("uno")) && pos().startsWith("Riga 2,"), "nell'altra sessione il file con lo stesso nome ha il suo posto", pos());
await vai("B");
ver(await finche(() => casella.value.startsWith("altra 1") && su() === laggiu) && riga() === "altra 100", "e tornando il suo", [su(), riga()]);

// Jack apre un file mentre guardi un'altra sezione.
vista("modifiche").click();
daSolo("jack-editor", { percorso: "main.py" });
await finche(() => davanti("codice"));
vista("terminale").click();
await finche(() => pan.querySelector(".pt-riga input") === document.activeElement);
PC.disco.s2["molte.py"] = righe(200, "print");
daSolo("jack-editor", { percorso: "molte.py" });
await finche(() => schede().includes("molte.py!"));
vista("codice").click();
await pausa(100);
ver(su() === 0 && pos() === "Riga 1, col 1" && casella.value.startsWith("print 1"), "un file aperto dietro si trova dall'inizio", [su(), pos()]);
await tocca("app.js");
ver(su() === laggiu && riga() === "altra 100", "e quello di prima dov'era", [su(), riga()]);
casella.scrollTop = 700; // e subito via, prima che il browser dica che e' cambiato
vista("modifiche").click(); vista("codice").click();
ver(su() === 700, "anche cambiando sezione", su());
casella.scrollTop = 500;
await menu("File");
await menu("File");
ver(su() === 500 && colori() === "translate(0px,-500px)", "e chiudendo e riaprendo il pannello", [su(), colori()]);
casella.scrollTop = 900;
await vai("A"); await vai("B");
ver(await finche(() => casella.value.startsWith("altra 1") && su() === 900), "o passando un attimo in un'altra sessione", su());
pan.querySelector(".ec-scheda.attiva .ec-scheda-x").click();
await apriFile("app.js");
await pausa(60);
ver(su() === 0 && pos() === "Riga 1, col 1", "chiuso e riaperto, dall'inizio", [su(), pos()]);
'''

# ---------------------------------------------------------------- scrivere in un file lungo
COLORI = r'''
const strato = pan.querySelector(".ed-colori"), E = JackEditor, mezzo = () => casella.value.length >> 1, quadro = () => pausa(30);
window.requestAnimationFrame = (f) => setTimeout(f, 0); // col tempo finto un quadro vero arriva dopo minuti
window.cancelAnimationFrame = clearTimeout;
// Quanti pezzi della pagina si tolgono e si mettono per fare una cosa.
const rifatti = async (fai) => {
  const visti = [], occhio = new MutationObserver((m) => visti.push(...m));
  occhio.observe(strato, { childList: true, characterData: true, subtree: true });
  fai(); await quadro();
  visti.push(...occhio.takeRecords()); occhio.disconnect();
  return visti.reduce((n, m) => n + m.addedNodes.length + m.removedNodes.length, 0);
};
const uguale = () => strato.textContent === casella.value + "\n", alti = () => [strato.offsetHeight, casella.scrollHeight];
PC.disco.s1["lungo.js"] = Array.from({ length: 1500 }, (_, i) => i % 40 ? `\tconst riga${i} = somma(${i}, "Verdolini è qui"); // conto` : "").join("\n");
PC.disco.s1["testo.txt"] = "uno\n\n  due <b>&amp;</b>\n";
PC.mod.s1 = ["lungo.js", "testo.txt"];
await vai("A");
await menu("File");
await apriFile("lungo.js");
await quadro();
ver(uguale() && strato.querySelectorAll(".tk-k").length > 1000, "i colori sono quelli del file", strato.textContent.slice(0, 80));
ver(alti()[0] === alti()[1] && alti()[0] > 30000, "e le righe, anche quelle vuote, sono alte come nella casella", alti());
let n = await rifatti(() => batti("x", mezzo()));
ver(n < 900 && uguale(), "una lettera in un file lungo: si rifanno le righe li' attorno, non tutto il testo", n);
n = await rifatti(() => batti("\n", mezzo()));
ver(n < 900 && uguale() && alti()[0] === alti()[1], "e andando a capo", [n, alti()]);
n = await rifatti(() => casella.dispatchEvent(new Event("input")));
ver(n === 0, "se non cambia niente non si rifa' niente", n);
await rifatti(() => batti("/* ", casella.value.lastIndexOf("\n", mezzo()) + 1));
const ultimo = () => tutti(".ed-colori span").at(-1).className;
ver(uguale() && ultimo() === "tk-c", "un commento aperto a meta' colora fino in fondo", strato.lastElementChild.innerHTML);
await rifatti(() => batti(" */", casella.value.indexOf("\n", mezzo() + 3)));
ver(uguale() && strato.querySelectorAll(".tk-k").length > 1000 && strato.querySelectorAll(".tk-c").length < 1600, "e chiuso, solo le sue righe", strato.lastElementChild.innerHTML);
casella.setSelectionRange(0, casella.value.length);
n = await rifatti(() => { casella.setRangeText("poco\n"); casella.dispatchEvent(new Event("input")); });
ver(uguale() && alti()[0] === 24 + 21 * 2, "tolto tutto resta quello che c'e'", [strato.innerHTML, alti()]);
await apriFile("testo.txt");
await quadro();
ver(uguale() && !strato.querySelector("span") && alti()[0] === 24 + 21 * 4, "un altro file, senza colori", [strato.innerHTML, alti()]);

// Righe messe, tolte e cambiate a caso: lo strato che si aggiorna a pezzi e' sempre uguale al testo colorato tutto insieme, e ogni blocco finisce con la sua riga.
let seme = 7;
const caso = (n) => (seme = (seme * 16807) % 2147483647) % n;
const PEZZI = { javascript: ["\n", "`", "/*", "*/", "let a = 1;", "// ciao\n", "\"", "\n\n", "f(x)", "<b>&"], python: ["\n", '"""', "'".repeat(3), "# nota\n", "def f():\n", "x = 1", "'"], html: ["\n", "<!--", "-->", "<p class=\"a\">", "&amp;", "</p>\n"],
  css: ["/*", "*/", "\n", "a { color: #fff; }\n"], shell: ["\n", "\nrem ciao", "\"", "'", "echo $CASA\n"], markdown: ["```", "\n", "# Titolo\n", "**forte**", "- voce\n"], sql: ["/*", "*/", "\n", "select * from t\n", "'"], "": ["\n", "ciao", "<"] };
const storti = [];
let grandi = 0;
for (const [l, pezzi] of Object.entries(PEZZI)) {
  const a = document.createElement("pre");
  let t = "";
  for (let i = 0; i < 250 && storti.length < 3; i++) {
    const da = caso(t.length + 1), via = caso(3) ? 0 : caso(9), metti = Array.from({ length: caso(4) }, () => pezzi[caso(pezzi.length)]).join("");
    t = i % 60 === 59 ? "" : t.slice(0, da) + metti + t.slice(da + via);
    E.dipingi(a, t, l);
    const dentro = [...a.children].map((r) => r.innerHTML);
    if (dentro.join("") !== E.evidenzia(t, l) || a.textContent !== t + "\n" || !dentro.every((r) => r.endsWith("\n"))) storti.push([l, i, t, a.innerHTML]);
    grandi = Math.max(grandi, ...[...a.children].map((r) => r.textContent.split("\n").length));
  }
}
ver(!storti.length && grandi > 21 && grandi <= 60, "duemila modifiche a caso, in ogni linguaggio: i colori sono sempre quelli giusti, e i blocchi restano piccoli", [storti[0], grandi]);
const riga = document.createElement("pre");
E.dipingi(riga, 'x = """uno\ndue\n""" + y\n', "python");
ver(riga.innerHTML.split("\n").map((r) => /tk-\w/.exec(r)?.[0]).join() === "tk-s,tk-s,tk-s,,", "un testo su piu' righe resta colorato in tutte", riga.innerHTML);

// L'altro editor, quello delle app che stanno online (static/code.js), usa gli stessi colori.
S.su["/api/codice/p9/tutti"] = () => J({ file: { "index.html": "<p class=\"a\">uno</p>\n<!-- due\ntre -->\n" }, impronte: {} });
window.dispatchEvent(new CustomEvent("jack-account", { detail: { jack_code: true } }));
window.dispatchEvent(new CustomEvent("jack-progetto", { detail: { id: "p9", nome: "Verdolini", tipo: "codice" } }));
const suo = uno("#pc-testo"), suoi = uno("#pc-colori");
await finche(() => suo.value.startsWith("<p"));
suo.setRangeText("\n<b>", 13, 13, "end");
suo.dispatchEvent(new Event("input"));
await quadro();
ver(suo.value.startsWith("<p class=\"a\">\n<b>uno") && suoi.textContent === suo.value + "\n" && suoi.querySelectorAll(".tk-c").length === 2, "e anche dove si scrivono le app online", suoi.innerHTML);
'''

# ---------------------------------------------------------------- un file che arriva tardi dal PC, o che non arriva
TARDI = r'''
const voceDi = (p) => [...pan.querySelectorAll(".ec-voce")].find((b) => b.title === p), schedaDi = (p) => [...pan.querySelectorAll(".ec-scheda")].find((s) => s.title === p);
const lento = {}, editorVero = S.su["/api/code/editor"]; // quanto ci mette in piu' un certo file
S.su["/api/code/editor"] = async (init) => { const b = JSON.parse(init.body); if (b.azione === "apri" && lento[b.percorso]) await pausa(lento[b.percorso]); return editorVero(init); };
Object.assign(PC.disco.s1, { "a.js": "a\n", "b.js": "b\n", "c.js": "c\n", "d.js": "d\n", "e.js": "e\n", "f.js": "f\n" });
PC.mod.s1 = ["app.js", "stile.css", "a.js", "b.js", "c.js", "d.js", "e.js", "f.js"];
await vai("A");
await menu("File");
await apriFile("app.js");

// ---- Jack apre un file, e intanto cominci a scrivere in quello che hai davanti
uno("#input-messaggio").focus();
lento["stile.css"] = 500;
daSolo("jack-editor", { percorso: "stile.css" });
await pausa(100);
casella.focus();
batti("comincia ");
ver(await finche(() => schede().includes("stile.css")), "il file aperto da Jack arriva mentre scrivi in un altro", schede());
batti("e finisce\n");
ver(schede() === "app.js*! stile.css" && casella.value === "uno\ndue\ntre\ncomincia e finisce\n" && document.activeElement === casella, "e davanti resta il tuo", [schede(), casella.value]);
ver(schedaDi("stile.css").classList.contains("novita"), "l'altro e' una scheda in piu', col segno");
schedaDi("stile.css").click();
ver(schede() === "app.js* stile.css!" && casella.value === "body{}\n" && !schedaDi("stile.css").classList.contains("novita"), "che si apre subito, quando la tocchi", [schede(), casella.value]);

// ---- ne tocchi uno nell'elenco e ci ripensi
schedaDi("app.js").click();
lento["a.js"] = 500;
voceDi("a.js").click();
await pausa(100);
casella.focus();
batti("ancora\n");
ver(await finche(() => schede().includes("a.js")) && schede() === "app.js*! stile.css a.js" && casella.value.endsWith("ancora\n"), "un file toccato nell'elenco, se intanto torni a scrivere, non ti passa davanti", [schede(), casella.value]);

// ---- due di fila: davanti va l'ultimo, anche se arriva prima
lento["b.js"] = 500;
voceDi("b.js").click();
await pausa(50);
voceDi("c.js").click();
ver(await finche(() => schede().includes("c.js!")) && await finche(() => schede().includes("b.js")) && schede().endsWith("c.js! b.js") && casella.value === "c\n", "di due toccati di fila resta davanti l'ultimo", [schede(), casella.value]);
lento["d.js"] = 300;
voceDi("d.js").click(); voceDi("d.js").click();
ver(await finche(() => schede().includes("d.js!")) && casella.value === "d\n", "uno toccato due volte si apre", schede());

// ---- intanto torni a scrivere a Jack, o chiudi la scheda che si stava aprendo
schedaDi("c.js").click();
lento["e.js"] = 400;
voceDi("e.js").click();
await pausa(50);
uno("#input-messaggio").focus();
ver(await finche(() => schede().includes("e.js!")) && document.activeElement === uno("#input-messaggio"), "se intanto scrivi a Jack il file si apre, e il cursore resta nella chat", [schede(), document.activeElement?.id]);
schedaDi("e.js").querySelector(".ec-scheda-x").click();
schedaDi("c.js").click();
casella.focus();
daSolo("jack-editor", { percorso: "e.js" });
await finche(() => schedaDi("e.js"));
schedaDi("e.js").click();
await pausa(50);
schedaDi("e.js").querySelector(".ec-scheda-x").click();
await pausa(600);
ver(!schedaDi("e.js") && schede().includes("c.js!"), "una scheda chiusa prima che il file arrivi resta chiusa", schede());
schedaDi("d.js").click();

// ---- torni in una sessione: quello che avevi davanti c'e' subito, anche col PC lento, e se intanto cambi scheda non torna davanti
await vai("B");
await finche(() => albero().includes("main.py"));
PC.passa = 600;
vai("A");
ver(await finche(() => schede().includes("d.js!") && casella.value === "d\n", 400), "tornando in una sessione il file davanti c'e' subito", [schede(), casella.value]);
await finche(() => JackCode.stato().sessione?.id === "s1");
schedaDi("app.js").click();
batti("qui\n");
await pausa(1500);
batti("e qui\n");
ver(schede().startsWith("app.js*!") && casella.value.endsWith("ancora\nqui\ne qui\n"), "e se ne tocchi un altro resta davanti quello", [schede(), casella.value]);
PC.passa = 5;

// ---- il PC spento quando torni, e poi riacceso
const giro = async (acceso) => { PC.acceso = acceso; await pausa(320); await JackCode.caricaPc(); };
schedaDi("stile.css").click();
await vai("B");
await finche(() => albero().includes("main.py"));
await giro(false);
await vai("A");
await pausa(300);
ver(schede().includes("stile.css!") && casella.value === "body{}\n", "col PC spento quello che avevi davanti si legge lo stesso", [schede(), casella.value]);
JackCode.rimetti([["s1", { file: [], ordine: ["app.js", "e.js"], attivo: "e.js", aperte: [""] }]]); // da un riquadro: i testi salvati si rileggono
await pausa(300);
ver(schedaDi("e.js") && !schede().includes("!"), "(uno mai letto no)", schede());
await giro(true);
ver(await finche(() => schede().includes("e.js!")) && casella.value === "e\n", "e quando il PC torna si apre da solo", [schede(), casella.value]);

// ---- un file che intanto non c'e' piu'
schedaDi("app.js").click();
batti("via\n"); // Jack ne apre uno mentre scrivi: una scheda in piu', col testo da leggere
daSolo("jack-editor", { percorso: "f.js" });
await finche(() => schedaDi("f.js"));
delete PC.disco.s1["f.js"];
PC.mod.s1 = PC.mod.s1.filter((x) => x !== "f.js");
schedaDi("f.js").click();
ver(await finche(() => !schedaDi("f.js")) && /non esiste/.test(uno("#avviso").textContent) && schede().includes("app.js*!"), "se non c'e' piu' prima che tu l'abbia guardato la scheda se ne va, e lo dice", [schede(), uno("#avviso")?.textContent]);
ver(await finche(() => !voceDi("f.js")), "anche dall'elenco", albero());
schedaDi("stile.css").click();
await vai("B");
await finche(() => albero().includes("main.py"));
delete PC.disco.s1["stile.css"];
PC.come = { "stile.css": { stato: "eliminato", piu: 0, meno: 1 } };
uno("#avviso").textContent = "";
await vai("A");
ver(await finche(() => !schedaDi("stile.css")) && schede().includes("!") && !uno("#avviso").textContent, "uno eliminato da Jack mentre eri altrove si chiude, e davanti c'e' quello accanto", [schede(), uno("#avviso").textContent]);
schedaDi("c.js").click();
await vai("B");
await finche(() => albero().includes("main.py"));
delete PC.disco.s1["c.js"];
PC.come["c.js"] = { stato: "eliminato", sparito: true };
await vai("A");
await pausa(500);
ver(schede().includes("c.js!") && casella.value === "c\n" && statoFile().startsWith("Non c'è più"), "uno tolto da altri resta, col suo testo", [schede(), statoFile()]);
await vai("B");
await menu("Modifiche");
delete PC.disco.s1["b.js"]; delete PC.disco.s1["d.js"];
PC.come["b.js"] = PC.come["d.js"] = { stato: "eliminato" };
PC.vecchio = true;
await vai("A");
await menu("File");
await pausa(300);
ver(schedaDi("b.js") && schedaDi("d.js"), "se il Jack.exe e' di prima non si sa chi l'ha tolto: la scheda resta", schede());
PC.vecchio = false;
await vai("B");
await menu("Modifiche");
await vai("A");
await finche(() => vista("modifiche").textContent.includes("5") || pan.querySelector(".pp-file"));
await menu("File");
ver(await finche(() => !schedaDi("b.js") && !schedaDi("d.js")) && schede().includes("c.js!"), "se no si chiude anche entrando in File dopo", schede());
'''

# ---------------------------------------------------------------- F7: «Annulla», e ripensarci
ANNULLA = r'''
const elenco = pan.querySelector(".pp-elenco"), domanda = () => finestra()?.textContent || "", riga = () => elenco.querySelector(".pp-tolto");
const nomi = () => [...elenco.querySelectorAll(".pp-file:not(.pp-tolto) .pp-file-nome")].map((x) => x.textContent).join(" ");
const rispondi = async (si) => { const f = finestra(); f.querySelector(si ? ".btn-confermo" : ".btn-annulla").click(); await finche(() => finestra() !== f); await pausa(60); };
const annulla = async (nome) => {
  await finche(() => nomi().split(" ").includes(nome));
  [...elenco.querySelectorAll(".pp-file:not(.pp-tolto)")].find((b) => b.title === nome).click();
  await finche(() => pan.querySelector(".pd-annulla") && !pan.querySelector(".pp-diff").hidden);
  pan.querySelector(".pp-diff .pd-annulla").click();
  return finche(finestra);
};
const NO = (d) => J({ error: "l'ha cambiato anche qualcun altro", conflitto: "cambiato", da: "qualcuno", ...d }, 409);
let mandate = [], no = null, vecchio = false, copie = {};
PC.fai = (b) => {
  mandate.push(b.azione + (b.forza ? "!" : ""));
  if (b.azione === "riporta") {
    if (no && !b.forza) return NO(no);
    copie[b.percorso] = PC.disco.s1[b.percorso];
    PC.mod.s1 = PC.mod.s1.filter((x) => x !== b.percorso);
    if (PC.come?.[b.percorso]?.stato === "nuovo") delete PC.disco.s1[b.percorso]; else PC.disco.s1[b.percorso] = "com'era\n";
    return J({ ok: true, percorso: b.percorso, esito: "tornato com'era all'inizio della sessione", ...(vecchio ? {} : { rimettibile: true }) });
  }
  if (no) return NO({ ...no, error: "Intanto " + b.percorso + " è cambiato: non l'ho toccato." });
  PC.disco.s1[b.percorso] = copie[b.percorso];
  PC.mod.s1 = [b.percorso, ...PC.mod.s1];
  return J({ ok: true, percorso: b.percorso });
};
await vai("A");
await menu("File");
await apriFile("app.js");
vista("modifiche").click();

no = { anche: [], fuori: true };
await annulla("app.js");
ver(/com'era all'inizio/.test(domanda()) && !/altr/.test(domanda()), "la prima domanda e' quella di sempre", domanda());
await rispondi(true);
ver(await finche(finestra) && /un altro programma/.test(domanda()) && !/altre chat/.test(domanda()), "se l'ha cambiato un altro programma lo dice, e chiede di nuovo", domanda());
await rispondi(false);
ver(mandate.join(" ") === "riporta" && casella.value.startsWith("uno"), "ripensandoci non si tocca niente", mandate);

mandate = [];
await annulla("app.js");
await rispondi(true);
await finche(finestra);
await rispondi(true);
ver(await finche(riga) && mandate.join(" ") === "riporta riporta!" && nomi() === "stile.css", "confermando si torna indietro", [mandate, nomi()]);
ver(riga() === elenco.firstElementChild && riga().textContent.includes("app.js") && casella.value === "com'era\n", "e in cima all'elenco c'e' come ripensarci", elenco.textContent);
await vai("B");
ver(await finche(() => nomi() === "main.py") && !riga(), "in un'altra sessione no", elenco.textContent);
await vai("A");
await finche(riga);
no = null; mandate = [];
riga().querySelector("button").click();
ver(await finche(() => !riga() && nomi() === "app.js stile.css") && mandate.join(" ") === "rimetti" && await finche(() => casella.value === "uno\ndue\ntre\n"), "«Rimetti» lo rimette, anche nella scheda aperta", [mandate, nomi(), casella.value]);

// Un'altra chat che gia' si sapeva: una domanda sola. Una arrivata adesso: si dice adesso. Tutt'e due le cose: si dicono tutt'e due.
PC.come = { "app.js": { anche: ["la chat «Colori»"] } };
await JackCode.caricaPc(); pan.querySelector(".pp-ricarica").click();
await finche(() => elenco.querySelector(".pp-anche"));
no = { anche: ["la chat «Colori»"], fuori: false }; mandate = [];
await annulla("app.js");
ver(/altre chat/.test(domanda()), "un'altra chat che gia' si sapeva e' nella prima domanda", domanda());
await rispondi(true);
ver(await finche(riga) && !finestra() && mandate.join(" ") === "riporta riporta!", "e non la si chiede due volte", [mandate, domanda()]);
PC.come = null; no = null;
riga().querySelector("button").click();
await finche(() => nomi().startsWith("app.js"));
no = { anche: ["la chat «Colori»"], fuori: true }; mandate = [];
await annulla("app.js");
await rispondi(true);
await finche(finestra);
const seconda = domanda();
await rispondi(true);
await finche(finestra);
ver(/altre chat/.test(seconda) && /un altro programma/.test(domanda()), "una chat e un programma arrivati adesso: si dicono tutt'e due", [seconda, domanda()]);
await rispondi(true);
await finche(riga);

// Poi il file cambia ancora: non c'e' piu' niente da rimettere.
daSolo("jack-file-pc", { azione: "modifica_file", percorso: "stile.css" });
await pausa(700);
ver(riga(), "Jack cambia un altro file: si puo' ancora");
daSolo("jack-file-pc", { azione: "modifica_file", percorso: "app.js" });
ver(await finche(() => !riga()), "cambia lo stesso: non piu'");
no = null;
await annulla("stile.css");
await rispondi(true);
await finche(riga);
no = { da: "un comando" }; mandate = [];
riga().querySelector("button").click();
ver(await finche(() => uno("#avviso")?.textContent.includes("Intanto stile.css è cambiato")) && await finche(() => !riga()), "se l'ha cambiato altro il PC non lo tocca, e lo dice", [mandate, uno("#avviso")?.textContent]);

// ---- il PC ci mette un po', e intanto apri un'altra sessione dove c'e' un file con lo stesso nome
const conCalma = async () => { // conferma, e se ne va in B prima che il PC risponda
  PC.passa = 500;
  finestra().querySelector(".btn-confermo").click();
  await pausa(80);
  PC.passa = 5;
  await vai("B");
};
no = null;
PC.disco.s1["app.js"] = "uno\n";
PC.mod.s1 = ["app.js", "stile.css"];
PC.mod.s2 = ["app.js", "main.py"];
await vai("B");
await menu("File");
await apriFile("app.js");
await vai("A");
await menu("Modifiche");
no = { anche: [], fuori: true }; mandate = []; PC.chieste = [];
await annulla("app.js");
await conCalma();
await pausa(1000);
const mandati = () => PC.chieste.filter((x) => x.azione === "riporta").map((x) => x.progetto + (x.forza ? "!" : "")).join(" ");
ver(!finestra() && mandati() === "s1", "la domanda di una sessione non esce in un'altra, e il file di quella non si tocca", [domanda(), mandati()]);
finestra()?.querySelector(".btn-annulla").click();
await vai("A");
no = null;
PC.come = { "app.js": { stato: "nuovo" } };
pan.querySelector(".pp-ricarica").click();
await finche(() => elenco.querySelector(".pp-file.nuovo"));
await annulla("app.js");
await conCalma();
await menu("File");
await finche(() => schede() === "app.js!");
await pausa(1000);
ver(schede() === "app.js!" && casella.value === "altro\n", "tolto di la': la scheda con lo stesso nome di qui resta", [schede(), casella.value]);
await vai("A");
await menu("Modifiche");
ver(await finche(riga) && riga().textContent.includes("app.js"), "e tornando c'e' ancora come ripensarci", elenco.textContent);
PC.passa = 500;
riga().querySelector("button").click();
await pausa(80);
PC.passa = 5;
await vai("B");
await finche(() => [...elenco.querySelectorAll(".pp-file")].some((b) => b.title === "main.py"));
[...elenco.querySelectorAll(".pp-file")].find((b) => b.title === "main.py").click();
await finche(() => !pan.querySelector(".pp-diff").hidden);
await pausa(1000);
ver(!pan.querySelector(".pp-diff").hidden && PC.disco.s1["app.js"] !== undefined, "«Rimetti» che finisce dopo non chiude quello che leggi qui", [PC.disco.s1]);
PC.mod.s2 = ["main.py"];
await vai("A");

// Un file creato da Jack, e un Jack.exe di prima.
PC.disco.s1["nuovo.js"] = "a\n"; PC.mod.s1 = ["nuovo.js", "altro.js"]; PC.come = { "nuovo.js": { stato: "nuovo" } }; no = null;
PC.disco.s1["altro.js"] = "b\n";
pan.querySelector(".pp-ricarica").click();
await annulla("nuovo.js");
await rispondi(true);
ver(await finche(riga) && riga().textContent.includes("tolto") && nomi() === "altro.js", "un file nuovo tolto si rimette allo stesso modo", elenco.textContent);
vecchio = true; no = { da: "la chat «Colori»" }; mandate = [];
await annulla("altro.js");
await rispondi(true);
await finche(finestra);
ver(/altre chat/.test(domanda()), "con un Jack di prima la domanda e' quella di prima", domanda());
await rispondi(true);
ver(await finche(() => !nomi()) && !riga() && mandate.join(" ") === "riporta riporta!", "e «Rimetti» non c'e'", [mandate, elenco.textContent]);
'''

# ---------------------------------------------------------------- F13: accenti di una volta, e file enormi
VECCHI = r'''
const byte = (t) => Uint8Array.from(t, (c) => c.charCodeAt(0)), tasto = (key, altro = {}) => casella.dispatchEvent(new KeyboardEvent("keydown", { key, bubbles: true, cancelable: true, ...altro }));
PC.disco.s1["clienti.csv"] = byte("citt\xe0;perch\xe9;\x80 10\r\nForl\xec;s\xec;\x80 5\r\n");
PC.disco.s1["foto.dat"] = byte("\xff\xd8" + "a".repeat(9000) + "\x00");
PC.disco.s1["nuovi.txt"] = "perché ✓ 😀\n";
PC.disco.s1["enorme.json"] = "è".repeat(1100000);
PC.disco.s1["quasi.txt"] = "a".repeat(1999990);
PC.disco.s1["avvisa.bat"] = byte("echo Cos\x8d \x81\x8f\x90\x9d\r\n");
PC.mod.s1 = ["app.js", "avvisa.bat", "clienti.csv", "foto.dat", "nuovi.txt", "enorme.json", "quasi.txt"];
await vai("A");
await menu("File");
ver(await apriFile("clienti.csv") && casella.value === "città;perché;€ 10\nForlì;sì;€ 5\n" && statoFile() === "Salvato", "un CSV di Excel si apre con gli accenti giusti", casella.value);
batti("Cantù;no;€ 1\n");
tasto("s", { ctrlKey: true });
ver(await finche(() => statoFile() === "Salvato") && PC.disco.s1["clienti.csv"] === "città;perché;€ 10\nForlì;sì;€ 5\nCantù;no;€ 1\n", "e si salva", PC.disco.s1["clienti.csv"]);
await apriFile("avvisa.bat");
batti("pause\n");
tasto("s", { ctrlKey: true });
ver(await finche(() => statoFile() === "Salvato") && PC.disco.s1["avvisa.bat"] === "echo Cos\x8d \x81\x8f\x90\x9d\npause\n", "in un .bat del Prompt dei comandi i byte che Windows non conosce tornano al PC col loro numero", PC.disco.s1["avvisa.bat"]);
ver(await apriFile("nuovi.txt") && casella.value === "perché ✓ 😀\n", "quelli di oggi come prima", casella.value);
[...pan.querySelectorAll(".ec-voce")].find((b) => b.title === "foto.dat").click();
ver(await finche(() => uno("#avviso")?.textContent.includes("non è di testo")) && !schede().includes("foto.dat"), "una foto resta una foto", schede());

await apriFile("enorme.json");
ver(casella.readOnly && /solo leggere/.test(statoFile()), "un file troppo grande per salvarlo si legge e basta, e lo dice subito", [casella.readOnly, statoFile()]);
casella.setSelectionRange(3, 3);
for (const [k, altro] of [["Tab"], ["Enter"], ["("], ["Backspace"], ["d", { ctrlKey: true }], ["ArrowDown", { altKey: true }]]) tasto(k, altro);
ver(casella.value.length === 1100000 && !schede().includes("*"), "nemmeno coi tasti speciali", [casella.value.length, schede()]);
await apriFile("app.js");
ver(!casella.readOnly && statoFile() === "Salvato", "gli altri si cambiano", statoFile());
PC.disco.s1["enorme.json"] = "{}\n";
await apriFile("enorme.json");
ver(await finche(() => casella.value === "{}\n") && !casella.readOnly && statoFile() === "Salvato", "e se Jack lo accorcia anche questo", [casella.readOnly, statoFile()]);
await apriFile("quasi.txt");
ver(!casella.readOnly && statoFile() === "Salvato", "sotto il limite si puo' scrivere", statoFile());
batti("b".repeat(20));
ver(!casella.readOnly && /non si salva/.test(statoFile()), "se cresce troppo mentre lo scrivi lo dice", statoFile());
casella.setRangeText("", 1999990, 2000010, "end"); casella.dispatchEvent(new Event("input"));
ver(!casella.readOnly && statoFile() === "Salvato", "e togliendo le righe in piu' torna a posto", statoFile());
'''

# ---------------------------------------------------------------- F4, F9: «Esegui»
ESEGUI = r'''
const lanciati = () => PC.chieste.filter((x) => x.azione === "attivita_avvia").map((x) => x.comando), pulsanti = () => [".ec-esegui", ".ec-finestra"].map((x) => !pan.querySelector(x).hidden);
const esegui = async (p) => { const n = lanciati().length; await menu("File"); await apriFile(p); const [avvia, finestra] = pulsanti(); pan.querySelector(".ec-esegui").click(); await finche(() => lanciati().length > n); await pausa(150); return [lanciati().at(-1), finestra]; };

// ---- il comando giusto per quel computer
PC.disco.s1["gioco.pyw"] = PC.disco.s1["tris.py"] = "print(1)\n";
PC.disco.s4 = { "tris.py": "print(1)\n", "gioco.pyw": "print(1)\n", "server.js": "1\n", "index.html": "<h1>ciao</h1>\n" };
PC.mod.s1 = ["tris.py", "gioco.pyw"]; PC.mod.s4 = Object.keys(PC.disco.s4);
PROGETTI.push({ id: "s4", name: "mac", tipo: "codice", code: "cartella", luogo: posto("/Users/verdolini/gioco") });
S.elenco.push({ ...S.elenco[0], id: "D", project_id: "s4", title: "Sul Mac" });
await ricaricaElenco();
await vai("A");
ver(JSON.stringify(await esegui("tris.py")) === '["python \\"tris.py\\"",true]', "Windows: python, e il pulsante per aprirlo in una finestra", lanciati());
ver(JSON.stringify(await esegui("gioco.pyw")) === '["pythonw \\"gioco.pyw\\"",true]', "Windows: pythonw", lanciati());
await vai("D");
ver(JSON.stringify(await esegui("tris.py")) === '["python3 \\"tris.py\\"",false]', "Mac e Linux: python3, senza il pulsante della finestra", lanciati());
ver(JSON.stringify(await esegui("gioco.pyw")) === '["python3 \\"gioco.pyw\\"",false]', "anche per i .pyw", lanciati());
ver(JSON.stringify(await esegui("server.js")) === '["node \\"server.js\\"",false]', "gli altri come prima", lanciati());

// ---- prima salva tutto quello che hai cambiato
const fatte = () => PC.chieste.filter((x) => /^(salva|attivita_avvia)$/.test(x.azione)).map((x) => x.percorso || x.comando).join(" ");
PC.disco.s1["utili.py"] = "x = 1\n"; PC.disco.s1["note.py"] = "1\n"; PC.disco.s1["index.html"] = "<h1>ciao</h1>\n"; PC.disco.s1["stile.css"] = "body{}\n";
PC.mod.s1 = ["tris.py", "utili.py", "note.py", "index.html", "stile.css"];
await vai("A");
await menu("File");
pan.querySelector(".pp-ricarica").click();
await apriFile("utili.py"); batti("x = 2\n");
await apriFile("note.py"); batti("2\n");
await apriFile("tris.py"); batti("print(2)\n");
PC.chieste = [];
pan.querySelector(".ec-esegui").click();
await finche(() => lanciati().length);
ver(fatte() === 'tris.py utili.py note.py python "tris.py"' && !schede().includes("*"), "«Esegui» salva anche gli altri file cambiati, e poi parte", [fatte(), schede()]);
await menu("File");
await apriFile("utili.py"); batti("x = 3\n");
await apriFile("note.py"); batti("3\n");
await apriFile("tris.py");
PC.chieste = []; PC.nonSalva = "utili.py";
pan.querySelector(".ec-esegui").click();
ver(await finche(() => uno("#avviso")?.textContent.includes("tili.py non salvato")) && (await pausa(200), !lanciati().length) && davanti("codice") && schede().includes("utili.py*"), "se uno non si salva lo dice e non parte niente", [fatte(), schede(), uno("#avviso")?.textContent]);
PC.nonSalva = "";
await apriFile("stile.css"); batti("h1{}\n");
await apriFile("index.html");
PC.chieste = [];
pan.querySelector(".ec-esegui").click();
ver(await finche(() => davanti("anteprima")) && fatte() === "utili.py note.py stile.css" && !schede().includes("*"), "vale anche per una pagina", [fatte(), schede()]);

// ---- dalla cartella della sessione
const terminali = () => [...pan.querySelectorAll(".pt-scheda")], campoT = pan.querySelector(".pt-riga input"), davantiT = () => terminali().findIndex((x) => x.classList.contains("selezionata"));
const scriviT = async (c) => { const n = lanciati().length; campoT.value = c; pan.querySelector(".pt-riga").dispatchEvent(new Event("submit", { cancelable: true })); await finche(() => lanciati().length > n); await pausa(150); return lanciati().at(-1); };
await menu("Terminale");
await finche(() => terminali().length);
while (terminali().length > 1) { terminali()[0].querySelector("i").click(); await pausa(30); }
await scriviT("cd sotto");
const dovSei = await scriviT("dir");
ver(/^cd \/d ".+" && dir$/.test(dovSei), "(nel Terminale sei andato in un'altra cartella)", dovSei);
ver((await esegui("tris.py"))[0] === 'python "tris.py"' && terminali().length === 2 && davantiT() === 1, "«Esegui» parte lo stesso da quella della sessione, in un altro terminale", [lanciati().at(-1), terminali().length, davantiT()]);
ver(document.activeElement === campoT, "col cursore li'");
ver((await esegui("tris.py"))[0] === 'python "tris.py"' && terminali().length === 2, "e la volta dopo nello stesso", terminali().length);
terminali()[0].click();
ver((await scriviT("dir")) === dovSei, "quello di prima e' rimasto dov'era", lanciati().at(-1));
ver((await esegui("tris.py"))[0] === 'python "tris.py"' && terminali().length === 2 && davantiT() === 1, "da li' torna in quello libero", [terminali().length, davantiT()]);
await scriviT("dormi");
ver((await esegui("tris.py"))[0] === 'python "tris.py"' && terminali().length === 3 && davantiT() === 2, "se li' c'e' un programma acceso, in uno nuovo", [terminali().length, davantiT()]);
'''

# ---------------------------------------------------------------- F11: quello che cambiano i comandi di Jack e i tuoi programmi
COMANDI = r'''
const comando = (...cambiati) => daSolo("jack-comando-pc", { cambiati }), nonSiSa = () => daSolo("jack-comando-pc", { cambiati: null }); // non lo dice un Jack sul PC di prima
const conto = () => vista("modifiche").querySelector(".pp-conta")?.textContent || "", chieste = (azione) => PC.chieste.filter((x) => x.azione === azione).length;
const elenco = pan.querySelector(".pp-elenco"), diff = pan.querySelector(".pp-diff"), salva = () => casella.dispatchEvent(new KeyboardEvent("keydown", { key: "s", ctrlKey: true, bubbles: true, cancelable: true }));
const apriModifica = async (p) => { await finche(() => elenco.querySelector(`[title="${p}"]`)); elenco.querySelector(`[title="${p}"]`).click(); return finche(() => !diff.hidden && diff.querySelector(".pd-nome").textContent === p); };
const comandi = { piu: undefined, meno: undefined, comando: true, binario: true };

// ---- «rinomina app.js in main.js»: Jack lo fa con un comando
await vai("A");
await menu("File");
await apriFile("stile.css");
await apriFile("app.js");
PC.disco.s1["main.js"] = PC.disco.s1["app.js"]; delete PC.disco.s1["app.js"];
PC.mod.s1 = ["app.js", "main.js", "stile.css"];
PC.come = { "app.js": { ...comandi, stato: "eliminato", sparito: true, ora: "main.js" }, "main.js": { ...comandi, stato: "spostato", era: "app.js" } };
comando(["app.js", "sparito", "main.js"], ["main.js", "nato"]);
ver(await finche(() => statoFile().startsWith("Non c'è più")) && schede() === "stile.css app.js!" && casella.value === "uno\ndue\ntre\n", "la scheda del file che non c'e' piu' resta, col suo testo, e lo dice", [statoFile(), schede(), casella.value]);
ver(await finche(() => albero().includes("main.js")) && !albero().includes("app.js") && conto() === "3", "nell'elenco c'e' il nome nuovo e non quello vecchio", [albero(), conto()]);
ver(!chiediDiUscire(), "ha solo cambiato nome: non c'e' niente da salvare");
batti("mia\n");
ver(schede() === "stile.css app.js*!" && statoFile().startsWith("Non c'è più") && chiediDiUscire(), "se ci scrivi si', e resta detto", [schede(), statoFile()]);
salva();
await finche(finestra);
finestra().querySelector(".btn-confermo").click();
ver(await finche(() => statoFile() === "Salvato") && PC.disco.s1["app.js"] === "uno\ndue\ntre\nmia\n", "salvandolo si chiede, e torna al suo posto", [statoFile(), PC.disco.s1]);
ver(await finche(() => albero().includes("app.js")), "anche nell'elenco", albero());
delete PC.disco.s1["app.js"];
window.dispatchEvent(new Event("focus"));
await finche(() => statoFile().startsWith("Non c'è più"));
salva();
ver(await finche(finestra) && (finestra().querySelector(".btn-confermo").click(), await finche(() => statoFile() === "Salvato")) && "app.js" in PC.disco.s1, "senza averci scritto niente si puo' rimettere lo stesso", [statoFile(), PC.disco.s1]);

// ---- com'e' in Modifiche
await menu("Modifiche");
await apriModifica("app.js");
ver(diff.textContent.includes("Adesso è main.js.") && !diff.querySelector(".pd-annulla"), "del nome di prima si dice dov'e' finito", diff.textContent);
PC.come["app.js"] = { ...comandi };
pan.querySelector(".pp-ricarica").click();
await finche(() => !elenco.querySelector('[title="app.js"]').textContent.includes("eliminato"));
await apriModifica("main.js");
ver(diff.textContent.includes("Prima era app.js") && !diff.querySelector(".pd-annulla"), "uno spostato dice com'era, e non offre «Annulla»: sarebbe perso", diff.textContent);
ver(elenco.querySelector('[title="main.js"]').textContent.includes("spostato"), "e nell'elenco si legge", elenco.textContent);
await apriModifica("app.js");
ver(diff.textContent.includes("L'ha cambiato un comando") && !diff.querySelector(".pd-annulla"), "uno cambiato da un comando nemmeno", diff.textContent);
await apriModifica("stile.css");
ver(!!diff.querySelector(".pd-annulla"), "uno cambiato da Jack si'");
let prima = chieste("differenze");
nonSiSa();
ver(await finche(() => chieste("differenze") > prima) && !diff.hidden, "un comando di cui non si sa niente: il confronto che leggi si rilegge, e resta li'");
ver(!elenco.textContent.includes("Può mancare"), "di solito non manca niente", elenco.textContent);
PC.mancano = true;
nonSiSa();
diff.querySelector(".pd-indietro").click();
ver(await finche(() => elenco.textContent.includes("Può mancare qualche file cambiato da un comando.")), "se il PC non li ha potuti seguire tutti lo dice", elenco.textContent);
PC.mod.s1 = [];
nonSiSa();
ver(await finche(() => elenco.textContent.includes("Nessuna modifica") && elenco.textContent.includes("Può mancare")), "anche quando l'elenco e' vuoto", elenco.textContent);
PC.mancano = false;

// ---- eri altrove mentre Jack lavorava: alla fine e' il PC a dire che cosa e' cambiato
PC.mod.s1 = ["app.js", "main.js", "stile.css"];
await menu("File");
await finche(() => conto() === "3");
await apriFile("stile.css");
delete PC.disco.s1["stile.css"];
PC.come["stile.css"] = { ...comandi, stato: "eliminato", sparito: true, quando: 9 };
window.dispatchEvent(new Event("jack-seguita"));
ver(await finche(() => statoFile().startsWith("Non c'è più")) && schede() === "stile.css! app.js" && casella.value === "body{}\n", "anche allora un file tolto da un comando resta nella sua scheda", [statoFile(), schede()]);
delete PC.disco.s1["app.js"];
PC.come["app.js"] = { stato: "eliminato", quando: 9 };
window.dispatchEvent(new Event("jack-seguita"));
ver(await finche(() => schede() === "stile.css!"), "uno eliminato da Jack si chiude: con «Annulla» torna", schede());

// ---- tolto da un comando il testo c'e' solo qui: non si perde cambiando sessione, ne' chiudendo
ver(document.body.classList.contains("file-da-salvare") && chiediDiUscire(), "la pagina non si ricarica da sola, e chiudendola si chiede");
await vai("B");
await finche(() => albero().includes("main.py"));
ver(chiediDiUscire(), "anche da un'altra sessione");
await vai("A");
ver(await finche(() => schede() === "stile.css!" && statoFile().startsWith("Non c'è più")) && casella.value === "body{}\n", "e tornando c'e' ancora, col suo testo", [schede(), statoFile(), casella.value]);
const chiudiStile = async (si) => { pan.querySelector(".ec-scheda.attiva .ec-scheda-x").click(); await finche(finestra); const domanda = finestra()?.textContent; finestra()?.querySelector(si ? ".btn-confermo" : ".btn-annulla").click(); await pausa(100); return domanda; };
const domanda = await chiudiStile(false);
ver(/Sul PC non c'è più: se lo chiudi adesso lo perdi/.test(domanda) && schede() === "stile.css!", "chiudendo la scheda si chiede, e con Annulla resta", [domanda, schede()]);
await chiudiStile(true);
ver(!schede() && !chiediDiUscire() && !document.body.classList.contains("file-da-salvare"), "confermando si chiude, e non c'e' piu' niente da salvare", schede());
PC.disco.s1["app.js"] = "uno\n";
PC.come["app.js"] = {};

// ---- un file nato senza che la pagina lo sappia: l'ha creato un tuo programma, o un'altra chat
PC.disco.s1["risultato.csv"] = "x\n";
PC.mod.s1 = ["app.js", "risultato.csv"];
vista("codice").click();
ver(await finche(() => albero().includes("risultato.csv")), "rientrando in File c'e'", albero());
await apriFile("app.js");
await pausa(600); // la rilettura per l'ultimo file cambiato arriva un attimo dopo: non e' di questo conto
prima = chieste("modifiche");
const letti = chieste("apri");
vista("modifiche").click(); vista("codice").click();
await pausa(600);
ver(chieste("modifiche") - prima === 2 && chieste("apri") - letti === 1, "rientrarci costa una richiesta per l'elenco e una per il file davanti", [chieste("modifiche") - prima, chieste("apri") - letti]);
prima = chieste("modifiche");
PC.mod.s1 = [...PC.mod.s1, ...Array.from({ length: 60 }, (_, i) => "f" + i + ".txt")];
comando(...PC.mod.s1.slice(2).map((p) => [p, "nato"]));
ver(await finche(() => albero().includes("f59.txt")) && conto() === "62" && chieste("modifiche") - prima === 1, "sessanta file da un comando solo: una richiesta sola", [conto(), chieste("modifiche") - prima]);

// ---- dal Terminale
await menu("Terminale");
PC.genera = () => { PC.mod.s1 = ["app.js"]; };
pan.querySelector(".pt-riga input").value = "python pulisci.py";
pan.querySelector(".pt-riga").requestSubmit();
ver(await finche(() => conto() === "1"), "finito un tuo programma il numero delle modifiche si aggiorna", conto());
PC.lento = true;
prima = chieste("attivita_leggi");
pan.querySelector(".pt-riga input").value = "python lento.py";
pan.querySelector(".pt-riga").requestSubmit();
await finche(() => chieste("attivita_leggi") > prima);
await menu("File");
await pausa(600); // l'elenco letto entrando e' gia' arrivato
PC.scrive = "riga\n".repeat(200);
await finche(() => !PC.scrive);
PC.mod.s1 = ["app.js", "esito.csv"];
PC.lento = false;
ver(await finche(() => albero().includes("esito.csv")) && conto() === "2", "anche se finisce mentre guardi File: l'elenco si rilegge da solo", [albero(), conto()]);
await menu("Terminale");
const scritte = pan.querySelector(".pt-uscita"), fondo = () => scritte.scrollHeight - scritte.scrollTop - scritte.clientHeight;
ver(await finche(() => scritte.scrollHeight > 1000 && fondo() < 40), "e tornando nel Terminale si vedono le ultime righe, arrivate intanto", [scritte.scrollHeight, fondo()]);
scritte.scrollTop = 200;
scritte.dispatchEvent(new Event("scroll")); // quello vero arriva col quadro dopo, e col tempo finto non si sa quando
await menu("File"); await menu("Terminale");
ver(scritte.scrollTop === 200, "chi stava rileggendo piu' su resta dov'era", scritte.scrollTop);
PC.genera = null;

// ---- una pagina nata da un comando non si apre da sola
pan.querySelector(".pp-chiudi").click();
comando(["bozza.html", "nato"]);
await pausa(500);
ver(pan.hidden && uno("#btn-pannello-pc").classList.contains("novita-file"), "col pannello chiuso resta il segno sul pulsante");

// ---- dove l'elenco e' quello vero (qui non e' una tua cartella)
await JackCode.apriHome();
await menu("File");
await nuovoFile("gioco.py");
const qui = JackCode.stato().sessione.id;
await finche(() => albero().includes("gioco.py"));
PC.disco[qui]["punteggi.json"] = "1";
nonSiSa();
ver(await finche(() => albero().includes("punteggi.json")) && schede() === "gioco.py!", "un comando di cui non si sa niente: l'elenco si rilegge da solo", [albero(), schede()]);
delete PC.disco[qui]["gioco.py"];
nonSiSa();
ver(await finche(() => statoFile().startsWith("Non c'è più") && !albero().includes("gioco.py")), "e anche il file davanti", [statoFile(), albero()]);
S.arriva({ t: "pronto", in_corso: [], attese: [] });
PC.disco[qui]["registro.txt"] = "1";
S.arriva({ t: "risveglio", c: conversazioneAttivaId });
ver(await finche(() => albero().includes("registro.txt")), "e quando finisce un programma che Jack aveva lasciato acceso", albero());
'''

GRUPPI = [("non salvati", NON_SALVATI), ("usate", USATE), ("mai toccate", MAI_USATE), ("anteprima", ANTEPRIMA), ("tastiera", TASTIERA), ("modifiche", MODIFICHE), ("numeri", NUMERI), ("spento", SPENTO), ("seguita", SEGUITA), ("posto", POSTO), ("colori", COLORI), ("tardi", TARDI), ("annulla", ANNULLA), ("vecchi", VECCHI), ("esegui", ESEGUI), ("comandi", COMANDI)]
ok = True
for nome, scenari in GRUPPI:
    if len(sys.argv) > 1 and sys.argv[1] not in nome:
        continue
    righe = pagina_vera.prova(MONDO + scenari, miei=("jackcode.js", "pannello-browser.js", "finestre.js", "chat-invio.js", "diretta.js"), code=True)
    if righe is None:
        print("SALTATA  nessun browser utilizzabile")
        sys.exit(0)
    print(f"--- {nome}\n" + "\n".join(righe))
    ok &= not any(r.startswith("FAIL") for r in righe) and any(r.endswith("arrivato in fondo") for r in righe)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
