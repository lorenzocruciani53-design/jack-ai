"""Un programma lasciato acceso in sottofondo da Jack Code e' finito: Jack riparte da solo (26/12/2026).

Prima doveva andare a guardare lui, e di solito non lo faceva: le prove finivano male e nessuno lo diceva. Adesso il server guarda i
programmi accesi da Jack (non quelli dell'utente) finche' non finiscono. Finito uno, la pagina che ha davanti quella chat lo prende
(`prendi`) e manda a Jack un messaggio, come se glielo scrivesse l'utente: stessi permessi, stesso conto. Se nessuna pagina lo prende
arriva una notifica, e Jack riparte appena la chat si riapre: con nessuno davanti i PC non si toccano (sono_io.DA_SOLO).

Quello che c'e' da ricordare sta anche tra i dati dell'account («_veglie»): il server che riparte ricomincia quando il PC si ricollega.
Il messaggio non porta mai il comando intero ne' le sue scritte: sono parole di un programma, e nel messaggio passerebbero per parole
dell'utente. Jack le legge col suo strumento.
"""
from __future__ import annotations

import asyncio
import contextlib
import re
import sys
import time

from . import collegamento_pc, crediti, diretta, preferenze, push

PASSO, PASSO_LUNGO, DOPO = 3.0, 10.0, 300   # ogni quanto si guarda: spesso all'inizio, poi meno
ASPETTA_PAGINA = 8.0     # poi si manda la notifica
MASSIMO = 6              # ripartenze in un'ora per chat: un giro senza fine non deve consumare tutto l'uso
DURA = 8                 # secondi: un errore che se ne va da solo (si sta salvando un file) non sveglia nessuno
STESSO = 2               # lo stesso errore dello stesso programma: due volte, poi basta
VALE = 12 * 3600         # un programma finito da piu' tempo non fa ripartire niente
CHAT = 20                # ricordate per persona

_VEGLIE: dict[tuple[str, str], dict] = {}      # (utente, chat) -> {"pc", "base", "accesi": {n: comando}, "finiti": [...], "guasti": {n: [guasto gia' visto, {segno: volte}]}}
_COMPITI: dict[tuple[str, str], asyncio.Task] = {}
_RIPARTENZE: dict[tuple[str, str], list[float]] = {}


def _salva(utente: str, chat: str) -> None:
    v = _VEGLIE.get((utente, chat))

    def fai(dati: dict) -> None:
        tutte = dict(dati.get("_veglie") or {})
        tutte.pop(chat, None)
        if v and (v["accesi"] or v["finiti"]):
            tutte[chat] = {"pc": v["pc"], "base": v["base"], "accesi": dict(v["accesi"]), "finiti": list(v["finiti"]), "guasti": dict(v["guasti"])}
        dati["_veglie"] = dict(list(tutte.items())[-CHAT:])
        if not dati["_veglie"]:
            dati.pop("_veglie")
    try:
        preferenze.aggiorna_interni(utente, fai)
    except Exception as exc:  # noqa: BLE001 - in memoria c'e' lo stesso
        print(f"[veglia] non salvata: {exc!r}", file=sys.stderr)


def _di(utente: str, chat: str) -> dict | None:
    """Quella in memoria, o quella salvata da prima di un riavvio."""
    if (utente, chat) not in _VEGLIE:
        salvata = (preferenze.interni(utente).get("_veglie") or {}).get(chat)
        if isinstance(salvata, dict):
            _VEGLIE.setdefault((utente, chat), {"pc": str(salvata.get("pc") or ""), "base": dict(salvata.get("base") or {}),
                                                "accesi": dict(salvata.get("accesi") or {}), "finiti": list(salvata.get("finiti") or []),
                                                "guasti": dict(salvata.get("guasti") or {})})
    return _VEGLIE.get((utente, chat))


def _parti(utente: str, chat: str) -> None:
    compito = _COMPITI.get((utente, chat))
    if not compito or compito.done():
        _COMPITI[(utente, chat)] = asyncio.create_task(_guarda(utente, chat))


