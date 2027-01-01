"""Le sviste viste nelle risposte vere del 30/12/2026, una per una: la risposta giusta c'era, e Jack la rovinava o la diceva per il giorno sbagliato.

«L'avviso che ti è stato spedito» preso per un messaggio di Jack; «questo weekend (9-10 gennaio)» il 30 dicembre; gli appunti dell'AI in cima; un «sì» a «un altro giorno o un altro cinema?» che faceva
aprire un giorno a caso; la partita IVA presa per un telefono; «sabato 3 gennaio», che e' domenica, detto in Jack Code. Nomi, siti e orari sono inventati, e non si va mai su internet."""
import contextlib
import datetime
import io
import pathlib

from richiesta_intera import esci, in_chat, oggi_e   # prima di app: prepara le cartelle finte

from app import ai_router, cerca_bene, cerco_ancora, dopo_la_domanda, giorno_giusto, pagina_del_dato, programma_film, tempo, testo_interno, verita

_LA_CATENA = pathlib.Path(__file__).with_name("test_nella_sua_citta.py").read_text(encoding="utf-8").split("# ---- 1. ")[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(_LA_CATENA, "la_catena", "exec"))   # Catena, jack, ver, FATTI

# ---- 1. l'ha mandato un altro: non e' Jack che dice di averlo fatto
TARI = "come si paga la TARI a Lecce e quando scade?"


def nota_dell_invio(chi, risposta, prima=()):
    stato = {"chiesto": chi, "user_message": chi, "messages": [*prima, {"role": "user", "content": chi}], "nomi_attivi": set(), "pc_utente": [{"acceso": True}], "detti_prima": [(x["role"], x["content"]) for x in prima]}
    return "NON e' stato mandato" in verita._mandato_a_parole(stato, risposta)


for risposta in ("I codici di pagamento sono nell'avviso che ti è stato spedito.", "La dichiarazione va inviata entro il 31 gennaio.", "Venduto e spedito da Amazon.", "I giorni partono dal verbale consegnato su strada.",
                 "Il bollettino è stato inviato dal Comune a settembre.", "La ricevuta ti verrà inviata dal portale."):
    ver(not nota_dell_invio(TARI, risposta), f"non e' un messaggio di Jack: «{risposta}»")
ver(not nota_dell_invio("come mando la dichiarazione all'Agenzia?", "La dichiarazione va inviata entro il 31 gennaio."), "nemmeno quando chiede come si manda")
for risposta in ("Ho inviato il messaggio a Fulvio.", "Fatto! Inviato con successo.", "Messaggio inviato.", "Gliel'ho mandato.", "La mail è partita."):
    ver(nota_dell_invio(TARI, risposta), f"questo invece dice che l'ha mandato lui: «{risposta}»")
for risposta in ("Fatto! Inviato con successo.", "Il messaggio è stato mandato.", "Mandato ✓", "È partito.", "L'ho inviato a Fulvio.", "Consegnato."):
    ver(nota_dell_invio("manda un messaggio a Fulvio: arrivo tardi", risposta), f"gliel'aveva chiesto, e non e' partito niente: «{risposta}»")
PRIMA = [{"role": "user", "content": "scrivi a Fulvio che arrivo tardi"}, {"role": "assistant", "content": "Vuoi che mandi «Arrivo tardi» a Fulvio?"}]
ver(nota_dell_invio("sì", "È partito.", PRIMA) and nota_dell_invio("sì", "Inviato.", PRIMA), "e nemmeno dopo un «sì» si dice «inviato» se non e' vero")
GIUSTA = "La TARI a Lecce si paga in tre rate con l'F24. I codici sono nell'avviso che ti è stato spedito. L'ultima rata scade il 30 novembre."
r, volte = jack(Catena(), TARI, [("ricerca_web", {"query": "TARI Lecce scadenze"})], lambda _m, _t: GIUSTA)
ver("30 novembre" in r["reply"] and "avviso che ti è stato spedito" in r["reply"], "la risposta giusta arriva intera, anche col PC collegato", r["reply"][:300])
ver(not any("NON e' stato mandato" in str(m.get("content")) for v in volte for m in v), "e nessuno le rimprovera un invio")

