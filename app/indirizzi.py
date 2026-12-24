"""I siti scritti a memoria in una risposta esistono davvero? (24/12/2026)

«Vai sul Portale dell'Automobilista (portaleautomobilista.mit.gov.it)»: quell'indirizzo non c'e'. Su novecento risposte i siti inventati erano pochi, ma chi li apre
non trova niente, o ci trova qualcun altro. Si chiede alla rete se il nome esiste; quelli che vengono dalle pagine lette, dal manuale o da chi scrive non si toccano.
Se la rete tace o ci mette troppo la risposta resta com'e'."""
from __future__ import annotations

import asyncio
import re
import socket

TEMPO, AL_MASSIMO = 1.5, 6
_FINALI = "it|com|org|net|eu|gov|edu|info|io|app|me|tv|co|uk|de|fr|es|ch|shop|online|site|store"
_RE_SITO = re.compile(rf"(?i)(?<![\w@/.-])(?P<capo>https?://)?(?P<sito>(?:[a-z0-9](?:[a-z0-9-]{{0,61}}[a-z0-9])?\.){{1,4}}(?:{_FINALI}))(?![\w-]|\.\w)(?P<resto>/[^\s)>\]\"'«»]{{0,300}})?")
_RE_CODICE = re.compile(r"(?ms)^```(?!testo)[^\n]*\n.*?^```[ \t]*$|`[^`\n]+`")
_NON_C_E = {socket.EAI_NONAME, getattr(socket, "EAI_NODATA", socket.EAI_NONAME), 11001, 11004}
_VISTI: dict[str, str] = {}   # i siti gia' cercati da questo server: il nome che si apre, "" se non c'e'


def _nomi(testo: str) -> list[str]:
    return list(dict.fromkeys(m["sito"].lower() for m in _RE_SITO.finditer(_RE_CODICE.sub(" ", testo or ""))))


def da_cercare(risposta: str, saputi: str) -> list[str]:
    """I siti che ha scritto di testa sua: non ci sono nei messaggi, nelle pagine lette e nelle note. saputi: tutto quel testo."""
    if not isinstance(risposta, str) or "." not in risposta or not (nomi := _nomi(risposta)):
        return []
    saputi = (saputi or "").lower()
    return [n for n in nomi if n not in saputi and n.removeprefix("www.") not in saputi][:AL_MASSIMO]


async def come_si_apre(sito: str) -> str:
    """Il nome che si apre: lui, o lui col www davanti. "" solo se la rete risponde che non c'e' ne' l'uno ne' l'altro."""
    if sito in _VISTI:
        return _VISTI[sito]
    altro = sito.removeprefix("www.") if sito.startswith("www.") else f"www.{sito}"
    for nome in (sito, altro):
        try:
            await asyncio.wait_for(asyncio.get_running_loop().getaddrinfo(nome, 443), TEMPO)
            break
        except socket.gaierror as exc:
            if exc.errno not in _NON_C_E:
                return sito   # la rete non lo sa dire: resta com'era
        except (OSError, asyncio.TimeoutError, UnicodeError, ValueError):
            return sito
    else:
        nome = ""
    if len(_VISTI) > 2000:
        _VISTI.clear()
    _VISTI[sito] = nome
    return nome


def togli(risposta: str, inventati: list[str]) -> str:
    """La risposta senza quei siti: «sul Portale (sito.it)» -> «sul Portale», «vai su sito.it» -> «vai sul sito ufficiale»."""
    if not inventati:
        return risposta
    pezzi, fino = [], 0

    def a_posto(testo: str) -> str:
        for sito in inventati:
            qui = rf"(?:https?://)?{re.escape(sito)}(?![\w-]|\.\w)(?:/[^\s)>\]\"'«»]{{0,300}})?"
            testo = re.sub(rf"(?i)\b(il sito|l['’]indirizzo|il portale)((?: (?:web|internet|ufficiale|giusto|corretto)){{0,3}}) (?:è|e'|:) ?[*_«\"]{{0,3}}{qui}[*_»\"]{{0,3}}",
                           lambda m: ("Cerca" if m[1][0].isupper() else "cerca") + " il sito ufficiale su internet", testo)
            testo = re.sub(rf"(?i)\[([^\[\]\n]{{1,200}})\]\({qui}\)", lambda m: "sito ufficiale" if sito in m[1].lower() else m[1], testo)
            testo = re.sub(rf"(?i) ?\((?:il sito (?:e|è) |sito:? |su |vai su |link:? )?{qui}\)", "", testo)
            testo = re.sub(rf"(?i)\b(sul|dal|nel|al|del|il) sito:? {qui}", r"\1 sito ufficiale", testo)
            testo = re.sub(rf"(?i)\b(su|da|in|a|di) {qui}", lambda m: {"su": "sul", "da": "dal", "in": "nel", "a": "al", "di": "del"}[m[1].lower()] + " sito ufficiale", testo)
            testo = re.sub(rf"(?i)(?<![\w@/.-]){qui}", "il sito ufficiale", testo)
        # «sul sito ufficiale **il sito ufficiale**»: il nome che si dava dopo «sito ufficiale» non si ripete.
        testo = re.sub(r"(?i)\b(sito (?:web )?ufficiale)((?: (?!(?:è|e|sono)\b)[\w'’]+){0,4}?)(?:, (?:che )?è|,| :|:| -| –)? ?[(*_«\"]{0,3}(?:(?:il|sul|del|dal|al|nel) )?sito ufficiale[)*_»\"]{0,3}", r"\1\2", testo)
        return testo
    for m in _RE_CODICE.finditer(risposta):
        pezzi += [a_posto(risposta[fino:m.start()]), m[0]]
        fino = m.end()
    return "".join(pezzi) + a_posto(risposta[fino:])


async def veri(risposta: str, saputi: str) -> str:
    nomi = da_cercare(risposta, saputi)
    if not nomi:
        return risposta
    aperti = await asyncio.gather(*(come_si_apre(n) for n in nomi))
    risposta = togli(risposta, [n for n, a in zip(nomi, aperti) if not a])
    for sito, nome in zip(nomi, aperti):
        if nome and nome != sito and nome.startswith("www."):   # senza www non si apre
            risposta = re.sub(rf"(?i)(?<![\w@/.-])((?:https?://)?){re.escape(sito)}(?![\w-]|\.\w)", lambda m: m[1] + nome, risposta)
    return risposta
