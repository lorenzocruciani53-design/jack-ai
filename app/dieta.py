"""La dieta (22/12/2026): a ogni messaggio il modello riceve solo quello che serve a quel messaggio.

Prima ogni richiesta pesava circa 13.000 token, anche «ciao»: 38 strumenti con le loro spiegazioni e 21.000 caratteri di
istruzioni (finanza, immagini, impostazioni...). Un modello piccolo con tutto quello davanti sceglie peggio lo strumento e
segue meno le regole; uno a pagamento costa di piu'. Adesso riceve:
- gli strumenti di SEMPRE (cercare, leggere un link, i conti, la memoria), e IN_BREVE quelli che si chiedono senza parole
  riconoscibili («un gatto astronauta sulla luna», «tra poco devo togliere la torta dal forno»);
- quelli che servono a questa domanda (_INTENTI), piu' quelli che le somigliano, fino a QUANTI;
- «altri_strumenti», con i nomi di tutti gli altri: se gliene serve uno lo chiede e al passo dopo ce l'ha. Cosi' nessuna
  funzione sparisce: al massimo costa un passo in piu'. Quando un controllo rimanda Jack a fare quello che ha solo detto,
  gli strumenti ci sono tutti;
- le istruzioni senza le parti che qui non c'entrano. Le regole su chi e' Jack, sul non mentire e sulla sicurezza, la memoria
  dell'utente, il Team e le app collegate non si toccano mai.
Un saluto non riceve strumenti.

Vale per le chat normali coi modelli gratuiti (ai_router decide quando). Non cambia i messaggi veri: alleggerisce solo la copia
che parte. Si spegne con JACK_DIETA=0 sul server, senza toccare il codice."""
from __future__ import annotations

import copy
import json
import os
import re

from . import parla_di_jack, testo_interno

ACCESA = os.environ.get("JACK_DIETA", "1").strip() != "0"
ALTRI = "altri_strumenti"
QUANTI = 14                  # quanti strumenti al massimo aggiunge la somiglianza (gli intenti chiari passano comunque)
_MINIMO_PER_TAGLIARE = 16    # con meno strumenti di cosi' non vale la pena
_ISTRUZIONI_MAX = 24_000     # caratteri: solo le domande su Jack ci arrivano (tutte le novita' erano 64.000)

SEMPRE = frozenset({"ricerca_web", "leggi_pagina_web", "calcola", "ricorda_informazione", "elenca_informazioni_salvate",
                    "cerca_nelle_conversazioni_passate", "leggi_allegato"})
# Sempre presenti anche questi, con la spiegazione corta: quella intera arriva se la domanda li richiama o dopo il primo uso.
IN_BREVE = {
    "crea_promemoria": "Crea un promemoria o una sveglia: Jack avvisa l'utente all'ora detta. Anche «devo fare X alle 8», «tra un'ora», «ogni lunedì».",
    "genera_immagine": "Crea un'immagine (disegno, foto, logo) e la mostra all'utente. Il prompt va scritto in inglese, molto dettagliato.",
    "registra_nel_registro": "Segna nel registro dell'utente un dato che ti racconta: spese, peso, passi, allenamenti, ore di lavoro.",
    "fai_programma": "Scrive ed esegue un programma Python per ottenere un risultato che nessun altro strumento sa dare: calcoli lunghi, simulazioni, combinazioni, dati da elaborare, file particolari. Non dire «non posso» prima di averci provato. Riempi sempre tutti i campi: nome, cosa_fa, codice, dati, prova.",
    "posta_cerca": "Cerca nelle mail dell'utente (chi gli ha scritto, mail nuove).",
    "calendario_eventi": "Gli impegni nel calendario dell'utente.",
    "team_scrivi": "Scrive un messaggio nel Team dell'utente (a tutti, a un gruppo o a una persona).",
}