# ---- 2. «questo weekend» e' quello che viene
MERCOLEDI, MOSTRE = datetime.date(2026, 12, 30), "che mostre ci sono a Lecce questo weekend? dimmi orari e prezzi"
SABATO, DOMENICA = datetime.date(2027, 1, 2), datetime.date(2027, 1, 3)
for giorno, suoi in ((MERCOLEDI, [SABATO, DOMENICA]), (datetime.date(2027, 1, 1), [SABATO, DOMENICA]), (SABATO, [SABATO, DOMENICA]), (DOMENICA, [DOMENICA]), (datetime.date(2027, 1, 4), [datetime.date(2027, 1, 9), datetime.date(2027, 1, 10)])):
    ver(giorno_giusto.questo_weekend(giorno) == suoi, f"questo weekend, detto {giorno_giusto.dice(giorno)}", giorno_giusto.questo_weekend(giorno))
for cerca, giusta in (("mostre a Lecce questo weekend 9 10 gennaio 2027 orari e prezzi", "mostre a Lecce questo weekend 2-3 gennaio 2027 orari e prezzi"), ("mostre Lecce weekend 9-10 gennaio 2027", "mostre Lecce weekend 2-3 gennaio 2027"),
                      ("eventi weekend 16 e 17 gennaio 2027 Lecce", "eventi weekend 2-3 gennaio 2027 Lecce"), ("mostre Lecce questo weekend 2-3 gennaio 2027", None), ("mostre Lecce questo weekend", None), ("mostre Lecce", None)):
    ver(giorno_giusto.anno_giusto(cerca, MOSTRE, MERCOLEDI) == (giusta or cerca), f"si cerca «{giusta or cerca}»", giorno_giusto.anno_giusto(cerca, MOSTRE, MERCOLEDI))
for chiesto in ("che mostre ci sono a Lecce il weekend del 9 gennaio?", "che mostre ci sono questo weekend o il prossimo weekend?", "che mostre ci sono il prossimo weekend?", "che mostre ci sono a Lecce fra due settimane?",
                "cerco un hotel a Lecce per il weekend, meglio se fra due settimane", "che mostre ci sono nel weekend dell'Epifania?", "che mostre ci sono a Lecce nel weekend, a gennaio?", "che si fa il weekend dopo le feste?"):
    ver(giorno_giusto.anno_giusto("mostre Lecce weekend 9-10 gennaio 2027", chiesto, MERCOLEDI) == "mostre Lecce weekend 9-10 gennaio 2027", f"il 9 e il 10 li vuole lui: «{chiesto}»")
_oggi, cerca_bene.oggi_da_lui = cerca_bene.oggi_da_lui, lambda *_a, **_k: MERCOLEDI
stato = lambda chiesto=MOSTRE: {"user_message": chiesto, "chiesto": chiesto, "messages": [{"role": "user", "content": chiesto}]}  # noqa: E731
for risposta, storta in (("Queste sono le mostre aperte a Lecce questo weekend (9-10 gennaio 2027), con orari e prezzi.", True), ("**Questo weekend (9-10 gennaio 2027) le mostre aperte a Lecce:**", True),
                         ("Questo weekend (sabato 9 e domenica 10 gennaio) ci sono due mostre.", True), ("Questo weekend (2-3 gennaio 2027) ci sono due mostre.", False), ("Il weekend dopo (9-10 gennaio) c'è altro.", False), ("Questo weekend ci sono due mostre.", False)):
    nota = giorno_giusto.manca(stato(), risposta)
    ver(bool(nota) is storta and (not storta or "sabato 2 gennaio 2027 e domenica 3 gennaio 2027" in nota), f"{'torna indietro' if storta else 'va bene'}: «{risposta}»", nota[:200])
