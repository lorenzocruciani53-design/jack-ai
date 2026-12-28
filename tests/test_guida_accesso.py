"""La guida quando un sito chiede di entrare (app/guida.py): email e password in uno o due tempi, il codice, il «si'» dal telefono, l'account sospeso, la password sbagliata, «Fallo tu»,
la newsletter che non e' un secondo accesso. Con pagine finte e un'AI finta: non consuma niente.   python tests/test_guida_accesso.py [parola]"""
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
for nome in ("SUPABASE_URL", "SUPABASE_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY", "NVIDIA_NIM_API_KEY", "CLOUDFLARE_API_TOKEN"):
    os.environ[nome] = ""

from app import guida as G  # noqa: E402
from sito_guida import MENU, NEGOZIO, Sito, campo, cosa, link, puls  # noqa: E402

fatte, giuste, SOLO = 0, 0, " ".join(sys.argv[1:])


def ver(si, cosa_, visto=""):
    global fatte, giuste
    if SOLO and SOLO not in cosa_:
        return
    fatte, giuste = fatte + 1, giuste + bool(si)
    print(("OK   " if si else "FAIL ") + cosa_ + ("" if si else f"   -> {str(visto)[:900]}"))


def con(**pagine):
    return {**NEGOZIO, **pagine}


def prova(pagine, inizio, obiettivo, ai=(), **altro):
    s = Sito(pagine, inizio, ai, **altro)
    return s, s.guida(G.Richiesta("guida", obiettivo, se_aperta=True))


EMAIL, PASSWORD, ACCEDI = "Scrivi qui la tua email", "Scrivi qui la tua password", "Clicca «Accedi»"
ENTRA = [EMAIL, PASSWORD, ACCEDI]
INVIO = lambda a: {"esito": "fatto", "tasto": "Enter", "altra": True, "va": "dentro"}  # noqa: E731

# ---- si clicca «Fatture», e il sito prima chiede di entrare
PRIMA = con(inizio={"titolo": "Verdolini", "voci": [*MENU, link("Fatture"), link("Prezzi"), puls("Accedi", dove="in alto a destra")], "va": {"Accedi": "accesso", "Fatture": "accesso", "Prezzi": "prezzi"}})
s, fine = prova(PRIMA, "inizio", "vedere le fatture")
ver(s.grandi() == ["Clicca «Fatture»", *ENTRA, "Clicca l'icona del tuo account", "Clicca «Il mio account»", "Clicca «Fatture»"] and fine.testo == "Ecco: sei in «Le tue fatture».", "«Fatture» porta all'accesso: non è arrivato, si entra e poi «Fatture» si preme di nuovo", (s.grandi(), fine))
ROBOT = con(inizio={"titolo": "Verdolini", "voci": [*MENU, link("Il mio abbonamento")], "va": {"Il mio abbonamento": "robot"}}, robot={"titolo": "Un attimo…", "url": "https://www.verdolini.it/abbonamento", "verifica": 2, "robot": True, "voci": [], "va": {"*": "abbonamento"}})
s, fine = prova(ROBOT, "inizio", "vedere il mio abbonamento")
ver(s.grandi() == ["Clicca «Il mio abbonamento»", "Il sito controlla che tu non sia un robot"] and fine.bene, "al posto dell'abbonamento c'è «non sono un robot»: non è arrivato", (s.grandi(), fine))

# ---- in due tempi, allo stesso indirizzo
DUE = con(accesso={"titolo": "Accedi al tuo account", "url": "https://login.verdolini.it/", "voci": [campo("Email", a="username"), puls("Avanti"), link("Crea un account")], "va": {"Avanti": ("password", ["comparsi «Password», «Indietro»"])}},
          password={"titolo": "Accedi al tuo account", "stessa": True, "url": "https://login.verdolini.it/", "voci": [puls("Indietro"), campo("Password", p=True, a="current-password"), link("Password dimenticata?"), puls("Accedi")], "va": {"Accedi": "dentro"}})
s, fine = prova(DUE, "accesso", "accedere")
ver(s.grandi() == [EMAIL, "Clicca «Avanti»", PASSWORD, ACCEDI] and fine.testo == "Fatto: sei dentro.", "prima l'email e poi la password: una password mai scritta non può essere rifiutata", (s.grandi(), fine))
IGNOTA = {**DUE, "accesso": {**DUE["accesso"], "avvisi": [], "va": {"Avanti": ("ignota", ["la pagina avvisa: «Non troviamo un account con questa email. Email non valida»"])}},
          "ignota": {**DUE["accesso"], "stessa": True, "avvisi": ["Non troviamo un account con questa email. Email non valida"], "voci": [campo("Email", "gia' riempito", a="username"), puls("Avanti"), link("Crea un account")]}}
