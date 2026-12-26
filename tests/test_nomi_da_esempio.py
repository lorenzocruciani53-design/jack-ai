"""«"verbale 7 marzo 2024" deve diventare "2024-03-07 verbale"»: i nomi nuovi li fa il codice, dall'esempio dell'utente (app/nomi_da_esempio.py, 25/12/2026). E una domanda non cambia i file.
Senza AI e con un PC finto."""
import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_API_KEY="", ANTHROPIC_API_KEY="", R2_ACCOUNT_ID="")
os.environ.setdefault("SECRET_KEY", "prova")

import asyncio  # noqa: E402

from app import ai_router as R, collegamento_pc, nomi_da_esempio as N, non_chiesto, ragionamento  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:900]}")


VERBALI = ('Nei Documenti, nella cartella Verbali, i file sono in un ordine che non si capisce niente, perché il nome comincia con "verbale" e la data è scritta in fondo. Mettimi la data davanti, al contrario, '
           'così si ordinano da soli: "verbale 7 marzo 2024" deve diventare "2024-03-07 verbale". Quelli senza data non li toccare.')

# ---------------------------------------------------------------- l'esempio
for detto, voluto in ((VERBALI, ("verbale 7 marzo 2024", "2024-03-07 verbale")), ("«a b.pdf» → «b a.pdf»", ("a b.pdf", "b a.pdf")), ("foto_mare.jpg diventa foto mare.jpg", ("foto_mare.jpg", "foto mare.jpg")),
                      ("rename them: “report 1.5.2024” should become “2024-05-01 report”", ("report 1.5.2024", "2024-05-01 report")), ("„Protokoll 7. März 2024“ soll „2024-03-07 Protokoll“ heißen", ("Protokoll 7. März 2024", "2024-03-07 Protokoll")),
                      ("«rapport 7 mars 2024» doit devenir «2024-03-07 rapport»", ("rapport 7 mars 2024", "2024-03-07 rapport")), ("rinomina tutto con la data davanti", None), ("sposta «a» e «b»", None), ("", None), (None, None)):
    ver(N.esempio(detto) == voluto, f"l'esempio in «{str(detto)[-70:]}»", N.esempio(detto))

# ---------------------------------------------------------------- la regola
for detto, casi in ((VERBALI, {"verbale 7 marzo 2024.pdf": "2024-03-07 verbale.pdf", "verbale 12 ottobre 2023.pdf": "2023-10-12 verbale.pdf", "verbale straordinario 3 maggio 2025.pdf": "2025-05-03 verbale straordinario.pdf",
                               "verbale 05-11-2025.pdf": "2025-11-05 verbale.pdf", "verbale 10.4.2026.pdf": "2026-04-10 verbale.pdf", "verbale 6 febbraio 2026.docx": "2026-02-06 verbale.docx", "modello verbale.docx": "",
                               "2024-03-07 verbale.pdf": "", "verbale 31.12.2024 e 3.1.2025.pdf": ""}),
                    ("“Protokoll 7. März 2024” soll “2024-03-07 Protokoll” heißen", {"Protokoll 12. Oktober 2023.pdf": "2023-10-12 Protokoll.pdf"}), ("«2024-03-07 report» becomes «report March 7, 2024»", {"2023-12-25 report.pdf": "report December 25, 2023.pdf"}),
                    ("«Fattura Rossi» deve diventare «Fattura Rossi (pagata)»", {"Fattura Bianchi.pdf": "Fattura Bianchi (pagata).pdf"}), ("«foto_mare.jpg» diventa «foto mare.jpg»", {"foto_monte_bianco.jpg": "foto monte bianco.jpg"})):
    fai = N.regola(*N.esempio(detto))
    ver(fai and {n: N.nuovo(fai, n) for n in casi} == casi, f"la regola di «{N.esempio(detto)[1]}»", fai and {n: N.nuovo(fai, n) for n in casi})
for detto in ("«Rossi Anna» deve diventare «Anna Rossi»", "«pippo» in «pluto»", "«scan0001» deve diventare «bolletta luce»", "«verbale 7 marzo 2024» deve diventare «2024-03-08 verbale»"):
    ver(N.regola(*N.esempio(detto)) is None, f"da «{detto}» una regola per tutti non si capisce: non la inventa")

