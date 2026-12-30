"""Jack nella vita di tutti i giorni: gli strumenti nuovi stanno qui, cosi' ai_router ne sa solo il nome.

- Memoria delle cose: «il passaporto e' nel secondo cassetto» (con la foto) e mesi dopo «dov'e' il passaporto?».
- Studia con me: schede domanda/risposta fatte dai tuoi appunti; Jack ti interroga nei giorni giusti
  (ripasso a intervalli: 1, 2, 4, 8... giorni) e ogni sera, se ce ne sono, te lo ricorda.
- Diario: ogni sera «com'e' andata?»; umore, sonno e temi finiscono nel registro e Jack ne mostra l'andamento.
- Jack ti chiama: per una sveglia o una cosa urgente arriva una notifica-chiamata; la tocchi e Jack la dice a voce.
- Navigatore: «portami a…» apre le indicazioni (anche dalla modalita' guida).
- Resoconto spese: il primo del mese, dal registro, senza AI: totale, categorie e dove hai speso piu' del solito.

I dati stanno come il registro (app/registro.py): un file JSON per utente nell'archivio dei file, non nelle
preferenze lette a ogni messaggio. I promemoria «speciali» (ripasso, diario, resoconto) sono promemoria normali
con un testo fisso: li riconosce `promemoria_speciale`, che decide cosa mandare (o di tacere)."""
from __future__ import annotations

import hashlib
import json
import re
import threading
import uuid
from collections import defaultdict
from datetime import date, datetime, timedelta
from urllib.parse import quote

from . import media, promemoria, registro
from .lingue import di, tr

_serratura = threading.Lock()
MAX_COSE = 2000
MAX_SCHEDE = 3000
INTERVALLI = [1, 2, 4, 8, 16, 32, 64, 120]  # giorni tra un ripasso e l'altro, per livello

TESTO_RIPASSO = "📚 Ripasso di oggi"
TESTO_DIARIO = "📔 Com'è andata oggi? Raccontamelo in 30 secondi."
TESTO_RESOCONTO = "📊 Resoconto spese del mese"
PREFISSO_CHIAMATA = "📞 "
# La chat di una chiamata a cui hai risposto (/api/chiamata/conversazione): temporanea, non compare nell'elenco delle
# chat e si elimina riattaccando. Le chiamate non restano nelle chat (22/12/2026).
TITOLO_CHIAMATA = "📞 Chiamata con Jack"
CODICE_INTERROGAMI = "interrogami"  # /chat?scrivi=<codice>: la pagina lo traduce nella frase «Interrogami»


# --- archivio ----------------------------------------------------------------------------------------------
def _id(username: str, cosa: str) -> str:
    return cosa + hashlib.sha256(username.strip().lower().encode()).hexdigest()[:40]


