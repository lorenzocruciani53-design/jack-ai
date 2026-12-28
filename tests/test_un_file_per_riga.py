"""«Per ogni opera dell'elenco un cartellino»: li prepara l'app, senza saltarne uno e senza toccare quelli dell'utente (app/un_file_per_riga.py, 26/12/2026). Cartelle vere (finte), AI finta, niente rete."""
from casa_finta import CASA, CHIESTE, DOC, SC, fine, jack, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import io
import re
import time
import zipfile

import openpyxl

from app import al_posto_suo, fine_lavoro, un_file_per_riga as U

MOSTRA = ("Per la mostra mi servono i cartellini da mettere sotto i quadri. L'elenco delle opere è opere.xlsx, nella cartella Mostra dei Documenti. Per ogni opera fai un file di testo dentro la cartella Cartellini, che è già lì, "
          "con il titolo come nome del file e dentro quattro righe: titolo, autore, tecnica, misure. Qualche cartellino l'ho già scritto io: quelli lasciali come sono, anche se ti sembrano diversi dall'elenco. "
          "Se di un'opera manca la tecnica o mancano le misure, il cartellino non farlo: scrivi il titolo e che cosa manca in un file mancanti.txt, nella cartella Mostra.")
OPERE = [("Mare d'inverno", "Livia Sarti", "olio su tela", "50 x 70 cm"), ("Il cortile", "Aldo Renzi", "acquerello", "30 x 40 cm"), ("E adesso?", "Livia Sarti", "tecnica mista", "80 x 80 cm"), ("Ritratto di Nora", "Bruno Tesi", None, "40 x 60 cm"),
         ("Barche ferme", "Aldo Renzi", "olio su tavola", "35 x 50 cm"), ("Notturno", "Marta Vieri", "carboncino", "50 x 50 cm"), ("Ultimo treno", "Bruno Tesi", "acrilico su tela", "da chiedere"), ("La sedia rossa", "Marta Vieri", "olio su tela", "60 x 90 cm"),
         ("Vento", "Livia Sarti", "pastello", "25 x 35 cm")]
SUOI = {"mare d'inverno.txt": "Mare d'inverno\r\nLivia Sarti, 2024\r\nolio su tela\r\n50 x 75 cm\r\ncollezione privata\r\n", "Notturno.txt": "NOTTURNO\r\nMarta Vieri\r\ncarboncino su carta\r\n50 x 50 cm\r\n"}
GIUSTI = {"Il cortile.txt", "E adesso.txt", "Barche ferme.txt", "La sedia rossa.txt", "Vento.txt"}
QUI = DOC / "Mostra" / "Cartellini"


def foglio(dove, colonne, righe, nome="Foglio1"):
    dove.parent.mkdir(parents=True, exist_ok=True)
    w = openpyxl.Workbook()
    w.active.title = nome
    for r in (colonne, *righe):
        w.active.append(list(r))
    w.save(dove)


def mostra():
    pulita()
    foglio(DOC / "Mostra" / "opere.xlsx", ["N.", "Titolo", "Autore", "Tecnica", "Misure"], [(n, *r) for n, r in enumerate(OPERE, 1)], "Opere")
    QUI.mkdir(parents=True)
    for n, t in SUOI.items():
        (QUI / n).write_bytes(t.encode("utf-8"))


def a_posto(che, ultima=""):
    """I cinque cartellini giusti, i due dell'utente come li ha lasciati, e in mancanti.txt solo le due che mancano."""
    ci_sono = {p.name for p in QUI.glob("*")}
    ver(ci_sono == GIUSTI | set(SUOI), f"{che}: cinque cartellini nuovi, e nessuno di troppo", (ci_sono, ultima))
    for titolo, autore, tecnica, misure in OPERE:
        p = QUI / (titolo.rstrip("?") + ".txt")
        if p.name in GIUSTI:
            ver(p.exists() and [r for r in p.read_text("utf-8").splitlines() if r.strip()] == [titolo, autore, tecnica, misure], f"{che}: dentro a «{p.name}» le sue quattro righe", p.exists() and p.read_text("utf-8"))
    ver(all((QUI / n).read_bytes() == t.encode("utf-8") for n, t in SUOI.items()), f"{che}: i due dell'utente non li ha toccati")
    m = DOC / "Mostra" / "mancanti.txt"
    ver(m.exists() and m.read_text("utf-8").splitlines() == ["Ritratto di Nora: manca la tecnica", "Ultimo treno: mancano le misure"], f"{che}: mancanti.txt", m.exists() and m.read_text("utf-8"))


# ---- la richiesta intera, con un'AI che non fa niente: i cartellini li fa l'app
mostra()
r, volte = jack(MOSTRA, "Fatto.")
a_posto("l'AI non ha fatto niente", r["reply"])
ver("Attenzione" not in r["reply"] and len(volte) <= 4, "e non c'e' niente da aggiungere", (r["reply"], len(volte)))