async def segui(utente: str, chat: str, pc: str, base: dict, esito: dict) -> None:
    """Jack ha appena acceso un programma che resta acceso."""
    v = await asyncio.to_thread(_di, utente, chat)
    if not v or v["pc"] != pc:
        if vecchio := _COMPITI.pop((utente, chat), None):   # guardava l'altro PC: finche' era vivo questo non partiva, e il programma nuovo non lo seguiva nessuno
            vecchio.cancel()
        v = _VEGLIE[(utente, chat)] = {"pc": pc, "base": {}, "accesi": {}, "finiti": [], "guasti": {}}
    v["base"] = {k: str(base[k]) for k in ("cartella", "chat") if base.get(k)}
    v["accesi"][str(esito.get("n"))] = str(esito.get("comando") or "")[:300]
    v["guasti"][str(esito.get("n"))] = [int(esito.get("guasto") or 0), {}]   # quello che ha scritto partendo Jack l'ha davanti
    await asyncio.to_thread(_salva, utente, chat)
    _parti(utente, chat)


async def visto(utente: str, chat: str, schede: list[dict]) -> None:
    """Jack ha gia' letto da se' che questi sono finiti (o li ha fermati): niente da dirgli."""
    v = _VEGLIE.get((utente, chat))
    for s in schede if v else ():   # letto adesso: di questo errore non serve svegliarlo
        if s.get("accesa") and s.get("guasto") and str(s.get("n")) in v["accesi"]:
            v["guasti"].setdefault(str(s["n"]), [0, {}])[0] = int(s["guasto"])
            v["finiti"] = [f for f in v["finiti"] if not (f.get("acceso") and f["n"] == s["n"])]
    chiusi = {str(s.get("n")) for s in schede if not s.get("accesa")}
    if not v or not chiusi & {*v["accesi"], *(str(f["n"]) for f in v["finiti"])}:
        return
    v["accesi"] = {n: c for n, c in v["accesi"].items() if n not in chiusi}
    v["guasti"] = {n: g for n, g in v["guasti"].items() if n in v["accesi"]}
    v["finiti"] = [f for f in v["finiti"] if str(f["n"]) not in chiusi]
    await asyncio.to_thread(_salva, utente, chat)


async def riprendi(utente: str, pc: str) -> None:
    """Quel PC si e' ricollegato: si ricomincia a guardare quello che era rimasto acceso."""
    with contextlib.suppress(Exception):
        for chat, v in (await asyncio.to_thread(preferenze.interni, utente)).get("_veglie", {}).items():
            if v.get("pc") == pc and v.get("accesi") and await asyncio.to_thread(_di, utente, chat):
                _parti(utente, chat)


async def _guarda(utente: str, chat: str) -> None:
    inizio, v = time.monotonic(), _VEGLIE[(utente, chat)]
    while v["accesi"] and _VEGLIE.get((utente, chat)) is v:
        await asyncio.sleep(PASSO if time.monotonic() - inizio < DOPO else PASSO_LUNGO)
        if not collegamento_pc.collegato(utente, v["pc"]):
            return   # spento o senza rete: si ricomincia quando torna (riprendi)
        try:
            esito = await collegamento_pc.chiedi(utente, v["pc"], "attivita_elenco", v["base"])
        except Exception:  # noqa: BLE001 - il filo e' caduto proprio adesso
            continue
        if not esito.get("ok"):
            continue
        ci_sono, nuovi, prima = {str(x.get("n")): x for x in esito.get("attivita") or []}, [], dict(v["accesi"])
        for n, comando in prima.items():
            x = ci_sono.get(n)
            if x and x.get("comando") == comando and x.get("accesa"):
                if rotto := _si_e_rotto(utente, chat, v, n, x):
                    nuovi.append({"n": int(n), "nome": _nome(comando), "acceso": True, "ts": int(time.time())})
                    v["guasti"][n] = rotto
                continue
            v["guasti"].pop(n, None)
            v["accesi"].pop(n, None)   # finito, o Jack su quel PC si e' riavviato e non c'e' piu'
            if x and x.get("comando") == comando and not x.get("fermata"):
                nuovi.append({"n": int(n), "nome": _nome(comando), "codice": x.get("codice"), "secondi": int(x.get("secondi") or 0), "ts": int(time.time())})
        v["finiti"] = [*(f for f in v["finiti"] if f["n"] not in {x["n"] for x in nuovi}), *nuovi][-10:]
        if v["accesi"] != prima or nuovi:
            await asyncio.to_thread(_salva, utente, chat)
        if nuovi:
            await _annuncia(utente, chat, v)


