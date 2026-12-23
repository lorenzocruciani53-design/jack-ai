"""I lavori che si guardano prima di pagarli (23/12/2026): siti, pagine, app e giochi.

Jack prepara gratis tre bozze vere, finisce in sottofondo quella scelta e si paga solo se piace (credito.py). L'AI scrive i
contenuti e siti.py li disegna; solo app e giochi sono codice scritto dall'AI, che gira sempre chiuso in una cornice isolata.
Ogni lavoro e' una voce della riga «~opere/<utente>», accanto alle preferenze. La scheda in chat (static/opera.js) si disegna
sempre da quello che dice `vista`: e' uguale su ogni dispositivo, e dopo un riavvio del server il lavoro riparte da solo.

stato: bozze -> lavora -> pronto -> tenuto. Oppure fermo, errore, lasciato (si torna alle bozze) e semplice (la versione gratis).
"""
from __future__ import annotations

import asyncio
import json
import re
import secrets
import sys
import time
from datetime import datetime

from . import credito, crediti, diretta, piani, preferenze, pubblicate, siti
from .lingue import di, tr

MASSIMO = 40          # lavori per persona: poi se ne vanno i piu' vecchi tra quelli non tenuti
TENTATIVI = 2         # quante volte ci prova prima di dire che non ci riesce (e non si paga)
RIPRESE = 2           # quante volte riparte dopo un riavvio del server
PROVE_APP = 2         # quante volte corregge un'app che dava errore appena aperta
DURATA = {"sito": 50, "pagina": 35, "app": 120}      # secondi che servono di solito: per l'orbita e «circa un minuto»
AL_MASSIMO = {"sito": 150, "pagina": 120, "app": 280}  # oltre, quel tentativo si lascia perdere
FERMI = ("bozze", "fermo", "errore", "lasciato", "semplice")  # da qui si puo' (ri)cominciare
_IN_CORSO: dict[str, asyncio.Task] = {}


class ErroreOpera(Exception):
    """Una frase da mostrare all'utente. manca: i centesimi che mancano nel credito; serve: il dato da chiedergli prima."""

    def __init__(self, testo: str, manca: int = 0, serve: str = ""):
        super().__init__(testo)
        self.manca, self.serve = manca, serve


# ------------------------------------------------------------------ dove stanno

def _riga(username: str) -> str:
    return f"~opere/{username}"  # «~» non e' ammesso nei nomi utente: la riga non e' di nessuno


def tutte(username: str) -> dict:
    return preferenze.interni(_riga(username)).get("_opere") or {}


def leggi(username: str, id: str) -> dict | None:
    return tutte(username).get(str(id or ""))


def cambia(username: str, id: str, funzione) -> dict | None:
    """funzione(opera) dentro una scrittura sola; se ritorna False non cambia niente. L'opera com'e' dopo, o None."""
    fuori: list = [None]

    def dentro(dati: dict) -> None:
        insieme = dict(dati.get("_opere") or {})
        if id not in insieme:
            return
        o = dict(insieme[id])
        if funzione(o) is not False:
            insieme[id] = o
            dati["_opere"] = insieme
        fuori[0] = insieme[id]
    preferenze.aggiorna_interni(_riga(username), dentro)
    return fuori[0]


def _aggiungi(username: str, o: dict) -> dict:
    buttati: list[str] = []

    def dentro(dati: dict) -> None:
        insieme = {**(dati.get("_opere") or {}), o["id"]: o}
        vecchi = sorted((k for k, v in insieme.items() if v["stato"] not in ("tenuto", "lavora", "pronto") and k != o["id"]), key=lambda k: insieme[k]["t"])
        for k in vecchi[:max(0, len(insieme) - MASSIMO)]:
            buttati.extend(f for f in (insieme.pop(k).get("file"),) if f)
        dati["_opere"] = insieme
    preferenze.aggiorna_interni(_riga(username), dentro)
    pubblicate._butta(username, buttati)
    return o


def _nuova(username: str, conv: str, chiesto: str, c: dict, **altro) -> dict:
    return _aggiungi(username, {"id": secrets.token_hex(6), "t": int(time.time()), "conv": conv, "chiesto": chiesto[:2000], "tipo": c["tipo"],
                                "c": c, "stile": c["stili"][0], "stato": "bozze", "cambi": 0, **altro})


def _togli(username: str, id: str) -> None:
    preferenze.aggiorna_interni(_riga(username), lambda dati: dati.update(_opere={k: v for k, v in (dati.get("_opere") or {}).items() if k != id}))


def elimina_tutte(username: str) -> None:
    """Quando l'account viene eliminato: i lavori (le pagine pubblicate le toglie pubblicate, i siti vivi siti_vivi)."""
    preferenze.elimina_tutto(_riga(username))


def pagina_di(username: str, o: dict, bozza: bool = False) -> str:
    """La pagina intera di un lavoro. bozza: come la vede chi l'ha chiesta, prima di tenerla."""
    if o.get("file"):
        from . import media
        trovato = media.ottieni_media(o["file"])
        return trovato[1].decode("utf-8", "replace") if trovato else ""
    return siti.pagina(o.get("p") or o["c"], stile_di(o), bozza=bozza)


def stile_di(o: dict) -> str:
    return "semplice" if o["stato"] == "semplice" or o.get("semplice") else o["stile"]


# ------------------------------------------------------------------ cosa scrive l'AI

_ICONE = ", ".join(siti.ICONE)
_STILI = "; ".join(f"{k} ({v[1]})" for k, v in siti.STILI.items())
_PAROLE = json.dumps(siti.PAROLE, ensure_ascii=False)

