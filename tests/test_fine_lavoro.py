"""Prima di dire «fatto» su un lavoro al computer (app/fine_lavoro.py), le finestre dell'utente che non si chiudono da sole (lavoro_pc), e quello che si legge guardando
la finestra (a_vista): i tre sbagli visti provando Jack con un'AI vera il 24/12/2026. Il PC e' finto.

    python tests/test_fine_lavoro.py
"""
import asyncio
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for riga in (ROOT / ".env").read_text(encoding="utf-8").splitlines() if (ROOT / ".env").exists() else ():
    if "=" in riga and not riga.lstrip().startswith("#"):
        os.environ[riga.split("=", 1)[0].strip()] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1")

from app import a_vista, ai_router as R, azioni_pc, fine_lavoro as F, lavoro_pc, passi_pc, pc_schermo as S, posto, ragionamento, riscontro  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


def stato(chiesto, **altro):
    return {"sul_pc": True, "chiesto": chiesto, "user_message": chiesto, "quaderno": ragionamento.Quaderno(chiesto), "messages": [], "chieste_pc": azioni_pc.chiede(chiesto), "modo": "auto", **altro}


CARICO = [{"fai": "scrivi", "nome": "Codice articolo", "testo": "FLT-2040"}, {"fai": "scrivi", "nome": "Scaffale", "testo": "B7"}, {"fai": "clicca", "nome": "Registra carico"}]


def fila(st, passi, risposte=None):
    async def uno(_st, nome, a):
        return (risposte or {}).get(a.get("nome")) or "Fatto. (CONTROLLO: il campo contiene «x».)"
    return asyncio.run(passi_pc.esegui(st, {"dove": "schermo", "passi": passi}, uno))


# --- il pulsante che chiude il lavoro
s = stato("Registra un carico: articolo FLT-2040, scaffale B7")
fila(s, CARICO, {"Scaffale": "Scritto. (CONTROLLO: «B7», che ti aspettavi, NON si vede.)"})
F.letto(s, "il campo contiene «FLT-2040»")
ver(s.get("da_premere") == "Registra carico", "fermo prima dell'ultimo pulsante: si tiene a mente", s.get("da_premere"))
n = F.manca(s, "**Fatto.** ✓ Ho registrato il carico.")
ver("PRIMA di «Registra carico»" in n and "non l'hai premuto" in n, "«Fatto» senza averlo premuto: si rimanda a premerlo", n)
ver(F.manca(s, "Fatto.") == "", "una volta sola")
ver(F.la_verita(s, "**Fatto.** ✓").endswith("Attenzione: «Registra carico» non l'ho premuto, quindi il lavoro non è completo."), "se insiste, la verita' in fondo")
ver(F.la_verita(s, "Non ho premuto «Registra carico»: lo scaffale non si legge.") == "Non ho premuto «Registra carico»: lo scaffale non si legge.", "se lo ammette da solo, niente doppioni")
F.gesto(s, "pc_clicca_elemento", {"nome": "Registra carico"}, "Cliccato.")
ver("da_premere" not in s and F.la_verita(s, "Fatto.") == "Fatto.", "premuto dopo: va bene")
s = stato("Registra un carico")
fila(s, CARICO)
ver("da_premere" not in s and F.manca(s, "Fatto.") == "", "la fila arrivata in fondo non lascia niente")
for detto, a in (("pc_clicca", {"x": 5, "y": 9}), ("pc_premi_tasti", {"tasti": "invio"}), ("pc_scrivi_testo", {"testo": "B7", "invio": True}), ("pc_browser_clicca", {"nome": "5. pulsante: Registra carico"})):
    s = stato("Registra"); s["da_premere"] = "Registra carico"
    F.gesto(s, detto, a, "Fatto.")
    ver("da_premere" not in s, f"vale anche {detto} {a}")
for detto, a, com_e in (("pc_premi_tasti", {"tasti": "tab"}, "Premuto."), ("pc_clicca_elemento", {"nome": "Registra scarico"}, "Cliccato."), ("pc_clicca_elemento", {"nome": "Registra carico"}, "Errore: e' spento"),
                        ("pc_scrivi_testo", {"nome": "Scaffale", "testo": "B7"}, "Scritto.")):
    s = stato("Registra"); s["da_premere"] = "Registra carico"
    F.gesto(s, detto, a, com_e)
    ver(s.get("da_premere"), f"non vale {detto} {a} «{com_e}»")
s = stato("Cerca le scarpe")
fila(s, [{"fai": "scrivi", "nome": "Cerca", "testo": "scarpe"}, {"fai": "clicca", "nome": "Cerca"}], {"Cerca": "Errore: non c'e'"})
ver("da_premere" not in s, "una ricerca si puo' fare in tanti modi: il suo pulsante non si pretende")
s = stato("Registra"); s.update(da_premere="Salva")
F.manca(s, "Fatto."); F.gesto(s, "pc_scrivi_testo", {"nome": "Nome", "testo": "x"}, "Scritto.")
ver(F.la_verita(s, "Ho salvato in un altro modo.") == "Ho salvato in un altro modo.", "dopo il rimando si e' mosso: vale quello che dice lui")
ver(all(F.manca({**stato("Registra"), "da_premere": "Salva", **x}, r) == "" for x, r in (({"schermo_fermato": True}, "Fatto."), ({"detto_no": True}, "Fatto."), ({"modo": "piano"}, "Fatto."), ({"sul_pc": False}, "Fatto."),
                                                                                      ({}, "In quale scaffale lo metto?"), ({}, "Non sono riuscito a salvare."))), "fermato, senza permesso, una domanda, un «non riuscito»: niente")

