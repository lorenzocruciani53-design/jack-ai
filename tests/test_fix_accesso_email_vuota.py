"""Accesso con Google/Apple senza email verificata: ognuno ha il SUO account. Prima l'account nasceva con l'email
vuota (stringa vuota, non «nessuna»): il database ammette una sola email uguale, la seconda persona senza email
riceveva «email gia' usata», Jack cercava «l'account con quell'email» (vuota), trovava quello della prima e la faceva
entrare li' dentro. Nessun servizio vero: il database e' quello finto in memoria, con sopra la stessa regola
dell'email unica di Supabase."""
import os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  SITE_URL="", GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="", APPLE_CLIENT_ID="", OPENROUTER_API_KEY="",
                  BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="")
from fastapi.testclient import TestClient
from app import accesso_esterno, auth, config, main, users

assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"
ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


# ------------------------------------------------------------------ il database finto, con l'email unica come quello vero
b = users._ottieni_backend()
registra_vero = b.registra
arrivate = []  # le email come arrivano al database


def registra_con_indice(username, email, password_hash, confermata):
    """Come l'indice di schema.sql: «unique (lower(email)) where email is not null». La stringa vuota NON e' «nessuna»."""
    arrivate.append(email)
    if username in b._utenti:
        raise RuntimeError('23505 duplicate key value violates unique constraint "users_pkey"')
    if email is not None and any(u.get("email") is not None and u["email"].lower() == email.lower() for u in b._utenti.values()):
        raise RuntimeError('23505 duplicate key value violates unique constraint "users_email_unica"')
    return registra_vero(username, email, password_hash, confermata)


def cerca_come_supabase(email):
    """Come la ricerca vera (ILIKE sul testo intero): chi cerca l'email vuota «trova» la riga con l'email vuota."""
    for u in b._utenti.values():
        if u.get("email") is not None and u["email"].lower() == email.lower():
            return dict(u)
    return None


b.registra = registra_con_indice
b.trova_da_email = cerca_come_supabase

# Un account di prima della correzione: Google senza email verificata, salvato con l'email vuota.
registra_vero("google.utente", "", None, True)
users.collega_accesso("google.utente", "google", "sub-vecchio")
users.registra("anna", "anna@esempio.it", "password-anna", confermata=True)

# ------------------------------------------------------------------ 1. senza email: ognuno il suo account
primo, nuovo1 = accesso_esterno.account_per("google", "sub-uno", "")
secondo, nuovo2 = accesso_esterno.account_per("google", "sub-due", "")
ver(nuovo1 and nuovo2 and len({primo, secondo, "google.utente"}) == 3,
    "due persone senza email (e una di prima): tre account diversi", primo, secondo)
ver(arrivate[-2:] == [None, None], "al database arriva «nessuna email», mai la stringa vuota", arrivate)
ver(users.ottieni_utente(primo).get("email") is None and users.ottieni_utente(secondo).get("email") is None,
    "gli account nuovi senza email hanno «nessuna email»")
ver(accesso_esterno.account_per("google", "sub-uno", "") == (primo, False), "la prima persona rientra nel suo account")
ver(accesso_esterno.account_per("google", "sub-due", "") == (secondo, False), "la seconda nel suo")
ver(users.trova_da_accesso("google", "sub-vecchio")["username"] == "google.utente"
    and users.ottieni_utente("google.utente").get("google_sub") == "sub-vecchio",
    "l'account di prima (email vuota) resta della persona di prima")
terzo, _ = accesso_esterno.account_per("apple", "sub-mela", "")
ver(terzo not in (primo, secondo, "google.utente") and users.ottieni_utente(terzo).get("apple_sub") == "sub-mela",
    "anche con Apple: un account suo")

# ------------------------------------------------------------------ 2. mai cercare per email vuota
ver(users.trova_da_email("") is None and users.trova_da_email("   ") is None and users.trova_da_email(None) is None,
    "trova_da_email senza email non trova nessuno (nemmeno l'account di prima con l'email vuota)")
users.imposta_email(primo, "")
ver(users.ottieni_utente(primo).get("email") is None, "imposta_email con l'email vuota salva «nessuna email»")

