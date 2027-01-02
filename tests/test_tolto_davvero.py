"""«Tolta la voce baby sitter», e c'è ancora (app/tolto_davvero.py): 2/1/2027. Nomi inventati."""
import json
import time

import docx
from casa_finta import DOC, fine, jack, ver

from app import tolto_davvero as T

RIGHE = ["Ivana Conti", "Telefono 333 5550171", "Esperienze di lavoro", "Gennaio 2024 - in corso", "Cameriera ai piani, Hotel La Duna, Sabaudia", "Settembre 2015 - giugno 2017", "Baby sitter, famiglia privata, Latina", "Due bambini di tre e sei anni.", "Scuola e corsi", "Diploma di scuola alberghiera, 2014"]
F, P = "Documenti/curriculum Ivana Conti.docx", DOC / "curriculum Ivana Conti.docx"


def scrivi():
    d = docx.Document()
    for r in RIGHE:
        d.add_paragraph(r)
    d.save(P)


def stato(chiesto, *passi, testo="\n".join(RIGHE), doc=F):
    mm = [{"role": "user", "content": chiesto}]
    for i, (n, a, e) in enumerate(passi):
        mm += [{"role": "assistant", "content": "", "tool_calls": [{"id": f"t{i}", "function": {"name": n, "arguments": json.dumps(a)}}]}, {"role": "tool", "tool_call_id": f"t{i}", "content": e}]
    return {"chiesto": chiesto, "richiesta_intera": chiesto, "messages": mm, "documenti_letti": {doc: testo}}


# ---- che cosa vuole togliere
for detto, cosa in (("la baby sitter toglila che ormai non c'entra più niente", ["baby", "sitter"]), ("togli la voce baby sitter dal curriculum", ["baby", "sitter"]), ("Il telefono nuovo è 333, e cancella la riga della parrucchiera", ["parrucchiera"]),
                    ("il tiramisù eliminalo dal menù", ["tiramisu"]), ("Poi leva pure il prezzo del vino", ["prezzo", "vino"]), ("la piscina va tolta", ["piscina"])):
    ver(cosa in T.da_togliere(detto), f"da togliere: {detto[:40]}", T.da_togliere(detto))
for detto in ("non togliere la baby sitter", "come si toglie la ruggine?", "aggiorna il telefono", "senza cancellare la baby sitter"):
    ver(not T.da_togliere(detto), f"niente da togliere: {detto}", T.da_togliere(detto))

CHIEDE, DICE = "Aggiorna il curriculum: il telefono è 333 5550188, e la baby sitter toglila", "Ho aggiornato il telefono e ho tolto la voce baby sitter."
TEL = ("pc_file_cambia", {"azione": "cambia_testo", "file": F, "cerca": "333 5550171", "testo": "333 5550188"}, "PC1: Cambiato")
m = T.manca(stato(CHIEDE, TEL), DICE)
ver("«baby sitter»" in m and "«Settembre 2015 - giugno 2017»" in m and '«togli»: true' in m, "se ne accorge, e dice le righe intorno", m)
for che, s, r in (("l'ha tolta", stato(CHIEDE, TEL, ("pc_file_cambia", {"azione": "cambia_testo", "file": F, "cerca": "Baby sitter, famiglia privata, Latina", "togli": True}, "PC1: Tolto")), DICE),
                  ("ha rifatto il documento", stato(CHIEDE, ("crea_file", {"formato": "word", "titolo": "Curriculum"}, "Documento creato")), DICE),
                  ("ha tolto una riga per numero", stato(CHIEDE, ("pc_foglio", {"che": "togli", "quale": "riga 7"}, "PC1: Tolta 1 riga")), DICE),
                  ("dice che non l'ha tolta", stato(CHIEDE, TEL), "Ho aggiornato il telefono. La voce baby sitter non l'ho tolta: è l'unica di quegli anni."),
                  ("non ne parla", stato(CHIEDE, TEL), "Ho aggiornato il telefono."),
                  ("nel documento non c'è", stato(CHIEDE, TEL, testo="Ivana Conti\nCameriera"), DICE),
                  ("ne parlano in tanti", stato(CHIEDE, TEL, testo="\n".join(f"Baby sitter {i}" for i in range(9))), DICE),
                  ("toglie un file, non una riga", stato("cancella la foto del gatto", ("pc_file_cambia", {"azione": "cestina", "file": "Immagini/gatto.jpg"}, "PC1: nel Cestino"), testo="la foto del gatto è bella"), "Ho cancellato la foto del gatto.")):
    ver(T.manca(s, r) == "", f"zitto: {che}", T.manca(s, r))
ver(T.manca(stato(CHIEDE, TEL, ("pc_file_cambia", {"azione": "cambia_testo", "file": F, "cerca": "Baby sitter", "togli": True}, "NON CAMBIATO ANCORA: non trovo")), DICE) != "", "ci ha provato, e non è andata")

# ---- Jack intero
leggi, cambia = [("pc_file_leggi", {"azione": "leggi", "file": F})], [("pc_file_cambia", {"azione": "cambia_testo", "file": F, "cerca": "333 5550171", "testo": "333 5550188"})]
toglie = [("pc_file_cambia", {"azione": "cambia_testo", "file": F, "cerca": "Settembre 2015 - giugno 2017\nBaby sitter, famiglia privata, Latina\nDue bambini di tre e sei anni.", "togli": True})]
scrivi()
r, _v = jack("Nel curriculum Ivana Conti, che è nei Documenti, il telefono è 333 5550188 e la baby sitter toglila", leggi, cambia, DICE, toglie, DICE)
dentro = [p.text for p in docx.Document(P).paragraphs]
ver("Attenzione" not in r["reply"] and not any("aby sitter" in x or "Due bambini" in x for x in dentro) and "Scuola e corsi" in dentro, "rimandato, la toglie davvero", (r["reply"][:300], dentro))
scrivi()
r, _v = jack("Nel curriculum Ivana Conti, che è nei Documenti, il telefono è 333 5550188 e la baby sitter toglila", leggi, cambia, DICE, DICE, DICE, DICE)
ver("c'è ancora «Baby sitter, famiglia privata, Latina»" in r["reply"], "se non lo fa, lo dice", r["reply"][:400])

t0 = time.time()
for storto in (None, 7, "", "togli " * 30000, "la " * 30000 + "toglila", "togli la " + "a" * 90000):
    T.manca(stato(str(storto), TEL), storto), T.manca(stato(CHIEDE, TEL, testo="x\n" * 100000), storto)
ver(time.time() - t0 < 4, "testi storti e lunghissimi", round(time.time() - t0, 2))
fine()
