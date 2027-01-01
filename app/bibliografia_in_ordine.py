"""«La bibliografia me la metti in ordine alfabetico per cognome, e se un libro c'è due volte ne lasci uno solo?» (1/1/2027).

Provando Jack con un'AI vera: l'ordine era giusto, ma i titoli si leggevano «*Vita in salina*», con gli asterischi, e il corsivo non c'era piu'. Mettere in fila dei paragrafi e' un lavoro da computer: si spostano interi, ognuno
col suo aspetto, e tutto il resto del documento non si tocca. Qui:
- chiesto_cosa():  vuole l'ordine, vuole togliere i doppi, o tutt'e due. «E' in ordine?», «aggiungi questo libro», «in ordine di anno» no: decide l'AI;
- voce():          di ogni libro il cognome, l'iniziale, l'anno e il resto. «Bonetti Rita» e «Bonetti R.» sono la stessa persona;
- ordine():        le voci in fila: cognome, nome, anno, titolo; e quali sono lo stesso libro scritto due volte;
- rifatto():       il documento coi paragrafi spostati, e riletto;
- mancano():       chi e' citato nel testo, «(Tosetti, 2014)», e in bibliografia non c'e';
- nota(), sua(), fai():  la chiamata gia' pronta per l'AI; se la riscrive a mano, l'app mette quella pronta.
Se una voce non si capisce, o i paragrafi non si possono spostare senza rompere qualcosa, non si fa niente e decide l'AI. Solo regole, sta sul server."""
from __future__ import annotations

import json
import re
import zipfile
from collections import Counter

from . import al_posto_suo, argini, cambia_parole, estranei, nel_documento, originale_resta, scritto_dall_app
from .quale_riga import liscio

TIPI = scritto_dall_app.TIPI
MASSIMO = 400   # libri in una bibliografia
_BIBLIO = r"(?:bibliografi[ae]|riferimenti bibliografici|opere citate|testi citati|bibliography|references|works cited)"
_LA_BIBLIO = re.compile(rf"\b{_BIBLIO}\b")
_TITOLO = re.compile(rf"(?:\W{{0,4}}(?:\d{{1,2}}|[ivx]{{1,4}})\W{{0,3}}\s?)?\W{{0,4}}{_BIBLIO}(?: (?:essenziale|generale|di riferimento|consultata|finale|e riferimenti))?\W{{0,4}}")
_METTI = r"(?:mett|rimett|riordin|ordin(?!e\b|i\b)|sistem|dispon|vogli|vorre|sort|put|order|arrang)\w*"
_IN_ORDINE = re.compile(rf"\b{_METTI}\b[^.;!?\n]{{0,70}}\b(?:in ordine|alfabetic\w+|alphabetical\w*|per (?:cognome|autore))\b|\b(?:ri)?ordin(?:a|ala|ale|ami|amela|are|arla|armi|armela|ata)\b[^.;!?\n]{{0,60}}\b(?:cognom|autor|alfabetic)\w*|\balphabeti[sz]e\b")
_PER_NOME = re.compile(r"\b(?:alfabetic\w+|alphabetical\w*|(?:per|di) (?:cognom|autor)\w*|by (?:author|surname|last name))\b")
_ALTRO_ORDINE = re.compile(r"\b(?:cronologic\w+|al contrario|inverso|dalla z|decrescente|per (?:titol|editor|argoment|capitol|importanz|tip)\w*|(?:di|in) ordine (?:di )?(?:titol|apparizion|citazion|comparsa)\w*|by title|chronological\w*)\b")
_PER_ANNO = re.compile(r"\b(?:per|di|secondo|in base al?l?') ?(?:anno|data)\b|\bdal (?:piu|meno) (?:vecchi|recent)\w*")
_DOPPI = re.compile(r"\b(?:(?:due|2|piu|tre) volte|doppion\w|doppi[ae]?\b|ripetut\w|ripetizion\w|duplicat\w*|duplicates?|twice)\b")
_TOGLI_DOPPI = re.compile(r"\b(?:lasci|tien|ten|togli|tolg|lev|elimin|cancell|rimuov|via|remov|delet|keep)\w*\b")
_NE_AGGIUNGE = re.compile(r"\b(?:aggiung|inseri|metti(?:ci|mi)? (?:anche|dentro|pure)|mettici|add\b|insert)\w*|\b(?:scriv|prepar|crea|compil|fa)\w* (?:\w+ )?(?:una|la) (?:\w+ )?bibliografia\b|\b(?:cambia|converti|trasforma|riscrivi|metti)\w*\b[^.;\n]{0,50}\b(?:stile|apa|mla|chicago|harvard|vancouver)\b")
_ALTRA_COSA = re.compile(r"\b(?:in ordine|alfabetic\w+)(?: (?:alfabetico|per \w+))? (?:anche )?(?:il |lo |la |i |gli |le |l')(?!bibliograf|libr|voc|autor|oper|riferiment|font|test[io]|stess|tutt)\w+")   # «in ordine alfabetico il glossario»
_SOLO_UNA_DOMANDA = re.compile(r"\b(?:e'|e|sia|sono|era) (?:gia |tutt\w )?in ordine\b(?!,? (?:mett|sistem|ordin))")
_NON = re.compile(rf"\bnon (?:\w+ ){{0,3}}(?:{_METTI}|tocc\w+|cambi\w+|modific\w+) (?:\w+ ){{0,3}}{_BIBLIO}|{_BIBLIO},? (?:non (?:\w+ ){{0,3}}(?:{_METTI}|tocc\w+|cambi\w+|modific\w+)|(?:lascial\w+|resta\w*) (?:cosi|com'e|stare|come)|va bene)\b")
_CITATI = re.compile(r"\b(?:cit(?:o|at\w|ando|azion\w+)|nomin(?:o|at\w)|richiam\w+|cited?|citations?)\b")

