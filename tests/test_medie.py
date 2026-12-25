"""«La media della pressione di dicembre, e quante volte la massima è andata sopra 140» (25/12/2026): con un'AI vera 135 invece di 134, e 7 volte invece di 3. Medie, valori più alti e «quante volte» li fa il codice."""
import datetime
import io
import os
import pathlib
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_PC_DATI=tempfile.mkdtemp())
from app import fine_lavoro, medie as M  # noqa: E402

esiti, OGGI = [], datetime.date(2026, 12, 25)


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:1400]}"))


def conti(testo, chiesto, nome="tabella.docx", dati=b"", oggi=OGGI):
    return M.nota(testo, dati, nome, chiesto, oggi)


PRESSIONE = "Pressione - Mario Danieli\nLa misuro la mattina, prima di colazione.\nGiorno | Massima | Minima | Note\n" + "\n".join(
    f"{g} | {a} | {b} | {n or '(vuota)'}" for g, a, b, n in (
        ("26/11", 131, 80, ""), ("27/11", 128, 79, ""), ("28/11", 149, 90, ""), ("29/11", 133, 81, ""), ("30/11", 146, 88, "dormito male"), ("1/12", 132, 80, ""), ("2/12", 129, 79, ""), ("4/12", 142, 86, ""),
        ("5/12", 136, 83, ""), ("7/12", 131, 81, ""), ("8/12", 127, 78, ""), ("9/12", 140, 85, ""), ("11/12", 162, 95, "non vale, avevo appena fatto le scale"), ("11/12", 138, 84, "rifatta dopo mezz'ora: vale questa"),
        ("12/12", 130, 80, ""), ("14/12", 145, 88, ""), ("15/12", 133, 82, ""), ("17/12", 128, 79, ""), ("18/12", 151, 90, "mal di testa"), ("20/12", 126, 77, ""), ("22/12", 129, 80, ""), ("23/12", 127, 80, "")))
MEDICO = "Il medico vuole sapere la media della mia pressione di dicembre, la massima e la minima. Io me la segno quasi tutte le mattine nel file pressione.docx, nei Documenti. E dimmi anche quante volte la massima è andata sopra 140."

# ---- il lavoro visto con un'AI vera
n, s = conti(PRESSIONE, MEDICO)
ver("«Massima»: media 134;" in n and "«Minima»: media 82;" in n and "«Massima» sopra 140: 3 volte: 142 (4/12), 145 (14/12), 151 (18/12)" in n and "Dicembre (16 righe)" in n, "la pressione di dicembre: medie e quante volte sopra 140", n)
ver("Riga non contata" in n and "avevo appena fatto le scale" in n and "162 (" not in n, "la misura che «non vale» resta fuori, e si dice", n)
ver([(round(v, 2), t) for _n, v, t in s] == [(134.0, "134"), (82.0, "82"), (3.0, "3")], "quello che la risposta deve dire", s)

# ---- il periodo
for detto, righe, media in (("di novembre", 5, "137,4"), ("della settimana scorsa", 5, "136,6"), ("degli ultimi 7 giorni", 4, "133,25"), ("dal 10 al 20 dicembre", 7, "135,86"), ("dal 15 dicembre", 6, "132,33"), ("dal 15/12 al 20/12", 4, "134,5"),
                            ("di questo mese", 16, "134"), ("del mese scorso", 5, "137,4"), ("di novembre e dicembre", 21, "134,81"), ("da novembre a dicembre", 21, "134,81"), ("fino al 5 dicembre", 9, "136,22"), ("di quest'anno", 21, "134,81"), ("", 21, "134,81")):
    n, s = conti(PRESSIONE, f"Qual è la media della massima {detto} nel file pressione.docx?")
    ver(f"({righe} righe)" in n and f"«Massima»: media {media};" in n and "«Minima»" not in n and len(s) == 1, f"media della massima {detto or 'e basta'}: {media} su {righe} righe", n)
