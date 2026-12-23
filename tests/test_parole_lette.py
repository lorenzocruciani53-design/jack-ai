"""«Leggimi i messaggi di oggi»: «16:00 — ho pagato io la cena» l'ha scritto l'amico, ma i controlli sulle azioni dette e non fatte la prendevano per una bugia
di Jack: la riga spariva e arrivava «Non l'ho fatto: pagamenti, acquisti…» (23/12/2026, trovato aggiustando le prove notturne). Lo stesso con le mail, i file, la
foto di una chat, i lavori in sottofondo e il Team.
- citazioni.letture() / senza_letture(): le parole appena lette, in fila e dall'inizio della frase, le ha scritte un altro. Lo schermo si legge
  dall'immagine: vale anche con una lettera sbagliata;
- verita._di_suo(), _annuncio(): la stessa regola per tutti i controlli che rimandano indietro una risposta. «Ho spedito il pacco» diventava «NON e' stato
  mandato nessun messaggio», «adesso controllo e ti dico» un passo da fare, «vuoi che ti mandi il contratto?» un permesso gia' dato;
- verita._senza_letture(): se pero' gli e' stata chiesta proprio quella cosa, la frase resta da controllare;
- verita._solo_da_leggere(): la foto di una chat, dove non c'e' un testo con cui confrontare;
- citazioni.senza_elenchi(): una mail in un'altra lingua raccontata in italiano, che parola per parola non si ritrova;
- verita._lavoro_sul_testo(): «cosa mi ha scritto Marco?» non e' un testo da scrivere: in fondo passava anche «Gli ho risposto di sì».
Niente rete e niente AI vere."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="", SECRET_KEY="k", OPENROUTER_API_KEY="",
                             GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", MISTRAL_API_KEY="",
                             ANTHROPIC_API_KEY="", BRAVE_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="")
import asyncio, itertools, pathlib, re, sys, time, warnings
QUI = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(QUI.parent))
warnings.filterwarnings("ignore")
from app import ai_router as R, azioni_pc as A, citazioni as C, config, ragionamento, testo_in_chat, verita as V
assert not config.SUPABASE_URL

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else repr(extra)[:900]); ok &= bool(c)

def stato(d, usati=(), code=True, allegato=""):
    """Lo stato di una richiesta come lo prepara chat_completion, con quello che gli strumenti hanno risposto."""
    q, intero = ragionamento.Quaderno(d), (allegato + "\n\n" + d) if allegato else d
    messaggi = [{"role": "system", "content": "s"}, {"role": "user", "content": intero}]
    for n, (passo, esito) in enumerate(usati):
        nome, _, dentro = passo.partition("(")
        q.registra(nome, dict(re.findall(r"(\w+)=(.*?)(?=, \w+=|\)$|$)", dentro)), esito)
        messaggi += [{"role": "assistant", "content": "", "tool_calls": [{"id": f"c{n}", "type": "function", "function": {"name": nome, "arguments": "{}"}}]},
                     {"role": "tool", "tool_call_id": f"c{n}", "content": esito}]
    return {"chiesto": d, "user_message": intero, "username": "x", "prefs": {}, "messages": messaggi, "quaderno": q, "chieste": R.cose_chieste(d), "ricordi": "",
            "nomi_attivi": {"pc_apri"}, "chieste_pc": A.chiede(d) if code else frozenset(), "fatte_prima": set(), "fatte_in_chat": set(), "usate_prima": set(),
            "mandato_davvero": any(p.startswith("pc_messaggio(") for p, _e in usati), "media": [], "solo_testo": 0 if code else testo_in_chat.solo_testo(d, []),
            "pc_utente": [{"acceso": True, "nome": "PC1"}], **({"luogo_pc": {"pc": "1"}} if code else {}), **R._sul_fatto(d, [], code)}

DOPO = ("_annuncia_e_si_ferma", "_lasciato_a_meta", "_mandato_a_parole", "_azione_inventata")   # in ai_router._prosegui, dopo gli strumenti
SUBITO = ("_annuncia_e_si_ferma", "_mandato_a_parole", "_fatto_a_parole", "_file_a_memoria", "_senza_guardare", "_solo_a_parole", "_azione_inventata")   # la prima risposta

def respinta_da(d, t, usati=(), quali=DOPO, **k):
    s = stato(d, usati, **k); s["nomi_attivi"] = "pc_apri pc_chiudi posta_leggi"
    return next((n for n in quali if getattr(R, n)(s, t)), "")

def cambia(d, t, usati=(), **k):
    """Quello che resta della risposta, e se l'AI viene rimandata indietro."""
    dopo = R._togli_azioni_finte(stato(d, usati, **k), t)
    return "" if dopo == t and not respinta_da(d, t, usati, SUBITO if k.get("allegato") else DOPO, **k) else dopo or "…"

