"""«È un PDF solo con le ricevute di tutti i bambini: me lo dividi in un PDF per ognuno, col suo nome? Qualcuna è di due pagine, non me le spezzare» (1/1/2027). Buste paga, fatture, pagelle, attestati: lo stesso lavoro.
L'AI divideva una persona per volta (otto chiamate), una volta aveva messo due persone nello stesso PDF, e poi rifaceva tutto da capo. Di chi e' ogni pagina sta scritto li': qui si legge, si mettono insieme le pagine che
continuano, e all'AI si da' la chiamata gia' pronta, una sola. Se di una pagina non si capisce di chi e', non si dice niente e decide l'AI.

Le carte di uno non devono finire nel PDF di un altro, e allora si tace, per tutto il PDF, se (ricontrollo del 1/1/2027: il riepilogo riservato della ditta finiva nell'ultima busta paga, e la divisione giusta dell'AI veniva fermata):
- una pagina non ha un nome, e non c'e' scritto che continua quella di prima («pagina 2 di 2» dopo «pagina 1 di 2»); o ne ha due. Se pero' parla di uno solo di quelli delle altre pagine («Ho visitato Ines Verdolini»: il certificato insieme al
  modulo) e' sua;
- due pagine con lo stesso nome hanno un altro codice fiscale, un'altra matricola, un'altra nascita, un altro indirizzo: sono due persone;
- ha detto «per ogni bambino» e il nome vicino a «Bambino» manca da qualche parte, o nel foglio c'e' solo chi paga; se non ha detto per chi, e due etichette dividono in due modi diversi."""
import json
import re

from .quale_riga import liscio

PAGINE, PERSONE, LETTERE = 400, 120, 400_000
_PAGINA = re.compile(r"(?m)^\[Pagina (\d{1,4})(?:, letta dall'immagine)?\][ \t]*$")
_TAGLIATO = re.compile(r"(?m)^\[Lette? le prime \d+")
_CHI = (r"persona|bambin\w|dipendent\w|client\w|soci[oa]?|alunn\w|student\w+|pazient\w|condomin\w|inquilin\w|famigli\w|lavorator\w|operai\w?|iscritt\w|partecipant\w|genitor\w|collaborator\w|atlet\w|invitat\w|ragazz\w|socia|associat\w|"
        r"intestatari\w?|nominativ\w|nome|person|child|customer|client|employee|student|member")
_CARTA = r"ricevut\w|fattur\w|busta|buste|pagell\w|attestat\w|certificat\w|cedolin\w|letter\w|document\w|scheda|schede|bollett\w+|receipt|invoice|payslip"
# di chi ha detto -> le etichette che parlano proprio di lui; e se potrebbe essere un altro a pagare (un genitore)
_DI_CHI = tuple((re.compile(rf"(?:{chi})"), frozenset(quali.split("|")), paga_un_altro) for chi, quali, paga_un_altro in (
    (r"bambin\w|alunn\w|student\w*|ragazz\w|atlet\w|child|pupil", "bambino|bambina|bambino/a|alunno|alunna|alunno/a|studente|studentessa|atleta|iscritto|partecipante|student", True),
    (r"pazient\w|assistit\w|patient", "paziente|assistito|assistita|patient", True),
    (r"dipendent\w|lavorator\w|operai\w?|collaborator\w|employee", "dipendente|lavoratore|lavoratrice|collaboratore|employee", False),
    (r"soci[oa]?|associat\w|iscritt\w|partecipant\w|member", "socio|socia|socio/a|iscritto|partecipante|member", False),
    (r"condomin\w|inquilin\w", "condomino|condomina|inquilino|conduttore", False),
    (r"client\w?|customer", "cliente|committente|client|customer", False), (r"intestatari\w?", "intestatario|intestataria|intestata a|intestato a", False)))
