"""Le email di Jack sono un tanto al giorno per tutti: nessuno le puo' finire al posto degli altri, ne' usarle per riempire la casella di
una persona (app/email_limiti.py). Qui il servizio che spedisce e' finto, tutto il resto e' vero.
Uso: python tests/test_email_limiti.py"""
import os
import pathlib

RADICE = pathlib.Path(__file__).resolve().parents[1]
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", ANTHROPIC_API_KEY="", RESEND_API_KEY="", SMTP_HOST="",
                  SITE_URL="", RENDER_EXTERNAL_URL="", SECRET_KEY="prova-email", AMMINISTRATORI="capo@prova.it", JACK_PERSONALE="", JACK_AMBIENTE="",
                  BREVO_API_KEY="finta", EMAIL_MITTENTE="jack@prova.it", EMAIL_AL_GIORNO="", IP_DA_INTESTAZIONE="", SUPPORTO_EMAIL="capo@prova.it", SEGNALAZIONI_EMAIL="capo@prova.it")
import asyncio
import re
import sys
import time

sys.path.insert(0, str(RADICE))
import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import auth, conferme, email_limiti as L, email_sender as E, main, preferenze, rotte_accesso as ra, sentinella, sono_io, team, tentativi, users  # noqa: E402
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

ko = fatti = 0


def ver(cond, cosa, extra=""):
    global ko, fatti
    fatti += 1
    if not cond:
        ko += 1
        print("FAIL", cosa, str(extra)[:700], flush=True)


partite: list[tuple[str, str, str]] = []   # quelle che il servizio ha preso: (a chi, oggetto, corpo)
guasto: list = [None]


async def servizio_finto(destinatario, oggetto, corpo, allegati=None):
    if guasto[0]:
        raise guasto[0]
    partite.append((destinatario, oggetto, corpo))


E._brevo = servizio_finto
users._hash_password = lambda p: "h:" + p                       # il calcolo vero e' lento apposta, e qui di account se ne creano centinaia
users.verifica_password = lambda u, p: (users.ottieni_utente(u) or {}).get("password_hash") == "h:" + p
adesso_vero, spostato = time.time, [0.0]
time.time = lambda: adesso_vero() + spostato[0]


def passano(ore: float) -> None:
    spostato[0] += ore * 3600


def da_capo() -> None:
    L.azzera()
    partite.clear()
    guasto[0] = None
    ra._ULTIMO_INVIO.clear()
    for r in (ra._REGISTRAZIONI, ra._INVII_RESET, ra._TENTATIVI_PIN):
        r.clear()


def troppe(fai):
    try:
        with fai():
            return None
    except L.TroppeEmail as exc:
        return exc


rete = lambda n: {"x-forwarded-for": f"93.{n // 250}.{n % 250}.7"}  # noqa: E731 - la casa numero n
c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")


def iscrivi(email, n):
    c.cookies.clear()
    r = c.post("/registrati", data={"accetto": "1", "email": email, "password": "una-password"}, headers=rete(n))
    c.cookies.clear()
    return r


def dimenticata(email, n):
    ra._ULTIMO_INVIO.clear()  # e' passato un minuto
    return c.post("/password-dimenticata", data={"email": email}, headers=rete(n))


link = lambda: re.search(r'href="https://[^/"]+(/[^"]+)"', partite[-1][2])[1]  # noqa: E731
quante = lambda genere: L._usate().get(genere, 0)  # noqa: E731

# ------------------------------------------------------------------ il conto, da solo
for _ in range(3):
    ver(troppe(lambda: L.posto("password", "rita@prova.it", "casa")) is None, "i primi tre partono")
no = troppe(lambda: L.posto("password", " Rita@Prova.IT ", "casa"))
ver(no and not no.di_tutti and 3500 < no.tra <= 3600, "il quarto in un'ora no, comunque sia scritto l'indirizzo, e dice fra quanto", no and no.tra)
ver(troppe(lambda: L.posto("password", "rita@prova.it", "altra")) is None and troppe(lambda: L.posto("password", "ugo@prova.it", "casa")) is None,
    "da un'altra rete, o per un altro, si'")