def _leggi(username: str, cosa: str) -> list[dict]:
    if not username:
        return []
    trovato = media._ottieni_backend().ottieni(_id(username, cosa))
    if not trovato:
        return []
    try:
        dati = json.loads(trovato[1].decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return []
    return [x for x in dati if isinstance(x, dict)] if isinstance(dati, list) else []


def _scrivi(username: str, cosa: str, dati: list[dict], massimo: int) -> None:
    corpo = json.dumps(dati[-massimo:], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    media._ottieni_backend().salva(username, "application/json", corpo, media_id=_id(username, cosa))


def _oggi() -> date:
    return registro._oggi()


def _parole(testo: str) -> set[str]:
    return {p for p in re.findall(r"[a-zà-ù0-9]+", (testo or "").lower()) if len(p) > 2}


# --- memoria delle cose ------------------------------------------------------------------------------------
def ricorda_cosa(username: str, cosa: str, dove: str, foto: str = "", note: str = "") -> dict:
    cosa, dove = " ".join(str(cosa or "").split())[:120], " ".join(str(dove or "").split())[:300]
    if not cosa or not (dove or foto):
        raise ValueError("Serve cosa ricordare e dove si trova (o la sua foto).")
    foto = foto if re.fullmatch(r"/media/[A-Za-z0-9._-]+", foto or "") else ""
    with _serratura:
        cose = _leggi(username, "cose")
        # La stessa cosa rimessa altrove: si aggiorna, non si duplica.
        cose = [c for c in cose if c.get("cosa", "").lower() != cosa.lower()]
        nuova = {"id": uuid.uuid4().hex[:8], "cosa": cosa, "dove": dove, "foto": foto,
                 "note": " ".join(str(note or "").split())[:300], "data": _oggi().isoformat()}
        _scrivi(username, "cose", [*cose, nuova], MAX_COSE)
    return nuova


def cerca_cose(username: str, cerca: str) -> list[dict]:
    cose = _leggi(username, "cose")
    cercate = _parole(cerca)
    if not cercate:
        return cose[-20:][::-1]
    def punti(c):
        mie = _parole(f"{c.get('cosa')} {c.get('note')} {c.get('dove')}")
        # anche «garanzia» trova «garanzie»: conta la radice delle parole
        return sum(1 for p in cercate if p in mie or any(m.startswith(p[:5]) or p.startswith(m[:5]) for m in mie if len(m) > 4))
    trovate = sorted(((punti(c), c) for c in cose), key=lambda x: -x[0])
    return [c for p, c in trovate if p][:10]


def dimentica_cosa(username: str, cid: str) -> bool:
    with _serratura:
        cose = _leggi(username, "cose")
        resto = [c for c in cose if c.get("id") != cid]
        if len(resto) == len(cose):
            return False
        _scrivi(username, "cose", resto, MAX_COSE)
    return True


def _testo_cose(trovate: list[dict]) -> str:
    if not trovate:
        return "Nessuna cosa salvata corrisponde. Di' all'utente che non lo trovi tra le cose che ti ha fatto ricordare."
    righe = []
    for c in trovate:
        foto = f" Foto: ![{c['cosa']}]({c['foto']})" if c.get("foto") else ""
        note = f" ({c['note']})" if c.get("note") else ""
        righe.append(f"- [id {c['id']}] {c['cosa']}: {c['dove'] or 'vedi foto'}{note}, salvato il {c['data']}.{foto}")
    return ("Cose salvate (rispondi con dove si trova e la data; se c'e' la foto, rimettila nella risposta "
            "così com'è, con ![..](/media/..)):\n" + "\n".join(righe))


# --- studia con me -----------------------------------------------------------------------------------------
def crea_schede(username: str, mazzo: str, schede: list) -> int:
    mazzo = " ".join(str(mazzo or "").split())[:60] or "Generale"
    nuove = []
    for s in (schede if isinstance(schede, list) else [])[:80]:
        if not isinstance(s, dict):
            continue
        d, r = " ".join(str(s.get("domanda") or "").split())[:400], str(s.get("risposta") or "").strip()[:1200]
        if d and r:
            nuove.append({"id": uuid.uuid4().hex[:8], "mazzo": mazzo, "domanda": d, "risposta": r,
                          "livello": 0, "prossima": _oggi().isoformat(), "giuste": 0, "sbagliate": 0})
    if not nuove:
        raise ValueError("Nessuna scheda valida: ognuna ha bisogno di domanda e risposta.")
    with _serratura:
        _scrivi(username, "schede", _leggi(username, "schede") + nuove, MAX_SCHEDE)
    return len(nuove)


def da_ripassare(username: str, mazzo: str = "") -> list[dict]:
    oggi = _oggi().isoformat()
    m = mazzo.strip().lower()
    return [s for s in _leggi(username, "schede")
            if s.get("prossima", "") <= oggi and (not m or s.get("mazzo", "").lower() == m)]


def esito_scheda(username: str, sid: str, giusta: bool) -> dict | None:
    with _serratura:
        schede = _leggi(username, "schede")
        for s in schede:
            if s.get("id") == sid:
                livello = min(int(s.get("livello") or 0) + 1, len(INTERVALLI) - 1) if giusta else 0
                s["livello"] = livello
                s["prossima"] = (_oggi() + timedelta(days=INTERVALLI[livello] if giusta else 1)).isoformat()
                s["giuste" if giusta else "sbagliate"] = int(s.get("giuste" if giusta else "sbagliate") or 0) + 1
                _scrivi(username, "schede", schede, MAX_SCHEDE)
                return s
    return None


def mazzi(username: str) -> str:
    oggi = _oggi().isoformat()
    conti: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
    for s in _leggi(username, "schede"):
        c = conti[s.get("mazzo", "Generale")]
        c[0] += 1
        c[1] += s.get("prossima", "") <= oggi
        c[2] += int(s.get("livello") or 0) >= 3
    if not conti:
        return "Nessuna scheda ancora."
    return "\n".join(f"- {m}: {t} schede, {d} da ripassare oggi, {b} già imparate bene" for m, (t, d, b) in conti.items())


def elimina_mazzo(username: str, mazzo: str) -> int:
    m = mazzo.strip().lower()
    with _serratura:
        schede = _leggi(username, "schede")
        resto = [s for s in schede if s.get("mazzo", "").lower() != m]
        _scrivi(username, "schede", resto, MAX_SCHEDE)
    return len(schede) - len(resto)


# --- diario ------------------------------------------------------------------------------------------------
def scrivi_diario(username: str, testo: str, umore=None, sonno=None, temi=None) -> str:
    testo = " ".join(str(testo or "").split())[:600]
    temi = [re.sub(r"\s+", " ", str(t)).strip().lower()[:30] for t in (temi or []) if str(t).strip()][:6]
    voci = [{"categoria": "diario", "descrizione": (f"[{', '.join(temi)}] " if temi else "") + testo,
             "valore": umore if isinstance(umore, (int, float)) and 1 <= umore <= 10 else None, "unita": "umore"}]
    if isinstance(sonno, (int, float)) and 0 < sonno <= 16:
        voci.append({"categoria": "sonno", "descrizione": "ore di sonno", "valore": sonno, "unita": "ore"})
    registro.aggiungi(username, voci)
    return "Salvato nel diario."


def scritto_oggi(username: str) -> bool:
    oggi = _oggi().isoformat()
    return any(v.get("categoria") == "diario" and v.get("data") == oggi for v in registro.tutte(username))


def andamento_diario(username: str, giorni: int = 30) -> str:
    da = (_oggi() - timedelta(days=max(7, min(int(giorni or 30), 365)))).isoformat()
    voci = [v for v in registro.tutte(username) if v.get("data", "") >= da and v.get("categoria") in ("diario", "sonno")]
    pagine = [v for v in voci if v["categoria"] == "diario"]
    if not pagine:
        return "Il diario è vuoto in questo periodo."
    settimane: dict[str, list[float]] = defaultdict(list)
    sonno: dict[str, list[float]] = defaultdict(list)
    temi: dict[str, int] = defaultdict(int)
    for v in voci:
        sett = date.fromisoformat(v["data"]).strftime("%G-W%V")
        if v["categoria"] == "diario":
            if isinstance(v.get("valore"), (int, float)):
                settimane[sett].append(v["valore"])
            m = re.match(r"\[([^\]]+)\]", v.get("descrizione") or "")
            for t in (m.group(1).split(",") if m else []):
                temi[t.strip()] += 1
        elif isinstance(v.get("valore"), (int, float)):
            sonno[sett].append(v["valore"])
    righe = [f"Diario dal {da}: {len(pagine)} giorni scritti."]
    for sett in sorted(set(settimane) | set(sonno)):
        u, s = settimane.get(sett), sonno.get(sett)
        righe.append(f"- settimana {sett}: umore medio {sum(u) / len(u):.1f}/10" if u else f"- settimana {sett}: umore non segnato")
        if s:
            righe[-1] += f", sonno medio {sum(s) / len(s):.1f} ore"
    if temi:
        righe.append("Temi ricorrenti: " + ", ".join(f"{t} ({n})" for t, n in sorted(temi.items(), key=lambda x: -x[1])[:8]))
    righe.append("Ultime pagine: " + " | ".join(f"{v['data']}: {v['descrizione'][:120]}" for v in pagine[-5:]))
    return "\n".join(righe)


# --- resoconto spese del mese (senza AI) -------------------------------------------------------------------
_CATEGORIE_SPESA = ("spes", "scontrin", "acquist", "bollett", "ristorant", "cibo", "benzin", "carburant", "trasport")


def _e_spesa(v: dict) -> bool:
    return isinstance(v.get("valore"), (int, float)) and (
        (v.get("unita") or "").strip().lower() in ("€", "eur", "euro")
        or any(p in (v.get("categoria") or "") for p in _CATEGORIE_SPESA))


def _chiave_spesa(v: dict) -> str:
    """La «sottocategoria»: per le voci in «spese» e' la prima parola della descrizione tra quadre o la categoria."""
    m = re.match(r"\[([^\]]+)\]", v.get("descrizione") or "")
    return (m.group(1) if m else v.get("categoria") or "altro").strip().lower()


def resoconto_spese(username: str, oggi: date | None = None) -> str:
    """Il mese scorso, per categoria, confrontato con la media dei 3 mesi prima. '' se non ci sono spese."""
    oggi = oggi or _oggi()
    fine = oggi.replace(day=1) - timedelta(days=1)
    mese = fine.strftime("%Y-%m")
    precedenti = []
    d = fine.replace(day=1)
    for _ in range(3):
        d = (d - timedelta(days=1)).replace(day=1)
        precedenti.append(d.strftime("%Y-%m"))
    per_mese: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for v in registro.tutte(username):
        if _e_spesa(v) and v.get("data", "")[:7] in (mese, *precedenti):
            per_mese[v["data"][:7]][_chiave_spesa(v)] += float(v["valore"])
    attuale = per_mese.get(mese)
    if not attuale:
        return ""
    nomi = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
            "novembre", "dicembre"]
    euro = lambda x: f"{x:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".").replace(",00 €", " €")
    totale = sum(attuale.values())
    usati = [m for m in precedenti if m in per_mese]
    l = di(username)
    righe = [f"A {nomi[fine.month - 1]} hai speso {euro(totale)}." if l == "it" else tr(l, "Il mese scorso hai speso {}.", euro(totale))]
    if usati:
        media_tot = sum(sum(per_mese[m].values()) for m in usati) / len(usati)
        diff = totale - media_tot
        if abs(diff) >= max(10, media_tot * 0.05):
            righe[0] += " " + (tr(l, "Più del solito: {} in più rispetto alla media dei mesi prima.", euro(diff)) if diff > 0
                               else tr(l, "Meno del solito: {} in meno rispetto alla media dei mesi prima.", euro(-diff)))
    righe.append("")
    for cat, val in sorted(attuale.items(), key=lambda x: -x[1])[:10]:
        riga = f"- {cat}: {euro(val)}"
        if usati:
            media_cat = sum(per_mese[m].get(cat, 0) for m in usati) / len(usati)
            diff = val - media_cat
            if media_cat and abs(diff) >= max(15, media_cat * 0.25):
                riga += " (" + (tr(l, "{} in più del solito", euro(diff)) if diff > 0 else tr(l, "{} in meno del solito", euro(-diff))) + ")"
        righe.append(riga)
    return "\n".join(righe)


def prepara_resoconto(username: str) -> None:
    """Alla prima spesa nel registro: il resoconto del primo del mese, alle 9 (una volta sola: se l'utente lo toglie
    non torna)."""
    from . import preferenze
    if preferenze.interni(username).get("_resoconto_spese"):
        return
    preferenze.aggiorna_interni(username, lambda d: d.__setitem__("_resoconto_spese", True))
    if any(p["testo"].endswith(TESTO_RESOCONTO) for p in promemoria.elenca(username)):
        return
    primo = (_oggi().replace(day=1) + timedelta(days=32)).replace(day=1)
    try:
        promemoria.crea(username, TESTO_RESOCONTO, f"{primo.isoformat()}T09:00", "mese")
    except ValueError:
        pass  # troppi promemoria: niente resoconto, il registro resta


# --- Jack ti chiama, navigatore, diario e ripasso programmati ----------------------------------------------
def chiamami(username: str, testo: str, quando: str, ripeti: str = "") -> dict:
    testo = " ".join(str(testo or "").split())[:200]
    if not testo:
        raise ValueError("Manca cosa dire nella chiamata.")
    # L'ora arriva scritta nell'ora dell'utente (vedi _ORA): si legge nel suo fuso (qui siamo gia' fuori dal ciclo).
    p = promemoria.crea(username, PREFISSO_CHIAMATA + testo, quando,
                        ripeti if ripeti in ("giorno", "settimana", "lavorativi") else "",
                        fuso=promemoria.fuso_di(username))
    return doppione_chiamata(username, p) or p


def doppione_chiamata(username: str, nuova: dict) -> dict | None:
    """Una chiamata a meno di 3 minuti da un'altra gia' in programma e' la stessa chiesta due volte (il modello che
    usa due strumenti nello stesso giro, o la richiesta ripetuta): il 22/12 il telefono ha squillato due volte di fila.
    Si tiene la prima, la nuova si elimina. None se la nuova e' davvero nuova (o non e' una chiamata)."""
    if not str(nuova.get("testo") or "").startswith(PREFISSO_CHIAMATA):
        return None
    try:
        ora = datetime.fromisoformat(str(nuova["quando"]).replace("Z", "+00:00"))
    except (KeyError, ValueError):
        return None
    for p in promemoria.elenca(username):
        if str(p.get("id")) == str(nuova.get("id")) or not str(p.get("testo") or "").startswith(PREFISSO_CHIAMATA):
            continue
        try:
            vicina = abs((datetime.fromisoformat(str(p["quando"]).replace("Z", "+00:00")) - ora).total_seconds()) <= 180
        except (KeyError, TypeError, ValueError):
            continue
        if vicina:
            promemoria.elimina(username, str(nuova["id"]))
            return p
    return None


def testo_chiamata(username: str, codice: str) -> str | None:
    """Il testo di una chiamata dal codice del suo promemoria (arriva con la notifica, campo «codice»), solo per chi
    l'ha chiesta: cosi' la pagina puo' aprire /chat?chiamata=<codice> senza il testo nell'indirizzo. None se il
    codice non e' di una sua chiamata."""
    codice = str(codice or "").strip()
    if not username or not codice:
        return None
    for p in promemoria.elenca(username, solo_da_fare=False):
        if str(p.get("id")) != codice:
            continue
        suo = str(p.get("testo") or "").removeprefix(promemoria._PREFISSI.get(promemoria.ripetizione(p), ""))
        return suo.removeprefix(PREFISSO_CHIAMATA) if suo.startswith(PREFISSO_CHIAMATA) else None
    return None


def chiamata_vera(username: str, testo: str) -> bool:
    """Il testo e' quello di una chiamata che l'utente ha chiesto davvero (anche gia' suonata)? Serve alla pagina
    prima di mostrare e dire a voce il testo arrivato con /chat?chiamata=...: quell'indirizzo lo puo' costruire chiunque."""
    cercato = " ".join(str(testo or "").split())[:200]
    if not username or not cercato:
        return False
    for p in promemoria.elenca(username, solo_da_fare=False):
        suo = str(p.get("testo") or "").removeprefix(promemoria._PREFISSI.get(promemoria.ripetizione(p), ""))
        # Si confrontano i primi 200 caratteri: la pagina non ne porta di piu' (static/quotidiano.js).
        if suo.startswith(PREFISSO_CHIAMATA) and " ".join(suo.removeprefix(PREFISSO_CHIAMATA).split())[:200] == cercato:
            return True
    return False


def link_navigatore(destinazione: str, mezzo: str = "auto") -> str:
    modo = {"piedi": "walking", "bici": "bicycling", "mezzi": "transit"}.get(mezzo, "driving")
    return f"https://www.google.com/maps/dir/?api=1&destination={quote(destinazione.strip()[:200])}&travelmode={modo}"


def programma(username: str, cosa: str, ora: str) -> str:
    """Accende (o sposta) il ripasso o il diario di ogni sera. ora "HH:MM"; ora vuota = spegni."""
    testo = TESTO_RIPASSO if cosa == "ripasso" else TESTO_DIARIO
    m = re.fullmatch(r"(\d{1,2})[:.](\d{2})", (ora or "").strip())
    if ora and (not m or int(m.group(1)) > 23 or int(m.group(2)) > 59):
        # Prima di toccare quello che c'e': prima si cancellava e poi si scopriva l'ora sbagliata, e Jack diceva «resta
        # alle 21» mentre era sparito (21/12/2026).
        raise ValueError("Ora non valida: usa HH:MM (es. 21:30). Quello di prima e' rimasto com'era.")
    vecchi = [p for p in promemoria.elenca(username) if p["testo"].endswith(testo)]
    nuovo = None
    if ora:
        adesso = datetime.now(promemoria.FUSO)
        q = adesso.replace(hour=int(m.group(1)), minute=int(m.group(2)), second=0, microsecond=0)
        if q <= adesso:
            q += timedelta(days=1)
        nuovo = promemoria.crea(username, testo, q.isoformat(), "giorno")
    for p in vecchi:  # il vecchio si toglie solo dopo aver creato il nuovo
        if not nuovo or str(p.get("id")) != str(nuovo.get("id")):
            promemoria.elimina(username, p["id"])
    return q.strftime("%H:%M") if ora else "spento"


def promemoria_speciale(p: dict) -> dict | None:
    """Per i promemoria di questo modulo: {"titolo", "corpo", "url", "extra"} da mandare, {} per non mandare niente
    (ma segnarlo fatto), None se e' un promemoria come gli altri."""
    testo = p["testo"].removeprefix(promemoria._PREFISSI.get(promemoria.ripetizione(p), ""))
    user = p["username"]
    l = di(user)
    if testo == TESTO_RIPASSO:
        n = len(da_ripassare(user))
        if not n:
            return {}
        return {"titolo": "📚 " + tr(l, "Ripasso"), "corpo": tr(l, "Hai una scheda da ripassare.") if n == 1 else tr(l, "Hai {} schede da ripassare.", n),
                # Un codice fisso, non una frase libera: la pagina manda da sola solo le frasi del suo elenco
                # (static/quotidiano.js), cosi' un link costruito da altri non puo' far scrivere a Jack cio' che vuole.
                "url": "/chat?scrivi=" + quote(CODICE_INTERROGAMI)}
    if testo == TESTO_DIARIO:
        if scritto_oggi(user):
            return {}
        return {"titolo": "📔 " + tr(l, "Diario"), "corpo": tr(l, "Com'è andata oggi? Raccontamelo in 30 secondi."), "url": "/chat?voce=diario"}
    if testo == TESTO_RESOCONTO:
        corpo = resoconto_spese(user)
        if not corpo:
            return {}
        return {"titolo": "📊 " + tr(l, "Le spese del mese"), "corpo": corpo.split("\n")[0], "url": "/chat", "chat": corpo}
    if testo.startswith(PREFISSO_CHIAMATA):
        return {"titolo": "📞 " + tr(l, "Jack ti chiama"), "corpo": testo.removeprefix(PREFISSO_CHIAMATA), "url": "/chat",
                "extra": {"chiamata": True, "codice": str(p.get("id") or "")}}
    return None


# --- modalita' guida ---------------------------------------------------------------------------------------
ISTRUZIONI_GUIDA = """
L'UTENTE STA GUIDANDO (modalità guida): non può guardare lo schermo. Risposte di una o due frasi, mai
domande lunghe o elenchi. Per «portami a…» usa naviga; per un promemoria o «ricordami…» crealo senza
chiedere conferme inutili. Non proporre mai di leggere, scrivere o guardare qualcosa sul telefono.
"""


# --- gli strumenti per Jack --------------------------------------------------------------------------------
def _f(nome: str, descrizione: str, proprieta: dict, richiesti: list[str] | None = None) -> dict:
    return {"type": "function", "function": {"name": nome, "description": descrizione, "parameters": {
        "type": "object", "properties": proprieta, **({"required": richiesti} if richiesti else {})}}}


_ORA = {"type": "string", "description": "AAAA-MM-GGTHH:MM, nell'ora dell'utente (quella del posto in cui vive)"}
STRUMENTI = [
    _f("ricorda_cosa", "Ricorda DOVE l'utente ha messo una cosa (passaporto, garanzia della lavatrice, chiavi di scorta, "
       "documenti): «il passaporto è nel secondo cassetto». Se ha allegato una foto, salvala con foto=indirizzo /media/... "
       "Se la stessa cosa era già salvata, il posto nuovo sostituisce il vecchio.",
       {"cosa": {"type": "string"}, "dove": {"type": "string"}, "foto": {"type": "string", "description": "indirizzo /media/... della foto, se c'è"},
        "note": {"type": "string"}}, ["cosa"]),
    _f("cerca_cosa", "Trova dove l'utente ha messo una cosa che ti aveva fatto ricordare («dov'è la garanzia della lavatrice?»). "
       "Usala prima di dire che non lo sai.", {"cerca": {"type": "string"}}, ["cerca"]),
    _f("dimentica_cosa", "Toglie una cosa salvata (id da cerca_cosa), se l'utente lo chiede.", {"id": {"type": "string"}}, ["id"]),
    _f("crea_schede", "Studia con me: crea schede domanda/risposta per ripassare, dai materiali che l'utente ti dà (PDF, foto "
       "degli appunti, testo). Domande brevi e precise, una cosa per scheda, risposte corte; di solito 10-30 schede. "
       "Poi digli che lo interrogherai nei giorni giusti e proponi di accendere il ripasso serale (programma_ripasso).",
       {"mazzo": {"type": "string", "description": "materia o argomento, es. «Storia - Risorgimento»"},
        "schede": {"type": "array", "items": {"type": "object", "properties": {"domanda": {"type": "string"}, "risposta": {"type": "string"}}}}},
       ["mazzo", "schede"]),
    _f("ripasso", "Le schede da ripassare oggi («interrogami», «ripassiamo»). Fai UNA domanda alla volta senza dire la "
       "risposta, aspetta la risposta dell'utente, giudicala con gentilezza (giusta anche se detta con parole sue), "
       "segna l'esito con esito_scheda e passa alla prossima. Con azione=mazzi vedi i mazzi; con azione=elimina togli un mazzo "
       "(solo se l'utente lo chiede).",
       {"mazzo": {"type": "string"}, "azione": {"type": "string", "enum": ["schede", "mazzi", "elimina"]}}),
    _f("esito_scheda", "Segna se l'utente ha risposto giusto a una scheda: le giuste tornano sempre più in là (1, 2, 4, 8... "
       "giorni), le sbagliate domani.", {"id": {"type": "string"}, "giusta": {"type": "boolean"}}, ["id", "giusta"]),
    _f("programma_ripasso", "Accende (o sposta, o spegne con ora vuota) il promemoria serale del ripasso, che arriva solo "
       "quando ci sono schede da ripassare.", {"ora": {"type": "string", "description": "HH:MM, es. 18:30; vuota per spegnere"}}),
    _f("scrivi_diario", "Diario: quando l'utente racconta com'è andata la giornata, salvalo. Ricava tu umore (1-10), ore "
       "di sonno se le dice, e 1-4 temi brevi (lavoro, famiglia, sport...). Poi rispondi con calore, in breve.",
       {"testo": {"type": "string", "description": "riassunto in 1-3 frasi, in prima persona"},
        "umore": {"type": "number"}, "sonno": {"type": "number"}, "temi": {"type": "array", "items": {"type": "string"}}},
       ["testo"]),
    _f("leggi_diario", "L'andamento del diario (umore e sonno per settimana, temi ricorrenti, ultime pagine): per «come sto "
       "andando?», «com'è stato questo mese?». Commenta l'andamento con tatto. azione=programma con ora HH:MM accende la "
       "domanda di ogni sera (ora vuota la spegne).",
       {"giorni": {"type": "integer"}, "azione": {"type": "string", "enum": ["leggi", "programma"]}, "ora": {"type": "string"}}),
    _f("chiamami", "Jack ti chiama: per una sveglia o una cosa importante da non perdere, all'ora stabilita sul telefono "
       "arriva una notifica-chiamata che resta finche' non la tocca; quando la tocca, Jack gli dice il messaggio a voce. Usala quando l'utente dice «chiamami», «svegliami», "
       "o quando un promemoria è davvero importante e lui vuole essere sicuro di sentirlo.",
       {"testo": {"type": "string", "description": "la frase che Jack gli dice appena risponde, gia' pronta da dire a "
                  "voce: breve, naturale, rivolta a lui (es. «Sono le sette: è ora di alzarsi!», «Ciao! Ti "
                  "ricordo la chiamata col dentista.»). Mai la richiesta copiata («dimmi ciao» diventa «Ciao!»)."},
        "quando": _ORA,
        "ripeti": {"type": "string", "enum": ["", "giorno", "settimana", "lavorativi"]}}, ["testo", "quando"]),
    _f("naviga", "Apre le indicazioni stradali per un posto («portami a…», «come arrivo a…»).",
       {"destinazione": {"type": "string"}, "mezzo": {"type": "string", "enum": ["auto", "piedi", "bici", "mezzi"]}}, ["destinazione"]),
]
NOMI = {t["function"]["name"] for t in STRUMENTI}
_ETICHETTE = {"ricorda_cosa": "Mi segno dove sta", "cerca_cosa": "Cerco tra le cose salvate", "dimentica_cosa": "Tolgo la cosa salvata",
              "crea_schede": "Preparo le schede", "ripasso": "Guardo le schede da ripassare", "esito_scheda": "Segno la risposta",
              "programma_ripasso": "Programmo il ripasso", "scrivi_diario": "Scrivo nel diario", "leggi_diario": "Rileggo il diario",
              "chiamami": "Preparo la chiamata", "naviga": "Preparo il percorso"}


def etichetta_passo(nome: str, argomenti: dict) -> str:
    dettaglio = argomenti.get("cosa") or argomenti.get("cerca") or argomenti.get("destinazione") or argomenti.get("mazzo") or ""
    dettaglio = " ".join(str(dettaglio).split())[:40]
    return f"{_ETICHETTE.get(nome, 'Un attimo')}{f' «{dettaglio}»' if dettaglio else ''}"


_RE_MEDIA = re.compile(r"/media/[A-Za-z0-9._-]+")


def _ultima_foto(messaggi: list[dict]) -> str:
    """La foto allegata al messaggio di adesso (il testo ha gli indirizzi /media/...), '' se non c'e'."""
    for m in reversed(messaggi or []):
        if m.get("role") != "user":
            continue
        contenuto = m.get("content")
        testi = [contenuto] if isinstance(contenuto, str) else [c.get("text", "") for c in contenuto or [] if isinstance(c, dict)]
        trovati = [x for t in testi for x in _RE_MEDIA.findall(t or "")]
        return trovati[-1] if trovati else ""
    return ""


def esegui(nome: str, argomenti: dict, username: str, messaggi: list[dict]) -> str:
    """Lo strumento chiesto da Jack. Testo per Jack (anche gli errori, detti in modo che possa riferirli)."""
    a = argomenti or {}
    try:
        if nome == "ricorda_cosa":
            foto = str(a.get("foto") or "")
            foto = (_RE_MEDIA.findall(foto) or [""])[0] or _ultima_foto(messaggi)
            c = ricorda_cosa(username, a.get("cosa"), a.get("dove") or "", foto, a.get("note") or "")
            return f"Salvato: {c['cosa']} → {c['dove'] or 'nella foto'}{' (con la foto)' if c['foto'] else ''}."
        if nome == "cerca_cosa":
            return _testo_cose(cerca_cose(username, str(a.get("cerca") or "")))
        if nome == "dimentica_cosa":
            return "Tolto." if dimentica_cosa(username, str(a.get("id") or "")) else "Non trovo quell'id: controlla con cerca_cosa."
        if nome == "crea_schede":
            n = crea_schede(username, a.get("mazzo"), a.get("schede"))
            return f"Create {n} schede nel mazzo «{a.get('mazzo')}». Sono già pronte da ripassare oggi."
        if nome == "ripasso":
            azione = a.get("azione") or "schede"
            if azione == "mazzi":
                return mazzi(username)
            if azione == "elimina":
                return f"Tolte {elimina_mazzo(username, str(a.get('mazzo') or ''))} schede."
            schede = da_ripassare(username, str(a.get("mazzo") or ""))
            if not schede:
                return "Niente da ripassare oggi: le schede tornano nei prossimi giorni. " + mazzi(username)
            return (f"{len(schede)} schede da ripassare (le prime 10; NON dire le risposte prima che l'utente risponda):\n"
                    + "\n".join(f"- [id {s['id']}] ({s['mazzo']}) D: {s['domanda']} | R: {s['risposta']}" for s in schede[:10]))
        if nome == "esito_scheda":
            s = esito_scheda(username, str(a.get("id") or ""), bool(a.get("giusta")))
            if not s:
                return "Non trovo quella scheda."
            return f"Segnato. Torna il {s['prossima']}." + ("" if da_ripassare(username) else " Erano le ultime di oggi.")
        if nome == "programma_ripasso":
            ora = programma(username, "ripasso", str(a.get("ora") or ""))
            return "Ripasso serale spento." if ora == "spento" else f"Ogni giorno alle {ora}, se ci sono schede da ripassare, glielo ricordo."
        if nome == "scrivi_diario":
            return scrivi_diario(username, a.get("testo"), a.get("umore"), a.get("sonno"), a.get("temi"))
        if nome == "leggi_diario":
            if a.get("azione") == "programma":
                ora = programma(username, "diario", str(a.get("ora") or ""))
                return "Domanda della sera spenta." if ora == "spento" else f"Ogni sera alle {ora} gli chiedo com'è andata (se non ha già scritto)."
            return andamento_diario(username, a.get("giorni") or 30)
        if nome == "chiamami":
            p = chiamami(username, a.get("testo"), str(a.get("quando") or ""), str(a.get("ripeti") or ""))
            # Riletta e con le notifiche guardate davvero, come i promemoria (21/12/2026): prima «Chiamata programmata»
            # anche a chi non ha le notifiche accese, e la chiamata non arrivava.
            if not any(str(x.get("id")) == str(p.get("id")) for x in promemoria.elenca(username)):
                return "Non fatto: la chiamata non risulta salvata. Dillo all'utente e proponi di riprovare."
            from . import push

            # Un dispositivo conta solo se la sua strada c'e' davvero: l'app Android con Firebase sul server, il
            # browser con le chiavi delle notifiche web.
            accese = any(push.arriva(str(x.get("endpoint") or "")) for x in push.sottoscrizioni_di(username))
            return (f"Chiamata programmata per {promemoria.ora_locale(p['quando'], username)}. "
                    + ("Le notifiche di Jack sono attive su almeno un dispositivo." if accese else
                       "ATTENZIONE: le notifiche di Jack non sono attive su nessun dispositivo: senza, la chiamata non "
                       "squilla (si vede solo aprendo Jack). Diglielo chiaramente: si accendono in Impostazioni › "
                       "Notifiche."))
        if nome == "naviga":
            link = link_navigatore(str(a.get("destinazione") or ""), str(a.get("mezzo") or "auto"))
            return f"Percorso pronto. Dai all'utente questo link per aprire il navigatore: {link}"
    except ValueError as exc:
        return f"Non fatto: {exc}"
    return "Strumento sconosciuto."
