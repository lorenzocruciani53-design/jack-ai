"""«Jack ha bisogno di te» sopra lo schermo (app/cornice_domanda.py, 24/12/2026: «quando prende il controllo del computer, se mi
chiede qualcosa non lo posso vedere»). La domanda va dal server al PC e la risposta torna; un si' vale solo per quello che si legge
tutto; le chat col PIN non dicono niente. Le finestre vere si provano sui PC finti (scripts/pc_finti/prova_domanda.py)."""
import os
import pathlib
import sys
import tempfile

_ENV = pathlib.Path(__file__).resolve().parents[1] / ".env"
if _ENV.exists():
    for _riga in _ENV.read_text(encoding="utf-8").splitlines():
        if "=" in _riga and not _riga.lstrip().startswith("#"):
            os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", SECRET_KEY="t", JACK_PERSONALE="",
                  JACK_PC_DATI=tempfile.mkdtemp(prefix="jack-domanda-"))
os.environ.pop("JACK_SENZA_CORNICE", None)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import asyncio  # noqa: E402
import json  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402

from app import (ai_router, attese, auth, collegamento_pc, config, connettori_strumenti, cornice, estranei, lingue, pc_guardia, pc_schermo,  # noqa: E402
                 preferenze, sono_io)
from app import cornice_domanda as cd, cornice_scheda as cs  # noqa: E402

assert not config.SUPABASE_URL, "le prove non devono mai toccare il database vero"
accensioni = []
cornice.accendi = lambda: accensioni.append(1)   # mai una cornice vera da qui
attese.push.manda = lambda *a, **k: 0
ok = True


def chk(nome, condizione, extra=""):
    global ok
    print("OK  " if condizione else "FAIL", nome, "" if condizione else extra)
    ok &= bool(condizione)


def scheda(dati, tipo="consenso", privata=False, lin="it"):
    return attese.per_schermo({"id": "abcd1234", "ferma": tipo == "consenso", "privata": privata, "tipo": tipo, "dati": dati}, lin)


def tasti(q):
    return [(p["v"], p["t"]) for p in q["pulsanti"]]


COMANDO = {"tipo": "comando", "pc": "Portatile", "comando": "dir", "cartella": "C:\\Lavoro", "perche": "Guardo cosa c'è."}
FIREFOX = {**COMANDO, "comando": "winget upgrade --id Mozilla.Firefox --silent", "perche": "C'è una versione nuova."}
SCELTA = {"titolo": "Che qualità vuoi?", "consigliata": "alto",
          "opzioni": [{"v": "basso", "t": "Veloce", "n": "Un minuto"}, {"v": "alto", "t": "Identica", "n": "Otto minuti"}]}

# ---------------------------------------------------------------- le parole: le stesse della scheda in chat
q = scheda(COMANDO)
chk("un comando: che cosa, dove e perche'", q["titolo"] == "Eseguo questo comando sul Portatile?" and q["testo"] == "dir" and q["mono"]
    and q["dove"] == "C:\\Lavoro" and q["perche"] == "Guardo cosa c'è." and not q["rischio"], q)
q = scheda(FIREFOX)
chk("in parole semplici, col comando vero sotto", q["titolo"] == "Aggiorno Firefox sul Portatile?" and q["testo"] == FIREFOX["comando"] and tasti(q)[0] == ("si", "Aggiorna"), q)
chk("coi pulsanti della chat", tasti(q) == [("si", "Aggiorna"), ("no", "No"), ("sempre", "Sempre in questa chat")], tasti(q))
q = scheda({**COMANDO, "rischio": "pericoloso"})
chk("pericoloso: rosso, l'avviso, e mai «Sempre»", tasti(q) == [("si", "Esegui"), ("no", "No")] and q["pulsanti"][0]["stile"] == "pericolo" and q["rischio"], q)
q = scheda({"tipo": "messaggio", "rischio": "messaggio", "a": "Verdolini", "pc": "Portatile", "app": "WhatsApp", "comando": "Arrivo tardi", "sempre_a": "Verdolini"})
chk("un messaggio: a chi, cosa, con che app", "Verdolini" in q["titolo"] and q["testo"] == "Arrivo tardi" and q["dove"] == "WhatsApp · Portatile"
    and tasti(q) == [("si", "Manda"), ("no", "No"), ("sempre", "Sempre a Verdolini")], q)
