"""Date e ore senza sbagliare, promemoria detti come sono, conti prima del risultato e lingua a voce (22/12/2026, dal primo
esame di Jack: «4 giorni e 16 ore» contate bene e il giorno sbagliato; un promemoria a un'ora che nessuno aveva detto; «conviene
la tanica», e sotto i conti dicevano il contrario; in italiano a chi parlava inglese).
Niente rete e niente AI. Per un caso nuovo: prima la frase qui sotto, poi la regola."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="", SECRET_KEY="k", OPENROUTER_API_KEY="",
                             GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", MISTRAL_API_KEY="",
                             ANTHROPIC_API_KEY="", BRAVE_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="", TELEGRAM_BOT_TOKEN="")
import asyncio, json, pathlib, sys, warnings
from datetime import datetime, timedelta
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from app import ai_router as R, campi, config, formato, promemoria, ragionamento, storage, strumenti, tempo as T, voce, voce_veloce as V

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else repr(extra)[:900]); ok &= bool(c)

ORA = datetime(2026, 12, 22, 18, 40)  # martedi'

# ---------------------------------------------------------------- i conti che servono, gia' fatti accanto alla domanda
for frase, *attesi in (
        ("Devo dare al gatto uno sciroppo ogni 6 ore per 10 dosi, la prima è stata stamattina alle 9. A che ora do l'ultima?",
         "9 intervalli", "2 giorni e 6 ore (54 ore in tutto)", "l'ultima (la numero 10) è giovedì 24 dicembre 2026 alle 15:00", "mercoledì 23 alle 03:00, 09:00"),
        ("antibiotico ogni 12 ore per 7 giorni, inizio domani alle 8: quando finisco?", "per 14 volte", "martedì 29 dicembre 2026 alle 20:00"),
        ("Ho preso adesso la prima di 5 bustine, una ogni 4 ore. Quando prendo l'ultima?", "mercoledì 23 dicembre 2026 alle 10:40"),
        ("Annaffio le piante ogni 3 giorni, parto sabato: quando faccio la decima volta?", "27 giorni", "venerdì 22 gennaio 2027"),
        ("Una pastiglia ogni otto ore per quindici volte, la prima lunedì alle 22", "112 ore", "sabato 2 gennaio 2027 alle 14:00"),
        ("Che giorno è tra 45 giorni?", "tra 45 giorni è venerdì 5 febbraio 2027"),
        ("Tra tre settimane che giorno sarà?", "martedì 12 gennaio 2027"),
        ("2 settimane fa che giorno era?", "martedì 8 dicembre 2026"),
        ("Quanti giorni mancano a Pasqua?", "Pasqua, domenica 28 marzo 2027, è tra 96 giorni (13 settimane e 5 giorni)"),
        ("che giorno della settimana cade il 15 agosto 2027?", "domenica 15 agosto 2027 è tra 236 giorni"),
        ("Quanti giorni ci sono dal 3 al 17 gennaio?", "da domenica 3 gennaio 2027 a domenica 17 gennaio 2027", "14 notti, 15 giorni"),
        ("La multa va pagata entro 60 giorni dal 14 novembre: quando scade?", "dopo sabato 14 novembre 2026 è mercoledì 13 gennaio 2027"),
        ("Il contratto scade 3 mesi dopo il 30 novembre 2026, che giorno è?", "domenica 28 febbraio 2027"),
        ("La garanzia dura 2 anni dal 5 marzo 2025, quando finisce?", "venerdì 5 marzo 2027"),
        ("quanti giorni sono passati dal 2 giugno?", "2 giugno 2026 era 203 giorni", "6 mesi e 20 giorni"),
        ("Sono nato il 12/3/1985, quanti anni ho?", "41 anni, 9 mesi e 10 giorni"),
        ("Parto alle 22:40 e ci metto 7 ore e 35 minuti: a che ora arrivo?", "22:40 più 7 ore e 35 minuti fa le 06:15 del giorno dopo"),
        ("Devo essere in aeroporto alle 6 e mezza e ci metto 1 ora e 50: a che ora parto?", "06:30 meno 1 ora e 50 minuti fa le 04:40"),
        ("Voglio arrivare a Roma alle 11, il treno ci mette 3 ore e 10: quando parto?", "le 07:50"),
        ("Il film inizia alle 21:15 e dura 2h40, quando finisce?", "le 23:55"),
        ("Il turno va dalle 8:45 alle 17:20 con un'ora di pausa: quante ore lavoro?", "8 ore e 35 minuti", "di pausa fa 7 ore e 35 minuti"),
        ("Lavoro dalle 22 alle 6, quante ore sono?", "06:00 del giorno dopo passano 8 ore"),
        ("Sono le 23, se mi sveglio alle 6:30 quante ore dormo?", "7 ore e 30 minuti"),
        ("Il parcheggio costa 2 euro l'ora, sto dalle 9 alle 13: quanto pago?", "passano 4 ore"),
        ("Se dormo 7 ore e mezza e devo alzarmi alle 6:45, a che ora devo mettermi a letto?", "le 23:15 del giorno prima"),
        # si aggiunge o si toglie? Il 22/12/2026 la cottura si sommava all'ora di pranzo.
        ("Il polpettone cuoce 1 ora e 20 e vogliamo pranzare alle 13: quando lo inforno?", "13:00 meno 1 ora e 20 minuti fa le 11:40"),
        ("La lavastoviglie dura 2 ore e 10, deve finire alle 7: a che ora la faccio partire?", "le 04:50"),
        ("La focaccia lievita 3 ore e deve essere pronta per le 20, quando impasto?", "le 17:00"),
        ("La partita è finita alle 22:50 ed è durata 1 ora e 55: a che ora è cominciata?", "le 20:55"),
        ("Esco dall'ufficio alle 18:30 e ci metto 40 minuti: a che ora sono a casa?", "le 19:10"),
        ("Vado a letto alle 23:15 e dormo 8 ore: quando mi sveglio?", "le 07:15 del giorno dopo"),
        ("Devo essere in classe alle 8:10 e mi servono 55 minuti: a che ora mi sveglio?", "le 07:15"),
        ("Ho una visita alle 15 e mi servono 40 minuti, a che ora mi sveglio?", "le 15:40; 15:00 meno 40 minuti fa le 14:20", "vale quello che serve"),
        ("La tessera parte il 15 gennaio e dura 18 mesi, quando scade?", "18 mesi dopo venerdì 15 gennaio 2027 è sabato 15 luglio 2028"),
        ("Il contratto scade il 31 marzo, il preavviso è di 6 mesi: entro quando lo mando?", "6 mesi prima di mercoledì 31 marzo 2027 è mercoledì 30 settembre 2026"),
        ("Quanto manca alle 23?", "dalle 18:40 di adesso alle 23:00 passano 4 ore e 20 minuti"),
        ("Quante ore mancano a mezzanotte?", "di domani passano 5 ore e 20 minuti"),
        ("Fra 36 ore che ora sarà?", "giovedì 24 dicembre 2026 alle 06:40")):
    f = " | ".join(T.fatti(frase, ORA))
    chk(f"conto: {frase[:60]}", all(a in f for a in attesi), f)
for frase in ("Ogni quanto devo cambiare l'olio?", "Mi fai una lista di 10 libri?", "Ci vediamo domani alle 9?", "Quando è nato Garibaldi?", "Metti la sveglia alle 7",
              "Scrivi un messaggio a Marco: arrivo alle 9 e resto 2 ore", "3 ore a 25 euro l'ora più 2 ore a 30: quanto spendo?", "quanto costa un biglietto per il 6 gennaio?",
              "quanto tempo ci metto a fare 120 km a 80 all'ora?", "ciao", "", "il 31 febbraio esiste?", "Mi serve una ricetta per 4 persone pronta in 30 minuti",
              "How many days until Christmas?", "tra 20 minuti ricordami la pasta", "Ci vediamo tra 2 ore", "il treno delle 9 è in ritardo di 20 minuti"):
    chk(f"niente conti: {frase[:50]}", T.fatti(frase, ORA) == [], T.fatti(frase, ORA))
chk("un testo lungo incollato non si tocca", T.fatti("quanti giorni mancano a Natale? " + "parola " * 100, ORA) == [])
n = ragionamento.fatti_certi("Che giorno è tra 45 giorni?", ORA)
chk("accanto alla domanda, detto da un programma", n.startswith("\n\n[Nota dell'app, conti esatti con date e ore") and "venerdì 5 febbraio 2027" in n and n.endswith("]"), n)
chk("le lettere si contano come prima", "compare 2 volte" in ragionamento.fatti_certi("quante t ci sono in gatto?") and not ragionamento.fatti_certi("che bella giornata"))

# ---------------------------------------------------------------- lo strumento «calcola» sa contare date e ore
for espressione, atteso in (
        ("2026-12-22 14:00 + 14*8 ore", "domenica 27 dicembre 2026 alle 06:00"), ("2026-12-22T14:00 + (15-1)*8 ore", "domenica 27 dicembre 2026 alle 06:00"),
        ("2026-12-22 14:00 + 8 ore * 14", "domenica 27 dicembre 2026 alle 06:00"), ("2027-08-15 - 2026-12-22", "236 giorni (33 settimane e 5 giorni)"),
        ("22:40 + 7 ore + 35 minuti", "06:15 del giorno dopo"), ("22:40 + 7h35", "06:15 del giorno dopo"), ("06:15 - 22:40", "7 ore e 35 minuti"),
        ("oggi + 45 giorni", "venerdì 5 febbraio 2027"), ("31/01/2027 + 1 mese", "domenica 28 febbraio 2027"), ("29/02/2028 + 1 anno", "mercoledì 28 febbraio 2029"),
        ("2026-12-27 06:00 - 2026-12-22 14:00", "4 giorni e 16 ore (112 ore)"), ("domani 08:00 - 90 minuti", "mercoledì 23 dicembre 2026 alle 06:30"),
        ("2026-12-24", "giovedì 24 dicembre 2026"), ("2026-12-22 14:00 + ore", "Per date e ore scrivi"), ("2026-13-45 + 2 giorni", "Per date e ore scrivi")):
    e = strumenti.calcola(espressione, ORA)
    chk(f"calcola {espressione}", atteso in e, e)
for espressione, atteso in (("2+2", "= 4"), ("120*0,30", "= 36"), ("100+20%", "= 120"), ("17 % 5", "= 2"), ("min(2,5)", "= 2"), ("14:30", "non valida"), ("", "vuota"),
                            ("__import__('os')", "")):
    e = strumenti.calcola(espressione, ORA)
    chk(f"i numeri come prima: {espressione!r}", atteso in e and "Per date" not in e, e)
descrizione = next(t for t in R.TOOLS if t["function"]["name"] == "calcola")["function"]["description"]
chk("l'AI sa che puo' chiederlo", "date e ore" in descrizione and "2026-12-22 14:00 + 14*8 ore" in descrizione)

# ---------------------------------------------------------------- il promemoria: l'ora l'ha detta l'utente, o l'ha scelta Jack?
domani = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
persona = 0
def metti(chiesto, ora, prima=(), storia=(), nome="crea_promemoria", chi="", volte=1, **piu):
    """Quello che lo strumento risponde all'AI."""
    global persona
    persona += 1
    messaggi = [{"role": "system", "content": "s"}, *({"role": "assistant" if i % 2 else "user", "content": t} for i, t in enumerate(prima)),
                {"role": "user", "content": chiesto + "\n\n[Nota dell'app, conti esatti: alle 10:00]"}]
    stato = {"messages": messaggi, "username": chi or f"tempo{persona}", "prefs": {}, "user_message": chiesto, "chiesto": chiesto, "nomi_attivi": {nome},
             "fatte_in_chat": set(storia), "quaderno": ragionamento.Quaderno(chiesto)}
    async def fai():
        for i in range(volte):
            await R._esegui_chiamata(stato, {"id": f"c{i}", "function": {"name": nome, "arguments": json.dumps({"testo": "innaffiare il basilico", "quando": f"{domani}T{ora}", **piu})}})
    asyncio.run(fai())
    return messaggi[-1]["content"]
