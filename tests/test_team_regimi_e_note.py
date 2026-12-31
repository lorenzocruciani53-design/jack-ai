"""Jack Team, cambio di regime e note di credito (correzioni del 30/12/2026), piu' le altre trovate rileggendo i conti:
1-3) un documento nato in forfettario non esce senza IVA dopo il passaggio a ordinario (e viceversa), la nota segue la fattura;
4) spese anticipate fuori da cassa e ritenuta; 5) codice fiscale pulito; 6) niente XML vietati nell'esportazione; 7) storno in due
note; 8) scadenza che segue la data; 9) clienti esteri; 10) RT01 o RT02; 11) Jack non dice «0 da incassare» a chi non puo' vedere;
12) pagina del preventivo e quantita' zero.
Niente rete, niente browser, archivio in memoria. I conti della pagina (JavaScript) si provano se c'e' node (o JACK_NODE)."""
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
RADICE = pathlib.Path(__file__).resolve().parents[1]
# Vuote, non tolte: tolte, il file .env le rimetterebbe e la prova scriverebbe nel database vero.
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", DATI_LOCALI_DIR=tempfile.mkdtemp(), SECRET_KEY="t",
                  RENDER_EXTERNAL_URL="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="", OPENROUTER_API_KEY="")
sys.path.insert(0, str(RADICE))
from datetime import date, timedelta  # noqa: E402
from xml.etree import ElementTree as ET  # noqa: E402
from app import config, push, team, team_accanto, team_fatture as F, team_jack, team_resoconto, team_schede as S, users  # noqa: E402
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702
assert not config.SUPABASE_URL, "la prova non deve mai usare il database vero"
push.manda = lambda *a, **k: 1
F.partita_iva_nel_vies = lambda nazione, piva: None
ok = True
def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)
def prova(nome, f):
    """Una voce alla volta: se una si rompe, le altre si provano lo stesso."""
    try:
        f()
    except Exception as exc:  # noqa: BLE001
        ver(False, nome, f"{type(exc).__name__}: {exc}")
def errore(f, *a, **k):
    try:
        f(*a, **k)
    except ValueError as exc:
        return str(exc)
    return ""
AZIENDA = {"ragione_sociale": "Verdolini Impianti", "piva": "01234567897", "regime": "ordinario", "indirizzo": "Via Prova 1",
           "cap": "00100", "comune": "Roma", "provincia": "RM", "iban": "IT60X0542811101000000123456"}
def ditta(chi, settore="caldaie", **azienda):
    users.registra(chi, f"{chi}@esempio.it", "password123", confermata=True)
    return team.crea(chi, "Ditta " + chi, "azienda", settore, {**AZIENDA, **azienda})
def cliente(chi, **v):
    return S.aggiungi(chi, "clienti", "clienti", {"nome": "Officina Prova", "indirizzo": "Via Verdi 5", "cap": "20100", "comune": "Milano",
                                                  "provincia": "MI", "piva": "12345678903", **v})["id"]
def riga(descrizione, prezzo, iva=22, **k):
    return {"descrizione": descrizione, "quantita": 1, "prezzo": prezzo, "iva": iva, **k}
def fattura(chi, cid, righe, **k):
    return F.crea(chi, "fattura", {"cliente_id": cid, "righe": righe, **k})
def file_di(chi, d):
    return ET.fromstring(F.xml(chi, d["id"])[1])
def regime(chi, r):
    team.cambia_azienda(chi, {"regime": r})
def da_archivio(chi, did, funzione):
    """Cambia un documento direttamente nell'archivio, com'era prima di queste correzioni."""
    dati = F._leggi(team.di(chi)["id"])
    funzione(next(d for d in dati["documenti"] if d["id"] == did))
    S._scrivi(team.di(chi)["id"], F.MODULO, F.ARCHIVIO, dati)
