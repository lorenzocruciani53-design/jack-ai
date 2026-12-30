"""«La bici 12 non compare nell'elenco», e nell'elenco c'e' (app/non_trovato.py, 25/12/2026). Senza AI."""
import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_API_KEY="", ANTHROPIC_API_KEY="", R2_ACCOUNT_ID="")
os.environ.setdefault("SECRET_KEY", "prova")

from app import elenco_visto as V, fine_lavoro as L, non_trovato as N  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:900]}")


BICI = """Finestra «Ruote di Lago - Noleggio biciclette». Per cliccare usa pc_clicca_elemento con numero e nome.
1. voce di menu: Noleggi
2. voce di menu: Biciclette
3. voce di menu: File
(Tabella, colonne: Numero | Modello | Colore | Stato)
4. riga: 1 | City uomo | grigia | Libera [cursore qui]
5. riga: 7 | Elettrica | rossa | Fuori
6. riga: 12 | City donna | rossa | Libera
7. riga: 22 | City donna | rossa | Libera
8. pulsante: Dettagli
9. pulsante: Chiudi"""


def stato(chiesto, *letture, azione="schermo_elementi", **altro):
    s = {"sul_pc": True, "pc_id": "p1", "chiesto": chiesto, "user_message": chiesto, "messages": [], "nomi_attivi": "pc_clicca_elemento pc_browser_clicca calcola", **altro}
    for testo in letture:
        V.segna(s, "p1", azione, {"mano": 1}, {"ok": True, "testo": testo})
        L.letto(s, testo)
    return s


CATENA = "Nel programma del noleggio la bici 12 ha la catena rotta: mettila in riparazione."
n = L.manca(stato(CATENA, BICI), "La bici 12 non compare nell'elenco attuale (massimo numero 22, City donna rossa libera). È fuori catalogo o già prenotata. Vuoi cercare un'altra bici o cambiare obiettivo?")
ver("«12 | City donna | rossa | Libera»" in n and '{"nome": "12"}' in n, "nega la bici 12, che ha davanti: gli si rimette davanti la riga, anche se finisce con una domanda", n)
for r in ("La bici 12 non è libera.", "La bici 12 non risulta disponibile.", "Ho messo la bici 12 in riparazione.", "La bici 12 non compare più nell'elenco."):
    ver(not N.era_li(stato(CATENA, BICI), CATENA, r), f"va bene: «{r}»", N.era_li(stato(CATENA, BICI), CATENA, r))
ver(not N.era_li(stato("Metti in riparazione la bici 13", BICI), "Metti in riparazione la bici 13", "La bici 13 non compare nell'elenco."), "la 13 non c'e' davvero")
ver(not N.era_li(stato(CATENA, BICI, concluso=True), CATENA, "La bici 12 non compare nell'elenco."), "dopo aver finito il lavoro non si guarda")

SOCI = "Finestra «Palestra».\n1. riga: Rossi Anna | 1980 | Latina\n2. riga: Rossi Ugo | 1975 | Sora\n3. riga: Verdolini Carla | 1990 | Fondi"
for chiesto, detto, riga in (("Dimmi il telefono di Anna Rossi", "Non trovo il telefono di Anna Rossi nell'elenco.", "Rossi Anna | 1980"), ("che telefono ha la signora Carla Verdolini?", "La signora Carla Verdolini non è presente.", "Verdolini Carla"),
                             ("Che telefono ha Luca Rossi?", "Luca Rossi non è presente nell'elenco.", ""), ("Che telefono ha Carla Bianchi?", "Non trovo Carla Bianchi.", "")):
    v = N.era_li(stato(chiesto, SOCI), chiesto, detto)
    ver(riga in v if riga else not v, f"«{detto}»: " + (f"c'e' «{riga}…»" if riga else "e' vero"), v)
MENU = "Mano 1: «Trattoria» (https://trattoria-verdolini.test/menu)\n1. link: Home\n2. link: Contatti\n· Tiramisù della casa 5 €\n· Panna cotta 4 €"
v = N.era_li(stato("quanto costa il tiramisù?", MENU, azione="browser_leggi"), "quanto costa il tiramisù?", "Il tiramisù non è presente nella pagina.")
ver("Tiramisù della casa 5 €" in v, "anche in una pagina, e con gli accenti", v)
for chiesto, detto, testo in (("how much is bike 12?", "I couldn't find bike 12 in the list.", BICI), ("wo ist Fahrrad 12?", "Fahrrad 12 wurde nicht gefunden.", BICI), ("¿dónde está la bici 12?", "No encuentro la bici 12.", BICI), ("où est le vélo 12 ?", "Je ne trouve pas le vélo 12.", BICI)):
    ver("«12 | City donna" in N.era_li(stato(chiesto, testo), chiesto, detto), f"«{detto}»", N.era_li(stato(chiesto, testo), chiesto, detto))

