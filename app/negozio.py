"""«Le scarpe da corsa piu' economiche che hanno il 43» (24/12/2026).

La taglia non si legge nell'elenco dei prodotti: sta nella pagina di ognuno. Provando Jack con un'AI vera, la prima scarpa il 43 non l'aveva, e l'AI ha messo nel carrello il 42;
altre volte si e' fermata a chiedere se doveva guardare la seconda. E' un lavoro da fare in fila, dal meno caro in su, e non ha bisogno di un'AI:
- aperto un prodotto che quella taglia non ce l'ha (o ce l'ha esaurita), se l'utente vuole il piu' economico Jack passa da solo a quello dopo, finche' ne trova uno che ce l'ha;
- un'altra taglia al posto di quella chiesta non si prende, nemmeno per provare.

Legge quello che il PC ha gia' risposto e usa gli stessi gesti di sempre. Gira sul server. Solo regole, niente AI."""
from __future__ import annotations

import re

from . import pc_pagina, quale_riga

MASSIMO = 10   # quanti modelli guarda di fila
_PIU_ECONOMICO = re.compile(r"(?i)\b(?:pi[uù]'?\s+(?:economic|convenient|a\s+buon\s+mercato)\w*|meno\s+car[oaie]\b|cost\w+\s+(?:di\s+)?meno\b|prezzo\s+pi[uù]'?\s+basso|cheapest|least\s+expensive|lowest\s+price|"
                            r"m[aá]s\s+(?:barat|econ[oó]mic)\w*|moins\s+ch[eè]re?s?\b|g[uü]nstigst\w*|billigst\w*|mais\s+(?:barat|econ[oô]mic|em\s+conta)\w*)")
_COSTA = re.compile(r"\(costa ([^()\n]{1,60})\)")
_UNA_TAGLIA = re.compile(r"(?i)^(?:(?:taglia|misura|tg\.?|size|talla|taille|gr[oö](?:ß|ss)e|tamanho|eu|it|n\.?)\s*)?(?P<t>(?:1[5-9]|[2-6]\d)(?:[.,]5|\s?[12½⅓⅔](?:/3)?)?|x{0,4}[sl]|m)(?:\s*(?:eu|it))?(?P<resto>\s*(?:[-–—,:(].{0,60})?)$")
_ESAURITA = re.compile(r"(?i)\bspent[oa]\b|esaurit|sold\s*out|out of stock|non disponibil|unavailable|not available|terminat|avvisami|notify|agotad|[ée]puis|ausverkauft|esgotad")
_SI_SCEGLIE = re.compile(r"\(si sceglie tra: ([^\n]*?)\)\s*$")
_DOVE = re.compile(r"\((https?://[^\s)]+)\)")
_PREMIBILI = ("pulsante", "link", "scelta", "casella", "voce di elenco", "voce", "voce di menu")


def chiede(chiesto) -> tuple[str, bool]:
    """(la taglia che vuole, se vuole il meno caro). ("", False) = non parla di taglie, o ne accetta piu' d'una."""
    taglie = quale_riga.taglie(chiesto)
    return (taglie[0], bool(_PIU_ECONOMICO.search(chiesto))) if len(taglie) == 1 else ("", False)


def _righe(testo: str) -> list[tuple[str, str]]:
    from . import elenco_visto
    return [(m[2], m[3].strip()) for m in elenco_visto._RIGA.finditer(testo or "")]


def _uguale(voluta: str, vista: str) -> bool:
    return voluta.upper().replace(",", ".") == vista.upper().replace(",", ".").strip()


def _che_taglia(nome: str) -> tuple[str, str]:
    """(la taglia, il resto della riga) di un pulsante come «43», «EU 43», «Taglia M (spento)». ("", "") = non e' una taglia."""
    m = _UNA_TAGLIA.match(" ".join(str(nome or "").split()))
    return (m["t"], m["resto"]) if m else ("", "")


