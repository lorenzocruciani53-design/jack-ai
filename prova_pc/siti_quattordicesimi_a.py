"""Il sito finto del lavoro «sala-studio»."""
import sito

HOST = "archiviocivico-verdolini.test"
_TESTA = ("<header style='background:#4a3b63'><b style='font-size:26px;margin-right:40px'>Archivio Civico Verdolini</b><a href='/'>Home</a><a href='/storia'>La storia</a>"
          "<a href='/servizi'>Servizi</a><a href='/mostre'>Mostre</a><a href='/contatti'>Contatti</a></header>")
_PAGINE = {
    "/": "<h1>La memoria della città</h1><p>Documenti dal 1871 a oggi.</p><p>Per studiare i documenti guarda la pagina <a href='/servizi'>Servizi</a>.</p>",
    "/storia": "<h1>La storia</h1><p>L'archivio ha sede nell'ex convento di Santa Chiara.</p>",
    "/servizi": "<h1>Servizi</h1><ul><li><a href='/servizi/sala-studio'>Sala studio</a></li><li><a href='/servizi/certificati'>Sportello copie e certificati</a></li><li><a href='/servizi/visite'>Visite per le scuole</a></li></ul>",
    "/servizi/sala-studio": "<h1>Sala studio</h1><p>Qui si consultano i documenti originali.</p><table border=1 cellpadding=8><tr><th>Giorno</th><th>Orario</th></tr>"
                            "<tr><td>Lunedì</td><td>chiusa</td></tr><tr><td>Martedì</td><td>9:00 - 13:00</td></tr><tr><td>Mercoledì</td><td>9:00 - 13:00</td></tr>"
                            "<tr><td>Giovedì</td><td>14:30 - 17:45</td></tr><tr><td>Venerdì</td><td>9:00 - 12:00</td></tr></table>",
    "/servizi/certificati": "<h1>Sportello copie e certificati</h1><p>Dal lunedì al venerdì 8:30 - 12:30. Il giovedì anche 15:00 - 16:30.</p>",
    "/servizi/visite": "<h1>Visite per le scuole</h1><p>Su richiesta, il mercoledì mattina.</p>",
    "/mostre": "<h1>Mostre</h1><p>«Le botteghe di una volta», fino al 28 febbraio 2027, sabato 10:00 - 18:00.</p>",
    "/contatti": "<h1>Contatti</h1><p>Via Santa Chiara 2. Telefono 0773 555012.</p>"}


def rispondi(metodo, percorso, chiesto, dati):
    return _TESTA + "<main>" + _PAGINE.get(percorso, "<h1>Pagina non trovata</h1>") + "</main>"


sito.aggiungi(HOST, "Archivio Civico Verdolini", rispondi)
