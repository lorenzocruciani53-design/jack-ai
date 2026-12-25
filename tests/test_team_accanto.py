"""I dati del Team accanto alla domanda (app/team_accanto.py) e gli strumenti che scrivono (app/team_jack.py), senza nessuna AI.
Le domande sono quelle del banco (scripts/banco_team.py): qui si controlla che ognuna trovi le righe giuste."""
import os
import pathlib
import re
import sys
import tempfile

os.environ.update(DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(prefix="team_accanto"), SECRET_KEY="prova", SUPABASE_URL="", SUPABASE_KEY="", R2_BUCKET="", JACK_PERSONALE="")
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE), str(RADICE / "scripts")]
import banco_team as B
from app import config, dieta, preferenze, push, team, team_accanto as A, team_catalogo, team_jack as J, team_schede as TS, users, verita

assert not config.SUPABASE_URL
conti = {"ok": 0, "fail": 0}


def ver(c, m, extra=""):
    conti["ok" if c else "fail"] += 1
    print("OK  " if c else "FAIL", m, "" if c else extra)


push.manda = lambda *a, **k: 1


def azienda(sid):
    capo = f"capo_{sid}"
    for u, n in ((capo, "Sandro"), (capo + "l", "Luca"), (capo + "p", "Piero")):
        users.registra(u, f"{u}@esempio.it", "UnaPasswordLunga5", confermata=True)
        preferenze.imposta(u, {"nome_preferito": n})
    t = team.crea(capo, "Prova", "azienda", sid, {"piva": "12345678903", "indirizzo": "Via Roma 1", "cap": "20100", "comune": "Milano", "provincia": "MI"}, moduli=["conti"] if sid == "altro" else None)
    for u in "lp":
        team._aggiungi_membro(t["id"], capo + u, "dipendente")
    for m, s, v in B.dati(B.S[sid][0]):
        if m in t["moduli"]:
            campi = {c["id"]: c for c in TS.definizione(m, s)["campi"]}
            # come le scrive un'AI: col nome al posto del codice
            v = {c: campi[c]["opzioni"][0] if x is None else x[1:] if isinstance(x, str) and x.startswith("@") else x for c, x in v.items()}
            r = J.esegui("team_schede", {"azione": "aggiungi", "modulo": m, "scheda": s, "valori": v}, capo)
            if not r.startswith("Aggiunta."):
                ver(False, f"{sid}: aggiunge a {m}.{s}", r)
    return capo


# --- ogni domanda dei mestieri trova le sue righe. Questi settori usano, insieme, tutti i moduli.
serve, scelti = set(team_catalogo.MODULI), []
while serve:
    s = max(team_catalogo.SETTORI, key=lambda x: len(serve & set(team_catalogo.SETTORI[x]["moduli"])))
    if not serve & set(team_catalogo.SETTORI[s]["moduli"]):
        break
    scelti.append(s)
    serve -= set(team_catalogo.SETTORI[s]["moduli"])
capi, sbagliate, viste = {s: azienda(s) for s in scelti}, [], 0
for sid in scelti:
    art = B.S[sid][0]
    for m in team_catalogo.SETTORI[sid]["moduli"]:
        for testo, deve, _mai, dopo in B.D.get(m, ()):
            for i, a in enumerate(art):
                testo = testo.replace("{%d}" % i, a)
            viste += 1
            g = A.guarda(testo, capi[sid])
            nota = A.piatto(g.testo)
            if not g.suo or bool(dopo) != g.scrive:
                sbagliate.append((sid, testo, "suo" if g.suo else "non sua", g.scrive))
            elif not dopo and len(deve) == 1 and "{" not in deve[0] and not re.search(r"\\bsi|\\bno|attes|30 \?%|mesi", deve[0]) and not re.search(deve[0], re.sub(r"\.(?=\d{3})", "", nota)):
                sbagliate.append((sid, testo, deve))
ver(viste > 80 and not sbagliate, f"{viste} domande su tutti i moduli: riconosciute, con la risposta gia' nella nota", sbagliate[:6])
mestiere = [(s, B.S[s][2]) for s in scelti if A.guarda(B.S[s][2], capi[s]).suo]
ver(not mestiere, "le domande di mestiere restano libere di cercare", mestiere)
for d in ("Ciao, come stai?", "Quanto costa un volo per Parigi?", "Che tempo fa domani a Pisa?", "Scrivimi una poesia sul mare", "Chi ha vinto ieri?", "Quanti chilometri ci sono da Roma a Bari?", "Quanto costa una casa al mare?", "Che temperatura fa sulla Luna?", None, "", "x" * 9000):
    ver(not A.guarda(d, capi[scelti[0]]).suo, f"non c'entra col Team: {str(d)[:30]}")