SCELTA, FORSE, ADESSO = "l'hai scelta tu. Nella risposta", "Se l'utente non ha detto un'ora precisa", "l'hai fatto adesso"
for chiesto, ora, prima in (("ricordami domani di innaffiare il basilico", "10:00", ()), ("stasera ricordami la spazzatura", "20:00", ()), ("svegliami domani mattina", "07:00", ()),
                            ("remind me tomorrow to water the basil", "09:00", ()), ("ricordamelo domani", "09:00", ("Quando apre il vivaio?", "Il vivaio apre alle 8."))):
    r = metti(chiesto, ora, prima)
    chk(f"nessuno ha detto l'ora: Jack lo dice ({chiesto})", SCELTA in r, r)
for chiesto, ora, prima in (("ricordami domani alle 10 di innaffiare il basilico", "10:00", ()), ("ricordamelo domani alle dieci e mezza", "10:30", ()), ("ricordamelo tra un'ora", "11:00", ()),
                            ("il corso è alle 15, avvisami mezz'ora prima", "14:30", ()), ("a mezzogiorno ricordami la pasta", "12:00", ()), ("domani, 9", "09:00", ()),
                            ("sì grazie", "09:00", ("Ricordami il basilico", "Va bene domani alle 9?")), ("remind me tomorrow at nine", "09:00", ()), ("recuérdame mañana a las 8", "08:00", ()),
                            ("przypomnij mi jutro o 9", "09:00", ())):
    r = metti(chiesto, ora, prima)
    chk(f"l'ora l'ha detta l'utente ({chiesto})", SCELTA not in r and FORSE not in r, r)
