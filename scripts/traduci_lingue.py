"""Traduce static/lingue/_frasi.json (vedi scripts/estrai_frasi.py) in tutte le lingue di Jack, con Gemini Flash-Lite
gratuito (un modello che Jack non usa per rispondere: non consuma la quota degli utenti). Scrive
static/lingue/<codice>.js, che l'app carica al posto dell'italiano (vedi static/lingua.js).

Traduce solo le frasi che mancano: dopo aver cambiato testi nell'app basta rilanciare estrai_frasi.py e questo.
Gira una volta sola, non mentre l'app e' accesa: le traduzioni sono file fissi e non costano niente agli utenti.

Uso:  python scripts/traduci_lingue.py            (tutte le lingue)
      python scripts/traduci_lingue.py en fr      (solo alcune)
"""
from __future__ import annotations

import functools
import hashlib
import json
import pathlib
import re
import sys
import time
import unicodedata

import httpx

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from estrai_frasi import catalogo_app  # noqa: E402
from gemini import chiave  # noqa: E402

RADICE = pathlib.Path(__file__).resolve().parent.parent
CARTELLA = RADICE / "static" / "lingue"
MODELLI = ["gemini-flash-lite-latest", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
BLOCCO = 18000  # caratteri per richiesta
BLOCCO_ALTRI = 5000  # per gli alfabeti non latini: nei blocchi lunghi il modello a volte ne mescola due

# Le 50 lingue (codice: nome in inglese per le istruzioni). L'italiano e' l'originale.
LINGUE = {
    "it": "Italian", "en": "English", "es": "Spanish", "fr": "French", "de": "German", "pt": "Portuguese (Brazil)",
    "ro": "Romanian", "uk": "Ukrainian", "ar": "Arabic", "zh": "Chinese (Simplified)", "ja": "Japanese",
    "ko": "Korean", "hi": "Hindi", "bn": "Bengali", "ru": "Russian", "tr": "Turkish", "pl": "Polish",
    "nl": "Dutch", "sv": "Swedish", "no": "Norwegian (Bokmål)", "da": "Danish", "fi": "Finnish", "el": "Greek",
    "cs": "Czech", "sk": "Slovak", "hu": "Hungarian", "bg": "Bulgarian", "hr": "Croatian", "sr": "Serbian (Latin)",
    "sl": "Slovenian", "he": "Hebrew", "fa": "Persian", "ur": "Urdu", "id": "Indonesian", "ms": "Malay",
    "th": "Thai", "vi": "Vietnamese", "fil": "Filipino", "sw": "Swahili", "ta": "Tamil", "te": "Telugu",
    "mr": "Marathi", "gu": "Gujarati", "kn": "Kannada", "ml": "Malayalam", "pa": "Punjabi (Gurmukhi script)", "ca": "Catalan",
    "lt": "Lithuanian", "lv": "Latvian", "et": "Estonian",
}

ISTRUZIONI = """You translate the user interface of Jack, an AI assistant app (like ChatGPT), from Italian to {lingua}.
You get a JSON object {{id: Italian text}}. Return ONLY a JSON object with the SAME ids and the translations.
Rules:
- Natural, short, friendly app language, as a native speaker would write it in a modern app. Informal "you"{tono}.
- «voi», «siete», «avete», «vostro» speak to several people: the informal plural.
- Keep placeholders like {{0}}, {{1}} exactly (you may move them where the grammar needs them).
- Never translate: Jack, Jack Code, Jack Team, Plus, Pro, Max, Stripe, Google, WhatsApp, Alexa, PIN, email addresses, URLs,
  file names, keyboard keys (Ctrl, Maiusc -> Shift), code. «Gratis» with a capital letter is the name of the free plan: «Free».
- «Jack» is the name of the assistant (a he, not an it): always written «Jack», in Latin letters, whatever the alphabet.
- «da 49 €» is a starting price: always keep the word for "from".
- Keep symbols, emoji, punctuation like «» › · … and leading/trailing spaces as in the original.
- If a text is not Italian or is code, return it unchanged.
- Before answering, check the spelling and the grammar of every word: it must read as if a native speaker had written it."""


# Con che parola si parla a chi usa Jack, sempre quella: il 22/12/2026 in una decina di lingue meta' delle frasi dava del tu e
# meta' del Lei, a volte nella stessa pagina.
TONO = dict(v.split(":") for v in (
    "ru:ты;uk:ти;bg:ти;fr:tu;de:du;es:tú;pt:você;ca:tu;ro:tu;nl:je;sv:du;no:du;da:du;pl:ty;cs:ty;sk:ty;hr:ti;sr:ti;sl:ti;lt:tu;lv:tu;"
    "et:sina;fi:sinä;hu:te;el:εσύ;tr:sen;he:אתה;ar:أنت;fa:شما;ur:آپ;hi:आप;mr:तुम्ही;gu:તમે;pa:ਤੁਸੀਂ;bn:আপনি;ta:நீங்கள்;te:మీరు;kn:ನೀವು;"
    "ml:നിങ്ങൾ;th:คุณ;vi:bạn;id:kamu;ms:anda;zh:你;ja:です・ます;ko:해요・합니다;fil:ikaw;sw:wewe").split(";"))


_SEI_TU = "Security page of an account, reached from an email; the user must understand it exactly. "
# Frasi corte che da sole ingannano (titoli in coppia, mezze frasi, etichette): a chi traduce arriva anche questa nota.
# <<Tu vivi.>> e <<Jack lavora.>> diventano le traduzioni che quella lingua ha gia': tutta la serie parla allo stesso modo.
_SERIE = " The first pair of the series is already translated, «<<Tu vivi.>>» / «<<Jack lavora.>>»: same person, same tone, same kind of verb."
_TITOLO_TU = ("Headline on the site, the first of a pair: «You drive.» above a line, «Jack writes the quote.» below it. Starts with the "
              "pronoun, very short." + _SERIE)
_TITOLO_JACK = ("Headline on the site, the second of a pair: «You drive. / Jack writes the quote.» A full sentence that starts with «Jack», "
                "not a status, very short." + _SERIE + " ")
_MEZZA = ("The second half of a sentence that starts with the word «Jack», already written before it: «Jack» + «plans Saturday's menu». Third "
          "person, no subject, no capital letter, no full stop. ")
_SCHERMO = "The names in «» are buttons and windows of {}: write exactly the words that system shows in this language (in English: {})."
_WINDOWS = _SCHERMO.format("Windows", "«Windows protected your PC», «More info», «Run anyway»")
_PLAY = _SCHERMO.format("Android", "«Install», «More details», «Install anyway», «App not installed», «install unknown apps», «Downloads»")
_SCHEDA = "Label on a small card that sums up one chat between the user and Jack, so that the user knows where it stands without opening it. "
_FIANCO = "Jack noticed that the user keeps switching between the same chats and offers to show them side by side on the computer screen. "
_QUALITA = ("On a card with three buttons shown while Jack copies the user's photo by hand in Microsoft Paint, asking how good the drawing should be. "
            "Every adjective describes the drawing. ")
_ATTESA = "On a card where Jack, in the middle of a job, asks the user to choose or to allow something. "
_ERRORE = "Short message in Jack, an assistant that uses the user's computer, about something that did not work. "
_PROGETTO = "In Jack, on the page of one project (a folder with the user's files and chats that Jack checks for mistakes). "
_TMP = "In Jack, about a temporary chat: it lives only on this device and deletes itself after a while. "
_COPIA = "In Jack Code, a coding assistant: in a temporary session Jack works on a copy of the user's project, then the user applies the changes or throws the copy away. "
NOTE = {
    "Il grafico, dentro al tuo Excel": "title of a tip: Jack can put a chart inside the user's own Excel file",
    "Un modello, un documento per ognuno": "title of a tip: from one Word template Jack makes one document for each person",
    "Con il modello attestato.docx e il foglio iscritti.xlsx, che sono nei Documenti, preparami un attestato per ognuno": "a request the user says to Jack (informal imperative); keep the two file names as they are; 'Documenti' is the Documents folder of Windows",
    "Metti in spese.xlsx, nei Documenti, un grafico a colonne delle spese mese per mese": "a request the user says to Jack (informal imperative); keep the file name as it is; 'Documenti' is the Documents folder of Windows",
    "troppo lungo": "about a text: it is too long",
    "Che cosa devo scriverci sopra?": "Jack asks the user which words to write on the photo or on the PDF",
    "Quando serve la tua mano, Jack ti aspetta": "Title of a short tip. «la tua mano» = your help: when a website needs the person (sign in, robot check), Jack waits for them. Say it naturally, not literally «hand».",
    "senza carta": "Small label under the word Free on the download page: no payment card needed. «carta» is a credit/debit card, never paper.",
    "Senza carta.": "Short note next to the sign-up button: no payment card needed. «carta» is a credit/debit card, never paper.",
    "Gratis, senza carta.": "Short note under the sign-up button: free, no payment card needed. «carta» is a credit/debit card, never paper.",
    "Serve la carta per usare Jack?": "«carta» is a credit/debit card: «Do I need a card to use Jack?»",
    "Scegli Plus": "Button: choose the Plus plan (Plus is a name: keep it).",
    "Servono Plus e il computer acceso.": "Two things are needed: the Plus plan (a name, keep it) and the computer switched on.",
    "Servono Plus, che apre a breve, e il computer acceso.": "Two things are needed: the Plus plan (a name, keep it; it will be available soon) and the computer switched on.",
    "Con Jack Code sul tuo computer": "Small line under the price of the Plus plan: this plan includes Jack Code (a name, keep it) on your computer.",
    "Temporanea": _TMP + "Label of a switch for the next session: «Temporary».",
    "Temporanee": _TMP + "Title of the section of the menu that lists them, plural: «Temporary».",
    "Quando sparisce": _TMP + "Label above the choice of the time: «When it disappears».",
    "Alla chiusura": _TMP + "One of the times: it disappears when the user closes the app: «On closing».",
    "Mi conosci": _TMP + "Choice, the user speaks to Jack: Jack uses what he already knows about the user: «You know me».",
    "Parti da zero": _TMP + "Choice, the user speaks to Jack: Jack uses nothing he knows about the user: «Start from scratch».",
    "Tieni": _TMP + "Button: save it, so that it does not disappear: «Keep».",
    "Tieni questa risposta": _TMP + "Button: «Keep this answer», it does not disappear.",
    "Tieni tutta la chat": _TMP + "Button: «Keep the whole chat».",
    "Tieni tutta la parentesi": _TMP + "Button: «Keep the whole aside» (see «Parentesi privata»).",
    "Tieni un file": _TMP + "Button: «Keep a file».",
    "Tieni i file": _COPIA + "Button: «Keep the files».",
    "Parentesi privata": _TMP + "A private part inside a normal chat that is not saved, like an off-the-record remark: «Private aside». Not a bracket sign.",
    "Una parentesi privata": _TMP + "Title: a private part inside a normal chat that is not saved, like an off-the-record remark: «A private aside». Not a bracket sign.",
    "Parentesi: {}": _TMP + "Title of a private aside inside a chat; {0} is the name of that chat: «Aside: {0}». Not a bracket sign.",
    "Parentesi privata: da qui non si salva niente": _TMP + "Line in the middle of a chat: «Private aside: nothing is saved from here on». Not a bracket sign.",
    "Chiudi la parentesi": _TMP + "Button that ends the private aside and goes back to the normal chat: «End the aside». Not a bracket sign.",
    "Chiudi e cancella": _TMP + "Button: «Close and delete» this chat.",
    "Chat cancellata": _TMP + "Title of the receipt shown after deleting: «Chat deleted».",
    "Nessun ricordo salvato": _TMP + "Line of the receipt: Jack remembered nothing: «No memories saved».",
    "Resta quello che sta fuori da questa chat:": _TMP + "Line of the receipt, above a list of things that were not deleted: «What is outside this chat stays:».",
    "Una cosa che hai scelto di tenere": _TMP + "Item of that list: «One thing you chose to keep».",
    "Usa quello che sai di me": _TMP + "Menu item, the user speaks to Jack: «Use what you know about me».",
    "Applica al progetto": _COPIA + "Button: «Apply to the project».",
    "Applica e tieni la sessione": _COPIA + "Button: «Apply and keep the session».",
    "Butta via": _COPIA + "Button: «Discard».",
    "Butto via tutto?": _COPIA + "Jack asks before discarding the copy and the chat: «Discard everything?».",
    "La copia del progetto": _COPIA + "Item in a list of what was deleted: «The copy of the project».",
    "Porto queste modifiche nel progetto?": _COPIA + "Jack asks: «Apply these changes to the project?».",
    "Tengo questi file?": _COPIA + "Jack asks: «Keep these files?».",
    "Usa la copia": _COPIA + "Button: the version in the copy wins: «Use the copy».",
    "Se vai avanti resta la versione della copia.": _COPIA + "Under a list of files: «If you go on, the version in the copy is kept.»",
    "Jack, in privato": "In Jack Team, first item in the list of the team's chats: a private chat between the user and Jack: «Jack, privately».",
    "Il Team non la legge, e poi sparisce": "In Jack Team, under «Jack, privately»: «The Team can't read it, and then it disappears» (the chat).",
    "Chat private con Jack": "In Jack Team, title of a setting: «Private chats with Jack».",
    "1 file": "Item in a list of what was deleted: «1 file».",
    "{} giorni": "A length of time: «{0} days».",
    "Correggi": _PROGETTO + "Button: the user corrects by hand the short description of the project written by Jack: «Correct».",
    "Da verificare": _PROGETTO + "Label on a possible mistake Jack is not sure about: «To be checked».",
    "Manca ancora": _PROGETTO + "Section title above the things the project still lacks: «Still missing».",
    "Jack ha trovato": _PROGETTO + "Section title above the mistakes Jack found: «Jack found».",
    "Cosa ricorda Jack qui": _PROGETTO + "Section title: «What Jack remembers here» (in this project).",
    "Di cosa si tratta": _PROGETTO + "Label of a text: «What it's about» (the project).",
    "Fallo con Jack": _PROGETTO + "Button next to the next step of the project: «Do it with Jack» (the user does the step together with Jack).",
    "Fallo scrivere a Jack": _PROGETTO + "Button: Jack writes the description instead of the user: «Let Jack write it».",
    "Leggo tutto e ti dico a che punto sei.": _PROGETTO + "Jack speaks: «I'm reading everything and will tell you where you stand» (with the project).",
    "Mostrane un altro": _PROGETTO + "Button under a list of mistakes: «Show one more».",
    "Mostrane altri {}": _PROGETTO + "Button under a list of mistakes: «Show {} more».",
    "Da quando manchi": _PROGETTO + "Title of a box with what changed in the project while the user was away: «While you were away».",
    "Ho trovato": _PROGETTO + "Jack speaks; small label above a problem he found: «I found».",
    "Non risulta più": _PROGETTO + "Small label above a problem that is no longer there: «No longer there».",
    "Scaduta il {}": _PROGETTO + "Small label above a deadline that has passed; {} is a date: «Was due on {}».",
    "Scade il {}": _PROGETTO + "Small label above a deadline; {} is a date: «Due on {}».",
    "I tuoi progetti": _PROGETTO + "Name of a setting: «Your projects».",
    "Ho trovato una cosa nel progetto": _PROGETTO + "Notification title, Jack speaks: «I found something in the project».",
    "Ho ricontrollato «{}»: {}. Se vuoi lo sistemiamo insieme.": _PROGETTO + "Jack speaks: {0} is the project name, {1} a problem he found: «I rechecked «{0}»: {1}. We can fix it together if you like.»",
    "Leggi": _PROGETTO + "Button that opens a message Jack has already written for the user: «Read».",
    "Apri nella posta": _PROGETTO + "Button: opens the message in the user's email app: «Open in email».",
    "Cambialo con Jack": _PROGETTO + "Button: the user and Jack change this text together: «Change it with Jack».",
    "Testo pronto": _PROGETTO + "Label of a text box holding a text Jack has already written: «Ready text».",
    "Ho già scritto il messaggio per {}": _PROGETTO + "Jack speaks; {} is who the message is for: «I've already written the message for {}».",
    "Ho già preparato il testo corretto": _PROGETTO + "Jack speaks: «I've already prepared the corrected text».",
    "Fatta: non avvisarmi": _PROGETTO + "Button next to a deadline: «Done: don't remind me».",
    "Per cominciare mi servono": _PROGETTO + "Jack speaks; title above the documents he would like: «To get started I need».",
    "Un conto in «{}» non torna": _PROGETTO + "{} is a file name. A multiplication in it is wrong: «A calculation in «{}» doesn't add up».",
    "{} viene {}, ma c'è scritto {}.": _PROGETTO + "A wrong calculation in a document: «{0} comes to {1}, but it says {2}», e.g. «4 × 50 comes to 200 €, but it says 250 €».",
    "Dal {} al {} non hai un alloggio": _PROGETTO + "Two dates of a trip: «From {} to {} you have nowhere to stay».",
    "La notte del {} non hai un alloggio": _PROGETTO + "{} is a date: «On the night of {} you have nowhere to stay».",
    "Oggi scade una cosa": _PROGETTO + "Notification title about a deadline: «Something is due today».",
    "Domani scade una cosa": _PROGETTO + "Notification title about a deadline: «Something is due tomorrow».",
    "Tra {} giorni scade una cosa": _PROGETTO + "Notification title: «Something is due in {} days» ({} is 2 or 3).",
    "Nel progetto «{}» c'è scritto: «{}». Se vuoi la prepariamo insieme.": _PROGETTO + "Jack speaks about a deadline: {0} is the project name, {1} the sentence with the deadline copied from a document. «we can prepare it together if you like».",
    "Nome (se vuoi: altrimenti lo sceglie Jack)": _PROGETTO + "Placeholder of the name field: «Name (optional: otherwise Jack picks it)».",
    "Pensiamoci insieme": _PROGETTO + "Button next to something missing: Jack and the user work it out together: «Let's work it out».",
    "Sistemiamolo": _PROGETTO + "Button next to a mistake: Jack and the user fix it together: «Let's fix it».",
    "Va bene così": _PROGETTO + "Button next to a mistake Jack found: the user says it is fine as it is, do not mention it again: «It's fine as is».",
    "Perché?": _PROGETTO + "Button that shows the proof of a mistake: «Why?».",
    "Non ho trovato problemi": _PROGETTO + "Jack checked the numbers, dates and documents and found none: «I found no problems». He does not promise there are none.",
    "Tieni separato dal resto": _PROGETTO + "Switch: «Keep separate from the rest» (this project from the other chats).",
    "Il totale di «{}» non torna": _PROGETTO + "{} is a file name. Its total is wrong: «The total in «{}» doesn't add up». Nothing to do with coming back.",
    "Controllato {}, {}": _PROGETTO + "«Checked {}, {}»: Jack checked the project; the first gap is a day («today», «yesterday», a date), the second a time of day.",
    "Ricontrolla": _PROGETTO + "Button: Jack checks the whole project again: «Check again».",
    "Per oggi ho controllato abbastanza: domani ricomincio.": _PROGETTO + "Jack speaks: he has reached the daily limit of checks: «I've checked enough for today: I'll start again tomorrow».",
    "Mostra tutti ({})": _PROGETTO + "Button under a list of files: «Show all ({})».",
    "pagina {}": _PROGETTO + "Page number of a document: «page {}».",
    "{} di {}": "Only ever between two numbers: «1 of 3» (step 1 of 3).",
    "{} da {} s": "«3 × 10 s»: {0} videos, each {1} seconds long.",
    "Siti, app e giochi": "Section title on Jack's website: the things Jack can create for you — «Websites, apps and games».",
    "Gli dici cosa vuoi. Scegli fra tre bozze.": "Big title on Jack's website. «You tell him (Jack, the assistant) what you want. You choose from three drafts (of a website)».",
    "Tocca quella che ti piace.": "Under three drafts of a website: «Tap the one (the draft) you like».",
    "Il sito è pronto da mandare.": "Jack has finished the website: «The website is ready to share».",
    "Ti chiede, se gli serve": "Short card title, Jack is the subject: «He asks you, if he needs to» (Jack asks the user a question while working).",
    "Ti dice a che punto è": "Short card title, Jack is the subject: «He tells you how far along the work is».",
    "Ti interroga": "Short card title, Jack is the subject: «He quizzes you» (like a teacher before an exam; never a police interrogation).",
    "Da sapere su Linux: Jack usa anche lo schermo, il mouse e la tastiera se hai GNOME (Ubuntu, Fedora, Debian) o se la tua scrivania gira su X11. Con GNOME, la prima volta, ti chiede di uscire dalla sessione e rientrare. Con KDE su Wayland per ora lavora sui file, con i comandi e nel suo browser.": "Note on the download page. GNOME, KDE, X11 and Wayland are names: keep them. «scrivania» is the Linux desktop environment. It works if you have GNOME, OR if your desktop runs on X11 (one of the two is enough). «uscire dalla sessione e rientrare» = log out and log back in. Jack is a he.",
    "Il file e' arrivato a meta'.": _ERRORE + "the transfer was cut: only part of the file was received, it is incomplete. «The file arrived incomplete.»",
    "Tocca il file scaricato col tasto destro, apri «Proprietà» e permettigli di essere eseguito come programma.":
        "On Linux (the GNOME file manager): «Properties», then the switch «Executable as Program». Use the words Linux itself uses in this language.",
    "Aprilo con un doppio clic: Jack si mette da solo tra le tue app.": "On Linux, after the previous step: double-click the file, and Jack adds himself to the list of installed apps.",
    "Linux con ARM": "Which download: «Linux on ARM» (computers with an ARM processor).",
    "Jack per Linux": "Title of the download: «Jack for Linux».",
    "appunti occupati": _ERRORE + "The system clipboard (copy and paste) is busy: «clipboard busy». Nothing to do with notes.",
    "appunti rifiutati": _ERRORE + "The system clipboard (copy and paste) refused the text: «clipboard refused». Nothing to do with notes.",
    "Non riesco a usare gli appunti di questo computer.": _ERRORE + "«appunti» is the clipboard used for copy and paste, not notes: «I can't use this computer's clipboard.»",
    "La scrivania di questo computer non risponde.": _ERRORE + "«scrivania» is the Linux desktop environment, not a piece of furniture: «This computer's desktop isn't responding.»",
    "La scrivania non ci riesce: {}": _ERRORE + "«scrivania» is the Linux desktop environment: «The desktop couldn't do it: {}».",
    "filo chiuso, o troppi messaggi grandi insieme": _ERRORE + "«filo» is the connection between Jack and the computer: «connection closed, or too many large messages at once».",
    "solo testo": _ERRORE + "The connection only accepts text messages: «text only».",
    "si arrotonda al massimo a 15 cifre": _ERRORE + "About rounding a number: «you can round to 15 digits at most».",
    "Faccio più passaggi di fila": "What Jack is doing right now on the user's computer: «Doing several steps in a row».",
    "Guardo la pagina": "What Jack is doing right now: he is looking at a web page: «Looking at the page».",
    "Aspetto «{}»": "What Jack is doing right now: he waits until some words appear on the screen: «Waiting for «{}»».",
    "Che qualità vuoi?": _QUALITA + "The question: «What quality do you want?».",
    "Ho già cominciato con quella identica alla foto. Se ne tocchi un'altra, cambio da qui in poi.": _QUALITA + "Jack speaking: «I've already "
        "started with the one identical to the photo. If you tap another one, I'll switch from here on».",
    "Identica alla foto": _QUALITA + "The best quality: «Identical to the photo».",
    "Precisa": _QUALITA + "The middle quality: «Precise».",
    "Veloce": _QUALITA + "The quickest quality: «Quick».",
    "circa 10 minuti a foto": _QUALITA + "How long it takes: «about 10 minutes per photo».",
    "circa 5 minuti a foto": _QUALITA + "How long it takes: «about 5 minutes per photo».",
    "circa 3 minuti a foto, meno sfumature": _QUALITA + "«about 3 minutes per photo, fewer shades of colour».",
    "circa 3 minuti, meno sfumature": _QUALITA + "«about 3 minutes, fewer shades of colour».",
    "Consigliata": _QUALITA + "Small label next to one of the answers: «Recommended».",
    "Perfetto, continuo così.": _QUALITA + "Jack, when the user picks the quality he is already using: «Perfect, I'll carry on like this».",
    "Va bene, cambio da qui in poi.": _QUALITA + "Jack, when the user picks another quality: «OK, I'll switch from here on».",
    "Avevo già finito: è rimasta quella di prima.": _QUALITA + "Jack, when the answer comes too late: «I had already finished: the quality stayed as it was».",
    # Le pagine «sei stato tu?» e gli avvisi delle schede (23/12/2026): da qui dipende chi entra e che cosa parte.
    "Sei stato tu a creare questo account?": _SEI_TU + "«Was it you who created this account?»",
    "Sei entrato tu?": _SEI_TU + "Someone signed in: «Was it you who signed in?» It is about signing in to an account, not about entering a place.",
    "Vuoi usare questa email per Jack?": _SEI_TU + "«Do you want to use this email address for Jack?»",
    "Sì, sono io": _SEI_TU + "Button that confirms: «Yes, it's me».",
    "No, non sono io": _SEI_TU + "Button that refuses and signs the other person out: «No, it's not me».",
    "Dispositivo scollegato": _SEI_TU + "Title: the other person's device has been signed out: «Device signed out».",
    "Qualcuno si è registrato su Jack con questa email. Se sei tu, conferma: dove ti sei registrato entri da solo.":
        _SEI_TU + "«Someone signed up to Jack with this email address. If it was you, confirm: you'll be signed in automatically where you signed up.»",
    "Da quel dispositivo adesso puoi usare anche i tuoi PC. Torna lì e chiedi di nuovo a Jack quello che ti serviva.":
        _SEI_TU + "«You can now use your PCs from that device too. Go back to it and ask Jack again for what you needed.»",
    "Non l'ho trovato nelle tue parole: può venire da quello che ho appena letto.": "On a card where Jack asks permission; Jack is speaking. The action was NOT asked "
        "by the user: it may come from a page, email or document that Jack has just read, and that somebody else wrote. «I didn't find this in your words: it may come "
        "from what I've just read.»",
    "Attenzione: la mail è di {}, ma la risposta va a un altro indirizzo.": "Warning on a card before a reply is sent: «Careful: the email is from {0}, but the reply "
        "goes to a different address.» {0} is a name with an email address.",
    "Le impostazioni di git di questo progetto fanno partire questi programmi. Se non li conosci, di' di no.": "Warning above a list of programs: «This project's git "
        "settings start these programs. If you don't know them, say no.» «git» is the name of a tool: never translate it.",
    "Scorri per leggere tutto.": "Under a long text in a box: «Scroll to read it all.»",
    "Jack ha bisogno di te": "Title of a notification: Jack is working and is waiting for the user to choose or allow something: «Jack needs you».",
    "Non serve più.": _ATTESA + "The job is over, an answer is no longer needed: «No longer needed».",
    "Tempo scaduto: non è stato fatto niente.": _ATTESA + "Nobody answered in time: «Time's up: nothing was done».",
    "Hai già risposto da un altro dispositivo.": _ATTESA + "«You've already answered from another device».",
    "Hai già detto di no da un altro dispositivo.": _ATTESA + "«You've already said no from another device».",
    "Salvo i disegni": "What Jack is doing right now: «Saving the drawings».",
    "Salvo i disegni…": "What Jack is doing right now: «Saving the drawings…».",
    "Le tue foto in Paint, quasi identiche": "Title of a tip: Jack copies the user's photos in Microsoft Paint and they come out almost identical to the originals.",
    "Quanto ti resta, a colpo d'occhio": "Title of a news card about the little orbit (a planet going round, like in Jack's logo) that shows the user's own usage: «What you have left, at a glance».",
    "Cosa ho fatto": _SCHEDA + "Heading, Jack speaking: «What I've done».",
    "Cosa mi serve da te": _SCHEDA + "Heading, Jack speaking, above what he needs the user to decide or do: «What I need from you».",
    "Cosa farei dopo": _SCHEDA + "Heading, Jack speaking, above his next step: «What I'd do next».",
    "Niente: per ora non devi fare nulla.": _SCHEDA + "Under «What I need from you»: «Nothing: there's nothing you need to do for now».",
    "Non ho potuto controllare che sia riuscita.": _SCHEDA + "Jack speaking about an action he took: «I couldn't check that it worked».",
    "Jack ci sta lavorando": _SCHEDA + "Status: «Jack is working on it».",
    "Scrivo la risposta": _SCHEDA + "What Jack is doing right now: «Writing the answer».",
    "Tocca a te": _SCHEDA + "Status of the chat: it is the user's turn to answer: «Your turn». Nothing to do with touching.",
    "Hai chiesto": _SCHEDA + "Heading above the user's own request: «You asked».",
    "Senza risposta": _SCHEDA + "Status: Jack has not answered the last message: «No reply yet».",
    "Ancora vuota": _SCHEDA + "Status: the chat has no messages yet: «Still empty».",
    "Vai avanti e indietro fra queste due chat": _FIANCO + "Title: «You keep switching between these two chats».",
    "Vai avanti e indietro fra queste tre chat": _FIANCO + "Title: «You keep switching between these three chats».",
    "Te le metto una accanto all'altra? Così le vedi e ci scrivi insieme.": _FIANCO + "«Shall I put them side by side? You'll see them and write in them at the same time.»",
    "Affiancale": _FIANCO + "Button that puts them side by side on the screen: «Put side by side». Short.",
    "Riassunto": "Menu item that opens a short summary of a chat: the noun «Summary».",
    "Se Windows mostra «PC protetto», tocca «Ulteriori informazioni» e poi «Esegui comunque»: succede con le app nuove che non sono ancora nello Store.": _WINDOWS,
    "Apri «Jack.exe» dai Download. Se Windows mostra «PC protetto», tocca «Ulteriori informazioni» › «Esegui comunque».": _WINDOWS,
    "Se il browser dice che il file non viene scaricato di solito, scegli «Mantieni» (in Edge: ⋯ › «Mantieni» › «Mostra altro» › «Mantieni comunque»).":
        _SCHERMO.format("the browsers Chrome and Edge", "«Keep», «Show more», «Keep anyway»; the browser's warning is «isn't commonly downloaded»"),
    "Apri Jack. La prima volta macOS lo ferma perché non viene dall'App Store: vai in «Impostazioni di Sistema» › «Privacy e sicurezza» e scegli «Apri comunque».":
        _SCHERMO.format("macOS", "«System Settings», «Privacy & Security», «Open Anyway»"),
    "Apri il file scaricato e trascina «Jack» nella cartella «Applicazioni».": _SCHERMO.format("macOS", "the «Applications» folder"),
    "Senza scaricare niente: apri «{}» in Safari e scegli «File» › «Aggiungi al Dock». Così però il Mac non si collega a Jack Code: il browser non può lavorare sui file.":
        _SCHERMO.format("Safari on the Mac", "«File», «Add to Dock»") + " {0} is a web address.",
    "Senza scaricare niente: in Edge o Chrome apri Jack e scegli dal menu ⋯ › «App» › «Installa Jack».": _SCHERMO.format("Edge", "«Apps», «Install Jack»"),
    "Tocca l'icona di installazione nella barra dell'indirizzo, oppure menu › «Installa Jack».": _SCHERMO.format("Chrome", "«Install Jack»"),
    "Oppure, senza scaricare file: apri Jack in Chrome e scegli dal menu ⋮ › «Installa app». Nel Play Store arriverà più avanti.": _SCHERMO.format("Chrome on Android", "«Install app»"),
    "Tocca «Condividi», il quadrato con la freccia in su.": _SCHERMO.format("Safari on the iPhone", "«Share»"),
    "Scorri e scegli «Aggiungi alla schermata Home», poi «Aggiungi».": _SCHERMO.format("Safari on the iPhone", "«Add to Home Screen», «Add»"),
    **dict.fromkeys(("Apri «Jack.apk» dalle notifiche o da Download e tocca «Installa». Se Play Protect avvisa, tocca «Altri dettagli» › «Installa comunque».",
                     "Apri il file scaricato (lo trovi anche nelle notifiche o in «Download»).", "Se il telefono lo chiede, consenti al browser di «installare app sconosciute».",
                     "Se compare l'avviso di Play Protect, tocca «Altri dettagli» e poi «Installa comunque»: succede con le app che non vengono dal Play Store.",
                     "Se il telefono dice «App non installata», disinstalla prima il Jack che avevi e riprova: chat e impostazioni restano nel tuo account.",
                     "Tocca «Installa», poi apri Jack e crea l'account gratis, o accedi."), _PLAY),
    # Piu' chat aperte insieme, una accanto all'altra (static/finestre.js): una vista divisa, non un'altra finestra.
    "Apri accanto": "In the menu of a chat: open it side by side with the current chat (split view), on the computer.",
    "Apri una chat accanto": "Button on the computer: open another chat side by side with the current one (split view).",
    "Apri una sessione accanto": "Button in Jack Code: open another coding session side by side with the current one (split view).",
    "Cerca una chat": "Button with a magnifying glass: search for one of your chats.",
    "Mostra anche le altre chat": "Button shown while one of several side-by-side chats fills the whole page: show the other open chats again.",
    "Più chat una accanto all'altra": "Title of a tip: several chats open side by side (split view).",
    "Puoi tenere aperte {} chat insieme: chiudine una per aprirne un'altra.": "{0} is a number, 3 or 4: at most that many chats can be open side by side.",
    "Qui non c'è posto per un'altra chat: allarga la finestra di Jack.": "«la finestra di Jack» is the window of the app on the computer: make that window wider.",
    "Tocca qui per aprire un'altra chat accanto a questa, anche in Code. Trascina il bordo per allargarla, il titolo per spostarla.":
        "Tip pointing at a button. Chats are side by side: «il bordo» is the divider between two chats, «il titolo» is the title at the top of a chat, «la» is the chat. «Code» is Jack Code, never translated.",
    "Trascina per allargare o stringere": "The divider between two side-by-side chats: drag it to make them wider or narrower.",
    "Mandalo al tuo PC": "Button on a phone: «Send it to your PC» (send yourself the link to download Jack on the computer).",
    "Sul computer apri «{}/scarica» e tocca «{}».": "{0}/scarica is a web address, never translate «/scarica»; {1} is the name of a button.",
    "Sul computer apri {}/scarica": "{0}/scarica is a web address, never translate «/scarica».",
    "Un'app vera, nel Dock: collega il Mac a Jack Code e si aggiorna da sola.": "The app of Jack for the Mac: a real app, in the Dock, that connects the Mac to Jack Code and updates itself.",
    **{p: f"How strong the password is: «{e}»." for p, e in (("Debole", "Weak"), ("Così così", "Fair"), ("Buona", "Good"), ("Ottima", "Excellent"))},
    "Ancora {} caratteri": "Under the password box: «{0} more characters» are still needed.",
    "Ancora 1 carattere": "Under the password box: «1 more character» is still needed.",
    "{}% usato": "Under a bar: «{0}% used» of the plan.",
    "{}% usato questa settimana": "Under a bar: «{0}% used this week».",
    "{}% di uso in più": "«{0}% more usage» than the base plan.",
    "{}% sul {}%": "Italian withholding tax: a rate of {0}% on {1}% of the amount.",
    "{} · spento": "{0} is the name of a computer: «{0} · off».",
    "{} · dal {}": "{0} is an email, {1} a date: «{0} · since {1}».",
    "{} · in attesa fino al {}": "An invitation: {0} is a role, {1} a date: «{0} · pending until {1}».",
    "{}: una cosa nuova": "{0} is a date: «{0}: one new thing».",
    "{} di {} MB": "Download in progress: «{0} of {1} MB».",
    "PowerPoint e lavori a orario": "«lavori a orario» = tasks that Jack does by himself at a set time (scheduled tasks).",
    "WhatsApp sul PC, senza giri a vuoto": "Title: Jack uses WhatsApp on the PC without wasting time (no wasted steps).",
    **dict.fromkeys(("Ho almeno 14 anni e accetto i «Termini» e l'«Informativa privacy».",
                     "Continuando con Google dichiari di avere almeno 14 anni e accetti i «Termini» e l'«Informativa privacy»."),
                    "The two names in «» are documents and become links: keep both, in this order, each inside its «»."),
    "Oppure": "Between two ways to sign in: «Or».",
    "Vendita": "Link to the terms of sale.",
    "Presto su": "Small line above the name of a store («Google Play», «App Store») where the app will arrive: «Coming soon to».",
    "Per ogni giorno": "Who the plan Plus is for: «For everyday use». Never «per day»: it stands next to a monthly price.",
    **dict.fromkeys(("3 insieme", "5 insieme", "8 insieme"), "How many background jobs Jack does at the same moment: «3 at once». Not people."),
    "1 alla volta": "How many background jobs Jack does at the same moment: «1 at a time».",
    "8 voci": "Jack can speak with 8 different voices (people's voices, not list items).",
    "Si aggiorna": "The app keeps itself up to date (right below it: «automatically»). Not «updating…».",
    "Stasera": "Time label next to a clock, from 6 pm to midnight: «This evening».",
    "Stanotte": "Time label next to a clock, from midnight to 5 am: the small hours, not the same word as «This evening».",
    **dict.fromkeys(("Tu vivi. Jack lavora.", "Jack · Tu vivi. Jack lavora."), "The slogan, always the same words: «<<Tu vivi.>> <<Jack lavora.>>»."),
    "Tu vivi.": "First half of the slogan «You live. Jack works.» Plain present tense, with the pronoun.",
    "Jack lavora.": "Second half of the slogan «You live. Jack works.» A full sentence in the plain present tense, never a status like «working…».",
    "Grazie a te.": "Third line of the slogan, for paying users: «You live. Jack works. Thanks to you.» It means «because of you», never «you're welcome»." + _SERIE,
    **dict.fromkeys(("Tu guidi.", "Tu pranzi.", "Tu dormi.", "Tu fai la spesa.", "Tu ceni.", "Tu guardi un film.", "Tu fai colazione."), _TITOLO_TU),
    "Jack fa il preventivo.": _TITOLO_JACK + "«preventivo» = the price quote for a customer.",
    "Jack scrive gli appunti.": _TITOLO_JACK + "«appunti» = study notes.",
    "Jack controlla il volo.": _TITOLO_JACK + "Jack keeps an eye on the price of a flight all night.",
    "Jack ti fa il sito.": _TITOLO_JACK + "Jack makes your website for you.",
    "Tu hai vissuto.": "«You live.» in the past, at the end of the day: «You lived.» With the pronoun." + _SERIE,
    "Jack ha lavorato.": "«Jack works.» in the past, at the end of the day: «Jack worked.»" + _SERIE,
    "Jack cresce ogni giorno.": "«Jack gets better every day.» Starts with «Jack».",
    # Le sei coppie della home, «E poi fa anche questo.»: sopra una riga cosa fai tu, sotto cosa fa Jack.
    "Tu parli.": _TITOLO_TU + " Here: you speak to Jack out loud, with your voice.",
    "Jack risponde.": _TITOLO_JACK + "Pair: «You speak. / Jack answers.» He answers you out loud.",
    "Una conversazione vera, a voce, nella tua lingua.": "Under «You speak. / Jack answers.»: a real conversation, spoken out loud, in your language.",
    "Tu dimentichi.": _TITOLO_TU + " Here: you forget something, like an appointment.",
    "Jack ti chiama.": _TITOLO_JACK + "Pair: «You forget. / Jack calls you.» A phone call: he phones you. Never «names you».",
    "All'ora giusta, e ti dice a voce cosa c'è da fare.": "Under «You forget. / Jack calls you.»: he phones at the right time and tells you out loud what there is to do.",
    "Tu sei fuori.": _TITOLO_TU + " Here: you are out, away from home and from your computer.",
    "Jack usa il tuo PC.": _TITOLO_JACK + "Pair: «You're out. / Jack uses your PC.» He operates your computer. Keep the word «PC» if people say it.",
    "Gli scrivi dal telefono: apre i programmi e fa il lavoro.": "Under «You're out. / Jack uses your PC.»: «You write to him from your phone: he opens the programs and does the job.» Jack opens the programs of your computer and does the work, not you.",
    "Tu immagini.": _TITOLO_TU + " Here: you imagine a picture.",
    "Jack disegna.": _TITOLO_JACK + "Pair: «You imagine. / Jack draws.»",
    "Da una frase o da una tua foto, anche in Paint.": "Under «You imagine. / Jack draws.»: «From a sentence or from a photo of yours, even in Paint.» Paint is the Windows program: never translate its name.",
    "Tu fotografi.": _TITOLO_TU + " Here: you take a photo of a receipt or a document.",
    "Jack legge.": _TITOLO_JACK + "Pair: «You take a photo. / Jack reads.» He reads what is written in it.",
    "Scontrini, contratti, appunti: ti dice cosa conta.": "Under «You take a photo. / Jack reads.»: «Receipts, contracts, notes: he tells you what matters.»",
    "Tu dici di sì.": _TITOLO_TU + " Here: you say yes, you approve.",
    "Jack manda.": _TITOLO_JACK + "Pair: «You say yes. / Jack sends.» He sends the email or the message.",
    "Email e messaggi partono solo con il tuo OK.": "Under «You say yes. / Jack sends.»: «Emails and messages go out only with your OK.» Nothing is ever sent before you approve it.",
    "Eri via. Jack no.": "«You were away. Jack wasn't.» Two very short sentences." + _SERIE,
    "Neanche Jack dorme.": "«Jack isn't sleeping either.» Shown at night to someone who is awake.",
    **dict.fromkeys(("prepara il menù di sabato", "mi chiama domani alle 6:30", "disegna un faro al tramonto", "risponde a un cliente arrabbiato"), _MEZZA),
    "mi interroga sul 1929": _MEZZA + "«interroga» = tests me with questions, like a teacher, on the crash of 1929.",
    "Dallo a Jack": "Button: «Give it to Jack» (hand him this job).",
    "Quanto lo fai lavorare?": "Heading above the plans: «How much will you make him work?»",
    "Tu, da oggi": "Label under a dot on a timeline: «You, from today».",
    **dict.fromkeys(("Tu, dal {}", "Tu, dall'{}"), "Label under a dot on a timeline: «You, since {0}». {0} is a date like «16 December»."),
    **dict.fromkeys(("Con Jack dal {}.", "Con Jack dall'{}.", "Con Jack dal {}"), "«With Jack since {0}». {0} is a date like «16 December 2026»."),
    "Con Jack dal {}, con {} dal {}.": "«With Jack since {0}, on {1} since {2}.» {0} and {2} are dates, {1} is the name of the plan (Plus, Pro, Max).",
    "Con Jack dal {}, con l'abbonamento dal {}.": "«With Jack since {0}, subscribed since {1}.» Both are dates.",
    "Con Gratis resti comunque con Jack, dal {}.": "To someone cancelling: «On Free you're still with Jack, since {0}.» {0} is a date.",
    "Da oggi hai {}.": "«From today you have {0}.» {0} is the name of the plan (Plus, Pro, Max).",
    "da oggi hai {}.": "Comes right after the person's name: «Anna, from today you have {0}.» Lower case. {0} is the name of the plan (Plus, Pro, Max).",
    "Il tuo piano è {}.": "«Your plan is {0}.» {0} is the name of the plan (Plus, Pro, Max).",
    "Jack non ha pubblicità: lo tieni acceso anche tu.": "Thanks to someone who has just subscribed: «Jack has no ads: you help keep him running too.»",
    "Jack resta acceso e senza pubblicità anche grazie a te.": "Thanks to paying users: «Jack keeps running, with no ads, thanks to you too.» No ads = Jack shows no advertising.",
    "Dagli un lavoro": "Button: «Give him a job» (hand Jack something to do, not employment).",
    "Digli cosa manca": "Button: «Tell him what's missing» (suggest something Jack can't do yet).",
    "Avevi iniziato da qui": "Small label above the request the person typed on the site before signing up: «You started from here».",
    "Quando entri lo trovi già scritto:": "On the sign-up page, above the request the person typed on the site: «Once you're in, you'll find it already typed:»",
    "Finisci tu la frase. Quando entri la trovi scritta, pronta da mandare.": "Under a headline to complete («You live. Jack ___»): «Finish the sentence yourself. Once you're in, you'll find it typed, ready to send.»",
    "Adesso": "Time label on a clock and on a phone notification: «Now».",
    "Pronto": "Status label on a finished job: «Ready».",
    "Chiuso bene.": "Headline about the security of your account: «Well locked.» (nobody else gets in).",
    # L'audio di Jack (22/12): scritte brevi della voce, dei vocali e di «Leggi ad alta voce».
    "Ascolta": "Button on a voice message in the chat: «Listen» (play it). An imperative verb, not a noun.",
    "Trascrizione": "Button under a voice message: shows «Transcript», the text of what was said. A noun.",
    "Tu:": "Label before the person's own words in the live subtitles of a voice conversation: «You:».",
    "Scrivo…": "Short status while the app turns the person's speech into text: «Writing…» (Jack is writing it down).",
    "Un istante…": "Short status while the microphone is starting: «One moment…».",
    "Quello predefinito": "In the list of microphones to choose from: «The default one» (the device's default microphone).",
    "Microfono spento": "Status during a call with Jack when the person muted the microphone: «Microphone off» (muted).",
    "Registra un vocale": "Menu item: «Record a voice message» (a short audio message, like on WhatsApp).",
    "‹ Scorri per annullare": "Hint while recording a voice message: «‹ Slide to cancel». Keep the arrow «‹» at the start.",
    "Manda un vocale a Jack": "Title of a «What's new» card: «Send Jack a voice message».",
    "La linea è lenta…": "Status in a voice conversation: «The connection is slow…» (internet, not a phone line).",
    "Tocca per mandare subito": "Under the sphere while Jack listens: «Tap to send now» (send what you said without waiting).",
    "Tocca per sentire Jack": "The phone blocked the sound: «Tap to hear Jack».",
    "In pausa: tocca per riprendere": "Jack's voice was paused by the phone: «Paused: tap to resume».",
}

# Le domande di Jack prima di fare una cosa (app/domande.py), le stesse dette mentre la fa e la scheda sullo schermo del PC (app/cornice.py).
# Il senso in inglese, una per una: da sole «Blocco {}?», «Programma» e «Lancio le prove» si capiscono male.
_NOMI = ("{0} and {1} become names that never change their ending: if this language has cases, put a word like «computer», «file», «program» or "
         "«contact» before the name, so that the sentence is correct with the name in its basic form. ")
_QUANTI = ("{0} is a number, 2 or more: if the noun changes with the number in this language, write it so that every number fits, like "
           "«Delete chats ({0})?».")
_MINUTI = "{0} is a number, 2 or more: if the noun changes with the number in this language, use the abbreviation, like «min»."
_CHIEDE = ("Title of a small card: Jack is about to do this and asks for the OK first. One short, natural question, the shortest a native app would use "
           "here (like «Update Firefox on PC1?»), built the same way in ALL these questions. In Swedish, Norwegian and Croatian use the infinitive "
           "(«Uppdatera Firefox på PC1?»), never the present. ")
_FA = "What Jack is doing right now, the same person, tense and form as «Apro {}» = «<<Apro {}>>» and «Guardo lo schermo» = «<<Guardo lo schermo>>». In German: «Ich öffne…». "
_SI = ("Button under Jack's question: the user tells him to go ahead. One verb, the same form as the buttons «Aggiorna» = «<<Aggiorna>>» and "
       "«Elimina» = «<<Elimina>>». Here: ")
_RISCHIO = "One line of warning under Jack's question, before the user says yes: "
_PC = "On a small card in the corner of the computer's screen while Jack is using it. "
_COMPUTER, _FILE = "{0} is the name of a computer.", "{0} is the name of a file."
NOTE |= {f + "?": _CHIEDE + _NOMI + e for f, e in {
    "Eseguo questo comando su {}": "«Run this command on {0}?» " + _COMPUTER,
    "Aggiorno {} su {}": "«Update {0} on {1}?» {0} is a program, {1} the name of a computer.",
    "Aggiorno tutti i programmi su {}": "«Update all the programs on {0}?» " + _COMPUTER,
    "Installo {} su {}": "«Install {0} on {1}?» {0} is a program that isn't there yet, {1} the name of a computer.",
    "Installo quello che serve al progetto": "«Install what the project needs?» A software project.",
    "Disinstallo {} da {}": "«Uninstall {0} from {1}?» {0} is a program, {1} the name of a computer.",
    "Elimino {} da {}": "«Delete {0} from {1}?» {0} is a file, {1} the name of a computer.",
    "Elimino la cartella {} da {}": "«Delete the folder {0} from {1}?» {1} is the name of a computer.",
    "Creo la cartella {} su {}": "«Create the folder {0} on {1}?» {1} is the name of a computer.",
    "Copio {} in {}": "«Copy {0} to {1}?» {0} is a file, {1} a folder.",
    "Sposto {} in {}": "«Move {0} to {1}?» {0} is a file, {1} a folder.",
    "Rinomino {} in {}": "«Rename {0} to {1}?» {0} is the old name of a file, {1} the new one.",
    "Apro {} su {}": "«Open {0} on {1}?» {0} is a program, a file or a folder, {1} the name of a computer.",
    "Apro questo su {}": "«Open this on {0}?» " + _COMPUTER,
    "Chiudo {} su {}": "«Close {0} on {1}?» {0} is a program, {1} the name of a computer.",
    "Avvio {} su {}": "«Start {0} on {1}?» {0} is a program, {1} the name of a computer.",
    "Avvio questo programma su {}": "«Start this program on {0}?» " + _COMPUTER,
    "Avvio il progetto su {}": "«Start the project on {0}?» To run a software project. " + _COMPUTER,
    "Lancio le prove del progetto": "«Run the project's tests?» Software tests.",
    "Salvo le modifiche del progetto con git": "«Save the project's changes with git?» «git» is the name of a tool: never translate it.",
    "Mando online le modifiche del progetto": "«Send the project's changes online?» To upload them to the internet.",
    "Premo questi tasti su {}": "«Press these keys on {0}?» The keys of the keyboard. " + _COMPUTER,
    "Incollo gli appunti nel terminale di {}": "«Paste the clipboard into the terminal of {0}?» «appunti» is what was copied, never notes. " + _COMPUTER,
    "Spengo {}": "«Shut down {0}?» " + _COMPUTER,
    "Riavvio {}": "«Restart {0}?» " + _COMPUTER,
    "Controllo i file di Windows su {}": "«Check the Windows files on {0}?» To see whether the system files are damaged. " + _COMPUTER,
    "Controllo il disco di {}": "«Check the disk of {0}?» " + _COMPUTER,
    "Cambio questa impostazione su {}": "«Change this setting on {0}?» " + _COMPUTER,
    "Metto la luminosità di {} al {}%": "«Set the brightness of {0} to {1}%?» " + _COMPUTER,
    "Metto il volume di {} al {}%": "«Set the volume of {0} to {1}%?» " + _COMPUTER,
    "Tolgo l'audio a {}": "«Mute {0}?» To switch its sound off. " + _COMPUTER,
    "Riaccendo l'audio di {}": "«Unmute {0}?» To switch its sound back on. " + _COMPUTER,
    "Blocco {}": "«Lock {0}?» To lock the computer, so that it asks for the password; never to block or stop it. " + _COMPUTER,
    "Spengo lo schermo di {}": "«Turn off the screen of {0}?» " + _COMPUTER,
    "Posso usare mouse e tastiera di {}": "«Can I use the mouse and keyboard of {0}?» " + _COMPUTER,
    "Posso usare mouse e tastiera di PC1": "«Can I use the mouse and keyboard of PC1?» PC1 is the name of a computer.",
    "Accendo {}": "«Turn on {0}?» " + _COMPUTER,
    "Cambio questo file": "«Change this file?»",
    "Scrivo il file {}": "«Write the file {0}?» " + _FILE,
    "Scrivo il file Preventivo-Rossi.pdf": "«Write the file Preventivo-Rossi.pdf?» Keep the file name as it is.",
    "Modifico il file {}": "«Edit the file {0}?» " + _FILE,
    "Elimino il file {}": "«Delete the file {0}?» " + _FILE,
    "Riporto {} com'era prima": "«Put {0} back the way it was?» To undo the changes to a file. " + _FILE,
    "Mando questo messaggio": "«Send this message?»",
    "Mando questo a {}": "«Send this to {0}?» {0} is who receives it: a person's name, a phone number or an email address.",
    "Mando questo a Mario Rossi": "«Send this to Mario Rossi?» A person's name.",
    "Creo questo foglio": "«Create this spreadsheet?»",
    "Creo questo documento": "«Create this document?»",
    "Aggiungo questo al calendario": "«Add this to the calendar?»",
    "Creo questa playlist": "«Create this playlist?»",
    "Aggiungo questo alle cose da fare": "«Add this to the to-do list?»",
    "Segno questa cosa come fatta": "«Mark this as done?» Something on the to-do list.",
    "Scrivo questa pagina": "«Write this page?»",
    "Posso usare {} di {}": "«Can I use {0} from {1}?» {0} is the name of a function, {1} the name of an app.",
    "Posso usare quest'app": "«Can I use this app?»",
    "Elimino questa chat": "«Delete this chat?»",
    "Elimino {} chat": "«Delete {0} chats?» " + _QUANTI,
    "Elimino {} sessioni di Jack Code": "«Delete {0} Jack Code sessions?» " + _QUANTI,
    "Elimino {} chat con «{}» nel titolo": "«Delete {0} chats with «{1}» in the title?» " + _QUANTI,
    "Creo questo promemoria": "«Create this reminder?»",
    "Elimino questo promemoria": "«Delete this reminder?»",
    "Programmo questa chiamata per te": "«Schedule this call for you?» Jack will phone the user at a set time.",
    "Pubblico questa pagina su internet": "«Publish this page on the internet?»",
    "Tolgo questa tua app da internet": "«Take this app of yours off the internet?»",
    "Scrivo questo nel Team": "«Write this in the Team?» In the group chat of the user's Team.",
    "Cambio le schede del Team": "«Change the Team's cards?» The cards of the jobs on the Team's board.",
    "Creo questo documento nel Team": "«Create this document in the Team?»",
    "Scrivo questo nel tuo registro": "«Write this in your log?»",
    "Tolgo questa voce dal tuo registro": "«Remove this entry from your log?»",
    "Archivio queste chat": "«Archive these chats?»",
    "Segno dove sta questa cosa": "«Note down where this thing is?» So that the user can find it again.",
    "Tolgo questa cosa segnata": "«Remove this note?» Where a thing was, noted down earlier.",
    "Creo queste schede per studiare": "«Create these flashcards?» To study with.",
    "Cambio l'ora del ripasso": "«Change the time of your review?» The daily study review.",
    "Scrivo questo nel tuo diario": "«Write this in your diary?»",
    "Fermo questo lavoro": "«Stop this job?» Something Jack is doing in the background.",
    "Apro questo indirizzo sul PC": "«Open this address on the PC?» A web address.",
}.items()}
# Le stesse cose dette mentre le fa (BREVI): senza punto interrogativo, nella forma di «Apro {}».
NOTE |= {f: _FA + _NOMI + NOTE[f + "?"].split(_NOMI)[1].replace("?»", "»") + " (Here he is already doing it: not a question.)" for f in (
    "Aggiorno {} su {}", "Aggiorno tutti i programmi su {}", "Installo {} su {}", "Installo quello che serve al progetto", "Disinstallo {} da {}",
    "Elimino {} da {}", "Elimino la cartella {} da {}", "Creo la cartella {} su {}", "Copio {} in {}", "Sposto {} in {}", "Rinomino {} in {}",
    "Apro {} su {}", "Chiudo {} su {}", "Avvio {} su {}", "Avvio il progetto su {}", "Lancio le prove del progetto",
    "Salvo le modifiche del progetto con git", "Mando online le modifiche del progetto", "Spengo {}", "Riavvio {}",
    "Controllo i file di Windows su {}", "Controllo il disco di {}")}
NOTE |= {b: _SI + e for b, e in {
    "Installa": "«Install» a program.", "Disinstalla": "«Uninstall» a program.", "Lancia": "«Run» the tests of a software project (never «throw»).",
    "Premi": "«Press» some keys of the keyboard.", "Incolla": "«Paste» (what was copied).", "Riavvia": "«Restart» the computer.",
    "Riaccendi": "«Unmute»: switch the sound back on.", "Blocca": "«Lock» the computer, so that it asks for the password.",
    "Programma": "«Schedule» a phone call: a verb, never a program.", "Pubblica": "«Publish» a page on the internet."}.items()}
NOTE |= {r: _RISCHIO + e for r, e in {
    "Non va nel Cestino: poi non si può recuperare.": "«It doesn't go to the Recycle Bin: you can't get it back afterwards.» A file is about to be deleted. "
                                                      "Use the name that Windows gives to its Recycle Bin in this language.",
    "Quello che non hai salvato si può perdere.": "«Anything you haven't saved may be lost.»",
    "Le modifiche escono dal tuo PC.": "«The changes leave your PC.» They are uploaded to the internet.",
    "Può durare parecchi minuti.": "«It can take several minutes.»",
    "Non si può annullare.": "«This can't be undone.» Nothing has been deleted yet: never say that it has."}.items()}
NOTE |= {f: _PC + e for f, e in {
    "Per fermare Jack premi Esc": "«To stop Jack, press Esc»: the Esc key of the keyboard.",
    "Ferma Jack · anche con Esc": "Shown next to the stop button: «Stop Jack · Esc works too». «Ferma» is a command to the computer, like «Stop».",
    "Non tocco più niente": "Jack speaking, after the user has stopped him: «I won't touch anything else».",
    "{} passaggi in {}": "When he has finished: «{0} steps in {1}». {1} is a length of time like «2 min 10 s». {0} is a number: if the noun changes with the number in this "
                          "language, write it so that every number fits, like «Steps: {0}, in {1}».",
    "Ci ho messo {}": "Jack speaking, when he has finished: «It took me {0}». {0} is a length of time like «2 min 10 s».",
    "Il mouse è tuo": "The user has moved the mouse, so Jack lets go of it for a while: «The mouse is yours».",
    "Riparto tra {} s": "Jack speaking, waiting while the user moves the mouse: «I'll carry on in {0} s». {0} is a number of seconds.",
    "Schermo in diretta": "The user is watching this computer's screen from the phone: «Live screen».",
    "Si vede sul tuo telefono": "This computer's screen: «It's showing on your phone».",
    "Diretta finita": "The computer's screen is no longer shown on the phone: «Live view ended».",
    "Lo schermo non si vede più": "«The screen isn't being shown any more» (on the phone).",
    "manca meno di un minuto": "How long the job still takes, in lower case: «less than a minute left».",
    "manca circa un minuto": "How long the job still takes, in lower case: «about a minute left».",
    "manca circa {} minuti": "How long the job still takes, in lower case: «about {0} minutes left». " + _MINUTI,
    "Ultimi ritocchi": "The last bit of a drawing: «Finishing touches».",
    "Colore {} di {}": "Jack paints one colour at a time: «Colour {0} of {1}». Both are numbers."}.items()}
NOTE |= {f: _FA + e for f, e in {
    "Apro Paint": "«Opening Paint». Paint is the Windows program: never translate its name.", "Apro la pagina": "«Opening the page»: a web page.",
    "Aspetto un attimo": "«Waiting a moment».", "Porto davanti {}": "«Bringing {0} to the front». {0} is the name of a window.",
    "Clicco": "«Clicking».", "Clicco {}": "«Clicking {0}». {0} is the name of a button.", "Scorro in su": "«Scrolling up».",
    "Scorro in giù": "«Scrolling down».", "Leggo i pulsanti": "«Reading the buttons» (on the screen).",
    "Disegno in Paint": "«Drawing in Paint»: a verb, he is drawing; never the noun «a drawing». Paint is the Windows program: never translate its name.",
    "Lavoro sul PC": "«Working on the PC»: a verb, never the noun «work».", "Faccio l'abbozzo": "«Making the rough sketch» of a drawing.",
    "Guardo i particolari della foto": "«Looking at the details of the photo».", "Dipingo i particolari": "«Painting the details».",
    "Cambio la qualità": "«Changing the quality» of the drawing he is making."}.items()}
# Le spiegazioni che nominano la scheda: «scheda» da sola diventa una linguetta del browser.
NOTE |= dict.fromkeys((
    "Chiedigli cose da fare sullo schermo («apri Excel e…»): guarda, clicca e scrive. Una scheda in alto a destra ti dice cosa sta facendo, e lo fermi quando vuoi: col suo pulsante o con Esc.",
    "Da sapere sul Mac: quando Jack usa mouse e tastiera, o quando guardi lo schermo dal telefono, sul Mac non compaiono ancora la scheda in alto a destra, il pulsante per fermarlo e l'icona vicino all'orologio che ci sono su Windows. Per fermare Jack porta il puntatore nell'angolo in alto a sinistra dello schermo, oppure tocca Stop in chat.",
    "Quando Jack usa mouse e tastiera, su Windows una scheda in alto a destra ti dice cosa sta facendo. Lo fermi quando vuoi: col suo pulsante, con Esc, o dal telefono con Stop.",
    "Sul PC premi Esc, o il pulsante nella scheda in alto a destra. Dal telefono tocca Stop.",
), "«la scheda in alto a destra» is a small card that Jack shows in the top right corner of the computer's screen: never a tab of the browser, never a sheet.")
NOTE |= {
    "Posso andare avanti?": "Jack asks the user before he goes on with a job: «Can I go ahead?».",
    "PC1 · Documenti › Lavori": "Where a file is: the computer PC1, then the folders «Documents» › «Jobs». Keep «PC1 · » and the arrow.",
    "Cerca per nome, email o link di una pagina": "Hint inside a search box, for who runs Jack: «Search by name, email or a page's link».",
    "Pagine online": "Title of a list: the web pages that users have published: «Online pages».",
    "Togliere «{}»?": "Title of a card that asks for confirmation: «Remove «{0}»?» {0} is the title of a page, taken off the internet.",
    "Non potrà più entrare finché non lo riattivi, ed esce subito da tutti i dispositivi. Le sue pagine e le chat che ha condiviso non si aprono più. I suoi dati restano.":
        "To who runs Jack, before suspending somebody's account: «They won't be able to sign in until you reactivate them, and they are signed out of all "
        "devices right away. Their pages and the chats they shared no longer open. Their data stays.»",
    "Questo sito l'ha spento chi gestisce Jack, dopo una segnalazione. Se pensi a un errore, scrivici da Assistenza.":
        "To the owner of a website: «Whoever runs Jack has taken this site offline, after a report. If you think it's a mistake, write to us from Support.»",
}

_RISERVA = ("About signing in with a second step: after the password, six digits shown by an authenticator app on the phone. The «<<Codici di riserva>>» are eight "
            "codes saved beforehand, each good once, to get in without the phone: always call them with that same word, in the form the sentence needs. ")
_ACCESSO = "Message on the sign-in page. "
NOTE |= {f: _RISERVA + e for f, e in {
    "Codice di riserva": "Label of a field, singular of that name: «Backup code».",
    "codice di riserva": "Words typed in a search, all lowercase: «backup code».",
    "codici di riserva": "Words typed in a search, all lowercase: «backup codes».",
    "Usa un codice di riserva": "Button, to type one of them instead of the six digits: «Use a backup code».",
    "Usa il codice dell'app": "Button, to go back to the six digits of the app: «Use the code from the app».",
    "Nuovi codici": "Button next to that name: «New codes».",
    "Nuovi codici di riserva": "Title of the small window where the user makes new ones: «New backup codes».",
    "Quelli di prima smettono di funzionare.": "In that window: the codes the user already has will stop working once the new ones are made: «The old ones stop working.»",
    "Te ne resta 1: serve per entrare se perdi il telefono.": "Under that name: «You have 1 left: you need it to get in if you lose your phone.»",
    "Te ne restano {}: servono per entrare se perdi il telefono.": "Under that name: «You have {0} left: you need them to get in if you lose your phone.» {0} is a number from 2 to 8.",
    "Li hai usati tutti: senza, se perdi il telefono resti fuori.": "Under that name: «You've used them all: without them, if you lose your phone you're locked out.»",
    "Scrivi le sei cifre che vedi nell'app di autenticazione.": "Under the title «<<Verifica in due passaggi>>»: «Type the six digits you see in the authenticator app.»",
    "Scrivi uno dei codici di riserva che hai salvato.": "Under the title «<<Verifica in due passaggi>>»: «Type one of the backup codes you saved.»",
    "Il codice ha sei cifre.": "The user typed fewer than six: «The code has six digits.»",
    "Codice sbagliato, scaduto o già usato: scrivi quello nuovo.": "The app shows a new code every 30 seconds: «Wrong, expired or already used code: type the new one.»",
    "Codice di riserva sbagliato o già usato.": "«Wrong or already used backup code.»",
    "Il tempo per il codice è finito: accedi di nuovo.": "The user took too long to type the six digits: «Time's up for the code: sign in again.»",
    "La verifica in due passaggi è spenta.": "It is not turned on: «Two-step verification is off.»",
    "Un codice dal telefono": "Title of the step where the user adds Jack to the authenticator app: «A code from your phone».",
    "Per entrare, oltre alla password, servirà un codice che leggi sul telefono. Così chi scopre la password resta fuori.":
        "Under that title: «To sign in, besides the password, you'll need a code you read on your phone. That way, anyone who finds out the password stays out.»",
    "Apri sul telefono un'app per i codici, per esempio Google Authenticator, e inquadra il QR qui sotto.":
        "Read on the computer: «On your phone, open an authenticator app, for example Google Authenticator, and scan the QR code below.»",
    "Serve un'app per i codici, per esempio Google Authenticator.": "Read on the phone: «You need an authenticator app, for example Google Authenticator.»",
    "Aggiungi Jack all'app dei codici": "Button on the phone, it opens the authenticator app: «Add Jack to the authenticator app».",
    "Codice QR da inquadrare col telefono": "Read aloud to blind users, it describes the picture: «QR code to scan with your phone».",
    "Preferisci scrivere la chiave a mano?": "Instead of scanning the QR code, the user can type the setup key (letters and digits) into the authenticator app: «Would you rather type the key by hand?»",
    "Scegli una password nuova, diversa da quelle che usi altrove. Gli altri tuoi dispositivi verranno scollegati: ci rientri con quella nuova.":
        "«Choose a new password, different from the ones you use elsewhere. Your other devices will be signed out: you sign back in there with the new one.»",
    "Proteggi il tuo account": "Title of a small guide that opens by itself: «Protect your account».",
    "Codice sbagliato: controlla l'ultima email che ti abbiamo mandato.": "The code sent by email: «Wrong code: check the last email we sent you.»",
    "Troppi codici sbagliati: chiedine uno nuovo.": "The code sent by email: «Too many wrong codes: ask for a new one.»",
    "Aspetta {} secondi prima di chiedere un altro codice.": "The code sent by email: «Wait {0} seconds before asking for another code.»",
    "È la prima volta che entri da questo dispositivo e il tuo account non ha un'email. Aggiungila da un dispositivo dove sei già dentro, poi riprova.":
        "«This is the first time you sign in from this device and your account has no email. Add one from a device where you're already signed in, then try again.»",
    "Ti abbiamo mandato un codice a {}: scrivilo qui sotto per confermare. Vale {} minuti.":
        "This is another code, sent by email. {0} is an email address, {1} is a number: «We've sent a code to {0}: type it below to confirm. It's valid for {1} minutes.»",
    "Il codice era scaduto. Te ne abbiamo mandato un altro a {}: scrivilo qui sotto. Vale {} minuti.":
        "This is another code, sent by email. {0} is an email address, {1} is a number: «The code had expired. We've sent you another one at {0}: type it below. It's valid for {1} minutes.»",
    "Fatto: ora il tuo account è più protetto.": "At the end of that guide: «Done: your account is safer now.»",
    "Oltre alla password, Jack ti chiede il codice di un'app come Google Authenticator: anche chi scopre la password non entra. La accendi in Privacy e sicurezza. Lì crei anche "
    "i codici di riserva, per entrare se perdi il telefono.": "The page «Privacy e sicurezza» is called «<<Privacy e sicurezza>>». «La accendi» = you turn on two-step verification there.",
}.items()}
NOTE |= {
    "È la prima volta che entri da questo dispositivo. Per sicurezza apri l'email che ti ho mandato a {} alle {} e tocca il pulsante, poi riprova.":
        "Jack speaks. {0} is an email address, {1} is the time it was sent, like 18:17: «This is the first time you sign in from this device. To be safe, open the email I "
        "sent to {0} at {1} and tap the button, then try again.»",
    "È la prima volta che entri da questo dispositivo e devo sapere che sei tu. Oggi ti ho già mandato diverse email a {}: apri l'ultima e tocca il pulsante, o riprova domani.":
        "Jack speaks. {0} is an email address; «l'ultima» is the most recent of those emails.",
    "È la prima volta che entri da questo dispositivo e devo sapere che sei tu, ma adesso non riesco a mandarti l'email. Riprova tra poco.": "Jack speaks: he needs to be sure it's really you.",
    "Troppi tentativi: riprova tra {} minuti.": _ACCESSO + "«Too many attempts: try again in {0} minutes.» " + _QUANTI,
    "Troppi tentativi: riprova tra {} ore.": _ACCESSO + "«Too many attempts: try again in {0} hours.» " + _QUANTI,
    "Email confermata! Dove ti sei registrato entri da solo: qui puoi accedere con la tua password.":
        _ACCESSO + "«Email confirmed! On the device where you signed up, Jack opens by itself: here you can sign in with your password.»",
    "Fatto: quell'account non esiste più, e nessuno può usare la tua email.":
        _ACCESSO + "Someone had signed up with the user's email and the user said «it wasn't me»: «Done: that account no longer exists, and nobody can use your email.»",
    "Fatto: questo indirizzo non è stato collegato a nessun account.": _ACCESSO + "«Address» is the email address: «Done: this address hasn't been linked to any account.»",
    "Usa un'email che tieni: quelle temporanee spariscono dopo pochi minuti e non potresti più recuperare l'account.":
        _ACCESSO + "«Use an email address you'll keep: temporary ones disappear after a few minutes, and you couldn't recover your account.»",
    "Se l'account aspetta la conferma, ti abbiamo mandato un link nuovo.": _ACCESSO + "«If the account is waiting to be confirmed, we've sent you a new link.»",
    "Se l'email è collegata a un account, ti abbiamo mandato un link: vale un'ora.": _ACCESSO + "«If the email belongs to an account, we've sent you a link: it works for one hour.»",
}


# L'alfabeto di ogni lingua che non usa quello latino.
ALFABETI = {
    "uk": "CYRILLIC", "ru": "CYRILLIC", "bg": "CYRILLIC", "ar": "ARABIC", "fa": "ARABIC", "ur": "ARABIC", "he": "HEBREW",
    "el": "GREEK", "zh": "CJK", "ja": "HIRAGANA KATAKANA KATAKANA-HIRAGANA CJK", "ko": "HANGUL CJK", "hi": "DEVANAGARI",
    "mr": "DEVANAGARI", "bn": "BENGALI", "gu": "GUJARATI", "pa": "GURMUKHI", "ta": "TAMIL", "te": "TELUGU",
    "kn": "KANNADA", "ml": "MALAYALAM", "th": "THAI",
}
_LATINO = {"LATIN", "FEMININE", "MASCULINE", "MODIFIER", "SUPERSCRIPT", "FULLWIDTH", "HALFWIDTH", "IDEOGRAPHIC"}


def _app_da_collegare() -> dict[str, str]:
    """Le righe corte dell'elenco dei Connettori: da sole («Conto e movimenti», «Da fare») si capiscono male."""
    app, categorie = catalogo_app()
    note = {}
    for nome, (descr, *sa) in app:
        note[descr] = f"Short line under the app «{nome}» in a list of apps: what it holds or does. Keep it short."
        note |= {s: f"What the assistant Jack can do with the app «{nome}» once connected (Jack does it, third person)." for s in sa}
    for titolo, breve in categorie:
        note[breve] = f"Very short tab name (one or two words) for the group of apps «{titolo}»."
        note[titolo] = "Heading of a group of apps."
    return note


_PANNELLO = "The side panel of an app for programmers, with a web browser, the files and a terminal inside, like VS Code. "
NOTE |= {f: _PANNELLO + e for f, e in {
    "Browser": "Name of a section: the web browser.", "Attività in background": "Name of a section: «Background tasks», programs left running (never a business or a hobby).",
    "Niente in background": "«Nothing running in the background».", "Comando": "Hint in the terminal's input: a command to type, like «dir».",
    "Come nel pannello": "Menu: show the web page as wide as the panel: «Panel size».", "Come su un telefono": "Menu: show the web page as wide as on a phone: «Phone size».",
    "Come su un computer": "Menu: show the web page as wide as on a computer: «Desktop size».", "Nuova scheda": "Button: a new tab of the web browser.",
    "Chiudi la scheda": "Button: close this tab of the web browser.", "Vedi le scritte": "Button: see what a running program has printed: «View output».",
    "Finito con un errore": "State of a program: «Finished with an error».", "Finito con codice {}.": "State of a program: «Finished with code {0}.» A number.",
    "Scrivi al programma": "Hint in the terminal's input: type something for the running program, which will read it: «Type to the program».",
    "Copio la chiave": "Jack says what he is doing now: «Copying the key», an access key of a website (API key), never a metal key.",
    "Incollo la chiave": "Jack says what he is doing now: «Pasting the key», an access key of a website (API key), never a metal key.",
    "I file della sessione": "Tooltip: the files of this work session.", "Pannello laterale": "Tooltip: «Side panel».",
    "Naviga tu, o chiedi a Jack di farlo.": "Under an empty browser tab: «Browse yourself, or ask Jack to do it.»",
    "Esci da tutti i siti": "Menu of the browser: «Sign out of all websites».", "Uscire da tutti i siti?": "Question: «Sign out of all websites?»",
    "Nel browser di Jack dovrai rifare gli accessi. Il tuo browser non cambia.": "«You'll have to sign in again in Jack's browser. Your own browser doesn't change.»"}.items()}
NOTE = _app_da_collegare() | NOTE
_SUA_CHAT = "The user asked how to do something with a chat of the Jack app. «Accanto al suo nome» is the name of that chat in the menu: «next to its name», never the name of a person. "
NOTE |= {"Dai tre puntini accanto al suo nome, nel menu: " + f: _SUA_CHAT for f in (
    "**Archivia**. La ritrovi in Impostazioni › Chat.", "**Blocca con PIN**. Il PIN si crea la prima volta.", "**Condividi**. Fa un link che si apre senza account; lo spegni quando vuoi.", "**Elimina**. Non si può annullare.",
    "**Fissa in alto**.", "**Rinomina**. Oppure scrivimi «rinomina questa chat» e il nome che vuoi.", "**Scarica la chat**.")}
NOTE |= {"È una parentesi: dai tre puntini accanto al suo nome, **Chiudi la parentesi**. Quello di cui avete parlato qui non resta.": _SUA_CHAT + "This one is a private aside, like an off-the-record remark, not a bracket sign: «This is an aside: … What you talked about here is not kept.»",
         "Sono in **Impostazioni › Chat**: da lì le riprendi o le elimini.": "Where the archived chats are: «They are in **Settings › Chat**: from there you can take them back or delete them.» Never «I am».",
         "In alto nel menu: **Code**, accanto a «Chat». È compreso dal piano Plus in su.": "Where a section of the app is. «Code» is its name, as in Jack Code, an English word about programming: never translate it, it has nothing to do with queues.",
         "«{}» è spento (grigio): prima": "«{0}» is a button that can't be pressed yet, it is greyed out: «{0}» is off (grey): first… The rest of the sentence follows."}
_GUIDA = "While the user looks at a web page, Jack draws a coloured frame around the button to use next, with a small label beside it. The user does the click, not Jack. "
_VOCE_GUIDA = _GUIDA + "Big text of the label, an instruction to the user, as short as possible: "
_SOTTO_GUIDA = _GUIDA + "Small second line of the label: "
_DETTO_GUIDA = _GUIDA + "Jack answers in the chat: "
NOTE |= {f: _VOCE_GUIDA + e for f, e in {
    "Comincia da qui": "«Start here».", "Guarda qui": "«Look here».", "Leggi, e se ti va bene metti la spunta": "«Read it, and tick the box if you agree».",
    "Accendi quello che vuoi": "«Turn on what you want» (switches).", "Spegni quello che non vuoi": "«Turn off what you don't want» (switches).", "Accendi «{}»": "«Turn on «{0}»», a switch.", "Spegni «{}»": "«Turn off «{0}»», a switch.",
    "Metti la spunta su «{}»": "«Tick «{0}»», a checkbox.", "Togli la spunta da «{}»": "«Untick «{0}»», a checkbox.", "Metti la spunta a quello che vuoi": "«Tick what you want».", "Togli la spunta a quello che non vuoi": "«Untick what you don't want».",
    "Riempi «{}»": "«Fill in «{0}»», a field of a form.", "Scegli «{}»": "«Choose «{0}»».", "Scegli in «{}»": "«Choose in «{0}»», a drop-down list.", "Apri «{}»": "«Open «{0}»», a menu.", "Scrivi qui: {}": "«Type here: {0}».",
    "Clicca il + per aggiungere": "«Click the + to add».", "Clicca la × per chiudere": "«Click the × to close».", "Clicca la freccia per tornare indietro": "«Click the arrow to go back».", "Clicca «{}» accanto al tuo": "«Click «{0}» next to yours» (your device, your card).",
    "Clicca quello del tuo telefono": "«Click the one for your phone» (App Store or Google Play).", "Fermati: potrebbe essere una truffa": "«Stop: it could be a scam».", "Non farlo: è un trucco per farti installare un virus": "«Don't do it: it's a trick to make you install a virus».",
    "Scegli come entrare": "«Choose how to sign in» (Google, Apple, email).", "Scegli chi ti ha dato lo SPID": "«Choose who gave you your SPID» (SPID is the Italian digital identity: keep the word).", "Scegli come dimostrare che sei tu": "«Choose how to prove it's you».",
    "Conferma dal tuo telefono": "«Confirm on your phone».", "Questa pagina adesso non funziona": "«This page isn't working right now».", "Il sito sta ancora lavorando": "«The site is still working on it».", "Non è cambiato niente. Riprova": "«Nothing changed. Try again».",
    "Non vedo ancora la risposta del sito": "«I can't see the site's answer yet».", "Rispondi tu nella finestrella che si è aperta": "«Answer in the small window that has opened».", "Il menu si è chiuso": "«The menu has closed».", "Sei in un'altra pagina, nessun problema": "«You're on another page, no problem».",
    "Sei finito in «{}», nessun problema": "«You ended up in «{0}», no problem».", "Qui non sei ancora entrato": "«You're not signed in here yet».", "Qui serve un account": "«You need an account here».", "Il sito non l'ha accettata. Riprova.": "«The site didn't accept it. Try again.» (a password or a code)",
    "Scegli tu che cosa fare con i cookie": "«Choose what to do about cookies».", "Il sito controlla che tu non sia un robot": "«The site is checking that you're not a robot».", "Il sito dice «{}»: premi «OK»": "«The site says «{0}»: press «OK»».", "Il sito ti chiede «{}»: rispondi tu": "«The site asks «{0}»: you answer».",
    "Riscrivi la password nuova": "«Type the new password again», the same one, to confirm it.", "Riscrivi la tua email": "«Type your email again», the same one, to confirm it.", "Scrivi qui da dove parti": "«Type here where you leave from», a journey.",
    "Scrivi qui l'email di chi riceve": "«Type the recipient's email here».", "Scegli il motivo che vuoi": "«Choose any reason» (why you are cancelling).", "Passa col mouse su «{}»": "«Move the mouse over «{0}»», without clicking.", "Clicca questa icona": "«Click this icon»."}.items()}
NOTE |= {f: _SOTTO_GUIDA + e for f, e in {
    "Dentro c'è «{}»": "««{0}» is inside»: this menu contains it.", "Porta a «{}»": "«Takes you to «{0}»».", "È qui": "«It's here».", "È più giù": "«It's further down» the page.", "È più su": "«It's further up» the page.", "È di lato": "«It's to the side».", "È già così": "«It's already like that».",
    "in «{}»": "Where the button is: «in «{0}»».", "vicino a «{}»": "Where the button is: «near «{0}»».", "vuol dire {}": "Explains a foreign word on the button: «it means {0}».", "Passo {}": "«Step {0}», a number.", "Quello che hai: SPID o carta d'identità": "«Whichever you have: SPID or identity card» (SPID is the Italian digital identity).",
    "Io non la vedo · {}": "Under a password field, Jack speaks: «I can't see it · {0}» (the password; {0} is the address of the site).", "Io non lo vedo · {}": "Under the field of a code or a card number, Jack speaks: «I can't see it · {0}» ({0} is the address of the site).",
    "Copre quello che ci serve": "«It covers what we need»: why this box has to be closed.", "Oppure premi «{}»": "«Or press «{0}»».", "Quando hai fatto, premi «{}»": "«When you're done, press «{0}»».", "Prima di premere ancora, guarda se è già fatto": "«Before pressing again, check whether it's already done».",
    "Quando premi, parte davvero": "«When you press, it is really sent».", "Questo non si annulla": "«This can't be undone».", "Controlla la cifra: se va bene, paghi tu": "«Check the amount: if it's right, you pay».", "Controlla bene: qui può partire un pagamento": "«Check carefully: a payment may start here».",
    "Premi solo se sei sicuro": "«Press only if you're sure».", "Leggi che cosa chiede, e premi solo se ti va bene": "«Read what it asks, and press only if you agree».", "Il sito aspetta il tuo sì, poi andiamo avanti": "«The site is waiting for your OK, then we go on».",
    "Manca questo": "«This one is missing»: a field still empty.", "Questo è da correggere": "«This one needs correcting»: a field with a mistake.", "Se ce l'hai entra, se no creane uno": "An account: «If you have one sign in, otherwise create one».", "Lo fai una volta sola": "«You only do it once».",
    "Con quello che usi già, o con la tua email": "«With the one you already use, or with your email» (Google, Apple…).", "Va bene quello che ti è più comodo": "«Whichever is easiest for you».", "È il nome dell'app con cui entri di solito": "«It's the name of the app you usually sign in with».",
    "Prima guarda se il giorno è giusto": "«First check that the day is right» (a trip).", "Poi premi Invio": "«Then press Enter».", "Se esce un elenco, scegli da lì": "«If a list appears, choose from it».", "Riprovo da solo.": "«Retrying by myself.»", "Poi andiamo avanti": "«Then we go on».",
    "Torniamo a quella di prima": "«Let's go back to the previous one» (page).", "Se non è qui torniamo indietro": "«If it isn't here, we go back».", "È quello per il tuo computer": "«It's the one for your computer» (Windows or Mac)."}.items()}
NOTE |= {"Manuale": "The name of a permission mode of Jack Code: «Manual», the opposite of «Auto» (Jack asks before every change). NOT a handbook or user guide.",
         "Pianificazione": "The name of a permission mode of Jack Code: «Planning» (Jack only prepares a plan). NOT a calendar or schedule."}
NOTE |= {f: _GUIDA + "Button on the label: " + e for f, e in {
    "Fallo tu": "a button: the user asks Jack to do this step in his place: «Do it for me».", "Riprendi la guida": "«Resume the guide».", "Mostrami dove cliccare": "the user asks Jack: «Show me where to click».", "Chiudi la guida": "«Close the guide».",
    "Portami lì": "the user asks Jack: «Take me there».", "Proviamo da «{}»": "the user suggests: «Let's try from «{0}»»."}.items()}
NOTE |= {f: _DETTO_GUIDA + e for f, e in {
    "Sono qui": "«I'm here» (he is still waiting).", "Ecco qui": "«Here it is».", "È tutto qui": "«That's all here».", "Va bene, passiamo a quello.": "«OK, let's move on to that.»", "Allora prima facciamo l'account.": "«Then let's create the account first.»", "Nessun problema: la recuperiamo.": "a forgotten password: «No problem: we'll recover it.»",
    "È {}: te l'ho rimesso davanti.": "where the button is, {0} is a place like «in alto a destra»: «It's {0}: I've put it in front of you again.»", "Te l'ho rimesso davanti: è quello col riquadro colorato.": "«I've put it in front of you again: it's the one with the coloured frame.»",
    "Da qui non lo so dire con sicurezza.": "«I can't say for sure from here.»", "Va bene. Quando vuoi riprendere, scrivimi «{}».": "«OK. When you want to resume, write «{0}» to me.»", "Fatto: sei dentro.": "«Done: you're signed in.»", "Fatto: sei uscito dal tuo account.": "«Done: you've signed out.»",
    "Sei già fuori: qui non c'è nessun account aperto.": "«You're already signed out: no account is open here.»", "Sei già dentro: l'accesso qui è fatto.": "«You're already signed in here.»", "I passi fatti fin qui:": "Heading of a list: «Steps done so far:»", "Per la prossima volta, i passi sono questi:": "Heading of a list: «For next time, these are the steps:»",
    "Guardo la pagina…": "what he is doing now: «Looking at the page…»", "Riguardo la pagina.": "what he does now: «I'm looking at the page again.» (never «about the page»)", "Qui è già come vuoi: non c'è niente da cambiare.": "«It's already the way you want here: nothing to change.»"}.items()}
_LO_FA_JACK = "Jack, the assistant, is using a website or the computer by himself while the user watches: a short line that says what he is doing right now, first person singular, Jack speaks: "
NOTE |= {f: _LO_FA_JACK + e for f, e in {
    "Clicco qui": "«Clicking here».", "Accendo «{}»": "«Turning on «{0}»», a switch.", "Spengo «{}»": "«Turning off «{0}»», a switch.", "Metto la spunta su «{}»": "«Ticking «{0}»», a checkbox.", "Tolgo la spunta da «{}»": "«Unticking «{0}»», a checkbox.",
    "Scelgo «{}»": "«Choosing «{0}»».", "Torno indietro": "«Going back» to the page before.", "Guardo anche «{}»": "«Also looking at «{0}»», another page of the same website.", "Apro i risultati": "«Opening the results» of a search.",
    "Riapro i risultati": "«Opening the results again».", "Riapro la pagina": "«Opening the page again».", "Lo scarico": "«Downloading it»: a file from a website.",
    "Cerco anche dove dormire": "«Looking for a place to stay too»: a hotel, after the train or the flight.", "Cerco anche il viaggio": "«Looking up the trip too»: trains or flights, after the hotel.", "Apro il sito": "«Opening the website».", "Cerco i voli": "«Looking for flights».", "Cerco la stessa cosa in un altro sito": "«Looking for the same thing on another website».",
    "Guardo anche i cinema qui intorno": "«Also checking the cinemas nearby».", "Leggo gli orari di oggi": "«Reading today's times» (when the films start).", "Apro il programma scaricato": "«Opening the program I downloaded».",
    "Leggo il sito dal tuo computer": "«Reading the website from your computer».", "Torno alla ricerca del sito": "«Going back to the website's search».", "Scelgo la riga giusta": "«Choosing the right row» of a table.", "Apro la scheda per cambiarla": "«Opening the record to change it».",
    "Salvo quello che ho cambiato": "«Saving what I changed».", "Chiudo le finestre": "«Closing the windows».", "Metto quello che ha chiesto l'utente": "«Entering what was asked».", "Guardo che cosa c'è aperto": "«Checking what is open».",
    "Completo il modulo con quello che ha detto l'utente": "«Filling in the rest of the form with what the user said».", "Metto il codice sconto del sito": "«Entering the website's discount code».", "Rileggo il modulo prima di mandarlo": "«Checking the form again before sending it».",
    "Rimetto la riga di cui parla l'utente": "«Selecting again the row the user is talking about».", "Scrivo i dati di ognuno": "«Entering each person's details»."}.items()}
NOTE |= {
    "Tocca a te · {}": "Label on a web page: Jack can't do this step (a password, a code, a payment), so the user has to: «Your turn · {0}». {0} is what to do, like «enter your password».",
    "Lo faccio io?": "Jack asks the user before doing it himself: «Shall I do it?»", "Lo faccio sullo schermo di {}.": "Jack speaks: «I'm doing it on the screen of {0}.» {0} is the name of a computer.",
    "Che cosa vuoi fare in questa pagina? Dimmelo con parole tue, e ci penso io.": "Jack asks the user: «What do you want to do on this page? Tell me in your own words, and I'll take care of it.»",
    "Che cosa vuoi fare su {}? Dimmelo con parole tue, e ci penso io.": "Jack asks the user, {0} is a website: «What do you want to do on {0}? Tell me in your own words, and I'll take care of it.»",
    "Su quale sito? Scrivimi il nome, e ci penso io.": "Jack asks the user: «On which website? Write me its name, and I'll take care of it.»",
    "Fatto: ho premuto «{}».": "Jack tells what he did: «Done: I pressed «{0}».»", "Fatto: ho scelto «{}».": "Jack tells what he did: «Done: I chose «{0}».»",
    "Fatto: il sito adesso è in {}.": "{0} is the name of a language: «Done: the website is now in {0}.»", "Qui è già come vuoi: il sito è in {}.": "{0} is the name of a language: «It's already the way you want: the website is in {0}.»"}
_DOVE_GUIDA = "The user asked where something is inside the Jack app: a coloured frame shows the button, with a small label beside it. "
NOTE |= {f: _DOVE_GUIDA + e for f, e in {
    "Si cambia da qui": "«You change it here».", "Si imposta da qui": "«You set it here».", "Aggiungi da qui": "«Add from here».", "Parla da qui": "«Speak from here».", "Parliamo da qui": "«Let's talk from here».", "Come al telefono.": "«Like on the phone.» A voice conversation.", "Scegli il tema": "The look of the app: light or dark.",
    "Scegli qui il tema": "The look of the app: light or dark.", "Scegli qui la grandezza": "The size of the text.", "Scegli qui quanto faccio da solo": "Jack speaks: «Choose here how much I do on my own».", "Quanto hai usato, e quando riparte.": "How much of the plan is used and when the limit resets.", "È il computer su cui lavoro adesso.": "Jack speaks: «It's the computer I'm working on now.»",
    "Ognuna si presenta da sola.": "The voices one can choose: «Each one introduces itself.»", "Da Manuale, che chiede quasi sempre, ad Auto.": "The permission modes, from «Manuale» (asks almost every time) to «Auto».", "Collegato il computer, accanto compare la cartella.": "«Once the computer is connected, the folder appears next to it.»",
    "Vuoi che ti faccia vedere dove?": "«Shall I show you where?»", "Vuoi vederlo nella pagina?": "«Would you like to see it on the page?»", "Prima, se vuoi una copia, scarica i tuoi dati da Privacy e sicurezza.": "«First, if you want a copy, download your data from Privacy and security.»"}.items()}
NOTE |= {f: _PANNELLO + e for f, e in {
    "Adesso è {}.": "{0} is the new place of a file: «Now it's {0}.»", "Prima era {}: per rimetterlo lì chiedilo a Jack.": "{0} is the old place of a file: «It used to be {0}: ask Jack to put it back there.»", "Intanto {} è cambiato: non l'ho toccato.": "{0} is a file: «Meanwhile {0} has changed: I haven't touched it.»",
    "Rimetti": "Button: put the file back as it was: «Restore».", "modifiche annullate": "Beside a file name: «changes undone».", "Aprila": "Button: open the window that was stopped: «Open it» (a web page window).", "Ho fermato una finestra che si apriva da sola.": "Jack speaks: «I blocked a window that was opening by itself.»",
    "Ha modifiche non salvate: se la chiudi adesso le perdi.": "A tab of the file editor: «It has unsaved changes: if you close it now you lose them.»", "Togliere {}? L'ha creato un comando in questa sessione.": "{0} is a file: «Delete {0}? A command created it in this session.»", "Ricollegato.": "The terminal: «Reconnected.»",
    "Riportare {} com'era prima che ci scrivesse Jack?": "{0} is a file: «Put {0} back as it was before Jack wrote to it?»", "Si sta fermando": "State of a program: «Stopping».", "Troppo grande: si può solo leggere": "A file: «Too large: read only».", "Troppo grande: così non si salva": "A file: «Too large: it can't be saved like this».",
    "Chiudere questa sessione?": "«Close this session?»", "{} era cambiato in due riquadri: ho tenuto le modifiche di quello rimasto aperto.": "{0} is a file edited in two panes side by side: «{0} had been changed in two panes: I kept the changes of the one still open.»"}.items()}
_TOCCA = "Jack, the assistant, is doing a job on a website for the user, and has stopped: the next thing on that page only the user can do. The page is open in another part of the window, and this is on a small card in the chat. "
NOTE |= {f: _TOCCA + e for f, e in {
    "Entra col tuo account": "Title, an instruction: «Sign in with your account».", "Conferma che non sei un robot": "Title, an instruction: «Confirm you're not a robot».", "Scrivi la password nella pagina": "Title, an instruction: «Type your password on the page» (not in the chat).",
    "Riscrivi la password nella pagina": "Title, the first try was wrong: «Type your password again on the page».", "Scrivi la tua email nella pagina": "Title: «Type your email on the page».", "Scrivi nella pagina il codice che ti è arrivato": "Title: «Type the code you received on the page» (by text message or email).",
    "Scegli che cosa fare con i cookie": "Title: «Choose what to do about cookies».", "Il pagamento lo fai tu": "Title: «You make the payment», not Jack.", "Scegli il file nella pagina": "Title: «Choose the file on the page».", "Continua tu nella pagina": "Title: «Continue on the page yourself».",
    "Ti ho segnato dove.": "Jack speaks: «I've marked where.» (a coloured frame on the page)", "La password scrivila nella pagina: io non la vedo.": "Jack speaks: «Type the password on the page: I can't see it.»", "È una cosa tua: io non la vedo.": "Jack speaks: «It's private: I can't see it.»",
    "In chat non scriverlo: è una cosa tua.": "The code: «Don't type it in the chat: it's private.»", "Va bene quello che usi di solito.": "An email address: «The one you usually use is fine.»", "Il sito ti manda come rientrare.": "The website will email the instructions: «The site sends you how to get back in.»",
    "Il sito dice che quella di prima non va bene.": "The password: «The site says the previous one isn't right.»", "Il sito vuole un file tuo.": "«The site wants a file of yours.»", "Il sito aspetta il tuo sì.": "«The site is waiting for your OK.»", "Il sito non va avanti finché non scegli tu.": "«The site won't go on until you choose.»",
    "Controlla la cifra nella pagina, e paga solo se ti va bene.": "«Check the amount on the page, and pay only if you agree.»", "È un controllo del sito, e lo può fare solo una persona.": "«It's a check by the site, and only a person can do it.»",
    "Il controllo c'è ancora: prova di nuovo nella pagina.": "The «not a robot» check: «The check is still there: try again on the page.»", "Quando hai fatto scrivimi «fatto», e vado avanti io.": "Jack speaks. «fatto» is the word the user will type: «When you're done, write «done» to me, and I'll go on.»",
    "Fatto, vado avanti": "Jack speaks, the user has finished: «Done, I'm going on».", "Non adesso": "Button: «Not now».", "Una pagina aspetta te: quando hai fatto, vado avanti io.": "Text of a phone notification: «A page is waiting for you: when you're done, I'll go on.»",
    "Su **{}** c'è un controllo «non sono un robot», e quello lo può fare solo una persona.": "{0} is a website.", "Per andare avanti su **{}** devi entrare col tuo account. La password scrivila nella pagina: io non la vedo.": "{0} is a website. Jack speaks.",
    "Su **{}** serve il codice che ti è arrivato. Scrivilo nella pagina, non in chat: è una cosa tua.": "{0} is a website. The code came by text message or email.", "**{}** non va avanti finché non scegli tu che cosa fare con i cookie.": "{0} is a website, the subject of the sentence.", "Su **{}** tocca a te: «{}».": "«On **{0}** it's your turn: «{1}».» {0} is a website, {1} what to do.",
    "Ti ho lasciato la pagina aperta nel Browser. Quando hai fatto scrivimi «fatto», e vado avanti io da lì.": "Jack speaks. «Browser» is the name of a section of the app. «fatto» is the word the user will type: «done».",
    "Si fa dal computer: la pagina te l'ho lasciata aperta lì. Quando hai fatto scrivimi «fatto», e vado avanti io.": "Jack speaks to a user who is on the phone: «It's done from the computer: I left the page open for you there. When you're done, write «done» to me, and I'll go on.»",
    "Va bene, la pagina resta aperta. Quando hai fatto scrivimi «fatto», e riparto da lì.": "Jack speaks: «OK, the page stays open. When you're done, write «done» to me, and I'll pick up from there.»",
    "Nella pagina, non in chat: è una cosa tua, e io non la devo vedere. Quando hai fatto scrivimi «fatto», e riparto da lì.": "The user typed a password in the chat. Jack answers: «On the page, not in the chat: it's private, and I shouldn't see it. When you're done, write «done» to me, and I'll pick up from there.»",
    "Quella scrivila nella pagina, non in chat: è una cosa tua. Qui non la tengo.": "The user typed a password in the chat. Jack answers: «Type that on the page, not in the chat: it's private. I'm not keeping it here.»"}.items()}
_CHIAVE = "The user is moving an access key (API key, a long secret code, never a metal key) from one website to another: 1 copy, 2 paste, 3 save. "
NOTE |= {f: _CHIAVE + _VOCE_GUIDA + e for f, e in {
    "Copia la chiave": "«Copy the key».", "Copia la chiave da {}": "{0} is a website: «Copy the key from {0}».", "Incolla la chiave su {}": "{0} is a website: «Paste the key into {0}».", "Salva su {}": "{0} is a website: «Save on {0}».", "Incolla qui": "«Paste here».",
    "Premi {}": "{0} is a shortcut like Ctrl + V: «Press {0}».", "Selezionala, poi premi {}": "The key is written on the page: «Select it, then press {0}», {0} is a shortcut like Ctrl + C.", "Copiata": "The key has just been copied: «Copied».", "È questa icona": "The copy button is only an icon: «It's this icon».",
    "Se ce n'è più d'una, scegli tu quale": "«If there's more than one, choose which».", "Di solito si chiama così": "Under the name suggested for the key's field: «It's usually called this».", "È solo un nome, per ritrovarla": "The name to give to the new key: «It's just a name, to find it again».",
    "Questa non sembra una chiave: copiala di nuovo nella scheda 1, e incollala qui": "«This doesn't look like a key: copy it again in tab 1, and paste it here». A tab of the browser."}.items()}
NOTE |= {f: _CHIAVE + _DETTO_GUIDA + e for f, e in {
    "Fatto: la chiave di {} adesso è su {}.": "{0} is the website the key comes from, {1} the one where it is now: «Done: the key from {0} is now on {1}.»", "Lì si chiama «{}»: è il nome che deve usare il tuo programma.": "«There it's called «{0}»: that's the name your program has to use.»",
    "Hai incollato la chiave di {} su {} e hai premuto «{}». Il sito non ha scritto niente: controlla che ci sia rimasta.": "«You pasted the key from {0} into {1} and pressed «{2}». The site didn't write anything: check that the key is still there.»",
    "La chiave di {} è incollata su {}. Se vedi un pulsante per salvare premilo, se no non resta.": "«The key from {0} is pasted into {1}. If you see a button to save, press it, otherwise it won't stay.»"}.items()}
NOTE |= {"Attività": _PANNELLO + "Short name of the section «Attività in background» (programs left running): «Tasks». Never a business, never the plural of a hobby.", "Tenue": "Name of a colour in the settings, beside Blue, Green, Pink: a very pale tint: «Soft». Not a feeling.",
         "passo fatto": "Read aloud by screen readers beside a step: «step done»."}
_LIMITI = "On the pricing page: how much of Jack a plan lets you use. «Limite» is a cap on usage that resets by itself, never a deadline. "
NOTE |= {f: _LIMITI + e for f, e in {
    "Limite a ore": "Row title of the comparison table: the usage cap that resets every few hours: «Hourly limit».",
    "Ogni {} ore": "Table cell under «Hourly limit»: it resets «Every {} hours».",
    "Ogni 4 ore": "Table cell under «Hourly limit»: it resets «Every 4 hours».",
    "Ogni 6 ore": "Table cell under «Hourly limit»: it resets «Every 6 hours».",
    "Il limite delle ore riparte ogni 4 ore, non ogni 6": "«The hourly limit resets every 4 hours instead of every 6» (better than the plan below).",
    "Nessun limite a ore: conta solo quello della settimana": "«No hourly limit: only the weekly one counts».",
    ", il doppio di Pro": "Follows «9.4 times the usage of Plus»: «, twice as much as Pro» (Pro is a plan).",
}.items()}


_APRE = "Plus is the name of a paid plan that cannot be bought yet: «apre» means it goes on sale («when Plus launches»). Informal, friendly. "
NOTE |= {f: _APRE + e for f, e in {
    "Avvisami quando apre Plus": "Button, short: «Notify me when Plus launches».",
    "Fatto: ti scriviamo quando apre Plus.": "«Done: we'll email you when Plus launches.»",
    "Ti scriviamo quando apre Plus.": "«We'll email you when Plus launches.»",
    "vogliono sapere quando apre Plus": "Under a number of people: «want to know when Plus launches».",
    "(nella prova, 50 al giorno)": "After «up to 1,800 messages a week»: «(50 a day during the trial)».",
    "Peso di ogni file, fino a": "Row title of the comparison table, the cells say «20 MB»: «File size, up to». «Peso» is the size in MB.",
    "Fa più lavori in sottofondo insieme (5 con Pro, 8 con Max) e la sua squadra ha più mani (10 con Pro, 20 con Max).": "The subject is Jack, the assistant (he): «He runs more background jobs at once…».",
}.items()}


def lettere_estranee(codice: str, testo: str, originale: str) -> str:
    """Le lettere di un alfabeto che non c'entra con quella lingua: il modello a volte scrive il marathi in greco o infila
    una parola russa in una frase araba (22/12/2026: quasi 2.000 frasi). Una traduzione cosi' si rifa'."""
    giuste = _LATINO | set(ALFABETI.get(codice, "").split())
    return "".join(sorted({c for c in testo if c.isalpha() and c not in originale
                           and unicodedata.name(c, "?").split()[0] not in giuste}))


# Cosa aggiungere al nome della lingua nelle istruzioni, quando il modello la scambia con un'altra.
CHIARIMENTI = {"ur": " (the language of Pakistan, never Persian)"}

# Lettere che in quella lingua non esistono: vengono dalla lingua sorella (22/12/2026: 51 frasi in urdu erano in persiano,
# una in russo era in ucraino, due in slovacco avevano una lettera ceca).
VIETATE = {"ur": "\u0647", "fa": "\u06c1\u06d2\u0679\u0688", "ru": "іїєґ", "uk": "ыэёъ", "bg": "ыэёіїєґ", "sk": "řěů", "cs": "ľĺŕ",
           "lt": "āēģķļņ", "lv": "ėęįųą"}


def parola_mista(codice: str, testo: str) -> str:
    """Una parola con due alfabeti dentro («δεltία», «чаtu»): lettere di casa attaccate a minuscole latine. In arabo e in
    ebraico una lettera sola davanti a un nome («وiPad») e' normale."""
    if codice not in ALFABETI or codice in ("ja", "zh", "ko", "th"):  # dove non si mettono spazi, i nomi si attaccano
        return ""
    prima = 2 if codice in ("ar", "he") else 1
    for m in re.finditer(r"([^\W\d_a-zA-Z][\u0300-\u036f\u0900-\u0dff]*){%d}[a-z]+" % prima, testo):
        if ord(m[0][0]) > 0x36F:
            return m[0]
    return ""


def segno_fuori_posto(testo: str) -> str:
    """Una parola che comincia con un segno vocalico, o che lo ha due volte di fila: nelle scritture indiane, in arabo e
    in thailandese non si puo' (22/12/2026: «Scrivici» in punjabi aveva perso la prima lettera)."""
    for parola in re.findall(r"[^\s«»()\"'“”‘’.,:;!?/›]+", testo):
        for prima, lettera in zip(" " + parola, parola):
            if unicodedata.category(lettera) in ("Mc", "Mn") and ord(lettera) < 0xFE00 and prima in (" ", lettera):
                return parola
    return ""


# Parole che dicono «questa e' una frase italiana» (non c'e' niente di loro in «Toque no microfone e fale», che resta cosi' ovunque).
_ITALIANO = re.compile(r"(?i)\b(?:il|lo|gli|di|del|della|dei|che|non|è|sono|puoi|tuo|tua|tuoi|questo|questa|quando|cosa|anche|più|qui|ogni|nel|nella"
                       r"|per|con|una|un|da|ti|al|alla|sul|sulla)\b")


def senza_alfabeto(codice: str, testo: str) -> bool:
    """In una lingua che non usa l'alfabeto latino, un testo senza nemmeno una delle sue lettere."""
    di_casa = set(ALFABETI.get(codice, "").split())
    return bool(di_casa) and not any(c.isalpha() and unicodedata.name(c, "?").split()[0] in di_casa for c in testo)


def rimasta_in_italiano(codice: str, testo: str, originale: str) -> bool:
    """Una frase che il modello ha ridato tale e quale invece di tradurla (22/12/2026: 321 in ebraico, 79 in russo), o ha
    scritto con le lettere latine (112 in punjabi). Dove l'alfabeto e' latino dev'essere uguale e lunga, perche' in
    spagnolo «Chat con Jack» si scrive davvero cosi'."""
    parole = len(re.findall(r"[a-zà-ÿ]{2,}", originale))
    if codice in ALFABETI:
        return senza_alfabeto(codice, testo) and parole >= 3 and bool(_ITALIANO.search(originale))
    return parole >= 5 and re.sub(r"\{\d*\}", "{}", testo) == re.sub(r"\{\d*\}", "{}", originale) \
        and bool(_ITALIANO.search(originale))


# «Euro» nelle varie lingue, quando il segno € non c'e'.
_EURO = re.compile(r"(?i)€|eur|evro|eiro|евр|євр|ευρ|يورو|یورو|אירו|欧元|ユーロ|유로|यूरो|युरो|ইউরো|યુરો|ਯੂਰੋ|யூரோ|యూరో|ಯುರೋ|ಯೂರೋ|യൂറോ|ยูโร")


# «Da 49 €» e' il prezzo piu' basso: senza il «da» sembra il prezzo di tutti (22/12/2026, era cosi' in piu' di venti lingue).
_PREZZO_MINIMO = re.compile(r"\b[Dd]a \d[\d.]* €(?= al mese|[,.])")
_DA = dict(v.split(":") for v in (
    "en:from|starting;es:desde|partir;fr:partir;de:ab;pt:partir;ro:de la;uk:від;ar:بدء|ابتداء;zh:起;ja:から;ko:부터|부턴;hi:से;bn:থেকে;"
    "ru:от;tr:başla;pl:od;nl:vanaf;sv:från;no:fra;da:fra;fi:alk;el:από;cs:od;sk:od;hu:-tól|-től;bg:от;hr:od;sr:od;sl:od;he:מ-;"
    "fa:از;ur:سے;id:mulai|dari;ms:bermula|dari;th:เริ่ม;vi:từ;fil:simula|mula;sw:kuanzia|kutoka;ta:முதல்;te:నుండి;mr:पासून;gu:થી;"
    "kn:ಿಂದ;ml:മുതൽ;pa:ਤੋਂ;ca:des de|partir;lt:nuo;lv:no;et:alates").split(";"))


# «Jack» scritto con le lettere di quella lingua. Il 22/12/2026 era cosi' in quasi 1.500 frasi, meta' delle volte in persiano,
# dove «جک» si legge «barzelletta»: il nome e' sempre lo stesso, dappertutto.
_JACK = {"fa": "جک", "ar": "جاك(?!ي)", "ur": "جیک", "he": "ג['׳’]י?י?ק", "hi": "जैक", "mr": "जॅ\u200d?क|जैक", "bn": "জ্যাক(?!েট)", "gu": "જેક|જૅક",
         "pa": "ਜੈਕ", "ta": "ஜாக்", "te": "జాక్", "kn": "ಜ್ಯಾಕ್|ಜಾಕ್", "ml": "ജാക്ക", "ko": "잭", "ja": "ジャック", "zh": "杰克", "th": "แจ็ค(?!เ)",
         "bg": "Джак", "ru": "Джек", "uk": "Джек", "el": "Τζακ", "sr": "Džek", "lv": "Džek"}


# Le parole che in quella lingua danno del Lei dove Jack da' del tu, o del tu dove da' del Lei. Il 22/12/2026 si mescolavano in
# quasi cinquemila frasi. Qui solo pronomi, che non si confondono con altro, e solo dove l'italiano parla a una persona sola.
_ALTRO_TONO = {c: re.compile(rf"(?i)(?<![\w\u0900-\u0dff\u200c])(?:{p})(?![\w\u0900-\u0dff\u200c])") for c, p in (v.split(":") for v in (
    r"ru:вы|вас|вам|вами|ваш\w*;uk:ви|вас|вам|вами|ваш\w*;bg:вие|вас|ваш\w*;fr:vous|votre|vos;es:usted|ustedes;ca:vostè|vostès;ro:dumneavoastră|dvs;"
    r"pl:państwo|państwa|panu;cs:vy|vás|vám|vámi|váš|vaš\w*;sk:vy|vás|vám|vami|váš|vaš\w*;hr:vi|vas|vam|vama|vaš\w*;sr:vi|vas|vam|vama|vaš\w*;"
    r"sl:vi|vas|vam|vami|vaš\w*;lt:jūs|jums|jūsų|jumis;lv:jūs|jums|jūsu;et:teie|teid|teil|teile|teilt;fi:teidän|teille|teitä|teillä;hu:önt|önnek|önnel;"
    "el:εσείς|εσάς|σας;tr:siz|sizi|size|sizin|sizinle;he:אתם|לכם|שלכם|אתכם;ar:أنتم|لكم|لديكم|يمكنكم;ms:kamu|awak;id:anda;fa:تو|خودت|برایت|بهت;"
    "ur:تم|تمہارا|تمہاری|تمہارے|تمہیں;hi:तुम|तुम्हारा|तुम्हारी|तुम्हारे|तुम्हें|तू;mr:तू|तुझा|तुझी|तुझे|तुला;gu:તું|તારું|તારી|તારા|તને;pa:ਤੂੰ|ਤੇਰਾ|ਤੇਰੀ|ਤੇਰੇ|ਤੈਨੂੰ;"
    "bn:তুমি|তোমার|তোমাকে;ta:நீ|உன்|உன்னை|உனக்கு;te:నువ్వు|నీ|నీకు|నిన్ను;kn:ನೀನು|ನಿನ್ನ|ನಿನಗೆ;ml:നീ|നിന്റെ|നിനക്ക്").split(";"))}
_ALTRO_TONO |= {"zh": re.compile("您"), "ja": re.compile("君|お前"), "de": re.compile(r"(?<=[a-zäöüß,] )(?:Sie|Ihnen|Ihr(?:e[nmrs]?)?)(?!\w)")}
_A_UNO = re.compile(r"(?i)(?<!\w)(?:tu|te|ti|tuo|tua|tuoi|tue|puoi|vuoi|hai|sei)(?!\w)")
_AD_ALTRI = re.compile(r"(?i)(?<!\w)(?:voi|vi|vostr[oaie]|siete|fate|le mando|\w{3,}(?:ate|ete|ite)|\w+(?:ammi|immi|ami|imi))(?!\w)")  # piu' persone, un cliente, o un comando a Jack
_TRA_VIRGOLETTE = re.compile("«[^«»]*»|“[^“”]*”|„[^„“”]*[“”]|\"[^\"]*\"|「[^」]*」")


def altro_tono(codice: str, testo: str, originale: str) -> str:
    """La parola che da' del Lei a chi in quella lingua si da' del tu (o il contrario): "" se il tono e' quello di TONO."""
    if codice not in _ALTRO_TONO or not _A_UNO.search(originale) or _AD_ALTRI.search(originale):
        return ""
    trovata = _ALTRO_TONO[codice].search(_TRA_VIRGOLETTE.sub("«»", testo))
    return trovata[0] if trovata else ""


# Un numero da 10 in su. Le ore no: «alle 20» in swahili e in thailandese si conta in un altro modo.
_NUMERO = re.compile(r"(?<![\w.,:/{])(?<![Aa]lle )(?<![Dd]alle )\d{2,4}(?![\w}]|[.,:/]\d)")


def numero_perso(testo: str, originale: str) -> str:
    """Un numero dell'originale che nella traduzione non c'e' piu', con qualunque cifra sia scritto (22/12/2026: in 17 lingue
    la prova del Team era diventata di 7 giorni invece di 14, e in lettone il 2026 era il 2022)."""
    cifre = "".join(str(unicodedata.decimal(x)) if x.isdecimal() else x for x in testo)
    for n in _NUMERO.findall(originale):
        if not re.search(r"(?<!\d)" + (n if len(n) < 4 else rf"{n[0]}[\s.,’']?{n[1:]}") + r"(?!\d)", cifre):
            return n
    return ""


def sbagliata(codice: str, testo: str, originale: str) -> str:
    """Perche' una traduzione non va bene ("" = va bene): rimasta in italiano o in inglese, lettere di un altro alfabeto o della lingua
    sorella, una parola a meta' tra due alfabeti o con un segno fuori posto, un prezzo in euro diventato un'altra moneta (22/12/2026: «da 49 €»
    era «fra 49 kr» in norvegese) o rimasto senza il suo «da», un numero cambiato, o il Lei dove Jack da' del tu."""
    if rimasta_in_italiano(codice, testo, originale):
        return "e' rimasta in italiano, o scritta con le lettere latine"
    if codice != "en" and testo not in (originale, _numera(originale)) and len(re.findall(r"[A-Za-z]{2,}", testo)) >= 4 and testo == _inglese().get(originale):
        return "e' rimasta in inglese"
    if strane := lettere_estranee(codice, testo, originale):
        return f"lettere di un altro alfabeto: {strane}"
    if altre := set(VIETATE.get(codice, "")) & (set(testo.lower()) - set(originale.lower())):
        return f"lettere di un'altra lingua: {''.join(sorted(altre))}"
    if mista := parola_mista(codice, testo):
        return f"una parola con due alfabeti: {mista}"
    if storta := segno_fuori_posto(testo):
        return f"un segno fuori posto: {storta}"
    if "€" in originale and not _EURO.search(testo):
        return "un prezzo in euro senza euro"
    if _PREZZO_MINIMO.search(originale) and codice in _DA and not re.search(rf"(?i)(?<![a-zà-ž])(?:{_DA[codice]})", testo):
        return "«da 49 €» e' diventato un prezzo fisso"
    if perso := numero_perso(testo, originale):
        return f"manca il numero {perso}"
    if "Jack" in originale and codice in _JACK and re.search(rf"(?<![\w\u0900-\u0dff])[ושמלבהכوبلف]?(?:{_JACK[codice]})", testo):
        return "il nome «Jack» scritto con altre lettere"
    if "Jack Team" in originale and "Jack Team" not in testo:
        return "«Jack Team» e' il nome del prodotto: non si traduce"
    if len(originale) >= 80 and len(testo) < .4 * len(originale) and codice not in ("zh", "ja", "ko"):
        return "tagliata a meta'"
    if altro := altro_tono(codice, testo, originale):
        return f"il tono e' un altro: «{altro}»"
    return ""


def _numera(s: str) -> str:
    n = iter(range(100))
    return re.sub(r"\{\}", lambda _: "{%d}" % next(n), s)


def _segnaposti(s: str) -> list[str]:
    return sorted(re.findall(r"\{\d+\}", s))


def _salva_il_salvabile(testo: str) -> dict[str, str]:
    """Le frasi intere di una risposta col JSON rotto (una virgoletta in piu' a meta'): prima si buttava tutto il blocco e,
    alla stessa domanda, tornava lo stesso errore (22/12/2026, telugu e marathi). Quella rotta si rifa' al giro dopo."""
    buone = {}
    for i, valore in re.findall(r'"(\d+)"\s*:\s*("(?:[^"\\\n]|\\.)*")\s*(?=[,}])', testo):
        try:
            buone[i] = json.loads(valore)
        except ValueError:
            pass
    return buone


_PROGRAMMARE = "About writing computer code (programming), never about secret codes or passwords. "
NOTE |= {
    "Scrive e corregge codice e programmi": _PROGRAMMARE + "One line in the list of what the plan includes; the subject is Jack: «Writes and fixes code and programs».",
    "Jack può scrivere codice?": _PROGRAMMARE + "Question in the help page: «Can Jack write code?»",
    "Sì, in chat e con ogni piano, anche Gratis: chiedigli il programma che ti serve, oppure incolla il tuo codice e digli cosa non va.":
        _PROGRAMMARE + "Answer to «Can Jack write code?»: ask him (Jack) for the program you need, or paste your code and tell him what's wrong. «piano» is a subscription plan.",
    "Jack che lavora sul tuo computer, nei tuoi file, anche quando gli scrivi dal telefono. È compreso dal piano Plus in su. Per avere codice, siti e programmi basta la chat, con ogni piano.":
        "Answer to «What is Jack Code?»: it is Jack working on your computer, in your files, even when you write to him from your phone. Included from the Plus plan up. To get code (programming), websites and programs the chat is enough, with any plan.",
    **{f: _PROGRAMMARE + "Words a user may type in the search box of the help page: «" + e + "»." for f, e in {
        "scrive codice": "writes code", "scrivere codice": "write code", "scrivere il codice": "write the code", "scrivermi un codice": "write me some code"}.items()},
}


_TEAM = "Jack Team is the paid plan for companies; Plus, Pro and Max are the plans for one person (never translate these names). «piano» is a subscription plan. "
NOTE |= {f: _TEAM + e for f, e in {
    "Consigli per la tua attività": "Title above a list of questions, for the owner of a small business: «Advice for your business» (a company, never an activity or a hobby).",
    "Come va l'attività e dove posso guadagnare di più?": "The owner asks Jack: «How is the business doing and where can I earn more?» (his company, never an activity).",
    "Cosa manca ai concorrenti della mia zona?": "The owner asks Jack: «What are the competitors in my area missing?»",
    "Vorrei comprare un furgone da 20.000 euro in 48 rate: me lo posso permettere?": "The owner asks Jack: «I'd like to buy a 20,000 euro van in 48 monthly instalments: can I afford it?»",
    "È arrivata una multa di 87 euro": "The owner tells Jack: «I got an 87 euro fine» (a traffic fine that arrived by post).",
    "I conti tornano": "Title over a company's bookkeeping page when no problem was found: «The accounts add up».",
    "Il bilancio {} non torna": "{0} is a year: «The {0} financial statement doesn't add up».",
    "Ricavi meno costi non fa l'utile scritto: ballano {}.": "{0} is an amount of money: «Revenue minus costs doesn't give the profit written down: it's off by {0}.»",
    ", {} c'erano già": "Continues «Added 12 rows»: «, {0} were already there».",
    "Per avere conti giusti": "Title over a list of things to fix in the company's accounts: «To get your accounts right».",
    "Movimenti senza entrata o uscita: {}": "«Movimenti» = money transactions. «Transactions not marked as income or expense: {0}». {0} is a number.",
    "Non entrano nei conti finché non lo scrivi.": "Those transactions are left out of the totals until the user fills in the missing detail: «They don't count in the totals until you fill it in.»",
    "Movimenti che sembrano doppi: {}": "Money transactions that look entered twice. {0} is a number.",
    "Se sono doppi, i conti sbagliano di {}.": "{0} is an amount of money: «If they are duplicates, the totals are off by {0}.»",
    "Può essere una virgola persa: controllali.": "A lost decimal comma (15.000 typed instead of 150,00): «It could be a missing decimal separator: check them.»",
    "Mesi senza niente: {}": "{0} is a list of months in which no transaction was recorded.",
    "Finché mancano le spese, quei mesi restano fuori dalla media.": "«Until the expenses are entered, those months are left out of the average.»",
    "Incassi che mancano nei Conti: {}": "{0} is an amount of money. «Money received that is missing from the accounts: {0}».",
    "Senza, sembra che resti più di quello che resta davvero.": "Without taxes among the expenses: «Without them, it looks like you're left with more than you really are.»",
    "Persone di cui manca il costo vero: {}": "Employees whose real total cost to the company is not known. {0} is a number.",
    "Lo stipendio non basta: chiedi al consulente del lavoro quanto costano in tutto.": "«The salary alone isn't enough: ask your payroll accountant what they cost in total.»",
    "Scrivi quanto costa ogni persona in «Costo delle persone».": "«Costo delle persone» is the name of a tab that stays in Italian in every language: keep those words exactly as they are, in quotation marks.",
    "Questi dati li vedono solo:": "Followed by the names of the people: «Only these people can see this data:».",
    "Le AI che li leggono non li conservano e non li usano per addestrarsi.": "A privacy promise, must stay exact: «The AIs that read it don't keep it and don't use it for training.»",
    "Da dove si comincia": "Title: «Where to start».",
    "Passa a Jack Team": "Button that confirms: «Switch to Jack Team».",
    "Jack per tutta la tua azienda": "Title: «Jack for your whole company».",
    "Jack legge i vostri numeri e vi consiglia: chi sollecitare, cosa scade, cosa conviene": "To a company: «Jack reads your numbers and advises you: who to chase for payment, what's coming due, what's the best move».",
    "Chat del Team con Jack, e Tavoli per decidere insieme": "«Tavoli» is a feature name, a round table where the colleagues' assistants discuss a decision: use the name already used in the app.",
    "Paghi un abbonamento solo, quello del Team: dentro ci sono anche le funzioni di Plus.": "«You pay for a single subscription, the Team one: it also includes the Plus features.»",
    "Hai le funzioni di Plus perché sei in un Team: non paghi niente.": "«You have the Plus features because you're in a Team: you pay nothing.»",
    "Hai già {}, e due abbonamenti insieme non si possono avere. Se paghi il Team, {} non si rinnova più: resta attivo fino al {}, poi finisce.":
        "Shown BEFORE paying, nothing has happened yet. {0} and {1} are the name of a plan (Plus), {2} is a date: «You already have {0}, and you can't have two subscriptions at once. If you pay for the Team, {1} won't renew any more: it stays active until {2}, then it ends.»",
    "Sei passato a Jack Team: {} non si rinnova più e resta attivo fino al {}.": "{0} is the name of a plan (Plus), {1} a date: «You've switched to Jack Team: {0} won't renew any more and stays active until {1}.»",
    "{} ti ha invitato nel Team «{}»: non paghi niente.": "{0} is a person, {1} the name of the Team: «{0} invited you to the Team «{1}»: you pay nothing.»"}.items()}


def _chiedi(lingua: str, pezzo: dict[str, str], note: dict[str, str], tono: str = "") -> dict[str, str]:
    istruzioni = ISTRUZIONI.format(lingua=lingua, tono=f": «{tono}», in every sentence, never the other form" if tono else "")
    if note:
        istruzioni += "\nWhat some of the texts mean, by id (never copy these notes into the translation):\n" + "\n".join(f"- {i}: {n}" for i, n in note.items())
    corpo = {
        "systemInstruction": {"parts": [{"text": istruzioni}]},
        "contents": [{"role": "user", "parts": [{"text": json.dumps(pezzo, ensure_ascii=False)}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
    }
    for tentativo in range(6):
        for modello in MODELLI:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{modello}:generateContent"
            try:
                r = httpx.post(url, json=corpo, headers={"x-goog-api-key": chiave()}, timeout=180)
            except httpx.HTTPError as e:
                print(f"   rete: {e}")
                continue
            if r.status_code == 200:
                try:
                    testo = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                    risposta = json.loads(testo)
                    if isinstance(risposta, dict):
                        return risposta
                    print(f"   risposta strana da {modello}: non e' un oggetto")
                    continue
                except (KeyError, IndexError, ValueError) as e:
                    if buone := _salva_il_salvabile(testo if isinstance(e, json.JSONDecodeError) else ""):
                        print(f"   {modello}: risposta rotta a meta', tengo {len(buone)} frasi su {len(pezzo)}")
                        return buone
                    print(f"   risposta strana da {modello}: {e}")
                    continue
            print(f"   {modello}: {r.status_code} {r.text[:120]}")
        time.sleep(20 * (tentativo + 1))
    raise SystemExit("Gemini non risponde: riprova piu' tardi (le traduzioni fatte finora sono salvate).")


def _nomi_sullo_schermo(frase: str, fatte: dict[str, str]) -> str:
    """Come si chiamano in quella lingua i pulsanti e i menu nominati nella frase: «Elimina», Impostazioni › Piano. Il
    22/12/2026 in quasi duemila spiegazioni il pulsante aveva un nome diverso da quello che si vede."""
    voce = r"[A-ZÀ-Ù][\wà-ù]+(?: e [a-zà-ù]+)?"
    nomi = re.findall(r"«([^«»]{2,60})»", frase) + re.findall(r"\*\*([^*{}]{2,60})\*\*", frase) + re.findall(rf"{voce}(?=»? ›)|(?<=› ){voce}", frase)
    detti = [f"«{n}» is «{fatte[n]}»" for n in dict.fromkeys(nomi) if fatte.get(n) and n != frase]
    return "Names already on screen, write them exactly like this: " + ", ".join(detti) + "." if detti else ""


def _note(frasi: dict[str, str], fatte: dict[str, str]) -> dict[str, str]:
    """Le note per le frasi di una richiesta ({id: frase}): cosa vuol dire (con dentro lo slogan come lo dice gia' quella
    lingua) e i nomi dei pulsanti che la frase cita."""
    di_scorta = {"Tu vivi.": "You live.", "Jack lavora.": "Jack works."}
    # Il piano gratuito ha un nome solo: il 22/12/2026 era «Gratis», «Free» o tradotto, a seconda della frase.
    piano = lambda f: f"The free plan «Gratis» is called «{fatte['Gratis']}»." if fatte.get("Gratis") and re.search(r"\bGratis\b", f) and f != "Gratis" else ""  # noqa: E731
    note = {i: " ".join(filter(None, (re.sub(r"<<(.+?)>>", lambda m: fatte.get(m[1]) or di_scorta.get(m[1], m[1]), NOTE.get(f, "")),
                                      _nomi_sullo_schermo(f, fatte), piano(f)))) for i, f in frasi.items()}
    return {i: n for i, n in note.items() if n}


def _leggi(codice: str) -> dict[str, str]:
    f = CARTELLA / f"{codice}.js"
    if not f.exists():
        return {}
    t = f.read_text(encoding="utf-8")
    return json.loads(t[t.index("{"): t.rindex("}") + 1])


@functools.lru_cache(maxsize=1)
def _inglese() -> dict[str, str]:
    """Le frasi in inglese, lette una volta sola: il traduttore a volte risponde in inglese per un'altra lingua (24/12/2026, ungherese)."""
    return _leggi("en")


def _scrivi(codice: str, voci: dict[str, str]) -> None:
    if codice == "fr":  # lo spazio prima di «? ! : ; »» in francese non va a capo: un punto di domanda da solo sotto la frase e' brutto
        voci = {k: re.sub(r"(?<=\S) (?=[?!:;»%](?:\W|$))|(?<=«) ", "\u00a0", v) for k, v in voci.items()}
    testo = json.dumps(dict(sorted(voci.items())), ensure_ascii=False, separators=(",", ":"))
    nuovo = CARTELLA / f"{codice}.js.nuovo"  # prima a parte: col PC senza memoria la scrittura si fermava a meta' e il file restava vuoto
    nuovo.write_text(f"window.JACK_LINGUA={testo};\n", encoding="utf-8")
    nuovo.replace(CARTELLA / f"{codice}.js")


def traduci(codice: str, frasi: list[str]) -> None:
    lingua = LINGUE[codice] + CHIARIMENTI.get(codice, "")
    fatte = {k: v.strip() for k, v in _leggi(codice).items() if k in frasi and not sbagliata(codice, v, k)}
    mancano = [f for f in frasi if f not in fatte]
    print(f"{codice} ({lingua}): {len(fatte)} gia' fatte, {len(mancano)} da tradurre")
    while mancano:
        pezzo, dim = {}, 0
        for i, f in enumerate(mancano):
            if dim and dim + len(f) > (BLOCCO_ALTRI if codice in ALFABETI else BLOCCO):
                break
            pezzo[str(i)] = _numera(f)
            dim += len(f)
        risposta = _chiedi(lingua, pezzo, _note({i: mancano[int(i)] for i in pezzo}, fatte), TONO.get(codice, ""))
        buone = 0
        for i, orig in pezzo.items():
            tr = risposta.get(i)
            if (isinstance(tr, str) and tr.strip() and _segnaposti(tr) == _segnaposti(orig)
                    and not sbagliata(codice, tr, orig)):
                fatte[mancano[int(i)]] = tr.strip()
                buone += 1
        # Quelle venute male (segnaposti persi) si riprovano al giro dopo; se falliscono di nuovo restano in italiano.
        rifare = [mancano[int(i)] for i in pezzo if mancano[int(i)] not in fatte]
        mancano = mancano[len(pezzo):] + (rifare if buone else [])
        if not buone:
            print("   nessuna traduzione valida in questo blocco: salto")
        _scrivi(codice, fatte)
        print(f"   +{buone} (mancano {len(mancano)})")
        time.sleep(4)  # piano gratuito: poche richieste al minuto


def aggiorna_versione() -> None:
    """La versione dei file delle lingue dentro lingua.js: cambia quando cambiano, cosi' il browser li riscarica."""
    h = hashlib.sha256()
    for f in sorted(CARTELLA.glob("*.js")):
        h.update(f.read_bytes())
    lingua_js = RADICE / "static" / "lingua.js"
    t = lingua_js.read_text(encoding="utf-8")
    t = re.sub(r'const VERSIONE_LINGUE = "[^"]*"', f'const VERSIONE_LINGUE = "{h.hexdigest()[:10]}"', t)
    lingua_js.write_text(t, encoding="utf-8", newline="")


if __name__ == "__main__":
    frasi = json.loads((CARTELLA / "_frasi.json").read_text(encoding="utf-8"))
    for codice in sys.argv[1:] or [c for c in LINGUE if c != "it"]:
        traduci(codice, frasi)
    aggiorna_versione()
