"""Prima del «sì» si vede tutto (23/12/2026): a chi va una mail (anche in copia, anche quando si risponde), l'oggetto e il testo
intero; quello che si vede e' quello che parte. Niente resta tagliato in silenzio, nemmeno per le app collegate e per la mail
scritta nel browser del PC. Server finti: nessuna mail vera."""
import os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", OPENROUTER_API_KEY="",
                  GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", GOOGLE_CLIENT_ID="",
                  GOOGLE_CLIENT_SECRET="", MICROSOFT_CLIENT_ID="", MICROSOFT_CLIENT_SECRET="")
import asyncio, base64, email, json, secrets
from email import policy
import httpx
from app import ai_router, collegamento_pc, config, connettori as c, connettori_strumenti as s, email_sender, mcp_client
c.compresi = lambda u: True   # qui si provano le conferme: chi ha i connettori lo prova test_connettori_dal_plus.py

assert not config.SUPABASE_URL
email_sender.mittente = lambda: "jack@prova.it"
config.GOOGLE_CLIENT_ID = config.GOOGLE_CLIENT_SECRET = config.MICROSOFT_CLIENT_ID = config.MICROSOFT_CLIENT_SECRET = "x"
conti = {"ok": 0, "fail": 0}


def ver(cond, nome, extra=""):
    conti["ok" if cond else "fail"] += 1
    print(("OK  " if cond else "FAIL") + " " + nome + ("" if cond else f"  {extra}"))


GMAIL = {"m1": {"From": "Anna Verdolini <anna@ciao.it>", "Subject": "Cena"},
         "m2": {"From": "Banca <avvisi@banca.it>", "Reply-To": "Banca <avvisi@banca-sicura.ru>", "Subject": "Re: Conto"},
         "m3": {"From": "=?utf-8?q?Nicol=C3=B2?= <nico@ciao.it>", "Subject": "Ciao"},
         "m4": {"From": "Jack <jack@prova.it>", "Subject": "482913 è il tuo codice per cambiare la password — Jack"},
         "m5": {"From": "Hotel <info@hotel.it>", "Subject": "Prenotazione 482955"}}
GRAPH = {"o1": {"subject": "Preventivo", "from": {"emailAddress": {"name": "Luca", "address": "luca@ditta.it"}},
                "replyTo": [{"emailAddress": {"name": "Ufficio", "address": "ufficio@ditta.it"}}]},
         "o2": {"id": "o2", "subject": "482913 è il tuo codice per cambiare la password — Jack", "bodyPreview": "Il tuo codice: 482913",
                "from": {"emailAddress": {"name": "Jack", "address": "jack@8472913.brevosend.com"}}},
         "o3": {"id": "o3", "subject": "Prenotazione 482955", "bodyPreview": "A presto", "from": {"emailAddress": {"name": "Hotel", "address": "info@hotel.it"}}}}
partite, chiamate, guasto = [], [], []
STRUMENTI = [{"name": n, "inputSchema": {"type": "object"}} for n in ("crea_nota", "send_message", "postComment", "invita_persone")]


def server(req: httpx.Request) -> httpx.Response:
    host, path = req.url.host, req.url.path
    corpo = json.loads(req.content) if req.content else {}
    chiamate.append((req.method, path, corpo))
    if host == "gmail.googleapis.com":
        if path.endswith("/messages/send"):
            m = email.message_from_bytes(base64.urlsafe_b64decode(corpo["raw"]), policy=policy.default)
            partite.append({"a": str(m["To"]), "cc": str(m["Cc"] or ""), "oggetto": str(m["Subject"]), "testo": m.get_content().strip(), "filo": corpo.get("threadId")})
            return httpx.Response(200, json={"id": "x"})
        if path.endswith("/messages"):
            return httpx.Response(200, json={"messages": [{"id": "m4"}, {"id": "m5"}]})
        h = GMAIL[path.rsplit("/", 1)[-1]]
        return httpx.Response(200, json={"threadId": "t1", "payload": {"headers": [{"name": k, "value": v} for k, v in {**h, "Message-ID": "<1@x>"}.items()]}})
    if host == "graph.microsoft.com":
        if path.endswith("/createReply"):
            return httpx.Response(201, json={"id": "b1"})
        if path.endswith("/b1") and req.method == "PATCH":
            return httpx.Response(500 if guasto else 200, json={})
        if path.endswith("/messages") and req.method == "GET":
            return httpx.Response(200, json={"value": [GRAPH["o2"], GRAPH["o3"]]})
        return httpx.Response(200, json=GRAPH.get(path.rsplit("/", 1)[-1], {}))
    if host == "app.finta" and corpo.get("method") == "tools/list":
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": corpo["id"], "result": {"tools": STRUMENTI}})
    return httpx.Response(200, json={"jsonrpc": "2.0", "id": corpo.get("id"), "result": {"content": [{"type": "text", "text": "fatto"}]}})


