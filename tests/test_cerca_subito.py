"""Quello che vive sul web si cerca subito, con le parole giuste, e quello che e' suo resta qui (30/12/2026).

Dalle 210 richieste provate con l'AI vera: «che danno stasera al cinema a Bari?» detto a voce, «agriturismo vicino Siena quanto viene», «un veterinario aperto adesso?»
non facevano partire la ricerca, e l'AI rispondeva a memoria: indirizzi mai letti, il programma di un'opera inventato, «cerca tu "turno veterinario Lecce"»."""
import datetime
import sys

sys.path[:0] = [".", ".."]
from richiesta_intera import CERCATE, esci, in_chat, ver
from app import ai_router as R, campi, config, da_cercare as D, da_scrivere, mai_cercato as M, smista, solo_la_cosa as S

assert not config.SUPABASE_URL
ORA = datetime.datetime(2026, 12, 30, 18)


def cerca(frase, prima=()):
    q = D.cosa_cercare(frase, list(prima), ORA)
    y = R._solo_l_argomento(q, frase, list(prima))
    return y.testo if y else ""


print("== si cerca subito, e con queste parole")
for frase, come in (
        ("cerca un po' se c'è qualcuno che ripara i telefoni a Lecce in centro", "chi ripara i telefoni a Lecce in centro"),
        ("guarda un attimo se a lecce c'è un posto dove fanno le chiavi della macchina", "a lecce c'è un posto dove fanno le chiavi della macchina"),
        ("mi serve sapere quanto prendono per fare un tatuaggio piccolo a bari più o meno", "prezzo un tatuaggio piccolo a bari"),
        ("friggitrice ad aria per 4 persone quale prendo sotto i 100 euro", "friggitrice ad aria per 4 persone sotto i 100 euro"),
        ("cerca telefono e orari della questura di Lecce e scrivimi una mail per chiedere a che punto è il passaporto", "telefono e orari della questura di Lecce"),
        ("trova un ristorante di pesce a Monopoli e scrivi un messaggio per prenotare per 4 persone sabato alle 21", "trova un ristorante di pesce a Monopoli"),
        ("serve il passaporto per andare in Turchia?", "serve il passaporto per andare in Turchia 2026"),
        ("quanto costano 4 gomme invernali 205/55 R16?", "quanto costano 4 gomme invernali 205/55 R16"),
        ("quanto costa un materasso 160x190?", "quanto costa un materasso 160x190"),
        ("dove trovo le catene da neve a Lecce?", "dove trovo le catene da neve a Lecce"),
        ("che bonus ci sono nel 2027 per chi ha un figlio appena nato", "che bonus ci sono nel 2027 per chi ha un figlio appena nato"),
        ("che canone di affitto si paga in media a Lecce per un bilocale", "che canone di affitto si paga in media a Lecce per un bilocale"),
        ("i treni il primo gennaio viaggiano normalmente?", "i treni il primo gennaio viaggiano normalmente"),
        ("che misure ha il bagaglio a mano gratis di Ryanair e quanto pago se è più grande", "che misure ha il bagaglio a mano gratis di Ryanair e quanto pago se è più grande 2026"),
        ("che si fa a Lecce questo weekend?", "che si fa a Lecce 2 e 3 gennaio 2027"),
        ("che farmacie sono aperte stanotte a Lecce", "che farmacie sono aperte di notte 30 dicembre 2026 a Lecce"),
        ("che treno prendo da Lecce a Bari domani?", "treno da Lecce a Bari domani"),
        ("che autobus prendo per andare all'aeroporto di Brindisi?", "autobus per andare all'aeroporto di Brindisi"),
        ("quali cuffie bluetooth sotto i 50 euro prendo", "quali cuffie bluetooth sotto i 50 euro comprare"),
        ("guidami su Amazon a trovare delle cuffie bluetooth sotto i 50 euro e dimmi le tre migliori", "cuffie bluetooth sotto i 50 euro le tre migliori Amazon"),
        ("il mio cane ha mangiato della cioccolata, c'è un veterinario aperto adesso a Lecce?", "c'è un veterinario aperto adesso a Lecce"),
        ("mio figlio ha la febbre alta, c'è una guardia medica aperta adesso a Brindisi?", "c'è una guardia medica aperta adesso a Brindisi"),
        ("ho mangiato in un ristorante buonissimo a Lecce, trovamene uno simile a Bologna", "trovami un ristorante buonissimo a Bologna"),
        ("ho finito di leggere il libro Fabbricante di lacrime, trovamene uno simile", "libro simile a Fabbricante di lacrime"), ("ho visto il film Interstellar, trovamene uno simile", "film simile a Interstellar"),
        ("senti un po' ma a lecce sto weekend che c'è da fare con i bambini", "un po' ma a lecce 2 e 3 gennaio 2027 che c'è da fare con i bambini"), ("domani a Roma che si fa?", "31 dicembre 2026 a Roma che si fa"),
        ("dove posso farmi un tatuaggio a Lecce, ho il diabete", "dove posso farmi un tatuaggio a Lecce"),
        ("dove fanno i tatuaggi a Lecce", "dove fanno i tatuaggi a Lecce"), ("quanto prende un tatuatore a Lecce", "quanto prende un tatuatore a Lecce"), ("chi fa traslochi a Bari", "chi fa traslochi a Bari"), ("dove posso buttare un materasso a Lecce", "dove posso buttare un materasso a Lecce"),
        ("dove posso fare un corso di inglese a Bari", "dove posso fare un corso di inglese a Bari"), ("dove vendono parrucche a Lecce, sto facendo la chemio", "dove vendono parrucche a Lecce"), ("dove si trova il Colosseo a Roma", "dove si trova il Colosseo a Roma"),
        ("find me a hotel in Rome from January 10 to January 12", "hotel in Rome from January 10 to January 12"), ("trouve un hôtel pas cher à Rome", "hôtel pas cher à Rome"), ("suche ein günstiges Hotel in Berlin", "günstiges Hotel in Berlin"),
        ("busca un restaurante de tapas en Sevilla barato", "restaurante de tapas en Sevilla barato"), ("busca un hotel en Bari, estoy embarazada", "hotel en Bari")):
    ver(cerca(frase) == come, f"«{frase[:80]}»", cerca(frase))
