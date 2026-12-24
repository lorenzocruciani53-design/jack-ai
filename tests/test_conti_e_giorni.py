"""Le ultime cifre dei conti e i giorni della settimana, messi a posto da un programma (app/conti_giusti.py, app/tempo.py).
Uso: python tests/test_conti_e_giorni.py"""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8")
from app import conti_giusti as c, tempo  # noqa: E402

falliti = 0


def ok(vero, cosa, *altro):
    global falliti
    falliti += not vero
    print(("ok  " if vero else "NO  ") + cosa, *(() if vero else altro))


# --- I conti: l'ultima cifra si corregge, anche dove e' ripetuta.
ok(c.arrotonda_bene("70 ÷ (1,68 × 1,68) = 24,7\n\nIl risultato è **24,7**.") == "70 ÷ (1,68 × 1,68) = 24,8\n\nIl risultato è **24,8**.",
   "arrotondamento sbagliato: corretto due volte")
for giusto in ("310 × 0,22 = 68,20 €", "1.250 × 12 = 15.000 €", "10 : 4 = 2,5", "1/3 = 0,33", "12.000 : 7 = 1.714,29 €", "3 × 4,50 € = 13,50 €",
               "20 − (2 × 3) − (4 × 1,5) = 20 − 6 − 6 = 8 mq", "alle 8:30 + 2 ore = 10:30", "150 + 10% = 165", "x = 9 e 2x = 18", "9 persone: 80 × 9 = 720 g",
               "7 × 3 ≈ 20", "dal 12/5 = festa", "0.125 * 8 = 1", "- 3 × 4 = 12", "– 20 + 5 = 25", "x + 3 + 4 = 10", "a - 3 + 4 = 10", "√9 + 3 = 6", "log 100 + 3 = 5",
               "il 10% di 50 + 3 = 8", "la metà di 10 + 2 = 7", "1.0005 + 1 = 2.0005", " + ".join("1" * 45) + " = 45"):
    ok(c.sbagliati(giusto) == [] and c.arrotonda_bene(giusto) == giusto, f"non si tocca: {giusto}")
for storto in ("**3 + 4 = 8**", "Totale: 3 + 4 = 8", "Conto:\n- 3 + 4 = 7\n- 5 x 2 = 11", "| 3 + 4 = 8 |", "-3 + 4 = 7", "120 € / 4 persone = **35 €**", "2 000 + 500 = 2600", "10 km/h x 2 h = 25 km"):
    ok(len(c.sbagliati(storto)) == 1, f"si trova: {storto!r}", c.sbagliati(storto))
s = c.sbagliati("In tutto 6 × 14 = 94 euro")
ok(len(s) == 1 and s[0].giusto == "84" and not s[0].poco, "un risultato proprio sbagliato si trova")
ok("94" in c.arrotonda_bene("In tutto 6 × 14 = 94 euro"), "ma non si cambia da solo: potrebbe essere sbagliato il conto e non il risultato")
ok(c.sbagliati("2.5 * 3 = 7.4")[0].giusto == "7.5", "i decimali col punto restano col punto")
# Un numero che c'era gia' prima, che ha scritto l'utente o che e' arrotondato apposta non e' un errore; e una risposta con migliaia di conti non ferma Jack.
for bene, chiesto in (("Dividete 50,00 € in tre: 16,67 × 3 = 50,00 €. In tutto pagate 50,00 €.", ""), ("16,67 × 3 = 50,00 €, un centesimo in più. In tutto **50,00 €**.", "dividi 50 euro in tre"),
                      ("50 / 3 = 16,66 € per i primi due, 16,67 € per il terzo.", ""), ("(5,5 + 7 + 6) / 3 = 6,1 e qualcosa, cioè 6,2. La classe ha 6,1.", "la classe ha 6,1 di media, e io con 5,5 7 e 6?"),
                      ("Hai scritto 50 / 3 = 16,66: è quasi giusto.", "50 / 3 fa 16,66?"), ("```python\nx = 50 / 3 = 16.66\n```", "")):
    ok(c.arrotonda_bene(bene, chiesto) == bene, f"non si tocca: {bene}", c.arrotonda_bene(bene, chiesto))
ok(c.arrotonda_bene("IVA: 9,99 × 0,22 = 2,19 €. Totale 9,99 + 2,19 = 12,18 €.") == "IVA: 9,99 × 0,22 = 2,20 €. Totale 9,99 + 2,20 = 12,19 €.", "cambiato un numero, cambia anche il totale che lo usa",
   c.arrotonda_bene("IVA: 9,99 × 0,22 = 2,19 €. Totale 9,99 + 2,19 = 12,18 €."))