n, s = conti(PRESSIONE, "Qual è la media della massima nelle prime due settimane di dicembre?")
ver("Tutte le righe" in n and "Dicembre (16 righe)" in n and "va scelto tra quelli" in n and not s, "«le prime due settimane» non le indovina: dà i mesi e non insiste", n)
n, s = conti(PRESSIONE, "Che media ha la massima di agosto?")
ver("non c'e' nessuna riga di quel periodo" in n and not s, "un mese che nella tabella non c'è", n)
n, s = conti(PRESSIONE, "Il 28 dicembre vado dal medico: mi dici la media della massima?")
ver("Tutte le righe (21 righe)" in n and "media 134,81" in n, "il giorno della visita non è il periodo dei conti", n)
ANNI = "Data;Temperatura\n01/12/2024;3\n02/12/2024;5\n01/12/2025;10\n02/12/2025;12\n03/12/2025;14\n01/11/2025;20\n"
n, s = conti(ANNI, "temperatura media di dicembre?", "meteo.csv")
ver("dicembre 2025 (3 righe)" in n.lower() and "media 12;" in n, "«a dicembre», con due anni nel file: l'ultimo che c'è stato", n)
n, s = conti(ANNI, "temperatura media di dicembre 2024?", "meteo.csv")
ver("dicembre 2024 (2 righe)" in n.lower() and "media 4;" in n, "e l'anno, se lo dice", n)
n, s = conti(ANNI, "qual è la temperatura media del 2025?", "meteo.csv")
ver("2025 (4 righe)" in n and "media 14;" in n, "un anno intero", n)

# ---- le soglie
PASSI = "Giorno | Passi | Km\n1/12 | 8.500 | 6,1\n2/12 | 4.200 | 3,0\n3/12 | 10.000 | 7,4\n4/12 | 8.000 | 5,8\n5/12 | 12.300 | 9,1"
for chiesto, quante in (("Quanti giorni ho fatto più di 8000 passi?", "«Passi» sopra 8000: 3 volte"), ("Quanti giorni ho fatto più di ottomila passi?", "«Passi» sopra 8000: 3 volte"), ("In quanti giorni ho fatto almeno 8.000 passi?", "«Passi» da 8000 in su: 4 volte"),
                        ("quante volte sono stato sotto i 5000 passi", "«Passi» sotto 5000: 1 volta"), ("quanti giorni non più di 8000 passi?", "«Passi» da 8000 in giu': 2 volte"), ("quante volte 8000 passi o più?", "«Passi» da 8000 in su: 4 volte"),
                        ("Quante volte i km sono stati sopra 7?", "«Km» sopra 7: 2 volte"), ("How many days did I walk more than 8000 passi?", "«Passi» sopra 8000: 3 volte"), ("quante volte ho superato i 10.000 passi?", "«Passi» sopra 10000: 1 volta"),
                        ("An wie vielen Tagen waren es mehr als 8000 Passi?", "«Passi» sopra 8000: 3 volte"), ("Combien de jours plus de 8000 passi ?", "«Passi» sopra 8000: 3 volte"), ("¿Cuántos días más de 8000 passi?", "«Passi» sopra 8000: 3 volte")):
    n, s = conti(PASSI, chiesto)
    ver(quante in n and "«Km» sopra 8000" not in n, f"{chiesto}", n)
n, s = conti(PASSI, "Quante volte sono andato sopra 7?")
ver("«Passi» sopra 7: 5 volte" in n and "«Km» sopra 7: 2 volte" in n and not s, "non dice di quale colonna: tutt'e due, e non insiste su una", (n, s))
ver(M._soglie("ho provato più di 3 volte, oltre il 15 dicembre, dopo le 18:30") == [], "«più di 3 volte» e «oltre il 15 dicembre» non sono misure", M._soglie("ho provato più di 3 volte, oltre il 15 dicembre, dopo le 18:30"))

# ---- voci, persone, materie
VOTI = "Materia | Voto | Data\nMatematica | 7 | 3/10\nItaliano | 6,5 | 9/10\nMatematica | 8 | 21/10\nStoria | 9 | 4/11\nMatematica | 5,5 | 18/11\nItaliano | 7,5 | 2/12"
n, s = conti(VOTI, "Che media ho in matematica?")
ver("Solo «Matematica» (3 righe)" in n and "«Voto»: media 6,83;" in n and s and s[0][2] == "6,83", "la media di matematica, e non di tutto", n)
n, s = conti(VOTI, "Dimmi la media dei voti in ogni materia")
ver("Solo «Matematica» (3 righe)" in n and "Solo «Italiano» (2 righe)" in n and "media 7;" in n and "Solo «Storia» (1 riga)" in n and not s, "in ogni materia", n)
CLASSE = "Alunno | Compito 1 | Compito 2 | Orale\nRossi | 7 | 8 | 7\nBianchi | 5 | 6 | 6,5\nVerdi | 9 | 9 | 10"
n, s = conti(CLASSE, "Che media ha Rossi?")
ver("Riga «Rossi»: Compito 1 7, Compito 2 8, Orale 7; la media di questi 3 e' 7,33" in n and s == [("la media di «Rossi»", 22 / 3, "7,33")], "i compiti uno accanto all'altro: la media di una riga", (n, s))
SPESE = "Data | Voce | Euro\n03/10/2026 | Spesa | 64,20\n28/10/2026 | Farmacia | 18,90\n02/11/2026 | Spesa | 71,35\n02/11/2026 | Benzina | 45,00\n09/11/2026 | Spesa | 38,50"
n, s = conti(SPESE, "Quanto spendo in media al mese?")
ver("in media al mese 118,98 (237,95 in tutto, diviso 2 mesi segnati)" in n, "in media al mese", n)
n, s = conti(SPESE, "Quanto spendo in media al giorno, a novembre?")
ver("in media al giorno 77,43 (154,85 in tutto, diviso 2 giorni segnati)" in n, "in media al giorno: due spese lo stesso giorno sono un giorno solo", n)
n, s = conti(SPESE, "Quanto spendo in media alla settimana?")
ver(not s and "media " not in n.replace("in media", ""), "«alla settimana» non lo indovina", (n, s))
n, s = conti(SPESE, "Qual è stata la spesa più alta?")
ver("il valore piu' alto 71,35 (2/11)" in n, "la più alta, col giorno", n)

