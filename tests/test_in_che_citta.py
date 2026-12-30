"""«Che film danno stasera su ucicinemas.it?»: in quale citta' lo sa solo lui (30/12/2026).

Con un'AI vera la domanda giusta («quale cinema UCI vuoi che guardi?», coi film gia' elencati) tornava indietro tre volte, e l'AI spinta ad andare avanti ha scelto Milano da sola.
Adesso la domanda sul posto va bene cosi', dopo avergli dato quello che si vede anche senza saperlo; e una citta' che l'utente non ha mai nominato Jack non la scrive, non la apre e non la cerca.
Cinema, film e persone sono inventati."""
import richiesta_intera as R
from richiesta_intera import CERCATE, FATTI, Sito, esci, in_chat, jack, ver, visti

from app import in_che_citta as D

CHIEDE = "guidami a vedere che film danno stasera su verdolinicinemas.test"
FILM = ["Il faro spento", "Mare calmo", "Salsedine!", "La volpe e il lago", "Notte a Verdolini"]
SEDI = ["Aurora | Milano", "Bicocchina | Milano", "Meridiana | Bologna", "Centrale | Lecce", "Arosio", "Porta | Roma", "Mare | Bari", "Lago | Como"]
DOMANDA = "In quale città, o in quale cinema Verdolini, vuoi vedere i film di stasera?"
CON_LISTA = "Ecco i film in programmazione nei cinema Verdolini:\n" + "\n".join(f"- **{f}**" for f in FILM) + "\n\nGli orari cambiano da un cinema all'altro. " + DOMANDA


class Catena(Sito):
    """Una catena di cinema: i film si vedono subito, gli orari solo dopo aver scelto un cinema."""
    CASA, TIT = "https://www.verdolinicinemas.test", "Verdolini Cinemas"
    MENU = [("Verdolini Cinemas, vai alla home", "/", ""), ("Cinema", "/cinema", ""), ("Film", "/film", ""), ("Offerte", "/offerte", "")]

    def pagine(self):
        sedi = [(f"Verdolini {s}", "/cinema/" + s.lower().replace(" | ", "-"), "") for s in SEDI]
        orari = {"/cinema/" + s.lower().replace(" | ", "-"): (f"Verdolini {s}", self.MENU, [f"VERDOLINI {s.upper()}", "Oggi", *[r for i, f in enumerate(FILM[:3]) for r in (f.upper(), "2D", f"{18 + i}:30 - 7,90 €", f"{21 + i % 2}:15 - 7,90 €")]]) for s in SEDI}
        return {"/": (self.TIT, self.MENU, ["IN EVIDENZA", "SCEGLI IL TUO CINEMA"]), "/film": ("Verdolini Cinemas | Film", [*self.MENU, *[(f, "/film", "") for f in FILM]], ["TUTTI I FILM", *FILM]),
                "/cinema": ("Verdolini Cinemas | Cinema", [*self.MENU, *sedi], ["SCEGLI UN CINEMA", *[n for n, _u, _g in sedi]]), **orari}


def apri(dove="/"):
    return [("pc_browser_apri", {"url": "https://www.verdolinicinemas.test" + dove, "mano": 1})]


def clicca(nome):
    return [("pc_browser_clicca", {"nome": nome, "mano": 1})]


def note(volte):
    return [str(m["content"]) for v in volte for m in v if m["role"] == "user" and "Controllo automatico" in str(m["content"])]


def aperti():
    return [x for a, x in FATTI if a in ("browser_apri", "browser_clicca")]


# ---- la domanda e' giusta
r, volte = jack(Catena(), CHIEDE, apri("/film"), CON_LISTA, "ALTRO GIRO")
ver(r["reply"].startswith("Ecco i film in programmazione") and DOMANDA in r["reply"] and all(f in r["reply"] for f in FILM), "i film e poi la domanda: arriva cosi' com'e'", r["reply"])
ver(len(volte) <= 3 and "ALTRO GIRO" not in r["reply"], f"e non torna indietro ({len(volte)} chiamate)", [n[:200] for n in note(volte)])