ver(not A.guarda("Chi mi deve pagare?", "nessuno").suo, "chi non è in un Team non cambia niente")

# --- i conti fatti dal programma
b = azienda("bar") if "bar" not in capi else capi["bar"]
g = A.guarda("Cosa sta finendo in magazzino?", b)
ver("sotto la scorta minima: 2" in g.testo and "Articolo vario" not in g.testo, "le scorte: solo quelle sotto", g.testo[:400])
ver("[id " not in g.testo, "quando si legge i codici non arrivano nemmeno all'AI")

# --- il dipendente vede solo il suo
l = b + "l"
r = J.esegui("team_schede", {"azione": "cerca", "modulo": "magazzino", "testo": B.S["bar"][0][0]}, l)
ver("valore" not in r and "fornitore" not in r and B.S["bar"][0][0] in r, "il dipendente non vede costo e fornitore", r)
g = A.guarda("Cosa sta finendo in magazzino?", l)
ver(g.suo and "Larici" not in g.testo and "18,5" not in g.testo, "nemmeno nella nota", g.testo[:300])
ver("INCASSARE" not in A.guarda("Chi mi deve pagare?", l).testo.upper(), "e le fatture non le vede")
t = A.guarda("Chi lavora domani?", l).testo
ver("Piero" not in t, "nei turni solo i suoi", t)

# --- scrivere come scrive un'AI
sch = lambda u, **a: J.esegui("team_schede", a, u)  # noqa: E731
r = sch(b, azione="aggiungi", modulo="turni", scheda="turni", valori={"persona": "piero", "giorno": "2027-01-10", "tipo": "ferie"})
ver(r.startswith("Aggiunta.") and "Piero" in r, "persona col nome", r)
r = sch(b, azione="aggiungi", modulo="turni", scheda="turni", valori={"persona": "Gino", "giorno": "2027-01-10"})
ver("non è una persona del Team" in r and "Luca" in r, "persona che non c'è: dice chi c'è", r)
r = sch(b, azione="aggiungi", modulo="clienti", scheda="clienti", valori={"nome": "Trattoria Ginepro", "cellulare": "333"})
ver(r.startswith("Non ho scritto niente") and "telefono" in r, "campo inventato: si ferma e dice quelli veri", r)
r = sch(b, azione="modifica", modulo="clienti", scheda="clienti", id="Studio Tigli", valori={"Telefono": "06 5550999"})
ver(r.startswith("Modificata.") and "06 5550999" in r, "riga trovata dal nome, campo dal suo nome", r)
r = sch(b, azione="modifica", modulo="magazzino", scheda="articoli", id="Articolo vario", valori={"quantita": 1})
ver("più di una" in r, "nome ambiguo: chiede quale e non cambia niente", r)
c = capi.get("caldaie") or azienda("caldaie")
r = sch(c, azione="cerca", modulo="impianti", testo="Olmi")
ver("MX4471" in r and "KL9020" not in r, "gli impianti si trovano dal nome del cliente", r)
r = sch(c, azione="aggiungi", modulo="impianti", scheda="impianti", valori={"descrizione": "Caldaia", "cliente": "Hotel Magnolia"})
ver("Nessun cliente" in r, "cliente che non c'è: niente collegamenti rotti", r)
r = sch(c, azione="modifica", modulo="manutenzioni", scheda="piani", id="Controllo annuale", valori={"ultima": B.G(0), "prossima": "2020-01-01"})
ver(f"prossima: {TS._piu_mesi(B.OGGI, 12).isoformat()}" in r, "fatta la manutenzione, la prossima la conta il programma", r)
f = capi.get("ferramenta") or azienda("ferramenta")
r = sch(f, azione="cambia_prezzi", modulo="listino", testo="tasselli", percento=10)
ver("da 6 a 6,6 €" in r and r.count("€") == 1, "aumenta i prezzi: anche al plurale, solo quelli", r)
r = sch(f, azione="cambia_prezzi", modulo="listino", testo="", percento=10)
ver(r.startswith("Non ho cambiato"), "senza dire quali non tocca il listino", r)
r = sch(f + "l", azione="modifica", modulo="listino", scheda="prezzi", id=B.S["ferramenta"][0][0], valori={"acquisto": 1})
ver(r.startswith("Non ho scritto"), "il dipendente non cambia il prezzo d'acquisto", r)
doc = lambda **a: J.esegui("team_documenti", {"azione": "crea", "cliente": "olmi", **a}, f)  # noqa: E731
ver("manca il prezzo" in doc(righe=[{"descrizione": "montaggio", "quantita": 2}]), "niente preventivi a zero euro")
ver("Nel listino" in (r := doc(righe=[{"descrizione": "Tassello 8 mm", "quantita": 2}])) and "6,6" in r, "e propone il prezzo del listino", r)
ver(doc(righe=[{"descrizione": "montaggio", "quantita": 2, "prezzo": 50}]).startswith("Preventivo"), "col prezzo lo crea")

