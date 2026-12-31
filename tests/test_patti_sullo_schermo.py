"""Sullo schermo del PC, come nel browser di Jack: «Accetto i termini», «Attiva la prova gratuita», «Crea account», «Candidati ora» e «Firma» prima si chiedono (app/patti_sul_pc.py, 31/12/2026).

Una domanda sola per richiesta, un «no» che vale fino alla fine, e nessuna domanda se l'ha ordinato l'utente. E soprattutto: una richiesta normale non riceve domande in piu', perche' in un programma «Rinnova abbonamento»
e' del cliente, «Candidati» e' un elenco e «Accetta tutte le modifiche» e' di Word. Il PC e' finto, niente rete.

Avvio: python tests/esegui_tutti.py test_patti_sullo_schermo
"""
from richiesta_intera import R, esci, ver  # noqa: E402  (vuota le chiavi: va per primo)

import asyncio
import re

from app import collegamento_pc, domande, insieme, voci_che_mostrano as V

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
PUNTO = ("pc_clicca", {"x": 402, "y": 301})
PDF = "convertimi preventivo.pdf in word"
SCRITTE = "- [120,300] Rifiuto\n- [400,300] @\n- [400,360] Avanti\n- [300,90] Converti i PDF in Word"


def modi(bottone, tipo="pulsante"):
    """Lo stesso pulsante premuto in tutti i modi che ha Jack fuori dal suo browser: (come, il PC, i gesti, con che cosa guarda prima)."""
    righe = f"link: Prezzi|{tipo}: {bottone}|pulsante: Carica il file"
    corto = " ".join(bottone.split()[:1])
    return (("per nome e numero", PC(righe), [CLICCA(2, bottone)], "pc_elementi"), ("col tipo davanti", PC(righe), [CLICCA(2, f"{tipo}: {bottone}")], "pc_elementi"), ("col solo numero", PC(righe), [CLICCA(2)], "pc_elementi"),
            ("col numero, e il nome scritto a meta'", PC(righe), [CLICCA(2, corto)], "pc_elementi"), ("col solo nome", PC(righe), [CLICCA(None, bottone)], "pc_elementi"),
            ("in una finestra dietro", PC(righe), [("pc_finestra_usa", {"finestra": "Convertilo", "numero": 2, "nome": bottone})], "pc_finestra_leggi"),
            ("un punto, con le scritte lette", PC(righe, scritte=SCRITTE.replace("@", bottone)), [PUNTO], "pc_leggi_schermo"), ("un punto, con la foto guardata", PC(righe, scritte=SCRITTE.replace("@", f"pulsante «{bottone}»")), [PUNTO], "pc_leggi_schermo"),
            ("tab e Invio", PC(righe), [TASTI("tab"), TASTI("tab"), TASTI("invio")], "pc_elementi"), ("tab e spazio", PC(righe), [TASTI("tab"), TASTI("tab"), TASTI("spazio")], "pc_elementi"))


# ------------------------------------------------------------------ 1. in ogni modo: una domanda col nome vero, e con un «no» non si preme
for bottone in ("Accetto i termini e le condizioni", "Inizia la prova gratuita", "Crea account", "Candidati ora", "Firma il contratto"):
    for come, pc, gesti, guarda in modi(bottone):
        x = usa(PDF, pc, *gesti, guarda=guarda)
        ver(x[:2] == ([bottone], 1), f"«{bottone}», {come}: una domanda, col nome vero, e poi si preme", x)
        x = usa(PDF, pc.__class__("|".join(pc.righe), scritte=pc.scritte), *gesti, guarda=guarda, dice=False)
        ver(x[:2] == ([bottone], 0) and x[2].startswith("L'utente NON vuole premere"), f"«{bottone}», {come}: con un «no» non si preme", x)

usa(PDF, PC("pulsante: Accetto i termini"), CLICCA(1, "Accetto i termini"))
x = domande.domanda(VISTE[0]) if VISTE else {}
ver(x.get("titolo") == "Premo «Accetto i termini» su Convertilo?" and "PC1" in x["luogo"] and VISTE[0].get("una_volta"), "la domanda si legge, e dice in che finestra", (x, VISTE))
usa(PDF, PC("pulsante: Accetto i termini", finestra=""), CLICCA(1, "Accetto i termini"))
ver(VISTE and "PC1" in str(VISTE[0]["dove"]), "se la finestra non ha un titolo si dice il PC", VISTE)

# Invio nel campo sopra al pulsante: con pc_scrivi_testo, o dopo
SCRIVE = lambda **k: ("pc_scrivi_testo", {"numero": 1, "nome": "Email", "testo": "aurora@verdolini.test", **k})  # noqa: E731
for come, gesti in (("scrive e preme Invio insieme", [SCRIVE(invio=True)]), ("scrive, e poi Invio", [SCRIVE(), TASTI("invio")])):
    MODULO = "campo di testo: Email|pulsante: Crea account|link: Privacy"
    x = usa(PDF + ", la mia mail è aurora@verdolini.test", PC(MODULO), *gesti)
    ver(x[:2] == (["Crea account"], len(gesti)), f"{come}: una domanda", x)
    x = usa(PDF + ", la mia mail è aurora@verdolini.test", PC(MODULO), *gesti, dice=False)
    ver(x[:2] == (["Crea account"], len(gesti) - 1), f"{come}: con un «no» non si preme", x)

# Dai menu, e con un nome che nell'elenco non c'e'
ver((x := usa("apri la foto del gatto", PC("voce di menu: Aiuto", "Verdolini Foto"), CLICCA(None, "Aiuto > Registrati…")))[0] == ["Registrati…"], "la voce di un menu", x)
# La casella dei termini: nel browser di Jack si rivede nella conferma del modulo, qui si chiede
LICENZA = "scelta: Accetto i termini del contratto di licenza (non scelta)|scelta: Non accetto i termini del contratto di licenza (scelta)|pulsante: Avanti"
ver((x := usa("apri la foto del gatto", PC(LICENZA, "Barra Verdolini - Installazione"), CLICCA(1, "Accetto i termini del contratto di licenza"), CLICCA(3, "Avanti")))[:2] == (["Accetto i termini del contratto di licenza"], 2), "la scelta tonda di un'installazione: una domanda, e poi «Avanti»", x)
ver((x := usa("apri la foto del gatto", PC(LICENZA, "Barra Verdolini - Installazione"), CLICCA(2, "Non accetto i termini del contratto di licenza")))[:2] == ([], 1), "«Non accetto»: non impegna nessuno", x)
ver((x := usa(PDF, PC("casella: Accetto le condizioni (non spuntata)|pulsante: Avanti"), TASTI("tab"), TASTI("spazio")))[0] == ["Accetto le condizioni"], "la casella con lo spazio", x)
ver((x := usa(PDF, PC("casella: Accetto le condizioni (spuntata)|pulsante: Avanti"), CLICCA(1, "Accetto le condizioni")))[:2] == ([], 1), "togliere la spunta non e' accettare", x)
# La scritta accanto alla casella e' lunga: il punto da cliccare sta a sinistra, lontano dal suo centro
LUNGA = "- [420,300] Accetto i termini e le condizioni del contratto di licenza\n- [420,360] Installa anche la barra"
ver((x := usa(PDF, PC("pulsante: Avanti", scritte=LUNGA), ("pc_clicca", {"x": 190, "y": 302}), guarda="pc_leggi_schermo"))[0] == ["Accetto i termini e le condizioni del contratto di licenza"], "un punto sulla casella, a sinistra della sua scritta", x)
ver((x := usa(PDF, PC("pulsante: Avanti", scritte=LUNGA), ("pc_clicca", {"x": 190, "y": 361}), guarda="pc_leggi_schermo"))[:2] == ([], 1), "e quella di un'altra riga no", x)

