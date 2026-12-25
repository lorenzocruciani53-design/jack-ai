"""Il PC collegato, lato server.
- «Scollega per sempre» toglie davvero la chiave a quel PC: ogni computer ha il suo codice (nei due formati), quello
  che aveva non vale piu' (nemmeno copiato su un altro computer, nemmeno dopo aver ricollegato quel PC) e il segno
  non sparisce piu' al primo tentativo.
- I Jack.exe di prima (un codice solo per tutto l'account, e non si aggiornano) continuano a collegarsi.
- «Sempre in questa chat» sopravvive al riavvio del server, ma non vale mai per i comandi pericolosi e i messaggi.
- Il server appena ripartito aspetta un attimo il PC che sta rientrando, invece di dirlo «spento».
- Un numero scritto male dalla pagina non e' un errore interno."""
import os, pathlib, sys, time
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="",
                  CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="",
                  VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", STRIPE_SECRET_KEY="", PIANI_ASSEGNATI="",
                  AMMINISTRATORI="")
import asyncio
import json
import re
import threading
import uuid

from app import collegamento_pc as cp, preferenze, users
cp.FINE_CODICI_VECCHI = 4_102_444_800   # il termine vero e' il 30/6/2027: da quel giorno la prova sarebbe caduta da sola

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


def interni(utente):
    return preferenze.interni(utente)


SCHEMA = re.search(r're\.fullmatch\(r"(jackpc[^"]+)", codice\)',
                   (RADICE / "desktop" / "jack_windows.py").read_text(encoding="utf-8"))[1]
U = "olga"
users.registra(U, "olga@esempio.it", "password-123", confermata=True)
A, B, C, D = (uuid.uuid4().hex for _ in range(4))

# ------------------------------------------------------------------ ogni PC ha il suo codice, nei due formati
suo = cp.nuovo_codice(U, pc_id=A)
ver(suo.count(".") == 3 and re.fullmatch(SCHEMA, suo), "codice del PC: stesso formato di prima, con il periodo", suo)
ver(cp.riconosci(suo, A) == (U, "suo"), "il codice del PC vale per quel PC", cp.riconosci(suo, A))
ver(cp.utente_da_codice(suo, B) is None, "…e non per un altro computer (una copia non serve a niente)")
ver(cp.utente_da_codice(suo) is None, "…e non senza dire per quale PC")
ver(not cp.da_rinnovare(suo, U, A) and cp.codice_da_mandare(U, A, suo) is None, "ha gia' il suo: niente da mandargli")
senza_periodo = cp.nuovo_codice(U, vecchio=True, pc_id=A)
ver(senza_periodo.count(".") == 2 and re.fullmatch(SCHEMA, senza_periodo) and cp.riconosci(senza_periodo, A) == (U, "suo"),
    "codice del PC nel formato dei Jack.exe di prima (senza periodo): vale, e Jack.exe lo accetta", senza_periodo)
ver(cp.utente_da_codice(senza_periodo, B) is None, "…e nemmeno questo vale per un altro computer")
di_tutti = cp.nuovo_codice(U)
di_tutti_vecchio = cp.nuovo_codice(U, vecchio=True)
ver(cp.utente_da_codice(di_tutti) == U and cp.utente_da_codice(di_tutti_vecchio) == U,
    "i codici di prima (uno per tutto l'account) si riconoscono ancora, nei due formati")
ver(cp.riconosci(suo[:-8] + "p9999999", A) == (None, "") and cp.riconosci("jackpc.x.y", A) == (None, "")
    and cp.riconosci("", A) == (None, "") and cp.riconosci(None, A) == (None, ""), "codici scritti male: rifiutati")

# ------------------------------------------------------------------ il PC si collega col suo codice, poi «per sempre»
voce = cp.accogli(U, A, "Windows 11", suo=True, versione="9")
ver(voce == {"nome": "PC1", "pausa": False, "tolto": False}, "PC accolto col suo codice", voce)
ver(interni(U)["_pc_code"][A].get("sua") is True and interni(U)["_pc_code"][A].get("versione") == "9",
    "si ricorda che ha il suo codice e la versione che dichiara")