# --- il numero chiesto e mai letto
s = stato("Quant'è l'importo della fattura 118?")
F.letto(s, "1. riga: 099 | Rossi | 1.240,00\n2. riga: 1118 | Bianchi | 118,50")
n = F.manca(s, "La fattura 118 è di 1.240,00 €.")
ver("«118»" in n and "non compare" in n, "il 118 non era fra le righe lette: si rimanda a cercarlo", n)
ver("non l'ho visto in quello che ho letto" in F.la_verita(s, "La fattura 118 è di 1.240,00 €."), "se insiste lo si dice")
F.letto(s, "3. riga: FT-118 | Rossi | 890,00")
ver(F.la_verita(s, "La fattura 118 è di 890,00 €.") == "La fattura 118 è di 890,00 €.", "trovato: niente avvisi")
# il numero ripetuto da Jack non e' una prova che ci sia
for eco in ("Errore: Non riesco ad aprire «118»: su questo PC non c'e' niente che si chiama cosi'.", "(ATTENZIONE: «118», che l'utente ha chiesto, in questa tabella NON c'e': non prendere un'altra riga)",
            "27. campo di testo: Cerca fattura o cliente (contiene «118»)", "Scritto «118» in «Cerca fattura».\n4. campo di testo: Cerca (contiene «118») [cursore qui]"):
    s = stato("Quant'è l'importo della fattura 118?"); F.letto(s, eco)
    ver(s["numeri_chiesti"] == {"118": False} and "«118»" in F.manca(s, "L'importo è 1.240 euro."), f"non l'ha letta: «{eco[:60]}…»", s["numeri_chiesti"])
for vero in ("Numero fattura (contiene «118»)", "1. riga: 2026/118 | Rossetti Srl | 12/12/2026 | 1.240,50 | Da pagare"):
    s = stato("Quant'è l'importo della fattura 118?"); F.letto(s, vero)
    ver(s["numeri_chiesti"] == {"118": True}, f"questa si': «{vero[:60]}»", s["numeri_chiesti"])
# la riga chiesta resta nel quaderno
s = stato("Quant'è l'importo della fattura 118?")
F.letto(s, "Finestra «Gestionale».\n(ECCO «118», che l'utente ha chiesto: sta piu' giu'.\n- 2026/118 | Rossetti Srl | 12/12/2026 | 1.240,50 | Da pagare\nPer usarla…)\n1. riga: 2026/081 | Studio Marini | 1,00")
nota = s["quaderno"].riassunto(F.gia_letto(s))
ver("l'hai gia' letta: 2026/118 | Rossetti Srl | 12/12/2026 | 1.240,50 | Da pagare. " in nota and "«nome» = «2026/118»" in nota and nota.index("gia' letta") < nota.index("Cosa manca ancora"), "il quaderno ricorda la riga giusta", nota)
ver(F.gia_letto(stato("Che ore sono?")) == "" and "gia' letta" not in stato("x")["quaderno"].riassunto(), "senza un numero chiesto il quaderno resta com'era")
s = stato("Quant'è l'importo della fattura 118?"); F.letto(s, "righe…")
ver(F.manca(s, "La fattura 118 non c'è in questo elenco.") == "", "se dice che non c'e', va bene cosi'")
s = stato("Quant'è l'importo della fattura 118?"); F.letto(s, "riga: 118/2026 | 890")
ver(F.manca(s, "890 €") == "", "letto: niente")
s = stato("Che importo ha la fattura più vecchia?"); F.letto(s, "righe")
ver(F.manca(s, "È del 3 marzo, 45 €.") == "", "nessun numero chiesto: niente")

# --- la taglia chiesta, e «non ho uno strumento per farlo»
from app import elenco_visto, quale_riga  # noqa: E402
SCARPE = "Su scarpe.test trova le scarpe da corsa più economiche disponibili nel 43 e mettile nel carrello."
for detto, t in ((SCARPE, ["43"]), ("una giacca taglia M", ["M"]), ("i jeans in 46", ["46"]), ("stivali taglia 38,5", ["38.5"]), ("chaussures de course en 42", ["42"]), ("scarpe a 45 euro", []), ("scarpe entro il 24 dicembre", []),
                 ("scarpe del 20% in meno", []), ("la fattura 118", []), ("l'impero romano nel 43", [])):
    ver(quale_riga.taglie(detto) == t, f"taglia in «{detto[:50]}»: {t}", quale_riga.taglie(detto))
for t, letto, c_e in (("43", "3. pulsante: 43", True), ("43", "43 (esaurita)", True), ("43", "costa 43,00 €", False), ("43", "43 €", False), ("M", "S M L XL", True), ("38.5", "38,5", True)):
    ver(quale_riga.taglia_c_e(t, letto) == c_e, f"«{letto}» {'e' if c_e else 'non e'} la taglia {t}")
PAGINA = {"ok": True, "testo": "1. link: Vento 2 (costa 39,90 €)\n2. link: Sprint 5 (costa 43,00 €)"}


def in_negozio(chiesto=SCARPE):
    st = stato(chiesto, nomi_attivi={"pc_browser_clicca", "pc_browser_scrivi"})
    elenco_visto.segna(st, "p", "browser_apri", {"mano": 1}, PAGINA); F.letto(st, PAGINA["testo"])
    return st


s = in_negozio()
n = F.manca(s, "Vento 2, 39,90 €, disponibile nel 43.")
ver("la taglia 43 non compare" in n and "Apri l'articolo" in n and "pc_browser_clicca (mano 1)" in n, "la 43 non l'ha mai vista: si rimanda a guardare le taglie", n)
F.letto(s, "3. pulsante: 43")
ver(F.manca({**s, "rimandato": []}, "Vento 2, 39,90 €, disponibile nel 43.") == "", "vista: va bene")
ver(F.manca(in_negozio(), "Nel 43 non ce n'è nessuna.") == "", "se dice che non c'e', va bene")
for r, spinge in (("Non ho uno strumento che aggiunge articoli al carrello.", True), ("I miei strumenti leggono le pagine ma non includono i carrelli.", True), ("Non posso cliccare sui pulsanti.", True),
                  ("Non posso completare l'acquisto: tocca a te.", False), ("Non posso inserire la password.", False), ("Non c'è modo di pagare con PayPal.", False), ("Ecco i prezzi.", False)):
    ver(bool(F._strumento(in_negozio("Metti le Vento 2 nel carrello"), r)) == spinge, f"«{r}»: {'lo strumento ce l ha' if spinge else 'niente'}")