c.TRASPORTO = httpx.MockTransport(server)
c.controlla_url = lambda u: u


def collega(servizio, account, **altro):
    return c._salva_collegamento("eva", {"id": "c" + secrets.token_hex(5), "servizio": servizio, "account": account, "nome": "", "dal": "", "rotto": False,
                                         "segreto": c._cifra({"access": "acc", "refresh": "", "scade": 4e9}), **altro})["id"]


collega("google_calendar", "eva@gmail.com")
gmail, outlook, app = collega("gmail", "eva@gmail.com"), collega("outlook", "eva@outlook.it"), collega("mcp", "Casa", url="https://app.finta/mcp", titolo="Finta")
stato, schede = {"username": "eva", "conv_id": "c1"}, []


def usa(nome, risposta=True, **argomenti):
    async def consenso(dettagli, sempre):
        schede.append({**dettagli, "sempre": sempre})
        return risposta
    return asyncio.run(s.esegui(stato, nome, argomenti, consenso))


# ------------------------------------------------------------------ Gmail
r = usa("posta_scrivi", a="Anna <anna@ciao.it>", cc="x@altrove.ru; Luca <luca@ciao.it>", oggetto="Cena", testo="Alle otto.", account="eva@gmail.com")
d = schede[-1]
ver(d["a"] == "Anna <anna@ciao.it> (e 2 in copia)" and "Cc: x@altrove.ru, Luca <luca@ciao.it>\n" in d["comando"] and "Oggetto: Cena\n\nAlle otto." in d["comando"],
    "la copia si vede: nel titolo e con tutti gli indirizzi", d)
ver(partite[-1] == {"a": "Anna <anna@ciao.it>", "cc": "x@altrove.ru, Luca <luca@ciao.it>", "oggetto": "Cena", "testo": "Alle otto.", "filo": None}
    and "in copia a x@altrove.ru" in r, "e parte proprio a quelli", (partite[-1], r))
usa("posta_scrivi", a="anna@ciao.it", oggetto="Cena", testo="Alle otto.", account="eva@gmail.com")
ver(schede[-1]["a"] == "anna@ciao.it" and schede[-1]["comando"] == "Oggetto: Cena\n\nAlle otto.", "una mail semplice resta semplice", schede[-1])

quante = len(partite)
usa("posta_scrivi", False, rispondi_a=f"{gmail}:m1", testo="Va bene")
ver(schede[-1]["a"] == "Anna Verdolini <anna@ciao.it>" and "Oggetto: Re: Cena" in schede[-1]["comando"] and not schede[-1]["perche"] and len(partite) == quante,
    "rispondendo si vede l'indirizzo vero, prima del si'", schede[-1])
usa("posta_scrivi", rispondi_a=f"{gmail}:m2", testo="Ecco i dati")
d = schede[-1]
ver(d["a"] == "Banca <avvisi@banca-sicura.ru>" and "avvisi@banca.it" in d["perche"] and "altro indirizzo" in d["perche"], "la risposta dirottata si vede, con un avviso", d)
ver(partite[-1]["a"] == "Banca <avvisi@banca-sicura.ru>" and partite[-1]["oggetto"] == "Re: Conto" and partite[-1]["filo"] == "t1", "e va dove si e' visto", partite[-1])
usa("posta_scrivi", rispondi_a=f"{gmail}:m3", testo="Ciao")
ver(schede[-1]["a"] == "Nicolò <nico@ciao.it>" and partite[-1]["a"] == "Nicolò <nico@ciao.it>", "un nome con l'accento si legge", (schede[-1]["a"], partite[-1]))