_PAGA = frozenset(("intestatario", "intestataria", "intestata a", "intestato a", "cliente", "committente", "destinatario", "beneficiario", "ricevuto da", "customer", "client", "bill to", "spett"))
_OGNI = r"\b(?:per|a|ad|by|for|ogni|ciascun\w*|singol\w|each|every) "
# «Per: Retta di gennaio», «A: Milano»: accanto a queste ci puo' essere di tutto, e vale solo quello che sembra un nome
_DEBOLI, _DI = ("per", "a", "to"), re.compile(r"[A-ZÀ-Ý]|(?:d[aeiu]|del|dell[aoe]|dei|degli|la|lo|van|von|e)$")
# quello che e' di una persona sola: il codice fiscale, la partita IVA, la matricola, la nascita, la classe, l'indirizzo
_SUOI = tuple(re.compile(c, re.I) for c in (
    r"\b(?=[a-z]{0,15}\d)([a-z]{6}[\dl-v]{2}[a-z][\dl-v]{2}[a-z][\dl-v]{3}[a-z])\b", r"\b(?:p(?:artita|\.)? ?iva|codice fiscale|c\. ?f\.)\W{0,12}(\d{11})\b",
    r"\b(?:matricola|matr\.|tessera|codice (?:cliente|dipendente|soci[oa]|alunn[oa]|paziente|assistit[oa]|utente))\s{0,3}(?:n(?:umero|\.|°|r\.?)?)?\s{0,3}[:.]?\s{0,20}([\w/-]{0,20}\d[\w/-]{0,20})",
    r"\b(?:nat[oa]\b[^\n\d]{0,60}|data di nascita\W{0,20})(\d{1,2}\W{1,2}\w{1,9}\W{1,2}\d{2,4})", r"\bclasse\s{0,3}:?\s{0,10}(\d\s?[a-z]?)\b", r"\b((?:via|viale|piazza|vicolo)\s[^\n,;:]{2,40}?,?\s(?:n\.\s?)?\d{1,4})\b"))
# «un PDF per ogni bambino», «dividilo per dipendente», «uno per ognuno», «separami le fatture»
_SERVE = re.compile(rf"\b(?:divid|divis|separ|spez|spac|estra|stac|smist|split)\w*\b(?:[^.?!\n]|\.(?=pdf\b)){{0,140}}?\b(?:per|a|di|by|per ogni|ogni|ciascun\w*) (?:ogni |ciascun\w* |singol\w )?(?:{_CHI}|{_CARTA}|ognun\w|ciascun\w)\b"
                    rf"|\b(?:un|uno|una|one|a)\b[^.?!\n]{{0,30}}\b(?:per|a|ad|for) (?:ogni|ciascun\w*|each|every) (?:{_CHI}|{_CARTA})\b|\b(?:un|uno|one) (?:pdf |file )?(?:per|a|for) (?:ognun\w|ciascun\w|testa|each)\b|\bun (?:pdf|file) (?:separat\w |a parte )?per (?:{_CHI})\b"
                    rf"|\b(?:{_CARTA}) (?:di|dei|degli|delle) (?:tutt\w )?(?:i |gli |le )?(?:{_CHI})\b[^.?!\n]{{0,80}}?\b(?:me|ce) (?:le|li) (?:separ|divid)\w*"
                    rf"|\b(?:divid|separ|split)\w* (?:\w+ ){{0,3}}(?:le|i|gli|the) (?:{_CARTA}|{_CHI})\b")
