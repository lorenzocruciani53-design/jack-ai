"""Di che cosa parla una ricevuta (di_che_parla.py), e le cartelle appena riempite che non si portano via. Nomi di fantasia."""
import casa_finta as H  # noqa: I001 - per prima: vuota le chiavi
from app import di_che_parla as P, divisa_dall_app as D

ver = H.ver
CHI = ("Nei Documenti ho la cartella Carte, da dividere. Le spese mediche in una cartella Salute, il mutuo e i lavori del bagno in Casa, la scuola e lo sport dei ragazzi in Ragazzi. "
       "Però quelle intestate a mio marito tienimele da parte, tutte in una cartella Ugo. E quelle del 2025 mettile in Vecchie.")
T = {"a.pdf": "PISCINA VERDOLINI\nCorso di nuoto di Bianca: 180,00 euro", "b.pdf": "ISTITUTO COMPRENSIVO VERDOLINI\nContributo scolastico: 40,00 euro", "c.pdf": "FARMACIA VERDOLINI\nMedicinali: 17,85 euro",
     "d.pdf": "IDROTERMICA VERDOLINI\nRifacimento del bagno, impianto idraulico", "e.pdf": "Ricevuta n. 3, 20 euro", "f.pdf": "ISTITUTO COMPRENSIVO VERDOLINI\nVisita al museo, e visita medica scolastica"}
for f, c in {"a.pdf": "Ragazzi", "b.pdf": "Ragazzi", "c.pdf": "Salute", "d.pdf": "Casa", "e.pdf": "", "f.pdf": ""}.items():
    ver(P.voto(CHI, f, T[f]) == c, f"{T[f][:40]!r}: {c or 'non si sa'}", P.voto(CHI, f, T[f]))
C = lambda sicuri, no=None: P.corregge(CHI, T, sicuri, no or {})  # noqa: E731
ver(C({"b.pdf": "Salute"}) == {"b.pdf": "Ragazzi"}, "d'accordo sulla cartella sbagliata: vale quello che c'e' scritto", C({"b.pdf": "Salute"}))
ver(C({}, {"a.pdf": ["Salute", "Ragazzi"]}) == {"a.pdf": "Ragazzi"}, "non d'accordo: decide il voto")
ver(C({"a.pdf": "Ugo", "b.pdf": "Vecchie", "c.pdf": "RESTA"}) == {}, "«intestate a mio marito», «del 2025», «resta»: la merce non c'entra", C({"a.pdf": "Ugo", "b.pdf": "Vecchie", "c.pdf": "RESTA"}))
ver(C({}, {"a.pdf": ["Ragazzi", "Ugo"]}) == {}, "fra la merce e la persona non decide")
ver(C({"a.pdf": "Ragazzi", "c.pdf": "Salute", "e.pdf": "Casa", "f.pdf": "Salute"}) == {}, "quello che e' giusto, o che non si sa, resta")
ver(P.corregge("Dividi le ricette in Dolci e Salati", T, {"a.pdf": "Dolci"}, {}) == {}, "cartelle che non sono di questi generi: niente")
ver(P.corregge("Le bollette in Utenze e la macchina in Auto", {"x.pdf": "Energia elettrica, 210 kWh"}, {"x.pdf": "Auto"}, {}) == {"x.pdf": "Utenze"}, "la luce non e' la macchina")

# ---- le cartelle appena riempite
S = lambda t=CHI: {**H.stato(t), "in_ordine": {"cartella": "Documenti/Carte", "va_in": {"a.pdf": "Ragazzi", "c.pdf": "Salute"}, "dove": {"a.pdf": "Documenti/Carte/Ragazzi", "c.pdf": "Documenti/Carte/Salute"}, "file": ["a.pdf", "c.pdf"]}}  # noqa: E731
VIA = {"azione": "sposta", "file": ["Ragazzi/", "Salute/"], "cartella": "Documenti/Carte", "in": "Documenti"}
ver(D.ferma(S(), VIA).startswith("NON SPOSTATO") and D.ferma(S(), VIA) != "", "portarle via no, nemmeno la seconda volta", D.ferma(S(), VIA))
ver(D.ferma(S(CHI + " Poi sposta le cartelle nuove sul desktop."), VIA) == "", "se l'ha chiesto lui si'")
ver(D.ferma(S(), {**VIA, "file": ["Ragazzi", "altro.pdf"]}) == "" and D.ferma(H.stato(CHI), VIA) == "", "un file che c'era, o una divisione che non ha fatto l'app: come prima")
H.fine()
