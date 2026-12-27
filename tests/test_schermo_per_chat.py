"""Piu' chat sullo stesso schermo, dalla parte del server (22/12/2026):
- ogni gesto dice al PC di che chat e' ed entro quando deve cominciare;
- se il mouse serve a un'altra chat l'utente legge chi c'e', e si aspetta;
- Stop, «fai veloce» e la fine della risposta riguardano solo la chat giusta, anche dopo un errore;
- il «Manda» gia' dato non si richiede se il PC non aveva toccato niente; se cambia qualcosa si';
- cio' che passa da solo (il mouse occupato) si puo' riprovare uguale.
Niente PC vero, niente AI vera."""
import asyncio, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="",
                  NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="", SECRET_KEY="t",
                  JACK_PERSONALE="")
from app import ai_router as R, collegamento_pc, insieme, pc_veloce, ragionamento, rotte_chat

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


chieste, risposte, eventi = [], [], []


async def chiedi_finto(utente, pc_id, azione, a=None, attesa=60):
    chieste.append((pc_id, azione, dict(a or {}), attesa))
    if azione == "schermo_finestra":
        return {"ok": True, "titolo": finestra["titolo"], "id": 5}
    if azione in ("schermo_nuova", "schermo_fine", "schermo_ferma", "schermo_veloce"):
        return {"ok": True}
    return risposte.pop(0) if risposte else {"ok": True, "testo": f"fatto {azione}"}

collegamento_pc.chiedi = chiedi_finto
finestra = {"titolo": "WhatsApp - Google Chrome"}
OCCUPATO = {"ok": False, "occupato": {"nome": "la chat «Gatto»", "cosa": "Disegno"},
            "errore": "Mouse e tastiera sono ancora occupati da un altro lavoro di Jack (la chat «Gatto»: Disegno): aspetta che finisca"}
CAMBIATO = {"ok": False, "cambiato": True, "errore": "Non ho toccato niente: davanti c'e' un'altra finestra."}


def stato(chat, **k):
    return {"username": "u", "conv_id": chat, "chi": insieme.Chi(chat, f"Titolo {chat}"), "modo": "auto", "schermo_ok": {"pc1"},
            "luogo_pc": {"pc": "pc1", "pc_nome": "PC1", "cartella": ""}, "user_message": "scrivi ciao a Mamma", **k}


def pulito():
    chieste.clear(); risposte.clear(); eventi.clear(); R.SCHERMI_IN_USO.clear()


async def con_eventi(coro):
    R._EVENTI.set(lambda t, d: eventi.append((t, d)))
    return await coro

# --- di che chat e', ed entro quando
asyncio.run(con_eventi(R._esegui_schermo(stato("a"), "pc_clicca", {"x": 1, "y": 2})))
pc, azione, a, attesa = chieste[-1]
ver(azione == "schermo_clicca" and a["chat"] == "a" and a["titolo"] == "Titolo a" and 5 <= a["entro"] < attesa,
    "il gesto dice la chat e non comincia tardi", chieste[-1])
for telefono in (True, False):   # dal telefono si guarda lo schermo: il PC deve saperlo, per aprire un sito dove si vede
    s = stato("a")
    s["luogo_pc"]["telefono"] = telefono
    asyncio.run(R._chiedi_schermo(s, "pc1", "browser_apri", {"url": "verdolini.it"}))
    a = chieste[-1][2]
    ver(insieme.chi_da(a) == ("a", "Titolo a", telefono) and ("telefono" in a) == telefono, "e dice se si chiede dal telefono" if telefono else "da un computer niente di nuovo", a)
ver([t for t, _ in eventi] == ["schermo-pc"], "schermo libero: nessun avviso, solo lo schermo da guardare", eventi)

# --- il mouse serve a un'altra chat
pulito()
risposte[:] = [OCCUPATO]
r = asyncio.run(con_eventi(R._esegui_schermo(stato("a"), "pc_clicca", {"x": 1, "y": 2})))
ver(r.startswith("fatto") and any(t == "stato" and "«Gatto»" in d for t, d in eventi), "dice chi c'e', aspetta e poi clicca", (r, eventi))
ver("attesa_turno" in chieste[0][2] and "attesa_turno" not in chieste[1][2], "prima un attimo, poi quanto serve", chieste)
pulito()
risposte[:] = [OCCUPATO, OCCUPATO]
r = asyncio.run(con_eventi(R._esegui_schermo(stato("a"), "pc_elementi", {})))
q = ragionamento.Quaderno("x")
for _ in range(3):
    q.registra("pc_elementi", {}, r)