NATO = "Questo documento è nato in regime {}: controlla l'IVA delle righe"
# ------------------------------------------------------------------ 1) da forfettario a ordinario, e il contrario
def voce_1():
    ditta("uno", regime="forfettario")
    c = cliente("uno")
    p = F.crea("uno", "preventivo", {"cliente_id": c, "righe": [riga("Lavoro", 1000, 0), riga("Marca da bollo", 16, 0, natura="N1")]})
    F.cambia_stato("uno", p["id"], "accettato")
    regime("uno", "ordinario")
    f = F.da_preventivo("uno", p["id"])
    e = errore(F.emetti, "uno", f["id"])
    ver(NATO.format("forfettario") in e, "1: da forfettario a ordinario l'emissione si ferma con un avviso", e or "emessa senza IVA")
    ver(F.leggi("uno", f["id"]).get("regime_cambiato") == "ordinario", "1: la pagina lo sa prima di emettere")
    f = F.modifica("uno", f["id"], {"iva_di_adesso": True})
    ver([(r["iva"], r["natura"]) for r in f["righe"]] == [(22, ""), (0, "N1")], "1: con un tocco torna l'IVA del mestiere, le anticipazioni restano N1", f["righe"])
    f = F.emetti("uno", f["id"])
    ver(f["totali"]["iva"] == 220.0 and file_di("uno", f).findtext(".//RegimeFiscale") == "RF01", "1: poi si emette, con l'IVA", f["totali"])
    ditta("due")
    c = cliente("due")
    d = fattura("due", c, [riga("Lavoro", 1000)], data=(F._oggi() - timedelta(days=3)).isoformat())
    regime("due", "forfettario")
    ver(F.leggi("due", d["id"])["totali"]["totale"] == 1220.0, "1: la bozza non cambia importo di nascosto")
    ver(NATO.format("ordinario") in errore(F.emetti, "due", d["id"]), "1: anche da ordinario a forfettario ci si ferma")
    d = F.emetti("due", F.modifica("due", d["id"], {"iva_di_adesso": True})["id"])
    ver(d["totali"]["totale"] == 1002.0 and d["data"] == F._oggi().isoformat(), "1: tolta l'IVA, esce forfettaria con la data di oggi", (d["totali"], d["data"]))
    ditta("tre")
    c = cliente("tre")
    d = fattura("tre", c, [riga("Lavoro", 100)])
    da_archivio("tre", d["id"], lambda x: x.pop("regime", None))
    regime("tre", "forfettario")
    ver(not F.leggi("tre", d["id"]).get("regime_cambiato") and F.emetti("tre", d["id"])["numero"] == 1, "1: un documento vecchio senza regime salvato non si blocca")
# ------------------------------------------------------------------ 2) la nota segue il regime della fattura
def voce_2():
    ditta("nota2")
    c = cliente("nota2")
    f = F.emetti("nota2", fattura("nota2", c, [riga("Lavoro", 1000)])["id"])
    regime("nota2", "forfettario")
    n = F.emetti("nota2", F.nota_di_credito("nota2", f["id"])["id"])
    x = file_di("nota2", n)
    ver(n["totali"]["totale"] == 1220.0 and x.findtext(".//Imposta") == "220.00", "2: la nota rende anche l'IVA della fattura", n["totali"])
    ver(F.leggi("nota2", f["id"])["stato_attuale"] == "stornata", "2: la fattura è stornata del tutto", F.leggi("nota2", f["id"])["totali"])
    F.segna_scartata("nota2", n["id"])
    ver(F.rimanda("nota2", n["id"])["totali"]["totale"] == 1220.0, "2: scartata e rimandata resta uguale")
# ------------------------------------------------------------------ 3) preventivo accettato: il totale non si muove
def voce_3():
    ditta("tre3")
    p = F.crea("tre3", "preventivo", {"cliente_id": cliente("tre3"), "righe": [riga("Lavoro", 1000)]})
    link = F.link_cliente("tre3", p["id"])[3:]
    F.cambia_stato("tre3", p["id"], "accettato")
    regime("tre3", "forfettario")
    ver(F.leggi("tre3", p["id"])["totali"]["totale"] == 1220.0, "3: il preventivo accettato per 1.220 resta di 1.220")
    ver("franchigia" not in F.pagina_pubblica(link) and "1.220,00" in F.pagina_pubblica(link), "3: anche sulla pagina del cliente")
