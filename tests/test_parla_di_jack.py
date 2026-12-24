"""«Non riesco a entrare in Jack» parla di Jack; «Jack, come si toglie la ruggine?» lo chiama e basta. Alle prime risponde la sua guida senza le schede del manuale,
alle altre le schede senza la guida; nel dubbio restano tutte e due (24/12/2026)."""
import asyncio
import os
import sys
import time

os.environ.setdefault("SECRET_KEY", "test")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import istruzioni, parla_di_jack as p  # noqa: E402

falliti = 0


def ok(cond, nome):
    global falliti
    print(("ok   " if cond else "FAIL ") + nome)
    falliti += not cond


# --- Parla di lui: per nome.
for f in ("non riesco a entrare in Jack", "il codice di Jack è scaduto, e adesso?", "Ho cambiato telefono, dove ritrovo le chat di jack?", "jack mi chiede un codice che non arriva", "come si installa Jack sull'iphone?",
          "voglio disdire il piano di Jack", "vorrei scaricare tutto quello che Jack sa di me", "Jack non si apre da stamattina", "dopo l'aggiornamento Jack va lentissimo", "si è bloccato Jack", "quanto costa Jack?",
          "Jack quanto costa il piano Pro al mese", "non voglio che Jack mi chiami di notte", "ho collegato la posta a Jack ma non vede le mail nuove", "Jack legge i miei messaggi privati?", "posso pagare Jack con PayPal?",
          "Jack può leggere le mie mail?", "ho messo la password giusta e jack dice che è sbagliata", "sul pc nuovo Jack non parte", "Jack Team quante persone tiene?", "ho disinstallato jack per sbaglio", "Jack è gratis?"):
    ok(p.di_lui(f) and p.senza_chiamarlo(f) == f and istruzioni.guida_jack(f) != "", f"«{f}»: parla di Jack")
# --- Parla di lui: parlando con lui.
for f in ("quanto costa usarti?", "la tua app mi scalda il telefono", "come cancello le conversazioni che ho fatto con te", "quanto costa il piano plus?", "perché oggi sei così lento?", "che voce hai? vorrei cambiarla",
          "come cancello tutto quello che sai di me", "ti posso mettere sul telefono di mia madre?", "quanti messaggi mi restano oggi?", "usate i miei dati per addestrare qualcosa?"):
    ok(p.di_lui(f) and istruzioni.guida_jack(f) != "", f"«{f}»: parla di Jack anche senza nominarlo")
# --- Lo chiama e basta: per il resto dell'app e' la domanda di prima, e la guida non arriva.
for f, resta in (("Jack, come si toglie la ruggine dalle forbici?", "come si toglie la ruggine dalle forbici?"), ("ciao jack ho la caldaia che perde acqua", "ciao ho la caldaia che perde acqua"),
                 ("quanto dura il latte aperto, Jack?", "quanto dura il latte aperto ?"), ("quando si pota l'ulivo jack", "quando si pota l'ulivo"), ("Jack dimmi una ricetta con le zucchine", "dimmi una ricetta con le zucchine"),
                 ("Per Jack: a che temperatura si lava la lana?", "Per : a che temperatura si lava la lana?"), ("chi è Jack Nicholson?", "chi è Nicholson?")):
    ok(not p.di_lui(f) and p.senza_chiamarlo(f) == resta and istruzioni.guida_jack(f) == "", f"«{f}»: lo chiama e basta")
for f in ("Jack, come disdico la palestra?", "jack mi rimborsano il volo cancellato?", "Jack, mi serve la disdetta dell'affitto"):
    ok(not p.di_lui(f) and istruzioni.di_altri(f) and istruzioni.guida_jack(f) == "", f"«{f}»: dice di chi parla, e non è Jack")
# --- Chi fa le cose e' un altro, nominato prima o dopo: non si parla di Jack.
for f in ("jack mi ha detto il medico di camminare", "Jack funziona ancora il bonus per le finestre?", "jack mi chiede il padrone di casa due mensilità", "l'ascensore jack è fermo da una settimana", "la lavatrice jack non si apre",
          "Jack trova un volo per Vallerosa", "jack si è rotta la caldaia", "il mio cane Jack non mangia da ieri", "Jack il mio cane può mangiare l'uva?", "a che età si può vedere Jack lo squartatore", "che adattatore serve per il jack da 3,5",
          "jack è sicura l'acqua del rubinetto?", "come si paga jack il bollo", "Jack risponde l'inps la domenica?", "Jack fa male il ginocchio quando piove", "jack costa tanto rifare il tetto?"):
    ok(not p.di_lui(f), f"«{f}»: non parla di Jack")
