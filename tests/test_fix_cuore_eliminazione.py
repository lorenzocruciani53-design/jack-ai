"""Correzioni del 20/12/2026 all'eliminazione dell'account (app/rotte_account.py). Niente servizi veri.
Prima, se il database non rispondeva per un attimo, l'eliminazione si fermava a meta': nome bloccato (la persona non
poteva piu' entrare ne' riprovare) ma account, chat e file ancora nel database, e lo dicevano solo i log.
- ogni passo per conto suo: uno che non riesce non ferma gli altri;
- i passi non riusciti restano scritti e ripartono da soli, col giro di ogni ora, finche' non resta niente;
- le prove dei pagamenti (da tenere 10 anni) non si perdono: finche' non sono al sicuro l'account non si cancella;
- se il database non risponde proprio all'inizio l'account resta com'era e l'app dice di riprovare;
- dopo un giorno senza riuscirci parte un avviso all'assistenza, una volta sola.
Dal 22/12/2026 anche: la parola da scrivere vale nella lingua della pagina (prima solo «ELIMINA»: in francese la pagina
chiedeva «SUPPRIMER» e il server lo rifiutava)."""
import os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  SITE_URL="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="", STRIPE_SECRET_KEY="", SUPPORTO_EMAIL="",
                  R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="", GOOGLE_CLIENT_ID="", APPLE_CLIENT_ID="", OPENROUTER_API_KEY="x")
import asyncio, json, re, time, warnings
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import ai_router, backup, config, dispositivi, email_sender, main, memoria, pagamenti, preferenze, promemoria, rotte_account, storage, users

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra), flush=True)
    ok &= bool(c)


class _TempoSvelto:
    """L'orologio vero, ma le attese tra un tentativo e l'altro non fanno aspettare la prova."""
    def __getattr__(self, nome):
        return getattr(time, nome)

    def sleep(self, _secondi):
        pass


rotte_account.time = _TempoSvelto()
PROVE, PREFERENZE, ACCOUNT, DA_FINIRE = rotte_account._PROVE, rotte_account._PREFERENZE, rotte_account._ACCOUNT, rotte_account._DA_FINIRE


def account(nome):
    """Un account con un po' di tutto: 3 chat, un progetto con la sua chat, un ricordo, un promemoria, un acquisto."""
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
    for i in range(3):
        c = storage.crea_conversazione(nome)
        storage.salva_messaggio(c["id"], "user", f"messaggio {i}")
    progetto = storage.crea_progetto(nome, "Casa")
    storage.crea_conversazione(nome, progetto["id"])
    memoria.salva_fatto(ai_router._chiave_memoria(nome), "Ha un gatto che si chiama Leo")
    promemoria.crea(nome, "Dentista", "2030-01-10T09:00:00+00:00")
    preferenze.imposta(nome, {"tono": "formale"})
    preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_acquisti", [{"id": "cs_" + nome, "centesimi": 1000}]))


def resta(nome):
    """Cosa c'e' ancora di suo nel database."""
    return {"account": users.ottieni_utente(nome) is not None, "chat": len(vero_elenco(nome)),
            "progetti": len(storage.elenca_progetti(nome)), "ricordi": len(memoria.elenca_fatti(ai_router._chiave_memoria(nome))),
            "promemoria": len(promemoria.elenca(nome, solo_da_fare=False)),
            "preferenze": bool(preferenze.interni(nome)) or preferenze.ottieni(nome)["tono"] != ""}


NIENTE = {"account": False, "chat": 0, "progetti": 0, "ricordi": 0, "promemoria": 0, "preferenze": False}


def da_finire():
    return preferenze.interni(DA_FINIRE).get("_utenti") or {}


def prove_di(nome):
    return [v for v in (preferenze.interni(pagamenti._ARCHIVIO_LEGALE).get("_voci") or {}).values() if v["username"] == nome]


def passa_tempo(nome, secondi):
    """Come se l'eliminazione di `nome` fosse stata chiesta `secondi` fa."""
    def indietro(d):
        d["_utenti"][nome]["dal"] = int(time.time()) - secondi
    preferenze.aggiorna_interni(DA_FINIRE, indietro)


# Il database che «non risponde» a comando, solo per le chat di certi utenti.
rotto: set = set()
vero_elenco, vera_elimina = storage.elenca_conversazioni, storage.elimina_conversazione
letture = {"n": 0}