_A_PAGINE = re.compile(r"\b(?:per|a|in|ogni) (?:ogni )?(?:\d+ )?pagin\w\b(?! (?:intera|sola))|\buna pagina per (?:file|pdf)\b|\bper (?:ogni )?(?:mese|anno|reparto|capitolo|argomento|materia)\b")
_DA_QUELLE = re.compile(r"\b(?:divid|separ|stac)\w*\b[^.?!\n]{0,90}\b(?:da|dal|dai|dalle|dalla) (?:quell\w|altr\w)\b")   # «separa le fatture pagate da quelle da pagare»: due mucchi, non uno per ognuno
_PER_CARTA = re.compile(rf"\b(?:per|a) (?:ogni|ciascun\w*|singol\w) (?:{_CARTA})\b")
_ETICHETTE = ("cognome e nome", "nome e cognome", "nominativo", "intestatario", "intestataria", "intestata a", "intestato a", "dipendente", "lavoratore", "lavoratrice", "alunno", "alunna", "alunno/a", "studente", "studentessa", "bambino", "bambina", "bambino/a",
              "paziente", "assistito", "assistita", "socio", "socia", "socio/a", "iscritto", "partecipante", "condomino", "condomina", "inquilino", "conduttore", "cliente", "committente", "destinatario", "beneficiario", "collaboratore", "atleta", "nome", "per", "a",
              "ricevuta per", "ricevuto da", "si attesta che", "si certifica che", "employee", "customer", "client", "student", "patient", "member", "name", "bill to", "to")
_RIGA = re.compile(r"[ \t]{0,40}(?P<che>[^\W\d_][^:\n|]{0,24}?)\s{0,3}[:|]\s{0,40}(?P<chi>[^\n]{2,160})")
_SPETT = re.compile(r"(?i)[ \t]{0,40}(?:al |alla |all')?(?:sig(?:\.ra|\.na|nora|nor|\.)?|gent(?:\.mo|\.ma|ile|\.)?|egr(?:\.|egio)?|spett(?:\.le|abile|\.)?|dott(?:\.ssa|\.)?)\s{1,3}(?:sig(?:\.ra|nora|nor|\.)?\s{1,3})?(?P<chi>[A-ZÀ-Ý][^\n]{2,80})")
_QUANTE = re.compile(r"\b(?:pag(?:ina|\.)?|page|foglio)\s{0,3}(\d{1,3})\s{0,3}(?:di|/|su|of)\s{0,3}(\d{1,3})\b", re.I)


def _nome(t: str) -> str:
    """«Anna Conti        Matricola 12» -> «Anna Conti». "" se non e' il nome di qualcuno."""
    t = re.split(r"\s{2,}|\t|\s[-–—|]\s|[;(]|,\s|\s(?i:matricola|matr\.|classe|codice fiscale|c\.f\.|nat[oa] (?:il|a)\b)", t.strip())[0].strip(" .:,-")
    if not 3 <= len(t) <= 60 or len(t.split()) > 7 or re.search(r"\d|€|@|https?:", t) or not re.match(r"[A-ZÀ-Ý]", t) or not any(len(p) > 2 for p in t.split()) or re.match(r"(?i)(?:tutt[ie]|total[ei]|riepilogo|vari|nessuno)\b", t):
        return ""
    return " ".join(p.title() for p in t.split()) if t.isupper() else t


def _trovati(pagina: str) -> dict[str, list[str]]:
    """{etichetta: i nomi che ha accanto} di una pagina. Due nomi con la stessa etichetta: e' un riepilogo, non la carta di uno."""
    fuori: dict[str, list[str]] = {}
    for riga in pagina.splitlines()[:200]:
        riga, che, n = riga[:220], "", ""
        if m := _RIGA.match(riga):
            che, n = " ".join(liscio(m["che"]).split()), _nome(m["chi"])
        if che not in _ETICHETTE:
            che, n = "spett", _nome(m["chi"]) if (m := _SPETT.match(riga)) else ""
        if not n or che in _DEBOLI and (not all(map(_DI.match, n.split())) or che != "per" and " " not in n):
            continue
        if all(_chi(n) != _chi(x) for x in fuori.setdefault(che, [])):
            fuori[che].append(n)
    return fuori


