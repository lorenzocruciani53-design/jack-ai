"""Il sito di un vivaio di alberi da frutto (lavoro d3 dei tredicesimi)."""
import sito

# nome, pagina, prezzo, fa frutti da solo, disponibile
ALBERI = [
    ("Melo Annurca", "meli-e-peri", "24,50", False, True), ("Melo Cotogno del Lago", "meli-e-peri", "27,50", True, True),
    ("Pero Coscia", "meli-e-peri", "22,00", False, True), ("Pero Abate", "meli-e-peri", "31,50", True, True),
    ("Ciliegio Stella", "ciliegi-e-susini", "29,50", True, True), ("Ciliegio Durone", "ciliegi-e-susini", "26,00", False, True),
    ("Susino Regina Claudia", "ciliegi-e-susini", "30,00", True, True), ("Susino Stanley", "ciliegi-e-susini", "21,50", True, False),
    ("Albicocco Reale", "albicocchi-e-fichi", "28,00", True, True), ("Albicocco Tardivo", "albicocchi-e-fichi", "34,50", True, True),
    ("Fico Dottato", "albicocchi-e-fichi", "18,50", True, True), ("Fico Nero", "albicocchi-e-fichi", "23,00", True, False),
]
PAGINE = {"meli-e-peri": "Meli e peri", "ciliegi-e-susini": "Ciliegi e susini", "albicocchi-e-fichi": "Albicocchi e fichi"}


def rispondi(metodo, percorso, chiesto, dati):
    testa = ("<header><b style='font-size:26px;margin-right:40px'>Frutteto Verdolini</b><a href='/'>Home</a>"
             + "".join(f"<a href='/{k}'>{v}</a>" for k, v in PAGINE.items()) + "<a href='/consigli'>Consigli</a></header>")
    chiave = percorso.strip("/")
    if chiave in PAGINE:
        carte = "".join(
            f"<div class=carta><b>{n}</b><p>{p} €</p><p>{'Autofertile: fruttifica anche da solo' if solo else 'Per fare frutti serve un secondo albero vicino'}</p>"
            f"<p>{'Disponibile subito' if c_e else 'Esaurito, torna a marzo'}</p></div>"
            for n, pag, p, solo, c_e in ALBERI if pag == chiave)
        corpo = f"<h1>{PAGINE[chiave]}</h1><div class=carte>{carte}</div>"
    elif chiave == "consigli":
        corpo = "<h1>Consigli</h1><p>Si piantano d'inverno, quando non gela. La buca va fatta larga il doppio del vaso.</p>"
    else:
        corpo = "<h1>Alberi da frutto</h1><p>Scegli una famiglia qui sopra. Ritiro in vivaio, dal lunedì al sabato.</p>"
    return testa + f"<main>{corpo}</main>"


sito.aggiungi("frutteto-verdolini.test", "Frutteto Verdolini", rispondi)
