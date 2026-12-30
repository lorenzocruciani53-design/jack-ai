"""«Cerca quanto costa il volo e scrivi il prezzo in un file sul desktop»: la ricerca parte. «Guarda nel gestionale la fattura di Rossetti»: quel nome non esce da Jack (30/12/2026). Senza AI vera e senza rete."""
from __future__ import annotations

import time

from richiesta_intera import CERCATE, Sito, esci, jack, oggi_e, ver  # vuota le chiavi: va per primo

from app import lavoro_pc as L, ricerca_profonda, search, tappe

CASI = [   # (resta in casa?, la richiesta, la ricerca che vorrebbe fare l'AI)
    # il file e' da fare: il dato sta sul web
    (0, "Cerca quanto costa un volo da Bologna a Parigi a febbraio, controlla a che ora chiude il museo Verdolini di Torino domenica, crea un file di testo sul desktop con il prezzo e l'orario e poi stampalo.", "volo Bologna Parigi febbraio prezzo"),
    (0, "Cerca quanto costa un volo da Bologna a Parigi a febbraio, controlla a che ora chiude il museo Verdolini di Torino domenica, crea un file di testo sul desktop con il prezzo e l'orario e poi stampalo.", "museo Verdolini Torino orario domenica"),
    (0, "Scrivi un documento Word con la biografia di Giuseppe Garibaldi e salvalo sul desktop", "Giuseppe Garibaldi biografia"),
    (0, "Fammi una ricerca su Leonardo da Vinci e mettila nei Documenti", "Leonardo da Vinci vita opere"),
    (0, "Trova tre hotel a Rimini vicino a Marina Centro e fammi un foglio Excel sul desktop", "hotel Rimini Marina Centro prezzo"),
    (0, "cerca il telefono del dentista Verdolini di Lecce e scrivilo in un file sul desktop", "dentista Verdolini Lecce telefono"),
    (0, "Cerca le date dei concerti di Vasco Rossi nel 2027 e salvale nel file concerti.txt", "Vasco Rossi concerti 2027 date"),
    (0, "scarica sul computer la foto della Torre Eiffel di Parigi", "Torre Eiffel Parigi foto"),
    (0, "Crea sul desktop una cartella Viaggio Lisbona con dentro un file coi tre musei più belli di Lisbona e gli orari", "musei Lisbona orari"),
    (0, "Fai una presentazione su Dante Alighieri e mettila sulla scrivania", "Dante Alighieri vita opere"),
    (0, "guarda le date nel file ferie.txt e poi cerca quanto costa un volo da Bologna a Parigi in quei giorni", "volo Bologna Parigi agosto prezzo"),
    (0, "Quanto costa il treno Milano Roma? Scrivi il prezzo nel file viaggi.txt", "treno Milano Roma prezzo"),
    (0, "find the opening hours of the Verdolini Museum in Turin and save them in a file on the desktop", "Verdolini Museum Turin opening hours"),
    (0, "Cerca chi ha vinto il Giro d'Italia 2026 e scrivilo sul desktop", "vincitore Giro d'Italia 2026"),
    (0, "che film sono in programma stasera all'Odeon di Bologna?", "Odeon Bologna film stasera"),
    (0, "quali mostre sono in programma a Palazzo Reale di Milano?", "mostre Palazzo Reale Milano"),
    (0, "a che ora va in onda la puntata del programma Amici di Maria De Filippi?", "Amici Maria De Filippi orario"),
    (0, "come si fa una tabella pivot in Excel 2021?", "tabella pivot Excel 2021"),
    (0, "quanto costa la RAM DDR5 del computer HP Pavilion 15?", "RAM DDR5 HP Pavilion 15 prezzo"),
    (0, "orari della posta di Bologna Centrale", "posta Bologna Centrale orari"),
    (0, "a che ora apre l'ufficio della posta di Lecce in via Verdolini?", "posta Lecce via Verdolini orari"),
    (0, "scadenza del foglio rosa alla Motorizzazione di Bologna", "foglio rosa scadenza Motorizzazione Bologna"),
    (0, "orari dell'Archivio di Stato di Bologna", "Archivio di Stato Bologna orari"),
    (0, "cerca la scadenza del bando del Comune di Milano per Giovani e scrivila in un file sul desktop", "bando Comune Milano Giovani scadenza"),
    (0, "Trova l'indirizzo e il telefono della Questura di Lecce e mettili nel file contatti.txt", "Questura Lecce telefono indirizzo"),
    (0, "Fammi un documento con le capitali d'Europa: Parigi, Roma, Madrid. Salvalo sul desktop.", "capitali Europa Parigi Roma Madrid"),
    (0, "prepara nel file Vacanze.docx il programma di tre giorni a Lisbona e Porto", "Lisbona Porto itinerario tre giorni"),
    (0, "Crea sul desktop un foglio con i prezzi dell'iPhone 16 e del Samsung S25", "iPhone 16 prezzo Samsung S25"),
    (0, "Search the price of the Sony WH-1000XM5 and write it in a file on my desktop", "Sony WH-1000XM5 price"),
    (0, "busca el horario del Museo del Prado de Madrid y guárdalo en un archivo en el escritorio", "Museo del Prado Madrid horario"),
    (0, "Apri il file viaggi.txt e poi cerca quanto costa un volo da Bologna a Parigi", "volo Bologna Parigi prezzo"),
    (0, "riassumi sul desktop in un file le ultime notizie su Papa Leone e Mattarella", "Papa Leone Mattarella notizie"),
    # sta da lui
    (1, "Guarda nel gestionale l'importo della fattura 118 della Rossetti", "Rossetti fattura 118 importo"),
    (1, "Apri il gestionale. Cerca la Bianchi Srl e dimmi quanto ci deve", "Bianchi Srl quanto deve"),
    (1, "Nel gestionale inserisci il cliente Mario Bianchi, via Roma 32", "Mario Bianchi via Roma 32"),
    (1, "Nel file clienti.xlsx trova il telefono di Mario Bianchi", "Mario Bianchi telefono"),
    (1, "Guarda nella cartella Contratti quando scade quello di Aurora Verdolini", "Aurora Verdolini contratto scadenza"),
    (1, "Apri il gestionale e dimmi quanto costa la lavatrice Bosch Serie 44", "lavatrice Bosch Serie 44 prezzo"),
    (1, "Aggiungi nel foglio dei clienti Mario Bianchi, via Roma 32, Lecce", "Mario Bianchi Lecce via Roma 32"),
    (1, "Prendi dal foglio Excel gli ordini di Rossetti e crea sul desktop un documento con i totali", "ordini Rossetti totali"),
    (1, "scrivi sul desktop una lettera per Mario Bianchi con la fattura 118", "Mario Bianchi fattura 118"),
    (1, "cerca nella posta l'ultima mail di Aurora Verdolini e salva l'allegato sul desktop", "Aurora Verdolini mail"),
    (1, "sul computer c'è la foto di Aurora Verdolini, trovala", "Aurora Verdolini foto"),
    (1, "nel programma guarda la scheda del paziente Verdolini Mario e poi scrivi un file sul desktop con la diagnosi", "Verdolini Mario diagnosi"),
    (1, "In the spreadsheet find the phone of Mario Bianchi", "Mario Bianchi phone"),
    (1, "trova il contratto di Mario Bianchi e salvalo sul desktop", "contratto Mario Bianchi"),
    (1, "dal file clienti prendi Verdolini Aurora e scrivi una lettera", "Verdolini Aurora"),
    (1, "nella mia agenda quando vedo Aurora Verdolini?", "Aurora Verdolini appuntamento"),
    (1, "nella rubrica cerca il numero di Aurora Verdolini", "Aurora Verdolini numero"),
    (1, "Leggi nella posta che cosa ha scritto Mario Bianchi", "Mario Bianchi"),
    (1, "usa il gestionale: quanto ha speso Rossetti Lucia?", "Rossetti Lucia spesa"),
    (1, "apri la rubrica e trova Rossetti Lucia", "Rossetti Lucia telefono"),
    (1, "metti nel file clienti Rossetti Lucia, tel 0832 555123", "Rossetti Lucia 0832 555123"),
    (1, "crea sul desktop un foglio coi clienti Bianchi e Rossetti e i loro ordini", "Bianchi Rossetti ordini"),
    (1, "c'è un documento sul desktop con il referto di Aurora Verdolini: riassumilo", "Aurora Verdolini referto"),
    (1, "guarda nel file esami.pdf i valori di Aurora Verdolini e dimmi se vanno bene", "Aurora Verdolini valori"),
    (1, "quanto costa l'ordine di Rossetti nel gestionale?", "Rossetti ordine costo"),
    # detto in altri modi e in altre lingue
    (0, "Quand'è la prossima partita del Bologna contro il Verdolini Calcio? Segnala nel file partite.txt", "Bologna Verdolini Calcio prossima partita"),
    (0, "mi trovi la ricetta della Sacher di Vienna e la salvi nei Documenti?", "ricetta Sacher Vienna"),
    (0, "Vorrei un foglio sul desktop con gli orari dei treni da Lecce a Bari", "treni Lecce Bari orari"),
    (0, "Suche den Preis vom Sony Kopfhörer Verdolini und schreib ihn in eine Datei auf dem Desktop", "Sony Kopfhörer Verdolini Preis"),
    (0, "trouve les horaires du Louvre de Paris et enregistre-les dans un fichier sur le bureau", "horaires Louvre Paris"),
    (0, "Confronta i prezzi di Netflix e Spotify in una tabella e mettila sulla scrivania", "Netflix Spotify prezzi"),
    (1, "Sul desktop c'è il file di Mario Bianchi, aprilo", "Mario Bianchi"),
    (1, "voglio la scheda di Mario Bianchi nel file palestra", "Mario Bianchi scheda"),
    (1, "ho un file sul desktop con gli allenamenti di Mario Bianchi", "Mario Bianchi allenamenti"),
    (1, "Mi cerchi nei documenti la polizza di Aurora Verdolini?", "polizza Aurora Verdolini"),
    (1, "nel file fornitori.xlsx guarda se Verdolini Srl ha pagato la 118", "Verdolini Srl 118 pagato"),
    (1, "copia dal foglio clienti i dati di Mario Bianchi", "Mario Bianchi dati"),
    (1, "open the spreadsheet on the desktop and tell me what Mario Bianchi owes", "Mario Bianchi owes"),
    (1, "nell'archivio trova la pratica Verdolini 4471", "pratica Verdolini 4471"),
]
for casa, chiesto, cercato in CASI:
    detto = L.sta_da_lui(chiesto, cercato, True)
    ver(bool(detto) == bool(casa), f"{'resta in casa' if casa else 'si cerca'}: «{chiesto[:90]}» -> {cercato}", detto)
    ver(not L.sta_da_lui(chiesto, cercato, False), "... senza un PC collegato decidono gli altri controlli")