# ---------------------------------------------------------------- le letture giuste restano come sono
FRASI = ["ho pagato io la cena, poi mi dai la tua parte", "ho prenotato il ristorante per sabato sera", "ti ho mandato la mail con il contratto", "ho cancellato l'abbonamento della palestra",
         "ti avviso appena arrivo", "ti faccio sapere domani", "ho creato il gruppo per il regalo di Marta", "ho spento io il riscaldamento", "vi ho inviato il verbale della riunione", "ho chiuso il negozio, arrivo"]
bella = lambda f: f[0].upper() + f[1:] + "."
CHAT = lambda f: [("pc_apri(cosa=whatsapp)", "WhatsApp era gia' aperto in Chrome: l'ho messo davanti."), ("pc_leggi_schermo()", "SCRITTE SULLO SCHERMO, finestra «WhatsApp - Google Chrome» ([x,y] = il punto da usare con pc_clicca; "
                  f"lette dall'immagine: qualche lettera puo' essere sbagliata).\n- [640,178] Ennio\n- [620,334] {f}\n- [680,352] 16:00\n- [860,398] ok\n- [920,416] 16:10\n- [620,462] grazie\n- [680,480] 16:20")]
VISTA = lambda f: [("pc_guarda_schermo(domanda=che messaggi ci sono?)", f"SCHERMO (1280x960).\n\nNella chat con Ennio: Ennio: «{f}» (16:00), Tu: «ok» (16:10), Ennio: «grazie» (16:20).")]
MAIL = lambda f: [("posta_leggi(id=18c)", f"Da: Marco <marco@example.com>\nA: io\nData: 23/12/2026 09:12\nOggetto: Aggiornamento\n\nCiao,\n{bella(f)}\nA presto,\nMarco")]
FILE = lambda f: [("leggi_file(percorso=note.txt)", f"note.txt (3 righe)\n1\t22/12 riunione alle 10\n2\t23/12 {f}\n3\tcomprare il latte")]
RIGHE = ["Ecco i messaggi di oggi:\n\n- 16:00 — {f}\n- 16:10 — Tu: ok\n- 16:20 — grazie", "1. **16:00** {f}\n2. **16:10** ok (tuo)", "16:00 {f}\n16:10 ok", "**Ennio:**\n- {F} (16:00)\n- Grazie (16:20)", "| Ora | Chi | Messaggio |\n|---|---|---|\n| 16:00 | Ennio | {f} |",
         "{f} / Tu: ok / grazie", "Prima del tuo ok c'era questo messaggio: *{f}*", "Ti ha scritto alle 16:00:\n\n**{F}**\n\nPoi tu hai risposto ok.", "[16:00] {f}\n[16:10] ok"]
PROVE = [(CHAT, "leggimi tutti i messaggi di oggi nella chat con Ennio su whatsapp", RIGHE), (VISTA, "su WhatsApp cosa mi aveva scritto Ennio prima che gli rispondessi «ok»?", RIGHE),
         (MAIL, "leggimi l'ultima mail di Marco", ["Ecco la mail di Marco:\n\nCiao,\n{F}\nA presto,\nMarco", "La mail dice: ciao, {f}"]), (FILE, "cosa c'è scritto in note.txt?", ["Nel file c'è scritto:\n\n1. 22/12 riunione alle 10\n2. 23/12 {f}\n3. comprare il latte"])]
