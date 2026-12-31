"""Conti di cui ci si puo' fidare (app/team_conti.py): buchi, doppioni, segni, IVA, stipendi, bilanci, chi vede cosa. Senza nessuna AI."""
import os
import pathlib
import sys
import tempfile
from datetime import date, timedelta

os.environ.update(DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(prefix="team_conti"), SECRET_KEY="prova", SUPABASE_URL="", SUPABASE_KEY="", R2_BUCKET="", JACK_PERSONALE="")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import config, preferenze, push, team, team_accanto as A, team_consigli as C, team_conti as K, team_jack as J, team_schede as TS, users, verita
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

assert not config.SUPABASE_URL
push.manda = lambda *a, **k: 1
conti = {"ok": 0, "fail": 0}


def ver(c, m, extra=""):
    conti["ok" if c else "fail"] += 1
    print("OK  " if c else "FAIL", m, "" if c else extra)


oggi = TS.oggi_in_italia()
quante = 0


def azienda(regime="ordinario", dipendente=True):
    global quante
    quante += 1
    u = f"capo{quante}"
    for x in (u, u + "d", u + "a"):
        users.registra(x, f"{x}@esempio.it", "UnaPasswordLunga5", confermata=True)
        preferenze.imposta(x, {"nome_preferito": x.title()})
    t = team.crea(u, "Prova", "azienda", "bar", {"comune": "Lodi", "regime": regime})
    if dipendente:
        team._aggiungi_membro(t["id"], u + "d", "dipendente")
    team.cambia_moduli(u, ["conti"])
    return u


def mov(u, k, desc, importo, verso, cat="", giorno=9):
    v = {"data": (C._mese(oggi, k) + timedelta(days=giorno)).isoformat(), "descrizione": desc, "importo": importo, "verso": verso, "categoria": cat}
    return TS.aggiungi(u, "conti", "movimenti", {k: x for k, x in v.items() if x not in (None, "")})


def normale(u, mesi=(1, 2, 3)):
    for k in mesi:
        for d, i, v, c in (("incassi", 9000, "Entrata", ""), ("affitto", 900, "Uscita", "affitto"), ("merce", 4000, "Uscita", "merce"), ("stipendio", 1500, "Uscita", "stipendi"), ("F24", 600, "Uscita", "tasse")):
            mov(u, k, d, i, v, c)


def tipi(u):
    return [c["tipo"] for c in K.pagina(u)["cose"]]


# --- conti in ordine
u = azienda()
ver(tipi(u) == ["vuoto"], "senza niente dice da dove si comincia", tipi(u))
normale(u)
ver(tipi(u) == [], "conti in ordine: niente da dire", tipi(u))
n = C.numeri(team.di(u), u, oggi)
ver(n["margine"] == 2000, "restano 2.000 al mese", n["margine"])
g = A.guarda("Come va l'attività?", u).testo
ver("non ha trovato buchi" in g and "NON è l'utile" in g and "IVA" in g, "l'IVA incassata non passa per guadagno", g)

# --- ogni errore si vede
x = TS.aggiungi(u, "conti", "movimenti", {"data": oggi.isoformat(), "descrizione": "bonifico", "importo": 700})
ver(tipi(u) == ["senza_verso"], "un movimento senza entrata o uscita", tipi(u))
g = A.guarda("Come va l'attività?", u).testo
ver("PROVVISORIO" in g and "senza scritto se sono entrate o uscite" in g, "Jack dice che il parere è provvisorio", g)
TS.modifica(u, "conti", "movimenti", x["id"], {"importo": -700})
v = TS.elenca(u, "conti", "movimenti", cerca="bonifico")["righe"][0]["valori"]
ver((v["importo"], v["verso"]) == (700, "Uscita") and tipi(u) == [], "col meno davanti è un'uscita", v)
mov(u, 1, "merce", 4000, "Uscita", "merce")
c = K.pagina(u)["cose"]
ver([z["tipo"] for z in c] == ["doppioni"] and c[0]["euro"] == 4000 and len(c[0]["righe"]) == 1, "lo stesso movimento scritto due volte", c)
u = azienda()
normale(u, (1, 2, 3, 4))
mov(u, 2, "merce", 40000, "Uscita", "merce", 12)
ver(tipi(u) == ["strani"], "una virgola persa", tipi(u))
u = azienda()
normale(u, (1, 3))
ver(tipi(u) == ["mesi_vuoti"] and K.pagina(u)["cose"][0]["mesi"] == [C._mese(oggi, 2).isoformat()], "un mese saltato", K.pagina(u)["cose"])
mov(u, 2, "incassi", 9000, "Entrata")
n = C.numeri(team.di(u), u, oggi)
ver(tipi(u) == ["senza_uscite"] and n["margine"] == 2000, "un mese senza spese non alza la media", (tipi(u), n["margine"]))
u = azienda()
for k in (1, 2):
    mov(u, k, "incassi", 9000, "Entrata")
    mov(u, k, "merce", 4000, "Uscita", "merce")
