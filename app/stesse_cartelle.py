"""«Che cosa c'e' nella chiavetta che nella cartella Lavoro non ho? Copiamelo al suo posto, nella stessa sottocartella» (1/1/2027). Le due cartelle le guarda il PC (due_cartelle.py); qui, sul server:
- pronta(): la richiesta confronta due cartelle, e il primo passo e' gia' scritto;
- aggiungi(): l'utente ha detto «al suo posto» e l'AI manda file di sottocartelle diverse in una cartella sola: «stesse_cartelle» lo aggiunge l'app;
- divise(): il Jack di quel PC e' di prima, e non lo sa fare: una chiamata per sottocartella, senza toccare quello che c'e' gia';
- segna() e manca(): che cosa si e' visto davvero, e la risposta che dice «non ci sono file diversi» quando ce ne sono, o «nelle stesse sottocartelle» quando sono tutti insieme.
Solo regole, niente rete."""
from __future__ import annotations

import json
import re

from . import lavoro_pc

DA_VERSIONE = 28   # pc_strumenti.VERSIONE
_I = re.IGNORECASE
_SI = ("true", "si", "sì", "1", "yes")

# «Nella stessa cartella» no: vuol dire tutti insieme.
_AL_SUO_POSTO = re.compile(
    r"\b(?:al|ai|nel|nei)\s{1,3}(?:suo|loro|propri[oa]?|rispettiv[oi]|su[oi]i?|stess[oi])\s{1,3}post[oi]\b(?!\s{1,3}(?:mett\w*|scriv\w*|ci)\b)"
    r"|\b(?:stess[ae]|rispettiv[ae]|su[ae]|sue|loro|propri[ae]|giust[ae]|corrispondent[ei])\s{1,3}sotto\s?cartell[ae]\b|\bsotto\s?cartell[ae]\s{1,3}(?:giust[ae]|corrispondent[ei]|rispettiv[ae]|ugual[ei])\b"
    r"|\b(?:stesse|rispettive|loro|proprie|medesime)\s{1,3}cartelle\b|\b(?:ognun|ciascun)[oa]\s{1,3}(?:nella|al)\s{1,3}(?:sua|suo)\b"
    r"|\b(?:come|cos[iì] come)\s{1,3}(?:sono|erano|stanno)\s{1,3}(?:mess[ie]|divis[ie]|organizzat[ie]|sistemat[ie]|adesso|ora)\b|\bstess[ao]\s{1,3}(?:struttura|ordine delle cartelle|divisione|posizione)\b"
    r"|\b(?:mantien\w{0,4}|mantenendo|conserv\w{1,6}|rispett(?:a|ando|are))\s{1,3}(?:la struttura|le (?:sotto)?cartelle|le stesse|la divisione)\b"
    r"|\b(?:same|respective|matching|corresponding|own)\s{1,3}sub-?\s?folders?\b|\bsame\s{1,3}(?:place|folder structure|structure|folders)\b|\bin (?:its|their) (?:right |proper |own )?place\b|\bkeep\w{0,3} the (?:same )?(?:folder )?structure\b"
    r"|\b(?:mism[ao]s?|respectivas?)\s{1,3}(?:subcarpetas?|carpetas|sitio|estructura)\b|\bm[êe]mes?\s{1,3}(?:sous-dossiers?|dossiers|structure)\b|\b(?:gleichen|selben|jeweiligen)\s{1,3}unterordner\w?\b|\bmesmas?\s{1,3}(?:subpastas?|pastas|estrutura)\b", _I)

_CART = r"(?:cartell[ae]|sottocartell[ae]|chiavett\w|backup|copia di sicurezza|folders?|usb|carpetas?|ordner|dossiers?|pastas?)"
# «Confronta il preventivo della cartella Uno con quello della cartella Due»: sono due file, non due cartelle. Fra il verbo e «cartella» ci stanno solo queste.
_IN_MEZZO = (r"(?:(?:che|c['’]\s?[eè]['’]?|ci sono|i|gli|le|la|il|lo|l['’]|tutt[eoi]|file|foto|documenti|contenut[oi]|quell[oie]|questa|nella|nelle|della|delle|dalla|due|queste|quelle|mi[ae]|tra|fra|di|un po['’]?|loro|"
             r"the|files?|photos|in|of|my|two|these|contents?|between|everything|los|las|dos|die|der|beiden|zwei|les|deux|entre|zwischen|den)[\s,]{1,3}){0,8}")
