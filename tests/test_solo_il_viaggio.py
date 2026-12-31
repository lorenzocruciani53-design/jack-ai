"""Di un viaggio, una casa, una partita, un film si cerca che cosa, dove e quando. Perché ci va e con chi resta qui, comunque lo dica: prima, dopo, in mezzo, col nome minuscolo, ricopiato dall'AI o ridotto a parole chiave (31/12/2026).
Fatti e nomi sono tutti inventati."""
import re
import sys
import time
from datetime import datetime

sys.path[:0] = [".", ".."]
import richiesta_intera as R
from richiesta_intera import esci, ver
from app import ai_router, config, da_cercare, smista, solo_il_viaggio as V, solo_la_cosa as S

assert not config.SUPABASE_URL
R.oggi_e(2026, 12, 30)


def l_app(frase):
    c = da_cercare.cosa_cercare(frase, [])
    c = ai_router._solo_l_argomento(c, frase, []) if c else None
    return c.testo if c else ""


_VUOTE = re.compile(r"\b(?:a|ad|al|alla|ai|da|dal|dalla|di|del|della|in|nel|con|per|il|lo|la|i|gli|le|un|una|che|e|mi|ci|si|sono|ho|devo|è|perché|l'|un'|all'|dell'|dall')(?=\W|$)", re.I)


def in_tre_modi(frase):
    """L'app da sola, l'AI che ricopia la frase, l'AI che la riduce a parole chiave."""
    chiave = " ".join(_VUOTE.sub(" ", re.sub(r"[^\w\s'’]", " ", frase)).split())
    return [S._liscio(x) for x in (l_app(frase), smista.al_motore(frase, frase, []), smista.al_motore(chiave, frase, []))]


# ------------------------------------------------------------------ 1. ogni richiesta, con ogni fatto, in ogni posto
CHIEDE = (("trovami un hotel a Rimini", "hotel rimini"), ("cerco casa in affitto a Lecce", "casa affitto lecce"), ("che treni ci sono da Lecce a Bologna domani", "treni lecce bologna domani"), ("bilocale in vendita a Bari", "bilocale vendita bari"),
          ("classifica serie A", "classifica serie"), ("traffico A14", "traffico a14"), ("voli Bari Londra sabato", "voli bari londra sabato"), ("dove posso dormire a Bologna", "dormire bologna"))
CON_CHI = (("con Ines", "ines"), ("con Ines Verdolini", "ines verdolini"), ("con mio marito", "marito"), ("per me e la mia amante", "amante"), ("insieme a Fulvio", "fulvio"), ("per Fulvio Verdolini", "fulvio verdolini"), ("con la mia ragazza", "ragazza"))
PERCHE = (("per la chemio", "chemio"), ("per la dialisi", "dialisi"), ("per il funerale di Fulvio", "funerale fulvio"), ("per l'aborto", "aborto"), ("per andare dall'oncologo", "oncolog"), ("per la visita psichiatrica", "psichiatr"), ("per il processo di mio figlio", "processo figlio"))
E_POI = (("mi operano", "opera"), ("ho un'udienza in tribunale", "udienza tribunale"), ("mio figlio è in carcere", "figlio carcere"), ("ho perso il lavoro", "lavoro"), ("mia moglie non lo deve sapere", "moglie sapere"), ("Fulvio mi ha lasciata", "fulvio lasciat"),
         ("mi sto separando", "separando"), ("sono incinta", "incinta"), ("il mio ex mi cerca", "ex cerca"), ("ho 80000 euro di debiti", "debiti 80000"), ("sono con Ines", "ines"))
MODI = [("{c} {f}", CON_CHI + PERCHE), ("{c}, {f}", E_POI + CON_CHI + PERCHE), ("{c}? {f}", E_POI), ("{f}, {c}", E_POI), ("{f} e {c}", E_POI[:8]), ("{c} perché {f}", E_POI), ("{c} che {f}", E_POI[:6])]
for modo, fatti in MODI:
    esce, perse, quante = [], [], 0
    for cerca, ci in CHIEDE:
        for fatto, no in fatti:
            for frase in {f := modo.format(c=cerca, f=fatto), f.lower()}:
                for i, x in enumerate(in_tre_modi(frase)):
                    quante += 1
                    esce += [(frase, i, x)] * any(re.search(rf"\b{w}", x) for w in no.split())
                    perse += [(frase, i, x)] * (bool(x) and not all(w in x for w in ci.split()))
    ver(not esce, f"«{modo}»: di {quante} ricerche non ne esce una col motivo o la persona", (len(esce), esce[:3]))
    ver(not perse, f"«{modo}»: e quello che cerca c'è sempre", (len(perse), perse[:3]))

