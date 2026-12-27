"""Un file per ogni riga dell'elenco: «per ogni opera un cartellino con titolo, autore, tecnica e misure» (26/12/2026).

Provando Jack con un'AI vera: nove opere in un foglio, due cartellini gia' fatti dall'utente («quelli lasciali come sono»), due opere con un dato che manca («quello non farlo, scrivilo in mancanti.txt»).
Ne restavano cinque, ognuno copiato pari pari dalle sue quattro caselle. L'AI li ha scritti uno alla volta, ha riscritto sopra a quelli dell'utente, e «Vento», l'ultima riga, non l'ha mai fatto: «ho
preparato tutti i cartellini». Qui non c'e' niente da inventare, e lo fa il codice:
- vuole():    la richiesta e' questa? Un file, un cartellino, un'etichetta, una scheda, un promemoria per ogni riga di un elenco. In sei lingue. «Una riga per ogni opera», «un file solo per tutte» no;
- prepara():  letto l'elenco, abbina le sue colonne alle parole dell'utente, salta le righe gia' fatte e quelle con un dato che manca, e prepara le chiamate per tutte le altre, piu' il file di quelle che mancano.
              Le promette (al_posto_suo.py): se l'AI chiude senza averle fatte, le fa l'app, tutte nello stesso giro;
- fermo():    l'AI sta per scriverne uno di una riga da saltare, o coi dati di un'altra riga;
- riletta():  la cartella com'e' adesso: contano anche i file scritti dal prompt dei comandi;
- manca():    prima di rispondere, le righe che non hanno ancora il loro file. verita(): se restano fuori, lo sa anche l'utente.
Se una cosa chiesta non e' una colonna («due righe di presentazione») il testo lo scrive l'AI, e qui resta solo il conto. Se c'e' una condizione che non si capisce («solo i quadri a olio») non si fa
nemmeno quello: nel dubbio tutto va come prima. Solo regole, sul server: vale anche per i PC non ancora aggiornati."""
from __future__ import annotations

import json
import re

from . import copie_inutili, da_un_file, dove_scriverlo, fatto_lingue, lavoro_pc, nomi_da_esempio, tabelle_scritte
from .quale_riga import liscio

_I = re.IGNORECASE
RIGHE, INSIEME = 120, 40   # righe di un elenco di cui ci si occupa; file scritti dall'app in un giro
CHIAVE = "file_per_riga"   # dove sta, nello stato della richiesta

# ------------------------------------------------------------------ la richiesta e' questa?

_FILE = r"files?|document[oi]|documents?|text\s?files?|textdatei(?:en)?|datei(?:en)?|dokumente?|fichiers?|archivos?|ficheros?|arquivos?|ficheiros?|documentos?"
_CORTI = (r"cartellin[oi]|etichett[ae]|bigliett(?:o|i|in[oi])|segnapost[oi]|targhett[ae]|fogliett[oi]|badges?|labels?|tags?|place\s?cards?|cards?|etiketten?|k[äa]rtchen|schild(?:er|chen)?|[ée]tiquettes?|marque-places?|"
          r"etiquetas?|tarjetas?|cart[õo]es|cart[ãa]o")   # ci va scritto solo il dato: «Vento», non «Titolo: Vento»
_SCHEDE = r"sched(?:a|e|in[ae]|ett[ae])|promemoria|memo|notin[ae]|reminders?|record\s?cards?|steckbriefe?|notiz(?:en)?|zettel|fiches?|rappels?|fichas?|recordatorios?|lembretes?"
_DA_SCRIVERE = (r"letter[ae]|invit[oi]|attestat[oi]|certificat[oi]|sollecit[oi]|avvis[oi]|ricevut[ae]|contratt[oi]|letters?|invitations?|certificates?|receipts?|briefe?|einladung(?:en)?|urkunden?|lettres?|"
                r"attestations?|cartas?|invitacion(?:es)?|certificados?|convites?")   # il testo lo scrive l'AI: qui si conta e basta
_COSA = re.compile(rf"(?<![\w.’-])(?<!\bnei )(?<!\bdei )(?<!\bmiei )(?:(?P<file>{_FILE})|(?P<corti>{_CORTI})|(?P<schede>{_SCHEDE})|(?P<scrive>{_DA_SCRIVERE}))(?![\w'’-]|\.\w)", _I)
_ALTRO = re.compile(r"(?<![\w.’-])(?:rig(?:a|he)|voc[ei]|colonn[ae]|pagin[ae]|sezion[ei]|(?:sotto)?cartell[ae]|tabell[ae]|casell[ae]|paragraf[oi]|slide|diapositiv[ae]|blocc(?:o|hi)|punt[oi]|fras[ei]|total[ei]|somm[ae]|cont[oi]|e?-?mail|messaggi[oi]?|fogl(?:io|i)|"
                    r"rows?|lines?|columns?|pages?|sections?|(?:sub)?folders?|sheets?|slides?|paragraphs?|sentences?|emails?|messages?|entry|entries|zeilen?|seiten?|(?:unter)?ordner|spalten?|bl[äa]tt(?:er)?|abs[äa]tze?|"
                    r"lignes?|dossiers?|feuilles?|colonnes?|filas?|l[íi]neas?|p[áa]ginas?|carpetas?|hojas?|columnas?|linhas?|pastas?|folhas?|colunas?)(?![\w'’-])", _I)
_OGNI = (r"(?:(?:per|a|ad|di)\s{1,3}(?:ogni(?:\s{1,3}singol[oa])?|ciascun[oa']?|(?:ognun|ciascun)[oa]\s{1,3}(?:de(?:i|gli|lle|lla)|dell'|di\s{1,3}(?:quest|quell)[ei]))|(?:for|to|per)\s{1,3}(?:each|every)(?:\s{1,3}(?:single|one\s{1,3}of\s{1,3}the|of\s{1,3}the))?|"
         r"f[üu]r\s{1,3}jede[nrs]?(?:\s{1,3}einzelne[ns]?)?|pour\s{1,3}chaque|(?:para|por)\s{1,3}cada)\s?")
_PER_OGNI = re.compile(rf"(?<![\w'’]){_OGNI}(?P<unita>[^\W\d_]{{2,25}})", _I)
_PER_OGNUNO = re.compile(r"(?<![\w'’])(?:per|a|di)\s{1,3}(?:ognun[oa]|ciascun[oa])(?!\s{1,3}(?:de|di)|\w)|(?<![\w'’])(?:for\s{1,3}each(?:\s{1,3}(?:one|of\s{1,3}them))?|f[üu]r\s{1,3}jede[nrs]|pour\s{1,3}chac\w{1,3}|para\s{1,3}cada\s{1,3}un[oa]?)(?=\s?[,.;:]|\s{1,3}(?:un|a|ein|crea|fai|make))", _I)
_UNO_PER = re.compile(r"(?<![\w'’])(?:per|pro|par|por|je)\s{1,3}(?P<unita>[^\W\d_]{3,25})\b", _I)   # «una scheda per socio», «one text file per student»: vale se nell'elenco ci sono proprio quelli
# Non sono righe di un elenco.
_NON_RIGHE = re.compile(r"(?i)(?:mes[ei]|giorn[oi]|settiman[ae]|ann[oi]|or[ae]|pagin[ae]|capitol[oi]|(?:sotto)?cartell[ae]|files?|foto|immagin[ei]|fogl(?:io|i)|document[oi]|pdf|video|canzon[ei]|volt[ae]|lingu[ae]|cos[ae]|tipo|categori[ae]|grupp[oi]|"
                        r"domani|oggi|stasera|domattina|dopo|noi|tutt[ie]|chi|quest[oaei]|quell[oaei]|tomorrow|today|you|him|her|them|months?|days?|weeks?|years?|pages?|chapters?|folders?|photos?|pictures?|sheets?|documents?|languages?|times?|types?|categor(?:y|ies)|groups?|monate?|tage?|wochen?|jahre?|seiten?|ordner|datei(?:en)?|"
                        r"mois|jours?|semaines?|ans?|ann[ée]es?|mes(?:es)?|d[íi]as?|semanas?|a[ñn]os?|anos?|the|favore|lavoro|sempre|ora|adesso)")
_UNO_SOLO = re.compile(r"\bun[oa']?\s{0,3}(?:sol[oa]|unic[oa]|stess[oa])\s{1,3}(?:file|document|fogli|pagin|elenco|pdf|word)|\b(?:file|documento|foglio|elenco|pdf|word)\s{1,3}(?:sol[oa]|unic[oa])\b|\b(?:in|su)\s{1,3}(?:un|uno|una)\s{1,3}(?:file\s{1,3})?a\s{1,3}parte\b|"
                       r"\btutt[ie]\s{1,3}(?:insieme\s{1,3})?(?:in|nello\s{1,3}stesso|sullo\s{1,3}stesso|su)\s{1,3}(?:un\w?|file|foglio|documento)\b|\b(?:single|one\s{1,3}single|the\s{1,3}same)\s{1,3}(?:file|document|page|sheet)\b|\ball\s{1,3}in\s{1,3}one\b|"
                       r"\b(?:einer?|eine)\s{1,3}(?:einzigen?|einzelnen?)\s{1,3}datei\b|\bun\s{1,3}seul\s{1,3}(?:fichier|document)\b|\bun\s{1,3}(?:solo|[úu]nico)\s{1,3}(?:archivo|documento)\b|\bum\s{1,3}(?:s[óo]|[úu]nico)\s{1,3}(?:arquivo|ficheiro)\b", _I)
_DA_UN_GRUPPO = re.compile(r"\b(?:divid|separ|spezz|smist|raggrupp|split|aufteil|teile?\b|group|gruppier|r[ée]part|divis)\w{0,6}\b", _I)
# «C'e' una scheda per ogni scuola», «ho un file per ogni cliente»: ci sono gia'. «Leggi il file di ogni cliente», «stampa un'etichetta per ogni vino»: non si scrive niente.
_C_E_GIA = re.compile(r"\b(?:c'\s?(?:[eè]'?|era(?:no)?)|ci\s{1,3}(?:sono|stanno)|(?:ho|abbiamo|hai|hanno|ha|avevo|avevamo|aveva)(?!\s{1,3}(?:bisogno|da\s))|tengo|trovi|troverai|esist\w{1,4}|there(?:'s|\s{1,3}is|\s{1,3}are)|i\s{1,3}(?:have|keep)|we\s{1,3}have|es\s{1,3}gibt|habe[n]?|"
                      r"il\s{1,3}y\s{1,3}a|j'ai|nous\s{1,3}avons|hay|tenemos|tenho|temos)\s{1,3}(?:gi[aà]'?\s{1,3}|already\s{1,3}|schon\s{1,3}|d[ée]j[aà]\s{1,3}|ya\s{1,3}|j[aá]\s{1,3})?(?:un[oa']?|an?|il|la|i|le|gli|eine?|une?|uma?)?\s{0,3}\Z", _I)
