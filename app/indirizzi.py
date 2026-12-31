"""I siti scritti a memoria in una risposta esistono davvero? (24/12/2026)

«Vai sul Portale dell'Automobilista (portaleautomobilista.mit.gov.it)»: quell'indirizzo non c'e'. Su novecento risposte i siti inventati erano pochi, ma chi li apre
non trova niente, o ci trova qualcun altro. Si chiede alla rete se il nome esiste; quelli che vengono dalle pagine lette, dal manuale o da chi scrive non si toccano.
Se la rete tace o ci mette troppo la risposta resta com'e'."""
from __future__ import annotations

import asyncio
import itertools
import re
import socket
from urllib.parse import quote_plus

import httpx

TEMPO, AL_MASSIMO = 1.5, 6
_FINALI = "it|com|org|net|eu|gov|edu|info|io|app|me|tv|co|uk|de|fr|es|ch|shop|online|site|store"
_RE_SITO = re.compile(rf"(?i)(?<![\w@/.-])(?P<capo>https?://)?(?P<sito>(?:[a-z0-9](?:[a-z0-9-]{{0,61}}[a-z0-9])?\.){{1,4}}(?:{_FINALI}))(?![\w-]|\.\w)(?P<resto>/[^\s)>\]\"'«»]{{0,300}})?")
_RE_CODICE = re.compile(r"(?ms)^```(?!testo)[^\n]*\n.*?^```[ \t]*$|`[^`\n]+`")
_NON_C_E = {socket.EAI_NONAME, getattr(socket, "EAI_NODATA", socket.EAI_NONAME), 11001, 11004}
_VISTI: dict[str, str] = {}   # i siti gia' cercati da questo server: il nome che si apre, "" se non c'e'


# Qui quel nome non e' un posto dove mandare qualcuno: un dominio da registrare, una truffa di cui si parla, un esempio (30/12/2026: «puoi registrare trattoriaverdolini.it» diventava «puoi registrare il sito ufficiale»).
_NON_CI_SI_VA = re.compile(r"(?i)\b(?:domini\w*|domains?|truff\w*|phishing|scam\w*|fake|inesistent\w*|inventat\w*|non (?:esist\w+|fidar\w*|cliccar\w*|aprir\w*))\b")
# Queste parole invece si dicono anche di altro: «il modulo è disponibile su www…», «ingresso libero, si prenota su www…», «se il codice è sbagliato vai su www…» mandano li', e il sito inventato passava (30/12/2026).
_DEL_NOME = re.compile(r"(?i)\b(?:registra(?:re|lo|to|rlo|rne|bile)?|liber[oi]|disponibil[ei]|available|fals[oaie]|fint[oaie]|sospett\w*|imit\w+|sbagliat\w*)\b")
_MANDA_LI = re.compile(r"(?i)(?:\b(?:disponibil[ei]|available|liber[oi])\s(?:(?:solo|anche|online|gratis|direttamente|only)\s){0,2}|\b(?:vai|andare|entra(?:re)?|acced\w{1,3}|collegati|prenot\w{1,5}|compil\w{1,5}|scaric\w{1,5}|segnal\w{1,7}|trov\w{1,4}|registra(?:ti|rsi|rti|rlo|re)|iscriv\w{1,5}|consult\w{1,5}|verific\w{1,5}|"
                       r"controll\w{1,5}|compr\w{1,5}|acquist\w{1,5}|info\w{0,10}|orari|bigliett\w|book\w{0,3}|buy|find|go|see)\b[^.,;!?\n]{0,40}\s)(?:su|sul sito|sul portale|nel sito|al sito|dal sito|on|at|from|to)(?:\s(?:web|internet|ufficiale|del\w{0,2}\s\w{2,20})){0,2}\s{0,2}[*_«\"`:(]{0,4}\s{0,2}$")