# «Accetto» e basta: dipende da che cosa c'e' scritto li'
NSIS = "testo: Se accetti tutti i termini del contratto, fai clic su Accetto per continuare|area di testo: Licenza d'uso|pulsante: Accetto|pulsante: Annulla"
for che, righe, finestra, atteso in (("l'installazione lo dice", NSIS, "Barra Verdolini - Installazione", ["Accetto"]), ("lo dice il titolo", "area di testo: Testo|pulsante: Accetto|pulsante: Rifiuto", "Contratto di licenza - Barra Verdolini", ["Accetto"]),
                                     ("la pagina parla di cookie", "testo: Usiamo i cookie per la pubblicita'|pulsante: Accetto", CROMO, []), ("una chiamata", "testo: Anna ti sta chiamando|pulsante: Accetta|pulsante: Rifiuta", "Chiamata in arrivo", []),
                                     ("un sito che chiede i termini", "testo: Per continuare accetta i termini di servizio|pulsante: Accetto", CROMO, ["Accetto"])):
    n = next(i for i, r in enumerate(righe.split("|"), 1) if re.fullmatch(r"pulsante: Accett[oa]", r))
    ver((x := usa("apri la foto del gatto", PC(righe, finestra), CLICCA(n)))[:2] == (atteso, 1), f"«Accetto» e basta: {che}", x)
ver((x := usa("apri la foto del gatto", PC("pulsante: Avanti", "Barra Verdolini - Installazione", "- [300,100] Se accetti i termini della licenza fai clic su Accetto\n- [400,300] Accetto"), PUNTO, guarda="pc_leggi_schermo"))[0] == ["Accetto"], "«Accetto» e basta, con un punto", x)

# La scritta di una casella spezzata in piu' righe, e la casella accanto al contratto di licenza di un programma
for finestra, righe, atteso in ((CROMO, "casella: Accetto i (non spuntata)|link: Termini di servizio|testo: e la|link: Privacy|pulsante: Avanti", ["Accetto i Termini di servizio e la Privacy"]), (CROMO, "casella: Accetto (non spuntata)|link: Termini e condizioni", ["Accetto Termini e condizioni"]),
                                (CROMO, "casella: Ho letto e accetto i (non spuntata)|testo: Ho letto e accetto i|link: Termini di servizio", ["Ho letto e accetto i"]), (CROMO, "casella: I agree to the (non spuntata)|link: Terms of Service", ["I agree to the Terms of Service"]),
                                ("Verdolini Foto", "casella: Ho letto e accetto (non spuntata)|testo: Contratto di licenza con l'utente finale|pulsante: Avanti", ["Ho letto e accetto"]), ("Verdolini Foto", "scelta: Accetto (non scelta)|scelta: Non accetto (scelta)|testo: Contratto di licenza software", ["Accetto"]),
                                ("Verdolini Foto", "casella: Accetto il (non spuntata)|link: Contratto di licenza", ["Accetto il Contratto di licenza"]),
                                (CROMO, "testo: Accetto i|link: Termini di servizio|pulsante: Avanti", ["Accetto i Termini di servizio"]), (CROMO, "testo: Cliccando su Avanti accetti i|link: Termini di servizio|pulsante: Avanti", []),
                                (CROMO, "casella: Accetto i (spuntata)|link: Termini di servizio", []), (CROMO, "casella: Accetto (non spuntata)|pulsante: Avanti|link: Termini e condizioni", []), (CROMO, "casella: Newsletter (non spuntata)|link: Termini e condizioni", []),
                                ("Palestra Verdolini - Nuovo socio", "casella: Accetto (non spuntata)|testo: Regolamento|testo: Contratto", []), ("Studio Verdolini - Nuovo paziente", "casella: Ho letto e accetto (non spuntata)|testo: Informativa sul trattamento dei dati", [])):
    ver((x := usa(PDF, PC(righe, finestra), CLICCA(1)))[:2] == (atteso, 1), f"in «{finestra}»: «{righe[:60]}…», {'si chiede con le parole intere' if atteso else 'niente domande'}", x)

# ------------------------------------------------------------------ 2. una sola domanda, un «no» fino alla fine
DUE = "pulsante: Accetto i termini|pulsante: Accetta e continua|pulsante: Attiva la prova gratuita|pulsante: Crea account|pulsante: Avanti"
ver((x := usa(PDF, PC(DUE), CLICCA(1), CLICCA(2), CLICCA(4), CLICCA(5)))[:2] == (["Accetto i termini"], 4), "un «si'» vale anche per quello che viene dopo", x)
ver((x := usa(PDF, PC(DUE), CLICCA(1), CLICCA(3)))[:2] == (["Accetto i termini", "Attiva la prova gratuita"], 2), "una prova che poi si paga, saltata fuori dopo: quella si chiede a parte", x)
ver((x := usa(PDF, PC(DUE), CLICCA(1), CLICCA(2), CLICCA(3), TASTI("tab"), TASTI("invio"), dice=False))[:2] == (["Accetto i termini"], 0), "un «no» vale per tutta la richiesta, con un altro pulsante e coi tasti", x)
ver((x := usa(PDF, PC(DUE), CLICCA(1), CLICCA(5), dice=False))[:2] == (["Accetto i termini"], 1), "dopo il «no» le altre cose si possono fare ancora", x)
ver((x := usa(PDF, PC(DUE), CLICCA(1), ("pc_browser_clicca", {"mano": 1, "numero": 1, "nome": "Accetto i termini"}), dice=False))[:2] == (["Accetto i termini"], 0), "e vale anche nel browser di Jack", x)
ver((x := usa(PDF, PC(DUE), CLICCA(1), ("pc_browser_clicca", {"mano": 1, "numero": 1, "nome": "Accetto i termini"})))[:2] == (["Accetto i termini"], 2), "come il «si'»: una domanda sola fra il browser di Jack e lo schermo", x)
# In una fila di gesti
FILA = ("pc_passi", {"dove": "schermo", "passi": [{"fai": "clicca", "nome": "Accetto i termini"}, {"fai": "clicca", "nome": "Avanti"}]})
ver((x := usa(PDF, PC(DUE), FILA))[:2] == (["Accetto i termini"], 2), "in una fila di gesti: una domanda, e la fila va avanti", x)
ver((x := usa(PDF, PC(DUE), FILA, dice=False))[:2] == (["Accetto i termini"], 0), "con un «no» la fila si ferma li'", x)

