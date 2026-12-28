"""La risposta sta scritta dentro ai file (app/dentro_i_documenti.py, 25/12/2026): «dai nomi non si capisce di chi sono, rinominali con cognome e nome, e fammi un foglio coi telefoni».
Con le cartelle vere (finte) di file_pc.py, senza AI."""
import os
import pathlib
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_API_KEY="", ANTHROPIC_API_KEY="", R2_ACCOUNT_ID="", JACK_PC_DATI=tempfile.mkdtemp(), JACK_SENZA_CORNICE="1")
os.environ.setdefault("SECRET_KEY", "prova")

import asyncio  # noqa: E402
import json  # noqa: E402

from app import ai_router as R, cestino, collegamento_pc, dentro_i_documenti as D, documenti, file_pc as F, fine_lavoro, pc_strumenti, ragionamento  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:1800]}")


CHIESTO = ("Cerco personale per il forno e nella cartella Curriculum, sul desktop, ho salvato i sei che mi sono arrivati, ma dai nomi dei file non si capisce di chi sono. Rinominali con cognome e nome. "
           "Poi fammi un foglio Excel con nome, telefono, che lavoro vuole fare e da quando può cominciare. E fra quelli che si propongono per il banco prendi chi può cominciare prima di tutti e scrivi in Word la lettera.")
for frase in (CHIESTO, "Leggi le ricevute nella cartella Medico e dimmi quanto ho speso", "Quanto ho speso di bollette nel 2026?", "Nella cartella Moduli ci sono i moduli dei bambini: fammi un elenco con nome, telefono e allergie",
              "Rename the scans with the date and the supplier", "I can't tell what these files are, please sort it out", "Benenne die Dateien mit Nachname und Name um", "Renomme les fichiers avec le nom du client",
              "Haz una tabla con nombre y teléfono de cada uno", "Riassumimi i tre contratti", "Confronta i due preventivi"):
    ver(D.serve(frase), f"bisogna aprirli: «{frase[:70]}»")
for frase in ("Metti in ordine il desktop: le foto in Foto", "Fai uno zip della cartella Foto", "Sposta i pdf nei Documenti", "Butta i file doppi", "Rinomina i verbali: \"verbale 7 marzo 2024\" deve diventare \"2024-03-07 verbale\"", "Stampa relazione.docx",
              "Quanto pesa la cartella Film?", "Apri la cartella Vacanze", ""):
    ver(not D.serve(frase), f"bastano i nomi: «{frase[:70]}»")

# ---------------------------------------------------------------- sul computer
BASE = pathlib.Path(tempfile.mkdtemp()).resolve()   # su GitHub il percorso arriva scritto corto (RUNNER~1)
CASA = BASE / "Marta"
SC, DOC = CASA / "Desktop", CASA / "Documenti"
for x in (SC / "Curriculum", DOC, CASA / "Download"):
    x.mkdir(parents=True)
F.Path.home = staticmethod(lambda: CASA)
pc_strumenti.Path.home = F.Path.home
vere = pc_strumenti._di_sistema
pc_strumenti._di_sistema = lambda p: p != BASE and BASE not in p.parents and vere(p)
F._VERE.update(desktop=SC, download=CASA / "Download", documenti=DOC)
cestino.WINDOWS, cestino.SU_MAC, cestino._CESTINI = False, False, []
F._nel_cestino = lambda p: p.unlink()   # mai nel Cestino vero


def fai(tipo, *righe):
    return documenti.crea(tipo, righe[0], [{"titolo": "", "testo": "\n".join(righe[1:])}])[1]


CV = {"curriculum europeo.docx": fai("word", "Sonia Ferri", "Recapito: 333 5550147", "Lavoro cercato: addetta al banco", "Referenze: Pasticceria del Lago, 333 5550192", "Libera dal 18 gennaio 2027"),
      "cv nuovo.docx": fai("word", "CV - INES CARUSO", "cell. 333 5550162", "Mi propongo per: banco", "Da quando: 25 gennaio 2027"),
      "CV_def(2).pdf": fai("pdf", "CURRICULUM VITAE", "Molinari Teresa, 38 anni", "Cellulare: 333 5550121", "Mi propongo per: vendita al banco", "Disponibile dal 1 febbraio 2027"),
      "documento.pdf": fai("pdf", "Walter Pozzo", "tel 333 5550133", "Fornaio, turno di notte", "Disponibile subito"),
      "io.txt": "Mi chiamo Ugo Bellini, telefono 333 5550178. Cerco un posto da banconista, dal 7 gennaio 2027.".encode(),
      "scan0007.pdf": fai("pdf", "MARCHETTI DINO", "Tel. 333 5550110", "Pasticcere", "Da marzo 2027")}