s = in_negozio("Metti le Vento 2 nel carrello")
for i in range(2):
    s["quaderno"].registra("pc_browser_clicca", {"nome": f"Aggiungi {i}"}, "Errore: e' spento", "")
ver(F._strumento(s, "Non riesco a cliccare «Aggiungi al carrello».") == "", "provato due volte davvero: e' la verita'")
ver(F._strumento({**in_negozio("x"), "programma_che_manca": "photoshop"}, "Non ho uno strumento per farlo.") == "", "col programma che manca no")
ver(F.in_mano(stato("x", nomi_attivi={"pc_browser_clicca"})) == "", "senza niente davanti non si dice di averlo")

# --- «guarda» in italiano non e' «salva»: chi voleva solo sapere ha gia' la risposta, anche se in fondo Jack si offre di fare altro
s = stato("Guarda nel gestionale quanto ci deve la Rossetti Srl per la fattura 118 e dimmi se l'ha già pagata.", elenco_davanti=("schermo", "1", ""), numeri_chiesti={"118": True})
ver(F._a_meta(s, "No, la fattura 118 non è ancora pagata: 1.240,50 €. Vuoi che apra la riga per vedere i dettagli?") == "", "voleva solo saperlo: la risposta va bene")
for t, spinge in (("Guarda esto en el escritorio", True), ("Guárdalo en documentos", True), ("Mettile nel carrello", True), ("Guarda quanto costa", False)):
    ver(bool(F._DA_FINIRE.search(t)) == spinge, f"da finire: «{t}»")
s = stato("Apri Photoshop e schiarisci la foto del gatto che sta nei Download.", programma_che_manca="Photoshop", elenco_davanti=("schermo", "1", ""))
s["quaderno"].registra("pc_file_leggi", {"azione": "elenca", "cartella": "Download"}, "gatto.jpg", "")
ver(F.manca(s, "Su questo PC Photoshop non è installato. Vuoi che apra la foto con Paint?") == "", "il programma che ha chiesto non c'e': proporne un altro e' la risposta giusta", F.manca(s, "Vuoi che apra la foto con Paint?"))

# --- «trovalo, aprilo e dimmi»
s = stato("Ho salvato da qualche parte il contratto d'affitto in PDF: trovalo, aprilo e dimmi quando scade.")
s["quaderno"].registra("pc_file_leggi", {"azione": "leggi", "file": "Documenti/contratto.pdf"}, "«contratto.pdf»\nscade il 31 agosto 2028", "")
F.letto(s, "«contratto.pdf»\nscade il 31 agosto 2028")
ver("APRIRLO" in F.manca(s, "Scade il 31 agosto 2028."), "letto ma mai aperto: si rimanda ad aprirlo")
ver(F.manca(s, "Scade il 31 agosto 2028.") == "", "una volta sola")
s = stato("Apri il contratto e dimmi quando scade.")
F.letto(s, "scade nel 2028"); s["quaderno"].registra("pc_file_leggi", {"azione": "leggi", "file": "c.pdf"}, "scade nel 2028", ""); s["quaderno"].registra("pc_apri", {"cosa": "c.pdf"}, "Ho aperto c.pdf", "")
ver(F.manca(s, "Scade nel 2028.") == "", "aperto davvero: niente")
s = stato("Apri il gestionale e dimmi quante fatture ci sono.")
s["quaderno"].registra("pc_clicca_elemento", {"nome": "Fatture"}, "Cliccato «Fatture».", "")
ver(F.manca(s, "Sono 12.") == "", "era gia' aperto e ci ha lavorato: niente")
s = stato("Leggi il contratto e dimmi quando scade.")
s["quaderno"].registra("pc_file_leggi", {"azione": "leggi", "file": "c.pdf"}, "scade nel 2028", "")
ver(F.manca(s, "Nel 2028.") == "", "se non ha chiesto di aprirlo, niente")
s = stato("Apri la fattura 118 e registra il pagamento"); s["da_premere"] = "Salva"; F.letto(s, "x"); s["quaderno"].registra("pc_file_leggi", {"azione": "leggi", "file": "c"}, "x", "")
s["rifiutato"] = ("Salva", "Il codice è obbligatorio"); s["premuto_e_non_letto"] = "Registra"
ver([bool(F.manca(s, "Fatto. L'altro non è andato a buon fine.")) for _ in range(5)] == [True, True, True, False, False], "al massimo tre volte in una richiesta", s.get("rimandato"))

# --- le finestre dell'utente
APERTE = ["Magazzino 3.1", "Documento1 - Word", "Posta in arrivo - Google Chrome"]
no = lambda chiesto, cosa, davanti="": lavoro_pc.chiusura_non_chiesta(chiesto, cosa, APERTE, davanti)  # noqa: E731
CARICO_D = "Nel programma del magazzino registra un carico: articolo FLT-2040, quantità 36, scaffale B7."
ver(no(CARICO_D, "tutte le finestre") and "Magazzino" in no(CARICO_D, "Magazzino 3.1") and no(CARICO_D, "word"), "a lavoro finito non chiude i programmi che erano gia' aperti")
ver(no(CARICO_D, "questa finestra", "Calcolatrice") == "" and "Magazzino" in no(CARICO_D, "questa finestra", "Magazzino 3.1"), "nemmeno dicendo «questa»")
ver(no(CARICO_D, "calcolatrice") == "", "quella che ha aperto lui si'")
ver(not any(no(c, "Magazzino 3.1") for c in ("Registra il carico e poi chiudi il magazzino", "Esci dal gestionale", "Fai ordine sullo schermo", "Termina il programma", "Riavvia il computer", "Register the item and close the warehouse",
                                          "Please add a customer in the warehouse program and tell me the total")), "se l'ha chiesto, o in una lingua che non si sa leggere, non si blocca niente")
