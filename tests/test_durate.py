"""«Tre quarti d'ora» in minuti (durate.py), e la riga che c'e' gia' si apre e si cambia (gia_in_elenco.py). Nomi di fantasia."""
import json
import re
import time

import casa_finta as H  # noqa: I001 - per prima: vuota le chiavi
from app import durate as D, elenco_visto as E, gia_in_elenco as G

ver = H.ver
for testo, minuti in (("Una partita dura tre quarti d'ora", [45]), ("un quarto d'ora", [15]), ("mezz’ora", [30]), ("ci vuole un'ora e mezza", [90]), ("un'ora e un quarto", [75]), ("due ore e tre quarti", [165]), ("due ore", [120]), ("venti minuti a partita", [20]),
                      ("2 ore e 10 minuti", [130]), ("dai 7 anni", []), ("alle ore 9", []), ("da 45 min a 60 min", [45, 60]), ("l'ora di pranzo", [])):
    ver([v for _t, v in D.trova(testo)] == minuti, f"«{testo}» = {minuti}", D.trova(testo))
CARTE = {"Documenti/lettera.docx": "Care ragazze,\nLe Isole Blu. Si gioca da 2 a 5. Una partita dura tre quarti d'ora. C'è tutto.\nIl Mulino Storto. È solo per due, un quarto d'ora.\nLa Gara. Dura da mezz'ora a un'ora.\nUn abbraccio"}
S = {"Titolo": "Le Isole Blu", "Giocatori, minimo": "2", "Durata (minuti)": "15", "Note": ""}
fatte = D.correggi(S, CARTE)
ver(S["Durata (minuti)"] == "45" and len(fatte) == 1, "quindici diventa quarantacinque", (S, fatte))
for scheda, perche in (({"Titolo": "Il Mulino Storto", "Durata (minuti)": "15"}, "gia' giusta"), ({"Titolo": "La Gara", "Durata (minuti)": "30"}, "due durate nella riga"), ({"Titolo": "Un altro", "Durata (minuti)": "10"}, "nel documento non c'e'"),
                       ({"Titolo": "Le Isole Blu", "Avviso (minuti)": "15"}, "un'altra cosa in minuti"), ({"Titolo": "Le Isole Blu", "Durata (ore)": "1"}, "non sono minuti")):
    prima = dict(scheda)
    ver(D.correggi(scheda, CARTE) == [] and scheda == prima, f"non si tocca: {perche}", scheda)
passi = [{"fai": "scrivi", "nome": "Titolo", "testo": "Le Isole Blu"}, {"fai": "scrivi", "nome": "Durata (minuti)", "testo": "15"}, {"fai": "clicca", "nome": "Salva"}]
ver(len(D.nei_passi(passi, CARTE)) == 1 and passi[1]["testo"] == "45", "anche dentro una fila di gesti", passi)

# ---- la riga che c'e' gia'
ELENCO = ("Finestra «Catalogo giochi». Per cliccare usa pc_clicca_elemento con numero e nome.\n(Tabella, colonne: N. | Titolo | Scaffale | Copie)\n1. voce di elenco: 1 | Il Faro | A | 1\n2. voce di elenco: 2 | Pirati allegri | B | 1 (scelta) [cursore qui]\n"
          "3. pulsante: Nuovo gioco...\n4. pulsante: Apri scheda...\n5. pulsante: Elimina")


def vista(testo):
    s = {"pc_id": "PC1"}
    E.segna(s, "PC1", "schermo_elementi", {}, {"ok": True, "testo": testo})
    return s


s = vista(ELENCO)
el = E._elenco(s, "pc_clicca_elemento", {})
d = G.detto([({"Titolo": "Pirati allegri"}, "2 | Pirati allegri | B | 1")], lambda r: r["Titolo"], el)
m = re.search(r"pc_passi con (\{.*\})\)", d)
ver(bool(m) and [(p["numero"], p["nome"]) for p in json.loads(m[1])["passi"]] == [(2, "2 | Pirati allegri | B | 1"), (4, "Apri scheda...")], "la fila per aprire proprio quella scheda", d)
NIENTE = "SENZA EFFETTO. Cliccato «Copie»."
ver("Apri scheda..." in G.come_si_cambia(s, "pc_clicca_elemento", {"numero": 2, "nome": "Copie"}, NIENTE) and G.come_si_cambia(s, "pc_clicca_elemento", {"numero": 2, "nome": "Copie"}, NIENTE) == "", "clicca «Copie» sulla riga e non succede niente: gli dice come si fa, una volta")
for testo, a, esito, perche in ((ELENCO, {"numero": 2}, "Cliccato.", "il clic e' andato"), (ELENCO, {"numero": 4}, NIENTE, "non e' una riga"), (ELENCO.replace("4. pulsante: Apri scheda...\n", ""), {"numero": 2}, NIENTE, "nessun pulsante apre la scheda"),
                                (ELENCO.replace("Apri scheda...", "Apri nuovo file"), {"numero": 2}, NIENTE, "apre un'altra cosa")):
    ver(G.come_si_cambia(vista(testo), "pc_clicca_elemento", a, esito) == "", f"zitto: {perche}", G.come_si_cambia(vista(testo), "pc_clicca_elemento", a, esito))
t0 = time.time()
for lungo in ("un'ora e " * 6000, "tre quarti " * 5000, "venti " * 9000, " " * 40000):
    D.trova(lungo)
    D.correggi({"Titolo": "Le Isole Blu", "Durata (minuti)": "15"}, {"x": lungo})
ver(time.time() - t0 < 3, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")
H.fine()
