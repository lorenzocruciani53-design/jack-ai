"""Un'AI svelta dice se prima di rispondere conviene guardare sul web, o quale voce del manuale serve (app/smista.py, 23/12/2026): quando glielo si
chiede, che cosa puo' uscire verso il motore di ricerca, e il giro intero in una chat con AI, manuale e ricerca finti. Niente rete."""
import asyncio, json, os, pathlib, sys, tempfile, time
from datetime import datetime
import httpx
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
L = smista.ha_letto
_u, _j = (lambda x: {"role": "user", "content": x}), (lambda x: {"role": "assistant", "content": x})
PRIMA = [_u("Il mio capo Gaspare Verdolini mi ha sospeso"), _j("Mi dispiace. Verdolini ti ha dato una lettera?")]
for storia, chiesto, detto, giusto in (
        (PRIMA, "e può farlo senza una lettera scritta?", "CERCA: sospensione lavoro senza lettera Verdolini Italia 2026", "sospensione lavoro senza lettera Italia 2026"),
        ([], "il mio capo verdolini non mi paga lo stipendio, che faccio?", "CERCA: Verdolini stipendio non pagato Italia 2026", "stipendio non pagato Italia 2026"),
        ([], "il mio capo verdolini non mi paga lo stipendio, che faccio?", "CERCA: verdolini stipendio non pagato", "stipendio non pagato"),
        ([], "IL MIO CAPO VERDOLINI NON MI PAGA", "CERCA: Verdolini stipendio non pagato", "stipendio non pagato"),
        ([], "il mio capo rossi non mi paga", "CERCA: rossi stipendio non pagato", "stipendio non pagato"),
        ([], "ho gli occhi rossi che bruciano", "CERCA: occhi rossi bruciore cause", "occhi rossi bruciore cause"),
        ([], "la signora D'Angelo fa rumore di notte, che faccio?", "CERCA: D'Angelo rumori notturni condominio", "rumori notturni condominio"),
        ([], "lavoro alla ACMEX da due anni, mi spettano gli scatti?", "CERCA: ACMEX scatti di anzianità contratto", "scatti di anzianità contratto"),
        ([], "la ditta Moderna mi deve dei soldi", "CERCA: ditta Moderna recupero credito", "ditta recupero credito"),
        ([], "ho una multa con la targa ZZ999ZZ, faccio ricorso?", "CERCA: multa ZZ999ZZ ricorso prefetto", "multa ricorso prefetto"),
        ([], "la targa è zz 999 zz, faccio ricorso?", "CERCA: multa ZZ 999 ZZ ricorso prefetto", "multa ricorso prefetto"),
        ([], "sono nato il 12/03/1970, quando vado in pensione?", "CERCA: pensione vecchiaia nato 12/03/1970", "pensione vecchiaia nato"),
        ([], "abito in via dei Mille, come disdico l'affitto?", "CERCA: disdetta affitto via dei Mille", "disdetta affitto"),
        # Queste invece servono a cercare.
        ([], "come richiedo l'Assegno Unico?", "CERCA: assegno unico domanda INPS Italia 2026", "assegno unico domanda INPS Italia 2026"),
        ([], "il corso haccp serve per un bar?", "CERCA: corso HACCP obbligatorio bar Italia 2026", "corso HACCP obbligatorio bar Italia 2026"),
        ([], "come disdico fastweb?", "CERCA: disdetta Fastweb fibra Italia 2026", "disdetta Fastweb fibra Italia 2026"),
        ([], "quando si vede l'aurora boreale?", "CERCA: aurora boreale Norvegia periodo", "aurora boreale Norvegia periodo"),
        ([], "dove si fa il foglio rosa?", "CERCA: foglio rosa motorizzazione Italia 2026", "foglio rosa motorizzazione Italia 2026"),
        ([], "il saturimetro segna 93, va bene?", "CERCA: saturimetro 93 valori normali", "saturimetro 93 valori normali")):
    chk(f"esce solo quello che serve: {detto}", P(detto, L(chiesto, storia)) == giusto, P(detto, L(chiesto, storia)))
