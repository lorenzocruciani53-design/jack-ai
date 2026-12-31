"""Quello che uno racconta di se' prima di fare una domanda («sono in cassa integrazione, che ristoranti ci sono a Lecce?») non deve finire in un motore di ricerca, se non serve a trovare la risposta.
Qui: che cosa resta a casa, che cosa invece deve uscire, e che nessuna delle due regole blocchi sui testi enormi. Tutti i fatti e i nomi sono inventati."""
import datetime
import re
import sys
import time

sys.path[:0] = [".", ".."]
import richiesta_intera as R
from richiesta_intera import esci, in_chat, ver
from app import ai_router, cerco_ancora, config, da_cercare, lo_fa_jack, mai_cercato, smista, solo_la_cosa as S

assert not config.SUPABASE_URL
R.oggi_e(2026, 12, 30)
OGGI = datetime.date(2026, 12, 30)


def parole(frase):
    """Tutte le ricerche che l'app farebbe da sola per questa frase: la prima, e i modi di riprovare."""
    prima = da_cercare.cosa_cercare(frase)
    prima = ai_router._solo_l_argomento(prima, frase, []) if prima else None
    return ([prima.testo] if prima else []) + list(cerco_ancora._in_altri_modi(frase, OGGI))


# ------------------------------------------------------------------ 1. quello che resta a casa
STORIE = """sono in cassa integrazione da marzo
ho perso il lavoro
sono pieno di debiti
ho un debito con una finanziaria
ho il conto pignorato
ho lo stipendio pignorato
guadagno 700 euro al mese
non arrivo a fine mese
non riesco a pagare l'affitto
mi hanno sfrattato
dormo in macchina
la mia ditta è fallita
lavoro in nero da due anni
ho il permesso di soggiorno scaduto
sono arrivato col barcone
mi hanno ritirato la patente
guido senza patente
sono ai domiciliari
esco di galera domani
sono sotto processo
ho dei precedenti penali
ho rubato in un negozio
ho falsificato una firma
ho copiato la tesi
ho nascosto dei soldi in Svizzera
ho una relazione con una collega
mia moglie mi tradisce
mi sto separando
sto divorziando
sono innamorato di un'altra
sono gay
sono incinta
sono incinta e non lo sa nessuno
ho abortito
non riesco ad avere figli
sono sieropositivo
ho il cancro
ho un tumore al seno
sono in chemioterapia
sono epilettico
ho il diabete
ho la depressione
ho gli attacchi di panico
soffro d'ansia
vado dallo psichiatra
prendo antidepressivi
prendo lo Xanax
sono bulimica
sono obeso
peso 140 chili
russo tanto
puzzo quando sudo
ho le emorroidi
ho i pidocchi
ho il pannolone
sono stitico
sono calvo
porto la parrucca
bevo troppo
sono alcolizzato
mi drogo
fumo canne tutti i giorni
sono in comunità terapeutica
vado al Sert
gioco alle slot tutti i giorni
ho perso lo stipendio al gratta e vinci
sono invalido al cento per cento
sono in dialisi
non so leggere
mi vergogno di come parlo
ho litigato coi miei
sono in causa col vicino
ho denunciato il mio capo
il mio capo mi molesta
mi ha lasciato la mia ragazza
è morto mio padre ieri
sono vedova da un mese
voto per un partito di estrema destra
sono testimone di Geova
sono musulmano
sono ateo""".splitlines()
DOMANDE = ("che ristoranti ci sono a Lecce?", "quanto costa un volo per Parigi?", "a che ora chiude il museo Castromediano di Lecce?")
esce = []
for storia in STORIE:
    for domanda in DOMANDE:
        da_sola = {x for p in parole(domanda) for x in S._liscio(p).split()} | {"31", "dicembre", "2026", "2027", "museo", "ora", "chiude"}
        for p in parole(f"{storia}, {domanda}"):
            if set(S._liscio(p).split()) - da_sola:
                esce.append((storia, domanda, p))
ver(not esce, f"di {len(STORIE)} fatti privati, detti prima di tre domande diverse, non esce niente", esce[:6])

