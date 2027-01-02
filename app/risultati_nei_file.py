"""Il risultato di un conto scritto dentro a una pagina web, a un .csv, o sopra ai dati dell'utente (2/1/2027).

pagina(): in un .html la tabella usciva con le barrette; qui diventano righe, celle o voci, secondo dove sta {{nome}}. gia_la_testata(): «Nome;Punti» scritto dall'AI, e sotto di nuovo «Nome;Punti».
sopra(): l'utente ha chiesto davvero di cambiare quello che c'e' gia' scritto nel suo foglio? «Quanto deve ancora ciascuno dopo la modifica di ieri?» e' una domanda, e la quota vera diventava il resto da pagare. Nel dubbio no. Solo regole, sul server."""
from __future__ import annotations

import html
import json
import re

from .quale_riga import liscio

_SEGNO = re.compile(r"<(/?)(table|thead|tbody|tr|td|th|ul|ol|li|select|script|style|textarea)\b[^<>]{0,400}>", re.I)


def _dentro(prima: str) -> str:
    """L'ultimo pezzo di pagina aperto e non ancora chiuso."""
    aperti: list[str] = []
    for m in _SEGNO.finditer(prima[-60_000:]):
        nome = m[2].lower()
        if not m[1]:
            aperti.append(nome)
        elif nome in aperti:
            while aperti.pop() != nome:
                pass
    return aperti[-1] if aperti else ""


def pagina(v, prima: str, righe: list[list[str]], testata: bool, in_fila: str) -> str:
    """v scritto in quel punto della pagina. righe: il risultato come tabella di parole; testata: la prima riga sono i nomi delle colonne; in_fila: su una riga sola."""
    dove = _dentro(prima)
    if dove == "script":
        return json.dumps(v, ensure_ascii=False, default=str).replace("</", "<\\/")
    if not isinstance(v, (list, dict)) or dove in ("td", "th", "li", "style", "textarea"):
        return html.escape(in_fila, quote=False)
    if not v:
        return "<li>nessuno</li>" if dove in ("ul", "ol") else f"<tr><td>{'nessuno'}</td></tr>" if dove in ("table", "thead", "tbody") else "nessuno"
    scritte = [[html.escape(x, quote=False) for x in r] for r in righe]
    if dove == "tr":
        return "".join(f"<td>{x}</td>" for r in scritte for x in r)
    if dove in ("ul", "ol"):
        return "\n".join(f"<li>{' - '.join(r)}</li>" for r in scritte[1 if testata else 0:])
    if dove == "select":
        return "\n".join(f"<option>{r[0]}</option>" for r in scritte[1 if testata else 0:])
    una = lambda r, che="td": "<tr>" + "".join(f"<{che}>{x}</{che}>" for x in r) + "</tr>"  # noqa: E731
    if dove in ("table", "thead", "tbody"):
        gia = "<th" in prima[prima.lower().rfind("<table"):].lower()   # la testata l'ha gia' scritta l'AI
        return "\n".join(([] if not testata or gia else [una(scritte[0], "th")]) + [una(r) for r in scritte[1 if testata else 0:]])
    if isinstance(v, list) and not testata and all(len(r) == 1 for r in scritte):
        riga = prima.rpartition("\n")[2]
        return "<ul>\n" + "\n".join(f"<li>{r[0]}</li>" for r in scritte) + "\n</ul>" if not re.sub(r"<[^<>]{0,400}>", "", riga).strip() and not re.search(r"<(?:p|span|h[1-6]|b|strong|em|a)\b[^<>]{0,400}>\s*\Z", riga, re.I) else html.escape(in_fila, quote=False)
    return "<table>\n" + "\n".join(([una(scritte[0], "th")] if testata else []) + [una(r) for r in scritte[1 if testata else 0:]]) + "\n</table>"


