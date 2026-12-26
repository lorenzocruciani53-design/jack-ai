"""«I lavori di novembre li ho segnati in «appunti novembre»: riportali nel programma»: ogni riga coi campi gia' riempiti (app/da_riga_a_campi.py, 26/12/2026).
Il programma finto e' quello della prova andata male, con un'AI finta che rifa' gli stessi sbagli. Dati inventati.

    python tests/test_da_riga_a_campi.py
"""
import base64
import datetime
import io
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import ARRIVATI, FATTI, esci, jack, ver, visti  # noqa: E402
from openpyxl import Workbook  # noqa: E402

from app import da_riga_a_campi as D, elenco_visto as E  # noqa: E402

OGGI = datetime.date(2026, 12, 26)
NOTE = ("Lavori di novembre 2026\n\nmar 3 - oliveto, raccolta delle olive, 480 kg (Piero)\nlun 9 - vigna grande, concimata con lo stallatico, 250 kg (Samira)\n"
        "sab 14 - frutteto, trattamento con la poltiglia bordolese, 6 kg (Aldo) --> NON FATTO, pioveva\nmar 17 - frutteto, trattamento con la poltiglia bordolese, 7 kg (Aldo)\n"
        "sab 21 - orto, seminate le fave, 4 kg (Samira)\nsab 28 - vigna piccola, trattamento con lo zolfo, 3,5 kg (Piero)\n")
CHIESTO = ("Devo mettermi in pari col quaderno di campagna. I lavori di novembre me li sono segnati in «appunti novembre», sul desktop: riportali nel programma, che è già aperto. "
           "Quelli che poi non abbiamo fatto non li mettere.")
GIUSTE = [("03/11/2026", "Oliveto", "Raccolta", "olive", "480", "Piero"), ("09/11/2026", "Vigna grande", "Concimazione", "stallatico", "250", "Samira"), ("17/11/2026", "Frutteto", "Trattamento", "poltiglia bordolese", "7", "Aldo"),
          ("21/11/2026", "Orto", "Semina", "fave", "4", "Samira"), ("28/11/2026", "Vigna piccola", "Trattamento", "zolfo", "3,5", "Piero")]
VOCI = {"Appezzamento": ["Frutteto", "Oliveto", "Orto", "Vigna grande", "Vigna piccola"], "Lavoro": ["Concimazione", "Irrigazione", "Potatura", "Raccolta", "Semina", "Trattamento"], "Fatto da": ["Aldo", "Piero", "Samira"]}


class Quaderno:
    """Cinque campi, tre a tendina, una data messa dal programma, e l'elenco dei lavori: ogni riga aggiunta sposta i numeri."""
    CAMPI = ("Appezzamento", "Lavoro", "Prodotto", "Quantità (kg)", "Fatto da")
    documento, dati = "Desktop/appunti novembre.txt", NOTE.encode()

    def __init__(self):
        self.righe = [("07/09/2026", "Vigna piccola", "Raccolta", "uva bianca", "1850", "Aldo"), ("18/09/2026", "Orto", "Semina", "spinaci", "2", "Samira"), ("24/09/2026", "Frutteto", "Raccolta", "mele", "940", "Aldo")]
        self.vuota()

    def vuota(self):
        self.campi, self.data = dict.fromkeys(self.CAMPI, ""), "01/12/2026"

    def voci(self):
        fuori = [("voce di elenco", f"{n} | " + " | ".join(r), "") for n, r in enumerate(self.righe, 1)]
        for c, v in self.campi.items():
            fuori.append(("menu a tendina" if c in VOCI else "campo di testo", c, (f" (contiene «{v}»)" if v else "") + (f" (si sceglie tra: {', '.join(x for x in VOCI[c] if x != v)})" if c in VOCI else "")))
        return fuori + [("pulsante", "Aggiungi al quaderno", ""), ("pulsante", "Elimina la riga", ""), ("campo di testo", "Data (una data)", f" (contiene «{self.data}»)")]

    def pagina(self):
        return ("Adesso, finestra «Quaderno di campagna - Azienda agricola Verdolini» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: N. | Data | Appezzamento | Lavoro | Prodotto | Kg | Fatto da)\n"
                + "\n".join(f"{i}. {t}: {n}{d}" for i, (t, n, d) in enumerate(self.voci(), 1)))

    def fai(self, azione, a):
        n = int(a.get("numero") or 0)
        nome = self.voci()[n - 1][1] if 0 < n <= len(self.voci()) else str(a.get("nome") or "").split(": ")[-1]
        if azione == "schermo_scrivi_testo":
            t = str(a.get("testo"))
            if nome.startswith("Data"):
                self.data = t
            else:
                c = next((c for c in self.CAMPI if nome.startswith(c)), None)
                if not c or c in VOCI and t not in VOCI[c]:
                    return f"NON SCRITTO: in «{nome}» non c'e' «{t}».\n\n{self.pagina()}"
                self.campi[c] = t
            return f"Scritto. (CONTROLLO: il campo «{nome}» ora contiene «{t}».)\n\n{self.pagina()}"
        if azione == "schermo_clicca_elemento" and nome == "Aggiungi al quaderno":
            if manca := [c for c, v in self.campi.items() if not v]:
                return f"Cliccato «{nome}». (CONTROLLO: il programma ha risposto «Da sistemare: {', '.join(manca)}.». Aveva solo «OK», e l'ho gia' chiuso.)\n\n{self.pagina()}"
            FATTI.append((self.data, *self.campi.values()))
            self.righe.append(FATTI[-1])
            self.vuota()
            return f"Cliccato «{nome}». (CONTROLLO: il campo «Quantità (kg)» ora e' vuoto; il campo «Prodotto» ora e' vuoto.)\n\n{self.pagina()}"
        return self.pagina()

    def file(self, a):
        if a.get("azione") == "leggi":
            return {"ok": True, "nome": self.documento.split("/")[-1], "dove": self.documento, "dati": base64.b64encode(self.dati).decode()}
        return {"ok": False, "errore": "Non ho trovato niente."}