def come_sta(taglia: str, testo: str) -> str:
    """Nella pagina di un prodotto: «c'e'», «esaurita», «manca» (ce ne sono altre), "" = da qui non si capisce."""
    viste, altre = [], 0
    for tipo, resto in _righe(testo):
        if tipo == "menu a tendina" and (m := _SI_SCEGLIE.search(resto)):
            voci = [v for v in pc_pagina.voci_dette(m[1]) if _che_taglia(v)[0]]
        else:
            voci = [resto] if tipo in _PREMIBILI and _che_taglia(resto)[0] else []
        for v in voci:
            quale, dopo = _che_taglia(v)
            if _uguale(taglia, quale) or not taglia.isalpha() and re.match(rf"{re.escape(taglia)}\s?[12½⅓⅔]", quale):
                viste.append(not _ESAURITA.search(dopo))
            else:
                altre += 1
    if viste:
        return "c'e'" if any(viste) else "esaurita"
    return "manca" if altre >= 2 else ""


def vetrina(testo: str) -> list[tuple[str, str]]:
    """(nome, prezzo) dei prodotti di un elenco, dal meno caro. [] = non e' un elenco di prodotti."""
    con = {}
    for tipo, resto in _righe(testo):
        if tipo == "link" and (m := _COSTA.search(resto)) and (quanto := pc_pagina._euro(m[1])) is not None and (nome := pc_pagina.nome_pulito(resto[:m.start()])):
            con.setdefault(nome, (quanto, m[1].split(",  ")[0]))
    return [(n, testo) for n, (_q, testo) in sorted(con.items(), key=lambda x: x[1][0])] if len(con) >= 3 else []


def _stessa(a: str, b: str) -> bool:
    return pc_pagina.piano(a) == pc_pagina.piano(b)


def _senza_numero(nome) -> str:
    from . import elenco_visto
    return pc_pagina.nome_pulito(_COSTA.split(elenco_visto._senza_tipo(nome))[0])


def segna(stato: dict, nome: str, testo: str) -> None:
    """L'elenco di prodotti che ha davanti: dopo, da li' si sa qual e' il prossimo."""
    if nome.startswith("pc_browser_") and (voci := vetrina(testo)):
        dove = _DOVE.search(testo)
        stato["vetrina"] = {"voci": voci, "url": dove[1] if dove else ""}