# la risposta vera di quella sera: rimandata indietro con «hai guardato solo la prima pagina del sito», e poi altre due volte
VERA = ("Il sito Verdolini Cinemas non mostra gli orari di stasera su questa pagina: servono le sale e il programma film per film.\n\nPer darti gli orari esatti di stasera ho bisogno di sapere **da quale cinema vuoi vedere i film**. "
        "Qual è il cinema più vicino a te o quello che preferisci?\n\nIntanto ecco i film al cinema:\n\n**Al cinema**\n" + "\n".join(f"- {f} — in sala" for f in FILM))
r, volte = jack(Catena(), CHIEDE, apri("/film"), VERA, "ALTRO GIRO")
ver("Qual è il cinema più vicino a te" in r["reply"] and all(f in r["reply"] for f in FILM) and len(volte) <= 3, "la risposta vera del 30/12: passa la prima volta", (len(volte), [n[:260] for n in note(volte)], r["reply"][:200]))

r, volte = jack(Catena(), CHIEDE, apri(), "Il sito non mostra gli orari di stasera: serve scegliere un cinema.\n\n" + DOMANDA, CON_LISTA, "ALTRO GIRO")
ver("/film" in aperti(), "solo la domanda: l'elenco dei film l'app lo apre da sola", FATTI)
ver(r["reply"].startswith("Ecco i film") and DOMANDA in r["reply"], "e la risposta li dice, e poi chiede", r["reply"])
ver(any("La domanda sulla citta' era giusta" in t for t in note(volte)), "all'AI si dice che la domanda e' giusta", [n[:300] for n in note(volte)])

r, volte = jack(Catena(), CHIEDE, apri(), DOMANDA, DOMANDA, "ALTRO GIRO")
ver(r["reply"].strip() == DOMANDA, "se l'AI non ce la fa, resta la domanda: una volta sola si riprova", r["reply"])

# ---- la citta' non la sceglie Jack
for come, mossa in {"scritta nella ricerca": [("pc_browser_scrivi", {"mano": 1, "nome": "Cerca per nome o per città", "testo": "Milano", "invio": True})],
                    "cliccata nell'elenco": clicca("Verdolini Aurora | Milano"), "cliccata col numero": [("pc_browser_clicca", {"mano": 1, "numero": 5})], "un paese fra le altre sedi": clicca("Verdolini Arosio"),
                    "nell'indirizzo": apri("/cinema/aurora-milano"), "cercata sul web": [("ricerca_web", {"query": "film stasera Verdolini Cinemas Milano"})],
                    "letta dal server": [("leggi_pagina_web", {"url": "https://www.verdolinicinemas.test/cinema/aurora-milano"})]}.items():
    r, volte = jack(Catena(), CHIEDE, apri("/cinema"), mossa, CON_LISTA, "ALTRO GIRO")
    detto = next((x for x in visti(volte) if "l'hai scelta tu" in x), "")
    ver(detto.startswith("NON ") and "lo sa solo l'utente" in detto and not any("aurora" in x or "arosio" in x for x in aperti()), f"{come}: non si fa, e si dice perche'", (detto or visti(volte)[-1])[:600])
    ver(DOMANDA in r["reply"] and "ALTRO GIRO" not in r["reply"], f"{come}: poi la chiede", r["reply"][:300])


def insiste(messages, tools):
    """L'AI che vuole Milano a tutti i costi."""
    if not tools or len(messages) > 60:
        return CON_LISTA
    return clicca("Verdolini Bicocchina | Milano") if any("Bicocchina" in str(m["content"]) for m in messages[-1:]) else apri("/cinema")


r, volte = jack(Catena(), CHIEDE, insiste)
ver(not any("bicocchina" in x for x in aperti()), "se insiste, Milano non si apre lo stesso", FATTI)
ver(len(volte) <= 14, f"e non si gira a vuoto ({len(volte)} chiamate)", FATTI)

# ---- quando l'ha detto lui si va
r, volte = jack(Catena(), CHIEDE + " a Milano", apri("/cinema"), clicca("Verdolini Aurora | Milano"), "Al Verdolini Aurora di Milano stasera danno Il faro spento alle 18:30 e alle 21:15.")
ver("/cinema/aurora-milano" in aperti(), "«a Milano»: si apre", FATTI)
r, volte = jack(Catena(), "Bologna", apri("/cinema"), clicca("Verdolini Meridiana | Bologna"), "Al Meridiana di Bologna stasera danno Il faro spento alle 18:30 e alle 21:15.",
                prima=[{"role": "user", "content": CHIEDE}, {"role": "assistant", "content": CON_LISTA}])
