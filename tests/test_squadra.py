"""La squadra di Jack (21/12): piu' mani insieme, ognuna su un pezzo, con il riquadro «Squadra» in chat.
- quante mani: Gratis niente squadra, Plus 4, Pro 10, Max 20; il capo non ne usa di piu';
- le mani lavorano davvero insieme, con colori diversi, e una che fallisce non ferma le altre;
- sopra i 100 crediti stimati Jack chiede prima; una squadra per persona alla volta;
- il riquadro si aggiorna al massimo 4 volte al secondo;
- lo strumento arriva solo a chi ha un piano con piu' mani, mai dentro una mano.
AI finte: nessuna quota vera."""
import asyncio, json, os, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", JACK_PERSONALE="", ANTHROPIC_API_KEY="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="",
                  PIANI_ASSEGNATI="anna:plus,bruno:max")
from app import ai_router, crediti, squadra, users

ok = True


def ver(c, m, extra=""):
    global ok
    print(("OK   " if c else "FAIL ") + m, "" if c else extra)
    ok &= bool(c)


# --- quante mani per piano
for piano, n in (("gratis", 1), ("plus", 4), ("pro", 10), ("max", 20)):
    crediti._UTENTE.set({"username": "x", "piano": piano})
    ver(squadra.mani_ora() == n, f"{piano}: {n} mani")
crediti._UTENTE.set({"username": "_interno", "interno": True})
ver(squadra.mani_ora() == 1, "lavori interni e banco di prova: niente squadra")
ver(squadra.stima(20) > squadra.SOGLIA_AVVISO > squadra.stima(4), "20 mani superano la soglia dell'avviso, 4 no")

# --- il capo: al massimo le mani del piano; senza piano, una mano sola
capo = {"testo": ""}


async def capo_finto(messages):
    return capo["testo"]

squadra._modello = capo_finto
capo["testo"] = json.dumps({"parti": [{"titolo": f"Sito {i}", "compito": f"cerca sul sito {i}"} for i in range(9)]})
parti = asyncio.run(squadra.organizza("voli per Londra", 4))
ver(len(parti) == 4, "il capo non supera le mani del piano", len(parti))
capo["testo"] = "non ho capito"
ver(len(asyncio.run(squadra.organizza("ciao", 4))) == 1, "piano illeggibile: una mano con tutto")

# --- le mani lavorano insieme
eventi = []
viste = []


async def mano_finta(history, messaggio, username="", conv_id_corrente="", **k):
    viste.append((ai_router._MANO.get(), crediti.TIPO.get(), conv_id_corrente))
    ai_router._evento("stato", "Cerco sul web…")
    ai_router._evento("fonte", json.dumps({"url": "https://esempio.it"}))
    await asyncio.sleep(0.3)
    if "rotto" in messaggio:
        raise RuntimeError("servizio giu'")
    return {"reply": f"risultato di: {messaggio.split('IL TUO PEZZO:')[1].strip()}"}

ai_router.chat_completion = mano_finta


async def con_utente(piano, username, coro_f):
    crediti._UTENTE.set({"username": username, "piano": piano, "disponibili": 10_000})
    ai_router._EVENTI.set(lambda t, d="": eventi.append((t, d)))
    return await coro_f()

capo["testo"] = json.dumps({"parti": [{"titolo": "Ryanair", "compito": "prezzi Ryanair"},
                                      {"titolo": "easyJet", "compito": "prezzi easyJet rotto"},
                                      {"titolo": "Wizz", "compito": "prezzi Wizz"}]})
inizio = time.monotonic()
testo = asyncio.run(con_utente("plus", "anna", lambda: squadra.lavora("voli per Londra", "anna", "c1")))
durata = time.monotonic() - inizio
ver(durata < 0.8, "tre mani da 0,3 s finiscono insieme (non in fila)", durata)
ver("prezzi Ryanair" in testo and "prezzi Wizz" in testo and "2 mani su 3" in testo, "i risultati tornano a Jack", testo[:300])
ver(sorted(v[0] for v in viste) == [1, 2, 3] and {v[1] for v in viste} == {"squadra"} and {v[2] for v in viste} == {"c1"},
    "ogni mano sa il suo numero e i crediti vanno sotto «Squadra»", viste)
riquadri = [json.loads(d) for t, d in eventi if t == "squadra"]
ultimo = riquadri[-1]["mani"]
ver([m["stato"] for m in ultimo] == ["fatto", "fallito", "fatto"], "una mano fallita non ferma le altre", ultimo)
ver(len({m["colore"] for m in ultimo}) == 3, "ogni mano ha il suo colore")
ver(any(t == "fonte" for t, _ in eventi), "le fonti delle mani arrivano sotto la risposta")
ver(not any(t == "stato" for t, _ in eventi), "i passi delle mani restano nel riquadro, non nel pensiero")
ver(len(riquadri) <= 12, "il riquadro si aggiorna poche volte", len(riquadri))
ver("anna" not in squadra._ATTIVE, "a squadra finita la persona e' libera")

# --- Gratis: niente squadra
viste.clear()
testo = asyncio.run(con_utente("gratis", "gaia", lambda: squadra.lavora("voli", "gaia", "c2")))
ver("non c'e' nel piano" in testo and not viste, "Gratis: nessuna mano parte (non costa niente)")

# --- sopra la soglia: prima si chiede
capo["testo"] = json.dumps({"parti": [{"titolo": f"Cliente {i}", "compito": f"mail {i}"} for i in range(20)]})
viste.clear()
testo = asyncio.run(con_utente("max", "bruno", lambda: squadra.lavora("20 mail", "bruno", "c3")))
ver("PRIMA DI PARTIRE" in testo and "20 mani" in testo and not viste, "20 mani: Jack chiede prima di partire", testo[:200])
testo = asyncio.run(con_utente("max", "bruno", lambda: squadra.lavora("20 mail", "bruno", "c3", confermato=True)))
ver(len(viste) == 20 and "20 mani su 20" in testo, "detto di si': partono tutte e 20", len(viste))

# --- crediti che non bastano
crediti_pochi = lambda: squadra.lavora("20 mail", "bruno", "c3", confermato=True)


async def pochi():
    crediti._UTENTE.set({"username": "bruno", "piano": "max", "disponibili": 30})
    return await crediti_pochi()
viste.clear()
ver("non bastano" in asyncio.run(pochi()) and not viste, "crediti che non bastano: nessuna mano parte")

# --- una squadra per persona alla volta
squadra._ATTIVE.add("anna")
ver("gia' una squadra" in asyncio.run(con_utente("plus", "anna", lambda: squadra.lavora("x", "anna", "c1"))),
    "una squadra per persona alla volta")
squadra._ATTIVE.discard("anna")

# --- lo strumento: solo a chi ha piu' mani, mai dentro una mano
src = (pathlib.Path(__file__).resolve().parents[1] / "app" / "ai_router.py").read_text(encoding="utf-8")
ver("squadra.mani_ora() > 1" in src and "not _MANO.get()" in src, "lo strumento solo con piu' mani e mai dentro una mano")
ver('elif nome == "squadra_avvia"' in src, "Jack sa eseguire la squadra")
js = (pathlib.Path(__file__).resolve().parents[1] / "static" / "chat-invio.js").read_text(encoding="utf-8")
ver('e.t === "squadra"' in js and "function mostraSquadra" in js, "la chat mostra il riquadro Squadra")
ver("Squadra di Jack" in crediti.VOCI.values() and crediti._voce("squadra", True) == "squadra", "voce «Squadra» nel piano")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
