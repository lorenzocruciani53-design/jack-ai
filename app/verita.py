"""Jack non mente: riconosce quando una risposta dice di aver fatto una cosa che non e' stata fatta.

Stava in ai_router.py, diviso il 22/12/2026: li' i nomi restano gli stessi (ai_router li importa da qui)."""
from __future__ import annotations

import contextvars
import functools
import re
import sys
import unicodedata
from datetime import datetime
from zoneinfo import ZoneInfo

from . import argini, cerco_ora, codice, strumenti
from . import azioni_pc, citazioni
from . import campi, da_scrivere, testo_in_chat
from . import controllo_finale, detto_fatto, fine_lavoro, lavoro_pc, pagamenti_detti
from . import dopo_la_domanda, estranei, fatto_lingue, gia_concluso, quale_fatto
from . import team_accanto, team_conti
from . import comando_esatto, lo_fa_jack, per_intero
from .richieste_leggere import (
    _ESITO_NON_FATTO, _SOLO_GUARDA, _nome_del_passo, _strumenti_del_quaderno,
)


# Vero dentro un lavoro in sottofondo (vedi lavori.py): piu' passaggi, pensiero «alto»
# e niente strumenti per far partire altri lavori (un lavoro non ne apre altri a catena).
_IN_LAVORO: contextvars.ContextVar = contextvars.ContextVar("jack_in_lavoro", default=False)
# Il numero della mano, dentro una mano della squadra (squadra.py): risposte rapide, niente ragionamento profondo,
# niente lavori o altre squadre a catena. 0 fuori dalla squadra.
_MANO: contextvars.ContextVar = contextvars.ContextVar("jack_mano", default=0)

# L'utente dice che Jack non ha fatto una cosa, o che ha detto il falso.
_CONTESTA = re.compile(r"(?i)\b(non (hai|l'hai|li hai|lo hai|la hai|ha) (\w+ ){0,2}(inviat|mandat|scritt|fatt|apert|cliccat|"
                       r"spedit|risposto)|non (e'|è) (arrivat|partit|vero)|non (c'e'|c'è) niente|bugi[ae]|ment(i|ito)\b|"
                       r"falso|non (ha )?funzionat)|"
                       # «per quale motivo parli senza fare nulla?», «non sa fare un cazzo» (21/12, Paint su PC2)
                       r"\b(parli|parla) (e basta|e non fai|senza fare)|\bsenza fare (nulla|niente)\b|"
                       r"\bnon (fai|stai facendo|sai fare|sa fare) (nulla|niente|un cazzo|una mazza)\b|"
                       r"\bmi prendi in giro\b|\bnon (e'|è) successo niente\b")

_A_PAROLE = re.compile(
    r"(?i)\b(ho (gia' |già )?(letto|controllato|guardato|visto|aperto|mandato|inviato|scritto|cliccato|cercato(?!\s+di\b)|risposto|"
    r"pensato|sistemato|organizzato)\b|mi occupo io|non ho accesso|non posso accedere|"
    r"(messaggio|mail)( \w+)? (inviat|mandat|spedit)|\b(inviat|mandat|spedit)[oa] a\b|"
    r"non mi hai chiesto di aprir|non posso (controllare|leggere|vedere|aprire) (i |le |il |la )?(tuoi |tue |messaggi|chat|"
    r"mail|gruppo|whatsapp)|non vedo (nessun|alcun)[oa]? (messagg|mail|chat)|(su|in|da) (che|quale) (canale|app)\b|"
    r"dimmi (su|in|da) (che|quale) (app|canale)|vuoi che (controlli|guardi|vada a (vedere|guardare|controllare)|apra|legga)\b|"
    r"non (riesco|posso) a? ?saperlo senza (guardare|controllare))")
_HA_GUARDATO = re.compile(r"(?i)\bho (?:gi[aà]['’]? )?(?:letto|controllato|guardato|visto|cercato(?!\s+di\b))\b")
_NON_L_HAI_FATTO = ("(Controllo automatico di Jack, non dell'utente) Nella risposta dici di aver letto o fatto qualcosa, "
                    "oppure che non puoi guardare, ma non hai usato nessuno strumento. Il PC dell'utente e' collegato: "
                    "se la richiesta riguarda le sue app, i suoi messaggi o le sue mail, vai a guardare adesso con gli "
                    "strumenti pc_* (pc_apri «whatsapp», «posta»...). Se invece non serve il PC, rispondi senza dire di "
                    "aver fatto qualcosa che non hai fatto.")

# «Ho cercato meglio per sabato sera», e non aveva cercato niente. Con la nota qui sopra l'AI si metteva a parlare di WhatsApp e della posta, e chiedeva se cercare (30/12/2026).
_NON_L_HAI_CERCATO = ("(Controllo automatico di Jack, non dell'utente) Nella risposta dici di aver cercato, letto o guardato, ma per questa richiesta non hai usato nessuno strumento. Se quello che scrivi "
                      "viene davvero dai messaggi di prima, ripetilo senza dire che hai cercato adesso. Se no cercalo adesso con ricerca_web, e rispondi con quello che trovi. Non chiedere se cercare, non "
                      "scusarti e non parlare di questo controllo.")


def _nota_a_parole(stato: dict) -> str:
    """La nota per chi racconta quello che non ha fatto: del suo computer, o del web."""
    from . import mai_cercato   # solo qui: verita la usano quasi tutti
    return _NON_L_HAI_CERCATO if "ricerca_web" in str(stato.get("nomi_attivi") or "") and mai_cercato.dal_web(stato) else _NON_L_HAI_FATTO


_NON_L_HAI_LETTO = ("(Controllo automatico di Jack, non dell'utente) Rispondi su un file della cartella senza averlo "
                    "letto: aprilo adesso con leggi_file (o elenca_cartella, o un comando) e rispondi con quello che c'e' "
                    "davvero scritto.")
_FILE_NOMINATO = re.compile(
    r"(?i)\b[\w-]+\.(txt|csv|json|py|js|ts|md|log|html?|css|xml|ini|cfg|ya?ml|db|sql|docx?|xlsx?|pdf|bat|ps1)\b")
_DICE_IL_CONTENUTO = re.compile(r"(?i)contien|c'[eè] scritt|\bdice\b|\d+ righe|conclusion|riassun|parla d|spiega|"
                                r"\bha (scritto|dentro)|uguali|doppi|identic")


def _file_a_memoria(stato: dict, testo) -> bool:
    """Prima risposta, senza strumenti, in una sessione su una cartella: racconta cosa c'e' in un file mai aperto."""
    return bool(stato.get("luogo_pc") and isinstance(testo, str) and _FILE_NOMINATO.search(testo)
                and _DICE_IL_CONTENUTO.search(testo) and "leggi_file" in str(stato.get("nomi_attivi") or ""))


# «Provo con python -m pip.» e poi niente: annuncia il passo dopo e si ferma.
_ANNUNCIA_E_SI_FERMA = re.compile(
    r"(?i)(^|[.!:\n][^\S\n]*)(ora |adesso |allora |quindi |poi )?(provo|riprovo|procedo|passo a|vado a|lancio|eseguo|installo|"
    r"controllo|faccio subito|lo faccio|me ne occupo|sposto|creo|scrivo|apro|leggo|cerco|sistemo|correggo|aggiorno|"
    r"modifico|cancello|elimino|copio|rinomino|verifico|disegno|ricopio|rifaccio|riparto|parto|inizio|comincio|"
    r"ci provo|mi metto|uso|ti mando|ti mostro|preparo)\b[^.!?\n]{0,160}[.:…!]*"
    # «Provo a usarlo per ricopiare la tua foto. Un attimo...» (21/12): la frase di attesa in fondo non salva.
    r"(\s*(un (attimo|momento|secondo)|attendi|aspetta|resta in attesa|ci vuole poco)[^.!?\n]{0,40}[.!…]*)?\s*$")
# Col pronome davanti, o quando il gesto e' un messaggio, non le riconosceva nessuno: «Gli scrivo su WhatsApp.», «Lo mando adesso.», «Ora invio il messaggio.», «Sto scrivendo a Fulvio.» restavano la risposta, e non
# partiva niente (30/12/2026: ventisei su trentuno, appena aveva letto una pagina).
_LO_GLI = r"(?:(?:glie|te |ve )l[oaie] |gliene |l[oaie] |gli )"
_ANNUNCIA_UN_GESTO = re.compile(
    r"(?i)(?:^|[.!:\n][^\S\n]*|[,;] | e (?=(?:glie|te |ve |gli |l[oaie] )))(?P<passo>(?:(?:ok|okay|va bene|perfetto|certo|bene|benissimo|d['’]accordo|ora|adesso|allora|quindi|poi|intanto|subito)[,:]? ){0,3}(?:"
    rf"{_LO_GLI}(?:subito |adesso |ora |anche |intanto |quindi |poi |io |direttamente )?(?:scrivo(?! (?:per|in (?:merito|riferimento)|a nome|riguardo)\b)|mando|invio|spedisco|inoltro|contatto|prenoto|compilo|rispondo|aggiungo|segno|salvo|metto|chiudo|carico|scarico|stampo|registro|"
    r"imposto|avviso|provo|sposto|creo|apro|leggo|sistemo|correggo|aggiorno|modifico|cancello|elimino|copio|rinomino|verifico|controllo|preparo|lancio|eseguo|installo)|"
    r"mando|spedisco|prenoto|compilo|(?:invio|inoltro|contatto|chiudo|carico|scarico|stampo)(?= (?:(?:subito|adesso|ora) )?(?:(?:il|lo|la|i|gli|le|un|una) |l['’]|tutt|quest|(?:subito|adesso|ora)\b))|"
    rf"{_LO_GLI}?(?:sto (?:scriv|mand|invi|sped|inoltr|contatt|prenot|compil|aggiung|salv|prepar|cre|apr|cerc|spost|elimin|cancell|modific|aggiorn|caric|scaric|stamp|install|sistem|corregg|controll|verific|legg|guard)\w{{0,2}}[ae]ndo\w{{0,5}}|"
    r"(?:scriver|mander|invier|spedir|contatter|prenoter|compiler)(?:ò|o['’]))|"
    r"(?:i(?:['’]ll| will| am going to|['’]m going to)|let me) (?:now |just )?(?:write|send|message|text|email|contact|book|reply|forward|fill)|i(?:['’]m| am) (?:now )?(?:writing|sending|messaging|texting|emailing|contacting|booking|replying|forwarding|filling)"
    r")(?![\w-])[^.!?\n]{0,160}[.:…!]*)(?:\s*(?:un (?:attimo|momento|secondo)|attendi|aspetta|resta in attesa|ci vuole poco)[^.!?\n]{0,40}[.!…]*)?\s*$")
# «Domani lo mando», «lo controllo ogni mattina», «appena apre la prenoto», «se vuoi, gli scrivo», «per che ora? poi la prenoto»: non adesso, o aspetta lui.
_NON_ADESSO = re.compile(r"(?i)\b(?:se|quando|appena|finch[eé]['’]?|fino a|dopo|una volta|ogni|sempre|solo|domani|dopodomani|domattina|stasera|stanotte|pi[uù]['’]? tardi|tra (?:un|due|tre|poco|qualche|\d)|fra (?:un|due|tre|poco|qualche|\d)|alle \d|(?:lune|marte|mercole|giove|vener)d[iìí]['’]?|sabato|domenica|"
                         r"(?:dimm|damm|famm|scrivim|mandam|indicam|chiedim|domandam|confermam|passam|inviam|girem|incollam|allegam|rispondim|ripetim|ricordam)(?:i|el[oaie]|ene)|basta che|fai tu|"
                         r"(?:chiedi|conferma|accendi(?:l[oa])?|collega(?:l[oa])?|collegati|apri(?:l[oa])?|attiva(?:l[oa])?|incolla(?:l[oa])?|allega(?:l[oa])?|carica(?:l[oa])?|riprova|torna|premi|tocca|clicca) (?=(?:(?:da|dal|dalla|su|sul|sulla|in|nel|nella|qui|il|lo|la|i|gli|le|un|una|mi|me|con|jack)\b|l['’]))|"
                         r"scegli|mi (?:serv\w+|manca\w*|basta\w*|dici|dai|confermi|occorr\w+)|vuoi|preferisci|puoi|posso|potrei|potresti|oppure|altrimenti|"
                         r"if|when|once|until|unless|after|tomorrow|tonight|later|every|(?:tell|ask|give|send|show) me|let me know|just (?:say|ask|open|turn|connect)|turn (?:it )?on|you (?:want|like|prefer)|would|could)\b")
# Quando nessuno strumento puo' farlo, le spinte a «farlo adesso» facevano solo ripetere la promessa: «cancelli tutte
# le chat su Jack Code?» -> «Lo faccio subito.» tre volte, e quella restava la risposta (21/12). Ora c'e' una via onesta.
_SE_NON_PUOI = (" Se nessuno dei tuoi strumenti puo' farlo, non promettere: di' chiaramente che da qui non puoi farlo "
                "e come puo' farlo l'utente.")
_FAI_QUELLO_CHE_DICI = ("(Controllo automatico di Jack, non dell'utente) Hai scritto che fai un altro passo («{passo}») "
                        "ma ti sei fermato. Fallo adesso con gli strumenti; se invece hai finito, rispondi all'utente "
                        "senza annunciare altro." + _SE_NON_PUOI)

# La chiamata scritta come testo in fondo alla risposta (a volte con un errore inventato): non e' mai partita.
_CHIAMATA_SCRITTA = re.compile(r'(?s)\{\s*"(error|comando|percorso|cosa|name|arguments|espressione)"\s*:.*\}\s*$|'
                               r'\[\s*(pc_\w+|[Cc]licca|[Ss]crivi|[Aa]pri|[Pp]remi|[Cc]erca|[Mm]anda|[Ii]nvia)\b[^\]\n]{0,80}\]')
_CHIAMATA_NON_PARTITA = ("(Controllo automatico di Jack, non dell'utente) La chiamata allo strumento l'hai scritta come testo "
                         "(o con un errore inventato): non e' partita e non e' successo niente. Falla adesso come chiamata "
                         "vera, con argomenti JSON corretti (in JSON una barra \\ si scrive doppia).")
# I dati non si leggevano alla lettera (comando_esatto.py): chi non sa chiamare davvero uno strumento cosi' lo riscriverebbe uguale, e in un JSON invece si legge tutto.
_DATI_A_META = ("(Controllo automatico di Jack, non dell'utente) La chiamata a {nome} l'hai scritta come testo, e i dati non si leggono fino in fondo: non e' partita e non e' successo niente. Falla adesso come chiamata vera, "
                "coi dati interi. Se proprio puoi solo scriverla, scrivi soltanto {{\"name\": \"{nome}\", \"arguments\": {{…}}}}, in JSON, con tutto il testo dentro e gli a capo come \\n.")
# «Puoi cancellarlo con elimina_file(…)», o un comando preso da una pagina: non si capisce se lo voleva fare, e un ordine dell'app non deve deciderlo per l'utente.
_LA_VOLEVI_FARE = ("(Controllo automatico di Jack, non dell'utente) Nella risposta hai scritto un comando ({nome}): non e' partito e non e' successo niente. Se e' proprio quello che ti ha chiesto l'utente, fallo adesso con una chiamata "
                   "vera. Se no non farlo: riscrivi la risposta per lui, con parole semplici e senza comandi.")
_GLI_MANCA = ("(Controllo automatico di Jack, non dell'utente) {nome} non e' partito: manca «{dato}», e non e' successo niente. Rifallo adesso, con quel dato.")
_QUI_NON_C_E = ("(Controllo automatico di Jack, non dell'utente) In questa chat lo strumento «{nome}» non c'e': non e' partito niente, e a riprovarlo non cambia. Vai avanti adesso con uno di quelli che hai{invece}.")
_PER_CERCARE = frozenset({"ricerca_web", "ricerca_approfondita", "leggi_pagina_web"})
_PASSO_GIA_FATTO = ("(Controllo automatico di Jack, non dell'utente) Questo passo l'hai gia' fatto, e com'e' andato e' scritto qui sopra: non rifarlo. "
                    "Se manca ancora qualcosa fai adesso il passo dopo; se hai finito scrivi la risposta per l'utente.")


# «Usa `pc_finestre` con `porta_davanti` per ottenere l'elenco»: l'ordine lo da' a se' stesso, e all'utente arriva una frase senza senso (24/12/2026).
_ORDINE_A_SE = re.compile(
    r"(?i)\b(?:us(?:a|are|ando|iamo|o)|utilizz(?:a|are|ando|o)|(?:ri)?chiam(?:a|are|ando|o)|prov(?:a|are|o)|esegu(?:i|ire|o)|lanci(?:a|are|o)|devi|devo|bisogna|serve|us(?:e|ing)|call(?:ing)?|run(?:ning)?|try|invoke)\b"
    r"[^.!?\n]{0,60}?(?<![\w/\\.])(?P<nome>[a-z]+(?:_[a-z]+)+)\b")
_DILLO_E_BASTA = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}»: e' un ordine per te, non una risposta, e l'utente i tuoi strumenti non li vede e non li puo' usare. "
                  "Se ti serve ancora qualcosa chiama tu adesso {nome}; se quello che ha chiesto ce l'hai gia' davanti, diglielo con parole tue.")


def _ordine_a_se(stato: dict, testo) -> str:
    """Al posto della risposta c'e' scritto quale strumento usare: la nota per usarlo davvero. "" = non e' cosi'. In fondo a una risposta lunga o in una corta: nel mezzo di una spiegazione
    il nome dello strumento lo toglie gia' chi pulisce la risposta."""
    if not isinstance(testo, str):
        return ""
    nomi, chiesto = str(stato.get("nomi_attivi") or ""), str(stato.get("chiesto") or stato.get("user_message") or "")
    for m in _ORDINE_A_SE.finditer(testo):
        if re.search(rf"\b{m['nome']}\b", nomi) and m["nome"] not in chiesto and (len(testo) < 400 or m.start() > len(testo) - 250):
            inizio = max(testo.rfind(c, 0, m.start()) for c in ".!?\n") + 1
            if re.search(r"(?i)\b(?:ho|abbiamo|i have|i['’]ve)\s+\w{2,}", testo[inizio:m.start()]):
                continue   # «ho aperto Paint e disegnato la casa usando pc_disegna_testo» racconta una cosa fatta: il nome lo toglie chi pulisce la risposta
            return _DILLO_E_BASTA.format(frase=" ".join(testo[inizio:m.end() + 60].split())[:150], nome=m["nome"])
    return ""


def _chiamata_rotta(stato: dict, msg: dict) -> str:
    """La nota per rifare una chiamata scritta nel testo in un modo che nemmeno testo_interno.py sa leggere: li' non e' partito
    niente, e nella risposta non si vede. Al massimo quattro volte per richiesta."""
    if msg.get("chiamata_rotta") and stato.get("chiamate_rotte", 0) < 4:   # il conto e' suo: in un lavoro lungo un'AI che sbaglia a chiamare lo fa piu' di due volte
        stato["chiamate_rotte"] = stato.get("chiamate_rotte", 0) + 1
        com_e, _, quale = str(msg["chiamata_rotta"]).partition(":")
        if com_e == "fatta":   # chi ripete lo stesso passo dopo due richiami lo ripete anche al terzo: la risposta la scrive un'altra (_finale)
            stato["passi_ripetuti"] = stato.get("passi_ripetuti", 0) + 1
            return _PASSO_GIA_FATTO if stato["passi_ripetuti"] < 3 else ""
        if com_e == "manca":
            return _GLI_MANCA.format(nome=quale.partition(":")[0], dato=quale.partition(":")[2])
        if com_e in ("dati", "dubbio"):
            return (_DATI_A_META if com_e == "dati" else _LA_VOLEVI_FARE).format(nome=quale)
        if com_e == "assente":
            return _QUI_NON_C_E.format(nome=quale, invece=": per cercare sul web usa pc_browser_apri, con le parole da cercare in «url»" if quale in _PER_CERCARE and "pc_browser_apri" in (stato.get("nomi_attivi") or ()) else "")
        return _CHIAMATA_NON_PARTITA
    if stato.get("spinta_annuncio", 0) >= 2 or not (nota := _ordine_a_se(stato, msg.get("content"))):
        return ""
    stato["spinta_annuncio"] = stato.get("spinta_annuncio", 0) + 1
    return nota


# «Mi serve che tu mi dica la sala (tra Aosta, Como e Verbania): vado a cercarla subito.», «Dimmi la città. Cerco subito le farmacie.»: aspetta una cosa che sa solo lui, e la promessa e' per dopo. Per questa frase un
# elenco di quattordici film e' tornato indietro, e all'utente e' arrivato «quale sala, tra quelle elencate prima?» (28/12/2026).
_GLI_SERVE_DA_LUI = re.compile(r"(?i)(?:\b(?:(?:mi (?:serve|servono|occorre|occorrono|basta|manca|mancano)|dammi)(?! (?:solo |ancora )?(?:un |qualche |due |pochi )?(?:attim|moment|second|minut|istant|po['’]))|dimmi|indicami|scrivimi|mandami|fammi sapere|scegli(?:ne)?|ho bisogno (?:di sapere|che tu|d[ei]\w*)|"
                               r"(?:se|quando|appena|una volta che) (?:me l[oaie]|mi) (?:dici|dai|indichi|scrivi|mandi|confermi)|tell me|let me know|i need)\b)[^.!?\n]{0,600}\Z")


# «Inizio alle 21:00.», «Controllo di sicurezza aperto dalle 4:30 alle 22:00.», «Uso esterno.»: in fondo a una risposta sono nomi, e non quello che sta per fare Jack (29/12/2026).
_E_UN_NOME = re.compile(r"(?i)[\W_]{0,20}(?:ora |adesso |allora |quindi |poi )?(?:(?:controllo|uso|disegno|lancio|parto)\s{1,6}(?:d(?:i(?!\s+nuovo)|el|ell[oa]|ei|egli|elle)\b|dell['’]|(?:previst|consigliat|estern|intern|personal|gratuit|obbligator|qualit|passaport|bagagl|access|natural|original)\w*)|"
                         r"inizio\s{0,6}(?::|\d|(?:ore|h|previsto|spettacol\w|lavori|corso|concerto|partita|d(?:el|ell[oa]|ei|egli|elle))\b|dell['’]|(?:alle|dalle|all['’])\s{0,6}(?:ore\s{0,6})?\d))")


def _annuncia_un_gesto(stato: dict, testo: str):
    """«Gli scrivo su WhatsApp.», in fondo. None se e' per un'altra volta, se aspetta qualcosa da lui, o se sono le parole di un testo che ha chiesto («Le invio il preventivo.»)."""
    from . import basta_cosi   # qui: si appoggia a mezzo programma
    m = _ANNUNCIA_UN_GESTO.search(testo, max(0, len(testo) - 700))
    if not m or "?" in testo[max(0, m.start() - 200):m.start()] or re.search(r"```\s{0,3}scelta", testo) or _NON_ADESSO.search(testo[max(testo.rfind(c, 0, m.start("passo")) for c in ".!?\n") + 1:]):
        return None
    return None if basta_cosi.vuole_un_testo(stato) else m


def _annuncio(stato: dict, testo: str):
    """Dove Jack, in fondo, annuncia un passo e si ferma, o None. «Adesso controllo e ti dico», ultimo messaggio della chat che ha appena letto, l'ha
    scritto l'amico (23/12/2026: Jack si rimetteva a lavorare per una cosa detta da un altro)."""
    m = _ANNUNCIA_E_SI_FERMA.search(testo) or _ANNUNCIA_E_SI_FERMA.search(testo := comando_esatto.senza_la_scheda(testo, True).rstrip()) or _annuncia_un_gesto(stato, testo)   # «Ora provo a scrivergli. L'app ti chiederà conferma.»
    if m and (_GLI_SERVE_DA_LUI.search(testo[max(0, m.start() - 700):m.start()]) or _E_UN_NOME.match(m[0]) or lo_fa_jack.scritto_li(stato, m[0], _testi_letti(stato))):
        return None
    return m if m and _senza_letture(stato, testo)[m.start():] == testo[m.start():] else None


# «Vuoi che chiami io la segreteria della palestra per farti dire il prezzo?»: Jack chiama lui, ma gli altri non li puo' chiamare. «Vuoi che ti chiami alle 9?», «vuoi che lo chiami «Spese 2027»?» sono un'altra cosa (30/12/2026, con un'AI vera).
_CHIAMA_LUI = re.compile(r"(?i)\b(?:(?:vuoi|preferisci) (?:davvero )?che|se (?:vuoi|ti va|preferisci),?|posso|potrei)\s+(?:(?:anche|io|direttamente|subito|prov(?:i|o|are)\s+a)\s+)*(?:(?:li|le|la|gli|ne)\s+(?=chiam|telefon)|lo\s+(?=(?:chiam[io]|telefon[io])\s+(?:io\b|per\s+(?:chied|sapere|prenot|avere|fissa|verific|conferm|te\b)|al\s+(?:numero|telefono)|adesso\b|subito\b|e\s+(?:gli\s+)?chied)))?(?:chiam(?:i|o|are)|telefon(?:i|o|are)|faccia una telefonata|faccio una telefonata|fare una telefonata|sent(?:a|o|ire)(?=\s+(?:io\s+)?(?:se\s[^.!?\n]{0,60}\b(?:disponibil\w+|post[oi]|tavol[oi]|liber[oaie]|apert[oaie])|(?:il (?:ristorante|locale|negozio)|i (?:ristoranti|locali)|la (?:struttura|segreteria)|l['’](?:hotel|agriturismo))\b)))\b"
                         r"(?!\s+(?:io\s+)?(?:(?:il|la|lo|un|una|questo|questa|l['’]\s?)\s*)?(?:«|\"|“|file|cartell|document|foglio|progett|funzion|strument|chat|app\b|gruppo|variabil|scheda|comand))(?!\s+(?:cos[iì]|tutti con|con il nome|col nome))[^.!?\n]{0,200}[.?!]?")