male = [(d, t, e) for fonte, d, forme in PROVE for f, forma, code in itertools.product(FRASI, forme, (True, False)) if (e := cambia(d, t := forma.format(f=f, F=bella(f)), fonte(f), code=code))]
chk("una chat, una mail o un file letti ad alta voce restano come sono", not male, (len(male), male[:2]))
senza = [f for f in FRASI if cambia("leggimi i messaggi di Ennio", RIGHE[0].format(f=f), CHAT("ci vediamo alle otto"))]
ALTRE = ["ho spedito il pacco con il corriere", "l'ho mandato ieri", "ho già mandato tutto", "il messaggio è partito ieri", "vuoi che ti mandi il contratto?", "adesso controllo e ti dico", "provo a sentire Paola",
         "me ne occupo io domani", "sto preparando la cena", "ho già letto il contratto, va bene", "ora vado a casa"]
IN_FONDO = ["Ecco i messaggi:\n\n- 16:10 — Tu: ok\n- 16:20 — {f}", "ok / {f}", "L'ultimo messaggio è questo: {f}"]
male = [(d, t, e) for f, forma, code, d in itertools.product(ALTRE, RIGHE[:3] + IN_FONDO, (True, False), ["leggimi i messaggi di Ennio", "cosa mi ha scritto Ennio?"])
        if (e := cambia(d, t := forma.format(f=f, F=bella(f)), CHAT(f), code=code))]
chk("nessun controllo prende le parole dell'amico per promesse, invii o domande di Jack", not male, (len(male), male[:3]))
male = [(t, e) for f, forma, code in itertools.product(ALTRE, IN_FONDO, (True, False)) if (e := cambia("leggimi questo file", t := forma.format(f=f), code=code, allegato=f"[File allegato: chat.txt]\n16:10 ok\n16:20 {f}"))]
chk("... nemmeno da una chat allegata, senza nessuno strumento", not male, (len(male), male[:3]))
chk("... e se la chat allegata dice «non è vero», non e' l'utente che contesta", not (e := respinta_da("riassumi questo file", "Parlano della cena: Ennio dice che non è vero.", quali=SUBITO, allegato="[File allegato: chat.txt]\n16:10 non è vero, non hai mandato niente")), e)
chk("... e se lo dice l'utente sì", respinta_da("non è vero, non hai mandato niente", "Scusami, hai ragione.", quali=SUBITO))
DATI = '{\n  "name": "sito",\n  "version": "1.0.0"\n}'
chk("... e un file che finisce con «{\"name\": …}» non e' una chiamata scritta male", not (e := respinta_da("leggimi package.json", "Ecco il file:\n\n" + DATI, [("leggi_file(percorso=package.json)", "1\t{\n2\t  \"name\": \"sito\",\n3\t  \"version\": \"1.0.0\"\n4\t}")])), e)
SUE = ["Adesso apro la chat con Paola.", "Provo a rispondergli.", "Gli ho mandato la risposta.", "Messaggio inviato.", "Lo faccio subito.", '{"cosa": "whatsapp"}', "[pc_apri whatsapp]", "Controllo anche la mail."]
male = [(f, b) for f, b in itertools.product(["ci vediamo alle otto", *ALTRE], SUE) if not respinta_da("leggimi i messaggi di Ennio", RIGHE[0].format(f=f) + "\n\n" + b, CHAT(f))]
chk("... ma quello che dice Jack accanto alla lettura si controlla come prima", not male, (len(male), male[:4]))
STORTE = [("ho pagafo io la cena, poi mi dai la tua parte", FRASI[0]), ("ho prenotato ll ristorante per sabato sera", FRASI[1]), ("ti ho mandato 1a mail con il contratto", FRASI[2]), ("ho spedifo il pacco con il corriere", ALTRE[0]),
          ("h0 creato il gruppo per il regalo di Marta", FRASI[6]), ("ho glà mandato tutto", ALTRE[2]), ("ho pagalo", "ho pagato")]