_NON_LO_SCRIVE = re.compile(r"\b(?:legg\w{1,5}|apr(?:i|imi|ire|ili|ile)|guarda\w{0,4}|controlla\w{0,4}|cerca\w{0,4}|trova\w{0,4}|rinomin\w{1,6}|spost\w{1,6}|copi(?:a|ami|are|ali|ale)|elimin\w{1,6}|cancell\w{1,6}|butt\w{1,5}|mand\w{1,6}|invia\w{0,4}|spedisci\w{0,3}|"
                            r"unisci\w{0,3}|converti\w{0,4}|comprimi\w{0,3}|stamp\w{1,6}|confront\w{1,5}|riassum\w{1,5}|conta\w{0,3}|read|open|check|find|rename|move|copy|delete|send|merge|convert|print|compare|count|lies|[öo]ffne|drucke?|schicke?|lis|ouvre|imprime\w?|"
                            r"envoie|lee|abre|env[íi]a|leia|imprima|envie)\s{1,3}(?:(?:mi|me|un[oa']?|il|lo|la|i|gli|le|l'|tutt[ie]|an?|the|all|eine?n?|die|das|une?|les?|el|los|las|uma?|os?|as?)\s{0,3}){0,3}\Z", _I)
_UNA_MACCHINA = re.compile(r"\b(?:excel|xlsx?|csv|powerpoint|pptx?|qr|immagin[ei]|png|jpe?g|disegn\w{1,4}|foto|grafic[ao]|zip|html|audio|video|image|picture|bild|tabelle|imagen|imagem)\b", _I)   # di quel tipo non si fanno cosi'


def _pari(chiesto) -> str:
    return str(chiesto).replace("’", "'")[:6000] if isinstance(chiesto, str) else ""


def _frasi(t: str) -> list[tuple[int, int]]:
    """Dove cominciano e finiscono le frasi. Il punto di «opere.xlsx» non ne finisce una."""
    tagli = [0, *(m.end() for m in re.finditer(r"[.;!?](?=\s|\Z)|\n", t)), len(t)]
    return [(a, b) for a, b in zip(tagli, tagli[1:]) if t[a:b].strip()]


def vuole(chiesto) -> dict | None:
    """{"cosa": che cosa vuole, "unita": per ognuno di che, "tipo": l'estensione, "corti": solo i dati, "conta": il testo lo scrive l'AI, "da", "a": la frase, "dopo": da dove cercare che cosa ci va dentro,
    "debole": da confermare con l'elenco}. None = non e' questo."""
    t = _pari(chiesto)
    if not t.strip() or _UNO_SOLO.search(t):
        return None
    for da, a in _frasi(t):
        frase = t[da:a]
        for m in [*_PER_OGNI.finditer(frase), *_PER_OGNUNO.finditer(frase), *_UNO_PER.finditer(frase)][:30]:
            unita, debole = str(m.groupdict().get("unita") or ""), m.re is _UNO_PER
            if unita and _NON_RIGHE.fullmatch(unita) or not (trovata := _quale_cosa(frase, m)):
                continue
            cosa, prima = trovata
            if debole and not re.search(r"(?i)\b(?:un[oa']?|one|an?|eine?n?|une|uma?|il|la|lo)\s{0,3}\Z", frase[:cosa.start()]):
                continue
            quale = next(k for k in ("file", "corti", "schede", "scrive") if cosa[k])
            if (tipo := _tipo(frase, cosa[0])) is None:
                return None
            return {"cosa": " ".join(cosa[0].split()).lower(), "unita": unita.lower(), "tipo": tipo, "corti": quale == "corti", "conta": quale == "scrive", "da": da, "a": a, "debole": debole,
                    "prima": prima, "dopo": da + max(m.end(), cosa.end()), "resto": (da + m.end(), da + (cosa.start() if not prima else len(frase)))}
    return None


_ATTACCATA = re.compile(r"(?i)[\s,(]{0,20}(?:(?:di\s{1,3}testo|txt|in\s{1,3}(?:txt|word|pdf)|word|pdf|separat[oiae]|divers[oiae]|nuov[oiae]|semplic[ei]|piccol[oiae]|a\s{1,3}s[eé]|distint[oiae])[\s,)]{0,20}){0,8}\Z")
_UNA_A_TESTA = re.compile(r"(?i)[\s,:(]*\b(?:un[oa]|one|eine?[rns]?|une?|uma?)\s{0,3}\Z")


def _quale_cosa(frase: str, m) -> tuple | None:
    """(la cosa da scrivere, e' detta prima di «per ogni»?). «Un'etichetta per ogni vino», «le etichette, una per ogni vino», «per ogni vino un'etichetta». «Un file coi rifugi: per ognuno l'altezza» e' un file solo."""
    prima = frase[:m.start()]
    if altri := [*_COSA.finditer(prima)]:
        x = altri[-1]
        in_mezzo = _UN_POSTO.sub(" ", prima[x.end():])
        una = _UNA_A_TESTA.search(in_mezzo)
        if _ATTACCATA.match(in_mezzo) or una and m.re is _PER_OGNI and una.start() <= 110 and not _ALTRO.search(in_mezzo[:una.start()]) and not re.search(r"[!?]", in_mezzo):
            return None if _raccontata(frase, x) else (x, True)
    if m.re is _UNO_PER:
        return None
    dopo = frase[m.end():]
    x, altro = _COSA.search(dopo), _ALTRO.search(_QUANTE_RIGHE.sub(lambda r: "_" * len(r[0]), dopo))   # «scrivi due righe di presentazione in un file»: le righe stanno nel file
    if not x or altro and altro.start() < x.start() or x.start() > 200 or _raccontata(frase, x, m.end()):
        return None
    if re.search(r"\b(?:in|su|into|to|en|dans|em)\s{1,3}(?:un[oa']?|an?|einer?|une|uma?)\s{0,3}\Z", dopo[:x.start()], _I) and not re.search(r"(?i)\bnome\b|\bname\b|\bcartella\b|\bfolder\b", dopo[x.end():]):   # «per ogni opera scrivi titolo e autore in un file»: uno per tutte?
        return None
    return _COSA.search(frase, m.end() + x.start()), False


def _raccontata(frase: str, x, di: int = 0) -> bool:
    """Quella cosa c'e' gia', o non e' da scrivere; o e' un file solo, che ha un nome («in un file elenco.txt»)."""
    davanti, dopo = frase[max(0, di + x.start() - 60):di + x.start()], frase[di + x.end():]
    return bool(_C_E_GIA.search(davanti) or _NON_LO_SCRIVE.search(davanti) or _DA_UN_GRUPPO.search(frase[:di + x.start()]) or re.match(r"(?:\s{1,3}(?:di\s{1,3}testo|chiamat[oa]|named|called))?\s{1,3}[«\"“]?[\w-]{1,40}\.\w{2,4}\b", dopo)
                or re.match(r"(?i)\s{1,3}(?:di|of)\s{1,3}(?:ogni|ciascun|each|every)\b", dopo))


def _tipo(frase: str, cosa: str) -> str | None:
    if re.search(r"(?i)\b(?:word|docx?)\b", frase):
        return "docx"
    if re.search(r"(?i)\bpdf\b", frase):
        return "pdf"
    if re.search(r"(?i)\b(?:(?:di\s{1,3})?testo|txt|text\s?files?|textdatei\w{0,2}|texte?|texto|blocco\s{1,3}note|notepad)\b", frase):
        return "txt"
    return None if _UNA_MACCHINA.search(re.sub(r"[^\s«»\"“”,;()]{1,80}\.\w{2,4}\b", " ", frase)) else "docx" if re.match(r"(?i)do[ck]ument", cosa) else "txt"


# «Solo per i quadri a olio», «tranne quelle gia' vendute»: una condizione che qui non si capisce.
_CONDIZIONE = re.compile(r"\b(?:sol(?:o|tanto|amente)\s{1,3}(?:per|se|i|gli|le|la|il|lo|quell[eiao]|chi|a|con)\b|tranne\b|eccetto\b|salvo\b|esclus[oaie]\b|escludi\w{0,4}\b|fuorch[eé]|a\s{1,3}parte\s{1,3}(?:quell|chi|i\s|gli\s|le\s|la\s|il\s)|"
                         r"(?:quell[ieao]|chi)\s{1,3}(?:che|con|senza|di|del|dell\w{0,2}|in|a)\b|only\s{1,3}(?:for|if|the|those|when)\b|except\b|excluding\b|unless\b|but\s{1,3}not\b|those\s{1,3}(?:who|that|with)\b|who(?:se)?\b|nur\s{1,3}(?:f[üu]r|die|wenn)\b|au[sß]er\b|"
                         r"(?:seulement|uniquement)\s{1,3}(?:pour|si|les)\b|sauf\b|s[óo]lo\s{1,3}(?:para|si|los|las)\b|excepto\b|menos\s{1,3}(?:los|las|os|as)\b|apenas\s{1,3}(?:para|os|as)\b|exceto\b)", _I)
_GIA = re.compile(r"\bgi[aà]\b|\balready\b|\bexisting\b|\bschon\b|\bd[ée]j[aà]\b|\bya\b|\bj[aá]\b", _I)
_ANCHE_ALTRO = re.compile(r"\b(?:aggiung\w{1,6}|in\s{1,3}(?:fondo|cima|testa|calce)|firm\w{2,6}|salut\w{1,3}|tradu\w{1,6}|in\s{1,3}(?:inglese|francese|tedesco|spagnolo|italiano)|(?:tutto\s{1,3})?(?:maiuscol|minuscol|stampatello|grassett)\w{0,3}|calcol\w{1,4}|scont\w{1,4}|somma\w{0,4}|"
                          r"moltiplic\w{1,4}|arrotond\w{1,4}|riassum\w{1,4}|descri\w{2,8}|presentazion[ei]|frase|due\s{1,3}righe\s{1,3}di|spieg\w{1,5}|invent\w{1,4}|consigli\w{0,3}|augur\w{1,3}|ringrazi\w{1,6}|add\b|at\s{1,3}the\s{1,3}(?:top|bottom)|sign(?:ed)?\b|"
                          r"translat\w{1,3}|in\s{1,3}(?:english|italian|french|german|spanish)|uppercase|capital|summar\w{1,4}|descri\w{2,8}|greeting\w?|sentence|hinzu\w{0,6}|[üu]bersetz\w{1,2}|ajout\w{1,4}|tradui\w{1,2}|a[ñn]ad\w{1,3}|traduc\w{1,2}|adicion\w{1,3})\b", _I)

# ------------------------------------------------------------------ le colonne, e le parole dell'utente

_PICCOLE = frozenset("il lo la i gli le l un uno una di del dello della dei degli delle dell a al allo alla ai agli alle e ed o con per su sul in nel suo sua suoi sue loro relativo relativa the a an of his her its their and with der die das den dem "
                     "ein eine und von le les la un une des du de et son sa ses el los las y su sus o os as um uma e seu sua anche pure solo rispettivo rispettiva dato".split())
_UGUALI = tuple(frozenset(x.split()) for x in ("telefon cellular cell tel phon mobil numer telef", "mail email posta e-mail", "misur dimension format size taill medid", "prezz cost import pric preis prix preci", "scadenz scad expir",
                                              "indirizz via address adress direccion", "quantit pezz quant quantity", "not annotazion osservazion"))
_IL_NOME = re.compile(r"(?i)(?:il\s|lo\s|the\s|der\s|den\s|le\s|el\s|o\s)?(?:suo\s|sua\s|his\s|her\s|its\s)?(?:nom[ei]|nominativ[oi]|titol[oi]|denominazion[ei]|names?|titles?|namen?|titel|noms?|titres?|nombres?|t[íi]tulos?|nomes?)(?:\s(?:di|del|dell|dello|della|of|vom|von|de|du|do|da)\b.{0,40})?")
_COLONNA_NOME = re.compile(r"(?i)(?:titol[oi]|nom[ei]|nominativ[oi]|cognome\se\snome|nome\se\scognome|ragione\ssociale|denominazione|prodott[oi]|articol[oi]|client[ei]|soci[oa]?|names?|full\sname|titles?|products?|customers?|namen?|titel|nom|titre|nombre|t[íi]tulo)")
_NUMERO_D_ORDINE = re.compile(r"(?i)(?:n|nr|n°|nº|num|numero|no|id|#|pos|prog|progressivo|riga)\.?")


