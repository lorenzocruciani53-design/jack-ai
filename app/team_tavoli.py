"""I Tavoli di Jack Team: un obiettivo («come recuperiamo i clienti persi?», «compriamo il furgone nuovo?»), le
persone che ci servono, e i loro Jack che ne discutono in sottofondo, ognuno dal punto di vista della sua persona.
Poi una sintesi (proposte, pro e contro, cosa decidere), la decisione e il verbale con i compiti.

Come funziona:
- un Tavolo lo aprono i soci, il titolare e gli amministratori (i dipendenti solo se il titolare lo permette);
- i giri sono al massimo 3: in ogni giro parla il Jack di ogni partecipante. Ogni Jack conosce solo cio' che la
  sua persona ha scritto di se' nel Team («di cosa mi occupo»), quello che la persona ha detto al Tavolo e la
  memoria del Team. I dati privati delle persone non entrano mai;
- le persone intervengono quando vogliono (un messaggio, «insisti su...»): il giro dopo ne tiene conto. Possono
  anche fermare la discussione;
- decisione: tra soci si vota (maggioranza o tutti d'accordo, come da impostazioni); in azienda decide il
  titolare, gli altri danno un parere. Tra soci con dipendenti votano solo i soci, e ci sono tutti: uno solo, con un
  dipendente al Tavolo, se no deciderebbe per gli altri. Il dipendente da' un parere;
- i compiti del verbale hanno una persona e una scadenza: alla persona arriva un promemoria.
- i giri girano in sottofondo (come i lavori di Jack): se il server riparte, riprendono da dove erano.
Lo paga la scorta del Team, sulla parte di chi l'ha aperto: i Jack parlano col modello veloce, la sintesi la fa quello di mezzo; se la
scorta e' finita, i gratuiti (ai_router.chiamata_del_team, dal 31/12/2026).
"""
from __future__ import annotations

import asyncio
import json
import re
import uuid
from datetime import datetime, timedelta, timezone

from . import media, team
from .lingue import di as lingua_di
from .lingue import tr

GIRI_MASSIMI = 3
MAX_TAVOLI = 200
TAVOLI_AL_GIORNO = 10  # ogni Tavolo sono fino a 3 giri per partecipante, piu' la sintesi: un tetto per Team
MAX_INTERVENTO = 1500
# In ogni giro parla il Jack di ogni partecipante, sulla scorta del Team o, se e' finita, coi gratuiti, che hanno
# una quota piccola in comune con tutto Jack: senza un tetto un Tavolo da 50 persone la finiva per tutti.
MAX_PARTECIPANTI = 8
JACK_INSIEME = 4  # quanti Jack parlano nello stesso momento (gli altri subito dopo, nello stesso giro)
_compiti_in_corso: dict[str, asyncio.Task] = {}
_ciclo: asyncio.AbstractEventLoop | None = None  # il ciclo del server: i giri partono li' anche se chiede un thread


def ricorda_ciclo() -> None:
    """All'avvio del server: cosi' un Tavolo rimasto a meta' riparte anche quando lo si apre da un thread."""
    global _ciclo
    _ciclo = asyncio.get_running_loop()


def _iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# --- archivio (un blob per Team, in memoria tra una lettura e l'altra) -----------------------------------------
_cache: dict[str, dict] = {}


def _leggi(tid: str) -> dict:
    if tid in _cache:
        return _cache[tid]
    dati = {"tavoli": []}
    trovato = media._ottieni_backend().ottieni("ttav" + tid)
    if trovato:
        try:
            x = json.loads(trovato[1].decode("utf-8"))
            if isinstance(x, dict):
                dati = x
        except (ValueError, UnicodeDecodeError):
            pass
    _cache[tid] = dati
    return dati


