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
ver("riga 2" in r and "C2." in r and d[1][2] == "4", "e' in un'altra riga: si dice quale", (r, d))
r, d = prova("Metto 3 metri ad Ada Conti", valore="3")
ver("riga 4" in r and "C4." in r, "anche col nome girato", r)
for spiega, casella, valore in (("Aggiorno i metri di Piero Pace a 5", "C3", "5"), ("Aggiorno i metri", "C3", "5"), ("Cambio i metri del banco dei Libri Usati", "C3", "5"), ("Cambio il nome in Ivo Conti", "A3", "Ivo Conti"), ("Piero Pace prende il posto di Rita Bassi: 5 metri", "C3", "5"),
                                ("Aggiorno Piero", "C3", "5"), ("Aggiorno i metri del Mercatino Di Natale", "C2", "5"), ("Aggiorno Cosa Vende e Metri di Piero", "C3", "5"), ("", "C3", "5")):
    r, d = prova(spiega, casella, valore)
    ver("NON SCRITTO" not in r and any(valore in x for x in d), f"si scrive: {spiega!r}", (r[-400:], d))
# ---- il nome dice da dove viene il dato, non di chi e' la casella (31/12/2026, controllo del codice: i metri di Rita passavano da 3 a 6)
for spiega, casella, valore in (("Il doppio dei metri di Rita Bassi", "C3", "6"), ("Metto gli stessi metri di Rita Bassi", "C3", "5"), ("Metri di Piero, come dice Anna Verdi", "C3", "5"), ("Metri del banco dei libri, dalla mail di Banca Intesa", "C3", "5"),
                                ("Metto il numero nuovo di Piero (prefisso di Roma Capitale)", "E3", "06 5551"), ("I metri come ha detto Anna Verdi", "C3", "5")):
    r, d = prova(spiega, casella, valore)
    ver("NON SCRITTO" not in r and any(valore in x for x in d), f"si scrive: {spiega!r}", (r[-400:], d))
r, d = prova("Come richiesto, metto 5 metri a Ivo Conti")
ver("NON SCRITTO" in r and d[1][2] == "4", "«come richiesto» non e' un paragone", r)
nuovo()
_t, volte = jack(CHI, *[[("pc_foglio", {**F, "casella": "C3", "valore": "5", "spiegazione": "Metto 5 metri a Rita Bassi"})]] * 2, "Fatto.")
ver(sum("NON SCRITTO" in str(m["content"]) for m in volte[-1] if m.get("role") == "tool") == 1 and dentro()[1][2] == "5", "se insiste e' proprio quella: si rifiuta una volta sola", dentro())
# ---- detta con «quale» (31/12/2026, rifatto il lavoro delle bancarelle: i 5 metri di Ivo Conti sono finiti a Piero Pace)
for spiega, quale, bene in (("Correzione metri per Ivo Conti, che non risulta nel foglio. Uso la riga corretta trovata.", "Piero Pace", False), ("Aggiorno i metri di Piero Pace, come ha chiesto Ivo Conti", "Piero Pace", True), ("Aggiorno i metri", "Piero Pace", True),
                            ("Metri di Ada Conti", "Conti Ada", True), ("Metto 5 metri a Rita Bassi", "Piero Pace", False)):
    nuovo()
    _t, volte = jack(CHI, [("pc_foglio", {**F, "quale": quale, "colonna": "Metri", "valore": "5", "spiegazione": spiega})], "Fatto.")
    no = any("NON SCRITTO" in str(m["content"]) for m in volte[-1] if m.get("role") == "tool")
    ver(no is not bene and ("5" in [x[2] for x in dentro()]) is bene, f"«{quale}»: {spiega}", (dentro(), [str(m["content"])[:300] for m in volte[-1] if m.get("role") == "tool"][-1]))
nuovo()
_t, volte = jack(CHI, [("pc_foglio", {**F, "quale": "Piero Pace", "colonna": "Metri", "valore": "5"})], [("pc_foglio", {"file": "Documenti/Mercatino/bancarelle.xlsx", "azione": "annulla"})], "Fatto.")
ver(dentro()[1][2] == "4", "«annulla» detto a pc_foglio annulla davvero, come dice l'esito", dentro())
ver(Q.di_un_altro({}, {}, set(), "C", 3, "per Ivo Conti", "5") == "" and Q.di_un_altro({2: "Rita Bassi"}, {2: {"rita", "bassi"}}, set(), "C", 9, "per Ivo Conti", "5") == "", "una riga che non si conosce: niente")

# ---- dal secondo controllo del codice (31/12/2026)
def con(chiesto, spiega, casella="C3", valore="5"):
    nuovo()
    _t, volte = jack(chiesto, [("pc_foglio", {**F, "casella": casella, "valore": valore, "spiegazione": spiega})], "Fatto.")
    return any("NON SCRITTO" in str(m["content"]) for m in volte[-1] if m.get("role") == "tool"), dentro()
IVO = "Ivo Conti prende 5 metri, segnalo in Documenti/Mercatino/bancarelle.xlsx"
for spiega in ("Ivo Conti: 5 metri", "Metri di IVO CONTI", "Aggiorno i metri", "Ivo Conti vende libri usati e giochi: 5 metri"):
    no, d = con(IVO, spiega)
    ver(no and d[1][2] == "4", f"Ivo non c'e', e Piero resta com'era: {spiega!r}", d)
ver(con("Rita vuole 5 metri, segnalo in Documenti/Mercatino/bancarelle.xlsx", "Metri di Rita")[1][1][2] == "4", "«Metri di Rita» non e' la riga di Piero")
PIERO = "Piero prende 5 metri, segnalo in Documenti/Mercatino/bancarelle.xlsx"
for spiega in ("Il banco accanto a Rita Bassi passa a 5 metri", "Metri nuovi (richiesta di Luisa Neri del Comune di Pisa)", "Aggiorno i metri: Lunedì Mattina", "Aggiorno i metri per il Mercato Coperto", "Scrivo il valore nella cella C3 di Microsoft Excel", "Correggo il dato come da file Turni Dicembre", "I metri nuovi, dati da Luisa Neri"):
    no, d = con(PIERO, spiega)
    ver(not no and d[1][2] == "5", f"si scrive: {spiega!r}", d)

fine()
