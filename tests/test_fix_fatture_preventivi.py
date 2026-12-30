"""Preventivi e fatture del Team (app/team_fatture.py), correzioni del 20/12/2026:
- il dipendente (livello «usa») non riporta in bozza, ne' segna rifiutato, un preventivo che il cliente ha accettato:
  prima lo riapriva e poi lo cambiava o lo eliminava, e la prova dell'accettazione spariva in due clic;
- Team fermo: i preventivi si leggono e si scaricano, non si cambiano (e la pagina li apre in sola lettura, cosi' il
  PDF si apre senza l'errore del salvataggio); gli incassi restano liberi;
- incasso «nan» rifiutato (poi la fattura non si apriva piu'); incasso tolto scritto nel registro;
- due clic insieme non fanno due fatture dallo stesso preventivo ne' due note di credito sulla stessa fattura;
- salvare senza aver cambiato niente non riscrive l'archivio (la pagina salva prima di ogni azione).
Niente rete e niente database: archivio in memoria."""
import json, os, pathlib, re, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", DATI_LOCALI_DIR=tempfile.mkdtemp(), SECRET_KEY="t",
                  RENDER_EXTERNAL_URL="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="", OPENROUTER_API_KEY="")
from datetime import timedelta

from app import config, push, team, team_fatture as F, team_schede as S, users
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"
push.manda = lambda *a, **k: 1  # nessuna notifica vera
F.partita_iva_nel_vies = lambda nazione, piva: None  # il registro europeo non si chiama

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


def errore(f, *a, **k):
    try:
        f(*a, **k)
    except ValueError as exc:
        return str(exc)
    return ""


for u in ("capo", "garzone"):
    users.registra(u, f"{u}@esempio.it", "password-123", confermata=True)
AZIENDA = {"ragione_sociale": "Rossi Impianti srl", "piva": "01234567897", "regime": "ordinario", "indirizzo": "Via Roma 1",
           "cap": "00100", "comune": "Roma", "provincia": "RM", "iban": "IT60X0542811101000000123456"}
t = team.crea("capo", "Rossi Impianti", "azienda", "caldaie", AZIENDA)
team._aggiungi_membro(t["id"], "garzone", "dipendente")
team.cambia_permesso("capo", "garzone", "fatture", "usa")  # il titolare gli apre i preventivi
cliente = S.aggiungi("capo", "clienti", "clienti", {"nome": "Officina Bianchi", "tipo": "Azienda", "piva": "12345678903",
                                                     "indirizzo": "Via Verdi 5, 20100 Milano (MI)", "sdi": "ABC1234"})
RIGHE = [{"descrizione": "Sostituzione caldaia", "quantita": 1, "prezzo": 1500, "iva": 22},
         {"descrizione": "Manodopera", "quantita": 3, "unita": "ore", "prezzo": 40, "iva": 22}]
documenti = lambda: F._leggi(t["id"])["documenti"]  # noqa: E731
registro = lambda: [x["cosa"] for x in F._leggi(t["id"])["registro"]]  # noqa: E731

# ------------------------------------------------------------------ il preventivo accettato dal cliente
p = F.crea("garzone", "preventivo", {"cliente_id": cliente["id"], "righe": RIGHE, "oggetto": "Caldaia nuova"})
token = F.link_cliente("garzone", p["id"]).rsplit("/", 1)[1]
versione = re.search(r"name=versione value=(\w+)", F.pagina_pubblica(token)).group(1)
F.accetta_pubblico(token, "Mario Bianchi", versione)
accettazione = F.leggi("capo", p["id"])["accettazione"]
ver(F.leggi("capo", p["id"])["stato"] == "accettato" and accettazione["nome"] == "Mario Bianchi", "il cliente ha accettato dal link")
for stato in ("bozza", "rifiutato", "mandato"):
    ver("lo riapre solo chi gestisce" in errore(F.cambia_stato, "garzone", p["id"], stato),
        f"il dipendente non lo porta da accettato a «{stato}»", errore(F.cambia_stato, "garzone", p["id"], stato))
ver(F.leggi("capo", p["id"])["stato"] == "accettato", "resta accettato")
F.cambia_stato("garzone", p["id"], "accettato")
ver(F.leggi("capo", p["id"])["accettazione"] == accettazione, "segnarlo di nuovo «accettato» non riscrive chi e quando l'aveva accettato",
    F.leggi("capo", p["id"])["accettazione"])
ver("già stato accettato" in errore(F.modifica, "garzone", p["id"], {"note": "prezzi ritoccati"}), "e quindi non lo cambia")
ver("solo chi gestisce" in errore(F.elimina, "garzone", p["id"]), "ne' lo elimina")
ver(any(d["id"] == p["id"] for d in documenti()), "il preventivo c'e' ancora, con la prova dell'accettazione")

# a mano dal dipendente (il cliente ha detto si' al telefono): poi nemmeno quello si riapre senza chi gestisce
p2 = F.crea("garzone", "preventivo", {"cliente_id": cliente["id"], "righe": RIGHE})
ver(F.cambia_stato("garzone", p2["id"], "mandato")["stato"] == "mandato" and F.cambia_stato("garzone", p2["id"], "rifiutato")["stato"] == "rifiutato"
    and F.cambia_stato("garzone", p2["id"], "bozza")["stato"] == "bozza", "gli altri passaggi il dipendente li fa come prima")
