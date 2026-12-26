"""«Cosa c'e' di nuovo in Jack?»: le novita' vere arrivano accanto alla domanda, a ogni AI (24/12/2026).

Prima non ne arrivava nessuna: nelle istruzioni sono decine di paragrafi e si toglievano tutti. E «ci sono novita' sul bonus mobili?» passava per una
domanda su Jack: l'AI riceveva tutto quello che Jack sa di se'."""
import os
import pathlib
import re
import sys
import time

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update({k: "" for k in ("OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "GOOGLE_API_KEY", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN",
                                   "ANTHROPIC_API_KEY", "SUPABASE_URL", "SUPABASE_KEY", "DATI_LOCALI")})
os.environ.setdefault("SECRET_KEY", "t")
sys.path.insert(0, str(RADICE))

import asyncio  # noqa: E402

from app import ai_router, provider_ai, richieste_leggere, ultime_novita as u  # noqa: E402

bene = True


def ok(vero, che, extra=""):
    global bene
    bene = bene and bool(vero)
    print("ok  " if vero else "FAIL", che, "" if vero else extra)


GIRO = (RADICE / "static" / "novita.js").read_text(encoding="utf-8")
ok(len(u._PASSO.findall(GIRO)) == GIRO.count('{ id: "'), "il giro guidato si legge tutto (ogni passo: id per primo, poi titolo e testo uno dopo l'altro, fra virgolette doppie)", (len(u._PASSO.findall(GIRO)), GIRO.count('{ id: "')))
ultime = u.ultime(8)
ok(len(ultime) == 8 and all(t and d and len(d) < 420 for t, d in ultime), "ci sono otto novita', brevi", ultime)
ok(ultime[0][0] in GIRO[:GIRO.find("titolo:", GIRO.find('{ id: "')) + 200], "la prima e' la piu' recente", ultime[0])
tutte = " ".join(f"{t} {d}" for t, d, _ in u._giro())
ok("Gestione" not in tutte and "gestione" not in re.findall(r'data-sezione="([a-z]+)"', GIRO), "niente novita' sulla Gestione, che non c'e' piu'")
ok("\\" not in tutte and "${" not in tutte, "nessun segno del codice nelle frasi", re.findall(r".{20}(?:\\|\$\{).{20}", tutte)[:3])
ok(len(u.ultime(500, False)) < len(u.ultime(500, True)) and "manuale controllato" not in " ".join(d for _, d in u.ultime(500, False)), "a chi non usa Jack in italiano non si promette il manuale, che e' per l'Italia")

SI = ("cosa c'è di nuovo in Jack?", "Quali sono le ultime novità dell'app?", "ti sei aggiornato, che cambia?", "hai funzioni nuove?", "cosa vi siete inventati stavolta?", "cosa hanno aggiunto a jack ultimamente?",
      "Ho visto che l'app si è aggiornata: cosa cambia?", "che novtà ci sono in jack", "sei cambiato in qualcosa dall'ultima volta?", "cosa sai fare di nuovo?", "In quest'app avete messo qualcosa di recente?",
      "sono mesi che non apro Jack, cosa mi sono perso?")
for f in SI:
    ok(u.chiede(f) in ("jack", "magari"), f"«{f}»: chiede le novita' di Jack", u.chiede(f))
for f in ("novità?", "Ciao! Che c'è di nuovo?", "che novità ci sono questa settimana?", "salve, vorrei conoscere le novità"):
    ok(u.chiede(f) == "forse", f"«{f}»: le sue, e chiede se voleva le notizie", u.chiede(f))
    ok(u.chiede(f, [{"role": "user", "content": "parliamo della manovra"}]) != "forse", f"«{f}» a meta' di un discorso non cambia argomento")
NO = ("ci sono novità sul bonus mobili?", "mio figlio è di nuovo in ospedale", "hai novità da Marta?", "cosa c'è di nuovo al cinema?", "cosa cambia nell'ultimo aggiornamento di WhatsApp?", "jack è di nuovo bloccato",
      "da dopo l'aggiornamento Jack va lentissimo", "Jack, ci sono novità sullo sciopero di domani?", "ho cambiato telefono, come ritrovo le chat su Jack?", "l'app della banca si è aggiornata e non entro più",
      "la nuova versione di Excel cosa cambia?", "riforma del bollo auto, cosa cambia?", "Jack, che novità ci sono sul rimborso del treno?", "posso fermare gli aggiornamenti di Windows?", "jack rimetti di nuovo la sveglia alle sette",
      "ho cambiato l'olio, cosa devo controllare?", "", None, 12, "novità " * 80)