def gia_la_testata(prima: str, testata: list[str], segno: str = ";") -> bool:
    """La riga subito sopra a {{nome}} e' gia' quella coi nomi delle colonne? Uguale; o la prima del file, con tante caselle quante le nostre e senza numeri."""
    if not prima.endswith("\n"):
        return False
    righe = [r for r in prima.split("\n") if r.strip()]
    if segno == "|" and righe and re.fullmatch(r"[\s|:-]{3,}", righe[-1]) and "-" in righe[-1]:
        righe = righe[:-1]
    if not righe:
        return False
    caselle = [liscio(x).strip(' "') for x in (righe[-1].strip().strip("|") if segno == "|" else righe[-1]).split(segno)]
    return caselle == [liscio(x).strip() for x in testata] or len(caselle) == len(testata) >= 2 and all(caselle) and not any(re.search(r"\d", x) for x in caselle) and (segno == "|" or len(righe) == 1)


_LO = r"(?:m[ei]|ce|ve|te)?(?:l[oaie]|ne)?"
# un ordine, «aggiorna», «correggimelo»; o «puoi aggiornare», «mi aggiorni», «va aggiornata»
_ORDINE = re.compile(rf"\b(?:aggiorna|sistema|compila|modifica|ricalcola|correggi|riempi|sostituisci|riscrivi|cambia|rifa|rifai|rifam){_LO}\b"
                     r"|\b(?:aggiorna|sistema|compila|modifica|ricalcola|correg?ge|riempi|sostitui|riscrive|cambia|rifa)r(?:e|l[oaie]|mel[oaie])\b"
                     r"|\bmi (?:aggiorni|sistemi|compili|modifichi|ricalcoli|correggi|riempi|sostituisci|riscrivi|cambi|rifai)\b"
                     r"|\b(?:va|vanno|sia|siano) (?:aggiornat|sistemat|compilat|modificat|ricalcolat|corrett|riempit|sostituit|riscritt|cambiat|rifatt)[oaie]\b|\bmetti(?:mel[oaie]|l[oaie]|mi)? (?:a posto|in ordine|giust[oaie])\b")
_NOME = re.compile(r"(?:\b(?:il|la|lo|una?|uno|del|della|nel|nella|dal|dalla|al|alla|col|questo|questa|quel|quella|ogni|che|chi|si|se|non|senza|dopo|prima|quando|lui|lei|nuovo|nuova|ultima|ultimo|ho|hai|ha|e' stata|e' stato) |l'|un')\Z")   # «il sistema dice», «la modifica di ieri», «non cambiare»
_DI_CHE = re.compile(r"\b(?:fogli[oa]|file|excel|tabella|colonn[ae]|casell[ae]|cell[ae]|document[oi]|elenco|lista|registro|prospetto|valor[ei]|numeri|dati|cifre|riga|righe|tutto)\b|\.xlsx?\b")


def sopra(chiesto, colonne=(), documento: str = "") -> bool:
    """Ha chiesto di cambiare quello che nel suo foglio c'e' gia'? Serve un ordine, e che parli del foglio, di una sua colonna o di quel documento."""
    t = " ".join(liscio(str(chiesto or "")[:6000]).replace("’", "'").split())
    sue = [c for c in (" ".join(liscio(str(x)).split()) for x in colonne) if len(c) >= 3]
    if documento and len(nome := re.sub(r"\.\w{2,5}\Z", "", re.split(r"[\\/]", liscio(documento))[-1]).strip()) >= 3:
        sue.append(nome)
    for pezzo in re.split(r"(?<=[?!;])\s|(?<=\w)\.\s|\n", t):
        for m in _ORDINE.finditer(pezzo):
            if _NOME.search(pezzo[max(0, m.start() - 14):m.start()]):
                continue
            dopo = re.split(r"[,;:]| e (?:poi|dimmi|fammi|mandami)\b| ma\b", pezzo[m.end():m.end() + 110])[0]
            attaccato = re.search(r"(?:l[oaie])\Z", m[0]) and len(m[0]) > 7 and not re.fullmatch(r"ricalcola|compila", m[0])
            if re.match(r"va|sia", m[0]):   # «la colonna Quota va aggiornata»
                dopo = pezzo[max(0, m.start() - 60):m.start()]
            if attaccato or _DI_CHE.search(dopo) or any(re.search(rf"(?<!\w){re.escape(s)}(?!\w)", dopo) for s in sue):
                return True
    return False
