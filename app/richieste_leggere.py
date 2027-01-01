"""Le richieste su misura per le AI di riserva: pochi strumenti e istruzioni corte, quelli che servono alla domanda.

Stava in ai_router.py, diviso il 22/12/2026: li' i nomi restano gli stessi (ai_router li importa da qui)."""
from __future__ import annotations

import contextvars
import json
import re

from . import allegati
from . import dieta
from . import file_di_code
from . import in_italiano
from . import lavoro_pc
from . import per_intero
from . import testo_interno
from .istruzioni import (
    SYSTEM_PROMPT, _PAROLE_VUOTE, _RE_DOMANDA_SU_JACK, _RE_PIANI_E_APP, _RE_TITOLO_NOVITA,
)


# La forma della risposta (formato.stampo) e la domanda a cui va attaccata, solo nella copia che parte: nei messaggi veri non
# c'e', cosi' non resta nella chat e non confonde chi legge le parole dell'utente (strumenti, dieta, revisore).
_FORMA: contextvars.ContextVar = contextvars.ContextVar("jack_forma", default=None)


def _senza_la_forma(messages: list[dict]) -> list[dict]:
    """I messaggi come li ha scritti l'utente. Per capire quali strumenti servono contano le sue parole: quelle della forma («i
    passaggi del conto», «quanto costa»…) mettevano in mano alle riserve il registro e i promemoria per scrivere una mail."""
    domanda, stampo = _FORMA.get() or ("", "")
    return [{**m, "content": domanda} if stampo and m.get("role") == "user" and m.get("content") == domanda + stampo else m for m in messages]


# A piccoli passi (21/12/2026): una richiesta con tante azioni («manda queste 6 mail», «metti in calendario tutte le
# partite») non sta in 5 giri. Prima al quinto Jack doveva rispondere senza strumenti e spesso scriveva «fatto tutto»
# a meta'. Ora, finche' nel giro appena fatto un'azione e' riuscita davvero, si aggiungono altri giri (3 per volta,
# fino a MAX_GIRI_AZIONI): ogni giro e' un passo piccolo e controllato. Quando i giri finiscono lo stesso, Jack deve
# dire cosa ha fatto e cosa manca (NOTA_GIRI_FINITI), e chiedere se continuare: le ricevute sotto la risposta e il
# registro delle azioni gli dicono, al messaggio dopo, da dove riprendere.
MAX_GIRI_AZIONI = 15
GIRI_IN_PIU = 3
NOTA_GIRI_FINITI = (
    "(Controllo automatico di Jack, non dell'utente) Hai usato tutti i passaggi a disposizione per questa risposta: "
    "adesso rispondi senza strumenti. Di' con precisione cosa hai fatto davvero (solo quello che gli strumenti hanno "
    "fatto, sono nei risultati qui sopra) e cosa NON hai ancora fatto, poi chiedi all'utente se vuole che continui. "
    "Non dire che hai finito tutto se non e' vero. Parlagli del risultato, con parole semplici: niente strumenti, errori interni o tentativi andati a vuoto.")
NOTA_FERMATO = (
    "(Controllo automatico di Jack, non dell'utente) L'utente ti ha fermato mentre usavi il suo computer: non fare altro. Rispondi senza strumenti, parlando con lui e dandogli del tu, in due frasi: a che punto sei "
    "arrivato (solo quello che risulta fatto nei risultati qui sopra) e la domanda «Come vuoi andare avanti?». Non spiegargli come ti ha fermato e non dargli istruzioni.")


def _azioni_riuscite(stato: dict) -> int:
    """Quante azioni (strumenti che cambiano qualcosa, non solo guardano) sono riuscite davvero finora."""
    return sum(1 for nome, ok in _strumenti_del_quaderno(stato) if ok and not _SOLO_GUARDA.match(nome))


_STRUMENTI_LAVORI = ("avvia_lavoro_in_sottofondo", "lavori_in_sottofondo", "ferma_lavoro_in_sottofondo")
# Nei lavori lunghi i risultati vecchi si accorciano: i modelli gratuiti hanno memoria limitata.
RISULTATI_INTERI = 8
RISULTATO_ACCORCIATO = 700

# Oltre questa grandezza (caratteri) nessuna riserva regge la richiesta: i risultati lunghi si accorciano per loro.
_TROPPO_PER_RISERVE = 200_000
_ACCORCIATO_PER_RISERVE = ("\n[… risultato lungo accorciato per questo modello, che regge meno testo: se ti serve il "
                           "resto, rileggilo a pezzi (per un allegato: leggi_allegato una parte per volta).]")


def _accorcia_per_riserve(messages: list[dict]) -> list[dict]:
    """Una copia dei messaggi con ogni risultato di strumento lungo ridotto a una parte (25.000 caratteri)."""
    pezzo = allegati.PARTE
    return [{**m, "content": m["content"][:pezzo] + _ACCORCIATO_PER_RISERVE}
            if m.get("role") == "tool" and isinstance(m.get("content"), str) and len(m["content"]) > pezzo else m
            for m in messages]


