"""«Dove c'e' gia' scritto qualcosa non toccare» (25/12/2026).

La richiesta vuole che le caselle piene restino come sono, anche se l'AI si dimentica di dirlo al programma. La prima regola guardava solo «gia'» vicino a «lascia»: cosi' anche «segna che Rosa ha gia' pagato, gli
altri lasciali cosi'» diventava «non toccare niente», e il segno non si metteva. Qui «gia'» deve parlare di caselle scritte, e il «non toccare» deve parlare di quelle."""
from __future__ import annotations

import re

_I = re.IGNORECASE
_PIENE = re.compile(
    r"\bc['’]\s?(?:[eèé]|era)['’]?\s+gi[aà]\b|\bci\s(?:sono|sta|stanno|erano)\sgi[aà]\b|\bgi[aà]['’]?\s(?:c['’]\s?[eèé]|scritt|pien|compilat|riempit|mess[oaie]\b|present|inserit|indicat|qualcosa|un\w{0,2}\b|il\b|la\b|le\b|i\b|gli\b|l['’]|occupat|dat[oaie]\b|complet)|"
    r"\b(?:scritt|pien|compilat|riempit|inserit)\w\sgi[aà]\b|"
    r"\balready\s(?:there|written|filled|in\b|ha[sd]\b|have|full|entered|present|something|an?\b|the\b)|\b(?:has|have|is|are)\salready\s(?:an?\b|there|filled|something|written)|"
    r"\b(?:schon|bereits)\s(?:etwas|was\b|steht|stehen|gef[uü]llt|ausgef[uü]llt|eingetragen|ein\w?\b|da\b|drin|vorhanden)|\bstehe?[nt]\s(?:schon|bereits)|"
    r"\bd[ée]j[aà]\s(?:rempli|[ée]crit|l[aà]\b|quelque|une?\b|pr[ée]sent|renseign)|\by\sa\sd[ée]j[aà]|"
    r"\bya\s(?:hay|est[aá]n?\b|escrit|rellen|llen|tienen?\b|complet|puest)|\b(?:hay|tienen?)\sya\b|\bj[aá]\s(?:h[aá]\b|tem\b|t[eê]m\b|est[aá]|escrit|preenchid|existe)", _I)
_NON_TOCCARE = re.compile(
    r"\bnon\s(?:l[oaie]\s|li\s|gli\s|mi\s|me\sl[oaie]\s|gliel[oaie]\s)?(?:tocc|cambi|modific|sovrascriv|cancell|riscriv|sostitu|scriv)\w*+|\bsenza\s(?:tocc|cambi|modific|sovrascriv|cancell)\w*+|(?<!non )\blasci\w*+|\bsalta\w*+|"
    r"\b(?:don['’]?t|do\snot|never|without)\s(?:touch|chang|overwrit|replac|modify|edit)\w*+|\b(?:leave|skip|keep)\b|\bnicht\s(?:[aä]nder|[uü]berschreib|anfass|ersetz)\w*+|\blass\w*+|\bne\s(?:touche|change|modifie|remplace|l['’][ée]crase)\w*+|\blaisse\w*+|"
    r"\bno\s(?:l[oa]s?\s)?(?:toques|cambies|modifiques|sobrescribas|reemplaces)|\bdeja\w*+|\bn[aã]o\s(?:toque|mexa|mude|altere|substitua|sobrescreva)|\bdeixe\w*+", _I)
# Dopo «lasciale» puo' esserci solo «cosi'», «come sono», o la fine: «lascia stare le note» parla delle note.
_E_BASTA = re.compile(
    r"(?:\s(?:stare|perdere|cos[iì]['’]?|com['’]\s?[eèé]['’]?|come\s(?:sono|st\w{1,4}|[eèé]['’]?|erano)|alone|as\s(?:is|it\sis|they\sare)|unchanged|so\b|wie\s(?:es|sie)\s(?:ist|sind|stehen)|tel\w{0,3}\squel\w{0,3}|como\sest[aá]n?|nulla|niente|anything|it\b|them\b|"
    r"those|these|nichts|rien|nada|pas|plus|quell[eaio]|le\scaselle|le\scelle|i\sdati|tranquill[aeio]))*+\s?(?:[.,;:!?)\n]|$|\s(?:e|ma|and|but|und|aber|et|mais|y|pero|por|mas|perch[eé]|l['’]ho|because|please|per\sfavore)\b)", _I)
