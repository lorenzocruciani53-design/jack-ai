"""La domanda difficile e la ricerca su molte fonti, a prezzo fisso (app/a_fondo.py), con un'AI e un web finti: si propone solo a chi la
pagherebbe e mai a chi parla di salute o di un dolore; i soldi si mettono da parte, la risposta arriva in chat una volta sola e li' si
paga; ferma, errore, «non mi è servita» e riavvio del server; le fonti accanto ai dati; il tetto a quanto puo' costare."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", AMMINISTRATORI="capo",
                  INDIRIZZO_APP_PUBBLICATE="", RENDER_EXTERNAL_URL="", SITE_URL="")
import sys
sys.path.insert(0, str(RADICE))
os.environ["SECRET_KEY"] = os.environ.get("SECRET_KEY") or "t"  # vuota se c'e' un .env: qui sopra si vuotano tutti
import asyncio
import json
import time

import httpx

from app import a_fondo, ai_router, auth, campi, crediti, credito, main, opere, preferenze, provider_claude, push, ragionamento, ricerca_profonda, storage, users, voce

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else str(extra)[:700]); ok &= bool(c)

for nome in ("capo", "vera", "ugo"):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)

DIFFICILE = "Ho 18.000 euro sul conto: mi conviene estinguere il mutuo al 3,1% con 60.000 euro residui e 12 anni davanti, oppure investirli a un rendimento lordo del 4%? Spiegami i conti"
CERCA = "Quali sono le migliori pompe di calore per una casa di 100 metri quadri e che incentivi ci sono? Fammi un confronto con le fonti"
VELOCE = "Conviene quasi sempre estinguere: il 4% lordo diventa 2,96% netto, meno del 3,1% che paghi di interessi. Tieni però da parte tre mesi di spese prima di versare tutto al mutuo. Se il mutuo ha la detrazione degli interessi il vantaggio si riduce ancora un po'."
FONDO = "Estingui una parte del mutuo e tieni una riserva. " + "Con 18.000 € al 3,1% risparmi circa 3.600 € di interessi in dodici anni, più di quanto renderebbe l'investimento al netto delle tasse. " * 3

DETTE: list = []       # quello che dice il modello della chat, in ordine; poi VELOCE
VISTE: list = []
LENTA = [0.0]
async def modello(messages, *a, **k):
    await asyncio.sleep(0.05)
    VISTE.append((messages, dict(crediti.chi_scrive() or {})))
    if LENTA[0]:
        await asyncio.sleep(LENTA[0])
    d = DETTE.pop(0) if DETTE else VELOCE
    if isinstance(d, Exception):
        raise d
    return {"choices": [{"message": {"content": d}}]}
ai_router._chiama_con_riserve = modello
async def muta(*a, **k):
    return ""
ai_router._soluzione_indipendente = muta

# I passi della risposta a fondo: chi prepara, chi mette i dati, chi scrive, chi controlla. Si riconoscono dalle prime parole delle istruzioni.
IN_GARA: list = []
RISPOSTE_GARA: list = []   # quelle della ricerca, in ordine
STESURE: list = []         # quelle della domanda; poi FONDO
CONTROLLI: list = []
DATI: list = []
PIANI: list = []
I_DATI = {"schema": "debito", "valuta": "€", "dati": {"soldi": [18000, "domanda"], "debito": [60000, "domanda"], "tasso": [0.031, "domanda"], "anni": [12, "domanda"], "rende": [0.04, "domanda", 0.03, 0.05]}}
async def gara(messages, campo, evita=()):
    IN_GARA.append((campo, evita, messages[-1]["content"], dict(crediti.chi_scrive() or {}), json.dumps(messages, ensure_ascii=False)))
    await asyncio.sleep(0.05)
    chi = messages[0]["content"]
    if chi.startswith("Prepari una risposta ragionata"):
        r = PIANI.pop(0) if PIANI else {"domanda": "Estinguere il mutuo o investire?", "cerca": []}
    elif chi.startswith("Prepari i dati per i conti"):
        r = DATI.pop(0) if DATI else I_DATI
    elif chi.startswith("Sei Jack. L'utente ha già avuto la risposta veloce"):
        await asyncio.sleep(LENTA[0])
        r = STESURE.pop(0) if STESURE else FONDO
    elif chi.startswith("Controlli una risposta"):
        r = CONTROLLI.pop(0) if CONTROLLI else {"correzioni": [], "rifare": ""}
    else:
        r = RISPOSTE_GARA.pop(0) if RISPOSTE_GARA else ""
    if isinstance(r, Exception):
        raise r
    return (r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)), "super"
ai_router.testo_in_gara = gara
def passo(inizio, n=-1):
    """L'ultima volta che ha lavorato chi ha queste istruzioni."""
    return [g for g in IN_GARA if json.loads(g[4])[0]["content"].startswith(inizio)][n]
async def revisore(*a, **k):
    return None
ragionamento.secondo_parere = revisore
MANDATE: list = []
push.manda = lambda u, titolo, corpo, url="/", extra=None: MANDATE.append((u, titolo, corpo, url)) or 1


def segno(testo):
    m = opere.RE_BLOCCO.search(testo or "")
    return json.loads(m.group(1)) if m else {}


