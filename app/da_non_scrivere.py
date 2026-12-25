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


def _in_ogni_testo(x, fai):
    if isinstance(x, str):
        return fai(x)
    if isinstance(x, dict):
        return {k: _in_ogni_testo(v, fai) if k in ("testo", "righe", "tabella", "punti", "diapositive", "sezioni", "contenuto") or isinstance(v, (dict, list)) else v for k, v in x.items()}
    return [_in_ogni_testo(v, fai) for v in x] if isinstance(x, list) else x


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
    nuovi = {k: _in_ogni_testo(v if k in ("testo", "contenuto") else _vero(v), fai) if k in ("sezioni", "testo", "tabella", "fogli", "diapositive", "contenuto") else v for k, v in argomenti.items()}
    if dentro and not stato.get("segnaposto_detto"):
        stato["segnaposto_detto"] = True
        return argomenti, "", (f"NON SCRITTO: nel testo hai lasciato {', '.join(f'«{d}»' for d in dict.fromkeys(dentro))}. Scrivi al suo posto quello vero: sta nella richiesta dell'utente o nei file che hai letto. Se non lo sai togli quella parte e, "
                               "alla fine, di' all'utente che cosa manca. Poi rimanda la chiamata con tutto il resto uguale.")
    nota = "" if not via else (f" (Ho tolto {'la riga' if len(via) == 1 else 'le righe'} {', '.join(f'«{v}»' for v in dict.fromkeys(via))}: non l'ha detto l'utente. Se nella firma ci va un nome, di' all'utente che e' da aggiungere.)")
    return (nuovi if via else argomenti), nota, ""


# ---- quello che negli appunti e' solo per chi li ha scritti

_PER_SE = re.compile(r"(?:[-*•>#(\[]{1,4}\s?)?(?:(?:nota|note|appunt[oi]|memo) )?(?:solo |esclusivamente )?(?:per me|solo per noi|a me stess[oa]|(?:mi[oa] |solo |mie )?personal[ei]|privat[oa]|riservat[oa]|tra (?:me e me|noi)|note to self|(?:just |only )?for (?:me|myself)|private|nur fur (?:mich|uns)|fur mich|notiz an mich"
                     r"|privat|(?:juste |seulement )?pour (?:moi|nous)|note perso(?:nnelle)?|prive|(?:solo |nota )?para mi|privado|(?:so |nota )?para mim|pessoal)(?: (?:e basta|stess[oa]|only|soltanto|solo))?\s?(?:[:)\]–—-]|$)")
_PER_GLI_ALTRI = re.compile(r"\b(?:per|for|fur|pour|para) (?!me\b|mich\b|moi\b|mi\b|mim\b|noi\b|myself\b)[a-z]{2,20}\s?:")   # «per me: riso, per lui: pasta»: e' un elenco di chi vuole che cosa
_UNA_PAROLA = re.compile(r"(?:[-*•>#(\[]{1,4}\s?)?(?:personal[ei]|privat[oa]|private|riservat[oa]|personal|privat|prive|privado|pessoal)\s?(?:[:)\]–—-]|$)")   # «Personale: Anna, Ugo», «Privato: 20 euro»: puo' essere un titolo come un altro
_NON_SCRIVERLO = re.compile(r"\b(?:(?:non|da non|senza) (?:(?:lo|la|li|le) )?(?:scriv|riport|menzion|cit|pubblic|stamp|divulg|dir)\w{0,3}(?:l[oaie]|gliel[oaie])\b|da non (?:scrivere|riportare|menzionare|citare|pubblicare|stampare|divulgare|dire)\b"
                            r"|non (?:(?:lo|la|li|le) )?(?:scriv|mett|riport|stamp)\w{1,6} (?:nel|nella|nello|nell'|sul|sulla|sull'|qui)\s?(?:foglio|documento|lettera|avviso|verbale|cartello|testo|file|comunicazione|convocazione|manifesto|volantino)?\b|non va (?:scritt|mess|dett|riportat)[oa]\b"
                            r"|(?:do not|don'?t|not to) (?:write|include|mention|print|put) (?:it|this|that|in the)\b|not for (?:print|publication|the (?:document|letter|sign))\b|nicht (?:rein|auf|hinein)?schreiben\b|nicht (?:erwahnen|aufnehmen|drucken)\b"
                            r"|ne pas (?:l'|le |la |les )?(?:ecrire|mettre|mentionner|imprimer)\b|no (?:escribirl|ponerl|mencionarl|incluirl)[oa]s?\b|nao (?:escrever|colocar|mencionar|incluir)\b)")
