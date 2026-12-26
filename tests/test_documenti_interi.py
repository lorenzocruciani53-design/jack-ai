"""I conti dell'app si fanno sul documento intero (26/12/2026). Dodici bolle lette in un colpo arrivano all'AI accorciate: se il conto si facesse su quello che arriva a lei, mancherebbero le righe in fondo;
e di un documento che neanche l'app ha letto tutto, un «in tutto 90 €» sarebbe il totale di un pezzo."""
import re

from casa_finta import SC, fine, leggi, pulita, stato, ver

CONDIZIONI = "Condizioni generali: la merce viaggia a rischio del destinatario, i reclami si mandano per iscritto, il foro competente e' quello della sede del venditore.\n"


def bolla(n, righe):
    return f"Ferramenta Verdolini\nBolla n. {n}\n" + CONDIZIONI * 9 + "\nCodice | Descrizione | Quantità\n" + "\n".join(f"{c} | {d} | {q}" for c, d, q in righe) + "\n"


def cartella(nome, **testi):
    pulita()
    (SC / nome).mkdir()
    for n, t in testi.items():
        (SC / nome / (n + ".txt")).write_text(t, "utf-8")
    return [f"Desktop/{nome}/{n}.txt" for n in testi]


RIGHE = [("V-100", "Viti 4x40", 10), ("D-200", "Dadi M6", 20), ("R-300", "Rondelle larghe", 7)]
QUANTI = "Nella cartella Bolle sul desktop ci sono le bolle di dicembre: per ogni codice dimmi quanti pezzi sono arrivati in tutto."

# ---- dodici bolle in un colpo: all'AI ne arriva solo l'inizio, il conto si fa su tutto
file = cartella("Bolle", **{f"bolla-{5500 + i}": bolla(5500 + i, [(c, d, q + i) for c, d, q in RIGHE]) for i in range(12)})
s = stato(QUANTI)
r = leggi(s, file=file)
ver("continua: per leggerlo tutto" in r and "| Rondelle larghe |" not in r.split("CONTI GIA' FATTI")[0], "all'AI ne arriva solo l'inizio, senza le righe", r[:900])
for codice, _d, q in RIGHE:
    ver(re.search(rf"- {codice}\b[^\n]*: {sum(q + i for i in range(12))}\b", r), f"{codice}: la somma e' quella di tutte e dodici le bolle", r[-900:])

# ---- una letta a meta' anche dall'app: niente somme per esatte
file = cartella("Bolle", **{f"bolla-{5500 + i}": bolla(5500 + i, RIGHE) + ("\n[Lette le prime 200 pagine su 460]" if i == 1 else "") for i in range(3)})
s = stato(QUANTI)
r = leggi(s, file=file)
ver("CONTI GIA' FATTI" not in r and s["letti_a_meta"] == {file[1]}, "di una si e' letto solo un pezzo: niente «conti esatti»", r[-600:])
(SC / "Bolle" / "bolla-5501.txt").write_text(bolla(5501, RIGHE), "utf-8")
ver("righe per «colonna" not in r, "e una bolla con le virgole nelle condizioni non e' una tabella di colonne", r[-900:])
r = leggi(s, file=file)
ver("- V-100 Viti 4x40: 30" in r and not s["letti_a_meta"], "riletta tutta, il conto c'e'", r[-600:])

# ---- i preventivi: il totale di uno letto a meta' non si dice, e nemmeno chi costa meno
COSTA = "Sul desktop, nella cartella Furgoni, ci sono i preventivi per il furgone: ci serve per due giorni. Quale costa meno in tutto?"


def preventivo(chi, giorno, assicurazione, coda=""):
    return f"{chi}\nPreventivo per un furgone\nNoleggio furgone al giorno: {giorno},00 €\n" + CONDIZIONI * 12 + f"Assicurazione al giorno: {assicurazione},00 €\n{coda}"


file = cartella("Furgoni", alfa=preventivo("Autonoleggio Alfa", 50, 2), beta=preventivo("Noleggi Beta", 45, 20), gamma=preventivo("Gamma Rent", 60, 1), delta=preventivo("Delta", 70, 1), eta=preventivo("Eta", 71, 1),
                zeta=preventivo("Zeta", 72, 1), iota=preventivo("Iota", 73, 1), kappa=preventivo("Kappa", 74, 1), lamda=preventivo("Lamda", 75, 1), omega=preventivo("Omega", 76, 1))
r = leggi(stato(COSTA), file=file)
conti = r.partition("CONTI GIA' FATTI")[2]
ver("Assicurazione al giorno" not in r.partition("CONTI GIA' FATTI")[0] and re.search(r"beta[^\n]*20,00 € × 2 giorni = 40,00 €", conti), "l'assicurazione in fondo entra nel conto anche se all'AI non e' arrivata", conti[:1500])
file = cartella("Furgoni", alfa=preventivo("Autonoleggio Alfa", 50, 2), beta=preventivo("Noleggi Beta", 45, 20, "\n[Lette le prime 200 pagine su 460]"))
r = leggi(stato(COSTA), file=file)
ver("IN TUTTO" not in r and "CONTI GIA' FATTI" not in r, "di un preventivo letto a meta' il totale non si dice", r[-700:])
s = stato(COSTA)
ver("CONTI GIA' FATTI" not in leggi(s, file=[file[1]]) and not s.get("prezzi_letti"), "nemmeno letto da solo", s.get("prezzi_letti"))

# ---- un documento lungo, letto una parte alla volta
lungo = "Verbale\n" + "\n".join(f"Riga numero {i} del verbale dell'assemblea, con quello che e' stato detto." for i in range(400))
file = cartella("Verbali", lungo=lungo)
s = stato("Leggi il verbale sul desktop e dimmi com'è andata")
leggi(s, file=file)
ver(s["documenti_letti"][file[0]].startswith("Verbale\nRiga numero 0 "), "della prima parte resta la prima", s["documenti_letti"][file[0]][:80])
leggi(s, file=file, parte=2)
ver("Riga numero 200 " in s["documenti_letti"][file[0]] and not s["documenti_letti"][file[0]].startswith("Verbale"), "della seconda la seconda", s["documenti_letti"][file[0]][:80])
fine()
