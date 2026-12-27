"""«Il PC1 e' spento», e invece lo stavo usando (24/12/2026): un PC il cui codice non vale piu' non e' spento.
- Password cambiata, «Esci da tutti», codice scaduto: l'elenco dice «da ricollegare», e Jack dice che cosa fare. Niente «appena si accende
  ti mando un avviso»: non si collegherebbe. Quando rientra col codice nuovo il segno sparisce.
- Il filo caduto adesso, o il server appena ripartito: sta rientrando da solo. Jack lo aspetta, non risponde «e' spento».
- Spento davvero resta spento.
Niente rete, niente Jack vero. Uso: python tests/test_pc_da_ricollegare.py"""
import os
import pathlib
import sys
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", OPENROUTER_API_KEY="",
                  GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", BREVO_API_KEY="",
                  AMMINISTRATORI="olga@esempio.it")
import asyncio  # noqa: E402
import json  # noqa: E402
import types  # noqa: E402
import uuid  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402

from app import ai_router as ai, auth, collegamento_pc as cp, config, main, preferenze, ragionamento, storage, users  # noqa: E402

assert not config.SUPABASE_URL
ko = 0


def ver(cond, cosa, extra=""):
    global ko
    ko += not cond
    print("OK  " if cond else "FAIL", cosa, "" if cond else str(extra)[:600], flush=True)


class Filo:
    """Il filo verso un PC finto: risponde «fatto» a tutto."""
    chiuso = False

    async def send_text(self, testo):
        d = json.loads(testo)
        if d.get("tipo") == "richiesta":
            asyncio.get_running_loop().call_soon(lambda: cp.ricevuto(self.agente, {"id": d["id"], "esito": {"ok": True, "testo": "fatto"}}))

    async def close(self, *a, **k):
        self.chiuso = True


U = "olga"
users.registra(U, "olga@esempio.it", "UnaPasswordLunga5", confermata=True)
# Come col database vero: li' il codice di un PC dipende anche dalla password (collegamento_pc._base_firma).
cp.storage = types.SimpleNamespace(**{**vars(storage), "is_persistente": lambda: True})
cp._AVVIO -= 3600  # il server e' acceso da un'ora
CASA, UFFICIO = uuid.uuid4().hex, uuid.uuid4().hex


def entra(pc_id, codice=None):
    """Il PC si presenta: come in ws_pc (rotte_code.py)."""
    voce = cp.accogli(U, pc_id, "Windows 11", suo=True, versione="9")
    filo = Filo()
    filo.agente = cp.registra(U, pc_id, voce["nome"], "Windows 11", filo, versione="9")
    return filo


def cosi(pc_id):
    return next(x for x in cp.elenco(U) if x["id"] == pc_id)


def stato():
    pcs = ai._pc_dell_utente(U)
    return {"username": U, "pc_utente": pcs, "luogo_pc": {}}


def lontano(pc_id, secondi):
    """Come se il filo di quel PC fosse caduto da tanto."""
    cp._USCITI[(U, pc_id)] = time.time() - secondi


async def chiedi(pc_id):
    t = time.monotonic()
    r = await cp.chiedi(U, pc_id, "leggi", {})
    return r, time.monotonic() - t


# ------------------------------------------------------------------ spento davvero: come prima
filo, filo_ufficio = entra(CASA), entra(UFFICIO)
cp.rinomina(U, UFFICIO, "PC ufficio")
cp.togli(filo_ufficio.agente)
lontano(UFFICIO, 3600)
v = cosi(UFFICIO)
ver(not v["acceso"] and not v["da_ricollegare"] and not v["torna"], "spento da un'ora: spento, non «da ricollegare»", v)
r, _ = asyncio.run(chiedi(UFFICIO))
ver(r.get("spento") and "è spento" in r["errore"] and "ti mando un avviso" in r["errore"], "e Jack lo dice", r)
ver(cosi(CASA)["acceso"] and asyncio.run(chiedi(CASA))[0].get("ok"), "l'altro e' acceso e risponde")

