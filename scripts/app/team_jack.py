"""Jack del Team nella chat personale: gli strumenti per lavorare sui moduli parlando («aggiungi il cliente
Rossi», «fai un preventivo a Bianchi per...», «chi mi deve pagare?», «cosa scade questa settimana?», «scrivi
nel gruppo che domani si parte alle 7»).

Ogni strumento passa dalle stesse funzioni dell'app (team_schede, team_fatture, team_chat), che controllano il
permesso della persona: Jack non vede e non fa niente che la persona non potrebbe vedere o fare da sola. I campi
riservati, per chi «usa» un modulo, non arrivano proprio. Le chat private degli altri non si leggono mai.
"""
from __future__ import annotations

import json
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
            "stato": {"type": "string"}, "testo": {"type": "string"}, "id": {"type": "string"},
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
                r = team_fatture.elenco(username, str(a.get("tipo") or ""), str(a.get("stato") or ""), str(a.get("testo") or ""))
                return _corto({"documenti": r["documenti"][:40], "totale": r["totale"], "riassunto": r["riassunto"]})
            if azione == "da_incassare":
                r = team_fatture.elenco(username, "fattura")
                aperte = [d for d in r["documenti"] if d["resta"] > 0 and d["stato"] in ("emessa", "in parte", "scaduta")]
                return _corto({"totale_da_incassare": r["riassunto"].get("da_incassare", 0),
                               "fatture": [{k: d[k] for k in ("numero_leggibile", "cliente", "resta", "scadenza", "nome_stato")} for d in aperte[:40]]})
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
            s = team_schede.scadenze(t, date.today(), giorni, username)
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
