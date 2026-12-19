"""Il registro di Jack (il «secondo cervello»): spese, allenamenti, abitudini, peso, letture... ogni voce ha data,
categoria, descrizione e, se c'e', un valore con la sua unita'. Jack le scrive quando gliele dici (anche leggendo
la foto di uno scontrino) e le rilegge con totali e confronti tra i mesi, cosi' si accorge dell'andamento.

Sta in un posto a parte (la tabella dei file, con un identificativo fisso per utente), non con le preferenze che
si leggono a ogni messaggio: un registro lungo non rallenta mai la chat. Si cancella con l'account."""
from __future__ import annotations

import hashlib
import json
import re
import threading
import uuid
from collections import defaultdict
from datetime import date, datetime, timedelta

from . import media

MAX_VOCI = 5000
_serratura = threading.Lock()
_TIPO = "application/json"


def _oggi() -> date:
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("Europe/Rome")).date()
    except Exception:
        return date.today()


def _id(username: str) -> str:
    return "reg" + hashlib.sha256(username.strip().lower().encode()).hexdigest()[:40]


def tutte(username: str) -> list[dict]:
    if not username:
        return []
    trovato = media._ottieni_backend().ottieni(_id(username))
    if not trovato:
        return []
    try:
        voci = json.loads(trovato[1].decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return []
    return [v for v in voci if isinstance(v, dict)] if isinstance(voci, list) else []


def _scrivi(username: str, voci: list[dict]) -> None:
    dati = json.dumps(voci[-MAX_VOCI:], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    media._ottieni_backend().salva(username, _TIPO, dati, media_id=_id(username))


def _data(valore) -> str:
    t = str(valore or "").strip().lower()
    oggi = _oggi()
    if t in ("", "oggi"):
        return oggi.isoformat()
    if t == "ieri":
        return (oggi - timedelta(days=1)).isoformat()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", t) or None
    if m:
        a, me, g = int(m[1]), int(m[2]), int(m[3])
    else:
        m = re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{2,4}))?", t)
        if not m:
            raise ValueError(f"Data non valida: «{valore}» (scrivi AAAA-MM-GG)")
        g, me = int(m[1]), int(m[2])
        a = int(m[3]) if m[3] else oggi.year
        a += 2000 if a < 100 else 0
    try:
        return date(a, me, g).isoformat()
    except ValueError:
        raise ValueError(f"Data non valida: «{valore}»") from None


def _valore(v):
    if v is None or v == "":
        return None
    if isinstance(v, bool):
        raise ValueError("Valore non valido")
    if isinstance(v, (int, float)):
        return round(float(v), 4)
    t = str(v).strip().replace("€", "").replace(" ", "")
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", t):
        t = t.replace(".", "").replace(",", ".")
    t = t.replace(",", ".")
    try:
        return round(float(t), 4)
    except ValueError:
        raise ValueError(f"Valore non numerico: «{v}»") from None


def aggiungi(username: str, voci: list) -> list[dict]:
    """Aggiunge una o piu' voci (es. le righe di uno scontrino). ValueError se qualcosa non va: niente a meta'."""
    if not username:
        raise ValueError("Serve un account per tenere il registro.")
    nuove = []
    for v in (voci if isinstance(voci, list) else [voci])[:100]:
        if not isinstance(v, dict):
            continue
        categoria = re.sub(r"\s+", " ", str(v.get("categoria") or "").strip().lower())[:40]
        descrizione = re.sub(r"\s+", " ", str(v.get("descrizione") or "").strip())[:200]
        if not categoria:
            raise ValueError("Ogni voce ha bisogno di una categoria (es. spese, allenamenti, peso).")
        nuove.append({"id": uuid.uuid4().hex[:8], "data": _data(v.get("data")), "categoria": categoria,
                      "descrizione": descrizione, "valore": _valore(v.get("valore")),
                      "unita": str(v.get("unita") or "").strip()[:12]})
    if not nuove:
        raise ValueError("Nessuna voce da registrare.")
    with _serratura:
        voci_ora = tutte(username) + nuove
        voci_ora.sort(key=lambda x: x.get("data", ""))
        _scrivi(username, voci_ora)
    try:  # la prima spesa accende il resoconto del primo del mese (app/quotidiano.py)
        from . import quotidiano
        if any(quotidiano._e_spesa(v) for v in nuove):
            quotidiano.prepara_resoconto(username)
    except Exception:  # noqa: BLE001 - il registro e' salvato comunque
        pass
    return nuove


