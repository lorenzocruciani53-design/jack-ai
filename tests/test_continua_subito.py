"""Finito il limite, chi ha un piano puo' non aspettare: «Continua subito» (altro uso, che non scade) e «Finiscilo adesso» (un lavoro
lungo fermo a meta'), col credito e al prezzo scritto. Si paga una volta sola, mai da soli, e se Jack non riesce i soldi tornano.
Niente servizi veri: le AI e i pagamenti sono finti."""
import asyncio, os, pathlib, sys, tempfile
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="",
                  MISTRAL_API_KEY="", CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="",
                  VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", AMMINISTRATORI="capo", PIANI_ASSEGNATI="dono:plus")
import time
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from app import abbonati, ai_router, config, credito, crediti, lavori, main, pagamenti, piani, preferenze, promemoria, provider_claude, push, rotte_chat, storage, users
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


FINE = (datetime.now(timezone.utc) + timedelta(days=20)).isoformat()
finita = {"piano": "plus", "fino": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()}
for nome, piano in (("pia", "plus"), ("pro", "pro"), ("max", "max"), ("nino", ""), ("dono", ""), ("capo", ""), ("lea", "plus")):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)

    def metti(d, piano=piano):
        d["_prova"] = dict(finita)
        if piano:
            d["_abbonamento"] = {"piano": piano, "stato": "active", "fine": FINE, "id": "sub_" + piano, "creato": 1}
    preferenze.aggiorna_interni(nome, metti)
push.manda = lambda *a, **k: 1


def stato(nome):
    return crediti._stato(preferenze.interni(nome), crediti._piano(nome))


def finisci(nome, settimana=False):
    piano = crediti._piano(nome)
    regola = crediti.CREDITI[piano]

    def fai(d):
        s = crediti._stato(d, piano)
        if piano == "gratis":
            s.update(giorno_usati=regola["giorno"])
        elif settimana or regola.get("ore") == 0:
            s.update(settimana_usati=regola["settimana"])
        else:
            s.update(batteria_usata=float(regola["batteria"]), batteria_fine=time.time() + 3600)
        d["_crediti"] = s
    preferenze.aggiorna_interni(nome, fai)


def entra(nome):
    c = TestClient(main.app)
    assert c.post("/login", data={"username": nome, "password": "password-123"}).status_code == 200
    return c


# ------------------------------------------------------------------ 1. finche' non si vende non si vede niente
ver([crediti._piano(n) for n in ("pia", "pro", "max", "nino", "dono")] == ["plus", "pro", "max", "gratis", "plus"], "i piani della prova")
finisci("pia")
ver(credito.per_continuare("pia") is None and not credito.continua("pia")["ok"], "finche' non si vende: nessun pulsante, e niente da comprare")
pagamenti.attivi = lambda: True
config.ANTHROPIC_API_KEY = "finta"
assert credito.si_vende()

# ------------------------------------------------------------------ 2. «Continua subito»
ver(credito.per_continuare("pia") == {"prezzo": 100, "lavori": []}, "Plus: 1 €", credito.per_continuare("pia"))
for nome, prezzo in (("pro", 300), ("max", 600)):
    ver(credito.per_continuare(nome) is None, f"{nome}: se il limite non e' finito non si propone")
    finisci(nome)
    ver(credito.per_continuare(nome)["prezzo"] == prezzo, f"{nome}: {prezzo // 100} €")
for nome in ("nino", "dono"):
    finisci(nome)
    ver(credito.per_continuare(nome) is None and not credito.continua(nome)["ok"], f"{nome}: Gratis e piani regalati no")
for piano, (prezzo, quanto) in credito.CONTINUA.items():
    netto = (25 / 1.22 - 25 * .015 - .25) / 30 * prezzo / 100   # con la ricarica piu' conveniente, tolte IVA e commissioni
    ver(netto > quanto / 1000 / 1.17 * 1.15, f"{piano}: usandolo tutto non ci si rimette", netto, quanto)