ver([x for x in cp.elenco(U) if x["id"] == A][0].get("versione") == "9", "la versione del programma sta nell'elenco dei PC")
ver(cp.riconosci(di_tutti, A) == (None, ""), "ha il suo codice: quello uguale per tutti non gli vale piu'")
asyncio.run(cp.dimentica(U, A))
dati = interni(U)
ver(A not in (dati.get("_pc_code") or {}) and A in dati["_pc_tolti"] and dati["_pc_giri"][A] == 1,
    "scollegato per sempre: tolto dall'elenco, segnato, e il «giro» del suo codice sale", dati)
ver(cp.riconosci(suo, A) == (U, "revocato") and cp.utente_da_codice(suo, A) is None,
    "il codice che aveva non vale piu' (gli si dice solo di scollegarsi)", cp.riconosci(suo, A))
ver(cp.riconosci(senza_periodo, A) == (U, "revocato"), "nemmeno quello senza periodo")
ver(cp.utente_da_codice(suo, B) is None and cp.utente_da_codice(di_tutti, A) is None, "ne' copiato altrove, ne' con quello di tutti")
prima = json.dumps(interni(U), sort_keys=True)
for giro in (1, 2, 3):  # prima il segno spariva al primo tentativo: al secondo si rientrava
    tolto = cp.accogli(U, A, "Windows 11", revocato=True)
    ver(tolto["tolto"] and A not in (interni(U).get("_pc_code") or {}), f"tentativo {giro} col codice di prima: resta fuori")
ver(cp.accogli(U, A, "Windows 11")["tolto"], "anche senza sapere che codice ha usato: e' tra i tolti, resta fuori")
ver(json.dumps(interni(U), sort_keys=True) == prima, "…e i tentativi non scrivono niente nel database")

# Lo ricolleghi da quel PC (tocchi «Collega» li'): codice nuovo, quello di prima resta morto.
asyncio.run(cp.riammetti(U, A))
ver(A not in (interni(U).get("_pc_tolti") or {}), "«Collega» da quel PC: non e' piu' tra i tolti")
ver(cp.riconosci(suo, A) == (U, "revocato"), "il codice di prima non torna buono nemmeno adesso")
ver(cp.riconosci(di_tutti, A) == (None, "") and cp.riconosci(di_tutti_vecchio, A) == (None, ""),
    "e quello uguale per tutti non vale piu' per un PC che e' stato tolto")
nuovo = cp.nuovo_codice(U, pc_id=A)
ver(nuovo != suo and cp.riconosci(nuovo, A) == (U, "suo"), "il codice nuovo di quel PC e' un altro, e vale")
ver(cp.accogli(U, A, "Windows 11", suo=True) == {"nome": "PC1", "pausa": False, "tolto": False}, "col codice nuovo rientra")
ver(cp.accogli(U, A, "Windows 11", revocato=True)["tolto"] and A in interni(U)["_pc_code"],
    "chi si presenta col codice di prima resta fuori, e non butta fuori il PC vero")
asyncio.run(cp.dimentica(U, A))
ver(interni(U)["_pc_giri"][A] == 2 and cp.riconosci(nuovo, A) == (U, "revocato") and cp.riconosci(suo, A) == (None, ""),
    "scollegato un'altra volta: anche il secondo codice e' morto")
asyncio.run(cp.dimentica(U, uuid.uuid4().hex))
ver(len(interni(U)["_pc_giri"]) == 1 and len(interni(U)["_pc_tolti"]) == 1, "un PC che l'account non ha mai avuto: niente da ricordare")

# ------------------------------------------------------------------ i Jack.exe di prima: un codice per tutto l'account
ver(cp.riconosci(di_tutti, B) == (None, ""), "codice di tutti su un computer mai visto: non vale")
cp.ammetti_senza_pc(U)  # una pagina di prima ha chiesto il codice senza dire per quale PC
ver(cp.riconosci(di_tutti, B) == (U, "vecchio") and cp.riconosci(di_tutti_vecchio, B) == (U, "vecchio"),
    "appena chiesto senza dire il PC: un computer nuovo puo' usarlo")