# ---------------------------------------------------------------- dal PC all'AI e ritorno
FILE = ["foglio firme.pdf", "modello verbale.docx", "verbale 4 giugno 2024.pdf", "verbale 05-11-2025.pdf", "verbale 7 marzo 2024.pdf"]
ELENCO = "Documenti/Verbali (C:\\Users\\ada\\Documents\\Verbali): 0 cartelle, 5 file.\n" + "\n".join(f"- {n} — 700 byte, 25/12/2026 10:58" for n in FILE)
arrivate = []


async def chiedi(utente, pc, azione, a=None, attesa=0, **_):
    a = dict(a or {})
    arrivate.append(a)
    if a["azione"] == "elenca":
        return {"ok": True, "testo": ELENCO}
    return {"ok": True, "testo": f"Rinominati in Documenti/Verbali: {len(a['file'])}, controllato.", "quanti": len(a["file"]), "in": "Documenti/Verbali", "file": a.get("nomi") or a["file"], "no": 0}


collegamento_pc.chiedi = chiedi


def usa(strumento, a, chiesto=VERBALI):
    s = {"username": "ada", "conv_id": "", "chi": None, "modo": "ignora", "messages": [], "media": [], "passi": [], "prefs": {}, "chiesto": chiesto, "user_message": chiesto, "sul_pc": True, "quaderno": ragionamento.Quaderno(chiesto),
         "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "18", "sistema": "Windows"}], "luogo_pc": {"pc": "pc1", "tipo": "sessione"}, "chieste": frozenset(), "chieste_pc": frozenset(), "nomi_attivi": set()}
    arrivate.clear()
    return asyncio.run(R._esegui_file(s, strumento, a))


GIUSTI = {"verbale 4 giugno 2024.pdf": "2024-06-04 verbale.pdf", "verbale 05-11-2025.pdf": "2025-11-05 verbale.pdf", "verbale 7 marzo 2024.pdf": "2024-03-07 verbale.pdf"}
r = usa("pc_file_leggi", {"azione": "elenca", "cartella": "Verbali"})
ver("I NOMI NUOVI li fa l'app" in r and "3 file" in r and '"nomi": ["come nell\'esempio"]' in r and "Verbali" in r, "sotto l'elenco c'e' la chiamata pronta, una per tutti", r[-600:])
r = usa("pc_file_cambia", {"azione": "rinomina", "cartella": "C:\\Users\\ada\\Documents\\Verbali", "nomi": ["come nell'esempio"]})
ver(dict(zip(arrivate[-1]["file"], arrivate[-1]["nomi"])) == GIUSTI and "come nell'esempio dell'utente" in r, "«come nell'esempio»: al PC arrivano i nomi giusti, e solo dei file con la data", (arrivate, r))
r = usa("pc_file_cambia", {"azione": "rinomina", "cartella": "Verbali", "file": FILE[2:], "nomi": ["2024-06-04 verbale 4 giugno 2024.pdf", "2025-11-05 verbale 05-11-2025.pdf", "2024-03-07 verbale 7 marzo 2024.pdf"]})
ver(dict(zip(arrivate[-1]["file"], arrivate[-1]["nomi"])) == GIUSTI, "i nomi sbagliati dell'AI diventano quelli dell'esempio", arrivate)
r = usa("pc_file_cambia", {"azione": "rinomina", "cartella": "Documenti/Verbali", "nomi": ["2024-03-07 verbale 7 marzo 2024.pdf", "2024-10-12 verbale 12 ottobre 2023.pdf", "2024-03-07 verbale 7 marzo 2024.pdf"]})
ver(dict(zip(arrivate[-1]["file"], arrivate[-1]["nomi"])) == GIUSTI, "nomi fatti a mano, sbagliati e doppi, senza dire di quali file: li fa l'app", (arrivate, r))
r = usa("pc_file_cambia", {"azione": "rinomina", "cartella": "Documenti/Verbali", "file": ["verbale 7 marzo 2024.pdf"], "nomi": ["2024-03-07 verbale 7 marzo 2024.pdf"]})
ver(dict(zip(arrivate[-1]["file"], arrivate[-1]["nomi"])) == GIUSTI and "Li ha cambiati tutti e 3" in r, "ne passa uno e l'utente parlava di tutti: si fanno tutti in una volta", (arrivate, r))
r = usa("pc_file_cambia", {"azione": "rinomina", "file": ["Documenti/Verbali/verbale 4 giugno 2024.pdf"], "nomi": ["x.pdf"]})
ver(dict(zip(arrivate[-1]["file"], arrivate[-1]["nomi"])) == GIUSTI and arrivate[-1]["cartella"] == "Documenti/Verbali" and arrivate[0]["cartella"] == "Documenti/Verbali", "anche se la cartella e' scritta davanti al nome", (arrivate, r))
SOLO = "Nei Documenti, cartella Verbali: \"verbale 7 marzo 2024\" deve diventare \"2024-03-07 verbale\""
r = usa("pc_file_cambia", {"azione": "rinomina", "cartella": "Verbali", "file": ["verbale 7 marzo 2024.pdf"], "nomi": ["2024-03-07 verbale.pdf"]}, SOLO)
ver(arrivate[-1]["file"] == ["verbale 7 marzo 2024.pdf"] and "tutti e" not in r, "se parla di un file solo, uno solo", (arrivate, r))
for frase, tanti in ((VERBALI, True), (SOLO, False), ("Il file «a 1.2.2024.pdf» deve diventare «2024-02-01 a.pdf»", False), ("«a_b.jpg» deve diventare «a b.jpg», e così via", True), ("rename them all: “report 1.5.2024” should become “2024-05-01 report”", True),
                     ("«tutte le foto.zip» deve diventare «foto.zip»", False)):
    ver(N.per_tanti(frase) is tanti, f"«{frase[-60:]}»: {'tutti' if tanti else 'uno'}")
r = usa("pc_file_cambia", {"azione": "rinomina", "cartella": "Foto", "file": ["Rossi Anna.jpg", "Bianchi Ugo.jpg"], "nomi": ["Rossi Anna 1.jpg", "Bianchi Ugo 1.jpg"]}, "«Rossi Anna» deve diventare «Anna Rossi», e gli altri uguale")
ver(r.startswith("NON FATTO") and "«Anna Rossi»" in r and not arrivate, "una regola che non si capisce: l'esempio vale lo stesso", r)
r = usa("pc_file_cambia", {"azione": "rinomina", "cartella": "Foto", "file": ["Rossi Anna.jpg", "Bianchi Ugo.jpg"], "nomi": ["Anna Rossi.jpg", "Ugo Bianchi.jpg"]}, "«Rossi Anna» deve diventare «Anna Rossi», e gli altri uguale")
ver(arrivate and arrivate[-1]["nomi"] == ["Anna Rossi.jpg", "Ugo Bianchi.jpg"], "e se l'ha seguito, i nomi li fa l'AI", r)
r = usa("pc_file_cambia", {"azione": "rinomina", "cartella": "Foto", "file": ["a.jpg"], "nomi": ["mare.jpg"]}, "Nella cartella Foto rinomina a.jpg in mare.jpg")
ver(arrivate and arrivate[-1]["file"] == ["a.jpg"] and arrivate[-1]["nomi"] == ["mare.jpg"], "«rinomina a.jpg in mare.jpg»: come prima", (arrivate, r))

# ---------------------------------------------------------------- ha cercato «verbale» invece di guardare la cartella: vale come l'elenco (25/12/2026)
CERCATI = "PC1: Trovati 4 con «verbale» in Documenti/Verbali:\n" + "\n".join(f"- Documenti/Verbali/{n} — 1 KB, 25/12/2026 13:06" for n in ("modello verbale.docx", "verbale 16 maggio 2026.pdf", "verbale 05-11-2025.pdf", "verbale 9 gennaio 2025.pdf"))
ver(N.nell_elenco(CERCATI) == ("Documenti/Verbali", ["modello verbale.docx", "verbale 16 maggio 2026.pdf", "verbale 05-11-2025.pdf", "verbale 9 gennaio 2025.pdf"]), "trovati tutti in una cartella: e' il suo elenco", N.nell_elenco(CERCATI))
ver("3 file" in N.pronta(VERBALI, CERCATI) and '"cartella": "Documenti/Verbali", "nomi": ["come nell\'esempio"]' in N.pronta(VERBALI, CERCATI), "e i nomi nuovi sono gia' pronti, senza aprirli uno per uno", N.pronta(VERBALI, CERCATI))
ver(N.nell_elenco(CERCATI + "\n- Download/verbale vecchio.pdf — 1 KB, 1/1/2026 10:00")[0] == "" and N.nell_elenco(CERCATI + "\n… altri 12: aggiungi una parola.")[0] == "", "sparsi in due cartelle, o non tutti: niente")

# ---------------------------------------------------------------- sul Desktop c'e' solo una cartella, e il PC la fa vedere subito: i file sono i suoi (26/12/2026)
DUE = ("PC1: Desktop (C:\\Users\\Marta\\Desktop): 1 cartella, 0 file.\n- Lana/ (1 cartella, 2 file)\n\nDentro c'e': Desktop/Lana (C:\\Users\\Marta\\Desktop\\Lana): 1 cartella, 2 file.\n- Fiera/ (3 file)\n"
       "- guanti.pdf — 1 KB, 25/12/2026 13:06\n- sciarpa.jpg — 1 KB, 25/12/2026 13:06")
ver(N.nell_elenco(DUE) == ("Desktop/Lana", ["guanti.pdf", "sciarpa.jpg"]), "i file sono della cartella dentro", N.nell_elenco(DUE))
ver(N.nell_elenco(DUE.replace("0 file.\n- Lana/ (1 cartella, 2 file)", "1 file.\n- Lana/ (1 cartella, 2 file)\n- conto.txt — 1 KB, 25/12/2026 13:06"))[0] == "Desktop", "se fuori ce n'e' anche uno solo, resta quella di fuori")
for storto in (None, 5, "", "Dentro c'e': ", "Dentro c'e': niente", ["x"]):
    ver(isinstance(N.quella_dentro(storto), str), f"testo storto: {storto!r}")

# ---------------------------------------------------------------- una domanda non cambia i file
RIMBORSO = "Quanto devo farmi rimborsare per i viaggi di dicembre? Ho segnato tutto in viaggi dicembre.txt, sta nei Download. Mi danno 0,42 euro a chilometro, ma solo per i viaggi di lavoro."
r = usa("pc_file_cambia", {"azione": "cambia_testo", "file": "Download/viaggi dicembre.txt", "cerca": "Chilometri", "testo": "Rimborso 169,68"}, RIMBORSO)
ver(r.startswith("NON CAMBIATO: l'utente ha fatto una domanda") and not arrivate and ragionamento.fallito("pc_file_cambia", r), "«quanto devo farmi rimborsare?» non riscrive il file, e non chiede nemmeno il permesso", r)
for t, si in ((RIMBORSO, True), ("Mi fai una lista della spesa? Mettila sul desktop", False), ("Puoi togliere la riga di ieri da spese.txt?", False), ("cosa c'è scritto in lettera.txt?", True), ("Nella cartella Verbali rinomina tutto", False),
              ("Quale di questi file è il più vecchio? Buttalo", False), ("sì, procedi", False), ("How much did I spend in November?", True), ("Can you rename these files?", False), ("Wie viel habe ich ausgegeben?", True)):
    ver(non_chiesto.solo_una_domanda(t) is si, f"«{t[:60]}»: {'solo una domanda' if si else 'vuole che si faccia'}")
t0 = time.time()
for lungo in ('"a" ' * 3000, "«" * 9000, '"verbale 7 marzo 2024" deve ' * 400, "deve diventare " * 900, "a.pdf " * 2000, "7 marzo 2024 " * 900, "i " * 9000, "tutti " * 3000, "les " * 4000):
    N.esempio(lungo), N._data(lungo), N.per_tanti(lungo), N.cartella({'file': lungo}), N.nell_elenco(lungo), non_chiesto.solo_una_domanda(lungo)
ver(time.time() - t0 < 1.5, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
