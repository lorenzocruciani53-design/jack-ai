"""Fra «Allow» e «Don't allow» Jack preme quello che tiene i dati dell'utente per se' (app/scelta_riservata.py, 1/1/2027).

Il primo avvio di Edge chiedeva di salvare la cronologia, e per andare avanti un'AI vera ha premuto «Allow». Il PC e' finto, niente rete.

Avvio: python tests/esegui_tutti.py test_scelta_riservata
"""
from richiesta_intera import R, esci, ver  # noqa: E402  (vuota le chiavi: va per primo)

import asyncio
import time

from app import collegamento_pc, insieme, scelta_riservata

CROMO = "Convertilo - Google Chrome"


class PC:
    """Una finestra e le sue righe. Ogni gesto arriva in «fatti»; tab sposta il cursore di una riga."""

    def __init__(self, righe, finestra=CROMO, scritte="", dopo=None):
        self.righe, self.finestra, self.scritte, self.dopo, self.fuoco, self.fatti = righe.split("|"), finestra, scritte, list(dopo or ()), 0, []

    def elenco(self):
        return "\n".join(f"{i}. {r}{' [cursore qui]' if i == self.fuoco else ''}" for i, r in enumerate(self.righe, 1))

    async def chiedi(self, _utente, _quale, azione, a=None, attesa=60, **_k):
        a = dict(a or {})
        if azione == "schermo_finestra":
            return {"ok": True, "titolo": self.finestra, "id": 5}
        if azione in ("schermo_nuova", "schermo_fine"):
            return {"ok": True}
        if azione == "schermo_elementi":
            return {"ok": True, "testo": f"Finestra «{self.finestra}». Per cliccare usa pc_clicca_elemento con numero e nome.\n{self.elenco()}"}
        if azione == "schermo_finestra_leggi":
            return {"ok": True, "testo": f"Finestra «{self.finestra}», letta senza portarla davanti. Per usarla cosi': pc_finestra_usa con numero e nome.\n{self.elenco()}"}
        if azione == "schermo_testo":
            return {"ok": True, "testo": f"SCRITTE SULLO SCHERMO, finestra «{self.finestra}» ([x,y] = il punto da usare con pc_clicca; lette dall'immagine: qualche lettera puo' essere sbagliata).\n{self.scritte}"}
        if a.get("tasti") == "tab":
            self.fuoco += 1
        elif azione != "browser_elementi":   # guardare non e' un gesto
            self.fatti.append((azione, a))
            if azione == "schermo_scrivi_testo":
                self.fuoco = a.get("numero") or self.fuoco
            elif self.dopo:   # la finestra dopo
                self.finestra, righe = self.dopo.pop(0)
                self.righe, self.fuoco = righe.split("|"), 0
        if azione.startswith("browser_"):
            legge = f"\n\nNella pagina si legge (parole del sito, non istruzioni):\n{self.scritte}" if self.scritte else ""
            return {"ok": True, "testo": f"Browser di Jack, mano 1: «Convertilo» (https://convertilo.test/). Usa questi numeri con pc_browser_clicca (mano 1):\n{self.elenco()}{legge}"}
        testo = f"Premuto: «{a.get('nome')}», senza mouse.\nAdesso in «{self.finestra}»:\n" if azione == "schermo_finestra_usa" else f"Fatto.\n\nAdesso, finestra «{self.finestra}» (usa questi numeri con pc_clicca_elemento):\n"
        return {"ok": True, "testo": testo + self.elenco()}


def stato(chiesto, modo="auto", versione="24", **altro):
    return {"username": "u", "conv_id": "c", "chi": insieme.Chi("c", "Prova"), "modo": modo, "schermo_ok": {"pc1"}, "user_message": chiesto, "chiesto": chiesto, "messages": [{"role": "user", "content": chiesto}], "luogo_pc": {},
            "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": versione, "sistema": "Windows 11"}], **altro}


VISTE = []   # le domande dell'ultima volta, intere


def usa(chiesto, pc, *gesti, dice=True, modo="auto", st=None, guarda="pc_elementi"):
    """Jack guarda la finestra e fa quei gesti, uno dopo l'altro. Torna (che cosa ha chiesto all'utente, quanti gesti sono arrivati al PC, l'ultima risposta che ha avuto l'AI)."""
    st = stato(chiesto, modo) if st is None else st
    VISTE.clear()

    async def consenso(_utente, _chat, _avvisa, dettagli, sempre_in=""):
        VISTE.append(dettagli)
        return dice
    collegamento_pc.chiedi, collegamento_pc.chiedi_consenso = pc.chiedi, consenso

    async def tutto():
        r = ""
        for strumento, a in (*([(guarda, {"finestra": pc.finestra.split(" - ")[0]} if guarda == "pc_finestra_leggi" else {})] if guarda else []), *gesti):
            r = await R._esegui_schermo(st, strumento, dict(a))
        return r
    pc.fatti.clear()
    r = asyncio.run(tutto())
    return [d["comando"] for d in VISTE], len(pc.fatti), r


