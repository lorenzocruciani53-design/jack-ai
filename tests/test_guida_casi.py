"""La guida nei casi trovati da chi l'ha provata per romperla (27/12/2026): interruttori col nome al contrario, uscire da un gruppo, due carte fra cui scegliere, tre campi «Password»,
l'accesso scaduto, il finto tecnico detto due messaggi prima, le risposte a «Su quale sito?». Con pagine finte e un'AI finta: non consuma niente.   python tests/test_guida_casi.py [parola]"""
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
for nome in ("SUPABASE_URL", "SUPABASE_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY", "NVIDIA_NIM_API_KEY", "CLOUDFLARE_API_TOKEN"):
    os.environ[nome] = ""

from app import guida as G, guida_versi, rischi, truffe  # noqa: E402
from sito_guida import MENU, Sito, campo, cosa, link, puls, scegli  # noqa: E402

fatte, giuste, SOLO = 0, 0, " ".join(sys.argv[1:])


def ver(si, cosa_, visto=""):
    global fatte, giuste
    if SOLO and SOLO not in cosa_:
        return
    fatte, giuste = fatte + 1, giuste + bool(si)
    print(("OK   " if si else "FAIL ") + cosa_ + ("" if si else f"   -> {str(visto)[:900]}"))


def pag(titolo, voci, va=None, **k):
    return {"titolo": f"{titolo} · Verdolini", "capo": titolo, "url": k.pop("url", "https://www.verdolini.it/" + titolo.lower().replace(" ", "-")), "voci": [*MENU, *voci], "va": va or {}, **k}


def giro(frase, pagine, inizio="a", ai=(), **altro):
    """Dalla frase detta in chat fino alla fine: (sito, fine)."""
    r = G.chiede(frase)
    s = Sito(pagine, inizio, ai=ai, **altro)
    return s, s.guida(r if r and r.obiettivo else G.Richiesta("guida", frase, se_aperta=True))


# ------------------------------------------------------------------ interruttori: come si chiamano, e come devono finire
def spunta(nome, accesa, frase):
    """(i passi mostrati, com'e' la casella alla fine, come si chiude la guida)."""
    s, fine = giro(frase, {"a": pag("Impostazioni", [cosa("casella", nome, "spuntata" if accesa else "non spuntata")])}, ai=[scegli(nome)] * 3)
    return s.grandi(), next(v for v in s.pagina()["voci"].values() if v["n"] == nome)["s"], fine


for frase, nome, prima, dopo in (
        ("dove clicco per disattivare il rinnovo automatico?", "Rinnovo automatico", True, False), ("dove clicco per attivare il tema scuro?", "Tema scuro", False, True),
        ("dove clicco per nascondere il profilo?", "Profilo privato", False, True), ("dove clicco per togliere la pubblicità?", "Senza pubblicità", False, True),
        ("dove clicco per disattivare le notifiche?", "Silenzia notifiche", False, True), ("dove clicco per disattivare le notifiche?", "Notifiche in pausa", False, True),
        ("dove clicco per disattivare l'audio?", "Audio spento", False, True), ("dove clicco per bloccare la carta?", "Carta bloccata", False, True),
        ("dove clicco per sospendere la carta?", "Carta attiva", True, False), ("dove clicco per disattivare il commento?", "Commenti disattivati", False, True),
        ("dove clicco per disattivare il profilo privato?", "Profilo privato", True, False)):
    passi, alla_fine, fine = spunta(nome, prima, frase)
    ver(passi == [f"{'Metti la spunta su' if dopo else 'Togli la spunta da'} «{nome}»"] and alla_fine == ("spuntata" if dopo else "non spuntata") and fine.bene, f"«{frase}» con la casella «{nome}»", (passi, alla_fine, fine))
passi, alla_fine, fine = spunta("Rinnovo automatico", False, "dove clicco per disattivare il rinnovo automatico?")
ver(not passi and "già come vuoi" in fine.testo, "il rinnovo è già spento: lo dice, e non fa toccare niente", (passi, fine))

for frase, nome in (("dove clicco per disattivare le notifiche push?", "Attiva/disattiva notifiche push"), ("dove clicco per disattivare la verifica in due passaggi?", "Attiva o disattiva la verifica in due passaggi"),
                    ("dove clicco per sbloccare la carta di credito?", "Blocca/sblocca carta di credito"), ("dove clicco per rimuovere un dispositivo?", "Aggiungi o rimuovi dispositivo"),
                    ("dove clicco per disattivare la verifica in due passaggi?", "Attivazione verifica in due passaggi"), ("turn off two-step verification dove clicco?", "Turn on or off two-step verification")):
    s, fine = giro(frase, {"a": pag("Impostazioni", [puls(nome)], {nome: "b"}), "b": pag("Fatto", [])})
    ver(s.visti and s.visti[0]["nome"] == nome, f"«{nome}» fa tutt'e due le cose: si preme", (s.grandi(), fine))
for frase, nome in (("guidami ad attivare la verifica in due passaggi", "Disattiva la verifica in due passaggi"), ("dove clicco per disattivare il rinnovo automatico?", "Attiva rinnovo automatico")):
    s, fine = giro(frase, {"a": pag("Impostazioni", [puls(nome)], {nome: "b"}), "b": pag("Fatto", [])})
    ver(not s.visti and "già come vuoi" in fine.testo, f"«{nome}» farebbe il contrario: non si preme", (s.grandi(), fine))

# ------------------------------------------------------------------ uscire da un gruppo non è uscire dall'account
GRUPPO = {"a": pag("Gruppo Cena", [link("Membri"), puls("Esci dal gruppo"), link("Esci")], {"Esci dal gruppo": "casa", "Esci": "fuori"}), "casa": pag("I tuoi gruppi", [link("Gruppi"), link("Esci")], {"Gruppi": "casa"}),
          "fuori": pag("Accedi", [campo("Email"), campo("Password", p=True, a="current-password"), puls("Accedi")])}
for frase in ("dove clicco per uscire dal gruppo?", "dove clicco per uscire dal gruppo Cena?", "dove clicco per abbandonare il gruppo?"):
    s, fine = giro(frase, GRUPPO, ai=['{"numero": 0}'] * 4)
    ver(s.grandi() == ["Clicca «Esci dal gruppo»"] and s.visti[0]["tinta"] == G.TUA and not s.visti[0].get("fallo") and fine.bene, f"«{frase}»: un clic solo, e lo fa lui", (s.grandi(), fine))
s, fine = giro("dove clicco per uscire?", {**GRUPPO, "a": pag("Gruppo Cena", [puls("Esci dal gruppo"), link("Esci")], {"Esci dal gruppo": "casa", "Esci": "fuori"})})
ver(s.grandi() == ["Clicca «Esci»"], "«uscire» e basta: dall'account", (s.grandi(), fine))

