"""«Dividi le foto come dice lei», e lei l'ha scritto in un biglietto: «dalla 420 alla 424 il mare, però la 422 no, quella è la festa di nonna Pina» (1/1/2027).

Un'AI vera ha fatto due cartelle per la nonna («Festa di nonna Pina» e «Nonna Pina»), e ci ha messo la 438, che nel biglietto non c'e'. Qui il biglietto lo legge il codice:
- gruppi():  {"Battesimo di Leo": [412, 413, 414, 433], …};
- nota():    sotto al biglietto o all'elenco: che cosa va dove, con le chiamate pronte (se l'AI non le fa le fa l'app), e chi non e' nominato;
- prima():   sta spostando una foto che il biglietto non nomina, o apre una seconda cartella per lo stesso gruppo: si corregge.
Se una riga coi numeri non si capisce non dice niente. Solo regole, sta sul server."""
from __future__ import annotations

import json
import re

from . import al_posto_suo, in_quale_cartella, nomi_da_esempio
from .quale_riga import liscio

_CHIEDE = re.compile(r"\b(?:com(?:e|['’]è)|secondo|segu\w+|in base|quell[oie] che|(?:me |te |ce )?l['’]?\s?ha|dove) (?:l['’]?\s?|mi |ci |ti )?(?:dic\w+|dett\w+|scritt\w+|scriv\w+|ha|hanno|c['’]è|sta|indica\w*|spiega\w*|il|la|al|alla|nel|nell[ae]|i|gli|le|as|says)\b"
                     r"|\b(?:biglietto|file di testo|foglietto|\.txt|lista|elenco|istruzioni)\b")
_DIVIDE = re.compile(r"\b(?:divid\w+|suddivid\w+|metti\w*|sistem\w+|smist\w+|separ\w+|organizz\w+|raggrupp\w+|spost\w+|ordin\w+|sort|split|group|organi[sz]e|move)\b")
_CARTELLE = re.compile(r"\b(?:cartell\w+|folders?|album|gruppi)\b")
_N = r"(?:img[ _-]?|dsc[ _-]?|foto |la |le |il |l')?0{0,3}(\d{1,5})"
_TRATTO = re.compile(rf"\b(?:dall?a?e?'? ?){_N} (?:fino )?(?:all?a?e?'? ?|a ){_N}\b|\b{_N} ?[-–] ?{_N}\b|\bfrom {_N} to {_N}\b")
_UNO = re.compile(rf"(?<![\d/.:]){_N}(?![\d/:]|\.\d)")
_TRANNE = re.compile(rf"\b(?:pero|ma|tranne|eccetto|salvo|escluse?|meno|but|except) {_N}(?:(?: ?, ?| e | and |, e ){_N}){{0,30}}( no\b)?|\b{_N} no\b")
# Fra due numeri dello stesso gruppo: «101, 102 e la 105». Un'altra parola e' il nome di un gruppo: sulla riga ce ne sono due
_FRA_I_NUMERI = re.compile(r"(?:[\s,;:.()/&+–—-]|\b(?:e|ed|o|poi|anche|la|le|il|i|l'|foto|numero|numeri|n|dalla|dal|dall'|alla|al|all'|da|a|img|dsc|jpg|jpeg|png|heic|and|to|from|the|photos?)(?![^\W\d_]))*")
# «Il mare» e «ancora il mare» sono la stessa cartella solo se lo dice; «il mare» e «il mare di notte» se no sono due
_ANCORA = re.compile(r"\b(?:ancora|sempre|di nuovo|anche|stess[oaie]|again|still|also|same)\b")
# «I 18 anni di Lia», «via 7 giorni», «10 foto»: non e' il numero di una foto
_UNA_QUANTITA = re.compile(r"\b(\d{1,3})(?= (?:ann[io]|compleanno|giorn[io]|mes[ei]|or[ae]|volt[ae]|person[ae]|settiman[ae]|minut[io]|km|chilometr[io]|amic[io]|years?|days?|hours?|jahre?|tage?|ans|jours|anos|dias)\b)")
_VENUTA_MALE = re.compile(r"\b(?:sfocat\w|moss[ae]|venut\w (?:male|moss\w|sfocat\w)|brutt\w|bui[ae]?|scur\w|rovinat\w|tagliat\w|dopp\w|da (?:buttare|cancellare|togliere)|blurr\w+|duplicat\w*)\b")
_E_QUELLA = re.compile(r"\b(?:quell[ae]|che|quest[ae]|it|that) (?:e'?|sono|is|era|erano)(?: (?:invece|gia))?\b|\b(?:e'|e) (?:invece )?(?=(?:il|la|l'|i|le|gli) )")
_VIA = re.compile(r"^(?:[\s,;:.–—-]|(?:e|sono|e'|quell[aeio]|sarebbe(?:ro)?|ancora|sempre|anche|di nuovo|invece|poi|foto|tutte|tutti|del(?:la|lo|l')?|dei|delle|degli|il|lo|la|i|gli|le|l'|un|una|uno|al|alla|no|are|is|the|all|of|again|still)\b(?!'))+", re.IGNORECASE)
_VUOTE = set("il lo la i gli le un una uno di del della dello dei degli delle da a al alla in nel nella con per e ed o the of a an and with".split())