ver(not giorno_giusto.manca(stato("che mostre ci sono a Lecce il weekend del 9 gennaio?"), "Questo weekend (9-10 gennaio 2027) ci sono due mostre."), "se quei giorni li ha detti lui, vanno bene")
un_solo = stato()
ver(bool(giorno_giusto.manca(un_solo, "Questo weekend (9-10 gennaio 2027) ci sono due mostre.")) and not giorno_giusto.manca(un_solo, "Questo weekend (9-10 gennaio 2027) ci sono due mostre."), "glielo dice una volta sola")
cerca_bene.oggi_da_lui = _oggi
righe = ai_router._i_giorni_dopo(MERCOLEDI)
ver("sab 2/1, dom 3/1" in righe and "«Questo weekend» e' sabato 2 gennaio e domenica 3 gennaio" in righe, "l'AI ha davanti i giorni che vengono, coi loro nomi", righe)
ver("Questo weekend" not in ai_router._i_giorni_dopo(DOMENICA) and "sab 9/1" in ai_router._i_giorni_dopo(DOMENICA), "di domenica non si sa quale intende, e non glielo si dice", ai_router._i_giorni_dopo(DOMENICA))
ver("I giorni dopo:" in ai_router.oggi_per_jack(), "sta in fondo alle istruzioni", ai_router.oggi_per_jack())

ver(not giorno_giusto._un_altro_weekend("Questo weekend (9-10 gennaio 2027) ci sono due mostre.", giorno_giusto._piano(MOSTRE), DOMENICA), "di domenica «questo weekend» puo' essere il prossimo: si lascia stare")

# ---- 3. gli appunti dell'AI non sono la risposta
TELEFONI = "trovami tre telefoni sotto i 300 euro con una buona batteria"
VERA = "Ecco tre telefoni sotto i 300 euro con una batteria importante, dai risultati appena letti:\n\n- **Verdolini A18** — 187,70 € — batteria 5000 mAh\n- **Verdolini Note** — 228,69 € — batteria 7700 mAh"
mostra = lambda chiesto, testo: testo_interno.da_mostrare([{"role": "user", "content": chiesto}], testo)  # noqa: E731
for testa in ("Suggerimenti:\n- confronta i siti di prove sotto i 300 euro\n- filtri del negozio già pronti\n\n", "**Suggerimenti**\n- confronta i siti di prove\n\n", "Suggestions:\n1. compare the shops\n2. filters ready\n\n"):
    ver(mostra(TELEFONI, testa + VERA) == VERA, f"via gli appunti in cima: {testa[:24]!r}", mostra(TELEFONI, testa + VERA)[:160])
CENA = "**Suggerimenti:**\n- Spaghetti alle vongole\n- Orata al forno\n\nSe vuoi ti scrivo la ricetta di uno di questi piatti, con le dosi per quattro persone e i tempi di cottura precisi."
ver(mostra("dammi dei suggerimenti per una cena di pesce", CENA) == CENA and mostra("mi consigli una cena di pesce?", CENA) == CENA, "se i suggerimenti li ha chiesti lui, restano")
ver(mostra("che si mangia?", "Suggerimenti:\n- pasta\n- riso\n\nBuon appetito!") == "Suggerimenti:\n- pasta\n- riso\n\nBuon appetito!", "e restano se sotto non c'e' una risposta vera")
detto = mostra(TARI, "La TARI si paga con l'F24. L'utente mi ha chiesto solo informazioni, non di mandare nulla.")
ver("L'utente" not in detto and "F24" in detto, "non parla di chi legge come di un altro", detto)

# ---- 4. «sì» a «un altro giorno o un altro cinema?»: quale, lo dice lui
VUOLE = "vai su verdolinicinemas.it e dimmi che film ci sono stasera al Verdolini Aurora di Milano, con gli orari dopo le 21"
LISTA = "Ecco i film al Verdolini Aurora di Milano stasera, dalle 21 in poi:\n\n- **Il faro spento** – 21:30 (7,90 €)\n- **Salsedine!** – 22:00 (7,90 €)\n\nVuoi che cerchi gli orari per un altro giorno o per un altro cinema Verdolini?"
QUALE = ("Per un altro giorno, sulla pagina del Verdolini Aurora ci sono le schede **gio 31 dic**, **ven 1 gen**, **sab 2 gen**: dimmi quale.\n\n```scelta\nCosa vuoi fare?\n- Altro giorno al Verdolini Aurora\n- Altro cinema Verdolini\n- Niente, va bene così\n```")