_NON_HA = (r"(?:non\s{1,3}(?:ce\s{1,3}l['’]?\s?)?(?:ho|ha|abbiamo|c['’]\s?[eè]['’]?|ci\s{1,3}(?:sono|sta|stanno)|esist\w{1,4}|present[ei])(?!\w)|manc(?:a|ano|he\w{0,5})\b|mi\s{1,3}manc\w{1,3}|(?:is|are)(?:n['’]?t| not)\b|(?:don['’]?t|do not)\s{1,3}have|missing|"
           r"falt\w{1,2}\b|no\s{1,3}(?:tengo|est[áa]n?)\b|fehl(?:t|en)\b|manque\w{0,2}\b)")
_CONFRONTA = re.compile(rf"\b(?:confront\w{{1,6}}|paragon\w{{1,6}}|compar\w{{1,7}}|differenz\w|differences?|vergleich\w{{0,3}}|unterschied\w{{0,2}}|diferenci\w{{1,2}})\s{{1,3}}{_IN_MEZZO}{_CART}\b"
                        rf"|\b{_CART}\b[^.;!?\n]{{0,160}}\b(?:ugual[ei]|identic\w{{1,2}}|divers[ei]|differi\w{{1,5}}|identical|the same|different|iguales|gleich|identiques)\b"
                        rf"|\b(?:ugual[ei]|identic\w{{1,2}}|divers[ei])\s{{1,3}}(?:fra loro\s{{1,3}}|tra loro\s{{1,3}})?(?:la|le|queste|quelle|the)\s{{1,3}}(?:due\s{{1,3}}|two\s{{1,3}})?{_CART}\b", _I)
_TANTI = re.compile(r"\b(?:che cosa|cosa|quali|quell[oie]|quanti|tutt[oie]|(?:i|dei|altri) file|le foto|roba|what|which|files|whatever|everything|ones|qu[ée]|was|welche|quoi|quels)\b", _I)
_MANCA = re.compile(rf"\b{_NON_HA}", _I)
_UNA_CARTELLA = re.compile(rf"\b{_CART}\b", _I)
_COPIARE = re.compile(r"\b(?:copi[aeo]\w{0,8}|aggiung\w{1,7}|mett\w{1,8}|port(?:a|ami|ameli|ali)\b|copy|add|put|kopier\w{0,2}|cop[ií]a\w{0,5}|rajoute\w{0,3})\b", _I)
_COME_FANNO = re.compile(r"\b(?:come\s{1,3}(?:si\s{1,3}fa|faccio|posso)|how\s{1,3}(?:do|can)\s{1,3}i)\b", _I)

_VIRG = "«\"“'‘"
_CHIUSE = "»\"”'’"
_NOTA = "|".join(f"(?P<{n.lower()}>{come})" for n, come in lavoro_pc._CARTELLE)
_LI = re.compile(rf"\b(?:{_NOTA})\b", _I)
_NOTE = "|".join(come for _n, come in lavoro_pc._CARTELLE)
_CHIAMA = r"(?:che\s{1,3}(?:si chiama|ho chiamato|abbiamo chiamato)|(?:la cartella\s{1,3})?si chiama|chiamat[ae]|di nome|called|named)"
_NOMINATA = re.compile(
    rf"(?i:\b(?:sotto)?cartell[ae]|\bfolders?|\bcarpetas?|\bordner|\bdossiers?|\bpastas?)\s{{1,3}}(?i:(?:{_CHIAMA}|nuova|vecchia|mia|che uso)\s{{1,3}}){{0,2}}"
    rf"(?:[{_VIRG}](?P<fra>[^{_CHIUSE}\n]{{1,60}})[{_CHIUSE}]|(?P<nome>[A-ZÀ-Ý0-9][\w&'’-]{{0,30}}(?:\s(?:[A-ZÀ-Ý0-9][\w&'’-]{{0,30}}|(?:e|di|del|da|dei|the|of|and)\s(?!(?i:{_NOTE})\b)[A-ZÀ-Ý0-9][\w&'’-]{{0,30}})){{0,4}}))")
