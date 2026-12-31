"""I progetti con file, memoria e controllo (app/progetti_vivi.py, app/rotte_progetti.py), con un'AI finta."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="", MISTRAL_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", PIANI_ASSEGNATI="", ANTHROPIC_API_KEY="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", SITE_URL="https://jack.prova")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import json
import asyncio, json, time
from fastapi.testclient import TestClient
from app import ai_router, main, media, piani, preferenze, progetti_controllo as pc, progetti_pronti as pp, progetti_vivi as vivi, storage, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

PREV = "PREVENTIVO Edil Verdolini\nDemolizione 1.200 €\nPiastrelle 2.300 €\nTOTALE 3.500 €\nSpesa massima 3.000 €\n"
chiamate, DICE = [], {}
SCHEDA = {"cosa": "Rifai il bagno: hai il preventivo di Verdolini.", "tappe": [{"nome": "Preventivi", "fatta": True}, {"nome": "Lavori"}, {"nome": "Fine"}], "prossimo": "Chiedere di correggere il totale",
          "ricordi": [{"testo": "Limite di 5.000 euro", "frase": "non voglio spendere più di 5.000 euro"}]}
SBAGLIO = {"tipo": "conto", "titolo": "Il preventivo supera la spesa massima", "spiega": "Costa più del limite.", "prove": [{"fonte": "F1", "frase": x} for x in ("Demolizione 1.200 €", "Piastrelle 2.300 €", "Spesa massima 3.000 €")],
           "conto": {"voci": [1200, 2300], "contro": 3000, "segno": ">"}}
async def finta(messaggi, campo, evita=()):
    tutto = messaggi[0]["content"]; cosa = "trova" if tutto == pc.TROVA else "rileggi" if tutto == pc.RILEGGI else "scheda" if tutto == pc.SCHEDA else "pronti" if tutto == pp.PREPARA else "riduci"
    chiamate.append((cosa, messaggi[1]["content"], evita, ai_router._RISERVATO.get()))
    r = DICE.get(cosa, {"trova": {"problemi": [SBAGLIO]}, "rileggi": {"voti": [{"n": 1, "voto": "si"}]}, "scheda": SCHEDA, "riduci": {"frasi": []}, "pronti": {"bozze": [{"n": 1, "genere": "messaggio", "a": "Edil Verdolini", "oggetto": "Preventivo", "testo": "Buongiorno, il preventivo arriva a 3.500 € e la spesa massima è 3.000 €. Si può ridurre qualcosa? Grazie."}]}}[cosa])
    if isinstance(r, Exception): raise r
    return json.dumps(r, ensure_ascii=False), "super" if cosa == "rileggi" else "ultra"
ai_router.testo_in_gara = finta
pc.RIPROVA = (0, 0)
for n in ("lia", "ugo"):
    users.registra(n, f"{n}@prova.it", "segreta123", confermata=True)
    preferenze.aggiorna_interni(n, lambda d: d.__setitem__("_prova", {"piano": "plus", "fino": "2000-01-01T00:00:00+00:00"}))  # la prova di Plus e' finita

with TestClient(main.app) as c, TestClient(main.app) as altro:
    c.post("/login", data={"username": "lia", "password": "segreta123"}); altro.post("/login", data={"username": "ugo", "password": "segreta123"})
    pid = c.post("/api/projects", json={"name": "Bagno"}).json()["id"]
    U = f"/api/projects/{pid}"
    def aspetta():
        for _ in range(100):
            d = c.get(U + "/vivo").json()
            if not d["al_lavoro"]: return d
            time.sleep(0.05)
        return d
    def carica(nome, testo, tipo="text/plain"): return c.post(U + "/file", files={"file": (nome, testo if isinstance(testo, bytes) else testo.encode(), tipo)})
    d = c.get(U + "/vivo?guarda=1").json()
    chk("progetto nuovo: vuoto e nessuna AI", d["file"] == [] and d["scheda"] is None and not d["al_lavoro"] and not chiamate, d)
    r = carica("Preventivo.txt", PREV); d = r.json()
    chk("il file c'è ed è letto", r.status_code == 200 and d["file"][0]["nome"] == "Preventivo.txt" and d["file"][0]["letto"], d)
    for m, u, k in (("get", U + "/vivo", {}), ("post", U + "/controlla", {}), ("post", U + "/memoria", {"json": {"testo": "x"}}), ("patch", U + "/vivo", {"json": {"separato": True}}),
                    ("delete", U + "/file/" + d["file"][0]["id"], {}), ("post", U + "/file", {"files": {"file": ("a.txt", b"a", "text/plain")}})):
        chk(f"un altro non entra: {m} {u[-12:]}", getattr(altro, m)(u, **k).status_code == 404)
    conv = storage.crea_conversazione("lia")["id"]; storage.aggiorna_conversazione("lia", conv, {"project_id": pid})
    storage.salva_messaggio(conv, "user", "Ciao, non voglio spendere più di 5.000 euro"); storage.salva_messaggio(conv, "assistant", "Va bene, terrò il limite di 9.999 euro")
    fuori = storage.crea_conversazione("lia")["id"]; storage.salva_messaggio(fuori, "user", "La mia palestra segreta costa 40 euro")
    c.get(U + "/vivo?guarda=1"); d = aspetta()
    chk("aperta la pagina, Jack controlla da solo", d["trovati"] and d["trovati"][0]["titolo"] == SBAGLIO["titolo"] and d["trovati"][0]["conto"]["scritto"] == "1.200 + 2.300 = 3.500", d)
    chk("di cosa si tratta e ricordo dalla chat", d["scheda"]["cosa"].startswith("Rifai il bagno") and [m["testo"] for m in d["memoria"]] == ["Limite di 5.000 euro"], d)
    chk("chi rilegge è un'altra AI", [x[2] for x in chiamate if x[0] == "rileggi"] == [("ultra",)], [x[2] for x in chiamate])
    chk("le parole di Jack non stanno tra le prove", "9.999" not in next(x[1] for x in chiamate if x[0] == "trova"))
    x = d["trovati"][0]
    chk("il messaggio è già pronto", x.get("pronto", {}).get("a") == "Edil Verdolini", x)
    chk("un altro non corregge la bozza", altro.patch(f"{U}/trovati/{x['id']}/pronto", json={"testo": "ciao"}).status_code == 404)
    c.patch(f"{U}/trovati/{x['id']}/pronto", json={"testo": "Corretto da me, con calma."}); quante = sum(k[0] == "pronti" for k in chiamate)
    c.post(U + "/controlla"); d = aspetta()
    chk("la bozza corretta a mano resta e non si riscrive", d["trovati"][0]["pronto"]["testo"] == "Corretto da me, con calma." and sum(k[0] == "pronti" for k in chiamate) == quante, d["trovati"])
    preferenze.aggiorna_interni("lia", lambda z: z.pop("_controlli", None))
    prima = len(chiamate); c.get(U + "/vivo?guarda=1"); aspetta()
    chk("niente di nuovo: non si ricontrolla", len(chiamate) == prima)
    xid = d["trovati"][0]["id"]
    d = c.post(f"{U}/trovati/{xid}/va-bene").json(); chk("«Va bene così» lo toglie", d["trovati"] == [])
    c.post(U + "/controlla"); d = aspetta(); chk("e non torna più", d["trovati"] == [] and len(chiamate) > prima, d)
    DICE["trova"] = {"problemi": [{**SBAGLIO, "conto": {"voci": [1200, 2300], "contro": 5000, "segno": ">"}, "titolo": "Un altro"}]}
    preferenze.aggiorna_interni("lia", lambda x: x.pop("_controlli", None))
    c.post(U + "/controlla"); d = aspetta(); chk("un avviso senza prove non arriva", d["trovati"] == [], d)
    DICE["trova"] = {"problemi": [{**SBAGLIO, "prove": SBAGLIO["prove"][1:], "conto": {"voci": [2300], "contro": 3000, "segno": "<"}}]}; DICE["rileggi"] = {"voti": [{"n": 1, "voto": "no"}]}
    c.post(U + "/controlla"); d = aspetta(); chk("bocciato da chi rilegge", d["trovati"] == [], d)
    DICE["rileggi"] = {"voti": [{"n": 1, "voto": "forse"}]}
    c.post(U + "/controlla"); d = aspetta(); chk("«forse» è un dubbio", d["trovati"] and d["trovati"][0]["dubbio"], d)
    c.post(U + "/controlla"); d = aspetta(); chk("il limite del giorno (Gratis: 3)", d["esito"] == "limite", d["esito"])
    n = len(chiamate); storage.salva_messaggio(conv, "user", "altro"); c.get(U + "/vivo?guarda=1"); aspetta(); chk("a limite finito, da sola non riprova", len(chiamate) == n)
    preferenze.aggiorna_interni("lia", lambda x: x.pop("_controlli", None))
    DICE.update(trova=RuntimeError("giù"), scheda=RuntimeError("giù"))
    c.post(U + "/controlla"); d = aspetta()
    chk("AI ferme: resta tutto com'era e il controllo non si conta", d["esito"] == "ai" and d["trovati"] and d["scheda"] and preferenze.interni("lia")["_controlli"][1] == 0, d)
    DICE.clear()
    d = c.patch(U + "/vivo", json={"cosa": "Il bagno di casa mia"}).json(); c.post(U + "/controlla"); d = aspetta()
    chk("quello che scrive la persona, Jack non lo cambia", d["scheda"]["cosa"] == "Il bagno di casa mia" and d["scheda"]["prossimo"], d["scheda"])

    # --- in chat
    p = vivi.per_la_chat("lia", pid, "Bagno", "quanto costano le piastrelle?")
    chk("in chat: nome, file, memoria", all(x in p["testo"] for x in ("PROGETTO «Bagno»", "Preventivo.txt", "Piastrelle 2.300 €", "Limite di 5.000 euro")) and p["file"], p["testo"])
    carica("Lungo.txt", "\n".join(f"riga {i} parla di tubi" for i in range(3000)) + "\nLa caldaia costa 1.850 euro\n")
    p = vivi.per_la_chat("lia", pid, "Bagno", "quanto costa la caldaia?")
    chk("file lunghi: solo i pezzi giusti", "caldaia costa 1.850" in p["testo"] and len(p["testo"]) < 16000, len(p["testo"]))
    visto = {}
    async def finto_completo(*a, **k): visto.update(k); return {"reply": "ok", "passi": [], "fonti": [], "azioni": []}
    vero = ai_router.chat_completion; ai_router.chat_completion = finto_completo
    c.post("/api/chat", data={"conversation_id": conv, "message": "ciao"}); chk("la chat sa in che progetto sta", visto.get("progetto") == {"id": pid, "nome": "Bagno"}, visto.get("progetto"))
    visto.clear(); c.post("/api/chat", data={"conversation_id": fuori, "message": "ciao"}); chk("fuori: nessun progetto", visto.get("progetto") is None and visto)
    ai_router.chat_completion = vero
    mandati = []
    async def finto_modello(messages, model, tools=None):
        mandati.append((json.dumps(messages, ensure_ascii=False, default=str), {t["function"]["name"] for t in tools or []}))
        return {"choices": [{"message": {"role": "assistant", "content": "Costa 1.850 euro, come dice Lungo.txt."}}]}
    ai_router._chiama_con_riserve = finto_modello
    r = asyncio.run(vero([], "Quanto costa la caldaia secondo i file?", username="lia", conv_id_corrente=conv, progetto={"id": pid, "nome": "Bagno"}))
    chk("all'AI arrivano file e strumento per leggerli", any("caldaia costa 1.850" in m and "leggi_allegato" in t for m, t in mandati), [sorted(t)[:5] for _, t in mandati])

    # --- separato
    def passato(testo, da, prog=""): return ai_router._ricerca_automatica_passato("lia", testo, da, False, None, prog)
    chk("da un progetto normale si vede il resto", "palestra segreta" in passato("palestra segreta", conv, pid))
    chk("e da fuori si vede il progetto", "spendere più di 5.000" in passato("voglio spendere", fuori))
    # Quando la risposta si cerca sul web una parola in comune non basta: a «ristoranti pesce Lecce» tornava la chat dell'idraulico di Lecce (31/12/2026)
    def stretto(testo): return ai_router._ricerca_automatica_passato("lia", testo, conv, False, None, pid, True)
    chk("sul web: con due parole in comune la chat vecchia torna", "palestra segreta" in stretto("palestra segreta a Lecce"), stretto("palestra segreta a Lecce"))
    chk("con una sola no", "palestra segreta" not in stretto("orari palestra comunale Lecce") and "palestra segreta" in passato("orari palestra comunale Lecce", conv, pid), stretto("orari palestra comunale Lecce"))
    d = c.patch(U + "/vivo", json={"separato": True}).json(); chk("separato", d["separato"] is True)
    chk("separato: dentro non si vede fuori", "palestra segreta" not in passato("palestra segreta", conv, pid))
    chk("separato: da fuori non si vede dentro", "spendere più di 5.000" not in passato("voglio spendere", fuori))
    mandati.clear(); from app import memoria; memoria.salva_fatto(ai_router._chiave_memoria("lia"), "Lavora come falegname a Verdolinia", "lavoro")
    asyncio.run(vero([], "Che lavoro faccio secondo te?", username="lia", conv_id_corrente=conv, progetto={"id": pid, "nome": "Bagno"}))
    chk("separato: la memoria generale resta fuori", mandati and not any("falegname" in m for m, _ in mandati))
    c.patch(U + "/vivo", json={"separato": False})

    # --- memoria
    d = c.post(U + "/memoria", json={"testo": "Piastrelle solo bianche"}).json(); m = next(m for m in d["memoria"] if m["testo"] == "Limite di 5.000 euro")
    d = c.delete(f"{U}/memoria/{m['id']}").json(); vivi.ricorda(pid, ["Limite di 5.000 euro"], "chat")
    chk("quello che si toglie non si reimpara", [x["testo"] for x in vivi.leggi(pid)["_memoria"]] == ["Piastrelle solo bianche"], vivi.leggi(pid)["_memoria"])
    for i in range(80): vivi.ricorda(pid, [f"cosa {i}"], "chat")
    chk("la memoria ha un tetto e tiene le cose scritte da te", len(vivi.leggi(pid)["_memoria"]) == vivi.RICORDI and any(x["da"] == "tu" for x in vivi.leggi(pid)["_memoria"]))

    # --- limiti ed errori
    r = c.post(U + "/file", files={"file": ("v.mp4", b"0000", "video/mp4")}); chk("video: detto bene", r.status_code == 400 and "video" in r.json()["error"], r.text)
    for i in range(12): r = carica(f"f{i}.txt", f"testo {i}")
    chk("dieci file con Gratis, e si dice quanti con Plus", r.status_code == 400 and "10 file" in r.json()["error"] and "100" in r.json()["error"], r.text)
    chk("restano dieci", len(c.get(U + "/vivo").json()["file"]) == 10)
    async def legge(urls): return "SCONTRINO totale 45,90 €"
    ai_router.leggi_nelle_foto = legge
    f = c.get(U + "/vivo").json()["file"][0]; d = c.delete(f"{U}/file/{f['id']}").json()
    chk("tolto il file, tolto anche dall'archivio", len(d["file"]) == 9 and c.get(f["url"]).status_code == 404)
    import io as _io; from PIL import Image
    b = _io.BytesIO(); Image.new("RGB", (60, 40), "white").save(b, "PNG"); d = carica("scontrino.png", b.getvalue(), "image/png").json()
    chk("una foto si legge", d["file"][0]["letto"] and d["file"][0]["da"] == "foto", d)

    # --- PIN
    users.imposta_pin("lia", "1234") if hasattr(users, "imposta_pin") else None
    storage.aggiorna_progetto("lia", pid, {"locked": True})
    chk("col PIN la pagina non si apre", c.get(U + "/vivo").status_code == 423 and c.post(U + "/controlla").status_code == 423, c.get(U + "/vivo").status_code)
    storage.aggiorna_progetto("lia", pid, {"locked": False})

    # --- codice ed eliminazione
    cod = storage.crea_progetto("lia", "Codice", "", "codice")["id"]; chk("i progetti di codice no", c.get(f"/api/projects/{cod}/vivo").status_code == 404)
    url = c.get(U + "/vivo").json()["file"][0]["url"]
    storage.salva_messaggio(fuori, "user", f"![x]({url})"); c.delete(f"/api/conversations/{fuori}")
    chk("elimini una chat che cita un file del progetto: il file resta", c.get(url).status_code == 200)
    c.delete(U); chk("eliminato il progetto: via dati e file", vivi.leggi(pid) == {} and c.get(url).status_code == 404, vivi.leggi(pid))
print("TUTTO OK" if ok else "CI SONO ERRORI"); sys.exit(0 if ok else 1)
