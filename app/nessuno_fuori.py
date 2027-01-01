"""Finito il lavoro, manca qualcuno? (26/12/2026)

Provando Jack con un'AI vera: otto moduli d'iscrizione letti, «aggiungi quelle persone al foglio, e chi non ha il telefono segnamelo in un elenco a parte, chiamalo «da richiamare»». Nel foglio tre persone, la quarta
dimenticata; l'elenco mai scritto; e la risposta: «Tutte elaborate, chi mancava e' stato segnalato nell'elenco. Non manca nulla».

Prima che risponda, con le cose scritte davvero (gli strumenti riusciti, non quello che racconta):
- ognuno dei documenti letti e' finito da qualche parte: nel foglio, in un altro documento, o nominato nella risposta;
- il documento a cui l'utente ha dato un nome c'e';
- se ha chiesto due documenti, sono due.
Se non si puo' sapere si sta zitti.
"""
from __future__ import annotations

import difflib
import itertools
import json
import re

from . import dentro_i_documenti, lavoro_pc, nella_cartella, pronti_fogli, ragionamento
from .quale_riga import liscio

_I = re.IGNORECASE
_SCRIVONO = ("pc_file_cambia", "pc_foglio", "crea_file", "crea_presentazione", "pc_scrivi_testo", "pc_compila", "pc_passi", "pc_ognuno", "pc_browser_scrivi", "pc_browser_incolla", "scrivi_file", "modifica_file")
_MASSIMO, _LUNGO = 60, 60_000

# ---- che cosa ha scritto davvero


def _righe_di(a: dict) -> list[list[str]]:
    """Le righe di un foglio, una per una (nel testo di _tutto ogni casella sta per conto suo): servono a gia_nel_foglio."""
    fogli = a.get("fogli") if isinstance(a.get("fogli"), list) else []
    fonti = [f.get("righe") for f in fogli if isinstance(f, dict)] + [a.get("tabella"), a.get("righe")]
    righe = [list(r.values()) if isinstance(r, dict) else r for t in fonti if isinstance(t, list) for r in t if isinstance(r, (list, dict))]
    return [["" if c is None else str(c)[:200] for c in r[:40]] for r in righe[:400]]


def segna(stato: dict, nome: str, argomenti, risultato) -> None:
    """Ogni cosa scritta con uno strumento, e riuscita. Resta per tutta la richiesta, anche da una tappa all'altra."""
    if nome not in _SCRIVONO or not isinstance(argomenti, dict) or not isinstance(risultato, str) or ragionamento.fallito(nome, risultato) or argomenti.get("prova"):
        return
    che = str(argomenti.get("azione") or argomenti.get("che") or "")
    if nome == "pc_file_cambia" and che not in ("scrivi", "cambia_testo", "copia", "rinomina", "traduci", "correggi", "riscrivi", "unisci"):
        return
    nuovo = nome in ("crea_file", "crea_presentazione") or nome == "pc_file_cambia" and che == "scrivi" and not _si(argomenti.get("in_fondo"))
    file = argomenti.get("titolo") or argomenti.get("file") or argomenti.get("percorso") or ""
    if nome == "pc_foglio" and isinstance(argomenti.get("righe"), list):
        if not (dentro := _mai_entrate(stato, argomenti["righe"], risultato, str(file[0] if isinstance(file, list) and file else file))):
            return
        argomenti = {**argomenti, "righe": dentro}
    elif stato.get("mai_entrate") and (messo := liscio(_tutto(argomenti))):   # scritte in un altro modo
        for chi in [c for c in stato["mai_entrate"] if c in messo]:
            stato["mai_entrate"].pop(chi)
    fatti = stato.setdefault("scritti_davvero", [])
    fatti.append({"testo": _tutto(argomenti)[:_LUNGO], "detto": " ".join(risultato.split())[:900], "file": liscio(_corto(file[0] if isinstance(file, list) and file else file)), "nuovo": nuovo, "righe": _righe_di(argomenti)})
    del fatti[:-_MASSIMO]


def _somiglia(a: dict, b, chi_a: str, chi_b: str) -> bool:
    """La stessa riga, detta la seconda volta col nome giusto: «Rosi Mario» e poi «Rossi Mario», o «riga 7»."""
    altri = lambda r: {liscio(str(v)) for v in list(r.values() if isinstance(r, dict) else r if isinstance(r, list) else ())[1:] if len(str(v if v is not None else "").strip()) > 1}  # noqa: E731
    return bool(altri(a) & altri(b)) or bool(chi_a and chi_b) and difflib.SequenceMatcher(None, chi_a, chi_b, autojunk=False).ratio() > 0.8


def _mai_entrate(stato: dict, righe: list, risultato: str, file: str) -> list:
    """Un foglio: le righe che il PC non ha trovato non sono scritte, anche se la chiamata e' riuscita. Ritorna quelle scritte; le altre restano da parte finche' non entrano."""
    mai, aperte, chi_e = pronti_fogli.mai_scritte(risultato), stato.setdefault("mai_entrate", {}), pronti_fogli.di_chi
    apposta = {pronti_fogli._breve(n) for n in stato.get("lasciati_fuori") or {}}   # senza un dato: l'ha detto lui di non metterle
    dentro = [r for r in righe if chi_e(r) not in mai and chi_e(r) not in apposta]
    for r in dentro:
        for chi in [c for c, x in aperte.items() if c == chi_e(r) or _somiglia(x["riga"], r, c, chi_e(r))]:
            aperte.pop(chi)
    for r in righe:
        if (chi := chi_e(r)) in mai and chi not in apposta and len(aperte) < 40:
            aperte[chi] = {"nome": mai[chi][0], "file": file, "riga": r}
    return dentro


