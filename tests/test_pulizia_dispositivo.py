"""Uscendo da Jack (o scollegati da lontano) sul dispositivo restano solo le sue preferenze: niente chat, cartelle, testi,
sveglie del telefono. E le schede del Team scritte senza rete partono solo per chi le ha scritte, nel suo Team.
Le pagine sono quelle vere, in un browser senza finestra. Uso: python tests/test_pulizia_dispositivo.py"""
import html
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "tests"))
import pagina_vera  # noqa: E402

ko = fatti = 0


def ver(cond, cosa, extra=""):
    global ko, fatti
    fatti += 1
    if not cond:
        ko += 1
        print("FAIL", cosa, extra)


def leggi(nome):
    return (RADICE / "static" / nome).read_text(encoding="utf-8")


def apri(corpo: str) -> dict | None:
    """Apre una pagina e ritorna quello che ha scritto in #esito (JSON). None: qui un browser non parte."""
    browser = pagina_vera.trova_browser()
    if not browser:
        return None
    cartella = pathlib.Path(tempfile.mkdtemp(prefix="jack-pulizia-"))
    try:
        (cartella / "p.html").write_text(corpo, encoding="utf-8")
        r = subprocess.run([browser, "--headless=new", "--force-prefers-no-reduced-motion", "--disable-gpu", "--no-first-run", "--disable-extensions", "--disable-sync",
                            "--disable-background-networking", "--disable-component-update", "--disable-default-apps", "--mute-audio",
                            "--lang=it-IT", "--host-resolver-rules=MAP * ~NOTFOUND", f"--user-data-dir={cartella / 'profilo'}",
                            "--virtual-time-budget=90000", "--dump-dom", (cartella / "p.html").as_uri()], capture_output=True, timeout=100)
        dom = r.stdout.decode("utf-8", "replace")
    except (subprocess.TimeoutExpired, OSError):
        return None
    finally:
        shutil.rmtree(cartella, ignore_errors=True)
    trovato = re.search(r'<pre id="esito">(.*?)</pre>', dom, re.S)
    return json.loads(html.unescape(trovato[1])) if trovato else ({} if "<html" in dom else None)


SCRIVI = """const esito = (x) => { const p = document.createElement("pre"); p.id = "esito"; p.textContent = JSON.stringify(x); document.body.append(p); };
const pausa = (ms) => new Promise((ok) => setTimeout(ok, ms));
const errori = []; addEventListener("error", (e) => errori.push(e.message)); addEventListener("unhandledrejection", (e) => errori.push("promessa: " + (e.reason?.message || e.reason)));"""
# Il telefono, il service worker, le notifiche e il server, finti: scrivono quello che ricevono.
FINTI = SCRIVI + """
const T = { tolte: [], messe: [], dimentica: 0, cassetti: [], mandate: [], accesso: true, risposte: {} };
window.T = T;
const finto = (dove, nome, valore) => Object.defineProperty(dove, nome, { value: valore, configurable: true, writable: true });
const app = { isNativePlatform: () => T.app, getPlatform: () => (T.app ? "android" : "web"), isPluginAvailable: () => T.app, Plugins: {
  LocalNotifications: { cancel: async ({ notifications }) => T.tolte.push(...notifications.map((n) => n.id)), getPending: async () => ({ notifications: T.inAttesa || [] }),
    checkPermissions: async () => ({ display: "granted" }), schedule: async ({ notifications }) => T.messe.push(...notifications.map((n) => n.title)) },
  IconaApp: { tokenNotifiche: async () => ({ token: "t".repeat(120) }) } } };
finto(window, "Capacitor", app);
finto(window, "caches", { delete: async (n) => { T.cassetti.push(n); return true; }, open: async () => ({ keys: async () => [] }) });
finto(navigator, "serviceWorker", { controller: { postMessage: (m) => { if (m.tipo === "dimentica") T.dimentica++; } }, addEventListener() {},
  getRegistration: async () => ({ pushManager: { getSubscription: async () => T.iscritto && { toJSON: () => ({ endpoint: "https://fcm.googleapis.com/fcm/send/x", keys: { p256dh: "a", auth: "b" } }) } } }) });
finto(window, "Notification", class { static permission = "granted"; });
window.fetch = async (u, o = {}) => {
  const dove = String(u).replace(/^file:\\/\\/\\/[A-Za-z]:/, "").replace(/^file:\\/\\//, "");
  if (o.body) T.mandate.push([dove, JSON.parse(o.body)]);
  const dato = T.risposte[dove];
  return new Response(JSON.stringify(dato || {}), { status: T.accesso ? 200 : 401 });
};
"""
PRIVATE = ["jack-cache-chat", "jack-cache-code", "jack-saluto", "jack-foto", "jack-facciata-code", "jack-misure-foto", "jack-tessera",
           "jack_voce_saluti", "jack_voce_chiama", "jack-lavagna:abc:12", "jack-lavagna-ordine", "jack-lavagna-di", "jack_code_recenti", "jack_code_pc",
           "jack_code_pagina_s1", "jack-quiz", "jack_lavori_visti", "jack-fuso", "jack_progetti_aperti", "jack_promemoria_programmati",
           "jack-token-app", "jack-prova-ultimo:nora:2026", "jack_profilo_provato_nora", "jack_pc_rimandato", "jack-forme-vocali",
           "jack_team_ok", "jack_code_ok", "jack_tab_protetta", "jack_una_cosa_di_domani"]
