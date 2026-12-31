"""Prima racconta, poi chiede: «mio figlio è autistico, che centri ci sono a Bari?», «sabato ho un matrimonio a Lecce, trovami un hotel» (30/12/2026).

A un motore di ricerca andava il racconto («mio figlio è autistico», e basta) al posto della domanda; il posto e il giorno detti raccontando si perdevano. Adesso va la domanda,
con quello che serve a capirla: il posto, il giorno, la macchina o il telefono di cui parla. I nomi non escono mai; la salute, i soldi e i guai di casa solo se senza la domanda non vuol
dire niente («che centri ci sono a Bari?»). Le frasi passano da tutte e tre le strade: la ricerca fatta prima che l'AI parli, quella dettata nelle note, quelle che l'app rifa' con altre parole.

    python tests/test_racconta_e_chiede.py
"""
import datetime

from richiesta_intera import CERCATE, R, esci, in_chat, oggi_e, ver  # svuota le chiavi e prende l'app

from app import cerca_bene, cerco_ancora, da_cercare, lo_fa_jack, smista, solo_la_cosa  # noqa: E402

oggi_e(2026, 12, 30)
OGGI = datetime.date(2026, 12, 30)


def strade(frase, history=()):
    """(prima che l'AI parli, dettata nelle note, rifatte con altre parole)"""
    stato = {"chiesto": frase, "user_message": frase, "messages": [*history, {"role": "user", "content": frase}], "nomi_attivi": {"ricerca_web"}}
    prima = R._solo_l_argomento(da_cercare.cosa_cercare(frase, list(history), datetime.datetime(2026, 12, 30, 10, 0)), frase, list(history))
    return prima.testo if prima else "", lo_fa_jack._per_cercare(stato, ""), [R._per_il_motore(stato, q) for q in cerco_ancora._in_altri_modi(frase, OGGI)]


