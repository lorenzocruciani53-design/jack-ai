"""«I candidati sono in candidati, un Excel nei Documenti, e nella cartella seggi, sempre lì, ci sono i voti»: tutti i documenti che l'utente ha detto per nome, con o senza «.xlsx» (2/1/2027).

Quasi tutti parlano cosi', e Jack li apriva uno alla volta quando ci pensava l'AI: un giro per documento, e quello che andava contato si cominciava a contare con meta' dei fogli (AI vera: «non c'e' un elenco dei candidati», e non
l'aveva ancora aperto). detti(): che cosa aprire subito, tutto insieme. mancano(): di quelli nominati, che cosa non s'e' ancora letto. Solo regole, sul server; nel dubbio niente: un documento in piu' non trovato e' un passo perso."""
from __future__ import annotations

import re

from . import il_documento_c_e, lavoro_pc, nella_cartella
from .quale_riga import liscio

QUANTI = 4
_TIPO = r"(?:word|excel|pdf|file(?: di testo| excel| word| pdf)?|foglio(?: excel| di calcolo| word)?|documento(?: word)?|testo|csv|powerpoint|libre ?office|calc)"
_POSTO = "|".join(come for _n, come in lavoro_pc._CARTELLE)
_LI = r"(?:sempre |anche (?:lui |lei |quello )?|pure )?(?:lì|li'|là|la')(?: (?:accanto|dentro|vicino|a fianco|di fianco|insieme))?(?!\w)"
_DOVE = rf"(?:sempre |anche (?:lui |lei )?|tutt[ie] (?:e )?(?:due|tre|quattro) )?(?:nei|negli|nella|nel|sul|sulla|in|on)\s(?:i?\s?mi[oe]i?\s|my\s|the\s)?(?:{_POSTO})\b"
# il nome, e subito dopo che cos'e' e dove sta. Senza la virgola solo se dice anche che tipo di file e': «è posti teatro un excel nei documenti»
_DOPO = re.compile(rf"(?i)[»\"”']?(?:\s?,\s(?:(?:(?:è|e'|ed è)\s)?(?:un[ao']?|l['’]|il|quel)\s?{_TIPO}\b,?\s?(?:che (?:ho|tengo|sta|trovi|c'è|è)\s)?)?(?:{_DOVE}|{_LI})|\s(?:(?:è|e')\s)?(?:un[ao']?|l['’])\s?{_TIPO}\s(?:{_DOVE}|{_LI})|\s(?:{_DOVE})(?=\s?(?:[,.;:!?\n]|\Z|e\b|ma\b|mi\b|me\b)))")
_PRIMA = re.compile(r"(?i)(?:(?<=\s)|(?<=\A)|(?<=[«\"“(]))(?:in|è|e'|sono|il pdf|il word|l['’]excel|si chiama|chiamat[oa])\s[«\"“']?(?=(?P<nome>[^\W_][\w'’-]*(?:\s[\w'’-]+){0,6}))")
_NON_E = re.compile(r"(?i)(?:\w*ordine|silenzio|vacanza|vendita|prova|attesa|corso|regola|comune|un|una|uno|il|lo|la|l|i|gli|le|d[iae]l?|dell\w|dei|degli|dall\w|col|coi|con|per|tra|fra|più|piu|meno|cui|che|chi|cosa|quest\w|quell\w|cert\w|qualche|ordine|fondo|cima|mezzo|giro|casa|ufficio|italiano|inglese|tutto|tutti|tutte|modo|bella|parte|pace|ferie|sempre|qui|lì|li|là|"
                   r"word|excel|pdf|file|foglio|documento|csv|powerpoint|cartella|una|documenti|download|downloads|scaricati|desktop|scrivania|immagini|solo|anche|già|ancora|stat[oaie]|quas\w|molt\w|tropp\w|non|sott?o|sopra|salvat\w|mess\w|scritt\w|rimast\w|finit\w|pront\w|divis\w|ordinat\w|due|tre|quattro|cinque|sei|sette|otto|nove|dieci)(?!\w)(?!\s(?:fa|e la)\b)")
_LO_METTE_LI = re.compile(r"(?i)\b(?:salva\w*|metti\w*|mette\w*|crea\w*|esport\w+|scriv(?:i|imi|ilo|ila|imelo|ere)|copia\w*|sposta\w*|fa(?:mmi|i|mmelo|mmela|re)|prepara\w*|rinomina\w*|chiama\w*|converti\w*|traduci\w*|genera\w*|nuov[oa]|save|put|create)\b(?:\s[\w'’]+){0,7}\s$")
_UNA_CARTELLA = re.compile(r"(?i)\b(?:cartell\w+|sottocartell\w+|folder)\s(?:[\w'’]+\s){0,2}$")
_FINISCE = frozenset("è e sta stanno che allora io tu lui lei noi nei nel nella nelle negli sul sulla sui sulle in ma ed o oppure devi puoi me mi ti ci si un una uno poi adesso ora dove quando come ho hai ha sempre anche l'excel l'pdf sono era is on and it that which".split())
_UN_TIPO = re.compile(rf"(?i)(?:\bun[ao']?|l['’])\s?{_TIPO}\b")
_TUTTI_E_DUE = re.compile(r"(?i)\btutt[ie] e due\b")
_SCRITTO_IN = re.compile(r"(?i)(?:\w+(?:at|ut|it|ott|ritt|ess|ost)[oaie]|segno|segna|scrivo|tengo|metto|trovi|trova|sta|stanno)\s(?:\w+\s)?in\s")   # «è spiegato in istruzioni caf»: il nome comincia dopo
_CE_L_HA_LI = re.compile(r"(?i)\b(?:sono|sta|stanno|scritt[oaie]|segnat[oaie]|ho|messo|messi|messe|segno|scrivo|tengo|trovi|è)\s$")
_IN_MEZZO = frozenset("e di del della dei delle degli da al alla per con a il la le i lo gli in su che".split())