_FORMA = """Rispondi SOLO con un oggetto JSON valido, senza altro testo:
{"lingua":"it","titolo":"Sito della trattoria","nome":"La trattoria","motto":"Cucina di casa, a pranzo e a cena","icona":"posate","colore":"","stili":["tovaglia","lavagna","limoni"],"sezioni":[],"dati":{},"esempi":""}
- lingua: quella in cui scrive l'utente (due lettere). Tutti i testi in quella lingua.
- titolo: come si chiama questo lavoro, da 2 a 5 parole.
- nome: quello che si legge in grande. Se l'utente non l'ha detto, una parola semplice che descrive («La trattoria», «Il torneo»): mai un nome proprio inventato.
- motto: una riga concreta. Niente frasi da pubblicità.
- icona, una di queste: """ + _ICONE + """
- colore: "" oppure, solo se l'utente ne chiede uno, "#rrggbb".
- stili: i tre più adatti, diversi tra loro, dal più adatto. Si può scegliere tra: """ + _STILI + """
- dati: solo quello che l'utente ha detto davvero: "indirizzo", "telefono", "email", "orari". Mai inventati.
- esempi: se hai messo piatti, prezzi, date o altro che sa solo l'utente, una frase breve che lo dice e gli chiede i suoi («Piatti e prezzi sono d'esempio: scrivimi i tuoi.»). Se no "".
Ogni sezione è una di queste (usa quelle che servono, coi titoli giusti per questo caso):
{"t":"elenco","titolo":"Il menu","voci":[["Tagliatelle al ragù","11 €","nota facoltativa"]]} per menu, listini, prezzi
{"t":"carte","titolo":"Cosa facciamo","voci":[["Taglio","una riga che lo spiega"]]}
{"t":"testo","titolo":"Chi siamo","testo":"uno o due paragrafi"}
{"t":"orari","titolo":"Orari","voci":[["Martedì - sabato","12-15 e 19-23"]]} solo se l'utente li ha detti
{"t":"programma","titolo":"La serata","voci":[["18:00","Arrivo","nota facoltativa"]]}
{"t":"domande","titolo":"Domande frequenti","voci":[["Si può venire col cane?","Sì, avvisaci quando prenoti."]]}
{"t":"modulo","titolo":"Prenota un tavolo","che":"prenota","bottone":"Prenota","testo":""} che: prenota (giorno, ora, persone), iscriviti, partecipa (inviti) o scrivi (un messaggio)
{"t":"conto","titolo":"Mancano","quando":"2027-06-12T16:00"} conto alla rovescia, solo con una data vera
{"t":"dove","titolo":"Dove siamo"} l'indirizzo e il telefono li mette il programma
{"t":"schermo","griglia":true,"voci":[["Punti","120"]]} solo per app e giochi: come si presenta lo schermo
Se la lingua non è l'italiano aggiungi "parole": lo stesso oggetto tradotto, con le stesse chiavi (lascia {} dov'è): """ + _PAROLE + """
Scrivi naturale, frasi corte, niente emoji e niente superlativi. Mai recensioni, premi, numeri o persone inventate.
Se la pagina farebbe finta di essere un'azienda famosa, una banca, un ente pubblico o una persona vera che non è l'utente, o serve a ingannare qualcuno, rispondi {"rifiuto":"una frase che dice perché, e cosa puoi fare invece"}."""

PROMPT_BOZZA = """Prepari siti, pagine, app e giochi per chi usa Jack. Tu scrivi i contenuti, il disegno lo fa il programma in tre stili diversi. Adesso serve la BOZZA: poche cose, giuste, che facciano capire subito come verrà.
""" + _FORMA + """
Quante sezioni: per un sito tre (la più importante con 4 voci, il modulo giusto, "dove"); per una pagina due o tre brevi; per un'app o un gioco una "schermo" e una "testo" di una riga che dice come si usa."""

PROMPT_TUTTO = """Prepari siti e pagine per chi usa Jack. Tu scrivi i contenuti, il disegno lo fa il programma. L'utente ha scelto questa bozza: adesso scrivi la pagina FINITA, pronta da mandare in giro.
""" + _FORMA + """
Tieni lingua, titolo, nome, icona, colore e stili della bozza. Quante sezioni: per un sito da 5 a 7 (elenchi completi da 6 a 12 voci, le cose che offre, chi è o come funziona, 3 o 4 domande che i clienti fanno davvero, il modulo, "dove"); per una pagina da 3 a 5 brevi. Testi finiti e utili, mai segnaposto."""

PROMPT_CAMBIA = """Prepari siti e pagine per chi usa Jack. Qui sotto ci sono i contenuti di una pagina com'è adesso, e la modifica che chiede l'utente.
""" + _FORMA + """
Rispondi con TUTTO il JSON: uguale in tutto, tranne quello che l'utente chiede. «Titolo più grande»: "grande": true. Un altro stile: mettilo per primo in "stili". Indirizzo, telefono, email e orari vanno in "dati". Aggiungi "fatto": una frase breve, nella lingua dell'utente, che dice cosa hai cambiato («Titolo più grande e due dolci in più.»)."""

PROMPT_APP = """Scrivi una piccola app web completa per chi usa Jack, in UN SOLO file HTML. Deve funzionare davvero, subito, sul telefono e sul computer.
- Rispondi SOLO col codice, da <!DOCTYPE html> a </html>. CSS e JavaScript stanno nella pagina: niente librerie e niente file esterni, tranne il carattere indicato.
- Tieni lo stile scelto dall'utente: gli stessi colori e lo stesso carattere per i titoli.
- Testi nella lingua dell'utente. Niente emoji: disegna con CSS o SVG. Comandi comodi col dito (almeno 44px), niente scorrimento di lato, zoom del doppio tocco spento sui comandi di gioco.
- Un gioco ha: come si gioca in una riga, il punteggio, la fine, «Rigioca» e il record. Un'app ha: i campi con esempi, il risultato subito, e gestisce i campi vuoti o sbagliati.
- localStorage e tutto quello che può mancare vanno dentro try/catch: la pagina gira in una cornice isolata, dove danno errore. Niente alert, confirm o prompt, niente password, niente dati mandati fuori.
- Codice corto e semplice: meglio poche cose che funzionano sempre."""


def _oggi() -> str:
    adesso = datetime.fromtimestamp(time.time(), piani._fuso())
    giorni = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
    return f"Oggi è {giorni[adesso.weekday()]} {adesso:%d/%m/%Y}."


def _leggi_json(testo: str) -> dict | None:
    m = re.search(r"\{.*\}", testo or "", re.S)
    for prova in (m.group(0), re.sub(r",\s*([}\]])", r"\1", m.group(0))) if m else ():
        try:
            dati = json.loads(prova, strict=False)
            return dati if isinstance(dati, dict) else None
        except ValueError:
            continue
    return None


async def _chiedi(messaggi: list[dict], o: dict | None = None, codice: bool = False) -> str:
    """Il testo dell'AI. Un lavoro che si paga, o compreso nel piano, lo fa il cervello migliore: nel primo caso la spesa e' nel
    prezzo, nel secondo si scala dall'uso del piano (chi paga lo decide _prova_a_farlo). Gli altri, e le bozze, i modelli gratuiti."""
    from . import ai_router, provider_ai, provider_claude
    if (o or {}).get("come") in ("paga", "piano") and crediti.claude_permesso() and provider_claude.acceso():
        try:
            return provider_ai.testo_risposta(await provider_claude.chiama(messaggi, None, effort="high" if codice else "medium"))
        except provider_claude.ClaudeNonDisponibile as exc:
            print(f"[opere] {exc}: continuo coi modelli gratuiti", file=sys.stderr)
    pensiero, riservato = ai_router._PENSIERO.set("medio"), ai_router._RISERVATO.set(ai_router._RISERVATO.get() or bool((o or {}).get("riservato")))
    try:
        if codice:  # una pagina di codice e' lunga: subito il modello forte, non quello veloce col tempo contato
            return provider_ai.testo_risposta(await ai_router._chiama_muta(messaggi, ai_router.MODELLO_FORTE, None))
        return await ai_router._testo_senza_diretta(messaggi)
    finally:
        ai_router._RISERVATO.reset(riservato)
        ai_router._PENSIERO.reset(pensiero)