import time as _tempo  # noqa: E402
da = _tempo.perf_counter()
c.arrotonda_bene("\n".join(f"{i} / 7 = {int(i / 7 * 100) / 100:.2f}".replace(".", ",") for i in range(1, 1500)))
ok(_tempo.perf_counter() - da < 3, "millecinquecento conti sbagliati si rifanno in un attimo", _tempo.perf_counter() - da)
ok(c.sbagliati("1.999 × 3 = 5.998")[0].giusto == "5.997", "le migliaia col punto restano col punto")

# --- Il giorno e la data: oggi e' mercoledi' 23 dicembre 2026.
oggi = datetime(2026, 12, 23, 18, 0)
g = tempo.giorni_giusti
ok(g("Ti aspetto sabato 27 dicembre 2026 alle 9.", "scrivi che ci vediamo sabato", oggi) == "Ti aspetto sabato 26 dicembre 2026 alle 9.",
   "il giorno l'ha detto lui: si corregge la data")
ok(g("Il corso comincia lunedì 5 gennaio.", "quando comincia il corso?", oggi) == "Il corso comincia martedì 5 gennaio.", "se no si corregge il giorno")
ok(g("Lunedì 5/01 si parte", "", oggi) == "Martedì 5/01 si parte", "anche scritto coi numeri, con la maiuscola")
ok(g("Il ritiro è venerdì 26 dicembre.", "scrivi che lo passo a prendere venerdì", oggi) == "Il ritiro è venerdì 25 dicembre.", "anche quando c'è solo un venerdì (non si vedeva)")
# Senza l'anno: conta la data piu' vicina a oggi, e una lontana puo' essere quella passata o la prossima.
capodanno = datetime(2027, 1, 3, 10)
for bene, quando in (("L'8 marzo era domenica 8 marzo.", oggi), ("La scuola è iniziata martedì 15 settembre.", oggi), ("La gara è lunedì 8 marzo.", oggi), ("Santo Stefano era sabato 26 dicembre.", capodanno),
                     ("Hai pagato lunedì 28 dicembre, arriva entro martedì 5 gennaio.", capodanno)):
    ok(g(bene, "", quando) == bene, f"non si tocca: {bene}", g(bene, "", quando))
ok(g("Santo Stefano era venerdì 26 dicembre.", "", capodanno) == "Santo Stefano era sabato 26 dicembre.", "ma se e' sbagliata si corregge anche appena passata")
for bene in ("Domani è giovedì 24 dicembre.", "venerdì 25 dicembre 2026", "Accadde martedì 3 marzo 2015.", "Nel 1998, lunedì 4 maggio, successe questo.",
             "lunedì 31 febbraio", "Ci vediamo sabato."):
    ok(g(bene, "", oggi) == bene, f"non si tocca: {bene}")
ok(g("Ci vediamo domenica 26 dicembre.", "correggi: ci vedremmo domenica 26 dicembre", oggi) == "Ci vediamo domenica 26 dicembre.", "quello che ha scritto lui resta")
ok(g("La mostra apre venerdì 26 dicembre.", "quando apre la mostra?", oggi, "La mostra apre Venerdì 26 dicembre alle 10") == "La mostra apre venerdì 26 dicembre.",
   "quello che c'e' scritto cosi' in una pagina letta resta")
ok(g("Il 2 gennaio è sabato 2 gennaio 2027.", "che giorno è il 2 gennaio", oggi) == "Il 2 gennaio è sabato 2 gennaio 2027.", "l'anno dopo")


# I giorni detti a meta' in un testo da scrivere: il prossimo e quello passato, cosi' nessuno inventa il mese o l'anno.
sera = datetime(2026, 12, 23, 21, 0)
m = lambda f: tempo.giorni_a_meta(f, sera)
ok(m("scrivi un avviso: il 15 manca l'acqua dalle 9 alle 12") == ["«il 15»: il prossimo è venerdì 15 gennaio 2027, quello passato era martedì 15 dicembre 2026"], "«il 15»", m("scrivi un avviso: il 15 manca l'acqua dalle 9 alle 12"))
ok(m("scrivi alla scuola: Anna il 12 gennaio esce prima")[0].startswith("«il 12 gennaio»: il prossimo è martedì 12 gennaio 2027"), "«il 12 gennaio»")
ok(m("scrivi un messaggio: ci vediamo lunedì 4 al bar") == ["«lunedì 4» è lunedì 4 gennaio 2027"], "«lunedì 4» ce n'è uno solo vicino")
ok(m("dal 7 al 10 siamo chiusi, scrivi il cartello") == ["«dal 7 al 10»: il prossimo va da giovedì 7 gennaio 2027 a domenica 10 gennaio 2027, quello prima andava da lunedì 7 dicembre 2026 a giovedì 10 dicembre 2026"],
   "dal 7 al 10", m("dal 7 al 10 siamo chiusi, scrivi il cartello"))