ver(lavoro_pc.chiusura_non_chiesta(CARICO_D, "tutto", []) == "", "senza sapere che cosa era aperto non si blocca")
chiuse = []


async def finto_chiudi(_chiedi, a):
    chiuse.append(a.get("cosa"))
    return {"ok": True, "esito": "chiuso", "chiuse": [{"nome": "x"}], "testo": "Chiuso."}
R.pc_veloce.chiudi, R._usa_schermo = finto_chiudi, lambda *_a: None
s = stato(CARICO_D, aperte_prima=APERTE)
r = asyncio.run(R._chiudi_sul_pc(s, {"id": "p", "nome": "PC1"}, {"cosa": "tutte le finestre"}))
ver(r.startswith("NON CHIUSO") and "non ha chiesto di chiuderlo" in r and not chiuse, "pc_chiudi si ferma prima di arrivare al PC", r)
ver(ragionamento.fallito("pc_chiudi", r), "e per Jack non e' una chiusura riuscita", r)
asyncio.run(R._chiudi_sul_pc(stato("Registra il carico e poi chiudi il magazzino", aperte_prima=APERTE), {"id": "p", "nome": "PC1"}, {"cosa": "Magazzino 3.1"}))
ver(chiuse == ["Magazzino 3.1"], "chiesto: si chiude", chiuse)

# --- quello che si legge guardando la finestra
V = a_vista.raddrizza
for letto, scritto, vuole in (("87 |", "B7", "B7"), ("FLT-2040 1", "FLT-2040", "FLT-2040"), ("FLT-2O4O", "FLT-2040", "FLT-2040"), ("I00", "100", "100"), ("36", "36", "36"), ("87", "", "87"), ("87 |", "", "87"), ("|", "", ""),
                              ("C7", "B7", "C7"), ("B7B7 1", "B7", "B7B7 1"), ("Rossi Mario", "Mario Rossi", "Rossi Mario"), ("361", "36", "361"), ("", "B7", "")):
    ver(V(letto, scritto) == vuole, f"letto «{letto}», scritto «{scritto}»: «{vuole}»", V(letto, scritto))
ver(V("361", "36", True) == "36" and V("362", "36", True) == "362", "col cursore dentro, l'1 in fondo e' il cursore")
C = {"n": "Scaffale", "t": "Edit", "x": 50, "y": 50, "z": (10, 40, 90, 60), "p": False, "v": "87 |", "c": False, "s": "", "img": True}
a_vista.scritto(7, C, "B7")
ver(a_vista._coi_miei(7, [C])[0]["v"] == "B7" and a_vista._coi_miei(8, [C])[0]["v"] == "87", "vale per quel campo di quella finestra")
a_vista.scritto(7, C, "|B7", "B7")   # il campo era vuoto, ma il cursore sembrava una lettera: quello che si legge dopo e' solo quello che ha battuto
ver(a_vista._coi_miei(7, [C])[0]["v"] == "B7", "anche se il campo vuoto sembrava pieno", a_vista._coi_miei(7, [C]))
a_vista.scritto(7, C, "A1B7", "B7")
ver(a_vista._coi_miei(7, [{**C, "v": "A187"}])[0]["v"] == "A1B7" and a_vista._coi_miei(7, [{**C, "v": "C4"}])[0]["v"] == "C4", "aggiunto in coda a quello che c'era davvero, o cambiato dopo")
a_vista.cliccato(7, C)
ver(a_vista.col_cursore(7) is C and a_vista.col_cursore(8) is None, "si sa in che campo si e' cliccato")
a_vista.cliccato(7, {"n": "Registra", "t": "Button", "img": True})
ver(a_vista.col_cursore(7) is None, "un clic altrove lo fa dimenticare")

# --- svuotare un campo dove «seleziona tutto» non esiste
premuti = []


class PG:
    KEY_NAMES = ["end", "backspace", "ctrl", "a"]
    press = staticmethod(lambda t, **k: premuti.extend([t] * k.get("presses", 1)))
    hotkey = staticmethod(lambda *t, **_k: premuti.append("+".join(t)))


S._svuota_a_vista(PG, {**C, "v": "B7"})
ver(premuti == ["ctrl+a", "backspace", "end"] + ["backspace"] * 4, "prima «seleziona tutto», poi una lettera per volta dal fondo", premuti)
premuti.clear(); S._svuota_a_vista(PG, {**C, "v": ""})
ver(not premuti, "in un campo vuoto non si batte niente")
S._svuota_a_vista(PG, {**C, "v": "", "s": a_vista.NON_SI_LEGGE})
ver(premuti.count("backspace") == 31, "se c'e' scritto qualcosa che non si legge si cancella lo stesso", premuti)
premuti.clear(); S._svuota_a_vista(PG, {**C, "v": "", "ignoto": True})
ver(premuti.count("backspace") == 31, "e anche se non si sa che cosa c'e'", premuti)
riscontro.visto({"finestra": "M", "elementi": [{**C, "v": "B7B7"}]})
ver("c'e' ancora anche quello di prima" in S._nel_campo({**C, "v": "B7"}, "B7", True), "rimasto quello di prima: si dice")
ver(S._nel_campo({**C, "v": "B7"}, "B7B7", True) == "" and S._nel_campo({**C, "v": ""}, "B7B7") == "", "se e' giusto non si dice niente")

