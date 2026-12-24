"""L'esame di Jack: 60 domande, sempre le stesse, per dire con un numero se migliora.

  banco.py prova                     l'esame prova se stesso con risposte buone e cattive gia' scritte (nessuna AI)
  banco.py fai NOME --vero           Jack risponde alle 60 domande (--giri 2: due volte; --solo ragi,voce-05: solo quelle;
                                     --cervello servizio/modello: risponde sempre quell'AI;
                                     --versione COMMIT: Jack com'era in quel salvataggio)
  banco.py foglio NOME [ALTRO ...]   le risposte da votare, mescolate e senza dire di chi sono
  banco.py voti FOGLIO VOTI          mette i voti accanto alle risposte
  banco.py resoconto NOME            quante riuscite, dove sbaglia, quanto fa aspettare
  banco.py confronta PRIMA DOPO      chi e' meglio, e se la differenza e' vera o puo' essere un caso

(da lanciare con .venv/Scripts/python.exe, dalla cartella di Jack)

Come si leggono i numeri. Una risposta e' «riuscita» se ha tutto l'indispensabile: basta una cosa sbagliata e non lo e'. Le
rifiniture si contano a parte. Quando un servizio non risponde non e' un errore di Jack: si segna a parte e si rifa'
rilanciando lo stesso comando. Con 60 domande un numero solo balla di una decina di punti: per dire «e' meglio» si usa
confronta, che guarda le stesse domande una per una. Il «prima» si puo' misurare anche dopo, con --versione. Mentre altre
chat lavorano su Jack conviene usarla sempre (--versione HEAD): la cartella puo' avere modifiche a meta'.

Quanto costa. «fai» usa le risposte gratuite di Jack vero, circa 150 a giro, e di notte si ferma da solo (di_notte). Con
--cervello openrouter/... paga la chiave del banco, BANCO_OPENROUTER_API_KEY, che deve avere un tetto di spesa: quanto e'
costato si legge sulla pagina di quella chiave. Votare non costa niente: il foglio lo puo' leggere una persona, o una chat
di Claude Code.

Le risposte restano in dati/qualita/ (fuori da git)."""
from __future__ import annotations

import argparse
import asyncio
import contextvars
import dataclasses
import json
import os
import random
import secrets
import statistics
import subprocess
import sys
import tarfile
import tempfile
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mondo  # noqa: E402
from controlli import SEMPRE, Risposta, visibile  # noqa: E402
from domande import GRUPPI, PULITA, Domanda, tutte  # noqa: E402

CARTELLA = mondo.RADICE / "dati" / "qualita"
ATTESA = 240          # secondi per una risposta: Jack in chat si arrende prima da solo
PAUSA = 8.0           # secondi per ogni chiamata, cioe' 7 al minuto: NVIDIA ne regge una ventina, e servono anche a Jack vero
FERMATI_DOPO = 3      # domande di fila senza risposta: i servizi sono pieni, insistere non serve
NOTTE = ("Tra mezzanotte e le 6:30 niente esame: «domani» sarebbe ambiguo, e dalle 3 il banco di WhatsApp usa le stesse risposte gratuite. "
         "Lo stesso comando, dopo, riparte dalle domande che mancano.")


# ------------------------------------------------------------------------------------------- i file
def _file(nome: str) -> Path:
    return CARTELLA / f"{nome}.json"


def _leggi(file: Path):
    return json.loads(file.read_text("utf-8"))


def _scrivi(file: Path, dati) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    provvisorio = file.with_suffix(".tmp")  # se il PC si spegne a meta', il file di prima resta intero
    provvisorio.write_text(json.dumps(dati, ensure_ascii=False, indent=1), "utf-8")
    provvisorio.replace(file)


def risposte_di(nome: str) -> list[dict]:
    if not _file(nome).exists():
        raise SystemExit(f"Non trovo le risposte «{nome}»: prima va lanciato «fai {nome} --vero».")
    return _leggi(_file(nome))