_PARLA_DI_UN_IMBROGLIO = re.compile(r"(?i)\b(?:link|sms|e-?mail|mail|messaggi\w{0,2}|sit[oi]\s(?:\w+\s){0,2}?(?:fals|fint|sospett|sbagliat)\w|indirizz[oi]\s(?:\w+\s){0,2}?(?:fals|fint|sospett|sbagliat)\w)\b")
_UN_ESEMPIO = re.compile(r"(?i)\b(?:esempi\w*|example|tipo|magari|potrebbe|potresti chiamar\w*|ipotetic\w*|chiamat[oa]|nome del sito)\b")
_CI_SI_VA = re.compile(r"(?i)(?:\b(?:su|sul|sul sito|vai (?:su|a|sul sito)|apri|visita|collegati (?:a|al sito)|dal sito|nel sito|al sito|sito(?: \w+){0,3}|portale(?: \w+){0,3}|on|at|visit|go to)\s{0,2}|\(\s{0,2})[*_«\"`:]{0,4}\s{0,2}$")
_VUOLE_UN_NOME = re.compile(r"(?i)\b(?:domini\w*|domains?|registrar\w* (?:il|un) sito|nom[ei] (?:per|del|al|a) (?:(?:il|un|mio|nostro|questo) ){0,3}(?:sito|blog|negozio|e-?commerce|portale|shop)|come (?:(?:si )?pot\w+ chiam\w+|chiam\w+|lo chiam\w+) (?:il |lo |un |mio |nostro |questo ){0,3}(?:sito|blog|negozio|e-?commerce|portale|shop))\b")
_ANCHE_NEL_CODICE = {"info", "io", "app", "me", "tv", "co", "shop", "online", "site", "store", "net"}   # «logger.info», «Jack.app», «System.Net»: da soli non sono siti


def _nomi(testo: str) -> list[str]:
    fuori, titolo = {}, ""
    for riga in _RE_CODICE.sub(" ", testo or "").split("\n"):
        voce = re.match(r"\s{0,12}(?:[-•*]|\d{1,3}[.)])\s", riga)
        for frase in re.split(r"(?<=[.!?])\s", riga[:4000]):
            trovati = list(itertools.islice(_RE_SITO.finditer(frase), 40))
            if not trovati:
                continue
            detto = f"{titolo if voce else ''} {_RE_SITO.sub(' ', frase)}"   # «Qualche dominio libero:» e sotto l'elenco; le parole dentro all'indirizzo non contano
            niente, esempio = _NON_CI_SI_VA.search(detto), _UN_ESEMPIO.search(detto)
            del_nome = _DEL_NOME.search(detto if re.search(r"(?i)\b(?:nom[ei]|names?|liber[oi])\b", titolo) else _RE_SITO.sub(" ", frase))   # «Moduli disponibili:» e sotto i siti: quelli non sono nomi da prendere
            for m in trovati:
                sito = m["sito"]
                if del_nome and (not _MANDA_LI.search(frase[max(0, m.start() - 90):m.start()]) or _PARLA_DI_UN_IMBROGLIO.search(detto)):
                    continue
                a_posta = bool(m["capo"] or sito.lower().startswith("www.") or _CI_SI_VA.search(frase[max(0, m.start() - 40):m.start()]))   # «vai su…», «https://…»
                if niente or esempio and not a_posta or not a_posta and (sito.rsplit(".", 1)[-1].lower() in _ANCHE_NEL_CODICE or re.search(r"[a-z][A-Z]", sito)):
                    continue
                fuori[sito.lower()] = 1
        if riga.strip() and not voce:
            titolo = riga[-300:] if riga.rstrip(" *_").endswith(":") else ""
        if len(fuori) > 40:
            break
    return list(fuori)


def da_cercare(risposta: str, saputi: str, chiesto: str = "") -> list[str]:
    """I siti che ha scritto di testa sua: non ci sono nei messaggi, nelle pagine lette e nelle note. saputi: tutto quel testo."""
    if not isinstance(risposta, str) or "." not in risposta or _VUOLE_UN_NOME.search(str(chiesto or "")[:2000]) or not (nomi := _nomi(risposta)):
        return []
    saputi = (saputi or "").lower()
    return [n for n in nomi if n not in saputi and n.removeprefix("www.") not in saputi][:AL_MASSIMO]


