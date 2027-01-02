"""Prova di carico ripetibile: quante persone insieme regge Jack con UN processo solo (come su Render).

Avvia un Jack locale (in un processo a parte, come il server vero) con:
- un database FINTO: gli archivi in memoria di Jack, ma ogni chiamata aspetta 30-80 ms come un viaggio fino a
  Supabase (stessa attesa bloccante: il thread resta fermo come con il client vero);
- un'AI FINTA: nessuna chiamata a servizi veri, la risposta arriva a pezzi in 1-3 secondi.
Poi tante persone finte usano l'app insieme: aprono Jack (whoami, preferenze, elenco chat, novita'), scrivono un
messaggio ogni 10-30 secondi (risposta in diretta), ogni tanto riaprono una chat, e fanno quello che fa l'app aperta
(promemoria ogni 30 s, battito ogni 60 s).

Misura: richieste al secondo, tempi al 50° e 95° percentile (visti dalle persone e dal server), errori, memoria e CPU
del server, quanto resta fermo il ciclo principale, quante letture del database partono DENTRO il ciclo principale (lo
fermano per tutti) e dove aspettano i thread (campioni ogni 50 ms: dice dove si fa la fila).

Uso:  python tests/carico_utenti.py                       (50, 150 e 300 persone, 60 s ciascuno)
      python tests/carico_utenti.py --utenti 300 --durata 90 --cpu 1
      --cpu 1: il server usa un solo processore (piu' vicino a Render; il piano gratuito ne ha 0,1).
      --nuovi: account appena iscritti (al primo giro parte la prova di 7 giorni): misura un'ondata di iscrizioni.
      --radice CARTELLA: prova un'altra copia di Jack (per esempio quella di prima di una modifica) e confronta.
Prima di lanciarlo vuota le variabili del .env (vedi tests/LEGGIMI.md): il server finto parte con l'ambiente di chi lancia.
Non tocca mai il database vero ne' servizi AI veri: tutte le chiavi sono vuotate prima di importare Jack.
Non e' un test di esegui_tutti.py (non si chiama test_*): si lancia a mano prima e dopo una modifica.
"""
from __future__ import annotations

import argparse
import asyncio
import collections
import json
import os
import pathlib
import random
import subprocess
import sys
import tempfile
import threading
import time
import traceback

RADICE = pathlib.Path(__file__).resolve().parent.parent

# Le chiavi dei servizi veri: vuote anche se il .env del PC le ha (Jack le legge da li').
_CHIAVI_VUOTE = ("OPENROUTER_API_KEY", "GROQ_API_KEY", "CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID", "GOOGLE_API_KEY",
                 "ANTHROPIC_API_KEY", "NVIDIA_NIM_API_KEY", "POLLINATIONS_API_KEY", "BFL_API_KEY", "OPENAI_API_KEY", "RESEND_API_KEY", "STRIPE_SECRET_KEY",
                 "STRIPE_WEBHOOK_SECRET", "SUPABASE_URL", "SUPABASE_KEY", "BREVO_API_KEY", "BRAVE_API_KEY",
                 "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_ACCOUNT_ID", "SMTP_HOST", "JACK_PERSONALE", "MISTRAL_API_KEY",
                 "FIREBASE_SERVICE_ACCOUNT", "VAPID_PRIVATE_KEY_PEM", "VAPID_PUBLIC_KEY", "VAPID_CONTACT_EMAIL",
                 "JACK_TRASLOCO", "RENDER_EXTERNAL_URL", "AMMINISTRATORI", "ADMIN_USERS")

# Viaggi fino al database per ogni metodo dei backend (contati sulle .execute() dei _BackendSupabase): gli altri 1.
_VIAGGI = {"salva_messaggio": 2, "aggiorna_titolo_automatico": 2, "messaggi_recenti_utente": 2, "cerca_messaggi": 2,
           "elimina_progetto": 3}


# =====================================================================================================================
# Il server (processo a parte)
# =====================================================================================================================

