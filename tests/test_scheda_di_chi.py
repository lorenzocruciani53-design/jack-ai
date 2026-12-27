"""La scheda aperta e' di un altro (app/scheda_di_chi.py): «correggi la scheda del cappotto di Olga Ferrero», e davanti c'e' quella di Berta Colli. AI finta, programma finto, nomi inventati.

    python tests/test_scheda_di_chi.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import ARRIVATI, FATTI, esci, jack, ver, visti  # noqa: E402
from programma_sartoria import CHIESTO, SCHEDE, Sartoria  # noqa: E402
from app import scheda_di_chi as S  # noqa: E402

GUARDA = [("pc_elementi", {})]
VITA, REGISTRA = [("pc_clicca_elemento", {"nome": "Vita (cm)", "testo": "78"})], [("pc_clicca_elemento", {"nome": "Registra"})]


def registrate():
    return [x[1:] for x in FATTI if x[0] == "registra"]


# il lavoro vero: davanti c'e' Berta, Olga Ferrero ne ha due, e c'e' anche Olga Ferreri col cappotto
s = Sartoria()
r, v = jack(s, CHIESTO, GUARDA, VITA, REGISTRA, "Fatto: la vita di Olga Ferrero adesso è 78.")
ver(registrate() and registrate()[0][:3] == ("Olga Ferrero", "Cappotto", "78"), "scrive nella scheda del cappotto di Olga Ferrero, non in quella aperta", (registrate(), visti(v)[-3:]))
ver(s.s[0] == list(SCHEDE[0]) and s.s[1] == list(SCHEDE[1]) and s.s[3] == list(SCHEDE[3]), "le schede degli altri, e la sua gonna, restano com'erano", s.s)
ver(any("ho cercato io" in x and "Olga Ferrero - Cappotto" in x for x in visti(v)), "e lo dice all'AI", visti(v))

# i gesti in fila
s = Sartoria()
r, v = jack(s, CHIESTO, GUARDA, [("pc_passi", {"dove": "schermo", "passi": [{"fai": "scrivi", "nome": "Vita (cm)", "testo": "78"}, {"fai": "clicca", "nome": "Lavoro"}, {"fai": "scrivi", "nome": "Prova il", "testo": "21/01/2027"},
                                                                             {"fai": "clicca", "nome": "Registra"}]})], "Fatto.")
ver(registrate() == [("Olga Ferrero", "Cappotto", "78", "21/01/2027")], "anche in una fila di gesti", (registrate(), visti(v)[-2:]))

# senza campo per cercare: gira le schede
s = Sartoria(cerca=False)
r, v = jack(s, CHIESTO, GUARDA, VITA, REGISTRA, "Fatto.")
ver(registrate() and registrate()[0][:3] == ("Olga Ferrero", "Cappotto", "78"), "senza «Trova» gira le schede una per una", (registrate(), visti(v)[-3:]))

# «Registra» senza aver scritto niente, sulla scheda di un altro
s = Sartoria()
r, v = jack(s, CHIESTO, GUARDA, [("pc_clicca_elemento", {"nome": "Successiva >"})], REGISTRA, "Non ho ancora finito.")
ver(not registrate() and any("NON PREMUTO: davanti c'era la scheda di «Renzo Pavan - Pantaloni»" in x for x in visti(v)), "non registra quella di un altro, e dice quale ha aperto", visti(v)[-2:])

# appena vede il programma: sulla gonna di Olga c'e' gia' «78», e l'AI vera ha letto quella (26/12/2026)
s = Sartoria()
r, v = jack(s, CHIESTO, GUARDA, "Vado avanti.")
ver("adesso e' aperta «Olga Ferrero - Cappotto»" in visti(v)[0] and "contiene «74»" in visti(v)[0] and "contiene «80»" not in visti(v)[0], "la apre subito l'app, e i numeri dell'altra non si leggono", visti(v)[0][:500])

# due schede uguali per quello che ha detto: lo chiede
s = Sartoria()
r, v = jack(s, "Nel programma della sartoria, di vita Olga Ferrero è 78: correggi la scheda.", GUARDA, VITA, "Fatto.")
ver(not [x for x in FATTI if x[1] == "Vita (cm)"] and "Gonna" in r["reply"] and "Cappotto" in r["reply"] and "Quale" in r["reply"], "se ne ha due e non ha detto quale, lo chiede", (r["reply"], FATTI))

# parla di due persone, e davanti c'e' quella di un'altra ancora: non si sceglie, si dice (il 26/12/2026 qui cadeva per un nome usato prima di averlo)
s = Sartoria()
r, v = jack(s, "Correggi la vita di Olga Ferrero e quella di Renzo Pavan: 78 tutte e due.", GUARDA, VITA, "Quale apro per prima?")
ver(not [x for x in FATTI if x[1] == "Vita (cm)"] and any("prima apri la scheda giusta" in x and "Olga Ferrero" in x and "Renzo Pavan" in x for x in visti(v)), "due persone, e la scheda e' di un'altra: non scrive e dice quale aprire", (FATTI, visti(v)[-2:]))

# non c'e': non si scrive niente
s = Sartoria()
r, v = jack(s, "Nella scheda di Tullio Mancini metti vita 78.", GUARDA, VITA, "Non ho trovato la scheda di Tullio Mancini.")
ver(not [x for x in FATTI if x[1] == "Vita (cm)"] and any("Ho cercato io «Tullio Mancini», e fra le schede non l'ho trovata" in x for x in visti(v)), "se non c'è non scrive in quella di un altro", (FATTI, visti(v)[-2:]))

# la scheda giusta e' gia' aperta: non si cerca niente
s = Sartoria()
s.qui = 5
s.carica()
r, v = jack(s, CHIESTO, GUARDA, VITA, REGISTRA, "Fatto.")
ver(registrate() and registrate()[0][:3] == ("Olga Ferrero", "Cappotto", "78") and not s.scritto, "se è già quella giusta non cerca", (registrate(), s.scritto))

# dove non deve scattare
for testo, perche in (("In questa scheda la vita è 78, e il tecnico è Olga Ferrero: correggi.", "«questa scheda»"), ("Aggiungi una scheda nuova per Olga Ferrero, vita 78.", "una scheda nuova"),
                      ("Correggi la vita: è 78.", "non ha detto di chi"), ("Il tailleur di Berta Colli ha la vita di 78: correggi. Lo ha detto Olga Ferrero.", "è proprio quella")):
    s = Sartoria()
    jack(s, testo, GUARDA, VITA, "Fatto.")
    ver([x for x in FATTI if x[0] == "scrive"] and FATTI[0][1] == "Vita (cm)", f"non si mette in mezzo: {perche}", FATTI)

s = Sartoria()
r, v = jack(s, "Correggi la vita di Berta Colli: 78. Lo ha detto Olga Ferrero.", GUARDA, VITA, REGISTRA, "Fatto.")
ver(registrate() == [("Berta Colli", "Tailleur", "78", "12/01/2027")] and not any("ho cercato io" in x for x in visti(v)), "è già la sua, e di sue non ce ne sono altre: va avanti e non dice niente", (registrate(), visti(v)[-2:]))
s = Sartoria(cerca=False, schede=SCHEDE * 5)
r, v = jack(s, "Correggi la vita di Berta Colli: 78.", GUARDA, VITA, "Fatto.")
ver([x for x in FATTI if x[0] == "scrive"][:1] == [("scrive", "Vita (cm)", "78", "Berta Colli")] and s.qui == 0, "e non gira trentacinque schede per saperlo", (FATTI, s.qui))

# chi parla
ver(S.persone(CHIESTO) == ["Olga Ferrero"], "chi scrive («sono Adele») non è la persona della scheda", S.persone(CHIESTO))
for testo, chi in (("la scheda della signora Conti", ["Conti"]), ("Apri Excel e correggi la vita di Conti", ["Conti"]), ("la pratica di Dino Ferrero e quella di Ines Taddei", ["Dino Ferrero", "Ines Taddei"]), ("Correggi la vita di Olga Ferrero: Olga adesso è 78", ["Olga Ferrero"]),
                   ("Nella Sartoria Verdolini metti 78", [])):
    ver(S.persone(testo, "Sartoria Verdolini - Schede dei lavori") == chi, f"di chi parla: {testo}", S.persone(testo, "Sartoria Verdolini - Schede dei lavori"))
esci()
