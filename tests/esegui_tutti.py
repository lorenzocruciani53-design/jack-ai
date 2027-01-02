"""Esegue tutti i test Python di Jack (tests/test_*.py), quattro alla volta, con le chiavi dei servizi veri vuote:
nessuna prova consuma le quote gratuite del Jack vero o scrive nei suoi dati. Lo usa anche la GitHub Action
(.github/workflows/test.yml). Uso: python tests/esegui_tutti.py [nomi...]   (senza nomi: tutti)
--pezzo 2/4: la seconda di quattro macchine. Su una sola, dal 30/12/2026, non finivano nei 40 minuti che da' GitHub.

Restano fuori i test che hanno bisogno di un server finto acceso a parte (vedi tests/LEGGIMI.md) e, su Linux,
quelli dell'app per PC.
Esce con 1 se anche un solo test fallisce."""
from __future__ import annotations

import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from itertools import chain

CARTELLA = pathlib.Path(__file__).resolve().parent
# Hanno bisogno di un server finto avviato a parte, di un browser o di Windows: si provano a mano.
A_PARTE = {
    "test_fase_a", "test_fase_b", "test_stream", "test_aggiorna", "test_diag", "test_app_jack",
}
# L'app per PC (Windows e Mac): comandi di Windows, profili dei browser, cattura dello schermo. Su Linux (GitHub, server)
# non c'e' e queste prove girano solo sul PC.
SOLO_PC = {"test_dove_app", "test_jack_code_schermo", "test_mac_pc"}
CHIAVI_VUOTE = ("OPENROUTER_API_KEY", "GROQ_API_KEY", "CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID", "GOOGLE_API_KEY",
                "ANTHROPIC_API_KEY", "NVIDIA_NIM_API_KEY", "POLLINATIONS_API_KEY", "BFL_API_KEY", "OPENAI_API_KEY", "RESEND_API_KEY", "STRIPE_SECRET_KEY",
                "STRIPE_WEBHOOK_SECRET", "SUPABASE_URL", "SUPABASE_KEY", "BREVO_API_KEY", "BRAVE_API_KEY", "R2_ACCESS_KEY_ID",
                "R2_SECRET_ACCESS_KEY", "SMTP_HOST", "JACK_PERSONALE", "MISTRAL_API_KEY")
# Un browser vero e un utente finto che clicca al momento giusto: in quattro insieme, sulla macchina di GitHub, arrivava tardi (27/12/2026). Queste girano da sole, dopo le altre.
DA_SOLE = ("test_guida_pc", "test_guida_pulsanti", "test_sito_giornata", "test_audio_altoparlante")   # le ultime due misurano secondi e volume: cadute tre volte in due giorni per la macchina carica (2/1/2027)
DURATA_MASSIMA = 600


def _uno(nome: str) -> tuple[str, bool, float, str]:
    # JACK_PC_DATI: i dati del PC collegato (stato, codice, pausa) in una cartella di prova per ogni test, mai quella
    # vera di questo PC, dove gira Jack in sottofondo (una prova lo chiudeva: il PC si scollegava a ogni giro).
    pc_finto = tempfile.mkdtemp(prefix=f"jack_{nome}_pc_")
    ambiente = {**os.environ, **{k: "" for k in CHIAVI_VUOTE}, "PYTHONIOENCODING": "utf-8", "DATI_LOCALI": "",
                "JACK_PC_DATI": pc_finto, "JACK_PAGINE_DIRETTE": "0"}   # i film, i treni e gli alberghi veri cambiano ogni giorno: chi li prova mette le sue pagine
    inizio = time.monotonic()
    try:
        r = subprocess.run([sys.executable, str(CARTELLA / f"{nome}.py")], cwd=CARTELLA.parent, env=ambiente,
                           capture_output=True, timeout=DURATA_MASSIMA)
        uscita = (r.stdout + r.stderr).decode("utf-8", "replace")
        andato = r.returncode == 0 and not any(riga.startswith("FAIL") for riga in uscita.splitlines())
    except subprocess.TimeoutExpired:
        uscita, andato = f"troppo lento (oltre {DURATA_MASSIMA} s)", False
    shutil.rmtree(pc_finto, ignore_errors=True)
    return nome, andato, time.monotonic() - inizio, uscita


def _caduti(uscita: str) -> list[str]:
    """Gli strumenti caduti per un errore di programma mentre la prova andava avanti."""
    return list(dict.fromkeys(m[0][:200] for m in re.finditer(r"\[strumenti\] \S+ e' caduto: (?:Attribute|Name|UnboundLocal|Type|Key|Index|Import)Error[^\n]*", uscita)))[:4]


def il_pezzo(nomi: list[str], quale: str) -> list[str]:
    """«2/4»: le prove della seconda macchina di quattro. Una ogni quattro, in ordine: quelle lente, che si somigliano nel nome, non finiscono tutte insieme."""
    n, quanti = map(int, quale.split("/"))
    if not 1 <= n <= quanti:
        raise SystemExit(f"--pezzo {quale}: la macchina va da 1 a {quanti}")
    return nomi[n - 1::quanti]


def main(nomi: list[str]) -> int:
    pezzo = ""
    if nomi and nomi[0] == "--pezzo":
        pezzo, nomi = nomi[1], nomi[2:]
    if not nomi:
        fuori = A_PARTE | (SOLO_PC if sys.platform.startswith("linux") else set())
        nomi = sorted(p.stem for p in CARTELLA.glob("test_*.py") if p.stem not in fuori)
    nomi = il_pezzo(nomi, pezzo) if pezzo else nomi
    falliti = []
    with ThreadPoolExecutor(max_workers=4) as gruppo:
        for nome, andato, secondi, uscita in chain(gruppo.map(_uno, [n for n in nomi if n not in DA_SOLE]), map(_uno, [n for n in nomi if n in DA_SOLE])):
            print(f"{'ok  ' if andato else 'FALLITO'} {nome} ({secondi:.0f} s)", flush=True)
            if andato and (caduti := _caduti(uscita)):   # uno strumento che cade non ferma la prova: l'AI trova un'altra strada e nessuno se ne accorge (25/12/2026)
                print("    attenzione, dentro qualcosa e' caduto: " + "; ".join(caduti), flush=True)
            if not andato:
                falliti.append(nome)
                rosse = [r for r in uscita.splitlines() if r.startswith(("FAIL", "NO  "))]   # «NO  » in cinque prove: senza, si leggeva solo «1 da guardare»
                righe = [r for r in uscita.splitlines() if r in rosse or "Error" in r or "Traceback" in r]
                print("    " + "\n    ".join((righe or uscita.splitlines())[-12:]), flush=True)
                if os.environ.get("GITHUB_ACTIONS"):  # su GitHub: il motivo si legge anche dalle annotazioni del controllo
                    # Prima i controlli falliti (che possono stare in alto), poi la coda.
                    coda = "\n".join(rosse[:15] + ["---"]
                                     + uscita.splitlines()[-20:])
                    coda = coda.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
                    print(f"::error title=Test fallito: {nome}::{coda}", flush=True)
    print(f"\n{len(nomi) - len(falliti)} su {len(nomi)} a posto" + (f"; falliti: {', '.join(falliti)}" if falliti else ""))
    return 1 if falliti else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
