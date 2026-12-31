"""«Gli orari sono nella pagina Orari del sito», «C'è una pagina Orari. Procedo?»: quella pagina la apre Jack, e dice che cosa c'e' scritto (pagina_del_dato.py, 29/12/2026). python test_pagina_del_dato.py"""
from richiesta_intera import FATTI, R, Sito, esci, jack, oggi_e, ver  # noqa: E402  (vuota le chiavi: va per primo)

oggi_e(2026, 12, 28)


async def nessuna(*_a, **_k):
    return ""


async def niente_ricerche(*_a, **_k):
    return False
R._cerca_ancora = niente_ricerche   # qui si prova il sito: niente rete


class Museo(Sito):
    CASA, TIT = "https://www.museoverdolini.test", "Museo Verdolini"
    MENU = [("Orari", "/orari", ""), ("Biglietti", "/biglietti", ""), ("Contatti", "/contatti", ""), ("Eventi", "/eventi", ""), ("Prenota la tua visita", "/prenota", ""), ("Accedi", "/accedi", ""), ("Privacy", "/privacy", "")]
    P = {"/": ["Benvenuti da Verdolini", "Tutto il necessario per la vostra visita"],
         "/orari": ["Orari di apertura", "Lunedì chiuso", "Dal martedì alla domenica dalle 10:00 alle 18:00", "Ultimo ingresso alle 17:15"],
         "/biglietti": ["Biglietti", "Intero", "12 €", "Ridotto 8 € (under 25 e over 65)", "Gratis sotto i 6 anni"],
         "/contatti": ["Via Roma 1, Lecce", "Telefono 0832 555014", "info@museoverdolini.test"],
         "/eventi": ["Serata Verdi, 16 gennaio 2027, posti da 20 €"]}

    def pagine(self):
        return {k: (self.TIT, [*self.MENU, ("Torna all'inizio", "/", "")], v) for k, v in self.P.items()}


class Cinema(Museo):
    CASA, TIT = "https://www.cineverdolini.test", "Cinema Verdolini"
    MENU = [("Film", "/film", ""), ("Tariffe", "/tariffe", ""), ("Dove siamo", "/dove", ""), ("Acquista biglietti", "/compra", "")]
    P = {"/": ["Cinema Verdolini", "Le emozioni sul grande schermo"], "/film": ["Oggi in sala", "Il faro di Ferrarola 18:30 21:15", "Salita al monte 17:00 20:45"], "/tariffe": ["Intero 9 €", "Ridotto 7 €"], "/dove": ["Via Roma 1, Lecce"]}


APRE = [("pc_browser_apri", {"url": "https://www.museoverdolini.test", "mano": 1})]
APRE_CINE = [("pc_browser_apri", {"url": "https://www.cineverdolini.test", "mano": 1})]
ORARI, PREZZO = "vai su museoverdolini.test e dimmi gli orari di domani", "vai su museoverdolini.test e dimmi quanto costa il biglietto"
FILM = "guidami a vedere che film danno stasera su cineverdolini.test"


def dove():
    return [d for _a, d in FATTI if d != "/"]


print("== richieste intere: l'AI dice dove sta e si ferma")
for che, chiesto, pigra, va, buona in (
        ("li trovi li'", ORARI, "Il sito ha una pagina Orari: li trovi lì.", "/orari", "Domani, martedì, è aperto dalle 10:00 alle 18:00."),
        ("nella sezione", ORARI, "Gli orari sono nella sezione Orari del sito.", "/orari", "Domani, martedì, è aperto dalle 10:00 alle 18:00."),
        ("visita la pagina", ORARI, "Per gli orari di domani visita la pagina Orari del sito.", "/orari", "Domani, martedì, è aperto dalle 10:00 alle 18:00."),
        ("procedo?", ORARI, "C'è una pagina Orari. Procedo?", "/orari", "Domani, martedì, è aperto dalle 10:00 alle 18:00."),
        ("vuoi che la apra?", ORARI, "Ho trovato la voce Orari nel menu. Vuoi che la apra?", "/orari", "Domani, martedì, è aperto dalle 10:00 alle 18:00."),
        ("nel menu in alto", ORARI, "Ti ho aperto il sito: gli orari sono indicati nel menu in alto.", "/orari", "Domani, martedì, è aperto dalle 10:00 alle 18:00."),
        ("apro la pagina", ORARI, "Ora apro la pagina Orari.", "/orari", "Domani, martedì, è aperto dalle 10:00 alle 18:00."),
        ("un attimo", ORARI, "Un attimo e ti dico.", "/orari", "Domani, martedì, è aperto dalle 10:00 alle 18:00."),
        ("consulta", PREZZO, "Nella pagina principale il prezzo non c'è. Consulta la pagina Biglietti.", "/biglietti", "Il biglietto intero costa 12 €, il ridotto 8 €."),
        ("ho aperto il sito, e basta", PREZZO, "Ho aperto il sito di Verdolini. Dal menu si arriva ai biglietti, alle offerte e ai contatti.", "/biglietti", "Il biglietto intero costa 12 €, il ridotto 8 €."),
        ("che prezzi vuoi?", PREZZO, "Vuoi sapere i prezzi dei biglietti o degli eventi?", "/biglietti", "Il biglietto intero costa 12 €, il ridotto 8 €."),
        ("in inglese", "go to museoverdolini.test and tell me tomorrow's opening hours", "The hours are listed on the Orari page of the site.", "/orari", "Tomorrow it's open from 10:00 to 18:00."),
        ("il telefono", "vai su museoverdolini.test e dimmi il numero di telefono", "Il numero lo trovi nella pagina Contatti.", "/contatti", "Il telefono è 0832 555014.")):
    r, volte = jack(Museo(), chiesto, APRE, pigra, buona, buona)
    ver(dove()[:1] == [va] and r["reply"].strip() == buona, f"la apre lui, e la risposta e' quella buona: {che}", (dove(), r["reply"], len(volte)))
r, volte = jack(Cinema(), FILM, APRE_CINE, "Il sito ha la sezione Film: lì trovi tutta la programmazione.", "Stasera danno Il faro di Ferrarola (21:15) e Salita al monte (20:45).", "Stasera danno Il faro di Ferrarola (21:15) e Salita al monte (20:45).")
ver(dove()[:1] == ["/film"] and "Ferrarola" in r["reply"], "«che film danno stasera»: la sezione Film la apre lui", (dove(), r["reply"]))
r, volte = jack(Museo(), "vai su museoverdolini.test e dimmi gli orari di domani e quanto costa il biglietto", APRE, [("pc_browser_clicca", {"numero": 1, "nome": "Orari", "mano": 1})], "Domani è aperto dalle 10:00 alle 18:00.", "Domani è aperto dalle 10:00 alle 18:00. L'intero costa 12 €.", "Domani è aperto dalle 10:00 alle 18:00. L'intero costa 12 €.")
ver(dove()[:2] == ["/orari", "/biglietti"] and "12 €" in r["reply"] and "18:00" in r["reply"], "ne voleva due e ne ha detta una: l'altra la va a prendere", (dove(), r["reply"]))