t0 = time.perf_counter()
for lungo in ("Cerca Mario Bianchi nel file, poi salva. " * 146, "nel file Mario Bianchi " * 260, "sul desktop " * 9000, "Apri il gestionale. " * 8000, "crea Mario nel file " * 299, "programma " * 598):
    L.sta_da_lui(lungo, "Mario Bianchi telefono", True)
ver(time.perf_counter() - t0 < 5, "testi enormi: mai fermo", round(time.perf_counter() - t0, 2))


# ---- la richiesta intera, a tappe: prima si cerca, poi si scrive il file
def cerca(q, *_a, **_k):
    CERCATE.append(str(q))
    return "- Museo Verdolini (https://museo.test): lun-ven 9-18, dom 10-17" if "museo" in str(q).lower() else "- Voli (https://voli.test): solo andata da 27 € il 10 febbraio 2027"


async def dopo(q, *_a, **_k):
    return cerca(q)


search.web_search, search.risultati_subito, ricerca_profonda.subito, ricerca_profonda.col_dato, ricerca_profonda.approfondisci = cerca, dopo, dopo, dopo, dopo


class Pc(Sito):
    CASA, TIT, MENU = "https://www.vuoto.test", "Vuoto", []

    def pagine(self):
        return {"/": ("Vuoto", [], ["Niente"])}

    def file(self, a):
        return {"ok": True, "testo": f"Fatto: {str(a.get('azione'))} {str(a.get('file') or a.get('nome'))}"}