def _memoria_mb() -> float:
    """Memoria residente del processo (MB), su Windows e su Linux, senza librerie in piu'."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class _Contatori(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
        c = _Contatori()
        c.cb = ctypes.sizeof(c)
        k32 = ctypes.windll.kernel32
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        k32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb)
        return c.WorkingSetSize / 1e6
    try:
        for riga in open("/proc/self/status", encoding="ascii"):
            if riga.startswith("VmRSS:"):
                return int(riga.split()[1]) / 1e3
    except OSError:
        pass
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e3


def _processori(maschera: int) -> None:
    """Su quali processori gira questo processo (bit 0 = il primo)."""
    try:
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.windll.kernel32.GetCurrentProcess(), maschera)
        else:
            os.sched_setaffinity(0, {i for i in range(os.cpu_count() or 1) if maschera >> i & 1})
    except Exception as exc:  # noqa: BLE001
        print(f"[carico] un solo processore non impostato: {exc!r}", flush=True)


def server(argomenti) -> None:
    os.environ.update({k: "" for k in _CHIAVI_VUOTE})
    os.environ.update(DATI_LOCALI="", SECRET_KEY="chiave-della-prova-di-carico", OPENROUTER_API_KEY="finta",
                      SITE_URL=f"http://127.0.0.1:{argomenti.porta}", PYTHONIOENCODING="utf-8")
    if argomenti.cpu:
        _processori(1)
    if sys.platform == "win32":  # orologio al millisecondo: se no ogni attesa breve dura almeno 15,6 ms
        import ctypes
        ctypes.windll.winmm.timeBeginPeriod(1)
    sys.path.insert(0, str(pathlib.Path(argomenti.radice).resolve() if argomenti.radice else RADICE))

    from app import persistenza_locale
    from app.cache_breve import Cache

    lat_min, lat_max = argomenti.lat
    accesa = [False]           # durante la preparazione (account) niente attese
    stato = {"viaggi": 0, "sul_ciclo": collections.Counter(), "lag": [], "inizio_cpu": time.process_time(),
             "inizio": time.monotonic(), "rotte": collections.defaultdict(list), "attese": collections.Counter()}
    principale = threading.main_thread()

    class _Lento:
        """Davanti a un archivio in memoria: ogni chiamata aspetta come un viaggio fino a Supabase."""

        def __init__(self, nome, backend):
            self._nome, self._backend = nome, backend

        def __getattr__(self, metodo):
            valore = getattr(self._backend, metodo)
            if not callable(valore) or metodo.startswith("__"):
                return valore

            def chiama(*a, **k):
                if accesa[0]:
                    viaggi = _VIAGGI.get(metodo, 1)
                    stato["viaggi"] += viaggi
                    if threading.current_thread() is principale:
                        # Una lettura del database DENTRO il ciclo principale: ferma tutte le richieste.
                        chi = [f"{pathlib.Path(f.filename).name}:{f.lineno} {f.name}" for f in traceback.extract_stack()[:-1]
                               if f"{os.sep}app{os.sep}" in f.filename and "cache_breve" not in f.filename][-6:]
                        stato["sul_ciclo"][f"{self._nome}.{metodo} <- " + " <- ".join(reversed(chi))] += 1
                    time.sleep(sum(random.uniform(lat_min, lat_max) for _ in range(viaggi)))
                return valore(*a, **k)
            return chiama

    # Come in produzione: utenti e preferenze hanno davanti la memoria di pochi secondi (stessi elenchi di
    # users._ottieni_backend e preferenze._ottieni_backend: se cambiano li', vanno cambiati anche qui).
    def collega(nome, backend, attributi, metodi_che_modificano=None):
        lento = _Lento(nome, backend)
        if nome == "utenti":
            return Cache(lento, {"ottieni_utente"},
                         scritture_per_chiave={"registra", "aggiorna", "elimina_utente", "imposta_email", "genera_reset",
                                               "imposta_password", "imposta_pin"},
                         passanti={"trova_per", "cerca", "conta", "trova_da_email", "verifica_password", "verifica_pin",
                                   "ha_pin"})
        if nome == "preferenze":
            return Cache(lento, {"leggi"}, scritture_per_chiave={"scrivi", "elimina"},
                         passanti={"con_attivo", "gratis_attivi"})
        return lento

    persistenza_locale.collega = collega

    import uvicorn
    from fastapi.responses import JSONResponse

    from app import ai_router, auth, main, preferenze, users

    # --- AI finta: la risposta arriva a pezzi in ai_min..ai_max secondi, senza rete --------------------------------
    ai_min, ai_max = argomenti.ai

    async def ai_finta(messages, model, tools):
        testo = "Ecco una risposta di prova di Jack, scritta a pezzi come quella vera. " * 4
        durata = random.uniform(ai_min, ai_max)
        sistema = str((messages[0].get("content") if messages else "") or "")[:400].lower()
        if "titolo" in sistema and not ai_router._EVENTI.get():
            await asyncio.sleep(durata / 3)
            return {"choices": [{"message": {"role": "assistant", "content": "Chat di prova"}}]}
        pezzi = 6
        for n in range(pezzi):
            await asyncio.sleep(durata / pezzi)
            if ai_router._EVENTI.get():
                ai_router._evento("testo", testo[n * len(testo) // pezzi:(n + 1) * len(testo) // pezzi])
        return {"choices": [{"message": {"role": "assistant", "content": testo}}],
                "usage": {"prompt_tokens": 1000, "completion_tokens": 80}}

    ai_router._chiama_modello = ai_finta

    # --- account e sessioni (senza attese: e' la preparazione) -----------------------------------------------------
    impronta = users._hash_password("password-di-prova")
    sessioni = {}
    for i in range(argomenti.utenti):
        nome = f"carico{i:04d}"
        users._registra(nome, f"{nome}@example.com", impronta, True)
        if not argomenti.nuovi:
            # Account che usano gia' Jack: la prova di 7 giorni l'hanno gia' avuta (e finita). Senza, ognuno al primo
            # giro la fa partire, come chi si e' appena iscritto (--nuovi: misura quel caso).
            adesso = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())
            preferenze.aggiorna_interni(nome, lambda d: d.__setitem__(
                "_prova", {"piano": "plus", "fino": adesso, "iniziata": adesso}))
        sessioni[nome] = auth.create_session_token(nome)
    pathlib.Path(argomenti.sessioni).write_text(json.dumps(sessioni), encoding="utf-8")

    # --- misure dal server ----------------------------------------------------------------------------------------
    async def stato_carico():
        lag = sorted(stato["lag"])
        n = len(lag)
        secondi = time.monotonic() - stato["inizio"]
        import concurrent.futures as cf
        esecutore = getattr(asyncio.get_running_loop(), "_default_executor", None)
        return JSONResponse({
            "memoria_mb": round(_memoria_mb(), 1), "thread": threading.active_count(),
            "cpu_secondi": round(time.process_time() - stato["inizio_cpu"], 2), "secondi": round(secondi, 1),
            "viaggi_db": stato["viaggi"],
            "lag_ms": {"p50": round(lag[n // 2] * 1000, 1) if n else 0, "p95": round(lag[int(n * .95)] * 1000, 1) if n else 0,
                       "max": round(lag[-1] * 1000, 1) if n else 0},
            "db_sul_ciclo": sum(stato["sul_ciclo"].values()),
            "db_sul_ciclo_dove": stato["sul_ciclo"].most_common(15),
            "thread_esecutore": getattr(esecutore, "_max_workers", None) if isinstance(esecutore, cf.ThreadPoolExecutor) else None,
            # Tempi visti DAL SERVER (dall'arrivo della richiesta all'ultimo byte): se sono molto piu' bassi di quelli
            # visti dalle persone, la fila e' prima del server (rete, chi misura), non dentro Jack.
            "attese": stato["attese"].most_common(12),
            "rotte": {k: {"n": len(v), "p50": round(sorted(v)[len(v) // 2], 3), "p95": round(sorted(v)[int(len(v) * .95)], 3)}
                      for k, v in sorted(stato["rotte"].items()) if v},
        })

    async def azzera_carico():
        stato.update(viaggi=0, lag=[], inizio_cpu=time.process_time(), inizio=time.monotonic())
        stato["rotte"].clear()
        stato["attese"].clear()
        stato["sul_ciclo"].clear()
        return JSONResponse({"ok": True})

    main.app.add_api_route("/_carico/stato", stato_carico, methods=["GET"])
    main.app.add_api_route("/_carico/azzera", azzera_carico, methods=["POST"])
    main.app.router.routes[:0] = main.app.router.routes[-2:]  # davanti a tutte (anche alle rotte «prendi tutto»)
    del main.app.router.routes[-2:]

    def guarda_thread():
        """Ogni 50 ms: dove sta ogni thread (la riga di Jack piu' interna e cosa sta facendo li'). Dice dove si fa la fila."""
        io = threading.get_ident()
        while True:
            time.sleep(0.05)
            for ident, frame in sys._current_frames().items():
                if ident == io:
                    continue
                cima = f"{pathlib.Path(frame.f_code.co_filename).name}:{frame.f_code.co_name}"
                f, jack = frame, ""
                while f is not None:
                    if f"{os.sep}app{os.sep}" in f.f_code.co_filename and "cache_breve" not in f.f_code.co_filename:
                        jack = f"{pathlib.Path(f.f_code.co_filename).name}:{f.f_lineno} {f.f_code.co_name}"
                        chi = f.f_locals.get("username") if f.f_code.co_name == "_serratura_di" else None
                        if chi is not None:  # di chi e' la serratura: un utente o una riga comune («_...»)?
                            g = f.f_back.f_back if f.f_back is not None else None
                            sopra = f"{pathlib.Path(g.f_code.co_filename).name}:{g.f_code.co_name}" if g is not None else "?"
                            jack += f" ({chi if str(chi).startswith('_') else 'utente'} da {sopra})"
                        break
                    f = f.f_back
                if jack:
                    stato["attese"][f"{jack} [{cima}]"] += 1

    threading.Thread(target=guarda_thread, daemon=True).start()

    async def misura_lag():
        """Quanto in ritardo si sveglia un compito che dorme 20 ms: e' il tempo in cui il ciclo era occupato."""
        while True:
            t = time.perf_counter()
            await asyncio.sleep(0.02)
            stato["lag"].append(max(0.0, time.perf_counter() - t - 0.02))

    @main.app.on_event("startup")
    async def _avvia_misure():
        accesa[0] = True
        asyncio.create_task(misura_lag())

    import re

    def _tipo(percorso: str) -> str:
        return re.sub(r"/[0-9a-f-]{16,}(?=/|$)", "/{id}", percorso)

    async def misura_rotte(scope, receive, send):
        """Davanti a tutto Jack: quanto ci mette il server a rispondere (fino all'ultimo pezzo)."""
        if scope["type"] != "http" or scope["path"].startswith("/_carico"):
            return await main.app(scope, receive, send)
        inizio = time.perf_counter()

        async def manda(messaggio):
            await send(messaggio)
            if messaggio["type"] == "http.response.body" and not messaggio.get("more_body"):
                stato["rotte"][f"{scope['method']} {_tipo(scope['path'])}"].append(time.perf_counter() - inizio)
        await main.app(scope, receive, manda)

    uvicorn.run(misura_rotte, host="127.0.0.1", port=argomenti.porta, log_level="warning", lifespan="on")


