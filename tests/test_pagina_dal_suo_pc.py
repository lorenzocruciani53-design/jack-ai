"""Una pagina che dal server non si apre si legge dal computer dell'utente, nel browser di Jack (30/12/2026). «Per sapere quanto costa devi aprire il loro sito», e quel browser era li', gia' suo.
Senza domande in piu': solo in Auto (o Ignora), solo se la risposta sta sul web, mai con indirizzi privati o pagine che non ci sono, tre volte per risposta e in una mano libera. Senza AI e senza browser."""
from __future__ import annotations

import asyncio
import json
import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")
import richiesta_intera as I  # noqa: E402
from app import ai_router as R, webpage  # noqa: E402

fatte = giuste = 0


def ver(ok, che, visto=""):
    global fatte, giuste
    fatte += 1
    giuste += bool(ok)
    if not ok:
        print("FAIL", che, "\n     visto:", str(visto)[:1200])


NON_SI_APRE = "non riesco ad aprire questo link: sito non raggiungibile o contenuto non leggibile."
CORSI = "https://nuotoverdolini.test/corsi"
fatti: list = []
muro = False
caduto = False


async def pc_finto(utente, pc, azione, a=None, attesa=0):
    a = dict(a or {})
    fatti.append((azione, a.get("mano"), a.get("url") or ""))
    if azione == "browser_apri":
        if caduto:
            return {"ok": True, "testo": f"Browser di Jack, mano {a.get('mano')}: «nuotoverdolini.test | 525: SSL handshake failed» ({a.get('url')}). Usa questi numeri con pc_browser_clicca (mano {a.get('mano')}):\n1. link: cloudflare.com\n2. link: avanti"}
        if muro:
            return {"ok": True, "testo": f"Browser di Jack, mano {a.get('mano')}: «Un attimo...» ({a.get('url')}). TOCCA ALL'UTENTE: il sito chiede una verifica («non sono un robot»)."}
        return {"ok": True, "testo": f"Browser di Jack, mano {a.get('mano')}: «Nuoto Verdolini» ({a.get('url')}). Usa questi numeri con pc_browser_clicca (mano {a.get('mano')}):\n1. link: Home\n2. link: Contatti"}
    if azione == "browser_leggi":
        return {"ok": True, "testo": f"Mano {a.get('mano')}: «Nuoto Verdolini» ({CORSI})\nCHE COSA C'E' SCRITTO:\nCorso bambini 6-8 anni: 48 € al mese, lunedì e giovedì alle 17:10."}
    return {"ok": True, "testo": "Fatto.", "finestre": []}


def stato(chiesto, modo="auto", **altro):
    return {"messages": [{"role": "user", "content": chiesto}], "user_message": chiesto, "chiesto": chiesto, "username": "prova_pagina", "conv_id": "c9", "prefs": {"siti_consentiti": []}, "modo": modo, "luogo_pc": {"pc": "p", "pc_nome": "PC1", "cartella": "C:\\x", "tipo": "sessione"},
            "nomi_attivi": {"ricerca_web", "leggi_pagina_web", "pc_browser_apri", "pc_browser_leggi"}, "azienda": (False, set()), **altro}


def leggi(chiesto, url=CORSI, perche=NON_SI_APRE, **k):
    """Quello che legge l'AI quando chiede quella pagina, e i gesti fatti sul PC."""
    async def non_si_apre(_url, **_k):
        raise webpage.LetturaLinkError(perche)

    async def fai():
        s = stato(chiesto, **k)
        await R._esegui_chiamata(s, {"id": "z", "function": {"name": "leggi_pagina_web", "arguments": json.dumps({"url": url})}})
        return s, s["messages"][-1]["content"]
    vere = R.collegamento_pc.chiedi, R.webpage.leggi_pagina
    R.collegamento_pc.chiedi, R.webpage.leggi_pagina = pc_finto, non_si_apre
    fatti.clear()
    try:
        return asyncio.run(fai())
    finally:
        R.collegamento_pc.chiedi, R.webpage.leggi_pagina = vere


def aperte():
    return [f for f in fatti if f[0] == "browser_apri"]


