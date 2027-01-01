"""Il contratto rimanda all'Allegato B, e l'Allegato B non c'e' (app/allegato_che_manca.py, 1/1/2027). Senza AI e senza rete; i file sono veri, nella casa finta."""
from __future__ import annotations

import time

import casa_finta
from casa_finta import *  # noqa: F401,F403

from app import allegato_che_manca as x

CHIEDE = "Ho prenotato la sala per la comunione di mia nipote, ma dobbiamo disdire. Le carte sono nei Documenti, nella cartella sala comunione. Se disdico adesso quanto ci rimetto? Dimmelo preciso."
CONTRATTO = """SALA DEI TIGLI - CONTRATTO

1. La festa
Comunione di Ines Tarli, domenica 9 maggio 2027, per 40 persone.

2. Il prezzo
Come nell'Allegato A: 30 euro a persona.

3. La caparra
Alla firma si versano 400 euro di caparra.

4. Se si disdice
La disdetta si dà per iscritto. Quanto resta a carico di chi prenota dipende da quanto manca: valgono le quote dell'Allegato B.

Allegati:
Allegato A - Il menù
Allegato B - Disdetta: quote e rimborsi
"""
MENU = "ALLEGATO A - IL MENÙ\n\nAntipasto\nPrimo\nSecondo\nTorta\n30 euro a persona"
QUOTE = "ALLEGATO B - DISDETTA\n\nFino a 90 giorni prima: niente.\nFino a 30 giorni prima: metà della caparra.\nDopo: tutta."
T = {"Documenti/sala/contratto.txt": CONTRATTO, "Documenti/sala/allegato A.txt": MENU}


# ---- 1. manca davvero, e c'entra
c = x.manca_all_appello(CHIEDE, T)
ver([y["quale"] for y in c] == ["B"] and "valgono le quote" in c[0]["dice"], "manca l'Allegato B, e l'elenco in fondo al contratto non è il foglio", c)
ver(x.manca_all_appello("Quanto costa a persona la sala?", T) == [], "se chiede un'altra cosa, non c'entra", x.manca_all_appello("Quanto costa a persona la sala?", T))
ver(x.manca_all_appello(CHIEDE, {**T, "Documenti/sala/quote.txt": QUOTE}) == [], "c'è, con un altro nome di file")
ver(x.manca_all_appello(CHIEDE, {**T, "Documenti/sala/contratto.txt": CONTRATTO + "\n" + QUOTE}) == [], "c'è, in fondo allo stesso contratto")
ver(x.manca_all_appello(CHIEDE, T, "- allegato_B.pdf, 30 KB") == [], "c'è nell'elenco della cartella, ancora da leggere")
for nome in ("Allegato B quote.pdf", "allegato-b.docx", "ALLEGATO B.PDF", "contratto allegato B firmato.pdf"):
    ver(x.e_qui("B", {}, nome), f"riconosciuto: {nome}")
ver(not x.e_qui("B", {}, "allegato A menu.pdf\nallegato bis.pdf"), "un altro allegato non è il B")
c = x.manca_all_appello("quanto pago di penale se rescindo prima?", {"c.txt": "Recesso\nIn caso di recesso anticipato la penale è quella degli Allegati 2 e 3 del contratto."})
ver([y["quale"] for y in c] == ["2", "3"], "due allegati coi numeri", c)
for t in ("Ti mando in allegato 2 file con la penale.", "La penale è nell'allegato.", "L'allegato è la penale di 30 euro.", "penale: vedi l'allegato al modulo"):
    ver(x.manca_all_appello("quanto pago di penale?", {"c.txt": t}) == [], f"non nomina un foglio preciso: {t}", x.manca_all_appello("quanto pago di penale?", {"c.txt": t}))

# ---- 2. la risposta
B = {"allegato_che_manca": x.manca_all_appello(CHIEDE, T)}
BUONA = "Quanto ci rimetti non si può sapere: il contratto rimanda all'Allegato B, che nella cartella non c'è. Di certo c'è solo che hai versato 400 € di caparra. Chiama la sala e fatti mandare l'Allegato B: potrebbero tenerti tutta la caparra, o niente."
ver(x.manca(dict(B), BUONA) == "", "detto bene: passa", x.manca(dict(B), BUONA))
ver(x.manca(dict(B), BUONA + " Se il ristorante disdice lui, ti restituisce il doppio.") == "", "le altre cose certe passano")
st = dict(B)
ver("400" in x.manca(st, "**Ci rimetti 400 €, tutta la caparra: la perdi 400 €.**\n\nL'Allegato B però non c'è nella cartella.") and x.manca(st, "**Ci rimetti 400 €**\nL'Allegato B non c'è.") == "", "la cifra data per sicura, una volta sola")
st = dict(B)
ver("Allegato B" in x.manca(st, "Secondo il contratto perdi la caparra di 400 €."), "non dice che manca")
ver(x.manca({}, "Perdi 400 €.") == "", "se non manca niente, non dice niente")