ver(r.startswith("Errore: ") and not q.gia_fallito("pc_elementi", {}), "ancora occupato: lo dice, e si puo' riprovare", r)
q.registra("pc_clicca", {"x": 1}, "Errore: Non ho toccato niente: davanti c'e' altro.")
una = q.gia_fallito("pc_clicca", {"x": 1})
q.registra("pc_clicca", {"x": 1}, "Errore: Non ho toccato niente: davanti c'e' altro.")
ver(not una and q.gia_fallito("pc_clicca", {"x": 1}), "la finestra e' cambiata: si riprova una volta, non all'infinito")

# --- Stop, veloce e fine: solo la chat giusta
pulito()
for c in ("a", "b"):
    asyncio.run(R._esegui_schermo(stato(c), "pc_clicca", {"x": 1, "y": 2}))
chieste.clear()
ver(asyncio.run(R.accelera_schermo("u", "b")) and [x[2]["chat"] for x in chieste] == ["b"], "«fai veloce» solo dove l'hai scritto", chieste)
chieste.clear()
asyncio.run(R.fine_schermo("u", "a", fermato=True))
ver([(x[1], x[2]["chat"]) for x in chieste] == [("schermo_ferma", "a")] and list(R.SCHERMI_IN_USO["u"]) == ["b"],
    "Stop ferma la sua chat, l'altra continua", (chieste, R.SCHERMI_IN_USO))
chieste.clear()
asyncio.run(R.fine_schermo("u", fermato=True))
ver([x[2]["chat"] for x in chieste] == ["b"] and not R.SCHERMI_IN_USO, "senza dire quale: tutte")


async def risposta(come, chat="a"):
    @R._lascia_lo_schermo
    async def una():
        await R._esegui_schermo(stato(chat), "pc_clicca", {"x": 1, "y": 2})
        if come == "errore":
            raise ValueError("giu'")
        if come == "stop":
            await asyncio.sleep(10)
    t = asyncio.create_task(una())
    await asyncio.sleep(0.05)
    t.cancel() if come == "stop" else None
    await asyncio.gather(t, return_exceptions=True)
    await asyncio.sleep(0.05)

for come, atteso in (("bene", "schermo_fine"), ("errore", "schermo_fine"), ("stop", "schermo_ferma")):
    pulito()
    asyncio.run(risposta(come))
    ver(chieste[-1][1] == atteso and chieste[-1][2]["chat"] == "a" and not R.SCHERMI_IN_USO, f"risposta finita ({come}): il PC lo sa", chieste[-1])

# --- la rotta di Stop: capisce la chat dall'invio, o dalla pagina
fermate = []


async def fine_finta(utente, chat=None, fermato=False):
    fermate.append((utente, chat, fermato))


async def stop(corpo, invii):
    async def leggi(_r):
        return corpo
    vecchi = rotte_chat._require_user, rotte_chat._corpo_json, R.fine_schermo
    rotte_chat._require_user, rotte_chat._corpo_json, R.fine_schermo = (lambda _r: "u"), leggi, fine_finta
    try:
        finito = asyncio.create_task(asyncio.sleep(0))
        await finito
        rotte_chat._INVII.update({k: (u, finito, {"conv_id": c}) for k, u, c in invii})
        await rotte_chat.api_chat_ferma(None)
        await asyncio.sleep(0)
        return fermate.pop()
    finally:
        rotte_chat._INVII.clear()
        rotte_chat._require_user, rotte_chat._corpo_json, R.fine_schermo = vecchi

