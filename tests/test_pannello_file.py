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
  await pausa(PC.passa);
  if (!PC.acceso) return spento();
  const voce = (p) => ({ percorso: p, stato: "modificato", piu: 1, meno: 1, ...(PC.come?.[p] || {}) });
  if (azione === "modifiche") return J({ ok: true, file: ((PC.modDi?.[b.chat]) || PC.mod[b.progetto] || []).map(voce) });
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
  if (b.azione === "salva") {
    if (b.vista === "" && b.percorso in disco) return J({ error: "C'è già.", conflitto: "esiste" }, 409);
    disco[b.percorso] = b.contenuto;
    return J({ ok: true, impronta: impronta(b.contenuto), nuovo: true });
  }
  if (b.azione === "attivita_avvia") return J({ ok: true, n: 0, accesa: false, codice: 0, testo: "fatto " + b.comando });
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
S.su["/api/conversations"] = (init) => (init.method === "POST" ? S.nasce(JSON.parse(init.body)) : J({ conversations: S.elenco, projects: PROGETTI, pin_impostato: false, sbloccato: false }));
S.cancellate = [];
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

GRUPPI = [("non salvati", NON_SALVATI)]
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