# Le parole delle richieste comuni e gli strumenti che servono («posta_*» = tutti quelli che cominciano cosi'). Meglio uno di
# troppo che uno in meno: chi manca si puo' chiedere, ma costa un passo.
_INTENTI = [(re.compile(r, re.I), nomi) for r, nomi in (
    (r"\bfoto|immagin|disegn|dipint|dipingi|ritratt|illustra|\blogo\b|sfondo|wallpaper|copertina|\bmeme\b|locandina|volantin|"
     r"\bavatar\b|\bvideo\b", ("genera_immagine", "modifica_immagine", "genera_video")),
    (r"\bunisc|\bunir|\bunion|\bunific|\bmett\w+ insieme|\bdivid|\bsepar|\bspezz|\bestra[ei]|\bpagin[ae]\b|\bruot|\bgira|\bstort|\braddrizz|\bpesa|\bpeso\b|\blegger|\balleger|\balleggeri|\bcomprim|\bridu[cr]|\brimpicciol|\bridimension|"
     r"\bconvert|\btrasform|\bjpe?g\b|\bpng\b|\bwebp\b|\bheic\b|\bpdf\b|\bzip\b|\bmega\b|\bmegabyte|\b\d+ ?mb\b|\bmerge|\bsplit|\brotate|\bcompress|\bresize|\britagli|\bquadrat|\bbianco e nero|\bcollage|\bfototesser|\bfiligrana|\bscritta\b|\bpassword\b|\bspecchi|\bschiari|\bscuri|\bcontrasto|\bseppia|\bbordo\b|\bgif\b|\bpixel\b|\baffianc|\bmetadati|\bangoli\b|\bnumera", ("lavora_allegati",)),
    (r"\bsimul|\bottimizz|\bcombinazion|\bpermutazion|\bprobabilit|\bstatistic|\balgoritm|\bprogramma (?:che|per|python)|\bpython\b|\bscript\b|\bequazion|\bintegral[ei]|\bderivat[ae]|\bmatric[ei]\b|\bsequenz|\bdecifr|\bcifrar|\bcifrat|\bcodice segreto|\bmessaggio segreto|\bvenerd\S* 13|\bsomma\b|\bcifre\b|\bin quanti (?:modi|casi)|\brat[ae]\b|\binteress[ie]\b|\bcapitalizz|\banagramm|\bmedia ponderata|\bpixel\b|\bpercorso\b|\bcome minimo\b|\bquanti modi|\bnumer[oi] prim[oi]|"
     r"\bcodific|\bordin(?:a|ami|are)\b|\bduplicat|\bdoppion|\braggrupp|\bsmist|\babbin|\bincastr|\bturni\b|\bcalendario (?:delle )?partite|\bgirone|\btorneo|\bdistribui|\bripart|\bpercorso (?:più|piu) (?:breve|corto)|\bschema di|"
     r"\bpattern\b|\bsimulat|\boptimi[sz]|\bcombination|\bschedul|\bsolve\b|\brisolv|\bcostruisc|\bgenera(?:mi|re)?\b|\banalizza", ("fai_programma",)),
    (r"\bgrafic[oi]\b|\bistogramm|\bdiagramma a|\ba torta\b|\bchart\b|\bgraph\b|\bplot\b|\bgráfic|\bgraphique|\bdiagramm", ("disegna_grafico",)),
    (r"\borganigramm|\balber[oi] genealogic|\bgenealogic|\bgantt\b|\bmapp[ae] (?:concettual|mental)|\bdiagramm|\bcronoprogramm|\bschema (?:ad albero|dei|delle|della|del)\b|\borg ?chart|\bfamily tree|\bmind ?map", ("disegna_schema",)),
    (r"\bin quell[ao]\b|\bquell[ao] di prima\b|\brendil[ao]\b|\bcolor[ei]\b", ("modifica_immagine",)),
    (r"\bmeteo\b|che tempo|\bpiov|\bpiogg|\bnevic|\bneve\b|temperatur|previsioni|ombrello|\bvento\b|\bgradi\b|\bgiacca\b|"
     r"\bcappotto\b|\bcome mi vesto|\b(?:fa|far[aà]) (?:cald|fredd)",
     ("meteo",)),
    (r"\bricorda(?:mi|rmi|telo|melo|glielo)|promemori|\bsvegli|\bavvis|\bavvert|\b(?:fra|tra) (?:\d+|un|una|mezz['’]?|due|tre|poco) ?"
     r"(?:minut|or[ae]|giorn|settiman|mes)|\bdevo\b|\bdomattina\b|\bstasera\b|dimenticar|scadenz|\bscade\b|\bogni (?:giorno|mattin|ser[ae]|settiman|mese|luned|marted|mercoled|"
     r"gioved|venerd|sabato|domenica|or[ae])|tienimi aggiornat|\bcompleann|\bsegna(?:mi|ti|telo|lo)\b",
     ("crea_promemoria", "elenca_promemoria", "elimina_promemoria", "chiamami")),
    (r"approfondi|\breport\b|\brelazione\b|\bricerca\b|\bconfront", ("ricerca_approfondita", "squadra_avvia")),
    (r"\bsquadra\b|\baiutanti\b|\bciascun|\bognun[oa]\b", ("squadra_avvia",)),
    (r"\bche or[ae]|\bche giorno|\bche data|quanti giorni|\bmanca(?:no)?\b|\bfuso\b|\bora (?:a|in|di)\b", ("data_ora",)),
    (r"\bprezz|\bazion[ei]\b|\bborsa\b|bitcoin|\bbtc\b|ethereum|cripto|\bcambio\b|\bvalut[ae]\b|\bdollar|\bsterlin|\byen\b|\betf\b|quotazion|\bquota\b|"
     r"\bvale\b|\bvalgono\b|\boro\b|nasdaq|\bftse|\bs&p\b|\binvest|\bcomprare\b|\bvendere\b|\beuro (?:in|sono)\b",
     ("prezzo_finanziario",)),
    (r"\bdimentic|\bcancella\b.{0,30}\b(?:memoria|ricordo|informazion)|cosa (?:sai|ricordi|ti ricordi) di me",
     ("dimentica_informazione",)),
    (r"\bdov(?:e|'|’)|\bho (?:messo|lasciato|prestato|riposto|nascosto|parcheggiat)|\bprestat|\bnon trovo\b|\bcassett|\barmadi|"
     r"\bcantina\b|\bgarage\b|\bsoffitta\b", ("ricorda_cosa", "cerca_cosa", "dimentica_cosa")),
    (r"\bregistr|\bspes[aeo]\b|\bspendo|\bspend(?:i|iamo|ere)|\bentrat[ae]\b|\bincass|\bpagat[oa]|\bpeso\b|\bpesavo|\bkm\b|chilometr|"
     r"\bbenzina|\bcalorie|\blista\b|\bsegna|\bannota|\bscontrin|\bbollett|€|\beuro\b|\baggiung|\bpassi\b|\bcorso\b|\bcamminat|"
     r"\bbevut|\bfumat|\bcostat|\bkg\b|\bchili\b|dimagr|ingrass",
     ("registra_nel_registro", "leggi_registro", "elimina_dal_registro")),
    (r"\bchat\b|\bconversazion|\bsessioni\b", ("elimina_chat", "archivia_chat")),
    (r"^(?![\s\S]*\b(?:cancell|elimin|togli|svuot|chiud|archivi))[\s\S]*\b(?:chat|conversazion[ei]|sessioni)\b", ("guarda_chat", "scrivi_alle_chat")),
    (r"presentazion|\bslide|diapositiv|powerpoint|\bpptx?\b", ("crea_presentazione", "crea_file")),
    (r"\bword\b|\bexcel\b|\bpdf\b|\bfile\b|\bdocument|\bfoglio\b|\bcsv\b|\bscaric|\bstamp|\bcurricul|\bcv\b|\bcontratto\b|\bmodul[oi]\b|"
     r"\.?\b(?:ics|vcf|vcard)\b|\brubrica\b|\b(?:sul|nel|al|per il|in) (?:mio |suo )?calendario\b|"
     r"\bletter[ae]\b|\bverbal[ei]\b|\bguida\b|\bmanuale\b|\bmodell[oi]\b|\bdiffid|\bregolament|\bdelega\b|\bdisdett|\bcontratti\b",
     ("crea_file",)),
    (r"\bapp\b|\bsito\b|pagina web|\bgestionale\b|\bgioc|\bquiz\b|\bonline\b|\blanding\b|\bhtml\b|\bsondaggi|\binvito\b",
     ("fai_un_sito", "pubblica_app", "app_online")),
    (r"volantin|locandin|\bmenu\b|menù|\bprenot|\bvisite\b|\bcalcolatric", ("fai_un_sito",)),
    (r"interrog|ripass|\bsched[ae]\b|flashcard|\bstudi|\bverifica\b|\besam[ei]\b|\bimpar", ("ripasso", "crea_schede", "esito_scheda",
                                                                                        "programma_ripasso")),
    (r"\bdiario\b|\bgiornat|\bumore\b|\bdormit|\bsonno\b|come sto andando", ("scrivi_diario", "leggi_diario")),
    (r"\bchiama|\btelefon|\bsquill", ("chiamami",)),
    (r"\bportami|\bnaviga|\bindicazion|\bstrada\b|\barriv|\bcome (?:ci )?vado|\bmappa\b|\btraffico\b|\bdistan|\blontan[oa]\b",
     ("naviga",)),
    (r"sottofondo|\bbackground|\blavoraci\b|\bcon calma\b|\bmentre (?:dormo|faccio|lavoro)|\bstanotte\b|\blavor[oi] (?:lungo|in corso)",
     ("avvia_lavoro_in_sottofondo", "lavori_in_sottofondo", "ferma_lavoro_in_sottofondo")),
    # Le app collegate e il Team: nell'elenco ci sono solo se l'utente le ha.
    (r"\bmail\b|e-?mail|\bposta\b|gmail|outlook|\brispo|\bscriv\w* (?:a|al|alla)\b|\bscritto\b|\bmand\w*\b|\binvi[ao]|newsletter|\ballegat",
     ("posta_*", "contatti_cerca")),
    (r"calendari|\bagenda\b|appuntament|\bimpegn|\briunion|\bevent[oi]\b|\bliber[oa]\b|\bdomani\b|\bdopodomani\b|\bsettiman|\bprenot|"
     r"\bvisita\b|\balle \d|\b(?:luned|marted|mercoled|gioved|venerd|sabato|domenica)", ("calendario_*",)),
    (r"\bdrive\b|onedrive|\bfile\b|\bdocument|\bcartell|\bfogli", ("file_*", "documento_crea")),
    (r"\bmusica\b|\bcanzon|spotify|playlist|\bascolt|\bbran[oi]\b|\btraccia\b|\bsuona|\bmetti\b|\bpausa\b|\bvolume\b", ("musica", "youtube")),
    (r"youtube|\bcanale\b|\bvideo\b", ("youtube",)),
    (r"\bda fare\b|\bto-?do\b|\battivit|\bcompit|\btask\b|\blista\b|\bspunta", ("attivita_*",)),
    (r"\bcontatt|\bnumero di\b|\brubrica\b", ("contatti_cerca",)),
    (r"\bnot[ae]\b|\bappunt[oi]\b|onenote", ("note_*",)),
    (r"notion|dropbox|canva\b|\bslack\b|trello|asana\b|hubspot|github|airtable|figma|todoist|evernote|\bconnettor", ("connettore_*",)),
    (r"\bteam\b|\bclient[ei]\b|\bpreventiv|\bfattur|\bmagazzin|\bmanutenzion|\bimpiant|\bintervent|\bcolleg(?:a|hi)\b|\bscadenz|"
     r"\bincass|\bsollecit|\bgruppo\b|\bsched[ae]\b|\bmodul[oi]\b|\bscriv|\bdi'? a\b|\bavvis|\bragazz[ie]\b|\bpagat[oa]\b|"
     r"\brapportin|\bhaccp\b|\bturn[io]\b|\bdichiarazion|\bcertificat|\bsopralluog|\bregistr[oi]\b|\bcantier|\bpdf\b|\bstamp",
     ("team_*",)),
    (r"\bpc\b|\bcomputer\b|\bsblocca|\baccedi", ("pc_accedi",)),
)]

