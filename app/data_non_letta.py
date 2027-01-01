"""«Ho rifatto l'HACCP, l'attestato è nei download, correggi fino a quando vale» (1/1/2027).

Jack ha scritto nel curriculum «valido fino al 12 gennaio 2027», una data inventata, e l'attestato l'ha aperto dopo. Letto quello ha fatto il conto giusto, ha detto «fino al 12 novembre 2029, ho corretto», e nel documento c'era ancora l'altra.
- fermo(): una data al posto di un'altra, che nessuno ha detto e che non sta in niente di quello che ha letto: una volta si ferma e va a leggere;
- manca(): nel documento ha scritto una data mai letta, e nella risposta ne dice un'altra.
Le date contate («domani», «fra tre giorni») passano. Solo regole, sta sul server."""
from __future__ import annotations

import datetime as dt
import re

from .data_in_fondo import _MESI, _UNA_DATA, _di_che_giorno
from .dato_mai_detto import _A_PAROLE
from .quale_riga import liscio

_SCRITTI = (".docx", ".odt", ".txt", ".md", ".rtf")
_GIORNO_E_MESE = re.compile(rf"(?<!\d)(?:(\d{{1,2}})(?:°|º)?\s{{1,3}}({'|'.join(_MESI)})|(\d{{1,2}})[/.-](\d{{1,2}})|\d{{4}}-(\d{{1,2}})-(\d{{1,2}}))(?!\d)", re.I)
# «Rinnovato di un anno», «vale tre anni», «scade l'ultimo del mese»: la data la conta l'AI, e va bene
_CONTATA = re.compile(r"\b(?:un|due|tre|quattro|cinque|sei|dieci|\d{1,2})\s(?:ann[io]|mes[ei]|settiman[ae]|giorn[io])\b|\b(?:spost|rimand|anticip|posticip|prolung|rinnov)\w*|\binvent\w*|\ba caso\b|\besempio\b")


def _uno(a: dict) -> str:
    f = a.get("file")
    f = f[0] if isinstance(f, list) and len(f) == 1 else f
    return f if isinstance(f, str) else ""


def _visto(stato: dict, chiesto) -> str:
    """Tutto quello che l'AI ha avuto davanti in questa richiesta: le parole dell'utente, i documenti, i risultati."""
    pezzi = [str(chiesto or "")[:20_000], *(str(t or "")[:200_000] for t in (stato.get("documenti_letti") or {}).values())]
    pezzi += [str(m.get("content") or "")[:60_000] for m in stato.get("messages") or [] if isinstance(m, dict) and m.get("role") in ("tool", "user")]
    return "\n".join(pezzi)[:1_500_000]


def _giorni(testo: str) -> set[tuple[int, int]]:
    fuori = set()
    for m in _GIORNO_E_MESE.finditer(testo):
        if m[2]:
            fuori.add((int(m[1]), _MESI.index(m[2].lower()) + 1))
        elif m[3]:
            fuori.add((int(m[3]), int(m[4])))
        else:
            fuori.add((int(m[6]), int(m[5])))
    return fuori


def _nuove(a: dict) -> list[re.Match]:
    """Le date che si stanno scrivendo e che in quelle righe non c'erano."""
    prima = {_di_che_giorno(d) for d in _UNA_DATA.finditer(str(a.get("cerca") or "")[:4000])}
    return [d for d in _UNA_DATA.finditer(str(a.get("testo") or "")[:4000]) if _di_che_giorno(d) not in prima]


def fermo(stato: dict, azione: str, a: dict, chiesto) -> str:
    """Una volta per data. "" = si puo'."""
    if azione != "cambia_testo" or not _uno(a).lower().endswith(_SCRITTI) or not _UNA_DATA.search(str(a.get("cerca") or "")[:4000]) or not (nuove := _nuove(a)):
        return ""
    if _A_PAROLE.search(liscio(str(chiesto or "")[:6000])) or _CONTATA.search(liscio(str(chiesto or "")[:6000])):
        return ""
    visto, oggi = _giorni(_visto(stato, chiesto)), dt.date.today()
    strane = [d[0] for d in nuove if _di_che_giorno(d)[:2] not in visto | {(oggi.day, oggi.month)} and d[0] not in stato.get("date_dette_strane", ())]
    if not strane:
        return ""
    stato.setdefault("date_dette_strane", []).extend(strane)
    return (f"NON CAMBIATO ANCORA: «{strane[0]}» non l'ha detta l'utente e non sta in niente di quello che hai letto finora. Se sta in un documento che l'utente ha nominato, aprilo adesso e leggila li'. Se l'hai contata tu da una data vera, ripeti la stessa chiamata.")


def segna(stato: dict, azione: str, a: dict, ok: bool) -> None:
    """Le date scritte in questa richiesta dove ce n'era un'altra. Quelle cambiate di nuovo non valgono piu'."""
    if not ok or azione != "cambia_testo" or not _uno(a).lower().endswith(_SCRITTI):
        return
    via = {_di_che_giorno(d) for d in _UNA_DATA.finditer(str(a.get("cerca") or "")[:4000])}
    scritte = [x for x in stato.get("date_scritte") or [] if x["giorno"] not in via or x["file"] != _uno(a)]
    if via:
        scritte += [{"file": _uno(a), "giorno": _di_che_giorno(d), "data": d[0], "al_posto": sorted(via), "riga": next((r.strip()[:160] for r in str(a.get("testo") or "").split("\n") if d[0] in r), "")} for d in _nuove(a)]
    stato["date_scritte"] = scritte[:40]


def manca(stato: dict, risposta, chiesto) -> str:
    """Nel documento una data che nessuno ha detto, e nella risposta un'altra. "" = tornano."""
    scritte = [x for x in stato.get("date_scritte") or [] if x["file"]]
    if not scritte or not isinstance(risposta, str):
        return ""
    dette = {_di_che_giorno(d): d[0] for d in _UNA_DATA.finditer(risposta[:8000])}
    messe = {x["giorno"] for x in scritte}
    lette = {_di_che_giorno(d) for d in _UNA_DATA.finditer(_visto({**stato, "messages": []}, chiesto))} - messe
    for x in scritte:
        altre, nome = [d for g, d in dette.items() if g not in messe and g not in x["al_posto"]], re.split(r"[\\/]", x["file"])[-1]
        altre = [d for d in altre if _di_che_giorno(_UNA_DATA.search(d)) not in lette] or altre   # prima quella che ha contato lei: «rilasciato il 12 novembre 2026, vale fino al 12 novembre 2029»
        if x["giorno"] not in dette and x["giorno"] not in lette and altre:
            return (f"In «{nome}» hai scritto «{x['riga'] or x['data']}», e all'utente stai per dire «{'» e «'.join(altre[:3])}». Quale e' quella giusta? Se e' quella della risposta, nel documento non c'e' ancora: "
                    f"correggila adesso con pc_file_cambia, azione «cambia_testo», cerca «{x['data']}», testo la data giusta. Se e' giusta quella del documento, correggi la risposta.")
    return ""