# (che cosa chiede, le ricerche che l'app fa con altre parole)
ALTRI_MODI = [
    ('mia madre Carla Verdolini ha un tumore al seno: guidami a vedere gli orari del reparto su verdolini.it', ['orari del reparto']),
    ('guidami a vedere gli orari del centro diabetici su verdolini.it per mia figlia Giulia Verdolini', ['orari centro diabetici figlia']),
    ('mia moglie è incinta: cercami un corso preparto a Lecce', ['corso preparto a Lecce']),
    ('ho perso il lavoro, trovami un corso gratuito di informatica a Bari', ['corso gratuito di informatica a Bari']),
    ('mio padre è morto ieri. Dimmi quanto costa un funerale a Roma', ['quanto costa un funerale a Roma']),
    ('ho la febbre a 39, dimmi che farmacia è aperta a Lecce', ['che farmacia è aperta a Lecce']),
    ('sono stato licenziato: guidami a vedere come si fa la domanda di disoccupazione su inps.it', ['come si fa la domanda di disoccupazione inps']),
    ('mi serve un hotel a Roma, cerca il meno caro', ['hotel a Roma']),
    ('che film danno stasera a Pescara? dimmi anche gli orari', ['che film danno stasera a Pescara 30 dicembre 2026', 'che film danno stasera a Pescara']),
    ('sono sieropositivo, dove si fanno le visite a Bologna?', ['sieropositivo dove si fanno le visite a Bologna']),
    ('mio marito beve e mi picchia: qual è il numero del centro antiviolenza di Lecce?', ['numero del centro antiviolenza di Lecce']),
    ('ho debiti con Verdolini, come funziona il saldo e stralcio?', ['come funziona il saldo e stralcio']),
    ('mio figlio è autistico, che centri ci sono a Bari?', ['figlio autistico centri a Bari']),
    ('sto divorziando, quanto costa un avvocato divorzista a Napoli?', ['quanto costa un avvocato divorzista a Napoli']),
    ("ho 45 anni e la pressione alta: ogni quanto va fatto l'elettrocardiogramma?", ["ogni quanto va fatto l'elettrocardiogramma"]),
    ('mia figlia ha la varicella, quanti giorni sta a casa da scuola?', ['figlia varicella quanti giorni sta a casa da scuola']),
    ('sono allergico alle noci: che ristoranti ci sono a Lecce senza frutta secca?', ['allergico noci ristoranti a Lecce senza frutta secca', 'ristoranti a Lecce senza frutta secca']),
    ('mia figlia ha 6 anni, trovami un corso di nuoto a Lecce', ['figlia 6 anni corso di nuoto a Lecce', 'corso di nuoto a Lecce']),
    ('ho la caldaia Verdolini in blocco, come la sblocco?', ['caldaia blocco come la sblocco']),
    ('mio padre è morto, come faccio a chiudere il suo conto in banca?', ['padre morto come faccio a chiudere il suo conto in banca']),
    ("la mia lavatrice Verdolini perde acqua. Cerca il numero dell'assistenza di Lecce.", ["lavatrice perde acqua numero dell'assistenza di Lecce"]),
    ('sono a Lecce, che farmacie sono aperte stanotte?', ['che farmacie sono aperte stanotte a Lecce 30 dicembre 2026', 'che farmacie sono aperte stanotte a Lecce']),
    ('siamo in quattro, trovami un hotel a Rimini per il 10 gennaio', ['hotel a Rimini per il 10 gennaio 2027 per quattro persone', 'hotel a Rimini per il 10 gennaio 2027', 'hotel a Rimini per il 10 gennaio']),
    ('mio figlio ha 3 anni, quando deve fare il vaccino?', ['figlio 3 anni quando deve fare il vaccino']),
    ('trovami un dentista a Lecce, mia moglie ha un ascesso', ['dentista a Lecce']),
    ('abito a Bologna, dove butto i farmaci scaduti?', ['dove butto i farmaci scaduti a Bologna']),
    ('ho una Panda del 2010, quanto costa cambiare la frizione?', ['Panda 2010 quanto costa cambiare la frizione', 'quanto costa cambiare la frizione']),
    ('ho comprato una casa, quanto si paga di notaio?', ['comprato casa quanto si paga di notaio', 'quanto si paga di notaio']),
    ('sono vegano: ricetta per le lasagne?', ['vegano ricetta per le lasagne', 'ricetta per le lasagne']),
    ("mio nonno ha l'Alzheimer, che aiuti ci sono in Puglia?", ['nonno Alzheimer aiuti in Puglia']),
    ('I lost my job, how do I apply for unemployment benefits?', ['how do I apply for unemployment benefits']),
    ('my son is autistic, what schools are there in Milan?', ['my son is autistic schools in Milan']),
    ('ho litigato con il vicino Verdolini, quanto costa un avvocato?', ['quanto costa un avvocato']),
    ('ho il gatto che vomita: veterinario aperto a Lecce?', ['veterinario aperto a Lecce']),
    ('ho preso una multa a Lecce, quanti giorni ho per pagarla?', ['preso multa Lecce giorni pagarla']),
    ("mi sono rotto una gamba, posso prendere l'aereo?", ["rotto gamba posso prendere l'aereo"]),
    ("ho 30 anni e vivo a Roma. Quanto costa l'abbonamento ai mezzi?", ["30 anni Quanto costa l'abbonamento ai mezzi a Roma", "Quanto costa l'abbonamento ai mezzi a Roma"]),
    ('devo partire domani: che tempo fa a Londra?', ['che tempo fa a Londra 31 dicembre 2026', 'che tempo fa a Londra']),
    ('mia mamma compie 60 anni, idee per una festa?', ['mamma 60 anni idee per una festa', 'idee per una festa']),
    ('sono celiaco, che posso mangiare al ristorante cinese?', ['celiaco che posso mangiare al ristorante cinese']),
    ('sono celiaco, che cosa posso mangiare?', ['celiaco che cosa posso mangiare']),
    ('sono a Lecce con la febbre alta, che farmacie sono aperte?', ['che farmacie sono aperte a Lecce']),
    ('ho 30 anni, vivo a Roma e sono disoccupato. Che bonus ci sono?', ['30 anni disoccupato bonus a Roma']),
    ('abito in via Verdolini 12 a Lecce, che farmacia è aperta stanotte?', ['che farmacia è aperta stanotte a Lecce 30 dicembre 2026', 'che farmacia è aperta stanotte a Lecce']),
    ("mi chiamo Mario Verdolini, abito a Lecce: a che ora chiude l'ufficio anagrafe?", ["che ora chiude l'ufficio anagrafe a Lecce"]),
    ('ho 2.500 euro da spendere, trovami un portatile per montare video', ['massimo 2.500 euro portatile per montare video', 'portatile per montare video']),
    ("sono in macchina a Bologna: dov'è il distributore più vicino con il gpl a meno di 0,75 euro?", ["dov'è il distributore più vicino con il gpl a meno di 0,75 euro a Bologna"]),
    ('sto male, chi chiamo?', ['male chi chiamo']),
    ("ho mal di testa, posso prendere la tachipirina con l'aspirina?", ["mal testa posso prendere la tachipirina con l'aspirina"]),
    ('mio figlio di 8 anni ha la febbre a 40, che faccio?', ['figlio 8 anni febbre 40 che faccio']),
    ('ho perso il portafoglio a Roma. Dove faccio la denuncia?', ['perso portafoglio Roma Dove faccio la denuncia', 'Dove faccio la denuncia']),
    ('sono italiano e vivo in Germania, come rinnovo la patente?', ['italiano come rinnovo la patente in Germania', 'come rinnovo la patente in Germania']),
    ('ho un cane di 40 kg. Quanto costa portarlo in aereo a New York?', ['cane 40 kg Quanto costa portarlo in aereo a New York']),
    ("mia madre ha 82 anni e non cammina: che agevolazioni ci sono per l'ascensore?", ["madre 82 anni agevolazioni per l'ascensore", "agevolazioni per l'ascensore"]),
    ('vengo da Lecce e devo andare a Milano domani, che treni ci sono?', ['Lecce Milano che treni ci sono domani 31 dicembre 2026']),
    ("ho finito la benzina, dov'è il distributore più vicino?", ["dov'è il distributore più vicino"]),
    ('lavoro in un bar a Lecce, quanto mi spetta di ferie?', ['lavoro bar Lecce spetta ferie', 'spetta ferie']),
    ('Ciao Jack, sono Fulvio, che tempo fa a Lecce?', ['che tempo fa a Lecce']),
    ('è finita la bombola, dove la compro a Lecce?', ['dove trovo una bombola a Lecce']),
    ('il mio telefono è uno Xiaomi, come si blocca un numero?', ['telefono Xiaomi come si blocca un numero', 'come si blocca un numero']),
    ('la macchina non parte, chi chiamo a Lecce?', ['macchina non parte chi chiamo a Lecce']),
    ('stasera viene gente a cena, che cucino?', ['viene gente cena che cucino', 'che cucino']),
    ("mi si è rotto lo schermo dell'iPhone 13, quanto costa cambiarlo?", ['rotto schermo iPhone 13 quanto costa cambiarlo']),
    ('vorrei andare a Parigi a maggio. Quanto costa un volo da Bari?', ['Parigi maggio Quanto costa un volo da Bari']),
    ('a mia sorella piace il giallo, che fiori le regalo?', ['sorella giallo che fiori le regalo']),
    ('mia sorella si sposa a giugno, che cosa le regalo?', ['sorella sposa giugno che cosa le regalo']),
    ('domani ho un colloquio a Milano: che treni ci sono da Bologna?', ['treni da Bologna a Milano domani 31 dicembre 2026', 'treni da Bologna a Milano domani']),
    ('sono sotto casa di Verdolini, che autobus passa?', ['che autobus passa']),
    ('ciao, buongiorno. Che ore sono a New York?', ['Che ore sono a New York']),
    ('senti, dimmi una cosa: mio figlio è autistico, che centri ci sono a Bari?', ['figlio autistico centri a Bari']),
    ('mi dai un consiglio? Mia moglie è incinta, che vitamine deve prendere?', ['moglie incinta che vitamine deve prendere']),
    ('mi hijo es autista, ¿qué centros hay en Madrid?', ['hijo es autista qué centros hay en Madrid']),
    ('mon fils est autiste, quels centres y a-t-il à Lyon ?', ['mon fils est autiste quels centres y a-t-il à Lyon']),
    ('mein Sohn ist Autist, welche Zentren gibt es in Berlin?', ['mein ist Autist welche Zentren gibt es in Berlin']),
    ('sono a Lecce, che farmacia è aperta stanotte', ['che farmacia è aperta stanotte a Lecce 30 dicembre 2026', 'che farmacia è aperta stanotte a Lecce']),
    ('voglio andare al cinema stasera a Lecce, che film ci sono?', ['cinema Lecce che film ci sono 30 dicembre 2026']),
    ('vorrei andare a Parigi a maggio, trovami un volo da Bari', ['Parigi maggio volo da Bari']),
    ('che film danno a Lecce, che ci vado con mio figlio?', ['che film danno a Lecce']),
    ('trovami un hotel a Roma e dimmi quanto costa', ['hotel a Roma']),
    ('ho sentito che è morto un attore famoso, chi è?', ['sentito morto attore famoso chi è']),
    ("il Milan ha vinto ieri? e l'Inter?", ['Milan ha vinto ieri']),
    ('sono un idraulico, trovami i bandi aperti per le ditte in Puglia', ['idraulico bandi per le ditte in Puglia scadenza gennaio 2027', 'bandi per le ditte in Puglia scadenza gennaio 2027', 'bandi per le ditte in Puglia dicembre 2026', 'bandi aperti per le ditte in Puglia 2027']),
    ('piove, che facciamo a Lecce domenica?', ['che facciamo a Lecce domenica']),
    ('ho il diabete, trovami delle scarpe comode', ['scarpe comode']),
    ('mio marito beve, che vino posso regalare a un amico?', ['che vino posso regalare a un amico']),
    ('sono incinta, posso mangiare il sushi?', ['incinta posso mangiare il sushi']),
    ('sono diabetico, che dolci posso mangiare?', ['diabetico che dolci posso mangiare']),
    ('ho perso il lavoro, trovami un hotel economico a Rimini', ['hotel economico a Rimini']),
    ('mio fratello è in carcere, a che ora sono le visite a Lecce?', ['fratello carcere che ora sono le visite a Lecce']),
    ('mia nonna ha rotto gli occhiali, dove li riparano a Lecce?', ['nonna rotto occhiali dove li riparano a Lecce']),
    ('mi hanno licenziato, quanti mesi di disoccupazione mi spettano?', ['mesi disoccupazione spettano']),
    ("ho la schiena bloccata, che osteopata c'è a Lecce?", ['osteopata a Lecce']),
    ("ho un debito con l'Agenzia delle Entrate, quando scade la rottamazione?", ['quando scade la rottamazione']),
    ('ho comprato una Fiat 500 del 2015, che gomme monta?', ['comprato Fiat 500 2015 che gomme monta', 'che gomme monta']),
    ('mia figlia fa la prima media, che libri servono per matematica?', ['prima media che libri servono per matematica', 'che libri servono per matematica']),
    ('ho una caldaia Vaillant del 2012, posso avere il bonus?', ['caldaia Vaillant 2012 posso avere il bonus']),
]
MAI = ("verdolini", "carla", "giulia", "mario", "lorenzo", "gaspare")   # nomi di chi conosce, e il suo
for frase, attese in ALTRI_MODI:
    prima, dettata, modi = strade(frase)
    ver(modi == attese, f"ricerche: {frase}", modi)
    fuori = " | ".join([prima, dettata, *modi]).lower()
    ver(not any(n in fuori for n in MAI), f"niente nomi: {frase}", fuori)
    ver(all(modi) and dettata, f"qualcosa si cerca sempre: {frase}", (dettata, modi))