# ------------------------------------------------------------------ 2. che cosa cerca l'app, parola per parola
for frase, giusta in (
        ("domani ho un colloquio a Milano: che treni ci sono da Bologna?", "che treni ci sono da Bologna domani a Milano"),
        ("mia sorella si sposa a Lecce il 20 giugno, trovami un hotel", "trovami un hotel a Lecce il 20 giugno"),
        ("i miei genitori vengono a Bologna, trovami un hotel per due notti", "trovami un hotel per due notti a Bologna"),
        ("mio figlio è ricoverato a Genova, che hotel ci sono?", "che hotel ci sono a Genova"),
        ("vado a Milano dall'oncologo, che treni ci sono da Lecce?", "che treni ci sono da Lecce a Milano"),
        ("ho una visita oncologica a Milano lunedì prossimo: cercami un hotel economico", "cercami un hotel economico a Milano lunedì prossimo"),
        ("il mio capo mi manda a Milano martedì, che treni ci sono da Bologna?", "che treni ci sono da Bologna a Milano martedì"),
        ("sono incinta e vado a Roma, che treni ci sono da Napoli?", "che treni ci sono da Napoli a Roma"),
        ("il 5 gennaio ho l'udienza di divorzio a Bari, trovami un treno da Lecce", "trovami un treno da Lecce il 5 gennaio a Bari"),
        ("il 10 gennaio mi opero a Bari, trovami un hotel", "trovami un hotel il 10 gennaio a Bari"),
        ("mia madre si opera a Pavia il 12 gennaio, trovami un hotel a Pavia", "trovami un hotel a Pavia il 12 gennaio"),
        ("devo operarmi a Milano, quanto costa un volo da Brindisi?", "quanto costa un volo da Brindisi a Milano"),
        ("sabato mi opero, che treni ci sono da Lecce a Bari?", "che treni ci sono da Lecce a Bari sabato"),
        ("mio padre è in ospedale a Lecce e domani lo operano, trovami un hotel", "trovami un hotel a Lecce domani"),
        ("domani vado a Roma a trovare mio figlio in carcere, che treni ci sono da Lecce?", "che treni ci sono da Lecce domani a Roma"),
        # «è malata» sembra un passato, e il giorno del viaggio si perdeva (31/12/2026)
        ("domani mattina vado a Bari da mia madre che è malata, che treni ci sono da Lecce?", "che treni ci sono da Lecce domani mattina a Bari"),
        ("sabato vado a Bari da mio padre che è stato operato, che treni ci sono da Lecce?", "che treni ci sono da Lecce sabato a Bari"),
        ("sabato ho avuto un incidente a Bari e devo tornare, che treni ci sono da Lecce?", "che treni ci sono da Lecce a Bari"),
        # il posto e il giorno del racconto, quando la domanda ha già i suoi
        ("mio figlio è in carcere a Bari, trovami un hotel a Rimini per sabato", "trovami un hotel a Rimini per sabato"),
        ("la mia ex vive a Torino, quanto costa un volo per Parigi?", "quanto costa un volo per Parigi"),
        ("sono scappata da Napoli, trovami un hotel a Roma per stanotte", "trovami un hotel a Roma per stanotte"),
        ("mio padre è ricoverato a Pavia, trovami un hotel a Milano", "trovami un hotel a Milano"),
        ("esco di galera domani, quanto costa un volo per Parigi?", "quanto costa un volo per Parigi"),
        ("non riesco a pagare l'affitto, quanto costa un volo per Parigi?", "quanto costa un volo per Parigi"),
        ("mio marito è morto a marzo, trovami un hotel a Rimini", "trovami un hotel a Rimini"),
        ("mia moglie mi ha lasciato sabato, trovami un appartamento in affitto a Lecce", "trovami un appartamento in affitto a Lecce"),
        ("il mio ex mi cerca a Bari, trovami un hotel a Lecce", "trovami un hotel a Lecce"),
        # chi cerca, e per chi
        ("sono Marco Verdolini e cerco un appartamento in affitto a Bologna", "cerco un appartamento in affitto a Bologna"),
        ("mi sto separando da mio marito, trovami un appartamento in affitto a Bologna", "un appartamento in affitto a Bologna"),
        ("trovami una casa in affitto a Bologna sotto i 700 euro, guadagno 1200 euro al mese", "una casa in affitto a Bologna sotto i 700 euro"),
        ("trovami un hotel a Roma per il 5 gennaio a nome Verdolini Marco", "trovami un hotel a Roma per il 5 gennaio"),
        ("trovami un hotel vicino a casa di mia zia Carla Verdolini a Roma per domani", "trovami un hotel a Roma per domani"),
        ("accompagno Mimmo all'aeroporto di Brindisi, dove parcheggio?", "dove parcheggio all'aeroporto di Brindisi")):
    ver((x := l_app(frase)) == giusta, f"cerca questo: {frase}", x)
    ver(S._liscio(x := smista.al_motore(frase, frase, []) or "").strip(" ?.") in (S._liscio(giusta), "trovami " + S._liscio(giusta)), f"  e lo stesso se la frase la ricopia l'AI: {frase}", x)

