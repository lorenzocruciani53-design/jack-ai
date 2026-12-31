"""I lavori che si guardano prima di pagarli (23/12/2026): siti, pagine, app e giochi.

Jack prepara gratis tre bozze vere, finisce in sottofondo quella scelta e si paga solo se piace (credito.py). L'AI scrive i
contenuti e siti.py li disegna; solo app e giochi sono codice scritto dall'AI, che gira sempre chiuso in una cornice isolata.
Ogni lavoro e' una voce della riga «~opere/<utente>», accanto alle preferenze. La scheda in chat (static/opera.js) si disegna
sempre da quello che dice `vista`: e' uguale su ogni dispositivo, e dopo un riavvio del server il lavoro riparte da solo.

stato: bozze -> lavora -> pronto -> tenuto. Oppure fermo, errore, lasciato (si torna alle bozze) e semplice (la versione gratis).
"""
from __future__ import annotations

import asyncio
import contextvars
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
DURATA = {"sito": 45, "pagina": 30, "app": 50}      # secondi che servono di solito: per l'orbita e «circa un minuto»
AL_MASSIMO = {"sito": 150, "pagina": 120, "app": 280}  # oltre, quel tentativo si lascia perdere
FERMI = ("bozze", "fermo", "errore", "lasciato", "semplice")  # da qui si puo' (ri)cominciare
_IN_CORSO: dict[str, asyncio.Task] = {}
_HANNO_SCRITTO: contextvars.ContextVar = contextvars.ContextVar("opere_hanno_scritto", default=None)  # i cervelli che ci hanno gia' provato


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

_TESTA = """Rispondi SOLO con un oggetto JSON valido, senza altro testo:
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
Se la lingua non è l'italiano aggiungi "parole": lo stesso oggetto tradotto, con le stesse chiavi (lascia {} dov'è): """ + _PAROLE + "\n"
_SEZIONI = """Ogni sezione è una di queste (usa quelle che servono, coi titoli giusti per questo caso):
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
Scrivi naturale, frasi corte, niente emoji e niente superlativi. Mai recensioni, premi, numeri o persone inventate. Orari, indirizzi e telefoni che l'utente non ha detto non vanno scritti da nessuna parte, nemmeno nelle domande.
Il negozio, lo studio o il progetto dell'utente va sempre bene, anche se non ne dice il nome. Rifiuta solo se chiede di farsi passare per qualcun altro (un'azienda famosa, una banca, un ente pubblico, una persona vera) o di ingannare: allora rispondi {"rifiuto":"una frase, nella sua lingua, che dice perché e cosa puoi fare invece"}."""
_FORMA = _TESTA + _SEZIONI

PROMPT_BOZZA = """Prepari siti, pagine, app e giochi per chi usa Jack. Tu scrivi i contenuti, il disegno lo fa il programma in tre stili diversi. Adesso serve la BOZZA: poche cose, giuste, che facciano capire subito come verrà.
""" + _FORMA + """
Quante sezioni: per un sito tre (la più importante con 4 voci, il modulo giusto, "dove"); per una pagina due o tre brevi; per un'app o un gioco una "schermo" e una "testo" di una riga che dice come si usa."""

PROMPT_TUTTO = """Prepari siti e pagine per chi usa Jack. Tu scrivi i contenuti, il disegno lo fa il programma. L'utente ha scelto una bozza: adesso scrivi quello che le manca per essere la pagina FINITA, pronta da mandare in giro.
Rispondi SOLO con un oggetto JSON valido, senza altro testo: {"sezioni":[...],"esempi":"..."}. Dentro "sezioni" ci sono tutte e sole le sezioni che ti chiedo sotto, nello stesso ordine e complete.
""" + _SEZIONI + """
- Stessa lingua e stesso tono della bozza. Testi finiti e utili, mai segnaposto, e niente che ripeta un'altra sezione.
- esempi: una frase breve, nella lingua della bozza, che dice cosa hai inventato tu, risposte comprese, e chiede all'utente le cose vere («Piatti, prezzi e risposte sono d'esempio: scrivimi i tuoi.»)."""

PROMPT_CAMBIA = """Prepari siti e pagine per chi usa Jack. Qui sotto ci sono i contenuti di una pagina com'è adesso, e la modifica che chiede l'utente.
""" + _FORMA + """
Rispondi con TUTTO il JSON: uguale in tutto, tranne quello che l'utente chiede. «Titolo più grande»: "grande": true. Un altro stile: mettilo per primo in "stili". Indirizzo, telefono, email e orari vanno in "dati". Aggiungi "fatto": una frase breve, nella lingua dell'utente, che dice cosa hai cambiato («Titolo più grande e due dolci in più.»)."""

