"""Il controllo dei progetti (app/progetti_controllo.py): un avviso passa solo con la prova, il conto rifatto e le date vere."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="", MISTRAL_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", PIANI_ASSEGNATI="", ANTHROPIC_API_KEY="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", SITE_URL="https://jack.prova")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import json
from datetime import date
from app import progetti_controllo as pc

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

# --- numeri e date
chk("numeri all'italiana", pc.numeri("7.800 €, 1.250,50 e 3,5") == {7800.0, 1250.5, 3.5}, pc.numeri("7.800 €, 1.250,50 e 3,5"))
chk("numeri all'inglese", {1400.0, 1250.5} <= pc.numeri("$1,400 and 1,250.50"), pc.numeri("$1,400 and 1,250.50"))
chk("quantità e prezzo vicini", {2.0, 300.0} <= pc.numeri("2 300"), pc.numeri("2 300"))
for t, v in (("il 14 marzo 2027", (14, 3, 2027)), ("14/03/2027", (14, 3, 2027)), ("14.3.27", (14, 3, 2027)), ("2027-03-14", (14, 3, 2027)), ("entro il 1° aprile", (1, 4, None)),
             ("March 14, 2027", (14, 3, 2027)), ("14 de marzo de 2027", (14, 3, 2027)), ("dal 14 al 20 marzo", (20, 3, None)), ("dal 14 al 20 marzo", (14, 3, None))):
    chk(f"data «{t}» {v}", v in pc.date_in(t), pc.date_in(t))

OGGI = date(2026, 12, 24)
PREV = """[Pagina 1]
PREVENTIVO n. 12 - Edil Verdolini
Demolizione bagno  1.200 €
[Pagina 2]
Piastrelle posate  2.300,00 €
Impianto idraulico € 3.100
TOTALE 7.600 €
Inizio lavori: 11 gennaio 2027
"""
def fonti(**altre):
    f = {"F1": pc.Fonte("F1", "Preventivo.pdf", PREV, "file"), "F2": pc.Fonte("F2", "Ordine piastrelle.pdf", "Consegna piastrelle prevista: 25/01/2027\nPagamento entro il 10 dicembre 2026", "file"),
         "C1": pc.Fonte("C1", "Bagno", "Ho al massimo 7.000 euro per tutto", "chat")}
    return {**f, **altre}
def P(f, t): return {"fonte": f, "frase": t}
def conto(**k):
    x = {"tipo": "conto", "titolo": "Il totale del preventivo è sbagliato", "spiega": "Le voci sommate non fanno il totale scritto.",
         "prove": [P("F1", "Demolizione bagno 1.200 €"), P("F1", "Piastrelle posate 2.300,00 €"), P("F1", "Impianto idraulico € 3.100"), P("F1", "TOTALE 7.600 €")],
         "conto": {"voci": [1200, 2300, 3100], "contro": 7600, "segno": "!="}}
    x.update(k); return x
def giudica(x, f=None, tutti=True): return pc.controlla_uno(x, f or fonti(), OGGI, tutti)

y = giudica(conto())
chk("il totale sbagliato si vede", y and y["conto"]["scritto"] == "1.200 + 2.300 + 3.100 = 6.600" and y["conto"]["contro"] == "7.600" and y["conto"]["scarto"] == "1.000" and not y["conto"]["piu"], y)
chk("la prova è com'è scritta nel file, con la pagina", y and y["prove"][1] == {"da": "Preventivo.pdf", "che": "file", "testo": "Piastrelle posate 2.300,00 €", "pagina": 2}, y and y["prove"])
chk("lo stesso problema detto con altre parole è lo stesso", giudica(conto(titolo="Il totale non torna di mille euro"))["id"] == y["id"])
chk("se il conto torna, niente", giudica(conto(conto={"voci": [1200, 2300, 3100], "contro": 6600, "segno": "!="})) is None)
chk("un numero che non è nelle prove, niente", giudica(conto(conto={"voci": [1200, 2300, 3500], "contro": 7600, "segno": "!="})) is None)
chk("una frase inventata non è una prova", giudica(conto(prove=[P("F1", "Demolizione completa 9.999 €")])) is None)
chk("una fonte che non esiste", giudica(conto(prove=[P("F9", "TOTALE 7.600 €")])) is None)
chk("un numero inventato nel titolo", giudica(conto(titolo="Il preventivo è gonfiato di 5.400 euro")) is None)
x = giudica(conto(spiega="Pagheresti 5.400 euro in più."))
chk("un numero inventato nella spiegazione: resta solo il titolo", x and x["spiega"] == "", x)
x = giudica(conto(titolo="Superi il tuo limite", spiega="", prove=[P("F1", "TOTALE 7.600 €"), P("C1", "al massimo 7.000 euro")], conto={"voci": [7600], "contro": 7000, "segno": ">"}))
chk("oltre il limite detto in chat", x and x["conto"]["scarto"] == "600" and x["conto"]["piu"], x)
chk("sotto il limite non è un problema", giudica(conto(prove=[P("F1", "TOTALE 7.600 €"), P("C1", "al massimo 7.000 euro")], conto={"voci": [7000], "contro": 7600, "segno": ">"})) is None)
f = fonti(F3=pc.Fonte("F3", "Fattura", "3 sedie a 120 € l'una\nIVA 22% su 1.000 €\nTotale 1.300 €\nImponibile 1.000 €", "file"))
x = giudica(conto(prove=[P("F3", "IVA 22% su 1.000 €"), P("F3", "Totale 1.300 €"), P("F3", "Imponibile 1.000 €")], conto={"voci": [1000, ["22%", 1000]], "contro": 1300, "segno": "!="}), f)
chk("l'IVA in percentuale", x and x["conto"]["scritto"] == "1.000 + 22% di 1.000 = 1.220", x)
for storto in ({"voci": "x"}, {"voci": [], "contro": 1}, None, {"voci": [[1, 2, 3]], "contro": 7600, "segno": "!="}, {"voci": [True], "contro": 7600, "segno": ">"}):
    chk(f"conto storto {storto}", giudica(conto(conto=storto)) is None)

D = {"tipo": "data", "titolo": "Le piastrelle arrivano a lavori già iniziati", "spiega": "La squadra resterebbe ferma.",
     "prove": [P("F2", "Consegna piastrelle prevista: 25/01/2027"), P("F1", "Inizio lavori: 11 gennaio 2027")], "date": {"pronta": "2027-01-25", "serve": "2027-01-11"}}
x = giudica(D); chk("date che si scontrano", x and x["tipo"] == "data", x)
chk("date in ordine: non un errore sicuro, solo un dubbio da rileggere", (giudica({**D, "date": {"pronta": "2027-01-11", "serve": "2027-01-25"}}) or {}).get("dubbio") is True)
chk("una data che non è scritta: niente", giudica({**D, "date": {"pronta": "2027-01-26", "serve": "2027-01-11"}}) is None)
S = {"tipo": "data", "titolo": "Il pagamento è scaduto", "spiega": "", "prove": [P("F2", "Pagamento entro il 10 dicembre 2026")], "date": {"scade": "2026-12-10"}}
chk("una scadenza passata", giudica(S) is not None)
chk("una scadenza che deve ancora venire: niente", pc.controlla_uno(S, fonti(), date(2026, 12, 1)) is None)

M = {"tipo": "manca", "titolo": "Manca chi fa l'impianto elettrico", "spiega": "", "prove": [P("F1", "Impianto idraulico € 3.100")], "cerca": ["elettricista", "impianto elettrico"]}
chk("manca davvero", giudica(M) is not None)
chk("c'è già in un file: non manca", giudica(M, fonti(F4=pc.Fonte("F4", "Note", "sentito l'elettricista martedì", "file"))) is None)
chk("se non ha letto tutto non dice che manca", giudica(M, tutti=False) is None)
chk("manca senza parole da cercare: niente", giudica({**M, "cerca": []}) is None)
C = {"tipo": "scontro", "titolo": "Due totali diversi per lo stesso lavoro", "spiega": "", "prove": [P("F1", "TOTALE 7.600 €")]}
chk("uno scontro vuole due frasi", giudica(C) is None)
R = {"tipo": "rischio", "titolo": "Nessuna data di fine lavori", "spiega": "", "prove": [P("F1", "Inizio lavori: 11 gennaio 2027")]}
chk("un rischio è sempre un dubbio", giudica(R)["dubbio"] is True)
foto = fonti(F1=pc.Fonte("F1", "Preventivo.jpg", PREV, "file", foto=True))
chk("letto da una foto: è un dubbio", giudica(conto(), foto)["dubbio"] is True and y["dubbio"] is False)
for storto in (None, "x", {}, {"tipo": "boh", "titolo": "ciao ciao"}, {**R, "titolo": "x"}, {**R, "prove": "x"}, {**R, "prove": [None, 3, {"fonte": 1, "frase": None}]}):
    chk(f"avviso storto {str(storto)[:50]}", giudica(storto) is None)

# --- detto al contrario: il limite superato davvero passa come dubbio e senza spiegazione; sotto al limite no
D = lambda a, b, frasi=2: {"tipo": "data", "titolo": "Due giorni diversi", "spiega": "", "prove": [P("F1", "Inizio lavori: 11 gennaio 2027"), P("F2", "Consegna: 27 gennaio 2027")][:frasi], "date": {"pronta": a, "serve": b}}
F2 = pc.Fonte("F2", "Ordine.txt", "Consegna: 27 gennaio 2027", "file")
z = giudica(D("2027-01-11", "2027-01-27"), fonti(F2=F2)); chk("due date al contrario: un dubbio", z and z["dubbio"] is True, z)
chk("lo stesso giorno: niente", giudica(D("2027-01-11", "2027-01-11"), fonti(F2=F2)) is None)
chk("date al contrario con una prova sola: niente", giudica(D("2027-01-11", "2027-01-27", 1), fonti(F2=F2)) is None)
g = pc._conto({"voci": [100, 50], "contro": 120, "segno": "<"}, {100.0, 50.0, 120.0}); chk("segno al contrario: vale il conto", g and g["girato"] and g["scarto"] == 30, g)
chk("sotto al limite ma detto sopra: niente", pc._conto({"voci": [50, 50], "contro": 120, "segno": ">"}, {50.0, 120.0}) is None)

# --- i totali sommati dal codice
def tot(testo): return [(t["conto"]["scritto"], t["conto"]["contro"]) for t in pc.totali([pc.Fonte("F1", "P.pdf", testo, "file")])]
t = pc.totali(list(fonti().values()))
chk("totale sbagliato trovato senza AI, stesso id dell'AI", len(t) == 1 and t[0]["id"] == y["id"] and t[0]["titolo"] == "Il totale di «Preventivo.pdf» non torna", t)
chk("totale giusto: niente", tot("A 1.000 €\nB 500 €\nTotale 1.500 €") == [])
chk("imponibile, IVA e totale giusti: niente", tot("A 1.000 €\nB 500 €\nImponibile 1.500 €\nIVA 22% 330 €\nTotale 1.830 €") == [])
chk("IVA sommata male", tot("A 1.000 €\nB 500 €\nImponibile 1.500 €\nIVA 22% 330 €\nTotale 1.930 €") == [("1.500 + 330 = 1.830", "1.930")], tot("A 1.000 €\nB 500 €\nImponibile 1.500 €\nIVA 22% 330 €\nTotale 1.930 €"))
chk("righe senza soldi non contano", tot("Durata 15\nA 1.000 €\nTelefono 0299887766\nB 500 €\nTotale 1.500 €") == [])

# --- la scheda
s, r = pc.pulisci_scheda({"cosa": "Rifai il bagno con 7.000 euro. Hai già speso 4.444 euro.", "tappe": [{"nome": "Preventivi", "fatta": True}, {"nome": "Lavori", "fatta": "no"}, {"nome": "Fine"}, 3],
                          "prossimo": "Scegliere le piastrelle.", "ricordi": [{"testo": "Al massimo 7.000 euro", "frase": "Ho al massimo 7.000 euro"}, {"testo": "Vuole il blu", "frase": "mi piace il blu"},
                                                                          {"testo": "Limite: 9.000 euro", "frase": "Ho al massimo 7.000 euro"}]}, list(fonti().values()))
chk("scheda: via la frase col numero inventato", s and s["cosa"] == "Rifai il bagno con 7.000 euro.", s)
chk("scheda: tappe e prossimo passo", s and [t["fatta"] for t in s["tappe"]] == [True, False, False] and s["prossimo"] == "Scegliere le piastrelle", s)
chk("ricordi: solo quelli detti davvero", r == ["Al massimo 7.000 euro"], r)
chk("scheda vuota", pc.pulisci_scheda(None, []) == (None, []) and pc.pulisci_scheda({"cosa": 3}, []) == (None, []))

# --- la risposta dell'AI col nome dell'elenco scritto male: gli avvisi non si perdono, e senza elenco non si dice «Tutto torna»
import asyncio
def giro(prima, dopo):
    risposte = iter((prima, prima, dopo))
    async def finta(*a, **k): return next(risposte), "super"
    vero, pc._chiedi = pc._chiedi, finta
    try: return asyncio.run(pc.trova(list(fonti().values()), "", "", True, date(2026, 12, 24)))
    finally: pc._chiedi = vero
SI = [{"n": 1, "voto": "si"}, {"n": 2, "voto": "si"}]
chk("elenchi col nome sbagliato", len(giro({"probleme": [R]}, {"voto": SI}) or []) == 2, giro({"probleme": [R]}, {"voto": SI}))
chk("nessun elenco: controllo non fatto", giro({"testo": "tutto a posto"}, {}) is None and giro({"problemi": [R]}, {"ok": True}) is None)
# --- visto giusto ma messo nella casella sbagliata; frase attribuita al file sbagliato
F3 = pc.Fonte("F3", "Programma.txt", "Iscrizioni aperte fino al 18 dicembre 2026. Obbligatorio il capitolo 19. Capienza massima 80 persone", "file")
sc = {"tipo": "conto", "titolo": "Iscrizioni chiuse", "spiega": "", "prove": [P("F1", "Iscrizioni aperte fino al 18 dicembre 2026")], "date": {"scade": "2026-12-18"}}
z = giudica(sc, fonti(F3=F3)); chk("scadenza passata scritta come conto, citata dal file sbagliato", z and z["tipo"] == "data" and z["prove"][0]["da"] == "Programma.txt", z)
M = {"tipo": "manca", "titolo": "Il capitolo 19 non è nel piano", "spiega": "", "prove": [P("F3", "Obbligatorio il capitolo 19")], "cerca": ["capitolo"]}
z = giudica(M, fonti(F3=F3)); chk("«manca» ma se ne parla: rischio da confermare", z and z["tipo"] == "rischio" and z["dubbio"], z)
def voto(v):
    risposte = iter(({"problemi": [M]}, {"problemi": []}, {"voti": [{"n": 1, "voto": v}]}))
    async def finta(*a, **k): return next(risposte), "super"
    vero, pc._chiedi = pc._chiedi, finta
    try: return asyncio.run(pc.trova([F3], "", "", True, date(2026, 12, 24)))
    finally: pc._chiedi = vero
chk("quello da confermare passa solo col sì", len(voto("si")) == 1 and voto("forse") == [] and "debole" not in voto("si")[0])
chk("lingua sbagliata", pc._altra_lingua({"cosa": "Stai organizzando il viaggio, i voli sono pagati e hai ancora gli alberghi"}, "en") and not pc._altra_lingua({"cosa": "You are planning a trip and the flights are paid"}, "en")
    and pc._altra_lingua({"cosa": "You are planning a trip and the flights are paid"}, "it") and not pc._altra_lingua({"cosa": "Stai organizzando il viaggio"}, "it"))
chk("«ieri» nel titolo o una data che non c'e'", giudica({**sc, "titolo": "Iscrizione scaduta ieri"}, fonti(F3=F3)) is None and giudica({**sc, "titolo": "Scaduta il 23 dicembre 2026"}, fonti(F3=F3)) is None)
s, _ = pc.pulisci_scheda({"cosa": "Prepari l'esame. L'iscrizione è scaduta ieri, il 23 dicembre 2026. Chiudeva il 18 dicembre 2026.", "prossimo": "Iscriversi entro domani"}, [F3])
chk("scheda senza date inventate", s["cosa"] == "Prepari l'esame. Chiudeva il 18 dicembre 2026." and s["prossimo"] == "", s)
def due(a, b):
    risposte = iter((a, b, {"voti": [{"n": n, "voto": "si"} for n in range(1, 9)]}))
    async def finta(*x, **k): return next(risposte), "super"
    vero, pc._chiedi = pc._chiedi, finta
    try: return asyncio.run(pc.trova([F3], "", "", True, date(2026, 12, 24)))
    finally: pc._chiedi = vero
chk("due giri: uniti, senza doppioni", len(due({"problemi": [M]}, {"problemi": [M, sc]})) == 2)
chk("un giro senza risposta: vale l'altro; nessuno: controllo non fatto", len(due(None, {"problemi": [M]})) == 1 and due(None, None) is None)
T = pc.Fonte("T", "Hotels.txt", "Tokyo hotel: check-in March 3, 2027, $620\nIscrizioni fino al 18 dicembre 2026", "file")
chk("citazione coi puntini: la riga vera", pc._coi_puntini(T, "Tokyo hotel: ... $620") == "Tokyo hotel: check-in March 3, 2027, $620" and pc._coi_puntini(T, "$620 ... Tokyo hotel") == "" and pc._coi_puntini(T, "Kyoto hotel ... $620") == "")
chk("date già passate dette dal codice", "18/12/2026" in pc.date_passate([T], date(2026, 12, 24)) and "2027" not in pc.date_passate([T], date(2026, 12, 24)))
chk("un conto col risultato tra le voci non vale", pc._conto({"voci": [24, 18], "contro": 24, "segno": "!="}, {24.0, 18.0}) is None)
print("TUTTO OK" if ok else "CI SONO ERRORI"); sys.exit(0 if ok else 1)