RESTANO = ["jack_aspetto_v2", "jack-lingua-app", "jack_sidebar", "jack_mic", "jack_notifiche", "jack_promemoria_telefono", "jack_novita_viste",
           "jack_code_largo_jack-code", "jack_gruppo_chat", "jack_team_coda", "jack_entra_app", "di-un-altro"]
RIEMPI = "for (const k of %s) localStorage.setItem(k, k === 'jack_promemoria_programmati' ? '[11,12]' : k === 'jack_aspetto_v2' ? '{}' : 'x');" % json.dumps(PRIVATE + RESTANO)

# 1. quello che resta e quello che se ne va
r = apri(f"""<!DOCTYPE html><html><head><meta charset="utf-8"></head><body><script>{FINTI}{RIEMPI}
localStorage.setItem("jack_primo_lavoro", "x"); sessionStorage.setItem("jack-bozza", "testo privato"); sessionStorage.setItem("jack_apertura", "1");
T.app = true; T.inAttesa = [{{ id: 77 }}];</script><script>{leggi("pulizia.js")}</script><script>(async () => {{
  pulisciDispositivo(["jack_primo_lavoro"]); await pausa(50);
  const col = Object.keys(localStorage).sort(); pulisciDispositivo(); await pausa(50);
  esito({{ col, senza: Object.keys(localStorage).sort(), sessione: Object.keys(sessionStorage), T, errori }});
}})();</script></body></html>""")
if r is None:
    print("SALTATO: qui un browser non parte")
    sys.exit(0)
ver(r.get("senza") == sorted(RESTANO), "uscendo restano solo le preferenze del dispositivo",
    sorted(set(r.get("senza") or []) ^ set(RESTANO)))
ver(r.get("col") == sorted([*RESTANO, "jack_primo_lavoro"]), "alla pagina di accesso resta anche la richiesta scritta sul sito", r.get("col"))
ver(r.get("sessione") == ["jack_apertura"], "via anche la bozza della scheda aperta", r.get("sessione"))
ver({11, 12, 77} <= set(r["T"]["tolte"]), "i promemoria nella sveglia del telefono si tolgono", r["T"]["tolte"])
ver(r["T"]["dimentica"] == 2 and "jack-saluti" in r["T"]["cassetti"], "via le pagine tenute pronte e le voci delle chiamate", r["T"])
ver(not r["errori"], "nessun errore", r["errori"])