_E_L_ALTRA = re.compile(rf"\A\s{{0,3}}(?:,\s{{0,3}}|e\s{{1,3}}|ed\s{{1,3}}|con\s{{1,3}}|and\s{{1,3}}|with\s{{1,3}}){{1,2}}(?:(?:la|quella|the)\s{{1,3}})?(?:[{_VIRG}](?P<fra>[^{_CHIUSE}\n]{{1,60}})[{_CHIUSE}]|(?P<nome>[A-ZÀ-Ý][\w&'’-]{{0,30}}(?:\s[A-ZÀ-Ý0-9][\w&'’-]{{0,30}}){{0,4}}))")
_DI_CHI = re.compile(rf"\A\s{{0,2}}[{_CHIUSE}]?\s{{0,2}},?\s{{0,2}}(?:(?:che\s{{1,3}}(?:sta|ho|[eè]['’]?|si trova)|sta|in|on|inside|from)\s{{1,3}})?(?:(?:de[il]|dell[aeo']|ne[il]|nell[aeo']|sul|sulla|su|of|the|my|mie[ie]?)\s{{0,3}}){{0,3}}(?:cartella\s{{1,3}})?(?:{_NOTA})\b", _I)


# «Foto vecchie dei Documenti»: la parola minuscola fa parte del nome, se subito dopo si dice dove sta.
_ANCORA_NOME = re.compile(rf"\A\s(?!(?:che|sono|sta|con|per|dei|del|dell[ae]|nei|nel|nell[ae]|sul|and|from|inside|the|qui|adesso)\b)[a-zà-ÿ]{{3,15}}(?=\s(?:de[il]|dell[ae]|ne[il]|nell[ae]|sul|su|in|on|of)\s(?:(?:the|my|miei|mio)\s)?(?i:{_NOTE})\b)")


def _vero_nome(m: re.Match) -> str:
    return next((n for n, _c in lavoro_pc._CARTELLE if m.groupdict().get(n.lower())), "")


def _dette(testo: str) -> list[tuple[int, int, str]]:
    """Le cartelle nominate: (da, a, percorso). «la cartella Lavoro dei Documenti» → «Documenti/Lavoro»; «ho copiato sul desktop la chiavetta…, la cartella si chiama Chiavetta» → «Desktop/Chiavetta»."""
    trovate, prese = [], []

    def segna(da: int, a: int, nome: str) -> int:
        nome = re.sub(r"(?:\s(?:e|di|del|da|dei|the|of|and))+\Z", "", nome.strip(" .,;:"))
        dopo = _DI_CHI.match(testo[a:a + 80])
        if li := dopo and _vero_nome(dopo):
            a += dopo.end()
            return _metti(da, a, f"{li}/{nome}")
        frase = max(testo.rfind(c, 0, da) for c in ".!?\n") + 1
        prima = list(_LI.finditer(testo, max(frase, da - 160), da))
        libere = [m for m in prima if not any(x <= m.start() < y for x, y in prese) and re.search(r"\b(?:sul|nel|nei|in|on|su|ai?|dai|dal)\s{1,3}(?:(?:the|my|miei|mio)\s{1,3})?\Z", testo[max(0, m.start() - 16):m.start()], _I)]
        if libere and re.search(rf"{_CHIAMA}\s{{1,3}}[{_VIRG}]?\Z", testo[:testo.find(nome, da)][-40:], _I):
            prese.append(libere[-1].span())
            return _metti(da, a, f"{_vero_nome(libere[-1])}/{nome}")
        return _metti(da, a, nome)

    def _metti(da: int, a: int, percorso: str) -> int:
        trovate.append((da, a, percorso))
        prese.append((da, a))
        return a
    for m in _NOMINATA.finditer(testo):
        if any(x <= m.start() < y for x, y in prese):
            continue
        nome, finisce = m["fra"] or m["nome"], m.end()
        if m["nome"] and " e " in nome and re.match(r"(?i)(?:sotto)?cartelle\b", m[0]):   # «le cartelle Foto e Foto vecchie»: sono due
            nome = nome.split(" e ")[0]
            finisce = m.start("nome") + len(nome)
        if m["nome"] and (ancora := _ANCORA_NOME.match(testo[finisce:finisce + 60])):
            nome, finisce = nome + ancora[0], finisce + ancora.end()
        conosciuta = next((n for n, come in lavoro_pc._CARTELLE if re.fullmatch(come, nome.strip(), _I)), "")
        fine = _metti(m.start(), finisce, conosciuta) if conosciuta else segna(m.start(), finisce, nome)
        if altra := _E_L_ALTRA.match(testo[fine:fine + 160]):   # «le cartelle Foto e Foto vecchie»
            chi, fin = (altra["fra"] or altra["nome"]).strip(), fine + altra.end()
            if altra["nome"] and (ancora := _ANCORA_NOME.match(testo[fin:fin + 60])):
                chi, fin = chi + ancora[0], fin + ancora.end()
            nota = next((n for n, come in lavoro_pc._CARTELLE if re.fullmatch(come, chi, _I)), "")
            _metti(fine, fin, nota) if nota else segna(fine, fin, chi)
            if re.match(r"(?i)(?:sotto)?cartelle\b|folders\b", m[0]) and len(trovate) > 1 and "/" not in trovate[-2][2] and "/" in trovate[-1][2]:   # stanno tutte e due li'
                da, a, prima = trovate[-2]
                trovate[-2] = (da, a, f"{trovate[-1][2].split('/')[0]}/{prima}")
    for m in _LI.finditer(testo):   # «i Documenti», da soli
        if not any(x <= m.start() < y for x, y in prese) and re.search(r"(?:\b(?:cartella|nei|nel|sul|dei|del|coi|i|ai|con|e|the|my|in|on)\s{1,3}|')(?:(?:miei|mio|mia|the|my)\s{1,3})?\Z", testo[max(0, m.start() - 24):m.start()], _I):
            _metti(m.start(), m.end(), _vero_nome(m))
    return sorted(trovate)