ver(set(tipi(u)) == {"senza_tasse", "senza_stipendi"}, "mancano tasse e stipendi", tipi(u))
g = A.guarda("Vorrei comprare un furgone da 20.000 euro in 48 rate al 6%", u).testo
ver("MENO di quanto sembra" in g and "PROVVISORIO" in g, "e il parere su un acquisto lo dice", g)

# --- spese fisse e persone
TS.aggiungi(u, "conti", "fissi", {"cosa": "affitto", "importo": 900, "ogni": "Mese"})
TS.aggiungi(u, "conti", "fissi", {"cosa": "assicurazione", "importo": 1200, "ogni": "Anno"})
TS.aggiungi(u, "conti", "fissi", {"cosa": "vecchio leasing", "importo": 500, "ogni": "Mese", "fino_al": (oggi - timedelta(days=40)).isoformat()})
TS.aggiungi(u, "conti", "personale", {"nome": "Marta", "costo_mese": 2400})
p = K.previste(team.di(u), oggi)
ver((p["fissi"], p["persone"], p["tutto"]) == (1000, 2400, 3400), "spese fisse al mese: quella all'anno divisa per 12, quella finita non conta", p)
ver(C.numeri(team.di(u), u, oggi)["margine"] == 5000, "le uscite scritte sono di più: valgono quelle", C.numeri(team.di(u), u, oggi)["margine"])
TS.aggiungi(u, "conti", "personale", {"nome": "Ugo", "lordo_anno": 24000})
n = C.numeri(team.di(u), u, oggi)
ver(n["previste"]["tutto"] == 5400 and n["margine"] == 3600 and n["prudente"], "se le uscite scritte non arrivano alle spese sicure vale il conto prudente", n["margine"])
ver("costo_persone" in tipi(u), "di Ugo manca il costo vero", tipi(u))

# --- bilanci
b = {"anno": 2025, "ricavi": 120000, "acquisti": 50000, "personale": 40000, "tasse": 8000, "utile": 22000}
x = TS.aggiungi(u, "conti", "bilanci", b)
ver("bilancio" not in tipi(u), "un bilancio che torna")
TS.modifica(u, "conti", "bilanci", x["id"], {"utile": 32000})
c = [z for z in K.pagina(u)["cose"] if z["tipo"] == "bilancio"]
ver(c and c[0]["euro"] == -10000 and c[0]["anno"] == 2025, "un bilancio che non torna, e di quanto", c)
ver("BILANCI SCRITTI" in A.guarda("Come va l'attività?", u).testo, "Jack legge i bilanci")