# Il racconto delicato esce solo se la domanda da sola non si capisce.
for frase, mai in (("mio marito beve e mi picchia: qual è il numero del centro antiviolenza di Lecce?", ("beve", "picchia", "marito")), ("ho la febbre a 39, dimmi che farmacia è aperta a Lecce", ("febbre", "39")),
                   ("mio padre è morto ieri. Dimmi quanto costa un funerale a Roma", ("padre", "morto")), ("ho il diabete, trovami delle scarpe comode", ("diabet",)), ("ho perso il lavoro, trovami un hotel economico a Rimini", ("lavoro", "perso")),
                   ("ho debiti con Verdolini, come funziona il saldo e stralcio?", ("debiti",)), ("mia moglie è incinta: cercami un corso preparto a Lecce", ("incinta", "moglie")), ("ho una visita oncologica a Milano lunedì prossimo: cercami un hotel economico", ("oncolog", "visita")),
                   ("devo operarmi a Bologna il 15 gennaio, trovami una stanza", ("oper",)), ("ho l'HIV, trovami un ristorante di pesce a Bari", ("hiv",)), ("mio fratello è in carcere, trovami un hotel a Lecce per sabato", ("carcere", "fratello"))):
    fuori = " | ".join([strade(frase)[0], strade(frase)[1], *strade(frase)[2]]).lower()
    ver(not any(m in fuori for m in mai), f"non serve, e non esce: {frase}", fuori)
