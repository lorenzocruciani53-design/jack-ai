"""I numeri sbagliati trovati da chi ha riletto medie, somme e battute (26/12/2026): ogni esempio col numero giusto, calcolato a mano, o il silenzio. Quello sbagliato di prima non deve tornare."""
import datetime
import io
import os
import pathlib
import re
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_PC_DATI=tempfile.mkdtemp())
from app import chi_parla, medie as M, somme  # noqa: E402

esiti, OGGI = [], datetime.date(2026, 12, 25)
VERA_NOTA = M.nota
M.nota = lambda testo, dati, nome, chiesto, oggi=None: VERA_NOTA(testo, dati, nome, chiesto, oggi or OGGI)   # «gli ultimi tre mesi» contano da oggi


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:1100]}"))


def tab(titolo, colonne, *righe):
    return f"{titolo}\n{colonne}\n" + "\n".join(" | ".join(map(str, r)) for r in righe)


def ha(testo, numero):
    return re.search(rf"(?<![\d.,:/]){re.escape(numero)}(?![\d/:]|[.,]\d)", testo) is not None


def dice(punto, testo, domanda, giusti, mai=(), impone=True, nome="tabella.docx", dati=b""):
    """Il numero giusto c'e', quello sbagliato no, e quello che la risposta deve dire e' fra i giusti. impone=False: si mostra e basta."""
    n, s = M.tutti(testo, dati, nome, domanda)
    bene = all(ha(n, g) for g in giusti) and not any(ha(n, x) for x in mai) and all(t.rstrip("%") in [g.rstrip("%") for g in giusti] for _c, _v, t in s) and bool(s) == impone
    ver(bene, f"{punto}. «{domanda[:88]}» = {', '.join(giusti)}", (n, s))


def tace(punto, testo, domanda, nome="tabella.docx", dati=b""):
    n, s = M.tutti(testo, dati, nome, domanda)
    ver(not n and not s, f"{punto}. «{domanda[:88]}»: zitto", (n, s))


# ---- 11. «ogni giorno», «giornaliera», «al mese»: di una misura si fa la media, non la somma divisa per i giorni
DUE_AL_GIORNO = tab("Pressione", "Data | Ora | Massima | Minima", ("20/12", "8:00", 130, 80), ("20/12", "20:00", 140, 86), ("21/12", "8:00", 128, 78), ("21/12", "20:00", 138, 84))
dice(11, DUE_AL_GIORNO, "Misuro la pressione ogni giorno, mattina e sera: che media ho?", ["134", "82"], ["268", "164", "28:00"])
dice(11, tab("Temperature", "Data | Ora | Temperatura", ("20/12", "7:00", 4), ("20/12", "14:00", 11), ("20/12", "20:00", "7,5"), ("21/12", "7:00", 6), ("21/12", "14:00", 9), ("21/12", "20:00", "7,5")), "temperatura media giornaliera", ["7,5"], ["22,5"])
dice(11, tab("Peso", "Data | Peso (kg)", ("3/11", "72,1"), ("17/11", "71,8"), ("1/12", "72,0"), ("15/12", "71,9")), "peso medio al mese", ["71,95"], ["143,9"])
dice(11, tab("Passi", "Data | Passi", ("20/12", 4000), ("20/12", 3000), ("21/12", 8000)), "Quanti passi faccio in media al giorno?", ["7.500"], ["5.000"])   # una quantita' invece si somma

# ---- 12 e 13. i mesi e i periodi
MESI = tab("Bollette", "Data | Importo", ("15/8/2026", 100), ("15/9/2026", 120), ("15/10/2026", 40), ("15/11/2026", 200), ("15/12/2026", 180))
for detto, media in (("da ottobre in poi", "140"), ("da settembre a oggi", "135"), ("prima di novembre", "86,67"), ("fino a novembre", "115"), ("escluso agosto", "135"), ("di novembre e dicembre", "190")):
    dice(12, MESI, f"Qual è l'importo medio {detto}?", [media])
dice(13, MESI, "Qual è l'importo medio degli ultimi tre mesi?", ["140"], ["128"])
dice(13, MESI, "Qual è l'importo medio degli ultimi 3 mesi?", ["140"], ["128"])
for detto in ("in autunno", "dell'ultimo trimestre", "nei mesi freddi", "nei giorni feriali"):
    tace(13, MESI, f"Qual è l'importo medio {detto}?")
