"""Il credito in euro (app/credito.py): si vede il prezzo prima, i soldi restano da parte finche' il lavoro non piace, tornano se
non riesce, se lo si ferma o se non piace (tre volte al mese); chi ha un piano ha i lavori compresi; finche' non si vende e' tutto
gratis; e chi amministra puo' provarlo con soldi finti."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", AMMINISTRATORI="capo")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import threading
from datetime import datetime, timedelta, timezone

from app import config, crediti, credito, pagamenti, piani, preferenze, provider_claude, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

for nome in ("gina", "paolo", "capo", "folla", "vera"):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
finita = {"piano": "plus", "fino": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()}
for nome in ("gina", "folla", "vera"):
    preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_prova", dict(finita)))
ADESSO = [datetime(2030, 3, 13, 9, 0, tzinfo=piani._fuso()).timestamp()]
crediti._ora = lambda: ADESSO[0]

# --- Oggi: niente pagamenti e niente cervello a pagamento. Tutto gratis, nessun prezzo da pagare.
o = credito.offerta("gina", "sito")
chk("finche' non si vende: gratis, ma il prezzo si conosce", o["come"] == "gratis" and o["prezzo"] == 300, o)
chk("niente pastiglia in alto", credito.breve("gina")["saldo"] == 0 and not credito.breve("gina")["mostra"], credito.breve("gina"))
chk("i pacchetti: cosa si paga e cosa si riceve", credito.breve("gina")["pacchetti"] == [{"paga": 500, "da": 500}, {"paga": 1000, "da": 1125}, {"paga": 2500, "da": 3000}])
chk("senza nome non si rompe", credito.breve("") == {"saldo": 0, "mostra": False})
s = credito.stato("gina")
chk("la pagina Credito dice che non si vende ancora", s["vende"] is False and s["ricariche"] is False and s["saldo"] == 0 and s["listino"]["app"] == 600, s)
chk("i pacchetti in euro: 5, 10 e un po' di piu', 25 e un po' di piu'", [(p["paga"], p["da"]) for p in s["pacchetti"]] == [(500, 500), (1000, 1125), (2500, 3000)], s["pacchetti"])

# --- Si vende: pagamenti accesi e cervello a pagamento.
pagamenti.attivi = lambda: True
config.ANTHROPIC_API_KEY = "finta"
chk("con tutte e due le cose si vende", credito.si_vende() is True)
config.ANTHROPIC_API_KEY = ""
chk("senza il cervello a pagamento no", credito.si_vende() is False)
config.ANTHROPIC_API_KEY = "finta"
o = credito.offerta("gina", "sito")
chk("Gratis: si paga, e si sa quanto manca", o == {"come": "paga", "prezzo": 300, "saldo": 0, "percento": 0, "no": 3}, o)

# --- Da parte, pagato, reso.
r = credito.metti_da_parte("gina", "a1", "sito", "Trattoria Verdolini")
chk("senza credito non si comincia, e si dice quanto manca", r == {"ok": False, "saldo": 0, "manca": 300}, r)
crediti.aggiungi_extra("gina", 580 * 4 + 3)  # 5,80 € e qualche unita' avanzata dai crediti di prima
r = credito.metti_da_parte("gina", "a1", "sito", "Trattoria Verdolini")
chk("3 € da parte", r == {"ok": True, "saldo": 280, "manca": 0} and credito.stato("gina")["da_parte"] == 300, r)
chk("lo stesso lavoro non si mette da parte due volte", credito.metti_da_parte("gina", "a1", "sito", "Trattoria Verdolini")["saldo"] == 280)
r = credito.metti_da_parte("gina", "a2", "sito", "Altro")
chk("2,80 € non bastano per un altro sito: manca 0,20 €", r == {"ok": False, "saldo": 280, "manca": 20}, r)
chk("lo tiene: pagato 3 €", credito.paga("gina", "a1") == 300)
chk("una volta sola", credito.paga("gina", "a1") == 0 and credito.stato("gina")["saldo"] == 280)
s = credito.stato("gina")
chk("si vede dove l'ha speso e nei lavori", s["spesi"] == [["Siti e app", 300]] and s["lavori"][0]["nome"] == "Trattoria Verdolini" and s["lavori"][0]["c"] == 300 and s["lavori"][0]["nota"] == "", s)
chk("l'orbita parte dall'ultima ricarica", s["usato"] == round(100 * (1 - 280 / 580)), s["usato"])
credito.metti_da_parte("gina", "b1", "pagina", "Volantino")
chk("non riuscito: tornano tutti", credito.rendi("gina", "b1", "errore") == 80 and credito.stato("gina")["saldo"] == 280)
chk("e si vede perche'", credito.stato("gina")["lavori"][0]["nota"] == "Non riuscito: non pagato" and credito.stato("gina")["lavori"][0]["c"] == 0)
chk("renderli due volte non regala niente", credito.rendi("gina", "b1", "errore") == 0 and credito.stato("gina")["saldo"] == 280)
chk("una modifica: subito", credito.spendi("gina", "m1", "modifica", "Trattoria Verdolini")["saldo"] == 220)
chk("la modifica non riesce: torna", credito.riprendi("gina", "m1", "errore") == 60 and credito.riprendi("gina", "m1", "errore") == 0 and credito.stato("gina")["saldo"] == 280
    and credito.stato("gina")["spesi"] == [["Siti e app", 300]], credito.stato("gina"))

# --- Tre «no» al mese, tra lavori non piaciuti e risposte che non sono servite.
crediti.aggiungi_extra("gina", 2000 * 4)
for i in range(2):
    credito.metti_da_parte("gina", f"n{i}", "pagina", "Invito"); credito.rendi("gina", f"n{i}", "no")
credito.spendi("gina", "d1", "domanda", "Quale mutuo")
chk("«non mi e' servita»: i 20 centesimi tornano", credito.riprendi("gina", "d1") == 20)
o = credito.offerta("gina", "sito")
chk("finiti i tre no del mese", o["no"] == 0, o)
credito.spendi("gina", "d2", "domanda", "Quale auto")
chk("il quarto no", credito.riprendi("gina", "d2") == 0)
prima = credito.stato("gina")["saldo"]
credito.metti_da_parte("gina", "e1", "sito", "Bar"); credito.rendi("gina", "e1", "errore")
chk("ma se non riesce non si paga mai", credito.stato("gina")["saldo"] == prima)
ADESSO[0] += 31 * 86400
chk("il mese dopo sono di nuovo tre", credito.offerta("gina", "sito")["no"] == 3)

# --- Un lavoro che nessuno tiene: dopo una settimana i soldi tornano.
credito.metti_da_parte("gina", "t1", "app", "Il gioco"); prima = credito.stato("gina")["saldo"]
chk("dopo sei giorni ancora no", (ADESSO.__setitem__(0, ADESSO[0] + 6 * 86400), credito.scaduti("gina"))[1] == [])
ADESSO[0] += 2 * 86400
chk("dopo una settimana si'", credito.scaduti("gina") == ["t1"] and credito.stato("gina")["saldo"] == prima + 600 and credito.stato("gina")["lavori"][0]["nota"] == "Non l'hai tenuto: non pagato")

# --- Chi ha un piano: compreso, finche' ha uso della settimana.
preferenze.aggiorna_interni("paolo", lambda d: d.__setitem__("_abbonamento", {"piano": "plus", "stato": "active", "fine": (datetime.now(timezone.utc) + timedelta(days=3650)).isoformat()}))
o = credito.offerta("paolo", "sito")
chk("Plus: compreso, circa il 12% della settimana", o["come"] == "piano" and o["percento"] == round(100 * 220 / crediti.CREDITI["plus"]["settimana"]), o)
o = credito.offerta("paolo", "app")
chk("Plus: un'app non ci sta nella batteria delle ore, si paga", o["come"] == "paga" and o["prezzo"] == 600, o)
preferenze.aggiorna_interni("paolo", lambda d: d.__setitem__("_crediti", {**crediti._stato(d, "plus"), "settimana_usati": crediti.CREDITI["plus"]["settimana"]}))
chk("Plus finito: si paga come tutti", credito.offerta("paolo", "sito")["come"] == "paga")
preferenze.aggiorna_interni("paolo", lambda d: d.__setitem__("_crediti", {**crediti._stato(d, "plus"), "settimana_usati": 900, "batteria_usata": 250.0}))
chk("non gli piace: l'uso torna", credito.no_dal_piano("paolo", 220) and preferenze.interni("paolo")["_crediti"]["settimana_usati"] == 680, crediti.stato("paolo"))
credito.segna("paolo", "p1", "sito", "Bar Verdolini", "piano")
chk("nei lavori: compreso nel piano", credito.stato("paolo")["lavori"][0]["nota"] == "Compreso nel tuo piano")

# --- Chi amministra: compreso; e la prova coi soldi finti, che non tocca quelli veri.
chk("amministratore: compreso", credito.offerta("capo", "sito")["come"] == "piano" and credito.breve("capo")["mostra"] is False)
chk("gli altri non possono accendere la prova", credito.imposta_prova("gina", True) is False)
crediti.aggiungi_extra("capo", 4000)
chk("si accende", credito.imposta_prova("capo", True) and {k: credito.breve("capo")[k] for k in ("saldo", "mostra", "prova")} == {"saldo": 1450, "mostra": True, "prova": True}, credito.breve("capo"))
chk("in prova si paga", credito.offerta("capo", "sito")["come"] == "paga")
credito.metti_da_parte("capo", "z1", "app", "Il gioco"); credito.paga("capo", "z1")
chk("coi soldi finti", credito.stato("capo")["saldo"] == 850 and preferenze.interni("capo")["_crediti"]["extra"] == 4000)
chk("ricarica finta", credito.ricarica_finta("capo", 1) and credito.stato("capo")["saldo"] == 850 + 1125 and credito.stato("capo")["usato"] == 0)
chk("ricarica finta: solo in prova, solo pacchetti veri", credito.ricarica_finta("gina", 0) is False and credito.ricarica_finta("capo", 9) is False and credito.ricarica_finta("capo", True) is False)
credito.imposta_prova("capo", False)
s = credito.stato("capo")
chk("spenta: tutto com'era", s["prova"] is False and s["saldo"] == 1000 and s["lavori"] == [] and s["spesi"] == [], s)

# --- Il massimo del mese.
chk("massimo: solo le cifre proposte", credito.imposta_massimo("gina", 20) and not credito.imposta_massimo("gina", 7) and not credito.imposta_massimo("gina", True) and credito.stato("gina")["massimo"] == 20)
chk("si puo' togliere", credito.imposta_massimo("gina", 0) and credito.stato("gina")["massimo"] == 0)
preferenze.aggiorna_interni("gina", lambda d: d["_ricarica"].update(attiva=True))
credito.imposta_massimo("gina", 0)
chk("con la ricarica automatica un massimo c'e' sempre", credito.stato("gina")["massimo"] == 30, credito.stato("gina")["massimo"])

# --- Dieci dispositivi insieme: non si spende piu' di quel che c'e'.
crediti.aggiungi_extra("folla", 100 * 4)
riusciti = []
def prova(i):
    if credito.metti_da_parte("folla", f"f{i}", "domanda", "x")["ok"]:
        riusciti.append(i)
fili = [threading.Thread(target=prova, args=(i,)) for i in range(12)]
[f.start() for f in fili]; [f.join() for f in fili]
chk("1 € basta per cinque domande, non per dodici", len(riusciti) == 5 and credito.stato("folla")["saldo"] == 0, len(riusciti))
pagati = []
fili = [threading.Thread(target=lambda: pagati.append(credito.paga("folla", f"f{riusciti[0]}"))) for _ in range(6)]
[f.start() for f in fili]; [f.join() for f in fili]
chk("«Lo tengo» premuto sei volte: si paga una volta", sorted(pagati) == [0, 0, 0, 0, 0, 20], pagati)

# --- Quello che non si paga ha un fondo: fermare e ripartire non puo' costare all'infinito.
crediti.aggiungi_extra("vera", 5000 * 4)
chk("tre app rifiutate di costo normale ci stanno sempre", 3 * credito.STIMA["app"] / 1000 < credito.NON_PAGATI_AL_MESE)
partiti = 0
for i in range(30):
    if not credito.metti_da_parte("vera", f"v{i}", "sito", "x")["ok"]:
        break
    partiti += 1
    credito.consumato("vera", f"v{i}", 0.5); credito.rendi("vera", f"v{i}", "fermo")
r = credito.metti_da_parte("vera", "vv", "sito", "x")
chk("«Ferma» e daccapo: dopo 3 $ aspetta, senza chiedere una ricarica", partiti == 6 and r.get("error") and r["manca"] == 0, (partiti, r))
ADESSO[0] += 31 * 86400
chk("il mese dopo si riparte", credito.metti_da_parte("vera", "w1", "app", "x")["ok"])
credito.consumato("vera", "w1", 3.4)
chk("uno finito e mai tenuto conta", credito.metti_da_parte("vera", "w2", "sito", "x").get("error"))
credito.paga("vera", "w1", 3.4)
chk("appena lo tiene non conta piu'", credito.metti_da_parte("vera", "w2", "sito", "x")["ok"])
for i in range(4):
    credito.metti_da_parte("vera", f"y{i}", "app", "x")
chk("tanti insieme: quelli in corso contano con la stima", credito.metti_da_parte("vera", "y9", "app", "x").get("error"))

chk("le note sono frasi intere e corte", all(n and len(n) < 40 for n in credito.NOTE.values()))
print("\nTUTTO OK" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
