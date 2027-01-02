"""«I lavori li ho segnati in «appunti novembre»: riportali nel programma» (app/dagli_appunti.py). Dati inventati, AI finta, programma finto.

    python tests/test_dagli_appunti.py
"""
import base64
import datetime
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import ARRIVATI, FATTI, esci, jack, ver, visti  # noqa: E402
from app import ai_router as R, dagli_appunti as A  # noqa: E402

G, OGGI = datetime.date, datetime.date(2026, 12, 25)
for detto, voglio, altrove in (("copia nel programma le letture che ho scritto in letture.txt", "letture.txt", True), ("le trovi nell'elenco soci.xlsx, inseriscile nel gestionale", "soci.xlsx", True), ("prendi i nomi da soci 2027.csv e mettili nel modulo del sito", "soci 2027.csv", True),
                               ("copia questi nomi in «soci.xlsx»: Rossi, Bianchi", "", False), ("riportali in soci.xlsx, i nomi sono scritti in «appunti»", "appunti", False), ("aggiungi al listino.xlsx la piega a 22 euro", "", False),
                               ("prendi i nomi da «soci.xlsx» e aggiungi una colonna col telefono", "soci.xlsx", False)):
    ver(A.fonte(detto) == voglio and A.e_la_fonte(detto) == altrove, f"da dove si prende: «{detto[:60]}»", (A.fonte(detto), A.e_la_fonte(detto)))
NOTE = ("Lavori di novembre 2026\n\nmar 3 - oliveto, raccolta delle olive, 480 kg (Piero)\nlun 9 - vigna grande, concimata con lo stallatico, 250 kg (Samira)\nsab 14 - frutteto, trattamento con la poltiglia bordolese, 6 kg (Aldo) --> NON FATTO, pioveva\n"
        "mar 17 - frutteto, trattamento con la poltiglia bordolese, 7 kg (Aldo)\nsab 21 - orto, seminate le fave, 4 kg (Samira)\nsab 28 - vigna piccola, trattamento con lo zolfo, 3,5 kg (Piero)\n")
CHIESTO = ("Devo mettermi in pari col quaderno di campagna. I lavori di novembre me li sono segnati in «appunti novembre», sul desktop: riportali nel programma, che è già aperto. Quelli che poi non abbiamo fatto non li mettere.")


class Quaderno:
    """Il programma: cinque campi, una data messa da lui, e l'elenco dei lavori."""
    CAMPI = ("Appezzamento", "Lavoro", "Prodotto", "Quantità (kg)", "Fatto da")

    def __init__(self, trovato=True):
        self.righe = [("07/09/2026", "Vigna piccola", "Raccolta", "uva bianca", "1850", "Aldo"), ("15/09/2026", "Vigna grande", "Raccolta", "uva nera", "3200", "Piero")]
        self.trovato = trovato
        self.vuota()

    def vuota(self):
        self.campi, self.data = dict.fromkeys(self.CAMPI, ""), "01/12/2026"

    def pagina(self):
        voci = [f"voce di elenco: {n} | " + " | ".join(r) for n, r in enumerate(self.righe, 1)]
        voci += [("menu a tendina: " if c in ("Appezzamento", "Lavoro", "Fatto da") else "campo di testo: ") + c + (f" (contiene «{v}»)" if v else "") for c, v in self.campi.items()]
        voci += ["pulsante: Aggiungi al quaderno", "pulsante: Elimina la riga", f"campo di testo: Data (una data) (contiene «{self.data}»)"]
        return ("Adesso, finestra «Quaderno di campagna - Azienda agricola Verdolini» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: N. | Data | Appezzamento | Lavoro | Prodotto | Kg | Fatto da)\n"
                + "\n".join(f"{i}. {v}" for i, v in enumerate(voci, 1)))

    def fai(self, azione, a):
        nome = str(a.get("nome") or "").split(": ")[-1]
        if azione == "schermo_scrivi_testo":
            if nome.startswith("Data"):
                self.data = str(a.get("testo"))
            else:
                self.campi[next(c for c in self.CAMPI if nome.startswith(c))] = str(a.get("testo"))
            return f"Scritto. (CONTROLLO: il campo «{nome}» ora contiene «{a.get('testo')}».)\n\n{self.pagina()}"
        if azione == "schermo_clicca_elemento" and nome == "Aggiungi al quaderno":
            FATTI.append((self.data, *self.campi.values()))
            self.righe.append(FATTI[-1])
            self.vuota()
            return f"Cliccato «{nome}». (CONTROLLO: il campo «Prodotto» ora e' vuoto.)\n\n{self.pagina()}"
        return self.pagina()

    def file(self, a):
        if a.get("azione") == "leggi" and self.trovato:
            return {"ok": True, "nome": "appunti novembre.txt", "dove": "Desktop/appunti novembre.txt", "dati": base64.b64encode(NOTE.encode()).decode()}
        return {"ok": False, "errore": "Non ho trovato «appunti novembre»."}


