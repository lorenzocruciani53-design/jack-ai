"""Il Gratis a gradini (app/gratis.py, 31/12/2026): un massimo al mese per tutti insieme, 75 messaggi a settimana e 25 ogni 6 ore,
un sito a settimana, gli extra solo coi soldi avanzati dalla settimana prima. Spento finche' non c'e' il massimo e la chiave."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="", SECRET_KEY="k",
                             OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", MISTRAL_API_KEY="", NVIDIA_NIM_API_KEY="",
                             CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="", JACK_PERSONALE="", ANTHROPIC_API_KEY="",
                             AMMINISTRATORI="capo", PIANI_ASSEGNATI="paga:plus", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", R2_ACCESS_KEY_ID="",
                             GRATIS_TETTO_MESE="")
import asyncio, pathlib, sys, time, types, warnings
from datetime import datetime
from zoneinfo import ZoneInfo
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from app import ai_router, assistenza, config, credito, crediti, gestione, gratis, opere, piani, preferenze, provider_claude, rotte_legale, users

falliti = 0


def ver(cond, nome, extra=""):
    global falliti
    falliti += not cond
    print(("OK   " if cond else "FAIL ") + nome + (f"  {extra}" if not cond else ""))


ORA = [0.0]
crediti._ora = lambda: ORA[0]


def il(g, m, a, h=9, mi=0):
    ORA[0] = datetime(a, m, g, h, mi, tzinfo=ZoneInfo("Europe/Rome")).timestamp()


def fermo_salvataggio():
    for _ in range(200):
        if not gratis._salva_in_corso[0]:
            return
        time.sleep(0.01)


def spesa(d, extra=False):
    gratis.segna(d, extra)
    fermo_salvataggio()


def scrivi(nome, n=1):
    """n messaggi: quanti ne passano prima che Jack si fermi, e perche'."""
    for k in range(n):
        try:
            crediti.prenota_messaggio(nome)
        except crediti.Esauriti as e:
            return k, e.quale
    return n, ""


for n in ("anna", "bruno", "carla", "dino", "elsa", "paga", "capo"):
    users.registra(n, f"{n}@prova.it", "segreta123", confermata=True)

il(4, 1, 2027)   # lunedi'
# ---- spento: tutto come prima
ver(not gratis.acceso() and crediti._piano("anna") == "gratis" and crediti.stato("anna")["regola"]["giorno"] == 50, "spento, Gratis resta quello di sempre")
gratis.imposta_tetto(50)
ver(not gratis.acceso() and crediti._piano("anna") == "gratis", "col massimo ma senza la chiave a pagamento, anche")
config.ANTHROPIC_API_KEY = "finta"
ver(gratis.acceso() and crediti._piano("anna") == "gratis_gradini", "con tutti e due si accende")
ver(piani.piano_di("anna") == "gratis" and not piani.ammette("anna", "jack_code"), "per la persona resta Gratis, senza Jack Code")
ver(crediti._piano("paga") == "plus", "chi ha un piano non cambia")

# ---- i limiti: 25 ogni sei ore, 75 a settimana, e il primo giorno nessun extra
ver(scrivi("anna", 30) == (25, "ore"), "25 messaggi, poi si ferma per le ore")
s = crediti.stato("anna")
ver(s["conta_ore"] and s["conta_settimana"] and "giorno_rimasti" not in s and s["fermo"]["quale"] == "ore", "la pagina mostra ore e settimana, non il giorno", s)
il(4, 1, 2027, 15, 1); ver(scrivi("anna", 30) == (25, "ore"), "dopo sei ore altri 25")
il(5, 1, 2027, 9); ver(scrivi("anna", 30)[0] == 25 and crediti.fermo("anna")[0] == "settimana", "a 75 la settimana e' finita", crediti.fermo("anna"))
ver(gratis.barattolo() <= 0 and not gratis.extra_aperti(), "la prima settimana il barattolo e' vuoto")
ver(scrivi("bruno", 3)[0] == 3, "e chi ha scritto poco ha ancora tutti i suoi")
il(11, 1, 2027, 9); ver(scrivi("anna", 30)[0] == 25, "lunedi' riparte da zero")