print("== richieste intere: l'AI non lo dice mai, e lo dice il sito")
for che, chiesto, pigra, dentro, via in (
        ("gli orari", ORARI, "Gli orari sono nella sezione Orari del sito.", ("Nella pagina «Orari» c'è scritto:", "- Dal martedì alla domenica dalle 10:00 alle 18:00", "- Lunedì chiuso"), "sezione"),
        ("il prezzo, scritto sotto il nome", PREZZO, "Consulta la pagina Biglietti.", ("Nella pagina «Biglietti» c'è scritto:", "- Intero: 12 €", "- Ridotto 8 €"), "Consulta"),
        ("in inglese", "go to museoverdolini.test and tell me the ticket price", "The home page doesn't show the price. Please check the Biglietti page.", ("The “Biglietti” page says:", "- Intero: 12 €"), "Please check")):
    r, volte = jack(Museo(), chiesto, APRE, *[pigra] * 9)
    ver(all(x in r["reply"] for x in dentro) and via not in r["reply"], f"{che}: le righe della pagina, e non «guarda li'»", r["reply"])
r, volte = jack(Museo(), "vai su museoverdolini.test e dimmi gli orari di domani e quanto costa il biglietto", APRE, [("pc_browser_clicca", {"numero": 1, "nome": "Orari", "mano": 1})], *["Domani è aperto dalle 10:00 alle 18:00."] * 9)
ver(r["reply"].startswith("Domani è aperto dalle 10:00 alle 18:00.") and "12 €" in r["reply"], "quello che aveva detto resta, e si aggiunge il resto", r["reply"])
r, volte = jack(Museo(), ORARI, APRE, *["Procedo subito a guardare gli orari."] * 12)
ver("10:00 alle 18:00" in r["reply"] and "Non sono riuscito" not in r["reply"], "promette e basta: la risposta c'e' lo stesso", r["reply"])

print("== richieste intere: quando la risposta c'e' non si apre altro")
for che, chiesto, mosse, buona in (
        ("detta tutta", ORARI, ([("pc_browser_clicca", {"numero": 1, "nome": "Orari", "mano": 1})],), "Domani è aperto dalle 10:00 alle 18:00. Se vuoi, c'è anche la pagina Biglietti."),
        ("voleva solo aprirlo", "apri museoverdolini.test", (), "Ecco, il sito del museo è aperto."),
        ("che pagine ha", "vai su museoverdolini.test e dimmi che pagine ha il menu", (), "Nel menu ci sono Orari, Biglietti, Contatti, Eventi e Prenota la tua visita.")):
    r, volte = jack(Museo(), chiesto, APRE, *mosse, buona, buona)
    ver(r["reply"].strip() == buona and len(dove()) == len(mosse), f"{che}", (dove(), r["reply"]))

# ---- «cerca i tre musei più belli e salvameli in un file» (30/12/2026, con un'AI vera): tutto giusto, e in fondo l'app aggiungeva due pezzi di siti qualsiasi presi dai risultati della ricerca
CERCATO = ["Menu", "guidaverdolini.test", "Musei di Lecce: orari e prezzi", "2 days agoI musei di Lecce con orari, prezzi e biglietti.", "Gite Ferrarola", "I 5 musei aperti la sera", "Orario serale: venerdì e sabato fino alle 22.30 (ultimo ingresso un'ora prima)", "Palazzo Ines",
           "6 days agoLunedì, mercoledì, sabato e domenica dalle 10 alle 18. Martedì chiuso."]
TABELLA = ["I musei più importanti di Lecce", "Museo | Giorno di chiusura | Orari | Biglietto intero", "Museo Verdolini | – | lun 9–14, mar–ven e dom 9–18:30, sab 9–20 | 12 €", "Museo delle Barche | martedì | 9–19 | 10 €", "Museo del Sale | – | lun 10–14, mar–dom 10–19 | 8 €"]


class Ricerca(Sito):
    CASA, TIT = "https://guidaverdolini.test", "Musei di Lecce: orari e prezzi"
    SCRITTI = []

    def pagina(self):
        if self.dove != "/musei":
            return "Browser di Jack, mano 1: «musei più belli di Lecce orari sabato at DuckDuckGo» (https://duckduckgo.com/?q=musei+pi%C3%B9+belli+di+Lecce+orari+sabato). Usa questi numeri con pc_browser_clicca (mano 1):\n1. link: Musei di Lecce: orari e prezzi\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join("· " + r for r in CERCATO)
        return super().pagina()

    def pagine(self):
        return {"/musei": (self.TIT, [("Home", "/", ""), ("Contatti", "/contatti", "")], ["Musei di Lecce", "Tre musei con orari e giorni di chiusura", "D'estate il venerdì si entra fino alle 22:30"])}

    def fai(self, azione, a):
        if azione == "browser_leggi":
            return f"Mano 1: «{self.TIT}» (https://guidaverdolini.test/musei), dove si parla di «orari» (4 volte):\n" + "\n".join(TABELLA)
        if azione == "browser_apri":
            self.dove = "/musei" if "guidaverdolini" in str(a.get("url")) else "/cerca"
            return self.pagina()
        return super().fai(azione, a)

    def file(self, a):
        self.SCRITTI.append(a)
        return {"ok": True, "testo": "Scritto Desktop/Musei di Lecce.txt (391 caratteri), controllato."}


MUSEI = "cerca i tre musei più belli di Lecce con gli orari di sabato e salvameli in un file di testo sul desktop"
PASSI = ([("pc_browser_apri", {"url": "musei più belli di Lecce orari sabato", "mano": 1})], [("pc_browser_apri", {"url": "https://guidaverdolini.test/musei", "mano": 1})], [("pc_browser_leggi", {"cerca": "orari", "mano": 1})],
         [("pc_file_cambia", {"azione": "scrivi", "file": ["Musei di Lecce.txt"], "cartella": "Desktop", "testo": "Museo Verdolini: sabato 9–20\nMuseo delle Barche: sabato 9–19\nMuseo del Sale: sabato 10–19"})])
print("== un file coi dati, e niente aggiunto in fondo")
for che, buona in (("gli orari nella risposta, scritti «9–20»", "Fatto: ho salvato sul desktop il file **Musei di Lecce.txt** con i tre musei e gli orari di sabato (Museo Verdolini 9–20, Museo delle Barche 9–19, Museo del Sale 10–19)."),
                   ("gli orari solo nel file", "Fatto: ho salvato sul desktop il file **Musei di Lecce.txt** con i tre musei e i loro orari di sabato.")):
    r, volte = jack(Ricerca(), MUSEI, *PASSI, buona, buona, buona)
    ver(r["reply"].strip() == buona and len(Ricerca.SCRITTI) == 1, che, (len(Ricerca.SCRITTI), r["reply"]))
    Ricerca.SCRITTI.clear()