_PARTICELLE = r"(?:(?:[Dd][eaio]|[Dd]e[lg]li?|[Dd]el(?:la|lo|le)?|[Dd]al(?:la)?|[Dd]eg?li|[Ll][aoei]|[Vv]an|[Vv]on|[Dd]er|[Dd]en|[Dd]u|[Dd]es|[Ss]an)\s){0,3}"
_UN_NOME = r"(?:[DdOoLl]['’])?[A-ZÀ-Þ][^\W\d_]*(?:[-'’][^\W\d_]+){0,2}"
_COGNOME = rf"{_PARTICELLE}{_UN_NOME}(?:\s{_UN_NOME})?"
_INIZIALI = r"[A-ZÀ-Þ][a-zà-þ]?\.(?:\s?-?[A-ZÀ-Þ]\.){0,3}"
_PRIMA_IL_COGNOME = re.compile(rf"({_COGNOME}),?\s({_INIZIALI})(?=[\s,:;(&–-]|$)")
_PRIMA_L_INIZIALE = re.compile(rf"({_INIZIALI})\s?({_COGNOME})(?=\s?[,:;(&–-]|\se\s|$)")
_DUE_PAROLE = re.compile(rf"({_UN_NOME})\s({_UN_NOME})(?=\s?[,:;(]|$)")
_COGNOME_E_NOME = re.compile(rf"({_COGNOME}),\s({_UN_NOME})(?=\s?[,:;(.])")
_TANTI = re.compile(r"A{2}\.?\s?V{2}\.?|[A-Z]{4,14}(?=[,.:;(\s])(?!\s[A-ZÀ-Þ])")   # AA.VV., ISTAT
_ANNO = re.compile(r"(?<![\d/.-])(1[5-9]\d\d|20\d\d)[a-z]?(?![\d/])")
_A_MANO = re.compile(r"\s{0,6}[\[(]?\d{1,3}[\])]?[.)\]]\s")
_RIMANDO = re.compile(r"(?<![\w\]])\[\d{1,3}(?:\s?[,;-]\s?\d{1,3}){0,6}\]")


def chiesto_cosa(chiesto) -> tuple[bool, bool] | None:
    """(in ordine, senza doppi). None = non lo ha chiesto, o vuole un'altra cosa."""
    piano = liscio(str(chiesto or "")[:6000]).replace("’", "'")
    if not _LA_BIBLIO.search(piano) or _NE_AGGIUNGE.search(piano) or _ALTRA_COSA.search(piano) or _NON.search(piano) or _ALTRO_ORDINE.search(piano) or _PER_ANNO.search(piano) and not _PER_NOME.search(piano):
        return None
    fila = bool(_IN_ORDINE.search(piano)) and not (_SOLO_UNA_DOMANDA.search(piano) and not _PER_NOME.search(piano))
    doppi = any(_TOGLI_DOPPI.search(piano[max(0, m.start() - 60):m.end() + 60]) for m in _DOPPI.finditer(piano))
    return (fila, doppi) if fila or doppi else None