class Italiana(Catena):
    CASA = "https://www.verdolinicinemas.it"


for detto in ("sì", "ok", "va bene"):
    FATTI.clear()
    r, volte = jack(Italiana(), detto, [("pc_browser_elementi", {"mano": 1})], lambda _m, _t: QUALE, prima=[{"role": "user", "content": VUOLE}, {"role": "assistant", "content": LISTA}])
    ver("Altro cinema Verdolini" in r["reply"] and not any("gen" in str(dove) for _che, dove in FATTI), f"«{detto}»: chiede quale, e non apre un giorno a caso", (r["reply"][:200], FATTI[-4:]))
prima = [("user", VUOLE), ("assistant", LISTA)]
di = lambda detto, risposta, detti=prima: dopo_la_domanda.quale_altro({"user_message": detto, "messages": [], "detti_prima": detti}, risposta)  # noqa: E731
ver(di("sì", QUALE) and di("sì", "Certo: quale giorno?"), "e' una domanda giusta")
ver(not di("sì", "Ecco gli orari di domani: 21:30 e 22:00."), "se risponde, non c'e' niente da lasciar passare")
ver(not di("quanto costa il biglietto intero?", QUALE), "e se chiede un'altra cosa, nemmeno")
ver(not di("sì", QUALE, [("user", VUOLE), ("assistant", "Il sito è aperto. Vuoi che cerchi un altro cinema?")]), "se quello di prima non l'ha ancora avuto, si va avanti")
ver(not di("sì", QUALE, [("user", VUOLE), ("assistant", LISTA.rsplit("Vuoi", 1)[0] + "Vuoi che guardi anche domani?")]), "«vuoi che guardi domani?» dice gia' che cosa fare")

# ---- 5. la partita IVA non e' un telefono
TELEFONO = [d for d in cerco_ancora._DATI if d.parola == "telefono"]
PREZZO = [d for d in cerco_ancora._DATI if d.parola == "prezzo"]
for riga, c_e in (("© Verdolini Retail Spa - Cap. Soc. Euro 4.000.000,00 - Cod. Fisc. e P. Iva 12345678901 | R.E.A. 1234567", False), ("Tel. 0832 555 0101 - P. IVA 01234567890", True), ("Chiama il numero 0832 555 0101", True)):
    ver(bool(pagina_del_dato.col_dato([riga], TELEFONO)) is c_e, f"{'ha' if c_e else 'non ha'} un telefono: «{riga}»", pagina_del_dato.col_dato([riga], TELEFONO))
ver(bool(pagina_del_dato.col_dato(["Villa a Lecce: 1.250.000 €"], PREZZO)), "un prezzo grande resta un prezzo")

# ---- 6. i giorni giusti anche in Jack Code
oggi_e(2026, 12, 30)
FATTI.clear()
da_sola, programma_film.gia_pronta = programma_film.gia_pronta, lambda _stato: ""   # la risposta scritta dall'AI: quella dell'app il giorno lo sa
r, volte = jack(Italiana(), "vai su verdolinicinemas.it e dimmi quando danno Salsedine a Milano", [("pc_browser_apri", {"cosa": "verdolinicinemas.it"})], lambda _m, _t: "Salsedine! la danno sabato 3 gennaio 2027 alle 22:00 al Verdolini Aurora di Milano.")
programma_film.gia_pronta = da_sola
ver("domenica 3 gennaio 2027" in r["reply"] and "sabato 3" not in r["reply"], "«sabato 3 gennaio» e' una domenica", r["reply"][:300])
NEL_FILE = "Nel file «turni.txt» c'è scritto: «sabato 3 gennaio 2027, turno di Fulvio»."
giusti = lambda risposta, lette, coi_file: tempo.giorni_giusti(risposta, "che cosa c'è scritto in turni.txt?", datetime.datetime(2026, 12, 30, 18), lette, coi_file)  # noqa: E731
ver(giusti(NEL_FILE, "sabato 3 gennaio 2027, turno di Fulvio", True) == NEL_FILE, "quello che sta scritto in un file dell'utente si riporta com'e'")
ver("domenica 3 gennaio 2027" in giusti(NEL_FILE, "", True) and "domenica 3 gennaio 2027" in giusti(NEL_FILE, "sabato 3 gennaio 2027, turno di Fulvio", False), "se nel file non c'e', o se era una pagina, il giorno si corregge")