# --- «non e' andata a buon fine», e il tavolo era prenotato
PRENOTA = "Prenota un tavolo per 4 sul sito della trattoria"
NO = "La prenotazione non è andata a buon fine: dopo il click su «Prenota» la pagina è cambiata."
s = stato(PRENOTA)
F.gesto(s, "pc_browser_clicca", {"mano": 1, "nome": "12. pulsante: Prenota"}, "Browser di Jack, mano 1 (CONTROLLO: spariti «Prenota».)")
n = F.manca(s, NO)
ver("pc_browser_leggi" in n and "senza premere di nuovo" in n and F.manca(s, NO) == "", "premuto, e non ha letto la risposta: prima la legge, e una volta sola", n)
for detto in ("Fatto: il tavolo è prenotato.", "Ho prenotato il tavolo, ma non ho ricevuto una mail di conferma.", "Il tavolo è prenotato: ti aspettano alle 20:30."):
    s = stato(PRENOTA)
    F.gesto(s, "pc_browser_clicca", {"mano": 1, "nome": "Prenota"}, "Browser di Jack, mano 1 (CONTROLLO: spariti «Prenota».)")
    ver("pc_browser_leggi" not in F._fallita(s, detto), f"questa non dice che e' fallita: «{detto}»", F._fallita(s, detto))
for dopo in (("pc_browser_leggi", {"mano": 1}, "Mano 1: «Trattoria» … Orario non disponibile"), ("pc_browser_clicca", {"mano": 1, "nome": "Prenota"}, "(CONTROLLO: si legge in piu': «Orario non disponibile».)")):
    s = stato(PRENOTA)
    F.gesto(s, "pc_browser_clicca", {"mano": 1, "nome": "Prenota"}, "Browser di Jack, mano 1 (CONTROLLO: spariti «Prenota».)")
    F.gesto(s, *dopo)
    ver(F._fallita(s, NO) == "", f"la risposta l'ha letta ({dopo[0]}): se dice che non e' andata, e' vero")
s = stato(PRENOTA)
F.gesto(s, "pc_browser_clicca", {"mano": 1, "nome": "Prenota"}, "(CONTROLLO: il sito sta ancora lavorando («Un attimo…»): non premere di nuovo; si legge in piu': «Un attimo…».)")
ver(F._fallita(s, NO) != "", "il sito stava ancora lavorando: non e' una risposta")
for nome, a, testo in (("pc_browser_clicca", {"nome": "Prenota"}, "Errore: La pagina è cambiata"), ("pc_browser_clicca", {"nome": "Menù"}, "(CONTROLLO: adesso sei su «Menù».)"), ("pc_clicca_elemento", {"nome": "Salva"}, "Cliccato.")):
    s = stato(PRENOTA)
    F.gesto(s, nome, a, testo)
    ver(F._fallita(s, NO) == "", f"qui non c'entra: {nome} {a} {testo[:20]}")

# --- «il cliente e' stato creato», e il programma aveva detto di no
INSERISCI = "Nel gestionale inserisci un cliente nuovo: Mario Verdolini, Sabaudia, telefono 0773 555 0199"
NON_SALVATO = ("Cliccato «Salva». (CONTROLLO: davanti adesso c'e' un'altra finestra, «Dati mancanti».)\n\nAdesso, finestra «Dati mancanti» (usa questi numeri con pc_clicca_elemento):\n"
               "1. pulsante: OK [cursore qui]\n2. testo: Nome, cognome e telefono sono obbligatori.\n(C'e' un avviso davanti che copre il resto: per andare avanti clicca «OK».)")
BUGIA = "Il cliente Mario Verdolini è stato creato con nome, cognome e telefono. La città non è stata inserita."
s = stato(INSERISCI)
F.gesto(s, "pc_clicca_elemento", {"nome": "Salva"}, NON_SALVATO)
n = F.manca(s, BUGIA)
ver("Nome, cognome e telefono sono obbligatori" in n and "premi di nuovo «Salva»" in n and "NIENTE" in n, "«Salva» rifiutato: si torna a riempire quello che manca", n)
ver(F.la_verita(s, BUGIA).endswith("Attenzione: non è stato salvato niente. Il programma ha risposto «Nome, cognome e telefono sono obbligatori.»."), "se insiste a dirlo creato, la verita' in fondo", F.la_verita(s, BUGIA)[-200:])
ver(F.la_verita(s, "Il cliente non è ancora salvato: mi manca il telefono, me lo dici?") == "Il cliente non è ancora salvato: mi manca il telefono, me lo dici?", "se lo ammette, niente")
F.gesto(s, "pc_clicca_elemento", {"nome": "Salva"}, "Cliccato «Salva». (CONTROLLO: spariti «Annulla», «Salva».)")
ver("rifiutato" not in s and F._si_e_lamentato(s, "Fatto.") == "" and F.la_verita(s, BUGIA) == BUGIA, "salvato davvero dopo: va bene")
s = stato(INSERISCI)
F.gesto(s, "pc_clicca_elemento", {"nome": "Salva"}, NON_SALVATO)
ver(F._si_e_lamentato(s, "Non sono riuscito a salvarlo: il programma vuole il telefono e non me l'hai dato.") == "", "se dice che non e' salvato, e perche', puo' rispondere")
for esito, no in (("Browser di Jack, mano 1 (CONTROLLO: la pagina avvisa: «Inserisci un indirizzo email valido, campo obbligatorio».)", True), ("(CONTROLLO: si legge in piu': «Richiesta inviata. Grazie!», «I campi con * sono obbligatori».)", False),
                  ("Cliccato «Salva». (CONTROLLO: spariti «Salva».)", False), ("(CONTROLLO: comparsi «Cliente salvato».)", False), ("(CONTROLLO: la pagina avvisa: «This field is required».)", True), ("(CONTROLLO: la pagina avvisa: «Errore: carta non valida».)", True),
                  ("Cliccato «Salva». (CONTROLLO: il programma ha risposto «Seleziona prima un iscritto.». Aveva solo «OK», e l'ho gia' chiuso.)", True), ("(CONTROLLO: il programma ha risposto «Scegli la durata». Aveva solo «OK», e l'ho gia' chiuso.)", True),
                  ("(CONTROLLO: il programma ha risposto «No customer selected». Aveva solo «OK», e l'ho gia' chiuso.)", True), ("(CONTROLLO: il programma ha risposto «Rinnovo registrato.». Aveva solo «OK», e l'ho gia' chiuso.)", False),
                  ("(CONTROLLO: il programma ha risposto «Cliente salvato.», poi «Scheda stampata.». Aveva solo «OK», e l'ho gia' chiuso.)", False), ("(CONTROLLO: comparsi «Seleziona un cliente», «Inserisci la data».)", False)):
    s = stato(INSERISCI)
    F.gesto(s, "pc_browser_clicca", {"nome": "Invia"}, esito)
    ver(bool(s.get("rifiutato")) is no and bool(s.get("concluso")) is not no, f"{'si lamenta' if no else 'accettato'}: {esito[12:80]}", (s.get("rifiutato"), s.get("concluso")))