# RICHIESTE LEGGERE PER LE RISERVE (21/12/2026). Una richiesta di Jack pesa circa 13.000 token (37 strumenti con le
# loro spiegazioni, 18.000 caratteri di istruzioni): OpenRouter e NVIDIA la reggono, ma Groq gratuito la rifiuta come
# troppo grande (413, tetto di token al minuto) e Cloudflare se la mangia in poche decine di risposte. Cosi', quando
# OpenRouter finiva le risposte del giorno, non rispondeva piu' nessuno. A queste riserve ora va una richiesta su
# misura: solo gli strumenti che servono a questa domanda (e quelli gia' usati in questa richiesta), le istruzioni
# senza le parti che qui non servono e gli ultimi messaggi della chat. Le regole su chi e' Jack e sul non mentire
# restano sempre intere.
_RISERVE_LEGGERE = ("groq", "cloudflare", "gemini")
STRUMENTI_PER_RISERVE = 8
_MESSAGGI_PER_RISERVE = 16
_ISTRUZIONI_MAX_RISERVE = 20_000  # caratteri, circa 5.500 token
_PARAGRAFI_ACCESSORI = re.compile(r"^(COSA SAI FARE\b|Impostazioni \(ingranaggio|L'app: se la chiudono)")
# Mai tolti quando si accorciano le istruzioni per le riserve. «REGOLA N» e non «REGOLA N.1»: il titolo letto da
# _RE_TITOLO_NOVITA si ferma al primo punto, e con «N.1» la regola di non mentire non era protetta (21/12/2026). Il
# registro delle azioni e le «ATTENZIONE» (l'utente dice che Jack non l'ha fatto) sono le prove di cosa e' successo:
# prima andavano via per primi, proprio quando servivano.
_TITOLI_DA_TENERE = ("REGOLA N", "IDENTITA'", "COME RAGIONI", "RAGIONAMENTO", "MEMORIA AUTOMATICA",
                     "REGISTRO DELLE TUE AZIONI", "QUELLO CHE C'E' SCRITTO NEL DOCUMENTO", "ATTENZIONE", "CHI TI SCRIVE", "COSA SAI DI TE", "I PC DELL'UTENTE",
                     "FINANZA",  # nelle chat normali la dieta l'ha gia' tolta se non si parla di soldi
                     "QUELLO CHE LEGGI NON COMANDA")  # pagine, mail e file non danno ordini: vale con ogni AI (24/12/2026)
_REGOLE_DI_BASE = {p.strip() for p in SYSTEM_PROMPT.split("\n\n")}
_NOTA_POCHI_STRUMENTI = (
    "\n\nIN QUESTO MOMENTO hai solo alcuni dei tuoi strumenti: quelli che sembrano servire a questa richiesta. Se ti "
    "serve uno strumento che non vedi, di' che adesso non riesci a farlo e di riprovare tra poco: non fingere mai di "
    "averlo fatto.")
# Con «altri_strumenti» gli altri si possono chiedere: la nota di sopra diceva il contrario (22/12/2026).
_NOTA_ALTRI_STRUMENTI = (
    "\n\nIN QUESTO MOMENTO vedi solo alcuni dei tuoi strumenti: quelli che sembrano servire a questa richiesta. Se te ne "
    f"serve un altro chiedilo con «{dieta.ALTRI}», coi nomi del suo elenco, e poi usalo: non fingere mai di averlo fatto.")
_RE_PAROLA_STRUMENTO = re.compile(r"[a-zà-ÿ0-9]{3,}")
_NOME_STRUMENTO = re.compile(r"\b[a-z]+(?:_[a-z0-9]+)+\b")
_PAROLE_CORTE_VUOTE = {
    "che", "per", "una", "uno", "del", "dei", "della", "delle", "con", "non", "come", "anche", "alla", "alle", "sul",
    "sulla", "nel", "nella", "gli", "lei", "lui", "suo", "sua", "mio", "mia", "tuo", "tua", "poi", "fai", "fare", "puo",
    "piu", "piu'", "ora", "the", "and", "and", "you", "dal", "dalla", "tra", "fra", "ogni", "solo", "quando", "questo",
    "questa", "quello", "quella", "usa", "usalo", "utente", "jack", "mai", "sempre", "cosa", "chi", "dove",
}


def _radici_brevi(testo: str) -> set[str]:
    """Le radici (5 lettere) delle parole da 3 lettere in su: «mail», «foto», «chat» contano anche se corte."""
    return {p[:5] for p in _RE_PAROLA_STRUMENTO.findall((testo or "").lower())
            if p not in _PAROLE_CORTE_VUOTE and p not in _PAROLE_VUOTE}


def _testo_utente(messages: list[dict], quanti: int = 2) -> str:
    testi = []
    for m in messages:
        if m.get("role") != "user":
            continue
        c = m.get("content")
        if isinstance(c, list):  # messaggi con foto: le parti di testo
            c = " ".join(x.get("text", "") for x in c if isinstance(x, dict))
        if isinstance(c, str):
            testi.append(dieta.solo_sue(c)[:1500])
    return " ".join(testi[-quanti:])