# Istruzioni che servono solo con certi argomenti: titolo del paragrafo, parole che lo richiamano, strumenti che lo richiamano.
_FINANZA = re.compile(
    r"(?i)\bazion[ei]\b|\bborsa\b|\betf\b|\bfond[oi]\b|\binvest|trading|\btrader|cripto|bitcoin|\bmutuo|\binteress[ie]\b|rendiment|"
    r"obbligazion|\bbtp\b|risparmi|\btass[ae]\b|plusvalenz|\bleva\b|futures?\b|\bforex\b|dividend|portafogli|\bpension|inflazion|"
    r"\bprestit|\bfinanz|\beconom|\bmercat[oi]\b|\bstop loss|\bopzion[ei]\b|\bquotazion|\bcambio\b|\bdollar|\bsoldi\b|\beuro\b|€|\$")
_IMMAGINI = re.compile(r"(?i)\bfoto|immagin|disegn|dipin|ritratt|illustra|\blogo\b|sfondo|\bvideo\b|copertina|locandina|volantin|\bmeme\b")
_PC = re.compile(r"(?i)\bpc\b|computer|whatsapp|\bchiudi|\bapri\b|\bvolume\b|\bblocca|\bspegni|\bschermo\b|\bpaint\b|\bcode\b")
_A_TEMA = (("FINANZA", _FINANZA, {"prezzo_finanziario"}), ("IMMAGINI E VIDEO", _IMMAGINI, {"genera_immagine", "genera_video"}),
           ("MODIFICARE LE FOTO", _IMMAGINI, {"modifica_immagine"}), ("COMANDI SEMPLICI SUL PC", _PC, {"pc_apri"}))
