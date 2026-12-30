"""I piani dal 27/12/2026: quale modello risponde a chi, le ore diverse per piano, e il tetto di spesa che cresce con chi paga."""
import os
os.environ.update(OPENROUTER_API_KEY="", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", SECRET_KEY="t", JACK_PERSONALE="", ANTHROPIC_API_KEY="finta", CLAUDE_TETTO_MESE="15",
                  CLAUDE_TETTO_PROVE="", BREVO_API_KEY="", RESEND_API_KEY="")
import asyncio, pathlib, sys
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app import abbonati, ai_router, config, crediti, piani, preferenze, provider_claude as pc, ragionamento, team, users
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702
assert not config.SUPABASE_URL
config.ANTHROPIC_API_KEY = "finta"
ok = True


def ver(c, m, extra=""):
    global ok
    ok &= bool(c)
    print("OK  " if c else "FAIL", m, "" if c else extra)


# ================================================================ che modello risponde
HAIKU, SONNET, OPUS, FABLE = "claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6", "claude-fable-5-2"
richieste = []


async def flusso(anthropic, parametri, su_testo, veloce, piu_forte=False):
    richieste.append(parametri)
    return SimpleNamespace(usage=SimpleNamespace(input_tokens=1000, output_tokens=100, cache_read_input_tokens=0, cache_creation_input_tokens=0),
                           stop_reason="end_turn", content=[SimpleNamespace(type="text", text="ecco")], model=parametri["model"])


vero_flusso, pc._flusso = pc._flusso, flusso
VOTI = {"normale": (1, 1), "impegnativa": (2, 3), "difficile": (3, 4), "durissima": (3, 6)}


def risponde(chi, domanda):
    """Il modello che riceve una domanda di chi sta scrivendo, passando dalla strada vera."""
    async def giro():
        crediti._UTENTE.set({"username": "x", "claude": True, "tipo": "chat", "disponibili": 9000, "in_fondo": 9000, "forti": [0, 0], "interno": False, **chi})
        voto = ragionamento.Valutazione("ragionamento", *VOTI[domanda][:1], [], VOTI[domanda][1])
        ai_router._PER_CHI_PAGA.set(ai_router._forza(voto, voto.profonda))
        ai_router._PENSIERO.set("medio")
        richieste.clear()
        await ai_router._chiama_libero([{"role": "user", "content": "prova"}], ai_router.MODELLO_CLAUDE if voto.profonda else ai_router.MODELLO_CLAUDE_VELOCE, None)
        return richieste[0]["model"]
    vero, crediti.addebita_dollari = crediti.addebita_dollari, niente
    try:
        return asyncio.run(giro())
    finally:
        crediti.addebita_dollari = vero


async def niente(*a, **k):
    return None


META = crediti.CREDITI["max"]["settimana"] // 2
for nome, chi, attesi in (
        ("Plus", {"piano": "plus"}, (HAIKU, SONNET, OPUS, FABLE)),
        ("Plus dopo le due della settimana", {"piano": "plus", "forti": [2, 400]}, (HAIKU, SONNET, OPUS, OPUS)),
        ("Pro", {"piano": "pro"}, (SONNET, OPUS, OPUS, FABLE)),
        ("Max", {"piano": "max"}, (SONNET, OPUS, FABLE, FABLE)),
        ("Max oltre meta' settimana", {"piano": "max", "forti": [90, META]}, (SONNET, OPUS, OPUS, OPUS)),
        ("chi non ha limiti", {"senza_limiti": True}, (SONNET, OPUS, FABLE, FABLE)),
        ("la prova di Plus", {"piano": "plus", "non_pagante": True}, (HAIKU, SONNET, OPUS, OPUS)),
        ("un Max regalato", {"piano": "max", "non_pagante": True}, (HAIKU, SONNET, OPUS, OPUS)),
        ("chi ha Jack dal Team", {"piano": "plus_team", "team": "t", "team_rimasti": 5000}, (HAIKU, SONNET, OPUS, OPUS)),
        ("chi paga il Team", {"piano": "plus_team", "team": "t", "team_rimasti": 5000, "paga_team": True}, (HAIKU, SONNET, OPUS, FABLE)),
        ("chi paga il Team, dopo le due della settimana", {"piano": "plus_team", "team": "t", "team_rimasti": 5000, "paga_team": True, "forti": [2, 400]}, (HAIKU, SONNET, OPUS, OPUS)),
        ("chi paga un Team in prova", {"piano": "plus_team", "team": "t", "team_rimasti": 2000, "paga_team": True, "non_pagante": True}, (HAIKU, SONNET, OPUS, OPUS)),
        ("il posto potenziato", {"piano": "plus_potenziato", "forti": [9, 900]}, (SONNET, OPUS, OPUS, FABLE)),
        ("una mano della squadra di un posto potenziato", {"piano": "plus_potenziato", "tipo": "squadra"}, (HAIKU, OPUS, OPUS, FABLE)),
        ("una mano della squadra", {"piano": "max", "tipo": "squadra"}, (HAIKU, OPUS, FABLE, FABLE))):
    avuti = tuple(risponde(chi, d) for d in VOTI)
    ver(avuti == attesi, f"{nome}: il modello giusto per ogni domanda", avuti)