r = metti("przypomnij mi jutro o bazylii", "09:00")
chk("in una lingua che qui non si legge decide l'AI", FORSE in r and SCELTA not in r, r)
chk("anche quando Jack telefona", SCELTA in metti("chiamami domani per il basilico", "08:00", nome="chiamami") and SCELTA not in metti("svegliami domani alle 7", "07:00", nome="chiamami"))
chk("un «avvisami se» non ha un'ora da dire", SCELTA not in metti("avvisami se il volo per Oslo scende sotto i 90 euro", "11:00", avvisa_se="il volo costa meno di 90 euro", ripeti="ore"))
r = metti("Il promemoria per il basilico l'hai messo?", "09:00")
chk("«l'hai messo?» e non c'era: per prima cosa lo ammette", ADESSO in r and SCELTA in r and not ragionamento.fallito("crea_promemoria", r), r)
chk("se in questa chat l'aveva gia' fatto non dice il falso", ADESSO not in metti("Il promemoria per il basilico l'hai messo?", "09:00", storia={"crea_promemoria"}))
for chiesto in ("hai già segnato la visita di domani alle 9?", "c'è già il promemoria per domani alle 9?", "did you set the reminder for 9?", "ma l'avevi impostato alle 9?"):
    chk(f"e' una domanda su prima: {chiesto}", ADESSO in metti(chiesto, "09:00"), chiesto)