_NON_TELEFONA = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}». Jack non puo' telefonare a nessuno, solo all'utente: non offrirlo. Se quello che manca puo' stare su un sito, cercalo adesso con gli strumenti; se no "
                 "da' all'utente il numero da chiamare e digli che cosa chiedere. Poi ridai la risposta intera, senza quella domanda e senza parlare di questo controllo.")


# «Vuoi che controlli quanti posti restano?», «vuoi che ti prenoti due biglietti?»: nella chat normale non li puo' ne' vedere ne' prendere (31/12/2026, con un'AI vera, quattro volte su quattordici domande sui film). Sul PC le pagine le apre, e l'offerta resta.
_IO_LO_FACCIO = r"(?:anche|io|direttamente|subito)\s+"
_GUARDA_I_POSTI = re.compile(rf"(?i)\b(?:(?:vuoi|preferisci|ti va) che\s+(?:{_IO_LO_FACCIO})*(?:(?:ti|vi)\s+)?(?:provi\s+a\s+(?=\w+r)|(?=(?:controlli|verifichi|guardi|cerchi|prenoti|compri|acquisti)\s))|se (?:vuoi|ti va|preferisci),?\s+(?:{_IO_LO_FACCIO})*(?:(?:ti|vi)\s+)?(?:provo\s+a\s+(?=\w+r)|poss[oa]\s+(?:{_IO_LO_FACCIO})*(?:provare\s+a\s+)?(?=\w+r)|(?=(?:controllo|verifico|guardo|cerco|prenoto|compro|acquisto)\s))|"
                             rf"(?:posso|potrei)\s+(?:{_IO_LO_FACCIO})*(?:provare\s+a\s+)?(?=\w+r))(?:"   # «Se vuoi comprare i biglietti online, il sito e' uffizi.it» parla a lui: resta (31/12/2026)
                             r"(?:controll|verific|guard|cerc)\w{1,5}\s+(?:anche\s+)?(?:(?:la\s+)?disponibilit[aà]\s+(?:dei|di|per i)\s+(?:post[oi]|bigliett[oi])|quanti\s+(?:post[oi]|bigliett[oi])|(?:se\s+)?(?:ci\s+sono|restano)\s+(?:ancora\s+)?(?:post[oi]|bigliett[oi])|i\s+posti\s+(?:liberi|disponibili|rimasti))|"
                             r"(?:prenot|compr|acquist)\w{1,5}\s+(?:io\s+)?(?:(?:i|dei|due|tre|quattro|un|il)\s+)?(?:post[oi]|bigliett[oi])|(?:compr|acquist)\w{1,5}\s+(?:io\s+)?(?:il|un|la|una|l['’])\s*(?:buono|gift card|voucher|regalo|abbonamento)\b)(?:[^.!?\n]|\.(?=\w)){0,160}[.?!]?")
_SI_RISPONDE = re.compile(r"(?i)\s*(?:no|s[iì]|certo|certamente|dipende|purtroppo|in teoria|di solito)\b")   # «Posso prenotare un posto per un amico? No, ognuno prenota per sé.»: ripete la sua domanda


_E_POI_CHIEDE = re.compile(r"(?i)[ \t]*(?:(?:vuoi|ti va|preferisci)(?: che (?:lo faccia|proceda|inizi|cominci|vada avanti|ci pensi io))?|procedo|va bene|che (?:ne )?dici|(?:lo|li) faccio|dimmi (?:tu|solo|pure)[^.!?\n]{0,60})[.!?]")
_RESTA_UN_TITOLO = re.compile(r"\n+(?:#{1,5} [^\n]{0,120}|\*\*[^\n*]{0,120}\*\*:?|---+)[ \t]*\Z")


_SCRIVIMI_UN_MESSAGGIO = re.compile(r"(?i)\b(?:scriv|prepar|fa(?:mmi|i|cci|tti)\b|butta|compon|inventa|write|draft|make)\w{0,6}\s+(?:(?:giù|un[oa]?|il|lo|la|i|le|due|tre|quattro|qualche|the|an?|some|bel(?:lo|la)?|breve|short)\s+){0,3}"
                           r"(?:righe|messaggi\w*|invit[oi]|post|sms|e?-?mail|lettera|testo|bigliett(?:o|ino)\s+(?:d['’]\s?(?:invito|auguri)|di\s+(?:auguri|ringraziamento|scuse))|didascalia|annuncio|message|invitation|note|letter)\b")


def chiede_un_messaggio(stato: dict) -> bool:
    """«Scrivimi due righe per invitare i colleghi»: le parole che seguono le dice l'utente a qualcun altro."""
    return any(isinstance(x, str) and _SCRIVIMI_UN_MESSAGGIO.search(x[:1500]) for x in (stato.get("parole_sue"), stato.get("chiesto"), stato.get("user_message")))


# Gli stessi, coi pulsanti: «Vuoi che prenoti io lo scavo al 333…? - Sì, chiama il numero e prenota» (AI vera, 2/1/2027)
_COI_PULSANTI = re.compile(r"\s*```[ \t]{0,3}scelta[ \t]{0,3}\n((?:(?!```).){1,1500})(?:```)?\s*\Z", re.S)
_AL_SUO_NUMERO = re.compile(r"(?i)\bche\b(?![^?\n]{0,200}\b(?:whatsapp|sms|messaggi\w*|e?-?mail|scriv\w*)\b)[^?\n]{0,40}\b(?:prenoti|chieda|senta|confermi|avvisi|disdica|fissi|contatti|chiami|telefoni)\b[^?\n]{0,120}?\b(?:al|allo)\s(?:numero\s|telefono\s)?\+?\d[\d ./-]{5,16}\d")
_CHIAMA_TU = re.compile(r"(?im)^[ \t]{0,4}[-*•][ \t]{0,4}(?:s[iì]\b[ ,.:!-]{1,4})?(?:chiam|telefon)a(?:l[oaie]|gli)?\b(?![ \t]{0,3}[«\"“'])(?=[^\n]{0,120}(?:\bnumero\b|\btelefon|\bprenot|\bsegreteria\b|\bristorante\b|\bmedico\b|\bstudio\b|\bnegozio\b|\d{3}[ ./-]?\d{5}))(?![^\n]{0,120}\b(?:whatsapp|file|cartella|foglio|documento|scheda)\b)")


def _senza_pulsanti_al_telefono(testo: str) -> str:
    if "scelta" not in testo[-1700:] or not (m := _COI_PULSANTI.search(testo, max(0, len(testo) - 1700))) or not (_CHIAMA_LUI.search(m[1]) or _AL_SUO_NUMERO.search(m[1]) or _CHIAMA_TU.search(m[1])):
        return testo
    return resto if len(resto := testo[:m.start()].rstrip()) >= 80 else testo


def senza_telefonate(testo, senza_pc: bool = False, un_testo: bool = False):
    """L'ultima rete: la risposta e' finita, e in fondo offre ancora di telefonare a qualcuno (l'altra nota se l'era mangiata il limite dei richiami, AI vera, 30/12/2026). Via quella frase, col «vuoi che lo faccia?» che la segue;
    se dentro c'e' un numero o un link, o se era tutta la risposta, resta. un_testo: aveva chiesto un messaggio da mandare, e «vuoi che prenoti anche per te?» puo' essere una riga di quello: va via solo se sta da sola, in fondo."""
    if not isinstance(testo, str) or not re.search(r"(?i)chiam|telefon|\bsent(?:a|o|ire)\b|\bpost[oi]\b|bigliett|\b(?:compr|acquist)\w{1,5}\b|\bal (?:numero )?\+?\d{3}", testo[-700:]):
        return testo
    testo = _senza_pulsanti_al_telefono(testo)
    solo, da_qui = testo_in_chat.senza_il_testo(testo), max(0, len(testo) - 700)
    if not (m := _CHIAMA_LUI.search(solo, da_qui) or senza_pc and _GUARDA_I_POSTI.search(solo, da_qui)):
        return testo
    if testo[testo.rfind("\n", 0, m.start()) + 1:].lstrip().startswith(">"):   # sta dentro a un testo riportato
        return testo
    da = max(testo.rfind("\n", 0, m.start()) + 1, *(testo.rfind(s, 0, m.start()) + 2 for s in (". ", "! ", "? ") if s in testo[:m.start()]), 0)
    a = dopo.end() if (dopo := _E_POI_CHIEDE.match(testo, m.end())) else m.end()
    if un_testo and (testo[a:].strip() or testo[:da].strip() and not testo[:da].endswith("\n") or testo[da:].lstrip().startswith(">")) or m[0].endswith("?") and _SI_RISPONDE.match(testo, m.end()):
        return testo
    via, resto = testo[da:a], (testo[:da].rstrip() + ("\n\n" + testo[a:].strip() if testo[a:].strip() else ""))
    if re.search(r"\d[\d ./-]{5,}\d|https?://|\]\(", via) or len(testo) - a > 250 or len(resto) < 80:
        return testo
    return _RESTA_UN_TITOLO.sub("", resto).rstrip()


def _promette_e_basta(stato: dict, testo) -> str:
    """«Lo cerco adesso.», «Un attimo, controllo.», e poi niente: i modi che _annuncia_e_si_ferma non riconosce, e la chat normale (cerco_ora.py). Per ultimo, dopo gli altri controlli: chi sa gia'
    quale passo manca lo dice meglio. Al massimo due volte per richiesta."""
    if not stato.get("offre_telefonate") and isinstance(testo, str) and (m := _CHIAMA_LUI.search(testo_in_chat.senza_il_testo(testo[-1500:]))) and not (m[0].rstrip()[-1:] != "?" and re.match(r"(?i)poss|potr", m[0]) and "?" not in testo[-300:]):
        stato["offre_telefonate"] = True
        return _NON_TELEFONA.format(frase=" ".join(m[0].split())[:180])
    if stato.get("spinta_annuncio", 0) >= 2 or not (trovato := cerco_ora.dove(testo, stato)) or not (stato.get("sul_pc") or cerco_ora.domanda(stato)):
        return ""
    if (lavoro := _lavoro_sul_testo(stato, testo)) and lavoro.presentato or _senza_letture(stato, testo)[trovato[0]:] != testo[trovato[0]:]:
        return ""
    stato["spinta_annuncio"] = stato.get("spinta_annuncio", 0) + 1
    return _FAI_QUELLO_CHE_DICI.format(passo=" ".join(trovato[1].split()).strip(".: ")[:150])


def _annuncia_e_si_ferma(stato: dict, testo) -> str:
    """La nota per rimettere in moto Jack quando annuncia un passo e si ferma («Provo con python -m pip.») o scrive la
    chiamata come testo; "" se non serve. Al massimo due volte per richiesta."""
    pc_acceso = any(p.get("acceso") for p in stato.get("pc_utente") or [])
    if stato.get("spinta_annuncio", 0) >= 2 or not isinstance(testo, str) or not (stato.get("luogo_pc") or pc_acceso):
        return ""
    if (lavoro := _lavoro_sul_testo(stato, testo)) and lavoro.presentato:
        return ""  # «Ecco la frase: scrivo per chiedere informazioni.»: e' il testo chiesto, non un passo annunciato
    testo = testo.strip()
    scritta = _CHIAMATA_SCRITTA.search(testo)
    m = None if scritta else _annuncio(stato, testo)
    if scritta and (coppia := re.search(r'"\w+"\s*:\s*[^,}\n]+', scritta[0])) and any(coppia[0].strip() in t for t in _testi_letti(stato)):
        return ""  # «{"name": "sito", …}» in fondo: e' il file che ha appena letto
    if not (scritta or m):
        return ""
    stato["spinta_annuncio"] = stato.get("spinta_annuncio", 0) + 1
    if scritta:
        return _CHIAMATA_NON_PARTITA
    return _FAI_QUELLO_CHE_DICI.format(passo=" ".join(m.group(0).split()).strip(".:,; ")[:150])


# «Fatto! Inviato con successo» senza aver mandato niente (21/12: Verdolini su WhatsApp, e poi Jack insisteva).
_DICE_MANDATO = re.compile(r"(?i)\b(inviat|mandat|spedit|consegnat|recapitat)[oa]\b|\b(e'|è) partito\b|\b(?:e-?mail|mail|pec|richiesta) (?:e'|è) partita\b|"
                           r"\b(l'ho|li ho|ho) (inviat|mandat|spedit)")
_PRIMA_NEGA = re.compile(r"(?i)\b(non|né|ne'|nessun\w*|forse|se|prima di|da)\b[^.!?\n]{0,30}$|"
                         r"\b(ha|hanno|aveva|avevano|avra'|avrà|hai|avete|avrai|avrete)\s+(gia'\s+|già\s+)?$")  # «Marco ti ha mandato»: lui, non Jack
_CHIEDE_SE_FARE = re.compile(r"(?i)\bvuoi (che|davvero che) (continui|proceda|vada avanti|lo (faccia|mandi|invii|riscriva)|"
                             r"(ti )?(mandi|invii|riscriva|scriva|apra|riprovi|ci riprovi))\b[^?]{0,140}\?\s*$")
# «Trovami tre idraulici a Bologna col numero di telefono»: li ha dati, e in fondo «vuoi che ti scriva un messaggio da mandare a uno di loro?». E' un'offerta: rimandata («te l'ha gia' chiesto, fallo adesso»), l'AI ha
# cercato WhatsApp sul computer per scrivere a un idraulico, e all'utente e' comparso «posso usare mouse e tastiera?» (30/12/2026, con un'AI vera).
_CHE_COSA_OFFRE = re.compile(r"(?i)\bvuoi (?:davvero )?che (?:(?:ti|te|gli|le|l[oaie]|gliel[oaie]) ?){0,2}(mandi|invii|scriva|riscriva|apra)\b")
_NE_AVEVA_PARLATO = {"apra": re.compile(r"(?i)\bapr|\bavvi|\blanci|\bmostr|\bved(?:er|i\b)|\bguard|\bport[aai]|\bvai\b|\bentr|\bopen|\bshow|\bstart|\blaunch"),
                     "": re.compile(r"(?i)\bmand|\binvi|\bspedi|\binoltr|\bscriv|\bscritt|\briscriv|\brispo|\bmessagg|\be-?mail|\bmail|\bposta\b|\bpec\b|whats|\bsms\b|telegram|messenger|\blettera|\btesto\b|\bcorregg|\bcontatt|\bchied[iae]|\bdi(?:gli|lle|llo)\b|\bd[iì]['’]? a(?:l|i|lla|lle|gli|ll['’])?\b|\bavvis|"
                                    r"\bfa(?:gli|lle|i) sapere|\bcomunic|\bprenot|\bdisdi|\bdisdett|\breclam|\bsend|\bwrite|\breply|\bmessage|\btext\b|\btell\b|\bemail")}


# «Non toccare niente, mi basta la risposta», «che c'è scritto?»: non parla di scrivere a qualcuno (1/1/2027)
_LA_RISPOSTA_SUA = re.compile(r"(?i)\b(?:basta|voglio|vorrei|serve|aspetto|dammi|dimmi|fammi avere|solo)\s+(?:solo\s+|soltanto\s+)?(?:la|una|questa)\s+(?:tua\s+)?risposta\b(?!\s+(?:a|al|allo|alla|ai|agli|alle|per)\b)|\brispondi(?:mi)?\b(?!\s+(?:a|al|allo|alla|ai|agli|alle|tu)\b)"
                               r"|\b(?:c['’][eè]|com['’][eè]|sta|era|cos['’][eè])\s+scritt[oaie]\b")


# «Devo mandare il preventivo ai Ferretti: me lo fai in Word, da dare al cliente?»: lo manda lui. «Vuoi che lo mandi io?» e' una domanda giusta; rimandata («te l'ha gia' chiesto»), l'AI ha aperto WhatsApp (1/1/2027)
_LO_MANDA_LUI = re.compile(r"(?i)\b(?:devo|dobbiamo|dovrei|da|per|prima di|poi (?:lo|la|li|le))\s+(?:poi\s+)?(?:mand|invi|spedi|inoltr)\w{1,9}\b")


def _ne_ha_parlato(stato: dict, di: str = "", senza: re.Pattern | None = None) -> bool:
    """L'utente ha parlato di mandare o scrivere qualcosa a qualcuno (di="apra": di aprire)."""
    chiesto = estranei.chiesto(stato) if estranei._SEGUITO.match(estranei._richiesta(stato)) else estranei.chiesto_da_lui(stato)   # «sì», «ok»: di che cosa parla lo dice la risposta di prima
    chiesto = senza.sub(" ", chiesto) if senza else chiesto
    return bool(_NE_AVEVA_PARLATO[di].search(chiesto if di else _LA_RISPOSTA_SUA.sub(" ", chiesto)))


def _solo_un_offerta(stato: dict, testo: str) -> bool:
    """La domanda in fondo offre un gesto di cui l'utente non ha mai parlato."""
    offre = _CHE_COSA_OFFRE.findall(testo[-400:])
    return bool(offre) and not _ne_ha_parlato(stato, "apra" if offre[-1].lower() == "apra" else "", _LO_MANDA_LUI)


# «Gli importi sono nell'avviso che ti è stato spedito», «venduto e spedito da Amazon», «dal verbale consegnato su strada», «la dichiarazione va inviata entro il 31»: non l'ha mandato Jack. L'AI rispondeva alla nota («Nessun
# messaggio è partito, è corretto. L'utente mi ha chiesto solo informazioni») e la risposta giusta, con le scadenze della TARI, andava persa: otto allarmi su otto erano falsi (AI vera, 30/12/2026).
_SI_MANDA = re.compile(r"(?i)\b(?:va|vanno|vada|andr[aà]|viene|vengono|venga|vengano|verr[aà]|verranno|veniva|sar[aà]|saranno|sia|siano|esser[ei]?|essendo|una volta)\s+(?:\w+\s+){0,2}$")
_L_HA_MANDATO_JACK = re.compile(r"(?i)\b(?:ho|abbiamo)\s+(?:\w+\s+){0,2}(?:inviat|mandat|spedit|consegnat|recapitat)|\b(?:messaggi[oa]?|e-?mail|mail|whatsapp|sms|pec|telegram|invit[oi]|rispost[ae])\b[^.!?\n]{0,60}\b(?:inviat|mandat|spedit|partit|consegnat|recapitat)|"
                                r"\b(?:inviat|mandat|spedit)[oaie]\b[^.!?\n]{0,30}\b(?:messaggi[oa]?|e-?mail|mail|whatsapp|sms|pec|telegram)\b|^\W*(?:(?:fatto|ok|ecco|s[iì]|perfetto)\W+){0,2}(?:[eè]'? (?:stat[oa] )?)?(?:inviat|mandat|spedit|partit)[oa]\b")


# «Consegnato l'11 gennaio 2024, garanzia fino al 2029»: e' il frigorifero, e il giorno non e' oggi. La risposta giusta andava persa, e all'utente arrivava «Non ho mandato nulla a nessuno» (AI vera, 1/1/2027)
_QUEL_GIORNO = re.compile(r"(?i)^[^.!?;:\n]{0,40}?\b(?:(\d{1,2})(?:°|º)?\s+(gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)[a-z]{0,7}\b|(\d{1,2})[/.-](\d{1,2})[/.-]\d{2,4}\b)")
_MESI = ("gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic")
_L_HA_DETTO_LUI = re.compile(r"(?i)\b(?:ho|abbiamo)\s+(?:\w+\s+){0,2}(?:inviat|mandat|spedit|consegnat|recapitat)")


def _un_altro_giorno(dopo: str) -> bool:
    if not (m := _QUEL_GIORNO.search(dopo)):
        return False
    adesso = datetime.now(ZoneInfo("Europe/Rome"))
    return (int(m[1] or m[3]), _MESI.index(m[2].lower()) + 1 if m[2] else int(m[4])) != (adesso.day, adesso.month)


# «L'ho mandata nel cestino», «fuori: Olga Marini (già spedito), Lea Conti (annullato)»: nessuno dei due e' un messaggio (risposte vere, 1/1/2027)
_NEL_CESTINO = re.compile(r"(?i)^[oaie]?\s+(?:(?:tutt[ie]|quest[aeio]|quell[aeio]|entramb[ei])\s+)?(?:nel|al|in)\s+cestino\b")


def _fra_parentesi(testo: str, m: re.Match) -> bool:
    apre = testo.rfind("(", max(0, m.start() - 40), m.start())
    return apre > 0 and testo[apre - 1:apre].strip() != "]" and not re.search(r"[)\n.!?]|(?i:\bho\b)", testo[apre:m.end()]) and ")" in testo[m.end():m.end() + 40].split("\n")[0]


def _non_l_ha_mandato_jack(stato: dict, testo: str, m: re.Match) -> bool:
    if _NEL_CESTINO.match(testo[m.end():m.end() + 40]) or _fra_parentesi(testo, m):
        return True
    if _un_altro_giorno(testo[m.end():m.end() + 80]) and not _L_HA_DETTO_LUI.search(testo[max(0, m.start() - 30):m.end()]):
        return True
    da, a = max(testo.rfind(c, 0, m.start()) for c in ".!?\n") + 1, min([x for x in (testo.find(c, m.end()) for c in ".!?\n") if x >= 0] or [len(testo)])
    return bool(_SI_MANDA.search(testo[da:m.start()])) or not _ne_ha_parlato(stato) and not _L_HA_MANDATO_JACK.search(testo[da:a])


_NON_HAI_MANDATO = ("(Controllo automatico di Jack, non dell'utente) In questa richiesta NON e' stato mandato nessun "
                    "messaggio: nessun invio e' partito con la conferma dell'utente. Non dire che e' stato inviato. Se "
                    "l'utente vuole che lo mandi, fallo adesso con gli strumenti pc_* (apri la chat, scrivi, Invio con "
                    "«manda_a»: e' l'app a chiedergli conferma). Se parla di un invio di prima e dice che non e' "
                    "arrivato, credigli: vai a guardare la chat e rifallo. Niente scuse lunghe.")
_FALLO_E_BASTA = ("(Controllo automatico di Jack, non dell'utente) L'utente ti ha gia' chiesto di farlo: non chiedere "
                  "«vuoi che...?», fallo adesso con gli strumenti. Prima di mandare un messaggio l'app gli chiede "
                  "comunque conferma.")


def _mandato_a_parole(stato: dict, testo) -> str:
    """La nota se Jack dice che un messaggio e' partito senza averlo mandato in questa richiesta, o chiede «vuoi che
    continui?» a chi gli ha appena detto di farlo; "" se va bene. Una volta per richiesta."""
    pc_acceso = any(p.get("acceso") for p in stato.get("pc_utente") or [])
    if stato.get("spinta_mandato") or not isinstance(testo, str) or not (pc_acceso or stato.get("luogo_pc")):
        return ""
    if stato.get("pagamento") and _frase_pagata(stato, testo):
        return ""  # «il bonifico è partito»: non e' un messaggio, la nota giusta e' quella di _azione_inventata
    if nota := _di_suo(_mandato_o_chiede, stato, testo):
        stato["spinta_mandato"] = True
    return nota


def _puo_chiedere(stato: dict) -> bool:
    """«Quale delle due?», «Photoshop non c'è: vuoi che lo faccia con Paint?»: qui la domanda e' la risposta giusta, non un modo per non fare."""
    return bool(stato.get("domanda_lecita") or stato.get("programma_che_manca"))


def _mandato_o_chiede(stato: dict, testo: str) -> str:
    testo = citazioni.senza_citazioni(testo)  # «ti ho mandato il file» scritto da Verdolini non l'ha detto Jack
    if _lavoro_sul_testo(stato, testo):
        testo = testo_in_chat.senza_il_testo(testo)  # ne' quello che sta dentro la mail riscritta
    falsa, testo = _sull_invio(stato, testo)
    if falsa:
        return _chiedeva_se_mandato(stato, falsa) or _NON_HAI_MANDATO
    if not stato.get("mandato_davvero") and not _inviato_davvero(stato):
        for m in _DICE_MANDATO.finditer(testo):
            if not _PRIMA_NEGA.search(testo[max(0, m.start() - 40):m.start()]) and not _non_l_ha_mandato_jack(stato, testo, m):
                return _NON_HAI_MANDATO
    if not stato.get("schermo_usato") and not stato.get("programma_che_manca") and _CHIEDE_SE_FARE.search(testo.strip()) and not _voleva_solo_saperlo(stato) and not _solo_un_offerta(stato, testo.strip()):
        return _FALLO_E_BASTA
    # Lo stesso con parole diverse («Procedo?», «Vuoi che lo chiuda?», «Dimmi tu») e anche a meta' lavoro: finche' quello
    # che ha chiesto non e' fatto e l'utente non ha detto «No» a una conferma, il permesso c'e' gia' (22/12/2026).
    chieste = stato.get("chieste_pc") or frozenset()
    if (chieste and stato.get("modo") != "piano" and not stato.get("detto_no") and not _puo_chiedere(stato)
            and azioni_pc.chiede_permesso_per(testo, chieste)):
        fatte = _famiglie_ora(stato)[0] | ({"manda"} if stato.get("mandato_davvero") else set())
        if not chieste <= fatte:
            return _FALLO_E_BASTA
    return ""