chk("senza un nome letto davvero: niente «Sempre»", [v for v, _ in tasti(scheda({"tipo": "messaggio", "comando": "x"}))] == ["si", "no"])
chk("una cosa che vale una volta sola: niente «Sempre»", [v for v, _ in tasti(scheda({**COMANDO, "una_volta": True}))] == ["si", "no"])
chk("nemmeno «Sempre a» qualcuno", [v for v, _ in tasti(scheda({"tipo": "messaggio", "a": "Verdolini", "sempre_a": "Verdolini", "comando": "x", "una_volta": True}))] == ["si", "no"])
q = scheda({"tipo": "elimina", "rischio": "pericoloso", "quante": 9, "cosa": "chat", "titoli": ["Torta", "Lisbona"], "altre": 7})
chk("eliminare: quante e quali", q["titolo"] == "Elimino 9 chat?" and q["testo"].splitlines() == ["Torta", "Lisbona", "… e altre 7"]
    and tasti(q)[0] == ("si", "Elimina"), q)
for tipo, dati in {"schermo": {}, "file": {"comando": "note.txt"}, "sistema": {"comando": "volume 30"}, "accendi": {}, "connettore": {"azione": "creare un foglio", "dove": "Drive"}}.items():
    q = scheda({"tipo": tipo, "pc": "Portatile", **dati})
    chk(f"«{tipo}»: si capisce e si risponde", q["titolo"].endswith("?") and "{}" not in q["titolo"] and [v for v, _ in tasti(q)] == ["si", "no", "sempre"], q)
chk("un file: anche su quale PC", scheda({"tipo": "file", "pc": "Portatile", "comando": "note.txt", "cartella": "C:\\Lavoro"})["dove"] == "Portatile · C:\\Lavoro")
q = scheda({"tipo": "estraneo", "azione": "scrivere nel Team", "comando": "testo: ciao", "avviso": "Non l'ho trovato nelle tue parole", "una_volta": True})
chk("una cosa letta in un testo di altri: lo dice, e vale una volta", q["titolo"] == "Scrivo questo nel Team?" and q["avviso"].startswith("Non l'ho trovato")
    and not q["rischio"] and [v for v, _ in tasti(q)] == ["si", "no"], q)
q = scheda(estranei.segnala({**COMANDO, "rischio": "pericoloso"}), lin="en")
chk("pericolosa e mai chiesta: si leggono tutti e due gli avvisi, nella lingua dell'app", q["avviso"].startswith("I didn't find this in your words")
    and "angerous" in q["rischio"], q)
q = scheda({"tipo": "messaggio", "a": "Verdolini", "perche": connettori_strumenti._ALTROVE.format("Verdolini <v@esempio.it>")}, lin="en")
chk("anche un avviso col nome dentro si traduce", q["perche"].startswith("Careful: the email is from Verdolini <v@esempio.it>"), q["perche"])
chk("quello che scrive Jack resta com'e'", scheda({**COMANDO, "perche": "Cambio {} nel testo"})["perche"] == "Cambio {} nel testo")
q = scheda(SCELTA, "scelta")
chk("una scelta: le opzioni con la spiegazione, e quella consigliata", [(p["v"], p["n"], p["stile"]) for p in q["pulsanti"]]
    == [("basso", "Un minuto", ""), ("alto", "Otto minuti", "consigliata")] and not q["ferma"], q)
for nome, q in {"chat col PIN": scheda({**COMANDO, "comando": "segreto"}, privata=True), "un permesso che qui non si conosce": scheda({"tipo": "novissimo", "comando": "segreto"})}.items():
    chk(f"{nome}: dice solo di aprire la chat", not q["pulsanti"] and "segreto" not in json.dumps(q) and "chat" in q["titolo"], q)
chk("il PIN del PC non si chiede li'", scheda({"pc": "x"}, "accesso-pc") is None)
vero = lingue.tr
lingue.tr = lambda lin, frase, *v: {"ja": "ジャックが必要"}.get(lin) or f"<{lin}>" + vero("it", frase, *v) + ("ạữ" if lin == "vi" else "")
chk("tradotta nella lingua dell'app", scheda(COMANDO, lin="de")["pulsanti"][0]["t"] == "<de>Esegui")
chk("una lingua che la cornice non sa disegnare: in inglese", scheda(COMANDO, lin="ja")["pulsanti"][0]["t"] == "<en>Esegui")
chk("il vietnamita invece si disegna", scheda(COMANDO, lin="vi")["pulsanti"][0]["t"] == "<vi>Eseguiạữ")
lingue.tr = vero