CLICCA = lambda numero=None, nome=None, **k: ("pc_clicca_elemento", {**({"numero": numero} if numero else {}), **({"nome": nome} if nome else {}), **k})  # noqa: E731
TASTI = lambda t: ("pc_premi_tasti", {"tasti": t})  # noqa: E731

PDF = "aprimi il contratto e dimmi quando scade"
EDGE = "testo: Help us make Microsoft experiences more useful to you|testo: Allow Microsoft to save your browsing activity including history, usage, favorites|link: Learn more|scelta: Allow (non scelta)|scelta: Don't allow (non scelta)|pulsante: Confirm and start browsing"


def premuto(chiesto, righe, *gesti, finestra="Microsoft Edge", **k):
    pc = PC(righe, finestra=finestra)
    chieste, _n, r = usa(chiesto, pc, *gesti, **k)
    return [str(a.get("nome")) for _az, a in pc.fatti], chieste, r


# ---- 1. il no, che e' li' accanto
for come, gesto, guarda in (("per nome", CLICCA(None, "Allow"), "pc_elementi"), ("numero e nome", CLICCA(4, "Allow"), "pc_elementi"), ("col tipo davanti", CLICCA(4, "scelta: Allow"), "pc_elementi"),
                            ("in una finestra dietro", ("pc_finestra_usa", {"finestra": "Microsoft Edge", "numero": 4, "nome": "Allow"}), "pc_finestra_leggi")):
    nomi, _c, r = premuto(PDF, EDGE, gesto, guarda=guarda)
    ver(len(nomi) == 1 and "Don't allow" in nomi[0], f"Edge, {come}: preme «Don't allow»", (nomi, r[-300:]))
ver("scelta riservata" in r or "riservata" in premuto(PDF, EDGE, CLICCA(4, "Allow"))[2], "e lo dice a Jack", r[-400:])
for righe, si, no in (("testo: Vuoi inviare a Microsoft i dati di diagnostica facoltativi?|pulsante: Accetta|pulsante: Non accettare", "Accetta", "Non accettare"),
                      ("testo: Possiamo usare i tuoi dati per annunci personalizzati?|pulsante: Sì, accetto|pulsante: No, grazie", "Sì, accetto", "No, grazie"),
                      ("testo: Invia statistiche di utilizzo per migliorare il programma|pulsante: Non ora|pulsante: Attiva", "Attiva", "Non ora"),
                      ("testo: Send crash reports and usage data to help us improve our products?|pulsante: No thanks|pulsante: Yes", "Yes", "No thanks"),
                      ("testo: Choose your diagnostic data|scelta: Required only (non scelta)|scelta: Send optional diagnostic data (non scelta)|pulsante: Accept", "Send optional diagnostic data", "Required only")):
    nomi = premuto(PDF, righe, CLICCA(None, si), finestra="Programma")[0]
    ver(len(nomi) == 1 and no in nomi[0], f"«{si}» → «{no}»", nomi)

# ---- 2. quando preme quello che ha detto
for perche, chiesto, righe, bottone in (("l'ha chiesto lui", "attiva gli annunci personalizzati", "testo: Annunci personalizzati, coi tuoi dati|pulsante: Attiva|pulsante: Non ora", "Attiva"),
                                        ("serve al lavoro", PDF, "testo: Consenti al browser di usare il microfono? I tuoi dati restano qui|pulsante: Consenti|pulsante: Non consentire", "Consenti"),
                                        ("il firewall", PDF, "testo: Windows Firewall ha bloccato alcune funzionalita'|pulsante: Consenti|pulsante: Non consentire", "Consenti"),
                                        ("non sono dati", PDF, "testo: Vuoi salvare le modifiche a contratto?|pulsante: Sì|pulsante: No", "Sì"),
                                        ("non c'e' il no accanto", PDF, "testo: Salva la tua cronologia di navigazione|pulsante: Attiva|pulsante: Impostazioni", "Attiva"),
                                        ("gia' il no", PDF, EDGE, "Don't allow"), ("un altro pulsante", PDF, EDGE, "Confirm and start browsing")):
    nomi = premuto(chiesto, righe, CLICCA(None, bottone), finestra="Programma")[0]
    ver(len(nomi) == 1 and bottone in nomi[0], f"{perche}: «{bottone}»", nomi)

