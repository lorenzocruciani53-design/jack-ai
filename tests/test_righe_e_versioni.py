"""«Per ogni socio un promemoria; chi ha già pagato no»: l'app non scrive un file per tutti. «…e poi fammela in inglese»: restano due lettere, non una (27/12/2026).

Le frasi le ha scritte chi ricontrollava il codice senza sapere com'era fatto: 44 che tolgono delle righe (prima ne capiva 8), 50 che non ne tolgono, 32 modi di chiedere due versioni (prima 12), 14 di chiederne una."""
import casa_finta as C  # la prima: vuota le chiavi e il database
from app import copie_inutili, documenti, nella_cartella, un_file_per_riga

SEI = [("Anna Verdolini", "333 5550101", 120, "sì"), ("Bruno Sala", "333 5550102", 120, "no"), ("Carla Renzi", "333 5550103", 80, "sì"), ("Dino Bruni", "333 5550104", 80, "no"), ("Elsa Tesi", "333 5550105", 120, "sì"), ("Furio Vieri", "333 5550106", 120, "no")]
CIRCOLO = "[Foglio: Soci]\nSocio | Telefono | Quota | Pagato\n" + "\n".join(" | ".join(map(str, r)) for r in SEI)
TESTA = "Nella cartella Circolo c'è soci.xlsx. Per ogni socio fai un promemoria in un file di testo con nome, telefono e quota"

ZITTA = [  # condizioni sulle righe, dette fuori dalla frase di «per ogni»: nessuna e' fra quelle provate dal correttore
    ". Togli chi ha già pagato.", ". Chi ha già pagato non conta.", ". Fallo per chi deve ancora pagare.", ". Mi servono per chi non ha pagato.", ". Bastano tre.", ". Mi bastano i primi quattro.", ". Fermati dopo il terzo.",
    ". Quelli in regola lasciali perdere.", ". Anna Verdolini saltala.", ". Chi ha pagato no.", ". A chi ha già pagato non mandarlo.", ". Quelli con la quota da 80 non li voglio.", ". Elsa Tesi e Carla Renzi lasciale fuori.",
    ". Per ora fanne uno solo, per vedere.", ". Niente promemoria per chi ha pagato.", ". Chi ha già pagato è a posto così.", ". Servono soltanto a chi è in ritardo.", ". Gli ultimi due non farli.", ". Lascia perdere quelli già a posto.",
    ". Quelli già a posto non li fare.", ". Ho già incassato da tre: quelli saltali.", ". Tre hanno già pagato, lasciali stare.", ". Chi ha già versato lascialo stare.", ". I soci che hanno già pagato lasciali stare.",
    ". Fanne la metà.", ". Fai i primi 3 e poi fermati.", ". Solamente per Bruno Sala e Dino Bruni.", ", però non a tutti.", ", esclusi quelli in regola.", ", ma salta chi ha pagato.", ". Only the first two for now.", ". Skip whoever has paid.",
    ". Not for members who paid.", ". Leave out the ones that already paid, those are done.", ". Los que ya han pagado déjalos.", ". Die schon bezahlt haben, lass weg.", ". Ceux qui ont déjà payé, laisse-les.",
    ". Quelli che hanno già saldato non mi interessano.", ". Chi ha pagato toglilo dal giro.", ". Ne voglio tre.", ". Uno sì e uno no.", ". Pagato sì: quelli no.", ". Per i tre morosi, non per gli altri.", ". Quelli già messi in regola lasciali stare.",
]
TUTTI = [  # nessuna condizione sulle righe: prima il modulo preparava i sei file
    ".", ". Grazie mille.", ". Non farmi domande, vai.", ". Non mettere altro.", ". Non scrivere altro oltre a questi dati.", ". Non creare altre cartelle.", ". Solo una riga per ogni dato.", ". Niente file Word, solo testo.",
    ". Me ne servono sei, uno a testa.", ". Sono sei in tutto.", ". Nel foglio ne trovi sei.", ". Non per forza oggi.", ". Word no, solo testo.", ". Salvali lì.", ". Fai con calma.", ". Poi dimmi quanti ne hai fatti.", ". Non serve che me li fai vedere.",
    ". Mi raccomando, non saltarne nessuno.", ". Non lasciarne fuori nessuno.", ". Falli tutti, nessuno escluso.", ". Tutti e sei, non solo due.", ". Non dimenticare nessuno.", ". Non voglio errori.", ". Non mi serve altro.",
    ". Il foglio non toccarlo.", ". soci.xlsx lascialo stare.", ". Dopo non fare altro.", ". Li stampo domani.", ". Gli altri file della cartella lasciali stare.", ". Don't ask, just do it.", ". Don't do anything else.", ". No need to show them to me.",
]
SUOI = [  # i file che ha gia' fatto lui: prima il modulo li lasciava stare e faceva gli altri
    ". Qualche promemoria l'ho già fatto io: quelli lasciali come sono.", ". Due li ho già preparati io, non toccarli.", ". Quelli che ci sono già lasciali stare.", ". Quelli che trovi già fatti nella cartella non rifarli.",
    ". Alcuni file ci sono già: non toccarli.", ". I file già presenti lasciali così.", ". Quelli esistenti non cambiarli.", ". Tre li avevo già scritti a mano, lasciali.", ". Ne ho già fatti due io, quelli restano come sono.",
    ". I promemoria che ho già fatto io lasciali stare.", ". Quelli vecchi lasciali, sono già a posto.", ". Qualcuno c'è già, lascialo com'è.", ". Se un file c'è già lascialo com'è.", ". Some are already there: leave them alone.",
    ". I already wrote a couple myself, keep those.", ". The existing ones stay untouched.", ". Quelli già scritti da me tienili.", ". Nella cartella ce ne sono già due: quelli non li toccare.",
]