def _coppia(testo: str) -> tuple[str, str]:
    """(quella da guardare, l'altra: dove certe cose mancano). "" = non si capisce qual e'."""
    dette = _dette(testo)
    uniche = list(dict.fromkeys(p for _a, _b, p in dette))
    larghe = [p for p in uniche if "/" not in p and any(q.startswith(p + "/") for q in uniche)]   # «sul desktop», e poi «Desktop/Chiavetta»
    uniche = [p for p in uniche if p not in larghe]
    if len(uniche) != 2:
        return (uniche[0], "") if len(uniche) == 1 else ("", "")
    con = ""
    for da, a, p in dette:
        if p in uniche and (re.match(rf"[^.;:,!?\n]{{0,25}}?\b{_NON_HA}", testo[a:a + 60], _I) or re.search(rf"\b{_NON_HA}\s{{1,3}}(?:ancora\s{{1,3}})?(?:nel|nell[ae']|nei|in|sul|from|en|dans|im)\s{{0,3}}[^.;:,!?\n]{{0,20}}\Z", testo[max(0, da - 60):da], _I)):
            con = p
        elif p in uniche and re.search(rf"\b{_NON_HA}[^.;:!?\n]{{0,40}}?\brispetto\s{{1,3}}(?:ai?|all[ae]|al)\s{{1,3}}(?:miei\s)?\Z", testo[max(0, da - 90):da], _I):   # «che cosa manca rispetto ai Documenti»: manca nell'altra
            con = next(x for x in uniche if x != p)
            break
    return (next(p for p in uniche if p != con), con) if con else (uniche[0], uniche[1])


def confronta(chiesto) -> bool:
    """Vuole sapere che cosa cambia fra due cartelle, o che cosa in una delle due non c'e'?"""
    t = str(chiesto or "")[:3000]
    if _COME_FANNO.search(t) or not _UNA_CARTELLA.search(t):
        return False
    return bool(_MANCA.search(t) and _TANTI.search(t) or _CONFRONTA.search(t)) and len({p for _a, _b, p in _dette(t)}) >= 1