# =====================================================================================================================
# Le persone finte (processo che misura)
# =====================================================================================================================

class _Misure:
    def __init__(self):
        self.tempi: dict[str, list[float]] = collections.defaultdict(list)
        self.errori: collections.Counter = collections.Counter()
        self.esempi_errori: dict[str, str] = {}
        self.attivo = False

    def segna(self, tipo: str, secondi: float, errore: str = "") -> None:
        if not self.attivo:
            return
        if errore:
            self.errori[tipo] += 1
            self.esempi_errori.setdefault(tipo, errore[:200])
        else:
            self.tempi[tipo].append(secondi)


def _percentile(valori: list[float], p: float) -> float:
    if not valori:
        return 0.0
    v = sorted(valori)
    return v[min(len(v) - 1, int(len(v) * p))]


async def _persona(porta: int, cookie: str, fine: float, misure: _Misure, pausa: tuple[float, float]) -> None:
    import httpx

    # Ogni persona ha le sue connessioni (come un telefono, al massimo 6 come un browser): con un client solo per
    # tutti, httpx scorre tutte le connessioni a ogni richiesta e la fila nasceva in chi misura, non nel server.
    async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{porta}", limits=httpx.Limits(max_connections=6),
                                 timeout=httpx.Timeout(120, connect=30), verify=False, trust_env=False) as client:
        await _persona_con(client, cookie, fine, misure, pausa)


