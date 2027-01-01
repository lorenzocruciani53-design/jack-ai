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

# i tempi rifatti a mano, con uno sbagliato; e il nome del nonno, che in minuscolo e' il dottore
NONNO = "1\n00:00:03,200 --> 00:00:06,000\nFontanella\n\n2\n00:00:43,100 --> 00:00:47,900\nMi chiamo Otorino Ferri.\n\n3\n00:02:41,000 --> 00:02:46,600\nOtorino, alza la sbarra!\n\n4\n00:03:10,000 --> 00:03:15,250\nL'otorino mi disse: troppi fischi.\n"
G = {"file": ["Documenti/Video nonno/intervista nonno.srt"]}
CHIEDE = "I sottotitoli sono nei Documenti, cartella Video nonno, intervista nonno.srt. Ho tagliato i primi 42 secondi del video e adesso arrivano tutti in ritardo, me li rimetti a posto? Quelli che stavano nel pezzo tagliato toglili e gli altri rinumerali da 1. Ah, e il nonno si chiama Ottorino con due t, io l'ho scritto sempre con una sola."
BUONO = S.sposta(NONNO, -42)["testo"]
SUOI = BUONO.replace("00:02:04,600", "00:02:04,300")
NOME = [("pc_file_cambia", {"azione": "cambia_testo", **G, "cerca": "Otorino", "testo": "Ottorino"})]
DOTTORE = [("pc_file_cambia", {"azione": "cambia_testo", **G, "cerca": "otorino", "testo": "ottorino"})]
SCRIVI = lambda t: [("pc_file_cambia", {"azione": "scrivi", **G, "testo": t, "sostituisci": True})]  # noqa: E731


def nonno(*mosse, testo=CHIEDE):
    pulita()
    (DOC / "Video nonno").mkdir(parents=True, exist_ok=True)
    f = DOC / "Video nonno/intervista nonno.srt"
    f.write_text(NONNO, encoding="utf-8")
    _r, volte = jack(testo, [("pc_file_leggi", {"azione": "leggi", **G})], *mosse, *["Fatto: tempi 42 secondi prima, e il nonno ha due t."] * 4)
    return f.read_text(encoding="utf-8").replace("\r\n", "\n").rstrip(), "\n".join(str(m.get("content")) for m in volte[-1] if m.get("role") == "tool")


GIUSTO = BUONO.replace("Otorino", "Ottorino").rstrip()
scritto, detto = nonno(SCRIVI(SUOI), SCRIVI("FILE PREPARATO"), NOME)
ver(scritto == GIUSTO and "NON SCRITTO ANCORA" in detto and "00:02:04,300" in detto, "un tempo sbagliato a mano si ferma", (scritto[-200:], detto[-500:]))
scritto, _d = nonno(SCRIVI(SUOI), SCRIVI(SUOI))
ver("00:02:04,300" in scritto, "se insiste, passa", scritto[-200:])
scritto, detto = nonno(SCRIVI(BUONO.replace("Otorino", "Ottorino")))
ver(scritto == GIUSTO and "NON SCRITTO" not in detto, "i tempi giusti e il nome corretto insieme: va bene", detto[-300:])
scritto, detto = nonno(SCRIVI("FILE PREPARATO"), NOME, DOTTORE)
ver(scritto == GIUSTO and "sembra un'altra parola" in detto and "troppi fischi" in detto.split("sembra un'altra parola")[0][-200:] and "NON CAMBIATO ANCORA" in detto, "«L'otorino mi disse» resta com'e'", detto[-700:])
scritto, _d = nonno(SCRIVI("FILE PREPARATO"), NOME, DOTTORE, DOTTORE)
ver("L'ottorino mi disse" in scritto, "se insiste, passa", scritto[-120:])
scritto, detto = nonno(SCRIVI("FILE PREPARATO"), NOME, DOTTORE, testo=CHIEDE.replace("Ottorino", "ottorino"))
ver("L'ottorino mi disse" in scritto and "sembra un'altra parola" not in detto, "chi detta tutto minuscolo: come prima", scritto[-120:])
ver(S.fermo({}, {"testo": SUOI}) == "" and S.fermo({"sottotitoli_pronti": S._tempi(BUONO)}, {"testo": "Ciao"}) == "" and S.fermo({"sottotitoli_pronti": S._tempi(BUONO)}, {"testo": "1\n00:09:00,000 --> 00:09:01,000\nAltro"}) == "", "altri testi non si fermano")
fine()