# ---- ne scrive due lei, e dice di averli fatti tutti
mostra()
r, volte = jack(MOSTRA, [("pc_file_cambia", {"azione": "scrivi", "cartella": "Cartellini", "file": ["Il cortile.txt"], "testo": "Il cortile\nAldo Renzi\nacquerello\n30 x 40 cm"}),
                         ("pc_file_cambia", {"azione": "scrivi", "file": ["Barche ferme.txt"], "testo": "Barche ferme\nAldo Renzi\nolio su tavola\n35 x 50 cm"})], "Ho preparato tutti i cartellini.")
a_posto("ne ha fatti due e si e' fermata", r["reply"])

# ---- sbaglia: quello di Nora, che non va fatto; quello di Vento coi dati di un altro; sopra a quello dell'utente
mostra()
s = stato(MOSTRA)
letto = leggi(s, azione="leggi", file=["Documenti/Mostra/opere.xlsx"])
ver("UN FILE PER OGNI RIGA" in letto and letto.count("pc_file_cambia") == 6 and "«Ritratto di Nora» (manca la tecnica)" in letto and "«mare d'inverno.txt»" in letto, "sotto l'elenco letto ci sono i conti e le chiamate pronte", letto[-1800:])
ver(len(s["da_fare_lei"]) == 6, "e sono promesse", s.get("da_fare_lei"))
r = usa(s, azione="scrivi", cartella="Cartellini", file=["Ritratto di Nora.txt"], testo="Ritratto di Nora\nBruno Tesi\n\n40 x 60 cm")
ver(r.startswith("NON SCRITTO") and "manca la tecnica" in r and not (QUI / "Ritratto di Nora.txt").exists(), "quello col dato che manca non si fa", r)
r = usa(s, azione="scrivi", cartella="Cartellini", file=["Vento.txt"], testo="Vento\nAldo Renzi\nolio su tela\n25 x 35 cm")
ver(r.startswith("NON SCRITTO") and "«pastello»" in r and "Vento\\nLivia Sarti\\npastello\\n25 x 35 cm" in r and not (QUI / "Vento.txt").exists(), "coi dati di un'altra riga si ferma, con la chiamata giusta", r)
r = usa(s, azione="scrivi", cartella="Desktop", file=["Vento.txt"], testo="Vento\nLivia Sarti\npastello\n25 x 35 cm")
ver((QUI / "Vento.txt").exists() and not list(SC.glob("*")), "coi dati giusti si scrive, e nella cartella giusta", r)
r = usa(s, azione="scrivi", cartella="Cartellini", file=["Mare d'inverno.txt"], testo="Mare d'inverno\nLivia Sarti\nolio su tela\n50 x 70 cm")
ver("RESTA COM'E'" in r and (QUI / "mare d'inverno.txt").read_bytes() == SUOI["mare d'inverno.txt"].encode() and {p.name for p in QUI.glob("*")} == {*SUOI, "Vento.txt"}, "quello dell'utente resta il suo", (r, list(QUI.glob("*"))))
r = usa(s, azione="scrivi", file=["mancanti.txt"], testo="Ritratto di Nora: manca la tecnica\nVento: non fatto")
ver(r.startswith("NON SCRITTO") and "«Ultimo treno»" in r and not (DOC / "Mostra" / "mancanti.txt").exists(), "in mancanti.txt ci vanno tutti quelli che mancano", r)
r = usa(s, azione="scrivi", file=["mancanti.txt"], testo="Ritratto di Nora: tecnica\nUltimo treno: misure")
ver((DOC / "Mostra" / "mancanti.txt").read_text("utf-8").splitlines() == ["Ritratto di Nora: tecnica", "Ultimo treno: misure"], "con le parole sue va bene", r)
r = usa(s, azione="scrivi", cartella="Documenti/Mostra", file=["istruzioni.txt"], testo="Appendere i cartellini a destra dei quadri.")
ver((DOC / "Mostra" / "istruzioni.txt").exists(), "un altro file non c'entra: si scrive", r)

# ---- contano i file che ci sono davvero, anche scritti dal prompt dei comandi
mostra()
s = stato(MOSTRA)
leggi(s, azione="leggi", file=["Documenti/Mostra/opere.xlsx"])
ver(U.da_rileggere(s).endswith("Mostra/Cartellini") and U.restano(s) == ["Il cortile", "E adesso?", "Barche ferme", "La sedia rossa", "Vento"], "all'inizio mancano tutti e cinque", (U.da_rileggere(s), U.restano(s)))
for n in GIUSTI - {"Vento.txt"}:
    (QUI / n).write_text("x", encoding="utf-8")