# Servono solo quando si parla di Jack stesso, delle sue funzioni e delle impostazioni.
_SU_JACK = ("COSA SAI FARE", "Impostazioni (ingranaggio", "L'app: se la chiudono")
# Come e' fatta l'app: pulsanti, piani, impostazioni, programmi. Arrivavano per una parola in comune: «scrivi un messaggio per dire a Marco che arrivo tardi» si
# portava dietro il listino e le impostazioni, 980 token su 8.900 (26/12/2026). Restano se si nomina l'app o qualcosa che ha a che fare con lei.
_COM_E_FATTA = ("A CHE PUNTO E' OGNI CHAT", "QUANTO TI RESTA", "RIASSUNTO DI UNA CHAT", "PIU' CHAT", "FORMA E RIGENERA", "SCHERMO (", "APP (", "RISPOSTE (", "PIANI, ", "PIANI E JACK CODE",
                "ACCOUNT PIU' PROTETTO", "PICCOLE COSE", "DATI PIU' PROTETTI", "PIU' VELOCE", "PIANO PIU' CHIARO", "GUIDA PROTEGGI", "VERIFICA IN DUE PASSAGGI", "CHAT (", "JACK PER LINUX", "COPIA SETTIMANALE",
                "JACK COME APP", "GIRO DELLE NOVITA'", "TOLTI (", "LAVAGNA (", "AGGIORNAMENTI E MAC", "GRAFICA (", "ARCHIVIO E LINK", "IMPOSTAZIONI RINNOVATE", "CREDITO (", "LEGALE, SICUREZZA", "VOCE RINNOVATA", "VOCE (",
                "LOGO (", "APP DA SCARICARE", "MESSAGGI (", "DOCUMENTI: ", "PANNELLO DI JACK CODE", "VELOCITA' E APP", "COLLEGARE E SCOLLEGARE")
_NOMINA_L_APP = re.compile(r"(?i)\b(?:jack|app|applicazion\w+|abbonament\w+|pian[oi]|plus|pro|max|gratis|gratuit\w+|credit[oi]|limit[ei]|impostazion\w+|notific\w+|account|profilo|chat|conversazion\w+|messaggi|voc[ei]|vocal[ei]|"
                           r"microfono|tema|widget|colleg\w+|scolleg\w+|connett\w+|privacy|sicurezza|password|codic[ei]|code|pin|pc|computer|portatile|mac|linux|windows|telefono|cellulare|iphone|android|schermo|aggiorn\w+|"
                           r"archivi\w*|logo|grafica|lavagna|scaric\w+|install\w+|pag(?:o|are|amento|amenti)|legal[ei]|termini|assistenza|icon[ae]|pulsant[ei]|menu|dati|funzion\w+|novit[aà]|impost\w+|link|copia|modific\w+|"
                           r"rispost[ae]|disdi\w+|rimbors\w+|cancell\w+|elimin\w+)\b")
# In un saluto non servono: strumenti, metodo, pulsanti.
_NON_AL_SALUTO = ("RICERCA SUL WEB", "CONTI, ORA", "LINK, MEMORIA", "COME RAGIONI", "MEMORIA AUTOMATICA", "PULSANTI SOTTO",
                  "RAGIONAMENTO", "Limiti veri", "Non inventare funzioni", "Se ti viene chiesto di accedere")
_NOVITA_CON_DATA = re.compile(r"^[A-ZÀ-Ý][^\n:.]{3,60}\(\d{1,2}/\d{1,2}[^)]*\)")   # «IDEA → APP ONLINE (18/12): ...»
# Un file di solo testo a chi non ha chiesto un file: il testo si legge e si copia nella risposta.
VUOLE_UN_FILE = re.compile(r"(?i)\bfiles?\b|\btxt\b|\bword\b|\bexcel\b|\bpdf\b|\bdocument|\bfoglio\b|\bcsv\b|\bscaric|\bstamp|\bsalv|\besport|\bconvert|\ballegat|\bappunti\b")
_NOME_STRUMENTO = re.compile(r"\b[a-z]+(?:_[a-z0-9]+)+\b")

_CONTROLLO = testo_interno.CONTROLLO
_SALUTO = re.compile(
    r"(?i)^[\W_]*(?:(?:ciao|ehi|hey|ehil[aà]|salve|buon ?giorno|buona ?sera|buona ?notte|buon pomeriggio|come (?:stai|va|butta)|tutto bene|"
    r"che fai|grazie(?: mille| tante| infinite)?|ti ringrazio|ok|okay|va bene|perfetto|ottimo|bene|bravo|grande|capito|a (?:dopo|domani|presto)|"
    r"notte|jack|bella|hello|hi|good morning|thanks|thank you)[\W_]*){1,4}$")

# L'ultima risposta di Jack aspettava qualcosa: «Procedo?», «Se vuoi ti creo un promemoria.» Li' «ok» vuol dire «fallo».
_ASPETTA_RISPOSTA = re.compile(r"(?i)\?|\bse (?:vuoi|preferisci|ti va|ti serve)\b|\bposso\b|\bpotrei\b|\bdimmi\b|\bfammi sapere\b|"
                               r"\bconferm|\bprocedo\b|\bpront[oa] a\b|\bbasta (?:un|che|dire)\b")

_PAROLA = re.compile(r"[a-zà-ÿ0-9]{3,}")
_VUOTE = frozenset((
    "che per una uno del dei della delle con non come anche alla alle sul sulla nel nella gli lei lui suo sua mio mia tuo tua poi fai "
    "fare puo piu ora the and you dal dalla tra fra ogni solo quando questo questa quello quella usa usalo utente jack mai sempre cosa "
    "chi dove sono hai mi ti ci vi si no se un il lo la le di da in su al ai dopo prima tutti tutte tutto molto poco ancora gia ecco "
    "vuole chiede serve modo parte esempio").split())


def _testo(m: dict) -> str:
    c = m.get("content")
    if isinstance(c, list):  # messaggi con foto: le parti di testo
        c = " ".join(str(x.get("text") or "") for x in c if isinstance(x, dict))
    return c if isinstance(c, str) else ""


# Le note che l'app mette in fondo alla domanda non sono parole di chi scrive: una scheda del manuale che parla di siti e di file metteva in mano all'AI gli
# strumenti per i siti e i file (24/12/2026).
_NOTE_DELL_APP = ("[Dal manuale di Jack", "[Nota dell'app", "[COME SCRIVERE LA RISPOSTA", "[SE DA QUESTE PAROLE", "[CHI SCRIVE ")


def solo_sue(testo: str) -> str:
    """Il messaggio come l'ha scritto l'utente, senza le note dell'app."""
    if "\n\n[" not in testo:
        return testo
    pezzi = re.split(r"\n\n(?=\[)", testo)
    return "\n\n".join([pezzi[0], *(p for p in pezzi[1:] if not p.startswith(_NOTE_DELL_APP))])


