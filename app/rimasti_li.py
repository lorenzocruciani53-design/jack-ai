"""«Me le dividi in cartelle come dice lei?»: dodici foto divise, e la tredicesima, che nel biglietto non c'era, e' rimasta dov'era senza che nessuno lo dicesse (1/1/2027).

Chi ha chiesto di dividere una cartella crede che sia stato diviso tutto. Quali file sono rimasti li' lo sa l'app: c'erano nell'elenco, e nessuno li ha spostati.
- quali(): i nomi rimasti nella cartella divisa, dello stesso tipo di quelli spostati. [] = nessuno, o non si sa di sicuro;
- dimenticati(): nel biglietto c'e' scritto dove vanno («dalla 420 alla 424 il mare, però la 422 no»), e l'AI ha spostato solo la 420 e la 421: si spostano prima di rispondere;
- dillo(): la risposta non ne parla: si aggiunge una riga, nella lingua dell'utente, senza un altro giro.
Solo regole. Sta sul server."""
from __future__ import annotations

import json
import re

from . import a_intervalli, estranei, fatto_lingue, per_intero

_DIVIDERE = re.compile(r"(?i)\b(?:divid|divis|suddivi|smist|organizz|ordin|riordin|sistem|separ|raggrupp|una cartella per|in cartelle|nelle cartelle|sort|split|organi[sz]e|group|aufteil|sortier|trie[rz]?\b|range|separa|clasific|organiza)")
_ELENCO = re.compile(r"\A(?:[^\n:]{1,40}: )?[^\n]{1,400}: (?:\d{1,5} cartell[ae], )(\d{1,5}) file\.?\s*$", re.M)
_VOCE = re.compile(r"(?m)^- ([^\n/]{1,200}?\.[A-Za-z0-9]{1,5}) — ")
_SPOSTATI = re.compile(r"\A(?:[^\n:]{1,40}: )?(?:Spostat[oi]|Copiat[oi]) in ")
_NEL_CESTINO = re.compile(r"\A(?:[^\n:]{1,40}: )?Nel cestino")
_DICE = {"it": ("«{}» non l'ho messo in nessuna cartella: è rimasto dov'era.", "{} non li ho messi in nessuna cartella: sono rimasti dov'erano."), "en": ("I didn't put “{}” in any folder: it's still where it was.", "I didn't put {} in any folder: they're still where they were."),
         "de": ("«{}» habe ich in keinen Ordner gelegt: Die Datei ist noch dort, wo sie war.", "{} habe ich in keinen Ordner gelegt: Sie sind noch dort, wo sie waren."), "fr": ("Je n'ai rangé «{}» dans aucun dossier : il est resté à sa place.", "Je n'ai rangé {} dans aucun dossier : ils sont restés à leur place."),
         "es": ("No he puesto «{}» en ninguna carpeta: sigue donde estaba.", "No he puesto {} en ninguna carpeta: siguen donde estaban."), "pt": ("Não pus «{}» em nenhuma pasta: continua onde estava.", "Não pus {} em nenhuma pasta: continuam onde estavam.")}
_CHIEDE_IN_FONDO = re.compile(r"(?<=[.!:\n])[^.!?\n]{1,300}\?\Z")
_TANTI = 6


def _corto(x) -> str:
    return re.split(r"[\\/]+", str(x or "").strip().rstrip("\\/"))[-1].lower()


def _passi(stato: dict) -> list[tuple[str, dict, str]]:
    esiti = {m.get("tool_call_id"): str(per_intero.di(m.get("content")) or "") for m in stato.get("messages") or [] if m.get("role") == "tool"}
    fuori = []
    for m in stato.get("messages") or []:
        for c in m.get("tool_calls") or []:
            f = c.get("function") or {}
            if c.get("id") not in esiti or not str(f.get("name") or "").startswith("pc_file"):
                continue
            try:
                a = json.loads(f.get("arguments") or "{}")
            except (ValueError, TypeError, RecursionError):
                continue
            if isinstance(a, dict):
                fuori.append((str(a.get("azione") or ""), a, esiti[c["id"]]))
    return fuori


def quali(stato: dict) -> list[str]:
    return (_diviso(stato) or ([],))[0]


