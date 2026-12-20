"""Prove gratuite una volta sola: niente email usa e getta, e la prova del Team una volta per persona."""
import os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", JACK_PERSONALE="", EMAIL_TEMPORANEE_EXTRA="usaegetta.it")
from datetime import datetime
from fastapi.testclient import TestClient
from app import email_temporanee, team, users
from app.main import app

ok = True


def ver(c, m):
    global ok
    print(("OK   " if c else "FAIL ") + m)
    ok &= bool(c)


ver(email_temporanee.e_temporanea("pippo@mailinator.com"), "mailinator: temporanea")
ver(email_temporanee.e_temporanea("x@abc.yopmail.com"), "sottodominio di yopmail: temporanea")
ver(email_temporanee.e_temporanea("x@usaegetta.it"), "dominio aggiunto da Render: temporanea")
ver(not email_temporanee.e_temporanea("mario@gmail.com") and not email_temporanee.e_temporanea("a@studio-rossi.it"),
    "gmail e domini veri: no")

c = TestClient(app)
r = c.post("/registrati", data={"email": "furbo@mailinator.com", "password": "password-123", "accetto": "1"})
ver(r.status_code == 400 and "temporanee" in r.text, "registrazione con email temporanea: rifiutata")

users.registra("ugo", "ugo@esempio.it", "password-123", confermata=True)
primo = team.crea("ugo", "Bar Uno", "soci", "bar")
ver(team.in_prova(primo), "primo Team: in prova")
team.scrivi({**primo, "membri": {}})  # come se l'avesse chiuso
from app import preferenze
preferenze.aggiorna_interni("ugo", lambda d: d.pop("_team", None))
secondo = team.crea("ugo", "Bar Due", "soci", "bar")
ver(not team.in_prova(secondo), "Team rifatto dalla stessa persona: senza prova")
users.registra("ugo2", "ugo+bis@esempio.it", "password-123", confermata=True)
terzo = team.crea("ugo2", "Bar Tre", "soci", "bar")
ver(not team.in_prova(terzo), "stessa email con un alias, altro account: senza prova")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