# «Inserite nel foglio le partecipanti (Rosa, Ugo, Ada), saltando chi aveva dati mancanti (Nello)»: di Rosa dice che c'e', di Nello che manca. Conta la parola piu' vicina prima del nome, o il «non» subito dopo.
_MESSE = re.compile(r"\b(?:inseri|aggiun|mess[oaie]\b|riportat|scritt|registrat|compilat|aggiornat|salvat|complet|add(?:ed|ing)|enter(?:ed|ing)|insert|fill|updat|wr[oi]t|hinzugef|eingetragen|erg[äa]nz|aktualis|ajout|rempli|saisi|a[ñn]adi|agreg|rellen|adicion|preench)\w*", _I)
_NON_C_E = re.compile(r"\b(?:non|nessun\w?|senza|manc\w{1,6}|esclu\w{1,5}|escludend\w|lasciat\w\s{1,3}(?:fuori|da parte)|salt(?:at\w|ando)|incomplet\w|not|isn't|aren't|wasn't|weren't|without|missing|skipp\w{2,3}|left out|nicht|ohne|kein\w{0,2}|fehl\w{1,4}|pas|sans|manqu\w{1,4}|no|sin|falt\w{1,4}|n[aã]o|sem)\b", _I)
_SUBITO_NON = re.compile(r"\A[^)\n]{0,160}?\b(?:non|manca|mancano|mancava|mancavano|not|isn't|aren't|wasn't|weren't|nicht|fehlt|fehlen|ne|n'\w+|manque|manquent|no|falta|faltan|n[aã]o|faltam)\b", _I)


def _dice_che_manca(f: str, chi: str) -> bool:
    """In questa frase, di lui, dice che nel foglio non c'e'."""
    for m in itertools.islice(re.finditer(rf"(?<!\w){re.escape(chi)}(?!\w)", f), 6):
        prima, dopo = f[max(0, m.start() - 600):m.start()], f[m.end():m.end() + 200]
        no, si = [x.start() for x in _NON_C_E.finditer(prima)], [x.start() for x in _MESSE.finditer(prima)]
        if no and (not si or no[-1] > si[-1] or si[-1] - no[-1] < 16):   # «non ho ancora aggiunto Rosa»
            return True
        if (n := _SUBITO_NON.match(dopo)) and not _MESSE.search(n[0]):
            return True
    return False


def _raccontate(stato: dict, risposta: str) -> list[dict]:
    """Le righe mai entrate nel foglio di cui la risposta non dice che mancano."""
    aperte = {chi: x for chi, x in (stato.get("mai_entrate") or {}).items() if chi}
    frasi = [liscio(f) for f in re.split(r"(?<=[.;!?])\s|\n", str(risposta or "")[:20_000]) if f.strip()][:400] if aperte else []
    return [x for chi, x in aperte.items() if not any(_dice_che_manca(f, chi) for f in frasi)]


def _si(x) -> bool:
    return str(x).lower() in ("true", "1", "si", "sì")


def _corto(x) -> str:
    return re.sub(r"\.\w{1,5}$", "", re.split(r"[\\/]", str(x or "").strip())[-1])


def _solo_parole(x) -> str:
    """«da_richiamare», «Da richiamare»: lo stesso nome."""
    return " ".join(re.findall(r"[^\W_]+", liscio(x)))


def _tutto(x, dentro: int = 0) -> str:
    if dentro > 6:
        return ""
    if isinstance(x, dict):
        return "\n".join(t for k, v in x.items() if k not in ("spiegazione", "azione", "pc", "cartella", "che") and (t := _tutto(v, dentro + 1)))
    if isinstance(x, list):
        return "\n".join(t for v in x if (t := _tutto(v, dentro + 1)))
    return "" if x is None or isinstance(x, bool) else str(x)


# ---- i documenti letti: ognuno e' finito da qualche parte?

_METTE = (r"(?:aggiung|inserisc|inserir|mett|riport|registr|segn|copi|trascriv|compil|riemp|complet|aggiorn|raccogl|raccolt|scriv|fammi|fai|fare|prepar|crea|add|insert|enter|put|copy|transfer|record|fill|make|create|write|"
          r"f[üu]g|trag|ajout|ins[èe]r|a[ñn]ad|agreg|adicion|inser)\w{0,9}")
_DOVE = r"(?:fogli[oa]|tabell[ae]|excel|registr[oi]|elenc[oh]i?|list[ae]|\w{1,30}\.(?:xlsx?|xlsm|ods|csv|docx?|txt)|spreadsheet|sheet|list|table|register|tabelle|liste|blatt|tableau|feuille|hoja|tabla|planilha|tabela)"
_IN_UN_POSTO = re.compile(rf"\b{_METTE}\b[^.;!?\n]{{0,160}}\b{_DOVE}\b", _I)
_GENTE_E_CARTE = (r"(?:person[ae]|iscritt[ie]|soci|socie|client[ie]|ospit[ie]|alunn[ie]|student[ie]|pazient[ie]|fornitor[ie]|dipendent[ie]|candidat[ie]|partecipant[ie]|famigli[ae]|modul[ie]|sched[ae]|ricevut[ae]|fattur[ae]|scontrin[ie]|bollett[ae]|boll[ae]|curricul\w{1,2}|cv|document[ie]|"
                  r"preventiv[ie]|ordin[ie]|contratt[ie]|bigliett[ie]|prenotazion[ie]|certificat[ie]|verbal[ie]|people|persons|members|customers|clients|guests|students|patients|forms|receipts|invoices|bills|documents|orders|quotes|resumes|bookings)")
_GRUPPO = re.compile(rf"\b(?:quell[ei]|que[gi]li|quei|quest[ei]|i|gli|le|dei|degli|delle|dai|dagli|dalle|nei|negli|nelle|coi|tutt[ie]|the|those|these|all)\s{{1,3}}(?:\w{{2,12}}\s{{1,3}})?{_GENTE_E_CARTE}\b|\bchi si [eè]\b|\bchi ha (?:mandat|compilat|risposto)|\bognun[oa]\b|\bciascun[oa]\b|"
                     r"\b(?:una|un) (?:riga|voce|scheda) (?:per|a) (?:ognun[oa]|ciascun[oa]|ogni)\b|\beveryone\b|\beach\b", _I)