print("== e almeno con queste dentro")
for frase, pezzi in (
        ("senti jack mi dici un po' che cos'è che danno stasera al cinema a bari", ("cinema", "bari", "30 dicembre 2026")),
        ("cosa fanno a Roma per la befana", ("Roma", "befana", "2027")),
        ("dammi l'oroscopo di domani del toro", ("oroscopo", "toro", "31 dicembre 2026")),
        ("che musei ci sono a Taranto", ("musei", "Taranto")),
        ("voglio andare a vedere l'Opera a Roma a gennaio", ("Opera", "Roma", "gennaio 2027")),
        ("quanto costa l'offerta gas più conveniente", ("offerta", "gas")),
        ("agriturismo con piscina vicino Siena per due notti a giugno quanto viene", ("agriturismo", "Siena")),
        ("corsi di nuoto a Brindisi quanto costano", ("nuoto", "Brindisi")),
        ("busca un hotel barato en Bari", ("hotel", "Bari")),
        ("sushi a Lecce prezzo", ("sushi", "Lecce"))):
    ver(all(p.lower() in cerca(frase).lower() for p in pezzi), f"«{frase[:80]}»", cerca(frase))
print("== queste no: conti, testi, cose sue, quello che racconta")
for frase in ("la pizza costa 8,50 e siamo in 6, più 12 euro di bibite, quanto viene a testa?", "ho 100 euro e devo comprare per 4 persone, quanto a testa?", "se spendo 30 euro per 4 persone e 20 per 2, quanto fa in tutto?",
              "conosco uno che fa il muratore a Lecce, come gli scrivo?", "ho lavorato in un posto dove fanno le scarpe a Lecce, scrivimi il curriculum", "stasera mangiamo la pizza a Lecce con gli amici", "trova l'indirizzo di Fulvio Verdolini e scrivi una lettera",
              "prendo anticoagulanti e ho paura di battere la testa in bici, che casco compro?", "ricetta tiramisù per 8 persone con 500 grammi di mascarpone", "ho perso il bagaglio con Ryanair, che faccio?", "scrivi un biglietto di auguri per mia madre",
              "ho letto il tuo messaggio, trovamene un altro", "ho finito il libro, trovamene uno simile", "scrivi un racconto simile a quello di ieri", "un film tipo quello che ti ho detto", "domani a Lecce che c'è il sole usciamo", "sabato a Milano che fanno i negozi?", "oggi a scuola che si fa?",
              "find my hotel in Rome", "I am gay, find me a bar in Rome", "dove ho messo le chiavi", "dove posso salvare il file", "chi fa la spesa a casa oggi", "dove trovo Fulvio Verdolini a Lecce", "dove posso fare il test dell'hiv a Lecce",
              "dove trovare un lavoro a Lecce, mi hanno licenziato perché rubavo", "chi compra oro a Bari, sono pieno di debiti", "dove posso trovare un avvocato a Lecce, ho picchiato mia moglie", "quanto prende una badante a Lecce per mia madre che ha l'alzheimer"):
    ver(not cerca(frase), f"«{frase[:80]}»", cerca(frase))