ver(cp.accogli(U, B, "Windows 10")["nome"] == "PC1" and "_pc_libero" not in interni(U), "si collega, e il permesso vale per uno solo")
ver(cp.riconosci(di_tutti, C) == (None, ""), "un secondo computer mai visto con lo stesso codice: fuori")
ver(cp.riconosci(di_tutti, B) == (U, "vecchio") and cp.riconosci(di_tutti_vecchio, B) == (U, "vecchio"),
    "il PC gia' dell'account continua a collegarsi col codice di prima (i Jack.exe vecchi non lo cambiano)")
da_salvare = cp.codice_da_mandare(U, B, di_tutti_vecchio)
ver(da_salvare and da_salvare.count(".") == 3 and cp.riconosci(da_salvare, B) == (U, "suo") and cp.utente_da_codice(da_salvare, C) is None,
    "appena collegato gli si manda il codice tutto suo (chi sa salvarlo lo salva)", da_salvare)
ver(cp.codice_da_mandare(U, B, di_tutti) == da_salvare, "anche se quello che ha e' del periodo giusto ma non e' il suo")
ver(cp.accogli(U, B, "Windows 10", suo=True)["nome"] == "PC1" and cp.riconosci(di_tutti, B) == (None, ""),
    "dopo che si e' presentato col suo, quello di tutti per lui non vale piu'")
cp.ammetti_senza_pc(U)
preferenze.aggiorna_interni(U, lambda d: d.__setitem__("_pc_libero", int(time.time()) - cp.CODICE_SENZA_PC - 5))
ver(cp.riconosci(di_tutti, C) == (None, ""), "il permesso per un computer nuovo dura pochi minuti")
preferenze.aggiorna_interni(U, lambda d: d.__setitem__("_pc_libero", "scritto male"))
ver(cp.riconosci(di_tutti, C) == (None, ""), "…e se e' scritto male non vale")

# ------------------------------------------------------------------ la chiave scritta dall'app di Jack sul PC
chiave = cp.nuova_chiave(U, C)
ver(re.fullmatch(SCHEMA, chiave) and cp.riconosci(chiave, C) == (U, "suo") and cp.utente_da_codice(chiave, D) is None,
    "chiave dell'app sul PC: vale solo per quel computer", cp.riconosci(chiave, C))
ver(cp.accogli(U, C, "Windows 11", suo=True)["nome"] == "PC2", "…e con quella si collega")
asyncio.run(cp.dimentica(U, C))
ver(cp.riconosci(chiave, C) == (U, "revocato") and cp.utente_da_codice(chiave, C) is None and cp.utente_da_codice(chiave) is None,
    "scollegato per sempre: anche quella chiave e' tolta")
ver(all(set(x) >= {"h", "v", "quando"} for x in interni(U)["_pc_chiavi"]), "le altre voci delle chiavi restano com'erano")
libera = cp.nuova_chiave(U)  # come le crea l'app di Jack sul PC non ancora aggiornata: non legata a un PC
ver(cp.riconosci(libera, D) == (U, "vecchio") and cp.utente_da_codice(libera) == U,
    "chiave non legata a un PC, appena creata: l'app di prima collega ancora un computer nuovo", cp.riconosci(libera, D))
ver(cp.riconosci(libera, B) == (U, "vecchio"),
    "…e anche un PC che ha gia' il suo codice (password cambiata: lo ricolleghi dall'app di prima)", cp.riconosci(libera, B))
ver(cp.riconosci(libera, A) == (U, "revocato") and cp.utente_da_codice(libera, A) is None,
    "…ma mai un PC scollegato per sempre e non ancora ricollegato da li'", cp.riconosci(libera, A))


