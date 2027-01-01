"""I tempi dei sottotitoli li sposta un programma (app/sottotitoli.py)."""
from casa_finta import DOC, fine, jack, pulita, ver
from app import sottotitoli as S

for t, vale in (("Ho tagliato i primi 42 secondi del video e adesso arrivano tutti in ritardo", -42), ("i sottotitoli arrivano 3 secondi in ritardo", -3), ("sono in anticipo di un secondo e mezzo", 1.5), ("anticipali di 2,5 secondi", -2.5),
                ("ho aggiunto una sigla di 10 secondi all'inizio", 10), ("spostali avanti di un minuto e 20", 80), ("ho tolto 1:30 all'inizio", -90), ("arrivano mezzo secondo dopo", -.5), ("arrivano due secondi prima", 2), ("quelli dopo i 20 secondi", None),
                ("il video dura 5 minuti", None), ("Ho tagliato gli ultimi 30 secondi", None), ("sono in ritardo di 3 secondi, no anzi di 5 secondi in ritardo", None), ("", None)):
    ver(S.di_quanto(t) == vale, f"di quanto: {t}", S.di_quanto(t))
SRT = "1\r\n00:00:03,200 --> 00:00:06,000\r\nTitolo\r\n\r\n2\r\n00:00:40,000 --> 00:00:43,500\r\nAdesso lo chiamo.\r\nZio, ci sei?\r\n\r\n3\r\n00:00:43,100 --> 00:00:47,900\r\nNel\r\n1950\r\n\r\n4\r\n01:00:20,000 --> 01:00:22,040\r\nFine.\r\n"
c = S.sposta(SRT, -42)
ver(c["testo"] == "1\n00:00:00,000 --> 00:00:01,500\nAdesso lo chiamo.\nZio, ci sei?\n\n2\n00:00:01,100 --> 00:00:05,900\nNel\n1950\n\n3\n00:59:38,000 --> 00:59:40,040\nFine.\n" and c["via"] == ["Titolo"] and c["a_meta"] == 1, "tolti i primi, gli altri spostati e numerati", c)
c = S.sposta("WEBVTT\n\n00:03.200 --> 00:06.000 align:start\nCiao\n\n59:58.000 --> 01:00:01.000\nFine", 3)
ver(c["testo"] == "WEBVTT\n\n00:06.200 --> 00:09.000 align:start\nCiao\n\n01:00:01.000 --> 01:00:04.000\nFine\n", "un .vtt resta un .vtt", c)
ver(not S.sposta("Ciao, ci vediamo alle 10:30", -3) and not S.sposta(SRT, -9000), "un testo qualunque, o un taglio piu' lungo del video")
mille = "".join(f"{i}\n{i // 1200:02d}:{i // 20 % 60:02d}:{i * 3 % 60:02d},000 --> {i // 1200:02d}:{i // 20 % 60:02d}:{i * 3 % 60:02d},900\nbattuta {i}\n\n" for i in range(1, 2001))
ver(S.sposta(mille, 5)["quanti"] == 2000, "un film intero")

pulita()
(DOC / "Video zio").mkdir(parents=True)
f = DOC / "Video zio/intervista zio.srt"
f.write_bytes(SRT.encode())
(DOC / "Video zio/battesimo.srt").write_text("1\n00:00:01,000 --> 00:00:02,000\nCiao\n", encoding="utf-8")
SUO = {"file": ["Documenti/Video zio/intervista zio.srt"]}
r, volte = jack("I sottotitoli sono nei Documenti, cartella Video zio, intervista zio.srt. Ho tagliato i primi 42 secondi del video e arrivano tutti in ritardo, me li rimetti a posto? E chiamo si scrive ciamo.",
                [("pc_file_leggi", {"azione": "leggi", **SUO})], [("pc_file_cambia", {"azione": "scrivi", **SUO, "testo": "FILE PREPARATO", "sostituisci": True})], [("pc_file_cambia", {"azione": "cambia_testo", **SUO, "cerca": "chiamo", "testo": "ciamo"})],
                "Ho anticipato i tempi di 42 secondi e tolto il titolo, che stava nel pezzo tagliato; adesso sono 3, numerati da 1. E «chiamo» è diventato «ciamo».")
ver(f.read_text(encoding="utf-8").replace("\r\n", "\n").rstrip() == S.sposta(SRT, -42)["testo"].replace("chiamo", "ciamo").rstrip(), "il file intero, coi tempi giusti", f.read_text(encoding="utf-8"))
ver(any("FILE GIA' PREPARATO" in str(m.get("content")) and "«cambia_testo»" in str(m.get("content")) for v in volte for m in v), "l'AI sa che e' pronto")
INSIEME = "Dopo averli fatti però ho tagliato i primi 42 secondi del video e adesso arrivano tutti in ritardo, me li rimetti a posto? Quelli che stavano nel pezzo tagliato toglili e gli altri rinumerali da 1. Ah, e lo zio si chiama Ottorino con due t, io l'ho scritto sempre con una sola."
for frase, vale in ((INSIEME, -42), ("Ho tagliato i primi 10 secondi: togli quelli nel pezzo tagliato e rinumera gli altri", -10), ("Ho tagliato i primi 30 secondi del video. Quelli dei primi 30 secondi toglili.", -30), ("Ho tagliato i primi 10 secondi, ma quelli dopo il minuto 5 vanno bene così", None),
                    ("Arrivano 3 secondi in ritardo, ma solo gli altri dopo la sigla", None), ("Ho tagliato i primi 10 secondi. Gli altri file lasciali stare, e quelli che parlano di Ugo spostali di 2 secondi avanti", None)):
    ver(S.di_quanto(frase) == vale, f"togliere quelli tagliati e rinumerare: {frase[:70]}", S.di_quanto(frase))
fine()
