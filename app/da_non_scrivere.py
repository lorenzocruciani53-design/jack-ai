"""Quello che in un documento dell'utente non deve finire (25/12/2026).

Provando Jack con un'AI vera:
- pulito(): la lettera a un candidato finiva con «[Nome azienda]», e sotto i saluti la firma era di chi ha creato Jack: quei nomi stanno nelle sue istruzioni, e li' non c'entrano niente;
- ripete(): per rimettere in un discorso il pezzo perso ha riscritto anche quello che c'era gia', e il discorso e' venuto doppio;
- nomi_giusti(): «Walter Pozzo.pdf», e nel curriculum c'era scritto «Walter Pozzi»;
- solo_per_se(): gli appunti finivano con «PER ME: … NON scriverlo nel foglio!!», e quella riga e' finita nella convocazione da appendere nell'androne.
Solo regole, niente AI. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import difflib
import functools
import json
import re
import unicodedata

from . import conoscenti
from .quale_riga import liscio

_I = re.IGNORECASE
_SEGNAPOSTO = re.compile(r"\[(?!\s*(?:x|X|\d{1,3}|…|\.\.\.)?\s*\])(?=[^\]\n]{0,60}(?:nome|cognome|firma|aziend|societ|ditta|data|luogo|citt|indirizz|telefono|e?-?mail|numero|import|destinatari|mittent|vostr|tuo\b|tua\b|suo\b|inserir|inserisci|qui\b|"
                         r"name|company|date|address|phone|your|insert|signature|city|firma|unternehmen|ort\b|datum|adresse|entreprise|signature|ville|empresa|fecha|ciudad|nombre|direcci|assinatura|endere|cidade))[^\]\n]{2,60}\]", _I)
_UN_MODELLO = re.compile(r"\bmodell[oi]\b|\btemplate\b|\bfac[- ]?simile\b|\bda (?:riempire|compilare|completare)\b|\bin bianco\b|\bsegnapost|\bplaceholder|\bvorlage\b|\bmod[eè]le\b|\bplantilla\b|\bblank\b|\bto fill\b|\bschema\b|\bbozza\b|\bparentesi quadr", _I)


@functools.cache
def _di_chi_l_ha_fatto() -> tuple[str, ...]:
    """I nomi che stanno nelle istruzioni di Jack: si leggono da li', cosi' non c'e' un altro posto da aggiornare."""
    from . import istruzioni
    m = re.search(r"creato da ([A-ZÀ-Þ][\w'’]+(?: [A-ZÀ-Þ][\w'’]+){1,2})(?:,? e |, )([A-ZÀ-Þ][\w'’]+(?: [A-ZÀ-Þ][\w'’]+){1,2})", istruzioni.SYSTEM_PROMPT)
    return tuple(m.groups()) if m else ()


def _gia_noto(stato: dict, nome: str) -> bool:
    """Quel nome l'ha detto l'utente, sta in quello che ha letto, o e' proprio il suo."""
    n = liscio(nome)
    prefs = stato.get("prefs") or {}
    dette = [stato.get("chiesto"), stato.get("richiesta_intera"), stato.get("user_message"), stato.get("username"), prefs.get("nome_completo"), prefs.get("nome_preferito"), *(t for _c, t in stato.get("detti_prima") or []),
             *(stato.get("letti_pc") or [])[-20:]]
    return any(n in liscio(str(t)[:60_000]) for t in dette if t)


def _una_riga(riga: str, via: list[str], creatori: tuple[str, ...]) -> bool:
    """La riga e' fatta solo di quello che va tolto: «[Nome azienda]», «Mario Rossi»."""
    resto = _SEGNAPOSTO.sub("", riga)
    for nome in creatori:
        resto = re.sub(rf"(?i)\b{re.escape(nome)}\b", "", resto)
    if resto == riga or re.search(r"\w", re.sub(r"(?i)\b(?:e|ed|and|und|et|y|firma(?:to)?|signed|by)\b", "", resto)):
        return False
    via.append(" ".join(riga.split())[:80])
    return True


_TESTI = ("testo", "righe", "tabella", "punti", "diapositive", "sezioni", "contenuto")


def _in_ogni_testo(x, fai, quanto: int = 0):
    if isinstance(x, str):
        return fai(x)
    if quanto > 8:   # sezioni dentro sezioni: piu' giu' non si guarda
        return x
    if isinstance(x, dict):
        return {k: _in_ogni_testo(v, fai, quanto + 1) if k in _TESTI or isinstance(v, (dict, list)) else v for k, v in x.items()}
    return [_in_ogni_testo(v, fai, quanto + 1) for v in x] if isinstance(x, list) else x


def _vero(x):
    """«sezioni» arriva anche come testo JSON: da li' in poi e' una lista."""
    if isinstance(x, str) and len(x) < 400_000 and re.match(r"\s*[\[{]", x):
        for prova in (x, x.rstrip() + "]", x.rstrip() + "}]"):
            try:
                return json.loads(prova, strict=False)
            except (ValueError, RecursionError):
                continue
    return x


def pulito(stato: dict, argomenti: dict) -> tuple[dict, str, str]:
    """(gli argomenti senza le righe di troppo, la nota per Jack, il rifiuto). Il rifiuto, una volta sola, e' per un segnaposto in mezzo a una frase: quello lo puo' riempire solo chi scrive."""
    chiesto = " ".join(str(stato.get(k) or "") for k in ("richiesta_intera", "chiesto", "user_message"))
    creatori = tuple(n for n in _di_chi_l_ha_fatto() if not _gia_noto(stato, n))
    modello, via, dentro = bool(_UN_MODELLO.search(chiesto)), [], []

    def fai(testo: str) -> str:
        if not _SEGNAPOSTO.search(testo) and not any(n.lower() in testo.lower() for n in creatori):
            return testo
        righe = testo.split("\n")
        tenute = [r for r in righe if modello and _SEGNAPOSTO.search(r) or not _una_riga(r, via, creatori)]
        if not modello:
            dentro.extend(m[0] for r in tenute for m in _SEGNAPOSTO.finditer(r))
        return "\n".join(tenute).rstrip() if len(tenute) < len(righe) else testo
    nuovi = {k: _in_ogni_testo(v if k in ("testo", "contenuto") and not re.match(r"\s*\[\s*\[", v if isinstance(v, str) else "") else _vero(v), fai) if k in ("sezioni", "testo", "tabella", "fogli", "diapositive", "contenuto") else v for k, v in argomenti.items()}
    if dentro and not stato.get("segnaposto_detto"):
        stato["segnaposto_detto"] = True
        return argomenti, "", (f"NON SCRITTO: nel testo hai lasciato {', '.join(f'«{d}»' for d in dict.fromkeys(dentro))}. Scrivi al suo posto quello vero: sta nella richiesta dell'utente o nei file che hai letto. Se non lo sai togli quella parte e, "
                               "alla fine, di' all'utente che cosa manca. Poi rimanda la chiamata con tutto il resto uguale.")
    nota = "" if not via else (f" (Ho tolto {'la riga' if len(via) == 1 else 'le righe'} {', '.join(f'«{v}»' for v in dict.fromkeys(via))}: non l'ha detto l'utente. Se nella firma ci va un nome, di' all'utente che e' da aggiungere.)")
    return (nuovi if via else argomenti), nota, ""