ver(asyncio.run(stop({"id": "i1"}, [("i1", "u", "a"), ("i2", "u", "b")])) == ("u", "a", True), "Stop: la chat di quell'invio")
ver(asyncio.run(stop({"id": "i1", "conv_id": "b"}, [])) == ("u", "b", True), "risposta gia' finita: quella della pagina")
ver(asyncio.run(stop({"id": "i1"}, [("i1", "altro", "z")])) == ("u", None, True), "l'invio di un altro utente non conta: tutte le sue")

# --- «Manda» detto una volta
conferme, dubbi = [], []


async def conferma(st, pc_nome, modo, invio, argomenti):
    conferme.append((invio["a"], invio["testo"]))
    return ""


async def controlla(st, invio, argomenti):
    return dubbi.pop(0) if dubbi else ""

R._conferma_messaggio, R._controlla_invio = conferma, controlla
MANDA = {"testo": "ciao", "invio": True, "manda_a": "Mamma"}


def manda(st, prima, dopo=MANDA, titolo=None):
    pulito(); conferme.clear(); finestra["titolo"] = "WhatsApp - Google Chrome"
    risposte[:] = prima
    uno = asyncio.run(R._esegui_schermo(st, "pc_scrivi_testo", dict(MANDA)))
    finestra["titolo"] = titolo or finestra["titolo"]
    return uno, asyncio.run(R._esegui_schermo(st, "pc_scrivi_testo", dict(dopo)))

uno, due = manda(stato("a"), [CAMBIATO], titolo="(2) WhatsApp - Google Chrome")
ver(uno.startswith("Errore: Non ho toccato niente") and due.startswith("MESSAGGIO MANDATO") and len(conferme) == 1,
    "il PC non aveva toccato niente: «Manda» vale ancora", (uno, due, conferme))
ver(len(manda(stato("a"), [CAMBIATO], {**MANDA, "testo": "addio"})) == 2 and len(conferme) == 2, "testo diverso: richiede", conferme)
ver(len(manda(stato("a"), [CAMBIATO], {**MANDA, "manda_a": "Babbo"})) == 2 and len(conferme) == 2, "persona diversa: richiede", conferme)
ver(len(manda(stato("a"), [CAMBIATO], titolo="Posta - Gmail - Google Chrome")) == 2 and len(conferme) == 2, "finestra diversa: richiede", conferme)
ver(len(manda(stato("a"), [{"ok": False, "errore": "PC1 non ha risposto in tempo."}])) == 2 and len(conferme) == 2,
    "non si sa se e' partito: richiede", conferme)
manda(stato("a"), [])
ver(len(conferme) == 2, "partito: un secondo messaggio uguale vuole il suo si'", conferme)
st = stato("a")
pulito(); conferme.clear(); finestra["titolo"] = "WhatsApp - Google Chrome"; risposte[:] = [CAMBIATO]
asyncio.run(R._esegui_schermo(st, "pc_scrivi_testo", dict(MANDA)))
dubbi[:] = ["la chat aperta e' di Babbo"]
r = asyncio.run(R._esegui_schermo(st, "pc_scrivi_testo", dict(MANDA)))
asyncio.run(R._esegui_schermo(st, "pc_scrivi_testo", dict(MANDA)))
ver(r.startswith("NON MANDATO") and len(conferme) == 2, "col dubbio del controllo l'utente lo rivede", (r, conferme))

# --- finestra chiusa davvero? la domanda «Salvare?» davanti non inganna
async def con_id(utente, pc_id, azione, a=None, attesa=60):
    return {"ok": True, "titolo": "Paint", "id": 9, "aperta": a.get("id") == 5}
collegamento_pc.chiedi = con_id
ver("ANCORA APERTA" in asyncio.run(R._ancora_aperta({"username": "u"}, "pc1", {"titolo": "Disegno - Paint", "id": 5})),
    "davanti c'e' la domanda, ma la finestra e' ancora aperta")

# --- i comandi semplici: il mouse occupato si dice subito, senza modello
async def occupato(st, nome, argomenti):
    return "Errore: " + OCCUPATO["errore"]
r = asyncio.run(pc_veloce.fai({}, {"fa": "chiudi", "cose": ["whatsapp"]}, "PC1", occupato, None, lambda *x: None))
ver(r and "«Gatto»" in r and "non ho fatto niente" in r, "«chiudi WhatsApp» col mouse occupato", r)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