# ------------------------------------------------------------------ password cambiata, dalla pagina
vecchio = cp.nuovo_codice(U, pc_id=CASA)
web = TestClient(main.app)
web.cookies.set(auth.COOKIE_NAME, auth.create_session_token(U))
r = web.post("/api/cambia-password", json={"attuale": "UnaPasswordLunga5", "nuova": "UnAltraPassword6"})
ver(r.status_code == 200, "password cambiata", (r.status_code, r.text))
ver(filo.chiuso and cp.riconosci(vecchio, CASA) == (None, ""), "il PC acceso si stacca e il suo codice non vale piu'")
for pc_id, chi in ((CASA, "il PC acceso"), (UFFICIO, "quello spento")):
    v = cosi(pc_id)
    ver(v["da_ricollegare"] and not (v["acceso"] or v["torna"] or v["pausa"]), f"{chi} e' da ricollegare, non «spento»", v)
r, secondi = asyncio.run(chiedi(CASA))
ver(r.get("da_ricollegare") and "va ricollegato" in r["errore"] and "«Avvia»" in r["errore"] and "spento" not in r["errore"]
    and "avviso" not in r["errore"] and secondi < 3, "a chi gli chiede una cosa Jack dice subito che cosa fare", (r, secondi))
ver("PC ufficio va ricollegato" in asyncio.run(cp.sveglia(U, UFFICIO))["errore"], "accenderlo da lontano non servirebbe, e lo si dice")
testo = ai._prompt_pc_utente(stato()["pc_utente"], "auto")
ver("da ricollegare" in testo and "tocca «Avvia»" in testo and "spento" not in testo and "devono essere accesi" not in testo, "Jack lo sa", testo[:900])
no = ai._pc_scelto(stato(), "PC ufficio")
ver(isinstance(no, str) and "va ricollegato" in no and ragionamento._RE_FALLITO.search(no), "e se ci prova conta come «non fatto»", no)
for strumento in (ai._accendi_pc, ai._accedi_pc):  # accenderlo e sbloccarlo da lontano, col nome e senza
    esiti = [asyncio.run(strumento(stato(), a)) for a in ({"pc": "PC1"}, {})]
    ver(all("va ricollegato" in e and ragionamento._RE_FALLITO.search(e) for e in esiti), f"{strumento.__name__}: va ricollegato", esiti)
r = web.get("/api/code/pc")
ver(r.status_code == 200 and all(x["da_ricollegare"] for x in r.json()["pc"]), "la pagina di Jack Code lo riceve", r.text)

# ------------------------------------------------------------------ rientra col codice nuovo
nuovo = cp.nuovo_codice(U, pc_id=CASA)
ver(cp.riconosci(nuovo, CASA) == (U, "suo"), "col codice nuovo e' di nuovo il suo")
filo = entra(CASA)
v = cosi(CASA)
ver(v["acceso"] and not v["da_ricollegare"] and not preferenze.interni(U)["_pc_code"][CASA].get("rifare"), "ricollegato: il segno sparisce", v)
ver(cosi(UFFICIO)["da_ricollegare"] and cosi(UFFICIO)["nome"] == "PC ufficio", "l'altro resta da ricollegare, col suo nome")

# ------------------------------------------------------------------ «Esci da tutti»
web.cookies.set(auth.COOKIE_NAME, auth.create_session_token(U))
r = web.post("/api/esci-ovunque", json={})
ver(r.status_code == 200 and cosi(CASA)["da_ricollegare"] and filo.chiuso, "«Esci da tutti»: da ricollegare", (r.status_code, r.text, cosi(CASA)))

# ------------------------------------------------------------------ un PC che bussa con un codice che non vale (password cambiata prima di oggi, codice scaduto)
filo = entra(CASA)
cp.togli(filo.agente)
lontano(CASA, 3600)
# L'ultima volta e' entrato prima di «Esci da tutti»: senza scriverlo, la prova passava solo se tutto capitava nello stesso secondo.
preferenze.aggiorna_interni(U, lambda d: d["_pc_code"][CASA].update(visto=int(d["_sessioni_chiuse_fino"]) - 60))
ver(not cosi(CASA)["da_ricollegare"], "(senza segno)")
prima = json.dumps(preferenze.interni("nessuno") or {})
for codice, pc_id in (("jackpc.b2xnYQ.zzz", uuid.uuid4().hex), ("jackpc.bmVzc3Vubw.zzz", CASA), ("jackpc.\x00.zz", CASA), ("", CASA), ("a.b.c", CASA), (vecchio, "")):
    cp.codice_rifiutato(codice, pc_id)
