"""Dove sta una cosa DENTRO Jack: «dove cambio la voce?», «come apro il terminale?» (27/12/2026).

Il riquadro con la freccia compare sui pulsanti dell'app, uno alla volta, con lo stesso disegno che Jack usa nei siti (pc_guida.py). Qui ci sono i posti: come li chiama
chi li cerca, che cosa gli si risponde, e i passi. Li fa vedere la pagina (static/guida.js), che salta quelli gia' fatti: la strada parte sempre da dove si e'. Niente AI,
niente attese; dove i pulsanti non si vedono (una chiamata, un'app vecchia) resta la risposta a parole.

Un posto nuovo si aggiunge a POSTI; tests/test_guida_pulsanti.py li percorre tutti nella pagina vera, e cade se un pulsante ha cambiato nome.
"""
from __future__ import annotations

import functools
import json
import re
import zlib
from dataclasses import dataclass

from . import guida, lingue, parla_di_jack, pc_guida, pc_pagina, preferenze
from . import guida_strade as strade
from .guida_strade import piano

SEGNO = "/static/guida-segno.js"


@dataclass(frozen=True, slots=True)
class Passo:
    dove: str           # quali pulsanti (un selettore): vale il primo che si vede
    testo: str = ""     # vuoto: «Clicca «Impostazioni»», col nome che si legge sul pulsante
    perche: str = ""
    porta: bool = True  # «Portami lì» puo' farlo al posto suo. No dove il clic ha una conseguenza (Elimina, Esci), o dove si e' arrivati


@dataclass(frozen=True, slots=True)
class Posto:
    nome: str
    chiede: str                   # come lo chiama chi lo cerca (minuscolo, senza accenti)
    dice: str                     # la strada a parole: e' la risposta
    passi: tuple[Passo, ...]
    certo: str = ""               # "sempre": ce l'ha solo Jack. Se la frase non dice altro: "qui" in Jack Code, "solo" nelle chat (e se non si stava parlando d'altro). "": deve nominarlo
    dove: str = ""                # "code": solo in Jack Code, al computer; "chat": solo fuori
    nel_browser: bool = False     # nell'app quel pulsante non c'e': resta la risposta a parole


MENU = Passo("#btn-menu")
ACCOUNT = Passo("#btn-utente", perche="Qui ci sono il tuo account e le impostazioni.")
PANNELLO = Passo("#btn-pannello-pc", perche="Apre il pannello con Browser, File e Terminale.")
AZIONI = Passo("#titolo-chat, .voce-conversazione.attiva .btn-altro", perche="Qui ci sono le azioni di questa chat.")   # col menu aperto, al computer, il nome in alto non c'e'


def _voce(*nomi: str) -> str:
    return ", ".join(f'#menu-contestuale [data-voce="{n}"]' for n in nomi)


def _imp(sezione: str, *fine: Passo) -> tuple[Passo, ...]:
    return (MENU, ACCOUNT, Passo(_voce("Impostazioni")), Passo(f'#imp-nav [data-sezione="{sezione}"]'), *fine)


def _in(dove: str, testo: str = "Si cambia da qui", perche: str = "") -> Passo:
    return Passo(f"#imp-contenuto {dove}", testo, perche, porta=False)


def _riga(nome: str, testo: str = "Si cambia da qui", perche: str = "") -> Passo:
    return _in(f'[data-riga="{nome}"]', testo, perche)


def _gruppo(nome: str, testo: str = "Si cambia da qui") -> Passo:
    return _in(f'[data-gruppo="{nome}"]', testo)


def _vista(nome: str, quale: str) -> tuple[Passo, ...]:
    return (PANNELLO, Passo(f'#pannello-pc:not([hidden]) button[data-vista="{quale}"], {_voce(nome)}'))


def _azione(*nomi: str, perche: str = "") -> tuple[Passo, ...]:
    return (AZIONI, Passo(_voce(*nomi), perche=perche, porta=False))


_SUE = "Nelle azioni di questa chat (dal suo nome in alto, o dai tre puntini nel menu): "
_CAMBIA = r"(?:cambi|modific|mett|impost|scegl|scelg|regol|pass|chang|set|switch)\w*"
_QUESTA = r"(?:quest[ao] (?:chat|conversazion\w+|session\w+|discussion\w+)|this chat)\b"           # «una chat» puo' essere di WhatsApp
_CHAT = r"(?:quest[ao] |una |un'|la |le |mia |mie |delle |tutte |di una |di questa )*(?:chat|conversazion\w+|session\w+)\b"