risponde({"piano": "pro"}, "normale")
p = richieste[0]
ver(p["output_config"] == {"effort": "medium"} and p["thinking"]["type"] == "adaptive" and p["fallbacks"] == "default" and any("server-side-fallback" in b for b in p["betas"])
    and "temperature" not in p and "tool_choice" not in p, "a quello di mezzo arriva solo quello che accetta", p)
ver(risponde({"piano": "pro", "disponibili": 5, "in_fondo": 5}, "normale") == HAIKU, "se l'uso rimasto non basta per quello di mezzo, risponde il veloce")

uso = SimpleNamespace(input_tokens=1_000_000, output_tokens=100_000, cache_read_input_tokens=1_000_000, cache_creation_input_tokens=1_000_000)
crediti._UTENTE.set(None)
ver(abs(pc._conta(uso, True, medio=True) - (2 + 1 + 0.10 + 2.50)) < 1e-9, "quello di mezzo costa il suo listino, anche nei messaggi normali")
ver(ragionamento.valuta("ciao").durissima is False, "un saluto non e' una domanda durissima")

# ================================================================ le due risposte di Plus e la meta' di Max
LUNEDI = datetime(2030, 3, 11, 9, 0, tzinfo=piani._fuso()).timestamp()
ORA = [LUNEDI]
crediti._ora = lambda: ORA[0]
fine = (datetime.now(timezone.utc) + timedelta(days=20)).isoformat()


def abbonato(nome, piano, **altro):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)
    preferenze.aggiorna_interni(nome, lambda d: d.update(_prova={"piano": "plus", "fino": "2020-01-01T00:00:00+00:00"},
                                                       _abbonamento={"id": "sub_" + nome, "piano": piano, "stato": "active", "fine": fine, **altro}))


async def una_forte(nome, passi=3):
    await crediti.inizia(nome)
    if not crediti.puo_il_piu_forte():
        return False
    for _ in range(passi):
        await crediti.addebita_dollari(0.02, piu_forte=True)
    return crediti.puo_il_piu_forte()   # la risposta gia' cominciata va avanti con lui


abbonato("pia", "plus")
ver([asyncio.run(una_forte("pia")) for _ in range(3)] == [True, True, False], "Plus: due risposte a settimana col piu' forte, coi loro passi, la terza no",
    preferenze.interni("pia")["_crediti"].get("forti"))
ORA[0] += 7 * 86400
ver(asyncio.run(una_forte("pia")), "la settimana dopo ricominciano")
ORA[0] = LUNEDI

# ================================================================ le ore: 6 con Plus, 4 con Pro, nessuna con Max
abbonato("ugo", "pro"); abbonato("mia", "max")


def usa(nome, quanti):
    crediti.paga_foto(nome, quanti)
    return crediti.fermo(nome)


ver(usa("ugo", 1700) == ("ore", LUNEDI + 4 * 3600), "Pro: finite le ore riparte dopo quattro", crediti.fermo("ugo"))
ORA[0] += 4 * 3600
ver(crediti.fermo("ugo") is None and crediti.stato("ugo")["batteria_rimasti"] == 1700, "e dopo quattro ore si scrive di nuovo")
ORA[0] = LUNEDI
ver(usa("mia", 16_000) is None and crediti.stato("mia")["conta_ore"] is False and crediti.stato("mia")["conta_settimana"], "Max: quasi tutta la settimana in una volta, nessuno stop", crediti.fermo("mia"))
crediti.prenota_messaggio("mia")
ver(not [a for a in crediti.avvisi("mia") if "queste ore" in a["testo"]], "Max: niente avvisi sulle ore")
quale = usa("mia", 999)
ver(quale and quale[0] == "settimana", "Max: finita la settimana ci si ferma", quale)
ORA[0] = crediti._lunedi_prossimo().timestamp() - 60
preferenze.aggiorna_interni("mia", lambda d: d["_crediti"].update(settimana_usati=0, batteria_usata=0, batteria_fine=0))
usa("mia", 17_000)
ORA[0] += 120
ver(crediti.fermo("mia") is None, "Max: chi finisce la settimana la domenica sera il lunedi' scrive subito", crediti.fermo("mia"))
ORA[0] = LUNEDI
abbonato("leo", "plus"); usa("leo", 360)
preferenze.aggiorna_interni("leo", lambda d: d["_abbonamento"].update(piano="pro"))
ver(crediti.fermo("leo") is None and crediti.stato("leo")["batteria_piena_ts"] <= LUNEDI + 4 * 3600, "da Plus a Pro: valgono subito le quattro ore", crediti.stato("leo")["batteria_piena_ts"] - LUNEDI)
s = crediti._stato({}, "max"); s["settimana_usati"] = 17_000 + 509
ver(crediti._puo_finire(s, "max"), "Max: la risposta gia' cominciata finisce")
s["settimana_usati"] += 1
ver(not crediti._puo_finire(s, "max") and crediti.MARGINE * 3400 == 510, "ma oltre il limite il margine resta piccolo")