_SOLO_ALCUNI = re.compile(r"\b(?:sol[oaie]|soltanto|solamente|unicamente|tranne|eccetto|esclus[oaie]|escludi\w{0,3}|salvo|a parte (?:chi|quell\w)|meno (?:chi|quell\w)|alcun[ie]|un paio|only|except|just|some of|nur|außer|sauf|seulement|excepto|s[oó]lo|salvo|apenas|menos)\b", _I)


def _letti(stato: dict) -> list[tuple[str, str]]:
    """I documenti letti in una stessa cartella, uno per persona o per carta. L'elenco che li nomina gia' tutti non e' uno di loro."""
    per_nome: dict[str, tuple] = {}
    for dove, testo in (stato.get("documenti_letti") or {}).items():
        if testo and dove not in (stato.get("non_c_entrano") or ()):
            per_nome[re.split(r"[\\/]", dove)[-1].lower()] = (dove, testo)
    per_cartella: dict[str, list] = {}
    for dove, testo in per_nome.values():
        per_cartella.setdefault(re.sub(r"[\\/][^\\/]*$", "", dove), []).append((dove, testo))
    insieme = max(per_cartella.values(), key=len, default=[])
    return dentro_i_documenti._senza_riassunti(list({t: (d, t) for d, t in insieme}.values())) if len(insieme) >= 3 else []


_CHI_SCRIVE = re.compile(r"\b(?i:sono|mi chiamo|I am|my name is|ich bin|je suis|je m['’]appelle|soy|me llamo|sou|me chamo) ([A-ZÀ-Ý][\w'’-]{1,20}(?: [A-ZÀ-Ý][\w'’-]{1,20}){1,2})")
_SOLO_IL_NOME = re.compile(r"(?m)^[ \t]{0,6}([A-ZÀ-Ý][\wà-ÿ'’-]{1,20}(?: [A-ZÀ-Ý][\wà-ÿ'’-]{1,20}){1,2})(?=[ \t]{0,6}\r?$|,? (?:tel|cell)\b)")
_NON_UN_COGNOME = re.compile(r"(?i)\A(?:sig|dott?|ing|avv|arch|geom|rag|prof|mr|mrs|ms|miss|herr|frau|mme|mlle|sra?|srta|don|donna|famiglia|cliente|client|per)\w{0,8}\Z|\w[aiu]t[aoei]\Z|\Aad\w?unt")


_SALUTI = frozenset("ciao buongiorno buonasera buondi salve grazie gentile gentili egregio egregi spettabile cara caro cari care cordiali saluti distinti allegato allegata oggetto hello dear thanks thank regards sincerely hallo guten tag danke bonjour bonsoir merci hola gracias buenos buenas estimado estimada ola obrigado obrigada".split())


def _chi(testo: str) -> str:
    """Di chi parla un documento: «Nome e cognome: Rosa Valli», «sono Ugo Berti», o la firma da sola su una riga."""
    return _persona(testo) or (m[1] if (m := _CHI_SCRIVE.search(testo)) else "") or next(reversed(_SOLO_IL_NOME.findall(testo)), "")


def _un_altro(n: str, vero: str, suo: str) -> bool:
    """«rosa» c'e', ma solo in «Rosa Vallini», e il documento e' di Rosa Valli: e' un'altra persona (26/12/2026: Rosa Valli restava fuori dall'elenco, e Jack non se ne accorgeva)."""
    visto = False
    for m in re.finditer(rf"(?<!\w){re.escape(n)}(?!\w)", vero, _I):
        prima, dopo = re.search(r"([A-ZÀ-Ý][\w'’-]{2,30}) \Z", vero[max(0, m.start() - 32):m.start()]), re.match(r" ([A-ZÀ-Ý][\w'’-]{2,30})", vero[m.end():m.end() + 32])
        if not any(x and not _NON_UN_COGNOME.search(x[1]) and not re.search(rf"(?<!\w){re.escape(liscio(x[1]))}(?!\w)", suo) for x in (prima, dopo)):
            return False
        visto = True
    return visto


def _c_e(numeri: set, nomi: set, testa: str, testo: str, piatto: str, cifre: str, vero: str) -> bool:
    trovati = [n for n in sorted(nomi)[:80] if re.search(rf"(?<!\w){re.escape(n)}(?!\w)", piatto)]
    if di_chi := _in_parole(_chi(testo)) if trovati else ():
        trovati = [n for n in trovati if n not in di_chi or not _un_altro(n, vero, liscio(testo))]
    return any(n in cifre for n in numeri) or len(trovati) >= 2 or any(n in testa for n in trovati)


# «Ivo Conti non c'era: vuoi che lo aggiunga?»: nominarlo per chiedere il permesso di fare quello che ha gia' chiesto non e' averlo fatto (31/12/2026)
_LO_CHIEDE = re.compile(r"\b(?:vuoi (?:che|farlo)|se vuoi|preferisci che|desideri|posso (?:aggiunger|inserir|metter|farlo|procedere)|fammi sapere|dimmi se|shall i|should i|do you want|let me know)", re.IGNORECASE)
_DI_AGGIUNGERLO = re.compile(r"aggiun|inser|mett|segn|scriv|registr|proced|includ|riport|compil|lo facci|farlo|\badd\b|includ|enter|proceed|go ahead", re.IGNORECASE)
_IL_MOTIVO = re.compile(r"\b(?:perch[eé]|poich[eé]|visto che|dato che|non si legge|illeggibil\w*|because|since|manca(?:no)?\s{1,3}(?:il|la|lo|i|le|gli|l['’]|un|una|solo|ancora)\b|(?:non ha|senza)\s{1,3}(?:il |la |un |una )?(?:telefono|numero|mail|email|data|firma|indirizzo|importo|codice))", re.IGNORECASE)