CORSO = "trovami un corso di nuoto a Lecce per una bambina di 6 anni e dimmi quanto costa"
s, r = leggi(CORSO)
ver("48 € al mese" in r and aperte() == [("browser_apri", 1, CORSI)] and any(f[0] == "browser_leggi" for f in fatti), "dal server non si apre: la legge dal computer dell'utente", (r, fatti))
ver("mano 1" in r and "pc_browser_elementi" in r and "Non sono riuscito" not in r, "e l'AI sa dov'e' aperta", r)
s, r = leggi(CORSO, browser_dove={"1": "altro.test"})
ver([f[1] for f in aperte()] == [2] and "mano 2" in r, "se la prima mano sta lavorando, prende la seconda", fatti)
s, r = leggi(CORSO, browser_dove={"1": "a.test", "2": "b.test", "3": "c.test", "4": "d.test"})
ver(not fatti and "Non sono riuscito a leggere" in r, "tutte occupate: niente", (r, fatti))
for perche in ("il sito non risponde in tempo.", "la pagina ha risposto con errore 403.", "la pagina ha risposto con errore 503.", "la pagina non contiene testo leggibile: si costruisce con JavaScript, che da qui non si vede.", "la pagina non contiene testo leggibile.", "troppi redirect."):
    s, r = leggi(CORSO, perche=perche)
    ver("48 € al mese" in r, f"anche con «{perche}»", (r[:200], fatti))
for perche in ("la pagina ha risposto con errore 404.", "la pagina ha risposto con errore 410.", "questo link punta a un indirizzo di rete privato/interno: non posso leggerlo.", "posso leggere solo link http/https.", "link non valido.", "la pagina è troppo grande da leggere.", "questo PDF è una scansione (pagine fatte di immagini): da un link non riesco a leggerla.", "non so leggere questo tipo di contenuto (video/mp4)."):
    s, r = leggi(CORSO, perche=perche)
    ver(not fatti and "Non sono riuscito a leggere" in r, f"ma con «{perche[:50]}» no", (r[:200], fatti))
for modo, si in (("auto", True), ("ignora", True), ("accetta", False), ("manuale", False), ("piano", False)):
    s, r = leggi(CORSO, modo=modo)
    ver(bool(aperte()) == si, f"modo {modo}: {'si apre' if si else 'comparirebbe una domanda che nessuno ha chiesto: no'}", (r[:200], fatti))
for che, k in (("ha detto no", {"detto_no": True}), ("l'ha fermato", {"schermo_fermato": True}), ("il PC non c'e'", {"luogo_pc": None}), ("ne ha gia' lette tre cosi'", {"mani_dal_pc": [1, 2, 3]})):
    s, r = leggi(CORSO, **k)
    ver(not fatti and "Non sono riuscito a leggere" in r, f"{che}: no", (r[:200], fatti))
s, r = leggi("leggi la mail di mia cognata Ines Verdolini e dimmi che cosa mi ha scritto", url="https://nuotoverdolini.test/")
ver(not fatti, "una cosa sua, che sul web non c'e': no", (r[:200], fatti))
muro = True
s, r = leggi(CORSO)
ver("QUESTO SITO NON TI FA ENTRARE" in r and "ricerca_web" in r and not any(f[0] == "browser_leggi" for f in fatti), "se anche di li' chiede «non sono un robot» non si insiste: si cerca altrove", (r, fatti))
ver(len(aperte()) <= 2, "e non si riprova all'infinito", fatti)
muro = False
s, r = leggi("quanto costa il corso su nuotoverdolini.test?", modo="accetta")
ver(aperte() == [("browser_apri", 1, CORSI)], "il sito che ha nominato lui si apre come prima, con la solita domanda", (r[:200], fatti))


# ---- un sito che non risponde a nessuno: non si riprova con un altro suo indirizzo, e si dicono le altre pagine gia' trovate (il sito di un Comune, AI vera, 30/12/2026)
def due_volte(altra, fonti=(), muto_anche_di_qui=True, perche="il sito non risponde in tempo."):
    provate = []

    async def non_si_apre(url, **_k):
        provate.append(url)
        raise webpage.LetturaLinkError(perche)

    async def muto(utente, pc, azione, a=None, attesa=0):
        return {"ok": False, "errore": f"«{(a or {}).get('url')}» non si apre: il sito non risponde. Controlla l'indirizzo."} if muto_anche_di_qui else await pc_finto(utente, pc, azione, a, attesa)

    async def fai():
        s, detti = stato(CORSO, fonti=[{"titolo": "x", "url": u} for u in fonti]), []
        for u in (CORSI, altra):
            await R._esegui_chiamata(s, {"id": "z", "function": {"name": "leggi_pagina_web", "arguments": json.dumps({"url": u})}})
            detti.append(s["messages"][-1]["content"])
        return detti
    vere = R.collegamento_pc.chiedi, R.webpage.leggi_pagina
    R.collegamento_pc.chiedi, R.webpage.leggi_pagina = muto, non_si_apre
    try:
        return asyncio.run(fai()), provate
    finally:
        R.collegamento_pc.chiedi, R.webpage.leggi_pagina = vere