ver("/cinema/meridiana-bologna" in aperti(), "«Bologna», dopo la domanda: si apre", FATTI)
r, volte = jack(Catena(), "Bologna", apri("/cinema"), clicca("Verdolini Porta | Roma"), "Al Meridiana di Bologna stasera danno Il faro spento alle 18:30.", prima=[{"role": "user", "content": CHIEDE}, {"role": "assistant", "content": CON_LISTA}])
ver(not any("l'hai scelta tu" in x for x in visti(volte)), "ha detto Bologna: da li' in poi valgono le regole di sempre", visti(volte)[-1][:300])
r, volte = jack(Catena(), "guidami a vedere che film danno stasera al Verdolini Bicocchina", apri("/cinema"), clicca("Verdolini Bicocchina | Milano"), "Al Bicocchina stasera danno Il faro spento alle 18:30 e alle 21:15.")
ver("/cinema/bicocchina-milano" in aperti(), "«al Verdolini Bicocchina»: il cinema l'ha detto", FATTI)
r, volte = jack(Catena(), "uno qualsiasi", apri("/cinema"), clicca("Verdolini Porta | Roma"), "Ho guardato il Verdolini Porta di Roma: stasera danno Il faro spento alle 18:30 e alle 21:15.", prima=[{"role": "user", "content": CHIEDE}, {"role": "assistant", "content": CON_LISTA}])
ver("/cinema/porta-roma" in aperti(), "«uno qualsiasi»: allora la sceglie Jack", FATTI)
r, volte = jack(Catena(), "il primo", apri("/cinema"), clicca("Verdolini Aurora | Milano"), "Al Verdolini Aurora di Milano stasera danno Il faro spento alle 18:30.",
                prima=[{"role": "user", "content": CHIEDE}, {"role": "assistant", "content": "Quale cinema?\n1. Verdolini Aurora | Milano\n2. Verdolini Centrale | Lecce"}])
ver("/cinema/aurora-milano" in aperti(), "«il primo», dopo l'elenco di Jack: e' quello", FATTI)

# ---- in chat, senza PC
TROVATO = "Risultati:\n1. Film al cinema oggi — verdolinicinemas.test\n" + "\n".join(f"{f}, in sala" for f in FILM)
r, volte = in_chat([], "che film danno stasera al cinema?", CON_LISTA.replace(" nei cinema Verdolini", "").replace(", o in quale cinema Verdolini,", ""), "ALTRO GIRO", trovato=TROVATO, poi="ALTRO GIRO")
ver("In quale città" in r["reply"] and all(f in r["reply"] for f in FILM) and "ALTRO GIRO" not in r["reply"], "in chat: i film e la domanda, senza un altro giro", (r["reply"], CERCATE))
r, volte = in_chat([], "che film danno stasera al cinema?", [("ricerca_web", {"query": "film stasera cinema Milano"})], CON_LISTA, "ALTRO GIRO", trovato=TROVATO, poi="ALTRO GIRO")
ver(not any("Milano" in q for q in CERCATE), "in chat: «Milano» non si cerca, se non l'ha detto", CERCATE)

# ---- pezzo per pezzo
def stato(chiesto=CHIEDE, prima=(), **altro):
    return {"chiesto": chiesto, "user_message": chiesto, "detti_prima": list(prima), "browser_dove": {"1": "www.verdolinicinemas.test"}, "sul_pc": True, "nomi_attivi": "pc_browser_apri pc_browser_clicca", **altro}