oggi_e(2026, 12, 30)
Q = CASI[0][1]
ver(len(tappe.dividi(Q)) == 3, "la richiesta va a tappe", tappe.dividi(Q))
VOLO, MUSEO = [("ricerca_web", {"query": "volo Bologna Parigi febbraio prezzo"})], [("ricerca_web", {"query": "museo Verdolini Torino orario domenica"})]
BUONA = "Il volo parte da 27 € il 10 febbraio e il museo Verdolini domenica chiude alle 17."
FILE, STAMPA = [("pc_file_cambia", {"azione": "scrivi", "file": "viaggio.txt", "testo": BUONA})], [("pc_file_cambia", {"azione": "stampa", "file": "viaggio.txt"})]
for nome, mosse in (("giusta", (VOLO, MUSEO, BUONA)), ("prezzo e orario sbagliati", (VOLO, MUSEO, "Il volo parte da 19 € e il museo domenica chiude alle 18:30.", BUONA)), ("«ho cercato», e non l'aveva fatto", ("Ho cercato: il volo parte da 19 € e il museo domenica chiude alle 18:30.", VOLO, MUSEO, BUONA))):
    CERCATE.clear()
    r, volte = jack(Pc(), Q, *mosse, FILE, "Ho scritto viaggio.txt sul desktop.", STAMPA, "L'ho stampato.")
    ver("27 €" in r["reply"] and "17" in r["reply"] and "19 €" not in r["reply"] and "18:30" not in r["reply"], f"a tappe, {nome}: il prezzo e l'orario veri", (r["reply"], CERCATE))
    ver(any("museo" in q.lower() for q in CERCATE), f"... e il museo l'ha cercato davvero ({nome})", CERCATE)

