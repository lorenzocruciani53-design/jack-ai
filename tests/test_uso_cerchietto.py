"""L'orbita dell'uso accanto al nome (static/uso.js) e i suoi conti (/api/uso): gli stessi di Impostazioni › Piano, solo i
limiti che contano davvero, sempre in percentuale, niente altro dell'account. Sta nella pagina principale: i riquadri affiancati la avvisano. Gli
avvisi del limite di Gratis si traducono. (Come si comporta a schermo: test_fix_chat_pagina_vera.py.)"""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", SMTP_HOST="", JACK_PERSONALE="", RENDER_EXTERNAL_URL="", PIANI_ASSEGNATI="", AMMINISTRATORI="capo@prova.it")
for nome in ("TETTO_GIORNO_GRATIS", "SOGLIA_RISERVE_GRATIS"):
    os.environ.pop(nome, None)
import sys
sys.path.insert(0, str(RADICE)); sys.path.insert(0, str(RADICE / "scripts"))
os.environ.setdefault("SECRET_KEY", "t")
import json
import re
from datetime import datetime

from fastapi.testclient import TestClient

from app import crediti, main, pagamenti, piani, preferenze, users
import in_prova; in_prova.account_registrati()  # chi si registra qui ha ancora la prova di Plus in corso  # noqa: E402,E702

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

for nome in ("gina", "piero", "capo"):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
preferenze.aggiorna_interni("gina", lambda d: d.__setitem__("_prova", {"piano": "plus", "fino": "2000-01-01T00:00:00+00:00"}))
crediti._ora = lambda: datetime(2030, 3, 13, 9, 0, tzinfo=piani._fuso()).timestamp()


def entra(nome):
    c = TestClient(main.app)
    assert c.post("/login", data={"username": nome, "password": "segreta123"}).status_code == 200
    return c


# --- i conti
chk("senza accesso non risponde", TestClient(main.app).get("/api/uso").status_code == 401)
gina = entra("gina")
for _ in range(12):
    crediti.prenota_messaggio("gina")
r = gina.get("/api/uso")
uso, tutto = r.json(), gina.get("/api/whoami").json()
tutto["crediti"].pop("pagamenti_attivi")  # serve solo alla pagina Piano
c = uso["crediti"]
chk("Gratis: 12 messaggi su 50, conta solo il giorno", uso["piano"] == "gratis" and c["regola"]["giorno"] == 50 and c["giorno_rimasti"] == 38
    and c["conta_ore"] is False and c["conta_settimana"] is False, c)
chk("gli stessi conti di Impostazioni › Piano", all(uso[k] == tutto[k] for k in ("piano", "crediti", "media")), {k: (uso[k], tutto.get(k)) for k in ("piano", "crediti", "media") if uso[k] != tutto.get(k)})
chk("e nient'altro dell'account", set(uso) == {"piano", "piano_dal_team", "amministratore", "crediti", "credito", "media"} and uso["piano_dal_team"] is False and len(r.content) < 4000 and "@" not in r.text, (sorted(uso), len(r.content)))
chk("e quando riparte: la prossima mezzanotte italiana", c["giorno_riparte"].startswith("2030-03-14T00:00:00+01:00"), c["giorno_riparte"])
vera, pagamenti.vendita_aperta = pagamenti.vendita_aperta, lambda: True  # l'uso pieno di Plus: la prova prima che si venda e' in test_prova_stretta.py
p = entra("piero").get("/api/uso").json()
pagamenti.vendita_aperta = vera
chk("da Plus in su: poche ore e settimana", p["piano"] == "plus" and p["crediti"]["conta_ore"] and p["crediti"]["conta_settimana"] and "giorno_rimasti" not in p["crediti"], p["crediti"])
quando = lambda s: (s["batteria_piena_ts"], s["settimana_finisce_ts"], s["settimana_basta"])
chk("mai usato: nessuna ora e nessuna previsione", quando(p["crediti"]) == (0, 0, False), p["crediti"])
crediti.prenota_messaggio("piero")
s = crediti.stato("piero")
chk("appena usato: l'ora in cui torna a zero, e arriva a lunedi'", s["batteria_piena_ts"] - crediti._ora() == 6 * 3600 and quando(s)[1:] == (0, True) and s["previsione"], quando(s))
preferenze.aggiorna_interni("piero", lambda d: d["_crediti"].__setitem__("settimana_usati", s["regola"]["settimana"] * 0.8))
s = crediti.stato("piero")
chk("usato tanto: il giorno in cui finisce, prima di lunedi'", crediti._ora() < s["settimana_finisce_ts"] < crediti._lunedi_prossimo().timestamp() and not s["settimana_basta"], quando(s))
prima, crediti._piano = crediti._piano, lambda u: "plus_potenziato"
s = crediti.stato("piero")
crediti._piano = prima
chk("posto potenziato del Team: la sua regola, non quella di Plus", s["regola"] == crediti.CREDITI["plus_potenziato"] and s["batteria_rimasti"] <= s["regola"]["batteria"], s["regola"])
a = entra("capo").get("/api/uso").json()
chk("un amministratore non ha limiti", a["amministratore"] and a["crediti"]["senza_limiti"] and a["media"]["senza_limiti"], a)
chk("e vede quante risposte gratuite restano oggi a tutti", set(a["gratis"]) == {"percento", "restano", "riparte_ts"} and "gratis" not in p, a.get("gratis"))