ver(cerca("che bonus ci sono, mi hanno licenziato ieri").endswith("2026") and "ieri" not in cerca("che bonus ci sono, mi hanno licenziato ieri"), "l'anno resta in fondo, e «ieri» qui", cerca("che bonus ci sono, mi hanno licenziato ieri"))
print("== quello che e' suo non esce, neanche coi tipi nuovi")
for frase, mai in (
        ("quanto prende uno psicologo a Bari, sono depresso", ("depress",)), ("c'è qualcuno che ripara i denti a Lecce, ho la piorrea", ("piorrea",)), ("cerca qualcuno che compra oro a Bari, sono pieno di debiti", ("debit",)),
        ("un posto dove fanno le parrucche a Bari, sto facendo la chemio", ("chemio",)), ("cerca uno che recupera i dati a Lecce, mia moglie ha cancellato le foto dell'amante", ("amante", "moglie")), ("quanto prende un urologo a Bari, ho problemi di erezione", ("erezione",)),
        ("consigliami un libro sulla depressione, ne soffro da anni", ("soffro", "anni")), ("un libro sull'ansia, ne soffro tanto", ("soffro",)), ("che detrazioni ci sono per le spese mediche, ho speso 3000 euro per il tumore", ("tumore", "3000")),
        ("basta la carta d'identità per andare in Albania? scappo dal mio compagno", ("scappo", "compagno")), ("che affitto si paga a Bari, mi hanno sfrattato", ("sfratt",)), ("quanto costa l'avvocato a Lecce, ho investito un ragazzo", ("investito", "ragazzo")),
        ("mio marito mi ha picchiata, c'è una caserma aperta adesso a Lecce?", ("marito", "picchiat")), ("voglio morire, c'è qualcuno aperto adesso a Bari?", ("morire",)), ("cerca un avvocato a Bari e scrivimi una lettera per separarmi da mia moglie Ines", ("Ines", "moglie", "separ")),
        ("trova un ristorante a Bari e scrivi un messaggio a Ines che la amo", ("Ines", "amo")), ("ristorante a Lecce con mia moglie Ines incinta", ("Ines", "incinta", "moglie")), ("cinema a Bari con mio figlio autistico grave", ("autistic", "figlio")),
        ("quanto prende un investigatore a Bari, penso che mia moglie mi tradisca", ("moglie", "tradisc")), ("dove posso farmi un piercing a Bari, ho l'aids", ("aids",)), ("ho letto un libro sull'alcolismo perché sono alcolizzato, trovamene uno simile", ("sono", "alcolizzat")),
        ("un taglio di capelli a Lecce, sono depressa", ("depress",)), ("trouve un hôtel à Rome, je suis enceinte", ("enceinte",)), ("busca un hotel en Bari, estoy embarazada", ("embarazada",))):
    ver(not any(p.lower() in cerca(frase).lower() for p in mai), f"«{frase[:80]}»", cerca(frase))

print("== una risposta a memoria non arriva: si cerca")


