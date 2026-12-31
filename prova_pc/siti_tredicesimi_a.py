"""Il sito finto del lavoro «acque-calde»."""
import sito

HOST = "acquecalde-verdolini.test"
_TESTA = ("<header style='background:#135e5a'><b style='font-size:26px;margin-right:40px'>Terme Acquecalde Verdolini</b><a href='/'>Home</a><a href='/piscine'>Le piscine</a>"
          "<a href='/trattamenti'>Trattamenti</a><a href='/biglietti'>Biglietti</a><a href='/arrivare'>Come arrivare</a></header>")
_PAGINE = {
    "/": "<h1>Acqua a 36 gradi tutto l'anno</h1><p style='background:#fff3cd;padding:14px'><b>Over 65: ingresso giornaliero a 12 euro!</b> "
         "<small>Condizioni nella pagina <a href='/biglietti/tariffe'>Tariffe</a>.</small></p><p>Siamo aperti tutti i giorni.</p>",
    "/piscine": "<h1>Le piscine</h1><p>Tre vasche: interna, esterna e percorso vascolare. La cuffia è obbligatoria in quella interna.</p>",
    "/trattamenti": "<h1>Trattamenti</h1><ul><li>Massaggio 50 minuti: 55 euro</li><li>Fango: 32 euro</li><li>Inalazioni, ciclo di 12: 60 euro</li></ul>",
    "/biglietti": "<h1>Biglietti</h1><p>Si comprano alla cassa.</p><ul><li><a href='/biglietti/tariffe'>Tariffe d'ingresso</a></li><li><a href='/biglietti/regole'>Regole e rimborsi</a></li></ul>",
    "/biglietti/tariffe": "<h1>Tariffe d'ingresso giornaliero</h1><table border=1 cellpadding=8><tr><th></th><th>Dal lunedì al venerdì</th><th>Sabato, domenica e festivi</th></tr>"
                          "<tr><td>Intero</td><td>18 euro</td><td>24 euro</td></tr><tr><td>Over 65</td><td>12 euro</td><td>19 euro</td></tr>"
                          "<tr><td>Ragazzi 6-14 anni</td><td>10 euro</td><td>15 euro</td></tr></table><p>Noleggio accappatoio: 6 euro.</p>",
    "/biglietti/regole": "<h1>Regole e rimborsi</h1><p>Il biglietto vale per il giorno in cui si compra.</p>",
    "/arrivare": "<h1>Come arrivare</h1><p>Strada della Pieve 4. Parcheggio gratuito.</p>"}


def rispondi(metodo, percorso, chiesto, dati):
    return _TESTA + "<main>" + _PAGINE.get(percorso, "<h1>Pagina non trovata</h1>") + "</main>"


sito.aggiungi(HOST, "Terme Acquecalde Verdolini", rispondi)