PROMPT_APP = """Scrivi una piccola app o un gioco per chi usa Jack. Deve funzionare davvero, subito, sul telefono e sul computer.
La pagina c'è già: colori, carattere, titolo, impaginazione in colonna e attrezzi li mette il programma. Tu scrivi SOLO questi blocchi, senza altro testo:
<main>il contenuto</main>
<style>solo se serve qualcosa in più</style>
<script>le regole</script>

Classi già pronte per <main>: "gioco" (schermo di gioco quadrato), "caselle" con style="--n:4" (griglia di bottoni quadrati), "risposte" (colonna di bottoni per scegliere: a quello toccato aggiungi la classe "giusta" o "sbagliata"), "carta" (riquadro per i campi), "fila" (cose affiancate), "risultato" (un numero grande, senza parole), "lista" (<ul class="lista"><li><span>…</span><button>…), "nota" (una riga piccola). Bottoni, campi e label sono già belli: <button>, <button class="leggero">, <label>Importo<input type="number" inputmode="decimal"></label>. I punteggi e i totali non si scrivono in <main>: li disegna J.punti.
Attrezzi già pronti nello script (oggetto J):
- J.punti("Punti", 0) mostra o aggiorna un numero in alto (punteggio, tempo, totale: al massimo tre). J.record(120) salva il record e lo ritorna; J.record() lo legge; J.record(tempo, true) quando vince il numero più piccolo.
- J.leggi("lista", []) e J.scrivi("lista", dati): la memoria dell'app. Non usare localStorage.
- const t = J.tela(18, 18, disegna): lo schermo di gioco a caselle (colonne, righe). disegna(t) usa t.pulisci(), t.quadro(x, y, colore), t.cerchio(x, y, colore), t.rettangolo(x, y, larga, alta, colore), t.testo(x, y, "ciao", colore, grandezza). Tutto in caselle, anche con la virgola. Colori: "a" (principale), "c" (secondo), "testo", oppure "#ff5c39".
- J.frecce((dx, dy) => …): frecce della tastiera, dito e quattro bottoni sotto lo schermo, già disegnati. J.tocco(() => …): tocco sullo schermo di gioco o spazio; J.tocco((x, y) => …) dà la casella toccata, già contata dalla J.tela.
- const g = J.giro(140, passo): chiama passo ogni 140 ms; g.parti(), g.ferma(), g.ritmo(100). const f = J.fotogrammi(dt => …): a ogni fotogramma, dt in secondi; f.parti(), f.ferma().
- J.cartello("Fine!", "Hai fatto 12 punti", "Rigioca", ricomincia): il cartello di inizio e di fine di un gioco; in un'app non si usa. J.caso(6) dà un numero da 0 a 5. J.mischia(lista) la mischia e la ritorna. J.soldi(16.5) scrive «16,50 €». J.giorno() è la data di oggi «2027-01-15», J.giorno(d) quella di una Date: usa questa, mai toISOString. J.nuovo("li", "classe", "testo") crea un elemento.

Regole:
- Testi nella lingua dell'utente, frasi corte, niente emoji: per i disegni SVG o le forme di J.tela. Solo in un gioco, animali, frutti e oggetti da riconoscere sono un'emoji grande (nella tela t.testo(x + 0.5, y + 0.5, "🐱", "testo", 0.6)), non forme messe insieme. Le carte da girare sono bottoni in "caselle".
- Il record è della cosa che cambia da una partita all'altra (i punti, o il tempo o le mosse se si finisce sempre), mai di un numero che è sempre lo stesso.
- Un gioco parte da un cartello «Inizia» che dice come si gioca, ha punteggio, record, una fine e «Rigioca». Un'app si apre già piena di dati d'esempio, dà il risultato subito, ricorda quello che uno scrive e gestisce i campi vuoti o sbagliati, dicendo cosa manca. In un gestionale ogni riga si può segnare come fatta, correggere e togliere, quello che si vende ha la quantità, e «di oggi» o «della serata» conta solo le righe di oggi. Un'app per lavoro fa il lavoro intero: un preventivo o una ricevuta ha il cliente, più voci da aggiungere e togliere, quantità, prezzo, IVA che si può cambiare, totale e un bottone «Stampa» che chiama print(). Indirizzo, telefono e orari dell'attività che l'utente non ha detto non si scrivono.
- Ogni bottone fa qualcosa. Le funzioni si chiamano dallo script con addEventListener, non da onclick. Dichiara ogni variabile prima di usarla.
- Niente librerie, file esterni, alert, confirm, prompt, password o dati mandati fuori. Codice corto e chiaro: meglio poche cose che funzionano sempre. Prima di finire ricontrolla che ogni nome usato esista.

"""
_ESEMPIO_GIOCO = """Esempio, un gioco dove si prende la stella:
<main></main>
<script>
let io, stella, punti, tempo;
const t = J.tela(12, 12, disegna);
const g = J.giro(1000, () => { tempo--; J.punti("Tempo", tempo); if (tempo <= 0) fine(); });
function disegna() { t.pulisci(); t.cerchio(stella.x, stella.y, "c"); t.quadro(io.x, io.y, "a"); }
function metti() { stella = { x: J.caso(12), y: J.caso(12) }; }
function via() { io = { x: 6, y: 6 }; punti = 0; tempo = 30; metti(); J.punti("Punti", 0); J.punti("Tempo", tempo); J.punti("Record", J.record()); disegna(); g.parti(); }
function muovi(dx, dy) { if (!tempo) return; io.x = Math.max(0, Math.min(11, io.x + dx)); io.y = Math.max(0, Math.min(11, io.y + dy)); if (io.x === stella.x && io.y === stella.y) { J.punti("Punti", ++punti); metti(); } disegna(); }
function fine() { g.ferma(); tempo = 0; J.punti("Record", J.record(punti)); J.cartello("Tempo finito", `Hai preso ${punti} stelle`, "Rigioca", via); }
J.frecce(muovi);
J.punti("Punti", 0); J.punti("Tempo", 30); J.punti("Record", J.record());
J.cartello("Pronto?", "Muoviti con le frecce o col dito: hai 30 secondi.", "Inizia", via);
</script>"""
_ESEMPIO_APP = """Esempio, un'app per segnare le spese:
<main>
<form class="carta" id="nuova"><label>Cosa hai comprato<input id="cosa" placeholder="Pane"></label><label>Quanto<input id="quanto" type="number" inputmode="decimal" step="0.01" placeholder="2,50"></label><button>Aggiungi</button></form>
<p class="nota" id="nota"></p>
<ul class="lista" id="elenco"></ul>
</main>
<script>
const $ = (id) => document.getElementById(id);
let spese = J.leggi("spese", [{ cosa: "Pane", quanto: 2.5 }, { cosa: "Frutta", quanto: 6 }]);
function riga(x, i) { const li = J.nuovo("li"), togli = J.nuovo("button", "leggero", "Togli"); togli.addEventListener("click", () => { spese.splice(i, 1); mostra(); }); li.append(J.nuovo("span", "", x.cosa), J.nuovo("b", "", J.soldi(x.quanto)), togli); return li; }
function mostra() { J.scrivi("spese", spese); J.punti("Totale", J.soldi(spese.reduce((s, x) => s + x.quanto, 0))); J.punti("Acquisti", spese.length); $("elenco").replaceChildren(...spese.map(riga)); $("nota").textContent = spese.length ? "" : "Ancora niente: aggiungi la prima spesa."; }
$("nuova").addEventListener("submit", (e) => { e.preventDefault(); const cosa = $("cosa").value.trim(), quanto = parseFloat($("quanto").value); if (!cosa || !(quanto > 0)) { $("nota").textContent = "Scrivi cosa hai comprato e quanto è costato."; return; } spese.push({ cosa, quanto }); $("nuova").reset(); mostra(); });
mostra();
</script>"""
_GIOCO = re.compile(r"gioc|giochin|game|quiz|memory|puzzle|snake|tetris|labirint|indovin|\bplay|\bjeu|jueg|jugar|spiel|jog[oa]|ゲーム|游戏|لعبة|игр", re.I)