ver(F.cambia_stato("garzone", p2["id"], "accettato")["accettazione"]["nome"].startswith("segnato da"), "il dipendente segna «accettato» a mano")
ver("lo riapre solo chi gestisce" in errore(F.cambia_stato, "garzone", p2["id"], "bozza"), "ma poi non torna indietro da solo")
riaperto = F.cambia_stato("capo", p2["id"], "bozza")
ver(riaperto["stato"] == "bozza" and riaperto["puo_modificare"], "chi gestisce i preventivi lo riapre")
ver(any("ha accettato il preventivo" in x for x in registro()) and any("come bozza" in x for x in registro()),
    "nel registro restano l'accettazione del cliente e la riapertura")

# ------------------------------------------------------------------ incassi: «nan» e il registro
f = F.emetti("capo", F.da_preventivo("capo", p["id"])["id"])
for strano in ("nan", "NaN", "inf", "-inf", "1e999", "tanto", 1e12):
    ver("è un numero" in errore(F.segna_pagamento, "capo", f["id"], strano), f"incasso «{strano}»: rifiutato")
ver(not F.leggi("capo", f["id"])["pagamenti"], "nessun incasso strano e' rimasto nell'archivio")
f = F.segna_pagamento("capo", f["id"], "1.000,50".replace(".", ""))
ver(f["totali"]["pagato"] == 1000.5 and json.dumps(F.leggi("capo", f["id"]), allow_nan=False), "l'incasso giusto entra e la fattura si apre")
f = F.togli_pagamento("capo", f["id"], 0)
ver(not f["pagamenti"] and any("ha tolto l'incasso di 1.000,50 €" in x and f["numero_leggibile"] in x for x in registro()),
    "incasso tolto: nel registro c'e' chi l'ha tolto, quanto era e da quale fattura", registro()[-2:])
prima = len(registro())
F.togli_pagamento("capo", f["id"], 5)
ver(len(registro()) == prima, "un incasso che non c'e' non si toglie e non si scrive")

# ------------------------------------------------------------------ due clic insieme
p3 = F.crea("capo", "preventivo", {"cliente_id": cliente["id"], "righe": RIGHE, "cassa": {"tipo": "TC04"}})
vera_crea, altro_clic = F.crea, []


def crea_mentre_arriva_un_altro_clic(username, tipo, entrata):
    """Il secondo clic passa per intero tra il controllo e la creazione del primo: e' la gara vera, resa certa."""
    F.crea = vera_crea
    altro_clic.append(F.da_preventivo("capo", p3["id"]) if tipo == "fattura" else F.nota_di_credito("capo", f["id"]))
    return vera_crea(username, tipo, entrata)


quante_prima = len(documenti())
F.crea = crea_mentre_arriva_un_altro_clic
mia = F.da_preventivo("capo", p3["id"])
F.crea = vera_crea
dal_preventivo = [d for d in documenti() if d.get("da_preventivo") == p3["id"]]
ver(len(dal_preventivo) == 1 and len(documenti()) == quante_prima + 1, "due clic su «Fai la fattura»: una bozza sola",
    len(dal_preventivo))
ver(mia["id"] == altro_clic[0]["id"] == dal_preventivo[0]["id"] and mia["cassa"] == {"tipo": "TC04", "aliquota": 4.0}
    and mia["cliente"]["nome"] == "Officina Bianchi", "tutti e due i clic aprono la stessa bozza, completa")
ver(F.da_preventivo("capo", p3["id"])["id"] == mia["id"], "un terzo clic riapre sempre quella")

quante_prima, altro_clic[:] = len(documenti()), []
F.crea = crea_mentre_arriva_un_altro_clic
nota = F.nota_di_credito("capo", f["id"])
F.crea = vera_crea
note = [d for d in documenti() if d["tipo"] == "nota" and (d.get("rif_fattura") or {}).get("id") == f["id"]]
ver(len(note) == 1 and len(documenti()) == quante_prima + 1, "due clic su «Nota di credito»: una bozza sola", len(note))
ver(nota["id"] == altro_clic[0]["id"] == note[0]["id"] and nota["rif_fattura"]["numero"] == f["numero_leggibile"],
    "tutti e due i clic aprono la stessa nota, legata alla fattura")
ver(not any(d["tipo"] != "preventivo" and d["stato"] == "bozza" and not d.get("da_preventivo") and not d.get("rif_fattura")
            for d in documenti()), "nessuna bozza orfana rimasta in giro")

# ------------------------------------------------------------------ salvare senza cambiare niente non riscrive
scritture, vero_scrivi = [], F._scrivi
F._scrivi = lambda tid, dati: scritture.append(1) or vero_scrivi(tid, dati)
p4 = F.crea("capo", "preventivo", {"cliente_id": cliente["id"], "righe": RIGHE, "oggetto": "Impianto", "note": "Garanzia 2 anni"})


