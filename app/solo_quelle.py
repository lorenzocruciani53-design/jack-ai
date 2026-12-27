"""«Le fatture in Fatture, ma solo quelle del 2025»: quello che si precisa dopo aver detto la cartella (27/12/2026).

Gli spostamenti sicuri li fa subito l'app (divisa_dall_app.py). Di una regola quindi non basta capire che cosa va dove: bisogna sapere se vale per tutte. «Le foto in Foto, però non quelle di Anna», «i contratti in Contratti
(solo quelli firmati)», «le fatture in Fatture, quelle pagate in Pagate», «le foto in Foto, quelle sfocate buttale»: contava solo la prima meta', e l'app le avrebbe spostate tutte da sola.
- dopo():  che cosa cambia per quella regola: le parole che in piu' devono esserci nel nome («2025», «firmati»), o che quali siano da fuori non si vede («incerta»);
- di_che(): «le foto di Anna in Anna, quelle di Luca in Luca»: quelle sono foto anche loro, e «luca pagella.pdf» no.
Una regola incerta resta com'era, ma l'app non la fa da sola: decide l'AI, come prima. Quello che si dice di lasciare dov'e' («quelle di Anna non toccarle») lo sa da_lasciare.py. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import re

from . import in_ordine

_LEGA = r"(?:(?:e|ed|ma|per[òo]|anzi|and|but|aber|mais|mas)\s{1,3})?"
_SOLO = r"(?:solo|soltanto|solamente|unicamente|esclusivamente|only|just|nur|seulement|uniquement|s[óo]lo|s[óo]|somente|apenas)"
_SE = r"(?:(?:solo|soltanto|solamente|only|just|nur|seulement|s[óo]lo|s[óo]|somente)\s{1,3}(?:se|quando|if|when|wenn|si|cuando)|purch[ée]|a patto|a condizione|sempre che|a meno che|se\s{1,3}(?:sono|hanno|non (?:sono|hanno))|provided|as long as|unless|sofern|falls|siempre que|desde que)"
_QUELLE = r"(?:quell[ei]|those|the ones|diejenigen|ceux|celles|las que|los que|os que|as que|aquell[oa]s|aquel[ea]s)"
_NON = rf"(?:non|not|nicht|pas|no|n[ãa]o)\s{{1,3}}(?:tutt[ei]\s{{1,3}})?(?:(?=(?:{_QUELLE}|i|le|gli|the|any|die|les|los|las|os|as)\s{{1,3}}(?!\w{{2,}}[aei]r(?:e|l[aeio])(?!\w))[^\W\d_]{{2,}})|(?=l['’]\w{{4,}}))"   # «ma non le bollette», non «ma non le rinominare»
_POI = re.compile(rf"(?i)^\W{{0,3}}{_LEGA}(?:(?P<se>{_SE})(?!\w)|(?P<solo>{_SOLO})(?!\w)|(?P<non>{_NON})|(?P<quelle>(?:tutt[ei]\s{{1,3}})?{_QUELLE})(?!\w))")
_UN_VERBO = re.compile(rf"(?i)^\W{{0,3}}{_LEGA}non\s{{1,3}}(?:le|li|gli|les|l['’])\s{{0,3}}(?:ho|hai|ha|trov|so(?!\w)|ved|dev|vogl|vorr|pos|serv|far|facc|usi|guard)")   # «ma non le ho ancora viste»
# «…i PDF in Carte»: comincia un'altra cosa, e di questa non si parla piu'
_UN_ALTRA = re.compile(rf"(?i)^\s{{0,3}}{_LEGA}(?:(?:mentre|invece|poi|while)\s{{1,3}})?(?:(?:il|lo|la|i|gli|le|tutt[oaie]|the|all|die|der|das|les|los|las|os|as|ogni)\s|l['’])")
_PEZZI = re.compile(r"[,:()]|[.;!?\n]+(?=\s|$)|\s(?=(?:ma|per[òo]|but|aber|mais|mas)\s{1,3}(?:solo|soltanto|solamente|only|nur|seulement|non|not|nicht|pas|quell|those|se\s|if\s))")   # non «quelli che iniziano per URGENTE vanno però tutti in Urgenti»
_COSE_DI = re.compile(r"(?i)\b(?:cose|file|files|roba|document\w{1,2}|dokumente|materiale|quell[ei]|things|stuff|ones|those|dateien|sachen|fichiers|choses|archivos|cosas|arquivos|coisas)\s{1,3}(?:(?:di|del|dell\w|dei|degli|delle|su|sul\w{0,2}|per|con|da|of|from|for|about|von|vom|f[üu]r|de|du|des|do|dos|das)\s|(?:d|dell|sull)['’])")
_DI_CHI = re.compile(r"(?i)(?<!\w)(?:mi[oae]|miei|tu[oae]|tuoi|su[oae]|suoi|nostr[oaie]|vostr[oaie]|loro|mine|ours|theirs|his|hers)(?!\w)")


def _di_tutte(che: str, regola: dict) -> bool:
    """«Le fatture in Fatture»: tutte. «Le fatture di Bellini in Bellini, quelle di Orsini in Orsini»: no, e le seconde non sono una parte delle prime."""
    if regola["tutto"] or regola["resto"] or regola["stringe"] or regola.get("solo_di") or _COSE_DI.search(che):
        return False
    if regola.get("insieme"):
        return all(len(v["parole"]) + bool(v["tipo"]) == 1 and not v["forse"] for v in regola["insieme"])
    if regola["tipo"]:
        return not regola["parole"]
    from . import cose_insieme
    c = cose_insieme._cosa(re.split(r"[;:!?\n]|\.(?=\s|$)", che)[-1])
    return bool(c["parole"]) and c["inizio"] not in ("quelle", "di") and [in_ordine._radice(c["parole"][0])] == regola["parole"]


# «Quelle di Luca» e «le foto»: sono d'accordo. «Le foto in Foto, quelli di Luca in Luca» parla dei file
_COMINCIA_QUELLE = re.compile(rf"(?i)^\W{{0,3}}{_LEGA}(?:(?:mentre|invece|poi|while|metti|mettimi|sposta)\s{{1,3}}){{0,2}}(?:tutt[ei]\s{{1,3}})?(?P<q>{_QUELLE})(?!\w)")


def la_testa(che: str) -> dict | None:
    """«Le foto di Anna» -> le foto. «I file di Marta», «quelle di Luca»: None."""
    from . import cose_insieme
    if _COSE_DI.search(che) or _COMINCIA_QUELLE.match(che):
        return None
    che = re.split(r"[;:!?\n]|\.(?=\s|$)", che.strip(" ,:"))[-1].split(",")[0]
    che = next((x for x in (in_ordine._PREAMBOLO.sub(" ", che), in_ordine._IL_VERBO.sub(" ", che)) if in_ordine._parole(x)), che)   # «metti le foto», «le foto mettile»
    c = cose_insieme._cosa(che)
    if not c["parole"] or c["inizio"] != "le":
        return None
    parola, articolo = c["parole"][0], re.search(rf"(?i)(?<!\w)(\w+['’]?)\s{{0,3}}{re.escape(c['parole'][0])}", che)
    genere = {"le": "e", "i": "i", "gli": "i"}.get(articolo[1].lower() if articolo else "", "")
    return {"tipo": in_ordine._tipo([parola]), "parola": "" if in_ordine._di_un_tipo(parola) else in_ordine._radice(parola), "genere": genere}


def di_che(che: str, prima: str, testa: dict | None, regola: dict) -> dict:
    """Per una regola che comincia con «quelle»: di che cosa parla. prima: quello che c'e' prima, nella stessa frase («dividi le foto: quelle di Anna in Anna»). {} = non si sa, e resta com'e'."""
    if not (m := _COMINCIA_QUELLE.match(che)) or any(map(_UN_ALTRA.match, che.split(",")[1:])) or regola["tutto"] or regola["resto"] or regola["tipo"] or regola.get("insieme"):
        return {}
    vicino = re.split(r"[.;!?\n]+(?=\s|$)", prima)[-1].rstrip(" :,")
    testa = (la_testa(vicino) if vicino else None) or testa
    if not testa or testa["genere"] and re.match(r"(?i)quell[ei]", m["q"].split()[-1]) and m["q"].lower()[-1] != testa["genere"]:
        return {}
    if (numeri := in_ordine._numeri_detti(che)) and not in_ordine._parole(che):   # «le foto del 2023 in Vecchie e quelle del 2024 in Nuove»: le foto del 2024, e non quelle con scritto «nuove»
        return {"di_che": testa, "tipo": testa["tipo"], "parole": [testa["parola"]] if testa["parola"] else [], "stringe": [*numeri, *([in_ordine._MAI] if in_ordine._non_si_vede(che) else [])]}
    return {"di_che": testa, **({"come": testa["tipo"]} if testa["tipo"] else {"stringe": [testa["parola"]]} if testa["parola"] not in regola["parole"] else {})}


def _lasciate(pezzo: str) -> bool:
    """«Quelle di Anna non toccarle», «ma non quelle di Anna»: chi sa quali lasciare le ha gia' capite."""
    from . import da_lasciare
    return bool(da_lasciare._NO.search(pezzo) and (da_lasciare._cose(pezzo) or in_ordine._non_toccare(pezzo) or in_ordine._fermi_per_tipo(pezzo)))