def _oggi() -> str:
    adesso = datetime.fromtimestamp(time.time(), piani._fuso())
    giorni = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
    return f"Oggi è {giorni[adesso.weekday()]} {adesso:%d/%m/%Y}."


def _fra_graffe(testo: str) -> str:
    """Dalla prima graffa aperta all'ultima chiusa: il JSON dentro la risposta di un'AI. Vuoto se non c'e'."""
    da, a = testo.find("{"), testo.rfind("}")
    return testo[da:a + 1] if 0 <= da < a else ""


def _leggi_json(testo: str) -> dict | None:
    dentro = _fra_graffe(testo or "")
    for prova in (dentro, re.sub(r",\s*([}\]])", r"\1", dentro)) if dentro else ():
        try:
            dati = json.loads(prova, strict=False)
            return dati if isinstance(dati, dict) else None
        except ValueError:
            continue
    return _a_pezzi(testo or "")


_STRINGA = r'"(?:[^"\\]|\\.)*"'


def _a_pezzi(testo: str) -> dict | None:
    """Un JSON con le parentesi sbagliate (ai modelli gratuiti capita spesso): ogni sezione si rilegge da sola, riga per riga."""
    pezzi = re.split(r'(?=\{\s*"t"\s*:)', testo)
    if len(pezzi) < 2:
        return None

    def campi_di(pezzo: str, nomi: str) -> dict:
        return {k: json.loads(v, strict=False) for k, v in reversed(re.findall(rf'"({nomi})"\s*:\s*({_STRINGA})', pezzo))}
    sezioni, coda = [], ""
    for pezzo in pezzi[1:]:
        try:
            sezione, fine = json.JSONDecoder(strict=False).raw_decode(pezzo)
            coda = pezzo[fine:]
        except ValueError:
            sezione = campi_di(pezzo, "t|titolo|testo|che|bottone|quando")
            sezione["voci"] = [json.loads(riga, strict=False) for riga in re.findall(rf"\[\s*{_STRINGA}(?:\s*,\s*{_STRINGA})*\s*\]", pezzo)]
            coda = pezzo
        sezioni.append(sezione)
    fuori = {**campi_di(coda, "esempi|fatto"), **campi_di(pezzi[0], "lingua|titolo|nome|motto|icona|colore|esempi"), "sezioni": sezioni}
    for nome, valore in re.findall(r'"(stili|dati|parole)"\s*:\s*(\[[^\[\]{}]*\]|\{[^{}]*\})', pezzi[0] + coda):
        try:
            fuori.setdefault(nome, json.loads(valore, strict=False))
        except ValueError:
            continue
    return fuori


async def _chiedi(messaggi: list[dict], o: dict | None = None, codice: bool = False) -> str:
    """Il testo dell'AI. Un lavoro che si paga, o compreso nel piano, lo fa il cervello migliore: nel primo caso la spesa e' nel
    prezzo, nel secondo si scala dall'uso del piano (chi paga lo decide _prova_a_farlo). Gli altri, e le bozze, i modelli gratuiti."""
    from . import ai_router, provider_ai, provider_claude, scelta_ai
    if (o or {}).get("come") in ("paga", "piano") and crediti.claude_permesso() and provider_claude.acceso():
        try:
            risposta = await provider_claude.chiama(messaggi, None, effort="high" if codice else "medium")
            if not risposta.get("tagliata"):  # finito il tetto a meta' frase: una pagina monca non serve, la rifanno i gratuiti
                return provider_ai.testo_risposta(risposta)
        except provider_claude.ClaudeNonDisponibile as exc:
            print(f"[opere] {exc}: continuo coi modelli gratuiti", file=sys.stderr)
    gia = _HANNO_SCRITTO.get()
    riservato = ai_router._RISERVATO.set(ai_router._RISERVATO.get() or bool((o or {}).get("riservato")))
    try:
        testo, chi = await ai_router.testo_in_gara(messaggi, scelta_ai.APP if codice else scelta_ai.PAGINE if o else scelta_ai.BOZZE,
                                                   evita=tuple(gia or ()))
    finally:
        ai_router._RISERVATO.reset(riservato)
    if gia is not None and chi and chi not in gia:
        gia.append(chi)
    return testo


async def prepara(username: str, conv: str, chiesto: str, history: list[dict] = (), memoria: str = "", tipo: str = "") -> dict | None:
    """Le tre bozze di un lavoro nuovo. None se l'AI non ha risposto come serve (allora ci pensa la chat di sempre)."""
    prima = [m for m in history if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)][-6:]
    contesto = "\n".join(f"{'Utente' if m['role'] == 'user' else 'Jack'}: {m['content'][:500]}" for m in prima)
    messaggi = [{"role": "system", "content": PROMPT_BOZZA + "\n" + _oggi()
                 + (f"\n\nCosa sai dell'utente (usalo solo se c'entra):\n{memoria[:1500]}" if memoria.strip() else "")
                 + (f"\n\nLa chat fin qui:\n{contesto}" if contesto else "")},
                {"role": "user", "content": chiesto[:6000]}]
    c, rifiuto = None, ""
    _HANNO_SCRITTO.set([])
    for _ in range(TENTATIVI + 1):  # se una la scrive male tocca a un'altra (_chiedi): di solito bastano due secondi
        try:
            d = _leggi_json(await asyncio.wait_for(_chiedi(messaggi), 40)) or {}
        except Exception as exc:  # noqa: BLE001 - un modello che non risponde: si riprova, poi ci pensa la chat
            print(f"[opere] bozza non riuscita: {type(exc).__name__}: {exc}", file=sys.stderr)
            continue
        if isinstance(d.get("rifiuto"), str) and d["rifiuto"].strip():
            if rifiuto:
                break
            rifiuto = d["rifiuto"].strip()[:400]
            continue  # un solo no non basta: il 23/12/2026 uno ha preso per una truffa «il sito della mia toelettatura»
        c = _senza_orari_inventati(siti.pulisci(d, tipo if tipo in siti.TIPI else ""), f"{contesto}\n{chiesto}")
        if any(s["t"] not in ("modulo", "dove") for s in c["sezioni"]):
            break
        c = None  # solo il modulo e l'indirizzo: non fa capire niente
    if not c and rifiuto:
        raise ErroreOpera(rifiuto)
    if not c:
        return None
    from .ai_router import _RISERVATO
    riservato = {"riservato": True} if _RISERVATO.get() else {}  # nella chat ci sono posta o Drive: anche dopo, solo chi non addestra
    return await asyncio.to_thread(lambda: _nuova(username, conv, chiesto, c, **riservato))