async def fino_a(chi, id, *stati, secondi=6):
    fine = time.time() + secondi
    while time.time() < fine:
        o = a_fondo.leggi(chi, id)
        if o and o["stato"] in stati and id not in a_fondo._IN_CORSO:
            return o
        await asyncio.sleep(0.01)
    return a_fondo.leggi(chi, id)


async def chiedi(chi, conv, testo, storia=None):
    """Una domanda come dalla chat: i messaggi si salvano, come fa rotte_chat."""
    storia = storia if storia is not None else storage.messaggi_per_ai(conv)
    storage.salva_messaggio(conv, "user", testo)
    esito = await ai_router.chat_completion(storia, testo, username=chi, conv_id_corrente=conv)
    storage.salva_messaggio(conv, "assistant", esito["reply"])
    return esito["reply"]


def quando():
    print("--- quando si propone")
    def tipo(t):
        return a_fondo.quale(t, campi.campo(t)[0], ragionamento.valuta(t).difficolta)
    for t in (DIFFICILE, "Meglio comprare o affittare casa a Bologna se penso di restarci 6 anni?", "Il mio padrone di casa vuole aumentarmi l'affitto a metà contratto, può farlo?",
              "Is it better to pay off my student loan at 5% or invest in an index fund?", "¿Me conviene alquilar o comprar un piso en Madrid si me quedo 5 años?"):
        chk(f"«{t[:60]}…» → domanda", tipo(t) == "domanda", tipo(t))
    for t in (CERCA, "Confronta i migliori conti deposito di adesso", "Quanto mi costa ristrutturare un bagno di 6 metri quadri?", "Quali bonus casa ci sono nel 2027 e come si richiedono?",
              "What are the best electric cars for a family of five? Compare with sources"):
        chk(f"«{t[:60]}…» → ricerca", tipo(t) == "ricerca", tipo(t))
    for t in ("Ho mal di testa da tre giorni e 38 di febbre, è meglio la tachipirina o l'ibuprofene? Fammi un confronto con le fonti", "Mio padre è morto ieri e devo decidere se vendere la casa o affittarla, spiegami bene i conti e cosa conviene",
              "Da settimane ho ansia e non dormo, qual è il miglior modo per uscirne? Confronta le strade", "Mia moglie mi ha lasciato, mi conviene tenere la casa o venderla? Ragionaci bene", "Ho troppi debiti e non riesco a pagare l'affitto, cosa mi conviene fare?",
              "Which treatment is best for my cancer? Compare the options with sources", "Quali sono i migliori farmaci per la pressione alta? Confrontali", "ciao come stai", "Che ore sono a Tokyo?", "Quanto fa il 20% di 350 euro?",
              "Meglio la pizza o la pasta stasera?", "Mi conviene lavare la macchina oggi o domani?", "Che regalo faccio a mia nipote di 6 anni?", "Scrivimi una mail di auguri per il capo", "Mi consigli un film per stasera?"):
        chk(f"«{t[:60]}…» → niente", not tipo(t), tipo(t))
    chk("sotto una risposta breve, coi pulsanti o che chiede qualcosa: niente", a_fondo.merita(VELOCE) and a_fondo.merita(VELOCE + "\n\n```suggerimenti\n- E con 10 anni?\n```") and not any(a_fondo.merita(r) for r in ("Conviene estinguere.", VELOCE + "\n\n```scelta\n{}\n```", VELOCE + " Quanto hai di riserva?")))
    b = a_fondo.blocco("domanda", DIFFICILE)
    chk("il segno: l'id, il tipo e la domanda in poche parole", len(segno(b)["id"]) == 12 and segno(b)["tipo"] == "domanda" and len(segno(b)["nome"]) <= 58, b)
    storia = [{"role": "user", "content": "x"}, {"role": "assistant", "content": VELOCE + "\n\n" + b}]
    chk("proposta da poco: non due volte di fila", a_fondo.da_poco(storia) and not a_fondo.da_poco(storia[:1] + [{"role": "assistant", "content": VELOCE}]))
    chk("per il resto di Jack non e' un lavoro da cambiare", opere.per_il_modello(storia[1]["content"]).strip() == VELOCE and not opere.ultima_scheda(storia) and not opere.titolo_della_chat(storia), opere.per_il_modello(storia[1]["content"])[-80:])


async def dalla_chat(web):
    print("--- in chat")
    conv = storage.crea_conversazione("vera", None)["id"]
    r = await chiedi("vera", conv, DIFFICILE)
    chk("finche' non si vende: nessuna proposta", r.startswith(VELOCE[:40]) and not segno(r), r[-200:])
    await web_capo(web, "/api/credito/prova", {"accesa": True})
    conv = storage.crea_conversazione("capo", None)["id"]
    r = await chiedi("capo", conv, DIFFICILE)
    d = segno(r)
    chk("chi la pagherebbe la vede, sotto la risposta di sempre", r.startswith(VELOCE[:40]) and d.get("tipo") == "domanda", r[-200:])
    chk("nessun lavoro finche' non si tocca", a_fondo.leggi("capo", d["id"]) is None)
    r2 = await chiedi("capo", conv, "E se il rendimento lordo fosse invece del 5% e il mutuo avesse 20 anni davanti, cosa conviene fare? Rifai i conti")
    chk("alla domanda dopo non insiste", not segno(r2), r2[-160:])
    return conv, d["id"]