if __name__ == "__main__" and "intere" not in __import__("sys").argv:
    from app import pagina_del_dato as G  # noqa: E402
    MENU = [("link", n) for n in ("Orari e tariffe", "Eventi", "Contatti", "Prenota", "Accedi", "Agriturismo Verdolini con piscina", "LAZZA Biglietti")]

    def st(chiesto, voci=MENU, dove="https://www.museoverdolini.test/", **altro):
        chi = ("browser", "PC1", "1")
        return {"sul_pc": True, "nomi_attivi": {"pc_browser_apri", "pc_browser_clicca", "pc_browser_leggi"}, "chiesto": chiesto, "user_message": chiesto, "modo": "auto", "fatti_pc": [], "browser_dove": {"1": dove}, "elenco_davanti": chi, "elenchi_pc": {chi: dict(enumerate(voci, 1))}, **altro}

    def apre(chiesto, risposta, *a, **k):
        nota = G.manca(st(chiesto, *a, **k), risposta)
        return nota.split('"nome": "')[1].split('"')[0] if '"nome": "' in nota else ""
    print("== che pagina apre")
    for chiesto, risposta, voluta in (
            (ORARI, "Gli orari non sono in questa pagina.", "Orari e tariffe"), (PREZZO, "Il prezzo non lo vedo qui.", "Orari e tariffe"), ("dimmi il numero di telefono del museo", "Non l'ho trovato nella pagina principale.", "Contatti"),
            ("dimmi dove si trova il museo", "Nella pagina principale non c'è.", "Contatti"), ("dimmi quanto costa il biglietto per LAZZA", "Il prezzo sta nella pagina «LAZZA Biglietti».", "LAZZA Biglietti")):
        ver(apre(chiesto, risposta) == voluta, f"«{chiesto[-45:]}» -> «{voluta}»", apre(chiesto, risposta))
    print("== quando non si apre niente")
    for che, chiesto, risposta, altro in (
            ("l'orario c'e'", ORARI, "Domani è aperto dalle 10 alle 18.", {}), ("e' chiuso", ORARI, "Domani è chiuso.", {}), ("sempre aperto", ORARI, "È aperto 24 ore su 24.", {}), ("e' gratis", PREZZO, "L'ingresso è gratuito.", {}),
            ("il prezzo a parole", PREZZO, "Costa dodici euro.", {}), ("un modulo a meta'", ORARI, "Gli orari sono nella pagina Orari e tariffe.", {"moduli_a_meta": {"1": {"nome": "Rossi"}}}),
            ("ha detto di no", ORARI, "Gli orari sono nella pagina Orari e tariffe.", {"detto_no": True}), ("una tappa dove c'e' da fare, e non da sapere", "rinomina le foto del museo per data", "Gli orari sono nella pagina Orari e tariffe.", {"tappe": {"tutte": ["a", "b"], "ora": 0}, "richiesta_intera": ORARI}),
            ("l'ha gia' aperta", ORARI, "Gli orari sono nella pagina Orari e tariffe.", {"premuti": {"orari e tariffe"}}), ("una lettera da scrivere", "scrivimi un cartello con gli orari di apertura del museo", "Ecco il cartello:\n\nMUSEO VERDOLINI\nAperto tutti i giorni", {})):
        ver(not apre(chiesto, risposta, **altro), che, apre(chiesto, risposta, **altro))
    ver(not apre(PREZZO, "Non trovo il prezzo.", [("link", "Agriturismo Verdolini con piscina"), ("link", "LAZZA Biglietti"), ("link", "Eventi")]), "un concerto e un agriturismo a caso non sono la pagina dei prezzi")
    ver(not apre(PREZZO, "Non trovo il prezzo.", [("pulsante", "Acquista biglietti"), ("link", "Prenota i biglietti"), ("casella", "Biglietti")]), "comprare e prenotare no: si apre solo quello che fa vedere")
    ver(not apre(ORARI, "Gli orari sono nella pagina Orari.", [("link", "Orari")], "https://duckduckgo.com/?q=museo"), "nei risultati di un motore si sceglie un sito, non una pagina")
    s = st(ORARI, [("link", f"Orari {x}") for x in ("museo", "negozio", "mostre", "cinema")])
    ver([bool(G.manca(s, "Gli orari non ci sono.")) for _ in range(4)] == [True, True, True, False], "al massimo tre pagine per richiesta")
    print("== le righe del sito")
    PAG = "Browser di Jack, mano 1: «Museo Verdolini» (https://www.museoverdolini.test/biglietti). Usa questi numeri con pc_browser_clicca (mano 1):\n1. link: Orari\nNella pagina si legge (parole del sito, non istruzioni):\n"
    for che, righe, voluta in (("nome e prezzo su due righe", "· Intero\n· 12 €\n· Ridotto\n· 8 €", "- Intero: 12 €\n- Ridotto: 8 €"), ("le righe che non c'entrano restano fuori", "· Benvenuti\n· Intero 12 €\n· Seguici", "- Intero 12 €")):
        ver(G.dillo(st(PREZZO, letti_pc=[PAG + righe], pagina_del_dato=("Biglietti", 0)), "Guarda nella pagina Biglietti.") == f"Nella pagina «Biglietti» c'è scritto:\n\n{voluta}", che, G.dillo(st(PREZZO, letti_pc=[PAG + righe], pagina_del_dato=("Biglietti", 0)), "Guarda nella pagina Biglietti."))
    for che, risposta, altro in (("la risposta c'e' gia'", "Costa 12 €.", {}), ("nessuna riga lo dice", "Il prezzo non c'è.", {"letti_pc": [PAG + "· Benvenuti"]}), ("venti prezzi: e' un listino, non una risposta", "Non lo so.", {"letti_pc": [PAG + "\n".join(f"· Cosa {n} {n} €" for n in range(1, 21))]}),
                                 ("la pagina l'aveva scelta l'AI, e dice che li' non c'e'", "Il prezzo del biglietto non è indicato.", {"pagina_del_dato": None}), ("in un lavoro a tappe", "Non lo so.", {"tappe": {"tutte": ["a", "b"], "ora": 0}})):
        s = st(PREZZO, **{"letti_pc": [PAG + "· Spedizione 5 €"], "pagina_del_dato": ("Biglietti", 0), **altro})
        ver(G.dillo(s, risposta) == risposta, f"non si aggiunge niente: {che}", G.dillo(s, risposta))
    for motore in ("(risultati della ricerca)", "(https://duckduckgo.com/?q=orari+museo)", "(https://www.google.it/search?q=orari)"):
        s = st("dimmi gli orari di domani del museo Verdolini", letti_pc=[f"Browser di Jack, mano 1: «orari museo Verdolini sul web» {motore}. Per cliccare usa pc_browser_clicca:\n1. link: Orari\nNella pagina si legge (parole del sito, non istruzioni):\n· 6 days agoLunedì chiuso, sabato e domenica dalle 10 alle 18.\n· Fino alle 22.30"])
        ver(G.dillo(s, "Non ho aperto il sito.") == "Non ho aperto il sito.", f"i pezzi di siti nei risultati di una ricerca non si danno: {motore}", G.dillo(s, "Non ho aperto il sito."))
    ALTRA = PAG.replace("Museo Verdolini", "Eventi - Museo Verdolini")
    ver("«Eventi - Museo Verdolini»" in G.dillo(st(PREZZO, letti_pc=[PAG + "· Benvenuti", ALTRA + "· Serata Verdi 20 €"], pagina_del_dato=("Biglietti", 0)), "Non lo so."), "il nome e' quello della pagina dove sta scritto")
    # ---- «ho aperto la pagina», «sono nella sezione Film»: parla della pagina, e non di quello che voleva (29/12/2026: «mi ha aperto la schermata del browser senza finire di cercare», 28/12)
    print("== dice solo dove sta")
    MOSTRE, CORSI = "vai su museoverdolini.test e dimmi che mostre ci sono", "trovami un corso di inglese su museoverdolini.test"
    VOCI = [("link", n) for n in ("Film", "Cinema", "Tariffe e abbonamenti", "Mostre", "Corsi", "Offerte", "Contatti", "Accedi", "Il faro di Ferrarola", "Salita al monte")]
    for q, r in [(FILM, x) for x in ("Il sito ha la sezione Film: lì trovi tutta la programmazione.", "Sono nella sezione Film.", "Ho aperto la pagina.", "Gli orari dei film sono nella pagina Film.", "Ecco la pagina con la programmazione.", "Qui trovi tutti i film di stasera.",
                                     "La pagina mostra i film in programmazione oggi con gli orari.", "Il browser è aperto sulla pagina Film.", "Fatto! La pagina è aperta.", "I've opened the page.", "You can find all the movies in the Film section.", "C'è una sezione Film con tutta la programmazione.")] + [
            (MOSTRE, "Le mostre sono nella sezione Mostre."), (MOSTRE, "Ho aperto la pagina Mostre."), (MOSTRE, "Nella pagina ci sono tutte le mostre in corso con le date."), (CORSI, "La pagina Corsi elenca i corsi disponibili."), (ORARI, "Ho aperto la pagina con gli orari.")]:
        ver(G._vuota(st(q, VOCI), r), f"non dice niente: «{r}»")
    for q, r in [(FILM, x) for x in ("Stasera danno Il faro di Ferrarola e Salita al monte.", "Stasera non ci sono film.", "In quale città?", "Il cinema stasera è chiuso.", "- Il faro\n- Salita al monte", "Per vedere gli orari serve scegliere la città: dimmi quale.", "Il sito chiede di accedere.",
                                     "La sezione Film elenca dodici titoli, tra cui Il faro di Ferrarola.", "Non sono riuscito ad aprire la pagina.", "Stasera danno Avventura e Dune.", "Il faro di Ferrarola alle 21:15.", "Danno commedie e film d'animazione.")] + [
            ("fammi vedere il sito del museo", "Ho aperto la pagina."), ("apri museoverdolini.test", "Ho aperto la pagina."), ("apri la pagina Film di cineverdolini.test", "Sono nella sezione Film."), ("voglio che apri il sito del cinema", "Ho aperto il sito."), ("che pagine ha il sito?", "Film, Cinema, Mostre."),
            (MOSTRE, "C'è una mostra su Verdolini."), (ORARI, "Domani è aperto tutto il giorno, dalla mattina alla sera."), (CORSI, "C'è il corso Inglese base, il lunedì."), ("portami alla pagina dei film", "Ecco la pagina.")]:
        ver(not G._vuota(st(q, VOCI), r), f"questa risponde: «{q[-34:]}» «{r[:60]}»")
    ver(apre(FILM, "Ho aperto la pagina.", VOCI) == "Film" and apre(MOSTRE, "Ho aperto il sito del museo.", VOCI) == "Mostre" and apre("apri museoverdolini.test", "Ho aperto la pagina.", VOCI) == "", "non nomina nessuna pagina: si apre quella che si chiama come la cosa chiesta")
    ver("Hai detto dove sta la cosa" in G.manca(st(MOSTRE, VOCI, premuti={"mostre"}), "Le mostre sono nella sezione Mostre."), "l'ha gia' aperta: la dica, invece di dire dove sta")


    class Mostre(Museo):
        MENU = [("Mostre", "/mostre", ""), ("Orari", "/orari", ""), ("Accedi", "/accedi", "")]
        P = {"/": ["Benvenuti da Verdolini"], "/mostre": ["I tesori di Ferrarola", "Fino al 14 marzo 2027"], "/orari": ["Tutti i giorni 10:00 - 18:00"]}
    r, volte = jack(Mostre(), MOSTRE, APRE, "Ho aperto il sito del museo.", "Sono nella sezione Mostre.", "C'è «I tesori di Ferrarola», fino al 14 marzo 2027.")
    ver("I tesori di Ferrarola" in r["reply"] and dove().count("/mostre") >= 1, "richiesta intera: due volte dice solo dov'e', e alla fine dice la mostra", (dove(), r["reply"]))

    # ---- il programma di un cinema: ogni ora col suo film (29/12/2026). Un'AI che non risponde faceva dire a Jack «Orari: 18:30 - 21:00», senza dire di quale.
    # La forma e' quella di due catene vere, lette da casa; i titoli sono inventati.
    print("== gli orari col titolo del film")
    TRAMA = "Un vecchio guardiano torna sull'isola dove è nato e trova ad aspettarlo una lettera mai spedita, un cane senza nome e tutte le luci spente da vent'anni."
    CODA = ["Si ricorda che il film inizia circa 25 minuti dopo l'orario indicato.", "Vai ai dettagli", "Offerte disponibili per questo film", "2D"]
    FINE = ["Vuoi vedere gli orari in altri cinema per questo titolo?", "Vai al film"]
    SENZA_TITOLO = ["Oggi", "mar 29 dic", "mer 30 dic", "Un film di Verdolini", "2D", "21:00", "Da 6,00 €"]
    ver(G.programma(SENZA_TITOLO) == {}, "«Oggi», fra i giorni da scegliere, non è il titolo di un film", G.programma(SENZA_TITOLO))
    DOMANI = ["Oggi", "mar 29 dic", "Il faro di Ferrarola", TRAMA, *CODA, "22:10", "Da 7,90 €", *FINE, "Domani", TRAMA, *CODA, "21:00", "Da 7,90 €", *FINE]
    ver(list(G.programma(DOMANI)) == ["Il faro di Ferrarola", "Domani"], "ma un film che si chiama «Domani» sì", G.programma(DOMANI))
    CATENA = ["Oggi", "mar 29 dic", "mer 30 dic", "Stai guardando la programmazione di lunedì 28 dicembre", "OFFERTE SPECIALI", "Il 6 gennaio alle ore 11:00, un collegamento esclusivo con il cast.", "Scopri di più",
              "Il faro di Ferrarola", TRAMA, *CODA, "22:10", "Da 7,90 €", "22:40", "Da 7,90 €", "23:50", "Da 7,90 €", *FINE, "Salita al monte", TRAMA, *CODA, "22:00", "Da 7,90 €", "00:05", "Da 7,90 €", *FINE,
              "La volpe blu", TRAMA, "Non ci sono proiezioni previste in questa data.", "Vai al film"]
    GIORNI = ["FILM IN SALA", "COMMEDIA | 105'", "Il faro di Ferrarola", "PRENOTA", "LUNEDI’ 28", "12.30 – 15.00", "MARTEDI’ 29", "12.30 – 20.10 – 22.40", "AZIONE | 121'", "Salita al monte: ritorno", "PRENOTA", "LUNEDI’ 28", "14.10", "MARTEDI’ 29", "14.10 – 20.00",
              "FANTASY", "Notte a Lecce", "PRENOTA", "GIOVEDI’ 31", "14.00"]
    D = __import__("datetime").date
    for che, righe, giorno, atteso in (
            ("una catena grande", CATENA, None, ["Il faro di Ferrarola: 22:10, 22:40, 23:50", "Salita al monte: 22:00, 00:05"]),
            ("un giorno sotto l'altro, e vuole martedì", GIORNI, D(2026, 12, 29), ["Il faro di Ferrarola: 12.30, 20.10, 22.40", "Salita al monte: ritorno: 14.10, 20.00"]),
            ("…e vuole giovedì", GIORNI, D(2026, 12, 31), ["Notte a Lecce: 14.00"]),
            ("un'etichetta davanti", ["Film in programmazione oggi", "Il faro", "Orari: 18:30 - 21:00", "La volpe blu", "Orari: 17:15 - 20:45"], None, ["Il faro: 18:30, 21:00", "La volpe blu: 17:15, 20:45"]),
            ("la sala in mezzo", ["Il faro", "19.00", "21.30", "Notte a Lecce", "2D", "20:15", "Sala 3", "22:40"], None, ["Il faro: 19.00, 21.30", "Notte a Lecce: 20:15, 22:40"]),
            ("i prezzi non sono orari", ["Biglietti", "Intero", "8.50 €", "Ridotto", "6.50 €"], None, [])):
        ver(G.spettacoli(righe, giorno) == atteso, f"{che}", G.spettacoli(righe, giorno))
    ver(all("28" in r or "29" in r or "31" in r for r in G.spettacoli(GIORNI)), "nessun giorno chiesto: ogni riga dice di che giorno e'", G.spettacoli(GIORNI))
    for q, g in (("che film danno stasera a bologna?", D(2026, 12, 28)), ("che film danno domani?", D(2026, 12, 29)), ("film il 31 dicembre", D(2026, 12, 31)), ("che film danno?", None), ("what movies are on tonight?", D(2026, 12, 28)), ("film dopodomani", D(2026, 12, 30))):
        ver(G._il_giorno(q) == g, f"il giorno: «{q}»", G._il_giorno(q))
    for r, g in (("SABATO 26", (26, 0)), ("mar 29 dic", (29, 12)), ("29/12", (29, 12)), ("29/12/2026", (29, 12)), ("Dom 27 dicembre 2026", (27, 12)), ("venerdì 1 gennaio", (1, 1)), ("Mar.", None), ("26", None), ("Marzo 26", None), ("Mario 26", None), ("2D", None)):
        visto = G._di_che_giorno(r)
        ver((visto and (visto[0], visto[1] or 0)) == g, f"che giorno dice «{r}»", visto)


    class Multisala(Cinema):
        P = {**Cinema.P, "/film": CATENA}
    r, volte = jack(Multisala(), FILM, APRE_CINE, *["Il sito ha la sezione Film: lì trovi tutta la programmazione."] * 9)
    ver("Il faro di Ferrarola: 22:10, 22:40, 23:50" in r["reply"] and "Salita al monte: 22:00, 00:05" in r["reply"] and "11:00" not in r["reply"], "richiesta intera: l'AI non li scrive mai, e Jack li dice col loro film", r["reply"])
    ORA = __import__("time").time()
    for testo in ("22:10", "2D", "a" * 300, "vuoi " * 60, "Sala 3", " ", "0" * 300, "ore 22:10 " * 30, "from 1 " * 40, "SABATO 26"):
        G.spettacoli([testo] * 3000), G.spettacoli([testo, "22:10"] * 1500)
    ver(__import__("time").time() - ORA < 4, "pagine enormi: mai fermo", round(__import__("time").time() - ORA, 2))