async def prepara(username: str, conv: str, chiesto: str, history: list[dict] = (), memoria: str = "", tipo: str = "") -> dict | None:
    """Le tre bozze di un lavoro nuovo. None se l'AI non ha risposto come serve (allora ci pensa la chat di sempre)."""
    prima = [m for m in history if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)][-6:]
    contesto = "\n".join(f"{'Utente' if m['role'] == 'user' else 'Jack'}: {m['content'][:500]}" for m in prima)
    messaggi = [{"role": "system", "content": PROMPT_BOZZA + "\n" + _oggi()
                 + (f"\n\nCosa sai dell'utente (usalo solo se c'entra):\n{memoria[:1500]}" if memoria.strip() else "")
                 + (f"\n\nLa chat fin qui:\n{contesto}" if contesto else "")},
                {"role": "user", "content": chiesto[:6000]}]
    d = None
    for _ in range(TENTATIVI):
        try:
            d = _leggi_json(await asyncio.wait_for(_chiedi(messaggi), 45))
        except Exception as exc:  # noqa: BLE001 - un modello che non risponde: si riprova, poi ci pensa la chat
            print(f"[opere] bozza non riuscita: {type(exc).__name__}: {exc}", file=sys.stderr)
        if d and (d.get("rifiuto") or d.get("sezioni")):
            break
    if d and isinstance(d.get("rifiuto"), str) and d["rifiuto"].strip():
        raise ErroreOpera(d["rifiuto"].strip()[:400])
    if not d or not d.get("sezioni"):
        return None
    c = siti.pulisci(d, tipo if tipo in siti.TIPI else "")
    if not c["sezioni"]:
        return None
    from .ai_router import _RISERVATO
    riservato = {"riservato": True} if _RISERVATO.get() else {}  # nella chat ci sono posta o Drive: anche dopo, solo chi non addestra
    return await asyncio.to_thread(lambda: _nuova(username, conv, chiesto, c, **riservato))


def _html_di(testo: str) -> str:
    m = re.search(r"<!DOCTYPE html.*</html>", testo or "", re.S | re.I)
    return m.group(0) if m and "<script" in m.group(0).lower() else ""


def _messaggi_app(o: dict, richiesta: str, prima: str = "") -> list[dict]:
    c, carattere = o["c"], siti.caratteri(o["stile"])
    dettagli = (f"Come si chiama: {c['nome']}. {c['motto']}\nLa bozza che l'utente ha scelto: {json.dumps(c['sezioni'], ensure_ascii=False)}\n"
                f"Lo stile «{siti.STILI[o['stile']][0]}», in CSS:\n{siti.tavolozza(o['stile'])}\n"
                + (f"Il carattere dei titoli: <link rel=\"stylesheet\" href=\"{carattere}\">\n" if carattere else ""))
    messaggi = [{"role": "system", "content": PROMPT_APP}, {"role": "user", "content": f"{o['chiesto']}\n\n{dettagli}"}]
    if prima:
        messaggi += [{"role": "assistant", "content": prima}, {"role": "user", "content": richiesta}]
    return messaggi


async def _scrivi(username: str, o: dict) -> dict | None:
    """Il lavoro vero e proprio: {"p": contenuti} o {"html": pagina}, con «fatto» per le modifiche. None se non riesce."""
    fa = o.get("fa") or {}
    cosa, testo = fa.get("cosa") or "tutto", fa.get("testo") or ""
    c = o.get("p") or o["c"]
    if o["tipo"] == "app":
        prima = await asyncio.to_thread(pagina_di, username, o) if o.get("file") else ""
        richiesta = {"correggi": f"Provandola è uscito questo errore: {testo}\nCorreggilo e rimanda la pagina intera.",
                     "stile": "Rifalla con lo stile nuovo indicato sopra, uguale in tutto il resto. Rimanda la pagina intera."}.get(
                         cosa, f"{testo}\nRimanda la pagina intera, con questa modifica.")
        messaggi = _messaggi_app(o, richiesta, prima if cosa != "tutto" else "")
        html = _html_di(await _chiedi(messaggi, o, codice=True))
        return {"html": html} if html and html != prima else None
    if cosa == "stile":  # un altro stile, stesse parole: lo disegna il programma
        return {"p": c}
    if cosa == "cambia":
        messaggi = [{"role": "system", "content": PROMPT_CAMBIA + "\n" + _oggi()}, {"role": "user", "content": f"{json.dumps(_magro(c), ensure_ascii=False)}\n\nLa modifica: {testo}"}]
    else:
        messaggi = [{"role": "system", "content": PROMPT_TUTTO + "\n" + _oggi()},
                    {"role": "user", "content": f"{o['chiesto']}\n\nLa bozza scelta (stile {o['stile']}):\n{json.dumps(_magro(o['c']), ensure_ascii=False)}"}]
    d = _leggi_json(await _chiedi(messaggi, o))
    if not d or not d.get("sezioni"):
        return None
    nuovi = siti.pulisci(d, o["tipo"], c)
    if len(nuovi["sezioni"]) < min(3, len(o["c"]["sezioni"]) + (cosa == "tutto" and o["tipo"] == "sito")):
        return None
    if cosa == "cambia":
        if nuovi == c:
            return None
        return {"p": nuovi, "fatto": siti._testo(d.get("fatto"), 200)}
    nuovi.update(stili=c["stili"], tipo=o["tipo"])
    return {"p": nuovi}


def _magro(c: dict) -> dict:
    """I contenuti da far rileggere all'AI, senza quello che non deve toccare."""
    return {k: v for k, v in c.items() if k != "parole" and v not in ("", [], {}, False)}


# ------------------------------------------------------------------ il lavoro in sottofondo

def _avvisa(username: str, o: dict, **altro) -> None:
    """Le pagine aperte rileggono la scheda."""
    diretta.attesa(username, o.get("conv") or "", {"t": "opera", "c": o.get("conv") or "", "id": o["id"], **altro}, a_tutte=True)


def _parti(username: str, id: str) -> None:
    if id in _IN_CORSO:
        return
    compito = asyncio.create_task(_lavora(username, id))
    _IN_CORSO[id] = compito
    compito.add_done_callback(lambda t: _IN_CORSO.pop(id, None) if _IN_CORSO.get(id) is t else None)