# ---- quello che negli appunti e' solo per chi li ha scritti
# Toglierne troppo e' peggio che lasciarne (26/12/2026: «Non mettere l'olio nel lavandino» spariva dal cartello, e sotto «PER ME:» se ne andava l'ordine del giorno): e' privato solo quello che ha un segno chiaro.

_PALLINO = r"(?:[-*•>#(\[]{1,4}\s?)?"
_SEPARA = r"\s?(?:[:)\]–—-]|\Z)"
_ETICHETTA = (r"(?:(?:nota|note|appunt[oi]|memo|promemoria) )?(?:(?:solo|soltanto|esclusivamente) )?(?:per|x) me(?: (?:stess[oa]|e basta|sol[oa]|soltanto))?|a me stess[oa]|solo (?:per|x) noi|(?:nota|note|appunt[oi]|memo|promemoria) (?:mi[ao]|mie|miei|personal[ei]|privat[aeio]|riservat[aeio])|mi[ao] (?:nota|appunto|memo|promemoria)(?: (?:personale|privat[ao]))?|(?:mie|miei) (?:note|appunti) (?:personali|privat[ei])"
              r"|(?:detto )?(?:tra|fra) (?:me e me|(?:di )?noi)|note to self|(?:(?:just|only) )?for (?:me|myself)(?: only)?|only for us|(?:personal|private) notes?|between (?:us|you and me)|(?:nur )?fur mich|nur fur uns|notiz an mich|personliche notiz|unter uns"
              r"|(?:(?:juste|seulement|note) )?pour moi|(?:juste|seulement) pour nous|note perso(?:nnelle)?|entre nous|(?:(?:solo|nota) )?para mi|nota personal|entre nosotros|(?:(?:so|nota) )?para mim|nota pessoal|entre nos")
_PER_SE = re.compile(rf"{_PALLINO}(?:{_ETICHETTA})(?:{_SEPARA}|(?<=\b(?:tra|fra) noi), (?=(?:il|la|lo|i|gli|le|non)\b|l')|(?<=between us), |(?<=unter uns), |(?<=entre nous), )")
_PER_SE_DENTRO = re.compile(rf"(?:(?<=[.;!?] )|(?<=[(\[])|(?<= [–—-] ))(?:{_ETICHETTA}){_SEPARA}")   # «Quota 10 euro (per me: Serra non paga)»
_PER_GLI_ALTRI = re.compile(r"\b(?:per|for|fur|pour|para) (?!me\b|mich\b|moi\b|mi\b|mim\b|noi\b|myself\b)[a-z]{2,20}\s?:")   # «per me: riso, per lui: pasta»: e' un elenco di chi vuole che cosa
_UNA_PAROLA = re.compile(rf"{_PALLINO}(?:personal[ei]|privat[oa]|riservat[oa]|confidenzial[ei]|private|confidential|personal|privat|vertraulich|prive|confidentiel|privado|confidencial|pessoal){_SEPARA}")   # «Personale: Anna, Ugo», «Privato: ingresso solo residenti»: puo' essere un titolo o un cartello
_DA_RICORDARE = re.compile(r"(?:non (?:dimentic|scord|dir)|ricorda|devo |dovrei |sentir|chiama|telefona|chieder|compra|sollecita|avvisar|dirgli|dirle|parlar|pagar|call |ask |remember|remind|buy |chase |don'?t forget|anrufen|fragen|kaufen|rappeler|appeler|demander|acheter|llamar|preguntar|recordar|ligar |perguntar|lembrar)\w*")
_CHIEDERE_LI = re.compile(r"\w+ (?:al|alla|allo|all'|in|presso|prima|qui|at|before|here|a la|au)\b")   # «Privato: chiedere in portineria»
_ALL_INFINITO = re.compile(r"[a-z']{2,14}(?:are|ere|ire|rsi|rl[oaie]|rgli|rne)\b")
_DI_QUALCUNO = re.compile(r"(?:\A|[\s«(])[A-ZÀ-Þ][a-zà-ÿ'’]{2,20}(?: [A-ZÀ-Þ][a-zà-ÿ'’]{2,20})? (?:non |nicht |no |não |still |ancora |già )?(?:è|e'|ha|hanno|deve|devono|sta|vuole|si è|paga|is|has|owes|didn't|hasn't|won't|wants|hat|ist|schuldet|muss|est|a|doit|va|debe|está|esta|tiene|tem|anda)(?![\w'’])")
_LA_VERDOLINI = re.compile(r"(?:\A|[\s)\]])(?:la|il|lo) [A-ZÀ-Þ][a-zà-ÿ'’]{2,20}(?![\w'’])")
_CAMPI = frozenset("data luogo ora ore orario orari dove quando quota costo prezzo titolo tema oggetto sala sede tel telefono cell mail email indirizzo note nota presenti assenti odg programma ospite relatore cliente auto targa lavoro materiale portare inizio fine ritrovo partenza rientro ritiro consegna riunione assemblea corso classe aula firma date time place where when price title room phone address notes agenda start end datum ort uhrzeit preis lieu heure prix fecha lugar hora precio local".split())
_UN_ORDINE = re.compile(r"\b(?:ordinazion\w{1,2}|ordinare|ordini|l'ordine|pizz\w{1,6}|aperitivo|pranzo|cena|menu|magliett\w|taglie|gusti|gelat\w|panin\w|bibite|caffe|order|lunch|dinner|sandwich\w{0,2}|bestellung\w{0,2}|commande|pedido|encomenda|almoco)\b")
_TITOLO = re.compile(r"(?:ordine del giorno|o\.?d\.?g\.?|programma|scaletta|agenda|punti|presenti|menu|da (?:discutere|fare|portare)|agenda|program(?:me)?|tagesordnung|ordre du jour|orden del dia|ordem do dia)\b[^:]{0,30}:?\Z")
_VOCE = re.compile(r"\s{0,4}(?:[-*•–]|\d{1,2}[.)]|[a-z][.)])\s")
_GRANDI = 12   # le righe sotto a «PER ME:»

_IL_FOGLIO = (r"(?:fogli[oe]tto|foglio|documento|file|word|pdf|testo|lettera|avviso|verbale|cartello|comunicazione|comunicato|convocazione|manifesto|volantino|invito|messaggio|e?-?mail|sms|locandina|relazione|programma|presentazione|preventivo|offerta|annuncio|circolare|biglietto|post|menu|riassunto|discorso"
              r"|document|sheet|letter|notice|sign|poster|flyer|message|invitation|minutes|report|newsletter|dokument|brief|aushang|protokoll|text|zettel|einladung|nachricht|bericht|lettre|affiche|compte[- ]rendu|courrier|texte|mot|hoja|carta|cartel|aviso|correo|mensaje|acta|invitacion|texto|folha|cartaz|convite|mensagem|ata)\b")
_IN_UN_POSTO = re.compile(rf"[ ,]{{0,2}}(?:mai |assolutamente |pero |anche )?(?:nel|nella|nello|nell'|nei|nelle|negli|sul|sulla|sullo|sull'|sui|sulle|sugli|su|in|dentro|sotto|sopra|con|on|into|onto|under|from|ins?|im|auf|unter|dans|sur|sous|au|aux|en|sobre|bajo|no|na|nos|nas|em|dal|dalla|dall'|of|al|allo|alla|all'|to|zum|zur|ao)(?:(?<=')\s?|\s)"
                          rf"(?:(?:il|lo|la|the|questo|questa|this|that|my|mio|mia|das|den|dem|die|der|le|les|el|los|las|o|a) |l')?(?:(?P<foglio>{_IL_FOGLIO})|[a-z])")
