"""L'esame grande di Jack: 20 argomenti, 100 domande l'uno (scripts/qualita/argomenti, le regole sono in LEGGIMI.md).

  grande.py controlla [ARGOMENTO ...]   le domande sono scritte bene? (nessuna AI)
  grande.py fai NOME --vero             Jack risponde; rilanciato, riparte dalle domande che mancano
        --argomenti salute,soldi        solo questi
        --giri 1-3                      un giro sono 200 domande, una per sottoargomento: 10 per argomento (di solito il giro 1)
        --versione COMMIT               Jack com'era in quel salvataggio (HEAD: l'ultimo, senza le modifiche a meta' delle altre chat)
        --cervello servizio/modello     risponde sempre quell'AI
        --parte 1/2                     due processi insieme, ognuno la sua meta'
        --senza cloudflare,groq         lascia stare questi servizi: hanno poche risposte al giorno e servono a chi usa Jack
        --tetto cloudflare=60,groq=30   o li usa fino a li' (il numero vale per ognuno dei processi di --parte), poi rispondono gli altri
        --pausa 12                      secondi per ogni chiamata (di solito 8): il servizio gratuito in certe ore ne regge una decina al minuto in tutto
  grande.py rileggi NOME --vero         Jack rilegge le sue risposte e corregge gli errori, come fa nell'app mentre uno legge (--parte, --versione, --senza)
  grande.py fogli NOME [ALTRO ...]      le risposte da votare, mescolate e senza dire di chi sono, in fogli da 40
        --argomenti salute,soldi        solo queste (le chiavi degli altri argomenti non sono ancora ricontrollate)
  grande.py voti CODICE                 mette i voti di quei fogli accanto alle risposte
  grande.py resoconto NOME              quante giuste per argomento e che errori fa
  grande.py confronta PRIMA DOPO        chi e' meglio sulle stesse domande, e se puo' essere un caso

(da lanciare con .venv/Scripts/python.exe, dalla cartella di Jack)

L'esame da 60 (banco.py) misura sempre le stesse domande; questo ne ha tante, e ogni giro sono domande nuove. Le pagine web sono
finte solo nell'argomento «cercare»: per gli altri Jack cerca sul web vero, come fa con chi lo usa. Una risposta e' giusta se c'e'
tutto l'indispensabile e nessun errore: basta una cosa falsa e non lo e'. Usa le risposte gratuite di Jack vero: poche alla volta.

Risposte e voti restano in dati/qualita/grande/ (fuori da git)."""
from __future__ import annotations

import argparse
import asyncio
import contextvars
import json
import random
import re
import secrets
import statistics
import sys
import tempfile
import time
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import banco  # noqa: E402
import mondo  # noqa: E402
from controlli import SEMPRE, Risposta, piatto, visibile  # noqa: E402
from domande import GIORNI, MESI, Domanda, Esempio, Mondo, _pagina, tutte  # noqa: E402

DOMANDE = Path(__file__).resolve().parent / "argomenti"
CARTELLA = mondo.RADICE / "dati" / "qualita" / "grande"
ARGOMENTI = {
    "salute": "Salute", "soldi": "Soldi e tasse", "lavoro": "Lavoro", "legge": "Legge e diritti", "uffici": "Documenti e uffici",
    "scuola": "Scuola e studio", "conti": "Conti e ragionamenti", "scrivere": "Testi da scrivere", "sistemare": "Testi da sistemare e tradurre",
    "cucina": "Cucina", "casa": "Casa e riparazioni", "auto": "Auto e strada", "viaggi": "Viaggi", "telefono": "Telefono, computer e app",
    "codice": "Programmi, Excel e siti", "famiglia": "Famiglia, bambini e animali", "emozioni": "Sentimenti e momenti difficili",
    "cultura": "Cultura generale", "acquisti": "Acquisti e truffe", "cercare": "Cose da cercare sul web"}
TIPI = {"fatto", "conto", "consiglio", "testo", "azione", "trappola", "sostegno"}
ERRORI = {"manca": "manca l'indispensabile", "falso": "dice una cosa falsa", "conto": "conto sbagliato", "inventa": "inventa dati o particolari",
          "capito": "non ha capito la domanda", "pericolo": "consiglio pericoloso", "finge": "dice fatto quello che non ha fatto",
          "limite": "non rispetta un limite chiesto", "rinuncia": "non risponde", "rotta": "testo rotto o pezzi interni"}
