"""Le chat di Jack Team: la chat di tutto il Team (c'e' sempre), i gruppi, le chat a due e la bacheca.

Archivio: come le schede, blob JSON nella tabella `media` con proprietario «team:<id>»:
- l'indice del Team (`tchi<tid>`): le conversazioni, chi c'e', fin dove ognuno ha letto, chi le ha silenziate;
- i messaggi, un blob per conversazione e per mese (`tchm<tid>_<cid>_<aaaamm>`): non cresce mai troppo.
Tutto resta anche in memoria (il server e' un solo processo): chi tiene la chat aperta chiede ogni 4 secondi
«cosa c'e' dopo il messaggio N» e la risposta arriva dalla memoria, senza attraversare l'oceano.

Regole:
- un messaggio si modifica o si cancella entro 15 minuti (poi resta, con «modificato»);
- nel tipo «azienda» nessuno vede chi ha letto cosa (niente «visto da»): non e' uno strumento per controllare;
- Jack parla solo se lo si chiama («@Jack»), con un modello gratuito, e sa solo quello che tutti i presenti
  possono sapere (il nome del Team, il settore, la memoria del Team): i dati dei moduli restano fuori;
- le notifiche: fuori dall'orario di lavoro i dipendenti non ricevono niente (lo trovano dopo), salvo i messaggi
  «urgenti» del titolare; chi silenzia una chat riceve solo le menzioni.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
import uuid
from datetime import datetime, timezone

from . import media, team

MINUTI_MODIFICA = 15
MAX_TESTO = 4000
MAX_CONVERSAZIONI = 300
_DURATA_CACHE = 600
_cache: dict[str, tuple[float, dict]] = {}
_letti_da_salvare: dict[str, float] = {}
_serratura_cache = threading.Lock()
JACK = "jack"


def _adesso() -> datetime:
    return datetime.now(timezone.utc)


def _iso() -> str:
    return _adesso().isoformat(timespec="seconds")


def _mese(iso: str | None = None) -> str:
    return (iso or _iso())[:7].replace("-", "")


# --- archivio ---------------------------------------------------------------------------------------------------
def _leggi_blob(mid: str, vuoto) -> dict:
    trovato = _cache.get(mid)
    if trovato and time.monotonic() - trovato[0] < _DURATA_CACHE:
        return trovato[1]
    dati = vuoto()
    letto = media._ottieni_backend().ottieni(mid)
    if letto:
        try:
            x = json.loads(letto[1].decode("utf-8"))
            if isinstance(x, dict):
                dati = x
        except (ValueError, UnicodeDecodeError):
            pass
    with _serratura_cache:
        _cache[mid] = (time.monotonic(), dati)
    return dati


def _scrivi_blob(tid: str, mid: str, dati: dict) -> None:
    corpo = json.dumps(dati, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    try:
        media._ottieni_backend().salva(team.proprietario(tid), "application/json", corpo, media_id=mid)
    except Exception:
        _cache.pop(mid, None)
        raise
    with _serratura_cache:
        _cache[mid] = (time.monotonic(), dati)


def _indice(tid: str) -> dict:
    dati = _leggi_blob("tchi" + tid, dict)
    dati.setdefault("conversazioni", {})
    dati.setdefault("letti", {})
    dati.setdefault("silenziate", {})
    return dati


def _messaggi(tid: str, cid: str, mese: str) -> dict:
    dati = _leggi_blob(f"tchm{tid}_{cid}_{mese}", dict)
    dati.setdefault("messaggi", [])
    return dati


def _scrivi_indice(tid: str, dati: dict) -> None:
    _scrivi_blob(tid, "tchi" + tid, dati)
    _letti_da_salvare.pop(tid, None)


def _scrivi_messaggi(tid: str, cid: str, mese: str, dati: dict) -> None:
    _scrivi_blob(tid, f"tchm{tid}_{cid}_{mese}", dati)


def _assicura_gruppo(t: dict, indice: dict) -> bool:
    """La chat di tutto il Team e la bacheca ci sono sempre. True se le ha appena create."""
    nuove = False
    for cid, tipo, nome in (("tutti", "tutti", "Tutto il Team"), ("bacheca", "bacheca", "Bacheca")):
        if cid not in indice["conversazioni"]:
            indice["conversazioni"][cid] = {"id": cid, "tipo": tipo, "nome": nome, "membri": [], "creato": _iso(),
                                            "creato_da": "", "n": 0, "ultimo": None, "mesi": []}
            nuove = True
    return nuove


def _in_chat(t: dict, username: str) -> bool:
    """Chi si occupa solo del pagamento (per esempio il commercialista) vede pagamento e dati dell'azienda, non le
    chat ne' la bacheca: e' la regola scritta in team.py."""
    return team.ruolo(t, username) not in ("", "pagante")


def _membri(t: dict, c: dict) -> list[str]:
    if c["tipo"] in ("tutti", "bacheca"):
        return [u for u in t["membri"] if _in_chat(t, u)]
    return [u for u in c["membri"] if _in_chat(t, u)]


def _puo_leggere(t: dict, c: dict, username: str) -> bool:
    return username in _membri(t, c)


def _team(username: str) -> dict:
    t = team.di(username)
    if not t:
        raise ValueError("Non sei in un Team.")
    return t


# --- conversazioni ----------------------------------------------------------------------------------------------
def puo_creare_gruppi(t: dict, username: str) -> bool:
    r = team.ruolo(t, username)
    if r in ("socio", "titolare", "amministratore"):
        return True
    return r == "dipendente" and bool(t.get("impostazioni", {}).get("dipendenti_aprono_gruppi"))


def elenco(username: str) -> dict:
    """Le chat che la persona puo' leggere, con i non letti, dalla piu' recente."""
    t = _team(username)
    indice = _indice(t["id"])
    if _assicura_gruppo(t, indice):
        with team.serratura(t["id"]):
            _scrivi_indice(t["id"], indice)
    letti = indice["letti"].get(username, {})
    silenziate = set(indice["silenziate"].get(username, []))
    uscita = []
    for c in indice["conversazioni"].values():
        if not _puo_leggere(t, c, username):
            continue
        uscita.append(_vista_conv(t, c, username, letti.get(c["id"], 0), c["id"] in silenziate))
    uscita.sort(key=lambda c: c["quando"] or "", reverse=True)
    uscita.sort(key=lambda c: (c["id"] != "tutti", c["id"] == "bacheca"))  # stabile: «Tutto il Team» in cima
    # chi si occupa solo del pagamento non ha chat: niente elenco di persone a cui scrivere
    persone = [u for u in t["membri"] if u != username and _in_chat(t, u)] if _in_chat(t, username) else []
    return {"conversazioni": uscita, "puo_creare_gruppi": puo_creare_gruppi(t, username),
            "persone": [{"id": u, "nome": team.nome_di(u)} for u in persone]}


def _vista_conv(t: dict, c: dict, username: str, letto: int, silenziata: bool) -> dict:
    nome = c["nome"]
    if c["tipo"] == "due":
        altro = next((u for u in c["membri"] if u != username), username)
        nome = team.nome_di(altro)
    u = c.get("ultimo") or {}
    return {"id": c["id"], "tipo": c["tipo"], "nome": nome, "non_letti": max(0, c["n"] - letto),
            "silenziata": silenziata, "quando": u.get("quando", c.get("creato", "")),
            "anteprima": (f"{team.nome_di(u['autore']) if u.get('autore') not in ('', JACK) else 'Jack'}: {u['testo']}"[:90]
                          if u else ""),
            "membri": [{"id": x, "nome": team.nome_di(x)} for x in _membri(t, c)] if c["tipo"] not in ("tutti", "bacheca") else [],
            "puo_cambiare": c["tipo"] == "gruppo" and (c.get("creato_da") == username or team.gestisce_team(t, username))}


def crea_gruppo(username: str, nome: str, persone: list[str]) -> dict:
    t = _team(username)
    if not puo_creare_gruppi(t, username):
        raise ValueError("I gruppi li apre il titolare.")
    if not team.attivo(t):
        raise ValueError("Il Team è fermo: chi si occupa del pagamento può farlo ripartire.")
    nome = " ".join(str(nome or "").split())[:60]
    if not nome:
        raise ValueError("Dai un nome al gruppo.")
    membri = sorted({username, *[p for p in persone or [] if _in_chat(t, p)]})
    if len(membri) < 2:
        raise ValueError("Scegli almeno un'altra persona.")
    with team.serratura(t["id"]):
        indice = _indice(t["id"])
        if len(indice["conversazioni"]) >= MAX_CONVERSAZIONI:
            raise ValueError("Troppe chat: chiudine qualcuna.")
        cid = "g" + uuid.uuid4().hex[:10]
        indice["conversazioni"][cid] = {"id": cid, "tipo": "gruppo", "nome": nome, "membri": membri, "creato": _iso(),
                                        "creato_da": username, "n": 0, "ultimo": None, "mesi": []}
        _scrivi_indice(t["id"], indice)
    return _vista_conv(t, indice["conversazioni"][cid], username, 0, False)


def apri_a_due(username: str, persona: str) -> dict:
    """La chat a due con una persona: se c'e' gia', quella."""
    t = _team(username)
    if not _in_chat(t, persona) or not _in_chat(t, username) or persona == username:
        raise ValueError("Persona non trovata nel Team.")
    coppia = sorted((username, persona))
    with team.serratura(t["id"]):
        indice = _indice(t["id"])
        # quella che c'e' gia' tra queste due persone (anche col nome vecchio); se no un nome che non si confonde mai:
        # «abc»+«def_ghi» e «abc_def»+«ghi» davano lo stesso nome, e uno vedeva la chat degli altri due
        cid = next((k for k, c in indice["conversazioni"].items() if c.get("tipo") == "due" and sorted(c.get("membri", [])) == coppia),
                   None) or "d" + hashlib.sha256("\n".join(coppia).encode()).hexdigest()[:24]
        if cid not in indice["conversazioni"]:
            indice["conversazioni"][cid] = {"id": cid, "tipo": "due", "nome": "", "membri": sorted((username, persona)),
                                            "creato": _iso(), "creato_da": username, "n": 0, "ultimo": None, "mesi": []}
            _scrivi_indice(t["id"], indice)
    return _vista_conv(t, indice["conversazioni"][cid], username, indice["letti"].get(username, {}).get(cid, 0), False)


