"""Un gesto che non serve non si rifa' all'infinito (30/12/2026).

Su ucicinemas.it, con un'AI vera, la ricerca del sito apriva un riquadro vuoto: Jack ha scritto «milano» in quella casella una ventina di volte, cinque minuti in tutto, e alla fine ha detto che i cinema di Milano non c'erano.
Il menu «Cinema» era li' sotto. Adesso al secondo gesto rifiutato di fila il passo dopo lo fa l'app: la voce che somiglia alla richiesta, o la pagina iniziale del sito, che chiude il riquadro.
"""
import richiesta_intera as R
from richiesta_intera import FATTI, Sito, esci, jack, ver, visti

from app import al_posto_suo, fino_ai_risultati as fino, giri_a_vuoto as giri, non_trovato

CHIEDE = "guidami a vedere i film in inglese su verdolinicinemas.test e dimmi quali danno a Milano"
APRE = [("pc_browser_apri", {"url": "https://www.verdolinicinemas.test/", "mano": 1})]


class Muto(Sito):
    """Un sito di cinema con la ricerca che non risponde: scrivere apre un riquadro sopra alla pagina, e dentro non arriva niente."""
    CASA, TIT = "https://www.verdolinicinemas.test", "Verdolini Cinemas"
    CASELLA = "Cerca cinema, film, città"
    IN_CASA = ["link: Verdolini Cinemas, vai alla home", "link: Cinema", "pulsante: Film (chiuso)", "pulsante: Offerte (chiuso)", "pulsante: Apri la ricerca", "pulsante: Cookies Settings", "link: Il faro spento in 2D"]

    def __init__(self):
        super().__init__()
        self.riquadro, self.scritto = False, ""

    def voci_qui(self):
        if self.riquadro:
            return [f"campo di testo: {self.CASELLA} (contiene «{self.scritto}») [cursore qui]", "pulsante: Chiudi la ricerca", "pulsante: Cookies Settings", "link: Il faro spento in 2D"]
        if self.dove == "/cinema":
            return ["link: Verdolini Cinemas, vai alla home", "link: Verdolini Aurora | Milano", "link: Verdolini Centro | Lecce"]
        if self.dove == "/film":
            return ["link: Film in inglese", "link: Tutti i film", "link: Cinema"]
        return self.IN_CASA

    def scritte(self):
        return {"/cinema": ["SCEGLI IL TUO CINEMA", "Verdolini Aurora | Milano", "Verdolini Centro | Lecce"], "/film": ["Film in inglese", "Tutti i film"]}.get(self.dove, ["FILM IN EVIDENZA", "Il faro spento"])

    def pagina(self, controllo=""):
        dove = self.CASA + self.dove + (f"?q={self.scritto}" if self.riquadro else "")
        self.voci = [(v.partition(": ")[2].partition(" (")[0], "", "") for v in self.voci_qui()]
        return (f"Browser di Jack, mano 1: «{self.TIT}» ({dove}){controllo}. Usa questi numeri con pc_browser_clicca (mano 1):\n" + ("(Davanti c'e' «RISULTATI RICERCA»: qui sotto c'e' quello che si puo' toccare adesso.)\n" if self.riquadro else "")
                + "\n".join(f"{i}. {v}" for i, v in enumerate(self.voci_qui(), 1)) + "\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join("· " + r for r in (["RISULTATI RICERCA"] if self.riquadro else self.scritte())))

    def fai(self, azione, a):
        nome = str(a.get("nome") or "") or (self.voci[int(a["numero"]) - 1][0] if str(a.get("numero") or "").isdigit() and 0 < int(a["numero"]) <= len(self.voci) else "")
        FATTI.append((azione, nome or self.dove))
        if azione == "browser_apri":
            self.dove, self.riquadro = "/" + str(a.get("url") or "").split(".test")[-1].strip("/"), False
            return self.pagina()
        if azione == "browser_scrivi":
            if nome == "Apri la ricerca" and self.riquadro:
                return "Errore: NON CLICCATO: «Apri la ricerca» è coperto da «RISULTATI RICERCA». Chiudi o rispondi prima a quello."
            if nome not in ("Apri la ricerca", self.CASELLA) or nome == self.CASELLA and not self.riquadro:
                return f"Errore: Nella pagina non c'è «{nome}»: rileggi con pc_browser_elementi."
            nuovo, self.riquadro, self.scritto = not self.riquadro, True, str(a.get("testo"))
            return self.pagina(f" (CONTROLLO: il campo contiene «{self.scritto}»" + (f"; adesso sei su «{self.TIT}» ({self.CASA}/?q={self.scritto}); si e' aperto un riquadro davanti: «RISULTATI RICERCA»" if nuovo else "") + ".)")
        if azione == "browser_clicca":
            if nome not in [v[0] for v in self.voci]:
                return f"Errore: Nella pagina non c'è «{nome}»: rileggi con pc_browser_elementi."
            self.riquadro = False
            self.dove = {"Cinema": "/cinema", "Film": "/film"}.get(nome, "/")
            return self.pagina(" (CONTROLLO: si vede qualcosa di nuovo)")
        if azione == "browser_leggi":
            return f"Mano 1: «{self.TIT}» ({self.CASA}{self.dove}{f'?q={self.scritto}' if self.riquadro else ''}):\n" + "\n".join(["RISULTATI RICERCA"] if self.riquadro else self.scritte())
        return self.pagina()


def ultimo(messages):
    return next((str(m["content"]) for m in reversed(messages) if m.get("role") == "tool"), "")


SCRITTE = []


def cocciuta(messages, tools):
    """L'AI vera di quella sera: finche' puo', riscrive «milano» nella ricerca. Se non puo', cerca «Milano» nella pagina. Coi cinema davanti risponde."""
    davanti, nomi = ultimo(messages), {t["function"]["name"] for t in tools or ()}
    if not tools or "Aurora | Milano" in davanti:
        return "A Milano c'è il Verdolini Aurora."
    if "Film in inglese" in davanti:
        return [("pc_browser_clicca", {"nome": "Cinema", "mano": 1})]
    if "pc_browser_scrivi" not in nomi:
        return [("pc_browser_elementi", {"mano": 1, "cerca": "Milano"})]
    SCRITTE.append(1)
    casella = Muto.CASELLA if "RISULTATI RICERCA" in "\n".join(str(m["content"]) for m in messages if m.get("role") == "tool")[-3000:] and "Apri la ricerca" not in davanti else "Apri la ricerca"
    return [("pc_browser_scrivi", {"mano": 1, "nome": casella, "testo": "milano", "invio": True, "sostituisci": True})]


def sempre(messages, tools):
    """Peggio: riscrive anche quando lo strumento non glielo danno."""
    davanti = ultimo(messages)
    if not tools or "Aurora | Milano" in davanti:
        return "A Milano c'è il Verdolini Aurora."
    SCRITTE.append(1)
    return [("pc_browser_scrivi", {"mano": 1, "nome": Muto.CASELLA, "testo": "milano", "invio": True, "sostituisci": True})]


for chi, quante in ((cocciuta, 14), (sempre, 14)):
    SCRITTE.clear()
    r, volte = jack(Muto(), CHIEDE, APRE, [("pc_browser_scrivi", {"mano": 1, "nome": "Apri la ricerca", "testo": "milano", "invio": True})], chi)
    print("  ", chi.__name__, len(volte), "chiamate,", len(SCRITTE), "volte «milano»;", " ".join(f"{a[8:]}:{n[:22]}" for a, n in FATTI))
    ver(len(volte) <= quante, f"{chi.__name__}: non gira a vuoto ({len(volte)} chiamate)", len(volte))
    ver(any(a == "browser_clicca" and n in ("Cinema", "Film") for a, n in FATTI), f"{chi.__name__}: si arriva alle voci del sito", FATTI)

# ---- com'era davvero: a ogni ricerca cambia l'indirizzo («?q=Milano»), e nella pagina non arriva niente
class MutoDavvero(Muto):
    def fai(self, azione, a):
        if azione == "browser_scrivi" and str(a.get("nome")) in ("Apri la ricerca", self.CASELLA) and (self.riquadro or str(a.get("nome")) == "Apri la ricerca"):
            FATTI.append((azione, str(a.get("testo"))))
            uguale, nuovo = self.riquadro and self.scritto == str(a.get("testo")), not self.riquadro
            self.riquadro, self.scritto = True, str(a.get("testo"))
            return self.pagina(f" (CONTROLLO: il campo contiene «{self.scritto}»" + ("" if uguale else f"; adesso sei su «{self.TIT}» ({self.CASA}/?q={self.scritto})") + ("; si e' aperto un riquadro davanti: «RISULTATI RICERCA»" if nuovo else "")
                               + f". «{self.scritto}» si vede, come ti aspettavi.)")
        return super().fai(azione, a)


class Risponde(MutoDavvero):
    """Lo stesso sito, con la ricerca che funziona."""
    def voci_qui(self):
        voci = super().voci_qui()
        return [*voci[:3], "link: Verdolini Aurora | Milano", *voci[3:]] if self.riquadro and self.scritto.lower() == "milano" else voci

    def fai(self, azione, a):
        if azione == "browser_clicca" and "Aurora" in str(a.get("nome") or self.voci[int(a.get("numero") or 1) - 1][0]):
            self.riquadro, self.dove = False, "/cinema"
            FATTI.append((azione, "Verdolini Aurora"))
            return self.pagina()
        return super().fai(azione, a)


PAROLE = ["Milano", "in inglese", "originale", "versione originale", "V.O.", "v.o.", "milano", "Milano", "cinema Milano", "lingua originale"]


def prova_tutte(messages, tools):
    """L'AI vera del 30/12: una parola dopo l'altra, finche' la lasciano scrivere."""
    davanti, nomi = ultimo(messages), {t["function"]["name"] for t in tools or ()}
    if not tools or "Aurora | Milano" in davanti:
        return "A Milano c'è il Verdolini Aurora."
    if "Film in inglese" in davanti:
        return [("pc_browser_clicca", {"nome": "Cinema", "mano": 1})]
    if "pc_browser_scrivi" not in nomi:
        return [("pc_browser_leggi", {"mano": 1})]
    SCRITTE.append(1)
    return [("pc_browser_scrivi", {"mano": 1, "nome": "Apri la ricerca" if "Apri la ricerca" in davanti or "NON SCRITTO" in davanti else Muto.CASELLA, "testo": PAROLE[(len(SCRITTE) - 1) % len(PAROLE)], "invio": True, "sostituisci": True})]


def ubbidiente(messages, tools):
    """Legge quello che le dice l'app, e apre la voce."""
    davanti = ultimo(messages)
    if not tools or "Aurora | Milano" in davanti:
        return "A Milano c'è il Verdolini Aurora."
    if "non ha risposto" in davanti:
        NOTE.append(davanti)
        return [("pc_browser_clicca", {"nome": "Cinema", "mano": 1})]
    SCRITTE.append(1)
    return [("pc_browser_scrivi", {"mano": 1, "nome": "Apri la ricerca", "testo": "Milano", "invio": True})]


NOTE = []
for chi, quante, scritte in ((ubbidiente, 5, 1), (prova_tutte, 9, 3)):
    SCRITTE.clear()
    r, volte = jack(MutoDavvero(), CHIEDE, APRE, chi)
    print("  ", chi.__name__, len(volte), "chiamate,", len(SCRITTE), "ricerche;", " ".join(f"{a[8:]}:{n[:22]}" for a, n in FATTI))
    ver(len(volte) <= quante and len(SCRITTE) <= scritte, f"cambia solo l'indirizzo, {chi.__name__}: {len(SCRITTE)} ricerche in tutto, e si va avanti", (len(volte), len(SCRITTE)))
    ver("Aurora" in r["reply"] and any(n in ("Cinema", "Film") for a, n in FATTI if a == "browser_clicca"), f"{chi.__name__}: arriva ai cinema", (r["reply"], FATTI))
ver(NOTE and NOTE[0].startswith("(Dall'app: la ricerca di verdolinicinemas.test per «Milano» non ha risposto") and "«Cinema»" in NOTE[0] and "si vede, come ti aspettavi" not in NOTE[0] and "RISULTATI RICERCA" not in NOTE[0],
    "lo si dice alla prima, il riquadro e' chiuso e il menu si vede", NOTE[:1])
SCRITTE.clear()
r, volte = jack(Risponde(), CHIEDE, APRE, [("pc_browser_scrivi", {"mano": 1, "nome": "Apri la ricerca", "testo": "Milano", "invio": True})], lambda messages, tools: "A Milano c'è il Verdolini Aurora." if "«Verdolini Aurora»" not in str(FATTI) else "Ecco.")
ver(not any("non ha risposto" in x for x in visti(volte)) and any("Verdolini Aurora | Milano" in x and "RISULTATI RICERCA" in x for x in visti(volte)), "se la ricerca risponde non si dice niente, e il riquadro coi risultati resta aperto", visti(volte)[-1][:600])

# ---- pezzo per pezzo
def stato(chiesto=CHIEDE, voci=None, crude=None, url="https://www.verdolinicinemas.test/?q=milano", **altro):
    chi = ("browser", "p", "1")
    voci = voci or {1: ("campo di testo", Muto.CASELLA, "milano"), 2: ("pulsante", "Chiudi la ricerca", "")}
    return {"chiesto": chiesto, "user_message": chiesto, "nomi_attivi": "pc_browser_apri pc_browser_clicca pc_browser_scrivi pc_browser_leggi pc_browser_elementi", "sul_pc": True, "pc_id": "p", "elenco_davanti": chi, "elenchi_pc": {chi: voci},
            "righe_pc": {chi: crude or {}}, "dove_pc": {chi: url}, "browser_dove": {"1": "www.verdolinicinemas.test"}, "rifiutate": 2, **altro}


CASA = ("pc_browser_apri", {"url": "https://www.verdolinicinemas.test/", "mano": 1, "spiegazione": "Torno alla pagina iniziale"})
IN_CASA = {1: ("link", "Verdolini Cinemas, vai alla home", ""), 2: ("link", "Cinema", ""), 3: ("pulsante", "Film", ""), 4: ("pulsante", "Apri la ricerca", ""), 5: ("pulsante", "Acquista un film", "")}
CHIUSI = {3: "Film (chiuso)", 4: "Apri la ricerca", 5: "Acquista un film"}
fuori = al_posto_suo.fuori_dal_vicolo
st = stato()
ver(fuori(st) == CASA and st["rifiutate"] == 0 and "non serve" in st["nota_dopo"] and CHIEDE in st["nota_dopo"], "due gesti rifiutati di fila: si torna alla pagina iniziale, e all'AI si dice perche'", st.get("nota_dopo"))
ver(fuori(stato(rifiutate=1)) is None and fuori(stato(rifiutate=0)) is None, "uno solo: resta all'AI")
ver(fuori(stato(usciti_dal_vicolo=2)) is None, "due volte per richiesta, non di piu'")
ver(fuori(stato(moduli_a_meta={"1": {"a": 1}})) is None, "con un modulo riempito a meta' davanti non si va da nessuna parte")
ver(fuori(stato(elenco_davanti=("schermo", "p", ""))) is None, "sullo schermo del computer no")
ver(fuori(stato(url="")) is None, "se non si sa in che sito e', no")
ver(fuori(stato(voci=IN_CASA, crude=CHIUSI, url="https://www.verdolinicinemas.test/")) == ("pc_browser_clicca", {"mano": 1, "nome": "Film"}), "la voce che somiglia alla richiesta, anche in un menu chiuso; il nome del sito e «Acquista» no")
ver(fuori(stato("che cinema ci sono a Milano su verdolinicinemas.test?", IN_CASA, CHIUSI, "https://www.verdolinicinemas.test/")) == ("pc_browser_clicca", {"mano": 1, "nome": "Cinema"}), "e «Cinema» per chi chiede dei cinema")
ver(fuori(stato("quanto costa il parcheggio?", IN_CASA, CHIUSI, "https://www.verdolinicinemas.test/")) is None, "gia' nella pagina iniziale, e niente che somigli: resta all'AI")
ver(fuori(stato("quanto costa il parcheggio?", IN_CASA, CHIUSI, "https://www.verdolinicinemas.test/", fatti_pc=[("pc_browser_scrivi", "{}", "Browser di Jack, mano 1: «V» (https://x.test/). Usa…\n(Davanti c'e' «RISULTATI RICERCA»: qui sotto…")])) == CASA,
    "nella pagina iniziale con un riquadro davanti: si riapre, e il riquadro se ne va")
ver(fuori(stato(voci=IN_CASA, crude=CHIUSI, premuti={"film"}, url="https://www.verdolinicinemas.test/x")) == CASA, "una voce gia' aperta non si riapre")

st = stato(rifiutate=0)
giri.rifiutata(st, "pc_comando")
ver(st["rifiutate"] == 1 and not st.get("riposa") and not st.get("sempre_uguale"), "un comando ripetuto una volta: glielo si dice e basta")
giri.rifiutata(st, "pc_comando")
ver(st["riposa"] == "pc_comando" and st["sempre_uguale"] == 1, "la seconda di fila: riposa, e conta")
ver([t["function"]["name"] for t in giri.per_il_passo(st, [{"function": {"name": n}} for n in ("pc_comando", "pc_browser_clicca")])] == ["pc_browser_clicca"], "e nel passo dopo non c'e'")
giri.riuscita(st, False, "Mano 1: «V» (https://x.test/): …")
ver(st["rifiutate"] == 2, "rileggere la pagina non e' andare avanti")
giri.riuscita(st, True, "Errore: Nella pagina non c'è «Milano»")
ver(st["rifiutate"] == 2, "un clic non riuscito nemmeno")
giri.riuscita(st, True, "Browser di Jack, mano 1: …")
ver(st["rifiutate"] == 0, "un clic riuscito si': si ricomincia da capo")
for _ in range(6):
    giri.rifiutata(st, "pc_browser_scrivi", 1, subito=True)
ver(giri.basta(st), "se continua lo stesso, si chiude")
st = {}
giri.rifiutata(st, "pc_browser_scrivi", 0, subito=True)
ver(st["riposa"] == "pc_browser_scrivi" and st["rifiutate"] == 0 and "sempre_uguale" not in st, "quando i risultati li ha gia' davanti, la ricerca riposa e la pagina resta quella")

# la ricerca che non risponde: quelle parole, in quelle caselle, non si riscrivono
chiave = ("1", "www.verdolinicinemas.test", "cerca cinema, film, città".replace("à", "a"), "milano")
st = stato(voci=IN_CASA, crude=CHIUSI, scritti_a_vuoto={chiave: (2, "")}, caselle_a_vuoto={("verdolinicinemas.test", "milano"): {"cerca cinema, film, citta"}})
ver(fino.segna_muta(st, "verdolinicinemas.test") == "milano" and fino.segna_muta(stato(), "verdolinicinemas.test") == "", "l'app se ne ricorda, se era una ricerca")
scrivi = lambda nome, testo="Milano", **a: fino.fermo(st, "pc_browser_scrivi", {"mano": 1, "nome": nome, "testo": testo, "invio": True, **a})  # noqa: E731
no = scrivi("Apri la ricerca")
ver(no.startswith("NON SCRITTO: la ricerca di verdolinicinemas.test per «Milano» non risponde") and "«Cinema»" in no and "«Film»" in no and "ricerca»" not in no.partition("(")[2], "nell'icona della ricerca no, e si dice quali voci ci sono", no)
ver(st.pop("gesto_fermato") == ("pc_browser_scrivi", 2), "e il passo dopo lo fa l'app")
ver(scrivi(Muto.CASELLA).startswith("NON SCRITTO: la ricerca di"), "nella stessa casella nemmeno")
ver(scrivi("Apri la ricerca", "Lecce") == "", "altre parole si'")
st["elenchi_pc"][st["elenco_davanti"]] = {1: ("campo di testo", "Trova il tuo cinema", ""), 2: ("link", "Verdolini Aurora | Milano", "")}
ver(scrivi("Trova il tuo cinema") == "", "un'altra casella, in un'altra pagina: li' puo' rispondere")
st["browser_dove"]["1"] = "www.altrocinema.test"
ver(scrivi("Apri la ricerca") == "", "e in un altro sito pure")

# due parole diverse, e mai una risposta: non e' la parola
CASELLA = "cerca cinema, film, citta"
AURORA = {1: ("campo di testo", Muto.CASELLA, ""), 2: ("link", "Verdolini Arezzo | Arezzo", ""), 3: ("link", "Verdolini Bolzano | Bolzano", ""), 4: ("link", "Verdolini Aurora | Milano Milano XL 3D 2D", ""), 5: ("link", "Verdolini Centro | Lecce", "")}
st = stato(voci=AURORA, mute_nel_sito={("verdolinicinemas.test", CASELLA): ["in inglese", "V.O."]})
no = scrivi(Muto.CASELLA, "Milano")
ver(no.startswith("NON SCRITTO: la ricerca di verdolinicinemas.test non risponde, qualunque cosa ci scrivi") and "«V.O.»" in no, "la terza non si scrive, qualunque sia la parola", no)
ver(no.find("Aurora | Milano") < no.find("Arezzo") and no.find("Aurora | Milano") > 0, "e la prima voce che si legge e' quella con la parola cercata", no)
st = stato(voci=AURORA, mute_nel_sito={("verdolinicinemas.test", CASELLA): ["in inglese"]})
ver(scrivi(Muto.CASELLA, "Milano") == "", "dopo una si puo' ancora: magari quella parola non c'era")
st = stato(voci={1: ("campo di testo", "Trova il tuo cinema", "")}, mute_nel_sito={("verdolinicinemas.test", CASELLA): ["a", "b", "c"]})
ver(scrivi("Trova il tuo cinema") == "", "un'altra casella dello stesso sito resta libera")

# ---- l'indirizzo cambia: quando si puo' dire che la ricerca non ha risposto, e quando no
import asyncio  # noqa: E402

from app import elenco_visto  # noqa: E402

fino.ASPETTA_I_RISULTATI = (0, 0)
SITO = "https://www.verdolinimusei.test"
MENU = ["campo di testo: Cerca nel sito", "link: Orari", "link: Biglietti", "link: Dove siamo", "pulsante: Cookies Settings"]
RIGHE = ["Museo Verdolini", "Orari e biglietti", "Una collezione di 300 opere"]


def pagina(voci, righe, dove="/", titolo="Museo Verdolini", controllo="", davanti="", altri=0):
    return (f"Browser di Jack, mano 1: «{titolo}» ({SITO}{dove}){controllo}. Usa questi numeri con pc_browser_clicca (mano 1):\n" + (f"(Davanti c'e' «{davanti}»: qui sotto c'e' quello che si puo' toccare adesso.)\n" if davanti else "")
            + "\n".join(f"{i}. {v}" for i, v in enumerate(voci, 1)) + (f"\n… altri {altri}: pc_browser_elementi con «cerca» per trovarli." if altri else "") + "\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join("· " + r for r in righe)
            + "\n(Tutto il testo: pc_browser_leggi, anche con «cerca».)")


def cerca(risposte, testo="Caravaggio", leggi=None, st=None, casella="Cerca nel sito", prima=None):
    """Cerca «testo» nel sito: la prima di «risposte» e' quello che torna, le altre quello che si legge guardando di nuovo. (che cosa arriva all'AI, i gesti in piu' fatti dall'app, lo stato)"""
    st = st if st is not None else {"pc_id": "p", "letti_pc": [], "browser_dove": {"1": "www.verdolinimusei.test"}}
    gesti, resta = [], list(risposte)

    def segna(azione, gesto, esito):
        elenco_visto.segna(st, "p", azione, gesto, {"ok": not esito.startswith("Errore"), "testo": esito})
        return esito
    if not st["letti_pc"]:
        st["letti_pc"].append(segna("browser_apri", {"mano": 1}, prima or pagina(MENU, RIGHE)))

    async def usa(nome, gesto):
        gesti.append(nome)
        if nome == "pc_browser_leggi":
            return leggi or f"Mano 1: «Museo Verdolini» ({SITO}/?s={testo})\nIn tutta la pagina non c'è scritto «{testo}»."
        return segna(nome[3:], gesto, resta.pop(0) if len(resta) > 1 else resta[0])
    dice = lambda e: e.replace(").", f") (CONTROLLO: il campo contiene «{testo}»; adesso sei su «Museo Verdolini» ({SITO}/?s={testo}). «{testo}» si vede, come ti aspettavi.).", 1)  # noqa: E731
    a = {"mano": 1, "nome": casella, "testo": testo, "invio": True}
    esito = segna("browser_scrivi", a, dice(resta.pop(0) if len(resta) > 1 else resta[0]))
    detto = asyncio.run(fino.dopo(st, "pc_browser_scrivi", a, esito, usa))
    st["letti_pc"].append(detto)
    return detto, gesti, st


uguale = pagina(MENU, RIGHE, "/?s=Caravaggio")
detto, gesti, st = cerca([uguale])
ver(detto.startswith("(Dall'app: la ricerca di verdolinimusei.test per «Caravaggio» non ha risposto") and "«Orari»" in detto and "si vede, come ti aspettavi" not in detto, "la pagina e' rimasta quella: lo si dice, con le voci da aprire", detto)
ver(gesti == ["pc_browser_elementi", "pc_browser_elementi", "pc_browser_leggi"], "dopo aver guardato altre due volte, e letto tutta la pagina", gesti)
ver(st["ricerche_mute"] == {("verdolinimusei.test", "caravaggio"): {"cerca nel sito"}} and not st.get("ricerche_vive"), "e quelle parole li' non si riscrivono", st.get("ricerche_mute"))
trovato = pagina([*MENU, "link: Caravaggio, La cena"], [*RIGHE, "1 risultato"], "/?s=Caravaggio")
detto, gesti, st = cerca([trovato])
ver("Dall'app" not in detto and not gesti and st["ricerche_vive"] == {"verdolinimusei.test"}, "coi risultati non si dice e non si fa niente", (detto[:200], gesti))
detto, gesti, st = cerca([trovato], st=st)
ver("Dall'app" not in detto and not gesti, "la stessa ricerca, un'altra volta, da' le stesse voci: non e' muta", (detto[:200], gesti))
detto, gesti, st = cerca([uguale, uguale, trovato])
ver("Dall'app" not in detto and "La cena" in detto and gesti == ["pc_browser_elementi", "pc_browser_elementi"], "i risultati arrivano dopo un attimo: si leggono quelli", (detto[:200], gesti))
for che, righe in (("nessun risultato", ["Nessun risultato per «Caravaggio»"]), ("zero", ["0 risultati per Caravaggio"]), ("righe senza link", ["La cena, 1601, sala 4"])):
    detto, gesti, st = cerca([pagina(MENU, [*righe, *RIGHE], "/?s=Caravaggio")])
    ver("Dall'app" not in detto and not gesti, f"{che}: una risposta c'e'", detto[:300])
for titolo in ("Risultati per «Caravaggio»", "RISULTATI RICERCA", "Hai cercato: Caravaggio", "Search results for Caravaggio"):
    ver(cerca([pagina(MENU, [titolo, *RIGHE], "/?s=Caravaggio")])[0].startswith("(Dall'app: la ricerca di"), f"«{titolo}», e sotto niente: non ha risposto")
detto, gesti, st = cerca([pagina(MENU, RIGHE, "/?s=Caravaggio", altri=60)], prima=pagina(MENU, RIGHE, altri=40))
ver("Dall'app" not in detto and not gesti and not st.get("ricerche_vive"), "l'elenco e' tagliato: i risultati possono stare piu' in la', e non si dice niente", detto[:300])
detto, gesti, st = cerca([pagina(MENU, RIGHE, "/?s=Caravaggio", titolo="Caravaggio - Museo Verdolini")])
ver("Dall'app" not in detto and not gesti, "il titolo della pagina parla della cosa cercata: non si dice niente", detto[:300])
detto, gesti, st = cerca([uguale], leggi=f"Mano 1: «Museo Verdolini» ({SITO}/?s=Caravaggio), dove si parla di «Caravaggio» (una volta):\nSala 4\nCaravaggio, La cena, 1601")
ver("Dall'app" not in detto and "Caravaggio, La cena, 1601" in detto and not st.get("ricerche_mute"), "se ne parla in fondo alla pagina: l'AI lo legge", detto[-300:])
detto, gesti, st = cerca([uguale.replace("Caravaggio", "Lecce")], testo="Lecce", leggi=f"Mano 1: «Museo Verdolini» ({SITO}/?s=Lecce), dove si parla di «Lecce» (una volta):\nMuseo Verdolini S.r.l. via Roma 1, Lecce, P.IVA 01234567890, capitale sociale 10.000 euro")
ver(detto.startswith("(Dall'app: la ricerca di"), "la citta' della ditta, in fondo alla pagina, non e' un risultato", detto[:300])
detto, gesti, st = cerca([pagina(MENU, [*RIGHE, "Domenica l'ingresso e' gratis"], "/?s=Caravaggio")])
ver("Dall'app" not in detto and not st.get("ricerche_vive"), "una riga nuova che non c'entra: nel dubbio non si dice niente, e nemmeno che la ricerca funziona", detto[:300])
con = pagina(["campo di testo: Cerca nel sito (contiene «Caravaggio»)", "pulsante: Chiudi la ricerca"], ["RISULTATI RICERCA"], "/?s=Caravaggio", davanti="RISULTATI RICERCA")
detto, gesti, st = cerca([con, con, con, uguale])
ver(gesti[-1] == "pc_browser_clicca" and detto.startswith("(Dall'app: la ricerca di") and "«Orari»" in detto and "RISULTATI RICERCA" not in detto, "il riquadro vuoto si chiude, e dietro ci sono le voci", (gesti, detto[:400]))
detto, gesti, st = cerca(["Errore: la pagina non risponde"])
ver(detto.startswith("Errore") and not gesti, "un errore resta un errore", detto)
detto, gesti, st = cerca([uguale, "FERMATO: l'utente ha fermato Jack."])
ver(detto.startswith("FERMATO") and gesti == ["pc_browser_elementi"], "se l'utente ferma, ci si ferma", (detto, gesti))
detto, gesti, st = cerca([uguale], casella="Il tuo nome", prima=pagina(["campo di testo: Il tuo nome", *MENU[1:]], RIGHE))
ver("Dall'app" not in detto and not gesti, "non e' una casella di ricerca", (detto[:200], gesti))

# la pagina da rileggere e' quella che ha davanti, non tutto il sito
st = stato()
a = {"mano": 1, "nome": Muto.CASELLA, "testo": "milano"}
prima, uguale = fino.rileggi(st, "pc_browser_scrivi", a), fino.rileggi(st, "pc_browser_scrivi", a)
st["dove_pc"][st["elenco_davanti"]] = "https://www.verdolinicinemas.test/cinema"
ver(prima and uguale is None and fino.rileggi(st, "pc_browser_scrivi", a), "un'altra pagina dello stesso sito si rilegge")

# «Milano non c'e'», e «milano» c'era solo nella casella dove l'aveva scritto l'AI
letto = "Browser di Jack, mano 1: «Verdolini Cinemas» (https://www.verdolinicinemas.test/?q=milano). Usa questi numeri con pc_browser_clicca (mano 1):\n1. campo di testo: Cerca cinema, film, città (contiene «milano») [cursore qui]\n2. link: Il faro spento in 2D"
fatto = [("pc_browser_scrivi", '{"mano": 1, "nome": "Apri la ricerca", "testo": "milano"}', letto)]
detto = "Non ho trovato i cinema di Milano: nella pagina non c'è nessun cinema di Milano."
ver(non_trovato.era_li(stato("quali cinema ci sono a Milano?", letti_pc=[letto], fatti_pc=fatto), "quali cinema ci sono a Milano?", detto) == "", "la casella con dentro quello che ha scritto l'AI non e' una cosa trovata")
con = letto + "\n3. link: Verdolini Aurora cinema di Milano"
ver("Verdolini Aurora" in non_trovato.era_li(stato("quali cinema ci sono a Milano?", letti_pc=[con], fatti_pc=fatto), "quali cinema ci sono a Milano?", detto), "il cinema di Milano, invece, c'era")
modulo = "Browser di Jack, mano 1: «Cliente» (https://www.verdolini.test/c/1). Usa…\n1. campo di testo: Telefono di Rossi (contiene «0832 445566»)"
ver("Telefono di Rossi" in non_trovato.era_li(stato("qual è il telefono di Rossi?", letti_pc=[modulo], fatti_pc=[]), "qual è il telefono di Rossi?", "Il telefono di Rossi non c'è."), "un modulo gia' compilato dal sito, invece, e' un dato")

esci()