# --- la pagina
script = lambda t: re.findall(r'<script src="/static/([\w-]+)\.js', t)
pagina, riquadro = gina.get("/chat").text, gina.get("/chat?finestra=1").text
piede = pagina[pagina.index('class="sidebar-piede"'):pagina.index('class="azioni-nascoste"')]
chk("in fondo al menu: il nome, il piano, l'orbita", 0 < piede.index('id="btn-utente"') < piede.index('id="piano-utente"') < piede.index('id="btn-uso"'))
chk("il suo script c'e' una volta, e non nei riquadri", script(pagina).count("uso") == 1 and "uso" not in script(riquadro))
chk("si carica prima di Impostazioni, che ne usa le frasi con l'ora e il giorno", script(pagina).index("uso") < script(pagina).index("impostazioni"))
chk("un riquadro avvisa la pagina quando Jack ha risposto", 'addEventListener("jack-risposta", () => window.parent.JackUso?.presto())' in (RADICE / "static/finestre.js").read_text(encoding="utf-8"))

# --- gli avvisi si traducono
import estrai_frasi
CARTELLA = RADICE / "static" / "lingue"
elenco = set(json.loads((CARTELLA / "_frasi.json").read_text(encoding="utf-8")))
frasi = {*crediti.FRASI_GRATIS.values(), *crediti.FRASI_FINITI.values()}
chk("gli avvisi del limite sono tra le frasi da tradurre", frasi <= elenco and frasi <= set(estrai_frasi.frasi()), frasi - elenco)
manca = {}
for f in sorted(CARTELLA.glob("*.js")):
    t = f.read_text(encoding="utf-8")
    d = json.JSONDecoder().raw_decode(t[t.index("{"):])[0]
    if male := [x[:40] for x in frasi if x not in d or d[x].count("{0}") != x.count("{}")]:
        manca[f.stem] = male
chk("e ci sono in tutte le lingue, col loro numero", not manca, manca)
# Ogni frase del riquadro, una per una: quelle con un'ora o un giorno restavano in italiano a meta' («alle 11:37»).
del_riquadro = {f for f in elenco if f in {estrai_frasi._pulita(x) for nome in ("uso", "limite")
                for _, s in estrai_frasi.stringhe_js((RADICE / f"static/{nome}.js").read_text(encoding="utf-8")) for x in estrai_frasi._pezzi(s)}}
chk("le frasi del riquadro sono tra quelle da tradurre", {"Il tuo uso", "Questa settimana", "Riparte lunedì", "Riparte a mezzanotte", "A questo ritmo finisce {}.", "Torna a zero alle {}",
    "Hai finito l'uso di oggi", "Rispondimi appena riparte", "Ti rispondo appena riparte"} <= del_riquadro and len(del_riquadro) >= 20, sorted(del_riquadro))
chk("quello che il server scrive e' proprio una di quelle frasi", crediti.avviso_riserve() == crediti.FRASI_GRATIS["riserve_e_basta"].format(40)
    and crediti._messaggio_finiti("giorno", 0) == crediti.FRASI_GRATIS["finiti_e_basta"] and "Plus" not in crediti.avviso_riserve() + crediti._messaggio_finiti("giorno", 0)
    and crediti._messaggio_finiti("ore", 1766516400) == crediti.FRASI_FINITI["ore"].format("20:00"))
chk("sempre in percentuale, mai quanti messaggi", not [x for x in frasi | del_riquadro if "messagg" in x.lower()], [x for x in frasi | del_riquadro if "messagg" in x.lower()])

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