# ------------------------------------------------------------------ 4) spese anticipate (art. 15)
def voce_4():
    ditta("quattro")
    c = cliente("quattro")
    d = fattura("quattro", c, [riga("Onorario", 1000), riga("Contributo unificato", 98, 0, natura="N1")], cassa={"tipo": "TC01"}, ritenuta={"aliquota": 20})
    t = d["totali"]
    ver((t["contributo"], t["iva"], t["ritenuta"], t["totale"], t["da_pagare"]) == (40.0, 228.8, 200.0, 1368.8, 1168.8), "4: cassa e ritenuta solo sull'onorario", t)
    d = F.emetti("quattro", d["id"])
    x = file_di("quattro", d)
    ver(x.findtext(".//ImponibileCassa") == "1000.00", "4: nel file la base della cassa è l'onorario")
    ver([r.findtext("Ritenuta") for r in x.iter("DettaglioLinee")][:2] == ["SI", None], "4: nel file la ritenuta non è sulla spesa anticipata")
    da_archivio("quattro", d["id"], lambda y: y.pop("conti", None))
    ver(F.leggi("quattro", d["id"])["totali"]["totale"] == 1373.58, "4: una fattura già emessa col conto vecchio non cambia (il file è già allo SDI)")
    n = F.nota_di_credito("quattro", d["id"])
    F.emetti("quattro", n["id"])
    ver(F.leggi("quattro", d["id"])["stato_attuale"] == "stornata", "4: e la sua nota la storna tutta")
    tot = F.totali({"righe": [riga("Lavoro", 500, 0), riga("Spese", 100, 0, natura="N1")]}, "forfettario")
    ver([r["natura"] for r in tot["righe"]] == ["N2.2", "N1"], "4: in forfettario le anticipazioni restano N1")
# ------------------------------------------------------------------ 5) codice fiscale e partita IVA scritti alla buona
def voce_5():
    ditta("cinque")
    d = F.emetti("cinque", fattura("cinque", cliente("cinque", piva="", cf=" rssmra85t10a562s "), [riga("a", 10)])["id"])
    ver(file_di("cinque", d).findtext(".//CessionarioCommittente//CodiceFiscale") == "RSSMRA85T10A562S", "5: codice fiscale in maiuscolo nel file")
    e = errore(F.emetti, "cinque", fattura("cinque", cliente("cinque", cf="non lo so"), [riga("a", 10)])["id"])
    ver("codice fiscale del cliente giusto" in e, "5: un codice fiscale che non lo è si chiede, anche con la partita IVA", e)
    d = F.emetti("cinque", fattura("cinque", cliente("cinque", piva="IT 12345678903", provincia="mi"), [riga("a", 10)])["id"])
    x = file_di("cinque", d).find(".//CessionarioCommittente")
    ver((x.findtext(".//IdCodice"), x.findtext(".//Provincia")) == ("12345678903", "MI"), "5: partita IVA con «IT» e provincia minuscola vanno bene")
# ------------------------------------------------------------------ 6) esportazione
def voce_6():
    ditta("sei", "studi_medici")
    c = cliente("sei", piva="", cf="RSSMRA85T10A562S")
    F.emetti("sei", fattura("sei", c, [riga("Visita", 100, 0, natura="N4")])["id"])
    s = F.emetti("sei", fattura("sei", cliente("sei"), [riga("Perizia", 100)])["id"])
    F.emetti("sei", fattura("sei", cliente("sei"), [riga("Corso", 100)])["id"])
    F.segna_scartata("sei", s["id"])
    z = zipfile.ZipFile(io.BytesIO(team_resoconto.esporta("sei")[1]))
    nomi = z.namelist()
    ver(sum(n.startswith("Fattura elettronica/") for n in nomi) == 1, "6: nello ZIP c'è solo l'XML che si può mandare", nomi)
    ver(sum(n.startswith("Documenti/") for n in nomi) == 3, "6: i PDF ci sono tutti", nomi)
    ver("Tessera Sanitaria" in z.read("LEGGIMI.txt").decode(), "6: il LEGGIMI dice perché manca")
