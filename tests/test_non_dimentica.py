"""Una tappa dopo l'altra senza dimenticare che cosa c'era scritto, e senza inventarsi le date (27/12/2026: sette attestati letti con lo strumento sbagliato, e nel foglio sette scadenze inventate)."""
import datetime
import json
import time

import casa_finta as H  # noqa: F401, I001 - per prima: vuota le chiavi
from casa_finta import fine, ver

from app import elenco_visto as E, gia_in_elenco as G, in_quale_cartella as Q, tappe as T, una_riga_ognuno as U

OGGI = datetime.date(2026, 12, 27)
CORSI = (("Rossi Mario", "carrello elevatore", "20 maggio 2028"), ("Verdi Lucia", "antincendio", "14 giugno 2027"), ("Rossi Mario", "primo soccorso", "12 febbraio 2027"), ("Neri Ada", "primo soccorso", "21 gennaio 2028"))
CARTE = {f"Documenti/Corsi/{i}.pdf": f"CENTRO CORSI\nAttestato n. {1200 + i}\nPartecipante: {c}\nCorso: {k}\nValido fino al {d}" for i, (c, k, d) in enumerate(CORSI)}
CHIESTO = "Nei Documenti c'è la cartella Corsi: aprili tutti e fammi un foglio Excel con la persona, il corso e la scadenza."

# --- le date
righe = lambda dd: json.dumps([["Persona", "Corso", "Scadenza"], *[[c, k, d] for (c, k, _), d in zip(CORSI, dd)]], ensure_ascii=False)  # noqa: E731
foglio = lambda dd, **a: {"formato": "excel", "titolo": "Corsi", "tabella": righe(dd), **a}  # noqa: E731
FALSE, VERE = ("2026-05-20", "2026-06-15", "2026-08-20", "2026-10-10"), ("2028-05-20", "2027-06-14", "2027-02-12", "2028-01-21")
s = {"documenti_letti": dict(CARTE)}
no = U.nel_foglio(s, CHIESTO, foglio(FALSE), OGGI)[2]
ver(no.startswith("NON CREATO: 4 date su 4") and "Valido fino al 14 giugno 2027" in no, "quattro scadenze che non stanno in nessun documento: non si crea, e gli si dice che cosa c'e' scritto", no)
ver(U.nel_foglio({"documenti_letti": dict(CARTE)}, CHIESTO, foglio(VERE), OGGI)[2] == "", "quelle vere passano", U.nel_foglio({"documenti_letti": dict(CARTE)}, CHIESTO, foglio(VERE), OGGI)[2])
ver(U.date_mai_lette({"documenti_letti": dict(CARTE)}, CHIESTO, {"formato": "word", "testo": "Lucia, antincendio, 15/06/2026.\nMario, primo soccorso, 20/08/2026.\nAda, primo soccorso, 10/10/2026."}, OGGI) != "", "anche nella lettera")
ver(U.date_mai_lette({"documenti_letti": dict(CARTE)}, CHIESTO + " E un promemoria un mese prima di ogni scadenza.", foglio(FALSE), OGGI) == "", "le date da calcolare non sono inventate")
ver(U.date_mai_lette({"documenti_letti": dict(CARTE)}, CHIESTO, foglio((*VERE[:3], "2026-10-10")), OGGI) == "", "una sola diversa: ci pensano gli altri controlli")
U.date_mai_lette(s, CHIESTO, foglio(FALSE), OGGI)
ver(U.date_mai_lette(s, CHIESTO, foglio(FALSE), OGGI) == "", "due volte e basta")

# --- da una tappa all'altra
def tappa(argomenti, nome="pc_file_leggi", elenchi=0):
    s = {"messages": [{"role": "user", "content": CHIESTO}], "fatti_pc": [], "documenti_letti": dict(CARTE)}
    T.comincia(s, CHIESTO, ["Leggi i corsi", "Fammi un foglio Excel"])
    detto = "4 documenti, letti adesso uno per uno:\n\n" + "\n\n".join(f"«{d}»\n{t}" for d, t in CARTE.items())
    T.letto(s, {"function": {"name": nome}}, argomenti, detto)
    for i in range(elenchi):
        T.letto(s, {"function": {"name": "pc_file_leggi"}}, {"azione": "elenca", "cartella": f"Documenti/{i}"}, f"PC1: Documenti/{i}: 1 cartella, 3 file. a.pdf b.pdf c.pdf, numero {i}")
    T.chiudi(s, "Letti.")
    T.apri(s)
    return json.dumps(s["messages"], ensure_ascii=False)


