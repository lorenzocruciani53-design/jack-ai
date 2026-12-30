"""Le domande su chi l'utente conosce non escono da Jack (22/12/2026: «cosa mi ha scritto Brambilla su WhatsApp?» finiva intera in un
motore di ricerca, e la risposta diventava «ho cercato ma non ho trovato niente»).
- conoscenti.py: di chi si parla, e se si chiede proprio cosa gli hanno scritto o detto;
- da_cercare.py: non partono da sole, ne' subito ne' dopo un «non lo so»; «e ieri?» vale la domanda di prima;
- ai_router: non partono nemmeno se le chiede l'AI o se l'AI non puo' usare gli strumenti, e l'AI legge dove si guarda davvero.
Niente rete e niente AI vere. Per un caso nuovo: prima la frase qui sotto, poi la regola."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="", SECRET_KEY="k", OPENROUTER_API_KEY="",
                             GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", MISTRAL_API_KEY="",
                             ANTHROPIC_API_KEY="", BRAVE_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="")
import asyncio, json, pathlib, sys, time, warnings
from datetime import datetime
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from app import ai_router as R, config, conoscenti as C, da_cercare as D, storage, voce_veloce
assert not config.SUPABASE_URL

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else repr(extra)); ok &= bool(c)

ORA = datetime(2026, 12, 22, 18, 0)
def storia(*dette):
    return [{"role": "assistant" if i % 2 else "user", "content": t} for i, t in enumerate(dette)]
def esce(f, h=()):
    """Da dove uscirebbe la frase: subito, dopo un «non lo so», o senza strumenti (dove basta la parola «oggi»)."""
    return [p for p, vero in (("subito", D.cosa_cercare(f, h, ORA)), ("dopo un «non lo so»", D.domanda_da_cercare(f, h) or D.ricerca_di_riserva(f, h, ORA)),
                              ("senza strumenti", R._serve_probabilmente_ricerca(f) and not D.cose_sue(f))) if vero]

# ---------------------------------------------------------------- non escono, e non si cercano nemmeno se lo chiede l'AI
SICURE = """cosa mi ha scritto Brambilla su WhatsApp?
chi mi ha scritto su whatsapp?
Chi mi ha scritto oggi?
cosa mi ha risposto Marco?
Cosa mi ha detto il dottor Bianchi?
che mi ha scritto ieri Paolo?
Giulia mi ha risposto?
mi ha scritto qualcuno?
mi ha scritto qualcuno
qualcuno mi ha cercato?
chi mi ha cercato stamattina?
chi mi ha chiamato?
quando mi ha chiamato l'idraulico?
quante volte mi ha chiamato Brambilla oggi?
cosa ci ha mandato il commercialista?
che foto mi ha mandato Carla?
cosa mi aveva promesso Andrea Brambilla?
Mi sai dire cosa mi ha scritto Brambilla?
vorrei sapere chi mi ha scritto oggi
controlla se Brambilla mi ha risposto
Ciao Jack, chi mi ha telefonato ieri sera?
cosa mi ha detto Brambilla che dovevo comprare?
qual è l'ultima cosa che mi ha detto Silvia
e Brambilla cosa mi ha risposto?
cosa m’ha scritto Brambilla?
Brambilla me l’ha mandato il contratto?
cosa ha scritto Brambilla su whatsapp?
chi ha scritto nel gruppo del calcetto?
cosa dicono nel gruppo della classe?
di cosa parlano oggi nel gruppo del condominio?
ci sono novità nella chat di classe?
ha risposto Marco?
Marco ha risposto?
l'idraulico ha risposto?
ha chiamato l'avvocato?
cosa ha detto mamma?
cosa ha detto papà?
who texted me today?
what did Brambilla tell me yesterday?""".splitlines()
chk("chi l'ha cercato e cosa gli hanno detto: non esce da nessuna parte", not (si := [(f, p) for f in SICURE if (p := esce(f))]), si)
chk("... e l'AI non puo' cercarlo", not (no := [f for f in SICURE if not D.privata(f)]), no)

# ---------------------------------------------------------------- non partono da sole (l'AI puo' cercare, con parole sue)
SUE = """cosa vuole da me Brambilla?
quanto mi deve Brambilla?
quanto devo ancora dare a Brambilla?
chi mi deve ancora dei soldi?
con chi devo vedermi domani?
cosa devo fare oggi?
quanto ho speso oggi?
quando viene zia Carla?
che medicine prende la nonna?
quando si sposa Carla?
come sta Giulia?
quanti anni compie Sara?
con chi esce Giulia?
Zio Peppe viene a Natale o no
a che ora arriva papà stasera
quando passa l'elettricista?
cosa ha detto la maestra di Tommaso?
ha confermato il signor Brambilla?
la signora Colombo vuole disdire la lezione?
i suoceri hanno confermato per domenica?
Rossi ha scritto?
Enrico è in ritardo, ha avvisato?
chi mi ha fatto gli auguri
il Gallo mi ha dato buca di nuovo?
dove ha detto di vederci Irene
niente da Federica?
c'è posta dal notaio
quante chat non lette ci sono?
cosa ha messo Carla nello stato di whatsapp?
cosa c'è scritto nel contratto di Brambilla?
did Brambilla reply?
how much does Brambilla owe me?""".splitlines()
chk("persone che conosce, soldi e impegni fra loro: non partono da sole", not (si := [(f, p) for f in SUE if (p := esce(f))]), si)

# ---------------------------------------------------------------- le domande sul mondo che gli somigliano si cercano come prima
MONDO = """cosa ha detto il presidente del consiglio sulle pensioni?
cosa ha detto il Papa sulla pace?
chi ha scritto Il Gattopardo?
Il Gattopardo chi l'ha scritto?
chi ha scritto la canzone Azzurro?
chi ha chiamato i Romani barbari?
Whatsapp non funziona oggi?
quando esce il nuovo aggiornamento di whatsapp?
quante persone usano whatsapp?
mi sai dire quanto costa il traghetto per Procida?
quanto ci vuole da Bari a Lecce in treno?
quanto mi costa un biglietto per Procida?
che bonus mi spettano con l'ISEE basso?
quanto devo pagare di IMU sulla seconda casa?
chi è Marco Mengoni?
quanti anni ha Marco Mengoni?
quando torna Gigi D'Alessio in concerto a Bari?
a che ora arriva il Papa a Lecce?
dove abita il Papa?
cosa vedere a Sofia?
chi era Maria Montessori?
quando è morto Giuseppe Garibaldi?
chi è zio Paperone?
cosa ha fatto Lorenzo il Magnifico?
cosa ha detto Sinner dopo la finale?
cosa dice la legge sul recesso?
who wrote Hamlet?
what did the president say about tariffs?""".splitlines()
chk("il mondo si cerca ancora, subito o dopo un «non lo so»", not (no := [f for f in MONDO if not esce(f)]), no)
chk("... e l'AI puo' sempre cercarlo", not (si := [f for f in MONDO if D.privata(f) or D.non_esce(f, f, False)]), si)
# Parlano di un messaggio, ma quello che serve sta sul web: l'AI deve poterlo cercare, con parole sue.
for f, ricerca in (("mi ha scritto l'INPS che devo restituire dei soldi, cosa vuol dire?", "lettera INPS restituzione somme"), ("cosa rischio se mi hanno mandato un virus su whatsapp?", "virus whatsapp cosa fare"),
                   ("Amazon mi ha mandato il pacco sbagliato", "reso Amazon articolo sbagliato"), ("la banca mi ha inviato un sms con un link, è una truffa?", "truffa sms banca link"),
                   ("come faccio a sapere se uno mi ha bloccato?", "come sapere se ti hanno bloccato su whatsapp"), ("mi hanno mandato una multa, che faccio?", "ricorso multa come si fa"),
                   ("cosa mi ha scritto Marco? E a che ora chiude il museo egizio?", "orari museo egizio"), ("cerca su internet chi mi ha chiamato dal prefisso 0832", "prefisso 0832")):
    chk(f"«{f}»: l'AI puo' cercare «{ricerca}»", not D.privata(f) and not D.non_esce(ricerca, f, D.privata(f)))
# Le stesse domande nelle altre lingue (conoscenti_lingue.py, 25/12/2026).
ALTROVE = """que m'a écrit Paul ?
Qu’est-ce que Marie m’a répondu ?
qui m'a écrit aujourd'hui ?
quand est-ce que Paul m'a envoyé l'adresse ?
Paul m'a répondu ?
est-ce que Marie m'a appelé ?
qu'est-ce que le docteur m'a dit ?
¿qué me ha escrito Marta?
¿Quién me ha escrito hoy?
¿cuándo me mandó Marta la dirección?
¿me ha contestado Paula?
¿qué me dijo Marta de la cena?
was hat mir Anna geschrieben?
Wer hat mir heute geschrieben?
wann hat mir Anna die Adresse geschickt?
hat mir jemand geschrieben?
was hat Anna mir gestern gesagt?
o que é que a Ana me escreveu?
quem me escreveu hoje?
quando é que a Ana me mandou o endereço?
a Ana já me respondeu?
o que me disse o João ontem?
what did Anna write to me last week?
when did Anna send me the address?
did anyone text me?
has Anna replied to me?""".splitlines()
chk("nelle altre lingue: chi l'ha cercato e cosa gli hanno detto non escono", not (si := [(f, p) for f in ALTROVE if (p := esce(f))]), si)
chk("... e l'AI non puo' cercarlo", not (no := [f for f in ALTROVE if not D.privata(f)]), no)
SUE_ALTROVE = """hat Anna geantwortet?
¿ha contestado Marta?
Paul a-t-il répondu ?
a Ana já respondeu?
has Anna replied?
any new messages from Anna?
what's Anna's last message?
¿algún mensaje nuevo de Marta?
quel est le dernier message de Paul ?
neue Nachrichten von Anna?
qual é a última mensagem da Ana?
o banco enviou-me uma SMS, é golpe?""".splitlines()
chk("... se si sono fatti vivi e i loro messaggi: non partono da soli", not (si := [(f, p) for f in SUE_ALTROVE if (p := esce(f))]), si)
MONDO_ALTROVE = """qui a écrit Les Misérables ?
qu'a dit le président sur les retraites ?
que nous a dit Darwin sur l'évolution ?
on m'a dit que le métro est fermé demain, c'est vrai ?
¿quién escribió Don Quijote?
¿qué ha dicho el presidente sobre las pensiones?
me han dicho que mañana hay huelga, ¿es verdad?
was hat Goethe geschrieben?
was hat uns Goethe heute noch zu sagen?
man hat mir gesagt, dass morgen Streik ist, stimmt das?
quem escreveu Os Lusíadas?
o que disse o presidente sobre as pensões?
disseram-me que amanhã há greve, é verdade?
who wrote Hamlet?
what did the Beatles tell us with Let It Be?""".splitlines()
chk("... e il mondo si cerca ancora", not (no := [f for f in MONDO_ALTROVE if not esce(f) or D.privata(f)]), no)
for f in ("l'Urssaf m'a écrit, qu'est-ce que ça veut dire ?", "me ha escrito Hacienda, ¿qué significa?", "¿por qué me ha enviado Hacienda una carta?", "das Finanzamt hat mir geschrieben, was bedeutet das?", "o banco enviou-me uma SMS, é golpe?",
          "the bank texted me a link, is it a scam?"):
    chk(f"«{f}»: l'AI puo' cercarlo, con parole sue", not D.privata(f) and not D.non_esce("official letter meaning", f, False))
chk("... ma non la frase com'e', col nome dentro", D.non_esce("cosa vuole Brambilla da me", "cosa vuole da me Brambilla?", False) and D.non_esce("messaggi Brambilla", "cosa mi ha scritto Brambilla?", True))
chk("il numero di chi ha chiamato lo cerca se glielo da' lui", not D.privata("chi mi ha chiamato? il numero è 0832 1234567") and not esce("chi mi ha chiamato? il numero è 0832 1234567"))

# ---------------------------------------------------------------- di chi si parla
for frase, segnata in (("cosa ha detto papà?", "cosa ha detto §?"), ("cosa ha detto il papa?", "cosa ha detto il papa?"), ("zia carla viene?", "§ viene?"), ("zio paperone viene?", "zio paperone viene?"),
                       ("marco mengoni canta", "marco mengoni canta"), ("la giulia ha chiamato", "§ ha chiamato"), ("la maestra di tommaso", "¤"), ("l'avvocato del diavolo", "l'avvocato del diavolo"),
                       ("il signor rossi arriva", "¤ arriva"), ("lorenzo il magnifico", "lorenzo il magnifico"), ("maria elena ha scritto", "§ ha scritto")):
    chk(f"«{frase}» → «{segnata}»", (s := C._segna(D._piatto(frase))).replace("¤ di §", "¤") == segnata, s)

# ---------------------------------------------------------------- «mi hanno detto che…»: si cerca il fatto, non chi l'ha detto
for frase, attesa in (("mi hanno detto che domani c'è sciopero dei treni, è vero?", "23 dicembre 2026 c'è sciopero dei treni, è vero"),
                      ("Brambilla mi ha detto che la revisione scade ogni quattro anni, è vero?", "la revisione scade ogni quattro anni, è vero 2026")):
    r = D.cosa_cercare(frase, (), ORA)
    chk(f"«{frase}» si cerca senza chi l'ha detto", r and r.testo == attesa, r)

# ---------------------------------------------------------------- le domande di seguito
PRIMA = storia("cosa mi ha scritto Brambilla?", "Da qui non lo vedo.")
chk("«e ieri?», «e Marco?» dopo una domanda privata sono private", D.privata("e ieri?", PRIMA) and D.privata("e Marco?", PRIMA) and not esce("e ieri?", PRIMA) and not esce("e Marco?", PRIMA))
chk("... anche in fila", D.privata("e Giulia?", PRIMA + storia("e Marco?", "Nemmeno.")))
chk("Brambilla e' uno che conosce lui, anche piu' avanti", not esce("a che ora arriva Brambilla?", PRIMA) and not esce("a che ora arriva Brambilla?", PRIMA + storia("Raccontami una barzelletta", "Eccola.", "un'altra", "Eccola."))
    and not esce("quando torna Brambilla?", storia("Ho scritto a Brambilla per il preventivo", "Bene.")))
chk("una domanda nuova sul mondo si cerca", esce("A che ora apre la biblioteca di Montelupo?", PRIMA) and not D.privata("A che ora apre la biblioteca di Montelupo?", PRIMA))
chk("«e la domenica?» dopo una domanda sul mondo no", not D.privata("e la domenica?", storia("A che ora apre la biblioteca di Montelupo?", "Alle 9.")))
for strano in (None, 5, "", " ", [], {"a": 1}, [{"type": "text", "text": "ciao"}]):
    chk(f"un messaggio strano non rompe niente: {strano!r}", D.privata(strano) is False and D.cose_sue(strano) is False and not D.privata("e ieri?", [{"role": "user", "content": strano}]) and not D.non_esce(strano, strano, False))
chk("un testo lungo non e' una ricerca", D.cose_sue("oggi " * 300) and not D.privata("cosa mi ha scritto Marco? " + "x" * 400))
inizio = time.perf_counter()
for f in ("mi ha " * 40, "marco " * 45, "§¤" * 120, "mamma di " * 28, "cosa " * 45 + "mi ha scritto", "ha scritto nel gruppo " * 11, "mi ha detto che " * 16, "zio marco di marco " * 13):
    C.parla_di_loro(f); C.chiede_di_loro(f)
chk("nessuna frase cattiva fa aspettare", time.perf_counter() - inizio < 1, time.perf_counter() - inizio)

# ---------------------------------------------------------------- dentro la risposta di Jack
uscite, viste, eventi = [], [], []
def trovato(q): return "chiude alle 18:30" if "museo" in q else "niente"   # un orario che l'AI non ha letto Jack lo toglie (29/12/2026)
async def subito(domanda, consentiti=None, recente=False):
    uscite.append(domanda); return f"Passi presi dalle pagine.\n- Pagina (https://a.example/1)\n  · {trovato(domanda)}"
def web(q, n=5):
    uscite.append(q); return f"- Pagina: {trovato(q)} (https://a.example/1)"
async def approfondisci(q, consentiti=None):
    uscite.append(q); return f"- Pagina: {trovato(q)} (https://a.example/1)"
async def nessun_parere(stato, testo): return testo
R.ricerca_profonda.subito, R.ricerca_profonda.approfondisci, R.search.web_search, R._secondo_parere, R._app_collegate = subito, approfondisci, web, nessun_parere, lambda u: []
cid = storage.crea_conversazione("conoscenti", None)["id"]
NOTA, GIUSTA = "Nota automatica, non dell'utente: chiede di messaggi", "Da questa chat non vedo WhatsApp: chiedimelo da Jack Code, con Jack acceso sul tuo PC, e te lo leggo."
def cerca(q, nome="ricerca_web"):
    return {"content": "", "tool_calls": [{"id": f"c{len(viste)}", "type": "function", "function": {"name": nome, "arguments": json.dumps({"query": q})}}]}
def chiedi(testo, *risposte, prima=(), senza_strumenti=False, **k):
    uscite.clear(); viste.clear(); eventi.clear(); restano = list(risposte)
    async def finta(messages, model, tools=None, **_):
        viste.append([dict(m) for m in messages])
        if senza_strumenti and tools:
            raise R.AIRouterError("niente strumenti", puo_ripiegare_senza_tool=True)
        r = restano.pop(0) if len(restano) > 1 else restano[0]
        if isinstance(r, str):
            R._evento("testo", r)
        return {"choices": [{"message": dict(r) if isinstance(r, dict) else {"content": r}}]}
    async def vai():
        R._EVENTI.set(lambda tipo, dato="": eventi.append((tipo, dato)))
        return await R.chat_completion(list(prima), testo, username="conoscenti", conv_id_corrente=cid, **k)
    R._chiama_con_riserve = finta
    return asyncio.run(vai())
def ultimo(): return str([m for m in viste[0] if m["role"] == "user"][-1]["content"])

e = chiedi("cosa mi ha scritto Brambilla su WhatsApp?", GIUSTA)
chk("la domanda del 22/12: niente esce, l'AI sa dove si guarda e la risposta giusta resta", not uscite and len(viste) == 1 and NOTA in ultimo() and "Jack Code" in ultimo() and e["reply"] == GIUSTA, (uscite, len(viste), e["reply"]))
for detta in ("Non ho informazioni su questo.", "Non lo so."):
    e = chiedi("cosa mi ha risposto Marco?", detta, "Ho cercato e non ho trovato niente.")
    chk(f"«{detta}» resta: non si cerca e non si fa cercare", not uscite and len(viste) == 1 and e["reply"] == detta, (uscite, e["reply"]))
for nome in ("ricerca_web", "ricerca_approfondita"):
    e = chiedi("cosa mi ha scritto Brambilla su WhatsApp?", cerca("messaggi Brambilla WhatsApp", nome), GIUSTA)
    chk(f"se lo chiede l'AI ({nome}) non esce, e non si dice di aver cercato", not uscite and viste[1][-1]["role"] == "tool" and viste[1][-1]["content"] == C.NON_SI_CERCA and e["reply"] == GIUSTA
        and not e["fonti"] and not any("web" in p for p in e["passi"]) and not any("web" in str(d) for t, d in eventi if t == "stato"), (uscite, viste[-1][-1], e, eventi))
e = chiedi("cosa vuole da me Brambilla?", {"content": "", "tool_calls": [{"id": "c0", "type": "function", "function": {"name": "ricerca_web", "arguments": "{}"}}]}, "Non lo so.")
chk("se l'AI non dice cosa cercare non parte la frase dell'utente", not uscite and viste[1][-1]["content"] == C.NON_SI_CERCA, (uscite, viste[-1][-1]))
# L'AI che cerca la frase dell'utente com'e', o il nome di uno dei suoi: esce solo l'argomento (app/smista.py, 24/12/2026).
SUA = "sono in malattia ma domani ho il dentista, posso uscire di casa?"
for nome in ("ricerca_web", "ricerca_approfondita"):
    e = chiedi(SUA, cerca(SUA, nome), "Sì, per la visita.")
    chk(f"la sua frase non esce com'era ({nome})", "malattia dentista uscire casa" in uscite and not any("ho il dentista" in u for u in uscite), uscite)
e = chiedi("mio cognato Gaspare Verdolini mi ha denunciato, cosa rischio?", cerca("Gaspare Verdolini denuncia"), "Dipende dal reato.")
chk("col solo nome di uno dei suoi non si cerca niente", not any("Verdolini" in u for u in uscite) and viste[1][-1]["content"] == R.smista.SOLO_L_ARGOMENTO, (uscite, viste[-1][-1]))
aperte = []
async def leggi_pagina(url): aperte.append(url); return "La pagina."
R.webpage.leggi_pagina = leggi_pagina
def apri(url): return {"content": "", "tool_calls": [{"id": "c0", "type": "function", "function": {"name": "leggi_pagina_web", "arguments": json.dumps({"url": url})}}]}
for domanda in ("cosa mi ha scritto Brambilla su WhatsApp?", "cosa vuole da me Brambilla?"):
    e = chiedi(domanda, apri("https://motore.example/cerca?q=cosa+vuole+da+me+Brambilla"), "Non lo so.")
    chk(f"«{domanda}»: nemmeno aprendo la pagina di un motore di ricerca", not aperte and not uscite, (aperte, uscite))
e = chiedi("cosa mi ha scritto Marco in questa pagina? https://pagina.example/lettera", apri("https://pagina.example/lettera"), "Ti saluta.")
chk("la pagina che ha dato lui si legge", aperte == ["https://pagina.example/lettera"] and e["reply"] == "Ti saluta.", (aperte, e["reply"]))
e = chiedi("chi mi ha scritto oggi?", "Non lo so.", senza_strumenti=True)
chk("se l'AI non puo' usare gli strumenti la frase non esce lo stesso", not uscite and e["reply"] == "Non lo so.", (uscite, e["reply"]))
e = chiedi("quali sono le ultime notizie sullo sciopero dei treni di oggi?", "Eccole.", senza_strumenti=True)
chk("... e una domanda sul mondo si'", len(uscite) >= 1, uscite)
e = chiedi("ho un nodulo dietro l'orecchio e sto male, che notizie ci sono oggi sulle cure?", "Eccole.", senza_strumenti=True)
chk("... senza i fatti suoi com'erano", len(uscite) >= 1 and not any("ho un nodulo" in u or "sto male" in u for u in uscite), uscite)
e = chiedi("e ieri?", "Non lo so.", prima=PRIMA)
chk("«e ieri?»: niente ricerca, e la nota c'e'", not uscite and NOTA in ultimo() and e["reply"] == "Non lo so.", (uscite, ultimo()[-200:]))
e = chiedi("qual è il piatto tipico di Montelupo?", "Non ho informazioni su questo.", "Il pane.")
chk("il mondo come prima: «non ho informazioni», si cerca e si risponde", uscite == ["qual è il piatto tipico di Montelupo"] and e["reply"] == "Il pane." and NOTA not in ultimo(), (uscite, e["reply"]))
e = chiedi("Cosa mi ha scritto Marco? E a che ora chiude il museo egizio?", cerca("orari museo egizio"), "Alle 18:30.")
chk("due domande insieme: il museo si cerca", uscite == ["orari museo egizio"] and e["reply"] == "Alle 18:30.", (uscite, e["reply"]))
note = []
async def a_voce(*a, nota="", dal_web=None, **k):
    note.append((nota, dal_web)); return GIUSTA
vera, voce_veloce.rispondi = voce_veloce.rispondi, a_voce
e = chiedi("chi mi ha scritto su whatsapp?", "x", vocale=True)
chk("a voce lo stesso: niente ricerca, e la nota c'e'", not uscite and note and NOTA in note[0][0] and note[0][1] is None and e["reply"] == GIUSTA, (uscite, note, e["reply"]))
voce_veloce.rispondi = vera

print("\nTUTTO OK" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
