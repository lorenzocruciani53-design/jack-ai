"""Jack Team, le fondamenta (app/team.py, app/team_catalogo.py, app/rotte_team.py): catalogo, creazione,
ruoli e permessi, livello minimo, piano dal Team, Jack Code solo col modulo, dati dell'azienda, la vista per ruolo."""
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(),
                  SECRET_KEY="k", OPENROUTER_API_KEY="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="")
sys.path.insert(0, str(RADICE))
from datetime import datetime, timedelta, timezone

from app import piani, preferenze, team, team_catalogo, users
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

conti = {"ok": 0, "fail": 0}


def ver(c, m, extra=""):
    conti["ok" if c else "fail"] += 1
    print("OK  " if c else "FAIL", m, "" if c else extra)


def errore(f, *a):
    try:
        f(*a)
    except ValueError as exc:
        return str(exc)
    return ""


# --- catalogo
ver(team_catalogo.controlla() == [], "catalogo senza errori", team_catalogo.controlla())
ver(len(team_catalogo.MODULI) >= 40 and len(team_catalogo.SETTORI) >= 55, "almeno 40 moduli e 55 settori")
ver(team_catalogo.moduli_del_settore("ricambi")[:2] == ["fatture", "clienti"], "fatture e clienti sempre per primi")
ver("code" in team_catalogo.moduli_del_settore("informatica") and "code" not in team_catalogo.moduli_del_settore("ricambi"),
    "Jack Code solo nei settori dell'informatica")

# --- controlli dei dati
ver(team.partita_iva_valida("01114601006") and not team.partita_iva_valida("01114601007"), "partita IVA: cifra di controllo")
ver(team.codice_fiscale_valido("RSSMRA85T10A562S") and not team.codice_fiscale_valido("RSSMRA85T10A562A"), "codice fiscale")
ver(team.iban_valido("IT60 X054 2811 1010 0000 0123 456") and not team.iban_valido("IT60X0542811101000000123457"), "IBAN")

# --- persone
for u in ("tito", "dipe", "ammi", "socio1", "socio2", "fuori", "codista"):
    users.registra(u, f"{u}@esempio.it", "password123", confermata=True)
    # la prova automatica di Plus dei nuovi account e' gia' finita: si guarda solo cosa da' il Team
    preferenze.aggiorna_interni(u, lambda d: d.__setitem__("_prova", {"piano": "plus", "fino": "2020-01-01T00:00:00+00:00"}))

ver(piani.piano_di("tito") == "gratis", "prima del Team: Gratis")
ver("partita IVA" in errore(team.crea, "tito", "Rossi Ricambi", "azienda", "ricambi", {"piva": "123"}), "P.IVA sbagliata: niente Team")
ver("Settore" in errore(team.crea, "tito", "X", "azienda", "boh"), "settore sconosciuto")
t = team.crea("tito", "Rossi Ricambi", "azienda", "ricambi", {"piva": "01114601006", "iban": "IT60X0542811101000000123456"})
ver(team.di("tito")["id"] == t["id"] and team.ruolo(t, "tito") == "titolare", "il titolare crea il Team")
ver(team.attivo(t) and team.in_prova(t), "14 giorni di prova")
ver("Sei già" in errore(team.crea, "tito", "Altro", "soci", "bar"), "un Team alla volta")
ver(t["azienda"]["ragione_sociale"] == "Rossi Ricambi", "ragione sociale dal nome")
ver(t["moduli"][:2] == ["fatture", "clienti"] and "magazzino" in t["moduli"], "moduli del settore accesi")

team._aggiungi_membro(t["id"], "dipe", "dipendente")
team._aggiungi_membro(t["id"], "ammi", "amministratore")
t = team.di("tito")
ver(team.livello(t, "tito", "fatture") == "gestisce", "titolare: gestisce le fatture")
ver(team.livello(t, "dipe", "fatture") == "niente", "dipendente: le fatture no")
ver(team.livello(t, "dipe", "magazzino") == "usa", "dipendente: il magazzino lo usa")
ver(team.livello(t, "ammi", "fatture") == "gestisce", "amministratore: gestisce")
ver(team.livello(t, "dipe", "veicoli") == "niente", "modulo spento: niente per nessuno")
ver(team.livello_minimo(t, ["tito", "dipe"], "magazzino") == "usa", "insieme: vale il permesso più basso")
ver(not team.vede_riservati(t, ["tito", "dipe"], "listino") and team.vede_riservati(t, ["tito", "ammi"], "listino"),
    "campi riservati solo se tutti i presenti gestiscono")