# --- importare
u = azienda()
csv = "Data;Descrizione;Importo\n05/11/2026;POS incassi;1.250,50\n06/11/2026;Fornitore caffe;-320,00\n06/11/2026;Fornitore caffe;-320,00\n".encode()
a = TS.anteprima_import(u, "conti", "movimenti", csv, "banca.csv")
r = TS.importa(u, "conti", "movimenti", csv, a["abbinamento"], "banca.csv")
v = [z["valori"] for z in TS.elenca(u, "conti", "movimenti")["righe"]]
ver(r["aggiunte"] == 3 and sorted((z["verso"], z["importo"]) for z in v) == [("Entrata", 1250.5), ("Uscita", 320), ("Uscita", 320)], "estratto conto col segno", (r, v))
r = TS.importa(u, "conti", "movimenti", csv, a["abbinamento"], "banca.csv")
ver(r["aggiunte"] == 0 and r["gia"] == 3, "lo stesso file due volte non raddoppia niente", r)
u = azienda()
csv = "Data contabile;Descrizione;Dare;Avere\n05/11/2026;Incasso;;800,00\n07/11/2026;Bolletta luce;212,40;\n".encode()
a = TS.anteprima_import(u, "conti", "movimenti", csv, "banca.csv")
r = TS.importa(u, "conti", "movimenti", csv, a["abbinamento"], "banca.csv")
v = [z["valori"] for z in TS.elenca(u, "conti", "movimenti")["righe"]]
ver(sorted((z["verso"], z["importo"]) for z in v) == [("Entrata", 800), ("Uscita", 212.4)], "estratto conto con dare e avere", (a["abbinamento"], v))
csv = "Data;Descrizione;Importo\n05/11/2026;Cosa;100,00\n".encode()
TS.importa(u, "conti", "movimenti", csv, TS.anteprima_import(u, "conti", "movimenti", csv, "x.csv")["abbinamento"], "x.csv")
ver("senza_verso" in tipi(u), "se dal file non si capisce il verso non si indovina: si chiede", tipi(u))

# --- chi vede
TS.aggiungi(u, "conti", "personale", {"nome": "Marta", "costo_mese": 2400, "lordo_anno": 28000})
ver(K.pagina(u)["vedono"] == [u], "li vede solo il titolare", K.pagina(u)["vedono"])
for f, nome in ((lambda: K.pagina(u + "d"), "la pagina"), (lambda: TS.elenca(u + "d", "conti", "personale"), "il costo delle persone")):
    try:
        f()
        ver(False, f"un dipendente non apre {nome}")
    except ValueError:
        ver(True, f"un dipendente non apre {nome}")
t = team.di(u)
t["membri"][u + "d"]["permessi"] = {"conti": "usa"}
team.scrivi(t)
r = str(TS.elenca(u + "d", "conti", "personale")["righe"])
ver("2400" not in r and "28000" not in r and set(K.pagina(u)["vedono"]) == {u, u + "d"}, "con i Conti aperti dal titolare non vede quanto costano i colleghi, e la pagina dice che c'è anche lui", r)
ver("2.400" not in A.guarda("Quanto costano le persone all'azienda?", u + "d").testo, "nemmeno chiedendolo a Jack")

users.registra("solo", "solo@esempio.it", "UnaPasswordLunga5", confermata=True)
ver(K.carte_riservate(u, "[bilancio.pdf] STATO PATRIMONIALE al 31/12") and not K.carte_riservate(u, "[ricetta.pdf] farina e uova") and not K.carte_riservate("solo", "bilancio"), "un bilancio allegato in chat va solo a chi non lo usa per addestrarsi")

# --- la foto di un bilancio: solo a chi non conserva i dati, e se sono tutti occupati lo si dice
import asyncio

from app import ai_router as R

FOTO = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
visto, vera_chiamata = [], R._chiama_con_riserve


async def finta(messages, model, tools=None, **k):
    visto.append(R._dati_riservati(messages))
    if visto[0] == "piene":
        raise R.AIRouterError("piene")
    return {"choices": [{"message": {"content": "Ricavi 183.450 €."}}]}


R._chiama_con_riserve = finta
r = asyncio.run(R.chat_completion([], "Che c'è scritto?", username=u, image_data_url=FOTO))
ver(visto == [True] and r.get("riservato") is True, "la foto mandata da chi è in un Team è riservata, anche per i messaggi dopo", (visto, r))
visto.clear()
r = asyncio.run(R.chat_completion([], "Che c'è scritto?", username="solo", image_data_url=FOTO))
ver(visto == [True] and not r.get("riservato"), "una foto è riservata anche per chi non è in un Team (26/12/2026), senza spegnere il resto nei messaggi dopo", (visto, r))
visto[:] = ["piene"]
r = asyncio.run(R.chat_completion([], "Che c'è scritto?", username=u, image_data_url=FOTO))
ver(r["reply"] == K.FOTO_PIU_TARDI, "se chi non conserva i dati è occupato lo dice, e non la dà ad altri", r)
R._chiama_con_riserve = vera_chiamata

# --- dopo una seconda ricerca o un controllo la richiesta resta leggera: Groq rifiuta quelle grandi
from app import dieta