for n, dati in CV.items():
    (SC / "Curriculum" / n).write_bytes(dati)
chieste = []


async def chiedi(utente, pc, azione, a=None, attesa=0, **_):
    chieste.append((azione, dict(a or {})))
    return pc_strumenti.esegui(azione, a or {}) if azione != "file_pc" else F.esegui(a or {}) if hasattr(F, "esegui") else pc_strumenti.esegui("file_pc", a or {})


async def libero(*a, **k):
    return ""


collegamento_pc.chiedi = chiedi
R._autorizza = libero


def stato(chiesto):
    return {"username": "marta", "conv_id": "c1", "chi": None, "modo": "auto", "messages": [], "media": [], "passi": [], "prefs": {}, "chiesto": chiesto, "user_message": chiesto, "sul_pc": True, "comincia": time.time(),
            "quaderno": ragionamento.Quaderno(chiesto), "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "22", "sistema": "Windows"}], "luogo_pc": {"pc": "pc1", "tipo": "sessione", "cartella": str(DOC)},
            "progetto_codice": None, "chieste": frozenset(), "chieste_pc": frozenset(), "nomi_attivi": "pc_file_leggi pc_file_cambia", "schermo_ok": {"pc1"}}


def usa(s, nome, **a):
    r = asyncio.run(R._esegui_file(s, nome, a))
    s["messages"].append({"role": "assistant", "content": "", "tool_calls": [{"id": "x", "function": {"name": nome, "arguments": json.dumps(a)}}]})
    s["messages"].append({"role": "tool", "tool_call_id": "x", "content": r})
    fine_lavoro.letto(s, r)
    return r


s = stato(CHIESTO)
r = usa(s, "pc_file_leggi", azione="elenca", cartella="Desktop/Curriculum")
ver("LI HO GIA' APERTI IO" in r and all(x in r for x in ("Sonia Ferri", "INES CARUSO", "Molinari Teresa", "Walter Pozzo", "Ugo Bellini", "MARCHETTI DINO")) and "- scan0007.pdf" in r, "guarda l'elenco, e i sei documenti sono gia' aperti", r)
ver("dalla prima all'ultima" in r and r.index("- subito: «documento.pdf»") < r.index("- 07/01/2027: «io.txt»") < r.index("- 18/01/2027: «curriculum europeo.docx»") < r.index("- 25/01/2027") < r.index("- 01/02/2027"), "e le date sono in ordine", r[-1500:])
ver(len(s["documenti_letti"]) == 6 and all(k.startswith("Desktop") for k in s["documenti_letti"]), "li tiene a mente", list(s["documenti_letti"]))
r = usa(s, "pc_file_leggi", azione="elenca", cartella="Desktop/Curriculum")
ver("LI HO GIA' APERTI IO" not in r, "la seconda volta non li rilegge", r[-300:])
ver("LI HO" not in usa(stato("Metti il file orari.txt nella cartella Curriculum"), "pc_file_leggi", azione="elenca", cartella="Desktop/Curriculum"), "se bastano i nomi non li apre")

