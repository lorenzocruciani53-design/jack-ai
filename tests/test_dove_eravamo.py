"""Fra una richiesta e quella dopo Jack si ricorda dov'era (28/12/2026: scaricato VLC, «vuoi che lo installi?», «sì», e «non l'ho ancora scaricato»). Senza AI."""
from __future__ import annotations

import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")
import time  # noqa: E402
from types import SimpleNamespace  # noqa: E402

from app import dove_eravamo as D  # noqa: E402

fatte = giuste = 0


def ver(ok, che, visto=""):
    global fatte, giuste
    fatte += 1
    giuste += bool(ok)
    if not ok:
        print("FAIL", che, "\n     visto:", str(visto)[:900])


QUI = {"username": "verdolini", "conv_id": "c1", "sul_pc": True, "nomi_attivi": {"pc_apri", "pc_browser_apri"}, "modo": "auto", "pc_id": "pc1"}
PASSI = [("pc_browser_apri(url=https://www.videolan.org)", True, ""), ("pc_browser_clicca(nome=Scarica VLC)", True, ""), ("pc_browser_leggi(mano=1)", True, ""), ("pc_browser_clicca(nome=Altro)", False, "")]
SCARICATO = "Mano 1: «VLC» (https://www.videolan.org/vlc/). E' arrivato un file, scaricato «vlc-3.0.21-win64.exe»: adesso e' in C:\\Users\\Verdolini\\Downloads\\vlc-3.0.21-win64.exe; aprilo solo se lo chiede"


def finita(chiesto="guidami a scaricare VLC", fatti=(("pc_browser_clicca", "{}", SCARICATO),), **altro):
    D._ULTIME.clear()
    D.segna({**QUI, "chiesto": chiesto, "user_message": chiesto, "quaderno": SimpleNamespace(passi=PASSI), "fatti_pc": list(fatti), **altro})


def dopo(x, risposta="VLC è scaricato. Vuoi che lo installi io adesso?", **altro):
    return {**QUI, "chiesto": x, "user_message": x, "detti_prima": [("user", "guidami a scaricare VLC"), ("assistant", risposta)], **altro}


finita()
nota = D.nota(dopo("sì"))
ver("vlc-3.0.21-win64.exe" in nota and "guidami a scaricare VLC" in nota and "Scarica VLC" in nota and "Altro" not in nota and "leggi" not in nota, "«sì»: sa che cosa ha fatto, solo quello riuscito", nota)
passo = D.primo_passo(dopo("sì"))
ver(passo and passo[0] == "pc_apri" and passo[1]["cosa"].endswith("vlc-3.0.21-win64.exe"), "e il programma lo apre l'app", passo)
for x in ("installalo", "aprilo tu", "ok, avvialo"):
    ver((p := D.primo_passo(dopo(x))) and p[0] == "pc_apri", f"«{x}» lo apre", p)
for x, r in (("no", "Vuoi che lo installi io adesso?"), ("aspetta, non aprirlo", "Vuoi che lo installi io adesso?"), ("sì", "VLC è scaricato. Ti serve altro?"), ("e quanto pesa?", "VLC è scaricato."), ("raccontami una storia", "VLC è scaricato.")):
    ver(D.primo_passo(dopo(x, r)) is None, f"«{x}» dopo «{r[-24:]}»: non apre niente", D.primo_passo(dopo(x, r)))
ver(D.primo_passo(dopo("sì", modo="piano")) is None and D.primo_passo(dopo("sì", nomi_attivi=set())) is None, "in Piano, o senza lo strumento: niente")
finita(fatti=[("pc_browser_clicca", "{}", SCARICATO), ("pc_browser_clicca", "{}", SCARICATO.replace("vlc-3.0.21-win64.exe", "altro.exe"))])
ver(D.primo_passo(dopo("sì")) is None, "due programmi: non si tira a indovinare")
finita(fatti=[("pc_browser_clicca", "{}", SCARICATO.replace("vlc-3.0.21-win64.exe", "modulo.pdf"))])
ver(D.primo_passo(dopo("sì")) is None and "modulo.pdf" in D.nota(dopo("sì")), "un PDF non si installa, ma c'e'")
finita()
for x, vale in (("e quello dopo?", True), ("continua", True), ("aprilo", True), ("poi mandalo a Mario", True), ("scrivimi una poesia sul mare e sulla luna", False), ("quanti abitanti ha la Francia?", False), ("vai su verdolini.it e guarda i prezzi", False)):
    ver(bool(D.nota(dopo(x, "Fatto."))) == vale, f"«{x}»: {'continua' if vale else 'altro'}", D.nota(dopo(x, "Fatto."))[:200])