# ================================================================ il tetto di spesa
crediti._ora = lambda: datetime.now(timezone.utc).timestamp()
ver([abbonati.settimane_del_mese(datetime(*g)) for g in ((2027, 2, 10), (2026, 12, 27), (2027, 5, 3))] == [4, 5, 6], "le settimane che toccano un mese")
n = abbonati.settimane_del_mese()
atteso = (1800 + 8500 + 17_000 + 8500) * n / 1000   # pia, ugo, mia e leo (passato a Pro)
ver(abbonati.costo_massimo_del_mese() == atteso, "il tetto copre tutto l'uso di chi paga", (abbonati.costo_massimo_del_mese(), atteso))
users.registra("prova", "prova@esempio.it", "password-123", confermata=True); piani.piano_di("prova")
abbonato("ieri", "plus", stato="canceled", fine=(datetime.now(timezone.utc) - timedelta(days=60)).isoformat())
ver(abbonati.costo_massimo_del_mese() == atteso, "prove e abbonamenti finiti da tempo non lo alzano")
pc._coperti["letti"] = pc._letta[0] = float("-inf")
ver(pc.spesa()["tetto"] == 15 + atteso, "tetto del mese: la base piu' gli abbonati", pc.spesa())
preferenze.aggiorna_interni("mia", lambda d: d.pop("_abbonamento"))
pc._coperti["letti"] = pc._letta[0] = float("-inf")
ver(pc.spesa()["tetto"] == 15 + atteso, "chi se ne va a meta' mese non toglie agli altri", pc.spesa())
vere = preferenze.abbonamenti


def rotto():
    raise RuntimeError("database giu'")


preferenze.abbonamenti = rotto
pc._coperti["letti"] = pc._letta[0] = float("-inf")
ver(pc.spesa()["tetto"] == 15 + atteso, "database giu': vale l'ultimo conto")
preferenze.abbonamenti = vere
crediti._UTENTE.set(None)
users.registra("capo", "capo@esempio.it", "password-123", confermata=True)
t = team.crea("capo", "Verdolini", "azienda", "bar")
prima = abbonati.costo_massimo_del_mese()
team.cambia(t["id"], lambda x: x.update(abbonamento={"id": "sub_t", "stato": "active", "persone": 5, "periodo": "mese", "fine": fine}, prova_fino="2000-01-01T00:00:00+00:00"))
ver(round(abbonati.costo_massimo_del_mese() - prima, 2) == 5000 * n / 1000, "un Team che paga: la sua scorta", (prima, abbonati.costo_massimo_del_mese()))

# La lettura vera degli abbonati: a blocchi, solo quel pezzo della riga.
chiesto = []


class Tabella:
    def __getattr__(self, nome):
        def passo(*a, **k):
            chiesto.append((nome, a))
            if nome == "execute":
                da, fino = [x[1] for x in chiesto if x[0] == "range"][-1]
                return SimpleNamespace(data=[{"username": f"u{i}", "ab": {"piano": "plus"}} for i in range(2500)][da:fino + 1])
            return self
        return passo

    @property
    def not_(self):
        return self


ver(len(preferenze._BackendSupabase(Tabella()).abbonamenti()) == 2500 and ("is_", ("dati->_abbonamento", "null")) in chiesto, "piu' di mille abbonati: si leggono tutti")
from supabase import create_client
domanda = create_client("https://esempio.supabase.co", "eyJhbGciOiJIUzI1NiJ9.eyJyb2xlIjoiYW5vbiJ9.x").table("preferenze_utente").select("username, ab:dati->_abbonamento").not_.is_("dati->_abbonamento", "null").order("username").range(0, 999)
indirizzo = str(getattr(domanda, "params", "") or domanda.request.params)
ver("not.is.null" in indirizzo and "_abbonamento" in indirizzo, "e la libreria vera la scrive cosi'", indirizzo)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