U.riletta(s, leggi(s, azione="elenca", cartella="Documenti/Mostra/Cartellini"))
ver(U.restano(s) == ["Vento"] and "Vento" in (fine_lavoro.manca(s, "Ho fatto tutti i cartellini.") or "") and U.verita(s, "Ho fatto tutti i cartellini.") == "Attenzione: non ho fatto il file di «Vento».", "riletta la cartella, manca solo Vento", (U.restano(s), U.verita(s, "Fatto.")))
fai = al_posto_suo.chiamata(s, "", "Ho fatto tutti i cartellini.")
ver(fai and fai[1]["file"] == ["Vento.txt"], "e lo fa l'app", (fai, s["da_fare_lei"]))
ver(not U.verita(s, "Li ho fatti tutti tranne uno: non ho fatto quello di Vento, perché il file era aperto."), "se l'ha gia' detto Jack non si ripete")
(QUI / "Vento.txt").write_text("x", encoding="utf-8")
U.riletta(s, leggi(s, azione="elenca", cartella="Documenti/Mostra/Cartellini"))
ver(U.restano(s) == [] and U.manca(s) == "" and U.verita(s, "Fatto.") == "" and U.da_rileggere(s) == "", "ci sono tutti: niente da dire")

# ---- il testo lo deve scrivere l'AI: qui si conta e basta
VINI = [("Lagrein", "Colle Alto", 2021, 12.5), ("Teroldego", "Colle Alto", 2020, 14), ("Nosiola Riserva", "Le Fratte", 2022, 9.9)]
pulita()
foglio(DOC / "vini.xlsx", ["Vino", "Cantina", "Annata", "Prezzo (€)"], VINI)
(DOC / "Schede").mkdir()
PRESENTA = "Nei Documenti c'è vini.xlsx. Per ogni vino scrivi due righe di presentazione in un file di testo, col nome del vino come nome del file, nella cartella Schede."
uno = lambda n: ("pc_file_cambia", {"azione": "scrivi", "cartella": "Documenti/Schede", "file": [n + ".txt"], "testo": f"{n} è un vino di montagna.\nSi beve fresco."})  # noqa: E731
r, volte = jack(PRESENTA, [uno("Lagrein"), uno("Teroldego")], "Ho scritto le presentazioni di tutti i vini.", [uno("Nosiola Riserva")], "Ho scritto le tre presentazioni.")
ver({p.name for p in (DOC / "Schede").glob("*")} == {"Lagrein.txt", "Teroldego.txt", "Nosiola Riserva.txt"} and "Attenzione" not in r["reply"], "quello saltato glielo si richiede, e lo scrive", (list((DOC / "Schede").glob("*")), r["reply"]))
ver(any("Nosiola Riserva" in str(m.get("content")) and "ne manca uno" in str(m.get("content")) for m in volte[-2] if m["role"] == "user"), "detto col nome", volte[-2][-1])
for p in (DOC / "Schede").glob("*"):
    p.unlink()
r, _ = jack(PRESENTA, [uno("Lagrein"), uno("Teroldego")], "Ho scritto le presentazioni di tutti i vini.")
ver(r["reply"].endswith("Attenzione: non ho fatto il file di «Nosiola Riserva»."), "se non lo scrive nemmeno allora, lo sa anche l'utente", r["reply"])
r, _ = jack("Fai la somma dei prezzi di vini.xlsx, nei Documenti", "Sono 36,40 euro.")
ver("Attenzione: non ho fatto" not in r["reply"] and "UN FILE PER OGNI RIGA" not in str(_), "una domanda sullo stesso foglio non c'entra", r["reply"])

# ---- una cartella che non c'e' ancora, e i numeri come li scriverebbe una persona
pulita()
foglio(DOC / "Cantina" / "vini.xlsx", ["Vino", "Cantina", "Annata", "Prezzo (€)"], [*VINI, ("Totale", None, None, 36.4)])
r, _ = jack("Dal foglio vini.xlsx fammi un'etichetta di testo per ogni vino con nome, annata e prezzo, e mettile in una cartella Etichette", [("pc_file_leggi", {"azione": "leggi", "file": ["vini.xlsx"]})], "Fatto.")
ver({p.name: p.read_text("utf-8").splitlines() for p in (DOC / "Cantina" / "Etichette").glob("*")} == {"Lagrein.txt": ["Lagrein", "2021", "12,50 €"], "Teroldego.txt": ["Teroldego", "2020", "14 €"], "Nosiola Riserva.txt": ["Nosiola Riserva", "2022", "9,90 €"]},
    "una cartella nuova accanto all'elenco, senza la riga del totale", [str(p.relative_to(CASA)) for p in CASA.rglob("*")])