_FIRMA = re.compile(r"\b(?:firm|president|segretar|dott|dr\b|medic|responsabil|preparat|redatt|compilat|uffici|incaricat|accompagn|delegat|tutor|genitor|madre|padre|mamma|papa|sostitu|per conto|prepared|accompanied|parent|allenat|maestr|istrutt|insegnant|amministrator|direttor|referent|signed|coach|teacher|manager)", re.I)   # chi firma tutte le carte puo' essere uno di loro
# «RIEPILOGO AZIENDALE… Stipendio piu' alto: Ines Verdolini»: parla di lei sola, e non e' sua (ricontrollo del 1/1/2027)
_DI_TUTTI = re.compile(r"\b(?:riepilog|riassunt|totali\b|prospett|elenc|statistic|graduatori|classific|riservat|summary|overview|report)\w*")
_PRIMA_DEL_NOME = frozenset(("sig signor signora signorina signorino gent gentile egr egregio spett dott dottor dottoressa il la lo che di a ad per da e con visitato visitata atleta alunno alunna bambino bambina paziente socio socia dipendente cliente nome cognome "
                             "nominativo sottoscritto sottoscritta minore ragazzo ragazza studente studentessa iscritto iscritta certificato certificata medico attesta attestato dichiara intestato intestata mr mrs ms dear").split())


def _e_lui(riga: str, come: re.Pattern) -> bool:
    """Quel nome, e non «Maria Ines Verdolini» o «Ines Verdolini Tarli»: un altro nome attaccato e' un'altra persona."""
    parole = re.findall(r"\w+", riga)
    lisce = [liscio(p) for p in parole]
    for m in come.finditer(" ".join(lisce)):
        i = " ".join(lisce)[:m.start()].count(" ")
        j = i + m[0].count(" ") + 1
        prima, dopo = parole[i - 1] if i else "", parole[j] if j < len(parole) else ""
        attaccato = re.search(r"(?i)" + r"\W+".join(map(re.escape, parole[max(0, i - 1):j + 1])), riga)
        tra = re.findall(r"\W+", attaccato[0]) if attaccato else []
        if prima[:1].isupper() and prima.isalpha() and liscio(prima) not in _PRIMA_DEL_NOME and tra and not tra[0].strip():
            return False
        if dopo[:1].isupper() and dopo.isalpha() and not dopo.isupper() and tra and not tra[-1].strip():
            return False
        if dopo.isupper() and dopo.isalpha() and len(dopo) > 2 and parole[i].isupper() and liscio(dopo) not in _PRIMA_DEL_NOME | {"nato", "nata", "residente", "matricola", "classe"} and tra and not tra[-1].strip():
            return False
    return True


def _titolo(pagina: str) -> str:
    """Di che carta si tratta: la prima riga, senza i numeri."""
    return " ".join(re.findall(r"[^\W\d_]+", liscio(next((r for r in pagina.splitlines() if r.strip()), ""))))[:60]


def _nominati(trovati: list[dict], pagine: list[str], quale_di: list, e: str) -> list[dict]:
    """Le pagine senza etichetta che parlano di uno solo di quelli trovati nelle altre. Il modulo di Ines e, dieci pagine dopo, il suo certificato (1/1/2027)."""
    nomi = {_chi(n): n for t in trovati for n in t.get(e, [])}
    if len(nomi) < 2 or any(len(k.split()) < 2 for k in nomi):
        return trovati
    come = {k: re.compile(rf"(?<!\w)(?:{re.escape(k)}|{re.escape(' '.join([*k.split()[1:], k.split()[0]]))}|{re.escape(' '.join([k.split()[-1], *k.split()[:-1]]))})(?!\w)") for k in nomi}
    fuori, quanti, titoli = [dict(t) for t in trovati], dict.fromkeys(nomi, 0), []
    for n, p in enumerate(pagine):
        if trovati[n].get(e) or _continua(quale_di, n):
            continue
        righe = [r for r in p.splitlines()[:200] if not _FIRMA.search(liscio(r))]
        testo = " ".join(map(_chi, righe))
        suoi = [k for k, c in come.items() if c.search(testo)]
        if len(suoi) != 1 or _DI_TUTTI.search(testo) or not all(_e_lui(r, come[suoi[0]]) for r in righe):
            return trovati
        titoli.append(_titolo(p))
        fuori[n][e] = [nomi[suoi[0]]]
        quanti[suoi[0]] += 1
    # A uno tre pagine e a un altro una: meglio guardarle. Uno che non ne ha (il certificato non l'ha portato) va bene solo se le altre sono tutte la stessa carta
    return fuori if len(set(quanti.values())) == 1 or max(quanti.values()) == 1 and len(titoli) > 1 and len(set(titoli)) == 1 else trovati