def _radice(p: str) -> str:
    """«misure» e «misura», «allergie» e «allergia», «names» e «name»."""
    p = liscio(p)
    return re.sub(r"(?<=\w{3})(?:[aeiou]{1,2}|es|s|n)\Z", "", p) if len(p) >= 4 else p


def _radici(x) -> frozenset:
    return frozenset(_radice(p) for p in re.findall(r"[^\W\d_]{1,40}", re.sub(r"\([^)]{0,80}\)", " ", str(x or "")[:200])) if liscio(p) not in _PICCOLE)


def _stessa(a: str, b: str) -> bool:
    return a == b or min(len(a), len(b)) >= 4 and abs(len(a) - len(b)) <= 1 and (a.startswith(b) or b.startswith(a))


def _dentro(pochi, tanti) -> bool:
    return bool(pochi) and all(any(_stessa(a, b) for b in tanti) for a in pochi)


def _colonna(voce: str, colonne: list[str]) -> int | None:
    """La colonna che si chiama cosi'. None = nessuna, o due."""
    sua = _radici(voce)
    if not sua:
        return None
    altre = [_radici(c) for c in colonne]
    for prova in (lambda c: _dentro(sua, c) and _dentro(c, sua), lambda c: _dentro(c, sua) or _dentro(sua, c), lambda c: any(c & g and sua & g for g in _UGUALI),
                  lambda c: any(len(p) >= 3 and any(q.startswith(p) for q in sua) for p in c)):   # l'ultima: «Tel.», «Cod.»
        trovate = [i for i, c in enumerate(altre) if c and prova(c)]
        if trovate:
            return trovate[0] if len(trovate) == 1 else None
    return None


def _celle(riga: str) -> list[str]:
    return ["" if c.strip() == "(vuota)" else c.strip() for c in riga.split(" | ")]


def tabelle(testo, nome: str = "") -> list[tuple[str, list[str], list[list[str]]]]:
    """[(il foglio, le colonne, le righe)] di un documento letto. Se delle righe hanno piu' caselle delle colonne non ci si fida, e quella tabella non c'e'."""
    fuori = []
    for pezzo in re.split(r"(?m)^\[Foglio: ", str(testo or "")[:400_000])[:20]:
        foglio, chiusa, corpo = pezzo.partition("]\n")
        foglio, corpo = (foglio, corpo) if chiusa and "\n" not in foglio else ("", pezzo)
        righe = [r for r in corpo.splitlines()[:3000] if r.strip()]
        if str(nome).lower().endswith((".csv", ".tsv")):
            tutte = tabelle_scritte.dal_testo(corpo) or []
            testa, dati = [str(c).strip() for c in tutte[0]] if tutte else [], [[str("" if c is None else c).strip() for c in r] for r in tutte[1:]]
        else:
            da = next((i for i, r in enumerate(righe[:15]) if " | " in r and _testata(_celle(r))), None)
            testa, dati = ([], []) if da is None else (_celle(righe[da]), [_celle(r) for r in righe[da + 1:] if " | " in r])
        if len(testa) >= 2 and _testata(testa) and len(dati) >= 2 and all(len(r) == len(testa) for r in dati):
            fuori.append((foglio, testa, dati))
    return fuori


def _testata(celle: list[str]) -> bool:
    return len(celle) >= 2 and all(c and len(c) <= 60 and re.search(r"[^\W\d_]", c) and not c.endswith(":") for c in celle) and len({liscio(c) for c in celle}) == len(celle)


_TOTALE = re.compile(r"(?i)\W{0,3}(?:total[ei]?|somma|summe|gesamt|suma|soma|sum|in tutto)\b")


def _colonne_del_nome(v: dict, t: str, colonne: list[str], righe: list[list[str]]) -> list[int]:
    """Le colonne che danno il nome al file: quelle dette («con il titolo come nome del file»), quella che si chiama come la cosa («per ogni vino», «Vino»), cognome e nome, la prima di testo coi valori tutti diversi. [] = non si sa."""
    diverse = lambda quali: len({_chiave(" ".join(r[i] for i in quali)) for r in righe if any(r[i] for i in quali)}) == sum(any(r[i] for i in quali) for r in righe)  # noqa: E731
    if detto := _nome_detto(t):
        quali = [_colonna(x, colonne) for x in re.split(r"\s(?:e|ed|and|und|et|y|pi[uù])\s|\s?[+,-]\s?", detto)]
        if None not in quali and quali:
            return list(dict.fromkeys(quali)) if diverse(quali) else []
        if not _IL_NOME.match(detto):
            return []
    di_testo = [i for i, c in enumerate(colonne) if not _NUMERO_D_ORDINE.fullmatch(c.strip()) and sum(bool(re.search(r"[^\W\d_]{2}", r[i])) for r in righe) * 2 > len(righe)]
    lei = {_radice(v["unita"])} if v["unita"] else set()
    if (proprio := [i for i, c in enumerate(colonne) if lei and _dentro(lei, _radici(c)) and _dentro(_radici(c), lei)]) and any(r[proprio[0]] for r in righe):
        return proprio[:1] if diverse(proprio[:1]) else []   # «per ogni classe», e la 2B sta in venti righe: vuole un file per gruppo, non per riga
    persona = [next((i for i in di_testo if pezzo in _radici(colonne[i]) and not (pezzo == "nom" and "cognom" in _radici(colonne[i]))), None) for pezzo in ("cognom", "nom")]
    if None not in persona:
        return sorted(persona) if diverse(persona) else []
    if sicure := [i for i in di_testo if lei and _dentro(lei, _radici(colonne[i])) or _COLONNA_NOME.fullmatch(colonne[i].strip())]:   # due opere con lo stesso titolo: non si sceglie un'altra colonna da soli
        return sicure[:1] if diverse(sicure[:1]) else []
    return next(([i] for i in di_testo if diverse([i])), [])


_UNA_COLONNA = (r"(?:(?:il|lo|la|i|gli|le|the|his|her|its|der|den|dem|die|das|le|el|o)\s{1,3}|l')?(?P<@>[^\W\d_][\w.]{1,24}(?:\s{1,3}(?:e|ed|di|del|della|and|of|und|et|y)\s{1,3}(?:il\s{1,3}|lo\s{1,3}|la\s{1,3}|l')?[^\W\d_][\w.]{1,24}|\s{1,3}dell'\s?[^\W\d_]{2,24}){0,2}?)")
_NOME_DETTO = re.compile(
    r"\b(?:con|col|usando|usa|metti|mettendo|with|using|use|mit|avec|con|com)\s{1,3}" + _UNA_COLONNA.replace("@", "a") + r"\s{1,3}(?:come|per|as|for|als|comme|como)\s{1,3}(?:(?:il|suo|the|its|de|do)\s{1,3}){0,2}(?:nome|titolo|names?|titles?|file\s?names?|(?:datei)?namen?|titel|nom|titre|nombre|t[íi]tulo)\b"
    r"|\b(?:chiam|nomin|intitol|battezz)\w{1,7}\s{1,3}(?:(?:ogni|il|lo|la|i|gli|le|ognun[oa]|ciascun[oa]|tutt[ie]|file|cartellin[oi]|etichett[ae]|sched[ae])\s{1,3}){0,3}(?:con|col|come|secondo)\s{1,3}" + _UNA_COLONNA.replace("@", "b") + r"(?=\s?[.,;:!?)]|\s{1,3}(?:e|ed|nella|dentro|sul|in)\s|\s{0,3}\Z)"
    r"|\bnome\s{1,3}(?:del|dei|di\s{1,3}ogni|di\s{1,3}ciascun)\s{1,3}(?:file|cartellin[oi]|document[oi])\s{0,3}(?:=|:|[eè]'?|sia|sar[aà]|deve\s{1,3}essere|dev'essere|con|come|uguale\s{1,3}a(?:l|lla)?)\s{0,3}" + _UNA_COLONNA.replace("@", "c") + r"(?=\s?[.,;:!?)]|\s{1,3}(?:e|ed)\s|\s{0,3}\Z)"
    r"|\b(?:named|called|titled|name\s{1,3}(?:it|them|each(?:\s{1,3}(?:one|file))?)|benannt|nomm[ée]\w{0,2}|nombrad[oa]s?|nomead[oa]s?)\s{1,3}(?:after|with|by|as|nach|d'apr[èe]s|avec|con|com|como)\s{1,3}" + _UNA_COLONNA.replace("@", "d") + r"(?=\s?[.,;:!?)]|\s{1,3}(?:and|in|into|und|et|y|e)\s|\s{0,3}\Z)", _I)


def _nome_detto(t: str) -> str:
    m = _NOME_DETTO.search(t)
    return next((" ".join(m[k].split()) for k in "abcd" if m[k]), "") if m else ""


_TUTTO = re.compile(r"(?i)\b(?:tutt[ie]\s{1,3}(?:i\s{1,3}(?:suoi\s{1,3})?dati|le\s{1,3}(?:sue\s{1,3})?(?:informazioni|colonne|voci))|i\s{1,3}suoi\s{1,3}dati|(?:i|coi)\s{1,3}dati\s{1,3}(?:della|di\s{1,3}quella)\s{1,3}riga|tutto\s{1,3}quello\s{1,3}che\s{1,3}c'\s?[eè]|"
                    r"all\s{1,3}(?:the\s{1,3}|its\s{1,3}|his\s{1,3}|her\s{1,3})?(?:details|data|columns|information|info)|allen\s{1,3}(?:daten|angaben)|toutes\s{1,3}les\s{1,3}(?:donn[ée]es|informations)|todos\s{1,3}los\s{1,3}datos|todos\s{1,3}os\s{1,3}dados)\b")
_COMINCIA = re.compile(r"(?i)(?<![\w'])(?:(?:e\s{1,3})?dentro(?:\s{1,3}(?:ci\s{1,3}(?:metti|scrivi|vanno|voglio|siano)|scrivi(?:ci)?|metti(?:ci)?))?|(?:con|coi|col)(?:\s{1,3}(?:dentro|sopra|scritt[oiae](?:\s{1,3}(?:sopra|dentro))?))?|(?:dove|in\s{1,3}cui|che)\s{1,3}(?:ci\s{1,3}(?:sia(?:no)?|metti|scrivi)|scrivi|metti|"
                       r"c'\s?[eè](?:\s{1,3}scritto)?|contenga(?:no)?|riporti(?:no)?)|contenent[ei]|scrivici|mettici|with|containing|showing|mit|avec|contenant|con|com)(?![\w'])\s{0,3}:?")
