"""«Dove cambio la voce?», «come apro il terminale?»: il riquadro sui pulsanti di Jack (app/guida_pulsanti.py, static/guida.js).
- quali frasi lo chiedono, e quelle che ci somigliano e invece parlano d'altro (WhatsApp, un sito, il proprio codice);
- ogni posto percorso nella pagina vera, coi clic veri del mouse, al computer e sul telefono: ogni passo indica un pulsante che si vede e si puo' premere;
- «Portami lì», il menu che si richiude, un messaggio nuovo, la guida chiusa con la x;
- quello che si scrive o si dice in chat mentre il riquadro e' in un sito: «fatto», «non lo trovo», una domanda.
- i casi storti: il menu di un'altra chat, la chat cambiata, le Impostazioni chiuse, Esc, una risposta pronta, una chat temporanea, chi non ha un PC.
Uso: python tests/test_guida_pulsanti.py [frasi] [computer] [code] [telefono] [strade] [casi] [parole]     (senza niente: tutto)"""
import asyncio
import json
import os
import pathlib
import re
import socket
import sys
import threading
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="",
                  CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", MISTRAL_API_KEY="", OPENAI_API_KEY="", XAI_API_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="",
                  STRIPE_SECRET_KEY="", RENDER_EXTERNAL_URL="", SITE_URL="", JACK_PERSONALE="", JACK_SENZA_CORNICE="1", SECRET_KEY="prova-guida-jack")
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
from app import config, guida, guida_pulsanti, pagamenti, piani, preferenze, storage, team_pagamenti, temporanee  # noqa: E402
import in_prova; in_prova.account_registrati()  # chi si registra qui ha ancora la prova di Plus in corso  # noqa: E402,E702

assert not config.SUPABASE_URL and not config.DATI_LOCALI, "mai i dati veri"
ko = fatti = 0
PARTI = [a for a in sys.argv[1:] if not a.startswith("-")] or ["frasi", "computer", "code", "telefono", "strade", "casi", "parole"]
FOTO = os.environ.get("FOTO_GUIDA")


def ver(cond, cosa, extra=""):
    global ko, fatti
    fatti += 1
    ko += not cond
    print("OK  " if cond else "FAIL", cosa, "" if cond else str(extra)[:600], flush=True)


# ------------------------------------------------------------------ le frasi
CODE = """dove apro il terminale?|terminale
dove trovo il terminale|terminale
come si apre il terminale?|terminale
non trovo il terminale|terminale
guidami ad aprire il terminale|terminale
where is the terminal?|terminale
dov'è il browser?|browser
dove vedo le modifiche?|modifiche
dove sono i miei file?|file
dove trovo i file della sessione?|file
dove vedo i programmi accesi in background?|attivita
come apro il pannello laterale?|pannello
dove cambio i permessi?|permessi
come faccio a farti fare tutto da solo?|permessi
come cambio cartella?|cartella
dove scelgo la cartella?|cartella
come collego un altro pc?|computer
dove vedo i miei pc?|computer
dove cambio la voce di Jack?|voce
guidami a cambiare la voce di Jack|voce
come si archivia questa sessione?|archivia chat
dove elimino questa chat?|elimina chat
dove trovo le impostazioni di Jack?|impostazioni"""
CHAT = """dove cambio la voce?|voce
come cambio la voce di Jack?|voce
come si cambia la tua voce?|voce
Jack, dove cambio la tua voce?|voce
where do i change the voice?|voce
dove trovo le impostazioni?|impostazioni
dove sono le impostazioni di Jack?|impostazioni
come metto il tema scuro su Jack?|tema
come si mette la modalità scura in quest'app?|tema
how do i change the theme in this app?|tema
come cambio il colore dell'app?|colore
come ingrandisco il testo su Jack?|dimensione del testo
dove cambio la lingua di quest'app?|lingua
come cambio la lingua di Jack?|lingua
dove cambio la password di Jack?|password
come cambio la password qui?|password
come cambio l'email del mio account Jack?|email
dove cambio la foto del profilo in quest'app?|foto del profilo
come elimino il mio account Jack?|elimina account
come attivo la verifica in due passaggi su Jack?|verifica in due passaggi
dove vedo quanto ho usato Jack?|uso
come disdico l'abbonamento a Jack?|disdici
come disdico Jack?|disdici
dove trovo le fatture di Jack?|fatture
come faccio a uscire da Jack?|uscire
come elimino questa chat?|elimina chat
dove rinomino questa chat?|rinomina chat
come faccio a condividere questa conversazione?|condividi chat
come scarico questa chat?|scarica chat
come blocco questa chat?|blocca chat
come apro una nuova chat?|nuova chat
dove inizio una nuova chat?|nuova chat
dove trovo le vecchie chat?|cerca chat
come apro una chat temporanea?|chat temporanea
come si fa una chat in incognito?|chat temporanea
come ti mando una foto?|allegati
come allego un file?|allegati
come parlo con te a voce?|a voce
dove collego Gmail?|connettori
come collego Google Calendar?|connettori
dove trovo i connettori?|connettori
dove spengo le notifiche di Jack?|notifiche
come vedo cosa ricordi di me su Jack?|memoria
dove cancello la memoria di Jack?|memoria
come attivo Ehi Jack?|ehi jack
dov'è Jack Code?|jack code
come si scarica Jack?|scarica l'app
come faccio ad avere risposte più brevi da Jack?|risposte
dove segnalo un problema di Jack?|assistenza
dove vedo le novità di Jack?|novita"""
# Le stesse parole, ma si parla d'altro (o lo fa Jack da se', o e' una spiegazione): nella chat
NO_CHAT = """come archivio una chat?
come archivio una chat su WhatsApp?
come elimino una chat di telegram?
dove trovo le chat archiviate?
come cancello tutte le chat?
come blocco una chat?
come fisso una chat in alto?
come metto il tema scuro?
come metto il tema scuro su Windows?
come cambio lingua al telefono?
come cambio la password?
come cambio la password di Gmail?
come cambio la voce di Alexa?
come cambio la voce in un video?
come cambio voce al navigatore?
dove trovo il pin della carta?
dove carico i documenti per il bonus?
dove carico il file della tesi?
come allego un file a una mail?
come allego una foto su Outlook?
dove metto il microfono per registrare la batteria?
dove posso parlare con qualcuno?
dove trovo le impostazioni del telefono?
come collego Gmail al telefono?
come collego Spotify alla macchina?
come collego Spotify ad Alexa?
come si crea un progetto?
come si fa un progetto?
dove trovo i miei progetti di scuola?
come disdico l'abbonamento della palestra?
come disdico Netflix?
come elimino l'account Instagram?
come esco da WhatsApp web?
come esco da questa situazione?
come uscire dalla depressione
come faccio a uscire con lei?
come cambio il colore dei capelli?
come cambio colore alle pareti?
dove sono i limiti della funzione?
quanti messaggi posso mandare con te?
perché Jack non mi manda le notifiche?
come mai Jack non risponde?
come funziona la memoria di Jack?
come si usa il terminale?
cos'è Jack Code?
quanto costa Jack Plus?
Jack, come si toglie la ruggine?
Jack, come cambio la password di Facebook?
elimina questa chat
rinomina questa chat Vacanze
archivia questa chat
voglio eliminare questa chat
vorrei archiviare questa chat
metti il tema scuro
cambia la voce
apri il terminale
mostrami il terminale
mostrami le notifiche
come si dice colore in inglese?
come si scrive una mail formale?
come faccio a cambiare lavoro?
come cambio piano telefonico?
come passo a Iliad?
dove trovo la ricevuta del bonifico?
come contatto l'INPS?
come faccio ad allegare un pdf alla domanda di disoccupazione?
dove vedo il saldo della Postepay?
come ricarico la Postepay?
dove trovo una nuova casa?
come parlo con mia figlia?
come parlare con te di un problema serio?
come si apre una partita iva?
dove si scarica il modello 730?
come si installa Jack stecca nella cassa?
dove trovo un cavo jack?
come collego il jack delle cuffie?
la voce di Jack Nicholson come si imita?
come si regola la voce quando si canta?
come cambio la voce verbale in passiva?
come faccio a cambiare la voce di Jack? non funziona
come vedo le notifiche di WhatsApp su Jack?"""
# In Jack Code davanti c'e' spesso un sito, o il proprio codice
NO_CODE = """dove cambio la password?
dove trovo le impostazioni?
dove clicco?
dove cambio la lingua qui?
dove creo un progetto?
come cambio il tema del sito?
dove metto il colore nel css?
apri il terminale
mostrami le modifiche
mostrami il terminale
fammi vedere i file
come si usa il browser?
dove sbaglia il codice?
come cambio la password di Netflix?
dove trovo le notifiche?
come aggiungo una voce al menu?
come cambio la voce del menu?
dove metto il file di configurazione?
in quale file sta la funzione login?
come leggo un file in python?
come chiedo il permesso della fotocamera in javascript?
dove gestisco i permessi degli utenti nel codice?
come faccio a creare una cartella con node?"""