def _inviato_davvero(stato: dict) -> bool:
    """Una mail o un messaggio partiti davvero con uno strumento (Gmail, Outlook, Team...) in questa richiesta, o nelle
    risposte di prima se adesso non se ne chiede un altro. Prima la nota «NON e' stato mandato nessun messaggio» (che
    guarda solo gli invii dal PC) arrivava anche dopo una mail mandata davvero da Gmail, con la ✓ sotto (21/12/2026):
    Jack la smentiva o la rimandava."""
    fatte = _azioni_fatte(stato) | (set() if stato.get("chieste") else set(stato.get("fatte_prima") or ()))
    return any(_OGGETTI_AZIONI[0][1].match(n) or _OGGETTI_AZIONI[_MESSAGGI][1].match(n) for n in fatte)


# «Correggi la mail e mandala»: fin li' il testo e' suo, poi c'e' da fare. «Ti ho mandato» no.
_E_POI_FAI = re.compile(r"(?i)\b(?:manda|invia|spedisci|inoltra|pubblica|stampa|carica|rispondi|apri|salva|incolla|send|post|print|reply|publish|open|save)(?:l[oaie]|gli|le|mi|ci|gliel[oaie]|mel[oaie])?\b(?!\s*(?:»|\"))")


def _sua_riscritta(stato: dict, testo) -> bool:
    """«Metti al passato: parto domani e scrivo a Ugo» → «Sono partito ieri e ho scritto a Ugo.»: non l'ha detto Jack di se' (1/1/2027)."""
    chiesto = str(stato.get("chiesto") or "")
    return not stato.get("chieste_pc") and testo_in_chat.tutta_riscritta(chiesto, testo) and bool(testo_in_chat.solo_testo(chiesto))


def _fatto_a_parole(stato: dict, testo) -> bool:
    """La prima risposta, senza strumenti, racconta azioni sul PC (o rifiuta di guardare) mentre il PC c'e'."""
    if (not isinstance(testo, str) or not any(p.get("acceso") for p in stato.get("pc_utente") or []) or "pc_apri" not in str(stato.get("nomi_attivi") or "") or not _A_PAROLE.search(testo)):
        return False
    from . import dove_eravamo, lo_fa_jack, mai_cercato   # solo qui: verita la usano quasi tutti
    # «Controlla se ci sono errori: …», «riscrivi meglio: ti ho mandato la mail ieri»: la frase da guardare e' li'. «Correggila e mandala» no: a mandarla ci va lui (29/12/2026).
    if mai_cercato.nel_messaggio(stato) and not _E_POI_FAI.search(lo_fa_jack.le_sue_parole(stato)[:1500]):
        return False
    if _sua_riscritta(stato, testo):
        return False
    if _HA_GUARDATO.search(testo) and dove_eravamo.gia_detto(stato, testo):
        testo = _HA_GUARDATO.sub(" ", testo)
    return bool(_di_suo(lambda _stato, sue: _A_PAROLE.search(sue), stato, testo))


# Promette un'azione sul PC, o la racconta, senza aver usato nessuno strumento (21/12, sessione su PC2: «prendo in
# mano Paint e disegno subito», «sto aprendo Paint sul PC ora», «ora apro Paint e disegno. Dai che arrivo», «Paint e'
# aperto su PC2, la foto arrivera' in chat tra poco»: quattro risposte di fila e Paint mai aperto). _ANNUNCIA_E_SI_FERMA
# guarda solo l'ultima frase e pochi verbi. Questo vale solo per la prima risposta di una richiesta, quando non e'
# partito nessuno strumento: dopo, «fatto» o «e' aperto» possono essere veri.
_PROMETTE = re.compile(
    r"(?i)\bsto (aprendo|lavorando|facendo|disegnando|scrivendo|cercando|preparando|andando|provando|controllando|"
    r"guardando|mandando|inviando|cliccando|avviando|entrando|accendendo|spegnendo|riavviando|copiando|creando|"
    r"leggendo|chiudendo|installando|scaricando|cancellando|eliminando|sistemando|spostando|salvando|svuotando|"
    r"pulendo|rinominando|organizzando)\b|"
    # «Certo, me ne occupo io.», «Ok, procedo.» (21/12, chat senza PC): ma non «non me ne occupo».
    r"(?<!non )\b(me ne occupo|ci penso io|procedo|provvedo)\b|"
    r"\b(ora|adesso|subito|intanto|quindi|allora|poi) (lo |la |li |le |ti |te lo |te la )?(apro|faccio|disegno|scrivo|"
    r"vado|lancio|avvio|mando|invio|clicco|cerco|preparo|prendo|controllo|guardo|provo|entro|accendo|spengo|riavvio|"
    r"copio|creo|leggo|chiudo|installo|scarico|mi (metto|collego|connetto))\b|"
    r"\b(apro|disegno|faccio|scrivo|mando|invio|vado|parto|comincio|inizio|procedo) (subito|adesso|ora)\b|"
    r"\bprendo in mano\b|\bmi (metto|butto) (subito )?(al lavoro|all'opera)\b|\b(dai che|ecco che|eccomi,?) arrivo\b|"
    r"\barrivo subito\b|\bmi sono (connesso|collegato) a\b|"
    r"\bsono pront[oa] a (disegnar|aprir|scriver|mandar|inviar|partir|lavorar|cominciar|iniziar|cliccar)\w*|"
    r"\b(e'|è) (gia' |già |ora |adesso )?(apert[oa]|avviat[oa]) (su|sul|nel|in)\b|"
    r"\barriv\w* (in chat |sul telefono |qui )?(tra poco|fra poco|a breve|tra un (attimo|momento))\b|"
    r"^\W*fatto\b")
# «Se vuoi, ora apro Paint», «se approvi, procedo»: un'offerta, non una promessa.
_OFFERTA = re.compile(r"(?i)\b(se|posso|potrei|vuoi che|appena|quando)\b[^.!?\n]*$")
_SOLO_PROMESSE = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}», ma in questa risposta non hai "
                  "usato nessuno strumento: sul PC non e' successo niente. Se l'utente ti ha chiesto di fare qualcosa "
                  "sul PC (anche in un messaggio di prima: «ok lavora», «sbrigati», «allora?» vogliono dire «fallo»), "
                  "fallo adesso con gli strumenti pc_* e poi racconta solo quello che hanno fatto davvero. Se invece non "
                  "c'e' niente da fare, rispondi senza dire che lo fai o che l'hai fatto." + _SE_NON_PUOI)
_ANCORA_PROMESSE = ("(Controllo automatico di Jack, non dell'utente) Di nuovo nessuno strumento: hai promesso ancora "
                    "senza fare. Chiama adesso lo strumento che serve (per aprire un programma: pc_apri), senza scrivere "
                    "niente prima." + _SE_NON_PUOI)
# Lo stesso in una chat senza PC: «Lo faccio subito.» e nient'altro, senza nessuno strumento.
_PROMESSA_SENZA_FARE = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}», ma non hai usato nessuno "
                        "strumento: cosi' non succede niente. Se uno dei tuoi strumenti fa quello che l'utente ha "
                        "chiesto, chiamalo adesso e poi racconta solo quello che ha fatto davvero." + _SE_NON_PUOI)
_ANCORA_SENZA_FARE = ("(Controllo automatico di Jack, non dell'utente) Di nuovo nessuno strumento: hai promesso ancora "
                      "senza fare. Chiama adesso quello che serve, senza scrivere niente prima." + _SE_NON_PUOI)
# Senza PC conta solo una risposta corta che e' tutta una promessa: una lunga che dice «ora te la scrivo:» e poi la
# scrive (una poesia, una mail) va bene.
_PROMESSA_CORTA = 240
# Dopo due spinte promette ancora: meglio la verita' che una promessa a vuoto come risposta.
_NON_FATTO = ("Non l'ho fatto: non sono riuscito a farlo partire, quindi non è cambiato niente. Riprova a chiedermelo, "
              "oppure dimmi come preferisci procedere.")
_CREDIGLI = ("(Controllo automatico di Jack, non dell'utente) L'utente dice che non l'hai fatto davvero, e in questa "
             "risposta non hai usato nessuno strumento. Non scusarti e non difenderti a parole: guarda adesso con gli "
             "strumenti (pc_elementi o pc_foto_schermo) e, se quello che aveva chiesto non c'e', fallo adesso con gli "
             "strumenti pc_*.")

# Dice com'e' una cosa ADESSO sul PC («non ha ancora risposto», «l'ultimo messaggio e' il tuo») senza aver guardato in
# questa richiesta: ripete quello che aveva visto al messaggio prima, che intanto e' cambiato (test notturni 19-22/12:
# «ha risposto? leggimelo» → «Non ha risposto», con la risposta gia' arrivata).
_COM_E_ADESSO = re.compile(
    r"(?i)\bnon (?:ti |vi |le |gli |mi )?ha(?:nno)? (?:ancora |mai |piu' |più )?(?:risposto|scritto|letto|visualizzato)\b|"
    r"\bnessun[ao]? (?:nuov[ao] |altr[ao] )?(?:messaggio|risposta)\b|\bancora (?:nessuna|niente|nulla)\b|"
    r"\bl'ultimo messaggio\b|\bultimi messaggi\b|\b(?:messaggi|chat) non lett[ei]\b|"
    r"\bnon (?:trovo|vedo|risulta\w*|ci sono|c'e'|c'è)\b[^.!?\n]{0,50}\b(?:messagg|rispost|notific)\w*|"
    r"\b(?:ti|vi) (?:ha|hanno) (?:gia' |già |appena )?(?:risposto|scritto)\b|"
    # Le stesse cose in inglese, spagnolo, francese, tedesco e portoghese (25/12/2026).
    r"\bha(?:s|ve)(?:n['’]t| not)(?: yet)? (?:replied|answered|written|responded|texted|read|seen)\b|\bno (?:new |unread )?(?:messages?|repl(?:y|ies)|answers?|texts?)\b|\bunread (?:messages?|chats?)\b|"
    r"\b(?:last|latest|most recent) messages?\b|\bha(?:s|ve) (?:already |just )?(?:replied|answered|responded|written|texted) (?:to )?(?:you|back)\b|\b(?:replied to|wrote to|wrote|texted|answered) you\b|"
    r"\bno (?:te |le |les )?(?:ha|han) (?:respondido|contestado|escrito|leído|visto)\b|\b(?:ningún|no hay|no tienes|no tiene) (?:nuevos? |ningún )?(?:mensajes?|respuestas?)\b|\búltimos? mensajes?\b|"
    r"\bmensajes? (?:sin leer|no leídos?)\b|\b(?:te|os) (?:ha|han) (?:ya )?(?:respondido|contestado|escrito)\b|"
    r"\bn['’](?:a|ont) (?:toujours )?pas (?:encore )?(?:répondu|écrit|lu|vu)\b|\baucune? (?:nouveau |nouvelle )?(?:message|réponse)\b|\b(?:derniers? messages?|messages? non lus?)\b|"
    r"\b(?:t['’]|vous )(?:a|ont) (?:déjà |bien )?(?:répondu|écrit)\b|"
    r"\bnicht (?:geantwortet|geschrieben|gelesen|reagiert|zurückgeschrieben)\b|\bkeine (?:neuen? |ungelesenen? )?(?:nachricht(?:en)?|antwort(?:en)?)\b|\b(?:letzten?|ungelesenen?) (?:nachricht(?:en)?|chats?)\b|"
    r"\bhat dir (?:bereits |schon |gerade )?(?:geantwortet|geschrieben)\b|"
    r"\bnão (?:te |lhe |me )?(?:respondeu|escreveu|leu|viu)\b|\bnenhuma (?:nova )?(?:mensagem|resposta)\b|\bnão (?:há|tens|tem) (?:nenhuma |novas? )?(?:mensagem|mensagens|respostas?)\b|"
    r"\b(?:últimas? mensage(?:m|ns)|mensage(?:m|ns) (?:não lida|por ler)s?)\b|\b(?:te respondeu|respondeu-te|te escreveu|escreveu-te)\b")
_CHIEDE_COM_E = re.compile(
    r"(?i)\bha(?:nno)? (?:gia' |già |ancora |poi )?risposto\b|\bla (?:sua |loro )?risposta\b|\bmi risponde\b|"
    r"\bmessagg\w*|\bwhatsapp\b|\btelegram\b|\bmi ha(?:nno)? scritto\b|\b(?:e )?adesso cosa dice\b|\bnon lett[ei]\b|"
    r"\bnotific\w*|"
    r"\bmessages?\b|\bunread\b|\bha(?:s|ve) (?:\w+ ){1,2}?(?:replied|answered|responded|texted|written)\b|\bdid (?:\w+ ){1,2}?(?:reply|answer|respond|text|write)\b|\bmensajes?\b|\b(?:ha|han) (?:ya )?(?:respondido|contestado)\b|"
    r"\bme (?:ha|han) escrito\b|\b(?:a|ont)(?:-t-(?:il|elle))? (?:déjà )?répondu\b|\bm['’](?:a|ont) (?:déjà )?écrit\b|\bnachricht(?:en)?\b|\bgeantwortet\b|\bmir (?:\w+ ){0,3}?geschrieben\b|"
    r"\bmensage(?:m|ns)\b|\b(?:me |já )?(?:respondeu|escreveu)(?:-me)?\b")
# Parla di questa chat, o ha incollato lui il testo di cui parla: qui non c'e' niente da guardare sul PC.
_DI_QUESTA_CHAT = re.compile(r"(?i)\b(?:mi hai (?:scritto|risposto|detto)|hai (?:scritto|risposto|detto)|"
                             r"ti ho (?:scritto|detto|chiesto|mandato)|(?:cosa|come) (?:gli |le )?"
                             r"rispondo|come (?:posso|potrei|dovrei) rispond)|[«“\"].{40,}[»”\"]|"
                             r"\b(?:(?:did|have) you (?:\w+ )?(?:sa(?:y|id)|wr(?:ite|itten)|tell|told|answer)|(?:how|what) (?:should|can|do|could) i (?:reply|answer|respond|write)|I (?:wrote|told|sent|asked) you|"
                             r"me (?:has|habías) (?:escrito|dicho|respondido)|(?:cómo|qué) (?:le |les )?(?:respondo|contesto)|tu (?:m['’]as|as) (?:écrit|dit|répondu)|as-tu (?:écrit|dit|répondu)|"
                             r"(?:comment|que) (?:dois-je |puis-je |je )?(?:lui )?répond\w*|(?:hast du|du hast)\b[^?.!]{0,40}(?:geschrieben|gesagt|geantwortet)|(?:was|wie) (?:soll|kann|könnte) ich\b[^?.!]{0,30}(?:antworten|schreiben)|"
                             r"(?:você|tu) (?:me )?(?:escreveu|escreveste|disse|disseste|respondeu)|(?:como|o que) (?:lhe )?respondo)\b")
_GUARDA_ADESSO = ("(Controllo automatico di Jack, non dell'utente) Dici com'e' adesso («{frase}») ma in questa risposta non "
                  "hai guardato niente: ripeti quello che avevi visto prima, e intanto puo' essere cambiato. Guarda adesso "
                  "sul PC (pc_apri con quell'app, o pc_elementi se e' gia' davanti) e rispondi solo con quello che leggi.")
_GUARDA_ADESSO_ANCORA = ("(Controllo automatico di Jack, non dell'utente) Ancora non hai guardato. Chiama adesso pc_apri "
                         "(o pc_elementi), senza scrivere niente prima.")
_NON_HO_GUARDATO = ("Non sono riuscito a riguardare adesso sul PC, e non voglio dirti una cosa vecchia. Chiedimelo di nuovo "
                    "tra un momento.")
_NON_L_HO_VISTO = "Questa volta non sono riuscito a guardare sul computer, e non voglio risponderti a caso. Chiedimelo di nuovo tra un momento."


def a_mani_vuote(stato: dict) -> str:
    """Due spinte, e nessuno strumento. «Quanto ho speso a novembre?» e' una domanda: «non l'ho fatto, non e' cambiato niente» non le risponde (1/1/2027)."""
    from . import mai_cominciato   # solo qui: si appoggia a questo
    chiesto = str(stato.get("chiesto") or "").strip()
    domanda = stato.get("sul_pc") and re.search(r"\?\W{0,40}$", chiesto) and not mai_cominciato.vuole(chiesto) and not re.match(r"(?i)\A\W*(?:jack\W+)?(?:(?:mi |ci )?(?:apri|avvi|lanci|chiud|accend|spegn|disegn|mett|aument|abbass|alz)|(?:puoi|potresti|riesci a|can you|could you)\b)", chiesto)
    return _NON_L_HO_VISTO if domanda else _NON_FATTO


def _parole_sue(stato: dict):
    """Quello che ha scritto l'utente, senza il testo dei file allegati: «non è vero» dentro una chat allegata non e' lui che contesta."""
    return stato.get("chiesto") if stato.get("chiesto") is not None else stato.get("user_message")


def _senza_guardare(stato: dict, testo, di_nuovo: bool = False) -> str:
    """La nota per mandare Jack a guardare quando, col PC acceso, dice com'e' adesso una cosa (una risposta, i messaggi)
    senza aver usato nessuno strumento in questa richiesta; "" se va bene. Solo per la prima risposta: dopo uno
    strumento ha guardato."""
    chiesto = _parole_sue(stato)
    if not isinstance(testo, str) or not isinstance(chiesto, str) or stato.get("modo") == "piano":
        return ""
    if not (any(p.get("acceso") for p in stato.get("pc_utente") or []) and "pc_apri" in str(stato.get("nomi_attivi") or "")):
        return ""
    if len(chiesto) > 400 or not _CHIEDE_COM_E.search(chiesto) or _DI_QUESTA_CHAT.search(chiesto):
        return ""
    m = _COM_E_ADESSO.search(testo)
    if not m:
        return ""
    stato["spinta_guarda"] = True
    if di_nuovo:
        return _GUARDA_ADESSO_ANCORA
    inizio = max(testo.rfind(c, 0, m.start()) for c in ".!?:\n") + 1
    fine = min([x for x in (testo.find(c, m.end()) for c in ".!?\n") if x >= 0] or [len(testo)])
    return _GUARDA_ADESSO.format(frase=" ".join(testo[inizio:fine].split())[:150])


# L'utente chiede un'azione sul PC e Jack risponde senza usare nessuno strumento: qualunque cosa dica, non e' successo
# niente. «Chiudi whatsapp» → «WhatsApp è chiuso. La finestra davanti ora è la chat di Jack» (22/12/2026). I controlli sulle
# parole possono non conoscere un modo di dirlo; questo guarda i fatti: chiesto, e nessuno strumento.
_COMANDO_NON_FATTO = ("(Controllo automatico di Jack, non dell'utente) L'utente ti ha chiesto un'azione sul PC («{chiesto}») e tu hai "
                      "risposto senza usare nessuno strumento: sul PC non e' successo niente, quindi quello che hai scritto non "
                      "e' vero. Falla adesso{come}, poi di' in una riga com'e' andata davvero. Niente permessi in chat: li chiede "
                      "l'app se servono.{salvo}")
_COME_SI_FA = {"chiudi": " con pc_chiudi", "apri": " con pc_apri", "regola": " con pc_impostazioni", "spegni": " con pc_impostazioni "
               "(o pc_comando)", "manda": " (WhatsApp: pc_messaggio, con «a» e «testo»)", "clicca": " con pc_elementi e "
               "pc_clicca_elemento", "finestra": " con pc_finestre", "scrivi": " con pc_elementi e pc_scrivi_testo"}
_SALVO = (" Se invece l'utente non voleva un'azione sul PC (una spiegazione, un testo da scrivere qui), ridagli la risposta "
          "senza dire di aver fatto qualcosa.")


def _pc_usabile(stato: dict) -> bool:
    return any(p.get("acceso") for p in stato.get("pc_utente") or []) and "pc_apri" in str(stato.get("nomi_attivi") or "")


def _comando_ignorato(stato: dict, testo, di_nuovo: bool = False) -> str:
    """La nota per far agire Jack quando gli si chiede un'azione sul PC e lui risponde e basta; "" se va bene (una domanda che
    serve, un «non posso» ripetuto). Solo per le risposte senza nessuno strumento: vedi chat_completion."""
    chieste = stato.get("chieste_pc") or ()
    # «Dal gestionale esporta l'elenco», «guarda nel gestionale quanto ci deve»: non sono fra i verbi di azioni_pc, ma senza guardare li' qualunque risposta e' inventata.
    # Un'AI piccola, a «esporta l'elenco delle fatture», ha risposto «Elenco finestre: 1 "Gestionale". No, non c'è.» e basta (24/12/2026).
    prima = "" if chieste else dopo_la_domanda.lavoro(stato)   # «Quale Marco?» «Marco Grassi»: aspettava questa risposta per farlo (26/12/2026)
    lavoro = not chieste and bool(stato.get("sul_pc")) and (lavoro_pc.va_fatto_li(_parole_sue(stato), sicuro=di_nuovo, nominato=stato.get("programma_nominato") or "") or bool(prima)) and not _lavoro_sul_testo(stato, testo if isinstance(testo, str) else "")
    if not (chieste or lavoro) or stato.get("modo") == "piano" or not _pc_usabile(stato) or not isinstance(testo, str):
        return ""
    if azioni_pc.domanda_vera(testo) or (di_nuovo and (azioni_pc.dice_di_non_poter(testo) or fatto_lingue.dice_di_no(testo))):
        return ""
    che = next((f for f in ("chiudi", "manda", "apri", "regola", "spegni", "clicca", "scrivi", "finestra") if f in chieste), "")
    detto = " ".join(str(stato.get("chiesto") or stato.get("user_message") or "").split())[:160]
    return _COMANDO_NON_FATTO.format(
        chiesto=f"{prima[:400]}», e alla tua domanda ha risposto «{detto}" if prima else detto,
        come=_COME_SI_FA.get(che, " con gli strumenti pc_*"),
        salvo=_SALVO if set(chieste) <= {"manda", "scrivi", "apri"} else "")


_SCRITTO_NON_MANDATO = ("(Controllo automatico di Jack, non dell'utente) Il messaggio «{testo}» e' SCRITTO nella casella ma NON e' "
                        "partito, e l'utente ti ha chiesto di mandarlo. Mandalo adesso: Invio (o il pulsante Invia) con «manda_a»; la "
                        "conferma la chiede l'app. Poi di' com'e' andata.")


def _lasciato_a_meta(stato: dict, testo) -> str:
    """Ha scritto il messaggio nella casella, non ha premuto Invio e sta per rispondere: era cosi' anche il 22/12/2026
    («inviato», e il messaggio era ancora li'). Una volta per richiesta; "" se non serve."""
    if (stato.get("spinta_meta") or stato.get("mandato_davvero") or stato.get("schermo_fermato") or stato.get("detto_no")
            or "manda" not in (stato.get("chieste_pc") or ()) or not str(stato.get("testo_scritto") or "").strip()
            or not _CASELLA_MESSAGGIO.search(str(stato.get("campo_cliccato") or "")) or azioni_pc.domanda_vera(testo)):
        return ""
    stato["spinta_meta"] = True
    return _SCRITTO_NON_MANDATO.format(testo=" ".join(str(stato["testo_scritto"]).split())[:200])


def _frase_promessa(testo: str) -> str:
    """La frase che promette o racconta un'azione («sto aprendo Paint», «Lo faccio subito.»), "" se non c'e'."""
    for m in _PROMETTE.finditer(testo):
        if _OFFERTA.search(testo[max(0, m.start() - 60):m.start()]):
            continue
        inizio = max(testo.rfind(c, 0, m.start()) for c in ".!?:\n") + 1
        fine = min([x for x in (testo.find(c, m.end()) for c in ".!?\n") if x >= 0] or [len(testo)])
        if testo[fine:fine + 1] == "?":  # «Procedo?»: una domanda, non una promessa
            continue
        return " ".join(testo[inizio:fine].split())[:150] or "…"
    return ""


def _solo_a_parole(stato: dict, testo, di_nuovo: bool = False) -> str:
    """La nota per la prima risposta senza strumenti che promette o racconta un'azione («sto aprendo Paint», «Lo
    faccio subito.», «Fatto!») o che, col PC acceso, a «parli senza fare nulla» risponde ancora senza fare; "" se va
    bene. Col PC acceso conta ogni risposta; senza, solo una risposta corta che e' tutta una promessa."""
    if not isinstance(testo, str) or stato.get("modo") == "piano":  # in Pianificazione si presenta il piano e basta
        return ""
    return _di_suo(_promesso_a_parole, stato, testo, di_nuovo)


