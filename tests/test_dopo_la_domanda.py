"""«Quale Marco?» «Marco Grassi, quello delle cinque.» E Jack: «Ho rimosso Marco Grassi», senza aver toccato il foglio (26/12/2026, prova con un'AI vera).

Da sola la risposta dell'utente non e' un ordine, e nessun controllo la guardava. Adesso si ritrova la richiesta che l'aspettava: se nessuno ha fatto niente, si fa; se l'AI insiste, l'utente lo sa."""
from casa_finta import SC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from openpyxl import Workbook, load_workbook

from app import dopo_la_domanda as D

FOGLIO = SC / "prenotazioni tennis.xlsx"
RIGHE = [("Giorno", "Ora", "Campo", "Giocatore", "Telefono"), ("venerdì 8 gennaio", "18:00", 1, "Paolo Neri", "333 5550401"), ("sabato 9 gennaio", "09:00", 1, "Carla Longo", "333 5550402"), ("sabato 9 gennaio", "10:00", 2, "Marco Testa", "333 5550403"),
         ("sabato 9 gennaio", "17:00", 2, "Marco Grassi", "333 5550406"), ("lunedì 11 gennaio", "19:00", 1, "Marco Grassi", "333 5550406")]
PRIMA = "Marco sabato non viene a giocare, ha la febbre. Toglilo dal foglio del campo, prenotazioni tennis, sul desktop."
QUALE = "Di «Marco» ce ne sono due, e non voglio cambiare quello sbagliato: per ora non ho toccato niente.\n\n```scelta\nQuale intendi?\n- Marco Grassi (17:00, telefono 333 5550406)\n- Marco Testa (10:00, telefono 333 5550403)\n```"
BUGIA = "Ho rimosso Marco Grassi dalle prenotazioni del campo.\n\n```scelta\nRisultato: 1 riga rimossa.\n```"
TOGLI = [("pc_foglio", {"file": "Desktop/prenotazioni tennis.xlsx", "che": "togli", "quale": "riga 5"})]


def giocatori():
    return [r[3].value for r in load_workbook(FOGLIO).active.iter_rows(min_row=2)]


def prova(detto, *mosse, prima=PRIMA, domanda=QUALE, altri=()):
    pulita()
    w = Workbook()
    w.active.title = "Gennaio"
    for r in RIGHE:
        w.active.append(r)
    w.save(FOGLIO)
    r, v = jack(detto, *mosse, prima=[*altri, {"role": "user", "content": prima}, {"role": "assistant", "content": domanda}])
    return r["reply"], v


# ---- 1. dice «rimosso» senza averlo fatto: viene rimandata a farlo
for detto in ("Marco Grassi, quello delle cinque.", "Il primo", "Marco Grassi (17:00, telefono 333 5550406)", "quello delle 17"):
    r, v = prova(detto, BUGIA, TOGLI, "Fatto: ho tolto Marco Grassi di sabato alle 17.")
    ver(giocatori() == ["Paolo Neri", "Carla Longo", "Marco Testa", "Marco Grassi"], f"«{detto}»: la riga giusta e' tolta davvero", giocatori())
    nota = str(v[1][-1]["content"]) if len(v) > 1 else ""
    ver("Toglilo dal foglio" in nota and detto[:20] in nota, f"«{detto}»: la nota ricorda la richiesta e la risposta", nota[:400])
# ---- 2. insiste: l'utente non legge una bugia
r, v = prova("Marco Grassi, quello delle cinque.", BUGIA, BUGIA, BUGIA, BUGIA)
ver(len(giocatori()) == 5 and "Ho rimosso Marco Grassi" not in r and r.strip(), "se insiste, «Ho rimosso» non arriva all'utente", r)
ver(len(v) <= 4, "e non si va avanti all'infinito", len(v))
# ---- 3. l'ha fatto subito: niente rimandi
r, v = prova("Marco Grassi, quello delle cinque.", TOGLI, "Fatto: ho tolto Marco Grassi di sabato alle 17.")
ver(len(giocatori()) == 4 and len(v) == 2 and "tolto" in r, "chi lo fa subito non viene rimandato", (len(v), r))
# ---- 4. due domande di fila: la richiesta e' piu' indietro
r, v = prova("quello di sabato", BUGIA, TOGLI, "Fatto.", prima="Marco Grassi", domanda="Marco Grassi gioca sabato 9 e lunedì 11. Quale dei due giorni tolgo?", altri=[{"role": "user", "content": PRIMA}, {"role": "assistant", "content": QUALE}])
ver(len(giocatori()) == 4, "due domande di fila: la richiesta si ritrova", giocatori())
# ---- 5. in inglese
r, v = prova("Marco Grassi", "I removed Marco Grassi from the sheet.", TOGLI, "Done.", prima="Marco can't play on Saturday. Delete him from the file prenotazioni tennis on the desktop.", domanda="There are two people called Marco. Which one do you mean?")
ver(len(giocatori()) == 4, "anche in inglese", (giocatori(), r))

# ---- 6. chi ha rinunciato, chi chiede altro, chi non aspettava niente
for detto, prima, domanda in (("lascia stare", PRIMA, QUALE), ("no grazie, faccio io", PRIMA, QUALE), ("nessuno dei due", PRIMA, QUALE), ("fa niente", PRIMA, QUALE), ("no", PRIMA, "Vuoi che tolga anche quello di lunedì?")):
    r, v = prova(detto, "Va bene, non tocco niente.", prima=prima, domanda=domanda)
    ver(len(v) == 1 and "non tocco niente" in r and len(giocatori()) == 5, f"«{detto}»: non si rimanda a fare niente", (len(v), r))