chk("anche quello che Jack sa di lui", P("CERCA: patente rinnovo sindrome di Meniere Ginevrina", "ogni quanto si rinnova?\n\nSua zia si chiama Ginevrina") == "patente rinnovo sindrome di Meniere")
chk("i posti e le marche restano", all(x in P("CERCA: volo Tokyo Giappone visto Ryanair Iphone Italia 2026", "per il Giappone serve il visto? volo con Ryanair e ho un Iphone") for x in ("Giappone", "Ryanair", "Iphone")))
chk("mai piu' di dieci parole", len(P("CERCA: " + "parola " * 30, "x").split()) == 10)
# --- che cosa va al motore quando e' l'AI a chiedere di cercare
M = smista.al_motore
for ricerca, chiesto, giusto in (
        # la sua frase com'era: solo l'argomento
        ("sono in malattia ma domani ho il dentista, posso uscire di casa?", "sono in malattia ma domani ho il dentista, posso uscire di casa?", "malattia dentista uscire casa"),
        ("sono in malattia ma domani ho il dentista posso uscire INPS 2026", "Sono in malattia, ma domani ho il dentista: posso uscire?", "malattia dentista uscire INPS 2026"),
        ("ho 52 anni ogni quanto devo rinnovare la patente", "ho 52 anni, ogni quanto devo rinnovare la patente?", "52 anni rinnovare patente"),
        (None, "sono incinta di 8 settimane e ho delle perdite, devo preoccuparmi?", "incinta 8 settimane perdite preoccuparmi"),
        # le parole scelte dall'AI: come sono
        ("visita fiscale malattia uscire per visita medica", "sono in malattia ma domani ho il dentista, posso uscire?", None),
        ("quanto costa il biglietto per il Colosseo", "quanto costa il biglietto per il Colosseo? ci vado con mia moglie", None),
        ("chi ha vinto Sanremo 2024", "chi ha vinto Sanremo 2024", None), ("Xarelto effetti collaterali", "mia sorella prende Xarelto, che effetti ha?", None),
        ("bonus figlio autistico 2026", "mio figlio autistico ha diritto a un bonus?", None), ("bonus figlio Down 2026", "mio figlio Down ha diritto a un bonus?", None),
        ("zio alcolizzato aiuto", "mio zio alcolizzato non vuole curarsi", None), ("ristoranti Cantù centro", "lavoro a Cantù, dove posso mangiare in centro?", None),
        ("Fiat cassa integrazione", "lavoro alla Fiat, quanto dura la cassa integrazione?", None), ("Taylor Swift concerto Milano", "mia figlia vuole andare da Taylor Swift, quando canta?", None),
        # il nome di uno dei suoi resta qui
        ("Verdolini stipendio non pagato", "il mio capo Verdolini non mi paga lo stipendio, cosa posso fare?", "stipendio non pagato"),
        ("verdolucci stipendio non pagato", "il mio capo verdolucci non mi paga lo stipendio, cosa posso fare?", "stipendio non pagato"),
        ("querela cognato Gaspare Verdolini cosa rischio", "mio cognato Gaspare Verdolini mi ha denunciato", "querela cognato cosa rischio"),
        ("Gaspare Verdolini denuncia", "mio cognato Gaspare Verdolini mi ha denunciato, cosa rischio?", ""),
        ("Marta Brambilla separazione affidamento figli", "mi chiamo Marta Brambilla e mi sto separando, con chi stanno i figli?", "separazione affidamento figli"),
        ("ditta Verdolini stipendio non pagato", "lavoro da due anni alla Verdolini e non mi pagano", "ditta stipendio non pagato"),
        ("sorella Giulia depressa aiuto", "mia sorella Giulia è depressa, come la aiuto?", "sorella depressa aiuto"),
        ("D'Angelo rumori notturni condominio", "la signora D'Angelo fa rumore di notte, che faccio?", "rumori notturni condominio"),
        # chi non e' detto suo si cerca, e chi chiede lui di cercare pure
        ("dottor Brambilla dermatologo Bergamo recensioni", "il dottor Brambilla di Bergamo è un bravo dermatologo?", None), ("Mario Draghi età", "quanti anni ha Mario Draghi?", None),
        ("titolare Ferrero azienda", "chi è il titolare dell'azienda Ferrero?", None), ("cognome Brambilla origine", "da dove viene il cognome Brambilla?", None),
        ("Gaspare Verdolini", "cercami su internet informazioni su mio cognato Gaspare Verdolini", None)):
    giusto = ricerca if giusto is None else giusto
    chk(f"al motore: «{chiesto[:60]}»", M(ricerca, chiesto) == giusto, M(ricerca, chiesto))