# ---- tanti: tutti nello stesso giro
pulita()
foglio(DOC / "soci.xlsx", ["Cognome", "Nome", "Tessera", "Scadenza"], [(f"Verdolini{chr(97 + n // 26)}{chr(97 + n % 26)}", "Anna", 100 + n, "31/03/2026") for n in range(60)])
r, volte = jack("Per ogni socio di soci.xlsx, nei Documenti, crea un file di testo con nome, tessera e scadenza nella cartella Schede soci", "Fatto.")
ver(len(list((DOC / "Schede soci").glob("*.txt"))) == 60 and "Attenzione" not in r["reply"] and len(volte) <= 6, "sessanta soci, sessanta file", (len(list(DOC.rglob("*.txt"))), len(volte), r["reply"]))
ver((DOC / "Schede soci" / "Verdoliniaa Anna.txt").read_text("utf-8").splitlines() == ["Nome: Verdoliniaa Anna", "Tessera: 100", "Scadenza: 31/03/2026"], "cognome e nome insieme, e davanti a ogni dato che cos'e'", next(DOC.rglob("Verdoliniaa*")).read_text("utf-8"))

# ---- in quanti modi si dice
ELENCHI = {
    "alunni": ("classe.xlsx", "[Foglio: 2B]\nCognome | Nome | Classe | Allergie | Telefono\nVerdolini | Anna | 2B | - | 333 111\nVerdolini | Ugo | 2B | arachidi | 333 222\nBruni | Leo | 2B | - | 333 333\nSala | Ines | 2B | latte | (vuota)"),
    "vini": ("vini.xlsx", "[Foglio: Carta]\nVino | Cantina | Annata | Prezzo (€)\nLagrein | Colle Alto | 2021 | 12.5\nTeroldego | Colle Alto | 2020 | 14\nNosiola | Le Fratte | 2022 | 9.9"),
    "inquilini": ("condominio.xlsx", "[Foglio: Foglio1]\nInquilino | Interno | Quota\nVerdolini Anna | 3 | 120.5\nBruni Leo | 5 | 98"),
    "clienti": ("clienti.csv", "Nome;Tel.;Indirizzo\nPane e Grano srl;045 11;via Po 3\nOttica Belvedere;045 22;via Adda 4\n"),
    "ospiti": ("guests.xlsx", "[Foglio: Guests]\nGuest | Table | Menu\nAnna Green | 4 | fish\nUgo Brown | 2 | vegetarian"),
    "studenti": ("class.xlsx", "[Foglio: S]\nName | Class | Allergies\nAnna Green | 2B | nuts\nUgo Brown | 2B | (vuota)"),
    "gaeste": ("gaeste.xlsx", "[Foglio: Tabelle1]\nGast | Tisch\nAnna Berg | 4\nUgo Stein | 2"),
    "eleves": ("eleves.xlsx", "[Foglio: Feuil1]\nNom | Classe | Allergies\nAnna Petit | CM1 | lait\nUgo Blanc | CM2 | (vuota)"),
    "socios": ("socios.xlsx", "[Foglio: Hoja1]\nNombre | Número | Cuota\nAna Prado | 12 | 30\nHugo Vera | 14 | 30"),
    "alunos": ("alunos.xlsx", "[Foglio: Folha1]\nNome | Turma | Alergias\nAna Prado | 2B | leite\nHugo Vera | 2C | (vuota)"),
    "pazienti": ("pazienti.xlsx", "[Foglio: Elenco]\nCognome | Nome | Telefono | Data visita\nVerdolini | Anna | 333 111 | 2026-03-31 00:00:00\nBruni | Leo | 333 222 | 2026-04-02 10:30:00"),
    "opere": ("opere.xlsx", "[Foglio: Opere]\nN. | Titolo | Autore | Tecnica | Venduta\n1 | Vento | Livia Sarti | pastello | sì\n2 | Il cortile | Aldo Renzi | acquerello | no\n3 | La sedia rossa | Marta Vieri | olio su tela | no"),
}
fa = lambda t, quale, dove="Documenti/": U.pronta(t, {dove + ELENCHI[quale][0]: ELENCHI[quale][1]})  # noqa: E731
for quale, t, primo in (
        ("alunni", "Nei Documenti c'è classe.xlsx: per ogni alunno dell'elenco un file con nome, classe e allergie", "Nome: Verdolini Anna\nClasse: 2B\nAllergie: -"),
        ("vini", "Fammi un'etichetta di testo per ogni vino del foglio vini.xlsx: nome, annata, prezzo", "Lagrein\n2021\n12,50 €"),
        ("inquilini", "per ogni inquilino di condominio.xlsx un promemoria con interno e quota", "Interno: 3\nQuota: 120,50"),
        ("inquilini", "Vorrei un biglietto per ciascun inquilino di condominio.xlsx: nome, interno", "Verdolini Anna\n3"),
        ("clienti", "Da clienti.csv crea una scheda di testo per ciascun cliente: nome, telefono e indirizzo", "Nome: Pane e Grano srl\nTel.: 045 11\nIndirizzo: via Po 3"),
        ("clienti", "Fammi una scheda per ogni cliente con tutti i dati, l'elenco è clienti.csv", "Nome: Pane e Grano srl\nTel.: 045 11\nIndirizzo: via Po 3"),
        ("ospiti", "For each guest in guests.xlsx create a text file with name, table and menu, in the folder Cards", "Guest: Anna Green\nTable: 4\nMenu: fish"),
        ("studenti", "Create one text file per student from class.xlsx: name, class, allergies", "Name: Anna Green\nClass: 2B\nAllergies: nuts"),
        ("gaeste", "Für jeden Gast in gaeste.xlsx eine Textdatei mit Name und Tisch", "Gast: Anna Berg\nTisch: 4"),
        ("eleves", "Pour chaque élève de la liste eleves.xlsx, fais un fichier texte avec le nom, la classe et les allergies", "Nom: Anna Petit\nClasse: CM1\nAllergies: lait"),
        ("socios", "Para cada socio de socios.xlsx crea un archivo de texto con nombre, número y cuota", "Nombre: Ana Prado\nNúmero: 12\nCuota: 30"),
        ("alunos", "Para cada aluno da lista alunos.xlsx cria um arquivo de texto com nome, turma e alergias", "Nome: Ana Prado\nTurma: 2B\nAlergias: leite"),
        ("pazienti", "Per ciascun paziente di pazienti.xlsx preparami un file di testo col cognome come nome del file e dentro telefono e data della visita", "Telefono: 333 111\nData visita: 31/03/2026"),
        ("pazienti", "I pazienti sono in pazienti.xlsx: per ognuno fammi un file di testo con nome e telefono", "Nome: Verdolini Anna\nTelefono: 333 111"),
        ("alunni", "Mi servono i segnaposto, uno per ogni alunno di classe.xlsx, in file di testo, con nome e classe", "Verdolini Anna\n2B"),
        ("alunni", "Fai un file per ogni alunno di classe.xlsx. Dentro ci voglio il cognome, il nome e il telefono.", "Cognome: Verdolini\nNome: Anna\nTelefono: 333 111"),
        ("opere", "Per ogni opera di opere.xlsx un cartellino con titolo e autore; chiamali col titolo", "Vento\nLivia Sarti"),
        ("vini", "Dal foglio vini.xlsx fammi un'etichetta di testo per ogni vino con nome, annata e prezzo, e mettile in una cartella Etichette", "Lagrein\n2021\n12,50 €"),
        ("vini", "Una scheda per vino con cantina e annata", "Cantina: Colle Alto\nAnnata: 2021")):
    p = fa(t, quale)
    ver(p and p["pronte"] and next(iter(p["righe"].values()))["testo"] == primo, f"i testi sono pronti: «{t[:80]}»", p and (p["pronte"], next(iter(p["righe"].values()))["testo"]))
