# Lo spazio del database e' di tutti (quello gratuito ne tiene 500 MB): una persona sola non lo riempie. Quello che si scrive in un
# giorno si conta, di ognuno e di tutti; chi esagera si ferma fino a domani, e gli altri non se ne accorgono. Si conta anche quello che
# si riscrive in un minuto. E gli archivi del Team, che si riscrivono tutti a ogni cambiamento, hanno un peso massimo.
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="")  # Niente servizi veri nelle prove
import json, pathlib, sys, tempfile, time
from urllib.parse import quote
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ.update(SECRET_KEY="k", OPENROUTER_API_KEY="x", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(), JACK_PERSONALE="", AMMINISTRATORI="capo@prova.it")
from fastapi.testclient import TestClient
from app import ai_router, argini, main, media, sentinella, users
import in_prova; in_prova.team_creati(); in_prova.account_registrati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

db, male = argini.NEL_DATABASE, []
A_TESTA, DI_TUTTI = db.a_testa, db.di_tutti
AL_MINUTO = argini.RISCRITTO.a_testa


def chk(cosa, bene, visto=""):
    print(("OK  " if bene else "FAIL"), cosa, "" if bene else visto, flush=True)
    if not bene:
        male.append(cosa)


async def risposta(messages, model, tools, **_):
    return {"choices": [{"message": {"role": "assistant", "content": "Ecco."}}]}
ai_router._chiama_openrouter = risposta


def dentro(nome, email=""):
    users.registra(nome, email or f"{nome}@prova.it", "segreta123", confermata=True)
    c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
    c.post("/login", data={"username": nome, "password": "segreta123"})
    return c


def azzera(a_testa=A_TESTA, di_tutti=DI_TUTTI):
    db.__init__(db.ogni, a_testa, di_tutti, db.perche)
    r = argini.RISCRITTO
    r.__init__(r.ogni, AL_MINUTO, r.di_tutti, r.perche)


MB = 2**20
dora, elio, capo = dentro("dora"), dentro("elio"), dentro("capo", "capo@prova.it")
riga = "abcdefghij " * 27_000   # un file di codice da 297 KB: quasi il massimo


creati = []


def progetti(c, quanti):
    """Riempie progetti di codice finche' Jack dice di no. (byte messi, ultima risposta)."""
    messi = 0
    for _ in range(quanti):
        r = c.post("/api/projects", json={"name": "x", "tipo": "codice"})
        if r.status_code != 200:
            return messi, r
        pid = r.json()["id"]
        creati.append(pid)
        for i in range(10):
            r = c.put(f"/api/codice/{pid}/file", json={"percorso": f"f{i}.txt", "contenuto": riga, "vista": ""})
            if r.status_code != 200:
                return messi, r
            messi += len(riga)
    return messi, r


# ------------------------------------------------------------------ i progetti di codice (senza un massimo: erano 400 MB in 12 secondi)
azzera(a_testa=4 * MB)
messi, r = progetti(dora, 30)
chk("una persona sola si ferma", r.status_code == 429 and 4 * MB <= messi <= 5.4 * MB and r.json()["error"] == db.perche, (messi, r.text[:200]))
chk("anche con le chat vuote", dora.post("/api/conversations").status_code == 429)
chk("ma legge ancora", dora.get("/api/conversations").status_code == 200)
chk("puo' cancellare, per fare posto", dora.delete(f"/api/projects/{creati[0]}").status_code == 200)
chk("e uscire", dora.post("/logout").status_code in (200, 303, 307, 405) or dora.get("/logout").status_code in (200, 303, 307))
chk("gli altri non se ne accorgono", elio.post("/api/conversations").status_code == 200 and progetti(elio, 1)[1].status_code == 200)
chk("chi gestisce Jack non si ferma", progetti(capo, 3)[1].status_code == 200 and db.di["capo"] > 8 * MB, db.di)

# Il giorno dopo si riparte.
db._quando = "2000-01-01"
dora.post("/login", data={"username": "dora", "password": "segreta123"})
chk("domani si riparte", dora.post("/api/conversations").status_code == 200 and db.di["dora"] < 110_000 and db.di["elio"] == 0, db.di)