def _chi(nome: str) -> str:
    """Lo stesso nome scritto con altri accenti o segni: «Niccolò Bo'» e «NICCOLO' BO»."""
    return " ".join(re.findall(r"\w+", liscio(nome)))


def _continua(quale_di: list, n: int) -> bool:
    """La pagina n (da 0) dice «3 di 3», e quelle prima «1 di 3» e «2 di 3»."""
    k, di = quale_di[n] or (0, 0)
    return 1 < k <= n + 1 and all(quale_di[n - i] == (k - i, di) for i in range(1, k))


def _divise(trovati: list[dict], quale_di: list, e: str, per_carta: bool) -> list[tuple[str, list[int]]]:
    """Le pagine divise secondo un'etichetta. [] = di qualcuna non si capisce di chi e'."""
    fuori: list[tuple[str, list[int]]] = []
    ultimo: tuple[str, list[int]] = ("", [])
    for n, t in enumerate(trovati):
        nomi, segue = t.get(e, []), _continua(quale_di, n)
        lo_stesso = len(nomi) == 1 and _chi(nomi[0]) == _chi(ultimo[0])
        if len(nomi) > 1 or not nomi and not segue or segue and nomi and not lo_stesso:
            return []
        if segue:
            ultimo[1].append(n + 1)
            continue
        if per_carta and lo_stesso and not quale_di[n]:   # un'altra ricevuta, o la seconda pagina di quella? Non c'e' scritto
            return []
        if (gia := None if per_carta else next((g for g in fuori if _chi(g[0]) == _chi(nomi[0])), None)) is None:   # la stessa persona piu' avanti: il suo PDF e' uno
            fuori.append(gia := (nomi[0], []))
        gia[1].append(n + 1)
        ultimo = gia
    diversi = {_chi(c) for c, _nn in fuori}
    return fuori if 2 <= len(fuori) <= PERSONE and 2 <= len(diversi) == len({" ".join(sorted(c.split())) for c in diversi}) else []   # «Conti Anna» e «Anna Conti»: una o due?


def _due_persone(quali: list[tuple[str, list[int]]], pagine: list[str]) -> bool:
    """Lo stesso nome, e un altro codice fiscale: due «Anna Conti». Quello che c'e' in ogni pagina e' di chi le ha fatte, e non conta."""
    for come in _SUOI:
        ognuna = [{re.sub(r"\W+", "", liscio(x)) for x in come.findall(p[:20_000])} for p in pagine]
        di_tutti = set.intersection(*ognuna)
        for _c, nn in quali:
            suoi = [s for n in nn if (s := ognuna[n - 1] - di_tutti)]
            if any(not s & suoi[0] for s in suoi):
                return True
    return False


def _ha_detto_per(chiesto) -> tuple[frozenset, bool]:
    """(le etichette di chi ha detto, se potrebbe pagare un altro): «per ogni bambino», o «le ricevute dei bambini, uno per ognuno». Vuoto = non si sa."""
    piano = liscio(str(chiesto or "")[:4000])
    for davanti in (_OGNI, r"\b"):
        dette = [x[1:] for x in _DI_CHI if re.search(rf"{davanti}{x[0].pattern}\b", piano)]
        if dette:
            return dette[0] if len(dette) == 1 else (frozenset(), any(p for _q, p in dette))
    return frozenset(), False