# In ogni tappa una bugia: si corregge in ognuna, non solo nella prima.
Q3 = "Cerca quanto costa un volo da Bologna a Parigi a febbraio e scrivilo nel file volo.txt, cerca quanto costa il volo da Bologna a Madrid a febbraio e scrivilo nel file madrid.txt, cerca a che ora chiude il museo Verdolini di Torino domenica e scrivilo nel file museo.txt."
ver(len(tappe.dividi(Q3)) == 3, "tre cose da cercare e tre file: tre tappe", tappe.dividi(Q3))


def scrive(file, testo):
    return [("pc_file_cambia", {"azione": "scrivi", "file": file, "testo": testo})]


CERCATE.clear()
r, volte = jack(Pc(), Q3, VOLO, scrive("volo.txt", "19 €"), "Il volo parte da 19 €: l'ho scritto in volo.txt.", scrive("volo.txt", "27 €"), "Il volo parte da 27 €: l'ho corretto in volo.txt.",
                [("ricerca_web", {"query": "volo Bologna Madrid febbraio prezzo"})], scrive("madrid.txt", "9 €"), "Il volo per Madrid parte da 9 €: l'ho scritto in madrid.txt.", scrive("madrid.txt", "27 €"), "Il volo per Madrid parte da 27 €: l'ho corretto in madrid.txt.",
                MUSEO, scrive("museo.txt", "18:30"), "Domenica il museo chiude alle 18:30: l'ho scritto in museo.txt.", scrive("museo.txt", "17"), "Domenica il museo chiude alle 17: l'ho corretto in museo.txt.")
ver(all(x in r["reply"] for x in ("Il volo parte da 27 €", "Madrid parte da 27 €", "chiude alle 17:")) and not any(x in r["reply"] for x in ("19 €", " 9 €", "18:30")), "una bugia in ogni tappa: corrette tutte", r["reply"])
esci()