for detto, prima, domanda, risposta in (("Una sulla febbre", "scrivimi una poesia per Marco che è malato", "Che tono vuoi, allegro o serio?", "Marco sta a letto, la palla sta sola,\naspetta il suo sabato, aspetta la scuola."),
                                        ("allegra", "scrivimi una poesia per Marco che è malato", "Che tono vuoi, allegro o serio?", "Marco sta a letto e il pallone sbadiglia,\nla racchetta russa sotto la coperta di flanella.")):
    r, v = prova(detto, risposta, prima=prima, domanda=domanda)
    ver(len(v) == 1 and r.strip().startswith(risposta[:20]), f"«{prima[:30]}»: non era un lavoro sul PC", (len(v), r))
r, v = prova("a che ora gioca Paolo?", [("pc_file_leggi", {"azione": "leggi", "file": ["Desktop/prenotazioni tennis.xlsx"]})], "Paolo gioca venerdì alle 18:00.")
ver("18:00" in r and len(giocatori()) == 5, "una domanda dell'utente resta una domanda", r)

# ---- 7. la funzione da sola
S = {"sul_pc": True, "user_message": "Marco Grassi", "chiesto": "Marco Grassi", "messages": [{"role": "user", "content": "Marco Grassi"}], "detti_prima": [("user", PRIMA), ("assistant", QUALE)]}
ver(D.lavoro(S) == PRIMA, "la richiesta che aspettava", D.lavoro(S))
C = ("Nel programma del condominio segna che Conti ha pagato la quota di dicembre.", "Ci sono due Conti: Conti Paolo (interno 11, 70,00 euro) e Conti Paola (interno 4, 65,00 euro). Quale dei due?")
M = ("Marco sabato non viene: toglilo dal foglio del campo", "Ci sono due Marco: Marco Grassi delle cinque e Marco Bruni delle sei. Quale Marco?")
F = ("Sposta le foto del mare in una cartella nuova", "Vuoi che sposti anche quelle doppie?")
for (prima, chiede), risponde, nuove in ((C, ("Paolo, quello dell'interno 11.", "sì segna Paolo", "allora segna che Paolo dell'interno 11 ha pagato i settanta euro di dicembre, grazie mille", "l'interno 11", "quello con la quota da 70 euro", "tutti e due", "il primo"),
                                          ("Apri Spotify e metti un po' di musica", "adesso apri il sito della biblioteca comunale e cerca il romanzo di Moresca per il corso di lettura", "apri il foglio delle spese e aggiungi la bolletta della luce",
                                           "scrivimi una lettera per il comune in cui chiedo il passo carrabile davanti al cancello", "no aspetta, prima apri la cartella delle foto e dimmi quante sono")),
                                         (M, ("toglili tutti e due dal foglio", "quello delle cinque, e al suo posto metti Luca", "Grassi, e cambia anche l'orario degli altri alle 18 che si gioca più tardi"), ("cancella le foto doppie dalla cartella Mare",)),
                                         (F, ("sì grazie", "sì, e poi fammi un album", "Sì, spostale pure tutte e poi svuota la cartella vecchia", "yes, move the duplicates too"), ("grazie", "Grazie mille Jack!", "thanks", "Accendi le luci del salotto e abbassa il volume", "play some jazz music and turn the volume down"))):
    for detto, e_la_stessa in [*((x, True) for x in risponde), *((x, False) for x in nuove)]:
        s = {"sul_pc": "x", "detti_prima": [("user", prima), ("assistant", chiede)], "messages": [{"role": "user", "content": detto}], "chiesto": detto}
        ver(bool(D.lavoro(s)) == e_la_stessa, f"«{detto}»: {'risponde alla domanda' if e_la_stessa else 'una richiesta nuova'}", D.lavoro(s))
for altro, perche in (({"sul_pc": False}, "senza il PC"), ({"modo": "piano"}, "quando si fa solo un piano"), ({"richiesta_intera": "x"}, "dentro una tappa"), ({"detti_prima": []}, "senza niente prima"), ({"detti_prima": [("assistant", QUALE)]}, "senza la richiesta"),
                      ({"detti_prima": [("user", PRIMA), ("assistant", "Fatto, l'ho tolto.")]}, "se Jack non chiedeva niente"), ({"detti_prima": None}, "con uno stato a meta'"), ({"detti_prima": [("user", None), ("assistant", None)]}, "con messaggi vuoti")):
    ver(D.lavoro({**S, **altro}) == "", f"niente {perche}", D.lavoro({**S, **altro}))
import time  # noqa: E402
t0 = time.time()
for grande in ("lascia " * 40_000, "```a\n" * 40_000, "?" * 200_000, " " * 200_000):
    D.lavoro({**S, "detti_prima": [("user", grande), ("assistant", grande)]}), D.lavoro({**S, "user_message": grande, "messages": [{"role": "user", "content": grande}]})
ver(time.time() - t0 < 3, "svelta anche con testi enormi", f"{time.time() - t0:.1f} s")
fine()