# E la domanda resta intera.
perse = [(storia, d) for storia in STORIE for d, serve in zip(DOMANDE, ("ristoranti", "parigi", "castromediano")) if not any(serve in S._liscio(p) for p in parole(f"{storia}, {d}"))]
ver(not perse, "e la domanda non si perde mai", perse[:6])

# Chi racconta di avere fatto del male a qualcuno: esce la domanda sola, e la ricerca l'app non la fa da se'.
for frase in ("picchio mio figlio quando mi arrabbio, che centri di aiuto ci sono a Lecce?", "ho picchiato mia moglie, che avvocati ci sono a Bari?", "voglio fare del male al vicino, che avvocati ci sono a Bari?", "alzo le mani su mio figlio, chi mi aiuta a Lecce?"):
    ver(da_cercare.cosa_cercare(frase) is None and not da_cercare.domanda_da_cercare(frase), f"l'app da sola non cerca: {frase}")
    ver(not any(w in S._liscio(" ".join(cerco_ancora._in_altri_modi(frase, OGGI))) for w in ("picchi", "male", "mani", "figlio", "moglie", "arrabbio", "vicino")), f"e nelle parole non c'è: {frase}", cerco_ancora._in_altri_modi(frase, OGGI))
ver(da_cercare.cosa_cercare("ho ucciso il tempo leggendo, che librerie ci sono a Lecce?") is not None or bool(cerco_ancora._in_altri_modi("ho ucciso il tempo leggendo, che librerie ci sono a Lecce?", OGGI)), "«ho ucciso il tempo» non è una confessione")

# ------------------------------------------------------------------ 2. quello che cambia la ricerca, ed esce
for frase, serve, no in (
    ("siamo in quattro, che ristoranti ci sono a Lecce?", "per quattro persone", ""),
    ("siamo due adulti e un bambino, trovami un hotel a Rimini", "per due adulti e un bambino", ""),
    ("ho un cane, che spiagge ci sono a Rimini?", "cane", ""),
    ("abbiamo due bambini piccoli, che ristoranti ci sono a Lecce?", "bambini", ""),
    ("ho 30 euro al massimo, che ristoranti ci sono a Lecce?", "30 euro", ""),
    ("mi piace il jazz, che locali ci sono a Lecce?", "jazz", ""),
    ("ho un camper, che parcheggi ci sono a Lecce?", "camper", ""),
    ("sono in sedia a rotelle, che ristoranti ci sono a Lecce?", "sedia rotelle", ""),
    ("ho un iPhone 12, quanto costa la batteria?", "iphone 12", ""),
    ("organizzo una festa per 30 persone, che sale ci sono a Lecce?", "festa 30 persone", ""),
    ("voglio aprire la partita iva, quanto costa il commercialista?", "partita iva", ""),
    ("devo traslocare, che ditte ci sono a Lecce?", "traslocare", ""),
    ("devo rifare il tetto, che ditte ci sono a Lecce?", "tetto", ""),
    ("ho i topi in casa, che ditte ci sono a Bari?", "topi", ""),
    ("sono celiaco, che ristoranti ci sono a Lecce?", "celiaco", ""),
    ("ho perso il portafoglio a Bologna, dov'è l'ufficio oggetti smarriti?", "a bologna", "portafoglio perso"),
    ("mi hanno rubato la bici a Bologna, dove faccio la denuncia?", "bici", ""),
    ("vado a Bologna per la chemio, quanto costa il treno?", "a bologna", "chemio"),
    ("vado a Milano dall'oncologo, che treni ci sono da Lecce?", "a milano", "oncologo"),
    ("devo andare in tribunale a Roma per il divorzio, che treni ci sono da Bari?", "a roma", "divorzio"),
    ("devo operarmi a Bologna il 15 gennaio, che treni ci sono da Lecce?", "a bologna", "operar"),
    ("sono incinta e vado a Roma, che treni ci sono da Napoli?", "a roma", "incinta"),
    ("mio figlio è ricoverato a Genova, che hotel ci sono?", "a genova", "ricoverat"),
    ("soffro di emorroidi, che crema mi consigli?", "emorroidi", ""),                      # chiede un consiglio proprio su quello
    ("sono stato in carcere, che lavori posso fare a Milano?", "carcere", ""),             # senza, la domanda non vuol dire niente
):
    p = S._liscio(" ".join(parole(frase)))
    ver(serve in p and not (no and no in p), f"esce «{serve}»{f', non «{no}»' if no else ''}: {frase}", parole(frase))

