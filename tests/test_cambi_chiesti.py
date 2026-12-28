"""Prima di «Avanti» e «Conferma»: quello che l'utente voleva togliere, e l'ora che voleva cambiare (cambi_chiesti.py). Nomi di fantasia."""
import json
import re
import time

import casa_finta as H  # noqa: I001 - per prima: vuota le chiavi
from app import cambi_chiesti as C, elenco_visto as E

ver = H.ver
CHI = ("mi devi cambiare l'ordine 4417 i sacchi di cemento quello grigio erano dieci fanne mettere quindici anzi no aspetta quindici sono troppi dodici e poi la sabbia toglila proprio che me la dà mio cognato "
       "e la consegna invece che alle nove falla venire prima alle sette e mezza il giorno va bene quello che c'è")
for t, che in ((CHI, ["sabbia"]), ("Togli il parcheggio dalla prenotazione", ["parcheggio"]), ("Toglimi pure la culla", ["culla"]), ("La colla non toccarla", []), ("Togli la spunta alla newsletter", []), ("Aggiungi la sabbia", []), ("le olive levale", ["olive"])):
    ver(C.da_togliere(t) == che, f"«{t[-40:]}»: {che}", C.da_togliere(t))
for t, ora in ((CHI, (7, 30)), ("Sposta la visita dalle 9 alle 11", None), ("Invece che alle 15 mettila alle 16:30", (16, 30)), ("Vieni alle otto", None), ("invece che alle nove, alle dieci o alle undici", None)):
    ver(C.ora_voluta(t) == ora, f"«{t[-50:]}»: {ora}", C.ora_voluta(t))


def pagina(sabbia="20", ora="9:00 - 11:00", righe="", bottone="Avanti"):
    s = {"pc_id": "PC1"}
    altre = ", ".join(x for x in ("7:30 - 9:00", "9:00 - 11:00", "11:00 - 13:00") if x != ora)
    t = ("Browser di Jack, mano 1: «Edilizia» (https://e.test/modifica). Usa questi numeri con pc_browser_clicca (mano 1):\n1. link: Home\n5. campo di testo: Cemento grigio, sacco da 25 kg (contiene «12»)\n"
         f"7. campo di testo: Sabbia lavata, sacco da 25 kg (contiene «{sabbia}»)\n11. menu a tendina: Ora (contiene «{ora}») (si sceglie tra: {altre})\n15. pulsante: {bottone}")
    E.segna(s, "PC1", "browser_elementi", {"mano": 1}, {"ok": True, "testo": t})
    return s


A = {"mano": 1, "numero": 15, "nome": "pulsante: Avanti"}
s = pagina()
d = C.fermo(s, "pc_browser_clicca", A, CHI)
passi = json.loads(re.search(r"pc_passi con (\{.*\})", d)[1])["passi"] if "pc_passi" in d else []
ver(d.startswith("NON PREMUTO") and [(p.get("numero"), p.get("testo")) for p in passi] == [(7, "0"), (11, "7:30 - 9:00"), (None, None)], "la sabbia a zero e l'ora giusta, gia' pronte", d)
ver(C.fermo(s, "pc_browser_clicca", A, CHI) == "", "la stessa cosa non la dice due volte")
for pag, a, chiesto, perche in ((pagina("0", "7:30 - 9:00"), A, CHI, "tutto fatto"), (pagina(), {"mano": 1, "numero": 1, "nome": "link: Home"}, CHI, "e' un link"), (pagina(), A, "Cambia il cemento in dodici sacchi", "non ha chiesto di togliere niente"), (pagina(""), A, "la sabbia toglila", "la casella e' gia' vuota")):
    ver(C.fermo(pag, "pc_browser_clicca", a, chiesto) == "", f"zitto: {perche}", C.fermo(pag, "pc_browser_clicca", a, chiesto))
ver(C.come_si_chiama(pagina(), "pc_browser_clicca", {"mano": 1, "nome": "pulsante: Salva l'ordine"}, "Nella pagina non c'è «Salva l'ordine»: rileggi con pc_browser_elementi.").endswith("sono: 15. «Avanti».)"), "«Salva l'ordine» li' si chiama «Avanti»")
ver("«Avanti»" in C.come_si_chiama(pagina(), "pc_browser_elementi", {"mano": 1, "cerca": "Salva"}, "Non c'è niente con «Salva» in tutta la pagina"), "anche quando lo cerca")
ver(C.come_si_chiama(pagina(), "pc_browser_elementi", {"mano": 1, "cerca": "Cemento bianco"}, "Non c'è niente con «Cemento bianco»") == "", "se cerca altro, no")
d = C.fermo(pagina(), "pc_browser_clicca", {"mano": 1, "nome": "pulsante: Salva l'ordine"}, CHI)
ver("pulsante: Avanti" in d and "Salva l'ordine" not in d, "nei gesti pronti va il pulsante che c'e' davvero", d)
t0 = time.time()
for lungo in ("la sabbia " * 6000, "togli la " * 6000, "alle sette e " * 5000, " " * 40000):
    C.da_togliere(lungo), C.ora_voluta(lungo)
ver(time.time() - t0 < 3, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")
H.fine()
