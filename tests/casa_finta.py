"""Una casa finta per le prove dei file (25/12/2026): cartelle vere in un posto temporaneo, il computer e' file_pc.py vero, e davanti c'e' _esegui_sistema vero. Niente AI, niente rete, niente
Cestino vero. Va importata per prima: le chiavi si vuotano prima di importare app."""
import json
import os
import pathlib
import sys
import tempfile
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update({r.split("=", 1)[0].strip(): "" for r in (RADICE / ".env.example").read_text("utf-8").splitlines()
                   if "=" in r and not r.lstrip().startswith("#") and r.split("=", 1)[0].strip().endswith(("KEY", "TOKEN", "SECRET", "URL", "ID", "ACCOUNT", "PASSWORD", "PEM"))})
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_API_KEY="", ANTHROPIC_API_KEY="", R2_ACCOUNT_ID="", JACK_PC_DATI=tempfile.mkdtemp(prefix="jack_casa_"), JACK_SENZA_CORNICE="1", SECRET_KEY="prova")

import asyncio  # noqa: E402

from app import ai_router as R, cestino, collegamento_pc, controllo_finale, estranei, file_pc as F, fine_lavoro, pc_strumenti, ragionamento  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:1800]}", flush=True)


BASE = pathlib.Path(tempfile.mkdtemp(prefix="jack_casa_")).resolve()   # su GitHub il percorso arriva scritto corto (RUNNER~1)
CASA = BASE / "Marta"
SC, DOC, DOWN = CASA / "Desktop", CASA / "Documenti", CASA / "Download"
for x in (SC, DOC, DOWN):
    x.mkdir(parents=True)
F.Path.home = staticmethod(lambda: CASA)
pc_strumenti.Path.home = F.Path.home
_vere = pc_strumenti._di_sistema
pc_strumenti._di_sistema = lambda p: p != BASE and BASE not in p.parents and _vere(p)
F._VERE.update(desktop=SC, download=DOWN, documenti=DOC)
cestino.WINDOWS, cestino.SU_MAC, cestino._CESTINI = False, False, []
F._nel_cestino = lambda p: p.unlink()   # mai nel Cestino vero

DOMANDE, CHIESTE, RISPOSTA = [], [], [""]   # quello che si e' chiesto all'utente, quello che e' arrivato al computer, che cosa risponde l'utente ("" = si')


async def _chiedi(utente, pc, azione, a=None, attesa=0, **_):
    CHIESTE.append(dict(a or {}))
    if azione.startswith(("browser_", "schermo_")) or azione in ("comando_pc", "sveglia"):   # questa casa e' fatta di file: mai un browser, un programma o un comando veri sul computer di chi prova (31/12/2026: si era aperto Chrome)
        return {"ok": False, "errore": "in questa prova non ci sono browser ne' programmi"}
    return pc_strumenti.esegui(azione, dict(a or {}))


async def _si(stato, *a, **k):
    DOMANDE.append(a)
    return RISPOSTA[0]


async def _niente(*a, **k):
    return None

collegamento_pc.chiedi, R._autorizza, R._conferma_messaggio, R._al_via, collegamento_pc.consenti = _chiedi, _si, _si, _niente, _niente


def stato(chiesto, prima=(), **altro):
    """Come lo prepara l'app per una richiesta in Jack Code, col computer acceso. prima: i messaggi di prima della chat."""
    s = {"username": "marta", "conv_id": "c1", "chi": None, "modo": "auto", "messages": [*prima, {"role": "user", "content": chiesto}], "media": [], "passi": [], "prefs": {}, "chiesto": chiesto, "user_message": chiesto,
         "sul_pc": True, "quaderno": ragionamento.Quaderno(chiesto), "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": pc_strumenti.VERSIONE, "sistema": "Windows"}],
         "luogo_pc": {"pc": "pc1", "tipo": "sessione"}, "progetto_codice": None, "chieste": frozenset(), "chieste_pc": frozenset({"file"}), "nomi_attivi": "pc_file_leggi pc_file_cambia pc_foglio crea_file", "ricevute": [],
         "comincia": time.time(), "detti_prima": [(m["role"], str(m["content"])) for m in prima], **altro}
    return s


def usa(s, nome="pc_file_cambia", **a):
    """Uno strumento, e quello che poi l'app segna da se' (il giro di _prosegui)."""
    esito = asyncio.run(R._esegui_sistema(s, nome, a))
    esito = estranei.arriva(s, nome, esito) if nome == "pc_file_leggi" else esito
    fine_lavoro.letto(s, esito)
    controllo_finale.segna(s, nome, a, esito)
    return esito


def leggi(s, **a):
    return usa(s, "pc_file_leggi", **a)


RIGA = [None]


def pulita():
    """Una casa vuota, e niente di fatto prima."""
    for d in (SC, DOC, DOWN):
        for p in sorted(d.rglob("*"), reverse=True):
            p.unlink() if p.is_file() else p.rmdir()
    F._FATTI.clear()
    DOMANDE.clear(), CHIESTE.clear()
    RISPOSTA[0] = ""


def jack(testo, *mosse, prima=(), cartella="C:\\x", modo="auto"):
    """Una richiesta intera su questa casa (cartella: quella aperta in Jack Code). mosse: una stringa e' la risposta, una lista sono le chiamate di un giro. Finite quelle, l'AI ripete l'ultima risposta. Ritorna (la risposta, quello che ha visto l'AI ogni volta)."""
    coda, volte, ultima = list(mosse), [], ["Fatto, è tutto a posto."]
    R._pc_dell_utente = lambda u: [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": pc_strumenti.VERSIONE, "sistema": "Windows"}]

    async def modello(messages, model, tools=None, **k):
        volte.append([dict(m) for m in messages])
        m = coda.pop(0) if coda else ultima[0]
        if isinstance(m, str):
            ultima[0] = m
            return {"choices": [{"message": {"role": "assistant", "content": m}}]}
        return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": f"t{len(volte)}{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(m)]}}]}

    async def consenso(*_a, **_k):
        return True

    async def riga(*a, **k):
        if RIGA[0] and (detto := RIGA[0](*a, **k)) is not None:   # una prova che risponde lei alle domande a parte
            return detto
        return json.dumps({"pezzi": [], "manca": ""})
    R._chiama_con_riserve, collegamento_pc.chiedi_consenso, R._una_riga = modello, consenso, riga
    DOMANDE.clear()

    async def tutto():
        R._EVENTI.set(lambda tipo, dato="": None)
        return await R.chat_completion(list(prima), testo, username="marta", conv_id_corrente="c1", progetto_codice="pr", modo_code=modo, luogo_pc={"pc": "pc1", "pc_nome": "PC1", "cartella": cartella, "tipo": "sessione"})
    return asyncio.run(tutto()), volte


def fine():
    print(f"\n{sum(esiti)}/{len(esiti)} prove passate")
    raise SystemExit(0 if all(esiti) else 1)