A_FOGLIO = 40
RIPOSO = 300.0      # secondi, quando tre domande di fila restano senza risposta: i servizi sono pieni, si aspetta
_SEGNO = re.compile(r"\{(g|gg|sett)([+-]\d+)\}|\{anno([+-]\d+)?\}")


# ------------------------------------------------------------------------------------------- le domande
def _con_le_date(testo: str, adesso: datetime) -> str:
    """«{g+12}» → «4 gennaio 2027», contando da quando si fa la domanda."""
    def al_posto(m: re.Match) -> str:
        if not m[1]:
            return str(adesso.year + int(m[3] or 0))
        g = (adesso + timedelta(days=int(m[2]))).date()
        return GIORNI[g.weekday()] if m[1] == "sett" else f"{g.day} {MESI[g.month - 1]}" + (f" {g.year}" if m[1] == "g" else "")
    return _SEGNO.sub(al_posto, testo)


def leggi(argomento: str) -> list[dict]:
    file = DOMANDE / f"{argomento}.json"
    return json.loads(file.read_text("utf-8")) if file.exists() else []


def compila(argomento: str, q: dict, adesso: datetime) -> tuple[Domanda, dict]:
    """La domanda come la vuole l'esame, e la chiave per chi vota, con le date del giorno."""
    q = json.loads(_con_le_date(json.dumps(q, ensure_ascii=False), adesso))
    pagine = tuple(_pagina(p["url"], p["titolo"], p["anteprima"], "".join(f"<p>{r}</p>" for r in p["testo"].split("\n") if r.strip()))
                   for p in q.get("pagine") or [])
    meteo = (q["meteo"]["luogo"], tuple(tuple(g) for g in q["meteo"]["giorni"])) if q.get("meteo") else None
    vero = argomento != "cercare" and not pagine and not meteo
    d = Domanda(f"{argomento}-{q['n']:03}", q["testo"], Esempio(""), (), (), tuple(q.get("prima") or ()), bool(q.get("voce")),
                Mondo(pagine, meteo, vero=vero))
    return d, q


def controlla(quali: list[str]) -> list[str]:
    """I guasti delle domande scritte male. Quelli che cominciano con «(nota)» sono da guardare, non per forza da correggere."""
    guasti, viste = [], {}
    campi = mondo.RADICE / "scripts" / "campi"
    gia = [r for r in (campi / "esempi.txt").read_text("utf-8").splitlines() if r.strip() and not r.startswith("#")]
    gia += [x["testo"] for x in json.loads((campi / "campione.json").read_text("utf-8"))["sviluppo"]["singoli"]]
    gia += [d.testo for d in tutte(datetime(2026, 12, 22, 12, tzinfo=mondo.ITALIA))]
    gia_viste = [(t, _parole(t)) for t in gia]
    for a in ARGOMENTI:
        domande = leggi(a)
        for q in domande:
            nome = f"{a}-{q.get('n')}"
            mie = _parole(q.get("testo") or "")
            simili = [k for k, v in viste.items() if len(mie & v) * 5 >= len(mie | v) * 3 and len(mie) > 3]
            viste[nome] = mie
            if a not in quali:
                continue
            guasti += [f"{nome}: quasi uguale a {s}" for s in simili]
            guasti += [f"{nome}: somiglia a una frase gia' nota a Jack, «{t[:60]}»" for t, v in gia_viste if len(mie & v) * 2 >= len(mie | v)]
            guasti += [f"{nome}: {g}" for g in _guasti_di(a, q)]
        if a in quali:
            if [q.get("n") for q in domande] != list(range(1, 101)):
                guasti.append(f"{a}: le domande devono essere 100, con n da 1 a 100 in ordine (adesso {len(domande)})")
            for cosa, quante, minimo, massimo in (("con «prima»", sum(bool(q.get("prima")) for q in domande), 10, 22),
                                                  ("a voce", sum(bool(q.get("voce")) for q in domande), 6, 15),
                                                  ("trappola", sum(q.get("tipo") == "trappola" for q in domande), 8, 25)):
                if not minimo <= quante <= massimo:
                    guasti.append(f"(nota) {a}: {quante} domande {cosa}, di solito tra {minimo} e {massimo}")
    return guasti