# Il mese si dice una volta sola, in fondo: «dal 3 al 28 febbraio» era diventato «da domenica 3» (di gennaio).
for f, giusto in (("scrivi il cartello: chiusi dal 3 al 28 febbraio", "il prossimo va da mercoledì 3 febbraio 2027 a domenica 28 febbraio 2027"), ("scrivi: ferie dal 28 al 3 gennaio", "il prossimo va da lunedì 28 dicembre 2026 a domenica 3 gennaio 2027"),
                  ("scrivi: fuori dal 20 al 28", "il prossimo va da mercoledì 20 gennaio 2027 a giovedì 28 gennaio 2027"), ("scrivi: lezioni il 3 e il 10 marzo", "«il 3»: il prossimo è mercoledì 3 marzo 2027"),
                  ("scrivi: chiusi il 3, il 5 e il 9 febbraio", "«il 5»: il prossimo è venerdì 5 febbraio 2027"), ("scrivi: fuori dall'8 all'11", "da venerdì 8 gennaio 2027 a lunedì 11 gennaio 2027")):
    ok(giusto in "; ".join(m(f)), f, m(f))
ok("novembre" not in "; ".join(m("scrivi: chiusi dal 30 al 31")), "un periodo non salta un mese", m("scrivi: chiusi dal 30 al 31"))
ok([x.split(":")[0] for x in m("scrivi: fino al 12 siamo chiusi, dal 13 riapriamo")] == ["«al 12»", "«dal 13»"], "due giorni staccati restano due")
from app import ragionamento as _r  # noqa: E402
ok("senza aggiungere mese" in _r.fatti_certi("riassumi: via Garibaldi chiusa dal 3 al 28 febbraio", sera) and "aggiungili solo se servono" in _r.fatti_certi("scrivi il cartello: chiusi dal 3 al 28 febbraio", sera), "in un testo da riassumere i giorni non si completano")
for f in ("scrivi: abito al 3 piano", "scrivi che il 20% va a loro e il 5 per mille no", "scrivi una mail: arrivo l'8 marzo 2027", "l'11 settembre 2001 ero lì, scrivi un tema", "scrivi: costa il 10 per cento in più",
          "scrivi un messaggio per i 18 anni di Anna", "che giorno è il 15?", "scrivi: appuntamento alle 15"):
    ok(m(f) == [], f"niente da dire: {f}", m(f))
import time as _t  # noqa: E402
da = _t.perf_counter()
for f in ("scrivi " + "il 1" * 400, "scrivi " + "lunedì " * 200, "scrivi " + "dal 7 al " * 180, "scrivi " + "dal 30 al 31 febbraio " * 60, "scrivi " + "lunedì 31 febbraio, " * 60):
    m(f)
ok(_t.perf_counter() - da < 1, "è veloce anche coi testi strani", _t.perf_counter() - da)


# Il risultato scritto davanti al conto tra parentesi: si cambia solo se la parentesi dice la stessa unita' e quello giusto c'e' gia' (24/12/2026)
for f, giusto in (("Farina per 9: 300 g × (9 ÷ 6) = 450 g\n\nIn tazze sono circa 380 ml (300 ml × 1,5).", "circa 450 ml (300 ml × 1,5)"), ("costa 20 € (4 × 7,50 €), quindi 30 € in tutto", "costa 30 € (4 × 7,50 €)")):
    ok(giusto in c.arrotonda_bene(f), f"tra parentesi: {giusto}", c.arrotonda_bene(f))
for f in ("Servono 20 piastrelle (30 × 60 cm), e 1800 altre", "3 confezioni (2 × 500 g), 1000 g in tutto", "una stanza di 12 m² (4 m × 3 m)", "costa 20 € (4 × 7,50 €)", "**560 g** (80 g × 7), 560", "in 5 giorni (2 × 3 turni) e altri 6"):
    ok(c.arrotonda_bene(f) == f, f"tra parentesi non si tocca: {f}", c.arrotonda_bene(f))
for f in ("Pasta per 7: 80 g × 7 = 560 g", "Totale (4 persone): 127,06 ÷ 4 = 31,77 €", "alle 7: 80 + 20 = 100"):
    ok(c.sbagliati(f) == [], f"i due punti dopo una parola non dividono: {f}", c.sbagliati(f))