# Le frasi che nominano Jack (27/12/2026): il posto giusto, o niente. «Come faccio una fattura con Jack?» lo vuole usare, non cerca le sue fatture: prima 47 di queste su 112 ricevevano la
# strada per le Impostazioni, e una portava su «Elimina l'account».
DI_JACK = """dove cambio la voce di Jack?|voce
come cambio la tua voce?|voce
come faccio a cambiarti voce?|voce
dove scelgo un'altra voce per Jack?|voce
come metto una voce femminile a Jack?|voce
come metto la voce maschile su Jack?|voce
voglio cambiare la voce di Jack, come si fa?|voce
dove imposto la voce di Jack?|voce
come cambio voce a Jack?|voce
come metto il tema scuro su Jack?|tema
come tolgo il tema scuro da Jack?|tema
come si mette lo sfondo nero su Jack?|tema
come attivo la dark mode su Jack?|tema
dove cambio il tema di Jack?|tema
come faccio a mettere Jack in modalità scura?|tema
come cambio il colore di Jack?|colore
come cambio il colore dei messaggi su Jack?|colore
come cambio il colore dei miei messaggi in Jack?|colore
come metto il colore verde su Jack?|colore
dove scelgo i colori di quest'app?|colore
come cambio lingua su Jack?|lingua
dove cambio la lingua di Jack?|lingua
come cambio la lingua delle risposte di Jack?|lingua
come cambio la password di Jack?|password
dove modifico la mia password di Jack?|password
dove cambio la password del mio account Jack?|password
come cambio la mail di Jack?|email
come modifico l'indirizzo email su Jack?|email
come cambio l'email dell'account Jack?|email
come cambio la foto del profilo su Jack?|foto del profilo
dove metto la mia foto su Jack?|foto del profilo
come tolgo la foto del profilo da Jack?|foto del profilo
come elimino la foto del profilo in Jack?|foto del profilo
come disattivo le notifiche di Jack?|notifiche
come spengo le notifiche di Jack?|notifiche
dove attivo le notifiche di Jack?|notifiche
come tolgo gli avvisi di Jack?|notifiche
come silenzio le notifiche di Jack?|notifiche
come cancello tutte le notifiche di Jack?|notifiche
dove cancello la memoria di Jack?|memoria
come spengo la memoria di Jack?|memoria
come vedo cosa ricordi di me su Jack?|memoria
dove vedo cosa sai di me, Jack?|memoria
come collego Gmail a Jack?|connettori
come collego il mio Google Calendar a Jack?|connettori
dove collego le app a Jack?|connettori
come scollego Spotify da Jack?|scollega un'app
come collego Notion a Jack?|connettori
come collego Gmail con Jack?|connettori
dove vedo quanto ho usato Jack?|uso
dove vedo quanti messaggi mi restano su Jack?|uso
dove vedo il mio limite su Jack?|uso
dove vedo i limiti di Jack?|uso
dove ricarico il credito di Jack?|credito
come ricarico il credito su Jack?|credito
dove vedo il credito di Jack?|credito
dove segnalo un problema di Jack?|assistenza
come contatto l'assistenza di Jack?|assistenza
come segnalo un errore di Jack?|assistenza
dove trovo l'assistenza di Jack?|assistenza
come faccio ad avere risposte più brevi da Jack?|risposte
come metto il PIN su Jack?|pin
come cambio il pin di Jack?|pin
dove imposto il pin per le chat di Jack?|pin
dove vedo i dispositivi collegati a Jack?|dispositivi
come scollego un dispositivo da Jack?|dispositivi
dove vedo chi è collegato al mio account Jack?|dispositivi
come scarico i miei dati da Jack?|scarica i dati
dove esporto i dati di Jack?|scarica i dati
dove trovo i miei progetti su Jack?|progetti
come creo un progetto su Jack?|progetti
come creo un nuovo progetto in Jack?|progetti
come mando una foto a Jack?|allegati
come allego un file su Jack?|allegati
come carico un pdf su Jack?|allegati
come ti mando un video?|allegati
come carico un documento in Jack?|allegati
dove premo per dettare a Jack?|dettare
dov'è il microfono di Jack?|dettare
come parlo con Jack?|a voce
come parlo a voce con Jack?|a voce
come faccio a parlare con te?|a voce
dove premo per parlare con Jack?|a voce
come apro una nuova chat su Jack?|nuova chat
dove trovo le chat archiviate su Jack?|chat archiviate
dove vedo i link condivisi di Jack?|link condivisi
come cancello tutte le chat di Jack?|elimina tutte le chat
come elimino tutte le mie chat su Jack?|elimina tutte le chat
come cancello la cronologia di Jack?|elimina tutte le chat
dove elimino tutte le chat di Jack?|elimina tutte le chat
come ritrovo una vecchia chat su Jack?|cerca chat
come cerco una parola nelle chat di Jack?|cerca chat
come elimino una chat in Jack?|elimina chat
come elimino la chat qui?|elimina chat
come elimino questa chat?|elimina chat
come elimino questa chat temporanea?|elimina chat
come archivio una chat su Jack?|archivia chat
come rinomino una chat su Jack?|rinomina chat
come cambio il nome a questa chat?|rinomina chat
come do un titolo a questa chat?|rinomina chat
come condivido questa chat con un amico?|condividi chat
come mando questa chat a mia sorella?|condividi chat
come scarico questa chat in PDF?|scarica chat
come fisso questa chat in alto?|fissa chat
come metto il pin a questa chat?|blocca chat
come proteggo questa chat col pin?|blocca chat
come elimino il mio account Jack?|elimina account
come chiudo l'account di Jack?|elimina account
come cancello la mia iscrizione a Jack?|elimina account
come posso eliminare definitivamente il mio account Jack?|elimina account
come faccio a eliminare per sempre l'account di Jack?|elimina account
come cancello il mio profilo da Jack?|elimina account
come disdico Jack?|disdici
come disdico l'abbonamento a Jack?|disdici
come disdico l'abbonamento con Jack?|disdici
come annullo il mio abbonamento con Jack?|disdici
come disdico Jack Plus?|disdici
come disdico il piano Plus di Jack?|disdici
come disdico la prova gratuita di Jack?|disdici
come annullo il rinnovo di Jack?|disdici
come interrompo l'abbonamento a Jack?|disdici
dove disdico Jack?|disdici
come cambio piano su Jack?|piano
come passo a Pro su Jack?|piano
come passo da Plus a Pro su Jack?|piano
dove vedo il mio piano di Jack?|piano
come mi abbono a Jack?|piano
dove mi abbono a Jack Plus?|piano
come attivo Jack Pro?|piano
dove vedo i piani di Jack?|piano
dove trovo le fatture di Jack?|fatture
dove scarico le fatture di Jack?|fatture
dove vedo le ricevute di Jack?|fatture
come cambio la carta su Jack?|fatture
come cambio la carta di credito su Jack?|fatture
dove cambio il metodo di pagamento di Jack?|fatture
come tolgo la carta da Jack?|fatture
come aggiungo una carta su Jack?|fatture
dove trovo le fatture dell'abbonamento a Jack?|fatture
dove cambio la carta con cui pago Jack?|fatture
come esco da Jack?|uscire
come faccio a uscire dall'account di Jack?|uscire
come mi disconnetto da Jack?|uscire
come esco da Jack sugli altri dispositivi?|dispositivi
come attivo la verifica in due passaggi su Jack?|verifica in due passaggi
come metto la doppia autenticazione su Jack?|verifica in due passaggi
dov'è Jack Code?|jack code
come apro Jack Code?|jack code
dove trovo Jack Code?|jack code
come si attiva Jack Code?|jack code
come scarico Jack sul PC?|scarica l'app
come installo Jack?|scarica l'app
come installo l'app di Jack?|scarica l'app
dove scarico l'app di Jack?|scarica l'app
come attivo Ehi Jack?|ehi jack
come faccio a spegnere «Ehi Jack»?|ehi jack
«Ehi Jack» come si attiva?|ehi jack
dove si accende Ehi Jack?|ehi jack
Ehi Jack, dove cambio la voce?|voce
Ehi Jack, come elimino questa chat?|elimina chat
Ehi Jack, dove trovo le impostazioni?|impostazioni
dove sono le impostazioni di Jack?|impostazioni
dove vedo le novità di Jack?|novita
come cambio come mi chiami?|come mi chiami
dove cambio il mio nome su Jack?|come mi chiami
come ingrandisco il testo su Jack?|dimensione del testo
come faccio le scritte più grandi su Jack?|dimensione del testo
come apro una chat temporanea?|chat temporanea
come faccio una chat che poi si cancella?|chat temporanea
come trovo una chat di lavoro su Jack?|cerca chat
mi dici dove si cambia la voce di Jack?|voce
non riesco a trovare dove cambiare la voce di Jack|voce
vorrei cambiare la voce di Jack ma non so dove|voce
come faccio per mettere il tema chiaro su Jack?|tema
su Jack come si cambia il tema?|tema
su Jack dove trovo le notifiche?|notifiche
in Jack dove si cambia la password?|password
non trovo le impostazioni di Jack|impostazioni
non trovo dove si disdice Jack|disdici
dove vado per disdire l'abbonamento di Jack?|disdici
ma come si fa a disdire Jack?|disdici
voglio disdire Jack, dove clicco?|disdici
dove clicco per disdire Jack?|disdici
dove devo andare per cancellare il mio account Jack?|elimina account
come si cancella l'account di Jack?|elimina account
dove si cancella l'account su Jack?|elimina account
dove cambio la mia carta per pagare Jack?|fatture
mi serve la fattura di Jack, dove la trovo?|fatture
dove trovo la ricevuta di Jack di questo mese?|fatture
come posso avere la fattura di Jack?|fatture
come passo al piano Pro di Jack?|piano
come faccio ad abbonarmi a Jack?|piano
dove si compra Jack Pro?|piano
come cambio la lingua in inglese su Jack?|lingua
come tolgo le notifiche di Jack dal telefono?|notifiche
dove si collega Gmail a Jack?|connettori
come faccio a collegare Gmail a Jack?|connettori
come collego il calendario di Google a Jack?|connettori
come faccio a vedere quanti messaggi mi restano con Jack?|uso
come vedo quanto mi resta su Jack oggi?|uso
come metto una foto profilo su Jack?|foto del profilo
come faccio a mettere la mia foto su Jack?|foto del profilo
come carico una foto su Jack?|allegati
come faccio a mandarti una foto?|allegati
come posso allegare un documento qui?|allegati
come faccio a parlare a voce con Jack?|a voce
come si parla con Jack a voce?|a voce
dove si schiaccia per parlare con te?|a voce
come si archivia una chat su Jack?|archivia chat
dove finiscono le chat archiviate di Jack?|chat archiviate
come trovo una vecchia conversazione su Jack?|cerca chat
come faccio a cercare nelle chat vecchie di Jack?|cerca chat
come cancello questa conversazione?|elimina chat
come faccio a cancellare questa chat?|elimina chat
come mando questa chat a un amico?|condividi chat
come salvo questa chat in PDF?|scarica chat
come blocco questa chat con il pin?|blocca chat
come cambio il pin su Jack?|pin
ho dimenticato il pin di Jack, dove lo cambio?|pin
dove vedo da quali dispositivi sono collegato a Jack?|dispositivi
come esco da Jack su tutti i dispositivi?|dispositivi
come mi scollego da Jack?|uscire
dove si scarica Jack per Windows?|scarica l'app
come installo Jack sul telefono?|scarica l'app
dove trovo le ultime novità di Jack?|novita
come contatto chi ha fatto Jack?|assistenza
dove posso segnalare un errore di Jack?|assistenza
dove sta Jack Code?|jack code
come faccio ad andare su Jack Code?|jack code
dove imposto come mi chiami?|come mi chiami
come cambio il mio nome qui?|come mi chiami
dove cambio la voce?|voce
come cambio la voce?|voce
dove si cambia la tua voce?|voce
voglio cambiarti la voce, come faccio?|voce
dove scelgo una voce maschile per Jack?|voce
non trovo dove cambiare voce a Jack|voce
dove metto il tema scuro in Jack?|tema
come si mette la modalità scura su Jack?|tema
come faccio a mettere Jack in modalità notte?|tema
dove cambio il colore di Jack?|colore
come faccio a cambiare i colori dell'app di Jack?|colore
dove cambio la lingua di Jack?|lingua
dove trovo la memoria di Jack?|memoria
come cancello la memoria di Jack?|memoria
dove vedo quello che ricordi di me?|memoria
come faccio a vedere che cosa sai di me?|memoria
dove trovo le notifiche di Jack?|notifiche
come disattivo le notifiche di Jack?|notifiche
dove trovo i connettori?|connettori
come si collega Google Drive a Jack?|connettori
dove trovo la mia chat archiviata su Jack?|chat archiviate
dove trovo il link condiviso di Jack?|link condivisi
come elimino tutte le chat di Jack?|elimina tutte le chat
come faccio a cancellare tutte le chat con Jack?|elimina tutte le chat
come cancello la cronologia di Jack?|elimina tutte le chat
come cambio password su Jack?|password
dove cambio la password dell'account Jack?|password
come cambio mail su Jack?|email
come cambio l'indirizzo email di Jack?|email
come faccio la verifica in due passaggi su Jack?|verifica in due passaggi
dove attivo la doppia verifica di Jack?|verifica in due passaggi
come scarico i miei dati da Jack?|scarica i dati
come elimino l'account di Jack?|elimina account
come chiudo il mio account Jack?|elimina account
come faccio l'abbonamento a Jack?|piano
dove vedo i piani di Jack?|piano
come faccio a passare a Plus su Jack?|piano
come disdico il mio abbonamento Jack?|disdici
come annullo l'abbonamento di Jack?|disdici
come interrompo il rinnovo automatico di Jack?|disdici
come disdico Jack Plus?|disdici
dove vedo il credito di Jack?|credito
come aggiungo soldi al credito di Jack?|credito
dove vedo i limiti di Jack?|uso
dove trovo le impostazioni?|impostazioni
dove sono le impostazioni di Jack?|impostazioni
come apro le impostazioni?|impostazioni
dove inizio una nuova chat?|nuova chat
come apro una nuova chat con Jack?|nuova chat
dove trovo la chat temporanea?|chat temporanea
come faccio una chat temporanea con Jack?|chat temporanea
come apro una chat in incognito?|chat temporanea
come rinomino questa chat?|rinomina chat
come cambio il titolo a questa chat?|rinomina chat
come scarico questa conversazione?|scarica chat
come condivido questa chat?|condividi chat
come fisso questa chat?|fissa chat
come proteggo questa chat con un pin?|blocca chat
dove creo un nuovo progetto su Jack?|progetti
come invio un file qui?|allegati
dove clicco per allegare un file?|allegati
come faccio a dettare un messaggio a Jack?|dettare
dove attivo il microfono su Jack?|dettare
come ti parlo a voce?|a voce
come faccio a parlare con te a voce?|a voce
dove trovo le novità di Jack?|novita
dove segnalo un problema di Jack?|assistenza
dove trovo la parola di attivazione Ehi Jack?|ehi jack
come attivo Ehi Jack?|ehi jack
come cambio il modo in cui mi chiami?|come mi chiami
come faccio a cambiare come mi chiami?|come mi chiami
where do I change your voice?|voce
how do I delete my Jack account?|elimina account
how can I change the language of Jack?|lingua
where are the settings?|impostazioni"""
CON_JACK = """come elimino l'account Notion da Jack?
come cancello tutte le foto su Jack?
come elimino tutte le chat con Verdolini qui?
come elimino tutte le chat vecchie su Jack?
come elimino le chat vecchie in Jack?
come elimino la chat con Marco in Jack?
come elimino le chat in Jack?
come condivido la chat con un amico su Jack?
come disdico un appuntamento con Jack?
come disdico la palestra con Jack?
come scrivo una lettera di disdetta con Jack?
come faccio una fattura con Jack?
come creo una fattura su Jack?
come faccio una fattura su Jack?
come preparo una ricevuta su Jack?
come mando una fattura con Jack?
dove carico la fattura su Jack?
dove trovo la fattura dell'Enel su Jack?
come faccio il piano di studio con Jack?
come faccio un piano su Jack?
come creo un piano alimentare su Jack?
dove trovo il piano di allenamento su Jack?
come modifico una mail con Jack?
come cambio il tono di una mail con Jack?
come cambio l'oggetto di una mail su Jack?
come cambio il colore di una foto con Jack?
come cambio il colore di una foto su Jack?
come cambio il colore degli occhi in una foto, Jack?
come metto il colore alle celle, Jack?
Jack, come cambio il colore delle pareti in una foto?
come faccio un sito con Jack Code?
come creo un'app con Jack Code?
come faccio un gioco con Jack Code?
come collego il pc a Jack Code?
come apro un file di Excel con Jack Code?
come cambio la password del wifi, Jack?
Jack, come cambio la password del wifi?
Jack come cambio la voce in un audio?
Jack, come cambio la foto del profilo di Tinder?
Jack, come cancello le notifiche di un'app?
Jack, dove trovo il pin della SIM?
Jack, come cambio la lingua della lavatrice?
Jack, come cambio la lingua di un documento?
Jack, come si cambia il tema di Wordpress?
Jack, come si allena la memoria?
Jack, come faccio a uscire dai debiti?
Jack, come mando un video lungo?
Jack, come mando una foto a mia madre?
come mando una foto a mia madre con Jack?
come allego un file a una mail con Jack?
come mando un file via mail con Jack?
Jack, come scarico un documento dall'Agenzia delle Entrate?
Jack, come apro un progetto in AutoCAD?
Jack, come creo un progetto di scienze?
come creo un progetto di casa con Jack?
Jack, dove vedo il credito residuo?
Jack, dove vedo i crediti formativi?
Jack, dove trovo la carta dei vini?
Jack, come cambio la carta da parati?
Jack, dove trovo il limite di velocità?
Jack, come passo a Iliad?
Jack, come ricarico l'aria condizionata?
come ricarico il telefono con Jack?
come contatto l'INPS con Jack?
Jack, come contatto l'INPS?
come cambio il pin della carta con Jack?
come scarico i dati del contatore con Jack?
come esporto i dati da Excel con Jack?
come parlo con Jack di un problema?
Jack, come parlo a voce alta senza rovinarmi la gola?
Jack, come si detta un testo legale?
Jack, dove metto il microfono per registrare una chitarra?
Ehi Jack, dove trovo un idraulico a Milano?
Ehi Jack, come faccio la carbonara?
Ehi Jack, come faccio una fattura?
Ehi Jack, come si apre un barattolo?
Ehi Jack, dove metto la voce attiva?
Jack, dove trovo le impostazioni della stampante?
Jack, come cambio nome al file?
Jack, come si cambia il nome a una società?
come rinomino un file con Jack?
Jack, come scrivo un tema sulla mafia?
Jack, come faccio un tema scuro in CSS?
come faccio un tema con Jack?
come faccio il tema di italiano con Jack?
come scrivo un tema su Jack lo squartatore?
come cambio il tema della tesi con Jack?
Jack, come faccio una modalità scura per il mio sito?
Jack, dove trovo novità sul bonus?
Jack, come cambio computer senza perdere i file?
come scarico i video con Jack?
come installo un programma con Jack?
Jack, come installo il programma della stampante?
Jack, come mi disconnetto dal lavoro?
come faccio a uscire con una ragazza, Jack?
Jack, dove posso cambiare i soldi?
come faccio a cambiare il mio nome all'anagrafe con Jack?
come tolgo lo sfondo bianco da una foto con Jack?
come metto lo sfondo bianco a una foto su Jack?
come cambio lo sfondo nero di una foto, Jack?
Jack, come faccio due passaggi di stato in Excel?
Jack, come faccio le scritte grandi su un cartello?
come faccio un avatar con Jack?
come creo un avatar su Jack?
come faccio una foto profilo professionale con Jack?
Jack, come cambio la mia foto sulla patente?
Jack, dove vedo chi ha collegato il contatore?
come faccio un abbonamento per i miei clienti con Jack?
Jack, come annullo un abbonamento a una rivista?
Jack, come cambio il piano cottura?
Jack, come trovo una casa al primo piano?
Jack, come faccio il passaggio da un piano all'altro?
come faccio un volantino con Jack?
come faccio un sito su Jack?
come faccio a tradurre una lettera con Jack?
come cambio la voce narrante di un racconto con Jack?
come trovo le password salvate su Chrome, Jack?
come cambio la password di un PDF con Jack?
come metto la password a un file Excel su Jack?
come scarico una foto da Jack?
come scarico il volantino che mi ha fatto Jack?
come salvo un'immagine fatta con Jack?
come cancello una riga da una tabella, Jack?
dove trovo il file che mi ha mandato Jack?
come cambio il nome di un cliente su Jack Team?
come mando un messaggio WhatsApp con Jack?
come collego la stampante con Jack?
come collego il telefono alla TV, Jack?
come attivo la SIM, Jack?
come attivo la carta della banca, Jack?
come blocco un numero, Jack?
come blocco la carta, Jack?
Jack, come blocco la carta rubata?
Jack, dove posso cambiare la carta d'identità?
Jack, come rinnovo la carta d'identità?
Jack, come annullo un ordine?
Jack, come disdico la luce?
Jack, come disdico il contratto di affitto?
Jack, come annullo il rinnovo della palestra?
Jack, come scrivo una disdetta?
Jack, dove trovo la ricevuta del pagamento della multa?
Jack, come chiudo un account su una app di incontri?
Jack, come cancello il mio profilo da un sito?
Jack, come elimino il mio account?
Jack, come cambio l'email?
Jack, come cambio il numero di telefono?
Jack, come cambio la foto?
Jack, dove metto le foto delle vacanze?
Jack, come tolgo le notifiche?
Jack, come cambio la lingua?
Jack, come metto il tema scuro?
Jack, come faccio a uscire?
Jack, dove sono i miei dispositivi?
Jack, dove trovo il mio nome utente?
Jack, dove vedo quanto ho consumato di luce?
Jack, come vedo quanto mi resta di giga?
Jack, dove si paga la carta di soggiorno?
Jack, come passo dal piano gratuito a quello a pagamento di Canva?
come imparo un piano sonata con Jack?
come faccio un piano di rientro dai debiti con Jack?
come organizzo un piano ferie su Jack?
come scrivo il profilo LinkedIn con Jack?
come cambio il profilo di un'aletta con Jack?
come miglioro la foto del profilo con Jack?
come modifico la foto del profilo con Jack?
come ritaglio la mia foto con Jack?
come tolgo una persona da una mia foto con Jack?
come cambio il font di un documento con Jack?
come ingrandisco il testo di un volantino con Jack?
come cambio la lingua di un video con Jack?
come cambio il colore del logo su Jack?
come cambio i colori del mio sito con Jack?
come trovo un avvocato con Jack?
come parlo con un operatore Tim, Jack?
Ehi Jack, come disdico Sky?
Ehi Jack, dove posso cambiare le gomme?
Ehi Jack, come si cambia una lampadina?
come cambio la voce del navigatore?
come cambio voce nel curriculum?
come registro la voce per un podcast?
come cambio la password del wifi?
come cambio la password di Netflix?
come recupero la password della posta?
come cambio la mail di Instagram?
come cambio l'indirizzo email dell'INPS?
come collego il telefono al computer?
come collego una stampante al computer?
come collego Gmail a Outlook?
come collego il calendario all'iPhone?
come cancello la memoria del telefono?
come libero la memoria del PC?
dove trovo la ricevuta del bonifico?
come richiedo una ricevuta fiscale?
come disdico la palestra?
come disdico Netflix?
come annullo l'abbonamento a Sky?
come annullo un volo Ryanair?
come mi abbono a Spotify?
dove trovo il piano tariffario di Iliad?
dove trovo il piano terra dell'ospedale?
come faccio un piano di allenamento?
come cambio il colore dei capelli?
come cambio colore a una cella in Excel?
come metto il tema scuro su WhatsApp?
come faccio il tema di italiano?
come sviluppo il tema dell'amicizia?
come cambio la lingua del telefono?
come imparo una lingua nuova?
dove studio una lingua straniera?
come tolgo le notifiche di Instagram?
come silenzio le notifiche sul telefono?
come esco da un gruppo WhatsApp?
come esco da una relazione tossica?
come elimino un account Facebook?
come elimino il profilo Instagram?
come cambio la foto del profilo di WhatsApp?
come faccio una bella foto del profilo?
come scarico WhatsApp sul computer?
come scarico un video da YouTube?
come condivido lo schermo su Zoom?
come mando un file pesante per email?
come mando una foto su WhatsApp?
come carico un video su YouTube?
come allego un file a una mail?
come attivo la verifica in due passaggi su Google?
come cambio il PIN della carta?
come sblocco il PIN della SIM?
come cambio il PIN dello SPID?
come ricarico la Postepay?
come ricarico il telefono?
dove vedo il credito del telefono?
come chiedo un credito d'imposta?
dove trovo il mio saldo INPS?
come contatto l'assistenza Amazon?
come parlo con un operatore Vodafone?
come archivio una mail?
come archivio le chat di WhatsApp?
come cerco una chat su WhatsApp?
come elimino una chat di Telegram?
come blocco una chat su WhatsApp?
come fisso un appuntamento?
come rinomino un file?
come esporto i contatti dal telefono?
dove trovo le impostazioni di Windows?
dove sono le impostazioni della stampante?
come apro il terminale su Mac?
dove trovo i miei progetti di Canva?
come creo un nuovo progetto in Excel?
come detto una lettera al computer?
come trovo il mio nome utente SPID?
come si chiama mia moglie?
come cambio il mio nome all'anagrafe?
dove trovo il codice della carta d'identità?
come uso il microfono in una videochiamata?
dove vedo quanto mi resta da pagare?
come vedo i giga che mi restano?
dove vedo quanti messaggi ho mandato su WhatsApp?
how do I change my password on Netflix?
how do I cancel my Amazon Prime subscription?"""
CODE_DI_JACK = """come elimino la sessione?|elimina chat
come elimino questa sessione?|elimina chat
come rinomino la sessione?|rinomina chat
come archivio questa sessione?|archivia chat
dove trovo il terminale di Jack?|terminale
dove vedo le modifiche ai file?|modifiche
dove vedo i computer collegati a Jack?|computer
come cambio la cartella della sessione?|cartella
dove cambio i permessi di Jack?|permessi
dove vedo i file della cartella?|file
dove sono i miei file?|file
dove vedo le modifiche?|modifiche
dove trovo il terminale?|terminale
come apro il terminale?|terminale
dov'è il browser?|browser
come apro il browser?|browser
dove vedo i programmi accesi?|attivita
dove trovo le attività in background?|attivita
dove sta il pannello?|pannello
come apro il pannello?|pannello
dove cambio i permessi?|permessi
come faccio a non farti chiedere sempre il permesso?|permessi
dove scelgo la cartella?|cartella
come cambio cartella?|cartella
come collego un altro PC?|computer
dove vedo i miei PC?|computer
come rinomino questa sessione?|rinomina chat
come archivio la sessione?|archivia chat
come elimino questa sessione?|elimina chat
come condivido questa sessione?|condividi chat
come scarico questa sessione?|scarica chat
come fisso la sessione?|fissa chat
dove cambio la voce di Jack?|voce
dove trovo le impostazioni di Jack?|impostazioni
come metto il tema scuro in Jack?|tema
dove trovo il mio uso di Jack?|uso
come esco da Jack?|uscire
where is the terminal?|terminale
how do I open the browser?|browser"""
CON_JACK_CODE = """come elimino le sessioni degli utenti?
come elimino la sessione utente dal database?
come cancello le sessioni scadute?
come condivido la sessione tra due server?
come cancello tutte le sessioni?
come elimino tutte le sessioni?
dove elimino tutte le mie sessioni?
come cancello le sessioni?
come rinomino la chat nel database?
come archivio le conversazioni dei clienti?
dove salvo la sessione dell'utente?
come elimino una chat dal mio programma?
come cambio la cartella dei log?
come faccio un browser in python?
come cambio il tema dell'app?
come metto il tema scuro nel sito?
dove cambio il colore del pulsante?
come aggiungo una modalità scura alla pagina?
come cambio la lingua del sito?
dove metto la password del database?
come cripto le password degli utenti?
come mando le notifiche push agli utenti?
come aggiungo le notifiche al mio progetto?
dove salvo la memoria della sessione?
come libero la memoria in C?
come collego Google Calendar alla mia app?
come collego il database al sito?
come faccio una pagina delle impostazioni?
dove metto le impostazioni del server?
come creo una fattura in PDF con Python?
dove metto il metodo di pagamento Stripe?
come gestisco l'abbonamento degli utenti?
come elimino l'account di un utente dal database?
come faccio eliminare l'account agli utenti?
come carico una foto sul server?
come allego un file a una mail con Python?
come scarico i dati da un'API?
come esporto i dati in CSV?
come faccio la verifica in due passaggi nel mio sito?
come metto un PIN alla mia app?
come faccio il logout?
come aggiungo il logout alla pagina?
come registro la voce dal microfono in JavaScript?
come uso il microfono nel browser?
come cambio il browser predefinito?
come apro un file dal terminale?
come cambio i permessi di un file?
come do i permessi di root?
come cambio i permessi della cartella?
come cancello una cartella dal terminale?
come cambio cartella nel terminale?
come faccio una barra laterale nel sito?
come faccio un pannello di amministrazione?
dove vedo le modifiche su GitHub?
come annullo le modifiche con git?
come rinomino un file da terminale?
come elimino le modifiche non salvate?
come collego il PC al server via SSH?
come trovo i file grandi nel terminale?
come faccio partire un programma in background?
come fermo un programma rimasto in background con PowerShell?
come apro un nuovo progetto in Visual Studio?
come condivido la sessione tra due pagine PHP?
come salvo la chat degli utenti nel database?
come cancello le chat vecchie dal database?
come cerco nelle chat dei clienti?
come faccio una nuova chat nella mia app?
come metto un limite ai messaggi?
come cambio l'email nel form?
dove cambio il nome del progetto?
come cambio voce nel menu del sito?
dove aggiungo una voce al menu?
come faccio l'upgrade di npm?
dove trovo la documentazione di FastAPI?"""
# Trovate passando 99.610 frasi raccolte: due cose in una, il verso contrario, una chat che non c'e' piu'.
CONTRARIE = """Come si fa il pesto? Rinomina questa chat Pesto
dove cambio la voce? E poi scrivi una mail a Verdolini
come cambio la voce del menu?
come tolgo la voce di Jack?
come spengo il microfono?
come elimino una chat temporanea?
come elimino tutti i progetti in Jack?
dove trovo le chat eliminate in Jack?
come esco da qui?
come cancello tutte le modifiche in Jack Code?
come tolgo la password?"""