POSTI: tuple[Posto, ...] = (
    # ---- il pannello di Jack Code
    Posto("terminale", r"\b(?:terminale|terminal|riga di comando|prompt dei comandi)\b", "Il **Terminale** è nel pannello: il pulsante in alto a destra, poi «Terminale».", _vista("Terminale", "terminale"), "qui", "code"),
    Posto("browser", r"\bbrowser\b", "Il **Browser** è nel pannello: il pulsante in alto a destra, poi «Browser». Lì navighi tu, o lo faccio io mentre guardi.", _vista("Browser", "anteprima"), "qui", "code"),
    Posto("modifiche", r"\bmodifiche(?: (?:ai|dei|al) file)?\b|\bthe changes\b", "Le **Modifiche** sono nel pannello: il pulsante in alto a destra, poi «Modifiche». Vedi riga per riga che cosa è cambiato, e puoi annullare.",
          _vista("Modifiche", "modifiche"), "qui", "code"),
    Posto("attivita", r"\battivita (?:in (?:background|sottofondo)|accese|aperte)\b|\bprogrammi (?:(?:rimasti )?accesi|aperti|in (?:background|sottofondo))(?: in (?:background|sottofondo))?\b|\bbackground (?:activit|task)\w*",
          "I programmi rimasti accesi sono nel pannello: il pulsante in alto a destra, poi **Attività in background**.", _vista("Attività in background", "attivita"), "qui", "code"),
    Posto("file", r"\b(?:sezione (?:dei )?file|(?:i|gli) (?:miei |nostri )?file(?: (?:della|di questa|nella) (?:sessione|cartella))?|elenco dei file|editor|my files|the files)$",
          "I **File** sono nel pannello: il pulsante in alto a destra, poi «File». Li apri, li cambi e li avvii da lì.", _vista("File", "codice"), "qui", "code"),
    Posto("pannello", r"\bpannello(?: laterale| di jack code| degli strumenti| a destra)?$|\bbarra (?:laterale )?degli strumenti\b|\bside panel\b",
          "Il pannello si apre dal pulsante in alto a destra: Browser, Modifiche, File, Terminale e Attività.", (PANNELLO,), "qui", "code"),
    Posto("permessi", r"\b(?:permess[oi]|autorizzazion[ei]|permissions?)\b|\bmodalita (?:auto|manuale|piano|pianificazione)\b|\b(?:chied\w+|fai|fa|fare|far) (?:tutto |sempre |ogni volta )*(?:il permesso|conferma|da solo)\b",
          "Si sceglie dal pulsante dentro la casella, accanto al «+»: da **Manuale**, che chiede quasi sempre, ad **Auto**, che fa da solo le cose sicure.",
          (Passo(".code-modo", "Scegli qui quanto faccio da solo", "Da Manuale, che chiede quasi sempre, ad Auto.", porta=False),), "qui", "code"),
    Posto("cartella", rf"\b{_CAMBIA} (?:la |una |di |un'altra )?cartella\b|\blavor\w+ (?:in|su|dentro) (?:una|la) (?:mia |altra )?cartella\b|\b(?:choose|change|pick) (?:a |the )?folder\b",
          "La cartella si sceglie prima del primo messaggio: **Nuova sessione**, poi il pulsante con la cartella sotto la casella. Se non la scegli, i file li tengo in uno spazio mio.",
          (MENU, Passo("#btn-nuova-chat"), Passo("#code-luogo .code-chip:nth-of-type(2)", "Scegli qui la cartella", "Se non la scegli, i file li tengo in uno spazio mio.", porta=False)), "qui", "code"),
    Posto("computer", r"\b(?:coll\w+|scoll\w+|aggiung\w+|togl\w+|gest\w+|cambi\w+|vedo|trovo|sono) (?:un |il |questo |un altro |i |gli )?(?:altro |altri |miei |tuoi )?(?:pc|computer)\b|\bmy (?:pcs|computers)\b",
          "I computer collegati sono in **I tuoi PC**: da lì ne aggiungi uno o lo scolleghi.",
          (Passo(".code-pill:not([hidden]), #code-luogo .code-chip:first-of-type", perche="È il computer su cui lavoro adesso."),
           Passo(_voce("I tuoi PC", "Collega o gestisci i PC", "Questo PC e il telefono", "Collega questo PC", "Collega questo Mac", "Collega un computer"))), "qui", "code"),

    # ---- le chat
    Posto("chat temporanea", r"\b(?:chat|conversazion\w+|modalita) (?:temporane\w+|(?:in )?incognito|che (?:poi )?(?:si cancell\w+|sparisc\w+|non (?:si salv\w+|rest\w+)))(?: da sol\w)?|\btemporary chat\b",
          "In una chat nuova, dal pulsante in alto. Resta solo su questo dispositivo, e decidi tu quando si cancella.",
          (MENU, Passo("#btn-nuova-chat"), Passo("#btn-temporanea, #btn-temporanea-menu", "Apri da qui una chat temporanea", "Resta solo su questo dispositivo.", porta=False)), "sempre", "chat"),
    Posto("nuova chat", r"\b(?:nuova (?:chat|conversazione|sessione)|(?:chat|conversazione|sessione) nuova|new (?:chat|session))\b", "È in alto nel menu a sinistra.",
          (MENU, Passo("#btn-nuova-chat, #btn-nuova-chat-header", porta=False)), "solo"),
    Posto("chat archiviate", r"\b(?:chat|conversazion\w+|session\w+) (?:\w+ )?archiviat\w+|\barchivio (?:delle )?chat\b|\barchived chats?\b", "Sono in **Impostazioni › Chat**: da lì le riprendi o le elimini.",
          _imp("chat", _gruppo("Chat archiviate", "Sono qui"))),
    Posto("link condivisi", r"\blink (?:condivis\w+|pubblic\w+)|\bshared links?\b", "I link che hai dato in giro sono in **Impostazioni › Chat**, se ne hai: li spegni uno alla volta o tutti insieme.", _imp("chat", _gruppo("Link condivisi", "Sono qui"))),
    Posto("elimina tutte le chat", r"\b(?:elimin|cancell|svuot|delet)\w* (?:tutte (?:le )?|all (?:my )?|la cronologia (?:delle )?)(?:mie )?(?:chats?|conversazion\w+)?\b",
          "In **Impostazioni › Privacy e sicurezza**, in fondo: «Cancella tutte le chat». I progetti restano, ma non si può annullare.", _imp("privacy", _riga("Cancella tutte le chat", "È qui", "Non si può annullare."))),
    Posto("cerca chat", r"\b(?:cerc\w+|trov\w+|ved\w+|rived\w+|ritrov\w+|search|find) (?:una parola |qualcosa )?(?:tra |fra |nelle |dentro )?(?:una |le |la |my )?(?:mie |vecchi[ae] |altre |old )*(?:chats?|conversazion[ei]|session[ei])\b(?: (?:vecchie|passate|di prima|precedenti))?",
          "Con **Cerca**, nel menu a sinistra: trova anche le parole scritte dentro le chat.", (MENU, Passo("#btn-cerca")), "solo"),
    Posto("archivia chat", rf"\b(?:archivi\w+|archive) (?:{_QUESTA}|{_CHAT})", _SUE + "**Archivia**. La ritrovi in Impostazioni › Chat.", _azione("Archivia")),
    Posto("rinomina chat", rf"\b(?:(?:rinomin\w+|rename) |(?:cambi\w+|modific\w+|dar\w*|mett\w*) (?:il |un )?(?:nome|titolo) (?:a |al|di |del)?\w{{0,3}} ?){_CHAT}",
          _SUE + "**Rinomina**. Oppure scrivimi «rinomina questa chat» e il nome che vuoi.", _azione("Rinomina")),
    Posto("elimina chat", rf"\b(?:elimin|cancell|delet)\w* (?:{_QUESTA}|{_CHAT})", _SUE + "**Elimina**. Non si può annullare.", _azione("Elimina", perche="Non si può annullare.")),
    Posto("condividi chat", rf"\b(?:condivid|share|mand)\w* {_CHAT}", _SUE + "**Condividi**. Fa un link che si apre senza account; lo spegni quando vuoi.",
          _azione("Condividi (link pubblico)", perche="Chi ha il link la legge, senza account. Lo spegni quando vuoi.")),
    Posto("scarica chat", rf"\b(?:scaric|esport|salv|download|export)\w* {_CHAT}", _SUE + "**Scarica la chat**.", _azione("Scarica la chat")),
    Posto("fissa chat", rf"\b(?:fiss|pin)\w* {_CHAT}", _SUE + "**Fissa in alto**.", _azione("Fissa in alto", "Rimuovi dai fissati")),
    Posto("blocca chat", rf"\b(?:blocc|protegg|nascond)\w* {_CHAT}|\bpin (?:a|su|per) (?:una|la|questa) chat\b", _SUE + "**Blocca con PIN**. Il PIN si crea la prima volta.",
          _azione("Blocca con PIN", "Rimuovi il blocco PIN"), "", "chat"),
    Posto("progetti", r"\b(?:i miei progetti|(?:la )?sezione (?:dei )?progetti|i progetti|(?:cre\w+|nuovo|apr\w+) (?:un )?(?:nuovo )?progetto|(?:my |the )projects?)$",
          "I **Progetti** sono nel menu a sinistra: chat, file e scadenze della stessa cosa stanno insieme.", (MENU, Passo("#btn-progetti")), "", "chat"),

    # ---- la casella
    Posto("dettare", r"\b(?:dettar\w*|dett[oai]|dettatura|scriv\w+ (?:a voce|parlando|con la voce)|parl\w+ invece di scrivere|dictat\w+)\b|\bmicrofono\b", "Col microfono nella casella: parli, e quello che dici diventa testo.",
          (Passo("#btn-mic", "Parla da qui", "Quello che dici diventa testo.", porta=False),)),
    Posto("a voce", r"\b(?:parl\w+ (?:a voce|con te|con jack|a jack)(?: a voce)?|conversazione (?:a voce|vocale)|modalita voc\w+|voice mode|talk to (?:you|jack))\b", "Dal pulsante della voce, nella casella: parliamo come al telefono.",
          (Passo("#btn-voce", "Parliamo da qui", "Come al telefono.", porta=False),), "solo"),
    Posto("allegati", r"\b(?:alleg\w+|caric\w+|aggiung\w+|mand\w+|invi\w+|attach|upload|send) (?:un |una |un'|dei |delle |a |some )(?:file|foto\w*|documento|documenti|pdf|immagin\w+|video|allegato|photo|picture)s?\b",
          "Dal **+** nella casella: file, foto, video e audio. Puoi anche trascinarli qui o incollarli.", (Passo("#btn-allega", "Aggiungi da qui", "File, foto, video e audio.", porta=False),), "solo"),
    Posto("uso", r"\b(?:quanto (?:ho (?:usato|consumato)|mi (?:rest|riman)\w+)|(?:il )?mio (?:uso|utilizzo|consumo)|quanti messaggi (?:mi|ho)\b|(?:il |i )?limit[ei]|my usage)\b", "Accanto al tuo nome, in basso a sinistra: vedi quanto hai usato e quando riparte.",
          (MENU, Passo("#btn-uso", "Guarda qui", "Quanto hai usato, e quando riparte."))),

    # ---- account
    Posto("scarica l'app", r"\b(?:scaric\w+|install\w+|download) (?:l'?app|jack|il programma|la app|the app)(?=$| (?:su|sul|di|nel|in|come|per)\b)", "Dal tuo nome, in basso a sinistra: **Scarica l'app**. Se sei già nell'app quella voce non c'è: per un altro dispositivo apri Jack nel suo browser, e la trovi lì.",
          (MENU, ACCOUNT, Passo(_voce("Scarica l'app"))), nel_browser=True),
    Posto("uscire", r"\b(?:uscire|esco|si esce|disconnett\w+|log ?out|sign ?out)\b", "Dal tuo nome, in basso a sinistra: **Esci**.", (MENU, ACCOUNT, Passo(_voce("Esci"), porta=False))),
    Posto("jack code", r"\bjack code\b|\bcode$", "In alto nel menu: **Code**, accanto a «Chat». È compreso dal piano Plus in su.", (MENU, Passo('#cambia-app:not([hidden]) a[href="/code"]:not([hidden]), #btn-jack-code:not([hidden])', porta=False)), "sempre", "chat"),

    # ---- le impostazioni
    Posto("verifica in due passaggi", r"\b(?:due|2) (?:passaggi|fattori)\b|\b2fa\b|\bdoppia (?:verifica|autenticazione)\b|\btwo.?(?:step|factor)\b", "In **Impostazioni › Privacy e sicurezza**: «Verifica in due passaggi».",
          _imp("privacy", _riga("Verifica in due passaggi", "Si attiva da qui"))),
    Posto("pin", r"\bpin\b", "In **Impostazioni › Privacy e sicurezza**: «PIN per chat e progetti».", _imp("privacy", _riga("PIN per chat e progetti", "Si imposta da qui"))),
    Posto("dispositivi", r"\b(?:dispositiv\w+|chi (?:e' |e )?(?:entrato|collegato)|dove sono collegat\w+|devices)\b", "In **Impostazioni › Privacy e sicurezza**: «Dove sei collegato». Da lì scolleghi quelli che non riconosci.",
          _imp("privacy", _gruppo("Dove sei collegato", "Sono qui"))),
    Posto("scarica i dati", r"\b(?:scaric|esport|download|export)\w* (?:tutti )?(?:i miei |i |my )?(?:dati|data)\b|\bcopia dei (?:miei )?dati\b", "In **Impostazioni › Privacy e sicurezza**: «Scarica i miei dati».", _imp("privacy", _riga("Scarica i miei dati", "È qui"))),
    Posto("elimina account", r"\b(?:elimin|cancell|chiud|delet)\w*.{0,18}\b(?:account|profilo|iscrizione)\b", "In **Impostazioni › Account**, in fondo: «Elimina l'account». Spariscono per sempre chat, memoria e impostazioni: se vuoi una copia, prima scarica i tuoi dati da Privacy e sicurezza.",
          _imp("account", _riga("Elimina l'account", "È qui", "Prima, se vuoi una copia, scarica i tuoi dati da Privacy e sicurezza."))),
    Posto("foto del profilo", r"\b(?:foto|immagine)\b.{0,16}\b(?:profilo|mia)\b|\bmia foto\b|\bavatar\b|\bprofile (?:picture|photo)\b", "In **Impostazioni › Account**, in cima: tocca la foto.", _imp("account", _in(".imp-avatar", "Scegli qui la foto"))),
    Posto("password", r"\bpassword\b", "In **Impostazioni › Account**: «Password». Se quella di adesso non la ricordi, si rifà dalla pagina per entrare.", _imp("account", _riga("Password"))),
    Posto("email", rf"\b{_CAMBIA}.{{0,14}}\be-?mail\b", "In **Impostazioni › Account**: accanto alla tua email c'è «Cambia».", _imp("account", _gruppo("Accesso"))),
    Posto("come mi chiami", r"\b(?:come mi chiam\w+|il mio nome|mio nome|my name)\b", "In **Impostazioni › Account**: «Come ti chiama Jack».", _imp("account", _gruppo("Nome"))),
    Posto("tema", r"\btema\b|\b(?:modalita|sfondo|versione) (?:scur\w|chiar\w|notte|nero|bianco)\b|\bdark ?mode\b|\btheme\b", "In **Impostazioni › Aspetto**: chiaro, scuro o automatico.", _imp("aspetto", _gruppo("Tema", "Scegli qui il tema"))),
    Posto("dimensione del testo", r"\b(?:dimensione|grandezza|carattere|caratteri|scritte|font)\b.{0,24}\b(?:testo|grand\w|piccol\w|caratter\w+|scritte|chat|jack)\b|\b(?:ingrand|rimpicciol)\w+ (?:il testo|le scritte|i caratteri)\b|\b(?:text|font) size\b|\b(?:testo|scritte|caratteri) piu (?:grand|piccol)\w\b",
          "In **Impostazioni › Aspetto**: «Dimensione del testo».", _imp("aspetto", _gruppo("Dimensione del testo", "Scegli qui la grandezza"))),
    Posto("colore", r"\bcolor\w+\b|\bcolou?rs?\b", "In **Impostazioni › Aspetto**: il colore dell'app e quello dei tuoi messaggi.", _imp("aspetto", _gruppo("Colori", "Scegli qui i colori"))),
    Posto("lingua", r"\b(?:lingua|language|idioma)\b", "In **Impostazioni › Personalizzazione**: la lingua dell'app e quella delle risposte si scelgono una per una.", _imp("personalizza", _riga("Lingua dell'app", "Scegli qui la lingua"))),
    Posto("risposte", r"\b(?:risposte|risposta|rispond\w+|risponda) (?:piu )?(?:brev\w|cort\w|lung\w+|dettagliat\w|formal\w)|\blunghezza delle risposte\b|\btono (?:delle risposte|di jack)\b|\bistruzioni (?:per|a) (?:jack|te)\b|\bcustom instructions\b",
          "In **Impostazioni › Personalizzazione**: lunghezza, tono e le tue istruzioni.", _imp("personalizza", _gruppo("Risposte"))),
    Posto("ehi jack", r"\behi jack\b|\bparola di attivazione\b", "In **Impostazioni › Voce**: «Ehi Jack». Vale sul computer.", _imp("voce", _riga("«Ehi Jack»", "Si accende da qui")), "sempre"),
    Posto("voce", rf"\b{_CAMBIA} (?:la |di |una |le )?(?:tua |mia |sua |altra )?voc[ei]\b|\b(?:tua|la) voce$|\bvoce di jack\b|\bchange (?:the |your )?voice\b", "In **Impostazioni › Voce**: tocca quella di adesso e ne scegli un'altra. Ognuna si presenta da sola.",
          _imp("voce", _in(".imp-voce-attuale", "Scegli qui la voce", "Ognuna si presenta da sola.")), "solo"),
    Posto("memoria", r"\b(?:memoria|ricord[ia]|(?:cosa|quello che|che cosa) (?:sai|ricordi|ti ricordi)|memory)\b", "In **Impostazioni › Memoria**: vedi che cosa ricordo di te, lo correggi, lo cancelli o spegni tutto.", _imp("memoria", _gruppo("Cosa ricorda di te", "È tutto qui"))),
    Posto("connettori", r"\bconnettor\w+\b|\b(?:colleg\w+|scolleg\w+|connect) (?:il |la |lo |i |le |il mio |la mia |my )?(?:gmail|google (?:drive|calendar|calendario)|drive|calendario|calendar|notion|dropbox|trello|spotify|app|altre app|le app|le mie app)\b|\bconnectors?\b",
          "In **Impostazioni › Connettori**: scegli l'app, e la collego dopo il tuo sì.", _imp("connettori"), "solo"),
    Posto("notifiche", r"\b(?:notific\w+|notifications?|avvisi)\b", "In **Impostazioni › Notifiche**: scegli tu quali.", _imp("notifiche")),
    Posto("disdici", r"\bdisd\w+|\b(?:annull|cancell|interromp|togl|cancel)\w*.{0,14}\b(?:abbonamento|piano|rinnovo|subscription|plan)\b", "In **Impostazioni › Piano**, accanto al tuo abbonamento: «Disdici». Il piano resta fino alla fine del periodo già pagato.", _imp("abbonamento", _in(".piani-testa-azioni button:nth-child(2)", ""))),
    Posto("fatture", r"\b(?:fattur[ae]|ricevut[ae]|carta|metodo di pagamento|invoices?|billing)\b", "In **Impostazioni › Piano**, accanto al tuo abbonamento: «Carta e fatture».", _imp("abbonamento", _in(".piani-testa-azioni button:first-child", ""))),
    Posto("credito", r"\b(?:credito|crediti|ricaric\w+|saldo)\b", "In **Impostazioni › Credito**: vedi quanto hai, quanto costa ogni lavoro e dove l'hai speso.", _imp("credito")),
    Posto("piano", r"\b(?:abbon\w+|pian[oi]|plus|pro|max|upgrade|subscription)\b", "In **Impostazioni › Piano**: li confronti e ti abboni da lì.", _imp("abbonamento")),
    Posto("assistenza", r"\b(?:assistenza|segnal\w+ (?:un |il |un')?(?:problema|errore|bug|idea)|contatt\w+|scriv\w+ a chi|parl\w+ con (?:una persona|qualcuno|un operatore)|support)\b", "In **Impostazioni › Assistenza**: chiedi lì, o scrivi a chi fa Jack.", _imp("assistenza")),
    Posto("novita", r"\b(?:ultime )?novita\b|\bcose nuove\b|\bwhat's new\b", "In **Impostazioni › Assistenza**, in fondo: «Le ultime novità».", _imp("assistenza", _riga("Le ultime novità", "È qui"))),
    Posto("impostazioni", r"\b(?:impostazioni|settings|opzioni)$", "Dal tuo nome, in basso a sinistra: **Impostazioni**.", (MENU, ACCOUNT, Passo(_voce("Impostazioni"))), "solo"),
)

