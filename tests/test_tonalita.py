"""«Me la abbassi di un tono?»: gli accordi sopra alle parole (app/tonalita.py), 2/1/2027. Canzoni inventate."""
import time

from casa_finta import DOC, fine, jack, pulita, ver

from app import tonalita as T

CANZONE = """BARCHE A GENNAIO
Tonalità: Re maggiore

Intro: Re  La/Do#  Si-  Sol

Re                      La/Do#
La sera scende e il lago si colora
Mi-             Sol     La4  La7
E chi mi vuole bene, lo so, mi aspetta

RITORNELLO
Mi-            La7           Re   Re7
Re senza trono, io, ma son contento
La la la, la la la

PONTE
Sib             Fa
Se un giorno non ci fossero più luci

Finale: La  Si7  Mi
"""
GIU = """BARCHE A GENNAIO
Tonalità: Do maggiore

Intro: Do  Sol/Si  La-  Fa

Do                      Sol/Si
La sera scende e il lago si colora
Re-             Fa      Sol4 Sol7
E chi mi vuole bene, lo so, mi aspetta

RITORNELLO
Re-            Sol7          Do   Do7
Re senza trono, io, ma son contento
La la la, la la la

PONTE
Lab             Mib
Se un giorno non ci fossero più luci

Finale: Sol  La7  Re
"""
CHIEDE = "La canzone è troppo alta per la mia voce, me la abbassi di un tono? Fammi un altro file lì accanto."
di = T.di_quanto(CHIEDE, CANZONE)
c_ = T.sposta(CANZONE, di)
ver(di == (-2, 6) and c_["testo"] == GIU and c_["tonalita"] == ("Re", "Do"), "un tono sotto, riga per riga", c_["testo"])
ver(T.sposta(GIU, T.di_quanto("alza la canzone di un tono", GIU))["testo"] == CANZONE.replace("La4  La7\nE", "La4  La7\nE"), "e un tono sopra torna com'era", T.sposta(GIU, (2, 1))["testo"])
for q, semi in (("abbassami la canzone di mezzo tono", -1), ("alzala di un tono e mezzo, gli accordi", 3), ("la canzone due toni sotto", -4), ("portami giù gli accordi di 3 semitoni", -3), ("trasporta la canzone in Sol maggiore", 5), ("la canzone è troppo alta, portala in Sol", -7), ("transpose the song down a whole step", -2),
                ("lower the chords by two semitones", -2), ("la canzone mi sta alta: me la cali di un tono?", -2), ("trasporta gli accordi in do", -2), ("la canzone un semitono più alta", 1), ("voglio cantare la canzone un tono più sotto", -2)):
    ver((T.di_quanto(q, CANZONE) or (None,))[0] == semi, f"{semi}: «{q}»", T.di_quanto(q, CANZONE))
for q in ("abbassa di un tono solo il ritornello della canzone", "che accordi ha questa canzone?", "abbassa la voce di un tono", "la canzone dal ponte in poi un tono sopra", "a che tasto metto il capotasto per abbassare la canzone di un tono?", "traducimi la canzone in inglese",
          "metti la canzone in Documenti", "alza la canzone di un tono e poi abbassa di due toni la strofa", "scrivi la canzone in la casa", "riscrivi la canzone in si vola"):
    ver(T.di_quanto(q, CANZONE) is None or "voce" in q, f"decide l'AI: «{q}»", T.di_quanto(q, CANZONE))