print("== «ho aperto la pagina» non dice niente; «È gratuita.», «Danno Avatar.» e «Sì, c'è.» sono corte e dicono tutto (29/12/2026)")
from app import pagina_del_dato as G  # noqa: E402
MENU = [("link", n) for n in ("Film", "Cinema", "Tariffe e abbonamenti", "Mostre", "Corsi", "Offerte", "Contatti", "Accedi", "Il faro di Ferrarola", "Salita al monte")]


def davanti(q):
    chi = ("browser", "PC1", "1")
    return {"sul_pc": True, "nomi_attivi": {"pc_browser_apri", "pc_browser_clicca", "pc_browser_leggi"}, "chiesto": q, "user_message": q, "modo": "auto", "fatti_pc": [], "browser_dove": {"1": "https://www.cineverdolini.test/"}, "elenco_davanti": chi, "elenchi_pc": {chi: dict(enumerate(MENU, 1))}}


F, O, M, C = "guidami a vedere che film danno stasera su cineverdolini.test", "vai su museoverdolini.test e dimmi gli orari di domani", "vai su museoverdolini.test e dimmi che mostre ci sono", "trovami un corso di inglese su museoverdolini.test"
SI = [(F, r) for r in ("Il sito ha la sezione Film: lì trovi tutta la programmazione.", "Sono nella sezione Film.", "Ho aperto la pagina.", "Gli orari dei film sono nella pagina Film.", "Ecco la pagina con la programmazione.", "Qui trovi tutti i film di stasera.", "La pagina mostra i film in programmazione oggi con gli orari.",
      "Ho aperto il sito cineverdolini.test: dalla sezione Film puoi vedere la programmazione.", "Il browser è aperto sulla pagina Film.", "Fatto! La pagina è aperta.", "I've opened the page.", "You can find all the movies in the Film section.", "Ora nella pagina ci sono i film di stasera con i relativi orari.", "Ho aperto **Film**: la pagina elenca tutta la programmazione di oggi.")]