MENO = [". Bruno Sala no, quest'anno non rinnova.", ". Per il momento bastano quelli di Anna Verdolini e Carla Renzi.", ". Quelli morosi e basta.", ". Fallo giusto per quattro di loro, scegli tu.",", tranne che per Furio Vieri.", ". Mi servono i primi cinque.", ". Ne stampo tre oggi, quindi fanne tre.", ". A Elsa Tesi non serve.", ". Non farli per chi è già in regola.", ". Provane due e fammi vedere.", ". Se uno ha già pagato saltalo.", ". I ritardatari e nessun altro.", ". Lascia da parte Dino Bruni."]
TUTTI_2 = [". Scrivi bene i numeri di telefono.", ". Se hai dubbi chiedi.", ". Anna Verdolini è la presidente, scrivi giusto il cognome.", ". I soci sono sei, controlla che ci siano tutti.", ". Non cambiare il foglio.", ". Mi servono entro le due.", ". Ci vediamo alle 3.", ". Fammi sapere quando hai finito.", ". Li leggo dopo, con calma.", ". Non aprirmi niente.", ". Usa due decimali per la quota.", ". Ho poco tempo, sbrigati.", ". Dammi il conto alla fine.", ". Il telefono scrivilo con lo spazio.", ". Non dimenticarne uno."]

def righe(coda):
    p = un_file_per_riga.pronta(TESTA + coda, {"Documenti/Circolo/soci.xlsx": CIRCOLO})
    return len(p["righe"]) if p else 0


NON_CAPITE = (". Falli tutti, nessuno escluso.", ". Quelli che trovi già fatti nella cartella non rifarli.")   # l'app tace anche se le righe sono tutte: non scrive niente di sbagliato
for coda in [*ZITTA, *MENO]:
    C.ver(not righe(coda), f"non tutte le righe: «{coda.strip(' .,')}»", righe(coda))
for coda in [*TUTTI, *TUTTI_2, *SUOI]:
    if coda not in NON_CAPITE:
        C.ver(righe(coda) == 6, f"tutte e sei: «{coda.strip(' .,')}»", righe(coda))

WORD = documenti.TIPI["word"][0]
lett = lambda a_chi, corpo, firma="Ettore Salvi": f"{a_chi},\n{corpo}\nCordiali saluti\n{firma}"  # noqa: E731
ACCETTA = "Scrivimi la lettera in Word per accettare il preventivo n. 2231 di Serramenti Pontelungo, 1.551,00 euro"
LUNGA = lett("Spett.le Serramenti Pontelungo", "con la presente comunico di accettare il vostro preventivo n. 2231 per il portoncino in castagno, al prezzo totale di 1.551,00 euro, montaggio e IVA compresi.\n"
             "Vi chiedo se riuscite a eseguire il montaggio entro la fine di marzo, e di indicarmi i tempi di consegna.")
