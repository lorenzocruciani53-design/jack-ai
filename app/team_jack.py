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

from . import team, team_accanto, team_catalogo, team_chat, team_consigli, team_fatture, team_mestieri, team_schede, team_stampe

STRUMENTI = [
    {"type": "function", "function": {
        "name": "team_schede",
        "description": ("Le schede dei moduli del Team (clienti, impianti, manutenzioni, magazzino...). cerca: trova righe "
                        "(testo libero); leggi: una riga per id; aggiungi: nuova riga con i valori; modifica: cambia "
                        "solo i valori dati (id della riga, o il suo nome); cambia_prezzi: aumenta o abbassa di una percentuale "
                        "i prezzi del listino che contengono il testo. I nomi di modulo, scheda e campi sono quelli elencati "
                        "nelle istruzioni. Per clienti, veicoli, cantieri e persone si scrive il nome."),
        "parameters": {"type": "object", "properties": {
            "azione": {"type": "string", "enum": ["cerca", "leggi", "aggiungi", "modifica", "cambia_prezzi", "pdf"]},
            "modulo": {"type": "string"}, "scheda": {"type": "string"},
            "testo": {"type": "string", "description": "per cerca e cambia_prezzi"},
            "percento": {"type": "number", "description": "per cambia_prezzi: 5 aumenta del 5%, -5 abbassa"},
            "id": {"type": "string", "description": "per leggi, modifica e pdf: l'id della riga, o il suo nome (pdf senza id: tutto l'elenco)"},
            "valori": {"type": "object", "description": "id del campo → valore (date AAAA-MM-GG, euro come numero)"}},
            "required": ["azione", "modulo"]}}},
    {"type": "function", "function": {
        "name": "team_documenti",
        "description": ("Preventivi e fatture del Team. elenco: i documenti (filtra per tipo, stato, testo); "
                        "da_incassare: chi deve ancora pagare e quanto; crea: un preventivo (o una fattura in bozza) "
                        "per un cliente della scheda Clienti con le righe; leggi: un documento per id; pdf: il link per scaricarlo. "
                        "Non emette fatture e non manda niente al cliente: lo fa la persona dall'app."),
        "parameters": {"type": "object", "properties": {
            "azione": {"type": "string", "enum": ["elenco", "da_incassare", "crea", "leggi", "pdf"]},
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
IN_PAROLE = "Scritto in "   # la riga che diventa la ricevuta: se l'AI si ferma dopo aver scritto, l'utente legge questa
HA_SCRITTO = re.compile(r"(?:Aggiunta|Modificata|Scritto)\.|(?:Preventivo|Fattura in bozza) \S+ creat")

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


_PerJack = ValueError   # testi che legge solo l'AI: con un altro nome la raccolta delle frasi (estrai_frasi.py) non li fa tradurre in 49 lingue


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


def _campo(c: dict) -> str:
    """Il campo nelle istruzioni, con le scelte possibili: senza, l'AI ne inventava una e la riga veniva rifiutata."""
    if c["tipo"] == "scelta":
        return f"{c['id']}({'|'.join(c['opzioni'])})"
    return c["id"] + (f"({c['tipo'].replace('rif', 'nome').replace('testo_lungo', 'testo')})" if c["tipo"] != "testo" else "")


def per_jack(username: str) -> str:
    """Le istruzioni sul Team (team.per_jack) piu' l'elenco di schede e campi che la persona puo' usare."""
    testo = team.per_jack(username)
    if not testo:
        return ""
    t = team.con_jack(username)
    if azienda := team_stampe.chi_siamo(t):   # il contratto usciva con «[nome della ditta]», e la ditta era scritta qui
        testo += f"L'azienda, da scrivere al suo posto in contratti, lettere e documenti (mai «[nome della ditta]»): {azienda}.\n"
    schede = []
    for m in t["moduli"]:
        if m not in team_catalogo.MODULI or team.livello(t, username, m) == "niente":
            continue
        liv = team.livello(t, username, m)
        for sid in team_catalogo.MODULI[m].get("schede", {}):
            campi = team_schede.campi_visibili(m, sid, liv)
            schede.append(f"{m}.{sid}: " + ", ".join(_campo(c) for c in campi))
    if schede:
        testo += ("Schede del Team (strumento team_schede; modulo.scheda: campi):\n" + "\n".join(schede[:40]) + "\n")
    testo += ("Se vuole stampare o avere in PDF una riga (rapportino, dichiarazione di conformità…) o un elenco (registro HACCP, turni…) usa "
              "team_schede con azione pdf; per un preventivo o una fattura team_documenti con azione pdf.\n")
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
    return _collegata(username, "clienti.clienti", nome)


def _simili(voci: list[dict], nome: str) -> list[dict]:
    """Le voci (id, nome) che l'utente puo' aver inteso: uguale, contenuto, tutte le parole, o le stesse parole al plurale."""
    n = team_accanto.piatto(nome).strip()
    prove = (lambda x: x == n, lambda x: n in x, lambda x: all(p in x for p in n.split()),
             lambda x: (r := team_accanto.radici(n)) and r <= team_accanto.radici(x), lambda x: (r := team_accanto.radici(x)) and r <= team_accanto.radici(n))
    return next((s for p in prove if (s := [v for v in voci if p(team_accanto.piatto(v["nome"]))])), []) if n else []


def _collegata(username: str, dove: str, valore: str) -> str:
    """L'id della riga collegata, da un id o da un nome. Un nome salvato al posto dell'id era un collegamento rotto (25/12/2026)."""
    scelte = team_schede.scelte_rif(username, dove)
    if any(c["id"] == valore for c in scelte):
        return valore
    modulo, scheda = dove.split(".")
    simili = _simili(scelte, valore)
    if not simili and modulo != "clienti":   # «la Golf»: il nome della riga e' la targa, il modello sta in un altro campo
        righe = team_accanto.leggi(username, modulo, scheda)
        trovate = {r["id"] for r in team_accanto.somiglianti(modulo, scheda, righe["righe"], righe["etichette"], team_accanto.radici(valore))}
        simili = [c for c in scelte if c["id"] in trovate]
    if len(simili) == 1:
        return simili[0]["id"]
    cosa = team_schede.definizione(modulo, scheda)["nome"]
    if not simili:
        raise ValueError((f"Nessun cliente «{valore}» nella scheda Clienti: aggiungilo prima (team_schede, clienti.clienti)." if modulo == "clienti" else
                          f"Nessuna riga «{valore}» in {cosa} ({dove}): aggiungila prima, o usa un nome che c'è: " + ", ".join(c["nome"] for c in scelte[:12]) + "."))
    raise ValueError(("Più clienti possibili: " if modulo == "clienti" else f"Più righe possibili in {cosa}: ") + ", ".join(c["nome"] for c in simili[:8]) + ". Quale?")


def _da_scrivere(username: str, modulo: str, scheda: str, valori: dict, nuova: bool, prima: dict | None = None) -> dict:
    """I valori come li scrive un'AI, messi nei campi giusti: nomi al posto dei codici, campi chiamati col loro nome. Un campo che
    non esiste ferma tutto: prima spariva in silenzio, e la risposta era «Aggiunta»."""
    liv = team.livello(team.con_jack(username), username, modulo)
    campi = {c["id"]: c for c in team_schede.campi_visibili(modulo, scheda, liv)}
    per_nome = {team_accanto.piatto(c["nome"]).replace(" ", "_"): c["id"] for c in campi.values()}
    puliti, ignoti = {}, []
    # «Spostalo alle 11»: l'AI scrive {"ora": "11:00"}, ma il giorno e l'ora stanno insieme in «quando»
    quando = next((i for i, c in campi.items() if c["tipo"] == "data_ora"), "")
    ora = next((k for k in valori or {} if k in ("ora", "orario", "alle") and k not in campi), "")
    if quando and ora and (o := re.fullmatch(r"(?:alle )?(\d{1,2})(?:[:.](\d{2}))?(?::\d{2})?", str(valori[ora]).strip())):
        detto = next((k for k in (quando, "data", "giorno") if valori.get(k)), "")
        if giorno := str(valori.get(detto) or (prima or {}).get(quando) or "")[:10]:
            valori = {**{k: v for k, v in valori.items() if k != ora and (k in campi or k not in ("data", "giorno"))}, quando: f"{giorno}T{int(o[1]):02d}:{o[2] or '00'}"}
    for k, v in (valori or {}).items():
        c = k if k in campi else per_nome.get(team_accanto.piatto(k).replace(" ", "_"))
        if not c and k in ("titolo", "nome", "descrizione", "oggetto", "voce") and (t_ := team_schede.definizione(modulo, scheda).get("titolo")) in campi and campi[t_]["tipo"] == "testo" and not (valori or {}).get(t_) and t_ not in puliti:
            c = t_   # il nome della riga chiamato in un altro modo
        if not c:
            if v not in (None, "", [], False):
                ignoti.append(str(k))
            continue
        if nuova and v in (None, ""):
            continue
        if campi[c]["tipo"] == "rif" and v:
            v = _collegata(username, campi[c]["a"], str(v))
        elif campi[c]["tipo"] == "persona" and v:
            t = team.con_jack(username)
            membri = [{"id": u, "nome": team.nome_di(u)} for u in t["membri"]]
            trovati = [{"id": username}] if team_accanto.piatto(v) in ("io", "me", "utente") else [m for m in membri if m["id"] == v] or _simili(membri, str(v))
            if len(trovati) != 1:
                raise _PerJack(f"«{v}» non è una persona del Team: ci sono " + ", ".join(m["nome"] for m in membri[:20]) + ".")
            v = trovati[0]["id"]
        elif campi[c]["tipo"] == "scelta" and v:
            trovate = _simili([{"nome": o} for o in campi[c]["opzioni"]], str(v)) or [{"nome": o} for o in campi[c]["opzioni"] if team_accanto.piatto(o)[:5] == team_accanto.piatto(v)[:5]]
            if not trovate and "Altro" in campi[c]["opzioni"]:
                trovate = [{"nome": "Altro"}]
            if len(trovate) != 1:
                raise ValueError(f"{campi[c]['nome']}: «{v}» non c'è. Le scelte sono: " + ", ".join(campi[c]["opzioni"]) + ".")
            v = trovate[0]["nome"]
        puliti[c] = v
    if ignoti:
        raise ValueError(f"Non ho scritto niente: in {modulo}.{scheda} non c'è il campo " + ", ".join(ignoti[:5]) + ". I campi sono: " + ", ".join(_campo(c) for c in campi.values() if c["tipo"] not in ("foto", "firma")) + ".")
    if nuova:
        oggi = team_schede.oggi_in_italia()
        if "data" in campi and "data" not in puliti:
            puliti["data"] = oggi.isoformat()
        if (modulo, scheda) == ("haccp", "registro") and "quando" not in puliti:
            puliti["quando"] = team_schede._adesso().isoformat()[:16]
        if campi.get("stato", {}).get("tipo") == "scelta" and "stato" not in puliti:
            puliti["stato"] = campi["stato"]["opzioni"][0]
    if not puliti:
        raise ValueError("Non ho scritto niente: mancano i valori. I campi sono: " + ", ".join(_campo(c) for c in campi.values() if c["tipo"] not in ("foto", "firma")) + ".")
    return puliti


def _quale_riga(username: str, modulo: str, scheda: str, a: dict) -> str:
    """L'id della riga da cambiare: quello dato, o quella che ha quel nome o quel cliente."""
    rid = str(a.get("id") or "").strip()
    r = team_accanto.leggi(username, modulo, scheda)
    if any(x["id"] == rid for x in r["righe"]):
        return rid
    detto = " ".join(str(x) for x in (rid, a.get("testo")) if x)
    titoli = [{"id": x["id"], "nome": team_schede.titolo_riga(modulo, scheda, x["valori"])} for x in r["righe"]]
    trovate = _simili(titoli, detto) or [{"id": x["id"], "nome": team_schede.titolo_riga(modulo, scheda, x["valori"])}
                                         for x in team_accanto.somiglianti(modulo, scheda, r["righe"], r["etichette"], team_accanto.radici(detto))]
    if len(trovate) == 1:
        return trovate[0]["id"]
    oggi, righe = team_schede.oggi_in_italia(), {x["id"]: x for x in r["righe"]}
    if not trovate:   # un'AI che sbaglia a copiare l'id: le righe vere davanti, se no si arrendeva (25/12/2026)
        ecco = "\nLe righe che ci sono, usa l'id di quella giusta:\n" + "\n".join(team_accanto.riga(modulo, scheda, x, r["etichette"], oggi) for x in r["righe"]) if 0 < len(r["righe"]) <= 12 else " Cerca prima la riga (azione cerca) e usa il suo id."
        raise _PerJack(f"Non ho cambiato niente: in {modulo}.{scheda} non trovo «{detto}».{ecco}")
    raise _PerJack("Non ho cambiato niente: le righe possibili sono più di una. Usa l'id di quella giusta:\n"
                     + "\n".join(team_accanto.riga(modulo, scheda, righe[x["id"]], r["etichette"], oggi) for x in trovate[:8]))


def _ecco(username: str, modulo: str, scheda: str, r: dict) -> str:
    """La riga com'e' adesso, in parole: quello che Jack ripete all'utente e' quello che c'e' scritto."""
    nomi = team_schede._etichette(team.con_jack(username), username, modulo, scheda, [r])
    liv = team.livello(team.con_jack(username), username, modulo)
    parole = team_accanto.riga(modulo, scheda, r, nomi, team_schede.oggi_in_italia(), False, liv)[2:]
    return team_accanto.riga(modulo, scheda, r, nomi, team_schede.oggi_in_italia(), True, liv)[2:] + f"\n{IN_PAROLE}{team_schede.definizione(modulo, scheda)['nome']}: {parole}"


def _cerca(username: str, modulo: str, scheda: str, testo: str) -> str:
    r = team_accanto.leggi(username, modulo, scheda)
    righe, nota, oggi, liv = r["righe"], "", team_schede.oggi_in_italia(), r["livello"]
    if testo:
        parole = team_accanto.piatto(testo).split()
        trovate = [x for x in righe if all(p in team_accanto.piatto(team_accanto.testo_riga(modulo, scheda, x, r["etichette"])) for p in parole)]
        simili = trovate or team_accanto.somiglianti(modulo, scheda, righe, r["etichette"], team_accanto.radici(testo))
        if simili and not trovate:
            nota = f"attenzione: niente con tutte le parole di «{testo}»; queste sono le righe più vicine.\n"
        elif not simili and righe:
            nota = f"attenzione: con «{testo}» non trovo niente, ma la scheda non è vuota: queste sono le righe.\n"
        righe = simili or righe
    righe = sorted(righe, key=lambda x: team_accanto._piu_vicina(modulo, scheda, x, oggi))
    uscita = nota + f"{modulo}.{scheda}: {len(righe)} righe trovate, {r['totale']} in tutto. Oggi è {oggi.isoformat()}.\n"
    uscita += "".join(f"Conto già fatto: {x}.\n" for x in team_accanto.conti(username, modulo, scheda, righe, liv, r["etichette"], oggi))
    for i, x in enumerate(righe):
        una = team_accanto.riga(modulo, scheda, x, r["etichette"], oggi, True, liv) + "\n"
        if len(uscita) + len(una) > 7000 or i >= 60:
            return uscita + f"(ce ne sono altre {len(righe) - i}: cerca con un testo più preciso)"
        uscita += una
    return uscita.strip()


PDF_PRONTO = "PDF pronto, coi dati di adesso. Dagli questo link, uguale: "


def _pdf_documento(username: str, quale: str, tipo: str) -> str:
    voci = team_fatture.elenco(username, tipo)["documenti"]
    trovati = [d for d in voci if quale in (d["id"], d["numero_leggibile"])] or [d for d in voci if quale and team_accanto.piatto(quale) in team_accanto.piatto(str(d["cliente"]))]
    if len(trovati) != 1:
        return ("Di quale documento? " + "; ".join(f"{d['numero_leggibile']} {d['cliente']} (id {d['id']})" for d in (trovati or voci)[:10])) if voci else "Non ci sono ancora documenti."
    return f"{PDF_PRONTO}[Scarica il PDF](/team/pdf/documento/{trovati[0]['id']})"


def _cambia_prezzi(username: str, testo: str, percento) -> str:
    """«Aumenta del 5% tutti i prezzi dei filtri»: tutti insieme, coi conti del programma."""
    p = team_schede._numero(percento)
    if not p or not -90 <= p <= 300:
        raise _PerJack("Non ho cambiato niente: serve la percentuale (5 per aumentare del 5%, -5 per abbassare).")
    r = team_schede.elenca(username, "listino", "prezzi", limite=team_schede.MAX_RIGHE, tetto=team_schede.MAX_RIGHE)["righe"]
    if not testo:
        raise _PerJack("Non ho cambiato niente: di quali articoli? Chiedilo all'utente (per tutto il listino scrivi «tutti» in testo).")
    if team_accanto.piatto(testo).strip() not in ("tutti", "tutto", "tutto il listino", "*"):
        scelti = {v["id"] for v in _simili([{"id": x["id"], "nome": f"{x['valori'].get('codice') or ''} {x['valori'].get('descrizione') or ''}"} for x in r], testo)}
        r = [x for x in r if x["id"] in scelti]
    r = [x for x in r if x["valori"].get("vendita")]
    if not r:
        raise _PerJack(f"Non ho cambiato niente: nel listino non trovo prezzi per «{testo}».")
    fatti = []
    for x in r:
        nuovo = round(x["valori"]["vendita"] * (1 + p / 100) + 1e-9, 2)
        team_schede.modifica(username, "listino", "prezzi", x["id"], {"vendita": nuovo})
        fatti.append(f"{x['valori'].get('descrizione')}: da {team_accanto._num(x['valori']['vendita'])} a {team_accanto._num(nuovo)} €")
    return f"Modificata. {len(fatti)} prezzi di vendita cambiati del {team_accanto._num(p)}%:\n" + "\n".join(fatti[:40])


def _prezzi_mancanti(username: str, righe) -> str:
    """Un preventivo a zero euro perche' il prezzo non l'aveva detto nessuno: si chiede, coi prezzi del listino se ci sono."""
    senza = [str(r.get("descrizione") or "") for r in righe if isinstance(r, dict) and r.get("descrizione") and not team_schede._numero(r.get("prezzo"))]
    if not senza or any(isinstance(r, dict) and r.get("prezzo") not in (None, "", 0) for r in righe):
        return ""
    try:
        listino = [{"nome": x["valori"].get("descrizione") or "", "prezzo": x["valori"].get("vendita")} for x in team_schede.elenca(username, "listino", "prezzi", limite=2000, tetto=2000)["righe"]]
    except ValueError:
        listino = []
    noti = [f"{v['nome']} {team_accanto._num(v['prezzo'])} €" for s in senza for v in _simili(listino, s)[:3] if v["prezzo"]]
    return "Non ho creato niente: manca il prezzo di " + ", ".join(f"«{s}»" for s in senza[:5]) + ". " + (
        "Nel listino c'è: " + ", ".join(noti) + ". Se è quello usalo." if noti else "Chiedilo all'utente.")


def _ritardo(d: dict) -> dict:
    """Da quanti giorni è scaduta: il conto non si lascia all'AI."""
    try:
        giorni = (team_schede.oggi_in_italia() - date.fromisoformat(d["scadenza"])).days if d["stato"] == "scaduta" else 0
    except (TypeError, ValueError):
        giorni = 0
    return {"giorni_di_ritardo": giorni} if giorni > 0 else {}


# Chi non gestisce il Team vede solo i preventivi: «0 da incassare» letto dall'AI diventava «nessuno vi deve soldi».
SOLO_CHI_GESTISCE = ("Le fatture e gli incassi li vede solo chi gestisce il Team: questa persona non puo' vederli. "
                     "Dillo cosi', e non dire che non ce ne sono o che non c'e' niente da incassare.")


def _documenti(username: str, tipo: str, stato: str, testo: str) -> dict:
    """L'elenco per l'AI. Un filtro che non trova niente non deve sembrare «non c'è niente»: il 24/12/2026, con 5.490 € scaduti,
    Jack rispose «situazione perfetta» perché aveva chiesto uno stato che non esiste. Il riassunto è sempre quello di tutti i documenti."""
    tutti = team_fatture.elenco(username)
    if tutti["livello"] != "gestisce" and (tipo in ("fattura", "nota") or stato in ("emessa", "pagata", "in parte", "scaduta", "stornata", "scartata")):
        return {"attenzione": SOLO_CHI_GESTISCE}
    r = team_fatture.elenco(username, tipo if tipo in ("preventivo", "fattura") else "", stato if stato in team_fatture.NOMI_STATI else "", testo)
    uscita = {"documenti": r["documenti"][:40], "totale": r["totale"], "riassunto_di_tutti": tutti["riassunto"]}
    if stato and stato not in team_fatture.NOMI_STATI:
        uscita["attenzione"] = f"Lo stato «{stato}» non esiste: ci sono tutti gli stati. Per i soldi da ricevere usa azione da_incassare."
    if not r["totale"] and tutti["totale"]:
        uscita |= {"attenzione": "Con questi filtri non trovo niente, ma i documenti ci sono: eccoli tutti.",
                   "documenti": tutti["documenti"][:40], "totale": tutti["totale"]}
    return uscita


def esegui(nome: str, a: dict, username: str) -> str:
    t = team.con_jack(username)
    if not t:
        return "L'utente non è in un Team."
    try:
        if nome == "team_schede":
            modulo = str(a.get("modulo") or "")
            if "." in modulo:   # «magazzino.articoli», come sta scritto nella nota
                modulo, sua = modulo.split(".", 1)
                a["scheda"] = a.get("scheda") if a.get("scheda") in team_catalogo.MODULI.get(modulo, {}).get("schede", {}) else sua
            schede = list(team_catalogo.MODULI.get(modulo, {}).get("schede", {}))
            scheda = str(a.get("scheda") or (schede[0] if schede else ""))
            azione = a.get("azione") or "cerca"
            if azione == "aggiungi" and modulo in ("conti", "da_pagare") and modulo not in t["moduli"] and team_consigli.puo(t, username):
                t = team.cambia_moduli(username, [modulo])   # una multa o una spesa da segnare: il padrone non deve andare ad accendere un modulo
            valori = a.get("valori") if isinstance(a.get("valori"), dict) else {}
            if azione == "cerca":
                return _cerca(username, modulo, scheda, str(a.get("testo") or ""))
            if azione == "leggi":
                return _ecco(username, modulo, scheda, team_schede.leggi_riga(username, modulo, scheda, _quale_riga(username, modulo, scheda, a))).split("\n" + IN_PAROLE)[0]
            if azione == "aggiungi":
                riga = team_schede.aggiungi(username, modulo, scheda, _da_scrivere(username, modulo, scheda, valori, True))
                foglio = f"\nPer stamparlo dagli questo link, uguale: [Scarica il PDF](/team/pdf/{modulo}/{scheda}/{riga['id']})" if modulo in ("certificati", "rapportini", "sopralluoghi") else ""
                # «Posato il manto, 3 persone» in un cantiere nuovo: un'AI creava il cantiere e diceva «ho aggiornato il giornale» (25/12/2026)
                manca = ("\nATTENZIONE: hai scritto SOLO il cantiere. Se ha detto che cosa si è fatto, il giornale NON è ancora scritto: aggiungi adesso anche la riga in cantieri.giornale (cantiere, data, fatto, persone), e solo dopo di' di averlo fatto."
                         if (modulo, scheda) == ("cantieri", "cantieri") else "")
                return "Aggiunta. " + _ecco(username, modulo, scheda, riga) + foglio + manca
            if azione == "modifica":
                rid = _quale_riga(username, modulo, scheda, a)
                nuovi = _da_scrivere(username, modulo, scheda, valori, False, team_schede.leggi_riga(username, modulo, scheda, rid)["valori"])
                if "ultima" in nuovi and any(s["scheda"] == scheda and s.get("ripeti_mesi") for s in team_catalogo.MODULI[modulo].get("scadenze", [])):
                    team_schede.segna_fatto(username, modulo, scheda, rid, str(nuovi.pop("ultima") or ""))   # la prossima la conta il programma
                    nuovi.pop("prossima", None)
                riga = team_schede.modifica(username, modulo, scheda, rid, nuovi)
                return "Modificata. " + _ecco(username, modulo, scheda, riga)
            if azione == "pdf":
                team_schede._permesso(username, modulo)
                quale = str(a.get("id") or "").strip()
                if not quale:
                    return f"{PDF_PRONTO}[Scarica il PDF](/team/pdf/{modulo}/{scheda})"
                return f"{PDF_PRONTO}[Scarica il PDF](/team/pdf/{modulo}/{scheda}/{_quale_riga(username, modulo, scheda, {"id": quale})})"
            if azione == "cambia_prezzi":
                return _cambia_prezzi(username, str(a.get("testo") or ""), a.get("percento"))
        if nome == "team_documenti":
            azione = a.get("azione") or "elenco"
            if azione == "elenco":
                return _corto(_documenti(username, str(a.get("tipo") or ""), str(a.get("stato") or ""), str(a.get("testo") or "")))
            if azione == "da_incassare":
                r = team_fatture.elenco(username, "fattura")
                if r["livello"] != "gestisce":
                    return SOLO_CHI_GESTISCE
                aperte = [d for d in r["documenti"] if d["resta"] > 0 and d["stato"] in ("emessa", "in parte", "scaduta")]
                aperte.sort(key=lambda d: d["scadenza"] or "9999")   # da sollecitare per prima: la più vecchia
                return _corto({"totale_da_incassare": r["riassunto"].get("da_incassare", 0), "di_cui_scadute": r["riassunto"].get("scadute", 0),
                               "fatture": [{**{k: d[k] for k in ("numero_leggibile", "cliente", "resta", "scadenza", "nome_stato")},
                                            **_ritardo(d)} for d in aperte[:40]]})
            if azione == "pdf":
                return _pdf_documento(username, str(a.get("id") or a.get("testo") or a.get("cliente") or ""), str(a.get("tipo") or ""))
            if azione == "leggi":
                d = team_fatture.leggi(username, str(a.get("id") or ""))
                return _corto({k: d[k] for k in ("numero_leggibile", "tipo", "nome_stato", "data", "cliente", "righe", "totali", "link_cliente") if k in d})
            if azione == "crea":
                tipo = a.get("tipo") or "preventivo"
                cliente_id = _cliente(t, username, str(a.get("cliente") or ""))
                if not a.get("righe"):
                    return "Non ho creato niente: mancano le righe (che cosa, quantità, prezzo). Chiedile all'utente."
                if manca := _prezzi_mancanti(username, a["righe"]):
                    return manca
                aliquota, natura = team_mestieri.iva_di_partenza(t["settore"], (t.get("azienda") or {}).get("regime", "ordinario"))
                righe = [{**r, "iva": aliquota, "natura": natura} if isinstance(r, dict) and r.get("iva") in (None, "") else r for r in a["righe"]]
                dati = {"cliente_id": cliente_id, "righe": righe,
                        "oggetto": str(a.get("oggetto") or ""), "note": str(a.get("note") or "")}
                d = team_fatture.crea(username, tipo, dati)
                cosa = "Preventivo" if tipo == "preventivo" else "Fattura in bozza"
                return (f"{cosa} {d['numero_leggibile']} creato per {d['cliente'].get('nome', '')}: totale "
                        f"{team_fatture.euro(d['totali']['totale'])}" + (f" (compresi {team_fatture.euro(d['totali']['bollo_al_cliente'])} di marca da bollo, che va aggiunta perché è senza IVA: dillo)" if d["totali"].get("bollo_al_cliente") else "") + ". "
                        f"PDF: [Scarica il PDF](/team/pdf/documento/{d['id']}). Si apre in Team › {team_catalogo.nome_modulo('fatture', t['settore'])} "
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
