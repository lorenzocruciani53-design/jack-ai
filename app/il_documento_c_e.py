"""«Mi devi riempire il modulo della piscina è nei documenti si chiama delega ritiro è un word» (1/1/2027): detto a voce, senza virgole e senza «.docx». Jack non l'ha mai cercato, e ne ha fatto uno nuovo tutto suo.
Qui il nome si prende da quello che ha detto, e il documento si legge prima di cominciare; e se la richiesta e' di riempire una cosa che c'e' gia', una nuova non si crea al posto di quella senza averla cercata."""
import json
import re

from . import da_un_file, estranei
from .quale_riga import liscio

QUANTO = 4000
_TIPO = r"(?:word|excel|pdf|file|foglio|modulo|documento|testo|tabella|lista|elenco|scheda|delega|contratto|lettera|verbale|registro|modello|calc|csv)"
# «si chiama delega ritiro», «chiamato delega ritiro», «col nome delega ritiro»: il nome finisce alla prima parola che non puo' starci.
_SI_CHIAMA = re.compile(rf"(?i)\b(?:si chiama|chiamat[oa]|(?:col|con il) nome(?: di)?|di nome|dal titolo|intitolat[oa]|(?P<il>(?:il|nel|dal|sul|del) (?:mio )?(?:file|foglio|word|excel|pdf)(?: (?:di )?(?:excel|word|pdf|testo))?))\s{{1,3}}(?:tipo\s|proprio\s)?[«\"“']?(?=(?P<nome>[^\W_][\w'’-]*(?:\s[\w'’-]+){{0,7}}))")
# «L'elenco delle classi è elenco classi, nei Documenti», «l'orario è orario corsi, un Excel nei Documenti» (1/1/2027)
_E_QUELLO = re.compile(r"(?i)\b(?:elenco|lista|foglio|file|modulo|documento|orario|registro|programma|listino|tabella|contratto|modello|calendario|rubrica|inventario)\b[^.;:,?!\n]{0,40}?,?\s(?:è|e')\s{1,2}[«\"“']?(?=(?P<nome>[^\W_][\w'’-]*(?:\s[\w'’-]+){0,7}))")
_POI_DOVE = re.compile(rf"(?i)[»\"”']?\s{{0,2}},\s{{1,2}}(?:(?:(?:è|e'|ed è)\s)?un[ao']?\s?{_TIPO}\b|(?:è|sta|si trova)?\s?(?:nei|nella|sul|sulla)\s(?:miei\s|mio\s)?(?:documenti|download|scaricati|desktop|scrivania)\b)")
_FINISCE = frozenset("è e é sta stanno che allora io tu lui lei noi nei nel nella nelle negli sul sulla sui sulle in ma ed o oppure devi dovresti puoi me mi ti ci si lo la li le il gli un una uno poi adesso ora ecco senti scusa ok okay va vorrei voglio serve così cosi perché perche quando dove come quello quella c'è ce ho hai ha "
                      "abbiamo metti aggiungi togli scrivi leggi guarda apri fammi dimmi riempi compila sono era is in on and it that which please".split())
_ANCHE_IN_MEZZO = frozenset("e di del della dei delle degli da al alla per con a il la le i lo gli in su un una".split())   # «turni di gennaio», «spese della casa»: in mezzo al nome si'
_IL_TIPO = re.compile(rf"(?i)\b{_TIPO}\b")
_GENERICO = frozenset("word excel pdf file foglio modulo documento testo calc csv".split())
_CARTELLA = re.compile(r"(?i)\bcartell\w+\b")
_LO_FA_ADESSO = re.compile(r"(?i)\b(?:fa(?:mmi|mmelo|mmene|i|re)|crea\w*|prepar\w+|scriv\w+|gener\w+|salva\w*|met(?:ti|tilo|tila|timelo|timela)|rinomin\w*|nuov[oa]|esport\w+|make|create|save)\b(?:\s[\w'’]+){0,8}\s*$")