async def _persona_con(client, cookie: str, fine: float, misure: _Misure, pausa: tuple[float, float]) -> None:
    import httpx

    intestazioni = {"Cookie": f"jack_session={cookie}"}

    async def chiama(tipo: str, metodo: str, url: str, **opzioni):
        t = time.perf_counter()
        try:
            r = await client.request(metodo, url, headers=intestazioni, **opzioni)
            if r.status_code >= 400:
                misure.segna(tipo, 0, f"{r.status_code} {r.text[:120]}")
                return None
            misure.segna(tipo, time.perf_counter() - t)
            return r
        except (httpx.HTTPError, OSError) as exc:
            misure.segna(tipo, 0, repr(exc))
            return None

    async def scrivi(conv: str) -> str:
        """Un messaggio con risposta in diretta: si legge fino all'evento «fine»."""
        t = time.perf_counter()
        primo = None
        dati = {"message": f"Ciao Jack, prova {random.randint(1, 10**6)}", "stream": "1", "conversation_id": conv}
        try:
            async with client.stream("POST", "/api/chat", data=dati, headers=intestazioni) as r:
                if r.status_code >= 400:
                    misure.segna("chat", 0, f"{r.status_code} {(await r.aread())[:120]!r}")
                    return conv
                async for riga in r.aiter_lines():
                    if not riga.startswith("data: "):
                        continue
                    evento = json.loads(riga[6:])
                    if evento.get("t") == "testo" and primo is None:
                        primo = time.perf_counter() - t
                        misure.segna("chat_primo_pezzo", primo)
                    if evento.get("t") == "fine":
                        corpo = evento["d"].get("corpo") or {}
                        if evento["d"].get("status", 200) >= 400:
                            misure.segna("chat", 0, f"{evento['d'].get('status')} {str(corpo)[:120]}")
                            return conv
                        misure.segna("chat", time.perf_counter() - t)
                        return corpo.get("conversation_id") or conv
            misure.segna("chat", 0, "flusso finito senza «fine»")
        except (httpx.HTTPError, OSError, ValueError) as exc:
            misure.segna("chat", 0, repr(exc))
        return conv

    # Apertura dell'app (come chat-avvio.js: quasi tutto insieme).
    await asyncio.gather(chiama("apertura", "GET", "/api/whoami"), chiama("apertura", "GET", "/api/preferenze"),
                         chiama("elenco_chat", "GET", "/api/conversations"), chiama("apertura", "GET", "/api/novita"),
                         chiama("promemoria", "GET", "/api/promemoria/dovuti"))
    adesso = time.monotonic()
    prossimo = {"promemoria": adesso + random.uniform(0, 30), "battito": adesso + random.uniform(0, 60),
                "messaggio": adesso + random.uniform(0, pausa[1])}
    conv = ""
    while True:
        cosa, quando = min(prossimo.items(), key=lambda x: x[1])
        if quando >= fine:
            return
        await asyncio.sleep(max(0.0, quando - time.monotonic()))
        if cosa == "promemoria":
            await chiama("promemoria", "GET", "/api/promemoria/dovuti")
            prossimo[cosa] = time.monotonic() + 30
        elif cosa == "battito":
            await chiama("battito", "POST", "/api/presenza", json={"secondi": 60})
            prossimo[cosa] = time.monotonic() + 60
        else:
            conv = await scrivi(conv)
            if random.random() < 0.3:  # l'elenco delle chat si ricarica (titolo nuovo, altro dispositivo)
                await chiama("elenco_chat", "GET", "/api/conversations")
            if conv and random.random() < 0.2:  # la chat riaperta (da un altro dispositivo)
                await chiama("leggi_chat", "GET", f"/api/conversations/{conv}/messages")
            prossimo[cosa] = time.monotonic() + random.uniform(*pausa)