# ------------------------------------------------------------------ il sito c'e', e quella pagina?
_CON_LA_PAGINA = re.compile(r"(?i)https?://(?P<sito>(?:[a-z0-9-]{1,63}\.){1,4}[a-z]{2,15})(?P<resto>/[^\s)>\]\"'«»`]{2,300})")
_VISTE: dict[str, bool] = {}   # le pagine gia' chieste: True = non c'e'
# Qui «non trovata» vuol dire anche «non e' tua»: un progetto privato, un documento condiviso, un profilo chiuso.
_CI_VUOLE_L_ACCESSO = re.compile(r"(?i)(?:^|\.)(?:github|gitlab|bitbucket|google|notion|dropbox|facebook|instagram|linkedin|tiktok|x|twitter|microsoft|sharepoint|live|office|icloud|slack|trello|atlassian|figma|canva|vercel|netlify|render|onrender|supabase|whatsapp|telegram|discord|zoom|openai|anthropic|claude)\.[a-z]{2,10}$|(?:^|\.)(?:t\.me|wa\.me|localhost|test|local)$")
_PAGINA_ERRORE = re.compile(r"(?i)\b(?:404|not[ -]?found|(?:pagina|page|contenuto)[ -]non[ -](?:trovat|esist|disponibil)\w*|non (?:e'|è) stata trovata|seite nicht gefunden|page introuvable|no encontrada)\b")


_NON_SI_E_APERTO = re.compile(r"«[^«»\n]{1,120}» non si apre:[^\n]{0,400}")


def aperti_davvero(saputi: str) -> str:
    """«bo.comune.it» non si apre: l'indirizzo non esiste»: averlo provato non vuol dire averlo letto."""
    return _NON_SI_E_APERTO.sub(" ", saputi or "")


def ne_parla(risposta) -> bool:
    return isinstance(risposta, str) and bool(_RE_SITO.search(risposta) or _CON_LA_PAGINA.search(risposta))


def pagine_mai_lette(risposta: str, saputi: str) -> list[str]:
    """«https://www.comune.bologna.it/farmacie-di-turno»: il sito e' vero, la pagina l'ha scritta a memoria (30/12/2026)."""
    if not isinstance(risposta, str) or "://" not in risposta:
        return []
    saputi = (saputi or "").lower()
    tutte = dict.fromkeys(m[0].rstrip(".,;:!?*_") for m in _CON_LA_PAGINA.finditer(_RE_CODICE.sub(" ", risposta)))
    return [u for u in tutte if len(u) <= 200 and not re.search(r"[?@]|%[0-9a-f]{2}", u, re.I) and not _CI_VUOLE_L_ACCESSO.search(_CON_LA_PAGINA.match(u)["sito"]) and u.lower().rstrip("/") not in saputi and re.sub(r"(?i)^https?://(?:www\.)?", "", u).lower().rstrip("/") not in saputi][:4]


# I negozi grandi ai programmi non rispondono, e la prova qui sotto diceva «nel dubbio resta»: due telefoni diversi con lo stesso codice, inventato (30/12/2026).
_SCHEDA_DI_NEGOZIO = re.compile(r"(?i)^https?://(?:www\.|m\.)?(?:(?P<amazon>amazon\.[a-z.]{2,6})/(?:[^/\s]{1,160}/)?(?:dp|gp/product|gp/aw/d)/\w|(?P<ebay>ebay\.[a-z.]{2,6})/itm/|(?:[a-z]{2}\.)?aliexpress\.[a-z.]{2,6}/item/|vinted\.[a-z.]{2,6}/items/\d|[a-z.]{0,6}wallapop\.com/item/|subito\.it/\S{1,200}\d\.htm)")
_TITOLO_SOPRA = re.compile(r"(?m)^[ \t>]{0,6}(?:#{1,5}[ \t]+(?P<a>[^\n]{3,120})|(?:[-*•][ \t]+|\d{1,2}[.)][ \t]+)?\*\*(?P<b>[^*\n]{3,120})\*\*|\|[ \t]*(?P<c>[^|\n]{3,80})\|)")