def fermo(stato: dict, nome: str, a: dict, chiesto) -> str:
    """Un'altra taglia al posto di quella chiesta: non si prende. "" = il gesto parte."""
    if nome not in ("pc_browser_clicca", "pc_browser_scrivi", "pc_clicca_elemento") or not (taglia := chiede(chiesto)[0]):
        return ""
    from . import elenco_visto
    presa = _che_taglia(str(a.get("testo") or "") if nome == "pc_browser_scrivi" else pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome"))))[0]
    if not presa or presa.isalpha() != taglia.isalpha() or presa.startswith(taglia) or _uguale(taglia, presa):
        return ""
    if not presa.isalpha() and abs(float(re.match(r"\d+", presa)[0]) - float(re.match(r"\d+", taglia)[0])) > 12 or re.search(rf"(?<![\w.,]){re.escape(presa)}(?![\w.,]\d)", str(chiesto), re.I):
        return ""   # un'altra misura (lunghezza, pollici), o l'ha detta lui
    if nome == "pc_clicca_elemento" and not stato.get("vetrina"):
        return ""   # fuori dal browser un «42» puo' essere qualunque cosa
    altri = _dopo(stato, stato.get("prodotto") or "")
    return (f"NON FATTO: l'utente vuole la taglia {taglia}, e questa e' la {presa}. Un'altra taglia non gli serve: se qui la {taglia} non c'e' o non si puo' premere, passa a un altro modello"
            + (f" (il prossimo, dal meno caro: «{altri[0][0]}» {altri[0][1]})" if altri else "") + "; se non ce l'ha nessuno, diglielo.")


def _dopo(stato: dict, prodotto: str) -> list[tuple[str, str]]:
    """I modelli ancora da guardare, da quello subito piu' caro di questo."""
    voci, visti = (stato.get("vetrina") or {}).get("voci") or [], stato.get("taglia_manca") or {}
    qui = next((i for i, v in enumerate(voci) if _stessa(v[0], prodotto)), -1)
    return [v for v in voci[qui + 1:] if pc_pagina.piano(v[0]) not in visti]


async def avanti(stato: dict, nome: str, a: dict, esito: str, chiesto, uno) -> str:
    """Dopo un clic su un prodotto dell'elenco: se la taglia non c'e' e vuole il meno caro, si va avanti da soli. uno(strumento, dati) = lo stesso gesto di sempre."""
    taglia, il_meno_caro = chiede(chiesto)
    prodotto = _senza_numero(a.get("nome"))
    voci = (stato.get("vetrina") or {}).get("voci") or []
    mio = next((v for v in voci if _stessa(v[0], prodotto)), None)
    if not taglia or nome != "pc_browser_clicca" or not mio or esito.startswith(("Errore", "NON ", "FERMATO", "PAUSA")):
        return esito
    stato["prodotto"] = mio[0]
    com_e = come_sta(taglia, esito)
    if com_e not in ("manca", "esaurita"):
        return esito
    senza = stato.setdefault("taglia_manca", {})
    senza[pc_pagina.piano(mio[0])] = com_e
    detti = [_detto(mio, taglia, com_e)]
    if not il_meno_caro:
        altri = ", ".join(f"«{n}» {c}" for n, c in _dopo(stato, mio[0])[:4])
        return esito + (f"\n({detti[0]}. Non prendere un'altra taglia: torna indietro (pc_browser_tasti «indietro») e guarda un altro modello che vada bene" + (f": {altri}" if altri else "") + ".)")
    ultimo, mano = esito, a.get("mano") or 1
    for prossimo in _dopo(stato, mio[0])[:MASSIMO]:
        elenco = await uno("pc_browser_tasti", {"mano": mano, "tasti": "indietro"})
        if not _c_e(elenco, prossimo[0]) and stato["vetrina"].get("url"):
            elenco = await uno("pc_browser_apri", {"mano": mano, "url": stato["vetrina"]["url"]})
        if not _c_e(elenco, prossimo[0]):
            break
        r = await uno("pc_browser_clicca", {"mano": mano, "nome": prossimo[0]})
        if r.startswith(("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")):
            break
        ultimo, stato["prodotto"] = r, prossimo[0]
        com_e = come_sta(taglia, r)
        if com_e not in ("manca", "esaurita"):
            trovata = f"il {taglia} ce l'ha" if com_e else f"guarda tu se il {taglia} c'e'"
            return f"(CONTROLLO: {'; '.join(detti)}: sono passato a «{prossimo[0]}», {prossimo[1]}, {trovata}. Adesso sei nella sua pagina: se e' quello che vuole l'utente scegli il {taglia}, e di' anche quali hai scartato e perche'.)\n" + r
        senza[pc_pagina.piano(prossimo[0])] = com_e
        detti.append(_detto(prossimo, taglia, com_e))
    if len(detti) == 1:
        return ultimo + f"\n({detti[0]}. Non prendere un'altra taglia: torna all'elenco e guarda il modello dopo.)"
    resta = _dopo(stato, stato["prodotto"])
    return (f"(CONTROLLO: {'; '.join(detti)}. " + (f"Restano da guardare, piu' cari: {', '.join(f'«{n}» {c}' for n, c in resta[:5])}" if resta else f"Nessuno di quelli dell'elenco ha il {taglia}: diglielo, e proponi un'altra taglia o un altro reparto")
            + ".)\n" + ultimo)


def _c_e(testo: str, prodotto: str) -> bool:
    return any(_stessa(pc_pagina.nome_pulito(_COSTA.split(resto)[0]), prodotto) for _tipo, resto in _righe(testo))


def _detto(voce: tuple[str, str], taglia: str, com_e: str) -> str:
    return f"«{voce[0]}», {voce[1]}, il {taglia} " + ("l'ha esaurito" if com_e == "esaurita" else "non ce l'ha")