for f in NO:
    ok(u.chiede(f) == "", f"«{str(f)[:60]}»: parla d'altro", u.chiede(f))

for f in ("ci sono novità sul bonus mobili?", "novità sul concorso della scuola?", "mio figlio è di nuovo in ospedale"):
    ok(not ai_router._su_jack(f) and len(ai_router.novita_per(f)) < 12000, f"«{f}»: non si porta dietro quello che Jack sa di se'", len(ai_router.novita_per(f)))
for f in ("cosa sai fare?", "che novità ci sono?", "cosa c'è di nuovo in Jack?"):
    ok(ai_router._su_jack(f), f"«{f}»: parla di Jack")
ok(u.e_basta("Ciao Jack, che novità ci sono nella tua app?") and not u.e_basta("quali sono le novità di Jack e quanto costa il piano Plus?") and not u.e_basta("ci sono novità sul bonus mobili?"), "se chiede anche altro la guida di Jack resta")

nota = u.accanto("jack")
ok(nota.startswith("\n\n[Nota dell'app") and nota.endswith("]") and "\n\n" not in nota[2:] and nota.count("\n- ") == 8, "la nota e' una, con otto novita'", nota[:200])
ok(richieste_leggere.dieta.solo_sue("novità?" + nota) == "novità?", "le parole della nota non contano come parole sue")
ok(len(nota) < 3200 and len(u.accanto("jack", vocale=True)) < 1700 and "due o tre" in u.accanto("jack", vocale=True), "a voce ne arrivano meno", (len(nota), len(u.accanto("jack", vocale=True))))
ok("notizie del giorno" in u.accanto("forse") and "notizie del giorno" not in nota and "se no non parlarne" in u.accanto("magari") and u.accanto("") == "", "la nota cambia con la domanda")

# La strada intera: quello che arriva all'AI principale e a quelle di riserva.
visti = []


async def finta(messages, model, tools):
    visti.append((messages, tools))
    return {"choices": [{"message": {"role": "assistant", "content": "Va bene."}, "finish_reason": "stop"}], "usage": {}}


async def svelta(*_, **__):
    return {"choices": [{"message": {"role": "assistant", "content": "NO"}, "finish_reason": "stop"}], "usage": {}}


ai_router._chiama_con_riserve_subito, provider_ai.chiama = finta, svelta


def arriva(frase, storia=()):
    visti.clear()
    asyncio.run(ai_router.chat_completion(list(storia), frase, username=""))
    messaggi, strumenti = visti[0]
    riserve, _ = richieste_leggere.richiesta_per_riserve(messaggi, strumenti)
    return messaggi[0]["content"], messaggi[-1]["content"], riserve[0]["content"], riserve[-1]["content"]


prima = ultime[0][0]
for f in ("cosa c'è di nuovo in Jack?", "novità?", "ti sei aggiornato, che cambia?"):
    istruzioni, domanda, istruzioni_riserve, domanda_riserve = arriva(f)
    ok(prima in domanda and prima in domanda_riserve, f"«{f}»: le novita' arrivano a tutte le AI")
    ok("[Dal manuale di Jack" not in domanda and "COME FUNZIONA JACK" not in istruzioni, f"«{f}»: senza schede ne' guida, che qui non servono")
_, domanda, _, _ = arriva("ci sono novità sul bonus mobili?")
ok(prima not in domanda, "a chi chiede dei bonus le novita' di Jack non arrivano")

# A voce: la strada veloce riceve la nota, e non si ferma perche' «parla di Jack».
nota_a_voce = []


async def a_voce(*_, nota="", **__):
    nota_a_voce.append(nota)
    return "Adesso mi ricontrollo da solo."


ai_router.voce_veloce.rispondi = a_voce
detto = asyncio.run(ai_router.chat_completion([], "cosa c'è di nuovo in Jack?", username="", vocale=True))
ok(detto["reply"].startswith("Adesso") and nota_a_voce and prima in nota_a_voce[0] and "due o tre" in nota_a_voce[0], "a voce le novita' arrivano, e la risposta e' subito", (detto, nota_a_voce))

for t in ("novita " + " " * 280, "cosa " * 58, "novita " + "oggi " * 55, "jack " * 58, "novita " + "da quando ci siamo visti " * 11):
    da = time.perf_counter()
    u.chiede(t[:300])
    ok(time.perf_counter() - da < 0.2, f"veloce anche su «{t[:14]}…» ripetuto")

print("TUTTO OK" if bene else "QUALCOSA NON VA")
sys.exit(0 if bene else 1)