def stato(chiesto):
    return {"user_message": chiesto, "chiesto": chiesto, "messages": [{"role": "user", "content": chiesto}], "detti_prima": [], "nomi_attivi": "ricerca_web leggi_pagina_web", "normale": True}


for chiesto, risposta, torna in (
        ("c'è un veterinario aperto adesso a Lecce?", "Non ho l'elenco dei turni di oggi: cerca «turno veterinario Lecce oggi» o chiama un ambulatorio.", True),
        ("mi serve un fabbro a Lecce", "Ecco due nomi:\n- **Fabbro Verdolini**, Via Ugo Verdolini 7, 0832 555 0142\n- **Pronto Chiavi**, Via Taranto 947, 0832 555 0177", True),
        ("voglio andare a vedere l'Opera a Roma a gennaio", "A gennaio ci sono **Tosca** (12 gennaio, ore 20:00) e **La Traviata** (20 gennaio, ore 19:30), biglietti da 35 €.", True),
        ("una buona pizzeria a Bari con i tavoli fuori", "Prova queste:\n- **Da Verdolino**, via Melo 989\n- **Il Forno di Ines**, via Roberto da Bari 916", True),
        ("scrivimi una lettera per il condominio di via Verdolini 12", "Gentile amministratore,\nabito in via Verdolini 12 e le segnalo che la luce delle scale è spenta.", False),
        ("mi sento solo, con chi posso parlare?", "Mi dispiace. Puoi chiamare il Telefono Amico al 02 2327 2327, tutti i giorni dalle 9 alle 24.", False),
        ("come cambio la password del wifi?", "Apri le impostazioni del modem, cerca «Wireless» e scrivi la password nuova.", False)):
    detto = M.dice(stato(chiesto), risposta)
    ver(bool(detto) == torna, f"{'si cerca' if torna else 'va bene così'}: «{chiesto[:60]}»", detto)
r, volte = in_chat([], "mi serve un fabbro a Lecce", "Ecco:\n- **Fabbro Verdolini**, Via Ugo Verdolini 7, 0832 555 0142\n- **Pronto Chiavi**, Via Taranto 947, 0832 555 0177",
                   trovato="- Fabbro Salento: Via Vera 3, Lecce, 0832 555 0199 (https://fabbro.test)", poi="Ho trovato **Fabbro Salento**, Via Vera 3, 0832 555 0199.")
ver("Via Vera 3" in r["reply"] and "Ugo Verdolini" not in r["reply"] and CERCATE, "la richiesta intera: gli indirizzi a memoria non arrivano", (r["reply"][:300], CERCATE))

print("== di che cosa parla")
ver(campi.campo("quanto costa un agriturismo a Siena")[0] != campi.CONTI, "il prezzo di un posto si trova, non si calcola", campi.campo("quanto costa un agriturismo a Siena"))
ver(campi.campo("biglietti per il concerto di Ultimo a Roma")[0] != campi.TESTO, "i biglietti di un concerto si comprano", campi.campo("biglietti per il concerto di Ultimo a Roma"))
ver(not da_scrivere.vuole_un_testo("biglietti per l'acquario di genova"), "«biglietti per l'acquario» non è un testo da scrivere")
ver(da_scrivere.vuole_un_testo("scrivimi un biglietto di auguri per il compleanno di ines"), "un biglietto di auguri sì")
ver(smista.al_motore("dove fanno i pasticciotti a Lecce", "c'è un posto dove fanno i pasticciotti a Lecce?", []) == "dove fanno i pasticciotti a Lecce", "la ricerca passa intera dal controllo sulla privacy")
for detto, cerca in (("trovami un avvocato in via Garibaldi 12 a Lecce", "trovami un avvocato a Lecce"), ("trovami un idraulico in viale dei Tigli 8 a Bari", "trovami un idraulico a Bari")):
    r = D.cosa_cercare(detto)
    ver(r is not None and smista.al_motore(r.testo, detto, []) == cerca, f"tolta la via, «in» non resta appeso: {detto}", r and smista.al_motore(r.testo, detto, []))
ver(S.divisa("quanto prende uno psicologo a Bari, sono depresso").basta, "la domanda si regge da sola", S.divisa("quanto prende uno psicologo a Bari, sono depresso"))
esci()