# ---- non l'ho trovato: vuoi che cerchi?
SETTE = "Nel programma del noleggio guarda chi ha la bici numero 7 e per che ora deve riportarla."
s = stato(SETTE, BICI)
n = N.cerca_ancora(s, "Non ho trovato l'ora prevista per il rientro. Vuoi che cerco tra le altre voci del menu o cerchi un orario specifico?", L._dove_altro(s))
ver("fallo adesso" in n and "«Noleggi»" in n and "«Biciclette»" in n and "«Dettagli»" in n and "«File»" not in n and "«Chiudi»" not in n, "«vuoi che cerco tra le altre voci?»: si', e gli si dice quali non ha mai aperto", n)
L.gesto(s, "pc_clicca_elemento", {"nome": "Noleggi > Noleggi di oggi..."}, "Cliccato «Noleggi di oggi...».")
ver("«Noleggi»" not in L._dove_altro(s) and "«Biciclette»" in L._dove_altro(s), "un menu gia' aperto non si ripropone", L._dove_altro(s))
con = stato(SETTE, BICI + "\n\n" + N.menu.I_SUOI_MENU + " (si scelgono con …):\n- Noleggi: Noleggi di oggi..., Nuovo noleggio...\n- Biciclette: Metti in riparazione...")
ver("«Noleggi» (Noleggi di oggi..., Nuovo noleggio...)" in L._dove_altro(con), "con dentro che cosa c'e', se il PC l'ha detto", L._dove_altro(con))
for r, si in (("Non l'ho trovato in questa pagina. Vuoi che controlli anche le altre?", True), ("Manca di leggere le altre tre pagine. Prossimo: Parcheggio Cometa", True), ("I couldn't find it. Do you want me to check the other tabs?", True), ("Non c'è. Resta da guardare la scheda Corsi.", True),
              ("Fatto, l'ho salvato. Vuoi che lo chiuda?", False), ("Ce l'ha Verdolini, fino alle 18:30.", False), ("Non trovo Marco. Quale Marco intendi?", False), ("Ho trovato tre prezzi. Vuoi che ne cerchi altri?", False), ("Non è disponibile nel 43. Vuoi che lo ordini nel 44?", False)):
    ver(bool(N.cerca_ancora(stato(SETTE, BICI), r, "")) is si, f"«{r[-70:]}»: {'si rimette al lavoro' if si else 'va bene cosi'}", N.cerca_ancora(stato(SETTE, BICI), r, ""))
ver("mai aperto" in L.manca(stato(SETTE, BICI), "La bici 7 è fuori, ma non è indicato a che ora torna."), "«non e' indicato»: prima guarda nei menu che non ha aperto", L.manca(stato(SETTE, BICI), "La bici 7 è fuori, ma non è indicato a che ora torna."))

# ---- le note di Jack non sono dati: «qui sotto c'e' quello che si puo' toccare» non e' un frigorifero sotto i 500 euro (28/12/2026)
FRIGO = "trovami tre frigoriferi sotto i 500 euro e fammi una tabella con prezzo e classe energetica"
PAGINA = "Browser di Jack, mano 1: «Negozio: frigorifero» (https://www.negozio-verdolini.it/s?k=frigorifero)\n(Davanti c'e' «Image Unavailable»: qui sotto c'e' quello che si puo' toccare adesso.)\nVerdolini Mini 131L\n112,59 €\nClasse D"
SENZA = "Per il modello Verdolini il prezzo non compare nei risultati, quindi non posso dirti se è sotto i 500 euro."
v = N.era_li(stato(FRIGO, PAGINA, azione="browser_leggi"), FRIGO, SENZA)
ver("Davanti c'e'" not in v, "la nota di Jack non si prende per una riga della pagina", v)

# ---- quello che ha chiesto e non c'e'
ver("un orario non c'e'" in L.manca(stato(SETTE, BICI), "La bici numero 7 ce l'ha Zanon Elena."), "«per che ora», e nella risposta un'ora non c'e'", L.manca(stato(SETTE, BICI), "La bici numero 7 ce l'ha Zanon Elena."))
for chiesto, r, si in ((SETTE, "Ce l'ha Zanon Elena, fino alle 18:30.", False), (SETTE, "Ce l'ha Zanon Elena, torna alle 18.", False), (SETTE, "Ce l'ha Zanon, ma l'ora non è scritta da nessuna parte.", False), ("che numero ha Anna Rossi?", "Anna Rossi è nata a Latina.", True),
                       ("che numero ha Anna Rossi?", "Anna Rossi: 0773 555 123", False), ("Chiedi a Marco a che ora arriva", "Fatto, gliel'ho chiesto.", False), ("quanto costa la camera?", "La camera Lago ha due letti.", True), ("quanto costa la camera?", "La camera Lago costa 80 €.", False),
                       ("quanti iscritti ci sono?", "Ci sono tre iscritti.", False), ("quanti iscritti ci sono?", "Gli iscritti sono in regola.", True), ("Metti la riunione per le 15 e dimmi se è libero", "È libero, l'ho messa.", False), ("what time does it close?", "It closes at 7 pm.", False),
                       ("what time does it close?", "It is in Main Street.", True)):
    ver(bool(N.non_detto(stato(chiesto, BICI), chiesto, r, "")) is si, f"«{chiesto[:40]}» → «{r[:50]}»: {'manca' if si else 'va bene'}", N.non_detto(stato(chiesto, BICI), chiesto, r, ""))