# --- permessi su misura: solo il titolare
ver("Solo il titolare" in errore(team.cambia_permesso, "ammi", "dipe", "fatture", "usa"), "l'amministratore non cambia i permessi")
team.cambia_permesso("tito", "dipe", "fatture", "usa")
ver(team.livello(team.di("tito"), "dipe", "fatture") == "usa", "il titolare apre le fatture a un dipendente")
team.cambia_permesso("tito", "dipe", "fatture", "")
ver(team.livello(team.di("tito"), "dipe", "fatture") == "niente", "e lo riporta a quello di base")
team.cambia_ruolo("tito", "dipe", "amministratore")
ver(team.ruolo(team.di("tito"), "dipe") == "amministratore", "il titolare nomina un amministratore")
team.cambia_ruolo("tito", "dipe", "dipendente")

# --- moduli e impostazioni
ver("c'è sempre" in errore(team.cambia_moduli, "tito", [], ["fatture"]), "le fatture non si spengono")
ver("Solo chi gestisce" in errore(team.cambia_moduli, "dipe", ["veicoli"], []), "il dipendente non accende moduli")
team.cambia_moduli("ammi", ["veicoli"], ["vendite"])
t = team.di("tito")
ver("veicoli" in t["moduli"] and "vendite" not in t["moduli"], "accendi e spegni")
ver(any("acceso" in r["cosa"] for r in t["registro"]), "nel registro chi ha fatto cosa")
team.imposta("tito", {"voto": "tutti", "orario": {"dalle": 7, "alle": 17, "giorni": [0, 1, 2, 3, 4, 5]}})
ver(team.di("tito")["impostazioni"]["orario"]["alle"] == 17, "orario di lavoro")
ver("Orario" in errore(team.imposta, "tito", {"orario": {"dalle": 20, "alle": 8}}), "orario al contrario: no")
ver("partita IVA" in errore(team.cambia_azienda, "tito", {"piva": "11111111111"}), "dati dell'azienda controllati")
team.cambia_azienda("tito", {"cap": "00100", "comune": "Roma", "provincia": "rm"})
ver("titolare o un socio" in errore(team.cambia_azienda, "ammi", {"iban": "IT96X0306909606100000063125"}), "l'amministratore non cambia l'IBAN")
team.cambia_azienda("ammi", {"telefono": "06 123"})
ver(team.di("tito")["azienda"].get("telefono") == "06 123", "l'amministratore cambia gli altri dati")
ver(team.di("tito")["azienda"]["provincia"] == "RM" and team.di("tito")["azienda"]["piva"] == "01114601006",
    "i dati si aggiungono senza perdere i vecchi")

# --- logo
import io
from PIL import Image
buf = io.BytesIO()
Image.new("RGBA", (1600, 800), (200, 0, 0, 128)).save(buf, "PNG")
team.metti_logo("tito", buf.getvalue())
img = Image.open(io.BytesIO(team.logo(team.di("tito"))))
ver(img.format == "JPEG" and max(img.size) == 600, "logo in JPEG, lato lungo 600", img.size)
ver("Non riesco" in errore(team.metti_logo, "tito", b"non e' una foto"), "file che non è un'immagine")

# --- memoria del Team e profilo
team.ricorda("tito", "Il lunedì il magazzino apre alle 10")
ver("Il lunedì" in team.per_jack("dipe"), "la memoria del Team arriva al Jack di tutti")
ver("chi gestisce" in errore(team.ricorda, "dipe", "x"), "il dipendente non scrive nella memoria del Team")
team.cambia_profilo("dipe", "Banco e spedizioni")
ver(any(m["profilo"] == "Banco e spedizioni" for m in team.vista("tito")["membri"]), "di cosa mi occupo")

# --- vista per ruolo
v_t, v_d = team.vista("tito"), team.vista("dipe")
ver("azienda" in v_t and "abbonamento" in v_t and "registro" in v_t, "il titolare vede azienda, pagamento, registro")
ver("azienda" not in v_d and "registro" not in v_d and "abbonamento" not in v_d, "il dipendente no")
ver(not any(m["id"] == "fatture" for m in v_d["moduli"]), "il dipendente non vede il modulo fatture")
ver(not any("permessi" in m for m in v_d["membri"]), "i permessi degli altri li vede solo il titolare")
ver("riservati" in team.per_jack("dipe") and "Preventivi e fatture" not in team.per_jack("dipe"),
    "il Jack del dipendente non sa delle fatture")