TUTTI_I_GIORNI = tab("Peso", "Data | Peso", *((f"{g}/12/2026", 70 + g % 5) for g in range(5, 25)))
dice(13, TUTTI_I_GIORNI, "la media del peso negli ultimi 7 giorni", ["72,43"])
ver(abs(sum(70 + g % 5 for g in range(18, 25)) / 7 - 507 / 7) < 1e-5 and "dal 18/12 al 24/12" in M.tutti(TUTTI_I_GIORNI, b"", "", "la media del peso negli ultimi 7 giorni")[0], "13. sette giorni sono sette righe, e si dice quali")

# ---- 14. la voce che si chiama come la domanda
SPESE = tab("Uscite di dicembre", "Voce | Importo", ("Affitto", 650), ("Spesa", 320), ("Luce", 70), ("Palestra", 40))
dice(14, SPESE, "Quanto è la spesa media?", ["270"])
dice(14, SPESE, "Qual è l'importo medio?", ["270"])

# ---- 15, 16, 17. «6-», chi si chiama Massimo o Total, le righe che non valgono
n, s = M.tutti(tab("Voti di storia", "Data | Voto", ("3/10", 7), ("17/10", "6-"), ("7/11", 8), ("21/11", 7), ("5/12", 6)), b"", "voti.docx", "Che media ho?")
ver(ha(n, "6,75") and not ha(n, "4,4") and "6-" in n and not s, "15. «6-» vale 5,75, si dice, e non si insiste", (n, s))
dice(16, tab("Verifica", "Alunno | Voto", ("Pia Serra", 6), ("Massimo Verdolini", 9), ("Ivo Bruni", 6), ("Leo Costa", 7)), "la media dei voti", ["7"], ["6,33"])
dice(16, tab("Prezzi del gasolio", "Distributore | Prezzo", ("Total Erg", "1,90"), ("Q8", "1,80"), ("Eni", "1,85"), ("Somma Vesuviana", "1,70")), "il prezzo medio", ["1,81"], ["1,83"])
dice(16, tab("Spese", "Voce | Importo", ("Luce", 60), ("Gas", 80), ("Totale", 140)), "l'importo medio", ["70"], ["93,33"])
dice(17, tab("Pedalate", "Data | Minuti | Note", ("3/12", 100, "(vuota)"), ("5/12", 140, "(vuota)"), ("8/12", 85, "ho sbagliato strada"), ("10/12", 180, "(vuota)")), "Quanti minuti in media?", ["126,25"], ["140"])
dice(17, tab("Pressione", "Data | Massima | Note", ("3/12", 132, "(vuota)"), ("4/12", 170, "(vuota)"), ("4/12", 132, "rifatta, quella di prima non vale"), ("5/12", 132, "(vuota)")), "la media della massima", ["132"], ["144,67", "141,5"])

# ---- 18. le soglie: doppie, a mezzo, al contrario
SEI = tab("Pressione", "Data | Massima | Minima", ("1/12", 132, 80), ("2/12", 141, 88), ("3/12", 128, 92), ("4/12", 150, 95), ("5/12", 138, 84), ("6/12", 165, 97), ("7/12", "(vuota)", "(vuota)"))
dice(18, SEI, "Quante volte la massima è stata sopra 140 e sotto 160?", ["2"])
dice(18, SEI, "Quante volte la massima è stata tra 130 e 145?", ["3"])
n, s = M.tutti(SEI, b"", "", "Quante volte la massima è stata sopra 140?")
ver([t for _n, _v, t in s] == ["3"] and "Le altre 3 no" in n, "18. «le altre 3 no»: il giorno senza misura non e' fra quelli", (n, s))
tace(18, SEI, "Quante volte la massima è stata sopra 140 o la minima sopra 90?")
n, s = M.tutti(SEI, b"", "", "Quante volte è stata sopra 140/90?")
ver(not s and "«Massima» sopra 140: 3 volte" in n and "«Minima» sopra 90: 3 volte" in n, "18. «sopra 140/90» si puo' intendere in piu' modi: tutti i numeri, e nessuno imposto", (n, s))
dice(18, tab("Febbre", "Ora | Temperatura", ("8:00", "37,2"), ("12:00", "37,4"), ("16:00", "37,6"), ("20:00", "38,1")), "Quante volte ha avuto più di 37 e mezzo?", ["2"])
PASSI = tab("Passi", "Data | Passi", ("1/12", 8500), ("2/12", 6000), ("3/12", 7900), ("4/12", 9100), ("5/12", 8000), ("6/12", 3000))
dice(18, PASSI, "Quanti giorni non ho superato gli 8000 passi?", ["4"])
dice(18, PASSI, "Quanti giorni ho superato gli 8000 passi?", ["2"])