_E_UN = re.compile(rf"(?i)\W{{0,3}}(?:(?:è|e'|ed è) )?(?:un|una|il|la) {_TIPO}\b")
_NON_E_UN_NOME = re.compile(r"(?i)(?:d[iae]l?|dell\w|dei|degli|dall\w|col|coi|con|per|più|piu|meno|nuov[oa]|vecchi[oa]|ultim[oa]|prim[oa]|second[oa]|stess[oa]|giust[oa]|grand\w+|piccol\w|intero|originale|allegat[oa]|vuot[oa]|finale|aperto|corretto|sbagliato|qui|lì|li|che|sopra|sotto|non|new|old|last|same)\b")
# Solo verbi interi: «aprile», «portale» e «Daniela» finiscono uguale, e sono nomi (1/1/2027)
_UN_ORDINE = re.compile(r"(?i)(?:metti|salva|manda|stampa|crea|scrivi|invia|prepara|lascia|sposta|copia|chiama|tieni|converti|rinomina|traduci|correggi|sistema|compila|trova|cerca|leggi)(?:(?:me|ce|te|se|glie)?l[oaie]|mi|ci|gli)\b"
                         r"|(?:fa|da|di)(?:(?:mme|cce|glie)l[oaie]|mmi)\b|(?:porta|apri)(?:(?:me|ce|glie)l[oaie]|l[oai]|mi)\b")   # «Il PDF mettimelo sul desktop»: si cercava «Desktop/mettimelo» (1/1/2027)
_SALVA_LI = re.compile(r"(?i)\b(?:crea\w*|salva\w*|esport\w+|rinomin\w*|chiam\w+|create|save)\b(?:\s[\w'’]+){0,6}\s*$")   # «nel file spese casa»: c'e' gia', anche dopo «metti»


def _nome(detto: str) -> str:
    parole, fuori = detto.split(), []
    for i, p in enumerate(parole):
        piano = p.lower().strip("'’-")
        dopo = parole[i + 1].lower() if i + 1 < len(parole) else ""
        if piano in _FINISCE and not (fuori and piano in _ANCHE_IN_MEZZO and dopo and dopo not in _FINISCE and dopo not in _GENERICO and not re.fullmatch(r"(?:miei|mio|mia|documenti|desktop|scrivania|download)", dopo)) or piano in _GENERICO:
            break
        if len(fuori) == 6:
            return ""
        fuori.append(p.strip("'’"))
    while fuori and fuori[-1].lower() in _ANCHE_IN_MEZZO | _FINISCE:
        fuori.pop()
    return " ".join(fuori)


# «Il contratto è scaduto ieri, nei Documenti c'è quello nuovo»: com'e', non come si chiama
_COM_E = re.compile(r"(?i)(?:quasi|tutt[oa]|molto|troppo|gi[aà]|ancora|sempre|ormai|pien[oa]|pront[oa]|sbagliat\w|giust[oa]|brutt\w|bell\w|lung\w|cort\w|urgent\w|important\w|rimast\w|scritt\w|fatt[oa]|mess[oa]|pers[oa]|rott[oa]|chius[oa]|apert[oa]|res[oa]|spars[oa]|divis[oa]|"
                    r"(?!(?:certificat|attestat|mandat|risultat|comunicat|candidat|elaborat|invitat|iscritt|tracciat|privat|avvocat)[oaie]\b)\w{2,14}(?:at|ut|it)[oa])\b")
_C_E_UN_ALTRO = re.compile(r"(?i)\bc['’]\s?[eè] (?:quell|un['’ ]?altr|una altr|anche|solo|il nuov|la nuov|ancora)|\bci sono (?:quell|gli altr|le altr|anche)|\btrovi quell")


def nominato(chiesto) -> list[str]:
    """[«Documenti/delega ritiro»]: il documento che ha detto per nome, e dove sta. Uno solo, e solo se e' chiaro che c'e' gia'. Senza il posto, o se e' quello che deve ancora fare, []."""
    if not isinstance(chiesto, str):
        return []
    c = chiesto[:QUANTO]
    fuori = []
    for m in _E_QUELLO.finditer(c):
        nome = _nome(m["nome"])
        fine = m.start("nome") + len(nome)
        dopo = re.split(r"[.!?;\n]", c[fine:fine + 90])[0]
        if len(nome) > 2 and not re.search(r"\.\w{2,5}$", nome) and not _NON_E_UN_NOME.match(nome) and not _COM_E.match(nome) and (m_li := _POI_DOVE.match(dopo)) and not _C_E_UN_ALTRO.match(dopo[m_li.end():].strip()) and (" " in nome or re.search(r"(?i)\bun", m_li[0])):   # «il file è rovinato, nei Documenti…» no
            posti = list(dict.fromkeys(n for n, come in da_un_file.lavoro_pc._CARTELLE if re.search(rf"\b(?:{come})\b", dopo, re.I)))
            if len(posti) == 1:
                fuori.append(f"{posti[0]}/{nome}")
    for m in _SI_CHIAMA.finditer(c):
        prima = re.split(r"[.!?;\n]", c[max(0, m.start() - 110):m.start()])[-1]
        nome = _nome(m["nome"])
        fine = m.start("nome") + len(nome)
        dopo = re.split(r"[.!?;\n]", c[fine:fine + 90])[0]
        if not nome or len(nome) < 3 or re.search(r"\.\w{2,5}$", nome) or re.match(r"\.\w{2,5}\b", c[m.start("nome") + len(nome):]):   # «turni.xlsx» lo sa gia' da_un_file
            continue
        if m["il"] and (_NON_E_UN_NOME.match(nome) or _UN_ORDINE.match(nome)):   # «il file delle spese», «il file più grande»: non e' detto che si chiami cosi'
            continue
        cartelle, tipi = [x.start() for x in _CARTELLA.finditer(prima)], [x.start() for x in _IL_TIPO.finditer(prima)]
        if not (m["il"] or tipi or _E_UN.match(dopo)) or cartelle and (not tipi or cartelle[-1] > tipi[-1]) or (_SALVA_LI if m["il"] else _LO_FA_ADESSO).search(prima):
            continue
        detto_qui = f"{prima} {dopo}"
        posti = list(dict.fromkeys(n for n, come in da_un_file.lavoro_pc._CARTELLE if re.search(rf"\b(?:{come})\b", detto_qui, re.I)))
        if len(posti) == 1:
            fuori.append(f"{posti[0]}/{nome}")
    return list(dict.fromkeys(fuori))[:2]