def frasi() -> None:
    for righe, code in ((CODE, True), (CHAT, False), (DI_JACK, False), (CODE_DI_JACK, True)):
        storte = [(s, nome, p.nome if p else None) for s, nome in (r.split("|") for r in righe.splitlines()) if (p := guida_pulsanti.chiede(s, code)) is None or p.nome != nome]
        ver(not storte, f"{len(righe.splitlines())} domande su dove sta una cosa di Jack, {'in Jack Code' if code else 'nella chat'}", storte)
    for righe, code in ((NO_CHAT, False), (NO_CODE, True), (CON_JACK, False), (CON_JACK_CODE, True), (CONTRARIE, False)):
        storte = [(s, p.nome) for s in righe.splitlines() if (p := guida_pulsanti.chiede(s, code))]
        ver(not storte, f"{len(righe.splitlines())} che ci somigliano e parlano d'altro, {'in Jack Code' if code else 'nella chat'}", storte)
    prima = [{"role": "user", "content": "come silenzio un gruppo su whatsapp?"}, {"role": "assistant", "content": "Apri il gruppo e tocca il nome."}]
    ver(not any(guida_pulsanti.chiede(s, False, history=prima) for s in ("come apro una nuova chat?", "dove trovo le impostazioni?", "dove cambio la voce?", "come allego un file?")), "dopo aver parlato di WhatsApp, le impostazioni sono quelle di WhatsApp")
    # «Nell'app» e «qui», quando si parlava dell'app di un altro: usciva «Disdici» di Jack a chi chiedeva della palestra (27/12/2026).
    detta = lambda x: [{"role": "user", "content": x}, {"role": "assistant", "content": "Dimmi che cosa ti serve."}]  # noqa: E731
    loro = [(x, s) for x, domande in (("mi sono iscritta in palestra e mi hanno fatto scaricare la loro app", ("dove vedo il mio abbonamento nell'app", "come disdico l'abbonamento nell'app", "come faccio a uscire dall'account nell'app", "come elimino l'account nell'app")),
                                      ("ho aperto l'app della mia banca e non capisco niente", ("dove cambio il pin qui", "ok e dove trovo le ricevute nell'app")), ("come silenzio un gruppo su whatsapp?", ("e dove trovo le notifiche nell'app", "dove cambio la lingua qui")))
            for s in domande if guida_pulsanti.chiede(s, False, history=detta(x))]
    ver(not loro, "«nell'app» e «qui» dopo aver parlato dell'app di un altro: risponde l'AI", loro)
    sue = [s for s in ("come disdico l'abbonamento a Jack?", "come elimino il mio account di Jack?", "Jack, dove cambio la tua voce?") if not guida_pulsanti.chiede(s, False, history=detta("ho aperto l'app della mia banca e non capisco niente"))]
    ver(not sue and guida_pulsanti.chiede("dove cambio il tema nell'app", False), "ma chi dice Jack, o non ha parlato d'altro, riceve la risposta giusta", sue)
    come_sta()
    # il pulsante sotto una risposta su Jack
    strada = "Vai in **Impostazioni › Voce** e scegli quella che ti piace."
    ver(guida_pulsanti.detto(strada).passi == guida_pulsanti._imp("voce") and guida_pulsanti.detto("Impostazioni › Voce oppure Impostazioni › Aspetto") is None and guida_pulsanti.detto("Apri le impostazioni.") is None,
        "una risposta che nomina una sezione sola si puo' far vedere")
    storia = [{"role": "user", "content": "Jack, che voci hai?"}, {"role": "assistant", "content": strada}]
    ver(guida_pulsanti.capita(guida.MOSTRAMI, storia, False).nome == "detto: voce", "toccando «Mostrami dove cliccare»")
    altra = [{"role": "user", "content": "come cambio la voce su TikTok?"}, {"role": "assistant", "content": strada}]
    ver(guida_pulsanti.capita(guida.MOSTRAMI, altra, False) is None, "ma non le impostazioni di un'altra app")
    nomi = [p.nome for p in guida_pulsanti.POSTI]
    ver(len(set(nomi)) == len(nomi) and all(p.passi and p.dice and p.certo in ("", "sempre", "solo", "qui") and p.dove in ("", "code", "chat") for p in guida_pulsanti.POSTI), "i posti sono scritti bene")
    inizio = time.perf_counter()
    for _ in range(3):
        for s in (NO_CHAT + "\n" + NO_CODE).splitlines():
            guida_pulsanti.chiede(s, False)
    ver(time.perf_counter() - inizio < 3, "e riconoscerle non si sente", time.perf_counter() - inizio)
    lunga = "dove " + "come posso cambiare " * 6 + "la voce"
    inizio = time.perf_counter()
    guida_pulsanti.chiede(lunga, False)
    ver(time.perf_counter() - inizio < .3, "nemmeno con una frase fatta apposta")