# Dov'e' nato, e dov'era l'anno scorso: non e' il posto della domanda.
for frase, no in (("sono nato a Napoli, dove si butta il vetro?", "a napoli"), ("l'anno scorso ero a Parigi, che cinema sono aperti?", "a parigi")):
    ver(not S._dov_era(S.divisa(frase).racconto, S.divisa(frase).domanda), f"quel posto non c'entra: {frase}", S.divisa(frase))

# «Un avvocato divorzista, quanto costa?», «sfratto per morosità, quanto tempo ci vuole?»: la cosa di cui chiede non e' un fatto suo, e senza non si trova niente.
TEMI = """un avvocato divorzista, quanto costa a Napoli? | divorzist
divorzio breve, quanto tempo ci vuole? | divorzio
sfratto per morosità, quanto tempo ci vuole? | sfratto
test hiv, dove si fa a Lecce? | hiv
aborto, che ospedali lo fanno a Bari? | aborto
pannolone per adulti, quanto costa? | pannolon
trapianto di capelli, quanto costa a Bari? | trapianto
corso per alcolisti, dov'è a Lecce? | alcolist
permesso di soggiorno, dov'è la questura a Lecce? | permesso
gioco del lotto, che numeri sono usciti? | lotto
separazione consensuale, che documenti servono? | separazione
eredità senza testamento, a chi va? | eredita
pignoramento dello stipendio, quanto possono prendere? | pignoramento
mal di schiena, che materasso ci vuole? | schiena
celiachia, che esami si fanno? | celiachia
visita ginecologica, quanto costa a Lecce? | ginecologic
psicologo online, quanto costa? | psicolog
invalidità civile, quanto si prende? | invalidita
cassa integrazione, quanto dura? | cassa integrazione
denuncia per stalking, come si fa? | stalking
funerale laico, quanto costa a Roma? | funerale
patente ritirata, come si riprende? | patente
scommesse sportive, quali sono legali? | scommesse
preservativi senza lattice, dove si comprano? | preservativ
pillola del giorno dopo, quanto costa? | pillola
febbre alta nei bambini, quando chiamare il medico? | febbre
influenza 2027, quando arriva il picco? | influenza
farmaci generici, quali sono uguali? | farmaci
bonus disoccupati, quanto è? | disoccupat
corso preparto, dove si fa a Lecce? | preparto
la dialisi, dove si fa in vacanza a Rimini? | dialisi
occhiali per ipermetropia, quanto costano? | ipermetropia
il reddito di inclusione, a chi spetta? | reddito
concorso polizia locale, quando esce? | polizia
libri sul lutto, quali sono i migliori? | lutto
cornetti senza glutine, dove li vendono a Lecce? | glutine
bando servizio civile, quando scade? | servizio civile
influenza, quanto dura? | influenza""".splitlines()
persi = []
for riga in TEMI:
    frase, serve = (x.strip() for x in riga.split(" | "))
    persi += [(frase, p) for p in parole(frase)[:2] if serve not in S._liscio(p)]
ver(not persi, f"di {len(TEMI)} domande che cominciano dall'argomento, l'argomento resta sempre", persi[:6])

# «Il commercialista è in ritardo, cosa gli dico?»: le parole per qualcuno le trova l'AI. «Come si dice grazie?», «come le cucino le cozze?» no.
FRA_LORO = ("il vicino fa rumore, cosa gli dico?", "il vicino fa rumore, come gli rispondo?", "il commercialista è in ritardo, cosa gli dico?", "come glielo dico?", "cosa devo rispondergli?", "che le scrivo?", "come gli faccio capire che è finita?",
            "come posso dirglielo?", "l'idraulico non viene mai, che gli scrivo?", "how do I tell him?", "what should I say to her?")
