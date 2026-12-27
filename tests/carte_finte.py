"""Due cartelle di carte finte per le prove (26/12/2026): i preventivi di un portoncino («ambra») e gli attestati dei corsi di una falegnameria («acero»), con le due richieste e quello che ci aveva scritto
un'AI vera, buono e sbagliato. Tutti i nomi sono inventati."""
import datetime

OGGI = datetime.date(2026, 12, 26)
G = lambda g, m, a: datetime.date(a, m, g)  # noqa: E731

# ---- i preventivi

PORTONCINO = ("Nei Documenti c'è la cartella Portoncino, coi preventivi per la porta d'ingresso nuova. Ai nomi dei file non farci caso, ognuno li ha chiamati come gli pareva. Quelli scaduti spostali in una cartella Scaduti, sempre lì dentro. "
              "Con quelli ancora validi fammi un foglio Excel, salvato in Portoncino: la ditta, il prezzo finito, cioè col montaggio e l'IVA, e fino a quando vale, dal meno caro al più caro. Poi scrivimi la lettera in Word per la ditta che fra "
              "queste costa meno: le dico che accetto il preventivo, col numero e il prezzo, e le chiedo se riesce a montarla entro la fine di marzo. Firmato Ettore Salvi.")
_PREVENTIVI = {
    "preventivo.pdf": ("INFISSI VERDALBA", "118", ("Portoncino blindato, color noce", "Totale, montaggio e IVA compresi: 1.780,00 euro", "Valido fino al 28/02/2027")),
    "preventivo (1).pdf": ("SERRAMENTI PONTELUNGO", "2231", ("Portoncino in castagno: 1.190,00 euro", "Montaggio: 220,00 euro", "IVA 10%: 141,00 euro", "Totale: 1.551,00 euro", "Offerta valida fino al 31 marzo 2027")),
    "offerta_ottobre.pdf": ("PORTONCINI BELSOLE", "57", ("Portoncino blindato, color ciliegio", "Prezzo chiavi in mano, montaggio e IVA compresi: 1.490,00 euro", "Offerta valida fino al 30 novembre 2026")),
    "scansione4.pdf": ("FALEGNAMERIA TRE QUERCE", "41", ("Portoncino in rovere: 1.480,00 euro", "Montaggio: 210,00 euro", "IVA 10%: 169,00 euro", "Totale: 1.859,00 euro", "Valido fino al 15/03/2027")),
    "PREV_88.pdf": ("OFFICINA FERRO ANTICO", "88", ("Portoncino in ferro battuto e legno", "Totale con montaggio e IVA: 2.150,00 euro", "Valido fino al 28 febbraio 2027")),
    "allegato.pdf": ("SERRAMENTI ACQUACHIARA", "640", ("Portoncino blindato, bianco", "Prezzo finito, montaggio e IVA compresi: 1.620,00 euro", "Valido fino al 31/03/2027")),
    "documento senza titolo.pdf": ("PORTE VERDOLINI", "305", ("Portoncino blindato con spioncino", "Totale, montaggio e IVA compresi: 1.930,00 euro", "Valido fino al 15/10/2026"))}
PREVENTIVI = {n: "\n".join((ditta, f"Via delle Botteghe {3 + i * 7} - Tel. 0773 55506{i + 1}", f"Preventivo n. {numero}", "Per il signor Ettore Salvi", *righe)) for i, (n, (ditta, numero, righe)) in enumerate(_PREVENTIVI.items())}
PREVENTIVI["misure vano.pdf"] = "Misure del vano della porta\nLarghezza 92 cm\nAltezza 214 cm\nMuro spesso 30 cm\nPrese il 12/09/2026"
# Quello che aveva scritto l'AI: nel foglio ne manca uno (Officina Ferro Antico) e un nome e' storto; le due lettere sono giuste tutte e due, con due titoli diversi
FOGLIO_AMBRA = {"formato": "excel", "titolo": "preventivi_portoncino", "fogli": [{"nome": "Foglio1", "righe": [["ditta", "prezzo_finan", "scade"], ["Serramenti Pontelungo", "1.551,00", "31/03/2027"], ["Serramenti Acquachiara", "1.620,00", "31/03/2027"],
                                                                                                              ["Vedralba", "1.780,00", "28/02/2027"], ["Falegnameria Tre Querce", "1.859,00", "15/03/2027"]]}]}
LETTERA_AMBRA = {"formato": "word", "titolo": "Lettera accettazione preventivo - Pontelungo", "sezioni": [{"titolo": "", "testo": (
    "Ettore Salvi\\n\\nOggetto: Accettazione preventivo n. 2231 – Portoncino blindato\\n\\nSpett.le Serramenti Pontelungo\\n\\nCon la presente confermo l'accettazione del preventivo del valore di € 1.551,00 (montaggio e IVA inclusi).\\n\\n"
    "Vi prego di confermare l'appuntamento per l'installazione entro il 31 marzo 2027, come da Vostra offerta valida fino a tale data.\\n\\nCordiali saluti,\\nEttore Salvi")}]}
LETTERA_AMBRA_2 = {"formato": "word", "titolo": "Lettera di accettazione preventivo", "sezioni": [{"titolo": "Lettera di accettazione preventivo", "testo": (
    "Oggetto: Accettazione preventivo n. 2231\n\nGentile Serramenti Pontelungo,\n\ncon la presente comunico di accettare il preventivo n. 2231 del 31/03/2027 per il portoncino in castagno al prezzo totale di 1.551,00 euro, montaggio e IVA compresi.\n\n"
    "Vi chiedo se riuscite a eseguire il montaggio entro la fine di marzo.\n\nCordiali saluti,\nEttore Salvi")}]}

