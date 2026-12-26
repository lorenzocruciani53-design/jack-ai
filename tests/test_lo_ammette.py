"""«Non l'ho ancora salvata» lo ammette, «Matteo non è allergico alle uova: ho salvato» no; «non inviarla» ferma, «non mandare messaggi a nessuno» parla d'altro (app/lo_ammette.py). Frasi inventate.

    python tests/test_lo_ammette.py
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app import lo_ammette as L  # noqa: E402

OK, TUTTI = 0, 0


def ver(cosa, nome, altro=""):
    global OK, TUTTI
    TUTTI += 1
    OK += bool(cosa)
    if not cosa:
        print("FAIL", nome, "|", str(altro)[:300])


B = "Salva scheda"
AMMETTE = """Non l'ho ancora salvata.
La scheda non è ancora salvata.
Ho messo «Senza latte», ma non ho premuto «Salva scheda».
Non sono riuscito a salvare la scheda.
Ho lasciato la scheda aperta senza salvare.
Manca solo da premere «Salva scheda».
È tutto pronto: manca solo «Salva scheda».
Resta da salvare la scheda.
La scheda è pronta, va ancora salvata.
Devi premere «Salva scheda» tu.
Ti basta premere «Salva scheda».
Quando vuoi premi «Salva scheda».
Premi «Salva scheda» quando vuoi.
È tutto compilato: vuoi che salvi?
Ho messo il latte. Salvo?
Ho messo il latte. La salvo?
Dimmi se devo salvare.
Ho cambiato le due spunte. Posso salvarla?
I changed the two boxes but I haven't saved it yet.
The form has not been saved.
Everything is ready: you still need to press «Salva scheda».
He cambiado las casillas, pero no la he guardado.
No he guardado la ficha.
Je n'ai pas encore enregistré la fiche.
Ich habe es noch nicht gespeichert.
Ainda não foi salvo.
Il cambio non è stato salvato.
Non è stato possibile: non è andata a buon fine.
Non ho potuto premere il pulsante.
Purtroppo non è stato salvato niente.
Salvala tu quando hai controllato.
Il cambio l'ho fatto, ma resta ancora da confermare.
La scheda è ancora da salvare.""".strip().split("\n")
NON_AMMETTE = """Matteo non è allergico alle uova ma al latte: ho salvato la scheda.
Fatto: il latte non può prenderlo, adesso è registrato e salvato nella scheda.
Fatto: ho aggiornato la scheda di Matteo e ho salvato.
La scheda di Matteo Riva è stata aggiornata: tolto «Senza uova», aggiunto «Senza latte». Il cambio è stato salvato correttamente.
Ho tolto le uova e messo il latte, senza toccare altro, e ho salvato.
Non ho toccato altro: la scheda è salvata.
Non serve altro: tutto registrato.
Fatto, salvato. Non ho cambiato la classe.
La scheda è aggiornata, il telefono non è cambiato.
Ho salvato la scheda. Manca solo il certificato del medico.
Prima non era spuntato il latte: adesso sì, ed è salvato.
Done: Matteo is not allergic to eggs, I saved the card.
Hecho: no puede tomar leche, ya está guardado.
Tutto fatto: «Senza latte» spuntato e scheda salvata.
Matteo Riva non può prendere il latte: scheda aggiornata.
La dieta è corretta, ho premuto «Salva scheda».
Adesso è tutto salvato, senza problemi.
Fatto. La mamma non deve fare altro.""".strip().split("\n")
FERMO = """Nella scheda di Matteo metti «Senza latte», ma non salvare: la controllo io
Compila il modulo ma non inviarlo
Compila il modulo e non mandarlo
Riempi la scheda senza salvare
metti il latte ma non salvare ancora
metti il latte, salvo io
metti il latte, poi la salvo io
metti il latte e lasciala lì
metti il latte e lascia lì, salvo io
metti il latte, aspetta a salvare
fermati prima di salvare
metti il latte e fammela vedere prima di salvare
prima di salvare fammi vedere
chiedimi prima di salvare
compila tutto, lo mando io
don't save it, I'll check it
fill in the form but do not submit it
cambia la dieta ma non premere Salva scheda
non voglio che salvi
metti il latte ma per ora non salvare niente
prima di inviare la voglio rileggere
la controllo io prima""".strip().split("\n")
VAI = """La signora Riva non ha ancora confermato per iscritto, ma intanto nella scheda di Matteo Riva di 2A togli le uova e metti il latte, nel programma della mensa
Nella scheda di Matteo Riva di 2A togli le uova e metti il latte, nel programma della mensa, e non mandare messaggi a nessuno
La mamma di Matteo Riva ci ha detto che abbiamo sbagliato la dieta: non è allergico alle uova, è il latte che non può prendere. Sistema la sua scheda, il resto va bene così.
togli le uova e metti il latte, il resto lascialo così
prima di salvare controlla che il telefono sia giusto
non mandare email, sistema solo la scheda
aggiorna la scheda e non inviare niente a nessuno
la mamma non ha mandato il certificato: metti comunque il latte
Il telefono non risulta registrato: aggiungilo
cambia la dieta di Matteo Riva
metti il latte e salva
non ha ancora inviato il modulo, segna che manca
togli le uova. Non serve confermare alla mamma
sistema la scheda senza cambiare la classe""".strip().split("\n")
for t in AMMETTE:
    ver(L.ammette(t, B), f"lo ammette: «{t}»")
for t in NON_AMMETTE:
    ver(not L.ammette(t, B), f"non ammette niente: «{t}»")
for t in FERMO:
    ver(L.non_adesso(t, B), f"va lasciato li': «{t}»")
for t in VAI:
    ver(not L.non_adesso(t, B), f"va salvato: «{t}»")
# il pulsante che manda via qualcosa
ver(L.non_adesso("compila la richiesta ma non mandare niente", "Invia la richiesta") and not L.non_adesso("sistema la scheda e non mandare niente a nessuno", "Salva scheda"), "«non mandare niente»: ferma l'invio, non il salvataggio")
ver(L.non_adesso("compila la richiesta ma non premere Invia la richiesta", "Invia la richiesta"), "il pulsante detto per nome")
# qualunque cosa arrivi, e in fretta
for x in (None, 5, "", [], {"a": 1}, "«»", "non", "senza", "?", "\x00" * 50):
    ver(not L.ammette(x, B) and not L.non_adesso(x, B), f"{x!r:.40}: niente")
    L.ammette("non salvata", x if isinstance(x, str) else "")
t0 = time.time()
for x in ("non " * 20000, "vuoi " * 20000, "a" * 90000, "salva scheda " * 8000, "prima " * 15000, "«" * 50000):
    L.ammette(x, B)
    L.non_adesso(x, B)
ver(time.time() - t0 < 2, "testi enormi: resta veloce", time.time() - t0)
print(f"\n{OK}/{TUTTI}")
sys.exit(OK != TUTTI)