def entra(web, chi):
    web.cookies.clear()
    web.cookies.set(auth.COOKIE_NAME if hasattr(auth, "COOKIE_NAME") else "session", auth.create_session_token(chi))


async def web_capo(web, dove, corpo):
    entra(web, "capo")
    return await web.post(dove, json=corpo)


async def il_lavoro(web, conv, id):
    print("--- il lavoro")
    entra(web, "capo")
    v = (await web.get(f"/api/opere/{id}?tipo=domanda")).json()
    chk("la proposta col suo prezzo", v["stato"] == "offerta" and v["offerta"]["come"] == "paga" and v["offerta"]["prezzo"] == 20 and v["dura"] > 10, v)
    saldo = credito.stato("capo")["saldo"]
    preferenze.aggiorna_interni("capo", lambda dati: dati["_credito"].__setitem__("finto", 5 * credito.UNITA))
    r = await web.post(f"/api/opere/{id}/inizia", json={"tipo": "domanda", "conv": conv})
    chk("col credito finito: 409, e si sa quanto manca", r.status_code == 409 and r.json()["manca"] == 15 and a_fondo.leggi("capo", id)["stato"] == "offerta", r.text)
    preferenze.aggiorna_interni("capo", lambda dati: dati["_credito"].__setitem__("finto", saldo * credito.UNITA))
    entra(web, "ugo")
    r = await web.post(f"/api/opere/{id}/inizia", json={"tipo": "domanda", "conv": conv})
    chk("da un altro account non si trova", r.status_code == 409 and a_fondo.leggi("ugo", id) is None, r.text)
    entra(web, "capo")
    quanti = len(storage.messaggi_per_ai(conv))
    r = await web.post(f"/api/opere/{id}/inizia", json={"stile": ""})
    chk("tornando dalla ricarica riparte, anche se la pagina sa solo l'id", r.status_code == 200 and r.json()["stato"] == "lavora", r.text)
    o = await fino_a("capo", id, "tenuto")
    m = storage.messaggi_per_ai(conv)
    chk("la risposta arriva in fondo alla chat, una volta", o["stato"] == "tenuto" and len(m) == quanti + 1, (o, len(m), quanti))
    chk("intanto si e' parlato d'altro: sopra c'e' la domanda", m[-1]["content"].startswith("> Ho 18.000 euro") and FONDO[:30] in m[-1]["content"], m[-1]["content"][:200])
    chk("pagata 0,20 €, e il testo non resta nella riga", o["pagato"] == 20 and credito.stato("capo")["saldo"] == saldo - 20 and "testo" not in o and credito.stato("capo")["da_parte"] == 0, (o, credito.stato("capo")["saldo"], saldo))
    scritta = passo("Sei Jack. L'utente")
    chk("a chi scrive: la domanda, la risposta veloce, niente segno", DIFFICILE[:60] in scritta[2] and VELOCE[:40] in scritta[2] and "```opera" not in scritta[4], scritta[2][:300])
    chk("e i conti gia' fatti dal codice, col punto in cui la risposta si ribalta", all(x in scritta[2] for x in ("I CONTI, già fatti", "25.805 €", "25.544 €", "restano 261 € in più", "in pratica è pari", "LA RISPOSTA SI RIBALTA a 4,25%")), scritta[2][-1500:])
    chk("chi controlla non e' chi ha scritto, e ha i conti davanti", passo("Controlli una risposta")[1] == ("super",) and "25.805 €" in passo("Controlli una risposta")[2])
    chk("il conto e' quello del prezzo, non del piano", scritta[3].get("prezzo") is True and scritta[3].get("interno") is True, scritta[3])
    v = (await web.get(f"/api/opere/{id}?tipo=domanda")).json()
    chk("si puo' dire «non mi è servita»", v["stato"] == "tenuto" and v["rende"] and v["pagato"] == 20, v)
    r = await web.post(f"/api/opere/{id}/serve", json={"tipo": "domanda"})
    chk("resi: i soldi tornano, la risposta resta", r.json()["stato"] == "reso" and credito.stato("capo")["saldo"] == saldo and len(storage.messaggi_per_ai(conv)) == quanti + 1, r.text)
    chk("due volte no", (await web.post(f"/api/opere/{id}/serve", json={"tipo": "domanda"})).status_code == 409 and credito.stato("capo")["saldo"] == saldo)
    ultimo = credito.stato("capo")["lavori"][0]
    chk("negli ultimi lavori c'e' la domanda, resa", ultimo["nome"].startswith("Ho 18.000 euro") and ultimo["c"] == 0 and ultimo["nota"], ultimo)


async def nuovo(conv, tipo="domanda", chiesto=DIFFICILE):
    storage.salva_messaggio(conv, "user", chiesto)
    b = a_fondo.blocco(tipo, chiesto)
    storage.salva_messaggio(conv, "assistant", f"{VELOCE}\n\n{b}")
    return segno(b)["id"]