passano(1.01)
ver(sum(troppe(lambda: L.posto("password", "rita@prova.it", "casa")) is None for _ in range(9)) == 3 and not L.c_e("password", "rita@prova.it", "casa"), "un'ora dopo di nuovo tre")
passano(1.01)
ver(troppe(lambda: L.posto("password", "rita@prova.it", "casa")).tra > 20 * 3600, "e poi basta fino a domani (sei al giorno)")
ver(sum(troppe(lambda n=n: L.posto("password", "rita@prova.it", f"rete{n}")) is None for n in range(50)) == 20 - 7, "in tutto, allo stesso indirizzo, venti al giorno")
ver(sum(troppe(lambda n=n: L.posto("password", f"uno{n}@prova.it", "una")) is None for n in range(50)) == 20, "e da una rete sola venti, anche a indirizzi sempre diversi")
passano(25)
ver(L.c_e("password", "rita@prova.it", "casa") and not L._usate(), "il giorno dopo si ricomincia")

L.azzera()
fine = {g: sum(troppe(lambda n=n, g=g: L.posto(g, f"{g}{n}@prova.it", f"rete{n}")) is None for n in range(400)) for g in ("iscrizione", "invito", "password", "codice", "avviso", "pagamento")}
ver(fine == {"iscrizione": 180, "invito": 0, "password": 30, "codice": 45, "avviso": 30, "pagamento": 15} and sum(fine.values()) == 300, "finite quelle di tutti, ognuno ha ancora la sua parte", fine)
ver(troppe(lambda: L.posto("gestione", "capo@prova.it")) is None, "gli avvisi a chi gestisce Jack partono sempre")
ver(troppe(lambda: L.posto("codice", "x@prova.it", "x")).di_tutti, "e si sa che sono finite per tutti")
os.environ["EMAIL_AL_GIORNO"] = "5000"
ver(L.c_e("invito", "x@prova.it", "x"), "con un piano piu' grande ne partono di piu'")
os.environ["EMAIL_AL_GIORNO"] = ""

L.azzera()
for cosa, quale, conta in ((E.EmailError("rifiutata", 400), 0, False), (E.EmailError("chissa'", forse=True), 1, True), (ValueError("altro"), 1, False)):
    try:
        with L.posto("codice", "a@prova.it", "a"):
            raise cosa
    except Exception as exc:  # noqa: BLE001
        ver(exc is cosa and quante("codice") == quale, "se non parte il posto torna libero; se non si sa, resta contato", (cosa, L._usate()))
ver(len(L._DI_OGNUNO) == 3 and all(len(v) == 1 for v in L._DI_OGNUNO.values()), "e cosi' per la persona", dict(L._DI_OGNUNO))


async def in_sottofondo():
    async def dopo():
        await asyncio.sleep(0.05)
        await E.invia_email("tardi@prova.it", "x", "y")
    with L.posto("comodo", "b@prova.it"):
        lavoro = asyncio.create_task(dopo())
        with L.posto("password", "b@prova.it"):
            await E.invia_email("b@prova.it", "x", "y")
    await lavoro
L.azzera()
asyncio.run(in_sottofondo())
ver(L._usate() == {"comodo": 1, "avviso": 1}, "un posto dentro l'altro e' uno solo; un lavoro rimasto in sottofondo prende il suo", L._usate())

L.azzera()
for n in range(3):
    troppe(lambda: L.posto("password", "rita@prova.it", "93.1.2.7"))
foto = tentativi._foto()
testo = repr({k: foto[k] for k in ("email", "email-tutte")})
ver("rita" not in testo and "93.1" not in testo and foto["email"] and foto["email-tutte"], "nel database niente indirizzi: solo impronte", testo)
L.azzera()
preferenze.aggiorna_interni("_tentativi", lambda d: d.update(_registri=foto))
tentativi.carica()
ver(not L.c_e("password", "rita@prova.it", "93.1.2.7") and quante("password") == 3, "un riavvio del server non ricomincia il conto", dict(L._DI_OGNUNO))

# ------------------------------------------------------------------ dalle pagine: iscrizioni finte
da_capo()
for ora in range(10):
    for n in range(8):
        ultima = iscrivi(f"finto{ora}-{n}@prova.it", 1)
    passano(1.01)