# come lo chiedono le AI vere: 17 risposte dei giri fatti
for t in ["Di che città parli? Così cerco i cinema di lì.", "In che città o per quale cinema vuoi vedere i film stasera?", "Devo sapere il tuo cinema: da quale città vuoi che cerchi?", "Quale città o sede preferisci?", "Quale sede Cinelandia ti interessa?",
          "Vorrei trovarti gli orari esatti: da quale città o cinema vorresti vedere gli spettacoli di stasera?", "In che città sei, così guardo gli orari del tuo UCI?", "Posso cercare su un altro sito: di che città sei, o quali UCI preferisci?",
          "Per vedere gli orari in una sede vicina a te dovrei entrare in una sala: che città o quale cinema ti interessa?", "Serve sapere il tuo cinema di riferimento: a che città ti riferisci?", "In che città vuoi vedere la programmazione di stasera?", "Qual è la città?",
          "Quale città o quale cinema UCI vuoi che guardi?", "Qual è il cinema più vicino a te o quello che preferisci?", "**Quale cinema** vuoi che guardi?", "Dimmi la tua città e ti do gli orari.", "Dove ti trovi?", "Which city are you in?", "What cinema would you like?",
          "¿En qué ciudad estás?", "Dans quelle ville es-tu ?", "In welcher Stadt bist du?", "Em qual cidade você está?"]:
    ver(D.chiede(t), f"chiede il posto: «{t[:60]}»")
for t in ["Vuoi che cerchi gli orari di un altro cinema di Bologna o di un altro film?", "Vuoi che controlli anche gli altri cinema di Milano per vedere se danno altri film?", "Vuoi che apra una pagina per il prezzo o per un cinema specifico?", "Vuoi prenotare un biglietto?",
          "Quale film ti interessa?", "Il cinema è a Bologna, in via dei Tigli.", "Quale servizio preferisci usare: il modulo online o la piattaforma?", "Vuoi che cerchi il prezzo di un biglietto per uno di questi cinema?", "", None]:
    ver(not D.chiede(t), f"non chiede il posto: «{str(t)[:60]}»")

for q, prima, si in [("che film danno stasera a Pescara?", (), 1), ("Bologna", [("user", CHIEDE)], 1), ("che film danno stasera al cinema Aurora?", (), 1), ("che film danno all'UCI Meridiana?", (), 1), ("che film danno stasera a Casalecchio di Reno?", (), 1),
                     ("a che ora chiude il Decathlon di Surbo?", (), 1), ("una farmacia in via Roma", (), 1), ("che film danno? 73100", (), 1), ("scegli tu il cinema", [("user", CHIEDE)], 1), ("va bene qualsiasi città", [("user", CHIEDE)], 1), ("e i prezzi?", [("user", "che film danno a Lecce?")], 1),
                     (CHIEDE, (), 0), ("che film danno stasera?", (), 0), ("che film danno stasera qui vicino?", (), 0), ("mi trovi una farmacia di turno?", (), 0), ("che film ci sono al cinema? sono fermo a casa", (), 0), ("dimmi un film da vedere sul prato", (), 0)]:
    ver(D._detto(stato(q, prima)) == bool(si), f"{'il posto l_ha detto' if si else 'nessun posto'}: «{q}»".replace("_", "'"))

# quello che Jack sa gia' di lui
for sa, casa in [("- Vive a Lecce\n- Gli piace il calcio", "Lecce"), ("Abita a Casalecchio di Reno.", "Casalecchio di Reno"), ("- Sua madre abita a Bari\n- Ha un cane", ""), ("- Lavora a Milano e vive a Monza", "Monza"), ("- È nato a Roma", ""), ("- Vive a Lecce\n- Vive a Bari", ""), ("", ""), ("- Città: Bologna", "Bologna")]:
    ver(D.casa_sua({"sa_di_lui": sa}) == casa, f"dove sta: «{sa[:40]}» -> «{casa}»", D.casa_sua({"sa_di_lui": sa}))
st = stato(sa_di_lui="- Vive a Lecce")
nota = D.manca(st, DOMANDA)
ver("Lecce" in nota and "Non chiedergliela" in nota and D.manca(st, DOMANDA) != nota, "la sa gia': guarda li', e lo dice. Una volta sola", nota)
no = D.scelta(stato(sa_di_lui="- Vive a Lecce"), "ricerca_web", {"query": "film stasera Milano"})
ver(no.startswith("NON CERCATO") and "Lecce" in no, "sta a Lecce: Milano no, e si dice dove", no)
ver(D.scelta(stato(sa_di_lui="- Vive a Lecce"), "ricerca_web", {"query": "film stasera Lecce"}) == "", "e Lecce si'")

