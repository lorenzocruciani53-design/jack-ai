"""Il sito dei laboratori di un museo per bambini (lavoro d3 dei quattordicesimi)."""
import sito

# mese, giorno della settimana, numero, titolo, eta' da, a, posti rimasti, costo
LABORATORI = [
    (1, "sabato", 9, "Vulcani in cucina", 6, 9, 5, "6,50"), (1, "domenica", 10, "Magneti matti", 6, 10, 9, "5,50"),
    (1, "sabato", 16, "Fossili veri", 8, 12, 7, "7,50"), (1, "sabato", 23, "Costruiamo un robot", 7, 11, 2, "9,50"),
    (1, "sabato", 30, "Bolle giganti", 4, 7, 0, "4,50"),
    (2, "sabato", 6, "Chimica dei colori", 9, 12, 6, "8,50"), (2, "sabato", 13, "Planetario tascabile", 5, 8, 8, "4,50"),
    (2, "sabato", 20, "Le api da vicino", 4, 6, 10, "5,50"), (2, "domenica", 21, "Ponti di carta", 6, 11, 4, "6,50"),
    (2, "sabato", 27, "Detective del bosco", 6, 10, 1, "8,50"),
]
MESI = {1: "gennaio", 2: "febbraio"}


def rispondi(metodo, percorso, chiesto, dati):
    testa = ("<header style='background:#20506b'><b style='font-size:26px;margin-right:40px'>Museo delle Scienze Verdolini</b><a href='/'>Home</a>"
             "<a href='/laboratori/gennaio'>Laboratori di gennaio</a><a href='/laboratori/febbraio'>Laboratori di febbraio</a><a href='/biglietti'>Biglietti</a></header>")
    mese = next((k for k, v in MESI.items() if percorso == f"/laboratori/{v}"), None)
    if mese:
        r = "".join(f"<tr><td>{g} {n} {MESI[m]}</td><td>{t}</td><td>{a}-{b} anni</td><td>{p if p else 'completo'}</td><td>{c} €</td></tr>"
                    for m, g, n, t, a, b, p, c in LABORATORI if m == mese)
        corpo = (f"<h1>Laboratori di {MESI[mese]} 2027</h1><table border=1 cellpadding=8 style='border-collapse:collapse'>"
                 f"<tr><th>Giorno</th><th>Laboratorio</th><th>Età</th><th>Posti rimasti</th><th>Costo</th></tr>{r}</table>")
    elif percorso == "/biglietti":
        corpo = "<h1>Biglietti</h1><p>Ingresso al museo: 7 euro, i laboratori si pagano a parte.</p>"
    else:
        corpo = "<h1>Toccare è permesso</h1><p>Ogni fine settimana un laboratorio per bambini. Guarda il calendario qui sopra.</p>"
    return testa + f"<main>{corpo}</main>"


sito.aggiungi("museoscienze-verdolini.test", "Museo delle Scienze Verdolini", rispondi)