# ------------------------------------------------------------------ più d'una fra cui scegliere: sceglie lui
CARTE = {"a": pag("Le tue carte", [puls("Rimuovi Visa che finisce con 4242"), puls("Rimuovi Mastercard che finisce con 1111"), puls("Aggiungi una carta")], {"*": ("a", ["la pagina avvisa: «Carta rimossa»"]), "Rimuovi Visa che finisce con 4242": ("a", ["la pagina avvisa: «Carta rimossa»"])})}
for frase in ("dove clicco per togliere una carta?", "dove clicco per rimuovere una carta di credito?"):
    s, fine = giro(frase, CARTE)
    ver(s.grandi()[:1] == ["Scegli quello che vuoi"] and len(s.visti[0]["numeri"]) == 2 and not s.visti[0].get("fallo"), f"«{frase}»: due carte, un riquadro attorno a tutte e due", (s.grandi(), s.visti[:1]))
s, fine = giro("guidami a rimuovere la Visa", CARTE)
ver(s.visti[0]["nome"] == "Rimuovi Visa che finisce con 4242" and s.visti[0]["tinta"] == G.TUA and "Carta rimossa" in fine.testo, "«rimuovere la Visa»: quella, e nient'altro", (s.grandi(), fine))

# ------------------------------------------------------------------ password: tre campi uguali, l'email rifiutata, l'accesso scaduto
TRE = {"a": pag("Cambia password", [campo("Password", p=True), campo("Password", p=True), campo("Password", p=True), puls("Salva")], {"Salva": ("b", ["la pagina avvisa: «Password aggiornata»"])}), "b": pag("Sicurezza", [link("Esci")])}
s, fine = giro("dove clicco per cambiare la password?", TRE)
ver(len({x["numero"] for x in s.visti}) == 4 and [("adesso" in x["testo"], "nuova" in x["testo"]) for x in s.visti[:3]] == [(True, False), (False, True), (False, True)] and "Password aggiornata" in fine.testo, "tre campi tutti «Password»: quella di adesso, la nuova, la nuova un'altra volta", (s.grandi(), fine))
VOLO = {"a": pag("Chi parte", [x for _i in range(3) for x in (campo("Nome", "obbligatorio"), campo("Cognome", "obbligatorio"))] + [puls("Continua")], {"Continua": "b"}), "b": pag("Scegli il posto", [puls("Posto 12A"), puls("Posto 12B")])}


def il_primo_vuoto(domanda):
    """L'AI che guarda l'elenco: il primo campo ancora da riempire, e poi «Continua»."""
    righe = [x.split(". ", 1) for x in domanda.split("ELENCO")[-1].splitlines() if x.split(".")[0].isdigit()]
    n, nome = next(((n, x) for n, x in righe if "campo di testo" in x and "riempito" not in x), next(((n, x) for n, x in righe if x.startswith("Continua")), (0, "")))
    return {"numero": int(n), "nome": nome.split(" (")[0].split(" [")[0], "perche": "", "poi": [], "sicuro": True}


s, fine = giro("guidami a compilare i dati dei passeggeri", VOLO, ai=[il_primo_vuoto] * 9, utente={8: {"esito": "basta"}})
ver([x["numero"] for x in s.visti[:7]] == [4, 5, 6, 7, 8, 9, 10], "tre passeggeri, «Nome» e «Cognome» tre volte: si riempiono tutti, in ordine", (s.grandi(), [x["numero"] for x in s.visti], fine))
ACCESSO = lambda voci, va, **k: pag("Accedi", voci, va, url="https://www.verdolini.it/accedi", **k)
DUE = {"a": ACCESSO([campo("Email"), puls("Avanti")], {"Avanti": ("no", ["la pagina avvisa: «Non troviamo nessun account con questa email»"])}), "no": ACCESSO([campo("Email"), puls("Avanti")], {"Avanti": "due"}, stessa=True, avvisi=["Non troviamo nessun account con questa email"]),
       "due": {**ACCESSO([campo("Password", p=True, a="current-password"), puls("Accedi")], {"Accedi": "dentro"}), "url": "https://id.verdolini.it/v2"}, "dentro": pag("Il mio conto", [link("Fatture"), link("Esci")])}
s, fine = giro("guidami ad accedere", DUE)
ver(s.grandi() == ["Scrivi qui la tua email", "Clicca «Avanti»", "Il sito non l'ha accettata. Riprova.", "Clicca «Avanti»", "Scrivi qui la tua password", "Clicca «Accedi»"] and fine.testo == "Fatto: sei dentro.", "l'email rifiutata, poi la password: «non l'ha accettata» si dice solo dell'email", (s.grandi(), fine))
SCADUTA = {"a": pag("Verdolini", [link("Fatture"), link("Esci")], {"Fatture": "scaduta"}), "scaduta": pag("Sessione scaduta", [link("Esci"), puls("Accedi di nuovo")], {"Accedi di nuovo": "entra"}),
           "entra": ACCESSO([campo("Email"), campo("Password", p=True, a="current-password"), puls("Accedi")], {"Accedi": "fatture"}), "fatture": pag("Le tue fatture", [link("Esci")])}
s, fine = giro("dove clicco per vedere le fatture?", SCADUTA)
ver(s.grandi()[:2] == ["Clicca «Fatture»", "Clicca «Accedi di nuovo»"] and fine.testo == "Ecco: sei in «Le tue fatture».", "sessione scaduta, e nel menu c'è ancora «Esci»: si rientra, e si arriva alle fatture", (s.grandi(), fine))

# ------------------------------------------------------------------ paga, ordina, o ne parla soltanto
male = [n for n in ("Conferma i dati di pagamento e ordina", "Conferma e ordina", "Paga ora", "Ordina e paga") if rischi.che_rischia(n, "pulsante") != "paga"]
ver(not male, "«Conferma i dati di pagamento e ordina» paga", male)
male = [n for n in ("Preferenze di pagamento", "Sistema di pagamento", "Scadenza di pagamento", "Piani di pagamento", "Frequenza di pagamento", "Filtra e ordina", "Metodi di pagamento") if rischi.che_rischia(n, "pulsante") == "paga"]
ver(not male, "«Preferenze di pagamento», «Filtra e ordina»: non pagano", male)

# ------------------------------------------------------------------ il finto tecnico, anche detto prima
ver(truffe.truffa("Un signore al telefono dice che il mio PC è infetto") and truffe.ancora(["Un signore al telefono dice che il mio PC è infetto"], "guidami a scaricare AnyDesk", "scaricare AnyDesk", ""), "il PC «infetto» detto al telefono, e poi AnyDesk: ci si ferma")
ver(not truffe.truffa("L'assistenza di Netflix mi ha detto di cambiare la password, dove clicco?") and truffe.truffa("Uno dell'assistenza mi dice al telefono di cambiare la password della banca, dove clicco?"), "l'assistenza che consiglia di cambiare la password sì, al telefono no")