pia = entra("pia")
r = pia.post("/api/credito/continua", json={})
ver(r.status_code == 409 and r.json()["manca"] == 100, "senza credito si dice quanto manca", r.text)
crediti.aggiungi_extra("pia", 500 * 4)
ver(pia.get("/api/uso").json()["crediti"]["continua"] == {"prezzo": 100, "lavori": []}, "la pagina lo sa insieme al limite finito")
prima = abbonati.costo_massimo_del_mese()
r = pia.post("/api/credito/continua", json={})
ver(r.json() == {"ok": True, "saldo": 400, "manca": 0} and stato("pia")["in_piu"] == 360, "1 € pagato, e l'uso in piu' c'e'", r.text)
r = pia.post("/api/credito/continua", json={})
ver(r.json()["ok"] and credito.stato("pia")["saldo"] == 400, "due tocchi pagano una volta sola", r.text)
ver(abs(abbonati.costo_massimo_del_mese() - prima - 0.36) < 0.011, "il tetto di spesa cresce di quello che ha comprato", prima, abbonati.costo_massimo_del_mese())
u = pia.get("/api/uso").json()["crediti"]
ver(u["fermo"] is None and "continua" not in u and u["in_piu"] == 100, "non e' piu' fermo", u)
ver(credito.stato("pia")["spesi"] == [["Uso in più", 100]] and credito.stato("pia")["lavori"][0]["nome"] == "Continua subito", "si vede dove l'ha speso")
s0 = stato("pia")
crediti.prenota_messaggio("pia")
s = stato("pia")
ver(s["in_piu"] == 359 and s["batteria_usata"] == s0["batteria_usata"] and s["settimana_usati"] == s0["settimana_usati"], "un messaggio usa l'uso in piu', non le ore ne' la settimana dopo", s)
crediti.restituisci_messaggio("pia")
ver(stato("pia")["in_piu"] == 360, "se Jack non risponde torna")


def modifica(nome, **cosa):
    def fai(d):
        s = crediti._stato(d, crediti._piano(nome))
        s.update(cosa)
        d["_crediti"] = s
    preferenze.aggiorna_interni(nome, fai)


modifica("pia", batteria_usata=350.0, in_piu=100)
s = stato("pia")
crediti._togli(s, "plus", 30)
ver(s["batteria_usata"] == 360 and s["in_piu"] == 80, "prima quello che resta del piano, poi quello comprato", s)
crediti._togli(s, "plus", 100)
ver(s["in_piu"] == 0 and s["batteria_usata"] == 380 and crediti._fermo(s, "plus"), "finito anche quello ci si ferma, e l'avanzo si conta dopo", s)
modifica("pia", batteria_usata=0.0, batteria_fine=0, settimana="2000-01-03", in_piu=77)
ver(stato("pia")["in_piu"] == 77 and stato("pia")["settimana_usati"] == 0, "la settimana riparte, e l'uso in piu' resta")
modifica("pia", in_piu=0)

# ------------------------------------------------------------------ 3. un sito chiesto a limite finito, senza credito
finisci("nino")
nino = entra("nino")
r = nino.post("/api/chat", data={"message": "Fammi il sito della trattoria Verdolini", "aspetta": "limite"})
ver(r.status_code == 429 and r.json()["lavoro"] == {"prezzo": 300, "manca": 300}, "la scheda sa quanto costa e quanto manca", r.text)
ver(storage.elenca_conversazioni("nino") == [], "e non resta una chat vuota")
r = nino.post("/api/chat", data={"message": "Fammi il sito della trattoria Verdolini", "aspetta": "comunque"})
ver(r.status_code == 200 and r.json()["in_attesa"]["perche"] == "limite", "chi preferisce aspettare aspetta", r.text)
r = nino.post("/api/chat", data={"message": "Che ore sono?"})
ver(r.status_code == 429 and "lavoro" not in r.json(), "per il resto niente prezzi", r.text)

# ------------------------------------------------------------------ 4. «Finiscilo adesso»
PIANO = '{"titolo": "Relazione sui fornitori", "parti": [' + ", ".join(f'{{"titolo": "{t}", "compito": "fai {t}"}}' for t in ("Prezzi", "Tempi", "Recensioni")) + "]}"
fatte, visti, SCENA = [], [], {"ferma": True, "guasto": False}


async def testo_finto(messaggi):
    testo = messaggi[-1]["content"]
    return PIANO if messaggi[0]["role"] == "system" else "OK" if testo.startswith("Ricontrolla") else "La relazione completa."


