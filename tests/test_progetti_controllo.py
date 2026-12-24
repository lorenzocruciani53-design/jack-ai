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

chk("«manca» senza una frase che dica che serve: è un consiglio, via", giudica({"tipo": "manca", "titolo": "Manca chi fa l'impianto elettrico", "spiega": "", "prove": [P("F1", "Impianto idraulico € 3.100")], "cerca": ["elettricista", "impianto elettrico"]}) is None)
SENZA = fonti(F1=pc.Fonte("F1", "Preventivo.pdf", PREV + "Impianto elettrico escluso\n", "file"))
M = {"tipo": "manca", "titolo": "Manca chi fa l'impianto elettrico", "spiega": "", "prove": [P("F1", "Impianto elettrico escluso")], "cerca": ["elettricista", "impianto elettrico"]}
chk("manca davvero", giudica(M, SENZA) is not None)
chk("c'è già in un file: non manca", giudica(M, {**SENZA, "F4": pc.Fonte("F4", "Note", "sentito l'elettricista martedì", "file")}) is None)
chk("se non ha letto tutto non dice che manca", giudica(M, SENZA, tutti=False) is None)
chk("manca senza parole da cercare: niente", giudica({**M, "cerca": []}, SENZA) is None)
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
z = giudica(D("2027-01-11", "2027-01-11"), fonti(F2=F2))
chk("lo stesso giorno: non è un ritardo, può essere un orario; decide chi rilegge", z and z["tipo"] == "scontro", z)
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
def voto(v, poi="no"):
    risposte = iter(({"problemi": [M]}, {"problemi": []}, {"voti": [{"n": 1, "voto": v}]}, {"voti": [{"n": 1, "voto": poi}]}))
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
print([voto("forse"), voto("forse", "si")])
chk("un «forse» non provato: seconda opinione, e resta «da verificare»", voto("forse") == [] and len(voto("forse", "si")) == 1 and voto("forse", "si")[0]["dubbio"])
T1, T2 = pc.Fonte("F1", "Campo.txt", "Prenotazione campo: 8 maggio 2027, dalle 9 alle 13\nCosto 50 € l'ora, 4 ore: 250 €", "file"), pc.Fonte("F2", "Volantino.txt", "Torneo, 8 maggio 2027\nfinale ore 15", "file")
z = giudica({"tipo": "data", "titolo": "La finale è dopo la fine della prenotazione", "spiega": "Il campo è libero fino alle 13.", "prove": [{"fonte": "F1", "frase": "dalle 9 alle 13"}, {"fonte": "F2", "frase": "finale ore 15"}],
             "date": {"pronta": "2027-05-08", "serve": "2027-05-08"}}, {"F1": T1, "F2": T2})
chk("torneo: l'orario non si butta", z and z["tipo"] == "scontro" and len(z["prove"]) == 2, z)
# --- i lavori gia' pronti: niente numeri, date o indirizzi inventati, niente da riempire, nessun impegno preso
from app import progetti_pronti as pp
A = {"id": "a1", "titolo": "Il totale non torna", "spiega": "", "tipo": "conto", "dubbio": False, "conto": {"scritto": "1.200 + 2.300 = 3.500", "contro": "3.800", "scarto": "300"}, "prove": []}
FF = [pc.Fonte("F1", "Preventivo.pdf", "Edil Verdolini\nDemolizione 1.200 €\nPiastrelle 2.300 €\nTotale 3.800 €\nInizio 11 gennaio 2027\ninfo@verdolini.example", "file")]
def B(testo, **k): return pp.pulisci({"n": 1, "genere": "messaggio", "a": "Edil Verdolini", "oggetto": "Totale del preventivo", "testo": testo, **k}, A, FF)
BUONO = "Buongiorno, nel preventivo le voci sommate fanno 3.500 €, ma il totale indicato è 3.800 €. Potete verificare e mandarmi il preventivo corretto?\n\nGrazie, cordiali saluti"
chk("bozza buona: passa, con destinatario", B(BUONO) and B(BUONO)["a"] == "Edil Verdolini" and B(BUONO)["testo"].replace("\u00a0", " ") == BUONO, B(BUONO))
for che, t in {"una cifra inventata": BUONO.replace("3.500", "3.450"), "una data inventata": BUONO + " Rispondete entro il 15 gennaio 2027.", "spazi da riempire": BUONO + " [Il tuo nome]", "righe da riempire": BUONO + " Nome: ____",
               "un impegno preso": BUONO + " Ho già pagato l'acconto.", "un allegato che non c'è": BUONO + " In allegato trovate la copia.", "un indirizzo inventato": BUONO + " Scrivete a lia@altro.example", "troppo corta": "Ciao."}.items():
    chk(f"bozza con {che}: no", B(t) is None, B(t))