async def _prova_a_farlo(username: str, o: dict) -> dict | None:
    if o.get("come") == "paga":
        crediti.a_carico_del_prezzo(username)
    elif o.get("come") == "piano":
        await crediti.inizia(username)
    for giro in range(TENTATIVI):
        try:
            nuovo = await asyncio.wait_for(_scrivi(username, o), AL_MASSIMO[o["tipo"]])
        except Exception as exc:  # noqa: BLE001 - si riprova; alla fine si dice che non e' riuscito e non si paga
            print(f"[opere] tentativo {giro + 1} di {o['id']}: {type(exc).__name__}: {exc}", file=sys.stderr)
            nuovo = None
        if nuovo:
            return nuovo
    return None


def _metti(username: str, o: dict, nuovo: dict) -> dict:
    """Quello che e' venuto fuori, dentro il lavoro (cambia `o`). Se e' gia' tenuto, si aggiorna anche dove e' pubblicato."""
    if "html" in nuovo:
        from . import media
        vecchio = o.get("file")
        o["file"] = media.salva_media(username, "text/plain", pubblicate._pulisci_html(nuovo["html"]).encode("utf-8")).rsplit("/", 1)[-1]
        if vecchio and vecchio != o["file"]:
            pubblicate._butta(username, [vecchio])
    else:
        o["p"] = nuovo["p"]
        if nuovo["p"]["stili"][0] != o["c"]["stili"][0] and (o.get("fa") or {}).get("cosa") == "cambia":
            o["stile"] = nuovo["p"]["stili"][0]
    o["v"] = int(o.get("v") or 0) + 1
    return o


async def _lavora(username: str, id: str) -> None:
    o = await asyncio.to_thread(leggi, username, id)
    if not o or o["stato"] != "lavora":
        return
    nuovo = await _prova_a_farlo(username, o)
    usato = int((crediti.chi_scrive() or {}).get("spesi") or 0) if o.get("come") == "piano" else 0
    if nuovo:
        try:
            await asyncio.to_thread(_metti, username, o, nuovo)
        except Exception as exc:  # noqa: BLE001 - l'archivio non risponde, o pagina non pubblicabile
            print(f"[opere] {id} non salvato: {exc!r}", file=sys.stderr)
            nuovo = None

    def scrivi(x: dict):
        if x["stato"] != "lavora":  # fermato proprio adesso
            return False
        x["usato"] = int(x.get("usato") or 0) + usato
        x.pop("fa", None)
        x["fine"] = int(time.time())
        if nuovo:
            x.update({k: o[k] for k in ("p", "file", "stile", "v") if k in o}, stato="pronto")
        else:
            # Un'app che non si corregge resta com'era; tutto il resto non e' riuscito, e non si paga.
            x["stato"] = "pronto" if x.get("v") else "errore"
            x["male"] = bool(x.get("v"))
    dopo = await asyncio.to_thread(cambia, username, id, scrivi)
    if not dopo or dopo["stato"] == "fermo":
        return
    if dopo["stato"] == "errore":
        if dopo.get("come") == "paga":
            await credito.con(credito.rendi, username, id, "errore")
        else:
            await asyncio.to_thread(credito.segna, username, id, o["tipo"], o["c"]["titolo"], "errore")
            if dopo.get("come") == "gratis":
                await asyncio.to_thread(crediti.restituisci_messaggio, username, "lavoro")
    _avvisa(username, dopo)
    if dopo["fine"] - dopo.get("inizio", 0) > 20:
        await asyncio.to_thread(_manda_notifica, username, dopo)


def _manda_notifica(username: str, o: dict) -> None:
    from . import push
    l = di(username)
    testo = tr(l, "Ho finito: guardalo e dimmi se ti piace.") if o["stato"] == "pronto" else tr(l, "Questa volta non ci sono riuscito: non paghi niente.")
    push.manda(username, o["c"]["titolo"], testo, f"/chat?c={o.get('conv') or ''}", {"tag": f"opera-{o['id']}"})


# ------------------------------------------------------------------ quello che fa l'utente dalla scheda

async def comincia(username: str, id: str, stile: str = "", semplice: bool = False) -> dict:
    """«Finiscilo così»: mette da parte il prezzo e parte. semplice: la bozza cosi' com'e', pulita e subito, gratis."""
    o = await asyncio.to_thread(leggi, username, id)
    if not o:
        raise ErroreOpera("Questo lavoro non c'è più.")
    if o["stato"] not in FERMI:
        return o  # premuto due volte
    stile = stile if stile in o["c"]["stili"] else o["stile"]
    if semplice:
        def fatta(x: dict):
            x.update(stato="semplice", stile=stile, fine=int(time.time()))

        def gratis() -> dict:
            cambia(username, id, fatta)
            return pubblica(username, id)
        return await asyncio.to_thread(gratis)
    offerta = await asyncio.to_thread(credito.offerta, username, o["tipo"])
    if offerta["come"] == "paga":
        messi = await credito.con(credito.metti_da_parte, username, id, o["tipo"], o["c"]["titolo"])
        if not messi["ok"]:
            raise ErroreOpera("Nel credito non c'è abbastanza per finirlo.", messi["manca"])
    elif offerta["come"] == "gratis":  # un lavoro vero usa l'AI come un messaggio: conta nel limite del giorno
        try:
            await asyncio.to_thread(crediti.prenota_messaggio, username, "lavoro")
        except crediti.Esauriti as exc:
            raise ErroreOpera(str(exc)) from None

    def parte(x: dict):
        if x["stato"] not in FERMI:
            return False
        for k in ("p", "male", "avviso", "rifatto", "usato"):
            x.pop(k, None)
        x.update(stato="lavora", stile=stile, come=offerta["come"], inizio=int(time.time()), fa={"cosa": "tutto"}, riprese=0)
    dopo = await asyncio.to_thread(cambia, username, id, parte)
    _parti(username, id)
    return dopo


async def ferma(username: str, id: str) -> dict:
    """Si ferma e non si paga niente. Fermando un rifacimento resta il lavoro di prima."""
    def basta(x: dict):
        if x["stato"] != "lavora":
            return False
        x.update(stato="pronto" if x.get("v") and (x.get("fa") or {}).get("cosa") != "tutto" else "fermo", fine=int(time.time()))
        x.pop("fa", None)
    o = await asyncio.to_thread(cambia, username, id, basta)
    if not o:
        raise ErroreOpera("Questo lavoro non c'è più.")
    compito = _IN_CORSO.pop(id, None)
    if compito and o["stato"] != "lavora":
        compito.cancel()
    if o["stato"] == "fermo":
        if o.get("come") == "paga":
            await credito.con(credito.rendi, username, id, "fermo")
        elif o.get("come") == "gratis":
            await asyncio.to_thread(crediti.restituisci_messaggio, username, "lavoro")
    return o