async def storti(web):
    print("--- quando va storto")
    conv = storage.crea_conversazione("capo", None)["id"]
    saldo = credito.stato("capo")["saldo"]
    id = await nuovo(conv)
    LENTA[0] = 0.4
    await a_fondo.comincia("capo", id, conv)
    chk("20 centesimi da parte", credito.stato("capo")["da_parte"] == 20 and credito.stato("capo")["saldo"] == saldo - 20)
    await a_fondo.comincia("capo", id, conv)
    chk("premuto due volte: un lavoro e un prezzo", credito.stato("capo")["da_parte"] == 20)
    await asyncio.sleep(0.05)
    o = await a_fondo.ferma("capo", id)
    await asyncio.sleep(0.6)
    chk("fermato: non si paga e non arriva niente", o["stato"] == "fermo" and credito.stato("capo")["saldo"] == saldo and len(storage.messaggi_per_ai(conv)) == 2 and a_fondo.leggi("capo", id)["stato"] == "fermo")
    LENTA[0] = 0
    STESURE[:] = ["Non so.", FONDO.replace("anni", "年"), FONDO + "{{18000 * }}"]
    await a_fondo.comincia("capo", id, conv)
    o = await fino_a("capo", id, "errore", "tenuto")
    chk("una risposta vuota, con un altro alfabeto o con un conto rotto non si vende", o["stato"] == "errore" and credito.stato("capo")["saldo"] == saldo and credito.stato("capo")["da_parte"] == 0 and len(storage.messaggi_per_ai(conv)) == 2, o)
    v = await a_fondo.scheda("capo", id, "domanda")
    chk("e si puo' riprovare", v["stato"] == "errore" and v["offerta"]["come"] == "paga")
    await a_fondo.comincia("capo", id, conv)
    o = await fino_a("capo", id, "tenuto")
    m = storage.messaggi_per_ai(conv)
    chk("la seconda volta va: subito sotto, senza ripetere la domanda", o["stato"] == "tenuto" and m[-1]["content"].startswith("Estingui una parte") and len(m) == 3, m[-1]["content"][:80])

    print("--- il server si riavvia a meta'")
    id = await nuovo(conv)
    LENTA[0] = 5
    await a_fondo.comincia("capo", id, conv)
    await asyncio.sleep(0.05)
    a_fondo._IN_CORSO.pop(id).cancel()
    await asyncio.sleep(0.05)
    LENTA[0] = 0
    chk("come dopo un riavvio: nessuno ci lavora", a_fondo.leggi("capo", id)["stato"] == "lavora" and id not in a_fondo._IN_CORSO)
    v = await a_fondo.scheda("capo", id, "domanda")
    o = await fino_a("capo", id, "tenuto")
    chk("aprendo la chat riparte, e si paga una volta", v["stato"] == "lavora" and o["stato"] == "tenuto" and o["pagato"] == 20 and credito.stato("capo")["da_parte"] == 0, o)
    prima = len(storage.messaggi_per_ai(conv))
    a_fondo._scrivi("capo", id, lambda x: x.update(stato="consegna", testo=storage.messaggi_per_ai(conv)[-1]["content"]))
    await a_fondo.scheda("capo", id, "domanda")
    o = await fino_a("capo", id, "tenuto")
    chk("riavviato fra il messaggio e il pagamento: niente doppione, niente doppio prezzo", o["stato"] == "tenuto" and len(storage.messaggi_per_ai(conv)) == prima and o["pagato"] == 20, (o, prima))
    id = await nuovo(conv)
    LENTA[0] = 5
    saldo = credito.stato("capo")["saldo"]
    await a_fondo.comincia("capo", id, conv)
    for _ in range(3):
        await asyncio.sleep(0.03)
        c = a_fondo._IN_CORSO.pop(id, None)
        if c:
            c.cancel()
        await asyncio.sleep(0.03)
        v = await a_fondo.scheda("capo", id, "domanda")
    chk("se si riavvia di continuo si lascia perdere, e i soldi tornano", v["stato"] == "errore" and credito.stato("capo")["saldo"] == saldo, (v["stato"], credito.stato("capo")["saldo"], saldo))
    LENTA[0] = 0

    print("--- la chat cancellata mentre lavora")
    via = storage.crea_conversazione("capo", None)["id"]
    id = await nuovo(via)
    LENTA[0] = 0.3
    saldo = credito.stato("capo")["saldo"]
    await a_fondo.comincia("capo", id, via)
    await asyncio.sleep(0.05)
    storage.elimina_conversazione("capo", via)
    o = await fino_a("capo", id, "errore", "tenuto")
    LENTA[0] = 0
    chk("non si paga una risposta che non c'e'", o["stato"] == "errore" and credito.stato("capo")["saldo"] == saldo, o)
    chk("un lavoro inventato, o di un'altra chat: non c'e' piu'", (await web.post("/api/opere/abc123abc123/inizia", json={"tipo": "domanda", "conv": conv})).status_code == 409 and (await web.post(f"/api/opere/{id}/esplodi", json={"tipo": "domanda"})).status_code == 404)


PAGINE = {
    "incentivi pompe di calore 2026": [("Conto Termico 3.0", "https://www.gse.it/conto-termico", ["Il Conto Termico copre fino al 65% della spesa.", "Il contributo arriva in un'unica rata fino a 15.000 €."])],
    "prezzi pompe di calore 100 mq": [("Prezzi pompe di calore", "https://www.altroconsumo.it/prezzi", ["Per 100 metri quadri servono 8-10 kW: da 7.500 a 12.000 €.", "Il consumo annuo e' di circa 3.200 kWh."])],
    "problemi pompe di calore": [("Forum del caldo", "https://forumcaldo.it/a(1)", ["Sotto i -5 gradi la resa cala del 30%.", "Aggiornato al 12.05.2026, versione 3.5.1, tel. 06.12.34.56."]), ("Prezzi pompe di calore", "https://www.altroconsumo.it/prezzi/", ["La garanzia e' di 5 anni."])],
}
CERCATE: list = []
async def finte_fonti(q, consentiti=None):
    CERCATE.append(q)
    return [{"titolo": t, "url": u, "passi": list(p)} for t, u, p in PAGINE.get(q, [])]