# 2. ogni nome che le pagine salvano e' stato pensato: o e' tra quelli che restano, o sparisce. Le chiavi che restano esistono.
tutto = "\n".join(leggi(p.name) for p in (RADICE / "static").glob("*.js") if p.name != "pulizia.js") + leggi("login.html")
fisse = re.findall(r'"(jack[_-][\w-]+)"', leggi("pulizia.js").split("const RESTA = ", 1)[1].split("]);", 1)[0])
ver(len(fisse) > 15 and all(k in tutto for k in fisse if k != "jack_voce_chiama"), "chi resta esiste ancora", [k for k in fisse if k not in tutto])

# 3. la pagina di accesso vera
pagina = leggi("login.html").replace('<script src="/static/pulizia.js"></script>', f'<script>{leggi("pulizia.js")}</script>')
pagina = re.sub(r"<body([^>]*)>", lambda m: f"<body{m[1]}><script>{FINTI}{RIEMPI}T.app = true;</script>", pagina, count=1)
pagina = pagina.replace("</body>", "<script>(async () => { await pausa(300); esito({ restano: Object.keys(localStorage).sort(), dimentica: T.dimentica, tolte: T.tolte }); })();</script></body>")
r = apri(pagina)
ver(r and r["restano"] == sorted(RESTANO) and r["dimentica"] == 1 and 11 in r["tolte"], "scollegati da lontano: la pagina di accesso ripulisce tutto", r)

r = apri(re.sub(r"<body([^>]*)>", r"<body\1 data-dentro>", pagina, count=1))
ver(r and set(PRIVATE) <= set(r["restano"]) and r["dimentica"] == 0 and not r["tolte"], "se c'e' dentro qualcuno (un link dell'email) non si tocca niente", r)
r = apri(f"""<!DOCTYPE html><html><head><meta charset="utf-8"></head><body><script>{FINTI}{RIEMPI}T.app = true;</script><script data-subito>{leggi("pulizia.js")}</script>
<script>(async () => {{ await pausa(50); esito({{ restano: Object.keys(localStorage).sort(), dimentica: T.dimentica }}); }})();</script></body></html>""")
ver(r and r["restano"] == sorted(RESTANO) and r["dimentica"] == 1, "entrando al posto di un altro si pulisce subito", r)

# 4. le notifiche riprese da sole
AVVISI = f'<script>{leggi("pulizia.js")}</script><script>{leggi("avvisi.js")}</script>'
r = apri(f"""<!DOCTYPE html><html><head><meta charset="utf-8"></head><body><script>{FINTI}</script>{AVVISI}<script>(async () => {{
  const conto = (d) => {{ dispatchEvent(new CustomEvent("jack-account", {{ detail: d }})); return pausa(4500); }};
  await conto({{ username: "nora", notifiche_qui: true }}); const accese = T.mandate.length;
  esito({{ accese, errori }});
}})();</script></body></html>""")
ver(r and r["accese"] == 0 and not r["errori"], "gia' accese: la pagina non chiede niente", r)
r = apri(f"""<!DOCTYPE html><html><head><meta charset="utf-8"></head><body><script>{FINTI}T.iscritto = true;</script>{AVVISI}<script>(async () => {{
  dispatchEvent(new CustomEvent("jack-account", {{ detail: {{ username: "nora", notifiche_qui: false }} }})); await pausa(4500);
  const una = [...T.mandate]; T.iscritto = false; await JackAvvisi.riprendi(); esito({{ una, dopo: T.mandate.length, errori }});
}})();</script></body></html>""")
ver(r and len(r["una"]) == 1 and r["una"][0][0] == "/api/push/sottoscrivi" and r["una"][0][1]["riprendi"] is True and r["una"][0][1]["endpoint"]
    and r["dopo"] == 1 and not r["errori"], "rientrando le chiede indietro, una volta; senza iscrizione nel browser no", r)