# Le richieste piu' comuni e i loro strumenti: piu' sicuro delle sole parole («foto» non c'e' nella spiegazione di
# genera_immagine, scritta in inglese per i prompt; «quanto fa il 22% di 1450» non ha parole in comune con calcola).
_INTENTI_STRUMENTI = [(re.compile(r, re.I), nomi) for r, nomi in (
    (r"\bfoto|immagin|disegn|dipint|ritratt|illustra|\blogo\b|sfondo|wallpaper", ("genera_immagine", "modifica_immagine")),
    (r"\d\s*[-+*/x×:^]\s*\d|\d\s*%|\bquanto fa\b|calcol|percentual|radice quadrata|\bmedia\b|\binteress",
     ("calcola",)),
    (r"\bmeteo\b|che tempo fa|\bpiov|\bnevic|temperatur|previsioni", ("meteo",)),
    (r"\bricordami|promemori|\bsveglia|\bavvisami|\bavvertimi|\b(fra|tra) \d+ (minuti|ore)",
     ("crea_promemoria", "elenca_promemoria", "elimina_promemoria")),
    (r"\bcerca|notizi|\bultim[ie]\b|\boggi\b|attual|chi ha vinto|risultat|quando esce|classifica",
     ("ricerca_web", "leggi_pagina_web")),
    (r"https?://|www\.", ("leggi_pagina_web",)),
    (r"che or[ae] (e|è|sono)|che giorno|che data", ("data_ora",)),
    (r"\bprezz|\bazion[ei]\b|\bborsa\b|bitcoin|cripto|\bcambio\b|\betf\b|quotazion", ("prezzo_finanziario",)),
    (r"\bricorda(ti)? che\b|\bsalva(ti)? che\b|\bdimentica|cosa sai di me|cosa ricordi|\bmemoria\b",
     ("ricorda_informazione", "elenca_informazioni_salvate", "dimentica_informazione")),
    (r"\b(cancell|elimin|togli|svuot)\w*\b.{0,40}\b(chat|sessioni)\b", ("elimina_chat",)),
    (r"\b(chiud|archivi)\w*\b.{0,40}\b(chat|sessioni|conversazioni)\b", ("archivia_chat",)),
    (r"^(?![\s\S]*\b(?:cancell|elimin|togli|svuot|chiud|archivi))[\s\S]*\b(altr[ae]|quell[ae]|tutte le|le mie|le|la|alla|alle) (chat|conversazion[ei]|sessioni?)\b", ("guarda_chat", "scrivi_alle_chat")),
    (r"presentazion|\bslide|powerpoint", ("crea_presentazione",)),
    (r"\bword\b|\bexcel\b|\bpdf\b|\bfile\b|\bdocumento\b|foglio di calcolo|\brubrica\b|\b(?:nel|al|per il) calendario\b|\bcsv\b", ("crea_file",)),
    (r"\bunisc|\bunir|\bdivid|\bsepar|\bestra[ei]|\bpagin[ae]\b|\bruot|\bgira|\bstort|\bpesa\b|\blegger|\balleger|\bcomprim|\briduci|\brimpicciol|\bconvert|\btrasform|\bjpe?g\b|\bpng\b|\bpdf\b|\bzip\b|\b\d+ ?mb\b|\bfototesser|\bfiligrana|\bspecchi|\bschiari|\bgif\b|\bpixel\b|\baffianc|\bmetadati", ("lavora_allegati",)),
    (r"\borganigramm|\balber[oi] genealogic|\bgenealogic|\bgantt\b|\bmapp[ae] (?:concettual|mental)|\bdiagramm|\bcronoprogramm|\bschema (?:ad albero|dei|delle|della|del)\b", ("disegna_schema",)),
    (r"\bgrafic[oi]\b|\bistogramm|\bdiagramma a|\ba torta\b", ("disegna_grafico",)),
    (r"\bapp\b|\bsito\b|pagina web|\bgioco\b|volantin|\binvito\b", ("fai_un_sito", "pubblica_app")),
    (r"interrogami|ripass|\bschede\b|flashcard", ("ripasso", "crea_schede", "esito_scheda", "programma_ripasso")),
    (r"\bdiario\b", ("scrivi_diario", "leggi_diario")),
    (r"ne abbiamo parlato|ti avevo detto|l'altra volta|chat precedent|conversazioni passate",
     ("cerca_nelle_conversazioni_passate",)),
    # Sul PC (Jack Code): senza, una riserva riceveva otto strumenti a somiglianza di parole e per «chiudi whatsapp» non
    # aveva niente con cui chiudere (22/12/2026). Contano solo se tra gli strumenti di questa risposta ci sono.
    (r"\bchiud|\btermina", ("pc_chiudi", "pc_finestre")),
    (r"\bapr[ia]|\bavvi[ao]|\blanci[ao]|\bvai su\b", ("pc_apri", "pc_elementi", "pc_clicca_elemento")),
    (r"whatsapp|messagg|\brispo|\bscriv\w* a\b|\bscrivi(?:gli|le)|\bdi(?:gli|lle)\b|\bmand\w+ a\b|\bmanda(?:gli|le)",
     ("pc_messaggio", "pc_apri", "pc_elementi", "pc_leggi_schermo")),
    (r"sottofondo|senza (?:il |usare il |toccare il )?mouse|senza disturb|mentre (?:lavoro|uso|sto)", ("pc_finestra_leggi", "pc_finestra_usa")),
    (r"\bdisegn|\bdipin|\bpaint\b|\bricopi", ("pc_disegna_foto", "pc_disegna_testo", "pc_salva_disegni")),
    (r"\bsalva(?:l[ioae]|mel[ioae]|re)?\b(?! che)|\brinomin|cambia\w* nome", ("pc_salva_disegni",)),
    (r"\bcartell|\bfile\b|\bzip\b|\bdownload\b|\bscaricat|\bdesktop\b|scrivania|\bcestin|\brinomin|\bspost[aio]|\bdocument|\bfattur|\bcontratt|\bpdf\b|\bstamp|\bprint", ("pc_file_leggi", "pc_file_cambia")),
    (r"\.xls[xm]\b|\bexcel\b|\bfogli[oa]? (?:di calcolo|excel)|\bcolonn[ae]\b|\blistino\b", ("pc_foglio", "pc_file_leggi")),
    (r"\bvolume\b|luminosit|\bmuto\b|\baudio\b|batteria|\bblocca\b|tema (?:scuro|chiaro)|modalit\S+ (?:scura|chiara)|\bsfondo\b|sospension|si spegn\w+|resta\w* acces", ("pc_impostazioni",)),
    (r"\bcompil|\briempi|\bmodul[oi]\b|\biscriv(?!ere a)|\bspunt[ai]|\bpreno|\bvol[oi]\b|\btren[oi]\b|\bconfront|\bsit[oi]\b",
     ("pc_browser_apri", "pc_browser_clicca", "pc_browser_scrivi", "pc_browser_leggi", "pc_passi", "pc_ognuno")),
    (r"\bdove (?:devo |posso |si )?(?:clicc|prem|schiacc)|\bguidami|\b(?:mostrami|fammi vedere|insegnami|spiegami) (?:dove|come)\b|\bda sol[oa]\b", ("pc_mostra_dove",)),
    (r"\bguidami\b",
     ("pc_mostra_dove", "pc_browser_apri", "pc_browser_clicca", "pc_browser_scrivi", "pc_browser_leggi", "pc_passi", "pc_ognuno")),   # «guidami a…»: quello che puo' fare lo fa Jack (28/12/2026)
    (r"\bclicc|\bprem[ie]|\bschermo\b|finestr|\bschermata", ("pc_passi", "pc_elementi", "pc_clicca_elemento", "pc_scrivi_testo",
                                                            "pc_premi_tasti", "pc_foto_schermo", "pc_leggi_schermo")),
)]
# In Jack Code scrivere i file e' il mestiere: questi strumenti ci sono sempre, qualunque parola usi chi chiede. Scelti a somiglianza
# di parole mancavano 76 volte su 80 («Fammi un gioco del tris»): con le AI principali finite Jack Code non creava piu' niente. E con
# loro sparivano le istruzioni di Jack Code e l'elenco dei file, mentre restavano le novita' dell'app (24/12/2026).
SEMPRE_IN_CODE = frozenset({"leggi_file_progetto", "scrivi_file_progetto", "modifica_file_progetto", "elimina_file_progetto",
                            "elenca_file_progetto", "leggi_file", "scrivi_file", "modifica_file", "esegui_comando",
                            "mostra_nell_editor", "mostra_anteprima", "mostra_sezione", "leggi_allegato"})