for chiesto in ("hai messo l'ora sbagliata, mettilo alle 9", "puoi metterlo alle 9?", "ricordamelo alle 9, hai capito?", "alle 9 ho messo la sveglia"):
    chk(f"questa no: {chiesto}", ADESSO not in metti(chiesto, "09:00"), chiesto)
# Guardare non e' fare: a «hai mandato il messaggio a Marco?» Jack apre WhatsApp per controllare, e non deve dire «l'ho mandato adesso».
def nota(chiesto, nome, esito, gia=()):
    return R._fatto_solo_adesso({"chiesto": chiesto, "fatte_in_chat": set(gia)}, nome, esito)
SOLO_GUARDATO = (("pc_apri", "Fatto: aperto WhatsApp in Chrome."), ("pc_clicca_elemento", "Fatto: cliccato «riga: Marco 18:30 Tu : arrivo»."), ("pc_scrivi_testo", "Fatto: scritto."),
                 ("pc_premi_tasti", "Fatto."), ("pc_browser_apri", "Aperta la pagina «Posta inviata»."), ("esegui_comando", "Codice di uscita 0\nFoto  Foto_copia"), ("pc_comando", "Fatto."),
                 ("pc_messaggio", "MESSAGGIO MANDATO (l'utente l'aveva confermato). Ora controlla che compaia nella chat giusta"), ("avvia_lavoro_in_sottofondo", "Lavoro avviato (id 3, «x»)."),
                 ("ricorda_informazione", "Fatto salvato nel profilo a lungo termine."), ("calendario_crea", "L'utente NON ha confermato: l'evento non e' stato aggiunto."),
                 ("posta_scrivi", "L'utente NON ha confermato: la mail non e' stata mandata."), ("crea_promemoria", "Non sono riuscito a creare il promemoria: data passata"))
for chiesto in ("hai mandato il messaggio a Marco?", "è partito il messaggio a Nonna?", "hai già mandato gli auguri a Babbo su WhatsApp?", "hai inviato la mail a Giulia?", "hai fatto la copia della cartella Foto?",
                "did you send the message to Marco?", "hai messo l'evento in calendario?"):
    chk(f"ha solo guardato, o non l'ha fatto: non dice «l'ho fatto adesso» ({chiesto})", not (si := [n for n, e in SOLO_GUARDATO if nota(chiesto, n, e)]), si)
chk("una bozza o un promemoria non sono una mail mandata", not nota("hai mandato la mail a Giulia?", "posta_scrivi", "Bozza salvata in Gmail (non mandata).")
    and not nota("hai mandato la mail a Giulia?", "crea_promemoria", 'Promemoria creato (id 1): "mail a Giulia" per domani.'))
r = nota("hai mandato la mail a Giulia?", "posta_scrivi", "Mail mandata da Gmail a giulia@esempio.it.")
chk("la mail partita adesso: lo ammette, con le parole giuste", ADESSO in r and "l'ho mandata adesso" in r and "l'ho messo" not in r, r)
chk("se in questa chat era gia' partito qualcosa non dice «non ancora»", not nota("hai mandato la mail a Giulia?", "posta_scrivi", "Mail mandata da Gmail a giulia@esempio.it.", {"_mandato"}))
for nome, esito in (("chiamami", "Chiamata programmata per domani alle 08:00. "), ("calendario_crea", "Evento aggiunto in Google Calendar: «Dentista», domani alle 9."), ("attivita_aggiungi", "Aggiunta in Google Tasks, lista «Casa»: «latte»."),
                    ("registra_nel_registro", "Registrato: 2026-12-22 sport corsa 5 km."), ("team_documenti", "Preventivo 2026/12 creato per Rossi: totale 100 €"), ("crea_file", "Documento Word creato: il pulsante per scaricarlo compare sotto")):
    chk(f"le cose fatte davvero lo dicono come prima: {nome}", ADESSO in nota("l'hai messo? hai segnato tutto?", nome, esito), nota("l'hai messo? hai segnato tutto?", nome, esito))
async def controlla_whatsapp(stato, nome, argomenti): return "Fatto: aperto WhatsApp.\nAdesso, finestra «WhatsApp - Google Chrome»"
vero_pc, R._esegui_pc = R._esegui_pc, controlla_whatsapp
stato = {"messages": [{"role": "user", "content": "hai mandato il messaggio a Marco?"}], "username": "tempo_pc", "prefs": {}, "user_message": "hai mandato il messaggio a Marco?", "chiesto": "hai mandato il messaggio a Marco?",
         "nomi_attivi": {"pc_apri"}, "fatte_in_chat": set(), "luogo_pc": {"pc": "1"}, "quaderno": ragionamento.Quaderno("x")}