_ORARIO = re.compile(r"\b\d{1,2}(?:[:.]\d{2})?\s*(?:-|–|—|\u2011|alle|a|to|bis|à|às)\s*\d{1,2}(?:[:.]\d{2})?\b(?!\s*(?:min|giorn|sett|mes|ann|person|euro|€|%|cm|kg|ore\b|hour|day|week))", re.I)


def _senza_orari_inventati(c: dict, detto: str) -> dict:
    """Le risposte con un orario d'apertura che l'utente non ha mai detto («Siamo aperti 9-19») se ne vanno: chi legge il sito ci crede."""
    numeri = set(re.findall(r"\d+", detto))
    for s in c["sezioni"]:
        if s["t"] == "domande":
            s["voci"] = [v for v in s["voci"] if not any(set(re.findall(r"\d+", m.group(0))) - numeri for m in _ORARIO.finditer(v[1]))]
        elif s["t"] == "orari" and any(set(re.findall(r"\d+", v[1])) - numeri - {"00", "30"} for v in s["voci"]):
            s["voci"] = []
    c["sezioni"] = [s for s in c["sezioni"] if s["t"] not in ("domande", "orari") or s["voci"]]
    return c


def _messaggi_app(o: dict, richiesta: str, prima: str = "") -> list[dict]:
    c = o["c"]
    dettagli = f"Il titolo, già nella pagina: {c['nome']}. {c['motto']}\nLa bozza che l'utente ha scelto: {json.dumps(c['sezioni'], ensure_ascii=False)}"
    messaggi = [{"role": "system", "content": PROMPT_APP + (_ESEMPIO_GIOCO if _GIOCO.search(o["chiesto"]) else _ESEMPIO_APP)}, {"role": "user", "content": f"{o['chiesto']}\n\n{dettagli}"}]
    if prima:
        messaggi += [{"role": "assistant", "content": prima}, {"role": "user", "content": richiesta}]
    return messaggi


# «Via Roma 12, 20100 Milano — Tel. 02 1234567» in fondo al gestionale di chi non l'aveva mai detto (31/12/2026). Il posto resta, perche' lo script puo' cercarlo.
_RECAPITO = re.compile(r"\b(?:via|viale|piazza|corso|largo|street|avenue|rue|calle)\s{1,3}(?=\S)[^<,\n]{2,40},?\s{0,3}\d|(?:\btel\b|telefono|☎|📞)[^<\d\n]{0,12}\d[\d ./-]{5,}", re.I)


def _senza_recapiti_inventati(corpo: str, detto: str) -> str:
    detto = re.sub(r"[^a-z0-9]", "", detto.lower())

    def guarda(m: re.Match) -> str:
        trovato = _RECAPITO.search(m[3])
        if not trovato or re.sub(r"[^a-z0-9]", "", re.sub(r"^\W*(?:tel(?:efono)?)\b", "", trovato[0].lower())) in detto:
            return m[0]
        return f"<{m[1]}{m[2]}></{m[1]}>"
    return re.sub(r"<(p|footer|address|small|span|div|li)((?:\s[^<>]*)?)>([^<>]{6,300})</\1>", guarda, corpo)


async def _scrivi(username: str, o: dict) -> dict | None:
    """Il lavoro vero e proprio: {"p": contenuti} o {"html": pagina}, con «fatto» per le modifiche. None se non riesce."""
    fa = o.get("fa") or {}
    cosa, testo = fa.get("cosa") or "tutto", fa.get("testo") or ""
    c = o.get("p") or o["c"]
    if o["tipo"] == "app":
        pagina = await asyncio.to_thread(pagina_di, username, o) if o.get("file") else ""
        prima = siti.pezzi_app(pagina)
        riga = re.search(r"\(riga (\d+)\)", testo) if cosa == "correggi" else None
        if riga and 0 < int(riga[1]) <= pagina.count("\n") + 1:  # il numero vale nella pagina intera, che lui non vede: gli si dice la riga
            testo = testo.replace(riga[0], f"(in questa riga: {pagina.splitlines()[int(riga[1]) - 1].strip()[:160]})")
        if cosa == "stile" and prima:  # stesse regole, un altro vestito: lo mette il programma
            return {"html": siti.pagina_app(c, o["stile"], prima)}
        vecchia = "" if cosa == "tutto" or not prima else "".join(f"<{tag}>{prima[k]}</{tag}>\n" for tag, k in (("main", "corpo"), ("style", "css"), ("script", "js")) if prima[k] or tag != "style")
        richiesta = (f"Provandola è uscito questo problema: {testo}\nCorreggilo e rimanda tutti i blocchi interi." if cosa == "correggi" else
                     f"{testo}\nRimanda tutti i blocchi interi, con questa modifica. Se cambia il titolo, o la riga sotto, aggiungi in cima <header><h1>titolo</h1><p>riga</p></header>.")
        pezzi = siti.pezzi_app(await _chiedi(_messaggi_app(o, richiesta, vecchia), o, codice=True))
        if not pezzi:
            return None
        pezzi["corpo"] = _senza_recapiti_inventati(pezzi["corpo"], f"{o['chiesto']} {json.dumps(o['c'].get('dati') or {}, ensure_ascii=False)} {testo}")
        pezzi = {**pezzi, "nome": pezzi["nome"] or (prima or {}).get("nome") or "", "motto": pezzi["motto"] or (prima or {}).get("motto") or ""}
        return {"html": siti.pagina_app(c, o["stile"], pezzi)} if pezzi != prima else None
    if cosa == "stile":  # un altro stile, stesse parole: lo disegna il programma
        return {"p": c}
    if cosa == "cambia":
        messaggi = [{"role": "system", "content": PROMPT_CAMBIA + "\n" + _oggi()}, {"role": "user", "content": f"{json.dumps(_magro(c), ensure_ascii=False)}\n\nLa modifica: {testo}"}]
    else:
        return await _finisci(o)
    d = _leggi_json(await _chiedi(messaggi, o))
    if not d or not d.get("sezioni"):
        return None
    nuovi = siti.pulisci(d, o["tipo"], c)
    if not _TOGLIE.search(testo):
        nuovi["sezioni"] = _senza_perdere(c["sezioni"], nuovi["sezioni"], bool(_AGGIUNGE.search(testo)))
    if nuovi == c or len(nuovi["sezioni"]) < min(2, len(c["sezioni"])):
        return None
    return {"p": nuovi, "fatto": siti._testo(d.get("fatto"), 200)}


