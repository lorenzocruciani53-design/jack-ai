"""Sotto la firma dell'utente non ci va un telefono, una mail o un indirizzo che nessuno ha detto (26/12/2026).

Con un'AI vera, «la lettera la firmo io, Nadia Ferri, della Falegnameria Ferri»: sotto la firma c'erano una via e un telefono inventati. Una lettera cosi' parte, e chi risponde chiama un numero che non esiste.
- pulito(): dopo i saluti (e in cima, dove c'e' chi scrive) si tolgono i recapiti che non stanno in niente di quello che l'utente ha detto o che Jack ha letto. Se il recapito inventato sta in mezzo a una
  frase («chiamatemi allo…») il documento si ferma una volta sola, e lo toglie l'AI.
Solo quelli di chi scrive: l'indirizzo di un ufficio pubblico, fra i destinatari, l'AI puo' saperlo. Zitto se c'e' di mezzo una foto (i numeri di un biglietto da visita li ha letti l'AI, e qui non si vedono), se
l'utente vuole un modello o una cosa inventata, e se una lettura vecchia e' stata accorciata. Solo regole, sul server."""
from __future__ import annotations

import re

from . import da_non_scrivere
from .chi_firma import _SALUTO
from .quale_riga import liscio

_I = re.IGNORECASE
_FINTO = re.compile(r"\binvent(?:a|al[oaie]|ami|are|at[oaie]|iamo)\b|\bfint[oaie]\b|\b(?:di|un|per) esempio\b|\bfac[- ]?simile\b|\btemplate\b|\bmodell[oi]\b|\b(?:una|la) (?:storia|favola|fiaba)\b|\braccont[oi]\b|\bpersonagg\w{2}\b|\bfictional\b|\bfake\b|\bmade[- ]up\b|\bsample\b|\bdummy\b|\bvorlage\b|\bmod[eè]le\b|"
                    r"\bplantilla\b", _I)
_ETICHETTA = (r"(?:(?:tel(?:efono|\.)?|cell(?:ulare|\.)?|mobile|phone|fax|e-?mail|mail|posta(?: elettronica)?|pec|indirizzo|sede(?: legale)?|address|sito(?: web)?|web(?:site)?|recapit[oi]|contatt[oi]|contacts?|telefon|handy|adresse|tel[eé]fono|m[oó]vil|correo|direcci[oó]n|telefone|"
              r"endere[cç]o|t[eé]l(?:\.|[eé]phone)?|courriel)\s{0,2}[.:]{0,2}\s{0,3})")
_TEL = re.compile(r"(?<![\w.,/€$-])(?:\+\d{1,3}[ .-]?|00\d{2}[ .-]?)?\(?\d{2,5}\)?(?:[ ./-]{0,3}\d){4,11}(?![\w/€$]|[.,]\d)")
_MAIL = re.compile(r"[\w.+-]{1,40}@[\w-]{1,40}(?:\.[\w-]{2,20}){1,3}")
_SITO = re.compile(r"\b(?:https?://|www\.)[^\s,;<>«»]{4,80}", _I)
_VIA = re.compile(r"\b(?:via|viale|v\.le|piazza(?:le)?|p\.za|corso|c\.so|largo|vicolo|strada|contrada|localit[aà]|loc\.|borgo|salita|lungomare|rue|calle|avenida|plaza|rua)\s[^\n,;:|]{2,50}?,?\s{0,2}(?:n[.°]{0,2}\s?)?\d{1,4}(?:\s?/\s?\w|\s?[a-z])?\b(?:\s{0,2}[,–-]?\s{0,2}\d{5}\b(?:\s[A-ZÀ-Þ][^\n;|]{1,30})?)?|"
                  r"\b\d{1,4}\s(?:[A-Z][a-z]{1,20}\s){1,3}(?:Street|Road|Avenue|Lane|Drive|Square)\b|\b[A-ZÄÖÜ][a-zäöüß]{2,25}(?:straße|strasse|weg|platz)\s\d{1,4}\b", _I)