# ------------------------------------------------------------------ una voce

def _nudo(t: str) -> str:
    return re.sub(r"[^\w]", "", liscio(t))


def voce(riga: str, prima_il_nome: bool | None = None) -> dict | None:
    """{"cognome", "nome", "anno", "resto"} di una riga della bibliografia. None = non ne ha la forma. prima_il_nome: in questa bibliografia si scrive «Rita Bonetti» (True) o «Bonetti Rita» (False); None = non si sa, e con due parole non si decide."""
    r = " ".join(str(riga or "").split())
    if not 12 <= len(r) <= 900 or _A_MANO.match(r):
        return None
    anni = _ANNO.findall(r)
    if not anni and r.count(",") < 2:
        return None
    come = ""
    if m := _TANTI.match(r):
        cognome, nome = m[0], ""
    elif m := _PRIMA_IL_COGNOME.match(r):
        cognome, nome, come = m[1], m[2], "cognome"
    elif m := _PRIMA_L_INIZIALE.match(r):
        cognome, nome, come = m[2], m[1], "nome"
    elif m := _DUE_PAROLE.match(r):
        due = [m[1], m[2]]
        grandi = [len(x) > 2 and x.isupper() for x in due]
        if grandi[0] != grandi[1]:
            gira = grandi[1]
        elif prima_il_nome is None:
            return {"cognome": "", "nome": "", "anno": "", "resto": "", "come": "due"}
        else:
            gira = prima_il_nome
        cognome, nome = (due[1], due[0]) if gira else (due[0], due[1])
    elif m := _COGNOME_E_NOME.match(r):
        cognome, nome = m[1], m[2]
    else:
        return None
    resto = r[m.end():]
    altri = re.match(rf"(?:\s?(?:,|;|&|–|-|\be\b|\bed\b|\band\b)\s?(?:{_COGNOME},?\s{_INIZIALI}|{_INIZIALI}\s?{_COGNOME})(?=[\s,:;(&–-]|$)){{1,8}}", resto)
    titolo = re.split(r"[,.;:]\s|\s[–-]\s|[,.;]$", re.sub(r"^[\s,.;:–-]*(?:\((?:1[5-9]|20)\d\d[a-z]?\))?[\s,.;:–-]*", "", resto[altri.end():] if altri else resto))[0]
    return {"cognome": _nudo(cognome), "nome": _nudo(nome), "altri": _nudo(altri[0]) if altri else "", "anno": anni[-1] if anni else "", "titolo": _nudo(titolo), "resto": " ".join(re.findall(r"\w+", liscio(resto))), "come": come}


def _le_voci(righe: list[str]) -> list[dict] | None:
    """Tutte, o None se anche una sola non si capisce."""
    prove = [voce(r) for r in righe]
    if not all(prove):
        return None
    if any(v["come"] == "due" for v in prove):   # «Bonetti Rita», o «Rita Bonetti»? Lo dicono le altre
        modi = Counter(v["come"] for v in prove if v["come"] in ("cognome", "nome"))
        if len(modi) != 1:
            return None
        prove = [voce(r, "nome" in modi) for r in righe]
    return prove if sum(bool(v["anno"]) for v in prove) * 10 >= len(prove) * 7 else None


def _stesso_libro(a: dict, b: dict) -> bool:
    if not a["cognome"] or a["cognome"] != b["cognome"] or a["nome"][:1] != b["nome"][:1] or a["altri"] != b["altri"] or a["anno"] != b["anno"] or a["titolo"] != b["titolo"] or not a["titolo"]:
        return False
    if len(a["nome"]) > 1 < len(b["nome"]) and not a["nome"].startswith(b["nome"]) and not b["nome"].startswith(a["nome"]) and min(len(a["nome"]), len(b["nome"])) > 3:
        return False   # Ferri Luisa e Ferri Lucio
    corto, lungo = sorted((a["resto"].split(), b["resto"].split()), key=len)
    return corto == lungo or bool(a["anno"]) and not Counter(corto) - Counter(lungo)   # lo stesso, e una volta manca l'editore