def pronta(chiesto) -> str:
    """La chiamata gia' scritta, per pronti_file.pronte. "" = non confronta due cartelle."""
    t = str(chiesto or "")[:3000]
    if not confronta(t):
        return ""
    una, altra = _coppia(t)
    if not una or not altra:   # una sola nominata, o piu' di due: qui non si indovina
        return ""
    chiama = json.dumps({"azione": "confronta", "cartella": una, "con": altra}, ensure_ascii=False)
    poi = (" Poi, per copiare quelli che mancano, la chiamata e' gia' scritta nell'esito: ognuno va nella sua sottocartella, e quello che c'e' gia' non si tocca." if _COPIARE.search(t) else "")
    return (f"si comincia con una chiamata: pc_file_leggi con {chiama}. Guarda da solo tutte e due, sottocartelle comprese e dentro ai file, e dice che cosa manca, che cosa e' diverso e che cosa e' uguale: "
            f"non elencarle una per volta e non confrontare a memoria.{poi}")


# ------------------------------------------------------------------ «al suo posto»

def serve(intera) -> bool:
    return bool(_AL_SUO_POSTO.search(str(intera or "")[:6000]))


def _liscio(p) -> str:
    """«scrivania\\Chiavetta\\» e «Desktop/Chiavetta» sono la stessa."""
    pezzi = [x for x in re.split(r"[\\/]+", str(p or "").strip().strip("\"'«»")) if x and x != "."]
    if pezzi:
        pezzi[0] = next((n for n, come in lavoro_pc._CARTELLE if re.fullmatch(come, pezzi[0], _I)), pezzi[0])
    return "/".join(pezzi)


def _sotto(p: str, base: str) -> str | None:
    """Il percorso da «base» in giu'. None = non sta li' dentro."""
    p, base = _liscio(p), _liscio(base)
    return p[len(base) + 1:] if base and p.lower().startswith(base.lower() + "/") else None


def _quali(a: dict) -> list[str]:
    f = a.get("file")
    return [str(x) for x in (f if isinstance(f, list) else [f] if f else []) if str(x or "").strip()]


def da_li(a: dict) -> dict[str, str]:
    """{come l'ha scritto: il percorso da «cartella» in giu'}."""
    base = str(a.get("cartella") or "")
    return {f: (s if (s := _sotto(f, base)) is not None else _liscio(f)) for f in _quali(a)}


def _da_dove(a: dict) -> str:
    """La cartella che contiene tutti i file, quando l'AI non l'ha detta: stanno in almeno due diverse. "" = non si sa."""
    su = {tuple(_liscio(f).split("/")[:-1]) for f in _quali(a)}
    if len(su) < 2 or () in su:
        return ""
    comune = []
    for pezzi in zip(*su):
        if len({x.lower() for x in pezzi}) > 1:
            break
        comune.append(pezzi[0])
    return "/".join(comune)


def aggiungi(stato: dict, a: dict, intera) -> dict:
    """La chiamata con «stesse_cartelle», se l'utente ha chiesto di tenerle e l'AI li manda tutti in una. Se no quella di prima."""
    vuole = str(a.get("stesse_cartelle")).lower() in _SI
    a = {k: v for k, v in a.items() if k != "stesse_cartelle"}
    if a.get("azione") not in ("copia", "sposta") or a.get("per") or not a.get("in"):
        return a
    if vuole:
        return {**a, **({} if a.get("cartella") or not (li := _da_dove(a)) else {"cartella": li}), "stesse_cartelle": True}
    if not serve(intera):
        return a
    for c in stato.get("confrontate") or ():   # «cartella»: la sottocartella, «in»: la principale. O «cartella» non detta
        if _liscio(a["in"]).lower() != _liscio(c["di"]).lower():
            continue
        sua, file = str(a.get("cartella") or ""), _quali(a)
        giu = _sotto(sua, c["da"]) if sua else None
        if giu and not any(re.search(r"[\\/]", f) for f in file):
            return {**a, "cartella": c["da"], "file": [f"{giu}/{f}" for f in file or ["*"]], "stesse_cartelle": True}
        if (not sua or giu) and file and all(_sotto(f, c["da"]) for f in file):
            return {**a, "cartella": c["da"], "stesse_cartelle": True}
    if a.get("cartella"):
        file = da_li(a)
        if not file or any("/" in p or p == "*" or "." not in p for p in file.values()):   # «*», o una cartella intera: se di la' c'e' gia' diventerebbe «Clienti (2)»
            return {**a, "stesse_cartelle": True}
        return a
    return {**a, "cartella": li, "stesse_cartelle": True} if (li := _da_dove(a)) else a