SI += [(M, "Le mostre sono nella sezione Mostre."), (M, "Ho aperto la pagina Mostre."), (M, "Nella pagina ci sono tutte le mostre in corso con le date."), (C, "La pagina Corsi elenca i corsi disponibili."), (O, "Ho aperto la pagina con gli orari.")]
NO = [(F, r) for r in ("Stasera danno Il faro di Ferrarola e Salita al monte.", "Stasera non ci sono film.", "In quale città?", "Il cinema stasera è chiuso.", "- Il faro\n- Salita al monte", "Per vedere gli orari serve scegliere la città: dimmi quale.", "Il sito chiede di accedere.", "La sezione Film elenca dodici titoli, tra cui Il faro di Ferrarola.",
      "Non sono riuscito ad aprire la pagina.", "Stasera danno Avengers e Dune.", "Il faro di Ferrarola alle 21:15.", "Danno commedie e film d'animazione.")]
NO += [("fammi vedere il sito del museo", "Ho aperto la pagina."), ("apri museoverdolini.test", "Ho aperto la pagina."), ("apri la pagina Film di cineverdolini.test", "Sono nella sezione Film."), ("voglio che apri il sito del cinema", "Ho aperto il sito."), ("che pagine ha il sito?", "Film, Cinema, Mostre."),
       (M, "C'è una mostra su Verdolini."), (O, "Domani è aperto tutto il giorno, dalla mattina alla sera."), (C, "C'è il corso Inglese base, il lunedì."), ("portami alla pagina dei film", "Ecco la pagina.")]