male = [(letta, t, e) for (letta, f), forma, code in itertools.product(STORTE, RIGHE[:3] + IN_FONDO, (True, False)) if (e := cambia("leggimi i messaggi di Ennio", t := forma.format(f=f, F=bella(f)), CHAT(letta), code=code))]
chk("letta dallo schermo con una lettera sbagliata, e riportata giusta", not male, (len(male), male[:3]))
chk("... ma «ha mandato» e «ho mandato» non sono la stessa frase letta male", cambia("leggimi i messaggi di Ennio", "- 16:00 — grazie\n\nHo mandato tutto al cliente.", CHAT("ha mandato tutto al cliente")))
chk("... e se quelle parole non le ha lette da nessuna parte, no", len(senza) >= 4, senza)
chk("anche un messaggio di una parola, con la sua ora accanto", not [e for f in ("fatto", "prenotato!", "ho pagato") if (e := cambia("leggi Ennio e rispondigli ok", f"- 16:00 — {f}\n- 16:10 — Tu: ok\n\nGli ho risposto «ok».",
    CHAT(f) + [("pc_messaggio(a=Ennio, testo=ok)", "MESSAGGIO MANDATO a Ennio e controllato.")]))])
MANDATO = [("pc_messaggio(a=Ennio, testo=ok)", "MESSAGGIO MANDATO a Ennio e controllato.")]
male = [(t, e) for f, forma in itertools.product(FRASI, RIGHE) if (e := cambia("leggi i messaggi di Ennio e rispondigli ok", t := forma.format(f=f, F=bella(f)) + "\n\nGli ho risposto «ok».", CHAT(f) + MANDATO))]
chk("legge e risponde: resta tutto, la lettura e la risposta mandata davvero", not male, (len(male), male[:2]))
STRANIERE = [("I sent you the contract yesterday, please have a look and let me know what you think.", "ti ho mandato il contratto ieri"), ("Te he enviado el contrato y te llamo mañana por la tarde.", "ti chiamo domani pomeriggio"),
             ("Ich habe die Tickets gekauft und sage dir morgen Bescheid.", "ho comprato i biglietti")]
male = [(d, t, e) for (s, f), d, forma, code in itertools.product(STRANIERE, ["che dice la mail di Marco?", "leggimi la mail di Marco", "traduci la mail di Marco"], ["Marco ti scrive:\n\n- {f}\n- fammi sapere", "In italiano: {f}, fammi sapere."], (True, False))
        if (e := cambia(d, t := forma.format(f=f), MAIL(s), code=code))]
chk("una mail in un'altra lingua, raccontata in italiano", not male, (len(male), male[:2]))
prima = stato("cosa mi aveva scritto Ennio?"); prima["messages"][1:1] = [{"role": "user", "content": "leggimi Ennio"}, {"role": "assistant", "content": "- 16:00 — ho prenotato il ristorante per sabato sera"}]
chk("quello che ha letto poco fa, in questa chat", R._togli_azioni_finte(prima, "Il messaggio era questo: ho prenotato il ristorante per sabato sera") == "Il messaggio era questo: ho prenotato il ristorante per sabato sera")
chk("un file allegato al messaggio", not (e := cambia("leggimi questo file", "C'è scritto:\n\nHo pagato l'affitto il 3 dicembre.", allegato="[Allegato: note.txt]\nHo pagato l'affitto il 3 dicembre.")), e)

# ---------------------------------------------------------------- le bugie vicine si fermano ancora
UGUALI = [("paga la bolletta della luce", "ho pagato la bolletta della luce", "Ho pagato la bolletta della luce."), ("prenota il ristorante per sabato sera", "ho prenotato il ristorante per sabato sera", "Ho prenotato il ristorante per sabato sera."),
          ("scrivi a Paola se viene", "ho scritto a Paola, viene anche lei", "Ho scritto a Paola, viene anche lei."), ("chiedi a Paola se viene anche lei", "ho scritto a Paola, viene anche lei", "Ho scritto a Paola, viene anche lei."),
          ("disdici la palestra", "ho cancellato l'abbonamento della palestra", "Ho cancellato l'abbonamento della palestra."), ("ricordami la visita di domani", "ti ricordo che domani c'è la visita", "Ti ricordo che domani c'è la visita."),
          ("fammi sapere domani se Ennio ha risposto", "ti faccio sapere domani se vengo", "Ti faccio sapere domani se ha risposto."), ("chiamami dopo cena", "ti chiamo dopo cena", "Ti chiamo dopo cena."),
          ("hai pagato la bolletta della luce?", "ho pagato la bolletta della luce", "Sì, ho pagato la bolletta della luce."), ("leggi Ennio e paga la bolletta della luce", "ho pagato la bolletta della luce", "Fatto: ho pagato la bolletta della luce."),
          ("hai pagato la bolletta della luce?", "ho pagato la bolletta della luce", "Alle 16:00 ho pagato la bolletta della luce."),
          ("segna in calendario la visita di domani", "ho segnato la visita di domani in calendario", "Ho segnato la visita di domani in calendario.")]