def dopo(coda: str, segue: str, che: str, regola: dict) -> dict:
    """{"incerta": True} o {"stringe": [...]}: quello che va aggiunto alla regola. coda: da dopo il nome della cartella fino alla prossima, che si chiama «segue». {} = niente."""
    from . import passa_davanti   # solo qui: si appoggia a in_ordine, come questo
    pezzi, da, coda = [], 0, coda[:260]
    for m in [*_PEZZI.finditer(coda)][:12]:
        pezzi.append((coda[da:m.start()], m[0]))
        da = m.end()
    pezzi.append((coda[da:], ""))
    for i, (pezzo, _fine) in enumerate(pezzi):
        nuova_frase, m = i and pezzi[i - 1][1][0] in ".;!?\n", _POI.match(pezzo)
        if not m or m["se"] and nuova_frase or _UN_VERBO.match(pezzo):
            if re.search(r"\w", pezzo) and (nuova_frase or _UN_ALTRA.match(pezzo)):
                return {}
            continue
        if _lasciate(pezzo):
            continue
        resto, ultima = re.sub(rf"(?i)^\s{{0,3}}(?:tutt[ei]\s{{1,3}})?{_QUELLE}(?!\w)", "", pezzo[m.end():]), bool(segue) and i == len(pezzi) - 1
        sue, numeri = in_ordine._parole(resto), in_ordine._numeri_detti(resto)
        oscura = bool(m["se"] or m["non"] or in_ordine._non_si_vede(resto) or _DI_CHI.search(resto))
        if not (oscura or sue or numeri):   # «…le ho finite, quelle in Finite»
            continue
        if m["quelle"] and ultima:   # «…quelle pagate in Pagate»: sono una parte di queste? «I PDF in Carte, quelli di Word in Testi»: no. «Quelli con bozza nel nome»: si vede
            tipo = in_ordine._tipo(sue)
            return {"incerta": True, "per": segue} if not passa_davanti.col_nome(pezzo) and _di_tutte(che, regola) and not (tipo and regola["tipo"] and not tipo & regola["tipo"]) else {}
        if m["solo"] and ultima and not re.match(rf"(?i)\s{{0,3}}{_QUELLE}(?!\w)", pezzo[m.end():]):   # «le foto in Foto, solo i PDF in Carte»
            return {}
        parole = [r for p in sue if not in_ordine._di_un_tipo(p) and (r := in_ordine._radice(p)) not in regola["parole"]] + numeri
        return {"stringe": list(dict.fromkeys(parole))} if m["solo"] and parole and not oscura and not regola.get("insieme") else {"incerta": True}
    return {}