# ---------------------------------------------------------------- la carta: un si' solo a quello che si vede tutto
dis = cornice.Disegni(1920, 1080, 1.0)


def carta(dati, tipo="consenso", altezza=1000, quante=1, **k):
    return cd.Carta(dis, cd.pulita(scheda(dati, tipo, **k)), altezza, quante)


def valori(c):
    return [t[4]["v"] for t in c.tasti]


chk("il comando intero si puo' consentire", carta(COMANDO).intero and valori(carta(COMANDO)) == ["no", "si", "sempre"])
chk("anche lungo, finche' ci sta", carta({**COMANDO, "comando": "\n".join(["echo ciao"] * 20)}).intero)
for nome, dati, altezza in (("non ci sta tutto", {**COMANDO, "comando": "echo ciao\n" * 80 + "format"}, 1000),
                            ("schermo basso", {**COMANDO, "comando": "echo ciao\n" * 20 + "format"}, 420),
                            ("tagliato prima di arrivare", {**COMANDO, "comando": "x" * 4500}, 1000),
                            ("un nome lunghissimo", {"tipo": "messaggio", "a": "l" * 300, "comando": "ciao"}, 1000),
                            ("caratteri che girano la scrittura", {**COMANDO, "comando": "copia \u202egpj.exe"}, 1000),
                            ("caratteri invisibili", {**COMANDO, "comando": "del\u200b tutto"}, 1000),
                            ("scritto da destra", {"tipo": "messaggio", "a": "x", "comando": "\u0645\u0631\u062d\u0628\u0627"}, 1000)):
    c = carta(dati, altezza=altezza)
    chk(f"{nome}: resta solo il «No»", not c.intero and valori(c) == ["no"] and c.h <= altezza, (valori(c), c.h, altezza))
lunga = " ".join(["Serve per aprire il sito con la versione nuova."] * 6)
c = carta({**COMANDO, "perche": lunga})
chk("una spiegazione lunga si legge tutta", c.intero and " ".join(r for p in c.pezzi if p[0] == "scritta" and p[4] == "nota" for r in p[3]).endswith(lunga[-60:]), c.pezzi)
for nome, perche in (("che non ci sta", "parola " * 200), ("che qui non si sa disegnare", "\u0645\u0631\u062d\u0628\u0627")):
    chk(f"una spiegazione {nome}: resta solo il «No» (dentro ci puo' essere un avviso)", valori(carta({**COMANDO, "perche": perche})) == ["no"])
c = carta(estranei.segnala(COMANDO))
chk("«non l'hai chiesto tu» e' in evidenza, e si puo' decidere", c.intero and any(p[0] == "scritta" and p[5] == cd.AVVISO for p in c.pezzi) and sorted(valori(c)) == ["no", "si"], c.pezzi)
righe = carta({**COMANDO, "comando": "a" + " " * 3000 + "format C:"})
chk("niente nascosto dopo mille spazi", any("format C:" in r for p in righe.pezzi if p[0] == "scritta" for r in p[3]), righe.pezzi)
lunga = "parola" * 60
chk("una parola lunghissima non perde lettere", "".join(r for p in carta({**COMANDO, "comando": lunga}).pezzi if p[0] == "scritta" and p[4] == "mono" for r in p[3]) == lunga)
try:
    carta(COMANDO, altezza=120)
    chk("se non ci sta proprio, si resta in chat", False)
except ValueError:
    chk("se non ci sta proprio, si resta in chat", True)