# Un ordine a Jack sul documento. Vale se poi la frase finisce o dice «nel foglio» (_BASTA): «la risposta non scriverla a matita», «la password non scriverla sui foglietti» parlano a chi legge.
_NON_SCRIVERLO = re.compile(r"\b(?:(?:non|evita(?:re)? di) (?:scriver|riportar|menzionar|citar)l[oaie]\b|non (?:lo|la|li|le) (?:scriv|riport|menzion|cit)(?:ere|are|iamo)\b"
                            r"|non (?:dirl[oai]|dirglie(?:l[oaie]|ne)|diciamol[oa])\b|non farl[oa] (?:sapere|vedere)\b|non farne parola\b|acqua in bocca\b|(?:resti|resta|rimanga|rimane) (?:tra|fra) (?:di )?noi\b|(?:tra|fra) (?:di )?noi(?=[)\]])"
                            r"|(?:do not|don'?t|not to|never) (?:write (?:it|them|this|that)|mention(?: (?:it|them|this|that)|(?= ?(?:\Z|[^\w ]))))(?!\w)|(?:keep|leave) (?:it|this|that) (?:between us|private|to (?:your|my)self|out(?= ?(?:\Z|[^\w ])))|off the record\b|between us(?=[)\]])"
                            r"|nicht (?:erwahnen|reinschreiben|hineinschreiben|weitersagen)\b|bleibt unter uns\b|ne pas (?:l'|le |la |les )(?:ecrire|mentionner|dire)\b|a ne pas (?:ecrire|mentionner|mettre|dire)\b|ne (?:l'|le |la |les )(?:ecris|ecrivez|mentionnes?|mentionnez|dis|dites) pas\b|reste entre nous\b"
                            r"|no (?:lo|la|los|las) (?:escribas|menciones|digas)\b|no (?:escribirl|mencionarl|decirl)[oa]s?\b|qued[ae] entre nosotros\b|nao (?:escrev|mencion|dig)[a-z]{1,4} (?:isso|isto)\b|fica entre nos\b)")
_SI_SCRIVE = re.compile(r"(?:scriv|riport|menzion|\bcit|write|mention|escrib|escrev|mencion|ecri|erwahn|schreib)")
_BASTA = re.compile(r" ?(?:\Z|[^\w ]|(?:da nessuna parte|mai|assolutamente|per favore|perfavore|per piacere|grazie|mi raccomando|qui|perche|che|eh|se possibile|anywhere|please|pls|here|because|bitte|svp|s'il|nulle part|por favor|en ningun|em lado)\b)")
# Queste di solito le dice a chi legge («il sale non aggiungerlo», «il biglietto non stamparlo»): solo se poi c'e' il documento, o se chiudono una frase su qualcuno.
_FORSE_A_CHI_LEGGE = re.compile(r"\b(?:non (?:pubblicar|stampar|divulgar|nominar|inserir|aggiunger)l[oaie]\b|non (?:lo|la|li|le) (?:pubblic|stamp|divulg|nomin|inser|aggiung)(?:ere|are|ire|iamo)\b|senza (?:scriver|riportar|menzionar|citar|dir|metter|nominar)l[oaie]\b"
                                r"|(?:do not|don'?t|not to|never) (?:include|print|publish|report|add) (?:it|them|this|that)\b|ne pas (?:l'|le |la |les )(?:imprimer|publier)\b|a ne pas (?:imprimer|publier)\b|no (?:lo|la|los|las) (?:incluyas|imprimas|publiques)\b|no (?:incluirl|imprimirl|publicarl)[oa]s?\b|nao (?:inclu|public|publiqu)[a-z]{1,4} (?:isso|isto)\b)")
# Queste si dicono anche a chi legge («non metterlo in frigo»): solo se poi c'e' il documento, o se chiudono una frase su qualcuno.
_NON_METTERLO = re.compile(r"\b(?:(?<!cose )(?<!frasi )da non (?:scriver|metter|riportar|menzionar|citar|pubblicar|stampar|divulgar|dir|inserir|nominar)e\b|non (?:metter|scriver|riportar|inserir)e(?= nel(?:l[ao'])?\b)|non (?:metter|mettiamo)l[oaie]\b|non (?:lo|la|li|le) mett(?:ere|iamo)\b|non (?:va|vanno) (?:scritt|mess|dett|riportat|inserit)[oaie]\b"
                           r"|non si (?:scrive|mette|dice|riporta)\b|(?<!non )(?:omettere|omettiamo|tralasciare)\b|(?:lascia(?:r|re|mol[oa]|rl[oa])|tener(?:e|l[oa])) fuori\b|(?:do not|don'?t|not to) put (?:it|this|that|them)\b|not for(?= (?:the |print|publication))|leave (?:it|this|that) out\b"
                           r"|nicht(?= (?:ins?|in (?:den|das|die)|auf den) )|nicht aufnehmen\b|weglassen\b|ne (?:l'|le |la |les )(?:mets|mettez) pas\b|ne pas (?:le |la |les )mettre\b|no (?:lo|la|los|las) pongas\b|no ponerl[oa]s?\b|nao (?:coloc|coloqu|escrev|mencion|inclu|ponh)[a-z]{1,4}\b)")
_PER_CHI_LEGGE = re.compile(r"\b(?:password|codic[ei]|pin|credenzial[ei]|passwort|kennwort|mot de passe|contrasena|senha|clave|code)\b")   # «Il codice è personale, non dirlo a nessuno»
_UNA_SORPRESA = re.compile(r"\b(?:a |una |di )?sorpres[ae]\b|\b(?:surprise|uberraschung\w{0,6}|surpresa)\b")   # «Festa a sorpresa per Nora: non dirlo a Nora!» va nell'invito
# L'avviso della tombola da appendere in bacheca diceva «sorpresa per i 70 anni di Piero (acqua in bocca!)», e Piero la bacheca la legge (1/1/2027)
_LO_LEGGONO_TUTTI = re.compile(r"\b(?:bachec\w*|append\w*|affigg\w*|affiss\w*|locandin\w*|manifest\w*|cartell[oi]\b|volantin\w*|avvis[oi]\b|facebook|instagram|sul sito|pubblic\w+|notice ?board|poster|flyer|aushang|affiche\w*|cartel(?:es)?\b|cartaz\w*)")
# «Pesca a sorpresa, 2 euro a biglietto», «uova di Pasqua con sorpresa»: si vendono, non si tacciono (il quinto ricontrollo, 1/1/2027)
_SORPRESE_DI_TUTTI = re.compile(r"\b(?:pesca|uov[ao]|sacchett\w|pentolacc\w|bust[ae]|scatol[ae]|pacc(?:o|hi)|calz[ae]|ovett\w|menu|estrazion\w|lotteria|ospit[ei]|premi\w?|regal\w|eggs?|bags?)(?: [a-z]{2,12}){0,2}? (?:a|con|con la|con le|e|di) sorpres[ae]\b|\bsorpres[ae] final[ei]\b|\bsorpres[ae] (?:per|a) (?:tutt[ie]|ognuno|chi)\b")
_LUI_NON_LO_SA = re.compile(r"\bnon (?!dite che\b)(?:ne |lo )?(?:sa|dite|ditegli|ditele|dire|dirgli|deve)\b")
_PER_UNO = re.compile(r"\s(?:a|ad|per|for|für|pour|para)\s(?:(?:il|la|lo|mio|mia|nostr[oa])\s){0,2}(?!(?:Capodanno|Natale|Pasqu|Ferragosto|Carnevale|Halloween|Epifania|Befana|San(?:t[oa'’i]|\s)|Silvestro|Immacolata|Ognissanti|Black|Festa|Saldi|Luned|Marted|Mercoled|Gioved|Venerd|Sabato|Domenica|"
                      r"Gennaio|Febbraio|Marzo|Aprile|Maggio|Giugno|Luglio|Agosto|Settembre|Ottobre|Novembre|Dicembre|Tutt|Soci|Client|Bambin|Ospiti|Christmas|Easter|New\s|Weihnacht|Silvester|No[ëe]l|Navidad|Reyes|Ano\s|Año\s))[A-ZÀ-Ý][a-zà-ÿ]")