# «Dove…», «non trovo…», «come si cambia…», «posso cambiare…». «Mostrami il terminale» e «apri il terminale» no: lo apre Jack.
_DOVE = re.compile(r"\b(?:dove|dov'e|in che (?:punto|parte|menu|sezione)|in quale (?:punto|parte|menu|sezione)|da che parte|where)\b|\bnon (?:riesco a )?(?:trov|ved)\w+\b(?! (?:niente|nulla|piu niente|l'ora))"
                   r"|\b(?:fammi vedere|mostrami|fai vedere|show me|guide me|indicami) (?:per favore )?(?:come|dove|how|where|qual(?:e|i) |(?:il |che |quale )?(?:pulsant|tast|bottone))"
                   r"|\b(?:mi )?guid(?:ami|armi|i) (?:a|ad|per|to|nel|alla|nella)\b|\baiutami a trovare\b|\bcan't find\b")
_VERBI = (r"(?:cambi|modific|mett|attiv|disattiv|accend|spegn|spengo|tolg|togl|cancell|elimin|colleg|scolleg|scaric|esport|condivid|rinomin|archivi|blocc|protegg|nascond|fiss|apr|chiud|trov|ved|impost|regol|scegl|scelg|disd|esc|usc|cre|install|mand|"
          r"alleg|caric|aggiung|cerc|ingrand|rimpicciol|riatt|rived|ritrov|abbon|segnal|contatt|gest|pass|dett|parl|scriv|inizi|cominci|dic|disconnett|silenzi|far|fa)\w*")