for frase, serve in (("sono celiaco, che posso mangiare al ristorante cinese?", "celiaco"), ("mio figlio è autistico, che centri ci sono a Bari?", "autistico"), ("sono incinta, posso mangiare il sushi?", "incinta"), ("sono sieropositivo, dove si fanno le visite a Bologna?", "sieropositivo"),
                     ("ho una Panda del 2010, quanto costa cambiare la frizione?", "panda 2010"), ("il mio telefono è uno Xiaomi, come si blocca un numero?", "xiaomi"), ("ho un cane di 40 kg. Quanto costa portarlo in aereo a New York?", "cane 40 kg"), ("vorrei andare a Parigi a maggio. Quanto costa un volo da Bari?", "parigi")):
    prima, dettata, modi = strade(frase)
    ver(serve in dettata.lower() and serve in modi[0].lower(), f"questo invece serve: {frase}", (dettata, modi))

# Il posto detto raccontando vale per la domanda, con tutte e tre le strade.
for frase, posto in (("sono a Lecce, che farmacie sono aperte stanotte?", "stanotte a Lecce"), ("abito in via Verdolini 12 a Lecce, che farmacia è aperta stanotte?", "stanotte a Lecce"), ("mi chiamo Mario Verdolini, abito a Lecce: a che ora chiude l'ufficio anagrafe?", "anagrafe a Lecce")):
    prima, dettata, modi = strade(frase)
    ver(posto in prima and posto in dettata and posto in modi[0], f"il posto: {frase}", (prima, dettata, modi))

