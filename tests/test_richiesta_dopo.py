"""La richiesta dopo, nella stessa chat: la pagina che Jack ha davanti resta com'era. «Sì, invialo» sotto a un modulo compilato riapriva il sito, e il modulo si svuotava; «grazie» faceva ripartire il lavoro; e una pagina che
l'utente ha chiuso non si riapriva (30/12/2026). In fondo, la prima: «guarda su quel sito», e l'AI rispondeva a memoria. L'AI e il sito sono finti."""
from richiesta_intera import FATTI, Sito, esci, jack, ver  # noqa: I001 - per prima: vuota le chiavi

u, j = (lambda t: {"role": "user", "content": t}), (lambda t: {"role": "assistant", "content": t})
aperture = lambda: [d for a, d in FATTI if a == "browser_apri"]  # noqa: E731
sul_sito = lambda: [f for f in FATTI if f[0].startswith("browser_")]  # noqa: E731


class Idraulico(Sito):
    """Un sito con un modulo. Come nella vita vera, ricaricando la pagina il modulo si svuota."""
    CASA, TIT = "https://www.idraulicofaro.test", "Idraulico Faro"
    CAMPI = ("Nome", "Telefono", "Messaggio")

    def __init__(self):
        super().__init__()
        self.scritti, self.mandati = {}, []

    def pagina(self):
        if self.dove == "/contatti":
            self.voci = [(c, "/contatti", "") for c in self.CAMPI] + [("Invia", "/contatti", "")]
            voci = [f"{i}. campo di testo: {c}" + (f" (contiene «{self.scritti[c]}»)" if c in self.scritti else "") for i, c in enumerate(self.CAMPI, 1)] + ["4. pulsante: Invia"]
            righe = ["Scrivici, ti richiamiamo noi"] if not self.mandati else ["Messaggio inviato: ti richiamiamo entro domani"]
        else:
            self.voci = [("Home", "/", ""), ("Contatti", "/contatti", "")]
            voci, righe = ["1. link: Home", "2. link: Contatti"], ["Pronto intervento a Trieste"]
        return (f"Browser di Jack, mano 1: «{self.TIT}» ({self.CASA}{self.dove}). Usa questi numeri con pc_browser_clicca (mano 1):\n" + "\n".join(voci)
                + "\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join("· " + r for r in righe))

    def fai(self, azione, a):
        if azione == "browser_apri":
            self.scritti = {}
        if azione == "browser_scrivi":
            n = int(a.get("numero") or 0) or next((i for i, c in enumerate(self.CAMPI, 1) if c == a.get("nome")), 0)
            if self.dove == "/contatti" and n:
                self.scritti[self.CAMPI[n - 1]] = str(a.get("testo") or "")
            FATTI.append((azione, self.dove))
            return self.pagina()
        if azione == "browser_clicca" and self.dove == "/contatti" and (str(a.get("numero")) == "4" or a.get("nome") == "Invia"):
            self.mandati += [dict(self.scritti)] if set(self.scritti) == set(self.CAMPI) else []
            FATTI.append((azione, self.dove))
            return self.pagina()
        return super().fai(azione, a)


# ---- 1. il modulo compilato e fatto rileggere, poi «sì, invialo»: si manda quello, dalla pagina com'e'
Q1 = "vai su idraulicofaro.test e compila il modulo dei contatti: sono Ugo Verdolini, 333 0000000, perde il rubinetto della cucina. Prima di mandarlo fammelo rileggere"
R1 = "Ho compilato il modulo: Nome «Ugo Verdolini», Telefono «333 0000000», Messaggio «Perde il rubinetto della cucina». Va bene? Lo invio?"


def manda(messages, _tools):
    viste = [str(m["content"]) for m in messages if m.get("role") == "tool"]
    if any("Messaggio inviato" in v for v in viste):
        return "Fatto: il messaggio è partito, ti richiamano entro domani."
    if viste and ": Invia" in viste[-1] and "Ugo Verdolini" in viste[-1]:
        return [("pc_browser_clicca", {"numero": 4, "nome": "Invia"})]
    return [("pc_browser_elementi", {})] if not any("pc_browser_elementi" in str(m) for m in messages) else "Il modulo non c'è più."


for detto in ("sì, invialo", "si", "ok invia pure", "va bene mandalo", "SI INVIA"):
    s = Idraulico()
    jack(s, Q1, [("pc_browser_apri", {"cosa": "idraulicofaro.test"})], R1)
    s.dove, s.scritti = "/contatti", {"Nome": "Ugo Verdolini", "Telefono": "333 0000000", "Messaggio": "Perde il rubinetto della cucina"}
    r, _v = jack(s, detto, manda, prima=(u(Q1), j(R1)), stessa_chat=True)
    ver(not aperture() and len(s.mandati) == 1 and "partito" in r["reply"], f"«{detto}»: il modulo compilato si manda, e la pagina non si riapre", (aperture(), s.mandati, r["reply"]))


# ---- 2. «grazie», «no, lascia stare»: e' finita, non si guarda e non si apre niente
class Museo(Sito):
    CASA, TIT = "https://www.museodelfaro.test", "Museo del Faro"
    MENU = [("Prezzi", "/prezzi", ""), ("Visita", "/visita", "")]
    chiuso = False

    def pagine(self):
        return {"/": (self.TIT, self.MENU, ["Il museo dentro al faro"]), "/prezzi": ("Prezzi", self.MENU, ["Intero 8,00 €", "Ridotto 5,00 €"]), "/visita": ("Visita", self.MENU, ["Aperto dal martedì alla domenica, 10:00-18:00"])}

    def fai(self, azione, a):
        if azione == "browser_apri":
            self.chiuso = False
        if self.chiuso:
            FATTI.append((azione, "chiusa"))
            return "Errore: La finestra della mano 1 non è aperta (o l'utente l'ha chiusa): aprila con pc_browser_apri."
        return super().fai(azione, a)


APRI, APERTO, NIENTE = "apri museodelfaro.test", "Ho aperto il sito del Museo del Faro. Vuoi che guardi i prezzi?", "Ho aperto il sito del Museo del Faro."
for ultima, detto, risposta in ((APERTO, "grazie", "Prego!"), (APERTO, "grazie", "Va bene, a presto!"), (APERTO, "Grazie mille Jack", "Prego!"), (APERTO, "GRAZIE", "Di niente!"), (APERTO, "no, lascia stare", "Va bene."), (APERTO, "no grazie", "Va bene."), (APERTO, "thanks", "You're welcome!"),
                                (APERTO, "gracias", "¡De nada!"), (NIENTE, "ok grazie ciao", "Ciao!"), (NIENTE, "perfetto", "Bene!"), (NIENTE, "grazie", "Prego!")):
    s = Museo()
    jack(s, APRI, [("pc_browser_apri", {"cosa": "museodelfaro.test"})], ultima)
    r, v = jack(s, detto, risposta, prima=(u(APRI), j(ultima)), stessa_chat=True)
    ver(not sul_sito() and r["reply"] == risposta and len(v) == 1, f"«{detto}», sotto a «{ultima[-28:]}»: non si tocca il sito, e la risposta resta quella", (sul_sito(), r["reply"], len(v)))

# ---- 3. l'utente ha chiuso la pagina: il sito si riapre
for detto in ("sì, guarda i prezzi", "si guardali", "e il ridotto quanto costa?"):
    s = Museo()
    jack(s, APRI, [("pc_browser_apri", {"cosa": "museodelfaro.test"})], APERTO)
    s.chiuso = True
    jack(s, detto, "I prezzi li trovi sul sito.", prima=(u(APRI), j(APERTO)), stessa_chat=True)
    ver(aperture() and sul_sito()[0][1] == "chiusa", f"«{detto}», e la pagina e' stata chiusa: si riapre", sul_sito()[:6])
    s = Museo()
    jack(s, APRI, [("pc_browser_apri", {"cosa": "museodelfaro.test"})], APERTO)
    jack(s, detto, "I prezzi li trovi sul sito.", prima=(u(APRI), j(APERTO)), stessa_chat=True)
    ver(not aperture() and sul_sito(), f"«{detto}», e la pagina e' ancora li': non si riapre", sul_sito()[:6])

# ---- 4. la domanda dopo, sullo stesso posto: si guarda nella pagina che c'e' gia'. L'app cercava sul web «che orari fa? quanto costa il biglietto…» senza dire il museo, e «gli orari li trovi nella sezione Visita» arrivava all'utente
Q4, R4, ORE = "quanto costa il biglietto intero su museodelfaro.test?", "Il biglietto intero costa 8,00 €.", "10:00-18:00"


def dopo(detto, *mosse):
    s = Museo()
    jack(s, Q4, [("pc_browser_apri", {"cosa": "museodelfaro.test"})], [("pc_browser_clicca", {"nome": "Prezzi"})], R4)
    s.dove = "/prezzi"
    return jack(s, detto, *mosse, prima=(u(Q4), j(R4)), stessa_chat=True)[0]["reply"]


for detto, ai in (("e che orari fa?", "Gli orari li trovi nella sezione «Visita»."), ("e che orari fa?", "Il museo è aperto tutti i giorni dalle 9:00 alle 19:00."), ("a che ora chiude", "Non ho trovato gli orari sul sito."), ("E GLI ORARI", "Gli orari sono nella pagina «Visita».")):
    reply = dopo(detto, lambda _m, _t, ai=ai: ai)   # lo ridice ogni volta
    ver(ORE in reply and "9:00" not in reply and "8,00" not in reply and not aperture() and ("browser_clicca", "/visita") in FATTI, f"«{detto}», e l'AI: «{ai[:44]}»: si apre «Visita» e si legge", (reply, sul_sito()))
reply = dopo("e che orari fa?", [("pc_browser_clicca", {"nome": "Visita"})], "È aperto dal martedì alla domenica, 10:00-18:00.")
ver(reply == "È aperto dal martedì alla domenica, 10:00-18:00.", "ha risposto lei: il listino di prima non si riattacca in fondo", reply)
reply = dopo("c'è un parcheggio?", lambda _m, _t: "Sul sito non c'è scritto niente sul parcheggio.")
ver(reply == "Sul sito non c'è scritto niente sul parcheggio.", "«c'è un parcheggio?»: il listino dei prezzi non prende il posto della risposta", reply)


# ---- 5. «come si risolve…? guarda su forumfaro.test»: il sito lo apre l'app, e quello che rispondeva l'AI a memoria («una sonda rotta») passava. Si apre la discussione, e si dice quello che c'e' scritto
class Forum(Sito):
    CASA, TIT = "https://www.forumfaro.test", "Forum del Faro"
    MENU = [("Caldaie", "/caldaie", ""), ("Giardino", "/giardino", "")]

    def pagine(self):
        return {"/": (self.TIT, self.MENU, ["Il forum del fai da te"]), "/caldaie": ("Caldaie - Forum del Faro", [*self.MENU, ("Errore E04 come si risolve?", "/e04", ""), ("Perdita dal rubinetto", "/perde", "")], ["2 discussioni"]),
                "/e04": ("Errore E04 come si risolve? - Forum del Faro", self.MENU, ["Gigi: la mia caldaia dà errore E04", "Marta: manca acqua, riportala a 1,5 bar col rubinetto sotto", "Gigi: risolto, grazie!"]), "/giardino": ("Giardino", self.MENU, ["0 discussioni"])}


INVENTATA, SUL_FORUM = "L'errore E04 indica una sonda rotta: va cambiata dal tecnico.", "Manca acqua: riportala a 1,5 bar col rubinetto che sta sotto."
for chiede, ai in (("come si risolve l'errore E04 della caldaia? guarda su forumfaro.test", INVENTATA), ("vai su forumfaro.test e dimmi come si risolve l'errore E04 della caldaia", INVENTATA), ("la caldaia mi dà errore e04 come lo risolvo guarda su forumfaro.test", INVENTATA),
                   ("come si risolve l'errore E04 della caldaia? guarda su forumfaro.test", "La soluzione la trovi nella sezione «Caldaie».")):
    r, _v = jack(Forum(), chiede, lambda _m, _t, ai=ai: ai)
    ver("1,5 bar" in r["reply"] and ai not in r["reply"], f"«{chiede[:46]}…», e l'AI: «{ai[:36]}…»: dice quello che c'e' scritto nella discussione", (r["reply"], sul_sito()))
r, _v = jack(Forum(), "come si risolve l'errore E04 della caldaia? guarda su forumfaro.test", lambda m, _t: SUL_FORUM if "1,5 bar" in str(m) else INVENTATA)
ver(r["reply"] == SUL_FORUM, "aperta la discussione risponde lei, con le sue parole: resta la sua", r["reply"])
for chiede, ai in (("come si pota l'ulivo? guarda su forumfaro.test", "L'ulivo si pota a fine inverno, togliendo i rami secchi e quelli che crescono verso l'interno."), ("che discussioni ci sono nel forum? guarda su forumfaro.test", "Nel forum del fai da te ci sono le sezioni Caldaie e Giardino.")):
    r, _v = jack(Forum(), chiede, lambda _m, _t, ai=ai: ai)
    ver(r["reply"] == ai and len(sul_sito()) == 1, f"«{chiede[:40]}…»: nessuna pagina ne parla, o l'ha letto li': la risposta resta quella", (r["reply"], sul_sito()))


# ---- 6. i prezzi stanno dietro al collegamento «Compra i biglietti»: aprirlo non compra niente, e lo apre Jack. Un pulsante, «Acquista ora», o una pagina dove si sta gia' pagando, no
class Biglietteria(Museo):
    MENU = [("Il museo", "/", ""), ("Visita", "/visita", ""), ("Compra i biglietti", "/prezzi", "")]


class DaPagare(Biglietteria):
    TIT = "Riepilogo ordine"


class AcquistaOra(Museo):
    MENU = [("Il museo", "/", ""), ("Visita", "/visita", ""), ("Acquista ora", "/prezzi", "")]


class UnPulsante(Biglietteria):
    def pagina(self):
        return super().pagina().replace("link: Compra i biglietti", "pulsante: Compra i biglietti")


GUARDA, INTERO = "guarda quanto costa il biglietto su museodelfaro.test", "Il biglietto intero costa 8,00 €."
letto = lambda ai: lambda m, _t: INTERO if "Intero 8,00" in str(m) else ai  # noqa: E731
for ai in ("I prezzi li trovi cliccando su «Compra i biglietti».", "I prezzi sono nella pagina dei biglietti.", "Per vedere i prezzi devi cliccare su Compra i biglietti.", "Vuoi che apra «Compra i biglietti» per vedere i prezzi?", "Il biglietto intero costa 12 €.", "Non ho trovato i prezzi sul sito."):
    r, _v = jack(Biglietteria(), GUARDA, letto(ai))
    ver(r["reply"] == INTERO and ("browser_clicca", "/prezzi") in FATTI, f"«{ai}»: la pagina la apre Jack, e il prezzo e' quello", (r["reply"], sul_sito()))
for ai in ("Il biglietto intero costa 12 €.", "Non ho trovato i prezzi sul sito.", "I prezzi sono nella pagina dei biglietti."):   # insiste: valgono le righe del sito, non la risposta sbagliata
    r, _v = jack(Biglietteria(), GUARDA, lambda m, _t, ai=ai: ai)
    ver("Intero 8,00" in r["reply"] and ai not in r["reply"], f"«{ai}», ridetto fino in fondo: l'utente legge i prezzi del sito", r["reply"])
r, _v = jack(Biglietteria(), "quanto costa il biglietto per i cani? guarda su museodelfaro.test", lambda _m, _t: "Non ho trovato un prezzo per i cani.")
ver(r["reply"].startswith("Non ho trovato un prezzo per i cani.") and "Intero 8,00" in r["reply"], "«non ho trovato un prezzo per i cani», ed e' vero: resta scritto, coi prezzi che ci sono", r["reply"])
for detto, fine in (("quanto spendiamo in due al museo? guarda su museodelfaro.test", "In due spendete 16,00 €."), ("quanto spendiamo in due al museo? guarda su museodelfaro.test", "Per due adulti il conto finale arriva a 16,00 €, senza nessuno sconto particolare.")):   # la somma giusta non e' un prezzo inventato
    r, _v = jack(Biglietteria(), detto, lambda m, _t, fine=fine: fine if "Intero 8,00" in str(m) else "I prezzi sono nella pagina dei biglietti.")
    ver(r["reply"] == fine and ("browser_clicca", "/prezzi") in FATTI and ("browser_clicca", "/") not in FATTI, f"«{detto}»: {fine}", (r["reply"], sul_sito()))
r, _v = jack(Biglietteria(), "dove trovo i prezzi su museodelfaro.test?", "I prezzi sono nella pagina dei biglietti.")
ver(r["reply"] == "I prezzi sono nella pagina dei biglietti.", "ha chiesto dove: e' gia' la risposta", (r["reply"], sul_sito()))
for sito, nome in ((UnPulsante, "Compra i biglietti"), (AcquistaOra, "Acquista ora"), (DaPagare, "Compra i biglietti")):
    r, _v = jack(sito(), GUARDA, letto(f"I prezzi li trovi cliccando su «{nome}»."))
    ver(("browser_clicca", "/prezzi") not in FATTI, f"{sito.__name__}, «{nome}»: non lo preme l'app", (r["reply"], sul_sito()))


# ---- 7. «scrivi all'idraulico su idraulicofaro.test: …»: si va sul sito, si scrive nel suo modulo, e prima di mandarlo si chiede
def scrive_li(messages, _tools):
    viste = "\n".join(str(m["content"]) for m in messages if m.get("role") == "tool")
    if "Messaggio inviato" in viste:
        return "Ho scritto all'idraulico dal suo sito: «Perde il rubinetto»."
    if "Invia" not in viste:
        return [("pc_browser_clicca", {"numero": 2, "nome": "Contatti"})]
    if not any(a == "browser_scrivi" for a, _d in FATTI):
        return [("pc_browser_scrivi", {"numero": n, "nome": c, "testo": t}) for n, c, t in ((1, "Nome", "Ugo Verdolini"), (2, "Telefono", "333 0000000"), (3, "Messaggio", "Perde il rubinetto"))]
    return [("pc_browser_clicca", {"numero": 4, "nome": "Invia"})]


for detto in ("scrivi all'idraulico su idraulicofaro.test: sono Ugo Verdolini, 333 0000000, perde il rubinetto", "su idraulicofaro.test scrivi all'idraulico che sono Ugo Verdolini, 333 0000000, e perde il rubinetto"):
    s = Idraulico()
    r, _v = jack(s, detto, scrive_li)
    ver(len(aperture()) == 1 and [m.get("Messaggio") for m in s.mandati] == ["Perde il rubinetto"] and "dal suo sito" in r["reply"], f"«{detto}»: il messaggio parte dal sito", (aperture(), s.mandati, r["reply"], FATTI))
r, _v = jack(Idraulico(), "scrivi all'idraulico su idraulicofaro.test: perde il rubinetto", "Ecco.", "Ecco.", "Ecco.")
ver(len(aperture()) == 1, "l'AI risponde a vuoto: il sito lo apre Jack", (aperture(), r["reply"]))

esci()