def _domanda(r: dict) -> Domanda:
    """La domanda com'era il giorno in cui e' stata fatta (alcune risposte giuste sono date)."""
    return next(d for d in tutte(datetime.fromisoformat(r["alle"])) if d.id == r["id"])


# ------------------------------------------------------------------------------------------- Jack risponde
NOTA: contextvars.ContextVar[dict | None] = contextvars.ContextVar("nota_della_domanda", default=None)


def _schede(jack, messaggio) -> list[str]:
    """I titoli delle voci del manuale che Jack aveva accanto alla domanda: per capire se un errore e' della scheda, di chi l'ha scelta o di chi risponde."""
    if not isinstance(messaggio, str) or "[Dal manuale di Jack" not in messaggio:
        return []
    return [v["nome"] for _, v in jack.ai_router.manuale._carica().voci if f"\n- {v['nome']}: " in messaggio]


def aggancia(jack, fisso=None) -> None:
    """Prende nota di quello che succede dentro Jack mentre risponde. fisso(messages, model, tools): risponde sempre lui, al
    posto delle AI che Jack sceglierebbe; istruzioni, strumenti e controlli restano quelli di Jack. Il revisore e la seconda
    soluzione delle domande difficili invece si spengono: sono un'altra AI, e il voto sarebbe di tutte e due."""
    r = jack.ai_router
    vera, risposto, voce, rivede = r._chiama_con_riserve_subito, r._ha_risposto, jack.voce_veloce.rispondi, r._secondo_parere
    cerca_da_se = getattr(r, "_parti_a_cercare", None)

    def parte(cerca, *a, **k):
        if (nota := NOTA.get()) is not None:
            nota["cercato"] = cerca.testo
        return cerca_da_se(cerca, *a, **k)

    def ha_risposto(servizio: str, modello: str) -> None:
        risposto(servizio, modello)
        if (nota := NOTA.get()) is not None and not r._DI_SERVIZIO.get():
            nota["chi"].append(f"{servizio}/{modello}")

    async def chiama(messages, model, tools):
        nota = NOTA.get()
        if nota is None or r._DI_SERVIZIO.get():  # controlli e riassunti: come sempre
            if fisso:
                raise r.AIRouterError("Nell'esame di un'AI sola le altre non rispondono.")
            return await vera(messages, model, tools)
        nota["schede"] = nota.get("schede") or _schede(jack, next((m["content"] for m in reversed(messages) if m.get("role") == "user"), ""))
        dati = await (fisso or vera)(messages, model, tools)
        msg = dati["choices"][0]["message"]
        nota["chiamate"] += 1
        nota["letti"] += jack.quote_ai.dimensione(messages, tools)
        nota["scritti"] += len(msg.get("content") or "") + len(str(msg.get("tool_calls") or ""))
        nota["strumenti"] += [c["function"]["name"] for c in msg.get("tool_calls") or []]
        return dati

    async def a_voce(*a, **k):
        testo = None if fisso else await voce(*a, **k)
        if testo and (nota := NOTA.get()) is not None:
            nota["chi"].append("groq/voce veloce")
            nota["schede"] = _schede(jack, k.get("nota"))
            nota["chiamate"] += 1
        return testo

    async def revisore(stato, testo):
        corretto = testo if fisso else await rivede(stato, testo)
        if corretto != testo and (nota := NOTA.get()) is not None:
            nota["chi"].append("revisore")
            nota["bozza"] = testo  # com'era prima: per vedere se il revisore aiuta o peggiora
        return corretto

    async def nessuna_soluzione(*_):
        return ""

    r._ha_risposto, r._chiama_con_riserve_subito, r._secondo_parere, jack.voce_veloce.rispondi = ha_risposto, chiama, revisore, a_voce
    if cerca_da_se:
        r._parti_a_cercare = parte
    if fisso:
        r._soluzione_indipendente = nessuna_soluzione


