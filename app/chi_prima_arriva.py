"""«Ho dieci posti, e vanno a chi ha scritto prima»: le iscrizioni arrivate per mail (2/1/2027).

Con un'AI vera, due volte su due: undici persone in dieci posti, dentro chi aveva disdetto, e in lista d'attesa una che aveva scritto il 29 mentre entravano quelli del 31. Le date sono nelle mail salvate: l'ordine lo fa il programma.
- disdette(mm):                chi ha scritto che non viene piu', e quando;
- fermo(stato, a, chiesto):    prima di creare il foglio con chi viene e chi aspetta. Una volta sola, con la fila gia' contata; la stessa chiamata ripetuta passa.
Chi e' iscritto lo decide l'AI (una mail per il corso di febbraio non conta): qui si guardano solo quelli che ha messo nei due fogli. Solo regole, sta sul server."""
from __future__ import annotations

import datetime
import re

from . import lasciale_fuori
from .numeri_di_registro import _giorno
from .quale_riga import liscio

_PRIMA = re.compile(r"\bchi (?:mi |ci )?(?:ha|abbia|avra) (?:scritto|prenotato|risposto|chiesto|chiamato|mandato) (?:per )?prim[aoi]\b|\bchi (?:prima )?(?:arriva|scrive|prenota|risponde) (?:per )?prim[aoi]\b|\bchi prima arriva\b|\bin ordine (?:di|d') ?(?:arrivo|prenotazione|iscrizione|richiesta|data)\b|"
                    r"\b(?:ai|i) primi\b|\bfirst come\b|\bin order of arrival\b")
_NON_VIENE = re.compile(r"\bnon (?:posso|possiamo|riesco|riusciamo|potro|potremo|ce la (?:faccio|facciamo))(?: piu| proprio| purtroppo){0,2}(?: a)? (?:venire|esserci|partecipare|essere (?:li|dei vostri|presente))\b|\bnon (?:vengo|veniamo|ci siamo|ci sono|ci saro|ci saremo) piu\b|"
                        r"\b(?:devo|dobbiamo|sono costrett[oa] a|siamo costretti a) (?:rinunciare|disdire|annullare|cancellare)\b|\b(?:disdico|disdiciamo|rinuncio|rinunciamo)\b|\b(?:annull|cancell)\w{1,5} (?:pure )?(?:la mia|il mio|la nostra|il nostro|l'iscrizione|la prenotazione)\b|"
                        r"\b(?:lascio|lasciamo|libero|liberiamo) (?:il (?:mio |nostro )?posto|i (?:nostri )?posti)\b|\b(?:can't|cannot|won't be able to) (?:come|make it|attend)\b")
_SI_ISCRIVE = re.compile(r"\b(?:mi iscriv\w*|ci iscriv\w*|iscrivimi|vorre\w+ (?:venire|partecipare|iscriver\w+)|mi (?:tieni|segni|metti)|ci (?:tieni|segni|metti)|prenot[oa]\w*|contate su di me|ci sono il)\b")   # «il 20 non posso venire, ma per il 23 mi iscrivo»
_SE = re.compile(r"\b(?:se|qualora|nel caso|caso mai|casomai|if)\b[^.!?\n]{0,40}$")


def _piano(t) -> str:
    return re.sub(r"[ \t]+", " ", liscio(str(t or "")[:20_000])).replace("piu'", "piu").replace("e' ", "e ").replace("pero'", "pero").replace("saro'", "saro").replace("potro'", "potro")


def _nome(t) -> frozenset:
    return frozenset(x for x in re.findall(r"[^\W\d_]+", liscio(re.sub(r"\([^)]{0,80}\)|<[^>]{0,120}>", " ", str(t or "")[:200]))) if len(x) > 1)


def mail(letti) -> list[dict]:
    fuori = []
    for t in list((letti or {}).values())[:200]:
        t = str(t)
        if "MAIL SALVATA" not in t[:200]:
            continue
        testa, _s, corpo = t[:60_000].partition("\n\n")
        da, data = re.search(r"(?m)^\s*Da: ([^\n]{2,200})$", testa), re.search(r"(?m)^\s*Data: (\d{1,2})/(\d{1,2})/(\d{4})(?:,? (\d{1,2}):(\d\d))?", testa)
        if not da or not data:
            continue
        try:
            quando = datetime.datetime(int(data[3]), int(data[2]), int(data[1]), int(data[4] or 0), int(data[5] or 0))
        except ValueError:
            continue
        sue = re.split(r"(?m)^\s*(?:>|Il giorno .{5,80} ha scritto:|Da: |-{3,}\s*Messaggio)", corpo)[0]   # la risposta, non quello a cui risponde
        fuori.append({"detto": " ".join(re.sub(r"<[^>]*>|[\"']", "", da[1]).split())[:60] or da[1].strip("<> ")[:60], "chi": _nome(da[1]) or _nome(da[1].split("@")[0].replace(".", " ")), "quando": quando, "testo": _piano(sue),
                      "da": m_[0] if (m_ := re.search(r"[^\s<>\"',;]{1,64}@[^\s<>\"',;]{1,90}", da[1].lower())) else ""})
    return sorted(fuori, key=lambda m: m["quando"])