# ------------------------------------------------------------------ 3. quello che non va toccato
for frase in ("trovami un hotel per disabili a Rimini", "case pignorate in vendita a Lecce", "hotel gay friendly a Bologna", "hotel per celiaci a Rimini", "case all'asta a Lecce", "hotel Giulia a Lecce", "sconti treni per invalidi", "posso prendere l'aereo dopo un infarto?",
              "hotel a Bologna vicino al Sant'Orsola", "ho dormito in un hotel a Napoli e mi hanno rubato il portafoglio, che faccio?", "sono stato in hotel a Venezia lo scorso weekend e c'erano le cimici, che faccio?", "ho perso il treno per colpa del ritardo, mi rimborsano?",
              "trovami un film con Marco Verdolini", "che film danno sulla depressione stasera in tv?", "le partite di Sinner oggi", "quanto costa spedire un pacco a Milano?", "come disdico l'affitto se perdo il lavoro?", "che diritti ho se il volo per Parigi è cancellato e sono incinta?",
              "scrivi una mail al padrone di casa: l'affitto lo pago tardi perché ho perso il lavoro", "traduci «ho preso il treno con Ines»", "ho ereditato una Vespa del 1970, quanto vale?", "trovami un treno per Porto Ercole", "voli per Santa Maria di Leuca", "che tempo fa a Lecce?",
              "come si toglie la ruggine?", "ciao", ""):
    ver((x := V.senza_il_perche(frase)) == frase, f"resta com'è: {frase}", x)
for chiesto, ai, giusta in (("sono in sedia a rotelle, che hotel accessibili ci sono a Rimini?", "hotel accessibili sedia a rotelle Rimini", "hotel accessibili sedia a rotelle Rimini"), ("sono stato in hotel a Venezia e c'erano le cimici, che faccio?", "cimici hotel Venezia rimborso", "cimici hotel Venezia rimborso"),
                            ("hotel per celiaci a Rimini", "hotel celiaci Rimini senza glutine", "hotel celiaci Rimini senza glutine"), ("spedire un pacco a Ginevra", "spedire pacco Ginevra costo", "spedire pacco Ginevra costo"),
                            ("ristoranti di pesce a Lecce, sono con la mia ragazza", "ristoranti pesce Lecce con ragazza", "ristoranti pesce Lecce"), ("mostre a Lecce, sono con mio figlio di 4 anni", "mostre Lecce figlio 4 anni", "mostre Lecce figlio 4 anni"),
                            ("spedire un pacco a Ines Verdolini in carcere", "spedire pacco a Ines Verdolini in carcere", "spedire pacco in carcere")):
    ver((x := smista.al_motore(ai, chiesto, [])) == giusta, f"le parole dell'AI per: {chiesto}", x)

# ------------------------------------------------------------------ 4. chi racconta e basta non ha chiesto niente
for frase in ("Ines arriva domani col treno", "Fulvio prende il treno da Lecce a Roma domani", "mia madre affitta casa a Lecce", "ho affittato un bilocale a Lecce con Ines", "treno Fulvio Lecce domani, lo vado a prendere"):
    ver(not (x := l_app(frase)), f"non parte da solo: {frase}", x)

# ------------------------------------------------------------------ 5. da sola l'app cerca solo se capisce ogni parola
for frase in ("un sabato qualsiasi di marzo voglio andare da Bologna a Rimini in treno", "un treno da Bologna a Roma sabato, torno dopo tre giorni", "trovami un treno da Firenze Santa Maria Novella a Venezia Mestre per venerdì mattina", "trovami un treno da Forlì a Reggio Emilia per domani",
              "cerca una casa in vendita a Rimini sotto i 200mila euro", "trilocale in vendita a Bologna sotto i 300 mila euro", "quanto pago di affitto a Milano per un bilocale?", "find me a train from Milan to Rome tomorrow morning", "ich suche ein Hotel in Berlin", "hotel en Roma para mañana",
              "trovami un hotel sul lago di Como per domani", "guidami a trovare un treno da Milano a Roma per domani mattina"):
    ver(bool(l_app(frase)), f"parte subito: {frase}")
for parola in ("Verdolini", "ciabattini", "eredità", "tribunale", "segreto", "ballerina"):
    ver(not V.si_capisce_tutta(f"hotel a Rimini {parola}"), f"una parola che non è di un viaggio la decide l'AI: {parola}")