# L'editor salva a ogni pausa: conta quanto cresce il file, non quante volte si salva.
azzera(a_testa=2 * MB)
pid = elio.post("/api/projects", json={"name": "x", "tipo": "codice"}).json()["id"]
stati = [elio.put(f"/api/codice/{pid}/file", json={"percorso": "a.txt", "contenuto": f"{riga}{i}"}).status_code for i in range(40)]
chk("quaranta salvataggi dello stesso file sono uno", set(stati) == {200} and db.di["elio"] < len(riga) + 100_000, (set(stati), db.di["elio"]))

# ------------------------------------------------------------------ quello che si riscrive
# Una riga cambiata resta per circa un minuto anche com'era prima: chi la cambia mille volte riempie il database senza mettere niente.
for _ in range(4):   # si conta dentro a un minuto dell'orologio: se scatta a meta', il conto riparte e la prova si rifa'
    azzera()
    argini.RISCRITTO.a_testa = 3 * MB
    stati, minuto = [], time.time() // 60
    while len(stati) < 60 and 429 not in stati:
        r = elio.put(f"/api/codice/{pid}/file", json={"percorso": "a.txt", "contenuto": f"{len(stati)}{riga}"})
        stati.append(r.status_code)
    if time.time() // 60 == minuto:
        break
chk("chi riscrive troppe volte lo stesso file aspetta un minuto", 9 <= len(stati) <= 16 and r.json()["error"] == argini.RISCRITTO.perche, (len(stati), r.text[:200]))
chk("...anche per cancellare", elio.delete(f"/api/projects/{pid}").status_code == 429)
chk("...ma intanto legge", elio.get("/api/conversations").status_code == 200)
chk("...e lo spazio di oggi non l'ha usato", db.di["elio"] < 500_000, db.di)
chk("gli altri no", dora.post("/api/conversations").status_code == 200)
argini.RISCRITTO._quando = "2000-01-01 00:00"
chk("un minuto dopo si riparte", elio.put(f"/api/codice/{pid}/file", json={"percorso": "a.txt", "contenuto": "ciao"}).status_code == 200)
azzera()
argini.riscritto(5 * MB)
chk("i lavori del server non contano per nessuno", not argini.RISCRITTO.di, argini.RISCRITTO.di)
argini.RISCRITTO.a_testa = 2_000
for i in range(60):
    r = elio.patch("/api/preferenze", json={"nome": f"Elio {i}"})
    if r.status_code != 200:
        break
chk("contano anche le preferenze", r.status_code == 429 and argini.RISCRITTO.di["elio"] > 2_000, (r.status_code, argini.RISCRITTO.di))

# Le chat vuote occupano poco, ma l'elenco si rilegge tutto ogni volta: non se ne fanno centomila.
azzera(a_testa=2 * MB)
quante = 0
while quante < 60 and dora.post("/api/conversations").status_code == 200:
    quante += 1
chk("le chat vuote contano di piu', ma solo per chi le fa", 20 <= quante <= 27 and db.tutti() < 100_000, (quante, db.di, db.tutti()))

# ------------------------------------------------------------------ gli archivi del Team: un file solo, che si riscrive tutto
azzera()
media.MASSIMO_ARCHIVIO, massimo = 300_000, media.MASSIMO_ARCHIVIO
r = dora.post("/api/team", json={"azione": "crea", "nome": "Verdolini", "tipo": "azienda", "settore": "edilizia", "moduli": ["clienti", "fatture"]})
clienti = "/api/team/righe/clienti/clienti"
aggiungi = lambda note, nome="Verdolini": dora.post(clienti, json={"azione": "aggiungi", "valori": {"nome": nome, "note": note}})
importa = lambda quante, nota: dora.post("/api/team/importa/clienti/clienti?nome=a.csv&abbinamento=" + quote(json.dumps({"0": "nome", "1": "note"})),
                                         content=("nome;note\n" + f"Verdolini;{nota}\n" * quante).encode())