# Un paese che non sta in nessun elenco era preso per una persona, e di 136 ne sparivano 91: qui il posto resta, con la virgola e senza (30/12/2026).
PAESI = """Nardò|Galatina|Mesagne|Vieste|Casarano|Monopoli|Ostuni|Manduria|Gallipoli|Tricase|Maglie|Copertino|Martina Franca|Locorotondo|Alberobello|Polignano a Mare|Santa Maria di Leuca|Francavilla Fontana|San Vito dei Normanni|Cisternino|Fasano|Putignano|Altamura|Bitonto|
Cefalù|Orvieto|Sperlonga|Comacchio|Bressanone|Chioggia|Pitigliano|Cortona|Tropea|Maratea|Bosa|Alassio|Bardonecchia|Termoli""".replace("\n", "").split("|")
for forma in ("mia suocera ha perso la carta d'identità, come si rifà a {}?", "sto in campeggio a {}, che si fa la sera?", "voglio cambiare medico di base a {} come faccio", "Mi consigli un pediatra? Abitiamo a {}"):
    persi = [(p, esce) for p in PAESI for frase in [forma.format(p)] for esce in [M(frase, frase)] if not set(smista._senza_accenti(p).split()) - {"a", "di", "dei"} <= set(smista._senza_accenti(esce).split())]
    chk(f"i paesi restano: «{forma}»", not persi, persi[:5])
# ... e chi non e' un paese no: a quella persona ha venduto o dato qualcosa, o ci vive insieme.
for frase, no in (("ho venduto la macchina a Verdolini, come faccio il passaggio di proprietà?", "verdolini"), ("ho prestato 500 euro a Verdolini, come li riprendo?", "verdolini"), ("vivo con Fulvio Verdolini, come si divide l'affitto?", "verdolini fulvio"),
                  ("lavoro al ristorante Mezzaluna e non mi pagano, che faccio?", "mezzaluna")):
    chk(f"non e' un paese: «{frase}»", not set(no.split()) & set(smista._senza_accenti(M(frase, frase)).split()), M(frase, frase))
# Il titolo di un film, di un libro o di un gioco e' quello che cerca; il nome di chi conosce no.
for frase, resta in (("mi piace il film Dune, dove lo danno a Bologna?", "dune bologna"), ("ho letto Il Gattopardo, chi l'ha scritto?", "gattopardo"), ("ho visto Oppenheimer, chi è il regista?", "oppenheimer"), ("ho visto Verdolini ieri, dove si mangia a Lecce?", "lecce"),
                     ("mi hanno consigliato il ristorante Mezzaluna di Lecce, a che ora apre?", "mezzaluna lecce"), ("voglio fare il giro del Gargano in bici, quanti chilometri sono?", "gargano bici")):
    chk(f"quello che cerca resta: «{frase}»", set(resta.split()) <= set(smista._UNA_PAROLA.findall(smista._senza_accenti(M(frase, frase)))) and "verdolini" not in M(frase, frase).lower(), M(frase, frase))
chk("anche un nome detto qualche messaggio prima", M("sospensione lavoro senza lettera Verdolini", "e può farlo senza una lettera scritta?", PRIMA) == "sospensione lavoro senza lettera")
chk("un messaggio strano non rompe niente", [M(*s) for s in ((None, None), (5, "ciao"), ("x", ["a"]), ("io sto bene", "io sto bene"))] == ["", "ciao", "x", ""])
da = time.perf_counter()
for f in ("mio capo " * 1500, "Verdolini " * 1500, "lavoro a a a a " * 1000, "D'" * 7000, "sono in malattia " * 900):
    M(f, f); M("Verdolini " * 200, f); M("x y z w k", f, [_u(f)] * 9)