def _di_che_cosa(risposta: str, dove: int) -> str:
    """Il nome del prodotto a cui appartiene quel collegamento: il titolo piu' vicino, sopra o sulla stessa riga."""
    ultimo = None
    for m in _TITOLO_SOPRA.finditer(risposta, max(0, dove - 900), dove):
        ultimo = m
    if not ultimo:
        return ""
    nome = re.split(r"\s[–—|:(]|\s-\s|[(€|]", re.sub(r"[*_`#]", "", re.sub(r"^\W*\d{1,2}[.)]\s*", "", next(x for x in ultimo.groups() if x))))[0].strip(" .:,–—-")
    return nome if 2 <= len(nome.split()) <= 9 and re.search(r"[^\W\d_]{3}", nome) else ""


def senza_schede_inventate(risposta: str, saputi: str) -> str:
    """Al posto della scheda inventata, la ricerca di quel prodotto nello stesso negozio; se il nome non si capisce, la prima pagina."""
    for u in pagine_mai_lette(risposta, saputi):
        if not (m := _SCHEDA_DI_NEGOZIO.match(u)):
            continue
        for x in reversed(list(re.finditer(rf"{re.escape(u)}(?![\w/=&%#-])", risposta))):
            nome = quote_plus(_di_che_cosa(risposta, x.start()))
            giusto = f"https://www.{m['amazon']}/s?k={nome}" if m["amazon"] and nome else f"https://www.{m['ebay']}/sch/i.html?_nkw={nome}" if m["ebay"] and nome else f"https://{_CON_LA_PAGINA.match(u)['sito']}"
            risposta = risposta[:x.start()] + giusto + risposta[x.end():]
    return risposta


async def _non_c_e_la_pagina(url: str) -> bool:
    """Solo se il sito risponde che quella pagina non esiste. Lento, chiuso ai programmi, o con una pagina sua per gli errori: nel dubbio il collegamento resta."""
    if url in _VISTE:
        return _VISTE[url]
    from . import webpage   # solo qui: si porta dietro la lettura delle pagine
    try:
        await asyncio.wait_for(asyncio.to_thread(webpage._host_consentito, url), TEMPO)
        async with webpage._cliente(TEMPO) as c, c.stream("GET", url, headers={"User-Agent": "Mozilla/5.0 (compatible; JackBot/1.0)"}) as r:
            manca = r.status_code in (404, 410) or r.status_code in (301, 302, 303, 307, 308) and bool(_PAGINA_ERRORE.search(r.headers.get("location", "")[:300]))
            if r.status_code == 200:   # «Pagina non trovata», detto con un «va tutto bene»
                inizio = b""
                async for pezzo in r.aiter_bytes():
                    inizio += pezzo
                    if b"</title>" in inizio.lower() or len(inizio) > 60_000:
                        break
                manca = bool((t := re.search(rb"(?is)<title[^>]{0,200}>(.{0,300}?)</title>", inizio)) and _PAGINA_ERRORE.search(t[1].decode("utf-8", "replace")))
    except (webpage.LetturaLinkError, httpx.HTTPError, OSError, asyncio.TimeoutError, UnicodeError, ValueError):
        return False
    if len(_VISTE) > 2000:
        _VISTE.clear()
    _VISTE[url] = manca
    return manca