ver(len(partite) == 30 and ultima.status_code == 429 and "Troppe registrazioni da questa rete" in ultima.text and users.trova_da_email("finto9-0@prova.it") is None,
    "da una rete sola, trenta iscrizioni al giorno; oltre, nemmeno l'account", (len(partite), ultima.status_code))
da_capo()
users.registra("rita", "rita@prova.it", "una-password", confermata=True)
for n in range(60):
    for k in range(5):
        ultima = iscrivi(f"molti{n}-{k}@prova.it", n)
ver(len(partite) == 180 and ultima.status_code == 503 and "riprova tra poco" in ultima.text and users.trova_da_email("molti59-4@prova.it") is None,
    "da tante reti insieme: si fermano le iscrizioni, non le email di chi ha gia' un account", (len(partite), ultima.status_code))
detto = L.stanno_finendo()
ver("iscrizioni nuove" in detto and "300 al giorno" in detto, "e chi gestisce Jack lo sa", detto)
sentinella.azzera()
sentinella._controlla_posta()
avvisi = sentinella.valuta()
ver([(a["tipo"], a["push"]) for a in avvisi] == [("posta", True)] and "qualcuno ci sta provando" in avvisi[0]["testo"], "anche sul telefono", avvisi)
ver(dimenticata("rita@prova.it", 900).status_code == 200 and partite[-1][0] == "rita@prova.it" and "/reset-password/" in link(), "Rita ritrova la password", partite[-1][:2])
r = c.post(link(), data={"password": "password-nuova"}, headers=rete(900))
ver(r.headers.get("location") == "/chat", "ed entra", r.headers)
for passo in range(20):  # l'avviso parte in sottofondo
    if partite[-1][1].startswith("La password"):
        break
    c.get("/salute")
    time.sleep(0.1)   # sul computer delle prove, quando e' carico, venti giri finivano prima dell'email (1/1/2027)
ver(partite[-1][1].startswith("La password è stata cambiata"), "l'avviso di sicurezza parte", partite[-1][:2])
r = c.post("/api/cambia-password", json={"attuale": "password-nuova", "nuova": "ancora-diversa"}, headers=rete(900))
ver(r.status_code == 202 and "è il tuo codice" in partite[-1][1], "e anche il codice per cambiarla", (r.status_code, partite[-1][:2]))
c.cookies.clear()

# un ufficio: chi e' invitato in un Team si iscrive anche oltre
da_capo()
users.registra("ada", "ada@prova.it", "una-password", confermata=True)
team.crea("ada", "Verdolini S.r.l.", "azienda", team.team_catalogo.SETTORI and next(iter(team.team_catalogo.SETTORI)))
vero = team.ha_invito
team.ha_invito = lambda email: email.startswith("invitato")
esiti = [iscrivi(f"invitato{n}@prova.it", 5).status_code for n in range(38)]
ver(esiti == [200] * 38 and iscrivi("estraneo@prova.it", 5).status_code == 429, "trentotto invitati dallo stesso ufficio si iscrivono, gli altri dopo cinque no", esiti)
team.ha_invito = vero

# ------------------------------------------------------------------ una persona presa di mira
da_capo()
passano(25)
for _ in range(10):
    r = dimenticata("rita@prova.it", 7)
ver(len(partite) == 3 and r.status_code == 200 and "ti abbiamo mandato un link" in r.text, "chi chiede dieci volte la password di Rita gliene manda tre, e non sa altro", len(partite))
buono = link()
ver(dimenticata("rita@prova.it", 7).status_code == 429 and c.get(buono).status_code == 200, "oltre dieci richieste l'ora da una rete, basta")
dimenticata("rita@prova.it", 8)
ver(len(partite) == 4, "Rita da casa sua riceve il suo")
passano(0.5)
for _ in range(3):
    dimenticata("rita@prova.it", 8)
