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
# «Prenota», «Iscriviti»: qui a premere all'ultimo puo' essere l'app, col «si'» dell'utente (26/12/2026). Chi ha detto che ci pensa lui non se lo deve sentir chiedere
for t in """Riempimi il modulo del treno, poi a prenotare ci penso io
compila tutto, a prenotare ci penso io
compila la richiesta e a mandarla poi ci penso io
ci penso io a prenotare, tu prepara solo i dati
compilalo tutto ma prenoto io
la prenotazione la faccio io, tu riempi il modulo
guarda che posti ci sono ma non prenotare ancora niente
metti i nostri dati senza prenotare
prepara la prenotazione e lascia a me l'ultimo passo
riempi il modulo e lascia la conferma a me
compila tutto e lasciami l'ultimo clic
mi iscrivo io, tu preparami la pagina
fammi vedere le corse e metti i nomi, poi decido io
fill in the form, I'll book it myself
fill it in but leave the last step to me
put our names in but don't book anything yet
let me check it before you book
rellena el formulario pero reservo yo
preenche tudo, mas reservo eu""".split("\n"):
    ver(L.non_adesso(t, "Prenota i posti"), f"lo fa partire lui: «{t}»")
for t in """prenotami i posti sul treno, a pagare ci penso io in stazione
prenota per quattro, ad avvisare gli altri ci penso io
il pagamento lo faccio io sul posto, tu prenota
prenota due posti per me e per Carla, poi decidiamo chi guida
siamo io, mia moglie e i due ragazzi: prenotaci i posti
lascia la prenotazione di sabato com'è e aggiungine una per domenica
lasciami la prenotazione del 4 e spostami quella del 5
iscrivi mia figlia al corso, a portarla ci penso io
prenota tu, io non ci riesco
prenota e mandami la conferma
book the table, I'll drive
book us three seats and leave the return to later
book the train for me and Anna""".split("\n"):
    ver(not L.non_adesso(t, "Prenota i posti"), f"va prenotato: «{t}»")
# il pulsante che manda via qualcosa
ver(L.non_adesso("compila la richiesta ma non mandare niente", "Invia la richiesta") and not L.non_adesso("sistema la scheda e non mandare niente a nessuno", "Salva scheda"), "«non mandare niente»: ferma l'invio, non il salvataggio")
ver(L.non_adesso("compila la richiesta ma non premere Invia la richiesta", "Invia la richiesta"), "il pulsante detto per nome")
# qualunque cosa arrivi, e in fretta
for x in (None, 5, "", [], {"a": 1}, "«»", "non", "senza", "?", "\x00" * 50):
    ver(not L.ammette(x, B) and not L.non_adesso(x, B), f"{x!r:.40}: niente")
    L.ammette("non salvata", x if isinstance(x, str) else "")
t0 = time.time()
for x in ("non " * 20000, "vuoi " * 20000, "a" * 90000, "salva scheda " * 8000, "prima " * 15000, "«" * 50000, "a prenotare " * 7000, "lascia a me " * 7000, "leave the last " * 5000):
    L.ammette(x, B)
    L.non_adesso(x, B)
ver(time.time() - t0 < 2, "testi enormi: resta veloce", time.time() - t0)
print(f"\n{OK}/{TUTTI}")
sys.exit(OK != TUTTI)