def _senza_offerte(risposta: str) -> str:
    """La risposta senza le frasi in cui chiede se aggiungere qualcuno. Se nella stessa frase ha gia' detto perche' non l'ha fatto («nel modulo manca il telefono: se vuoi la aggiungo lo stesso») il motivo resta: e' averlo detto."""
    fuori = []
    for frase in re.findall(r"[^.!?\n]+[.!?\n]*", risposta):
        m = _LO_CHIEDE.search(frase)
        if not (m or "?" in frase) or not _DI_AGGIUNGERLO.search(frase):
            fuori.append(frase)
        elif _IL_MOTIVO.search(prima := frase[:m.start()] if m else ""):
            fuori.append(prima)
    return " ".join(fuori)


def _col_nome_del_file(dove: str, righe: list[set[str]]) -> bool:
    """«luce gennaio.pdf», e nel foglio c'e' la riga «Luce, gennaio»: e' lei, anche se l'importo li' e' portato al mese (1/1/2027)."""
    parole = {p for p in _in_parole(re.split(r"[\\/]", dove)[-1].rsplit(".", 1)[0].replace("_", " ")) if len(p) > 2 and not p.isdigit()}
    return len(parole) >= 2 and any(parole <= r for r in righe)


def _senza_posto(stato: dict, chiesto: str, anche: str) -> list[tuple[str, str]]:
    """I documenti letti di cui non c'e' niente ne' in quello che ha scritto, ne' nei fogli che c'erano gia', ne' in «anche» (la risposta)."""
    if not _IN_UN_POSTO.search(chiesto) or not _GRUPPO.search(chiesto) or _SOLO_ALCUNI.search(chiesto):
        return []
    insieme = _letti(stato)
    if not 3 <= len(insieme) <= 24:
        return []
    scritto = "\n".join(f["testo"] for f in stato.get("scritti_davvero") or ())
    suoi = {d for d, _ in insieme}
    altri = [t for t in map(str, stato.get("letti_pc") or ()) if (m := re.match(r"\s{0,3}«([^»\n]{1,300})»", t)) and m[1] not in suoi and not any(f"«{d}»" in t for d in suoi)]   # il foglio com'era: chi c'e' gia' non manca
    piatti = [(liscio(t), re.sub(r"\D", "", t), t) for t in (scritto, "\n".join(altri), anche)]
    fuori, messi, detto = [], 0, liscio(chiesto)
    righe = [set(_in_parole(r)) for r in scritto.splitlines()[:2000] if r.strip()]
    for dove, testo in insieme:
        numeri, nomi = dentro_i_documenti._segni(testo, [t for d, t in insieme if d != dove])
        testa = liscio("\n".join([r for r in testo.splitlines() if r.strip()][:6]))
        di_lui = {n for n in nomi if n in testa}
        if not numeri and not di_lui:
            continue
        if any(re.search(rf"(?<!\w){re.escape(n)}(?!\w)", detto) for n in (di_lui & _in_parole(_chi(testo)) or di_lui - _SALUTI)):   # «aggiungi Testa»: ne vuole uno, non tutti. «Ciao» non e' un nome
            return []
        if _c_e(numeri, nomi, testa, testo, *piatti[0]) or _col_nome_del_file(dove, righe):
            messi += 1
        elif not any(_c_e(numeri, nomi, testa, testo, *p) for p in piatti[1:]):
            fuori.append((dove, testo))
    return fuori if messi else []   # se non ce n'e' nessuno, quello che ha scritto parla d'altro


# ---- il documento col nome che ha detto lui, e quanti ne ha chiesti

_UN_FOGLIO_SUO = re.compile(r"\b(?:elenc[oh]i?|list[ae]|document[oi]|file|fogli[oa]|testo|not[ae]|letter[ae]|relazion[ei]|riassunt[oi]|promemoria|programm[ai]|tabell[ae]|excel|word|pdf|list|document|sheet|letter|note|summary|report|liste|dokument|fichier|archivo|lista|documento)\b", _I)
_NON_UN_FILE = re.compile(r"\b(?:cartell[ae]|sottocartell[ae]|colonn[ae]|rig(?:a|he)|scheda|gruppo|chat|eventi?|appuntament[oi]|progett[oi]|etichett[ae]|playlist|album|folder|column|row|group|event|project|label)\b", _I)
_NUMERI = dict(zip("due tre quattro cinque sei two three four five six zwei drei vier deux trois quatre dos tres cuatro dois tr[eê]s".split(), (2, 3, 4, 5, 6, 2, 3, 4, 5, 6, 2, 3, 4, 2, 3, 4, 2, 3, 4, 2, 3)))
_QUANTI = re.compile(rf"\b{nella_cartella._CREA}\s{{1,3}}(?:anche\s{{1,3}}|poi\s{{1,3}}|me\s{{1,3}})?(?P<n>due|tre|quattro|cinque|sei|[2-6]|two|three|four|five|six|zwei|drei|vier|deux|trois|quatre|dos|tres|cuatro|dois)\s{{1,3}}(?:nuovi\s|altri\s|new\s|other\s)?"
                     r"(?:document[is]|dokumente|documentos|file|fogli|elenchi|lettere|testi|files|sheets|lists|letters)\b(?!\s(?:che|dove|in cui|that|which|where)\b)", _I)


def _col_suo_nome(stato: dict, chiesto: str) -> str:
    """Il nome del documento che ha chiesto, e che nessuno strumento ha scritto. "" = c'e', o non parla di un documento nuovo."""
    nome = lavoro_pc.salva_come(chiesto)
    if not nome or len(liscio(nome)) < 3:
        return ""
    frase = next((f for f in re.split(r"(?<=[.;!?])\s|\n", chiesto) if nome.lower() in f.replace("’", "'").lower()), "")
    prima = frase.replace("’", "'").lower().partition(nome.lower())[0]
    if not _UN_FOGLIO_SUO.search(prima) or _NON_UN_FILE.search(prima[-60:]):
        return ""
    solo = _solo_parole(_corto(nome))   # «da_richiamare.txt» e' «da richiamare»: l'app diceva che non c'era, e l'AI ci scriveva dentro le stesse righe un'altra volta (26/12/2026)
    c_e = any(solo == _solo_parole(f["file"]) or solo in _solo_parole(f["detto"]) for f in stato.get("scritti_davvero") or ()) or any(solo == _solo_parole(_corto(n)) for n in (*(stato.get("nati_qui") or ()), *(stato.get("messi_sul_pc") or {}), *(stato.get("documenti_letti") or {})))
    return "" if c_e else nome