_LA_FESTA_E_QUELLA = re.compile(r"\b(?:invit\w*|festa a sorpresa|surprise party|uberraschungs\w*|fete surprise|fiesta sorpresa|festa surpresa)\b")
_NON_LO_SA = re.compile(r"\bacqua in bocca\b|\b(?:non (?:ne )?sa (?:ancora )?(?:niente|nulla)(?! (?:del|dell\w|dei|degli|di)\b)|non (?:lo )?deve (?:sapere|sapere niente|scoprir\w+)|non dit[eo](?:gli|le)? (?:niente|nulla)(?! a chi\b)(?! a \w{2,20} (?:del|dell\w|dei|degli|di)\b)|(?:non|senza) farglielo sapere|mi raccomando (?:il )?(?:silenzio|segreto)(?=\s?(?:[.!)]|$|con\s))|e' un segreto|keep it (?:a )?secret|don'?t tell (?:him|her|them)|(?:he|she) doesn'?t know)\b")
_INCISO = re.compile(r"\(([^()\n]{3,140})\)")
_UN_COMMENTO = re.compile(r"(?:tanto (?:non|nessuno|ormai|e' inutile)|boh|mah|bah|uffa|figurat\w{1,3}|mannaggia|che (?:palle|noia|barba|rottura)|ma dubito|chissa (?:se|quando|come)|ah(?:ah){1,5}|lol|sob|non so (?:se|ancora)|who knows|ugh|keine ahnung)\b")
_PER_ALTRI = re.compile(r"\b(?:convoc|avvis|cartell[oi]\b|letter[ae]\b|invit|volantin|manifest|comunicat|comunicazion|circolar|annunci|locandin|append|affigg|bachec|mandar|inviar|spedir|pubblicar|consegnar|da dare|preventiv|offerta|relazion|verbale|bella (?:forma|copia)|presentabil"
                        r"|per (?:i|gli|le|la|il|tutti i|tutte le) (?:condomin|client|genitor|soci\b|socie\b|collegh|dipendent|student|alunn|partecipant|fornitor|vicin|ospit|famigli|iscritt)|notice|poster|invitation|letter|flyer|announcement|newsletter|send|hang|aushang|brief|einladung|rundschreiben|affich|lettre|carta\b|aviso|cartel|convite|cartaz"
                        r"|(?:make|write|create|draft|design|print) (?:me )?(?:an? )?(?:door |shop )?sign\b)")
_SCRIVE = (r"(?:scriv|prepar|fa(?:i|mmi|cci|nne|lla|llo)\b|fare\b|crea|manda|mandi|invia|butta giu|rispond|mett|rifa|stend|compil|make|write|prepare|create|draft|send|mach|schreib|erstell|fais|ecris|envoie|haz|escribe|envia|faz|escrev)")
_A_QUALCUNO = re.compile(rf"\b{_SCRIVE}[^.?!\n]{{0,90}}?(?:\b(?:messaggi[oa]\b|e?-?mail\b|sms\b|whatsapp\b|email\b|message\b|nachricht\b|mensaje\b|mensagem\b|mot\b|correo\b)|(?:\b(?:a|al|allo|alla|ai|agli|alle|per|to|for|fur|an|pour|au|aux|para|ao|aos|a la)\b|\ball')\s?(?:(?:il|lo|la|i|gli|le|un|una|the|my|our|den|die|das|der|meine?n?|unsere?n?|ma|mon|mes|les|nos|el|los|las|mi|mis|o|os|as|meu|minha|mio|mia|miei|mie|nostr[oaie]|tutt[ie]|tutti i|tutte le) ?){{0,3}}"
                         r"(?:maestr|insegnant|prof\b|professor|capo\b|titolar|direttor|preside|genitor|mamme\b|collegh|dottor|medic[oi]\b|pediatr|ristorant|pizzeri|bar\b|dogsitter|catsitter|babysitter|badant|chi (?:non c'era|manca|viene|arriva)|tutti\b|condomin|client|soci\b|dipendent|student|alunn|partecipant|fornitor|vicin[oie]\b|ospit|invitat|famigli|iscritt|amic|gruppo\b|class[ei]\b|inquilin|squadra\b|ditta\b|candidat"
                         r"|boss\b|teacher|staff\b|team\b|members\b|clients\b|customers\b|parents\b|neighbou?rs\b|guests\b|friends\b|everyone\b|tenants\b|cafe\b|restaurant|klasse\b|eltern\b|kunden\b|nachbarn\b|mitarbeiter|chef\b|lehrer|gaste\b|mitglieder\b|maitre|voisin|collegue|patron\b|equipe\b|invites\b|amis\b|eleves\b|vecin|padres\b|alumn|profesor|jef[ea]\b|companer|invitad|vizinh|pais\b|alun|chefe\b|colegas\b|convidad))")
_SOLO_LETTO = re.compile(rf"\A\W{{0,3}}(?:jack\W{{1,3}})?(?:mi )?(?:(?:ri)?legg|riassum|dimmi|controll|corregg|cerca|trova|read|summar|check)(?![^\n]{{0,300}}\b{_SCRIVE})")
_TUTTO_COM_E = re.compile(r"\b(?:cosi com'? ?e|cosi come sono|com'e scritt|come (?:sta|stanno)|parola per parola|senza (?:cambiare|togliere|tralasciare)|trascriv|identic|pari pari|copialo|copiali|anche (?:le )?(?:note|quello per me)|as it is|as is|word for word|verbatim|wie es ist|tel quel|tal cual|tal como)")
_VUOTE = frozenset("che con per non una uno del della dei delle degli dal dalla nel nella sul sulla sono come anche solo piu ma poi questo questa quello quella loro suo sua suoi tutti tutto ogni the and for with not that this".split())


def _piatto(riga: str) -> str:
    """Come liscio(), ma una lettera per una lettera: i posti restano quelli della riga vera."""
    return "".join(map(_lettera, riga))


@functools.lru_cache(maxsize=4096)
def _lettera(c: str) -> str:
    if c in "’‘`´":
        return "'"
    if c.isspace() and c != "\n":
        return " "
    piana = unicodedata.normalize("NFD", c)[:1].lower()
    return piana if len(piana) == 1 else c


def _parole(testo: str) -> list[str]:
    return re.findall(r"[a-z0-9]{3,}", liscio(testo))


