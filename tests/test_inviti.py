"""Invita un amico: il link ricorda chi invita; 7 giorni di Plus a chi invita solo quando l'amico paga, una volta sola."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             SECRET_KEY="k", OPENROUTER_API_KEY="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="",
                             JACK_PERSONALE="", AMMINISTRATORI="", PIANI_ASSEGNATI="")
import pathlib, sys, warnings
from datetime import datetime, timedelta, timezone
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import crediti, inviti, main, pagamenti, piani, preferenze

conti = {"ok": 0, "fail": 0}


def ver(cond, nome, extra=""):
    conti["ok" if cond else "fail"] += 1
    print(("OK  " if cond else "FAIL") + " " + nome + ("" if cond else f"  {extra}"))


def nuovo(email, invito=""):
    c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
    if invito:
        c.get("/", params={"modo": "registrati", "invito": invito})
    ver(c.post("/registrati", data={"accetto": "1", "email": email, "password": "segreta123"}).status_code == 303, f"registrazione {email}")
    return c, c.get("/api/whoami").json()["username"]


def prova_finita(nome):
    passato = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_prova", {"piano": "plus", "fino": passato, "iniziata": passato}))


anna, nome_anna = nuovo("anna@prova.it")
r = anna.get("/api/invito").json()
ver("invito=" in r["link"] and "modo=registrati" in r["link"] and r["invitati"] == 0 and r["giorni"] == 7, "link personale", r)
codice = r["link"].split("invito=")[1]

bruno, nome_bruno = nuovo("bruno@prova.it", codice)
ver(preferenze.interni(nome_bruno).get("_invitato_da") == nome_anna, "l'amico ricorda chi l'ha invitato")
ver(anna.get("/api/invito").json()["invitati"] == 1, "chi invita vede che si e' registrato")
ver(piani.piano_di(nome_bruno) == "gratis", "l'amico comincia con Gratis: prove di Plus non ce ne sono piu'")

carlo, nome_carlo = nuovo("carlo@prova.it", "codice-inventato")
ver(not preferenze.interni(nome_carlo).get("_invitato_da"), "un codice inventato non vale")
ver(not inviti.segna_invitato(nome_anna, codice), "non si invita da soli")

prova_finita(nome_anna)
ver(piani.piano_di(nome_anna) == "gratis", "anna senza prova e' su Gratis")
pagamenti._premia_invito(nome_carlo)
ver(piani.piano_di(nome_anna) == "gratis", "un pagamento di chi non e' stato invitato non regala niente")

pagamenti._premia_invito(nome_bruno)
ver(piani.piano_di(nome_anna) == "plus", "l'amico paga: anna ha Plus")
fino = datetime.fromisoformat(preferenze.interni(nome_anna)["_plus_regalato_fino"])
ver(timedelta(days=6, hours=23) < fino - datetime.now(timezone.utc) <= timedelta(days=7), "per 7 giorni", fino)
detti = preferenze.interni(nome_anna).get(crediti._DA_DIRE) or []
ver(any("invitato" in x["testo"] and "7 giorni" in x["testo"] for x in detti), "Jack glielo dice in chat", detti)
pagamenti._premia_invito(nome_bruno)
ver(datetime.fromisoformat(preferenze.interni(nome_anna)["_plus_regalato_fino"]) == fino, "il rinnovo dopo non regala altri giorni")
r = anna.get("/api/invito").json()
ver(r["premi"] == 1 and r["regalo_fino"], "anna vede il regalo", r)

dario, nome_dario = nuovo("dario@prova.it", codice)
pagamenti._premia_invito(nome_dario)
nuovo_fino = datetime.fromisoformat(preferenze.interni(nome_anna)["_plus_regalato_fino"])
ver(timedelta(days=6, hours=23) < nuovo_fino - fino <= timedelta(days=7), "un secondo amico che paga: altri 7 giorni, in coda")

js = (pathlib.Path(main.__file__).resolve().parent.parent / "static" / "impostazioni.js").read_text(encoding="utf-8")
ver("invitaUnAmico(viva)" in js and "Ultimo giorno di Plus gratis" in js and "Resta su Plus" in js, "pagina Piano: invito e scelta dell'ultimo giorno")

print(f"\n{conti['ok']} ok, {conti['fail']} fail")
sys.exit(1 if conti["fail"] else 0)