def _diviso(stato: dict) -> tuple[list[str], list[str], str, dict] | None:
    """(rimasti, tutti quelli dell'elenco, la cartella, {dove: quali}). None = non ha diviso niente, o non si sa di sicuro."""
    if not _DIVIDERE.search(str(estranei.intera(stato) or "")[:4000]):
        return None
    elenchi, via, dove, interi = {}, {}, {}, {}
    for azione, a, esito in _passi(stato):
        cartella = _corto(a.get("cartella"))
        if azione == "elenca" and not a.get("cerca") and cartella not in elenchi and (m := _ELENCO.search(esito[:1200])):
            nomi = _VOCE.findall(esito)
            if len(nomi) == int(m[1]):   # un elenco a meta' non dice chi manca
                elenchi[cartella] = nomi
        elif _SPOSTATI.match(esito) or _NEL_CESTINO.match(esito):
            file = a.get("file")
            file = file if isinstance(file, list) else [file]
            if not cartella and len(case := {_corto(re.split(r"[\\/][^\\/]*$", str(f))[0]) for f in file if re.search(r"[\\/]", str(f))}) == 1:
                cartella = case.pop()
            if any(not isinstance(f, str) or re.search(r"[*?]", f) for f in file):
                return None   # «*.jpg»: quali erano lo sa il computer
            via.setdefault(cartella, set()).update(_corto(f) for f in file)
            if _SPOSTATI.match(esito):
                dove.setdefault(cartella, {}).setdefault(_corto(a.get("in")), []).extend(file)
                interi[_corto(a.get("in"))], interi[cartella] = str(a.get("in") or ""), str(a.get("cartella") or "")
        elif azione not in ("elenca", "leggi", "cerca", "confronta") and not re.match(r"\s{0,9}(?:[^\n:]{1,40}: )?(?:Errore|NON |FERMATO|(?:Sono|E'|Era|Erano) gi[aà])", esito):   # «sono già in Mare»: li aveva già messi l'app
            return None   # rinominati, zippati, annullati: i nomi di prima non valgono piu'
    if len(dove) != 1:
        return None
    cartella, gruppi = next(iter(dove.items()))
    spostati = [f for g in gruppi.values() for f in g]
    if len(gruppi) < 2 or len(spostati) < 4 or cartella not in elenchi or cartella in gruppi:
        return None
    tipi = {f.rsplit(".", 1)[-1].lower() for f in spostati if "." in str(f)}
    return ([n for n in elenchi[cartella] if n.lower() not in via[cartella] and n.rsplit(".", 1)[-1].lower() in tipi], elenchi[cartella], interi.get(cartella, ""),
            {interi.get(g) or g: file for g, file in gruppi.items()})


_FRA = re.compile(r"(?i)\b(?:dall[ao]|dal|da|from|fra|tra)\s(?:(?:la|il|numero|n\.?|foto|img_?)\s?){0,2}(\d{1,6})\s(?:(?:fino|sino)\s)?(?:all[ao]|al|ad?|to|e(?:\sla)?|through)\s(?:(?:la|il|numero|n\.?|foto|img_?)\s?){0,2}(\d{1,6})(?!\d)|(?<![\d/.])(\d{2,6})\s?[-–]\s?(\d{2,6})(?![\d/])")
_NO = re.compile(r"(?i)\b(?:tranne|eccetto|meno|salvo|esclus[oaie]|a parte|non|not|except)\s(?:per\s)?(?:(?:la|il|le|i|foto|the)\s){0,2}(\d{2,6}(?:\s?(?:,|e|ed|and)\s?(?:(?:la|il|foto)\s)?\d{2,6}){0,12})|"
                 r"((?:\d{2,6}\s?(?:,|e|ed|and)\s?(?:(?:la|il|foto)\s)?){0,12}\d{2,6})\s(?:no\b|non c['’]entra|esclus[oaie]\b)")


def _numero(nome: str) -> int | None:
    """«IMG_0423.jpg» → 423; «IMG_0421 (1).jpg» → 421."""
    cifre = re.findall(r"\d{2,6}", re.sub(r"\s?\(\d{1,2}\)$", "", str(nome).rsplit(".", 1)[0]))
    return int(cifre[-1]) if cifre else None


def _della_riga(riga: str) -> tuple[set[int], set[int]]:
    """I numeri di cui parla una riga, coi tratti «dalla 420 alla 424» contati per intero: (quelli che dice, quelli che stanno solo dentro a un tratto)."""
    esclusi = {int(x) for m in _NO.finditer(riga) for x in re.findall(r"\d{2,6}", m[1] or m[2])}
    detti, dentro, resto = set(), set(), riga
    for m in _FRA.finditer(riga):
        a, b = (int(m[1]), int(m[2])) if m[1] else (int(m[3]), int(m[4]))
        if a < b <= a + 300:
            dentro |= set(range(a, b + 1))
            resto = resto.replace(m[0], " ")
    detti = {int(x) for x in re.findall(r"(?<![\d/.,:])\d{2,6}(?![\d/:]|[.,]\d)", resto)}
    return detti - esclusi, dentro - esclusi