# «sempre in quella cartella», «lì dentro», «nella stessa cartella»: dice dove, non che cosa ci va scritto
_LI_DENTRO = re.compile(r"(?i),?\s{0,3}(?:(?<![\w'])e\s{1,3})?(?:(?:mett|salv|tien|lasci)\w{1,7}\s{1,3})?(?:sempre\s{1,3}|tutt[oie]\s{1,3}|poi\s{1,3}){0,2}(?<![\w'])(?:(?:in|nella|dentro(?:\s{1,3}(?:a|al|alla))?|accanto\s{1,3}a(?:ll')?)\s{0,3}(?:quella|questa|la\s{1,3}stessa|stessa|medesima)\s{1,3}(?:stessa\s{1,3})?cartella"
                        r"|l[iì]\s{1,3}(?:dentro|accanto|vicino|in\s{1,3}mezzo)|sempre\s{1,3}l[iì]|(?:in|into|to)\s{1,3}(?:the\s{1,3}same|that(?:\s{1,3}same)?|this)\s{1,3}folder|(?:im\s{1,3}selben|in\s{1,3}(?:demselben|diesem|denselben))\s{1,3}ordner|dans\s{1,3}(?:le\s{1,3}m[êe]me|ce)\s{1,3}dossier"
                        r"|en\s{1,3}(?:la\s{1,3}misma|esa|esta)\s{1,3}carpeta|n(?:a\s{1,3}mesma|essa|esta)\s{1,3}pasta)(?![\w'])")
_UN_POSTO = re.compile(rf"(?i),?\s{{0,3}}(?:(?<![\w'])e\s{{1,3}})?(?:(?:mett|salv|tien|port)\w{{1,7}}\s{{1,3}}(?:tutt[ie]\s{{1,3}})?|save\s{{1,3}}(?:it|them)\s{{1,3}}|put\s{{1,3}}(?:it|them)\s{{1,3}})?(?:{dove_scriverlo._IN}\s{{1,3}}{dove_scriverlo._UNA_CARTELLA}{dove_scriverlo._CHIAMATA}\s{{1,3}}(?:«[^»\n]{{1,80}}»|\"[^\"\n]{{1,80}}\"|“[^”\n]{{1,80}}”|[^\s,.;:]{{1,40}}(?:\s[A-ZÀ-Þ0-9][^\s,.;:]{{0,30}}){{0,5}})"
                       rf"|(?:sul(?:la)?|nel(?:la)?|nei|on|auf|im|sur|dans|en|no|na)\s{{1,3}}(?:(?:mio|mia|miei|my|the|meinem?|mon|mes|el|mi)\s{{1,3}})?(?:{dove_scriverlo._NOTE})\b)(?:,\s{{0,3}}che\s{{1,3}}(?:[eè]'?|c'\s?[eè]'?|sta|esiste)(?:\s{{1,3}}gi[aà])?(?:\s{{1,3}}l[iì])?)?")
_QUANTE_RIGHE = re.compile(r"(?i)\b(?P<n>\d|due|tre|quattro|cinque|sei|sette|otto|two|three|four|five|six|seven|eight|zwei|drei|vier|f[üu]nf|sechs|deux|trois|quatre|cinq|dos|cuatro|cinco|seis|duas|tr[êe]s)\s{1,3}(?:righe|lines|zeilen|lignes|l[íi]neas|linhas)\b")
_NUMERI = {**{str(n): n for n in range(1, 10)}, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "zwei": 2, "drei": 3, "vier": 4, "funf": 5, "sechs": 6,
           "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "dos": 2, "cuatro": 4, "cinco": 5, "seis": 6, "duas": 2, "tres": 3}
_SI_BUTTA = re.compile(r"(?i)\A(?:(?:e|poi|tutt[ie]|mett\w{1,6}|salv\w{1,6}|save|put|them|it|un[oa]\s{1,3}(?:per|sotto)\s{1,3}(?:riga|l'altr[oa])|(?:ognun[oa]|ciascun[oa])\s{1,3}(?:su|in)\s{1,3}una\s{1,3}riga|a\s{1,3}capo|un[oa]?\s{1,3}(?:(?:file|foglio|documento)\s{1,3})?(?:per|a)\s{1,3}(?:file|foglio|documento|ognun[oa]|ciascun[oa]|testa)|ognun[oa]\s{1,3}nel\s{1,3}suo(?:\s{1,3}file)?|separat[ie]|one\s{1,3}(?:each|per\s{1,3}(?:file|page|member|person))|(?:in|nell')\s?(?:quest'?\s?)?ordine|one\s{1,3}per\s{1,3}line|"
                        r"basta|e\s{1,3}basta|nient'altro|solo\s{1,3}questo|please|per\s{1,3}favore|grazie|ecc\.?|eccetera)\s{0,3})*\Z")


def _voci(v: dict, t: str) -> list[str] | None:
    """Che cosa va scritto dentro, con le parole dell'utente: «titolo», «autore». None = non l'ha detto. ["*"] = tutta la riga."""
    togli = lambda x: _UN_POSTO.sub(" ", _LI_DENTRO.sub(" ", _NOME_DETTO.sub(" ", x)))  # noqa: E731
    pezzi = [togli(t[v["dopo"]:v["a"]])]
    seguente = next((x for x in _frasi(t) if x[0] >= v["a"]), None)   # «Dentro ci voglio il nome e la quota.»
    if seguente and re.match(r"(?i)\s{0,3}(?:e\s{1,3})?(?:(?:in|su)\s{1,3}(?:ognun[oa]|ciascun[oa]|ogni\s\w{1,20})\s{1,3})?(?:dentro|ci\s{1,3}(?:voglio|vorrei|vanno|metti|scrivi)|scrivici|mettici|(?:ognun[oa]|ciascun[oa]|ogni\s\w{1,20})\s{1,3}(?:deve|avr[aà]|ha|con)|"
                              r"(?:deve|devono)\s{1,3}(?:contenere|esserci)|each\s{1,3}(?:one\s{1,3}|file\s{1,3}|card\s{1,3})?(?:should|must|has)|inside)", t[seguente[0]:seguente[1]]):
        pezzi.append(re.sub(r"(?i)\A.{0,40}?\b(?:dentro|contenere|esserci|voglio|vorrei|vanno|metti(?:ci)?|scrivi(?:ci)?|deve|avr[aà]|ha|have|has|contain|include|inside)\b\s{0,3}(?:ci\s{1,3}(?:voglio|vorrei|vanno|metti|scrivi)\s{1,3})?", " con ", togli(t[seguente[0]:seguente[1]]), count=1))
    for x in pezzi:
        if _TUTTO.search(x):
            return ["*"]
        righe = _QUANTE_RIGHE.search(x)
        if ":" in x:
            dentro = x.rsplit(":", 1)[1]
        elif m := _COMINCIA.search(x):
            dentro = x[m.end():]
        else:
            continue
        voci = [" ".join(re.sub(r"\A\s*[-•*]\s", "", y).split()).strip(" .!?;:()\"«»") for y in re.split(r"[,;\n+&]|(?<!\w)(?:e|ed|and|und|et|y|poi|then|puis)(?!\w)", re.sub(r"[^\s,;«»()]{1,80}\.(?:xlsx?|csv|ods|docx?|txt|pdf)\b", " ", dentro))]
        voci = [y for y in voci if y and not _SI_BUTTA.match(y)]
        if voci:
            return None if righe and _NUMERI.get(liscio(righe["n"])) not in (None, len(voci)) else voci[:12]
    return None


def _quali_colonne(voci: list[str] | None, colonne: list[str], nome: list[int]) -> list[tuple[str, list[int]]] | None:
    """[(come si chiama, le colonne)] nell'ordine detto dall'utente. None = una non si abbina: quel testo lo deve scrivere l'AI."""
    if not voci:
        return None
    if voci == ["*"]:
        return [(c, [i]) for i, c in enumerate(colonne) if not _NUMERO_D_ORDINE.fullmatch(c.strip())]
    fuori, usate = [], set()
    for x in [x for x in voci if _colonna(x, colonne) is None and not _IL_NOME.fullmatch(x) and 2 <= len(x.split()) <= 5]:   # «con nome telefono e quota»: le virgole non le mette nessuno
        if all(_IL_NOME.fullmatch(y) or _colonna(y, colonne) is not None for y in x.split()):
            voci = [z for y in voci for z in (x.split() if y == x else [y])]
    cognome = any(_radici(x) == {"cognom"} for x in voci)
    for x in voci:
        i = _colonna(x, colonne)
        if _IL_NOME.fullmatch(x) and (i is None or len(nome) > 1 and i in nome and not cognome):   # «nome», e nel foglio c'e' «Alunno», o «Cognome» e «Nome»
            quali = list(nome)
        elif i is None:
            return None
        else:
            quali = [i]
        if set(quali) & usate or len(x.split()) > 6:
            return None
        usate |= set(quali)
        fuori.append((colonne[quali[0]] if len(quali) == 1 else x[:1].upper() + x[1:], quali))
    return fuori


# ------------------------------------------------------------------ il dato che manca

_VUOTO = re.compile(r"(?i)\A(?:|[-–—_.?!/]{1,6}|n\.?\s?d\.?|n\.?/?a\.?|n\.?\s?c\.?|(?:non|not|no)\s(?:not[oa]|disponibil[ei]|pervenut[oa]|(?:lo\s)?so|si\ssa|known|available|disponible)|(?:da|to be|por|a|[àa])\s(?:chiedere|definire|sapere|verificare|confermare|inserire|completare|stabilire|decidere|"
                    r"vedere|compilare|misurare|confirmed|defined|asked|checked|definir|confirmar|preguntar|d[ée]finir|demander|confirmer)|boh|manca(?:nte|no)?|sconosciut[oa]|ignot[oa]|vuot[oa]|chiedere|tbd|tbc|unknown|missing|empty|unbekannt|fehlt|offen|inconnue?|manquante?|desconocid[oa]|falta|desconhecid[oa]|vazio)\s?[?.!]{0,3}\Z")
_TRATTINO = re.compile(r"\A[-–—_./]{1,6}\Z")
_SE = r"(?:se|quando|dove|a\s{1,3}chi|chi|quell[eiao]|if|when|where|wenn|falls|si|quand|cuando|donde)"
_MANCA = r"(?:manc\w{1,5}|non\s{1,3}(?:c'\s?[eè]'?|ci\s{1,3}sono|ha|hanno|(?:[eè]'?|sono)\s{1,3}(?:scritt|indicat|segnat)\w{1,2})|(?:[eè]'?|sono)\s{1,3}vuot[oaei]|(?:is|are)\s{1,3}(?:missing|empty|blank|not\s{1,3}there)|missing|lacks?|fehl(?:t|en)|leer|manque(?:nt)?|falta[n]?|est[áa]n?\s{1,3}vac[íi][oa]s?|vazi[oa]s?)"
_SE_MANCA = re.compile(rf"(?<![\w']){_SE}\b[^.;!?\n]{{0,90}}?\b{_MANCA}\b", _I)
_NON_FARLO = re.compile(r"\bnon\s{1,3}(?:(?:lo|la|li|le|me\s{1,3}l[oaie])\s{1,3})?(?:far|prepar|scriv|crea|mett|serv|vogli|gener)\w{0,6}|\bsalt(?:a|al[oaie]|are|arl[oaie])\b|\blascia(?:l[oaie])?\s{1,3}(?:stare|perdere|fuori)\b|\bniente\s{1,3}(?:file|cartellin|etichett|sched|bigliett|promemoria)\w{0,2}|"
                        r"\b(?:skip|leave\s{1,3}(?:it|them|that\s{1,3}one)?\s{0,3}out)\b|\b(?:don't|do\s{1,3}not)\s{1,3}(?:make|create|write|do)\b|\b(?:nicht|keine?n?)\s{1,3}(?:\w{1,20}\s{1,3})?(?:mach|erstell|schreib)\w{0,3}|[üu]berspring\w{0,3}|\bne\s{1,3}(?:l[ea]s?\s{1,3})?(?:fais|cr[ée]e|[ée]cris)\w{0,3}\s{1,3}pas\b|\bsaute\w{0,3}|"
                        r"\bno\s{1,3}(?:l[oa]s?\s{1,3})?(?:hagas|crees|escribas)\b|\bs[áa]lt[ae]\w{0,3}|\bn[ãa]o\s{1,3}(?:[oa]s?\s{1,3})?(?:fa[çc]a|crie|escreva)\b|\bpule\b", _I)
_UN_DATO = re.compile(r"(?i)\b(?:qualche|un|uno|una|alcun[oi]?|qualsiasi|any|some|a|irgendein\w{0,2}|une|alg[úu]n|algum)\s{1,3}(?:(?:di\s{1,3})?(?:quest[ie]|loro|of\s{1,3}(?:these|them))\s{0,3})?(?:dat[oi]|cos[ae]|informazion[ei]|cas(?:ella|o)|campo|piece|detail|field|value|thing|angabe|donn[ée]e|dato|dado|valor)|\bqualcosa\b|\bsomething\b|\banything\b|\betwas\b|\bquelque\s{1,3}chose\b|\balgo\b")


def _se_manca(t: str, colonne: list[str], voci: list[tuple[str, list[int]]]) -> dict | None:
    """«Se manca la tecnica non farlo: scrivilo in mancanti.txt» → {"colonne": quali contano, "file": dove si segnano, "da", "a": dove l'ha detto}. None = non ne ha parlato."""
    frasi, file = _frasi(t), [(f, i) for f, _s, i, _f in da_un_file.nomi(t) if f.lower().endswith((".txt", ".md"))]
    for n, (da, a) in enumerate(frasi):
        if not (m := _SE_MANCA.search(t, da, a)):
            continue
        no = _NON_FARLO.search(t, da, a)
        if n + 1 < len(frasi) and (not no or not any(da <= i < a for _f, i in file)):   # «Se manca il telefono non farla. Segnala chi e' in mancanti.txt.»
            dopo = frasi[n + 1]
            if no and any(dopo[0] <= i < dopo[1] for _f, i in file) or not no and (no := _NON_FARLO.search(t, *dopo)):
                a = dopo[1]
        if not no:
            continue
        fin_li = min([a, m.end() + 80, *([no.start()] if no.start() > m.end() else []), *(x.start() for x in re.finditer(":", t[:a]) if x.start() > m.end())])
        quali = set()
        if not _UN_DATO.search(t[m.start():fin_li]):
            for x in re.split(rf"(?i)[,:]\s|\s(?:e|ed|o|oppure|or|and|oder|und|ou|et|y)\s|\b{_MANCA}\b", t[m.start():fin_li]):
                if (i := _colonna(re.sub(rf"(?i)\A\s*{_SE}\b", " ", x), colonne)) is not None and any(i in c for _n, c in voci):
                    quali.add(i)
        suoi = {re.split(r"[\\/]", f)[-1] for f, i in file if da <= i < a}
        return {"colonne": quali or {i for _n, c in voci for i in c}, "file": suoi.pop() if len(suoi) == 1 else "", "da": da, "a": a}
    return None


_MANCA_A = {"en": "missing: {}", "de": "fehlt: {}", "fr": "il manque : {}", "es": "falta: {}", "pt": "falta: {}"}


def _che_manca(quali: list[str], t: str, lingua: str) -> str:
    """«manca la tecnica», «mancano le misure»: con l'articolo che ha usato lui."""
    if lingua in _MANCA_A:
        return _MANCA_A[lingua].format(", ".join(q.lower() for q in quali))
    detti = []
    for q in quali:
        m = next((m for m in re.finditer(r"(?i)(?<![\w'])(?P<art>il|lo|la|i|gli|le|l')\s{0,3}(?P<x>[^\W\d_]{3,30})", t) if _dentro({_radice(m["x"])}, _radici(q))), None)
        detti.append((f"{m['art'].lower()}{'' if m['art'].endswith(chr(39)) else ' '}{m['x'].lower()}", m["art"].lower() in ("i", "gli", "le")) if m else (f"«{q}»", False))
    return ("mancano " if len(detti) > 1 or detti[0][1] else "manca ") + ", ".join(d for d, _p in detti[:-1]) + (" e " if len(detti) > 1 else "") + detti[-1][0]


# ------------------------------------------------------------------ come si scrive un dato

_SOLDI = re.compile(r"(?i)prezz|import|quota|quote|cost|total|€|euro|tariff|affitt|\bprice|amount|\bfees?\b|preis|betrag|prix|montant|precio|valor")
_SI_NO = {"it": ("sì", "no"), "en": ("yes", "no"), "de": ("ja", "nein"), "fr": ("oui", "non"), "es": ("sí", "no"), "pt": ("sim", "não")}


def _dato(x: str, colonna: str, lingua: str) -> str:
    """Come lo scriverebbe una persona: «2026-03-31 00:00:00» → «31/03/2026», «12.5» → «12,50» se sono soldi."""
    x = " ".join(str(x).split())
    if m := re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)(?: (\d\d:\d\d)(?::\d\d(?:\.\d+)?)?)?", x):
        giorno = f"{m[1]}-{m[2]}-{m[3]}" if lingua == "en" else f"{m[3]}{'.' if lingua == 'de' else '/'}{m[2]}{'.' if lingua == 'de' else '/'}{m[1]}"
        return giorno + (f" {m[4]}" if m[4] and m[4] != "00:00" else "")
    if x in ("True", "False"):
        return _SI_NO.get(lingua, _SI_NO["it"])[x == "False"]
    if re.fullmatch(r"-?\d+(?:\.\d+)?", x):
        soldi, x = bool(_SOLDI.search(colonna)), re.sub(r"\.0+\Z", "", x)
        x = f"{float(x):.2f}" if soldi and "." in x and len(x.rpartition(".")[2]) <= 2 else x
        return (x if lingua == "en" else x.replace(".", ",")) + (" €" if "€" in colonna or re.search(r"(?i)\bin euro\b", colonna) else "")
    return x