# Quante voci servono perche' un elenco sembri finito.
_INTERE = {"sito": {"elenco": 10, "carte": 4, "programma": 6, "domande": 4}, "pagina": {"elenco": 8, "programma": 5}}
_ORDINE = ("schermo", "elenco", "programma", "carte", "conto", "testo", "orari", "domande", "modulo", "dove")
_TOGLIE = re.compile(r"\b(?:togli|leva|rimuov|elimin|cancell|senza|sol[oi]\b|soltanto|accorci|meno\b|al posto|invece|sostitu|remove|delete|without|only|instead|replace|shorter|quita|en lugar|supprim|remplac|entfern|ohne|ersetz)", re.I)
_AGGIUNGE = re.compile(r"\b(?:aggiung|altr[ioe]\b|in più|anche\b|add\b|more\b|another|añad|agreg|ajout|hinzu|füg)", re.I)


_DOLCI = re.compile(r"\b(?:tiramis|torta?e?\b(?! salat)|crostat|panna cotta|gelat[oi]\b|semifredd|cannol[oi]|budin|sorbett|dolc[ei]\b|mousse|profiterol|crema catalan|dessert|cheesecake|(?:\w+ )?cake\b|brownie|ice cream|gâteau|kuchen)", re.I)


def _dolci_in_fondo(voci: list) -> list:
    """Nel menu i dolci stanno alla fine: quello della bozza restava in mezzo ai primi aggiunti dopo."""
    dolci = [v for v in voci if _DOLCI.search(v[0])]
    return [v for v in voci if v not in dolci] + dolci if 0 < len(dolci) <= len(voci) / 2 else voci


def _corte(c: dict) -> list[dict]:
    """Le sezioni che per una pagina finita hanno troppe poche voci."""
    intere = _INTERE.get(c["tipo"], {})
    return [s for s in c["sezioni"] if len(s.get("voci") or []) < 0.7 * intere.get(s["t"], 0)]


def _da_scrivere(c: dict) -> list[str]:
    """Quello che manca a una bozza per essere una pagina finita, pezzo per pezzo. A chiedere «la pagina intera» i modelli gratuiti
    ricopiavano la bozza (misurato il 23/12/2026: quattro piatti in tutto); chiesto cosi', lo scrivono."""
    ci_sono, fuori = [s["t"] for s in c["sezioni"] if s["t"] not in ("modulo", "dove")], []
    for s in _corte(c):
        quante, prima = _INTERE[c["tipo"]][s["t"]], len(s["voci"])
        fuori.append(f'«{s["titolo"]}» intero: {{"t":"{s["t"]}","titolo":{json.dumps(s["titolo"], ensure_ascii=False)},"voci":[...]}} con {quante} voci in tutto: '
                     f"quelle della bozza ({prima}) e altre {quante - prima} nuove, nell'ordine in cui uno si aspetta di leggerle")
    if c["tipo"] == "sito":
        nuove = [x for t, x in (
            ("carte", '{"t":"carte","titolo":"...","voci":[...]} con 4 voci: le cose concrete che offre o perché conviene venirci, una riga l\'una'),
            ("testo", '{"t":"testo","titolo":"...","testo":"..."}: chi è o come lavora, due paragrafi brevi e concreti'),
            ("domande", '{"t":"domande","titolo":"...","voci":[...]} con 4 domande che i clienti fanno davvero, e la risposta')) if t not in ci_sono]
        if len(ci_sono) + len(nuove) < 4:
            nuove.append('una sezione che qui serve davvero e non c\'è ancora, con un titolo suo: {"t":"elenco","titolo":"...","voci":[...]} con 6 voci (per esempio il listino, '
                         'coi prezzi d\'esempio) oppure {"t":"carte","titolo":"...","voci":[...]} con 4 voci (per esempio come funziona la prima volta)')
        fuori += nuove
    elif len(ci_sono) < 3:
        fuori.append("una sezione breve che qui serve davvero e non c'è ancora (per esempio il programma, cosa portare, come arrivare, due o tre domande)")
    return fuori


def _senza_perdere(prima: list[dict], dopo: list[dict], aggiunge: bool) -> list[dict]:
    """Le sezioni di `dopo`, senza che ne spariscano di quelle di prima: i modelli piccoli a volte rimandano solo i pezzi cambiati.
    aggiunge: ha chiesto di aggiungere, quindi restano anche le voci di prima (se no l'elenco nuovo e' il suo, e vale quello)."""
    fuori = [dict(s) for s in dopo]
    for n, s in enumerate(prima):
        simili = [x for x in fuori if x["t"] == s["t"]]
        uguale = next((x for x in simili if x["titolo"].lower() == s["titolo"].lower()), None)
        if uguale is None and len(simili) == 1:  # ha cambiato titolo, o e' una sezione nuova? Se non hanno una voce in comune e' nuova
            di_prima, sue = ({v[0].lower() for v in x.get("voci") or []} for x in (s, simili[0]))
            uguale = simili[0] if not di_prima or di_prima & sue else None
        if uguale is None:
            fuori.insert(min(n, len(fuori)), s)
        elif aggiunge and s.get("voci") and len(uguale.get("voci") or []) < len(s["voci"]):
            nuove = {v[0].lower(): v for v in uguale.get("voci") or []}
            uguale["voci"] = [nuove.pop(v[0].lower(), v) for v in s["voci"]] + list(nuove.values())
    return fuori