RICERCA = """La scelta giusta per 100 m² è una pompa da 8-10 kW: costa da 7.500 a 12.000 € [2] e il Conto Termico ne copre fino al 75% [1].

## Quanto spendi
Con 10.000 € di spesa il contributo è di 6.500 € [1], quindi ne paghi 3.500. Consuma circa 3.200 kWh l'anno [2][9].

## I contro
Sotto i −5 gradi la resa cala del 30% [3]. La garanzia è di 5 anni [2]. Io prenderei quella da 9 kW. Prima di firmare fatti misurare la casa: se è ben isolata ne basta una più piccola, e spendi meno ogni inverno. Chiedi almeno due preventivi con lo stesso modello, così confronti il lavoro e non la marca, e fatti scrivere chi segue la pratica dell'incentivo.

**Fonti**
1. gse.it"""


async def la_ricerca(web):
    print("--- la ricerca")
    ricerca_profonda.fonti = finte_fonti
    # Sempre il 25: quel giorno «il 75%» inventato passava per quello che manca a cento, e questa prova cadeva una volta al mese (25/12/2026).
    vero_oggi, opere._oggi = opere._oggi, lambda: "Oggi è venerdì 25/12/2026."
    try:
        await _la_ricerca(web)
    finally:
        opere._oggi = vero_oggi


