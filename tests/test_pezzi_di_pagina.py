"""I pezzi di una pagina che arrivano all'AI: la riga di una tabella resta intera, un orario o un numero resta con la cosa a cui appartiene, e si sceglie quello che risponde.
Con le pagine vere (30/12/2026): 102 domande su un orario, un prezzo o un telefono, il dato c'era 44 volte su 102 prima e 68 dopo. Niente rete, nomi inventati. Uso: python tests/test_pezzi_di_pagina.py"""
import os
import sys
import time
from pathlib import Path

os.environ.update(SECRET_KEY="k", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", JACK_PERSONALE="")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import ricerca_profonda as P, webpage  # noqa: E402

fatte = giuste = 0


def ver(cosa, bene, *altro):
    global fatte, giuste
    fatte += 1
    giuste += bool(bene)
    if not bene:
        print("FAIL", cosa, *altro)


def testo(html, tutto=True):
    return webpage._leggi_html(html.encode(), "https://museo.example/", tutto)[1]

# «[email protected]»: certi siti nascondono l'indirizzo a chi raccoglie email, e il browser lo rimette in chiaro (30/12/2026)
def nascosta(posta, chiave=0x5a):
    return "".join(f"{b:02x}" for b in (chiave, *(c ^ chiave for c in posta.encode())))


for giro in ('<a href="/cdn-cgi/l/email-protection" class="__cf_email__" data-cfemail="{}">[email&#160;protected]</a>', '<a href="/cdn-cgi/l/email-protection#ab"><span class="__cf_email__" data-cfemail="{}">[email&#160;protected]</span></a>'):
    letta = testo("<html><body><h1>Piscina Verdolini</h1><p>Email: " + giro.format(nascosta("info@verdolini.example")) + " Telefono 0832 000000</p></body></html>")
    ver("un'email nascosta si legge", "info@verdolini.example" in letta and "protected" not in letta and "0832 000000" in letta, letta)
for rotta in ("zz", "5a5", nascosta("niente chiocciola"), "00"):
    letta = testo('<html><body><p>Scrivi a <a data-cfemail="' + rotta + '">[email protected]</a> oppure chiama 0832 000000</p></body></html>')
    ver(f"una scritta male resta com'è: {rotta[:12]}", "0832 000000" in letta and "protected" in letta, letta)


# ---------------------------------------------------------------- le tabelle
ORARI = """<h2>Orari del nuoto libero</h2><table><tr><th>Giorno</th><th>Apertura</th><th>Chiusura</th></tr><tr><td>Lunedì - venerdì</td><td>9:00</td><td>21:30</td></tr>
<tr><td><b>Sabato</b></td><td>10:00</td><td>18:00</td></tr></table><p>Domenica chiuso</p>"""
t = testo(ORARI)
ver("la riga di una tabella e' una riga", "Sabato | 10:00 | 18:00" in t.split("\n") and "Lunedì - venerdì | 9:00 | 21:30" in t.split("\n"), t)
ver("quello che sta fuori resta fuori", t.split("\n")[0].endswith("Orari del nuoto libero") and t.split("\n")[-1] == "Domenica chiuso", t)
ver("anche con le righe mai chiuse", "Intero | 12 €\nRidotto | 8 €" in testo("<table><tr><td>Intero<td>12 €<tr><td>Ridotto<td>8 €</table>"))
t = testo("<table><tr><td>Menu</td><td><table><tr><td>Intero</td><td>12 €</td></tr></table></td><td>Notizie</td></tr></table>")
ver("una tabella dentro un'altra: solo quella dentro e' fatta di dati", "Intero | 12 €" in t.split("\n") and "Menu" in t.split("\n") and "Notizie" in t.split("\n"), t)
lunga = "Il museo racconta la storia della città dal Medioevo a oggi. " * 6
t = testo(f"<table><tr><td>{lunga}</td><td>12 €</td></tr></table>")
ver("chi tiene in una tabella la pagina intera non diventa una riga sola", " | " not in t and t.split("\n")[-1] == "12 €", t[-60:])
ver("una cella sola non ha stanghette", testo("<table><tr><td>Solo</td></tr></table>") .split("\n")[-1] == "Solo")
ver("le celle vuote non lasciano niente", "| |" not in testo("<table><tr><td>Sabato</td><td></td><td>18:00</td></tr></table>") and "Sabato | 18:00" in testo("<table><tr><td>Sabato</td><td></td><td>18:00</td></tr></table>"))
mail = webpage.testo_html("<table><tr><td>Ciao Marta,</td><td>ti scrivo</td></tr></table>")
ver("le mail restano com'erano", " | " not in mail, mail)

# ---------------------------------------------------------------- quello che risponde alla domanda
CIVICA = "\n".join(["Piscina comunale - Comune di Borgosanto", "Questo sito usa i cookie per migliorare la navigazione.", "Accetta", "Piscina comunale - Comune di Borgosanto", "La piscina comunale ha una vasca da 25 metri e una per i più piccoli.",
                    "Contatti", "Piscina comunale - Comune di Borgosanto", "Via dei Tigli 4", "Orari del nuoto libero", "Giorno | Apertura | Chiusura", "Lunedì - venerdì | 9:00 | 21:30", "Sabato | 10:00 | 18:00", "Domenica | chiuso | chiuso"])
DOMANDA = "a che ora chiude la piscina comunale di Borgosanto il sabato?"
ver("la riga del giorno chiesto c'e' sempre", any("Sabato | 10:00 | 18:00" in p for p in P.passi(CIVICA, DOMANDA)), P.passi(CIVICA, DOMANDA))
a_celle = CIVICA.replace(" | ", "\n")
ver("anche quando ogni cella e' una riga", any("Sabato 10:00 18:00" in p for p in P.passi(a_celle, DOMANDA)), P.passi(a_celle, DOMANDA))
ver("un orario non passa mai alla riga dopo", not any(p.startswith(("18:00", "10:00", "21:30")) for p in P._pezzi(a_celle)), P._pezzi(a_celle))

SCHEDE = "\n".join(["Comuni in provincia", "66 risultati", *(x for n, via, tel in (("Cimitero Comunale", "Viale San Nicola, 1/C - 73100 Borgosanto (LE)", "0832 900111"), ("Comune di Borgosanto", "Via Calabria 3 - 73100 Borgosanto (LE)", "0832 900222"),
                    ("Asilo Comunale", "Via Sanzio, 51 - 73100 Borgosanto (LE)", "0832 900333")) for x in (n, "Servizi comunali", via, "Telefono", tel, "Sito web"))])
pezzi = P.passi(SCHEDE, "dammi il telefono del comune di Borgosanto")
ver("il numero sta con chi e' suo", any("Comune di Borgosanto" in p and "0832 900222" in p and "900111" not in p.split("Comune di Borgosanto")[-1] for p in pezzi), pezzi)
ver("e nessun pezzo comincia col numero di quello prima", not any(p.startswith(("Telefono", "0832", "Sito web")) for p in pezzi), pezzi)

ALLOGGI = "\n".join(x for n, e in (("Le Tre Lune", 92), ("La Corte", 79), ("Il Glicine", 64), ("Casa Ines", 118)) for x in (f"{n} Matera", f"Camere climatizzate a Matera, a pochi passi dal centro: {n} ha anche una terrazza.", "Da", f"{e} €", "/notte", "Mostra"))
pezzi = P.passi(ALLOGGI, "trovami un b&b a Matera sotto i 90 euro a notte")
ver("il prezzo sta col suo b&b", pezzi and all("€" in p and any(f"{n} Matera" in p for n in ("Le Tre Lune", "La Corte", "Il Glicine", "Casa Ines")) for p in pezzi), pezzi)

REGIONI = "\n".join(x for r, q in (("Basilicata", "14 settembre 2026"), ("Calabria", "15 settembre 2026"), ("Puglia", "17 settembre 2026"), ("Sicilia", "16 settembre 2026"), ("Umbria", "11 settembre 2026"))
                    for x in (f"Calendario scolastico 2026-27 {r}", f"Primo giorno di scuola: {q}", "Vacanze di Natale", f"dal 23 dicembre 2026 al {6 if r == 'Puglia' else 5} gennaio 2027"))
pezzi = P.passi(REGIONI, "quando riaprono le scuole in Puglia dopo le vacanze di natale")
ver("la parola rara conta piu' di quelle che ci sono dappertutto", any("Puglia" in p and "6 gennaio 2027" in p for p in pezzi), pezzi)

RIST = "\n".join(["Il Molo", "Ristorante di pesce a Gallipoli, sul porto.", "Prenota", "Recensioni", "11:06 13 Dec 25", "Tornati dopo due anni: non lo consiglio, il pesce era freddo e il conto salato.", "Menu", "Cosa ti serve?"])
pezzi = P.passi(RIST, "mi consigli un ristorante di pesce a Gallipoli", 1)
ver("come lo chiede non e' quello che cerca", pezzi and "sul porto" in pezzi[0], pezzi)
ver("una pagina che non c'entra non da' niente", P.passi("Ricette della nonna\nLa torta di mele\nBuon appetito", DOMANDA) == [])
ver("la pagina proprio sua: gli orari contano anche senza ripetere di chi sono", any("9:00" in p for p in P.passi("Museo del Vetro\nMuseo del Vetro di Altare\nStoria e collezioni\nDove siamo\n" + "Notizie dal territorio\n" * 6 + "Tutti i giorni\n9:00\n19:00\nBiglietteria", "a che ora apre il museo del vetro?")))
ver("l'ordine e' quello della pagina", (lambda p: [CIVICA.replace("\n", " ").index(x) for x in p] == sorted(CIVICA.replace("\n", " ").index(x) for x in p))(P.passi(CIVICA, DOMANDA)))
ver("mai piu' di quanti chiesti, mai due uguali", len(P.passi(CIVICA * 5, DOMANDA, 4)) <= 4 and len(set(P.passi(CIVICA * 5, DOMANDA, 4))) == len(P.passi(CIVICA * 5, DOMANDA, 4)))
ver("nessun pezzo e' piu' lungo del massimo", all(len(p) <= P._LUNGO for p in P._pezzi(lunga * 9 + "\n" + CIVICA)))
for valore in ("18:00", "€ 12", "8,50 €", "dalle 9:00 alle 13:00", "9.00 - 13.00", "chiuso", "1.200,00 €", "10:00 | 18:00", "Da 79 €"):
    ver(f"«{valore}» da solo e' la risposta alla riga prima", P._un_valore(valore))
for riga in ("Sabato", "via 3", "12 persone", "Da Mario", "Domenica 9:00", "Il museo"):
    ver(f"«{riga}» no", not P._un_valore(riga))

for nome, strana in {"righe": "a che ora 10:00\n" * 3000, "lunga": "museo " * 9000, "corte": "x\n" * 9000, "schede": "Museo X\nTelefono\n0832 123456\n– – –\n10:00\n" * 1500, "stanghette": "|" * 20000, "euro": "€ " * 9000}.items():
    da = time.process_time()
    P.passi(strana[:18000], "a che ora apre il museo di Napoli e quanto costa il biglietto? telefono", 5), P._pezzi(strana[:18000])
    ver(f"una pagina strana ({nome}) in un attimo", time.process_time() - da < 1.5, round(time.process_time() - da, 2))

print(f"{giuste}/{fatte}")
sys.exit(0 if giuste == fatte else 1)