c = carta(COMANDO)
x, y, w, h, _ = next(t for t in c.tasti if t[4]["v"] == "si")
xn, yn = next((t[0] + 3, t[1] + 3) for t in c.tasti if t[4]["v"] == "no")
chk("un clic nel primo mezzo secondo non conta", c.premuto(x + 5, y + 5, True, 0.2) is None and c.premuto(x + 5, y + 5, False, 0.3) is None and c.scelta is None)
chk("premuto qui e lasciato la': niente", c.premuto(x + 5, y + 5, True, 2) is None and c.premuto(xn, yn, False, 2.1) is None and c.scelta is None)
chk("premuto e lasciato sul pulsante: e' la risposta", c.premuto(x + 5, y + 5, True, 3) is None and c.premuto(x + 9, y + 9, False, 3.1) == "si")
chk("una sola", c.premuto(xn, yn, True, 3.2) is None and c.premuto(xn, yn, False, 3.3) is None and valori(c)[c.scelta] == "si")
chk("poi saluta e si richiude da sola", not c.finita(3.5) and not c.finita(3.1 + cd.SALUTO + 0.05) and c.finita(3.1 + cd.SALUTO + 0.5))
s = cs.Scheda(dis, 1000)
fatto = [[95.0, "Apro la pagina", 1, "esempio.it"], [99.0, "Clicco «Prenota»", 0, "esempio.it"]]
c = carta({**FIREFOX, "rischio": "pericoloso"})
chk("la scheda si allunga man mano", c.quanto(0) < 0.05 < 0.5 < c.quanto(0.25) and c.quanto(0.6) == 1)
for t in range(100):
    s.quadro(0.6 + t / 50, cs.racconta(fatto, 100, 9, cornice.dice, chiede=True), c)
chk("aperta: la scheda e' alta quanto la domanda, e la domanda ci sta tutta", s.h == c.h and max(y + h for _, y, _, h, _ in c.tasti) < c.h, (s.h, c.h))
chk("e nessun pulsante finisce sotto quello che ferma Jack", not any(s.sul_pulsante(x + dx, y + dy) for x, y, w, h, _ in c.tasti for dx in (0, w) for dy in (0, h)))

# ---------------------------------------------------------------- dal server al PC e ritorno
cd.WINDOWS, vera_accesa = True, cd.accesa
cd.accesa = lambda: True
U = "prova_domanda"


class PC:
    """Il programma sul PC: le richieste arrivano dal filo e le esegue il codice vero, ognuna nel suo thread."""

    def __init__(self, sistema="Windows 11", pc_id="p1", nome="Portatile"):
        self.arrivate, self.giro, self.gesti = [], asyncio.get_running_loop(), []
        preferenze.aggiorna_interni(U, lambda d: d.setdefault("_pc_code", {}).update({pc_id: {"nome": nome, "sistema": sistema}}))
        self.agente = collegamento_pc.registra(U, pc_id, nome, sistema, self)

    def gesto(self, a):
        """Scrivere: come sul PC vero quando davanti c'e' un terminale. Il gesto si ferma prima, e parte solo col si' dell'utente."""
        self.gesti.append(bool(a.get("comando_ok")))
        return {"ok": True, "testo": "Scritto."} if a.get("comando_ok") else pc_guardia.Permesso("Prompt dei comandi", riga=a["testo"]).per_il_server()

    async def send_text(self, testo):
        dati = json.loads(testo)
        self.arrivate.append(dati["azione"])

        def fai():
            esito = (pc_schermo.esegui if dati["azione"].startswith("schermo_chiede") else lambda _, a: self.gesto(a))(dati["azione"], dati["argomenti"])
            self.giro.call_soon_threadsafe(collegamento_pc.ricevuto, self.agente, {"id": dati["id"], "esito": esito})
        threading.Thread(target=fai, daemon=True).start()


async def fino(cosa, secondi=4.0):
    fine = time.time() + secondi
    while time.time() < fine:
        if cosa():
            return True
        await asyncio.sleep(0.03)
    return bool(cosa())


async def chiedi(dati, chat="c1", privata=False):
    return asyncio.create_task(collegamento_pc.chiedi_consenso(U, chat, lambda d: attese.apri(U, chat, "consenso", d, privata=privata), dati))


