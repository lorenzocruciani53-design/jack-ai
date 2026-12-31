"""Il risparmio dei token (26/12/2026): al modello a pagamento arriva la richiesta a dieta, o l'inizio uguale per tutti riletto dalla memoria del servizio.
Niente AI vere: si finge la risposta del servizio."""
import asyncio
import json
import os
import pathlib
import sys
import tempfile
import types

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
from esegui_tutti import CHIAVI_VUOTE  # noqa: E402

os.environ.update({k: "" for k in CHIAVI_VUOTE})
os.environ.update(SECRET_KEY="t", DATI_LOCALI="", JACK_DIETA="1", DATI_LOCALI_DIR=tempfile.mkdtemp())
from app import ai_router, config, crediti, dieta, provider_claude, users  # noqa: E402
import in_prova; in_prova.account_registrati()  # chi si registra qui ha ancora la prova di Plus in corso  # noqa: E402,E702

assert not config.SUPABASE_URL
config.ANTHROPIC_API_KEY = "finta"
ok = True


def chk(n, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


mandate, copione = [], []


async def flusso(anthropic, parametri, su_testo, veloce, piu_forte=False):
    mandate.append(parametri)
    passo = copione.pop(0) if copione else "Ecco la risposta."
    if isinstance(passo, tuple):
        pezzi, fine = [types.SimpleNamespace(type="tool_use", id=f"t{len(mandate)}", name=passo[0], input=passo[1])], "tool_use"
    else:
        pezzi, fine = [types.SimpleNamespace(type="text", text=passo)], "end_turn"
    a_blocchi = isinstance(parametri.get("system"), list)
    uso = types.SimpleNamespace(input_tokens=100, output_tokens=50, cache_read_input_tokens=9000 if a_blocchi else 0, cache_creation_input_tokens=0)
    return types.SimpleNamespace(stop_reason=fine, content=pezzi, usage=uso, model="finto")


provider_claude._flusso = flusso


async def nessuna(*a, **k):
    return ""

ai_router._una_riga = nessuna
users.registra("tina", "tina@esempio.it", "password-123", confermata=True)


def scrivi(testo, *passi):
    async def fai():
        mandate.clear()
        copione[:] = passi
        await crediti.inizia("tina")
        return await ai_router.chat_completion([], testo, username="tina")
    return asyncio.run(fai())


def freddo():
    provider_claude._IN_MEMORIA.clear()
    provider_claude._ARRIVI.clear()


def sistema(p):
    s = p.get("system") or ""
    return s if isinstance(s, str) else "".join(b["text"] for b in s)


def peso(p):
    return len(sistema(p)) + len(json.dumps(p.get("tools") or [], ensure_ascii=False))


INTERA = len(ai_router.SYSTEM_PROMPT) + len(json.dumps(provider_claude.strumenti(ai_router.TOOLS), ensure_ascii=False))

freddo()
scrivi("ciao!")
chk("un saluto a chi paga pesa meno di un quinto di prima", mandate and peso(mandate[0]) < INTERA / 5, mandate and (peso(mandate[0]), INTERA))
chk("  senza strumenti di giri ce n'è uno: niente da tenere in memoria", mandate and "cache_control" not in mandate[0])
chk("  le regole restano", "NON MENTIRE MAI" in sistema(mandate[0]) and "per l'utente tu sei solo Jack" in sistema(mandate[0]))
freddo()
scrivi("perché il cielo è blu?")
chk("una domanda: meno di metà", mandate and peso(mandate[0]) < INTERA / 2, mandate and (peso(mandate[0]), INTERA))

freddo()
scrivi("ricordami domani di chiamare Luca quando esce dal lavoro alle 5", ("calcola", {"espressione": "2+2"}), "Fatto.")
chk("lo stesso lavoro, giro dopo giro: strumenti e istruzioni uguali, se no si ripagano", len(mandate) >= 2 and mandate[0]["tools"] == mandate[1]["tools"]
    and mandate[0]["system"] == mandate[1]["system"] and mandate[0].get("cache_control"), len(mandate))
chk("  e lo strumento giusto c'è", "crea_promemoria" in [t["name"] for t in mandate[0]["tools"]])
freddo()
scrivi("spiegami la fotosintesi in modo semplice", ("altri_strumenti", {"nomi": ["naviga"]}), "Ecco.")
chk("chiede uno strumento che non aveva: al giro dopo c'è", len(mandate) >= 2 and "naviga" not in [t["name"] for t in mandate[0]["tools"]] and "naviga" in [t["name"] for t in mandate[1]["tools"]])

# Con tanti messaggi vicini conviene l'inizio intero, in memoria.
freddo()
for _ in range(provider_claude.DA_QUANTI):
    scrivi("perché il cielo è blu?")
s = mandate[0]["system"]
chk("dal quarto messaggio vicino: l'inizio uguale per tutti è un pezzo a parte, da tenere in memoria", isinstance(s, list) and s[0]["text"] == ai_router.SYSTEM_PROMPT
    and s[0].get("cache_control") and not any(b.get("cache_control") for b in s[1:]), str(s)[:200])
primi = mandate[0]["tools"]
scrivi("conviene un ETF o un fondo?")
chk("  una domanda diversa ha gli stessi strumenti e lo stesso inizio", isinstance(mandate[0]["system"], list) and mandate[0]["system"][0] == s[0] and mandate[0]["tools"] == primi)
chk("  quello che cambia resta a dieta", "COSA SAI FARE" not in mandate[0]["system"][1]["text"], mandate[0]["system"][1]["text"][:200])
provider_claude._IN_MEMORIA.update({k: v - 400 for k, v in provider_claude._IN_MEMORIA.items()})
for a in provider_claude._ARRIVI.values():
    vecchi = [x - 400 for x in a]
    a.clear()
    a.extend(vecchi)
scrivi("perché il cielo è blu?")
chk("  passati i cinque minuti si torna a dieta", isinstance(mandate[0]["system"], str))

# Se il modello a pagamento non risponde, alle AI gratuite va la richiesta a dieta.
arrivate = []


async def muto(*a, **k):
    raise provider_claude.ClaudeNonDisponibile("finta")


async def prima_fila(messages, model, tools, evita=""):
    arrivate.append((messages, tools))
    return {"choices": [{"message": {"role": "assistant", "content": "Ciao!"}}]}

freddo()
provider_claude._flusso, ai_router._prima_fila = muto, prima_fila
scrivi("perché il cielo è blu?")
chk("non risponde: alle gratuite arriva la richiesta a dieta", arrivate and len(arrivate[0][1] or []) < 12 and len(arrivate[0][0][0]["content"]) < 10_000,
    arrivate and (len(arrivate[0][1] or []), len(arrivate[0][0][0]["content"])))

# Com'e' fatta l'app: solo se la nomina.
TUTTO = ai_router.SYSTEM_PROMPT + "\n\n" + "\n\n".join(p for p, *_ in ai_router._novita_divise())
nomi = {t["function"]["name"] for t in ai_router.TOOLS}


def resta(testo):
    return dieta.istruzioni(TUTTO, testo, nomi, nomi)


chk("un messaggio per Marco: niente listino né impostazioni", not any(x in resta("scrivi un messaggio per dire a Marco che domani arrivo tardi") for x in ("PIANI E JACK CODE", "IMPOSTAZIONI RINNOVATE")))
for q in ("quanto costa il piano Plus?", "come cambio la password?", "posso usarlo dal telefono?", "come cancello il mio profilo?"):
    chk(f"  ma «{q}» le ha", "PIANI E JACK CODE" in resta(q))
titoli = [p.strip() for p, *_ in ai_router._novita_divise()]
chk("ogni titolo tolto esiste ancora nelle novità", all(any(t.startswith(x) for t in titoli) for x in dieta._COM_E_FATTA), [x for x in dieta._COM_E_FATTA if not any(t.startswith(x) for t in titoli)])
chk("le istruzioni per lavorare in Jack Code non si toccano mai", not any(p.strip().startswith(dieta._COM_E_FATTA) for p in ai_router.PROMPT_CODICE.split("\n\n")) and "JACK CODE: MODALITA'" in resta("sistema il bottone"))
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