# ---- riletto il 30/12/2026: aveva detto giusto, e gli si rispondeva «guardala bene»: un altro giorno, o la riga che dice la stessa cosa
import datetime  # noqa: E402
from app import cerca_bene  # noqa: E402
prima_era = cerca_bene.ADESSO.set(datetime.datetime(2026, 12, 30, 10, 0))
SITO_V = "Browser di Jack, mano 1: «Verdolini» (https://www.verdolini.test/)\nNella pagina si legge:\n"
VOLI, SALA = "ci sono voli per Parigi domani", "c'è posto sabato per due al ristorante Verdolini"
for chiesto, righe, r, si in ((VOLI, "Volo Bologna Parigi 3 gennaio 45 €", "Per domani non ci sono voli per Parigi.", False), (VOLI, "Volo Bologna Parigi 3 gennaio 45 €", "Per domani non ci sono voli per Parigi: il primo è il 3 gennaio a 45 €.", False),
                              (VOLI, "Volo Bologna Parigi 31 dicembre 45 €", "Per domani non ci sono voli per Parigi.", True), (VOLI, "Volo Bologna Parigi 31/12 45 €", "Per domani non ci sono voli per Parigi.", True), (VOLI, "Volo Bologna Parigi 45 €", "Per domani non ci sono voli per Parigi.", True),
                              ("ci sono voli per Parigi il 3 gennaio", "Volo Bologna Parigi 3 gennaio 45 €", "Il 3 gennaio non ci sono voli per Parigi.", True), (SALA, "Sabato 2 gennaio 20:00 completo\nDomenica 3 gennaio 20:00", "Sabato non c'è posto, domenica alle 20:00 sì.", False)):
    v = N.era_li(stato(chiesto, SITO_V + righe, azione="browser_leggi"), chiesto, r)
    ver(bool(v) is si, f"«{r[:60]}», e c'e' «{righe[:40]}»: {'guarda bene' if si else 'ha detto giusto'}", v)
cerca_bene.ADESSO.reset(prima_era)

t0 = time.time()
grosso = stato(SETTE, BICI)
grosso["letti_pc"] = ["12 " * 20000, "riga 7 | Elettrica\n" * 3000, "non " * 9000] * 4
for r in ("non trovo la bici 7 " * 500, "non " * 4000, "a" * 9000 + "?", "manca di leggere " * 900, "Vuoi che cerchi " * 900 + "?", "1 " * 8000):
    N.era_li(grosso, SETTE, r), N.cerca_ancora(grosso, r, ""), N.non_detto(grosso, SETTE * 20, r, ""), N.mai_aperti(grosso)
ver(time.time() - t0 < 3, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")

# «I prezzi non ci sono», e nella pagina c'era «Scopri il corso che fa per te»: l'AI veniva rimandata a guardarla bene (AI vera, 30/12/2026)
NUOTO = "mia figlia ha 6 anni, trovami un corso di nuoto a Lecce e dimmi quanto costa"
for riga, torna in (("Scopri il corso che fa per te e torna a sentirti bene!", False), ("Prezzi del corso di nuoto bambini", True), ("Corso di nuoto bambini 6-8 anni: 48 € al mese", True)):
    s = {"elenco_davanti": ("browser", "p", "1"), "elenchi_pc": {("browser", "p", "1"): {1: ("link", riga, "")}}, "letti_pc": [], "righe_pc": {}, "messages": []}
    detto = N.era_li(s, NUOTO, "Per il prezzo del corso di nuoto di tua figlia devi chiamare la segreteria: sul sito non ho trovato il prezzo del corso.")
    ver(torna or not detto, f"{'la riga giusta' if torna else 'uno slogan non e il prezzo'}: {riga}", detto)

# Costi e documenti c'erano tutti; sotto, «dal giorno dopo non puoi più guidare» e «vuoi che cerchi un medico vicino a te?»: tornava indietro (AI vera, 30/12/2026)
PATENTE = "quanto costa rinnovare la patente e che documenti servono?"
COSTI = "- **Bollettino**: 10,20 €\n- **Marca da bollo**: 16,00 €\n- **Visita medica**: da 25 a 60 €\n- **Spedizione**: 7,32 €\n\nSe scade non posso garantirti che ti lascino guidare: dal giorno dopo non si può.\n\nVuoi che cerchi un medico vicino a te?"
s = {"elenco_davanti": ("browser", "p", "1"), "elenchi_pc": {("browser", "p", "1"): {1: ("link", "Medici vicino a te", "")}}, "letti_pc": [], "righe_pc": {}, "messages": [], "chiesto": PATENTE, "user_message": PATENTE, "sul_pc": True}
ver(not N.cerca_ancora(s, COSTI, ""), "la risposta c'era tutta: l'offerta in fondo resta un'offerta", N.cerca_ancora(s, COSTI, ""))

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