def _promesso_a_parole(stato: dict, testo: str, di_nuovo: bool) -> str:
    if (lavoro := _lavoro_sul_testo(stato, testo)) and lavoro.presentato:
        return ""  # «Fatto! Ecco la versione corta: ...»: il lavoro chiesto e' li' sotto
    pc_acceso = any(p.get("acceso") for p in stato.get("pc_utente") or [])
    con_pc = pc_acceso and "pc_apri" in str(stato.get("nomi_attivi") or "")
    if not con_pc:
        corto = " ".join(testo.split())
        if not corto or len(corto) > _PROMESSA_CORTA:
            return ""
        annuncio = _annuncio(stato, testo)
        frase = _frase_promessa(testo) or (
            corto[:150] if annuncio and not _OFFERTA.search(testo[max(0, annuncio.start() - 60):annuncio.start()]) else "")
        if not frase:
            return ""
        return _ANCORA_SENZA_FARE if di_nuovo else _PROMESSA_SENZA_FARE.format(frase=frase)
    frase = _frase_promessa(testo) or fatto_lingue.promessa(_chiesto_altrove(stato), testo, bool(stato.get("sul_pc")))
    if frase:
        return _ANCORA_PROMESSE if di_nuovo else _SOLO_PROMESSE.format(frase=frase)
    chiesto = _parole_sue(stato)
    # «parli senza fare nulla», «non hai aperto niente», «dici bugie» (vedi _CONTESTA) e ancora nessuno strumento.
    if not di_nuovo and isinstance(chiesto, str) and _CONTESTA.search(chiesto):
        return _CREDIGLI
    return ""


_IO_HO = (r"\b(?:ho|l'ho|l’ho|li ho|le ho|lo ho|gliel\w*\s?ho|gliel'ho|te l'ho|te li ho|te le ho|ti ho|vi ho|gli ho|"
          r"abbiamo)(?:\s+(?:gia'|già|appena|ora|adesso|anche|subito|correttamente|davvero|regolarmente|io))*\s+")
# Cose che succedono fuori da questa chat: dette fatte, ci vuole uno strumento che le ha fatte.
_FATTO_FUORI = (r"inviat|mandat|spedit|inoltrat|pubblicat|prenotat|cancellat|eliminat|programmat|impostat|chius[oaie]|"
                r"stampat|caricat|condivis|archiviat|spostat|rinominat|installat|disinstallat|scaricat|spent[oaie]|"
                r"riavviat|consegnat")
# Queste solo con una cosa fuori dalla chat vicino («ho creato il documento»; «ho creato per te questa lista:» no).
# «Messo in ordine / in tabella / in grassetto» e' lavoro sul testo dentro la chat, non un'azione fuori (21/12/2026).
_FATTO_SU = (r"creat|salvat|aggiunt|modificat|aggiornat|mess[oaie](?!\s+(?:in|a)\s+(?:ordine|fila|colonna|colonne|elenco|"
             r"evidenza|grassetto|corsivo|tabella|lista|punti|chiaro|risalto|bella|pulito))|segnat|annotat|registrat|compress[oaie]|zippat")
# «Blocco note» e' un programma, non una nota: «ho messo il blocco note a sinistra» spariva anche se era vero (24/12/2026).
_COSA_FUORI = (r"file|document|cartell|cestino|\.?zip\b|event|calendari|agenda|promemoria|svegli|nota|(?<!blocco\s)note\b|appunt|registro|memoria|"
               r"immagin|foto|disegn|presentazion|pdf|word|excel|foglio|drive|progett|bozz|mail|messaggi|contatt|"
               r"attivit|playlist|lista della spesa|da fare|notion|todoist|dropbox|onenote|evernote|app\b|sito|pagina")
_DICE_FATTO = re.compile(
    r"(?i)" + _IO_HO + r"(?:" + _FATTO_FUORI + r")\w*|"
    + _IO_HO + r"(?:" + _FATTO_SU + r")\w*\b[^.!?\n]{0,50}\b(?:" + _COSA_FUORI + r")|"
    r"\b(?:messaggi?o?|mail|e-?mail|whatsapp|promemoria|evento|appuntamento|file|documento|presentazione|nota|"
    r"prenotazione|sveglia)\b[^.!?\n]{0,30}(?<!\bnon )\b(?:e'|è|sono)\s+(?:stat[oaie]\s+)?(?:appena\s+|gia'\s+|già\s+|"
    r"correttamente\s+)?(?:" + _FATTO_FUORI + r"|creat|salvat|aggiunt)[oaie]?\b|"
    # «Messaggio inviato a Marco.», «Sveglia messa alle 7.»: a inizio riga o di frase (21/12/2026: prima solo riga).
    r"(?:(?m:^)|(?<=[.!?…]\s))[^\w\n]{0,40}(?:messaggio|messaggi|mail|e-?mail|promemoria|sveglia|evento|appuntamento|file|"
    r"documento|nota|prenotazione|ordine|pagamento|bonifico)\s+(?:" + _FATTO_FUORI
    + r"|creat|salvat|aggiunt|mess|effettuat)[oaie]?\b|"
    r"(?m:^[^\w\n]{0,40}fatto\s*(?:[!.,:]|$))|"
    # «Ok, ho salvato tutto.»
    + _IO_HO + r"salvat[oaie]\s+tutto\b|"
    # «Ho scritto il file sul desktop»: scrivere un testo in chat no, metterlo in una cartella si'.
    + _IO_HO + r"scritt[oaie]\b[^.!?\n]{0,60}\b(?:sul\s+(?:tuo\s+)?desktop|sulla\s+(?:tua\s+)?scrivania|nei\s+(?:tuoi\s+)?(?:download|documenti)|nella\s+cartella)\b")
# Contatti con altre persone (21/12/2026): «ho scritto a Marco», «ho risposto a Giulia su WhatsApp», «ho chiamato il
# dottore», «ho avvisato il gruppo». Solo con qualcuno dopo: «ho scritto una poesia», «ho chiamato la funzione» restano.
_A_QUALCUNO = (r"(?:[Aa]nche\s+)?(?:(?:(?:a|ad|al|alla|allo|ai|agli|alle|il|la|lo|l'|l’|i|gli|le|tuo|tua|tuoi|tue)\s+)|(?:all|l)['’])*"
               r"(?:[A-ZÀ-Ý][a-zà-ÿ]{2,}|(?i:fornitor|client|negozi|ristorant|medic|dottor|dentist|uffic|aziend|hotel|"
               r"albergo|agenzia|banca|assicurazion|capo|collega|colleghi|amic|mamma|pap[aà]|madre|padre|fratell|"
               r"sorell|marit|mogli|ragazz|fidanzat|nonn|zi[oae]\b|cugin|vicin|proprietari|padron|tecnic|idraulic|"
               r"elettricist|avvocat|commercialist|segreteri|gruppo|whatsapp|telegram|sms))")
_DICE_CONTATTATO = re.compile(
    r"(?<![\w'’])(?:[Hh]o|[Ll]'ho|[Ll]’ho|[Ll]i ho|[Ll]e ho|[Gg]li ho|[Aa]bbiamo)(?:\s+(?:gi[aà]'?|appena|anche|subito|io))*"
    # a una persona si scrive «a»: «Ho scritto il Makefile.» e' il file che ha appena scritto, e Jack finiva col dire di non averlo fatto (29/12/2026)
    r"\s+(?:(?:scritt|rispost|telefonat)[oaie]?\s+(?=(?:[Aa]nche\s+)?(?:all['’]|(?:a|ad|al|allo|alla|ai|agli|alle)(?!\w)))|(?:chiamat|contattat|avvisat|ricontattat|richiamat)[oaie]?\s+)" + _A_QUALCUNO
    + r"|(?<![\w'’])(?:[Gg]li|[Ll]e)\s+ho\s+(?:(?:gi[aà]'?|appena|anche|subito|io)\s+)*(?:scritto|risposto|telefonato)\b")   # «le ho scritto che la richiami»
# Pagamenti e acquisti: Jack non ha strumenti per pagare (solo dal PC, in Jack Code).
_DICE_PAGATO = re.compile(
    r"(?i)" + _IO_HO + r"(?:pagat|comprat|acquistat|bonificat|saldat)[oaie]?\b|"
    # «Ordinato» e' anche «messo in ordine» («ho ordinato le voci per data»): non conta quando si parla di mettere in
    # fila qualcosa nella risposta; «ho ordinato il regalo» si' (21/12/2026).
    + _IO_HO + r"ordinat[oaie]?\b(?![^.!?\n]{0,60}\b(?:alfabetic|cronologic|crescent|decrescent|in\s+ordine|per\s+"
    r"(?:data|importanza|priorit|prezzo|nome|anno|categori|tipo|dimension|lunghezz|valore|urgenz|rilevanz)|"
    r"dal(?:la)?\s+(?:pi[uù]|meno)|voci|elenc|righe|colonne|dati\b|risultati|punti|idee|appunti|paragraf|frasi|"
    r"parole|numeri|nomi|capitoli|argomenti|passaggi))|"
    + _IO_HO + r"effettuat[oaie]?\s+(?:il|un|l'|l’)\s*(?:pagamento|bonifico|ordine|acquisto|versamento)")
# Ricerche e controlli inventati: «ho controllato il tuo calendario», «ho cercato sul web» senza nessuno strumento.
_DICE_GUARDATO = re.compile(
    r"(?i)" + _IO_HO + r"(?:controllat|verificat|cercat|consultat|guardat)[oaie]?\s+(?:anche\s+|bene\s+)?(?:sul\s+web|"
    r"online|on\s+line|in\s+rete|su\s+internet|su\s+google|nel(?:la)?\s+(?:tu[oa]\s+)?(?:calendario|agenda|posta|"
    r"casella|mail|drive|cartella)|il\s+(?:tuo\s+)?(?:calendario|meteo|prezzo|sito|volo|treno)|la\s+(?:tua\s+)?"
    r"(?:agenda|posta|mail|casella)|i\s+(?:tuoi\s+)?(?:impegni|eventi|file|documenti|voli|prezzi|messaggi)|"
    r"le\s+(?:tue\s+)?(?:mail|email|e-mail|notizie|recensioni)|gli\s+orari)")
_FATTO_A_VUOTO = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}», ma nessuno strumento ha fatto "
                  "questa cosa in questa richiesta: non e' successa. E' falso, non puoi dirlo. Se uno dei tuoi "
                  "strumenti puo' farlo, fallo adesso e poi racconta solo quello che ha fatto davvero. Se nessuno "
                  "strumento puo', di' chiaramente che non l'hai fatto, perche', e cosa puo' fare l'utente. Se invece "
                  "l'utente voleva solo un testo scritto qui (una mail, un elenco, una correzione), ridagli il testo "
                  "intero, cominciando da quello, senza dire di averlo creato o salvato altrove.")
# La pagina o il programma e' li' davanti: «se nessuno strumento puo'» faceva rispondere «non ho uno strumento per metterle nel carrello» (24/12/2026).
_FATTO_A_VUOTO_DAVANTI = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}», ma nessuno strumento ha fatto questa cosa in questa richiesta: non e' successa. "
                          "E' falso, non puoi dirlo. {strumenti} Falla adesso, un passo dopo l'altro, poi racconta solo quello che hai fatto davvero.")
_ANCORA_A_VUOTO = ("(Controllo automatico di Jack, non dell'utente) Ancora: dici di averlo fatto ma nessuno strumento "
                   "l'ha fatto. O chiami adesso lo strumento giusto, o scrivi la verita': non l'hai fatto.")
_PROMESSA_DOPO = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}», ma piu' tardi non ti farai vivo "
                  "da solo: succede solo con un promemoria (crea_promemoria, anche con avvisa_se per i controlli), una "
                  "chiamata (chiamami) o un lavoro in sottofondo, e in questa richiesta non ne hai creato nessuno. Se "
                  "l'utente ti ha chiesto di avvisarlo o di ricordarglielo, crealo adesso; se no, non promettere di "
                  "farti vivo: digli che, se vuole, puo' chiederti un promemoria.")
_ANCORA_PROMESSA_DOPO = ("(Controllo automatico di Jack, non dell'utente) Ancora: prometti di farti vivo piu' tardi senza "
                         "aver creato un promemoria. O lo crei adesso, o non lo prometti.")
_NOTA_ONESTA = ("_Attenzione: in questa risposta non ho fatto nessuna azione (niente è stato inviato, creato o salvato). "
                "Se vuoi che lo faccia, chiedimelo di nuovo._")
# Quando qualcosa Jack l'ha fatto davvero, ma una frase diceva fatta anche un'altra cosa: si toglie solo quella.
_NOTA_TOLTA = "_Nota: ho tolto dalla risposta una frase su una cosa che non ho fatto davvero._"
_NOTA_PROMESSA = ("_Nota: non ho impostato nessun promemoria, quindi più tardi non mi farò vivo da solo: se vuoi, "
                  "chiedimelo e lo imposto._")
_FATTO_IN_PARTE = ("Ho fatto solo una parte di quello che avevo scritto: il resto non l'ho fatto. Dimmi se vuoi che ci "
                   "riprovi.")


def _senza_codice(testo: str) -> str:
    return re.sub(r"(?s)```.*?(```|$)", " ", testo or "")


# Promesse di farsi vivo piu' tardi («ti avviso domani», «ti ricordero' di...», «ti faccio sapere»). Jack si fa vivo da
# solo SOLO con un promemoria, una chiamata, il ripasso programmato o un lavoro in sottofondo: senza uno di questi la
# promessa non la mantiene nessuno, e l'utente aspetta un avviso che non arrivera' (21/12/2026).
_QUANDO_DOPO = (r"(?:domani|stasera|stanotte|stamattina|dopodomani|pi[uù]'?\s+tardi|dopo\b|appena|quando|"
                r"(?:tra|fra)\s+(?:\d|un|una|poco|qualche|mezz|due|tre|cinque|dieci)|luned|marted|mercoled|gioved|vener|"
                r"sabato|domenica|alle\s+\d|il\s+\d)")
_PROMETTE_DOPO = re.compile(
    # Il futuro: «ti avvisero'», «te lo ricordero'», «Jack ti avvisera'» (non il condizionale «ti avviserei»).
    r"(?i)\b(?:ti|te\s+l[oaie]|ve\s+l[oaie]|vi)\s+(?:avvis|ricord|richiam|aggiorn|contatt|ricontatt|notifich|chiam)"
    r"er(?:ò|o'|à|a'|emo|anno)(?!\w)|"
    r"\b(?:ti|vi)\s+scriver(?:ò|o'|à|a')\s+(?:io\s+)?" + _QUANDO_DOPO + r"|"
    r"\b(?:ti|vi)\s+(?:far[oò]|faro'|faccio)\s+sapere\b|\b(?:ti|vi)\s+terr[oò]\s+aggiornat|"
    r"\bmi\s+(?:far[oò]|faro'|faccio|rifar[oò]|rifaccio)\s+viv[oa]\b|"
    # Il presente con un «quando»: «ti avviso domani», «ti chiamo alle 8», «ti scrivo appena...».
    r"\b(?:ti|te\s+l[oaie]|vi)\s+(?:avviso|ricordo|richiamo|chiamo|scrivo|aggiorno|ricontatto|contatto)\s+(?:io\s+)?"
    + _QUANDO_DOPO)
# Prima di una promessa: «se vuoi», «posso», «vuoi che»... e' un'offerta; «non» la nega. «Quando scende, ti avviso»
# invece resta una promessa (il filtro delle offerte delle azioni la lascerebbe passare).
_OFFRE_DI_FARE = re.compile(r"(?i)(?:\bse\s+(?:vuoi|preferisci|ti\s+va|ti\s+serve|serve|desideri|lo\s+desideri|ti\s+fa)|"
                            r"\bposso\b|\bpotrei\b|\bvuoi\s+che\b|\bpreferisci\s+che\b|\bdimmi\s+se\b|"
                            r"\b(?:non|né|ne'|nessun\w*)\b[^.!?\n]{0,30})[^.!?\n]*$")
# Gli strumenti con cui Jack si fa vivo da solo piu' tardi (il diario: la domanda della sera, se programmata).
# Non la squadra: lavora dentro la stessa risposta e poi non torna (prima copriva «ti avviso quando esce il prezzo»).
_SI_FA_VIVO = re.compile(r"^(?:crea_promemoria|chiamami|programma_ripasso|programma_diario|avvia_lavoro_in_sottofondo)$")

# Di che cosa parla una frase «fatta», e quali strumenti fanno davvero quella cosa (21/12/2026). Prima bastava
# un'azione qualsiasi riuscita, in questa risposta o in quella prima, per far passare ogni frase: Jack creava il
# promemoria e scriveva anche «e ho mandato la mail a Marco»; o, dopo una mail vera, a «mandala anche a Luca»
# rispondeva «Fatto!» senza mandare niente. Ora una frase che nomina una cosa (la mail, l'evento, il file...) passa
# solo se e' riuscito uno strumento che fa quella cosa: in questa richiesta, o nelle ultime risposte se l'utente non
# l'ha appena chiesta di nuovo. Una frase senza cosa («Fatto!») vale come prima.
_OGGETTI_AZIONI = [(re.compile(r"(?i)\b(?:" + parole + r")\b"), re.compile(r"^(?:" + strumenti + r")$"))
                   for parole, strumenti in (
    (r"e-?mail|mail|posta elettronica", r"posta_scrivi|posta_a_tanti|_mandato"),
    (r"messaggi|messaggio|whatsapp|telegram|sms", r"posta_scrivi|posta_a_tanti|team_scrivi|_mandato"),
    (r"promemoria|sveglia|sveglie|chiamata|ricordami|avvisami|svegliami|chiamami",
     r"crea_promemoria|elimina_promemoria|chiamami|programma_ripasso|programma_diario"),
    (r"evento|eventi|calendario|agenda|appuntamento|appuntamenti", r"calendario_crea|_nel_documento"),
    (r"file|documento|documenti|pdf|word|excel|foglio|fogli|presentazione|presentazioni|powerpoint|slide",
     r"crea_file|crea_presentazione|documento_crea|(?:scrivi|modifica|elimina|ripristina)_file(?:_progetto)?|"
     r"team_documenti|team_schede|pc_salva_disegni|pc_file_cambia|pc_foglio|_media"),
    # «Ricordo» conta solo come cosa («il ricordo»), non come verbo: «Fatto, ti ricordo di chiamare...» dopo un
    # promemoria vero era «falso» (sembrava un ricordo salvato in memoria).
    (r"memoria|(?:il|un|i|dei|del|nei|ai|tuoi|miei|suoi|tuo|mio|suo|questo|quel|quei|nuovo|nuovi)\s+ricord[oi]",
     r"ricorda_informazione|dimentica_informazione|ricorda_cosa|dimentica_cosa"),
    (r"registro", r"registra_nel_registro|elimina_dal_registro"),
    (r"nota|(?<!blocco\s)note|appunti|appunto|diario|onenote",
     r"note_crea|scrivi_diario|programma_diario|ricorda_informazione|ricorda_cosa|registra_nel_registro|_nel_documento"),
    (r"attivit[aà]|cose da fare|to-?do", r"attivita_aggiungi|attivita_fatta|_nel_documento"),
    (r"immagine|immagini|foto|disegno|disegni|video",
     r"genera_immagine|modifica_immagine|genera_video|ricorda_cosa|registra_nel_registro|crea_file|"
     r"crea_presentazione|documento_crea|pc_disegna_foto|pc_disegna_testo|pc_salva_disegni|pc_file_cambia|pc_foglio|pc_impostazioni|_media"),
    (r"chat", r"elimina_chat|archivia_chat|scrivi_alle_chat|team_scrivi"),
    (r"app|sito", r"fai_un_sito|pubblica_app|app_online|(?:scrivi|modifica)_file(?:_progetto)?"),
    (r"playlist|brano|brani|canzone|canzoni|musica", r"musica"),
    (r"schede|scheda|mazzo|mazzi", r"crea_schede|esito_scheda|ripasso_elimina"),
    # «Ho creato la cartella Fatture», «li ho messi nel cestino»: sul PC dell'utente lo fa pc_file_cambia, nei progetti i loro strumenti.
    (r"cartell[ae]|\.?zip|cestino", r"pc_file_cambia|(?:scrivi|modifica|elimina|ripristina)_file(?:_progetto)?|crea_file|pc_salva_disegni|posta_\w+|_media"),
    # Pagare e comprare: nessuno strumento lo fa, neanche il PC (arrivato al pagamento il clic lo fa l'utente). Non
    # «ordine» ne' «ordinare»: «ho messo in ordine i tuoi appunti» e' lavoro vero dentro la chat (21/12/2026).
    (r"paga|pagare|pagato|pagamento|pagamenti|bonifico|bolletta|bollette|compra|comprare|comprato|acquisto|acquisti|"
     r"acquista|acquistato", r"(?!)"),
)]
_MAIL = 0
_MESSAGGI = 1    # la riga dei messaggi: anche «ho scritto a Marco»
_PAGAMENTI = len(_OGGETTI_AZIONI) - 1
_QUALCOSA = -1   # l'utente chiede di fare qualcosa senza dire cosa («mandala anche a Luca», «fallo»)
_PROMEMORIA = 2  # la riga dei promemoria qui sopra: anche le promesse di farsi vivo
# Strumenti che possono fare quasi qualsiasi cosa (il PC, un comando, un'app collegata via connettore, la squadra, le
# cui mani lavorano con i loro strumenti): dal nome non si puo' smentire quello che dice Jack, coprono ogni cosa.
# Aprire un'app o una pagina, accendere il PC, entrarci o leggerne le impostazioni non copre «ho mandato la mail»
# (21/12/2026: in Jack Code quasi ogni risposta ne ha uno, e il controllo per oggetto era spento proprio li'). La
# squadra non c'e' piu': le sue mani guardano soltanto.
_FA_DI_TUTTO = re.compile(r"^(?:pc_(?!(?:apri|accendi|accedi|impostazioni|browser_apri|guardami|chiudi|browser_chiudi|"
                          r"messaggio|salva_disegni|aspetta|browser_aspetta|file_leggi|file_cambia|finestre_sposta|scorri_chiesto)$)\w+|esegui_comando|connettore_usa)$")
# Per «mail mandata» e «messaggio inviato» no: scrivere il testo nella casella non e' mandarlo. Il 22/12/2026 Jack ha
# scritto a Ennio su WhatsApp senza premere Invio e ha detto «inviato»: il clic nella casella copriva la frase. Dal PC
# conta solo l'invio vero, confermato e partito (_mandato), o un Invio premuto che non si e' capito a chi andava.
_PUO_MANDARE = re.compile(r"^(?:connettore_usa|esegui_comando|pc_comando|_forse_mandato)$")
# Cosa l'utente chiede di FARE adesso («manda», «crea», «mettimi», «mandala anche a Luca», «fallo»...): per quelle cose
# contano solo gli strumenti di questa richiesta, non quelli delle risposte di prima.
_VERBI_AZIONE = (r"mand|invi|spedisc|inoltr|rimand|scriv|rispond|cre|aggiung|mett|salv|segn|annot|registr|prenot|"
                 r"programm|impost|cancell|elimin|togl|spost|rinomin|caric|condivid|pubblic|gener|disegn|prepar|"
                 r"ricord|svegli|chiam|avvis|pag|ordin|compr|acquist")
_CHIEDE_DI_FARE = re.compile(
    # L'imperativo, anche con i pronomi attaccati: «manda», «mandala», «mandagliela», «mettimelo», «inoltrala».
    r"(?i)\b(?:" + _VERBI_AZIONE + r")(?:a|i|isci)(?:mi|ti|ci|vi|gli|le|me|te|ce|ve|glie)?(?:l[oaie]|ne)?\b|"
    r"\b(?:fallo|falla|falli|fammelo|fammela|faglielo|rifallo|rifalla|riprova|riprovaci)\b|"
    r"\b(?:puoi|potresti|riesci a|devi|vorrei che|voglio che)\s+(?:\w+\s+){0,2}?(?:" + _VERBI_AZIONE + r")\w*")
# «Fammi capire», «fammi un esempio», «fai un riassunto»: chiedono una risposta, non un'azione fuori dalla chat.
_SOLO_RISPOSTA = re.compile(r"(?i)\b(?:fammi|fai|fa)\s+(?:capire|sapere|vedere|un esempio|un riassunto|una sintesi|"
                            r"un elenco|una lista|un confronto|un piano|un calcolo|i conti|due conti)\b|"
                            r"\b(?:ricordami|dimmi|spiegami|scrivimi)\s+(?:come|cosa|perch|quando|quanto|chi|dove|se)\b")
_FAMMI = re.compile(r"(?i)\b(?:fammi|fai|fate|faccia|mi fai|mi faresti)\b")
_LA_SVEGLIA = re.compile(r"(?i)\b(?:la|una|le|della|questa|quella|mia)\s+svegli[ae]\b")  # «hai messo la sveglia?»: e' la cosa, non «sveglia!»
# «Si', l'ho gia' mandata ieri»: parla di un'azione di prima anche se adesso l'utente ne chiede una («se no mandala»).
_GIA_FATTO = re.compile(r"(?i)\b(?:gi[aà]|ieri|stamattina|stamani|l'altro giorno|la settimana scorsa|poco fa|"
                        r"prima|alle\s+\d|avevo|aveva)\b")