# senza aver letto: li apre lui, e non rinomina a caso
s = stato(CHIESTO)
nomi = ["curriculum europeo.docx", "cv nuovo.docx", "CV_def(2).pdf", "documento.pdf", "io.txt", "scan0007.pdf"]
r = usa(s, "pc_file_leggi", azione="leggi", cartella="Desktop/Curriculum", file="cv nuovo.docx")
ver(list(s["documenti_letti"]) and "INES CARUSO" in next(iter(s["documenti_letti"].values())), "uno letto da solo", s.get("documenti_letti"))
ver("LI HO GIA' APERTI IO" in r and len(s["documenti_letti"]) == 6, "e gli altri cinque li apre l'app nello stesso colpo (mai_aperti.py)", r[-300:])
s["documenti_letti"] = dict(list(s["documenti_letti"].items())[:1])   # come se non ci fosse riuscita: si arriva a rinominare con uno solo letto
r = usa(s, "pc_file_cambia", azione="rinomina", cartella="Desktop/Curriculum", file=nomi, nomi=["CV_Sonia_Ferri.docx", "CV_Ines_Caruso.docx", "Curriculum_CV_def2.pdf", "Curriculum_documento.pdf", "Curriculum_io.txt", "Curriculum_scan0007.pdf"])
ver(r.startswith("NON RINOMINATO ANCORA") and "Walter Pozzo" in r and "INES CARUSO" not in r and (SC / "Curriculum/io.txt").exists(), "sta per rinominare quelli che non ha letto: li apre l'app", r)
r = usa(s, "pc_file_cambia", azione="rinomina", cartella="Desktop/Curriculum", file=nomi, nomi=["Ferri Sonia.docx", "Caruso Ines.docx", "Molinari Teresa.pdf", "Marchetti Dino.pdf", "Bellini Ugo.txt", "Pozzo Walter.pdf"])
ver(r.startswith("NON RINOMINATO:") and "«documento.pdf» → «Marchetti Dino.pdf»? Dentro c'e' scritto: «Walter Pozzo" in r and "Ferri" not in r.split("I nomi giusti")[0] and '"Pozzo Walter.pdf"' in r, "due nomi scambiati: glielo dice, e la chiamata coi nomi giusti e' pronta", r)
r = usa(s, "pc_file_cambia", azione="rinomina", cartella="Desktop/Curriculum", file=nomi, nomi=["Ferri Sonia.docx", "Caruso Ines.docx", "Molinari Teresa.pdf", "Pozzo Walter.pdf", "Bellini Ugo.txt", "Marchetti Dino.pdf"])
ver("Rinominati" in r and sorted(p.name for p in (SC / "Curriculum").iterdir()) == sorted(["Ferri Sonia.docx", "Caruso Ines.docx", "Molinari Teresa.pdf", "Pozzo Walter.pdf", "Bellini Ugo.txt", "Marchetti Dino.pdf"]), "coi nomi giusti: fatto", r)
ver(sorted(k.rsplit("/", 1)[-1] for k in s["documenti_letti"])[0] == "Bellini Ugo.txt" and len(s["documenti_letti"]) == 6, "e li tiene a mente col nome nuovo", list(s["documenti_letti"]))

# il foglio con due righe su sei
def foglio(*righe):
    s["messages"].append({"role": "assistant", "content": "", "tool_calls": [{"id": "f", "function": {"name": "crea_file", "arguments": json.dumps({"formato": "excel", "titolo": "Candidati", "fogli": [{"nome": "Candidati", "righe": [["nome", "telefono", "lavoro", "da quando"], *righe]}]})}}]})


SEI = [["Ferri Sonia", "333 5550147", "banco", "18/01/2027"], ["Caruso Ines", "333 5550162", "banco", "25/01/2027"], ["Molinari Teresa", "3335550121", "banco", "01/02/2027"], ["Pozzo Walter", "333-5550133", "fornaio", "subito"],
       ["Bellini Ugo", "333 5550178", "banco", "07/01/2027"], ["Marchetti Dino", "333 5550110", "pasticcere", "marzo"]]
