"""Jack rilegge una risposta gia' data e la corregge solo se l'errore e' confermato (app/ricontrollo.py, 23/12/2026): che cosa si capisce da quello che dicono
le AI, come si cambiano i pezzi senza rovinare il resto, e il giro intero con AI e ricerca finte. Niente rete."""
import asyncio, os, pathlib, sys, time
from datetime import datetime
os.environ.update(SECRET_KEY="k", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import ricontrollo as R  # noqa: E402

ok = True
def chk(cosa, vero, extra=""):
    global ok
    if not vero:
        print("NO ", cosa, repr(extra)[:500])
    ok &= bool(vero)

# --- che cosa dice chi rilegge
for detto in ("OK", "ok.", "**OK**", "", None, "OK, va tutto bene. ERRORE nessuno trovato in questa risposta.", "Mi sembra giusta, non vedo problemi."):
    chk(f"va bene: {detto!r}", R.leggi_verdetto(detto) is None, R.leggi_verdetto(detto))
e = R.leggi_verdetto("ERRORE (sicuro 9 su 10): la pasta fresca all'uovo dura due giorni in frigo, non una settimana.\nCERCA: pasta fresca uovo conservazione frigorifero giorni")
chk("un errore, quanto e' sicura, che cosa cercare", e == R.Errore(9, "la pasta fresca all'uovo dura due giorni in frigo, non una settimana.", "pasta fresca uovo conservazione frigorifero giorni"), e)
e = R.leggi_verdetto("**ERRORE** (sicura 10/10) – il totale è 84, non 94.\n**CERCA:** NIENTE")
chk("con gli asterischi, e niente da cercare", e and e.sicura == 10 and e.cosa.startswith("il totale è 84") and e.cerca == "", e)
for detto in ("ERRORE (9 su 10): il totale è 84, non 94.", "ERRORE 9/10: il totale è 84, non 94.", "**ERRORE (9 su 10):** il totale è 84, non 94.", "ERRORE (sicuro al 9 su 10) il totale è 84, non 94.",
              "ERRORE (sicurezza: 9/10) - il totale è 84, non 94."):
    e = R.leggi_verdetto(detto)
    chk(f"il voto anche senza «sicuro»: {detto}", e == R.Errore(9, "il totale è 84, non 94.", ""), e)
e = R.leggi_verdetto("ERRORE: 9 su 10 dentisti non lo dicono, è una pubblicità inventata.")
chk("un numero che non e' il voto", e and e.sicura == 7 and e.cosa.startswith("9 su 10 dentisti"), e)
e = R.leggi_verdetto("ERRORE: manca la cosa piu' importante, cioè chiudere l'acqua.")
chk("senza il voto: non abbastanza sicura", e and e.sicura < R.ABBASTANZA_SICURA, e)
chk("troppo corto per essere un errore", R.leggi_verdetto("ERRORE (sicuro 9 su 10): boh") is None)

# --- si cambiano solo i pezzi indicati
T = "Il risotto avanzato si conserva così:\n\n- **In frigo**: fino a **una settimana**, in un contenitore chiuso.\n- In freezer: tre mesi.\n\nPrima di mangiarlo scaldalo bene."
def pezzi(*coppie):
    return "\n".join(f"TOGLI: {a}\nMETTI: {b}" for a, b in coppie)
r = R.applica(T, pezzi(("- **In frigo**: fino a **una settimana**, in un contenitore chiuso.", "- **In frigo**: al massimo **due giorni**, in un contenitore chiuso.")))
chk("copiato uguale", r == T.replace("fino a **una settimana**", "al massimo **due giorni**"), r)
r = R.applica(T, pezzi(("In frigo: fino a una settimana, in un contenitore chiuso.", "In frigo: al massimo due giorni, in un contenitore chiuso.")))
chk("copiato senza asterischi", "- In frigo: al massimo due giorni, in un contenitore chiuso.\n- In freezer" in r and "**" not in r, r)
r = R.applica(T, pezzi(("In frigo: fino a una settimana, in un contenitore chiuso.", "**In frigo**: al massimo **due giorni**, in un contenitore chiuso.")))
chk("il grassetto resta pari", "- **In frigo**: al massimo **due giorni**, in un contenitore chiuso.\n- In freezer" in r, r)
r = R.applica(T, pezzi(("una settimana", "**due giorni**")))
chk("niente asterischi doppi", "fino a **due giorni**, in" in r, r)
r = R.applica(T, pezzi(("«una settimana»", "«due giorni»")))
chk("tra virgolette", "fino a **due giorni**, in" in r, r)
r = R.applica("La multa si paga entro 60 giorni.\nCon lo sconto entro 5 giorni.", pezzi(("La multa si paga  entro 60 giorni", "La multa si paga entro 90 giorni.")))
chk("il punto non si raddoppia", r == "La multa si paga entro 90 giorni.\nCon lo sconto entro 5 giorni.", r)
r = R.applica(T, pezzi(("- In freezer: tre mesi.", "")))
chk("un pezzo solo tolto non lascia un trattino vuoto", "freezer" not in r and "\n-\n" not in r and "\n\n\n" not in r and r.endswith("scaldalo bene."), r)
chk("due pezzi", R.applica(T, pezzi(("tre mesi", "due mesi"), ("Prima di mangiarlo scaldalo bene.", "Prima di mangiarlo va scaldato bene."))) == T.replace("tre mesi", "due mesi").replace("scaldalo", "va scaldato"))
chk("un pezzo che non c'e': niente", R.applica(T, pezzi(("tre mesi", "due mesi"), ("il risotto va buttato subito dopo cena", "x"))) is None)
# Numeri e parole contano interi, e se il pezzo c'e' due volte non si sa quale fosse quella sbagliata (24/12/2026).
G = "Il tappeto lavato in acqua ci mette 15 ore ad asciugare.\nSteso in piedi ne bastano **5 ore**, o 1,5 ore col ventilatore."
chk("«5 ore» non e' dentro «15 ore» ne' dentro «1,5 ore»", R.applica(G, pezzi(("5 ore", "8 ore"))) == G.replace("**5 ore**", "**8 ore**"), R.applica(G, pezzi(("5 ore", "8 ore"))))
chk("lo stesso pezzo due volte: niente", R.applica("Il basilico si innaffia ogni 2 giorni.\nIl rosmarino ogni 2 giorni.", pezzi(("ogni 2 giorni", "ogni 10 giorni"))) is None)
Y = "Il file:\n```yaml\nspesa:\n  -\n    nome: pane\n\n\n  1.\n    x: 2 ** 3\n```\nVa bene fino a 5 righe."
chk("il codice resta com'e', anche coi trattini da soli e gli asterischi", R.applica(Y, pezzi(("fino a 5 righe", "fino a 50 righe"))) == Y.replace("5 righe", "50 righe"), R.applica(Y, pezzi(("fino a 5 righe", "fino a 50 righe"))))
chk("e nel codice gli asterischi non sono grassetti", "x: 2 ** 4\n" in (R.applica(Y, pezzi(("x: 2 ** 3", "x: 2 ** 4"))) or ""), R.applica(Y, pezzi(("x: 2 ** 3", "x: 2 ** 4"))))
chk("nessun pezzo: niente", R.applica(T, "va cambiata la durata") is None and R.applica(T, "") is None and R.applica(T, None) is None)
chk("TUTTO: la risposta nuova", R.applica(T, "TOGLI: TUTTO\nMETTI: In frigo dura due giorni.\n\nPoi va buttato.") == "In frigo dura due giorni.\n\nPoi va buttato.")

# «Tutto il resto della risposta resta com'è» lo dice a noi, non a chi legge (24/12/2026)
r = R.applica(T, "TOGLI: Prima di mangiarlo scaldalo bene.\nMETTI: Prima di mangiarlo va scaldato bene.\n\nTutto il resto della risposta resta com’è.")
chk("la nota di chi corregge non finisce nella risposta", r == T.replace("scaldalo", "va scaldato"), r)
D = "Il contratto finisce a marzo.\nIl resto delle clausole resta uguale."
r = R.applica(D, "TOGLI: Il contratto finisce a marzo.\nMETTI: Il contratto finisce ad aprile.\nIl resto delle clausole resta uguale.")
chk("ma se era gia' una frase della risposta non si tocca", r and "aprile" in r and "resta uguale" in r, r)

# --- il giudizio
def giudizio(decisione, cosa="Il risotto in frigo dura due giorni, non una settimana.", cambi=(("fino a **una settimana**", "al massimo **due giorni**"),)):
    return f"Le pagine parlano di uno o due giorni.\nDECISIONE: {decisione}\nCOSA: {cosa}\n{pezzi(*cambi)}"
r = R.leggi_correzione(T, giudizio("B"))
chk("confermato: la risposta cambia e si dice che cosa", r and "al massimo **due giorni**" in r.risposta and r.cosa == "il risotto in frigo dura due giorni, non una settimana.", r)
chk("in cima c'e' scritto", R.con_l_avviso(r).startswith("> **Ho ricontrollato e mi correggo:** il risotto in frigo dura due giorni, non una settimana.\n\nIl risotto avanzato"), R.con_l_avviso(r))
chk("una virgoletta rimasta sola sparisce", R.leggi_correzione(T, giudizio("B", "2/3 fa 8/12, non 4/12: il totale è 15/12».")).cosa == "2/3 fa 8/12, non 4/12: il totale è 15/12.")
chk("quelle in coppia restano", "«a»" in R.leggi_correzione(T, giudizio("B", "Davanti a «a» non ci va l'acca, non il contrario.")).cosa)
chk("un nome resta maiuscolo", R.leggi_correzione(T, giudizio("B", "Roma è più a sud di Firenze, non più a nord.")).cosa.startswith("Roma"))
chk("e «L'uovo» diventa «l'uovo»", R.leggi_correzione(T, giudizio("B", "L'uovo sodo dura una settimana, non un mese.")).cosa.startswith("l'uovo"))
for perche, detto in (("ha ragione la risposta", giudizio("A")), ("non si sa", giudizio("NON SI SA")), ("manca che cosa cambia", "DECISIONE: B\n" + pezzi(("tre mesi", "due mesi"))), ("niente", ""), ("niente", None),
                      ("la correzione non cambia niente", giudizio("B", cambi=(("tre mesi", "tre mesi"),))), ("un pezzo non si trova", giudizio("B", cambi=(("dieci anni e mezzo", "due"),))),
                      ("ci ha ripensato", giudizio("B") + "\nDECISIONE: A")):
    chk(f"resta com'e': {perche}", R.leggi_correzione(T, detto) is None, R.leggi_correzione(T, detto))
lunga = T + "\n\n" + "Un consiglio utile per la dispensa di casa. " * 60
chk("mai tagliare mezza risposta", R.leggi_correzione(lunga, "DECISIONE: B\nCOSA: il risotto in frigo dura due giorni.\nTOGLI: TUTTO\nMETTI: Due giorni.") is None)

# --- il giro intero
ADESSO = datetime(2026, 12, 23, 21, 0)
def giro(primo, secondo=None, risposta=T, pagine="Pagina: il risotto cotto si conserva 1-2 giorni.", con_ricerca=True):
    viste, cercate = [], []
    async def chiama(messaggi, pensa):
        viste.append((messaggi, pensa))
        detto = primo if len(viste) == 1 else secondo
        if isinstance(detto, BaseException):
            raise detto
        return detto
    async def cerca(parole):
        cercate.append(parole)
        return pagine
    return asyncio.run(R.ricontrolla("quanto dura il risotto avanzato?", "", risposta, "Nota: oggi è mercoledì.", chiama, cerca if con_ricerca else None, ADESSO)), viste, cercate
ERR = "ERRORE (sicuro 9 su 10): in frigo il risotto dura uno o due giorni, non una settimana.\nCERCA: risotto cotto conservazione frigorifero giorni"
r, viste, cercate = giro("OK")
chk("tutto bene: una chiamata sola e niente cambia", r is None and len(viste) == 1 and not cercate)
chk("chi rilegge sa che giorno e', la domanda, la risposta e le note", all(x in str(viste[0][0]) for x in ("mercoledi' 23 dicembre 2026", "quanto dura il risotto avanzato?", "una settimana", "oggi è mercoledì")) and viste[0][1] is True)
r, viste, cercate = giro(ERR, giudizio("B"))
chk("confermato", r and "due giorni" in r.risposta and len(viste) == 2 and cercate == ["risotto cotto conservazione frigorifero giorni"], (r, cercate))
chk("chi giudica ha le pagine e l'accusa", "si conserva 1-2 giorni" in str(viste[1][0]) and "IL REVISORE (B) DICE: in frigo il risotto" in str(viste[1][0]))
r, viste, cercate = giro(ERR.replace("9 su 10", "6 su 10"), giudizio("B"))
chk("poco sicuro: non si va avanti", r is None and len(viste) == 1 and not cercate)
r, viste, cercate = giro(ERR.replace("risotto cotto conservazione frigorifero giorni", "NIENTE"), giudizio("B"))
chk("un conto non si cerca sul web", r and not cercate)
r, viste, cercate = giro(ERR, giudizio("B"), con_ricerca=False)
chk("senza ricerca (cose private): si giudica lo stesso", r and not cercate and "PAGINE WEB" not in str(viste[1][0]))
chk("smentito", giro(ERR, giudizio("A"))[0] is None)
chk("chi rilegge non risponde: la risposta resta", giro(RuntimeError("giu'"))[0] is None and giro(ERR, RuntimeError("giu'"))[0] is None)
try:
    giro(asyncio.CancelledError())
    chk("annullata: si ferma davvero", False)
except asyncio.CancelledError:
    pass
B = "\n\n```scelta\nVuoi una ricetta per usarlo?\n- Sì, gli arancini\n- No, va bene così\n```\n\n```suggerimenti\nCome lo congelo?\nE il sugo?\n```"
r, viste, _ = giro(ERR, giudizio("B"), risposta=T + B)
chk("i pulsanti in fondo restano, e chi rilegge non li vede", r and r.risposta.endswith(B) and "arancini" not in str(viste), r)
chk("troppo corta o troppo lunga: non si rilegge", not giro("OK", risposta="Prego!")[1] and not giro("OK", risposta="parola " * 2000)[1])

# --- svelto anche coi testi storti (una volta «copiato quasi uguale» faceva provare miliardi di strade)
da = time.perf_counter()
quasi = "la caldaia va controllata ogni anno da un tecnico " * 30
R.applica(quasi + "fine", pezzi((quasi + "inizio", "x")))
R.applica("a " * 4000, pezzi(("a " * 390 + "b", "x")))
for f in ("TOGLI: a\n" * 1500, "\n" * 8000 + "```scelta", "* " * 4000, "ERRORE " * 1500, "**" * 3000):
    R.applica(f, f); R.leggi_verdetto(f); R.leggi_correzione(f, f); R._PULSANTI.search(f[:9000])
chk("svelto anche coi testi strani", time.perf_counter() - da < 2, time.perf_counter() - da)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