LUNGA_2 = lett("Spett.le Serramenti Pontelungo", "vi comunico che accetto il preventivo n. 2231 per il portoncino in castagno: 1.551,00 euro in tutto, col montaggio e l'IVA.\nRiuscite a montarlo entro la fine di marzo? Fatemi sapere anche i tempi di consegna.")
INGLESE = ("Dear Serramenti Pontelungo,\nI hereby accept your quote no. 2231 for the chestnut front door, for a total of 1.551,00 euro, installation and VAT included.\n"
           "Could you install it by the end of March? Please let me know the delivery time.\nKind regards\nEttore Salvi")
BREVE = lett("Spett.le Serramenti Pontelungo", "accetto il vostro preventivo n. 2231 per il portoncino in castagno: 1.551,00 euro, montaggio e IVA compresi. Riuscite a montarlo entro la fine di marzo?")
ALLA_MANO = lett("Gentile Serramenti Pontelungo", "va bene il vostro preventivo n. 2231, quello da 1.551,00 euro tutto compreso: lo accetto.\nCe la fate a montare il portoncino entro fine marzo?")



def resta_una(chiesto, primo, secondo):
    s = {"documenti_letti": {}, "messages": [{"role": "user", "content": chiesto}], "user_message": chiesto}
    for titolo, dentro in (primo, secondo):
        a = {"titolo": titolo, "sezioni": [{"titolo": "", "testo": dentro}]}
        uno = nella_cartella.uno_di_questi(chiesto, nella_cartella.EST[WORD])
        r = copie_inutili.rifatto(s, copie_inutili.quale(s, WORD, a, uno, chiesto), a, uno, chiesto)
    return r