def ordine(righe: list[str], in_fila: bool = True, senza_doppi: bool = True) -> tuple[list[int], list[tuple[int, int]]] | None:
    """(i numeri delle righe, come vanno messe; [(quella tolta, quella rimasta)]). None = non si capisce."""
    if not 3 <= len(righe) <= MASSIMO or not (voci := _le_voci(righe)):
        return None
    resta, doppi = list(range(len(righe))), []
    corte = sum(len(v["nome"]) <= 3 for v in voci) * 2 >= len(voci)
    for i, v in enumerate(voci):
        for j in [x for x in resta if x < i]:
            if i in resta and _stesso_libro(voci[j], v):
                # resta quella piu' intera; a pari, quella scritta come le altre; a pari, la prima
                meglio = lambda k: (len(voci[k]["resto"]), (len(voci[k]["nome"]) <= 3) == corte)  # noqa: E731
                via, tiene = (j, i) if meglio(i) > meglio(j) else (i, j)
                doppi.append((via, tiene))
                resta.remove(via)
    if not senza_doppi:
        resta = list(range(len(righe)))
    if in_fila:
        resta.sort(key=lambda k: (voci[k]["cognome"], voci[k]["nome"][:1], voci[k]["altri"], voci[k]["anno"] or "9999", voci[k]["resto"]))
    return resta, doppi


def _dove(righe: list[str]) -> tuple[int, int] | None:
    """(dalla voce, alla voce esclusa) sotto al titolo «Bibliografia»."""
    for t in (i for i in range(len(righe) - 1, -1, -1) if len(righe[i]) < 60 and _TITOLO.fullmatch(" ".join(liscio(righe[i]).lstrip("#* ").split()))):
        fine = t + 1
        while fine < len(righe) and voce(righe[fine]):
            fine += 1
        if fine - t - 1 >= 3:
            dopo = righe[fine] if fine < len(righe) else ""
            titolo = not dopo or dopo[:1] == "#" or len(dopo) <= 60 and not re.search(r"[,;:.\d]", dopo.strip(" .:")) or dopo.startswith("(In ")
            return None if not titolo and any(voce(r) for r in righe[fine:fine + 4]) else (t + 1, fine)   # in mezzo c'e' una voce che non si capisce
    return None


def mancano(righe: list[str], da: int, a: int) -> list[str]:
    """Le citazioni «(Cognome, anno)» e «Cognome (anno)» che in bibliografia non hanno il loro libro, com'e' scritto nel testo."""
    voci = _le_voci(righe[da:a]) or []
    interi = {(_nudo(x), v["anno"]) for r, v in zip(righe[da:a], voci) for x in re.findall(_UN_NOME, r)} | {(v["cognome"], v["anno"]) for v in voci}
    nomi, fuori = {n for n, _a in interi}, {}
    for r in (*righe[:da], *righe[a:]):
        r = r[:20_000]
        trovate = [(m[1], m[2]) for p in re.finditer(r"\(([^()]{6,300})\)", r) for m in re.finditer(rf"(?:^|[;:]\s?|\b(?:cfr\.?|vedi|cit\. in|in|e|da)\s)({_COGNOME})(?:,?\s(?:{_INIZIALI}|et al\.?|e altri|(?:e|&)\s{_COGNOME}))?\s?,?\s((?:1[5-9]|20)\d\d)[a-z]?\b", p[1])]
        trovate += [(m[1], m[2]) for m in re.finditer(rf"\b({_COGNOME})(?:\set al\.?)?\s\(((?:1[5-9]|20)\d\d)[a-z]?(?=[),:;])", r)]
        for nome, anno in trovate:
            n = _nudo(nome)
            if (n, anno) in interi or any((_nudo(x), anno) in interi for x in nome.split() if len(x) > 3):
                continue
            fuori.setdefault((n, anno), f"{nome} ({anno})" + (": in bibliografia c'e', ma con un altro anno" if n in nomi else ""))
    return list(fuori.values())[:20]


# ------------------------------------------------------------------ il documento