buono, n = link(), len(partite)
dimenticata("rita@prova.it", 8)
ver(len(partite) == n == 6, "finiti anche i suoi, un'altra richiesta non manda niente", len(partite))
ver(c.post(buono, data={"password": "password-tre"}, headers=rete(8)).headers.get("location") == "/chat", "e l'ultimo link ricevuto e' ancora buono")
c.cookies.clear()

# chi le riempie la casella da tante case diverse non le toglie il suo link, se lo chiede da un browser dove e' gia' entrata
da_capo()
passano(25)
noto, altrui = (TestClient(main.app, follow_redirects=False, base_url="https://testserver") for _ in range(2))
users.registra("remo", "remo@prova.it", "una-password", confermata=True)
for browser, chi in ((noto, "rita"), (altrui, "remo")):
    browser.cookies.set(auth.COOKIE_NAME, auth.create_session_token(chi))
    ver(browser.get("/chat", headers=rete(8)).status_code == 200 and browser.cookies.get(sono_io.COOKIE), "apre Jack, e il browser se lo ricorda")
    browser.cookies.delete(auth.COOKIE_NAME)
partite.clear()
for n in range(200, 230):
    dimenticata("rita@prova.it", n)
ver(len(partite) == 20, "da trenta case diverse gliene arrivano venti", len(partite))


def chiede(browser, n):
    prima = len(partite)
    ra._ULTIMO_INVIO.clear()
    r = browser.post("/password-dimenticata", data={"email": "rita@prova.it"}, headers=rete(n))
    return r.status_code, len(partite) - prima


ver(dimenticata("rita@prova.it", 300).status_code == 200 and len(partite) == 20, "poi basta, da qualunque altro browser")
ver(chiede(altrui, 301) == (200, 0), "nemmeno da quello di un altro account")
altrui.cookies.set(sono_io.COOKIE, "WyJ4Il0.finto.finto")
ver(chiede(altrui, 302) == (200, 0), "ne' con un segno inventato")
ver([chiede(noto, 303) for _ in range(4)] == [(200, 1)] * 3 + [(200, 0)], "dal suo si', e anche li' tre in un'ora")

da_capo()
for n in range(100, 180):  # ottanta richieste in un'ora per indirizzi inventati
    dimenticata(f"inventato{n}@prova.it", n)
dimenticata("rita@prova.it", 8)
ver([p[0] for p in partite] == ["rita@prova.it"], "le richieste a vuoto di altri non le tolgono il suo link", partite)

da_capo()
c.post("/registrati", data={"accetto": "1", "email": "bruno@prova.it", "password": "una-password"}, headers=rete(9))
for _ in range(10):
    ra._ULTIMO_INVIO.clear()
    c.post("/conferma/rimanda", data={"email": "bruno@prova.it"}, headers=rete(9))
ver(len(partite) == 4, "la conferma si rimanda tre volte in un'ora", len(partite))
ver(c.get(link(), headers=rete(9)).headers.get("location") == "/chat", "e il link dell'ultima email vale")
c.cookies.clear()

# ------------------------------------------------------------------ i codici: chi esagera tiene quello che ha
da_capo()


async def codici(quanti):
    for _ in range(quanti):
        preferenze.aggiorna_interni("rita", lambda d: [v.update(creato=v["creato"] - 61) for v in (d.get("_codici") or {}).values()])
        await conferme.manda("rita", "password")
asyncio.run(codici(10))
ultimo = partite[-1][1][:6]
try:
    asyncio.run(codici(1))
    ver(False, "l'undicesimo codice in un'ora non parte")
except E.TroppeEmail as exc:
    ver(len(partite) == 10 and exc.tra > 3000, "l'undicesimo codice in un'ora non parte", exc.tra)
ver(conferme.verifica("rita", "password", ultimo) == "ok", "e l'ultimo mandato e' ancora buono")
c.post("/login", data={"username": "rita", "password": "password-tre"}, headers=rete(8))
r = c.post("/api/cambia-password", json={"attuale": "password-tre", "nuova": "password-quattro"}, headers=rete(8))
ver(r.status_code == 429 and r.json()["error"].startswith("Troppi tentativi: riprova tra") and r.json()["serve_codice"], "lo dice, con la casella per scrivere quello che ha", r.text)
c.cookies.clear()