_SCRIVONO = frozenset({"scrivi_file_progetto", "scrivi_file"})   # solo in Jack Code
_BROWSER = ("pc_browser_apri", "pc_browser_clicca", "pc_browser_scrivi", "pc_browser_leggi", "pc_passi", "pc_ognuno")
# Questi solo se la richiesta li chiama (sul PC sono tanti e pesano: il posto serve al contenuto dei file).
_INTENTI_IN_CODE = [(re.compile(r, re.I), nomi) for r, nomi in (
    (r"\b(?:cancell|elimin|rimuov)|\btogli\b", ("elimina_file",)),
    (r"\bripristin|\bannull|\bcom'? ?era|\bindietro\b|\bdi prima\b|version\w* (?:vecchi|precedent)", ("ripristina_file",)),
    (r"\bcerca|\btrov[ao]|\bdov['’]?[eè]?\b|\bqual[ei]?\b", ("cerca_file", "cerca_nel_codice")),
    (r"\bcartell|\b(?:che|quali|quanti) file\b|\belenc", ("elenca_cartella",)),
    (r"\bpubblic|\bonline\b|\binternet\b|\bcondivid|\britir|\b(?:un|il) link d[ai]\b|\b(?:dammi|voglio|vorrei|serve) (?:un|il) link\b",
     ("pubblica_app", "app_online")),
    (r"\b(?:vai|entra|accedi|naviga|apri|cerca|guarda)\b[^.,;:\n]{0,20}\bsit[oi]\b", _BROWSER),
)]
# Quando la richiesta si fa col computer (lavoro_pc) queste parole parlano delle cose dell'utente, non di un programma da scrivere.
_INTENTI_SUL_PC = [(re.compile(r, re.I), nomi) for r, nomi in (
    (r"\b(?:stamp|cancell|elimin|svuot|duplic|riordin|raggrupp|archivi|smist|ordin|convert|unisc|divid|comprim|raddrizz|ruot|recuper|ripristin|masterizz)\w*|\b(?:togli|copia|copi[ae]|aggiungi)\b|\bcurricul|\bcv\b|\btesi\b", ("pc_file_leggi", "pc_file_cambia")),
    (r"\bfogli[oa]?\b|\brig(?:a|he)\b|\bspese\b|\btabell", ("pc_foglio", "pc_file_leggi")),
    (r"\bwi-?fi\b|bluetooth|\bcuffi|\bcolleg|\bscolleg|\b(?:dis)?install|\bspegn|\briavvi|\baggiorn|\bnotifich|\btastiera|\bscansion|\bantivirus|\bstampante", ("pc_comando", "pc_apri", "pc_elementi", "pc_clicca_elemento")),
    (r"\bscaric|\bordina\b|\bcompra|\bdisdi|\bannull", ("pc_browser_apri",)),
    (r"\bmusica\b|\bcanzon|spotify|playlist|\bjazz\b|\bpodcast", ("musica", "pc_apri", "pc_elementi", "pc_clicca_elemento")),
)]
_PER_COMINCIARE = ("pc_apri", "pc_elementi", "pc_clicca_elemento", "pc_comando")   # nessuna parola nota («disinstalla quel coso»): «altri_strumenti» da solo costava un giro
_ISTRUZIONI_DI_CODE = ("JACK CODE. Questa chat", "JACK CODE SUL PC. Questa sessione")
# Qui queste parole parlano del programma da scrivere, non degli strumenti delle chat normali: «aggiungi un pulsante» portava il
# registro delle spese, «un gioco in HTML» l'app da mettere online. «Mandami una mail», «ricordami», «un PDF» valgono ancora.
_PAROLE_DEI_PROGRAMMI = re.compile(r"(?i)\b(?:" + "|".join((
    r"aggiung\w*|metti|salv(?:a(?! che\b)|are|ano|i)|rinomin\w*|registra\w*|scaric\w*|stamp\w*",
    r"scriv(?:i|ere)(?! (?:a|al|allo|alla|ai|agli|alle)\b)",
    r"files?|csv|fogli[oa]?|modul[oi]|list[ae]|passi|corso|spes[ae]|contatt[oi]|rubrica|compiti|task|to-?do|event[oi]",
    r"app|sit[oi]|pagin[ae]|gioc\w*|quiz|html|landing|men[uù]|calcolatric\w*",
    r"messagg\w*|schermat\w+ (?:inizial|principal|di|del)\w*",
    r"(?:tutto|pieno) schermo|schermo intero|titolo della finestra|confront\w*(?=[^.,;:\n]{0,30}\b(?:file|version|codic|funzion))",
    r"(?:quando|se|appena|dopo|ogni volta)\b[^.,;:\n]{0,40}?\b(?:clicc|prem[eio])\w*",
    r"(?:avvi|lanci|apr)\w*(?=[^.,;:\n]{0,20}\b(?:files?|script|test|server|gioco|progetto|anteprima)\b)",
)) + r")\b")
_LANCIALO = re.compile(r"(?i)\b(?:lanci|avvi)(?:al[oaie]|are|a|andol[oaie])?\b")
# Tranne quando un messaggio lo vuole mandare o leggere davvero.
_UN_MESSAGGIO_VERO = re.compile(r"(?i)\b(?:mand|invi|rispond|legg)\w*\b[^.,;:\n]{0,25}\bmessagg|\bmessagg\w+ (?:a|al|alla|ai) \w|\bwhatsapp\b")
# Le note che Jack si scrive da solo («leggi_file non e' riuscito: ...»): le loro parole non sono una richiesta. Dopo un passo andato
# male portavano nove strumenti in piu', e la richiesta diventava troppo grande proprio quando serviva riprovare.
_NOTA_AUTOMATICA = re.compile(r"(?i)^\W*(?:controllo automatico|nota automatica, non dell['’]utente\.\]|[\w' ]{0,30}\(nota automatica)")   # la stessa di testo_interno
_DELLE_NOVITA = re.compile(r"^([A-ZÀ-Ý][^\n.]{3,90}?)\s*\(\d{1,2}/\d{1,2}[^)]*\)|^(PIANI E JACK CODE)\b")


