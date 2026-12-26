"""Il valore scritto come lo vuole la pagina lo calcola l'app (app/come_la_vuole.py, 25/12/2026). Senza AI."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from app import come_la_vuole as C  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:900]}")


OTTO = "Il codice utenza deve avere 8 cifre. Se il tuo è più corto, aggiungi degli zeri davanti fino ad arrivare a 8: per esempio 1234 diventa 00001234."
SOLE = "Il telefono va scritto con le sole cifre, senza spazi, punti o trattini."
for v, riga, atteso in (
        ("55120", OTTO, "00055120"), ("000055120", OTTO, "00055120"), ("00055120", OTTO, ""), ("333 5550118", SOLE, "3335550118"), ("333-555.0118", SOLE, "3335550118"), ("3335550118", SOLE, ""), ("+39 333 5550118", "Phone: digits only", ""),
        ("9 gennaio 2027", "La data va scritta gg/mm/aaaa", "09/01/2027"), ("9/1/2027", "Date must be YYYY-MM-DD", "2027-01-09"), ("09/01/2027", "Datum im Format TT.MM.JJJJ", "09.01.2027"), ("9 gennaio 2027", "Date au format jj/mm/aaaa", "09/01/2027"),
        ("9 gennaio 2027", "Fecha: dd-mm-aaaa", "09-01-2027"), ("9 gennaio 2027", "Use mm/dd/yyyy", "01/09/2027"), ("09/01/2027", "La data va scritta gg/mm/aaaa", ""), ("rssmra80a01h501u", "Il codice fiscale va scritto in maiuscolo", "RSSMRA80A01H501U"),
        ("IT60 X054 2811 1010 0000 0123 456", "L'IBAN va scritto senza spazi", "IT60X0542811101000000123456"), ("12,50", "Use a dot for decimals", "12.50"), ("12.50", "Usa la virgola per i decimali", "12,50"),
        ("3335550118", "Il numero deve cominciare con +39", "+393335550118"), ("+393335550118", "Il numero deve cominciare con +39", ""), ("55120", "Il codice utenza deve avere 8 cifre", ""), ("olga marini", "Il nome con l'iniziale maiuscola", "Olga Marini"),
        ("Olga", "Il nome è obbligatorio", ""), ("55120", "Der Code muss acht Ziffern haben, mit Nullen davor", "00055120"), ("12 34 56", "code must be 6 digits", "123456"), ("via Carducci 7", "L'indirizzo non è valido", ""),
        ("Olga Marini", "Inserisci nome e cognome senza numeri", ""), ("olga@posta.test", "La mail va scritta senza spazi", ""), ("", OTTO, ""), ("ciao", OTTO, "")):
    ver(C.scritto_bene(v, riga) == atteso, f"«{v}», e la pagina dice «{riga[:50]}»: {f'«{atteso}»' if atteso else 'niente da proporre'}", C.scritto_bene(v, riga))
E = {5: ("campo di testo", "Nome e cognome", "Olga Marini"), 7: ("campo di testo", "Codice utenza", "55120"), 8: ("campo di testo", "Telefono", "333 5550118"), 9: ("casella", "Divano", "spuntata")}
ver(C.correzioni([OTTO, SOLE], E) == ([{"numero": 7, "nome": "Codice utenza", "testo": "00055120"}, {"numero": 8, "nome": "Telefono", "testo": "3335550118"}], []), "ogni riga trova il suo campo", C.correzioni([OTTO, SOLE], E))
ver(C.correzioni(["Il codice utenza deve avere 8 cifre"], E) == ([], ["«Codice utenza»: adesso ne ha 5, e ne vuole 8"]), "se gli zeri non li dice, non li inventa: dice quante ne mancano", C.correzioni(["Il codice utenza deve avere 8 cifre"], E))
ver(C.correzioni(["Formato: 8 cifre, con gli zeri davanti"], E) == ([], []) and C.correzioni(["Formato: 8 cifre, con gli zeri davanti"], {7: E[7]})[0] == [{"numero": 7, "nome": "Codice utenza", "testo": "00055120"}], "se non dice quale campo, solo quando ce n'e' uno")
ver(C.correzioni([], E) == ([], []) and C.correzioni([OTTO], {}) == ([], []), "senza righe o senza campi: niente")
# ---- il prefisso del telefono (26/12/2026, con un'AI vera, sul sito del treno storico): la pagina lo diceva chiaro, e lo ha dovuto capire l'AI
PREFISSO = "Il telefono va scritto con il prefisso dell'Italia davanti, cioè +39."
for v, riga, atteso in (
        ("333 5550142", PREFISSO, "+39 333 5550142"), ("3335550142", PREFISSO, "+393335550142"), ("0773 555 0199", PREFISSO, "+39 0773 555 0199"), ("333-555.0142", PREFISSO, "+39 333-555.0142"),
        ("333 5550142", "Scrivi il telefono con il prefisso internazionale (+39)", "+39 333 5550142"), ("333 5550142", "Aggiungi il prefisso +39 al numero di telefono", "+39 333 5550142"),
        ("333 5550142", "Telefono non valido: manca il prefisso internazionale", "+39 333 5550142"), ("333 5550142", "Il telefono è senza prefisso internazionale", "+39 333 5550142"),
        ("333 5550142", "Il numero di cellulare non ha il prefisso", "+39 333 5550142"), ("333 5550142", "Telefono: serve il +39 davanti", "+39 333 5550142"), ("333 5550142", "Il cellulare va scritto nel formato +39 333 1234567", "+39 333 5550142"),
        ("333 5550142", "Il telefono va col prefisso, per esempio +393331234567", "+393335550142"), ("333 5550142", "Il telefono va scritto con il prefisso +39 e senza spazi", "+393335550142"),
        ("333 5550142", "Please enter your phone number with country code (e.g. +39)", "+39 333 5550142"), ("333 5550142", "Phone with country code", "+39 333 5550142"), ("333 5550142", "Phone number must include the country code", "+39 333 5550142"),
        ("333 5550142", "Your phone number does not include a country code", "+39 333 5550142"), ("333 5550142", "The country code is missing from your phone number", "+39 333 5550142"), ("333 5550142", "Phone must be in international format", "+39 333 5550142"),
        ("333 5550142", "Telefonnummer bitte mit Ländervorwahl angeben (+39)", "+39 333 5550142"), ("333 5550142", "Bitte die Handynummer mit Vorwahl +39", "+39 333 5550142"), ("333 5550142", "Numéro de téléphone avec l'indicatif du pays (+39)", "+39 333 5550142"),
        ("333 5550142", "El teléfono debe llevar el prefijo internacional +39", "+39 333 5550142"), ("333 5550142", "O telefone deve ter o prefixo +39", "+39 333 5550142"),
        ("612 345 678", "Teléfono con el prefijo +34", "+34 612 345 678"),
        *(("333 5550142", x, "+39 333 5550142") for x in ("Il numero di telefono deve essere completo di prefisso internazionale", "Inserisci un numero di telefono valido (es. +39 333 1234567)", "Specificare il prefisso internazionale nel numero di telefono",
                                                          "Il cellulare deve comprendere il prefisso nazionale", "Il numero di telefono dev'essere preceduto dal prefisso +39", "Il telefono senza +39 non è valido", "Il telefono non può essere senza prefisso",
                                                          "Invalid phone number. Please use international format.", "Phone: use the format +39XXXXXXXXXX", "Indique el teléfono con el código de país")),
        # ce l'ha gia', o scritto in un altro modo
        ("+39 333 5550142", PREFISSO, ""), ("+393335550142", PREFISSO, ""), ("0039 333 5550142", PREFISSO, "+39 333 5550142"), ("39 333 5550142", PREFISSO, "+39 333 5550142"), ("00393335550142", PREFISSO, "+393335550142"),
        ("0039 333 5550142", "Il telefono va scritto con lo 0039 davanti", ""), ("333 5550142", "Il telefono va scritto con il prefisso 0039", "0039 333 5550142"),
        ("+41 79 555 01 42", PREFISSO, ""), ("+49 171 5550142", "Phone with country code", ""),
        # al contrario
        ("+39 333 5550142", "Il telefono va scritto senza prefisso", "333 5550142"), ("0039 333 5550142", "Scrivi il cellulare senza il prefisso internazionale", "333 5550142"), ("+393335550142", "Telefono senza +39", "3335550142"),
        ("39 333 5550142", "Togli il prefisso dal telefono", "333 5550142"), ("+39 333 5550142", "Phone number without country code", "333 5550142"), ("+39 333 5550142", "Do not include the country code in the phone number", "333 5550142"),
        ("+39 333 5550142", "Non mettere il prefisso internazionale nel telefono", "333 5550142"), ("+39 333 5550142", "Telefonnummer ohne Ländervorwahl", "333 5550142"), ("+39 333 5550142", "Téléphone sans indicatif", "333 5550142"),
        ("+39 333 5550142", "Teléfono sin prefijo", "333 5550142"), ("+39 333 5550142", "Telefone sem o prefixo", "333 5550142"), ("+39 333 5550142", "Il telefono deve avere 10 cifre, senza prefisso", "3335550142"),
        ("333 5550142", "Il telefono va scritto senza prefisso", ""), ("+41 79 555 01 42", "Il telefono va scritto senza prefisso", ""),
        *(("+39 333 5550142", x, "333 5550142") for x in ("Il telefono non deve contenere il prefisso", "Phone number must not include the country code", "Il prefisso +39 non va messo nel telefono", "Il prefisso +39 è già inserito, scrivi solo il numero di telefono")),
        *(("+39 333 5550142", x, "") for x in ("Il telefono senza prefisso non è valido", "Il telefono non è valido", "Il telefono è già registrato", "Il telefono va scritto con le sole cifre")), ("+39 333 5550142", "Il telefono deve avere 10 cifre", "3335550142"),
        # dove la regola tace
        *(("333 5550142", x, "") for x in ("Telefono non valido", "Il telefono serve per avvisarti", "Il prefisso +39 è già inserito, scrivi solo il numero di telefono", "Non serve il prefisso nel telefono", "Scrivi il telefono (il prefisso +39 non serve)",
                                           "Per telefonare dall'estero aggiungi il prefisso +39", "Scrivici su WhatsApp al +39 333 555 0100", "Chiama il +39 06 5550100", "The phone number is required", "Telefono e prefisso sono obbligatori")),
        ("333 5550142", "Per chiamare dall'estero usa il prefisso +39", ""), ("333 5550142", "Assistenza telefonica: +39 06 5550100", ""), ("333 5550142", "Telefono: +39 0773 5550100, dal lunedì al venerdì", ""), ("333 5550142", "Il telefono è obbligatorio", ""),
        ("333 5550142", "Il codice cliente va scritto con il prefisso IT", ""), ("55120", "Il telefono va scritto con il prefisso +39", ""), ("Dario Lupi", PREFISSO, ""), ("09/01/2027", PREFISSO, ""), ("333 5550142", "Il prefisso è facoltativo, il telefono no", ""),
        ("333 5550142", "Phone with country code, e.g. +41 79 123 45 67", ""), ("333 5550142", "Telefono con prefisso (+41, +43 o +49)", ""), ("079 555 01 42", "Telefon mit Vorwahl", ""), ("333 5550142", "Il numero va scritto con il prefisso +39", ""),
        ("333 5550142", "Il telefono deve cominciare con +39", "+39 333 5550142"), ("0039 333 5550142", "Il telefono deve cominciare con +39", "+39 333 5550142")):
    ver(C.scritto_bene(v, riga) == atteso, f"telefono «{v}», e la pagina dice «{riga[:70]}»: {f'«{atteso}»' if atteso else 'niente da proporre'}", C.scritto_bene(v, riga))
TRENO = {5: ("menu a tendina", "Treno", "lunedì 29 marzo 2027 (Pasquetta), mattina, ore 9:10"), 7: ("campo di testo", "Adulti", "3"), 10: ("campo di testo", "Nome e cognome", "Dario Lupi"), 11: ("campo di testo", "Telefono", "333 5550142")}
SUA = [{"numero": 11, "nome": "Telefono", "testo": "+39 333 5550142"}]
ver(C.correzioni(["I posti non sono ancora prenotati. Correggi i dati e prenota di nuovo.", PREFISSO], TRENO) == (SUA, []), "nel modulo del treno: solo il telefono", C.correzioni([PREFISSO], TRENO))
for riga in ("Il numero va scritto con il prefisso internazionale", "Phone with country code", "Manca il prefisso internazionale (+39)"):
    ver(C.correzioni([riga], TRENO)[0] == SUA, f"«{riga}»: non dice quale campo, ma di telefoni ce n'e' uno", C.correzioni([riga], TRENO))
    ver(C.correzioni([riga], {**TRENO, 12: ("campo di testo", "Telefono di casa", "0773 5550199")})[0] == [], f"«{riga}», e i telefoni sono due: non si sceglie", C.correzioni([riga], {**TRENO, 12: ("campo di testo", "Telefono di casa", "0773 5550199")}))
ver(C.correzioni(["La partita IVA va scritta con il prefisso del paese", "Il codice cliente va scritto con il prefisso IT", "Il codice fiscale è senza prefisso"], TRENO)[0] == [], "il prefisso di un'altra cosa non finisce nel telefono", C.correzioni(["La partita IVA va scritta con il prefisso del paese"], TRENO))
for altro in (("campo di testo", "Prefisso", ""), ("menu a tendina", "Prefisso internazionale", "Scegli"), ("menu a tendina", "Paese", "Italia (+39)"), ("campo di testo", "Country code", "")):
    ver(C.correzioni([PREFISSO, "Manca il prefisso"], {**TRENO, 12: altro})[0] == [], f"il prefisso ha il suo campo («{altro[1]}»): nel numero non ci va", C.correzioni([PREFISSO], {**TRENO, 12: altro}))
ver(C.correzioni([PREFISSO], {**TRENO, 11: ("campo di testo", "Telefono (con prefisso internazionale)", "333 5550142")})[0][0]["testo"] == "+39 333 5550142", "il campo che lo dice nel nome e' lui, non un campo a parte")
ver(C.correzioni([PREFISSO], {**TRENO, 11: ("campo di testo", "Telefono", "")}) == ([], []), "se il telefono e' vuoto non si inventa")
ver(C.correzioni(["Scrivi il telefono senza prefisso"], {**TRENO, 11: ("campo di testo", "Telefono", "+39 333 5550142")})[0] == [{"numero": 11, "nome": "Telefono", "testo": "333 5550142"}], "e al contrario")
# «I posti non sono ancora prenotati.», accanto a quello che non andava: dice che non e' partito, non che manca un'altra cosa. Corretto il telefono, si ripreme
for riga in ("I posti non sono ancora prenotati.", "La prenotazione non è stata registrata", "Il modulo non è stato inviato.", "La tua richiesta non è ancora partita", "La lettura non è stata salvata!", "Il modulo non è stato inviato: controlla i campi segnati in rosso.",
             "Non abbiamo ancora registrato la tua iscrizione.", "Ci sono errori nel modulo", "C'è 1 errore da correggere.", "Attenzione!", "Errore", "Ops! Ci sono dei problemi nei dati.", "Modulo non inviato", "I posti non sono ancora prenotati. Correggi quello che è segnato in rosso e manda di nuovo il modulo.",
             "Your booking has not been made yet.", "The form was not submitted.", "Your request could not be sent", "Please correct the errors below", "There were 2 errors in the form.", "Ihre Anfrage wurde noch nicht gesendet.", "Bitte korrigieren Sie die markierten Felder",
             "Votre demande n'a pas été envoyée.", "Veuillez corriger les erreurs", "La reserva no se ha guardado.", "Corrige los campos marcados", "A reserva ainda não foi feita.", "Corrija os campos assinalados"):
    ver(C.solo_il_no(riga), f"«{riga}»: dice solo che non e' partito")
for riga in ("I posti non sono più disponibili.", "Il modulo non è stato inviato perché manca il codice fiscale.", "Il cognome è obbligatorio", "Il telefono non è valido", "La data non è disponibile: scegline un'altra", "Non è stato possibile prenotare: la corsa è piena", "Devi accettare il regolamento",
             "Il codice fiscale non è stato accettato", "Correggi il cognome", "Controlla la data di nascita", "Hai già una prenotazione per quel giorno", "Per le classi: al massimo 25 alunni", "Il modulo non è stato inviato. Il codice fiscale è obbligatorio.", "Prenotazione TS-417, a nome di Dario Lupi.",
             "Your card was declined", "The date is not available", "Please enter your surname", "Please correct the email address", "Bitte geben Sie Ihren Namen ein", "Le nom est obligatoire", "El nombre es obligatorio", "O nome é obrigatório", "Si è verificato un errore: riprova più tardi", "", None):
    ver(not C.solo_il_no(riga), f"«{riga}»: dice una cosa da sistemare, o altro")
piu_lento = 0.0
for lungo in ("gg/" * 9000, "8 " * 9000 + "cifre", "senza " * 6000, "cominciare con " * 3000, "a" * 40000, "1" * 40000, "«" * 9000, "prefisso " * 5000, "telefono +39 " * 4000, "+" * 40000, "+39 davanti " * 4000, "senza " * 3000 + "prefisso", "phone " * 7000, "non sono " * 5000, "la mia prenotazione " * 2000 + "non e", "controlla i dati " * 3000):
    t0 = time.time()
    C.solo_il_no(lungo), C.scritto_bene(lungo, lungo), C.correzioni([lungo] * 40, {i: ("campo di testo", f"Codice {lungo[:50]}", "55120") for i in range(60)}), C.correzioni([lungo] * 40, {1: ("campo di testo", "Telefono", "333 5550142")})
    piu_lento = max(piu_lento, time.time() - t0)
ver(piu_lento < 1.5, "con testi enormi resta svelto", f"{piu_lento:.1f} s")
print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