def _di_utente(messages: list[dict]) -> list[str]:
    return [t for m in messages if m.get("role") == "user" and (t := solo_sue(_testo(m))) and not t.startswith(_CONTROLLO) and not testo_interno.e_una_nota(t)]


def domanda(messages: list[dict]) -> str:
    """Di cosa si parla: gli ultimi due messaggi dell'utente e la fine dell'ultima risposta di Jack («Vuoi che ti crei un
    promemoria?» «si'»)."""
    utente = [t[:1500] for t in _di_utente(messages)[-2:]]
    di_jack = [t for m in messages if m.get("role") == "assistant" and (t := _testo(m).strip())]
    return " ".join([*utente, di_jack[-1][-300:] if di_jack else ""])


def _rimandato(messages: list[dict]) -> bool:
    """Un controllo ha rimandato Jack a fare quello che aveva solo detto (le note «Controllo automatico» di ai_router)."""
    return any(m.get("role") == "user" and _testo(m).startswith(_CONTROLLO) for m in messages)


def e_un_saluto(messages: list[dict]) -> bool:
    """L'ultimo messaggio e' solo un saluto o un grazie, e Jack non aspettava una risposta («Procedo?» «ok» non lo e')."""
    utente = _di_utente(messages)
    if not utente or len(utente[-1]) > 60 or not _SALUTO.match(utente[-1]) or _rimandato(messages):
        return False
    if any(m.get("role") == "tool" for m in messages[-6:]):
        return False
    di_jack = [t for m in messages if m.get("role") == "assistant" and (t := _testo(m).strip())]
    return not (di_jack and _ASPETTA_RISPOSTA.search(di_jack[-1][-300:]))


def _nome(t: dict) -> str:
    return t["function"]["name"]


def _breve(t: dict) -> dict:
    """Lo stesso strumento con la spiegazione corta: nomi e tipi dei dati restano, le loro spiegazioni lunghe si accorciano."""
    corto = copy.deepcopy(t)
    f = corto["function"]
    f["description"] = IN_BREVE[f["name"]]
    for dato in ((f.get("parameters") or {}).get("properties") or {}).values():
        if isinstance(dato, dict) and len(str(dato.get("description") or "")) > 90:
            dato["description"] = str(dato["description"])[:90].rsplit(" ", 1)[0] + "…"
    return corto


def _trova(nomi, ci_sono: set[str]) -> set[str]:
    return {n for voce in nomi for n in ci_sono if n == voce or (voce.endswith("*") and n.startswith(voce[:-1]))}


def per_la_domanda(testo: str, ci_sono) -> set[str]:
    """Gli strumenti (tra quelli che ci sono) che servono a una richiesta che dice queste parole."""
    ci_sono = set(ci_sono)
    return set().union(set(), *(_trova(nomi, ci_sono) for r, nomi in _INTENTI if r.search(testo or "")))


def _radici(testo: str) -> set[str]:
    return {p[:5] for p in _PAROLA.findall((testo or "").lower()) if p not in _VUOTE}


def _simili(testo: str, tools: list[dict]) -> list[str]:
    """Gli strumenti la cui spiegazione somiglia di piu' alle parole dell'utente (le parole rare contano di piu')."""
    cercate = _radici(testo)
    radici = [_radici(_nome(t).replace("_", " ") + " " + str(t["function"].get("description") or "")) for t in tools]
    quante: dict[str, int] = {}
    for rs in radici:
        for r in rs:
            quante[r] = quante.get(r, 0) + 1
    punti = sorted(((sum(1 / quante[r] for r in rs & cercate), i) for i, rs in enumerate(radici)), key=lambda x: (-x[0], x[1]))
    return [_nome(tools[i]) for p, i in punti if p >= 0.5]


def gia_in_uso(messages: list[dict]) -> set[str]:
    """Gli strumenti chiamati in questa richiesta, e quelli chiesti con «altri_strumenti»."""
    nomi: set[str] = set()
    for m in messages:
        if m.get("role") == "tool" and isinstance(m.get("content"), str) and "NON SCRITTO" in m["content"][:200]:   # «Usa crea_file con…»: al passo dopo ce l'ha davanti
            nomi |= set(re.findall(r"\bUsa (crea_file|crea_presentazione)\b", m["content"][:1500]))
        for c in m.get("tool_calls") or []:
            f = c.get("function") if isinstance(c, dict) else None
            if not isinstance(f, dict):
                continue
            nomi.add(str(f.get("name") or ""))
            if f.get("name") == ALTRI:
                nomi |= set(_NOME_STRUMENTO.findall(str(f.get("arguments") or ""))) | set(re.findall(r"[a-z]{4,}", str(f.get("arguments") or "")))
    return nomi


_ELENCO = "che qui non vedi: "


def _altri(fuori: list[str]) -> dict:
    return {"type": "function", "function": {
        "name": ALTRI,
        "description": ("Hai anche questi strumenti, " + _ELENCO + ", ".join(fuori) + ". Se per la richiesta ne serve uno, chiama "
                        "questa funzione coi nomi: li hai subito e poi li usi. Non dire mai che non puoi fare una cosa di questo elenco."),
        "parameters": {"type": "object", "properties": {"nomi": {
            "type": "array", "items": {"type": "string"}, "description": "I nomi degli strumenti che ti servono, presi dall'elenco."}},
            "required": ["nomi"]}}}


def con_anche(altri: dict, nomi: list[str]) -> dict:
    """«altri_strumenti» che elenca anche questi: quelli tolti dopo la dieta, per una riserva piccola. Senza, non saprebbe di averli."""
    f = altri["function"]
    return {**altri, "function": {**f, "description": f["description"].replace(_ELENCO, _ELENCO + ", ".join(nomi) + ", ", 1)}} if nomi else altri


_PER_IL_TEAM = ("team_*", "calcola")
_ANCHE_COL_TEAM = frozenset({"crea_file", "crea_promemoria", "chiamami", "posta_scrivi", "calendario_crea", "documento_crea", "crea_presentazione"})