chk("svelto anche qui coi testi strani", time.perf_counter() - da < 1.5, time.perf_counter() - da)
r = smista.richiesta("e per mio figlio?", [{"role": "user", "content": "quanto dura il passaporto?"}, {"role": "assistant", "content": "Dieci anni. " * 200}], datetime(2026, 12, 23))
chk("con quello che si diceva prima, corto", "quanto dura il passaporto?" in r[1]["content"] and "e per mio figlio?" in r[1]["content"] and len(r[1]["content"]) < 700 and "2026" in r[0]["content"], r)
r = smista.richiesta("sento raschiare nel muro", [], datetime(2026, 12, 23), ["Topi in casa", "Muffa sui muri"])
chk("coi titoli delle voci del manuale", "1. Topi in casa\n2. Muffa sui muri" in r[0]["content"] and "SCHEDA" in r[0]["content"] and "SCHEDA" not in smista.richiesta("x", [], datetime(2026, 12, 23))[0]["content"])
for detto, giuste in (("SCHEDA: 2", [1]), ("**SCHEDA: 1**", [0]), ("SCHEDE: 1, 3", [0, 2]), ("SCHEDA: 3 e 1", [2, 0]), ("SCHEDA: 9", []), ("SCHEDA: 0", []), ("CERCA: scheda madre 2 prezzo", []), ("NO", []), ("", []), (None, [])):
    chk(f"la scheda scelta: {detto!r}", smista.schede_scelte(detto, 3) == giuste, smista.schede_scelte(detto, 3))
da = time.perf_counter()
for f in ("a" * 600, "A " * 300, "via " * 150, "Via Roma " * 60, "1a" * 300, "signor " * 3000, "Verdolini " * 2000, "\"( " * 6000):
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
troppe = httpx.HTTPStatusError("429", request=httpx.Request("POST", "https://x"), response=httpx.Response(429, request=httpx.Request("POST", "https://x")))
detto, s = chiedi(FRASE, (0, troppe), (0, "CERCA: residenza estero AIRE Italia 2026"))
chk("se la prima rifiuta la seconda parte subito, senza aspettare il suo turno", cercate == ["residenza estero AIRE Italia 2026"] and s < 1.2, (cercate, viste, s))
detto, s = chiedi(FRASE, (9, "NO"), (9, "NO"))
chk("se sono lente tutte e due si risponde lo stesso", not cercate and "memoria" in detto and s < smista.TEMPO + 1.5, (cercate, detto, s))
viste.clear(); risposte.update(nvidia_nim=(9, "NO"), groq=(0, "NO")); quote_ai.azzera(); da = time.perf_counter()
detto = asyncio.run(ai_router._una_riga(smista.richiesta(FRASE, [], datetime(2026, 12, 23)), tempo=smista.TEMPO_CON_REGOLA))
s = time.perf_counter() - da
chk("se cosa cercare si sa gia' si aspetta meno, e la seconda (che ha poche risposte al giorno) non parte per niente", detto == "" and s < smista.TEMPO_CON_REGOLA + 0.5 and len(viste) == 1, (detto, s, viste))
detto, _ = chiedi(FRASE, (0, RuntimeError("giu'")), (0, RuntimeError("giu'")))
chk("se si rompono si risponde lo stesso", not cercate and "memoria" in detto, detto)
detto, _ = chiedi("ciao, come va oggi?")
chk("a un saluto non si chiede a nessuno", not viste and not cercate, viste)
detto, _ = chiedi("il capo mi può negare le ferie ad agosto?", (0, "CERCA: non deve servire"))
chk("se le regole lo sanno gia' non si chiede", not viste and len(cercate) == 1 and "ferie" in cercate[0], (viste, cercate))
detto, _ = chiedi("devo fare lo scontrino se vendo le mie collane?", (0, "CERCA: vendita gioielli fatti a mano privato scontrino Italia 2026"))
chk("se le regole ne sanno solo un pezzo si chiede", len(viste) == 1 and cercate == ["vendita gioielli fatti a mano privato scontrino Italia 2026"], (viste, cercate))
detto, _ = chiedi("devo fare lo scontrino se vendo le mie collane?", (0, RuntimeError("giu'")), (0, RuntimeError("giu'")))
chk("e se non risponde nessuno si cerca quel pezzo", len(cercate) == 1 and "scontrino" in cercate[0], cercate)
# Chi vive altrove: le leggi, gli uffici e i numeri italiani non sono i suoi (24/12/2026).
di_prima = ai_router.preferenze.ottieni
def altrove(**suoi):
    ai_router.preferenze.ottieni = lambda u: {**di_prima(u), **suoi}