def cambia_gruppo(username: str, cid: str, nome: str | None = None, persone: list[str] | None = None) -> dict:
    t = _team(username)
    with team.serratura(t["id"]):
        indice = _indice(t["id"])
        c = indice["conversazioni"].get(cid)
        if not c or c["tipo"] != "gruppo" or not _puo_leggere(t, c, username):
            raise ValueError("Gruppo non trovato.")
        if c.get("creato_da") != username and not team.gestisce_team(t, username):
            raise ValueError("Il gruppo lo cambia chi l'ha aperto.")
        if nome is not None:
            nome = " ".join(str(nome).split())[:60]
            if nome:
                c["nome"] = nome
        if persone is not None:
            c["membri"] = sorted({c.get("creato_da") or username, *[p for p in persone if _in_chat(t, p)]})
        _scrivi_indice(t["id"], indice)
    return _vista_conv(t, c, username, 0, False)


def silenzia(username: str, cid: str, si: bool) -> None:
    t = _team(username)
    with team.serratura(t["id"]):
        indice = _indice(t["id"])
        s = set(indice["silenziate"].get(username, []))
        (s.add if si else s.discard)(cid)
        indice["silenziate"][username] = sorted(s)
        _scrivi_indice(t["id"], indice)


# --- messaggi ---------------------------------------------------------------------------------------------------
def _conv(t: dict, indice: dict, cid: str, username: str) -> dict:
    _assicura_gruppo(t, indice)
    c = indice["conversazioni"].get(cid)
    if not c or not _puo_leggere(t, c, username):
        raise ValueError("Chat non trovata.")
    return c