_COME = re.compile(rf"\bcome (?:(?:si|faccio|posso|devo|potrei|dovrei|fai|puoi|e possibile) (?:a |per )?(?:fare (?:a|per) )?(?:si )?)?(?:ti |mi )?{_VERBI}\b|\b(?:si puo|posso|e possibile|c'e un modo (?:di|per)|vorrei|voglio|puoi spiegarmi come|non so come) (?:anche |fare (?:a|per) )?{_VERBI}\b"
                   r"|\bhow (?:do|can) i\b|\bhow to\b")
_CHIEDE_COME = re.compile(r"\bcome\b|\bhow\b|\bnon so come\b|\bmodo (?:di|per)\b")   # dove Jack lo puo' fare da se' («voglio eliminare questa chat») non si indica: si fa
_NOMINATO = re.compile(r"\b(?:quest'app|questa app|quest'applicazione|la tua app|tue impostazioni|this app|(?:di|in|su|con|a|per|da) jack|jack code)\b|\b(?:nell'app|dell'app|sull'app)\W*$")
_JACK = re.compile(r"\b(?:(?:di|in|su|con|a|per|da) jack|jack code|tu[aoe]|tuoi)\b")   # «la tua voce»: parla con lui
_QUI = re.compile(r"\b(?:qui|qua)(?: dentro| sopra| sotto)?\W*$")
# La stessa domanda su un'altra cosa: un sito, un telefono, Windows, un programma.
_D_ALTRI = re.compile(r"\b(?:whats ?app|telegram|instagram|facebook|messenger|tik ?tok|youtube|netflix|spotify|amazon|discord|slack|teams|zoom|skype|chat ?gpt|claude|gemini|copilot|cursor|vs ?code|visual studio|github|gitlab|render|supabase|vercel|"
                      r"word|excel|powerpoint|outlook|thunderbird|photoshop|premiere|canva|figma|chrome|firefox|safari|edge|opera|windows|mac|macos|macbook|linux|ubuntu|android|iphone|ipad|ios|samsung|xiaomi|huawei|alexa|siri|google|gmail|"
                      r"telefono|cellulare|smartphone|tablet|televisore|televisione|tv|router|modem|stampante|macchina|auto|navigatore|banca|poste|postepay|paypal|spid|inps|cie|python|docker|node|git|npm|sito|video|gioco|partita|messenger|snapchat)\b")