# ------------------------------------------------------------------ la risposta a «Su quale sito?»
CHIESTO = G.Richiesta("guida", "cambiare la password")
male = [x for x in ("Marta ha risposto?", "È urgente", "Nel progetto usa Stripe per i pagamenti", "scrivi a Marta che Netflix non va", "Correggi il bug nel carrello", "Lascia perdere", "Domani ho una riunione alle nove") if G._il_sito(CHIESTO, x)]
ver(not male, "«Marta ha risposto?», «È urgente», un lavoro per Jack: non sono siti", male)
male = [x for x in ("Netflix", "su Spotify", "è Instagram", "Poste Italiane", "Sul sito dell'INPS", "netflix.com", "Netflix per favore") if not (r := G._il_sito(CHIESTO, x)) or not (r.url or r.cerca or r.sito)]
ver(not male, "«Netflix», «su Spotify», «è Instagram»: sì", male)

# ------------------------------------------------------------------ il server non carica i dizionari di tutte le lingue (60 MB) al primo messaggio
codice = "from app import guida_pulsanti, lingue\nfor x in ('ciao', 'dove cambio la voce?', 'Mostramelo'):\n    guida_pulsanti.capita(x, [{'role': 'assistant', 'content': 'Si cambia dalle impostazioni.'}], False, lingua='de')\nprint(lingue._dizionario.cache_info().currsize)"
quante = subprocess.run([sys.executable, "-c", codice], capture_output=True, text=True, cwd=ROOT, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
ver(quante.stdout.strip().isdigit() and int(quante.stdout) <= 2, "al primo messaggio si legge solo la lingua di chi scrive", (quante.stdout, quante.stderr[-400:]))

# ------------------------------------------------------------------ davanti alla cassa: prima la carta, poi si paga. Senza chiedere a nessuna AI
def della_carta(n, a, s=""):
    return {"n": n, "l": n, "t": "campo di testo", "a": a, "s": s}


CARTA = [della_carta("Numero della carta", "cc-number"), della_carta("Scadenza (MM/AA)", "cc-exp"), della_carta("CVV", "cc-csc"), della_carta("Titolare", "cc-name")]
PATTI = cosa("casella", "Accetto le condizioni di vendita", "non spuntata")


def alla_cassa(che, voci, ai=()):
    pagine = {"cassa": {"url": "https://www.verdolini.example/checkout", "titolo": "Pagamento - Verdolini", "carta": True, "voci": voci, "va": {"Paga 49,90 €": ("fatto", ["adesso sei su «Ordine confermato»"]), "Paga con PayPal": ("fatto", ["adesso sei su «Ordine confermato»"])}},
              "fatto": {"url": "https://www.verdolini.example/grazie", "titolo": "Ordine confermato", "voci": [link("Home")], "va": {}}}
    s = Sito(pagine, "cassa", ai=list(ai))
    return s, s.guida(G.Richiesta("guida", che, se_aperta=True))


for che in ("pagare l'ordine", "finire l'ordine", "completare l'acquisto", "confermare il pagamento", "comprarlo"):
    s, fine = alla_cassa(che, [campo("Codice sconto"), puls("Applica"), *CARTA, PATTI, puls("Paga 49,90 €"), puls("Paga con PayPal")])
    ver([x["nome"] for x in s.visti] == ["Numero della carta", "Scadenza (MM/AA)", "CVV", "Titolare", "Accetto le condizioni di vendita", "Paga 49,90 €"] and all(x["tinta"] == G.TUA and not x.get("fallo") for x in s.visti) and not s.chieste and fine.bene,
        f"«{che}» alla cassa: la carta, le condizioni e poi si paga; lo sconto no", (s.grandi(), len(s.chieste), fine))
s, fine = alla_cassa("pagare l'ordine", [della_carta("Numero della carta", "cc-number", "gia' riempito"), della_carta("Scadenza (MM/AA)", "cc-exp", "gia' riempito"), della_carta("CVV", "cc-csc"), puls("Paga 49,90 €")])
ver([x["nome"] for x in s.visti] == ["CVV", "Paga 49,90 €"], "la carta l'ha gia' scritta il browser: manca solo il codice dietro", s.grandi())
s, fine = alla_cassa("pagare con PayPal", [*CARTA, puls("Paga 49,90 €"), puls("Paga con PayPal")])
ver([x["nome"] for x in s.visti] == ["Paga con PayPal"], "chi paga con PayPal non scrive la carta", s.grandi())
s, fine = alla_cassa("pagare con PayPal", [cosa("scelta", "Carta di credito", "spuntata"), cosa("scelta", "PayPal", "non spuntata"), *CARTA, puls("Paga 49,90 €")])
ver(s.visti and s.visti[0]["nome"] == "PayPal", "PayPal e' una scelta da spuntare: prima quella", s.grandi())
s, fine = alla_cassa("pagare con Google Pay", [*CARTA, puls("Paga 49,90 €"), puls("Paga con PayPal"), puls("G Pay")])
ver(s.visti and s.visti[0]["nome"] == "G Pay", "«Google Pay» si legge anche «G Pay»", s.grandi())
s, fine = alla_cassa("pagare l'ordine", [*CARTA, puls("Paga 49,90 €"), puls("Paga in 3 rate")])
ver(s.visti and s.visti[0]["nome"] == "Numero della carta", "le rate sono un'altra strada: la sceglie lui", s.grandi())
s, fine = alla_cassa("mettere il codice sconto", [campo("Codice sconto"), puls("Applica"), *CARTA, puls("Paga 49,90 €")])
ver([x["nome"] for x in s.visti][:2] == ["Codice sconto", "Applica"] and "Paga 49,90 €" not in [x["nome"] for x in s.visti], "chi vuole mettere lo sconto non paga", s.grandi())


# ------------------------------------------------------------------ «Accetto» accanto ai «Termini», l'email di chi riceve, come iscriversi (wetransfer.com, wordpress.com, eniplenitude.com, 27/12/2026)
def su_un_sito(pagine, inizio, che, ai=(), **altro):
    s = Sito({nome: {"url": f"https://www.verdolini.example/{nome}", "va": {}, **pagina} for nome, pagina in pagine.items()}, inizio, ai=list(ai), **altro)
    return s, s.guida(G.Richiesta("guida", che, se_aperta=True))


s, fine = su_un_sito({"a": {"titolo": "Invia file grandi", "capo": "Ci sei quasi", "voci": [*MENU, link("Termini di Servizio"), link("Informativa sulla privacy"), puls("Accetto")], "va": {"Accetto": "b"}},
                 "b": {"titolo": "Invia file grandi", "voci": [*MENU, puls("Aggiungi file"), campo("Invia un'e-mail a"), campo("La tua e-mail"), puls("Trasferisci")]}}, "a", "mandare un file grande",
                ai=[{"numero": 4, "nome": "Accetto", "perche": "Accetta i cookie e sblocca l'invio", "sicuro": True}, scegli("Invia un'e-mail a")])
ver(s.visti and s.visti[0]["nome"] == "Accetto" and s.visti[0].get("tinta") == G.TUA and not s.visti[0].get("fallo") and "cookie" not in str(s.visti[0].get("perche")) and "Leggi" in s.visti[0]["perche"], "«Accetto» accanto a «Termini di Servizio»: li legge e li accetta lui, e non si dice che sono i cookie", s.visti[:1])
ver(any(x["testo"] == "Scrivi qui l'email di chi riceve" for x in s.visti), "«Invia un'e-mail a» vuole l'email dell'altro, non la sua", [x["testo"] for x in s.visti])
for nome, giusta in (("Email del destinatario", "Scrivi qui l'email di chi riceve"), ("Send to", "Riempi «Send to»"), ("Email dell'amico", "Scrivi qui l'email di chi riceve"), ("La tua email", "Scrivi qui la tua email"), ("E-mail a cui inviare il codice", "Scrivi qui la tua email"),
                     ("La tua e-mail di lavoro", "Scrivi qui la tua email"), ("Indirizzo email", "Scrivi qui la tua email")):
    s, fine = su_un_sito({"a": {"titolo": "Verdolini", "voci": [*MENU, campo(nome), puls("Avanti")]}}, "a", "mandare una cartolina", ai=[scegli(nome)])
    ver(s.visti and s.visti[0]["testo"] == giusta, f"«{nome}» → {giusta}", [x["testo"] for x in s.visti])
CON = [puls(f"Continua con {x}") for x in ("Google", "Apple", "Verdolini", "GitHub")]
for ai in ([], [scegli("Continua con Google")]):
    s, fine = su_un_sito({"p": {"titolo": "Verdolini siti", "voci": [*MENU, puls("Inizia ora")], "va": {"Inizia ora": "a"}},
                     "a": {"titolo": "Crea un sito", "capo": "Crea un account", "voci": [link("Verdolini"), link("Termini di servizio"), *CON, campo("Indirizzo e-mail"), puls("Continua", s="spento"), link("Accedi")]}}, "p", "creare un sito", ai=[scegli("Inizia ora"), *ai])
    con = next((x for x in s.visti if x.get("numeri")), {})
    ver(con.get("testo") == "Scegli come entrare" and con.get("numeri") == [3, 4, 5, 6, 7] and not con.get("fallo") and all("Scegli come entrare" in x[-1]["content"] for x in s.chieste[1:]), "«Crea un account», con Google, Apple e l'email: come iscriversi lo sceglie lui, e non si chiede nemmeno all'AI", (s.grandi(), len(s.chieste)))
s, fine = su_un_sito({"a": {"titolo": "Crea un sito", "capo": "Benvenuto", "voci": [link("Verdolini"), *CON, campo("Indirizzo e-mail"), puls("Avanti")]}}, "a", "creare un sito", ai=[scegli("Continua con Google")])
ver(s.visti and s.visti[0].get("numeri") == [2, 3, 4, 5, 6], "e se lo sceglie l'AI, si indicano tutti lo stesso", s.visti[:1])
s, fine = su_un_sito({"a": {"titolo": "Crea un sito", "capo": "Benvenuto", "voci": [link("Verdolini"), puls("Continua con Google"), campo("Indirizzo e-mail"), puls("Avanti")]}}, "a", "creare un sito", ai=[scegli("Continua con Google")])
ver(s.visti and s.visti[0].get("numeri") == [2, 3], "Google o l'email: anche con due strade sole sceglie lui", s.visti[:1])
s = Sito({"a": {"url": "https://www.verdolini.example/a", "titolo": "Crea un sito", "capo": "Crea un account", "voci": [link("Verdolini"), *CON, campo("Indirizzo e-mail"), puls("Continua"), link("Accedi")], "va": {"Continua": "b"}},
          "b": {"url": "https://www.verdolini.example/b", "titolo": "Che nome vuoi dare al sito?", "voci": [link("Verdolini"), campo("Nome del sito", a=""), puls("Crea il sito")], "va": {}}}, "a", ai=[scegli("Crea il sito")], utente={1: {"esito": "fatto", "quale": "Indirizzo e-mail"}})
fine = s.guida(G.Richiesta("guida", "creare un sito", se_aperta=True))
ver([x["testo"] for x in s.visti[:3]] == ["Scegli come entrare", "Scrivi qui la tua email", "Clicca «Continua»"], "ha scelto l'email: si va avanti con quella", [x["testo"] for x in s.visti])
for ricetta in ("Prenota senza ricetta", ""):
    dati = [cosa("campo di testo", x, "obbligatorio") for x in ("Codice Fiscale", "Ultime 5 cifre della tessera sanitaria", "Codice identificativo")]
    s, fine = su_un_sito({"a": {"titolo": "Prenotazioni", "voci": [*MENU, link("Prenota online")], "va": {"Prenota online": "b"}},
                          "b": {"titolo": "Portale prenotazioni - Prenota online", "voci": [*MENU, *([puls(ricetta)] if ricetta else []), *dati, puls("Conferma", s="spento"), link("Privacy")]},
                          "c": {"titolo": "Portale prenotazioni - Prenota online", "voci": [*MENU, *([puls(ricetta)] if ricetta else []), *[{**x, "s": "obbligatorio, gia' riempito"} for x in dati], puls("Conferma"), link("Privacy")], "va": {"Conferma": "d"}},
                          "d": {"titolo": "Scegli la visita", "voci": [*MENU, link("Cardiologia"), link("Oculistica")]}}, "a", "prenotare una visita", ai=[scegli("Prenota online"), scegli(ricetta or "Privacy")], utente={4: {"va": "c", "esito": "fatto"}})
    ver([x["nome"] for x in s.visti[:5]] == ["Prenota online", "Codice Fiscale", "Ultime 5 cifre della tessera sanitaria", "Codice identificativo", "Conferma"], "«Conferma» è ancora spento: prima i campi obbligatori, e «senza ricetta» non lo sceglie un'AI per lui", s.grandi())
VOLTURA = {"titolo": "Voltura luce e gas", "capo": "Richiedi la voltura online", "voci": [*MENU, link("Richiedi il servizio", sez="Hai bisogno di un subentro?"), link("Vai alla pagina", sez="Vuoi la voltura per un decesso?"), puls("Chiama")]}
s, fine = su_un_sito({"a": VOLTURA}, "a", "fare la voltura", ai=[scegli("Richiedi il servizio"), {"numero": 0}])
ver(not any(x["nome"] == "Richiedi il servizio" for x in s.visti) and len(s.chieste) == 2 and "subentro" in s.chieste[1][-1]["content"], "sotto «Hai bisogno di un subentro?» non c'è la voltura: l'AI ci ripensa", (s.visti, len(s.chieste), fine))
s, fine = su_un_sito({"a": VOLTURA}, "a", "fare la voltura per un decesso", ai=[scegli("Vai alla pagina")])
ver(s.visti and s.visti[0]["nome"] == "Vai alla pagina", "e sotto la domanda che parla della sua cosa sì", s.visti[:1])
s, fine = su_un_sito({"a": VOLTURA}, "a", "fare la voltura", ai=[scegli("Vai alla pagina"), scegli("Chiama")])
ver(s.visti and s.visti[0]["nome"] == "Chiama" and "decesso" in s.chieste[1][-1]["content"], "«Vuoi la voltura per un decesso?»: quel caso lui non l'ha detto, e l'AI ci ripensa", (s.visti[:1], len(s.chieste)))
PASSAPORTO = {"titolo": "Passaporto", "voci": [*MENU, link("Passaporto per minorenni"), link("Smarrimento o furto"), link("Prenota l'appuntamento")]}
for che, voce, passa in (("rinnovare il passaporto", "Passaporto per minorenni", False), ("fare il passaporto a mio figlio", "Passaporto per minorenni", True), ("rinnovare il passaporto", "Smarrimento o furto", False),
                         ("rifare il passaporto, me l'hanno rubato", "Smarrimento o furto", True)):
    s, fine = su_un_sito({"a": PASSAPORTO}, "a", che, ai=[scegli(voce), scegli("Prenota l'appuntamento")])
    ver(s.visti and s.visti[0]["nome"] == (voce if passa else "Prenota l'appuntamento"), f"«{che}» e l'AI sceglie «{voce}»: {'e\' il suo caso' if passa else 'non l\'ha detto'}", s.visti[:1])


# ------------------------------------------------------------------ i siti ripassati a cose fatte (booking.com, wetransfer.com, aci.it, passaportonline.poliziadistato.it, tim.it, infojobs.it, 27/12/2026)
CUORI = [puls(f"Salva Hotel {x} in una lista", icona=True) for x in ("Verdolini", "Miramare", "Aurora", "Belvedere")]
s, fine = su_un_sito({"a": {"titolo": "Verdolini hotel", "voci": [*MENU, puls("EUR"), *CUORI], "va": {"EUR": "b"}},
                      "b": {"titolo": "Verdolini hotel", "davanti": "Seleziona la valuta", "stessa": True, "voci": [*MENU, puls("EUR"), *CUORI, *[puls(x, d=True) for x in ("Euro EUR", "Sterlina inglese GBP", "Dollaro statunitense USD")]], "va": {"*": "c"}},
                      "c": {"titolo": "Verdolini hotel", "voci": [*MENU, puls("GBP"), *CUORI]}}, "a", "cambiare la valuta")
ver(not any("Salva" in str(x.get("nome")) for x in s.visti), "scelta la valuta, «Salva Hotel Verdolini in una lista» non la salva: è il cuore di ogni albergo", s.grandi())
for nome, salva in (("Salva", True), ("Salva le preferenze", True), ("Applica", True), ("Salva Hotel Verdolini in una lista", False), ("Salva nei preferiti", False), ("Salva per dopo", False), ("Save to wishlist", False), ("Save to my list", False), ("Aggiorna la lista", True)):
    ver(bool(G._SALVA_LA_SCELTA.match(G.piano(nome))) is salva, f"«{nome}» {'salva' if salva else 'non salva'} una scelta")
CI_SEI = {"titolo": "Invia file grandi", "capo": "Ci sei quasi", "voci": [*MENU, link("Termini di Servizio"), link("Informativa sulla privacy"), puls("Accetto")], "va": {"Accetto": "b"}}
s, fine = su_un_sito({"a": CI_SEI, "b": {"titolo": "Invia file grandi", "voci": [*MENU, puls("Aggiungi file")]}}, "a", "mandare un file grande", ai=[{"numero": 0}, {"numero": 0}, scegli("Aggiungi file")])
ver(s.visti and s.visti[0]["nome"] == "Accetto" and s.visti[0].get("tinta") == G.TUA and "Leggi" in s.visti[0]["perche"], "l'AI non trova la strada, e lì si va avanti solo con «Accetto»: glielo si fa vedere, e decide lui", (s.visti[:1], fine))
s, fine = su_un_sito({"a": {**CI_SEI, "cookie": True}}, "a", "mandare un file grande", ai=[{"numero": 0}] * 3)
ver(not s.visti, "…ma se quel riquadro parla di cookie no", s.visti)
ACI = {"titolo": "Verdolini Club", "voci": [*MENU, puls("Cerca nel Network Verdolini"), link("Chi siamo"), link("Mobilità")], "va": {"Cerca nel Network Verdolini": "b"}}
s, fine = su_un_sito({"a": ACI, "b": {"titolo": "Verdolini Club", "stessa": True, "voci": [*MENU, campo("Cerca nel sito", ty="search"), puls("Cerca")]}, "c": {"titolo": "Risultati", "voci": [*MENU, link("Bollo auto: calcolo")]}}, "a", "calcolare il bollo auto", ai=[{"numero": 0}] * 9, utente={2: {"va": "c", "esito": "fatto"}})
ver([x["nome"] for x in s.visti[:3]] == ["Cerca nel Network Verdolini", "Cerca nel sito", "Bollo auto: calcolo"] and s.visti[1].get("valore") == "bollo auto" and s.visti[1].get("invio"), "nessuno trova la strada, e il sito ha la sua ricerca: ci si prova con «bollo auto»", (s.grandi(), fine))
for che, voci_ in (("creare un evento", [campo("Cerca eventi", ty="search")]), ("vedere un evento", [campo("Cerca eventi", ty="search")]), ("vendere la mia macchina", [campo("Cerca nel sito", ty="search")]), ("vedere le mie fatture", [campo("Cerca nel sito", ty="search")])):
    s, fine = su_un_sito({"a": {"titolo": "Verdolini", "voci": [*MENU, *voci_, link("Musica")]}}, "a", che, ai=[{"numero": 0}] * 9)
    ver(not any(x.get("fai") == "scrivi" for x in s.visti), f"«{che}»: lì si cercano le cose degli altri, e non si scrive niente", s.grandi())
TARDA = {"titolo": "Passaporto Verdolini", "voci": [link("Contatti"), link("Privacy")], "tardi": [puls("Prenota il passaporto")], "va": {"Prenota il passaporto": "b"}}
s, fine = su_un_sito({"a": TARDA, "b": {"titolo": "Prenota", "voci": [link("Contatti"), puls("Scegli la data")]}}, "a", "rinnovare il passaporto", ai=[{"numero": 0}, {"numero": 0}, scegli("Prenota il passaporto"), scegli("Scegli la data")])
ver(s.visti and s.visti[0]["nome"] == "Prenota il passaporto", "la pagina finisce di arrivare mentre l'AI ci pensa: prima di arrendersi si guarda ancora", (s.grandi(), fine))
RICARICA = [*MENU, campo("Numero"), cosa("scelta", "10€", "non scelta"), cosa("scelta", "25€", "scelta"), cosa("scelta", "Carta di Credito", "scelta"), cosa("scelta", "Paypal", "non scelta"), link("Condizioni generali"), link("RICARICA ADESSO 25€"), link("Fisso")]
s, fine = su_un_sito({"a": {"titolo": "Ricarica online il tuo credito", "capo": "Ricarica il tuo numero", "voci": RICARICA, "url": "https://www.verdolini.example/ricarica"}}, "a", "fare una ricarica", ai=[scegli("RICARICA ADESSO 25€")] * 3)
ver([x["nome"] for x in s.visti[:2]] == ["Numero", "RICARICA ADESSO 25€"] and not s.visti[1].get("fallo") and s.visti[1].get("tinta") == G.TUA, "prima il numero da ricaricare, e poi «RICARICA ADESSO 25€», che paga: lo preme lui, e «Fallo tu» non c'è", (s.visti[:2], fine))
IN_FONDO = [link("Fisso"), link("Mobile"), link("Energia"), link("Verifica Copertura"), link("Trova Negozio")]
s, fine = su_un_sito({"a": {"titolo": "Ricarica online il tuo credito", "capo": "Ricarica il tuo numero", "voci": [*[{**x, "sopra": "Numero da ricaricare", "es": True} if x["n"] == "Numero" else x for x in RICARICA], *IN_FONDO], "url": "https://www.verdolini.example/ricarica"}}, "a", "fare una ricarica", ai=[scegli("RICARICA ADESSO 25€")] * 3)
ver([x["nome"] for x in s.visti[:2]] == ["Numero", "RICARICA ADESSO 25€"] and not s.visti[0].get("invio"), "«Verifica Copertura», in fondo alla pagina, non è il pulsante di «Numero da ricaricare»; e Invio lì non si preme", (s.visti[:2], fine))
s, fine = su_un_sito({"a": {"titolo": "Ricarica", "voci": [*MENU, campo("Numero"), campo("Codice sconto"), campo("Note"), puls("Paga 25 €")]}}, "a", "pagare la ricarica", ai=[scegli("Paga 25 €")] * 3)
ver([x["nome"] for x in s.visti[:2]] == ["Numero", "Paga 25 €"], "lo sconto e le note non sono obbligatori: non si chiedono", s.grandi())
s, fine = su_un_sito({"a": {"titolo": "Verdolini - Grazie", "capo": "Verdolini", "voci": []}}, "a", "caricare il curriculum")
ver(fine.ai and not fine.testo, "una pagina che si legge e non ha niente da premere («Abbiamo chiuso») non è vuota: ne parla Jack", fine)
NOTIZIE = [{**link("Leggi tutto"), "g": "Servizi del Documento Unico: ripristinata la continuità operativa"}, {**link("Leggi tutto"), "g": "Aggiornamento sui servizi telematici del Documento Unico"}]
PATENTI = {"titolo": "Il portale di chi guida - Home", "titoli": ["Patente di guida", "News per i conducenti"], "voci": [*MENU, link("Saldo punti patente"), *NOTIZIE], "va": {"Saldo punti patente": "b"}}
s, fine = su_un_sito({"a": PATENTI, "b": {"titolo": "Saldo punti patente", "voci": MENU}}, "a", "vedere i punti della patente")
ver(s.grandi() == ["Clicca «Saldo punti patente»"] and fine.bene, "la pagina parla di patente, ma i «Leggi tutto» delle notizie non sono patenti fra cui scegliere: c'è «Saldo punti patente»", (s.grandi(), fine))
EVENTI = {"titolo": "Organizza i tuoi eventi", "voci": [*MENU, puls("Tipi di evento", "chiuso"), puls("Inizia")], "chiuse": {"Tipi di evento": ["Eventi online", "Eventi musicali"]}, "va": {"Inizia": "b"}}
s, fine = su_un_sito({"a": EVENTI, "b": {"titolo": "Il tuo evento", "voci": [*MENU, campo("Titolo dell'evento")]}}, "a", "creare un evento", ai=[scegli("Inizia"), scegli("Titolo dell'evento")])
ver(s.grandi()[:1] == ["Clicca «Inizia»"], "nel menu chiuso c'è «Eventi online», che un evento non lo crea: non si apre", s.grandi())
s, fine = su_un_sito({"a": {**EVENTI, "chiuse": {"Tipi di evento": ["Crea un evento", "Eventi musicali"]}}, "b": {"titolo": "Il tuo evento", "voci": MENU}}, "a", "creare un evento", ai=[scegli("Inizia")] * 9)
ver(s.grandi()[:1] == ["Apri «Tipi di evento»"], "…ma se dentro c'è «Crea un evento» sì", s.grandi())

# ------------------------------------------------------------------ altri 48 siti veri (27/12/2026, sera)
for pagina, scritto in (({"titolo": "VERDOLINI - Security block", "voci": []}, "Security block"), ({"titolo": "Error", "testo": "Siamo spiacenti.\nQuesta pagina è stata temporaneamente bloccata a causa di un problema di sicurezza.", "voci": []}, "bloccata"),
                        ({"titolo": "Verdolini", "capo": "Il sito è temporaneamente non disponibile", "voci": []}, "non disponibile")):
    s, fine = su_un_sito({"a": pagina}, "a", "pagare la mensa", ai=[{"numero": 0}] * 4)
    ver("non ci fa entrare" in fine.testo and scritto in fine.testo and not s.chieste, f"una pagina che non lascia entrare («{scritto}») si riconosce, e si dice che cosa c'è scritto", fine)
s, fine = su_un_sito({"a": {"titolo": "Carta bloccata", "voci": [*MENU, puls("Sblocca carta")], "va": {"Sblocca carta": "b"}}, "b": {"titolo": "Fatto", "voci": MENU}}, "a", "sbloccare la carta")
ver(s.grandi()[:1] == ["Clicca «Sblocca carta»"], "…e «Carta bloccata» è un'altra cosa", (s.grandi(), fine))

GIRA = {"a": {"titolo": "Passa a Verdolini", "voci": [*MENU, puls("Altri Operatori"), puls("Iliad e Fastweb"), link("Trova negozio")], "va": {"Altri Operatori": "b", "Iliad e Fastweb": "c"}},
        "b": {"titolo": "Passa a Verdolini", "stessa": True, "url": "https://www.verdolini.example/a", "davanti": "Per clienti provenienti da", "voci": [puls("Chiudi", d=True)], "va": {"Chiudi": "torna"}},
        "c": {"titolo": "Scegli l'offerta", "voci": [*MENU, puls("Attiva 10 giga")]}}
GIRA["torna"] = {**GIRA["a"], "stessa": True, "url": "https://www.verdolini.example/a"}
s, fine = su_un_sito(GIRA, "a", "passare a Verdolini col mio numero", ai=[scegli("Altri Operatori"), scegli("Chiudi"), scegli("Altri Operatori"), scegli("Iliad e Fastweb"), scegli("Attiva 10 giga")])
ver([x["nome"] for x in s.visti[:3]] == ["Altri Operatori", "Chiudi", "Iliad e Fastweb"], "un riquadro aperto e richiuso non porta da nessuna parte: non si riapre", (s.grandi(), fine))
PAESI = {"a": {"titolo": "Verdolini", "voci": [*MENU, puls("Italy | IT"), puls("Toggle mobile menu"), link("I volantini")], "va": {"Italy | IT": "b", "I volantini": "c"}},
         "b": {"titolo": "Verdolini", "stessa": True, "url": "https://www.verdolini.example/a", "voci": [*MENU, puls("Italy | IT"), puls("Toggle mobile menu"), link("I volantini"), *[link(x) for x in ("Slovenija", "Hrvatska", "Malta", "España")]], "va": {"Toggle mobile menu": "torna"}},
         "c": {"titolo": "I volantini", "voci": MENU}}
PAESI["torna"] = {**PAESI["a"], "stessa": True, "url": "https://www.verdolini.example/a"}
s, fine = su_un_sito(PAESI, "a", "sfogliare le promozioni della settimana", ai=[scegli("Italy | IT"), scegli("Toggle mobile menu"), scegli("Italy | IT"), scegli("I volantini"), scegli("I volantini")])
ver([x["nome"] for x in s.visti].count("Italy | IT") == 1 and "I volantini" in [x["nome"] for x in s.visti], "nemmeno il menu dei paesi", (s.grandi(), fine))

AIUTO = {"titolo": "Assistenza | Verdolini", "voci": [*MENU, link("Assistenza", dove="in alto"), link("Guasto alla linea")], "va": {"Assistenza": "b", "Guasto alla linea": "c"}}
s, fine = su_un_sito({"a": {"titolo": "Verdolini", "voci": MENU, "va": {"Assistenza": "b"}}, "b": AIUTO, "c": {"titolo": "Guasto alla linea", "voci": [*MENU, puls("Apri una richiesta")]}}, "a", "avere un tecnico a casa",
                     ai=[scegli("Assistenza"), scegli("Assistenza"), scegli("Guasto alla linea"), scegli("Apri una richiesta")])
ver([x["nome"] for x in s.visti[:2]] == ["Assistenza", "Guasto alla linea"], "nella pagina «Assistenza» non si ripreme «Assistenza»", (s.grandi(), fine))

MODULO = [campo("Inserisci il testo da cercare", ty="search"), *[cosa("menu a tendina", x) for x in ("Seleziona la categoria", "Seleziona l'area geografica", "Seleziona lo stato", "Seleziona il settore")], campo("Inserisci l'ente da cercare"), puls("Cerca i bandi", l="Cerca")]
BANDI = {"a": {"titolo": "Verdolini Lavoro", "voci": [*MENU, *MODULO], "va": {"Inserisci il testo da cercare": "a2"}}, "a2": {"titolo": "Verdolini Lavoro", "capo": "Cerca nella banca dati", "stessa": True, "url": "https://www.verdolini.example/a", "voci": [*MENU, *MODULO], "va": {"Cerca i bandi": "b"}}, "b": {"titolo": "Bandi e avvisi - Verdolini Lavoro", "capo": "Risultati di ricerca", "voci": [*MENU, *MODULO, link("Istruttore amministrativo"), link("Agente di polizia locale")]}}
s, fine = su_un_sito(BANDI, "a", "cercare un concorso pubblico", ai=[scegli("Cerca i bandi"), scegli("Cerca i bandi"), scegli("Istruttore amministrativo")])
ver(fine.bene and [x["nome"] for x in s.visti] == ["Inserisci il testo da cercare", "Cerca i bandi"] and "Istruttore amministrativo" not in [x["nome"] for x in s.visti], "scritto, premuto «Cerca», ed ecco i risultati: quale aprire lo sceglie lui", (s.grandi(), fine))

GUASTO = {"a": {"titolo": "Verdolini Luce", "capo": "Verifica interruzioni", "voci": [*MENU, puls("Segnala guasto"), link("Lavori programmati")], "va": {"Segnala guasto": "b"}},
          "b": {"titolo": "Verdolini Luce", "capo": "Come segnalare un guasto tramite App", "stessa": True, "url": "https://www.verdolini.example/a", "voci": [*MENU, puls("Segnala guasto"), link("Lavori programmati"), link("Scarica da App Store"), link("Fascicolo del cliente")]}}
s, fine = su_un_sito(GUASTO, "a", "segnalare un guasto della corrente", ai=[scegli("Segnala guasto"), scegli("Fascicolo del cliente"), scegli("Lavori programmati")])
ver(s.grandi() == ["Clicca «Segnala guasto»"] and fine.bene and "Come segnalare un guasto" in fine.testo, "la pagina adesso spiega come si fa: da lì si legge", (s.grandi(), fine))
IDENTITA = {"a": {"titolo": "Verdolini", "voci": [*MENU, link("Come attivare SPID")], "va": {"Come attivare SPID": "b"}}, "b": {"titolo": "Come attivare SPID", "voci": [*MENU, link("Attiva SPID"), link("Le PA per attivare SPID")], "va": {"Attiva SPID": "c"}},
            "c": {"titolo": "Scegli il gestore", "voci": [*MENU, link("Poste")]}}
s, fine = su_un_sito(IDENTITA, "a", "attivare SPID", ai=[scegli("Attiva SPID"), scegli("Poste")])
ver([x["nome"] for x in s.visti[:2]] == ["Come attivare SPID", "Attiva SPID"], "…ma se lì c'è il pulsante che lo fa, si va avanti", (s.grandi(), fine))
s, fine = su_un_sito({**IDENTITA, "b": {**IDENTITA["b"], "voci": [*MENU, link("Le PA per attivare SPID")]}}, "a", "attivare SPID", ai=[scegli("Le PA per attivare SPID")] * 3)
ver(s.grandi() == ["Clicca «Come attivare SPID»"] and fine.bene, "e se non c'è, la guida finisce davanti alla spiegazione", (s.grandi(), fine))

for che, voci_, no in (("scaricare il cedolino", [link("Scarica da App Store"), link("App Privacy"), link("Consultazione pagamenti")], ("Scarica da App Store", "App Privacy")), ("scaricare i driver della stampante", [link("Ottieni suggerimenti"), link("Assistenza stampanti")], ("Ottieni suggerimenti",)),
                       ("scaricare i driver della stampante", [link("Scarica ora"), link("Assistenza stampanti")], ("Scarica ora",))):
    s, fine = su_un_sito({"a": {"titolo": "Supporto ufficiale Verdolini", "voci": [*MENU, *voci_]}}, "a", che, ai=[scegli(voci_[-1]["n"])] * 2)
    ver(s.visti and s.visti[0]["nome"] == voci_[-1]["n"] and s.chieste, f"«{che}»: «{no[0]}» non è quello, e il codice non lo sceglie da solo", (s.grandi(), fine))
for che, titolo, voce in (("scaricare i driver della stampante", "Driver per la tua stampante", "Scarica ora"), ("scaricare Verdolini", "Verdolini per Windows", "Download")):
    s, fine = su_un_sito({"a": {"titolo": titolo, "voci": [*MENU, puls(voce)], "va": {voce: "b"}}, "b": {"titolo": "Grazie", "voci": MENU}}, "a", che)
    ver(s.visti and s.visti[0]["nome"] == voce, f"…e «{voce}» in «{titolo}» sì, senza chiedere a nessuno", (s.grandi(), fine))

STAMPE = {"titolo": "Verdolini Stampanti", "voci": [*MENU, puls("Casa", "chiuso"), link("Scarica il report"), link("Scarica l’app Verdolini Panel"), link("Supporto")], "chiuse": {"Casa": ["App e servizi", "Tutte le app e i software"]}, "va": {"Supporto": "b"}}
s, fine = su_un_sito({"a": STAMPE, "b": {"titolo": "Driver e manuali", "voci": [*MENU, link("Scarica il report"), link("Scarica driver")], "va": {"Scarica driver": "b"}}}, "a", "scaricare i driver della stampante", ai=[scegli("Supporto")] * 2)
ver([x["nome"] for x in s.visti[:2]] == ["Supporto", "Scarica driver"], "chi vuole i driver non trova indicato «Scarica il report», e nemmeno «Scarica l'app»", (s.grandi(), fine))
for che, voce in (("scaricare un certificato", "Scarica il PDF"), ("scaricare il manuale della lavatrice", "Scarica i manuali"), ("scaricare i driver della stampante", "Scarica driver e software")):
    s, fine = su_un_sito({"a": {"titolo": "Verdolini", "voci": [*MENU, link(voce)], "va": {voce: "b"}}, "b": {"titolo": "Grazie", "voci": MENU}}, "a", che)
    ver(s.visti and s.visti[0]["nome"] == voce, f"…ma «{che}» trova «{voce}» senza chiedere a nessuno", (s.grandi(), fine))

RIPARA = {"a": {"titolo": "Verdolini", "capo": "Come possiamo aiutarti?", "voci": [*MENU, link("Avvia una riparazione")], "va": {"Avvia una riparazione": "b", "Assistenza": "a"}},
          "b": {"titolo": "", "voci": MENU, "dopo": [puls("Schermo incrinato"), puls("Batteria")], "va": {"Assistenza": "a", "Schermo incrinato": "c"}}, "c": {"titolo": "Scegli il giorno", "voci": [*MENU, puls("Domani")]}}
s, fine = su_un_sito(RIPARA, "a", "prenotare una riparazione", ai=[scegli("Avvia una riparazione"), scegli("Assistenza"), scegli("Schermo incrinato"), scegli("Domani")])
ver([x["nome"] for x in s.visti[:2]] == ["Avvia una riparazione", "Schermo incrinato"], "nella pagina c'è solo il menu in cima, il resto sta arrivando: si aspetta, e non si torna indietro", (s.grandi(), fine))

RESO = {"a": {"titolo": "Verdolini Casa", "voci": [link("Home"), link("Diritto di recesso")], "va": {"Diritto di recesso": "b"}},
        "b": {"titolo": "Contatti", "voci": [link("Home"), campo("Nome", "obbligatorio"), campo("Numero d’ordine", "obbligatorio"), campo("Quale articolo vuoi restituire?", "obbligatorio"), puls("INVIA RICHIESTA"), link("Resi"), link("Pagamento")], "va": {"Resi": "c", "INVIA RICHIESTA": "d"}},
        "c": {"titolo": "Domande frequenti", "voci": MENU}, "d": {"titolo": "Grazie", "capo": "Richiesta inviata", "voci": MENU}}
s, fine = su_un_sito(RESO, "a", "restituire un prodotto", ai=[scegli("Diritto di recesso")])
ver([x["nome"] for x in s.visti[:4]] == ["Diritto di recesso", "Nome", "Numero d’ordine", "Quale articolo vuoi restituire?"] and "Resi" not in [x["nome"] for x in s.visti], "il modulo del reso è già aperto: si riempie quello, non si va su «Resi»", (s.grandi(), fine))

ENTRA = {"titolo": "Verdolini Pay - Login", "voci": [campo("Email", a="new-password", ty="email"), campo("Password", p=True, a="new-password", ty="password"), puls("Accedi"), link("Password dimenticata?")], "va": {"Accedi": "b"}, "url": "https://www.verdolini.example/login"}
s, fine = su_un_sito({"a": ENTRA, "b": {"titolo": "I tuoi movimenti", "voci": [*MENU, link("Esci")]}}, "a", "vedere i movimenti")
ver([x["nome"] for x in s.visti[:3]] == ["Email", "Password", "Accedi"] and "Scegli" not in str(s.visti[1].get("testo")), "una pagina per entrare che nel codice dice «password nuova»: prima l'email, poi la sua password", (s.grandi(), fine))
v = G.Vista({"titolo": "Reimposta la password - Accedi", "url": "https://www.verdolini.example/login/reset", "voci": {"1": campo("Nuova password", p=True, a="new-password")}})
ver(v.voci[0][1].get("a") == "new-password", "dove la password si cambia resta quella nuova", v.voci)

LUNGO = "Inserire il numero, il numero di serie o il nome del prodotto"
ver(LUNGO in str(G.elenco_per_ai(G.Vista({"titolo": "Supporto", "url": "https://www.verdolini.example/", "voci": {str(i): campo(LUNGO) if i == 9 else link(f"Voce numero {i}") for i in range(1, 71)}}))), "fra settanta cose da premere, un campo col nome lungo resta fra quelle che l'AI vede")

s, fine = su_un_sito({"a": {"titolo": "Verdolini Salute", "voci": [*MENU, link("Prenota una visita")]}, "b": {"titolo": "Prenota", "voci": [*MENU, puls("Nuova prenotazione")]}}, "a", "prenotare una visita", ai=[scegli("Nuova prenotazione")] * 3, utente={1: {"va": "b", "vuoto": True}})
ver([x["nome"] for x in s.visti[:2]] == ["Prenota una visita", "Nuova prenotazione"] and "Riprova" not in str(s.visti[1].get("perche")), "l'indirizzo è già quello nuovo: «Non è cambiato niente» sarebbe falso", (s.visti[:2], fine))
s, fine = su_un_sito({"a": {"titolo": "Verdolini Cinema", "voci": [*MENU, link("Film"), link("Negozio")], "va": {"Film": "b"}}, "b": {"titolo": "Film | Verdolini Cinema", "voci": [*MENU, link("Film"), link("Negozio"), link("La casa blu"), link("Il lago")]}}, "a", "vedere che film danno stasera", ai=[scegli("Film"), scegli("Negozio")])
ver([x["nome"] for x in s.visti] == ["Film"] and fine.bene, "«che film danno stasera»: la pagina «Film» è l'arrivo", (s.grandi(), fine))

print(f"\n{giuste} su {fatte}")
sys.exit(giuste != fatte)