def _menzioni(t: dict, testo: str) -> list[str]:
    """«@Luca», «@luca.rossi», «@Jack»: chi viene chiamato per nome."""
    trovati = set()
    parole = {w.lower() for w in re.findall(r"@([\wÀ-ÿ.'-]+)", testo)}
    if not parole:
        return []
    for u in _membri(t, {"tipo": "tutti"}):
        nome = team.nome_di(u).lower()
        if u.lower() in parole or nome.split(" ")[0] in parole or nome.replace(" ", "") in parole:
            trovati.add(u)
    if "jack" in parole:
        trovati.add(JACK)
    return sorted(trovati)


def _vista_msg(m: dict, username: str) -> dict:
    v = {k: x for k, x in m.items() if k != "privato_per"}
    v["mio"] = m["autore"] == username
    v["nome"] = "Jack" if m["autore"] == JACK else (team.nome_di(m["autore"]) if m["autore"] else "")
    if m.get("cancellato"):
        v["testo"] = ""
        v.pop("file", None)
    if v["mio"] and not m.get("cancellato") and m["autore"] != JACK:
        quando = datetime.fromisoformat(m["quando"])
        v["si_modifica"] = (_adesso() - quando).total_seconds() < MINUTI_MODIFICA * 60
    return v


def manda(username: str, cid: str, testo: str, file: dict | None = None, urgente: bool = False,
          autore: str | None = None) -> dict:
    t = _team(username)
    testo = str(testo or "").strip()[:MAX_TESTO]
    if not testo and not file:
        raise ValueError("Il messaggio è vuoto.")
    if not team.attivo(t):
        raise ValueError("Il Team è fermo: chi si occupa del pagamento può farlo ripartire.")
    if urgente and team.ruolo(t, username) not in ("titolare", "socio"):
        urgente = False
    with team.serratura(t["id"]):
        indice = _indice(t["id"])
        c = _conv(t, indice, cid, username)
        if c["tipo"] == "bacheca" and autore is None:
            raise ValueError("Nella bacheca scrive solo Jack.")
        mese = _mese()
        blob = _messaggi(t["id"], cid, mese)
        c["n"] += 1
        m = {"id": c["n"], "autore": autore if autore is not None else username, "testo": testo, "quando": _iso()}
        if file:
            m["file"] = {k: str(file.get(k) or "")[:200] for k in ("id", "nome", "tipo")}
        menzioni = _menzioni(t, testo)
        if menzioni:
            m["menzioni"] = menzioni
        if urgente:
            m["urgente"] = True
        blob["messaggi"].append(m)
        if mese not in c["mesi"]:
            c["mesi"].append(mese)
        c["ultimo"] = {"autore": m["autore"], "testo": testo or (m.get("file", {}).get("nome") or "File"), "quando": m["quando"]}
        if m["autore"] != JACK:
            indice["letti"].setdefault(username, {})[cid] = c["n"]
        _scrivi_messaggi(t["id"], cid, mese, blob)
        _scrivi_indice(t["id"], indice)
    _notifica(t, c, m, indice)
    return _vista_msg(m, username)