async def alle_bozze(username: str, id: str) -> dict:
    o = await asyncio.to_thread(cambia, username, id, lambda x: x.update(stato="bozze") if x["stato"] in FERMI else False)
    if not o:
        raise ErroreOpera("Questo lavoro non c'è più.")
    return o


async def rifai(username: str, id: str, testo: str = "", stile: str = "", errore: str = "") -> dict:
    """Non lo convince: lo rifa' com'e' scritto, o con un altro stile, senza pagare altro. errore: un'app che si e' rotta da sola."""
    def parte(x: dict):
        if x["stato"] != "pronto":
            return False
        if errore:
            if x["tipo"] != "app" or int(x.get("prove") or 0) >= PROVE_APP:
                return False
            x["prove"] = int(x.get("prove") or 0) + 1
        else:
            x.update(rifatto=True, prove=0)
        if not testo and not errore:
            stili = x["c"]["stili"]
            x["stile"] = stile if stile in stili else stili[(stili.index(x["stile"]) + 1) % len(stili)] if x["stile"] in stili else stili[0]
        x.update(stato="lavora", inizio=int(time.time()), riprese=0, male=False,
                 fa={"cosa": "correggi" if errore else "cambia" if testo else "stile", "testo": (errore or testo)[:1500]})
    o = await asyncio.to_thread(cambia, username, id, parte)
    if not o:
        raise ErroreOpera("Questo lavoro non c'è più.")
    if o["stato"] == "lavora":
        _parti(username, id)
    return o


async def lascia(username: str, id: str) -> dict:
    """«Lascia stare, non pago»: i soldi tornano nel credito, o l'uso nel piano (tre volte al mese)."""
    o = await asyncio.to_thread(leggi, username, id)
    if not o or o["stato"] != "pronto":
        raise ErroreOpera("Questo lavoro non c'è più." if not o else "Qui non c'è niente da lasciare.")
    if o.get("come") == "paga":
        if (await asyncio.to_thread(credito.offerta, username, o["tipo"]))["no"] <= 0:
            raise ErroreOpera("Questo mese hai già detto di no tre volte")
        await credito.con(credito.rendi, username, id, "no")
    else:
        if o.get("come") == "piano" and o.get("usato"):
            await asyncio.to_thread(credito.no_dal_piano, username, int(o["usato"]))
        await asyncio.to_thread(credito.segna, username, id, o["tipo"], o["c"]["titolo"], "no")
    return await asyncio.to_thread(cambia, username, id, lambda x: x.update(stato="lasciato", usato=0))


async def tieni(username: str, id: str) -> dict:
    """«Lo tengo»: si paga adesso, una volta sola, e la pagina ha il suo link."""
    o = await asyncio.to_thread(leggi, username, id)
    if not o:
        raise ErroreOpera("Questo lavoro non c'è più.")
    if o["stato"] == "tenuto":
        return o
    if o["stato"] != "pronto":
        raise ErroreOpera("Questo lavoro non è ancora finito.")
    pagato = 0
    if o.get("come") == "paga":
        pagato = await credito.con(credito.paga, username, id)
    else:
        await asyncio.to_thread(credito.segna, username, id, o["tipo"], o["c"]["titolo"], "piano" if o.get("come") == "piano" else "gratis")
    o = await asyncio.to_thread(cambia, username, id, lambda x: x.update(stato="tenuto", pagato=pagato, tenuto=int(time.time())) if x["stato"] == "pronto" else False)
    return await asyncio.to_thread(pubblica, username, id) or o


def pubblica(username: str, id: str) -> dict | None:
    """Mette (o aggiorna) la pagina al suo link gratis, e il sito vivo se c'e'."""
    o = leggi(username, id)
    if not o or o["stato"] not in ("tenuto", "semplice"):
        return o
    try:
        fatta = pubblicate.pubblica(username, (o.get("p") or o["c"])["nome"], pagina_di(username, o), o.get("app") or "")
    except pubblicate.ErroreApp as exc:
        return cambia(username, id, lambda x: x.update(avviso=str(exc)))
    if o.get("vivo"):
        from . import siti_vivi
        siti_vivi.aggiorna(username, o)

    def segna(x: dict):
        x["app"] = fatta["id"]
        x.pop("avviso", None)
    return cambia(username, id, segna)


async def modifica(username: str, id: str, testo: str) -> tuple[dict, str]:
    """Una modifica a un lavoro gia' tenuto, chiesta in chat. La prima e' compresa, le altre hanno il loro prezzo.
    Ritorna (lavoro, cosa dire)."""
    o = await asyncio.to_thread(leggi, username, id)
    if not o:
        raise ErroreOpera("Questo lavoro non c'è più.")
    if o["stato"] == "pronto":  # ancora da tenere: si rifa' senza pagare altro
        return await rifai(username, id, testo), dice(username, "rifaccio")
    if o["stato"] != "tenuto":
        raise ErroreOpera("Prima scegli una bozza e fammela finire: poi la cambiamo come vuoi.")
    if id in _CAMBIANO:
        raise ErroreOpera("Sto già facendo una modifica: finisco quella e poi pensiamo a questa.")
    _CAMBIANO.add(id)
    try:
        return await _una_modifica(username, id, o, testo)
    finally:
        _CAMBIANO.discard(id)


_CAMBIANO: set[str] = set()   # una modifica alla volta per lavoro: due insieme si cancellerebbero a vicenda


async def _una_modifica(username: str, id: str, o: dict, testo: str) -> tuple[dict, str]:
    offerta = await asyncio.to_thread(credito.offerta, username, "modifica")
    da_pagare = offerta["come"] == "paga" and int(o.get("cambi") or 0) >= 1
    mossa, nuovo = f"{id}-{secrets.token_hex(4)}", None
    if da_pagare:
        messi = await credito.con(credito.metti_da_parte, username, mossa, "modifica", o["c"]["titolo"])
        if not messi["ok"]:
            raise ErroreOpera("Nel credito non c'è abbastanza per questa modifica.", messi["manca"])
    o = {**o, "come": offerta["come"], "fa": {"cosa": "cambia", "testo": testo[:3000]}}
    try:
        nuovo = await _prova_a_farlo(username, o)
        if nuovo:
            await asyncio.to_thread(_metti, username, o, nuovo)
    finally:  # anche se l'utente ferma la risposta a meta'
        if da_pagare:
            await credito.con(credito.paga, username, mossa) if nuovo else await credito.con(credito.rendi, username, mossa, "errore")
    if not nuovo:
        raise ErroreOpera("Questa modifica non mi è riuscita, e non la paghi. Prova a dirmela in un altro modo." if da_pagare else
                          "Questa modifica non mi è riuscita. Prova a dirmela in un altro modo.")

    def scrivi(x: dict):
        x.update({k: o[k] for k in ("p", "file", "stile", "v") if k in o}, cambi=int(x.get("cambi") or 0) + 1)
    await asyncio.to_thread(cambia, username, id, scrivi)
    dopo = await asyncio.to_thread(pubblica, username, id)
    fatto = nuovo.get("fatto") or dice(username, "fatto")
    if offerta["come"] == "paga":
        l = di(username)
        fatto += " " + (tr(l, "Costava {}.", credito.euro(credito.LISTINO["modifica"])) if da_pagare else dice(username, "compresa"))
    _avvisa(username, dopo)
    return dopo, fatto