_ALTRA_DOMANDA = re.compile(r"\b(?:perche|come mai|quando|quanto costa|quanto e|che cos'e|cos'e|a cosa serve|cosa vuol dire|cosa significa|di chi e|chi ha|se|mentre|prima che|dopo che)\b|\b(?:hai|avevi|ha|hanno) (?:\w+ )?\w+(?:at|ut|it|s|tt|rt|st|nt)[oaei]\b|\bnon (?:funziona|va|parte|riesco|si (?:apre|vede|sente))\b(?! a trov| a ved)")
_TESTA = re.compile(r"^(?:\W|\b(?:jack|ehi|ciao|hey|ok|okay|allora|senti|scusa|scusami|per favore|per piacere|ma|e|poi|adesso|ora|mi|sai|puoi|potresti|dirmi|dimmi|dici|spiegarmi|spiegami|buongiorno|buonasera)\b)+")
_CODA = re.compile(r"(?:\W|\b(?:per favore|per piacere|grazie|jack|qui|qua|dentro|in jack|di jack|su jack|nell'app|in quest'app|dell'app|di quest'app|in questa app|di questa app|adesso|ora|please|thanks|si fa|devo andare|devo cliccare|devo premere)\b)+$")
_DI_CONTORNO = re.compile(r"\b(?:dove|dov'e|come|quale|quali|che|cosa|si|mi|ti|li|le|la|lo|il|i|gli|un|una|uno|un'altra|un'altro|a|ad|di|da|del|della|delle|dei|in|con|per|e|sono|c'e|sta|stanno|trova|mio|mia|miei|mie|tuo|tua|altra|altro|nuova|nuovo|"
                          r"faccio|fare|farti|fa|fai|posso|devo|potrei|puo|vorrei|voglio|clicco|cliccare|premo|premere|tocco|toccare|vado|andare|vedo|vedere|trovo|trovare|apro|aprire|apre|aperti|cambio|cambiare|cambia|scelgo|scegliere|creo|creare|crea|inizio|iniziare|comincio|"
                          r"cominciare|metto|mettere|attivo|attivare|accendo|accendere|uso|usare|parlo|parlare|a voce|voce|non|riesco|pulsante|tasto|bottone|menu|punto|parte|sezione|guidami|mostrami|fammi|jack|where|how|do|i|can|the|my|to|is|are|your|find)\b|\W")