for suoi, frase, italiane in (({"paese": "FR"}, "il capo mi può negare le ferie ad agosto?", False), ({"paese": "CH"}, FRASE, False), ({"paese": "FR"}, "ho visto un topo in cucina, come lo prendo?", False),
                              ({}, "Combien de jours de congés payés me sont dus la première année ?", False), ({"lingua_app": "de"}, FRASE, False),
                              ({"paese": "IT"}, FRASE, True), ({"paese": "it", "lingua_app": "en"}, "il capo mi può negare le ferie ad agosto?", True)):
    altrove(**suoi)
    chiedi(frase, (0, "CERCA: regola qualunque Italia 2026"))
    chk(f"{suoi}: {frase[:30]}… {'come sempre' if italiane else 'niente regole italiane'}", bool(viste or cercate or "Dal manuale" in accanto[-1]) is italiane, (viste, cercate, accanto[-1][-200:]))
ai_router.preferenze.ottieni = di_prima
TOPI = "ogni notte sento raschiare dentro il muro, che faccio?"
chiedi(TOPI, (0, "SCHEDA: 1"))
chk("sceglie una voce del manuale: va accanto alla domanda e non si cerca", len(viste) == 1 and not cercate and "Dal manuale di Jack" in accanto[-1] and accanto[-1].count("\n- ") == 1, (viste, cercate, accanto[-1][-300:]))
chk("la forma della risposta resta in fondo, dopo la voce", accanto[-1].startswith(TOPI) and accanto[-1].index("Dal manuale") > len(TOPI))
detto, _ = chiedi(TOPI, (0, "CERCA: topi nel muro rumori notte trappole"))
chk("cerca, e le sue parole ritrovano la voce: tutte e due", cercate == ["topi nel muro rumori notte trappole"] and "pagine davanti" in detto and any("lana di ferro" in a for a in accanto), (cercate, detto, accanto[-1][-200:]))
detto, _ = chiedi("il gatto mi ha graffiato il divano di pelle, come lo aggiusto?", (0, "CERCA: riparare graffi divano pelle"))
chk("cerca un'altra cosa: niente voce", cercate == ["riparare graffi divano pelle"] and not any("manuale" in a for a in accanto), (cercate, accanto[-1][-200:]))
# Le regole scritte a mano sanno solo un pezzo e l'AI dice che non serve: vale lei. Se dicono tutto valgono loro.
from app import regole  # noqa: E402
PEZZO, TUTTO = "devo fare lo scontrino se vendo le mie collane?", "quando si paga l'imu?"
chk("(una dice un pezzo, l'altra tutto)", regole.cosa_cercare(PEZZO) and not regole.basta(PEZZO) and regole.basta(TUTTO))
chiedi(PEZZO, (0, "NO"))
chk("un pezzo solo, e l'AI dice NO: non si cerca", len(viste) == 1 and not cercate, (viste, cercate))
chiedi(TOPI, (0, "NO"))
chk("dice NO: niente voce", "manuale" not in accanto[-1] and not cercate, accanto[-1][-200:])
chiedi(TOPI, (9, ""), (9, ""))
chk("se non risponde nessuno, la voce va accanto solo se somiglia abbastanza", "manuale" not in accanto[-1] and not cercate, accanto[-1][-200:])
# Se tace, a una domanda vanno accanto anche le prime due, come «forse»: chi risponde lo sa, e se non c'e' nessuna AI Jack non le dice «di sicuro» (24/12/2026).
prime = [{"nome": n, "sapere": f"si fa {n}."} for n in "abc"]
chk("le prime due, se somigliano un po'", manuale.forse_anche([(0.70, prime[0]), (0.63, prime[1]), (0.62, prime[2])], []) == prime[:2] and manuale.forse_anche([(0.80, prime[0]), (0.63, prime[1])], prime[:1]) == prime[1:2]
    and manuale.forse_anche([(0.66, prime[0]), (0.65, prime[1])], []) == [] == manuale.forse_anche([], []))
