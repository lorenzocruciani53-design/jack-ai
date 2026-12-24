"""Le scadenze dei progetti (24/12/2026): il codice le trova nei file e nelle parole della persona, e Jack avvisa da solo (proattivo.py)
tre giorni prima e il giorno prima, anche a pagina chiusa. Niente AI: una scadenza c'e' solo se accanto alla data c'e' scritto che lo e'.

Stanno nella riga del progetto (_scadenze) e, solo la data e l'id, in quella della persona (_progetti_scadenze): chi manda gli avvisi non deve
aprire tutti i progetti di tutti. Prima di avvisare si guarda sempre il progetto vero: eliminato, bloccato col PIN o gia' fatta, niente avviso."""
from __future__ import annotations

import hashlib
import re
from datetime import date, timedelta

from . import preferenze, progetti_vivi as vivi, storage

QUANTE = 20
# La parola che fa di una data una scadenza sta subito prima (o, in poche lingue, subito dopo).
_PRIMA = re.compile(r"""(?ix)(?:
    \b(?:entro|scade(?:nza|nno)?|termine(?:\ ultimo)?|ultimo\ giorno|(?:valid[oaie]|iscrizioni|offerta|quota|prezzo|prevendita|domande?)\b[^.;\n]{0,28}\bfino\ (?:al|all['’])|non\ oltre)\b
  | \b(?:deadline|due|expires?|expiry|no\ later\ than|valid\ (?:until|through|till)|(?:submit|pay|reply|register|sign|book|apply|confirm|deliver(?:ed)?|return)\b[^.;\n]{0,24}\bby)\b
  | \b(?:antes\ del|vence|fecha\ límite|plazo|hasta\ el)\b | \b(?:avant\ le|au\ plus\ tard|date\ limite|expire)\b | \b(?:bis\ (?:zum|spätestens)|spätestens|frist|fällig)\b | \b(?:até|prazo|data\ limite)\b
  )[\s:]*(?:(?:il|lo|la|le|l['’]|al|all['’]|the|on|del|el|le|am|zum|o|a|venerdì|lunedì|martedì|mercoledì|giovedì|sabato|domenica|(?:mon|tues|wednes|thurs|fri|satur|sun)day|giorno|per|di|iscrizion[ei]|domande|pagamento|consegna|saldo|acconto|scadenza),?[\s:]*){0,4}$""")
_NON_E = re.compile(r"(?i)\b(?:scadut[oaie]|pagat[oaie]|fatt[oaie]|già (?:consegnat|inviat|firmat|mandat)[oaie]|paid|done|completed?|garanzia|warranty)\b")


def trova(fonti: list, oggi: date) -> list[dict]:
    """Le scadenze da oggi in poi, dalla piu' vicina: {id, data, testo, da}."""
    from . import progetti_controllo as controllo
    fuori: dict[tuple, dict] = {}
    for f in fonti:
        if len(f.testo) > 400_000:
            continue
        for riga in re.split(r"\n|(?<=[a-zà-ú€)])[.;]\s+(?=[A-ZÀ-Ú])", f.testo):
            riga = " ".join(riga.split())
            if not 6 <= len(riga) <= 2000 or _NON_E.search(riga):
                continue
            for forma, leggi in controllo._DATE[:5]:
                for m in forma.finditer(riga):
                    g, mese, anno = leggi(m)
                    if not (1 <= mese <= 12 and 1 <= g <= 31) or not _PRIMA.search(riga[:m.start()]):
                        continue
                    if anno:
                        quando = controllo._data(f"{anno:04d}-{mese:02d}-{g:02d}")
                    else:  # senza anno: la prossima volta che capita, se non e' troppo lontana
                        quando = next((d for a in (oggi.year, oggi.year + 1) if (d := controllo._data(f"{a:04d}-{mese:02d}-{g:02d}")) and d >= oggi), None)
                        quando = quando if quando and (quando - oggi).days <= 240 else None
                    if not quando or quando < oggi or (quando - oggi).days > 1100:
                        continue
                    testo = riga if len(riga) <= 140 else "…" + riga[max(0, m.start() - 90):m.end() + 30].strip() + "…"
                    chiave = (quando, f.sigla if len(riga) > 140 else "", vivi._chiave(testo))
                    if (quando, f.sigla) not in {(k[0], v["_s"]) for k, v in fuori.items() if vivi._chiave(v["testo"]) == chiave[2]}:
                        fuori.setdefault(chiave, {"id": hashlib.sha256(f"{quando}|{chiave[2]}".encode()).hexdigest()[:10], "data": quando.isoformat(), "testo": testo, "da": f.nome if f.che == "file" else "", "_s": f.sigla})
    tutte = sorted(fuori.values(), key=lambda s: (s["data"], s["testo"]))
    return [{k: v for k, v in s.items() if k != "_s"} for s in tutte[:QUANTE]]


def salva(user: str, pid: str, tutte: list[dict]) -> None:
    """Le scadenze del progetto, meno quelle che la persona ha tolto; e l'indice da cui partono gli avvisi."""
    def dentro(d: dict) -> None:
        via = set(d.get("_scadenze_via") or [])
        d["_scadenze"] = [s for s in tutte if s["id"] not in via]
    if vivi.leggi(pid).get("_scadenze") or tutte:
        vivi.cambia(pid, dentro)
    _indice(user, pid)


def _indice(user: str, pid: str) -> None:
    righe = [[s["data"], s["id"]] for s in vivi.leggi(pid).get("_scadenze") or []]

    def dentro(dati: dict) -> None:
        indice = {k: v for k, v in (dati.get("_progetti_scadenze") or {}).items() if k != pid}
        if righe:
            indice[pid] = righe
        if indice or "_progetti_scadenze" in dati:
            dati["_progetti_scadenze"] = dict(list(indice.items())[-300:])
    if righe or pid in (preferenze.interni(user).get("_progetti_scadenze") or {}):
        preferenze.aggiorna_interni(user, dentro)


def fatta(user: str, pid: str, sid: str) -> None:
    """Tolta dalla persona: non torna, nemmeno al prossimo controllo."""
    def dentro(d: dict) -> None:
        d["_scadenze"] = [s for s in d.get("_scadenze") or [] if s["id"] != sid]
        d["_scadenze_via"] = [*(d.get("_scadenze_via") or []), sid][-100:]
    vivi.cambia(pid, dentro)
    _indice(user, pid)


def da_dire(user: str, interni: dict, oggi: date, gia: set[str]) -> dict | None:
    """La scadenza piu' vicina di cui non si e' ancora avvisato: {pid, progetto, testo, giorni, segno}. Tre giorni prima (o due, se quel giorno
    c'era altro da dire) e il giorno prima (o il giorno stesso)."""
    vicine = []
    for pid, righe in (interni.get("_progetti_scadenze") or {}).items():
        for iso, sid in righe:
            giorni = (date.fromisoformat(iso) - oggi).days
            if 0 <= giorni <= 3:
                segno = hashlib.sha256(f"scadenza|{pid}|{sid}|{'uno' if giorni <= 1 else 'tre'}".encode()).hexdigest()[:12]
                if segno not in gia:
                    vicine.append((giorni, pid, sid, segno))
    for giorni, pid, sid, segno in sorted(vicine):
        p = storage.ottieni_progetto(user, pid)
        if not p or p.get("locked"):  # eliminato, o col PIN: in una notifica non se ne parla
            continue
        s = next((s for s in vivi.leggi(pid).get("_scadenze") or [] if s["id"] == sid), None)
        if s:
            return {"pid": pid, "progetto": p["name"], "testo": s["testo"], "giorni": giorni, "segno": segno}
    return None
