"""Il documento detto a voce, senza virgole e senza «.docx» (1/1/2027): «è nei documenti si chiama delega ritiro è un word». Si legge prima di cominciare, e al suo posto non se ne crea uno nuovo."""
import time

import docx

from casa_finta import BASE, DOC, fine, jack, pulita, ver
from app import il_documento_c_e as I

CHIEDE = ("allora senti mi devi riempire il modulo della piscina è nei documenti si chiama delega ritiro è un word allora io sono silvia verdolini e il bambino è pietro fa il corso dei pesciolini il lunedì e a riprenderlo ci va "
          "mia suocera ada. la data e la firma lasciale in bianco")
for detto, vuole in (
        (CHIEDE, ["Documenti/delega ritiro"]), ("quanto ho speso di pane? è nel file spese casa nei documenti", ["Documenti/spese casa"]), ("nel foglio turni di gennaio sul desktop chi c'è il 6?", ["Desktop/turni di gennaio"]),
        ("ho un pdf sul desktop che si chiama bolletta luce, quanto devo pagare?", ["Desktop/bolletta luce"]), ("il file si chiama spese della casa e sta nei documenti. quanto ho speso?", ["Documenti/spese della casa"]),
        ("nei documenti c'è un file chiamato verbale riunione e mi serve il riassunto", ["Documenti/verbale riunione"]), ("guarda nei download, il file si chiama ricevute dicembre", ["Download/ricevute dicembre"]),
        ("metti nel file spese casa nei documenti il pane", ["Documenti/spese casa"]), ("il file excel spese casa nei documenti va aggiornato", ["Documenti/spese casa"]),
        ("mio figlio si chiama Pietro Verdolini e ha un documento nei documenti", []), ("crea un file nei documenti che si chiama lista spesa", []), ("fammi un word sul desktop chiamato lettera al comune", []),
        ("la cartella nei documenti si chiama Registrazioni", []), ("salvamelo in un file sul desktop col nome riassunto verbale", []), ("le foto si chiamano col giorno e stanno nei documenti", []), ("il file si chiama turni.xlsx nei documenti", []),
        ("il foglio è nei documenti, l'operaio nuovo si chiama Marco Serra", []), ("il file che ti ho detto è nei documenti", []), ("aprimi il file delle spese nei documenti e dimmi il totale", []), ("il file più grande nei documenti qual è?", []),
        ("il foglio nuovo nei documenti è vuoto", []), ("nel file nei documenti c'è un errore", []), ("nel foglio excel sul desktop aggiungi Ugo", []), (None, []), ("", [])):
    ver(I.nominato(detto) == vuole, f"{vuole or 'nessuno'}: «{str(detto)[:70]}»", I.nominato(detto))


def casa():
    pulita()
    d = docx.Document()
    for riga in ("Delega per riprendere i bambini", "Il genitore: ________", "Nome del bambino: ________", "Delegato: ________"):
        d.add_paragraph(riga)
    d.save(DOC / "delega ritiro.docx")


def letto(volte):
    return any(m.get("role") == "tool" and "Delega per riprendere i bambini" in str(m.get("content")) for m in volte[0])


casa()
r, volte = jack(CHIEDE, *["Ho riempito la delega."] * 3)
ver(letto(volte), "l'ha letto prima di cominciare", [str(m.get("content"))[:120] for m in volte[0][-3:]])
casa()
r, volte = jack("quanto è lunga la delega? è nel file delega ritiro nei documenti", *["Quattro righe."] * 3)
ver(letto(volte), "anche «nel file delega ritiro»")

# senza il nome: non ne crea uno nuovo al posto di quello che c'e'
SENZA = "mi riempi il modulo per riprendere il bambino in piscina? sta da qualche parte nei documenti. io sono Silvia Verdolini, lui è Pietro"
NUOVO = [("crea_file", {"formato": "word", "titolo": "delega piscina", "testo": "Io sottoscritta Silvia Verdolini delego"})]
casa()
r, volte = jack(SENZA, NUOVO, *["Ecco."] * 4)
ver(any("NON CREATO ANCORA: l'utente vuole riempire un modulo che ha gia'" in str(m.get("content")) for v in volte for m in v) and not [p for p in BASE.rglob("delega piscina*")], "prima lo cerca", [str(m.get("content"))[:90] for m in volte[-1][-4:]])
casa()
r, volte = jack(SENZA, NUOVO, NUOVO, *["Nei Documenti il modulo non l'ho trovato: te ne ho fatto uno nuovo."] * 4)
ver(bool([p for p in BASE.rglob("delega piscina*")]), "se insiste passa: una volta sola")
for altro in ("fammi un modulo nuovo per le deleghe della piscina, da riempire a penna", "scrivimi una lettera al comune per il marciapiede rotto", "mi prepari un modulo di iscrizione al corso di nuoto?"):
    casa()
    r, volte = jack(altro, [("crea_file", {"formato": "word", "titolo": "modulo nuovo", "testo": "Nome: ____"})], *["Ecco il modulo."] * 3)
    ver(not any("NON CREATO ANCORA: l'utente vuole riempire" in str(m.get("content")) for v in volte for m in v), f"non si ferma: {altro[:60]}")
for lungo in ("si chiama " * 400, "il file " * 500, "il file a b c d " * 300, "nel file " + "è " * 2000, "riempi " * 800):
    t0 = time.perf_counter()
    I.nominato(lungo), I.fermo({"sul_pc": True, "chiesto": lungo, "user_message": lungo}, "scrivi", {})
    ver(time.perf_counter() - t0 < 0.3, f"veloce: {lungo[:16]}…", round(time.perf_counter() - t0, 2))
for chiede, c_e in (("L'elenco delle classi è elenco classi, nei Documenti. Dimmi chi manca", ["Documenti/elenco classi"]), ("Devo sistemare l'orario, è orario corsi, un Excel nei Documenti", ["Documenti/orario corsi"]), ("Il file è rovinato, nei Documenti ne ho un altro", []),
                    ("Il PDF mettimelo sul desktop", []), ("Il word mandamelo nei documenti", []), ("Apri il file spese casa sul desktop", ["Desktop/spese casa"])):
    ver(I.nominato(chiede) == c_e, "detto con «è», e gli ordini non sono nomi", (chiede, I.nominato(chiede)))

for chiede, c_e in (("Nel foglio aprile sul desktop chi c'è il 6?", ["Desktop/aprile"]), ("apri il file portale clienti nei documenti", ["Documenti/portale clienti"]), ("nel file Daniela nei documenti che cosa c'è scritto?", ["Documenti/Daniela"]),
                    ("Il foglio aprilo dal desktop", []), ("il file salvalo nei documenti", []), ("Il PDF portamelo sul desktop", []), ("Il contratto è scaduto ieri, nei Documenti c'è quello nuovo", []), ("Il mio orario è rimasto a scuola, nei Documenti ho quello di prima", []),
                    ("Il contratto è quasi finito, sul desktop", []), ("Il file è certificato medico, nei Documenti", ["Documenti/certificato medico"]), ("L'elenco è elenco classi, nei Documenti c'è scritto tutto", ["Documenti/elenco classi"])):
    ver(I.nominato(chiede) == c_e, "aprile e Daniela sono nomi, «scaduto ieri» no", (chiede, I.nominato(chiede)))
fine()