def come_sta() -> None:
    """La strada giusta dipende da chi chiede: dove il pulsante non c'e' Jack lo dice, e non indica niente (27/12/2026)."""
    di, dette = {p.nome: p for p in guida_pulsanti.POSTI}, set()
    veri = [(m, n, getattr(m, n)) for m, n in ((storage, "ottieni_conversazione"), (piani, "ammette"), (piani, "dal_team"), (piani, "prova_attiva"), (pagamenti, "stato"), (team_pagamenti, "paga_team"))]
    conto = lambda ab=None, cliente=False: lambda u, letti=None: {"abbonamento": ab, "cliente": cliente}  # noqa: E731
    ab = lambda **k: {"piano_ora": "plus", "disdetto": False, "in_prova": False, "rinnovo": "27 gennaio", "termina": "", **k}  # noqa: E731

    def lui(nome, in_code=False, telefono=False, pc=True, chat=None, code=True, team=False, paga=False, prova=None, soldi=None, privata=None):
        storage.ottieni_conversazione = lambda u, c: {"id": c, **(chat or {})}
        piani.ammette, piani.dal_team, piani.prova_attiva = lambda u, f: code, lambda u: team, lambda u: prova
        pagamenti.stato, team_pagamenti.paga_team = soldi or conto(), lambda u: paga
        segno = temporanee.ADESSO.set(privata)
        try:
            p = guida_pulsanti.per_lui(di[nome], "lia", "c1", in_code, telefono, pc)
        finally:
            temporanee.ADESSO.reset(segno)
        dette.add(p.dice)
        return p, guida_pulsanti.risposta(p, "it")
    try:
        for nome in ("terminale", "browser", "modifiche", "file", "attivita", "pannello"):
            (p, t), (q, _) = lui(nome, in_code=True, telefono=True), lui(nome, in_code=True)
            ver(not p.passi and "al computer" in t and q == di[nome], f"dal telefono «{nome}»: si dice che sta al computer, senza indicare niente; al computer si indica", t)
        ver(all(lui(n, in_code=True, telefono=True)[0] == di[n] for n in ("permessi", "computer", "cartella")), "permessi, computer e cartella ci sono anche sul telefono")
        p, t = lui("cartella", in_code=True, pc=False)
        ver("prima colleghi il tuo PC" in t and p.passi[-1].dove.startswith('#code-luogo [data-chip="collega"] | '), "senza un PC la cartella non si sceglie: prima si collega", (t, p.passi[-1]))
        p, t = lui("ehi jack", telefono=True)
        ver("Solo sul computer" in t and [x.dove for x in p.passi] == ["#btn-voce"], "«Ehi Jack» dal telefono: il pulsante della voce", t)
        # una chat temporanea, bloccata, fissata
        for code, voce, com_e in ((False, "Chiudi e cancella", {}), (True, "Chiudi e cancella", {}), (True, "Butta via", {"copia": True}), (False, "Chiudi la parentesi", {"padre": "c0"})):
            p, t = lui("elimina chat", in_code=code, privata={"chat": "c1", **com_e})
            ver(voce in t and voce in p.passi[-1].dove, f"una temporanea si elimina con «{voce}»", t)
        ver(all((r := lui(n, privata={"chat": "c1"}))[0].passi == () and "temporanea" in r[1] for n in ("archivia chat", "rinomina chat", "condividi chat", "scarica chat", "fissa chat", "blocca chat")), "e il resto li' non c'e': lo dice")
        ver(lui("blocca chat", chat={"locked": True})[0].passi == () and lui("blocca chat")[0] == di["blocca chat"], "gia' bloccata: non le toglie il PIN")
        ver(lui("fissa chat", chat={"pinned": True})[0].passi == () and lui("fissa chat", chat={"locked": True})[0] == di["fissa chat"], "gia' fissata: non la toglie da li'")
        ver(not any(v in x.dove for n in ("blocca chat", "fissa chat") for x in di[n].passi for v in ("Rimuovi",)), "e la voce contraria non si indica mai")
        # l'abbonamento
        ver(lui("disdici", soldi=conto(ab()))[0] == di["disdici"], "chi e' abbonato trova «Disdici»")
        p, t = lui("disdici", soldi=conto(ab(disdetto=True, termina="27 gennaio")))
        ver(not p.passi and "già disdetto" in t and "27 gennaio" in t, "chi ha gia' disdetto lo sa, e non viene portato su «Riattiva»", t)
        p, t = lui("disdici", soldi=conto(ab(disdetto=True, in_prova=True, termina="2 gennaio")))
        ver(not p.passi and "la prova gratuita finisce il 2 gennaio" in t, "anche se era in prova", t)
        p, t = lui("disdici", soldi=conto(ab(disdetto=True, termina="2 gennaio")), paga=True)
        ver(not p.passi and "Plus non si rinnova più e resta attivo fino al 2 gennaio" in t, "o e' passato al Team", t)
        p, t = lui("disdici", soldi=conto(ab(in_prova=True)))
        ver(p.passi == di["disdici"].passi and "prima del 27 gennaio" in t, "abbonato durante la prova: fino a quando non paga niente", t)
        p, t = lui("disdici", prova={"fino": "2027-01-02T10:00:00+00:00"})
        ver(not p.passi and "finisce da sola il 2 gennaio" in t, "in prova e basta: non c'e' niente da disdire", t)
        ver("quello del Team" in lui("disdici", paga=True)[1] and "sei in un Team" in lui("disdici", team=True)[1] and "Non hai abbonamenti attivi" in lui("disdici")[1], "nel Team, o senza niente")
        ver(lui("fatture", soldi=conto(ab()))[0] == di["fatture"], "le fatture di chi e' abbonato")
        p, t = lui("fatture", soldi=conto(cliente=True))
        ver("Fatture e carta" in t and p.passi == guida_pulsanti._imp("assistenza"), "di chi lo era", t)
        ver("Non hai ancora fatto pagamenti" in lui("fatture")[1] and "quello del Team" in lui("fatture", paga=True)[1], "e di chi non ha mai pagato")
        p, t = lui("jack code", code=False)
        ver("dal piano Plus in su" in t and p.passi == guida_pulsanti._imp("abbonamento") and lui("jack code")[0] == di["jack code"], "Jack Code per chi non ce l'ha: i piani", t)
        p, t = lui("connettori", code=False)
        ver("dal piano Plus in su" in t and p.passi == guida_pulsanti._imp("abbonamento") and lui("connettori")[0] == di["connettori"], "i connettori per chi non li ha: i piani", t)
        ver(set(guida_pulsanti.ALTRIMENTI.values()) - dette == {guida_pulsanti.ALTRIMENTI["comincia"], guida_pulsanti.ALTRIMENTI["poi la cartella"]}, "ogni frase serve a qualcuno", set(guida_pulsanti.ALTRIMENTI.values()) - dette)
        ver("{}" not in "".join(guida_pulsanti.risposta(p, "it") for p in guida_pulsanti.POSTI), "nessuna frase resta coi buchi")
    finally:
        for m, n, f in veri:
            setattr(m, n, f)