ver(T.di_quanto(CHIEDE, "Cara Ines, la sera scende.\nRe senza trono, io.\nLa la la") is None, "una lettera non è una canzone con gli accordi")
ING = "Key: G\n\nG        D/F#    Em  C\nWalking by the river\nAm7      Cadd9   Dsus4 (x2)\nA boat is going home\n| G | D | Em | C |"
e = T.sposta(ING, T.di_quanto("raise the song a whole step", ING))["testo"]
ver("Key: A\n\nA        E/G#    F#m D\nWalking" in e and "Bm7      Dadd9   Esus4 (x2)\nA boat is going home\n| A | E | F#m | D |" in e, "note inglesi, barre e ripetizioni", e)
PRO = "{title: Barche}\n[G]La sera [D/F#]scende [Em7]piano [C]\n[Ritornello]\n[G]Resta qui"
e = T.sposta(PRO, T.di_quanto("la canzone mezzo tono sotto", PRO))["testo"]
ver(e == "{title: Barche}\n[F#]La sera [C#/E#]scende [D#m7]piano [B]\n[Ritornello]\n[F#]Resta qui" or e == "{title: Barche}\n[F#]La sera [C#/F]scende [D#m7]piano [B]\n[Ritornello]\n[F#]Resta qui", "gli accordi fra parentesi quadre, dentro alle parole", e)
STRETTA = "Re La- Re\nTre sere\nFa Sib Fa\nun mare"
e = T.sposta(STRETTA, T.di_quanto("alza la canzone di mezzo tono", STRETTA))["testo"]
ver("Mib Sib- Mib\nTre sere" in e and "Solb Si Solb" in e or "Fa# Si Fa#" in e, "gli accordi più lunghi non si attaccano", e)
MIN = "La-     Re-     Mi7\nPiove sul molo vecchio\nLa-     Mi7     La-\ne nessuno lo sa"
e = T.sposta(MIN, T.di_quanto("abbassa la canzone di mezzo tono", MIN))
ver(e["testo"].startswith("Sol#-   Do#-    Re#7\n") and e["tonalita"] == ("La minore", "Sol# minore"), "una tonalità minore", e)
TAB = CANZONE + "\ne|---0---2---3---|\nRe: xx0232\n"
e = T.sposta(TAB, (-2, 6))
ver(len(e["a_mano"]) == 2 and "e|---0---2---3---|" in e["testo"] and "Re: xx0232" in e["testo"], "tablature e diteggiature restano, e lo dice", e["a_mano"])
TRANELLI = "Re            Sol\nDo retta al cuore\nRe   Mi-   La7\nSi vola, Mi dici\nLa La La\nSi\nRe  Sol"
e = T.sposta(TRANELLI, (-2, 6))["testo"]
ver("Do retta al cuore\n" in e and "Si vola, Mi dici\nLa La La\n" in e, "le parole che sembrano note restano", e)
ver(T.sposta(CANZONE.replace("\n", "\r\n"), di)["testo"] == GIU, "gli a capo di Windows")
# ---- dentro a Jack
pulita()
DOC.mkdir(parents=True, exist_ok=True)
(DOC / "barche.txt").write_bytes(CANZONE.replace("\n", "\r\n").encode("utf-8"))
MALE = GIU.replace("Sol/Si", "Sol/Do").replace("Re-", "Fa-")
r, volte = jack("barche è una canzone mia, sta nei Documenti. " + CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/barche.txt"]}), ("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/barche bassa.txt"], "testo": MALE})],
                [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/barche bassa.txt"], "testo": "FILE PREPARATO"})], "Ecco la canzone un tono sotto: «barche bassa.txt», nei Documenti.")
fatto = (DOC / "barche bassa.txt")
ver("SPOSTATA da Jack con un programma" in str(volte) and "«Sol/Do» invece di «Sol/Si»" in str(volte), "glielo dà pronto, e se lo riscrive sbagliato lo ferma", str(volte)[-1500:])
ver(fatto.exists() and fatto.read_bytes().decode("utf-8-sig").replace("\r\n", "\n").strip() == GIU.strip() and "Re  La/Do#" in (DOC / "barche.txt").read_text("utf-8"), "il file nuovo è giusto, e quello vecchio resta", fatto.exists() and fatto.read_text("utf-8"))
t0 = time.time()
for pezzo in ("Re ", "La- ", "[Re]", "| ", "x2 ", "(", "Re(9,", "Mi: ", "  ", "a", "Re#b9"):
    T.nota({}, CHIEDE + pezzo * 2000, {"a.txt": ("Re  Sol\nciao\n" + pezzo * 100 + "\n") * 300 + pezzo * 50_000})
ver(time.time() - t0 < 12, "testi enormi", time.time() - t0)
fine()
