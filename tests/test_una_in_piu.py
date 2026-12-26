"""«La signora Grassi si ferma tre notti, non due, e le serve la culla. Sistema la sua prenotazione», e l'AI ha premuto «Nuova prenotazione» (26/12/2026, app/quello_che_ha_gia.py). Programma, PC e AI finti: niente rete.

    python tests/test_una_in_piu.py
"""
import asyncio
import sys
import time

from locanda_finta import COLONNE, GRASSI, PRENOTATI, RICORDO, TITOLO, jack, letto
from app import elenco_visto, note_tradotte, quello_che_ha_gia as Q, quello_giusto  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:1500]}", flush=True)


# ---- chi vuole cambiare quella che c'e', e chi ne vuole un'altra
for detto in (GRASSI, "Sposta la prenotazione di Grassi al 9 gennaio", "Cambia la camera della signora Grassi: mettila nella 4", "La Grassi disdice, togli la sua prenotazione", "Correggi il telefono di Grassi", "Elimina Grassi dall'elenco", "Update Grassi's booking to three nights",
              "Allunga di una notte il soggiorno della Grassi", "Aggiorna la scheda di Grassi", "Ändere die Buchung von Grassi", "Modifie la réservation de Grassi", "Modifica la reserva de Grassi"):
    ver(Q.cambia_la_sua(detto), f"vuole cambiare la sua: «{detto[:70]}»")
for detto in ("Prenota una camera per Grassi dal 9 gennaio", "Aggiungi una prenotazione per la signora Grassi", "Sistema Grassi in una nuova prenotazione", "Cambia: fai un'altra prenotazione per Grassi", "Quante notti si ferma Grassi?", "Crea la scheda di Grassi", "",
              "Registra la prenotazione di Grassi, tre notti", "Fabbri vuole una camera per due notti", "Metti anche una prenotazione nuova per Grassi, e correggi il telefono"):
    ver(not Q.cambia_la_sua(detto), f"e qui no: «{detto[:70]}»")

FILA = [("pc_passi", {"dove": "schermo", "passi": [{"fai": "clicca", "nome": "Nuova prenotazione"}, {"fai": "scrivi", "nome": "Nome", "testo": "Grassi signora"}, {"fai": "scrivi", "nome": "Notti", "testo": "3"}, {"fai": "clicca", "nome": "Culla in camera"}, {"fai": "clicca", "nome": "Salva"}]})]
GIUSTI = [("pc_passi", {"dove": "schermo", "passi": [{"fai": "scrivi", "nome": "Notti", "testo": "3"}, {"fai": "clicca", "nome": "Culla in camera"}, {"fai": "clicca", "nome": "Salva"}]})]
r, v, p = jack(GRASSI, FILA, GIUSTI, "Fatto: Grassi Elena si ferma 3 notti, con la culla.")
ver(p.righe[3].startswith("Grassi Elena | 3 | 08/01/2027 | 3 | 2 | Sì | Sì") and len(p.righe) == 6, "cambiata la sua, e nessuna prenotazione in piu'", (p.righe, p.gesti, r["reply"]))
ver("Nuova prenotazione" not in p.gesti and p.gesti[:2] == [PRENOTATI[3], "Apri la scheda"], "«Nuova prenotazione» non l'ha premuto nessuno: l'app ha aperto la sua", p.gesti)
ver("Ho aperto io la sua, «Grassi Elena" in letto(v) and "2. campo di testo: Notti (contiene «2»)" in letto(v), "all'AI: di chi e', e la scheda davanti", letto(v)[:1500])
ver("«Nuova prenotazione» → riempi" not in letto(v) and "«Camere» → «Libera»" in letto(v), "e fra le strade che conosce quella non gliela ricorda", [x for x in letto(v).splitlines() if "→" in x])
ver("Attenzione" not in r["reply"], "la risposta resta la sua", r["reply"])