# «La loro app», «l'app della palestra», «il sito del comune»: di qualcun altro, anche se il nome non lo conosce nessuno.
_DI_ALTRA_APP = re.compile(r"\b(?:app|applicazione|programma|sito|portale|registro|gestionale)(?: (?:ufficiale|nuova|nuovo))? (?:(?:del|dell|della|dello|dei|degli|delle)\b|dell'|(?:di|su|che|per|chiamat[ao]) (?!jack\b))|\b(?:loro|sua|suo|vostra|vostro|un'altra|un altro|quell'|quella|quel) ?(?:app|applicazione|programma|sito|portale|gestionale)\b")


def _altrove(history: list[dict] | None) -> bool:
    """Negli ultimi messaggi si parlava di un'altra cosa (il telefono, WhatsApp, l'app della palestra): «dove sono le impostazioni?» e' di quella."""
    ultimi = [m["content"] for m in (history or []) if isinstance(m.get("content"), str)][-4:]
    return any(_D_ALTRI.search(t := piano(x[:1500])) or _DI_ALTRA_APP.search(t) for x in ultimi)


def chiede(testo, in_code: bool, dal_telefono: bool = False, history: list[dict] | None = None) -> Posto | None:
    """Il posto di Jack che sta cercando, se e' quello che ha chiesto. in_code: e' in Jack Code, dove davanti puo' avere un sito. Nel dubbio None: risponde l'AI, come sempre."""
    if not isinstance(testo, str) or not 6 <= len(testo.strip()) <= 160 or "\n" in testo.strip() or "http" in testo:
        return None
    t = piano(testo)
    if len(t.split()) > 18 or _ALTRA_DOMANDA.search(t):
        return None
    dove, come = _DOVE.search(t), _COME.search(t)
    if not (dove or come):
        return None
    # «Nell'app» e «qui» sono di Jack solo se non si stava parlando dell'app di un altro: a chi chiedeva della palestra usciva «Disdici» di Jack (27/12/2026).
    nominato = parla_di_jack.di_lui(testo) or bool(_JACK.search(t)) or (bool(_NOMINATO.search(t)) or not in_code and bool(_QUI.search(t))) and not _altrove(history)
    corta, intera = _CODA.sub("", _TESTA.sub("", t)), re.sub(r"\W+$", "", t)   # «Impostazioni di Jack» → «impostazioni»; ma «Ehi Jack» finisce col suo nome
    for p in POSTI:
        frase = next((x for x in (corta, intera) if re.search(p.chiede, x)), None)
        if frase is None or p.dove == ("chat" if in_code else "code") or p.dove == "code" and dal_telefono:
            continue
        resto = re.sub(p.chiede, " ", frase)
        if _D_ALTRI.search(resto) or strade.sito(re.sub(r"\bjack\b", " ", resto)):
            return None
        if p.passi[0] is AZIONI:   # «questa chat» e' quella che ha davanti; «una chat» puo' essere di WhatsApp. E se non chiede come si fa, lo fa Jack.
            if not (dove or _CHIEDE_COME.search(t)) or not (nominato or re.search(_QUESTA, corta) or in_code and "session" in corta):
                return None
            return p
        nient_altro = not _DI_CONTORNO.sub("", resto)
        if nominato or p.certo == "sempre" or nient_altro and (p.certo == "qui" or p.certo == "solo" and not in_code and not _altrove(history)):
            return p
        return None
    return None