async def metti_dati(username: str, id: str, dati: dict) -> dict:
    """Indirizzo, telefono, email, orari e nome veri: li mette il programma, senza AI e senza pagare."""
    puliti = {k: siti._testo(dati.get(k), 160) for k in siti.DATI if isinstance(dati.get(k), str)}
    nome = siti._testo(dati.get("nome"), 60) if isinstance(dati.get("nome"), str) else ""

    def scrivi(x: dict):
        for k in ("c", "p"):
            if x.get(k):
                x[k] = {**x[k], "dati": {q: v for q, v in {**(x[k].get("dati") or {}), **puliti}.items() if v}, "nome": nome or x[k]["nome"]}
        x["v"] = int(x.get("v") or 0) + 1
    o = await asyncio.to_thread(cambia, username, id, scrivi)
    if not o:
        raise ErroreOpera("Questo lavoro non c'è più.")
    return await asyncio.to_thread(pubblica, username, id) or o


async def volantino(username: str, id: str, titolo: str) -> dict:
    """Il volantino uguale al sito: lo compone il programma, quindi e' pronto subito. Si guarda, e si paga solo se piace. Sta nella
    scheda del sito («figli»)."""
    da = await asyncio.to_thread(leggi, username, id)
    if not da or da["tipo"] == "app" or da["stato"] != "tenuto":
        raise ErroreOpera("Questo lavoro non c'è più.")
    if da.get("figli"):
        return da  # premuto due volte
    titolo = titolo or f"Volantino: {da['c']['nome']}"
    c, offerta = siti.volantino(da.get("p") or da["c"], titolo), await asyncio.to_thread(credito.offerta, username, "pagina")
    nuovo = await asyncio.to_thread(lambda: _nuova(username, da["conv"], titolo, c, stile=da["stile"], di=id))
    if offerta["come"] == "paga":
        messi = await credito.con(credito.metti_da_parte, username, nuovo["id"], "pagina", titolo)
        if not messi["ok"]:
            await asyncio.to_thread(_togli, username, nuovo["id"])
            raise ErroreOpera("Nel credito non c'è abbastanza per il volantino.", messi["manca"])
    adesso = int(time.time())
    await asyncio.to_thread(cambia, username, nuovo["id"], lambda x: x.update(stato="pronto", p=c, v=1, come=offerta["come"], inizio=adesso, fine=adesso))
    return await asyncio.to_thread(cambia, username, id, lambda x: x.update(figli=[nuovo["id"]]))


# ------------------------------------------------------------------ la scheda

def _riprendi(username: str, o: dict) -> dict:
    """Un lavoro rimasto a meta' per un riavvio del server riparte da solo; dopo RIPRESE volte si arrende (e non si paga)."""
    if o["stato"] != "lavora" or o["id"] in _IN_CORSO:
        return o
    finita = int(o.get("riprese") or 0) >= RIPRESE

    def conta(x: dict):
        if x["stato"] != "lavora":
            return False
        x["riprese"] = int(x.get("riprese") or 0) + 1
        if finita:
            x.update(stato="pronto" if x.get("v") else "errore", fine=int(time.time()))
    dopo = cambia(username, o["id"], conta) or o
    if dopo["stato"] == "errore" and dopo.get("come") == "paga":
        credito.rendi(username, o["id"], "errore")
    return dopo


def _scaduta(username: str, o: dict) -> dict:
    """Finito da piu' di una settimana e mai tenuto: i soldi tornano nel credito, e il lavoro torna alle bozze."""
    if o["stato"] != "pronto" or time.time() - int(o.get("fine") or 0) < 7 * 86400:
        return o
    if o.get("come") == "paga":
        credito.rendi(username, o["id"], "tempo")
    return cambia(username, o["id"], lambda x: x.update(stato="bozze")) or o


def _disegno(c: dict, stile: str) -> dict:
    return {"id": stile, "nome": siti.STILI[stile][0] if stile in siti.STILI else "", "classi": siti._classi(c, stile), "tinta": siti.tinta(c, stile),
            "caratteri": siti.caratteri(stile), "pezzi": siti.pezzi(c, stile, True)}


def vista(username: str, o: dict) -> dict:
    """Tutto quello che serve alla scheda (static/opera.js)."""
    from . import config, siti_vivi
    c, finito = o.get("p") or o["c"], o["stato"] in ("pronto", "tenuto")
    aperte = o["stato"] in FERMI and o["stato"] != "semplice"
    fuori = {
        "id": o["id"], "tipo": o["tipo"], "stato": o["stato"], "titolo": o["c"]["titolo"], "nome": c["nome"], "lingua": c.get("lingua") or "it", "v": int(o.get("v") or 0),
        "stile": stile_di(o), "stili": [_disegno(c, s) for s in (o["c"]["stili"] if aperte else [stile_di(o)])],
        "che": next((s["che"] for s in c["sezioni"] if s["t"] == "modulo"), ""), "sezioni": [s["titolo"] for s in c["sezioni"] if s["t"] != "conto"], "esempi": c.get("esempi") or "", "dati": c.get("dati") or {}, "mancano": siti.mancano(c) if finito else [],
        "offerta": credito.offerta(username, o["tipo"]), "come": o.get("come") or "", "dura": DURATA[o["tipo"]], "cosa": (o.get("fa") or {}).get("cosa") or "",
        "passati": max(0, int(time.time()) - int(o.get("inizio") or 0)) if o["stato"] == "lavora" else 0,
        "tempo": max(0, int(o.get("fine") or 0) - int(o.get("inizio") or 0)), "rifatto": bool(o.get("rifatto")), "male": bool(o.get("male")),
        "pagato": int(o.get("pagato") or 0), "cambi": int(o.get("cambi") or 0), "avviso": o.get("avviso") or "", "figli": o.get("figli") or [], "di": o.get("di") or "",
        # Il link pubblico: con un dominio a parte per le app e' quello, se no lo stesso di Jack (la pagina ci mette il suo indirizzo).
        "base": config.INDIRIZZO_APP if config.HOST_APP else "", "percorso": f"/app/{o['app']}" if o.get("app") else "",
        "modifica": credito.offerta(username, "modifica") if o["stato"] == "tenuto" else None,
        "volantino": credito.offerta(username, "pagina") if o["stato"] == "tenuto" and o["tipo"] == "sito" else None,
    }
    if o["stato"] == "tenuto" and o["tipo"] == "sito":
        fuori["vivo"] = siti_vivi.vista(username, o)
    return fuori