def _fermo_li(p: str) -> bool:
    """Un paragrafo che, cambiando posto, romperebbe qualcosa: un campo o un segnalibro che comincia qui e finisce piu' giu', la fine di una parte, un salto di pagina."""
    if re.search(r'<w:sectPr\b|<w:pageBreakBefore\b|<w:br\b[^<>]*w:type="(?:page|column)"|<w:(?:ins|del|moveFrom|moveTo)\b|<text:(?:change|change-start|change-end)\b', p):
        return True
    for apre, chiude in (('w:fldCharType="begin"', 'w:fldCharType="end"'), ("<w:bookmarkStart", "<w:bookmarkEnd"), ("<w:commentRangeStart", "<w:commentRangeEnd"), ("<text:bookmark-start", "<text:bookmark-end")):
        if p.count(apre) != p.count(chiude):
            return True
    return False


_FRA_DUE = re.compile(r"(?:\s|<w:p\b[^<>]*/>|<text:p\b[^<>]*/>|<w:p\b[^<>]*>(?:(?!</?w:(?:p|t|drawing|pict|sectPr|br|instrText|fldChar)\b).)*?</w:p>|<w:proofErr\b[^<>]*/>)*", re.S)


def rifatto(dati: bytes, nome: str, in_fila: bool, senza_doppi: bool) -> tuple[bytes, list[str], list[tuple[str, str]]] | None:
    """(il documento, le voci adesso, [(tolta, rimasta)]). None = da qui non si fa."""
    if nome.lower().endswith(scritto_dall_app.DI_TESTO):
        testo = cambia_parole._di_testo(dati, nome)[0]
        capo = "\r\n" if "\r\n" in testo else "\n"
        tutte = testo.replace("\r\n", "\n").split("\n")
        pieni = [i for i, r in enumerate(tutte) if r.strip()]
        if not (fatto := _le_nuove([tutte[i].strip() for i in pieni], in_fila, senza_doppi)):
            return None
        (da, a), nuovi, voci, doppi = fatto
        posti = pieni[da:a]
        messe = {i: tutte[posti[nuovi[k]]] if k < len(nuovi) else None for k, i in enumerate(posti)}
        vuote = {i + 1 for i, r in messe.items() if r is None and i + 1 < len(tutte) and not tutte[i + 1].strip() and i - 1 not in posti}   # la riga vuota che aveva sotto
        nuove = [messe.get(i, r) for i, r in enumerate(tutte) if i not in vuote]
        return capo.join(r for r in nuove if r is not None).encode("utf-8"), voci, doppi
    libre = nome.lower().endswith(".odt")

    def fai(z: zipfile.ZipFile):
        from . import stesso_documento
        with z:
            cambia_parole.si_puo_toccare(z)
            pezzo = "content.xml" if libre else "word/document.xml"
            if pezzo not in z.namelist() or z.getinfo(pezzo).file_size > cambia_parole._PEZZO_MASSIMO:
                return None
            x, come = cambia_parole._leggi_xml(z.read(pezzo))
            pieni = [b for b in (nel_documento._blocchi_libre(x) if libre else nel_documento._blocchi_word(x, "")) if b.testo.strip()]
            if not (fatto := _le_nuove([" ".join(b.testo.split()) for b in pieni], in_fila, senza_doppi)):
                return None
            (da, a), nuovi, voci, doppi = fatto
            blocchi = pieni[da:a]
            pezzi = [x[b.da:b.a] for b in blocchi]
            fra = [x[b.a:c.da] for b, c in zip(blocchi, blocchi[1:])]
            via = set(range(len(blocchi))) - set(nuovi)
            if any(b.che != "p" for b in blocchi) or any(map(_fermo_li, pezzi)) or not all(_FRA_DUE.fullmatch(f) for f in fra) or any(nel_documento._che_cosa(pezzi[k], x) for k in via):
                return None
            messi = "".join(pezzi[k] + (fra[i] if i < len(nuovi) - 1 else "") for i, k in enumerate(nuovi))
            x = x[:blocchi[0].da] + messi + x[blocchi[-1].a:]
            return stesso_documento._riscritto(z, {pezzo: x.encode(come)}), voci, doppi
    try:
        prima = nel_documento.righe(dati, nome)
        if not (fatto := cambia_parole._apri_documento(dati, fai)):
            return None
        adesso = nel_documento.righe(fatto[0], nome)
    except (nel_documento.Errore, cambia_parole.Errore, ValueError, KeyError, IndexError, zipfile.BadZipFile):
        return None
    da, a = _dove(prima)
    return fatto if adesso == [*prima[:da], *fatto[1], *prima[a:]] else None