# I termini scritti nelle schede, contati dalla data che ha detto lui: a mente «90 giorni prima del 30 giugno 2027» era diventato maggio 2026 (24/12/2026)
from app import tempo as _tempo  # noqa: E402
SCHEDE = ("\n- Permesso: il rinnovo si chiede almeno 90 giorni prima della scadenza. Si aspetta fino a 60 giorni lavorativi.\n- Sussidio: la domanda va fatta entro 68 giorni dalla fine del lavoro; "
          "dopo i 70 anni non spetta, e per 3 anni non si ripete.")
for f, dentro, fuori in (
        ("il permesso scade il 30 giugno 2027, quando lo rinnovo?", ("partendo da mercoledì 30 giugno 2027", "90 giorni prima è giovedì 1 aprile 2027"), ("60 giorni", "70 anni", "3 anni")),
        ("ho finito di lavorare il 31 marzo 2027, entro quando faccio domanda?", ("68 giorni dopo è lunedì 7 giugno 2027",), ()),
        ("mi hanno licenziato il 10 ottobre, sono ancora in tempo?", ("partendo da sabato 10 ottobre 2026", "68 giorni dopo è giovedì 17 dicembre 2026 (già passato)"), ("2027",)),
        ("ho smesso di lavorare due settimane fa, entro quando faccio domanda?", ("partendo da mercoledì 9 dicembre 2026", "68 giorni dopo è lunedì 15 febbraio 2027"), ()),
        ("ho finito ieri, quanto tempo ho?", ("partendo da martedì 22 dicembre 2026",), ())):
    r = _tempo.scadenze(f, SCHEDE, sera)
    ok(all(x in r for x in dentro) and not any(x in r for x in fuori), f"termini contati: {f}", r)
for f in ("quando si rinnova il permesso?", "scade il 30 giugno 2027", "ciao", "dal 3 marzo al 5 aprile e poi il 9 maggio, quando lo faccio?", ""):
    ok(_tempo.scadenze(f, SCHEDE if f[:2] != "sc" else "", sera) == "", f"niente da contare: {f}", _tempo.scadenze(f, SCHEDE, sera))
AVVISO = "\n- Avviso di una raccomandata in cassetta: Si ritira gratis all'ufficio postale. C'è tempo 30 giorni (15 per una Raccomandata 1, 6 mesi per multe e atti giudiziari), poi torna a chi l'ha mandata."
for f in ("ho trovato in cassetta l'avviso di una raccomandata del 9 dicembre, quanto tempo ho?", "il postino mi ha lasciato l'avviso di una raccomandata il 9 dicembre, fino a quando la ritiro?"):
    r = _tempo.scadenze(f, AVVISO, sera)
    ok("30 giorni dopo è venerdì 8 gennaio 2027" in r, f"l'avviso della raccomandata, col giorno preciso: {f[:40]}", r)
ok(_tempo.scadenze("il permesso scade il 30 giugno 2027, quando lo rinnovo?", "\n- Pasta: 80 grammi a testa.", sera) == "", "una scheda senza termini non aggiunge niente")
# L'anno giusto quando non lo dice: «scade il 18 aprile, da quando la puo' rinnovare?» diventava il 2026 (24/12/2026). E «a fine giugno» e' una data.
for f, giusta in (("la carta d'identità di mio padre scade il 18 aprile, da quando la può rinnovare?", "2027-04-18"), ("ho pagato 200 euro per il volo che parte il 3 febbraio, quando faccio il check-in?", "2027-02-03"),
                  ("da quando sono arrivato il 3 ottobre non dormo, quanti giorni sono?", "2026-10-03"), ("il contratto d'affitto finisce a fine giugno, quando mando la disdetta?", "2027-06-30"),
                  ("sono stato licenziato a metà novembre, entro quando chiedo il sussidio?", "2026-11-15"), ("ho firmato a inizio marzo 2025, quando scade?", "2025-03-01"), ("quanto manca a fine mese?", "2026-12-31"),
                  ("sono stato operato il 5 gennaio, quando posso guidare?", "2026-01-05")):
    dette = [d[2].isoformat() for d in _tempo._date(f, sera.date())]
    ok(dette == [giusta], f"l'anno giusto: {f}", dette)