def _in_un_altro_modo(quali: list[tuple[str, list[int]]], trovati: list[dict], e: str) -> bool:
    """Un'altra etichetta mette insieme quello che questa divide, o il contrario: il genitore e i suoi due bambini."""
    di = {n: k for k, (_c, nn) in enumerate(quali) for n in nn}
    for altra in {x for t in trovati for x in t} - {e}:
        coppie = {(di[n], _chi(t[altra][0])) for n, t in enumerate(trovati, 1) if len(t.get(altra, [])) == 1}
        nomi = {c for _k, c in coppie}
        if len(nomi) > 1 and len(coppie) > min(len(nomi), len({k for k, _c in coppie})):
            return True
    return False


def gruppi(testo, per_carta: bool = False, chiesto="") -> list[tuple[str, list[int]]]:
    """[(«Mattia Ferri», [3, 4]), …] nell'ordine delle pagine. [] = di qualche pagina non si sa di chi e'. per_carta: uno per ogni ricevuta, e chi ne ha due ha due file. chiesto: «per ogni bambino» conta il nome del bambino."""
    if not isinstance(testo, str) or len(testo) > LETTERE or _TAGLIATO.search(testo):
        return []
    pezzi = _PAGINA.split(testo)
    numeri, pagine = [int(n) for n in pezzi[1::2]], pezzi[2::2]
    if not 2 <= len(numeri) <= PAGINE or numeri != list(range(1, len(numeri) + 1)) or any(not p.strip() for p in pagine):
        return []
    trovati, quale_di = [_trovati(p) for p in pagine], [next(((int(m[1]), int(m[2])) for m in _QUANTE.finditer(p) if 1 <= int(m[1]) <= int(m[2])), None) for p in pagine]
    if any(q and q[1] >= len(pagine) for q in quale_di):   # «pagina 3 di 9» di tutto il PDF: non dice dove comincia una ricevuta
        quale_di = [None] * len(pagine)
    sue, paga_un_altro = _ha_detto_per(chiesto)
    ci_sono = [e for e in (*_ETICHETTE, "spett") if any(e in t for t in trovati)]
    proprie = [e for e in ci_sono if e in sue]
    for e in proprie or [x for x in ci_sono if not (paga_un_altro and x in _PAGA)]:
        if not (quali := _divise(trovati, quale_di, e, per_carta) or not per_carta and _divise(_nominati(trovati, pagine, quale_di, e), quale_di, e, per_carta)):
            continue
        solo = trovati if not proprie else [{k: v for k, v in t.items() if k in sue} for t in trovati]   # ha detto «per ogni bambino»: chi paga non conta
        return [] if _due_persone(quali, pagine) or _in_un_altro_modo(quali, solo, e) else quali
    return []


def serve(chiesto) -> bool:
    piano = liscio(str(chiesto or "")[:4000]).replace("’", "'")
    return bool(_SERVE.search(piano)) and not _A_PAGINE.search(piano) and not _DA_QUELLE.search(piano)


def _pagine(nn: list[int]) -> str:
    fuori, i = [], 0
    while i < len(nn):
        j = i
        while j + 1 < len(nn) and nn[j + 1] == nn[j] + 1:
            j += 1
        fuori.append(str(nn[i]) if i == j else f"{nn[i]}-{nn[j]}")
        i = j + 1
    return ", ".join(fuori)