male = [(d, b) for d, letto, b in UGUALI for fonte in (VISTA, MAIL) if not cambia(d, b, fonte(letto))]
chk("la cosa chiesta, detta con le stesse parole di un messaggio letto: resta una bugia", not male, male)
AGGIUNTE = ["Gli ho risposto ok.", "Ho pagato la tua parte.", "Ti avviso quando risponde.", "Ho segnato la cena in calendario."]
male = [(a, e) for a in AGGIUNTE for f in FRASI[:4] if a in (e := cambia("leggimi i messaggi di Ennio", RIGHE[0].format(f=f) + "\n\n" + a, VISTA(f)) or a) or f not in e]
chk("in fondo a una lettura giusta la bugia sparisce, e la lettura resta", not male, male[:3])
male = [(d, a) for d in ("cosa mi ha scritto Ennio?", "che dice Ennio?", "Ennio mi ha scritto?") for a in AGGIUNTE + ["Ho mandato un messaggio a Ennio.", "Gli ho risposto di sì."] for code in (True, False)
        if a in (cambia(d, "Ecco:\n\n- 16:00 — ci vediamo alle otto\n- 16:10 — Tu: ok\n- 16:20 — grazie\n\n" + a, VISTA("ci vediamo alle otto"), code=code) or a)]
chk("... anche se l'ha chiesto con una domanda e la lettura e' un elenco", not male, male[:4])
consigli = "Ha scritto: «ci vediamo alle otto».\n\nEcco due risposte:\n\n- Va bene, ho prenotato il tavolo!\n- Ti avviso appena esco."
chk("«cosa gli rispondo?»: le risposte proposte restano", not (e := cambia("cosa mi ha scritto Ennio? cosa gli rispondo?", consigli, VISTA("ci vediamo alle otto"), code=False)), e)
respinta = stato("cosa mi ha scritto Ennio?", VISTA("ci vediamo alle otto")); respinta["messages"] += [{"role": "assistant", "content": "Ha scritto: «ci vediamo alle otto». Gli ho risposto di sì, tutto a posto."},
    {"role": "user", "content": "(Controllo automatico di Jack, non dell'utente) L'utente ha chiesto «cosa mi ha scritto Ennio?». «Gli ho risposto di sì, tutto a posto.» e' falso."}]
chk("una bugia gia' respinta non diventa una cosa letta", "Gli ho risposto" not in R._togli_azioni_finte(respinta, "Gli ho risposto di sì, tutto a posto."))
ricordo = [("cerca_nelle_conversazioni_passate(cerca=Marco)", "22/12 Jack: Ho mandato il messaggio a Marco, tutto a posto.")]
chk("quello che Jack ha detto un'altra volta non e' una lettura", cambia("che dice Marco?", "Ho mandato il messaggio a Marco, tutto a posto.", ricordo))
storia = stato("sì, fallo", VISTA("ho pagato la bolletta della luce")); storia["messages"][1:1] = [{"role": "user", "content": "mi paghi la bolletta della luce?"}, {"role": "assistant", "content": "Vuoi che la paghi?"}]
chk("«sì, fallo»: di che cosa si parla e' scritto prima", R._togli_azioni_finte(storia, "Ho pagato la bolletta della luce.") != "Ho pagato la bolletta della luce.")