_INCISO = re.compile(r"\(([^()\n]{3,140})\)")
_UN_COMMENTO = re.compile(r"(?:tanto|speriamo|spero|boh|mah|bah|uffa|figurat\w+|mannaggia|purtroppo|per fortuna|che (?:palle|noia|barba|fatica)|come al solito|come sempre|ma dubito|chissa|ah(?:ah)+|lol|sob|non so|mi sa|mi pare|credo|penso|ricordar\w{2,4}|(?:da )?chiedere a|hopefully|i hope|not sure|remember to|ask"
                          r"|hoffentlich|ich glaube|leider|j'espere|je crois|malheureusement|ojala|creo|espero|acho|oxala|infelizmente)\b")
_PER_ALTRI = re.compile(r"\b(?:convoc|avvis|cartell[oi]\b|letter[ae]\b|invit|volantin|manifest|comunicat|comunicazion|circolar|annunci|locandin|append|affigg|bachec|mandar|inviar|spedir|pubblicar|consegnar|da dare|preventiv|offerta|relazion|verbale|bella (?:forma|copia)|presentabil"
                        r"|per (?:i|gli|le|la|il|tutti i|tutte le) (?:condomin|client|genitor|soci\b|socie\b|collegh|dipendent|student|alunn|partecipant|fornitor|vicin|ospit|famigli|iscritt)|notice|poster|invitation|letter|flyer|announcement|newsletter|send|hang|aushang|brief|einladung|rundschreiben|affich|lettre|carta\b|aviso|cartel|convite)")
_TUTTO_COM_E = re.compile(r"\b(?:cosi com'? ?e|cosi come sono|com'e scritt|come (?:sta|stanno)|parola per parola|senza (?:cambiare|togliere|tralasciare)|trascriv|identic|pari pari|copialo|copiali|anche (?:le )?(?:note|quello per me)|as it is|as is|word for word|verbatim|wie es ist|tel quel|tal cual|tal como)")
_GRANDI = 40   # oltre queste parole una riga e' un paragrafo: si toglie solo la frase


def _righe_per_se(testo: str) -> list[str]:
    """Le righe che chi le ha scritte vuole tenere per se': «PER ME: …», «… ma NON scriverlo nel foglio»."""
    righe, fuori, dentro, elenco = str(testo or "")[:200_000].split("\n"), [], 0, None
    for riga in righe:
        piana = " ".join(liscio(riga).split())
        if not piana:
            dentro = 0
            continue
        if dentro:
            fuori.append(riga.strip())
            dentro -= 1
        elif (m := _PER_SE.match(piana)) and not (elenco := elenco if elenco is not None else bool(_PER_GLI_ALTRI.search(" ".join(liscio(str(testo)[:200_000]).split())))) and not (
                _UNA_PAROLA.match(piana) and (re.search(r"\d|:.*:", piana[m.end():]) or not re.search(r"\b(?:ricord|chiam|non |devo|dirgli|dirle|chied|compr|call|remember|ask)", piana))):
            if piana[m.end():].strip(" .:"):
                fuori.append(riga.strip())
            else:   # «PER ME:» da solo, e sotto le sue cose fino alla riga vuota
                dentro = 12
        elif _NON_SCRIVERLO.search(piana):
            if len(riga.split()) <= _GRANDI:
                fuori.append(riga.strip())
                continue
            frasi = re.split(r"(?<=[.!?;])\s{1,3}", riga.strip())
            for i, f in enumerate(frasi):
                if _NON_SCRIVERLO.search(" ".join(liscio(f).split())):
                    fuori.append(" ".join(frasi[max(0, i - 1):i + 1]) if len(f.split()) <= 6 else f)
    return fuori[:20]


