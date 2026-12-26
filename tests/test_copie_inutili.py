"""Lo stesso file scritto due volte non diventa due file (app/copie_inutili.py, 26/12/2026). Cartelle vere in un posto temporaneo, niente AI, niente rete.

Con un'AI vera: sei «mare d'inverno (2).txt», «(3)»… tutti uguali, in una cartella dove l'utente aveva detto di lasciare stare i cartellini gia' fatti."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import casa_finta as H  # noqa: E402
from casa_finta import DOC, DOMANDE, SC, fine, pulita, stato, usa, ver  # noqa: E402

from app import copie_inutili as C  # noqa: E402

MOSTRA = ("Sul desktop c'è la cartella Mostra con l'elenco delle opere. Per ogni opera fammi un cartellino, cioè un file di testo, nella cartella Cartellini. Qualcuno l'ho già fatto: quelli lasciali come sono. "
          "Se di un'opera manca qualcosa scrivimelo in mancanti.txt, dentro Mostra.")
MARE, VENTO = "Mare d'inverno\nOlio su tela\n60 x 80 cm\n2019", "Vento\nAcquerello\n30 x 40 cm\n2021"


def cartellini(**fatti):
    pulita()
    d = SC / "Mostra" / "Cartellini"
    d.mkdir(parents=True)
    for n, t in fatti.items():
        (d / f"{n.replace('_', ' ')}.txt").write_text(t, encoding="utf-8")
    return d


def ci_sono(d):
    return sorted(p.name for p in d.iterdir() if p.is_file())


def scrivi(s, file, testo, **altro):
    return usa(s, azione="scrivi", file=[file] if isinstance(file, str) else file, testo=testo, **altro)


# ---- quello che ha gia' fatto l'utente resta com'e'
d = cartellini(**{"Mare_d'inverno": "il mio, con la mia firma"})
s = stato(MOSTRA)
for file in ("Desktop/Mostra/Cartellini/Mare d'inverno.txt", "Desktop/Mostra/Cartellini/mare d'inverno.txt"):
    r = scrivi(s, file, MARE)
    ver(r.startswith("C'E' GIA', E RESTA COM'E'") and ci_sono(d) == ["Mare d'inverno.txt"], f"«{file[-18:]}» c'e' gia': niente copia", (r, ci_sono(d)))
r = usa(s, azione="scrivi", file=["mare d'inverno.txt"], cartella="Desktop/Mostra/Cartellini", testo=MARE)
ver(ci_sono(d) == ["Mare d'inverno.txt"], "con la cartella a parte", (r, ci_sono(d)))
ver((d / "Mare d'inverno.txt").read_text(encoding="utf-8") == "il mio, con la mia firma", "e il suo non e' cambiato")
r = scrivi(s, "Desktop/Mostra/Cartellini/Vento.txt", VENTO)
ver(ci_sono(d) == ["Mare d'inverno.txt", "Vento.txt"], "quello che manca si scrive", (r, ci_sono(d)))
(SC / "Mostra" / "mancanti.txt").write_text("vecchio", encoding="utf-8")
r = scrivi(s, "Desktop/Mostra/mancanti.txt", "Ritratto di Nora: manca la tecnica")
ver("C'E' GIA', E RESTA" not in r, "«mancanti.txt» l'ha detto lui: quello lo vuole", r)

# ---- scritto da Jack un attimo fa, e riscritto
d = cartellini()
s = stato("Sul desktop, nella cartella Mostra/Cartellini, fammi un file di testo per ogni opera dell'elenco")
r = scrivi(s, "Desktop/Mostra/Cartellini/Mare d'inverno.txt", MARE)
for i in range(3):
    r = scrivi(s, "Desktop/Mostra/Cartellini/Mare d'inverno.txt", MARE + ("\n" if i else ""))
    ver("GIA' SCRITTO" in r or "hai gia' provato" in r, f"uguale, la {i + 2}a volta: e' gia' fatto", r)
ver(ci_sono(d) == ["Mare d'inverno.txt"], "un file solo", ci_sono(d))
DOMANDE.clear()
r = scrivi(s, "Desktop/Mostra/Cartellini/Mare d'inverno.txt", MARE.replace("2019", "2020"))
ver(ci_sono(d) == ["Mare d'inverno.txt"] and "2020" in (d / "Mare d'inverno.txt").read_text(encoding="utf-8"), "una riga corretta: al posto di quello di prima", (r, ci_sono(d)))
ver(not DOMANDE, "senza chiederlo all'utente: il file e' di Jack", DOMANDE)
r = scrivi(s, "Desktop/Mostra/Cartellini/Mare d'inverno.txt", "Note di Anna\nda chiamare lunedì")
ver(r.startswith("NON SCRITTO ANCORA") and '"in_fondo": true' in r and '"sostituisci": true' in r and ci_sono(d) == ["Mare d'inverno.txt"], "tutt'altro testo: si dice come aggiungerlo", (r, ci_sono(d)))
r = scrivi(s, "Desktop/Mostra/Cartellini/Mare d'inverno.txt", "Note di Anna", in_fondo=True)
ver("Note di Anna" in (d / "Mare d'inverno.txt").read_text(encoding="utf-8") and "2020" in (d / "Mare d'inverno.txt").read_text(encoding="utf-8"), "e in fondo si aggiunge", r)

# ---- un file dell'utente con lo stesso nome, e nessuno ha detto di lasciarlo: come prima se ne fa uno nuovo accanto, uno solo
pulita()
(DOC / "lista.txt").write_text("la mia", encoding="utf-8")
s = stato("Scrivimi nei Documenti una lista della spesa per una cena di quattro persone, chiamala lista.txt")
for _ in range(3):
    r = scrivi(s, "Documenti/lista.txt", "pasta\npomodori")
ver(ci_sono(DOC) == ["lista (2).txt", "lista.txt"] and (DOC / "lista.txt").read_text(encoding="utf-8") == "la mia", "il suo resta, e la copia e' una", (r, ci_sono(DOC)))
r = scrivi(s, "Documenti/lista.txt", "pasta\npomodori\nbasilico")
ver(ci_sono(DOC) == ["lista (2).txt", "lista.txt"] and "basilico" in (DOC / "lista (2).txt").read_text(encoding="utf-8"), "corretta: cambia quella di Jack, non la sua", (r, ci_sono(DOC)))

# ---- due file con lo stesso nome in due cartelle non sono lo stesso file
pulita()
s = stato("Fai due cartelle sul desktop, Rossi e Bianchi, e in ognuna un file note.txt")
for chi in ("Rossi", "Bianchi"):
    r = scrivi(s, f"Desktop/{chi}/note.txt", "Note")
ver((SC / "Rossi" / "note.txt").exists() and (SC / "Bianchi" / "note.txt").exists(), "lo stesso testo in due cartelle: sono due", (r, [str(p) for p in SC.rglob("*")]))

# ---- un punto di domanda nel nome
d = cartellini()
s = stato("Fammi il cartellino di «E adesso?» sul desktop, in Mostra/Cartellini")
r = scrivi(s, "Desktop/Mostra/Cartellini/E adesso?.txt", "E adesso?\nOlio")
ver(ci_sono(d) == ["E adesso.txt"], "«E adesso?.txt» diventa «E adesso.txt», senza uno spazio in piu'", (r, ci_sono(d)))
for prima, dopo in (("Cartellini/E adesso?.txt", "Cartellini/E adesso.txt"), ("C:\\Users\\Marta\\Che ora: è?.md", "C:\\Users\\Marta\\Che ora è.md"), ("note.txt", "note.txt"), ("a / b.txt", "a / b.txt"), ("lista", "lista"), ("???.txt", "???.txt"), ("", "")):
    ver(C.nome_pulito(prima) == dopo, f"{prima!r}", C.nome_pulito(prima))
from app import file_pc as F  # noqa: E402

for prima, dopo in (("E adesso?.txt", "E adesso.txt"), ("Che dici ?.docx", "Che dici.docx"), ("a: b.txt", "a b.txt"), ("Relazione .txt", "Relazione .txt")):
    ver(F._nome_buono(prima) == dopo, f"sul PC {prima!r}", F._nome_buono(prima))
assert H
fine()