def _nome(c: str, m) -> tuple[str, int]:
    """(il nome, dove finisce): le parole finche' dopo non c'e' scritto che cos'e' e dove sta."""
    for fine in [x.end() for x in re.finditer(r"[\w'’-]+", m["nome"])]:
        if _DOPO.match(c, m.start("nome") + fine):
            return m["nome"][:fine].strip("'’ "), m.start("nome") + fine
    return "", 0


def detti(chiesto) -> list[str]:
    """[«Documenti/candidati», «Download/benzina nuova»], nell'ordine in cui li ha detti."""
    c = re.sub(r"[ \t\xa0]+", " ", chiesto[:4000]) if isinstance(chiesto, str) else ""
    fuori, posto = [], ""
    dove_li = [(x.start(), n) for n, come in lavoro_pc._CARTELLE for x in list(re.finditer(rf"(?i)\b(?:nei|negli|nella|nel|sul|sulla|in|on)\s(?:i?\s?mi[oe]i?\s|my\s)?(?:{come})\b", c))[:20]]
    for m in list(_PRIMA.finditer(c))[:60]:
        nome, fine = _nome(c, m)
        if not nome or len(nome) < 3 or len(nome.split()) > 6 or re.search(r"\.\w{2,5}$", nome) or c[fine:fine + 1] == "." or il_documento_c_e._UN_ORDINE.match(nome) or _SCRITTO_IN.match(nome):
            continue
        d, parole = _DOPO.match(c, fine), nome.lower().split()
        if _NON_E.match(nome) and not (len(parole) >= 3 and parole[0] in ("il", "la", "lo", "i", "gli", "le") and _UN_TIPO.search(d[0])):   # «il copione è la volpe e la luna, un Word nei Documenti»
            continue
        if any(p in ("il", "la", "lo", "i", "gli", "le") and i and parole[i - 1] not in ("e", "di", "con", "per", "tra", "fra", "da") for i, p in enumerate(parole)):   # «è giusto il verbale nei documenti?»
            continue
        if not re.match(r"[»\"”']?\s?,", d[0]) and not _UN_TIPO.search(d[0]) and re.match(r"(?i)(?:in|è|e'|sono)\s", m[0]) and not (len(parole) >= 2 and re.match(r"(?i)in\s", m[0]) and _CE_L_HA_LI.search(c[max(0, m.start() - 40):m.start()])):   # senza la virgola: solo «le ho scritte in medicine rimaste nei documenti»
            continue
        if any(p in _FINISCE and not (0 < i < len(parole) - 1 and p in _IN_MEZZO) for i, p in enumerate(parole)):
            continue
        prima = re.split(r"[.!?;\n]", c[max(0, m.start() - 110):m.start()])[-1]
        if (_LO_METTE_LI.search(prima) and not re.search(r"(?i)\b(?:che|dove|quell\w)\b[^,]{0,60}$", prima)) or _UNA_CARTELLA.search(prima) or re.match(r"(?i)[^.;!?\n]{0,40}\bcartella\b", c[fine:fine + 12]):
            continue
        if qui := next((n for n, come in lavoro_pc._CARTELLE if re.search(rf"(?i)\b(?:{come})\b", d[0])), ""):
            posto = qui
        else:   # «l'Excel lì accanto»: il posto detto prima
            posto = max((x for x in dove_li if x[0] < m.start()), default=(0, ""))[1]
        if posto and posto not in ("Immagini", "Musica", "Video") and (f := f"{posto}/{nome}") not in fuori:
            if (due := _TUTTI_E_DUE.search(d[0])) and (x := re.search(r"(?i)\b(?:è|e'|sono in|in)\s(?P<n>[^\W_][\w'’-]*(?:\s[\w'’-]+){0,4}),[^,.;!?\n]{0,60}$", c[max(0, m.start() - 120):m.start()])) and not _NON_E.match(x["n"]) and not {*x["n"].lower().split()} & (_FINISCE - _IN_MEZZO):
                fuori.append(f"{posto}/{x['n']}")   # «il modello è modello preventivo, i prezzi sono in listino tende, tutti e due nei Documenti»
            fuori.append(f)
    return fuori[:QUANTI]


def _piano(t) -> str:
    return " ".join(re.findall(r"[^\W_]+", liscio(re.sub(r"\.\w{2,5}$", "", str(t)))))


def mancano(chiesto, letti, coi_tipi=()) -> list[str]:
    """Dei documenti detti per nome e della cartella, quelli che non s'e' ancora letto. letti: «Documenti/seggi/seggio 1.docx»… coi_tipi: «Documenti/*gennaio.docx», come li da' documento_detto.nominati()."""
    nomi = {_piano(re.split(r"[\\/]", str(d))[-1]) for d in letti}
    fuori = [f for f in detti(chiesto) if _piano(f.partition("/")[2]) not in nomi]
    suoi = [re.split(r"[\\/]", str(d))[-1].lower() for d in letti]
    fuori += [f.replace("*", "") for f in coi_tipi if (n := re.split(r"[\\/]", str(f))[-1].lstrip("*").lower()) and not any(s.endswith(n) for s in suoi)]
    if (li := nella_cartella.da_guardare(chiesto)) and not re.match(r"(?:Immagini|Musica|Video)/", li) and not any(_piano(li.rpartition("/")[2]) in {_piano(x) for x in re.split(r"[\\/]", str(d))[:-1]} for d in letti):
        fuori.append("la cartella " + li)
    return fuori
