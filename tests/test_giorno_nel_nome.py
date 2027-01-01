"""«2026-11-16 0908.m4a» e' lunedi' 16 novembre 2026, ore 9:08 (1/1/2027): l'AI il giorno lo tirava a indovinare."""
import asyncio
import time

from casa_finta import fine, ver
from app import giorno_nel_nome as G, in_quale_cartella as Q

for nome, che in (("2026-11-16 0908.m4a", "lunedì 16 novembre 2026, ore 9:08"), ("2026-11-02 1108.m4a", "lunedì 2 novembre 2026, ore 11:08"), ("20261107_173201.mp4", "sabato 7 novembre 2026, ore 17:32"), ("IMG_20261108_090612.jpg", "domenica 8 novembre 2026, ore 9:06"),
                  ("WhatsApp Image 2026-11-02 at 09.06.11.jpeg", "lunedì 2 novembre 2026, ore 9:06"), ("2026-11-04T09-03.wav", "mercoledì 4 novembre 2026, ore 9:03"), ("verbale 03-11-2026.docx", "martedì 3 novembre 2026"), ("5 novembre 2026.txt", "giovedì 5 novembre 2026"),
                  ("2026_11_06.txt", "venerdì 6 novembre 2026"), ("20261106.pdf", "venerdì 6 novembre 2026"), ("Registrazione 6-11-2026 ore 14.05.m4a", "venerdì 6 novembre 2026, ore 14:05"), ("IMG-20261106-WA0012.jpg", "venerdì 6 novembre 2026")):
    ver(G.quando(nome) == che, f"{nome}: {che}", G.quando(nome))
for nome in ("orario.txt", "fattura 2026.pdf", "2026-13-40.txt", "31-02-2026.txt", "2026-11.txt", "dal 2026-11-02 al 2026-11-09.xlsx", "foto 12.jpg", "20269999.pdf", "3331234567.vcf", "scan0001.pdf", "", None, 12):
    ver(G.quando(nome) == "", f"niente data: {nome}", G.quando(nome))
ver(G.serve("dividile per materia", "ORARIO - LUNEDÌ 9-11 Botanica") and G.serve("quelle del sabato in Partite") and not G.serve("dividile per persona", "Ricevuta del 3/11/2026"), "serve solo se si parla di giorni")

ELENCO = "PC1: Documenti/Registrazioni (C:\\Users\\Marta\\Documents\\Registrazioni): 0 cartelle, 2 file.\n- 2026-11-16 0908.m4a (1,3 KB, 01/01/2027)\n- orario.txt (259 byte, 01/01/2027)"
d = lambda chiesto, testi: Q.domanda(chiesto, "Documenti/Registrazioni", ["2026-11-16 0908.m4a", "orario.txt"], ELENCO, testi)[1]["content"]  # noqa: E731
con = d("Me le dividi in una cartella per ogni materia?", {"orario.txt": "ORARIO\nLUNEDÌ 9-11 Botanica"})
ver("1. 2026-11-16 0908.m4a (" in con and "lunedì 16 novembre 2026, ore 9:08)" in con, "nella domanda c'e' il giorno della settimana", con[-500:])
ver("lunedì" not in d("Me le dividi per persona?", {}), "se non servono i giorni, la domanda e' quella di prima")
for lungo in ("2026-11-" * 9000, "1" * 50_000, "lunedi " * 9000):
    t0 = time.perf_counter()
    G.quando(lungo), G.serve(lungo)
    ver(time.perf_counter() - t0 < 0.2, f"veloce: {lungo[:10]!r}")
# l'orario della settimana lo legge un programma
ORARIO = "ORARIO DELLE LEZIONI - primo semestre\n\nLUNEDÌ\n  9-11  Botanica\n  11-13  Chimica\n\nMARTEDÌ\n  14-16  Disegno tecnico\n\nMERCOLEDÌ\n  9-11  Chimica\n  11-13  Inglese\n\nGIOVEDÌ\n  9-11  Disegno tecnico\n  14-16  Botanica\n\nVENERDÌ\n  11-13  Inglese\n"
GIUSTO = sorted([(0, 540, 660, "Botanica"), (0, 660, 780, "Chimica"), (1, 840, 960, "Disegno tecnico"), (2, 540, 660, "Chimica"), (2, 660, 780, "Inglese"), (3, 540, 660, "Disegno tecnico"), (3, 840, 960, "Botanica"), (4, 660, 780, "Inglese")])
for come, t in (("sotto al giorno", ORARIO), ("sulla stessa riga", "Lunedì 9-11 Botanica; 11-13 Chimica\nMartedì: 14-16 Disegno tecnico\nMercoledì 9-11 Chimica, 11-13 Inglese\nGiovedì 9-11 Disegno tecnico, 14-16 Botanica\nVenerdì 11-13 Inglese"),
                ("materia per materia", "Botanica: lunedì 9-11, giovedì 14-16\nChimica: lunedì 11-13, mercoledì 9-11\nDisegno tecnico: martedì 14-16 e giovedì 9-11\nInglese: mercoledì 11-13, venerdì 11-13"),
                ("una tabella", "Ore | Lunedì | Martedì | Mercoledì | Giovedì | Venerdì\n9:00-11:00 | Botanica | | Chimica | Disegno tecnico | \n11:00-13:00 | Chimica | | Inglese | | Inglese\n14:00-16:00 | | Disegno tecnico | | Botanica | "),
                ("con l'aula e il professore", "Lun\ndalle 9 alle 11: Botanica (aula 3)\n11.00 - 13.00 Chimica, aula B\nMar\n14-16 Disegno tecnico - prof. Verdolini\nMer\n9-11 Chimica\n11-13 Inglese\nGio\n9-11 Disegno tecnico\n14-16 Botanica\nVen\n11-13 Inglese")):
    ver(G.orario(t) == GIUSTO, f"orario {come}", G.orario(t))