# ------------------------------------------------------------------ un Jack di prima

_VOCE = re.compile(r"(?m)^- ([^\n]{1,250}?) — ([\d.,]+ ?[a-zA-Z]+)")
_TESTA = re.compile(r": (?:\d{1,5} cartell[ae], )?(\d{1,5}) file")


def divise(a: dict) -> list[tuple[str, dict]] | None:
    """[(sottocartella, la chiamata)]. None = quali sono non si sa da qui (una cartella intera, «*»)."""
    gruppi: dict[str, list[str]] = {}
    for detto, p in da_li(a).items():
        su, _barra, nome = p.rpartition("/")
        if "." not in nome.strip(".") or "*" in nome or "?" in nome:
            return None
        gruppi.setdefault(su, []).append(nome)
    base, dove = str(a.get("cartella") or "").rstrip("\\/"), str(a["in"]).rstrip("\\/")
    resto = {k: v for k, v in a.items() if k not in ("stesse_cartelle", "file", "cartella", "in", "prova", "come_prova")}
    if len(gruppi) == 1 and (s := next(iter(gruppi))) and _liscio(dove).lower().endswith("/" + s.lower()):   # «in» ce l'ha gia'
        return [(s, {**resto, "cartella": f"{base}/{s}", "file": gruppi[s], "in": dove})]
    return [(s, {**resto, "cartella": f"{base}/{s}" if s else base, "file": nomi, "in": f"{dove}/{s}" if s else dove}) for s, nomi in gruppi.items()] or None


def _voci(esito: dict) -> dict[str, str] | None:
    """{nome: quanto pesa}. None = l'elenco non c'e', o non e' intero."""
    testo = str(esito.get("testo") or "") if esito.get("ok") else ""
    voci = {n.lower(): p for n, p in _VOCE.findall(testo)}
    return voci if (m := _TESTA.search(testo[:1200])) and len(voci) >= int(m[1]) else None


async def col_vecchio(a: dict, chiedi) -> dict:
    """«stesse_cartelle» su un Jack che non lo sa: una chiamata per sottocartella. Quello che li' c'e' gia' non si copia, e si dice. chiedi(argomenti): il PC."""
    if not a.get("cartella"):
        return {"ok": False, "errore": "Con «stesse_cartelle» di' anche da quale cartella partono, in «cartella»: la sottocartella si conta da li'."}
    chiamate = divise(a)
    if not chiamate:
        return {"ok": False, "errore": "Jack su quel PC e' una versione vecchia e una cartella intera al suo posto non la sa mettere. Elencala (pc_file_leggi, azione «elenca», anche le sottocartelle) e ripeti la stessa chiamata con in «file» i nomi dei file, ognuno con "
                                       "la sua sottocartella davanti («Sottocartella/nome.pdf»)."}
    fatti, righe, diversi, gia, no = [], [], [], [], []
    for sotto, chiama in chiamate:
        la = await chiedi({"azione": "elenca", "cartella": chiama["in"]})
        ci_sono = _voci(la)
        if ci_sono is None and la.get("ok"):
            no.append(f"{chiama['in']}: ha troppi file per vedere quali ci sono gia', e non ho copiato niente li'.")
            continue
        if ci_sono and (doppi := [f for f in chiama["file"] if f.lower() in ci_sono]):
            qui = _voci(await chiedi({"azione": "elenca", "cartella": chiama["cartella"]})) or {}
            for f in doppi:
                rel = f"{sotto}/{f}" if sotto else f
                (gia if qui.get(f.lower()) == ci_sono[f.lower()] else diversi).append(rel)
            chiama = {**chiama, "file": [f for f in chiama["file"] if f not in doppi]}
        if not chiama["file"]:
            continue
        esito = await chiedi(chiama)
        if not esito.get("ok"):
            no.append(f"{sotto or 'quelli fuori dalle sottocartelle'}: {str(esito.get('errore') or 'non riuscito')[:200]}")
            continue
        nomi = [str(x) for x in esito.get("file") or []]
        fatti += [f"{sotto}/{n}" if sotto else n for n in nomi]
        righe.append(f"- in {esito.get('in') or chiama['in']}: {', '.join(nomi)}")
    verbo = "copiati" if a.get("azione") == "copia" else "spostati"
    if not fatti and no and not gia and not diversi:
        return {"ok": False, "errore": " ".join(no)[:900]}
    testo = [f"{verbo.capitalize()} ognuno nella sua sottocartella: {len(fatti)}. Adesso stanno:\n" + "\n".join(righe) if fatti else f"Niente di {verbo[:-1]}o."]
    if diversi:
        testo.append(f"NON {verbo} {len(diversi)}, perche' li' c'e' gia' un file con lo stesso nome e NON e' uguale. Non ho toccato niente; all'utente dilli uno per uno:\n" + "\n".join(f"- {d}" for d in diversi))
    if gia:
        testo.append(f"C'erano gia', con lo stesso nome e la stessa grandezza ({len(gia)}), lasciati stare: {', '.join(gia[:20])}.")
    if no:
        testo.append("NON riusciti: " + " ".join(no)[:900])
    if fatti:
        testo.append("Per tornare com'era: azione «annulla»" + (f", {len(righe)} volte (una per cartella)." if len(righe) > 1 else "."))
    return {"ok": True, "testo": "\n".join(testo), "quanti": len(fatti), "in": str(a["in"]), "file": fatti, "erano": [f.rpartition("/")[2] for f in fatti], "no": len(no), "diversi": diversi, "gia": bool(gia) and not fatti and not diversi, "stesse_cartelle": True}