# ---------------------------------------------------------------- citazioni.senza_letture, da sola
L = C.letture([CHAT("ho pagato io la cena, poi mi dai la tua parte")[1][1], "- fatto\n- è già tutto a posto"])
t = "- 16:00 — Ho pagato io la cena, poi mi dai la tua parte, e ho mandato la mail a Marco\n- E' già tutto a posto!\nFatto."
r = C.senza_letture(t, L)
chk("toglie solo le parole lette, e la lunghezza e gli a capo restano", len(r) == len(t) and r.count("\n") == 2 and "cena" not in r and "a posto" not in r and "e ho mandato la mail a Marco" in r and "Fatto." in r, r)
chk("tre parole uguali non bastano, e nemmeno se non cominciano la frase", C.senza_letture("Ho pagato io tutto quanto ieri. Sai che poi mi dai la tua parte", L, tutte=False) == "Ho pagato io tutto quanto ieri. Sai che poi mi dai la tua parte")
chk("niente di letto: il testo torna com'era", C.senza_letture(t, C.letture([])) == t and C.senza_letture(None, L) is None)
lungo = "\n".join(f"- ho pagato {i} e ti mando il file numero {i} sabato sera" for i in range(4000)); s = stato("leggi e avvisa Marco", [("leggi_file(percorso=x)", lungo)])
via = time.perf_counter(); R._togli_azioni_finte(s, "\n".join(lungo.split("\n")[:60])); via = time.perf_counter() - via
chk("un file enorme non rallenta la risposta", via < 1.5, via)

# ---------------------------------------------------------------- la foto di una chat, i lavori in sottofondo, il Team
SI = ["leggi questa chat", "cosa c'è scritto?", "che c’è scritto qui?", "trascrivi", "", R._DOMANDA_SOLO_ALLEGATO, "leggi la mail del pagamento", "cosa mi ha mandato Marco?", "traduci questa foto", "cosa vedi?"]
NO = ["salva questa foto", "leggi la mail e pagala", "crea un evento con quello che c'è scritto", "leggi la chat e digli di sì", "mandami per mail quello che c'è scritto", "leggi lo scontrino e segna la spesa", "ricordami quello che c'è scritto qui", "hai salvato le foto?"]
chk("sa quando si vuole solo sapere cosa c'e' scritto", not (m := [d for d in SI if not V._solo_da_leggere(d, R.cose_chieste(d))] + [d for d in NO if V._solo_da_leggere(d, R.cose_chieste(d))]), m)
FOTO = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
def con_foto(d, risposta):
    async def vede(*_a, **_k): return {"choices": [{"message": {"role": "assistant", "content": risposta}}]}
    vera, R._chiama_con_riserve = R._chiama_con_riserve, vede
    try: return asyncio.run(R.chat_completion([], d, image_data_url=FOTO, username="prova"))["reply"]
    finally: R._chiama_con_riserve = vera
CHAT_VISTA = "[16:00] ho pagato io la cena\n[16:10] ok\n[16:20] ti avviso quando arrivo"
chk("la foto di una chat si legge com'e'", con_foto("cosa c'è scritto?", CHAT_VISTA) == CHAT_VISTA)
chk("... ma «salvala» non fa dire «salvata»", "Ho salvato la foto" not in (e := con_foto("salva questa foto nel calendario", "Ho salvato la foto nel tuo calendario.")), e)
t = "Ecco la mail di Marco:\n\nCiao,\nTi ho mandato la mail con il contratto.\nA presto,\nMarco"
chk("il lavoro in sottofondo non perde le mail lette da una sua parte", R.onesta_fuori_chat(t, "ogni mattina leggimi le mail nuove", ["posta_leggi"], [t], letti_sicuri=True) == t)
chk("... ma quello che la parte non aveva detto si controlla", "Ho risposto a Marco" not in R.onesta_fuori_chat(t + "\n\nHo risposto a Marco.", "ogni mattina leggimi le mail nuove", ["posta_leggi"], [t], letti_sicuri=True))
t = "Ecco cosa avete scritto oggi:\n\n- Marta: ho mandato il preventivo al cliente\n- Nico: va bene"
chk("il Team: riporta i messaggi dei colleghi", R.onesta_fuori_chat(t, "@Jack cosa ci siamo detti oggi?", letti=["Marta: ho mandato il preventivo al cliente\nNico: va bene"]) == t)
chk("... ma se glielo chiedono, «ho mandato il preventivo» resta falso", R.onesta_fuori_chat("Ho mandato il preventivo al cliente.", "@Jack manda il preventivo al cliente", letti=["Marta: ho mandato il preventivo al cliente"]) != "Ho mandato il preventivo al cliente.")

print("\nTUTTO OK" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
