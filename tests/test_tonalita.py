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
# ---- il revisore, 2/1/2027: una domanda, un no, una cosa gia' fatta e un pezzo solo non spostano niente
male = [q for q in ("Perché la canzone scende di un tono nel ponte?", "Ho già abbassato la canzone di un tono, ora stampala", "non abbassare la canzone di un tono, dimmi solo gli accordi", "abbassa di un tono la canzone ma lascia il ritornello com'è", "Il ritornello della canzone va alzato di un tono", "Come mai la canzone sale di un tono alla fine?",
                    "se abbasso la canzone di un tono che accordi vengono?", "Che accordi ci sono? La canzone originale è un tono sopra", "la canzone originale è un tono sotto a questa: quali note canto?", "La canzone è già un tono sotto, stampala", "Renzo ha alzato la canzone di un tono: dimmi se si canta", "Conviene abbassare la canzone di un tono?",
                    "Non voglio abbassare la canzone di un tono", "Nel ponte la canzone va alzata di un tono", "L'ho già portata in Sol, la canzone", "Perché la canzone passa in Sol?", "non portarla in Sol, la canzone", "Senza abbassare la canzone di un tono, come la canto?") if T.di_quanto(q, CANZONE) is not None]
ver(not male, "domande, negazioni, cose già fatte e pezzi soli: niente", male)
male = [(q, d) for q, quanto in (("Mi abbassi la canzone di un tono perché non ci arrivo?", -2), ("Nel ritornello non ci arrivo, abbassa la canzone di un tono", -2), ("La canzone va abbassata di un tono", -2), ("Puoi abbassare la canzone di un tono?", -2), ("Non cambiare le parole, abbassa la canzone di un tono", -2), ("Abbassa la canzone di un tono e lascia il resto com'è", -2),
                                 ("Ho scritto una canzone: abbassala di un tono", -2), ("vorrei la canzone un tono più bassa", -2), ("La canzone è bassa, alzala di un tono", 2), ("fammi la canzone un tono più alta", 2)) if (d := T.di_quanto(q, CANZONE)) is None or d[0] != quanto]
ver(not male, "e chi la chiede davvero la riceve", male)
# le righe di accordi scritte in altri modi: spostate, o dette
PRIMA = "Re  Sol\nciao mare\n"
male = []
for riga, attesa in (("Re4/7  Sol", "Do4/7  Fa"), ("Re-Sol-La", "Do-Fa-Sol"), ("Intro: Re-Sol-La-Re", "Intro: Do-Fa-Sol-Do"), ("Re/Sol/La", "Do/Fa/Sol"), ("(Re) (Sol)", "(Do) (Fa)"), ("Assolo: Re Sol (come strofa)", "Assolo: Do Fa (come strofa)"), ("ReMaj7 Sol", "DoMaj7 Fa"), ("Re/fa# Sol", "Do/mi  Fa"), ("Re-7/5b Sol", "Do-7/5b Fa"), ("Re(add9) Sol", "Do(add9) Fa"),
                     ("Re (stop) Sol", "Do (stop) Fa"), ("Strofa: Re-La/Do#-Si-  Sol", "Strofa: Do-Sol/Si-La-  Fa"), ("\tRe\t\tSol", "\tDo\t\tFa"), ("Re\tSol\tLa", "Do\tFa\tSol")):
    e = T.sposta(PRIMA + riga, (-2, 6))
    if e["testo"].split("\n")[2] != attesa or e["a_mano"]:
        male.append((riga, e["testo"].split("\n")[2], e["a_mano"]))
ver(not male, "accordi attaccati, fra parentesi, col basso minuscolo, coi TAB: tutti spostati", male)
male = [x for x in ("Re, Sol e poi La", "Finale: Re Sol La x2 sfumando", "Re... Sol", "D7/9 G", "1. Re Sol", "re  sol  la") if (e := T.sposta(PRIMA + x, (-2, 6)))["testo"].split("\n")[2] != x or e["a_mano"] != [x]]
ver(not male, "quello che non si legge resta com'era, e si dice", male)
male = [x for x in ("La la la", "LA LA LA", "Si vola, Mi dici", "Mi fa la sera", "La notte", "Sol levante", "Si si, no no", "La (notte)", "Re senza trono (Sol d'agosto)", "E A Roma", "Fa Do La cosa giusta", "Mi Fa male", "Si...", "La, la, la") if (e := T.sposta(PRIMA + x, (-2, 6)))["testo"].split("\n")[2] != x or e["a_mano"]]
ver(not male, "le parole cantate non si toccano e non si segnalano", male)
n = T.nota({}, CHIEDE, {"barche.txt": CANZONE + "\nRe, Sol e poi La\n"})
ver("Re, Sol e poi La" in n and "Dillo all'utente" in n, "la riga rimasta da fare a mano si dice", n[-600:])
male = [(x, t) for x, attesa in (("{key: D}", "{key: C}"), ("{key:D}", "{key:C}"), ("{Key: F#m}", "{Key: Em}"), ("{meta: key D}", "{meta: key C}"), ("Key: D", "Key: C"), ("{title: In D}", "{title: In D}"), ("{capo: 2}", "{capo: 2}")) if (t := T.sposta("[D]La sera [G]scende [A]\n" + x, (-2, 6))["testo"].split("\n")[1]) != attesa]
ver(not male, "la tonalità scritta in ChordPro", male)
# ---- il secondo revisore, 2/1/2027: «un tono sotto» raccontato non e' una richiesta
male = [q for q in ("Mi togli gli accordi dalla canzone? La versione un tono sotto l'ho già stampata", "Stampami la canzone, quella un tono sotto che abbiamo fatto ieri", "La cantante dice che la canzone un tono sotto viene meglio, tu che dici?", "Marco la canta un tono sopra, io tengo la mia. Mi metti la canzone in PDF?", "Ines la canzone la fa un tono sopra, a me va bene così: stampala",
                    "Renzo preferisce la canzone un tono sotto, io no: lasciala così", "La canzone abbassata di un tono l'ho buttata, stampami questa", "Ieri mi hai fatto la canzone un tono sotto, adesso scrivimi gli accordi di questa", "abbassa la canzone di un tono e poi alzala di mezzo") if T.nota({}, q, {"barche.txt": CANZONE})]