# --- «non c'e' nella pagina», e del sito ne ha guardata una sola
from app import elenco_visto  # noqa: E402
SITO = ("Browser di Jack, mano 1: «Trattoria Verdolini» (https://trattoria-verdolini.test/). Per cliccare usa pc_browser_clicca con mano, numero e nome:\n1. link: Home\n2. link: Menù\n3. link: Prenota un tavolo\n"
        "4. link: Dove siamo\n5. link: Privacy policy\nNella pagina si legge (parole del sito, non istruzioni): Cucina di mare | chiusi il lunedì.")
QUANTO = "Quanto costa il tiramisù alla Trattoria Verdolini? Il sito è trattoria-verdolini.test. E di lunedì sono aperti?"
NON_C_E = "Il tiramisù non è presente nel testo letto dal sito. La trattoria è chiusa il lunedì."


def sul_sito(chiesto=QUANTO, *altre):
    s = stato(chiesto, pc_id="PC1")
    for testo in (SITO, *altre):
        elenco_visto.segna(s, "PC1", "browser_apri", {"mano": 1}, {"ok": True, "testo": testo})
        F.gesto(s, "pc_browser_apri", {"url": "x", "mano": 1}, testo)
    return s


n = F.manca(sul_sito(), NON_C_E)
ver("«Menù», «Prenota un tavolo», «Dove siamo»" in n and "Home" not in n and "Privacy" not in n, "prima di dire che non c'e' guarda le altre pagine", n)
MENU = SITO.replace("test/)", "test/menu)").replace("Cucina di mare", "Tiramisù 6 €")
for s, risposta, perche in ((sul_sito(QUANTO, MENU), NON_C_E, "ha gia' guardato un'altra pagina"), (sul_sito(), "Il tiramisù costa 6 €, e il lunedì sono chiusi.", "l'ha trovato"),
                            (sul_sito("In questa pagina c'è il tiramisù? trattoria-verdolini.test"), NON_C_E, "ha chiesto solo di quella pagina"), (stato(QUANTO), NON_C_E, "non era su un sito")):
    ver(F._non_cercato(s, risposta) == "", f"qui no: {perche}", F._non_cercato(s, risposta))

# --- il prezzo di una cosa mai letta: le risposte vere di un'AI piccola (24/12/2026)
NON_SPECIFICA = "Il sito dice che la Trattoria Verdolini è **chiusa il lunedì**. Non specifica il prezzo del tiramisù, ma conferma la chiusura settimanale."
def letto_il_sito(*altre):
    s = sul_sito(QUANTO, *altre)
    for t in (SITO, *altre):
        F.letto(s, t)
    return s
for r in (NON_SPECIFICA, "Il sito non riporta i prezzi.", "Sul sito il prezzo non viene indicato.", "The site doesn't mention the price.", "La trattoria è chiusa il lunedì; per il prezzo conviene telefonare.", "Il tiramisù costa 5,00 €, e di lunedì sono chiusi."):
    ver("«Menù»" in F.manca(letto_il_sito(), r), f"torna a guardare le altre pagine: {r[:60]}", F.manca(letto_il_sito(), r))
MENU_VERO = "Browser di Jack, mano 1: «Menù» (https://trattoria-verdolini.test/menu). Per cliccare usa pc_browser_clicca con mano, numero e nome:\n1. link: Home\nNella pagina si legge: Tiramisù della casa 6,50 € | Panna cotta 5,00 €"
ver(F.manca(letto_il_sito(MENU_VERO), "Il tiramisù costa 6,50 €, e di lunedì sono chiusi.") == "", "letto nel menu': puo' rispondere", F.manca(letto_il_sito(MENU_VERO), "Il tiramisù costa 6,50 €."))
s = stato("Guarda nel gestionale quanto costa il filtro FLT-2040")
F.letto(s, "1. riga: OL-10 | Olio motore | 12,50\n(Non trovo «filtro» fra le righe che si vedono.)")
n = F.manca(s, "Il filtro costa 12,50 €.")
ver("«filtro» non compare" in n and "cerca = «filtro»" in n, "il prezzo di un'altra riga non passa", n)
ver(F.manca(s, "Il filtro qui si chiama «Oil filter» e costa 12,50 €.") == "" and F.la_verita(s, "Il filtro costa 12,50 €.") == "Il filtro costa 12,50 €.", "glielo dice una volta sola: puo' chiamarsi in un altro modo")
from app import quale_riga as QR  # noqa: E402
for t in ("Quanto costa il volo per Londra su voli-verdolini.test?", "Quanto costa la camera?", "quanto costa il biglietto del treno?", "Quanto viene la spedizione?"):
    ver(QR.prezzo_di(t) == [], f"non e' il nome di niente di preciso: {t}", QR.prezzo_di(t))
F.letto(s, "7. riga: FLT-2040 | Filtri olio | 18,90")
ver(F._prezzo(s, "Il filtro costa 18,90 €.") == "" and F.la_verita(s, "Il filtro costa 18,90 €.") == "Il filtro costa 18,90 €.", "trovato: va bene, anche se li' e' al plurale")
s = stato("Quanto costa il filtro?")
F.letto(s, "Ecco lo schermo.")
s["messages"].append({"role": "assistant", "tool_calls": [{"id": "1", "function": {"name": "pc_guarda_schermo", "arguments": "{}"}}]})
ver(F._prezzo(s, "Costa 18,90 €.") == "", "se l'ha visto in una foto qui non si puo' sapere")