# ------------------------------------------------------------------ 7) forfettario: storno in due note
def voce_7():
    ditta("sette", regime="forfettario")
    c = cliente("sette")
    f = F.emetti("sette", fattura("sette", c, [riga("A", 500, 0), riga("B", 500, 0)])["id"])
    n1 = F.nota_di_credito("sette", f["id"])
    n1 = F.emetti("sette", F.modifica("sette", n1["id"], {"righe": [riga("A", 500, 0)]})["id"])
    ver(n1["totali"]["totale"] == 500.0 and n1["totali"]["bollo"] == 2.0, "7: la prima nota non rende il bollo del cliente", n1["totali"])
    n2 = F.nota_di_credito("sette", f["id"])
    n2 = F.modifica("sette", n2["id"], {"righe": [riga("B", 500, 0)]})
    e = errore(F.emetti, "sette", n2["id"])
    f = F.leggi("sette", f["id"])
    ver(not e and f["stato_attuale"] == "stornata" and f["totali"]["resta"] == 0, "7: la seconda chiude la fattura, bollo compreso", e, f["totali"])
    g = F.emetti("sette", fattura("sette", c, [riga("A", 500, 0), riga("B", 30, 0)])["id"])
    for r in (riga("A", 500, 0), riga("B", 30, 0)):
        F.emetti("sette", F.modifica("sette", F.nota_di_credito("sette", g["id"])["id"], {"righe": [r]})["id"])
    ver(F.leggi("sette", g["id"])["stato_attuale"] == "stornata", "7: anche se l'ultima nota è piccola")
    h = F.emetti("sette", fattura("sette", c, [riga("A", 500, 0)])["id"])
    n = F.emetti("sette", F.nota_di_credito("sette", h["id"])["id"])
    ver(n["totali"]["totale"] == 502.0, "7: la nota intera rende tutto, come prima", n["totali"])
# ------------------------------------------------------------------ 8) la scadenza segue la data
def voce_8():
    ditta("otto")
    oggi = F._oggi()
    vecchia = oggi - timedelta(days=50)
    d = fattura("otto", cliente("otto"), [riga("a", 10)], data=vecchia.isoformat(), scadenza=(vecchia + timedelta(days=30)).isoformat())
    d = F.emetti("otto", d["id"])
    ver(d["scadenza"] == (oggi + timedelta(days=30)).isoformat() and d["stato_attuale"] == "emessa", "8: bozza vecchia emessa oggi: restano 30 giorni per pagare", d["scadenza"])
    ver(not F.proposte(team.di("otto")), "8: niente sollecito appena emessa")
# ------------------------------------------------------------------ 9) clienti esteri
def voce_9():
    ditta("nove")
    tedesco = {"cap": "", "provincia": "", "comune": "Berlin", "indirizzo": "Musterstr. 1"}
    d = F.emetti("nove", fattura("nove", cliente("nove", paese="Germania", piva="DE123456789", **tedesco), [riga("a", 100, 0, natura="N3.2")])["id"])
    x = file_di("nove", d)
    y = x.find(".//CessionarioCommittente")
    ver((y.findtext(".//IdPaese"), y.findtext(".//IdCodice"), y.findtext(".//Nazione"), x.findtext(".//CodiceDestinatario")) == ("DE", "123456789", "DE", "XXXXXXX"), "9: azienda tedesca dalla scheda Clienti")
    d = F.emetti("nove", fattura("nove", cliente("nove", paese="de", piva="", **tedesco), [riga("a", 100)])["id"])
    ver(file_di("nove", d).findtext(".//CessionarioCommittente//IdCodice") == "99999999999", "9: un privato estero non ha bisogno di codici")
    e = errore(F.emetti, "nove", fattura("nove", cliente("nove", paese="Boh"), [riga("a", 1)])["id"])
    ver("Paese" in e, "9: un Paese che non si capisce si chiede", e)
    for v in ("", "Italia", "IT"):
        ver(F.cliente_da_scheda(team.di("nove"), cliente("nove", paese=v))["nazione"] == "IT", f"9: Paese «{v}» = Italia")
    ver("manca" in errore(F.emetti, "nove", fattura("nove", cliente("nove", piva=""), [riga("a", 1)])["id"]), "9: per l'Italia partita IVA o codice fiscale servono ancora")