def _chiave(nome) -> str:
    """Lo stesso nome senza badare a maiuscole, accenti e segni: «E adesso?» e «E adesso»."""
    return re.sub(r"[\W_]+", "", liscio(str(nome or "")))


def _parole(nome) -> frozenset:
    return frozenset(re.findall(r"[^\W_]+", liscio(str(nome or ""))))


def _nome_file(nome: str, tipo: str) -> str:
    pulito = copie_inutili.nome_pulito(re.sub(r"\s{0,3}[\\/]\s{0,3}", "-", nome).strip(" .")[:120].strip() + "." + tipo)
    return pulito if _chiave(pulito.rpartition(".")[0]) else ""


_DEL_FILE = frozenset("cartellino etichetta scheda biglietto bigliettino segnaposto targhetta foglietto badge promemoria nota file testo documento di del della dello dell il lo la l per n nr num numero opera quadro label card tag text for of the etikett datei fiche etiqueta tarjeta "
                      "ficha ok nuovo nuova definitivo bozza copia".split())


def presenti(righe: dict[str, dict], file: list[str]) -> dict[str, str]:
    """{riga: il suo file} fra quelli della cartella. Prima quelli che si chiamano uguale; poi «cartellino Mare d'inverno.txt», «1 - Mare d'inverno.txt». «Vento del nord.txt» non e' quello di «Vento»."""
    liberi, fuori = list(dict.fromkeys(file)), {}
    for f in list(liberi):
        if (k := _chiave(f.rpartition(".")[0] or f)) in righe:
            fuori.setdefault(k, f)
            liberi.remove(f)
    for k, r in righe.items():
        sue = _parole(r["nome"])
        if k not in fuori and sue and (f := next((f for f in liberi if sue <= (x := _parole(f.rpartition(".")[0])) and all(y in _DEL_FILE or y.isdigit() for y in x - sue)), "")):
            fuori[k] = f
            liberi.remove(f)
    return fuori


# ------------------------------------------------------------------ tutto insieme

_LASCIALI = re.compile(r"\b(?:lasci\w{0,5}|tien\w{1,4}|salt\w{1,4}|non\s{1,3}(?:l[oaie]\s{1,3})?(?:tocc|cambi|rif|modific|riscriv|sovrascriv)\w{0,6}|come\s{1,3}(?:sono|stanno)|com'\s?[eè]|leave|keep|skip|(?:don't|do\s{1,3}not)\s{1,3}(?:touch|change|overwrite|rewrite)|as\s{1,3}(?:they|it)|"
                       r"lass\w{0,3}|nicht\s{1,3}(?:[äa]nder|anfass|[üu]berschreib)\w{0,3}|laiss\w{1,3}|ne\s{1,3}(?:les\s{1,3}|le\s{1,3}|la\s{1,3})?(?:touche|change|modifie)\w{0,2}|d[ée]ja\w{0,3}|deix\w{1,4}|no\s{1,3}(?:l[oa]s?\s{1,3})?(?:toques|cambies)|n[ãa]o\s{1,3}(?:mex|toque|mude)\w{0,3})\b", _I)
_SE_ALTRO = re.compile(r"(?<![\w'])(?:se\s{1,3}(?!puoi\b|riesci\b|ti\b|hai\b|vuoi\b|possibile\b|serve\b|non\s{1,3}(?:capisci|trovi|riesci|sai|ti)\b)|if\s{1,3}(?!you\b|possible\b|needed\b|there's\s{1,3}any)|wenn\s{1,3}(?!du\b|m[öo]glich)|si\s{1,3}(?!tu\b|puedes\b|possible\b)(?=(?:il|elle|un|une|una|el|la|le)\b))", _I)
# «per ogni opera della mostra», «di soci.xlsx», «che trovi nel foglio»: sono tutte. «Per ogni vino rosso», «per ogni socio in ritardo», «per ogni alunno con allergie»: solo alcune.
_TUTTE_LORO = re.compile(r"(?i)\s{0,3}(?:(?:che\s{1,3}(?:trovi|vedi|c'\s?[eè]|[eè]'?|sta|compare|leggi)|presente|elencat[oa]|scritt[oa]|segnat[oa]|indicat[oa]|you\s{1,3}find|listed|that's|which\s{1,3}is)\s{1,3})?(?:di|del|dello|della|dell'|dei|degli|delle|in|nel|nello|nella|nell'|nei|sul|sullo|sulla|sull'|da|dal|dalla|dall'|of|from|on|the|aus|von|vom|der|im|auf|"
                         r"de|des|du|dans|la|le|las|los|en|do|dos|das|na|no)(?=[\s'])")
_LA_LISTA = frozenset("elenc list fogli file tabell riga righ sheet tabl hoja planilh tabel lista present quest quell mio mia miei my this allegat seguent".split())
_FIN_QUI = re.compile(r"(?i)(?<![\w'])(?:un[oa]?|un'|an?(?=\s{1,3}(?:\w{1,15}\s{1,3})?\Z)|one|eine?n?|une|uma?|mi|ci|vorrei|voglio|dev\w{1,3}|serv\w{1,4}|vuole|ti\s{1,3}chiedo|i|we|you|please|ich|je|quiero|necesito|quero|preciso|dentro|metti\w{0,3}|scriv\w{1,5})(?![\w'])|(?<![\w'])un'")