# ------------------------------------------------------------------ il pulsante sotto una risposta che dice «Impostazioni › Voce»
_SEZIONI = {"account": "account", "aspetto": "aspetto", "personalizzazione": "personalizza", "voce": "voce", "chat": "chat", "memoria": "memoria", "connettori": "connettori", "notifiche": "notifiche", "privacy e sicurezza": "privacy", "privacy": "privacy",
            "piano": "abbonamento", "credito": "credito", "assistenza": "assistenza"}
_STRADA = re.compile(r"(?i)\bimpostazioni\W{0,4}\s*(?:›|>|→|»|»)\s*\W{0,3}(" + "|".join(sorted(_SEZIONI, key=len, reverse=True)) + r")\b")


def detto(risposta) -> Posto | None:
    """La sezione delle Impostazioni di Jack che la risposta nomina, se e' una sola."""
    quali = {_SEZIONI[m.group(1).lower()] for m in _STRADA.finditer(risposta)} if isinstance(risposta, str) else set()
    return Posto("detto: " + (quale := quali.pop()), "", "", _imp(quale)) if len(quali) == 1 else None


def capita(testo, history: list[dict], in_code: bool, dal_telefono: bool = False) -> Posto | None:
    """Come chiede(), anche quando tocca «Mostrami dove cliccare» sotto una risposta su Jack."""
    if isinstance(testo, str) and testo.strip().strip(".!") in _pulsanti():
        suoi = [m["content"] for m in history if m.get("role") == "user" and isinstance(m.get("content"), str)]
        prima = next((m["content"] for m in reversed(history) if m.get("role") == "assistant" and isinstance(m.get("content"), str)), "")
        return detto(prima) if suoi and su_jack(suoi[-1]) else None
    return chiede(testo, in_code, dal_telefono, history)