ALTRI = (CORSI, "https://altro.test/nuoto", "https://terzo.test/prezzi")
(prima, dopo), provate = due_volte("https://nuotoverdolini.test/prezzi", ALTRI)
ver(provate == [CORSI] and "non risponde, nemmeno con gli altri suoi indirizzi" in dopo, "lo stesso sito, con un altro indirizzo, non si aspetta un'altra volta", (provate, dopo))
ver("https://altro.test/nuoto" in prima and "https://terzo.test/prezzi" in prima and CORSI not in prima.split("La stessa cosa")[-1], "si dicono subito le altre pagine gia' trovate, non la sua", prima)
(prima, dopo), provate = due_volte("https://altro.test/nuoto", ALTRI)
ver(provate == [CORSI, "https://altro.test/nuoto"], "un altro sito si prova", provate)
(prima, dopo), provate = due_volte("https://nuotoverdolini.test/prezzi", ())
ver("La stessa cosa" not in prima, "se non ne aveva trovate altre non se ne parla", prima)
(prima, dopo), provate = due_volte("https://nuotoverdolini.test/prezzi", ALTRI, perche="la pagina ha risposto con errore 404.")
ver(provate == [CORSI, "https://nuotoverdolini.test/prezzi"], "una pagina che non c'e' non vuol dire che il sito e' muto", provate)


# ---- la richiesta intera: la risposta arriva col prezzo, senza che l'utente faccia niente
class Nuoto(I.Sito):
    CASA, TIT, MENU = "https://nuotoverdolini.test", "Nuoto Verdolini", [("Home", "/", ""), ("Contatti", "/contatti", "")]

    def pagine(self):
        return {"/": ("Nuoto Verdolini", self.MENU, ["Benvenuti"]), "/corsi": ("Corsi - Nuoto Verdolini", self.MENU, ["Corso bambini 6-8 anni: 48 € al mese, lunedì e giovedì"])}


async def non_da_qui(_url, **_k):
    raise webpage.LetturaLinkError(NON_SI_APRE)


vera, webpage.leggi_pagina = webpage.leggi_pagina, non_da_qui
try:
    r, volte = I.jack(Nuoto(), CORSO, [("leggi_pagina_web", {"url": CORSI})], "Il corso per bambini di 6-8 anni al Nuoto Verdolini di Lecce costa 48 € al mese, il lunedì e il giovedì.")
finally:
    webpage.leggi_pagina = vera
testo = r["reply"]
ver("48 € al mese" in testo and any(a == "browser_apri" and d == "/corsi" for a, d in I.FATTI), "la richiesta intera: il prezzo c'e'", (testo, I.FATTI))
ver(any("48 € al mese" in v for v in I.visti(volte)), "e l'AI l'ha letto nella pagina", I.visti(volte)[-1:])

# il sito e' caduto per tutti (525, 502, 503): quella non e' una sua pagina, e i suoi link non sono «le altre pagine del sito» (AI vera, 30/12/2026)
caduto = True
_, esito = leggi(CORSO)
ver("Non sono riuscito a leggere il link" in str(esito) and "cloudflare" not in str(esito), "un sito caduto non si legge", esito)
caduto = False
from app import lo_fa_jack  # noqa: E402
for t, si in (("a.it | 522: Connection timed out", 1), ("502 Bad Gateway", 1), ("503 Service Temporarily Unavailable", 1), ("Error 500 (Server Error)!!1", 1), ("Fiat 500: Service e tagliandi", 0), ("Smart TV 55 Web OS 550 euro", 0), ("Nuoto Verdolini - Corsi", 0)):
    ver(lo_fa_jack.caduto(f"Mano 1: «{t}» (https://a.test)") == bool(si), f"{'caduto' if si else 'una pagina vera'}: {t}")

print(f"{giuste}/{fatte}")
sys.exit(giuste != fatte)