s, fine = prova(IGNOTA, "accesso", "accedere")
ver(s.grandi()[:3] == [EMAIL, "Clicca «Avanti»", "Il sito non l'ha accettata. Riprova."] and "Non troviamo un account" in s.visti[2]["perche"] and "tinta" not in s.visti[2], "l'email che il sito non conosce si riscrive, e si dice perché", (s.grandi(), s.visti[2:3]))

# ---- Invio al posto di «Accedi»
s, fine = prova(NEGOZIO, "accesso", "accedere", utente={2: INVIO})
ver(s.grandi() == ENTRA[:2] and fine.testo == "Fatto: sei dentro.", "scrive la password e preme Invio: è dentro lo stesso", (s.grandi(), fine))
CODICE = con(accesso={**NEGOZIO["accesso"], "va": {"Accedi": "codice"}}, codice={"titolo": "Verifica", "url": "https://www.verdolini.it/verifica", "voci": [campo("Codice di verifica", a="one-time-code"), puls("Conferma")], "va": {"Conferma": "dentro"}})
for che, r in (("il codice e Invio", INVIO), ("il sito parte da solo all'ultima cifra", lambda a: {"esito": "fatto", "altra": True, "va": "dentro"})):
    s, fine = prova(CODICE, "accesso", "accedere", utente={4: r})
    ver(s.grandi() == [*ENTRA, "Scrivi qui il codice che ti è arrivato"] and fine.testo == "Fatto: sei dentro.", f"{che}: è dentro", (s.grandi(), fine))
s, fine = prova(CODICE, "accesso", "accedere")
ver(s.grandi() == [*ENTRA, "Scrivi qui il codice che ti è arrivato", "Clicca «Conferma»"] and fine.testo == "Fatto: sei dentro.", "il codice e «Conferma»: è dentro", (s.grandi(), fine))

# ---- la password sbagliata
SBAGLIATA = con(accesso={**NEGOZIO["accesso"], "va": {"Accedi": "no"}}, no={**NEGOZIO["accesso"], "stessa": True, "avvisi": ["Email o password errata"], "voci": [campo("Email", "gia' riempito", a="email"), campo("Password", "gia' riempito", p=True, a="current-password"), puls("Accedi")], "va": {"Accedi": "dentro"}})
RIPROVA = "Il sito non l'ha accettata. Riprova."
s, fine = prova(SBAGLIATA, "accesso", "accedere")
ver(s.grandi() == [*ENTRA, RIPROVA, ACCEDI] and s.visti[3]["perche"] == "Il sito dice: «Email o password errata»" and fine.testo == "Fatto: sei dentro.", "la password rifiutata si riscrive anche se è rimasta nel campo", (s.grandi(), fine))
s, fine = prova(SBAGLIATA, "accesso", "accedere", utente={3: {"esito": "fallo"}})
ver(s.grandi() == [*ENTRA, RIPROVA] and s.fatti == ["Accedi", "Accedi"] and fine.testo == "Fatto: sei dentro.", "lo stesso quando «Accedi» l'ha premuto Jack con «Fallo tu»: la password la riscrive lui, e «Accedi» lo ripreme Jack", (s.grandi(), s.fatti, fine))

# ---- «Fallo tu»
s, fine = prova(NEGOZIO, "accesso", "accedere", utente={3: {"esito": "fallo"}})
ver(s.grandi() == ENTRA and fine.testo == "Fatto: sei dentro.", "«Fallo tu» sull'ultimo passo dell'accesso: è dentro", (s.grandi(), fine))
s, fine = prova(NEGOZIO, "account", "vedere le fatture", utente={1: {"esito": "fallo"}})
ver(s.grandi() == ["Clicca «Fatture»"] and fine.testo == "Ecco: sei in «Le tue fatture».", "«Fallo tu» sull'ultimo passo: è arrivato, e lo si dice", (s.grandi(), fine))


class Occupato(Sito):
    """Il PC in quel momento non riesce a premere."""
    quante = 1

    async def fallo(self, p):
        if self.quante:
            self.quante -= 1
            return "no"
        return await super().fallo(p)