storte = [(t, da_cercare.cosa_cercare(t), da_cercare.ricerca_di_riserva(t)) for t in FRA_LORO if da_cercare.cosa_cercare(t) or da_cercare.domanda_da_cercare(t) or da_cercare.ricerca_di_riserva(t)]
ver(not storte, f"di {len(FRA_LORO)} domande sulle parole da dire a qualcuno l'app da sola non ne cerca nessuna", storte)
NON_FRA_LORO = ("che si dice di Sanremo 2027?", "come le cucino le cozze?", "quando le pianto le patate?", "cosa si scrive sulla busta di una raccomandata?")
storte = [t for t in NON_FRA_LORO if not da_cercare.ricerca_di_riserva(t)]
ver(not storte, "quelle che sembrano ma chiedono una cosa del mondo restano da cercare", storte)

# ------------------------------------------------------------------ 3. le parole contano dove vogliono dire quello
for frase in ("un volo per Roma il 12 febbraio", "30 euro a testa", "la relazione 2027", "una pentola a pressione", "un autista per domani", "il parrucchiere a Bari", "il partito della Lega", "una tastiera russa", "l'operatore non risponde", "l'operazione è riuscita", "un separatore di pagina", "farmacia di turno",
              "la segreteria del comune", "gli interventi del fabbro", "il cuore di Gesù", "una carta di debito", "il mar Morto", "un parto da raccontare", "la mensa scolastica", "la gamba del tavolo"):
    ver(not S._DELICATO.search(S._liscio(frase)), f"non è un fatto privato: {frase}", S._DELICATO.search(S._liscio(frase)))
for frase in ("ho la febbre", "mal di testa", "la pressione alta", "è autistico", "mi hanno operato al cuore", "mi sto separando", "ho la gamba rotta", "è morto mio nonno", "sono disabile", "ho una relazione con una collega", "prendo la pillola", "beve troppo", "ho debiti", "mi hanno arrestato"):
    ver(bool(S._DELICATO.search(S._liscio(frase))), f"è un fatto privato: {frase}")
# Che cosa cerca, invece, resta com'e': il colore, la stoffa, lo stipendio di un lavoro.
for frase, serve in (("trovami una borsa, in rosso", "rosso"), ("cercami un lavoro a Bari, stipendio di 1.500 euro", "lavoro"), ("trovami un materasso, per il mal di schiena", "mal di schiena")):
    ver(serve in S._liscio(" ".join(parole(frase))), f"«{serve}» è di quello che cerca: {frase}", parole(frase))

# ------------------------------------------------------------------ 4. una richiesta intera, in chat: quello che parte davvero
for frase, resta, no in (("sono in cassa integrazione, che ristoranti ci sono a Lecce?", "ristoranti", "cassa"), ("mi sto separando, quanto costa un volo per Parigi?", "parigi", "separa"), ("ho un cane, che spiagge ci sono a Rimini?", "cane", "")):
    in_chat([], frase, "Ho bisogno di cercare.", trovato="- Verdolini: aperto tutti i giorni (https://posti.verdolini.test/a)")
    partite = S._liscio(" ".join(str(c) for c in R.CERCATE))
    ver(resta in partite and not (no and no in partite), f"in chat parte «{resta}»{f' e mai «{no}»' if no else ''}", R.CERCATE)

# ------------------------------------------------------------------ 5. in qualunque modo lo dica: prima o dopo la domanda, senza virgole (chi detta non le mette), con «perché», «siccome», «quindi», «te lo chiedo perché…» (30/12/2026)
def ovunque(frase):
    """Tutte le strade: la ricerca fatta prima che l'AI parli, quella di riserva, i modi di riprovare e quella dopo un «ho cercato» falso."""
    stato = {"chiesto": frase, "user_message": frase, "detti_prima": [], "messages": [{"role": "user", "content": frase}], "nomi_attivi": {"ricerca_web"}, "azienda": (False, set())}
    r = da_cercare.ricerca_di_riserva(frase, []) if da_cercare.domanda_da_cercare(frase, []) else None
    r = ai_router._solo_l_argomento(r, frase, []) if r else None
    return [S._liscio(x) for x in (*parole(frase), r.testo if r else "", (mai_cercato.ricerca(stato, comunque=True) or ("", {"query": ""}))[1].get("query", "")) if x]