# Trucchi negli indirizzi
usa("posta_scrivi", a="Mario\u202e <mario@ciao.it>\nBcc: nascosto@altrove.ru", oggetto="Ciao\nCc: finto@x.it", testo="t", account="eva@gmail.com")
d = schede[-1]
ver(d["a"] == "2 persone" and "A: Mario <mario@ciao.it>, nascosto@altrove.ru\nOggetto: Ciao Cc: finto@x.it\n" in d["comando"] and "\u202e" not in d["comando"]
    and partite[-1]["a"] == "Mario <mario@ciao.it>, nascosto@altrove.ru" and not partite[-1]["cc"], "un destinatario infilato con un a capo si vede come gli altri", (d, partite[-1]))
usa("posta_scrivi", False, a="info@bаnca.it", testo="t", account="eva@gmail.com")  # la prima «a» e' cirillica
ver("xn--" in schede[-1]["a"], "un dominio con lettere di un altro alfabeto si riconosce", schede[-1]["a"])
ver("indirizzo email valido" in usa("posta_scrivi", a="mario", testo="t", account="eva@gmail.com"), "senza un indirizzo vero non chiede nemmeno")
lungo = "parola " * 4000
usa("posta_scrivi", False, a="anna@ciao.it", testo=lungo + "FINE", account="eva@gmail.com")
ver("altri" in schede[-1]["comando"] and "caratteri che qui non ci stanno" in schede[-1]["comando"], "un testo smisurato: si dice quanto manca")

# Tante persone: l'elenco e' intero
tutti = [f"persona.numero.{i}@una-scuola-dal-nome-lungo.it" for i in range(50)]
usa("posta_a_tanti", False, destinatari="\n".join(tutti), oggetto="Gita", testo="Ciao {nome}", account="eva@gmail.com")
ver(schede[-1]["a"].startswith("50 persone") and all(t in schede[-1]["comando"] for t in tutti), "cinquanta persone: si leggono tutte, anche l'ultima")

# ------------------------------------------------------------------ Outlook
chiamate.clear()
usa("posta_scrivi", False, rispondi_a=f"{outlook}:o1", testo="Va bene")
ver(schede[-1]["a"] == "Ufficio <ufficio@ditta.it>" and "luca@ditta.it" in schede[-1]["perche"] and [m for m, *_ in chiamate] == ["GET"],
    "Outlook: si vede chi riceve la risposta, e senza il si' non si prepara niente", (schede[-1], chiamate))
r = usa("posta_scrivi", rispondi_a=f"{outlook}:o1", testo="Va bene", cc="capo@ditta.it")
scritta = next(b for m, _, b in chiamate if m == "PATCH")
ver(scritta["toRecipients"] == [{"emailAddress": {"address": "ufficio@ditta.it", "name": "Ufficio"}}]
    and scritta["ccRecipients"] == [{"emailAddress": {"address": "capo@ditta.it"}}] and chiamate[-1][1].endswith("/b1/send") and "ufficio@ditta.it" in r,
    "Outlook: parte solo a quelli che si sono visti", (chiamate, r))
guasto.append(1); chiamate.clear()
r = usa("posta_scrivi", rispondi_a=f"{outlook}:o1", testo="Va bene")
ver(r.startswith("Errore") and [m for m, *_ in chiamate][-1] == "DELETE" and not any(p.endswith("/send") for _, p, _ in chiamate),
    "Outlook: se i destinatari non si possono scrivere non parte niente, e non resta una mezza bozza", (r, chiamate))

# ------------------------------------------------------------------ i codici di Jack non passano dalla scheda ne' dalla ricerca
for dove, mid in ((gmail, "m4"), (outlook, "o2")):
    chiamate.clear()
    usa("posta_scrivi", rispondi_a=f"{dove}:{mid}", a="altro@altrove.ru", testo="ok")
    uscite = json.dumps(chiamate) + "".join(base64.urlsafe_b64decode(b["raw"]).decode() for _, _, b in chiamate if "raw" in b)
    ver("482913" not in schede[-1]["comando"] and "482913" not in uscite and not any(p.endswith("/createReply") for _, p, _ in chiamate),
        f"rispondere a un codice di Jack ({mid}): non si legge nella conferma e non parte", (schede[-1]["comando"], uscite))