# ---- 19. una persona sola, anche detta col solo cognome
CLASSE = tab("Voti", "Alunno | Matematica | Italiano", ("Verdolini Leo", 6, 7), ("Serra Pia", 8, 8), ("Bruni Ivo", 7, 7))
dice(19, CLASSE, "Che media ha Verdolini?", ["6,5"], ["7,33"])
dice(19, CLASSE, "Qual è la media di matematica della classe?", ["7"], ["7,33"])
tace(19, CLASSE, "Che media ha Gatti?")

# ---- 20. contatori, chilometri, crediti
dice(20, tab("Contatore del gas", "Data | Lettura", ("1/10/2026", 12450), ("1/11/2026", 12630), ("1/12/2026", 12850)), "consumo medio mensile", ["200"], ["12.643,33"])
n, s = M.tutti(tab("Auto", "Data | Contachilometri", ("1/12", "45.900"), ("5/12", "45.970"), ("9/12", "46.085")), b"", "auto.docx", "Quanti km faccio in media al giorno?")
ver(ha(n, "23,13") and not ha(n, "45.985"), "20. dal contachilometri: 185 km in 8 giorni", (n, s))
dice(20, tab("Libretto", "Esame | Voto | CFU", ("Analisi", 24, 12), ("Fisica", 28, 9), ("Inglese", 30, 3), ("Chimica", 26, 6)), "la media ponderata coi CFU", ["26,2"], ["27"])
dice(20, tab("Libretto", "Esame | Voto | CFU", ("Analisi", 24, 12), ("Fisica", 28, 9), ("Inglese", 30, 3), ("Chimica", 26, 6)), "la media aritmetica dei voti", ["27"], ["26,2"])

# ---- 21. ore col punto, virgole dei decimali in un csv, percentuali
dice(21, tab("Sonno", "Data | Ore di sonno", ("1/12", "7.30"), ("2/12", "6.45"), ("3/12", "8.10"), ("4/12", "5.55")), "Quante ore dormo in media?", ["7:05"], ["6,85"])
VIRGOLE = "Data,Peso\n01/12/2026,72,4\n02/12/2026,72,1\n03/12/2026,71,8\n04/12/2026,72,0\n"
dice(21, VIRGOLE, "Qual è il mio peso medio?", ["72,08"], ["71,75", "72"], nome="peso.csv", dati=VIRGOLE.encode())

# ---- 22. la colonna dei mesi
DUE_ANNI = tab("Luce", "Mese | Importo", ("Gennaio 2025", 80), ("Febbraio 2025", 100), ("Gennaio 2026", 90), ("Febbraio 2026", 60))
dice(22, DUE_ANNI, "la media del 2026", ["75"], ["82,5"])
CINQUE = tab("Luce", "Mese | Importo", ("Gennaio", 80), ("Febbraio", 100), ("Marzo", 90), ("Aprile", 40), ("Maggio", 50))
dice(22, CINQUE, "la media del primo trimestre", ["90"], ["72"])
dice(22, CINQUE, "la media da gennaio a marzo", ["90"], ["85"])

# ---- 23. solo la colonna chiesta
dice(23, tab("Camminate", "Data | Numero passi | Km", ("1/12", 7000, 5), ("2/12", 9000, 7)), "la media dei passi", ["8.000"], ["6"])
AUTO = tab("Rifornimenti", "Data | Km | Litri", ("1/12", 400, 30), ("9/12", 500, 34))
n, s = M.tutti(AUTO, b"", "", "la media dei km")
ver([t for _n, _v, t in s] == ["450"] and "Litri" not in n, "23. «la media dei km» non parla dei litri", (n, s))
n, s = M.tutti(tab("Corso", "Nome | Età | Quota", ("Pia", 30, 50), ("Leo", 40, 60)), b"", "", "l'età media")
ver([t for _n, _v, t in s] == ["35"] and "Quota" not in n, "23. «l'eta' media» non parla della quota", (n, s))
ver("Ora" not in M.tutti(DUE_AL_GIORNO, b"", "", "la media della mia pressione")[0].split("a mente")[-1], "23. «la media della mia pressione» non parla dell'ora", M.tutti(DUE_AL_GIORNO, b"", "", "la media della mia pressione"))