N, T2, DIR, SE = "vai su museoverdolini.test e dimmi come funziona la navetta", "vai su museoverdolini.test e dimmi quanto costa la navetta", "vai su museoverdolini.test e dimmi chi e' il direttore", "vai su museoverdolini.test e dimmi se c'è il parcheggio"
NO2 = [(N, "È gratuita."), (N, "Gratuita."), (N, "La navetta è gratuita."), (N, "La navetta passa spesso."), (N, "È gratuita, lo dice il sito."), (F, "Stasera danno Avatar."), (F, "Avatar."), (F, "Danno Oppenheimer."), (F, "Il film di stasera è Dune."), (F, "Nella programmazione di stasera c'è Avatar."), (F, "Sul sito c'è Avatar."),
       (DIR, "Il direttore è Verdolini."), (DIR, "Verdolini."), (DIR, "Si chiama Verdolini."), (M, "C'è Picasso."), (M, "La mostra su Picasso."), (SE, "Sì."), (SE, "Sì, c'è."), (SE, "Sì, il parcheggio c'è."), (SE, "Sì, ci sono."), (SE, "Certo, c'è."), ("vai su museoverdolini.test e dimmi dove si trova", "In centro."), ("vai su museoverdolini.test e dimmi dove si trova", "A Bologna."),
       ("go to museum.test and tell me if there is parking", "Yes, there is."), (N, "Si prende davanti alla stazione."), (T2, "È inclusa."), (T2, "È compresa nel biglietto.")]
SI2 = [(N, "Ho aperto la pagina."), (N, "Ecco."), (N, "Fatto."), (F, "Ecco qui."), (F, "La pagina è pronta."), (F, "Sono sul sito di Cineverdolini."), (F, "Sono sul sito ufficiale di Cineverdolini, nella sezione Film."), (N, "La trovi nella pagina Contatti."), (F, "Ho aperto la pagina richiesta."), (F, "Sì, trovi tutto nella sezione Film."), (F, "Tutto è riportato nella pagina."), (F, "La programmazione è visibile nella pagina aperta."), (DIR, "Il direttore è indicato nella pagina Contatti.")]
for casi, vuota in ((SI + SI2, True), (NO + NO2, False)):
    for q, risposta in casi:
        ver(bool(G._vuota(davanti(q), risposta)) == vuota, f"{'non dice niente' if vuota else 'dice quello che voleva'}: «{q[:50]}» → «{risposta[:80]}»")
_T = __import__("time").time()
for x in ("la pagina " * 1000, "a" * 9000, "film " * 80, "sezione Film " * 30, " " * 399, "«Film» " * 57):
    G._vuota(davanti(F + " " + x[:600]), x[:400]), G._vuota(davanti(F), x)
ver(__import__("time").time() - _T < 1, "testi enormi: mai fermo")


class Sosta(Museo):
    CASA, TIT = "https://www.sostaverdolini.test", "Sosta Verdolini"
    MENU = [("I parcheggi", "/p", ""), ("Come funziona", "/come", ""), ("Contatti", "/contatti", ""), ("Parcheggio Cometa", "/cometa", "")]
    P = {"/": ["Quattro parcheggi vicino all'aeroporto"], "/p": ["I parcheggi"], "/come": ["Prenoti, arrivi, parti"], "/contatti": ["Telefono 0832 555014"], "/cometa": ["Parcheggio Cometa", "Al giorno: 8,50 €. Navetta: gratuita."]}


r, volte = jack(Sosta(), "Su sostaverdolini.test dimmi come funziona la navetta del Parcheggio Cometa", [("pc_browser_apri", {"url": "https://www.sostaverdolini.test", "mano": 1})], [("pc_browser_clicca", {"mano": 1, "nome": "Parcheggio Cometa"})], "È gratuita.", "Ecco.")
ver(r["reply"].startswith("È gratuita") and not any(n == "browser_clicca" and "/p" == str(a) for n, a in FATTI), "richiesta intera: la risposta corta e giusta arriva com'e'", (r["reply"], FATTI))

# ---- un pulsante e' una frase corta e nota; un film puo' cominciare con le stesse parole (il revisore, 30/12/2026: «Vedi Napoli e poi muori» spariva dal programma, e le sue ore finivano sotto al film di sopra)
for riga in ("Vedi orari", "Vedi gli orari", "Prenota ora", "Prenota", "Info e biglietti", "Info & prenotazioni", "Acquista biglietti", "Scopri di più", "Scopri di piu'", "Guarda il trailer", "Leggi la scheda", "Vai al film", "Vai ai dettagli", "Buy tickets", "Book now", "See all showtimes", "Tutti gli orari", "Compra online"):
    ver(G._non_e_un_titolo(riga), f"un pulsante: «{riga}»")
for riga in ("Nessuno ci può giudicare", "Vedi Napoli e poi muori", "Book Club - Il capitolo finale", "See How They Run", "Guarda chi si rivede", "Scopri di più su di me", "Prenota il tuo sogno", "Orari di un amore", "Quel treno per Yuma (3:10 to Yuma)", "Vai e vivrai", "Leggi per me", "Compra il mio cuore",
             "Il faro spento", "Avengers: Doomsday", "La cassa del morto", "Info su un delitto"):
    ver(not G._non_e_un_titolo(riga), f"un film: «{riga}»")

# ---- 30/12/2026: chiede quanto costa la spedizione, e l'app metteva il prezzo delle scarpe
print("== il prezzo di quello che ha chiesto")


def pag(righe, tit="Negozio Verdolini", url="https://www.negozioverdolini.test/x"):
    return f"Browser di Jack, mano 1: «{tit}» ({url}). Usa questi numeri con pc_browser_clicca (mano 1):\n1. link: Contatti\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join(f"· {r}" for r in righe)


def stato(chiesto, *lette, **altro):
    chi = ("browser", "PC1", "1")
    return {"sul_pc": True, "nomi_attivi": {"pc_browser_apri", "pc_browser_clicca", "pc_browser_leggi"}, "chiesto": chiesto, "user_message": chiesto, "modo": "auto", "fatti_pc": [], "browser_dove": {"1": "https://www.negozioverdolini.test/x"}, "elenco_davanti": chi,
            "elenchi_pc": {chi: {1: ("link", "Contatti")}}, "letti_pc": list(lette), **{"pagina_del_dato": ("Pagina", 0), **altro}}


def righe_dette(s, risposta="Guarda nel sito."):
    fuori = D.dillo(s, risposta)
    return "" if fuori == risposta else " | ".join(x[2:] for x in fuori.split("\n") if x.startswith("- "))