def passi(*valori, preme=True):
    """Come la scriveva l'AI: con un clic e un testo sulle tendine."""
    fila = [{"fai": "scrivi", "nome": n, "testo": t} for n, t in zip(("Appezzamento", "Lavoro", "Prodotto", "Quantità (kg)", "Fatto da"), valori)]
    return [("pc_passi", {"dove": "schermo", "passi": fila + ([{"fai": "clicca", "nome": "Aggiungi al quaderno"}] if preme else [])})]


def detti(volte):
    return [str(m["content"]) for m in volte[-1] if m["role"] == "tool"]


GUARDA, LEGGE = [("pc_elementi", {})], [("pc_file_leggi", {"azione": "leggi", "file": "Desktop/appunti novembre.txt"})]
ORTO, MELE = passi("Orto", "Semina", "spinaci", "2", "Samira"), passi("Frutteto", "Raccolta", "mele", "50", "Aldo")

# ---- 1. come nella prova con l'AI vera: righe inventate copiando quelle che c'erano, e «non manca nulla»
r, v = jack(Quaderno(), CHIESTO, GUARDA, LEGGE, ORTO, MELE, "L'obiettivo è già completato. Non manca nulla.")
ver(FATTI == GIUSTE, "le cinque righe giuste e nessun'altra, anche se l'AI ne inventa due e poi si ferma", FATTI)
fermi = [d for d in detti(v) if "NON PREMUTO" in d]
ver(any("«spinaci»" in d and "«fave»" in d for d in fermi), "«spinaci»: gli dice che la riga dice «fave»", fermi)
ver(any("«mele»" in d for d in fermi), "e «mele» non passa", fermi)
ver("Elimina" not in str(ARRIVATI) and len(v) <= 8, "senza cancellare niente, e con poche domande", len(v))

# ---- 2. le chiamate sono pronte appena ha davanti tutti e due, e l'AI le fa in una volta
finto = Quaderno()
r, v = jack(finto, CHIESTO, GUARDA, LEGGE, "Non manca nulla.")
pronte = next((d for d in detti(v) if "li ho messi insieme io" in d), "")
ver(FATTI == GIUSTE, "l'AI non ne fa neanche una: le fa l'app, tutte", FATTI)
ver(pronte.count("pc_passi con {") == 5 and "NON FATTO" in pronte.split("Queste no")[-1], "cinque pronte, e quella non fatta fra i «queste no»", pronte[-600:])
ver(len(v) <= 5, "in tutto quattro o cinque domande all'AI", len(v))
tutte = [("pc_passi", json.loads(x.split("pc_passi con ", 1)[1])) for x in pronte.splitlines() if "pc_passi con {" in x]
r, v = jack(Quaderno(), CHIESTO, GUARDA, LEGGE, tutte, "Ho riportato i cinque lavori fatti a novembre; quello del 14 non l'ho messo perché non è stato fatto.")
ver(FATTI == GIUSTE and len(v) == 4, "tutte in un messaggio: quattro domande in tutto, e nessuna doppia", (len(v), FATTI))
ver("non l'ho messo" in r["reply"] and "Attenzione" not in r["reply"], "e la risposta resta la sua", r["reply"])
r, v = jack(Quaderno(), CHIESTO, GUARDA, LEGGE, *[[t] for t in tutte], "Fatto.")
ver(FATTI == GIUSTE, "una alla volta", FATTI)

