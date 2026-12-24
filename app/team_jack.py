"""Jack del Team nella chat personale: gli strumenti per lavorare sui moduli parlando («aggiungi il cliente
Rossi», «fai un preventivo a Bianchi per...», «chi mi deve pagare?», «cosa scade questa settimana?», «scrivi
nel gruppo che domani si parte alle 7»).

Ogni strumento passa dalle stesse funzioni dell'app (team_schede, team_fatture, team_chat), che controllano il
permesso della persona: Jack non vede e non fa niente che la persona non potrebbe vedere o fare da sola. I campi
riservati, per chi «usa» un modulo, non arrivano proprio. Le chat private degli altri non si leggono mai.
"""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import date

from . import team, team_catalogo, team_chat, team_fatture, team_schede

STRUMENTI = [
    {"type": "function", "function": {
        "name": "team_schede",
        "description": ("Le schede dei moduli del Team (clienti, impianti, manutenzioni, magazzino...). cerca: trova righe "
                        "(testo libero); leggi: una riga per id; aggiungi: nuova riga con i valori; modifica: cambia "
                        "solo i valori dati. I nomi di modulo, scheda e campi sono quelli elencati nelle istruzioni."),
        "parameters": {"type": "object", "properties": {
            "azione": {"type": "string", "enum": ["cerca", "leggi", "aggiungi", "modifica"]},
            "modulo": {"type": "string"}, "scheda": {"type": "string"},
            "testo": {"type": "string", "description": "per cerca"},
            "id": {"type": "string", "description": "per leggi e modifica"},
            "valori": {"type": "object", "description": "id del campo → valore (date AAAA-MM-GG, euro come numero)"}},
            "required": ["azione", "modulo"]}}},
    {"type": "function", "function": {
        "name": "team_documenti",
        "description": ("Preventivi e fatture del Team. elenco: i documenti (filtra per tipo, stato, testo); "
                        "da_incassare: chi deve ancora pagare e quanto; crea: un preventivo (o una fattura in bozza) "
                        "per un cliente della scheda Clienti con le righe; leggi: un documento per id. "
                        "Non emette fatture e non manda niente al cliente: lo fa la persona dall'app."),
        "parameters": {"type": "object", "properties": {
            "azione": {"type": "string", "enum": ["elenco", "da_incassare", "crea", "leggi"]},
            "tipo": {"type": "string", "enum": ["preventivo", "fattura"]},
            "stato": {"type": "string", "enum": list(team_fatture.NOMI_STATI)}, "testo": {"type": "string"}, "id": {"type": "string"},
            "cliente": {"type": "string", "description": "nome del cliente come nella scheda Clienti"},
            "oggetto": {"type": "string"},
            "righe": {"type": "array", "items": {"type": "object", "properties": {
                "descrizione": {"type": "string"}, "quantita": {"type": "number"}, "unita": {"type": "string"},
                "prezzo": {"type": "number", "description": "prezzo unitario senza IVA"}, "iva": {"type": "integer"}},
                "required": ["descrizione"]}},
            "note": {"type": "string"}},
            "required": ["azione"]}}},
    {"type": "function", "function": {
        "name": "team_scadenze",
        "description": "Cosa scade nei moduli del Team (manutenzioni, garanzie, revisioni, documenti...) nei prossimi giorni.",
        "parameters": {"type": "object", "properties": {
            "giorni": {"type": "integer", "description": "quanti giorni avanti guardare (di base 7)"}}}}},
    {"type": "function", "function": {
        "name": "team_scrivi",
        "description": ("Scrive un messaggio a nome dell'utente in una chat del Team: «tutti» (tutto il Team), il nome di "
                        "un gruppo o di una persona (chat a due). Solo se l'utente l'ha chiesto chiaramente."),
        "parameters": {"type": "object", "properties": {
            "dove": {"type": "string", "description": "«tutti», nome del gruppo o della persona"},
            "testo": {"type": "string"}},
            "required": ["dove", "testo"]}}},
]
NOMI = {t["function"]["name"] for t in STRUMENTI}