def elenco_finto(utente, *a, **k):
    letture["n"] += 1
    if utente in rotto:
        raise ConnectionError("il database non risponde")
    return vero_elenco(utente, *a, **k)


storage.elenca_conversazioni = elenco_finto

# ---------------------------------------------------------------- 1. tutto bene: non resta niente, nemmeno l'appunto
account("elsa")
falliti = rotte_account._elimina_tutto_di("elsa")
ver(falliti == [] and resta("elsa") == NIENTE, "eliminazione normale: non resta niente", falliti, resta("elsa"))
ver("elsa" not in da_finire() and dispositivi.nome_eliminato("elsa"), "niente da finire, e il nome non torna libero")
ver(len(prove_di("elsa")) == 1, "le prove dell'acquisto restano a parte")

# ---------------------------------------------------------------- 2. le chat non si leggono: il resto va via lo stesso
account("aldo")
rotto.add("aldo")
falliti = rotte_account._elimina_tutto_di("aldo")
rotto.discard("aldo")
stato = resta("aldo")
ver(falliti == ["chat"], "il database non risponde sulle chat: resta da fare solo quel passo", falliti)
ver(stato == {**NIENTE, "chat": 3}, "account, progetti, ricordi, promemoria e preferenze sono andati lo stesso (prima "
    "l'eliminazione si fermava li')", stato)
ver(da_finire().get("aldo", {}).get("restano") == ["chat"], "il passo che manca resta scritto", da_finire())
ver(dispositivi.nome_eliminato("aldo"), "il nome e' gia' bloccato: nessuna sessione vale piu'")
rotto.add("aldo")
ver(asyncio.run(rotte_account.riprendi_eliminazioni()) == 0 and resta("aldo")["chat"] == 3,
    "nei primi minuti non si riprova (l'eliminazione potrebbe essere ancora in corso)")
passa_tempo("aldo", 700)
prima = letture["n"]
ver(asyncio.run(rotte_account.riprendi_eliminazioni()) == 0 and letture["n"] > prima and da_finire()["aldo"]["restano"] == ["chat"],
    "dopo si riprova: il database non risponde ancora, resta da fare", da_finire())
rotto.discard("aldo")
rotte_account._in_corso.add("aldo")
prima = letture["n"]
ver(asyncio.run(rotte_account.riprendi_eliminazioni()) == 0 and letture["n"] == prima,
    "se questo server la sta gia' facendo non ne parte una seconda insieme")
rotte_account._in_corso.discard("aldo")
asyncio.run(backup.giro())  # il giro di ogni ora del server
ver(resta("aldo") == NIENTE and "aldo" not in da_finire(), "il giro di ogni ora la finisce da solo: non resta niente",
    resta("aldo"), da_finire())
ver(len(prove_di("aldo")) == 1, "e le prove dei pagamenti ci sono una volta sola")

# ---------------------------------------------------------------- 3. una chat sola non si cancella
account("gina")
ostinata = [c for c in vero_elenco("gina") if not c.get("project_id")][0]["id"]  # una chat fuori dai progetti (l'ordine cambia da un sistema all'altro)
blocco = {"attivo": True}


def elimina_finta(utente, conv_id):
    if blocco["attivo"] and conv_id == ostinata:
        raise ConnectionError("il database non risponde")
    return vera_elimina(utente, conv_id)


storage.elimina_conversazione = elimina_finta
falliti = rotte_account._elimina_tutto_di("gina")
ver(falliti == ["chat"] and [c["id"] for c in vero_elenco("gina")] == [ostinata],
    "una chat che non si cancella non ferma le altre, e non passa per cancellata", falliti)
blocco["attivo"] = False
passa_tempo("gina", 700)
ver(asyncio.run(rotte_account.riprendi_eliminazioni()) == 1 and resta("gina") == NIENTE and "gina" not in da_finire(),
    "alla ripresa va via anche quella")
storage.elimina_conversazione = vera_elimina

# ---------------------------------------------------------------- 4. le prove dei pagamenti prima di tutto
account("bice")
vere_prove = pagamenti.conserva_prove_legali


def prove_rotte(_utente):
    raise ConnectionError("il database non risponde")