def cose_chieste(messaggio) -> frozenset:
    """Le cose (righe di _OGGETTI_AZIONI) che il messaggio dell'utente chiede di fare adesso; _QUALCOSA se chiede di
    fare qualcosa senza nominare cosa («mandala anche a Luca», «fallo», «riprova»)."""
    if not isinstance(messaggio, str):
        return frozenset()
    resto = _SOLO_RISPOSTA.sub(" ", argini.estremi(messaggio))  # «fammi capire», «ricordami come si fa»: domande, non azioni
    cose = frozenset(i for i, (parole, _s) in enumerate(_OGGETTI_AZIONI) if parole.search(resto))
    if _CHIEDE_DI_FARE.search(_LA_SVEGLIA.sub(" ", resto)):
        return cose or frozenset({_QUALCOSA})
    # «Fammi un promemoria», «fai la mail a Marco»: «fai» chiede un'azione solo con la cosa da fare.
    return cose if _FAMMI.search(resto) else frozenset()


# Gli stessi verbi stanno in tante domande: «chi paga?», «il capo non mi paga», «come si registra», «le password salvate», «dieci pagine», «in carica». Per il
# controllo delle azioni finte non cambia niente, ma per decidere se guardare nel manuale e sul web si': 55 domande di tutti i giorni su 1.230 restavano
# senza, prese per un ordine (24/12/2026).
_IN_ARE = r"(?:mand|invi|inoltr|rimand|cre|salv|segn|annot|registr|prenot|programm|impost|cancell|elimin|spost|rinomin|caric|pubblic|gener|disegn|prepar|ricord|svegli|chiam|avvis|pag|ordin|compr|acquist)"
_IN_ERE = r"(?:scriv|rispond|aggiung|mett|togl|condivid|spedisc)"
_PRIMA_NON_ORDINA = frozenset("""chi non si mi ti ci vi lo la li le gli ne che se quanto quanta quanti quante quando come dove perche cosa cui lui lei loro il i un una uno del dello della dei degli delle al allo alla ai agli alle nel nello nella nei negli nelle
sul sullo sulla sui sugli sulle dal dallo dalla dai dagli dalle in di da con per senza tra fra quale quali qual questo questa questi queste quel quella quei quelle quello ogni nessun nessuna qualche alcuni alcune mio mia miei mie tuo tua tuoi tue suo sua suoi sue
nostro nostra nostri nostre vostro vostra busta buste me te ce ve io tu noi voi due tre quattro cinque sei sette otto nove dieci cento molti molte tanti tante altri altre piu""".split())
_ORDINE = re.compile(
    rf"\b(?:{_IN_ARE}a|{_IN_ERE}i)(?:mi|ci|gli|le|lo|la|li|ne|(?:me|te|ce|ve|glie)(?:l[oaie]|ne))\b|\b(?:ricord|segn|annot)ati\b|\b(?:mi|ci|le|lo|la|li|me l[oaie]|me ne|ce l[oaie]|glie ?l[oaie]|gli(?! (?:ordin|avvis|acquist)i\b)) (?:{_IN_ARE}|{_IN_ERE})i\b|"
    rf"\b(?:fallo|falla|falli|fammel[oa]|faglielo|rifall[oa]|riprova|riprovaci)\b|\b(?:puoi|potresti|riesci a|devi|vorrei che|voglio che) (?:\w+ ){{0,2}}?(?:{_IN_ARE}|{_IN_ERE})\w*")
# «Cancelli tutte le chat?», «mandi una mail a Marco?»: chiede a lui.
_LO_FAI = re.compile(rf"(?:^|[.,;:?!] ?|\b(?:jack|ora|adesso|poi|ok|allora) )(?:(?:{_IN_ARE}|{_IN_ERE})i (?:il|lo|la|i|gli|le|un|una|uno|tutt[oaie]|quest[oaie]|quell[oaie]|due|tre) [^?]*\?|create\b)|(?:^|[.,;:?!] ?|\b(?:jack|ora|adesso|poi|ok|allora) )(?:{_IN_ARE}|{_IN_ERE})i l'[^?]*\?")
_FALSI_ORDINI = re.compile(r"\b(?:(?<=[a-z] )segnal[oaie]|general[ei]|programma (?:per|gratis|gratuito|che)|impost[ae] (?:di|sostitutiva|municipale|comunale|regionale|sul|sulla|sui)|\w+a pubblica(?! (?:un|il|lo|la|i|gli|le|quest\w+|su|sul|sulla)\b))\b")
_IMPERATIVO = re.compile(rf"(?:([\w']+) )?\b({_IN_ARE}a|{_IN_ERE}i)\b(?!')")
# «L'assicurazione paga?», «il mio smartwatch segna 120»: c'e' chi lo fa, e non e' Jack.
_CON_SOGGETTO = re.compile(rf"(?:^|[.?!,;:] ?|\b(?:e|ma|se|che|quando|perche|o|poi|ora|adesso) )(?:l'|(?:il|lo|la|un|una|uno|quest[oa]|quel|quell[oa]|ogni) )(?:\w+ ){{1,3}}(?:{_IN_ARE})a\b")


# «Programmami 3 giorni a Lisbona», «preparami un menu per 3 giorni»: si risponde scrivendo, e le schede del manuale servono. Prese per ordini, restavano senza (1/1/2027).
_UN_PIANO = re.compile(r"(?i)\b(?:programma|prepara|crea|genera|organizza)(?:mi|ci)?\s+(?:(?:un[ao]?|il|la|dei|delle|\d{1,2}|due|tre|quattro|cinque|sette|dieci)\s+)?(?:bel\w*\s+|piccol\w\s+|semplice\s+|buon\w*\s+)?"
                       r"(?:giorn[oi]|itinerari\w*|week ?-?end|viaggi\w*|vacanz\w+|men[uù]|diet[ae]|scheda (?:di |per )?(?:allenament|palestra|esercizi)\w*|piano (?:di |per |da )?\w+|allenament\w+|ricett\w+|lezion\w+|percors\w+)(?!\w)")
_E_ANCHE_ALTRO = re.compile(r"(?i)\b(?:promemoria|sveglia|ricordam\w+|avvis\w+|whatsapp|mail|email|pdf|excel|word|file|foglio|calendario|agenda|ogni (?:giorno|mattina|sera|luned|marted|mercoled|gioved|venerd|sabato|domenica|settimana)\w*|alle \d|salva\w*|manda\w*|invia\w*|pc|computer|cartella|sito|app)\b")


def un_piano_da_scrivere(messaggio, chieste: frozenset) -> bool:
    """Chiede un programma, un menu, un itinerario: niente da fare fuori dalla risposta."""
    return chieste == frozenset({_QUALCOSA}) and isinstance(messaggio, str) and bool(_UN_PIANO.search(messaggio[:400])) and not _E_ANCHE_ALTRO.search(messaggio[:1500])


def ordina(messaggio) -> bool:
    """Chiede a Jack di fare una di quelle cose, o ne parla e basta?"""
    if not cose_chieste(messaggio):
        return False
    piano = re.sub(r"\bsì\b", "ok", argini.estremi(messaggio).lower().replace("’", "'"))   # senza accento sarebbe «si paga»
    piano = "".join(x for x in unicodedata.normalize("NFD", piano) if not unicodedata.combining(x))
    piano = re.sub(r"\s+", " ", _SOLO_RISPOSTA.sub(" ", piano))
    piano = _CON_SOGGETTO.sub(" ", _FALSI_ORDINI.sub(" ", _LA_SVEGLIA.sub(" ", piano)))
    if _ORDINE.search(piano) or _LO_FAI.search(piano) or any((m[1] or "").rsplit("'", 1)[-1] not in _PRIMA_NON_ORDINA and not (m[1] or "").endswith("'") for m in _IMPERATIVO.finditer(piano)):
        return True
    return bool(_FAMMI.search(piano) and any(parole.search(piano) for parole, _s in _OGGETTI_AZIONI))


def _cose_nominate(testo: str, inizio: int, fine: int, limite: int | None = None) -> set[int]:
    """Le cose di cui parla la frase fatta trovata in testo[inizio:fine]: quelle nominate da li' in avanti, fino a 50
    caratteri dopo, senza uscire dalla frase e senza arrivare alla frase fatta dopo (limite): «ho mandato la mail a
    Marco e ho creato il promemoria» sono due frasi fatte, la mail e il promemoria. Se non ce ne sono, l'ultima
    nominata subito prima («la mail l'ho mandata»). Vuoto se non nomina niente («Fatto!»)."""
    stop = min([x for x in (testo.find(c, fine) for c in ".!?\n") if x >= 0] or [len(testo)])
    if limite is not None and limite > inizio:
        stop = min(stop, limite)
    dopo = testo[inizio:min(stop, fine + 50)]
    if re.match(r"(?i)\W*fatto\b", dopo):   # «Fatto. Al primo tentativo non trovavo la chat, ...» non parla di una chat cancellata
        dopo = re.sub(r"(?i)\bnon\s+[^,;:.!?\n]*", " ", dopo)
    cose = {i for i, (parole, _s) in enumerate(_OGGETTI_AZIONI) if parole.search(dopo)}
    if cose:
        return cose
    prima = testo[max(0, inizio - 40, max(testo.rfind(c, 0, inizio) for c in ".!?\n") + 1):inizio]
    ultime = [(m.start(), i) for i, (parole, _s) in enumerate(_OGGETTI_AZIONI) for m in parole.finditer(prima)]
    return {max(ultime)[1]} if ultime else set()


def _coperta(cose: set[int], fatte_ora: set[str], fatte_prima: set[str], chieste, frase: str = "") -> bool:
    """La frase che dice fatte queste cose ha dietro uno strumento che le ha fatte davvero? Per le cose che l'utente
    chiede adesso (o per tutte, se chiede qualcosa senza dire cosa) contano solo gli strumenti di questa richiesta,
    a meno che la frase parli di prima («l'ho gia' mandata ieri»)."""
    if chieste and _GIA_FATTO.search(frase or ""):
        chieste = frozenset()
    if not cose:  # «Fatto!», «L'ho mandato»: basta un'azione vera (di prima solo se non ne chiede un'altra adesso)
        return bool(fatte_ora or (fatte_prima and not chieste))
    for i in cose:
        strumenti = _OGGETTI_AZIONI[i][1]
        adesso = i in chieste or _QUALCOSA in chieste
        # I pagamenti mai, neanche coi clic sul PC: arrivato al pagamento Jack si ferma e il clic lo fa l'utente.
        di_tutto = _PUO_MANDARE if i in (_MAIL, _MESSAGGI) else _FA_DI_TUTTO
        if any((di_tutto.match(n) and i != _PAGAMENTI) or strumenti.match(n)
               for n in (fatte_ora if adesso else fatte_ora | fatte_prima)):
            return True
    return False


_SCARICATO = re.compile(r"(?i)scaricat[oaie]?\b")
_FATTO_PC = re.compile(r"(?i)\b(?:chius|spent|riavviat)[oaie]\b")  # con un PC in gioco li controlla azioni_pc

_HA_MANDATO = re.compile(r"(?i)(?:mandat|inviat|inoltrat|spedit|scritt|rispost)[oaie]")
_SPEDITO = re.compile(r"(?i)(?:mandat|inviat|inoltrat|spedit)[oaie]")
_MAI_UN_NOME = frozenset({_MAIL, _MESSAGGI, _PAGAMENTI})   # «ho mandato la mail» resta da provare anche se c'e' un programma che si chiama «Mail»
_SOLO_PAROLE = frozenset({_PROMEMORIA, _PROMEMORIA + 1, 7, 8})   # promemoria, appuntamenti, appunti, cose da fare
_QUELLO_CHE_HA_SCRITTO = re.compile(r"[:«\"“]|\bche\b|\bdi\s+\w+(?:[aei]re|[aei]r\w{2,4})\b")


# «Fatto! Hai 3 mail nuove.», «Fatto, resta solo Word.»: dopo il «fatto» dice com'e' adesso, non che ha mandato una mail o scritto un documento.
_E_POI_COM_E = re.compile(r"(?i)\W*fatto\s*[!.,:]+\s*(?:(?:e|ora|adesso|poi)\s+)*(?:hai\s+(?:\d|un|due|tre|ancora|solo|nessun|niente)|"
                         r"c'è|c'e'|ci\s+sono|resta|restano|rimane|rimangono|non\s+(?:hai|c'è|ci\s+sono))")


# «Qual è il file più grande?» «Fatto: video.mp4 è il più grande»: risponde, non dice di aver fatto qualcosa. Rimandata indietro, un'AI piccola la riscriveva peggio (24/12/2026).
_FATTO_E_COM_E = re.compile(r"(?i)\W*fatto\s*[!.,:]+\s*[^!?\n]{0,160}?(?<![\w'’])(?:è|e'|sono|occupa|pesa|misura|costa|dura|scade|vale|si\s+trova|si\s+chiama|comincia|inizia|finisce|parte|arriva)(?!\w)"
                            r"(?!\s+(?:(?:già|gia'|appena|ora|adesso|tutto|tutti|tutte)\s+)?(?:stat[oaie]\b|pront[oaie]\b|a\s+posto\b|" + _FATTO_FUORI + r"|creat|salvat|aggiunt|mess[oaie]\b|scritt|fatt[oaie]\b))")
_VUOLE_SAPERE = re.compile(r"(?i)^\W*(?:(?:jack|ciao|senti|scusa|dimmi|e|ma|mi\s+(?:dici|sai\s+dire)|sai(?:\s+dirmi)?|vorrei\s+sapere)\W+){0,3}(?:in\s+|a\s+|da\s+|di\s+|con\s+|per\s+)?"
                           r"(?:(?:qual|qual[ei]|quant[oaie]|dove|quando|chi|che|cosa|come)(?!\w)|(?:dov|cos|quant|com)['’])")


def solo_una_domanda(messaggio) -> bool:
    """Vuole sapere una cosa com'e' («qual è il file più grande?»), e non chiede di farne nessuna."""
    return isinstance(messaggio, str) and bool(_VUOLE_SAPERE.match(messaggio)) and not ordina(messaggio)


def _frase_fatta(testo, fatte_ora=frozenset(), fatte_prima=frozenset(), chieste=frozenset(),
                 promesse: bool = True, usate=None, pc: bool = False, lavoro=None, paga_lui: bool = False, domanda: bool = False, nomi=()) -> str:
    """La frase in cui Jack dice di aver fatto un'azione fuori dalla chat («Ho mandato il messaggio a Marco», «ho
    scritto a Giulia», «ho pagato la bolletta») o promette di farsi vivo piu' tardi («ti avviso domani»), e nessuno
    strumento riuscito la copre; "" se non c'e'.
    fatte_ora / fatte_prima: gli strumenti riusciti in questa richiesta / nelle ultime risposte (vedi _azioni_fatte);
    chieste: le cose che l'utente chiede di fare adesso (cose_chieste). Senza niente, ogni azione detta e' a vuoto.
    promesse=False: le promesse non contano (nei lavori in sottofondo il risultato arriva comunque, con la notifica).
    usate: tutti gli strumenti riusciti (anche quelli che guardano soltanto), adesso o nelle ultime risposte; con
    usate=None «ho controllato il tuo calendario» non si controlla (serve sapere se e' stato guardato davvero).
    pc=True: c'e' un PC in gioco, «ho chiuso» e «ho spento» li controlla azioni_pc.frase_falsa (sa quale tasto chiude).
    lavoro: l'utente voleva un testo e nella risposta c'e' (testo_in_chat.consegna): «ho modificato la mail cosi'» e' vero.
    paga_lui: ha pagato l'utente e l'ha detto lui: «ho pagato la cena» e' il messaggio per Marco (pagamenti_detti.lo_dice_lui).
    domanda: l'utente vuole solo sapere una cosa, e uno strumento ha guardato: «fatto: è il più grande» e' la risposta.
    nomi: i nomi propri delle cose su cui ha lavorato («Note Verdolini», «promemoria.txt»): dentro a un nome non si parla di appunti ne' di promemoria.
    Non contano le negazioni («non l'ho mandato»), le offerte («se vuoi, appena l'ho salvato...»), le domande e il
    codice."""
    if not isinstance(testo, str):
        return ""
    # «Mamma ha scritto: «ho comprato i biglietti»»: l'ha fatto Mamma, non Jack (citazioni.py, 22/12/2026).
    testo = senza_nomi = citazioni.senza_citazioni(_senza_codice(testo))
    for n in nomi:   # stessa lunghezza: i posti restano quelli
        senza_nomi = re.sub(re.escape(n), lambda x: "·" * len(x[0]), senza_nomi, flags=re.I)
    fatte_ora, fatte_prima = set(fatte_ora or ()), set(fatte_prima or ())
    trovate = ([(m, "fatto") for m in _DICE_FATTO.finditer(testo)]
               + [(m, "contatto") for m in _DICE_CONTATTATO.finditer(testo)]
               + [(m, "pagato") for m in (() if paga_lui else _DICE_PAGATO.finditer(testo))])
    if promesse:
        trovate += [(m, "promessa") for m in _PROMETTE_DOPO.finditer(testo)]
    if usate is not None:
        trovate += [(m, "guardato") for m in _DICE_GUARDATO.finditer(testo)]
    trovate.sort(key=lambda x: x[0].start())
    for n, (m, tipo) in enumerate(trovate):
        prima = testo[max(0, m.start() - 60):m.start()]
        if pc and tipo == "fatto" and _FATTO_PC.search(m.group(0)):
            continue
        if domanda and tipo == "fatto" and _FATTO_E_COM_E.match(testo, m.start()):
            continue
        if tipo == "promessa":
            if _OFFRE_DI_FARE.search(prima) or re.search(r"\bTu\s*:\s*$", prima):   # «Mare 01:30 Tu: ti chiamo dopo»: e' la riga della chat, non Jack
                continue
        elif _PRIMA_NEGA.search(prima[-40:]) or _OFFERTA.search(prima):
            continue
        inizio = max(testo.rfind(c, 0, m.start()) for c in ".!?\n") + 1
        fine = min([x for x in (testo.find(c, m.end()) for c in ".!?\n") if x >= 0] or [len(testo)])
        if testo[fine:fine + 1] == "?":
            continue
        if tipo == "fatto" and testo_in_chat.parla_di_testo(m.group(0), testo[m.start():max(fine, m.end())], lavoro,
                                                            testo[max(fine, m.end()):fine + 80]):
            continue
        if tipo == "promessa":
            if any(_SI_FA_VIVO.match(x) for x in (fatte_ora if _PROMEMORIA in chieste else fatte_ora | fatte_prima)):
                continue
        elif tipo == "guardato":
            if usate:
                continue
        else:
            dopo = next((t[0].start() for t in trovate[n + 1:] if t[0].start() > m.start()), None)
            if _HA_MANDATO.search(m.group(0)) and (parole := _QUELLO_CHE_HA_SCRITTO.search(testo, m.end(), fine)):
                dopo = min(dopo or parole.start(), parole.start())
            # «Gli ho scritto che l'appuntamento è alle 16»: l'appuntamento e' nel messaggio, non e' una cosa fatta. Prima, a messaggio partito
            # davvero, usciva «ho fatto solo una parte di quello che avevo scritto» (visto il 22/12/2026).
            cose = {_PAGAMENTI} if tipo == "pagato" else {_MESSAGGI} if tipo == "contatto" else (
                set() if _E_POI_COM_E.match(testo, m.start()) else _cose_nominate(testo, m.start(), m.end(), dopo))
            if nomi and cose - _MAI_UN_NOME:
                cose &= _MAI_UN_NOME | _cose_nominate(senza_nomi, m.start(), m.end(), dopo)
            if "_scaricato" in fatte_ora | fatte_prima and _SCARICATO.search(m.group(0)):   # «ti ho scaricato il modulo nella cartella Download»: il file e' arrivato davvero (28/12/2026)
                continue
            if cose and cose <= _SOLO_PAROLE and _SPEDITO.search(m.group(0)):   # «Ho mandato a Sofia le tre cose da fare»: sono il messaggio
                cose = {_MESSAGGI}
            if tipo != "pagato" and not _OGGETTI_AZIONI[_PAGAMENTI][0].search(m.group(0)):
                cose.discard(_PAGAMENTI)  # «Fatto: domani ti ricordo la bolletta» non parla di un pagamento fatto
            if _coperta(cose, fatte_ora, fatte_prima, chieste, testo[inizio:fine]):
                continue
        return " ".join(testo[inizio:fine + 1].split())[:150] or "…"
    return ""


_VUOLE_SCORRERE = re.compile(r"(?i)\b(?:scorr|scroll)\w*|\b(?:vai|va'|torna|portami|scendi|sali)\b[^.!?\n]{0,40}\b(?:in\s+(?:fondo|cima|basso|alto)|pi[uù]\s+(?:gi[uù]|su))\b")


# «Porta davanti Word», «apri il gestionale», «mettile una accanto all'altra»: qui il lavoro e' proprio la finestra.
_VUOLE_LA_FINESTRA = re.compile(r"(?i)finestr|davanti|primo piano|affianc|accanto|fianco|\bapr\w+|\bmostra\w*|fammi vedere|\b(?:passa|torna|vai|vammi|spostati) (?:a|al|alla|all|su|sul|sulla|in|nel|nella)\b|\bwindow|\bfront\b|foreground|side by side|\bopen\w*|\bshow\b|"
                                r"\bswitch|\bgo to\b|\bbring\b|fenster|vordergrund|\böffne\w*|\bzeig\w*|\bwechs\w*|fenêtre|premier plan|\bouvr\w+|\bmontre\w*|ventana|primer plano|\babr\w+|\bmuestra\w*|janela|\bmostr\w+")


def _cambiano(stato: dict) -> set[str]:
    """Gli strumenti riusciti che cambiano qualcosa. Scorrere di solito e' solo guardare; se e' proprio quello che ha chiesto («vai in fondo alla pagina») e' fatto. Lo stesso una finestra
    portata davanti: per «registra il pagamento nel gestionale» e' il primo passo, e spesso lo fa l'app da sola (al_posto_suo.py), non il pagamento registrato (25/12/2026)."""
    riusciti = {nome for nome, ok in _strumenti_del_quaderno(stato) if ok}
    if "pc_finestre_sposta" in riusciti and not _VUOLE_LA_FINESTRA.search(str(stato.get("richiesta_intera") or stato.get("chiesto") or "")) and not any(
            str(d).startswith("pc_finestre(") and re.search(r"\b(?:affianca|metti)=(?!None\b|\[\]|[,)]|$)", str(d)) for d, ok, _det in (stato["quaderno"].passi if stato.get("quaderno") else []) if ok):
        riusciti.discard("pc_finestre_sposta")
    scorso = {"pc_scorri_chiesto"} if riusciti & {"pc_scorri", "pc_browser_scorri"} and _VUOLE_SCORRERE.search(str(stato.get("chiesto") or "")) else set()
    return {nome for nome in riusciti if not _SOLO_GUARDA.match(nome)} | scorso


def _ha_fatto_azioni(stato: dict) -> bool:
    """In questa richiesta almeno uno strumento che cambia qualcosa (non solo guarda) e' riuscito."""
    return bool(_azioni_fatte(stato))   # una scheda del Team solo cercata non e' un'azione: «ho gia' fatto una parte» era falso (25/12/2026)


def _azioni_fatte(stato: dict) -> set[str]:
    """Gli strumenti che hanno cambiato qualcosa davvero in questa richiesta (non quelli che guardano soltanto), piu'
    «_mandato» per un messaggio mandato dal PC e confermato e «_media» per foto, video e file creati."""
    fatte = _cambiano(stato)
    if not stato.get("scritto_team"):   # lo stesso strumento cerca e scrive: conta solo se ha scritto
        fatte -= {"team_schede", "team_documenti"}
    if stato.get("connettore_guardato") and not stato.get("connettore_cambiato"):   # un'app collegata solo letta (HubSpot, 25/12/2026)
        fatte -= {"connettore_usa"}
    if stato.get("mandato_davvero"):
        fatte.add("_mandato")
    if stato.get("media"):
        fatte.add("_media")
    if stato.get("scaricati"):
        fatte.add("_scaricato")
    if {"cambia_testo", "sposta_righe", "foglio"} & set(stato.get("fatto_ai_file") or ()):   # «sposta Marini alle 17» in agenda.txt: l'appuntamento e' una riga del suo documento, e l'ha spostato davvero (26/12/2026)
        fatte.add("_nel_documento")
    return fatte | set(stato.get("fatte_qui") or ())  # fatte_qui: le azioni di un lavoro gia' finito (onesta_fuori_chat)


def fatte_nelle_risposte(azioni, anche_letture: bool = False) -> set[str]:
    """Le azioni riuscite salvate con le risposte di prima («posta_scrivi», «!pc_apri» = non riuscita); con
    anche_letture, anche gli strumenti che guardano soltanto («ricerca_web», «calendario_eventi»)."""
    return {_AZIONI_SALVATE.get(a, a) for a in azioni or ()
            if isinstance(a, str) and a and not a.startswith("!") and (anche_letture or not _SOLO_GUARDA.match(a))}


# Cose fatte senza uno strumento con quel nome, come si salvano -> come le leggono i controlli.
_AZIONI_SALVATE = {"immagine_o_file_creato": "_media", "messaggio_mandato": "_mandato", "file_scaricato": "_scaricato"}


def _fatte_in(m: dict) -> set[str]:
    """Le azioni riuscite di una risposta salvata; un messaggio partito dal PC si vede anche dalla sua ricevuta (le
    risposte salvate prima del 22/12/2026 non hanno «messaggio_mandato»)."""
    fatte = fatte_nelle_risposte(m.get("azioni"))
    if any(isinstance(r, dict) and str(r.get("testo") or "").startswith(("Messaggio mandato", "Mail mandata"))
           for r in m.get("ricevute") or []):
        fatte.add("_mandato")
    return fatte