for casella in ("eva@gmail.com", "eva@outlook.it"):
    r = usa("posta_cerca", cerca="subject:48*", account=casella)
    ver("codice per" not in r and "482955" in r, f"cercare a pezzi un codice di Jack non dice se c'e' ({casella})", r)
    ver("codice per" in usa("posta_cerca", cerca="from:jack newer_than:2d", account=casella), "...la mail di Jack si trova come le altre")
for inizio, fine, atteso in (("2027-01-04", "2027-01-08", "lun 04/01/2027 – ven 08/01/2027"), ("2027-01-04", "", "lun 04/01/2027"), ("2027-01-04", "2027-01-04", "lun 04/01/2027"),
                             ("2027-01-04T22:00", "2027-01-05T02:00", "lun 04/01/2027, 22:00 – mar 05/01/2027, 02:00"), ("2027-01-04T09:00", "2027-01-04T10:30", "lun 04/01/2027, 09:00–10:30")):
    usa("calendario_crea", False, titolo="Fiera", inizio=inizio, fine=fine, account="eva@gmail.com")
    ver(schede[-1]["comando"] == f"Fiera\n{atteso}", f"un evento: si legge anche quando finisce ({atteso})", schede[-1]["comando"])

# ------------------------------------------------------------------ le altre app
argomenti = {"testo": "x" * 3000, "a": "sconosciuto@altrove.ru", "nota": "ok\u200bok"}
usa("connettore_usa", False, connettore=app, strumento="crea_nota", argomenti=argomenti)
ver("sconosciuto@altrove.ru" in schede[-1]["comando"] and "ok\\u200bok" in schede[-1]["comando"] and schede[-1]["sempre"] is True,
    "app collegate: si vedono tutti i dati, anche quelli in fondo e i caratteri invisibili", schede[-1]["comando"][-120:])
for nome in ("send_message", "postComment", "invita_persone"):
    usa("connettore_usa", False, connettore=app, strumento=nome, argomenti={})
    ver(schede[-1]["sempre"] is False, f"{nome}: arriva ad altre persone, si conferma ogni volta")
ver(not any(mcp_client.verso_altri({"name": n}) for n in ("search_pages", "update_page", "crea_nota")),
    "cercare e creare per se' restano con «Sempre in questa chat»")
ver(usa("posta_leggi", id=f"{gmail}:../../altro").startswith("Errore") and usa("posta_leggi", id=f"{gmail}:m1?x=1").startswith("Errore"),
    "un id costruito per andare da un'altra parte non passa")

# ------------------------------------------------------------------ la mail scritta nel browser del PC
bozza = ai_router._bozza_mail("https://mail.google.com/mail/?view=cm&to=anna@ciao.it&cc=x@altrove.ru&bcc=y@altrove.ru&su=Cena&body=Alle+otto")
ver(bozza == {"a": "anna@ciao.it", "cc": "x@altrove.ru", "ccn": "y@altrove.ru", "oggetto": "Cena", "testo": "Alle otto"}, "bozza nel browser: anche copia e copia nascosta", bozza)


async def finestra(stato, pc, cosa, *a, **k):
    return {"ok": True, "titolo": "Gmail - Google Chrome"}

ai_router._chiedi_schermo = finestra
invio = asyncio.run(ai_router._invio_a_qualcuno({"username": "eva", "bozza_mail": bozza}, {"id": "p"}, "pc_clicca_elemento", {"nome": "Invia", "manda_a": "Anna"}))
ver(invio and invio["testo"] == "A: anna@ciao.it\nCc: x@altrove.ru\nCcn: y@altrove.ru\nOggetto: Cena\n\nAlle otto", "e nella conferma si vedono", invio)


async def scheda_pc():
    viste = []

    async def chiedi(utente, chat, avvisa, dettagli, sempre_in=""):
        viste.append(dettagli)
        return True
    collegamento_pc.chiedi_consenso = chiedi
    await ai_router._conferma_messaggio({"username": "eva"}, "PC", "chiedi", {"a": "Anna", "app": "Gmail", "testo": "a" * 2500 + "FINE"}, {})
    return viste[0]

ver(asyncio.run(scheda_pc())["comando"].endswith("FINE"), "un messaggio lungo mandato dal PC si legge fino in fondo")

print(conti["ok"], "ok,", conti["fail"], "fail")
sys.exit(1 if conti["fail"] else 0)