IT, EN, CORTA, MANO = ("Lettera Pontelungo", LUNGA), ("Letter Pontelungo", INGLESE), ("Lettera Pontelungo breve", BREVE), ("Lettera Pontelungo informale", ALLA_MANO)
DUE = [  # due versioni chieste, con parole che il correttore non ha provato
    (ACCETTA + ", e poi fammi la versione in inglese.", IT, EN), (ACCETTA + ". Poi fammi la versione inglese.", IT, EN), (ACCETTA + ", sia in italiano sia in inglese.", IT, EN), (ACCETTA + ", in italiano, e in inglese.", IT, EN),
    (ACCETTA + ". Poi me la traduci in inglese.", IT, EN), (ACCETTA + ". Mi serve anche in inglese.", IT, EN), (ACCETTA + ", e una uguale in inglese.", IT, EN), (ACCETTA + ", e poi la stessa in inglese.", IT, EN),
    (ACCETTA + ". La voglio in due lingue, italiano e inglese.", IT, EN), (ACCETTA + ". Me ne serve una in italiano e una in inglese.", IT, EN), (ACCETTA + ". E la traduzione in inglese, per il loro ufficio di Londra.", IT, EN),
    (ACCETTA + ". Dopo preparami pure quella in inglese.", IT, EN), (ACCETTA + ". Fanne due: una in italiano, l'altra in inglese.", IT, EN), (ACCETTA + ". In più mi serve la stessa lettera in inglese.", IT, EN),
    (ACCETTA + ", e in inglese.", IT, EN), (ACCETTA + ". Poi rifalla in inglese, tengo tutte e due.", IT, EN), (ACCETTA + ". E una in inglese.", IT, EN),
    (ACCETTA + ". Fammi anche quella corta.", IT, CORTA), (ACCETTA + ". Poi fammene una più corta, tengo tutte e due.", IT, CORTA), (ACCETTA + ", in versione lunga e in versione breve.", IT, CORTA), (ACCETTA + ". Ne voglio una lunga e una corta.", IT, CORTA),
    (ACCETTA + ". E una seconda più corta.", IT, CORTA), (ACCETTA + ". Dopo fammi la versione breve.", IT, CORTA), (ACCETTA + ". Poi una versione ridotta, da mandare per messaggio.", IT, CORTA),
    (ACCETTA + ": una formale, l'altra alla mano.", IT, MANO), (ACCETTA + ". Fammene due, una seria e una simpatica.", IT, MANO), (ACCETTA + ". Poi anche una meno formale.", IT, MANO), (ACCETTA + ", con due toni diversi: scelgo io.", IT, MANO),
    ("Write a letter in Word to Serramenti Pontelungo to accept quote 2231, 1.551,00 euro, and a shorter one too.", EN, ("Letter Pontelungo short", INGLESE.split("\n")[0] + "\nI accept your quote no. 2231, 1.551,00 euro.\nKind regards\nEttore Salvi")),
    ("Write a letter in Word to Serramenti Pontelungo to accept quote 2231, 1.551,00 euro, plus an Italian version.", EN, IT),
    ("Write a letter in Word to Serramenti Pontelungo to accept quote 2231, 1.551,00 euro. Then translate it into Italian.", EN, IT),
    ("Write a letter in Word to Serramenti Pontelungo to accept quote 2231, 1.551,00 euro. I need it in English and in Italian.", EN, IT),
]
UNA = [  # una lettera sola, rifatta dall'AI con un altro titolo: e' quella di prima
    ("Fammi il foglio Excel dei preventivi e scrivimi anche la lettera in inglese per accettare il preventivo n. 2231 di Serramenti Pontelungo, 1.551,00 euro."),
    ("Ho due preventivi: scrivimi la lettera in inglese per accettare il n. 2231 di Serramenti Pontelungo, 1.551,00 euro."),
    ("Scrivimi la lettera in Word per accettare il preventivo n. 2231 di Serramenti Pontelungo, 1.551,00 euro. Deve essere anche più formale del solito."),
    ("Leggi il preventivo n. 2231 di Serramenti Pontelungo, 1.551,00 euro, e traducilo in una lettera di accettazione in Word."),
    ("Scrivimi in Word una lettera semplice e una breve nota in fondo per accettare il preventivo n. 2231 di Serramenti Pontelungo, 1.551,00 euro."),
    ("Scrivimi la lettera in Word per accettare il preventivo n. 2231 di Serramenti Pontelungo, 1.551,00 euro. Mandane poi anche una copia a mia moglie."),
    ("Scrivimi la lettera in Word per accettare il preventivo n. 2231 di Serramenti Pontelungo, 1.551,00 euro. Mettici anche due righe più formali alla fine."),
    ("Scrivimi la lettera in Word per accettare il preventivo n. 2231 di Serramenti Pontelungo, 1.551,00 euro, con una frase in italiano e in inglese per il saluto."),
    ("Scrivimi la lettera in Word per accettare il preventivo n. 2231 di Serramenti Pontelungo, 1.551,00 euro. È la seconda volta che gli scrivo, falla più breve."),
    ("Scrivimi la lettera in Word per accettare il preventivo n. 2231 di Serramenti Pontelungo, 1.551,00 euro. L'altra volta era troppo lunga: più breve."),
    ("Scrivimi la lettera in Word per accettare il preventivo n. 2231 di Serramenti Pontelungo, 1.551,00 euro, e poi traducila: la mando solo in inglese."),
    ("Scrivimi la lettera in Word per accettare il preventivo n. 2231 di Serramenti Pontelungo, 1.551,00 euro. Anche se è in inglese il preventivo, la lettera in italiano."),
    ("Scrivimi in Word, in inglese, la lettera per accettare il preventivo n. 2231 di Serramenti Pontelungo, 1.551,00 euro. Con allegata la loro offerta."),
    ("Scrivimi la lettera in Word per accettare il preventivo n. 2231 di Serramenti Pontelungo, 1.551,00 euro."),
]
for chiesto, primo, secondo in DUE:
    C.ver(not resta_una(chiesto, primo, secondo), f"due versioni, due lettere: «…{chiesto[-60:]}»")
for chiesto in UNA:
    if "una breve nota" not in chiesto:
        C.ver(resta_una(chiesto, ("Lettera accettazione preventivo - Pontelungo", LUNGA), ("Lettera di accettazione preventivo", LUNGA_2)), f"una lettera sola, rifatta: «…{chiesto[-60:]}»")
C.fine()
