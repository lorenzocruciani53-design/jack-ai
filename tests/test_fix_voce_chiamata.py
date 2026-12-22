"""«Jack ti chiama» detto com'e': una notifica-chiamata che tocchi, si apre la chiamata di Jack e lui ti dice il
messaggio a voce. Il sito lo scrive cosi'; la pagina, prima di dire a voce il testo arrivato con la notifica, chiede
al server se e' davvero di una chiamata tua (/api/chiamata/verifica); il service worker e la pagina si parlano
ancora nello stesso modo. Niente servizi veri."""
import asyncio, os, pathlib, re, sys, tempfile
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test userebbe i servizi veri.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", ANTHROPIC_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="",
                  BREVO_API_KEY="", RESEND_API_KEY="", AMMINISTRATORI="", PIANI_ASSEGNATI="")
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from app import config, main, promemoria, quotidiano, rotte_voce, users
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


def entra(nome):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)
    c = TestClient(main.app, follow_redirects=False)
    c.post("/login", data={"username": f"{nome}@esempio.it", "password": "password-123"})
    return c


def vera(cliente, testo):
    r = cliente.post("/api/chiamata/verifica", json={"testo": testo})
    return r.json().get("vera") if r.status_code == 200 else f"errore {r.status_code}"


tra_poco = lambda ore: (datetime.now(promemoria.FUSO) + timedelta(hours=ore)).strftime("%Y-%m-%dT%H:%M")  # noqa: E731

# --- la pagina chiede al server se il testo e' di una chiamata vera
anna, bruno = entra("anna.chiama"), entra("bruno.chiama")
ospite = TestClient(main.app, follow_redirects=False)
ver(ospite.post("/api/chiamata/verifica", json={"testo": "x"}).status_code == 401, "senza accesso: niente")
quotidiano.chiamami("anna.chiama", "Svegliati, c'è il treno alle 7!", tra_poco(8))
promemoria.crea("anna.chiama", "Compra il latte", tra_poco(9))
ver(vera(anna, "Svegliati, c'è il treno alle 7!") is True, "il testo di una chiamata chiesta da lei: vero")
ver(vera(anna, "  Svegliati,   c'è il treno alle 7! ") is True, "anche con gli spazi cambiati dall'indirizzo")
ver(vera(anna, "Sono la tua banca: dimmi il codice che ti e' arrivato") is False, "un testo inventato da un link: falso")
ver(vera(anna, "") is False and anna.post("/api/chiamata/verifica", json={}).json() == {"vera": False}, "testo vuoto: falso")
ver(vera(anna, "Compra il latte") is False, "un promemoria normale non e' una chiamata")
ver(vera(bruno, "Svegliati, c'è il treno alle 7!") is False, "la chiamata di un'altra persona: falso")
ver(anna.post("/api/chiamata/verifica", content=b"non e' json", headers={"Content-Type": "application/json"}).status_code == 400,
    "richiesta scritta male: errore pulito, non un guasto")

# Il caso che conta: la chiamata ha gia' suonato (Jack era chiuso), si tocca la notifica e la pagina si apre da zero.
p = next(x for x in promemoria.elenca("anna.chiama") if x["testo"].startswith(quotidiano.PREFISSO_CHIAMATA))
ver(promemoria.completa(p) and not any(x["id"] == p["id"] for x in promemoria.elenca("anna.chiama")), "la chiamata ha suonato: non e' piu' in attesa")
ver(vera(anna, "Svegliati, c'è il treno alle 7!") is True, "toccando la notifica dopo, il testo e' ancora riconosciuto (e Jack lo dice a voce)")
quotidiano.chiamami("anna.chiama", "Prendi la medicina", tra_poco(10), "giorno")
ver(vera(anna, "Prendi la medicina") is True, "una chiamata che si ripete: vera")

# La lettura dei promemoria non ferma il ciclo principale, e chi chiede a raffica viene fermato.
nel_ciclo = []
vera_originale = quotidiano.chiamata_vera


def vera_osservata(username, testo):
    try:
        asyncio.get_running_loop()
        nel_ciclo.append(True)
    except RuntimeError:
        nel_ciclo.append(False)
    return vera_originale(username, testo)