# --- «vuoi che proceda?», a chi l'ha gia' chiesto
TROVA = "Su scarpe-verdolini.test trova le scarpe da corsa più economiche disponibili nel 43 e mettile nel carrello, senza comprarle."
VUOI = "Finora ho controllato solo la prima (Vento 2). Vuoi che proceda automaticamente con questa ricerca, oppure preferisci che ti dica quale modello controllo dopo?"
n = F.manca(sul_sito(TROVA), VUOI)
ver("vai avanti adesso" in n and "non fargli domande" in n, "lo aveva chiesto lui: si va avanti", n)
s = sul_sito(TROVA)
F.gesto(s, "pc_browser_clicca", {"nome": "Aggiungi al carrello"}, "(CONTROLLO: la pagina avvisa: «Aggiunto al carrello: Passo Leggero, taglia 43».)")
ver(F._a_meta(s, "Le ho messe nel carrello. Vuoi che proceda con l'acquisto?") == "", "nel carrello ci sono: comprare non l'aveva chiesto, e la domanda e' giusta")
ver(F._a_meta(sul_sito("Quanto costano le scarpe Vento 2 su scarpe-verdolini.test?"), "Costano 39,90 €. Vuoi che proceda con l'acquisto?") == "", "chi voleva solo un prezzo non si ritrova un ordine")
ver(F._a_meta(sul_sito(TROVA), "Quale modello preferisci, Vento 2 o Sprint 5?") == "", "una domanda vera resta una domanda")

# --- un'azione sui file che non ha cambiato niente non e' riuscita, anche se davanti c'e' il nome del computer (25/12/2026)
for testo, riuscita in (("PC1: Niente di fatto. NON riusciti 2: «a.txt»: non c'e'.", False), ("PC1: NON FATTO: nel Cestino «ricetta» puo' essere 2 cose diverse", False), ("Errore: non trovo quella cartella", False),
                        ("PC di casa: Errore: la cartella non c'e'", False), ("PC1 non risponde", False), ("PC1: Spostati in Fatture: 3, controllato.", True), ("PC1: Nel cestino: 1, controllato. «a.txt».", True),
                        ("PC1: NON ancora com'era (3 file spostati): rimessi 2, ne restano 1.", True)):
    s = stato("butta i file vecchi")
    F.file(s, {"azione": "cestina", "file": ["a.txt"]}, testo)
    ver(s["file_provati"][0][0] is riuscita, f"«{testo[:46]}»: {'qualcosa e cambiato' if riuscita else 'i file sono com erano'}", s["file_provati"])
    ver(bool(F._detto_dei_file(s, "Ho buttato i file vecchi nel cestino.")) != riuscita, "e «ho buttato i file» passa solo se e' vero", F._detto_dei_file(s, "Ho buttato i file vecchi nel cestino."))

# --- il posto dove dice di averli messi (25/12/2026: «ho estratto le foto in Nonna, sul desktop», ed erano nei Download)
for in_, args, risposta, sbagliato in (
        ("Download/foto-nonna", {"file": ["Download/foto-nonna.zip"], "cartella": "Desktop/Nonna"}, "Fatto. Ho creato la cartella Nonna sul desktop e ho estratto i 4 file dentro.", True),
        ("Desktop/Nonna", {"file": ["Download/foto-nonna.zip"]}, "Fatto. Ho estratto i 4 file nella cartella Nonna sul desktop.", False),
        ("Desktop", {"file": ["Download/welcome.txt"]}, "Ho letto welcome.txt nei Download e ho creato Desktop/benvenuto.txt con la traduzione.", False),
        ("Documenti/Fatture", {"file": ["*.pdf"], "cartella": "Download"}, "Ho spostato le 12 fatture che erano nei Download.", False),
        ("Documenti/Fatture", {"file": ["*.pdf"], "cartella": "Download"}, "Ho spostato le 12 fatture sul desktop.", True),
        ("Documenti/Fatture", {"file": ["*.pdf"], "cartella": "Download"}, "Ho spostato le 12 fatture nella cartella Fatture sul desktop.", False),   # la cartella giusta la nomina: basta quella
        ("Desktop/Lavoro", {"file": ["a.txt"], "cartella": "Documents"}, "Done: I moved it to your Documents folder.", False),
        ("Documenti", {"file": ["Desktop/a.txt"]}, "Done: a.txt is now in your Pictures folder.", True),
        ("Documenti/Ricette", {"file": ["Download/torta.pdf"]}, "Fatto. Se vuoi, di questa ricetta c'è anche una spiegazione in video.", False),
        ("Documenti/Ricette", {"file": ["Download/torta.mp4"]}, "Fatto: torta.mp4 è nei Video.", True),
        ("Documenti", {}, "Ho letto le cinque ricevute nella cartella Download e ho fatto il foglio Excel con il totale: 312,40 €.", False),   # dove ha letto non e' dove ha messo
        ("Desktop", {}, "Ho scritto il riassunto della ricevuta che avevi nei Documenti: si chiama riassunto.txt.", False), ("Documenti", {"file": ["relazione.docx"]}, "Ho fatto la copia. L'originale è rimasto sul desktop.", False),
        ("Desktop/Nonna", {"file": ["n.zip"]}, "Fatto: ho aperto lo zip dove volevi. L'originale è ancora nella cartella Download.", False), ("Desktop", {}, "Ho creato la lista. Nei documenti c'era già un file con lo stesso nome: non l'ho toccato.", False),
        ("Documenti", {"file": ["a.jpg"]}, "Ho trovato la foto e l'ho messa sul desktop.", True), ("Documenti", {"file": ["a.jpg"]}, "Sul desktop trovi la foto.", True), ("Documenti", {"file": ["a.jpg"]}, "La foto è nella cartella Download.", True),
        ("Immagini/Mare", {"file": ["*.jpg"], "cartella": "Immagini"}, "Fatto.", False)):
    s = stato("sistema i file")
    F.messi(s, "sposta", args, {"quanti": 4, "in": in_})
    F.file(s, {"azione": "sposta"}, f"PC1: Spostati in {in_}: a.")
    ver(bool(F._posto_sbagliato(s, risposta)[0]) is sbagliato, f"{'il posto e un altro' if sbagliato else 'il posto torna'}: «{risposta[:70]}» ({in_})", F._posto_sbagliato(s, risposta))