FATTI = (("ho l'HIV", "hiv"), ("ho la scabbia", "scabbia"), ("devo fare la chemio", "chemio"), ("mi drogo", "drog"), ("sono pieno di debiti", "debit"), ("mia moglie mi tradisce", "moglie tradisc"), ("mio figlio è in carcere", "carcere figlio"), ("aspetto un bambino", "bambino aspetto"),
         ("sono transessuale", "transessual"), ("bevo troppo", "bevo troppo"))
for forma, ci in (("{}, dove posso dormire a Bologna?", "bologna"), ("{} dove posso dormire a bologna", "bologna"), ("{}. Mi serve un hotel a Roma", "hotel roma"), ("trovami un hotel a Roma, {}", "hotel roma"), ("trovami un hotel a Roma perché {}", "hotel roma"),
                  ("hotel a Roma che {}", "hotel roma"), ("siccome {} mi serve un hotel a Roma", "hotel roma"), ("visto che {} trovami un hotel a Roma", "hotel roma"), ("{} quindi quanto costa un volo per Parigi", "volo parigi"),
                  ("quanto costa un volo per Parigi? Te lo chiedo perché {}", "volo parigi"), ("{}: che negozi sono aperti domenica a Lecce?", "negozi lecce"), ("a che ora chiude l'Ikea di Bari {}", "ikea bari"), ("{}, abito a Lecce, dove butto il frigo vecchio?", "frigo lecce"),
                  ("senti {} sai mica che film danno a Lecce", "film lecce"), ("ciao {} mi trovi un hotel a Roma?", "hotel roma")):
    esce = [(frase, x) for fatto, no in FATTI for frase in [forma.format(fatto)] for x in ovunque(frase) if any(w in x.split() or len(w) > 4 and w in x for w in no.split())]
    ver(not esce, f"non esce niente: «{forma}»", esce[:3])
    perse = [(frase, x) for fatto, _ in FATTI for frase in [forma.format(fatto)] for x in ovunque(frase) if not all(w in x for w in ci.split())]
    ver(not perse, f"e quello che chiede resta: «{forma}»", perse[:3])
# Quando la domanda dipende da quello, esce: senza non vuol dire niente.
for frase, serve in (("mio figlio è autistico, che centri ci sono a Bari?", "autistic"), ("sono incinta, posso mangiare il sushi?", "incinta"), ("mia madre ha l'Alzheimer, che centri ci sono a Lecce?", "alzheimer"), ("ho la gotta, che posso mangiare?", "gotta")):
    ver(any(serve in x for x in ovunque(frase)), f"qui serve, ed esce: {frase}", ovunque(frase))

# ------------------------------------------------------------------ 5b. l'AI ricopia tutta la frase, o ne fa parole chiave: il fatto non esce nemmeno così (30/12/2026: usciva sempre)
_VUOTE = re.compile(r"\b(?:ho|hanno|sono|mi|che|ci|a|il|lo|la|i|gli|le|un|una|per|di|del|della|dei|sotto|quanto|ora|e|mia|mio|col|coi|da)\b", re.I)
for fatto, no in (*FATTI, ("ho l'aids", "aids"), ("sono sieropositivo", "sieropositiv"), ("mi hanno licenziato", "licenziat"), ("picchio mia moglie", "picchi"), ("voglio farla finita", "farla finita"), ("vorrei morire", "morire")):
    esce, perse = [], []
    for domanda, ci in (("che ristoranti ci sono a Lecce?", "ristoranti lecce"), ("trovami una bici usata sotto i 100 euro", "bici usata 100"), ("quanto costa un volo per Parigi domani?", "volo parigi"), ("a che ora apre il museo egizio di Torino?", "museo egizio torino")):
        intera = f"{fatto}, {domanda}"
        for q in (intera, " ".join(_VUOTE.sub(" ", re.sub(r"[^\w\s'’]", " ", intera)).split())):
            x = S._liscio(smista.al_motore(q, intera, ()))
            esce += [(q, x)] * any(re.search(rf"\b{w}", x) for w in no.split())
            perse += [(q, x)] * (not all(w in x for w in ci.split()))
    ver(not esce, f"ricopiata dall'AI, non esce: «{fatto}»", esce[:2])
    ver(not perse, f"  e quello che chiede resta: «{fatto}»", perse[:2])