# dove non c'entra
CERCA = ("pc_browser_scrivi", {"mano": 1, "nome": "Città", "testo": "Milano"})
for q in ["quanto costa la PlayStation 5?", "scrivi una mail a Marco", "apri wikipedia e cerca la storia di Milano"]:
    ver(D.manca(stato(q), DOMANDA) is None and D.scelta(stato(q), *CERCA) == "", f"non dipende dal posto: «{q}»")
ver(D.scelta(stato("a che ora aprono i negozi degli Uffizi?"), *CERCA) == "", "una cosa che sta in un posto solo: la citta' la sa anche Jack")
st = stato("mi trovi una farmacia di turno?")
ver(D.scelta(st, *CERCA).startswith("NON SCRITTO") and D.scelta(st, *CERCA) == "", "una farmacia: la prima volta si ferma, la seconda passa")
ver(D.scelta(stato(nel_giro=True), *CERCA) == "", "quando le apre tutte, una per una, non sta scegliendo")
ver(D.scelta(stato(vocale=True), *CERCA) == "" and D.manca(stato(vocale=True), DOMANDA) is None, "nella conversazione a voce valgono le regole di sempre")
ver(D.scelta(stato(), "pc_browser_scrivi", {"mano": 1, "nome": "Cerca il nome del film", "testo": "Il faro spento"}) == "", "il titolo di un film non e' una citta'")
ver(D.scelta(stato(), "pc_browser_scrivi", {"mano": 1, "nome": "Note", "testo": "x " * 60 + "Milano"}) == "", "un testo lungo non e' una scelta")
ver(D.scelta(stato(), "pc_browser_apri", {"url": "https://www.verdolinicinemas.test/film"}) == "" and D.scelta(stato(), "pc_browser_clicca", {"nome": "Film", "mano": 1}) == "", "e i film si guardano")
st = stato("voglio andare a Roma in treno domani mattina")
no = D.scelta(st, "pc_browser_scrivi", {"mano": 1, "nome": "Da", "testo": "Milano Centrale"})
ver(no.startswith("NON SCRITTO: da dove parte"), "in treno a Roma: da dove parte non lo inventa", no)
ver(D.scelta(stato("voglio andare a Roma in treno domani mattina"), "pc_browser_scrivi", {"mano": 1, "nome": "A", "testo": "Roma Termini"}) == "" and D.scelta(stato("treno da Lecce a Roma domani"), "pc_browser_scrivi", {"mano": 1, "nome": "Partenza", "testo": "Lecce"}) == "", "quello che ha detto lui si scrive")


# ---- poche sedi (30/12/2026): con due o tre ne apriva una a caso, e rispondeva «39 €», che era il prezzo di Lecce
class Palestre(Sito):
    CASA, TIT = "https://www.catenafaro.test", "Catena Faro"
    MENU = [("Palestra Faro", "/", ""), ("Le sedi", "/sedi", ""), ("Chi siamo", "/chi", "")]

    def __init__(self, sedi, titolo="Palestra Faro {}"):
        super().__init__()
        self.sedi, self.titolo = sedi, titolo

    def pagine(self):
        return {"/": (self.TIT, self.MENU, [f"{len(self.sedi)} sedi"]), "/sedi": ("Le sedi", [*self.MENU, *[(f"Palestra Faro {k}", f"/{i}" if "{}" not in self.titolo else "/" + k.lower(), "") for i, k in enumerate(self.sedi)]], ["Scegli la tua sede"]),
                **{f"/{i}" if "{}" not in self.titolo else "/" + k.lower(): (self.titolo.format(k), self.MENU, r if isinstance(r, list) else [f"Abbonamento mensile {r} €"]) for i, (k, r) in enumerate(self.sedi.items())}}


def sceglie(voce, frase):
    """L'AI che apre sempre quella, e poi dice sempre quella frase."""
    def ai(messages, tools):
        x = "\n".join(str(m["content"]) for m in messages if m["role"] == "tool")
        return frase if not tools or "Scegli la tua sede" in x and (x.count("NON CLICCATO") or f"«{voce}»" in x) else apre("/sedi") if "Scegli la tua sede" not in x else clicca(voce)
    return ai


def apre(dove):
    return [("pc_browser_apri", {"url": "https://www.catenafaro.test" + dove, "mano": 1})]