def in_jack_code(tools: list[dict] | None) -> bool:
    """Tra questi strumenti ci sono quelli per scrivere i file di un progetto o di una cartella?"""
    return any(t["function"]["name"] in _SCRIVONO for t in tools or [])


# Quanto deve somigliare la spiegazione di uno strumento alle parole dell'utente per mandarlo (una parola che c'e' in
# due strumenti soli vale 0,5): sotto, sono parole comuni («domani», «tutte») e lo strumento non serve.
_SOMIGLIANZA_MINIMA = 0.5


def _strumenti_per_riserve(messages: list[dict], tools: list[dict] | None,
                           quanti: int = STRUMENTI_PER_RISERVE) -> list[dict] | None:
    """Gli strumenti che servono a questa domanda: quelli gia' usati in questa richiesta o chiesti con «altri_strumenti»,
    quelli delle richieste comuni (_INTENTI_STRUMENTI), poi i piu' vicini alle parole dell'utente (le parole rare contano
    di piu': «mail» pesa piu' di «tutte»). Cercare sul web c'e' sempre, e in Jack Code quelli dei file. Nello stesso ordine di
    prima. Una chiacchiera non ne riceve nessuno."""
    if not tools or len(tools) <= quanti:
        return tools
    # Quelli chiesti contano: Jack rispondeva «adesso li hai» e qui si toglievano di nuovo. L'AI li richiedeva fino all'ultimo
    # giro e poi, senza niente in mano, scriveva la chiamata al posto della risposta (22/12/2026).
    usati = dieta.gia_in_uso(messages)
    if "ricerca_web" in usati:
        usati.add("leggi_pagina_web")
    elif not dieta.e_un_saluto(messages):
        usati.add("ricerca_web")
    scritta = _testo_utente(messages)
    domanda = in_italiano.anche(scritta)   # gli strumenti li scelgono parole italiane: «Papierkorb leeren» non ne trovava nessuno (26/12/2026)
    code = in_jack_code(tools) and not dieta.e_un_saluto(messages)
    chiama = _PAROLE_DEI_PROGRAMMI.sub(" ", domanda) if code and not _UN_MESSAGGIO_VERO.search(domanda) else domanda
    if code and file_di_code.voluti(scritta):   # «scrivi conta.py. Lancialo»: e' il programma appena scritto, non uno da aprire sul PC
        chiama = _LANCIALO.sub(" ", chiama)
    usati |= {n for r, nomi in _INTENTI_STRUMENTI if r.search(chiama) for n in nomi}
    ci_sono = {t["function"]["name"] for t in tools}
    usati |= dieta.per_la_domanda(chiama, ci_sono) | ({dieta.ALTRI} & ci_sono)
    if code:
        usati |= (SEMPRE_IN_CODE & ci_sono) | {n for r, nomi in _INTENTI_IN_CODE if r.search(domanda) for n in nomi}
    if messages and lavoro_pc.INIZIO in str(messages[0].get("content") or "")[:60_000]:
        usati |= {n for r, nomi in _INTENTI_SUL_PC if r.search(domanda) for n in nomi}
        if not any(n.startswith("pc_") for n in usati & ci_sono):
            usati |= set(_PER_COMINCIARE)
    cercate = _radici_brevi(domanda)
    radici = [_radici_brevi(t["function"]["name"].replace("_", " ") + " " + (t["function"].get("description") or ""))
              for t in tools]
    quante: dict[str, int] = {}
    for rs in radici:
        for r in rs:
            quante[r] = quante.get(r, 0) + 1
    punti = [(sum(1 / quante[r] for r in rs & cercate), i) for i, rs in enumerate(radici)]
    scelti = {i for i, t in enumerate(tools) if t["function"]["name"] in usati}
    for p, i in sorted(punti, key=lambda x: (-x[0], x[1])):
        if code or len(scelti) >= quanti or p < _SOMIGLIANZA_MINIMA:   # in Jack Code le somiglianze ingannano: «progetto», «codice»
            break
        scelti.add(i)
    tolti = [t["function"]["name"] for i, t in enumerate(tools) if i not in scelti]
    return [dieta.con_anche(t, tolti) if t["function"]["name"] == dieta.ALTRI else t for i, t in enumerate(tools) if i in scelti] or None


