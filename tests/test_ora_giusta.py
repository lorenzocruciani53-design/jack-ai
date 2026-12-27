"""«Domenica 10 alle 16», e Jack prenotava alle 10:30 (app/ora_giusta.py, 25/12/2026). Tutto finto: niente rete, niente AI, niente schermo.

    python tests/test_ora_giusta.py
"""
import datetime
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import elenco_visto as V, ora_giusta as O  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:900]}")


for detto, vale in (("domenica 10 gennaio alle 16, a nome Rita Bassi", [(4, 0)]), ("alle quattro del pomeriggio", [(4, 0)]), ("alle 4 e mezza", [(4, 30)]), ("le 16", [(4, 0)]), ("quello delle cinque.", [(5, 0)]), ("alle sei di sera", [(6, 0)]),
                    ("il treno delle 17:42", [(5, 42)]), ("all'una", [(1, 0)]), ("a mezzogiorno", [(0, 0)]), ("at 4pm", [(4, 0)]), ("um 16 Uhr", [(4, 0)]), ("alle 16 e un quarto", [(4, 15)]), ("le 16 foto", []), ("delle 3 bolle", []), ("alle 4 persone", []),
                    ("due posti", []), ("alle 10 e 9 gennaio", [(10, 0)]), ("16,30 euro", []), ("", []), (None, [])):
    ver(sorted(O.ore_dette(detto)) == sorted(vale), f"ore di «{str(detto)[:44]}»: {vale}", O.ore_dette(detto))
OGGI = datetime.date(2026, 12, 25)
for detto, vale in (("domenica 10 gennaio alle 16", [(1, 10)]), ("sabato 9", [(1, 9)]), ("domani", [(12, 26)]), ("il 9/1/2027", [(1, 9)]), ("sabato", [(12, 26)]), ("martedì dodici", [(1, 12)]), ("giovedì quattordici gennaio", [(1, 14)]), ("venerdì 15 gennaio, sì, venerdì", [(1, 15)]), ("due posti", []), ("", [])):
    ver(sorted(O.giorni_detti(detto, OGGI)) == vale, f"giorni di «{detto}»: {vale}", O.giorni_detti(detto, OGGI))

# si e' corretto mentre dettava: vale l'ultima (26/12/2026: aveva messo il 15, giusto, e l'app lo fermava per il 14)
for detto, giorni in (("Spostala a venerdì 15.", [(1, 15)]), ("venerdì quindici, venerdì mattina", [(1, 15)]), ("Lunedì 4, martedì 5 e mercoledì 6.", [(1, 4), (1, 5), (1, 6)]), ("venerdì 15/01", [(1, 15)]), ("venerdì 15/01/2027", [(1, 15)]),
                      ("Friday 15.", [(1, 15)]), ("venerdì 15?", [(1, 15)]), ("venerdì 8.30", [(1, 1)]), ("venerdì 8,30", [(1, 1)]), ("venerdì 8:30", [(1, 1)]), ("venerdì 15/16", [])):
    ver(sorted(O.giorni_detti(detto, datetime.date(2026, 12, 26))) == giorni, f"«{detto}»: il punto e la virgola in fondo non cambiano il giorno", O.giorni_detti(detto, datetime.date(2026, 12, 26)))
for detto, giorni, ore in (("arrivano giovedì quattordici gennaio anzi no aspetta venerdì quindici sì venerdì e si fermano due notti", [(1, 15)], []), ("prenota per giovedì 14 gennaio, anzi venerdì 15", [(1, 15)], []), ("prenota sabato 9 gennaio alle 4, anzi alle 5", [(1, 9)], [(5, 0)]),
                           ("prenota per giovedì 14 gennaio alle 16", [(1, 14)], [(4, 0)])):
    s = {"user_message": detto, "chiesto": detto, "messages": [{"role": "user", "content": detto}]}
    ore_, giorni_ = O._volute(s, detto, detto)
    ver(sorted(giorni_) == giorni and sorted(ore_) == ore, f"«{detto[:70]}»: {giorni} {ore}", (giorni_, ore_))

SITO = "https://visitavilla-verdolini.test"