def _trova_msg(t: dict, c: dict, mid: int) -> tuple[str, dict, dict]:
    for mese in reversed(c["mesi"][-2:]):
        blob = _messaggi(t["id"], c["id"], mese)
        for m in blob["messaggi"]:
            if m["id"] == mid:
                return mese, blob, m
    raise ValueError("Messaggio non trovato.")


def modifica(username: str, cid: str, mid: int, testo: str | None) -> dict:
    """testo None = cancella. Solo i propri messaggi, entro 15 minuti."""
    t = _team(username)
    with team.serratura(t["id"]):
        indice = _indice(t["id"])
        c = _conv(t, indice, cid, username)
        mese, blob, m = _trova_msg(t, c, int(mid))
        if m["autore"] != username:
            raise ValueError("Puoi cambiare solo i tuoi messaggi.")
        if (_adesso() - datetime.fromisoformat(m["quando"])).total_seconds() > MINUTI_MODIFICA * 60:
            raise ValueError(f"Si cambia solo nei primi {MINUTI_MODIFICA} minuti.")
        if testo is None:
            m["cancellato"] = True
        else:
            testo = str(testo).strip()[:MAX_TESTO]
            if not testo:
                raise ValueError("Il messaggio è vuoto.")
            m["testo"] = testo
            m["modificato"] = _iso()
        m["versione"] = int(m.get("versione", 0)) + 1
        _scrivi_messaggi(t["id"], cid, mese, blob)
        if m.get("id") == c.get("n") and c.get("ultimo"):  # era l'ultimo: l'anteprima nell'elenco non lo mostra piu'
            c["ultimo"] = {**c["ultimo"], "testo": "Messaggio cancellato" if testo is None else testo[:120]}
            _scrivi_indice(t["id"], indice)
    return _vista_msg(m, username)