# ---- 3. ne ha messa una lei, a modo suo: l'app aggiunge solo le altre
r, v = jack(Quaderno(), CHIESTO, GUARDA, LEGGE, passi("Oliveto", "Raccolta", "olive", "480", "Piero"), "Fatto.")
ver(sorted(FATTI) == sorted(GIUSTE), "la prima gia' messa non si mette due volte", FATTI)
r, v = jack(Quaderno(), CHIESTO, GUARDA, LEGGE, tutte[:1], tutte[:1], "Fatto.")
ver(FATTI == GIUSTE, "e la stessa chiamata due volte nemmeno", FATTI)

# ---- 4. quella non fatta
r, v = jack(Quaderno(), CHIESTO, GUARDA, LEGGE, passi("Frutteto", "Trattamento", "poltiglia bordolese", "6", "Aldo"), "Fatto.")
ver(FATTI == GIUSTE, "il 14 novembre pioveva: non ci finisce", FATTI)

# ---- 5. ne vuole solo alcune: l'app le prepara, e non ne aggiunge da sola
r, v = jack(Quaderno(), CHIESTO.replace("Quelli che poi non abbiamo fatto non li mettere.", "Solo quelli di Piero."), GUARDA, LEGGE, tutte[:1], tutte[4:], "Ho messo i due lavori di Piero.")
ver(FATTI == [GIUSTE[0], GIUSTE[4]], "«solo quelli di Piero»: due", FATTI)
r, v = jack(Quaderno(), CHIESTO.replace("Quelli che poi non abbiamo fatto non li mettere.", "Quelli dell'orto non li mettere."), GUARDA, LEGGE, "Dimmi se vanno bene tutti gli altri.")
ver(FATTI == [], "«quelli dell'orto non li mettere»: decide l'AI", FATTI)

# ---- 6. gli appunti non li aveva letti: li legge l'app, e le chiamate arrivano insieme
r, v = jack(Quaderno(), CHIESTO, GUARDA, ORTO, "Non manca nulla.")
ver(FATTI == GIUSTE, "scrive prima di leggere: letti dall'app, e le righe finiscono giuste", FATTI)

# ---- 7. da un foglio Excel, coi nomi delle colonne
w = Workbook()
for x in (["Data", "Appezzamento", "Lavoro", "Prodotto", "Kg", "Fatto da"], [datetime.datetime(2026, 11, 3), "oliveto", "Raccolta", "olive", 480, "Piero"], [datetime.datetime(2026, 11, 28), "Vigna piccola", "trattamento", "zolfo", 3.5, "Piero"]):
    w.active.append(x)
buf = io.BytesIO()
w.save(buf)


class DaExcel(Quaderno):
    documento, dati = "Documenti/lavori novembre.xlsx", buf.getvalue()