def disdette(mm: list[dict]) -> list[tuple[frozenset, datetime.datetime]]:
    """Chi ha scritto che non viene, se dopo non ha scritto altro."""
    fuori = []
    for i, m in enumerate(mm):
        if not _SI_ISCRIVE.search(m["testo"]) and any(not _SE.search(m["testo"][:x.start()]) for x in _NON_VIENE.finditer(m["testo"])) and not any(d["chi"] == m["chi"] for d in mm[i + 1:]):
            fuori.append((m["chi"], m["quando"]))
    return fuori


def _quante(v) -> int | None:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return int(v)
    return int(m[1]) if (m := re.match(r"\s*(\d{1,2})(?![\d/.:-])", str(v or ""))) else None


def _righe(testa: list[str], righe: list[list]) -> list[dict] | None:
    persone = [k for k, t in enumerate(testa) if lasciale_fuori._PERSONE.fullmatch(liscio(t))]
    nomi = [k for k, t in enumerate(testa) if re.match(r"(?:nom[ei]|cognome|chi|iscritt|partecipant|person[ae]\b|name)", liscio(t)) and k not in persone[:1]]
    date = [k for k, t in enumerate(testa) if re.search(r"\b(?:data|arrivat|ricevut|scritto|iscrizione|quando|date)", liscio(t))]
    if not nomi or len(persone) > 1:
        return None
    fuori = []
    for r in righe:
        chi = " ".join(str(r[k]) for k in nomi[:2] if k < len(r) and isinstance(r[k], str))
        if not _nome(chi) or lasciale_fuori._TOTALE.match(liscio(chi)):
            continue
        g = next((g for k in date if k < len(r) and (g := _giorno(str(r[k] or "").split(",")[0].split(" ")[0]))), None)
        fuori.append({"chi": " ".join(chi.split())[:60], "nome": _nome(chi), "quante": _quante(r[persone[0]]) if persone and persone[0] < len(r) else 1 if not persone else None, "quando": datetime.datetime(g.year, g.month, g.day) if g else None, "ora": False})
    return fuori