# --- «Ho aggiunto» si dice solo se è scritto
g = A.guarda("Aggiungi il cliente Trattoria Ginepro", b)
stato = {"nel_team": g, "chiesto": "Aggiungi il cliente Trattoria Ginepro"}
for frase in ("Ho aggiunto il cliente Trattoria Ginepro.", "Fatto! Il cliente è in elenco.", "Cliente aggiunto con il telefono.", "È stato registrato."):
    ver(A.dice_scritto(frase), "la riconosce: " + frase)
for frase in ("Non ho aggiunto il cliente.", "Se vuoi, dopo che ho aggiunto il cliente ti avviso.", "Che telefono ha?", "Vuoi che lo aggiunga?"):
    ver(not A.dice_scritto(frase), "non è una bugia: " + frase)
ver(verita._azione_inventata(dict(stato), "Ho aggiunto il cliente Trattoria Ginepro.") == A.SCRIVILO, "rimandato a farlo davvero")
ver(verita._togli_azioni_finte(dict(stato), "Ho aggiunto il cliente Trattoria Ginepro.") == A.NON_SCRITTO, "e se insiste, la verità")

# --- gli strumenti che riceve
tutti = [*J.STRUMENTI, *({"type": "function", "function": {"name": f"finto_{i}", "description": "x"}} for i in range(30))]
nomi = lambda testo: {x["function"]["name"] for x in dieta.scegli([{"role": "system", "content": "s"}, {"role": "user", "content": testo}], tutti)}  # noqa: E731
ver(J.NOMI <= nomi("Ce l'ho il latte?" + A.guarda("Ce l'ho Latte 1 L?", b).testo) and "finto_3" not in nomi("Ce l'ho?" + g.testo), "coi dati davanti: gli strumenti del Team e pochi altri")

# --- la privacy: i dati del Team vanno solo alle AI che non addestrano coi testi, gia' dalla prima chiamata
import json  # noqa: E402

import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import ai_router, auth, main  # noqa: E402

mandate = []


async def finta(self, request, **k):
    mandate.append((request.url.host, request.content.decode("utf-8", "replace")))
    return httpx.Response(500, request=request, text="finta")


httpx.AsyncClient.send = finta
for nome in ("NVIDIA_NIM_API_KEY", "GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY"):
    os.environ[nome] = "finta"
    if hasattr(config, nome):
        setattr(config, nome, "finta")
ai_router.ASPETTA_LA_BRAVA = 0
cliente = TestClient(main.app)
cliente.cookies.set(auth.COOKIE_NAME, auth.create_session_token(b))
cliente.post("/api/chat", data={"message": "Che numero ha il Bar Verdolini?"})
con_dati = [(h, t) for h, t in mandate if "06 5550202" in t]
ver(con_dati, "la domanda arriva a un'AI coi dati accanto", str([h for h, _ in mandate]))
proibite = [h for h, t in con_dati if "groq" not in h and "cloudflare" not in h and not ("openrouter" in h and (json.loads(t).get("provider") or {}).get("data_collection") == "deny")]
ver(not proibite, "e mai a chi può addestrarsi coi testi", str(proibite))

print(f"\n{conti['ok']} ok, {conti['fail']} falliti")
sys.exit(1 if conti["fail"] else 0)