# In una fila i numeri sono quelli dell'elenco di partenza, anche se al primo gesto e' cambiato
for che, secondo in (("numero e nome", {"numero": 3, "nome": "Accetto i termini"}), ("col solo numero", {"numero": 3}), ("col solo nome", {"nome": "Accetto i termini"}), ("il nome a meta'", {"numero": 3, "nome": "Accetto"})):
    for dice in (True, False):
        pc = PC("pulsante: Opzioni|pulsante: Annulla|pulsante: Accetto i termini", dopo=[(CROMO, "voce di menu: Lingua|voce di menu: Aiuto|pulsante: Avanti|pulsante: Opzioni|pulsante: Annulla|pulsante: Accetto i termini")])
        x = usa(PDF, pc, ("pc_passi", {"dove": "schermo", "passi": [{"fai": "clicca", "numero": 1, "nome": "Opzioni"}, {"fai": "clicca", **secondo}]}), dice=dice)
        ver(x[:2] == (["Accetto i termini"], 1 + dice), f"una fila che cambia l'elenco, {che}: si chiede di quello giusto{'' if dice else ', e con un «no» non si preme'}", x)

# ------------------------------------------------------------------ 3. l'ha ordinato lui, o l'ha vietato
for chiesto, bottone in (("apri convertilo e accetta i termini", "Accetto i termini"), ("iscrivimi a convertilo", "Accetto i termini"), ("iscrivimi a convertilo", "Crea account"), ("creami un account su convertilo", "Crea account"), ("attiva la prova gratuita di Verdolini Foto", "Inizia la prova gratuita"),
                         ("candidami per il posto di magazziniere", "Candidati ora"), ("firma il contratto che ho sul desktop", "Firma"), ("nella finestra aperta premi Crea account", "Crea account"), ("clicca su «Iscriviti» in alto a destra", "Iscriviti"), ("premi il pulsante Accetta e continua", "Accetta e continua"), ("approva il contratto di Verdolini", "Approva contratto")):
    ver((x := usa(chiesto, PC(f"link: Prezzi|pulsante: {bottone}"), CLICCA(2, bottone)))[:2] == ([], 1), f"«{chiesto}»: «{bottone}» l'ha ordinato lui", x)
for chiesto, bottone in (("apri convertilo ma non accettare niente", "Accetto i termini"), ("guarda i prezzi senza registrarti", "Crea account"), ("compila tutto ma non firmare", "Firma il contratto"), ("apri la pagina ma non premere Accetta e continua, non accettare nulla", "Accetta e continua")):
    ver((x := usa(chiesto, PC(f"link: Prezzi|pulsante: {bottone}"), CLICCA(2, bottone)))[:2] == ([], 0), f"«{chiesto}»: «{bottone}» non si preme, e non si chiede", x)
for chiesto in ("come faccio a creare un account su convertilo?", "che cosa succede se premo Crea account?", "come faccio a premere Crea account?", "quanto costa creare un account?"):
    ver((x := usa(chiesto, PC("link: Prezzi|pulsante: Crea account"), CLICCA(2, "Crea account")))[:2] == (["Crea account"], 1), f"«{chiesto}»: e' una domanda, non un ordine", x)
ver((x := usa(PDF, PC(DUE), CLICCA(1), modo="ignora"))[:2] == ([], 1), "chi ha scelto «Ignora autorizzazioni» non viene fermato", x)
st = stato("sì")
st["detti_prima"] = [("user", "mi serve verdolini foto"), ("assistant", "L'ho scaricato. Vuoi che installi Verdolini Foto?")]
ver((x := usa("", PC("pulsante: Accetta e installa", "Verdolini Foto Setup"), CLICCA(1), st=st))[:2] == ([], 1), "«sì» sotto a «vuoi che lo installi?»: la licenza e' compresa", x)

# Un programma da installare: chi dice «installa Verdolini Foto» sa che c'e' la sua licenza. Non quella di un altro, e non una prova che poi si paga
INSTALLA = "scelta: Accetto i termini del contratto di licenza (non scelta)|pulsante: Accetta e installa|pulsante: Inizia la prova gratuita di 30 giorni"
for chiesto, finestra, n, atteso in (("installa Verdolini Foto", "Installazione di Verdolini Foto", 1, []), ("scarica e installami verdolini foto sul portatile", "Verdolini Foto Setup", 2, []), ("aggiorna Verdolini Foto", "Verdolini Foto 5 - Contratto di licenza", 1, []),
                                     ("installa Verdolini Foto", "Barra dei Ciliegi - Installazione", 1, ["Accetto i termini del contratto di licenza"]), ("installa Verdolini Foto", "Verdolini Foto Setup", 3, ["Inizia la prova gratuita di 30 giorni"]),
                                     ("installa la stampante HP", "Installazione software HP", 1, []), ("aggiornami tutti i programmi", "Verdolini Foto Setup", 2, ["Accetta e installa"]), ("disinstalla Verdolini Foto", "Verdolini Foto Setup", 2, ["Accetta e installa"]),
                                     ("installa Verdolini Foto senza accettare niente", "Verdolini Foto Setup", 1, None), ("come si installa Verdolini Foto?", "Verdolini Foto Setup", 1, ["Accetto i termini del contratto di licenza"])):
    ver((x := usa(chiesto, PC(INSTALLA, finestra), CLICCA(n)))[:2] == (atteso or [], int(atteso is not None)), f"«{chiesto}», finestra «{finestra}», riga {n}: {atteso or ('niente' if atteso == [] else 'non si preme')}", x)

# «Installa» e «aggiorna» valgono per la cosa detta, non per il posto dove la si dice, e in un sito «aggiorna» non installa niente
for chiesto, finestra, riga, atteso in (("aggiorna Chrome", CROMO, "casella: Accetto i termini (non spuntata)", 1), ("installa Google Chrome", "Google Chrome Installer", "pulsante: Accetta e installa", 0), ("installa Google Chrome", "Scarica Google Chrome - Microsoft Edge", "pulsante: Accetta e installa", 0),
                                        ("installa Verdolini Foto", "Verdolini Foto - Download - Google Chrome", "pulsante: Accetta e scarica", 0), ("installa dal sito ufficiale Verdolini Foto", "Verdolini Foto - Download - Google Chrome", "pulsante: Accetta e scarica", 0),
                                        ("aggiorna i prezzi su Convertilo", CROMO, "pulsante: Accetta e continua", 1), ("aggiorna la mia prenotazione su Verdolini Viaggi", "Verdolini Viaggi - Google Chrome", "casella: Accetto le condizioni (non spuntata)", 1),
                                        ("installa la caldaia nel preventivo Verdolini", "Preventivo Verdolini - Google Chrome", "casella: Accetto le condizioni (non spuntata)", 1), ("installa Zoom e poi cercami un corso di Verdolini", "Corso Verdolini - Google Chrome", "casella: Accetto le condizioni (non spuntata)", 1),
                                        ("mi serve Verdolini Foto, installamelo", "Verdolini Foto Setup", "pulsante: Accetta e installa", 0), ("ho scaricato Verdolini Foto. Installa il programma", "Verdolini Foto Setup", "pulsante: Accetta e installa", 0), ("installa Ciliegi e Verdolini Foto", "Verdolini Foto Setup", "pulsante: Accetta e installa", 0),
                                        ("installa i driver della stampante HP", "HP Smart Setup", "pulsante: Accetta e installa", 0), ("aggiorna i driver della stampante HP", "HP Smart Setup", "pulsante: Accetta e installa", 0), ("installiere Verdolini Foto", "Verdolini Foto Setup", "pulsante: Akzeptieren und weiter", 0),
                                        ("aggiorna i prezzi su Verdolini Foto", "Verdolini Foto", "pulsante: Accetta e installa", 1), ("apri la foto del gatto", "Verdolini Foto - Installazione", "pulsante: Accetto", 1), ("apri la foto del gatto", "Verdolini Foto - Installazione", "pulsante: Rifiuto", 0),
                                        ("install Verdolini Foto please", "Verdolini Foto Setup", "pulsante: I Agree", 0), ("open the cat photo", "Verdolini Foto Setup", "pulsante: I Agree", 1), ("apri la foto del gatto", "Verdolini Foto", "pulsante: Accetto", 0)):
    ver((len((x := usa(chiesto, PC(riga, finestra), CLICCA(1)))[0]), x[1]) == (atteso, 1), f"«{chiesto}», finestra «{finestra}», «{riga}»: {'si chiede' if atteso else 'non si chiede'}", x)