def _pochi(stato: dict, chiesto: str) -> tuple[int, int]:
    """(quanti documenti nuovi ha chiesto, quanti ne ha fatti)."""
    m = _QUANTI.search(chiesto)
    if not m or nella_cartella.resta_qui(chiesto):
        return 0, 0
    voluti = int(m["n"]) if m["n"].isdigit() else _NUMERI.get(m["n"].lower(), 0)
    return voluti, len({f["file"] for f in stato.get("scritti_davvero") or () if f["nuovo"]})


def _dove_scriverlo(stato: dict, nome: str) -> str:
    """Accanto all'ultimo foglio cambiato, se no dove stanno i documenti letti."""
    for f in reversed(stato.get("scritti_davvero") or ()):
        if m := re.search(r"\bin ((?:Desktop|Documenti|Download|Immagini)(?:/[^/\n:,;«»]{1,80}){0,6})/[^/\n:,;«»]{1,80}\.\w{2,5}\b", f["detto"]):
            return m[1]
    letti = list(stato.get("documenti_letti") or {})
    return re.sub(r"[\\/][^\\/]*$", "", letti[0]) if letti and re.search(r"[\\/]", letti[0]) else "Documenti"


# ---- «chi non ha messo il telefono segnamelo in un elenco a parte»: chi e' lo sa il programma, coi moduli davanti. A parole l'AI l'ha raccontato due volte, e l'elenco non l'ha mai scritto (26/12/2026)

_CHI_MANCA = re.compile(r"\b(?P<it>manc\w*|incomplet[oaie]|vuot[oaie]|non (?:c['’]?[eè]|ci sono|ha|hanno|risult\w*)|senza)\b|\b(?P<en>missing|incomplete|lack\w*|without|blank|empty)\b|\b(?P<de>fehl\w*|unvollst[äa]ndig\w*|ohne)\b|\b(?P<fr>manqu\w*|incompl[eè]te?s?|sans)\b|\b(?P<es>falt\w*|sin|sem)\b", _I)
_COME_MANCA = {"it": "manca", "en": "missing", "de": "fehlt", "fr": "manque", "es": "falta"}
_CAMPO_VUOTO = re.compile(r"\A\s{0,6}([^\W\d_][^:\n]{1,40}):[\s._/…\-–]{0,90}\Z")
_NON_UN_DATO = re.compile(r"(?i)\A(?:firma|timbro|not[ae]|osservazion|luogo|allegat|signature|stamp|remark|unterschrift|anmerkung|cachet|remarque|sello|carimbo|assinatura|observa)")
_COGNOME, _NOME = re.compile(r"(?im)^\s{0,6}(?:cognome|surname|last name|nachname|nom|apellidos?|sobrenome)[ \t]{0,3}:[ \t]{0,4}(\S[^\n:]{1,60})$"), re.compile(r"(?im)^\s{0,6}(?:nome|first name|vorname|pr[eé]nom|nombre)[ \t]{0,3}:[ \t]{0,4}(\S[^\n:]{1,60})$")
_TUTTO_IL_NOME = re.compile(r"(?im)^\s{0,6}(?:cognome e nome|nome e cognome|nominativo|intestatari[oa]|client[ei]|alunn[oa]|allievo|allieva|student[ei]|studentessa|pazient[ei]|soci[oa]|iscritt[oa]|partecipante|candidat[oa]|ospite|full name|name|customer|student|patient|member|"
                            r"vor- und nachname|nom et pr[eé]nom|nombre y apellidos?|nome completo)[ \t]{0,3}:[ \t]{0,4}(\S[^\n:]{1,60})$")
_RECAPITO = re.compile(r"(?im)^\s{0,6}((?:telefono|cellulare|tel\.?|cell\.?|recapito|e-?mail|phone|mobile|telefon|handy|t[eé]l[eé]phone|tel[eé]fono|telefone)[^:\n]{0,20}):[ \t]{0,4}([^\n]{0,4}[\w+][^\n]{4,50})$")


def _persona(testo: str) -> str:
    if (c := _COGNOME.search(testo)) and (n := _NOME.search(testo)):
        return f"{c[1].strip()} {n[1].strip()}"
    return m[1].strip() if (m := _TUTTO_IL_NOME.search(testo)) else ""


_IL_NOME_DELL_ELENCO = re.compile(r"«[^«»\n]{0,80}»|\"[^\"\n]{0,80}\"|“[^“”\n]{0,80}”|(?i:\bchiamal[oaie]\s+\w+)")   # «mancanti» non e' la richiesta


def _incompleti(stato: dict, chiesto: str) -> list[tuple[str, list[str], str]]:
    """[(persona, i campi vuoti del suo modulo, « (telefono: …)»)]. [] = non si sa, o non e' questo che ha chiesto."""
    if not _CHI_MANCA.search(_IL_NOME_DELL_ELENCO.sub(" ", chiesto)):
        return []
    detto, righe = {p[:5] for p in re.findall(r"[^\W\d_]{4,}", liscio(chiesto))}, []
    vuoti = [(t, [v[1].strip() for r in t.splitlines() if (v := _CAMPO_VUOTO.match(r)) and not _NON_UN_DATO.match(v[1].strip())]) for _d, t in _letti(stato)]
    nominato = lambda campo: any(p[:5] in detto for p in re.findall(r"[^\W\d_]{4,}", liscio(campo)))  # noqa: E731
    solo = any(nominato(c) for _t, campi in vuoti for c in campi)   # «se manca il telefono o la data di nascita»: gli altri campi vuoti non contano
    for testo, campi in vuoti:
        campi = [c for c in campi if nominato(c)] if solo else campi
        if not campi:
            continue
        if not (chi := _persona(testo)):
            return []
        recapito = _RECAPITO.search(testo)
        righe.append((chi, campi, f" ({recapito[1].strip().lower()}: {recapito[2].strip()})" if recapito else ""))
    return righe if 0 < len(righe) < len(vuoti) else []