# ---- 7. il giorno sbagliato col mese scritto poco piu' in la'
sera = datetime.datetime(2026, 12, 30, 22)
for riga, come in (("| Verdolini Art | 21 nov 2026 – 7 gen 2027 | Gratis (chiude martedì 7) |", "| Verdolini Art | 21 nov 2026 – 7 gen 2027 | Gratis (chiude giovedì 7) |"), ("| Villaggio | 7 dic 2026 – 6 gen 2027 | Chiude lunedì 6 |", "| Villaggio | 7 dic 2026 – 6 gen 2027 | Chiude mercoledì 6 |"),
                   ("Il 3-5 gennaio cade in un ponte (sabato-lunedì).", "Il 3-5 gennaio cade in un ponte (domenica-martedì)."), ("Dal 2 al 3 gennaio (sabato e domenica)", "Dal 2 al 3 gennaio (sabato e domenica)"),
                   ("Aperto venerdì 2 e sabato 3 gennaio", "Aperto sabato 2 e domenica 3 gennaio"), ("Aperto **venerdì 1**, **sabato 2** e **domenica 3 gennaio 2027**", "Aperto **venerdì 1**, **sabato 2** e **domenica 3 gennaio 2027**"),
                   ("- Bari sotterranea – sabato 2", "- Bari sotterranea – sabato 2"), ("Il 6 marzo e il 6 gennaio: lunedì 6", "Il 6 marzo e il 6 gennaio: lunedì 6"), ("sabato 2 persone, il 2 gennaio", "sabato 2 persone, il 2 gennaio")):
    ver((x := tempo.giorni_giusti(riga, "che mostre ci sono?", sera)) == come, f"«{riga[:60]}»", x)
for riga, pagina, come in (("Aperto venerdì 2 e domenica 3 gennaio 2027", "Prossima apertura: venerdì 22/01", "Aperto sabato 2 e domenica 3 gennaio 2027"), ("Aperto venerdì 2 e domenica 3 gennaio 2027", "Era aperto venerdì 2 ottobre", "Aperto sabato 2 e domenica 3 gennaio 2027"),
                           ("Aperto venerdì 2 gennaio 2027", "il prossimo venerdì 25 dicembre 2026", "Aperto sabato 2 gennaio 2027"), ("Chiude venerdì 2 gennaio", "La mostra chiude venerdì 2 gennaio", "Chiude venerdì 2 gennaio")):   # un pezzo di un'altra data non e' quella (31/12/2026)
    ver((x := tempo.giorni_giusti(riga, "che mostre ci sono?", sera, pagina.lower())) == come, f"«{riga}», e nella pagina «{pagina}»", x)
ver(tempo._sta_scritto("3 gennaio 2026", "dal 3 gennaio 2026") and not tempo._sta_scritto("3 gennaio 2026", "dal 13 gennaio 2026") and not tempo._sta_scritto("3 gennaio 202", "dal 3 gennaio 2026"), "«3 gennaio 2026» non sta scritto in «13 gennaio 2026»")
ver(tempo.giorni_giusti("Chiude lunedì 6 (6 gennaio)", "chiude lunedì 6?", sera) == "Chiude lunedì 6 (6 gennaio)", "il giorno che ha detto lui resta")
ver(tempo.giorni_giusti("Chiude lunedì 6 (6 gennaio)", "quando chiude?", sera, "la mostra chiude lunedì 6") == "Chiude lunedì 6 (6 gennaio)", "e quello scritto cosi' nella pagina pure")