async def parte_finta(storia, messaggio, username="", **k):
    await crediti.inizia(username)
    nome = next(t for t in ("Prezzi", "Tempi", "Recensioni") if f"fai {t}" in messaggio)
    if SCENA["guasto"]:
        raise RuntimeError("servizi occupati")
    if SCENA["ferma"] and nome != "Prezzi":
        await asyncio.sleep(0.3)
        await asyncio.to_thread(finisci, username)
        crediti._UTENTE.get()["fermo"], crediti._UTENTE.get()["claude"] = ("ore", time.time() + 3600), False
        ai_router._EVENTI.get()("stato", "Cerco")
        await asyncio.sleep(5)
    visti.append(crediti._UTENTE.get())
    await crediti.addebita_dollari(0.05)
    fatte.append(nome)
    return {"reply": f"Risultato {nome}"}

lavori._testo, ai_router.chat_completion = testo_finto, parte_finta


def righe(nome):
    return [p for p in promemoria.elenca(nome, anche_di_jack=True) if promemoria.di_jack(p)]


async def fine(lid):
    task = lavori._TASK.get(lid)
    if task:
        await asyncio.wait([task])


async def in_pausa(nome):
    """Un lavoro vero che si ferma a meta': una parte pronta su tre. Ritorna (chat, lavoro in pausa)."""
    SCENA.update(ferma=True, guasto=False)
    modifica(nome, batteria_usata=0.0, batteria_fine=0, settimana_usati=0)
    conv = storage.crea_conversazione(nome, None)["id"]
    lav = lavori.avvia(nome, "Confronta i fornitori", conv)
    await fine(lav["id"])
    finisci(nome)
    SCENA["ferma"] = False
    return conv, lav["id"]