for quale, t in (("vini", "Per ogni vino di vini.xlsx scrivi una lettera di presentazione al ristorante"), ("vini", "Fammi un'etichetta per ogni vino di vini.xlsx: nome, prezzo e due righe di presentazione"), ("clienti", "Per ogni cliente di clienti.csv un file di testo in inglese con nome e indirizzo"),
                 ("alunni", "Per ogni alunno di classe.xlsx un file con nome e classe, e in fondo la mia firma"), ("alunni", "Per ogni alunno di classe.xlsx un file con nome e telefono. Se manca il telefono scrivi «da chiedere»"), ("vini", "Per ogni vino di vini.xlsx un file di testo")):
    p = fa(t, quale)
    ver(p and not p["pronte"] and len(p["righe"]) >= 2, f"il testo lo scrive l'AI, qui si conta: «{t[:80]}»", p and p["pronte"])
p = fa("Per ogni alunno di classe.xlsx fammi un file di testo con cognome, nome e telefono. Se manca il telefono non farlo e dimmi chi è.", "alunni")
ver(p and p["che_manca"] == {"salaines": "manca il telefono"} and not p["mancanti"], "quello senza telefono si salta, e si dice", p and p["che_manca"])
p = fa("Create a text file for each student in class.xlsx with name and allergies. If something is missing skip it and write it in missing.txt", "studenti")
ver(p and p["che_manca"] == {"ugobrown": "missing: allergies"} and p["mancanti"] == "missing.txt", "e in inglese", p and (p["che_manca"], p["mancanti"]))
p = fa("Fammi un file per ogni alunno di classe.xlsx con nome e allergie; se manca qualcosa saltalo", "alunni")
ver(p and not p["che_manca"], "«-» in mezza classe vuol dire «nessuna», e non «manca»", p and p["che_manca"])