for che, dette in (("letti con lo strumento sbagliato", tappa({"azione": "leggi", "file": "a.pdf"}, "pc_file_cambia")), ("letti, e poi dieci elenchi di file", tappa({"azione": "leggi"}, elenchi=10)), ("letti bene", tappa({"azione": "leggi"}))):
    ver(dette.count("Valido fino al 14 giugno 2027") == 1, f"nella tappa dopo si sa ancora che cosa c'e' scritto, una volta sola: {che}", dette.count("Valido fino al 14 giugno 2027"))

# --- una cartella per persona
s = {}
a, nota = Q.una_per_persona(s, "Fammi una cartella per ogni persona, con nome e cognome", {"azione": "crea_cartella", "cartella": "Documenti/Corsi", "nomi": ["Rossi Mario", "Verdi Lucia", "Mario Rossi", "Neri Ada", "Lucia Verdi"]})
ver(sorted(a["nomi"]) == ["Lucia Verdi", "Mario Rossi", "Neri Ada"] and "stessa persona" in nota, "«Rossi Mario» e «Mario Rossi»: una cartella sola", (a, nota))
ver(Q.una_per_persona(s, "", {"azione": "sposta", "file": ["1.pdf"], "in": "Documenti/Corsi/Rossi Mario"})[0]["in"] == "Documenti/Corsi/Mario Rossi", "e i suoi file vanno in quella")
for nomi in (["Mario Rossi", "Lucia Verdi"], ["Foto mare", "Mare foto"], ["2025", "2026"], ["Mario Rossi", "Mario Verdi"]):
    ver(Q.una_per_persona({}, "Fammi le cartelle", {"azione": "crea_cartella", "nomi": nomi})[0]["nomi"] == nomi, f"queste restano: {nomi}")

# --- l'elenco sta nella finestra dietro
GIOCHI = {1: ("voce di elenco", "7 | Pirati a merenda | 2 - 6 | 5+ | B | 1"), 2: ("voce di elenco", "8 | Treni | 2 - 5 | 8+ | C | 1")}
s, modulo = {"chiesto": "Mettili nel catalogo. Uno mi sa che ce l'avevamo già.", "messages": []}, {1: ("campo di testo", "Titolo", "")}
# come arriva davvero dal PC: prima l'elenco, poi «Nuovo gioco» gli si apre davanti e ne prende il posto
E.segna(s, "", "schermo_finestre", {"porta_davanti": "Catalogo"}, {"ok": True, "testo": "Ora e' davanti «Catalogo».\n\nAdesso, finestra «Catalogo» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(f"{n}. {v[0]}: {v[1]}" for n, v in GIOCHI.items())})
E.segna(s, "", "schermo_clicca_elemento", {"nome": "Nuovo gioco..."}, {"ok": True, "testo": "Cliccato «Nuovo gioco...».\n\nAdesso, finestra «Nuovo gioco» (usa questi numeri con pc_clicca_elemento):\n1. campo di testo: Titolo [cursore qui]\n2. pulsante: Salva"})
ver(len(G.c_e_gia(s, modulo, [{"Titolo": "Pirati a Merenda"}, {"Titolo": "Il Mulino Matto"}])) == 1, "il modulo e' gia' aperto, e la riga sta nell'elenco dietro")
s.pop("dette_gia_in_elenco")
ver(len(G.c_e_gia(s, GIOCHI, [{"Titolo": "Pirati a Merenda"}])) == 1, "come prima, con l'elenco davanti")
t0 = time.time()
for lungo in ("12/02/2027 " * 6000, "1 maggio 2027\n" * 6000, "a" * 60000):
    U.date_mai_lette({"documenti_letti": {f"c/{i}.txt": lungo for i in range(5)}}, CHIESTO, {"formato": "word", "testo": lungo}, OGGI)
ver(time.time() - t0 < 5, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")
fine()