s = Occupato(NEGOZIO, "account", utente={1: {"esito": "fallo"}})
fine = s.guida(G.Richiesta("guida", "vedere le fatture", se_aperta=True))
ver(s.grandi() == ["Clicca «Fatture»"] * 2 and s.visti[0].get("fallo") and not s.visti[1].get("fallo") and fine.bene, "Jack non ci riesce: resta lo stesso passo, senza «Fallo tu», e lo preme l'utente", (s.visti, fine))

# ---- la password è giusta, e non si è ancora dentro
TELEFONO = "Conferma dal tuo telefono"


def dopo(**pagina):
    return con(accesso={**NEGOZIO["accesso"], "va": {"Accedi": "sfida"}}, sfida={"titolo": "Verdolini", "url": "https://www.verdolini.it/conferma", "voci": [link("Assistenza")], **pagina})


for capo in ("Approva dall'app sul telefono", "Controlla il telefono", "Abbiamo inviato una notifica al tuo telefono", "Conferma la richiesta nell'app Verdolini", "Approve the request on your phone", "Check your phone", "Tap Yes on your phone to continue"):
    s, fine = prova(dopo(capo=capo, va={"*": "dentro"}), "accesso", "accedere")
    ver(s.grandi() == [*ENTRA, TELEFONO] and s.visti[3]["perche"] == "Il sito aspetta il tuo sì, poi andiamo avanti" and s.visti[3]["avanti"] and s.visti[3]["tinta"] == G.TUA and fine.testo == "Fatto: sei dentro.", f"«{capo}»: tocca a lui, col telefono, e solo dopo è dentro", (s.grandi(), fine))
s, fine = prova(dopo(capo="Controlla il telefono", va={"*": "sfida"}), "accesso", "accedere")
ver(s.grandi() == [*ENTRA, TELEFONO, TELEFONO] and "dentro" not in fine.testo and not fine.testo.startswith("Fatto"), "preme «Avanti» senza aver confermato: non è dentro", (s.grandi(), fine))
for capo in ("Il tuo account è stato sospeso", "Account temporaneamente bloccato", "Your account has been locked", "Troppi tentativi: riprova fra un'ora", "Tu cuenta ha sido suspendida", "Ihr Konto wurde gesperrt"):
    s, fine = prova(dopo(capo=capo, voci=[*MENU, link("Contattaci")]), "accesso", "accedere")
    ver(s.grandi() == ENTRA and not fine.bene and capo.rstrip(".") in fine.testo and "assistenza" in fine.testo, f"«{capo}»: non è dentro, e si dice che cosa scrive il sito", (s.grandi(), fine))
FERMO = {**SBAGLIATA, "no": {**SBAGLIATA["no"], "avvisi": ["Account bloccato per troppi tentativi"]}}
s, fine = prova(FERMO, "accesso", "accedere")
ver(s.grandi() == ENTRA and "Account bloccato per troppi tentativi" in fine.testo and not fine.bene, "account bloccato, scritto sopra ai campi: riprovare lo blocca di più, e non si fa", (s.grandi(), fine))
AVVISA = {**SBAGLIATA, "accesso": {**SBAGLIATA["accesso"], "avvisi": ["Dopo 5 tentativi l'account viene bloccato"]}, "no": {**SBAGLIATA["no"], "avvisi": ["Dopo 5 tentativi l'account viene bloccato", "Password errata"]}}
s, fine = prova(AVVISA, "accesso", "accedere")
ver(s.grandi() == [*ENTRA, RIPROVA, ACCEDI] and fine.testo == "Fatto: sei dentro.", "«dopo 5 tentativi l'account viene bloccato» è solo un avviso: si riprova", (s.grandi(), fine))
s, fine = prova(dopo(capo="Il tuo account è bloccato", voci=[puls("Sblocca account"), link("Assistenza")], va={"Sblocca account": ("dentro", ["la pagina avvisa: «Account sbloccato»"])}), "sfida", "sbloccare l'account")
ver(s.grandi()[:1] == ["Clicca «Sblocca account»"], "voleva proprio sbloccarlo: si va avanti", (s.grandi(), fine))