def _si_e_rotto(utente: str, chat: str, v: dict, n: str, x: dict) -> list | None:
    """Acceso, ma con un errore nuovo che resta li': [quale, {segno: volte}] da ricordare, o None. Mentre Jack risponde no: ci sta lavorando."""
    from . import rotte_chat
    visto, segni = v["guasti"].get(n) or [0, {}]
    quale, segno = int(x.get("guasto") or 0), str(x.get("guasto_segno") or "")
    if quale <= visto or int(x.get("guasto_da") or 0) < DURA or rotte_chat.sta_rispondendo(utente, chat):
        return None
    if segni.get(segno, 0) >= STESSO:
        return None
    return [quale, {**dict(list(segni.items())[-20:]), segno: segni.get(segno, 0) + 1}]


async def _annuncia(utente: str, chat: str, v: dict) -> None:
    from . import rotte_chat  # qui: usa ai_router, che usa questo modulo
    fine = time.monotonic() + 1800
    while rotte_chat.sta_rispondendo(utente, chat) and time.monotonic() < fine:  # sta ancora lavorando: forse lo legge da solo
        await asyncio.sleep(1)
    if not v["finiti"]:
        return
    diretta.risveglio(utente, chat)
    await asyncio.sleep(ASPETTA_PAGINA)
    if v["finiti"]:
        male, acceso = any(f.get("codice") for f in v["finiti"]), all(f.get("acceso") for f in v["finiti"])
        # Senza il comando: la chat puo' essere bloccata col PIN.
        from .lingue import di, tr
        l = await asyncio.to_thread(di, utente)
        testo = (tr(l, "Un programma acceso dà un errore: apri e lo guardo.") if acceso
                 else tr(l, "Il programma che aspettavi è finito con un errore: apri e vado avanti.") if male
                 else tr(l, "Il programma che aspettavi è finito: apri e vado avanti."))
        await asyncio.to_thread(push.manda, utente, "Jack", testo, f"/code?c={chat}", {"tag": f"veglia-{chat}"})


_PAROLA = re.compile(r"[A-Za-z0-9_-]{1,20}")


def _nome(comando: str) -> str:
    """«npm test», «python»: solo le prime parole semplici, mai un percorso, un indirizzo o una frase."""
    parole = []
    for p in comando.split()[:2]:
        if not _PAROLA.fullmatch(p) or p.startswith("-"):
            break
        parole.append(p)
    return " ".join(parole)


def _messaggio(finiti: list[dict]) -> str:
    righe = []
    for f in finiti:
        quale = f"Il programma {f['n']}" + (f" («{f['nome']}»)" if f.get("nome") else "")
        if f.get("acceso"):
            righe.append(f"{quale} è acceso ma dà un errore.")
            continue
        righe.append(f"{quale} è finito" + (f" con un errore (codice {f['codice']})." if f.get("codice") else "."))
    return "🔔 " + " ".join(righe) + (" Leggi che cosa ha scritto e vai avanti." if len(finiti) == 1 else " Leggi che cosa hanno scritto e vai avanti.")