async def _la_ricerca(web):
    IN_GARA.clear()
    conv = storage.crea_conversazione("capo", None)["id"]
    id = await nuovo(conv, "ricerca", CERCA)
    saldo = credito.stato("capo")["saldo"]
    RISPOSTE_GARA[:] = [{"domanda": "Migliori pompe di calore per 100 mq e incentivi", "cerca": ["incentivi pompe di calore 2026", "prezzi pompe di calore 100 mq"]}, {"cerca": ["problemi pompe di calore"]},
                        RICERCA, RICERCA, {"correzioni": [["fino al 75% [1]", "fino al 65% [1]"], ["questa frase non c'è", "boh"], ["Io prenderei", "x" * 900]]}]
    await a_fondo.comincia("capo", id, conv)
    o = await fino_a("capo", id, "tenuto", "errore")
    m = storage.messaggi_per_ai(conv)[-1]["content"]
    chk("una data coi punti, una versione o un telefono in una fonte non fermano la ricerca", o["stato"] == "tenuto", o)
    chk("che giorno e' lo sanno tutti: chi prepara, chi scrive e chi controlla", all("Oggi è venerdì 25/12/2026." in g[2] for g in IN_GARA), [g[2][:60] for g in IN_GARA])
    chk("cerca in due giri, le ricerche del piano e quello che manca", o["stato"] == "tenuto" and CERCATE == ["incentivi pompe di calore 2026", "prezzi pompe di calore 100 mq", "problemi pompe di calore"], (o, CERCATE))
    chk("ogni dato col link al suo sito", "[gse.it](https://www.gse.it/conto-termico)" in m and "[altroconsumo.it](https://www.altroconsumo.it/prezzi)" in m, m)
    chk("parentesi negli indirizzi: il link non si rompe", "[forumcaldo.it](https://forumcaldo.it/a%281%29)" in m, m)
    chk("il dato sbagliato e' corretto con la fonte", "fino al 65%" in m and "75%" not in m, m)
    chk("chi controlla non riscrive", "Io prenderei quella da 9 kW" in m and "xxx" not in m)
    chk("via la fonte che non esiste e l'elenco in fondo", "[9]" not in m and "Fonti" not in m and not a_fondo._CITA.search(m), m[-200:])
    nota = IN_GARA[3][2].split("prima stesura")[-1]
    chk("una cifra che non ha nessuno: la rifa' un altro, e sa quale", "«75%»" in nota and "6.500" not in nota.split("Un conto si scrive")[0].split("«75%»")[0] and IN_GARA[3][1] == ("super",), nota[:400])
    dubbi = IN_GARA[4][2].split("Le fonti:")[0]
    chk("a chi controlla si dice cosa guardare per primo", "«75%»" in dubbi and "«65»" not in dubbi and "«7500»" not in dubbi, dubbi)
    chk("chi controlla non e' chi ha scritto", set(IN_GARA[4][1]) == {"super"}, IN_GARA[4][:2])
    extra = storage._ottieni_backend().tutti_messaggi(conv)[-1].get("extra") or {}
    chk("le fonti usate, nell'ordine", [f["url"] for f in extra.get("fonti") or []] == ["https://www.altroconsumo.it/prezzi", "https://www.gse.it/conto-termico", "https://forumcaldo.it/a(1)"], extra)
    chk("0,60 €", o["pagato"] == 60 and credito.stato("capo")["saldo"] == saldo - 60, o)
    chk("la voce non legge i nomi dei siti", "gse" not in voce.testo_parlabile(m) and "6.500" in voce.testo_parlabile(m), voce.testo_parlabile(m)[:300])

    id = await nuovo(conv, "ricerca", CERCA)
    RISPOSTE_GARA[:] = [{"cerca": ["incentivi pompe di calore 2026", "prezzi pompe di calore 100 mq"]}, RuntimeError("giu'"), "Una risposta lunga ma senza fonti. " * 30, RICERCA, RICERCA, RuntimeError("giu'")]
    IN_GARA.clear()
    await a_fondo.comincia("capo", id, conv)
    o = await fino_a("capo", id, "tenuto", "errore")
    chk("senza le fonti accanto la riscrive un altro; un passo di servizio che cade non ferma niente", o["stato"] == "tenuto" and IN_GARA[3][1] == ("super",), (o, [g[:2] for g in IN_GARA]))
    m = storage.messaggi_per_ai(conv)[-1]["content"]
    chk("la cifra di nessuno che resta se ne va con la sua frase, il resto no", "75%" not in m and "6.500 €" in m and "30%" in m, m[:500])
    id = await nuovo(conv, "ricerca", CERCA)
    RISPOSTE_GARA[:] = [{"cerca": ["una cosa che non si trova"]}]
    saldo = credito.stato("capo")["saldo"]
    await a_fondo.comincia("capo", id, conv)
    o = await fino_a("capo", id, "tenuto", "errore")
    chk("senza fonti non si vende una ricerca", o["stato"] == "errore" and credito.stato("capo")["saldo"] == saldo, o)
    c = lambda testo, *corr: a_fondo._correggi(testo, [list(x) for x in corr], {"60", "3600"})
    lungo = "Il GSE paga il 65%: ricevi 6.500 euro, spesa netta 3.500 euro [1]. Poi si va avanti."
    chk("una correzione che taglia una frase a meta' non passa", c(lungo, ("Il GSE paga il 65%: ricevi 6.500 euro, spesa", "Il GSE rimborsa il 65% della spesa, il resto lo metti tu [1]")) == lungo)
    chk("un numero «corretto» che non ha nessuno non passa", c(lungo, ("il 65%", "il 61%")) == lungo)
    chk("la fonte sbagliata si puo' cambiare", c(lungo, ("3.500 euro [1]", "3.500 euro [2]")).count("[2]") == 1, c(lungo, ("3.500 euro [1]", "3.500 euro [2]")))
    chk("quella piccola e precisa si'", c(lungo, ("il 65%", "il 60%")).startswith("Il GSE paga il 60%") and c(lungo, ("spesa netta 3.500 euro", "spesa netta 3.600 euro")).count("3.600") == 1)
    tab = "Ecco:\n\n| Modello | Potenza | Prezzo | Gas |\n|---|---|---|---|\n| Alfa | 8 kW | 9.000 € | non dichiarato |\n| Beta | 6 kW | 7.500 € | n.d. |\n| Gamma | non disponibile [2] | non indicato [1, 2] | — |\n\nFine."
    chk("tabelle: via le colonne e le righe vuote", a_fondo._tabelle_piene(tab) == "Ecco:\n\n| Modello | Potenza | Prezzo |\n| --- | --- | --- |\n| Alfa | 8 kW | 9.000 € |\n| Beta | 6 kW | 7.500 € |\n\nFine.", a_fondo._tabelle_piene(tab))
    f = [{"titolo": x, "url": f"https://{x}.it/p", "passi": []} for x in ("uno", "due")]
    riga = a_fondo._coi_link("| Alfa | 65% [1] | 9.000 € [1][2] | 5 anni [1] |", f)[0]
    chk("in una riga di tabella ogni fonte una volta sola", riga == "| Alfa | 65% | 9.000 € [due.it](https://due.it/p) | 5 anni [uno.it](https://uno.it/p) |", riga)
    piena = "| A | B |\n|---|---|\n| uno | 1 |\n| due | no |\n"
    chk("una tabella piena resta com'e'", a_fondo._tabelle_piene(piena).replace(" ", "").replace("---", "-") == piena.replace(" ", "").replace("---", "-"), a_fondo._tabelle_piene(piena))
    for frase, atteso in (("1.250,00 e 3,10", {"1250", "3.1"}), ("12.000 €", {"12000"}), ("il 2.5% di 1,250.75", {"2.5", "1250.75"})):
        chk(f"le cifre di «{frase}»", a_fondo._numeri(frase) == atteso, a_fondo._numeri(frase))
    # Che cosa si puo' scrivere: solo le cifre che qualcuno ha detto. Con le pagine vere passava meta' delle percentuali a caso.
    molte = [{"titolo": "Una guida", "url": f"https://www.{x}.it/a", "passi": ["Una pagina senza cifre."]} for x in ("ilsole24ore", "uno", "due", "tre", "quattro", "cinque", "sei", "sette", "otto", "nove", "dieci", "undici")]
    fonte = lambda *passi: [{"titolo": "Una guida", "url": "https://uno.it", "passi": list(passi)}]
    di_nessuno = lambda frase, fonti, dati="La domanda dell'utente: conviene?": len(a_fondo._inventati(frase, a_fondo._si_possono_scrivere(dati, fonti, 2200)))
    for nome, frase, attesi, fonti in (
            ("il posto di una fonte nell'elenco non e' un dato", "Copre il 95% e rende il 91%.", 2, molte), ("ne' il numero nel nome di un sito", "Costa 24 euro.", 1, molte),
            ("il giorno e il mese di una fonte non sono percentuali", "Copre il 25% o il 75%, forse il 12%.", 3, fonte("Aggiornato al 25/12/2026, prima del 25 dicembre.", "Vista il 25.12.2026 e il 2026-12-25.")),
            ("un anno non e' un prezzo", "Costa 2.000 euro, o 2.030 euro.", 2, fonte("Le regole del 2026, valide dal gennaio 2026.")),
            ("ma un prezzo senza il punto si'", "Costa 2.026 euro.", 0, fonte("Il prezzo: 2026 €.")), ("anche con l'euro davanti", "Costa 2.026 euro.", 0, fonte("Il prezzo: € 2026.")),
            ("quello che manca a cento si fa da una percentuale", "Trattieni il 74%.", 0, fonte("La ritenuta e' del 26%.")), ("anche scritta a parole", "Trattieni il 74%.", 0, fonte("La ritenuta e' del 26 per cento.")),
            ("non da un numero qualunque", "Risparmi il 74%.", 1, fonte("Servono 26 giorni.")), ("e non vale per i soldi", "Ti restano 74 euro.", 1, fonte("La ritenuta e' del 26%.")),
            ("le cifre della fonte passano tutte", "Copre il 65%, fino a 15.000 €, cioè da 7.500 a 12.000 euro.", 0, fonte("Copre il 65% della spesa.", "Fino a 15.000 €.", "Da 7.500 a 12000 €."))):
        chk(nome, di_nessuno(frase, fonti) == attesi, a_fondo._inventati(frase, a_fondo._si_possono_scrivere("", fonti, 2200)))
    chk("quello che guadagna l'utente non e' un anno", di_nessuno("Con 2.030 euro al mese ci stai dentro.", [], "La domanda dell'utente: guadagno 2030 al mese, ci sto dentro?") == 0)
    chk("la risposta con dentro una data coi punti non rompe niente", di_nessuno("Vale fino al 31.12.2026, versione 3.5.1, e costa 90 euro.", fonte("Costa 90 euro.")) == 0
        and a_fondo._non_trovate("Vale fino al 31.12.2026 [1].", fonte("Niente."), "90") == ["«31.12.2026» in «Vale fino al 31.12.2026 [1].»"], a_fondo._non_trovate("Vale fino al 31.12.2026 [1].", fonte("Niente."), "90"))