def _le_nuove(righe: list[str], in_fila: bool, senza_doppi: bool):
    """((da, a), i numeri come vanno messi, le voci adesso, [(tolta, rimasta)])"""
    if not (posto := _dove(righe)) or any(_RIMANDO.search(r) for r in righe[:posto[0]]):   # «[3]» nel testo: l'ordine lo danno i numeri
        return None
    sue = righe[slice(*posto)]
    if not (fatto := ordine(sue, in_fila, senza_doppi)):
        return None
    return posto, fatto[0], [sue[k] for k in fatto[0]], [(sue[v], sue[t]) for v, t in fatto[1]]


# ------------------------------------------------------------------ con l'AI

def _simile(righe) -> set[str]:
    return {_nudo(r) for r in righe}


def _quasi(righe: list[str]) -> list[str]:
    """Lo stesso titolo dello stesso autore, con un anno diverso: possono essere due edizioni, e lo decide l'utente."""
    voci, fuori = _le_voci(righe) or [], []
    for i, b in enumerate(voci):
        for a in voci[:i]:
            if a["cognome"] and a["cognome"] == b["cognome"] and a["titolo"] == b["titolo"] and len(a["titolo"]) > 5 and a["anno"] != b["anno"]:
                fuori.append(righe[i])
    return fuori[:4]


def _racconto(c: dict) -> str:
    fila, doppi, manca = c["che"][0], c["doppi"], c["mancano"]
    return ((f" Le voci adesso sono {len(c['voci'])}" + (", in ordine di cognome: " if fila else ": ") + " / ".join(v[:70] for v in c["voci"][:40]) + ".")
            + (" Tolte perche' erano lo stesso libro scritto due volte: " + "; ".join(f"«{v}» (resta «{t}»)" for v, t in doppi[:8]) + ". I libri diversi dello stesso autore restano tutti." if c["che"][1] and doppi else " Non c'erano libri scritti due volte." if c["che"][1] else
               " DA DIRE ALL'UTENTE: c'e' due volte lo stesso libro, e l'ho lasciato: " + "; ".join(f"«{v}»" for v, _t in doppi[:4]) + "." if doppi else "")
            + (" DA DIRE ALL'UTENTE: questo c'e' due volte con un anno diverso, possono essere due edizioni e non l'ho tolto: " + "; ".join(f"«{v}»" for v in c["quasi"]) + "." if c["quasi"] else "")
            + ("" if manca is None else " Citati nel testo, ma in bibliografia non ci sono (DA DIRE ALL'UTENTE, lo ha chiesto): " + "; ".join(manca) + "." if manca else " Tutti quelli citati nel testo fra parentesi ci sono anche in bibliografia."))


async def nota(stato: dict, chiesto, testi: dict[str, str], prendi) -> str:
    """La bibliografia gia' pronta, provata sul documento vero. prendi(dove): i byte, il nome e il posto del file sul PC."""
    if stato.get("bibliografia") or stato.get("modo") == "piano" or not stato.get("sul_pc") or not (che := chiesto_cosa(chiesto)):
        return ""
    buoni = [d for d, t in list(testi.items())[:8] if str(d).lower().endswith(TIPI) and _le_nuove([" ".join(r.split()) for r in str(t or "")[:600_000].split("\n") if r.strip()][:6000], *che)]
    if len(buoni) != 1:
        return ""
    try:
        dati, nome, dove = await prendi(buoni[0])
        fatto = await argini.in_corsia("documenti", rifatto, dati, nome, *che) if dati else None
        if not fatto:
            return ""
        prima = await argini.in_corsia("documenti", _righe, dati, nome)
    except Exception as exc:  # noqa: BLE001 - e' un aiuto: se va male, il lavoro si fa come prima
        print(f"[bibliografia] saltata: {type(exc).__name__}: {exc}")
        return ""
    da, a = _dove(prima)
    c = scritto_dall_app.lavoro(dove, chiesto, che=che, voci=fatto[1], erano=prima[da:a], doppi=fatto[2], quasi=_quasi(fatto[1]), mancano=mancano(prima, da, a) if _CITATI.search(liscio(str(chiesto)[:6000])) else None)
    if fatto[1] == prima[da:a]:
        return "\n\n(Dall'app, non dall'utente) La bibliografia e' gia' a posto: non c'e' niente da cambiare, e il documento non va riscritto." + _racconto(c)
    stato["bibliografia"] = c
    al_posto_suo.promessa(stato, [scritto_dall_app.chiamata(c)])
    return (f"\n\n(Dall'app, non dall'utente) LA BIBLIOGRAFIA E' GIA' PRONTA: i paragrafi sono spostati interi, coi loro corsivi, e il resto del documento non cambia.{_racconto(c)} Non riscriverla a mano: pc_file_cambia {json.dumps(scritto_dall_app.chiamata(c)[1], ensure_ascii=False)}."
            + (f" Il file di adesso («{originale_resta.solo(dove)}») resta com'e', come vuole l'utente. Se ha detto lui come chiamare quello nuovo, cambia solo il nome in «file»." if c["resta"] else ""))