async def lavoro_lungo():
    conv, lid = await in_pausa("pia")
    finire = credito.per_continuare("pia")["lavori"]
    ver(finire == [{"id": lid, "conv": conv, "titolo": "Relazione sui fornitori", "parti": 3, "mancano": ["Tempi", "Recensioni"], "prezzo": 150}], "si vede cosa manca e quanto costa: 1,50 €", finire)
    ver("finire adesso" in storage.tutti_messaggi(conv)[-1]["content"], "e in chat c'e' scritto che si puo' finire subito")
    ver(lavori.da_finire("lea") == [] and not (await lavori.finisci_adesso("lea", lid))["ok"], "il lavoro di un altro non si vede e non si tocca")
    saldo, uso = credito.stato("pia")["saldo"], stato("pia")
    fatte.clear(), visti.clear()
    due = await asyncio.gather(lavori.finisci_adesso("pia", lid), lavori.finisci_adesso("pia", lid))
    ver(all(d["ok"] for d in due) and credito.stato("pia")["da_parte"] == 150 and credito.stato("pia")["saldo"] == saldo - 150, "due tocchi: 1,50 € da parte una volta sola", due, credito.stato("pia"))
    nuovo = next(v for v in lavori.elenco("pia") if v["stato"] == "in_corso")["id"]
    await fine(nuovo)
    s = credito.stato("pia")
    ver(sorted(fatte) == ["Recensioni", "Tempi"], "si fanno solo le parti che mancavano", fatte)
    ver(s["da_parte"] == 0 and s["saldo"] == saldo - 150 and ["Lavori lunghi", 150] in s["spesi"], "finito: pagato", s)
    ver(storage.tutti_messaggi(conv)[-1]["content"].startswith("✅ **Lavoro finito"), "e il risultato e' in chat", storage.tutti_messaggi(conv)[-1])
    ver(stato("pia")["settimana_usati"] == uso["settimana_usati"] and all(v["prezzo"] and abs(v["tetto"] - 0.9) < 1e-9 for v in visti), "non tocca l'uso del piano, e a Jack costa al massimo quanto previsto", visti)
    ver(not righe("pia") and lavori.da_finire("pia") == [] and lid not in (preferenze.interni(lavori.APERTI).get("_voci") or {}), "all'ora segnata non riparte una seconda volta", righe("pia"))

    # Non ci riesce: i soldi tornano
    conv, lid = await in_pausa("pia")
    SCENA["guasto"] = True
    saldo = credito.stato("pia")["saldo"]
    ver((await lavori.finisci_adesso("pia", lid))["ok"], "riparte")
    await fine(next(v for v in lavori.elenco("pia") if v["stato"] == "in_corso")["id"])
    s = credito.stato("pia")
    testo = storage.tutti_messaggi(conv)[-1]["content"]
    ver(s["saldo"] == saldo and s["da_parte"] == 0 and "Risultato Prezzi" not in testo, "non riuscito: i soldi tornano, e si dice", s, testo)
    ver("tornati nel tuo credito" in testo, "con le parole giuste", testo)

    # Lo ferma: i soldi tornano
    conv, lid = await in_pausa("pia")
    await lavori.finisci_adesso("pia", lid)
    nuovo = next(v for v in lavori.elenco("pia") if v["stato"] == "in_corso")["id"]
    lavori.ferma("pia", nuovo)
    await fine(nuovo)
    await asyncio.sleep(0.1)
    ver(credito.stato("pia")["saldo"] == saldo and credito.stato("pia")["da_parte"] == 0, "fermato: i soldi tornano", credito.stato("pia"))

    # Il server si riavvia mentre lo finisce: riparte gia' pagato, non si paga due volte
    conv, lid = await in_pausa("pia")
    await lavori.finisci_adesso("pia", lid)
    nuovo = next(v for v in lavori.elenco("pia") if v["stato"] == "in_corso")["id"]
    await asyncio.to_thread(lavori._segna_aperto, {**lavori._LAVORI[nuovo], "ripresa_di": lid})
    lavori.riprogramma_in_corso()
    lavori._TASK[nuovo].cancel()
    await fine(nuovo)
    voce = preferenze.interni(lavori.APERTI)["_voci"].get(nuovo) or {}
    ver((voce.get("pagato") or {}).get("c") == 150 and credito.stato("pia")["da_parte"] == 150, "riavvio: resta scritto che e' pagato", voce)
    p = righe("pia")[-1]
    await lavori.riprendi("pia", *lavori.da_riprendere(promemoria.da_eseguire(p)))
    ultimo = next(v for v in lavori.elenco("pia") if v["stato"] == "in_corso")["id"]
    await fine(ultimo)
    ver(credito.stato("pia")["saldo"] == saldo - 150 and credito.stato("pia")["da_parte"] == 0, "riparte da solo e si paga una volta", credito.stato("pia"))
    promemoria.elimina("pia", p["id"])

    # Senza credito
    conv, lid = await in_pausa("lea")
    r = await lavori.finisci_adesso("lea", lid)
    ver(r["manca"] == 150 and lavori.da_finire("lea"), "senza credito: quanto manca, e il lavoro resta in pausa", r)
    modifica("lea", batteria_usata=0.0, batteria_fine=0)
    ver("ripartito" in (await lavori.finisci_adesso("lea", lid)).get("error", ""), "se il limite e' gia' ripartito non si paga")

asyncio.run(lavoro_lungo())
ver(lavori._prezzo({"parti": []}) == 60 and lavori._prezzo({"parti": [{"titolo": "a", "risultato": ""}]}) == 60, "un lavoro tutto intero: 0,60 €")

# ------------------------------------------------------------------ 5. chi amministra lo prova con soldi finti
capo = entra("capo")
ver(capo.post("/api/credito/limite-finto", json={"acceso": True}).status_code == 400 and not crediti.fermo("capo"), "senza «Vedi Jack come un cliente» non si puo'")
capo.post("/api/credito/prova", json={"accesa": True})
ver(capo.post("/api/credito/limite-finto", json={"acceso": True}).json()["limite_finto"] is True, "il limite e' come finito")
u = capo.get("/api/uso").json()["crediti"]
ver(u["fermo"]["quale"] == "ore" and u["continua"]["prezzo"] == 100, "e la scheda e' quella di un cliente", u)
ver(capo.post("/api/chat", data={"message": "Che ore sono?"}).status_code == 429, "Jack si ferma davvero")
saldo = credito.stato("capo")["saldo"]
r = capo.post("/api/credito/continua", json={})
ver(r.json()["saldo"] == saldo - 100 and not crediti.fermo("capo") and preferenze.interni("capo").get("_crediti", {}).get("extra", 0) == 0, "paga coi soldi finti e riparte", r.text)
capo.post("/api/credito/limite-finto", json={"acceso": True})
capo.post("/api/credito/prova", json={"accesa": False})
ver(not crediti.fermo("capo"), "spenta la prova torna tutto com'era")
ver(entra("lea").post("/api/credito/limite-finto", json={"acceso": True}).status_code == 400, "un cliente non lo puo' accendere")

