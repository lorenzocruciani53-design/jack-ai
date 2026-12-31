"""«Aggiorno i metri di Ivo Conti», e C3 e' di Piero Pace (app/casella_di_chi.py, 31/12/2026). Un foglio vero sul disco e un'AI finta; niente rete."""
import openpyxl
from casa_finta import DOC, fine, jack, ver

from app import casella_di_chi as Q

li = DOC / "Mercatino"
li.mkdir(parents=True, exist_ok=True)
F = {"file": "Documenti/Mercatino/bancarelle.xlsx", "che": "scrivi"}
CHI = "Nei Documenti, in Mercatino, c'è bancarelle.xlsx: sistema i metri, e Ivo Conti, piante grasse, 5 metri, senza corrente, 333 5550114, va aggiunto."


def nuovo():
    w = openpyxl.Workbook()
    for r in (("Nome", "Cosa vende", "Metri", "Corrente", "Cellulare"), ("Rita Bassi", "miele", 3, "no", "333 5550111"), ("Piero Pace", "libri usati", 4, "no", "333 5550112"), ("Conti Ada", "pane", 2, "sì", "333 5550119")):
        w.active.append(r)
    w.save(li / "bancarelle.xlsx")


def dentro():
    return [[str(c or "") for c in r] for r in openpyxl.load_workbook(li / "bancarelle.xlsx").active.iter_rows(values_only=True)][1:]


def prova(spiega, casella="C3", valore="5"):
    nuovo()
    _t, volte = jack(CHI, [("pc_foglio", {**F, "casella": casella, "valore": valore, "spiegazione": spiega})], "Fatto.")
    return next((str(m["content"]) for m in volte[-1] if m.get("role") == "tool" and ("NON SCRITTO" in str(m["content"]) or "Cambiata" in str(m["content"]))), str(volte[-1][-3:])), dentro()


r, d = prova("Aggiorno i metri per Ivo Conti da 3 a 5 come richiesto nel suo messaggio.")
ver("NON SCRITTO" in r and "«Piero Pace»" in r and "«Ivo Conti»" in r and "aggiungi" in r and d[1][2] == "4", "il caso vero: Ivo Conti nel foglio non c'e', e la riga di Piero resta com'era", (r, d))
r, d = prova("Metto 5 metri a Rita Bassi")
ver("riga 2" in r and "«C2»" in r and d[1][2] == "4", "e' in un'altra riga: si dice quale", (r, d))
r, d = prova("Metto 3 metri ad Ada Conti", valore="3")
ver("riga 4" in r and "«C4»" in r, "anche col nome girato", r)
for spiega, casella, valore in (("Aggiorno i metri di Piero Pace a 5", "C3", "5"), ("Aggiorno i metri", "C3", "5"), ("Cambio i metri del banco dei Libri Usati", "C3", "5"), ("Cambio il nome in Ivo Conti", "A3", "Ivo Conti"), ("Piero Pace prende il posto di Rita Bassi: 5 metri", "C3", "5"),
                                ("Aggiorno Piero", "C3", "5"), ("Aggiorno i metri del Mercatino Di Natale", "C2", "5"), ("Aggiorno Cosa Vende e Metri di Piero", "C3", "5"), ("", "C3", "5")):
    r, d = prova(spiega, casella, valore)
    ver("NON SCRITTO" not in r and any(valore in x for x in d), f"si scrive: {spiega!r}", (r[-400:], d))
ver(Q.di_un_altro({}, {}, set(), "C", 3, "per Ivo Conti", "5") == "" and Q.di_un_altro({2: "Rita Bassi"}, {2: {"rita", "bassi"}}, set(), "C", 9, "per Ivo Conti", "5") == "", "una riga che non si conosce: niente")
fine()
