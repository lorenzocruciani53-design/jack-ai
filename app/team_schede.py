"""Il motore delle schede di Jack Team: un solo codice per tutti i moduli del catalogo (team_catalogo.py).

Una «scheda» e' un archivio di righe con i campi scritti nel catalogo (clienti, impianti, veicoli...). Ogni
archivio sta in un file JSON nell'archivio del Team (tabella media, intestato a «team:<id>»), con la serratura
del Team. Regole:
- livello «niente»: non vede la scheda; «usa»: legge, aggiunge e modifica, ma non vede ne' cambia i campi
  riservati e non elimina; «gestisce»: tutto, anche importare ed esportare.
- nei moduli con «propri» (per esempio i turni) chi «usa» vede solo le righe dove compare lui.
- ogni cambio finisce nel registro della scheda (chi, cosa, quando).
- le scadenze (campi data con un preavviso) diventano «Da fare oggi» e notifiche, senza AI.
"""
from __future__ import annotations

import codecs
import csv
import io
import math
import re
import uuid
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from itertools import islice

from . import argini, media, team, team_catalogo, ufficio
from .lingue import di as lingua_di
from .lingue import tr

MAX_RIGHE = 10000
MAX_CELLE = 3_000_000    # celle e a capo di un CSV da importare: oltre, solo per leggerlo ci vorrebbero minuti
RIGA_CSV = 1_000_000     # caratteri di una sua riga: e' tutta in memoria insieme
MAX_REGISTRO = 500
MAX_FOTO = 8
LIMITI_TESTO = {"testo": 300, "testo_lungo": 5000, "telefono": 40, "email": 200}

# Chi vuole sapere dei cambi (la bacheca dei Jack, in team_chat.py): funzione(team, username, evento)
ascoltatori: list = []


def _adesso() -> datetime:
    return datetime.now(timezone.utc)


def oggi_in_italia() -> date:
    """La data italiana: il server gira in UTC, e tra mezzanotte e le 2 date.today() era ancora ieri."""
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo("Europe/Rome")).date()


def _mid(tid: str, modulo: str, scheda: str) -> str:
    return f"tsch{tid}_{modulo}_{scheda}"


def definizione(modulo: str, scheda: str) -> dict:
    d = ((team_catalogo.MODULI.get(modulo) or {}).get("schede") or {}).get(scheda)
    if not d:
        raise ValueError("Scheda sconosciuta.")
    return d


def _leggi(tid: str, modulo: str, scheda: str) -> dict:
    """Attenzione: chi cambia il risultato deve farlo sotto team.serratura e poi chiamare _scrivi."""
    return media.leggi_archivio(_mid(tid, modulo, scheda), lambda: {"righe": [], "registro": []})


def _scrivi(tid: str, modulo: str, scheda: str, dati: dict) -> None:
    media.salva_archivio(team.proprietario(tid), _mid(tid, modulo, scheda), dati)


def _permesso(username: str, modulo: str, minimo: str = "usa") -> tuple[dict, str]:
    t = team.di(username)
    if not t:
        raise ValueError("Non sei in un Team.")
    liv = team.livello(t, username, modulo)
    if team.LIVELLI.index(liv) < team.LIVELLI.index(minimo):
        raise ValueError("Non hai il permesso per questo." if liv != "niente" else "Questo modulo non è tra i tuoi.")
    return t, liv


def campi_visibili(modulo: str, scheda: str, liv: str) -> list[dict]:
    return [c for c in definizione(modulo, scheda)["campi"] if liv == "gestisce" or not c.get("riservato")]


def schede_del_modulo(username: str, modulo: str) -> list[dict]:
    """Le schede del modulo con i soli campi che la persona puo' vedere (per la pagina e per Jack)."""
    t, liv = _permesso(username, modulo)
    m = team_catalogo.MODULI[modulo]
    uscita = []
    for sid, d in (m.get("schede") or {}).items():
        uscita.append({"id": sid, "nome": d["nome"], "titolo": d["titolo"], "campi": campi_visibili(modulo, sid, liv),
                       "procedure": m.get("procedure", []), "offline": bool(m.get("offline")),
                       "ripeti": [s for s in m.get("scadenze", []) if s["scheda"] == sid and s.get("ripeti_mesi")]})
    return uscita


# --- controllo dei valori --------------------------------------------------------------------------------------
def _numero(v) -> float | None:
    if v in (None, ""):
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    testo = re.sub(r"(?i)\s+eur[oi]?$", "", str(v).strip()).replace("€", "").replace(" ", "")   # «212 euro»
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", testo):  # 1.234,56
        testo = testo.replace(".", "").replace(",", ".")
    else:
        testo = testo.replace(",", ".")
    try:
        n = float(testo)
    except ValueError as exc:
        raise ValueError("non è un numero") from exc
    if not math.isfinite(n) or abs(n) > 1e15:  # «nan», «inf», «1e400»: rompono la scheda per tutti
        raise ValueError("non è un numero")
    return n