_GLI_ALTRI = re.compile(r"\b(?:altr[ioe]|il\sresto|others?|the\srest|andere\w*|autres?|otr[oa]s?|outr[oa]s?)\b", _I)
_CAMBIA = re.compile(r"\b(?:aggiorn|corregg|cambi|modific|sostitu|rimpiazz|sovrascriv|riscriv|updat|correct|chang|replac|overwrit|[aä]nder|aktualis|ersetz|korrig|modifi|remplac|corrig|actualiz|cambi|reemplaz|atualiz|substitu)\w*", _I)
_SOLO_VUOTE = re.compile(
    r"\b(?:non|senza)\ssovrascriver\w*+(?!\s(?:il\s|la\s|l['’])?(?:file|foglio|original|vecchi|copia))|\bwithout\soverwriting(?!\s(?:the\s)?(?:file|original|old))|\bohne\s[^.;\n]{0,30}[uü]berschreiben|\bsans\s[ée]craser(?!\s(?:le\s)?fichier)|\bsin\ssobrescribir(?!\sel\sarchivo)|"
    r"\bsem\ssobrescrever(?!\so\sarquivo)|\bsol(?:o|tanto|amente)\s(?:(?:quell[eaio]|l[eao]|i|gli|dove|nelle|nei|alle|ai|a\schi)\s)?(?:caselle\s|celle\s|righe\s|campi\s|posti\s)?(?:vuot|(?:ci\s|gli\s|le\s)?manc|bianc)|\bonly\s(?:the\s|fill\s)?(?:the\s)?(?:empty|blank|missing)|"
    r"\bnur\s(?:die\s)?leere|\bseulement\sles\s(?:cases\s|cellules\s)?vides|\bsol[oa](?:mente)?\slas\s(?:celdas\s|casillas\s)?vac[ií]as|\bs[oó]\sas\s(?:c[ée]lulas\s)?vazias", _I)


def _frasi(testo) -> list[str]:
    return [f for f in re.split(r"(?<=[.;!?])\s|\n", " ".join(str(testo or "")[:6000].replace("\n", " \u2028 ").split()).replace("\u2028", "\n")) if f.strip()]


def resta_com_e(chiesto) -> bool:
    """L'utente vuole che le caselle gia' scritte restino come sono."""
    if not isinstance(chiesto, str):
        return False
    for f in _frasi(chiesto):
        if _SOLO_VUOTE.search(f):
            return True
        for piena in list(_PIENE.finditer(f))[:6]:
            if re.search(r"(?i)(?<!che\s)(?<!dove\s)\b(?:ho|hai|abbiamo)\s$", f[:piena.start()]):   # «ho gia' scritto a Marta»
                continue
            for no in list(_NON_TOCCARE.finditer(f))[:6]:
                prima, dopo = (piena, no) if piena.start() < no.start() else (no, piena)
                mezzo = f[prima.end():dopo.start()]
                if len(mezzo) > 60 or _GLI_ALTRI.search(mezzo) or _GLI_ALTRI.search(no[0]):
                    continue
                if prima is piena:   # «dove c'e' gia' scritto qualcosa non toccare»; «aggiorna i telefoni gia' scritti, lascia stare le note» no
                    detto = _CAMBIA.search(re.split(r"[,:]", f[:piena.start()])[-1])
                    if not _E_BASTA.match(f[no.end():]) or detto and not re.search(r"\bnon\s$", f[:detto.start()]):
                        continue
                elif re.search(r"[,:]", mezzo) or re.search(r"(?i)\bnon lasci", f[max(0, no.start() - 4):no.end()]):   # «lascia stare le note, e segna chi ha gia' il telefono»
                    continue
                return True
    return False


_SEGNA = re.compile(r"\b(?:segna\w*|spunta\w*|impost\w*|aggiorn\w*|corregg\w*|cambi\w*|sostitu\w*|mark|tick|set|updat\w*|correct|chang\w*|replac\w*|markier\w*|aktualis\w*|[aä]nder\w*|coche\w*|marqu\w*|marca\w*|actualiz\w*|atualiz\w*)\b", _I)


def solo_vuote(chiesto) -> bool:
    """Riempiendo un foglio, le caselle piene si lasciano: se lo chiede, o se non sta chiedendo di cambiare quello che c'e' («segna che Rosa ha pagato», e li' c'e' «no»)."""
    return resta_com_e(chiesto) or not _SEGNA.search(str(chiesto or "")[:6000])