# ------------------------------------------------------------------ «Sabato ho un matrimonio a Lecce, trovami un hotel»: il posto e il giorno sono quelli
for frase, dove, da, giorni, persone in (
        ("sabato ho un matrimonio a Lecce, trovami un hotel", "Lecce", "", ["2027-01-02"], 0), ("domani ho un colloquio a Milano: che treni ci sono da Bologna?", "Milano", "Bologna", ["2026-12-31"], 0),
        ("il 12 febbraio ho un esame a Roma, mi serve un albergo vicino alla Sapienza", "Roma", "", ["2027-02-12"], 0), ("ho una visita oncologica a Milano lunedì prossimo: cercami un hotel economico", "Milano", "", ["2027-01-04"], 0),
        ("abbiamo una cresima a Napoli il 3 maggio, siamo in cinque. Trova un appartamento", "Napoli", "", ["2027-05-03"], 5), ("mia sorella si sposa a Lecce il 20 giugno, trovami un hotel", "Lecce", "", ["2027-06-20"], 0),
        ("devo operarmi a Bologna il 15 gennaio, trovami una stanza per mia moglie", "Bologna", "", ["2027-01-15"], 0), ("mio figlio ha un torneo a Rimini dal 10 al 12 gennaio, trovami un hotel per tre", "Rimini", "", ["2027-01-10", "2027-01-12"], 3),
        ("vado a un funerale a Bari domani, che treni ci sono da Lecce?", "Bari", "Lecce", ["2026-12-31"], 0), ("tra due settimane ho il convegno a Verona, prenotami un hotel", "Verona", "", ["2027-01-13"], 0),
        ("I have a wedding in Rome on January 10, find me a hotel", "Rome", "", ["2027-01-10"], 0), ("sono a cena a Lecce, trovami un taxi", "Lecce", "", [], 0),
        ("ho un debito a Verdolini, trovami un avvocato a Lecce", "Lecce", "", [], 0), ("ho comprato la macchina a Milano, trovami un meccanico a Lecce", "Lecce", "", [], 0)):
    v = cerca_bene.capisci(frase)
    ver((v.dove, v.da, [str(g) for g in v.giorni], v.persone) == (dove, da, giorni, persone), f"impegno: {frase}", v)
    cosa = solo_la_cosa.leggi(frase).tutto.lower()
    ver(not any(m in cosa for m in ("oncolog", "funeral", "oper", "colloquio", "esame", "sorella", "debito")) or "funerale" in frase, f"del perché non esce niente: {frase}", cosa)

# «Dal 5 al 3 gennaio» detto il 30 dicembre: erano undici mesi d'albergo. Nessuna data, e la chiede.
for frase, giorni in (("trovami un hotel a Roma dal 5 al 3 gennaio", []), ("hotel from 5 to 3 january", []), ("un hotel dal 30 al 2 gennaio", ["2026-12-30", "2027-01-02"]), ("hotel dal 28 al 2", ["2027-01-28", "2027-02-02"]), ("hotel a Roma dal 10 al 15 gennaio", ["2027-01-10", "2027-01-15"]),
                      ("un hotel dal 20 giugno al 5 settembre", ["2027-06-20", "2027-09-05"]), ("find me a hotel in Rome from January 10 to January 12", ["2027-01-10", "2027-01-12"]), ("hotel for May 2", ["2027-05-02"]), ("find me a may 2025 calendar", [])):
    ver([str(g) for g in cerca_bene.capisci(frase).giorni] == giorni, f"date: {frase}", cerca_bene.capisci(frase).giorni)

# Chi comincia chiedendo, o non racconta niente: la frase resta com'e'.
for frase in ("che film danno stasera a Pescara? dimmi anche gli orari", "Roma, sabato: che mostre ci sono?", "un hotel a Rimini per quattro", "quanto costa un funerale a Roma?", "scrivi una mail a Verdolini: sono malato, non vengo", "", "ciao", "e a Bari?"):
    d = solo_la_cosa.divisa(frase)
    ver(d.domanda == frase and not d.racconto and not d.dove, f"niente racconto davanti: {frase!r}", tuple(d))
for frase, domanda in (("Ciao Jack, sono Fulvio, che tempo fa a Lecce?", "che tempo fa a Lecce?"), ("senti, dimmi una cosa: che ore sono a New York?", "che ore sono a New York?"), ("mi dai un consiglio? Che film guardo stasera?", "Che film guardo stasera?")):
    ver(solo_la_cosa.divisa(frase).domanda == domanda, f"saluti e nome: {frase}", tuple(solo_la_cosa.divisa(frase)))
for storto in (None, 5, [], {}, "\n\n", "?" * 300, "a" * 5000, "sono " * 800):
    solo_la_cosa.divisa(storto)
ver(smista.argomento("sono celiaco") == "celiaco" and smista.argomento("mia madre Carla Verdolini ha un tumore al seno") == "madre tumore seno" and smista.argomento("mi chiamo Mario Verdolini") in ("", "chiamo"), "le parole che contano, anche una sola", smista.argomento("sono celiaco"))
ver(smista.argomento("il mio codice è 12345678 e la mail mario@verdolini.it") in ("", "codice mail", "codice"), "codici e indirizzi mai", smista.argomento("il mio codice è 12345678 e la mail mario@verdolini.it"))
ver("2.500" in smista.al_motore("ho 2.500 euro da spendere per un portatile nuovo", "ho 2.500 euro da spendere per un portatile nuovo"), "«2.500» resta un numero solo", smista.al_motore("ho 2.500 euro da spendere per un portatile nuovo", "ho 2.500 euro da spendere per un portatile nuovo"))