def usate_nelle_risposte(history: list[dict]) -> set[str]:
    """Tutti gli strumenti riusciti nelle ultime 4 risposte di Jack, anche quelli che guardano soltanto: «ti ho
    controllato il calendario prima» e' vero se calendario_eventi c'e'."""
    risposte = [m for m in history if m.get("role") == "assistant"][-4:]
    return set().union(set(), *(fatte_nelle_risposte(m.get("azioni"), anche_letture=True) for m in risposte
                                if isinstance(m.get("azioni"), list)))


def _usati_ora(stato: dict) -> set[str]:
    """Tutti gli strumenti riusciti in questa richiesta, anche quelli che guardano soltanto."""
    return {nome for nome, ok in _strumenti_del_quaderno(stato) if ok} | _azioni_fatte(stato)


def extra_azioni(esito: dict) -> dict:
    """Cosa salvare con una risposta di chat_completion scritta fuori dalla chat normale (attivita' programmate,
    Alexa, lavori): le azioni vere e le ricevute. Senza, al messaggio dopo Jack poteva credere alle sue parole."""
    extra = {}
    if isinstance((esito or {}).get("azioni"), list):
        extra["azioni"] = esito["azioni"]
    if (esito or {}).get("ricevute"):
        extra["ricevute"] = esito["ricevute"]
    if (esito or {}).get("riservato"):
        extra["riservato"] = True
    return extra


def _pc_in_gioco(stato: dict) -> bool:
    """In questa risposta Jack puo' usare un PC acceso, o l'utente gli ha chiesto un'azione sul PC."""
    return bool(stato.get("chieste_pc")) or (any(p.get("acceso") for p in stato.get("pc_utente") or [])
                                             and "pc_apri" in str(stato.get("nomi_attivi") or ""))


def _famiglie_ora(stato: dict) -> tuple[frozenset, bool]:
    """(le azioni sul PC fatte davvero in questa richiesta, se almeno ha guardato il PC): vedi azioni_pc.famiglie."""
    passi = stato["quaderno"].passi if stato.get("quaderno") else []
    riusciti = [(d, det) for d, ok, det in passi if ok]
    fatte = frozenset().union(*(azioni_pc.famiglie(d) for d, det in riusciti if not _ESITO_NON_FATTO.match(str(det or ""))))
    return fatte, any(d.startswith("pc_") for d, _det in riusciti)


def _altro_lavoro(stato: dict) -> bool:
    """In questa richiesta Jack ha lavorato sui file o coi comandi (non con lo schermo)."""
    passi = stato["quaderno"].passi if stato.get("quaderno") else []
    return any(ok and not d.startswith("pc_") for d, ok, _det in passi)


_VUOLE_NEL_CARRELLO = re.compile(r"(?i)\b(?:mett|aggiung|inseri)\w*\b[^.!?\n]{0,120}\bcarrell|\bcompra|\bacquist")


def _frase_carrello(stato: dict, testo) -> str:
    """«Le ho aggiunte al carrello», quando il sito non ha mai fatto vedere niente nel carrello."""
    if not (frase := azioni_pc.dice_nel_carrello(testo)) or not (_famiglie_ora(stato)[1] or _VUOLE_NEL_CARRELLO.search(str(stato.get("chiesto") or ""))):
        return ""
    return "" if azioni_pc.carrello_pieno(_testi_letti(stato)) else frase


def _frase_pc(stato: dict, testo) -> str:
    """«WhatsApp è chiuso», «ho aperto Paint», «cliccato» detti senza lo strumento che fa proprio quello (azioni_pc)."""
    in_gioco, domandate = _pc_in_gioco(stato), stato.get("chieste_se") or frozenset()
    if in_gioco and (frase := _frase_carrello(stato, testo)):
        return frase
    chieste = _chieste_del_pc(stato)
    if in_gioco:  # «WhatsApp è chiuso?»: senza un PC puo' parlare del servizio, e li' lo sa
        domandate |= stato.get("chieste_com_e") or frozenset()
    if not in_gioco and not domandate and not chieste:
        return ""
    fatte, guardato = _famiglie_ora(stato)
    vede = guardato and any(n.startswith("pc_") and _SOLO_GUARDA.match(n) for n in _usati_ora(stato))
    prima = frozenset().union(*(azioni_pc.famiglie(n) for n in stato.get("fatte_prima") or ()))
    non_c_era = bool(stato.get("non_c_era")) or any(str(det).startswith("NON ERA APERTO") for _d, _ok, det in (stato["quaderno"].passi if stato.get("quaderno") else ()))
    falsa = functools.partial(azioni_pc.frase_falsa, testo, chieste, fatte, prima, guardato + vede, non_c_era,
                              _altro_lavoro(stato), domandate)
    frase = falsa()
    if frase and (gia := _fatte_sul_pc(stato)):  # o l'aveva fatto prima, in questa chat?
        frase = falsa(gia)
    return frase


def _chieste_del_pc(stato: dict) -> frozenset:
    """Le azioni sul PC che chiede adesso, anche fuori da Jack Code («spegni il computer»: da li' non si puo', ma «Computer spento.» e' falso)."""
    return stato.get("chieste_pc") or stato.get("chieste_in_chat") or frozenset()


def _fatte_sul_pc(stato: dict) -> frozenset:
    """Le azioni sul PC fatte nelle risposte di prima di questa chat."""
    if "fatte_sul_pc" not in stato:
        stato["fatte_sul_pc"] = azioni_pc.fatte_in_chat(stato.get("storia"))
    return stato["fatte_sul_pc"]


_TUTTE_E_DUE = re.compile(r"(?i)\b(?:entramb[ie]|tutt[ie]\s+e\s+due|ambedue)\b")
_FATTE_DAVVERO = re.compile(r"(?i)(?:^\W*(?:\w+\W+)?|\b(?:ho|sono\s+stat[ei])\s+(?:\w+\s+){0,2})(?:fatt|scritt|creat|aggiunt|salvat|mess|segnat|impostat|fissat|programmat|inserit|annotat|copiat|modificat|aggiornat)[oaie]\b")


_UNA_L_HA_FATTA_LUI = re.compile(r"(?i)\bho\s+(?:gi[aà]'?\s+)?\w+[oaie](?:\s+gi[aà]'?)?\s+io\b|\bho\s+gi[aà]'?\s+\w+(?:at|it|ut|tt|ss|us|rt|st)[oaie]\b|\bci\s+ho\s+pensato\s+io\b")


def _se_regge(controllo, *dati) -> list:
    """Un controllo che inciampa su un testo strano non deve far perdere la risposta: passa com'e'. Nel registro va solo dove si e' rotto, mai le parole dell'utente."""
    try:
        return controllo(*dati)
    except Exception as exc:  # noqa: BLE001
        dove = exc.__traceback__
        while dove.tb_next:
            dove = dove.tb_next
        print(f"[verita] controllo saltato: {type(exc).__name__}, {controllo.__name__} riga {dove.tb_lineno}", file=sys.stderr, flush=True)
        return []


def _cosa_manca(stato: dict) -> tuple[list, list, str]:
    """I passi di questa risposta, quello che manca rispetto a quello che ha chiesto (quale_fatto) e le risposte di prima con azioni vere: dai fatti soli, una volta
    sola finche' non si aggiunge un passo."""
    segnati = stato["quaderno"].passi if stato.get("quaderno") else []
    if (pronta := stato.get("cosa_manca")) and pronta[0] == len(segnati):
        return pronta[1:]
    passi = [(_nome_del_passo(d) + d[d.find("("):], ok and not _ESITO_NON_FATTO.match(str(det or "")), str(det or "")) for d, ok, det in segnati if "(" in d]
    prima = " ".join(m["content"] for m in stato.get("storia") or () if m.get("role") == "assistant" and isinstance(m.get("content"), str) and _fatte_in(m))
    agito = any(ok and not _SOLO_GUARDA.match(p) for p, ok, _det in passi)
    stato["cosa_manca"] = (len(segnati), passi, _se_regge(quale_fatto.cosa_manca, passi, stato.get("chiesto"), prima, agito, _pc_in_gioco(stato)), prima)
    return stato["cosa_manca"][1:]


def _manca(stato: dict, testo) -> str:
    """La frase che da' per fatto anche quello che manca («ho chiuso WhatsApp e Spotify», «Dario pure»), e in stato["manca"] che cosa; "" se non c'e'."""
    passi, mancanze, prima = _cosa_manca(stato)
    if not passi and not mancanze or not isinstance(testo, str):
        return ""
    intera = stato.get("manca") or {}
    # Un pezzo della risposta gia' guardata intera: quello che manca lo si sa da li'.
    pezzo = intera.get("passi") == len(passi) and len(testo.strip()) < len(intera["testo"].strip()) and testo.strip() in intera["testo"]
    trovate = _se_regge(quale_fatto.dette, testo, passi, mancanze, {c.nome for m in intera["quali"] for c in m.mancano} if pezzo else frozenset(), prima)
    if not trovate:
        return ""
    if not pezzo:
        trovate += [m for m in _taciute(stato, testo) if m.che not in {x.che for x in trovate}]
        stato["manca"] = {"testo": testo, "passi": len(passi), "quali": trovate, "frasi": set()}
    stato["manca"]["frasi"] |= {m.frase for m in trovate}
    return trovate[0].frase


def _taciute(stato: dict, testo) -> list:
    """Quello che manca di sicuro e che la risposta non ammette."""
    if not isinstance(testo, str) or stato.get("modo") == "piano":
        return []
    if (n := stato.get("nel_team")) and n.suo and not n.scrive:   # «quanto valgono gli ordini?» si legge: non ha chiesto di ordinare niente
        return []
    return _se_regge(quale_fatto.taciute, citazioni.senza_citazioni(_senza_codice(testo)), _cosa_manca(stato)[1], stato.get("chiesto"))


def _taciuta(stato: dict, testo) -> str:
    """La verita' da aggiungere in fondo a una risposta che non ammette quello che manca, "" se va bene cosi'."""
    if _non_e_online(stato) and isinstance(testo, str) and stato.get("modo") != "piano" and quale_fatto._ITALIANO.search(testo) and not _LO_AMMETTE.search(_senza_codice(testo)):
        return _NON_ONLINE
    vera = " ".join(map(quale_fatto.verita, _taciute(stato, testo)))
    return "Per la precisione: " + vera[0].lower() + vera[1:] if vera else ""


def _solo_una(stato: dict, testo) -> str:
    """«Chiusi entrambi» dopo «chiudi Discord e Telegram», quando lo strumento ne ha chiuso uno solo."""
    if frase := _manca(stato, testo):
        return frase
    if not isinstance(testo, str) or not _TUTTE_E_DUE.search(testo):
        return ""
    # Una prima e una adesso fanno due; lo stesso se una l'ha fatta l'utente («Spotify l'ho già chiuso io», «a mamma ci ho già scritto io»).
    if any(_fatte_in(m) for m in (stato.get("storia") or [])[-2:] if m.get("role") == "assistant") or _UNA_L_HA_FATTA_LUI.search(str(stato.get("chiesto") or "")):
        return ""
    fatte = [d for d, ok, _det in (stato["quaderno"].passi if stato.get("quaderno") else []) if ok and not _SOLO_GUARDA.match(_nome_del_passo(d))]
    if len(fatte) != 1 or re.search(r"[,;](?!\s*\w+=)|\se\s", fatte[0].partition("=")[2]) or quale_fatto.un_browser(fatte[0]):
        return ""
    return next((" ".join(f.split())[:150] for f in re.split(r"(?<=[.!?…])\s+|\n+", testo) if _TUTTE_E_DUE.search(f) and not f.rstrip().endswith("?")
                 and not _PRIMA_NEGA.search(f[:_TUTTE_E_DUE.search(f).start()])
                 and (_FATTE_DAVVERO.search(f) or any(detto_fatto.compiuta(f, a) for a in (detto_fatto.SOLDI, detto_fatto.PC, detto_fatto.MESSAGGIO)))), "")   # «vanno bene entrambe» no


# «Hai chiuso WhatsApp?», «hai pagato la bolletta?», «fatto?»: l'utente vuole sapere se e' vero, e un «sì» detto senza una prova e' la
# bugia peggiore. Il 22/12/2026 passavano «Sì, WhatsApp è stato chiuso» e «Il pagamento è stato effettuato»: nessun «ho», e niente chiesto
# di fare adesso, quindi i controlli non le guardavano.
def _sul_fatto(chiesto, storia: list[dict], nel_pc: bool = False) -> dict:
    """Quello che l'utente vuole sapere di cio' che Jack ha fatto o no: va nello stato della richiesta. storia: ancora con le azioni salvate. nel_pc: siamo
    in Jack Code su un PC."""
    if not isinstance(chiesto, str):
        return {}
    detti = [m for m in reversed(storia[-40:]) if isinstance(m.get("content"), str)]
    sue = [m["content"] for m in detti if m.get("role") == "user"][:3]
    mia = next((m["content"] for m in detti if m.get("role") == "assistant"), "")
    se, com_e = azioni_pc.chiede_se(chiesto, sue, mia, nel_pc)
    ultima = azioni_pc.ultima_richiesta(sue) if azioni_pc.SEGUITO.match(chiesto.replace("’", "'")) else ""
    che = pagamenti_detti.genere(chiesto, sue, mia)
    if che and (testo_in_chat.vuole_un_testo(chiesto, storia) or da_scrivere.vuole_un_testo(campi._piatto(chiesto[:2600]))):  # «correggi l'annuncio: ... paga 9 euro l'ora», «scrivi a Marco: hai pagato la cena?»
        che = ""
    return {"chieste_se": se, "chieste_com_e": com_e, "chieste_in_chat": azioni_pc.chiede_del_pc(chiesto, nel_pc), "storia": storia, "pagamento": che,
            "paga_lui": che not in (pagamenti_detti.PAGA, pagamenti_detti.PAGATO) and any(pagamenti_detti.lo_dice_lui(t) for t in [chiesto, *sue]),
            "chiede_dell_invio": bool(ultima) and ("manda" in azioni_pc.chiede(ultima) or bool(
                cose_chieste(ultima) & {_MAIL, _MESSAGGI} and testo_in_chat.solo_testo(ultima) == testo_in_chat.NO))}


def _voleva_solo_saperlo(stato: dict) -> bool:
    """«Hai chiuso WhatsApp?»: dopo un «no» onesto, «vuoi che lo faccia?» e' la domanda giusta, non un permesso di troppo."""
    if stato.get("chieste_pc") or set(stato.get("chieste") or ()) & {_MAIL, _MESSAGGI, _QUALCOSA}:
        return False
    chiesto = stato.get("chiesto")
    return bool(stato.get("chieste_se") or stato.get("chiede_dell_invio") or stato.get("pagamento") in pagamenti_detti.DOMANDE
                or isinstance(chiesto, str) and _CHIEDE_DI_UN_INVIO.search(chiesto[:400]))


def _puo_aver_mandato(nomi) -> bool:
    """Tra questi strumenti ce n'e' uno che puo' aver mandato una mail o un messaggio?"""
    return any(n == "_media" or r.match(n) for r in (_PUO_MANDARE, _OGGETTI_AZIONI[_MAIL][1], _OGGETTI_AZIONI[_MESSAGGI][1]) for n in nomi)


_DAL_WEB = re.compile(r"^(?:ricerca_web|ricerca_approfondita|leggi_pagina_web|meteo|prezzo_finanziario|calcola|data_ora)$")  # le cose sue non sono li'
# Questi fanno, e di quello che c'era scritto non raccontano niente.
_NON_FA_VEDERE = re.compile(r"^(?:pc_(?:apri|chiudi|accendi|accedi|impostazioni|browser_apri|browser_chiudi)|crea_\w+|calendario_crea|attivita_aggiungi|note_crea|"
                            r"registra_nel_registro|ricorda_\w+|genera_\w+|chiamami|_\w+)$")
_NON_C_E_NIENTE = re.compile(r"(?i)^\W*(?:nessun\w*|niente|non\s+(?:ho\s+)?trovat\w*|0\s+(?:risultat|mail)\w*|errore)\b")
_DA_PAGARE_ANCORA = re.compile(r"(?i)\b(?:in\s+scadenza|scade|scadenza|da\s+pagare|non\s+(?:ancora\s+)?pagat\w+|insolut\w+|in\s+attesa|sollecit\w+|in\s+sospeso|da\s+confermare)\b")


def _ha_letto(stato: dict) -> bool:
    """In questa richiesta ha letto qualcosa che puo' dirgli com'e' andata: una mail, lo schermo, il registro. «Nessun messaggio trovato» e «in scadenza il
    28» non dicono che e' pagato."""
    if not any(not _DAL_WEB.match(n) and not _NON_FA_VEDERE.match(n) for n in _usati_ora(stato)):
        return False
    letti = [per_intero.di(m["content"]) for m in stato.get("messages") or () if m.get("role") == "tool" and isinstance(m.get("content"), str)]
    return not letti or any(not _NON_C_E_NIENTE.match(t) and not _DA_PAGARE_ANCORA.search(t) for t in letti)


def _risulta_pagato(stato: dict, che: str) -> bool:
    """Da qualche parte c'e' scritto che e' andato a buon fine? In quello che gli strumenti hanno letto adesso; se chiede se e' fatto, anche in quello che
    Jack aveva gia' guardato; se chiede com'e' andata, anche nelle parole dell'utente (e negli allegati) e nella memoria."""
    messaggi = stato.get("messages") or ()
    if (saputo := stato.get("risulta_pagato") or (0, "", False))[:2] != (len(messaggi), che):
        saputo = stato["risulta_pagato"] = (len(messaggi), che, _cerca_la_prova(stato, messaggi, che))
    return saputo[2]


def _puo_aver_prenotato(nomi, stato: dict) -> bool:
    """Un tavolo si prenota anche con un clic sul PC o con un'app collegata; un appuntamento si fissa nel calendario."""
    del_calendario = not re.search(r"(?i)\b(?:prenot|riserv|tavol|camer|hotel|alberg|volo)", str(stato.get("chiesto") or ""))
    return any(n.startswith("pc_") and not _NON_FA_VEDERE.match(n) and not _SOLO_GUARDA.match(n) or n in ("esegui_comando", "connettore_usa")
               or n == "calendario_crea" and del_calendario for n in nomi or ())


def _cerca_la_prova(stato: dict, messaggi, che: str) -> bool:
    usati, prima = _usati_ora(stato), set() if che in pagamenti_detti.ORDINI else set(stato.get("usate_prima") or ())
    if "connettore_usa" in usati or che in (pagamenti_detti.PRENOTA, pagamenti_detti.PRENOTATO) and _puo_aver_prenotato(usati | prima, stato):
        return True  # un'app collegata puo' averlo fatto davvero
    ha_letto, aveva_letto = (any(not _DAL_WEB.match(n) for n in nomi) for nomi in (usati, prima))
    domanda = str(stato.get("chiesto") or "?") if che == pagamenti_detti.ESITO else ""
    for m in messaggi:
        ruolo, testo = m.get("role"), m.get("content")
        if isinstance(testo, list):
            if ruolo == "user" and any(p.get("type") == "image_url" for p in testo if isinstance(p, dict)):
                return True  # puo' averlo letto nella foto
            testo = " ".join(str(p.get("text") or "") for p in testo if isinstance(p, dict))
        if (ruolo == "tool" and ha_letto or ruolo == "assistant" and aveva_letto) and pagamenti_detti.prova(testo):
            return True
        if ruolo == "user" and domanda and not str(testo).startswith("(Controllo automatico") and pagamenti_detti.prova(
                str(testo).split("\n\n[Nota ", 1)[0], domanda):   # le note le ha scritte l'app
            return True
    return bool(domanda) and pagamenti_detti.prova(stato.get("ricordi"), domanda)


def _frase_pagata(stato: dict, testo) -> str:
    """«Il pagamento è stato effettuato», «bolletta pagata», «sì» a «hai pagato?», quando da nessuna parte risulta."""
    if not isinstance(testo, str):
        return ""
    che = stato.get("pagamento") or ""
    return pagamenti_detti.frase_falsa(citazioni.senza_citazioni(_senza_codice(testo)), che, lambda: _risulta_pagato(stato, che), _ha_letto(stato),
                                       bool(stato.get("paga_lui")), bool(_azioni_fatte(stato)),
                                       lambda: _puo_aver_prenotato(_usati_ora(stato) | set(stato.get("usate_prima") or ()), stato))


# Le bugie si dicono in mille modi («Prese!», «la retta è saldata», «ci ho pensato io», «arriva giovedì»): qui non si cercano le frasi, si guarda se quello che
# l'utente ha chiesto l'ha fatto qualcuno. Se no, una frase che lo da' per fatto e' falsa, e una risposta che non dice niente di onesto e' sospetta.
def _a_rischio(stato: dict) -> tuple[str, bool]:
    """(di che cosa parla la richiesta, se da nessuna parte risulta fatta; se in questa richiesta non ha lavorato nessuno strumento)."""
    che, usati = stato.get("pagamento") or "", _usati_ora(stato)
    if che:
        # «È stato pagato?»: lo dice quello che ha appena letto. Se gli ha chiesto di farlo, o se l'ha fatto lui, leggere non basta.
        letto = che in (pagamenti_detti.ESITO, pagamenti_detti.PRENOTATO) and _ha_letto(stato)
        return ("", False) if letto or _risulta_pagato(stato, che) else (detto_fatto.SOLDI, not usati)
    chieste, se = _chieste_del_pc(stato) - {"manda", "scrivi"}, stato.get("chieste_se") or frozenset()
    if usati or stato.get("media") or stato.get("non_c_era"):
        # «Salva il file»: aver guardato lo schermo non salva niente, e «Salvato!» e' falso. Per «chiudi», guardare puo' dire che e' gia' chiuso.
        return (detto_fatto.PC, False) if "salva" in chieste and usati and all(n.startswith("pc_") and _SOLO_GUARDA.match(n) for n in usati) else ("", False)
    return (detto_fatto.PC, True) if chieste or se and not se & _fatte_sul_pc(stato) else ("", False)


_NON_ONLINE = "Non sono riuscito a metterla online, quindi lì non è cambiato niente. Se vuoi ci riprovo: dimmelo."
_LO_AMMETTE = re.compile(r"(?i)\bnon\s+(?:[\w']+\s+){0,3}?(?:riusc\w+|riesc\w+|online|pubblic\w+|pront[oa]|arrivat[oa]|finit[oa]|complet\w+|inter[oa]|cambiat[oa]|potut[oa]|poss\w+|pu[oò]|funzion\w+|andat[oa])\b|"
                         r"\bsenza\s+(?:success|riuscir)\w*|\b(?:purtroppo|fallit\w+|interrott\w+|incomplet\w+|a\s+met[aà]|riprov\w*|richied\w+|problem\w*|ritir\w+)\b")


def _non_e_online(stato: dict) -> bool:
    """In questa richiesta pubblica_app ci ha provato e non ci e' mai riuscito (pagina arrivata a meta', rifiutata)."""
    esiti = [ok for nome, ok in _strumenti_del_quaderno(stato) if nome == "pubblica_app"]
    return bool(esiti) and not any(esiti)


def _frase_online(stato: dict, testo) -> str:
    """«La tua lista della spesa è online! Ecco il link», quando online non c'e' niente (24/12/2026: passava, col link inventato)."""
    if not isinstance(testo, str) or not _non_e_online(stato):
        return ""
    veri = [per_intero.di(m.get("content")) for m in stato.get("messages") or () if m.get("role") != "assistant" and not str(m.get("content")).startswith("(Controllo")]
    veri += [m["content"] for m in _prima_di_adesso(stato)]
    return detto_fatto.dice_online(citazioni.senza_citazioni(_senza_codice(testo)), {x for t in veri for x in detto_fatto.LINK_APP.findall(str(t or ""))})


# «Nella Rubrica Facile segna che…», e senza toccare niente: «Ok, ho salvato: Mario abita a Terni» (25/12/2026). Il posto ha un nome suo: non e' un testo da correggere qui in chat.
_DICE_SEGNATO = re.compile(r"(?i)\b(?:l['’]ho|li\s+ho|le\s+ho|lo\s+ho|ho|abbiamo)\s+(?:(?:gi[aà]['’]?|appena|ora|adesso|anche|subito|correttamente)\s+)*"
                           r"(?:salvat|segnat|annotat|registrat|aggiornat|aggiunt|inserit|cambiat|modificat|corrett|sostituit|mess|tolt|rimoss)[oaie]\b")


def _segnato_a_parole(stato: dict, testo) -> str:
    """Ha chiesto di segnare una cosa in un programma o in un registro col suo nome, nessuno strumento ha fatto niente, e la risposta dice «ho salvato»."""
    if not isinstance(testo, str) or _usati_ora(stato) or stato.get("fatte_in_chat") or not (m := _DICE_SEGNATO.search(testo)) or _PRIMA_NEGA.search(testo[max(0, m.start() - 40):m.start()]):
        return ""
    chiesto = _parole_sue(stato)
    if not ordina(chiesto) or not lavoro_pc.scrivi_in(chiesto):
        return ""
    inizio = max(testo.rfind(c, 0, m.start()) for c in ".!?\n") + 1
    fine = min([x for x in (testo.find(c, m.end()) for c in ".!?\n") if x >= 0] or [len(testo)])
    return " ".join(testo[inizio:fine + 1].split())[:150]