from app import pagina_del_dato as D  # noqa: E402
SCARPE, MENU_, MUSEO_ = ["Scarpe rosse 49,90 €", "Scarpe blu 39,90 €"], ["Linguine alle vongole 14 €", "Frittura 16 €", "Tiramisù 5 €"], ["Intero 12 €", "Ridotto 8 €", "Audioguida 3 €"]
for chiesto, righe, voluto in (
        ("quanto costa la spedizione delle scarpe rosse su negozioverdolini.test?", SCARPE, ""), ("quanto costa la spedizione", SCARPE, ""), ("QUANTO COSTA LA SPEDIZIONE DELLE SCARPE ROSSE", SCARPE, ""), ("quanto mi costa farmi spedire le scarpe rosse", SCARPE, ""), ("dimmi le spese di spedizione", SCARPE, ""),
        ("how much is the shipping for the red shoes", SCARPE, ""), ("cuánto cuesta el envío de los zapatos rojos", SCARPE, ""), ("quanto viene la consegna a domicilio della frittura", MENU_, ""), ("quanto costa il parcheggio del museo", MUSEO_, ""),
        ("quanto costa la spedizione delle scarpe rosse", [*SCARPE, "Spedizione 5,90 €"], "Spedizione 5,90 €"), ("quanto costa la spedizione", [*SCARPE, "Spedizione", "5,90 €"], "Spedizione: 5,90 €"), ("quanto costa la spedizione", [*SCARPE, "Spedizione gratuita sopra i 60 €"], "Spedizione gratuita sopra i 60 €"),
        ("quanto costa la spedizione", ["Spedizione in 24 ore", *SCARPE], ""), ("quanto costa la spedizione", ["Scarpe rosse 49,90 € (spedizione in 24 ore)"], ""), ("quanto costa il parcheggio", [*MUSEO_, "Parcheggio", "Auto 6 €", "Camper", "12 €"], "Auto 6 € | Camper: 12 €"),
        ("quanto costa l'audioguida", MUSEO_, "Audioguida 3 €"), ("quanto costa il biglietto", MUSEO_, "Intero 12 € | Ridotto 8 €"), ("quanto costa il biglietto con l'audioguida", MUSEO_, "Intero 12 € | Ridotto 8 € | Audioguida 3 €"), ("quanto costa il biglietto", ["Spedizione 5 €"], ""),
        ("quanto costa una notte", ["Camera doppia con colazione 80 €", "Colazione 8 €"], "Camera doppia con colazione 80 €"), ("quanto costa la frittura", MENU_, "Frittura 16 €"), ("quanto costa la frittura e il tiramisù", MENU_, "Frittura 16 € | Tiramisù 5 €"), ("quanto costano le scarpe rosse", SCARPE, "Scarpe rosse 49,90 €"),
        ("quanto costa la pizza", MENU_, " | ".join(MENU_)), ("dimmi il prezzo", MENU_, " | ".join(MENU_)), ("quanto costa l'abbonamento annuale", ["Abbonamento mensile 39 €"], ""), ("quanto costa l'abbonamento annuale", ["Mensile 39 €", "Annuale 390 €"], "Annuale 390 €"),
        ("quanto costa l'abbonamento", ["Mensile 39 €", "Annuale 390 €"], "Mensile 39 € | Annuale 390 €"), ("quanto costa la camera singola", ["Camera doppia 80 €"], ""), ("quanto costa l'iscrizione al corso", ["Corso di inglese 200 €", "Iscrizione 20 €"], "Iscrizione 20 €"), ("quanto costa l'iscrizione al corso", ["Corso di inglese 200 €"], "Corso di inglese 200 €")):
    ver((detto := righe_dette(stato(chiesto, pag(righe)))) == voluto, f"«{chiesto}» -> {voluto or 'la risposta resta com e'}", detto)
for tit, url, chiesto, righe in (("Spedizioni - Verdolini", "https://www.negozioverdolini.test/spedizioni", "quanto costa la spedizione", ["Italia 5,90 €", "Estero 12 €"]), ("Tariffe", "https://www.sostaverdolini.test/tariffe", "quanto costa il parcheggio", ["1 giorno 12 €", "2 giorni 18 €"]),
                                 ("Tariffe", "https://www.verdolini.test/", "quanto costa spedire un pacco", ["Pacco fino a 2 kg 7 €", "Pacco fino a 5 kg 9 €"])):
    ver((detto := righe_dette(stato(chiesto, pag(righe, tit, url)))) == " | ".join(righe), f"li' si parla solo di quello: «{tit}» ({url})", detto)


class Scarpe(Museo):
    CASA, TIT = "https://www.negozioverdolini.test", "Negozio Verdolini"
    MENU = [("Chi siamo", "/chi", ""), ("Contatti", "/contatti", "")]
    P = {"/": SCARPE, "/chi": ["Siamo qui dal 1990"], "/contatti": ["Via Roma 1, Lecce"]}


CARRELLO = "Il costo della spedizione si vede nel carrello: clicca su «Aggiungi al carrello»."
r, volte = jack(Scarpe(), "quanto costa la spedizione delle scarpe rosse su negozioverdolini.test?", [("pc_browser_apri", {"url": "https://www.negozioverdolini.test", "mano": 1})], *[CARRELLO] * 9)
ver("49,90" not in r["reply"] and "carrello" in r["reply"], "richiesta intera: la spedizione non e' il prezzo delle scarpe", r["reply"])

print("== «li trovi li'», e li' non ci sono")
for che, chiesto, risposta, pagina, cambia in (("il parcheggio nella pagina dei biglietti", "quanto costa il parcheggio", "I prezzi li trovi nella pagina Biglietti.", pag(MUSEO_), True), ("nessun prezzo", "quanto costa il biglietto", "Il prezzo lo trovi nella pagina «Biglietti».", pag(["Benvenuti"]), True),
                                               ("quella pagina e' tagliata", "quanto costa il biglietto", "Il prezzo lo trovi nella pagina «Biglietti».", pag(["Benvenuti", "e altre righe…"]), False), ("nomina un'altra pagina", "quanto costa il biglietto", "Il prezzo lo trovi nella pagina «Tariffe».", pag(["Benvenuti"]), False),
                                               ("dice gia' che non c'e'", "quanto costa il biglietto", "Nella pagina «Biglietti» il prezzo non è indicato.", pag(["Benvenuti"]), False), ("dice anche altro", "quanto costa il biglietto", "Il prezzo lo trovi nella pagina «Biglietti». Il museo è chiuso per lavori fino a marzo.", pag(["Benvenuti"]), False)):
    detto = D.dillo(stato(chiesto, pagina, pagina_del_dato=("Biglietti", 0)), risposta)
    ver(detto == ("Ho guardato nella pagina «Biglietti», ma quello che cerchi lì non c'è scritto." if cambia else risposta), che, detto)

# ---- 30/12/2026: «1. … 2. … 3. …» insieme: la spunta c'era, il dato no, e l'app l'aveva gia' letto
print("== a tappe, ognuna col suo dato")


def pigra(frasi):
    """Un'AI che apre il sito, e poi a ogni tappa dice solo dove sta la cosa."""
    def ai(messaggi, strumenti):
        nota = next((str(m["content"]) for m in reversed(messaggi) if m.get("role") == "user" and "[Nota dell'app: tappe." in str(m["content"])), "")
        if not strumenti:
            return "Ho guardato."
        if not any("museoverdolini.test" in str(m.get("content")) for m in messaggi if m.get("role") == "tool"):
            return APRE
        return next((frase for parola, frase in frasi.items() if parola in nota.split("[Nota dell'app")[0]), "Fatto.")
    return ai