# ------------------------------------------------------------------ la pagina
FINTI = r"""(() => {
  const J = (d, s = 200) => new Response(JSON.stringify(d), { status: s, headers: { "Content-Type": "application/json" } });
  const su = { "/api/code/pc": { pc: [{ id: "p1", nome: "PC", acceso: true, versione: "25" }] }, "/api/code/file": { file: [], cartelle: [] }, "/api/code/modifiche": { file: [] },
               "/api/code/editor": { ok: true, attivita: [], voci: [], file: [], testo: "" }, "/api/code/schermo": { img: "", h: "x" } };
  const vera = window.fetch;
  const abbonamento = { piano: "plus", piano_ora: "plus", prezzo: 20, rinnovo: "27 gennaio", annuale: false };
  window.fetch = async (u, o) => {
    const via = String(u?.url || u).replace(location.origin, "").split("?")[0];
    if (window.__pc && su[via]) return J(su[via]);
    const r = await vera(u, o);
    if (via !== "/api/whoami" || !r.ok) return r;
    const d = await r.json();
    return J({ ...d, pagamenti: { ...d.pagamenti, abbonamento } }); // uno abbonato: «Disdici» e «Carta e fatture» compaiono solo cosi'
  };
  window.__detti = []; window.__misure = [];
  (function giro() { const m = innerWidth + "x" + innerHeight; if (window.__misure.at(-1) !== m) window.__misure.push(m); requestAnimationFrame(giro); })();
})()"""
# Il disegno e' quello vero; in piu' si tiene quello che dice, e dove.
PRONTA = """(async () => {
  document.documentElement.dataset.animazioni = "off";
  for (const x of document.querySelectorAll("#novita, dialog.novita, .overlay-conferma")) x.remove();
  if (!window.JackSegno) await new Promise((ok) => { const s = document.createElement("script"); s.src = %s; s.onload = ok; document.head.append(s); });
  const vero = window.JackSegno.disegno;
  window.JackSegno.disegno = (J) => { const g = vero(J), m = g.mostra; g.mostra = (o) => { const r = m(o); window.__detti.push({ testo: o.testo, perche: o.perche, passo: o.passo, fallo: o.fallo, tinta: o.tinta, ok: r.ok }); return r; }; return g; };
  return document.querySelector("#novita") ? "il giro delle novita' e' ancora li'" : "ok";
})()"""
DOVE = """(() => { const el = window.GuidaJack.qui; if (!el) return null; const r = el.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2, su = document.elementFromPoint(x, y);
  return { x, y, w: r.width, h: r.height, n: window.__detti.length, detto: window.__detti.at(-1), scritta: (el.textContent || el.getAttribute("aria-label") || el.title || "").replace(/\\s+/g, " ").trim().slice(0, 60),
    suo: !!su && (el === su || el.contains(su) || su.contains(el)), dentro: x > 0 && y > 0 && x < innerWidth && y < innerHeight, chi: el.id || el.className }; })()"""