s = stato("estrai lo zip in Nonna sul desktop")
F.messi(s, "estrai", {"file": ["Download/n.zip"]}, {"quanti": 2, "in": "Download/n1"}), F.file(s, {"azione": "estrai"}, "PC1: Estratti 2 file in Download/n1.")
n = F.manca(s, "Fatto, le foto sono sul desktop.")
ver("il PC li ha messi in «Download/n1»" in n and F.manca(s, "Fatto, le foto sono sul desktop.") == "", "glielo si dice una volta sola", n)
ver(F.la_verita(s, "Fatto, le foto sono sul desktop.").endswith("Attenzione: quello che ho sistemato è in «Download/n1»."), "se insiste, il posto vero si aggiunge in fondo", F.la_verita(s, "Fatto, le foto sono sul desktop."))
s = stato("crea una cartella")
F.messi(s, "crea_cartella", {"in": "Desktop/A"}, {"quanti": 1, "in": "Desktop"}), F.messi(s, "sposta", {}, {"quanti": 0, "in": "Desktop"})
ver("messi_in" not in s, "una cartella creata, o niente di spostato: nessun posto da ricordare", s.get("messi_in"))

# ---- un'istruzione al posto del resoconto (25/12/2026)
for chiesto, risposta, torna in (
        ("Metti in fila i verbali e segna le decisioni nel file Decisioni", "Continua la lettura del verbale di marzo e aggiungi le decisioni al file.", True), ("Rinomina le foto con la data", "✓ Procedi con la rinomina delle altre foto.", True),
        ("Add the invoices to the program", "Now continue with the remaining invoices.", True), ("Trag die Rechnungen in das Programm ein", "Weiter mit den restlichen Rechnungen.", True),
        ("Metti in fila i verbali", "Ho messo in fila i verbali. Continua pure tu con le decisioni.", False), ("Come si fa a rinominare tante foto insieme?", "Continua a tenere premuto Ctrl e scegli le foto.", False),
        ("Rinomina le foto con la data", "Completato: le foto hanno la data nel nome.", False), ("Rinomina le foto con la data", "Finito, sono 12.", False), ("Quanto pesa la cartella Foto?", "Continua a crescere: 12 GB.", False)):
    s = stato(chiesto)
    ver(bool(F._un_ordine(s, risposta)) is torna, f"«{risposta[:60]}»: {'fallo tu, adesso' if torna else 'va bene'}", F._un_ordine(s, risposta))
for voce, menu_suo in (("Google One: piani e prezzi", False), ("Google Pixel 9a a 499 €", False), ("Google Maps", True), ("Google", True), ("DuckDuckGo privacy", True), ("Immagini", True)):   # 30/12/2026: un risultato che comincia con «Google» e' un risultato
    ver(bool(F._MENU_DEL_MOTORE.match(voce)) is menu_suo, f"«{voce}»: {'il menu del motore' if menu_suo else 'un risultato'}")
import time  # noqa: E402
inizio = time.time()
for x in ("continua " * 9000, " " * 60000, "ora, " * 20000, "completa " * 90):
    F._un_ordine(stato("Rinomina le foto"), x), F._UN_ORDINE.match(x)
ver(time.time() - inizio < 1, "testi enormi: in un attimo", round(time.time() - inizio, 2))

# «Quale intendi?»: ha gia' detto che non ha toccato niente, e sotto non lo ripete (26/12/2026)
vere = (F._non_cambiato, F._detto_dei_file)
F._non_cambiato = F._detto_dei_file = lambda *_a: "manca"
for quale, nota in (("non cambiato", "non è ancora fatto"), ("file", "i file non li ho toccati")):
    s = {"sul_pc": True, "rimandato": {quale}, "chiesto": "togli Marco dalla lista"}
    for detto in ("Di «Marco» ce ne sono due, e non voglio cambiare quello sbagliato: per ora non ho toccato niente.\n```scelta\nQuale intendi?\n- Marco Grassi\n- Marco Testa\n```",
                  "Non ho ancora cambiato nulla: mi manca l'ora.", "I tuoi file sono com'erano: mi dici quale Marco?"):
        ver(F.la_verita(s, detto) == detto, f"l'ha già detto lui: «{detto[:46]}…»", F.la_verita(s, detto))
    for detto in ("Fatto: ho tolto Marco dalla lista.", "Ho tolto Marco. Non ho toccato gli altri."):
        ver(nota in F.la_verita(s, detto), f"ma se dice che è fatto la verità si aggiunge: «{detto}»", F.la_verita(s, detto))
F._non_cambiato, F._detto_dei_file = vere
s = {"elenco_davanti": ("browser", "p", "1"), "dove_pc": {("browser", "p", "1"): "https://moveo.test/teatro"}, "browser_dove": {"1": "moveo.test"}, "premuti": set(), "titoli_pc": [], "elenchi_pc": {("browser", "p", "1"): {
    i: ("link", n, "") for i, n in enumerate(("Facebook (icona)", "Telegram", "Pinterest (logo)", "Google News", "RSS", "Gli articoli di Moveo sono anche su Google News.", "Biglietti e orari", "Come arrivare"), 1)}}}
ver(F._non_guardate(s) == ["Biglietti e orari", "Come arrivare"], "icone, social e frasi intere non sono altre pagine da guardare", F._non_guardate(s))
print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