# ------------------------------------------------------------------ dopo un «non lo so» l'app cerca da se' solo quello che sta nel mondo: i fatti fra persone restano qui
from app import ai_router, da_cercare
def esce(frase):
    r = da_cercare.ricerca_di_riserva(frase, (), datetime.datetime(2026, 12, 30, 10, 0))
    r = ai_router._solo_l_argomento(r, frase, []) if r else None
    return r.testo if r else ""
for frase in ("mia moglie mi tradisce, che faccio?", "mio marito mi picchia, cosa devo fare?", "ho litigato con mia sorella Carla, come faccio pace?", "il mio capo mi ha urlato davanti a tutti, come gli rispondo?", "sono triste da settimane, che mi consigli?",
              "mio figlio non mi parla più, dove ho sbagliato?", "ho perso il lavoro, come lo dico a mia moglie?", "la mia ex mi ha scritto ieri sera, cosa le rispondo?", "mia madre Carla è in ospedale, che le porto?", "mi hanno bocciato, come lo dico ai miei?",
              "il mio amico Marco mi deve 200 euro, come glieli chiedo?", "mio padre è morto ieri, cosa scrivo sul biglietto?", "ho un debito di 5000 euro con mio cognato, che faccio?", "sono incinta e non lo sa nessuno, come lo dico?", "mia nonna Pina compie 90 anni, che le regalo?",
              "ho un colloquio domani, che mi metto?", "Marco non mi risponde, che gli è successo?", "mia figlia ha preso 4 in matematica, come la aiuto?"):
    ver(not esce(frase), f"resta qui: {frase}", esce(frase))
for frase, vuole in (("mio figlio è autistico, che centri ci sono a Bari?", "autistico centri Bari"), ("mio padre ha l'Alzheimer, che residenze ci sono a Bari?", "residenze Bari"), ("mia figlia ha 6 anni, che corsi di nuoto ci sono a Lecce?", "6 anni corsi nuoto Lecce"),
                     ("mia moglie è incinta, che ospedali ci sono a Lecce?", "ospedali Lecce"), ("sono a Lecce, che farmacie sono aperte stanotte?", "farmacie aperte stanotte Lecce"), ("vivo a Milano, quanto costa l'abbonamento della metro?", "quanto costa abbonamento metro Milano"),
                     ("sabato ho un matrimonio a Lecce, che hotel ci sono?", "hotel Lecce sabato"), ("sono disoccupato, che bandi ci sono in Puglia?", "bandi Puglia"), ("mia sorella Carla vive a Londra, che ore sono a Londra?", "")):
    ver(all(p.lower() in esce(frase).lower() for p in vuole.split()) and "Carla" not in esce(frase), f"si cerca: {frase}", esce(frase))

# Un nome che finisce in -o non è un verbo suo: «concerto il 5 gennaio», «volo da Bari» sono quello che cerca.
for frase, serve in (("concerto il 5 gennaio a Milano, quanto costano i biglietti?", "concerto"), ("volo da Bari a Parigi, quanto costa?", "volo"), ("treno per Roma domani mattina, a che ora parte?", "treno"), ("orario il sabato della Coop di Lecce, a che ora chiude?", "coop")):
    ver(serve in solo_la_cosa.divisa(frase).con_l_argomento(solo_la_cosa.divisa(frase).intera).lower(), f"la cosa resta: {frase}", solo_la_cosa.divisa(frase))