def _nomi(pezzo: str) -> str:
    """«ancora il battesimo, me l'ha mandata zia dopo» → «battesimo»."""
    primo = re.split(r"[,;.()\n]| [-–—] |\bme l'|\bche\b|\bperche\b|\bquando\b", _VIA.sub("", pezzo.strip()), maxsplit=1)[0]
    return " ".join(primo.split()).strip(" '\"«»:")


def _parole(nome: str) -> frozenset[str]:
    return frozenset(p for p in re.findall(r"[^\W\d_]+", liscio(nome)) if p not in _VUOTE)


def _numeri(pezzo: str) -> list[int]:
    fuori = []
    for m in _TRATTO.finditer(pezzo):
        a, b = [int(x) for x in m.groups() if x][:2]
        if not 0 < b - a <= 500:
            return []
        fuori += range(a, b + 1)
    return fuori + [int(m[1]) for m in _UNO.finditer(_TRATTO.sub(" ", pezzo))]


def gruppi(testo) -> dict[str, list[int]]:
    """I gruppi di numeri coi loro nomi. {} = non e' un biglietto cosi', o una riga non si capisce."""
    trovati: list[tuple[str, list[int], bool]] = []
    for riga in str(testo or "")[:20_000].split("\n"):
        vera = " ".join(riga.replace("’", "'").split())
        piana = _UNA_QUANTITA.sub(lambda m: "x" * len(m[1]), liscio(vera))
        if not _UNO.search(piana) or len(piana) != len(vera):   # le maiuscole si riprendono dalla riga vera: devono stare pari
            if _UNO.search(piana):
                return {}
            continue
        if re.search(r"(?<!\d)\d{1,2}[/.:]\d{2}|€|\beuro\b|\b(?:prim[ei]|ultim[ei]|first|last) (?:\w+ )?\d", piana) or len(piana) > 300:   # «le prime 5»: quante, non quale
            return {}
        tolti: list[int] = []
        poi = None
        corpo, fine = piana, len(piana)
        if (m := _TRANNE.search(piana)) and _UNO.search(piana[:m.start()]):
            tolti = [int(x) for x in re.findall(r"\d+", m[0])]
            corpo, resto, da = piana[:m.start()], piana[m.end():], m.end()
            if (q := _E_QUELLA.search(resto)):
                poi = _nomi(vera[da + q.end():])
            fine = m.start()
        posti = sorted([x.span() for x in _TRATTO.finditer(corpo)] + [x.span() for x in _UNO.finditer(_TRATTO.sub(lambda m: " " * len(m[0]), corpo))])
        if any(not _FRA_I_NUMERI.fullmatch(corpo[a:b]) for (_s, a), (b, _e) in zip(posti, posti[1:], strict=False)):   # «dalla 101 alla 103 il mare, dalla 104 alla 106 la montagna» sulla stessa riga
            return {}
        if tolti and re.search(r"\d", piana[m.end():]):   # ne nomina degli altri dopo: non si e' capito tutto
            return {}
        ultimo = max([x.end() for x in _UNO.finditer(corpo)] + [x.end() for x in _TRATTO.finditer(corpo)])
        primo = min([x.start() for x in _UNO.finditer(corpo)] + [x.start() for x in _TRATTO.finditer(corpo)])
        nome = _nomi(vera[ultimo:fine]) or _nomi(re.sub(r"[:=–—-]\s*$", "", vera[:primo]).strip())
        numeri = [n for n in _numeri(corpo) if n not in tolti]
        if not numeri or not _parole(nome) or len(nome) > 60 or len(nome.split()) > 8 or tolti and poi is not None and not _parole(poi):
            return {}
        trovati.append((nome, numeri, bool(_ANCORA.search(piana))))
        if poi and not _VENUTA_MALE.search(piana[m.end():]):
            trovati.append((poi, tolti, True))   # «quella è la festa di nonna Pina»: rimanda a un gruppo detto altrove
    fuori: list[tuple[set, str, list[int]]] = []   # «il battesimo di Leo» e «ancora il battesimo» sono lo stesso
    for nome, numeri, ancora in sorted(trovati, key=lambda x: (x[2], -len(_parole(x[0])))):
        sue = _parole(nome)
        casa = [x for x in fuori if sue == x[0] or ancora and (sue <= x[0] or x[0] <= sue)]
        if len(casa) == 1 and len(sue) > len(casa[0][0]):   # il nome piu' lungo e' quello che dice di piu'
            fuori.remove(casa[0])
            fuori.append(casa := (set(sue), nome, [*casa[0][2], *numeri]))
            continue
        if not casa and (any(sue < x[0] or x[0] < sue for x in fuori)):   # «il mare» e «il mare di notte»: uno o due? Lo dice il biglietto all'AI, o lo chiede lei
            return {}
        if len(casa) == 1:
            casa[0][2].extend(numeri)
        else:
            fuori.append((set(sue), nome, list(numeri)))
    tutti = [n for _p, _n, nn in fuori for n in nn]
    if len(fuori) < 2 or len(tutti) != len(set(tutti)):   # lo stesso numero in due gruppi: non si sceglie
        return {}
    return {nome[:1].upper() + nome[1:]: sorted(nn) for _p, nome, nn in sorted(fuori, key=lambda x: min(x[2]))}