# Ogni AI, non solo le riserve piccole (1/1/2027): in Jack Code a ogni passo partivano 96 strumenti e 190.000 lettere, quasi tutte su piani, disegni, finanza e novita' dell'app. Un passo di un lavoro
# con dieci passi costava quanto tutto il lavoro, e con tutto quello davanti un'AI sceglie peggio.
_ANCHE_IN_CODE = frozenset({"elenca_cartella", "cerca_file", "cerca_nel_codice", "cerca_nel_progetto", "ripristina_file", "elimina_file", "programma_acceso", "calcola", "ricerca_web", "leggi_pagina_web"})
_MINIMO_IN_CODE = 24   # con meno strumenti di cosi' non c'e' niente da alleggerire


def per_il_codice(messages: list[dict], tools: list[dict] | None) -> tuple[list[dict], list[dict] | None]:
    """La richiesta di Jack Code con davanti solo quello che serve a lavorare sui file; il resto si chiede con «altri_strumenti». I messaggi e gli strumenti dati non si toccano."""
    if (not tools or len(tools) < _MINIMO_IN_CODE or not in_jack_code(tools) or not messages or messages[0].get("role") != "system" or not isinstance(messages[0].get("content"), str)
            or lavoro_pc.INIZIO in messages[0]["content"][:60_000]):
        return messages, tools
    di_lui = [m for m in _senza_la_forma(messages) if not (m.get("role") == "user" and isinstance(m.get("content"), str) and _NOTA_AUTOMATICA.match(m["content"]))]
    ci_sono = {t["function"]["name"] for t in tools}
    tenuti = {t["function"]["name"] for t in _strumenti_per_riserve(di_lui, tools) or []} | (_ANCHE_IN_CODE | SEMPRE_IN_CODE) & ci_sono
    for m in messages[1:]:   # «Aprilo con mostra_anteprima», in un controllo dell'app: quello strumento ci vuole
        if m.get("role") == "user" and isinstance(m.get("content"), str) and (m["content"].startswith(dieta._CONTROLLO) or testo_interno.e_una_nota(m["content"])):
            tenuti |= ci_sono & set(_NOME_STRUMENTO.findall(m["content"]))
    fuori = [n for n in dict.fromkeys(t["function"]["name"] for t in tools) if n not in tenuti and n != dieta.ALTRI]
    if len(fuori) < 5:
        return messages, tools
    domanda = _testo_utente(di_lui, 1)
    su_jack = bool(_RE_DOMANDA_SU_JACK.search(domanda) or _RE_PIANI_E_APP.search(domanda))
    testo = _solo_per_code(messages[0]["content"], tenuti, ci_sono, domanda, su_jack)
    return [{**messages[0], "content": testo}, *messages[1:]], [t for t in tools if t["function"]["name"] in tenuti] + [dieta._altri(fuori)]


def _solo_per_code(testo: str, tenuti: set[str], tutti: set[str], domanda: str, su_jack: bool) -> str:
    """Le istruzioni di una chat di Jack Code senza quello che questa domanda non tocca: i temi (finanza, immagini), le novita'
    dell'app (restano se la domanda ne dice il titolo, «accendi il PC», o se spiegano uno strumento chiamato da questa domanda) e,
    delle regole di Jack Code, i punti che spiegano solo strumenti che questa volta non ci sono."""
    chiamati, parole = tenuti - SEMPRE_IN_CODE - {"ricerca_web"}, _radici_brevi(domanda)
    restano = []
    for par in dieta.istruzioni(testo, domanda, tenuti, tutti, su_jack, richiamati=chiamati).split("\n\n"):
        pulito = par.strip()
        novita = _DELLE_NOVITA.match(pulito)
        if (novita and not su_jack and not any(t in novita.group(0) for t in _TITOLI_DA_TENERE)
                and not _radici_brevi(novita.group(1) or "") & parole and not chiamati & set(_NOME_STRUMENTO.findall(pulito))):
            continue
        if pulito.startswith(_ISTRUZIONI_DI_CODE):
            punti = par.split("\n- ")   # l'ultimo si porta dietro l'elenco dei file: non si tocca
            par = "\n- ".join(p for i, p in enumerate(punti) if i in (0, len(punti) - 1) or not (nomi := set(_NOME_STRUMENTO.findall(p)) & tutti)
                              or nomi & tenuti)
        elif pulito.startswith("I PC DELL'UTENTE") and not any(n.startswith("pc_") for n in tenuti):
            par = _solo_quali_pc(par)
        restano.append(par)
    return "\n\n".join(restano)


def _solo_quali_pc(par: str) -> str:
    """«I PC DELL'UTENTE» quando questa domanda non porta nessuno strumento del PC: quali computer ci sono, il suo permesso e la modalita'. Come si usano lo schermo, i siti e i messaggi erano 7.500 lettere, e la notte del
    26/12/2026 quindici richieste di Jack Code sono state rifiutate perche' troppo grandi, dieci per qualche centinaio di gettoni."""
    fuori, elenco = [], True
    for riga in par.split("\n"):
        elenco = elenco and not riga.startswith("Sui PC accesi hai")
        if elenco or riga.startswith(("- quello che l'utente ti chiede e' gia' il suo permesso", "MODALITA'")):
            fuori.append(riga)
    return "\n".join(fuori)


def _della_guida(paragrafi: list[str]) -> set[str]:
    """I paragrafi della guida di Jack (istruzioni.guida_jack), se c'e': c'e' solo quando la domanda parla di lui, e la risposta sta li'."""
    testa = next((p for p in paragrafi if p.strip().startswith("COME FUNZIONA JACK")), None)
    if testa is None:
        return set()
    from .assistenza import conoscenza  # qui: assistenza legge piani e pagamenti, niente giri di import
    suoi = {p.strip() for p in conoscenza().split("\n\n")}
    return {testa, *(p for p in paragrafi if p.strip() in suoi)}