for no in ("", None, "Ricevuta del 3/11/2026, 12 euro", "Lunedì 9-11 Botanica\nLunedì 10-12 Chimica\nMartedì 9-11 Inglese", "Lunedì riunione\nMartedì niente", "Telefono 333 5550601, aperto 9-11 e 15-19", "Lunedì 9-11\nMartedì 9-11\nMercoledì 9-11"):
    ver(G.orario(no) == [], f"non e' un orario: {str(no)[:40]}", G.orario(no))
FILE = {"2026-11-02 0906.m4a": "Botanica", "2026-11-02 1108.m4a": "Chimica", "2026-11-09 1112.m4a": "Chimica", "2026-11-10 1402.m4a": "Disegno tecnico", "2026-11-11 1104.m4a": "Inglese", "2026-11-12 1352.m4a": "Botanica", "2026-11-18 0905.m4a": "Chimica", "2026-11-20 1110.m4a": "Inglese"}
FUORI = ["2026-11-07 1732.m4a", "2026-11-12 2115.m4a", "orario.txt", "2026-11-16 1052.m4a"]   # di sabato, di sera, e alle 10:52, che puo' essere gia' Chimica
MIA = "Le lezioni me le registro col telefono, e si chiamano col giorno e l'ora. Lì dentro c'è anche orario.txt con le lezioni della settimana. Me le dividi in una cartella per ogni materia, sempre lì dentro? Se ce n'è qualcuna che non era una lezione lasciala dov'è."
ver(G.dall_orario(MIA, [*FILE, *FUORI], {"orario.txt": ORARIO}) == FILE, "ogni lezione la sua materia, e quelle dubbie no", G.dall_orario(MIA, [*FILE, *FUORI], {"orario.txt": ORARIO}))
ver(G.dall_orario(MIA.replace("materia", "mese"), list(FILE), {"orario.txt": ORARIO}) == {} and G.dall_orario(MIA, list(FILE), {}) == {} and G.dall_orario(MIA, ["a.m4a", "b.m4a"], {"orario.txt": ORARIO}) == {}, "per mese, senza orario, senza date: niente")
ver(G.dall_orario(MIA, ["2026-11-10.m4a", "2026-11-09.m4a", "2026-11-20.m4a"], {"orario.txt": ORARIO}) == {"2026-11-10.m4a": "Disegno tecnico", "2026-11-20.m4a": "Inglese"}, "solo il giorno: vale se quel giorno c'e' una materia sola")
ver(set(Q.legenda(MIA, {"orario.txt": ORARIO, "note.txt": "ciao"})) == {"orario.txt"}, "il file nominato dall'utente spiega come dividere")
ver(Q.controllate(MIA, {"2026-11-07 1732.m4a": "Botanica"}, "", {"orario.txt": ORARIO}) == {"2026-11-07 1732.m4a": "Botanica"} and Q.controllate(MIA, {"2026-11-07 1732.m4a": "Botanica"}, "", {"note.txt": ORARIO}) == {"2026-11-07 1732.m4a": "?"}, "i nomi delle cartelle presi da li' valgono")
ver("NOMINATO DALL'UTENTE, DICE" in Q.domanda(MIA, "Documenti/Registrazioni", ["2026-11-07 1732.m4a"], "", {"orario.txt": ORARIO})[1]["content"], "e alla terza domanda c'e' ancora")


async def _lezioni():
    """Per intero: l'AI risponde solo di quelle che l'orario non dice."""
    chieste = []

    async def chiedi(m, _g, _a):
        chieste.append(m[1]["content"])
        return "\n".join(f"{i} = RESTA" for i in range(1, 5))

    async def leggi(_q):
        return {}
    nomi = [*FILE, *FUORI]
    elenco = "Documenti/Registrazioni (C:\\Users\\Marta\\Documents\\Registrazioni): 0 cartelle, " + f"{len(nomi)} file.\n" + "\n".join(f"- {n} — 1,3 KB, 01/01/2027 11:31" for n in nomi)
    stato = {}
    va, dubbi = await Q.dividi(stato, MIA, elenco, {"orario.txt": ORARIO}, leggi, chiedi)
    ver({f: va.get(f) for f in FILE} == FILE and all(va.get(f) == Q.RESTA for f in FUORI) and not dubbi and set(FILE) <= set(stato["da_dividere"]["sicuri"]), "divise dall'orario, e le altre restano li'", (va, dubbi))
    ver(all("0906" not in x for x in chieste), "quelle sicure non si chiedono", len(chieste))
asyncio.run(_lezioni())
for lungo in ("lunedi 9-11 " * 4000, "9-11 " * 9000, "| " * 20_000, ORARIO * 300, "a (" * 9000):
    t0 = time.perf_counter()
    G.orario(lungo), G.dall_orario(MIA, list(FILE), {"orario.txt": lungo})
    ver(time.perf_counter() - t0 < 0.5, f"orario veloce: {lungo[:10]!r}", round(time.perf_counter() - t0, 2))
fine()
