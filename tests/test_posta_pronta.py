"""«Manda una mail a…» senza la posta collegata: la mail arriva pronta e identica a come e' stata dettata, col tasto che la apre. Nessuna rete."""
import asyncio, os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from esegui_tutti import CHIAVI_VUOTE

os.environ.update({k: "" for k in CHIAVI_VUOTE})
os.environ.update(DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(prefix="posta"), SECRET_KEY="prova", SUPABASE_URL="", SUPABASE_KEY="", R2_BUCKET="", JACK_PERSONALE="")
from app import ai_router as R, config, posta_pronta as P

assert not config.SUPABASE_URL
conta = {"ok": 0, "fail": 0}


def ver(cond, nome, visto=""):
    conta["ok" if cond else "fail"] += 1
    if not cond:
        print("FAIL", nome, visto)


for d in ("Manda una mail a prova@esempio.it con oggetto «Ciao»", "Puoi inviare una email al Condominio Olmi per il sollecito?", "Scrivi al Bar Prova per email che passo giovedì", "Jack, spedisci una mail a mio cugino",
          "Mandagli un'email di scuse", "scrivi una mail a prova@esempio.it: domani non vengo"):
    ver(P.chiede(d), "vuole mandare una mail", d)
for d in ("Come mando una mail con un allegato pesante?", "Ho mandato una mail e non è arrivata", "Mi hanno mandato una mail strana: è una truffa?", "Manda un messaggio su WhatsApp a Verdolini", "Che cos'è la PEC?",
          "Mandami un promemoria domani", "Riassumi questa mail: gentile cliente…", "La mail di ieri diceva che manda tutto il corriere", "Manda avanti il progetto"):
    ver(not P.chiede(d), "non è una mail da mandare", d)
testo = "Questa è una prova: 1.250,5 € più IVA.\nA presto"
d = f'Manda una mail a prova@esempio.it con oggetto "Prova di Jack" e testo "{testo}"'
ver(P.dettata(d) == f"```testo\nA: prova@esempio.it\nOggetto: Prova di Jack\n\n{testo}\n```\n{P.CHIUSA}", "il testo dettato resta identico", P.dettata(d))
ver(not P.dettata("Manda una mail a prova@esempio.it per dire che non vengo") and not P.dettata("Manda a Mario una mail: oggetto «x», testo «y»"), "se manca qualcosa la scrive Jack")


async def mai(*a, **k):
    raise AssertionError("un'AI chiamata per una mail già dettata")


R._chiama_con_riserve = mai
r = asyncio.run(R.chat_completion([], d, username="gina", conv_id_corrente="c1"))
ver(r["reply"] == P.dettata(d) and "mandata" not in r["reply"], "la risposta arriva subito, senza AI", r)
from app import team, team_accanto as A, team_schede as TS, users

users.registra("capo", "capo@esempio.it", "UnaPasswordLunga5", confermata=True)
team.crea("capo", "Edil", "azienda", "idraulici", {"comune": "Lodi"})
TS.aggiungi("capo", "clienti", "clienti", {"nome": "Bar Prova", "email": "bar@esempio.it"})
for d, scrive in (("Scrivi al Bar Prova per email che passo giovedì alle 9", False), ("Manda una mail di sollecito al Bar Prova", False), ("Manda una mail al Bar Prova e segna l'appuntamento di giovedì", True),
                  ("Manda la fattura al Bar Prova per email", True)):
    g = A.guarda(d, "capo")
    ver(g.suo and g.scrive == scrive and "bar@esempio.it" in g.testo, "nel Team una mail non è una riga da scrivere, e l'indirizzo c'è", (d, g.scrive))
md = (pathlib.Path(__file__).resolve().parents[1] / "static" / "markdown.js").read_text(encoding="utf-8")
ver("mailto:" in md and 'tr("Apri nella posta")' in md, "il tasto c'è")
print(conta)
sys.exit(1 if conta["fail"] else 0)