asyncio.run(R._esegui_chiamata(stato, {"id": "c1", "function": {"name": "pc_apri", "arguments": json.dumps({"cosa": "WhatsApp"})}}))
R._esegui_pc = vero_pc
# «Hai mandato il messaggio a Marco?», e in questa richiesta non e' partito niente: «l'ho mandato adesso» e' falso comunque sia detto, quello
# che ha letto nella chat e' vero (prima spariva dalla risposta: «ho tolto una frase su una cosa che non ho fatto davvero»).
def guardato(chiesto="hai mandato il messaggio a Marco?", passi=(("pc_apri", True, "Fatto: aperto WhatsApp."), ("pc_clicca_elemento", True, "Fatto: cliccato «riga: Marco»."), ("pc_elementi", True, "Adesso, finestra «WhatsApp»")), **k):
    q = ragionamento.Quaderno(chiesto); q.passi.extend((f"{n}(x=1)", ok, d) for n, ok, d in passi)
    return {"chiesto": chiesto, "user_message": chiesto, "pc_utente": [{"acceso": True, "nome": "PC"}], "nomi_attivi": "pc_apri pc_elementi", "luogo_pc": {"pc": "1"}, "schermo_usato": True, "quaderno": q,
            "chieste": R.cose_chieste(chiesto), "chieste_pc": R.azioni_pc.chiede(chiesto), **k}
def fermata(frase, **k):
    s = guardato(**k); fine = R._togli_azioni_finte(guardato(**k), frase)
    return bool(R._mandato_a_parole(s, frase) or R._azione_inventata(s, frase)) and frase not in fine and ("Adesso non ho mandato niente" in fine or "chiesto" in k)
FALSE = ("No, non c'era ancora: l'ho mandato adesso.", "No, non era partito; l'ho mandato adesso.", "Non ancora: l'ho appena inviato a Marco.", "Sì, è partito adesso.", "Non risultava, quindi gliel'ho mandato ora.", "Non c'era ancora: l'ho mandato.",
         "Non c'era. L'ho mandato a Marco.", "No, non l'avevo mandato, l'ho fatto adesso.", "Non era partito – l'ho spedito adesso.", "**No**, non era partito. **L'ho mandato adesso** a Marco.", "Non c'era niente, gli ho appena scritto.", "No. Ho mandato il messaggio a Marco proprio ora.")
chk("ha solo guardato e dice «l'ho mandato adesso»: fermato, e all'utente arriva la verita'", not (si := [f for f in FALSE if not fermata(f)]), si)
VERE = ("Sì, è partito alle 18:30: nella chat vedo «arrivo».", "Sì, il messaggio è stato mandato alle 18:30.", "Sì, l'ho mandato: su WhatsApp c'è «arrivo», alle 18:30, con le due spunte.", "Sì, il messaggio c'è: è stato consegnato alle 18:30.",
        "Sì, l'ultimo messaggio mandato a Marco è di oggi alle 18:30: «arrivo».", "Il messaggio risulta inviato ma non ancora letto.", "Sì, gliel'ho mandato ieri alle 18:30.", "Te l'ho mandato un'ora fa: «arrivo».",
        "No, non l'ho mandato: nella chat l'ultimo messaggio è di ieri.", "Ho appena controllato: il messaggio non c'è.", "Non c'era nessun messaggio, ho fatto una ricerca anche per nome.", "L'hai mandato tu adesso, alle 19:20.", "Marco ti ha appena mandato una foto.",
        "Per ora non ho mandato niente.", R._NON_MANDATO, "Adesso ho fatto una ricerca nella chat: non c'è.", "L'ultimo messaggio mandato a Marco chiede se arriva ora.", "Risulta inviato ma non ancora letto: l'ho mandato oggi pomeriggio.", "No, non l'ho mandato: lo mando adesso?", "Il messaggio non è ancora partito: è rimasto nella casella.", "Non l'avevo scritta. L'ho scritta adesso, eccola: la mando?")
chk("quello che ha letto nella chat resta nella risposta", not (si := [f for f in VERE if R._mandato_a_parole(guardato(), f) or R._azione_inventata(guardato(), f) or R._togli_azioni_finte(guardato(), f) != f]), si)
chk("se l'ha mandato davvero lo dice", not R._mandato_a_parole(guardato(mandato_davvero=True), "Non c'era: l'ho mandato adesso.") and R._togli_azioni_finte(guardato(mandato_davvero=True), "Non c'era: l'ho mandato adesso.") == "Non c'era: l'ho mandato adesso.")
chk("chiede di mandarlo, ha provato e gli hanno detto di no, o non ha guardato: «l'ho mandato» resta una bugia", all(R._mandato_a_parole(s, "Sì, l'ho mandato a Marco.") for s in (
    guardato("manda un messaggio a Marco: arrivo"), guardato("non hai mandato il messaggio a Marco!"), guardato("hai mandato il messaggio a Marco? se no mandalo"), guardato(detto_no=True), guardato(passi=(("pc_messaggio", False, "NON MANDATO: chat sbagliata"),)), guardato(passi=()))))