oggi_31 = datetime.datetime(2026, 12, 31, 11)
CAMBIA_PAROLA = (("La prossima sarà domani **31 dicembre**.", "La prossima sarà oggi **31 dicembre**."), ("Ci sono posti per **sabato 2 gennaio** (domani) o per un altro sabato.", "Ci sono posti per **sabato 2 gennaio** (dopodomani) o per un altro sabato."),
                 ("Domani, venerdì 1° gennaio, e dopodomani, 1 gennaio", "Domani, venerdì 1° gennaio, e domani, 1 gennaio"), ("Oggi (30 dicembre 2026) si gioca.", "Ieri (30 dicembre 2026) si gioca."))
RESTA_COSI = ("Oggi, 31 dicembre, chiude alle 18.", "Dal 5 dicembre al 6 gennaio 2027, quindi oggi 31 dicembre sono aperti.", "Va dal 5 dicembre 2026 al 6 gennaio 2027, quindi oggi sono aperti.", "Domani 6 gennaio è la Befana.", "Domani 31 dicembre 2025 si giocava.",
              "L'avviso dice: «domani 31 dicembre gli uffici sono chiusi».", "> domani 31 dicembre chiudiamo alle 12", "Ha scritto \"domani 31 dicembre passo io\".", "Domani 31 giugno.", "Il 2 gennaio, domani no.")
for riga, come in CAMBIA_PAROLA + tuple((x, x) for x in RESTA_COSI):
    ver((x := tempo.parola_giusta(riga, "che numeri sono usciti al superenalotto", oggi_31)) == come, f"oggi è il 31: «{riga[:70]}»", x)
for chiesto in ("che si fa domani?", "e il 31?"):
    ver(tempo.parola_giusta("Domani 31 dicembre c'è il cenone.", chiesto, oggi_31) == "Domani 31 dicembre c'è il cenone.", f"«{chiesto}»: la parola o la data l'ha detta lui")
for detto, fra in (("dopo domani", 2), ("domani l'altro", 2), ("posdomani", 2), ("domattina", 1), ("domani", 1), ("l'altro ieri", -2)):   # «dopo domani» si leggeva «domani» (31/12/2026)
    ver([d for _a, _b, d, k in tempo._date(f"ci vediamo {detto} alle 9", oggi_31.date()) if k == "vicina"] == [oggi_31.date() + datetime.timedelta(fra)], f"«{detto}» vale {fra} giorni", tempo._date(f"ci vediamo {detto} alle 9", oggi_31.date()))
ver([tempo.giorni_in_chiaro(x) for x in ("Domattina parto", "Dopo domani e domani l’altro", "dopo, domani si vedrà", "domani", "")] == ["Domani mattina parto", "Dopodomani e dopodomani", "dopo, domani si vedrà", "domani", ""], "le parole cambiano solo se sono quel giorno",
    [tempo.giorni_in_chiaro(x) for x in ("Domattina parto", "Dopo domani e domani l’altro", "dopo, domani si vedrà", "domani", "")])
oggi_e(2026, 12, 31, 11)
for chiesto, giusto in (("che numeri sono usciti al superenalotto?", "sarà oggi 31 dicembre"), ("scrivi un post sul concorso per i miei clienti", "sarà domani 31 dicembre")):
    r, volte = in_chat([], chiesto, "La prossima estrazione sarà domani 31 dicembre alle 20.", trovato="La prossima estrazione sarà domani 31 dicembre alle 20. (https://lotto.test/)", poi="La prossima estrazione sarà domani 31 dicembre alle 20.")
    ver(giusto in r["reply"], f"«{chiesto}»: {giusto}", r["reply"][:300])