def elimina(username: str, ids: list | None = None, categoria: str = "") -> int:
    ids = {str(i).strip() for i in (ids or []) if str(i).strip()}
    categoria = str(categoria or "").strip().lower()
    if not ids and not categoria:
        return 0
    with _serratura:
        prima = tutte(username)
        dopo = [v for v in prima if v.get("id") not in ids and not (categoria and v.get("categoria") == categoria)]
        if len(dopo) != len(prima):
            _scrivi(username, dopo)
    return len(prima) - len(dopo)


def _numero(x: float) -> str:
    testo = f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return testo[:-3] if testo.endswith(",00") else testo


def riepilogo(username: str, categoria: str = "", da: str = "", a: str = "", cerca: str = "") -> str:
    """Il registro filtrato, in parole per il modello: voci recenti, totali per categoria, mesi a confronto."""
    voci = tutte(username)
    if not voci:
        return "Il registro e' vuoto: non c'e' ancora niente di registrato."
    categoria, cerca = str(categoria or "").strip().lower(), str(cerca or "").strip().lower()
    da_iso = _data(da) if da else ""
    a_iso = _data(a) if a else ""
    scelte = [v for v in voci
              if (not categoria or v.get("categoria") == categoria or categoria in v.get("categoria", ""))
              and (not da_iso or v.get("data", "") >= da_iso) and (not a_iso or v.get("data", "") <= a_iso)
              and (not cerca or cerca in v.get("descrizione", "").lower() or cerca in v.get("categoria", ""))]
    categorie = sorted({v.get("categoria", "") for v in voci})
    if not scelte:
        return f"Nessuna voce con questi filtri. Categorie nel registro: {', '.join(categorie)}."
    righe = [f"Voci trovate: {len(scelte)} (dal {scelte[0]['data']} al {scelte[-1]['data']}). "
             f"Categorie nel registro: {', '.join(categorie)}."]

    totali: dict[tuple, list] = defaultdict(list)
    mesi: dict[tuple, dict] = defaultdict(lambda: defaultdict(float))
    for v in scelte:
        if v.get("valore") is not None:
            chiave = (v["categoria"], v.get("unita", ""))
            totali[chiave].append(v["valore"])
            mesi[chiave][v["data"][:7]] += v["valore"]
    if totali:
        righe.append("\nTotali (solo le voci con un valore):")
        for (cat, unita), valori in sorted(totali.items()):
            u = f" {unita}" if unita else ""
            righe.append(f"- {cat}: totale {_numero(sum(valori))}{u} in {len(valori)} voci, media {_numero(sum(valori) / len(valori))}{u}, "
                         f"min {_numero(min(valori))}{u}, max {_numero(max(valori))}{u}")
            ultimi = sorted(mesi[(cat, unita)].items())[-6:]
            if len(ultimi) > 1:
                righe.append("  per mese: " + ", ".join(f"{m} {_numero(t)}{u}" for m, t in ultimi))
                (m1, t1), (m2, t2) = ultimi[-2], ultimi[-1]
                if t1:
                    righe.append(f"  {m2} rispetto a {m1}: {'+' if t2 >= t1 else ''}{_numero((t2 - t1) / abs(t1) * 100)}%"
                                 + (" (mese in corso, non ancora finito)" if m2 == _oggi().isoformat()[:7] else ""))
    righe.append(f"\nUltime voci (id tra parentesi quadre, per eliminarle){' — le prime ' + str(len(scelte) - 80) + ' omesse' if len(scelte) > 80 else ''}:")
    for v in scelte[-80:]:
        val = f": {_numero(v['valore'])}{(' ' + v['unita']) if v.get('unita') else ''}" if v.get("valore") is not None else ""
        righe.append(f"- [{v['id']}] {v['data']} · {v['categoria']} · {v.get('descrizione') or '—'}{val}")
    return "\n".join(righe)