async def _finisci(o: dict) -> dict | None:
    """Dalla bozza alla pagina finita: si chiede quello che manca, si unisce, quello che manca ancora si richiede (a un altro cervello),
    e alla fine qualcuno che non l'ha scritta la rilegge."""
    c, giri = {**o["c"], "sezioni": [dict(s) for s in o["c"]["sezioni"]]}, 0
    if any(s.get("che") == "prenota" for s in c["sezioni"]) and c["tipo"] == "sito" and all(s["t"] != "dove" for s in c["sezioni"]):
        c["sezioni"].append({"t": "dove", "titolo": "", "testo": ""})  # chi prenota deve sapere dove andare
    prime = [s["t"] for s in c["sezioni"]]

    def posto(s: dict) -> tuple:  # prima quelle della bozza, nel loro ordine; in fondo il modulo e l'indirizzo
        return (2, _ORDINE.index(s["t"])) if s["t"] in ("modulo", "dove") else (0, prime.index(s["t"])) if s["t"] in prime else (1, _ORDINE.index(s["t"]))
    while (manca := _da_scrivere(c)) and giri < 3:
        giri += 1
        elenco = "\n".join(f"{n}. {x}." for n, x in enumerate(manca, 1))
        messaggi = [{"role": "system", "content": PROMPT_TUTTO + "\n" + _oggi()},
                    {"role": "user", "content": f"{o['chiesto']}\n\nLa bozza scelta (stile {o['stile']}):\n{json.dumps(_magro(c), ensure_ascii=False)}\n\nScrivi queste sezioni:\n{elenco}"}]
        d = _leggi_json(await _chiedi(messaggi, o)) or {}
        corte = [id(s) for s in _corte(c)]
        for s in _senza_orari_inventati(siti.pulisci(d, o["tipo"], {"sezioni": []}), f"{o['chiesto']} {json.dumps(o['c']['dati'])}")["sezioni"]:
            if s["t"] in ("modulo", "dove"):
                continue
            stesse = [x for x in c["sezioni"] if x["t"] == s["t"]]
            gemella = next((x for x in stesse if x["titolo"].lower() == s["titolo"].lower()), next((x for x in stesse if id(x) in corte), None))
            if gemella is None:
                if len(stesse) < 2 and s["t"] not in ("testo", "domande") or not stesse:
                    c["sezioni"].append(s)
            elif len(s.get("voci") or []) > len(gemella.get("voci") or []):
                gemella["voci"] = _dolci_in_fondo(s["voci"]) if s["t"] == "elenco" else s["voci"]
        c["esempi"] = siti._testo(d.get("esempi"), 140) or c["esempi"]
        c["sezioni"] = sorted(c["sezioni"], key=posto)[:10]
    if len(_da_scrivere(c)) > 1:
        return None
    await _rileggi(c, o)
    return {"p": c}


PROMPT_RILETTURA = """Rileggi le righe di una pagina web prima che vada online: te le do io, numerate. Sei madrelingua nella lingua in cui sono scritte.
Correggi solo gli errori di grammatica, le parole sbagliate o che un madrelingua non userebbe («carte creditizie» invece di «carta di credito»), le frasi che non si capiscono, quelle che ne contraddicono un'altra e le frasi vuote da pubblicità. Tutto il resto resta com'è: niente riscritture per gusto, niente informazioni nuove, stessa lunghezza, stessi numeri.
Rispondi SOLO con un oggetto JSON che per ogni riga da correggere ha il suo numero e la riga corretta: {"7":"...","12":"..."}. Se va tutto bene: {}."""


async def _rileggi(c: dict, o: dict) -> None:
    """Un altro cervello corregge le righe scritte male (cambia `c`). Se non risponde la pagina resta com'e'. Quello a pagamento non ne ha bisogno."""
    if o.get("come") in ("paga", "piano"):
        return
    righe: list[tuple] = [(c, "motto")]
    for s in c["sezioni"]:
        righe += [(s, "titolo")] + [(v, n) for v in s.get("voci") or [] for n in range(len(v))]
        righe += [(s["testo"], n) for n in range(len(s["testo"]))] if isinstance(s.get("testo"), list) else [(s, "testo")] if s.get("testo") else []
    righe = [(dove, k) for dove, k in righe if re.search(r"[^\W\d_]{3}", str(dove[k]))]
    try:
        testo = await asyncio.wait_for(_chiedi([{"role": "system", "content": PROMPT_RILETTURA},
                                                {"role": "user", "content": "Le righe:\n" + "\n".join(f"{n}. {dove[k]}" for n, (dove, k) in enumerate(righe, 1))}], o), 30)
        giuste = json.loads(_fra_graffe(testo), strict=False)
    except Exception as exc:  # noqa: BLE001 - e' un controllo in piu'
        print(f"[opere] rilettura saltata: {type(exc).__name__}: {exc}", file=sys.stderr)
        return
    for n, nuova in giuste.items() if isinstance(giuste, dict) else ():
        if not str(n).isdigit() or not 1 <= int(n) <= len(righe) or not isinstance(nuova, str):
            continue
        dove, k = righe[int(n) - 1]
        nuova, vecchia = siti._testo(nuova, 600), dove[k]
        if nuova and 0.4 < len(nuova) / len(vecchia) < 2 and re.findall(r"\d+", nuova) == re.findall(r"\d+", vecchia):
            dove[k] = nuova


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


