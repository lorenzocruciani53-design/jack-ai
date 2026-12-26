"""«✓ Prova slittata al 21 gennaio», e il 21 non l'ha scritto da nessuna parte (app/giorno_mai_messo.py, 26/12/2026). AI finta, programma finto, nomi inventati.

    python tests/test_giorno_mai_messo.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import FATTI, esci, jack, ver, visti  # noqa: E402
from programma_sartoria import CHIESTO, Sartoria  # noqa: E402

from app import giorno_mai_messo as G  # noqa: E402

GUARDA = [("pc_elementi", {})]
clic = lambda nome: [("pc_clicca_elemento", {"nome": nome})]  # noqa: E731
scrivi = lambda nome, testo: [("pc_scrivi_testo", {"nome": nome, "testo": testo, "sostituisci": True})]  # noqa: E731
BUGIA = "✓ Misure di Olga Ferrero corrette: vita da 74 a 78\n✓ Prova slittata a giovedì 21 gennaio 2027\n\nNon manca nulla."
registrate = lambda: [x[1:] for x in FATTI if x[0] == "registra"]  # noqa: E731

# ---- le mosse vere dell'AI: la vita si', la prova mai toccata, e diceva fatto per tutte e due
s = Sartoria(linguetta="Lavoro")
r, v = jack(s, CHIESTO, GUARDA, clic("Misure"), scrivi("Vita (cm)", "78"), clic("Registra"), BUGIA, scrivi("Prova il", "21/01/2027"), clic("Registra"), "Fatto: la vita di Olga Ferrero è 78 e la prova è il 21 gennaio 2027.")
ver(registrate()[-1:] == [("Olga Ferrero", "Cappotto", "78", "21/01/2027")], "glielo dice, e la seconda volta lo mette davvero", (registrate(), visti(v)[-2:]))
nota = next((str(m.get("content")) for m in v[-1] if "non l'hai messo da nessuna parte" in str(m.get("content"))), "")
ver('"nome": "Prova il", "testo": "21/01/2027"' in nota and "«Lavoro»" in nota, "con la chiamata gia' pronta, nel campo giusto", nota)
ver("Attenzione" not in r["reply"], "se poi lo fa, nessuna nota", r["reply"])
s = Sartoria(linguetta="Lavoro")
r, v = jack(s, CHIESTO, GUARDA, clic("Misure"), scrivi("Vita (cm)", "78"), clic("Registra"), BUGIA, BUGIA, BUGIA, BUGIA, BUGIA)
ver("Attenzione: «21 gennaio 2027» non risulta scritto da nessuna parte." in r["reply"] or "slittata" not in r["reply"], "se insiste, l'utente lo sa", r["reply"])

# ---- da solo
S = lambda *fatti, letti=(): {"fatti_pc": list(fatti), "letti_pc": list(letti), "nomi_attivi": "pc_scrivi_testo", "messages": []}  # noqa: E731
F = lambda nome, a="{}", e="Fatto.": (nome, a, e)  # noqa: E731
CH = "Sposta la prova di Olga a giovedì 21 e correggi la vita."
for stato, risposta, si, perche in (
        (S(F("pc_scrivi_testo", '{"nome": "Vita", "testo": "78"}')), "Ho spostato la prova: è stata spostata al 21 gennaio 2027.", True, "mai scritto"),
        (S(F("pc_scrivi_testo", '{"nome": "Prova il", "testo": "21/01/2027"}')), "La prova è stata spostata al 21 gennaio 2027.", False, "scritto in un campo"),
        (S(F("pc_browser_clicca", '{"nome": "21"}')), "La prova è stata spostata al 21 gennaio 2027.", False, "cliccato nel calendario"),
        (S(F("pc_clicca_elemento", '{"nome": "Registra"}'), letti=["campo di testo: Prova il (contiene «21/01/2027»)"]), "La prova è stata spostata al 21 gennaio 2027.", False, "si vede sullo schermo"),
        (S(F("pc_clicca_elemento", '{"nome": "Registra"}'), letti=["Errore: qui non c'e' «21 gennaio»"]), "La prova è stata spostata al 21 gennaio 2027.", True, "un errore che lo nomina non vuol dire messo"),
        (S(F("pc_scrivi_testo", '{"nome": "Vita", "testo": "78"}')), "La prova del 21 gennaio non è stata spostata.", False, "dice che non l'ha fatto"),
        (S(F("pc_scrivi_testo", '{"nome": "Vita", "testo": "78"}')), "Vuoi che la prova sia spostata al 21 gennaio 2027?", False, "lo chiede"),
        (S(F("pc_scrivi_testo", '{"nome": "Vita", "testo": "78"}')), "La vita è stata corretta. Ricordati che la prova è stata fissata il 3 marzo 2027.", False, "un giorno che l'utente non ha detto"),
        (S(F("pc_scrivi_testo", '{"nome": "Vita", "testo": "78"}')), "Vita corretta: 78.", False, "nessun giorno"),
        (S(F("pc_passi", '{"passi": [' + "x" * 380 + " […]")), "La prova è stata spostata al 21 gennaio 2027.", False, "una chiamata lunga di cui resta solo l'inizio: non si sa"),
        (S(), "La prova è stata spostata al 21 gennaio 2027.", False, "non ha fatto niente: ci pensano gli altri controlli"),
        (S(F("pc_scrivi_testo", '{"nome": "Waist", "testo": "78"}')), "✅ Fitting moved to 21 January 2027", True, "in inglese")):
    ver(bool(G.manca(stato, risposta, CH)) is si, f"{'lo dice' if si else 'zitto'}: {perche}", G.manca(stato, risposta, CH))
for valore, atteso in (("12/01/2027", "21/01/2027"), ("12.01.27", "21.01.27"), ("2027-01-12", "2027-01-21")):
    ver(G._come(valore, 2027, 1, 21) == atteso, f"scritto come nel campo: {valore}", G._come(valore, 2027, 1, 21))
for strano in (None, 5, "", "x" * 50_000, "✓ " * 9000, "✓ 21 gennaio 2027 " * 900):
    G.manca(S(F("pc_scrivi_testo")), strano, CH), G.verita(S(F("pc_scrivi_testo")), strano, None)
esci()
