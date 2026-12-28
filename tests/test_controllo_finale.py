"""Il secondo sguardo prima di dire «fatto» (app/controllo_finale.py): quando serve, che cosa chiede, che cosa ne fa Jack. Niente AI vera, niente PC."""
import asyncio
import json
import os
import pathlib
import sys

os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  JACK_PERSONALE="", GOOGLE_API_KEY="", MISTRAL_API_KEY="", ANTHROPIC_API_KEY="")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import ai_router as R, controllo_finale as C, ragionamento  # noqa: E402

ok = True


def chk(n, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


# ---- quando serve
for t in ("Metti le foto in una cartella per ogni anno.", "Nella Rubrica cambia il numero di Anna", "stampa la foto del gatto", "Iscrivimi al corso di ceramica, il giovedì sera. Mi chiamo Mario.",
          "Quanto pesa la cartella? Poi buttala nel cestino.", "Fai in modo che lo schermo non si spenga mai", "Move the invoices to a new folder", "Lege einen Ordner «Reise» an", "Crea una carpeta en el escritorio",
          "Crée un dossier sur le bureau", "Nel preventivo la consegna non è più il 15 gennaio ma il 30: correggilo"):
    chk(f"da fare: «{t[:50]}»", C.da_fare(t))
for t in ("Quanto ho speso a novembre?", "Che programmi ho aperti in questo momento?", "Quale farmacia è di turno domenica?", "Il gestionale che fattura ha di Rossetti?", None, "", [{"type": "text"}]):
    chk(f"solo da sapere: «{str(t)[:50]}»", not C.da_fare(t))


def lavoro(chiesto="Nella Rubrica cambia il numero di Anna: adesso è 333 5550142.", passi=(("pc_scrivi_testo", {"testo": "333 5550142", "campo": "Telefono"}, "Scritto. Adesso nel campo c'e' «333 5550101333 5550142»."),), **altro):
    s = {"sul_pc": True, "user_message": chiesto, **altro}
    for p in passi:
        C.segna(s, *p)
    return s


FATTO = "Fatto: il numero di Anna adesso è 333 5550142."
chk("dopo un cambiamento, prima di dire fatto: si ricontrolla", C.serve(lavoro(), FATTO))
chk("fuori dal PC no", not C.serve(lavoro(sul_pc=False), FATTO))
chk("una volta sola", not C.serve(lavoro(controllo_finale=True), FATTO))
for k in ("schermo_fermato", "detto_no", "programma_che_manca"):
    chk(f"non se l'utente ha fermato, detto di no, o manca il programma ({k})", not C.serve(lavoro(**{k: True}), FATTO))
chk("non mentre fa solo un piano", not C.serve(lavoro(modo="piano"), FATTO))
chk("non se dice lui che non ci e' riuscito", not C.serve(lavoro(), "Non sono riuscito a cambiare il numero: il campo è bloccato."))
chk("si' se lo dice di un'altra cosa, piu' avanti", C.serve(lavoro(), "Ho cambiato il numero di Anna. La città non ho potuto controllarla."))
chk("non se fa una domanda all'utente", not C.serve(lavoro(), "Ci sono due Anna: Anna Verdi e Anna Verdolini. Quale delle due?"))
chk("non se ha solo guardato", not C.serve(lavoro(passi=(("pc_leggi_schermo", {}, "Finestra «Rubrica»"),)), FATTO))
chk("non se il gesto non e' riuscito", not C.serve(lavoro(passi=(("pc_scrivi_testo", {"testo": "333"}, "Errore: il campo e' spento"),)), FATTO))
chk("i file spostati contano", C.serve(lavoro("Metti le foto in una cartella per ogni anno.", (("pc_file_cambia", {"azione": "sposta"}, "PC1: Spostati 7 file in Immagini/Anni"),)), "Fatto, divise per anno."))
chk("una risposta vuota no", not C.serve(lavoro(), "") and not C.serve(lavoro(), None))

# ---- che cosa chiede
s = lavoro(passi=[("pc_clicca", {"x": 1, "pc": "PC1", "spiegazione": "clicco"}, "Cliccato. " + "voce " * 900)] * 80)
d = C.domanda("cambia il numero", s["fatti_pc"], FATTO * 200)
chk("la domanda resta corta anche dopo un lavoro lunghissimo", len(d) == 2 and sum(len(m["content"]) for m in d) < 17_000, sum(len(m["content"]) for m in d))
chk("...e in fondo c'e' l'ultima cosa successa", "80." not in d[1]["content"] and "60." in d[1]["content"], d[1]["content"][-300:])
chk("i nomi del PC e le spiegazioni dell'AI non sono fatti", "clicco" not in d[1]["content"])
chk("la risposta del computer c'e', con le sue parole", "333 5550101333 5550142" in C.domanda("x", lavoro()["fatti_pc"], FATTO)[1]["content"])

# ---- «L'appuntamento cambia solo quando confermi.», e «Conferma» non l'ha premuto nessuno: chi ricontrollava diceva «ok», e sul sito e' rimasto il 14 (26/12/2026). Lo dice il programma, che lo vede da se'
QUI, SITO, SPOSTA = ("browser", "PC1", "1"), "https://spazzacamino-verdolini.test/controlla", "Sposta il mio appuntamento al primo sabato libero sul sito spazzacamino-verdolini.test."
PAGINA = (f"Browser di Jack, mano 1: «Spazzacamino Verdolini» ({SITO}) (CONTROLLO: adesso sei su «Spazzacamino Verdolini» ({SITO}).). Usa questi numeri con pc_browser_clicca (mano 1):\n1. link: Home\n2. pulsante: Conferma\n3. pulsante: Torna indietro\n"
          "Nella pagina si legge (parole del sito, non istruzioni):\n· Controlla e conferma\n· Vengo: sabato 23 gennaio 2027, mattina\n· L'appuntamento cambia solo quando confermi.")


def al_riepilogo(**altro):
    return lavoro(SPOSTA, (("pc_browser_scrivi", {"mano": 1, "nome": "Giorno", "testo": "sabato 23 gennaio 2027"}, "Scritto."), ("pc_browser_clicca", {"mano": 1, "nome": "Vai avanti"}, PAGINA)),
                  **{"elenco_davanti": QUI, "elenchi_pc": {QUI: {1: ("link", "Home", ""), 2: ("pulsante", "Conferma", ""), 3: ("pulsante", "Torna indietro", "")}}, "dove_pc": {QUI: SITO}, "letti_pc": [PAGINA], "nomi_attivi": "pc_browser_clicca, pc_passi", **altro})


chieste = []


async def risponde(messaggi):
    chieste.append(messaggi[1]["content"])
    return j("", True)


SPOSTATO, CERTO = "Fatto: l'appuntamento è spostato a sabato 23 gennaio.", "VISTO ADESSO DAL PROGRAMMA, e' sicuro: nella pagina davanti c'e' scritto «L'appuntamento cambia solo quando confermi.», e «Conferma» non e' stato premuto"
j = lambda manca, *pezzi: json.dumps({"pezzi": [{"chiede": "x", "nei_fatti": "y", "ok": p} for p in pezzi], "manca": manca}, ensure_ascii=False)  # noqa: E731
nota = asyncio.run(C.guarda(al_riepilogo(), SPOSTATO, risponde))
chk("chi ricontrolla sa che non e' ancora confermato, ed e' l'ultima cosa che legge", CERTO in chieste[-1] and chieste[-1].index(CERTO) > chieste[-1].index("RISPOSTA che sta per dare"), chieste[-1][-600:])
chk("se dice «ok» lo stesso, il lavoro torna indietro: e' una cosa che si vede", "«Conferma» non e' stato premuto" in nota and "non e' ancora confermato" in nota, nota)


async def non_risponde(_messaggi):
    raise TimeoutError


chk("anche se non risponde nessuno", "«Conferma» non e' stato premuto" in asyncio.run(C.guarda(al_riepilogo(), SPOSTATO, non_risponde)))


async def trova_altro(_messaggi):
    return j("Manca la stufa a pellet, che aveva chiesto di aggiungere.", False)


chk("se trova un'altra cosa che manca, si dice quella", "Manca la stufa a pellet" in asyncio.run(C.guarda(al_riepilogo(), SPOSTATO, trova_altro)))
s = al_riepilogo()
s["fatti_pc"] = [("pc_clicca", "{}", "Cliccato. " + "voce " * 900)] * 40 + s["fatti_pc"]
asyncio.run(C.guarda(s, SPOSTATO, risponde))
chk("anche dopo un lavoro lunghissimo: sta fuori dal pezzo che si taglia", CERTO in chieste[-1], chieste[-1][-600:])
s = al_riepilogo()
C.segna(s, "pc_browser_clicca", {"mano": 1, "nome": "Conferma"}, "Browser di Jack, mano 1: «Fatto» (…) (CONTROLLO: adesso sei su «Fatto» (…).)")
nota = asyncio.run(C.guarda(s, SPOSTATO, risponde))
chk("dopo averla premuta non si dice piu'", "VISTO ADESSO" not in chieste[-1] and not nota, chieste[-1][-600:])
nota = asyncio.run(C.guarda(lavoro(), FATTO, risponde))
chk("e in un lavoro qualunque la domanda e' quella di prima", "VISTO ADESSO" not in chieste[-1] and not nota, chieste[-1][-600:])
chk("se adesso «Conferma» lo preme l'app, si ricontrolla dopo", C.serve(al_riepilogo(), SPOSTATO) and not C.serve(al_riepilogo(rimandato=["ultimo clic"]), SPOSTATO))
for k, v in (("dall_app", 99), ("salvati_dall_app", 4), ("fatte_dall_app", [("pc_browser_clicca", {"mano": 1, "nome": "Conferma", "spiegazione": "Premo l'ultimo pulsante"})]), ("nomi_attivi", "pc_foglio")):
    chk(f"se l'app non lo puo' premere si ricontrolla subito ({k})", C.serve(al_riepilogo(rimandato=["ultimo clic"], **{k: v}), SPOSTATO))

# ---- che cosa risponde
j = lambda manca, *pezzi: json.dumps({"pezzi": [{"chiede": "x", "nei_fatti": "y", "ok": p} for p in pezzi], "manca": manca}, ensure_ascii=False)  # noqa: E731
chk("manca un pezzo", C.manca(j("Il numero nuovo è attaccato al vecchio.", True, False)) == "Il numero nuovo è attaccato al vecchio.")
chk("anche dentro a un blocco, o dopo aver pensato ad alta voce", C.manca("<think>{boh}</think>\n```json\n" + j("Il numero nuovo è attaccato al vecchio.", False) + "\n```").startswith("Il numero"))
for t in (j("", True), j("", False), j("La richiesta è soddisfatta.", True), j("Tutto a posto", False), j("Nulla", False), j("Non manca niente: il numero è giusto", False), j("Il file non è stato aperto alla fine", True, True),
          "", None, "va tutto bene", "{rotto", "[1, 2]", '{"manca": 5}', '{"manca": null, "pezzi": "no"}', '{"pezzi": [1, null], "manca": ""}'):
    chk(f"va bene, o non si capisce: {str(t)[:60]}", C.manca(t) == "", C.manca(t))
# «non e' soddisfatta» conteneva «soddisfatta», e l'errore appena trovato si buttava via (25/12/2026)
for t in ("La richiesta non è soddisfatta: le foto del 2023 sono ancora tutte insieme", "Il lavoro non è completo: manca la cartella 2024", "Non tutto è stato fatto: il numero vecchio è ancora lì", "Le foto sono finite in una cartella sola",
          "Tutto fatto, ma il file è rimasto anche nei Download", "La richiesta è soddisfatta solo in parte: mancano le foto del 2024"):
    chk(f"questo manca: {t[:60]}", C.manca(j(t, False)) == t, C.manca(j(t, False)))
for t in ("La richiesta è soddisfatta", "Tutto è stato fatto correttamente, non manca nulla", "Non manca niente", "Il lavoro è completo, nessun problema", "Tutto a posto", "nulla", "Non c'è altro da fare: la richiesta è stata rispettata"):
    chk(f"questo va bene: {t[:60]}", C.manca(j(t, False)) == "", C.manca(j(t, False)))
chk("troppo lunga si taglia", len(C.manca(j("Manca la citta' " * 200, False))) <= 400)


async def dice(t):
    return t


async def cade(_m):
    raise TimeoutError


s = lavoro()
nota = asyncio.run(C.guarda(s, FATTO, lambda m: dice(j("Il numero nuovo è attaccato al vecchio.", False))))
chk("Jack riceve che cosa manca", "attaccato al vecchio" in nota and nota.startswith("[Nota automatica"), nota)
chk("...e che quello gia' partito non si manda due volte", "un'altra volta" in nota)
chk("la seconda volta non si chiede piu' niente", asyncio.run(C.guarda(s, FATTO, cade)) == "" and not C.serve(s, FATTO))
# Una seconda volta solo se dopo la prima e' cambiato altro sul computer (26/12/2026): su 44 lavori ritoccati dopo il primo sguardo, 38 erano ancora sbagliati e non li riguardava nessuno.
C.segna(s, "pc_leggi_schermo", {}, "Finestra «Rubrica»")
C.segna(s, "pc_scrivi_testo", {"testo": "333"}, "Errore: il campo e' spento")
chk("...neanche se poi ha solo guardato, o non gli e' riuscito", not C.serve(s, FATTO))
C.segna(s, "pc_scrivi_testo", {"testo": "333 5550142", "sostituisci": True}, "Scritto. Adesso nel campo c'e' «333 5550142».")
chk("ha cambiato altro: si riguarda", C.serve(s, FATTO))
chk("...ma non se dice che non ci e' riuscito, o se l'utente ha fermato", not C.serve(s, "Non sono riuscito a cambiare il numero.") and not C.serve({**s, "schermo_fermato": True}, FATTO))
domande = []
chk("...e se adesso va bene la risposta parte", asyncio.run(C.guarda(s, FATTO, lambda m: domande.append(m) or dice(j("", True)))) == "" and len(domande) == 1 and "«333 5550142»" in domande[0][1]["content"], domande)
C.segna(s, "pc_scrivi_testo", {"testo": "333 5550143", "sostituisci": True}, "Scritto. Adesso nel campo c'e' «333 5550143».")
chk("mai una terza, neanche se cambia ancora altro", not C.serve(s, FATTO) and asyncio.run(C.guarda(s, FATTO, cade)) == "")
s = lavoro()
chk("non ha risposto nessuno, e poi ha cambiato altro: la seconda volta si chiede", asyncio.run(C.guarda(s, FATTO, cade)) == "" and not C.serve(s, FATTO) and (C.segna(s, "pc_scrivi_testo", {"testo": "1"}, "Scritto. Adesso nel campo c'e' «1».") or C.serve(s, FATTO)))
chk("il segno regge anche se la richiesta aspetta una conferma e riparte", not C.serve({**(m := json.loads(json.dumps(lavoro(controllo_finale=True)))), "fatti_pc": [tuple(x) for x in m["fatti_pc"]]}, FATTO))
chk("se l'AI non risponde si va avanti", asyncio.run(C.guarda(lavoro(), FATTO, cade)) == "" and asyncio.run(C.guarda(lavoro(), FATTO, lambda m: dice(""))) == "")


# ---- dentro al giro degli strumenti
def giro(detto_dal_controllo, risposte, **altro):
    """Un lavoro intero: l'AI (finta) scrive nel campo e dice fatto; il controllo (finto) risponde; poi si vede che cosa succede."""
    viste, eventi, controlli, fatti = [], [], [], []

    async def modello(messages, model, tools):
        viste.append([m for m in messages if m.get("role") == "user"][-1]["content"])
        r = risposte[min(len(viste), len(risposte)) - 1]
        return {"choices": [{"message": {"role": "assistant", "content": r} if isinstance(r, str) else {"role": "assistant", "content": "", "tool_calls": [r]}}]}

    async def esegui(stato, call):
        fatti.append(call["function"]["name"])
        a = json.loads(call["function"]["arguments"])
        stato["messages"].append({"role": "tool", "tool_call_id": call["id"], "content": f"Scritto. Adesso nel campo c'e' «{'' if a.get('sostituisci') else '333 5550101'}{a['testo']}»."})

    async def riga(messages, riservati=False, tempo=0, gettoni=0, calore=0):
        controlli.append(messages)
        return detto_dal_controllo

    async def finale(stato, msg):
        return {"reply": msg["content"]}
    veri = R._chiama_con_riserve, R._esegui_chiamata, R._una_riga, R._finale
    R._chiama_con_riserve, R._esegui_chiamata, R._una_riga, R._finale = modello, esegui, riga, finale
    segno = R._EVENTI.set(lambda t, d="": eventi.append((t, d)))
    try:
        stato = {"messages": [{"role": "user", "content": "cambia"}], "coda": [CHIAMATA], "giri": 0, "max_giri": 8, "model": "finto", "tools": [{"function": {"name": "pc_scrivi_testo"}}], "username": "x", "sul_pc": True,
                 "chiesto": "Nella Rubrica cambia il numero di Anna: adesso è 333 5550142.", "user_message": "Nella Rubrica cambia il numero di Anna: adesso è 333 5550142.", "quaderno": ragionamento.Quaderno("cambia"), **altro}
        r = asyncio.run(R._prosegui(stato))
    finally:
        R._EVENTI.reset(segno)
        R._chiama_con_riserve, R._esegui_chiamata, R._una_riga, R._finale = veri
    return r["reply"], viste, eventi, controlli, fatti


chiama = lambda i, **a: {"id": f"c{i}", "type": "function", "function": {"name": "pc_scrivi_testo", "arguments": json.dumps({"testo": "333 5550142", **a})}}  # noqa: E731
CHIAMATA = chiama(1)
r, viste, eventi, controlli, fatti = giro(j("Il numero nuovo è attaccato al vecchio.", False), [FATTO, chiama(2, sostituisci=True), "Adesso è giusto: 333 5550142."])
chk("il controllo trova lo sbaglio, Jack lo corregge e solo dopo risponde", r == "Adesso è giusto: 333 5550142." and fatti == ["pc_scrivi_testo"] * 2, (r, fatti))
chk("...la nota gli arriva", any("attaccato al vecchio" in str(v) for v in viste), viste)
chk("...il «fatto» falso sparisce dallo schermo", ("reset", "") in eventi, eventi)
chk("...e si e' chiesto due volte, perche' in mezzo ha cambiato altro: la seconda si vede la correzione", len(controlli) == 2 and "333 5550101333 5550142" in controlli[0][1]["content"] and "c'e' «333 5550142»" in controlli[1][1]["content"], len(controlli))
r, viste, _e, controlli, fatti = giro(j("Il numero nuovo è attaccato al vecchio.", False), [FATTO, chiama(2, sostituisci=True), "Adesso è giusto.", chiama(3, sostituisci=True), "Adesso è giusto davvero."])
chk("un controllo che insiste non fa girare in tondo: due volte e basta", r == "Adesso è giusto davvero." and len(controlli) == 2 and len(fatti) == 3, (r, len(controlli), fatti))
r, viste, _e, controlli, fatti = giro(j("Il numero nuovo è attaccato al vecchio.", False), [FATTO, "È già a posto: 333 5550142."])
chk("non ha cambiato altro: una volta sola", r == "È già a posto: 333 5550142." and len(controlli) == 1 and len(fatti) == 1, (r, len(controlli), fatti))
chk("...e tra i passaggi si legge che ricontrolla", ("stato", "Ricontrollo tutto") in eventi, eventi)
r, viste, eventi, controlli, fatti = giro(j("", True), [FATTO])
chk("va tutto bene: la risposta e' quella di prima, senza altri giri", r == FATTO and len(viste) == 1 and len(controlli) == 1 and ("reset", "") not in eventi, (r, len(viste), eventi))
r, viste, _e, controlli, _f = giro("", [FATTO])
chk("non risponde nessuno: la risposta e' quella di prima", r == FATTO and len(viste) == 1 and len(controlli) == 1, (r, len(viste)))
r, viste, _e, controlli, _f = giro(j("Il numero nuovo è attaccato al vecchio.", False), [FATTO], schermo_fermato=True)
chk("l'utente ha premuto Ferma: non si riparte", r == FATTO and not controlli, (r, controlli))

# un controllo che si inventa un numero (27/12/2026): 540 + 30 fa 570, e 655 non c'e' da nessuna parte
from app import controllo_finale as CF  # noqa: E402
CASE = {"documenti_letti": {"affitti.xlsx": "Indirizzo | Camere | Affitto | Condominio\nVia Alta 71 | 2 | 540 | 30\nVia Bassa 14 | 2 | 480 | 70\nVia Lunga 8 | 3 | 590 | 60"}, "richiesta_intera": "non più di 600 euro al mese", "messages": [{"role": "user", "content": "non più di 600 euro al mese"}], "chiesto": "non più di 600 euro al mese", "fatti_pc": []}
chk("un importo inventato non fa rifare il lavoro", CF.inventa(CASE, "La terza casa (Via Alta 71) ha un costo totale di 655€, che supera il limite di 600€.", "Via Alta 71: 570 €"))
chk("una casa che supera davvero il limite: il controllo vale", not CF.inventa(CASE, "Via Lunga 8 costa 650 €, che supera il limite di 600 €.", "Via Lunga 8 - 3 camere"))
chk("un totale di tante righe puo' averlo calcolato", not CF.inventa(CASE, "Il totale scritto e' sbagliato: fa 1.234 €.", "Totale 1.200 €"))
chk("senza importi non si tocca", not CF.inventa(CASE, "La lettera non dice come fissare le visite.", ""))

print("TUTTO OK" if ok else "ERRORI")
sys.exit(not ok)