def come_la_pagina(d):
    """Quello che static/team-fatture.js manda quando salva (lo fa prima di ogni azione: PDF, link, emetti...)."""
    return {"cliente_id": cliente["id"], "oggetto": d["oggetto"], "data": d["data"], "valido_fino": d["valido_fino"],
            "note": d["note"], "righe": [dict(r) for r in d["righe"]], "ritenuta": None, "cassa": None}


F.modifica("capo", p4["id"], come_la_pagina(p4))
quante = len(scritture)
dopo = F.modifica("capo", p4["id"], come_la_pagina(F.leggi("capo", p4["id"])))
ver(len(scritture) == quante, "salvataggio senza cambi: l'archivio non si riscrive", len(scritture) - quante)
ver(dopo["oggetto"] == "Impianto" and dopo["totali"]["totale"] == p4["totali"]["totale"], "e il documento torna lo stesso alla pagina")
cambiato = F.modifica("capo", p4["id"], {**come_la_pagina(dopo), "note": "Garanzia 3 anni"})
ver(len(scritture) == quante + 1 and cambiato["note"] == "Garanzia 3 anni" and cambiato.get("modificato"), "un cambio vero si salva")
S.modifica("capo", "clienti", "clienti", cliente["id"], {"indirizzo": "Via Verdi 5", "cap": "20121", "comune": "Milano", "provincia": "MI"})
quante = len(scritture)
ricopiato = F.modifica("capo", p4["id"], come_la_pagina(cambiato))
ver(len(scritture) == quante + 1 and ricopiato["cliente"]["cap"] == "20121", "cliente corretto in Clienti: salvare lo ricopia nel documento",
    ricopiato["cliente"].get("cap"))
link = F.link_cliente("capo", p4["id"])
quante = len(scritture)
ver(F.link_cliente("capo", p4["id"]) == link and len(scritture) == quante, "chiedere di nuovo il link non riscrive l'archivio")
ver(F.leggi("capo", p4["id"])["stato"] == "mandato" and F.pagina_pubblica(link.rsplit("/", 1)[1]), "e il link funziona")
F._scrivi = vero_scrivi

# ------------------------------------------------------------------ Team fermo: si legge, non si cambia
scartata = F.crea("capo", "fattura", {"cliente_id": cliente["id"], "righe": RIGHE})
scartata = F.emetti("capo", scartata["id"])
team.cambia(t["id"], lambda x: x.update(prova_fino="2000-01-01T00:00:00+00:00"))
ver(not team.attivo(team.leggi(t["id"])), "la prova e' finita: il Team e' fermo")
ver("fermo" in errore(F.modifica, "capo", p4["id"], {"note": "riuso questo vecchio preventivo"}), "Team fermo: il preventivo non si cambia")
ver("fermo" in errore(F.modifica, "capo", p4["id"], come_la_pagina(F.leggi("capo", p4["id"]))), "nemmeno «salvandolo» uguale")
ver("fermo" in errore(F.cambia_stato, "capo", p4["id"], "accettato") and "fermo" in errore(F.cambia_stato, "capo", p2["id"], "mandato"),
    "Team fermo: lo stato non si cambia")
ver("fermo" in errore(F.link_cliente, "capo", p2["id"]), "Team fermo: niente link nuovi per il cliente")
letto = F.leggi("capo", p4["id"])
ver(letto["puo_modificare"] is False and F.leggi("capo", p2["id"])["puo_modificare"] is False,
    "Team fermo: la pagina apre i preventivi in sola lettura")
ver(F.pdf("capo", p4["id"])[1][:4] == b"%PDF" and F.elenco("capo")["documenti"], "Team fermo: si leggono e il PDF si scarica")
ver(F.pagina_pubblica(link.rsplit("/", 1)[1]), "Team fermo: il cliente vede ancora il preventivo che gli era stato mandato")
pagata = F.segna_pagamento("capo", f["id"], 100)
ver(pagata["totali"]["pagato"] == 100.0 and not F.togli_pagamento("capo", f["id"], 0)["pagamenti"], "Team fermo: gli incassi si segnano e si tolgono")
s = F.segna_scartata("capo", scartata["id"], "Codice destinatario sbagliato")
ver(s["puo_modificare"] is True, "Team fermo: una fattura scartata dallo SDI resta da correggere")
ver(F.modifica("capo", scartata["id"], {"oggetto": "Corretta"})["oggetto"] == "Corretta", "e la correzione si salva")
ver("fermo" in errore(F.rimanda, "capo", scartata["id"]), "per rimandarla serve il Team attivo (come prima)")
team.cambia(t["id"], lambda x: x.update(prova_fino=(F._adesso() + timedelta(days=30)).isoformat()))
ver(F.leggi("capo", p4["id"])["puo_modificare"] is True and F.modifica("capo", p4["id"], {"note": "di nuovo attivo"})["note"] == "di nuovo attivo",
    "Team ripartito: i preventivi si cambiano di nuovo")
ver(F.rimanda("capo", scartata["id"])["stato"] == "emessa", "e la fattura corretta si rimanda")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