# ------------------------------------------------------------------ che cosa si e' visto, e che cosa dice la risposta

_RIGA = re.compile(r"(?m)^- ([^\n]{1,300}?)(?: — [^\n]*)?$")


# «E copiamelo al suo posto»: un ordine, non «ho copiato sul desktop», «la copia di sicurezza», «senza copiare niente», «poi ti dico io quali copiare»
_COPIALI = re.compile(r"(?<!non )(?<!senza )(?<!la )(?<!una )(?<!di )(?<!ho )\b(?:copia(?:mel[oiae]|l[oiae]|mi|(?=\s{1,3}(?:quell|ci[oò]|solo|tutt|i\s|le\s|gli\s|nell|l[iì]\b)))|(?:me\s{1,3})?l[ie]\s{1,3}copi\b|aggiung(?:i(?:mel[oiae]|l[oiae])?)\b|mett(?:imel[oiae]|il[oiae])\b|porta(?:mel[oiae]|l[oiae])\b|copy\s{1,3}(?:it|them|the)\b|c[oó]pia(?:mel[oa]s?|l[oa]s?)\b|kopier\w{0,2}\s{1,3}(?:sie|es|mir|die)\b|copie[- ](?:les?|moi))", _I)
_PRIMA_CHIEDI = re.compile(r"\b(?:chiedi(?:mi|melo)?|dimmel[oi]|fammel[oi]\s{1,3}(?:sapere|vedere)|avvisa(?:mi)?|aspetta|ask\s{1,3}me|prima\s{1,3}(?:di\s{1,3})?(?:copiar|dimmi|chiedi|fammi)|ti\s{1,3}dico\s{1,3}io|decid\w{1,4}\s{1,3}io|(?:non|senza)\s{1,3}(?:ancora\s{1,3})?copi\w{1,6})", _I)
_CHIAMATA = re.compile(r"basta UNA chiamata: pc_file_cambia con (\{[^\n]{1,30000}?\})(?: \(quelli|\.(?:\n|\Z))")


