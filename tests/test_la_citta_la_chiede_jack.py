"""«Guidami a vedere che film danno stasera»: Jack apre anche le sezioni del sito, da' tutti i film, e la domanda sulla citta' la fa lui (30/12/2026).

Con l'AI di riserva, sulla richiesta vera: nove film coi «(ore 21:00)» inventati accanto; poi, dopo undici domande all'AI, «devi guardare sul sito o scegliere un cinema». E «Tutti i film» e «Film in
inglese» dal vero non si erano mai aperte: nelle prove il PC finto diceva dove porta un link, quello vero lo dice solo a chi cerca nella pagina. Cinema e film sono inventati."""
from chat_guida import C, G, Prova, esci, ver  # vuota le chiavi: va per primo

from app import in_che_citta as I, note_tradotte, orari_letti, primi_film
from sito_guida import link, puls

primi_film.pronta = lambda stato: ""   # qui l'elenco lo scrive l'AI, come nelle pagine che l'app non sa leggere: quello scritto dall'app e' in test_primi_film.py

CASA = "https://www.verdolinicinemas.it"
OGGI = ["Il mare di Bianca", "Verdolini contro tutti", "La notte dei lampioni", "Salsedine!"]
SOLO_NELLA_SEZIONE = ["Il treno delle sette", "Nonna al volante"]
IN_INGLESE = ["Salsedine!", "The Long Winter"]   # «Salsedine!» c'e' in tutt'e due
BARRA = [link("Home", va=f"{CASA}/"), puls("Film"), link("Cinema", va=f"{CASA}/cinema"), link("Lavora con noi", va=f"{CASA}/lavora")]
LOCANDINE = [link("Vai al film", va=f"{CASA}/film/{i}") for i in range(4)]
TESTATA, FONDO = ["Film", "Cinema", "Offerte"], ["Privacy", "Lavora con noi", "Seguici"]
SITO = {
    "casa": {"titolo": "Verdolini Cinemas", "url": f"{CASA}/", "voci": [*BARRA, *LOCANDINE], "va": {"Film": "tendina"}, "testo": "\n".join([*TESTATA, "SCEGLI IL TUO CINEMA", "AL CINEMA", *OGGI, *FONDO])},
    "tendina": {"titolo": "Verdolini Cinemas", "url": f"{CASA}/", "stessa": True, "voci": [BARRA[0], puls("Film", "aperto"), *BARRA[2:], link("Tutti i film", va=f"{CASA}/film"), link("Film in inglese", va=f"{CASA}/programmi/inglese"), *LOCANDINE],
                "va": {}, "testo": "\n".join([*TESTATA, "Tutti i film", "Film in inglese", "SCEGLI IL TUO CINEMA", "AL CINEMA", *OGGI, *FONDO])},
    "film": {"titolo": "Verdolini Cinemas | Film", "url": f"{CASA}/film", "voci": [*BARRA, *LOCANDINE], "va": {}, "testo": "\n".join([*TESTATA, "TUTTI I FILM", *OGGI, *SOLO_NELLA_SEZIONE, *FONDO])},
    "inglese": {"titolo": "Verdolini Cinemas | Film in inglese", "url": f"{CASA}/programmi/inglese", "voci": BARRA, "va": {}, "testo": "\n".join([*TESTATA, "FILM IN INGLESE", *IN_INGLESE, *FONDO])},
}
CHIESTO = "guidami a vedere che film danno stasera su verdolinicinemas.it"
ELENCO = "Ecco i film in programma stasera:\n\n**AL CINEMA:**\n" + "\n".join(f"- {t} (ore 21:00)" for t in [*OGGI, *SOLO_NELLA_SEZIONE])
A_LUI = "Se vuoi sapere l'orario preciso di un film, devi guardare sul sito o scegliere un cinema specifico."


def stati(p):
    return [d for t, d in p.eventi if t == "stato"]