# «Fanne solo due, di prova», «i morosi no», «quelli che hanno già pagato lasciali stare»: non tutte le righe, e quali qui non si sa: l'app tace (27/12/2026).
# «Mi raccomando, non saltarne nessuno», «niente file Word», «me ne servono sei» quando sono sei: tutte le righe. Quelle frasi si tolgono prima di guardare, se no l'app non completa piu' quello che l'AI dimentica.
_QUANTI_SONO = {**{p: n for n, p in enumerate("zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove venti".split())},
           **{p: n for n, p in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}, "una": 1}
_QUANTE = r"(?P<n>\d{1,3}|" + "|".join(_QUANTI_SONO) + r")(?!\w)(?!\s{1,3}(?:rig|dat[oi]|parol|colonn|cos[ae]|voc[ei]|cartell|punti|lines?|words?|copi|per\s{1,3}un))"
_DI_TUTTE = re.compile(r"\b(?:non|senza|don't|do\s{1,3}not|without|not)\s{1,3}(?:[^\W\d_]{2,14}\s{1,3}){0,3}?(?:nessun\w{0,2}|any(?:one|body)?|altr\w{1,2}|errori?|doppi\w{0,2}|domande|anything|unic[oa]|insieme|a\s{1,3}caso|sul|sulla|nel|nella|in|serve\s{1,3}che|per\s{1,3}forza)\b|"
                       r"\b(?:nessun[oa]|nobody)\s{1,3}esclus[oa]\b|\bniente\s{1,3}(?:altro|file\s{1,3}(?:word|pdf|excel)|word|pdf|excel|intestazion\w|titol\w|color\w)\b|\b(?:word|pdf|excel)\s{1,3}no\b|\bdi(?:rei\s{1,3}di)?\s{1,3}no\s{1,3}a[il]?\b|"
                       r"[^\s«»\"“”,;()]{1,60}\.\w{2,4}\s{1,3}(?:lascia|non\s{1,3}(?:l[oa]\s{1,3})?tocca)\w{0,3}(?:\s{1,3}stare)?|\b(?:il|lo|l')\s?(?:foglio|elenco|excel)\s{1,3}(?:lascial[oa](?:\s{1,3}stare)?|non\s{1,3}toccarl[oa])|\bgli\s{1,3}altri\s{1,3}file\b[^.;]{0,60}|\bno\s{1,3}need\b[^.;]{0,60}|"
                       r"\bnon\s{1,3}scriver\w\s[^.;]{0,40}\b(?:davanti|sopra|sotto)\b|\btutt[ie]\s{1,3}e\s{1,3}\w{3,9}\b[^.;]{0,30}", _I)
_TANTE = re.compile(rf"\b(?:sol(?:o|tanto|amente)|only|just|giusto|intanto|ne|almeno|al\s{{1,3}}massimo|at\s{{1,3}}most|pi[uù]\s{{1,3}}di|fermat[ei]\s{{1,3}}a|bast(?:a|ano)|primi|prime|ultimi|ultime|first|last|fanne|fammene|preparane|preparamene|scrivine|scrivimene|creane|"
                    rf"comincia\s{{1,3}}(?:con|da)|(?:vedere|provane|provarne|vederne)|per\s{{1,3}}i|(?:ne|me\s{{1,3}}ne)\s{{1,3}}[^\W\d_]{{3,12}})\s{{1,3}}(?:(?:solo|soltanto|intanto|i|le|gli|il|la|the)\s{{1,3}}){{0,2}}{_QUANTE}|\b{_QUANTE.replace('?P<n>', '?P<m>')}\s{{1,3}}(?:di|per|come)\s{{1,3}}prova\b", _I)
_NON_TUTTE = re.compile(r"\b(?:un\s{1,3}paio|la\s{1,3}met[aà]|qualcun[oa](?!\s{1,3}(?:c'|l'ho|lo\s{1,3}ho))|alcun[ie]\s{1,3}(?:e\s{1,3})?basta|poch[ie]|a\s{1,3}few|a\s{1,3}couple(?!\s{1,3}myself))\b|\b(?:solo|intanto|only)\s{1,3}(?:il\s{1,3}prim[oa]|la\s{1,3}prima|the\s{1,3}first)\b|\bintanto\s{1,3}(?:il|la)\s{1,3}prim[oa]\b|\bfermat[ei]\s{1,3}(?:dopo|a|al|alla|qui)\b|\be\s{1,3}poi\s{1,3}fermat[ei]\b|"
                        r"\b(?:(?:gli|le)\s{1,3}altr[ie]|il\s{1,3}resto)\s{1,3}(?:dopo|domani|no|pi[uù]\s{1,3}(?:avanti|tardi))\b|\bthe\s{1,3}(?:rest|others)\s{1,3}(?:later|tomorrow)\b|\bnot\s{1,3}(?:for|the)\b|\bnon\s{1,3}(?:per|a|ai|agli|alle|al|alla|allo)\s{1,3}|\bnon\s{1,3}tutt[ie]\b|\be\s{1,3}(?:basta|nessun\s{1,3}altro)\b|\bdi\s{1,3}(?:loro|quelli|quelle)\b|\bda\s{1,3}parte\b|"
                        r"\b(?:togli|escludi|salta|lascia\s{1,3}(?:perdere|stare|fuori)|skip|leave\s{1,3}out|parl(?:o|iamo)\s{1,3}(?:di|dei|delle|degli|solo)|mi\s{1,3}interess\w{1,4}|esclus[ieao])(?:l[oaie]|gli)?\b|\b(?:saltal|toglil|toglietel|escludil|lasciaquell)[oaie]\b|\blascial[oaie]\s{1,3}(?:stare|perdere|fuori)\b|\bnon\s{1,3}(?:(?:li|le|lo|la)\s{1,3})?(?:fare|farl[ieoa]|mandarl[ieoa]|contano?|vogli[oa]|mi\s{1,3}interess\w{1,4})\b|"
                        r"\b(?:chi|coloro|whoever|who|those)\b|\bdove\b[^.;]{1,40}\b(?:[eè]|c'[eè])\s|\bla\s{1,3}colonna\b|\b(?:übersprin\w{1,3}|lass\s{1,3}weg|laisse-les|d[ée]jalos|d[ée]jalas)\b", _I)
_LORO_HANNO_GIA = re.compile(r"\b(?:chi|quell[ie]\s{1,3}che|soci\s{1,3}che|tre|due|uno|alcun[ie])\b[^.;]{0,30}?(?:hanno|ha)\s{1,3}gi[aà]\b|\bl'hanno\s{1,3}gi[aà]\b|\balready\s{1,3}(?:paid|sold|left|cancel\w{2,6})\b|\bgi[aà]\s{1,3}(?:pass\w{1,4}\s{1,3}(?:in|a|da)|mess[ie]\s{1,3}in|fatt[ie]\s{1,3}fuori|a\s{1,3}posto|pag\w{2,4}|in\s{1,3}regola)\b", _I)   # l'hanno fatto loro, non e' un file dell'utente


def _n(m) -> int:
    n = (m["n"] or m["m"]).lower()
    return int(n) if n.isdigit() else _QUANTI_SONO[n]


def _toglie_righe(frase: str, colonne: list[str], righe: list[list[str]], v: dict) -> bool:
    """Questa frase vuole meno righe di quelle dell'elenco?"""
    resto = _DI_TUTTE.sub(" ", frase)
    for m in _TANTE.finditer(resto):
        if _n(m) != len(righe):
            return True
    if _NON_TUTTE.search(resto):
        return True
    dette = {liscio(c) for c in colonne}
    if any(liscio(m[1]).split()[-1] not in {p for c in dette for p in c.split()} for m in re.finditer(r"\b([^\W\d_]{3,30}(?:\s{1,2}[^\W\d_]{2,20}){0,2})\s{1,3}no\b(?=\s{0,3}(?:[.!,;:)]|\Z))", resto)):   # «i morosi no»; «le misure no» e' una colonna
        return True
    liscia = f" {liscio(resto)} "
    return not re.search(r"\s(?:e|sono|si\s(?:scrive|chiama))\s(?!gia\b|a\sposto\b|in\sregola\b|fuori\b)", liscia) and any(len(x := liscio(r[i])) > 3 and " " in x and f" {x} " in liscia for r in righe[:RIGHE] for i in range(min(3, len(r))))   # «Anna Verdolini la faccio io»


# In inglese a copie_inutili basta «already»: «skip the ones already sold» sono righe dell'elenco. Sono file gia' fatti se la frase lo dice.
_ALREADY = re.compile(r"\balready\b", _I)
_FATTI_DAVVERO = re.compile(r"\b(?:made|done|did|wrote|written|created|prepared|saved|printed|there|exist\w{0,3}|ready|finished)\b", _I)


def _condizioni(v: dict, t: str, colonne: list[str], righe: list[list[str]], manca: dict | None, dove: str = "") -> bool:
    """C'e' una condizione che qui non si capisce: «solo i quadri a olio», «per ogni socio che non ha pagato», «per ogni vino rosso», «quelli che hanno gia' pagato lasciali stare»."""
    dei_file = {x.strip() for x in copie_inutili.lasciali(t)}   # «qualche cartellino l'ho gia' scritto io: quelli lasciali come sono»: parla dei file che ci sono gia'
    for da, a in _frasi(t):
        frase = t[da:a]
        suoi, lascia = frase.strip() in dei_file and not (_ALREADY.search(frase) and not _FATTI_DAVVERO.search(frase)) and not _LORO_HANNO_GIA.search(frase), bool(_GIA.search(frase) and _LASCIALI.search(frase))
        if manca and manca["da"] <= da < manca["a"] or suoi and lascia:   # quelle gia' capite: il dato che manca, e i file che ha gia' fatto lui
            continue
        coda = frase if (da, a) != (v["da"], v["a"]) else t[max(da, min(v["dopo"], a)):a]   # nella frase della richiesta conta quello che viene dopo la cosa da scrivere: «…e quota, ma non per chi ha disdetto»
        if not suoi and (_toglie_righe(coda, colonne, righe, v) or coda != frase and any(_n(m) != len(righe) for m in _TANTE.finditer(_DI_TUTTE.sub(" ", frase)))):   # «quelli che hanno gia' pagato lasciali stare», «le vendute saltale», «fanne solo due». Sei soci, sei promemoria, anche per chi aveva pagato
            return True
        if _SE_ALTRO.search(frase) and not _SE_MANCA.search(frase):
            return True
        for m in _CONDIZIONE.finditer(frase):
            dopo = re.match(r"\s{0,3}(?:(?:il|lo|la|i|gli|le|l')\s{0,3})?(?P<x>[^\W\d_]{2,30})", frase[m.end():])
            if re.match(r"(?i)sol", m[0]) and dopo and _colonna(dopo["x"], colonne) is not None:   # «solo il titolo e l'autore»: che cosa ci va, non quali
                continue
            return True
    resto = re.sub(r"[^\s,;«»()]{1,80}\.\w{2,5}\b", " ", t[v["resto"][0]:v["resto"][1]])   # «di classe.xlsx»: il nome del file non e' una condizione
    resto = re.split(r"[,.;:!?(\n]", _UN_POSTO.sub(" ", _LI_DENTRO.sub(" ", _NOME_DETTO.sub(" ", resto))))[0]
    if v["prima"]:   # «un file per ogni alunno con nome e classe»: quello che ci va dentro. «Un file per ogni alunno con allergie»: non si sa
        dentro = _COMINCIA.search(resto)
        una = re.findall(r"[^\W\d_]{2,}", resto[dentro.end():]) if dentro else []
        if len(una) == 1 and v["dopo"] <= v["resto"][0] + dentro.start() and not (len(dette := _voci(v, t)) > 1 and liscio(una[0]) in liscio(dette[0]) and not re.search(rf"(?i){re.escape(una[0])}\s{{0,3}},\s{{0,3}}(?:e\s{{1,3}})?(?:con|with|mit|avec|com)\b", t[v["resto"][0]:v["resto"][1]])):
            return True   # «con nome, annata e prezzo» invece e' un elenco: alla virgola non finisce
        resto = resto[:dentro.start()] if dentro else resto
    resto = resto[:min([len(resto), *(m.start() for m in (_FIN_QUI.search(resto), dove_scriverlo._FA.search(resto)) if m)])]
    if not resto.strip():
        return False
    if re.search(r"(?i)\b(?:non|senza|not|without|ohne|sans|sin|sem)\b", resto) or not _TUTTE_LORO.match(resto) and _radici(resto) - _LA_LISTA:
        return True
    sue = {p for p in _radici(resto) if len(p) >= 3} - _LA_LISTA
    di_chi, sigle = {_radice(m[1]) for m in re.finditer(r"\b(?:di|de|von|of|from|da)\s{1,3}([A-ZÀ-Þ]\w{1,30})", resto)}, {x.lower() for x in re.findall(r"\w*\d\w*", resto)}
    if re.match(r"(?i)\s{0,3}in\s", resto) and sue or di_chi - _radici(dove) or sigle - set(re.findall(r"\w+", dove.lower())):   # «in ritardo», «di Roma», «di 2B», se non si chiama cosi' l'elenco
        return True
    scritte = {_radice(p) for r in righe[:RIGHE] for c in r for p in re.findall(r"[^\W\d_]{3,30}", c[:200])} if sue else set()
    return any(any(_stessa(p, q) for q in scritte) or any(_dentro({p}, _radici(c)) for c in colonne) for p in sue)