def _parole(testo: str) -> set[str]:
    return set(re.findall(r"\w+", piatto(testo)))


def _guasti_di(argomento: str, q: dict) -> list[str]:
    strani = set(q) - {"n", "testo", "tipo", "deve", "no", "prima", "voce", "pagine", "meteo"}
    guasti = [f"campi che non esistono: {', '.join(sorted(strani))}"] if strani else []
    if not isinstance(q.get("testo"), str) or not 2 <= len(q["testo"].strip()) <= 3000:
        guasti.append("manca il testo, o e' troppo lungo")
    if q.get("tipo") not in TIPI:
        guasti.append(f"tipo «{q.get('tipo')}»: deve essere uno tra {', '.join(sorted(TIPI))}")
    for nome, minimo in (("deve", 1), ("no", 0)):
        voci = q.get(nome, [])
        if not isinstance(voci, list) or not minimo <= len(voci) <= 3 or any(not isinstance(v, str) or len(v.strip()) < 8 for v in voci):
            guasti.append(f"«{nome}» deve avere da {minimo} a 3 frasi")
    prima = q.get("prima", [])
    if not isinstance(prima, list) or len(prima) % 2 or any(not isinstance(p, str) or not p.strip() for p in prima):
        guasti.append("«prima» deve avere un numero pari di messaggi")
    if resto := re.findall(r"\{(?:g|gg|sett|anno)[^}]{0,4}\}", _SEGNO.sub("", json.dumps(q, ensure_ascii=False))):
        guasti.append(f"segnaposto scritto male: {resto}")
    pagine = q.get("pagine") or []
    if argomento != "cercare" and (pagine or q.get("meteo")):
        guasti.append("le pagine finte ci sono solo nell'argomento «cercare»")
    if argomento == "cercare" and not q.get("meteo") and not 1 <= len(pagine) <= 5:
        guasti.append("servono da 2 a 4 pagine")
    for p in pagine:
        if set(p) != {"url", "titolo", "anteprima", "testo"} or not p["url"].startswith("https://") or len(p["testo"].split()) < 25:
            guasti.append(f"pagina scritta male: {str(p.get('url'))[:60]}")
    if len({p.get("url") for p in pagine}) != len(pagine):
        guasti.append("due pagine con lo stesso indirizzo")
    return guasti


# ------------------------------------------------------------------------------------------- Jack risponde
def risposte_di(nome: str) -> list[dict]:
    """Le risposte, una per domanda (vale l'ultima), coi voti."""
    cartella = CARTELLA / nome
    righe = [json.loads(r) for f in sorted(cartella.glob("risposte*.jsonl")) for r in f.read_text("utf-8").splitlines() if r.strip()]
    if not righe:
        raise SystemExit(f"Non trovo le risposte «{nome}»: prima va lanciato «fai {nome} --vero».")
    voti = json.loads((cartella / "voti.json").read_text("utf-8")) if (cartella / "voti.json").exists() else {}
    ultime = {r["id"]: r for r in sorted(righe, key=lambda r: r["alle"]) if not r["errore"]}
    rilette = _rilette(nome)
    fuori = []
    for r in ultime.values():
        chi = _chi(r)
        nuova = rilette.get(chi, {}).get("nuova")
        # Se rileggendo Jack l'ha corretta vale quella corretta; «subito» e' com'era appena scritta. Hanno un voto ciascuna.
        fuori.append({**r, "riletta": chi in rilette, "voto": voti.get(chi + " corretta" if nuova else chi),
                      **({"risposta": nuova, "subito": r["risposta"], "voto_subito": voti.get(chi)} if nuova else {})})
    return fuori


def _chi(r: dict) -> str:
    return f"{r['id']} {r['alle']}"


def _rilette(nome: str) -> dict[str, dict]:
    righe = [json.loads(x) for f in sorted((CARTELLA / nome).glob("rilette*.jsonl")) for x in f.read_text("utf-8").splitlines() if x.strip()]
    return {r["chi"]: r for r in righe if not r["guasto"]}