def _data(v, con_ora: bool = False) -> str:
    if v in (None, ""):
        return ""
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%dT%H:%M" if con_ora else "%Y-%m-%d")
    if isinstance(v, date):
        return v.isoformat()
    testo = str(v).strip()
    for fmt in (("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M") if con_ora else ()) + \
               ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%d.%m.%Y"):
        try:
            d = datetime.strptime(testo[:16] if "T" in testo or ":" in testo else testo, fmt)
            return d.strftime("%Y-%m-%dT%H:%M" if con_ora else "%Y-%m-%d")
        except ValueError:
            continue
    try:
        d = datetime.fromisoformat(testo)
        return d.strftime("%Y-%m-%dT%H:%M" if con_ora else "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("data non valida") from exc


def pulisci_valore(campo: dict, v, t: dict | None = None):
    """Il valore pulito per il tipo del campo. Alza ValueError con un messaggio breve se non va."""
    tipo = campo["tipo"]
    if tipo in LIMITI_TESTO:
        testo = str(v or "").strip()
        testo = testo if tipo == "testo_lungo" else " ".join(testo.split())
        testo = testo[:LIMITI_TESTO[tipo]]
        if tipo == "email" and testo and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", testo):
            raise ValueError("email non valida")
        return testo
    if tipo in ("numero", "euro"):
        n = _numero(v)
        return None if n is None else round(n, 2)
    if tipo == "data":
        return _data(v)
    if tipo == "data_ora":
        return _data(v, con_ora=True)
    if tipo == "scelta":
        testo = str(v or "").strip()
        if not testo:
            return ""
        for o in campo["opzioni"]:
            if o.lower() == testo.lower():
                return o
        raise ValueError("scelta non prevista")
    if tipo == "spunta":
        return v is True or str(v).strip().lower() in ("1", "true", "si", "sì", "x", "vero", "yes")
    if tipo == "foto":
        ids = v if isinstance(v, list) else ([v] if v else [])
        return [str(i)[:60] for i in ids if re.fullmatch(r"[A-Za-z0-9_-]{6,60}", str(i))][:MAX_FOTO]
    if tipo == "firma":
        return str(v)[:60] if v and re.fullmatch(r"[A-Za-z0-9_-]{6,60}", str(v)) else ""
    if tipo == "rif":
        return str(v or "")[:40]
    if tipo == "persona":
        u = str(v or "").strip()
        if u and t and u not in t["membri"]:
            # si accetta anche il nome visibile («Luca»)
            for m in t["membri"]:
                if team.nome_di(m).lower() == u.lower():
                    return m
            raise ValueError("persona che non è nel Team")
        return u
    return v


def _valori(t: dict, modulo: str, scheda: str, liv: str, entrata: dict, vecchi: dict | None = None) -> dict:
    """I valori nuovi uniti ai vecchi: chi «usa» non tocca i campi riservati (restano quelli di prima)."""
    risultato = dict(vecchi or {})
    errori = []
    for c in definizione(modulo, scheda)["campi"]:
        if c["id"] not in (entrata or {}):
            continue
        if c.get("riservato") and liv != "gestisce":
            continue
        try:
            risultato[c["id"]] = pulisci_valore(c, entrata[c["id"]], t)
        except ValueError as exc:
            errori.append(f"{c['nome']}: {exc}")
    for c in definizione(modulo, scheda)["campi"]:
        if c.get("obbligatorio") and risultato.get(c["id"]) in (None, "", []):
            errori.append(f"{c['nome']}: manca")
    if errori:
        raise ValueError("Controlla: " + "; ".join(errori[:4]) + ".")
    if (modulo, scheda) == ("conti", "movimenti"):
        from . import team_conti  # qui dentro: team_conti usa questo file
        team_conti.col_verso(risultato)
    return risultato


def _visibile(riga: dict, modulo: str, scheda: str, liv: str, username: str) -> dict:
    campi = {c["id"] for c in campi_visibili(modulo, scheda, liv)}
    return {"id": riga["id"], "valori": {k: v for k, v in riga["valori"].items() if k in campi},
            "creato": riga.get("creato"), "modificato": riga.get("modificato"),
            "procedure": riga.get("procedure", {})}


def _sua(riga: dict, modulo: str, username: str) -> bool:
    campo = team_catalogo.MODULI[modulo].get("propri")
    return not campo or riga["valori"].get(campo) == username


def titolo_riga(modulo: str, scheda: str, valori: dict) -> str:
    d = definizione(modulo, scheda)
    return str(valori.get(d["titolo"]) or "").strip() or "(senza nome)"


def _annota(dati: dict, username: str, cosa: str, rid: str = "") -> None:
    dati.setdefault("registro", []).append({"quando": _adesso().isoformat(timespec="seconds"), "chi": username,
                                            "cosa": cosa[:200], "riga": rid})
    del dati["registro"][:-MAX_REGISTRO]


def _avvisa(t: dict, username: str, evento: dict) -> None:
    for f in ascoltatori:
        try:
            f(t, username, evento)
        except Exception as exc:  # noqa: BLE001 - la bacheca non deve mai bloccare il lavoro
            print(f"[team_schede] ascoltatore: {exc}")


# --- lettura ---------------------------------------------------------------------------------------------------
def elenca(username: str, modulo: str, scheda: str, cerca: str = "", filtri: dict | None = None,
           da: int = 0, limite: int = 200, tetto: int = 500) -> dict:
    t, liv = _permesso(username, modulo)
    definizione(modulo, scheda)
    dati = _leggi(t["id"], modulo, scheda)
    parole = [p for p in (cerca or "").lower().split() if p]
    righe = []
    # anche il nome del cliente o della persona collegata: nella riga c'e' solo il codice, e cercando «Olmi» non usciva niente
    nomi = _etichette(t, username, modulo, scheda, dati["righe"]) if parole else {}
    for r in dati["righe"]:
        if liv != "gestisce" and not _sua(r, modulo, username):
            continue
        v = _visibile(r, modulo, scheda, liv, username)
        if parole:
            testo = " ".join(f"{x} {nomi.get(x, '')}" if isinstance(x, str) else str(x) for x in v["valori"].values() if not isinstance(x, list)).lower()
            if not all(p in testo for p in parole):
                continue
        if filtri and any(str(v["valori"].get(k, "")) != str(val) for k, val in filtri.items()):
            continue
        righe.append(v)
    righe.sort(key=lambda r: r.get("modificato") or r.get("creato") or "", reverse=True)
    totale = len(righe)
    pagina = righe[max(0, da):max(0, da) + max(1, min(limite, tetto))]
    return {"righe": pagina, "totale": totale, "etichette": _etichette(t, username, modulo, scheda, pagina), "livello": liv}


def _etichette(t: dict, username: str, modulo: str, scheda: str, righe: list[dict]) -> dict:
    """Per i campi che rimandano ad altre schede (rif) o a persone: id -> nome da mostrare."""
    uscita: dict[str, str] = {}
    for c in definizione(modulo, scheda)["campi"]:
        if c["tipo"] == "persona":
            for r in righe:
                u = r["valori"].get(c["id"])
                if u and u in t["membri"]:
                    uscita[u] = team.nome_di(u)
        elif c["tipo"] == "rif":
            cercati = {r["valori"].get(c["id"]) for r in righe} - {None, ""}
            if not cercati:
                continue
            m2, s2 = c["a"].split(".")
            if team.livello(t, username, m2) == "niente":
                continue
            for r2 in _leggi(t["id"], m2, s2)["righe"]:
                if r2["id"] in cercati:
                    uscita[r2["id"]] = titolo_riga(m2, s2, r2["valori"])
    return uscita


def scelte_rif(username: str, rif: str) -> list[dict]:
    """Le righe di un'altra scheda da scegliere in un campo «rif» (solo id e nome)."""
    modulo, _, scheda = str(rif or "").partition(".")
    t, liv = _permesso(username, modulo)
    definizione(modulo, scheda)  # solo schede del catalogo: nomi inventati non riempiono la memoria
    return sorted(({"id": r["id"], "nome": titolo_riga(modulo, scheda, r["valori"])}
                   for r in _leggi(t["id"], modulo, scheda)["righe"]
                   if liv == "gestisce" or _sua(r, modulo, username)), key=lambda x: x["nome"].lower())


def leggi_riga(username: str, modulo: str, scheda: str, rid: str) -> dict:
    t, liv = _permesso(username, modulo)
    definizione(modulo, scheda)
    for r in _leggi(t["id"], modulo, scheda)["righe"]:
        if r["id"] == rid and (liv == "gestisce" or _sua(r, modulo, username)):
            return _visibile(r, modulo, scheda, liv, username)
    raise ValueError("Questa riga non c'è più.")


# --- scrittura -------------------------------------------------------------------------------------------------
def aggiungi(username: str, modulo: str, scheda: str, valori: dict) -> dict:
    t, liv = _permesso(username, modulo)
    if not team.attivo(t):
        raise ValueError("Il Team è fermo: chi si occupa del pagamento può farlo ripartire.")
    campo_propri = team_catalogo.MODULI[modulo].get("propri")
    if campo_propri and liv != "gestisce":
        valori = {**(valori or {}), campo_propri: username}  # chi usa scrive solo per se'
    pulite = _valori(t, modulo, scheda, liv, valori)
    ora = _adesso().isoformat(timespec="seconds")
    riga = {"id": uuid.uuid4().hex[:12], "valori": pulite, "creato": ora, "creato_da": username,
            "modificato": ora, "modificato_da": username}
    with team.serratura(t["id"]):
        dati = _leggi(t["id"], modulo, scheda)
        if len(dati["righe"]) >= MAX_RIGHE:
            raise ValueError(f"Questa scheda è piena ({MAX_RIGHE} righe).")
        dati["righe"].append(riga)
        _annota(dati, username, f"ha aggiunto «{titolo_riga(modulo, scheda, pulite)}»", riga["id"])
        _scrivi(t["id"], modulo, scheda, dati)
    _avvisa(t, username, {"tipo": "aggiunta", "modulo": modulo, "scheda": scheda, "riga": riga})
    return _visibile(riga, modulo, scheda, liv, username)


def modifica(username: str, modulo: str, scheda: str, rid: str, valori: dict) -> dict:
    t, liv = _permesso(username, modulo)
    if not team.attivo(t):
        raise ValueError("Il Team è fermo: chi si occupa del pagamento può farlo ripartire.")
    with team.serratura(t["id"]):
        dati = _leggi(t["id"], modulo, scheda)
        riga = next((r for r in dati["righe"] if r["id"] == rid), None)
        if not riga or (liv != "gestisce" and not _sua(riga, modulo, username)):
            raise ValueError("Questa riga non c'è più.")
        prima = dict(riga["valori"])
        campo_propri = team_catalogo.MODULI[modulo].get("propri")
        if campo_propri and liv != "gestisce":
            valori = {**(valori or {}), campo_propri: username}  # non si passa il proprio turno a un altro
        riga["valori"] = _valori(t, modulo, scheda, liv, valori, riga["valori"])
        riga["modificato"], riga["modificato_da"] = _adesso().isoformat(timespec="seconds"), username
        vuoto = lambda x: None if x in (None, "", []) else x  # noqa: E731 - vuoto prima e vuoto dopo: niente cambio
        cambiati = [c["nome"] for c in definizione(modulo, scheda)["campi"]
                    if vuoto(prima.get(c["id"])) != vuoto(riga["valori"].get(c["id"]))]
        if cambiati:
            _annota(dati, username, f"ha cambiato {', '.join(cambiati[:4])} in «{titolo_riga(modulo, scheda, riga['valori'])}»", rid)
        _scrivi(t["id"], modulo, scheda, dati)
    _avvisa(t, username, {"tipo": "modifica", "modulo": modulo, "scheda": scheda, "riga": riga, "prima": prima})
    return _visibile(riga, modulo, scheda, liv, username)


def elimina(username: str, modulo: str, scheda: str, rid: str) -> None:
    t, _liv = _permesso(username, modulo, "gestisce")
    with team.serratura(t["id"]):
        dati = _leggi(t["id"], modulo, scheda)
        riga = next((r for r in dati["righe"] if r["id"] == rid), None)
        if not riga:
            return
        dati["righe"].remove(riga)
        _annota(dati, username, f"ha eliminato «{titolo_riga(modulo, scheda, riga['valori'])}»", rid)
        _scrivi(t["id"], modulo, scheda, dati)


def _piu_mesi(d: date, mesi: int) -> date:
    m = d.month - 1 + mesi
    anno, mese = d.year + m // 12, m % 12 + 1
    giorni = [31, 29 if anno % 4 == 0 and (anno % 100 or anno % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    return date(anno, mese, min(d.day, giorni[mese - 1]))


def segna_fatto(username: str, modulo: str, scheda: str, rid: str, quando: str = "") -> dict:
    """Per le scadenze che tornano (manutenzioni): fatto oggi, la prossima tra «ogni quanti mesi»."""
    regola = next((s for s in team_catalogo.MODULI[modulo].get("scadenze", [])
                   if s["scheda"] == scheda and s.get("ripeti_mesi")), None)
    if not regola:
        raise ValueError("Qui non c'è una scadenza che si ripete.")
    giorno = date.fromisoformat(_data(quando) or oggi_in_italia().isoformat())
    attuale = leggi_riga(username, modulo, scheda, rid)
    mesi = int(_numero(attuale["valori"].get(regola["ripeti_mesi"])) or 12)
    campi = {c["id"] for c in definizione(modulo, scheda)["campi"]}
    nuovi = {regola["campo"]: _piu_mesi(giorno, mesi).isoformat()}
    if "ultima" in campi:
        nuovi["ultima"] = giorno.isoformat()
    return modifica(username, modulo, scheda, rid, nuovi)


def spunta_procedura(username: str, modulo: str, scheda: str, rid: str, procedura: str, passo: int, fatto: bool) -> dict:
    t, liv = _permesso(username, modulo)
    if not team.attivo(t):
        raise ValueError("Il Team è fermo: chi si occupa del pagamento può farlo ripartire.")
    definizione(modulo, scheda)
    proc = next((p for p in team_catalogo.MODULI[modulo].get("procedure", []) if p["nome"] == procedura), None)
    if not proc or not 0 <= passo < len(proc["passi"]):
        raise ValueError("Passo sconosciuto.")
    with team.serratura(t["id"]):
        dati = _leggi(t["id"], modulo, scheda)
        riga = next((r for r in dati["righe"] if r["id"] == rid), None)
        if not riga or (liv != "gestisce" and not _sua(riga, modulo, username)):
            raise ValueError("Questa riga non c'è più.")
        stato = riga.setdefault("procedure", {}).setdefault(procedura, [False] * len(proc["passi"]))
        stato.extend([False] * (len(proc["passi"]) - len(stato)))  # passi aggiunti nel catalogo dopo
        stato[passo] = bool(fatto)
        if all(stato):
            _annota(dati, username, f"ha completato «{procedura}» per «{titolo_riga(modulo, scheda, riga['valori'])}»", rid)
        _scrivi(t["id"], modulo, scheda, dati)
    return _visibile(riga, modulo, scheda, liv, username)


def registro(username: str, modulo: str, scheda: str, rid: str = "") -> list[dict]:
    t, _liv = _permesso(username, modulo, "gestisce")
    definizione(modulo, scheda)
    voci = [v for v in _leggi(t["id"], modulo, scheda).get("registro", []) if not rid or v.get("riga") == rid]
    return [{**v, "nome": team.nome_di(v["chi"])} for v in voci[-100:][::-1]]


# --- scadenze --------------------------------------------------------------------------------------------------
def scadenze(t: dict, oggi: date | None = None, giorni: int = 0, username: str | None = None) -> list[dict]:
    """Le scadenze da guardare adesso: ogni data entro il suo preavviso (o entro `giorni`, se piu' largo) e quelle
    gia' passate da non piu' di 30 giorni. Con username: solo dei moduli che la persona vede, e nei moduli
    «propri» solo le sue."""
    oggi = oggi or oggi_in_italia()
    uscita = []
    for modulo in t.get("moduli", []):
        m = team_catalogo.MODULI.get(modulo) or {}
        if not m.get("scadenze"):
            continue
        liv = team.livello(t, username, modulo) if username else "gestisce"
        if liv == "niente":
            continue
        for regola in m["scadenze"]:
            for r in _leggi(t["id"], modulo, regola["scheda"])["righe"]:
                if username and liv != "gestisce" and not _sua(r, modulo, username):
                    continue
                if regola.get("salta_se") and r["valori"].get(regola["salta_se"]):
                    continue
                valore = str(r["valori"].get(regola["campo"]) or "")[:10]
                try:
                    giorno = date.fromisoformat(valore)
                except ValueError:
                    continue
                mancano = (giorno - oggi).days
                if (0 if regola.get("solo_prima") else -30) <= mancano <= max(regola.get("preavviso", 0), giorni):
                    chi = next((r["valori"].get(c["id"]) for c in definizione(modulo, regola["scheda"])["campi"]
                                if c["tipo"] == "persona" and r["valori"].get(c["id"])), "")
                    uscita.append({"modulo": modulo, "scheda": regola["scheda"], "riga": r["id"],
                                   "titolo": titolo_riga(modulo, regola["scheda"], r["valori"]), "testo": regola["testo"],
                                   "data": valore, "mancano": mancano, "richiamo": bool(regola.get("richiamo")),
                                   "ripeti": bool(regola.get("ripeti_mesi")), "chi": chi,
                                   "nome_modulo": m["nome"]})
    uscita.sort(key=lambda x: (x["data"], x["titolo"]))
    return uscita


def avvisa_scadenze(t: dict) -> int:
    """Una volta al giorno, in orario di lavoro: a ogni persona un avviso con le scadenze di oggi e quelle che entrano
    adesso nel preavviso (dei moduli che vede; nei moduli «propri» solo le sue). Lo chiama il giro del server
    (main.py) ogni 2 ore: niente AI, non costa niente. Ritorna quante persone sono state avvisate."""
    from zoneinfo import ZoneInfo
    from datetime import datetime
    from .team_chat import in_orario
    if not t or not in_orario(t):
        return 0
    oggi = datetime.now(ZoneInfo("Europe/Rome")).date()

    def segna(x: dict):
        gia = x.get("scadenze_avvisate") == oggi.isoformat()
        x["scadenze_avvisate"] = oggi.isoformat()
        return "gia" if gia else "nuovo"
    if t.get("scadenze_avvisate") == oggi.isoformat() or team.cambia(t["id"], segna) != "nuovo":
        return 0
    from . import push
    avvisati = 0
    for u in t.get("membri", []):
        try:
            # oggi in scadenza, o il primo giorno del preavviso (i giorni dopo restano in «Da fare oggi», senza suonare)
            nuove = [s for s in scadenze(t, oggi, 0, u) if s["mancano"] == 0 or
                     s["mancano"] == max(next((r.get("preavviso", 0) for r in team_catalogo.MODULI[s["modulo"]].get("scadenze", [])
                                              if r["scheda"] == s["scheda"] and r["testo"] == s["testo"]), 0), 1)]
            if not nuove:
                continue
            primo = nuove[0]
            l = lingua_di(u)
            quando = tr(l, "oggi") if primo["mancano"] == 0 else tr(l, "domani") if primo["mancano"] == 1 else tr(l, "tra {} giorni", primo["mancano"])
            testo = f"{tr(l, primo['testo'])}: {primo['titolo']} ({quando})" + (f" +{len(nuove) - 1}" if len(nuove) > 1 else "")
            push.manda(u, tr(l, "Scadenze del Team"), testo[:180], url=f"/team#modulo/{primo['modulo']}")
            avvisati += 1
        except Exception as exc:  # noqa: BLE001 - una persona senza notifiche non ferma le altre
            print(f"[team_schede] scadenze: {exc}")
    return avvisati


# --- Excel e CSV -----------------------------------------------------------------------------------------------
def _troppo_lungo():
    raise argini.TroppoGrande("è troppo lungo da importare in una volta: dividilo in più parti.")


def _codifica(dati: bytes) -> str:
    """Quella di un CSV. Si prova un pezzo alla volta: il testo intero, in memoria, puo' occupare quattro volte il file."""
    for codifica in ("utf-8-sig", "cp1252"):
        try:
            for _ in codecs.iterdecode((dati[i:i + 2**20] for i in range(0, len(dati), 2**20)), codifica):
                pass
            return codifica
        except UnicodeDecodeError:
            continue
    return "latin-1"   # li legge tutti


def _righe_csv(dati: bytes):
    codifica = _codifica(dati)
    try:
        dialetto = csv.Sniffer().sniff(dati[:20_000].decode(codifica, "ignore")[:5000], delimiters=";,\t|")
    except csv.Error:
        dialetto = csv.excel
    if dati.count(dialetto.delimiter.encode()) + dati.count(b"\n") + dati.count(b"\r") > MAX_CELLE:
        _troppo_lungo()
    lunga = 0

    def pezzi():   # una cella puo' andare a capo: una riga del CSV e' fatta di una o piu' righe del file
        nonlocal lunga
        testo = io.TextIOWrapper(io.BytesIO(dati), codifica, newline="\n")
        while pezzo := testo.readline(RIGA_CSV + 1):
            lunga += len(pezzo)
            if lunga > RIGA_CSV:
                _troppo_lungo()
            yield pezzo
    for riga in csv.reader(pezzi(), dialetto):
        lunga = 0
        yield riga


def _righe_del_file(dati: bytes, nome: str = ""):
    """Le righe (liste di celle) di un Excel o di un CSV (separatore indovinato, anche col punto e virgola), senza quelle vuote. Una alla
    volta: tutte insieme occuperebbero dieci volte il file."""
    excel, quante = dati[:2] == b"PK" or nome.lower().endswith((".xlsx", ".xlsm")), 0
    try:
        with argini.posto(media.MEMORIA_IMPORT):
            fogli = ufficio.fogli_excel(dati, secondi=120, tagliato=_troppo_lungo) if excel else None
            for riga in islice(next(fogli)[1] if excel else _righe_csv(dati), MAX_RIGHE + 1):   # dell'Excel solo il primo foglio
                if any(c not in (None, "") for c in riga):
                    quante += 1
                    yield riga
    except argini.TroppoGrande as exc:
        raise ValueError(f"Questo file {exc}") from exc
    except csv.Error as exc:
        raise ValueError("Non riesco a leggere questo file.") from exc
    except Exception as exc:  # noqa: BLE001
        if excel:
            raise ValueError("Non riesco ad aprire questo Excel.") from exc
        raise
    if quante < 2:
        raise ValueError("Il file è vuoto o ha solo l'intestazione.")


def _semplice(s: str) -> str:
    s = str(s or "").lower()
    for a, b in (("à", "a"), ("è", "e"), ("é", "e"), ("ì", "i"), ("ò", "o"), ("ù", "u")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9]", "", s)


SINONIMI = {"telefono": ["tel", "cellulare", "cell", "telefono", "phone", "mobile"],
            "email": ["mail", "email", "posta", "e-mail"], "piva": ["piva", "partitaiva", "vat"],
            "cf": ["codicefiscale", "cf", "codfisc"], "paese": ["paese", "nazione", "country"], "indirizzo": ["indirizzo", "via", "address", "sede"],
            "nome": ["nome", "ragionesociale", "cliente", "denominazione", "nominativo", "name"],
            "descrizione": ["descrizione", "articolo", "prodotto", "desc"], "quantita": ["quantita", "qta", "qt", "pezzi", "giacenza"],
            "codice": ["codice", "cod", "sku", "articolo"], "note": ["note", "annotazioni", "commenti"],
            "targa": ["targa"], "data": ["datacontabile", "dataoperazione", "datavaluta"], "in_uscita": ["dare", "addebiti", "addebito", "uscite"], "in_entrata": ["avere", "accrediti", "accredito", "entrate"], "vendita": ["prezzo", "prezzovendita", "listino"], "acquisto": ["costo", "prezzoacquisto"]}


def proponi_abbinamento(intestazione: list, campi: list[dict]) -> dict:
    """Colonna del file -> campo della scheda, per nome (con qualche sinonimo). Chi importa conferma o cambia."""
    abbinati: dict[str, str] = {}
    usati: set[str] = set()
    for i, col in enumerate(intestazione):
        c = _semplice(col)
        if not c:
            continue
        migliore = None
        for campo in campi:
            if campo["id"] in usati or campo["tipo"] in ("foto", "firma"):
                continue
            nomi = {_semplice(campo["id"]), _semplice(campo["nome"]), *[_semplice(x) for x in SINONIMI.get(campo["id"], [])]}
            if c in nomi:
                migliore = campo["id"]
                break
            if migliore is None and any(n and (n in c or c in n) and min(len(n), len(c)) >= 3 for n in nomi):
                migliore = campo["id"]
        if migliore:
            abbinati[str(i)] = migliore
            usati.add(migliore)
    return abbinati


def anteprima_import(username: str, modulo: str, scheda: str, dati: bytes, nome: str = "") -> dict:
    _t, liv = _permesso(username, modulo, "gestisce")
    prime, quante = [], 0
    with closing(_righe_del_file(dati, nome)) as righe:
        for quante, r in enumerate(righe):
            if quante < 6:
                prime.append(["" if c is None else str(c)[:200] for c in r])
    campi = campi_visibili(modulo, scheda, liv)
    if (modulo, scheda) == ("conti", "movimenti"):
        from . import team_conti
        campi = [*campi, *({**c, "tipo": "euro"} for c in team_conti.DUE_COLONNE)]
    return {"colonne": prime[0], "esempi": prime[1:], "righe": quante, "abbinamento": proponi_abbinamento(prime[0], campi),
            "campi": [{"id": c["id"], "nome": c["nome"]} for c in campi if c["tipo"] not in ("foto", "firma")]}


def importa(username: str, modulo: str, scheda: str, dati: bytes, abbinamento: dict, nome: str = "") -> dict:
    """Aggiunge le righe del file. Le righe con errori si saltano e si contano (con i primi motivi)."""
    t, liv = _permesso(username, modulo, "gestisce")
    if not team.attivo(t):
        raise ValueError("Il Team è fermo: chi si occupa del pagamento può farlo ripartire.")
    campi = {c["id"]: c for c in definizione(modulo, scheda)["campi"]}
    from . import team_conti
    movimenti = (modulo, scheda) == ("conti", "movimenti")
    if movimenti:
        campi |= {c["id"]: c for c in team_conti.DUE_COLONNE}
    if not isinstance(abbinamento, dict):
        abbinamento = {}
    abbinamento = {int(k): v for k, v in abbinamento.items() if isinstance(v, str) and v in campi and str(k).isdigit()}
    if not abbinamento:
        raise ValueError("Scegli almeno una colonna da importare.")
    col_segno, gia = False, 0
    spazio, saltate, motivi = MAX_RIGHE - len(_leggi(t["id"], modulo, scheda)["righe"]), 0, []
    nuove = media.Raccolta(_mid(t["id"], modulo, scheda))
    ora = _adesso().isoformat(timespec="seconds")
    with closing(_righe_del_file(dati, nome)) as righe:
        next(righe)   # l'intestazione
        for n, r in enumerate(righe, start=2):
            entrata = {campo: r[i] for i, campo in abbinamento.items() if i < len(r) and r[i] not in (None, "")}
            if not entrata:
                continue
            try:
                if movimenti:
                    entrata = team_conti.due_colonne(entrata)
                    if "importo" in abbinamento.values() and "verso" not in abbinamento.values() and str(entrata.get("importo") or "").strip().startswith("-"):
                        col_segno = True
                pulite = _valori(t, modulo, scheda, liv, entrata)
            except ValueError as exc:
                saltate += 1
                if len(motivi) < 5:
                    motivi.append(f"riga {n}: {exc}")
                continue
            if len(nuove) >= spazio:
                saltate += 1
                continue
            nuove.append({"id": uuid.uuid4().hex[:12], "valori": pulite, "creato": ora, "creato_da": username,
                          "modificato": ora, "modificato_da": username})
    with team.serratura(t["id"]):
        archivio = _leggi(t["id"], modulo, scheda)
        spazio = MAX_RIGHE - len(archivio["righe"])
        if movimenti:
            nuove = list(nuove)
            for r in nuove:   # nell'estratto conto le spese hanno il meno: quelle senza sono entrate
                if col_segno and r["valori"].get("importo") and not r["valori"].get("verso"):
                    r["valori"]["verso"] = "Entrata"
            tutte = len(nuove)
            nuove = team_conti.senza_doppioni(archivio["righe"], nuove)   # lo stesso estratto conto due volte
            gia = tutte - len(nuove)
        if len(nuove) > spazio:
            saltate += len(nuove) - spazio
            nuove = nuove[:spazio]
        archivio["righe"].extend(nuove)
        _annota(archivio, username, f"ha importato {len(nuove)} righe da un file")
        _scrivi(t["id"], modulo, scheda, archivio)
    return {"aggiunte": len(nuove), "saltate": saltate, "motivi": motivi, "gia": gia}


_CONTROLLO = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def cella_excel(v):
    """Un valore sicuro per Excel: senza caratteri di controllo (che bloccano il file) e, se un testo comincia come
    una formula (= + - @), con l'apostrofo davanti: chi apre il file non fa partire niente che qualcuno ha scritto."""
    if isinstance(v, str):
        v = _CONTROLLO.sub("", v)
        if v[:1] in ("=", "+", "-", "@"):
            v = "'" + v
    return v


def esporta(username: str, modulo: str, scheda: str) -> bytes:
    """Un Excel con le righe e le colonne che la persona puo' vedere."""
    t, liv = _permesso(username, modulo, "gestisce")
    from openpyxl import Workbook
    from openpyxl.cell import WriteOnlyCell
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter
    campi = [c for c in campi_visibili(modulo, scheda, liv) if c["tipo"] not in ("foto", "firma")]
    righe = elenca(username, modulo, scheda, limite=MAX_RIGHE, tetto=MAX_RIGHE)
    etichette = _etichette(t, username, modulo, scheda, righe["righe"])
    wb = Workbook(write_only=True)   # va sul disco una riga alla volta: tenere in memoria ogni cella ne occupa cento volte tanta
    ws = wb.create_sheet(definizione(modulo, scheda)["nome"][:31])
    for i, c in enumerate(campi, start=1):   # le larghezze prima delle righe, se no non valgono
        ws.column_dimensions[get_column_letter(i)].width = 36 if c["tipo"] == "testo_lungo" else 18
    testa = [WriteOnlyCell(ws, value=c["nome"]) for c in campi]
    for cella in testa:
        cella.font = Font(bold=True)
    ws.append(testa)
    for r in righe["righe"]:
        fila = []
        for c in campi:
            v = r["valori"].get(c["id"])
            if c["tipo"] in ("rif", "persona"):
                v = etichette.get(v, v or "")
            elif c["tipo"] == "spunta":
                v = "sì" if v else ""
            fila.append(cella_excel(v))
        ws.append(fila)
    uscita = io.BytesIO()
    wb.save(uscita)
    return uscita.getvalue()


# --- foto e firme ----------------------------------------------------------------------------------------------
def salva_file(username: str, dati: bytes, tipo: str) -> str:
    """Una foto o una firma per una scheda: si rimpicciolisce (lato lungo 1600 px) e resta del Team."""
    t = team.di(username)
    if not t:
        raise ValueError("Non sei in un Team.")
    if not team.attivo(t):
        raise ValueError("Il Team è fermo: chi si occupa del pagamento può farlo ripartire.")
    if len(dati) > 15 * 1024 * 1024:
        raise ValueError("File troppo grande (massimo 15 MB).")
    uscita = io.BytesIO()
    try:
        if tipo == "firma":
            img = argini.apri_foto(dati, 1800, trasparenza=True)
            img.thumbnail((900, 400))
            img.save(uscita, "PNG", optimize=True)
            ct = "image/png"
        else:
            argini.apri_foto(dati, 1600).save(uscita, "JPEG", quality=84)
            ct = "image/jpeg"
    except argini.TroppoGrande as exc:
        raise ValueError(f"Questa immagine {exc}") from exc
    except Exception as exc:  # noqa: BLE001
        raise ValueError("Non riesco ad aprire questa immagine.") from exc
    file = uscita.getvalue()
    argini.NEL_DATABASE.somma(len(file) * 4 // 3, username)
    return media._ottieni_backend().salva(team.proprietario(t["id"]), ct, file, media_id="tf" + t["id"][:8] + uuid.uuid4().hex[:16])


def file_di(t: dict, mid) -> bool:
    """E' l'id di una foto (o di una firma) caricata in questo Team con salva_file?"""
    return bool(re.fullmatch(r"tf" + re.escape(t["id"][:8]) + r"[0-9a-f]{16}", str(mid or "")))


def leggi_file(username: str, mid: str) -> tuple[str, bytes] | None:
    t = team.di(username)
    # Solo le foto e le firme caricate (id «tf» + Team + caso) e il logo: mai gli altri dati del Team (chat, schede,
    # Tavoli), che hanno lo stesso proprietario ma nomi prevedibili e si leggono solo dalle loro API con i permessi.
    if not t or not (file_di(t, mid) or mid == "tlogo" + t["id"]):
        return None
    trovato = media._ottieni_backend().ottieni(mid, con_proprietario=True)
    if not trovato or trovato[2] != team.proprietario(t["id"]):
        return None  # mai i file di un altro Team
    return trovato[0], trovato[1]