def _istruzioni_per_riserve(testo: str, tenuti: set[str], tutti: set[str], domanda: str) -> str:
    """Le istruzioni senza le parti che qui non servono: la guida su cosa sa fare Jack e sulle impostazioni (solo se
    la domanda e' su Jack), e i paragrafi delle funzioni i cui strumenti questa volta non ci sono. In Jack Code anche le novita'
    e la finanza che non c'entrano: il posto serve ai file."""
    sulle_novita = bool(_RE_DOMANDA_SU_JACK.search(domanda))  # «cosa sai fare?», «cosa c'e' di nuovo?»
    su_jack = sulle_novita or bool(_RE_PIANI_E_APP.search(domanda))
    via = tutti - tenuti
    if _SCRIVONO & tenuti:
        testo = _solo_per_code(testo, tenuti, tutti, domanda, su_jack)
    guida = set() if sulle_novita else _della_guida(testo.split("\n\n"))
    tenuti_par = []
    for par in testo.split("\n\n"):
        pulito = par.strip()
        titolo = _RE_TITOLO_NOVITA.match(pulito)
        if (guida or not su_jack) and _PARAGRAFI_ACCESSORI.match(pulito):  # con la guida le impostazioni ci sono gia', scritte meglio
            continue
        if pulito.startswith(_ISTRUZIONI_DI_CODE):
            tenuti_par.append(par)
            continue
        if (titolo and not any(t in titolo.group(1) for t in _TITOLI_DA_TENERE) and len(pulito) <= 3000
                and not (su_jack and titolo.group(1).startswith("COSA SAI FARE"))):
            nomi = set(_NOME_STRUMENTO.findall(pulito))
            if nomi & via and not nomi & tenuti:
                continue
        tenuti_par.append(par)
    # Le domande su Jack si portano dietro tutte le novita' (fino a 45.000 caratteri): alle riserve quello che sta nel tetto, sempre con le
    # regole senza titolo. Si toglie dal fondo: prima le novita' che con la domanda non hanno parole in comune, poi le regole di base, e la
    # guida di Jack per ultima. Sta in fondo, e fino al 24/12/2026 andava via per prima: a «Jack vuole la password, e' una truffa?»
    # rispondevano senza averne letto niente. «Cosa sai fare?», «cosa c'e' di nuovo?»: contano le novita', nel loro ordine.
    troppi = sum(len(x) + 2 for x in tenuti_par) - _ISTRUZIONI_MAX_RISERVE
    if troppi > 0:
        parole = set() if sulle_novita else _radici_brevi(domanda)
        si_tolgono = [i for i, par in enumerate(tenuti_par)
                      if (t := _RE_TITOLO_NOVITA.match(par.strip())) and not par.strip().startswith(_ISTRUZIONI_DI_CODE)
                      and not any(x in t.group(1) for x in (*_TITOLI_DA_TENERE, "COSA SAI FARE"))]
        for i in sorted(si_tolgono, key=lambda i: (tenuti_par[i] in guida, tenuti_par[i].strip() in _REGOLE_DI_BASE, len(parole & _radici_brevi(tenuti_par[i])), -i)):
            if troppi <= 0:
                break
            troppi -= len(tenuti_par[i]) + 2
            tenuti_par[i] = None
        tenuti_par = [par for par in tenuti_par if par is not None]
    if sum(len(x) + 2 for x in tenuti_par) > _ISTRUZIONI_MAX_RISERVE:
        # Ancora troppo (le regole protette sono cresciute, 21/12/2026): via i doppioni (la memoria automatica e'
        # scritta due volte) e la guida alle impostazioni, mai le regole ne' «COSA SAI FARE».
        visti, restano = set(), []
        for par in tenuti_par:
            pulito = par.strip()
            titolo = _RE_TITOLO_NOVITA.match(pulito)
            if (titolo and titolo.group(1) in visti) or (_PARAGRAFI_ACCESSORI.match(pulito)
                                                          and not pulito.startswith("COSA SAI FARE")):
                continue
            if titolo:
                visti.add(titolo.group(1))
            restano.append(par)
        tenuti_par = restano
    return "\n\n".join(tenuti_par)


def richiesta_per_riserve(messages: list[dict], tools: list[dict] | None) -> tuple[list[dict], list[dict] | None]:
    """La stessa richiesta, alleggerita per le riserve piccole (vedi sopra). I messaggi veri non si toccano."""
    di_lui = _senza_la_forma(messages)
    if in_jack_code(tools):
        di_lui = [m for m in di_lui if not (m.get("role") == "user" and isinstance(m.get("content"), str) and _NOTA_AUTOMATICA.match(m["content"]))]
    scelti = _strumenti_per_riserve(di_lui, tools)
    sistema = messages[0] if messages and messages[0].get("role") == "system" else None
    resto = messages[1:] if sistema else list(messages)
    if len(resto) > _MESSAGGI_PER_RISERVE:
        inizio = len(resto) - _MESSAGGI_PER_RISERVE
        # Mai cominciare da un risultato di strumento: senza la chiamata che l'ha chiesto il servizio rifiuta tutto.
        while inizio > 0 and resto[inizio].get("role") == "tool":
            inizio -= 1
        resto = resto[inizio:]
    if sistema and isinstance(sistema.get("content"), str):
        tenuti = {t["function"]["name"] for t in scelti or []}
        tutti = {t["function"]["name"] for t in tools or []}
        testo = _istruzioni_per_riserve(sistema["content"], tenuti, tutti, _testo_utente(di_lui, 1))
        if tools and len(scelti or []) < len(tools):
            testo += _NOTA_ALTRI_STRUMENTI if dieta.ALTRI in tenuti else _NOTA_POCHI_STRUMENTI
        sistema = {**sistema, "content": testo}
    return ([sistema] if sistema else []) + resto, scelti