_RIFALLI = re.compile(r"\b(?:sovrascriv\w{1,4}|sostitui\w{1,7}|rimpiazz\w{1,5}|rifa(?:i|lli|lle|llo|lla|re|rli|rle|mmi|mmeli|mmele)|aggiorna(?:li|le|lo|la|re|rli|rle)?|overwrite|replace|redo|update|[üu]berschreib\w{0,3}|ersetz\w{0,3}|remplace\w{0,2}|[ée]crase\w{0,2}|"
                      r"reemplaz\w{1,4}|sobrescrib\w{1,4}|substitu\w{1,4})\b", _I)   # «quelli vecchi rifalli»: qui quelli che ci sono restano come sono, e allora non e' per me


def pronta(chiesto, letti: dict[str, str]) -> dict | None:
    """Che cosa c'e' da fare con questo elenco: {"dove": l'elenco, "righe": {chiave: {"nome", "file", "testo", "manca"}}, "mancanti": il file, "pronte": i testi li fa l'app}. None = non e' questo elenco, o non si capisce."""
    v, t = vuole(chiesto), _pari(chiesto)
    if not v or _RIFALLI.search(t):
        return None
    nominati = [re.split(r"[\\/]", f)[-1].lower() for f, _s, _i, _f in da_un_file.nomi(t) if not f.lower().endswith((".txt", ".md"))]
    lingua = fatto_lingue.lingua(t) or "it"
    buone = []
    for dove, testo in letti.items():
        solo = re.split(r"[\\/]", dove)[-1].lower()
        if nominati and not any(solo == n or solo.endswith(" " + n) or n.endswith(" " + solo) for n in nominati):
            continue
        for foglio, colonne, righe in tabelle(testo, dove):
            nome = _colonne_del_nome(v, t, colonne, righe)
            voci = _quali_colonne(_voci(v, t), colonne, nome) if nome else None
            suo = v["unita"] and _dentro({_radice(v["unita"])}, frozenset().union(_radici(foglio), _radici(solo.rpartition(".")[0]), *map(_radici, colonne)))   # «una scheda per socio», e l'elenco e' dei soci
            if nome and (suo or voci and (len(voci) > 1 or voci == ["*"]) or nominati and not v["debole"]):
                buone.append((dove, foglio, colonne, righe, nome, voci))
    piene = [b for b in buone if b[5]]
    suoi = [b for b in (piene or buone) if v["unita"] and _dentro({_radice(v["unita"])}, _radici(b[1]))]   # il foglio «Opere», se ce ne sono altri
    scelte = suoi if len(suoi) == 1 else piene or buone
    if len(scelte) != 1:
        return None
    dove, foglio, colonne, righe, nome, voci = scelte[0]
    manca = _se_manca(t, colonne, voci or [(c, [i]) for i, c in enumerate(colonne)])
    if _condizioni(v, t, colonne, righe, manca, f"{dove} {foglio}"):
        return None
    altro = "".join(t[a:b] for a, b in _frasi(t) if not (manca and manca["da"] <= a < manca["a"]) and (a, b) != (v["da"], v["a"]) and not (_GIA.search(t[a:b]) and _LASCIALI.search(t[a:b]))) + " " + t[v["da"]:v["a"]]
    pronte = bool(voci) and not v["conta"] and not _ANCHE_ALTRO.search(altro) and (bool(manca) or not _SE_MANCA.search(t))   # «se manca il telefono scrivi «da chiedere»»: lo scrive l'AI
    fuori, senza_nome = {}, 0
    trattini = {i for i in range(len(colonne)) if sum(bool(_TRATTINO.match(r[i])) for r in righe) * 3 > len(righe)}   # «Allergie: -» in mezza classe vuol dire «nessuna», non «manca»
    for r in righe:
        titolo = " ".join(_dato(r[i], "", lingua) for i in nome if r[i] and not _VUOTO.match(r[i]))
        if not titolo:
            senza_nome += any(c for i, c in enumerate(r) if i not in nome and not _NUMERO_D_ORDINE.fullmatch(colonne[i].strip()))
            continue
        if _TOTALE.match(titolo) and sum(not c for c in r) * 2 >= len(r) - 1:
            continue
        file = _nome_file(titolo, v["tipo"])
        if not file or _chiave(titolo) in fuori:
            return None
        vuoti = [i for i in sorted(manca["colonne"] if manca else ()) if i not in nome and _VUOTO.match(r[i]) and not (i in trattini and _TRATTINO.match(r[i]))]
        dati = [(come, " ".join(_dato(r[i], colonne[i], lingua) for i in quali if r[i])) for come, quali in voci or ()]
        corti = v["corti"] or bool(_QUANTE_RIGHE.search(t[v["da"]:v["a"]]))
        fuori[_chiave(titolo)] = {"nome": titolo, "file": file, "manca": [colonne[i] for i in vuoti], "vuoti": [come for come, x in dati if not x] if not vuoti else [],
                                  "testo": "\n".join(x if corti else f"{come}: {x}" for come, x in dati if x), "dati": [x for _c, x in dati if x]}
    if not 2 <= len(fuori) <= RIGHE:
        return None
    return {"dove": dove, "righe": fuori, "pronte": pronte, "mancanti": manca["file"] if manca else "", "che_manca": {k: _che_manca(r["manca"], t, lingua) for k, r in fuori.items() if r["manca"]}, "cosa": v["cosa"], "tipo": v["tipo"],
            "conta": v["conta"] or not re.match(rf"(?i)(?:{_FILE})\Z", v["cosa"]), "senza_nome": senza_nome}


async def prepara(stato: dict, chiesto, letti: dict[str, str], elenca) -> tuple[list[tuple[str, dict]], str]:
    """(le chiamate da promettere, la nota sotto l'elenco letto). elenca(cartella) = che cosa risponde il PC. ([], "") = niente."""
    if stato.get(CHIAVE) or not (p := pronta(chiesto, letti)):
        return [], ""
    p["da_creare"] = set()
    li, file = await _dove(chiesto, p, elenca)
    if not li:
        return [], ""
    p.update(cartella=li, ci_sono=presenti(p["righe"], file), prima=set(presenti(p["righe"], file)))
    if p["mancanti"]:
        p["mancanti_li"], accanto = await _dove(chiesto, {**p, "nome": p["mancanti"]}, elenca)
        p["mancanti_c_e"] = any(liscio(f) == liscio(p["mancanti"]) for f in accanto)
    stato[CHIAVE], p["chiamate"] = p, _chiamate(p)
    return p["chiamate"], _nota(p, p["chiamate"])


async def _dove(chiesto, p: dict, elenca) -> tuple[str, list[str]]:
    """(la cartella, i file che ci sono) dove vanno: quella detta dall'utente, se no accanto all'elenco. ("", []) = non si capisce."""
    accanto = re.split(r"[\\/](?=[^\\/]*\Z)", p["dove"])[0] if re.search(r"[\\/]", p["dove"]) else ""
    dette = dove_scriverlo.cartelle({"azione": "scrivi", "file": [p.get("nome") or f"zzzz.{p['tipo']}"]}, chiesto)
    for nome in dette:
        esito = await elenca(nome)
        if li := dove_scriverlo.percorso(esito):
            return li, nomi_da_esempio.nell_elenco(str(esito.get("testo") or ""))[1]
        if "Non trovo una cartella" not in str((esito or {}).get("errore") or ""):   # ce ne sono due con quel nome, o il PC non risponde: non si indovina
            return "", []
    base = lavoro_pc.cartella_chiesta(chiesto) or accanto
    if dette:   # non c'e' ancora: nasce accanto all'elenco
        nuova = re.split(r"(?i)\s(?:con|e|che|dove|per|in|and|with|for|mit|und|avec|et|y|com)\s", " ".join(dette[0].split()))[0]
        if base:
            p["da_creare"].add(f"{base}/{nuova}")
        return (f"{base}/{nuova}", []) if base else ("", [])
    if not base:
        return "", []
    esito = await elenca(base)
    li = dove_scriverlo.percorso(esito)
    return li, nomi_da_esempio.nell_elenco(str((esito or {}).get("testo") or ""))[1] if li else []


def _posto(p: dict, cartella: str, file: str) -> dict:
    """Dove va scritto, com'e' nella chiamata. In una cartella che non c'e' ancora col percorso intero: cosi' il PC la crea lui, se no risponde che non c'e' e basta."""
    return {"file": [f"{cartella}/{file}"]} if cartella in p["da_creare"] else {"cartella": cartella, "file": [file]}


def _solo(a: dict) -> str:
    return re.split(r"[\\/]", copie_inutili._uno(a))[-1]


def _da_scrivere(p: dict) -> list[str]:
    return [k for k, r in p["righe"].items() if not r["manca"] and k not in p["ci_sono"]]


def _chiamate(p: dict) -> list[tuple[str, dict]]:
    if not p["pronte"]:
        return []
    fuori = [("pc_file_cambia", {"azione": "scrivi", **_posto(p, p["cartella"], p["righe"][k]["file"]), "testo": p["righe"][k]["testo"]}) for k in _da_scrivere(p)]
    if p["mancanti"] and p.get("mancanti_li") and p["che_manca"]:
        fuori.append(("pc_file_cambia", {"azione": "scrivi", **_posto(p, p["mancanti_li"], p["mancanti"]), "testo": "\n".join(f"{p['righe'][k]['nome']}: {che}" for k, che in p["che_manca"].items()), **({"in_fondo": True} if p.get("mancanti_c_e") else {})}))
    return fuori