def _nota_del_team(messages: list[dict]) -> str:
    """Il messaggio dell'utente con accanto i dati del suo Team (team_accanto.py). La nota c'e' solo nella richiesta di adesso, mai nella
    storia: vale anche se dopo Jack ha avuto un controllo o una nota. Guardando solo l'ultimo messaggio, dalla seconda ricerca in poi le
    istruzioni tornavano intere e Groq rifiutava tutto (25/12/2026)."""
    return next((t for m in reversed(messages) if m.get("role") == "user" and "\n\n[Nota dell'app, dal Team" in (t := _testo(m))), "")


_DA_FUORI = frozenset({"ricerca_web", "leggi_pagina_web", "ricerca_approfondita", "approfondisci", "altri_strumenti"})
_UNA_LETTURA, _TUTTE_LE_LETTURE = 3_500, 6_000


def _letti_fuori(messages: list[dict]) -> list[int]:
    """I posti dei risultati presi dal web in questa richiesta."""
    nomi = {c.get("id"): (c.get("function") or {}).get("name") for m in messages for c in m.get("tool_calls") or []}
    return [i for i, m in enumerate(messages) if m.get("role") == "tool" and (nomi.get(m.get("tool_call_id")) in _DA_FUORI or len(str(m.get("content") or "")) > 2 * _TUTTE_LE_LETTURE)]


def _letture_corte(messages: list[dict]) -> list[dict]:
    """Accanto ai dati del Team ci sono solo AI con richieste corte: una pagina web intera (12.000 caratteri) le faceva rifiutare tutte.
    La piu' recente resta piu' lunga; si taglia a fine riga."""
    fuori, spazio = list(messages), _TUTTE_LE_LETTURE
    for i in reversed(_letti_fuori(messages)):
        testo, tetto = messages[i].get("content"), min(_UNA_LETTURA, max(spazio, 600))
        if isinstance(testo, str) and len(testo) > tetto:
            fuori[i] = {**messages[i], "content": testo[:tetto].rsplit("\n", 1)[0] + "\n(il resto è tolto: basta questo per rispondere)"}
            testo = fuori[i]["content"]
        spazio -= len(testo or "")
    return fuori


def del_team(messages: list[dict]) -> bool:
    return bool(_nota_del_team(messages))


# Per una domanda sul Team le regole generali (trading, video, funzioni di Jack) sono peso e basta: le AI che possono leggere quei
# dati (Groq) rifiutano le richieste oltre 8.000 token, e il 25/12/2026 le istruzioni da sole ne prendevano 7.000.
_NON_PER_IL_TEAM = ("FINANZA", "IMMAGINI E VIDEO", "MODIFICARE LE FOTO", "COMANDI SEMPLICI", "MEMORIA AUTOMATICA", "FORMATO DELLE RISPOSTE", "PULSANTI SOTTO", "Se ti viene chiesto di accedere", "Limiti veri",
                    "Non inventare funzioni", "CHI TI SCRIVE", "RAGIONAMENTO", "Moduli che può usare")
_REGOLE_DEL_TEAM = ("Rispondi in italiano, dando del tu. NON MENTIRE MAI: di' di aver scritto, cambiato o mandato qualcosa solo se in questa risposta uno strumento l'ha fatto e il suo esito lo conferma. I dati della nota dell'app valgono "
                    "più di quello che ricordi; quello che non c'è si dice, non si inventa. Pagare, comprare e firmare lo fa l'utente. Fai una domanda solo se senza non si può andare avanti.")


def _sistema_del_team(testo: str, nota: str) -> str:
    """Le istruzioni per una domanda che ha gia' accanto i dati del Team. Quello che non si riconosce resta (istruzioni dell'utente, progetto, memoria)."""
    restano, messa = [], False
    for par in testo.split("\n\n"):
        p = par.strip()
        if p.startswith("Ti chiami Jack"):
            restano.append("Ti chiami Jack, l'assistente creato da Lorenzo Cruciani e Gianluca Neroni. Non nominare mai altri modelli o aziende di intelligenza artificiale.")
            continue
        if p.startswith("Rispondi in italiano a meno"):
            continue
        if "L'utente fa parte del Team" in p:   # delle schede bastano quelle nella nota: li' ci sono gia' i campi
            righe = p[p.index("L'utente fa parte del Team"):].split("\n")
            restano.append("\n".join(r for r in righe if not r.startswith(("Moduli che", "Schede del Team", "Per preventivi e", "Se chiede un consiglio")) and (not (m := _RIGA_SCHEDA.match(r)) or f"(scheda {m[1]}," in nota)))
            continue
        if p.startswith((*_NON_PER_UNA_DOMANDA, *_NON_PER_IL_TEAM, *_SU_JACK)) or _NOVITA_CON_DATA.match(p):
            if not messa:
                restano.append(_REGOLE_DEL_TEAM)
                messa = True
            continue
        restano.append(par)
    return "\n\n".join(restano)


_RIGA_SCHEDA = re.compile(r"^([a-z_]+\.[a-z_]+): ")


def scegli(messages: list[dict], tools: list[dict]) -> list[dict]:
    """Gli strumenti per questa richiesta, nell'ordine di prima; in fondo «altri_strumenti» se qualcuno resta fuori."""
    if len(tools) <= _MINIMO_PER_TAGLIARE:
        return tools
    if del_team(messages):   # le righe del Team sono gia' davanti: pochi strumenti, quelli per scriverci (25/12/2026)
        ci_sono = {_nome(t) for t in tools}
        if "L'ATTIVITÀ:" in _nota_del_team(messages) and len(_letti_fuori(messages)) < 2:   # idee e concorrenti: si guarda anche fuori
            ci_sono_fuori = ci_sono & {"ricerca_web", "leggi_pagina_web"}
        else:
            ci_sono_fuori = set()
        scelti = ci_sono_fuori | _trova(_PER_IL_TEAM, ci_sono) | (ci_sono & gia_in_uso(messages)) | {n for n in per_la_domanda(domanda(messages), ci_sono) if n in _ANCHE_COL_TEAM}
        if len(_letti_fuori(messages)) >= 2:   # ha gia' letto abbastanza: adesso risponde
            scelti -= _DA_FUORI
        return [t for t in tools if _nome(t) in scelti] + [_altri([_nome(t) for t in tools if _nome(t) not in scelti])]
    if _rimandato(messages):
        return tools
    testo = domanda(messages)
    ci_sono = {_nome(t) for t in tools}
    scelti = (ci_sono & SEMPRE) | (ci_sono & gia_in_uso(messages)) | per_la_domanda(testo, ci_sono)
    for nome in _simili(testo, tools):
        if len(scelti) >= QUANTI:
            break
        scelti.add(nome)
    brevi = (ci_sono & set(IN_BREVE)) - scelti
    fuori = [_nome(t) for t in tools if _nome(t) not in scelti | brevi]
    if len(fuori) < 5:
        return tools
    return [_breve(t) if _nome(t) in brevi else t for t in tools if _nome(t) in scelti | brevi] + [_altri(fuori)]


