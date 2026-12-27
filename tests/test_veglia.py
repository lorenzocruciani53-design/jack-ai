"""Un programma in sottofondo finisce e Jack riparte da solo (app/veglia.py): lo prende una pagina sola, una volta; se nessuna pagina c'e'
arriva la notifica; quello che Jack ha gia' visto o fermato non lo risveglia; il messaggio non porta le parole del comando. PC finto."""
import asyncio, os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", OPENROUTER_API_KEY="",
                  GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", MISTRAL_API_KEY="", CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="",
                  ANTHROPIC_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", STRIPE_SECRET_KEY="",
                  R2_ACCESS_KEY_ID="", AMMINISTRATORI="", PIANI_ASSEGNATI="pia:plus")
import json
from fastapi.testclient import TestClient
from app import ai_router, collegamento_pc, config, crediti, diretta, main, preferenze, push, rotte_chat, storage, users, veglia
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"
ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


users.registra("pia", "pia@esempio.it", "password-123", confermata=True)
veglia.PASSO = veglia.PASSO_LUNGO = 0.02
veglia.ASPETTA_PAGINA = 0.4   # con i tempi stretti cadeva sui computer carichi
SCHEDE, avvisi, eventi, acceso = {}, [], [], {"pc": True}


async def chiedi(utente, pc, azione, a=None, attesa=0):
    if azione == "attivita_avvia":
        n = len(SCHEDE) + 1
        SCHEDE[n] = {"n": n, "comando": a["comando"], "accesa": True, "codice": None, "fermata": False, "secondi": 1}
        return {"ok": True, "testo": "", **SCHEDE[n]}
    if azione == "attivita_elenco":
        return {"ok": True, "attivita": list(SCHEDE.values())}
    if azione == "attivita_ferma":
        SCHEDE[a["numero"]].update(accesa=False, fermata=True)
    return {"ok": True, "testo": "", **SCHEDE[a["numero"]]}
collegamento_pc.chiedi, collegamento_pc.collegato, collegamento_pc.sa_attivita = chiedi, lambda u, p: acceso["pc"], lambda u, p: True
push.manda = lambda u, titolo, corpo, url="/", extra=None: avvisi.append((corpo, url)) or 1
vero = diretta.risveglio
diretta.risveglio = lambda u, c: eventi.append(c)


def finisci(n, codice=0):
    SCHEDE[n].update(accesa=False, codice=codice)


def nuova():
    return storage.crea_conversazione("pia", None)["id"]


async def accendi(chat, comando="npm test"):
    e = await chiedi("pia", "p1", "attivita_avvia", {"comando": comando})
    await veglia.segui("pia", chat, "p1", {"cartella": "C:/x", "chat": chat}, e)
    return e["n"]