ver(not cosi(CASA)["da_ricollegare"] and json.dumps(preferenze.interni("nessuno") or {}) == prima, "codici inventati o di altri: non cambia niente")
with web.websocket_connect("/ws/pc") as ws:
    ws.send_text(json.dumps({"codice": vecchio, "pc_id": CASA, "sistema": "Windows 11", "versione": "9"}))
    r = json.loads(ws.receive_text())
    ver(r.get("definitivo") and cosi(CASA)["da_ricollegare"], "bussa col codice di prima: da ricollegare, e lo si segna prima di dirgli di no", (r, cosi(CASA)))
filo = entra(CASA)
cp.codice_rifiutato(vecchio, CASA)
ver(cosi(CASA)["acceso"] and not preferenze.interni(U)["_pc_code"][CASA].get("rifare"), "collegato: un codice vecchio che bussa non lo segna")

# ------------------------------------------------------------------ in pausa, e poi la password: prima va ricollegato
asyncio.run(cp.metti_pausa(U, CASA, True))
ver(cosi(CASA)["pausa"] and not cosi(CASA)["da_ricollegare"], "scollegato per ora: in pausa")
asyncio.run(cp.password_cambiata(U))
ver(cosi(CASA)["da_ricollegare"] and not cosi(CASA)["pausa"], "poi cambia la password: da ricollegare")
filo = entra(CASA)
asyncio.run(cp.metti_pausa(U, CASA, False))

# ------------------------------------------------------------------ sta rientrando da solo
cp.togli(filo.agente)
v = cosi(CASA)
ver(v["torna"] and not v["acceso"] and not v["da_ricollegare"], "filo appena caduto: sta rientrando", v)
s = stato()
ver(isinstance(ai._pc_scelto(s, "PC1"), dict) and isinstance(ai._pc_scelto(s, ""), dict), "Jack lo puo' gia' usare", s)
testo = ai._prompt_pc_utente(s["pc_utente"], "auto")
ver("si sta ricollegando" in testo and "Sui PC accesi hai il pieno controllo" in testo, "e sa che rientra", testo[:500])


async def torna_mentre_aspetta():
    asyncio.get_running_loop().call_later(0.8, lambda: entra(CASA))
    return await chiedi(CASA)


r, secondi = asyncio.run(torna_mentre_aspetta())
ver(r.get("ok") and 0.5 < secondi < 8, "la richiesta lo aspetta e parte appena torna", (r, secondi))
cp.togli(cp._AGENTI[U][CASA])
detto = asyncio.run(ai._accendi_pc({**stato(), "modo": "piano"}, {"pc": "PC1"}))
ver("gia' acceso" not in detto, "«accendi il PC» mentre rientra: non dice che e' gia' acceso", detto)
lontano(CASA, cp.RITORNO_VISTO + 1)
ver(not cosi(CASA)["torna"] and isinstance(ai._pc_scelto(stato(), "PC1"), str), "dopo un po' non e' rientrato: spento")

# Il server appena ripartito: l'elenco in memoria e' vuoto.
cp._USCITI.clear()
cp._AVVIO = time.monotonic()
preferenze.aggiorna_interni(U, lambda d: d["_pc_code"][UFFICIO].update(visto=int(time.time()) - 5 * 86400, rifare=False))
ver(cosi(CASA)["torna"] and not cosi(UFFICIO)["torna"], "server appena ripartito: rientra chi c'era in questi giorni, non un PC fermo da una settimana", cp.elenco(U))
cp._AVVIO -= cp.RITORNO_AVVIO + 1
ver(not cosi(CASA)["torna"], "un minuto e mezzo dopo: spento")

print("\nTUTTO OK" if not ko else f"\n{ko} DA SISTEMARE")
sys.exit(1 if ko else 0)