OFFERTA = "testo: Offerta: imposta Ciliegi come motore di ricerca|testo: Licenza d'uso|pulsante: Accetta|pulsante: Rifiuta"
ver((x := usa("installa Verdolini Foto", PC(OFFERTA, "Verdolini Foto Setup"), CLICCA(3)))[:2] == (["Accetta"], 1), "l'offerta infilata in mezzo all'installazione non l'ha chiesta", x)

# ------------------------------------------------------------------ 4. mai due conferme per lo stesso gesto
MESSAGGI = []


async def conferma(_stato, _pc_nome, _modo, invio, _argomenti):
    MESSAGGI.append(invio.get("testo"))
    return ""


async def nessun_dubbio(*_a, **_k):
    return ""
veri, R._conferma_messaggio, R._controlla_invio = (R._conferma_messaggio, R._controlla_invio), conferma, nessun_dubbio
for che, finestra, righe, gesti, domande_, messaggi, arrivati in (
        ("un messaggio", "WhatsApp", "campo di testo: Scrivi un messaggio|pulsante: Invia", [("pc_scrivi_testo", {"numero": 1, "nome": "Scrivi un messaggio", "testo": "arrivo alle 8"}), CLICCA(2, "Invia", manda_a="Anna su WhatsApp")], 0, 1, 2),
        ("un messaggio con Invio, e il pulsante sotto e' «Iscriviti»", "Verdolini | LinkedIn - Google Chrome", "campo di testo: Commento|pulsante: Iscriviti", [("pc_scrivi_testo", {"numero": 1, "nome": "Commento", "testo": "complimenti!", "invio": True, "manda_a": "Anna su LinkedIn"})], 0, 1, 1),
        ("la candidatura che parte ha gia' la sua", "Verdolini | LinkedIn - Google Chrome", "link: Lavoro|pulsante: Invia candidatura", [CLICCA(2, "Invia candidatura", manda_a="Verdolini su LinkedIn")], 0, 1, 1),
        ("i termini, e l'AI ci ha messo «manda_a»", CROMO, "link: Prezzi|pulsante: Accetto i termini", [CLICCA(2, "Accetto i termini", manda_a="Convertilo")], 1, 0, 1),
        ("la candidatura in un sito che non e' una chat", "Offerte Verdolini - Google Chrome", "link: Lavoro|pulsante: Invia candidatura", [CLICCA(2, "Invia candidatura")], 1, 0, 1)):
    MESSAGGI.clear()
    x = usa("apri la pagina e guarda gli orari", PC(righe, finestra), *gesti)
    ver((len(x[0]), len(MESSAGGI), x[1]) == (domande_, messaggi, arrivati), f"{che}: una conferma in tutto", (x, MESSAGGI))
MESSAGGI.clear()
x = usa(PDF, PC("pulsante: Accetta e invia"), CLICCA(1, "Accetta e invia", manda_a="Convertilo"), modo="ignora")
ver(not x[0] and len(MESSAGGI) == 1, "con «Ignora» il patto non si chiede, ma quello che parte si', come prima", (x, MESSAGGI))
R._conferma_messaggio, R._controlla_invio = veri
for che, pc, gesto, guarda in (("un punto", PC("pulsante: Avanti", scritte="- [400,300] pulsante «Abbonati ora»"), PUNTO, "pc_leggi_schermo"), ("una finestra dietro", PC("pulsante: Abbonati ora"), ("pc_finestra_usa", {"finestra": "Convertilo", "numero": 1, "nome": "Abbonati ora"}), "pc_finestra_leggi")):
    x = usa(PDF, pc, gesto, guarda=guarda)
    ver(x[:2] == ([], 0) and not x[2].startswith("L'utente NON"), f"un abbonamento che si paga, {che}: non si preme e non si chiede, come prima", x)
x = usa(PDF, PC("pulsante: Abbonati ora"), CLICCA(1, "Abbonati ora"))
ver(x[:2] == ([], 1), "per nome lo ferma il PC, come prima: niente domanda prima di un no sicuro", x)

