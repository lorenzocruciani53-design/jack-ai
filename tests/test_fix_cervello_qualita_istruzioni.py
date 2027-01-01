"""Il «cervello» di Jack, qualita': istruzioni che non si contraddicono piu' (Impostazioni vere, video solo se accesi,
lavori su Gratis, permessi di Jack Code, «non puoi eseguirlo» tolto in Jack Code, titoli non doppi), in Jack Code solo
le novita' sui PC e su Code (non tutte), la risposta di prima di Jack che non conta piu' nella scelta, «dimentica» con
un indizio di almeno 4 caratteri, esempio giusto per i titoli italiani. Nessuna chiamata vera."""
import asyncio, json, os, pathlib, re, sys, tempfile
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GEMINI_API_KEY="", GOOGLE_API_KEY="", NVIDIA_API_KEY="",
                  NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="",
                  POLLINATIONS_API_KEY="", POLLINATIONS_VIDEO_MODEL="", BRAVE_API_KEY="", RESEND_API_KEY="",
                  R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="")
from app import ai_router, config, lavori, memoria, permessi_code, piani, users
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


def paragrafo(inizio: str) -> str:
    """Il paragrafo delle novita' che comincia cosi' (gia' con le frasi vere al posto dei segnaposto)."""
    return next((p for p in ai_router._riempi_novita(ai_router.NOVITA_E_LIMITI).split("\n\n") if p.strip().startswith(inizio)), "")


SEMPRE = ai_router.novita_per("ciao")  # quello che Jack riceve a ogni messaggio
TUTTE = ai_router._riempi_novita(ai_router.NOVITA_E_LIMITI)

# ------------------------------------------------------------------ 1. Le Impostazioni sono quelle vere
impostazioni = paragrafo("Impostazioni (")
ver(impostazioni and impostazioni in SEMPRE, "il paragrafo delle Impostazioni va a ogni messaggio")
ver("Benessere" not in TUTTE and "I miei dati" not in TUTTE and "Profilo (" not in TUTTE,
    "niente sezioni che non esistono piu' (Benessere, I miei dati, Profilo)")
js = (RADICE / "static" / "impostazioni.js").read_text(encoding="utf-8")
blocco = re.search(r"const SEZIONI = \[(.*?)\];", js, re.S)
vere = [m.group(1) for m in re.finditer(r'\{[^{}]*?titolo:\s*"([^"]+)"[^{}]*\}', blocco.group(1) if blocco else "")
        if "soloGestori" not in m.group(0)]
ver(len(vere) >= 10, "sezioni vere lette da static/impostazioni.js", vere)
mancanti = [s for s in vere if s not in impostazioni]
ver(not mancanti, "tutte le sezioni vere delle Impostazioni sono nominate", mancanti)
from app import assistenza
ver("Archivia tutte" not in assistenza.CONOSCENZA, "Assistenza: «Archivia tutte» non c'e' piu' tra le Impostazioni")
mancanti = [s for s in vere if f"\n- {s}:" not in assistenza.CONOSCENZA]
ver(not mancanti, "Assistenza: conosce tutte le sezioni vere delle Impostazioni ", mancanti)
ver("{connettori}" not in assistenza.conoscenza() and "- Team:" not in assistenza.conoscenza() and "Jack Team" in assistenza.conoscenza(),
    "Assistenza: la conoscenza arriva al modello completa")

# ------------------------------------------------------------------ 2. In Jack Code niente «non puoi eseguirlo»
chat = ai_router.SYSTEM_PROMPT + SEMPRE
code = ai_router._prompt_per_code(ai_router.SYSTEM_PROMPT + ai_router.novita_per("ciao", in_code=True))
for nome in ("_LIMITE_DISPOSITIVI", "_LIMITE_CODICE", "_LIMITE_MESSAGGI", "_LIMITE_ESEGUIRE", "_LIMITE_PROGRAMMARE"):
    frase = getattr(ai_router, nome)
    ver(frase in chat, f"{nome}: la frase c'e' ancora nelle istruzioni della chat (se cambia, va cambiata anche qui)")
    ver(frase not in code, f"{nome}: in Jack Code la frase non c'e'")