def istruzioni(testo: str, parole: str, tenuti: set[str], tutti: set[str], su_jack: bool = False, saluto: bool = False,
               richiamati: set[str] = frozenset()) -> str:
    """Le istruzioni senza i paragrafi che per questa domanda non servono. Si toglie solo quello che si riconosce dal titolo:
    ogni altro paragrafo (regole, memoria, Team, app collegate, istruzioni dell'utente) resta. tenuti: gli strumenti che ci
    sono; richiamati: quelli chiamati in causa dalla domanda o gia' usati (non quelli presenti sempre)."""
    via = tutti - tenuti
    restano = []
    for par in testo.split("\n\n"):
        p = par.strip()
        if not su_jack and p.startswith(_SU_JACK):
            continue
        if saluto and p.startswith(_NON_AL_SALUTO):
            continue
        tema = next(((r, nomi) for titolo, r, nomi in _A_TEMA if p.startswith(titolo)), None)
        if tema and not su_jack and not tema[0].search(parole) and not tema[1] & richiamati:
            continue
        if not su_jack and p.startswith(_COM_E_FATTA) and not _NOMINA_L_APP.search(parole):
            continue
        if not su_jack and _NOVITA_CON_DATA.match(p):
            nomi = set(_NOME_STRUMENTO.findall(p))
            if nomi & via and not nomi & tenuti:   # spiega solo strumenti che questa volta non ci sono
                continue
        restano.append(par)
    # «Cosa sai fare?» si portava dietro tutte le novita' (64.000 caratteri): le prime che stanno nel tetto, dalla fine.
    lunghezza = sum(len(x) + 2 for x in restano)
    for i in range(len(restano) - 1, -1, -1):
        if lunghezza <= _ISTRUZIONI_MAX:
            break
        if _NOVITA_CON_DATA.match(restano[i].strip()):
            lunghezza -= len(restano[i]) + 2
            del restano[i]
    return "\n\n".join(restano)


# Una domanda e basta (un fatto, una legge, come si fa una cosa): le regole per usare gli strumenti, le novita' e i limiti di Jack la confondono e basta.
_NON_PER_UNA_DOMANDA = ("Rispondi a domande,", "RICERCA SUL WEB", "CONTI, ORA", "LINK, MEMORIA", "COME RAGIONI", "In questa chat non comandi", "Limiti veri", "Non inventare funzioni",
                        "COME FUNZIONA JACK", "IMPOSTAZIONI (ingranaggio", "PIANI: ", "IL CODICE PER ENTRARE", "CODICE, PROGRAMMI, SITI", "COSE UTILI DA SAPERE", "ADDEBITO CHE NON SI RICONOSCE", "WHATSAPP E LE ALTRE CHAT", "REGOLA N.1")
_PER_UNA_DOMANDA = ("NON MENTIRE MAI. Se una cosa non la sai, dillo. Non dire di aver fatto, controllato, letto o cercato qualcosa se in questa risposta non l'hai fatto con uno strumento.\n\n"
                    "COME RAGIONI: capisci lo scopo vero, non solo le parole, e rispondi a tutto quello che chiede, anche alla cosa detta di passaggio. Se c'e' un pericolo (gas, corrente, farmaci, sostanze, "
                    "batterie, truffe) dillo per primo. I fatti che hai davanti (manuale, pagine lette, conti dell'app) valgono piu' di quello che ricordi. Un numero, una data o una regola di cui non sei "
                    "certo e che non hai davanti si cerca con ricerca_web, o si dice che va controllata e dove. I conti si fanno con calcola. Fai una domanda solo se senza non si puo' rispondere.")
_PER_RISPONDERE = frozenset({"ricerca_web", "leggi_pagina_web", "calcola", "ricorda_informazione"})


# «Che piano ho?», «mi puoi chiamare domani?», «come ti collego la posta?»: forse parla di Jack, e allora le cose dette qui sopra servono. Le formule di cortesia non contano.
_CORTESIA = re.compile(r"(?i)\b(?:mi |ci )?(?:puoi|potresti|sai|sapresti|riesci a|riusciresti a|sei capace di) (?:mica )?(?:dir|spiegar|aiutar|consigliar|dar|fare? un|elencar|riassumer|calcolar|suggerir|indicar|come|cosa|se|quant\w+|qual\w*|quando|dove|perch[eé])\w*|"
                       r"\bsecondo te\b|\b(?:cosa|che) ne pensi\b|\bmi (?:dici|spieghi|aiuti|consigli|dai)\b|\bti (?:chiedo|ringrazio|spiego|prego|dico)\b|\bhai (?:qualche|un) (?:consiglio|idea|suggerimento)\w*|\bgrazie\b|\bciao\b")
_FORSE_SU_JACK = re.compile(r"(?i)\b(?:tu|ti|te|tuo|tua|tuoi|tue|sei|hai|puoi|sai|riesci|potresti|jack|app|abbonament\w+|pian[oi]|plus|pro|max|gratis|gratuit\w+|credit[oi]|messagg\w+|limit[ei]|impostazion\w+|notific\w+|account|"
                            r"profilo|chat|voc[ei]|vocal\w+|microfono|sfondo|tema|widget|colleg\w+|connett\w+|memoria|ricord\w+|dimentic\w+|privacy|squadra|team|telegram|alexa|promemoria|sveglia|agenda|calendario|impegn[io]|appuntament\w+|"
                            r"chiam\w+|telefonat\w+|mail|email|posta|whatsapp|schermo|computer|pc|file|cartell\w+|disegn\w*|immagin[ei]|foto|video|music\w+|canzon\w+|accend\w+|spegn\w+|apri\w*|manda\w*|invia\w*)\b")