def su_jack(testo) -> bool:
    return isinstance(testo, str) and (parla_di_jack.di_lui(testo) or bool(_NOMINATO.search(t := piano(testo[:400])) or re.match(r"(?:ehi |ciao |senti )?jack\b", t))) and not strade.sito(re.sub(r"(?i)\bjack\b", " ", testo[:400]))


@functools.lru_cache(maxsize=1)
def _pulsanti() -> frozenset[str]:
    return frozenset(lingue.tr(codice, guida.MOSTRAMI) for codice in preferenze.LINGUE)


# ------------------------------------------------------------------ la risposta, e quello che serve alla pagina
SEGUI, VUOI = "Segui il riquadro: ti porto lì un clic alla volta.", "Vuoi che ti faccia vedere dove?"
PAROLE = {"clicca": "Clicca «{}»", "tocca": "Tocca «{}»", "clicca qui": "Clicca qui", "tocca qui": "Tocca qui", "clicca puntini": "Clicca i tre puntini", "tocca puntini": "Tocca i tre puntini", "fallo": "Portami lì", "chiudi": "Chiudi la guida", "sopra": "È più su", "sotto": "È più giù", "lato": "È di lato"}


def risposta(p: Posto, lingua: str, a_voce: bool = False) -> str:
    testo = lingue.tr(lingua, p.dice or SEGUI)
    return testo.replace("**", "").replace(" › ", ", ") if a_voce else testo


def da_mostrare(p: Posto, lingua: str) -> str:
    """Quello che serve a static/guida.js per farlo vedere, nella sua lingua."""
    def tr(frase: str) -> str:
        return lingue.tr(lingua, frase, "{}") if frase else ""
    return json.dumps({"nome": p.nome, "nel_browser": p.nel_browser, "segno": f"{SEGNO}?v={impronta()}", "parole": {k: tr(v) for k, v in PAROLE.items()},
                       "passi": [{"dove": x.dove, "testo": tr(x.testo), "perche": tr(x.perche), "porta": x.porta} for x in p.passi]}, ensure_ascii=False)


@functools.lru_cache(maxsize=1)
def segno() -> str:
    """Il disegno della guida, lo stesso che si vede nei siti, pronto per la pagina di Jack."""
    return ("// Il disegno della guida di Jack: lo scrive il server da app/pc_guida.py e app/pc_pagina.py (vedi app/guida_pulsanti.py).\n"
            f"window.JackSegno = {{ cose: () => ({pc_pagina.IN_PAGINA}), disegno: (J) => ({pc_guida._GUIDA_JS})(J) }};\n")


@functools.lru_cache(maxsize=1)
def impronta() -> str:
    return f"{zlib.crc32(segno().encode()):x}"