async def ponte():
    pc = PC()
    lavoro = await chiedi(COMANDO)
    chk("la domanda arriva sul PC", await fino(lambda: cd.leggi()) and cd.leggi()[0]["testo"] == "dir", pc.arrivate)
    cd.rispondi(cd.leggi()[0]["id"], "si")
    chk("toccato «Esegui» sullo schermo: Jack ha il permesso", await asyncio.wait_for(lavoro, 4) is True)
    chk("e la scheda in chat e' chiusa", not attese._APERTE and await fino(lambda: not cd.leggi() and not cd._DOMANDE))

    lavoro = await chiedi(COMANDO)
    await fino(lambda: cd.leggi())
    cd.rispondi(cd.leggi()[0]["id"], "inventato")
    await asyncio.sleep(0.4)
    chk("una risposta che non c'e' tra i pulsanti non vale", not lavoro.done() and len(cd.leggi()) == 1)
    collegamento_pc.rispondi_consenso(U, cd.leggi()[0]["id"], "no")
    chk("risposto dalla chat: dallo schermo se ne va", await asyncio.wait_for(lavoro, 4) is False and await fino(lambda: not cd.leggi()), pc.arrivate)
    chk("e il PC lo sa dal server", "schermo_chiede_via" in pc.arrivate, pc.arrivate)

    lavoro = await chiedi(COMANDO)
    await fino(lambda: cd.leggi())
    await asyncio.sleep(0.05)
    cornice._segna(cornice._FERMA)
    chk("«Ferma Jack» o Esc: e' un no", await asyncio.wait_for(lavoro, 4) is False)
    cornice._FERMA.unlink()

    scelte = []

    async def cambia(v):
        scelte.append(v)
    attese.chiedi(lambda d: attese.apri(U, "c1", "scelta", d), SCELTA, cambia)
    await fino(lambda: cd.leggi())
    cd.rispondi(cd.leggi()[0]["id"], "basso")
    chk("una scelta toccata sullo schermo cambia il lavoro", await fino(lambda: scelte == ["basso"]) and not attese._APERTE, scelte)

    lavoro = await chiedi({**COMANDO, "comando": "segreto"}, privata=True)
    await fino(lambda: cd.leggi())
    chk("chat col PIN: sul PC non arriva niente di quello che chiede", cd.leggi() and "segreto" not in json.dumps(cd.leggi()) and not cd.leggi()[0]["pulsanti"], cd.leggi())
    collegamento_pc.rispondi_consenso(U, next(iter(attese._APERTE)), "no")
    await asyncio.wait_for(lavoro, 4)
    await fino(lambda: not cd.leggi())

    # il permesso per un computer si da' solo da li': un altro collegato all'account non lo vede, e non risponde al posto tuo
    altro = PC(pc_id="p2", nome="Fisso")
    pc.arrivate.clear()
    lavoro = await chiedi(COMANDO)
    await fino(lambda: cd.leggi())
    await asyncio.sleep(0.2)
    chk("un comando per il Portatile non compare sul Fisso", pc.arrivate == ["schermo_chiede"] and not altro.arrivate, (pc.arrivate, altro.arrivate))
    cd.rispondi(cd.leggi()[0]["id"], "si")
    chk("e si risponde da li'", await asyncio.wait_for(lavoro, 4) is True)
    lavoro = await chiedi({"tipo": "file", "pc": "Jack online", "comando": "note.txt"})
    chk("quello che non riguarda un computer invece compare dove Jack sta lavorando", await fino(lambda: altro.arrivate == ["schermo_chiede"]), altro.arrivate)
    await fino(lambda: cd.leggi())
    await asyncio.sleep(0.2)   # i due PC finti hanno un thread per richiesta: su una macchina carica il «toglila» passava davanti al «mostrala»
    collegamento_pc.rispondi_consenso(U, next(iter(attese._APERTE)), "no")
    await lavoro
    await fino(lambda: not cd.leggi())
    collegamento_pc.togli(altro.agente)

    # la guardia sul PC si ferma davanti a un terminale: la domanda esce sullo schermo col comando intero, e il gesto si ripete una volta sola
    ai_router._EVENTI.set(lambda t, d="": attese.apri(U, "c1", t, d) if t == "consenso" else None)
    stato = {"username": U, "conv_id": "c1", "modo": "chiedi", "pc_adesso": {"pc": "Portatile", "cartella": ""}}
    lavoro = asyncio.create_task(ai_router._chiedi_schermo(stato, "p1", "schermo_scrivi", {"testo": "winget upgrade --all"}))
    chk("davanti a un terminale: sullo schermo si legge il comando", await fino(lambda: cd.leggi()) and cd.leggi()[0]["testo"] == "winget upgrade --all"
        and pc.gesti == [False], (pc.gesti, cd.leggi()))
    cd.rispondi(cd.leggi()[0]["id"], "si")
    chk("toccato «Esegui»: il gesto riparte, col permesso", (await asyncio.wait_for(lavoro, 4)).get("ok") and pc.gesti == [False, True], pc.gesti)
    await fino(lambda: not cd.leggi())

    # chi e' entrato con la sola password da un dispositivo mai visto non fa comparire niente sui PC, e non parte nessuna email: non li ha chiesti
    partite = []

    async def email_finta(*a):
        partite.append(a)
        return "", "mandata"
    sono_io._manda = email_finta
    sono_io.RICHIESTA.set((auth.create_session_token(U, "dispositivo-nuovo", nuovo=True), "browser"))
    pc.arrivate.clear()
    lavoro = await chiedi({"tipo": "connettore", "azione": "creare un foglio", "dove": "Drive", "comando": "Spese"})
    sono_io.RICHIESTA.set(("", ""))
    await asyncio.sleep(0.4)
    collegamento_pc.togli(pc.agente)
    pc = PC()
    await asyncio.sleep(0.4)
    chk("da un dispositivo da confermare: sul PC niente, nemmeno quando si ricollega, e nessuna email", not pc.arrivate and not partite and attese._APERTE, (pc.arrivate, partite))
    sono_io.rispondi(U, "dispositivo-nuovo", True)
    attese.di_nuovo(U)
    chk("dopo «Sì, sono io» compare", await fino(lambda: cd.leggi()), pc.arrivate)
    collegamento_pc.rispondi_consenso(U, next(iter(attese._APERTE)), "no")
    await lavoro
    await fino(lambda: not cd.leggi())

    # il filo cade e torna: la domanda si toglie (nessuno riceverebbe la risposta), poi ricompare
    lavoro = await chiedi(COMANDO)
    await fino(lambda: cd.leggi())
    collegamento_pc.togli(pc.agente)
    cd.via_tutte()
    chk("collegamento caduto: la domanda sparisce dallo schermo", await fino(lambda: not cd.leggi()) and not lavoro.done())
    await asyncio.sleep(0.3)
    pc = PC()
    chk("tornato: ricompare", await fino(lambda: cd.leggi()))
    cd.rispondi(cd.leggi()[0]["id"], "si")
    chk("e la risposta vale", await asyncio.wait_for(lavoro, 4) is True)
    await fino(lambda: not cd.leggi())

    cd.accesa = lambda: False
    lavoro = await chiedi(COMANDO)
    await asyncio.sleep(0.5)
    chk("Jack non sta usando lo schermo: si chiede solo in chat", not cd.leggi() and not accensioni and not lavoro.done())
    collegamento_pc.rispondi_consenso(U, next(iter(attese._APERTE)), "no")
    await lavoro
    cornice._AL_LAVORO["c1"] = time.time()
    lavoro = await chiedi(COMANDO)
    chk("la cornice se n'era andata mentre pensava: si riaccende", await fino(lambda: cd.leggi() and accensioni), accensioni)
    collegamento_pc.rispondi_consenso(U, next(iter(attese._APERTE)), "no")
    await lavoro
    await fino(lambda: not cd.leggi())
    cd.accesa = lambda: True
    collegamento_pc.togli(pc.agente)

    mac = PC("Darwin 25", "m1")
    lavoro = await chiedi(COMANDO)
    await asyncio.sleep(0.4)
    chk("su Mac e Linux la cornice non c'e': non gli si chiede", not mac.arrivate, mac.arrivate)
    collegamento_pc.rispondi_consenso(U, next(iter(attese._APERTE)), "no")
    await lavoro
    collegamento_pc.togli(mac.agente)


asyncio.run(ponte())
cd.accesa = vera_accesa
via = f"via-{time.time():.0f}"
cd.via(via)
chk("chiusa prima ancora di comparire: non compare", cd.chiede({**scheda(COMANDO), "id": via}) == "")
cornice._segna(cd._SOPRA)
chk("il mouse sulla domanda: il cursore resta tuo", cd.sotto_il_mouse())
print("TUTTO OK" if ok else "QUALCOSA NON VA", flush=True)
sys.exit(0 if ok else 1)