r, v, p = jack(GRASSI, [("pc_clicca_elemento", {"numero": 7, "nome": "Nuova prenotazione"})], GIUSTI, "Fatto.", apre="")
ver("Nuova prenotazione" not in p.gesti and "aprila (di solito con un doppio clic sulla riga)" in letto(v), "senza un pulsante che apre: sceglie la riga, e dice come si apre", (p.gesti, letto(v)[-900:]))
r, v, p = jack("Nel programma della locanda la signora Grassi ha disdetto, togli la sua prenotazione", [("pc_clicca_elemento", {"numero": 7, "nome": "Nuova prenotazione"})], "Non sono riuscito a toglierla.")
ver(p.gesti == [PRENOTATI[3]] and "adesso togli quella" in letto(v), "per toglierla non serve aprirla", (p.gesti, letto(v)[-600:]))
r, v, p = jack("Nel programma della locanda aggiungi una prenotazione per la signora Grassi, tre notti", FILA, "Fatto: aggiunta.")
ver(len(p.righe) == 7 and p.gesti[0] == "Nuova prenotazione" and "«Nuova prenotazione» → riempi" in letto(v), "se ne vuole una nuova, si fa la nuova", (p.righe, p.gesti))
r, v, p = jack("Nel programma della locanda sistema la prenotazione della signora Zanetti: tre notti", FILA, "Fatto.")
ver(p.gesti[:1] == ["Nuova prenotazione"], "la Zanetti nell'elenco non c'e': qui non si sa, e decide l'AI", p.gesti)

# ---- se ci arriva per un'altra strada, prima di rispondere
VIA = [("pc_clicca_elemento", {"nome": "Prenotazioni > Nuova prenotazione"})]


def passata(*righe_dopo, chiesto=GRASSI, prima=PRENOTATI):
    s = {"sul_pc": True, "user_message": chiesto, "chiesto": chiesto, "messages": [{"role": "user", "content": chiesto}]}
    for righe in (prima, *righe_dopo):
        quello_giusto.segna(s, f"Adesso, finestra «{TITOLO}» (usa questi numeri):\n(Tabella, colonne: {COLONNE})\n" + "\n".join(f"{i}. voce di elenco: {r}" for i, r in enumerate(righe, 1)), chiesto, chiesto)
    return s


NATA = "Grassi signora | 3 | 08/01/2027 | 3 | 2 | No | Sì"
DOPO = [*PRENOTATI[:5], NATA, PRENOTATI[5]]
ver(Q.una_in_piu(passata(DOPO), GRASSI) == (NATA, PRENOTATI[3]), "ne ha fatta una nuova, e la sua e' com'era", Q.una_in_piu(passata(DOPO), GRASSI))
ver("Cambia quella; poi togli la riga in piu'" in Q.rimasta(passata(DOPO), GRASSI) and Q.verita(passata(DOPO), GRASSI).startswith("Attenzione: ne ho aggiunta una nuova, «Grassi signora"), "all'AI, e poi all'utente")
cambiata = [PRENOTATI[3].replace("| 2 | 2 | Sì | No", "| 3 | 2 | Sì | Sì") if r == PRENOTATI[3] else r for r in PRENOTATI]
for s, chiesto, nome in ((passata(cambiata), GRASSI, "cambiata la sua"), (passata([*cambiata[:5], NATA, cambiata[5]]), GRASSI, "cambiate tutte e due: la sua e' a posto"), (passata(PRENOTATI[2:]), GRASSI, "ha scorso l'elenco"),
                         (passata(PRENOTATI, prima=PRENOTATI[:4]), GRASSI, "ne sono comparse due: un filtro tolto"), (passata(DOPO, PRENOTATI), GRASSI, "quella in piu' l'ha gia' tolta"),
                         (passata(DOPO, chiesto="Aggiungi una prenotazione per la signora Grassi"), "Aggiungi una prenotazione per la signora Grassi", "voleva proprio una nuova"), (passata(), GRASSI, "non e' successo niente"), ({}, GRASSI, "niente tabelle"), ({"tabelle_viste": {"x": None}}, GRASSI, "stato storto")):
    ver(Q.una_in_piu(s, chiesto) == ("", ""), f"niente da dire: {nome}", Q.una_in_piu(s, chiesto))