# ---- il barattolo: la settimana scorsa (accesa, 50 al mese = 11,54 a settimana) nessuno ha speso niente
ver(abs(gratis.barattolo() - 50 * 12 / 52 * (7 - 9 / 24) / 7) < 0.01, "gli avanzi della settimana scorsa", gratis.barattolo())
il(12, 1, 2027, 9); scrivi("anna", 25); il(13, 1, 2027, 9); scrivi("anna", 25)
il(13, 1, 2027, 16)
ver(crediti.fermo("anna") is None and scrivi("anna", 30) == (25, "ore"), "finiti i 75 continua con gli extra, sempre 25 ogni sei ore")
ver(0 < crediti.stato("anna")["settimana_rimasti"] <= 50 and crediti.stato("anna")["regola"]["settimana"] == 150, "e la barra si misura su 150")
chi = crediti._chi("anna")
ver(chi["in_extra"] and chi["piano"] == "gratis" and chi["claude"] and not chi["non_pagante"], "quello che spende adesso e' extra", chi)
spesa(12, extra=True)
ver(not gratis.extra_aperti() and crediti.fermo("anna")[0] == "settimana", "barattolo vuoto: si ferma")
ver(scrivi("bruno", 5)[0] == 5 and crediti._chi("bruno")["claude"], "e a chi non ha finito i suoi non cambia niente")
il(18, 1, 2027, 9)
ver(crediti._stato(preferenze.interni("anna"), "gratis_gradini")["settimana_usati"] == 0, "gli extra non si scontano la settimana dopo")
ver(gratis.barattolo() == 0 or gratis.barattolo() < 0.01, "speso tutto, questa settimana niente avanzi", gratis.barattolo())

# ---- quando i soldi calano: prima via gli extra, poi i siti, poi la base
il(20, 1, 2027)
def restano(x):
    spesa(gratis.resta() - x)
gratis._letto["dati"] = {**gratis._dati(), "_settimane": {}}   # barattolo pieno, per guardare solo il mese
rif = gratis._per_arrivare_in_fondo()
def livelli():
    d = gratis._dati(); gratis._letto["dati"] = {**d, "_settimane": {}}
    return gratis.extra_aperti(), gratis.siti_aperti(), gratis.base_aperta()
restano(rif * 0.8); ver(livelli() == (True, True, True), "a ritmo giusto e' tutto aperto", livelli())
restano(rif * 0.5); ver(livelli() == (False, True, True), "poi si chiudono gli extra", livelli())
restano(rif * 0.2); ver(livelli() == (False, False, True), "poi i siti", livelli())
restano(-0.01); ver(livelli() == (False, False, False), "e in fondo la base", livelli())
ver(gratis.acceso() and crediti._piano("carla") == "gratis_gradini" and scrivi("carla", 2)[0] == 2, "finiti i soldi i limiti restano quelli")

async def acceso_per(nome):
    await crediti.inizia(nome)
    return provider_claude.disponibile()
ver(not asyncio.run(acceso_per("carla")), "ma rispondono le AI gratuite")
ver(asyncio.run(acceso_per("paga")), "e chi paga non se ne accorge")
il(1, 2, 2027)
ver(gratis.base_aperta() and abs(gratis.resta() - 50) < 0.01, "il mese dopo riparte da capo", gratis.resta())

# ---- chi risponde, e dove finisce la spesa
async def una(nome, **k):
    await crediti.inizia(nome)
    visti = []

    async def flusso(anthropic, parametri, su_testo, veloce, piu_forte=False):
        visti.append((parametri["model"], veloce))
        return types.SimpleNamespace(usage=types.SimpleNamespace(input_tokens=30000, output_tokens=2000, cache_read_input_tokens=0, cache_creation_input_tokens=0),
                                     content=[types.SimpleNamespace(type="text", text="ciao")], stop_reason="end_turn", model="x", id="1")
    vero, provider_claude._flusso = provider_claude._flusso, flusso
    try:
        await provider_claude.chiama([{"role": "user", "content": "ciao"}], None, **k)
    finally:
        provider_claude._flusso = vero
    return visti[0]
prima, paganti = gratis.stato()["speso"], provider_claude.spesa()["dollari"]
g0 = gratis._speso("_mesi", crediti._mese())[0]
scrivi("dino")
modello = asyncio.run(una("dino", piu_forte=True))
fermo_salvataggio()
costo = 30000 * 0.10 / 1e6 + 2000 * 0.50 / 1e6
ver(modello == (provider_claude.MODELLO_VELOCE, True), "a Gratis risponde sempre il modello che costa meno, chiunque lo chieda", modello)
ver(abs(gratis._speso("_mesi", crediti._mese())[0] - g0 - costo) < 1e-6, "la spesa finisce nel suo massimo", gratis._speso("_mesi", crediti._mese()))
ver(provider_claude.spesa()["dollari"] == paganti, "e non in quello di chi paga")
usati = crediti._stato(preferenze.interni("dino"), "gratis_gradini")["settimana_usati"]
ver(usati == 4, "un messaggio lungo consuma quello che costa (4 invece di 1)", usati)
ver(asyncio.run(una("paga", veloce=True))[1] and provider_claude.spesa()["dollari"] > paganti, "chi paga continua a contare nel suo")
ver(not crediti.coi_gradini() and not crediti.solo_veloce(), "fuori da una risposta non c'e' nessun Gratis di mezzo")