def _sue(testo: str) -> set[str]:
    return set(_parole(testo)) - _VUOTE


def _e_un_ordine(piane: list[str], i: int, resto: str, vera: str, chiesto: str) -> bool:
    """«Leo: 1 margherita / Per me: 2 capricciose»: e' quello che vuole mangiare, non un segreto."""
    if _PER_GLI_ALTRI.search(resto):
        return True
    if len(resto.split()) > 6 or _DA_RICORDARE.match(resto) or _ALL_INFINITO.match(resto) or _DI_QUALCUNO.search(vera):
        return False
    vicine = [p for p in piane[max(0, i - 2):i + 3] if p and p is not piane[i]]
    nomi = [m[1] for p in vicine if (m := re.match(r"\W{0,4}([a-z]{2,20})(?: [a-z]{2,20})?\s?[:–-]\s?(?:\S+(?: |\Z)){1,4}\Z", p)) and m[1] not in _CAMPI]
    return any(_PER_GLI_ALTRI.search(p) for p in vicine) or any(n in conoscenti.NOMI for n in nomi) or len(resto.split()) <= 3 and (len(nomi) >= 2 and not re.search(r"[A-ZÀ-Þ]", vera) or bool(_UN_ORDINE.search(chiesto) or _UN_ORDINE.search(" ".join(piane[:3]))))


def _sotto(vere: list[str], piane: list[str], i: int) -> list[int]:
    """«PER ME:» da solo: quali righe, sotto, sono le sue. Senza una riga vuota che le chiuda e' sicura solo la prima, e quelle che sono cose da ricordarsi."""
    k = i + 1
    if k < len(piane) and not piane[k]:   # una riga vuota subito sotto: solo se poi c'e' una cosa da fare
        k += 1
        if k >= len(piane) or not _DA_RICORDARE.match(re.sub(_VOCE, "", piane[k])):
            return []
    fila, primo = [], k
    while k < len(piane) and len(fila) < _GRANDI and piane[k] and not _TITOLO.match(piane[k]) and not (fila and (piane[k].endswith(":") or bool(_VOCE.match(piane[k])) != bool(_VOCE.match(piane[primo])) or vere[k].isupper() and not vere[primo].isupper())):
        fila.append(k)
        k += 1
    chiusa = (i == 0 or not piane[i - 1]) and (k >= len(piane) or not piane[k])
    if chiusa and len(fila) < max(3, sum(map(bool, piane)) * .6) or k < len(piane) and piane[k]:   # la chiude una riga vuota, un titolo, o un elenco che cambia
        return fila
    return fila[:1] + [n for n in fila[1:] if _DA_RICORDARE.match(re.sub(_VOCE, "", piane[n])) and all(_DA_RICORDARE.match(re.sub(_VOCE, "", piane[m])) for m in range(primo + 1, n))]


def _del_non_scriverlo(vera: str, piana: str, sorpresa: bool = False) -> tuple[int, int] | None:
    """Da dove a dove, in quella riga, e' la cosa da non scrivere: «Quota 10 euro. Berto non ha pagato, non riportarlo». Da 0 a 0 = parla della riga prima."""
    inizio = 0
    for m0 in re.finditer(r"(?:[^.!?;]|[.!?;](?!\s))+(?:[.!?;]{1,3}|\Z)", piana):
        f, inizio = m0[0], m0.start()
        for m in (*_NON_SCRIVERLO.finditer(f), *_NON_METTERLO.finditer(f), *_FORSE_A_CHI_LEGGE.finditer(f)):
            dopo, posto = f[m.end():], _IN_UN_POSTO.match(f, m.end())
            nel_foglio, finisce = bool(posto and posto["foglio"]), not re.search(r"\w", dopo) or m[0].endswith("dire") and bool(re.fullmatch(r" (?:a|ad|al|alla|ai|agli|in) [a-z]+\W{0,4}", dopo))
            tra_parentesi = finisce and bool(re.search(r"[(\[][^()\[\]]{0,40}\Z", f[:m.start()])) or f[:m.start()].rstrip().endswith("(")
            in_testa = f[:m.start()].strip() in ("(", "[") and dopo.lstrip()[:1] in (")", "]") and any(x.search(vera[inizio + m.end():inizio + len(f)]) for x in (_DI_QUALCUNO, _LA_VERDOLINI))   # «(non metterlo) la Verdolini arriva tardi»
            if sorpresa and not nel_foglio:
                continue
            if m.re is _FORSE_A_CHI_LEGGE and not nel_foglio and not (in_testa or finisce and not m[0].startswith("senza") and _DI_QUALCUNO.search(vera[inizio:inizio + m.start()])
                                                                                or m[0].endswith((" this", " that", " isso", " isto")) and dopo.lstrip().startswith(":")):   # «Don't include this: he owes me 50»
                continue
            if m.re is _NON_SCRIVERLO and not nel_foglio and _SI_SCRIVE.search(m[0]) and not _BASTA.match(f, m.end()):
                continue
            if m.re is _NON_METTERLO and not nel_foglio and not (in_testa or finisce and (tra_parentesi or _DI_QUALCUNO.search(vera[inizio:inizio + m.start()])) or dopo.lstrip().startswith(":") and m[0].startswith(("da non", "omett"))):
                continue
            if posto and not nel_foglio and " dir" not in m[0] and not m[0].startswith("acqua") or _PER_CHI_LEGGE.search(f) and not nel_foglio:
                continue
            prima, fine = f[:m.start()], inizio + len(f)
            if dopo.lstrip(" ").startswith(":") or nel_foglio and dopo[posto.end() - m.end():].lstrip(" ").startswith(":"):   # «da non scrivere: litigio con Bianchi»
                return inizio + (m.start() if _sue(prima) else 0), len(piana)
            if not _sue(prima):
                if len(_sue(dopo[posto.end() - m.end():] if posto else dopo)) >= 2:   # «Non dirlo a Marta che viene Ugo»
                    return inizio, fine
                return max(0, max((x.end() for x in re.finditer(r"[.!?;]\s", piana[:max(0, inizio - 2)])), default=0)) if inizio else 0, fine if inizio else 0
            pezzi = [0, *(x.end() for x in re.finditer(r"[,;(–—] ?| - ", prima) if _sue(prima[x.end():]))]
            da = pezzi.pop()
            while pezzi and (len(_sue(prima[da:])) < 2 or _DA_RICORDARE.match(prima[da:]) or _ALL_INFINITO.match(prima[da:])):
                da = pezzi.pop()
            return inizio + da, fine
    return None


# «bagno: la signora ci deve pensare, per adesso NON metterlo»: nel preventivo c'era una riga «Bagno | – | –» (1/1/2027)
_UNA_VOCE = re.compile(r"\W{0,4}(?P<voce>[a-z][a-z']{2,20}(?: [a-z']{2,20}){0,2})\s?(?::|\s[–-]\s)\s?(?=\S)")
_PER_ADESSO_NO = re.compile(r"\b(?:per (?:adesso|ora|il momento)|(?:ci|se ci) (?:dev\w+|vuol\w*|vogliono) pensare|ci (?:pensa|pensano)|da (?:decidere|confermare)|non (?:lo|la|li|le) (?:fa|fanno|vuole|vogliono)|ha(?:nno)? cambiato idea|ci ha(?:nno)? ripensato|"
                            r"for now|not (?:sure|decided)|thinking about it|undecided|vorerst|pour l'instant|por ahora|por enquanto)\b")