def chi_non_ha_messo_tutto(stato: dict, chiesto: str) -> str:
    """Le righe dell'elenco a parte: «Marini Carla: manca Telefono». "" = non si sa, o non e' questo che ha chiesto."""
    if not (chi := _incompleti(stato, chiesto)):
        return ""
    manca = _COME_MANCA[_CHI_MANCA.search(_IL_NOME_DELL_ELENCO.sub(" ", chiesto)).lastgroup]
    return "\n".join(f"{c}: {manca} {', '.join(x[0].lower() + x[1:] for x in campi)}{recapito}" for c, campi, recapito in chi)


# ---- «se manca il telefono non aggiungerla»: l'AI l'ha aggiunta lo stesso, con la casella vuota, e poi l'ha messa anche nell'elenco a parte (26/12/2026)

_NON_CI_VA = re.compile(r"\bnon (?:(?:(?:ce|me|te) )?(?:l[aoie]|ci|mi) )?(?:aggiung|mett|inser|registr|riport|copi|iscriv)\w*|\b(?:lascia\w*|tieni\w*|resta\w*) (?:pure )?(?:fuori|da parte|perdere)\b|\bsalta(?:l[aoie])?\b|\bsaltando\w*|\besclud\w*|\bscarta\w*|"
                        r"\b(?:don't|do not|never) (?:add|put|enter|include|insert|copy)\b|\b(?:skip|exclude)\b|\bleave (?:them|him|her|it|those|these) out\b|\bnicht (?:\w+ )?(?:hinzuf|eintrag|aufnehm|einf)\w*|"
                        r"\bne (?:l'|les? |la )?(?:ajout|inscri|mett|met)\w* pas\b|\bn'(?:ajout|inscri)\w* pas\b|\bno (?:l[aoe]s? )?(?:anad|agreg|inclu|pong|meta)\w*|\bnao (?:[ao]s? )?(?:adicion|inclu|coloqu|ponh)\w*")


# «Se manca il telefono lascia la casella vuota», «non mettere righe vuote in mezzo», «se non c'è l'email non metterla, il resto sì»: le persone ci vanno lo stesso (26/12/2026: ne lasciava fuori una)
_RESTA_LA_RIGA = re.compile(r"\blasci\w* (?:\w+ ){0,3}(?:vuot|bianc)|\b(?:mett\w*|scriv\w*|segn\w*) (?:niente|nulla|zero|0|un trattino)\b|\b(?:rig[ah]e?|caselle|celle|spazi) (?:vuot|bianc)|\bil resto (?:si|mettilo|va)\b|\bdue volte\b|\b(?:blank|empty) (?:rows?|lines?|cells?)\b|"
                            r"\bleave (?:\w+ ){0,3}(?:blank|empty)|\b(?:put|write|enter) (?:nothing|zero|a dash)\b|\bleere zeilen?\b|\bleer lassen\b|\blignes? vides?\b|\blaiss\w* (?:\w+ ){0,3}vide|\bfilas? vacias?\b|\bdej\w* (?:\w+ ){0,3}vaci|\blinhas? vazias?\b|\bdeix\w* (?:\w+ ){0,3}vazi")
_CHI_C_E_GIA = re.compile(r"\bnon \w+ (?:di nuovo )?(?:chi|quell[ie]|i nomi|le righe|i clienti)(?: che)? (?:c'e'?|ci sono|e'|sono) gia'?[^,.;:]{0,40}")


def _lo_dice(f: str) -> bool:
    """In questa frase dice di lasciare fuori chi ha un dato mancante."""
    f = _CHI_C_E_GIA.sub(" ", f)
    if not (m := _CHI_MANCA.search(f)) or not (n := _NON_CI_VA.search(f)) or _RESTA_LA_RIGA.search(f):
        return False
    # «se non c'e' l'email non metterla»: quella che non si mette e' l'email; «se manca la larghezza non metterlo»: e' lui
    che = None if re.search(r"\b(?:qualcun[oa]|qualche|uno|una|chi|quell[ei]|ognuno|persona|persone)\b", f[:m.start()]) else re.match(r"\s{1,3}(?P<a>il|lo|l'|la)\s?\w", f[m.end():])   # «se a qualcuno manca il telefono non metterlo»: e' lui
    return not (che and m.start() < n.start() and (p := re.match(r"non (?:mett|scriv|inser|riport)\w*?(?P<p>l[oa])$", n[0])) and (che["a"] == "l'" or (che["a"] == "la") == (p["p"] == "la")))


def _in_parole(x) -> set[str]:
    return set(re.findall(r"[^\W\d_]{2,}", liscio(x)))


def _di_fila(valori: list) -> int | None:
    """[46, 47, 48] -> 46. None = non sono numeri uno dopo l'altro."""
    numeri = [int(v) if str(v).strip().isdigit() else None for v in valori]
    return numeri[0] if len(numeri) >= 2 and None not in numeri and all(b == a + 1 for a, b in zip(numeri, numeri[1:])) else None


def _col_vuoto(riga, pulito: str) -> tuple[str, list[str]] | None:
    """«Se manca la larghezza non metterlo», e la riga che sta aggiungendo ha la larghezza vuota: (chi e', che cosa manca). None = c'e' tutto quello che ha detto l'utente."""
    if not isinstance(riga, dict) or len(riga) < 3:
        return None
    dette = set()   # «manca la larghezza, … non metterlo: scrivimi nome e telefono»: conta quello che sta fra i due, non il telefono
    for f in re.split(r"[.;!?\n]+", pulito):
        if _lo_dice(f) and (m := _CHI_MANCA.search(f)) and (n := _NON_CI_VA.search(f)):
            dette |= {p[:5] for p in re.findall(r"[^\W\d_]{4,}", f[m.start():n.start()] if m.start() < n.start() else f[m.start():].split(":")[0])}
    vuoti = [str(k) for k, v in riga.items() if str(v if v is not None else "").strip(" .-–—_/?") == ""]
    nominate = [k for k in riga if any(p[:5] in dette for p in re.findall(r"[^\W\d_]{4,}", liscio(k)))]
    manca = [k for k in vuoti if k in nominate] if nominate else vuoti
    chi = next((str(v).strip() for v in riga.values() if len(_in_parole(v)) >= 2), "")
    return (chi, manca) if manca and chi and len(vuoti) < len(riga) else None


