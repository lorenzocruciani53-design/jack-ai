"""Una riga che c'e' gia' nel foglio non si riaggiunge (app/gia_nel_foglio.py, 26/12/2026). Senza AI: il foglio e' vero, in una cartella temporanea. I nomi sono inventati."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casa_finta as K  # noqa: E402
import openpyxl  # noqa: E402

from app import gia_nel_foglio as G, ragionamento  # noqa: E402

ver = K.ver
CHIESTO = "Dentro Attestati fammi un foglio Excel con la persona, il corso e la scadenza, in ordine dalla scadenza più vecchia."
F_ = "Documenti/Attestati/Scadenze.xlsx"
RIGHE = [{"Persona": "Denis Galli", "Corso": "lavori in quota", "Scadenza": "06/11/2026"}, {"Persona": "Marco Bruni", "Corso": "primo soccorso", "Scadenza": "12/02/2027"},
         {"Persona": "Marco Bruni", "Corso": "uso del carrello elevatore", "Scadenza": "20/05/2028"}]


def st(chiesto=CHIESTO, scritte=RIGHE, documenti=None):
    s = {"richiesta_intera": chiesto, "chiesto": chiesto, "documenti_letti": documenti or {}}
    if scritte:
        s["scritti_davvero"] = [{"testo": "\n".join(" ".join(r.values()) for r in scritte), "detto": "", "file": "scadenze", "nuovo": False}]
    return s


def vuole(chiesto=CHIESTO, riga=RIGHE[2], **altro):
    return {"file": F_, "che": "aggiungi", "righe": [riga], "anche_doppie": True, **altro}


# ---- quando «anche_doppie» vale, e quando no
ver("anche_doppie" not in G.prima(st(), vuole(), CHIESTO), "la riga l'ha gia' scritta Jack in questa richiesta: non entra due volte")
ver("anche_doppie" not in G.prima(st(), vuole(riga={**RIGHE[2], "Stato": "in scadenza"}), CHIESTO), "nemmeno con una colonna in piu'")
ver(G.prima(st(scritte=()), vuole(), CHIESTO).get("anche_doppie") is True, "nel foglio c'era da prima: decide l'AI, come sempre")
ver("anche_doppie" in G.prima(st(), vuole(riga={"Persona": "Teresa Orsini", "Corso": "primo soccorso", "Scadenza": "21/01/2028"}), CHIESTO), "una riga che non ha scritto lui")
for frase in ("Aggiungi un'altra riga uguale per Marco Bruni.", "Mettila due volte, la riga di Marco: aggiungila anche se c'è già.", "Duplica la riga del carrello elevatore.", "Copia la riga di Marco Bruni e aggiungila sotto.", "Segna l'affitto ogni mese, da gennaio a marzo.",
              "Aggiungi una riga identica a quella di Marco.", "Add the same row again.", "Aggiungi una riga uguale alla terza."):
    ver(G.prima(st(frase), vuole(), frase).get("anche_doppie") is True, f"la vuole due volte: «{frase}»")
SPESE = {"Documenti/spese.txt": "SPESE DI IERI\ncaffè bar Verdolini 1,20\npranzo 14,00\ncaffè bar Verdolini 1,20"}
caffe = {"Cosa": "caffè", "Dove": "bar Verdolini", "Importo": "1,20"}
ver(G.prima(st("Segna le spese di ieri nel foglio.", (caffe,), SPESE), vuole(riga=caffe), "Segna le spese di ieri nel foglio.").get("anche_doppie") is True, "negli appunti c'e' scritta due volte: due volte va nel foglio")
ver("anche_doppie" not in G.prima(st("Segna le spese di ieri nel foglio.", (caffe,), {"Documenti/spese.txt": "caffè bar Verdolini 1,20\npranzo 14,00"}), vuole(riga=caffe), "Segna le spese di ieri nel foglio."), "negli appunti c'e' una volta sola")
for a in ({"che": "compila", "righe": RIGHE, "anche_doppie": True}, {"che": "aggiungi", "righe": RIGHE}, {"che": "aggiungi", "anche_doppie": True}, {"che": "aggiungi", "righe": "x", "anche_doppie": True}, {}):
    ver(G.prima(st(), dict(a), CHIESTO) == a, f"non tocca le altre chiamate: {str(a)[:60]}")

# ---- come si dice
NO = ("Errore: Documenti/Attestati/Scadenze.xlsx: questa riga c'e' gia' nel foglio: Marco Bruni | uso del carrello elevatore | 20/05/2028 (riga 4). Solo se l'utente le vuole davvero due volte, ripeti con «anche_doppie»: true. Non ho cambiato niente.\n"
      "Il file e' fatto cosi'. Foglio «Foglio 1»: nomi delle colonne alla riga 1: A «Persona», B «Corso», C «Scadenza».")
d = G.detto(st(), vuole(), NO)
ver(d.startswith("NON CAMBIATO: questa riga c'e' gia' nel foglio, e va bene cosi': Marco Bruni | uso del carrello elevatore | 20/05/2028 (riga 4).") and "anche_doppie" not in d and "Il file e' fatto cosi'" in d and "rispondi adesso" in d, "il no del PC diventa «va bene cosi'»", d)
ver(ragionamento.fallito("pc_foglio", d) and ragionamento.dice_che_fare(d), "conta come non fatto, ma senza «non arrenderti»", (ragionamento.fallito("pc_foglio", d), ragionamento.dice_che_fare(d)))
q = ragionamento.Quaderno("x")
q.registra("pc_foglio", vuole(), d)
ver(not q.gia_fallito("pc_foglio", vuole()), "rifatta uguale dice ancora «c'e' gia'», non «cambia strategia»")
ver("«anche_doppie»: true" in G.detto(st(scritte=()), vuole(), NO), "c'era da prima: il modo di metterla due volte resta scritto")
due = NO.replace("questa riga c'e'", "queste righe ci sono").replace("(riga 4)", "(riga 4), Denis Galli | lavori in quota | 06/11/2026 (riga 2)")
ver(G.detto(st(), vuole(), due).startswith("NON CAMBIATO: queste righe ci sono gia' nel foglio") and "Non riaggiungerle" in G.detto(st(), vuole(), due), "anche piu' d'una", G.detto(st(), vuole(), due))
comp = NO.replace(". Solo se", ". Per scrivere nelle loro caselle non si aggiungono: ripeti con «che»: «compila» e le stesse «righe». Solo se")
ver("ripeti con «che»: «compila»" in G.detto(st(), vuole(), comp) and "Non riaggiungerla" not in G.detto(st(), vuole(), comp), "la riga c'e' ma con altro dentro: si completa", G.detto(st(), vuole(), comp))
meta = "Errore: x.xlsx: 1 delle 3 righe da aggiungere ci sono gia' nel foglio: Marco Bruni | primo soccorso (riga 3). Le altre 2 sono nuove: aggiungi solo quelle. Solo se l'utente le vuole davvero due volte, ripeti con «anche_doppie»: true"
for uguale in (meta, "PC1: Aggiunta 1 riga in x.xlsx", "Errore: Non trovo «x.xlsx»", "", None):
    ver(G.detto(st(), vuole(), uguale) == uguale, f"il resto resta com'e': {str(uguale)[:50]}")

# ---- una richiesta intera, col foglio vero: l'AI insiste, e il foglio resta giusto
D = K.DOC / "Attestati"


def righe():
    return [[c for c in r] for r in openpyxl.load_workbook(D / "Scadenze.xlsx").active.iter_rows(min_row=2, values_only=True)]


def prova(chiesto, *mosse):
    K.pulita()
    D.mkdir(exist_ok=True)
    w = openpyxl.Workbook()
    w.active.append(["Persona", "Corso", "Scadenza"])
    w.save(D / "Scadenze.xlsx")
    return K.jack(chiesto, *mosse)


METTE = [("pc_foglio", {"file": F_, "che": "aggiungi", "righe": RIGHE})]
ANCORA = [("pc_foglio", {"file": F_, "che": "aggiungi", "righe": [RIGHE[2]]})]
DOPPIA = [("pc_foglio", {"file": F_, "che": "aggiungi", "righe": [{**RIGHE[2]}], "anche_doppie": "True"})]
r, volte = prova("Nel foglio Scadenze.xlsx, in Documenti/Attestati, aggiungi le righe dei tre attestati: persona, corso e scadenza.", METTE, ANCORA, DOPPIA, "Ho aggiunto le tre righe.")
detto = "\n".join(str(m.get("content")) for v in volte for m in v if isinstance(m, dict) and m.get("role") in ("tool", "user"))
ver(len(righe()) == 3 and "e va bene cosi'" in detto and "Non arrenderti" not in detto, "insiste con «anche_doppie», e la riga resta una", (righe(), detto[-1200:]))
r, volte = prova("Nel foglio Scadenze.xlsx, in Documenti/Attestati, aggiungi le righe dei tre attestati, e quella del carrello elevatore aggiungila due volte.", METTE, DOPPIA, "Ho aggiunto le righe.")
ver(len(righe()) == 4, "se la vuole due volte entra due volte", righe())

# il foglio era gia' completo, e l'AI vera ci riaggiunge una ditta col nome tagliato (27/12/2026)
r, volte = K.jack("Nei Documenti fammi un foglio Excel, Preventivi: Serramenti Pontelungo 1.551,00 scade il 31/03/2027, Serramenti Acquachiara 1.620,00 scade il 31/03/2027.",
                  [("crea_file", {"formato": "excel", "titolo": "Preventivi", "fogli": [{"nome": "Foglio1", "righe": [["ditta", "prezzo_finito", "scadenza"], ["Serramenti Pontelungo", "1.551,00", "31/03/2027"], ["Serramenti Acquachiara", "1.620,00", "31/03/2027"]]}]})],
                  [("pc_foglio", {"file": "Documenti/Preventivi.xlsx", "che": "aggiungi", "righe": [["ditta", "prezzo_finito", "scadenza"], ["Serramenti Acquachi", "1.620,00", "31/03/2027"]]})], "Fatto.")
nel = [x[0] for x in openpyxl.load_workbook(next(K.DOC.rglob("Preventivi*.xlsx"))).active.iter_rows(min_row=2, values_only=True)]
ver(nel == ["Serramenti Pontelungo", "Serramenti Acquachiara"], "col nome tagliato non entra un'altra volta, e la testata nemmeno", nel)
from app import gia_nel_foglio as G  # noqa: E402
S = {"scritti_davvero": [{"file": "C:/x/Preventivi.xlsx", "testo": "Ditta | Prezzo | Scade\nSerramenti Acquachiara | 1.620,00 | 31/03/2027"}]}
prende = lambda *r: G.nomi_interi(S, {"che": "aggiungi", "file": "Preventivi.xlsx", "righe": [list(r)]})["righe"][0]  # noqa: E731
ver(prende("Serramenti Acquachi", 1620, "31/03/2027")[0] == "Serramenti Acquachiara", "anche col prezzo scritto come numero")
for r in (("Serramenti Acquachi", "1.720,00", "31/03/2027"), ("Serramenti", "1.620,00", "31/03/2027"), ("Serramenti Acquario", "1.620,00", "31/03/2027"), ("Serramenti Acquachi", "1.620,00"), (None, {}, [])):
    ver(prende(*r) == list(r), f"resta com'è: {r}", prende(*r))
K.fine()