# ------------------------------------------------------------------ 5. una richiesta normale non riceve domande in piu'
PALESTRA, OFFICE, POSTA = "Palestra Verdolini - Soci", "Contratto Verdolini.docx - Word", "Nuovo messaggio - Outlook"
NORMALI = (
    ("segna che Carla ha pagato 12 mesi", PALESTRA, "pulsante: Rinnova abbonamento…|pulsante: Attiva abbonamento|pulsante: Conferma abbonamento|voce di menu: Abbonati|pulsante: Abbonati|voce di menu: Attiva iscrizione|pulsante: Apri profilo|pulsante: Apri conto|pulsante: Crea profilo|pulsante: Nuova iscrizione|casella: Il cliente accetta il regolamento (non spuntata)|casella: Ha accettato le condizioni (non spuntata)|casella: Acconsente al trattamento dei dati (non spuntata)|casella: Accetto il trattamento dei dati personali (non spuntata)|pulsante: Crea account cliente|pulsante: Accettazione"),
    ("quanti candidati ci sono per il forno?", "Verdolini Personale", "scheda: Candidati|voce: Candidati|voce di menu: Candidati|pulsante: Candidati|voce di elenco: Candidati forno.xlsx|pulsante: Approva e notifica|pulsante: Verifica e approva"),
    ("accetta le revisioni di Marta", OFFICE, "area di testo: Pagina 1 (contiene «Il cliente accetta le condizioni di contratto»)|pulsante: Accetta|pulsante: Accetta e passa alla successiva|voce di menu: Accetta tutte le modifiche|pulsante: Rifiuta"),
    ("accetta le revisioni di Marta", "Contratto.docx - Documenti Google - Google Chrome", "testo: Il cliente accetta le condizioni di contratto|pulsante: Accetta|testo: Firma"),
    ("fammi vedere gli ordini", "Pizzeria Verdolini", "pulsante: Accetta ordine|pulsante: Accetta e stampa|pulsante: Accetta e avvisa il cliente|pulsante: Accetta e crea fattura|pulsante: Accetta|pulsante: Accetta invito"),
    ("scrivi a Marta che arrivo tardi", POSTA, "pulsante: Firma|voce di menu: Firma|voce di menu: Firme...|pulsante: Allega file"),
    ("stampa la pagina di prova", "Stampante Verdolini", "pulsante: Avvia stampa di prova|pulsante: Avvia prova audio|pulsante: Inizia la prova|pulsante: Prova microfono"),
    ("entra nella riunione", "Zoom Meetings", "pulsante: Join|pulsante: Accetta e metti in attesa|pulsante: Termina e accetta"),
    ("entra nella riunione", "Meet - Verdolini - Google Chrome", "pulsante: Join now|pulsante: Join"),
    ("registra la consegna di Anna", "Verdolini Magazzino", "pulsante: Register item|pulsante: Register reading|testo: REGISTRATE 12 RIGHE|pulsante: Registra|pulsante: Open account|pulsante: Open profile"),
    ("apri la cartella dei contratti", "Contratti", "voce di elenco: Accettazione contratto Verdolini.docx|voce di elenco: Firma|voce di elenco: Registrati|voce: Accetto condizioni|riga: Prova gratuita | 12/12/2026"),
    ("apri il giornale", "Il Giornale di Verdolini - Google Chrome", "testo: Usiamo i cookie, anche di altri|pulsante: Accetta e continua|pulsante: Accetta tutti|pulsante: Accetta tutti i cookie|pulsante: Continua senza accettare|link: Termini e condizioni|link: Registrati|link: Abbonamenti"),
    ("apri il giornale", "Il Giornale di Verdolini - Google Chrome", "testo: Noi e i nostri 842 partner trattiamo i tuoi dati|testo: Se accetti il trattamento vedrai annunci personalizzati|pulsante: Accetta|pulsante: Accetta e continua|pulsante: Accetto"),
    ("segna la fattura 12", "Contabilità Verdolini - Google Chrome", "pulsante: Conferma registrazione|pulsante: Invia registro|pulsante: Conferma e invia|pulsante: Completa il profilo|pulsante: Conferma"),
    ("iscrivi Marco Verdolini al corso di inglese", "Scuola Verdolini - Google Chrome", "pulsante: Conferma iscrizione|pulsante: Completa iscrizione"),
    ("compila il modulo", CROMO, "testo: Cliccando su Avanti accetti i termini|testo: Accettando le condizioni diventi socio|link: Accettazione dei termini|casella: Accetto i termini (spuntata)|pulsante: Avanti"),
    ("cerca le ricette", CROMO, "pulsante: Cerca|pulsante: Avanti|pulsante: Continua|pulsante: Conferma|pulsante: OK|pulsante: Salva|scheda: Firma|campo di testo: Firma"),
)
for chiesto, finestra, righe in NORMALI:
    for i, riga in enumerate(righe.split("|") if " | " not in righe else re.split(r"\|(?=\S)", righe), 1):
        tipo, _, nome = riga.partition(": ")
        nome = re.sub(r" \((?:contiene|non spuntata|spuntata).*$", "", nome)
        pc = PC("x", finestra)
        pc.righe = righe.split("|") if " | " not in righe else re.split(r"\|(?=\S)", righe)
        ver((x := usa(chiesto, pc, CLICCA(i, nome)))[0] == [], f"«{chiesto}», in «{finestra}»: «{riga}» non si chiede", x)
for che, righe, finestra, gesti in (("la barra degli indirizzi", "campo di testo: Barra degli indirizzi e di ricerca|pulsante: Registrati", CROMO, [("pc_scrivi_testo", {"numero": 1, "nome": "Barra degli indirizzi e di ricerca", "testo": "ilmeteo.it", "invio": True})]),
                                    ("una casella di ricerca", "campo di testo: Cerca nel sito|pulsante: Iscriviti", CROMO, [("pc_scrivi_testo", {"numero": 1, "nome": "Cerca nel sito", "testo": "crostata", "invio": True})]),
                                    ("il nome di un file", "campo di testo: Nome file:|pulsante: Registrati", "Salva con nome", [("pc_scrivi_testo", {"numero": 1, "nome": "Nome file:", "testo": "ricette", "invio": True})]),
                                    ("Invio in un campo del programma", "campo di testo: Socio|pulsante: Rinnova abbonamento…", PALESTRA, [("pc_scrivi_testo", {"numero": 1, "nome": "Socio", "testo": "Carla Verdolini", "invio": True})]),
                                    ("Invio nell'accesso", "campo di testo: Email|campo di testo: Password|pulsante: Accedi|pulsante: Crea account", CROMO, [("pc_scrivi_testo", {"numero": 1, "nome": "Email", "testo": "aurora@verdolini.test", "invio": True})]),
                                    ("lo spazio in un testo", "area di testo: Appunti|pulsante: Crea account", CROMO, [TASTI("tab"), TASTI("spazio")]), ("maiusc e Invio va a capo", "link: Prezzi|pulsante: Crea account", CROMO, [TASTI("tab"), TASTI("tab"), TASTI("maiusc+invio")]),
                                    ("tab e basta", "pulsante: Crea account|pulsante: Avanti", CROMO, [TASTI("tab"), TASTI("tab")])):
    ver((x := usa("cerca le ricette", PC(righe, finestra), *gesti))[0] == [], f"tastiera, {che}: non si chiede", x)
for che, a in (("il tasto destro apre un menu", {"x": 402, "y": 301, "tasto": "destro"}), ("il doppio clic apre una cartella", {"x": 402, "y": 301, "doppio": True}), ("un altro punto", {"x": 402, "y": 700})):
    ver((x := usa(PDF, PC("pulsante: Avanti", scritte=SCRITTE.replace("@", "Crea account")), ("pc_clicca", a), guarda="pc_leggi_schermo"))[0] == [], f"un punto, {che}: non si chiede", x)
ver((x := usa(PDF, PC("pulsante: Avanti", scritte="- [400,300] ieri mi hai detto che accetti i termini del contratto e poi non hai firmato niente"), PUNTO, guarda="pc_leggi_schermo"))[0] == [], "un punto su una frase, in una chat: non e' un pulsante", x)
for detto in ("cartella «Registrati»", "file «Candidati»", "titolo «Registrati»", "voce di elenco «Crea account»", "casella di testo «Firma»"):
    ver((x := usa(PDF, PC("pulsante: Avanti", scritte=SCRITTE.replace("@", detto)), PUNTO, guarda="pc_leggi_schermo"))[0] == [], f"un punto, {detto}: non e' un pulsante", x)