def dimenticati(stato: dict) -> str:
    """Rimasti li', e nel biglietto (o nella richiesta) c'e' scritto dove vanno. "" = niente da spostare."""
    if not (diviso := _diviso(stato)) or not diviso[0]:
        return ""
    fuori, tutti, cartella, gruppi = diviso
    if (o := stato.get("in_ordine") or {}).get("decisa"):   # «la 0008 è mossa e non la uso»: lasciata li' apposta (1/1/2027)
        fuori = [n for n in fuori if n not in (o.get("fermi") or ())]
    numeri = {n: _numero(n) for n in tutti}
    if len({x for x in numeri.values() if x is not None}) < 4:
        return ""
    andati = {_corto(f): dove for dove, file in gruppi.items() for f in file}
    testi = [str(estranei.intera(stato) or "")[:6000], *(str(t)[:20_000] for t in (stato.get("documenti_letti") or {}).values())]
    da_fare = {}   # (dove, la riga) → quali
    for riga in (r.strip() for t in testi for r in re.split(r"[\n;]", t)):
        if not riga or len(riga) > 400 or len(re.findall(r"\d{2,6}", riga)) > 40:
            continue
        detti, dentro = _della_riga(riga)
        scartati = {n for r in a_intervalli.intervalli(riga) or [] for n in r["senza"]}   # «la 0008 è mossa e non la uso»
        detti, dentro = detti - scartati, dentro - scartati
        suoi = [n for n in tutti if numeri[n] is not None and numeri[n] in detti | dentro]
        posti = [andati[n.lower()] for n in suoi if n.lower() in andati]
        if not posti or len(set(posti)) != 1 or dentro and not {min(dentro), max(dentro)} & set(numeri.values()):   # le altre di quella riga sono finite tutte nella stessa cartella
            continue
        if restano := [n for n in suoi if n in fuori]:
            da_fare.setdefault((posti[0], riga), []).extend(restano)
    visti = [n for file in da_fare.values() for n in file]
    if not da_fare or len(visti) != len(set(visti)):   # due righe che dicono due posti diversi
        return ""
    pezzi = []
    for (dove, riga), file in list(da_fare.items())[:4]:
        pezzi.append(f"{', '.join(f'«{n}»' for n in file[:20])}: c'e' scritto «{riga[:200]}», e le altre di quella riga le hai messe in «{dove}». Chiama pc_file_cambia con "
                     + json.dumps({"azione": "sposta", "file": file[:60], "cartella": cartella, "in": dove}, ensure_ascii=False))
    return ("Questi file sono rimasti dov'erano, ma dove vanno c'e' scritto: «dalla 10 alla 14» vuol dire anche 11, 12 e 13.\n- " + "\n- ".join(pezzi)
            + "\nSe uno e' uguale a un altro gia' spostato ed e' da togliere, lascialo. Poi rispondi raccontando tutto quello che hai fatto.")


_LO_SA_GIA = re.compile(r"(?i)\blasci(?:a|al[oaie]|are|arl[oaie])\b(?!\s(?:perdere|stare))|\bnon (?:toccar|spostar|muover)\w*|\bsolo quell[ei]\b|\b(?:leave|don['’]?t (?:touch|move)|only those)\b")
_L_HA_DETTO = re.compile(r"(?i)\b(?:l['’]altr[oa]|le altre|gli altri)\b[^.\n]{0,40}\b(?:non|rimast\w|restan\w|lasciat\w|dov['’]\w+)\b|\b(?:è|sono) rimast\w\b|\bho lasciat\w\b")


def dillo(stato: dict, risposta):
    if not isinstance(risposta, str) or len(risposta) < 20 or stato.get("detto_no"):
        return risposta
    if _LO_SA_GIA.search(str(estranei.intera(stato) or "")[:4000]) or _L_HA_DETTO.search(risposta):   # «quella del gatto lasciala lì», e dirglielo suona come un rimprovero
        return risposta
    muti = [n for n in quali(stato) if not re.search(rf"(?i)(?<!\w){re.escape(n.rsplit('.', 1)[0])}(?!\w)", risposta)]
    lingua = fatto_lingue.lingua(estranei.intera(stato)) if muti else ""
    if not muti or len(muti) > _TANTI or lingua not in _DICE:
        return risposta
    uno, tanti = _DICE[lingua]
    riga = uno.format(muti[0]) if len(muti) == 1 else tanti.format(", ".join(f"«{n}»" for n in muti))
    prima, chiede = risposta.rstrip(), ""
    if (m := _CHIEDE_IN_FONDO.search(prima)) and m.start():
        prima, chiede = prima[:m.start()].rstrip(), "\n\n" + m[0].strip()
    return prima + "\n\n" + riga + chiede