def _una_domanda(messages: list[dict], tools: list[dict]) -> tuple[list[dict], list[dict]]:
    """La richiesta per una domanda e basta: quattro strumenti (e l'elenco degli altri), poche regole."""
    testo, tutti = domanda(messages), {_nome(t) for t in tools}
    tenuti = (tutti & _PER_RISPONDERE) | (tutti & gia_in_uso(messages)) | per_la_domanda(testo, tutti)
    fuori = [_nome(t) for t in tools if _nome(t) not in tenuti]
    scelti = [t for t in tools if _nome(t) in tenuti] + ([_altri(fuori)] if fuori else [])
    restano, messa = [], False
    for par in messages[0]["content"].split("\n\n"):
        p = par.strip()
        if p.startswith(_NON_PER_UNA_DOMANDA) or _NOVITA_CON_DATA.match(p) or p.startswith(_SU_JACK):
            if not messa:
                restano.append(_PER_UNA_DOMANDA)
                messa = True
            continue
        tema = next(((r, nomi) for titolo, r, nomi in _A_TEMA if p.startswith(titolo)), None)
        if tema and not tema[0].search(testo):
            continue
        restano.append(par)
    return [{**messages[0], "content": "\n\n".join(restano)}, *messages[1:]], scelti


def richiesta(messages: list[dict], tools: list[dict] | None, su_jack: bool = False, senza: bool = False, una_domanda: bool = False) -> tuple[list[dict], list[dict] | None]:
    """La stessa richiesta, a dieta. I messaggi e gli strumenti dati non si toccano: torna una copia leggera. senza: basta scrivere (formato.senza_strumenti)."""
    if not messages or messages[0].get("role") != "system" or not isinstance(messages[0].get("content"), str) or not tools and not del_team(messages):
        return messages, tools
    tools = tools or []
    if su_jack and (nota := _nota_del_team(messages)):   # «Jack» scritto in un controllo dell'app non e' una domanda su di lui
        su_jack = nota == next((_testo(m) for m in reversed(messages) if m.get("role") == "user"), "")
    saluto = e_un_saluto(messages)
    if (una_domanda and not (su_jack or senza or saluto or del_team(messages) or _rimandato(messages)) and len(tools) > _MINIMO_PER_TAGLIARE
            and not _FORSE_SU_JACK.search(_CORTESIA.sub(" ", " ".join(parla_di_jack.senza_chiamarlo(t[:1500]) for t in _di_utente(messages)[-2:])))):
        return _una_domanda(messages, tools)
    scelti = [] if saluto or senza and not _rimandato(messages) else scegli(messages, tools)
    if del_team(messages) and not su_jack:
        nota = _nota_del_team(messages)
        return [{**messages[0], "content": _sistema_del_team(messages[0]["content"], nota)}, *_letture_corte(messages)[1:]], scelti or None
    tutti, tenuti, parole = {_nome(t) for t in tools}, {_nome(t) for t in scelti}, domanda(messages)
    testo = istruzioni(messages[0]["content"], parole, tenuti, tutti, su_jack, saluto,
                       gia_in_uso(messages) | per_la_domanda(parole, tutti))
    return [{**messages[0], "content": testo}, *messages[1:]], scelti or None


def chiede_altro(messages: list[dict]) -> bool:
    """In questi messaggi ha chiesto altri strumenti, o un controllo l'ha rimandato a fare la cosa: la richiesta scelta all'inizio non basta piu'."""
    return _rimandato(messages) or any(m.get("role") == "tool" and "NON SCRITTO" in str(m.get("content") or "")[:200] or any(
        isinstance(c, dict) and (c.get("function") or {}).get("name") == ALTRI for c in m.get("tool_calls") or []) for m in messages)


def dopo_l_inizio(messages: list[dict], tools: list[dict], inizio: str, su_jack: bool = False, senza: bool = False, una_domanda: bool = False) -> str:
    """Le istruzioni quando l'inizio (uguale per tutti) e gli strumenti sono gia' nella memoria del servizio e si rileggono quasi gratis: quelli restano
    interi, a dieta va solo quello che viene dopo e si paga pieno."""
    resto = messages[0]["content"][len(inizio):]
    leggeri, _ = richiesta([{**messages[0], "content": resto}, *messages[1:]], tools, su_jack, senza, una_domanda)
    testo = leggeri[0]["content"].replace(_PER_UNA_DOMANDA, "").strip()   # quelle regole sono gia' nell'inizio, per esteso
    return inizio + ("\n\n" + testo if testo else "")


def dai_altri(argomenti: dict, tools: list[dict]) -> str:
    """La risposta di «altri_strumenti»: cosa fanno quelli chiesti. Al passo dopo ci sono davvero (gia_in_uso)."""
    valori = argomenti.values() if isinstance(argomenti, dict) else [argomenti]
    grezzo = " ".join(str(x) for v in valori for x in (v if isinstance(v, (list, tuple)) else [v]))
    per_nome = {_nome(t): t for t in tools}
    chiesti = [n for n in per_nome if re.search(rf"(?<![a-z_]){re.escape(n)}(?![a-z_])", grezzo)]
    if not chiesti:
        # Ha scritto cosa vuole fare, non un nome.
        chiesti = [n for n in per_nome if n in per_la_domanda(grezzo, per_nome)][:4] or _simili(grezzo, tools)[:3]
    if not chiesti:
        return "Nessuno strumento si chiama cosi'. Scegli i nomi dall'elenco, oppure di' con chiarezza che questa cosa non la puoi fare."
    return ("Adesso li hai, chiamali: " + "; ".join(
        f"{n} ({' '.join(str(per_nome[n]['function'].get('description') or '').split())[:160]})" for n in chiesti)
        + ". Non hai ancora fatto niente: lo farai chiamandoli.")