eng = "The booking has been fixed: three nights with a cot for Mrs Grassi."
ver("I added a new one, “Grassi signora" in note_tradotte.nella_sua(eng + "\n\n" + Q.verita(passata(DOPO), GRASSI), "fix the booking"), "in inglese la nota e' in inglese", note_tradotte.nella_sua(eng + "\n\n" + Q.verita(passata(DOPO), GRASSI), ""))

# ---- nelle pagine si dice soltanto; dati storti; testi enormi
PAGINA = ("Browser di Jack, mano 1: «Soci» (https://soci.test/). Per cliccare usa pc_browser_clicca con mano, numero e nome:\n(Tabella, colonne: Nome | Tessera | Scade)\n1. riga: Grassi Elena | 204 | 31/01/2027\n2. riga: Grassini Ugo | 208 | 31/03/2027\n3. riga: Marini Olga | 211 | 30/06/2027\n"
          "4. pulsante: Nuovo socio\n5. link: Modifica")
s = {"pc_id": "p", "user_message": "Cambia la scadenza della tessera di Grassi: 31/12/2027", "messages": []}
elenco_visto.segna(s, "p", "browser_elementi", {"mano": 1}, {"ok": True, "testo": PAGINA})
fatti = []


async def gesto(n, a):
    fatti.append((n, a))
    return "Errore"
no = asyncio.run(Q.la_sua(s, "pc_browser_clicca", {"mano": 1, "numero": 4, "nome": "Nuovo socio"}, s["user_message"], gesto))
ver(no.startswith("NON PREMUTO") and "e' la 1, «Grassi Elena | 204" in no and not fatti, "in una pagina non si clicca da soli", (no, fatti))
ver(asyncio.run(Q.la_sua(s, "pc_browser_clicca", {"mano": 1, "numero": 4, "nome": "Nuovo socio"}, s["user_message"], gesto)) == "", "la seconda volta decide l'AI")
for a in (None, {}, {"nome": None}, {"numero": "x"}, {"nome": ["Nuovo"]}):
    ver(asyncio.run(Q.la_sua({"pc_id": "p"}, "pc_clicca_elemento", a, GRASSI, gesto)) == "", f"dati storti: {a}")
ver(Q.senza_le_nuove(None, GRASSI) is None and Q.senza_le_nuove("ciao", GRASSI) == "ciao" and Q.senza_le_nuove("Ok." + RICORDO, "Prenota per Grassi") == "Ok." + RICORDO, "il ricordo resta quando serve")
ver("RICORDO" not in Q.senza_le_nuove("Ok.\n\nRICORDO: queste strade:\n- «Nuovo cliente» → riempi «Nome»\n\nQUESTO COMPUTER: Windows 11", GRASSI) and "QUESTO COMPUTER" in Q.senza_le_nuove("Ok.\n\nRICORDO: queste strade:\n- «Nuovo cliente» → riempi «Nome»\n\nQUESTO COMPUTER: Windows 11", GRASSI),
    "se le strade erano tutte di quelle, il ricordo non si racconta affatto")
t0 = time.time()
for lungo in ("cambia " * 4000, "sistema la " * 3000, "a" * 40000, "- «" * 9000, "\n\nRICORDO: " * 3000, "+ " * 9000):
    Q.cambia_la_sua(lungo), Q.senza_le_nuove(lungo + RICORDO + lungo, GRASSI), Q._NE_FA_UNA.match(lungo), Q._LA_APRE.match(lungo)
ver(time.time() - t0 < 2, "svelta coi testi enormi", f"{time.time() - t0:.2f} s")

print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