# ---- 24. «media» che non e' una media
tace(24, tab("Magliette", "Taglia | Quante", ("S", 2), ("M", 5), ("L", 1)), "Quante magliette di taglia media devo ordinare?")
tace(24, tab("Orario", "Ora | Lunedì | Martedì", ("1", 8, 9), ("2", 10, 13)), "Mio figlio fa le medie: a che ora entra martedì?")
tace(24, tab("Conto", "Voce | Prezzo", ("Pizza", 8), ("Dolce", 4)), "aggiungi una birra media per tutti")

# ---- 25 e 26. le battute: la scena, il giorno, chi e' nominato, le battute scritte in modo strano
COPIONE = "ATTO PRIMO\n\nScena 1\nVIOLA: Buongiorno.\nPAOLO: Ciao.\nVIOLA: Che si fa?\nPAOLO: Niente.\nVIOLA: Ah.\n\nScena 2\nPAOLO: Eccoci.\nVIOLA: Era ora.\nPAOLO: Dai.\n"
dice(25, COPIONE, "Quante battute ha Viola nella scena seconda?", ["1"], nome="copione.docx")
dice(25, COPIONE, "Quante battute ha Viola?", ["4"], nome="copione.docx")
CHAT = "23/12/26, 09:10 - Marta: Buongiorno\n23/12/26, 09:12 - Leo: Ciao Marta\n23/12/26, 10:00 - Marta: Pane?\n23/12/26, 10:05 - Marta: E latte\n24/12/26, 08:00 - Marta: Auguri\n24/12/26, 08:05 - Leo: Anche a te\n25/12/26, 08:00 - Marta: Buon Natale\n"
dice(25, CHAT, "Quanti messaggi ha scritto Marta il 24 dicembre?", ["1"], nome="chat.txt")
dice(25, CHAT, "Quanti messaggi ha scritto Marta?", ["5"], nome="chat.txt")
tace(25, CHAT, "In quanti messaggi si nomina Marta?", nome="chat.txt")
SOPRA = "VIOLA\nChe ore sono?\n\nPAOLO\nLe due.\n\nVIOLA\nNO!\n\nPAOLO\nSì.\n\nVIOLA\n10!\n\nPAOLO\nMa no.\n\nVIOLA\nAndiamo.\n"
dice(26, SOPRA, "Quante battute ha Viola?", ["4"], nome="copione.docx")
DIDASCALIE = "PERSONAGGI\nVIOLA: la cuoca\nPAOLO: il cameriere\n\nScena 1\nVIOLA, piano: Zitto.\nPAOLO: Che c'è?\nVIOLA - forte: Niente!\nPAOLO: Va bene.\nVIOLA: Andiamo.\nPAOLO: Sì.\nVIOLA: Ecco.\n"
dice(26, DIDASCALIE, "Quante battute ha Viola?", ["4"], nome="copione.docx")
dice(26, "23/12/26, 09:10 - mamma: Ciao\n23/12/26, 09:12 - Leo: Ciao\n23/12/26, 09:13 - mamma: Vieni a cena?\n23/12/26, 09:14 - Pia: Io sì\n23/12/26, 09:20 - mamma: Bene\n", "Quanti messaggi ha scritto mamma?", ["3"], nome="chat.txt")

# ---- 34. chi di piu', Telegram, i battiti
n, s = M.tutti(CHAT, b"", "chat.txt", "chi ha scritto più messaggi?")
ver("Marta 5" in n.replace("«", "").replace("»", "") or "Marta: 5" in n, "34. «chi ha scritto più messaggi?»", (n, s))
TELEGRAM = "Marta, [23.12.2026 09:10]\nBuongiorno\n\nLeo, [23.12.2026 09:12]\nCiao\n\nMarta, [23.12.2026 10:00]\nPane?\n\nLeo, [23.12.2026 10:05]\nSì\n"
dice(34, TELEGRAM, "Quanti messaggi ha scritto Marta?", ["2"], nome="chat.txt")
dice(34, tab("Cardio", "Data | Battiti", ("1/12", 60), ("2/12", 70)), "Quali sono i miei battiti medi?", ["65"])