ver(D.nota({**dopo("sì"), "conv_id": "c2"}) == "" and D.nota({**dopo("sì"), "username": "altri"}) == "", "un'altra chat, o un altro utente: niente")
ver(D.nota({**dopo("sì"), "luogo_pc": {"pc": "pc2"}}) == "", "un altro computer: niente")
D._ULTIME[("verdolini", "c1")]["quando"] = time.time() - D.DURA - 5
ver(D.nota(dopo("sì")) == "", "dopo qualche ora non vale piu'")
D._ULTIME.clear()
D.segna({**QUI, "chiesto": "x", "user_message": "x", "quaderno": None, "fatti_pc": []})
D.segna({**QUI, "chiesto": "x", "user_message": "x", "quaderno": SimpleNamespace(passi=[]), "fatti_pc": []})
ver(not D._ULTIME, "se non ha fatto niente non si segna niente", D._ULTIME)
for i in range(D.MASSIMO_CHAT + 5):
    D._ULTIME[("v", str(i))] = {}
finita(conv_id="ultima")
ver(len(D._ULTIME) <= D.MASSIMO_CHAT, "non cresce senza fine", len(D._ULTIME))

# ---- «ho cercato…», scritto sotto a quello che aveva cercato davvero
finita("trovami un cinema vicino", [("pc_browser_leggi", "{}", "Mano 1: «Cinema» (https://www.verdolini.it/)")])
prima = dopo("e quindi?", "Ho trovato il cinema Verdolini: Dune alle 20:30, 8 euro.")
ver(D.gia_detto(prima, "Ho cercato un cinema vicino: il Verdolini, alle 20:30."), "l'aveva cercato davvero")
ver(not D.gia_detto(prima, "Ho cercato: Dune alle 22:45."), "con un numero nuovo no")
ver(not D.gia_detto({**prima, "chiesto": "ricontrolla", "user_message": "ricontrolla"}, "Ho cercato un cinema vicino."), "se gli chiede di riguardare deve farlo")
ver(not D.gia_detto(prima, None), "senza un testo niente")

# ---- risponde a quello che Jack gli ha chiesto: il lavoro continua nel browser, da dov'era
MODULO = [("pc_browser_clicca", "{}", "Browser di Jack, mano 1: «Cambio di residenza» (https://servizi.comune.verdolini.it/residenza)")]
finita("guidami a fare il cambio di residenza", MODULO)
CHIEDE = "Per compilarlo mi servono nome e indirizzo nuovo. Scrivimeli."
for x, vale in (("non ho lo SPID qui", True), ("Mario Verdolini, via dei Lampioni 4", True), ("la mattina, due adulti interi", True), ("vai su verdolini.it e guarda i prezzi", False), ("grazie", False), ("scrivimi una poesia sul mare", False), ("che tempo fa domani?", False), ("quanto costa?", False)):
    ver(D.nel_browser(dopo(x, CHIEDE)) is vale and bool(D.nota(dopo(x, CHIEDE))) is vale, f"«{x}»: {'continua li' if vale else 'e altro'}", (D.nel_browser(dopo(x, CHIEDE)), D.nota(dopo(x, CHIEDE))[:200]))
ver(not D.nel_browser(dopo("non ho lo SPID qui", "Fatto: la richiesta è partita.")), "se Jack non aveva chiesto niente, no")
finita(fatti=[("pc_browser_clicca", "{}", "scaricato «modulo.pdf»: e' nella cartella Download")])
ver(not D.nel_browser(dopo("non ho lo SPID qui", CHIEDE)), "senza una pagina dov'era, no")

print(f"{giuste}/{fatte}")
sys.exit(giuste != fatte)
