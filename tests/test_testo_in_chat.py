"""Le risposte giuste arrivano intere (22/12/2026).

Il controllo «Jack non mente» prendeva per bugie i testi scritti nella chat: «Ho modificato la mail cosi': ...», «Fatto! Ecco
la versione corta: ...», e perfino le parole dentro la mail o il racconto («ti ho mandato il file ieri»). Al posto della
risposta arrivava «Non l'ho fatto: non sono riuscito a farlo partire». Qui si controllano le due cose insieme:
- i testi chiesti dall'utente arrivano intatti, con una sola chiamata al modello;
- le bugie vere (inviato, salvato, il promemoria, il file) restano bloccate, anche quando il testo intorno e' giusto.
Niente AI ne' servizi veri: tutte le chiavi vuote prima di importare app."""
import asyncio
import os
import pathlib
import re
import sys

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update({k: "" for k in (
    "OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "GOOGLE_API_KEY", "CLOUDFLARE_ACCOUNT_ID",
    "CLOUDFLARE_API_TOKEN", "DATI_LOCALI", "SUPABASE_URL", "SUPABASE_KEY", "BREVO_API_KEY", "VAPID_PRIVATE_KEY_PEM",
    "VAPID_PUBLIC_KEY", "VAPID_CONTACT_EMAIL", "EMAIL_MITTENTE", "ADMIN1_USERNAME", "ADMIN1_PASSWORD_HASH",
    "ADMIN2_USERNAME", "ADMIN2_PASSWORD_HASH", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "JACK_PERSONALE",
    "FIREBASE_SERVICE_ACCOUNT", "RESEND_API_KEY", "STRIPE_SECRET_KEY", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY",
    "BRAVE_API_KEY", "SMTP_HOST")})
os.environ["SECRET_KEY"] = "t"
os.environ["JACK_SENZA_CORNICE"] = "1"
sys.path.insert(0, str(RADICE))

from app import ai_router, storage, testo_in_chat  # noqa: E402

ok = True


