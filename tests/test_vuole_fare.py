"""Vuole che si faccia qualcosa, o vuole solo sapere? E vuole dei file divisi in cartelle? (app/vuole_fare.py, app/in_quale_cartella.py, 26/12/2026)

Le frasi le hanno scritte due aiutanti che il codice non lo conoscevano: 260 e 260, ognuna con l'etichetta. Al primo colpo, sulle seconde, il riconoscimento prendeva 94 richieste italiane su 154 (la regola di prima 70, e con 26 falsi
allarmi su 56). Qui restano i numeri minimi: una frase nuova che non va si aggiunge in fondo."""
from casa_finta import fine, ver  # noqa: I001 - per prima: vuota le chiavi

import json
import pathlib

from app import controllo_finale as C
from app import in_quale_cartella as Q
from app import mai_cominciato as M
from app import vuole_fare as V

QUI = pathlib.Path(__file__).parent
for nome, lingua, minimi in (("frasi_lavori.jsonl", "", {"fare": (213, 1), "da_fare": (214, 1), "vuole": (195, 1), "dividi": (20, 0)}), ("frasi_lavori_2.jsonl", "it", {"fare": (122, 0), "da_fare": (130, 4), "vuole": (104, 1), "dividi": (16, 0)}),
                             ("frasi_lavori_2.jsonl", "altre", {"dividi": (4, 0)})):
    righe = [json.loads(r) for r in (QUI / nome).read_text(encoding="utf-8").splitlines() if r.strip()]
    if lingua:
        righe = [r for r in righe if (r["lingua"] == "it") == (lingua == "it")]
    for cosa, (almeno, al_massimo) in minimi.items():
        f, chiave = {"fare": (V.fare, "cambia"), "da_fare": (C.da_fare, "cambia"), "vuole": (M.vuole, "cambia"), "dividi": (Q.vuole, "dividi")}[cosa]
        si = [r for r in righe if (r["cosa"] == "dividi" if chiave == "dividi" else r["cambia"])]
        no = [r for r in righe if r not in si]
        prese, false = sum(bool(f(r["testo"])) for r in si), [r["testo"][:70] for r in no if f(r["testo"])]
        ver(prese >= almeno and len(false) <= al_massimo, f"{nome} {lingua} «{cosa}»: {prese} di {len(si)}, falsi allarmi {len(false)} di {len(no)}", false[:4])
    if lingua != "altre":
        sbagliate = [r["testo"][:80] for r in righe if r["cambia"] and V.solo_sapere(r["testo"])]
        ver(len(sbagliate) <= (2 if lingua else 0), f"{nome}: «vuole solo sapere» detto di una richiesta: {len(sbagliate)}", sbagliate)

for detto in ("Spostala in Archivio", "Riesci ad accorciare il riassunto a mezza pagina?", "La pregherei di redigere una bozza di delibera", "Avrebbe la cortesia di ricollocare il fascicolo nella cartella giusta?", "su piscinadelborgo.test prenota due corsie per sabato alle 9",
              "nel catalogo di Natale aumenta tutto del tre per cento", "Nella scheda del gatto Briciola aggiunga il vaccino di stamattina", "Usi la stampante del secondo, da adesso in poi", "quattro copie della locandina, a colori", "nomi dei file in minuscolo, tutti quanti",
              "la tesi ha bisogno dei numeri di pagina", "i link preferirei si aprissero con l'altro browser", "logo nuovo sulla carta intestata al posto del vecchio", "I certificati scaduti da una parte e quelli validi dall'altra, riesci?", "Non voglio più che si apra da solo",
              "Nell'ordine che avevo fatto, ordine grossista.xlsx, riempimi la colonna Arrivati con quanti pezzi sono arrivati di ogni cosa", "Programma l'invio per domani", "Ci serve un furgone per sabato", "Mi serve la lettera per il condominio. Dimmi se manca qualcosa",
              "Con il mouse il doppio clic non mi riesce quasi mai. Non si può fare che mi aspetta un po' di più?", "In cantina.xlsx del Morellino 2019 mi restano 4 bottiglie, non 6, e il Vermentino adesso sta sullo scaffale C2. Il resto non toccarlo.",
              "Portami davanti il gestionale e registra il pagamento di Conti", "spartiti dal desktop alla cartella Coro, tutti"):
    ver(bool(V.fare(detto)) and C.da_fare(detto) and not V.solo_sapere(detto), f"da fare: {detto[:70]}", (V.fare(detto), C.da_fare(detto)))
