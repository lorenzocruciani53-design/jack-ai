"""Traduce static/lingue/_frasi.json (vedi scripts/estrai_frasi.py) in tutte le lingue di Jack, con Gemini Flash-Lite
gratuito (un modello che Jack non usa per rispondere: non consuma la quota degli utenti). Scrive
static/lingue/<codice>.js, che l'app carica al posto dell'italiano (vedi static/lingua.js).

Traduce solo le frasi che mancano: dopo aver cambiato testi nell'app basta rilanciare estrai_frasi.py e questo.
Gira una volta sola, non mentre l'app e' accesa: le traduzioni sono file fissi e non costano niente agli utenti.

Uso:  python scripts/traduci_lingue.py            (tutte le lingue)
      python scripts/traduci_lingue.py en fr      (solo alcune)
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sys
import time
import unicodedata

import httpx

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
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
- If a text is not Italian or is code, return it unchanged."""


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
NOTE = {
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
    # Le pagine «sei stato tu?» e le schede «Jack vuole…» (23/12/2026): da qui dipende chi entra e che cosa parte.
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
    "Da questo dispositivo è la prima volta: conferma che sei tu. Tocca il pulsante nell'email che ti ho mandato a {}, poi riprova.":
        _SEI_TU + "Jack is speaking. «This is the first time from this device: confirm that it's you. Tap the button in the email I sent to {0}, then try again.» {0} is an email address.",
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


# L'alfabeto di ogni lingua che non usa quello latino.
ALFABETI = {
    "uk": "CYRILLIC", "ru": "CYRILLIC", "bg": "CYRILLIC", "ar": "ARABIC", "fa": "ARABIC", "ur": "ARABIC", "he": "HEBREW",
    "el": "GREEK", "zh": "CJK", "ja": "HIRAGANA KATAKANA KATAKANA-HIRAGANA CJK", "ko": "HANGUL CJK", "hi": "DEVANAGARI",
    "mr": "DEVANAGARI", "bn": "BENGALI", "gu": "GUJARATI", "pa": "GURMUKHI", "ta": "TAMIL", "te": "TELUGU",
    "kn": "KANNADA", "ml": "MALAYALAM", "th": "THAI",
}
_LATINO = {"LATIN", "FEMININE", "MASCULINE", "MODIFIER", "SUPERSCRIPT", "FULLWIDTH", "HALFWIDTH", "IDEOGRAPHIC"}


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
    """Perche' una traduzione non va bene ("" = va bene): rimasta in italiano, lettere di un altro alfabeto o della lingua
    sorella, una parola a meta' tra due alfabeti o con un segno fuori posto, un prezzo in euro diventato un'altra moneta (22/12/2026: «da 49 €»
    era «fra 49 kr» in norvegese) o rimasto senza il suo «da», un numero cambiato, o il Lei dove Jack da' del tu."""
    if rimasta_in_italiano(codice, testo, originale):
        return "e' rimasta in italiano, o scritta con le lettere latine"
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
    nomi = re.findall(r"«([^«»]{2,60})»", frase) + re.findall(rf"{voce}(?=»? ›)|(?<=› ){voce}", frase)
    detti = [f"«{n}» is «{fatte[n]}»" for n in dict.fromkeys(nomi) if fatte.get(n) and n != frase]
    return "Names already on screen, write them exactly like this: " + ", ".join(detti) + "." if detti else ""


_CON = "Title of a card that asks permission. The name of an app comes right after it, in bold: «Jack wants to create a sheet with» + «Google Sheets»."


def _note(frasi: dict[str, str], fatte: dict[str, str]) -> dict[str, str]:
    """Le note per le frasi di una richiesta ({id: frase}): cosa vuol dire (con dentro lo slogan come lo dice gia' quella
    lingua) e i nomi dei pulsanti che la frase cita."""
    slogan = {"Tu vivi.": "You live.", "Jack lavora.": "Jack works."}
    # Il piano gratuito ha un nome solo: il 22/12/2026 era «Gratis», «Free» o tradotto, a seconda della frase.
    piano = lambda f: f"The free plan «Gratis» is called «{fatte['Gratis']}»." if fatte.get("Gratis") and re.search(r"\bGratis\b", f) and f != "Gratis" else ""  # noqa: E731
    note = {i: " ".join(filter(None, (re.sub(r"<<(.+?)>>", lambda m: fatte.get(m[1], slogan[m[1]]), NOTE.get(f, "") or (_CON if re.fullmatch("Jack vuole .+ con", f) else "")),
                                      _nomi_sullo_schermo(f, fatte), piano(f)))) for i, f in frasi.items()}
    return {i: n for i, n in note.items() if n}


def _leggi(codice: str) -> dict[str, str]:
    f = CARTELLA / f"{codice}.js"
    if not f.exists():
        return {}
    t = f.read_text(encoding="utf-8")
    return json.loads(t[t.index("{"): t.rindex("}") + 1])


def _scrivi(codice: str, voci: dict[str, str]) -> None:
    testo = json.dumps(dict(sorted(voci.items())), ensure_ascii=False, separators=(",", ":"))
    (CARTELLA / f"{codice}.js").write_text(f"window.JACK_LINGUA={testo};\n", encoding="utf-8")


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