# ------------------------------------------------------------------ la richiesta intera, con l'AI che sbaglia come quella vera
p = Prova(CHIESTO, pagine=SITO, apri="casa", chat="lc1", detto=[f"{ELENCO}\n\n{A_LUI}"])
ver("Guardo anche «Tutti i film»" in stati(p) and "Guardo anche «Film in inglese»" in stati(p), "le sezioni le apre: il PC dice dove portano solo a chi cerca nella pagina", (stati(p), p.azioni()))
ver(not any("Vai al film" in x for x in stati(p)) and p.azioni().count("browser_apri") == 4, "le locandine non sono sezioni: due pagine in piu', e si torna dov'era", (stati(p), p.azioni()))
ver(all(t in p.all_ai() for t in (*OGGI, *SOLO_NELLA_SEZIONE, *IN_INGLESE)), "e all'AI arrivano tutti i film", p.all_ai()[:1500])
dopo = p.all_ai().split("NELLA PAGINA «Film in inglese»")[-1].split("NELLA PAGINA INIZIALE")[0]
ver("Salsedine!" in dopo and "The Long Winter" in dopo and "Lavora con noi" not in dopo, "un film che sta in tutt'e due le sezioni resta in tutt'e due; la testata e il fondo no", dopo)
ver(len(p.volte) == 1, "l'AI scrive una volta sola: gli orari dipendono dalla citta', e rimandarla a cercarli erano undici giri a vuoto", len(p.volte))
ver("21:00" not in p.testo and all(t in p.testo for t in (*OGGI, *SOLO_NELLA_SEZIONE)), "gli orari inventati non ci sono, i film si'", p.testo)
ver(p.testo.endswith(I.GLI_ORARI) and "guardare sul sito" not in p.testo and "non te li do" not in p.testo and p.testo.count("?") == 1, "e in fondo c'e' la domanda giusta, una sola, al posto di «guarda sul sito»", p.testo)

p = Prova(CHIESTO, pagine=SITO, apri="casa", chat="lc2", detto=[f"{ELENCO.replace(' (ore 21:00)', '')}\n\nPer gli orari dimmi in quale città vuoi andare."])
ver(len(p.volte) == 1 and "in quale città vuoi andare" in p.testo and I.GLI_ORARI not in p.testo, "l'AI l'ha chiesta da sola: non si chiede due volte", p.testo)
p = Prova(CHIESTO.replace("stasera", "stasera a Lecce"), pagine=SITO, apri="casa", chat="lc3", detto=[ELENCO.replace(" (ore 21:00)", "")])
ver(not any("Guardo anche" in x for x in stati(p)) and I.GLI_ORARI not in p.testo, "la citta' l'ha detta: niente giro delle sezioni, e niente domanda", (stati(p), p.testo[-300:]))
p = Prova("guidami a vedere che film danno stasera su verdolinicinemas.it", pagine={**SITO, "tendina": {**SITO["tendina"], "voci": [x for x in SITO["tendina"]["voci"] if x["n"] != "Film in inglese"]}}, apri="casa", chat="lc4", detto=[ELENCO.replace(" (ore 21:00)", "")])
ver([x for x in stati(p) if "Guardo anche" in x] == ["Guardo anche «Tutti i film»"], "una sezione sola: si apre quella", stati(p))

# la strada nel sito non la trova, ma i film stanno gia' nella pagina: all'AI si dice che basta quello (cinelandia.it, 30/12/2026: 36 domande e cinque minuti a cercare gli orari dove non ci sono)
SENZA_STRADA = {"casa": {"titolo": "Verdolini Cinemas", "url": f"{CASA}/", "voci": [link("Home", va=f"{CASA}/"), link("Bar", va=f"{CASA}/bar"), link("Lavora con noi", va=f"{CASA}/lavora")], "va": {}, "testo": "\n".join(["Scegli il cinema", "IN SALA", *OGGI, "Privacy"])}}
SOLO_I_FILM = "Ecco i film in sala:\n\n" + "\n".join(f"- {t}" for t in OGGI)
p = Prova(CHIESTO, pagine=SENZA_STRADA, apri="casa", chat="lc5", detto=[SOLO_I_FILM])
ver("la domanda la mette l'app" in p.chiesto_all_ai() and "La strada per andare avanti" not in p.chiesto_all_ai() and len(p.volte) == 1, "manca solo la citta': all'AI non si dice di andare a cercare gli orari", (len(p.volte), p.chiesto_all_ai()[-1500:]))
ver(all(t in p.testo for t in OGGI) and p.testo.endswith(I.GLI_ORARI), "e all'utente arrivano i film, e la domanda", p.testo)
for detto, perche in ((CHIESTO.replace("stasera", "stasera a Lecce"), "la citta' l'ha detta"), ("guidami a vedere quanto costa il popcorn su verdolinicinemas.it", "non chiede i film")):
    p = Prova(detto, pagine=SENZA_STRADA, apri="casa", chat="lc6" + detto[-20:], detto=[SOLO_I_FILM])
    ver("la domanda la mette l'app" not in p.chiesto_all_ai(), f"la nota di sempre: {perche}", p.chiesto_all_ai()[-900:])