TRE = {"Lecce": 39, "Bari": 49, "Taranto": 35}
QUANTO, COSTA = "quanto costa l'abbonamento mensile della palestra{} su catenafaro.test? guarda sul sito", "L'abbonamento mensile costa 39 €."
ORE = {"Lecce": ["Aperto dalle 9:00 alle 20:00", "Telefono 0832 555010"], "Bari": ["Aperto dalle 9:00 alle 19:30", "Telefono 080 555011"]}
LECCE_PRIMA = [{"role": "user", "content": "quanto costa l'abbonamento mensile della palestra di Taranto su catenafaro.test?"}, {"role": "assistant", "content": "A Taranto l'abbonamento mensile costa 35 €."}]
for nome, sito, q, prima, voce, frase, si, no in [
        ("tre sedi, mai detta", Palestre(TRE), QUANTO.format(""), (), "Palestra Faro Lecce", COSTA, ["39 €", "«Palestra Faro Lecce»", "Bari: Abbonamento mensile 49 €", "Taranto: Abbonamento mensile 35 €"], ["Bologna"]),
        ("due sedi, mai detta", Palestre({"Lecce": 39, "Bari": 49}), QUANTO.format(""), (), "Palestra Faro Bari", "L'abbonamento mensile costa 49 €.", ["«Palestra Faro Bari»", "Lecce: Abbonamento mensile 39 €"], []),
        ("uguale in tutte", Palestre({"Lecce": 39, "Bari": 39}), QUANTO.format(""), (), "Palestra Faro Lecce", COSTA, [COSTA], ["Bari"]),
        ("paesi che non si conoscono", Palestre({"Surbo": 39, "Nardò": 49}), QUANTO.format(""), (), "Palestra Faro Surbo", COSTA, ["«Palestra Faro Surbo»", "Nardò: Abbonamento mensile 49 €"], []),
        ("la pagina non dice di che sede e'", Palestre({"Lecce": 39, "Bari": 49}, "Catena Faro"), QUANTO.format(""), (), "Palestra Faro Lecce", COSTA, ["«Palestra Faro Lecce»", "Bari: Abbonamento mensile 49 €"], []),
        ("l'AI dice solo che ha guardato", Palestre(TRE), QUANTO.format(""), (), "Palestra Faro Lecce", "Ho guardato le sedi. Vuoi che ti dica i prezzi?", ["39 €", "49 €", "35 €"], []),
        ("detta Taranto", Palestre(TRE), QUANTO.format(" di Taranto"), (), "Palestra Faro Lecce", COSTA, ["35 €"], ["39 €", "49 €"]),
        ("detta a voce, senza maiuscole", Palestre(TRE), "quanto costa l'abbonamento mensile della palestra a taranto guarda su catenafaro.test", (), "Palestra Faro Bari", "L'abbonamento mensile costa 49 €.", ["35 €"], ["49 €"]),
        ("detta nel messaggio di prima", Palestre({**ORE, "Taranto": ["Aperto dalle 9:00 alle 21:00", "Telefono 099 555012"]}), "e a che ora chiude?", LECCE_PRIMA, "Palestra Faro Lecce", "Chiude alle 20:00.", ["21:00"], ["20:00", "555012"]),
        ("gli orari", Palestre(ORE), "a che ora chiude la palestra? guarda su catenafaro.test", (), "Palestra Faro Lecce", "Chiude alle 20:00.", ["«Palestra Faro Lecce»", "19:30"], ["555011"]),
        ("il telefono", Palestre(ORE), "mi dai il numero di telefono della palestra? guarda su catenafaro.test", (), "Palestra Faro Lecce", "Il numero è 0832 555010.", ["«Palestra Faro Lecce»", "080 555011"], ["19:30"]),
        ("la seconda, l'ha detto lui", Palestre(TRE), "apri catenafaro.test, vai sulle sedi, clicca sulla seconda e dimmi quanto costa l'abbonamento", (), "Palestra Faro Bari", "L'abbonamento mensile costa 49 €.", ["49 €"], ["39 €", "35 €"]),
        ("otto sedi: si chiede quale", Palestre({k: 30 + i for i, k in enumerate(["Lecce", "Bari", "Taranto", "Bologna", "Milano", "Roma", "Napoli", "Torino"])}), QUANTO.format(""), (), "Palestra Faro Lecce", "L'abbonamento mensile costa 30 €.", ["quale ti interessa?", "- Palestra Faro Torino"], ["30 €"])]:
    r, volte = jack(sito, q, sceglie(voce, frase), prima=list(prima))
    ver(all(x in r["reply"] for x in si) and not any(x in r["reply"] for x in no) and len(volte) <= 9, f"{nome}: {len(volte)} chiamate", r["reply"][:600])