# --- i conti dell'azienda non si cercano sul web (24/12/2026) ---------------------------------------------------
# «Come siamo messi coi soldi?» partiva con una ricerca su internet, e «che prezzo faccio a Olmi?» ci mandava il nome del cliente.
_CONTI = re.compile(r"\bchi (?:mi|ci) (?:deve|devono)\b|\bchi (?:non )?(?:mi |ci )?ha(?:nno)? (?:ancora )?(?:non )?pagato\b|\bchi (?:\w+ ){0,2}sollecit\w+"
                    r"|\b(?:quanto|cosa) (?:\w+ )?(?:abbiamo|ho|dobbiamo|devo) (?:\w+ )?(?:da )?(?:incass|fattur)\w+"
                    r"|\b(?:siamo|sono|stiamo|sto) (?:messi|messo|messa|andando) (?:\w+ ){0,2}(?:soldi|conti|incassi|fatture|pagamenti)\b"
                    r"|\b(?:mi[eo]i?|nostr[aeio]) (?:\w+ )?(?:fattur[ae]|preventiv[oi]|incassi|clienti|fatturato|azienda|ditta|attivita)\b")
_AFFARE = re.compile(r"\b(?:preventiv|fattur|sollecit)\w+|\b(?:prezzo|prezzi|sconto|offerta)\b.{0,20}\b(?:facci\w+|fare|farei|fai|propon\w+|chied\w+)\b"
                     r"|\b(?:facci\w+|fare|farei|fai|fammi|propon\w+|chied\w+)\b.{0,20}\b(?:prezzo|prezzi|sconto|offerta)\b")
_NOMI_COMUNI = {"condominio", "studio", "officina", "ristorante", "pizzeria", "albergo", "hotel", "negozio", "farmacia", "scuola", "comune",
                "impresa", "ditta", "societa", "azienda", "impianti", "servizi", "casa", "della", "delle", "degli", "dello", "srls", "snc", "soc", "coop"}
NON_SUL_WEB = ("Riguarda l'azienda dell'utente: sul web non c'è, e i nomi dei clienti non si mandano a un motore di ricerca. Leggi i dati con "
               "team_documenti, team_schede o team_scadenze. Se serve un dato generale, per esempio un prezzo di mercato, cercalo senza nomi.")


def _piatto(testo) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(testo or "").lower()) if not unicodedata.combining(c))


def _parole(testo) -> set[str]:
    return set(re.findall(r"[a-z0-9]{4,}", _piatto(testo)))


def cose_dell_azienda(domanda, username: str) -> tuple[bool, set[str]]:
    """(chiede dei conti della sua azienda, parole dei nomi dei clienti di cui chiede). Fuori da un Team: (False, vuoto)."""
    if not username or not isinstance(domanda, str) or len(domanda) > 1000:
        return False, set()
    piatto = _piatto(domanda)
    conti, affare = bool(_CONTI.search(piatto)), bool(_AFFARE.search(piatto))
    if not (conti or affare) or not team.per_jack(username):   # quasi sempre ci si ferma qui, senza leggere niente
        return False, set()
    try:
        clienti = team_schede.scelte_rif(username, "clienti.clienti")
    except Exception:  # noqa: BLE001 - senza il modulo Clienti, o senza permesso, i nomi non li ha nemmeno Jack
        clienti = []
    return conti, _parole(domanda) & {p for c in clienti for p in _parole(c["nome"])} - _NOMI_COMUNI


def non_sul_web(ricerca, azienda) -> bool:
    """Una ricerca dell'AI dentro una domanda sull'azienda: no se chiede dei conti, o se porta fuori il nome di un cliente."""
    conti, nomi = azienda or (False, set())
    return bool(conti or nomi and (not ricerca or nomi & _parole(ricerca)))


def per_jack(username: str) -> str:
    """Le istruzioni sul Team (team.per_jack) piu' l'elenco di schede e campi che la persona puo' usare."""
    testo = team.per_jack(username)
    if not testo:
        return ""
    t = team.di(username)
    schede = []
    for m in t["moduli"]:
        if m not in team_catalogo.MODULI or team.livello(t, username, m) == "niente":
            continue
        liv = team.livello(t, username, m)
        for sid in team_catalogo.MODULI[m].get("schede", {}):
            campi = team_schede.campi_visibili(m, sid, liv)
            schede.append(f"{m}.{sid}: " + ", ".join(f"{c['id']}" + (f"({c['tipo']})" if c["tipo"] not in ("testo",) else "") for c in campi))
    if schede:
        testo += ("Schede del Team (strumento team_schede; modulo.scheda: campi):\n" + "\n".join(schede[:40]) + "\n")
    testo += ("Per preventivi e fatture usa team_documenti; per le scadenze team_scadenze; per scrivere ai colleghi "
              "team_scrivi, solo se l'utente lo chiede.\n")
    if schede:
        testo += ("Se chiede un consiglio sull'attività (come va, chi sollecitare, che prezzo fare, cosa conviene) prima leggi i "
                  "numeri veri con questi strumenti e non sul web, poi di' che cosa conviene fare e perché, citando quei numeri. Se un dato "
                  "manca dillo e di' dove metterlo: mai cifre inventate. Su tasse e obblighi l'ultima parola è del commercialista.\n")
    return testo