for detto in ("stampare trecento volantini a colori su copyveloce.test quanto mi verrebbe", "dopo quanti anni va in prescrizione una cartella esattoriale", "In istruzioni.pdf dovrebbe esserci scritto per quanti anni vanno conservate le radiografie",
              "nella mail il geometra mi scrive sposta il confine di due metri, ma due metri da dove?", "Lavoro al centralino, otto ore al giorno a passare chiamate, spostare appuntamenti e sentire gente che urla", "Dimmi quali foto sono doppie, tu non cancellare nulla",
              "Nel programma della palestra, a che ora è il corso di yoga del giovedì e chi lo tiene?", "Nel programma del veterinario guarda fino a quando vale il vaccino del cane Argo.", "Quanto costa il resto? Il resto va bene",
              "Sabato facciamo il trasloco e mi serve un furgone da almeno 12 metri cubi. Guarda su trasloca-verdolini.test e dimmi quale ci viene a costare meno, e quanto. Non prenotare ancora niente.",
              "Quanto ho speso a novembre?", "Che tempo fa domani?", "grazie, sei stato bravissimo", "Il comune segna i parcheggi in blu"):
    ver(not V.fare(detto), f"solo sapere, o chiacchiere: {detto[:70]}", V.fare(detto))
ver(V.fare("Portami davanti il gestionale") and not V.fare("Portami davanti il gestionale", anche_davanti=False) and not C.da_fare("Portami davanti il gestionale") and not V.cambiare("Porta davanti Word"), "una finestra davanti non cambia niente")
ver(V.cambiare("Portami davanti il gestionale e registra il pagamento di Conti") != "" and V.cambiare("Fammi un riassunto di contratto.docx") == "" and V.cambiare("Fammi un riassunto e salvalo nella cartella Coro") != "", "quello che si accontenta della risposta in chat, e quello no")
for detto in ("La cassetta dell'orto arriva giovedi, falla arrivare sabato", "Al posto dei finocchi fammi mettere le arance", "Fai in modo che lo schermo del PC non si spenga mai da solo"):
    ver(V.cambiare(detto) != "", f"scriverlo in chat non basta: {detto[:70]}")
for detto in ("canzoni mp3, una cartella per cantante", "Ho 600 ricette tutte ammucchiate: antipasti, primi, secondi, dolci, ciascuna nella sua cartella.", "raggruppa gli scontrini mese per mese in cartelle", "Se ogni gruppo avesse la sua cartellina", "referti in tre cartelle: cardiologia, ortopedia, altro",
              "sort my downloads into folders by type", "Die Gutachten bitte nach Bezirk aufteilen, für jeden Bezirk ein eigener Ordner.", "separa las fotos en carpetas por año", "cada factura a la carpeta de su proveedor"):
    ver(Q.vuole(detto), f"da dividere: {detto[:70]}")
for detto in ("Crea sul desktop una cartella per ogni mese dell'anno", "Mettimi nei Documenti una cartella per ogni anno dal 2020 al 2025", "Set up folders for each month inside Invoices", "Copia le foto del desktop sulla chiavetta, una cartella per ogni anno", "In lettera.txt cambia Rossi in Russo e Bianchi in Neri",
              "Sposta contratto NOCERA nella cartella Carte dentro Cantieri", "Per ogni opera fai un file di testo dentro la cartella Cartellini", "Ordina i file per data di ultima modifica", "Come faccio a dividere le foto per anno?", "how do I sort files into folders by date?",
              "ricavami la lista della spesa, divisa per reparto, e salvala nella cartella Cucina", "smista le mail di oggi", "", None):
    ver(not Q.vuole(detto), f"qui non c'e' niente da dividere: {str(detto)[:70]}")
# «Devo comprare l'armadio. Qual e' quello che costa meno?» (1/1/2027): il bisogno e' suo, a Jack chiede solo di dirglielo
for detto in ("Devo comprare l'armadio per la camera. Mi dici qual è quello che costa meno?", "Devo prenotare il dentista. A che ora apre?", "Devo spedire il pacco domani: quanto costa?", "Dobbiamo cambiare le gomme. Nel foglio revisioni quando scadono?"):
    ver(not V.fare(detto) and not V.cambiare(detto), "una premessa non è un ordine", detto)
for detto in ("Devo mandare il preventivo a Ines. Preparalo.", "Devo rinominare le foto del viaggio. Da quale comincio? Anzi, pensaci tu", "Devo aggiungere Fulvio al registro. Quanti siamo adesso?", "Devo prenotare il dentista. Me lo prenoti tu per martedì?", "Devo cambiare il numero di Ines nella rubrica: è 333 5550001"):
    ver(V.fare(detto) and V.cambiare(detto), "ma se è per Jack sì", (detto, V.fare(detto), V.cambiare(detto)))
# ---- quello che cambia sta scritto da qualche parte: e' un ordine, non una premessa (ricontrollo dell'1/1/2027)
for ordine in ("Devo cambiare il prezzo del cornetto a 1,40 nel listino. Quanto ci guadagno a pezzo?", "Devo aggiungere Ada Conti agli iscritti. Mi dici quanti sono diventati?", "Devo togliere il martedì dagli orari. Quante ore restano?"):
    ver(V.cambiare(ordine), "e' un ordine", ordine)
for premessa in ("Devo cambiare la caldaia. Quale costa meno in un anno?", "Devo comprare l'armadio per la camera. Quale ci sta e costa meno?", "Devo mettere la moquette in camera. Quanta ne serve?"):
    ver(not V.cambiare(premessa), "e' una premessa", premessa)
fine()