# ---- quando deve stare zitta
for t in ("Fammi un file con una riga per ogni opera", "Per ogni opera metti una riga nel foglio", "Leggi il file di ogni cliente e dimmi il totale", "Per ogni cliente una cartella con le sue fatture", "Fammi un file solo con tutte le opere, una per riga",
          "Per ogni opera scrivi titolo e autore in un file elenco.txt", "Rinomina ogni file con la data", "C'è una scheda per ogni opera: fammi un foglio con i dati", "Ho un file per ogni cliente nella cartella Clienti, fammi un elenco dei telefoni",
          "Dividi il PDF in un file per ogni pagina", "Converti ogni foto in un file pdf", "Per ogni socio crea una cartella con dentro un file di testo con i suoi dati", "Per ogni cliente mandami una mail", "Fammi un unico documento con una pagina per ogni vino",
          "Stampa un'etichetta per ogni vino", "Per favore fammi un file con i nomi degli alunni", "Fai un foglio Excel per ogni classe", "Aggiungi una voce per ogni vino nel file spese.xlsx", "Metti tutti gli alunni in un file, uno per riga", "Per ogni giorno scrivimi un file con gli appuntamenti",
          "Open each file and tell me the total", "Create a single file with one line per guest", "un promemoria per domani alle 8", "Separa le fatture, un file per ogni fornitore", "Guarda sul sito e fammi un file coi rifugi: per ognuno a che altezza sta e il telefono",
          "Quanti file ci sono per ogni cliente?", "Per ogni opera un cartellino con titolo e autore, solo per i quadri a olio", "Per ogni opera venduta un file di testo con titolo e autore", "Per ogni opera non venduta un file di testo con titolo e autore",
          "Per ogni opera a olio un file di testo con titolo e autore", "Un file di testo per ogni opera di Livia Sarti con titolo e tecnica", "Per ogni vino rosso un'etichetta con nome e prezzo", "Per ogni alunno con allergie un file con nome e telefono", "Un file per ogni alunno con allergie", "Fammi un file di testo per ogni alunno con allergie, con nome e telefono",
          "Per ogni opera un file di testo con titolo e autore, tranne quelle di Renzi", "Per ogni socio in ritardo un promemoria con nome e quota", "Per ogni alunno di 2C un file con nome e telefono", "Per ogni cliente di Verona una scheda di testo con nome e indirizzo", "Per ogni opera rifai il cartellino con titolo e autore, quelli vecchi sovrascrivili",
          "Se un vino costa più di 10 euro fai un file di testo per ogni vino con nome e prezzo", "For each unsold work create a text file with title and author", "Per ogni vino un'immagine con nome e annata", None, 7, "", "   "):
    ver(not any(U.pronta(t, {f"Documenti/{n}": x}) for n, x in ELENCHI.values()), f"zitta: «{str(t)[:90]}»", next((n for n, x in ELENCHI.values() if U.pronta(t, {n: x})), ""))
ver(not fa("Per ogni vino di listino.xlsx un file con nome e prezzo", "vini"), "ha nominato un altro foglio: questo non c'entra")
ver(not fa("Un file per ogni classe con gli alunni", "alunni") and not fa("Un file di testo per ogni classe con nome e telefono", "alunni"), "un file per gruppo, e non per riga")
ver(U.pronta("Per ogni alunno della 2B un file con nome e telefono", {"Documenti/classe 2B.xlsx": ELENCHI["alunni"][1]}), "la 2B e' tutto l'elenco: si chiama cosi'")
ver(not U.pronta("Un file di testo per ogni vino con nome e prezzo", {"Documenti/vini.xlsx": ELENCHI["vini"][1], "Documenti/vini vecchi.xlsx": ELENCHI["vini"][1]}), "due elenchi che vanno bene: non si indovina")
ver(not U.pronta("Per ogni opera di opere.xlsx un file di testo con titolo e autore", {"opere.xlsx": ELENCHI["opere"][1].replace("Il cortile", "Vento")}), "due opere con lo stesso titolo: i nomi li decide l'AI")
ver(not U.pronta("Per ogni opera di opere.xlsx un file di testo con titolo e autore", {"opere.xlsx": ELENCHI["opere"][1] + "\n4 | Sera | Anna | Neri | olio | no"}), "una riga con una casella in piu': non ci si fida")
righe = {"vento": {"nome": "Vento"}, "nord": {"nome": "Nord"}}
ver(U.presenti(righe, ["Vento del nord.txt", "Cartellino Nord.txt"]) == {"nord": "Cartellino Nord.txt"}, "«Vento del nord.txt» non e' il file di «Vento»", U.presenti(righe, ["Vento del nord.txt", "Cartellino Nord.txt"]))
ver(not U.suo({}, ("pc_file_cambia", {})) and U.fatta({}, "pc_file_cambia", {}) is None and U.fermo({}, {"azione": "scrivi", "file": ["x.txt"]}) == "" and U.manca({}) == U.da_rileggere({}) == U.verita({}, "x") == "", "senza elenco non fa niente")