def invecchia(dati):
    dati["_pc_chiavi"] = [{**x, "quando": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - cp.CODICE_SENZA_PC - 60))}
                          if "pc" not in x else x for x in dati["_pc_chiavi"]]


preferenze.aggiorna_interni(U, invecchia)
ver(cp.riconosci(libera, D) == (None, "") and cp.utente_da_codice(libera) == U,
    "passati pochi minuti, quella chiave non collega piu' un computer mai visto")
ver(cp.riconosci(libera, B) == (None, ""), "…ne' un PC che ha gia' il suo codice", cp.riconosci(libera, B))
preferenze.aggiorna_interni(U, lambda d: d.__setitem__("_pc_chiavi", [{**x, "quando": "ieri"} if "pc" not in x else x for x in d["_pc_chiavi"]]))
ver(cp.riconosci(libera, D) == (None, ""), "…e una data scritta male non la fa valere")

# ------------------------------------------------------------------ tolto da un'app di Jack sul PC non ancora aggiornata
# Quella di prima segna solo «tolto»: non fa salire il giro e non segna le chiavi. Il PC deve restare fuori lo stesso.
E = uuid.uuid4().hex
codice_e = cp.nuovo_codice(U, pc_id=E)
chiave_e = cp.nuova_chiave(U, E)
ver(cp.accogli(U, E, "Windows 11", suo=True)["tolto"] is False and cp.riconosci(codice_e, E) == (U, "suo"), "un PC col suo codice")


def come_prima(dati):
    dati["_pc_code"].pop(E)
    dati["_pc_tolti"] = {**(dati.get("_pc_tolti") or {}), E: int(time.time())}


preferenze.aggiorna_interni(U, come_prima)
ver(cp.riconosci(codice_e, E) == (U, "revocato") and cp.riconosci(chiave_e, E) == (U, "revocato")
    and cp.utente_da_codice(codice_e, E) is None and cp.utente_da_codice(chiave_e, E) is None,
    "tolto dall'app di prima (stesso giro, chiave non segnata): il suo codice e la sua chiave non lo fanno rientrare",
    cp.riconosci(codice_e, E), cp.riconosci(chiave_e, E))
prima = json.dumps(interni(U), sort_keys=True)
ver(cp.accogli(U, E, "Windows 11", suo=True)["tolto"] and cp.accogli(U, E, "Windows 11")["tolto"]
    and json.dumps(interni(U), sort_keys=True) == prima, "…e chi lo accoglie lo lascia fuori, senza scrivere niente")
asyncio.run(cp.riammetti(U, E))
ver(cp.riconosci(codice_e, E) == (U, "suo") and cp.accogli(U, E, "Windows 11", suo=True)["tolto"] is False,
    "«Collega» da quel PC: rientra")

# ------------------------------------------------------------------ tanti PC tolti: l'elenco dei giri non cresce senza fine
tanti = [uuid.uuid4().hex for _ in range(cp.MAX_GIRI + 5)]
preferenze.aggiorna_interni(U, lambda d: d.__setitem__("_pc_giri", {**d["_pc_giri"], **{x: 1 for x in tanti}}))
cp.accogli(U, D, "Windows 11", suo=True)
asyncio.run(cp.dimentica(U, D))
giri = interni(U)["_pc_giri"]
ver(len(giri) == cp.MAX_GIRI and giri[D] == 1 and list(giri)[-1] == D, "al massimo 200 giri ricordati, l'ultimo tolto c'e'", len(giri))

# ------------------------------------------------------------------ «Sempre in questa chat» sopravvive al riavvio
S = "sara"
users.registra(S, "sara@esempio.it", "password-123", confermata=True)


async def consenso(chat, scelta):
    """Chiede il permesso; se Jack lo chiede davvero, risponde `scelta` come chi tocca il pulsante. -> (esito, chiesto)"""
    chiesto = []

    def avvisa(testo):
        cid = json.loads(testo)["id"]
        chiesto.append(cid)
        asyncio.get_running_loop().call_soon(cp.rispondi_consenso, S, cid, scelta)

    return await cp.chiedi_consenso(S, chat, avvisa, {"cosa": "prova"}), bool(chiesto)


