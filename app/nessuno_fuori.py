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

import json
import re

from . import dentro_i_documenti, lavoro_pc, nella_cartella, ragionamento
from .quale_riga import liscio

_I = re.IGNORECASE
_SCRIVONO = ("pc_file_cambia", "pc_foglio", "crea_file", "crea_presentazione", "pc_scrivi_testo", "pc_compila", "pc_passi", "pc_ognuno", "pc_browser_scrivi", "pc_browser_incolla", "scrivi_file", "modifica_file")
_MASSIMO, _LUNGO = 60, 60_000

# ---- che cosa ha scritto davvero


def segna(stato: dict, nome: str, argomenti, risultato) -> None:
    """Ogni cosa scritta con uno strumento, e riuscita. Resta per tutta la richiesta, anche da una tappa all'altra."""
    if nome not in _SCRIVONO or not isinstance(argomenti, dict) or not isinstance(risultato, str) or ragionamento.fallito(nome, risultato) or argomenti.get("prova"):
        return
    che = str(argomenti.get("azione") or argomenti.get("che") or "")
    if nome == "pc_file_cambia" and che not in ("scrivi", "cambia_testo", "copia", "rinomina", "traduci", "correggi", "riscrivi", "unisci"):
        return
    nuovo = nome in ("crea_file", "crea_presentazione") or nome == "pc_file_cambia" and che == "scrivi" and not _si(argomenti.get("in_fondo"))
    file = argomenti.get("titolo") or argomenti.get("file") or argomenti.get("percorso") or ""
    fatti = stato.setdefault("scritti_davvero", [])
    fatti.append({"testo": _tutto(argomenti)[:_LUNGO], "detto": " ".join(risultato.split())[:900], "file": liscio(_corto(file[0] if isinstance(file, list) and file else file)), "nuovo": nuovo})
    del fatti[:-_MASSIMO]


def _si(x) -> bool:
    return str(x).lower() in ("true", "1", "si", "sì")


def _corto(x) -> str:
    return re.sub(r"\.\w{1,5}$", "", re.split(r"[\\/]", str(x or "").strip())[-1])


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
        if testo:
            per_nome[re.split(r"[\\/]", dove)[-1].lower()] = (dove, testo)
    per_cartella: dict[str, list] = {}
    for dove, testo in per_nome.values():
        per_cartella.setdefault(re.sub(r"[\\/][^\\/]*$", "", dove), []).append((dove, testo))
    insieme = max(per_cartella.values(), key=len, default=[])
    return dentro_i_documenti._senza_riassunti(list({t: (d, t) for d, t in insieme}.values())) if len(insieme) >= 3 else []


def _c_e(numeri: set, nomi: set, testa: str, piatto: str, cifre: str) -> bool:
    trovati = [n for n in sorted(nomi)[:80] if re.search(rf"(?<!\w){re.escape(n)}(?!\w)", piatto)]
    return any(n in cifre for n in numeri) or len(trovati) >= 2 or any(n in testa for n in trovati)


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
    piatti = [(liscio(t), re.sub(r"\D", "", t)) for t in (scritto, "\n".join(altri), anche)]
    fuori, messi, detto = [], 0, liscio(chiesto)
    for dove, testo in insieme:
        numeri, nomi = dentro_i_documenti._segni(testo, [t for d, t in insieme if d != dove])
        testa = liscio("\n".join([r for r in testo.splitlines() if r.strip()][:6]))
        di_lui = {n for n in nomi if n in testa}
        if not numeri and not di_lui:
            continue
        if any(re.search(rf"(?<!\w){re.escape(n)}(?!\w)", detto) for n in di_lui):   # «aggiungi Testa»: ne vuole uno, non tutti
            return []
        if _c_e(numeri, nomi, testa, *piatti[0]):
            messi += 1
        elif not any(_c_e(numeri, nomi, testa, *p) for p in piatti[1:]):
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
    solo = liscio(_corto(nome))
    c_e = any(solo == f["file"] or solo in liscio(f["detto"]) for f in stato.get("scritti_davvero") or ()) or any(solo == liscio(_corto(n)) for n in (*(stato.get("nati_qui") or ()), *(stato.get("messi_sul_pc") or {}), *(stato.get("documenti_letti") or {})))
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


def manca(stato: dict, risposta, chiesto) -> str:
    """Che cosa resta da fare, detto a Jack. "" = c'e' tutto, o non si puo' sapere."""
    chiesto = str(chiesto or "")[:6000]
    if not chiesto or not isinstance(risposta, str) or not (stato.get("scritti_davvero") or stato.get("documenti_letti")):
        return ""
    nome, (voluti, fatti) = _col_suo_nome(stato, chiesto), _pochi(stato, chiesto)
    fuori = [] if "nel foglio" in (stato.get("rimandato") or ()) else _senza_posto(stato, chiesto, "" if nome else risposta)   # l'elenco non c'e': «Marini l'ho segnato nell'elenco» non vale
    pezzi = []
    if nome:
        esempio = json.dumps({"azione": "scrivi", "file": [f"{_dove_scriverlo(stato, nome)}/{_corto(nome)}.txt"], "testo": "…"}, ensure_ascii=False)
        pezzi.append(f"L'utente ha chiesto anche «{nome}», e quel documento non c'e': nessuno strumento l'ha scritto. Scrivilo adesso, con dentro tutto quello che ha detto: pc_file_cambia {esempio}")
    elif voluti and fatti < voluti:
        pezzi.append(f"L'utente ha chiesto {voluti} documenti, e {'non ne hai scritto nessuno' if not fatti else 'ne hai scritto uno solo' if fatti == 1 else f'ne hai scritti {fatti}'}: raccontarlo nella risposta non basta. Fai adesso quelli che mancano, ognuno col suo contenuto.")
    if fuori:
        pezzi.append("Di questi documenti che hai letto non c'e' niente in quello che hai scritto:\n"
                     + "\n".join(f"- «{re.split(r'[\\/]', d)[-1]}»: {' / '.join([r.strip() for r in t.splitlines() if r.strip()][:9])[:460]}" for d, t in fuori[:10])
                     + "\nPer ognuno guarda nella richiesta dove va" + (f": nel foglio (aggiungi solo la sua riga, le altre ci sono gia') o in «{nome}»" if nome else " e mettilo li' adesso: aggiungi solo quelli che mancano, gli altri ci sono gia'")
                     + ". Se uno non ci va, dillo nella risposta col perche'.")
    return "\n".join(pezzi) + ("\nPoi rispondi." if pezzi else "")