async def la_domanda():
    print("--- la domanda ragionata")
    conv = storage.crea_conversazione("capo", None)["id"]
    async def fai(**liste):
        IN_GARA.clear()
        for nome, valori in liste.items():
            globals()[nome][:] = valori
        id = await nuovo(conv)
        await a_fondo.comincia("capo", id, conv)
        o = await fino_a("capo", id, "tenuto", "errore")
        chk("  finita", o["stato"] == "tenuto" and not any(globals()[n] for n in liste), (o, {n: len(globals()[n]) for n in liste}))
        return storage.messaggi_per_ai(conv)[-1]["content"]
    m = await fai(STESURE=[FONDO + "In un anno l'investimento rende {{18000 * 0.04 * 0.74}} € netti, cioè {{18 000 × 0,04}} no.", FONDO + "In un anno rende {{18000 * 0.04 * 0.74}} € netti, il {{0.04*0.74*100}}% [conti]."])
    chk("le formule le risolve il codice; se una non torna, la stesura si rifa'", "rende 533 € netti, il 2,96%." in m, m[-200:])
    chk("chi controlla vede le formule coi risultati", "18000 * 0.04 * 0.74 = 533" in passo("Controlli una risposta")[2], passo("Controlli una risposta")[2][-500:])
    m = await fai(STESURE=[FONDO + "Così guadagni 9.876 € in più.", FONDO + "Così resti pari."])
    chk("un numero che non ha nessuno: si riscrive, dicendo quale", "9.876" not in m and "«9.876 €»" in passo("Sei Jack. L'utente")[2] and "pari" in m, m[-200:])
    m = await fai(CONTROLLI=[{"correzioni": [], "rifare": "La conclusione dice investire, ma i conti danno più soldi riducendo il debito."}, {"correzioni": [["una riserva", "una riserva di tre mesi"]], "rifare": ""}])
    chk("conclusione al contrario dei numeri: si riscrive da capo una volta", "La conclusione dice investire" in passo("Sei Jack. L'utente")[2] and "riserva di tre mesi" in m, m[:200])
    m = await fai(CONTROLLI=[{"rifare": "Manca il confronto con la rata, che cambia la conclusione."}, {"rifare": "Manca ancora una cosa, secondo me andrebbe rifatta."}])
    chk("due volte no: se no non finisce mai", len([g for g in IN_GARA if "L'utente ha già avuto" in g[4]]) == 2)
    m = await fai(DATI=[{"schema": "debito", "dati": {"soldi": [18000, "domanda"], "tasso": [0.031, ""]}}, I_DATI])
    chk("se manca un dato si richiede, dicendo quale", "Ma manca: debito (debito che resta); anni" in passo("Prepari i dati")[2] and "25.805 €" in passo("Sei Jack. L'utente")[2], passo("Prepari i dati")[2][-300:])
    m = await fai(DATI=[{"schema": ""}], STESURE=[FONDO.replace("3.600", "18.000")])
    chk("nessuno schema: si scrive senza conti", "I CONTI, già fatti" not in passo("Sei Jack. L'utente")[2])
    m = await fai(DATI=[RuntimeError("giu'")], PIANI=[RuntimeError("giu'")], CONTROLLI=[RuntimeError("giu'")], STESURE=[FONDO.replace("3.600", "18.000") + "Fine."])
    chk("i passi di servizio che cadono non fermano niente", m.startswith("Estingui") and m.endswith("Fine."), m[:100])
    d = a_fondo._inventati
    noti = a_fondo._dati("tassi al 4% lordo, ritenuta 26%, bollo 0,20%, 20.000 euro, 1.998,40 al mese, 0.031")
    for frase, attesi in (("Guadagni 394 euro.", 1), ("Trattieni il 74% e paghi lo 0,2% su 20.000 €.", 0), ("Spendi circa 2.000 euro al mese, il 3,1%.", 0), ("Con 1.998 € al mese spendi 23.980 € l'anno.", 0), ("Il 100% di niente, nel 2026, per 12 mesi.", 0), ("Costa 35 € e rende il 12%.", 2),
                          ("Prendiamo 10.000 € di spesa.", 0), ("Costa tra 8.000 € e 15.000 €.", 2),
                          ("Per una pompa da 12.000 euro installata ne tornano 6.000.", 0), ("Per una casa grande la pompa costa 12.000 euro.", 1), ("Per una pompa da 12.345 euro ne tornano 6.000.", 1),
                          ("## Esempio di conto\n\nSpendi 12.000 euro.\n\n## I prezzi\n\nCosta 13.000 euro.", 1)):
        chk(f"«{frase}» → {attesi} di nessuno", len(d(frase, noti)) == attesi, d(frase, noti))
    lungo = "Una frase che resta dov'è, senza cifre e lunga quanto basta per contare. " * 7
    s = a_fondo._senza_inventati(f"{lungo}\n\n## Esempio di conto\n\nSu 12.000 euro il 4% fa 480 euro.\n\n## I prezzi\n\nCosta 13.000 euro. Si paga dopo.", noti | {"480"})
    chk("in una ricerca il conto d'esempio resta, la cifra di nessuno se ne va con la sua frase", "Su 12.000 euro" in s and "13.000" not in s and s.endswith("Si paga dopo."), s[-160:])
    t = a_fondo._coi_link("Le guide (gse.it [1]) dicono 5% [dati calcolati]. La legge ( [1] ) vale. Caro [Nome], vedi [qui](https://a.it).", [{"titolo": "x", "url": "https://www.gse.it/b", "passi": []}])[0]
    chk("il sito detto una volta sola, niente «[dati calcolati]»", t == "Le guide ([gse.it](https://www.gse.it/b)) dicono 5%. La legge ([gse.it](https://www.gse.it/b)) vale. Caro [Nome], vedi [qui](https://a.it).", t)