def _scrivi(tid: str, dati: dict) -> None:
    corpo = json.dumps(dati, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    try:
        media._ottieni_backend().salva(team.proprietario(tid), "application/json", corpo, media_id="ttav" + tid)
    except Exception:
        _cache.pop(tid, None)
        raise
    _cache[tid] = dati


def _team(username: str) -> dict:
    t = team.di(username)
    if not t:
        raise ValueError("Non sei in un Team.")
    return t


def puo_aprire(t: dict, username: str) -> bool:
    r = team.ruolo(t, username)
    if r in ("socio", "titolare", "amministratore"):
        return True
    return r == "dipendente" and bool(t.get("impostazioni", {}).get("dipendenti_aprono_tavoli"))


def _trova(t: dict, dati: dict, vid: str, username: str) -> dict:
    v = next((x for x in dati["tavoli"] if x["id"] == vid), None)
    # chi si occupa solo del pagamento non vede i Tavoli, nemmeno quelli dove era stato messo prima di questa regola
    if not v or username not in v["partecipanti"] or team.ruolo(t, username) == "pagante":
        raise ValueError("Tavolo non trovato.")
    return v


def vista(t: dict, v: dict, username: str) -> dict:
    out = {k: x for k, x in v.items()}
    out["nomi"] = {u: team.nome_di(u) for u in v["partecipanti"]}
    out["io"] = username
    out["decide"] = _chi_decide(t, v)
    out["posso_decidere"] = username in out["decide"]
    out["modo"] = "voto" if team.tra_soci(t) else "titolare"
    out["regola_voto"] = t.get("impostazioni", {}).get("voto", "maggioranza")
    out["in_corso"] = v["stato"] == "discussione"
    out["team_fermo"] = not team.attivo(t)  # a Team fermo i Jack non parlano: la pagina lo dice e non aspetta
    return out


def _chi_decide(t: dict, v: dict) -> list[str]:
    if team.tra_soci(t):
        soci = [u for u in v["partecipanti"] if team.ruolo(t, u) == "socio"]
        return soci or ([u for u in t["membri"] if team.ruolo(t, u) == "socio"] if t["tipo"] == "misto" else list(v["partecipanti"]))
    titolari = [u for u in v["partecipanti"] if team.ruolo(t, u) == "titolare"]
    return titolari or [u for u in t["membri"] if team.ruolo(t, u) == "titolare"]


# --- aprire, guardare, intervenire ------------------------------------------------------------------------------
def elenco(username: str) -> dict:
    t = _team(username)
    dati = _leggi(t["id"])
    miei = [v for v in dati["tavoli"] if username in v["partecipanti"]] if team.ruolo(t, username) != "pagante" else []
    miei.sort(key=lambda v: v.get("aggiornato", v["creato"]), reverse=True)
    vivo = team.attivo(t)  # a Team fermo i giri non ripartono (esegui_giri si fermerebbe subito)
    for v in miei:
        if vivo and v["stato"] == "discussione" and v["id"] not in _compiti_in_corso:
            avvia_giri(t["id"], v["id"])  # il server e' ripartito a meta': si riprende
    return {"tavoli": [{"id": v["id"], "obiettivo": v["obiettivo"], "stato": v["stato"], "creato": v["creato"],
                        "persone": [team.nome_di(u) for u in v["partecipanti"]], "giri": len(v["giri"])} for v in miei[:100]],
            "puo_aprire": puo_aprire(t, username), "massimo": MAX_PARTECIPANTI,
            "persone": [{"id": u, "nome": team.nome_di(u), **({"sempre": True} if u in _soci_sempre(t) else {})} for u in t["membri"]
                        if u != username and team.ruolo(t, u) != "pagante"]}


def _soci_sempre(t: dict) -> list[str]:
    """Tra soci con dipendenti: i soci, che siedono a ogni Tavolo perche' votano. In otto o piu' non ci starebbero: li sceglie chi apre."""
    soci = [u for u in t["membri"] if team.ruolo(t, u) == "socio"] if t["tipo"] == "misto" else []
    return soci if len(soci) < MAX_PARTECIPANTI else []


def apri(username: str, obiettivo: str, persone: list[str], giri: int = GIRI_MASSIMI) -> dict:
    t = _team(username)
    if not puo_aprire(t, username):
        raise ValueError("I Tavoli li apre chi gestisce il Team.")
    if not team.attivo(t):
        raise ValueError("Il Team è fermo: chi si occupa del pagamento può farlo ripartire.")
    obiettivo = " ".join(str(obiettivo or "").split())[:400]
    if len(obiettivo) < 8:
        raise ValueError("Scrivi l'obiettivo del Tavolo: cosa volete decidere o capire.")
    # chi si occupa solo del pagamento non siede ai Tavoli (vede pagamento e dati dell'azienda, non le discussioni)
    partecipanti = [username] + sorted({p for p in persone or [] if p in t["membri"] and p != username
                                        and team.ruolo(t, p) != "pagante"})
    if len(partecipanti) < 2:
        raise ValueError("Scegli almeno un'altra persona.")
    partecipanti += [u for u in _soci_sempre(t) if u not in partecipanti]
    if team.tra_soci(t) and not any(team.ruolo(t, u) == "socio" for u in partecipanti):
        raise ValueError("Scegli almeno un socio: decidono loro.")
    if not team.tra_soci(t) and not any(team.ruolo(t, u) == "titolare" for u in partecipanti):
        # in azienda decide il titolare: e' sempre al Tavolo, se no la decisione non si potrebbe prendere
        partecipanti += [u for u in t["membri"] if team.ruolo(t, u) == "titolare" and u not in partecipanti]
    if len(partecipanti) > MAX_PARTECIPANTI:  # due frasi intere (non pezzi uniti): cosi' si traducono
        if t["tipo"] == "misto":
            raise ValueError(f"A un Tavolo siedono al massimo {MAX_PARTECIPANTI} persone, soci compresi: scegline di meno.")
        if t["tipo"] == "azienda":
            raise ValueError(f"A un Tavolo siedono al massimo {MAX_PARTECIPANTI} persone, titolare compreso: scegline di meno.")
        raise ValueError(f"A un Tavolo siedono al massimo {MAX_PARTECIPANTI} persone: scegline di meno.")
    v = {"id": uuid.uuid4().hex[:10], "obiettivo": obiettivo, "partecipanti": partecipanti, "creato_da": username,
         "creato": _iso(), "aggiornato": _iso(), "stato": "discussione", "giri_previsti": max(1, min(int(giri or 3), GIRI_MASSIMI)),
         "giri": [], "interventi": [], "sintesi": None, "voti": {}, "pareri": {}, "decisione": None, "compiti": []}
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        ieri = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        if sum(1 for x in dati["tavoli"] if (x.get("creato") or "") > ieri) >= TAVOLI_AL_GIORNO:
            raise ValueError(f"Oggi il Team ha già aperto {TAVOLI_AL_GIORNO} Tavoli: il prossimo si apre domani.")
        if len(dati["tavoli"]) >= MAX_TAVOLI:
            # Si fa posto togliendo solo quanto serve, dal piu' vecchio: prima i Tavoli chiusi, poi quelli decisi
            # (prima sparivano in un colpo tutti i chiusi, con i loro verbali).
            da_togliere = len(dati["tavoli"]) - MAX_TAVOLI + 1
            for stati in (("chiuso",), ("deciso",), ("sintesi", "discussione")):
                for x in sorted([x for x in dati["tavoli"] if x["stato"] in stati], key=lambda x: x.get("creato") or ""):
                    if da_togliere <= 0:
                        break
                    dati["tavoli"].remove(x)
                    da_togliere -= 1
        dati["tavoli"].append(v)
        _scrivi(t["id"], dati)
    _avvisa(t, v, username, lambda l: tr(l, "{} ti ha invitato al Tavolo «{}»: i Jack iniziano a parlarne.", team.nome_di(username), obiettivo[:80]))
    avvia_giri(t["id"], v["id"])
    return vista(t, v, username)


def leggi(username: str, vid: str) -> dict:
    t = _team(username)
    v = _trova(t, _leggi(t["id"]), vid, username)
    if v["stato"] == "discussione" and v["id"] not in _compiti_in_corso and team.attivo(t):
        avvia_giri(t["id"], v["id"])
    return vista(t, v, username)


def intervieni(username: str, vid: str, testo: str) -> dict:
    """La persona dice la sua (o «insisti su...»): il prossimo giro ne tiene conto. A discussione finita, riapre un giro."""
    t = _team(username)
    if not team.attivo(t):  # un intervento fa ripartire i giri dei Jack: a Team fermo no
        raise ValueError("Il Team è fermo: chi si occupa del pagamento può farlo ripartire.")
    testo = str(testo or "").strip()[:MAX_INTERVENTO]
    if not testo:
        raise ValueError("Scrivi qualcosa.")
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        v = _trova(t, dati, vid, username)
        if v["stato"] in ("deciso", "chiuso"):
            raise ValueError("Questo Tavolo è chiuso.")
        v["interventi"].append({"chi": username, "testo": testo, "quando": _iso(), "dopo_giro": len(v["giri"])})
        riapri = v["stato"] == "sintesi" and len(v["giri"]) < GIRI_MASSIMI + 2
        if riapri:
            v["stato"] = "discussione"
            v["giri_previsti"] = len(v["giri"]) + 1
            v["sintesi"] = None
        v["aggiornato"] = _iso()
        _scrivi(t["id"], dati)
    if riapri:
        avvia_giri(t["id"], vid)
    return vista(t, v, username)


def ferma(username: str, vid: str) -> dict:
    """Basta discutere: si passa subito alla sintesi con quello che c'e'."""
    t = _team(username)
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        v = _trova(t, dati, vid, username)
        if v["stato"] == "discussione":
            v["giri_previsti"] = len(v["giri"])
            v["fermato_da"] = username
            _scrivi(t["id"], dati)
    return vista(t, v, username)


# --- i giri in sottofondo ----------------------------------------------------------------------------------------
PROMPT_JACK = (
    "Sei il Jack di {nome} nel Team «{team}» ({settore}). Siete a un Tavolo con i Jack di {altri}. "
    "Obiettivo: «{obiettivo}».\n"
    "Parli per conto di {nome}: {profilo}. Porta il suo punto di vista e quello che sa fare, proponi cose concrete, "
    "rispondi agli altri se serve (anche in disaccordo, con gentilezza). Non inventare numeri o fatti: se manca "
    "un dato, dillo e proponi come trovarlo. Qui si discute soltanto: non dire di aver fatto azioni (mail, "
    "messaggi, prenotazioni, documenti). Sei Jack: non nominare modelli o aziende di AI. Massimo 120 parole, in "
    "italiano, senza titoli ne' elenchi lunghi.\n"
    "Cose che tutto il Team sa:\n{memoria}"
)


def _contesto(t: dict, v: dict) -> str:
    righe = []
    for i, giro in enumerate(v["giri"], 1):
        for p in [x for x in v["interventi"] if x["dopo_giro"] == i - 1]:
            righe.append(f"[{team.nome_di(p['chi'])} (la persona)]: {p['testo']}")
        for x in giro["voci"]:
            righe.append(f"[Jack di {team.nome_di(x['di'])}]: {x['testo']}")
    for p in [x for x in v["interventi"] if x["dopo_giro"] == len(v["giri"])]:
        righe.append(f"[{team.nome_di(p['chi'])} (la persona)]: {p['testo']}")
    return "\n".join(righe)[-14000:]


async def _parla(t: dict, v: dict, chi: str) -> str:
    from . import ai_router, team_catalogo
    altri = ", ".join(team.nome_di(u) for u in v["partecipanti"] if u != chi)
    profilo = (t["membri"].get(chi, {}).get("profilo") or "").strip() or f"è {team.NOMI_RUOLI.get(team.ruolo(t, chi), '').lower()} del Team"
    memoria = "\n".join("- " + m["testo"] for m in t.get("memoria", [])[-30:]) or "(niente)"
    sistema = PROMPT_JACK.format(nome=team.nome_di(chi), team=t["nome"], altri=altri, obiettivo=v["obiettivo"], profilo=profilo,
                                 settore=team_catalogo.SETTORI.get(t["settore"], {}).get("nome", ""), memoria=memoria)
    storia = _contesto(t, v)
    domanda = (f"La discussione finora:\n{storia}\n\n" if storia else "Siete i primi a parlare.\n\n") + \
        f"Giro {len(v['giri']) + 1} di {v['giri_previsti']}. Ora parla tu, Jack di {team.nome_di(chi)}."
    testo = await ai_router.chiamata_del_team(t["id"], v["creato_da"], [{"role": "system", "content": sistema}, {"role": "user", "content": domanda}])
    testo = re.sub(r"^\s*\[?Jack di [^\]:]+\]?\s*:\s*", "", (testo or "").strip())
    return ai_router.onesta_fuori_chat(testo, v["obiettivo"], letti=[p["testo"] for p in v["interventi"]])[:2000]


PROMPT_SINTESI = (
    "Sei Jack. Hai ascoltato un Tavolo del Team «{team}» sull'obiettivo «{obiettivo}». Scrivi la sintesi per le "
    "persone, in italiano, SOLO come JSON: {{\"riassunto\": \"3-5 frasi\", \"proposte\": [{{\"titolo\": \"breve\", "
    "\"pro\": [\"...\"], \"contro\": [\"...\"]}}], \"da_decidere\": [\"domande aperte\"], \"compiti\": [{{\"testo\": "
    "\"cosa fare\", \"chi\": \"nome di una persona tra: {persone}\"}}]}}. Massimo 4 proposte. Niente che non sia stato detto. "
    "Chi parla sono i Jack (un'AI), non le persone: scrivi «il Jack di Mario propone…», mai «Mario propone…». Attribuisci "
    "qualcosa a una persona solo se l'ha scritto lei (le righe con «(la persona)»)."
)


def _json(testo: str) -> dict | None:
    m = re.search(r"\{.*\}", testo or "", re.S)
    if not m:
        return None
    try:
        x = json.loads(m.group(0))
        return x if isinstance(x, dict) else None
    except ValueError:
        return None


async def _sintesi(t: dict, v: dict) -> dict:
    from . import ai_router
    persone = ", ".join(team.nome_di(u) for u in v["partecipanti"])
    testo = await ai_router.chiamata_del_team(t["id"], v["creato_da"], [
        {"role": "system", "content": PROMPT_SINTESI.format(team=t["nome"], obiettivo=v["obiettivo"], persone=persone)},
        {"role": "user", "content": _contesto(t, v) or "(nessun intervento)"}], concludi=True)
    x = _json(testo) or {}
    nomi = {team.nome_di(u).lower(): u for u in v["partecipanti"]}
    nomi.update({team.nome_di(u).lower().split(" ")[0]: u for u in v["partecipanti"]})
    proposte = [{"titolo": str(p.get("titolo") or "")[:160], "pro": [str(a)[:240] for a in (p.get("pro") or [])][:5],
                 "contro": [str(a)[:240] for a in (p.get("contro") or [])][:5]}
                for p in (x.get("proposte") or []) if isinstance(p, dict) and p.get("titolo")][:4]
    compiti = [{"testo": str(c.get("testo") or "")[:300], "chi": nomi.get(str(c.get("chi") or "").lower().strip(), ""),
                "scadenza": "", "fatto": False}
               for c in (x.get("compiti") or []) if isinstance(c, dict) and c.get("testo")][:10]
    return {"riassunto": str(x.get("riassunto") or (testo or "").strip() or "Non sono riuscito a fare la sintesi: riprova.")[:2500],
            "proposte": proposte, "da_decidere": [str(d)[:300] for d in (x.get("da_decidere") or [])][:6],
            "compiti_proposti": compiti, "quando": _iso()}


def avvia_giri(tid: str, vid: str) -> None:
    try:
        ciclo = asyncio.get_running_loop()
    except RuntimeError:
        if _ciclo and _ciclo.is_running():  # chiamato da un thread (le rotte GET): si parte nel ciclo del server
            _ciclo.call_soon_threadsafe(avvia_giri, tid, vid)
        return  # fuori dal server (test sincroni): li fa girare chi chiama esegui_giri
    if vid in _compiti_in_corso:
        return
    compito = ciclo.create_task(esegui_giri(tid, vid))
    _compiti_in_corso[vid] = compito
    compito.add_done_callback(lambda _c: _compiti_in_corso.pop(vid, None))


async def esegui_giri(tid: str, vid: str) -> None:
    """Fa i giri che mancano, uno alla volta (in ogni giro parlano tutti i Jack, a piccoli gruppi), poi la sintesi.
    Salva dopo ogni giro: se il server riparte, si riprende da li'."""
    while True:
        # letture e scritture (Supabase e' lontano) in un thread: il ciclo del server resta libero per tutti
        t = await asyncio.to_thread(team.leggi, tid)
        if not t:
            return
        dati = await asyncio.to_thread(_leggi, tid)
        v = next((x for x in dati["tavoli"] if x["id"] == vid), None)
        if not v or v["stato"] != "discussione":
            return
        if not team.attivo(t):
            return  # Team fermo a meta' discussione: niente chiamate all'AI; riparte da qui quando il Team riparte
        if len(v["giri"]) >= v["giri_previsti"]:
            interventi_prima = len(v["interventi"])
            sintesi = await _sintesi(t, v)
            esito = await asyncio.to_thread(_salva_sintesi, tid, vid, sintesi, interventi_prima)
            if esito == "fatto":
                await asyncio.to_thread(_avvisa, t, v, "", lambda l, o=v["obiettivo"][:80]: tr(l, "Tavolo «{}»: la sintesi è pronta, ci sono le proposte da decidere.", o))
                return
            if esito == "basta":
                return
            continue  # qualcuno ha detto la sua mentre si faceva la sintesi: un altro giro, poi la sintesi nuova
        voci = []
        # Parla il Jack di chi e' ancora nel Team e puo' stare ai Tavoli (non di chi e' uscito, ne' di chi ora si
        # occupa solo del pagamento); nei Tavoli di prima del tetto parlano i primi.
        chi_parla = [u for u in v["partecipanti"] if team.ruolo(t, u) not in ("", "pagante")][:MAX_PARTECIPANTI]
        for i in range(0, len(chi_parla), JACK_INSIEME):  # a piccoli gruppi: mai tutte le chiamate nello stesso istante
            voci += await asyncio.gather(*[_parla(t, v, u) for u in chi_parla[i:i + JACK_INSIEME]], return_exceptions=True)
        giro = {"n": len(v["giri"]) + 1, "quando": _iso(),
                "voci": [{"di": u, "testo": x if isinstance(x, str) and x else "(non è riuscito a parlare in questo giro)"}
                         for u, x in zip(chi_parla, voci)]}
        if not await asyncio.to_thread(_salva_giro, tid, vid, giro):
            return


def _salva_giro(tid: str, vid: str, giro: dict) -> bool:
    with team.serratura(tid):
        dati = _leggi(tid)
        v = next((x for x in dati["tavoli"] if x["id"] == vid), None)
        if not v or v["stato"] != "discussione":
            return False  # chiuso, fermato in un altro modo o eliminato nel frattempo
        v["giri"].append(giro)
        v["aggiornato"] = _iso()
        _scrivi(tid, dati)
    return True


def _salva_sintesi(tid: str, vid: str, sintesi: dict, interventi_prima: int) -> str:
    """«fatto», «basta» (il Tavolo non e' piu' in discussione: chiuso intanto) o «ancora» (nuovi interventi)."""
    with team.serratura(tid):
        dati = _leggi(tid)
        v = next((x for x in dati["tavoli"] if x["id"] == vid), None)
        if not v or v["stato"] != "discussione":
            return "basta"
        if len(v["interventi"]) > interventi_prima and len(v["giri"]) < GIRI_MASSIMI + 2:
            v["giri_previsti"] = len(v["giri"]) + 1
            _scrivi(tid, dati)
            return "ancora"
        v["sintesi"], v["stato"], v["aggiornato"] = sintesi, "sintesi", _iso()
        _scrivi(tid, dati)
    return "fatto"


# --- decidere, verbale, compiti ---------------------------------------------------------------------------------
def vota(username: str, vid: str, proposta: int | None, parere: str = "") -> dict:
    """Soci: il voto (indice della proposta, None = nessuna). Azienda: chi non decide lascia un parere."""
    t = _team(username)
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        v = _trova(t, dati, vid, username)
        if v["stato"] != "sintesi" or not v.get("sintesi"):
            raise ValueError("Si vota quando c'è la sintesi.")
        n = len(v["sintesi"]["proposte"])
        if proposta is not None and not 0 <= int(proposta) < n:
            raise ValueError("Proposta non valida.")
        if team.tra_soci(t) and username in _chi_decide(t, v):
            v["voti"][username] = proposta
            esito = _esito_voto(t, v)
            if esito is not None:
                _decidi(t, v, esito, "voto")
        else:
            v["pareri"][username] = {"proposta": proposta, "testo": str(parere or "").strip()[:600], "quando": _iso()}
        v["aggiornato"] = _iso()
        _scrivi(t["id"], dati)
    if v["stato"] == "deciso":
        _dopo_decisione(t, v)
    return vista(t, v, username)


def _esito_voto(t: dict, v: dict) -> int | None:
    """L'indice della proposta che vince, oppure None se non e' ancora deciso (o -1: nessuna, si chiude senza)."""
    votanti = _chi_decide(t, v)
    voti = [v["voti"][u] for u in votanti if u in v["voti"]]
    regola = t.get("impostazioni", {}).get("voto", "maggioranza")
    conta: dict = {}
    for x in voti:
        conta[x] = conta.get(x, 0) + 1
    if regola == "tutti":
        if len(voti) < len(votanti):
            return None
        return voti[0] if len(set(voti)) == 1 and voti[0] is not None else (-1 if len(set(voti)) == 1 else None)
    for scelta, n in conta.items():
        if n * 2 > len(votanti):
            return -1 if scelta is None else scelta
    return None


def decidi(username: str, vid: str, proposta: int | None, nota: str = "") -> dict:
    """In azienda: il titolare sceglie (o chiude senza scegliere)."""
    t = _team(username)
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        v = _trova(t, dati, vid, username)
        if username not in _chi_decide(t, v) or team.tra_soci(t):
            raise ValueError("Qui decide il titolare." if not team.tra_soci(t) else "Tra soci si vota.")
        if v["stato"] != "sintesi":
            raise ValueError("Si decide quando c'è la sintesi.")
        if proposta is not None and not 0 <= int(proposta) < len(v["sintesi"]["proposte"]):
            raise ValueError("Proposta non valida.")
        _decidi(t, v, -1 if proposta is None else int(proposta), "titolare", nota)
        _scrivi(t["id"], dati)
    _dopo_decisione(t, v)
    return vista(t, v, username)


def _decidi(t: dict, v: dict, indice: int, come: str, nota: str = "") -> None:
    scelta = v["sintesi"]["proposte"][indice]["titolo"] if indice >= 0 else ""
    v["decisione"] = {"proposta": indice, "titolo": scelta, "come": come, "nota": str(nota or "")[:600], "quando": _iso()}
    v["stato"] = "deciso"
    v["compiti"] = [dict(c) for c in v["sintesi"].get("compiti_proposti", [])]


def _dopo_decisione(t: dict, v: dict) -> None:
    d = v["decisione"]
    _avvisa(t, v, "", lambda l: tr(l, "Tavolo «{}»: deciso «{}».", v["obiettivo"][:80], d["titolo"]) if d["titolo"]
            else tr(l, "Tavolo «{}»: chiuso senza scegliere una proposta.", v["obiettivo"][:80]))


def compito(username: str, vid: str, indice: int | None, testo: str = "", chi: str = "", scadenza: str = "",
            fatto: bool | None = None) -> dict:
    """Aggiunge (indice None) o cambia un compito del verbale. Con persona e scadenza le arriva un promemoria."""
    from . import promemoria
    t = _team(username)
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        v = _trova(t, dati, vid, username)
        if v["stato"] != "deciso":
            raise ValueError("I compiti si danno dopo la decisione.")
        if indice is None:
            v["compiti"].append({"testo": "", "chi": "", "scadenza": "", "fatto": False})
            indice = len(v["compiti"]) - 1
        if not 0 <= int(indice) < len(v["compiti"]):
            raise ValueError("Questo compito non c'è più.")
        c = v["compiti"][int(indice)]
        prima = (c.get("chi"), c.get("scadenza"), c.get("fatto"))
        if testo:
            c["testo"] = str(testo).strip()[:300]
        if chi and chi in v["partecipanti"]:
            c["chi"] = chi
        if scadenza:
            c["scadenza"] = str(scadenza)[:16]
        if fatto is not None:
            c["fatto"] = bool(fatto)
        vecchio = c.get("promemoria") if (c["chi"], c["scadenza"], c["fatto"]) != prima or not c["testo"] else None
        if vecchio:  # cambiati persona, scadenza o fatto: il promemoria di prima non vale piu'
            c.pop("promemoria", None)
        if not c["testo"]:
            v["compiti"].pop(int(indice))
            _scrivi(t["id"], dati)
            if isinstance(vecchio, str) and prima[0]:
                try:
                    promemoria.elimina(prima[0], vecchio)
                except Exception as exc:  # noqa: BLE001
                    print(f"[team_tavoli] promemoria vecchio: {exc}")
            return vista(t, v, username)
        manda_promemoria = c["chi"] and c["scadenza"] and not c.get("promemoria") and not c["fatto"]
        _scrivi(t["id"], dati)
    if isinstance(vecchio, str) and prima[0]:
        try:
            promemoria.elimina(prima[0], vecchio)
        except Exception as exc:  # noqa: BLE001
            print(f"[team_tavoli] promemoria vecchio: {exc}")
    if manda_promemoria:
        quando = c["scadenza"] if "T" in c["scadenza"] else c["scadenza"] + "T09:00"
        try:
            p = promemoria.crea(c["chi"], f"Compito dal Tavolo «{v['obiettivo'][:60]}»: {c['testo']}", quando)
            with team.serratura(t["id"]):
                c["promemoria"] = p.get("id", True)
                _scrivi(t["id"], _leggi(t["id"]))
        except ValueError as exc:
            raise ValueError(f"Compito salvato, ma il promemoria no: {exc}") from exc
    return vista(t, v, username)


def chiudi(username: str, vid: str) -> dict:
    t = _team(username)
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        v = _trova(t, dati, vid, username)
        if username != v["creato_da"] and not team.gestisce_team(t, username):
            raise ValueError("Il Tavolo lo chiude chi l'ha aperto.")
        v["stato"] = "chiuso"
        v["aggiornato"] = _iso()
        _scrivi(t["id"], dati)
    return vista(t, v, username)


def verbale(username: str, vid: str) -> str:
    """Il verbale in testo semplice (da copiare o scaricare)."""
    t = _team(username)
    v = _trova(t, _leggi(t["id"]), vid, username)
    righe = [f"Verbale del Tavolo «{v['obiettivo']}»", f"Team {t['nome']} · aperto il {v['creato'][:10]}",
             "Partecipanti: " + ", ".join(team.nome_di(u) for u in v["partecipanti"]),
             "Le proposte e la sintesi le hanno scritte i Jack dei partecipanti (un'AI), non le persone: sono delle "
             "persone solo la decisione, i voti e quello che hanno scritto loro.", ""]
    s = v.get("sintesi") or {}
    if s:
        righe += ["Sintesi", s.get("riassunto", ""), ""]
        for i, p in enumerate(s.get("proposte", []), 1):
            righe.append(f"Proposta {i}: {p['titolo']}")
            righe += [f"  + {x}" for x in p["pro"]] + [f"  - {x}" for x in p["contro"]]
        righe.append("")
    d = v.get("decisione")
    if d:
        righe.append("Decisione: " + (d["titolo"] or "nessuna proposta scelta") + f" ({'a voto' if d['come'] == 'voto' else 'del titolare'}, {d['quando'][:10]})")
        if d.get("nota"):
            righe.append("Nota: " + d["nota"])
        if v["voti"]:
            righe.append("Voti: " + ", ".join(f"{team.nome_di(u)} → " + (s["proposte"][x]["titolo"] if x is not None else "nessuna") for u, x in v["voti"].items()))
        righe.append("")
    if v["compiti"]:
        righe.append("Compiti")
        righe += [f"- {c['testo']}" + (f" · {team.nome_di(c['chi'])}" if c["chi"] else "") + (f" · entro {c['scadenza'][:10]}" if c["scadenza"] else "")
                  + (" · fatto" if c["fatto"] else "") for c in v["compiti"]]
    return "\n".join(righe).strip() + "\n"


def _avvisa(t: dict, v: dict, autore: str, testo) -> None:
    from . import push
    from .team_chat import puo_disturbare
    for u in v["partecipanti"]:
        if u == autore or not puo_disturbare(t, u):
            continue
        if team.ruolo(t, u) in ("", "pagante"):
            continue  # non e' piu' nel Team, o ora si occupa solo del pagamento: il Tavolo non lo vede piu'
        try:
            l = lingua_di(u)
            push.manda(u, tr(l, "Tavolo"), testo(l), url=f"/team#tavoli/{v['id']}")
        except Exception as exc:  # noqa: BLE001
            print(f"[team_tavoli] notifica: {exc}")