# ------------------------------------------------------------------ quando la domanda ci va, e quando no
FILM = "Ecco i film:\n- **Il mare di Bianca**\n- **La notte dei lampioni**\n- **Salsedine!**"


def dopo(chiesto, risposta, sito="", titoli=(), lette=("SCEGLI UN CINEMA",), **altro):
    st = {"user_message": chiesto, "chiesto": chiesto, "messages": [{"role": "user", "content": chiesto}], "letti_pc": list(lette), "titoli_pc": list(titoli), **({"browser_dove": {"1": sito}} if sito else {}), **altro}
    return I.chiedila(st, risposta)


UN_SITO = "https://www.verdolinicinemas.it/film"
for coda in ("", f"\n\n{A_LUI}", f"\n\n{orari_letti.NESSUNO}", "\n\nGli orari non sono indicati in questa pagina: per saperli seleziona il tuo cinema.", "\n\nPer gli orari ti consiglio di controllare sul sito ufficiale.", "\n\nVuoi che ti racconti la trama di uno di questi?",
             "\n\nTi va di vederne uno?\n\n```scelta\nQuale ti ispira?\n- Salsedine!\n- Il mare di Bianca\n```", "\n\nNon ho trovato gli orari di stasera nella pagina.",
             # le code vere dell'AI di riserva, sera del 30/12/2026
             "\n\nNon ho trovato orari o prezzi specifici nella pagina. Per sapere date, orari e costi ti serve scegliere il cinema e il film: usa il pulsante «Scegli i tuoi cinema preferiti» nella pagina e seleziona la tua città o il cinema più vicino. "
             "L'utente può fare quella scelta (serve la sua città o un codice postale) o posso aiutarti a cercare su un altro sito se preferisci.",
             "\n\nI prezzi e gli orari precisi non sono elencati nella pagina: dipendono dal cinema scelto. Devi entrare in una sala specifica per vedere orari e costi.\n\nVuoi che cerco orari per un cinema in particolare, o per un film specifico?",
             "\n\nNon ci sono prezzi o orari specifici indicati nella pagina. Per sapere orari e prezzi bisognerebbe selezionare un cinema specifico.\n\nVuoi che scelga un cinema vicino a te e cerchi gli orari precisi per uno di questi film?",
             "\n\nNOTA: Nella pagina non sono visibili gli orari o le date precise per ogni proiezione. Gli orari andrebbero controllati cliccando sui singoli film o scegliendo il cinema desiderato. Se l'utente vuole sapere orari e date esatti per un film in "
             "particolare, deve dirlo e io cerco la sezione orari di quella pellicola.\n\nL'utente non deve fare nulla: gli ho già mostrato tutto ciò che compare nella pagina attuale. Se vuole orari/date deve specificare quale film.",
             "\n\n*Non sono disponibili nel sito gli orari precisi o i prezzi specifici per ciascuna proiezione: il sito mostra solo i titoli e le categorie (Film in inglese, C.A. Film evento, Film senza tempo). Per sapere orari e prezzi devi scegliere il cinema e "
             "il film sul sito.*",
             "\n\nPer cercare eventuali orari o date, posso scorrere altri elementi o usare un filtro nella pagina. Vuoi che continui a cercare orari/date o ti basta l'elenco dei titoli?",
             "\n\nHai bisogno del nome della tua città o di scegliere un cinema per vedere orari e prezzi precisi?",
             "\n\n**FILM SENZA TEMPO** (classici imperdibili):\n- GODITI LO SPETTACOLO (testo promozionale, non un film in programmazione)\n\nGli orari dipendono dal cinema."):
    ver(dopo("che film danno stasera su verdolinicinemas.it", FILM + coda, UN_SITO) == f"{FILM}\n\n{I.GLI_ORARI}", f"la domanda al posto di «{coda.strip()[:60]}»", dopo("che film danno stasera su verdolinicinemas.it", FILM + coda, UN_SITO))