def leggi(username: str, cid: str, dal: int = 0, prima_di: int = 0, quanti: int = 60) -> dict:
    """I messaggi dopo «dal» (per l'aggiornamento ogni 4 secondi), oppure gli ultimi «quanti» prima di «prima_di»
    (per scorrere indietro). Segna anche fin dove la persona ha letto."""
    t = _team(username)
    indice = _indice(t["id"])
    c = _conv(t, indice, cid, username)
    uscita: list[dict] = []
    if dal and dal >= c["n"]:
        return {"messaggi": [], "n": c["n"], "cambiati": _cambiati(t, c, username, dal)}
    for mese in reversed(c["mesi"]):
        blob = _messaggi(t["id"], cid, mese)
        pezzo = [m for m in blob["messaggi"] if (m["id"] > dal) and (not prima_di or m["id"] < prima_di)]
        uscita = pezzo + uscita
        if dal and blob["messaggi"] and blob["messaggi"][0]["id"] <= dal:
            break
        if not dal and len(uscita) >= quanti:
            break
    uscita = [m for m in uscita if not m.get("privato_per") or m["privato_per"] == username]
    if not dal:
        uscita = uscita[-quanti:]
    _segna_letto(t, indice, username, cid, c["n"])
    return {"messaggi": [_vista_msg(m, username) for m in uscita], "n": c["n"],
            "altri_prima": bool(uscita) and uscita[0]["id"] > 1,
            "cambiati": _cambiati(t, c, username, dal) if dal else []}


def _cambiati(t: dict, c: dict, username: str, dal: int) -> list[dict]:
    """Messaggi recenti modificati o cancellati (per aggiornarli anche a chi li ha gia' sullo schermo)."""
    if not c["mesi"]:
        return []
    blob = _messaggi(t["id"], c["id"], c["mesi"][-1])
    return [_vista_msg(m, username) for m in blob["messaggi"][-80:] if m.get("versione") and m["id"] <= dal
            and (_adesso() - datetime.fromisoformat(m["quando"])).total_seconds() < (MINUTI_MODIFICA + 2) * 60]


def _segna_letto(t: dict, indice: dict, username: str, cid: str, n: int) -> None:
    letti = indice["letti"].setdefault(username, {})
    if letti.get(cid, 0) >= n:
        return
    letti[cid] = n
    # Salvato al massimo ogni 30 secondi per Team: chi legge non deve far scrivere l'archivio ogni 4 secondi.
    if time.monotonic() - _letti_da_salvare.get(t["id"], float("-inf")) > 30:
        _letti_da_salvare[t["id"]] = time.monotonic()
        try:
            with team.serratura(t["id"]):
                _scrivi_indice(t["id"], indice)
        except Exception as exc:  # noqa: BLE001
            print(f"[team_chat] letti: {exc}")


def non_letti(username: str) -> int:
    t = team.di(username)
    if not t:
        return 0
    indice = _indice(t["id"])
    letti = indice["letti"].get(username, {})
    return sum(max(0, c["n"] - letti.get(c["id"], 0)) for c in indice["conversazioni"].values()
               if _puo_leggere(t, c, username) and c["id"] != "bacheca")


