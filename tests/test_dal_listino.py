"""«Mi metti i costi nuovi del fornitore guardando il codice?» (app/dal_listino.py, 1/1/2027): abbina il computer, e l'AI racconta. Senza AI vera e senza rete; i fogli sono veri, nella casa finta."""
from __future__ import annotations

import casa_finta
from casa_finta import *  # noqa: F401,F403

import io
import time

import openpyxl

from app import cambi_a_regole as K, dal_listino as D

MIEI = [(412, "Martello da carpentiere", "pezzo", 8.9, .45), (418, "Cacciavite a stella", "pezzo", 2.35, .6), (507, "Pinza universale", "pezzo", 7.2, .5), (1020, "Viti per legno 4x40, scatola da 200", "scatola", 4.8, .5), (1034, "Tasselli da 8", "pezzo", .09, 1),
        (1051, "Ganci a L", "pezzo", .22, .9), (1077, "Fascette", "pezzo", .04, 1), (2230, "Prolunga 5 m", "pezzo", 6.4, .45), (2240, "Spina", "pezzo", 6.75, .45), (3140, "Vernice antiruggine 500 ml", "pezzo", 7.9, .4)]
LISTINO = ("codice;descrizione;confezione;prezzo a confezione\n00412;MARTELLO;1 pezzo;9,40\n00415;MAZZETTA;1 pezzo;12,30\n00418;CACCIAVITE PH2X100;1 pezzo;2,50\n00507;PINZA;1 pezzo;7,65\n01020;VITE 4X40 SCATOLA 200 PZ;1 scatola;5,10\n"
           "01034;TASSELLO D.8;100 pezzi;11,00\n01051;GANCIO;50 pezzi;12,50\n01077;FASCETTA;100 pezzi;5,00\n02231;PROLUNGA 3 M;1 pezzo;5,10\n02240;SPINA;1 pezzo;6,75\n03141;VERNICE 750;1 pezzo;11,20\n")
Q = ("Il fornitore mi ha mandato i prezzi del 2027, il file è listino fornitore, nei Download. Io tengo tutto in prezzi bottega, un Excel nei Documenti. Mi metti i costi nuovi al posto di quelli vecchi guardando il codice? "
     "Il prezzo di vendita poi si fa da solo, le altre cose non toccarle. Se c'è qualche articolo mio che lui non fa più lascialo col costo che ha e dimmi qual è.")
GIUSTI = [9.4, 2.5, 7.65, 5.1, .11, .25, .05, 6.4, 6.75, 7.9]


def foglio(miei=MIEI, titoli=("Codice", "Articolo", "Si vende a", "Costo", "Ricarico", "Prezzo"), formato="00000") -> bytes:
    w = openpyxl.Workbook()
    f = w.active
    f.title = "Prezzi"
    f["A1"] = "Prezzi al banco"
    f.append([])
    f.append(list(titoli))
    for i, (codice, nome, a, costo, ric) in enumerate(miei, 4):
        f.append([codice, nome, a, costo, ric, f"=ROUND(D{i}*(1+E{i}),2)"])
        f[f"A{i}"].number_format, f[f"D{i}"].number_format = formato, '0.00 "€"'
    b = io.BytesIO()
    w.save(b)
    return b.getvalue()


CC = K.celle(foglio())
trova = lambda testo, chiesto=Q, cc=CC: D.trova(chiesto, cc, testo)  # noqa: E731
valori = lambda t: {casella: v for (_f, casella), v in t["fatti"]["nuovi"].items()} if t else None  # noqa: E731
VANNO = {"D4": 9.4, "D5": 2.5, "D6": 7.65, "D7": 5.1, "D8": .11, "D9": .25, "D10": .05}

# ---- 1. l'abbinamento
t = trova(LISTINO)
ver(valori(t) == VANNO, "412 e' 00412, e il prezzo della confezione diventa quello di uno", valori(t))
ver([r[0] for r in t["restano"]] == ["02230", "03140"] and "02231" in t["restano"][0][3] and t["uguali"] == 1 and t["altri"] == 3, "chi di la' non c'e' resta, e 02231 non e' 02230", (t["restano"], t["uguali"], t["altri"]))
detto = D.nota(t, "Documenti/prezzi bottega.xlsx", "listino.csv")
ver(all(x in detto for x in ("Cacciavite a stella (00418): 2,35 € → 2,50", "Prolunga 5 m (02230): resta 6,40 €", "11,00 per 100 = 0,11", K.PRONTI)) and "Spina (" not in detto, "la nota", detto[:900])
for come, testo in (("colonne con |", LISTINO.replace(";", " | ")), ("colonne col tab", LISTINO.replace(";", "\t")), ("righe in un altro ordine", "\n".join([LISTINO.split("\n")[0], *sorted(LISTINO.split("\n")[1:], reverse=True)])),
                    ("con due righe sopra", "LISTINO 2027\nvalido dal 1 gennaio\n" + LISTINO), ("senza zeri davanti", LISTINO.replace("\n0", "\n").replace("\n0", "\n")), ("prezzi col simbolo", LISTINO.replace(",40\n", ",40 €\n").replace(",50\n", ",50 €\n"))):
    ver(valori(trova(testo)) == VANNO, f"lo stesso: {come}", valori(trova(testo)))