# ------------------------------------------------------------------ 3. se il database rifiuta lo stesso: errore, mai l'account di un altro
cerca_vero = users.trova_da_email
cercate = []
users.trova_da_email = lambda email: (cercate.append(email), cerca_vero(email))[1]


def rifiuta(username, email, password_hash, confermata):
    raise RuntimeError("23505 duplicate key value violates unique constraint")


b.registra = rifiuta
try:
    accesso_esterno.account_per("google", "sub-quattro", "")
    ver(False, "senza email e col database che rifiuta: doveva dare errore")
except accesso_esterno.AccessoErrore as exc:
    ver(exc.codice == "non-riuscito", "senza email e col database che rifiuta: «accesso non riuscito», non l'account di un altro")
ver(cercate == [] and users.trova_da_accesso("google", "sub-quattro") is None,
    "...senza cercare nessun account per email vuota e senza collegare niente", cercate)
try:
    accesso_esterno.account_per("google", "sub-cinque", "nuova@esempio.it")
    ver(False, "con email mai vista e database che rifiuta: doveva dare errore")
except accesso_esterno.AccessoErrore as exc:
    ver(exc.codice == "non-riuscito", "email mai vista e database che rifiuta (nome doppio): errore pulito, non un 500")

# ------------------------------------------------------------------ 4. email vera, account nato un istante prima dal modulo
# Qualcuno si e' appena iscritto dal modulo con l'email di Bea e una password scelta da lui (email mai confermata);
# nello stesso istante Bea entra con Google. L'account e' suo, ma quella password non deve restare.
b.registra = registra_con_indice
visti = []


def cerca_dopo(email):
    visti.append(email)
    if len(visti) == 1:  # alla prima ricerca l'account non c'e' ancora: nasce subito dopo
        registra_vero("bea", "bea@esempio.it", users._hash_password("scelta-dal-ladro"), False)
        return None
    return cerca_vero(email)


users.trova_da_email = cerca_dopo
nome, nuovo = accesso_esterno.account_per("google", "sub-bea", "bea@esempio.it")
users.trova_da_email = cerca_vero
bea = users.ottieni_utente("bea")
ver((nome, nuovo) == ("bea", False) and bea.get("google_sub") == "sub-bea", "account nato un istante prima: si entra in quello")
ver(not users.ha_password(bea) and not users.verifica_password("bea", "scelta-dal-ladro") and users.email_confermata(bea),
    "...ma la password scelta da un altro (email mai confermata) viene tolta")

# ------------------------------------------------------------------ 5. la strada vera: il ritorno da Google
async def identita_finta(request, fornitore, codice):
    return f"sub-{codice}", ""  # Google non ha dato un'email verificata


accesso_esterno.identita = identita_finta
accesso_esterno.controlla_stato = lambda fornitore, stato, cookie: ""


def entra_con(codice):
    c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
    r = c.get(f"/auth/google/callback?code={codice}&state=s")
    gettone = r.cookies.get(auth.COOKIE_NAME) or ""
    return r, (auth.read_session(gettone) or {}).get("u")


r1, chi1 = entra_con("rosa")
r2, chi2 = entra_con("lino")
r3, chi3 = entra_con("rosa")
ver(r1.status_code == 303 and r1.headers["location"] == "/chat" and chi1 and chi2 and chi1 != chi2,
    "dal ritorno di Google: due persone senza email entrano in due account diversi", chi1, chi2)
ver(chi3 == chi1, "e chi torna rientra nel suo")
b.registra = rifiuta
r4, chi4 = entra_con("ugo")
ver(r4.status_code == 303 and r4.headers["location"] == "/?errore=non-riuscito" and chi4 is None,
    "se l'account non si riesce a creare: «accesso non riuscito», non si entra da nessuna parte", r4.headers.get("location"))


def rotto(*a, **k):
    raise ConnectionError("il database non risponde")


vero_accesso = users.trova_da_accesso
users.trova_da_accesso = rotto
r5, chi5 = entra_con("eva")
users.trova_da_accesso = vero_accesso
ver(r5.status_code == 303 and r5.headers["location"] == "/?errore=non-riuscito" and chi5 is None,
    "database che non risponde durante l'accesso con Google: messaggio chiaro, non la pagina bianca d'errore", r5.status_code)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