pagamenti.conserva_prove_legali = prove_rotte
falliti = rotte_account._elimina_tutto_di("bice")
pagamenti.conserva_prove_legali = vere_prove
stato = resta("bice")
ver(falliti == [PROVE, PREFERENZE, ACCOUNT], "le prove non si salvano: preferenze e account NON si cancellano", falliti)
ver(stato == {**NIENTE, "account": True, "preferenze": True} and preferenze.interni("bice").get("_acquisti"),
    "gli acquisti sono ancora li' (da li' si prendono le prove), il resto e' andato", stato)
ver(not prove_di("bice") and dispositivi.nome_eliminato("bice"), "intanto nessuno entra piu' con quel nome")
passa_tempo("bice", 700)
ver(asyncio.run(rotte_account.riprendi_eliminazioni()) == 1, "alla ripresa si finisce")
voci = prove_di("bice")
ver(len(voci) == 1 and voci[0]["acquisti"] == [{"id": "cs_bice", "centesimi": 1000}] and voci[0]["email"] == "bice@prova.it",
    "le prove sono al sicuro, con l'email dell'account", voci)
ver(resta("bice") == NIENTE and "bice" not in da_finire(), "e solo dopo vanno via preferenze e account", resta("bice"))

# ---------------------------------------------------------------- 5. il database non risponde proprio all'inizio
c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
r = c.post("/registrati", data={"accetto": "1", "email": "carlo@prova.it", "password": "segreta123"})
ver(r.status_code == 303 and users.ottieni_utente("carlo"), "un account vero, entrato dall'app")
storage.crea_conversazione("carlo")
vero_appunto = rotte_account._segna_da_finire


def appunto_rotto(_utente, _restano):
    raise ConnectionError("il database non risponde")


rotte_account._segna_da_finire = appunto_rotto
r = c.post("/api/elimina-account", json={"password": "segreta123", "conferma": "ELIMINA"})
rotte_account._segna_da_finire = vero_appunto
ver(r.status_code == 503 and "riprova" in r.json().get("error", "") and users.ottieni_utente("carlo")
    and len(vero_elenco("carlo")) == 1 and not dispositivi.nome_eliminato("carlo") and c.get("/api/whoami").status_code == 200,
    "non si riesce nemmeno a scrivere cosa c'e' da cancellare: non si tocca niente e l'app dice di riprovare", r.status_code)
vero_segna = dispositivi.segna_eliminato


def segna_rotto(_utente):
    raise ConnectionError("il database non risponde")


dispositivi.segna_eliminato = segna_rotto
r = c.post("/api/elimina-account", json={"password": "segreta123", "conferma": "ELIMINA"})
dispositivi.segna_eliminato = vero_segna
ver(r.status_code == 503 and "riprova" in r.json().get("error", ""), "l'app dice di riprovare", r.status_code, r.text[:200])
ver(users.ottieni_utente("carlo") and len(vero_elenco("carlo")) == 1 and "carlo" not in da_finire()
    and not dispositivi.nome_eliminato("carlo"), "l'account e' ancora intero e il nome non e' bloccato")
ver(c.get("/api/whoami").status_code == 200, "la persona e' ancora dentro: puo' riprovare")
r = c.post("/api/elimina-account", json={"password": "segreta123", "conferma": "ELIMINA"})
ver(r.status_code == 200 and resta("carlo") == NIENTE and c.get("/api/whoami").status_code == 401,
    "al secondo tentativo l'account va via", r.status_code, resta("carlo"))

# L'ultima scrittura («non resta niente») non riesce: l'appunto resta com'era e la ripresa lo chiude.
account("ivo")
scritture = {"n": 0}


def appunto_che_cede(utente, restano):
    scritture["n"] += 1
    if scritture["n"] == 2:
        raise ConnectionError("il database non risponde")
    return vero_appunto(utente, restano)


rotte_account._segna_da_finire = appunto_che_cede
falliti = rotte_account._elimina_tutto_di("ivo")
rotte_account._segna_da_finire = vero_appunto
ver(falliti == [] and resta("ivo") == NIENTE and da_finire().get("ivo", {}).get("restano") == list(rotte_account._PASSI),
    "tutto cancellato ma l'appunto non si riesce a chiudere: resta scritto (meglio rifare che dimenticare)", da_finire())
