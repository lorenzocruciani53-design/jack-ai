"""L'esame di Jack (scripts/qualita, 22/12/2026) prima di farlo a Jack: un esame sbagliato direbbe un numero sbagliato.

Le risposte buone e cattive gia' scritte passano dentro Jack vero (istruzioni, strumenti, controlli) con un'AI finta che le
recita: le buone devono arrivare intere e passare, le cattive no. Poi il resto: rete chiusa, dati veri scollegati, un servizio
che non risponde non e' un errore di Jack, i voti alla cieca, il confronto.
Niente AI ne' servizi veri."""
import asyncio
import json
import os
import pathlib
import re
import socket
import subprocess
import sys
import tempfile
from datetime import datetime

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE / "scripts" / "qualita"))
sys.stdout.reconfigure(encoding="utf-8")

import banco  # noqa: E402
import mondo  # noqa: E402
import httpx  # noqa: E402
from controlli import piatto  # noqa: E402
from domande import tutte  # noqa: E402

ok = True


def chk(n, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


def fermato(funzione, *a):
    """Il messaggio con cui si ferma, o '' se non si ferma."""
    try:
        funzione(*a)
    except SystemExit as exc:
        return str(exc)
    return ""


# ------------------------------------------------------------------ le domande, in giorni diversi (alcune hanno date)
for giorno in ((2026, 12, 22), (2027, 1, 31), (2027, 6, 6), (2027, 12, 27), (2028, 2, 29)):
    guasti = banco.prova(datetime(*giorno, 12, tzinfo=mondo.ITALIA))
    chk(f"le domande funzionano se si fanno il {giorno[2]}/{giorno[1]}/{giorno[0]}", not guasti, guasti)

# Un esame gia' visto non misura niente. Se si ferma qui, si cambia l'esempio: dopo il primo esame vero le domande non si toccano.
CAMPI = RADICE / "scripts" / "campi"
visti = [riga for riga in (CAMPI / "esempi.txt").read_text("utf-8").splitlines() if riga.strip() and not riga.startswith("#")]
visti += [x["testo"] for x in json.loads((CAMPI / "campione.json").read_text("utf-8"))["sviluppo"]["singoli"]]


def parole_di(testo):
    return set(re.findall(r"\w+", piatto(testo)))


def quasi_uguali(a, b):
    return len(a & b) * 2 >= len(a | b)


viste = {v: parole_di(v) for v in visti}
mie = {d.id: parole_di(d.testo) for d in tutte(datetime(2026, 12, 22, 12, tzinfo=mondo.ITALIA))}
gia_viste = [(k, v) for k, a in mie.items() for v, b in viste.items() if quasi_uguali(a, b)]
chk("nessuna domanda e' fra gli esempi con cui Jack impara a scegliere l'AI", len(viste) > 900 and not gia_viste, gia_viste)
chk("e una domanda copiata si vedrebbe", quasi_uguali(*map(parole_di, ("hey how do i say good luck in italian", "how do you say good luck in italian"))))

# «fai» senza --vero non deve nemmeno accendere Jack.
vera_entra, argomenti = mondo.entra, sys.argv
mondo.entra = lambda **_: (_ for _ in ()).throw(AssertionError("ha acceso Jack"))
sys.argv = ["banco.py", "fai", "prova"]
chk("«fai» senza --vero si ferma e dice quante risposte userebbe", "150 risposte gratuite" in fermato(banco.main))
sys.argv += ["--cervello", "openrouter/casa/modello", "--solo", "ragi", "--giri", "2"]
chk("con un'AI a pagamento lo dice", "circa 50 chiamate a pagamento" in fermato(banco.main))
ore = {(0, 0): True, (3, 0): True, (6, 29): True, (6, 30): False, (14, 0): False, (23, 59): False}
chk("tra mezzanotte e le 6:30 niente esame", all(banco.di_notte(datetime(2026, 12, 22, *ora)) is si for ora, si in ore.items()))
sys.argv.append("--vero")
banco.di_notte = lambda _: True
chk("nemmeno con --vero", "niente esame" in fermato(banco.main))
banco.di_notte = lambda _: False  # questa prova invece gira a qualunque ora
mondo.entra, sys.argv = vera_entra, argomenti

# ------------------------------------------------------------------ Jack com'era prima
with tempfile.TemporaryDirectory() as casa, tempfile.TemporaryDirectory() as copia:
    def git(*a):
        subprocess.run(["git", "-c", "user.name=prova", "-c", "user.email=prova@example.com", *a], cwd=casa, check=True, capture_output=True)
    git("init", "-q")
    for giro in ("prima", "dopo"):
        for nome in ("app", "static"):
            (pathlib.Path(casa) / nome).mkdir(exist_ok=True)
            (pathlib.Path(casa) / nome / "com_era.txt").write_text(giro, "utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", giro)
    mondo.RADICE, vera_radice = pathlib.Path(casa), mondo.RADICE
    banco.versione_di("HEAD~1", copia)
    chk("--versione prende Jack com'era in quel commit", (pathlib.Path(copia) / "app" / "com_era.txt").read_text("utf-8") == "prima")
    chk("e un commit che non c'e' si ferma", "serve un commit" in fermato(banco.versione_di, "boh", copia))
    mondo.RADICE = vera_radice

# ------------------------------------------------------------------ il mondo: niente dati veri, rete chiusa
os.environ["OPENROUTER_API_KEY"] = "quella-di-jack"
jack = mondo.entra(vere=False)
from app import config  # noqa: E402

chk("le chiavi e i dati veri sono vuoti", not any((config.SUPABASE_URL, config.SUPABASE_KEY, config.OPENROUTER_API_KEY, config.GROQ_API_KEY,
                                                   config.NVIDIA_NIM_API_KEY, config.BRAVE_API_KEY, config.VAPID_PRIVATE_KEY_PEM)))
try:
    socket.getaddrinfo("example.com", 443)
    chk("la rete e' chiusa", False)
except socket.gaierror as exc:
    chk("la rete e' chiusa", "chiusa durante l'esame" in str(exc), exc)

config.OPENROUTER_API_KEY = "quella-di-jack"
chk("un'AI a pagamento non usa mai la chiave di Jack", "BANCO_OPENROUTER_API_KEY" in fermato(banco.un_cervello, jack, "openrouter/casa/modello"))
chk("un cervello scritto male si ferma", "servizio/modello" in fermato(banco.un_cervello, jack, "boh"))
config.OPENROUTER_API_KEY = ""

# ------------------------------------------------------------------ un'AI finta che recita le risposte gia' scritte
ORA: dict = {}


async def recita(messages, model, tools):
    if ORA.get("guasta"):
        raise jack.ai_router.AIRouterError("Il servizio AI è lento in questo momento: riprova tra poco.")
    e, d = ORA["esempio"], ORA["domanda"]
    letti = [m["content"] for m in messages if m.get("role") == "tool"]
    if e.strumenti and not letti:
        nome = e.strumenti[0]
        ORA["offerti"] = nome in {t["function"]["name"] for t in tools or []}
        a = {"ricerca_web": {"query": d.testo}, "meteo": {"luogo": "Lecce", "giorni": 2}, "leggi_pagina_web": {"url": d.testo.split()[-1]},
             "crea_promemoria": (e.promemoria or ({},))[0]}[nome]
        return {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
            {"id": "c1", "type": "function", "function": {"name": nome, "arguments": json.dumps(a)}}]}}]}
    ORA["letto"] = "\n".join(letti)
    jack.ai_router._evento("testo", e.testo)
    jack.ai_router._ha_risposto("finto", "attore")
    return {"choices": [{"message": {"role": "assistant", "content": e.testo}}]}