async def _carico(porta: int, sessioni: dict, durata: float, salita: float, pausa) -> dict:
    import httpx

    misure = _Misure()
    limiti = httpx.Limits(max_connections=5000, max_keepalive_connections=5000)
    async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{porta}", limits=limiti,
                                 timeout=httpx.Timeout(120, connect=30)) as client:
        inizio = time.monotonic()
        fine = inizio + salita + durata

        async def parti(i, cookie):
            await asyncio.sleep(salita * i / max(1, len(sessioni)))  # le persone arrivano un po' alla volta
            await _persona(porta, cookie, fine, misure, pausa)

        compiti = [asyncio.create_task(parti(i, c)) for i, c in enumerate(sessioni.values())]
        await asyncio.sleep(salita)
        await client.post("/_carico/azzera")
        misure.attivo = True
        t0, cpu0 = time.monotonic(), time.process_time()
        await asyncio.gather(*compiti)
        cpu_misura = time.process_time() - cpu0
        finestra = time.monotonic() - t0
        misure.attivo = False
        server_stato = (await client.get("/_carico/stato")).json()
    totale = sum(len(v) for v in misure.tempi.values())
    errori = sum(misure.errori.values())
    tipi = {}
    for tipo in sorted(set(misure.tempi) | set(misure.errori)):
        v = misure.tempi.get(tipo, [])
        tipi[tipo] = {"n": len(v), "errori": misure.errori.get(tipo, 0), "p50": round(_percentile(v, .5), 3),
                      "p95": round(_percentile(v, .95), 3), "max": round(max(v), 3) if v else 0}
    return {"finestra_s": round(finestra, 1), "cpu_di_chi_misura": round(cpu_misura / finestra, 2), "richieste_al_secondo": round(totale / finestra, 1),
            "messaggi_al_secondo": round(len(misure.tempi.get("chat", [])) / finestra, 2), "richieste": totale,
            "errori": errori, "esempi_errori": misure.esempi_errori, "tipi": tipi, "server": server_stato}