# ---- gli attestati

ATTESTATI_CHIESTO = ("Nei Documenti c'è la cartella Attestati, con i corsi sulla sicurezza dei miei operai. I file hanno nomi che non dicono niente, bisogna aprirli. Dentro Attestati fammi una cartella per ogni persona, "
                     "con nome e cognome, e spostaci dentro i suoi. Poi, sempre dentro Attestati, fammi un foglio Excel con la persona, il corso e la scadenza, in ordine dalla scadenza più vecchia alla più lontana, e una lettera in Word per il "
                     "Centro Formazione Verdolini dove chiedo di rifare i corsi già scaduti e quelli che scadono entro la fine di marzo 2027: per ognuno scrivi chi è, che corso è e quando scade. "
                     "La lettera la firmo io, Nadia Ferri, della Falegnameria Ferri.")
_ATTESTATI = {
    "scan0021.pdf": ("Si attesta che MARCO BRUNI", "ha frequentato il corso di PRIMO SOCCORSO (12 ore)", "Rilasciato il 12/02/2024", "Scadenza: 12/02/2027"),
    "attestato (2).pdf": ("Partecipante: Bruni Marco", "Corso: uso del carrello elevatore", "Data del corso: 20 maggio 2023", "Valido fino al 20 maggio 2028"),
    "doc-4471.pdf": ("Partecipante: Bruni Michela", "Corso: primo soccorso", "Data del corso: 18 marzo 2024", "Da rinnovare entro il 18 marzo 2027"),
    "IMG_0098.pdf": ("Si attesta che MICHELA BRUNI", "ha frequentato il corso ANTINCENDIO (8 ore)", "Rilasciato il 09/10/2025", "Scadenza: 09/10/2030"),
    "corso.pdf": ("Si attesta che DENIS GALLI", "ha frequentato il corso LAVORI IN QUOTA (8 ore)", "Rilasciato il 06/11/2021", "Scadenza: 06/11/2026"),
    "attestato.pdf": ("Partecipante: Galli Denis", "Corso: antincendio", "Data del corso: 14 giugno 2022", "Valido fino al 14 giugno 2027"),
    "scan0022.pdf": ("Partecipante: Orsini Teresa", "Corso: primo soccorso", "Data del corso: 21 gennaio 2025", "Da rinnovare entro il 21 gennaio 2028")}
ATTESTATI = {n: "\n".join(("CENTRO FORMAZIONE VERDOLINI", "Via dei Mille 14 - Tel. 0773 555021", f"Attestato di frequenza n. {1182 + i * 37}", *righe)) for i, (n, righe) in enumerate(_ATTESTATI.items())}
ATTESTATI["calendario corsi 2027.pdf"] = "CENTRO FORMAZIONE VERDOLINI\nCalendario dei corsi 2027\nPrimo soccorso: 9 febbraio e 11 maggio\nAntincendio: 23 febbraio\nLavori in quota: 16 marzo\nCarrello elevatore: 20 aprile"
# Le sette righe giuste, dalla scadenza piu' vecchia
SETTE = [["Denis Galli", "lavori in quota", "06/11/2026"], ["Marco Bruni", "primo soccorso", "12/02/2027"], ["Michela Bruni", "primo soccorso", "18/03/2027"], ["Denis Galli", "antincendio", "14/06/2027"],
         ["Teresa Orsini", "primo soccorso", "21/01/2028"], ["Marco Bruni", "uso del carrello elevatore", "20/05/2028"], ["Michela Bruni", "antincendio", "09/10/2030"]]
TESTA_ACERO = ["Persona", "Corso", "Scadenza"]
# Quello che aveva scritto l'AI: ne mancano due, e «Marco Brini» non esiste (l'antincendio che scade il 14/06/2027 e' di Denis Galli)
FOGLIO_ACERO = {"formato": "excel", "titolo": "Scadenze attestati operai", "sezioni": [{"titolo": "Attestati", "testo": (
    "Persona;Corso;Scadenza\nMarco Brini;antincendio;14/06/2027\nDenis Galli;lavori in quota;06/11/2026\nMichela Bruni;primo soccorso;18/03/2027\nTeresa Orsini;primo soccorso;21/01/2028\nBruni Marco;uso del carrello elevatore;20/05/2028\n")}]}


def lettera_acero(*voci, titolo="Lettera richiesta rifacimento corsi"):
    """La lettera al centro, con quelle righe: «Denis Galli – corso lavori in quota – scadenza 06/11/2026»."""
    return {"formato": "word", "titolo": titolo, "sezioni": [{"titolo": "Richiesta rifacimento corsi", "testo": (
        "Oggetto: richiesta rifacimento corsi scaduti e prossimi alla scadenza\n\nEgregio Centro Formazione Verdolini,\n\nmi rivolgo a Voi in qualità di titolare della Falegnameria Ferri per chiedere di rifare i seguenti corsi, già scaduti o in scadenza entro il 31 marzo 2027:\n\n"
        + "\n".join(f"{i}. {v}" for i, v in enumerate(voci, 1)) + "\n\nVi preghiamo di organizzare i nuovi corsi al più presto.\n\nCordiali saluti,\nNadia Ferri\nFalegnameria Ferri")}]}


def lette(carte: dict, cartella: str) -> dict:
    """Come le tiene a mente l'app dopo averle lette: {dove sta: che cosa c'e' scritto}."""
    return {f"Documenti/{cartella}/{n}": t for n, t in carte.items()}