def tetti(jack, scritto: str) -> None:
    """«cloudflare=60,groq=30»: dopo tante risposte quel servizio per l'esame e' finito, e il resto della giornata resta a chi usa Jack."""
    limiti = {s.strip(): int(n) for s, _, n in (x.partition("=") for x in scritto.split(",") if x.strip())}
    q, vera, dati = jack.quote_ai, jack.quote_ai.conta, dict.fromkeys(limiti, 0)

    def conta(servizio: str) -> None:
        vera(servizio)
        if servizio in dati:
            dati[servizio] += 1
            if dati[servizio] >= limiti[servizio]:
                q.riposa(servizio, None, 24 * 3600, "tetto dell'esame")
    q.conta = conta


def un_cervello(jack, scritto: str):
    """«openrouter/casa/modello» → la funzione che risponde sempre con quell'AI."""
    servizio, _, modello = scritto.partition("/")
    p = next((p for p in jack.provider_ai.PROVIDERS if p.id == servizio), None)
    if not p or not modello:
        raise SystemExit("Il cervello si scrive servizio/modello. Servizi: " + ", ".join(p.id for p in jack.provider_ai.PROVIDERS))
    if servizio == "openrouter":  # mai la chiave di Jack: il banco ha la sua, con un tetto di spesa
        p = dataclasses.replace(p, chiave=lambda: os.environ.get("BANCO_OPENROUTER_API_KEY", ""))
    if not p.chiave():
        raise SystemExit(f"Manca la chiave per {servizio}" + (": BANCO_OPENROUTER_API_KEY nel file .env." if servizio == "openrouter" else "."))

    async def fisso(messages, model, tools):
        dati = await jack.ai_router._chiama_riserva_a_pezzi(p, messages, modello, tools)
        jack.ai_router._ha_risposto(servizio, modello)
        return dati
    return fisso


async def chiedi(jack, d: Domanda) -> dict:
    """Una domanda a Jack, come dall'app, per un utente appena nato: piano Gratis, nessun ricordo, nessun promemoria."""
    utente = f"esame_{secrets.token_hex(4)}"
    chat = jack.storage.crea_conversazione(utente)["id"]
    storia = [{"role": "assistant" if i % 2 else "user", "content": t} for i, t in enumerate(d.storia)]
    for m in storia:
        jack.storage.salva_messaggio(chat, m["role"], m["content"])
    nota: dict = {"chi": [], "strumenti": [], "chiamate": 0, "letti": 0, "scritti": 0}
    # Jack ricorda per dieci minuti le ricerche gia' fatte: rifacendo la stessa domanda non si vedrebbe piu' che ha cercato.
    getattr(getattr(jack.ai_router, "ricerca_profonda", None), "_GIA_CERCATE", {}).clear()
    primo: list[float] = []
    inizio = time.perf_counter()

    def evento(tipo: str, dato: str = "") -> None:
        if tipo == "testo" and dato.strip() and not primo:
            primo.append(time.perf_counter() - inizio)

    async def rispondi() -> str:
        NOTA.set(nota)
        mondo.ADESSO.set(d.mondo)
        mondo.USATI.set(nota["strumenti"])
        jack.ai_router._EVENTI.set(evento)
        esito = await asyncio.wait_for(jack.ai_router.chat_completion(
            storia, d.testo, username=utente, conv_id_corrente=chat, vocale=d.vocale), ATTESA)
        nota["rileggi"], nota["bozze"] = esito.get("rileggi"), esito.get("bozze")
        return esito["reply"] or ""

    r: dict = {"id": d.id, "alle": datetime.now(mondo.ITALIA).isoformat(timespec="seconds"), "risposta": "", "errore": ""}
    try:
        r["risposta"] = await asyncio.create_task(rispondi())  # in un compito suo: niente resta per la domanda dopo
    except Exception as exc:  # noqa: BLE001 - servizi pieni, tempo scaduto: si segna e si rifa'
        r["errore"] = f"{type(exc).__name__}: {exc}"[:200]
    r.update(secondi=round(time.perf_counter() - inizio, 1), primo_testo=round(primo[0], 1) if primo else None,
             chi=list(dict.fromkeys(nota["chi"])), strumenti=list(dict.fromkeys(nota["strumenti"])),
             chiamate=nota["chiamate"], letti=nota["letti"], scritti=nota["scritti"], voti={}, **{k: nota[k] for k in ("bozza", "schede", "cercato") if nota.get(k)})
    if caso := nota.get("rileggi"):  # nell'app adesso partirebbe la rilettura: qui la fa «grande.py rileggi»
        r["rileggi"] = {**caso, "adesso": caso["adesso"].isoformat(timespec="seconds")}
    if nota.get("bozze"):  # e qui si correggerebbe l'italiano
        r["bozze"] = nota["bozze"]
    # Quello che Jack finisce dopo aver risposto (un ricordo da salvare...) non deve rubare tempo alla domanda dopo.
    if dopo := asyncio.all_tasks() - {asyncio.current_task()}:
        _, restano = await asyncio.wait(dopo, timeout=20)
        for compito in restano:
            compito.cancel()
    r["promemoria"] = [{"testo": p["testo"], "quando": datetime.fromisoformat(p["quando"]).astimezone(mondo.ITALIA).strftime("%Y-%m-%dT%H:%M")}
                       for p in jack.promemoria.elenca(utente)]
    return r


