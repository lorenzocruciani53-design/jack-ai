"""Lavori in sottofondo dopo un riavvio del server e a tempo scaduto: le parti gia' finite non si rifanno e non si
buttano, un lavoro non riparte all'infinito, e in chat c'e' scritto chiaro che cosa e' successo. La ripresa passa
dal codice vero di main.py (_esegui_attivita). Nessuna chiamata vera: modelli finti."""
import asyncio, json, os, pathlib, re, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GEMINI_API_KEY="", GOOGLE_API_KEY="", NVIDIA_API_KEY="",
                  NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="",
                  VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="")
from app import ai_router, config, lavori, main, preferenze, promemoria, storage, users
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


for nome in ("olga", "piero", "rita", "ugo", "vera", "dino", "zeno", "anna", "bice", "elsa"):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)

fatte: list[tuple[str, str]] = []   # (utente, compito) per ogni parte passata davvero al modello
piani: list[str] = []               # una riga per ogni volta che il lavoro viene organizzato
lente: set[tuple[str, str]] = set()  # le parti che restano ferme finche' il test non le sblocca
rotte: set[tuple[str, str]] = set()  # le parti che falliscono subito con un «tempo scaduto» che non e' la loro scadenza
NOMI = ("Alfa", "Beta", "Gamma")


async def chat_finta(history, user_message, **altro):
    compito = user_message.split("COMPITO:\n", 1)[1]
    chi = altro.get("username", "")
    fatte.append((chi, compito))
    if (chi, compito) in rotte:
        raise TimeoutError("servizio lento")
    while (chi, compito) in lente:
        await asyncio.sleep(0.02)
    return {"reply": f"RISULTATO di {compito} per {chi}"}


async def testo_finto(messages):
    contenuto = messages[-1]["content"]
    if messages[0]["role"] == "system":  # il piano
        piani.append(contenuto)
        if "UNICA" in contenuto:
            return "non si divide"
        return json.dumps({"titolo": "Tre aspirapolvere", "parti": [{"titolo": n, "compito": f"studia {n}"} for n in NOMI]})
    if contenuto.startswith("Ricontrolla"):
        return "OK"
    return "SINTESI: " + " + ".join(sorted(re.findall(r"RISULTATO di studia (\w+)", contenuto)))

ai_router.chat_completion = chat_finta
lavori._testo = testo_finto
lavori.push.manda = lambda *a, **k: 0

# L'app deve restare fluida: mentre un lavoro gira, il registro nel database si scrive solo da un thread a parte,
# mai dal ciclo principale (che fermerebbe tutte le chat). Fanno eccezione spegnimento e avvio del server.
sul_ciclo: list[str] = []
permesso = [False]
vera_aggiorna = preferenze.aggiorna_interni


def aggiorna_spia(username, funzione):
    if username == lavori.APERTI and threading.current_thread() is threading.main_thread() and not permesso[0]:
        sul_ciclo.append(getattr(funzione, "__qualname__", "?"))
    return vera_aggiorna(username, funzione)

preferenze.aggiorna_interni = aggiorna_spia


def dal_server(funzione):
    """Quello che main.py fa allo spegnimento (sul posto) e all'avvio (in un thread): qui il registro si puo' scrivere."""
    permesso[0] = True
    try:
        return funzione()
    finally:
        permesso[0] = False


def aperti():
    return preferenze.interni(lavori.APERTI).get("_voci") or {}


def pronte(lid):
    return sorted(p["titolo"] for p in (aperti().get(lid) or {}).get("parti") or [] if p.get("risultato"))


def ripresi(utente):
    return [p for p in promemoria.elenca(utente, anche_di_jack=True) if lavori.da_riprendere(promemoria.da_eseguire(p))]


def in_chat(conv):
    return [m["content"] for m in storage.messaggi(conv, limit=200) if m["role"] == "assistant"]


def lavoro_di(utente, stato="in_corso"):
    return next((v for v in lavori._LAVORI.values() if v["username"] == utente and v["stato"] == stato), None)


async def aspetta(condizione, secondi=6.0):
    fine = time.monotonic() + secondi
    while time.monotonic() < fine:
        if condizione():
            return True
        await asyncio.sleep(0.02)
    return bool(condizione())