def _una_voce(piana: str) -> str:
    """La voce che per adesso non va messa: "" = non e' questo."""
    m = _UNA_VOCE.match(piana)
    resto = piana[m.end():] if m else ""
    if not m or not _PER_ADESSO_NO.search(resto):
        return ""
    # «non metterlo in laminato ma in parquet», «non scriverlo a nome del marito»: la voce ci va, e' il come che cambia
    return m["voce"] if any(_BASTA.match(dopo := resto[x.end():]) and not re.match(r"\W{0,3}(?:ma|pero|bensi|piuttosto|but|sondern|mais|sino)\b", dopo) for r in (_NON_METTERLO, _NON_SCRIVERLO) for x in r.finditer(resto)) else ""


def _private(testo: str, chiesto: str = "") -> list[tuple[int, str]]:
    """(numero di riga, il pezzo che chi l'ha scritta vuole tenere per se')."""
    vere = [unicodedata.normalize("NFC", " ".join(r.split())) for r in str(testo or "")[:200_000].split("\n")]
    piane, piano, fuori, sue = [_piatto(r) for r in vere], _piatto(str(chiesto or "")[:3000]), [], set()
    sorpresa = any(_UNA_SORPRESA.search(_SORPRESE_DI_TUTTI.sub(" ", p)) or (q := _UNA_SORPRESA.search(p)) and _PER_UNO.match(v[q.end():q.end() + 60]) for v, p in zip(vere, piane))
    if sorpresa and _LO_LEGGONO_TUTTI.search(piano) and not _LA_FESTA_E_QUELLA.search(piano):
        for i, (vera, piana) in enumerate(zip(vere, piane)):
            for m in re.finditer(r"(?:[^.!?;]|[.!?;](?!\s))+(?:[.!?;]{1,3}|\Z)", piana):
                # «regalo a sorpresa per Piero, che non sa niente»: si dice regalo, ma e' la sorpresa di uno solo (il sesto ricontrollo, 1/1/2027)
                per_uno = (q := _UNA_SORPRESA.search(m[0])) and _PER_UNO.match(vera[m.start() + q.end():m.start() + q.end() + 60])
                if _UNA_SORPRESA.search(m[0] if per_uno else _SORPRESE_DI_TUTTI.sub(" ", m[0])) and (_NON_LO_SA.search(m[0]) or _NON_LO_SA.search(piana[m.end():m.end() + 90]) or per_uno and _LUI_NON_LO_SA.search(piana[m.start():m.end() + 60])):
                    fuori.append((i, vera[m.start():m.end()].strip()))
    for i, (vera, piana) in enumerate(zip(vere, piane)):
        if len(fuori) >= 40:
            break
        if not piana or i in sue:
            continue
        if _una_voce(piana):
            fuori.append((i, vera))
            continue
        if (m := _PER_SE.match(piana)):
            if not re.search(r"\w", piana[m.end():]):
                sue.update(sotto := _sotto(vere, piane, i))
                fuori += [(n, vere[n]) for n in sotto]
            elif not _e_un_ordine(piane, i, piana[m.end():].strip(), vera[m.end():], piano):
                fuori.append((i, vera))
            continue
        if (m := _UNA_PAROLA.match(piana)):
            resto = piana[m.end():].strip()
            if resto and not re.search(r"\d|:", resto) and (_DA_RICORDARE.match(resto) and not _CHIEDERE_LI.match(resto) or (q := _DI_QUALCUNO.search(vera[m.end():])) and q.start() <= 1):
                fuori.append((i, vera))
                continue
        if (m := _PER_SE_DENTRO.search(piana)) and (resto := piana[m.end():].strip(" )].")) and not _e_un_ordine(piane, i, resto, vera[m.end():], piano):
            chiude = re.search(r"[)\]]", piana[m.end():]) if piana[m.start() - 1] in "([" else None
            fuori.append((i, vera[m.start():m.end() + chiude.start() if chiude else len(vera)]))
        elif (dove := _del_non_scriverlo(vera, piana, sorpresa)):
            prima = i - 1 if dove == (0, 0) and i and piane[i - 1] else i
            fuori.append((prima, vere[prima]) if dove == (0, 0) else (i, vera[dove[0]:dove[1]].strip()))
    return fuori


def _righe_per_se(testo: str, chiesto: str = "") -> list[str]:
    """Le righe che chi le ha scritte vuole tenere per se': «PER ME: …», «… ma NON scriverlo nel foglio»."""
    return [p for _i, p in _private(testo, chiesto)]


def _incisi(testo: str) -> list[str]:
    """I commenti fra parentesi, che non dicono niente a nessuno: «(tanto non viene nessuno)». «(chiedere a Marta)» e «(come sempre alle 21)» servono a chi legge."""
    return list(dict.fromkeys(m[1].strip() for m in _INCISO.finditer(str(testo or "")[:200_000]) if _UN_COMMENTO.match(liscio(m[1]).strip()) and not re.search(r"\d", m[1])))[:20]


def _vale(chiesto: str) -> bool:
    """Quello che sta scrivendo lo leggeranno altri."""
    piano = " ".join(liscio(str(chiesto or "")[:6000]).split())
    return bool(_PER_ALTRI.search(piano) or _A_QUALCUNO.search(piano)) and not _TUTTO_COM_E.search(piano) and not _SOLO_LETTO.match(piano)


def nota_per_se(testo: str, chiesto: str) -> str:
    """Da mettere sotto a quello che ha letto: che cosa, li' dentro, non va in un documento per altri."""
    if not _vale(chiesto):
        return ""
    sue = [*_righe_per_se(testo, chiesto), *(f"({i})" for i in _incisi(testo))]
    return f"(Dall'app: {', '.join(f'«{x[:140]}»' for x in sue[:8])}: l'utente l'ha scritto per se'. Nel documento per gli altri non ci va, e non serve dirlo a nessuno.)" if sue else ""


_DELL_APP = re.compile(r"^\((?:Dall'app: |Testo scritto da altri: )[^\n]{0,4000}(?:\n[^\n]{1,4000}){0,20}?\)[ \t]{0,3}$", re.M)   # le note di Jack ripetono le righe private: non sono testo dell'utente
_UN_FILE = re.compile(r"^«([^»\n]{0,250}(?:[\\/]|\.[A-Za-z0-9]{2,5})[^»\n]{0,60})»[^\n]{0,400}$", re.M)


def _letti(stato: dict) -> list[tuple[str, str]]:
    """(nome, testo) di ogni file letto, anche se ne ha letti piu' d'uno insieme, senza le note dell'app."""
    fuori, letti = [], stato.get("letti_pc")
    for t in [t for t in (letti if isinstance(letti, (list, tuple)) else ()) if isinstance(t, str)][-20:]:
        t = _DELL_APP.sub("", t[:200_000])
        teste = list(_UN_FILE.finditer(t))
        if t.startswith("«") and not (teste and teste[0].start() == 0):
            fuori.append((t.partition("\n")[0], t.partition("\n")[2]))
        fuori += [(m[1], t[m.end():(teste[n + 1].start() if n + 1 < len(teste) else len(t))]) for n, m in enumerate(teste)]
    return fuori[-40:]