foglio(*SEI[:2])
r = fine_lavoro._CONTROLLI["nel foglio"](s, "Fatto.")
ver("mancano" in r and all(x in r for x in ("«Molinari Teresa.pdf»", "«Pozzo Walter.pdf»", "«Bellini Ugo.txt»", "«Marchetti Dino.pdf»")) and "Ferri" not in r.split(":")[0] and "333 5550133" in r, "due righe su sei: dice quali mancano, e che cosa c'e' scritto dentro", r)
s["messages"].append({"role": "assistant", "content": "", "tool_calls": [{"id": "l", "function": {"name": "crea_file", "arguments": json.dumps({"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "", "testo": "Gentile Ugo Bellini, la aspettiamo martedì 12 gennaio alle 15"}]})}}]})
ver("mancano" in fine_lavoro._CONTROLLI["nel foglio"](s, "Fatto."), "la lettera scritta dopo non e' il foglio")
foglio(*SEI)
ver(fine_lavoro._CONTROLLI["nel foglio"](s, "Fatto.") == "", "ci sono tutti e sei", fine_lavoro._CONTROLLI["nel foglio"](s, "Fatto."))
foglio(*[[x[0], "", x[2], x[3]] for x in SEI])
ver(fine_lavoro._CONTROLLI["nel foglio"](s, "Fatto.") == "", "anche senza telefoni si riconoscono")
altro = {"documenti_letti": {f"Documenti/Gita/{n}": t for n, t in {"modulo 1.txt": "Alunno: Gallo Pietro\nTelefono 333 5550201\nAllergie: noci", "modulo 2.txt": "Alunno: Leoni Marta\nTelefono 333 5550202\nAllergie: nessuna",
                                                                    "modulo 3.txt": "Alunno: Conti Sara\nTelefono 333 5550203\nAllergie: latte", "elenco.xlsx": "Gallo Pietro\nLeoni Marta\nConti Sara\nRinaldi Bea"}.items()}}
ver(D.mancano(altro, "fammi un foglio con nome e telefono di ognuno", "Gallo Pietro 333 5550201\nLeoni Marta 333 5550202") .startswith("In quello che hai scritto manca «modulo 3.txt»: i documenti letti sono 3"), "l'elenco che li nomina tutti non e' uno di loro",
    D.mancano(altro, "fammi un foglio con nome e telefono di ognuno", "Gallo Pietro 333 5550201\nLeoni Marta 333 5550202"))
for che, chiesto, scritto in (("non li vuole tutti", "fammi un foglio con nome e telefono di chi è allergico", "Gallo Pietro 333 5550201"), ("un foglio che parla d'altro", "fammi un foglio con nome e telefono di ognuno", "Spese del mese: affitto 500, luce 60"), ("niente foglio", CHIESTO, "")):
    ver(D.mancano(altro, chiesto, scritto) == "", f"non dice niente: {che}", D.mancano(altro, chiesto, scritto))

# le stesse date scritte al contrario: nel foglio ci sono tutti (27/12/2026)
CORSI = {"documenti_letti": {f"Corsi/{i}.pdf": f"CENTRO CORSI\nAttestato n. {n}\nSi attesta che {chi}\nha frequentato {corso}\nScadenza: {quando}" for i, (n, chi, corso, quando) in enumerate((
    (1182, "MARIO ROSSI", "PRIMO SOCCORSO", "12/02/2027"), (1293, "MARIA ROSSI", "ANTINCENDIO", "09/10/2030"), (1301, "MARIO ROSSI", "ANTINCENDIO", "14/06/2028"), (1177, "MARIA ROSSI", "PRIMO SOCCORSO", "18/03/2029")))}}
FOGLIO_CORSI = "Mario Rossi | primo soccorso | 2027-02-12\nMaria Rossi | antincendio | 2030-10-09\nMario Rossi | antincendio | 2028-06-14\nMaria Rossi | primo soccorso | 2029-03-18"
TUTTI_I_CORSI = "Aprili tutti e fammi un foglio Excel con la persona, il corso e la scadenza di ogni attestato."
ver(D.mancano(CORSI, TUTTI_I_CORSI, FOGLIO_CORSI) == "", "«2030-10-09» e' «09/10/2030»", D.mancano(CORSI, TUTTI_I_CORSI, FOGLIO_CORSI))
ver("«1.pdf»" in D.mancano(CORSI, TUTTI_I_CORSI, FOGLIO_CORSI.replace("Maria Rossi | antincendio | 2030-10-09\n", "")), "uno manca davvero: lo dice", D.mancano(CORSI, TUTTI_I_CORSI, FOGLIO_CORSI.replace("Maria Rossi | antincendio | 2030-10-09\n", "")))

# il Desktop: solo quelli che si chiamano cosi'
ver(D.quali("Leggi le quattro bolle e fammi il totale", "Download", ["bolla 1.pdf", "bolla 2.pdf", "foto.jpg", "contratto.pdf", "Bolla_3.pdf"], True) == ["bolla 1.pdf", "bolla 2.pdf", "Bolla_3.pdf"], "nei Download solo le bolle")
ver(D.quali("Leggi tutto", "Desktop/X", [f"a{i}.pdf" for i in range(13)], False) == [], "tredici sono troppi")
t0 = time.time()
for lungo in ("con nome " * 9000, "rinomina " * 9000, "A" * 60000, "«a.txt»\n" * 9000, "1 gennaio 2027\n" * 5000, "prima di tutti " * 5000):
    D.serve(lungo), D.segna({}, lungo), D.in_ordine_di_data(lungo, {"a.txt": lungo[:6000], "b.txt": lungo[:6000]}), D.mancano({"documenti_letti": {f"c/{i}.txt": lungo[:6000] for i in range(12)}}, lungo, lungo)
    D.nomi_non_suoi({"documenti_letti": {"c/a.txt": lungo[:6000]}}, "rinomina", {"file": ["a.txt"], "nomi": [lungo[:300]]}, CHIESTO)
ver(time.time() - t0 < 6, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")
print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