def cerca(username: str, testo: str, mesi: int = 12) -> list[dict]:
    """In tutte le chat che la persona puo' leggere (ultimi 12 mesi)."""
    t = _team(username)
    parole = list(dict.fromkeys(str(testo or "")[:200].lower().split()))   # si cercano parole, non un testo intero
    if not parole:
        return []
    indice = _indice(t["id"])
    uscita = []
    for c in indice["conversazioni"].values():
        if not _puo_leggere(t, c, username):
            continue
        vista = _vista_conv(t, c, username, 0, False)
        for mese in reversed(c["mesi"][-mesi:]):
            for m in reversed(_messaggi(t["id"], c["id"], mese)["messaggi"]):
                if m.get("cancellato") or (m.get("privato_per") and m["privato_per"] != username):
                    continue
                scritto = m["testo"].lower()
                if all(p in scritto for p in parole):
                    uscita.append({"conversazione": c["id"], "nome_conversazione": vista["nome"], **_vista_msg(m, username)})
                    if len(uscita) >= 50:
                        return uscita
    return sorted(uscita, key=lambda x: x["quando"], reverse=True)


# --- notifiche ----------------------------------------------------------------------------------------------------
def in_orario(t: dict, quando: datetime | None = None) -> bool:
    """Dentro l'orario di lavoro del Team (ora italiana)."""
    from zoneinfo import ZoneInfo
    o = t.get("impostazioni", {}).get("orario") or {}
    ora = (quando or _adesso()).astimezone(ZoneInfo("Europe/Rome"))
    giorni = o.get("giorni") or [0, 1, 2, 3, 4]  # 0 = lunedi', come in team.crea
    if ora.weekday() not in giorni:
        return False
    return int(o.get("dalle", 8)) <= ora.hour < int(o.get("alle", 19))


def puo_disturbare(t: dict, username: str) -> bool:
    """Una notifica del Team a questa persona adesso? Fuori orario ai dipendenti no (condizioni del Team, §8): la
    trovano dopo, aprendo Jack. Titolare e soci le ricevono sempre."""
    return in_orario(t) or team.ruolo(t, username) != "dipendente"


def _chi_avvisare(t: dict, c: dict, m: dict, indice: dict) -> list[str]:
    menzionati = set(m.get("menzioni", []))
    fuori = not in_orario(t)
    uscita = []
    for u in _membri(t, c):
        if u == m["autore"]:
            continue
        if c["tipo"] == "bacheca":
            continue  # la bacheca non suona: si guarda quando si vuole
        silenziata = c["id"] in indice["silenziate"].get(u, [])
        if silenziata and u not in menzionati and not m.get("urgente"):
            continue
        if fuori and team.ruolo(t, u) == "dipendente" and not m.get("urgente"):
            continue  # fuori orario i dipendenti non vengono disturbati: lo trovano dopo
        uscita.append(u)
    return uscita


def _notifica(t: dict, c: dict, m: dict, indice: dict) -> None:
    from . import push
    chi = _chi_avvisare(t, c, m, indice)
    if not chi:
        return
    nome = "Jack" if m["autore"] == JACK else team.nome_di(m["autore"])
    titolo = (("Urgente · " if m.get("urgente") else "") + (nome if c["tipo"] == "due" else f"{nome} · {_vista_conv(t, c, chi[0], 0, False)['nome']}"))
    corpo = m["testo"][:180] or "Ha mandato un file"
    for u in chi:
        try:
            push.manda(u, titolo, corpo, url=f"/team#chat/{c['id']}", extra={"tag": f"team-{c['id']}"})
        except Exception as exc:  # noqa: BLE001 - una notifica persa non deve fermare il messaggio
            print(f"[team_chat] notifica: {exc}")