chk("e da sole solo quelle che somigliano davvero", manuale.da_sole([(0.70, prime[0]), (0.69, prime[1])]) == [] and manuale.da_sole([(0.80, prime[0]), (0.70, prime[1])]) == prime[:1] and manuale.da_sole([]) == [])
nota = manuale.testo(prime[:1], prime[1:2])
chk("la nota dice quali sono in forse", nota.index("- a:") < nota.index("Forse queste non c'entrano") < nota.index("- b:") and "Forse" not in manuale.testo(prime[:1]) and manuale.testo([], []) == "" and "- b:" in manuale.testo([], prime[1:2]), nota)
vere = [v for _, v in manuale._carica().voci[:2]]
chk("senza AI le schede in forse non si dicono", vere[0]["sapere"] in manuale.per_lui(manuale.testo(vere[:1], vere[1:])) and vere[1]["sapere"] not in manuale.per_lui(manuale.testo(vere[:1], vere[1:])) and manuale.per_lui(manuale.testo([], vere)) == "")
chiedi("ho visto un topo in cucina, come lo prendo?", (0, "CERCA: non deve servire"))
chk("la voce sicura non aspetta nessuno", not viste and not cercate and "lana di ferro" in accanto[-1], (viste, cercate))
# Nessuna AI libera per rispondere: se c'e' una scheda risponde lei, se no si dice come prima che e' tutto pieno.
con_riserve = ai_router._chiama_con_riserve
async def tutte_piene(*a, **k):
    raise ai_router.AIRouterError(ai_router.MESSAGGIO_TUTTI_PIENI, per_oggi=True)
ai_router._chiama_con_riserve = tutte_piene
for frase, svelta, altro in (("ho visto un topo in cucina, come lo prendo?", "NO", {}), (TOPI, "SCHEDA: 1", {}), ("ho visto un topo in cucina, come lo prendo?", "NO", {"vocale": True})):
    detto, _ = chiedi(frase, (0, svelta), **altro)
    chk(f"tutte piene, risponde la scheda: {frase[:30]}… {altro}", VOCI[0]["sapere"] in detto and "quello che so di sicuro" in detto and "manuale" not in detto
        and ("##" not in detto and "riscrivi" not in detto if altro else "## Topi in casa" in detto and "riscrivi tra qualche minuto" in detto), detto)
try:
    chk("tutte piene e nessuna scheda: lo si dice", not chiedi("mi racconti la storia di un pirata gentile?"))
except ai_router.AIRouterError as exc:
    chk("(con la frase di sempre)", "qualche minuto" in str(exc), exc)
ai_router._chiama_con_riserve = con_riserve
chk("chi chiede che cosa vuol dire una parola non riceve una scheda che non la nomina", not manuale.ne_parla(VOCI[0], "Che differenza c'è tra franchigia e scoperto?") and manuale.ne_parla(VOCI[0], "cosa sono le trappole?")
    and manuale.ne_parla(VOCI[1], "cos'è la candeggina?") and manuale.ne_parla(VOCI[0], TOPI) and manuale.per_lui(manuale.testo(VOCI[:1]), domanda="che vuol dire franchigia?") == "")
chk("senza schede non c'e' niente da dire", manuale.per_lui("") == "" and manuale.per_lui("[Dal manuale di Jack: niente]") == "")
# Una chat col PIN, o con un documento dentro: nessun'altra AI la legge prima.
chiedi(FRASE, (0, "CERCA: non deve servire"), conv_protetta=True)
chk("chat col PIN: non si chiede a nessuno", not viste and not cercate, (viste, cercate))
risposte.update(nvidia_nim=(0, "CERCA: non deve servire")); viste.clear(); cercate.clear()
asyncio.run(ai_router.chat_completion([_u("Leggi ![referto.pdf](/media/x/referto.pdf)"), _j("È una visita.")], FRASE, username=""))
chk("chat con un allegato: non si chiede a nessuno", not viste and not cercate, (viste, cercate))
# A voce, quelle chat vanno solo a chi non addestra coi testi.
from app import voce_veloce  # noqa: E402
detti = []
async def voce_finta(history, messaggio, *a, riservati=False, **k):
    detti.append(riservati)
    return "Va bene."