_FISCALE = re.compile(r"\b(?:p(?:artita|\.)?\s?i(?:va\b|\.v\.a\.)|c(?:odice|\.)?\s?f(?:iscale\b|\.)|vat(?:\sn(?:umber|o\.?))?\b|iban\b)[ .:]{0,4}(?=[A-Z0-9 ]{0,30}\d)[A-Z0-9][A-Z0-9 ]{7,33}\b", _I)
_CAP = re.compile(r"\A\W{0,4}\d{5}\s{1,3}[A-ZÀ-Þ][\w'’ ]{1,30}(?:\s?\([A-Z]{2}\))?\W{0,4}\Z")
_DATA = re.compile(r"\A\d{1,2}[ ./-]\d{1,2}[ ./-]\d{2,4}\Z|\A\d{4}[ ./-]\d{1,2}[ ./-]\d{1,2}\Z")
_SALUTI = re.compile(rf"(?:\A|[\s,;.*_]){_SALUTO}[ \t,.!*_]{{0,6}}\Z", _I)
_APRE = re.compile(r"\A[\s*_#-]{0,6}(?:spett|gentil|egregi|car[oaie]\b|stimat|al(?:la|l['’])?\s|oggetto\b|dear\b|to\b|subject\b|sehr geehrte|liebe|betreff\b|cher|ch[eè]re|objet\b|estimad|asunto\b|prezad|assunto\b)", _I)
_IN_FRASE = re.compile(r"\b(?:contatt|chiam|telefon|scriv|raggiung|rispond|trov|cerc|contact|call|reach|write|phone|erreich|kontakt|contact|appel|joign|contact|llam|escrib|lig|escrev)\w{0,5}(?:mi|ci|temi|teci|rmi|rci|\s(?:me|us|mich|uns|moi|nous))\b|\b(?:i miei|i nostri|my|our)\s(?:recapiti|contatti|numeri|contact|phone)", _I)
_RIGHE_FIRMA = 9
_IN_MEZZO = " \t-–—|,;•·/"


def _sa(stato: dict) -> tuple[str, str, str]:
    """Tutto quello che l'utente ha detto o che Jack ha letto: (le lettere e i numeri attaccati, solo i numeri, in minuscolo com'e')."""
    pezzi = [stato.get(k) for k in ("richiesta_intera", "chiesto", "user_message")] + [t for _c, t in stato.get("detti_prima") or []] + list((stato.get("documenti_letti") or {}).values()) + list(stato.get("letti_pc") or [])
    pezzi += [m.get("content") for m in stato.get("messages") or [] if isinstance(m, dict)] + [f[2] for f in stato.get("fatti_pc") or [] if len(f) > 2] + [str(stato.get("prefs") or "")]
    tutto = "\n".join(str(p)[:200_000] for p in pezzi if p)[:1_500_000]
    piatto = liscio(tutto)
    return re.sub(r"[^a-z0-9]", "", piatto), re.sub(r"\D", "", tutto), tutto.lower()


def _non_si_sa(stato: dict) -> bool:
    """Una foto o una lettura accorciata: il recapito puo' venire da li', e qui non si vede."""
    for m in stato.get("messages") or []:
        c = m.get("content") if isinstance(m, dict) else None
        if isinstance(c, list) and any(isinstance(p, dict) and p.get("type") == "image_url" for p in c) or isinstance(c, str) and ("risultato vecchio accorciato" in c or "[immagine" in c.lower()):
            return True
    return bool(stato.get("foto_allegate") or stato.get("media_utente"))


def _mai_visti(riga: str, sa: tuple[str, str, str]) -> list[tuple[int, int]]:
    """Dove stanno, in questa riga, i recapiti che non vengono da nessuna parte."""
    lettere, numeri, com_e = sa
    fuori = []
    for m in _MAIL.finditer(riga):
        if m[0].lower() not in com_e:
            fuori.append(m.span())
    for m in _SITO.finditer(riga):
        if m[0].lower().rstrip("./") not in com_e:
            fuori.append(m.span())
    for m in _FISCALE.finditer(riga):
        if len(n := re.sub(r"[^a-z0-9]", "", liscio(m[0]))[-11:]) > 7 and n not in lettere:
            fuori.append(m.span())
    for m in _VIA.finditer(riga):
        if (v := re.match(r"(.*?\d{1,4})(?!\d)", re.sub(r"[^a-z0-9 ]", " ", liscio(m[0])))) and re.sub(r"\s(?:n|num|numero|civico)\s", " ", v[1]).replace(" ", "") not in lettere:
            fuori.append(m.span())
    for m in _TEL.finditer(riga):
        n = re.sub(r"\D", "", m[0])
        if 8 <= len(n) <= 14 and not _DATA.match(m[0].strip()) and not any(a <= m.start() < b for a, b in fuori) and n[-9:] not in numeri and n[-8:] not in numeri:
            fuori.append(m.span())
    return sorted(set(fuori))


