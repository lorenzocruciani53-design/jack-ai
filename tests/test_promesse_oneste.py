"""Foto «di qualita'» e video: si promettono e si contano solo quando ci sono davvero (modello acceso).
Senza, Jack non dice «finite quelle di qualita'» e le pagine non parlano di video. E il sito: i numeri della pagina
Piani sono quelli che l'app applica davvero, e nessuna pagina parla di funzioni tolte o si vanta. Nessuna chiamata vera."""
import os, sys, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(JACK_APERTO="1", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", DATI_LOCALI="", SECRET_KEY="t", POLLINATIONS_API_KEY="",
                  DATI_LOCALI_DIR=tempfile.mkdtemp())
for k in [k for k in os.environ if k.startswith(("FOTO_MODELLO_", "VIDEO_MODELLO_"))] + ["POLLINATIONS_VIDEO_MODEL"]:
    os.environ.pop(k, None)
from fastapi.testclient import TestClient
from app import main, users, piani, ai_router, config, preferenze

ok = True
def chk(nome, cond, dettaglio=""):
    global ok
    ok = ok and bool(cond)
    print(("OK  " if cond else "FAIL"), nome, "" if cond else dettaglio)

config.POLLINATIONS_API_KEY = ""
users.registra("ada", "ada@example.com", "password123", confermata=True)
import in_prova; in_prova.account("ada")  # la sua prova era gia' in corso  # noqa: E402,E702
chk("ada e' in prova Plus", piani.piano_di("ada") == "plus")
chk("senza modello migliore le foto di qualita' non ci sono", not piani.foto_qualita_attive())
prenotazioni = [piani.prenota_foto("ada") for _ in range(25)]
chk("nessuna foto conta come «di qualita'» e nessun avviso «finite quelle di qualita'»",
    not any(p["in_qualita"] or p["nota"] for p in prenotazioni), [p for p in prenotazioni if p["nota"]][:1])
m = piani.uso_media("ada")
chk("la pagina Piano non promette livelli di qualita'", not m["foto_qualita_attive"] and not m["crediti_foto_top"])
testo = ai_router.novita_per("quante foto posso fare col piano plus?")
chk("Jack sa che le foto sono tutte della stessa qualita'", "stessa qualita'" in testo and "{{" not in testo and "in alta qualita'" not in testo, testo[-600:])
chk("...e che i video per ora non ci sono", "non li crea" in testo)
termini = TestClient(main.app).get("/termini").text
chk("i Termini non promettono video spenti", "immagini e video" not in termini and "{{" not in termini)

# Con il modello top acceso le foto top tornano: in prova no (costano), e Jack lo dice com'e'.
config.POLLINATIONS_API_KEY = "finta"
os.environ["FOTO_MODELLO_TOP"] = "modello-migliore"
preferenze.aggiorna_interni("ada", lambda d: d.pop("_uso_media", None))
chk("con il modello acceso le foto top ci sono", piani.foto_qualita_attive())
p = piani.prenota_foto("ada")
chk("in prova la foto e' standard, e lo si dice una volta", not p["in_qualita"] and not p["modello"] and p["nota"], p)
modifica = piani.prenota_foto("ada", True)
chk("foto modificate e opere per Paint: standard, senza avvisi", not modifica["in_qualita"] and not modifica["nota"])
testo = ai_router.novita_per("quante foto posso fare col piano plus?")
chk("e Jack lo dice", "TOP" in testo and "uso del piano" in testo, testo[-600:])

# Il sito (22/12/2026). Tutto acceso e tutto spento: la verita' non dipende dalle chiavi.
import html, re
from app import credito, crediti, lavori, rotte_scarica, squadra, voce
sito, nomi_interruttori = TestClient(main.app), tuple(rotte_scarica.interruttori())
pulito = lambda t: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", " ", t, flags=re.S))))
# Tolte il 19 dicembre (o mai esistite), nomi vecchi delle voci, vanti, e frasi che dicevano il contrario di com'e'
MAI = ("Registra una riunione", "Registra la riunione", "Interprete", "odalità guida", "Riunioni e guida", "Jack guarda dal vivo", "Secondo parere",
       "Jack per la famiglia", "WhatsApp in un colpo", "Il computer, per tutti", "Miele", "Brezza", "Vulcano", "come una banca", "Un sito in un minuto", "senza permessi",
       "Prima di creare o cambiare qualcosa te lo chiede", "100 messaggi al giorno al meglio", "Impostazioni → Dispositivi", "piu'", "perche'", "puo'", "cosi'", "perchè", "poichè")