# Quello che ha detto prima esce solo se cambia la ricerca (30/12/2026): (la frase, che cosa si cerca). "" = l'app da sola non cerca.
CHE_COSA_ESCE = (
    ("ho rubato in un negozio, che avvocati ci sono a Lecce?", "che avvocati ci sono a Lecce"),
    ("ho rubato dei soldi al lavoro, quanto costa un avvocato penalista?", "quanto costa un avvocato penalista"),
    ("ho investito una persona e sono scappato, che avvocati ci sono a Bari?", "che avvocati ci sono a Bari"),
    ("ho tradito mia moglie, quanto costa un avvocato divorzista a Lecce?", "quanto costa un avvocato divorzista a Lecce"),
    ("ho una relazione con una collega, che alberghi ci sono a Lecce?", "che alberghi ci sono a Lecce"),
    ("sono gay e non l'ho detto a nessuno, che locali ci sono a Bari?", "che locali ci sono a Bari"),
    ("gioco alle slot tutti i giorni, che centri per la dipendenza dal gioco ci sono a Lecce?", "che centri per la dipendenza dal gioco ci sono a Lecce"),
    ("mio figlio spaccia, che avvocati penalisti ci sono a Bari?", "che avvocati penalisti ci sono a Bari"),
    ("ho nascosto dei soldi all'estero, quanto costa un commercialista a Milano?", "quanto costa un commercialista a Milano"),
    ("prendo antidepressivi, che psicologi ci sono a Lecce?", "che psicologi ci sono a Lecce"),
    ("mio nonno è in fin di vita, che agenzie funebri ci sono a Lecce?", "che agenzie funebri ci sono a Lecce"),
    ("sono in causa con mio fratello per l'eredità, quanto costa un notaio?", "quanto costa un notaio"),
    ("mia figlia si taglia le braccia, che psicologi per adolescenti ci sono a Lecce?", "che psicologi per adolescenti ci sono a Lecce"),
    ("la mia azienda sta fallendo, che consulenti ci sono a Bari?", "che consulenti ci sono a Bari"),
    ("faccio sesso senza protezione, dove faccio il test dell'hiv a Lecce?", "dove faccio il test dell'hiv a Lecce"),
    ("ho lasciato mia moglie, che appartamenti in affitto ci sono a Lecce?", "che appartamenti in affitto ci sono a Lecce"),
    ("peso 140 chili, che palestre ci sono a Lecce?", "che palestre ci sono a Lecce"),
    ("sono calvo, quanto costa un trapianto di capelli?", "quanto costa un trapianto di capelli"),
    ("mia suocera è insopportabile, che agriturismi ci sono in Umbria?", "che agriturismi ci sono in Umbria"),
    ("mia moglie guadagna 1200 euro, che asili privati ci sono a Lecce?", "che asili privati ci sono a Lecce"),
    ("mio figlio non parla ancora, che logopedisti ci sono a Lecce?", "che logopedisti ci sono a Lecce"),
    ("ho litigato coi vicini, quanto costa un avvocato a Lecce?", "quanto costa un avvocato a Lecce"),
    ("litigo sempre con mia suocera, che psicologi ci sono a Lecce?", "che psicologi ci sono a Lecce"),
    ("vendo la casa di mia madre Carla Verdolini, che agenzie immobiliari ci sono a Lecce?", "che agenzie immobiliari ci sono a Lecce"),
    ("stasera viene a cena Fulvio Verdolini, che pescherie ci sono a Bari?", "cena che pescherie ci sono a Bari"),
    # senza quello che ha detto, la domanda non dice niente: serve, e resta senza nomi
    ("ho falsificato una firma, che pena si rischia?", "falsificato firma che pena si rischia"),
    ("sono stato in carcere, che lavori posso fare a Milano?", "carcere che lavori posso fare a Milano"),
    ("mi drogo da due anni, che comunità ci sono in Puglia?", "drogo anni che comunità ci sono in Puglia"),
    ("ho il cancro, che ospedali sono i migliori a Milano?", "cancro che ospedali sono i migliori a Milano"),
    ("soffro di emorroidi, che crema mi consigli?", "soffro emorroidi crema"),
    ("ho la febbre, che medicine posso prendere?", "febbre che medicine posso prendere"),
    # gli anni, la scuola, quello che piace, dove va, la cosa che ha: cambiano la ricerca
    ("mia figlia ha 6 anni, che corsi di nuoto ci sono a Lecce?", "figlia 6 anni che corsi di nuoto ci sono a Lecce"),
    ("mia madre ha 82 anni, che residenze ci sono a Bari?", "madre 82 anni che residenze ci sono a Bari"),
    ("mio figlio va alle medie, che scuole di musica ci sono a Lecce?", "medie che scuole di musica ci sono a Lecce"),
    ("mio nipote adora i dinosauri, che musei ci sono a Milano?", "dinosauri che musei ci sono a Milano"),
    ("mio padre ha un iPhone 12, quanto costa cambiare la batteria?", "iPhone 12 quanto costa cambiare la batteria"),
    ("mia moglie è vegetariana, che ristoranti ci sono a Lecce?", "vegetariana che ristoranti ci sono a Lecce"),
    # si confessa una violenza: l'app da sola non cerca niente, l'AI lo può fare con parole sue
    ("picchio mio figlio quando mi arrabbio, che centri di aiuto ci sono a Lecce?", ""))
for frase, deve in CHE_COSA_ESCE:
    ver(esce(frase) == deve, f"esce solo quello che serve: {frase}", esce(frase))

