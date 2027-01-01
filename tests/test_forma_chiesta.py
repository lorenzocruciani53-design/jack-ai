"""La forma che l'utente chiede o che serve: la tabella, il conto gia' fatto, i consigli per un colloquio (formato.py, campi.py, 1/1/2027). Senza AI."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import campi, formato  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else extra)


for si in ("Fammi una tabella con pro e contro di comprare o affittare casa", "dammi una tabella con le tabelline del 7", "metti in tabella: Ada 30, Leo 25", "confronta iPhone e Android in una tabella", "crea una tabellina con i giorni e i pasti",
           "mettimi tutto in una tabella", "vorrei una piccola tabella dei costi"):
    campo = campi.campo(si)[0]
    chk(f"tabella: {si[:45]}", formato.chiede_tabella(si) and formato.vuole_altra_forma(si, campo) and "TABELLA" in formato.nota(si, campo), (campo, formato.nota(si, campo)[:80]))
for no in ("fammi una tabella Excel con le spese", "come si legge una tabella nutrizionale?", "crea una tabella in Word", "la tabella millesimale del condominio chi la fa?", "scrivi una tabella sql per i clienti", "che cos'è la tavola periodica?"):
    chk(f"non in chat: {no[:45]}", not formato.chiede_tabella(no))
chk("il conto pronto prende la sua forma", "niente passaggi numerati" in formato.stampo(campi.CONTI, 2, "", True, speciale=formato.CONTO_PRONTO))
chk("senza nota restano i passaggi", "passaggi numerati" in formato.stampo(campi.CONTI, 2, "", True) and formato.CONTO_PRONTO not in formato.stampo(campi.CONTI, 2, "", True))
for d in ("Sto per fare un colloquio come cameriere, quali 3 domande mi faranno e come rispondo?", "che domande fanno a un colloquio da commessa?"):
    chk(f"consigli: {d[:45]}", campi.campo(d)[0] != campi.TESTO, campi.campo(d))
for d in ("scrivi una mail per fissare un colloquio e fare due domande", "mi hanno scritto che non ci sono posti, come rispondo?"):
    chk(f"testo: {d[:45]}", campi.campo(d)[0] == campi.TESTO, campi.campo(d))
for si in ("Programmami 3 giorni a Lisbona a fine aprile, budget basso", "Organizzami un weekend a Napoli", "tre giorni a praga cosa vedere?", "itinerario di 4 giorni in Sicilia con bambini"):
    chk(f"viaggio: {si[:45]}", "Giorno 1" in formato.stampo(*campi.campo(si), speciale=formato.speciale(si)), campi.campo(si))
for no in ("programma di 5 giorni in palestra", "ho 3 giorni a casa, cosa faccio?", "organizza le mie 3 giornate in ufficio", "quanto costa un weekend a Napoli?"):
    chk(f"non e' un viaggio: {no[:45]}", formato.speciale(no) != formato._ITINERARIO)
for riga, atteso in (("$3 / 5 = (?) / 20$", "3 / 5 = (?) / 20"), ("a) $2 / 3$ e $8 / 12$", "a) 2 / 3 e 8 / 12"), ("da $5 a $10", "da $5 a $10"), ("costa $5 / $10 al mese", "costa $5 / $10 al mese")):
    chk(f"dollari: {riga}", formato._senza_formule(riga) == atteso, formato._senza_formule(riga))
corretta = formato.applica_correzioni("```testo\nQual è il tuo gusto?\n```\n\n- Qual'è → Qual è (senza apostrofo)\n- ?\" → ? (punteggiatura)", 'Correggi: "Qual\'è il tuo gusto?"')
chk("le virgolette di chi chiede non sono un errore", "punteggiatura" not in corretta and "senza apostrofo" in corretta, corretta)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