def pagina(voci, righe, titolo="Villa Verdolini - Visite guidate", url=SITO + "/visite/2027-01-10"):
    return (f"Browser di Jack, mano 1: «{titolo}» ({url}) (CONTROLLO: adesso sei su «{titolo}» ({url}).). Usa questi numeri con pc_browser_clicca (mano 1):\n" + "\n".join(f"{i}. {v}" for i, v in enumerate(voci, 1))
            + "\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join("· " + r for r in righe) + "\n(Tutto il testo: pc_browser_leggi, anche con «cerca».)")


FASCE = pagina(["link: La villa", "link: Visite guidate", "link: Come arrivare", "link: Prenota (di: 10:30 Villa e giardino 6 posti liberi)", "link: Prenota (di: 11:30 Le cantine 4 posti liberi)", "link: Prenota (di: 14:30 Villa e giardino 8 posti liberi)",
                "link: Gli altri giorni"], ["Villa VerdoliniLa villaVisite guidateCome arrivare", "Visite di domenica 10 gennaio", "Ora | Percorso | Posti", "10:30 | Villa e giardino | 6 posti liberi | Prenota", "11:30 | Le cantine | 4 posti liberi | Prenota",
                                            "14:30 | Villa e giardino | 8 posti liberi | Prenota", "16:00 | Villa e giardino | Esaurita"])
LIBERA = FASCE.replace("7. link: Gli altri giorni", "7. link: Prenota (di: 16:00 Villa e giardino 2 posti liberi)\n8. link: Gli altri giorni").replace("16:00 | Villa e giardino | Esaurita", "16:00 | Villa e giardino | 2 posti liberi | Prenota")
MODULO = pagina(["link: La villa", "link: Visite guidate", "link: Come arrivare", "campo di testo: Nome e cognome (obbligatorio)", "campo di testo: Quanti posti (obbligatorio)", "pulsante: Prenota"],
                ["Villa VerdoliniLa villaVisite guidateCome arrivare", "Prenota la visita", "Domenica 10 gennaio, ore 10:30: Villa e giardino"], url=SITO + "/prenota?giorno=2027-01-10&ora=10:30")
CHIESTO = "Prenotami due posti per la visita guidata di Villa Verdolini, domenica 10 gennaio alle 16, a nome Rita Bassi. Il sito è visitavilla-verdolini.test."


def stato(testo, chiesto=CHIESTO, azione="browser_clicca", **altro):
    s = {"pc_id": "p", "chiesto": chiesto, "user_message": chiesto, "messages": [{"role": "user", "content": chiesto}], "letti_pc": [testo], **altro}
    V.segna(s, "p", azione, {"mano": 1} if azione.startswith("browser") else {}, {"ok": True, "testo": testo})
    return s


def prova(pagina_, numero, nome, chiesto=CHIESTO, attrezzo="pc_browser_clicca", **altro):
    s = stato(pagina_, chiesto, "browser_clicca" if attrezzo.startswith("pc_browser") else "schermo_elementi")
    a = {"numero": numero, "nome": nome, **({"mano": 1} if attrezzo.startswith("pc_browser") else {}), **altro}
    return O.fermo(s, attrezzo, a, chiesto, chiesto), s


no, s = prova(FASCE, 4, "Prenota")
ver(no.startswith("NON CLICCATO") and "Esaurita" in no and "10:30, 14:30" in no and "11:30" not in no, "le 16 sono esaurite: le 10:30 non si prendono", no)
d = O.domanda(s)
ver("Alle 16:00 non si può" in d and "«Esaurita»" in d and "```scelta\nChe cosa preferisci?\n- Alle 10:30\n- Alle 14:30\n- Lascia stare\n```" in d and O.domanda(s) == "", "e la domanda per l'utente e' gia' scritta", d)
ver(O.fermo(s, "pc_browser_clicca", {"mano": 1, "numero": 4, "nome": "Prenota"}, CHIESTO, CHIESTO) != "", "nemmeno se insiste")
ver("numero 7" in prova(LIBERA, 4, "Prenota")[0] and not prova(LIBERA, 4, "Prenota")[1].get("domanda_scritta"), "se le 16 ci sono, dice il numero", prova(LIBERA, 4, "Prenota")[0])
ver(prova(LIBERA, 7, "Prenota")[0] == "", "e quella giusta si prende", prova(LIBERA, 7, "Prenota")[0])
no = prova(MODULO, 6, "Prenota")[0]
ver(no.startswith("NON PREMUTO") and "ore 10:30" in no and "16" in no, "arrivato nel modulo delle 10:30 non lo manda", no)
ver(prova(MODULO.replace("10:30", "16:00"), 6, "Prenota")[0] == "", "in quello delle 16 si'", prova(MODULO.replace("10:30", "16:00"), 6, "Prenota")[0])
ver(prova(MODULO.replace("Domenica 10 gennaio, ore 10:30", "Sabato 9 gennaio, ore 16:00"), 6, "Prenota")[0].startswith("NON PREMUTO"), "l'ora giusta di un altro giorno no")
ver(prova(MODULO.replace("Domenica 10 gennaio, ore 10:30: Villa e giardino", "Compila il modulo\n· Biglietteria aperta dalle 9:30 alle 18:00"), 6, "Prenota")[0] == "", "gli orari della biglietteria non sono quelli della visita")
for detto in ("Prenotami due posti per domenica 10 gennaio dopo le 16", "Prenota per domenica 10 gennaio alle 16, e se non c'è posto un'altra ora va bene", "Prenotami la visita di domenica 10 gennaio verso le 16", "Prenota due posti domenica 10 gennaio, a che ora vuoi tu",
              "Prenota per domenica 10 gennaio alle 16 o alle 10:30", "Prenota domenica 10 gennaio, il primo orario libero dopo le 9", "Book two seats for Sunday 10 January, any time after 10", "Prenota domenica 10 gennaio alle 10:30", "Prenota per le dieci e mezza"):
    ver(prova(FASCE, 4, "Prenota", detto)[0] == "", f"lascia scegliere: «{detto[:70]}»", prova(FASCE, 4, "Prenota", detto)[0])
for detto in ("Mi prenoti la visita di domenica 10 gennaio per le quattro del pomeriggio?", "Book two seats for Sunday 10 January at 4pm", "Vorrei la visita delle 16 di domenica 10 gennaio"):
    ver(prova(FASCE, 4, "Prenota", detto)[0].startswith("NON CLICCATO"), f"si ferma: «{detto[:70]}»", prova(FASCE, 4, "Prenota", detto)[0])
s = stato(FASCE, "Va bene alle 14:30")
s["messages"] = [{"role": "user", "content": CHIESTO}, {"role": "assistant", "content": "Alle 16:00 non si può."}, {"role": "user", "content": "Va bene alle 14:30"}]
ver(O.fermo(s, "pc_browser_clicca", {"mano": 1, "numero": 6, "nome": "Prenota"}, "Va bene alle 14:30\n" + CHIESTO, "Va bene alle 14:30\n" + CHIESTO) == "", "quello che dice dopo vale")
ver(O.fermo(s, "pc_browser_clicca", {"mano": 1, "numero": 4, "nome": "Prenota"}, "Va bene alle 14:30\n" + CHIESTO, "Va bene alle 14:30\n" + CHIESTO) != "", "e le 10:30 restano no")

# ---- i giorni
GIORNI = pagina(["link: La villa", "link: venerdì 8 gennaio", "link: sabato 9 gennaio", "link: domenica 10 gennaio", "link: sabato 16 gennaio"], ["Scegli il giorno"], url=SITO + "/visite")
ver("numero 4" in prova(GIORNI, 3, "sabato 9 gennaio")[0], "il 9 invece del 10: dice il numero", prova(GIORNI, 3, "sabato 9 gennaio")[0])
ver(prova(GIORNI, 4, "domenica 10 gennaio")[0] == "", "il 10 si apre")
ver(prova(GIORNI, 3, "sabato 9 gennaio", "Guarda che visite ci sono dal 9 al 10 gennaio")[0] == "", "«dal 9 al 10»: si guardano tutti e due")
ver(prova(GIORNI, 3, "sabato 9 gennaio", "Prenota nel fine settimana del 10 gennaio")[0] == "", "«il fine settimana del 10»: anche il 9")
ver(prova(GIORNI, 2, "venerdì 8 gennaio", "Dimmi che visite ci sono")[0] == "", "se il giorno non l'ha detto non si dice niente")

# ---- un menu, una riga, un programma
MENU = pagina(["menu a tendina: Orario (si sceglie tra: 10:30, 11:30, 14:30, 16:00)", "pulsante: Prenota"], ["Scegli l'orario"])
ver("Scegli «16:00»" in prova(MENU, 1, "Orario", attrezzo="pc_browser_scrivi", testo="10:30")[0], "nel menu le 16 ci sono", prova(MENU, 1, "Orario", attrezzo="pc_browser_scrivi", testo="10:30")[0])
ver(prova(MENU, 1, "Orario", attrezzo="pc_browser_scrivi", testo="16:00")[0] == "", "e si scelgono")
no = prova(MENU.replace(", 16:00)", ")"), 1, "Orario", attrezzo="pc_browser_scrivi", testo="14:30")[0]
ver(no.startswith("NON SCELTO") and "non ci sono" in no and "chiedi" in no, "se nel menu non ci sono, si chiede", no)
AGENDA = "Adesso, finestra «Agenda» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: Data | Ora | Chi)\n1. riga: 9 gennaio | 15:00 | Paolo Neri\n2. riga: 9 gennaio | 17:00 | Marco Grassi\n3. riga: 9 gennaio | 18:00 | Lucia Riva\n4. pulsante: Elimina"
ver("numero 2" in prova(AGENDA, 3, "9 gennaio | 18:00 | Lucia Riva", "Elimina l'appuntamento delle 17 di sabato 9 gennaio", "pc_clicca_elemento")[0], "la riga delle 18 non e' quella delle 17", prova(AGENDA, 3, "9 gennaio | 18:00 | Lucia Riva", "Elimina l'appuntamento delle 17", "pc_clicca_elemento")[0])
ver(prova(AGENDA, 2, "9 gennaio | 17:00 | Marco Grassi", "Sposta Marco dalle 17 alle 18", "pc_clicca_elemento")[0] == "", "da spostare: si prende la sua")
WA = "Adesso, finestra «WhatsApp» (usa questi numeri con pc_clicca_elemento):\n1. voce di elenco: Marta 15:42 ok a dopo\n2. voce di elenco: Luca 16:00 ci vediamo\n3. voce di elenco: Gruppo calcio 14:10 chi viene?\n4. campo di testo: Cerca"
ver(prova(WA, 1, "Marta 15:42 ok a dopo", "Scrivi a Marta che ci vediamo alle 16", "pc_clicca_elemento")[0] == "", "in WhatsApp l'ora accanto al nome e' quella dell'ultimo messaggio", prova(WA, 1, "Marta 15:42 ok a dopo", "Scrivi a Marta che ci vediamo alle 16", "pc_clicca_elemento")[0])
SVEGLIE = "Adesso, finestra «Orologio» (usa questi numeri con pc_clicca_elemento):\n1. pulsante: 6:30 ogni giorno\n2. pulsante: 7:00 lun-ven\n3. pulsante: Aggiungi una sveglia"
s = stato(SVEGLIE, "Accendi la sveglia delle 7", "schermo_elementi")
ver("numero 2" in O.fermo(s, "pc_clicca_elemento", {"numero": 1, "nome": "6:30 ogni giorno"}, "Accendi la sveglia delle 7", "Accendi la sveglia delle 7"), "la sveglia delle 7 e' l'altra")
ver(O.fermo(s, "pc_clicca_elemento", {"numero": 1, "nome": "6:30 ogni giorno"}, "Accendi la sveglia delle 7", "Accendi la sveglia delle 7") == "", "dove non si prenota, se insiste passa")
ver(prova(SVEGLIE.replace("2. pulsante: 7:00 lun-ven\n", ""), 1, "6:30 ogni giorno", "Metti la sveglia alle 8", "pc_clicca_elemento")[0] == "", "se la sveglia delle 8 non c'e' puo' cambiare quella che c'e'")
TRENI = pagina(["link: Scegli (di: 14:35 18:05 Frecciarossa 45,00 €)", "link: Scegli (di: 16:05 19:35 Frecciarossa 49,00 €)", "link: Scegli (di: 17:35 21:05 Frecciarossa 45,00 €)"], ["Roma - Milano"], "Treni")
ver(prova(TRENI, 2, "Scegli", "Prendimi un biglietto per Milano, il treno delle 16")[0] == "", "«il treno delle 16» e' quello delle 16:05", prova(TRENI, 2, "Scegli", "Prendimi un biglietto per Milano, il treno delle 16")[0])
ver(prova(TRENI, 1, "Scegli", "Prendimi un biglietto per Milano, il treno delle 16")[0].startswith("NON CLICCATO"), "quello delle 14:35 no")
ver(prova(TRENI, 1, "Scegli", "Prendimi un biglietto per Milano, devo arrivare per le 19")[0] == "", "«devo arrivare per le 19»: lo sceglie lui")
for x in (None, 3, "", [], {}):
    ver(O.fermo({}, "pc_browser_clicca", x if isinstance(x, dict) else {"numero": x, "nome": x}, x if isinstance(x, str) else "alle 16", None) == "", f"con {x!r} non si rompe")
t = time.perf_counter()
s = stato(pagina([f"link: Prenota (di: {8 + i % 12}:{i % 6}0 Percorso {i} 6 posti liberi)" for i in range(1500)], [f"{8 + i % 12}:{i % 6}0 | Percorso {i} | 6 posti | Prenota" for i in range(1500)]))
O.fermo(s, "pc_browser_clicca", {"mano": 1, "numero": 9, "nome": "Prenota"}, CHIESTO * 30, CHIESTO * 30)
ver(time.perf_counter() - t < 2.5, "millecinquecento fasce: resta svelto", time.perf_counter() - t)

print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