ver(valori(trova(LISTINO.replace("2,50\n00507", "250,00\n00507"))) == {k: v for k, v in VANNO.items() if k != "D5"} and "troppo grande" in trova(LISTINO.replace("2,50\n00507", "250,00\n00507"))["dubbi"][0], "un prezzo cento volte piu' alto non si scrive, si chiede")
ver("D5" not in valori(trova(LISTINO + "00418;CACCIAVITE;1 pezzo;2,90\n")), "lo stesso codice con due prezzi: non si sceglie a caso")
due = LISTINO.replace("prezzo a confezione", "prezzo 2026;prezzo 2027").replace("\n", ";9,99\n").replace("2027;9,99", "2027")
ver(valori(trova(due, Q.replace(" del 2027", ""))) is None, "due colonne di prezzi, e non dice quale: decide l'AI")
NOMI = K.celle(foglio([(n, a, "pezzo", c, r) for n, a, _x, c, r in MIEI], titoli=("N.", "Articolo", "Si vende a", "Costo", "Ricarico", "Prezzo")))
ver(valori(D.trova(Q.replace("guardando il codice", ""), NOMI, "Articolo;Prezzo\nmartello da carpentiere;9,40\nCacciavite a stella;2,50\nPinza universale;7,65\nSpina;6,90\nGanci a L;0,25\nPala;20,00\n")) == {"D4": 9.4, "D5": 2.5, "D6": 7.65, "D12": 6.9, "D9": .25}, "senza codici, coi nomi uguali")
SCORTE = [(a, b, "pezzo", 10 + i, 1) for i, (a, b, *_x) in enumerate(MIEI)]
ver(valori(D.trova("Aggiorna le giacenze del mio foglio con quelle dell'inventario nuovo, per codice", K.celle(foglio(SCORTE, ("Codice", "Articolo", "Um", "Giacenza", "x", "y"))), "codice;articolo;quantità\n412;martello;0\n418;cacciavite;140\n507;pinza;12\n1020;viti;3\n2230;prolunga;17\n2240;spina;1\n")) == {"D4": 0, "D5": 140, "D7": 3, "D12": 1}, "anche le giacenze, zero compreso")

# ---- 2. quando sta fermo
for q in (Q, "aggiornami i prezzi del mio foglio col listino nuovo", "metti nel mio excel i costi aggiornati che mi ha mandato il fornitore", "sostituisci i prezzi vecchi con quelli del listino nuovo", "riporta i prezzi nuovi nel mio foglio guardando il codice articolo",
          "update the prices in my sheet with the new supplier list"):
    ver(D.vuole(q), f"lo capisce: {q[:60]}")
for q in ("aumenta tutti i prezzi del 5% nel foglio nuovo", "fammi un foglio nuovo coi prezzi del fornitore", "dimmi quali prezzi sono cambiati nel listino nuovo", "aggiungi una colonna coi prezzi nuovi del fornitore", "aggiorna solo quelli aumentati nel listino nuovo",
          "metti i prezzi nuovi del listino arrotondati a 50 centesimi", "non cambiare i prezzi, controlla solo se il listino nuovo è arrivato", "mi scrivi una mail al fornitore per il listino nuovo?", "quanto costa il martello nel listino nuovo?", "aggiorna i prezzi tranne quelli della vernice col listino nuovo",
          "metti i prezzi del fornitore con lo sconto del 10 per cento", "che tempo fa domani?", ""):
    ver(not D.vuole(q), f"non c'entra: {q[:60]}")
for come, testo in (("vuoto", ""), ("un discorso", "Gentile cliente, i prezzi aumentano dal primo marzo. Saluti."), ("altri codici", LISTINO.replace("\n0", "\n9")), ("senza prezzi", "codice;descrizione\n412;a\n418;b\n507;c\n"), ("con gli sconti", LISTINO.replace("confezione;prezzo", "sconto;prezzo", 1)),
                    ("un altro listino, con prezzi che non c'entrano", "codice;prezzo\n" + "".join(f"{m[0]};{m[3] * 40:.2f}\n".replace(".", ",") for m in MIEI))):
    ver(trova(testo) is None, f"non si abbina: {come}", valori(trova(testo)))
FORMULA = K.celle(foglio(titoli=("Codice", "Articolo", "Si vende a", "Base", "Ricarico", "Costo")))
ver(trova(LISTINO, Q, FORMULA) is None, "dove c'e' una formula non si scrive")
ver(D.coppie({"a/miei.xlsx": "x"}, {"b/altri.xlsx": "y"}) == [] and D.coppie({"a/miei.xlsx": "x"}, {"b/listino 2027.xlsx": "y"}) == [("a/miei.xlsx", "b/listino 2027.xlsx")], "due Excel: solo se si capisce quale e' il suo")