_RISVEGLIO = re.compile(r"🔔 Il programma (\d{1,6})\b")
_MOSTRA = re.compile(r"(?i)^(?:(?:ok|ora|adesso|poi|jack|bene|perfetto|dai)[ ,]+){0,3}(?:(?:mi )?(?:fai|fa['’]|puoi far(?:mi)?|fammi|fatemi) (?:vedere|un po['’]? vedere)|(?:mi )?(?:mostri|mostrami|apri|aprimi|puoi (?:mostrarmi|aprirmi|aprire)))\b")
_QUALE_SEZIONE = (
    ("modifiche", re.compile(r"(?i)\b(?:le |tutte le )?modifiche\b|\b(?:che )?cos(?:a|e)? (?:hai|è stato|e['’] stato|è|e['’]) cambiat[oa]\b|\b(?:quello|ciò) che hai (?:cambiato|modificato)\b")),
    ("attivita", re.compile(r"(?i)\battivit[àa]['’]? in (?:background|sottofondo)\b|\b(?:programmi|processi) (?:accesi|in (?:background|sottofondo))\b")),
    ("terminale", re.compile(r"(?i)\b(?:il |nel |dal |sul )?terminale\b")))


def sezione_chiesta(testo) -> str:
    """«Fammi vedere cosa hai cambiato», «apri il terminale»: la sezione del pannello, o ''. Solo richieste corte che dicono quello."""
    testo = " ".join(testo[:200].split()) if isinstance(testo, str) and len(testo) < 160 else ""
    if not (m := _MOSTRA.match(testo)):
        return ""
    return next((nome for nome, cosa in _QUALE_SEZIONE if cosa.search(testo, m.end())), "")


def primo_passo(chiesto) -> tuple[str, dict] | None:
    """Svegliato da un programma: il primo passo e' leggere che cosa ha scritto, e lo fa l'app senza chiederlo all'AI."""
    n = _RISVEGLIO.match(chiesto) if isinstance(chiesto, str) else None
    return ("programma_acceso", {"azione": "leggi", "numero": int(n[1])}) if n else None


def accanto(chiesto, telefono: bool, evento) -> str:
    """La nota per Jack accanto al messaggio: da dove si comincia dopo un risveglio, o la sezione che l'app ha gia' aperto."""
    if isinstance(chiesto, str) and _RISVEGLIO.match(chiesto):
        if "acceso ma" in chiesto[:90]:
            return ("[Nota dell'app: le scritte del programma e i file dell'errore arrivano qui sotto, gia' letti. Se l'errore sta in quello che hai scritto o cambiato tu in questa chat, "
                    "correggilo e controlla che il programma torni a posto. Se invece quel file lo sta cambiando l'utente non toccarlo: digli in due righe che cosa non va e proponi la correzione.]")
        return ("[Nota dell'app: le scritte del programma e i file dell'errore arrivano qui sotto, gia' letti. Se e' andato male correggi e riprova; "
                "se e' andato bene continua quello che l'utente aveva chiesto.]")
    if not telefono and (sezione := sezione_chiesta(chiesto)):
        evento("sezione", f'{{"sezione": "{sezione}", "numero": 0}}')
        nome = {"modifiche": "Modifiche", "attivita": "Attività in background", "terminale": "Terminale"}[sezione]
        return f"[Nota dell'app: la sezione «{nome}» e' gia' aperta accanto alla chat, l'utente la sta guardando. Riassumi in due righe quello che conta, senza ricopiare il codice.]"
    return ""


async def prendi(utente: str, chat: str) -> str:
    """La pagina davanti a quella chat prende quello che e' finito, una volta sola: '' se non c'e' niente (o non adesso)."""
    from . import rotte_chat
    v = await asyncio.to_thread(_di, utente, chat)
    adesso = time.time()
    if not v or not v["finiti"] or rotte_chat.sta_rispondendo(utente, chat):
        return ""
    volte = [t for t in _RIPARTENZE.get((utente, chat), []) if adesso - t < 3600]
    if len(volte) >= MASSIMO or await asyncio.to_thread(crediti.fermo, utente):
        return ""
    finiti, v["finiti"] = v["finiti"], []   # subito, prima di aspettare: con due pagine aperte vale la prima
    await asyncio.to_thread(_salva, utente, chat)
    finiti = [f for f in finiti if adesso - float(f.get("ts") or 0) < VALE]
    if not finiti:
        return ""
    _RIPARTENZE[(utente, chat)] = [*volte, adesso]
    return _messaggio(finiti)