# ---- 35. che cosa dice gia' la risposta, le lingue, gli argomenti strani, i file grandi
for valore, come, scritto, risposta, bene in ((3.0, "quante volte «Massima» e' sopra 140", "3", "Sette volte, la prima il 3/12.", False), (3.0, "quante volte «Massima» e' sopra 140", "3", "Tre volte: il 4, il 14 e il 18.", True), (0.0, "quante volte «Massima» e' sopra 140", "0", "Due volte, ma non è grave.", False),
                                              (0.0, "quante volte «Massima» e' sopra 140", "0", "Mai.", True), (-2.3, "la media di «Temperatura»", "-2,3", "La media è -2,3 °C.", True), (-2.3, "la media di «Temperatura»", "-2,3", "La media è 2,3 °C.", False), (435.0, "la media di «Ore»", "7:15", "Dormi in media 7 ore e 15 minuti.", True),
                                              (435.0, "la media di «Ore»", "7:15", "Dormi in media 7 ore.", False)):
    ver(M._detto(valore, risposta, come, scritto) == bene, f"35. «{risposta}» dice {scritto}? {'si' if bene else 'no'}")
for domanda, comincia in (("What's my average systolic pressure? The file has «Massima»", "I double-checked the figures"), ("Wie hoch ist der Durchschnitt von «Massima» in meiner Tabelle?", "Ich habe Zeile für Zeile nachgerechnet"), ("Quelle est la moyenne de «Massima» dans mon tableau ?", "J'ai revérifié les calculs"),
                          ("¿Cuál es el promedio de «Massima» en mi tabla?", "He comprobado los cálculos"), ("Qual é a média de «Massima» na minha tabela?", "Verifiquei as contas"), ("Qual è la media di «Massima» nella mia tabella?", "Ho ricontrollato i conti")):
    stato = {"conti_letti": [{"chiesto": domanda, "servono": [("la media di «Massima»", 134.5, "134,5")]}]}
    fine = M.verita(stato, domanda, "140")
    ver(fine.startswith(comincia) and ("134.5" if comincia.startswith("I double") else "134,5") in fine and M.verita(stato, domanda, "134,5") == "", f"35. in fondo, nella sua lingua: «{comincia}…», e niente se il numero c'e' gia'", fine)
stato = {"conti_letti": [{"chiesto": "x", "servono": [("la media di «Massima»", 134.0, "134"), ("la media di «Minima»", 82.0, "82")]}]}
ver("Minima" not in M.verita(stato, "x", "Massima 140, minima 82.") and "Massima" in M.verita(stato, "x", "Massima 140, minima 82."), "35. in fondo va solo il numero che manca", M.verita(stato, "x", "Massima 140, minima 82."))
strani = 0
for x in (None, 5, 2.5, b"x", [], {}, "", "la media?"):
    for prova in (lambda: M.tutti(x, x, x, x), lambda: M.tutti(MESI, x, x, x), lambda: M.tutti(MESI, b"", "", x), lambda: M.servono_i_conti(x), lambda: M.a_mente(stato, "x", x), lambda: M.verita(stato, "x", x), lambda: chi_parla.nota(x, x), lambda: chi_parla.battute(x), lambda: somme.nota(MESI, b"", x, "quanto in tutto?")):
        try:
            prova()
        except Exception as e:  # noqa: BLE001
            strani += 1
            print("     ", type(e).__name__, e, repr(x))
ver(strani == 0, "35. con argomenti strani nessuna eccezione", strani)
GRANDE = "Data;Voce;Importo\n" + "".join(f"{1 + k % 28:02d}/{1 + k % 12:02d}/2026;{('Benzina', 'Spesa', 'Luce', 'Farmacia')[k % 4]};{k % 90 + 10},{k % 10}0\n" for k in range(15_000))
tempi = []
for _ in range(2):
    t = time.perf_counter()
    n, s = M.tutti(GRANDE, GRANDE.encode(), "spese.csv", "Qual è la media della benzina e la media della spesa?")
    tempi.append(time.perf_counter() - t)
ver(min(tempi) < 2, f"35. un csv di 15.000 righe con due voci: {min(tempi):.2f} s (prima 9,5)", tempi)

# ---- un documento letto a meta', le date americane, la colonna «Valida»
ver(M.tutti(MESI, b"", "bollette.pdf", "Qual è l'importo medio?", "Lette le prime 200 pagine su 460")[0] == "" and M.tutti(MESI, b"", "bollette.pdf", "Qual è l'importo medio?")[0] != "", "letto a meta': niente conti, che sarebbero quelli di un pezzo")
dice("righe segnate", tab("Misure", "Data | Massima | Valida", ("1/12", 130, "sì"), ("2/12", 170, "no"), ("3/12", 130, "sì")), "la media della massima", ["130"], ["143,33"])

print(f"\n{sum(esiti)} su {len(esiti)}")
sys.exit(0 if all(esiti) else 1)