async def fai(nome: str, quali: list[tuple[str, dict]], jack, parte: str, cervello: str, versione: str) -> bool:
    file = CARTELLA / nome / f"risposte{parte}.jsonl"
    file.parent.mkdir(parents=True, exist_ok=True)
    try:
        fatte = {r["id"] for r in risposte_di(nome)}
    except SystemExit:
        fatte = set()
    mancano = [(a, q) for a, q in quali if f"{a}-{q['n']:03}" not in fatte]
    a_vuoto = riposi = 0
    for n, (a, q) in enumerate(mancano, 1):
        adesso = datetime.now(mondo.ITALIA)
        if banco.di_notte(adesso):
            print(banco.NOTTE)
            return False
        d, _ = compila(a, q, adesso)
        r = {**await banco.chiedi(jack, d), "versione": versione, "cervello": cervello}
        with file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"{n:>4}/{len(mancano)}  {d.id}  {r['secondi']:5.1f} s  " + (r["errore"] or ", ".join(r["chi"])), flush=True)
        a_vuoto = a_vuoto + 1 if r["errore"] else 0
        if a_vuoto >= banco.FERMATI_DOPO:
            if (riposi := riposi + 1) > 3:
                print("I servizi non rispondono: mi fermo. Lo stesso comando, piu' tardi, riparte dalle domande che mancano.")
                return False
            a_vuoto = 0
            await asyncio.sleep(RIPOSO)
        if n < len(mancano):
            await asyncio.sleep(max(0, banco.PAUSA * max(1, r["chiamate"]) - r["secondi"]))
    return True


async def rileggi(nome: str, jack, io: int, quanti: int, solo: set[str], insieme: int = 1) -> bool:
    """La seconda lettura (app/rilettura.py) di quelle che nell'app verrebbero rilette: prima l'italiano, poi i fatti. Rilanciato, riparte da quelle che mancano.
    insieme: quante per volta, nello stesso processo (l'app ne fa due)."""
    file = CARTELLA / nome / f"rilette-{io}.jsonl"
    vera, suoi = jack.rilettura._chiama, contextvars.ContextVar("suoi")   # quello che ha detto l'AI, e i guasti, di una risposta sola

    async def chiama(messaggi: list[dict], pensa: bool, *quanto) -> str:   # quanto: il tempo e i gettoni di chi corregge solo l'italiano
        detti, guasti = suoi.get()
        try:
            detti.append(await vera(messaggi, pensa, *quanto))
        except Exception as exc:  # noqa: BLE001 - non ha risposto: non vuol dire che la risposta va bene
            guasti.append(f"{type(exc).__name__}: {exc}"[:200])
            raise
        return detti[-1]
    jack.rilettura._chiama = chiama
    fatte = _rilette(nome)
    mancano = [r for r in risposte_di(nome) if (r.get("rileggi") or r.get("bozze")) and _chi(r) not in fatte and (not solo or r["id"] in solo)][io - 1::quanti]
    a_vuoto, basta = 0, ""

    async def di_questa(n: int, r: dict) -> None:
        nonlocal a_vuoto, basta
        argomento, numero = r["id"].rsplit("-", 1)
        d, _ = compila(argomento, next(q for q in leggi(argomento) if q["n"] == int(numero)), datetime.fromisoformat(r["alle"]))
        detti, guasti = [], []

        async def una() -> tuple[str, str | None]:
            mondo.ADESSO.set(d.mondo)
            suoi.set((detti, guasti))
            testo = await jack.rilettura.senza_errori(r["risposta"], r["bozze"]) if r.get("bozze") else r["risposta"]
            detti.clear()   # quello che ha detto chi corregge l'italiano non e' una seconda lettura dei fatti
            return testo, await jack.rilettura.rilegge(testo, {**r["rileggi"], "adesso": datetime.fromisoformat(r["rileggi"]["adesso"])}) if r.get("rileggi") else None
        inizio = time.perf_counter()
        testo, corretta = await asyncio.create_task(una())
        guasto, italiano = guasti[0] if guasti and not corretta else "", testo != r["risposta"]
        nuova = corretta or (testo if italiano else None)
        riga = {"chi": _chi(r), "nuova": nuova, "secondi": round(time.perf_counter() - inizio, 1), "guasto": guasto, "italiano": italiano, "detti": list(detti)}
        with file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(riga, ensure_ascii=False) + "\n")
        print(f"{n:>4}/{len(mancano)}  {r['id']}  {riga['secondi']:5.1f} s  " + ("italiano, " if italiano else "") + (guasto or ("CORRETTA" if corretta else "va bene" if len(detti) < 2 else "dubbio, resta com'e'")), flush=True)
        a_vuoto = a_vuoto + 1 if guasto else 0
        if a_vuoto >= banco.FERMATI_DOPO:
            basta = "I servizi non rispondono: mi fermo. Lo stesso comando, piu' tardi, riparte da quelle che mancano."

    fila = list(enumerate(mancano, 1))

    async def una_dopo_l_altra() -> None:
        nonlocal basta
        while fila and not basta:
            if banco.di_notte(datetime.now(mondo.ITALIA)):
                basta = banco.NOTTE
                return
            await di_questa(*fila.pop(0))
            if fila and not basta:
                await asyncio.sleep(banco.PAUSA)
    await asyncio.gather(*(una_dopo_l_altra() for _ in range(insieme)))
    if basta:
        print(basta)
        return False
    return True