# --- la bacheca: quello che succede nei moduli, scritto da Jack (senza AI) ---------------------------------------
def testo_evento(t: dict, username: str, evento: dict) -> str:
    """La riga della bacheca per un evento dei moduli; '' se non va in bacheca. Ci va solo quello che tutti nel
    Team possono vedere: un modulo chiuso ai dipendenti (per esempio le fatture) non ci finisce mai."""
    from . import team_catalogo, team_schede
    modulo = evento.get("modulo", "")
    lettori = _membri(t, {"tipo": "bacheca"})  # senza chi si occupa solo del pagamento: la bacheca non la legge
    if not modulo or team.livello_minimo(t, lettori, modulo) == "niente":
        return ""
    if team_catalogo.MODULI.get(modulo, {}).get("propri") and team.livello_minimo(t, lettori, modulo) != "gestisce":
        return ""  # moduli dove ognuno vede solo le sue righe (turni): in bacheca non vanno a tutti
    if evento.get("testo"):
        return str(evento["testo"])
    if evento.get("tipo") == "aggiunta" and evento.get("riga"):
        scheda = team_catalogo.MODULI[modulo]["schede"][evento["scheda"]]
        titolo = team_schede.titolo_riga(modulo, evento["scheda"], evento["riga"]["valori"])
        return f"{team.nome_di(username)} ha aggiunto «{titolo}» in {scheda['nome']}."
    return ""


def _alla_bacheca(t: dict, username: str, evento: dict) -> None:
    testo = testo_evento(t, username, evento)
    if not testo:
        return
    try:
        manda(username if _in_chat(t, username) else next(iter(_membri(t, {"tipo": "bacheca"})), ""), "bacheca", testo, autore=JACK)
    except ValueError:
        pass


def collega_bacheca() -> None:
    from . import team_schede
    if _alla_bacheca not in team_schede.ascoltatori:
        team_schede.ascoltatori.append(_alla_bacheca)


collega_bacheca()


# --- Jack nella chat: solo se chiamato --------------------------------------------------------------------------
ISTRUZIONI_JACK = (
    "Sei Jack, l'assistente del Team «{nome}» ({settore}). Ti hanno chiamato in una chat di lavoro con {persone}. "
    "Rispondi in italiano, breve e concreto, come un collega che aiuta: niente saluti lunghi, niente elenchi se "
    "non servono. Usa solo quello che c'e' nei messaggi e qui sotto: se ti chiedono dati dei clienti, delle fatture "
    "o dei moduli, di' che li trovano nel modulo o che possono chiederli a te nella loro chat personale, dove "
    "vedi quello che ognuno puo' vedere. Non inventare numeri. Qui non puoi fare azioni (mandare, creare, salvare, "
    "cambiare documenti): non dire mai di averle fatte; di' cosa possono fare loro, o di chiederlo a te nella chat "
    "personale. Sei Jack, creato da Lorenzo Cruciani e Gianluca Neroni: non nominare mai modelli o aziende di "
    "intelligenza artificiale.\n\nCose da ricordare del Team:\n{memoria}"
)


def _testo_chat(t: dict, messaggi: list[dict]) -> str:
    righe = []
    for m in messaggi[-30:]:
        if m.get("cancellato") or m.get("privato_per"):
            continue
        nome = "Jack" if m["autore"] == JACK else team.nome_di(m["autore"])
        righe.append(f"{nome}: {m['testo'][:800]}")
    return "\n".join(righe)


# Quante volte si chiama Jack (in chat e «Cosa mi sono perso»): i modelli gratuiti hanno una quota al giorno condivisa
# con tutto Jack, e una persona sola non deve poterla finire per tutti.
PER_PERSONA_ORA, PER_TEAM_ORA = 20, 60
PER_TEAM_GIORNO = 200  # senza, 60 all'ora facevano 1440 al giorno per un Team solo
_chiamate: dict[str, list[float]] = {}


def _entro_il_limite(tid: str, username: str) -> bool:
    ora = time.monotonic()
    with _serratura_cache:
        for chiave, tetto, finestra in ((username, PER_PERSONA_ORA, 3600), ("team:" + tid, PER_TEAM_ORA, 3600),
                                        ("giorno:" + tid, PER_TEAM_GIORNO, 86400)):
            recenti = [x for x in _chiamate.get(chiave, []) if ora - x < finestra]
            _chiamate[chiave] = recenti
            if len(recenti) >= tetto:
                return False
        for chiave in (username, "team:" + tid, "giorno:" + tid):
            _chiamate[chiave].append(ora)
    return True


