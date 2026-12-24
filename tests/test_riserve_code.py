"""Jack Code con le AI di riserva (24/12/2026): ricevono sempre gli strumenti per leggere e scrivere i file, le istruzioni di Jack
Code e l'elenco dei file, e la richiesta resta abbastanza piccola da essere accettata. Prima, su 80 richieste tipiche, gli strumenti
mancavano 76 volte: con le AI principali finite Jack Code non creava piu' niente. Le richieste sono quelle vere di chat_completion;
nessuna AI, niente rete."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", MISTRAL_API_KEY="", OPENROUTER_API_KEY="", ANTHROPIC_API_KEY="", RENDER_EXTERNAL_URL="", SITE_URL="", JACK_PERSONALE="", PIANI_ASSEGNATI="lia:plus")
import atexit
import shutil
import sys
CARTELLA = RADICE / "tests" / f"_prova_pc_riserve{os.getpid()}"   # non tra i temporanei: su Windows sono una cartella di sistema
os.environ["JACK_PC_DATI"] = str(CARTELLA / "dati_pc")
atexit.register(shutil.rmtree, CARTELLA, ignore_errors=True)
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import json

from app import ai_router, codice, collegamento_pc, config, pc_strumenti, quote_ai, richieste_leggere, storage, users

assert not config.SUPABASE_URL
ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


# La riserva buona accetta 8.000 pezzi al minuto, circa 3,4 caratteri l'uno (misurato il 24/12/2026): oltre rifiuta tutto.
TETTO = 27_000
PROGRAMMA = "".join(f"def funzione_{i}(nome):\n    return nome * {i}\n\n" for i in range(45))   # 135 righe
users.registra("lia", "lia@prova.it", "UnaPasswordLunga5", confermata=True)
progetto = storage.crea_progetto("lia", "Rubrica", "", "codice")["id"]
codice.scrivi("lia", progetto, "rubrica.py", PROGRAMMA)
LAVORO = CARTELLA / "progetto"
LAVORO.mkdir(parents=True)
(LAVORO / "rubrica.py").write_text(PROGRAMMA, encoding="utf-8")


async def pc_finto(utente, pc, azione, argomenti=None, attesa=0):
    """Il PC collegato: guarda e legge davvero, ma solo nella cartella di prova."""
    if azione in {"schema", "info", "elenca", "leggi"}:
        return await asyncio.to_thread(pc_strumenti.esegui, azione, dict(argomenti or {}))
    return {"ok": False, "errore": "spento nella prova"}
collegamento_pc.chiedi = pc_finto
DOVE = {"online": {"progetto_codice": progetto},
        "sul PC": {"luogo_pc": {"pc": "p1", "pc_nome": "PC di prova", "cartella": str(LAVORO)}, "modo_code": "accetta"}}
LEGGE = {"online": "leggi_file_progetto", "sul PC": "leggi_file"}
SERVONO = {"online": {"leggi_file_progetto", "scrivi_file_progetto", "modifica_file_progetto", "elimina_file_progetto"},
           "sul PC": {"leggi_file", "scrivi_file", "modifica_file", "esegui_comando"}}


def vera(dove, frase, legge=False):
    """L'ultima richiesta che parte davvero per questa frase; legge: dopo che un'AI ha aperto rubrica.py."""
    viste = []

    async def finta(messages, model, tools=None, **k):
        viste.append(([dict(m) for m in messages], tools))
        if legge and len(viste) == 1:
            return {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [{"id": "l1", "type": "function", "function": {
                "name": LEGGE[dove], "arguments": '{"percorso": "rubrica.py"}'}}]}}]}
        return {"choices": [{"message": {"role": "assistant", "content": "ok"}}]}
    ai_router._chiama_con_riserve = finta
    asyncio.run(ai_router.chat_completion([], frase, username="lia", conv_id_corrente=f"c-{dove}-{len(frase)}", **DOVE[dove]))
    return viste[1 if legge else 0]


def nomi(tools):
    return {t["function"]["name"] for t in tools or []}


def con(frase, messages, tools):
    """La stessa richiesta con un'altra frase al posto dell'ultima: per provarne tante in fretta."""
    messages = [*messages[:-1], {**messages[-1], "content": frase}]
    return ai_router.richiesta_per_riserve(messages, tools)


FRASI = ["Fammi un gioco del tris in HTML", "Aggiungi un pulsante per cancellare tutto", "Traduci i messaggi in inglese", "Metti i commenti al codice", "Fai una calcolatrice", "Correggi l'errore che c'è nel programma",
         "Crea un sito per la mia pizzeria con menu e contatti", "Spezza il file in due moduli", "Aggiungi l'esportazione in CSV", "Converti questo progetto in TypeScript", "Scrivi una funzione che controlla il codice fiscale",
         "Crea una lista della spesa che si salva da sola", "Quando clicco il pulsante non succede niente", "Metti il gioco a tutto schermo", "Fai la schermata iniziale", "Mostra un messaggio di errore se il nome è vuoto", "Lancia i test", "Apri il file rubrica.py"]
# Strumenti delle chat normali e del PC che quelle parole si tiravano dietro («aggiungi» il registro delle spese, «sito» il browser).
ESTRANEI = {"registra_nel_registro", "leggi_registro", "elimina_dal_registro", "elimina_chat", "pubblica_app", "app_online", "crea_file", "crea_presentazione", "prezzo_finanziario",
            "pc_browser_apri", "pc_passi", "pc_messaggio", "pc_foto_schermo", "pc_salva_disegni", "pc_apri"}
CHIARE = {"online": [("mettilo online", "pubblica_app"), ("pubblica il gioco", "pubblica_app"), ("dammi un link da mandare agli amici", "pubblica_app"), ("fammi un PDF con le istruzioni", "crea_file"), ("ricordami domani alle 8 di finirlo", "crea_promemoria"),
                     ("metti l'immagine di una pizza nella pagina", "genera_immagine"), ("elimina le chat vecchie", "elimina_chat"), ("segna 20 euro di benzina", "registra_nel_registro"), ("ricordati che uso il tema scuro", "ricorda_informazione"),
                     ("che tempo fa a Roma?", "meteo"), ("leggi https://esempio.it/pagina", "leggi_pagina_web"), ("cerca le novità di Python", "ricerca_web")],
          "sul PC": [("cancella il file vecchio.py", "elimina_file"), ("torna a com'era prima", "ripristina_file"), ("annulla l'ultima modifica", "ripristina_file"), ("cerca dove si usa la funzione salva", "cerca_nel_codice"),
                     ("trova il file delle impostazioni", "cerca_file"), ("cosa c'è nella cartella download?", "elenca_cartella"), ("chiudi whatsapp", "pc_chiudi"), ("apri Spotify", "pc_apri"), ("manda un messaggio a Giulia", "pc_messaggio"), ("scrivi a Marco che arrivo tardi", "pc_messaggio"),
                     ("vai sul sito delle poste e compila il modulo", "pc_browser_scrivi"), ("alza il volume", "pc_impostazioni"), ("clicca su OK", "pc_clicca_elemento"), ("ricopia questa foto in Paint", "pc_disegna_foto"), ("mettilo online", "pubblica_app")]}

for dove in DOVE:
    # 1. Le richieste vere: strumenti, istruzioni di Jack Code, elenco dei file, grandezza --------------------------------
    messages, tools = vera(dove, "Fammi un gioco del tris in HTML")
    m2, t2 = ai_router.richiesta_per_riserve(messages, tools)
    sistema = m2[0]["content"]
    chk(f"{dove}: una riserva puo' leggere, scrivere e modificare i file", SERVONO[dove] <= nomi(t2), nomi(t2))
    chk(f"{dove}: sa di essere in Jack Code e vede i file che ci sono", any(x in sistema for x in richieste_leggere._ISTRUZIONI_DI_CODE) and "rubrica.py" in sistema, sistema[-700:])
    chk(f"{dove}: restano chi e' Jack, la regola di non mentire e la nota onesta", all(x in sistema for x in ("Ti chiami Jack", "NON MENTIRE MAI", "non fingere mai di averlo fatto")))
    chk(f"{dove}: via quello che qui non serve (novita' dell'app, prezzi, finanza)", not any(x in sistema for x in ("FINANZA.", "PIANI E JACK CODE", "PIN DI WINDOWS (", "PICCOLE COSE (")), len(sistema))
    chk(f"{dove}: i messaggi veri non si toccano", "FINANZA." in messages[0]["content"] and "PIANI E JACK CODE" in messages[0]["content"])
    grandezze = [quote_ai.dimensione(m2, t2)]
    letta, tools2 = vera(dove, "Riscrivi rubrica.py più ordinato", legge=True)
    m3, t3 = ai_router.richiesta_per_riserve(letta, tools2)
    chk(f"{dove}: letto un file di 135 righe, ce l'ha davanti e puo' riscriverlo", SERVONO[dove] <= nomi(t3) and "funzione_44" in json.dumps(m3), nomi(t3))
    grandezze.append(quote_ai.dimensione(m3, t3))
    nota = {"role": "user", "content": "PROBLEMA (nota automatica dell'app, non dell'utente): modifica_file non e' riuscito. Ragiona: il percorso e' giusto? Apri il sito, "
            "manda un messaggio, chiudi la finestra, registra la spesa: scegli la mossa piu' sensata e controlla lo schermo."}
    m4, t4 = ai_router.richiesta_per_riserve([*letta, nota], tools2)
    chk(f"{dove}: dopo un passo andato male le parole della nota non portano altri strumenti, ma la nota arriva", nomi(t4) == nomi(t3) and m4[-1] == nota, nomi(t4) - nomi(t3))

    # 2. Tante frasi: gli strumenti dei file ci sono sempre, gli estranei no -----------------------------------------------
    senza, di_troppo = [], []
    for frase in FRASI:
        m, t = con(frase, messages, tools)
        grandezze.append(quote_ai.dimensione(m, t))
        if not SERVONO[dove] <= nomi(t):
            senza.append(frase)
        if ESTRANEI & nomi(t):
            di_troppo.append((frase, ESTRANEI & nomi(t)))
    chk(f"{dove}: gli strumenti dei file ci sono con ognuna delle {len(FRASI)} frasi", not senza, senza)
    chk(f"{dove}: «aggiungi», «sito», «messaggi» parlano del programma, non degli altri strumenti", not di_troppo, di_troppo)
    chk(f"{dove}: la richiesta piu' grande sta nel limite della riserva buona ({max(grandezze)} caratteri su {TETTO})", max(grandezze) < TETTO, grandezze)

    # 3. Le richieste chiare hanno i loro strumenti, e un saluto nessuno -----------------------------------------------------
    mancano = [(f, voluto) for f, voluto in CHIARE[dove] if voluto not in nomi(con(f, messages, tools)[1])]
    chk(f"{dove}: ognuna delle {len(CHIARE[dove])} richieste chiare ha il suo strumento", not mancano, mancano)
    chk(f"{dove}: un saluto non si porta dietro strumenti", not con("ciao", messages, tools)[1], nomi(con("ciao", messages, tools)[1]))

# 4. Delle regole di Jack Code restano solo i punti che si possono seguire --------------------------------------------------
messages, tools = vera("sul PC", "Fai una calcolatrice")
regole = lambda frase: con(frase, messages, tools)[0][0]["content"]  # noqa: E731
chk("sul PC: i punti sul mouse arrivano solo con gli strumenti per usarlo", "Usare il computer (strumenti pc_*)" not in regole("Fai una calcolatrice") and "Usare il computer (strumenti pc_*)" in regole("clicca su OK nella finestra"))
chk("sul PC: resta «prova i programmi davvero prima di dire che funzionano»", "Prova i programmi DAVVERO" in regole("Fai una calcolatrice"))
messages, tools = vera("online", "cosa sai fare?")
chk("se la domanda e' su Jack, la guida resta", "COSA SAI FARE" in ai_router.richiesta_per_riserve(messages, tools)[0][0]["content"])

# 5. Le chat normali non cambiano: li' «aggiungi» puo' essere una spesa e «file» un documento ---------------------------------
normali = [t for t in ai_router.TOOLS]
in_chat = lambda frase: nomi(richieste_leggere._strumenti_per_riserve([{"role": "user", "content": frase}], normali))  # noqa: E731
chk("in chat «aggiungi 20 alla lista» trova il registro, «fammi un file» il documento, «un gioco» il sito",
    "registra_nel_registro" in in_chat("aggiungi 20 alla lista") and "crea_file" in in_chat("fammi un file con le ricette") and "pubblica_app" in in_chat("fammi un gioco"))
chk("…e lo strumento dei programmi non compare", not richieste_leggere.in_jack_code(normali))
NOVITA = "PROVA DI UNA NOVITA' (20/12): si tocca il pulsante blu."
testo = "Ti chiami Jack.\n\nFINANZA. Sulla finanza sii preciso.\n\n" + NOVITA
tutti = nomi(normali)
chk("…e con un allegato in una chat normale le istruzioni restano quelle di sempre", "leggi_allegato" in tutti and
    richieste_leggere._istruzioni_per_riserve(testo, {"leggi_allegato", "ricerca_web"}, tutti, "riassumi questo") == testo)
chk("…mentre in Jack Code quel posto serve ai file", NOVITA not in richieste_leggere._istruzioni_per_riserve(testo, {"scrivi_file"}, {*tutti, "scrivi_file"}, "fai un gioco"))

print("\ntutto ok" if ok else "\nQualcosa non va")
sys.exit(0 if ok else 1)