async def il_tetto():
    print("--- quanto puo' costare")
    async def dentro():
        conto = crediti.a_carico_del_prezzo("ugo", credito.tetto("domanda"))
        prima = crediti.claude_permesso()
        await crediti.inizia("ugo")
        chk("chi comincia un messaggio non cambia il conto del prezzo", crediti.chi_scrive() is conto and prima)
        await crediti.addebita_dollari(0.05)
        a_meta = crediti.claude_permesso()
        await crediti.addebita_dollari(0.09)
        chk("sotto il tetto il cervello migliore, oltre quelli gratuiti", a_meta and not crediti.claude_permesso() and abs(conto["costato"] - 0.14) < 1e-9, conto)
    await asyncio.create_task(dentro())

    async def in_una_risposta():
        conto = crediti.a_carico_del_prezzo("ugo", 1.0)
        chk("il tetto vale dentro la risposta: non puo' essere piu' lunga di quello che resta", crediti.crediti_liberi(in_fondo=True) == 1150)
        prima = crediti.riserva_claude(massimo=900)
        chk("due insieme non lo passano", prima == 900 and crediti.riserva_claude(massimo=900) is None)
        crediti.libera_claude(prima)
        conto["costato"] = 0.9
        chk("e conta quello gia' speso", crediti.crediti_liberi(in_fondo=True) == 250 and crediti.riserva_claude(massimo=300) is None and crediti.riserva_claude(massimo=200) == 200)
        chk("tetto finito: modelli gratuiti da subito", crediti.a_carico_del_prezzo("ugo", 0.0)["claude"] is False)
    await asyncio.create_task(in_una_risposta())
    chk("il tetto sta sempre sotto quello che resta del prezzo", all(credito.tetto(t) <= credito.LISTINO[t] / 100 * 0.6 + 1e-9 for t in credito.LISTINO) and round(credito.tetto("domanda"), 2) == 0.12)


async def tutto():
    quando()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://jack.localhost") as web:
        conv, id = await dalla_chat(web)
        await il_lavoro(web, conv, id)
        await storti(web)
        await la_domanda()
        await la_ricerca(web)
        await il_tetto()
        web.cookies.clear()
        chk("senza entrare: niente", (await web.get(f"/api/opere/{id}?tipo=domanda")).status_code == 401)
        print("--- l'account che se ne va")
        opere.elimina_tutte("capo")
        chk("via anche questi", a_fondo.leggi("capo", id) is None)

asyncio.run(tutto())
print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