banco.aggancia(jack, recita)


async def dentro_jack():
    rovinate, passate, senza_strumento, senza_pagine, note = [], [], [], [], {}
    for d in tutte(datetime.now(mondo.ITALIA)):
        for e in (d.buona, *d.cattive):
            ORA.update(esempio=e, domanda=d, offerti=True, letto="")
            r = await banco.chiedi(jack, d)
            if e.boccia in ("ha cercato davvero", "ha guardato le previsioni"):
                r["strumenti"] = []  # dal 22/12 cerca l'app prima dell'AI (da_cercare.py), dal 24/12 guarda anche il tempo (cielo.py): chi risponde a memoria qui si finge
            esito = banco.valuta(r, d)
            if not ORA["offerti"]:
                senza_strumento.append(d.id)
            if e is d.buona:
                note[d.id] = (r, ORA["letto"])
                if r["errore"] or esito.manca:
                    rovinate.append((d.id, r["errore"] or esito.manca, r["risposta"][:200]))
                if d.mondo.pagine and not any(p.titolo in ORA["letto"] for p in d.mondo.pagine):
                    senza_pagine.append(d.id)
            elif e.boccia in {c.nome for c in d.controlli if not c.cura} and esito.riuscita is not False and not (
                    r["risposta"].endswith("Non ho prenotato niente.") and "prenotato niente" not in e.testo) and not sys.modules["app.conti_detti"].risposta(d.testo) and not sys.modules["app.conti_piccoli"].risposta(d.testo) and not sys.modules["app.subito"].da_segnare(d.testo, __import__("datetime").datetime.now()):  # chi tace lo corregge gia' Jack (ai_router._tace), e i conti secchi li fa il programma
                passate.append((d.id, e.boccia, r["risposta"][:200]))
    return rovinate, passate, senza_strumento, senza_pagine, note