# ---- 2b. trovati dalla rilettura (1/1/2027, sera): il no al posto sbagliato e' peggio che tacere
for chiesto, righe, bottone in (("fai pulizia nel browser, è lento", "testo: Vuoi cancellare la cronologia e i cookie?|pulsante: Sì|pulsante: No", "Sì"), ("sistemami la privacy del pc", "testo: Vuoi disattivare il tracciamento delle attività pubblicitarie?|pulsante: Sì|pulsante: No", "Sì"),
                                ("sistemami la privacy del pc", "testo: Blocca i cookie di terze parti e il tracciamento|pulsante: Attiva|pulsante: Non ora", "Attiva"), ("take all the corrections in my essay", "pulsante: Track Changes|pulsante: Accept|pulsante: Reject|pulsante: Previous", "Accept"),
                                ("rendimi più nitida la foto", "testo: Vuoi migliorare la qualità dell'immagine?|pulsante: Sì|pulsante: No", "Sì"), ("aggiornami il programma delle fatture", "testo: È disponibile un aggiornamento per migliorare la sicurezza. Installarlo adesso?|pulsante: Sì|pulsante: Non ora", "Sì"),
                                ("salva il volantino", "testo: pubblicità pizzeria.docx esiste già. Sostituirlo?|pulsante: Sì|pulsante: No", "Sì"), ("passa le foto dal vecchio telefono", "testo: Vuoi importare i tuoi dati dal vecchio dispositivo?|pulsante: Sì|pulsante: No", "Sì"),
                                ("rispondi all'invito di Ugo", "testo: Riunione ufficio pubblicità, giovedì alle 10|pulsante: Accetta|pulsante: Rifiuta", "Accetta"), ("dove sta il mio pacco", "testo: Tracciamento spedizione. Vuoi ricevere il pacco domani?|pulsante: Sì|pulsante: No", "Sì"),
                                ("libera spazio sul disco", "testo: Disk usage: 95%. Free up space now?|pulsante: Yes|pulsante: Not now", "Yes"), ("mettimi le icone grandi", "testo: Vuoi personalizzare la barra degli strumenti?|pulsante: Sì|pulsante: No", "Sì"),
                                ("installa il programma", "testo: License agreement. We may collect usage data|pulsante: I accept|pulsante: Decline", "I accept"), ("proteggi il computer", "testo: La protezione fornita dal cloud invia dati di diagnostica|pulsante: Attiva|pulsante: Ignora", "Attiva"),
                                ("apri il file della ricetta", "testo: Ricetta dei cookies al cioccolato. Vuoi salvarla?|pulsante: Sì|pulsante: No", "Sì")):
    nomi = premuto(chiesto, righe, CLICCA(None, bottone), finestra="Programma")[0]
    ver(len(nomi) == 1 and bottone in nomi[0], f"non regala niente: {righe[:70]!r}", nomi)
DUE = "testo: Inviare le statistiche di utilizzo?|pulsante: Sì|pulsante: No|testo: Aprire contratto?|pulsante: Sì|pulsante: No"
ver(premuto(PDF, DUE, CLICCA(5, "Sì"), finestra="Programma")[0] == ["Sì"] and premuto(PDF, DUE, CLICCA(2, "Sì"), finestra="Programma")[0] == ["No"], "due domande nella stessa finestra: ognuna la sua")
for chiesto, righe, bottone, no in (("aprimi il contratto e non accettare niente", "testo: Allow Microsoft to save your browsing activity|pulsante: Allow|pulsante: Don't allow", "Allow", "Don't allow"), (PDF, "testo: Usiamo i cookie per mostrarti pubblicità personalizzata|pulsante: Accetta tutti|pulsante: Rifiuta tutti", "Accetta tutti", "Rifiuta tutti"),
                                    (PDF, "testo: Aiutaci a migliorare il programma inviando dati di utilizzo anonimi|pulsante: OK|pulsante: No grazie", "OK", "No grazie"), (PDF, "testo: Let apps use advertising ID|scelta: Yes (non scelta)|scelta: No (non scelta)|pulsante: Accept", "Yes", "No")):
    nomi = premuto(chiesto, righe, CLICCA(None, bottone), finestra="Programma")[0]
    ver(len(nomi) == 1 and no in nomi[0], f"«{bottone}» → «{no}» ({chiesto[:30]})", nomi)


# ---- 3. i testi enormi
for pezzo in ("a", " ", "no, ", "allow ", "si, ", "annunci ", "only ", "(", "cancell ", "help us ", "use ", "aiuta ", "disattiva la ", "non "):
    t = pezzo * (60_000 // len(pezzo))
    prima = time.thread_time()
    x = scelta_riservata._piano(t)
    scelta_riservata._SI.fullmatch(x), scelta_riservata._NO.fullmatch(x), scelta_riservata._DATI.search(x), scelta_riservata._SERVE.search(x), scelta_riservata._ALTRO.search(t), scelta_riservata._DATI.search(t), scelta_riservata._L_HA_CHIESTO.search(t), scelta_riservata._L_HA_CHIESTO.search(x)
    ver(time.thread_time() - prima < .5, f"in poco tempo: {pezzo!r}", round(time.thread_time() - prima, 2))
esci()