def _numero_di(file: str) -> int | None:
    """«IMG_0412.jpg» → 412. «IMG_0421 (1).jpg», un doppione → None."""
    nome = re.sub(r"\.[a-zA-Z0-9]{1,5}$", "", re.split(r"[\\/]", file)[-1])
    return int(m[1]) if (m := re.fullmatch(r"(?:[^\d]*|.*\D)0{0,6}(\d{1,5})", nome)) and not re.search(r"\(\d+\)$|copia|copy", nome, re.IGNORECASE) else None


def chiesto_cosi(intera) -> bool:
    t = liscio(str(intera or "")[:4000])
    return bool(_DIVIDE.search(t) and _CHIEDE.search(t) and _CARTELLE.search(t))


def nota(stato: dict, intera, testi: dict | None = None, elenco: str = "") -> str:
    """Sotto al biglietto appena letto, o all'elenco della cartella: quello che serve si tiene finche' ci sono tutti e due."""
    if not chiesto_cosi(intera):
        return ""
    b = stato.setdefault("biglietto", {})
    for testo in (testi or {}).values():
        if isinstance(testo, str) and not b.get("gruppi") and (g := gruppi(testo)):
            b["gruppi"] = g
    if elenco and not b.get("file"):
        cartella, file = nomi_da_esempio.nell_elenco(elenco)
        if cartella and len(file) >= 3 and "\n… altri " not in elenco:
            b.update(cartella=cartella, file=file, ci_sono=in_quale_cartella.cartelle_li(elenco))
    if not b.get("gruppi") or not b.get("file") or b.get("detto"):
        return ""
    dove: dict[int, list[str]] = {}
    for f in b["file"]:
        if (n := _numero_di(f)) is not None:
            dove.setdefault(n, []).append(f)
    b["gruppi"] = {nome: numeri for nome, numeri in b["gruppi"].items() if len(numeri) > 1 or dove.get(numeri[0])}   # «le 12 foto belle», «ci vediamo alle 5»: quella foto non c'e'
    vanno = {nome: [dove[n][0] for n in numeri if len(dove.get(n, ())) == 1] for nome, numeri in b["gruppi"].items()}
    mancano = [n for numeri in b["gruppi"].values() for n in numeri if len(dove.get(n, ())) != 1]
    if sum(map(len, vanno.values())) < 3 or len(mancano) > 3:
        b["gruppi"] = {}
        return ""
    b["detto"], b["va"] = True, {f: nome for nome, file in vanno.items() for f in file}
    fuori = [f for f in b["file"] if f not in b["va"] and (_numero_di(f) is not None) and re.search(r"\.(?:jpe?g|png|heic|gif|webp|mp4|mov|pdf)$", f, re.IGNORECASE)]
    doppie = [f for f in b["file"] if re.search(r"(?:\(\d+\)| - copia| copy)\.[a-zA-Z0-9]{2,5}$", f)]
    chiamate = "\n".join("- pc_file_cambia con " + json.dumps({"azione": "sposta", "cartella": b["cartella"], "file": file, "in": f"{b['cartella'].rstrip('/')}/{nome}"}, ensure_ascii=False) for nome, file in vanno.items() if file)
    detto = (f"\n\n[Letto dall'app, numero per numero, quello che c'è scritto: ogni gruppo è una cartella sola, anche quando lo chiama in due modi. Le chiamate sono pronte, falle così come sono, una per gruppo:\n{chiamate}"
             + (f"\nNel biglietto NON c'è: {', '.join(fuori)}. Lascialo dov'è, e dillo all'utente: non si indovina." if fuori else "") + (f"\nNel biglietto ci sono anche i numeri {', '.join(map(str, mancano))}, ma lì quei file non li trovo: dillo." if mancano else "")
             + (f"\nSembrano doppi: {', '.join(doppie)}." if doppie else "") + "]")
    al_posto_suo.promessa(stato, chiamate)
    b["fuori"] = fuori
    return detto