# ---- come ricevere il codice lo sceglie lui
MODI = [puls("Invia un SMS al numero che finisce per 21"), puls("Chiamami"), puls("Usa l'app Verdolini"), link("Non riesco a farlo adesso")]
for capo in ("Verifica la tua identità", "Conferma che sei tu", "Come vuoi ricevere il codice?", "Verify it's you", "Verifica in due passaggi"):
    s, fine = prova({**dopo(capo=capo, voci=MODI, va={"*": "codice"}), "codice": CODICE["codice"]}, "accesso", "accedere")
    ver(s.grandi() == [*ENTRA, "Scegli come dimostrare che sei tu", "Scrivi qui il codice che ti è arrivato", "Clicca «Conferma»"] and s.visti[3]["numeri"] == [1, 2, 3] and s.visti[3]["tinta"] == G.TUA and fine.testo == "Fatto: sei dentro.", f"«{capo}»: fra SMS, telefonata e app sceglie lui", (s.grandi(), s.visti[3:4], fine))
s, fine = prova({**dopo(capo="Verifica la tua identità", voci=[cosa("scelta", "SMS al numero 333…21", "non spuntata"), cosa("scelta", "Email a a…@verdolini.it", "non spuntata"), puls("Continua")], va={"Continua": "codice"}), "codice": CODICE["codice"]}, "accesso", "accedere",
                utente={4: {"esito": "fatto", "quale": "SMS al numero 333…21"}})
ver(s.grandi()[3:5] == ["Scegli come dimostrare che sei tu", "Clicca «Continua»"] and fine.testo == "Fatto: sei dentro.", "coi pallini: prima sceglie, poi «Continua»", (s.grandi(), fine))
s, fine = prova({**dopo(capo="Verifica la tua identità", voci=MODI, va={"*": "codice"}), "codice": CODICE["codice"], "account": {**NEGOZIO["account"], "va": {"Fatture": "sfida"}}}, "account", "vedere le fatture", utente={4: {"esito": "fatto", "altra": True, "va": "fatture"}})
ver(s.grandi()[:2] == ["Clicca «Fatture»", "Scegli come dimostrare che sei tu"] and not any("Verifica la tua identità" in x for x in s.righe) and fine.testo == "Ecco: sei in «Le tue fatture».", "chi era già entrato: davanti alle fatture il sito rivuole il codice, e non è ancora arrivato", (s.grandi(), fine))

# ---- entrato, e in fondo alla pagina c'è la newsletter
for nome in ("La tua email", "Iscriviti alla newsletter: la tua email"):
    NEWS = con(dentro={"titolo": "Verdolini", "voci": [*MENU, link("Il mio account"), campo(nome, a="email"), puls("Iscriviti")], "va": {"Il mio account": "account", "Iscriviti": "dentro"}})
    s, fine = prova(NEWS, "accesso", "vedere le fatture")
    ver(s.grandi() == [*ENTRA, "Clicca «Il mio account»", "Clicca «Fatture»"] and fine.bene, f"«{nome}» in fondo alla pagina non è un secondo accesso", (s.grandi(), fine))

# ---- parole che somigliano, e non c'entrano
CASA = con(dentro={"titolo": "Verdolini", "capo": "Controlla la tua casa dal telefono", "titoli": ["Account bloccato? Ecco cosa fare", "Guarda i consumi nell'app"], "voci": [*MENU, link("Il mio account"), link("Scarica l'app")], "va": {"Il mio account": "account"}})
s, fine = prova(CASA, "accesso", "vedere le fatture")
ver(s.grandi() == [*ENTRA, "Clicca «Il mio account»", "Clicca «Fatture»"] and fine.bene, "«Controlla la tua casa dal telefono» e «Account bloccato? Ecco cosa fare» sono pubblicità e aiuto", (s.grandi(), fine))
s, fine = prova(CASA, "accesso", "accedere")
ver(s.grandi() == ENTRA and fine.testo == "Fatto: sei dentro.", "…e chi voleva solo entrare è dentro", (s.grandi(), fine))
PRIVATA = con(dentro={"titolo": "Verdolini", "url": "https://www.verdolini.it/accesso/casa", "voci": [*MENU, link("Esci")]})
s, fine = prova(PRIVATA, "accesso", "accedere")
ver(s.grandi() == ENTRA and fine.testo == "Fatto: sei dentro.", "nell'indirizzo c'è ancora «accesso», ma c'è «Esci»: è dentro", (s.grandi(), fine))

print(f"\n{giuste} su {fatte}")
sys.exit(giuste != fatte)