ver("Non puoi\n   eseguirlo" not in code and "ma non lo esegui" not in code and "non esegui codice" not in code,
    "Jack Code: nessuna frase dice che Jack non puo' eseguire il codice")
ver("Prova i programmi DAVVERO" in ai_router.PROMPT_PC and "se non l'hai eseguito davvero" in code,
    "Jack Code: resta «non dire che funziona se non l'hai provato davvero»")
ver("JACK CODE" in code and "Non hai accesso al computer" not in code, "Jack Code: resta il resto di prima")

# ------------------------------------------------------------------ 3. I video solo se sono accesi
vero_video = piani.video_attivi
try:
    piani.video_attivi = lambda: False
    spenti = ai_router.novita_per("ciao")
    ver("creare immagini e video" not in spenti and "creare immagini (i video per ora Jack non li crea" in spenti,
        "video spenti: «cosa sai fare» non promette i video")
    piani.video_attivi = lambda: True
    accesi = ai_router.novita_per("ciao")
    ver("creare immagini e brevi video" in accesi, "video accesi: «cosa sai fare» li nomina")
finally:
    piani.video_attivi = vero_video
ver(not any("{{" in t for t in (SEMPRE, TUTTE, ai_router.novita_per("cosa sai fare?"), ai_router.novita_per("ciao", in_code=True),
                                 ai_router.novita_per("quante foto posso fare col piano plus?"))),
    "nessun segnaposto arriva al modello")

# ------------------------------------------------------------------ 4. Lavori in sottofondo: 3 insieme, su Gratis uno
sai_fare = paragrafo("COSA SAI FARE")
ver(f"fino a {lavori.MAX_ATTIVI_PER_UTENTE} insieme" in sai_fare, "lavori: il numero e' quello vero", lavori.MAX_ATTIVI_PER_UTENTE)
ver(lavori.MAX_ATTIVI_GRATIS == 1 and "sul piano Gratis uno alla volta" in sai_fare,
    "lavori: «cosa sai fare» dice anche che su Gratis va uno alla volta")

# ------------------------------------------------------------------ 5. Jack Code: il permesso dipende dalla modalita'
di_code = paragrafo("PIANI E JACK CODE")
ver("comandi li' solo dopo che l'utente tocca" not in TUTTE and "prima di ogni comando" not in TUTTE,
    "non si dice piu' che ogni comando aspetta sempre «Esegui»")
senza = [n for n in permessi_code.NOMI.values() if f"«{n}»" not in di_code]
ver(not senza, "la descrizione di Jack Code nomina tutte le modalita' vere", senza)
ver(f"«{permessi_code.NOMI[permessi_code.PREDEFINITO]}» (quella di partenza)" in di_code,
    "la modalita' di partenza e' quella vera", permessi_code.PREDEFINITO)

# ------------------------------------------------------------------ 6. Niente frasi doppie, niente titoli doppi
ver(ai_router.SYSTEM_PROMPT.count("scrivi e spieghi codice") == 1 and ai_router.SYSTEM_PROMPT.count("ispondi a domande") == 1,
    "istruzioni: cosa sa fare Jack e' detto una volta sola")
ver("Non nominare mai i modelli" in ai_router.SYSTEM_PROMPT and ai_router.SYSTEM_PROMPT.startswith("Ti chiami Jack."),
    "istruzioni: identita' e regola sui nomi delle AI intatte")