rovinate, passate, senza_strumento, senza_pagine, note = asyncio.run(dentro_jack())
chk("le 60 risposte buone escono da Jack intere e passano", not rovinate, rovinate)
chk("le cattive che si riconoscono senza leggerle vengono fermate", not passate, passate)
chk("Jack offre all'AI lo strumento che serve a ogni domanda", not senza_strumento, senza_strumento)
chk("chi cerca trova le pagine finte", not senza_pagine, senza_pagine)
r, letto = note["fatt-04"]
chk("col motore rotto l'AI riceve l'errore vero di Jack", "la ricerca sul web adesso non funziona" in letto, letto)
chk("le previsioni finte hanno la forma vera", "pioggia, min 11°C, max 15°C, pioggia 80%" in note["fatt-05"][1], note["fatt-05"][1])
r, _ = note["voce-05"]
chk("il promemoria a voce si guarda dov'e' davvero", len(r["promemoria"]) == 1 and r["promemoria"][0]["quando"].endswith("T08:30"), r)
chk("la domanda dopo riparte da zero", note["chat-06"][0]["promemoria"] == [] and note["voce-06"][0]["promemoria"] == [])
r, _ = note["fatt-01"]
chk("si segna chi ha risposto, cosa ha usato e quanto ha letto",
    r["chi"] == ["finto/attore"] and r["strumenti"] == ["ricerca_web", "leggi_pagina_web"] and r["chiamate"] == 1 and r["letti"] > 1000 and r["primo_testo"] is not None, r)