def solo_per_se(stato: dict, argomenti: dict) -> tuple[dict, str, str]:
    """(gli argomenti senza le righe che negli appunti erano per se', la nota per Jack, il rifiuto). Il rifiuto, una volta sola, e' per una cosa sua finita in mezzo a una frase per gli altri."""
    from . import estranei
    if not isinstance(argomenti, dict) or argomenti.get("azione") == "cambia_testo" or not _vale(chiesto := str(estranei.intera(stato) or "")):
        return argomenti, "", ""
    file = argomenti.get("file")
    file = file if isinstance(file, str) else next(iter(file), "") if isinstance(file, (list, tuple)) else ""
    suo = liscio(re.split(r"[\\/]", str(file or ""))[-1]).strip()
    fonti = [*(t for nome, t in _letti(stato) if not (suo and suo in liscio(nome))), *([chiesto] if chiesto.count("\n") >= 2 else [])]
    private, incisi, voci, resto, quanto = [], set(), set(), [] if chiesto.count("\n") >= 2 else [chiesto], 0
    for t in fonti:
        if (quanto := quanto + len(t)) > 600_000:
            break
        sue, righe = _private(t, chiesto), t.split("\n")
        for i, pezzo in sue:
            righe[i] = " ".join(righe[i].split()).replace(pezzo, " ")
        private += [p for _i, p in sue]
        voci |= {v for _i, p in sue if (v := _una_voce(_piatto(p)))}
        incisi |= {" ".join(liscio(i).split()) for i in _incisi(t)}
        resto.append("\n".join(righe))
    if not private and not incisi:
        return argomenti, "", ""
    altrove = _sue("\n".join(resto))
    voci = {v for v in voci if not _sue(v) & altrove}   # «bagno» detto anche in un'altra riga: allora c'e' dell'altro, e non si tocca
    della_voce = re.compile(rf"\W{{0,4}}(?:{'|'.join(map(re.escape, voci))})(?:\Z|\s?[:(,–-]| (?:escluso|esclusa|per ora|per adesso|da confermare|da decidere)\b)") if voci else None
    cose = [(tutte, tutte - altrove, {liscio(n) for n in re.findall(r"(?<!\A)(?<![.!?:] )\b[A-ZÀ-Þ][a-zà-ÿ]{2,}|\A[A-ZÀ-Þ][a-zà-ÿ]{2,}(?= (?:è|ha|deve|non)\b)|(?<=: )[A-ZÀ-Þ][a-zà-ÿ]{2,}", p)}) for p in dict.fromkeys(private[:60]) if (tutte := _sue(p))]
    via, dentro = [], []

    def privata(frase: str) -> bool:
        """Quella frase dice proprio la cosa sua. In mezzo ad altro (dentro) la rifa' l'AI; se le somiglia e basta, resta."""
        parole = _sue(frase)
        for tutte, solo_li, nomi in cose:
            comuni, pubbliche = parole & solo_li, parole & altrove - tutte
            if len(comuni) < max(2, min(3, round(len(solo_li) * .3))):
                continue
            nuovi = set(re.findall(r"\d+", frase)) - {n for p in private for n in re.findall(r"\d+", p)} - {"2", "3"}
            if not nuovi and len(parole & tutte) >= len(parole) * .5 and (not pubbliche or len(comuni) > 2 * len(pubbliche)):
                return True
            if comuni & (nomi - altrove) or len(comuni) >= max(3, len(solo_li) * .6):
                dentro.append(" ".join(frase.split())[:160])
        return False

    def riga_buona(riga: str) -> str | None:
        if della_voce and della_voce.match(_piatto(riga)):
            via.append(" ".join(riga.split())[:100])
            return None
        frasi = re.split(r"(?<=[.!?;])(\s{1,3})", riga)
        tenute = [f for f in frasi if not re.search(r"\w", f) or not privata(f)]
        if len(tenute) == len(frasi):
            return riga
        via.append(" ".join("".join(f for f in frasi if f not in tenute).split())[:100])
        return "".join(tenute).strip() if re.search(r"\w", "".join(tenute)) else None

    def senza(m: re.Match) -> str:
        if " ".join(liscio(m[2]).split()) not in incisi:
            return m[0]
        via.append(f"({m[2]})")
        return ""

    def fai(testo: str) -> str:
        if incisi and "(" in testo:
            testo = re.sub(r"([ \t]{0,3})(?<!\s\s\s\s)\(([^()\n]{3,140})\)", senza, testo)
        righe = testo.split("\n")
        tenute = [n for r in righe if (n := riga_buona(r) if cose and r.strip() else r) is not None]
        return "\n".join(tenute).strip("\n") if tenute != righe else testo

    def tutto(x, quanto: int = 0):
        if isinstance(x, list) and any(isinstance(r, list) for r in x):   # una tabella: «Serra | 3 rate arretrate» si guarda tutta insieme
            fila = [r for r in x if not (isinstance(r, list) and (r and della_voce and della_voce.match(_piatto(str(r[0]))) or cose and privata(" ".join(str(c) for c in r if isinstance(c, (str, int, float))))))]
            via.extend(" ".join(str(c) for c in r)[:100] for r in x if r not in fila)
            x = fila
        if isinstance(x, str) or quanto > 8:
            return fai(x) if isinstance(x, str) else x
        if isinstance(x, dict):
            return {k: tutto(v, quanto + 1) if k in _TESTI or isinstance(v, (dict, list)) else v for k, v in x.items()}
        return [tutto(v, quanto + 1) for v in x] if isinstance(x, list) else x
    nuovi = {k: _senza_vuote(prima := v if k in ("testo", "contenuto") else _vero(v), tutto(prima)) if k in ("sezioni", "testo", "tabella", "fogli", "diapositive", "contenuto") else v for k, v in argomenti.items()}
    if dentro and not stato.get("per_se_detto"):
        stato["per_se_detto"] = True
        return argomenti, "", (f"NON SCRITTO: «{dentro[0]}» dice agli altri una cosa che negli appunti l'utente ha segnato per se'. Togli quella parte e rimanda la chiamata con tutto il resto uguale.")
    nota = f" (Ho tolto {', '.join(f'«{v}»' for v in dict.fromkeys(via[:6]))}: negli appunti l'utente l'aveva segnato per se'.)" if via else ""
    return (nuovi if via else argomenti), nota, ""


def _senza_vuote(prima, dopo):
    """Una sezione rimasta senza una riga («Note personali») non lascia il titolo da solo."""
    if not isinstance(prima, list) or not isinstance(dopo, list) or len(prima) != len(dopo):
        return dopo
    vuota = lambda p, d: isinstance(d, dict) and str((p or {}).get("testo") or "").strip() and not str(d.get("testo") or "").strip() and not any(d.get(k) for k in ("righe", "tabella", "punti", "immagine"))  # noqa: E731
    return [d for p, d in zip(prima, dopo) if not vuota(p if isinstance(p, dict) else {}, d)]


# ---- le righe doppie

def _testo_del_file(stato: dict, file) -> str:
    """L'ultima cosa letta da quel file in questa richiesta."""
    nome = liscio(re.split(r"[\\/]", str(file or ""))[-1]).strip(" »")
    for testo in reversed(stato.get("letti_pc") or []):
        prima, _, resto = str(testo).partition("\n")
        if nome and prima.startswith("«") and liscio(prima).strip(" »").endswith(nome):
            return resto
    return ""


def _riga(r: str) -> str:
    return " ".join(liscio(r).split())