ver(not male, "la versione di prima, quella di un altro: niente", male)
male = [q for q in ("Mi prepari la canzone un tono sotto?", "La canzone un tono sotto per favore", "Gli accordi un tono sotto, grazie", "La stessa canzone un tono sotto in un file nuovo", "Ciao Jack, la canzone barche la vorrei un tono sotto", "la canzone va trasportata un tono sotto", "Dammi gli accordi un tono più bassi") if (T.di_quanto(q, CANZONE) or (0,))[0] != -2]
ver(not male, "chi la vuole un tono sotto la riceve", male)
male = [q for q, si in (("Abbassa la canzone di un tono. Evita di sovrascriverla", False), ("Ada e Ines hanno lavorato sullo stesso file. Abbassa la canzone di un tono", False), ("Abbassa la canzone di un tono, non sovrascrivere l'originale", False), ("Abbassa la canzone di un tono e salvala sullo stesso file", True)) if ("sostituisci" in T.nota({}, q, {"barche.txt": CANZONE})) is not si]
ver(not male, "sopra alla canzone di prima solo con un ordine chiaro", male)


def blocca(a, chiede="Abbassa la canzone di un tono"):
    """(la prima volta, la stessa chiamata ripetuta)"""
    s = {}
    T.nota(s, chiede, {"Documenti/barche.txt": CANZONE})
    return T.fermo(s, {"azione": "scrivi", **a}), T.fermo(s, {"azione": "scrivi", **a})


IN_PIU = "\nRITORNELLO\nRe-            Sol7          Do   Do7\nRe senza trono, io, ma son contento\n"
male = [a for a in ({"file": ["Documenti/barche originale.txt"], "testo": CANZONE}, {"file": "Documenti/barche copia.txt", "testo": CANZONE}, {"file": "Documenti/barche un tono sotto.txt", "testo": GIU + IN_PIU}, {"testo": "Accordi da sapere\nDo  Sol  La-  Fa  Do/Mi  Re-7  Sol7  Sol4"}, {"file": "Documenti/altra.txt", "testo": "La-  Re-\nciao\nMi7  La-"}, {"file": "Documenti/barche un tono sotto.txt", "testo": GIU})
        if blocca(a)[0]]
ver(not male, "la copia dell'originale, il ritornello in più e il foglietto degli accordi passano", male)
male = [(a["file"], uno[:200], due[:60]) for a in ({"file": "Documenti/barche un tono sotto.txt", "testo": CANZONE}, {"file": ["Documenti/barche bassa.txt"], "testo": CANZONE}, {"file": "Documenti/barche in Do.txt", "testo": CANZONE}, {"file": "Documenti/barche2.txt", "testo": CANZONE.replace("Tonalità: Re", "Tonalità: Do")}, {"file": "Documenti/barche abbassata.txt", "testo": CANZONE + IN_PIU})
        for uno, due in [blocca(a)] if "ripeti la chiamata com'era" not in uno or due]
ver(not male, "chi dice di essere quella spostata e ha gli accordi vecchi si ferma, una volta sola", male)
# ---- dette in un altro modo (2/1/2027)
for q_, si_ in (('mi trasporti gli accordi di tre semitoni in su?', 1), ('portami gli accordi un tono sotto', 1), ('la canto troppo alta: me la fai due toni più bassa?', 1), ('che accordi ha questa canzone?', 0), ('cambia il tono della mail', 0)):
    ver(bool(T.di_quanto(q_, "Do Sol Lam Fa\nciao mare")) is bool(si_), f"{'parte' if si_ else 'non e per lui'}: {q_}")
fine()