def _righe(dati: bytes, nome: str) -> list[str]:
    if nome.lower().endswith(scritto_dall_app.DI_TESTO):
        return [r.strip() for r in cambia_parole._di_testo(dati, nome)[0].replace("\r\n", "\n").split("\n") if r.strip()]
    return nel_documento.righe(dati, nome)


def _firma(azione: str, a: dict) -> str:
    return json.dumps([azione, a.get("testo"), a.get("cerca"), a.get("ordina")], ensure_ascii=False, default=str)


def sua(stato: dict, azione: str, a: dict) -> bool:
    """La chiamata corta, o la bibliografia rifatta a mano in qualunque modo: due o piu' voci riscritte, o le righe messe in ordine."""
    c = stato.get("bibliografia")
    if not c:
        return False
    if scritto_dall_app.e_pronto(azione, a):
        return scritto_dall_app._corto(scritto_dall_app._file(a)) == scritto_dall_app._corto(c["in"]) or scritto_dall_app.stesso(c, a) or c["resta"]
    if c.get("lascia") == _firma(azione, a) or not scritto_dall_app.stesso(c, a) or "dati" in a:
        return False
    if azione == "sposta_righe":
        return bool(a.get("ordina"))
    sue = _simile([*c["erano"], *c["voci"]])
    return azione in ("scrivi", "cambia_testo") and sum(_nudo(r) in sue for r in str(a.get("testo") or "")[:200_000].split("\n")) >= 2


async def fai(stato: dict, a: dict, prendi, esegui) -> str:
    """La scrive l'app, sul documento com'e' adesso. esegui: _esegui_file."""
    c, corta = stato["bibliografia"], scritto_dall_app.e_pronto(str(a.get("azione") or ""), a)
    if c["fatto"]:
        c["lascia"] = _firma(str(a.get("azione") or ""), a)
        return (f"E' GIA' FATTO: «{originale_resta.solo(c['fatto'])}» ha la bibliografia a posto.{_racconto(c)} Rispondi all'utente." if corta else
                f"NON SCRITTO ANCORA: la bibliografia l'ha gia' messa a posto l'app in «{originale_resta.solo(c['fatto'])}», coi titoli in corsivo; riscritta a mano li perderebbe.{_racconto(c)} Se l'utente vuole un'altra cosa ancora, ripeti la stessa chiamata.")
    dati, nome, dove = await prendi(c["dove"])
    fatto = await argini.in_corsia("documenti", rifatto, dati, nome, *c["che"]) if dati else None
    if not fatto:
        c["lascia"] = _firma(str(a.get("azione") or ""), a)
        scritto_dall_app.ritira(stato, c)
        return "NON SCRITTO: il documento adesso e' diverso, e l'app non riesce a farlo da sola. Fallo tu con cambia_testo: «cerca» = le voci com'erano, tutte insieme, «testo» = le stesse voci nell'ordine giusto, senza asterischi."
    esito, no = await scritto_dall_app.metti(stato, c, a, dove, fatto[0], esegui)
    return esito if no else (esito + "\nI paragrafi sono stati spostati interi, coi loro corsivi; il resto del documento e' uguale a prima." + _racconto(c)
                             + ("" if corta else " Con questa chiamata e' cambiata solo la bibliografia: le altre modifiche chieste a questo documento, se ce ne sono, falle adesso con cambia_testo."))