chk("indirizzo e data che ci sono: sì", B(BUONO + " Ho scritto a info@verdolini.example. I lavori iniziano l'11 gennaio 2027.") is not None)
chk("destinatario che non c'è: resta senza nome", B(BUONO, a="Geom. Bianchi")["a"] == "" and B(BUONO, genere="fax") is None)
# --- l'AI sbaglia il nome di una casella, non il problema
TT = {"F1": pc.Fonte("F1", "Regolamento", "La tesi va caricata entro il 26 febbraio 2027.", "file"), "F2": pc.Fonte("F2", "Scaletta", "Cap 4 conclusioni, consegna 12 marzo 2027", "file")}
W = {"tipo": "data", "titolo": "Le conclusioni arrivano dopo il caricamento", "spiega": "", "prove": [{"fonte": "F2", "frase": "consegna 12 marzo 2027"}, {"fonte": "F1", "frase": "caricata entro il 26 febbraio 2027"}]}
z = giudica({**W, "dates": {"pronta": "2027-03-12", "serve": "2027-02-26"}}, TT); chk("«dates» al posto di «date»: vale", z and z["tipo"] == "data" and not z["dubbio"], z)
z = giudica(W, TT); chk("date dimenticate: resta da verificare, non si butta", z and z["tipo"] == "rischio" and z["dubbio"], z)
C1 = pc.Fonte("C1", "Chat", "Ho 900 euro e affitto 400 euro, stampe 360 euro, siamo in 30", "chat")
K = {"tipo": "conto", "titolo": "Si supera il budget", "spiega": "", "prove": [{"fonte": "C1", "frase": x} for x in ("Ho 900 euro", "affitto 400 euro", "stampe 360 euro")]}
chk("il conto dice il contrario: via", giudica({**K, "conto": {"voci": [[1, 400], [1, 360]], "contro": 900, "segno": ">"}}, {"C1": C1}) is None)
chk("un conto che il codice non può rifare: via", giudica({**K, "conto": {"voci": [[1, 400], [1, 777]], "contro": 900, "segno": ">"}}, {"C1": C1}) is None)
c = pc.calendario([pc.Fonte("F1", "Noleggio", "Riconsegna venerdì 20 agosto 2027 ore 17", "file"), pc.Fonte("F2", "Traghetto", "Ritorno 20 agosto 2027 ore 18.00", "file")])
chk("due orari nello stesso giorno: la giornata si ricostruisce", "Giorni con più cose" in c and c.count("[F2]") == 2, c)
PA = {"F1": pc.Fonte("F1", "Listino", "Abbonamento 3 mesi 135 €\nAbbonamento 65 € al mese", "file"), "C1": pc.Fonte("C1", "Chat", "al massimo 50 euro al mese", "chat")}
def ab(frase, n): return {"tipo": "conto", "titolo": "L'abbonamento supera il limite", "spiega": "", "prove": [P("C1", "al massimo 50 euro al mese"), P("F1", frase)], "conto": {"voci": [[1, n]], "contro": 50, "segno": ">"}}
chk("tre mesi contro un mese: non si confrontano", giudica(ab("Abbonamento 3 mesi 135 €", 135), PA) is None)
chk("al mese contro al mese: sì", giudica(ab("Abbonamento 65 € al mese", 65), PA) is not None)
CL = {"F1": pc.Fonte("F1", "Ospedale", "Intervento il 22 marzo 2027. Esami del sangue: non più vecchi di 30 giorni", "file"), "F2": pc.Fonte("F2", "Prenotazioni", "Esami del sangue prenotati per il 4 febbraio 2027", "file")}
z = giudica({"tipo": "data", "titolo": "Gli esami del sangue rischiano di essere troppo vecchi", "spiega": "", "prove": [P("F1", "non più vecchi di 30 giorni"), P("F2", "prenotati per il 4 febbraio 2027")], "date": {"pronta": "2027-03-06", "serve": "2027-02-20"}}, CL)
chk("date calcolate dall'AI: solo un rischio da verificare", z and z["tipo"] == "rischio" and z["dubbio"], z)
TS = {"F1": pc.Fonte("F1", "Regolamento", "La tesi va caricata entro il 26 febbraio 2027.", "file"), "F2": pc.Fonte("F2", "Scaletta", "Cap 4 conclusioni, consegna 12 marzo 2027", "file")}
def ts(serve): return giudica({**W, "date": {"pronta": "2027-03-12", "serve": serve}}, TS)
z = ts("2027-02-16"); chk("data accorciata dall'AI: il ritardo si rifà con quella scritta", z and z["tipo"] == "data", z)
chk("una data lontana da quella scritta: niente", ts("2026-11-02") is None)
CU = {"F1": pc.Fonte("F1", "Mobilificio", "Composizione lineare 360 cm", "file"), "F2": pc.Fonte("F2", "Misure", "Parete lunga 342 cm (misurata due volte)", "file")}
def cu(voci, contro, segno=">"): return giudica({"tipo": "conto", "titolo": "Il mobile è più largo della parete", "spiega": "", "prove": [P("F1", "Composizione lineare 360 cm"), P("F2", "Parete lunga 342 cm")], "conto": {"voci": voci, "contro": contro, "segno": segno}}, CU)
z = cu([[1, 360], [1, 342]], 342); chk("il limite messo anche tra le voci: resta il confronto, da rileggere", z and z["conto"]["scritto"] == "360" and z["conto"]["contro"] == "342" and z["conto"]["scarto"] == "18" and z.get("debole"), z)
chk("e se ci sta, niente", cu([[1, 342], [1, 360]], 360) is None)
chk("per i totali la regola resta quella", cu([[1, 360], [1, 342]], 342, "!=") is None)
chk("«probleme» al posto di «problemi»", pc._elenco({"probleme": [{"tipo": "data"}]}, "problemi") == [{"tipo": "data"}] and pc._elenco({"scuse": "x"}, "problemi") is None and pc._elenco({"voti": []}, "voti") == [])
def dop(*voti):
    v = {"voti": [{"n": n, "voto": x, **({"di": di} if di else {})} for n, (x, di) in enumerate(voti, 1)]}
    return list(pc._senza_doppi(v, pc._voti(v)).values())
chk("un doppione cade se l'altro resta, prima o dopo", dop(("si", 0), ("doppio", 1)) == ["si", "no"] and dop(("doppio", 2), ("forse", 0)) == ["no", "forse"])
chk("se l'altro è stato scartato, decide la seconda opinione", dop(("no", 0), ("doppio", 1)) == ["no", "rivedi"])
chk("due che si indicano a vicenda: ne resta uno", dop(("doppio", 2), ("doppio", 1)) == ["rivedi", "no"])
chk("doppio di se stesso o di nessuno: si rivede", dop(("doppio", 1), ("doppio", 0)) == ["rivedi", "rivedi"])
print("TUTTO OK" if ok else "CI SONO ERRORI"); sys.exit(0 if ok else 1)