def _nomi(quali: list[str], quanti: int = 20) -> str:
    return ", ".join(f"«{x}»" for x in quali[:quanti]) + (f" e altri {len(quali) - quanti}" if len(quali) > quanti else "")


def _nota(p: dict, chiamate: list[tuple[str, dict]]) -> str:
    da_fare, righe = _da_scrivere(p), p["righe"]
    detto = [f"\n\nUN FILE PER OGNI RIGA di «{re.split(r'[\\/]', p['dove'])[-1]}», nella cartella «{p['cartella']}»{" (non c'e' ancora: nasce col primo file)" if p['cartella'] in p['da_creare'] else ''}. Le ha gia' contate l'app: {len(righe)} righe."]
    if p["ci_sono"]:
        detto.append(f"- ci sono gia' {len(p['ci_sono'])}, e restano come sono: {_nomi(list(p['ci_sono'].values()))};")
    if p["che_manca"]:
        detto.append(f"- da NON fare {len(p['che_manca'])}: " + ", ".join(f"«{righe[k]['nome']}» ({che})" for k, che in list(p["che_manca"].items())[:20]) + (f"; vanno in «{p['mancanti']}»;" if p["mancanti"] else "; dillo all'utente;"))
    detto.append(f"- da scrivere {len(da_fare)}: {_nomi([righe[k]['nome'] for k in da_fare], 40)}." if da_fare else "- da scrivere: nessuno.")
    if p["senza_nome"]:
        detto.append(f"- {p['senza_nome']} righe non hanno il nome: dillo all'utente.")
    if vuoti := [r["nome"] for k, r in righe.items() if r["vuoti"] and k in da_fare]:
        detto.append(f"- a questi nell'elenco manca un dato, e il file dice solo gli altri: {_nomi(vuoti)}. Dillo all'utente.")
    if chiamate:
        detto.append("I testi sono pronti, coi dati di ogni riga. Fai queste chiamate, tutte insieme nello stesso messaggio (quelle che non fai tu le fa l'app):" if len(chiamate) <= 8 else
                     f"I {len(chiamate)} testi sono pronti, coi dati di ogni riga: non scriverli tu. Appena rispondi li scrive l'app, tutti.")
        detto += [f"{n} {json.dumps(a, ensure_ascii=False)}" for n, a in chiamate] if len(chiamate) <= 8 else []
    elif da_fare:
        detto.append("Scrivine uno per ognuno, senza saltarne: il testo lo prepari tu coi dati di quella riga.")
    return "\n".join(detto)


# ------------------------------------------------------------------ mentre si lavora

def _sua(p: dict, a: dict) -> str | None:
    """La riga di cui sta scrivendo il file. None = un altro file."""
    nome = _solo(a)
    return k if (k := _chiave(nome.rpartition(".")[0] or nome)) in p["righe"] else None


def suo(stato: dict, c: tuple[str, dict]) -> bool:
    """Una delle chiamate preparate qui: l'app le fa tutte nello stesso giro."""
    p = stato.get(CHIAVE)
    return bool(p) and c[0] == "pc_file_cambia" and c in _tutte(p)


def _tutte(p: dict) -> list[tuple[str, dict]]:
    return p.get("chiamate") or []


def fatta(stato: dict, nome: str, a: dict) -> bool | None:
    """Una chiamata preparata qui e' gia' fatta? None = non e' di queste. Col nome del file cercato dentro alle altre chiamate, «Vento» risultava fatto appena c'era «Il vento»."""
    p = stato.get(CHIAVE)
    if not p or not suo(stato, (nome, a)):
        return None
    k = _sua(p, a)
    if k is None or _solo(a) == p["mancanti"]:
        return any(liscio(re.split(r"[\\/]", str(v["file"]))[-1]) == liscio(p["mancanti"]) for v in (stato.get("scritti_qui") or {}).values())
    return k in p["ci_sono"] or k in _scritti(stato, p)


def _scritti(stato: dict, p: dict) -> set[str]:
    """Quelli scritti in questa richiesta con gli strumenti dei file."""
    return {_chiave(re.split(r"[\\/]", str(v["file"]))[-1].rpartition(".")[0]) for v in (stato.get("scritti_qui") or {}).values()} & set(p["righe"])


def fermo(stato: dict, a: dict) -> str:
    """Sta scrivendo il file di una riga che l'utente ha detto di saltare, di una che c'e' gia', o coi dati di un'altra. "" = va bene. Mette anche la cartella giusta."""
    p = stato.get(CHIAVE)
    if not p or a.get("azione") != "scrivi" or "dati" in a:
        return ""
    if p["mancanti"] and liscio(_solo(a)) == liscio(p["mancanti"]):
        return _le_mancanze(p, a)
    if (k := _sua(p, a)) is None:
        return ""
    r = p["righe"][k]
    if r["manca"]:
        return (f"NON SCRITTO: di «{r['nome']}» nell'elenco {p['che_manca'][k]}, e l'utente ha detto di non farlo." + (f" Si segna in «{p['mancanti']}»." if p["mancanti"] else " Diglielo quando rispondi.") + " Passa al prossimo.")
    if not p["pronte"]:
        return ""
    if k in p["prima"] and k not in _scritti(stato, p):
        return f"C'E' GIA', E RESTA COM'E': «{p['ci_sono'].get(k, r['file'])}» c'era gia' prima. Non riscriverlo, nemmeno con un altro nome: dillo all'utente. Passa al prossimo."
    _mettilo(a, _posto(p, p["cartella"], r["file"]))
    scritto = _chiave(a.get("testo"))
    if (fuori := [x for x in r["dati"] if _chiave(x) not in scritto]) and k not in p.setdefault("ripensati", set()) and not str(a.get("in_fondo")).lower() in ("true", "1", "si", "sì"):
        p["ripensati"].add(k)
        return (f"NON SCRITTO: per «{r['nome']}» l'elenco dice {_nomi(fuori)}, e nel testo non c'e'. La chiamata giusta: pc_file_cambia "
                + json.dumps({"azione": "scrivi", **_posto(p, p["cartella"], r["file"]), "testo": r["testo"]}, ensure_ascii=False))
    return ""


def _mettilo(a: dict, dove: dict) -> None:
    for k in ("in", "cartella", "file"):
        a.pop(k, None)
    a.update(dove)


def _le_mancanze(p: dict, a: dict) -> str:
    """Il file di quelli che mancano: ci stanno tutti, e nessuno di quelli a posto. L'AI ci metteva anche «Vento», che non aveva ancora fatto."""
    giusta = next((c for c in _tutte(p) if _solo(c[1]) == p["mancanti"]), None)
    if not giusta or "ripensato" in p:
        return ""
    scritto = liscio(str(a.get("testo") or ""))
    fuori = [r["nome"] for k, r in p["righe"].items() if r["manca"] and liscio(r["nome"]) not in scritto]
    in_piu = [r["nome"] for k, r in p["righe"].items() if not r["manca"] and re.search(rf"(?m)^\W{{0,4}}{re.escape(liscio(r['nome']))}(?!\w)", scritto)]
    if not fuori and not in_piu:
        _mettilo(a, {x: giusta[1][x] for x in ("file", "cartella") if x in giusta[1]})
        return ""
    p["ripensato"] = True
    return (f"NON SCRITTO: in «{p['mancanti']}» " + (f"non ci sono {_nomi(fuori)}" if fuori else f"ci sono anche {_nomi(in_piu)}, che nell'elenco hanno tutto") + ". La chiamata giusta: pc_file_cambia " + json.dumps(giusta[1], ensure_ascii=False))


def da_rileggere(stato: dict) -> str:
    """La cartella da riguardare prima di chiudere, se secondo i conti ne manca qualcuno. "" = non serve."""
    p = stato.get(CHIAVE)
    return p["cartella"] if p and set(_da_scrivere(p)) else ""


def riletta(stato: dict, testo) -> None:
    """La cartella com'e' adesso, detta dal PC."""
    if (p := stato.get(CHIAVE)) and testo:
        cartella, file = nomi_da_esempio.nell_elenco(str(testo))
        if cartella and "\n… altri " not in str(testo):
            p["ci_sono"], p["riletta"] = presenti(p["righe"], file), True


# ------------------------------------------------------------------ prima di rispondere

def restano(stato: dict) -> list[str]:
    """I nomi delle righe che non hanno ancora il loro file."""
    p = stato.get(CHIAVE)
    if not p:
        return []
    fatti = _scritti(stato, p)
    quali = [k for k in _da_scrivere(p) if k not in fatti]
    if quali and not p["pronte"]:   # scritti con un comando, in una cartella che qui non si guarda: non si puo' dire che non ci sono
        comandi = _chiave(" ".join(str(a) for n, a, e in stato.get("fatti_pc") or () if "comando" in n and not re.match(r"\s*(?:Errore|NON )", str(e))))
        quali = [k for k in quali if k not in comandi]
    if not p["pronte"] and p["conta"] and len(set(p["ci_sono"]) - p["prima"] | fatti) < 2:   # «una lettera per ogni socio» puo' stare anche in un documento solo: finche' non ne fa almeno due, non si conta
        return []
    return [p["righe"][k]["nome"] for k in quali]


def manca(stato: dict) -> str:
    """Quello che resta da scrivere, detto a Jack. "" = tutto a posto (o le chiamate le fa l'app)."""
    p = stato.get(CHIAVE)
    if not p or not (quali := restano(stato)):
        return ""
    r = next(x for x in p["righe"].values() if x["nome"] == quali[0])
    chiama = {"azione": "scrivi", **_posto(p, p["cartella"], r["file"]), "testo": r["testo"] if p["pronte"] else "…"}
    return (f"L'utente vuole un file per ogni riga dell'elenco, e in «{p['cartella']}» ne {'manca uno' if len(quali) == 1 else f'mancano {len(quali)}'}: {_nomi(quali)}. Scrivil{'o' if len(quali) == 1 else 'i tutti'} adesso, uno per volta: "
            f"pc_file_cambia {json.dumps(chiama, ensure_ascii=False)}.")


def prossimo(stato: dict) -> str:
    """Quello da fare adesso, quando l'app ne ha fermato uno: la chiamata gia' scritta. "" = non si sa."""
    p, quali = stato.get(CHIAVE), restano(stato)
    c = next((c for c in _tutte(p) if _sua(p, c[1]) and p["righe"][_sua(p, c[1])]["nome"] == quali[0]), None) if p and quali and p["pronte"] else None
    return f" Il prossimo: {c[0]} {json.dumps(c[1], ensure_ascii=False)}" if c else ""


def verita(stato: dict, risposta) -> str:
    """Quelli rimasti fuori, detti all'utente. "" = non ne manca nessuno, o l'ha gia' detto Jack."""
    quali = restano(stato)
    if not quali or not isinstance(risposta, str):
        return ""
    detta = liscio(risposta)
    if re.search(r"\b(?:non (?:ho|sono riuscit|c'e|ci sono)|manca|mancano|restano|resta da|not (?:made|created|written)|missing|haven't|didn't)\b", detta) and all(liscio(x) in detta for x in quali[:3]):
        return ""
    return f"Attenzione: non ho fatto il file di «{quali[0]}»." if len(quali) == 1 else f"Attenzione: questi file non li ho fatti: {', '.join(f'«{x}»' for x in quali[:8])}{'…' if len(quali) > 8 else ''}."