BOLLETTE = "\n- Bollette vecchie: per luce e gas i consumi di più di 2 anni prima sono prescritti."
r = _tempo.scadenze("mi chiedono dei consumi di luce di tre anni fa, devo pagarli?", BOLLETTE, sera)
ok("«tre anni fa» è più dei 2 anni detti qui sopra" in r and "2 anni prima" not in r and "2021" not in r and "2023" not in r, "quanto è vecchio, non una data ancora più indietro", r)
r = _tempo.scadenze("mi chiedono dei consumi di luce di 14 mesi fa, devo pagarli?", BOLLETTE, sera)
ok("«14 mesi fa» è meno dei 2 anni detti qui sopra" in r, "e se è più giovane lo dice", r)
# «Un anno fa» non e' un giorno: con la data piena la risposta diceva «dal 24 dicembre» come se lo avesse detto lui (24/12/2026).
GARANZIA = "\n- Garanzia: il venditore risponde entro 2 anni dalla consegna; si scrive entro 60 giorni dalla scoperta del difetto."
for f, dentro, mai in (
        ("ho comprato la lavatrice un anno fa e si è rotta, è in garanzia?", ("«un anno fa» è circa dicembre 2025", "2 anni dopo è circa dicembre 2027 (non ancora)", "mai una data piena"), ("23 dicembre", "partendo da")),
        ("ho comprato il telefono due anni fa e si è rotto, è in garanzia?", ("2 anni dopo è circa dicembre 2026 (proprio adesso: conta il giorno preciso)",), ("23 dicembre",)),
        ("ho comprato il forno sei anni fa e si è rotto, è in garanzia?", ("tutti i termini di qui sopra sono già passati",), ("circa dicembre 2022", "23 dicembre")),
        ("ho comprato la lavatrice due settimane fa e si è rotta, è in garanzia?", ("partendo da mercoledì 9 dicembre 2026", "scrivi il giorno preciso"), ("circa",)),
        ("sono nato 70 anni fa, sono ancora in garanzia?", (), ("Nota",))):
    r = _tempo.scadenze(f, GARANZIA, sera)
    ok(all(x in r for x in dentro) and not any(x in r for x in mai), f"quando la data è all'incirca: {f}", r)
r = _tempo.scadenze("il contratto finisce a fine giugno, quando mando la disdetta?", "\n- Affitto: la disdetta va mandata almeno 6 mesi prima.", sera)
ok("mercoledì 30 dicembre 2026" in r, "sei mesi prima di fine giugno", r)
for f, giusta in (("ho comprato i biglietti per il 12 marzo, quando parto?", "12 marzo 2027"), ("ho preso le ferie dal 10 gennaio, quando torno?", "10 gennaio 2027"), ("ho comprato il telefono il 10 gennaio, quando finisce la garanzia?", "10 gennaio 2026"),
                  ("ho una visita fissata il 4 gennaio, quando?", "4 gennaio 2027"), ("sono stato bocciato il 12 dicembre, quando lo rifaccio?", "12 dicembre 2026"), ("mio nonno è morto il 3 dicembre, entro quando?", "3 dicembre 2026")):
    d = [_tempo.giorno_scritto(x[2]) for x in _tempo._date(f, sera.date())]
    ok(len(d) == 1 and d[0].endswith(" " + giusta), f"passato o futuro: {f}", d)
# «È arrivato lunedì»: quel lunedì e' passato (24/12/2026: i 14 giorni per rendere un acquisto partivano da lunedì prossimo).
for deve, frasi in ((True, ("me l'hanno consegnato martedì: fino a che giorno posso renderlo?", "scarpe ordinate online, consegnate sabato", "sabato sono caduta dalle scale", "lunedì mattina il corriere ha lasciato il pacco dal vicino",
                            "l'ho comprato sabato e si è già rotto", "ho mandato la raccomandata lunedì")),
                    (False, ("arriva lunedì", "mi hanno fissato la visita lunedì", "ho comprato il vestito, lunedì ho il colloquio", "il museo è chiuso lunedì?", "ho preso i biglietti per sabato", "mi ha detto che lunedì torna",
                             "sarà consegnato martedì", "ho un esame lunedì e non ho studiato niente", "sono invitata a un matrimonio sabato", "mi hanno chiesto di lavorare sabato"))):
    for f in frasi:
        d = [x[2] for x in _tempo._date(f, sera.date()) if x[3] == "settimana"]
        ok(len(d) == 1 and (d[0] < sera.date()) == deve, f"{'già passato' if deve else 'deve venire'}: {f}", d)
r = _tempo.scadenze("è arrivato lunedì: fino a quando posso renderlo?", "\n- Acquisti online: si rende entro 14 giorni dalla consegna.", sera)
ok("lunedì 4 gennaio 2027" in r, "i 14 giorni partono dal lunedì passato", r)

print("\ntutto ok" if not falliti else f"\n{falliti} da guardare")
sys.exit(1 if falliti else 0)