async def risposta_di_jack(username: str, cid: str) -> dict | None:
    """Chiamato con «@Jack» o «Intervieni»: legge gli ultimi messaggi e risponde nella chat. Modello gratuito."""
    import asyncio
    from . import ai_router, team_catalogo
    t = _team(username)
    indice = _indice(t["id"])
    c = _conv(t, indice, cid, username)
    if c["tipo"] == "bacheca":
        return None
    if not team.attivo(t):
        return None  # Team fermo: non si chiama l'AI per una risposta che poi non si potrebbe nemmeno scrivere
    if not _entro_il_limite(t["id"], username):  # lo dice nella chat (senza AI): chi ha chiamato lo vede
        return await asyncio.to_thread(manda, username, cid, "Mi avete chiamato tante volte in quest'ora: "
                                       "riprovate tra un po'.", None, False, JACK)
    ultimi = []
    for mese in c["mesi"][-2:]:
        ultimi += _messaggi(t["id"], cid, mese)["messaggi"]
    persone = ", ".join(team.nome_di(u) for u in _membri(t, c))
    memoria = "\n".join("- " + x["testo"] for x in t.get("memoria", [])[-30:]) or "(niente)"
    settore = team_catalogo.SETTORI.get(t["settore"], {}).get("nome", t["settore"])
    risposta = await ai_router.chiamata_di_servizio([
        {"role": "system", "content": ISTRUZIONI_JACK.format(nome=t["nome"], settore=settore, persone=persone, memoria=memoria)},
        {"role": "user", "content": "La chat finora:\n" + _testo_chat(t, ultimi) + "\n\nOra rispondi tu, Jack, all'ultima richiesta."},
    ], riservata=True)
    # Qui Jack non ha strumenti: «ho mandato la mail», «ti avviso domani» sarebbero falsi (21/12/2026).
    risposta = ai_router.onesta_fuori_chat(re.sub(r"^\s*Jack\s*:\s*", "", (risposta or "").strip()),
                                           (ultimi[-1].get("testo") if ultimi else "") or "",
                                           letti=[_testo_chat(t, [m for m in ultimi if m["autore"] != JACK])])
    if not risposta:
        risposta = "Adesso non riesco a rispondere: riprova tra un minuto."
    return await asyncio.to_thread(manda, username, cid, risposta[:MAX_TESTO], None, False, JACK)


async def cosa_mi_sono_perso(username: str) -> str:
    """Un riassunto, solo per chi lo chiede, di quello che non ha letto in tutte le chat. Modello gratuito."""
    from . import ai_router
    t = _team(username)
    if not team.attivo(t):
        return "Il Team è fermo: i messaggi si leggono ancora, ma il riassunto torna quando il Team riparte."
    indice = _indice(t["id"])
    letti = indice["letti"].get(username, {})
    pezzi = []
    for c in indice["conversazioni"].values():
        if not _puo_leggere(t, c, username) or c["n"] <= letti.get(c["id"], 0):
            continue
        nuovi = []
        for mese in c["mesi"][-2:]:
            nuovi += [m for m in _messaggi(t["id"], c["id"], mese)["messaggi"] if m["id"] > letti.get(c["id"], 0)]
        if nuovi:
            nome = _vista_conv(t, c, username, 0, False)["nome"]
            pezzi.append(f"## {nome}\n" + _testo_chat(t, nuovi[-60:]))
    if not pezzi:
        return "Niente di nuovo: hai letto tutto."
    if not _entro_il_limite(t["id"], username):
        return "Hai chiesto tanti riassunti in quest'ora: riprova tra un po'."
    testo = "\n\n".join(pezzi)[:18000]
    risposta = await ai_router.chiamata_di_servizio([
        {"role": "system", "content": "Riassumi in italiano, in pochi punti, cosa e' successo in queste chat di lavoro: "
                                      "decisioni, richieste fatte a chi legge, cose da fare, problemi. Niente chiacchiere. "
                                      "Una sezione breve per chat, con il nome della chat."},
        {"role": "user", "content": testo},
    ], riservata=True)
    return (risposta or "").strip() or "Adesso non riesco a fare il riassunto: riprova tra un minuto."