# ---- non per tutte le righe, detto in un'altra frase (27/12/2026): «quelli che hanno già pagato lasciali stare», e l'app scriveva il promemoria a tutti e sei i soci
SEI = [("Anna Verdolini", "333 5550101", 120, "sì"), ("Bruno Sala", "333 5550102", 120, "no"), ("Carla Renzi", "333 5550103", 80, "sì"), ("Dino Bruni", "333 5550104", 80, "no"), ("Elsa Tesi", "333 5550105", 120, "sì"), ("Furio Vieri", "333 5550106", 120, "no")]
CIRCOLO = "[Foglio: Soci]\nSocio | Telefono | Quota | Pagato\n" + "\n".join(" | ".join(map(str, r)) for r in SEI)
circolo = lambda coda: U.pronta("Nella cartella Circolo c'è soci.xlsx. Per ogni socio fai un promemoria in un file di testo con nome, telefono e quota" + coda, {"Documenti/Circolo/soci.xlsx": CIRCOLO})  # noqa: E731
for coda in (". Quelli che hanno già pagato lasciali stare.", ". Chi ha già pagato saltalo.", ". Quelli già in regola non mi servono, lasciali perdere.", ". I morosi no.", ". Per adesso fanne solo due, di prova.", ". Comincia dai primi tre, gli altri domani.",
             ", ma non per chi ha disdetto.", ", i non paganti lasciali fuori.", ". Di Elsa Tesi non farne, glielo dico io.", ". Solo tre, per vedere come vengono.", ". Skip the ones who already paid.", ". Leave out those already paid."):
    ver(not circolo(coda), f"non per tutti, e per quali qui non si sa: zitta «{coda[2:]}»", circolo(coda) and len(circolo(coda)["righe"]))
for coda in (".", ". Qualcuno l'ho già scritto io: quelli lasciali come sono.", ". Qualcuno l'ho già fatto io. Quelli lasciali stare.", ". Quelli che ci sono già non toccarli.", ". Due li ho già scritti io, quelli non toccarli.", ". Some I already made: leave those as they are.",
             ". Grazie, e non avere fretta.", ". Solo testo, niente Word.", ". Non mi serve altro.", ". Salvali lì dentro, gli altri file non toccarli."):
    p = circolo(coda)
    ver(p and p["pronte"] and len(p["righe"]) == 6, f"per tutti e sei; i file che ha gia' fatto lui sono un'altra cosa: «{coda[2:] or 'e basta'}»", p and len(p["righe"]))
ver(not fa("For each work in opere.xlsx create a text file with title and author. Skip the ones already sold.", "opere") and len((fa("For each work in opere.xlsx create a text file with title and author.", "opere") or {"righe": ()})["righe"]) == 3,
    "in inglese: «already sold» sono righe dell'elenco, non file gia' fatti")