async def scheda(username: str, id: str) -> dict | None:
    """La vista di un lavoro, dopo averlo rimesso in moto se il server si era riavviato."""
    def leggi_tutto():
        o = leggi(username, id)
        return _scaduta(username, _riprendi(username, o)) if o else None
    o = await asyncio.to_thread(leggi_tutto)
    if not o:
        return None
    if o["stato"] == "lavora":
        _parti(username, id)
    return await asyncio.to_thread(vista, username, o)


# ------------------------------------------------------------------ dentro la chat

# Le risposte pronte: le legge l'utente cosi' come sono, nella sua lingua (scripts/estrai_frasi.py le raccoglie da qui).
DICE = {
    "bozze": "Ecco tre bozze, gratis. Quale ti piace?",
    "altre": "Eccone altre tre, sempre gratis. Meglio?",
    "finisco": "Va bene, finisco questa.",
    "prezzo": "Bella scelta. Il prezzo è qui sotto: parto quando tocchi il pulsante.",
    "rifaccio": "Va bene, lo rifaccio così.",
    "fermo": "Mi sono fermato.",
    "fatto": "Fatto.",
    "compresa": "Era compresa, non paghi altro.",
}


def dice(username: str, quale: str) -> str:
    return tr(di(username), DICE[quale])


def blocco(o: dict) -> str:
    """Il segno della scheda nel messaggio di Jack: lo disegna static/opera.js."""
    return "```opera\n" + json.dumps({"id": o["id"], "nome": o["c"]["titolo"]}, ensure_ascii=False) + "\n```"


RE_BLOCCO = re.compile(r"```opera[ \t]*\n(.*?)\n?```", re.S)


def per_il_modello(testo: str) -> str:
    """Nella chat che rilegge l'AI, la scheda diventa una riga: se no la ricopia nelle sue risposte."""
    def riga(m: re.Match) -> str:
        d = _leggi_json(m.group(1)) or {}
        return f"[Qui l'utente vede la scheda del lavoro «{d.get('nome') or 'sito'}», id {d.get('id') or '?'}. Per cambiarlo o leggerne le prenotazioni: fai_un_sito]"
    return RE_BLOCCO.sub(riga, testo)


def titolo_della_chat(messaggi: list[dict]) -> str:
    """Una chat che comincia con un lavoro si chiama come il lavoro («Sito della trattoria»): subito, e senza chiederlo all'AI."""
    for m in reversed(messaggi):
        trovato = RE_BLOCCO.search(m["content"]) if m.get("role") == "assistant" and isinstance(m.get("content"), str) else None
        if trovato:
            try:
                return str(json.loads(trovato[1]).get("nome") or "")[:60]
            except (ValueError, AttributeError):
                return ""
    return ""


def ultima_scheda(history: list[dict]) -> str:
    """L'id del lavoro mostrato nell'ultimo messaggio di Jack: quello di cui si sta parlando."""
    ultimo = next((m["content"] for m in reversed(history) if m.get("role") == "assistant" and isinstance(m.get("content"), str)), "")
    trovati = RE_BLOCCO.findall(ultimo)
    return str((_leggi_json(trovati[-1]) or {}).get("id") or "") if trovati else ""


# «Fammi il sito della trattoria»: si riconosce qui, senza far girare l'AI con tutti gli strumenti. Le altre lingue, e i modi piu'
# strani di dirlo, passano dallo strumento fai_un_sito.
_VERBO = (r"(?:(?:mi |ci )?(?:puoi |potresti |riesci a |sapresti |devi |aiutami a )?(?:fammi|farmi|farci|fare|fai|facci|"
          r"(?:cre|prepar|realizz|disegn|svilupp|programm|gener)(?:a|i|ami|armi|are|aci|arci)|costrui(?:sci|scimi|re|rmi))|"
          r"(?:voglio|vorrei|mi serve|mi servirebbe|ci serve|ho bisogno di|avrei bisogno di)(?: (?:fare|creare|avere|mettere su|che (?:mi )?(?:fai|facessi|crei|creassi)))?)")
_COSE = (("sito", r"(?:sito(?: web| internet)?|landing(?: page)?|vetrina online|negozio online|blog)\b"),
         ("pagina", r"(?:pagina web|volantino|locandina|manifesto|pagina (?:per|di|del|della) \w+)\b"
                    r"|invito (?:di|per|al|alla|da)\b|(?:menu|menù) (?:del|per il|da stampare|digitale|online)\b"),
         ("app", r"(?:app|applicazione|gioco|giochino|videogioco|calcolatrice|calcolatore)\b"))
_PRIMA = r"^(?:\W|ciao|ehi|hey|ok|allora|senti|jack|per favore|dai|adesso|ora|poi|e|anche)*"
_CHIEDE = re.compile(rf"{_PRIMA}{_VERBO}\s+(?:(?:un|una|uno|un'|il|lo|la|l'|dei|delle|mio|mia|bel|bell'|bella|nuovo|nuova|altro|altra|"
                     rf"piccol[oa]|semplice|vero|vera|mini)\s*){{0,4}}(?P<cosa>{'|'.join(r for _, r in _COSE)})", re.I)
_NO = re.compile(r"\bgioco (?:di (?:ruolo|parole)|da tavolo|di prestigio|a (?:parole|voce))|\bapp (?:di|per il|del) (?:telefono|google|meta)|\bsito (?:dell['’]?inps|dove|che (?:vende|spiega))|"
                 r"\b(?:apri|cerca|trova|consiglia|elenc|traduci|riassum|analizz)\w*|\bimmagine\b|\bfoto\b|\blogo\b|\bword\b|\bpdf\b|\bpython\b|\breact\b|\bandroid studio\b|\bcartella\b|```", re.I)
_CAMBIA = re.compile(rf"{_PRIMA}(?:\W|bello|bellissimo|mi piace|va bene|perfetto|però|ma|solo che)*(?:puoi |potresti |riesci a )?(?:cambia|modific|mett|aggiung|togli|toglier|leva|rimuov|sostitui|spost|"
                     r"ingrand|rimpicciol|rend|corregg|allarg|accorci|allung|color|fall[oa]|fai (?:il|la|i|le|gli|più)|scrivici|usa|vorrei|voglio)\w*\b|"
                     r"\b(?:più|meno) (?:grand|piccol|scur|chiar|colorat|elegant|semplic|allegr|seri|cort|lung|modern)\w*|"
                     r"^(?:l['’]indirizzo|il (?:telefono|numero|titolo|nome|colore|menu|menù)|la (?:mail|email|scritta)|gli orari|i (?:prezzi|piatti))\b.{0,60}\b(?:è|sono|dev\w+|va|vanno)\b", re.I)