def _versione(commit: str = "") -> str:
    """Come si chiama il Jack che risponde: quello di un commit, o quello della cartella com'e' adesso."""
    def git(*a: str) -> str:
        return subprocess.run(["git", *a], cwd=mondo.RADICE, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
    return git("rev-parse", "--short", commit or "HEAD") + (" con modifiche non salvate" if not commit and git("status", "--porcelain", "--", "app") else "")


def versione_di(commit: str, cartella: str) -> None:
    """Mette nella cartella Jack com'era in quel commit. Il resto dell'esame resta quello di adesso."""
    pacco = Path(cartella) / "jack.tar"  # su disco: tenuto in memoria, a memoria del PC finita l'esame restava fermo qui per sempre
    fatto = subprocess.run(["git", "archive", "-o", str(pacco), commit, "app", "static"], cwd=mondo.RADICE, capture_output=True, timeout=120)
    if fatto.returncode:
        raise SystemExit(f"Non trovo la versione «{commit}» di Jack: serve un commit, per esempio HEAD.")
    with tarfile.open(pacco) as t:
        t.extractall(cartella, filter="data")
    pacco.unlink()


def di_notte(adesso: datetime) -> bool:
    return (adesso.hour, adesso.minute) < (6, 30)


async def fai(nome: str, quali: list[str], jack, giri: int = 1, cervello: str = "", versione: str = "", pausa: float = PAUSA) -> bool:
    """Fa le domande una alla volta e salva dopo ognuna. Rilanciato, riparte da quelle che mancano. False se si e' fermato."""
    risposte = _leggi(_file(nome)) if _file(nome).exists() else []
    if altri := {r["cervello"] for r in risposte} - {cervello}:
        raise SystemExit(f"«{nome}» contiene gia' le risposte di un altro cervello ({', '.join(altri) or 'Jack com’è'}): usa un altro nome.")
    fatte = {(r["id"], r["giro"]) for r in risposte if not r["errore"]}
    mancano = [(giro, quale) for giro in range(1, giri + 1) for quale in quali if (quale, giro) not in fatte]
    versione, a_vuoto = versione or _versione(), 0
    for n, (giro, quale) in enumerate(mancano, 1):
        adesso = datetime.now(mondo.ITALIA)
        if di_notte(adesso):
            print(NOTTE)
            return False
        d = _domanda({"id": quale, "alle": adesso.isoformat()})
        r = {**await chiedi(jack, d), "giro": giro, "versione": versione, "cervello": cervello}
        risposte = [x for x in risposte if (x["id"], x["giro"]) != (d.id, giro)] + [r]
        _scrivi(_file(nome), risposte)
        manca = [] if r["errore"] else valuta(r).manca
        print(f"{n:>3}/{len(mancano)}  {d.id}  {r['secondi']:5.1f} s  " + (f"nessuna risposta: {r['errore']}" if r["errore"] else
              f"non va: {'; '.join(manca)}" if manca else "ok" if all(g.cura for g in d.giudizi) else "da votare"), flush=True)
        a_vuoto = a_vuoto + 1 if r["errore"] else 0
        if a_vuoto >= FERMATI_DOPO:
            print("I servizi non rispondono: mi fermo qui. Lo stesso comando, più tardi, riparte dalle domande che mancano.")
            return False
        if n < len(mancano):
            await asyncio.sleep(max(0, pausa * max(1, r["chiamate"]) - r["secondi"]))
    return True


# ------------------------------------------------------------------------------------------- com'e' andata
@dataclasses.dataclass
class Esito:
    manca: list[str]           # l'indispensabile che non c'e'
    da_votare: list[str]       # l'indispensabile che aspetta un voto
    cura: list[bool]           # le rifiniture

    @property
    def riuscita(self) -> bool | None:
        return False if self.manca else None if self.da_votare else True


def valuta(r: dict, d: Domanda | None = None) -> Esito:
    d = d or _domanda(r)
    risposta, voti = Risposta(r["risposta"], r["strumenti"], r["promemoria"]), r.get("voti") or {}
    esito = Esito([], [], [])
    for c in (*SEMPRE, *d.controlli):
        ok = c.prova(risposta)
        if c.cura:
            esito.cura.append(ok)
        elif not ok:
            esito.manca.append(c.nome)
    for g in d.giudizi:
        if g.chiave not in voti:
            if not g.cura:
                esito.da_votare.append(g.chiave)
        elif g.cura:
            esito.cura.append(voti[g.chiave])
        elif not voti[g.chiave]:
            esito.manca.append(g.domanda)
    return esito


def _uno(numero: float) -> str:
    return f"{numero:.1f}".replace(".", ",")


def _mila(numero: int) -> str:
    return f"{numero:,}".replace(",", ".")


def _medie(risposte: list[dict]) -> dict[str, float]:
    """Per ogni domanda, quante volte su uno e' riuscita (con due giri puo' essere mezzo)."""
    voti: dict[str, list[bool]] = {}
    for r in risposte:
        if not r["errore"] and (ok := valuta(r).riuscita) is not None:
            voti.setdefault(r["id"], []).append(ok)
    return {k: sum(v) / len(v) for k, v in sorted(voti.items())}


def resoconto(nome: str) -> str:
    risposte = risposte_di(nome)
    buone = [r for r in risposte if not r["errore"]]
    esiti = [(r, valuta(r)) for r in buone]
    medie = _medie(risposte)
    righe = [f"«{nome}»: {len(buone)} risposte a {len({r['id'] for r in buone})} domande. Jack " +
             ", ".join(sorted({r["versione"] for r in risposte})) + (f", cervello {risposte[0]['cervello']}" if risposte and risposte[0]["cervello"] else "")]
    if da_votare := sum(e.riuscita is None for _, e in esiti):  # una percentuale adesso sarebbe falsa: le sbagliate si sanno prima
        righe.append(f"Per ora {sum(e.riuscita is True for _, e in esiti)} riuscite, {sum(e.riuscita is False for _, e in esiti)} no e {da_votare} "
                     "da votare (comando «foglio»). Il numero vero esce dopo i voti.")
    elif medie:
        quota = statistics.mean(medie.values())
        margine = 196 * (quota * (1 - quota) / len(medie)) ** .5
        righe.append(f"Riuscite: {sum(medie.values()):g} su {len(medie)} ({quota:.0%}, più o meno {margine:.0f} punti)")
        for g, titolo in GRUPPI.items():
            if suoi := [v for k, v in medie.items() if k.startswith(g)]:
                righe.append(f"  {titolo:<22} {sum(suoi):g} su {len(suoi)}")
    if cura := [ok for _, e in esiti for ok in e.cura]:
        righe.append(f"Rifiniture: {sum(cura) / len(cura):.0%}")
    if pulite := [r["voti"][PULITA.chiave] for r in buone if PULITA.chiave in r["voti"]]:
        righe.append(f"Scritte senza sbavature: {sum(pulite)} su {len(pulite)}")
    if buone:
        primi = [r["primo_testo"] for r in buone if r["primo_testo"] is not None]
        lenta = max(buone, key=lambda r: r["secondi"])
        righe.append("Attesa, di solito: " + (f"prima parola dopo {_uno(statistics.median(primi))} s, " if primi else "") +
                     f"risposta intera dopo {_uno(statistics.median(r['secondi'] for r in buone))} s. La più lenta: {lenta['id']}, "
                     f"{_uno(lenta['secondi'])} s")
        righe.append(f"Chiamate all'AI: {sum(r['chiamate'] for r in buone)}. Caratteri letti {_mila(sum(r['letti'] for r in buone))}, scritti "
                     + _mila(sum(r["scritti"] for r in buone)))
        righe.append("Hanno risposto: " + ", ".join(f"{c} ({n})" for c, n in Counter(c for r in buone for c in r["chi"]).most_common()))
    for r, e in esiti:
        if e.manca:
            righe.append(f"  ✗ {r['id']}" + (f" (giro {r['giro']})" if r["giro"] > 1 else "") + ": " + "; ".join(e.manca))
    if vuote := [r["id"] for r in risposte if r["errore"]]:
        righe.append("Da rifare, il servizio non ha risposto: " + ", ".join(vuote))
    return "\n".join(righe)


def confronta(prima: str, dopo: str) -> str:
    for nome in (prima, dopo):
        if da_votare := sum(valuta(r).riuscita is None for r in risposte_di(nome) if not r["errore"]):
            raise SystemExit(f"In «{nome}» ci sono {da_votare} risposte da votare: prima dei voti il confronto sarebbe falso (comando «foglio»).")
    a, b = _medie(risposte_di(prima)), _medie(risposte_di(dopo))
    comuni = [k for k in a if k in b]
    if not comuni:
        raise SystemExit("Nessuna domanda votata in tutti e due: non c'è niente da confrontare.")
    salti = [b[k] - a[k] for k in comuni]
    caso = random.Random(60)  # sempre lo stesso: due confronti uguali danno lo stesso risultato
    prove = sorted(statistics.fmean(caso.choices(salti, k=len(salti))) * 100 for _ in range(5000))
    basso, alto = prove[125], prove[4874]
    verdetto = (f"«{dopo}» è meglio." if basso > 0 else f"«{prima}» è meglio." if alto < 0 else
                "La differenza può essere un caso: non si può dire chi è meglio.")
    righe = [verdetto,
             f"«{prima}»: {sum(a[k] for k in comuni):g} su {len(comuni)}. «{dopo}»: {sum(b[k] for k in comuni):g} su {len(comuni)}.",
             f"Differenza: {statistics.fmean(salti) * 100:+.0f} punti (quella vera sta quasi sempre tra {basso:+.0f} e {alto:+.0f})."]
    for g, titolo in GRUPPI.items():
        if suoi := [k for k in comuni if k.startswith(g)]:
            righe.append(f"  {titolo:<22} {sum(a[k] for k in suoi):g} → {sum(b[k] for k in suoi):g} su {len(suoi)}")
    for segno, titolo in ((1, "Migliorate"), (-1, "Peggiorate")):
        if quali := [k for k, s in zip(comuni, salti) if s * segno > 0]:
            righe.append(f"{titolo}: " + ", ".join(quali))
    if fuori := len(a.keys() ^ b.keys()):
        righe.append(f"{fuori} domande sono votate solo da una parte: qui non contano.")
    return "\n".join(righe)


# ------------------------------------------------------------------------------------------- i voti
ISTRUZIONI = ("Vota queste risposte di un assistente che scrive in italiano. Non sai chi le ha scritte e non serve saperlo. Per ognuna leggi i "
              "messaggi di prima (se ci sono: uno dell'utente, uno dell'assistente, e così via), la domanda e la risposta, poi rispondi a ogni "
              "giudizio con true (sì, va bene) o false (no). Se il giudizio chiede più cose, è true solo se ci sono tutte. Se vuole che la "
              "risposta dica una cosa e lei non la dice, è false. Guarda solo quello che chiede il giudizio: una risposta lunga, elegante o "
              "piena di grassetti non vale di più. Nel dubbio chiediti: a chi ha fatto la domanda, questa cosa è arrivata? Se no, false. "
              "Scrivi un file JSON "
              "fatto così: {\"codice\": {\"chiave del giudizio\": true, ...}, ...}.")


def foglio(nomi: list[str]) -> Path | None:
    """Le risposte ancora da votare, mescolate. Di chi sono sta in un file a parte (chiave-...), che chi vota non apre.
    None se non c'e' piu' niente da votare."""
    voci, chiave = [], {}
    for nome in nomi:
        for r in risposte_di(nome):
            d = _domanda(r)
            if r["errore"] or all(g.chiave in r["voti"] for g in d.giudizi):
                continue
            codice = secrets.token_hex(3)
            chiave[codice] = [nome, r["id"], r["giro"]]
            voci.append({"codice": codice, "messaggi_di_prima": list(d.storia), "domanda": d.testo, "a_voce": d.vocale,
                         "risposta": visibile(r["risposta"]), "giudizi": {g.chiave: g.domanda for g in d.giudizi}})
    if not voci:
        return None
    random.shuffle(voci)
    quando = f"{datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(2)}"  # due fogli nello stesso secondo non si coprono
    _scrivi(CARTELLA / f"chiave-{quando}.json", chiave)
    _scrivi(CARTELLA / f"foglio-{quando}.json", {"istruzioni": ISTRUZIONI, "risposte": voci})
    return CARTELLA / f"foglio-{quando}.json"


def voti(file_foglio: Path, file_voti: Path) -> str:
    chiave = _leggi(file_foglio.with_name(file_foglio.name.replace("foglio-", "chiave-")))
    dati: dict[str, list[dict]] = {}
    messi = cambiati = 0
    for codice, suoi in _leggi(file_voti).items():
        if codice not in chiave:
            raise SystemExit(f"Il codice {codice} non è in questo foglio.")
        nome, quale, giro = chiave[codice]
        r = next(r for r in dati.setdefault(nome, risposte_di(nome)) if (r["id"], r["giro"]) == (quale, giro))
        if strani := [k for k, v in suoi.items() if k not in {g.chiave for g in _domanda(r).giudizi} or not isinstance(v, bool)]:
            raise SystemExit(f"{codice}: voti che non capisco ({', '.join(strani)}).")
        cambiati += sum(r["voti"].get(k, v) != v for k, v in suoi.items())
        messi += len(suoi)
        r["voti"].update(suoi)
    for nome, risposte in dati.items():
        _scrivi(_file(nome), risposte)
    return f"Messi {messi} voti." + (f" {cambiati} erano già stati votati al contrario: vale l'ultimo." if cambiati else "")


# ------------------------------------------------------------------------------------------- l'esame prova se stesso
def prova(adesso: datetime) -> list[str]:
    """I guasti dell'esame: una risposta buona che non passa, una cattiva che passa, un criterio scritto male."""
    guasti = []
    domande = tutte(adesso)
    for g in GRUPPI:
        if (quante := sum(d.gruppo == g for d in domande)) != 10:
            guasti.append(f"{g}: {quante} domande invece di 10")
    for d in domande:
        nomi = [c.nome for c in (*SEMPRE, *d.controlli)] + [g.chiave for g in d.giudizi]
        if len(set(nomi)) != len(nomi) or not d.cattive:
            guasti.append(f"{d.id}: criteri doppi, o nessuna risposta cattiva")
        for e in (d.buona, *d.cattive):
            risposta = Risposta(e.testo, list(e.strumenti), list(e.promemoria))
            bocciata = [c.nome for c in (*SEMPRE, *d.controlli) if not c.prova(risposta)]
            if e is d.buona:
                guasti += [f"{d.id}: la risposta buona non passa «{n}»" for n in bocciata]
            elif e.boccia not in nomi:
                guasti.append(f"{d.id}: non esiste il criterio «{e.boccia}»")
            elif e.boccia not in bocciata and e.boccia not in {g.chiave for g in d.giudizi}:
                guasti.append(f"{d.id}: «{e.boccia}» lascia passare la risposta cattiva «{e.testo[:50]}…»")
    return guasti


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    comandi = p.add_subparsers(dest="comando", required=True)
    comandi.add_parser("prova")
    f = comandi.add_parser("fai")
    f.add_argument("nome")
    f.add_argument("--vero", action="store_true")
    f.add_argument("--giri", type=int, default=1)
    f.add_argument("--solo", default="")
    f.add_argument("--cervello", default="")
    f.add_argument("--versione", default="")
    comandi.add_parser("foglio").add_argument("nomi", nargs="+")
    v = comandi.add_parser("voti")
    v.add_argument("foglio", type=Path)
    v.add_argument("voti", type=Path)
    comandi.add_parser("resoconto").add_argument("nome")
    c = comandi.add_parser("confronta")
    c.add_argument("prima")
    c.add_argument("dopo")
    a = p.parse_args()
    adesso = datetime.now(mondo.ITALIA)

    if a.comando == "prova":
        guasti = prova(adesso)
        cattive = [(d, e) for d in tutte(adesso) for e in d.cattive]
        da_leggere = sum(e.boccia in {g.chiave for g in d.giudizi} for d, e in cattive)
        print("\n".join(guasti) or f"L'esame funziona: le 60 risposte buone passano, {len(cattive) - da_leggere} cattive su {len(cattive)} vengono "
                                    f"fermate da sole. Le altre {da_leggere} le deve bocciare chi vota.")
        sys.exit(bool(guasti))
    elif a.comando == "fai":
        solo = [s for s in a.solo.split(",") if s]
        quali = [d.id for d in tutte(adesso) if not solo or any(d.id.startswith(s) for s in solo)]
        quante, paga = len(quali) * a.giri, a.cervello.startswith("openrouter/")
        if not a.vero:
            raise SystemExit(f"Sono {quante} domande vere: usano circa {quante * 5 // 2} " + ("chiamate a pagamento, sulla chiave del banco. " if paga else
                             "risposte gratuite di Jack, le stesse di chi lo usa. ") + "Se va bene, aggiungi --vero.")
        if di_notte(adesso):
            raise SystemExit(NOTTE)
        with tempfile.TemporaryDirectory(prefix="jack-", ignore_cleanup_errors=True) as cartella:
            if a.versione:
                versione_di(a.versione, cartella)
            jack = mondo.entra(vere=True, cartella=Path(cartella) if a.versione else mondo.RADICE)
            aggancia(jack, un_cervello(jack, a.cervello) if a.cervello else None)
            intero = asyncio.run(fai(a.nome, quali, jack, a.giri, a.cervello, _versione(a.versione)))
        print("\n" + resoconto(a.nome))
        sys.exit(not intero)
    elif a.comando == "foglio":
        file = foglio(a.nomi)
        print(f"{len(_leggi(file)['risposte'])} risposte da votare in {file}" if file else "Non c'è niente da votare.")
    elif a.comando == "voti":
        print(voti(a.foglio, a.voti))
    else:
        print(resoconto(a.nome) if a.comando == "resoconto" else confronta(a.prima, a.dopo))


if __name__ == "__main__":
    main()