SITO = {"parcheggio": "Il parcheggio lo trovi nella pagina Biglietti.", "orari": "Gli orari sono nella sezione Orari del sito.", "costa": "I prezzi li trovi nella pagina Biglietti.", "telefono": "Il numero lo trovi nella pagina Contatti."}
r, volte = jack(Museo(), "1. apri museoverdolini.test e dimmi gli orari\n2. dimmi quanto costa il biglietto\n3. dimmi il numero di telefono del museo", pigra(SITO))
ver(all(x in r["reply"] for x in ("10:00 alle 18:00", "12 €", "0832 555014")) and "li trovi" not in r["reply"] and r["reply"].count("✓") == 3, "tre domande in fila: tre risposte", r["reply"])
r, volte = jack(Museo(), "1. apri museoverdolini.test e dimmi quanto costa il biglietto\n2. dimmi quanto costa il parcheggio\n3. dimmi gli orari", pigra(SITO))
ver(r["reply"].count("12 €") == 1 and "✗ Ho guardato nella pagina «Biglietti»" in r["reply"] and "10:00 alle 18:00" in r["reply"], "il prezzo del biglietto non passa per quello del parcheggio, e non lo manda dove non c'e'", r["reply"])
r, volte = jack(Museo(), "vai su museoverdolini.test e dimmi gli orari, poi dimmi quanto costa il biglietto, e infine dimmi il numero di telefono", APRE, *["Gli orari sono nella sezione Orari del sito."] * 3, *["I prezzi li trovi nella pagina Biglietti."] * 9)
ver(all(x in r["reply"] for x in ("10:00 alle 18:00", "12 €", "0832 555014")) and r["reply"].index("18:00") < r["reply"].index("12 €") < r["reply"].index("0832"), "tre cose in una frase sola: si dicono tutte, nell'ordine in cui le ha chieste", r["reply"])
A_TAPPE = {"tappe": {"tutte": [{"fai": "a"}, {"fai": "b"}, {"fai": "c"}], "ora": 2}, "richiesta_intera": "quanto costa la frittura, e quanto costa l'ingresso alla piscina"}
altrove, qui = pag(["Frittura 16 €"], "Trattoria", "https://www.trattoriaverdolini.test/menu"), pag(["Ingresso 7 €"], "Piscina")
ver(righe_dette(stato("quanto costa l'ingresso alla piscina", altrove, letti_prima=[altrove], **A_TAPPE)) == "", "il prezzo letto in un'altra tappa, in un altro sito, qui non vale")
ver(righe_dette(stato("quanto costa l'ingresso alla piscina", altrove, qui, letti_prima=[altrove, qui], **A_TAPPE)) == "Ingresso 7 €", "quello dello stesso sito, che ha ancora davanti, si'")
ver(righe_dette(stato("rinomina le foto per data", qui, **A_TAPPE), "Fatto, le ho rinominate.") == "", "una tappa che non chiede un dato non ne riceve uno")
# Le AI finiscono a meta', dopo aver solo guardato: «Ho gia' fatto una parte… Controlla a che punto e'», e non c'era niente da controllare (30/12/2026).


def cade(_messaggi, _strumenti):
    raise R.AIRouterError("Tutte le AI gratuite hanno finito le richieste di oggi. Riprova fra qualche ora.")


SULLA_PAGINA = [("pc_browser_clicca", {"nome": "Biglietti", "mano": 1})]
for che, chiesto, mosse, c_e, non_c_e in (
        ("il prezzo era gia' letto", PREZZO, (APRE, SULLA_PAGINA), "12 €", "Controlla"), ("ha aperto solo la prima pagina", PREZZO, (APRE,), "Ho aperto museoverdolini.test, ma mi sono dovuto fermare prima di trovare quello che cercavi", "Controlla"),
        ("voleva prenotare, e non e' partito niente", "vai su museoverdolini.test e prenotami due posti per domani", (APRE,), "non ho ancora mandato né cambiato niente", "Controlla")):
    r, volte = jack(Museo(), chiesto, *mosse, cade)
    ver(c_e in r["reply"] and non_c_e not in r["reply"] and "pc_browser" not in r["reply"], f"le AI finiscono a meta': {che}", r["reply"])
from types import SimpleNamespace  # noqa: E402

A, C, S = "pc_browser_apri", "pc_browser_clicca", "pc_browser_scrivi"
QUI, LA = "Browser di Jack, mano 1: «Museo Verdolini» (https://www.museoverdolini.test/). Usa questi numeri", "Browser di Jack, mano 1: «Biglietti» (https://www.museoverdolini.test/biglietti). Usa questi numeri"
for che, chiesto, fatti, altro, guardato in (
        ("ha aperto e cambiato pagina", PREZZO, ((A, '{"url": "https://www.museoverdolini.test"}', QUI), (C, '{"nome": "Biglietti"}', LA)), {}, True), ("«Compra i biglietti» apre la pagina dei prezzi", PREZZO, ((A, "{}", QUI), (C, '{"nome": "Compra i biglietti"}', LA)), {}, True),
        ("ha premuto «Invia»", "manda il modulo dei contatti su museoverdolini.test", ((A, "{}", QUI), (C, '{"nome": "Invia"}', "MANDATO. " + QUI)), {}, False), ("ha premuto «Elimina»", "togli la prenotazione su museoverdolini.test", ((A, "{}", QUI), (C, '{"nome": "Elimina"}', QUI)), {}, False),
        ("ha premuto «Segui»", "guarda la pagina di museoverdolini.test", ((A, "{}", QUI), (C, '{"nome": "Segui"}', QUI)), {}, False), ("ha premuto qualcosa, e non si sa che cosa", "prenotami due posti su museoverdolini.test", ((A, "{}", QUI), (C, '{"numero": 4}', LA)), {}, False),
        ("«Prenota» confermato dall'utente, e partito", PREZZO, ((A, "{}", QUI), (C, '{"nome": "Prenota"}', "MANDATO (l'utente l'aveva confermato). " + LA)), {}, False),
        ("ha scritto in un modulo", "compila il modulo su museoverdolini.test", ((A, "{}", QUI), (S, '{"nome": "Nome", "testo": "Ugo"}', QUI)), {}, False), ("il sito aveva risposto", PREZZO, ((A, "{}", QUI), (C, '{"nome": "Biglietti"}', "PREMUTO «Biglietti»: " + LA)), {}, False),
        ("un modulo e' gia' partito", PREZZO, ((A, "{}", QUI),), {"moduli_spediti": [{"sito": "x"}]}, False), ("nelle tappe di prima puo' aver mandato qualcosa", PREZZO, ((A, "{}", QUI),), {"tappe": {"tutte": [], "ora": 0}}, False),
        ("sessanta gesti: i piu' vecchi non ci sono piu'", PREZZO, ((A, "{}", QUI),) * 60, {}, False), ("un messaggio e' partito dal PC", PREZZO, ((A, "{}", QUI),), {"mandato_davvero": True}, False)):
    s = {"chiesto": chiesto, "user_message": chiesto, "sul_pc": True, "fatti_pc": list(fatti), "quaderno": SimpleNamespace(passi=[(f"{n}(x)", True, "") for n, _a, _e in fatti]), **altro}
    testo = R._fatto_ma_interrotto(s)
    ver(("Controlla a che punto" not in testo) == guardato and bool(testo), f"interrotto: {che}", testo)
esci()