def _offerta(username: str, o: dict) -> dict:
    """Come si paga questo lavoro: come sempre (credito.offerta), o e' il sito della settimana di chi ha Gratis (gratis.py)."""
    fuori = credito.offerta(username, o["tipo"])
    if fuori["come"] != "piano" and o["tipo"] in ("sito", "pagina") and credito.sito_compreso(username, o["id"]):
        return {**fuori, "come": "piano", "percento": 0, "settimana": True}
    return fuori


async def _prova_a_farlo(username: str, o: dict, mossa: str = "") -> dict | None:
    """mossa: una modifica che si paga a parte, col suo tetto. Tutto il resto (rifacimenti e modifica compresa) sta nel tetto del
    lavoro, contando quello che e' gia' costato («costo»): prima ogni «Rifallo» ne aveva uno intero, senza fine."""
    conto, tenuto = None, o["stato"] == "tenuto"
    if o.get("come") == "paga":
        resta = max(0.0, credito.tetto(o["tipo"]) - float(o.get("costo") or 0))
        conto = crediti.a_carico_del_prezzo(username, credito.tetto("modifica") if mossa else min(resta, credito.tetto("modifica")) if tenuto else resta)
    elif o.get("settimana"):
        conto = crediti.a_carico_del_prezzo(username, await asyncio.to_thread(credito.resta_al_sito, username, tenuto), gradini=True)
    elif o.get("come") == "piano":
        await crediti.inizia(username)
    _HANNO_SCRITTO.set([])
    try:
        return await _tentativi(username, o)
    finally:
        if conto and conto["costato"]:
            print(f"[credito] {o['tipo']} {o['id']}: costato {conto['costato']:.3f} $", file=sys.stderr)
            if not mossa:
                await asyncio.to_thread(cambia, username, o["id"], lambda x: x.update(costo=round(float(x.get("costo") or 0) + conto["costato"], 5)))
            if (mossa or not tenuto) and not o.get("settimana"):
                await asyncio.to_thread(credito.consumato, username, mossa or o["id"], conto["costato"])
            o["costato"] = conto["costato"]


async def _tentativi(username: str, o: dict) -> dict | None:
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
            if dopo.get("settimana"):
                await asyncio.to_thread(credito.lascia_sito, username, id)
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
    offerta = await asyncio.to_thread(_offerta, username, o)
    if offerta.get("settimana") and not await asyncio.to_thread(credito.prendi_sito, username, id):
        offerta = await asyncio.to_thread(credito.offerta, username, o["tipo"])   # l'ha appena preso un altro lavoro
    if offerta["come"] == "paga":
        messi = await credito.con(credito.metti_da_parte, username, id, o["tipo"], o["c"]["titolo"])
        if not messi["ok"]:
            raise ErroreOpera("Nel credito non c'è abbastanza per finirlo." if "error" not in messi else messi["error"], messi["manca"])
    elif offerta["come"] == "gratis":  # un lavoro vero usa l'AI come un messaggio: conta nel limite del giorno
        try:
            await asyncio.to_thread(crediti.prenota_messaggio, username, "lavoro")
        except crediti.Esauriti as exc:
            raise ErroreOpera(str(exc)) from None

    def parte(x: dict):
        if x["stato"] not in FERMI:
            return False
        for k in ("p", "male", "avviso", "rifatto", "usato", "costo"):
            x.pop(k, None)
        x.pop("settimana", None)
        if offerta.get("settimana"):
            x["settimana"] = True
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
        pagato = await credito.con(credito.paga, username, id, float(o.get("costo") or 0))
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
    if o.get("settimana") and not int(o.get("cambi") or 0) and offerta["come"] != "piano":
        offerta = {**offerta, "come": "piano"}   # il sito della settimana ha la prima modifica compresa
    else:
        o = {**o, "settimana": False}
    da_pagare = offerta["come"] == "paga" and int(o.get("cambi") or 0) >= 1
    mossa, nuovo = f"{id}-{secrets.token_hex(4)}", None
    if da_pagare:
        messi = await credito.con(credito.metti_da_parte, username, mossa, "modifica", o["c"]["titolo"])
        if not messi["ok"]:
            raise ErroreOpera("Nel credito non c'è abbastanza per questa modifica." if "error" not in messi else messi["error"], messi["manca"])
    o = {**o, "come": offerta["come"], "fa": {"cosa": "cambia", "testo": testo[:3000]}}
    try:
        nuovo = await _prova_a_farlo(username, o, mossa if da_pagare else "")
        if nuovo:
            await asyncio.to_thread(_metti, username, o, nuovo)
    finally:  # anche se l'utente ferma la risposta a meta'
        if da_pagare:
            await credito.con(credito.paga, username, mossa, float(o.get("costato") or 0)) if nuovo else await credito.con(credito.rendi, username, mossa, "errore")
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
    if dopo["stato"] == "errore" and dopo.get("settimana"):
        credito.lascia_sito(username, o["id"])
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
        "offerta": _offerta(username, o), "come": o.get("come") or "", "dura": DURATA[o["tipo"]], "cosa": (o.get("fa") or {}).get("cosa") or "",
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
        if d.get("tipo"):  # la proposta di rispondere a fondo (a_fondo.py): non e' un lavoro da cambiare
            return ""
        return f"[Qui l'utente vede la scheda del lavoro «{d.get('nome') or 'sito'}», id {d.get('id') or '?'}. Per cambiarlo o leggerne le prenotazioni: fai_un_sito]"
    return RE_BLOCCO.sub(riga, testo)


def titolo_della_chat(messaggi: list[dict]) -> str:
    """Una chat che comincia con un lavoro si chiama come il lavoro («Sito della trattoria»): subito, e senza chiederlo all'AI."""
    for m in reversed(messaggi):
        trovato = RE_BLOCCO.search(m["content"]) if m.get("role") == "assistant" and isinstance(m.get("content"), str) else None
        d = (_leggi_json(trovato[1]) or {}) if trovato else {}
        if d and not d.get("tipo"):
            return str(d.get("nome") or "")[:60]
    return ""