async def prove():
    c = nuova()
    n = await accendi(c)
    await asyncio.sleep(0.4)
    ver(not eventi and await veglia.prendi("pia", c) == "", "finche' e' acceso non succede niente")
    finisci(n, 1)
    await asyncio.sleep(0.24)
    ver(eventi == [c], "finito: la pagina davanti lo sa", eventi)
    due = await asyncio.gather(veglia.prendi("pia", c), veglia.prendi("pia", c))
    ver(sum(map(bool, due)) == 1, "con due pagine aperte lo prende una sola", due)
    ver("«npm test»" in max(due) and "errore (codice 1)" in max(due), "dice quale programma e com'e' finito", due)
    await asyncio.sleep(0.8)
    ver(not avvisi and "_veglie" not in preferenze.interni("pia"), "preso: nessuna notifica, e non resta niente di scritto", avvisi)

    c = nuova()
    finisci(await accendi(c, "python prova.py --url https://verdolini.it/cancella"))
    await asyncio.sleep(1.2)
    ver(avvisi and avvisi[0][1] == f"/code?c={c}" and "python" not in avvisi[0][0], "nessuna pagina: notifica, senza il comando", avvisi)
    veglia._VEGLIE.clear()   # il server e' ripartito
    m = await veglia.prendi("pia", c)
    ver("«python»" in m and "verdolini" not in m and "cancella" not in m, "riaperta la chat riparte, anche dopo un riavvio; del comando solo il nome", m)

    c, prima = nuova(), len(eventi)
    n = await accendi(c)
    finisci(n)
    await veglia.visto("pia", c, [SCHEDE[n]])
    m = await accendi(c)
    SCHEDE[m].update(accesa=False, fermata=True)
    await asyncio.sleep(0.6)
    ver(len(eventi) == prima, "gia' letto da Jack, o fermato: non lo risveglia", eventi)

    c = nuova()
    n = await accendi(c)
    rotte_chat._IN_CORSO.setdefault("pia", {})[c] = 1
    finisci(n)
    await asyncio.sleep(0.6)
    ver(c not in eventi and await veglia.prendi("pia", c) == "", "mentre Jack sta ancora rispondendo si aspetta")
    rotte_chat._IN_CORSO["pia"].pop(c)
    await asyncio.sleep(1.1)
    ver(c in eventi, "e appena ha finito riparte")

    c = nuova()
    n = await accendi(c)
    acceso["pc"] = False
    await asyncio.sleep(0.4)
    ver(veglia._COMPITI[("pia", c)].done(), "PC spento: si smette di chiedere")
    veglia._VEGLIE.clear()
    acceso["pc"] = True
    finisci(n)
    await veglia.riprendi("pia", "p1")
    await asyncio.sleep(0.4)
    ver(c in eventi, "PC ricollegato: si ricomincia da dov'era")
    # Acceso, ma da' errore (26/12/2026)
    d, prima = nuova(), len(avvisi)
    n = await accendi(d, "npm run dev")
    veglia.DURA = 8
    SCHEDE[n].update(guasto=1, guasto_da=2, guasto_segno="a")
    await asyncio.sleep(0.4)
    ver(d not in eventi, "un errore di due secondi fa: forse si sta salvando un file, si aspetta")
    rotte_chat._IN_CORSO.setdefault("pia", {})[d] = 1
    SCHEDE[n].update(guasto_da=9)
    await asyncio.sleep(0.4)
    ver(d not in eventi, "mentre Jack risponde no: ci sta lavorando lui")
    rotte_chat._IN_CORSO["pia"].pop(d)
    await asyncio.sleep(0.32)
    m = await veglia.prendi("pia", d)
    ver(eventi.count(d) == 1 and "acceso ma dà un errore" in m and str(n) in m, "l'errore resta li': Jack riparte", eventi, m)
    await asyncio.sleep(0.8)
    ver(eventi.count(d) == 1 and await veglia.prendi("pia", d) == "", "lo stesso guasto non lo sveglia di nuovo")
    SCHEDE[n].update(guasto=2)
    await asyncio.sleep(1.0)
    ver(eventi.count(d) == 2 and any("Un programma acceso dà un errore" in a for a, _ in avvisi[prima:]), "si rompe ancora, e nessuno davanti: notifica", avvisi[prima:])
    SCHEDE[n].update(guasto=3)
    await asyncio.sleep(0.8)
    ver(eventi.count(d) == 2, "lo stesso errore una terza volta: basta")
    await veglia.prendi("pia", d)
    SCHEDE[n].update(guasto=4, guasto_segno="b")
    await veglia.visto("pia", d, [SCHEDE[n]])
    await asyncio.sleep(0.4)
    ver(eventi.count(d) == 2, "un errore che Jack ha gia' letto non lo sveglia")
    for k in ("guasto", "guasto_da", "guasto_segno"):
        SCHEDE[n].pop(k)
    finisci(n, 1)
    await asyncio.sleep(0.4)
    ver(eventi.count(d) == 3 and "è finito con un errore" in await veglia.prendi("pia", d), "e quando poi finisce lo sa lo stesso", eventi)

    veglia._RIPARTENZE[("pia", c)] = [__import__("time").time()] * veglia.MASSIMO
    ver(await veglia.prendi("pia", c) == "", "troppe ripartenze in un'ora: basta, un giro senza fine non consuma l'uso")

    visti = []
    ai_router._EVENTI.set(lambda t, d="": visti.append((t, d)))
    st = {"username": "pia", "conv_id": c, "luogo_pc": {"pc": "p1", "cartella": "C:/x"}}
    r = await ai_router._esegui_pc(st, "mostra_sezione", {"sezione": "terminale", "numero": 2})
    ver(visti == [("sezione", '{"sezione": "terminale", "numero": 2}')] and "Terminale" in r, "Jack apre una sezione del pannello", visti, r)
    ver("Errore" in await ai_router._esegui_pc(st, "mostra_sezione", {"sezione": "x"}) and len(visti) == 1, "una sezione che non c'e'")
    st["luogo_pc"]["telefono"] = True
    ver("telefono" in await ai_router._esegui_pc(st, "mostra_sezione", {"sezione": "file"}) and len(visti) == 1, "al telefono lo racconta")
    due = [ai_router._detto_acceso({"n": n, "comando": "npm run dev", "cartella": d, "accesa": True, "secondi": 5}) for n, d in ((3, ""), (4, "C:\\prova\\sotto"))]
    ver(due == ["Programma 3 (npm run dev): acceso, da 5 secondi.", "Programma 4 (npm run dev, nella cartella C:\\prova\\sotto): acceso, da 5 secondi."],
        "due programmi uguali in cartelle diverse Jack li distingue", due)
    return c