# ---- com'e' scritta la tabella
n, s = conti("Pressione di nonno\n1/12 132/80\n2/12 129/79 stanco\n4/12: 142/86\n5/12 - 136/83", "che media ha la pressione di dicembre? e quante volte la massima è sopra 135?", "pressione.txt")
ver("«Massima»: media 134,75;" in n and "«Minima»: media 82;" in n and "«Massima» sopra 135: 2 volte" in n, "scritta a mano, «132/80»", n)
n, s = conti("Peso\nlun 1/12 82,4 kg\nmar 2/12 82,1 kg\nmer 3/12 81,9 kg\n", "il mio peso medio di dicembre?", "peso.txt")
ver("media 82,13;" in n and "il piu' basso 81,9 (3/12)" in n, "col giorno della settimana davanti, e i kg dietro", n)
n, s = conti("Giorno Massima Minima\n1/12 132 80\n2/12 129 79\n4/12 142 86", "media della minima di dicembre", "pressione.pdf")
ver("«Minima»: media 81,67;" in n and "«Massima»" not in n, "un PDF, dove le colonne le separa uno spazio", n)
ver(conti("Diario\n1/12 oggi piove e ho letto\n2/12 132 pagine\n3/12 niente\n4/12 12", "quante pagine in media?", "diario.txt") == ("", []), "un diario non è una tabella")
n, s = conti("Giorno | Pressione\n1/12 | 132/80\n2/12 | 129/79\n4/12 | 142/86", "la pressione media di dicembre?")
ver("«massima»: media 134,33;" in n and "«minima»: media 81,67;" in n, "massima e minima nella stessa casella", n)
n, s = conti("Giorno | Temperatura\n1/12 | 12,5 °C\n2/12 | 13 °C\n3/12 | 9,5 °C", "temperatura media di dicembre e la più bassa")
ver("media 11,67°C;" in n and "il piu' basso 9,5°C (3/12)" in n, "coi gradi nella casella", n)
n, s = conti("Giorno | Glicemia\n" + "\n".join(f"{g}/12 | {v}" for g, v in enumerate((101, 99, "circa 110", 103, 97, 105, 100, 98, 102, 104, 96), 1)), "glicemia media di dicembre?")
ver("media 100,5;" in n and "«circa 110» in «Glicemia»" in n, "una casella che non è un numero: non si conta, e si dice", n)
ver(conti("Giorno | Glicemia\n1/12 | circa 100\n2/12 | alta\n3/12 | 97\n4/12 | 101", "glicemia media?") == ("", []), "se sono troppe, niente conti a metà")
n, s = conti("Letture 2026\nGiorno | Ore di sole\nNOVEMBRE\n1 | 5\n2 | 7\nDICEMBRE\n1 | 3\n2 | 4\n3 | 2", "quante ore di sole in media a dicembre?")
ver("Dicembre (3 righe)" in n and "media 3;" in n, "il mese scritto in una riga di mezzo", n)
n, s = conti("Data | Ora | Glicemia\n1/12 | mattina | 100\n(vuota) | sera | 120\n2/12 | mattina | 98\n(vuota) | sera | 126\n28/11 | mattina | 300", "glicemia media di dicembre?")
ver("Dicembre (4 righe)" in n and "media 111;" in n, "la data scritta una volta per tutto il giorno", n)
n, s = conti("Giorno | Ore dormite\n1/12 | 7:30\n2/12 | 6:15\n3/12 | 8:00", "quanto dormo in media?")
ver("media 7:15;" in n, "le ore scritte 7:30", n)
n, s = conti("Nome | Età | Telefono\nAnna | 34 | 3331234567\nLuca | 41 | 3471234567\nPia | 28 | 3281234567", "età media degli iscritti, e chi è il più vecchio?")
ver("«Età»: media 34,33; il valore piu' alto 41 (Luca)" in n and "Telefono" not in n, "l'età media, col nome di chi è; i telefoni no", n)
n, s = conti("Giorno | Massima\n1/12 | 132\n2/12 | 129\n3/12 | 141\nMedia | 134\nTotale | 402", "la media della massima?")
ver("Tutte le righe (3 righe)" in n and "media 134;" in n, "le righe «Media» e «Totale» non sono misure", n)