def _alleggerisci(messages: list[dict]) -> None:
    # Quelli che arrivano da una tappa di prima (tappe.py) restano interi: sono i dati del lavoro, e rileggerli vorrebbe dire rifare la tappa.
    # Si contano quelli lunghi: nove ricerche da tre righe non portano via la pagina che ha appena letto (30/12/2026).
    lunghi = [m for m in messages if m.get("role") == "tool" and not str(m.get("tool_call_id") or "").startswith("tappa_") and len(m.get("content") or "") > RISULTATO_ACCORCIATO]
    for m in lunghi[:-RISULTATI_INTERI]:
        if not isinstance(m["content"], per_intero.Accorciato):
            m["content"] = per_intero.accorcia(m["content"], RISULTATO_ACCORCIATO, "\n[… risultato vecchio accorciato: se ti serve, rileggilo]")


def _json_argomenti(call: dict) -> dict:
    try:
        a = call["function"].get("arguments")
        a = a if isinstance(a, dict) else json.loads(a)  # qualche servizio li da' gia' letti
        return a if isinstance(a, dict) else {}
    except (json.JSONDecodeError, TypeError, KeyError, AttributeError):
        return {}


ARGOMENTI_NON_LEGGIBILI = "Errore: argomenti non leggibili: richiama lo strumento con gli argomenti completi."


def _argomenti_leggibili(call: dict) -> bool:
    """Gli argomenti sono un JSON intero (o mancano: uno strumento senza argomenti)? Se no lo strumento non parte:
    prima diventavano {} e partiva senza dati."""
    try:
        a = call["function"].get("arguments")
    except (KeyError, TypeError, AttributeError):
        return False
    if a is None or isinstance(a, dict) or (isinstance(a, str) and not a.strip()):
        return True
    try:
        return isinstance(json.loads(a), dict)
    except (ValueError, TypeError):
        return False


# Strumenti che guardano soltanto: dopo questi, «ho mandato», «ho creato», «ho salvato» sono falsi.
_SOLO_GUARDA = re.compile(
    r"^(ricerca_\w+|leggi_\w+|cerca_\w+|elenca_\w+|calcola|data_ora|meteo|prezzo_finanziario|lavori_in_sottofondo|"
    r"pc_elementi|pc_finestre|pc_foto_schermo|pc_guarda_schermo|pc_leggi_schermo|pc_finestra_leggi|pc_scorri|pc_browser_(elementi|leggi|scorri|guarda|aspetta)|pc_aspetta|"
    r"\w+_(cerca|leggi|elenca|lista)|contatti_cerca|team_scadenze|mostra_\w+|piano|"
    # Guardano soltanto anche questi (21/12): prima contavano come azioni, e un «ho aggiunto l'evento» dopo aver solo
    # guardato il calendario passava per vero.
    r"calendario_eventi|attivita_elenco|connettore_strumenti|ripasso|naviga)$")

# Esiti che il quaderno conta come riusciti (non sono errori) ma dove l'azione NON e' successa: l'utente ha detto no al
# pulsante, il ricontrollo non ha trovato niente, mancava un dato. Prima «mail mandata» dopo un «No» passava.
_ESITO_NON_FATTO = re.compile(
    r"(?i)^\W*(ATTENZIONE: .{0,60}non risult|L'utente NON|NON MANDATO|NON ESEGUITO|NON CHIUSO|NON ERA APERTO|MANDATO NO|"
    r"Non fatto|Non registrato|Non ancora online|"
    r"Nessun[ao]? (\w+ )?(e' stat|è stat|creat|eliminat|mandat|aggiunt)|Nessun[ao]? da |Manca|Mancano|Niente da salvare|"
    r"Sono \d+ persone: il massimo|Mandate 0 mail|Eliminate davvero 0 |Tolte 0 )")


def _nome_del_passo(descrizione: str) -> str:
    """Il nome dello strumento di un passo del quaderno («leggi_diario(azione=programma, ...)»). Il diario con
    azione=programma accende la domanda di ogni sera: e' un'azione vera, non una lettura (programma_diario)."""
    nome = descrizione.split("(", 1)[0]
    trovata = re.search(r"\bazione=(\w+)", descrizione)
    azione = trovata.group(1) if trovata else ""
    if nome == "leggi_diario" and "programma" in descrizione:
        return "programma_diario"
    # Strumenti che a seconda dell'azione guardano o cambiano qualcosa (21/12/2026): una bozza non e' una mail mandata,
    # cercare una canzone non crea una playlist, togliere un mazzo e' un'azione vera.
    if nome == "pc_finestre" and re.search(r"\b(?:affianca|metti|porta_davanti)=(?!None\b|\[\]|[,)]|$)", descrizione):
        # Affiancate davvero le due finestre, «Fatto.» risultava falso: rifatto tre volte, e in fondo «non ho fatto nessuna azione» (24/12/2026).
        return "pc_finestre_sposta"
    if nome == "posta_scrivi" and re.search(r"\bsolo_bozza=(?:True|true|1)\b", descrizione):
        return "posta_bozza"
    if nome == "ripasso" and azione == "elimina":
        return "ripasso_elimina"
    if nome == "musica" and azione in ("", "in_ascolto", "cerca"):
        return "musica_cerca"
    if nome in ("team_schede", "team_documenti") and azione in ("", "cerca", "leggi", "elenco", "da_incassare"):
        return nome + "_cerca"
    return nome


def _strumenti_del_quaderno(stato: dict) -> list[tuple[str, bool]]:
    quaderno = stato.get("quaderno")
    return [(_nome_del_passo(d), ok and not _ESITO_NON_FATTO.match(str(det or "")))
            for d, ok, det in (quaderno.passi if quaderno else [])]