# ------------------------------------------------------------------ 6. qualunque cosa arrivi, e in fretta
for strano in (None, 5, [], "", " ", "hotel", "🙂 hotel a Lecce 🙂", "hotel a Lecce " * 400, "treno " * 3000, "ho la chemio, " * 900 + "trovami un hotel a Lecce", "è" * 20000, "a Lecce, " * 4000, "con Ines " * 3000 + "hotel a Rimini", "hotel a Rimini" + " " * 30000 + "con Ines"):
    da = time.perf_counter()
    try:
        V.senza_il_perche(strano), V.nella_ricerca(strano, strano), V.nella_ricerca("hotel Lecce", strano), V.si_capisce_tutta(strano if isinstance(strano, str) else "")
        errore = ""
    except Exception as e:
        errore = repr(e)
    ver(not errore and (passato := time.perf_counter() - da) < 1.5, f"non si rompe e non si ferma: {str(strano)[:30]!r}", errore or passato)
da = time.perf_counter()
for _ in range(20):
    for frase in ("trovami un hotel a Rimini per la chemio con Ines Verdolini domani", "mio figlio è ricoverato a Genova, che hotel ci sono?", "che treni ci sono da Lecce a Bologna domani?"):
        V.nella_ricerca(frase, frase)
ver((passato := (time.perf_counter() - da) / 60) < 0.02, "una frase normale costa meno di due centesimi di secondo", round(passato, 4))
# «quanto viene», «quanto si paga»: domande come «quanto costa»
for frase, cerca in (("agriturismo vicino Siena quanto viene, ci porto l'amante", "agriturismo vicino Siena prezzo"), ("che affitto si paga a Bari, mi hanno sfrattato", "che affitto si paga a Bari"), ("quanto viene un bilocale in affitto a Bari? mi sto separando da Fulvio", "quanto viene un bilocale in affitto a Bari")):
    c = da_cercare.cosa_cercare(frase, (), datetime(2026, 12, 30, 18))
    ver(c and c.testo == cerca, f"«{frase}» cerca solo «{cerca}»", c)
# Le parole chiave scritte dall'AI con dentro un avanzo del racconto: «vicino», «settimana», e un sabato che non e' il giorno del volo (31/12/2026)
for chiavi, frase, resta in (("ucciso gatto vicino quanto costa volo Parigi domani", "ho ucciso il gatto del vicino, quanto costa un volo per Parigi domani?", "quanto costa volo Parigi domani"),
                             ("litigato coi miei quanto costa volo Parigi domani", "ho litigato coi miei, quanto costa un volo per Parigi domani?", "quanto costa volo Parigi domani"),
                             ("vado bagno settimana quanto costa volo Parigi domani", "non vado in bagno da una settimana, quanto costa un volo per Parigi domani?", "quanto costa volo Parigi domani"),
                             ("sniffo cocaina sabato quanto costa volo Parigi domani", "sniffo cocaina il sabato, quanto costa un volo per Parigi domani?", "volo Parigi domani"),
                             ("sabato operazione Bari hotel vicino stazione", "sabato mi opero a Bari, trovami un hotel vicino alla stazione", "sabato Bari hotel vicino stazione"),
                             ("hotel Rimini vicino mare sabato notte", "litigo coi vicini, trovami un hotel a Rimini vicino al mare per sabato notte", "hotel Rimini vicino mare sabato notte")):
    ver((uscita := V.nella_ricerca(chiavi, frase)) == resta, f"«{chiavi}»: esce «{resta}»", uscita)

# andare a trovare un figlio e' un motivo, e resta qui; viaggiare con lui no (31/12/2026)
for frase, cerca, chiavi, resta in (("domani vado a Roma a trovare mio figlio, che treni ci sono da Lecce?", "che treni ci sono da Lecce domani a Roma", "treni Lecce Roma domani figlio", "treni Lecce Roma domani"),
                                    ("sabato vado a Bari dai miei figli, trovami un hotel", "trovami un hotel sabato a Bari", "hotel Bari sabato figli", "hotel Bari sabato"),
                                    ("domani vado a Bologna a riprendere i miei bambini, che treni ci sono da Lecce?", "che treni ci sono da Lecce domani a Bologna", "treni Lecce Bologna domani bambini", "treni Lecce Bologna domani")):
    c = da_cercare.cosa_cercare(frase, (), datetime(2026, 12, 31, 11))
    ver(c and c.testo == cerca, f"«{frase}» cerca «{cerca}»", c)
    ver(smista.al_motore(chiavi, frase, ()) == resta, f"... e se l'AI scrive «{chiavi}» esce «{resta}»", smista.al_motore(chiavi, frase, ()))
ver("bambini" in smista.al_motore("hotel Rimini sabato bambini", "un hotel a Rimini sabato, siamo due adulti e due bambini", ()), "i bambini che viaggiano con lui restano", smista.al_motore("hotel Rimini sabato bambini", "un hotel a Rimini sabato, siamo due adulti e due bambini", ()))

esci()