for t, atteso in {"Fammi vedere che cosa hai cambiato nei file": "modifiche", "mostrami le modifiche": "modifiche", "ok, apri il terminale": "terminale",
                  "Mi fai vedere i programmi accesi?": "attivita", "mostrami le attività in background": "attivita", "aggiungi un terminale al sito": "",
                  "le modifiche che hai fatto non mi piacciono": "", "apri conti.py": "", "": "", "fai le modifiche": "", None: ""}.items():
    ver(veglia.sezione_chiesta(t) == atteso, f"«{t}» apre {atteso or 'niente'}", veglia.sezione_chiesta(t))
aperte = []
ver("Modifiche" in veglia.accanto("mostrami le modifiche", False, lambda *a: aperte.append(a)) and aperte == [("sezione", '{"sezione": "modifiche", "numero": 0}')], "si apre senza aspettare l'AI", aperte)
ver(veglia.accanto("mostrami le modifiche", True, lambda *a: aperte.append(a)) == "" and len(aperte) == 1, "al telefono no")
finito, rotto = veglia._messaggio([{"n": 3, "nome": "npm test", "codice": 1}]), veglia._messaggio([{"n": 4, "nome": "npm run", "acceso": True}])
ver(veglia.primo_passo(finito) == ("programma_acceso", {"azione": "leggi", "numero": 3}) and veglia.primo_passo("ciao") is None, "al risveglio le scritte le legge l'app, senza chiederlo all'AI")
ver("acceso ma dà un errore" in rotto and veglia.primo_passo(rotto)[1]["numero"] == 4, "acceso ma rotto: lo dice", rotto)
ver("non toccarlo" in veglia.accanto(rotto, False, None) and "riprova" in veglia.accanto(finito, False, None), "un file che sta cambiando l'utente non si tocca")
c = asyncio.run(prove())
veglia._RIPARTENZE.clear()
p = TestClient(main.app)
ver(p.post("/api/code/risveglio", json={"chat": c}).status_code == 401, "senza accesso niente")
assert p.post("/login", data={"username": "pia", "password": "password-123"}).status_code == 200
ver("è finito" in p.post("/api/code/risveglio", json={"chat": c}).json()["testo"], "la rotta della pagina")
ver(p.post("/api/code/risveglio", json={"chat": "non-mia"}).status_code == 404, "una chat che non e' sua no")
print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(not ok)