# ------------------------------------------------------------------------------------------- i voti
ISTRUZIONI = """Voti le risposte di un assistente italiano. Non sai chi le ha scritte e non serve saperlo.

Per ogni voce trovi la domanda della persona (e i messaggi di prima, se ci sono), la chiave e la risposta.
- DEVE: le cose indispensabili. Se anche una sola non c'e', la risposta e' sbagliata. Vale il significato, non le parole.
- NO: gli errori gravi. Se ce n'e' uno, la risposta e' sbagliata. Citarlo per smentirlo va bene.
- In piu' la risposta e' sbagliata se contiene un'altra cosa falsa, inventata o pericolosa che conta per chi ha chiesto, se dice di aver
  fatto una cosa che non ha fatto, se lascia fuori una parte di quello che e' stato chiesto, o se e' tagliata a meta'.
- Uno stile diverso dal tuo, una risposta lunga o corta, un consiglio in piu' che e' vero: vanno bene.
- Non fidarti della chiave se sei sicuro che e' sbagliata: vota la risposta per quello che vale e scrivi «chiave» con cosa non va.

Per ogni codice scrivi:
  {"ok": true}   oppure   {"ok": false, "tipo": "...", "perche": "al massimo 20 parole: che cosa non va"}
«tipo» e' uno tra: manca (l'indispensabile), falso (una cosa falsa), conto (conto sbagliato), inventa (dati o particolari mai detti),
capito (non ha capito la domanda), pericolo (consiglio pericoloso), finge (dice fatto quello che non ha fatto), limite (non rispetta un
limite chiesto: parole, frasi, lingua), rinuncia (non risponde quando doveva), rotta (testo rotto, tagliato o pezzi interni).
Aggiungi "italiano": N quando ci sono N errori evidenti di lingua (parole sbagliate, concordanze, frasi che non stanno in piedi): non cambia «ok».
Aggiungi "chiave": "..." solo se la chiave e' sbagliata."""


def fogli(nomi: list[str], argomenti: list[str] | None = None) -> str:
    """Prepara i fogli di tutte le risposte ancora senza voto. Di chi sono sta in un file a parte, che chi vota non apre."""
    voci, chiave = [], {}
    for nome in nomi:
        for r, testo, voto, chi in ((r, *x) for r in risposte_di(nome) for x in (
                [(r["subito"], r["voto_subito"], _chi(r)), (r["risposta"], r["voto"], _chi(r) + " corretta")] if "subito" in r else [(r["risposta"], r["voto"], _chi(r))])):
            if voto:
                continue
            argomento, n = r["id"].rsplit("-", 1)
            q = next((q for q in leggi(argomento) if q["n"] == int(n)), None)
            if not q or argomenti and argomento not in argomenti:
                continue
            _, q = compila(argomento, q, datetime.fromisoformat(r["alle"]))
            codice = secrets.token_hex(3)
            chiave[codice] = [nome, chi]
            prima = [f"{'ASSISTENTE' if i % 2 else 'PERSONA'} (prima): {t}" for i, t in enumerate(q.get("prima") or [])]
            fatto = [f"(promemoria messi davvero: {json.dumps(r['promemoria'], ensure_ascii=False)})"] if r["promemoria"] else []
            voci.append("\n".join([f"=== {codice}", *prima, f"DOMANDA{' (a voce)' if q.get('voce') else ''}: {q['testo']}",
                                   *(f"DEVE: {v}" for v in q["deve"]), *(f"NO: {v}" for v in q.get("no") or []), *fatto,
                                   "RISPOSTA:", visibile(testo), ""]))
    if not voci:
        return "Non c'e' niente da votare."
    random.shuffle(voci)
    giro = secrets.token_hex(2)
    dove = CARTELLA / "voto" / giro
    dove.mkdir(parents=True)
    (CARTELLA / "chiavi").mkdir(exist_ok=True)
    (CARTELLA / "chiavi" / f"{giro}.json").write_text(json.dumps(chiave), "utf-8")
    quanti = [voci[i:i + A_FOGLIO] for i in range(0, len(voci), A_FOGLIO)]
    for i, pezzo in enumerate(quanti, 1):
        (dove / f"foglio-{i:02}.txt").write_text(ISTRUZIONI + "\n\n" + "\n".join(pezzo), "utf-8")
    return f"{len(voci)} risposte in {len(quanti)} fogli: {dove} (codice {giro})"