def ultima_scheda(history: list[dict]) -> str:
    """L'id del lavoro mostrato nell'ultimo messaggio di Jack: quello di cui si sta parlando."""
    ultimo = next((m["content"] for m in reversed(history) if m.get("role") == "assistant" and isinstance(m.get("content"), str)), "")
    trovati = RE_BLOCCO.findall(ultimo)
    d = (_leggi_json(trovati[-1]) or {}) if trovati else {}
    return "" if d.get("tipo") else str(d.get("id") or "")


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
_CHIEDE_FUORI = re.compile(  # le lingue piu' usate: «create a website for my shop», «haz una página web»...
    r"^(?:\W|hi|hey|hello|jack|please|hola|por favor|bonjour|s'il te pla[iî]t|hallo|bitte|ol[aá]|can you|could you|help me|puedes|podr[ií]as|peux[- ]tu|pourrais[- ]tu|kannst du|könntest du|voc[eê] pode(?:ria)?)*"
    r"(?:(?:i(?:'d like| want| need)|(?:quiero|necesito|je veux|j'ai besoin d'|ich (?:will|brauche|möchte)|quero|preciso de))|(?:create|make|build|design|generate)(?: me| us)?|(?:haz|hacer|crear?|h[aá]zme|cr[eé]ame|dise[ñn]ar?)(?:me)?|"
    r"(?:me )?(?:cr[ée]er?|faire|fais|fabriquer?)(?:[- ]moi)?|(?:erstell|mach|bau|gestalte)e?(?: mir)?|mir|(?:me )?(?:fa[çc]a|fa[zç]er?|crie|criar)(?:[- ]me)?)\s+"
    r"(?:an?|my|our|the|una?|mi|nuestr[oa]|el|la|une|mon|ma|notre|le|einen?|eine|meine?n?|unsere?n?|uma?|meu|minha|nosso|nossa)\s+"
    r"(?:(?!(?:du|des?|del|with|for|of|about|to|on|in|from|para|con|por|sur|avec|pour|mit|für|von|über|sobre|com|do|da)\s)\w+\s+){0,2}?"
    r"(?:(?P<sito>website|web ?site|landing page|sitio web|p[aá]gina web|site(?: web| internet)?|webseite|website|homepage)|(?P<pagina>flyer|poster|invitation|folleto|cartel|invitaci[oó]n|affiche|flugblatt|einladung|panfleto|convite)|"
    r"(?P<app>app|game|calculator|aplicaci[oó]n|juego|jeu|application|spiel|jogo|aplicativo))\b(?![- ]?(?:icon|name|store|idea|logo|review|plan|night))", re.I)
_NO = re.compile(r"\bgioco (?:di (?:ruolo|parole)|da tavolo|di prestigio|a (?:parole|voce))|\bapp (?:di|per il|del) (?:telefono|google|meta)|\bsito (?:dell['’]?inps|dove|che (?:vende|spiega))|"
                 r"\b(?:apri|cerca|trova|consiglia|elenc|traduci|riassum|analizz)\w*|\bimmagine\b|\bfoto\b|\blogo\b|\bword\b|\bpdf\b|\bpython\b|\breact\b|\bandroid studio\b|\bcartella\b|```", re.I)
_POI = "bello|bellissimo|mi piace|va bene|perfetto|però|ma|solo che"   # dopo _PRIMA, che ha gia' preso spazi e segni: si comincia da una parola
_CAMBIA = re.compile(rf"{_PRIMA}(?:(?:{_POI})(?:\W|{_POI})*+)?(?:puoi |potresti |riesci a )?(?:cambia|modific|mett|aggiung|togli|toglier|leva|rimuov|sostitui|spost|"
                     r"ingrand|rimpicciol|rend|corregg|allarg|accorci|allung|color|fall[oa]|fai (?:il|la|i|le|gli|più)|scrivici|usa|vorrei|voglio)\w*\b|"
                     r"\b(?:più|meno) (?:grand|piccol|scur|chiar|colorat|elegant|semplic|allegr|seri|cort|lung|modern)\w*|"
                     r"^(?:l['’]indirizzo|il (?:telefono|numero|titolo|nome|colore|menu|menù)|la (?:mail|email|scritta)|gli orari|i (?:prezzi|piatti))\b.{0,60}\b(?:è|sono|dev\w+|va|vanno)\b", re.I)
# «Voglio un gestionale semplice per gli ordini, me lo fai?»: l'AI elencava programmi trovati sul web, o dava per fatto un link che non c'era (31/12/2026).
_GESTIONALE = re.compile(r"\b(?:gestionale|(?:programma|programmino|app|applicazione)(?: \w+){0,2} per (?:gestire|segnare|tenere|registrare|(?:gli |le |i |il )?(?:ordini|prenotazioni|magazzino|presenze|clienti|turni|incassi|spese)))\b", re.I)
_ME_LO_FAI = re.compile(r"\bme l[oa] (?:fai|crei|costruisci|prepari)\b|\b(?:fammel|creamel)[oa]\b|\b(?:puoi|potresti|riesci a) (?:far|crear)mel[oa]\b|\b(?:fammi|creami|mi fai|mi crei|costruiscimi) un[ao']?\b", re.I)
_NON_APP = re.compile(r"\b(?:excel|foglio|access|word|pdf|python|consigli\w*|quale|che gestionale|(?:il|nel|dal|sul|del|al) (?:mio |nostro )?gestionale)\b", re.I)
_QUALE = ((r"prim[ao]|1|uno", 0), (r"second[ao]|2|due", 1), (r"terz[ao]|3|tre|ultim[ao]", 2))


def riconosci(testo: str) -> str:
    """«sito», «pagina» o «app» se il messaggio chiede di farne uno nuovo; se no "". """
    testo = " ".join((testo or "").split())
    m = _CHIEDE.match(testo) if 6 < len(testo) < 1800 else None
    if not m and 6 < len(testo) < 1800 and (altra := _CHIEDE_FUORI.match(testo)) and not _NO.search(testo):
        return altra.lastgroup
    if not m and 6 < len(testo) < 1800 and _GESTIONALE.search(testo) and _ME_LO_FAI.search(testo) and not _NON_APP.search(testo) and not _NO.search(testo):
        return "app"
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
        if scelto and (await asyncio.to_thread(_offerta, username, o))["come"] != "paga":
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