# ---- il sito della settimana
def opera(nome, id, **k):
    return {"id": id, "tipo": "sito", "stato": "bozze", **k}
o = opera("elsa", "s1")
ver(opere._offerta("elsa", o).get("settimana") and opere._offerta("elsa", o)["come"] == "piano", "il primo sito della settimana e' compreso", opere._offerta("elsa", o))
ver(opere._offerta("elsa", {**o, "tipo": "app"})["come"] == "gratis", "un'app no: la fanno le AI gratuite, come prima")
ver(credito.prendi_sito("elsa", "s1") and credito.prendi_sito("elsa", "s1"), "si prende una volta, e ricominciarlo non ne usa un altro")
ver(not credito.prendi_sito("elsa", "s2") and not opere._offerta("elsa", opera("elsa", "s2")).get("settimana"), "il secondo no")
ver(opere._offerta("elsa", o).get("settimana"), "il suo resta compreso")
vende, credito.si_vende = credito.si_vende, lambda: True
ver(opere._offerta("elsa", opera("elsa", "s2"))["come"] == "paga" and opere._offerta("elsa", opera("elsa", "s2"))["prezzo"] == 300, "quando si vende il secondo costa 3 euro")
credito.si_vende = vende
credito.lascia_sito("elsa", "s1")
ver(credito.prendi_sito("elsa", "s2"), "se non riesce, quello della settimana torna libero")
il(8, 2, 2027); ver(opere._offerta("elsa", opera("elsa", "s3")).get("settimana"), "lunedi' ce n'e' un altro")
ver(not opere._offerta("paga", o).get("settimana") and not opere._offerta("capo", o).get("settimana"), "chi ha un piano usa il suo")

async def lavora_sito():
    conto = {}

    async def tentativi(username, o):
        conto.update(crediti._UTENTE.get()); crediti._UTENTE.get()["costato"] = 0.21
        conto["gradini_ora"], conto["veloce"] = crediti.coi_gradini(), crediti.solo_veloce()
        return None
    vero, opere._tentativi = opere._tentativi, tentativi
    perso, credito.consumato = credito.consumato, lambda *a: conto.__setitem__("perso", True)
    cambia, opere.cambia = opere.cambia, lambda *a: None
    try:
        credito.costato_sito("elsa", 0.1)
        await opere._prova_a_farlo("elsa", {**opera("elsa", "s3"), "come": "piano", "settimana": True})
    finally:
        opere._tentativi, credito.consumato, opere.cambia = vero, perso, cambia
    return conto
c = asyncio.run(lavora_sito())
ver(c["gradini_ora"] and not c["veloce"] and abs(c["tetto"] - 0.3) < 1e-9, "il sito lo fa il cervello migliore, dentro il suo tetto", c)
ver("perso" not in c, "e non conta tra i lavori non pagati")

# ---- la cifra si cambia da Gestione, e quello che si legge e' vero
for male in (-1, 1001, "50", True, None, float("nan")):
    try:
        gratis.imposta_tetto(male); ver(False, f"cifra sbagliata accettata: {male!r}")
    except ValueError:
        pass
gratis.imposta_tetto(10); ver(gratis.tetto() == 10 and gestione.numeri()["gradini"]["tetto"] == 10, "da 50 a 10 vale subito")
ver("settimana" in assistenza._gratis() and "50 messaggi" not in assistenza._gratis(), "l'assistenza dice i limiti nuovi", assistenza._gratis())
ver("75" in rotte_legale._sostituzioni_crediti()["{{CREDITI_PIANI}}"], "e i Termini anche")
async def situazione():
    await crediti.inizia("dino")
    return ai_router.situazione_per_jack()
ver("un sito a settimana" in asyncio.run(situazione()), "e Jack lo sa")
gratis.imposta_tetto(0)
ver(not gratis.acceso() and crediti._piano("dino") == "gratis" and "50 messaggi" in assistenza._gratis(), "a zero si spegne e torna tutto com'era")
os.environ["GRATIS_TETTO_MESE"] = "30"
ver(gratis.tetto() == 0, "lo zero scritto in Gestione vale piu' di Render")