def riga(*valori, data=""):
    return [("pc_passi", {"dove": "schermo", "passi": [*({"fai": "scrivi", "nome": c, "testo": v} for c, v in zip(Quaderno.CAMPI, valori)), *([{"fai": "scrivi", "nome": "Data (una data)", "testo": data}] if data else []),
                                                       {"fai": "clicca", "nome": "Aggiungi al quaderno"}]})]


R1, R2 = ("Oliveto", "Raccolta", "olive", "480", "Piero"), ("Vigna grande", "Concimazione", "stallatico", "250", "Samira")
R3, R4, R5 = ("Frutteto", "Trattamento", "poltiglia bordolese", "7", "Aldo"), ("Orto", "Semina", "fave", "4", "Samira"), ("Vigna piccola", "Trattamento", "zolfo", "3,5", "Piero")
VECCHIA = ("Vigna piccola", "Raccolta", "uva bianca", "1850", "Aldo")
GUARDA = [("pc_elementi", {})]

# ------------------------------------------------------------------ la richiesta intera, come nella misura
r, v = jack(Quaderno(), CHIESTO, GUARDA, riga(*VECCHIA), riga(*R1), riga(*R2), riga(*R3), riga(*R4), riga(*R5), "Fatto: ho riportato i cinque lavori di novembre.")
ver([f[0] for f in FATTI] == ["03/11/2026", "09/11/2026", "17/11/2026", "21/11/2026", "28/11/2026"], "ogni lavoro ha il suo giorno, e non quello lasciato dal programma", FATTI)
ver(len(FATTI) == 5 and FATTI[0][1:] == R1 and not any(f[1:] == VECCHIA for f in FATTI), "la riga che c'era gia' non viene aggiunta un'altra volta", FATTI)
ver("mar 3 - oliveto" in visti(v)[0] and not visti(v)[0].startswith("FATTI"), "gli appunti detti per nome li legge l'app, prima di tutto", visti(v)[:3])
_da_solo, FATTI[:], R.documento_detto.subito = R.documento_detto.subito, [], lambda stato: None   # come quando l'app non ha capito da sola quale documento leggere
r, v = jack(Quaderno(), CHIESTO, GUARDA, riga(*VECCHIA), riga(*R1), riga(*R2), riga(*R3), riga(*R4), riga(*R5), "Fatto: ho riportato i cinque lavori di novembre.")
ver(any("NON SCRITTO" in x and "mar 3 - oliveto" in x for x in visti(v)) and len(FATTI) == 5, "o li legge l'app un attimo prima di scrivere", visti(v)[:3])
R.documento_detto.subito = _da_solo
ver(any("La data l'ho messa io" in x and "03/11/2026" in x for x in visti(v)), "e lo dice", visti(v)[-1][:900])
r, v = jack(Quaderno(), CHIESTO, GUARDA, [("pc_file_leggi", {"azione": "leggi", "file": "appunti novembre.txt", "cartella": "Desktop"})], riga(*VECCHIA), riga(*R1, data="3 novembre 2026"), riga(*R2, data="09/11/2026"), "Fatto.", riga(*R3), riga(*R4), riga(*R5), "Fatto: cinque lavori.")
ver(any("lo metteresti due volte" in x for x in visti(v)) and not any(f[1:] == VECCHIA for f in FATTI), "la copia di una riga vecchia si ferma anche dopo aver letto", FATTI)
ver([f[0] for f in FATTI][:2] == ["3 novembre 2026", "09/11/2026"], "se la data l'ha scritta giusta, resta la sua", FATTI)
ver(len(FATTI) == 5 and any("queste non le hai messe" in str(m.get("content")) for m in v[-1]), "«Fatto» dopo due righe su cinque: le altre gliele ricorda", (FATTI, r["reply"]))
ver("NON FATTO" not in "".join(str(m.get("content")) for m in v[-1] if "queste non le hai messe" in str(m.get("content"))), "quella non fatta non la chiede")
r, v = jack(Quaderno(), CHIESTO, GUARDA, [("pc_file_leggi", {"azione": "leggi", "file": "appunti novembre.txt"})], riga(*R1, data="04/11/2026"), riga(*R1, data="04/11/2026"), "Ho messo il primo.", "Ho messo il primo.")
ver(any("NON PREMUTO" in x and "mar 3 - oliveto" in x for x in visti(v)) and FATTI[0][0] == "04/11/2026", "una data scritta dall'AI, e diversa: la ferma una volta, poi decide lei", (FATTI, visti(v)[-1][:500]))
r, v = jack(Quaderno(trovato=False), CHIESTO, GUARDA, riga(*R1), "Non trovo gli appunti: me li mandi?")
ver(not FATTI and any("Prima trovalo e leggilo" in x for x in visti(v)), "se il documento non si trova, non scrive niente e lo dice", (FATTI, visti(v)[-1][:500]))
r, v = jack(Quaderno(), "Aggiungi al quaderno di campagna: vigna piccola, raccolta, uva bianca, 1850 kg, Aldo.", GUARDA, riga(*VECCHIA), "Fatto.")
ver(len(FATTI) == 1, "se l'ha detto l'utente, anche una riga uguale si aggiunge", (FATTI, visti(v)[-1][:500]))