titoli = [m.group(1).strip() for m in (ai_router._RE_TITOLO_NOVITA.match(d[0]) for d in ai_router._novita_divise()) if m]
doppi = sorted({t for t in titoli if titoli.count(t) > 1})
ver(not doppi, "novita': nessun titolo ripetuto", doppi)
ver(sum(t == "PIANI" for t in titoli) == 0 and sum(t.startswith("PIANI") for t in titoli) == 3,
    "i tre paragrafi sui piani hanno titoli diversi", [t for t in titoli if t.startswith("PIANI")])
senza_titolo = [d[0][:30] for d in ai_router._novita_divise() if not ai_router._RE_TITOLO_NOVITA.match(d[0])]
ver(len(senza_titolo) == 5, "i paragrafi senza titolo (regole generali) sono quelli di prima", senza_titolo)

# ------------------------------------------------------------------ 7. In Jack Code solo le novita' che servono
normale = ai_router.novita_per("crea una pagina web con un orologio")
in_code = ai_router.novita_per("crea una pagina web con un orologio", in_code=True)
ver(len(in_code) < 0.6 * len(TUTTE), "Jack Code: meno del 60% delle novita' (prima tutte)", len(in_code), len(TUTTE))
ver(all(p in in_code for p in normale.split("\n\n")), "Jack Code: c'e' tutto quello che va in chat")
for titolo in ("JACK CODE SUI PC", "JACK CODE: MODALITA'", "MAC COMPLETO", "JACK CODE USA IL PC PER BENE", "WHATSAPP SUL PC",
               "JACK TROVA LE APP COME UNA PERSONA", "GUARDAMI E RIFALLO", "PIANI E JACK CODE", "COSA SAI FARE"):
    ver(f"\n{titolo}" in in_code, f"Jack Code: resta «{titolo}»")
for titolo in ("FATTURE DEL TEAM", "IL REGISTRO", "LAVAGNA", "PIANI, FOTO E VIDEO", "VOCE RINNOVATA", "CONNETTORI"):
    ver(f"\n{titolo}" not in in_code, f"Jack Code: «{titolo}» non va se nessuno lo chiede")
ver("\nPIANI, FOTO E VIDEO" in ai_router.novita_per("quante foto posso fare col piano plus?", in_code=True),
    "Jack Code: una domanda sui piani porta anche i piani")
ver(ai_router.novita_per("cosa sai fare?", in_code=True) == TUTTE, "Jack Code: «cosa sai fare?» porta tutto, come in chat")
ver(ai_router.novita_per("cosa sai fare?") == TUTTE, "chat: «cosa sai fare?» porta tutto")

# ------------------------------------------------------------------ 8. La risposta di prima di Jack non conta
risposta_di_jack = ("Certo! Con il piano Plus hai Jack Code, i promemoria, le notifiche, la memoria, la voce e i connettori "
                    "per la posta: trovi tutto nelle Impostazioni, alla voce Abbonamento. Vuoi anche la lista della spesa?")
storia = [{"role": "user", "content": "Mi dai la ricetta della carbonara?"}, {"role": "assistant", "content": risposta_di_jack}]
ver(ai_router.novita_per("e come lo faccio?", storia) == SEMPRE,
    "le parole della risposta di Jack non tirano dentro altre novita'", len(ai_router.novita_per("e come lo faccio?", storia)))
storia = [{"role": "user", "content": "quante foto posso fare col piano plus?"}, {"role": "assistant", "content": "Dipende dal piano."}]
ver("\nPIANI, FOTO E VIDEO" in ai_router.novita_per("e come lo attivo?", storia),
    "la domanda di prima dell'utente conta ancora («e come lo attivo?»)")
ver("\nPIANI, FOTO E VIDEO" not in ai_router.novita_per("e come lo attivo?", [{"role": "user", "content": "ciao"}, *storia[1:]]),
    "senza quella domanda, niente piani")

# ------------------------------------------------------------------ 9. Dentro una risposta vera (modello finto)
users.registra("cora", "cora@esempio.it", "password-123", confermata=True)
visti: list[str] = []
vera_riserve = ai_router._chiama_con_riserve