# ---- il database non risponde: niente spese alla cieca perse, e nessun errore
gratis.imposta_tetto(20)
vero, preferenze.aggiorna_interni = preferenze.aggiorna_interni, lambda *a: (_ for _ in ()).throw(RuntimeError("giu'"))
prima = gratis.resta(); spesa(1.5)
ver(abs(prima - gratis.resta() - 1.5) < 1e-6, "col database giu' la spesa si conta lo stesso")
preferenze.aggiorna_interni = vero; spesa(0.5); gratis._leggi()
ver(abs(prima - gratis.resta() - 2) < 1e-6 and not gratis._da_salvare, "e si salva appena torna", gratis._da_salvare)

# ---- la rilettura del 31/12/2026: quello che le prove di sopra non vedevano
gratis.imposta_tetto(50); il(1, 3, 2027)
prese = [gratis.impegna(6) for _ in range(20)]
ver(sum(prese) == 8, "venti richieste insieme da 6 non passano i 50: ne partono otto", sum(prese))
for _ in range(8): gratis.libera(6)
ver(abs(gratis.resta() - 50) < 1e-6, "e quello impegnato torna libero", gratis.resta())

vera, aspetta = preferenze.interni, []
def lenta(nome):
    dati = vera(nome)
    if nome == gratis.RIGA and not aspetta:
        aspetta.append(1); preferenze.interni = vera; spesa(7)   # si spende e si salva mentre questa lettura e' ancora a meta'
    return dati
preferenze.interni = lenta; gratis._leggi(); preferenze.interni = vera
ver(abs(gratis.resta() - 43) < 1e-6, "una lettura vecchia non cancella la spesa appena salvata", gratis.resta())

import threading
gratis._letto.update(dati=None, quando=float("-inf"))
def piano_lento(nome): time.sleep(0.05); return vera(nome)
preferenze.interni = piano_lento; visti = []
fili = [threading.Thread(target=lambda: visti.append(gratis.acceso())) for _ in range(12)]
[f.start() for f in fili]; [f.join() for f in fili]; preferenze.interni = vera
ver(visti == [True] * 12, "appena riavviato, nessuno si trova per un attimo sul Gratis di prima", visti)

credito.costato_sito("dino", 0.3)
ver(abs(credito.resta_al_sito("dino") - 0.1) < 1e-9 and abs(credito.resta_al_sito("dino", True) - 0.1) < 1e-9, "i tentativi non riusciti contano nel tetto della settimana")
credito.prendi_sito("dino", "a"); credito.lascia_sito("dino", "a")
ver(abs(credito.resta_al_sito("dino") - 0.1) < 1e-9, "anche se il posto torna libero", credito.resta_al_sito("dino"))
credito.costato_sito("dino", 0.3); ver(credito.resta_al_sito("dino") == 0 and credito.resta_al_sito("dino", True) == 0, "finito il tetto, basta")
il(8, 3, 2027); ver(credito.resta_al_sito("dino") == gratis.TETTO_SITO, "lunedi' e' tutto nuovo")

dal = {**gratis._dati(), "_dal": None}
gratis._letto["dati"] = dal; ver(gratis.barattolo() == 0, "acceso da Render, il barattolo parte vuoto", gratis.barattolo()); gratis._leggi()
ver(preferenze.gratis_attivi(crediti._oggi()) == 0 and scrivi("bruno")[0] == 1 and preferenze.gratis_attivi(crediti._oggi()) == 1, "chi scrive oggi si conta tra gli attivi")
prima = crediti._stato(preferenze.interni("bruno"), "gratis_gradini")["settimana_usati"]
crediti.prenota_messaggio("bruno", "lavoro", 5)
ver(crediti._stato(preferenze.interni("bruno"), "gratis_gradini")["settimana_usati"] == prima + 1, "un lavoro lungo non si paga due volte")

pagamenti = __import__("app.pagamenti", fromlist=["x"])
pagamenti.attivi, pagamenti._solo_prove_per = (lambda: True), (lambda *_: False)
spesa(gratis.resta() + 0.01)
async def dentro():
    await crediti.inizia("carla")
    return credito.si_vende(), provider_claude.acceso()
ver(asyncio.run(dentro()) == (True, False), "finiti i soldi del Gratis, i lavori a pagamento restano a pagamento", asyncio.run(dentro()))
scrivi("carla", 20); crediti_oggi = crediti.prenota_messaggio("carla")
ver(crediti_oggi["solo_riserve"], "e oltre i primi venti del giorno rispondono prima le riserve")

print("TUTTO OK" if not falliti else f"FAIL: {falliti}")
sys.exit(bool(falliti))