# le sedi di una pagina, e quelle che ha detto lui
def davanti(*voci, pagina="Scegli la tua sede", **altro):
    chi = ("browser", "PC1", "1")
    return stato(**{"chiesto": QUANTO.format(""), "browser_dove": {"1": "www.catenafaro.test"}, "elenco_davanti": chi, "elenchi_pc": {chi: {i: ("link", v, "") for i, v in enumerate(voci, 1)}}, "titoli_pc": ["Catena Faro"], "letti_pc": [pagina], **altro})


for voci, sedi in [(("Home", "Le sedi", "Palestra Faro Lecce", "Palestra Faro Bari"), 2), (("Palestra Faro", "Le sedi", "Palestra Faro Surbo", "Palestra Faro Nardò", "Palestra Faro Galatone"), 3), (("Lecce", "Bari", "Contatti"), 2), (("Lecce - via Roma 12", "Bari - corso Milano 3"), 2),
                   (("Palestra Faro Lecce", "Palestra Faro Surbo", "Palestra Faro Bari"), 3), (("Ristorante Da Ines Lecce", "Trattoria Da Ines Bari"), 2), (("Home", "Corso Yoga", "Corso Pilates", "Chi siamo"), 0), (("Palestra Faro", "Palestra Faro Lecce", "Contatti"), 0), (("Home", "Chi siamo", "Contatti"), 0),
                   (("Palestra Faro Lecce", "Prenota a Lecce"), 0), ((), 0)]:
    ver(len(D._sedi(davanti(*voci))) == sedi, f"{sedi} sedi in {voci}", D._sedi(davanti(*voci)))
ver(D._sedi(davanti("Corso Surbo", "Corso Nardò", pagina="I nostri corsi")) == {}, "due voci che cominciano uguale non sono sedi, se la pagina non parla di sedi")
SEDI = ["Palestra Faro Lecce", "Palestra Faro Taranto Mare", "Palestra Faro Taranto Centro"]
for q, prima, dette in [("quanto costa a Lecce?", (), 1), ("quanto costa a lecce", (), 1), ("e a Taranto?", (), 2), ("quella di Taranto Mare", (), 1), ("non a Lecce, a Taranto", (), 2), ("quanto costa la Palestra Faro?", (), 0), ("quanto costa? mi piace il mare", (), 0), ("e gli orari?", [("user", "quanto costa a Lecce?")], 1),
                        ("quanto costa l'abbonamento mensile della palestra su catenafaro.test?", [("user", "che tempo fa a Lecce?")], 0), ("ok", [("user", "quanto costa?"), ("assistant", "Vuoi che guardi la Palestra Faro Lecce?")], 1), ("quanto costa?", (), 0)]:
    ver(len(D._dette_da_lui(stato(q, prima), SEDI)) == dette, f"«{q}»: {dette} sedi dette da lui", D._dette_da_lui(stato(q, prima), SEDI))
for a, b in [("39 €", "€ 39,00"), ("1.250 €", "1250 euro"), ("49,90 €", "49.90 eur"), ("dalle 9:00", "alle 9.00"), ("alle 9", "9:00"), ("0832 555010", "0832555010")]:
    ver(D._dati(a) == D._dati(b) and len(D._dati(a)) == 1, f"lo stesso dato: «{a}» e «{b}»", (D._dati(a), D._dati(b)))