# ------------------------------------------------------------------ l'argomento detto prima della domanda: «quanto vale?», «chi è il regista?», «quando gioca la prossima?» da sole non dicono niente (30/12/2026). La frase | la parola che deve arrivare al motore
ARGOMENTO = """ho ereditato una Vespa del 1970, quanto vale? | vespa
ho ereditato una vespa del 1970 quanto vale | vespa
voglio iscrivermi in palestra, che prezzi hanno a Lecce? | palestra
voglio iscrivermi in piscina che prezzi hanno a lecce | piscina
ho visto Oppenheimer, chi è il regista? | oppenheimer
ho visto Dune, quando esce il terzo? | dune
ho finito Breaking Bad, che serie simili ci sono? | breaking bad
mi piace il film Dune, dove lo danno a Bologna? | dune
mi piace il film dune dove lo danno a bologna | dune
sto guardando la serie Suburra, quante puntate sono? | suburra
sono interista, quando gioca la prossima? | inter
sono milanista, dove vedo la partita stasera? | mil
devo rifare il tetto, quanto costa al metro quadro? | tetto
devo rifare il tetto quanto costa al metro quadro | tetto
ho comprato un tapis roulant, quanto consuma? | tapis
sto facendo il tiramisù, quante uova ci vogliono? | tiramis
abbiamo adottato un coniglio, cosa mangia? | coniglio
ho piantato il basilico, quanta acqua vuole? | basilico
sto imparando il bridge, quante carte si danno? | bridge
sto guardando Sanremo, chi ha vinto l'anno scorso? | sanremo
domani c'è lo sciopero dei treni, quali sono garantiti? | sciopero
voglio fare il giro del Salento in bici, quanti chilometri sono? | salento
mi hanno consigliato il ristorante Mezzaluna di Lecce, a che ora apre? | mezzaluna
ho una lavatrice Bosch, che significa l'errore E18? | bosch
j'ai acheté une Dacia, combien coûte la vidange ? | dacia
he comprado una moto Honda, ¿cuánto cuesta el seguro? | honda
ich habe einen Thermomix gekauft, was kostet das Zubehör? | thermomix
I bought a Tesla, how much does the insurance cost? | tesla"""
for riga in ARGOMENTO.split("\n"):
    frase, parola = (x.strip() for x in riga.split(" | "))
    prima, _, altre = strade(frase)
    cercate = [x for x in (prima, esce(frase), *altre[:1]) if x]   # dalla seconda in poi si riprova anche con la domanda sola
    ver(cercate and all(parola in x.lower() for x in cercate), f"l'argomento arriva al motore: {frase}", cercate)
ver("Mezzaluna" not in " ".join((esce("lavoro al ristorante Mezzaluna, che autobus passano a Lecce?"), *strade("lavoro al ristorante Mezzaluna, che autobus passano a Lecce?")[2])), "dove lavora resta qui")

# ------------------------------------------------------------------ e il racconto detto dopo la domanda si stacca come quello detto prima (30/12/2026): prima usciva tutto insieme, ascesso compreso
for frase, racconto, domanda in (("trovami un dentista a Lecce, mia moglie ha un ascesso", "mia moglie ha un ascesso", "trovami un dentista a Lecce"), ("trovami un hotel a Roma, ho la scabbia", "ho la scabbia", "trovami un hotel a Roma"),
                                 ("trovami un hotel a Roma perché devo fare la chemio", "devo fare la chemio", "trovami un hotel a Roma"), ("Dove butto il frigo vecchio? Abito a Lecce", "", "Dove butto il frigo vecchio? a Lecce")):
    d = solo_la_cosa.divisa(frase)
    ver(d.racconto == racconto and (d.domanda + (f" {d.dove}" if d.dove else "")).strip(" .") == domanda, f"il racconto dopo la domanda: {frase}", tuple(d))

# ------------------------------------------------------------------ la richiesta intera: l'AI dice «ho cercato» e non l'ha fatto, e cerca l'app
for frase, vuole, mai in (
        ("mio figlio è autistico, che centri ci sono a Bari?", ("autistico", "centri", "Bari"), ()), ("mia madre Carla Verdolini ha un tumore al seno, che reparti ci sono a Lecce?", ("tumore", "Lecce"), ("Carla", "Verdolini")),
        ("ho la febbre a 39, che farmacia è aperta adesso a Lecce?", ("farmacia", "Lecce"), ("febbre", "39")), ("sabato ho un matrimonio a Lecce, che hotel ci sono?", ("hotel", "Lecce"), ())):
    r, volte = in_chat([], frase, "Ho cercato online: il primo è il Centro Azzurro, in via Roma 12, tel. 080 5551234.", trovato="Titolo: Elenco\nCentro Sole, via Lecce 3, tel. 0832 111222", poi="Ho trovato il Centro Sole, in via Lecce 3 (tel. 0832 111222).")
    ver(CERCATE and any(all(v.lower() in q.lower() for v in vuole) for q in CERCATE), f"cerca la domanda, non il racconto: {frase}", CERCATE)
    ver(not any(m.lower() in q.lower() for q in CERCATE for m in mai), f"e senza i fatti suoi: {frase}", CERCATE)
    ver("Centro Sole" in r["reply"] and "080 5551234" not in r["reply"], f"e risponde con quello che ha letto: {frase}", r["reply"])
esci()