async def salvati(chiave=None, attesa=3.0):
    """Quelli salvati nel database (aspetta un momento quello appena dato: si scrive in sottofondo)."""
    fine = time.monotonic() + attesa
    while True:
        chat = (preferenze.interni(S).get("_code_sempre") or {}).get("chat") or {}
        if chiave is None or chiave in chat or time.monotonic() > fine:
            return chat
        await asyncio.sleep(0.05)


def riavvio():
    cp._SEMPRE.clear()
    cp._SEMPRE_LETTI.clear()


async def prova_sempre():
    ver(await consenso("c1#file", "si") == (True, True) and not cp.sempre(S, "c1#file"), "un «si'» vale per quella volta")
    ver(await consenso("c1#file", "sempre") == (True, True) and cp.sempre(S, "c1#file"), "«Sempre in questa chat» per i file")
    chat = await salvati("c1#file")
    ver(0 < chat.get("c1#file", 0) - time.time() <= cp.DURATA_SEMPRE + 5, "…salvato con la scadenza (7 giorni)", chat)
    ver(await consenso("c1#file", "no") == (True, False), "da li' in poi non lo chiede piu'")
    riavvio()
    ver(await consenso("c1#file", "no") == (True, False), "dopo il riavvio del server vale ancora, senza richiederlo")
    ver(await consenso("c1#schermo", "no") == (False, True) and await consenso("c2#file", "no") == (False, True),
        "…ma solo per quel tipo di azione e per quella chat")
    # Comandi pericolosi e messaggi: «Sempre» non esiste (la pagina non lo offre; se arriva vale un si' solo).
    ver(await consenso("c1#pericoloso", "sempre") == (True, True) and not cp.sempre(S, "c1#pericoloso"),
        "comando pericoloso: «sempre» vale come un si' per quella volta")
    ver(await consenso("c1#pericoloso", "no") == (False, True), "…e la volta dopo lo richiede")
    ver(await consenso("c1#messaggio#a1b2c3", "sempre") == (True, True) and not cp.sempre(S, "c1#messaggio#a1b2c3"),
        "messaggio da mandare: mai «sempre»")
    ver(await consenso("c1#connettore:posta#9f9f9f", "sempre") == (True, True), "permesso «una volta» di un'app collegata")
    ver(await consenso("c1#connettore:posta", "sempre") == (True, True) and await consenso("c1", "sempre") == (True, True)
        and await consenso("c1#sistema", "sempre") == (True, True), "«Sempre» per un'app collegata, per la chat, per il sistema")
    await salvati("c1#sistema")
    chat = await salvati("c1")
    ver(set(chat) == {"c1#file", "c1#connettore:posta", "c1", "c1#sistema"},
        "nel database solo i «Sempre» veri: niente pericolosi, messaggi o permessi di una volta", sorted(chat))
    riavvio()
    ver(await consenso("c1#connettore:posta", "no") == (True, False) and await consenso("c1#pericoloso", "no") == (False, True),
        "dopo il riavvio: l'app collegata vale ancora, il comando pericoloso si richiede")
    # Scaduto: si richiede.
    preferenze.aggiorna_interni(S, lambda d: d.__setitem__("_code_sempre", {
        "v": d["_code_sempre"]["v"], "chat": {**d["_code_sempre"]["chat"], "c1#file": int(time.time()) - 10}}))
    riavvio()
    ver(await consenso("c1#file", "no") == (False, True) and await consenso("c1", "no") == (True, False),
        "dopo 7 giorni quel «Sempre» scade (gli altri no)")
    # Tanti: se ne tengono 40.
    for n in range(cp.MAX_SEMPRE + 3):
        cp._salva_sempre(S, f"chat{n}#file")
    chat = await salvati()
    ver(len(chat) == cp.MAX_SEMPRE and f"chat{cp.MAX_SEMPRE + 2}#file" in chat and "chat0#file" not in chat, "al massimo 40 salvati", len(chat))
    # «Esci da tutti i dispositivi» (o la password cambiata): finiscono tutti, anche quelli salvati.
    ver(cp.sempre(S, "c1"), "prima di uscire da tutti: vale")
    await cp.revoca_tutti(S)
    ver(not cp.sempre(S, "c1") and S not in cp._SEMPRE_LETTI, "«Esci da tutti»: quelli in memoria finiscono subito")
    ver(await consenso("c1", "no") == (False, True) and await consenso(f"chat{cp.MAX_SEMPRE}#file", "no") == (False, True),
        "…e quelli salvati non valgono piu'")
    ver(await consenso("c9", "sempre") == (True, True) and set(await salvati("c9")) == {"c9"}, "dopo, si riparte da capo", await salvati())
    FRA_POCO = int(time.time()) + 60  # un numero solo: due time.time() di fila su Linux non sono mai uguali
    ver(cp._sempre_vivi(None, "x") == {} and cp._sempre_vivi({"v": "x", "chat": []}, "x") == {}
        and cp._sempre_vivi({"v": "x", "chat": {"a": "domani", "b": FRA_POCO}}, "x") == {"b": FRA_POCO}
        and cp._sempre_vivi({"v": "y", "chat": {"b": time.time() + 9}}, "x") == {}, "dati salvati male: ignorati senza errori")
    # Database che non risponde mentre si rileggono: si chiede il permesso, come prima.
    riavvio()
    vero = preferenze.interni
    preferenze.interni = lambda u: (_ for _ in ()).throw(RuntimeError("database giu'"))
    try:
        esito = await consenso("c9", "si")
    finally:
        preferenze.interni = vero
    ver(esito == (True, True) and S not in cp._SEMPRE_LETTI, "database giu': Jack chiede il permesso (e riprova a leggerli dopo)", esito)
    ver(await consenso("c9", "no") == (True, False), "tornato il database: il «Sempre» salvato vale")