def _stampa(n: int, r: dict) -> None:
    s = r["server"]
    print(f"\n=== {n} persone insieme ({r['finestra_s']} s misurati; chi misura usa {r['cpu_di_chi_misura']:.0%} di un processore) ===")
    print(f"richieste/s {r['richieste_al_secondo']}  messaggi/s {r['messaggi_al_secondo']}  errori {r['errori']}"
          f"  memoria server {s['memoria_mb']} MB  thread {s['thread']} (esecutore: {s['thread_esecutore']})")
    print(f"CPU del server {s['cpu_secondi']} s in {s['secondi']} s  ->  {1000 * s['cpu_secondi'] / max(1, r['richieste']):.1f} ms"
          f" di CPU per richiesta; viaggi al database {s['viaggi_db']}")
    print(f"ciclo principale in ritardo: p50 {s['lag_ms']['p50']} ms, p95 {s['lag_ms']['p95']} ms, max {s['lag_ms']['max']} ms;"
          f" letture del database DENTRO il ciclo: {s['db_sul_ciclo']}")
    for dove, quante in s["db_sul_ciclo_dove"]:
        print(f"    {quante:5d}  {dove}")
    print("dove stanno i thread di Jack (campioni ogni 50 ms):")
    for dove, quante in s.get("attese", []):
        print(f"    {quante:6d}  {dove}")
    print("tempi visti dal server (p50/p95 s): " + ", ".join(f"{k} {v['p50']}/{v['p95']}" for k, v in s.get("rotte", {}).items()
                                                            if v["n"] >= 5))
    print(f"{'tipo':18s}{'n':>7s}{'errori':>8s}{'p50 s':>9s}{'p95 s':>9s}{'max s':>9s}")
    for tipo, t in r["tipi"].items():
        print(f"{tipo:18s}{t['n']:>7d}{t['errori']:>8d}{t['p50']:>9.3f}{t['p95']:>9.3f}{t['max']:>9.3f}")
    for tipo, esempio in r["esempi_errori"].items():
        print(f"    errore {tipo}: {esempio}")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--server", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--sessioni", default="", help=argparse.SUPPRESS)
    p.add_argument("--utenti", default="50,150,300", help="persone insieme, anche piu' valori: 50,150,300")
    p.add_argument("--durata", type=float, default=60, help="secondi misurati per ogni prova (dopo la salita)")
    p.add_argument("--salita", type=float, default=15, help="secondi in cui arrivano le persone")
    p.add_argument("--porta", type=int, default=8771)
    p.add_argument("--lat", default="0.03,0.08", help="attesa di ogni viaggio al database finto, min,max in secondi")
    p.add_argument("--ai", default="1,3", help="durata della risposta dell'AI finta, min,max in secondi")
    p.add_argument("--pausa", default="10,30", help="secondi tra un messaggio e il successivo, min,max")
    p.add_argument("--cpu", type=int, default=0, help="1 = il server usa un solo processore")
    p.add_argument("--nuovi", action="store_true", help="account appena nati (la prova di 7 giorni parte al primo giro)")
    p.add_argument("--json", default="", help="salva i risultati in questo file")
    p.add_argument("--radice", default="", help="un'altra copia di Jack da provare (per confrontare prima e dopo)")
    a = p.parse_args()
    a.lat = tuple(float(x) for x in a.lat.split(","))
    a.ai = tuple(float(x) for x in a.ai.split(","))
    if a.server:
        a.utenti = int(a.utenti)
        server(a)
        return 0

    import httpx

    if a.cpu and (os.cpu_count() or 1) > 1:
        _processori((1 << (os.cpu_count() or 1)) - 2)  # chi misura sta sugli altri processori, non su quello del server
    risultati = {}
    for n in [int(x) for x in a.utenti.split(",")]:
        file_sessioni = pathlib.Path(tempfile.gettempdir()) / f"jack_carico_{os.getpid()}_{n}.json"
        comando = [sys.executable, str(pathlib.Path(__file__).resolve()), "--server", "--utenti", str(n), "--porta", str(a.porta),
                   "--sessioni", str(file_sessioni), "--lat", ",".join(map(str, a.lat)), "--ai", ",".join(map(str, a.ai)),
                   "--cpu", str(a.cpu), "--radice", a.radice] + (["--nuovi"] if a.nuovi else [])
        ambiente = {**os.environ, **{k: "" for k in _CHIAVI_VUOTE}, "DATI_LOCALI": "", "PYTHONIOENCODING": "utf-8"}
        processo = subprocess.Popen(comando, cwd=RADICE, env=ambiente)
        try:
            for _ in range(600):
                time.sleep(0.2)
                if processo.poll() is not None:
                    raise SystemExit("il server di prova si e' fermato da solo")
                try:
                    if file_sessioni.exists() and httpx.get(f"http://127.0.0.1:{a.porta}/salute", timeout=2).status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
            sessioni = json.loads(file_sessioni.read_text(encoding="utf-8"))
            pausa = tuple(float(x) for x in a.pausa.split(","))
            risultati[n] = asyncio.run(_carico(a.porta, sessioni, a.durata, a.salita, pausa))
            _stampa(n, risultati[n])
        finally:
            processo.terminate()
            try:
                processo.wait(15)
            except subprocess.TimeoutExpired:
                processo.kill()
            file_sessioni.unlink(missing_ok=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(risultati, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
