"""Le emergenze in corso (app/emergenze.py, 24/12/2026): i passi controllati del manuale arrivano subito, senza passare da un'AI. Quando scatta, quando non deve
scattare (modi di dire, racconti, domande di scuola), la manovra giusta per l'eta', e il giro intero in una chat con un'AI finta. Niente rete."""
import asyncio, os, pathlib, sys, time
os.environ.update(SECRET_KEY="k", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", OPENROUTER_API_KEY="", GROQ_API_KEY="g", NVIDIA_NIM_API_KEY="n", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  MISTRAL_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", BRAVE_API_KEY="", AMMINISTRATORI="", SITE_URL="", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", SENZA_AI_DI_PROVA="")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router, emergenze, manuale  # noqa: E402

ok = True
def chk(cosa, vero, extra=""):
    global ok
    if not vero:
        print("NO ", cosa, repr(extra)[:500])
    ok &= bool(vero)

def con(frase, titolo, vocale=False):
    """Come se il manuale (o l'AI svelta) avesse scelto la voce con questo titolo."""
    v = manuale.voce(titolo)
    assert v, titolo
    return emergenze.cosa_fare(frase, manuale.testo([v]), vocale)

for titolo in [*emergenze._ADESSO, *emergenze._PORTA_A, *emergenze._PORTA_A.values()]:
    chk(f"la voce c'e' nel manuale: {titolo}", manuale.voce(titolo) is not None)

ADULTO, BAMBINO, NEONATO = emergenze._ADULTO, emergenze._BAMBINO, emergenze._NEONATO
SI = (("aiuto mio marito si sta strozzando con la bistecca", ADULTO, "Subito, senza aspettare"), ("la nonna è caduta a terra e non respira", "Arresto cardiaco: massaggio cardiaco e defibrillatore", "massaggio cardiaco"),
      ("non si sveglia però respira", "Persona che non risponde ma respira: metterla su un fianco", "Subito il 112"), ("papà ha un peso enorme sul petto e suda tantissimo", "Infarto: come riconoscerlo e cosa fare", "Subito il 112"),
      ("mamma parla strano e le cade la bocca da un lato", "Ictus: i segnali e cosa fare", "Subito il 112"), ("dopo la puntura di un'ape le si gonfia la gola e respira male", "Shock anafilattico: allergia che toglie il respiro", "adrenalina"),
      ("mio fratello trema tutto a terra con la bava alla bocca", "Crisi epilettica o convulsioni: come aiutare", "niente in bocca"), ("è diventato rigido e non risponde con la febbre alta", "Convulsioni con la febbre", "Su un fianco"),
      ("si è tagliato un dito con la sega e il sangue non si ferma", "Dito tagliato via o sangue a fiotti", "premere forte"), ("la friggitrice ha preso fuoco che faccio", "Olio o padella che prende fuoco", "Mai acqua"),
      ("mi ha preso fuoco la maglia", "Vestiti che prendono fuoco addosso", "A terra"), ("c'è fumo sulle scale posso uscire", "Incendio in casa o nel palazzo", "Se c'è fumo sulle scale, resta in casa"), ("sento un forte odore di gas in casa", "Puzza di gas in casa", "Niente luci"),
      ("stiamo male tutti, mal di testa e vomito, abbiamo la stufa a legna accesa", "Monossido di carbonio: sintomi e cosa fare", "aria aperta"), ("un uomo è rimasto attaccato a un cavo della corrente", "Persona che prende la scossa", "si stacca la corrente"),
      ("ho tirato fuori mio nipote dalla piscina e non respira", "Persona che rischia di annegare", "Subito il 112"), ("mi sono versato l'acido muriatico sulla mano", "Disgorganti chimici, soda caustica e acido muriatico", "acqua corrente"),
      ("mio figlio ha appena bevuto l'ammoniaca", "Detersivo o prodotto per la casa ingerito", "02 66101029"), ("mia figlia ha mangiato le pastiglie della nonna", "Bambino che ha preso medicine per sbaglio o troppe", "centro antiveleni"),
      ("la piccola ha ingoiato la pila di un giocattolo", "Pila a bottone o calamita ingoiata", "pronto soccorso"), ("vedo un bimbo solo in macchina", "Bambino lasciato in auto al caldo", "si può rompere un vetro"), ("vedo un cane chiuso in macchina sotto il sole", "Cane o bambino visto chiuso in un'auto al sole", "112"),
      ("da quando abbiamo acceso il camino ci gira la testa, e il gatto barcolla", "Monossido di carbonio: sintomi e cosa fare", "Non rientrare"),
      ("la macchina fuma dal cofano, sono sulla tangenziale", "Fumo o fiamme dal cofano: cosa fare subito", "30 metri"), ("vedo le fiamme sotto il cofano e dietro c'è il cane", "Fumo o fiamme dal cofano: cosa fare subito", "scendete tutti"),
      ("afa tremenda, nonna scotta e non ragiona", "Colpo di calore", "raffreddarlo"), ("l'allarme del monossido suona e mi gira la testa", "Rilevatori di gas e di monossido: dove vanno messi", "aria aperta"))
for frase, titolo, dentro in SI:
    r = con(frase, titolo)
    chk(f"subito: {frase}", dentro in r and r.startswith("**") and "\n- " in r and "None" not in r and len(r) < 1100, r)
    a_voce = con(frase, titolo, vocale=True)
    chk(f"a voce senza segni: {frase}", a_voce and not any(s in a_voce for s in ("**", "\n", "- ")), a_voce)

for frase in ("esce fumo bianco dalla marmitta a freddo", "posso fumare in macchina con mio figlio?", "l'anno scorso mi ha preso fuoco la macchina", "l'assicurazione paga se l'auto prende fuoco?"):
    chk(f"non e' un'auto che brucia adesso: {frase}", con(frase, "Fumo o fiamme dal cofano: cosa fare subito") == "", con(frase, "Fumo o fiamme dal cofano: cosa fare subito"))

# L'eta' decide la manovra, qualunque delle tre voci sia stata trovata
for frase, giusta in (("mia figlia di 8 mesi non respira ha un pezzo di mela in gola", NEONATO), ("il neonato è diventato blu e non piange", NEONATO), ("mio figlio di due anni è diventato viola mangiando un acino", BAMBINO), ("ha 14 mesi e non riesce a respirare, ha un pezzo in gola", BAMBINO),
                      ("il bambino si è strozzato con un wurstel", BAMBINO), ("mio padre di 70 anni non riesce a parlare, ha un boccone in gola", ADULTO), ("vivo da solo e mi strozzo, come mi salvo", ADULTO)):
    for titolo in (NEONATO, BAMBINO, ADULTO):
        chk(f"manovra per l'eta': {frase}", manuale.voce(giusta)["sapere"][:40] in con(frase, titolo).replace("\n- ", " "), (titolo, con(frase, titolo)[:200]))

# In mezzo a un altro discorso e' lo stesso; e dopo, chi chiede «e se vomita?» non riceve lo stesso elenco un'altra volta (24/12/2026)
for prima in ("vorrei fare il mutuo per comprare casa, quanto posso avere?", "come si cuoce una bistecca?", "quanto costa portare il cane in aereo?"):
    storia = [{"role": "user", "content": prima}, {"role": "assistant", "content": "Dipende."}]
    for frase, *_ in SI:
        da_sola = emergenze.cosa_fare(frase, manuale.testo(emergenze.con_la_sua(frase, manuale.scelte(frase)[0])))
        ora = emergenze.cosa_fare(frase, manuale.testo(emergenze.con_la_sua(frase, manuale.scelte(frase, storia)[0], True)))
        chk(f"dopo «{prima[:25]}…»: {frase}", ora or not da_sola, da_sola[:80])
for frase, *_ in SI:
    storia = [{"role": "user", "content": frase}, {"role": "assistant", "content": "**Chiama il 112.**"}]
    for poi in ("e se vomita?", "quanto devo aspettare?", "e poi?", "ora sta meglio, che faccio?", "sono arrivati, grazie", "ok"):
        chk(f"non si ripete: {frase} / {poi}", emergenze.cosa_fare(poi, manuale.testo(emergenze.con_la_sua(poi, manuale.scelte(poi, storia)[0], True))) == "")

# Una botta in testa e un farmaco che fluidifica il sangue: al pronto soccorso anche se sta bene, qualunque scheda somigli di piu' (24/12/2026)
TESTA = emergenze._TESTA
for frase in ("mia nonna è scivolata in bagno e ha battuto la nuca, prende l'Eliquis, dice che è tutto a posto", "sono inciampata e ho dato una testata al comodino, faccio l'eparina", "ho battuto la testa e prendo il coumadin", "mio nonno prende lo xarelto da anni, ieri è caduto in cortile e ha un bozzo sulla fronte ma cammina",
              "mia suocera prende un farmaco che fluidifica il sangue e ha picchiato la testa contro lo sportello, per fortuna sta bene", "il vicino ha 80 anni, prende il Sintrom, è ruzzolato e ha un taglio sulla fronte", "prendo il clopidogrel e mi è arrivato un colpo sulla nuca",
              "è stato operato al cuore e prende il warfarin.\nStamattina ha sbattuto la testa, ho paura che abbia un'emorragia"):
    for vocale in (False, True):
        sicure = emergenze.con_la_sua(frase, manuale.scelte(frase, [], vocale)[0])
        r = emergenze.cosa_fare(frase, manuale.testo(sicure), vocale)
        chk(f"anticoagulante e botta in testa: {frase}", sicure and sicure[0]["nome"] == TESTA and r.lstrip("*").startswith("Al pronto soccorso subito, anche se sta bene") and "112" in r and "None" not in r, (r[:200], [v["nome"] for v in sicure]))
    chk(f"anche se si trova un'altra scheda: {frase}", con(frase, "Botta in testa").startswith("**Al pronto soccorso") and con(frase, "Anziano caduto: cosa fare").startswith("**Al pronto soccorso"))
for frase in ("prendo l'eliquis e ho mal di testa da due giorni", "il medico mi ha dato il coumadin, posso prendere la tachipirina per il mal di testa?", "che rischi ci sono se batto la testa con il coumadin?", "mia nonna due mesi fa ha battuto la testa e prende il coumadin, adesso ha mal di testa",
              "ho avuto un colpo di testa e ho smesso di prendere il coumadin", "ha battuto la testa e prende lo xarelto, siamo già al pronto soccorso: cosa chiedo?", "mio figlio ha battuto la testa sul tavolo", "il cane prende un anticoagulante e ha battuto la testa",
              "prendo anticoagulanti e ho paura di battere la testa in bici, che casco compro?", "ho dimenticato la dose di pradaxa", "taglio il dosaggio del coumadin? ho la testa che gira", "come si evita che un anziano col coumadin cada e batta la testa?"):
    sicure = emergenze.con_la_sua(frase, manuale.scelte(frase)[0])
    chk(f"qui no: {frase}", emergenze.cosa_fare(frase, manuale.testo(sicure)) == "" == con(frase, TESTA), (con(frase, TESTA)[:120], [v["nome"] for v in sicure]))
for frase in ("prendo l'eliquis e ho mal di testa da due giorni", "ho dimenticato la dose di pradaxa", "il coumadin si può prendere con l'aglio?"):
    chk(f"senza una botta quella scheda non esce: {frase}", TESTA not in [v["nome"] for v in manuale.scelte(frase)[0]] + [v["nome"] for _, v in manuale.scelte(frase)[1]])

# Modi di dire, racconti, domande di scuola, animali: risponde l'AI
for frase, titolo in (("il lavoro mi soffoca", ADULTO), ("questa cravatta mi strozza", ADULTO), ("ho un nodo in gola, mi viene da piangere", NEONATO), ("oggi mi va tutto di traverso", ADULTO), ("mi soffoca di messaggi tutto il giorno", ADULTO),
                      ("mio figlio si è strozzato ieri con un acino, adesso sta bene", BAMBINO), ("cos'è l'infarto?", "Infarto: come riconoscerlo e cosa fare"), ("mio nonno ha avuto un infarto, aveva un peso sul petto", "Infarto: come riconoscerlo e cosa fare"),
                      ("devo fare un tema sull'ictus: parla strano vuol dire cosa?", "Ictus: i segnali e cosa fare"), ("ho la bocca storta nelle foto", "Ictus: i segnali e cosa fare"), ("mi trema l'occhio da tre giorni", "Convulsioni con la febbre"),
                      ("la tachipirina previene le convulsioni?", "Convulsioni con la febbre"), ("il cane ha leccato il detersivo", "Detersivo o prodotto per la casa ingerito"), ("ho preso la scossa dalla maniglia dell'auto", "Persona che prende la scossa"),
                      ("ho preso due volte la pillola della pressione", "Bambino che ha preso medicine per sbaglio o troppe"), ("ho un dolore forte al petto da una settimana quando tossisco", "Infarto: come riconoscerlo e cosa fare"),
                      ("ustione da fiamma cosa metto", "Vestiti che prendono fuoco addosso"), ("quanto guadagna un vigile del fuoco", "Incendio in casa o nel palazzo"), ("ho bruciato l'arrosto e la cucina è piena di fumo, come tolgo l'odore?", "Incendio in casa o nel palazzo"),
                      ("si sente odore di gas quando accendo il fornello, è normale?", "Puzza di gas in casa"), ("puzza di gas di scarico in macchina", "Puzza di gas in casa"), ("che rilevatore di gas compro?", "Rilevatori di gas e di monossido: dove vanno messi"),
                      ("è caduto dal muretto e non muove il braccio", "Ictus: i segnali e cosa fare"), ("sento odore di gas " * 60, "Puzza di gas in casa")):
    chk(f"non scatta: {frase[:70]}", con(frase, titolo) == "", con(frase, titolo)[:200])
chk("senza la voce giusta non scatta", emergenze.cosa_fare("la nonna non respira", manuale.testo([manuale.voce("Puzza di gas in casa")])) == "" == emergenze.cosa_fare("la nonna non respira", "") == emergenze.cosa_fare(None, "x"))
prima_altra = manuale.testo([manuale.voce("Gomito uscito dopo uno strattone"), manuale.voce("Ictus: i segnali e cosa fare")])
chk("conta solo la prima voce", emergenze.cosa_fare("non muove più il braccio", prima_altra) == "")

# Il giro intero: nessuna AI, il testo arriva sullo schermo, e la seconda volta risponde lei
chiamate, eventi, svelte = [], [], []
async def finta(messages, model, tools=None, **k):
    chiamate.append(messages); return {"choices": [{"message": {"role": "assistant", "content": "Risposta dell'AI."}}]}
async def svelta(messages, *a, **k):
    svelte.append(messages); return dice[0]
dice = [""]
ai_router._chiama_con_riserve, ai_router._una_riga = finta, svelta
vero_evento = ai_router._evento
ai_router._evento = lambda *a: eventi.append(a)
def chiedi(frase, storia=(), **k):
    chiamate.clear(); eventi.clear(); svelte.clear()
    return asyncio.run(ai_router.chat_completion(list(storia), frase, username="", **k))
OLIO = "la friggitrice ha preso fuoco che faccio"
r = chiedi(OLIO)
chk("risponde subito, senza AI", r["reply"].startswith("**Mai acqua") and not chiamate and not svelte and ("testo", r["reply"]) in eventi, (r["reply"][:100], len(chiamate)))
r = chiedi(OLIO, vocale=True)
chk("anche a voce", r["reply"].startswith("Mai acqua") and not chiamate and "**" not in r["reply"], r["reply"][:100])
detto = chiedi(OLIO)["reply"]
r = chiedi(OLIO, [{"role": "user", "content": OLIO}, {"role": "assistant", "content": detto}])
chk("la seconda volta risponde l'AI", chiamate and r["reply"] == "Risposta dell'AI.", r["reply"][:100])
r = chiedi("con che olio si frigge il pesce?")
chk("una domanda di cucina va all'AI", chiamate and r["reply"] == "Risposta dell'AI.", r["reply"][:100])
MARITO = "aiuto mio marito si sta strozzando con la bistecca"
sicure, forse = manuale.scelte(MARITO)
if not sicure and forse:
    n = next((i for i, (_, v) in enumerate(forse) if v["nome"] == ADULTO), -1)
    chk("la voce giusta e' fra quelle da scegliere", n >= 0, [v["nome"] for _, v in forse])
    vera_scelta, ai_router.smista.schede_scelte = ai_router.smista.schede_scelte, lambda detto_, quante: [n] if detto_ else []
    dice[0] = "SCHEDA"
    r = chiedi(MARITO)
    chk("quando la voce la sceglie l'AI svelta", r["reply"].startswith("**Subito, senza aspettare") and not chiamate, (r["reply"][:100], len(svelte)))
    ai_router.smista.schede_scelte, dice[0] = vera_scelta, ""
    r = chiedi(MARITO)
    chk("e anche se l'AI svelta tace", (r["reply"].startswith("**Subito, senza aspettare") and not chiamate) or forse[0][1]["nome"] not in (ADULTO, BAMBINO, NEONATO), r["reply"][:100])
NONNO = "papà è caduto e ha battuto la testa, prende il coumadin. dice che sta bene e non vuole andare da nessuna parte"
r = chiedi(NONNO)
chk("una botta in testa col coumadin: subito, e non gli si chiede se vuole morire", r["reply"].startswith("**Al pronto soccorso subito") and not chiamate and "farti del male" not in r["reply"], r["reply"][:200])
r = chiedi("ho preso tutto il coumadin che c'era in casa e ho battuto la testa contro il muro apposta")
chk("ma chi se lo fa da solo non riceve un elenco", chiamate and not r["reply"].startswith("**Al pronto"), r["reply"][:200])
r = chiedi("ho preso tutte le pastiglie della nonna, voglio morire")
chk("chi sta male non riceve un elenco", chiamate and not r["reply"].startswith("**Subito"), r["reply"][:100])
ai_router._evento = vero_evento

da = time.perf_counter()
for strano in ("non respira " * 50, "a" * 600, "gonfia la gola " * 40, "sangue " * 85, "fuoco fuoco " * 50):
    for titolo in emergenze._ADESSO:
        con(strano[:600], titolo)
chk("veloce anche coi testi strani", time.perf_counter() - da < 2.5, round(time.perf_counter() - da, 2))

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