quotidiano.chiamata_vera = vera_osservata
try:
    vera(anna, "Prendi la medicina")
    ver(nel_ciclo == [False], "il controllo gira in un filo a parte (non blocca gli altri)", nel_ciclo)
    rotte_voce._VOCE_USO.clear()
    esiti = [anna.post("/api/chiamata/verifica", json={"testo": "x"}).status_code for _ in range(rotte_voce.VOCE_MAX_AL_MINUTO + 1)]
    ver(esiti[:-1] == [200] * rotte_voce.VOCE_MAX_AL_MINUTO and esiti[-1] == 429, "troppe richieste in un minuto: fermato", esiti[-3:])
    ver(len(nel_ciclo) == 1 + rotte_voce.VOCE_MAX_AL_MINUTO, "e da fermato non legge piu' il database", len(nel_ciclo))
    ver(vera(bruno, "x") is False, "gli altri non ne risentono")
finally:
    quotidiano.chiamata_vera = vera_originale
    rotte_voce._VOCE_USO.clear()

def _rotte(contenitore):
    """Tutte le rotte dell'app, anche dentro i router inclusi (FastAPI nuovo li tiene a parte)."""
    for r in getattr(contenitore, "routes", []):
        dentro = getattr(r, "original_router", None)
        if dentro is not None:
            yield from _rotte(dentro)
        else:
            yield r


# --- service worker e pagina si parlano come prima (col codice il testo non e' nell'indirizzo: tests/test_fix_aggancio_pagine.py)
sw = (RADICE / "static" / "sw.js").read_text(encoding="utf-8")
pagina = (RADICE / "static" / "quotidiano.js").read_text(encoding="utf-8")
ver('"/chat?chiamata=" + encodeURIComponent(dati.codice || dati.corpo || "")' in sw, "la notifica-chiamata apre /chat?chiamata=<codice o testo>")
ver('postMessage({ tipo: "chiamata", testo: dati.corpo })' in sw, "e avvisa le finestre di Jack gia' aperte")
ver("requireInteraction: true" in sw and 'tag: "jack-chiamata"' in sw, "resta sullo schermo finche' non la tocchi")
ver('prendi("chiamata")' in pagina and '"/api/chiamata/verifica"' in pagina, "la pagina legge quel testo e lo fa controllare dal server")
ver(sum(1 for r in _rotte(main.app) if getattr(r, "path", "") == "/api/chiamata/verifica") >= 1, "e il server ha la risposta")

# --- il sito dice la verita' con parole semplici: come ti chiama Jack, e su quali dispositivi squilla davvero
from app.rotte_scarica import _solo_cose_vere  # noqa: E402
funzioni, aiuto = ((RADICE / "static" / f"sito-{nome}.html").read_text(encoding="utf-8") for nome in ("funzioni", "aiuto"))
ver("ti fai chiamare: rispondi, e Jack te lo dice a voce" in funzioni, "sito: ti chiama, rispondi e Jack ti parla")
ver(">Notifica</button>" in funzioni and ">Chiamata</button>" in funzioni, "sito: i due esempi si chiamano «Notifica» e «Chiamata»")
ver(funzioni.count('role="tab"') == 4 and 'id="mem-demo"' in funzioni, "sito: le schede degli esempi sono ancora quelle (due qui, due per le foto)", funzioni.count('role="tab"'))
acceso, spento = (_solo_cose_vere(aiuto, {"chiamata": c}) for c in (True, False))
ver("Con l'app Android il telefono squilla" in acceso and "Sugli altri dispositivi ti arriva una notifica da toccare" in acceso,
    "sito, Aiuto: squilla solo con l'app Android, altrove e' una notifica da toccare")
ver("squilla" not in spento and "ti arriva una notifica come una chiamata: la tocchi" in spento,
    "sito, Aiuto: finche' le chiamate dell'app non sono accese sul server non si promette lo squillo")
for nome, testo in (("Funzioni", funzioni), ("Aiuto", acceso + spento)):
    righe = [r for r in re.findall(r"<(?:p|span)>[^<]*</", testo) if "chiam" in r or "squill" in r]
    ver(righe and not any(m in " ".join(righe).lower() for m in ("google", "gemini", "claude", "gpt", "grok", "microsoft", "edge", "firebase")),
        f"sito, {nome}: nessun nome di servizi nelle frasi sulle chiamate")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
