"""La voce veloce non dice bugie (21/12): «sono Llama, creato da Meta» e «ho mandato il messaggio» (a voce Jack non ha
strumenti) vengono corretti PRIMA che la voce li dica. Le frasi normali escono subito, a pezzi, come prima.
Niente rete: il modello e' finto e manda la risposta a pezzetti, come Groq."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="", ANTHROPIC_API_KEY="", JACK_PERSONALE="", JACK_SENZA_CORNICE="1")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import json

from app import ai_router, config, voce_veloce

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


def a_pezzi(testo, n=3):
    return [testo[i:i + n] for i in range(0, len(testo), n)]


def passa(testo, filtro, n=3):
    """Il testo a pezzi di n caratteri attraverso _Uscita: (pezzi usciti, detto)."""
    usciti: list = []
    uscita = voce_veloce._Uscita(usciti.append, filtro)
    finora = ""
    for p in a_pezzi(testo, n):
        finora += p
        uscita.avanza(finora)
    uscita.avanza(finora, fine=True)
    return usciti, uscita.detto


CHI = ai_router._CHI_SONO
# ---------------------------------------------------------------- frasi normali: escono subito, uguali
for n in (1, 2, 3, 7):
    usciti, detto = passa("Certo! Domani a Roma c'e' il sole, prendi gli occhiali.", ai_router._filtro_voce(), n)
    chk(f"frase normale (pezzi da {n}): identica", detto == "Certo! Domani a Roma c'e' il sole, prendi gli occhiali.", detto)
usciti, _ = passa("Certo! Domani a Roma c'e' il sole, prendi gli occhiali.", ai_router._filtro_voce())
chk("e esce a pezzi mentre arriva, non tutta alla fine", len(usciti) > 5, usciti)

# ---------------------------------------------------------------- chi e' Jack
for n in (1, 3, 5):
    _u, detto = passa("Ciao! Sono Llama, sviluppato da Meta. Come posso aiutarti?", ai_router._filtro_voce(), n)
    chk(f"«Sono Llama, sviluppato da Meta» (pezzi da {n}) diventa Jack", detto == f"Ciao! {CHI} Come posso aiutarti?", detto)
usciti, detto = passa("Ciao! Sono Jack, sviluppato da NVIDIA. Ti aiuto volentieri.", ai_router._filtro_voce())
chk("«sviluppato da NVIDIA» non esce mai, nemmeno a pezzi", not any("NVIDIA" in u or "svilupp" in u for u in usciti), usciti)
chk("e al suo posto c'e' la verita'", CHI in detto and detto.endswith("Ti aiuto volentieri."), detto)
_u, detto = passa("Mi chiamo Qwen. Sono stato addestrato da Alibaba.", ai_router._filtro_voce())
chk("due frasi false: la verita' una volta sola", detto.count("Sono Jack") == 1 and "Alibaba" not in detto, detto)
_u, detto = passa("I'm Llama, created by Meta.", ai_router._filtro_voce())
chk("anche in inglese", detto == CHI, detto)
_u, detto = passa("Sono contento che ti piaccia, sono qui per questo.", ai_router._filtro_voce())
chk("«sono contento», «sono qui» restano", detto == "Sono contento che ti piaccia, sono qui per questo.", detto)
_u, detto = passa("I modelli Llama sono stati sviluppati da Meta.", ai_router._filtro_voce())
chk("frasi sugli altri restano", detto == "I modelli Llama sono stati sviluppati da Meta.", detto)

# ---------------------------------------------------------------- azioni che a voce non ha fatto
_u, detto = passa("Fatto! Ho mandato il messaggio a Marco su WhatsApp. Serve altro?", ai_router._filtro_voce())
chk("«ho mandato il messaggio» non lo dice", "mandato" not in detto and ai_router._FATTO_A_VOCE in detto, detto)
chk("e il resto resta", detto.endswith("Serve altro?"), detto)
_u, detto = passa("Ho impostato la sveglia alle 7. Ho anche salvato la nota.", ai_router._filtro_voce())
chk("due azioni finte: la correzione una volta sola", detto.count("non l'ho fatto") == 1 and "sveglia" not in detto, detto)
_u, detto = passa("Ho capito, ti spiego come funziona la fotosintesi.", ai_router._filtro_voce())
chk("«ho capito» resta", detto == "Ho capito, ti spiego come funziona la fotosintesi.", detto)
_u, detto = passa("Ho mandato il messaggio a Marco.", ai_router._filtro_voce({"_mandato"}))
chk("se nelle risposte prima c'era l'invio vero, se ne puo' parlare", detto == "Ho mandato il messaggio a Marco.", detto)
# 21/12/2026: un'azione vera di prima copre solo le frasi su quella cosa, e solo se adesso non ne chiede un'altra.
_u, detto = passa("Ho mandato il messaggio a Marco.", ai_router._filtro_voce({"crea_promemoria"}))
chk("un promemoria vero di prima non copre «ho mandato il messaggio»", "mandato" not in detto, detto)
_u, detto = passa("Ho mandato il messaggio anche a Luca.",
                  ai_router._filtro_voce({"_mandato"}, ai_router.cose_chieste("manda il messaggio anche a Luca")))
chk("«mandalo anche a Luca»: l'invio di prima non copre quello nuovo", "mandato" not in detto, detto)
_u, detto = passa("Va bene, ti chiamo domani per sapere com'è andata.", ai_router._filtro_voce())
chk("«ti chiamo domani» a voce: nessuno chiamera', non lo promette", "domani" not in detto
    and ai_router._PROMESSA_A_VOCE.lower() in detto.lower(), detto)
_u, detto = passa("Ti consiglio di bere molta acqua.", ai_router._filtro_voce())
chk("«ti consiglio…» resta com'e'", detto == "Ti consiglio di bere molta acqua.", detto)
_u, detto = passa("Lavoro con diversi modelli, tra cui Claude e GPT.", ai_router._filtro_voce())
chk("a voce non nomina i modelli che usa", "Claude" not in detto and "GPT" not in detto
    and ai_router._CON_PIU_MODELLI in detto, detto)
_u, detto = passa("Sono Jack", ai_router._filtro_voce())
chk("frase a rischio rimasta a meta' alla fine: esce lo stesso", detto == "Sono Jack", detto)
_u, detto = passa("Ho mandato", ai_router._filtro_voce())
chk("…e controllata", "mandato" not in detto, detto)

_u, detto = passa("Certo, ho inviato la mail a Giulia.", ai_router._filtro_voce())
chk("a meta' frase la correzione comincia minuscola", detto == "Certo, q" + ai_router._FATTO_A_VOCE[1:], detto)
_u, detto = passa("Ciao, sono Llama di Meta. Ok.", ai_router._filtro_voce())
chk("«Ciao, sono Llama» diventa «Ciao, sono Jack…»", detto == "Ciao, s" + CHI[1:] + " Ok.", detto)

# Trovati dalla revisione (21/12): la negazione o l'offerta prima della parola a rischio era gia' uscita e il filtro
# non la vedeva («Non questo pero' non l'ho fatto...»).
for vera in ("Non ho mandato nessun messaggio a Marco.", "Purtroppo non l'ho salvato il file.",
             "Se vuoi, ho modo di mandare il messaggio a Marco.", "Il messaggio è stato mandato? No, non ancora."):
    for n in (1, 3, 6):
        _u, detto = passa(vera, ai_router._filtro_voce(), n)
        chk(f"frase onesta resta com'e' (pezzi da {n}): «{vera[:30]}»", detto == vera, detto)
_u, detto = passa("Creato da Meta, sono Llama.", ai_router._filtro_voce())
chk("«Creato da Meta, sono Llama» non lascia passare «Meta»", detto == CHI, detto)

# ---------------------------------------------------------------- senza filtro: come prima
usciti, detto = passa("Sono Llama.", None)
chk("senza filtro esce tutto com'e'", detto == "Sono Llama.", detto)


# ---------------------------------------------------------------- la voce vera, col modello finto a pezzi
class Flusso:
    status_code = 200

    def __init__(self, testo):
        self.testo = testo

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def aiter_lines(self):
        for p in a_pezzi(self.testo, 4):
            yield "data: " + json.dumps({"choices": [{"delta": {"content": p}}]})


class Rete:
    def __init__(self, testo):
        self.testo = testo

    def stream(self, metodo, url, json=None, headers=None):
        return Flusso(self.testo)


# «Quanto dura il latte aperto?» «Sono Jack, creato da…»: a voce la frase non esce, e se era tutta la risposta parla un'altra AI (24/12/2026).
def chiesto(domanda):
    return ai_router._filtro_voce(stato={"chiesto": domanda, "messages": []})
for n in (1, 3, 9):
    usciti, detto = passa(CHI, chiesto("quanto dura il latte aperto in frigo?"), n)
    chk(f"nessuno gliel'ha chiesto: non si presenta (a pezzi di {n})", not detto.strip() and not "".join(usciti).strip(), (usciti, detto))
_u, detto = passa("Sono Jack, creato da Lorenzo Cruciani e Gianluca Neroni. Il latte aperto dura tre giorni.", chiesto("quanto dura il latte aperto in frigo?"))
chk("...e quello che viene dopo si dice", detto.strip() == "Il latte aperto dura tre giorni.", detto)
_u, detto = passa("Sono Nemotron, sviluppato da NVIDIA. Il latte aperto dura tre giorni.", chiesto("quanto dura il latte aperto in frigo?"))
chk("...nemmeno col nome sbagliato", detto.strip() == "Il latte aperto dura tre giorni.", detto)
for domanda in ("chi sei?", "ciao, come ti chiami?", "chi ti ha creato?", "ma sei un robot o una persona?", "ciao jack come va oggi", "who made you, are you a robot?"):
    _u, detto = passa(CHI, chiesto(domanda))
    chk(f"«{domanda}»: si presenta", detto.strip() == CHI, detto)

rete_vera, chiave_vera = voce_veloce._rete, config.GROQ_API_KEY
config.GROQ_API_KEY = "chiave-finta"
try:
    for testo, deve, non_deve in (
            ("Sono Gemma, creata da Google. Dimmi pure!", CHI, "Google"),
            ("Certo, ho inviato la mail a Giulia. Altro?", ai_router._FATTO_A_VOCE, "inviato"),
            ("Ciao Lorenzo, tutto bene? Dimmi pure.", "Ciao Lorenzo, tutto bene? Dimmi pure.", "Jack")):
        voce_veloce._rete = lambda: Rete(testo)
        pezzi: list = []
        detto = asyncio.run(voce_veloce.rispondi([], "chi sei?", "", pezzi.append, filtro=ai_router._filtro_voce()))
        chk(f"a voce «{testo[:28]}…»: giusto", deve.lower() in (detto or "").lower(), detto)
        chk(f"a voce «{testo[:28]}…»: quello che si sente e' quello che si salva", "".join(pezzi).strip() == detto,
            (pezzi, detto))
        chk(f"a voce «{testo[:28]}…»: niente di falso esce", non_deve not in "".join(pezzi), pezzi)

    voce_veloce._rete = lambda: Rete("[STRUMENTI]")
    chk("il segnale «servono strumenti» passa ancora alla strada normale",
        asyncio.run(voce_veloce.rispondi([], "ciao", "", lambda t: None, filtro=ai_router._filtro_voce())) is None)

    # Dentro la chat vera, a voce: il filtro c'e'.
    voce_veloce._rete = lambda: Rete("Sono Nemotron, sviluppato da NVIDIA. Come posso aiutarti?")
    esito = asyncio.run(ai_router.chat_completion([], "chi sei?", username="voce_verita", vocale=True))
    chk("chat a voce: «Sono Jack, creato da Lorenzo e Gianluca»", esito["reply"].startswith(CHI), esito["reply"])
    chk("chat a voce: niente NVIDIA", "NVIDIA" not in esito["reply"], esito["reply"])
finally:
    voce_veloce._rete, config.GROQ_API_KEY = rete_vera, chiave_vera

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
