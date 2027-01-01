"""«Nel curriculum di Ines aggiungi il telefono»: in Jack Code su un PC è un lavoro sui suoi documenti, anche se non dice dove stanno (lavoro_pc.in_un_suo_foglio)."""
import os, pathlib, sys
for k in ("SUPABASE_URL", "SUPABASE_KEY"):
    os.environ[k] = ""
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent)]
from app import lavoro_pc as L  # noqa: E402

fatte = tutte = 0


def ver(nome, ok):
    global fatte, tutte
    tutte += 1
    fatte += bool(ok)
    print(("OK   " if ok else "FAIL ") + nome)


SI = """nel curriculum di Ines aggiungi il telefono nuovo
nel volantino aggiungi una riga con l'orario
nel contratto cambia la data
nella lista della spesa aggiungi il pane
nel mio cv aggiorna il numero di telefono
nella lettera per il condominio cambia la data in 12 marzo
nel verbale togli la frase sul tetto
nel listino cambia il prezzo del pane
cambia la data nel contratto
togli Rosa dalla lista degli invitati
traduci in inglese la lettera per la scuola
nella tabella delle ore metti che giovedì ho fatto 5 ore
al listino aggiungi la voce tagliando
il preventivo per Verdolini va cambiato: la porta costa 300 euro
nell'elenco dei soci mi puoi aggiungere Ines Verdolini
correggimi gli errori nella relazione di storia
segna nel foglio presenze che Fulvio è assente
nel curriculum di Ines metti per primo che da novembre lavoro alla mensa come aiuto cuoca, scritto come gli altri""".split("\n")
NO = """scrivimi una lettera al condominio
nella ricetta della carbonara ci va la panna?
che cosa si scrive in un curriculum
come si aggiunge la data in una lettera formale?
nel curriculum si mette la foto?
quanto costa un contratto di affitto registrato
nella lettera che mi hai scritto cambia la data
ti incollo la lettera: cambia la data nella lettera
traduci questa lettera: cara Ines, ci vediamo domani
di solito nel verbale si aggiunge chi è assente?
qual è la capitale della Francia
raccontami una storia
meglio Word o Excel per un elenco?""".split("\n")
for t in SI:
    ver(f"in Jack Code sul PC: «{t[:60]}»", L.e_uso(t, [t], sue_cose=2))
for t in NO:
    ver(f"no: «{t[:60]}»", not L.in_un_suo_foglio(t))
for t in ("nella lista della spesa aggiungi il pane", "nella lettera cambia la data", "togli Rosa dalla lista degli invitati"):
    ver(f"in una chat, può essere un testo scritto lì: «{t}»", not L.e_uso(t, [t], sue_cose=1))
for t in ("nel codice cambia il colore del titolo", "nella pagina metti un pulsante rosso"):
    ver(f"è codice: «{t}»", not L.e_uso(t, [t], sue_cose=2))
print(f"{fatte}/{tutte} prove passate")
sys.exit(fatte != tutte)