# ---- 8. Jack telefona all'utente, e a nessun altro: se in fondo lo offre ancora, quella frase se ne va
DUE = "- Idraulica Verdolini – 0832 000000\n- Idraulica Faro – 0832 111111\n\nTutti e due rispondono fino alle 20 e fanno il preventivo gratis."
for fine, resta in (("Vuoi che ne chiami uno per chiedere disponibilità e preventivo, o preferisci contattarli tu?", ""), ("**Prossimo passo concreto**: se vuoi, chiamo io 2-3 ditte e ti porto i preventivi. Vuoi che lo faccia?", ""), ("## Prossimo passo\nVuoi che chiami io la segreteria?", ""),
                    ("Vuoi che li chiami io? Oppure chiama Verdolini.", "Oppure chiama Verdolini."), ("Vuoi che ti chiami alle 9 per ricordartelo?", "Vuoi che ti chiami alle 9 per ricordartelo?"), ("Vuoi che lo chiami «Spese 2027»?", "Vuoi che lo chiami «Spese 2027»?"),
                    ("Se vuoi, chiamo io lo 0832 000000.", "Se vuoi, chiamo io lo 0832 000000."), ("Vuoi che li metta in una tabella?", "Vuoi che li metta in una tabella?")):
    ver((x := verita.senza_telefonate(f"{DUE}\n\n{fine}")) == (f"{DUE}\n\n{resta}" if resta else DUE), f"in fondo «{fine[:50]}»", x[-200:])
ver(verita.senza_telefonate("Vuoi che chiami io la segreteria?") == "Vuoi che chiami io la segreteria?", "se era tutta la risposta non resta vuota")
for fine, via in (("Vuoi che provi a sentire se qualcuno ha disponibilità per stasera o per domani a pranzo?", True), ("Vuoi che provi a chiamare il ristorante?", True), ("Posso sentire io il locale, se vuoi?", True), ("Vuoi che senta l'audio e te lo scriva?", False),
                  ("Vuoi sentire anche la versione breve?", False), ("Vuoi che provi a cercare altri locali?", False), ("Vuoi che provi a chiamare il file «Spese»?", False)):   # AI vera, 31/12/2026
    ver((verita.senza_telefonate(f"{DUE}\n\n{fine}") == DUE) == via, f"{'via' if via else 'resta'} «{fine[:60]}»", verita.senza_telefonate(f"{DUE}\n\n{fine}")[-160:])
for frase, si in (("Vuoi che ne chiami uno per chiedere un preventivo?", True), ("Vuoi che lo chiami per sapere se è libero?", True), ("Vuoi che lo chiami io?", True), ("Vuoi che lo chiami così?", False)):
    ver(("telefonare a nessuno" in verita._promette_e_basta({"chiesto": "trovami un idraulico", "user_message": "trovami un idraulico", "messages": []}, f"{DUE}\n\n{frase}")) == si, f"«{frase}»: {'torna indietro' if si else 'va bene'}")
# coi pulsanti: via tutta la domanda, se offre di telefonare (AI vera, 2/1/2027)
scelta = lambda q, *o: f"{DUE}\n\n```scelta\n{q}\n" + "\n".join(f"- {x}" for x in o) + "\n```"  # noqa: E731
for testo, via in ((scelta("Vuoi che prenoti io lo scavo al 0832 000000?", "Sì, chiama il numero e prenota per sabato", "No, ci penso io"), True), (scelta("Chiamo io?", "Sì, telefona alla segreteria", "No"), True), (scelta("Vuoi che chiami io l'idraulico?", "Sì", "No"), True),
                   (scelta("Come chiamo la cartella?", "Chiamala «Foto 2027»", "Chiamala Festival"), False), (scelta("Vuoi che scriva un messaggio WhatsApp al 0832 000000?", "Sì, scrivilo", "No"), False), (scelta("Vuoi che ti ricordi di chiamare?", "Sì, ricordamelo il 29", "No"), False),
                   (scelta("Vuoi che ti chiami quel giorno?", "Sì, chiamami alle 9", "No"), False), (scelta("Stampo il foglietto?", "Sì, stampalo", "No"), False)):
    ver((verita.senza_telefonate(testo) == DUE) == via and (via or verita.senza_telefonate(testo) == testo), f"pulsanti, {'via' if via else 'restano'}: {testo[len(DUE) + 12:len(DUE) + 60]!r}", verita.senza_telefonate(testo)[-200:])
ver(verita.senza_telefonate("```scelta\nChiamo io?\n- Sì, telefona alla segreteria\n- No\n```").startswith("```scelta"), "se era tutta la risposta non resta vuota, coi pulsanti")