prima = aggiungi("la prima")
chk("il Team di prova c'e'", r.status_code == 200 and prima.status_code == 200, (r.text[:200], prima.text[:200]))
rid = prima.json()["riga"]["id"]
r = importa(100, "n" * 4000)
chk("un file che farebbe una scheda enorme non entra", r.status_code == 400 and "è pieno" in r.json()["error"], r.text[:200])
chk("e la scheda resta com'era", dora.get(clienti).json()["totale"] == 1, dora.get(clienti).text[:200])
chk("uno normale entra", importa(60, "n" * 4000).json().get("aggiunte") == 60 and db.di["dora"] > 300_000, db.di)
while (r := aggiungi("n" * 4000)).status_code == 200:
    pass
chk("quando e' piena non se ne aggiungono altre", r.status_code == 400 and "è pieno" in r.json()["error"], r.text[:200])
r = dora.post(clienti, json={"azione": "modifica", "id": rid, "valori": {"note": "ha pagato"}})
chk("ma una riga si cambia ancora", r.status_code == 200, r.text[:200])
chk("e si cancella, per fare posto", dora.post(clienti, json={"azione": "elimina", "id": rid}).status_code == 200)
media.MASSIMO_ARCHIVIO = massimo
argini.RISCRITTO.a_testa, argini.RISCRITTO.di["dora"] = 400_000, 200_000
r = dora.post(clienti, json={"azione": "aggiungi", "valori": {"nome": "Verdolini"}})
chk("riscriverlo troppe volte in un minuto: si aspetta, e non si perde niente", r.status_code == 400 and r.json()["error"] == argini.RISCRITTO.perche, r.text[:200])
azzera()
argini.RISCRITTO.somma(300 * MB, "capo")
chk("chi gestisce Jack non aspetta", capo.post("/api/conversations").status_code == 200)

# In memoria restano solo gli ultimi, e mai quello vecchio se intanto qualcuno l'ha cambiato.
media._APERTI.clear()
media._APERTI_AL_MASSIMO, tanto = 1_000_000, media._APERTI_AL_MASSIMO
for i in range(8):
    media.salva_archivio("team:x", f"prova{i}", {"n": i, "x": "y" * 200_000})
chk("in memoria ne restano pochi", sum(a[2] for a in media._APERTI.values()) <= 1_000_000 and "prova7" in media._APERTI and "prova0" not in media._APERTI, list(media._APERTI))
chk("gli altri si rileggono", media.leggi_archivio("prova0")["n"] == 0)
media._APERTI_AL_MASSIMO = tanto
vero = media._ottieni_backend().ottieni


def lento(media_id, **k):
    vecchio = vero(media_id, **k)
    if media_id == "prova1" and not cambiato:
        cambiato.append(1)
        media.salva_archivio("team:x", "prova1", {"n": "nuovo"})
    return vecchio


cambiato = []
media._chiudi("prova1")
media._ottieni_backend().ottieni = lento
chk("chi legge mentre un altro scrive trova quello nuovo", media.leggi_archivio("prova1")["n"] == "nuovo")
chk("e anche chi legge dopo", media.leggi_archivio("prova1")["n"] == "nuovo")
del media._ottieni_backend().ottieni
r = dora.post("/api/team/importa/clienti/clienti?nome=a.csv", content=b"nome" + b";" * 4_000_000 + b"\nVerdolini;a\n")
chk("un file di sole celle vuote si ferma prima di aprirlo", r.status_code == 400 and "troppo lungo" in r.json()["error"], r.text[:200])
corsia = lambda dove: next((sua for quali, sua, _ in main._InFila.CORSIE if quali.match(dove)), argini.RICHIESTE)
chk("ogni cosa nella sua corsia", [corsia(x) for x in ("/api/team/esporta", "/api/team/esporta/clienti/clienti", "/api/esporta", "/api/conversations", "/api/conversations/",
                                                       "/api/conversations/a1/messages", "/api/team/documenti", "/api/team/documenti/a1/pdf", clienti, "/api/team", "/api/chat")]
    == [argini.DI_COPIE] * 3 + [argini.DI_ELENCHI] * 2 + [argini.DI_TESTI, argini.DI_ELENCHI, argini.DI_FILE, argini.DI_ELENCHI] + [argini.RICHIESTE] * 2)
