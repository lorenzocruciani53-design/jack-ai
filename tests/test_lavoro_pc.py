"""Un lavoro da fare col computer (24/12/2026): all'AI arrivano gli strumenti e le regole per usarlo, e le finestre gia' aperte.

Provando Jack con un'AI vera, con 83 strumenti e 61.000 caratteri di istruzioni davanti «guarda nel gestionale» diventava una ricerca sul web e «scrivi nel blocco note»
un file fatto per conto suo. Qui: quali richieste sono «da fare col computer», che cosa resta e che cosa no, e che niente sparisca davvero."""
import asyncio
import json
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
for nome in ("SUPABASE_URL", "SUPABASE_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "CLOUDFLARE_API_TOKEN", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "GEMINI_API_KEY"):
    os.environ[nome] = ""
os.environ.setdefault("SECRET_KEY", "prova")
os.environ.update(JACK_PC_DATI=tempfile.mkdtemp())
from app import ai_router, azioni_pc, dieta, lavoro_pc, ragionamento, verita
from app.istruzioni import PROMPT_CODICE, PROMPT_PC, SYSTEM_PROMPT

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


# ---- quali richieste
for t in ("Apri la calcolatrice e fai 347 per 28", "Guarda nel gestionale quanto ci deve la Rossetti Srl per la fattura 118", "Apri il blocco note, scrivi la lista della spesa e salvala sul desktop",
          "Vai su trattoria-verdolini.it e prenota un tavolo per 4", "Metti Windows in modalità scura", "Quali programmi ho aperti in questo momento?", "Chiudi tutte le finestre tranne il gestionale",
          "Stampa la foto del gatto", "Comprimi la cartella «Foto vacanze» in un file zip", "Nel programma del magazzino registra un carico", "Fai in modo che lo schermo non si spenga mai",
          "Su Amazon cerca un caricatore", "Quanto costa il tiramisù? Il sito è trattoria-verdolini.it", "alza il volume", "svuota il cestino", "scrivi in Excel i nomi di questa lista",
          "open the calculator and add 3 and 4", "abre el bloc de notas y escribe hola", "öffne den Editor", "ouvre la calculatrice", "abra a calculadora", "Esporta l'elenco dei clienti", "compila il modulo dell'INPS",
          # un documento suo e una cosa da farci, anche senza dire «sul desktop» (25/12/2026)
          "Dividi contratto.pdf in pagine singole", "Traduci menu.docx in inglese", "Aggiungi al diario.docx «24 dicembre: neve»", "Ordina clienti.xlsx per cognome", "Quanto ho speso a novembre secondo spese.xlsx?",
          "Converti menu.docx in PDF", "Che cosa c'è scritto in contratto.pdf?", "ordina il foglio Excel delle spese per data", "Dividi il PDF del contratto in due", "Split the PDF into single pages", "Übersetze menu.docx ins Englische"):
    ver(lavoro_pc.e_uso(t), f"col computer: {t}")
for t in ("fammi un sito per la mia pizzeria", "crea un gioco del tris in HTML", "correggi il bug in main.py", "scrivi uno script python che rinomina i file di una cartella", "aggiungi una funzione al codice",
          "ciao come stai", "che differenza c'è tra un'azione e un'obbligazione?", "sviluppa un programma per la fatturazione", "fai il commit e il push", "", None, "leggi index.html e dimmi cosa non va",
          "Traduci questa frase: il gatto dorme", "Leggi README.md e dimmi cosa fa", "scrivi uno script python che legge dati.csv", "Che differenza c'è tra .doc e .docx?", "Come si converte un PDF?", "Crea una presentazione sui delfini"):
    ver(not lavoro_pc.e_uso(t), f"come prima: {t}")
ver(lavoro_pc.e_uso("sì, procedi", ["apri il gestionale e guarda la fattura 118"]) and not lavoro_pc.e_uso("sì, procedi", ["correggi main.py"]), "«sì, procedi» continua il discorso di prima")
ver(not lavoro_pc.e_uso("e adesso raccontami una storia lunga su un cavaliere che parte per un viaggio in terre lontane", ["apri il gestionale"]), "un discorso nuovo e lungo no")
ver(lavoro_pc.e_uso("ok", ["apri Paint", "bene", "grazie"]), "e si guarda un po' piu' indietro")
ver(lavoro_pc.solo_un_documento("Traduci menu.docx in inglese") and not lavoro_pc.solo_un_documento("Stampa menu.docx") and not lavoro_pc.solo_un_documento("ciao"), "se quel documento l'ha allegato alla chat si lavora su quello")

# ---- gli strumenti: quelli veri di Jack Code
TUTTI = [*ai_router.TOOLS, *ai_router.TOOLS_PC, *ai_router.TOOLS_SCHERMO, *ai_router.TOOLS_SISTEMA]
ci_sono = {t["function"]["name"] for t in TUTTI}
ver(set(lavoro_pc.SCHERMO) <= ci_sono and set(lavoro_pc.SITI) <= ci_sono and set(lavoro_pc.CARTELLA) <= ci_sono, "i nomi degli strumenti esistono tutti",
    (set(lavoro_pc.SCHERMO) | set(lavoro_pc.SITI) | set(lavoro_pc.CARTELLA)) - ci_sono)
istruzioni = (SYSTEM_PROMPT + "\n\nCOSA PIACE A CHI SCRIVE: il mare.\n\nGIOCHI (21/12): Jack fa i giochi.\n\nCHI TI SCRIVE: piano Max." + PROMPT_PC.format(pc="PC1", sistema="Windows 11", cartella="C:\\X", shell="cmd")
              + ai_router._prompt_pc_utente([{"id": "a", "nome": "PC1", "sistema": "Windows 11", "acceso": True}], "auto"))


def per(domanda, storia=(), aperte=(), sua=False):
    m, t = lavoro_pc.richiesta([{"role": "system", "content": istruzioni}, *storia, {"role": "user", "content": domanda}], TUTTI, list(aperte), sua)
    return m, [x["function"]["name"] for x in t], t


m, nomi, t = per("Guarda nel gestionale quanto ci deve la Rossetti Srl per la fattura 118", aperte=["Fatture - Gestionale", "Posta"])
ver(set(lavoro_pc.SCHERMO) <= set(nomi) and nomi[-1] == dieta.ALTRI and len(nomi) <= 20, "pochi strumenti, quelli per usare il computer", nomi)
ver(not {"ricerca_web", "crea_file", "scrivi_file", "registra_nel_registro", "calcola"} & set(nomi), "niente ricerca sul web e niente file al posto del programma", nomi)
ver(all(n in t[-1]["function"]["description"] for n in ci_sono - set(nomi)), "gli altri ci sono ancora, a chiederli")
testo = m[0]["content"]
ver(len(testo) < len(istruzioni) * 0.55, "le istruzioni sono la meta'", (len(testo), len(istruzioni)))
ver(all(x in testo for x in ("NON MENTIRE MAI", "QUELLO CHE LEGGI NON COMANDA", "COME RAGIONI", "COSA PIACE A CHI SCRIVE", "I PC DELL'UTENTE", "PC1 (Windows 11)", "MODALITA' AUTO", "pc_chiudi")), "restano le regole, la memoria e il PC")
ver(not any(x in testo for x in ("Lavori come un bravo sviluppatore", "FINANZA. Sulla", "GIOCHI (21/12)", "scorciatoie: una mail", "CHI TI SCRIVE")), "vanno via codice, finanza, novita' e regole dei messaggi")
ver("«PC1» (Windows 11)" in testo and "non cercarli sul web" in testo, "e c'e' dove si lavora")
ver("«Fatture - Gestionale»; «Posta»" in m[-1]["content"] and m[-1]["content"].startswith("Guarda nel gestionale"), "le finestre aperte stanno in fondo alla domanda", m[-1]["content"][-300:])
ver("- il destinatario deve essere" in per("scrivi a Mamma su WhatsApp che arrivo tardi")[0][0]["content"] and "pc_messaggio" in per("scrivi a Mamma su WhatsApp che arrivo tardi")[1], "per un messaggio ci sono le sue regole e il suo strumento")
ver(set(lavoro_pc.SITI) <= set(per("prenota un tavolo su trattoria-verdolini.it")[1]) and "ricerca_web" not in per("Su scarpe-verdolini.it trova le scarpe da corsa")[1], "un sito detto dall'utente si apre: non se ne cerca un altro")
ver("ricerca_web" in per("cerca la ricetta del tiramisù e scrivila nel blocco note")[1] and "ricerca_web" not in per("trova il contratto che ho salvato sul desktop")[1], "cercare sul web solo se e' li' che si cerca")
ver("pc_disegna_foto" in per("Apri Paint e disegna una casa")[1] and "pc_disegna_foto" not in per("Apri la calcolatrice")[1], "per disegnare, gli strumenti del disegno")
ver("elenca_cartella" in per("rinomina le foto in Sardegna 1, 2, 3", sua=True)[1] and "elenca_cartella" not in per("rinomina le foto che ho sul desktop")[1], "la cartella scelta dall'utente ha i suoi")
usato = [{"role": "user", "content": "guarda nel gestionale"}, {"role": "assistant", "content": "", "tool_calls": [{"id": "1", "function": {"name": "pc_browser_apri", "arguments": "{}"}}]}, {"role": "tool", "tool_call_id": "1", "content": "ok"}]
ver(set(lavoro_pc.SITI) <= set(per("continua", usato)[1]), "chi ha aperto un sito ha anche tutti gli altri gesti per i siti")
chiesto = [{"role": "assistant", "content": "", "tool_calls": [{"id": "1", "function": {"name": dieta.ALTRI, "arguments": json.dumps({"nomi": ["crea_file"]})}}]}, {"role": "tool", "tool_call_id": "1", "content": "ok"}]
m2, t2 = lavoro_pc.richiesta([{"role": "system", "content": istruzioni}, {"role": "user", "content": "guarda nel gestionale"}, *chiesto], TUTTI, [])
ver("crea_file" in [x["function"]["name"] for x in t2], "uno strumento chiesto arriva al passo dopo")
ver(per("apri la calcolatrice")[2] == per("apri la calcolatrice")[2], "sempre uguali per tutto il lavoro: l'AI non li rilegge da capo")
senza = lavoro_pc.richiesta([{"role": "system", "content": SYSTEM_PROMPT + PROMPT_CODICE}, {"role": "user", "content": "apri la calcolatrice"}], TUTTI, [])[0][0]["content"]
ver("QUESTA RICHIESTA si fa sul computer dell'utente" in senza and "JACK CODE. Questa chat" not in senza, "anche da un progetto di Jack Code")
con_foto = [{"role": "system", "content": istruzioni}, {"role": "user", "content": [{"type": "text", "text": "apri Paint"}, {"type": "image_url", "image_url": {"url": "x"}}]}]
ver(lavoro_pc.richiesta(con_foto, TUTTI, ["A"])[0][-1] is con_foto[-1], "una domanda con una foto resta com'e'")

# ---- nel server: le finestre si chiedono prima che l'AI cominci, una volta sola
fatti = []


async def chiedi_finto(utente, pc, azione, a=None, attesa=0):
    fatti.append(azione)
    return {"ok": True, "finestre": ["Fatture - Gestionale", "  Posta\n di Mario "], "testo": "fatto"}


async def prova():
    vero = ai_router.collegamento_pc.chiedi
    ai_router.collegamento_pc.chiedi = chiedi_finto
    try:
        base = {"username": "anna.prova", "conv_id": "c1", "luogo_pc": {"pc": "a", "tipo": "sessione"}, "pc_utente": [{"id": "a", "nome": "PC1", "acceso": True}], "modo": "auto"}
        s = {**base, "chiesto": "Guarda nel gestionale la fattura 118"}
        l = await ai_router._lavoro_sul_pc(s, [])
        ver(l == {"finestre": ["Fatture - Gestionale", "Posta di Mario"], "cartella_sua": False, "fogli": None} and fatti == ["schermo_nuova"], "le finestre arrivano prima", (l, fatti))
        await ai_router._al_via(s, "a", 15)
        ver(fatti == ["schermo_nuova"], "e al primo gesto non si richiedono", fatti)
        fatti.clear()
        l = await ai_router._lavoro_sul_pc({**base, "modo": "manuale", "chiesto": "Guarda nel gestionale la fattura 118"}, [])
        ver(l and l["finestre"] == [] and not fatti, "in Manuale non si guarda il computer prima del permesso", (l, fatti))
        ver(await ai_router._lavoro_sul_pc({**base, "chiesto": "correggi main.py"}, []) is None and not fatti, "per il codice niente")
        ver(await ai_router._lavoro_sul_pc({**base, "chiesto": "apri Paint", "pc_utente": [{"id": "a", "nome": "PC1", "acceso": False}]}, []) is None and not fatti, "col PC spento niente")
        ver((await ai_router._lavoro_sul_pc({**base, "luogo_pc": {"pc": "a", "tipo": "cartella"}, "chiesto": "apri Paint"}, []))["cartella_sua"], "una cartella scelta dall'utente si sa")
        # «nella Rubrica Facile segna che…»: se e' un programma lo dice il PC
        nomi_chiesti, suoi = [], ["Rubrica Facile"]

        async def coi_nomi(utente, pc, azione, a=None, attesa=0):
            nomi_chiesti.append((a or {}).get("nomi"))
            return {"ok": True, "finestre": ["Rubrica Facile"], "suoi": [n for n in (a or {}).get("nomi") or [] if n in suoi]}
        ai_router.collegamento_pc.chiedi = coi_nomi
        s = {**base, "chiesto": "Nella Rubrica Facile segna che Mario Verdolini adesso abita a Terni."}
        l = await ai_router._lavoro_sul_pc(s, [])
        ver(l and l["finestre"] == ["Rubrica Facile"] and nomi_chiesti == [["Rubrica Facile"]] and ai_router._schermo_sottinteso(s, "auto") and not ai_router._schermo_sottinteso(s, "manuale"), "un programma col suo nome: lo sa il PC", (l, nomi_chiesti))
        l = await ai_router._lavoro_sul_pc({**base, "chiesto": "e segna anche il numero nuovo"}, [{"role": "user", "content": "Nella Rubrica Facile segna che Mario abita a Terni"}])
        ver(l, "e nel messaggio dopo, che non lo ripete", l)
        nomi_chiesti.clear()
        s = {**base, "chiesto": "Nella Divina Commedia chi è Beatrice?"}
        ver(await ai_router._lavoro_sul_pc(s, []) is None and nomi_chiesti == [["Divina Commedia"]] and not ai_router._schermo_sottinteso(s, "auto"), "se non e' suo, resta una domanda come le altre", nomi_chiesti)
        nomi_chiesti.clear()
        ver(await ai_router._lavoro_sul_pc({**base, "modo": "manuale", "chiesto": "Nella Rubrica Facile segna che Mario abita a Terni"}, []) is None and not nomi_chiesti, "in Manuale non si chiede niente al PC")
        for t in ("che tempo fa a Terni?", "nel testo aggiungi i saluti", "Dal 2019 quanto è cresciuta l'Italia?", "ciao", "correggi la funzione in Python"):
            ver(await ai_router._lavoro_sul_pc({**base, "chiesto": t}, []) is None and not nomi_chiesti, f"niente al PC per «{t}»", nomi_chiesti)
        ai_router.collegamento_pc.chiedi = chiedi_finto
    finally:
        ai_router.collegamento_pc.chiedi = vero
    # quello che parte davvero verso l'AI
    visti = []

    async def finta(messages, model, tools):
        visti.append((messages, tools))
        return {"choices": [{"message": {"content": "ok"}}]}
    vera, ai_router._chiama_con_riserve_subito = ai_router._chiama_con_riserve_subito, finta
    try:
        richiesta = [{"role": "system", "content": istruzioni}, {"role": "user", "content": "apri la calcolatrice"}]
        ai_router._LAVORO_PC.set({"finestre": ["Posta"], "cartella_sua": False})
        await ai_router._chiama_con_riserve(richiesta, "x", TUTTI)
        ver(len(visti[-1][1]) < 25 and "«Posta»" in visti[-1][0][-1]["content"] and richiesta[-1]["content"] == "apri la calcolatrice", "la copia che parte e' leggera, l'originale non cambia")
        ai_router._LAVORO_PC.set(None)
        await ai_router._chiama_con_riserve(richiesta, "x", TUTTI)
        ver(visti[-1][1] is TUTTI, "senza lavoro sul computer parte tutto come prima")
    finally:
        ai_router._chiama_con_riserve_subito = vera
        ai_router._LAVORO_PC.set(None)


asyncio.run(prova())
ver(ai_router._schermo_sottinteso({"chiesto": "Guarda nel gestionale la fattura 118"}, "auto") and not ai_router._schermo_sottinteso({"chiesto": "Guarda nel gestionale la fattura 118"}, "manuale")
    and not ai_router._schermo_sottinteso({"chiesto": "correggi main.py"}, "auto"), "in Auto la richiesta e' gia' il permesso di usare lo schermo")

# ---- quello che in mezzo a un lavoro non serve, o gira a vuoto
from app import giri_a_vuoto, pc_pagina
for t in ("sposta le fatture dei Download in Documenti", "rinomina le foto dalla più vecchia", "copia il contratto sul desktop"):
    ver(lavoro_pc.niente_zip(t), f"nessuno ha chiesto uno zip: {t}")
for t in ("comprimi la cartella Foto", "fammi un file zip delle fatture", "sposta le fatture e poi zippale", "", None, "zip up the photos"):
    ver(not lavoro_pc.niente_zip(t), f"lo zip si puo' fare: {t}")
ver(lavoro_pc.la_vuole_vedere("Apri Wikipedia nel browser e dimmi quanti abitanti ha Sabaudia") and not lavoro_pc.la_vuole_vedere("quanti abitanti ha Sabaudia?")
    and not lavoro_pc.la_vuole_vedere("apri il sito nel browser, prenota e poi chiudi"), "la pagina che ha chiesto di aprire resta aperta")
stato = {}
# lo stesso errore con una parola cambiata ogni volta: venticinque «sposta» senza la cartella d'arrivo (25/12/2026)
s, E = {}, "Errore: Manca «in»: la cartella dove metterli."
n = [giri_a_vuoto.identico(s, "pc_file_cambia", {"azione": "sposta", "file": ["m-035.pdf"], "cartella": c}, E) for c in ("Download", "Documenti", "Desktop", "Downloads")]
ver(n[:2] == ["", ""] and "3a volta" in n[2] and "4a volta" in n[3] and s["riposa"] == "pc_file_cambia" and not giri_a_vuoto.basta(s), "lo stesso errore coi dati cambiati: alla terza glielo dice, alla quarta lo strumento riposa", (n, s))
giri_a_vuoto.identico(s, "pc_file_leggi", {"azione": "elenca"}, "2 file")
ver(s["riposa"] == "", "un'altra cosa, e torna a disposizione")
for c in ("a", "b", "c"):
    giri_a_vuoto.identico(s, "pc_file_cambia", {"azione": "sposta", "cartella": c}, E)
ver(giri_a_vuoto.basta(s), "e se continua si chiude, dicendo che cosa manca")
s = {}
ver(not any(giri_a_vuoto.identico(s, "pc_file_leggi", {"cerca": f"{i}.pdf"}, f"Errore: Non trovo «{i}.pdf».") for i in range(6)) and not s.get("sempre_uguale"), "sei file diversi che non ci sono: sei errori diversi, va bene")
s = {}
ver(not any(giri_a_vuoto.identico(s, "pc_clicca_elemento", {"nome": f"Riga {i}"}, "Fatto.") for i in range(6)), "sei gesti riusciti che rispondono uguale: va bene")
giri = [giri_a_vuoto.identico(stato, "pc_elementi", {"cerca": "fattura", "spiegazione": str(i)}, "niente") for i in range(4)]
ver(not giri[0] and "Uguale a prima" in giri[1] and "3a volta" in giri[2] and stato["riposa"] == "pc_elementi", "la stessa domanda con la stessa risposta: prima un avviso, poi basta", giri)
arnesi = [{"function": {"name": n}} for n in ("pc_elementi", "pc_clicca")]
ver([t["function"]["name"] for t in giri_a_vuoto.per_il_passo(stato, arnesi)] == ["pc_clicca"] and giri_a_vuoto.per_il_passo(stato, arnesi[:1]) == arnesi[:1], "quello strumento per un giro riposa, ma se e' l'unico resta")
ver(not giri_a_vuoto.basta(stato), "non si chiude subito")
for i in range(3):
    giri_a_vuoto.identico(stato, "pc_elementi", {"cerca": "fattura"}, "niente")
ver(giri_a_vuoto.basta(stato), "dopo troppi giri uguali si risponde all'utente")
giri_a_vuoto.identico(stato, "pc_clicca", {"x": 1}, "Fatto.")
ver(giri_a_vuoto.per_il_passo(stato, arnesi) == arnesi, "un gesto diverso rimette tutto a disposizione")
stato = {"schermo_fermato": True}
ver(giri_a_vuoto.basta(stato), "l'utente l'ha fermato: si risponde subito, senza provare altri gesti")
for t, v in (("Dal gestionale esporta l'elenco delle fatture e salvalo sul desktop col nome «fatture dicembre». Se c'è già, sostituiscilo.", "Desktop"),
             ("Stampa la foto del gatto che è nei download con la stampante «Microsoft Print to PDF» e salva il PDF sul desktop col nome «gatto».", "Desktop"), ("Esporta l'elenco nei documenti", "Documenti"),
             ("Export the list and save it to my documents", "Documenti"), ("speichere die Liste auf dem Schreibtisch", "Desktop"), ("enregistre la liste sur le bureau", "Desktop"), ("guárdalo en el escritorio", "Desktop"),
             ("salva il file nella cartella Lavoro sul desktop", ""), ("Apri il file che è sul desktop", ""), ("guarda sul desktop quante foto ci sono", ""), ("salva la password", ""), (None, ""),
             ("scarica il pdf nei download e poi mettilo sul desktop", ""), ("Crea sul desktop una cartella «Fatture» e mettici le fatture", ""),
             ("mi prepari una tabella Excel, sul desktop, con un liceo per riga e di ognuno il paese", "Desktop"), ("Prepara una lettera di disdetta sul desktop", "Desktop"), ("make me a spreadsheet, on the desktop, with one row per school", "Desktop"),
             ("Vorrei un documento Word nei Documenti con la ricetta", "Documenti"), ("Scrivimi un elenco dei file sul desktop", ""), ("Scrivimi che cosa c'è sul desktop", ""), ("Scrivi una lettera sulla musica", ""), ("Prepara un file con le foto sul desktop", ""),
             ("Preparami sul desktop un Word con la ricetta", "Desktop"), ("Scrivimi nei documenti una lettera per il condominio", "Documenti"), ("Non prepararmi sul desktop un Word, mettilo altrove", ""),
             ("Vorrei sul desktop lo sfondo nero", ""),
             ("vorrei il documento nei download aperto in Word", ""), ("Non voglio un file sul desktop", "")):
    ver(lavoro_pc.cartella_chiesta(t) == v, f"dove salvare: {v or 'non detto'} — {t}", lavoro_pc.cartella_chiesta(t))
# «me lo lascia sul desktop?»: il foglio delle piante, giusto, era finito nei Documenti (AI vera, 27/12/2026)
for t, v in (("Me lo scrive bene in un foglio Word, uno solo per tutte e cinque, e me lo lascia sul desktop?", "Desktop"), ("Scrivi la lettera e lasciamela sul desktop", "Desktop"), ("Prepara la tabella e me la fai trovare nei documenti", "Documenti"),
             ("Fammi un Excel con le scadenze, lo vorrei sul desktop", "Desktop"), ("Can you write it down and leave it for me on the desktop?", "Desktop"), ("Scrivilo in Word e puoi lasciarmelo sulla scrivania?", "Desktop"),
             ("Scrivi la lettera, ma non me la lasci sul desktop", ""), ("Le foto sul desktop lasciale lì, e scrivimi la lettera", ""), ("I file sul desktop lasciali dove sono", ""), ("La foto la voglio cancellare", ""),
             ("Lasciali sul desktop e fammi l'elenco", "")):
    ver(lavoro_pc.cartella_chiesta(t) == v, f"dove lasciarlo: {v or 'non detto'} — {t}", lavoro_pc.cartella_chiesta(t))
# la cartella nominata dice dove stanno le cose da leggere, il desktop dove va il foglio nuovo (AI vera, 31/12/2026: il foglio era finito fra i foglietti)
for t, v in (("Nella cartella Rimborsi, nei Documenti, ci sono i foglietti. Mi fai un foglio Excel sul desktop con nome e importo?", "Desktop"), ("Nei Documenti ho la cartella Analisi miele con le schede: fammi un documento Word sul desktop con i valori.", "Desktop"),
             ("Prendi i dati dalla cartella Verifiche nei documenti e fammi una tabella in Excel, sul desktop.", "Desktop"), ("In the folder Receipts in my documents there are six files: make me a spreadsheet on the desktop.", "Desktop"),
             ("Le ricevute sono nella cartella Condominio, nei Documenti. Fammi l'Excel e mettilo nella cartella Conti sul desktop.", ""), ("Nella cartella Cucito sul desktop metti i PDF in Schemi e le foto in Immagini", ""),
             ("Nella cartella Foto, sul desktop, quante ce ne sono?", ""), ("Nella cartella Ricette nei Documenti ci sono cinque file. Fammi un Word con tutte le ricette.", ""), ("Prendi le foto dalla cartella Mare e fammi una cartella Scelte sul desktop", "")):
    ver(lavoro_pc.cartella_chiesta(t) == v, f"dove va il foglio, non dove stanno le cose: {v or 'non detto'} — {t[:90]}", lavoro_pc.cartella_chiesta(t))
for azione, t, v in (("sposta", "Stampa la foto del gatto che è nei download con la stampante", True), ("sposta", "Dal gestionale esporta l'elenco e salvalo sul desktop", True), ("rinomina", "Apri la foto del gatto", True),
                     ("sposta", "stampa la foto nella cartella download", True), ("sposta", "open the cat picture", True), ("sposta", "Metti le fatture in una cartella", False), ("sposta", "Sistema i download", False),
                     ("rinomina", "Rinomina le foto", False), ("sposta", "Crea sul desktop una cartella «Fatture»", False), ("sposta", "Zoek mijn foto's uit", False), ("copia", "stampa la foto", False), ("sposta", None, False)):
    ver(lavoro_pc.di_testa_sua(azione, t) is v, f"{azione}: {'nessuno l' + chr(39) + 'ha chiesto' if v else 'si puo' + chr(39)} — {t}")
ver(lavoro_pc.punto_detto({"x": 640, "y": 360}, "clicca in 640, 360") and not lavoro_pc.punto_detto({"x": 640, "y": 360}, "clicca su Salva") and not lavoro_pc.punto_detto({"punti": [[0, 0], [100, 0]]}, "disegna una casa"),
    "un punto che ha detto l'utente non e' alla cieca")
for s, v in (("scarpe-verdolini.shop", True), ("trattoria.pizza/menu", True), ("localhost:3000", True), ("web.whatsapp.com", True), ("gatto.jpg", False), ("nota.txt", False), ("setup.exe", False),
             ("Programma 3.1", False), ("192.168.1.1", False), ("http://192.168.1.1", True)):
    ver(bool(ai_router._SITO.search(s)) is v, f"{'un sito' if v else 'non un sito'}: {s}")


async def alla_cieca():
    """«Apri Paint e disegna un triangolo»: il primo gesto non puo' essere un trascinamento da 0,0. (Una casa la dipinge Jack: tests/test_disegno_a_forme.py.)"""
    arrivati = []

    async def chiedi(_u, _p, azione, a, attesa=0):
        arrivati.append((azione, a))
        return {"ok": True, "testo": "Ora e' davanti «Senza nome - Paint».\n(Il foglio va da 70, 200 a 900, 600)" if azione == "schermo_apri" else "Trascinato."}
    vero, ai_router.collegamento_pc.chiedi = ai_router.collegamento_pc.chiedi, chiedi
    ev, ai_router._evento = ai_router._evento, lambda *a, **k: None
    from app import ragionamento
    st = {"quaderno": ragionamento.Quaderno("x"), "messages": [], "username": "prova", "conv_id": "c1", "modo": "automatico", "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "18"}],
          "schermo_ok": {"pc1"}, "user_message": "Apri Paint e disegna un triangolo", "chiesto": "Apri Paint e disegna un triangolo", "nomi_attivi": ai_router._NOMI_PC_TUTTI, "comincia": 1.0}
    casa = {"punti": [[100, 300], [200, 300], [200, 400]]}
    prima = await ai_router._esegui_schermo(st, "pc_trascina", dict(casa))
    niente = [a for a, _d in arrivati if a == "schermo_trascina"]
    await ai_router._esegui_schermo(st, "pc_apri", {"cosa": "Paint"})
    dopo = await ai_router._esegui_schermo(st, "pc_trascina", dict(casa))
    ver(prima.startswith("NON FATTO") and not niente and "Trascinato" in dopo, "coi punti si disegna solo dopo aver visto dov'e' il foglio", (prima, dopo))
    # la cartella chiesta parte insieme al gesto
    st["chiesto"] = st["user_message"] = "Esporta l'elenco e salvalo sul desktop"
    arrivati.clear()
    await ai_router._esegui_schermo(st, "pc_clicca_elemento", {"numero": 1, "nome": "Salva"})
    ver([d.get("cartella") for a, d in arrivati if a == "schermo_clicca_elemento"] == ["Desktop"], "al PC si dice dove l'utente vuole il file", arrivati)
    ai_router.collegamento_pc.chiedi, ai_router._evento = vero, ev


asyncio.run(alla_cieca())
prezzi = pc_pagina.dal_meno_caro([{"n": n, "e": e} for n, e in (("Corsa Pro", "€ 1.089,90"), ("Corsa Zero", "39,50 €"), ("Corsa Uno", "€ 54"), ("Contatti", ""))])
ver(prezzi == "«Corsa Zero» 39,50 €, «Corsa Uno» € 54, «Corsa Pro» € 1.089,90", "dal meno caro al piu' caro", prezzi)
ver(pc_pagina.dal_meno_caro([{"n": "Corsa Zero", "e": "39,50 €"}]) == "", "con un prezzo solo non e' un elenco di prodotti")

# --- «Salva con nome»: il nome, la cartella e «sostituiscilo» stanno gia' nella richiesta (24/12/2026)
for detto, nome, sopra in (("Dal gestionale esporta l'elenco delle fatture e salvalo sul desktop col nome «fatture dicembre». Se c'è già, sostituiscilo.", "fatture dicembre", "fatture dicembre"),
                           ("Salvalo nei documenti con il nome elenco clienti.", "elenco clienti", ""), ("Salvalo e chiamalo «Lista della spesa»", "Lista della spesa", ""), ("esporta col nome report 2026 sul desktop", "report 2026", ""),
                           ('Save it on the desktop with the name "march report" and overwrite it if it exists', "march report", "march report"), ("salvalo col nome «a» e poi un'altra copia col nome «b»", "", ""),
                           ("Scrivi un promemoria sul desktop: domani visita della nonna, chiamala alle 5.", "", ""), ("Scrivi un file sul desktop con il numero di Bruno, e la nota: chiamalo domani mattina.", "", ""),
                           ("Salvami sul desktop la lista degli invitati. Viola non ha risposto, chiamala tu se puoi.", "", ""), ("Write a reminder on my desktop: Rosa's birthday, call it a day at 6. Name it birthday.", "birthday", ""),
                           ("Scrivi sul desktop un file di testo con titolo in grassetto e sotto la lista: pane, latte.", "", ""), ("Fammi un file con la lista e chiamalo spesa. Grazie", "spesa", ""), ("Scrivimi il nome in un file a parte, chiamalo da richiamare, e ci penso io", "da richiamare", ""),
                           ("Fai un file con le ore e chiamalo «alle 5»", "alle 5", ""), ("Chiamalo appena puoi: 333 1112223. E fammi un file col nome turni", "turni", ""), ("Crea un file e chiamalo Alleanza 2026", "Alleanza 2026", ""), ("Make a file and call it atlas", "atlas", ""),
                           ("Prepara la lettera, poi chiamala se non risponde", "", ""), ("Salva la lista col nome alla nonna", "alla nonna", ""),
                           ("Esporta l'elenco sul desktop", "", ""), ("se c'è già non sostituirlo, chiamalo «x»", "x", ""), ("Speichere es auf dem Desktop unter dem Namen «Rechnungen» und überschreibe es", "Rechnungen", "Rechnungen"),
                           ("con nome e cognome di tutti i clienti", "", ""), ("salvalo col nome di file fatture.csv sul desktop", "fatture.csv", ""), ("salvalo col nome «../../avvio»", "", "")):
    ver((lavoro_pc.salva_come(detto), lavoro_pc.da_sostituire(detto)) == (nome, sopra), f"il nome del file in «{detto[:60]}»", (lavoro_pc.salva_come(detto), lavoro_pc.da_sostituire(detto)))
for detto, a, v in (("Stampa la foto del gatto che sta nei Download con la stampante Microsoft Print to PDF, e salva il PDF sul desktop col nome gatto.", {"file": ["Download/gatto.jpg"]}, {"stampante": "pdf", "in": "Desktop", "nomi": ["gatto"]}),
                    ("Stampa in PDF la lettera e mettila nei Documenti", {"stampante": "pdf", "in": "Desktop"}, {}), ("Stampa la lettera come PDF", {}, {"stampante": "pdf"}), ("print the letter as a PDF", {}, {"stampante": "pdf"}),
                    ("Stampa il contratto in pdf", {}, {}), ("Stampa tutti i pdf della cartella", {}, {}), ("stampa due copie del pdf sul tavolo", {}, {}), ("Stampami le foto, ma su carta e non su pdf", {}, {}), (None, {}, {})):
    ver(lavoro_pc.in_pdf(detto, a) == v, f"stampare in PDF: {str(detto)[:60]}", lavoro_pc.in_pdf(detto, a))
SALVA = "(E' la finestra «Salva con nome»: adesso mostra la cartella «Documenti». Le cartelle e gli altri pulsanti non servono: scrivi in «File name:» anche dove, es. «Desktop/nome del file.csv», poi clicca «Save».)"
pronti = lavoro_pc.salva_adesso("Esporta l'elenco e salvalo sul desktop col nome «fatture dicembre».", "1. pulsante: Save\n" + SALVA)
ver('"testo": "Desktop/fatture dicembre"' in pronti and '"nome": "File name:"' in pronti and '"nome": "Save"' in pronti, "davanti a «Salva con nome» i due gesti sono gia' pronti", pronti)
ver(lavoro_pc.salva_adesso("Esporta sul desktop", SALVA) == "" and lavoro_pc.salva_adesso("salvalo col nome «x»", "Finestra «Gestionale».") == ""
    and lavoro_pc.salva_adesso("salvalo col nome «x»", SALVA.replace("«Salva con nome»", "per scegliere un file o dove salvarlo")) == "", "ma non davanti ad altro, o senza un nome")

# --- quello che senza guardare il computer non si puo' sapere ne' fare, detto con qualunque verbo
SI = ("Dal gestionale esporta l'elenco delle fatture e salvalo sul desktop col nome «fatture dicembre».", "Guarda nel gestionale quanto ci deve la Rossetti Srl per la fattura 118 e dimmi se l'ha già pagata.",
      "Nel programma del magazzino registra un carico: articolo FLT-2040, quantità 36.", "Comprimi la cartella «Foto vacanze» che sta sul desktop in un file zip.", "Quanto costa il tiramisù? Il sito è trattoria-verdolini.test.",
      "Nel gestionale quanto ci deve Rossetti?", "Quanto ho speso a novembre? Guarda nel foglio delle spese", "Rinomina le foto dell'estate", "Export the invoice list from the program to my desktop", "Exporta la lista de facturas en el escritorio",
      "Drucke die Datei Vertrag.pdf", "Fammi un file di testo sul desktop con la lista")
NO = ("Come si stampa in PDF?", "Meglio Word o LibreOffice?", "Dove l'hai salvato?", "Hai esportato l'elenco sul desktop?", "Grazie, il file sul desktop c'è", "Scrivimi una poesia sulla finestra", "Che cos'è un gestionale?", "Perché il gestionale è lento?",
      "Spiegami come si esporta da Excel", "Qual è un buon monitor per lavorare?", "Word o LibreOffice, quale mi consigli?", "Crea una pagina html con le mie foto", "Perfetto, il file sul desktop è giusto", "La copia sul desktop va bene",
      "La stampa è venuta bene", "Il file nella cartella non mi piace", "How do I print to PDF?", "", None)
# «che è aperta», «perché mi serve», «grazie» in fondo: sembravano domande, e un «Fatto.» senza aver toccato niente passava (25/12/2026)
SI += ("Nel gestionale che è aperto guarda quanto ci deve Verdolini", "Stampa la foto sul desktop, grazie", "Esporta l'elenco dei clienti perché mi serve domani", "Apri il file che hai scaricato nella cartella Documenti e dimmi il totale",
       "Grazie! Adesso stampa la foto")
NO += ("Perché la stampa in PDF viene male?", "Che è il PDF sul desktop?", "E perché non stampa?", "Grazie mille, il file sul desktop è perfetto", "Hai stampato la foto?", "Che significa «errore» nel gestionale?")
ver(lavoro_pc.va_fatto_li("Nella Rubrica Facile, che è aperta, cambia il numero di Anna Verdolini: adesso è 333 5550142.", nominato="Rubrica Facile")
    and not lavoro_pc.va_fatto_li("Come si aggiunge un contatto nella Rubrica Facile?", nominato="Rubrica Facile"), "un programma che il PC riconosce dal nome: va fatto li', ma chi chiede come si fa vuole la spiegazione")
for t in SI:
    ver(lavoro_pc.va_fatto_li(t, sicuro=True), f"va fatto li': {t[:60]}")
for t in NO:
    ver(not lavoro_pc.va_fatto_li(t), f"si risponde e basta: {str(t)[:60]}")
for t in ("cosa succede se cancello un foglio in Excel?", "Jack, cosa succede se disinstallo Chrome?", "che succede se formatto il PC?", "what happens if I uninstall Chrome?"):   # voleva solo saperlo (1/1/2027)
    ver(not lavoro_pc.va_fatto_li(t), f"cosa succede se: {t}")
for t in ("cosa succede se apri il gestionale, controlla e dimmi che errore dà", "che succede quando apro Excel sul mio pc guarda un po'"):   # dettato senza punti: lo vuole provato
    ver(lavoro_pc.va_fatto_li(t), f"questo va fatto: {t}")
for t in ("disinstalla Chrome", "cosa succede se disinstallo Chrome? disinstallalo; poi dimmi quanto spazio ho", "disinstalla Chrome e dimmi cosa succede ai preferiti"):
    ver(lavoro_pc.va_fatto_li(t), f"questo è un ordine: {t}")
# il codice di un articolo, di un cancello, di una prenotazione non e' programmazione: si spegnevano tutti i controlli sui documenti (1/1/2027)
for t in ("Il fornitore mi ha mandato i prezzi, il file è listino fornitore, nei Download. Mi metti i costi nuovi nel mio Excel guardando il codice?", "Nel Word guida ospiti cambia il codice del cancello: adesso è 2718",
          "Nel listino Excel sul desktop aggiorna i prezzi per codice", "Le prenotazioni sono nei Download: fammi un foglio in Word con gli orari e il codice di ognuna"):
    ver(lavoro_pc.e_uso(t), f"il codice di una cosa: {t[:60]}")
for t in ("scrivi il codice per leggere un file excel in python", "sistema il codice del mio sito, è nei Documenti", "correggi il codice nel progetto", "c'è un errore nel codice, lo correggi?", "il codice nella cartella Documenti/progetto non parte",
          "fammi vedere il codice sorgente nei Documenti", "Apri il foglio Excel e scrivi il codice della macro", "rinomina le funzioni nel codice nella cartella download"):
    ver(not lavoro_pc.e_uso(t, sue_cose=2), f"questo è programmazione: {t[:60]}")
A_VUOTO = 'Elenco finestre: 1 "Gestionale Officina Verdolini"\n\nNo, non c\'è.'   # la risposta vera di un'AI piccola, senza aver toccato niente (24/12/2026)
def _st(chiesto, **altro):
    return {"sul_pc": True, "chiesto": chiesto, "user_message": chiesto, "chieste_pc": azioni_pc.chiede(chiesto), "modo": "auto", "pc_utente": [{"acceso": True}], "nomi_attivi": "pc_apri pc_elementi", "messages": [], **altro}
ver("senza usare nessuno strumento" in verita._comando_ignorato(_st(SI[0]), A_VUOTO), "una risposta inventata senza guardare torna indietro")
ver("senza usare nessuno strumento" in verita._comando_ignorato(_st(SI[0]), A_VUOTO, di_nuovo=True), "e anche la seconda volta")
for testo, altro, perche in (("Quale dei due gestionali aperti devo usare?", {}, "una domanda che serve"), (A_VUOTO, {"sul_pc": False}, "non e' un lavoro sul PC"), (A_VUOTO, {"modo": "piano"}, "nel piano non si tocca niente"),
                             (A_VUOTO, {"pc_utente": [{"acceso": False}]}, "col PC spento")):
    ver(verita._comando_ignorato(_st(SI[0], **altro), testo) == "", f"non si rimanda: {perche}")
ver(verita._comando_ignorato(_st(SI[0]), "Purtroppo non riesco a farlo.", di_nuovo=True) == "", "se ripete che non puo' si accetta")
ver(verita._comando_ignorato(_st("Come si stampa in PDF?"), "Scegli Microsoft Print to PDF.") == "", "una spiegazione resta com'e'")

# --- «Sì, procedi» dopo un lavoro lasciato a meta': gesti raccontati e mai fatti (25/12/2026; i nomi sono inventati). I gesti della risposta di prima non li coprono.
INVENTATA = ("Controlliamo davvero sul PC cosa c'è.\n\n**Cosa ho davvero fatto**\n- Ho aperto la finestra *Rubrica Facile* e l'ho portata in primo piano.\n- Ho cliccato sulla voce **Anna Verdolini**: la scelta è andata a "
             "buon fine.\n- Ho cancellato il numero vecchio e scritto il nuovo **333 5550142**, poi ho premuto **Invio** per salvare.\n\n**Risultato finale:** il numero è stato cambiato in 333 5550142 e salvato.")
_si = lambda testo="Sì, procedi.", **altro: _st(testo, **{"detto_si": True, "fatte_prima": {"pc_clicca_elemento", "pc_scrivi_testo"}, "fatte_in_chat": {"pc_clicca_elemento", "pc_scrivi_testo"}, **altro})  # noqa: E731
ver(azioni_pc.da_rifare("Sì, procedi.", "Vuoi che continui a provare, oppure preferisci un altro metodo?"), "«Sì, procedi» porta avanti il lavoro di prima")
ver("nessuno strumento" in verita._gesti_a_parole(_si(), INVENTATA) and verita._gesti_a_parole(_si(), INVENTATA, True) == verita._ANCORA_PROMESSE, "gesti raccontati e mai fatti: si torna a farli, tutte e due le volte",
    verita._gesti_a_parole(_si(), INVENTATA))
ver("nessuno strumento" in verita._gesti_a_parole(_si(), "Il numero è stato aggiornato."), "anche detto senza «ho»")
ver(verita._NOTA_ONESTA in verita._togli_azioni_finte(_si(), "Il numero di Anna è stato aggiornato nella rubrica."), "e se resta, la verita' si aggiunge in fondo", verita._togli_azioni_finte(_si(), "Il numero di Anna è stato aggiornato nella rubrica."))
usato = _si(quaderno=ragionamento.Quaderno("x"))
usato["quaderno"].registra("pc_clicca_elemento", {"nome": "Salva"}, "Cliccato «Salva».", "")
for stato_, testo, perche in ((usato, INVENTATA, "ha usato uno strumento: ci pensano gli altri controlli"), (_si(modo="piano"), INVENTATA, "nel piano"), (_si(sul_pc=False), INVENTATA, "non e' un lavoro sul PC"),
                              (_st("Che cosa hai fatto finora?"), INVENTATA, "chiede che cosa ha fatto: lo racconta"), (_si(), "Non ho cliccato niente: la finestra non risponde. Vuoi che riprovi?", "lo dice onestamente"),
                              (_si(), "Il numero non è stato cambiato: la rubrica non si lascia scrivere.", "e anche cosi'")):
    ver(verita._gesti_a_parole(stato_, testo) == "", f"non si rimanda: {perche}", verita._gesti_a_parole(stato_, testo))
ver(verita._gesti_a_parole(_si(), "È salvato nei Documenti, col nome elenco.", True) == "", "la seconda volta «è salvato nei Documenti» puo' venire da prima")

# --- lo stesso gesto che si ferma sempre nello stesso punto, anche in una fila di gesti e con la finestra riletta un po' diversa
giri = {}
FERMO = "FERMO AL GESTO 1 DI 3 (clicca «Anna Verdolini»): i 2 dopo NON li ho fatti.\nCom'e' andato il gesto 1: SENZA EFFETTO. Cliccato «Anna Verdolini».\n\nAdesso, finestra «Rubrica» (usa questi numeri):\n1. testo: "
note = [giri_a_vuoto.identico(giri, "pc_passi", {"passi": n}, FERMO + t) for n, t in enumerate(("I miei contatti", "-i miei contatti", "l miei contatti"))]
ver(note[:2] == ["", ""] and "3a volta" in note[2], "tre volte fermo allo stesso gesto: si cambia strada", note)

# --- «analizzami il sito di … sul browser»: ci si va subito, senza cercarlo fra le finestre (26/12/2026)
for frase, sito in (("analizzami il sito di Ferramenta Verdolini sul browser", "Ferramenta Verdolini sito ufficiale"), ("vai sul sito di Verdolini Forniture", "Verdolini Forniture sito ufficiale"),
                    ("guarda verdolini.it e dimmi gli orari", "verdolini.it"), ("vai su verdolini.it nel browser", "verdolini.it"), ("vai su verdolini.it", ""), ("apri il sito della trattoria", ""),
                    ("analizza il mio sito", ""), ("fammi il sito di Verdolini", ""), ("controlla il codice del sito di Verdolini", ""), ("manda una mail a mario@verdolini.it e dimmi se arriva", ""),
                    ("cerca la fattura di verdolini.it nel gestionale", ""), ("mostrami il sito di Verdolini su Chrome", "")):
    ver(lavoro_pc.sito_chiesto(frase) == sito, f"un sito da aprire: «{frase}»", lavoro_pc.sito_chiesto(frase))
SITO = "analizzami il sito di Ferramenta Verdolini sul browser"
ver("pc_browser_apri" in lavoro_pc.primo_passo(SITO, ["Ferramenta Verdolini - Preventivi"]), "si comincia dal browser anche se una finestra si chiama uguale", lavoro_pc.primo_passo(SITO, ["Ferramenta Verdolini - Preventivi"]))
nota = lavoro_pc._con_le_finestre([{"role": "user", "content": SITO}], ["Ferramenta Verdolini - Preventivi"])[0]["content"]
ver("pc_browser_apri" in nota and "Preventivi" not in nota, "e le finestre aperte non glielo confondono", nota)
RISULTATI = ("Browser di Jack, mano 1: «Ferramenta Verdolini sito ufficiale at DuckDuckGo» (https://duckduckgo.com/?q=Ferramenta+Verdolini+sito+ufficiale&ia=web). Per cliccare…\n1. link: DuckDuckGo home\n"
             "2. link: https://www.facebook.com › FerramentaVerdolini\n3. link: Ferramenta Verdolini | Facebook\n4. link: https://ferramenta-verdolini.it › contatti\n5. link: https://altro.it")
CERCA = lavoro_pc.sito_chiesto(SITO)
ver(lavoro_pc.sito_tra_i_risultati(RISULTATI, CERCA) == "https://ferramenta-verdolini.it", "dai risultati si entra nel suo sito, non su Facebook", lavoro_pc.sito_tra_i_risultati(RISULTATI, CERCA))
ver(not lavoro_pc.sito_tra_i_risultati(RISULTATI.replace("ferramenta-verdolini.it", "elencoditte.it"), CERCA), "se nessuno e' sicuro sceglie Jack")
ver(not lavoro_pc.sito_tra_i_risultati(RISULTATI.replace("duckduckgo.com/?q=", "blog.it/?p="), CERCA), "e da un sito qualsiasi non si salta altrove")
ver("NON CERCATO" in lavoro_pc.sta_da_lui(SITO, "Ferramenta Verdolini", True), "ci va lui, non legge i risultati di una ricerca")

# --- «prendi il controllo del computer e cercami…»: il browser di Jack, non il mouse dell'utente (26/12/2026)
PRENDI = "Prendi il controllo del computer e "
for frase, cosa in ((PRENDI + "cercami ferramenta Verdolini", "ferramenta Verdolini"), (PRENDI + "cercami un sito di ricette vegane", "sito ricette vegane"),
                    ("Prendi il controllo del computer, cercami Verdolini Forniture e fammi vedere il sito", "Verdolini Forniture"), ("cerca su internet il miglior aspirapolvere", "il miglior aspirapolvere"),
                    (PRENDI + "cercami il sito di Ferramenta Verdolini", "Ferramenta Verdolini sito ufficiale"), ("cerca Verdolini", ""), (PRENDI + "cercami la fattura di Verdolini", ""),
                    (PRENDI + "cercami un sito", ""), (PRENDI + "apri la calcolatrice", ""), ("cerca Mario su WhatsApp", ""), ("cerca su Chrome Verdolini", ""), ("trova la rete wifi", ""),
                    (PRENDI + "cerca il numero di Mario Rossi", ""), (PRENDI + "cerca la cartella Clienti", ""), ("cercami un sito in html da copiare", "")):
    ver(lavoro_pc.sito_chiesto(frase) == cosa, f"da cercare in rete: «{frase}»", lavoro_pc.sito_chiesto(frase))
IN_RETE = PRENDI + "cercami ferramenta Verdolini"
aperto = {"browser_dove": "pannello"}
ver([bool(lavoro_pc.resta_nel_browser(aperto, "pc_clicca", IN_RETE)) for _ in range(3)] == [True, True, False], "a pagina aperta il mouse dell'utente si lascia stare (due volte, poi avra' un motivo)")
ver(not lavoro_pc.resta_nel_browser({}, "pc_clicca", IN_RETE), "senza una pagina aperta non si ferma niente")
ver(not lavoro_pc.resta_nel_browser({"browser_dove": "pannello"}, "pc_clicca", PRENDI + "apri la calcolatrice"), "e nemmeno quando il lavoro e' nelle sue finestre")
ver(not lavoro_pc.resta_nel_browser({"browser_dove": "pannello"}, "pc_browser_clicca", IN_RETE), "gli strumenti del browser restano liberi")
# dal sito al programma che ha nominato l'utente: li' lo schermo serve (26/12/2026)
for frase, cosa, passa in (("Vai su camere-verdolini.test, guarda le prenotazioni nuove e registrale in Locanda", "Locanda", True), ("Nel registro del campo da tennis segna la partita, l'orario è su tennis-verdolini.test", "Registro del campo", True),
                           ("Su trattoria-verdolini.test prenota un tavolo per due", "Trattoria Verdolini", False), ("Su trattoria-verdolini.test prenota un tavolo per due", "Chrome", False), ("Su trattoria-verdolini.test prenota un tavolo per due", "", False)):
    qui = {"browser_dove": "pannello"}
    ver(bool(lavoro_pc.resta_nel_browser(qui, "pc_apri", frase, cosa)) != passa and bool(lavoro_pc.resta_nel_browser(qui, "pc_clicca", frase)) != passa, f"dopo il sito, «{cosa}»: {'si apre' if passa else 'non serve'}", qui)
for prima, dopo in (("Uso DuckDuckGo per cercare Verdolini.", "Uso il browser per cercare Verdolini."), ("Cerco su duckduckgo.com.", "Cerco sul web."), ("Apro verdolini.it", "Apro verdolini.it")):
    ver(lavoro_pc.senza_motore(prima) == dopo, f"il motore di ricerca non si nomina: «{prima}»", lavoro_pc.senza_motore(prima))
ver("DuckDuckGo" in lavoro_pc.senza_motore("DuckDuckGo e' un motore di ricerca.", "che cos'e' DuckDuckGo?"), "se lo chiede l'utente se ne parla")
ver([lavoro_pc.passo_apri(x) for x in ("Ferramenta Verdolini sito ufficiale", "https://www.verdolini.it/contatti", "https://duckduckgo.com/?q=a")]
    == ["Cerco sul web «Ferramenta Verdolini»", "Apro verdolini.it", "Apro la pagina"], "i passi si leggono in parole semplici")

# Riletto il 30/12/2026: il nome di un cliente non esce nemmeno con «secondo il file»; la partita IVA di una ditta, da scrivere in un file, si cerca.
for chiesto, cercato, suo in (("quanto ha speso Verdolini secondo il file excel vendite", "Verdolini spesa vendite", True), ("dal foglio incassi dimmi quanto ha speso Verdolini", "Verdolini spesa", True), ("nel file clienti trova il telefono di Verdolini", "telefono Verdolini", True),
                              ("trova la partita iva della ditta Verdolini di Lecce e scrivila nel file fornitori", "partita IVA ditta Verdolini Lecce", False), ("trova il telefono dell'azienda Verdolini e scrivilo nel foglio contatti", "telefono azienda Verdolini", False), ("nel file fornitori trova la partita iva della ditta Verdolini", "partita IVA ditta Verdolini", True),
                              ("quanti anni ha Fulvio Verdolini secondo il file dei soci", "Fulvio Verdolini età", True), ("trova quanto ha incassato il film Oppenheimer e scrivilo nel file excel", "incasso film Oppenheimer", False), ("trova una casa in vendita a Lecce e scrivila nel file case", "case in vendita Lecce", False),
                              ("secondo il documento della Commissione Europea quanti fondi ha Lecce", "fondi Commissione Europea Lecce", False), ("leggi la lista della spesa nel file e cerca i prezzi alla Conad", "prezzi lista spesa Conad", False)):
    ver(bool(lavoro_pc.sta_da_lui(chiesto, cercato, True)) is suo, f"{'sta da lui' if suo else 'si cerca'}: «{chiesto[:70]}»", lavoro_pc.sta_da_lui(chiesto, cercato, True))

for chiesto, voluto in (("cerca su internet case in vendita a Lecce", "case in vendita a Lecce"), ("cerca su google dove fare la spesa a Lecce", "dove fare la spesa a Lecce"), ("cerca su internet gli incassi del film Oppenheimer", "gli incassi del film Oppenheimer"), ("cerca su internet la fattura di Verdolini", "")):
    ver(lavoro_pc.ricerca_chiesta(chiesto) == voluto, f"vendite e spese di tutti si cercano, le fatture no: «{chiesto}»", lavoro_pc.ricerca_chiesta(chiesto))

import time  # noqa: E402
adesso = time.perf_counter()
for pezzo in ("a.", "a-", "abc.def", "www.", "a.b-"):
    lavoro_pc._INDIRIZZO.findall(pezzo * 4000)
ver(time.perf_counter() - adesso < 1.5, f"un testo pieno di puntini non ferma niente ({time.perf_counter() - adesso:.2f} s)")
ver([m[0] for m in lavoro_pc._INDIRIZZO.finditer("vai su biglietti.uffizi.it, www.comune.rimini.it/orari o https://a.b/c e scrivi a 3.5 metri")] == ["biglietti.uffizi.it", "www.comune.rimini.it/orari", "https://a.b/c"], "gli indirizzi si leggono come prima")

print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