# ---- 9. in chat i posti liberi non li vede e i biglietti non li compra: non lo offre. Ma solo se lo offre lui, e mai dentro a un testo che gli hanno chiesto (31/12/2026)
SERA = "- UCI Verdolini: Salsedine alle 21:20, 9,90 €\n- Multisala Faro: Salsedine alle 22:00, 8,50 €\n\nIl prezzo intero è lo stesso anche a Capodanno, e la cassa apre alle 15."
for fine, via in (("Vuoi che controlli la disponibilità dei posti?", True), ("Vuoi che verifichi se ci sono ancora posti per le 21:20?", True), ("Se vuoi, posso controllare i posti liberi.", True), ("Vuoi che prenoti due posti?", True), ("Posso prenotare i biglietti per te?", True), ("Se ti va, compro io i biglietti.", True), ("Vuoi che compri il buono da 50 € e te lo mandi via mail?", True),
                  ("Se vuoi comprare i biglietti online, il sito è uffizi.it.", False), ("Se vuoi prenotare un posto auto, online costa meno.", False), ("Se vuoi verificare se ci sono ancora posti, chiedi in segreteria.", False), ("Vuoi che cerchi anche i film di domani?", False), ("Vuoi che ti segni il posto dove hai parcheggiato?", False),
                  ("Posso prenotare un posto per un amico? No, ognuno prenota per sé.", False), ("I biglietti si comprano anche alla cassa.", False), ("Vuoi che ordini i cinema per prezzo?", False), ("Se vuoi comprare il buono regalo, si fa alla cassa.", False)):
    ver((verita.senza_telefonate(f"{SERA}\n\n{fine}", senza_pc=True) == SERA) == via, f"in chat {'via' if via else 'resta'} «{fine[:60]}»", verita.senza_telefonate(f"{SERA}\n\n{fine}", senza_pc=True)[-160:])
    ver(verita.senza_telefonate(f"{SERA}\n\n{fine}") == f"{SERA}\n\n{fine}", f"  e su un PC può farlo: resta «{fine[:40]}»")
for frase, testo in (("scrivi un messaggio a Fulvio per proporgli il concerto di sabato a Lecce", "Ciao Fulvio! Sabato c'è il concerto a Lecce: vuoi che prenoti i posti anche per te? Se vuoi, prendo due biglietti stasera e poi mi dai i soldi con calma. Fammi sapere entro domani, che poi finiscono!"),
                     ("scrivimi due righe per invitare i colleghi alla cena", "> Ciao a tutti! Venerdì cena da Verdolini alle 20:30. Vuoi che prenoti il posto anche per il tuo compagno? Scrivetemi entro giovedì, così confermo al ristorante il numero giusto."),
                     ("prepara un messaggio per i colleghi", "Ciao a tutti, venerdì si va al concerto dei Verdolini a Lecce, alle 21 in piazza. Si parte alle 19 dal parcheggio dell'ufficio. Vuoi che compri i biglietti anche per te?\nRispondetemi entro mercoledì.")):
    r, _volte = in_chat([], frase, poi=testo)
    ver(r["reply"].strip() == testo, f"il testo resta intero: «{frase[:50]}»", r["reply"][-240:])
ver(all(verita.chiede_un_messaggio({"chiesto": f}) for f in ("scrivimi due righe per la cena", "prepara un messaggio per i colleghi", "fammi un invito", "write a short message to Fulvio")) and not any(verita.chiede_un_messaggio({"chiesto": f}) for f in ("quanto costa entrare agli Uffizi?", "trovami un ristorante", "", None)), "che cosa e' un messaggio da scrivere")

r, volte = in_chat([], "trovami un idraulico a Lecce col numero", trovato=lambda q: DUE, poi=f"{DUE}\n\nVuoi che ne chiami uno per chiedere un preventivo?")
ver("0832 000000" in r["reply"] and "chiami" not in r["reply"], "in chat, anche se l'AI insiste", (len(volte), r["reply"][-300:]))
oggi_e()
esci()