azzera()

# ------------------------------------------------------------------ gli allegati
azzera(a_testa=4 * MB)
grande = os.urandom(int(1.4 * MB))
manda = lambda c, testo, dati=None: c.post("/api/chat", data={"message": testo}, files=[("file", ("v.bin", dati, "application/octet-stream"))] if dati else None)
chk("due file si tengono", [manda(dora, "tieni", grande).status_code for _ in range(2)] == [200, 200] and db.di["dora"] > 3.7 * MB, db.di)
r = manda(dora, "tieni", grande)
chk("il terzo no: si dice, e il messaggio torna nella casella", r.status_code == 429 and r.json() == {"error": db.perche, "limite_allegati": True}, r.text[:200])
chk("e non si conta", dora.get("/api/preferenze").status_code == 200 and db.di["dora"] < 4.5 * MB, db.di)
chk("un messaggio normale parte ancora", manda(dora, "ciao").json().get("reply") == "Ecco.")
for _ in range(12):
    r = manda(dora, "è lungo " * 24_000)
    if r.status_code != 200:
        break
chk("tanti messaggi lunghissimi invece no", r.status_code == 429 and r.json().get("limite_allegati"), (r.status_code, db.di))

azzera(a_testa=3 * MB)
testo = ("parola " * 140_000).encode()   # il testo di un documento si conserva accanto al file: conta anche lui
r = dora.post("/api/chat", data={"message": "leggi"}, files=[("file", ("a.txt", testo, "text/plain"))])
chk("il testo di un documento conta", r.status_code == 200 and db.di["dora"] > 2 * len(testo) * 4 // 3, (r.status_code, db.di, len(testo)))
try:
    media.salva_testo("dora", "/media/" + "a" * 32 + ".pdf", "x" * 2 * MB)
    chk("e se non c'e' posto non si conserva", False)
except argini.TroppoGrande:
    chk("e se non c'e' posto non si conserva", True)

# ------------------------------------------------------------------ quello che non resta nel database non conta
azzera()
elio.post("/api/voce/trascrivi", files={"audio": ("a.webm", b"x" * 3 * MB, "audio/webm")})
elio.post("/api/code/editor", json={"contenuto": "x" * 2 * MB})
chk("la voce e i file del PC non contano", db.di["elio"] < 10_000, db.di)
chk("chi non e' entrato non conta", TestClient(main.app).post("/api/conversations").status_code == 401 and set(db.di) == {"elio"}, db.di)

# ------------------------------------------------------------------ tanti insieme
azzera(di_tutti=8 * MB)
for nome in ("uno", "due", "tre"):
    db.somma(int(2.7 * MB), nome)
db.somma(6 * MB, "dora")
chk("finito lo spazio di tutti, si ferma chi ne ha preso tanto", manda(dora, "tieni", grande).status_code == 429)
chk("...e non chi oggi ha messo poco", manda(elio, "tieni", grande).status_code == 200 and elio.post("/api/conversations").status_code == 200)

# ------------------------------------------------------------------ e chi gestisce Jack lo viene a sapere
azzera()
sentinella.azzera()
controllo = lambda: next(c for c in sentinella.riepilogo()["controlli"] if c["tipo"] == "spazio")
sentinella._controlla_spazio()
chk("un giorno normale: verde", controllo()["livello"] == "verde" and not sentinella.valuta(), controllo())
db.somma(61 * MB, "dora")   # una persona sola, prima di arrivare al suo massimo
sentinella._controlla_spazio()
avvisi = sentinella.valuta()
chk("tanti dati: un avviso, senza dire di chi", len(avvisi) == 1 and "60 MB" in avvisi[0]["testo"] and "Supabase" in avvisi[0]["testo"] and "dora" not in str(avvisi), avvisi)
db.somma(180 * MB, "elio")
sentinella._controlla_spazio()
chk("e nella pagina dei controlli si vede", controllo()["livello"] == "informativo" and "240 MB" in controllo()["testo"], controllo())

print("TUTTO OK" if not male else f"MALE: {male}")
sys.exit(bool(male))