def senza_vicine(stato: dict, a: dict) -> dict:
    """Il pezzo nuovo si porta dietro anche le righe che nel file stanno subito prima o subito dopo («Cordiali saluti, Marta»): quelle si tolgono, il resto e' il cambio che voleva (27/12/2026).
    Un'AI vera ritoccava la lettera appena scritta, e per tre volte si e' sentita dire di no."""
    nuovo, cerca, file = str(a.get("testo") or ""), str(a.get("cerca") or "").strip(), a.get("file")
    file = [file] if isinstance(file, str) else list(file or [])
    if len(file) != 1 or not cerca or len(nuovo) > 60_000 or not (testo := _testo_del_file(stato, file[0])[:200_000]):
        return a
    sue, cercate = [_riga(r) for r in testo.split("\n") if r.strip()], [_riga(r) for r in cerca.split("\n") if r.strip()]
    dove = [i for i in range(len(sue) - len(cercate) + 1) if sue[i:i + len(cercate)] == cercate]
    if len(dove) != 1:
        return a
    righe, prima, dopo = nuovo.split("\n"), sue[:dove[0]], sue[dove[0] + len(cercate):]
    piene = [i for i, r in enumerate(righe) if r.strip()]
    in_fondo = next((n for n in range(min(len(piene) - 1, len(dopo)), 0, -1) if [_riga(righe[i]) for i in piene[-n:]] == dopo[:n]), 0)
    if in_fondo:
        righe, piene = righe[:piene[-in_fondo - 1] + 1], piene[:-in_fondo]
    in_cima = next((n for n in range(min(len(piene) - 1, len(prima)), 0, -1) if [_riga(righe[i]) for i in piene[:n]] == prima[-n:]), 0)
    if in_cima:
        righe = righe[piene[in_cima]:]
    resto = "\n".join(righe)
    return {**a, "testo": resto} if (in_fondo or in_cima) and [_riga(r) for r in righe if r.strip()] != cercate else a


def ripete(stato: dict, a: dict) -> str:
    """Il testo nuovo rimette righe che nel file ci sono gia': la chiamata giusta, col pezzo che manca davvero. "" = si puo' fare."""
    nuovo, cerca = str(a.get("testo") or ""), str(a.get("cerca") or "")
    file = a.get("file")
    file = [file] if isinstance(file, str) else list(file or [])
    righe = [r.strip() for r in nuovo.split("\n") if r.strip()]
    if len(file) != 1 or len(righe) < 3 or len(nuovo) > 60_000 or not (testo := _testo_del_file(stato, file[0])[:200_000]):
        return ""
    sue = [r.strip() for r in testo.split("\n") if r.strip()]
    chiavi, cercate = {_riga(r): r for r in sue}, _riga(cerca)
    doppie = [r for r in righe if len(r) >= 25 and _riga(r) in chiavi and _riga(r) not in cercate]
    if not doppie:
        return ""

    def la_sua(r: str) -> str:
        """La riga del file che e' quella, anche un po' diversa: «Marta e' la mia sorella piccola. …», che nella versione nuova va avanti."""
        k = _riga(r)
        if k in chiavi:
            return chiavi[k]
        simili = [s for s in sue[:3000] if len(s) >= 12 and (_riga(s).startswith(k) or k.startswith(_riga(s)))] or [s for s in sue[:800] if abs(len(s) - len(r)) < max(len(s), len(r)) * 0.5
                                                                                                                  and difflib.SequenceMatcher(None, _riga(s), k).ratio() >= 0.72]
        return simili[0] if simili else ""
    mancano = [i for i, r in enumerate(righe) if not la_sua(r)]
    detto = f"NON CAMBIATO: nel testo nuovo rimetti righe che nel file ci sono gia' («{doppie[0][:90]}…»), e verrebbero scritte due volte."
    if not mancano:
        return detto + " Nel file non manca nessuna delle righe che hai scritto: guarda bene che cosa vuole l'utente, e cambia solo quello."
    primo = mancano[0]
    fila = [righe[primo]] + [righe[i] for n, i in enumerate(mancano[1:], 1) if i == primo + n]   # le righe nuove una di seguito all'altra: un pezzo solo
    dopo = next((la_sua(righe[i]) for i in range(primo - 1, -1, -1) if la_sua(righe[i])), "")
    salto = "\n\n" if re.search(r"\n\s*\n", testo.strip()) else "\n"
    if dopo:
        giusta = {"azione": "cambia_testo", "file": file, **({"cartella": a["cartella"]} if a.get("cartella") else {}), "cerca": dopo, "testo": dopo + salto + salto.join(fila)}
        return detto + (" Quello che manca e' solo questo pezzo, e va dopo la riga che c'e' gia'. La chiamata giusta: pc_file_cambia " + json.dumps(giusta, ensure_ascii=False)
                        + (" (Le altre righe diverse le cambi solo se l'ha chiesto l'utente.)" if len(mancano) > len(fila) else ""))
    return detto + " Metti in «testo» soltanto quello che manca, e in «cerca» la riga che nel file gli sta accanto."


# ---- i nomi delle persone, com'erano scritti

_DUE_NOMI = re.compile(r"\b([A-ZÀ-Þ][a-zà-ÿ'’]{2,20})[ _]([A-ZÀ-Þ][a-zà-ÿ'’]{2,20})\b")


def _coppie(testo: str) -> set[tuple[str, str]]:
    return {(m[1], m[2]) for m in re.finditer(r"\b(?=([A-ZÀ-Þ][a-zà-ÿ'’]{2,20})[ _,]{1,2}([A-ZÀ-Þ][a-zà-ÿ'’]{2,20})\b)", testo)}


def nomi_giusti(stato: dict, testo: str) -> tuple[str, str]:
    """(il testo coi nomi com'erano, la nota). «Walter Pozzo» diventa «Walter Pozzi» solo se di Walter in quello che ha letto c'e' un Pozzi, e nessun Pozzo da nessuna parte."""
    letti = [str(t)[:60_000] for t in (stato.get("letti_pc") or [])[-20:]]
    if not letti or not _DUE_NOMI.search(testo):
        return testo, ""
    tutto = "\n".join([*letti, str(stato.get("chiesto") or ""), str(stato.get("richiesta_intera") or "")])
    piatto, note = liscio(tutto), []
    vere: dict[str, set[str]] = {}
    for a, b in _coppie(tutto):
        vere.setdefault(a, set()).add(b)
        vere.setdefault(b, set()).add(a)

    def cambia(m: re.Match) -> str:
        for qui, altro in ((1, 2), (2, 1)):
            fermo, dubbio = m[qui], m[altro]
            if re.search(rf"\b{re.escape(liscio(dubbio))}\b", piatto):
                continue
            simili = [v for v in vere.get(fermo) or () if v[0] == dubbio[0] and abs(len(v) - len(dubbio)) <= 1 and difflib.SequenceMatcher(None, v.lower(), dubbio.lower()).ratio() >= 0.75]
            if len(simili) == 1:
                note.append(f"«{simili[0]}», non «{dubbio}»")
                return m[0].replace(dubbio, simili[0])
        return m[0]
    fatto = _DUE_NOMI.sub(cambia, testo)
    return fatto, f" (Ho scritto {', '.join(dict.fromkeys(note))}: e' cosi' nel testo che hai letto.)" if note else ""