import openpyxl  # noqa: E402
w = openpyxl.Workbook()
f = w.active
f.title = "Temperature"
f.append(["Giorno", "Gradi"])
for g, v in ((datetime.date(2026, 11, 30), 9), (datetime.date(2026, 12, 1), 6.5), (datetime.datetime(2026, 12, 2, 8, 0), 7.5), (datetime.date(2026, 12, 3), 4)):
    f.append([g, v])
b = io.BytesIO()
w.save(b)
n, s = conti("", "temperatura media in gradi a dicembre?", "meteo.xlsx", b.getvalue())
ver("[Temperature] Dicembre 2026 (3 righe)" in n and "«Gradi»: media 6;" in n and "il piu' basso 4 (3/12)" in n, "un foglio Excel con le date vere", n)

# ---- quando non c'entra
for chiesto in ("Leggimi il file della pressione", "Aggiungi la riga di oggi: 131 e 80", "Mio figlio va alla scuola media: apri il file", "Quanti file ci sono nella cartella?", "Metti in ordine le righe", "Quanto ho speso?"):
    ver(conti(PRESSIONE, chiesto) == ("", []), f"«{chiesto}»: niente medie", conti(PRESSIONE, chiesto))
ver(conti("Caro diario,\noggi piove.\nIn media piove sempre.\n", "quanto piove in media?") == ("", []) and M.nota("", b"rotto", "x.xlsx", "media?", OGGI) == ("", []), "senza tabella, o con un file rotto, niente")

# ---- la risposta
stato = {}
n, s = conti(PRESSIONE, MEDICO)
M.segna(stato, MEDICO, s)
ver("«Massima» = 134" in M.a_mente(stato, MEDICO, "Massima: 135, minima: 81. Sopra 140 per 7 giorni.") and "«Massima» e' sopra 140 = 3" in M.a_mente(stato, MEDICO, "Massima: 135, minima: 81. Sopra 140 per 7 giorni."), "la risposta vista con l'AI vera: rimandata coi numeri giusti")
for giusta in ("La media di dicembre è 134 su 82. Sopra 140 ci sei andato 3 volte: il 4, il 14 e il 18.", "Massima 134,0 e minima 82,0; tre volte oltre 140.", "A dicembre: massima 134 mmHg, minima 82 mmHg. È andata sopra 140 tre volte (142, 145 e 151). Non ho contato la misura dell'11."):
    ver(M.a_mente(stato, MEDICO, giusta) == "", f"risposta giusta: «{giusta[:46]}…»", M.a_mente(stato, MEDICO, giusta))
ver(M.a_mente(stato, "Che ore sono?", "Le 10.") == "" and M.a_mente({}, MEDICO, "135") == "", "vale solo per la richiesta di cui sono i conti")
ver(M.verita(stato, MEDICO, "Massima 135, minima 81, sopra 140 sette volte.").startswith("Ho ricontrollato i conti riga per riga: la media di «Massima» = 134"), "se insiste, i numeri giusti li scrive il codice", M.verita(stato, MEDICO, "135 e 81"))
ZERO = conti(PRESSIONE, "Quante volte la massima di dicembre è andata sopra 160?")
M.segna(z := {}, "z", ZERO[1])
ver("0 volte" in ZERO[0] and M.a_mente(z, "z", "Mai: la più alta è stata 151.") == "" and M.a_mente(z, "z", "Una volta, l'11 dicembre.") != "", "zero volte si dice anche «mai»", (ZERO, M.a_mente(z, "z", "Mai: la più alta è stata 151.")))

inizio = time.perf_counter()
lunga = "Giorno | Massima | Minima | Note\n" + "\n".join(f"{i % 28 + 1}/{i % 12 + 1}/20{i % 26:02d} | {120 + i % 40} | {70 + i % 25} | nota {i}" for i in range(19_000))
n, s = conti(lunga, MEDICO)
ver("Dicembre 2025" in n and time.perf_counter() - inizio < 6, f"diciannovemila righe in {time.perf_counter() - inizio:.1f} s", n[:300])

print(f"\n{sum(esiti)} su {len(esiti)}")
sys.exit(0 if all(esiti) else 1)
