"""Quello che in un documento dell'utente non deve finire (25/12/2026).

Provando Jack con un'AI vera:
- pulito(): la lettera a un candidato finiva con «[Nome azienda]», e sotto i saluti la firma era di chi ha creato Jack: quei nomi stanno nelle sue istruzioni, e li' non c'entrano niente;
- ripete(): per rimettere in un discorso il pezzo perso ha riscritto anche quello che c'era gia', e il discorso e' venuto doppio;
- nomi_giusti(): «Walter Pozzo.pdf», e nel curriculum c'era scritto «Walter Pozzi».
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