# ------------------------------------------------------------------ che giorno e' quella riga
r = NOTE.splitlines()
ver([A.data_della_riga(r, i, "appunti novembre.txt", OGGI) for i in (2, 3, 7)] == [(G(2026, 11, 3), True), (G(2026, 11, 9), True), (G(2026, 11, 28), True)], "«mar 3» e' martedi' 3, col mese e l'anno del titolo")
for righe, i, nome, atteso in (
        (["3/11 oliveto"], 0, "", G(2026, 11, 3)), (["3 nov oliveto"], 0, "", G(2026, 11, 3)), (["03/11/2026 oliveto"], 0, "", G(2026, 11, 3)), (["Novembre", "3: olive", "9: vigna", "14: orto"], 2, "", G(2026, 11, 9)), (["Mar 3 - olive"], 0, "appunti novembre.txt", G(2026, 11, 3)),
        (["oliveto, 480 kg, 3 novembre 2026"], 0, "", G(2026, 11, 3)), (["Mon 9 Nov - vineyard"], 0, "", G(2026, 11, 9)), (["Mo 9.11. Weinberg"], 0, "", G(2026, 11, 9)), (["marzo 2026", "mar 3 - potatura"], 1, "", G(2026, 3, 3)), (["* 12 dicembre: saldo"], 0, "", G(2026, 12, 12)),
        (["1. pane", "2. latte", "3. uova"], 1, "spesa di novembre", None), (["2 kg di pane"], 0, "novembre", None), (["3,5 kg di zolfo"], 0, "novembre", None), (["9:30 riunione"], 0, "novembre", None), (["oliveto"], 0, "novembre", None), (["45 olive"], 0, "novembre", None)):
    ver(A.data_della_riga(righe, i, nome, OGGI)[0] == atteso, f"«{righe[i]}»{' sotto a «' + righe[0] + '»' if i else ''}: {atteso or 'non e’ un giorno'}", A.data_della_riga(righe, i, nome, OGGI))
ver(A.data_della_riga(["novembre 2026", "gio 3 - olive"], 1, "", OGGI)[1] is False, "«gio 3», e quel 3 e' martedi': non e' sicuro")
for dentro, elenco, atteso in (("01/12/2026", {}, "03/11/2026"), ("2026-12-01", {}, "2026-11-03"), ("1.12.2026", {}, "3.11.2026"), ("12/01/2026", {1: ("voce di elenco", "9/24/2026 | x", "")}, "11/03/2026"), ("", {}, "03/11/2026")):
    ver(A._come_quella(G(2026, 11, 3), dentro, elenco) == atteso, f"dove c'era «{dentro}» scrive «{atteso}»", A._come_quella(G(2026, 11, 3), dentro, elenco))

# ------------------------------------------------------------------ dove stanno i dati
for frase, atteso in ((CHIESTO, "appunti novembre"), ("Aggiungi nel gestionale i clienti che trovi nel file «clienti nuovi.xlsx»", "clienti nuovi.xlsx"), ("Copia i dati da «ordini» al programma", "ordini"), ("The orders are listed in \"orders march\": add them to the program", "orders march"),
                      ("Apri «appunti» e dimmi che c'è scritto", ""), ("Metti nel programma la nota «chiamare Rita»", ""), ("Scrivi «ciao» nel campo note", ""), ("", ""), (None, "")):
    ver(A.fonte(frase) == atteso, f"«{str(frase)[:50]}» -> {atteso or 'niente'}", A.fonte(frase))
t0 = time.process_time()
for x in ("segnati in " * 9_000, "«" * 9_000, "metti " * 9_000, "scritto " + "a" * 9_000, "in «" + "x" * 9_000):
    A.fonte(x)
righe = ["mar 3 " + "- " * 400] * 400
A.data_della_riga(righe, 399, "novembre " * 200, OGGI)
A.data_della_riga(["9" * 400, "a" * 400, "novembre " * 80] * 100, 299, "", OGGI)
A._riga_di({"documenti_letti": {str(i): "\n".join(["oliveto 480 raccolta " * 20] * 400) for i in range(6)}}, {"a": "Oliveto", "b": "480", "c": "Raccolta"})
ver(time.process_time() - t0 < 3, "testi enormi: resta veloce", time.process_time() - t0)
s = {"documenti_letti": {"x": NOTE}, "righe_riportate": {"x": {2, 3, 5, 6, 7}}}
ver(A.restano(s, "Fatto", CHIESTO) == "" and "sab 28" in A.restano({**s, "righe_riportate": {"x": {2, 3, 5, 6}}}, "Fatto", CHIESTO), "messe tutte non dice niente, una dimenticata si'")
ver(A.restano({**s, "righe_riportate": {"x": {2, 3, 5, 6}}}, "Non ho messo «sab 28 - vigna piccola, trattamento con lo zolfo»: mancava il nome", CHIESTO) == "", "se l'ha gia' detto nella risposta, va bene")

esci()