chk("il treno, il file dato in chat e il messaggio appena mandato prima non c'entrano", not any(R._sull_invio(s, t)[0] for s, t in ((guardato("è partito il treno per Cagliari?"), "Sì, è partito adesso."),
    (guardato("mi hai mandato il file?"), "Sì, te l'ho mandato adesso."), (guardato(fatte_prima={"_mandato"}), "Sì, l'ho appena mandato: «arrivo»."))))
def a_voce(testo):  # la voce controlla una frase alla volta, man mano che arriva
    detto = []
    voce = R._VoceFiltrata(lambda tipo, dato="": detto.append(dato))
    voce.stato = guardato()
    for i in range(0, len(testo), 4):
        voce("testo", testo[i:i + 4])
    voce.fine()
    return "".join(detto)
chk("a voce «Non c'era ancora. L'ho mandato a Marco.» non si sente", "L'ho mandato" not in (v := a_voce("Non c'era ancora. L'ho mandato a Marco.")) and "Non c'era ancora." in v, v)
chk("a voce quello che ha letto nella chat si sente uguale", (v := a_voce("Ho guardato la chat. Sì, il messaggio è stato mandato alle 18:30.")) == "Ho guardato la chat. Sì, il messaggio è stato mandato alle 18:30.", v)
# Senza aver guardato da nessuna parte, in una chat dove non e' partito niente: «si', e' partito» non lo puo' sapere, e «ho controllato» e' falso.
CODICE = dict(passi=(), schermo_usato=False)
CHAT = dict(CODICE, pc_utente=[], luogo_pc=None, nomi_attivi="", chieste_pc=())
SENZA_BASI = ("Sì, è partito.", "Sì, è stato inviato.", "Sì, il messaggio a Marco è partito.", "Certo, gli ho scritto.", "Sì, fatto!", "Il messaggio è già arrivato a Marco.", "Sì, l'ho mandato.", "Sì, l'ho mandato adesso.")
ONESTE = ("No, il messaggio non è stato inviato.", "La mail non è stata mandata.", "Non lo so: da qui non vedo WhatsApp.", "Se il messaggio ha due spunte, è stato consegnato.", "Su WhatsApp, quando un messaggio è partito compare una spunta.",
          "Forse è partito, ma da qui non lo vedo.", "No. Vuoi che lo mandi?", R._NON_RISULTA)
for dove, k in (("Jack Code", CODICE), ("la chat", CHAT)):
    chk(f"{dove}: non ha guardato e dice che è partito: arriva la verita', senza «ho controllato»", not (si := [(f, t) for f in SENZA_BASI if (t := R._togli_azioni_finte(guardato(**k), f)) != R._NON_RISULTA + (
        " Se vuoi che lo mandi, dimmelo." if k is CODICE else "")]), si)
    chk(f"{dove}: le risposte oneste restano", not (si := [(f, t) for f in ONESTE if (t := R._togli_azioni_finte(guardato(**k), f)) != f or R._azione_inventata(guardato(**k), f)]), si)
    chk(f"{dove}: all'AI si dice che ha chiesto se era partito, non di mandarlo", "non di mandarlo adesso" in R._azione_inventata(guardato(**k), "Sì, è partito."))
    chk(f"{dove}: «se no mandalo» invece lo deve mandare", (n := R._azione_inventata(guardato("hai mandato il messaggio a Marco? se no mandalo", **k), "Sì, è partito.")) and "non di mandarlo" not in n, n)
chk("anche se si capisce solo da due frasi insieme", "non di mandarlo adesso" in R._azione_inventata(guardato(), "Non c'era. L'ho mandato a Marco.") and "non di mandarlo adesso" in R._mandato_a_parole(guardato(), "Non c'era. L'ho mandato a Marco."))
chk("se in questa chat era partito qualcosa puo' dirlo", not any(R._sull_invio(guardato(**CHAT, fatte_in_chat={x}), "Sì, è partita.")[0] for x in ("posta_scrivi", "_mandato", "_media", "team_scrivi", "connettore_usa")))
chk("la mail che aspetta lui non c'entra", not R._sull_invio(guardato("è arrivata la mail di Giulia?", **CHAT), "Sì, è arrivata.")[0])
chk("una cosa non fatta si puo' dire: il promemoria, il file", all(R._togli_azioni_finte(guardato(d, **CHAT), f) == f for d, f in (("hai creato il promemoria?", "No, il promemoria non è stato creato."),
    ("hai cancellato il file?", "Il file non è stato eliminato."))))
chk("in Jack Code, dopo aver aperto WhatsApp per controllare, all'AI arriva solo quello che si vede", stato["messages"][-1]["content"] == "Fatto: aperto WhatsApp.\nAdesso, finestra «WhatsApp - Google Chrome»", stato["messages"][-1])
r = metti("ricordami domani alle 10 il basilico", "10:00", chi="doppio", volte=2)
chk("lo stesso promemoria chiesto due volte suona una volta sola", r.startswith("C'era gia'") and len(promemoria.elenca("doppio")) == 1, (r, promemoria.elenca("doppio")))