nota = A.guarda("Cosa manca ai concorrenti della mia zona? Dammi delle idee", u).testo
sistema = {"role": "system", "content": R.SYSTEM_PROMPT}
dopo = [sistema, {"role": "user", "content": "Cosa manca ai concorrenti della mia zona?" + nota}, {"role": "assistant", "content": "", "tool_calls": [{"id": "1", "function": {"name": "ricerca_web", "arguments": "{}"}}]},
        {"role": "tool", "tool_call_id": "1", "content": "risultati"}]
for coda in ([], [{"role": "user", "content": "(Controllo automatico di Jack, non dell'utente) Riscrivi la risposta di Jack."}], [{"role": "user", "content": "Hai finito i giri: rispondi adesso."}]):
    for su_jack in (False, True) if coda else (False,):
        for strumenti in (R.TOOLS, None):
            m, _ = dieta.richiesta([*dopo, *coda], strumenti, su_jack)
            ver(len(m[0]["content"]) < 4000 < len(R.SYSTEM_PROMPT), "la richiesta resta leggera", (len(m[0]["content"]), coda, su_jack))

lette = [*dopo[:3], {"role": "tool", "tool_call_id": "1", "content": "riga del risultato\n" * 700}, {"role": "assistant", "content": "", "tool_calls": [{"id": "2", "function": {"name": "leggi_pagina_web", "arguments": "{}"}}]},
         {"role": "tool", "tool_call_id": "2", "content": "pagina intera\n" * 900}]
m, s_ = dieta.richiesta(lette, R.TOOLS)
ver(sum(len(x["content"]) for x in m if x["role"] == "tool") < 6500 and not {"ricerca_web", "leggi_pagina_web"} & {t["function"]["name"] for t in s_} and len(lette[3]["content"]) > 10000,
    "le pagine lette si accorciano e dopo due ricerche si risponde", [len(x["content"]) for x in m])

# --- le cifre nella risposta
fonti = "restano 2.000 € al mese, scadute 5.490 €, rata 469,70 €, prezzo 25.000 €, anticipo 5.000 €"
for frase, giusto in (("Ti restano 2.000 € e la rata è 469,70 €: ne avanzano 1.530,30 €.", []), ("In un anno sono 24.000 €.", []), ("Finanzi 20.000 euro.", []), ("Circa 5.500 € da incassare.", []),
                      ("Guadagnerai 3.750 € in più al mese.", ["3.750 €"]), ("Con le recensioni arrivano 1.280 euro.", ["1.280 euro"])):
    ver(K.cifre_nuove(frase, fonti) == giusto, f"cifre: «{frase}»", K.cifre_nuove(frase, fonti))
st = {"nel_team": A.Guardato(True, "x", False, set(), [], True), "messages": [{"role": "user", "content": fonti}]}
ver("3.750 €" in verita._azione_inventata(st, "Guadagnerai 3.750 € in più.") and "3.750" in verita._togli_azioni_finte(st, "Guadagnerai 3.750 € in più.").split("tuoi conti")[-1], "una cifra inventata si fa riscrivere, e se resta la risposta lo dice")
# --- dette a voce finiscono nella scheda giusta
for frase, scheda in (("Segna che Marta costa 2.400 euro al mese tutto compreso", "personale"), ("Luigi prende 1.500 euro netti al mese, segnalo", "personale"), ("Aggiungi l'affitto di 900 euro al mese", "fissi"),
                      ("Paghiamo 1.200 euro l'anno di assicurazione, segnalo tra le spese fisse", "fissi"), ("Scrivi il bilancio 2025: ricavi 120.000, utile 22.000", "bilanci"),
                      ("Segna 45 euro di benzina", ""), ("Segna una prenotazione per 4 persone ogni mese", ""), ("Quanto costa un dipendente al mese?", ""), ("Aggiungi un cliente con 3 impianti da controllare ogni anno", "")):
    ver(K.dove_scrivere(A.piatto(frase)) == scheda, f"dove va: «{frase}»", K.dove_scrivere(A.piatto(frase)))