def _da_copiare(a: dict, esito: dict, intera) -> tuple[str, dict] | None:
    """«Guarda che cosa c'e' li' che in Lavoro non ho, e copiamelo al suo posto»: confrontate le due cartelle, l'AI chiedeva «vuoi che li copi?» (1/1/2027). Quella chiamata l'ha gia' scritta il PC."""
    t = str(intera or "")[:3000]
    if not _COPIALI.search(t) or _PRIMA_CHIEDI.search(t) or not (m := _CHIAMATA.search(str(esito.get("testo") or ""))):
        return None
    una, altra = _coppia(t)
    if not una or not altra or _liscio(una).lower() != _liscio(a.get("cartella")).lower() or _liscio(altra).lower() != _liscio(a.get("con")).lower():
        return None
    try:
        return "pc_file_cambia", json.loads(m[1])
    except ValueError:
        return None


def segna(stato: dict, azione: str, a: dict, esito: dict, intera="") -> None:
    if azione == "confronta" and esito.get("da") and esito.get("di"):
        if c := _da_copiare(a, esito, intera):
            from . import al_posto_suo   # qui: si appoggia a mezzo programma
            al_posto_suo.promessa(stato, [c], vista=True)
        stato.setdefault("confrontate", []).append({"da": str(esito["da"]), "di": str(esito["di"]), "diversi": [str(x) for x in esito.get("diversi") or []][:200]})
    elif azione in ("copia", "sposta"):
        if str(a.get("stesse_cartelle")).lower() in _SI:
            stato.setdefault("al_suo_posto", []).append([str(x) for x in esito.get("diversi") or []][:200])
        elif int(esito.get("quanti") or 0) and not a.get("per") and (a.get("cartella") and any("/" in p for p in da_li(a).values()) or len({_liscio(f).rpartition("/")[0].lower() for f in _quali(a)}) > 1):
            stato["tutti_insieme_in"] = str(esito.get("in") or a.get("in") or "")
    elif azione == "annulla":
        stato.pop("tutti_insieme_in", None)


_DICE_AL_SUO_POSTO = re.compile(r"\b(?:stess[ae]|rispettiv[ae]|su[ae]|loro|propri[ae]|corrispondent[ei])\s{1,3}sotto\s?cartell[ae]\b|\b(?:al|nel)\s{1,3}(?:suo|loro|stesso)\s{1,3}posto\b|\b(?:same|respective|corresponding)\s{1,3}sub-?\s?folders?\b", _I)


def _nominato(rel: str, risposta: str) -> bool:
    nome = rel.rsplit("/", 1)[-1]
    return any(re.search(rf"(?<!\w){re.escape(n)}(?!\w)", risposta) for n in {nome.lower(), nome.rsplit(".", 1)[0].lower()} if n)


def manca(stato: dict, risposta) -> str:
    """Che cosa non torna nella risposta finale, da dire all'AI. "" = va bene. I file diversi vanno detti per nome, e «nelle stesse sottocartelle» solo se e' vero."""
    if not isinstance(risposta, str) or not (stato.get("confrontate") or stato.get("al_suo_posto") or stato.get("tutti_insieme_in")):
        return ""
    basso = risposta.lower()
    diversi = list(dict.fromkeys([d for c in stato.get("confrontate") or () for d in c["diversi"]] + [d for g in stato.get("al_suo_posto") or () for d in g]))
    muti = [d for d in diversi if not _nominato(d, basso)]
    if muti and not (len(diversi) > 15 and len(diversi) - len(muti) >= 5):   # di cento se ne dicono alcuni, e quanti sono
        return (f"Nella risposta manca questo, e l'utente lo deve sapere: {'questo file c' + chr(39) + 'e' + chr(39) if len(muti) == 1 else 'questi file ci sono'} in tutte e due le cartelle ma dentro {'e' + chr(39) if len(muti) == 1 else 'sono'} DIVERS{'O' if len(muti) == 1 else 'I'}: "
                + ", ".join(muti[:15]) + (f" e altri {len(muti) - 15}" if len(muti) > 15 else "") + ". Scrivi di nuovo la risposta, con i loro nomi e quale dei due e' piu' recente. Non copiarli e non sovrascriverli.")
    if (insieme := stato.get("tutti_insieme_in")) and _DICE_AL_SUO_POSTO.search(risposta):
        return (f"Non e' vero che stanno nelle loro sottocartelle: sono finiti tutti insieme in {insieme}. Rimettili com'erano (pc_file_cambia, azione «annulla») e rifai la chiamata con «stesse_cartelle»: true e «cartella» = quella principale da cui partono.")
    return ""