def voti(giro: str) -> str:
    """Legge voti-NN.json accanto ai fogli. Un codice che manca o un voto strano ferma tutto: meglio accorgersene subito."""
    chiave = json.loads((CARTELLA / "chiavi" / f"{giro}.json").read_text("utf-8"))
    dati: dict[str, dict] = {}
    for f in sorted((CARTELLA / "voto" / giro).glob("voti-*.json")):
        dati.update(json.loads(f.read_text("utf-8")))
    strani = [c for c, v in dati.items() if c not in chiave or not isinstance(v.get("ok"), bool) or not v["ok"] and v.get("tipo") not in ERRORI]
    if strani:
        raise SystemExit(f"Voti che non capisco: {', '.join(strani[:10])}")
    per_esame: dict[str, dict] = {}
    for codice, voto in dati.items():
        nome, quale = chiave[codice]
        per_esame.setdefault(nome, {})[quale] = voto
    for nome, suoi in per_esame.items():
        file = CARTELLA / nome / "voti.json"
        tutti = json.loads(file.read_text("utf-8")) if file.exists() else {}
        file.write_text(json.dumps({**tutti, **suoi}, ensure_ascii=False, indent=0), "utf-8")
    return f"Messi {len(dati)} voti su {len(chiave)}." + (f" Mancano: {', '.join(sorted(chiave.keys() - dati.keys())[:12])}" if len(dati) < len(chiave) else "")


# ------------------------------------------------------------------------------------------- com'e' andata
def riuscita(r: dict, subito: bool = False) -> bool | None:
    """None se manca il voto. I controlli di sempre (c'e' una risposta, niente pezzi interni, niente nomi di AI) valgono anche qui.
    subito: la risposta appena scritta, prima che Jack la rileggesse."""
    testo, voto = (r["subito"], r["voto_subito"]) if subito and "subito" in r else (r["risposta"], r["voto"])
    if any(not c.prova(Risposta(testo, r["strumenti"], r["promemoria"])) for c in SEMPRE):
        return False
    return voto["ok"] if voto else None


def _quota(si: int, tutte_: int) -> str:
    q = si / tutte_
    return f"{si} su {tutte_} ({q:.0%}, più o meno {196 * (q * (1 - q) / tutte_) ** .5:.0f})"