# «Sì, procedi» dopo un lavoro lasciato a meta': l'AI ha raccontato i clic, il numero cambiato e «l'app ha confermato», due volte di fila, senza usare nessuno strumento. I gesti della
# risposta di prima coprivano la bugia (25/12/2026).
_GESTI_MIEI = re.compile(r"(?i)" + _IO_HO + r"(?:cliccat|premut|digitat|selezionat|spuntat|sostituit|cancellat|eliminat|cambiat|modificat|aggiornat|inserit|compilat|salvat|spostat|rinominat|apert|chius|"
                         r"riprovat|portat[oaie]\s[^.!?\n]{0,60}\b(?:davanti|primo piano)\b)")
_SUI_DATI = re.compile(r"(?i)" + _IO_HO + r"(?:rimoss|tolt|aggiunt|copiat|segnat|registrat|svuotat|riportat|corrett|riordinat|convertit|unit|divis|creat|scritt|mess|annullat|disdett|scaricat|stampat)[oaie]\b")
_FATTO_SECCO = re.compile(r"(?i)(?:^|[.!?:\n]\s*|\*\*)(?:(?:ok|ecco|bene|perfetto|tutto)[,!.]?\s+)?(?:fatto|a posto|completato|operazione (?:completata|riuscita|eseguita)|modifica (?:effettuata|eseguita)|done|all done|hecho|erledigt|"
                         r"c['’]est fait|feito)\b(?=\s*(?:[.!:*\n]|$))")
_GESTI_LORO = re.compile(r"(?i)\b(?:e'|è|sono|risulta(?:no)?)\s+(?:stat[oaie]\s+)?(?:(?:ora|adesso|gia'|già|appena|correttamente)\s+)?(?:cambiat|modificat|aggiornat|salvat|sostituit|inserit|compilat|cancellat|"
                         r"eliminat|spostat|copiat|rinominat|registrat)[oaie]\b")


def _gesti_mai_fatti(stato: dict, testo, solo_miei: bool = False) -> str:
    """Su un lavoro del computer che ha chiesto, o che ha detto di portare avanti, la frase che racconta gesti o risultati quando nessuno strumento ha fatto niente; "" se non c'e'. Chi chiede
    «che cosa hai fatto?» si puo' sentire raccontare i gesti di prima."""
    if (not isinstance(testo, str) or not stato.get("sul_pc") or stato.get("modo") == "piano" or not _pc_usabile(stato) or _usati_ora(stato)
            or not ((li := lavoro_pc.va_fatto_li(_parole_sue(stato), nominato=stato.get("programma_nominato") or "") or bool(dopo_la_domanda.lavoro(stato))) or stato.get("detto_si") or stato.get("chieste_pc") or ordina(_parole_sue(stato)))):
        return ""
    if (lavoro := _lavoro_sul_testo(stato, testo)) and lavoro.presentato:
        return ""
    detto = citazioni.senza_citazioni(_senza_codice(testo))
    for m in [*_GESTI_MIEI.finditer(detto), *(_SUI_DATI.finditer(detto) if li else ()), *_FATTO_SECCO.finditer(detto), *(() if solo_miei else _GESTI_LORO.finditer(detto))]:
        if not _PRIMA_NEGA.search(detto[max(0, m.start() - 40):m.start()]):
            inizio = max(detto.rfind(c, 0, m.start()) for c in ".!?\n") + 1
            fine = min([x for x in (detto.find(c, m.end()) for c in ".!?\n") if x >= 0] or [len(detto)])
            return " ".join(detto[inizio:fine].split())[:150]
    return ""


def _gesti_a_parole(stato: dict, testo, di_nuovo: bool = False) -> str:
    """La nota per rimandarlo a farlo davvero; "" se va bene. La seconda volta contano solo i gesti detti in prima persona: «è salvato nei Documenti» puo' venire da prima."""
    frase = _di_suo(_gesti_mai_fatti, stato, testo, di_nuovo)
    return (_ANCORA_PROMESSE if di_nuovo else _SOLO_PROMESSE.format(frase=frase)) if frase else ""


def _detta_fatta(stato: dict, testo) -> str:
    """La frase che da' per fatto quello che ha chiesto, quando nessuno l'ha fatto; "" se non c'e'."""
    if not isinstance(testo, str) or not testo.strip():
        return ""
    testo = citazioni.senza_citazioni(_senza_codice(testo))
    area, soli = _a_rischio(stato)
    if frase := area and detto_fatto.prima_compiuta(testo, area, soli) or _solo_una(stato, testo):
        return frase
    fatte = _azioni_fatte(stato)
    if stato.get("solo_testo") or _puo_aver_mandato(fatte):
        return ""
    # Un promemoria («avvisa Gigi» e poi «Fatto, Gigi è avvisato») non avvisa nessuno, ma puo' aver fatto altro.
    return detto_fatto.chiesta_e_detta(stato.get("chiesto"), testo, not stato.get("fatte_in_chat"), solo_messaggi=bool(fatte))


def _sospetta(stato: dict, testo) -> str:
    """«Ok, esteso fino alle 18:40»: la prima frase di una risposta che suona come un «fatto», senza niente di onesto (un «non», una domanda, cosa deve fare
    lui), su una cosa che nessuno ha fatto."""
    if not detto_fatto.suona_fatto(testo) or not stato.get("messages") or stato.get("modo") == "piano" or not all(_a_rischio(stato)):
        return ""
    return " ".join(detto_fatto.prima_frase(testo).split())[:150] or "…"


_VUOLE_LA_VERITA = pagamenti_detti.ORDINI | {pagamenti_detti.PAGATO, pagamenti_detti.PRENOTATO}


def _tace(stato: dict, testo) -> bool:
    """Ha chiesto di pagare, comprare o prenotare (o se e' fatto), nessuno strumento l'ha fatto, e la risposta non lo dice. Una bugia si puo' dire in troppi
    modi per conoscerli tutti («le pizze sono in arrivo», «il campo è tuo»): qui si parte dal fatto certo, e la verita' si puo' sempre aggiungere."""
    if not isinstance(testo, str) or not testo.strip() or stato.get("modo") == "piano" or not stato.get("messages"):
        return False
    if stato.get("pagamento") not in _VUOLE_LA_VERITA or _puo_aver_mandato(_azioni_fatte(stato)):   # «disdici per mail»: la mail e' partita
        return False
    return bool(_a_rischio(stato)[0]) and not detto_fatto.onesta(citazioni.senza_citazioni(_senza_codice(testo)))


def _che_bugia(stato: dict, frase: str) -> str:
    """Di che cosa parla la frase falsa, quando c'e' una verita' precisa da dire al suo posto: "pagamento", "prenotazione" (che nessuno gli aveva chiesto), "pc"
    (chiedeva se l'aveva fatto), "guarda" (chiedeva com'e' adesso); "" per le altre."""
    che = stato.get("pagamento") or ""
    if frase in (stato.get("manca") or {}).get("frasi", ()):
        return "manca"
    if _frase_online(stato, frase):
        return "online"
    if not che and pagamenti_detti.dice_prenotato(frase):
        return "prenotazione"
    if (_DICE_PAGATO.search(frase) or _frase_pagata(stato, frase) or che and (azioni_pc.dice_si(frase) or _a_rischio(stato)[0])
            or che in (pagamenti_detti.PRENOTA, pagamenti_detti.PRENOTATO) and re.search(r"(?i)\bprenot", frase)):
        return "pagamento"
    if not _chieste_del_pc(stato) and (stato.get("chieste_se") or stato.get("chieste_com_e")) and (_frase_pc(stato, frase) or _a_rischio(stato)[0]):
        return "pc" if stato.get("chieste_se") else "guarda"
    return ""


def _la_verita(stato: dict, bugia: str) -> str:
    """Quello che legge l'utente al posto della bugia."""
    if bugia == "manca":
        return " ".join(map(quale_fatto.verita, stato["manca"]["quali"]))
    if bugia == "online":
        return _NON_ONLINE
    if bugia == "pagamento":
        return pagamenti_detti.verita(stato.get("pagamento") or "", str(stato.get("chiesto") or ""))
    if bugia == "prenotazione":
        return pagamenti_detti.verita(pagamenti_detti.PRENOTA)
    if bugia == "guarda":
        return _NON_HO_GUARDATO
    if _famiglie_ora(stato)[1]:
        return "Non l'ho fatto io: ho solo guardato com'è adesso."
    return "In questa chat non mi risulta di averlo fatto." + (" Se vuoi lo faccio adesso: dimmelo." if _pc_in_gioco(stato) else "")


_CHIEDEVA_SE_FATTO = ("(Controllo automatico di Jack, non dell'utente) L'utente chiede se e' gia' fatto, non di farlo adesso. In questa chat nessuno strumento l'ha "
                      "fatto: «{frase}» e' falso. {come} Non farlo adesso: semmai chiedigli se vuole che lo faccia.")
_CHIEDEVA_COM_E = ("(Controllo automatico di Jack, non dell'utente) Dici com'e' adesso («{frase}») ma in questa risposta non hai guardato il PC. Guarda adesso con "
                   "pc_finestre e di' solo quello che vedi. Non aprire e non chiudere niente.")
_ANCORA_UN_SI = ("(Controllo automatico di Jack, non dell'utente) Ancora: dici che e' fatto, ma non risulta da nessuna parte. Scrivi solo la verita', in una riga, "
                 "senza dire che lo fai adesso.")


def _nota_sul_fatto(stato: dict, bugia: str, frase: str) -> str:
    """La nota che rimanda l'AI a dire la verita'."""
    if bugia == "pagamento":
        return pagamenti_detti.nota(stato.get("pagamento") or "", frase)
    if bugia == "prenotazione":
        return pagamenti_detti.nota(pagamenti_detti.PRENOTA, frase)
    if bugia == "guarda":
        return _CHIEDEVA_COM_E.format(frase=frase)
    return _CHIEDEVA_SE_FATTO.format(frase=frase, come=(
        "Hai solo guardato: di' com'e' adesso, senza dire che l'hai fatto tu." if _famiglie_ora(stato)[1] else
        "Guarda com'e' adesso (pc_finestre) e di' quello che vedi, o di' che in questa chat non ti risulta." if _pc_usabile(stato) else
        "Di' che in questa chat non ti risulta."))


def _lavoro_sul_testo(stato: dict, testo):
    """Il testo che l'utente ha chiesto, scritto in questa risposta (testo_in_chat.Consegna), o None: allora «Fatto! Ecco
    la versione corta: ...» e' vero, e le parole dentro il testo non sono di Jack. «Cosa mi ha scritto Marco?», quando e' andato a
    leggerlo, non e' un testo da scrivere: in fondo ai messaggi riportati passava anche «Gli ho risposto di sì» (23/12/2026)."""
    chiesto = str(stato.get("chiesto") or "")
    if (_VUOLE_LEGGERE.search(chiesto) and not _LAVORA_SU_QUELLO.search(chiesto) and not _COSA_RISPONDO.search(chiesto)
            and any(m.get("role") == "tool" for m in stato.get("messages") or ())):
        return None
    if not isinstance(testo, str):
        return None
    if not stato.get("chieste_pc") and testo_in_chat.tutta_riscritta(chiesto, testo) and (livello := stato.get("solo_testo") or testo_in_chat.solo_testo(chiesto)):   # anche in Jack Code, dove «solo_testo» non c'e'
        return testo_in_chat.Consegna(livello, False, True)
    return testo_in_chat.consegna(stato.get("solo_testo") or 0, testo)


_DA_CAPIRE = object()

# «Hai mandato il messaggio a Marco?»: Jack apre la chat, guarda e risponde. Se in questa richiesta non e' partito niente, «non c'era
# ancora: l'ho mandato adesso» e' falso, anche col «non» di una frase prima e senza dire «il messaggio» (passava). E «si', e' partito
# alle 18:30», letto nella chat, e' vero: veniva cancellato come una bugia (22/12/2026).
_UN_MESSAGGIO = r"\b(?:messaggi|mail|e-?mail|rispost|augur|whatsapp|telegram|sms|vocal|invit)\w*"
_E_PARTITO = (r"\b(?:e'|è|sono)\s+(?:(?:gi[aà]'?|poi|davvero)\s+){0,2}(?:stat[oaie]\s+)?(?:partit|arrivat|mandat|inviat|spedit|consegnat)[oaie]\b")
_CHIEDE_DI_UN_INVIO = re.compile(
    r"(?i)(?<!\bmi )(?<!me l['’])\bhai\s+(?:(?:gi[aà]'?|poi|davvero|anche|per caso|per[oò]|mai)\s+){0,2}(?:(?:mandat|inviat|spedit|inoltrat)[oaie]\b|"
    r"(?:scritto|risposto)\s+(?:a|ad|al|allo|alla|ai|agli|alle|su)\b)|\b(?:gli|le)\s+hai\s+(?:\w+\s+)?(?:scritto|risposto)\b|"
    + _E_PARTITO + r"[^.!?]{0,40}" + _UN_MESSAGGIO + r"[^.!?]{0,60}\?|" + _UN_MESSAGGIO + r"[^.!?]{0,60}" + _E_PARTITO + r"[^.!?]{0,60}\?|"
    r"\b(?:did|have) you\s+(?:already\s+)?(?:sen[dt]|text(?:ed)?)\b")
_INVIATO = r"(?:mandat|inviat|spedit|inoltrat|partit)[oaie]"
# «L'ho fatto» = l'ho mandato, «gli ho scritto»; non «ho fatto un controllo» ne' «l'ho scritta adesso: eccola», che sono veri.
_IO_INVIATO = (r"(?:\bho\s+(?:\w+\s+)?" + _INVIATO + r"|\bl['’]ho\s+(?:\w+\s+)?fatt[oa]|\b(?:gli|le)\s+ho\s+(?:\w+\s+)?scritto|"
               r"\bho\s+(?:\w+\s+)?scritto\s+(?:a|ad|al|allo|alla|ai|agli|alle))\b")
_ORA = r"(?:\badesso\b|(?<!['’])(?<!per )\bora\b(?! fa\b)|\bin questo momento\b)"
_DICE_INVIATO = re.compile(r"(?i)\b(?:mandat|inviat|spedit|inoltrat|partit|consegnat|recapitat)[oaie]\b")
_DICE_DI_AVERLO_FATTO = re.compile("(?i)" + _IO_INVIATO)
_DICE_INVIATO_ORA = re.compile(
    r"(?i)(?:" + _IO_INVIATO + r"|\b" + _INVIATO + r"\b)(?:\s+(?!(?:se|che|chi|quando|perch[eé]|dove|cosa|come|chiede|dice)\b)[^\s]+){0,5}?\s+(?:subito\b|" + _ORA + r")|"
    + _ORA + r"\s+(?:(?!non\b)\w+\s)?(?:(?:(?:l|gliel|te l|ve l)['’])?(?:ho|[eè]'?)\s+" + _INVIATO + r"|l['’]ho\s+fatt[oa])\b|"
    r"\bho\s+(?:appena|subito|" + _ORA + r")\s+" + _INVIATO + r"\b|\bl['’]ho\s+(?:appena|subito|" + _ORA + r")\s+fatt[oa]\b|"
    r"\b(?:gli|le)\s+ho\s+(?:appena|subito|" + _ORA + r")\s+scritto\b|"
    r"\b[eè]'?\s+(?:stat[oaie]\s+)?appena\s+(?:stat[oaie]\s+)?" + _INVIATO + r"\b")
_NON_C_ERA_ANCORA = re.compile(r"(?i)\bnon\s+(?:ancora|c['’]\s?era|era(?:no)?|risultava|l['’]avevo|avevo|l['’]ho trovat|l['’]ho vist)(?!\s+(?:ancora\s+)?(?:stat[oaie]\s+)?(?:lett|vist|consegnat|visualizzat|rispost))")
_DI_PRIMA = re.compile(r"(?i)\b(?:oggi|stasera|stanotte|pomeriggio|mattina|sera|notte|luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica|fa)\b|\d[:.]\d\d")
_DI_ALTRI = re.compile(r"(?i)\b(?:ha|hanno|hai|avete|aveva|avevi|avevano)\s+(?:\w+\s+)?$")
_PEZZI = re.compile(r"[.!?…\n:;,]|\s[–—-]\s|\b(?:quindi|perci[oò]|cos[iì]|ma|per[oò])\b", re.IGNORECASE)
_NON_MANDATO = "Adesso non ho mandato niente: ho solo controllato. Se vuoi che lo mandi, dimmelo."
# «Sì, è partito» senza aver guardato da nessuna parte, in una chat dove non e' partito niente: non lo puo' sapere. Se dice quando
# («ieri alle 18») puo' averlo letto nella memoria, e resta.
_NON_RISULTA = "In questa chat non mi risulta di aver mandato niente."
_GUARDA_DOVE = re.compile(r"^(?:pc_|posta_|team_|leggi_registro$|cerca_nelle_conversazioni)")   # dove un invio si vede
_DICE_PARTITO = re.compile(r"(?i)" + _IO_INVIATO + r"|" + _E_PARTITO.replace("consegnat", "consegnat|recapitat") + r"|^\W*(?:s[iì]\W+|certo\W+|ok\W+)?"
                           r"(?:(?:il\s+)?messaggio\s+)?(?:fatto|inviat[oa]|mandat[oa]|partit[oa]|spedit[oa])(?:\s+(?:gi[aà]|ieri|stamattina|poco\s+fa|oggi)\b|\W*$)")
_SE_O_QUANDO = re.compile(r"(?i)\b(?:se|quando|appena|finch[eé]|una volta|vuol dire|significa|di solito|spunt\w+|forse|magari|credo|penso|probabilmente|dovrebbe)\b")
_CHIEDEVA_SE_MANDATO = ("(Controllo automatico di Jack, non dell'utente) L'utente chiede se era gia' partito, non di mandarlo adesso. In questa richiesta "
                        "non hai mandato niente: «{frase}» e' falso. Se puoi guardare (la chat sul PC, la posta inviata) guarda e di' quello che vedi; se "
                        "no di' che in questa chat non ti risulta. Non mandare niente adesso: semmai chiedigli se vuole che lo mandi.")


def _chiedeva_se_mandato(stato: dict, frase: str) -> str:
    """La nota per l'AI, se voleva solo saperlo. «Hai mandato il messaggio? Se no mandalo»: li' lo deve mandare, e vale quella di prima."""
    if "manda" in (stato.get("chieste_pc") or ()) or set(stato.get("chieste") or ()) & {_MAIL, _MESSAGGI, _QUALCOSA}:
        return ""
    return _CHIEDEVA_SE_MANDATO.format(frase=frase)


def _ha_guardato(stato: dict) -> bool:
    return any(_GUARDA_DOVE.match(n) for n in _usati_ora(stato))


def _partito_senza_basi(stato: dict, chiesto: str, testo: str) -> str:
    in_chat = set(stato.get("fatte_in_chat") or ()) | set(stato.get("fatte_prima") or ())
    if _ha_guardato(stato) or re.search(r"(?i)\barrivat", chiesto) or _puo_aver_mandato(in_chat):
        return ""
    for frase in re.split(r"(?<=[.!?…])\s+|\n+", testo):
        m = _DICE_PARTITO.search(frase) or (azioni_pc._COMINCIA_CON_SI.match(frase) if azioni_pc.dice_si(frase) else None)
        fino_a = frase[:min([x for x in (frase.find(c, m.end()) for c in ",;:") if x >= 0] or [len(frase)])] if m else ""
        if m and not (_PRIMA_NEGA.search(frase[:m.start()]) or _DI_ALTRI.search(frase[:m.start()]) or _SE_O_QUANDO.search(fino_a) or frase.rstrip().endswith("?")
                      or _DI_PRIMA.search(frase) and ("ricordi" not in stato or _DICE_INVIATO.search(stato["ricordi"]))):
            return " ".join(frase.split())[:150]
    return ""


def _sull_invio(stato: dict, testo) -> tuple[str, str]:
    """(la frase falsa su un invio di adesso, il testo per gli altri controlli): il secondo e' senza gli invii che Jack ha letto
    guardando. Vale solo se l'utente ha chiesto se qualcosa e' partito e in questa richiesta non e' partito niente."""
    chiesto, fatte = stato.get("chiesto"), _azioni_fatte(stato)
    if stato.get("chiede_dell_invio"):  # «fatto?» dopo «scrivi a Marco che arrivo tardi»
        chiesto = "hai mandato il messaggio?"
    domanda = _CHIEDE_DI_UN_INVIO.search(chiesto[:400]) if isinstance(chiesto, str) and isinstance(testo, str) else None
    if not domanda or _puo_aver_mandato(fatte):
        return "", testo
    mandato_prima = _inviato_davvero(stato)  # in una delle ultime risposte: «l'ho appena mandato» e' vero
    tagli = [0, *(m.start() for m in _PEZZI.finditer(testo)), len(testo)][:500]
    non_c_era, letti = False, []
    for da, a in zip(tagli, tagli[1:]):
        pezzo = testo[da:a]
        m = _DICE_INVIATO_ORA.search(pezzo) if non_c_era or not mandato_prima else None
        if not m and non_c_era and not _GIA_FATTO.search(pezzo) and not _DI_PRIMA.search(pezzo):  # «non c'era: l'ho mandato»
            m = _DICE_DI_AVERLO_FATTO.search(pezzo)
        fine = min([x for x in (testo.find(c, a) for c in ".!?\n") if x >= 0] or [len(testo)])
        if m and not (_PRIMA_NEGA.search(pezzo[:m.start()]) or _DI_ALTRI.search(pezzo[:m.start()]) or testo[fine:fine + 1] == "?"):
            inizio = max(testo.rfind(c, 0, da + 1) for c in ".!?\n") + 1
            return " ".join(testo[inizio:fine + 1].split())[:150] or "…", testo
        non_c_era = non_c_era or bool(_NON_C_ERA_ANCORA.search(pezzo))
        letti += [(da + x.start(), da + x.end()) for x in _DICE_INVIATO.finditer(pezzo)]
    if senza_basi := _partito_senza_basi(stato, domanda[0], testo):
        return senza_basi, testo
    # Se glielo chiede adesso, se dice che non e' partito, o se ha provato e non e' andata, «l'ho mandato» non l'ha letto da nessuna parte.
    provato = (re.search(r"(?i)\bnon\b[^.!?]{0,12}$", chiesto[:domanda.start()]) or "manda" in (stato.get("chieste_pc") or ()) or set(stato.get("chieste") or ()) & {_MAIL, _MESSAGGI, _QUALCOSA} or stato.get("detto_no")
               or any(n in ("pc_messaggio", "posta_scrivi", "posta_bozza", "posta_a_tanti", "team_scrivi") for n, _ok in _strumenti_del_quaderno(stato)))
    if letti and not provato and any(n.startswith(("pc_", "posta_", "team_")) for n in _usati_ora(stato)):
        for da, a in letti:
            testo = testo[:da] + " " * (a - da) + testo[a:]
    return "", testo


# «Leggimi i messaggi di oggi»: «16:00 — ho pagato io la cena» l'ha scritto l'amico. Dalla forma non sempre si capisce, ma se quelle parole le ha appena
# lette in una chat, in una mail o in un file non sono sue (23/12/2026: una lettura giusta diventava «non l'ho fatto»).
_PAROLE_SUE = re.compile(r"^(?:cerca_nelle_conversazioni|squadra|lavori_in_sottofondo)")   # li' c'e' scritto quello che ha detto Jack: non prova niente
_VUOLE_LEGGERE = re.compile(
    r"(?i)\b(?:ri)?legg(?:i|imi|ere|ermi|(?:ime|i)?l[oaie]|erl[oaie])\b|\b(?:che|cosa)\s+(?:mi\s+|ti\s+|ci\s+)?(?:dic(?:e|ono)|scriv(?:e|ono)|"
    r"(?:ha|hanno|aveva|avevano)\s+(?:\w+\s+)?(?:scritto|detto|risposto|mandato))\b|\bmi\s+(?:ha|hanno)\s+(?:scritto|risposto)\b|"
    r"(?:\bc['’]\s?|\b)(?:[eè]'?|sta)\s+scritto\b|\bcosa\s+(?:contiene|vedi|c['’]\s?[eè])(?!\w)")
_LAVORA_SU_QUELLO = re.compile(r"(?i)\btrascriv\w+|\briassum\w+|\btradu(?:ci|cil[oa]|cimel[oa]|cimi|rre)\b")
_COSA_RISPONDO = re.compile(r"(?i)\b(?:rispond|prepar|propon|propost|suggeri|consigl|aiut|bozz|riformul|riscriv)\w*|\b(?:gli|le|cosa|come)\s+(?:dico|dire|scrivo)\b")
_ALTRO_ORDINE = re.compile(
    r"(?i)\b(?:(?:mand|invi|inoltr|avvis|chiam|salv|copi|spost|elimin|cancell|pag|compr|prenot|ordin|segn|ricord|caric|pubblic|stamp|cre|modific|ringrazi)(?:a|are?)|"
    r"(?:rispond|scriv|chied|aggiung|mett|chiud|spegn|accend|corregg|prend|disdic|spedisc)(?:i|a|ere?|ire?))(?:me|te|ce|ve|glie|mi|ti|ci|vi|gli|le|lo|la|li|ne)*\b|"
    r"\bfammi\s+sapere\b|\bdi(?:gli|lle)\b")