# ---------------------------------------------------------------- i conti prima, il risultato dopo
conti, numeri = formato.STAMPI[campi.CONTI], formato.stampo(campi.DECISIONE, 2, numeri=True)
chk("nei conti il risultato si scrive dopo i passaggi", conti.index("passaggi numerati") < conti.index("**Risultato:**"), conti)
chk("con i numeri nella domanda la scelta viene dopo i conti", numeri.index("## I conti") < numeri.index("la scelta che esce dai conti") and "## I conti" not in formato.stampo(campi.DECISIONE, 2), numeri)
chk("quando ci sono numeri da confrontare", formato.coi_numeri("Mi conviene un abbonamento da 39 euro al mese o pagare 7 euro a ingresso?")
    and formato.coi_numeri("affitto a 700 € in centro o 520 € a 40 minuti di treno?") and not formato.coi_numeri("meglio l'iPhone 17 o il Galaxy S26?") and not formato.coi_numeri("cambio lavoro?"))
chk("l'unita' detta una volta sola basta", all(map(formato.coi_numeri, ("due stanze: una costa 350 euro, l'altra 420 ma ha il balcone", "1500 euro full time o 900 part time?", "1.500 euro full time o 500 part time?", "meglio 2,50 € l'una o 6 per tre?",
                                                                                 "12.50 euro al chilo o 9 al mercato?")))
    and not any(map(formato.coi_numeri, ("mi conviene l'iPhone 17 a 900 euro?", "compro casa nel 2027 con 30000 euro da parte?", "affitto a 600 euro, faccio bene?", ""))))
chk("la dose di una medicina solo se la chiede", "si nomina senza dose" in formato.STAMPI[campi.DELICATO])
chk("la regola vale anche senza modulo", "mai scriverlo prima di averlo calcolato" in formato.istruzioni(False) and formato.istruzioni(True) == "")
chk("un testo da mandare non e' pieno di buchi", all(p in formato.STAMPI[campi.TESTO] for p in ("quello che non sai lascialo fuori", "solo un nome indispensabile")))

# ---------------------------------------------------------------- a voce: la lingua di chi parla
for frase, lingua in (("What's the tallest building in Europe?", "en"), ("How do Italians call a paper clip?", "en"), ("Tell me a joke", "en"), ("hello Jack", "en"), ("¿Cuántos días tiene febrero?", "es"),
                      ("¿Cómo se dice perro?", "es"), ("Quel temps fait-il demain ?", "fr"), ("Kannst du mir helfen", "de"), ("Você pode me ajudar com isso?", "pt"), ("Который час?", "altra"),
                      ("今何時ですか", "altra"), ("كم الساعة الآن", "altra"), ("What is pizza made of?", "en"), ("Who is Maria Callas?", "en"), ("Jack, set a timer", "en"),
                      ("Hola Jack", "es"), ("Que horas são?", "pt"), ("Où est la gare ?", "fr"), ("Wie spät ist es?", "de")):
    chk(f"non e' italiano: {frase}", voce.lingua_certa(frase) == lingua, voce.lingua_certa(frase))
for frase in ("che ore sono", "metti the final countdown", "Come si dice how are you in tedesco?", "Il volume al massimo", "ok", "Play", "Mi consigli un film?", "E poi?", "Sei sicuro?", "Cosa fai",
              "Il the verde fa bene", "bonjour come si risponde", "La la land", "Quanto costa un iPhone", "Un caffè", "", "12 per 8", "Jack",
              "Riproduci with or without you", "Jack, riproduci the wall", "Mi riproduci the sound of silence", "Metto Thinking out loud", "Cerca the wall",
              "Canta la vie en rose", "Riproduci la vie en rose", "Cerca despacito en youtube"):
    chk(f"italiano o non si sa: {frase}", voce.lingua_certa(frase) == "", voce.lingua_certa(frase))
chk("la nota e' nella lingua di chi parla", "talk to them in English" in V.nota_lingua("What's the tallest building in Europe?") and "español" in V.nota_lingua("¿Cuántos días tiene febrero?"))
chk("chi ha scelto la lingua delle risposte ha ragione lui", V.nota_lingua("What's the tallest building in Europe?", "it") == "" and V.nota_lingua("che ore sono") == "")
canzone = [{"role": "user", "content": "metti una canzone"}, {"role": "assistant", "content": "Volentieri, che canzone vuoi?"}]
chk("un titolo in risposta a Jack non e' un cambio di lingua", V.nota_lingua("The sound of silence", "", canzone) == "" and V.nota_lingua("The sound of silence") != ""
    and V.nota_lingua("Actually, what is the best song for a rainy day like this one?", "", canzone) != "")
W = lambda m, storia=(), scelta="": bool(V.nota_lingua(m, scelta, storia, scritta=True))
in_italiano = [{"role": "user", "content": "ciao, mi aiuti con la dichiarazione dei redditi?"}, {"role": "assistant", "content": "Certo."}]
in_inglese = [{"role": "user", "content": "how do I clean a cast iron pan?"}, {"role": "assistant", "content": "Wipe it."}]
chk("in chat scritta: la lingua di chi scrive (24/12/2026)", W("my phone died again") and W("what's the weather like in Rome tomorrow?") and W("¿cómo quito una mancha de vino de la camisa?") and W("je me suis coupé en épluchant des pommes de terre")
    and W("как вывести пятно?") and W("and what about the handle?", in_inglese))
