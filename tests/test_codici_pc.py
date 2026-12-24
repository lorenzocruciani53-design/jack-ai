"""Codici dei PC collegati: scadono (da 3 a 6 mesi) e si rinnovano da soli a ogni collegamento."""
import os, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="")
from app import collegamento_pc as cp, users

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


users.registra("elio", "elio@esempio.it", "password-123", confermata=True)
codice = cp.nuovo_codice("elio")
ver(codice.count(".") == 3 and cp.utente_da_codice(codice) == "elio", "codice nuovo con il periodo: valido")
ver(not cp.da_rinnovare(codice), "del periodo di adesso: niente da rinnovare")
vero = time.time
time.time = lambda: vero() + cp.PERIODO_CODICE  # 3 mesi dopo
ver(cp.utente_da_codice(codice) == "elio" and cp.da_rinnovare(codice), "3 mesi dopo vale ancora, ma si rinnova")
time.time = lambda: vero() + 2 * cp.PERIODO_CODICE + 10
ver(cp.utente_da_codice(codice) is None, "6 mesi dopo senza collegarsi: scaduto")
time.time = vero
finto = codice.rsplit(".", 1)[0] + f".p{cp._periodo() + 5}"
ver(cp.utente_da_codice(finto) is None, "periodo inventato: rifiutato")
vecchio = "jackpc." + codice.split(".")[1] + "." + cp._firma("elio")
ver(cp.utente_da_codice(vecchio) == "elio" and cp.da_rinnovare(vecchio), "codice di prima: vale ancora e si rinnova")
time.time = lambda: cp.FINE_CODICI_VECCHI + 1
ver(cp.utente_da_codice(vecchio) is None, "codice di prima dopo il 30/6/2027: non vale")
time.time = vero
# Jack.exe di prima del 20/12/2026 accetta solo il formato senza periodo: per lui si chiede il codice «vecchio».
per_vecchi = cp.nuovo_codice("elio", vecchio=True)
ver(per_vecchi == vecchio and cp.utente_da_codice(per_vecchi) == "elio" and cp.da_rinnovare(per_vecchi),
    "codice per i Jack.exe vecchi: vale e appena collegato si rinnova", per_vecchi)
import re
sorgente = (pathlib.Path(__file__).resolve().parents[1] / "desktop" / "jack_windows.py").read_text(encoding="utf-8")
schema = re.search(r're\.fullmatch\(r"(jackpc[^"]+)", codice\)', sorgente)[1]
ver(re.fullmatch(schema, codice) and re.fullmatch(schema, vecchio), "Jack.exe accetta tutti e due i formati")

# Un singhiozzo del database mentre si guarda un codice: il server non decide niente, il PC riprova da solo.
from app import preferenze
PC, interni = "c" * 32, preferenze.interni
prima = cp.nuovo_codice("elio", pc_id=PC)
ver(cp.riconosci(prima, PC) == ("elio", "suo"), "il codice di quel PC vale")
preferenze.aggiorna_interni("elio", lambda d: d.__setitem__("_pc_gen", 1))  # «Esci da tutti gli altri dispositivi»
dopo = cp.nuovo_codice("elio", pc_id=PC)
ver(cp.riconosci(prima, PC)[0] is None and cp.riconosci(dopo, PC) == ("elio", "suo"), "dopo «Esci da tutti» vale solo quello nuovo")


def con_un_errore(quale, cosa):
    """La lettura numero `quale` non riesce, le altre si'."""
    letture = []

    def zoppo(utente):
        letture.append(utente)
        if len(letture) == quale:
            raise OSError("tempo scaduto")
        return interni(utente)
    preferenze.interni = zoppo
    try:
        return cosa()
    except OSError:
        return "riprova"
    finally:
        preferenze.interni = interni


esiti = [con_un_errore(n, lambda: cp.riconosci(prima, PC)[0]) for n in (1, 2, 3)]
ver("elio" not in esiti and esiti[0] == "riprova", "col database che non risponde un codice non vale: si riprova", esiti)
ver(cp.codice_da_mandare("elio", PC, vecchio) == dopo, "a un PC col codice di prima si manda quello nuovo")
esiti = [con_un_errore(n, lambda: cp.codice_da_mandare("elio", PC, vecchio)) for n in (1, 2)]
ver(esiti == [None, None], "e se il database non risponde non gli si manda niente: tiene il suo", esiti)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