# ------------------------------------------------------------------ 10) RT01 persone fisiche, RT02 societa'
    # San Marino: un codice solo per tutte le aziende, senza bollo; a un privato resta quello degli altri Paesi
    sm = {"indirizzo": "Via Finta 1", "cap": "47890", "comune": "San Marino"}
    d = F.emetti("nove", fattura("nove", cliente("nove", paese="San Marino", piva="SM12345", **sm), [riga("a", 100, 0, natura="N3.3")])["id"])
    x = file_di("nove", d)
    ver((x.findtext(".//CodiceDestinatario"), x.findtext(".//CessionarioCommittente//IdPaese"), x.findtext(".//DatiRiepilogo/Natura"), x.find(".//DatiBollo")) == ("2R4GTO8", "SM", "N3.3", None),
        "9: azienda di San Marino: il codice del loro ufficio tributario, N3.3, niente bollo", x.findtext(".//CodiceDestinatario"))
    d = F.emetti("nove", fattura("nove", cliente("nove", paese="San Marino", piva="", **sm), [riga("a", 10)])["id"])
    ver(file_di("nove", d).findtext(".//CodiceDestinatario") == "XXXXXXX", "9: un privato di San Marino come gli altri Paesi")


def voce_10():
    for chi, nome, cf, atteso in (("dieci", "Verdolini Impianti", "01234567897", "RT02"), ("dieci2", "Verdolini srl", "RSSMRA85T10A562S", "RT01"),
                                  ("dieci3", "Verdolini Impianti S.r.l.", "", "RT02"), ("dieci4", "Verdolini Impianti", "", "RT01"),
                                  ("dieci5", "Verdolini Beauty Spa", "", "RT01")):
        ditta(chi, ragione_sociale=nome, cf=cf)
        d = F.emetti(chi, fattura(chi, cliente(chi), [riga("a", 1000, 10)], ritenuta={"aliquota": 4, "causale": "W"})["id"])
        ver(file_di(chi, d).findtext(".//TipoRitenuta") == atteso, f"10: «{nome}», CF di {len(cf)} caratteri: {atteso}", d["ritenuta"])
# ------------------------------------------------------------------ 11) quello che un dipendente non puo' vedere non e' «zero»
def voce_11():
    t = ditta("undici")
    F.emetti("undici", fattura("undici", cliente("undici"), [riga("a", 100)])["id"])
    F.crea("undici", "preventivo", {"cliente_id": cliente("undici"), "righe": [riga("b", 50)]})
    users.registra("aiuto", "aiuto@esempio.it", "password123", confermata=True)
    team._aggiungi_membro(t["id"], "aiuto", "dipendente")
    team.cambia_permesso("undici", "aiuto", "fatture", "usa")
    r = team_jack.esegui("team_documenti", {"azione": "da_incassare"}, "aiuto")
    ver("totale_da_incassare" not in r and "gestisce" in r, "11: da incassare: dice che non si può vedere", r)
    r = team_jack.esegui("team_documenti", {"azione": "elenco", "tipo": "fattura"}, "aiuto")
    ver("gestisce" in r, "11: anche nell'elenco delle fatture", r)
    r = team_accanto._fatture("aiuto", set(), "chi ci deve pagare", F._oggi())
    ver("gestisce" in r and "122" not in r, "11: anche nella nota accanto alla domanda", r)
    ver('"totale_da_incassare": 122.0' in team_jack.esegui("team_documenti", {"azione": "da_incassare"}, "undici"), "11: il titolare vede la cifra")
