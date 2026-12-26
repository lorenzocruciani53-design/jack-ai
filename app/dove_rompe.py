"""I file in cui un programma si e' rotto, gia' aperti accanto alle sue scritte (26/12/2026).

Jack leggeva le scritte, poi apriva il file nominato dall'errore, poi quello che quel file usa: tre passaggi, ognuno con la sua attesa. I
nomi li dice l'errore: li legge l'app, tutti insieme. Solo file dentro la cartella della sessione, e solo di codice (mai .env o simili)."""
from __future__ import annotations

import asyncio
import re

CODICE = "py|js|jsx|ts|tsx|mjs|cjs|vue|svelte|astro|php|rb|go|rs|java|cs|css|scss|html"
_DOVE = re.compile(rf"File \"([^\"\n]{{1,300}}\.py)\", line \d+|((?:[A-Za-z]:)?[\w./\\@+-]{{1,260}}\.(?:{CODICE}))[:(]\d+")
_NON_SUOI = re.compile(r"(?i)(?:^|/)(?:node_modules|site-packages|dist-packages|\.venv|venv|\.next|dist|\.git)/|(?:^|/)\.")
_USA_PY = re.compile(r"(?m)^\s*(?:from ([\w.]{1,80}) import|import ([\w.]{1,80}))")
_USA_JS = re.compile(r"(?:from|import|require\()\s*['\"](\.{1,2}/[\w./-]{1,120})['\"]")
FILE, LUNGO = 3, 6_000


def nominati(testo: str, cartella: str) -> list[str]:
    """I file della cartella nominati negli errori, dall'ultimo (li' di solito c'e' la causa)."""
    radice, trovati = cartella.replace("\\", "/").rstrip("/") + "/", []
    for m in _DOVE.finditer(testo[-12_000:]):
        p = re.sub(r"^\./", "", (m[1] or m[2]).replace("\\", "/"))
        if p.lower().startswith(radice.lower()):
            p = p[len(radice):]
        if re.match(r"[A-Za-z]:|/", p) or ".." in p.split("/") or _NON_SUOI.search(p):
            continue
        if p in trovati:
            trovati.remove(p)
        trovati.append(p)
    return trovati[::-1]


def usati(percorso: str, testo: str) -> list[str]:
    """I file suoi che quel file usa: `from conti import sconto` -> conti.py."""
    qui, _, nome = percorso.rpartition("/")
    if nome.endswith(".py"):
        moduli = [(a or b).lstrip(".").replace(".", "/") + ".py" for a, b in _USA_PY.findall(re.sub(r"(?m)^\s*\d+\s*[|:\t]\s?", "", testo))]
        return [f"{qui}/{x}" if qui else x for x in moduli if x != ".py"][:6]
    if re.search(r"\.(?:jsx?|tsx?|mjs|cjs|vue|svelte)$", nome):
        fuori = []
        for x in _USA_JS.findall(testo)[:6]:
            parti = qui.split("/") if qui else []
            for y in x.split("/"):
                if y == ".." and parti:
                    parti.pop()
                elif y not in (".", ".."):
                    parti.append(y)
            x = "/".join(parti)
            fuori += [x] if re.search(rf"\.(?:{CODICE})$", x) else [x + "." + nome.rsplit(".", 1)[1]]
        return fuori
    return []


async def aperti(testo: str, cartella: str, leggi) -> str:
    """leggi(percorso) -> testo o "". Ritorna i file, pronti da mettere sotto le scritte del programma."""
    async def tutti(quali: list[str]) -> dict[str, str]:
        return {p: t for p, t in zip(quali, await asyncio.gather(*(leggi(p) for p in quali))) if t}
    letti = await tutti(nominati(testo, cartella)[:2])
    if letti and (altri := list(dict.fromkeys(x for p, t in letti.items() for x in usati(p, t) if x not in letti))[:6]):
        letti |= dict(list((await tutti(altri)).items())[:FILE - len(letti)])
    pezzi = [f"--- {p}\n{t[:LUNGO]}" + ("\n(continua: leggi_file)" if len(t) > LUNGO else "") for p, t in list(letti.items())[:FILE]]
    return "\n\nI file nominati dall'errore, come sono adesso (gia' letti dall'app, non rileggerli):\n" + "\n".join(pezzi) if pezzi else ""


# «Aggiungi gli orari a index.html»: il file che l'utente ha nominato e che c'e' si legge subito. Jack ci arrivava in due passaggi, guardando prima la cartella.
_NOME = re.compile(rf"(?<![\w./\\-])(?:[\w-]{{1,60}}/){{0,4}}[\w.-]{{1,80}}\.(?:{CODICE}|json|md|txt|toml|yml|yaml)(?![\w-])", re.I)
_NON_DA_LEGGERE = re.compile(r"(?i)\b(?:avvi|esegu|lanci|apr|mostr|elimin|cancell|rinomin|cre)\w*(?: (?:il|la|un|una|file|programma|script)){0,3} ['\"«`]?$")
_VOCE = re.compile(r"^( *)([^\s(][^(\n]*?)(/)?(?: \(([\d.,]+) ?(\w+)\)| \(…\))?$")


def detti(chiesto, cartella_vista: str) -> list[str]:
    """I file nominati nella richiesta che ci sono davvero (cartella_vista: l'elenco di pc_strumenti.schema), i piccoli e al massimo tre."""
    if not isinstance(chiesto, str) or not (nomi := [m for m in _NOME.finditer(chiesto[:3000]) if not _NON_DA_LEGGERE.search(chiesto[max(0, m.start() - 40):m.start()])]):
        return []
    ci_sono, dentro = {}, ""
    for riga in cartella_vista.splitlines():
        if not (m := _VOCE.match(riga)):
            continue
        if m[3]:
            dentro = "" if m[1] else m[2] + "/"
        elif not (m[5] or "").upper().startswith(("M", "G")) and not ((m[5] or "").upper() == "KB" and float(m[4].replace(",", ".")) > 40):
            ci_sono.setdefault(((dentro if m[1] else "") + m[2]).lower(), (dentro if m[1] else "") + m[2])
    trovati = []
    for m in nomi:
        n = m[0].lower()
        giusti = [ci_sono[n]] if n in ci_sono else [v for k, v in ci_sono.items() if k.endswith("/" + n)]
        if len(giusti) == 1 and giusti[0] not in trovati:   # due con lo stesso nome: quale lo decide Jack
            trovati += giusti
    return trovati[:FILE]


_UN_PROGRAMMA = re.compile(rf"(?i)\b(?:avvi|lanci|esegu|(?:fai|fa['’]) (?:partire|girare)|tien|accend|run|start)\w*\b[^.!?\n]{{0,60}}?(?:[\w-]\.(?:{CODICE}|sh|bat|ps1|exe)\b|\b(?:server|script|programma|comando|npm|npx|node|python|test|prove|build|sito|app)\b)")


def e_un_programma(chiesto) -> bool:
    """«Avvia server.py in sottofondo»: un programma sul suo PC, non un lavoro di Jack in sottofondo (sceglieva quello, 2 volte su 2 il 26/12/2026)."""
    return isinstance(chiesto, str) and bool(_UN_PROGRAMMA.search(chiesto[:2000]))