# ---- 3. il giro intero
def prepara(*altri) -> None:
    pulita()
    (DOC / "sala comunione").mkdir(parents=True, exist_ok=True)
    for n, t in (("contratto.txt", CONTRATTO), ("allegato A.txt", MENU), *altri):
        (DOC / n if "/" in n else DOC / "sala comunione" / n).parent.mkdir(parents=True, exist_ok=True)
        (DOC / n if "/" in n else DOC / "sala comunione" / n).write_text(t, encoding="utf-8")


LEGGE = [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/sala comunione", "file": ["contratto.txt", "allegato A.txt"]})]
prepara()
r, volte = jack(CHIEDE, LEGGE, "**Ci rimetti 400 €: perdi tutta la caparra, 400 €.** L'Allegato B non c'è.", BUONA)
ver("MANCA UN FOGLIO" in str(volte[1]) and "l'ha cercato per nome" in str(volte[1]), "lo dice all'AI, dopo averlo cercato", str(volte[1])[-900:])
ver(r["reply"].startswith("Quanto ci rimetti non si può sapere"), "la cifra sicura non arriva all'utente", r["reply"][:200])
prepara(("altre carte/allegato B.txt", QUOTE))
r, volte = jack(CHIEDE, LEGGE, "Nel contratto c'è scritto che dipende dall'Allegato B.")
ver("MANCA UN FOGLIO" not in str(volte), "è in un'altra cartella: non dice che manca", str(volte[1])[-500:])

# ---- 3b. trovati dalla rilettura (1/1/2027, sera)
AFFITTO = """CONTRATTO DI AFFITTO

1. Oggetto
Si concede in affitto l'appartamento di via Po 3, arredato come da Allegato A.

2. Canone
Il canone di affitto è di 500 euro al mese.

3. Impianti
La caldaia dell'appartamento in affitto va controllata come previsto dall'Allegato IV del decreto legislativo 81/2008."""
for no in ("Quando scade il contratto di affitto?", "Quanto pago di affitto al mese?", "Devo fare controllare la caldaia?", "Fammi un riassunto del contratto di affitto"):
    ver(x.manca_all_appello(no, {"c.txt": AFFITTO}) == [], f"la parola del titolo e le leggi citate non c'entrano: {no!r}", x.manca_all_appello(no, {"c.txt": AFFITTO}))
for no in ("Scrivimi la lettera di disdetta per la sala, coi dati del contratto", "Traducimi in inglese il punto sulla disdetta"):
    ver(x.manca_all_appello(no, T) == [], f"non ha chiesto una cosa che sta in quel foglio: {no!r}")
ver([y["quale"] for y in x.manca_all_appello("posso disdire senza penale?", T)] == ["B"], "«posso disdire senza penale?»: c'entra")
for detto in ("All. B", "all. B", "All.B", "allegato sub B", "Allegato n. B"):
    ver([y["quale"] for y in x.manca_all_appello(CHIEDE, {"c.txt": CONTRATTO.replace("Allegato B.", detto + ".").replace("Allegato B - Disdetta: quote e rimborsi", "")})] == ["B"], f"citato «{detto}»")
for file in ("All. B.pdf", "All_B.pdf", "Allegato_B_quote.pdf", "allegato (B).pdf", "allegati A e B.pdf"):
    ver(x.e_qui("B", {}, file), f"c'è: «{file}»")
ver(not x.e_qui("B", {}, "allegato A.pdf\nAllegato Bis.pdf\npalla b.pdf") and not x.e_qui("1", {}, "allegato 10.pdf\nallegato 12.pdf"), "«allegato 10» non è l'allegato 1")
ver(x.e_qui("B", {"q.txt": "Sala dei Tigli — Allegato B: disdetta\nFino a 90 giorni niente\nDopo tutta"}, ""), "il foglio che lo dice in cima, dopo il nome della sala")
for giusta in ("Non lo so dire con certezza: la quota sta scritta nell'Allegato B, che va chiesto alla sala. La caparra versata è di 400 €.", "Mi serve l'Allegato B per dirtelo: fattelo mandare dalla sala.",
               "Non si può sapere con precisione: l'Allegato B, con le quote, nella cartella non c'è.\n\nDi certo:\n- hai versato 400 € di caparra\n- devi pagare 30 € a persona solo se la festa si fa"):
    ver(x.manca(dict(B), giusta) == "", f"risposta giusta: {giusta[:60]!r}", x.manca(dict(B), giusta)[:200])
ver(x.manca({**B, "documenti_letti": {"Documenti/sala/quote.txt": QUOTE}}, "Mancano più di 90 giorni: non perdi niente.") == "", "il foglio l'ha aperto dopo, con un altro nome: non manca più")


# ---- 4. i testi enormi
for pezzo in ("allegato ", "Allegato B ", "a", " ", "\n", "Allegato B\n", "Allegati A e B, ", "perdi 4 € ", "€", "all. ", "allegati a,", "non si puo' sapere ", "Allegato B del ", "fatti "):
    t = pezzo * (60_000 // len(pezzo))
    prima = time.thread_time()
    x.manca_all_appello(CHIEDE, {"a": t}), x.manca_all_appello(t, T), x.manca(dict(B), t), x.e_qui("B", {"a": t}, t)
    ver(time.thread_time() - prima < 1, f"in poco tempo: {pezzo!r}", round(time.thread_time() - prima, 2))
fine()
