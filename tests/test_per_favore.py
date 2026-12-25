"""«Mi sposti Rosa dai Verdi ai Gialli?» e' una richiesta, anche se finisce con un punto di domanda (app/per_favore.py, 25/12/2026).

    python tests/test_per_favore.py
"""
import os
import pathlib
import sys
import tempfile
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
os.environ.update({k: "" for k in ("SUPABASE_URL", "SUPABASE_KEY", "DATI_LOCALI", "JACK_PERSONALE", "OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "GOOGLE_API_KEY", "CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID")})
os.environ.update(SECRET_KEY="t", JACK_PC_DATI=tempfile.mkdtemp(prefix="jack_favore_"))
sys.path.insert(0, str(RADICE))

from app import controllo_finale, non_chiesto, per_favore as G  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:900]}"), flush=True)


RICHIESTE = ["Mi sposti Rosa dai Verdi ai Gialli?", "Nel file elenco.txt dei Documenti mi ordini i nomi?", "Me lo salvi in PDF?", "Puoi segnare che Conti ha pagato la quota di dicembre?", "Potresti per favore rinominare le foto?", "Mi segni che Conti ha pagato?",
             "Mi butti via le foto doppie che ci sono in Download?", "Riesci a mettere le foto in ordine?", "Ti dispiace stamparlo due volte?", "Mi faresti il favore di chiudere tutto?", "Ciao Jack. Mi alzi i prezzi del 10%?", "Mi levi il latte dalla lista spesa.txt?",
             "Mi numeri le foto della cartella Gita da 1 a 20?", "Me ne fai due copie?", "Potresti anche salvarmelo sul desktop?", "Glielo mandi a Marta?", "Would you swap Rosa and Viola?", "Will you sort the names in list.txt?", "Can you please rename the photos?",
             "¿Me pasas a Rosa a los Amarillos?", "¿Puedes mover las fotos?", "Tu passes Rosa dans les Jaunes ?", "Peux-tu renommer les photos ?", "Verschiebst du Rosa zu den Gelben?", "Kannst du die Fotos umbenennen?", "Pode mover as fotos?", "Você passa a Rosa para os Amarelos?"]
DOMANDE = ["Mi dici quanto ho speso?", "Puoi dirmi se hai salvato il file?", "Puoi spiegarmi come si fa?", "Quanto ci metti?", "Come mai ci metti tanto?", "Quanto mi costi al mese?", "Mi ricordi quando scade il contratto?", "Mi leggi il file?", "Hai salvato il file?",
           "È giusto spostare Rosa nei Gialli?", "Rosa è già nei Gialli?", "Mi fai vedere le foto?", "Can you tell me how much I spent?", "Could you explain it?", "What would you do?", "¿Me dices cuánto he gastado?", "¿Puedes decirme cuánto?", "Tu sais combien ?", "Peux-tu me dire combien ?",
           "Kannst du mir sagen, wie viel?", "Hast du es gespeichert?", "Pode dizer quanto gastei?", "Mi conviene comprarlo?", "Ti sembra giusto?", "Mi aiuti a capire la bolletta?", "Would it be better?", "Sai se Conti ha pagato?", "Ci sono errori?", "Mi serve un permesso?", "Conti ha pagato?", "Mi calcoli il totale?"]
for f in RICHIESTE:
    ver(G.in_una_frase(f) and controllo_finale.da_fare(f), f"e' una richiesta: «{f}»")
for f in DOMANDE:
    ver(not G.in_una_frase(f), f"e' una domanda: «{f}»")
ver(not G.chiede_di_fare("Mi sposti Rosa nei Gialli.") and not controllo_finale.da_fare("Conti ha segnato la quota?"), "senza il punto di domanda ci pensano gli altri, e «Conti ha segnato…?» resta una domanda")
for azione, a in (("sposta_righe", {"righe": [{"riga": "Rosa", "sotto": "Gialli"}]}), ("rinomina", {"nomi": ["Gita {n}"]}), ("cestina", {"file": ["doppioni"]})):
    for detto in ("Nel file elenco.txt dei Documenti mi sposti Rosa dai Verdi ai Gialli?", "Mi numeri le foto della cartella Gita da 1 a 20?", "Mi butti via le foto doppie che ci sono in Download?"):
        ver(not non_chiesto.sui_file(azione, a, detto), f"si fa ({azione}): «{detto}»", non_chiesto.sui_file(azione, a, detto))
for detto, no in (("Impacchettami le foto della cartella Gita in un file solo", False), ("Fammi un pacchetto unico con le foto della gita", False), ("Bundle the photos into one file", False), ("Mets toutes les photos dans un seul fichier", False), ("Prepara la cartella Fatture per il commercialista", False),
                  ("Unisci questi PDF in un file solo", True), ("Metti i dati dei due fogli in un file solo Excel", True), ("Sposta le foto nella cartella Gita", True), ("Crea un file con la lista della spesa", True), ("Prepara i documenti da dare al notaio, tutti in un file", False)):
    ver(bool(non_chiesto.sui_file("comprimi", {"in": "Desktop/foto.zip"}, detto)) is no, f"lo zip {'non l\'ha chiesto' if no else 'va bene'}: «{detto}»", non_chiesto.sui_file("comprimi", {"in": "Desktop/foto.zip"}, detto))
for detto, cartella, no in (("Preparami sul desktop il posto per le foto delle ferie", "Desktop/Vacanze", False), ("Set up folders for each month inside Invoices", "Documenti/Invoices/2025", False), ("Rinomina la bolletta che c'è nella cartella Casa", "Documenti/Vecchie", True)):
    ver(bool(non_chiesto.sui_file("crea_cartella", {"cartella": cartella}, detto)) is no, f"la cartella {'non l\'ha chiesta' if no else 'va bene'}: «{detto}»", non_chiesto.sui_file("crea_cartella", {"cartella": cartella}, detto))
for storto in (None, 7, "", "?", [], "???"):
    ver(G.chiede_di_fare(storto) is False and G.in_una_frase(storto) is False, f"dati storti: {storto!r}")
t0 = time.time()
for x in ("mi " * 9000, "puoi " * 9000, "ti va di " * 5000, "a" * 40000, "can you please " * 4000, "tu me les " * 5000, "me los " * 6000, "voce " * 9000):
    G.in_una_frase(x + "?")
    G.chiede_di_fare(x + "?")
ver(time.time() - t0 < 2, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