for acceso in (False, True):
    rotte_scarica.interruttori = lambda: dict.fromkeys(nomi_interruttori, acceso)
    pagine = {ind: sito.get(ind).text for ind in ("/scopri", *(f"/scopri/{x}" for x in rotte_scarica.PAGINE_SITO), "/scarica")}
    male = [(ind, x) for ind, t in pagine.items() for x in MAI if x in pulito(t)]
    chk(f"sito, tutto {'acceso' if acceso else 'spento'}: niente funzioni tolte, vanti o accenti sbagliati", not male, male)
    piani_html = pagine["/scopri/piani"]
    righe = {}
    for r in re.findall(r"<tr.*?</tr>", piani_html[piani_html.index("<table"):piani_html.index("</table>")], re.S):
        celle = [pulito(x).strip() for x in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)]
        righe[celle[0]] = celle[1:]
    a_gradini = crediti.CREDITI["gratis_gradini"]   # con tutto acceso vale il Gratis a gradini
    settimana = [(a_gradini if acceso and x == "gratis" else crediti.CREDITI[x])["settimana"] for x in piani.ORDINE]
    punti = lambda n: f"{n:,}".replace(",", ".")
    volte = lambda n: f"{n / settimana[1]:.1f}".replace(".", ",") + " volte Plus"
    vere = {"Messaggi a settimana": [punti(settimana[0]), punti(settimana[1]), volte(settimana[2]), volte(settimana[3])],
            "Foto al giorno": [punti(piani.FOTO[x]["al_giorno"]) for x in piani.ORDINE],
            "Allegati al giorno": [punti(piani.ALLEGATI[x]["al_giorno"]) for x in piani.ORDINE],
            "Audio lunghi fino a": [{60: "1 ora"}.get(piani.ALLEGATI[x]["audio_minuti"], f"{piani.ALLEGATI[x]['audio_minuti']} minuti") for x in piani.ORDINE],
            **({"Spazio per i tuoi file": [f"{piani.ALLEGATI[x]['spazio_gb']} GB" for x in piani.ORDINE]} if acceso
               else {"Peso di ogni file, fino a": [f"{piani.SENZA_ARCHIVIO_MB} MB"] * 4}),  # senza archivio lo spazio non c'e': non si promette
            "Lavori in sottofondo": [f"{lavori.MAX_ATTIVI_GRATIS} alla volta"] + [f"{n} insieme" for n in (lavori.MAX_ATTIVI_PER_UTENTE, lavori.MAX_ATTIVI_PIANO["pro"], lavori.MAX_ATTIVI_PIANO["max"])]}
    chk("la tabella dei piani ha i numeri dell'app", all(righe.get(k) == v for k, v in vere.items()), {k: (righe.get(k), v) for k, v in vere.items() if righe.get(k) != v})
    chk("lo spazio dei piani e' promesso solo se c'e' l'archivio", (" GB per i tuoi file" in piani_html) == ("Spazio per i tuoi file" in righe) == acceso)
    t = pulito(piani_html)
    gratis = crediti.CREDITI["gratis"]
    attese = (f"Circa {a_gradini['settimana']} messaggi semplici a settimana, fino a {a_gradini['batteria']} ogni {a_gradini['ore']} ore" if acceso
              else f"Fino a {gratis['giorno']} messaggi al giorno, i primi {crediti.SOGLIA_RISERVE_GRATIS} al meglio", f"uno di poche ore ({crediti.CREDITI['plus']['ore']} con {'Gratis e ' if acceso else ''}Plus, {crediti.CREDITI['pro']['ore']} con Pro), che si ricarica da solo",
              f"{credito.euro(credito.LISTINO['sito'])} un sito, {credito.euro(credito.LISTINO['app'])} un'app" if acceso else "Per ora sono gratis per tutti", "Inizia gratis, senza carta. Poi scegli tu" if acceso else "intanto inizi gratis, senza carta", f"{len(voce.VOCI)} voci",
              f"{squadra.MANI['plus']} mani", f"{squadra.MANI['pro']} mani", f"{squadra.MANI['max']} mani", *(f"{piani.PREZZI[x] // 100} €" for x in piani.ORDINE))
    chk("e anche le frasi: messaggi, ore, prezzi dei lavori, prova, voci, mani e prezzi", all(x in t for x in attese), [x for x in attese if x not in t])
rotte_scarica.interruttori = lambda: dict.fromkeys(nomi_interruttori, False)
# Le registrazioni si mandano (col «+»), non c'e' un pulsante che registra; i minuti sono quelli veri
aiuto = pulito(sito.get("/scopri/aiuto").text)
minuti = piani.ALLEGATI["gratis"]["audio_minuti"]
chk("le riunioni: si registra col telefono e si manda l'audio, coi minuti veri", "manda l'audio a Jack col «+»" in aiuto and f"Fino a {minuti} minuti con Gratis" in aiuto)
disegno = (pathlib.Path(main.__file__).parents[1] / "static" / "sito-paint.js").read_text(encoding="utf-8")
chk("la scena di Paint non mostra la modalita' guida, tolta il 19/12", "odalità guida" not in disegno)
# La pagina Novita': voci vere, senza doppioni, e quelle che servono ci sono
novita = sito.get("/scopri/novita").text
titoli = [html.unescape(x) for x in re.findall(r"<h3>(.*?)</h3>", novita)]
chk("le novita' sono tante, senza doppioni", len(titoli) > 50 and len(titoli) == len(set(titoli)), len(titoli))
chk("e ci sono quelle che contano", {"Tutto sulla chat, dal suo titolo", "Un comando e il PC lo fa subito", "Due chat una accanto all'altra", "Fatti interrogare da Jack"} <= set(titoli),
    {"Tutto sulla chat, dal suo titolo", "Un comando e il PC lo fa subito", "Due chat una accanto all'altra", "Fatti interrogare da Jack"} - set(titoli))
print("TUTTO OK" if ok else "QUALCOSA NON VA")