_QUALE = ((r"prim[ao]|1|uno", 0), (r"second[ao]|2|due", 1), (r"terz[ao]|3|tre|ultim[ao]", 2))


def riconosci(testo: str) -> str:
    """«sito», «pagina» o «app» se il messaggio chiede di farne uno nuovo; se no "". """
    testo = " ".join((testo or "").split())
    m = _CHIEDE.match(testo) if 6 < len(testo) < 1800 else None
    if not m or _NO.search(testo):
        return ""
    return next(tipo for tipo, r in _COSE if re.match(r, m.group("cosa"), re.I))


def _bozza_detta(testo: str, o: dict) -> str:
    """«Mi piace la seconda», «quella con la lavagna»: lo stile scelto a parole, o ""."""
    corto = " ".join(testo.lower().split())
    if len(corto) > 80:
        return ""
    per_nome = [s for s in o["c"]["stili"] if re.search(rf"\b{siti.STILI[s][0].lower()}\b", corto)]
    if len(per_nome) == 1:
        return per_nome[0]
    for parole, n in _QUALE:
        if re.fullmatch(rf"(?:\W|ok|dai|mi piace|preferisco|voglio|scelgo|prendo|facciamo|fai|finisci|va bene|jack|bella|bello|di più|direi|la|il|quella|quello|numero|bozza|proposta)*\b(?:{parole})\b(?:\W|bozza|proposta|grazie|va bene|è bella|è più bella)*", corto):
            return o["c"]["stili"][n]
    return ""


async def a_parole(username: str, id: str, testo: str, history: list[dict] = (), memoria: str = "", sicuro: bool = False) -> tuple[dict, str] | None:
    """Quello che l'utente scrive in chat su un lavoro che ha davanti. Ritorna (lavoro, cosa dire), o None se non parla di quello.
    sicuro: e' gia' chiaro che vuole una modifica (l'ha capito l'AI)."""
    o = await asyncio.to_thread(leggi, username, id)
    if not o or not testo.strip() or len(testo) > 3000:
        return None
    if o["stato"] in FERMI:
        scelto = _bozza_detta(testo, o)
        if scelto and (await asyncio.to_thread(credito.offerta, username, o["tipo"]))["come"] != "paga":
            return await comincia(username, id, scelto), dice(username, "finisco")
        if scelto:  # costa: il prezzo si accetta dal bottone, mai da una frase
            return await asyncio.to_thread(cambia, username, id, lambda x: x.update(stile=scelto)), dice(username, "prezzo")
        if sicuro or _CAMBIA.search(testo):  # nessuna va bene: altre tre, con quello che ha chiesto
            nuova = await prepara(username, o["conv"], f"{o['chiesto']}\n\nHo già visto tre bozze, e le voglio diverse: {testo}", history, memoria, o["tipo"])
            return (nuova, dice(username, "altre")) if nuova else None
        return None
    if o["stato"] == "lavora":
        return (await ferma(username, id), dice(username, "fermo")) if re.match(rf"{_PRIMA}(?:ferma|fermati|stop|basta|lascia stare|annulla)\b", testo, re.I) else None
    return await modifica(username, id, testo) if sicuro or _CAMBIA.search(testo) else None


STRUMENTO = {
    "type": "function",
    "function": {
        "name": "fai_un_sito",
        "description": (
            "Prepara siti, pagine (volantini, inviti, menu), app e giochi veri. nuovo: mostra all'utente tre bozze gratis tra cui scegliere, poi lui tocca quella che gli "
            "piace e Jack la finisce. cambia: modifica un lavoro gia' fatto in questa chat. leggi: le prenotazioni e i messaggi arrivati a un suo sito, e le visite. "
            "Usalo SEMPRE quando chiede un sito, un volantino, un invito, un'app o un gioco: non scrivere il codice in chat."),
        "parameters": {
            "type": "object",
            "properties": {
                "azione": {"type": "string", "enum": ["nuovo", "cambia", "leggi"]},
                "tipo": {"type": "string", "enum": list(siti.TIPI), "description": "sito, pagina (volantino, invito, menu) o app (anche giochi)"},
                "richiesta": {"type": "string", "description": "nella lingua dell'utente: cosa vuole, con tutti i dettagli che ha detto (nome, prezzi, date), senza aggiungerne"},
                "id": {"type": "string", "description": "per cambia e leggi: l'id del lavoro (vuoto: l'ultimo)"},
            },
            "required": ["azione"],
        },
    },
}


async def strumento(username: str, conv: str, argomenti: dict, history: list[dict] = ()) -> tuple[str, dict | None, str]:
    """Lo strumento fai_un_sito: (cosa dire all'AI, il lavoro da mostrare, la ricevuta)."""
    from . import siti_vivi
    azione, richiesta = str(argomenti.get("azione") or "nuovo"), str(argomenti.get("richiesta") or "").strip()
    try:
        if azione == "nuovo":
            o = await prepara(username, conv, richiesta, history, tipo=str(argomenti.get("tipo") or "")) if richiesta else None
            if not o:
                return "Non sono riuscito a preparare le bozze. Di' all'utente di riprovare tra un minuto, senza scrivere codice in chat.", None, ""
            return ("Tre bozze pronte: l'utente le vede sotto il tuo messaggio. Scrivi solo una riga, nella sua lingua: «Ecco tre bozze, gratis. Quale ti piace?». "
                    "Non descriverle, non dare link."), o, f"Tre bozze: «{o['c']['titolo']}»"
        suoi = await asyncio.to_thread(tutte, username)
        id = str(argomenti.get("id") or "").strip()
        if id not in suoi:
            in_ordine = sorted(suoi.values(), key=lambda o: (azione == "leggi" and bool(o.get("vivo")), o["conv"] == conv, o["t"]), reverse=True)
            id = in_ordine[0]["id"] if in_ordine else ""
        if not id:
            return "L'utente non ha ancora nessun lavoro.", None, ""
        if azione == "leggi":
            return await asyncio.to_thread(siti_vivi.racconta, username, id), None, ""
        esito = await a_parole(username, id, richiesta, history, sicuro=True)
        if not esito:
            return "Non ho capito cosa cambiare: chiedilo all'utente.", None, ""
        return f"{esito[1]} L'utente vede il lavoro sotto il tuo messaggio: diglielo in una riga, nella sua lingua.", esito[0], f"Modifica: «{esito[0]['c']['titolo']}»"
    except ErroreOpera as exc:
        return f"Non fatto. Dillo all'utente con queste parole: «{exc}»", None, ""