r, v = jack(DaExcel(), "I lavori sono scritti in «lavori novembre.xlsx», nei documenti: inseriscili tutti nel quaderno di campagna, che è già aperto.", GUARDA,
            [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/lavori novembre.xlsx"})], "Fatto.")
ver(FATTI == [GIUSTE[0], GIUSTE[4]], "dal foglio: colonne e campi con lo stesso nome", FATTI)

# ---- le regole, su altri moduli
def modulo(*campi, bottone="Aggiungi"):
    s = {"pc_id": "p"}
    righe = [f"{i}. {'menu a tendina' if isinstance(c, tuple) else 'campo di testo'}: {c[0] if isinstance(c, tuple) else c}" + (f" (si sceglie tra: {c[1]})" if isinstance(c, tuple) else "") for i, c in enumerate(campi, 1)]
    E.segna(s, "p", "schermo_elementi", {}, {"ok": True, "testo": "Adesso, finestra «Prova» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join([*righe, f"{len(righe) + 1}. pulsante: {bottone}"])})
    return D._campi(s, s["elenco_davanti"]), s["elenchi_pc"][s["elenco_davanti"]], s


def legge(testo, *campi, documento="note.txt"):
    c, e, _s = modulo(*campi)
    return [(list(r["campi"].get(x["nome"], "?") for x in c), r["manca"], r["no"]) for r in D.leggi(testo, documento, c, e, OGGI)]


ORE = ("Data", ("Cliente", "Bar Sole, Studio Blu, Panificio Rosa"), "Ore", "Lavoro fatto")
ver(legge("Ore di dicembre 2026\nmer 2 - Bar Sole 3 ore, cambiato il quadro\ngio 3 - Studio Blu 1,5 ore, prese nuove\nven 4: panificio Rosa, 2 ore, lampade esterne", *ORE)
    == [(["02/12/2026", "Bar Sole", "3", "cambiato il quadro"], [], False), (["03/12/2026", "Studio Blu", "1,5", "prese nuove"], [], False), (["04/12/2026", "Panificio Rosa", "2", "lampade esterne"], [], False)], "le ore dai clienti",
    legge("Ore di dicembre 2026\nmer 2 - Bar Sole 3 ore, cambiato il quadro\ngio 3 - Studio Blu 1,5 ore, prese nuove\nven 4: panificio Rosa, 2 ore, lampade esterne", *ORE))
SPESE = ("Data", ("Categoria", "Benzina, Cancelleria, Pranzi, Telefono"), "Importo (€)", "Note")
ver([x[0][:3] for x in legge("spese\n02/12/2026 benzina 45,50 €\n05/12/2026 pranzo col fornitore € 28\n09/12/2026 cancelleria 12 euro, penne e risme", *SPESE)] == [["02/12/2026", "Benzina", "45,50"], ["05/12/2026", "Pranzi", "28"], ["09/12/2026", "Cancelleria", "12"]],
    "le spese, con «pranzo» per «Pranzi» e l'euro davanti o dietro", legge("spese\n02/12/2026 benzina 45,50 €\n05/12/2026 pranzo col fornitore € 28\n09/12/2026 cancelleria 12 euro, penne e risme", *SPESE))
VISITE = ("Data", "Ora", ("Medico", "Anna Bianchi, Ugo Neri"), "Paziente")
ver(legge("visite di gennaio 2027\nlun 11 ore 9:30 Marta Verdolini (Neri)\nmar 12 alle 16 Pino Rosa (Bianchi)", *VISITE)
    == [(["11/01/2027", "09:30", "Ugo Neri", "Marta Verdolini"], [], False), (["12/01/2027", "16:00", "Anna Bianchi", "Pino Rosa"], [], False)], "ora, medico detto col cognome, paziente",
    legge("visite di gennaio 2027\nlun 11 ore 9:30 Marta Verdolini (Neri)\nmar 12 alle 16 Pino Rosa (Bianchi)", *VISITE))
# nel dubbio i puntini, o niente
ver(legge("Novembre 2026\nmar 3 - oliveto o orto, raccolta olive, 480 kg (Piero)\nlun 9 - orto, semina fave, 4 kg (Samira)\nmar 10 - orto, semina ceci, 5 kg (Aldo)", "Data", *[(k, ", ".join(VOCI[k])) for k in VOCI], "Prodotto", "Quantità (kg)")[0][1][0] == "Appezzamento",
    "«oliveto o orto»: quale dei due non si sa", legge("Novembre 2026\nmar 3 - oliveto o orto, raccolta olive, 480 kg (Piero)\nlun 9 - orto, semina fave, 4 kg (Samira)\nmar 10 - orto, semina ceci, 5 kg (Aldo)", "Data", *[(k, ", ".join(VOCI[k])) for k in VOCI], "Prodotto", "Quantità (kg)"))
Q = [(k, ", ".join(VOCI[k])) for k in VOCI]
for testo, perche in (("Novembre 2026\nmar 3 - oliveto, raccolta olive, 4 q (Piero)\nmer 4 - orto, semina fave, 3 q (Aldo)", "quintali in un campo coi chili"), ("Novembre 2026\nmar 3 - passata col trattore nell'orto, 3 kg (Piero)", "«trattore» non e' un trattamento"),
                      ("comprare il pane\nchiamare Aldo\npagare la bolletta da 480 kg", "una lista di cose da fare"), ("", "niente"), ("mar 3 - oliveto, raccolta olive, 480 kg (Piero)", "il giorno senza il mese")):
    fuori = legge(testo, "Data", *Q, "Prodotto", "Quantità (kg)", documento="note.txt")
    ver(not any(not m for _c, m, _n in fuori), f"non si inventa: {perche}", fuori)
ver(D._radici("concimata") & D._radici("concimazione") and D._radici("potato") & D._radici("potatura") and D._radici("arato") & D._radici("aratura") and D._radici("seminate") & D._radici("semina") and not D._radici("trattore") & D._radici("trattamento")
    and not D._radici("semi") & D._radici("semina"), "le parole della stessa famiglia")
for strano in (None, 3, "", "riportali"):
    D.nota({}, strano), D.righe({}, strano), D.sbagliati({}, "pc_clicca_elemento", {}, strano), D.mancano({}, None, strano), D.gia_messa({}, strano), D.prima({}, "x", None), D.segna({}, None, "x")
t0 = time.time()
c, e, _s = modulo("Data", *Q, "Prodotto", "Quantità (kg)")
for testo in ("mar 3 - " * 800, "a, " * 3000, "1 kg " * 2000, "\n".join(f"mar {i % 28 + 1} - orto, semina fave numero {i}, 4 kg (Aldo)" for i in range(400)), "(" * 6000, "concimata " * 700, "9" * 6000, "12:30 " * 1500):
    D.leggi("Novembre 2026\n" + testo, "note.txt", c, e, OGGI)
ver(time.time() - t0 < 4, "svelta coi testi grandi", f"{time.time() - t0:.1f} s")
esci()