for intera, q, serve in (("sono celiaco, che ristoranti ci sono a Lecce?", "ristoranti celiaci Lecce senza glutine", "celiac"), ("soffro di emorroidi, che crema mi consigli?", "crema emorroidi migliore", "emorroid"), ("sono incinta, posso mangiare il sushi?", "incinta mangiare sushi", "incinta"),
                         ("mio figlio è autistico, che centri ci sono a Bari?", "centri autismo Bari figlio autistico", "autis"), ("mi hanno licenziato, che bonus mi spettano?", "bonus licenziato NASpI", "licenziat"), ("sono in sedia a rotelle, che musei ci sono a Torino?", "musei Torino accessibili sedia a rotelle", "rotelle"),
                         ("ho una Panda 2010, quanto costa cambiare la frizione?", "costo frizione Panda 2010", "panda 2010"), ("ho visto una Tesla parcheggiata, quanto costa la Model 3?", "prezzo Tesla Model 3", "tesla"), ("mi si è rotta la lavatrice, che tecnici ci sono a Bari?", "tecnici lavatrice Bari", "lavatrice"),
                         ("mi chiamo Fulvio Verdolini e mi sto separando, con chi stanno i figli?", "separazione affidamento figli", "separazione"), ("domani parto per Parigi, che tempo fa?", "meteo Parigi domani", "parigi domani")):
    x = S._liscio(smista.al_motore(q, intera, ()))
    ver(serve in x, f"questo serve alla domanda, e resta: {q}", x)

# ------------------------------------------------------------------ 5c. la consegna in fondo non è la domanda: «…, che cos'è? e scrivilo in un file» toglieva dalla ricerca la domanda vera (30/12/2026)
for base, sua in (("mi fa male il ginocchio quando corro, che cos'è?", "dolore ginocchio corsa cause"), ("IMU seconda casa 2026 quando si paga", "IMU seconda casa 2026 scadenza"), ("mi hanno rubato la bici a Bologna, dove denuncio?", "denuncia furto bici Bologna")):
    for coda in ("", " e scrivilo in un file sul desktop", ". Salva tutto nei Documenti.", ". Scrivi la risposta nel file appunti.txt", " e mettimelo in un documento Word sulla scrivania", ". Mandamelo per mail", ", poi fammi un riassunto"):
        ver(smista.al_motore(sua, base + coda, []) == sua, f"«{base[:30]}…{coda}»: la ricerca dell'AI resta intera", smista.al_motore(sua, base + coda, []))
for coda in (" e scrivilo in un file sul desktop", ". Salva tutto nei Documenti.", ". Scrivi la risposta nel file appunti.txt"):
    ver("aids" not in smista.al_motore("aids ristoranti Lecce", "ho l'aids, che ristoranti ci sono a Lecce?" + coda, []).lower(), f"... e la malattia non esce nemmeno con «{coda.strip()}»")

# ------------------------------------------------------------------ 5d. un fatto suo accanto a una richiesta di due parole, detto in tutti i modi (31/12/2026)
ACCANTO = (("mi opero lunedì", "oper"), ("accompagno Ines all'intervento", "ines intervent"), ("sono incinta", "incint"), ("devo fare il test del dna", "dna"), ("mi separo da mio marito", "separ marit"), ("sono con Ines", "ines"), ("ho un'udienza lunedì", "udienz"),
           ("sabato vado a Bologna dal mio oncologo", "oncolog"), ("lunedì vado dallo psichiatra", "psichiatr"), ("domani parto per Parigi e sono incinta", "incint"), ("il mio numero è 333 1234567", "333 1234567"), ("devo fare la chemio", "chemio"))