def _senza(riga: str, dove: list[tuple[int, int]]) -> str:
    """La riga senza quei pezzi, con le loro etichette e i trattini in mezzo."""
    for a, b in reversed(dove):
        prima, dopo = riga[:a], riga[b:]
        prima = re.sub(rf"(?i)(?:{_ETICHETTA}|(?<![\w])(?:n[.°]{{0,2}}|numero)\s?)\Z", "", prima)
        prima, dopo = prima.rstrip(_IN_MEZZO), dopo.lstrip(_IN_MEZZO + ".")
        riga = prima + (" " if prima and dopo else "") + dopo
    return riga.rstrip()


def _il_nome(righe: list[str]) -> str:
    """Chi firma: la prima riga dopo gli ultimi saluti. "" = non si capisce."""
    for i in range(len(righe) - 1, -1, -1):
        if _SALUTI.search(righe[i][:300]):
            return next((liscio(r).strip(" *_.,") for r in righe[i + 1:i + 5] if 3 < len(r.strip(" *_.,")) < 60 and not re.search(r"\d", r)), "")
    return ""


def pulito(stato: dict, argomenti: dict) -> tuple[dict, str, str]:
    """(gli argomenti senza i recapiti inventati, la nota per Jack, il rifiuto), come da_non_scrivere.pulito."""
    corpo = {k: da_non_scrivere._vero(v) if k != "testo" else v for k, v in argomenti.items() if k in ("sezioni", "testo", "contenuto") and v}
    if not corpo:
        return argomenti, "", ""
    tutto = []
    da_non_scrivere._in_ogni_testo(corpo, lambda t: tutto.append(t) or t)
    intero = "\n".join(tutto).replace("\\n", "\n")[:60_000]
    chiesto = " ".join(str(stato.get(k) or "") for k in ("richiesta_intera", "chiesto", "user_message"))[:20_000]
    if not (_TEL.search(intero) or _MAIL.search(intero) or _VIA.search(intero) or _SITO.search(intero) or _FISCALE.search(intero)) or _FINTO.search(chiesto) or _non_si_sa(stato):
        return argomenti, "", ""
    sa, nome, tolti, in_frase = _sa(stato), _il_nome(intero.split("\n")), [], []
    dove = {"firma": 0, "cima": bool(nome), "tolta": False}

    def fai(testo: str) -> str:
        a_capo = "\n" if "\n" in testo or "\\n" not in testo else "\\n"
        righe, fuori = testo.split(a_capo), []
        for i, riga in enumerate(righe):
            if _APRE.match(riga[:80]):
                dove.update(firma=0, cima=False)
            saluta = bool(_SALUTI.search(riga[:300]))
            visti = _mai_visti(riga[:600], sa) if len(riga) < 601 else []
            in_cima = dove["cima"] and i < 10 and nome in liscio("\n".join(righe[:10]))
            if visti and (dove["firma"] or in_cima) and not re.search(r"[a-zà-ÿ]{4}[.!?]\s+[A-ZÀ-Þ]", riga):
                tolti.extend(riga[a:b].strip() for a, b in visti)
                nuova = _senza(riga, visti)
                dove["tolta"] = True
                if re.search(r"\w", re.sub(_ETICHETTA, "", nuova, flags=_I)):
                    fuori.append(nuova)
            elif dove["tolta"] and (dove["firma"] or in_cima) and _CAP.match(riga) and re.sub(r"[^a-z0-9]", "", liscio(riga)) not in sa[0]:   # la citta' sotto a una via inventata
                tolti.append(riga.strip())
            else:
                if visti and _IN_FRASE.search(riga):
                    in_frase.extend(riga[a:b].strip() for a, b in visti)
                fuori.append(riga)
                if riga.strip():
                    dove["tolta"] = False
            if saluta:
                dove["firma"] = _RIGHE_FIRMA
            elif dove["firma"] and riga.strip():
                dove["firma"] -= 1
        return a_capo.join(fuori)

    nuovi = {k: da_non_scrivere._in_ogni_testo(v, fai) for k, v in corpo.items()}
    if in_frase and not stato.get("recapiti_detti"):
        stato["recapiti_detti"] = True
        return argomenti, "", (f"NON SCRITTO: nel testo c'e' {', '.join(f'«{x}»' for x in dict.fromkeys(in_frase))}, e non l'ha detto l'utente ne' sta in quello che hai letto: un recapito non si inventa. Rifai la chiamata con tutto il resto uguale e "
                               "senza quello; alla fine digli che, se vuole, lo aggiunge.")
    if not tolti:
        return argomenti, "", ""
    return {**argomenti, **nuovi}, f" (Dalla firma ho tolto {', '.join(f'«{x}»' for x in dict.fromkeys(tolti))}: non l'ha detto l'utente e non sta in quello che hai letto. Non rimetterlo; se serve un recapito, digli di aggiungerlo.)", ""