g = A.guarda("Quanto ci costano i dipendenti?", u)
ver("2.400 € al mese" in g.testo and not g.scrive, "il totale delle persone è già fatto", g.testo)
ver("2.400" not in A.guarda("Quanto ci costano i dipendenti?", u + "d").testo, "un dipendente non lo sa nemmeno così")
st = {"nel_team": A.Guardato(True, "x", False, set(), [], False), "chiesto": "Quanto valgono gli ordini non ancora consegnati?", "messages": []}
ver(verita._taciute(st, "Valgono 1.100 €.") == [], "leggere gli ordini non è ordinare")
g = A.guarda("Luigi prende 1.500 euro netti al mese, segnalo", u)
ver("NETTO" in g.testo and not g.scrive, "il netto in busta non diventa il costo per l'azienda", g.testo)
g = A.guarda("I conti sono giusti?", u).testo
ver("QUANTO SONO PRECISI" in g and "COME VA L" not in g and "COME VA L" in A.guarda("Quanto guadagniamo al mese? Posso fidarmi di questi conti?", u).testo, "chi chiede se i conti tornano riceve quello", g)

ver(A.lascia_li('Scrivi subito: {cosa: "Multa", importo: 87}. Non hai pagato.'), "i valori scritti nella risposta non sono una riga scritta")
ver(A.dice_scritto("Hai scritto la multa da pagare: 87 €. Non è pagata."), "«hai scritto la multa» quando non è scritta")
ver(A.lascia_li("Scriverò subito la multa in Da pagare. A chi è intestata?") and not A.lascia_li("Quanto costa al mese?") and not A.lascia_li("La scriverò appena mi dici l'importo: quanto è?"), "«la scriverò» non basta: va scritta adesso")

for v in ({"cosa": "Luce", "tipo": "Utenza", "importo": "212 euro", "scadenza": "12/01/2027"}, {"descrizione": "Luce", "importo": 212, "scadenza": "2027-01-12"}):
    team.cambia_moduli(u, ["da_pagare"])
    ver(J.esegui("team_schede", {"azione": "aggiungi", "modulo": "da_pagare", "scheda": "voci", "valori": v}, u).startswith("Aggiunta"), "una bolletta scritta in altri modi entra lo stesso", v)

# --- la nota coi dati ricopiata nella risposta non si vede mai
nota = A.guarda("Segna che Marta costa 2.400 euro al mese tutto compreso", u)
for testo, resta in ((nota.testo.strip(), A.NON_SCRITTO), (nota.testo.strip()[:300], A.NON_SCRITTO), ("Ecco.\n\n" + nota.testo.strip() + "\n\nQuanto costa Ugo?", "Ecco.\n\nQuanto costa Ugo?")):
    st = {"nel_team": nota, "messages": [], "chiesto": "Segna che Marta costa 2.400 euro"}
    fine = verita._togli_azioni_finte(st, testo)
    ver(fine.startswith(resta) and "Nota dell'app" not in fine and verita._azione_inventata({**st}, testo) == A.SCRIVILO, "la nota interna non arriva all'utente", fine[:300])
st = {"nel_team": A.Guardato(True, "x", False, set(), [], False), "messages": []}
ver(verita._togli_azioni_finte(st, A.INIZIO + " dell'utente: dati") == A.NIENTE_RISPOSTA and verita._azione_inventata(st, A.INIZIO + " x") == A.RISPONDI, "e chi chiedeva qualcosa viene fatto rispondere")

# --- «spostalo alle 11»: il giorno resta quello
team.cambia_moduli(u, ["agenda"])
x = TS.aggiungi(u, "agenda", "appuntamenti", {"quando": "2026-12-26T10:00", "cosa": "Primo incontro"})
J.esegui("team_schede", {"azione": "modifica", "modulo": "agenda", "scheda": "appuntamenti", "id": x["id"], "valori": {"ora": "11:00"}}, u)
ver(TS.leggi_riga(u, "agenda", "appuntamenti", x["id"])["valori"]["quando"] == "2026-12-26T11:00", "cambiare solo l'ora", TS.leggi_riga(u, "agenda", "appuntamenti", x["id"])["valori"])
ver(A.senza_codici("La rata è 1 852,63 € e team_schede non prevede altro") == "La rata è 1.852,63 € e il Team non prevede altro", "niente nomi di strumenti, importi scritti bene", A.senza_codici("La rata è 1 852,63 € e team_schede non prevede altro"))
print(conti)
sys.exit(1 if conti["fail"] else 0)