for resta in ("Nella sezione Film in inglese figurano: Salsedine!, The Long Winter, Il mare di Bianca, Nonna al volante.", "Il mercoledì il biglietto costa 5,50 € in tutti i cinema.",
              "**FILM SOTTOTITOLATI**\nPer quelli in lingua originale ci sono i sottotitoli in italiano."):
    ver(dopo("che film danno stasera su verdolinicinemas.it", f"{FILM}\n\n{resta}\n\nPer gli orari scegli il tuo cinema.", UN_SITO) == f"{FILM}\n\n{resta}\n\n{I.GLI_ORARI}", f"questo invece resta: «{resta[:60]}»", dopo("che film danno stasera su verdolinicinemas.it", f"{FILM}\n\n{resta}\n\nPer gli orari scegli il tuo cinema.", UN_SITO))
ver(dopo("che film danno stasera al cinema?", f"{FILM}\n\nDevi scegliere un cinema per vedere gli orari.") == f"{FILM}\n\n{I.GLI_ORARI}", "nella chat, senza un sito aperto: la domanda c'e' se a scegliere mandava lui")
for chiesto, risposta, sito, perche in (
        ("che film danno stasera in TV?", FILM + "\n\nPer gli orari scegli un canale.", "", "la televisione non ha citta'"),
        ("che film ci sono stasera su Netflix?", FILM, "", "lo streaming nemmeno"),
        ("che film danno stasera su Rai 1", FILM, "", "un canale nemmeno"),
        ("consigliami un film per stasera", FILM, "", "un consiglio sul divano"),
        ("che film danno stasera a Lecce su verdolinicinemas.it", FILM, UN_SITO, "la citta' l'ha detta"),
        ("che film danno stasera su verdolinicinemas.it", FILM + "\n\nIn quale città ti trovi?", UN_SITO, "la domanda c'e' gia'"),
        ("che film danno stasera su verdolinicinemas.it", FILM + "\n\nPer gli orari serve sapere **quale cinema ti interessa** (città o nome).", UN_SITO, "la domanda c'e' gia', senza punto interrogativo"),
        ("che film danno stasera su verdolinicinemas.it", FILM.replace("Salsedine!**", "Salsedine!** — 21:30"), UN_SITO, "gli orari ci sono: quelli che restano a questo punto sono veri"),
        ("che film danno stasera su verdolinicinemas.it", "Il sito non mi lascia entrare.", UN_SITO, "non ha dato nessun film"),
        ("che film usciranno in estate su verdolinicinemas.it", FILM, UN_SITO, "non parla di quando li danno al cinema"),
        ("quanto costa il biglietto su verdolinicinemas.it", FILM, UN_SITO, "non chiede i film")):
    ver(dopo(chiesto, risposta, sito) == risposta, f"niente domanda: {perche}", dopo(chiesto, risposta, sito)[-300:])