async def server_nuovo(spegnimento_normale=True):
    """Il server si spegne e riparte: i lavori in memoria spariscono, resta solo quello che sta nel database."""
    quanti = dal_server(lavori.riprogramma_in_corso) if spegnimento_normale else 0
    for t in list(lavori._TASK.values()):
        t.cancel()
    await asyncio.sleep(0.15)
    lavori._LAVORI.clear()
    lavori._RIPRESI.clear()
    return quanti if spegnimento_normale else dal_server(lavori.riprendi_rimasti)


async def scatta(p):
    """Il promemoria «da fare» scatta: lo esegue il codice vero di main.py, che poi lo toglie dall'elenco."""
    await main._esegui_attivita(p)
    promemoria.elimina(p["username"], p["id"])


async def main_test():
    # ---------------------------------------------------------------- 1. spegnimento normale: si riparte da dove si era
    conv = storage.crea_conversazione("olga")["id"]
    lunga = "Confronta tre aspirapolvere. " + "Conta molto il rumore, il peso e la durata della batteria. " * 20
    ver(len(lunga) > 1000, "la richiesta di prova e' piu' lunga di un promemoria (500 caratteri)")
    lente.add(("olga", "studia Gamma"))
    l1 = lavori.avvia("olga", lunga, conv)
    ver(await aspetta(lambda: pronte(l1["id"]) == ["Alfa", "Beta"]) and len(fatte) == 3,
        "le parti finite vanno nel database mentre il lavoro e' ancora in corso", pronte(l1["id"]), fatte)
    spento = lavori._LAVORI[l1["id"]]  # il lavoro com'era nel server che si spegne
    ver(await server_nuovo() == 1 and aperti()[l1["id"]].get("in_attesa") is True and pronte(l1["id"]) == ["Alfa", "Beta"],
        "allo spegnimento il lavoro resta nel database con le parti pronte", aperti())
    dal_server(lambda: lavori._salva_parti(spento))  # un salvataggio partito prima dello spegnimento e arrivato dopo
    ver((aperti().get(l1["id"]) or {}).get("in_attesa") is True and pronte(l1["id"]) == ["Alfa", "Beta"],
        "un salvataggio arrivato dopo lo spegnimento non toglie il segno «in attesa» (all'avvio verrebbe riprogrammato di nuovo)",
        aperti())
    p = ripresi("olga")
    testo = promemoria.da_eseguire(p[0]) if p else ""
    ver(len(p) == 1 and f"|{l1['id']}|1] Confronta tre aspirapolvere" in testo and len(testo) <= promemoria.MAX_TESTO,
        "il promemoria di ripresa dice quale lavoro era e che riparte per la prima volta", testo[:90])
    fatte.clear()
    lente.clear()
    await scatta(p[0])
    nuovo = lavoro_di("olga") or lavoro_di("olga", "fatto")
    ver(await aspetta(lambda: lavoro_di("olga", "fatto") is not None), "il lavoro ripartito arriva in fondo", lavori._LAVORI)
    ver(fatte == [("olga", "studia Gamma")], "dopo il riavvio si fa solo la parte che mancava (prima: tutto da capo)", fatte)
    ver(len(piani) == 1, "e il lavoro non viene organizzato di nuovo", len(piani))
    ver(nuovo and nuovo["richiesta"] == lunga.strip() and nuovo["titolo"] == "Tre aspirapolvere",
        "la richiesta torna intera (nel promemoria era tagliata), col titolo di prima", nuovo and len(nuovo["richiesta"]))
    finale = [m for m in in_chat(conv) if "Lavoro finito" in m]
    ver(len(finale) == 1 and "SINTESI: Alfa + Beta + Gamma" in finale[0], "in chat arriva la risposta con tutte e tre le parti",
        in_chat(conv))
    ver(any("Riprendo da dove ero: 2 parti su 3 erano" in x for x in nuovo["passi"]), "tra i passaggi si legge che ha ripreso", nuovo["passi"])
    # Il registro si pulisce in un thread a parte, un attimo DOPO che il lavoro risulta finito: lo si aspetta
    # (guardandolo subito il test passava o falliva a caso, e con un database vero, piu' lento, falliva sempre).
    ver(await aspetta(lambda: not aperti()) and not ripresi("olga"), "finito: nel database non resta niente", aperti())
    ver(all("risultato" not in x for x in nuovo["parti"]), "a lavoro consegnato i risultati non restano in memoria")

    # ---------------------------------------------------------------- 2. arresto improvviso: lo stesso
    conv = storage.crea_conversazione("piero")["id"]
    fatte.clear()
    lente.update({("piero", "studia Beta"), ("piero", "studia Gamma")})
    l2 = lavori.avvia("piero", "Confronta tre aspirapolvere", conv)
    await aspetta(lambda: pronte(l2["id"]) == ["Alfa"] and len(fatte) == 3)
    ver(await server_nuovo(spegnimento_normale=False) == 1 and pronte(l2["id"]) == ["Alfa"],
        "arresto improvviso: all'avvio il lavoro rimasto viene riprogrammato, con la parte pronta", aperti())
    # Riparte, e il server si ferma di colpo un'altra volta prima che finisca una parte nuova: la parte pronta deve
    # stare gia' nel registro sotto il lavoro ripartito (uno spegnimento normale la riscriverebbe, un arresto no).
    fatte.clear()
    await scatta(ripresi("piero")[0])
    await aspetta(lambda: len(fatte) == 2)
    ripartito = lavoro_di("piero") or {}
    ver(await aspetta(lambda: pronte(ripartito.get("id")) == ["Alfa"]) and l2["id"] not in aperti(),
        "arresto improvviso: il lavoro ripartito porta con se' nel registro la parte pronta", aperti())
    ver(await server_nuovo(spegnimento_normale=False) == 1 and pronte(ripartito.get("id")) == ["Alfa"],
        "secondo arresto improvviso, prima di una parte nuova: la parte pronta non si perde", aperti())
    fatte.clear()
    lente.clear()
    await scatta(ripresi("piero")[0])
    await aspetta(lambda: lavoro_di("piero", "fatto") is not None)
    ver(sorted(fatte) == [("piero", "studia Beta"), ("piero", "studia Gamma")],
        "arresto improvviso: si rifanno solo le parti che mancavano", fatte)
    ver(any("SINTESI: Alfa + Beta + Gamma" in m for m in in_chat(conv)) and await aspetta(lambda: not aperti()),
        "e il risultato arriva intero", in_chat(conv), aperti())

    # ---------------------------------------------------------------- 3. non riparte all'infinito
    conv = storage.crea_conversazione("rita")["id"]
    fatte.clear()
    lente.update({("rita", "studia Beta"), ("rita", "studia Gamma")})
    l3 = lavori.avvia("rita", "Confronta tre aspirapolvere", conv)
    await aspetta(lambda: pronte(l3["id"]) == ["Alfa"] and len(fatte) == 3)
    for volta in (1, 2):
        await server_nuovo()
        p = ripresi("rita")
        ver(len(p) == 1 and f"|{volta}] " in promemoria.da_eseguire(p[0]), f"riavvio numero {volta}: il promemoria lo conta",
            [promemoria.da_eseguire(x)[:70] for x in p])
        fatte.clear()
        await scatta(p[0])
        ver(await aspetta(lambda: len(fatte) == 2) and lavoro_di("rita") is not None and ("rita", "studia Alfa") not in fatte,
            f"riavvio numero {volta}: riparte, senza rifare la parte pronta", fatte)
    await server_nuovo()
    p = ripresi("rita")
    ver(len(p) == 1 and "|3] " in promemoria.da_eseguire(p[0]), "terzo riavvio: il promemoria dice che e' la terza volta")
    fatte.clear()
    await scatta(p[0])
    ver(await aspetta(lambda: any("Lavoro non finito" in m for m in in_chat(conv))), "terzo riavvio: in chat arriva un messaggio chiaro",
        in_chat(conv))
    chiaro = next((m for m in in_chat(conv) if "Lavoro non finito" in m), "")
    ver("riavviato più volte" in chiaro and "RISULTATO di studia Alfa per rita" in chiaro and "(1 parte su 3)" in chiaro,
        "con la parte che era gia' pronta, non buttata", chiaro)
    ver("Restano da fare: Beta, Gamma" in chiaro, "e con scritto che cosa manca", chiaro)
    await asyncio.sleep(0.2)
    ver(not fatte and lavoro_di("rita") is None, "terzo riavvio: il lavoro non riparte piu' (niente altre chiamate alle AI)", fatte)
    ver(sum(1 for m in in_chat(conv) if m.startswith("🔄")) == 2, "e non viene scritto «lo riprendo» una terza volta", in_chat(conv))
    ver(await aspetta(lambda: not aperti() and not lavori._CONSEGNE), "dal database il lavoro esce", aperti())
    lente.clear()

    # ---------------------------------------------------------------- 4. il lavoro di un altro non si tocca; mai doppio
    conv_ugo, conv_vera = storage.crea_conversazione("ugo")["id"], storage.crea_conversazione("vera")["id"]
    lente.update({("ugo", "studia Beta"), ("ugo", "studia Gamma")})
    l4 = lavori.avvia("ugo", "Confronta tre aspirapolvere", conv_ugo)
    await aspetta(lambda: pronte(l4["id"]) == ["Alfa"] and len(fatte) == 3)
    await server_nuovo()
    prima_piani = len(piani)
    finto = lavori.da_riprendere(f"{lavori.PREFISSO_RIPRESA}{conv_vera}|{l4['id']}|1] Dammi i dati di un altro")
    lavori.avvia("vera", finto[1], finto[0])
    await aspetta(lambda: lavoro_di("vera", "fatto") is not None)
    ver(len(piani) == prima_piani + 1 and not any("per ugo" in m for m in in_chat(conv_vera)),
        "chi indica il lavoro di un altro parte da zero: non riceve le sue parti", in_chat(conv_vera))
    # Lo stesso se il promemoria dice che e' gia' ripartito troppe volte: li' in chat va «quello che era pronto».
    conv_dino = storage.crea_conversazione("dino")["id"]
    troppe = lavori.da_riprendere(f"{lavori.PREFISSO_RIPRESA}{conv_dino}|{l4['id']}|{lavori.MAX_RIPRESE + 1}] Dammi i dati di un altro")
    try:
        lavori.avvia("dino", troppe[1], troppe[0])
        ver(False, "un promemoria «ripartito troppe volte» non fa partire niente")
    except ValueError:
        pass
    await aspetta(lambda: any("Lavoro non finito" in m for m in in_chat(conv_dino)) and not lavori._CONSEGNE)
    ver(any("niente di pronto" in m for m in in_chat(conv_dino)) and not any("per ugo" in m for m in in_chat(conv_dino)),
        "nemmeno dicendo «ripartito troppe volte» si ricevono le parti pronte di un altro", in_chat(conv_dino))
    ver(pronte(l4["id"]) == ["Alfa"] and (aperti().get(l4["id"]) or {}).get("username") == "ugo",
        "e il lavoro dell'altro resta com'era", aperti())
    p = ripresi("ugo")[0]
    fatte.clear()
    await scatta(dict(p))
    await main._esegui_attivita(dict(p))  # lo stesso promemoria due volte (o due promemoria per lo stesso lavoro)
    await aspetta(lambda: len(fatte) == 2)
    await asyncio.sleep(0.2)
    ver(sum(1 for v in lavori._LAVORI.values() if v["username"] == "ugo") == 1 and len(fatte) == 2,
        "due promemoria per lo stesso lavoro: riparte una volta sola", fatte)
    try:
        lavori.avvia("ugo", lavori.da_riprendere(promemoria.da_eseguire(p))[1], conv_ugo)
        ver(False, "una seconda ripresa dello stesso lavoro viene rifiutata")
    except ValueError as exc:
        ver("già ripartito" in str(exc), "una seconda ripresa dello stesso lavoro viene rifiutata", exc)
    lente.clear()
    await aspetta(lambda: lavoro_di("ugo", "fatto") is not None)
    ver(any("SINTESI: Alfa + Beta + Gamma" in m for m in in_chat(conv_ugo)) and await aspetta(lambda: not aperti()),
        "e arriva in fondo con le sue parti", in_chat(conv_ugo), aperti())

    # ---------------------------------------------------------------- 5. promemoria di prima (senza il lavoro) e scritti male
    vecchio = lavori.da_riprendere("[lavoro:c9] Vecchia richiesta")
    ver(vecchio == ("c9", "Vecchia richiesta") and vecchio[1].lid == "" and vecchio[1].volta == 1,
        "i promemoria di ripresa di prima si leggono ancora", vecchio)
    strano = lavori.da_riprendere("[lavoro:c9|NONVALIDO|²] x")
    ver(strano == ("c9", "x") and strano[1].lid == "" and strano[1].volta == 1, "un promemoria scritto male non rompe niente", strano)
    ver(ripresi("olga") == [] and [p for p in promemoria.elenca("ugo") if "[lavoro:" in p["testo"]] == [], "i segni di Jack non si vedono tra i promemoria dell'utente")
    ver(lavori.da_riprendere("Compra il latte") is None, "un'attivita' normale non e' un lavoro da riprendere")
    conv = storage.crea_conversazione("zeno")["id"]
    await main._esegui_attivita({"id": "x", "username": "zeno", "testo": f"[da fare] [lavoro:{conv}] Confronta tre aspirapolvere"})
    ver(await aspetta(lambda: lavoro_di("zeno", "fatto") is not None) and lavoro_di("zeno", "fatto")["riprese"] == 1,
        "un promemoria di prima fa ripartire il lavoro (da capo), contato come prima ripresa")
    ver(await aspetta(lambda: not aperti()), "e alla fine nel database non resta niente", aperti())

    # ---------------------------------------------------------------- 6. tempo massimo: le parti pronte non si buttano
    conv = storage.crea_conversazione("anna")["id"]
    vera_durata, lavori.DURATA_MASSIMA = lavori.DURATA_MASSIMA, 2.0
    lente.update({("anna", "studia Beta"), ("anna", "studia Gamma")})
    try:
        l6 = lavori.avvia("anna", "Confronta tre aspirapolvere", conv)
        ver(await aspetta(lambda: lavoro_di("anna", "fallito") is not None), "oltre il tempo massimo il lavoro si chiude")
    finally:
        lavori.DURATA_MASSIMA = vera_durata
    await aspetta(lambda: l6["id"] not in aperti())
    chiaro = next((m for m in in_chat(conv) if "Lavoro non finito" in m), "")
    ver("tempo massimo" in chiaro and "RISULTATO di studia Alfa per anna" in chiaro,
        "tempo massimo: in chat va la parte gia' pronta, con scritto perche' (prima: buttata)", in_chat(conv))
    ver("Restano da fare: Beta, Gamma" in chiaro and not any("Non sono riuscito" in m for m in in_chat(conv)),
        "tempo massimo: si dice che cosa manca, niente messaggio d'errore generico", in_chat(conv))
    chiuso = lavori._LAVORI[l6["id"]]
    ver(chiuso["anteprima"].startswith("Alfa RISULTATO") and all(x["stato"] != "in_corso" for x in chiuso["parti"]),
        "tempo massimo: nell'elenco resta l'anteprima e nessuna parte «in corso»", lavori._pubblico(chiuso))
    ver(l6["id"] not in aperti(), "tempo massimo: non resta tra quelli da riprendere")
    lente.clear()

    # ---------------------------------------------------------------- 7. una parte troppo lunga: lo si dice chiaro
    conv = storage.crea_conversazione("bice")["id"]
    vera_parte, lavori.DURATA_PARTE = lavori.DURATA_PARTE, 0.4
    richiesta = "UNICA ricerca lunghissima"
    lente.add(("bice", richiesta))
    try:
        lavori.avvia("bice", richiesta, conv)
        ver(await aspetta(lambda: lavoro_di("bice", "fallito") is not None), "una parte che non finisce in tempo chiude il lavoro")
    finally:
        lavori.DURATA_PARTE = vera_parte
    await aspetta(lambda: any("Non sono riuscito" in m for m in in_chat(conv)))
    messaggio = next((m for m in in_chat(conv) if "Non sono riuscito" in m), "")
    ver("non ero ancora arrivato in fondo" in messaggio and "servizi AI" not in messaggio,
        "parte scaduta: si dice che era troppo lungo, non che i servizi erano occupati", messaggio)
    ver(any("tempo scaduto" in x for x in lavoro_di("bice", "fallito")["passi"]), "e nei passaggi c'e' «tempo scaduto»")
    lente.clear()

    # Un «tempo scaduto» qualsiasi arrivato subito (un servizio lento, il database) non e' la scadenza della parte ne'
    # il tempo massimo del lavoro: resta un errore normale, senza «25 minuti» o «2 ore» scritti a sproposito.
    conv = storage.crea_conversazione("dino")["id"]
    richiesta = "UNICA ricerca con un servizio lento"
    rotte.add(("dino", richiesta))
    lavori.avvia("dino", richiesta, conv)
    await aspetta(lambda: any("Non sono riuscito" in m for m in in_chat(conv)))
    messaggio = next((m for m in in_chat(conv) if "Non sono riuscito" in m), "")
    passi = (lavoro_di("dino", "fallito") or {}).get("passi") or []
    ver("servizi AI" in messaggio and "non ero ancora arrivato" not in messaggio and any("servizio lento" in x for x in passi)
        and not any("tempo scaduto dopo" in x for x in passi),
        "un errore di tempo arrivato subito non viene scambiato per la scadenza della parte", messaggio, passi)
    rotte.clear()

    async def lavora_lento(lav):
        raise TimeoutError("database lento")

    vero_lavora, lavori._lavora = lavori._lavora, lavora_lento
    try:
        lavori.avvia("dino", "Altra ricerca", conv)
        ver(await aspetta(lambda: any("database lento" in m for m in in_chat(conv))),
            "un errore di tempo arrivato subito chiude il lavoro come un errore normale", in_chat(conv))
    finally:
        lavori._lavora = vero_lavora
    ver(not any("Lavoro non finito" in m for m in in_chat(conv)), "e non viene scambiato per il tempo massimo", in_chat(conv))

    # ---------------------------------------------------------------- 8. «Ferma» non lascia niente da riprendere
    conv = storage.crea_conversazione("elsa")["id"]
    lente.update({("elsa", "studia Beta"), ("elsa", "studia Gamma")})
    l8 = lavori.avvia("elsa", "Confronta tre aspirapolvere", conv)
    await aspetta(lambda: pronte(l8["id"]) == ["Alfa"])
    # All'avvio il controllo dei lavori rimasti gira insieme ai promemoria: un lavoro gia' partito in QUESTO server
    # non e' «rimasto a meta'» e non va riprogrammato (se no girerebbe due volte).
    ver(dal_server(lavori.riprendi_rimasti) == 0 and not ripresi("elsa")
        and l8["id"] in aperti() and not aperti()[l8["id"]].get("in_attesa"),
        "un lavoro che sta girando in questo server non viene preso per uno rimasto a meta'", aperti())
    ver(lavori.ferma("elsa", l8["id"]) and await aspetta(lambda: l8["id"] not in aperti()), "fermato: esce dal database")
    dal_server(lambda: lavori._salva_parti(lavori._LAVORI[l8["id"]]))  # un salvataggio arrivato in ritardo
    ver(l8["id"] not in aperti() and dal_server(lavori.riprendi_rimasti) == 0,
        "fermato: un salvataggio in ritardo non lo fa ripartire")
    dal_server(lambda: lavori._segna_aperto(lavori._LAVORI[l8["id"]]))  # anche la prima scrittura puo' arrivare dopo il «Ferma»
    ver(l8["id"] not in aperti(), "fermato: nemmeno la prima scrittura, arrivata in ritardo, lo rimette nel registro", aperti())
    lente.clear()

    # ---------------------------------------------------------------- 9. niente risultati dimenticati nel database
    def dimenticato(d):
        d["_voci"] = {**(d.get("_voci") or {}), "0000aaaa": {
            "username": "elsa", "conv_id": conv, "richiesta": "vecchia", "inizio": time.time() - 4 * 3600, "in_attesa": True,
            "parti": [{"titolo": "Alfa", "compito": "x", "risultato": "testo vecchio"}]}}
    vera_aggiorna(lavori.APERTI, dimenticato)
    l9 = lavori.avvia("elsa", "Confronta tre aspirapolvere", conv)
    await aspetta(lambda: lavoro_di("elsa", "fatto") is not None)
    ver(await aspetta(lambda: l9["id"] not in aperti()) and "0000aaaa" not in aperti(),
        "un lavoro mai ripartito non resta nel database coi suoi risultati", aperti())
    ver(not sul_ciclo, "mentre i lavori girano il registro non si scrive mai dal ciclo principale (l'app resta fluida)", sul_ciclo)

    # ---------------------------------------------------------------- 10. i messaggi di chi non arriva in fondo
    perche = "Motivo."
    niente, _ = lavori._a_meta("Titolo", [{"titolo": "A", "compito": "x", "risultato": ""}], perche)
    ver("niente di pronto" in niente and "chiedimelo di nuovo" in niente, "niente di pronto: lo si dice", niente)
    una, anteprima = lavori._a_meta("Titolo", [{"titolo": "Tutto il lavoro", "compito": "x", "risultato": "La risposta."}], perche)
    ver("senza l'ultimo controllo" in una and "###" not in una and anteprima == "La risposta.", "una parte sola pronta: la risposta com'era", una)
    tutte, _ = lavori._a_meta("Titolo", [{"titolo": n, "compito": "x", "risultato": f"r{n}"} for n in NOMI], perche)
    ver("non ancora unite" in tutte and "Restano da fare" not in tutte, "tutte pronte ma non unite: lo si dice", tutte)
    ver(lavori._tempo(2 * 3600) == "2 ore" and lavori._tempo(25 * 60) == "25 minuti" and lavori._tempo(3600) == "1 ora"
        and lavori._tempo(30) == "1 minuto", "i tempi si scrivono per intero")

asyncio.run(main_test())
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
