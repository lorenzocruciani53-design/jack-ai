"""I difetti di Jack (non dell'AI) trovati il 27/12/2026 in lavori mai visti: una prova fissa per ognuno, con parole diverse da quelle del lavoro in cui si sono visti."""
import casa_finta
from casa_finta import fine, ver

from app import ai_router as r, cambi_di_parole, nella_cartella, ora_giusta


# ---- il nome del PC scritto male
def scelto(chiesto, voluto, *pc):
    e = r._pc_scelto({"pc_utente": [{"nome": x, "id": x + "-id", "acceso": True} for x in pc], "chiesto": chiesto, "richiesta_intera": chiesto}, voluto)
    return e if isinstance(e, str) else e["nome"]


for chiesto, voluto, pc, atteso in (
        ("cambia l'ordine 1204", "1", ["PC1"], "PC1"), ("cambia l'ordine 1204", "1", ["Portatile di Marta"], "Portatile di Marta"), ("apri Word", "computer", ["Casa"], "Casa"),
        ("apri Word", "PC 2", ["PC1", "PC2"], "PC2"), ("apri Word", "casa", ["Casa", "Ufficio"], "Casa")):
    ver(scelto(chiesto, voluto, *pc) == atteso, f"PC «{voluto}» fra {pc}: {atteso}", scelto(chiesto, voluto, *pc))
for chiesto, voluto, pc in (("apri Word sul PC dell'ufficio", "ufficio", ["Casa"]), ("apri Word sul PC 2", "2", ["Casa"]), ("apri Word", "Ufficio", ["Casa"]), ("apri Word", "3", ["PC1", "PC2"]),
                            ("apri Word", "computer", ["Casa", "Ufficio"]), ("apri Word", "1", [])):
    ver(scelto(chiesto, voluto, *pc).startswith("Non trovo il PC"), f"PC «{voluto}» fra {pc}: non si tira a indovinare", scelto(chiesto, voluto, *pc))
ver("«Casa»" in scelto("apri Word", "Ufficio", "Casa"), "e con un PC solo dice come si chiama")

# ---- l'ora di un'altra cosa, detta per spiegare
for t in ("Niente cena, che alle 20 ci aspettano i miei", "Iscrivimi alla gara di domenica, tanto alle 14 devo andare via", "Prenota il campo, perché alle 6 e mezza lavoro"):
    ver(ora_giusta.ore_dette(t) == {}, f"non e' l'ora della prenotazione: {t}", ora_giusta.ore_dette(t))
for t, k in (("Prenota alle 17, che alle 19 devo uscire", (5, 0)), ("Un tavolo a mezzogiorno per due", (0, 0)), ("Il dentista alle 16:30", (4, 30)), ("Prenota la visita che c'è alle 9", (9, 0)), ("Il treno che parte alle 7:40", (7, 40))):
    ver(list(ora_giusta.ore_dette(t)) == [k], f"e' la sua: {t}", ora_giusta.ore_dette(t))

# ---- un tetto di spesa non e' un prezzo da cambiare
a = {"file": ["lettera.docx"], "cerca": "Cordiali saluti", "testo": "Cordiali saluti, Marta"}
for t in ("Non può spendere più di 700 euro al mese", "Solo quelli che costano meno di 30 euro", "Trovami le case sotto casa, non più di 500 € al mese"):
    ver(not cambi_di_parole.numeri(t, a), f"si puo' scrivere: {t}", cambi_di_parole.numeri(t, a))
for t in ("Aumenta tutti i prezzi di 2 euro", "Metti 2 euro in più a tutti", "Più di 30 euro non deve costare niente: abbassa tutto di 5 euro"):
    ver(cambi_di_parole.numeri(t, a), f"resta fermo: {t}")
ver(not cambi_di_parole.numeri("Aumenta tutti i prezzi di 2 euro", a, ["Documenti/Lettera.docx"]), "un documento appena creato si finisce come si vuole")

# ---- «e mettila sul desktop» in fondo, col lavoro diviso in tappe
TAPPA = "Le case sono in elenco.xlsx, nei Documenti. Scrivi una lettera in Word con quelle adatte."
for coda, posto in ((" Firmala Anna Riva, e mettila sul desktop.", "Desktop"), (" Salvala nei Download.", "Download"), (" Firmala Anna Riva.", "Documenti"), (" Poi mettila via.", "Documenti")):
    d = nella_cartella.dove({"richiesta_intera": TAPPA + coda}, TAPPA)
    ver(d[0] == posto, f"«{coda.strip()}»: {posto}", d)
DUE = TAPPA + " Poi fammi una relazione in Word e mettila sul desktop."
ver(nella_cartella.dove({"richiesta_intera": DUE}, TAPPA)[0] == "Documenti", "due documenti: il posto dell'altro non e' il suo", nella_cartella.dove({"richiesta_intera": DUE}, TAPPA))
fine()