CHIUDI = """(async () => { window.GuidaJack.basta(); const fine = performance.now() + 2500, pausa = () => new Promise((f) => setTimeout(f, 30));
  document.body.dispatchEvent(new MouseEvent("mousedown", { bubbles: true }));
  const imp = document.getElementById("imp");
  if (imp && !imp.hidden) { imp.querySelector("[data-imp-chiudi]").click(); while (!imp.hidden && performance.now() < fine) await pausa(); }
  document.querySelector("#pannello-pc:not([hidden]) .pp-chiudi")?.click();
  if (!JACK_COMPUTER) chiudiSidebar();
  if (window.__conv && conversazioneAttivaId !== window.__conv) { await apriConversazione(window.__conv); if (!JACK_COMPUTER) chiudiSidebar(); }
  await pausa(); window.__detti.length = 0; return [imp?.hidden, document.querySelector(".sidebar")?.className]; })()"""


class Pagina:
    def __init__(self, s, dito: bool):
        self.s, self.dito = s, dito

    async def clic(self, x, y):
        if self.dito:
            await self.s.manda("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y}])
            await self.s.manda("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
            return
        for tipo in ("mouseMoved", "mousePressed", "mouseReleased"):
            await self.s.manda("Input.dispatchMouseEvent", type=tipo, x=x, y=y, button="none" if tipo == "mouseMoved" else "left", clickCount=0 if tipo == "mouseMoved" else 1)

    async def foto(self, nome):
        if FOTO:
            import base64
            r = await self.s.manda("Page.captureScreenshot", format="png")
            (pathlib.Path(FOTO) / f"{nome}.png").write_bytes(base64.b64decode(r["data"]))

    async def chiedi(self, p, lingua="it"):
        await self.s.valuta(f"window.dispatchEvent(new CustomEvent('jack-guida', {{ detail: {json.dumps(guida_pulsanti.da_mostrare(p, lingua))} }}))")

    async def indicato(self, dopo=0, secondi=6.0):
        """Il pulsante col riquadro, quando e' uno nuovo."""
        fine = time.monotonic() + secondi
        while time.monotonic() < fine:
            d = await self.s.valuta(DOVE)
            if d and d.get("n", 0) > dopo:
                return d
            await asyncio.sleep(.03)
        return None

    async def percorri(self, p, foto="") -> tuple[list, str]:
        """Segue la guida cliccando dove dice, fino all'ultimo passo (che non si clicca se ha una conseguenza)."""
        await self.chiedi(p)
        visti, n = [], 0
        for giro in range(len(p.passi) + 2):
            d = await self.indicato(n)
            if not d:
                return visti, f"dopo {len(visti)} passi non indica niente"
            n, fine = d["n"], time.monotonic() + 2.5
            while time.monotonic() < fine:   # il menu sta ancora entrando, o la pagina sta scorrendo fin li': si clicca quando e' fermo, come farebbe chiunque
                await asyncio.sleep(.08)
                prima, d = d, await self.s.valuta(DOVE) or d
                if d["dentro"] and d["suo"] and (d["x"], d["y"]) == (prima["x"], prima["y"]):
                    break
            visti.append((d["detto"]["testo"], d["scritta"], d["detto"]["passo"]))
            if foto:
                await asyncio.sleep(.35)
                await self.foto(f"{foto}-{giro + 1}")
            if not d["detto"]["ok"] or not d["dentro"] or not d["suo"] or d["w"] < 4 or d["h"] < 4:
                return visti, f"il pulsante non si puo' premere: {d}"
            conta = re.fullmatch(r"(\d+)/(\d+)", d["detto"]["passo"] or "1/1")
            if conta[1] == conta[2]:
                return visti, ""
            await self.clic(d["x"], d["y"])
        return visti, "non finisce mai"


async def percorsi(b, server, dito: bool, code: bool, solo=None, s=None) -> None:
    from app import auth
    s = s or await b.scheda()
    if dito:
        await s.manda("Emulation.setDeviceMetricsOverride", width=390, height=844, deviceScaleFactor=2, mobile=True)
        await s.manda("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
    await s.manda("Page.addScriptToEvaluateOnNewDocument", source=FINTI + (";window.__pc = true;" if code else ""))
    await s.apri(server["indirizzo"] + ("/code" if code else f"/chat?c={server['conv']}"), {auth.COOKIE_NAME: auth.create_session_token("lia", "questo")}, 1.2,
                 "typeof statoAccount !== 'undefined' && statoAccount.username && window.GuidaJack")
    pronta = await s.valuta(PRONTA % json.dumps(f"{guida_pulsanti.SEGNO}?v={guida_pulsanti.impronta()}"))
    ver(pronta == "ok", f"la pagina e' pronta ({'telefono' if dito else 'computer'}{', Jack Code' if code else ''})", (pronta, s.errori))
    pag, di_fila = Pagina(s, dito), 0
    await s.valuta(f"window.__conv = {json.dumps('' if code else server['conv'])}; window.__misure.length = 0")
    for p in guida_pulsanti.POSTI:
        if p.dove == ("chat" if code else "code") or code and p.dove != "code" or solo and p.nome not in solo:
            continue
        await s.valuta(CHIUDI)
        if di_fila >= 5:
            ver(False, "cinque di fila non vanno: mi fermo qui")
            break
        if p.nel_browser:   # «Scarica l'app» non c'e' sul Jack di prova (127.0.0.1), come dentro l'app
            await s.valuta("window.dentroApp = () => true")
            await pag.chiedi(p)
            ver(await pag.indicato(secondi=1) is None, f"nell'app non si indica «{p.nome}», che li' non c'e'")
            await s.valuta("window.dentroApp = () => false")
            continue
        visti, guasto = await pag.percorri(p, foto=f"{'t' if dito else 'c'}-{p.nome.replace(' ', '-').replace(chr(39), '')}" if FOTO else "")
        di_fila = di_fila + 1 if guasto else 0
        if dito and (strane := [m for m in await s.valuta("window.__misure.splice(0)") if m != "390x844"]):   # uno che sporge, sul telefono fa rimpicciolire tutta la pagina
            guasto = guasto or f"la pagina e' diventata piu' larga dello schermo: {strane}"
        ver(not guasto, f"{'telefono' if dito else 'computer'}: {p.nome} · " + " → ".join(t for t, _, _ in visti), f"{guasto} | {visti} | {s.errori[-2:]}")
    ver(not s.errori, "nessun errore nella pagina", s.errori[:4])


async def strade(b, server, s=None) -> None:
    """Quello che succede davvero: «Portami lì», il menu che si richiude, la x, un messaggio nuovo, chi va per la sua strada."""
    from app import auth
    s = s or await b.scheda()
    await s.manda("Page.addScriptToEvaluateOnNewDocument", source=FINTI)
    await s.apri(server["indirizzo"] + f"/chat?c={server['conv']}", {auth.COOKIE_NAME: auth.create_session_token("lia", "questo")}, 1.2,
                 "typeof statoAccount !== 'undefined' && statoAccount.username && window.GuidaJack")
    await s.valuta(PRONTA % json.dumps(f"{guida_pulsanti.SEGNO}?v={guida_pulsanti.impronta()}"))
    pag = Pagina(s, False)
    await s.valuta(f"window.__conv = {json.dumps(server['conv'])}")
    di = {p.nome: p for p in guida_pulsanti.POSTI}

    def scritto(n) -> str:
        return n.get("nodeValue", "") + "".join(map(scritto, n.get("children", [])))

    async def pezzo(quale):
        """Il centro di un pulsante della nuvoletta: sta in un pezzo chiuso della pagina, che la pagina non vede."""
        radice = (await s.manda("DOM.getDocument", depth=-1, pierce=True))["root"]
        coda = [radice]
        while coda:
            n = coda.pop()
            attr = dict(zip(n.get("attributes", [])[::2], n.get("attributes", [])[1::2]))
            if n["nodeName"] == "BUTTON" and quale in (attr.get("class"), scritto(n)):
                try:
                    q = (await s.manda("DOM.getBoxModel", nodeId=n["nodeId"]))["model"]["border"]
                    return sum(q[::2]) / 4, sum(q[1::2]) / 4
                except RuntimeError:
                    pass
            coda += [*n.get("children", []), *n.get("shadowRoots", []), *([n["contentDocument"]] if "contentDocument" in n else [])]
        return None

    async def premi(quale) -> bool:
        fine = time.monotonic() + 3
        while time.monotonic() < fine:
            if dove := await pezzo(quale):
                await asyncio.sleep(.35)   # la nuvoletta arriva dolcemente
                await pag.clic(*(await pezzo(quale) or dove))
                return True
            await asyncio.sleep(.08)
        return False

    stato = "({ attiva: window.GuidaJack.attiva, imp: !document.getElementById('imp').hidden, menu: !!document.getElementById('menu-contestuale'), segno: !!document.querySelector('[popover=manual]:popover-open') })"

    # «Portami lì»: fa lui i clic fino alla voce, e li' si ferma
    await s.valuta(CHIUDI)
    await pag.chiedi(di["voce"])
    d = await pag.indicato()
    ver(d["detto"]["fallo"] == "Portami lì" and await premi("Portami lì"), "nella nuvoletta c'e' «Portami lì»", d)
    arrivato = await s.finche("window.__detti.at(-1)?.testo === 'Scegli qui la voce'", 6)
    d = await s.valuta(DOVE)
    ver(arrivato and d["suo"] and d["dentro"] and (await s.valuta(stato))["imp"], "e porta fino alla voce, che si sceglie da se'", (d, await s.valuta(stato)))
    ver(d["detto"]["fallo"] == "" and not await s.valuta("!!document.querySelector('.imp-foglio')"), "l'ultimo clic resta suo", d)

    # «Portami lì» non fa mai un clic che ha una conseguenza
    await s.valuta(CHIUDI)
    await pag.chiedi(di["elimina chat"])
    await pag.indicato()
    await premi("Portami lì")
    ver(await s.finche("window.__detti.at(-1)?.testo === 'Clicca «Elimina»'", 5) and (await s.valuta(stato))["menu"], "«Elimina» lo indica e basta", await s.valuta("window.__detti"))
    await asyncio.sleep(.5)
    ver(not await s.valuta("!!document.querySelector('.overlay-conferma:not([hidden])')") and await s.valuta("!!conversazioni.find((c) => c.id === window.__conv)"), "e la chat e' ancora li'")

    # il menu si richiude da solo, o con Esc: torna a quello che lo riapre
    await s.valuta(CHIUDI)
    await pag.chiedi(di["tema"])
    d = await pag.indicato()
    await asyncio.sleep(.3)
    d = await s.valuta(DOVE)
    await pag.clic(d["x"], d["y"])
    ver(await s.finche("window.__detti.at(-1)?.testo === 'Clicca «Impostazioni»'", 5), "aperto il menu si passa al suo pulsante")
    await s.valuta("chiudiMenu()")
    ver(await s.finche("window.__detti.at(-1)?.testo === 'Clicca «Lia»'", 6), "richiuso, si torna a quello che lo riapre", await s.valuta("window.__detti.map((x) => x.testo)"))

    # chi va per la sua strada (Impostazioni aperte da un'altra parte) si ritrova il passo giusto
    await s.valuta("window.JackImpostazioni?.apri ? window.JackImpostazioni.apri('aspetto') : apriImpostazioni('aspetto')")
    ver(await s.finche("window.__detti.at(-1)?.testo === 'Scegli qui il tema'", 6), "chi ci arriva da un'altra strada trova il riquadro gia' sul tema", await s.valuta("window.__detti.map((x) => x.testo)"))

    # la x
    await s.valuta(CHIUDI)
    await pag.chiedi(di["voce"])
    await pag.indicato()
    ver(await premi("x") and await s.finche("!window.GuidaJack.attiva", 3) and await s.finche(f"!{stato}.segno", 2), "la x la chiude, e non resta niente nella pagina", await s.valuta(stato))

    # scritta nella casella, dall'inizio alla fine: la risposta, il riquadro; un messaggio nuovo la chiude
    await s.valuta(CHIUDI)
    await s.valuta("(() => { const c = document.getElementById('input-messaggio'); c.value = 'dove cambio la voce?'; c.dispatchEvent(new Event('input', { bubbles: true })); document.getElementById('form-invio').requestSubmit(); })()")
    ver(await s.finche("[...document.querySelectorAll('#messaggi .riga.jack')].at(-1)?.textContent.includes('Impostazioni › Voce')", 12), "la risposta e' la strada, a parole")
    ver(await s.finche("window.GuidaJack.attiva && window.__detti.at(-1)?.testo === 'Clicca «Lia»'", 6), "e il riquadro parte da se'", await s.valuta("window.__detti"))
    if FOTO:
        await asyncio.sleep(.6)
        await pag.foto("scritta")
    await s.finche("!inviandoOra", 8)
    await s.valuta("(() => { const c = document.getElementById('input-messaggio'); c.value = 'grazie'; c.dispatchEvent(new Event('input', { bubbles: true })); document.getElementById('form-invio').requestSubmit(); })()")
    ver(await s.finche("!window.GuidaJack.attiva", 3), "un messaggio nuovo la chiude")
    ver(not s.errori, "nessun errore nella pagina", s.errori[:4])


ATTIVA = "window.GuidaJack.attiva"
SEGNO_SU = "!!document.querySelector('[popover=manual]:popover-open')"
TRE_PUNTINI = "(() => { const v = [...document.querySelectorAll('.voce-conversazione')].find((x) => x.dataset.id === %s); v.querySelector('.btn-altro').click(); })()"


async def casi(b, server) -> None:
    """Quello che va storto: ogni caso qui una volta indicava il pulsante sbagliato, o restava acceso (27/12/2026)."""
    from app import auth
    conv, altra = server["conv"], storage.crea_conversazione("lia")["id"]
    for chi, x in (("user", "Rileggi il contratto della casa"), ("assistant", "Ecco i tre punti da guardare.")):
        storage.salva_messaggio(altra, chi, x)
    storage.aggiorna_titolo_automatico(altra, "Contratto della casa")
    di = {p.nome: p for p in guida_pulsanti.POSTI}
    entrata = {auth.COOKIE_NAME: auth.create_session_token("lia", "questo")}
    pronta = "typeof statoAccount !== 'undefined' && statoAccount.username && window.GuidaJack"
    segno = PRONTA % json.dumps(f"{guida_pulsanti.SEGNO}?v={guida_pulsanti.impronta()}")

    async def nuova(via, mia=""):
        s = await b.scheda()
        await s.manda("Page.addScriptToEvaluateOnNewDocument", source=FINTI)
        await s.apri(server["indirizzo"] + via, entrata, 1.2, pronta)
        await s.valuta(segno)
        await s.valuta(f"window.__conv = {json.dumps(mia)}")
        return s, Pagina(s, False)

    async def tasto(s, nome, codice):
        for tipo in ("rawKeyDown", "keyUp"):
            await s.manda("Input.dispatchKeyEvent", type=tipo, key=nome, code=nome, windowsVirtualKeyCode=codice)

    async def daccapo(s, pag, p):
        await s.valuta(CHIUDI)
        await pag.chiedi(p)
        return await pag.indicato()

    # da pagina appena aperta le Impostazioni partono da Account, che ha una riga con lo stesso nome: e' solo la porta
    s, pag = await nuova(f"/chat?c={conv}", conv)
    for nome in ("verifica in due passaggi", "pin"):
        await s.valuta(CHIUDI)
        visti, guasto = await pag.percorri(di[nome])
        dove = await s.valuta("document.querySelector('#imp-nav [aria-current]')?.dataset.sezione")
        ver(not guasto and dove == "privacy", f"«{nome}» si cambia in Privacy e sicurezza, e si arriva li'", (guasto, dove, visti))

    # il menu di un'altra chat: li' «Elimina» eliminerebbe quella
    await daccapo(s, pag, di["elimina chat"])
    await s.valuta(TRE_PUNTINI % json.dumps(altra))
    await asyncio.sleep(1.2)
    com_e = await s.valuta(f"({{ menu: document.getElementById('menu-contestuale')?.dataset.conv, attiva: {ATTIVA}, li: !!window.GuidaJack.qui?.closest('#menu-contestuale'), detto: window.__detti.at(-1)?.testo }})")
    ver(com_e.get("menu") == altra and com_e["attiva"] and not com_e.get("li") and "Elimina" not in com_e["detto"], "nel menu di un'altra chat non indica «Elimina»", com_e)
    await s.valuta("chiudiMenu()")
    await s.finche(ATTIVA + " && window.GuidaJack.qui && !document.getElementById('menu-contestuale')", 4)
    await s.valuta(TRE_PUNTINI % json.dumps(conv))
    ver(await s.finche("window.__detti.at(-1)?.testo === 'Clicca «Elimina»' && window.GuidaJack.qui?.closest('#menu-contestuale')", 5), "nel suo si'", await s.valuta("window.__detti.map((x) => x.testo)"))
    await daccapo(s, pag, di["elimina chat"])
    await s.valuta(f"apriConversazione({json.dumps(altra)})")
    ver(await s.finche(f"!{ATTIVA} && !{SEGNO_SU}", 5), "aperta un'altra chat il riquadro se ne va", await s.valuta("window.__detti.map((x) => x.testo)"))
    await daccapo(s, pag, di["voce"])
    await s.valuta(f"apriConversazione({json.dumps(altra)})")
    await asyncio.sleep(1)
    ver(await s.valuta(ATTIVA), "ma quello che non parla di una chat resta")

    # le Impostazioni chiuse quando ci si e' arrivati: ha gia' visto dov'e'
    await s.valuta(CHIUDI)
    visti, guasto = await pag.percorri(di["voce"])
    quanti = await s.valuta("window.__detti.length")
    await s.valuta("document.querySelector('#imp [data-imp-chiudi]').click()")
    ver(not guasto and await s.finche(f"!{ATTIVA} && !{SEGNO_SU}", 5) and await s.valuta("window.__detti.length") == quanti, "chiuse le Impostazioni non ricomincia da capo", (guasto, await s.valuta("window.__detti.map((x) => x.testo)")))

    # Esc: dalla casella la manda via; con un menu aperto chiude il menu, e il riquadro torna su quello che lo riapre
    await daccapo(s, pag, di["voce"])
    await s.valuta("document.getElementById('input-messaggio').focus()")
    await tasto(s, "Escape", 27)
    ver(await s.finche(f"!{ATTIVA} && !{SEGNO_SU}", 3), "Esc la manda via")
    d = await daccapo(s, pag, di["tema"])
    await asyncio.sleep(.4)
    d = await s.valuta(DOVE) or d
    await pag.clic(d["x"], d["y"])
    await s.finche("window.__detti.at(-1)?.testo === 'Clicca «Impostazioni»'", 5)
    await tasto(s, "Escape", 27)
    ver(await s.finche(f"!document.getElementById('menu-contestuale') && {ATTIVA} && window.__detti.at(-1)?.testo === 'Clicca «Lia»'", 6), "con un menu aperto Esc chiude quello", await s.valuta("window.__detti.map((x) => x.testo)"))

    # un messaggio che non passa dalla casella; e uno che era gia' in fila, scritto prima
    await daccapo(s, pag, di["voce"])
    await s.valuta("window.mandaRispostaRapida('grazie')")
    ver(await s.finche(f"!{ATTIVA}", 3), "toccata una risposta pronta, si parla d'altro")
    await s.finche("!inviandoOra", 12)
    await daccapo(s, pag, di["voce"])
    await s.valuta("codaMessaggi.push({ testo: 'grazie', files: [], chat: conversazioneAttivaId }), svuotaCodaMessaggi()")
    await asyncio.sleep(.6)
    ver(await s.valuta("[inviandoOra || codaMessaggi.length === 0, " + ATTIVA + "]") == [True, True], "un messaggio che era gia' in fila non la chiude")
    await s.finche("!inviandoOra", 12)

    # «Disdici» ha un nome suo: accanto c'e' «Carta e fatture», e l'ordine cambia
    await s.valuta(CHIUDI)
    visti, guasto = await pag.percorri(di["disdici"])
    ver(not guasto and await s.valuta("window.GuidaJack.qui?.id") == "btn-disdici", "«Disdici» e' proprio lui", (guasto, visti))
    ver(not s.errori, "nessun errore nella pagina", s.errori[:4])

    # una chat temporanea: nel suo menu «Elimina» non c'e'
    await s.valuta(CHIUDI)
    await s.valuta("document.getElementById('btn-nuova-chat').click()")
    await s.finche("document.body.classList.contains('chat-vuota') && !document.getElementById('btn-temporanea').hidden", 5)
    await s.valuta("document.getElementById('btn-temporanea').click()")
    await s.finche("JackTemporanee.e(conversazioneAttivaId)", 5)
    await s.valuta("inviaMessaggio('grazie', []); 1")
    await s.finche("!inviandoOra && document.querySelectorAll('#messaggi .riga.jack').length", 15)
    quale = temporanee.ADESSO.set({"chat": "x"})
    try:
        p = guida_pulsanti.per_lui(di["elimina chat"], "lia", "x", False, False, False)
    finally:
        temporanee.ADESSO.reset(quale)
    await s.valuta("window.__conv = ''")
    visti, guasto = await pag.percorri(p)
    ver(not guasto and visti[-1][1] == "Chiudi e cancella", "una temporanea si chiude da «Chiudi e cancella»", (guasto, visti, s.errori[-2:]))

    # senza un PC la cartella non c'e' ancora: prima si collega
    s, pag = await nuova("/code")
    visti, guasto = await pag.percorri(guida_pulsanti.per_lui(di["cartella"], "lia", "", True, False, False))
    ver(not guasto and "Collega" in visti[-1][1] and await s.valuta("window.GuidaJack.qui?.dataset.chip") == "collega", "senza un PC la cartella comincia da «Collega»", (guasto, visti, s.errori[-2:]))
    ver(not s.errori, "nessun errore nella pagina, in Jack Code", s.errori[:4])


class Finta:
    """Una guida in corso in un sito, senza sito: capisce le parole come quella vera (guida.py)."""
    def __init__(self):
        from contextvars import copy_context
        self.contesto, self.domande, self.detti, self.finita = copy_context(), [], [], asyncio.Event()

    async def detto(self, testo):
        self.detti.append(testo)
        che = guida.parola(testo)
        if che == "basta":
            self.finita.set()
        if che:
            return "È in alto, a destra." if che == "trova" else ""
        if not guida.e_una_domanda(testo):
            return None
        await asyncio.sleep(.5)
        self.domande.append(f"**{testo}**\nNo, è gratis.")
        return "No, è gratis."


async def parole(b, server, s=None) -> None:
    """Mentre segui il riquadro in un sito: quello che scrivi o dici arriva subito alla guida, il resto si mette in fila."""
    from app import ai_router, auth, storage, voce
    vere, tr = ai_router.chat_completion, voce.trascrivi
    finte = []

    async def finta(history, chiesto, *a, conv_id_corrente="", username="", **k):
        if "guidami" not in chiesto:
            ai_router._evento("testo", "Va bene.")
            return {"reply": "Va bene.", "passi": [], "fonti": [], "azioni": []}
        g = Finta()
        finte.append(g)
        chi = (username or "lia", conv_id_corrente or conv)
        guida._IN_CORSO[chi] = g
        ai_router._evento("stato", "Segui il riquadro nella pagina")
        ai_router._evento("guida", "1")
        try:
            await asyncio.wait_for(g.finita.wait(), 60)
        finally:
            guida._IN_CORSO.pop(chi, None)
            ai_router._evento("guida", "")
        testo = "\n\n".join([*g.domande, "Fatto: sei arrivato."])
        ai_router._evento("testo", testo)
        return {"reply": testo, "passi": ["Segui il riquadro nella pagina"], "fonti": [], "azioni": []}

    async def capito(dati, nome="", lingua="auto", **k):
        return "non lo trovo"

    conv = storage.crea_conversazione("lia")["id"]
    storage.salva_messaggio(conv, "user", "ciao")
    storage.salva_messaggio(conv, "assistant", "Ciao!")
    storage.aggiorna_titolo_automatico(conv, "Prova")
    ai_router.chat_completion, voce.trascrivi = finta, capito
    s = s or await b.scheda()
    try:
        await s.manda("Page.addScriptToEvaluateOnNewDocument", source=FINTI)
        apri = lambda: s.apri(server["indirizzo"] + f"/chat?c={conv}", {auth.COOKIE_NAME: auth.create_session_token("lia", "questo")}, 1, "typeof statoAccount !== 'undefined' && statoAccount.username && window.GuidaJack")
        await apri()
        scrivi = lambda t: s.valuta("((t) => { const c = document.getElementById('input-messaggio'); c.value = t; c.dispatchEvent(new Event('input', { bubbles: true })); document.getElementById('form-invio').requestSubmit(); return [c.value, codaMessaggi.length, document.querySelector('.guida-tu')?.textContent || '']; })(" + json.dumps(t) + ")")
        vista = "({ tu: document.querySelector('.guida-tu')?.textContent, lui: document.querySelector('.guida-lui')?.textContent, fila: codaMessaggi.map((m) => m.testo), casella: document.getElementById('input-messaggio').value })"
        await scrivi("guidami su Netflix")
        ver(await s.finche("document.querySelector('.ragiona-frase')?.textContent.startsWith('Segui il riquadro')", 10), "la guida e' partita")
        r = await scrivi("devo pagare?")
        ver(r == ["", 0, "devo pagare?"], "la domanda si vede subito, e non va in fila", r)
        ver(await s.finche("document.querySelector('.guida-lui')?.textContent === 'No, è gratis.'", 15), "e la risposta le arriva sotto, con la guida ancora li'", await s.valuta(vista))
        if FOTO:
            await asyncio.sleep(.4)
            await Pagina(s, False).foto("parole")
        await scrivi("fatto")
        ver(await s.finche("!document.querySelector('.guida-detti')", 12) and finte[0].detti == ["devo pagare?", "fatto"], "«fatto» si vede nella pagina: in chat non resta niente", (await s.valuta(vista), finte[0].detti))
        await scrivi("Aggiungi un pulsante alla pagina")
        ver(await s.finche("codaMessaggi.length === 1", 12) and not await s.valuta("!!document.querySelector('.guida-detti')"), "un altro lavoro aspetta il suo turno in fila", await s.valuta(vista))
        await s.valuta("mandaVocale(new File([new Uint8Array(4000)], 'Vocale 3s.weba', { type: 'audio/webm' }))")
        ver(await s.finche("document.querySelector('.guida-lui')?.textContent === 'È in alto, a destra.'", 15) and (await s.valuta(vista))["tu"] == "non lo trovo", "detto a voce e' uguale", await s.valuta(vista))
        # la pagina si ricarica: chi riapre la chat puo' ancora parlarle
        await s.valuta("codaMessaggi.length = 0; aggiornaCodaMessaggio()")
        await apri()
        ver(await s.finche("inviandoOra && document.querySelector('.ragiona.vivo')", 8), "riaperta la chat, la guida e' ancora li'")
        await asyncio.sleep(.3)
        await scrivi("e' sicuro?")
        ver(await s.finche("document.querySelector('.guida-lui')?.textContent === 'No, è gratis.'", 15), "e risponde anche dopo", await s.valuta(vista))
        await scrivi("Poi fammi un riassunto")
        await s.finche("codaMessaggi.length === 1", 4)
        await scrivi("basta")
        ver(await s.finche("[...document.querySelectorAll('#messaggi .riga.jack')].some((r) => /devo pagare\\?[\\s\\S]*gratis[\\s\\S]*sei arrivato/.test(r.textContent))", 12), "alla fine le domande restano nella risposta", await s.valuta("document.getElementById('messaggi').innerText.slice(-500)"))
        ver(await s.finche("!codaMessaggi.length && [...document.querySelectorAll('#messaggi .riga.jack')].at(-1)?.textContent.includes('Va bene.')", 10) and await s.finche("!document.querySelector('.guida-detti')", 2),   # «basta» sfuma sul posto (160 ms)
            "e quello che era in fila parte", await s.valuta(vista))
        await s.finche("!inviandoOra", 5)
        ver(not s.errori, "nessun errore nella pagina", s.errori[:4])
    finally:
        ai_router.chat_completion, voce.trascrivi = vere, tr


def accendi() -> dict:
    import uvicorn
    from app import main, rotte_conversazioni, storage, users
    users.registra("lia", "lia@prova.it", "UnaPasswordLunga5", confermata=True)
    conv = storage.crea_conversazione("lia")["id"]
    for i in range(3):
        storage.salva_messaggio(conv, "user", f"Consigliami il libro numero {i + 1}")
        storage.salva_messaggio(conv, "assistant", "Prova **Il barone rampante**: si legge in tre sere.")
    storage.aggiorna_titolo_automatico(conv, "Libri per l'inverno")
    rotte_conversazioni._condividi("lia", conv)
    with socket.socket() as presa:
        presa.bind(("127.0.0.1", 0))
        porta = presa.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=porta, log_level="error", lifespan="off"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(.05)
    return {"indirizzo": f"http://127.0.0.1:{porta}", "conv": conv}


async def nel_browser(solo) -> None:
    import pilota
    if not pilota.si_puo():
        print("OK   qui non c'e' un browser da guidare: la parte nella pagina e' saltata")
        return
    server = accendi()
    async with pilota.Browser() as b:
        if "computer" in PARTI:
            await percorsi(b, server, False, False, solo)
        if "code" in PARTI:
            await percorsi(b, server, False, True, solo)
        if "telefono" in PARTI:
            await percorsi(b, server, True, False, solo)
        if "strade" in PARTI:
            await strade(b, server)
        if "casi" in PARTI:
            await casi(b, server)
        if "parole" in PARTI:
            await parole(b, server)


if "frasi" in PARTI:
    frasi()
if set(PARTI) - {"frasi"}:
    asyncio.run(nel_browser([a[1:].replace("_", " ") for a in sys.argv[1:] if a.startswith("-")]))
print(f"\n{fatti - ko} su {fatti}")
os._exit(1 if ko else 0)