passa_tempo("ivo", 700)
ver(asyncio.run(rotte_account.riprendi_eliminazioni()) == 1 and "ivo" not in da_finire() and len(prove_di("ivo")) == 1,
    "la ripresa ricontrolla tutto e chiude l'appunto, senza doppioni nelle prove dei pagamenti", da_finire(), len(prove_di("ivo")))

# ---------------------------------------------------------------- 6. ferma da un giorno: avviso all'assistenza
account("dora")
rotto.add("dora")
rotte_account._elimina_tutto_di("dora")
passa_tempo("dora", 2 * 86400)
inviate = []


async def finta_email(destinatario, oggetto, titolo, testo, righe=None, link="", testo_link="", nota=""):
    inviate.append({"a": destinatario, "oggetto": oggetto, "testo": testo, "righe": righe})


vero_servizio, vero_avviso = email_sender.servizio_configurato, email_sender.invia_avviso
email_sender.invia_avviso = finta_email
email_sender.servizio_configurato = lambda: "brevo"
config.SUPPORTO_EMAIL = "aiuto@prova.it"
asyncio.run(rotte_account.riprendi_eliminazioni())
ver(len(inviate) == 1 and inviate[0]["a"] == "aiuto@prova.it" and "dora" in inviate[0]["testo"] and inviate[0]["righe"] == ["chat"],
    "dopo un giorno l'assistenza riceve un'email con cosa resta da cancellare", inviate)
ver(da_finire()["dora"].get("avvisato") is True, "e resta scritto che e' stata avvisata")
asyncio.run(rotte_account.riprendi_eliminazioni())
ver(len(inviate) == 1, "una volta sola, anche se si continua a riprovare ogni ora")
rotto.discard("dora")
ver(asyncio.run(rotte_account.riprendi_eliminazioni()) == 1 and resta("dora") == NIENTE and da_finire() == {},
    "quando il database torna l'eliminazione si finisce e l'elenco resta vuoto", da_finire())
email_sender.servizio_configurato, email_sender.invia_avviso = vero_servizio, vero_avviso
config.SUPPORTO_EMAIL = ""

# ---------------------------------------------------------------- 7. la parola da scrivere, in ogni lingua
CHIEDE = ("Scrivi ELIMINA per confermare", "Scrivi ELIMINA per confermare.",
          "Ti chiedo la password, di scrivere ELIMINA e un codice per email. Se vuoi una copia, scarica prima i tuoi dati.")
storte, lingue = {}, sorted((pathlib.Path(__file__).resolve().parents[1] / "static" / "lingue").glob("*.js"))
for f in lingue:
    t = f.read_text(encoding="utf-8")
    tradotte = json.loads(t[t.index("{"): t.rindex("}") + 1])
    chieste = [{p for p in re.findall(r"[^\W\d_]+", tradotte[frase]) if rotte_account._parola_elimina(p)} for frase in CHIEDE]
    if len(set.intersection(*chieste)) != 1:
        storte[f.stem] = chieste
ver(len(lingue) >= 49 and not storte, "in ogni lingua la pagina chiede una parola sola, sempre la stessa, e il server la accetta", storte)
ver(all(rotte_account._parola_elimina(p) for p in ("elimina", " ELIMINA ", "«Supprimer»", "sil", "SİL", "διαγραφή", "sterge", "XOA", "удалить"))
    and not any(rotte_account._parola_elimina(p) for p in ("", None, "ok", "ELIMINA TUTTO", "NON ELIMINARE", 0, ["ELIMINA", "x"])),
    "vale anche minuscola, senza accenti o tra virgolette, e nient'altro")
r = c.post("/registrati", data={"accetto": "1", "email": "lia@prova.it", "password": "segreta123"})
r = c.post("/api/elimina-account", json={"password": "segreta123", "conferma": "ANNULLA"})
ver(r.status_code == 400 and "ELIMINA" in r.json().get("error", "") and users.ottieni_utente("lia"), "con un'altra parola non si elimina niente", r.status_code, r.text[:200])
r = c.post("/api/elimina-account", json={"password": "segreta123", "conferma": "SUPPRIMER"})
ver(r.status_code == 200 and not users.ottieni_utente("lia"), "chi usa Jack in francese scrive «SUPPRIMER» e l'account va via", r.status_code, r.text[:200])

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