def _corto(x, n: int = 6000) -> str:
    s = json.dumps(x, ensure_ascii=False, default=str)
    return s if len(s) <= n else s[:n] + "…"


def _cliente(t: dict, username: str, nome: str) -> str:
    nome = (nome or "").strip().lower()
    if not nome:
        raise ValueError("Per chi è? Dimmi il cliente.")
    scelte = team_schede.scelte_rif(username, "clienti.clienti")
    esatti = [c for c in scelte if c["nome"].lower() == nome]
    simili = esatti or [c for c in scelte if nome in c["nome"].lower() or all(p in c["nome"].lower() for p in nome.split())]
    if len(simili) == 1:
        return simili[0]["id"]
    if not simili:
        raise ValueError(f"Nessun cliente «{nome}» nella scheda Clienti: aggiungilo prima (team_schede, clienti.clienti).")
    raise ValueError("Più clienti possibili: " + ", ".join(c["nome"] for c in simili[:8]) + ". Quale?")


def _ritardo(d: dict) -> dict:
    """Da quanti giorni è scaduta: il conto non si lascia all'AI."""
    try:
        giorni = (team_schede.oggi_in_italia() - date.fromisoformat(d["scadenza"])).days if d["stato"] == "scaduta" else 0
    except (TypeError, ValueError):
        giorni = 0
    return {"giorni_di_ritardo": giorni} if giorni > 0 else {}


def _documenti(username: str, tipo: str, stato: str, testo: str) -> dict:
    """L'elenco per l'AI. Un filtro che non trova niente non deve sembrare «non c'è niente»: il 24/12/2026, con 5.490 € scaduti,
    Jack rispose «situazione perfetta» perché aveva chiesto uno stato che non esiste. Il riassunto è sempre quello di tutti i documenti."""
    tutti = team_fatture.elenco(username)
    r = team_fatture.elenco(username, tipo if tipo in ("preventivo", "fattura") else "", stato if stato in team_fatture.NOMI_STATI else "", testo)
    uscita = {"documenti": r["documenti"][:40], "totale": r["totale"], "riassunto_di_tutti": tutti["riassunto"]}
    if stato and stato not in team_fatture.NOMI_STATI:
        uscita["attenzione"] = f"Lo stato «{stato}» non esiste: ci sono tutti gli stati. Per i soldi da ricevere usa azione da_incassare."
    if not r["totale"] and tutti["totale"]:
        uscita |= {"attenzione": "Con questi filtri non trovo niente, ma i documenti ci sono: eccoli tutti.",
                   "documenti": tutti["documenti"][:40], "totale": tutti["totale"]}
    return uscita