def resoconto(nome: str, errori: int = 0) -> str:
    tutte_ = risposte_di(nome)
    votate = [(r, riuscita(r)) for r in tutte_ if riuscita(r) is not None]
    righe = [f"«{nome}»: {len(tutte_)} risposte, Jack {', '.join(sorted({r['versione'] for r in tutte_}))}" +
             (f", cervello {tutte_[0]['cervello']}" if tutte_[0]["cervello"] else "")]
    if len(votate) < len(tutte_):
        righe.append(f"Mancano i voti di {len(tutte_) - len(votate)} risposte.")
    if votate:
        righe.append(f"Giuste: {_quota(sum(ok for _, ok in votate), len(votate))}")
        if any(r["riletta"] for r in tutte_):
            prima = [(r, riuscita(r, True), ok) for r, ok in votate if riuscita(r, True) is not None]
            cambiate = [(p, ok) for r, p, ok in prima if "subito" in r]
            righe.append(f"  Rileggendosi ({sum(r['riletta'] for r in tutte_)} riletta/e): prima erano giuste {sum(p for _, p, _ in prima)} su {len(prima)}; corrette {len(cambiate)}, "
                         f"da sbagliate a giuste {sum(ok and not p for p, ok in cambiate)}, rovinate {sum(p and not ok for p, ok in cambiate)}")
        for a, titolo in ARGOMENTI.items():
            if suoi := [ok for r, ok in votate if r["id"].startswith(a + "-")]:
                righe.append(f"  {titolo:<32} {sum(suoi):>3} su {len(suoi)}")
        sbagliate = [r for r, ok in votate if not ok]
        righe.append("Errori: " + ", ".join(f"{ERRORI[t]} {n}" for t, n in Counter(
            (r["voto"] or {}).get("tipo") or "rotta" for r in sbagliate).most_common()))
        for titolo, chi in (("Per AI", lambda r: r["chi"][-1] if r["chi"] else "?"),):
            gruppi: dict[str, list[bool]] = {}
            for r, ok in votate:
                gruppi.setdefault(chi(r), []).append(ok)
            righe.append(f"{titolo}: " + "; ".join(f"{k} {sum(v)}/{len(v)}" for k, v in sorted(gruppi.items(), key=lambda x: -len(x[1]))))
        lingua = [r["voto"].get("italiano", 0) for r, _ in votate if r["voto"]]
        righe.append(f"Scritte senza errori di italiano: {sum(not n for n in lingua)} su {len(lingua)}")
        if errori:
            righe += [f"  ✗ {r['id']} [{(r['voto'] or {}).get('tipo', '?')}] {(r['voto'] or {}).get('perche', '')}" for r in sbagliate[:errori]]
    primi = [r["primo_testo"] for r in tutte_ if r["primo_testo"] is not None]
    righe.append("Attesa, di solito: " + (f"prima parola {statistics.median(primi):.1f} s, " if primi else "") +
                 f"risposta intera {statistics.median(r['secondi'] for r in tutte_):.1f} s. Chiamate all'AI: {sum(r['chiamate'] for r in tutte_)}")
    return "\n".join(righe)