def prima(stato: dict, a: dict) -> tuple[dict, str]:
    """(la chiamata col biglietto rispettato, quello che si dice all'AI). «NON …» = non si fa."""
    b = stato.get("biglietto") or {}
    if not b.get("va") or a.get("azione") not in ("sposta", "copia") or not isinstance(a.get("in"), str) or not a["in"].strip():
        return a, ""
    suoi = [str(f) for f in (a["file"] if isinstance(a.get("file"), list) else [a.get("file")]) if f]
    corti = {f: re.split(r"[\\/]", f)[-1] for f in suoi}
    davanti, _barra, ultima = a["in"].replace("\\", "/").rstrip("/").rpartition("/")
    sua = _parole(ultima)
    di = [b["va"][c] for c in corti.values() if c in b["va"]]
    gruppo = max(set(di), key=di.count) if di else ""
    if not gruppo or not sua or sua.isdisjoint(_parole(gruppo)):   # una cartella chiamata in un altro modo: non si sa che cosa vuol fare
        return a, ""
    tolti = [f for f in suoi if corti[f] in b.get("fuori", ()) or b["va"].get(corti[f], gruppo) != gruppo]
    nome = b.setdefault("cartelle", {}).setdefault(gruppo, ultima)
    nuova = {**a, "in": f"{davanti}/{nome}" if davanti else nome, "file": [f for f in suoi if f not in tolti]}
    detto = (f" (Non ho spostato {', '.join(corti[f] for f in tolti)}: nel biglietto non è in quel gruppo" + (", e non è nominato da nessuna parte: resta dov'è, dillo all'utente" if any(corti[f] in b.get("fuori", ()) for f in tolti) else "") + ".)" if tolti else "")
    return nuova, detto + (f" (È lo stesso gruppo di «{nome}»: li ho messi lì, in una cartella sola.)" if nome != ultima else "")