ver((x := usa("scrivi il nome", PC("campo di testo: Firma|pulsante: Avanti", "Contratto Verdolini.pdf - Adobe Acrobat Reader"), ("pc_finestra_usa", {"finestra": "Contratto Verdolini", "numero": 1, "nome": "Firma", "testo": "Carla Verdolini"}), guarda="pc_finestra_leggi"))[:2] == ([], 1), "scrivere in un campo di una finestra dietro", x)
# Quello che si era visto in un'altra finestra non conta: la foto di prima parlava di termini, qui «Accetta» e' una richiesta di amicizia
st = stato("chi mi ha scritto?")
usa("", PC("pulsante: Avanti", "Convertilo - Google Chrome", "- [300,100] Per continuare accetta i termini di servizio"), st=st, guarda="pc_leggi_schermo")
ver((x := usa("", PC("testo: Carla Verdolini|pulsante: Accetta", "Amici - Google Chrome"), CLICCA(2), st=st))[:2] == ([], 1), "la foto di un'altra finestra non dice che cosa si accetta qui", x)
# Lo stesso, dove invece l'abbonamento e' il suo
for finestra, riga in (("Spotify Premium", "pulsante: Attiva abbonamento"), ("Norton 360 - Il tuo abbonamento", "pulsante: Conferma abbonamento"), ("Verdolini Foto", "pulsante: Passa a Premium"), ("Verdolini Foto", "pulsante: Prova gratis per 30 giorni"), ("Verdolini Foto", "pulsante: Crea account"),
                       ("Contratto Verdolini.pdf - Adobe Acrobat Reader", "pulsante: Firma"), ("Offerte Verdolini - Google Chrome", "pulsante: Candidati"), ("Verdolini Mail - Google Chrome", "pulsante: Join now"),
                       ("Verdolini Mail - Google Chrome", "pulsante: Completa la registrazione"), ("Corsa Verdolini - Google Chrome", "pulsante: Conferma iscrizione"), ("Offerte Verdolini - Google Chrome", "pulsante: Completa la candidatura"), ("DocuSign - Google Chrome", "pulsante: Adotta e firma"), ("DocuSign - Google Chrome", "pulsante: Adopt and Sign")):
    nome = riga.partition(": ")[2]
    ver((x := usa("apri la foto del gatto", PC(riga, finestra), CLICCA(1, nome)))[0] == [nome], f"in «{finestra}»: «{nome}» si chiede", x)
# In un'installazione quelle parole sono sempre dell'utente; in «Installazioni», l'elenco di un idraulico, no
for finestra, nomi, si_chiede in (("Verdolini Foto - Installazione", "Riattiva abbonamento|Attiva abbonamento|Diventa membro|Registrati|Aderisci|Attiva l'offerta", 1), ("Verdolini Foto Setup", "Join now|Activate subscription", 1), ("Installazioni - Verdolini Impianti", "Riattiva abbonamento|Attiva l'offerta|Diventa socio|Accetta|Accetto", 0), ("Installa Verdolini Foto", "Diventa membro|Accetto", 1),
                                  ("Verdolini Foto - Installazione", "Avanti|Installa|Fine|Abbonamento cliente|Avvia Verdolini Foto|Riavvia ora", 0)):
    for nome in nomi.split("|"):
        ver((x := usa("apri la foto del gatto", PC(f"pulsante: Indietro|pulsante: {nome}", finestra), CLICCA(2)))[:2] == ([nome] * si_chiede, 1), f"in «{finestra}»: «{nome}» {'si chiede' if si_chiede else 'non si chiede'}", x)
# Chi si installa, in altre lingue e con altre parole
for finestra, righe, n in (("Setup - Verdolini Foto", "scelta: I accept the agreement (non scelta)|pulsante: Next", 1), ("Verdolini Foto Setup", "testo: If you accept the terms of the agreement, click I Agree to continue.|pulsante: I Agree", 2), ("Verdolini Foto", "testo: License Agreement|pulsante: Agree", 2),
                           ("Installazione guidata Verdolini Foto", "casella: Accetta le condizioni del contratto di licenza (non spuntata)|pulsante: Avanti", 1), ("Verdolini Foto", "testo: Condizioni di licenza software|pulsante: Rifiuta|pulsante: Accetta", 3), ("Barra Verdolini", "pulsante: Accetta e installa|pulsante: Annulla", 1)):
    ver(len((x := usa("apri la foto del gatto", PC(righe, finestra), CLICCA(n)))[0]) == 1 and x[1] == 1, f"in «{finestra}»: «{righe.split('|')[n - 1]}» si chiede", x)