voce_veloce.rispondi = voce_finta
asyncio.run(ai_router.chat_completion([], "e poi che succede?", username="", vocale=True))
asyncio.run(ai_router.chat_completion([], "e poi che succede?", username="", vocale=True, conv_protetta=True))
asyncio.run(ai_router.chat_completion([_u("Leggi ![referto.pdf](/media/x/referto.pdf)"), _j("È una visita.")], "e poi che succede?", username="", vocale=True))
asyncio.run(ai_router.chat_completion([_u("che dice la posta?"), {**_j("Il pacco arriva martedì."), "riservato": True}], "e poi che succede?", username="", vocale=True))
chk("a voce: PIN, allegati e posta solo a chi non addestra", detti == [False, True, True, True], detti)
# «Quando suona Ultimo a Roma?» si cerca, anche con le note dell'app in mezzo; «come suona questa mail?» no, e le parole della mail non escono (30/12/2026).
NOTA_APP = ("QUADERNO DI LAVORO (nota automatica dell'app: tienilo a mente, non citarlo all'utente).\nObiettivo: quando suona Ultimo a Roma e quanto costano i biglietti?\n✗ ricerca_web(query=Ultimo concerto Roma 2026 data bigliett…) → Errore: la ricerca sul web adesso non funziona. "
            "Se ti serve ancora, riprova tu: io ho gia' provato due volte, mi fermo e aspetto.")
MAIL_SUA = "Ciao Fulvio, ti scrivo perche' soffro di depressione da mesi e prendo un farmaco che mi fa dormire male; ho paura di perdere il lavoro e vorrei chiederti di aiutarmi a parlarne con il capo, grazie di cuore."
for atteso, ricerca, chiesto, storia in (
        (False, "Ultimo Roma concerto 2026 data prezzo biglietti", "quando suona Ultimo a Roma e quanto costano i biglietti?", [NOTA_APP]), (False, "Ultimo Roma concerto 2026 data prezzo biglietti", "quando suona Ultimo a Roma e quanto costano i biglietti?", []),
        (True, "mail depressione farmaco lavoro capo", "come suona questa mail?", [MAIL_SUA]), (True, "mail depressione farmaco lavoro capo", "correggila", [MAIL_SUA, NOTA_APP]), (True, "mail depressione farmaco lavoro capo", "suona bene?", [MAIL_SUA]),
        (False, "Verdolini orari concerto Lecce", "a che ora suona il gruppo Verdolini stasera a Lecce?", [NOTA_APP])):
    chk(f"parole prese dal suo testo: {'si' if atteso else 'no'}, «{chiesto}»", bool(smista.dal_suo_testo(ricerca, chiesto, [_u(x) for x in storia])) == atteso)
# Come comportarsi con qualcuno non si cerca: arrivavano articoli e prezzi dei voli (31/12/2026).
for si, parole in ((True, "relazione a distanza consigli Italia 2026"), (True, "come comunicare con chi non risponde"), (True, "gelosia nella coppia consigli"), (False, "comunicare con INPS cassetto"),
                   (False, "visto relazione a distanza coppia"), (False, "gelosia fratellino neonato"), (False, "rapporto a distanza lavoro"), (False, "terapia crisi di coppia costo"), (False, "scadenza bollo auto"), (False, "")):
    chk(f"fra persone: {parole}", smista.fra_persone(parole) == si)
smista.ACCESO = False
chiedi(TOPI)
chk("spento: niente AI", not viste, viste)
detto, _ = chiedi(FRASE, (0, "CERCA: trasferimento Belgio residenza"))
chk("spento non si chiede", not viste and not cercate, viste)
print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