_IL_TELEFONO = re.compile(r"(?i)\b(?:tel|cell|telefono|cellulare|recapito|phone|mobile|telefon|handy|t[eé]l[eé]phone|tel[eé]fono|telefone|telemovel)\b[^\d+\n]{0,20}(\+?\d[\d ./-]{6,17}\d)")
_UN_CELLULARE = re.compile(r"(?<![\w./+-])((?:\+39 ?)?3\d{2}[ ./-]?\d{3}[ .-]?\d{3,4})(?![\w/-])")
_UNA_MAIL = re.compile(r"[\w.+-]{1,60}@[\w-]{1,60}(?:\.[\w-]{2,20}){1,3}")


def _recapiti(testo: str) -> dict[str, str]:
    """Il telefono e l'email scritti in un documento, se ce n'e' uno solo."""
    uno = lambda trovati: next(iter({re.sub(r"\D", "", x) or x: x for x in trovati}.values())) if len({re.sub(r"\D", "", x) or x for x in trovati}) == 1 else ""  # noqa: E731
    mail = {x.lower(): x for x in _UNA_MAIL.findall(testo)}
    return {k: v for k, v in (("Telefono", uno(_IL_TELEFONO.findall(testo)) or uno(_UN_CELLULARE.findall(testo))), ("Email", next(iter(mail.values())) if len(mail) == 1 else "")) if v}


def _dai_documenti(stato: dict, righe: list[str]) -> dict[str, dict]:
    """Chi l'AI ha lasciato fuori da sola: la riga dice che gli manca qualcosa, e il suo documento l'ha gia' letto."""
    di_chi: dict[str, dict] = {}
    for testo in {t: 1 for t in (stato.get("documenti_letti") or {}).values() if isinstance(t, str) and len(t) <= 6000}:
        if len(_in_parole(chi := _chi(testo))) >= 2 and any(_in_parole(chi) <= _in_parole(r) and _CHI_MANCA.search(" ".join(righe[i:i + 3])) for i, r in enumerate(righe)):
            di_chi[chi] = {} if chi in di_chi else _recapiti(testo)   # due documenti della stessa persona: non si sa quale vale
    return {chi: campi for chi, campi in di_chi.items() if campi}


_DOMANDA = frozenset("cosa quale quali quanto quanta quanti quante come dove quando what which where when dato dati".split())   # «scrivimi il telefono e che cosa manca» non chiede la colonna «Di che cosa e' fatto»


def col_recapito(stato: dict, a: dict, chiesto) -> str:
    """«Scrivimi nome, telefono e che cosa manca in incompleti.txt», e l'AI scrive «Nello Ricci: manca la larghezza»: il telefono ce lo mette l'app (26/12/2026). Torna che cosa dire all'AI."""
    testo = a.get("testo")
    if not isinstance(testo, str) or not isinstance(chiesto, str) or len(testo) > 20_000:
        return ""
    fuori = {**_dai_documenti(stato, testo.split("\n")), **(stato.get("lasciati_fuori") or {})}
    if not fuori:
        return ""
    dopo = " ".join(f[n.end():] for f in re.split(r"[.;!?\n]+", liscio(chiesto[:6000])) if _CHI_MANCA.search(f) and (n := _NON_CI_VA.search(f)))
    dette, righe, messi = {p[:5] for p in re.findall(r"[^\W\d_]{4,}", dopo)}, testo.split("\n"), []
    for chi, campi in fuori.items():
        sue = [i for i, r in enumerate(righe) if _in_parole(chi) <= _in_parole(r)]
        voluti = {k: v for k, v in campi.items() if v != chi and (pp := [p for p in re.findall(r"[^\W\d_]{4,}", liscio(k)) if p not in _DOMANDA]) and pp[0][:5] in dette and not re.match(r"(?:nome|cognome|name)\b", liscio(k))}
        if len(sue) != 1:
            continue
        i, tutto = sue[0], re.sub(r"\W", "", " ".join(righe[sue[0]:sue[0] + 5]).lower())
        for k, v in voluti.items():
            if len(v) > 60 or re.sub(r"\W", "", v.lower()) in tutto:
                continue
            m = re.search(re.escape(chi), righe[i], re.I)
            righe[i] = f"{righe[i][:m.end()]}{' |' if ' | ' in righe[i] else ','} {v}{righe[i][m.end():]}" if m else f"{righe[i].rstrip()} ({k.lower()}: {v})"
            messi.append(k.lower())
    if not messi:
        return ""
    a["testo"] = "\n".join(righe)
    return f" Accanto ai nomi ho messo io quello che ha chiesto l'utente e mancava: {', '.join(dict.fromkeys(messi))}. Il file e' gia' giusto, non rifarlo."