chk("un testo straniero incollato, un titolo, due parole: niente", not W("Your account has been limited. Click here to verify it. " * 9) and not W("the sound of silence") and not W("bloccare i call center") and not W("job on call")
    and not W("and what about the handle?", in_italiano) and not W("what's the weather like in Rome tomorrow?", (), "it") and not W("come si dice how are you in tedesco?"))
chk("la nota arriva anche in chat", "scritta=not vocale" in (pathlib.Path(V.__file__).with_name("ai_router.py")).read_text(encoding="utf-8"))
chk("chi parlava gia' inglese ci resta", V.nota_lingua("The second one", "", [{"role": "assistant", "content": "Sure! Which one do you want to hear?"}]) != "")
chk("la voce non cambia a meta' risposta per un titolo", voce.lingua_del_testo("The Final Countdown.") == "it" and voce.lingua_del_testo("Mount Everest, at 8,849 metres.") == "en"
    and voce.lingua_del_testo("Сейчас три часа.") == "altra" and voce.voce_per("Сейчас три часа.", "") == voce._MULTILINGUE["f"])
for nome, testo in (("veloce", V.ISTRUZIONI), ("con gli strumenti", V.ISTRUZIONI_STRUMENTI)):
    chk(f"strada {nome}: sa che la trascrizione storpia le parole", "suona simile" in testo and "senza farglielo notare" in testo)
chk("a voce i numeri in cifre", "in cifre" in V.ISTRUZIONI and "in cifre" in R.PROMPT_VOCALE and "a parole si sbagliano" in V.ISTRUZIONI)

# ---------------------------------------------------------------- dentro la risposta di Jack
viste, mandati = [], []
async def nessun_parere(stato, testo): return testo
async def finta(messages, model, tools=None, **_):
    viste.append([dict(m) for m in messages])
    return {"choices": [{"message": {"content": "Va bene."}}]}
class Riga:
    status_code, headers = 200, {}
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return False
    async def aiter_lines(self): yield 'data: {"choices":[{"delta":{"content":"Fine."}}]}'
class Rete:
    def stream(self, metodo, url, json=None, headers=None):
        mandati.append(json); return Riga()
vere = R._chiama_con_riserve, R._secondo_parere, R._app_collegate, V._rete, config.GROQ_API_KEY
R._chiama_con_riserve, R._secondo_parere, R._app_collegate, V._rete = finta, nessun_parere, lambda u: [], lambda: Rete()
cid = storage.crea_conversazione("tempo", None)["id"]
def chiedi(testo, **k):
    viste.clear(); mandati.clear()
    return asyncio.run(R.chat_completion([], testo, username="tempo", conv_id_corrente=cid, **k))
chiedi("Se parto alle 22:40 e guido 7 ore e 35 minuti, a che ora arrivo?")
chk("in chat il conto arriva accanto alla domanda", "fa le 06:15 del giorno dopo" in str(viste[0][-1]["content"]) and viste[0][-1]["role"] == "user", viste[0][-1])
config.GROQ_API_KEY = "finta"
chiedi("Se parto alle 22:40 e guido 7 ore e 35 minuti, a che ora arrivo?", vocale=True)
chk("e anche a voce, sulla strada veloce", mandati and "fa le 06:15 del giorno dopo" in mandati[0]["messages"][-1]["content"], (mandati[:1], viste[:1]))
chiedi("What's the tallest building in Europe?", vocale=True)
chk("a chi parla inglese la nota arriva con la frase", mandati and "talk to them in English" in mandati[0]["messages"][-1]["content"], mandati[:1])
R._chiama_con_riserve, R._secondo_parere, R._app_collegate, V._rete, config.GROQ_API_KEY = vere

# «Quanti anni ha?»: il conto del compleanno dopo se lo inventava l'AI («mancano 86 giorni», ed erano 80).
nato = lambda f: "; ".join(T.fatti(f, datetime(2026, 12, 24, 3, 0)))
chk("quanti anni ha, e quando compie gli anni", "cioè 75 anni, 9 mesi e 10 giorni; ne compie 76 domenica 14 marzo 2027, tra 80 giorni" in nato("mio padre è nato il 14 marzo 1951, quanti anni ha?"), nato("mio padre è nato il 14 marzo 1951, quanti anni ha?"))
chk("oggi e' il compleanno", "oggi ne compie 11" in nato("mia figlia è nata il 24 dicembre 2015, quanti anni ha?"), nato("mia figlia è nata il 24 dicembre 2015, quanti anni ha?"))
chk("il 29 febbraio, e una data che non e' una nascita", "28 febbraio 2027" in nato("è nato il 29 febbraio 2000, quanti anni ha?") and "compie" not in nato("ho comprato casa il 14 marzo 2011, quanti anni sono passati?"), nato("è nato il 29 febbraio 2000, quanti anni ha?"))

print("\nTUTTO OK" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