ver(not D._dati("aperto dal 1987, sala 3, il 12/01/2026, 20% di sconto"), "anni, sale, date e percentuali non sono dati", D._dati("aperto dal 1987, sala 3, il 12/01/2026, 20% di sconto"))
LEI = lambda k, x: f"Mano 1: «Palestra Faro {k}» (https://www.catenafaro.test/{k.lower()}):\nAbbonamento mensile {x} €"  # noqa: E731
lette = lambda q, *pagine, **altro: davanti("Palestra Faro Lecce", "Palestra Faro Taranto", chiesto=q, sedi_viste=["Palestra Faro Lecce", "Palestra Faro Taranto"], letti_pc=list(pagine), **altro)  # noqa: E731
DI_TARANTO = QUANTO.format(" di Taranto")
ver(D.con_la_sede(lette(DI_TARANTO, LEI("Lecce", 39), LEI("Taranto", 35)), COSTA) == "- Palestra Faro Taranto: Abbonamento mensile 35 €", "ha detto Taranto, e l'AI da' il prezzo di Lecce", D.con_la_sede(lette(DI_TARANTO, LEI("Lecce", 39), LEI("Taranto", 35)), COSTA))
ver("letto nella pagina di «Palestra Faro Lecce», e non in quella di «Palestra Faro Taranto»" in D.con_la_sede(lette(DI_TARANTO, LEI("Lecce", 39)), COSTA), "la pagina di Taranto non l'ha letta: si dice da dove viene", D.con_la_sede(lette(DI_TARANTO, LEI("Lecce", 39)), COSTA))
for q, risposta in [(DI_TARANTO, "L'abbonamento mensile costa 35 €."), (DI_TARANTO, "A Taranto costa 35 €, a Lecce 39 €."), (DI_TARANTO, "Non l'ho trovato."), ("confronta i prezzi delle due sedi", "A Lecce costa 39 €, a Taranto 35 €."), ("prenotami una prova a Taranto", "Ho aperto la pagina: costa 39 €."), (QUANTO.format(""), ""), (QUANTO.format(""), None)]:
    st = lette(q, LEI("Lecce", 39), LEI("Taranto", 35)) if risposta else lette(q, LEI("Lecce", 39))
    ver(D.con_la_sede(st, risposta) == risposta or risposta == "Non l'ho trovato.", f"resta com'e': «{risposta}»", D.con_la_sede(st, risposta))
ver(D.con_la_sede(lette(QUANTO.format(""), LEI("Lecce", 39), vocale=True), COSTA) == COSTA, "a voce valgono le regole di sempre")


# in un lavoro a tappe ognuna ha la sua citta', e quella detta per tutte vale dappertutto
def sempre_lecce(messages, tools):
    da = next((k for k in range(len(messages) - 1, -1, -1) if messages[k].get("role") == "user" and "[Nota dell'app: tappe." in str(messages[k]["content"])), 0)
    x = "\n".join(str(m["content"]) for m in messages[da + 1:] if m["role"] == "tool")
    return COSTA if not tools or "Scegli la tua sede" in x and (x.count("NON CLICCATO") or "«Palestra Faro Lecce»" in x) else apre("/sedi") if "Scegli la tua sede" not in x else clicca("Palestra Faro Lecce")


r, volte = jack(Palestre(TRE), "\n".join(f"{i}. guarda su catenafaro.test quanto costa l'abbonamento mensile a {k}" for i, k in enumerate(("Taranto", "Bari", "Lecce"), 1)), sempre_lecce)
ver([r["reply"].find(x) >= 0 for x in ("35 €", "49 €", "39 €")] == [True] * 3 and r["reply"].index("35 €") < r["reply"].index("49 €") < r["reply"].index("39 €") and r["reply"].count("39 €") == 1, "tre tappe, tre citta': a ognuna il suo prezzo", r["reply"])
TAPPE = {"tappe": {"chiesto": "voglio la palestra di Taranto su catenafaro.test:\n1. dimmi quanto costa\n2. dimmi a che ora apre", "tutte": [{"fai": "dimmi quanto costa"}, {"fai": "dimmi a che ora apre"}], "ora": 0}, "richiesta_intera": "voglio la palestra di Taranto su catenafaro.test:\n1. dimmi quanto costa\n2. dimmi a che ora apre"}
ver(D._dette_da_lui({**stato("dimmi quanto costa"), **TAPPE}, SEDI) == SEDI[1:], "detta una volta per tutte le tappe", D._dette_da_lui({**stato("dimmi quanto costa"), **TAPPE}, SEDI))

esci()