# --- Nel dubbio tutto resta com'era: la guida e le schede.
for f in ("Jack non trovo più le notifiche", "da quando ho aggiornato jack i vocali partono muti", "jack aiuto sono fuori dal mio account sul pc nuovo", "che cosa non sa fare proprio Jack"):
    ok(not p.di_lui(f) and p.senza_chiamarlo(f) == f and istruzioni.guida_jack(f) != "", f"«{f}»: nel dubbio la guida resta")
# --- Le domande di tutti i giorni non c'entrano.
for f in ("come disdico la palestra?", "mi leggi questa mail?", "hai una ricetta con le uova?", "sai quanto dura il latte aperto?", "come cancello un account facebook", "il vostro dentista consiglia il filo?", "ti piace il mare?", "", "   ", "ok"):
    ok(not p.di_lui(f) and p.senza_chiamarlo(f) == f, f"«{f}»: non si parla di Jack")
for strano in (None, 12, ["Jack"], {"testo": "Jack"}):
    ok(p.di_lui(strano) is False and p.senza_chiamarlo(strano) is strano, f"{strano!r}: niente da capire, nessun errore")
_prima = [{"role": "user", "content": "non riesco a entrare in Jack"}, {"role": "assistant", "content": "Che cosa vedi sullo schermo?"}]
ok(istruzioni.guida_jack("dice codice errato", _prima) != "", "se il discorso di prima era su Jack la guida resta")
ok(istruzioni.guida_jack("e con l'aceto?", [{"role": "user", "content": "Jack, come tolgo la ruggine?"}]) == "", "se prima lo chiamava e basta no")

# --- Un testo enorme non rallenta niente.
da = time.perf_counter()
for pezzo in ("jack ", " ", ", ", "non mi ", "se jack si ", "che ti scrivo ", "il piano jack ", "ha dato "):
    for lungo in (1990, 200_000):
        testo = (pezzo * (lungo // len(pezzo) + 1))[:lungo]
        p.di_lui(testo), p.senza_chiamarlo(testo)
ok(time.perf_counter() - da < 3, f"testi enormi: {time.perf_counter() - da:.2f} s")

# --- Nel percorso vero: a chi parla di Jack niente schede, niente web, niente AI svelta; a chi lo chiama la scheda giusta.
from app import ai_router, manuale  # noqa: E402

ok(ai_router._su_jack("il codice di Jack è scaduto") and not ai_router._su_jack("Jack, come si toglie la ruggine?"), "per le istruzioni che riceve l'AI vale la stessa regola")
visti, chieste = [], []
vere = manuale.scelte, ai_router._smista_e_cerca, ai_router._chiama_con_riserve


async def _finta_smista(*a, **k):
    chieste.append(a[0])
    return None, None, ""


async def _finta_ai(messages, model, tools=None, *a, **k):
    visti.append(messages)
    return {"choices": [{"message": {"role": "assistant", "content": "Ecco come si fa: apri le impostazioni e segui i passi scritti lì."}}]}


manuale.scelte = lambda *a, **k: ([], [(1.0, {"nome": "SPID: password dimenticata", "sapere": "Si recupera dal sito del gestore SPID.", "chiede": []})])
ai_router._smista_e_cerca, ai_router._chiama_con_riserve = _finta_smista, _finta_ai
try:
    for f, scheda in (("il codice di Jack è scaduto, come faccio a entrare?", False), ("Jack, il codice dello spid è scaduto, come faccio a entrare?", True)):
        visti.clear(), chieste.clear()
        asyncio.run(ai_router.chat_completion([], f, username="prova_parla"))
        tutto = " ".join(str(m.get("content")) for m in (visti[0] if visti else []))
        ok(bool(visti) and (bool(chieste) or "gestore SPID" in tutto) is scheda, f"«{f}»: {'si guardano le schede' if scheda else 'niente schede e niente web'}")
finally:
    manuale.scelte, ai_router._smista_e_cerca, ai_router._chiama_con_riserve = vere

print("TUTTO OK" if not falliti else f"{falliti} FALLITI")
sys.exit(1 if falliti else 0)
