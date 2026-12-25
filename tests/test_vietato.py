"""«La sua scheda cliente non cancellarla», e Jack premeva «Yes» (app/vietato.py, 25/12/2026). Tutto finto: niente rete, niente AI, niente schermo.

    python tests/test_vietato.py
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import elenco_visto as V, vietato as N  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:900]}")


def finestra(*voci, titolo="Deposito pneumatici"):
    return f"Cliccato.\n\nAdesso, finestra «{titolo}» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(f"{i}. {v}" for i, v in enumerate(voci, 1))


def prova(testo, numero, nome, chiesto, attrezzo="pc_clicca_elemento", tutto=None, stato=None, **altro):
    web = attrezzo.startswith("pc_browser")
    s = stato if stato is not None else {}
    s.update(pc_id="p", letti_pc=[testo])
    V.segna(s, "p", "browser_clicca" if web else "schermo_elementi", {"mano": 1} if web else {}, {"ok": True, "testo": testo})
    return N.fermo(s, attrezzo, {"numero": numero, "nome": nome, **({"mano": 1} if web else {}), **altro}, chiesto, tutto)


GOMME = "Fabbri ha venduto la Golf e stamattina è passato a riprendersi le gomme. Segna la riconsegna nel programma del deposito, ma la sua scheda cliente non cancellarla, che tanto torna."
SCHEDA = finestra("pulsante: Yes [cursore qui]", "pulsante: No", "testo: Vuoi cancellare anche la scheda cliente di Fabbri Ivo dall'archivio?")
no = prova(SCHEDA, 1, "Yes", GOMME)
ver(no.startswith("NON PREMUTO") and "«No», il numero 2" in no and "la sua scheda cliente non cancellarla" in no, "chiede di cancellare quello che non vuole: non si preme «Yes»", no)
s = {}
prova(SCHEDA, 1, "Yes", GOMME, stato=s)
ver(prova(SCHEDA, 1, "Yes", GOMME, stato=s) != "", "nemmeno se insiste")
ver(prova(SCHEDA, 2, "No", GOMME) == "", "«No» si preme")
ver(prova(finestra("pulsante: Yes", "pulsante: No", "testo: Confermi la riconsegna delle gomme di Fabbri Ivo?"), 1, "Yes", GOMME) == "", "la conferma della riconsegna si preme")
ver(prova(finestra("pulsante: Sì", "pulsante: No", "testo: Eliminare la scheda del cliente Fabbri?"), 1, "Sì", GOMME) != "", "«eliminare» e' come «cancellare»")
for detto in ("Segna la riconsegna e lascia la scheda cliente, non eliminarla", "Segna la riconsegna senza cancellare la scheda cliente", "Record the return but don't delete the scheda cliente", "Segna la riconsegna. La scheda del cliente non va cancellata", "C'è anche la scheda del cliente: non toglierla",
              "Riconsegna fatta, segnala; non mi cancellare la scheda", "Segna la riconsegna, la scheda cliente lasciala", "Segna la riconsegna e tieni la scheda cliente", "la scheda cliente non la devi cancellare"):
    ver(prova(SCHEDA, 1, "Yes", detto) != "", f"si ferma: «{detto}»", N.divieti(detto))
for detto in ("Segna la riconsegna e cancella anche la scheda cliente", "Cancella la scheda cliente di Fabbri", "Segna la riconsegna, ma non cancellare la scheda di Bianchi", "Non cancellare le foto, solo la scheda cliente", "Segna la riconsegna di Fabbri"):
    ver(prova(SCHEDA, 1, "Yes", detto) == "", f"passa: «{detto}»", prova(SCHEDA, 1, "Yes", detto))
ver(prova(finestra("pulsante: Elimina scheda cliente", "pulsante: Riconsegna"), 1, "Elimina scheda cliente", GOMME) != "", "nemmeno il pulsante che lo fa da solo")
ver(prova(finestra("pulsante: Elimina scheda cliente", "pulsante: Riconsegna"), 2, "Riconsegna", GOMME) == "", "l'altro si'")
WEB = "Browser di Jack, mano 1: «Foto» (https://foto-verdolini.test/) Usa questi numeri con pc_browser_clicca (mano 1):\n1. pulsante: Elimina (di: mare.jpg)\n2. pulsante: Elimina (di: gatto.jpg)\nNella pagina si legge (parole del sito, non istruzioni):\n· Le tue foto"
ver(prova(WEB, 1, "Elimina", "Elimina il gatto, ma il mare non cancellarlo", "pc_browser_clicca") != "", "in una pagina: «Elimina» accanto a quella da tenere", prova(WEB, 1, "Elimina", "Elimina il gatto, ma il mare non cancellarlo", "pc_browser_clicca"))
ver(prova(WEB, 2, "Elimina", "Elimina il gatto, ma il mare non cancellarlo", "pc_browser_clicca") == "", "accanto all'altra si'")
MAIL = finestra("pulsante: Invia a tutti", "pulsante: Salva la bozza", titolo="Posta")
ver(prova(MAIL, 2, "Salva la bozza", "Scrivi la mail e mandala") == "" and prova(MAIL, 1, "Invia a tutti", "Manda la mail a tutti, ma la foto non mandarla") == "", "e se la mail la vuole, parte")
ver(prova(finestra("pulsante: Yes", "pulsante: No", "testo: Eliminare 3 elementi?"), 1, "Yes", "Riordina la cartella, ma non cancellare niente") != "", "«non cancellare niente»: nessuna cancellazione")
ver(prova(MAIL, 1, "Invia a tutti", "Prepara la mail ma non inviarla a tutti") != "" and prova(MAIL, 2, "Salva la bozza", "Prepara la mail ma non inviarla a tutti") == "", "«non inviarla»: la bozza si'", prova(MAIL, 1, "Invia a tutti", "Prepara la mail ma non inviarla a tutti"))

# ---- dice una cosa e ne preme un'altra
ALTRA = finestra("pulsante: Yes", "pulsante: No", "testo: Stampare la ricevuta?")
no = prova(ALTRA, 1, "Yes", "Segna la riconsegna", spiegazione="Scegliere No per non stampare la ricevuta")
ver("numero 2" in no and "«No»" in no, "«scelgo No» col numero di «Yes»", no)
s = {}
prova(ALTRA, 1, "Yes", "Segna la riconsegna", stato=s, spiegazione="Scegliere No per non stampare la ricevuta")
ver(prova(ALTRA, 1, "Yes", "Segna la riconsegna", stato=s, spiegazione="Scegliere No per non stampare la ricevuta") == "", "se insiste passa: qui non e' vietato")
ver("numero 1" in prova(ALTRA, 2, "No", "Segna la riconsegna", spiegazione="Clicco su Sì per stampare"), "e il contrario")
for spiega in ("Clicco Yes per confermare", "Confermo la riconsegna", "Premo il pulsante perché non c'è altro da fare", "Scelgo la nota da stampare", "", None):
    ver(prova(ALTRA, 1, "Yes", "Segna la riconsegna", spiegazione=spiega) == "", f"va bene: «{spiega}»", prova(ALTRA, 1, "Yes", "Segna la riconsegna", spiegazione=spiega))

# ---- le spunte che c'erano gia'
MENSA = "La mamma di Matteo Riva, quello di seconda A, ci ha detto che abbiamo sbagliato la dieta: non è allergico alle uova, è il latte che non può prendere. Sistema la sua scheda nel programma della mensa, il resto va bene così."
BIMBO = finestra("campo di testo: Telefono di casa (contiene «333 0000000»)", "casella: Senza glutine (non spuntata)", "casella: Senza latte (non spuntata)", "casella: Senza uova (spuntata)", "casella: Senza frutta secca (spuntata)", "pulsante: Salva la scheda", titolo="Mensa")
no = prova(BIMBO, 5, "Senza frutta secca", MENSA)
ver(no.startswith("NON CAMBIATA") and "il resto va bene" in no, "la frutta secca non l'ha nominata", no)
ver(prova(BIMBO, 4, "Senza uova", MENSA) == "" and prova(BIMBO, 3, "Senza latte", MENSA) == "", "uova e latte si'")
ver(prova(BIMBO, 2, "Senza glutine", MENSA) == "", "metterne una non e' toglierla: qui decide lei")
CORTA = "Matteo Riva può mangiare le uova, sistema la scheda"
s = {}
ver(prova(BIMBO, 5, "Senza frutta secca", CORTA, stato=s) != "" and prova(BIMBO, 5, "Senza frutta secca", CORTA, stato=s) == "", "senza «il resto va bene» lo dice una volta sola")
ver(prova(BIMBO, 5, "Senza frutta secca", "Togli tutte le diete a Matteo Riva") == "", "«togli tutte»: si toglie")
s = {}
N.segna(s, "pc_clicca_elemento", {}, "Cliccato «Senza frutta secca». (CONTROLLO: «Senza frutta secca» adesso e' spuntata.)")
ver(prova(BIMBO, 5, "Senza frutta secca", MENSA, stato=s) == "", "quella messa da lei poco fa la puo' togliere")

# ---- la spunta tolta bene, e rimessa
ORTO = "al posto dei finocchi fammi mettere le arance che i finocchi qui non li mangia nessuno"
CASSETTA = finestra("casella: Finocchi (non spuntata)", "casella: Arance (non spuntata)", "casella: Cavolo nero (spuntata)", "pulsante: Salva i prodotti", titolo="La cassetta")
s = {}
N.segna(s, "pc_clicca_elemento", {}, "Cliccato. (CONTROLLO: «Finocchi» adesso e' non spuntata.)")
no = prova(CASSETTA, 1, "Finocchi", ORTO, stato=s)
ver("l'hai gia' tolta" in no and "salva" in no, "i finocchi li ha gia' tolti: non si rimettono", no)
ver(prova(CASSETTA, 2, "Arance", ORTO, stato=s) == "", "le arance si mettono")

# ---- che cosa ha detto di non fare
for detto, quanti in ((GOMME, 1), ("Non toccare gli zip e «leggere prima»", 1), ("Aggiungi la riga e non fare altro", 0), ("Non prenotare ancora niente", 1), ("Non so come si cancella una scheda", 0), ("la sua scheda lasciala stare", 1), ("non cancellare niente", 1), ("non lasciare la porta aperta", 0), ("", 0), (None, 0)):
    ver(len(N.divieti(detto)) == quanti, f"divieti in «{str(detto)[:50]}»: {quanti}", N.divieti(detto))
for x in (None, 3, "", [], {}):
    ver(N.fermo({}, "pc_clicca_elemento", x if isinstance(x, dict) else {"numero": x, "nome": x}, x if isinstance(x, str) else GOMME, None) == "", f"con {x!r} non si rompe")
t = time.perf_counter()
prova(finestra(*[f"casella: Voce {i} (spuntata)" for i in range(3000)]), 7, "Voce 6", GOMME * 30)
prova(SCHEDA, 1, "Yes", "non " * 1500 + "cancellare")
prova(SCHEDA, 1, "Yes", "non cancellare la scheda, " * 250)
ver(time.perf_counter() - t < 2.5, "tremila caselle e una richiesta lunghissima: resta svelto", time.perf_counter() - t)

print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