asyncio.run(prova_sempre())


# ------------------------------------------------------------------ server appena ripartito: il PC sta rientrando
class FiloFinto:
    """Il filo di un PC finto, che risponde subito a ogni richiesta."""

    def __init__(self):
        self.agente = None

    async def send_text(self, testo):
        dati = json.loads(testo)
        if dati.get("tipo") == "richiesta":
            asyncio.get_running_loop().call_soon(cp.ricevuto, self.agente, {"id": dati["id"], "esito": {"ok": True, "eco": dati["azione"]}})

    async def close(self, code=1000):
        pass


async def prova_riavvio():
    R = uuid.uuid4().hex
    cp.accogli(S, R, "Windows 11", suo=True)  # un PC dell'account, adesso non in linea
    t = time.monotonic()
    r = await cp.chiedi(S, R, "leggi", {})
    ver(r.get("spento") and time.monotonic() - t < 1.5, "server acceso da tempo: PC non in linea = «spento», subito", r)
    vero_ripartito, vera_attesa = cp._appena_ripartito, cp.ATTESA_RITORNO
    cp._appena_ripartito, cp.ATTESA_RITORNO = (lambda: True), 4
    try:
        async def rientra():
            await asyncio.sleep(0.8)
            filo = FiloFinto()
            filo.agente = cp.registra(S, R, "PC1", "Windows 11", filo)

        compito = asyncio.create_task(rientra())
        t = time.monotonic()
        r = await cp.chiedi(S, R, "leggi", {})
        await compito
        ver(r == {"ok": True, "eco": "leggi"} and 0.5 < time.monotonic() - t < 3.5,
            "server appena ripartito: aspetta il PC che sta rientrando e gli fa fare il lavoro", r)
        cp.togli(cp._AGENTI[S][R])
        cp._USCITI.clear()
        t = time.monotonic()
        r = await cp.chiedi(S, uuid.uuid4().hex, "leggi", {})
        ver(r.get("spento") and time.monotonic() - t < 1.5, "un PC che l'account non conosce non si aspetta", r)
        t = time.monotonic()
        r = await cp.chiedi(S, R, "info", {})
        ver(r.get("ok") is False and not r.get("spento") and time.monotonic() - t < 1.5, "i controlli veloci non aspettano", r)
        await cp.metti_pausa(S, R, True)
        t = time.monotonic()
        r = await cp.chiedi(S, R, "leggi", {})
        ver(r.get("pausa") and time.monotonic() - t < 1.5, "un PC scollegato per ora non si aspetta", r)
    finally:
        cp._appena_ripartito, cp.ATTESA_RITORNO = vero_ripartito, vera_attesa
    # La regola vera: solo su Jack online col database vero, e solo nel primo minuto e mezzo.
    ver(not cp._appena_ripartito(), "nelle prove (dati in memoria) non si aspetta mai")
    vero_p, vero_l, vero_a = cp.storage.is_persistente, cp.locale, cp._AVVIO
    cp.storage.is_persistente, cp.locale = (lambda: True), (lambda: False)
    try:
        cp._AVVIO = time.monotonic()
        si = cp._appena_ripartito()
        cp._AVVIO = time.monotonic() - cp.RITORNO_AVVIO - 5
        no = cp._appena_ripartito()
        cp._AVVIO = time.monotonic()
        cp.locale = lambda: True
        sul_pc = cp._appena_ripartito()
    finally:
        cp.storage.is_persistente, cp.locale, cp._AVVIO = vero_p, vero_l, vero_a
    ver(si and not no and not sul_pc, "appena ripartito: si' nel primo minuto e mezzo, no dopo, mai nell'app sul PC", (si, no, sul_pc))