def senza_incompleti(stato: dict, a: dict, chiesto) -> tuple[dict, str]:
    """Le righe per il foglio senza quelle di chi, l'ha detto l'utente, non ci va: a uno di loro manca un dato. I numeri in fila restano in fila."""
    righe = a.get("righe")
    if not isinstance(righe, list) or not righe or not isinstance(chiesto, str) or a.get("che") not in ("aggiungi", "compila", "", None):
        return a, ""
    pulito = liscio(_IL_NOME_DELL_ELENCO.sub(" ", chiesto[:6000]))
    if not any(map(_lo_dice, re.split(r"[.;!?\n]+", pulito))):
        return a, ""
    fuori = [(c, campi) for c, campi, _r in _incompleti(stato, chiesto) if len(_in_parole(c)) >= 2]
    di_chi = [next((f for f in fuori if _in_parole(f[0]) <= _in_parole(_tutto(r))), None) or (_col_vuoto(r, pulito) if a.get("che") == "aggiungi" else None) for r in righe]
    fuori += [f for f in di_chi if f and f not in fuori]
    tolti = list(dict.fromkeys(f[0] for f in di_chi if f))
    if not tolti:
        return a, ""
    stato["lasciati_fuori"] = {**(stato.get("lasciati_fuori") or {}), **{f[0]: {str(k): str(v).strip() for k, v in r.items() if str(v if v is not None else "").strip()} for r, f in zip(righe, di_chi) if f and isinstance(r, dict)}}
    restano = [dict(r) if isinstance(r, dict) else list(r) if isinstance(r, list) else r for r, f in zip(righe, di_chi) if not f]
    dillo = ", ".join(f"{c} (manca: {', '.join(campi)})" for c, campi in fuori if c in tolti)
    if not restano:
        return a, f"NON SCRITTO: {dillo}. L'utente ha detto di non aggiungere chi ha un dato mancante: nel foglio non ci va. Se vuole un elenco a parte, mettilo li'."
    chiavi = list(righe[0]) if isinstance(righe[0], dict) else range(len(righe[0])) if isinstance(righe[0], list) else ()
    for k in chiavi:
        try:
            primo = _di_fila([r[k] for r in righe])
        except (KeyError, IndexError, TypeError):
            continue
        for i, r in enumerate(restano if primo is not None else ()):
            r[k] = str(primo + i) if isinstance(r[k], str) else primo + i
    return {**a, "righe": restano}, f" (Non ho messo nel foglio {dillo}: l'utente ha detto di non aggiungere chi ha un dato mancante. Nella risposta contali a parte.)"


def verita(stato: dict, risposta, chiesto) -> str:
    """Il documento col suo nome non c'e' ancora, o le righe nel foglio, e la risposta parla come se ci fossero."""
    nome = _col_suo_nome(stato, str(chiesto or "")[:6000])
    if not nome and (mai := _raccontate(stato, risposta)):
        return f"Attenzione: in «{re.split(r'[\\/]', mai[0]['file'])[-1]}» queste righe non ci sono: {', '.join(x['nome'] for x in mai[:12])}{f' e altre {len(mai) - 12}' if len(mai) > 12 else ''}."
    return f"Attenzione: «{nome}» non l'ho ancora scritto." if nome else ""


def _di_questi(fuori: list[tuple[str, str]], nome: str) -> str:
    return ("Di questi documenti che hai letto non c'e' niente in quello che hai scritto:\n"
            + "\n".join(f"- «{re.split(r'[\\/]', d)[-1]}»: {' / '.join([r.strip() for r in t.splitlines() if r.strip()][:9])[:460]}" for d, t in fuori[:10])
            + "\nPer ognuno guarda nella richiesta dove va" + (f": nel foglio (aggiungi solo la sua riga, le altre ci sono gia') o in «{nome}»" if nome else " e mettilo li' adesso: aggiungi solo quelli che mancano, gli altri ci sono gia'")
            + ". Se uno non ci va, dillo nella risposta col perche'.")


def manca(stato: dict, risposta, chiesto) -> str:
    """Che cosa resta da fare, detto a Jack. "" = c'e' tutto, o non si puo' sapere."""
    chiesto = str(chiesto or "")[:6000]
    stato.pop("resta_ancora", None)
    if not chiesto or not isinstance(risposta, str) or not (stato.get("scritti_davvero") or stato.get("documenti_letti") or stato.get("mai_entrate")):
        return ""
    nome, (voluti, fatti) = _col_suo_nome(stato, chiesto), _pochi(stato, chiesto)
    fuori = [] if "nel foglio" in (stato.get("rimandato") or ()) else _senza_posto(stato, chiesto, "" if nome else _senza_offerte(risposta[:20_000]))   # l'elenco non c'e': «Marini l'ho segnato nell'elenco» non vale
    pezzi = []
    if nome:
        gia_pronto = chi_non_ha_messo_tutto(stato, chiesto)
        suo = {"azione": "scrivi", "file": [f"{_dove_scriverlo(stato, nome)}/{_corto(nome)}.txt"], "testo": gia_pronto or "…"}
        esempio = json.dumps(suo, ensure_ascii=False)
        if gia_pronto:   # un file nuovo, col nome che ha detto lui e i nomi letti nei suoi moduli: se l'AI non lo fa, lo fa l'app
            from . import al_posto_suo   # solo qui: si appoggia a questo
            al_posto_suo.promessa(stato, [("pc_file_cambia", suo)])
            stato["resta_ancora"] = _di_questi(altri, "") if (altri := [(d, t) for d, t in fuori if (chi := _persona(t)) and chi not in gia_pronto]) else ""
        pezzi.append(f"L'utente ha chiesto anche «{nome}», e quel documento non c'e': nessuno strumento l'ha scritto. Scrivilo adesso, con dentro tutto quello che ha detto: pc_file_cambia {esempio}")
    elif voluti and fatti < voluti:
        pezzi.append(f"L'utente ha chiesto {voluti} documenti, e {'non ne hai scritto nessuno' if not fatti else 'ne hai scritto uno solo' if fatti == 1 else f'ne hai scritti {fatti}'}: raccontarlo nella risposta non basta. Fai adesso quelli che mancano, ognuno col suo contenuto.")
    if mai := _raccontate(stato, risposta):   # il PC l'aveva detto: «non trovo…», e quelle righe non le ha scritte
        file = mai[0]["file"]
        pezzi.append(f"In «{file}» queste righe non ci sono, e il PC non le ha scritte: {', '.join(x['nome'] for x in mai[:12])}. Se l'utente le vuole nel foglio aggiungile adesso: pc_foglio "
                     + json.dumps({"file": [file], "che": "aggiungi", "righe": [x["riga"] for x in mai[:12]]}, ensure_ascii=False)[:3000] + ". Se no, nella risposta di' quali non hai trovato.")
    if fuori:
        pezzi.append(_di_questi(fuori, nome))
    return "\n".join(pezzi) + ("\nPoi rispondi." if pezzi else "")