# ------------------------------------------------------------------ 6. il ritorno da Stripe
mandato = {}


async def pagina_finta(username, dati):
    mandato.update(dati)
    return "https://stripe.example/x"

pagamenti._pagina, pagamenti._controlla_vendita, pagamenti._controlla_attivi = pagina_finta, lambda *a: None, lambda *a: None
for cosa in ("continua", "scrivi", "finisci-0123abcd"):
    asyncio.run(pagamenti.crea_pagamento("lea", {"pacchetto": 0, "consenso": True, "lavoro": cosa, "conv": "ab&x=1"}))
    ver(mandato["success_url"].endswith(f"&lavoro={cosa}") and "c=ab%26x%3D1&crediti=ok" in mandato["success_url"], f"si torna nella chat e si riprende: {cosa}", mandato)
asyncio.run(pagamenti.crea_pagamento("lea", {"pacchetto": 0, "consenso": True, "lavoro": "continua&x=1"}))
ver("lavoro" not in mandato["success_url"], "un nome strano non finisce nell'indirizzo")

# ------------------------------------------------------------------ 7. chi ha Jack dal Team: paga col credito suo, e la scorta del Team non si tocca
from app import team, team_pagamenti as TP
for nome in ("tina", "teo"):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)
    preferenze.aggiorna_interni(nome, lambda d: d.update(_prova=dict(finita)))
tid = team.crea("tina", "Verdolini", "azienda", "bar")["id"]
team.cambia(tid, lambda t: t["membri"].update(teo={**t["membri"]["tina"], "ruolo": "dipendente"}))
preferenze.aggiorna_interni("teo", lambda d: d.update(_team=tid))


def monte():
    return TP._leggi_monte(tid)["usati"]


finisci("teo")
ver(crediti._piano("teo") == "plus_team" and credito.per_continuare("teo") is None, "Team in prova: non si compra", credito.per_continuare("teo"))
team.cambia(tid, lambda t: t.update(abbonamento={"id": "sub_t", "chi": "tina", "stato": "active", "persone": 5, "periodo": "mese", "fine": FINE, "piano": "plus"}, prova_fino="2000-01-01T00:00:00+00:00"))
ver(credito.per_continuare("teo") == {"prezzo": 100, "lavori": [], "dal_team": True}, "Team pagato: 1 €, e la scheda dice che lo paga lui", credito.per_continuare("teo"))
ver([(crediti._chi(n) or {}).get("paga_team") for n in ("tina", "teo")] == [True, False], "si sa chi paga il Team")
crediti.aggiungi_extra("teo", 100 * 4)
ver(credito.continua("teo")["ok"] and stato("teo")["in_piu"] == 360 and credito.stato("teo")["saldo"] == 0, "comprato col credito suo")


async def risposta(nome, dollari):
    await crediti.inizia(nome)
    chi = crediti._UTENTE.get()
    await crediti.addebita_dollari(dollari)
    return chi

prima = monte()
chi = asyncio.run(risposta("teo", 0.1))
ver(chi["claude"] and not chi.get("team") and not chi["non_pagante"] and monte() == prima and stato("teo")["in_piu"] == 260, "l'uso comprato lo consuma lui, la scorta resta uguale", chi, monte(), stato("teo"))
modifica("teo", batteria_usata=300.0, settimana_usati=300)
chi = asyncio.run(risposta("teo", 0.05))
s = stato("teo")
ver(chi["team"] == tid and monte() == prima + 50 and s["in_piu"] == 260 and s["batteria_usata"] == 350, "ripartita la settimana torna la scorta, e l'uso comprato resta da parte", chi, s)
ver(chi["disponibili"] == 1450, "e una risposta che paga la scorta non conta sull'uso comprato", chi)
team.cambia(tid, lambda t: t.update(potenziati=["teo"], abbonamento={**t["abbonamento"], "potenziati": 1}))
team.cambia(tid, TP.segna_posti)
finisci("teo"); modifica("teo", in_piu=0)
ver(crediti._piano("teo") == "plus_potenziato" and credito.per_continuare("teo")["prezzo"] == 100, "anche col posto potenziato", crediti._piano("teo"))

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