# ---- «riempimi il modulo», e ne fa uno nuovo
_DA_RIEMPIRE = re.compile(r"\b(?:riempi\w*|compil(?:a|ami|amelo|are|amela)|complet(?:a|ami|are)|fill (?:in|out)|fill)\b(?: \w+){0,3}? (?:il|la|lo|l'|i|le|quest[oa]|quell?[oa]?|the|this) ?(?:mi[oa] )?(?:modul|sched|deleg|model+[oi]|domand|dichiaraz|contrat+|document|questionar|form\b|certificat|registr)\w*")
_NE_VUOLE_UNO_NUOVO = re.compile(r"\b(?:fam+i|fai|crea\w*|prepara\w*|inventa\w*|scriv\w+) (?:\w+ ){0,2}?(?:un|una|uno) (?:nuov[oa] )?(?:modul|sched|deleg|model+|domand|dichiaraz|document)")


_LO_VUOLE_IN = re.compile(r"\b(?:in|come|as|into) (?:un |una |a |an )?(?:nuovo )?(?:file |documento |foglio )?(?:word|excel|pdf|docx|xlsx)\b")
_CE_GIA = re.compile(r"\b(?:si chiama|chiamat\w|che (?:ho|abbiamo|mi hanno|mi ha|trovi|c'e|sta|e)|(?:e|sta|ce l'ho|trovi) (?:ne[il]|su[li]|sulla)|(?:ne[il]|su[li]|sulla) (?:mi[oe]i? )?(?:document\w+|download|scaricati|desktop|scrivania)|allegat\w|scaricat\w|vuot\w)\b")


def fermo(stato: dict, azione: str, a: dict) -> str:
    """Il modulo da riempire c'e' gia', e lui ne scrive un altro senza aver letto niente. Una volta sola. "" = va bene."""
    if azione not in ("scrivi", "crea_file", "nuovo") or stato.get("modulo_detto") or stato.get("con_foto") or stato.get("con_allegati") or any(stato.get(k) for k in ("documenti_letti", "fogli_visti")) or not stato.get("sul_pc"):
        return ""
    chiesto = liscio(str(estranei.intera(stato) or "")[:QUANTO]).replace("’", "'")
    if not _DA_RIEMPIRE.search(chiesto) or _NE_VUOLE_UNO_NUOVO.search(chiesto):
        return ""
    if _LO_VUOLE_IN.search(chiesto) and not _CE_GIA.search(chiesto) and not nominato(estranei.intera(stato)):
        return ""   # «compila la domanda di ferie dal 3 al 10 agosto, scrivila in un file word»: la fa Jack
    stato["modulo_detto"] = True
    li = nominato(estranei.intera(stato))
    come = {"azione": "leggi", "file": li} if li else {"azione": "elenca", "cartella": "Documenti"}
    return (f"NON CREATO ANCORA: l'utente vuole riempire un modulo che ha gia', e non l'hai ancora letto. Guardalo adesso con pc_file_leggi {json.dumps(come, ensure_ascii=False)}, e riempi quello: le parole e l'aspetto restano i suoi. "
            "Se hai cercato e non c'e', dillo all'utente; se invece ne vuole proprio uno nuovo, rimanda questa stessa chiamata.")