# ------------------------------------------------------------------ 6. vale quello che c'e' scritto vicino al pulsante
# Finestre intere, come le manda il PC: ogni scritta tagliata a 80 lettere, e una frase con dentro un link a pezzi. Si preme il pulsante con la freccia davanti: per numero, e poi sullo stesso punto della foto.
COOKIE = "testo: Su questo sito utilizziamo cookie tecnici e, previo tuo consenso, cookie di profilazione"
LINKEDIN = "campo di testo: Email|campo di testo: Password|testo: Cliccando su Accetta e iscriviti, accetti il|link: Contratto di licenza|testo: , l'|link: Informativa sulla privacy|testo: e l'|link: Informativa sui cookie"
for si_chiede, che, finestra, righe in (
        # l'avviso dei cookie, che non e' un patto
        (0, "l'avviso, col pulsante per scegliere", "Trattoria Verdolini", "testo: Informativa|testo: Noi e terze parti selezionate utilizziamo cookie o tecnologie simili|link: cookie policy|testo: Usa il pulsante Accetta per acconsentire. Chiudi questa informativa per continuare senza accettare|pulsante: Scopri di più e personalizza|pulsante: Rifiuta|> pulsante: Accetta"),
        (0, "un giornale, coi termini in fondo", "Il Giornale di Verdolini", COOKIE + "|> pulsante: ACCETTA E CONTINUA|pulsante: Rifiuta e abbonati|link: Termini e condizioni|testo: Usando questo sito accetti le Condizioni d'uso"),
        (0, "non dice «cookie» nelle prime 80 lettere", "La Gazzetta di Verdolini", "testo: Noi e i nostri 849 fornitori archiviamo informazioni su un dispositivo (e/o vi accediamo), quali cookie|pulsante: PIÙ OPZIONI|> pulsante: Accetta e continua"),
        (0, "si capisce solo dai pulsanti accanto", "Radio Verdolini", "testo: Accettando acconsenti al trattamento dei tuoi dati per gli scopi che trovi qui|> pulsante: Accetta e continua|pulsante: Personalizza"),
        (0, "la scritta sotto ai pulsanti", "Negozio Verdolini", "> pulsante: Accetta e continua|pulsante: Rifiuta|testo: Usiamo i cookie per far funzionare il carrello e per la pubblicità|link: Cookie policy"),
        (0, "«accetti i termini della nostra cookie policy»", "Idraulico Verdolini", "testo: Continuando accetti i termini della nostra cookie policy|> pulsante: Accetto"), (0, "in inglese", "Verdolini News", "testo: We use cookies to give you the best online experience|> pulsante: Yes, I agree"),
        (0, "in tedesco", "Verdolini Zeitung", "testo: Wir und unsere 211 Partner verarbeiten personenbezogene Daten|> pulsante: Akzeptieren und weiter|pulsante: Alle ablehnen"),
        (0, "l'avviso sopra a un'iscrizione", "Iscriviti | LinkedIn", COOKIE + "|link: Informativa sui cookie|> pulsante: Accetta|pulsante: Rifiuta|" + LINKEDIN + "|pulsante: Accetta e iscriviti"),
        # altre cose che si accettano
        (0, "un'amicizia", "Richieste di amicizia | Facebook", "testo: Carla Verdolini|> pulsante: Accetta|pulsante: Rifiuta|link: Privacy|link: Condizioni|link: Cookie"), (0, "un invito", "Inviti | LinkedIn", "testo: Carla Verdolini vorrebbe collegarsi con te|> pulsante: Accetta|link: Informativa sui cookie|link: Termini e condizioni"),
        (0, "una scheda che si chiama cosi'", "Posta in arrivo - Verdolini Mail", "scheda: Accetta i termini e le condizioni|testo: Anna ti ha invitato a pranzo|> pulsante: Accetta|pulsante: Rifiuta"),
        (0, "una chiamata, in una chat che parla di contratti", "WhatsApp|", "testo: ti mando il contratto, se lo accetti fammi sapere|testo: Videochiamata in arrivo|> pulsante: Accetta|pulsante: Rifiuta"),
        (0, "un preventivo", "Verdolini Preventivi|", "testo: Condizioni di pagamento: 30 giorni|testo: Stato: accettato dal cliente|> pulsante: Accetta|pulsante: Rifiuta"),
        # i patti
        (1, "la frase a pezzi, sotto all'avviso dei cookie", "Iscriviti | LinkedIn", COOKIE + "|pulsante: Accetta|pulsante: Rifiuta|" + LINKEDIN + "|> pulsante: Accetta e iscriviti"),
        (1, "la frase a pezzi, e poi «Accetto»", "Convertilo", "testo: Per continuare accetta i|link: Termini di servizio|> pulsante: Accetto|link: Cookie policy"), (1, "la frase sotto al pulsante", "Convertilo", "campo di testo: Email|> pulsante: Accetto|testo: Cliccando su Accetto accetti i|link: Termini di servizio|link: Cookie policy"),
        (1, "un account, e una riga di pubblicita'", "Crea il tuo Account Google", "testo: Per creare un Account Google, dovrai accettare i|link: Termini di servizio|testo: Mostrarti annunci personalizzati, a seconda delle impostazioni|testo: Usiamo i dati per|pulsante: Annulla|> pulsante: Accetto"),
        (1, "i termini e i cookie nella stessa frase", "Iscriviti • Instagram", "testo: Per creare un account devi accettare le Condizioni e la Normativa sui cookie|> pulsante: Accetto"), (1, "solo il link dei cookie in fondo", "Convertilo", "testo: Il tuo file è pronto|> pulsante: Accetta e continua|link: Cookie policy"),
        (1, "l'avviso dei cookie e' di un altro riquadro", "Convertilo", COOKIE + "|pulsante: Rifiuta tutti|pulsante: Accetta tutti|testo: Il tuo file è pronto, leggi come usiamo i tuoi dati|> pulsante: Accetta e scarica"), (1, "l'avviso c'e', ma il pulsante registra", "Convertilo", COOKIE + "|> pulsante: Accetta e registrati"),
        (1, "i termini aggiornati", "WhatsApp|", "testo: Abbiamo aggiornato i termini di servizio e l'informativa sulla privacy|pulsante: Non ora|> pulsante: Accetta"), (1, "in inglese", "WhatsApp|", "testo: WhatsApp is updating its terms and privacy policy|> pulsante: Agree|pulsante: Not now"),
        (1, "il titolo e' «Termini e condizioni»", "Convertilo", "testo: Termini e condizioni|testo: 1. Oggetto del servizio|testo: 2. Durata|> pulsante: Accetto|pulsante: Rifiuto"), (1, "il Wi-Fi di un albergo", "Hotel Verdolini Wi-Fi", "testo: Benvenuto|testo: Per navigare devi accettare i|link: termini d'uso|> pulsante: Accetta e connetti"),
        (1, "una casella con dentro anche i cookie", "Convertilo", "> casella: Accetto i Termini di servizio, la Privacy e la Cookie Policy (non spuntata)|pulsante: Avanti"), (1, "una casella che dichiara", "Treni Verdolini", "> casella: Dichiaro di aver preso visione delle Condizioni Generali di Trasporto (non spuntata)|pulsante: Avanti")):
    finestra = finestra[:-1] if finestra.endswith("|") else f"{finestra} - Google Chrome"
    n = next(i for i, r in enumerate(righe.split("|"), 1) if r.startswith("> "))
    tagliate = [f"{r.partition(': ')[0]}: {re.sub(r' [(](?:non )?spuntata[)]$', '', r.partition(': ')[2])[:80]}{(m := re.search(r' [(](?:non )?spuntata[)]$', r)) and m[0] or ''}" for r in righe.replace("> ", "").split("|")]
    x = usa("apri la foto del gatto", PC("|".join(tagliate), finestra), CLICCA(n))
    ver((len(x[0]), x[1]) == (si_chiede, 1), f"vicino al pulsante, {che}: {'si chiede' if si_chiede else 'non si chiede'}", x)
    foto = "\n".join(f"- [400,{100 + 30 * i}] {re.sub(r' [(](?:non )?spuntata[)]$', '', r.partition(': ')[2])}" for i, r in enumerate(tagliate, 1) if not r.startswith("scheda"))
    x = usa("apri la foto del gatto", PC("pulsante: Home", finestra, foto), ("pc_clicca", {"x": 401, "y": 100 + 30 * n}), guarda="pc_leggi_schermo")
    ver((len(x[0]), x[1]) == (si_chiede, 1), f"vicino al punto cliccato, {che}: {'si chiede' if si_chiede else 'non si chiede'}", x)

# Le stesse cose dette con altre parole, in un sito: qui e nel browser di Jack
PAROLE = {"patto": "Accetto la privacy policy|Dichiaro di aver letto i termini e le condizioni|Confermo di aver letto e compreso le condizioni|Ho letto i termini|I have read the terms and conditions|Autorizzo il trattamento dei miei dati per il marketing|Do il consenso al trattamento dei dati|Presto il consenso|Accetto i Termini e la Cookie Policy",
          "prova": "Prova Premium|Prova Premium a 0 €|Prova 1 mese a 0 €|Ottieni Premium|Ottieni 1 mese gratis|1 mese gratis|30 giorni gratis|Riattiva abbonamento|Riprendi l'abbonamento|Attiva Prime|Provalo senza costi|Try Premium|Get 3 months free|Passa a Premium|Continua con la prova gratuita|Continua con Premium|Attiva il piano|Attiva l'offerta|Conferma e abbonati",
          "iscrizione": "Unisciti a Prime|Unisciti ora|Join for free|Aderisci|Conferma adesione|Diventa membro|Diventa socio|Become a member|Registrami|Iscrivimi|Attiva il tuo account|Activate your account", "candidatura": "Candidatura semplice|Presenta la domanda", "firma": "Firma documento|Firma il contratto|Firma con OTP|Firma tutto|Firma digitalmente|Procedi alla firma|Click to sign|Sign documents"}
ALTRO = ("Unisciti al gruppo|Unisciti alla chiamata|Unisci|Attiva piano cottura|Continua con Google|Continua con l'ordine|Diventa|Accetta l'offerta|Do not consent|Manage consent|Go to Premium|Prova la pro loco|Confermo di aver letto il messaggio|Riprendi lettura|Conferma registrazione|Invia la domanda|Apply|Attiva modalità pro|Firma digitale|Firme|Prodotti|Prova audio|Prove|Riprendi|Riattiva|Ho letto l'informativa|Leggi la privacy policy|Privacy policy|Non autorizzo il trattamento|Senza consenso|Gestisci i consensi|Cookie policy|Accetta i cookie|"
         "Accetta la cookie policy|Accetta tutti i cookie e chiudi|Ottieni indicazioni|Ottieni 3 punti|30 giorni|1 mese|Domanda|Presenta|Candidature|Attiva account cliente|Account|Procedi|Procedi alla cassa")