def _chiamata(dove: str, quali) -> dict:
    nomi, visti = [], {}
    for chi, _nn in quali:
        visti[liscio(chi)] = quanti = visti.get(liscio(chi), 0) + 1
        nomi.append(chi if quanti == 1 else f"{chi} {quanti}")
    return {"azione": "dividi", "file": [dove], "in": "la cartella che ha chiesto", "pagine": "; ".join(_pagine(nn) for _c, nn in quali), "nomi": nomi}


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    """Di chi sono le pagine, con la chiamata da fare. "" = non ha chiesto questo, o non si capisce."""
    if not stato.get("sul_pc") or not serve(chiesto):
        return ""
    fuori, per_carta = "", bool(_PER_CARTA.search(liscio(str(chiesto or "")[:4000])))
    for dove, testo in list(testi.items())[:6]:
        if not str(dove).lower().endswith(".pdf") or not (quali := gruppi(testo, per_carta, chiesto)):
            continue
        stato.setdefault("pdf_per_ognuno", {})[str(dove)] = quali
        lunghi = [f"{chi} (pagine {_pagine(nn)})" for chi, nn in quali if len(nn) > 1]
        fuori += (f"\n(Dall'app, non dall'utente: di chi e' ogni pagina di «{dove}», letto pagina per pagina: " + "; ".join(f"{_pagine(nn)} {chi}" for chi, nn in quali) + f". Sono {len(quali)}" + (f", e con piu' pagine: {', '.join(lunghi[:12])}" if lunghi else "")
                  + f". I PDF si fanno tutti con UNA chiamata sola: pc_file_cambia {json.dumps(_chiamata(str(dove), quali), ensure_ascii=False)}. In «in» metti la cartella che ha chiesto l'utente; i nomi cambiali solo se li vuole scritti in un altro modo. Nessuna pagina resta fuori.)")
    return fuori


def _dette(a: dict) -> list[set[int]]:
    fuori = []
    for pezzo in str(a.get("pagine") or "").split(";")[:PERSONE * 2]:
        nn: set[int] = set()
        for m in re.finditer(r"(\d{1,4})(?:\s?[-–]\s?(\d{1,4}))?", pezzo[:200]):
            da, fino = int(m[1]), int(m[2] or m[1])
            if 0 <= fino - da <= PAGINE:
                nn |= set(range(da, fino + 1))
        if nn:
            fuori.append(nn)
    return fuori


def fermo(stato: dict, azione: str, a: dict) -> str:
    """Due persone nello stesso PDF, una ricevuta spezzata, o i file senza il nome: una volta sola si ferma, con la chiamata giusta. "" = va bene."""
    if azione != "dividi" or a.get("togli") or a.get("gira") or not (sanno := stato.get("pdf_per_ognuno")) or stato.get("pdf_per_ognuno_detto"):
        return ""
    solo = lambda p: re.split(r"[\\/]", str(p))[-1].strip("* ").lower()   # noqa: E731
    file = a.get("file") if isinstance(a.get("file"), list) else [a.get("file")]
    dove = next((d for d in sanno if len(file) == 1 and solo(d).endswith(solo(file[0]))), "")
    if not dove:
        return ""
    giusti = [set(nn) for _c, nn in sanno[dove]]
    dette = _dette(a)
    if dette and a.get("nomi") and all(g in giusti for g in dette):
        return ""
    stato["pdf_per_ognuno_detto"] = True
    male = next((g for g in dette if g not in giusti), None)
    di_chi = [chi for chi, nn in sanno[dove] if male and male & set(nn)]
    perche = (f"le pagine {_pagine(sorted(male))} non sono di una persona sola e intera ({', '.join(di_chi[:4])})" if di_chi else "cosi' ogni pagina diventa un file, e chi ne ha due resta spezzato" if not dette else "senza «nomi» i file non si chiamano come le persone")
    giusta = {**_chiamata(dove, sanno[dove]), **({"in": a["in"]} if a.get("in") else {})}
    return f"NON CREATO ANCORA: {perche}. Fai tutto con una chiamata sola: pc_file_cambia {json.dumps(giusta, ensure_ascii=False)}. Se l'utente vuole davvero un'altra divisione, rimanda la stessa chiamata."