def fermo(stato: dict, a: dict, chiesto) -> str:
    if not isinstance(a, dict) or len(gia := stato.setdefault("chi_prima_detto", [])) >= 2 or (questa := repr(a.get("fogli"))[:60_000]) in gia or not (piano := lasciale_fuori._piatto(chiesto)) or not _PRIMA.search(piano):
        return ""
    detti = {int(m[1] or m[2]) for m in lasciale_fuori._POSTI.finditer(piano)}
    tt = lasciale_fuori.tabelle(a, 1)
    if len(detti) != 1 or not tt or not isinstance(a.get("fogli"), list) or len(a["fogli"]) < 2:
        return ""
    posti = detti.pop()
    attesa = [x for x in tt if re.search(r"attes|riserv|waiting", liscio(x[0]))]
    if not attesa:   # il foglio della lista d'attesa c'e', e l'ha lasciato vuoto: in dieci posti ne aveva messi tredici (2/1/2027)
        attesa = [(str(f.get("nome")), ["Nome"], []) for f in a.get("fogli") or [] if isinstance(f, dict) and re.search(r"attes|riserv|waiting", liscio(str(f.get("nome") or "")))]
        tt = [*tt, *attesa]
    dentro = [x for x in tt if not lasciale_fuori._ALTRO_FOGLIO.search(liscio(x[0])) and _righe(x[1], x[2])]
    if len(attesa) != 1 or len(dentro) != 1:
        return ""
    mm = mail(stato.get("documenti_letti"))
    vengono, aspettano = _righe(*dentro[0][1:]) or [], _righe(*attesa[0][1:]) or []
    omonimi: dict[frozenset, list] = {}   # due persone con lo stesso nome, da due indirizzi: nonno e nipote (2/1/2027: ne faceva una sola)
    for m in mm:
        omonimi.setdefault(m["chi"], {}).setdefault(m["da"], m["quando"])
    omonimi = {chi: sorted(da.values()) for chi, da in omonimi.items() if len(da) > 1}
    if omonimi and any(chi in omonimi for chi, _q in disdette(mm)):   # quale dei due ha disdetto?
        return ""
    for r in (*vengono, *aspettano):
        if r["nome"] in omonimi:
            r["quando"], r["ora"] = omonimi[r["nome"]].pop(0) if omonimi[r["nome"]] else None, True
            continue
        sue = [m["quando"] for m in mm if m["chi"] and (m["chi"] <= r["nome"] or r["nome"] <= m["chi"])]
        if sue:
            r["quando"], r["ora"] = sue[0], True
    doppi = []
    for elenco in (vengono, aspettano):   # «Nadia Pozzi» e «Nadia Pozzi (seconda mail)»: e' una persona sola
        for r in list(elenco):
            altro = next((x for x in (*vengono, *aspettano) if x is not r and x["nome"] == r["nome"]), None) if r["ora"] and r["nome"] not in omonimi else None
            if altro:
                elenco.remove(r)
                altro["quante"], altro["chi"] = max(altro["quante"] or 1, r["quante"] or 1), min(altro["chi"], r["chi"], key=len)
                doppi.append(altro["chi"])
    disdetti = {chi for chi, _q in disdette(mm)}
    via = [r for r in (*vengono, *aspettano) for chi in disdetti if chi and (chi <= r["nome"] or r["nome"] <= chi)]
    tutti = [r for r in (*vengono, *aspettano) if r not in via]
    if not tutti or any(r["quando"] is None or r["quante"] is None or r["quante"] < 1 for r in tutti):
        return ""
    conta = sum(r["quante"] for r in vengono if r not in via)
    prima = lambda x, y: x["quando"] < y["quando"] if x["ora"] and y["ora"] else x["quando"].date() < y["quando"].date()  # noqa: E731
    saltati = [(w, v) for w in aspettano if w not in via for v in vengono if v not in via and prima(w, v) and w["quante"] <= v["quante"]]
    liberi = [w for w in aspettano if w not in via and w["quante"] <= posti - conta]
    if not doppi and not via and conta <= posti and not saltati and not liberi:
        return ""
    gia.append(questa)
    mancano = list(dict.fromkeys(f"{m['detto']} ({m['quando']:%d/%m, %H:%M})" for m in mm if m["chi"] and not any(m["chi"] <= r["nome"] or r["nome"] <= m["chi"] for r in (*tutti, *via)) and m["chi"] not in disdetti))
    fila, entrano, restano, pieno = 0, [], [], False
    for r in sorted(tutti, key=lambda r: (r["quando"], not r["ora"])):
        pieno = pieno or fila + r["quante"] > posti
        quando = r["quando"].strftime("%d/%m, %H:%M" if r["ora"] else "%d/%m")
        if pieno:
            restano.append(f"{r['chi']} ({quando}, {r['quante']})")
            continue
        fila += r["quante"]
        entrano.append(f"{r['chi']} ({quando}, {r['quante']}: fanno {fila})")
    return ("NON CREATO ANCORA: i posti vanno in ordine di arrivo, e cosi' non torna" + (f". Ha disdetto, e non va in nessuno dei due fogli: {', '.join(dict.fromkeys(r['chi'] for r in via))}" if via else "")
            + (f". C'e' due volte, ed e' una persona sola: {', '.join(dict.fromkeys(doppi))}" if doppi else "") + (f". Nel foglio «{dentro[0][0]}» ci sono {conta} posti, e sono {posti}" if conta > posti else "") + (f". {saltati[0][0]['chi']} ha scritto prima di {saltati[0][1]['chi']}, e aspetta" if saltati else f". In «{dentro[0][0]}» i posti presi sono {conta} su {posti}, e per {liberi[0]['chi']} c'e' posto" if liberi and not via and not doppi else "")
            + f". La fila, contata da Jack dalle date: vengono {'; '.join(entrano[:80])}. In lista d'attesa: {'; '.join(restano[:80]) or 'nessuno'}. Rifai il foglio cosi', con gli stessi telefoni e le stesse note di prima, e di' gli stessi nomi nella risposta."
            + (f" Hanno scritto anche, e non sono in nessuno dei due fogli: {'; '.join(mancano[:20])}. Se uno di loro si e' iscritto a questo, mettilo nella fila al suo posto, secondo la data, e gli altri slittano." if mancano else "")
            + (f" Resta libero {posti - fila} posto: dillo." if restano and posti - fila == 1 else ""))