asyncio.run(prova_riavvio())

# ------------------------------------------------------------------ dal vero: le rotte e un PC finto su /ws/pc
from fastapi.testclient import TestClient
from app import main, rotte_code

ver(rotte_code._intero("80", 55) == 80 and rotte_code._intero("abc", 55) == 55 and rotte_code._intero(None, 7) == 7
    and rotte_code._intero("1e999", 3) == 3 and rotte_code._intero("nan", 3) == 3 and rotte_code._intero([1], 4) == 4
    and rotte_code._intero(72.9, 1) == 72, "numeri dalla pagina: scritti male valgono quello di riserva")

G = "gianluca.neroni"
users.registra(G, "g@prova.it", "segreta123", confermata=True)
P1, P2, P3 = (uuid.uuid4().hex for _ in range(3))


def si_presenta(c, codice, pc, quanti=1):
    """Come Jack.exe: si collega con quel codice e ritorna i primi `quanti` messaggi del server."""
    with c.websocket_connect("/ws/pc") as ws:
        ws.send_text(json.dumps({"codice": codice, "pc_id": pc, "sistema": "Windows 11", "host": "prova", "versione": "9"}))
        return [json.loads(ws.receive_text()) for _ in range(quanti)]


with TestClient(main.app) as c:
    ver(c.post("/login", data={"username": G, "password": "segreta123"}).status_code == 200, "accesso")
    mio = c.post("/api/code/pc/codice", json={"pc_id": P1}).json()["codice"]
    ver(cp.riconosci(mio, P1) == (G, "suo") and cp.utente_da_codice(mio, P2) is None and "_pc_libero" not in interni(G),
        "la pagina dice per quale PC: il codice vale solo per lui")
    per_vecchi = c.post("/api/code/pc/codice", json={"pc_id": P1, "formato": "vecchio"}).json()["codice"]
    ver(per_vecchi.count(".") == 2 and re.fullmatch(SCHEMA, per_vecchi) and cp.riconosci(per_vecchi, P1) == (G, "suo"),
        "per i Jack.exe di prima: senza periodo, ma sempre solo di quel PC")
    with c.websocket_connect("/ws/pc") as ws:
        ws.send_text(json.dumps({"codice": mio, "pc_id": P1, "sistema": "Windows 11", "host": "prova", "versione": "9"}))
        ciao = json.loads(ws.receive_text())
        ver(ciao.get("ok") and ciao.get("nome") == "PC1", "il PC si collega col suo codice", ciao)
        voce = [x for x in c.get("/api/code/pc").json()["pc"] if x["id"] == P1]
        ver(voce and voce[0]["acceso"] and voce[0].get("versione") == "9", "nell'elenco, acceso, con la versione", voce)
        ver(si_presenta(c, mio, P2)[0].get("definitivo") is True, "una copia del codice su un altro computer: rifiutata")
        esito = {}
        filo = threading.Thread(target=lambda: esito.update(r=c.delete(f"/api/code/pc/{P1}")))
        filo.start()
        detto = json.loads(ws.receive_text())
        filo.join(15)
        ver(detto == {"tipo": "scollega"} and esito["r"].status_code == 200, "«Scollega per sempre» dal telefono: il PC lo sa subito", detto)
    ver(not [x for x in c.get("/api/code/pc").json()["pc"] if x["id"] == P1], "sparito dall'elenco")
    for giro in (1, 2):
        ricevuti = si_presenta(c, mio, P1, 2)
        ver(ricevuti[0].get("ok") and ricevuti[1] == {"tipo": "scollega"} and not c.get("/api/code/pc").json()["pc"],
            f"tentativo {giro} col codice che aveva: gli si dice di scollegarsi, e non rientra", ricevuti)
    ver(si_presenta(c, per_vecchi, P1, 2)[1] == {"tipo": "scollega"}, "lo stesso col codice senza periodo")
    ver(si_presenta(c, mio, P2)[0].get("definitivo") is True, "la copia altrove resta rifiutata")
    dopo = c.post("/api/code/pc/codice", json={"pc_id": P1}).json()["codice"]
    ver(dopo != mio and si_presenta(c, dopo, P1)[0].get("nome") == "PC1", "«Collega» da quel PC: codice nuovo, rientra")
    ver(si_presenta(c, mio, P1, 2)[1] == {"tipo": "scollega"} and [x["id"] for x in c.get("/api/code/pc").json()["pc"]] == [P1],
        "il codice di prima resta morto anche adesso, e il PC vero resta nell'elenco")

    # Una pagina di prima (non dice il PC): il codice di tutti, buono per un solo computer nuovo e per pochi minuti.
    di_tutti_g = c.post("/api/code/pc/codice").json()["codice"]
    ver(cp.utente_da_codice(di_tutti_g) == G and "_pc_libero" in interni(G), "senza dire il PC: il codice di tutto l'account")
    with c.websocket_connect("/ws/pc") as ws:
        ws.send_text(json.dumps({"codice": di_tutti_g, "pc_id": P2, "sistema": "Windows 10", "host": "vecchio"}))
        ciao, poi = json.loads(ws.receive_text()), json.loads(ws.receive_text())
        ver(ciao.get("ok") and ciao.get("nome") == "PC2", "un Jack.exe di prima si collega ancora", ciao)
        ver(poi.get("tipo") == "codice" and cp.riconosci(poi.get("codice"), P2) == (G, "suo"), "…e riceve il codice tutto suo", poi)
    ver(si_presenta(c, di_tutti_g, P3)[0].get("definitivo") is True, "un secondo computer nuovo con quel codice: rifiutato")
    ver(si_presenta(c, di_tutti_g, P2)[0].get("nome") == "PC2", "il Jack.exe di prima, che non cambia codice, continua a collegarsi")
    ver(si_presenta(c, poi["codice"], P2)[0].get("nome") == "PC2", "quello che l'ha salvato si collega col suo")
    ver(si_presenta(c, di_tutti_g, P2)[0].get("definitivo") is True, "…e da li' il codice di tutti per lui non vale piu'")
    ver(si_presenta(c, "jackpc.x.y", P2)[0].get("definitivo") is True and si_presenta(c, mio, "corto")[0].get("ok") is False,
        "codice o computer scritti male: rifiutati")

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