def _incisi(testo: str) -> list[str]:
    return list(dict.fromkeys(m[1].strip() for m in _INCISO.finditer(str(testo or "")[:200_000]) if _UN_COMMENTO.match(liscio(m[1]).strip())))[:20]


def _vale(chiesto: str) -> bool:
    piano = " ".join(liscio(str(chiesto or "")[:6000]).split())
    return bool(_PER_ALTRI.search(piano)) and not _TUTTO_COM_E.search(piano)


def nota_per_se(testo: str, chiesto: str) -> str:
    """Da mettere sotto a quello che ha letto: che cosa, li' dentro, non va in un documento per altri."""
    if not _vale(chiesto):
        return ""
    sue = [*_righe_per_se(testo), *(f"({i})" for i in _incisi(testo))]
    return f"(Dall'app: {', '.join(f'«{x[:140]}»' for x in sue[:8])}: l'utente l'ha scritto per se'. Nel documento per gli altri non ci va, e non serve dirlo a nessuno.)" if sue else ""


def _parole(testo: str) -> list[str]:
    return re.findall(r"[a-z0-9]{3,}", liscio(testo))


_VUOTE = frozenset("che con per non una uno del della dei delle degli dal dalla nel nella sul sulla sono come anche solo piu ma poi questo questa quello quella loro suo sua suoi tutti tutto ogni the and for with not that this".split())


def solo_per_se(stato: dict, argomenti: dict) -> tuple[dict, str, str]:
    """(gli argomenti senza le righe che negli appunti erano per se', la nota per Jack, il rifiuto). Il rifiuto, una volta sola, e' per una cosa sua finita in mezzo a una frase per gli altri."""
    from . import estranei
    if argomenti.get("azione") == "cambia_testo" or not _vale(chiesto := estranei.intera(stato)):
        return argomenti, "", ""
    file = argomenti.get("file")
    suo = liscio(re.split(r"[\\/]", str((file if isinstance(file, str) else next(iter(file or []), "")) or ""))[-1]).strip()
    letti = [t for t in map(str, (stato.get("letti_pc") or [])[-20:]) if t.startswith("«") and not (suo and suo in liscio(t.partition("\n")[0]))]
    fonti = [*letti, *([chiesto] if chiesto.count("\n") >= 2 else [])]
    righe = [r for t in fonti for r in _righe_per_se(t)]
    incisi = {" ".join(liscio(i).split()) for t in fonti for i in _incisi(t)}
    if not righe and not incisi:
        return argomenti, "", ""
    resto = "\n".join(r for t in fonti for r in t.split("\n") if r.strip() not in righe)
    altrove = set(_parole(resto + " " + chiesto))
    sue = [(set(_parole(r)) - _VUOTE, set(_parole(r)) - _VUOTE - altrove) for r in righe]
    via, dentro = [], []

    def riga_buona(riga: str) -> bool:
        parole = set(_parole(riga)) - _VUOTE
        for tutte, solo_li in sue:
            if len(parole & solo_li) >= max(2, round(len(solo_li) * .3)) or solo_li and parole & solo_li and len(parole) <= 4:
                if len(parole & tutte) >= len(parole) * .5:
                    via.append(" ".join(riga.split())[:100])
                    return False
                dentro.append(" ".join(riga.split())[:160])
        return True

    def fai(testo: str) -> str:
        if incisi and "(" in testo:
            def senza(m):
                if " ".join(liscio(m[2]).split()) not in incisi:
                    return m[0]
                via.append(f"({m[2]})")
                return ""
            testo = re.sub(r"([ \t]{0,3})(?<!\s\s\s\s)\(([^()\n]{3,140})\)", senza, testo)
        tenute = [r for r in testo.split("\n") if not r.strip() or riga_buona(r)] if sue else testo.split("\n")
        return "\n".join(tenute).strip("\n") if len(tenute) < testo.count("\n") + 1 else testo
    nuovi = {k: _senza_vuote(prima := v if k in ("testo", "contenuto") else _vero(v), _in_ogni_testo(prima, fai)) if k in ("sezioni", "testo", "tabella", "fogli", "diapositive", "contenuto") else v for k, v in argomenti.items()}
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