# ---- 3. il giro intero
def prepara(mio=None, suo=LISTINO) -> None:
    pulita()
    DOC.mkdir(parents=True, exist_ok=True)
    DOWN.mkdir(parents=True, exist_ok=True)
    (DOC / "prezzi bottega.xlsx").write_bytes(mio or foglio())
    (DOWN / "listino fornitore.csv").write_text(suo, encoding="utf-8-sig")


costi = lambda n=10: [r[0] for r in openpyxl.load_workbook(DOC / "prezzi bottega.xlsx").active.iter_rows(min_row=4, max_row=3 + n, min_col=4, max_col=4, values_only=True)]  # noqa: E731
LEGGE, GUARDA = [("pc_file_leggi", {"azione": "leggi", "file": ["Download/listino fornitore.csv"]})], [("pc_foglio", {"che": "guarda", "file": "Documenti/prezzi bottega.xlsx"})]
SCRIVE = lambda quale, v: ("pc_foglio", {"file": "Documenti/prezzi bottega.xlsx", "che": "scrivi", "foglio": "Prezzi", "colonna": "Costo", "quale": quale, "valore": v})  # noqa: E731
BENE = "Fatto: ho aggiornato 7 costi. Prolunga 5 m e vernice antiruggine nel listino non ci sono più: restano a 6,40 e 7,90 euro."
prepara()
r, volte = jack(Q, LEGGE, GUARDA, [SCRIVE("412", "9.4"), SCRIVE("2230", "6.75")], BENE)
ver(costi() == GIUSTI and not casa_finta.DOMANDE, "l'AI a occhio prendeva la riga sotto: adesso li scrive l'app, tutti", costi())
ver(r["reply"].startswith("Fatto: ho aggiornato 7 costi") and "=ROUND(D4*(1+E4),2)" == openpyxl.load_workbook(DOC / "prezzi bottega.xlsx").active["F4"].value, "la risposta, e il prezzo si fa ancora da solo", r["reply"])
prepara()
r, volte = jack(Q, LEGGE, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/prezzi bottega.xlsx"]})], "Fatto: ho aggiornato i costi.", BENE)
ver(costi() == GIUSTI, "risponde senza scrivere: li scrive l'app", costi())
prepara()
r, volte = jack(Q, GUARDA, LEGGE, [("pc_foglio", {"file": "Documenti/prezzi bottega.xlsx", "che": "scrivi", "valore": K.PRONTI})], "Fatto: ho aggiornato i 7 costi nuovi, il prezzo di vendita si è rifatto da solo.", BENE)
ver(costi() == GIUSTI and "Prolunga" in r["reply"], "chi resta col costo di prima va detto", (costi(), r["reply"], str(volte[-1][-1])[:400]))
prepara()
r, volte = jack(Q, LEGGE, GUARDA, [SCRIVE("412", "9.4")], BENE, modo="manuale")
ver(len(casa_finta.DOMANDE) == 1, "in Manuale chiede, una volta sola per tutti", len(casa_finta.DOMANDE))

# ---- 4. un listino vero: 600 articoli
TANTI = [(f"AB-{1000 + i}", f"Articolo numero {i}", "pezzo", round(1 + i * .37, 2), .5) for i in range(600)]
LUNGO = "codice;descrizione;prezzo\n" + "".join(f"AB{1000 + i};ART {i};{round(round(1 + i * .37, 2) * 1.04, 2):.2f}\n".replace(".", ",") for i in range(0, 600) if i % 50 != 7)
prepara(foglio(TANTI, formato="General"), LUNGO)
prima = time.perf_counter()
r, volte = jack(Q, LEGGE, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/prezzi bottega.xlsx"]})], [("pc_foglio", {"file": "Documenti/prezzi bottega.xlsx", "che": "scrivi", "valore": K.PRONTI})], "Fatto: 588 costi nuovi. Dodici articoli (AB-1007, AB-1057, AB-1107, AB-1157, AB-1207, AB-1257, AB-1307, AB-1357, AB-1407, AB-1457, AB-1507 e AB-1557) nel listino non ci sono e restano com'erano.")
attesi = [round(m[3] * 1.04, 2) if i % 50 != 7 else m[3] for i, m in enumerate(TANTI)]
ver(costi(600) == attesi, "seicento articoli", [(i, a, b) for i, (a, b) in enumerate(zip(costi(600), attesi)) if a != b][:5])
ver(time.perf_counter() - prima < 40, "in poco tempo", round(time.perf_counter() - prima, 1))

# ---- 5. testi enormi e strani
for pezzo in (" ", "\t", ";", "a", "1", "1;", "codice;prezzo\n", "codice;", ";\n", "| ", "nuovo prezzo metti ", "non "):
    lungo, t0 = pezzo * (60_000 // len(pezzo)), time.thread_time()
    D.vuole(lungo), D.tabella(lungo), D.trova(Q, CC, lungo), D._pezzi(lungo[:300]), D._numero(lungo), D.manca({"dal_listino": t, "cambi_a_regole": {"scritti": True}}, lungo)
    ver(time.thread_time() - t0 < 1.5, f"non si ferma: {pezzo!r}", round(time.thread_time() - t0, 2))
fine()