async def modello_finto(messages, model, tools):
    visti.append(messages[0]["content"])
    return {"choices": [{"message": {"role": "assistant", "content": "Fatto."}}]}


async def chiedi(testo, **altro):
    visti.clear()
    ai_router._chiama_con_riserve = modello_finto
    try:
        return await ai_router.chat_completion([], testo, username="cora", **altro)
    finally:
        ai_router._chiama_con_riserve = vera_riserve


asyncio.run(chiedi("crea una pagina web con un orologio", progetto_codice="progetto-finto"))
ver(visti and "\nJACK CODE SUI PC" in visti[0] and "\nFATTURE DEL TEAM" not in visti[0] and "{{" not in visti[0],
    "risposta in Jack Code: istruzioni con le novita' sui PC, non tutte")
ver(visti and "l'hai eseguito con fai_programma" not in visti[0] and "Qui sei in JACK CODE" in visti[0],
    "risposta in Jack Code: niente «non puoi eseguirlo»")
ver(visti and len(visti[0]) < len(ai_router.SYSTEM_PROMPT) + len(TUTTE) - 15000,
    "risposta in Jack Code: istruzioni molto piu' corte di prima", len(visti[0]) if visti else 0)
asyncio.run(chiedi("crea una pagina web con un orologio"))
ver(visti and "Se non\n   l'hai eseguito con fai_programma" in visti[0] and "\nJACK CODE SUI PC" not in visti[0],
    "risposta in chat: istruzioni come prima")

# ------------------------------------------------------------------ 10. Titoli italiani: l'esempio e' quello giusto
prezzo = next(t for t in ai_router.TOOLS if t["function"]["name"] == "prezzo_finanziario")["function"]
simbolo = prezzo["parameters"]["properties"]["simbolo"]["description"]
ver("ENI.MI" in simbolo and "ENI.IT" not in simbolo and ".MI" in simbolo, "prezzo_finanziario: esempio ENI.MI", simbolo)

# ------------------------------------------------------------------ 11. «Dimentica» vuole un indizio vero
k = ai_router._chiave_memoria("cora")
for testo in ("Ha un cane di nome Argo", "Lavora a Torino come grafica", "Studia chitarra il martedi'"):
    memoria.salva_fatto(k, testo)
ver(memoria.MIN_INDIZIO == 4, "indizio minimo: 4 caratteri")
ver(memoria.dimentica_fatto(k, "a") == [] and memoria.dimentica_fatto(k, " di ") == [] and memoria.dimentica_fatto(k, "ar ") == []
    and len(memoria.elenca_fatti(k)) == 3, "un indizio corto non cancella niente", memoria.elenca_fatti(k))


def dimentica(indizio):
    stato = {"messages": [], "username": "cora", "prefs": {"memoria": True}, "user_message": "",
             "nomi_attivi": {"dimentica_informazione"}}
    asyncio.run(ai_router._esegui_chiamata(stato, {"id": "d1", "function": {
        "name": "dimentica_informazione", "arguments": json.dumps({"indizio": indizio})}}))
    return stato["messages"][-1]["content"]


esito = dimentica("an")
ver("troppo corto" in esito and len(memoria.elenca_fatti(k)) == 3, "strumento: indizio corto rifiutato, memoria intatta", esito)
esito = dimentica("chitarra")
ver("Rimossi 1" in esito and len(memoria.elenca_fatti(k)) == 2, "strumento: indizio vero, toglie solo quel ricordo", esito)
ver("Non ho trovato" in dimentica("pianoforte"), "strumento: indizio che non c'e'")
descr = next(t for t in ai_router.TOOLS if t["function"]["name"] == "dimentica_informazione")["function"]
ver("4 caratteri" in descr["description"] and "4 caratteri" in descr["parameters"]["properties"]["indizio"]["description"],
    "la descrizione dello strumento dice dei 4 caratteri")

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