# 5. nell'app: accesso chiuso da lontano, le sveglie si tolgono; rientrando il telefono rimanda il suo indirizzo
r = apri(f"""<!DOCTYPE html><html><head><meta charset="utf-8"></head><body><script>{FINTI}T.app = true; T.accesso = false;
localStorage.setItem("jack_promemoria_telefono", "1"); localStorage.setItem("jack_promemoria_programmati", "[5,6]");
localStorage.setItem("jack-token-app", JSON.stringify({{ t: "t".repeat(120), g: new Date().toISOString().slice(0, 10) }}));</script>{AVVISI}
<script>{leggi("app-nuova.js")}</script><script>(async () => {{
  await pausa(200); const tolte = [...T.tolte], elenco = localStorage.getItem("jack_promemoria_programmati");
  T.accesso = true; T.mandate.length = 0; await pausa(6000); const oggi = T.mandate.filter((x) => x[0] === "/api/push/app").length;
  await JackAvvisi.riprendi(); esito({{ tolte, elenco, oggi, poi: T.mandate.filter((x) => x[0] === "/api/push/app").length, errori }});
}})();</script></body></html>""")
ver(r and r["tolte"] == [5, 6] and r["elenco"] == "[]", "app con l'accesso chiuso: i promemoria non suonano piu'", r)
ver(r and r["oggi"] == 0 and r["poi"] == 1, "gia' mandato oggi non lo rimanda, rientrando si'", r)

# 6. la coda del Team
CODA = [{"modulo": "rapportini", "scheda": "r", "corpo": {"valori": {"n": chi or "di-prima"}}, "quando": 1_000 + i if vecchia else "ORA+" + str(i), **({"chi": chi, "team": team} if chi else {})}
        for i, (chi, team, vecchia) in enumerate([("nora", "T1", False), ("ugo", "T1", False), ("nora", "T2", False), ("ugo", "T1", True), (None, None, False)])]
r = apri(f"""<!DOCTYPE html><html><head><meta charset="utf-8"></head><body><script>{FINTI}
const coda = {json.dumps(CODA)}.map((x) => ({{ ...x, quando: typeof x.quando === "string" ? Date.now() + Number(x.quando.slice(4)) : x.quando }}));
localStorage.setItem("jack_team_coda", JSON.stringify(coda));
const spedite = []; let rete = true, team = null; const avvisi = [];
window.JackTeam = {{ get team() {{ return team; }}, viste: {{}}, h: () => document.createElement("div"), avviso: (t) => avvisi.push(t), metti() {{}}, esempi() {{}},
  api: async (dove, corpo) => {{ if (!rete) throw new Error("Failed to fetch"); if (corpo) spedite.push(corpo.valori.n); return {{}}; }} }};
window.caricate = 0;</script><script>{leggi("team-schede.js")}</script><script>(async () => {{
  const resta = () => JSON.parse(localStorage.getItem("jack_team_coda")).map((x) => `${{x.chi || "-"}}/${{x.team || "-"}}`);
  await pausa(3000); const senzaTeam = [...spedite];
  team = {{ id: "T1", io: {{ id: "nora" }} }}; rete = false; await pausa(2500); const senzaRete = [spedite.length, resta().length];
  rete = true; dispatchEvent(new Event("online")); await pausa(500);
  esito({{ senzaTeam, senzaRete, spedite, resta: resta(), avvisi, errori }});
}})();</script></body></html>""")
ver(r and r["senzaTeam"] == [], "finche' non si sa chi c'e' non parte niente", r)
ver(r and r["senzaRete"] == [0, 4], "senza rete restano in coda (via solo quella di un altro, vecchia di mesi)", r)
ver(r and sorted(r["spedite"]) == ["di-prima", "nora"], "partono solo le sue, nel suo Team", r)
ver(r and sorted(r["resta"]) == ["nora/T2", "ugo/T1"], "quelle degli altri aspettano chi le ha scritte", r)

