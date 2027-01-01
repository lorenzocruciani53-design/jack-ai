"""Il file della spesa sta nei Documenti, la foto nei Download: ognuno si cerca dov'e', e la riga nuova somiglia alle altre (1/1/2027)."""
from casa_finta import *  # noqa: F401,F403
from app import cambia_parole, file_pc, lavoro_pc, non_chiesto

BAITA = ("allora ehm nel file della spesa per la baita quello nei documenti aggiungimi le lampadine anzi no le lampadine ce le ho mettici le pile stilo ecco e poi già che ci sei la foto del tetto "
         "quella che sta nei download spostamela nelle immagini che dopo mi serve")
for frase, dove in ((BAITA, ""), ("metti il latte nella lista della spesa e la foto che sta nei download spostala nelle immagini", ""), ("salva il contratto che è nei download sul desktop", "Desktop"),
                    ("fammi un riassunto del pdf che sta nei download e mettilo sul desktop", "Desktop"), ("metti le pile nella spesa che ho nei documenti", ""), ("salvala nei documenti", "Documenti"),
                    ("salva l'allegato che trovi nei download nei documenti", "Documenti"), ("scarica la fattura e lasciala nei download", "Download"), ("fammi un elenco delle foto che stanno nelle immagini", ""),
                    ("metti quello sul desktop", "Desktop"), ("metti quella che ti ho mandato sul desktop", "Desktop"), ("crea un file di testo sul desktop con i nomi che sono nei documenti", "Desktop"),
                    ("mettimi sul desktop le foto che stanno nei download", "Desktop"), ("salva sul desktop l'elenco che hai fatto", "Desktop")):
    ver(lavoro_pc.cartella_chiesta(frase) == dove, f"dove lo vuole: «{frase[:70]}»", lavoro_pc.cartella_chiesta(frase))
ver(non_chiesto.al_suo_posto({"azione": "scrivi", "in_fondo": True, "file": ["Documenti/spesa.txt"]}, "aggiungi il latte alla spesa e salvala sul desktop") == "", "in fondo a un file che c'e' gia': la cartella non si cambia")
ver(non_chiesto.al_suo_posto({"azione": "scrivi", "file": ["Documenti/spesa/spesa.txt"]}, "scrivi la spesa e salvala sul desktop") == "Desktop/spesa.txt", "un file nuovo nella cartella sbagliata si corregge ancora")

for capo in ("\n", "\r\n"):
    pulita()
    (DOC / "spesa baita.txt").write_bytes(capo.join(["carta igienica", "sale grosso", "detersivo piatti", ""]).encode())
    (DOWN / "tetto baita.jpg").write_bytes(b"\xff\xd8x")
    jack(BAITA, [("pc_file_cambia", {"azione": "scrivi", "in_fondo": True, "file": ["spesa baita.txt"], "cartella": "Documenti", "testo": "- pile stilo", "spiegazione": "Aggiungo"})], "Fatto.")
    ver((DOC / "spesa baita.txt").read_bytes().decode() == capo.join(["carta igienica", "sale grosso", "detersivo piatti", "pile stilo", ""]), f"le pile finiscono nella spesa dei Documenti, senza trattino ({capo!r})",
        (DOC / "spesa baita.txt").read_bytes())
    d, _k, _r = cambia_parole.cambia(capo.join(["sale", "detersivo piatti", ""]).encode(), "a.txt", "detersivo piatti", "detersivo piatti\npile stilo")
    ver(cambia_parole.rimaste(d, "a.txt", "detersivo piatti", "detersivo piatti\npile stilo") == [], f"una riga aggiunta sotto non e' «ancora scritto in un altro modo» ({capo!r})")
ver(cambia_parole.rimaste(b"ROSSI e Rossi Mario", "a.txt", "Rossi", "Rossi Mario") == ["ROSSI"], "quello scritto davvero in un altro modo si dice ancora")

C = file_pc.come_le_altre_righe
for vecchio, nuovo, tipo, esito in (("pane\nlatte\n", "- uova", ".txt", "uova"), ("- pane\n- latte\n", "uova", ".txt", "- uova"), ("- pane\n- latte", "* uova\n* burro", ".txt", "- uova\n- burro"), ("1. pane\n2. latte\n", "uova", ".txt", "3. uova"),
                                    ("1) pane\n2) latte\n", "1) uova\n2) burro", ".txt", "3) uova\n4) burro"), ("Da comprare:\n- pane\n- latte\n", "uova", ".txt", "- uova"), ("- pane\n- latte\n", "Totale: 12 euro", ".txt", "Totale: 12 euro"),
                                    ("pane\nlatte\n", "uova", ".txt", "uova"), ("- pane\n- latte\n\nCiao Ada\nci vediamo", "- uova", ".txt", "uova"), ("Caro diario\n", "- uova", ".txt", "- uova"), ("a;b\nc;d\n", "- e;f", ".csv", "- e;f"),
                                    ("pane\n- latte\n", "uova", ".txt", "uova"), ("# Lista\ntesto uno\ntesto due\n", "- uova", ".md", "- uova"), ("- pane\n- latte\n", "\n- uova", ".txt", "\n- uova"), ("", "- uova", ".txt", "- uova"),
                                    ("• pane\n• latte\n", "uova", ".txt", "• uova"), ("1. pane\n1. latte\n", "uova", ".txt", "uova"), ("  - pane\n  - latte\n", "- uova", ".txt", "  - uova"), ("3 mele\n2 pere\n", "4 uova", ".txt", "4 uova"),
                                    ("01/01 gita\n02/01 cena\n", "03/01 cinema", ".txt", "03/01 cinema")):
    ver(C(vecchio, nuovo, tipo) == esito, f"una riga come le altre: {vecchio!r} + {nuovo!r}", C(vecchio, nuovo, tipo))
fine()