# ------------------------------------------------------------------ gli inviti nei Team
da_capo()
for prima, dopo in {"Verdolini S.r.l.": "Verdolini S.r.l.", "F.lli Verdolini": "F.lli Verdolini", "Studio Dott. Verdi & C.": "Studio Dott. Verdi & C.", "vinci-ora.it": "vinci-ora. it",
                    "https://truffa.it/x?a=1": "https:// truffa. it/x?a=1", "scrivi a tizio@truffa.com": "scrivi a tizio@ truffa. com", "t.me/truffa": "t. me/ truffa", "Bar 2.0": "Bar 2.0", "": ""}.items():
    ver(E.senza_link(prima) == dopo and not re.search(r"(?i)(?:[\w-]+\.)+[a-z]{2,}(?!li\b)", E.senza_link(prima).replace("F.lli", "")), f"nome «{prima}»", E.senza_link(prima))
team.cambia(team.di("ada")["id"], lambda t: t.update(nome="Pacco fermo: www.truffa.it"))
c.post("/login", data={"username": "ada", "password": "una-password"}, headers=rete(3))
r = c.post("/api/team", json={"azione": "invita", "email": "vittima@prova.it", "ruolo": "dipendente"}, headers=rete(3))
for _ in range(20):
    if partite:
        break
    c.get("/salute")
ver(r.status_code == 200 and len(partite) == 1 and "truffa. it" in partite[0][1] and "www.truffa" not in partite[0][1] + partite[0][2], "il nome del Team non diventa un link nell'invito", partite)
with L.posto("invito", "vittima2@prova.it", "x"), L.posto("invito", "vittima2@prova.it", "y"):
    pass
for chi in "yz":
    troppe(lambda chi=chi: L.posto("invito", "vittima2@prova.it", chi))
r = c.post("/api/team", json={"azione": "invita", "email": "vittima2@prova.it", "ruolo": "dipendente"}, headers=rete(3))
ver(r.status_code == 400 and "molti inviti" in r.json()["error"] and not any(i["email"] == "vittima2@prova.it" for i in team.di("ada")["inviti"]),
    "tre inviti al giorno allo stesso indirizzo, da qualunque Team: il quarto non nasce", r.text)
for n in range(40):
    troppe(lambda n=n: L.posto("invito", f"tanti{n}@prova.it", "ada"))
ver(c.post("/api/team", json={"azione": "invita", "email": "nuovo@prova.it", "ruolo": "dipendente"}, headers=rete(3)).status_code == 400, "e trenta al giorno a testa, anche rifacendo il Team")
c.cookies.clear()

# ------------------------------------------------------------------ il servizio non va
da_capo()
passano(25)
sentinella.azzera()
domanda = httpx.Request("POST", "https://esempio.it")
for quale, conta, segno in ((httpx.ConnectError("giu'", request=domanda), 0, 1), (httpx.ReadTimeout("lento", request=domanda), 1, 2), (E.EmailError("chiave scaduta", 401), 1, 3), (E.EmailError("indirizzo sbagliato", 400), 1, 3)):
    guasto[0] = quale
    r = iscrivi("carlo@prova.it", 11)
    ver(r.status_code == 503 and "riprova tra poco" in r.text and users.trova_da_email("carlo@prova.it") is None and quante("iscrizione") == conta and len(sentinella._eventi["email"]) == segno,
        f"non parte ({type(quale).__name__}): lo dice, e non resta un account a meta'", (r.status_code, L._usate(), list(sentinella._eventi["email"])))
avvisi = sentinella.valuta()
ver([a["tipo"] for a in avvisi] == ["email"] and avvisi[0]["push"] and "3 email non partite" in avvisi[0]["testo"] and "carlo" not in avvisi[0]["testo"], "tre di fila: un avviso a chi gestisce Jack", avvisi)
guasto[0] = None
ver(iscrivi("carlo@prova.it", 11).status_code == 200 and partite[-1][0] == "carlo@prova.it", "e quando torna ci si iscrive")

print(f"{fatti - ko} su {fatti}" + (" - TUTTO OK" if not ko else " - QUALCOSA NON VA"), flush=True)
sys.exit(1 if ko else 0)