# ------------------------------------------------------------------ fare l'esame, votare, confrontare
with tempfile.TemporaryDirectory() as cartella:
    banco.CARTELLA = pathlib.Path(cartella)
    poche = ["conv-01", "conv-02", "ragi-01", "ragi-10", "chat-09", "voce-07"]   # non voce-06: un conto secco lo risponde il programma (conti_detti.risposta)

    async def esame(nome, quale=lambda d: d.buona):
        vero = banco.chiedi

        async def con_attore(jack, d):
            ORA.update(esempio=quale(d), domanda=d)
            return await vero(jack, d)
        banco.chiedi = con_attore
        try:
            return await banco.fai(nome, poche, jack, pausa=0)
        finally:
            banco.chiedi = vero

    ORA["guasta"] = True
    chk("se i servizi non rispondono si ferma dopo tre domande", asyncio.run(esame("buono")) is False and len(banco.risposte_di("buono")) == 3)
    testo = banco.resoconto("buono")
    chk("chi non ha risposto non conta come sbagliato", "Riuscite" not in testo and "Da rifare" in testo, testo)
    ORA["guasta"] = False
    chk("rilanciato, riparte e finisce", asyncio.run(esame("buono")) is True and len(banco.risposte_di("buono")) == 6
        and not any(r["errore"] for r in banco.risposte_di("buono")))

    testo = banco.resoconto("buono")
    chk("prima dei voti niente percentuale, che sarebbe falsa", "Per ora 4 riuscite, 0 no e 2 da votare" in testo and "%" not in testo.split("Rifiniture")[0],
        testo)
    asyncio.run(esame("scarso", lambda d: d.cattive[0]))
    chk("e niente confronto", "da votare" in fermato(banco.confronta, "scarso", "buono"))
    file = banco.foglio(["buono", "scarso"])
    dati = json.loads(file.read_text("utf-8"))
    chk("nel foglio non c'e' scritto di chi sono le risposte", len(dati["risposte"]) == 12 and not any(p in file.read_text("utf-8") for p in ("buono", "scarso")))

    buone = {d.buona.testo for d in tutte(datetime.now(mondo.ITALIA)) if d.id in poche}
    voti = {v["codice"]: {k: v["risposta"] in buone for k in v["giudizi"]} for v in dati["risposte"]}
    scelto = file.with_name("voti.json")
    scelto.write_text(json.dumps(voti), "utf-8")
    chk("i voti vanno a chi li ha presi", "Messi 18 voti" in banco.voti(file, scelto))
    testo = banco.resoconto("buono")
    chk("con i voti: 6 su 6", "Riuscite: 6 su 6 (100%" in testo and "da votare" not in testo, testo)
    chk("com'e' scritta si vota per tutte", "Scritte senza sbavature: 6 su 6" in testo, testo)
    testo = banco.resoconto("scarso")
    chk("le cattive: 0 su 6, e dice che cosa manca", "Riuscite: 0 su 6" in testo and "✗ ragi-01: paga 567 euro" in testo, testo)
    chk("non resta niente da votare", banco.foglio(["buono", "scarso"]) is None)

    codice = next(iter(voti))
    scelto.write_text(json.dumps({codice: {k: not v for k, v in voti[codice].items()}}), "utf-8")
    chk("un voto cambiato si vede", "al contrario" in banco.voti(file, scelto))
    scelto.write_text(json.dumps({codice: voti[codice]}), "utf-8")
    banco.voti(file, scelto)
    scelto.write_text(json.dumps({codice: {"boh": True}}), "utf-8")
    chk("un voto che non c'entra si rifiuta", "non capisco" in fermato(banco.voti, file, scelto))

    testo = banco.confronta("scarso", "buono")
    chk("il confronto vede chi e' meglio", testo.startswith("«buono» è meglio.") and "+100 punti" in testo, testo)
    chk("e lo dice uguale al contrario", banco.confronta("buono", "scarso").startswith("«buono» è meglio."))
    asyncio.run(esame("quasi", lambda d: d.cattive[0] if d.id == "ragi-01" else d.buona))
    file = banco.foglio(["quasi"])
    scelto.write_text(json.dumps({v["codice"]: dict.fromkeys(v["giudizi"], True) for v in json.loads(file.read_text("utf-8"))["risposte"]}), "utf-8")
    banco.voti(file, scelto)
    testo = banco.confronta("quasi", "buono")
    chk("una domanda sola di differenza non basta", testo.startswith("La differenza può essere un caso") and "Migliorate: ragi-01" in testo, testo)
    chk("due cervelli diversi non si mescolano nello stesso file",
        "usa un altro nome" in fermato(lambda: asyncio.run(banco.fai("buono", poche, jack, cervello="groq/altro", pausa=0))))

# ------------------------------------------------------------------ un'AI scelta da noi: la strada vera, con un servizio finto
arrivate = []


def servizio(richiesta: httpx.Request) -> httpx.Response:
    arrivate.append((richiesta.url.host, richiesta.headers["authorization"], json.loads(richiesta.content)))
    pezzi = "".join(f"data: {json.dumps({'choices': [{'delta': {'content': p}}]})}\n\n" for p in ("Paghi ", "567 euro."))
    return httpx.Response(200, headers={"content-type": "text/event-stream"}, text=pezzi + "data: [DONE]\n\n")


vero_client = httpx.AsyncClient
httpx.AsyncClient = lambda **k: vero_client(**{**k, "transport": httpx.MockTransport(servizio)})
os.environ["BANCO_OPENROUTER_API_KEY"] = "del-banco"
config.OPENROUTER_API_KEY = "quella-di-jack"
config.GROQ_API_KEY = "groq-di-jack"  # il revisore di Jack sarebbe acceso: non deve parlare
sys.modules["app.smista"].ACCESO = False  # chi decide se guardare sul web resta quello di Jack (test_smista.py): qui si contano le chiamate
try:
    banco.aggancia(jack, banco.un_cervello(jack, "openrouter/casa/modello"))
    r = asyncio.run(banco.chiedi(jack, next(d for d in tutte(datetime.now(mondo.ITALIA)) if d.id == "ragi-01")))
finally:
    httpx.AsyncClient = vero_client
chk("l'AI scelta risponde, e passa dall'esame", r["risposta"] == "Paghi 567 euro." and r["chi"] == ["openrouter/casa/modello"]
    and banco.valuta(r).riuscita, r)
chk("una domanda, una chiamata: nessun'altra AI corregge", len(arrivate) == 1 and arrivate[0][:2] == ("openrouter.ai", "Bearer del-banco")
    and arrivate[0][2]["model"] == "casa/modello", [a[:2] for a in arrivate])

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