def esegui(nome: str, a: dict, username: str) -> str:
    t = team.di(username)
    if not t:
        return "L'utente non è in un Team."
    try:
        if nome == "team_schede":
            modulo = str(a.get("modulo") or "")
            if "." in modulo and not a.get("scheda"):
                modulo, a["scheda"] = modulo.split(".", 1)
            schede = list(team_catalogo.MODULI.get(modulo, {}).get("schede", {}))
            scheda = str(a.get("scheda") or (schede[0] if schede else ""))
            azione = a.get("azione") or "cerca"
            valori = a.get("valori") if isinstance(a.get("valori"), dict) else {}
            if azione == "cerca":
                r = team_schede.elenca(username, modulo, scheda, str(a.get("testo") or ""), limite=30)
                if not r["totale"] and a.get("testo") and (tutte := team_schede.elenca(username, modulo, scheda, "", limite=30))["totale"]:
                    return _corto({"attenzione": f"Con «{a['testo']}» non trovo niente, ma la scheda non è vuota: queste sono le righe.",
                                   "nella_scheda": tutte["totale"], "righe": tutte["righe"], "nomi": tutte.get("etichette", {})})
                return _corto({"trovate": r["totale"], "righe": r["righe"], "nomi": r.get("etichette", {})})
            if azione == "leggi":
                return _corto(team_schede.leggi_riga(username, modulo, scheda, str(a.get("id") or "")))
            if azione == "aggiungi":
                riga = team_schede.aggiungi(username, modulo, scheda, valori)
                return "Aggiunta. " + _corto(riga, 1500)
            if azione == "modifica":
                riga = team_schede.modifica(username, modulo, scheda, str(a.get("id") or ""), valori)
                return "Modificata. " + _corto(riga, 1500)
        if nome == "team_documenti":
            azione = a.get("azione") or "elenco"
            if azione == "elenco":
                return _corto(_documenti(username, str(a.get("tipo") or ""), str(a.get("stato") or ""), str(a.get("testo") or "")))
            if azione == "da_incassare":
                r = team_fatture.elenco(username, "fattura")
                aperte = [d for d in r["documenti"] if d["resta"] > 0 and d["stato"] in ("emessa", "in parte", "scaduta")]
                aperte.sort(key=lambda d: d["scadenza"] or "9999")   # da sollecitare per prima: la più vecchia
                return _corto({"totale_da_incassare": r["riassunto"].get("da_incassare", 0), "di_cui_scadute": r["riassunto"].get("scadute", 0),
                               "fatture": [{**{k: d[k] for k in ("numero_leggibile", "cliente", "resta", "scadenza", "nome_stato")},
                                            **_ritardo(d)} for d in aperte[:40]]})
            if azione == "leggi":
                d = team_fatture.leggi(username, str(a.get("id") or ""))
                return _corto({k: d[k] for k in ("numero_leggibile", "tipo", "nome_stato", "data", "cliente", "righe", "totali", "link_cliente") if k in d})
            if azione == "crea":
                tipo = a.get("tipo") or "preventivo"
                dati = {"cliente_id": _cliente(t, username, str(a.get("cliente") or "")), "righe": a.get("righe") or [],
                        "oggetto": str(a.get("oggetto") or ""), "note": str(a.get("note") or "")}
                d = team_fatture.crea(username, tipo, dati)
                cosa = "Preventivo" if tipo == "preventivo" else "Fattura in bozza"
                return (f"{cosa} {d['numero_leggibile']} creato per {d['cliente'].get('nome', '')}: totale "
                        f"{team_fatture.euro(d['totali']['totale'])}. Si apre in Team › Preventivi e fatture "
                        f"(/team#modulo/fatture/{'preventivo' if tipo == 'preventivo' else 'fattura'}/{d['id']}), da lì "
                        "il PDF, il link per il cliente" + ("" if tipo == "preventivo" else " e «Emetti»") + ".")
        if nome == "team_scadenze":
            giorni = max(1, min(int(a.get("giorni") or 7), 120))
            s = team_schede.scadenze(t, team_schede.oggi_in_italia(), giorni, username)
            return _corto([{k: x.get(k) for k in ("testo", "titolo", "data", "mancano", "modulo")} for x in s[:40]]) if s else "Niente in scadenza."
        if nome == "team_scrivi":
            dove = str(a.get("dove") or "tutti").strip().lower()
            elenco = team_chat.elenco(username)["conversazioni"]
            if dove in ("tutti", "tutto il team", "gruppo", "team"):
                cid = "tutti"
            else:
                c = next((c for c in elenco if c["nome"].lower() == dove and c["tipo"] != "bacheca"), None)
                if not c:
                    persona = next((u for u in t["membri"] if u != username and (team.nome_di(u).lower() == dove or team.nome_di(u).lower().split(" ")[0] == dove)), None)
                    if not persona:
                        return f"Non trovo «{dove}» tra le chat e le persone del Team."
                    c = team_chat.apri_a_due(username, persona)
                cid = c["id"]
            team_chat.manda(username, cid, str(a.get("testo") or ""))
            return "Scritto."
    except ValueError as exc:
        return str(exc)
    return "Strumento sconosciuto."


def etichetta_passo(nome: str, a: dict) -> str:
    return {"team_schede": "Guardo le schede del Team" if (a.get("azione") or "cerca") in ("cerca", "leggi") else "Aggiorno le schede del Team",
            "team_documenti": "Preparo il documento" if a.get("azione") == "crea" else "Guardo preventivi e fatture",
            "team_scadenze": "Guardo le scadenze del Team",
            "team_scrivi": "Scrivo nella chat del Team"}.get(nome, "Lavoro sul Team")