pulita()
foglio(DOC / "Circolo" / "soci.xlsx", ["Socio", "Telefono", "Quota", "Pagato"], SEI, "Soci")
DA_PAGARE = [r for r in SEI if r[3] == "no"]
r, volte = jack("Nei Documenti, nella cartella Circolo, c'è soci.xlsx. Per ogni socio fai un file di testo con nome, telefono e quota, nella cartella Circolo. Quelli che hanno già pagato lasciali stare.",
                [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Circolo", "file": ["soci.xlsx"]})],
                [("pc_file_cambia", {"azione": "scrivi", "cartella": "Documenti/Circolo", "file": [f"{n}.txt"], "testo": f"Socio: {n}\nTelefono: {t}\nQuota: {q}"}) for n, t, q, _ in DA_PAGARE], "Ho scritto i tre file di chi deve ancora pagare, nella cartella Circolo.")
nati = sorted(p.name for p in (DOC / "Circolo").glob("*.txt"))
ver(nati == sorted(f"{n}.txt" for n, *_ in DA_PAGARE) and "UN FILE PER OGNI RIGA" not in str(volte) and "Attenzione" not in r["reply"], "tutta la richiesta: chi ha gia' pagato resta senza file, e ci sono i tre scritti dall'AI", (nati, r["reply"]))

# ---- testi enormi e dati strani
enorme = "[Foglio: Opere]\nN. | Titolo | Autore | Tecnica\n" + "\n".join(f"{n} | Opera {n} | {'x' * 300} | olio" for n in range(4000))
PER_OGNI = "Per ogni opera di opere.xlsx un file di testo con titolo e autore"
for storto in (None, 5, [], "per ogni opera un file " * 400, "un file per ogni " * 500, "per ogni " * 1500, "se manca " * 1200, "con il titolo come " * 500, "a" * 6000, "un'" * 3000, ", " * 5000, "«" * 6000, " " * 9000, "per ogni opera " + "x " * 5000 + "un file",
               PER_OGNI + ". " + "solo due no, " * 700, PER_OGNI + ", " + "i primi gli altri non per " * 400, PER_OGNI + ". " + "già fatto lasciali already " * 400, PER_OGNI + ". " + "ne voglio solo " * 600):
    t = time.process_time()
    U.vuole(storto), U.pronta(storto, {"opere.xlsx": enorme, "b.csv": "a;b;c\n" * 3000}), U._nome_detto(str(storto)[:6000]), U._se_manca(str(storto)[:6000], ["Titolo", "Autore"], [("Titolo", [0])])
    ver(time.process_time() - t < 1.5, f"dati storti: {str(storto)[:30]!r}", time.process_time() - t)
# ---- come si chiede davvero: con in fondo dove metterli, e in Word o in PDF
SOCI = [("Anna Verdolini", "333 5550101", "40,00"), ("Bruno Sala", "333 5550102", "35,00"), ("Carla Renzi", "333 5550103", "40,00")]
SOCI_SCRITTI = "[Foglio: Soci]\nNome | Telefono | Quota\n" + "\n".join(" | ".join(r) for r in SOCI)
for coda in ("Per ogni socio fammi un documento Word con nome, telefono e quota, sempre in quella cartella.", "Fammi una scheda per ogni socio con nome, telefono e quota, lì dentro.", "Per ogni socio crea un file di testo con nome, telefono e quota, nella stessa cartella. Grazie!",
             "Per ognuno dei soci preparami una scheda con nome, telefono e quota, salvala lì accanto.", "Una scheda per ogni socio, con nome, telefono e quota, tutte nella cartella Schede.", "Per ogni socio un file txt con nome telefono e quota", "Fai un file per socio con nome, telefono e quota, in quella cartella, per favore.",
             "Per ogni socio fammi un documento Word con nome, telefono e quota, uno per file.", "Mi fai un file Word per ogni socio con dentro nome, telefono e quota? Salvali in quella cartella."):
    p = U.pronta("Nei Documenti, nella cartella Soci, c'è soci.xlsx. " + coda, {"Documenti/Soci/soci.xlsx": SOCI_SCRITTI})
    ver(p and p["pronte"] and next(iter(p["righe"].values()))["testo"] == "Nome: Anna Verdolini\nTelefono: 333 5550101\nQuota: 40,00", f"il testo lo fa l'app: «{coda}»", p and next(iter(p["righe"].values())))
for coda in ("Per ogni socio voglio un'etichetta con nome e telefono, tutto in maiuscolo.", "Per ogni socio scrivi una lettera di ringraziamento.", "Per ogni socio un file con nome, telefono e la data di oggi, sempre lì."):
    p = U.pronta("Nei Documenti, nella cartella Soci, c'è soci.xlsx. " + coda, {"Documenti/Soci/soci.xlsx": SOCI_SCRITTI})
    ver(p and not p["pronte"], f"il testo lo scrive l'AI, qui si conta soltanto: «{coda}»", p and next(iter(p["righe"].values())))
for che, est in (("un documento Word", "docx"), ("un file PDF", "pdf")):
    pulita()
    foglio(DOC / "Soci" / "soci.xlsx", ["Nome", "Telefono", "Quota"], SOCI)
    r, volte = jack(f"Nei Documenti, nella cartella Soci, c'è soci.xlsx. Per ogni socio fammi {che} con nome, telefono e quota, sempre in quella cartella.", "Fatto.")
    fatti = {p.name: p.read_bytes() for p in (DOC / "Soci").glob(f"*.{est}")}
    dentro = " ".join(re.sub(r"<[^>]+>", " ", zipfile.ZipFile(io.BytesIO(fatti["Bruno Sala.docx"])).read("word/document.xml").decode("utf-8")).split()) if fatti.get("Bruno Sala.docx") else "333 5550102 35,00" if fatti.get("Bruno Sala.pdf", b"").startswith(b"%PDF") else ""
    ver(set(fatti) == {f"{n}.{est}" for n, *_ in SOCI} and "333 5550102" in dentro and "35,00" in dentro and "Attenzione: quest" not in r["reply"], f"{che} per ognuno, veri", (r["reply"], list(fatti), dentro))

for storto in ("", "|" * 50000, " | " * 30000, "[Foglio: " * 5000, "a | b\n" * 30000, "x" * 400000, "Totale | " * 20000):
    t = time.process_time()
    U.pronta(MOSTRA, {"opere.xlsx": storto}), U.tabelle(storto, "a.csv")
    ver(time.process_time() - t < 1.5, f"tabelle storte: {storto[:20]!r}", time.process_time() - t)
fine()