CHIUSA = "Non c'è nessuna data od ora \"stasera\" nel sito.\n\n{}\n\nNon ci sono orari di proiezione scritti nel sito. Se hai bisogno di sapere gli orari esatti, dovresti controllare direttamente sulla pagina di prenotazione o chiamare la tua sala di riferimento.".format(FILM)
ver(dopo("che film danno stasera su verdolinicinemas.it", CHIUSA, titoli=("Al Cinema | Verdolini Cinemas",)) == f"{FILM}\n\n{I.GLI_ORARI}", "la finestra l'ha gia' chiusa: quello che ha letto resta, e la domanda c'e'", dopo("che film danno stasera su verdolinicinemas.it", CHIUSA, titoli=("Al Cinema | Verdolini Cinemas",)))
ver(dopo("che film danno stasera su cinemaverdolini.it", FILM, "https://www.cinemaverdolini.it/", lette=("Il cinema Verdolini, dal 1954",)) == FILM, "un cinema solo, e il sito non chiede quale: niente domanda")
ver(dopo("che film danno stasera su verdolinicinemas.it", FILM, UN_SITO, vocale=True) == FILM and dopo("che film danno stasera su verdolinicinemas.it", FILM, UN_SITO, schermo_fermato=True) == FILM, "a voce, o fermato da lui: resta com'era")
inglese = dopo("what movies are on tonight at verdolinicinemas.it?", "Here are the movies:\n- **Il mare di Bianca**\n- **La notte dei lampioni**\n- **Salsedine!**\n\nYou need to choose a cinema on the website to see the times.", UN_SITO)
ver(note_tradotte.nella_sua(inglese, "what movies are on tonight at verdolinicinemas.it?").endswith("which city do you want to go to?") and "You need to choose" not in inglese, "chiesto in inglese: la domanda e' in inglese", note_tradotte.nella_sua(inglese, "what movies are on tonight?"))

# ------------------------------------------------------------------ quali sono le sezioni
v = G.Vista({"url": f"{CASA}/", "voci": {str(i): {k: x[k] for k in ("t", "n", "s")} for i, x in enumerate(SITO["tendina"]["voci"], 1)}})
ver(C.altre_sezioni(v, "vedere che film danno stasera") == [], "senza gli indirizzi non si sa dove portano: e' quello che arriva dal PC")
DAL_PC = [("Film in inglese", f"{CASA}/programmi/inglese"), ("Tutti i film", f"{CASA}/film"), *[("Vai al film", f"{CASA}/film/{i}") for i in range(4)], ("Film su Facebook", "https://facebook.com/x"), ("Vai al film", f"{CASA}/film/uno"), ("Prenota il film", f"{CASA}/film/due"),
          ("Vedi tutti i film", f"{CASA}/tutti"), ("Film e privacy", f"{CASA}/privacy"), ("Film", f"{CASA}/#film")]
ver(C.altre_sezioni(v, "vedere che film danno stasera", portano=DAL_PC) == [("Tutti i film", f"{CASA}/film"), ("Film in inglese", f"{CASA}/programmi/inglese"), ("Vedi tutti i film", f"{CASA}/tutti")], "quelle vere, e prima «Tutti i film»: niente locandine, altri siti e privacy", C.altre_sezioni(v, "vedere che film danno stasera", portano=DAL_PC))
riga = "47. link: Tutti i film → https://ucicinemas.test/film\n5. voce di menu: Film in inglese (aperto) → https://ucicinemas.test/x [nuovo]\n8. link: Vai al film (di: Salsedine!) → https://ucicinemas.test/c\n9. pulsante: Film"
ver([(C._COM_E_ADESSO.sub("", n), u) for n, u in C._COL_SUO_INDIRIZZO.findall(riga)][:2] == [("Tutti i film", "https://ucicinemas.test/film"), ("Film in inglese", "https://ucicinemas.test/x")], "le righe come le scrive il PC", C._COL_SUO_INDIRIZZO.findall(riga))
ver(C._senza_cornice(["Film", "Cinema", "Uno", "Due", "Privacy"], [["Film", "Cinema", "Uno", "Tre", "Privacy"]]) == ["Due"] and C._senza_cornice(["Film", "Uno"], [["Film", "Uno"]]) == [] and C._senza_cornice(["Uno", "Due"], []) == ["Uno", "Due"],
    "via la testata e il fondo uguali, il resto rimane", C._senza_cornice(["Film", "Cinema", "Uno", "Due", "Privacy"], [["Film", "Cinema", "Uno", "Tre", "Privacy"]]))
esci()