def alla_porta(risposta: str, pagine: list[str]) -> str:
    """Il collegamento porta alla prima pagina di quel sito, che c'e'."""
    for u in pagine:
        sito = _CON_LA_PAGINA.match(u)
        risposta = re.sub(rf"{re.escape(u)}(?![\w/=&%#-])", f"https://{sito['sito']}", risposta) if sito else risposta
    return risposta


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
            # fra altri siti, o da solo nella sua riga: si toglie e basta. «Da siti di riferimento (il sito ufficiale, orari.it)» non era vero (30/12/2026)
            testo = re.sub(rf"(?i)(?<=\(){qui}(?:, ?| e | o )", "", testo)
            testo = re.sub(rf"(?i)(?:, ?| e | o ){qui}(?=\)|,)", "", testo)
            testo = re.sub(rf"(?im)^[ \t]*(?:[-•*]|\d{{1,2}}[.)])[ \t]+[*_`]{{0,3}}{qui}[*_`]{{0,3}}[ \t.;,]*(?:\n|\Z)", "", testo)
            testo = re.sub(rf"(?i) ?[—–] ?[*_`]{{0,3}}{qui}[*_`]{{0,3}}(?= [—–] |[ \t]*(?:\n|\Z)|[.;,] )", "", testo)
            testo = re.sub(rf"(?i)\b(sul|dal|nel|al|del|il) sito:? (\*\*|__|[*_\"]?){qui}\2(?!/)", r"\1 sito ufficiale", testo)   # anche in grassetto: «su **www…**» diventava «su **il sito ufficiale**»
            testo = re.sub(rf"(?i)\b(su|da|in|a|di) (\*\*|__|[*_\"]?){qui}\2(?!/)", lambda m: {"su": "sul", "da": "dal", "in": "nel", "a": "al", "di": "del"}[m[1].lower()] + " sito ufficiale", testo)
            testo = re.sub(rf"(?i)\b(on|at|from|to|visit|check|see) (\*\*|__|[*_\"]?){qui}\2(?!/)", r"\1 the official website", testo)
            testo = re.sub(rf"(?i)(?<![\w@/.-]){qui}", "il sito ufficiale", testo)
        # «(es. il sito ufficiale per la Lombardia, il sito ufficiale per la Toscana)»: senza i nomi l'esempio non dice niente (31/12/2026)
        testo = re.sub(r"(?i) ?\((?:ad |per )?es(?:empio|\.)?[,:]? [^()\n]{0,80}\bsito ufficiale\b[^()\n]{0,200}\)", "", testo)
        # «sul sito ufficiale **il sito ufficiale**»: il nome che si dava dopo «sito ufficiale» non si ripete.
        testo = re.sub(r"(?i)\b(sito (?:web )?ufficiale)((?: (?!(?:è|e|sono)\b)[\w'’]+){0,4}?)(?:, (?:che )?è|,| :|:| -| –)? ?[(*_«\"]{0,3}(?:(?:il|sul|del|dal|al|nel) )?sito ufficiale[)*_»\"]{0,3}", r"\1\2", testo)
        return testo
    for m in _RE_CODICE.finditer(risposta):
        pezzi += [a_posto(risposta[fino:m.start()]), m[0]]
        fino = m.end()
    return "".join(pezzi) + a_posto(risposta[fino:])


async def veri(risposta: str, saputi: str, chiesto: str = "", si_puo=None) -> str:
    """si_puo(url): se quell'indirizzo si puo' chiedere alla rete. Uno che porta con se' cose dell'utente non lo visita nessuno: resta com'e'."""
    risposta = senza_schede_inventate(risposta, saputi)
    nomi, pagine = da_cercare(risposta, saputi, chiesto), pagine_mai_lette(risposta, saputi)
    if si_puo:
        nomi, pagine = [n for n in nomi if si_puo(f"https://{n}/")], [u for u in pagine if si_puo(u)]
    if pagine:   # le due cose insieme: al massimo un secondo e mezzo
        mancano, risposta = await asyncio.gather(asyncio.gather(*(_non_c_e_la_pagina(u) for u in pagine)), veri_i_nomi(risposta, nomi))
        return alla_porta(risposta, [u for u, manca in zip(pagine, mancano) if manca])
    return await veri_i_nomi(risposta, nomi)


async def veri_i_nomi(risposta: str, nomi: list[str]) -> str:
    if not nomi:
        return risposta
    aperti = await asyncio.gather(*(come_si_apre(n) for n in nomi))
    risposta = togli(risposta, [n for n, a in zip(nomi, aperti) if not a])
    for sito, nome in zip(nomi, aperti):
        if nome and nome != sito and nome.startswith("www."):   # senza www non si apre
            risposta = re.sub(rf"(?i)(?<![\w@/.-])((?:https?://)?){re.escape(sito)}(?![\w-]|\.\w)", lambda m: m[1] + nome, risposta)
    return risposta