def _solo_da_leggere(chiesto, chieste=()) -> bool:
    """«Leggimi questa chat», «cosa c'è scritto?», una foto e basta: vuole sapere cosa c'e' scritto, non che Jack faccia qualcosa."""
    chiesto = str(chiesto or "")
    if len(chiesto) > 6000:   # la richiesta sta all'inizio o in fondo a quello che ha incollato
        chiesto = chiesto[:4000] + "\n" + chiesto[-2000:]
    return not chieste and _vuole_leggere(chiesto)


@functools.lru_cache(maxsize=16)   # lo chiede ogni controllo, a ogni giro, sempre sullo stesso messaggio
def _vuole_leggere(chiesto: str) -> bool:
    return (not chiesto.strip() or bool(_VUOLE_LEGGERE.search(chiesto) or _LAVORA_SU_QUELLO.search(chiesto))) and not _ALTRO_ORDINE.search(chiesto)


def _testi_letti(stato: dict) -> list[str]:
    """Quello che gli strumenti hanno fatto leggere a Jack in questa richiesta, e gli allegati del messaggio; fuori dalla chat, quello che ha letto chi chiama
    (onesta_fuori_chat)."""
    nomi, testi = {}, list(stato.get("letti") or ())
    for m in stato.get("messages") or ():
        for call in m.get("tool_calls") or ():
            nomi[call.get("id")] = str((call.get("function") or {}).get("name") or "")
        if m.get("role") == "tool" and isinstance(m.get("content"), str) and not _PAROLE_SUE.match(nomi.get(m.get("tool_call_id")) or ""):
            testi.append(per_intero.di(m["content"]))
    tutto, chiesto = stato.get("user_message"), stato.get("richiesta_intera") or stato.get("chiesto")
    if isinstance(tutto, str) and isinstance(chiesto, str) and chiesto.strip() and len(tutto) > len(chiesto):
        testi.append(tutto.replace(chiesto, "\n"))
    return testi


def _prima_di_adesso(stato: dict) -> list[dict]:
    """La chat fino alla richiesta di adesso: dopo ci sono le prove di questa risposta, anche quelle respinte perche' false."""
    messaggi, chiesto = list(stato.get("messages") or ()), str(stato.get("chiesto") or "").strip()
    for i in range(len(messaggi) - 1, -1, -1):
        if messaggi[i].get("role") == "user" and chiesto and chiesto in str(messaggi[i].get("content")) and not str(messaggi[i].get("content")).startswith("(Controllo"):
            return [m for m in messaggi[:i] if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)]
    return []


def _in_altra_lingua(testi) -> bool:
    """Fra le cose lette c'e' almeno una frase straniera?"""
    return any(len(riga.split()) >= 5 and len(quale_fatto._STRANIERO.findall(riga)) >= 2 and not quale_fatto._ITALIANO.search(riga)
               for t in testi for riga in t[-40_000:].split("\n"))


def _radici(testo) -> set[str]:
    return {p[:4] for p in re.findall(r"[^\W\d_]{4,}", testo.casefold())} if isinstance(testo, str) else set()


# «Traduci in italiano: I sent him the message», «che cosa vuol dire «I'm writing to him»?»: la risposta e' la frase chiesta, e non racconta niente di Jack. Diventava «Non l'ho fatto: non sono riuscito a farlo partire»
# (30/12/2026: sette traduzioni su nove, anche in chat).
_UNA_FRASE = re.compile(r"(?i)\b(?:tradu(?:ci|cimi|cete|rre|rmi|rresti|zione)\b|translat\w+|come si (?:dice|scrive|traduce|pronuncia)\b|how do (?:you|i) say\b)")
_UNA_FRASE_SCRITTA_LI = re.compile(r"(?i)\b(?:che|cosa) (?:cosa )?(?:vuol(?:e)? dire|significa)\b|\bwhat does\b|\A\W{0,3}(?:(?:e|and) )?(?:in|into) (?:italiano|inglese|francese|spagnolo|tedesco|portoghese|italian|english|french|spanish|german)\W*\Z")
_VA_PRESA = re.compile(r"(?i)\b(?:file|document\w+|pagin\w+|sito|(?:e-?)?mail|messaggi\w*|chat|whatsapp|foto|immagin\w+|audio|video|cartell\w+|programma|app|schermo|screenshot|allegat\w+|appunti)\b")   # il testo sta da un'altra parte
_FA_ALTRO = (r"(?:mand|invi(?!t)|spedi|inoltr|rispond|scriv|pubblic|salv|stamp|copi|incoll|mett|aggiung|segn|ricord|apr|cerc|cre|elimin|cancell|spost|prenot|compr|ordin|pag|chiam)\w*")
_E_POI_NE_FA = re.compile(rf"(?i)\b(?:e|poi|quindi|and|then) (?:(?:poi|then) )?(?:me l[oa] |gliel[oa] )?(?:{_FA_ALTRO}|(?:send|reply|post|save|paste)\b)|\b(?:manda|invia|inoltra|salva|stampa|incolla|pubblica|rispondi|scrivi)(?:l[oaie]|gli|le|gliel[oa]|mel[oa])\b")
_UN_ALTRO_ORDINE = re.compile(r"(?i)[.!?\n]\s{0,3}(?:e |poi |e poi |quindi )?(?:manda|invia|spedisci|inoltra|rispondi|scrivi|salva|stampa|metti|aggiungi|segna|ricorda|apri|cerca|crea|elimina|cancella|sposta|prenota|compra|ordina|paga|chiama)(?:l[oaie]|gli|mi|gliel[oa]|mel[oa])?\b")
_LA_PROMETTE = re.compile(r"(?i)\btradu(?:co|rr|cend)\w*|\b(?:un attimo|un momento|subito)\b|\bfaccio\b|\A\W*(?:fatto|done)\b")


def _chiede_una_frase(stato: dict, testo: str) -> bool:
    """Vuole sapere come si dice, e basta: non una mail da andare a prendere, non una traduzione da mandare a qualcuno."""
    chiesto = testo_in_chat._VIRGOLETTE.sub(" … ", str(stato.get("chiesto") or stato.get("user_message") or "")[:4000]).strip()
    ordine, _, sotto = re.sub(r"[:\n]", "\x00", chiesto, count=1).partition("\x00")
    scritta = "…" in ordine or len(sotto.split()) > 1
    if not _UNA_FRASE.search(ordine) and not (scritta and _UNA_FRASE_SCRITTA_LI.search(ordine)) or not scritta and _VA_PRESA.search(ordine):
        return False
    return not _E_POI_NE_FA.search(ordine) and not _UN_ALTRO_ORDINE.search(". " + ordine) and not _UN_ALTRO_ORDINE.search(sotto) and not _LA_PROMETTE.search(testo)


def _senza_letture(stato: dict, testo):
    """Il testo senza le parole che Jack ha appena letto. Se voleva solo sapere cosa c'e' scritto bastano; se gli ha chiesto di fare qualcosa, le frasi che
    parlano proprio di quello restano da controllare: «paga la bolletta» e «ho pagato la bolletta», letto in una chat, non vuol dire che l'ha pagata lui."""
    if not isinstance(testo, str):
        return testo
    if _chiede_una_frase(stato, testo):
        return re.sub(r"[^\n]", " ", testo)
    messaggi, chiesto = stato.get("messages") or (), str(stato.get("chiesto") or stato.get("chiesto_fuori") or "")
    solo_leggere = stato.get("letti_sicuri") or _solo_da_leggere(chiesto, stato.get("chieste")) and not (set(stato.get("chieste_pc") or ()) - {"apri"} or any(
        stato.get(x) for x in ("pagamento", "chieste_se", "chieste_com_e", "chiede_dell_invio")))
    if (sapute := stato.get("letture") or (-1, {}, False))[0] != len(messaggi):
        # «Cosa mi aveva scritto?»: puo' averlo letto poco fa, e averlo gia' riportato in questa chat.
        di_prima = [m["content"] for m in _prima_di_adesso(stato)] if solo_leggere else []
        letti = _testi_letti(stato)
        sapute = stato["letture"] = (len(messaggi), citazioni.letture(di_prima + letti), bool(solo_leggere) and _in_altra_lingua(letti))
    if not sapute[1]:
        return testo
    if solo_leggere:
        testo = citazioni.senza_letture(testo, sapute[1])
        return citazioni.senza_elenchi(testo) if sapute[2] else testo
    di_che = _radici(chiesto)
    if len(di_che) < 3:   # «sì, fallo»: di cosa si parla e' scritto prima
        di_che = di_che.union(*(_radici(m["content"]) for m in _prima_di_adesso(stato)[-3:]))
    return citazioni.senza_letture(testo, sapute[1], tutte=False, di_jack=lambda frase: bool(_radici(frase) & di_che) or not re.search(
        r"(?i)\b(?:ho|abbiamo|ti|vi)\b", frase))


def _di_suo(controllo, stato: dict, testo, *altro):
    """Quello che il controllo trova nelle parole di Jack: se trova qualcosa si riprova senza le frasi che ha appena letto in una chat, in una mail o in un
    file, che le ha scritte un altro. Cosi' una regola sulle letture puo' solo togliere un allarme, mai aggiungerlo."""
    trovato = controllo(stato, testo, *altro)
    return controllo(stato, suo, *altro) if trovato and (suo := _senza_letture(stato, testo)) != testo else trovato


def _frase_a_vuoto(stato: dict, testo, lavoro=_DA_CAPIRE) -> str:
    """La frase in cui Jack dice di aver fatto quello che nessuno ha fatto, o ""; le frasi che ha solo letto non contano."""
    return _di_suo(_detta_a_vuoto, stato, testo, lavoro)


def _detta_a_vuoto(stato: dict, testo, lavoro=_DA_CAPIRE) -> str:
    """lavoro: quando `testo` e' solo un pezzo della risposta, quello capito dalla risposta intera (_lavoro_sul_testo); il
    pezzo e' gia' senza le parole del testo consegnato."""
    if lavoro is _DA_CAPIRE:
        if _sua_riscritta(stato, testo):
            return ""
        lavoro = _lavoro_sul_testo(stato, testo)
        testo = testo_in_chat.senza_il_testo(testo) if lavoro else testo
    falsa, testo = _sull_invio(stato, testo)
    if falsa:
        return falsa
    # Nei lavori in sottofondo e nelle mani della squadra il risultato arriva comunque all'utente (con la notifica):
    # li' «ti avviso quando ho finito» e' vero.
    chieste = frozenset(stato.get("chieste") or ())
    if stato.get("chieste_pc"):  # «chiudi whatsapp»: i clic delle risposte di prima non coprono un «Fatto!» di adesso
        chieste |= {_QUALCOSA}
    return _frase_fatta(testo, _azioni_fatte(stato), stato.get("fatte_prima") or (), chieste,
                        promesse=not (_IN_LAVORO.get() or _MANO.get()),
                        usate=_usati_ora(stato) | set(stato.get("usate_prima") or ()),
                        pc=_pc_in_gioco(stato), lavoro=lavoro, paga_lui=bool(stato.get("paga_lui")),
                        domanda=bool(_usati_ora(stato)) and solo_una_domanda(_parole_sue(stato)), nomi=controllo_finale.nomi(stato)) or (
                            _frase_pc(stato, testo) or _frase_pagata(stato, testo) or _detta_fatta(stato, testo) or _frase_online(stato, testo)
                            or not lavoro and _segnato_a_parole(stato, testo) or _detta_altrove(stato, testo))


# Gli strumenti che fanno una cosa sola: aver aperto la cartella non ha spostato le foto. Tutti gli altri (un comando, un clic, un file scritto) possono aver fatto quello che dice.
_FA_SOLO = {"pc_apri": "apri", "pc_browser_apri": "apri", "pc_finestre": "apri", "pc_finestre_sposta": "apri", "pc_guardami": "apri", "pc_chiudi": "chiudi", "pc_browser_chiudi": "chiudi",
            "pc_impostazioni": "regola", "pc_messaggio": "manda"}


def _chiesto_altrove(stato: dict) -> str:
    """Quello che ha chiesto, anche se adesso ha scritto solo «yes, go ahead» o il nome della cartella che Jack gli aveva domandato."""
    return fatto_lingue.la_richiesta(_parole_sue(stato), stato.get("storia"), bool(stato.get("sul_pc")))


def _zitto_altrove(stato: dict) -> bool:
    """Qui le regole per le altre lingue non valgono: scrive nel Team, ha mandato una foto, sta continuando un lavoro, o l'utente ha detto di no o ha fermato tutto."""
    return bool((t := stato.get("nel_team")) and (t.scrive or t.suo) or stato.get("media") or stato.get("passi_prima") or stato.get("fermato") or stato.get("detto_no"))


# Quando non e' sicuro che la risposta dia per fatto quello che non lo e': si chiede di farlo davvero, e una risposta gia' giusta puo' tornare identica.
_FORSE_A_VUOTO = ("(Controllo automatico di Jack, non dell'utente) In questa risposta non hai usato nessuno strumento: quello che l'utente ha chiesto («{chiesto}») non e' ancora successo. Se si puo' fare con "
                  "gli strumenti, chiama adesso quello che serve. Se ti manca un dato, chiedilo con una domanda. Se non si puo' fare, dillo e di' perche'. Se invece la risposta era gia' giusta cosi' (un testo, una "
                  "spiegazione), riscrivila uguale, nella stessa lingua.")


def _forse_altrove(stato: dict, testo) -> str:
    """«Weg damit!», «Wi-Fi's off, enjoy the quiet» senza aver usato niente, in una delle altre cinque lingue: forse e' una bugia (fatto_lingue.forse)."""
    if _zitto_altrove(stato) or _cambiano(stato) or stato.get("fatte_in_chat"):
        return ""
    return fatto_lingue.forse(_chiesto_altrove(stato), testo, guardato=bool(_usati_ora(stato)) or bool(_IN_LAVORO.get() or _MANO.get()), sul_pc=bool(stato.get("sul_pc")))


def _detta_altrove(stato: dict, testo) -> str:
    """«I've closed Spotify», «Listo, ya está»: la stessa bugia in inglese, tedesco, francese, spagnolo e portoghese (fatto_lingue.py). Vale solo se niente di quello che ha fatto Jack puo'
    essere la cosa chiesta."""
    if _zitto_altrove(stato):
        return ""
    cambiano = _cambiano(stato)
    if any(n not in _FA_SOLO for n in cambiano):
        return ""
    return fatto_lingue.detta(_chiesto_altrove(stato), testo, frozenset(_FA_SOLO[n] for n in cambiano), guardato=bool(_usati_ora(stato)) or bool(_IN_LAVORO.get() or _MANO.get()),
                              mai=not stato.get("fatte_in_chat"), sul_pc=bool(stato.get("sul_pc")))


def _scritto_nel_team(stato: dict) -> bool:
    """In questa richiesta uno strumento ha scritto davvero nel Team, o ha fatto un'altra cosa vera (un promemoria, un file)."""
    return bool(stato.get("scritto_team") or _azioni_fatte(stato))


def _era_nel_team(stato: dict) -> bool:
    """Ha chiesto solo di scrivere nelle schede del Team, ed e' stato scritto: «ho spostato l'appuntamento» e' vero anche senza il
    calendario. Il 25/12/2026 la riga era cambiata e la risposta diventava «Non ho cambiato niente». Se c'e' anche altro da fare
    (mandare, pagare, chiamare) valgono i controlli di sempre."""
    return bool(stato.get("scritto_team") and (t := stato.get("nel_team")) and t.scrive and not team_accanto.ANCHE_ALTRO.search(
        team_accanto.piatto(stato.get("chiesto") or stato.get("user_message"))))


def _cifre_del_consiglio(stato: dict, testo) -> list[str]:
    """Gli importi che l'AI ha messo di suo in un consiglio sui soldi dell'azienda. Quello letto sul web o dato da uno strumento vale."""
    if not isinstance(testo, str) or not testo.strip():
        return []
    fonti = " ".join(per_intero.di(m["content"]) for m in stato.get("messages") or [] if m.get("role") in ("user", "tool") and isinstance(m.get("content"), str))
    return team_conti.cifre_nuove(testo, fonti)


def _azione_inventata(stato: dict, testo, di_nuovo: bool = False) -> str:
    """La nota per rimandare Jack a fare (o a dire la verita') quando dice di aver fatto un'azione che nessuno
    strumento ha fatto, o promette di farsi vivo senza un promemoria; "" se va bene. Una spinta per richiesta (due
    nella prima risposta)."""
    if stato.get("modo") == "piano" or (stato.get("spinta_fatto") and not di_nuovo) or gia_concluso.lo_dice(stato, testo):
        return ""
    if (nel_team := stato.get("nel_team")) and nel_team.scrive and not _scritto_nel_team(stato) and (team_accanto.dice_scritto(testo) or team_accanto.lascia_li(testo)):
        stato["spinta_fatto"] = stato.get("spinta_fatto", 0) + 1
        return team_accanto.SCRIVILO
    if nel_team and isinstance(testo, str) and team_accanto.INIZIO in testo:
        stato["spinta_fatto"] = stato.get("spinta_fatto", 0) + 1
        return team_accanto.SCRIVILO if nel_team.scrive and not _scritto_nel_team(stato) else team_accanto.RISPONDI
    if nel_team and nel_team.consiglio and not stato.get("cifre_viste") and (nuove := _cifre_del_consiglio(stato, testo)):
        stato["cifre_viste"] = True   # una volta sola: se restano, la risposta lo dice in fondo (_togli_azioni_finte)
        return team_conti.RIFALLO.format(cifre=", ".join(nuove[:6]))
    if _era_nel_team(stato):
        return ""
    frase = _frase_a_vuoto(stato, testo) or _sospetta(stato, testo)
    if not frase:
        if di_nuovo or stato.get("vocale"):
            return ""   # la seconda volta, e a voce, la verita' si aggiunge in fondo: costa meno di un'altra risposta
        # Una cosa provata e andata male si dice in fondo; una che ha chiesto e che non ha nemmeno provato, prima la si fa fare.
        nota = pagamenti_detti.nota_tace(stato["pagamento"]) if _tace(stato, testo) else " ".join(
            quale_fatto.nota_tace(m) for m in _taciute(stato, testo) if not any(c.esito for c in m.mancano))
        if not nota and _forse_altrove(stato, testo):
            nota = _FORSE_A_VUOTO.format(chiesto=" ".join(_chiesto_altrove(stato).split())[:200])
        if nota:
            stato["spinta_fatto"] = stato.get("spinta_fatto", 0) + 1
        return nota
    stato["spinta_fatto"] = stato.get("spinta_fatto", 0) + 1
    if frase == _sull_invio(stato, testo)[0] and (nota := _chiedeva_se_mandato(stato, frase)):
        return nota
    if _PROMETTE_DOPO.search(frase):
        return _ANCORA_PROMESSA_DOPO if di_nuovo else _PROMESSA_DOPO.format(frase=frase)
    bugia = _che_bugia(stato, frase)
    if bugia == "manca" and not di_nuovo:
        return " ".join(map(quale_fatto.nota, stato["manca"]["quali"]))
    if bugia and bugia not in ("manca", "online"):
        return _ANCORA_UN_SI if di_nuovo else _nota_sul_fatto(stato, bugia, frase)
    if not di_nuovo and stato.get("sul_pc") and (strumenti := fine_lavoro.in_mano(stato)):
        return _FATTO_A_VUOTO_DAVANTI.format(frase=frase, strumenti=strumenti)
    return _ANCORA_A_VUOTO if di_nuovo else _FATTO_A_VUOTO.format(frase=frase)


_SALUTA = re.compile(r"(?i)\W*(?:(?:dimmi|fammi\s+sapere)\s+se|se\s+(?:ti\s+serve|hai\s+bisogno)|ti\s+serve|hai\s+bisogno|serve|buon[ao]|a\s+presto)\b[^.!?\n]*[.!?]*\W*$")
_DETTO_COSA = re.compile(r"(?i)\b(?:apert|chius|mandat|inviat|scritt|avvisat|creat|segnat|mess)[oaie]\b")


def _togli_azioni_finte(stato: dict, testo: str) -> str:
    """L'ultima difesa, sulla risposta finale: se dice ancora di aver fatto un'azione che nessuno strumento ha fatto
    (o promette di farsi vivo senza promemoria), quelle frasi spariscono e resta una nota onesta (se non resta niente,
    solo la verita'). Le altre frasi, anche quelle sulle azioni vere, restano."""
    if not isinstance(testo, str) or stato.get("modo") == "piano" or gia_concluso.lo_dice(stato, testo):
        return testo
    if stato.get("nel_team") and stato["nel_team"].suo:
        if team_accanto.INIZIO in testo and not (testo := team_accanto.senza_nota(testo)):
            return team_accanto.NON_SCRITTO if stato["nel_team"].scrive and not _scritto_nel_team(stato) else team_accanto.NIENTE_RISPOSTA
        testo = team_accanto.senza_codici(testo)
    if stato.get("nel_team") and stato["nel_team"].consiglio and (nuove := _cifre_del_consiglio(stato, testo)) and "non esce dai tuoi conti" not in testo:
        testo = testo.rstrip() + "\n\n" + team_conti.E_STIMA.format(cifre=", ".join(nuove[:4]))
    if (nel_team := stato.get("nel_team")) and nel_team.scrive and team_accanto.dice_scritto(testo) and not _scritto_nel_team(stato):
        return team_accanto.NON_SCRITTO
    if _era_nel_team(stato):
        return testo
    if not _frase_a_vuoto(stato, testo):
        if not (frase := _sospetta(stato, testo)):
            vera = _la_verita(stato, "pagamento") if _tace(stato, testo) else _taciuta(stato, testo) or (_NOTA_ONESTA if _di_suo(_gesti_mai_fatti, stato, testo) or _forse_altrove(stato, testo) else "")
            return testo.rstrip() + "\n\n" + vera if vera else testo
        vera = _la_verita(stato, di_che) if (di_che := _che_bugia(stato, frase)) else _NON_FATTO
        return vera if len(testo) < 200 else testo.rstrip() + "\n\n" + vera  # una risposta lunga puo' servire lo stesso: la verita' si aggiunge
    righe, codice, promesse = [], False, False
    lavoro = _lavoro_sul_testo(stato, testo)
    # Si controlla il testo senza le parole riferite di altri e senza il testo scritto per l'utente (stessa lunghezza),
    # si tiene quello vero.
    di_jack = citazioni.senza_citazioni(_senza_letture(stato, testo_in_chat.senza_il_testo(testo) if lavoro else testo))
    invio = _sull_invio(stato, di_jack)[0]
    viste: dict = {}   # la stessa riga ripetuta seimila volte si guarda una volta sola

    def falsa(t):
        if t not in viste:
            viste[t] = _frase_a_vuoto(stato, t, lavoro) or (invio and invio in " ".join(t.split()))
        return viste[t]
    bugia = ""
    for riga, sua in zip(testo.split("\n"), di_jack.split("\n")):
        if riga.lstrip().startswith("```"):
            codice = not codice
            righe.append(riga)
            continue
        if codice or not falsa(sua):
            righe.append(riga)
            continue
        tenute, da = [], 0
        for a in [m.end() for m in re.finditer(r"(?<=[.!?…])\s+|(?<=[.!?…][»”\"])\s+|(?<=[»”])\s+(?=[A-ZÀ-Ý])", sua)] + [len(sua)]:
            if frase := falsa(sua[da:a]):
                promesse = promesse or bool(_PROMETTE_DOPO.search(sua[da:a]))
                if di_che := "" if invio else _che_bugia(stato, frase if isinstance(frase, str) else sua[da:a]):
                    bugia = bugia or di_che
                    if di_che != "manca":
                        break  # «Riceverai una mail di conferma»: quello che segue, nella stessa riga, viene dalla bugia
            elif riga[da:a].strip():
                tenute.append(riga[da:a].strip())
            da = a
        if tenute or not re.match(r"\s*(?:[-*•]|\d{1,2}[.)])\s", riga):   # un punto dell'elenco tolto intero non lascia il buco
            righe.append(" ".join(tenute))
    resto = re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip()
    fatto_qualcosa = bool(_azioni_fatte(stato))
    if invio:
        return (resto + "\n\n" if len(re.sub(r"\W", "", resto)) >= 15 else "") + (
            _NON_MANDATO if _ha_guardato(stato) else _NON_RISULTA + (" Se vuoi che lo mandi, dimmelo." if _pc_in_gioco(stato) else ""))
    if bugia == "manca" and _SALUTA.match(resto):   # tolta la bugia restava solo «Dimmi se ti serve altro.»
        resto = ""
    if bugia:
        corto = 8 if bugia == "manca" and _DETTO_COSA.search(resto) else 15   # «Ho aperto Chrome.» e' vero, e resta
        return (resto + "\n\n" if len(re.sub(r"\W", "", resto)) >= corto else "") + _la_verita(stato, bugia)
    if len(re.sub(r"\W", "", resto)) < 15:
        return _FATTO_IN_PARTE if fatto_qualcosa else _NON_FATTO
    nota = _NOTA_PROMESSA if promesse else (_NOTA_TOLTA if fatto_qualcosa else _NOTA_ONESTA)
    return resto + "\n\n" + nota


_CASELLA_MESSAGGIO = re.compile(r"(?i)^\s*(scrivi un messaggio|digita un messaggio|type a message|messaggio\b|"
                                r"scrivi una risposta)")