# --- piano dal Team, Jack Code solo col modulo
ver(piani.piano_di("dipe") == "plus", "chi è in un Team attivo ha almeno Plus")
ver(not piani.ammette("dipe", "jack_code"), "ricambi: niente Jack Code dal Team")
team.crea("codista", "Studio Web", "soci", "informatica")
ver(piani.ammette("codista", "jack_code"), "informatica: Jack Code dal Team")
tid = team.di("tito")["id"]
team.cambia(tid, lambda x: x.__setitem__("prova_fino", (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()))
ver(not team.attivo(team.di("tito")) and piani.piano_di("dipe") == "gratis", "prova finita senza pagare: torna Gratis")
ver(team.per_jack("dipe") == "", "Team fermo: Jack non lo usa")
team.cambia(tid, lambda x: x.__setitem__("prova_fino", (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()))

# --- soci
s = team.crea("socio1", "Bar Centrale", "soci", "bar")
team._aggiungi_membro(s["id"], "socio2", "socio")
ver(team.livello(team.di("socio2"), "socio2", "fatture") == "gestisce", "tra soci tutti gestiscono tutto")
ver("Ruolo sconosciuto" in errore(team._aggiungi_membro, s["id"], "fuori", "dipendente"), "nei soci non ci sono dipendenti")
ver(team.di("fuori") is None and team.vista("fuori") is None, "chi è fuori non vede niente")

# --- «Altro»: moduli dalla descrizione, senza AI
p = team.proponi_moduli("Facciamo manutenzione di caldaie e impianti, con interventi a domicilio e rapportini")
ver(p[:2] == ["fatture", "clienti"] and "impianti" in p and "rapportini" in p, "dalla descrizione i moduli giusti", p)

# --- API
from fastapi.testclient import TestClient
from app import auth, main

c = TestClient(main.app)
c.cookies.set(auth.COOKIE_NAME, auth.create_session_token("tito"))
r = c.get("/api/team")
ver(r.status_code == 200 and r.json()["team"]["nome"] == "Rossi Ricambi", "GET /api/team")
r = c.get("/api/team/catalogo")
ver(r.status_code == 200 and len(r.json()["settori"]) > 5, "GET /api/team/catalogo")
r = c.post("/api/team", json={"azione": "impostazioni", "impostazioni": {"nome": "Rossi Ricambi srl"}})
ver(r.status_code == 200 and r.json()["team"]["nome"] == "Rossi Ricambi srl", "POST impostazioni")
r = c.post("/api/team", json={"azione": "moduli", "spegni": ["clienti"]})
ver(r.status_code == 400 and "sempre" in r.json()["error"], "errore chiaro")
ver(c.get("/api/team/logo").headers["content-type"] == "image/jpeg", "GET logo")
r = c.get("/team", follow_redirects=False)
ver(r.status_code == 200 and "team.js" in r.text, "la pagina /team")
ver(c.get("/api/whoami").json().get("team") is True, "l'account sa del Team (per il selettore)")
c2 = TestClient(main.app)
ver(c2.get("/api/team").status_code == 401 and c2.get("/team", follow_redirects=False).status_code in (302, 307),
    "senza accesso: niente")

# --- inviti per email (niente link), togliere persone, uscire (20/12)
from app import push
notifiche = []
push.manda = lambda u, ti, co, url="/", extra=None: notifiche.append((u, co)) or 1
for u in ("nuovo", "altro", "nonconf", "esterno"):
    users.registra(u, f"{u}@esempio.it", "password123", confermata=(u != "nonconf"))
ver("email valido" in errore(team.invita, "tito", "non-una-email", "dipendente"), "email sbagliata")
ver("con questo ruolo" in errore(team.invita, "dipe", "nuovo@esempio.it", "dipendente"), "il dipendente non invita")
ver("con questo ruolo" in errore(team.invita, "ammi", "nuovo@esempio.it", "amministratore"), "l'amministratore invita solo dipendenti")
ver("già nel Team" in errore(team.invita, "tito", "DIPE@esempio.it", "dipendente"), "chi c'è già non si invita")
inv = team.invita("ammi", " Nuovo@Esempio.it ", "dipendente")
ver(inv["email"] == "nuovo@esempio.it" and inv["manda_email"], "invito all'email (in minuscolo), da mandare")
ver(any(u == "nuovo" and "Rossi Ricambi" in co for u, co in notifiche), "chi ha già l'account riceve la notifica", notifiche)
ver(not team.invita("tito", "nuovo@esempio.it", "dipendente")["manda_email"], "reinvitato subito: niente seconda email")
ver([i["email"] for i in team.vista("tito")["inviti"]] == ["nuovo@esempio.it"], "chi gestisce vede l'invito in attesa (uno solo)")
ver("inviti" not in team.vista("dipe"), "il dipendente non vede gli inviti")
ver(team.inviti_per("altro") == [], "un altro account non vede l'invito")
team.invita("tito", "nonconf@esempio.it", "dipendente")
ver(team.inviti_per("nonconf") == [], "con l'email non confermata l'invito non si vede")
ver("non è per il tuo" in errore(team.rispondi_invito, "altro", t["id"], inv["id"], True), "un altro account non accetta")
mio = team.inviti_per("nuovo")
ver(len(mio) == 1 and mio[0]["nome_team"] == "Rossi Ricambi srl" and mio[0]["ruolo"] == "dipendente", "l'invitato vede l'invito", mio)
v = team.rispondi_invito("nuovo", t["id"], inv["id"], True)
ver(v and team.ruolo(team.di("nuovo"), "nuovo") == "dipendente", "accettato: è nel Team come dipendente")
ver(team.inviti_per("nuovo") == [] and "nuovo@esempio.it" not in [i["email"] for i in team.vista("tito")["inviti"]], "l'invito sparisce")
ver(any(u == "tito" and "entrato" in co for u, co in notifiche), "chi ha invitato (l'ultimo) lo sa", notifiche)
inv2 = team.invita("socio1", "altro@esempio.it", "socio")
ver(team.rispondi_invito("altro", s["id"], inv2["id"], False) is None and not team.di("altro"), "«No, grazie»: resta fuori")
inv3 = team.invita("socio1", "nuovo@esempio.it", "socio")
ver("già in un Team" in errore(team.rispondi_invito, "nuovo", s["id"], inv3["id"], True), "chi è già in un Team prima esce")
team.annulla_invito("socio1", inv3["id"])
ver(team.inviti_per("nuovo") == [], "invito annullato")
# posti: membri + inviti in attesa non superano la fascia
team.cambia(s["id"], lambda x: x.__setitem__("abbonamento", {"persone": 3}))
team.invita("socio1", "fuori@esempio.it", "socio")
ver("pieno" in errore(team.invita, "socio1", "codista@esempio.it", "socio"), "Team pieno: niente inviti oltre la fascia")
team.cambia(s["id"], lambda x: x.__setitem__("abbonamento", None))
# togliere e uscire
ver("non puoi togliere" in errore(team.togli_persona, "ammi", "tito").lower(), "l'amministratore non toglie il titolare")
ver("«Esci" in errore(team.togli_persona, "tito", "tito"), "per sé c'è «Esci»")
ver(next(m for m in team.vista("tito")["membri"] if m["id"] == "nuovo")["si_toglie"], "il titolare vede «Togli»")
team.togli_persona("ammi", "nuovo")
ver(team.di("nuovo") is None and preferenze.interni("nuovo").get("_team") is None, "tolto: non vede più il Team")
ver(any(u == "nuovo" and "Non fai più parte" in co for u, co in notifiche), "e lo sa")
ver("titolare non può uscire" in errore(team.esci, "tito"), "il titolare non esce")
team.esci("socio2")
ver(team.di("socio2") is None and "socio2" not in team.leggi(s["id"])["membri"], "un socio esce")
ver("senza soci" in errore(team.esci, "socio1"), "l'ultimo socio non lascia il Team vuoto")
r = c.post("/api/team", json={"azione": "invita", "email": "esterno@esempio.it", "ruolo": "dipendente"})
ver(r.status_code == 200 and r.json()["team"]["inviti"], "POST invita")
c3 = TestClient(main.app)
c3.cookies.set(auth.COOKIE_NAME, auth.create_session_token("esterno"))
r = c3.get("/api/team")
ver(r.json()["team"] is None and r.json()["inviti"][0]["nome_team"] == "Rossi Ricambi srl", "GET /api/team: gli inviti di chi è fuori")
i = r.json()["inviti"][0]
r = c3.post("/api/team", json={"azione": "rispondi_invito", "team": i["team"], "id": i["id"], "accetta": True})
ver(r.status_code == 200 and r.json()["team"]["nome"] == "Rossi Ricambi srl", "POST rispondi_invito: dentro")

# Il titolare elimina l'account con altre persone dentro: il Team non resta senza chi decide (20/12)
import asyncio  # noqa: E402
from app import team_pagamenti  # noqa: E402
for u in ("capo9", "ammi9", "dipe9"):
    users.registra(u, f"{u}@esempio.it", "UnaPasswordLunga9", confermata=True)
t9 = team.crea("capo9", "Bottega Nove", "azienda", "ricambi")
team._aggiungi_membro(t9["id"], "dipe9", "dipendente")
team._aggiungi_membro(t9["id"], "ammi9", "amministratore")
asyncio.run(team_pagamenti.account_eliminato("capo9"))
t9 = team.leggi(t9["id"])
ver("capo9" not in t9["membri"] and t9["membri"]["ammi9"]["ruolo"] == "titolare" and t9["pagante"] == "ammi9",
    "titolare uscito: l'amministratore diventa titolare e decide i pagamenti")
ver(t9["membri"]["dipe9"]["ruolo"] == "dipendente", "il dipendente resta dipendente")
print(f"\n{conti['ok']} ok, {conti['fail']} falliti")
sys.exit(0 if not conti["fail"] else 1)