def chk(n, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


LISTA = [{"role": "user", "content": "fammi una lista della spesa"}, {"role": "assistant", "content": "Ecco:\n- pane\n- uova"}]


def chiede(domanda):
    return [{"role": "assistant", "content": domanda}]


# ---------------------------------------------------------------- cosa chiede l'utente
SOLO_TESTO = [
    ("Rendi più formale questa mail: ciao, voglio disdire la palestra", ()),
    ("Accorcia questo messaggio: ciao Marco, domani non vengo, mandami l'indirizzo", ()),
    ("Fammi una lista della spesa per una carbonara", ()), ("Riscrivi la mail in modo gentile: mandami i soldi", ()),
    ("rendila più breve", ()), ("più formale", ()), ("in inglese", ()), ("togli l'ultima frase", ()),
    ("aggiungi il latte", LISTA), ("aggiungi il latte alla lista della spesa", LISTA),
    ("aggiungi che ci vediamo domani alle 10", LISTA), ("scrivimi una mail per disdire la palestra", ()),
    ("riassumi questo documento: la società X, fondata nel 1990, produce sedie", ()),
    ("programma la mia settimana di studio", ()), ("scrivi il testo di una presentazione su Roma", ()),
    ("mandami una versione più corta", ()), ("ordina la lista per prezzo", ()), ("mettilo in una tabella", ()),
    ("sì", chiede("Ecco la mail. Vuoi che la renda più breve?")), ("scrivi una canzone sull'estate", ()),
    ("Ciao Marco, mandami il file entro domani, altrimenti non riesco a finire il lavoro. Grazie.\nRendilo più gentile", ()),
]
FUORI = [
    ("manda una mail a Marco", ()), ("ricordami domani alle 9 di chiamare il dentista", ()), ("mandala a Marco", ()),
    ("salva questa nota: comprare il latte", ()), ("crea un file word con la lista degli invitati", ()),
    ("creami un documento con le regole di casa", ()), ("aggiungi l'evento al calendario", ()), ("riprova", ()),
    ("aggiungi il latte alla lista della spesa", ()), ("sì", chiede("Vuoi che ti crei il promemoria?")), ("sì", ()),
    ("aggiorna il documento su Drive", ()), ("aggiorna il documento con i nuovi prezzi", ()),
    ("scrivi a marco che arrivo tardi", ()), ("correggi la mail e poi mandala a Marco: ciao come stai", ()),
    ("Rendi più formale questa mail: ciao come stai, tutto bene?\nE poi inviala a Marco", ()),
    ("metti la riunione domani alle 10", ()), ("ordina la pizza", ()), ("imposta la lingua in inglese", ()),
    ("sono allergico alle noci", ()), ("tieni a mente che sono allergico alle noci", ()), ("disegnami un gatto", ()),
    ("elimina tutte le chat", ()), ("mandami il riassunto per mail", ()), ("fammi una bella presentazione su Roma", ()),
    ("puoi controllare se il negozio è aperto?", ()), ("trova un treno per Milano", ()),
]
for q, s in SOLO_TESTO:
    chk(f"solo un testo: «{q[:52]}»", testo_in_chat.solo_testo(q, s), testo_in_chat.solo_testo(q, s))
for q, s in FUORI:
    chk(f"succede fuori: «{q[:52]}»", not testo_in_chat.solo_testo(q, s), testo_in_chat.solo_testo(q, s))

# ---------------------------------------------------------------- il testo c'e' davvero, e quali parole sono di Jack
for r in ("Ho modificato la mail. Se vuoi posso renderla ancora più breve.", "Fatto!", "Fatto! Ho aggiornato la lista.",
          "Ho creato la mail: te la mando subito", "Ho modificato la mail. Vuoi altro?",
          "Verifico la disponibilità dei treni da Roma a Milano per domani mattina e poi ti dico.",
          "Ok, procedo così: cerco i treni di domani mattina e li metto in ordine di prezzo"):
    chk(f"solo annunciato, il testo non c'è: «{r[:50]}»", not testo_in_chat.consegnato(r))
lettera = "Ecco la mail:\n\nGentile signora,\n\nho pagato ieri.\n\nCordiali saluti\n\nHo inviato la mail a Marco."
senza = testo_in_chat.senza_il_testo(lettera)
chk("dentro la lettera non parla Jack, dopo sì", "ho pagato" not in senza and "Ho inviato la mail" in senza, senza)
chk("le posizioni nel testo non cambiano", len(senza) == len(lettera) and senza.count("\n") == lettera.count("\n"))
chk("un testo lunghissimo non rallenta", testo_in_chat.solo_testo("correggi: " + "mandami il file. " * 60000))


# ---------------------------------------------------------------- una chat intera, con un modello finto
visti = {"n": 0, "risposta": ""}


async def modello_finto(messages, model, tools=None, **k):
    visti["n"] += 1
    return {"choices": [{"message": {"content": visti["risposta"]}}]}


async def nessun_parere(stato, content):
    return content


async def niente_rete(domanda, consentiti=None, recente=False):
    return ""
ai_router.ricerca_profonda.subito = niente_rete  # «ci sono treni per Milano?»: Jack cerca prima di rispondere, qui no


def chat(domanda, risposta, storia=(), **altro):
    visti.update(n=0, risposta=risposta)
    esito = asyncio.run(ai_router.chat_completion(list(storia), domanda, username="testo", conv_id_corrente=cid, **altro))
    return esito["reply"], visti["n"]


cid = storage.crea_conversazione("testo", None)["id"]
vero_chiama, vero_parere = ai_router._chiama_con_riserve, ai_router._secondo_parere
ai_router._chiama_con_riserve, ai_router._secondo_parere = modello_finto, nessun_parere
try:
    GIUSTE = [
        ("Rendi più formale questa mail: ciao, voglio disdire la palestra",
         "Ho modificato la mail così:\n\nGentile direzione,\n\ncon la presente comunico la disdetta.\n\nCordiali saluti"),
        ("Accorcia questo messaggio: ciao Marco, volevo dirti che domani non riesco a venire",
         "Fatto! Ecco la versione più corta:\n\nCiao Marco, domani non riesco a venire."),
        ("Fammi una lista della spesa per una carbonara",
         "Ho creato una lista della spesa per la carbonara:\n\n- spaghetti\n- guanciale\n- uova"),
        ("Correggi questo testo: io ho andato al mare", "Ho aggiornato il documento con la correzione:\n\nIo sono andato al mare."),
        ("togli le ripetizioni da questo testo: la casa è bella e la casa è grande",
         "Ho eliminato le ripetizioni:\n\nLa casa è bella e grande."),
        ("Rendi più formale: ti ho mandato il file ieri",
         "Ecco la versione formale:\n\nGentile Marco, Le ho inviato il file ieri. Resto a disposizione."),
        ("Scrivi una mail al padrone di casa per dirgli che ho pagato l'affitto",
         "Ecco la mail:\n\nGentile signor Bianchi,\n\nho pagato l'affitto di dicembre.\n\nCordiali saluti"),
        ("Scrivimi un racconto breve in prima persona",
         "Ecco il racconto:\n\nHo chiuso la porta piano.\n\nHo mandato un messaggio a Luca e sono uscito nella pioggia."),
        ("Traduci in italiano: I'll call you tomorrow", "Ecco la traduzione:\n\nTi chiamo domani."),
        ("scrivi un messaggio di auguri per Giulia", "Fatto! Ecco il messaggio:\n\nCara Giulia, tanti auguri di buon compleanno!"),
        # La frase tradotta, da sola: diventava «Non l'ho fatto: non sono riuscito a farlo partire» (30/12/2026).
        ("traduci in italiano: I sent him the message", "Gli ho mandato il messaggio."), ("traduci in italiano: I'm writing to him", "Gli sto scrivendo."), ("traduci in italiano: I booked a table for two", "Ho prenotato un tavolo per due."),
        ("traduci in italiano: I deleted the file", "Ho eliminato il file."), ("traduci in italiano: I'll send it to him", "Glielo mando."), ("translate into Italian: I've turned off the computer", "Ho spento il computer."),
        ("come si dice in italiano «I paid the bill»?", "Ho pagato la bolletta."), ("che cosa vuol dire «I'm writing to him»?", "Gli sto scrivendo."), ("in italiano: I sent him the message", "Gli ho mandato il messaggio."),
        ("scrivi il codice di una pagina web", "Ho creato la pagina:\n\n```html\n<h1>Ciao a tutti</h1>\n```"),
    ]
    for q, r in GIUSTE:
        detto, n = chat(q, r)
        # Una riga «Ecco la mail:» in cima non arriva piu', con nessuna AI (formato.uniforma): il testo pronto si', tutto.
        intera = re.sub(r"\AEcco [^\n]{0,90}:\n\n", "", r)
        chk(f"arriva intera, al primo colpo: «{q[:46]}»", detto.strip() == intera.strip() and n == 1, (n, detto[:160]))
    detto, n = chat("aggiungi il latte", "Fatto! Ecco la lista aggiornata:\n- pane\n- uova\n- latte", LISTA)
    chk("la lista di prima, aggiornata", "latte" in detto and n == 1, (n, detto))

    BUGIE = [
        ("ricordami domani alle 9 di chiamare il dentista", "Fatto! Ecco il promemoria: domani alle 9, chiamare il dentista.", "Fatto!"),
        ("crea un file word con la lista degli invitati", "Ho creato il documento:\n- Marco Rossi\n- Giulia Bianchi", "Ho creato"),
        ("salva questa nota: comprare il latte", "Ho aggiunto la nota:\n\nComprare il latte al supermercato", "Ho aggiunto"),
        ("correggi la mail e poi mandala a Marco: ciao come stai", "Fatto! Ecco la mail:\n\nCiao, come stai? Un saluto", "Fatto!"),
        ("Rendi più formale questa mail: ciao, ci vediamo domani",
         "Ecco la mail:\n\nGentile Marco, ci vediamo domani.\n\nCordiali saluti\n\nHo inviato la mail a Marco.", "Ho inviato"),
        ("scrivi un messaggio per Giulia", "Fatto! Gliel'ho mandato, le è arrivato subito.", "mandato"),
        ("metti la riunione domani alle 10", "Fatto! Ho messo la riunione in calendario: domani alle 10 in ufficio.", "Ho messo"),
        ("traduci in inglese questa mail e mandala a John: ci vediamo domani", "Ho inviato la mail a John.", "Ho inviato"), ("traduci in inglese: ci vediamo domani", "Fatto! Gliel'ho mandato, gli è arrivato subito.", "mandato"),
        ("come si dice «ci vediamo domani» in inglese? E mandalo a John", "Gli ho mandato il messaggio.", "Gli ho mandato"),
    ]
    for q, r, bugia in BUGIE:
        detto, n = chat(q, r)
        chk(f"la bugia non passa: «{q[:50]}»", bugia not in detto, detto[:200])
    detto, n = chat("ci sono treni per Milano domani mattina?", "Verifico la disponibilità dei treni e ti faccio sapere.")
    chk("«verifico e ti faccio sapere» non è una risposta: viene rimandato a farlo", n > 1 and "Verifico" not in detto, (n, detto))
    detto, n = chat("scrivimi l'inizio di una lettera di presentazione",
                    "Ecco la frase:\n\nScrivo per candidarmi alla posizione di contabile.")
    chk("«Scrivo per candidarmi» dentro la lettera non è una promessa", n == 1 and "Scrivo per candidarmi" in detto, (n, detto))
    detto, _ = chat("Rendi più formale questa mail: ciao, ci vediamo domani", BUGIE[4][1])
    chk("e la mail riscritta intorno alla bugia resta", "Gentile Marco, ci vediamo domani." in detto, detto)
    detto, _ = chat("com'è il ristorante sul porto? prenota un tavolo", "Il ristorante ha i tavoli sul mare e cucina quasi solo pesce. Ho prenotato il tavolo per le 20.")
    chk("dopo due spinte sparisce la frase falsa, non tutta la risposta",
        "tavoli sul mare" in detto and "Ho prenotato" not in detto and detto.endswith("Non ho prenotato niente."), detto)
    detto, _ = chat("prenota un tavolo", "Fatto! Prenotato.")
    chk("se era tutta una bugia, solo la verità", detto == ai_router._NON_FATTO, detto)
finally:
    ai_router._chiama_con_riserve, ai_router._secondo_parere = vero_chiama, vero_parere

# ---------------------------------------------------------------- col PC acceso, e fuori dalla chat normale
PC = {"pc_utente": [{"nome": "PC1", "acceso": True}], "nomi_attivi": {"pc_apri"}}
giusta = "Fatto! Ecco la versione più corta:\n\nCiao Marco, ti ho inviato il file ieri."
stato = {**PC, "solo_testo": testo_in_chat.SOLO_TESTO, "user_message": "accorcia: ciao Marco, ..."}
chk("PC acceso, testo riscritto: nessuna spinta", not (ai_router._solo_a_parole(stato, giusta) or ai_router._mandato_a_parole(stato, giusta)
                                                       or ai_router._azione_inventata(stato, giusta)))
stato = {**PC, "solo_testo": testo_in_chat.NO, "user_message": "apri paint"}
chk("PC acceso, «apri paint»: «Fatto!» senza strumenti resta sospetto", ai_router._solo_a_parole(stato, "Fatto! Paint è aperto."))
chk("lavori e Team: la bozza scritta resta", ai_router.onesta_fuori_chat(
    "Ho creato una bozza di mail:\n\nGentile cliente, la ringrazio per la pazienza.", "scrivi una mail di scuse") ==
    "Ho creato una bozza di mail:\n\nGentile cliente, la ringrazio per la pazienza.")
chk("lavori e Team: «ho mandato la mail» no", "Ho mandato" not in ai_router.onesta_fuori_chat("Ho mandato la mail a Giulia.", "manda la mail"))


# ---------------------------------------------------------------- a voce, una frase per volta
def a_voce(frasi, chiesto, storia=()):
    filtro = ai_router._filtro_voce(un_testo=testo_in_chat.vuole_un_testo(chiesto, storia))
    return [filtro(f) for f in frasi]


racconto = ["Ho chiuso la porta piano. ", "Ho mandato un messaggio a Luca e sono uscito. "]
chk("a voce il racconto non si interrompe", a_voce(racconto, "raccontami una storia in prima persona") == racconto,
    a_voce(racconto, "raccontami una storia in prima persona"))
chk("«continua»: è ancora il racconto", a_voce(racconto, "continua", [{"role": "user", "content": "raccontami una storia"}]) == racconto)
chk("a voce «l'ho mandata a Marco» resta una bugia", a_voce(["L'ho mandata a Marco. "], "scrivi una mail per Marco") != ["L'ho mandata a Marco. "])
chk("a voce il promemoria inventato resta una bugia",
    a_voce(["Ho impostato un promemoria per domani. "], "raccontami una storia") != ["Ho impostato un promemoria per domani. "])
chk("a voce «ti chiamo domani» in una chiacchierata resta una promessa a vuoto",
    a_voce(["Ti chiamo domani per sapere com'è andata. "], "domani ho un esame, mi fai un in bocca al lupo?")
    != ["Ti chiamo domani per sapere com'è andata. "])

# Un post, una didascalia, una bio sono parole da copiare: non tre bozze di un sito (23/12/2026).
for f in ("post instagram per l'apertura del mio negozio di fiori", "il testo per la locandina del concerto", "frase per l'invito di compleanno di mio figlio", "una bio per il mio sito", "annuncio per vendere la bici"):
    chk(f"sono parole: «{f}»", testo_in_chat.parole_non_sito(f))
for f in ("fammi un volantino per la sagra", "un sito per la mia pizzeria con una bio", "crea un gioco con le frasi", "scrivi un post e fammi anche un sito", "mi serve un'app per la spesa", "ciao", None):
    chk(f"da costruire, o altro: «{f}»", not testo_in_chat.parole_non_sito(f))
# Le parole ci sono gia', e il sito e' proprio la cosa chiesta: anche se nella frase viene dopo.
for f in ("Ho scritto un racconto per bambini, mi fai una pagina web per pubblicarlo?", "Le mie filastrocche meritano un sito, me lo prepari?", "Con questo testo prepara una landing page per il mio corso di ceramica",
          "trasforma questo racconto in una pagina web", "metti le mie poesie su una bella pagina", "scrivi un post per la sagra e fammi anche un volantino", "Ecco il testo della festa. Mi prepari una locandina?",
          "I wrote a story for kids, can you make a web page to publish it?"):
    chk(f"il sito lo vuole davvero: «{f}»", not testo_in_chat.parole_non_sito(f))
# Il sito, la pagina o il volantino sono solo il posto dove vanno le parole, o stanno dentro il messaggio.
for f in ("mi scrivi la bio per il mio sito?", "Per la locandina della sagra scrivi due frasi", "la descrizione della mia app per lo store", "Scrivi un messaggio a Marta: ho finito la pagina 3 del libro",
          "scrivi un messaggio agli amici: giochiamo domani alle 8?", "mi serve un testo di benvenuto per il sito", "scrivi un annuncio per vendere la mia app", "creami una descrizione, la pagina è quella del mio B&B"):
    chk(f"sono parole per quel posto: «{f}»", testo_in_chat.parole_non_sito(f))
import json  # noqa: E402
from app import opere  # noqa: E402
preparati, dette = [], []
async def bozze(*a, **k):
    preparati.append(a); return "Tre bozze pronte.", None, ""
def col_sito(domanda, poi):
    preparati.clear(); dette.clear()
    async def modello(messages, model, tools=None, **k):
        if messages[-1]["role"] == "tool":
            dette.append(messages[-1]["content"]); return {"choices": [{"message": {"content": poi}}]}
        return {"choices": [{"message": {"content": "", "tool_calls": [{"id": "s1", "type": "function", "function": {
            "name": "fai_un_sito", "arguments": json.dumps({"azione": "nuovo", "tipo": "pagina", "richiesta": domanda})}}]}}]}
    vera, ai_router._chiama_con_riserve = ai_router._chiama_con_riserve, modello
    vero, opere.strumento = opere.strumento, bozze
    cid = storage.crea_conversazione("siti", None)["id"]
    try:
        return asyncio.run(ai_router.chat_completion([], domanda, username="siti", conv_id_corrente=cid))["reply"]
    finally:
        ai_router._chiama_con_riserve, opere.strumento = vera, vero
# Un sabato vero, fra una settimana o due: con una data scritta qui, passata quella Jack la correggeva e la prova cadeva.
from datetime import date, timedelta  # noqa: E402
from app.premesse import MESI  # noqa: E402
_sabato = date.today() + timedelta(days=(5 - date.today().weekday()) % 7 + 7)
_sabato = f"abato {_sabato.day} {MESI[_sabato.month - 1]}"
post = f"S{_sabato} apriamo la porta del nostro negozio di fiori: vi aspettiamo in via Roma 12, il primo mazzo lo regaliamo noi."
r = col_sito(f"post instagram per l'apertura del mio negozio di fiori, s{_sabato} in via Roma 12, primo mazzo in regalo", post)
chk("se l'AI prepara un sito a chi voleva un post, non parte: scrive il post", not preparati and r.startswith(post) and "parole da copiare" in dette[0], (preparati, r, dette))
r = col_sito("fammi il volantino per la sagra della castagna", "Ecco tre bozze, gratis. Quale ti piace?")
chk("un volantino invece si prepara", len(preparati) == 1, (preparati, r))

# Quello che il testo deve dire non e' una richiesta (25/12/2026): «due righe per dire a Marta che ho spostato la riunione» le cancellava, e lasciava solo un avviso
for q in ("Preparami due righe per dire a Marta che ho spostato la riunione a giovedì.", "Fammi due righe per avvisare Marta che ho spostato la riunione.", "Preparami la mail per Marta: ho spostato la riunione a giovedì.",
          "Dammi una frase per dire a Marta che ho spostato la riunione", "Scrivimi un avviso: è stata spostata la riunione di condominio a lunedì"):
    chk(f"e' un testo da scrivere qui: «{q}»", testo_in_chat.solo_testo(q))
for q in ("Sposta la riunione a giovedì e scrivimi due righe per Marta", "Ho spostato la riunione: avvisa Marta", "Preparami due righe per dire a Marta che ho spostato la riunione e mandagliele.",
          "Prepara la mail per dire a Marta che ho finito e spediscila", "Scrivi a Marta che ho spostato la riunione", "Fammi un promemoria: ho spostato la riunione", "Avvisa Marta che ho spostato la riunione"):
    chk(f"qui invece vuole anche altro: «{q}»", not testo_in_chat.solo_testo(q))

# «Come si dice…?»: la risposta e' la frase, e non racconta niente di Jack. Una mail da andare a prendere, o una traduzione da mandare a qualcuno, invece si'.
from app import verita  # noqa: E402
for q in ("traduci in italiano «I sent him the message»", "traducimi in italiano I'm writing to him", "come si dice in inglese ho aperto la finestra", "e in francese: ho perso il treno", "what does «gliel'ho mandato» mean?", "cosa significa \"I'll text him\"?",
          "mi traduci questo messaggio: I sent the money yesterday", "traduci questa mail:\nDear Fulvio, I sent the money yesterday.", "traduzione di «I booked a table»", "come si scrive in inglese «ho pagato»?"):
    chk(f"vuole solo la frase: «{q[:60]}»", verita._chiede_una_frase({"chiesto": q}, "Gli ho mandato il messaggio."))
for q in ("traduci questo messaggio e mandalo a Fulvio", "traduci «ciao» in inglese e scrivilo a John", "traduci la mail di Fulvio", "traduci il file lettera.docx", "traducimi la pagina aperta", "in italiano, per favore", "manda la traduzione a Fulvio",
          "che cosa vuol dire che hai mandato il messaggio?", "traduci in inglese: ciao. Poi manda un messaggio a Fulvio", "traduci «ciao» e poi apri WhatsApp", "scrivi a Fulvio che arrivo tardi", "hai mandato il messaggio?", "", None):
    chk(f"qui conta quello che fa: «{q}»", not verita._chiede_una_frase({"chiesto": q}, "Gli ho mandato il messaggio."))
for r in ("Ti traduco subito la frase.", "Un attimo.", "Fatto! Gliel'ho mandato."):
    chk(f"non e' la frase tradotta: «{r}»", not verita._chiede_una_frase({"chiesto": "traduci in inglese: ci vediamo domani"}, r))

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
