"""Tris, impiccato, indovina il numero, sasso carta forbici (app/giochi.py, 1/1/2027): Jack non bara e non perde il filo. Senza AI e senza rete."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="", NVIDIA_API_KEY="", GROQ_API_KEY="")
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import pathlib
import re
import sys
import time
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router, config, giochi as G  # noqa: E402
assert not config.SUPABASE_URL
male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:700])


def dopo(prima, t, **k):
    return G.risposta(t, [{"role": "user", "content": "x"}, {"role": "assistant", "content": prima}], **k)


for q, inizio in (("giochiamo a tris", "Tu sei"), ("tris", "Tu sei"), ("giochiamo all'impiccato?", "Ho pensato una parola"), ("ti va di giocare a sasso carta forbici", "La mia mossa"), ("sasso, carta, forbici!", "La mia mossa"), ("giochiamo a indovina il numero", "Ho pensato un numero"),
                  ("indovina il numero da 1 a 1000", "Ho pensato un numero **da 1 a 1000**"), ("ho pensato un numero, indovinalo", "È **50**?"), ("facciamo una partita a tris con me", "Tu sei")):
    chk(q, G.risposta(q, []).startswith(inizio), G.risposta(q, []))
for q in ("crea il gioco del tris", "fammi un'app per giocare a tris", "come si gioca a tris?", "fammi un tris da stampare", "chi ha inventato l'impiccato", "5", "a", "sì", "carta", "indovina chi viene a cena", "giochiamo a scacchi", "tris di primi ricetta", "carta forbici e colla", "numero"):
    chk(f"tace: {q}", not G.risposta(q, []) and not dopo("Ecco la ricetta. Un'altra?", q), G.risposta(q, []))

# Il numero: si trova sempre dimezzando, e non cambia mai
for massimo in (100, 1000):
    for _ in range(40):
        r, a, b, k = G.risposta(f"indovina il numero da 1 a {massimo}", []), 1, massimo, 0
        while "Esatto" not in r and k < 12:
            n = (a + b) // 2
            r = dopo(r, str(n)); k += 1
            a, b = (n + 1, b) if r.startswith("Più alto") else (a, n - 1) if r.startswith("Più basso") else (a, b)
        if "Esatto" not in r or f"Ci hai messo {k} tentativ" not in r:
            chk(f"indovina il numero fino a {massimo}", False, (r, k)); break
chk("indovina il numero: 80 partite finite, tentativi contati bene", True)
r = G.risposta("indovina il numero", [])
chk("a parole, e con un messaggio che non c'entra si passa all'AI", dopo(r, "cinquanta") and not dopo(r, "che tempo fa domani?") and dopo(r, "mi arrendo").startswith("Era **"), dopo(r, "cinquanta"))
chk("fuori dai limiti non conta", "tentativo 1" in dopo(r, "500"), dopo(r, "500"))
for n in (1, 37, 100):   # il numero lo pensa l'utente
    r, k = G.risposta("ho pensato un numero, indovinalo", []), 0
    while "Indovinato" not in r and k < 10:
        x = int(re.search(r"È \*\*(\d+)", r)[1]); k += 1
        r = dopo(r, "sì" if x == n else "più alto" if n > x else "no, più basso")
    chk(f"indovina il {n}", f"era **{n}**" in r and k <= 7, (r, k))
chk("se le risposte non tornano lo dice", "Non torna" in dopo("È **50**? Dimmi sì, più alto o più basso.\n\nTentativo 6, so che sta fra 50 e 50", "più alto"))

# Sasso carta forbici: la mossa e' decisa prima, ed e' a caso
mosse, esiti = Counter(), Counter()
for _ in range(900):
    r = G.risposta("sasso carta forbici", [])
    tutte = [re.search(r"io (\w+): \*\*(pari|hai vinto|ho vinto io)", dopo(r, m)) for m in ("sasso", "carta", "forbici")]
    if len({x[1] for x in tutte}) != 1 or sorted(x[2] for x in tutte) != ["hai vinto", "ho vinto io", "pari"]:
        chk("la mossa non dipende da quella dell'utente", False, r); break
    mosse[tutte[0][1]] += 1
chk("900 mani: la mossa e' decisa prima, e le tre escono uguali", min(mosse.values()) > 240, mosse)
r = dopo("La mia mossa l'ho già scelta: **sasso, carta o forbici?**\n\nPartita 1234, tu 2 - Jack 1", "basta")
chk("il punteggio resta", r == "Finisce **2 a 1** per te.", r)

# Impiccato
vinte = perse = 0
for g in range(150):
    r = G.risposta("impiccato", [])
    for x in "aeiorntlscdpmgbvzfuqh" if g % 2 else "qwkxyjhzvufbgdmpcslrntoiea":
        r = dopo(r, x)
        if r.endswith("(impiccato)"):
            break
    parola = (re.search(r"era \*\*([a-z]+)\*\*|tutta: \*\*([a-z]+)\*\*", r) or [""])[0]
    vinte += r.startswith("Trovata"); perse += "finito i tentativi" in r
    if not r.endswith("(impiccato)") or not parola:
        chk("impiccato finisce", False, r); break
chk("150 partite finite, vinte e perse", vinte > 3 and perse > 60 and vinte + perse == 150, (vinte, perse))
r = G.risposta("impiccato", [])
parola = G._PAROLE[G._segreto("impiccato", re.search(r"partita (\d{4})", r)[1], len(G._PAROLE))]
chk("la parola non si vede, e a dirla giusta si vince", parola not in r.replace("una lettera,", "") and dopo(r, parola).startswith("Esatto"), (parola, r))   # la parola da trovare puo' essere proprio «lettera» (2/1/2027)
chk("le parole sono scritte bene: minuscole, senza accenti, senza doppioni", all(re.fullmatch(r"[a-z]{4,14}", p) for p in G._PAROLE) and len(set(G._PAROLE)) == len(G._PAROLE) > 200, [p for p, n in Counter(G._PAROLE).items() if n > 1 or not re.fullmatch(r"[a-z]{4,14}", p)])
chk("una lettera gia' detta non costa", "ne restano 6" in dopo(dopo(r, next(x for x in "qwxyk" if x not in parola)), next(x for x in "qwxyk" if x not in parola)))

# Tris: tutte le partite possibili. Jack non perde mai.
fine = Counter()
viste = {}


def gioca(r):
    if r.endswith("(tris)"):
        fine["tu" if r.startswith("Hai vinto") else "jack" if "ho vinto io" in r else "pari"] += 1
        return
    if r in viste:
        return
    viste[r] = 1
    for c in re.findall(r"(?<=\| )([1-9])(?= \|)", r):
        gioca(dopo(r, c))


t0 = time.perf_counter()
gioca(G.risposta("tris", []))
chk("tris: ogni partita possibile, Jack non perde mai", not fine["tu"] and fine["jack"] > 50 and fine["pari"] > 5, (fine, time.perf_counter() - t0))
r = dopo(G.risposta("tris", []), "5")
chk("casella presa", dopo(r, "5").startswith("La 5 è già presa."), dopo(r, "5"))
t0 = time.perf_counter(); dopo(G.risposta("tris", []), "1")
chk("la mossa piu' lunga e' svelta", time.perf_counter() - t0 < .6, time.perf_counter() - t0)


# Dalla chat vera, senza AI
async def nessuna(*_a, **_k): raise AssertionError("chiamata un'AI")
ai_router._chiama_con_riserve = nessuna
storia = []


def chat(q, **k):
    r = asyncio.run(ai_router.chat_completion(list(storia), q, username="ada_giochi", **k))["reply"]
    storia.extend(({"role": "user", "content": q}, {"role": "assistant", "content": r}))
    return r


chat("giochiamo a tris")
chk("dalla chat: la mossa col numero", chat("5").startswith("Io nella 1."), storia[-1])
chat("impiccato")
chk("dalla chat: una lettera sola", re.match(r"Sì, la A|La A non", chat("a")), storia[-1])
chat("indovina il numero", vocale=True)
chk("a voce senza asterischi, e si va avanti", "**" not in storia[-1]["content"] and re.match(r"Più|Esatto", chat("cinquanta", vocale=True)) and "**" not in storia[-1]["content"], storia[-1])
t0 = time.perf_counter()
for brutto in ("giochiamo " * 9, "ok, " * 22, "la " * 30, "gioco in numero " * 5, "indovina il numero " * 4):
    G.risposta(brutto, [{"role": "assistant", "content": "da 1 a " + "9 a " * 170}])
chk("testi strani: veloce", time.perf_counter() - t0 < .2, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
