"""«2026-11-16 0908.m4a» e' lunedi' 16 novembre 2026, ore 9:08 (1/1/2027): l'AI il giorno lo tirava a indovinare."""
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
fine()
