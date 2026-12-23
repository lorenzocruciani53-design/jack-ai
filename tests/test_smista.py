"""Un'AI svelta dice se prima di rispondere conviene guardare sul web, o quale voce del manuale serve (app/smista.py, 23/12/2026): quando glielo si
chiede, che cosa puo' uscire verso il motore di ricerca, e il giro intero in una chat con AI, manuale e ricerca finti. Niente rete."""
import asyncio, json, os, pathlib, sys, tempfile, time
from datetime import datetime
os.environ.update(SECRET_KEY="k", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", OPENROUTER_API_KEY="", GROQ_API_KEY="g", NVIDIA_NIM_API_KEY="n", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  MISTRAL_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", BRAVE_API_KEY="", AMMINISTRATORI="", SITE_URL="", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", SENZA_AI_DI_PROVA="")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router, manuale, provider_ai, quote_ai, ricerca_profonda, smista  # noqa: E402

ok = True
def chk(cosa, vero, extra=""):
    global ok
    if not vero:
        print("NO ", cosa, repr(extra)[:400])
    ok &= bool(vero)

# --- a chi si chiede
for f in ("mi trasferisco in Belgio per lavoro, a chi lo devo dire?", "quanti gradi deve avere il pollo dentro per essere cotto?", "come tolgo le notifiche di un gruppo su iphone",
          "sul terrazzo di sopra perde acqua, chi paga?", "la lavatrice balla quando centrifuga", "posso prenderlo 2-3 volte al giorno?", "quanto pago di IMU su 80.000 x 160?"):
    chk(f"si chiede: {f}", smista.da_chiedere(f))
for f in ("ciao come stai", "ok grazie", "riassumi questo testo:\n\n" + "Il gatto dorme sul tappeto rosso della nonna. " * 5, "traduci in inglese: domani vengo a cena da voi", "cosa mi ha scritto Marco?",
          "guarda https://esempio.it e dimmi che ne pensi", "a" * 700, "sì", "", None, 5, "quanto fa 17 x 23?", "Quant'è 340 diviso 8, usa la calcolatrice", "calcolami 12,5 + 7,3 - 2"):
    chk(f"non si chiede: {str(f)[:50]}", not smista.da_chiedere(f))

# --- che cosa puo' uscire
P = smista.pulisci
chk("le parole dell'AI", P("CERCA: trasferimento Belgio residenza AIRE Italia 2026", "mi trasferisco in Belgio, a chi lo dico?") == "trasferimento Belgio residenza AIRE Italia 2026")
chk("con le virgolette e gli asterischi", P("**CERCA:** «pollo cotto temperatura interna»", "quanti gradi?") == "pollo cotto temperatura interna", P("**CERCA:** «pollo cotto temperatura interna»", "quanti gradi?"))
for detto in ("NO", "no", "", None, "Non serve cercare", "CERCA:", "CERCA: x", "Certo! Ecco gli auguri per il nonno"):
    chk(f"niente da cercare: {detto!r}", P(detto, "una domanda qualsiasi") == "")
chk("il NO in fondo non conta", P("CERCA: iscrizione asilo nido Italia 2026 NO", "come iscrivo mia figlia al nido?") == "iscrizione asilo nido Italia 2026")
SEGRETI = (("CERCA: Mario Brambilla licenziamento malattia Italia 2026", "il signor Mario Brambilla mi ha licenziato", ("mario", "brambilla")),
           ("CERCA: ditta Verdolini stipendio non pagato Italia", "lavoro da due anni alla Verdolini e non mi paga", ("verdolini",)),
           ("CERCA: contratto affitto via Mazzini 12 disdetta", "abito in via Mazzini 12, come disdico l'affitto?", ("mazzini", " 12")),
           ("CERCA: mario@esempio.it reset password gmail account", "la mia mail mario@esempio.it non va", ("mario", "@")),
           ("CERCA: codice fiscale BRMMRA80A01F205X errato correzione ufficio", "il mio codice fiscale BRMMRA80A01F205X è sbagliato", ("brmmra",)),
           ("CERCA: numero 3331234567 chiamate spam blocco telefono", "mi chiama il 3331234567, chi è?", ("333",)))
for detto, chiesto, segreti in SEGRETI:
    r = P(detto, chiesto).lower()
    chk(f"non esce: {detto[:50]}", not any(s in r for s in segreti), r)
chk("i posti e le marche restano", all(x in P("CERCA: volo Tokyo Giappone visto Ryanair Iphone Italia 2026", "per il Giappone serve il visto? volo con Ryanair e ho un Iphone") for x in ("Giappone", "Ryanair", "Iphone")))
chk("mai piu' di dieci parole", len(P("CERCA: " + "parola " * 30, "x").split()) == 10)
r = smista.richiesta("e per mio figlio?", [{"role": "user", "content": "quanto dura il passaporto?"}, {"role": "assistant", "content": "Dieci anni. " * 200}], datetime(2026, 12, 23))
chk("con quello che si diceva prima, corto", "quanto dura il passaporto?" in r[1]["content"] and "e per mio figlio?" in r[1]["content"] and len(r[1]["content"]) < 700 and "2026" in r[0]["content"], r)
r = smista.richiesta("sento raschiare nel muro", [], datetime(2026, 12, 23), ["Topi in casa", "Muffa sui muri"])
chk("coi titoli delle voci del manuale", "1. Topi in casa\n2. Muffa sui muri" in r[0]["content"] and "SCHEDA" in r[0]["content"] and "SCHEDA" not in smista.richiesta("x", [], datetime(2026, 12, 23))[0]["content"])
for detto, giuste in (("SCHEDA: 2", [1]), ("**SCHEDA: 1**", [0]), ("SCHEDE: 1, 3", [0, 2]), ("SCHEDA: 3 e 1", [2, 0]), ("SCHEDA: 9", []), ("SCHEDA: 0", []), ("CERCA: scheda madre 2 prezzo", []), ("NO", []), ("", []), (None, [])):
    chk(f"la scheda scelta: {detto!r}", smista.schede_scelte(detto, 3) == giuste, smista.schede_scelte(detto, 3))
da = time.perf_counter()
for f in ("a" * 600, "A " * 300, "via " * 150, "Via Roma " * 60, "1a" * 300):
    smista.da_chiedere(f); P("CERCA: " + f, f)
chk("svelto anche coi testi strani", time.perf_counter() - da < 0.5, time.perf_counter() - da)

# --- il giro intero, con le AI, il manuale e la ricerca finti
VOCI = [{"nome": "Topi in casa", "chiede": ["ho visto un topo in cucina", "rumori nel muro di notte", "palline nere dietro il frigo", "trappole per topi"], "sapere": "Chiudere i buchi con lana di ferro e mettere trappole a scatto lungo i muri."},
        {"nome": "Muffa sui muri", "chiede": ["macchie nere sul muro", "muffa in bagno", "togliere la muffa", "muro umido"], "sapere": "Candeggina diluita, finestra aperta, e poi togliere la causa: arieggiare e scaldare."}]
cartella = tempfile.TemporaryDirectory()
(pathlib.Path(cartella.name) / "casa.json").write_text(json.dumps(VOCI, ensure_ascii=False), "utf-8")
manuale._indice = manuale._Indice(pathlib.Path(cartella.name))
viste, cercate, risposte, accanto = [], [], {}, []
async def finta(provider, messages, model, tools, timeout=120, extra=None):
    e_smista = messages[0]["content"].startswith("Una persona in Italia scrive a un assistente")
    if e_smista:
        viste.append((provider.id, model))
        dopo, detto = risposte.get(provider.id, (0, "NO"))
        await asyncio.sleep(dopo)
        if isinstance(detto, Exception):
            raise detto
    else:
        accanto.append(next((m["content"] for m in reversed(messages) if m.get("role") == "user"), ""))
        detto = "Ecco la risposta con le pagine davanti." if any(m.get("role") == "tool" for m in messages) else "Ecco la risposta a memoria."
    return {"choices": [{"message": {"role": "assistant", "content": detto}, "finish_reason": "stop"}]}
async def cerca_finta(domanda, consentiti=None, recente=False):
    cercate.append(domanda)
    return "- Pagina ufficiale: si fa entro 90 giorni (https://www.esteri.it/aire)"
provider_ai.chiama = finta
ricerca_profonda.subito = cerca_finta
async def pezzi(provider, messages, model, tools):
    return await finta(provider, messages, model, tools)
ai_router._chiama_riserva_a_pezzi = pezzi
async def gemello(provider, messages, model, tools):
    return await finta(provider, messages, model, tools)
ai_router._chiama_gemello_nvidia = gemello

def chiedi(frase, sup=(0, "NO"), qwen=(0, "NO"), **altro):
    viste.clear(); cercate.clear(); risposte.clear(); accanto.clear(); quote_ai.azzera(); ai_router._RIPOSA.clear()
    risposte.update(nvidia_nim=sup, groq=qwen)
    da = time.perf_counter()
    r = asyncio.run(ai_router.chat_completion([], frase, username="", **altro))
    return r["reply"], time.perf_counter() - da

FRASE = "mi trasferisco in Belgio per lavoro, a chi lo devo dire?"
detto, _ = chiedi(FRASE, (0, "CERCA: trasferimento Belgio residenza AIRE Italia 2026"))
chk("dice CERCA: si cerca e si risponde con le pagine", cercate == ["trasferimento Belgio residenza AIRE Italia 2026"] and "pagine davanti" in detto, (cercate, detto))
chk("la seconda AI non parte se la prima e' svelta", viste == [("nvidia_nim", "nvidia/nemotron-3.5-super-vl-120b-a12b")], viste)
detto, _ = chiedi(FRASE, (0, "NO"))
chk("dice NO: si risponde e basta", not cercate and "memoria" in detto, (cercate, detto))
detto, s = chiedi(FRASE, (9, "NO"), (0, "CERCA: residenza estero AIRE Italia 2026"))
chk("se la prima e' lenta vale la seconda", cercate == ["residenza estero AIRE Italia 2026"] and len(viste) == 2 and s < 2.5, (cercate, viste, s))
detto, s = chiedi(FRASE, (9, "NO"), (9, "NO"))
chk("se sono lente tutte e due si risponde lo stesso", not cercate and "memoria" in detto and s < smista.TEMPO + 1.5, (cercate, detto, s))
detto, _ = chiedi(FRASE, (0, RuntimeError("giu'")), (0, RuntimeError("giu'")))
chk("se si rompono si risponde lo stesso", not cercate and "memoria" in detto, detto)
detto, _ = chiedi("ciao, come va oggi?")
chk("a un saluto non si chiede a nessuno", not viste and not cercate, viste)
detto, _ = chiedi("il capo mi può negare le ferie ad agosto?", (0, "CERCA: non deve servire"))
chk("se le regole lo sanno gia' non si chiede", not viste and len(cercate) == 1 and "ferie" in cercate[0], (viste, cercate))
TOPI = "ogni notte sento raschiare dentro il muro, che faccio?"
chiedi(TOPI, (0, "SCHEDA: 1"))
chk("sceglie una voce del manuale: va accanto alla domanda e non si cerca", len(viste) == 1 and not cercate and "Dal manuale di Jack" in accanto[-1] and accanto[-1].count("\n- ") == 1, (viste, cercate, accanto[-1][-300:]))
chk("la forma della risposta resta in fondo, dopo la voce", accanto[-1].startswith(TOPI) and accanto[-1].index("Dal manuale") > len(TOPI))
chiedi(TOPI, (0, "NO"))
chk("dice NO: niente voce", "manuale" not in accanto[-1] and not cercate, accanto[-1][-200:])
chiedi(TOPI, (9, ""), (9, ""))
chk("se non risponde nessuno, la voce va accanto solo se somiglia abbastanza", "manuale" not in accanto[-1] and not cercate, accanto[-1][-200:])
chiedi("ho visto un topo in cucina, come lo prendo?", (0, "CERCA: non deve servire"))
chk("la voce sicura non aspetta nessuno", not viste and not cercate and "lana di ferro" in accanto[-1], (viste, cercate))
smista.ACCESO = False
chiedi(TOPI)
chk("spento: niente AI", not viste, viste)
detto, _ = chiedi(FRASE, (0, "CERCA: trasferimento Belgio residenza"))
chk("spento non si chiede", not viste and not cercate, viste)
print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