# ------------------------------------------------------------------ 12) pagina del preventivo
def voce_12():
    ditta("dodici")
    p = F.crea("dodici", "preventivo", {"cliente_id": cliente("dodici"), "righe": [riga("Lavoro", 1000, sconto=10)], "cassa": {"tipo": "TC04"}})
    token = F.link_cliente("dodici", p["id"])[3:]
    h = F.pagina_pubblica(token)
    ver("sconto 10%" in h and "Inarcassa 4%" in h and "36,00" in h, "12: sconto e cassa si leggono")
    ver("Accetto il preventivo" in h, "12: mandato: si può accettare")
    F.cambia_stato("dodici", p["id"], "rifiutato")
    h = F.pagina_pubblica(token)
    ver("Accetto il preventivo" not in h and "non si può più accettare" in h, "12: rifiutato: niente pulsante")
# ------------------------------------------------------------------ 3, 4, 7, 12) i conti che fa la pagina, uguali a quelli del server
def pagina():
    node = os.environ.get("JACK_NODE") or shutil.which("node")
    if not node:
        print("--   conti della pagina: saltati, qui non c'è node")
        return
    js = (RADICE / "static" / "team-fatture.js").read_text(encoding="utf-8")
    pezzo = js[js.index("const numero ="):js.index("// </conti della pagina>")]
    casi = {
        "fattura ordinaria a Team forfettario": ({"tipo": "fattura", "regime": "ordinario", "righe": [riga("a", 1000)]}, "forfettario"),
        "spese anticipate": ({"tipo": "fattura", "regime": "ordinario", "righe": [riga("a", 1000), riga("b", 98, 0, natura="N1")], "cassa": {"tipo": "TC01", "aliquota": 4}, "ritenuta": {"aliquota": 20, "base": 100}}, "ordinario"),
        "spese anticipate, conto vecchio": ({"tipo": "fattura", "conti": 1, "regime": "ordinario", "righe": [riga("a", 1000), riga("b", 98, 0, natura="N1")], "cassa": {"tipo": "TC01", "aliquota": 4}, "ritenuta": {"aliquota": 20, "base": 100}}, "ordinario"),
        "quantità zero": ({"tipo": "preventivo", "regime": "ordinario", "righe": [{**riga("a", 1000), "quantita": 0}, riga("b", 10)]}, "ordinario"),
        "nota in parte": ({"tipo": "nota", "regime": "forfettario", "rif_fattura": {"id": "x", "resta": 1002, "bollo": 2}, "righe": [riga("a", 500, 0)]}, "forfettario"),
        "nota che chiude": ({"tipo": "nota", "regime": "forfettario", "rif_fattura": {"id": "x", "resta": 502, "bollo": 2}, "righe": [riga("a", 500, 0)]}, "forfettario"),
    }
    prog = ("const euro = (n) => n.toFixed(2);\nconst h = (t, o, ...k) => o.testo ?? k.join(': ');\n" + pezzo +
            "\nconst casi = " + json.dumps({k: [d, r] for k, (d, r) in casi.items()}) + ";\nconst uscita = {};\n"
            "for (const [nome, [d, reg]] of Object.entries(casi)) { const c = contiPagina(d, d.regime || reg, d.righe, d.cassa, d.ritenuta); uscita[nome] = [c.totale, c.ritenuta]; }\n"
            "console.log(JSON.stringify(uscita));")
    with tempfile.TemporaryDirectory() as cartella:
        f = pathlib.Path(cartella) / "conti.js"
        f.write_text(prog, encoding="utf-8")
        r = subprocess.run([node, str(f)], capture_output=True, text=True, encoding="utf-8", timeout=60, env={**os.environ, "ELECTRON_RUN_AS_NODE": "1"})
    ver(r.returncode == 0, "pagina: i conti girano", r.stderr[-600:])
    for nome, avuto in json.loads(r.stdout or "{}").items():
        t = F.totali(casi[nome][0], casi[nome][1])
        ver([t["totale"], t["ritenuta"]] == avuto, f"pagina: {nome}, come il server", avuto, t["totale"], t["ritenuta"])
for numero, f in (("1", voce_1), ("2", voce_2), ("3", voce_3), ("4", voce_4), ("5", voce_5), ("6", voce_6), ("7", voce_7), ("8", voce_8),
                  ("9", voce_9), ("10", voce_10), ("11", voce_11), ("12", voce_12), ("pagina", pagina)):
    prova(f"voce {numero}", f)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