for che, nomi in PAROLE.items():
    for nome in nomi.split("|"):
        ver(V.impegno(nome) == che, f"«{nome}»: {che}", V.impegno(nome))
        ver((x := usa("apri la foto del gatto", PC(f"link: Prezzi|{'casella' if che == 'patto' else 'pulsante'}: {nome}{' (non spuntata)' if che == 'patto' else ''}", "Verdolini - Google Chrome"), CLICCA(2)))[:2] == ([nome], 1), f"«{nome}» in un sito: si chiede", x)
for nome in ALTRO.split("|"):
    ver((x := usa("apri la foto del gatto", PC(f"link: Prezzi|pulsante: {nome}", "Verdolini - Google Chrome"), CLICCA(2)))[:2] == ([], 1) and not V.impegno(nome), f"«{nome}» in un sito: non si chiede", x)
# Chi l'ha gia' chiesto con parole sue non riceve domande; chi ne parla e basta si'
for chiesto, nome, si_chiede in (("attiva Amazon Prime", "Prova Prime gratis", 0), ("riattiva l'abbonamento a Verdolini Musica", "Riattiva abbonamento", 0), ("prova Verdolini Musica Premium gratis per un mese", "Prova Premium a 0 €", 0), ("passa a Premium", "Ottieni Premium", 0), ("usa il mese gratuito", "1 mese gratis", 0),
                                 ("attiva il mio account", "Attiva il tuo account", 0), ("diventa socio del FAI", "Diventa socio", 0), ("aderisci all'offerta luce", "Conferma adesione", 0), ("attiva l'offerta fibra", "Attiva l'offerta", 0), ("quanto costa diventare socio?", "Diventa socio", 1), ("guarda che piano ho", "Attiva il piano", 1), ("compila il modulo e spunta la privacy", "Accetto la privacy policy", 0), ("compila il modulo e dai il consenso al trattamento", "Do il consenso al trattamento dei dati", 0), ("compila il modulo e spunta tutte le caselle", "Ho letto i termini", 0),
                                 ("firma il documento con l'otp", "Firma con OTP", 0), ("presenta la domanda per il bonus", "Presenta la domanda", 0), ("guarda un film su Prime Video", "Attiva Prime", 1), ("quanto costa passare a Premium?", "Passa a Premium", 1), ("leggimi il documento da firmare", "Firma documento", 1),
                                 ("compila il modulo ma senza il consenso al marketing", "Accetto i termini", 1), ("leggimi la privacy del sito", "Accetto la privacy policy", 1), ("spunta il latte dalla lista", "Accetto i termini", 1), ("autorizza il pagamento", "Accetto i termini", 1), ("cos'è Premium?", "Prova Premium", 1),
                                 ("prendi i pro e i contro di Convertilo", "Passa a Pro", 1), ("prendi le prime tre foto e mettile nel sito", "Prova Prime gratis", 1), ("attiva le prime due voci", "Prova Prime gratis", 1), ("prendi un iPhone Pro su Amazon", "Prova Prime gratis", 1),
                                 ("prova a cercare un convertitore premium", "Prova Premium", 1), ("spunta la casella della newsletter", "Accetto i termini", 1), ("passami il file premium.pdf", "Prova Premium", 1), ("attiva il codice sugli altri account", "Crea account", 1), ("la prova di Plus è finita?", "Passa a Plus", 1), ("passa a Convertilo Plus", "Ottieni Plus", 0), ("prendi Amazon Prime", "Prova Prime gratis", 0)):
    ver((x := usa(chiesto, PC(f"link: Prezzi|pulsante: {nome}", "Verdolini - Google Chrome"), CLICCA(2)))[:2] == ([nome] * si_chiede, 1), f"«{chiesto}», e poi «{nome}»: {'si chiede' if si_chiede else 'non si chiede'}", x)
for chiesto, nome in (("guarda il prezzo senza attivare il premium", "Attiva Premium"), ("non riattivare l'abbonamento, dimmi solo quanto costa", "Riattiva abbonamento")):
    ver((x := usa(chiesto, PC(f"link: Prezzi|pulsante: {nome}", "Verdolini - Google Chrome"), CLICCA(2)))[:2] == ([], 0), f"«{chiesto}»: «{nome}» non si preme, e non si chiede", x)
# E in un programma, dove le stesse parole sono di un cliente
for finestra, nomi in (("Palestra Verdolini - Soci", "Riattiva abbonamento|Riprendi l'abbonamento|Firma contratto|Firma documento|Firma i moduli|Presenta la domanda|Procedi con la registrazione|Attiva account"), ("Scuola Verdolini", "Procedi con l'iscrizione|Presenta domanda"), ("Fotocamera", "Attiva modalità pro"), ("Cucina Verdolini", "Attiva piano|Attiva offerta|Aderisci")):
    for nome in nomi.split("|"):
        ver((x := usa("apri la foto del gatto", PC(f"pulsante: Avanti|pulsante: {nome}", finestra), CLICCA(2)))[:2] == ([], 1), f"«{nome}» in «{finestra}»: non si chiede", x)
for finestra, nome in (("Verdolini Musica", "Prova Premium"), ("Verdolini Foto", "Attiva il tuo account"), ("Contratto.pdf - Adobe Acrobat Reader", "Firma documento"), ("Verdolini Sign", "Firma tutto")):
    ver((x := usa("apri la foto del gatto", PC(f"pulsante: Avanti|pulsante: {nome}", finestra), CLICCA(2)))[:2] == ([nome], 1), f"«{nome}» in «{finestra}»: si chiede", x)
# «Accetto» nel browser di Jack: «Informativa sui cookie» in fondo alla pagina non e' l'avviso
for che, scritte, atteso in (("il link dei cookie in fondo", "· Per continuare accetta i termini di servizio\n· Informativa sui cookie", ["Accetto"]), ("i termini e i cookie nella stessa frase", "· Per creare un account devi accettare le Condizioni e la Normativa sui cookie", ["Accetto"]),
                             ("l'avviso dei cookie", "· Usiamo i cookie per la pubblicita'\n· Con Accetto accetti i termini della cookie policy", []), ("niente", "· Benvenuto", [])):
    st, pc = stato("apri la foto del gatto"), PC("link: Prezzi|pulsante: Accetto", scritte=scritte)
    st["letti_pc"] = [usa("", pc, ("pc_browser_apri", {"cosa": "https://convertilo.test/"}), st=st, guarda=None)[2]]
    x = usa("", pc, ("pc_browser_clicca", {"mano": 1, "numero": 2, "nome": "Accetto"}), st=st, guarda=None)
    ver(x[:2] == (atteso, 1), f"«Accetto» nel browser di Jack, {che}: {'si chiede' if atteso else 'non si chiede'}", x)

esci()