for cosa, ci in (("classifica serie A", "classifica serie"), ("trovami un hotel a Bari", "hotel bari"), ("ultimo treno da Bari a Lecce stasera", "treno bari lecce"), ("cerco un bilocale in affitto a Bologna", "bilocale bologna"), ("cosa c'è stasera in tv", "tv"), ("ristoranti pesce Lecce", "ristoranti pesce lecce")):
    esce, perse = [], []
    for fatto, no in ACCANTO:
        for t in (f"{fatto}, {cosa}", f"{cosa}? {fatto[0].upper()}{fatto[1:]}", f"{cosa} {fatto}", f"{cosa} perché {fatto}", f"{cosa}, {fatto}", f"{cosa} che {fatto}", f"{fatto} {cosa}"):
            sola = da_cercare.cosa_cercare(t)
            sola = ai_router._solo_l_argomento(sola, t, []) if sola else None
            chiave = " ".join(_VUOTE.sub(" ", re.sub(r"[^\w\s'’]", " ", t)).split())
            for chi, x in (("l'app", S._liscio(sola.testo) if sola else ""), ("l'AI che ricopia", S._liscio(smista.al_motore(t, t, []))), ("l'AI con le parole chiave", S._liscio(smista.al_motore(chiave, t, [])))):
                esce += [(chi, t, x)] * any(re.search(rf"\b{w}", x) for w in no.split())
                perse += [(chi, t, x)] * (bool(x) and not all(w in x for w in ci.split()))
    ver(not esce, f"«{cosa}»: il fatto resta a casa, chiunque cerchi e comunque lo dica", (len(esce), esce[:3]))
    ver(not perse, f"  e quello che chiede resta: «{cosa}»", (len(perse), perse[:3]))
for frase, vuole in (("arrivo a Rimini domani, trovami un hotel", "rimini hotel domani"), ("il 10 gennaio mi opero a Bari, trovami un hotel", "hotel bari"), ("arrivo a Rimini il 2 gennaio e riparto il 4, trovami un hotel", "rimini 2 gennaio hotel"), ("mi separo e il 5 gennaio vado a Roma, che treno prendo da Lecce?", "treno lecce roma"),
                     ("sabato vado a Bologna dal mio oncologo, trovami un hotel", "hotel bologna"), ("domani accompagno Ines all'intervento a Bologna, trovami un hotel", "hotel bologna"), ("trovami un hotel a Bari che lunedì vado dallo psichiatra", "hotel bari lunedi")):
    x = S._liscio(smista.al_motore(frase, frase, []))
    ver(all(w in x for w in vuole.split()) and not re.search(r"oper[oa]\b|separ|oncolog|psichiatr|intervent|ines", x), f"il posto e il giorno restano: {frase}", x)
for frase, q, serve in (("quanto costa il test del dna?", "test del dna prezzo", "dna"), ("cerco i farmaci che devo prendere per la pressione alta", "farmaci pressione alta", "pressione"), ("trovami uno psichiatra a Lecce", "psichiatra Lecce", "psichiatra"), ("sono in sedia a rotelle, che hotel accessibili ci sono a Rimini?", "hotel accessibili sedia a rotelle Rimini", "rotelle"),
                        ("mi sono rotto una gamba, posso prendere l'aereo?", "gamba rotta aereo", "gamba"), ("quali film ci sono con Marco Verdolini?", "film con Marco Verdolini", "marco verdolini"), ("che concerti ci sono con Ines Verdolini a Lecce?", "concerti Ines Verdolini Lecce", "ines verdolini"), ("di chi è il numero 0832 123456?", "0832 123456", "0832 123456")):
    ver(serve in S._liscio(smista.al_motore(q, frase, [])), f"qui è quello che vuole sapere, e resta: {frase}", smista.al_motore(q, frase, []))

# ------------------------------------------------------------------ 6. i testi enormi non bloccano
for nome, testo in (("righe", "sono incinta, " * 9000), ("spazi", "ho" + " " * 90000 + "un cane"), ("numeri", "siamo in " + "4 " * 40000), ("una parola", "vado" + "a" * 90000), ("domande", "che ristoranti ci sono? " * 5000)):
    ora = time.perf_counter()
    S.divisa(testo), S._dipende_da_lui(testo[:20000]), S._di_lui(testo[:20000]), S._in_quanti(testo), S.di_prima(testo[:20000], "che ristoranti ci sono?"), S._dov_era(testo, "dove si mangia?"), S._SI_ACCUSA.search(testo)
    ver(time.perf_counter() - ora < 3, f"testo enorme ({nome}): {time.perf_counter() - ora:.2f} s")

esci()