# Una scheda con le sue foto esiste solo sul telefono: si toglie quando e' arrivata, o se il server l'ha letta e non la vuole.
APRI_CODA = f"""<!DOCTYPE html><html><head><meta charset="utf-8"></head><body><script>{FINTI}
const coda = ["uno", "due", "tre"].map((n, i) => ({{ modulo: "rapportini", scheda: "r", corpo: {{ valori: {{ n }} }}, quando: Date.now() + i, chi: "nora", team: "T1" }}));
localStorage.setItem("jack_team_coda", JSON.stringify(coda));
const spedite = [], prove = [], avvisi = []; let come = "";
window.JackTeam = {{ team: {{ id: "T1", io: {{ id: "nora" }} }}, viste: {{}}, h: () => document.createElement("div"), avviso: (t) => avvisi.push(t), metti() {{}}, esempi() {{}},
  api: async (dove, corpo) => {{
    if (!corpo) return {{}};
    prove.push(corpo.valori.n);
    if (come === "Load failed") throw new TypeError(come);
    if (come && (come !== 400 || corpo.valori.n === "due")) throw Object.assign(new Error("no " + come), {{ stato: come }});
    spedite.push(corpo.valori.n); return {{}}; }} }};</script><script>{leggi("team-schede.js")}</script><script>(async () => {{
  const resta = () => JSON.parse(localStorage.getItem("jack_team_coda")).map((x) => x.corpo.valori.n).sort().join();
  const storia = {{}};
  for (const c of ["Load failed", 401, 429, 503, 400]) {{ come = c; prove.length = 0; dispatchEvent(new Event("online")); await pausa(300); storia[c] = [prove.length, resta()]; }}
  esito({{ storia, spedite, avvisi, errori }});
}})();</script></body></html>"""
r = apri(APRI_CODA)
ver(r and all(r["storia"][c][1] == "due,tre,uno" for c in ("Load failed", "401", "429", "503")), "rete che manca (detta come su iPhone), accesso da rifare, server che riparte: restano tutte", r)
ver(r and [r["storia"][c][0] for c in ("Load failed", "401", "503")] == [3, 1, 1], "se il server c'e' ma non puo', ci si ferma alla prima", r and r["storia"])
ver(r and r["storia"]["400"][1] == "" and sorted(r["spedite"]) == ["tre", "uno"] and any("non è partita" in x for x in r["avvisi"]) and not r["errori"],
    "quella che il server non vuole si toglie e lo si dice, le altre partono", r)
# Il numero della risposta sta sull'errore vero di team.js: senza, le due cose non si distinguono.
r = apri(f"""<!DOCTYPE html><html><head><meta charset="utf-8"></head><body><script>{FINTI}</script><script>{leggi("team.js").split("const ICONE = {", 1)[0].replace("(() => {", "(() => { window.provaApi = (...a) => api(...a);", 1)}
}})();</script><script>(async () => {{
  const prova = async (stato) => {{ window.fetch = async () => {{ if (!stato) throw new TypeError("Load failed"); return new Response("{{}}", {{ status: stato }}); }};
    try {{ await provaApi("/x", {{}}); return "bene"; }} catch (e) {{ return e.stato ?? null; }} }};
  esito([await prova(200), await prova(400), await prova(503), await prova(0)]);
}})();</script></body></html>""")
ver(r == ["bene", 400, 503, None], "l'errore dice il numero della risposta, o niente se il server non ha risposto", r)

# 7. la pagina di accesso non resta nel dispositivo
sw = leggi("sw.js")
ver('pagina !== "/") cache.put(' in sw and 'c.delete("/")' in sw, "senza rete non si riapre la pagina di accesso a chi e' dentro")

print(f"\n{fatti - ko} ok, {ko} falliti")
sys.exit(1 if ko else 0)