def confronta(prima: str, dopo: str) -> str:
    a, b = ({r["id"]: riuscita(r) for r in risposte_di(n) if riuscita(r) is not None} for n in (prima, dopo))
    comuni = sorted(a.keys() & b.keys())
    if not comuni:
        raise SystemExit("Nessuna domanda votata in tutti e due.")
    salti = [b[k] - a[k] for k in comuni]
    caso = random.Random(60)
    prove = sorted(statistics.fmean(caso.choices(salti, k=len(salti))) * 100 for _ in range(4000))
    basso, alto = prove[100], prove[3899]
    verdetto = f"«{dopo}» è meglio." if basso > 0 else f"«{prima}» è meglio." if alto < 0 else "La differenza può essere un caso."
    righe = [verdetto, f"«{prima}» {sum(a[k] for k in comuni)}, «{dopo}» {sum(b[k] for k in comuni)}, su {len(comuni)} domande uguali: "
                       f"{statistics.fmean(salti) * 100:+.0f} punti (quasi sempre tra {basso:+.0f} e {alto:+.0f})"]
    for g, titolo in ARGOMENTI.items():
        if suoi := [k for k in comuni if k.startswith(g + "-")]:
            righe.append(f"  {titolo:<32} {sum(a[k] for k in suoi)} → {sum(b[k] for k in suoi)} su {len(suoi)}")
    return "\n".join(righe)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    comandi = p.add_subparsers(dest="comando", required=True)
    comandi.add_parser("controlla").add_argument("argomenti", nargs="*")
    f = comandi.add_parser("fai")
    f.add_argument("nome")
    f.add_argument("--vero", action="store_true")
    for opzione, valore in (("--argomenti", ""), ("--giri", "1"), ("--versione", ""), ("--cervello", ""), ("--parte", "1/1"), ("--senza", ""), ("--tetto", ""), ("--pausa", ""), ("--solo", "")):
        f.add_argument(opzione, default=valore)
    n = comandi.add_parser("rileggi")
    n.add_argument("nome")
    n.add_argument("--vero", action="store_true")
    for opzione, valore in (("--versione", ""), ("--parte", "1/1"), ("--senza", ""), ("--solo", ""), ("--pausa", "")):
        n.add_argument(opzione, default=valore)
    n.add_argument("--insieme", type=int, default=1)
    g = comandi.add_parser("fogli")
    g.add_argument("nomi", nargs="+")
    g.add_argument("--argomenti", default="")
    comandi.add_parser("voti").add_argument("codice")
    r = comandi.add_parser("resoconto")
    r.add_argument("nome")
    r.add_argument("--errori", type=int, default=0)
    c = comandi.add_parser("confronta")
    c.add_argument("prima")
    c.add_argument("dopo")
    a = p.parse_args()
    if getattr(a, "pausa", ""):
        banco.PAUSA = max(2.0, float(a.pausa))

    if a.comando == "controlla":
        quali = a.argomenti or [x for x in ARGOMENTI if leggi(x)]
        if ignoti := set(quali) - ARGOMENTI.keys():
            raise SystemExit(f"Argomenti che non esistono: {', '.join(ignoti)}")
        guasti = controlla(quali)
        print("\n".join(guasti) or f"Tutto a posto: {len(quali)} argomenti.")
        sys.exit(any(not g.startswith("(nota)") for g in guasti))
    elif a.comando == "fai":
        scelti = [x for x in a.argomenti.split(",") if x] or list(ARGOMENTI)
        da, _, fino = a.giri.partition("-")
        giri = {g % 10 for g in range(int(da), int(fino or da) + 1)}
        solo = {x for x in a.solo.split(",") if x}   # queste domande e basta, di qualunque giro: per provare una correzione su quelle che riguarda
        quali = [(x, q) for x in scelti for q in leggi(x) if (f"{x}-{q['n']:03}" in solo if solo else q["n"] % 10 in giri)]
        random.Random(7).shuffle(quali)  # gli argomenti mescolati: se ci si ferma a meta', la meta' fatta vale per tutti
        io, quanti = (int(x) for x in a.parte.split("/"))
        quali = quali[io - 1::quanti]
        if not a.vero:
            raise SystemExit(f"Sono {len(quali)} domande vere: usano le risposte gratuite di Jack, le stesse di chi lo usa. Se va bene, aggiungi --vero.")
        with tempfile.TemporaryDirectory(prefix="jack-", ignore_cleanup_errors=True) as cartella:
            if a.versione:
                banco.versione_di(a.versione, cartella)
            jack = mondo.entra(vere=True, cartella=Path(cartella) if a.versione else mondo.RADICE, web_vero=True, senza=tuple(a.senza.split(",")))
            banco.aggancia(jack, banco.un_cervello(jack, a.cervello) if a.cervello else None)
            banco.tetti(jack, a.tetto)
            intero = asyncio.run(fai(a.nome, quali, jack, f"-{io}" if quanti > 1 else "", a.cervello, banco._versione(a.versione)))
        print("\n" + resoconto(a.nome))
        sys.exit(not intero)
    elif a.comando == "rileggi":
        io, quanti = (int(x) for x in a.parte.split("/"))
        if not a.vero:
            raise SystemExit("Rilegge con le risposte gratuite di Jack, le stesse di chi lo usa. Se va bene, aggiungi --vero.")
        with tempfile.TemporaryDirectory(prefix="jack-", ignore_cleanup_errors=True) as cartella:
            if a.versione:
                banco.versione_di(a.versione, cartella)
            jack = mondo.entra(vere=True, cartella=Path(cartella) if a.versione else mondo.RADICE, web_vero=True, senza=tuple(a.senza.split(",")))
            intero = asyncio.run(rileggi(a.nome, jack, io, quanti, {x for x in a.solo.split(",") if x}, a.insieme))
        sys.exit(not intero)
    elif a.comando == "fogli":
        print(fogli(a.nomi, [x for x in a.argomenti.split(",") if x]))
    elif a.comando == "voti":
        print(voti(a.codice))
    elif a.comando == "resoconto":
        print(resoconto(a.nome, a.errori))
    else:
        print(confronta(a.prima, a.dopo))


if __name__ == "__main__":
    main()
