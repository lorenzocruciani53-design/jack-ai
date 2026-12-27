"""Lo stesso formato con ogni modello AI (22/12/2026): le regole di scrittura arrivano a tutti i modelli nella chat
scritta (mai a voce) e il telefono e il PC mettono in ordine il testo prima di disegnarlo, sia mentre arriva sia
dopo. Nessuna chiamata AI: si leggono i file."""
import os
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="")
import pathlib, re, sys
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
from app import formato

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

leggi = lambda p: (RADICE / p).read_text(encoding="utf-8")

scritte = formato.istruzioni(False)
chk("chat scritta: ci sono le regole", "FORMATO DELLE RISPOSTE SCRITTE" in scritte)
chk("a voce: niente regole di formato (li' valgono quelle della telefonata)", formato.istruzioni(True) == "")
for parola in ("## ", "- ", "```", "---"):
    chk(f"le regole parlano di {parola.strip()!r}", parola in scritte)
chk("regole corte (non appesantiscono ogni domanda)", len(scritte) < 1400, len(scritte))
# Suggerimento, scelta e quiz (22/12): pulsanti sotto la risposta, solo dove l'app li disegna.
pulsanti = formato.istruzioni(False, pulsanti=True)
chk("chat vera: regole di formato + pulsanti", pulsanti.startswith(scritte) and "PULSANTI SOTTO LA RISPOSTA" in pulsanti)
chk("senza pulsanti: nessun blocco speciale", "```quiz" not in scritte and "```scelta" not in scritte)
chk("a voce niente pulsanti", formato.istruzioni(True, pulsanti=True) == "")
chk("regole con i pulsanti ancora corte", len(pulsanti) < 3250, len(pulsanti))  # dal 23/12 tre regole in piu', contro i dettagli sbagliati
NOMI_AI = ("claude", "gemini", "gpt", "grok", "llama", "mistral", "deepseek", "qwen", "openai", "anthropic")
chk("nessun nome di AI nelle regole", not any(n in pulsanti.lower() for n in NOMI_AI))

router = leggi("app/ai_router.py")
chk("ai_router aggiunge le regole al prompt", "formato.istruzioni(vocale, pulsanti=in_chat and not guidata.offri, quiz=formato.vuole_un_quiz(chiesto, history))" in router)   # dove si offre una guida il pulsante e' quello
chk("pulsanti solo nelle chat vere (non nei lavori, nei compiti, tra le mani della squadra)",
    re.search(r'in_chat = crediti\.TIPO\.get\(\) in \("chat", "code"\) and not _IN_LAVORO\.get\(\) and not _MANO\.get\(\)', router))
chk("ai_router importa formato", re.search(r"^from \. import .*\bformato\b", router, re.M))

md = leggi("static/markdown.js")
chk("markdown.js ha normalizzaFormato", "window.normalizzaFormato = function" in md)
chk("le risposte salvate passano da normalizzaFormato", "normalizzaFormato(testo)" in leggi("static/chat-messaggi.js"))
invio = leggi("static/chat-invio.js")
chk("la risposta in arrivo passa da normalizzaFormato (a pezzi, col memo)", "normalizzaFormato(grezzo, vista.memoFormato" in invio)
chk("la risposta in arrivo esce a flusso (e finisce prima di diventare definitiva)",
    "vista.mostrato" in invio and "function finisciDiScrivere" in invio and "finisciDiScrivere(h.vista)" in leggi("static/diretta.js"))

# I blocchi che il prompt chiede sono quelli che il telefono e il PC sanno disegnare
inter = leggi("static/interattivi.js")
chk("i quiz hanno le loro istruzioni, solo per chi li chiede", "```quiz" in formato.QUIZ and "```quiz" not in formato.INTERATTIVI
    and len(formato.istruzioni(False, pulsanti=True, quiz=False)) < 2450, len(formato.istruzioni(False, pulsanti=True, quiz=False)))
# Finito un lavoro Jack propone la cosa dopo, spiegata e col suo pulsante (23/12: «ha finito e dopo non mi viene piu' niente»).
senza_quiz = formato.istruzioni(False, pulsanti=True, quiz=False)
chk("finito un lavoro si propone il passo dopo, coi pulsanti e mai a vuoto", all(p in senza_quiz for p in (
    "Il passo dopo", "proponi TU una", "che sai fare davvero", "```scelta", "- Sì, …", "- No, va bene così", "Mai «serve altro?»")))
chk("ma solo dove i pulsanti ci sono", "Il passo dopo" not in scritte)
for blocco in re.findall(r"```([a-z]+)", formato.INTERATTIVI + formato.QUIZ):
    chk(f"interattivi.js conosce il blocco {blocco!r}", re.search(rf"\b{blocco}: \"", inter))
chk("markdown.js disegna i pulsanti", "window.bloccoJack(" in md)
chk("a voce e nelle notifiche niente simboli dei blocchi", "testoSenzaBlocchiJack(testo, true)" in md)
chk("mentre arriva, un quiz non si vede come codice", "window.tipoBloccoJack?.(aperto.lingua)" in invio)
chk("la risposta porta con se' le proposte", "riga._proposte = window.proposteDi(" in leggi("static/chat-messaggi.js"))
chk("niente HTML preso dalla risposta (solo le freccette, scritte nel codice)", "innerHTML" not in inter
    and inter.count("insertAdjacentHTML") == len(re.findall(r'insertAdjacentHTML\("beforeend", (?:FRECCIA|SEGUI|MATITA)\)', inter)))
quiz = leggi("static/quiz.js")
chk("quiz: niente HTML preso dalla risposta", "innerHTML" not in quiz and quiz.count("insertAdjacentHTML")
    == len(re.findall(r'insertAdjacentHTML\("beforeend", (?:SPUNTA|CROCE|segno|bene \? SPUNTA : CROCE)\)', quiz)))
chk("quiz: i quattro tipi di domanda che il modello puo' scrivere", all(f'tipo: "{t}"' in quiz or f'"{t}"' in quiz for t in ("scelta", "piu", "ordina", "abbina")))
chk("quiz: Indietro sul telefono lo chiude", "dialog.qz[open]" in leggi("static/chat-avvio.js"))
for pagina in ("static/chat.html", "static/condiviso.html"):
    h = leggi(pagina)
    chk(f"{pagina} carica i pulsanti e poi i quiz", 0 < h.find("/static/interattivi.js") < h.find("/static/quiz.js") and "/static/quiz.css" in h)

# Il modulo ricopiato invece che seguito (24/12/2026): via quelle righe, il resto della risposta non si tocca.
from app import campi  # noqa: E402
P = formato.senza_copiature
for dopo_, prima_ in (
        ("Conviene il treno.\n\nGuarda l'orario del ritorno.", "Conviene il treno.\n\nChiudi con una frase: la cosa da controllare prima di decidere.\nGuarda l'orario del ritorno."),
        ("Conviene il treno.\n\nGuarda l'orario del ritorno.", "Conviene il treno.\n\nChiudi con una frase: guarda l'orario del ritorno."),
        ("Paga entro venerdì.\n\nChiedi al Comune.", "Paga entro venerdì.\n\nChiudi con una frase: a chi rivolgersi, se serve qualcuno. Chiedi al Comune."),
        ("Paga entro venerdì.", "Paga entro venerdì.\n\nChiudi con una frase: a chi rivolgersi, se serve qualcuno. Niente diagnosi; se di una legge o di una cifra non sei sicuro, dillo."),
        ("Meglio lunedì.\n\n```scelta\n- Sì, lunedì\n- No, va bene così\n```", "Meglio lunedì.\n\n```scelta\nla domanda\n- Sì, lunedì\n- No, va bene così\n```"),
        ("Meglio lunedì.\n\n```scelta\nTe lo segno?\n- Sì, lunedì\n- No, va bene così\n```", "Meglio lunedì.\n\n```scelta\nTe lo segno?\n- Sì, …\n- Sì, lunedì\n- una variante utile\n- No, va bene così\n```"),
        ("Fatto.\n\n```suggerimenti\n- Fallo più corto\n- Traducilo\n```", "Fatto.\n\n**Suggerimenti:**\n```suggerimenti\n- Fallo più corto\n- Traducilo\n```"),
        ("Il verbo è «mangia».", "Il verbo è «mangia».\n\nSuggerimenti:"), ("Il verbo è «mangia».", "Il verbo è «mangia».\n\n## Suggerimenti\n")):
    chk(f"modulo ricopiato: {prima_[-60:]!r}", P(prima_) == dopo_, P(prima_))
for intatta in ("La cosa da controllare prima di decidere è il meteo.", "## Suggerimenti\n- Parti presto\n- Porta l'acqua", "Suggerimenti:\n1. parti presto", "La domanda è: ti serve davvero?",
                "```testo\nChiudi con una frase: a chi rivolgersi, se serve qualcuno.\n```", "```scelta\nQual è la domanda?\n- Sì\n- No\n```", "Chiudi con una frase gentile, per esempio «A presto».",
                "Le opzioni sono due:\n\n```scelta\nQuale?\n- Rosso\n- Blu\n```", "", "  ", "Uno.\n\n\n\nDue."):
    chk(f"questa resta com'e': {intatta[:50]!r}", P(intatta) == intatta, P(intatta))
chk("nessun modulo passa per una frase qualunque", all(P(s) != s for k, s in formato.STAMPI.items() if k != campi.CHIACCHIERA))
import time  # noqa: E402
da = time.perf_counter()
for strano in ("Suggerimenti " * 2000, "\n" * 8000, "- " * 5000, "```scelta\n" * 900, "chiudi con una frase: " * 900, ". " * 6000, "**" * 6000, "la domanda\n" * 1500):
    P(strano)
chk("veloce anche coi testi strani", time.perf_counter() - da < 1.0, round(time.perf_counter() - da, 2))
chk("l'istruzione di chiusura copiata come una domanda", P("Ecco tre idee.\n\n1. **Lago**: fresco\n\nQuale sceglieresti tu e perche'?") == "Ecco tre idee.\n\n1. **Lago**: fresco"
    and P("Va bene il lago.\n\nQuale sceglieresti tu, e perché hai paura del mare?").endswith("mare?"))
chk("la risposta finita passa di qui prima di essere salvata", "formato.rifinita(stato.get(" in router and formato.rifinita("quale scelgo?", "Va bene il lago. Va bene il lago, sempre.\n\nSuggerimenti:") == "Va bene il lago. Va bene il lago, sempre.")

# Le domande da si' o no con un no gia' dentro (24/12/2026): «è vietato…?» «No, non si può…» diceva il contrario.
N = formato.si_o_no
for con in ("è vietato buttare le pile nel secco?", "il capo può non darmi le ferie ad agosto?", "Perdo la disoccupazione se mi dimetto?", "è vero che dopo i 14 giorni non posso più restituire una cosa comprata online?",
            "è reato registrare una telefonata", "Ho comprato un divano. Il negozio può rifiutarsi di riprenderlo?", "mi hanno detto che non serve la marca da bollo, è vero?", "se non firmo la multa non vale più?",
            "posso volare con il documento scaduto", "se non pago, perdo la casa?"):
    chk(f"la nota c'e': {con[:45]!r}", "«Sì» vuol dire «" in N(con) and "\n\n[" == N(con)[:3] and N(con).endswith("]"), N(con))
chk("la nota ripete la domanda, senza il punto interrogativo", "«Il negozio può rifiutarsi di riprenderlo» e" in N("Ho comprato un divano. Il negozio può rifiutarsi di riprenderlo?"))
for senza in ("cosa succede se non pago la multa?", "quanto rischio se non mi fermo all'alt?", "non mi risponde più", "non ho capito", "chi non paga il canone rai rischia?", "come faccio a non perdere il posto?",
              "ho perso il portafoglio, devo fare denuncia?".replace("perso", "trovato"), "che tempo fa domani?", "non è che mi puoi aiutare con una mail?", "puoi non rispondere a Marco?", "mi aiuti a non sbagliare?",
              "il cane non mangia da ieri, è grave?", "è diventato rigido e non risponde con la febbre alta", "ha messo il gasolio nell'auto a benzina e non è partita, che si fa??", "Casa nuova senza corrente, come la riattivo?",
              "È passato il medico dell'INPS e non c'ero, ora?", "devo dare il preavviso o perdo qualcosa?", "la sveglia non suona, controllo il volume o altro?", "vuole il bonifico subito e non risponde al telefono, mi fido?",
              "perdo sangue quando vado in bagno", "devo rientrare in Italia e non ho il passaporto", "posso scrivere una recensione negativa", "un alloggio pignorato conviene o è pericoloso?",
              "non si può fare prima?", "posso tenere il cane in condominio?", "", "   ", "è vietato", "Scrivi a Marco che non vengo", "Non dormo. Sono stanco."):
    chk(f"niente nota: {senza[:45]!r}", N(senza) == "", N(senza))
chk("di un racconto lungo resta solo la domanda", "«perdo pure i soldi della maternità»" in N("Sono incinta di cinque mesi e tra due settimane mi scade il contratto e non me lo rinnovano, perdo pure i soldi della maternità?"),
    N("Sono incinta di cinque mesi e tra due settimane mi scade il contratto e non me lo rinnovano, perdo pure i soldi della maternità?"))
chk("frase lunghissima: solo la regola generale", "com'e' scritta" in N("è vero che " + "molto " * 40 + "non si può?") and len(N("è vero che " + "molto " * 40 + "non si può?")) < 200)
da = time.perf_counter()
for strano in ("non " * 5000 + "?", "se non " * 3000, "è vietato " * 3000 + "?", "\n?" * 4000, "e " * 5000 + "non?", "una cosa " * 3000 + "non?"):
    N(strano)
chk("veloce anche coi testi strani (si' o no)", time.perf_counter() - da < 0.5, round(time.perf_counter() - da, 2))
chk("la nota arriva a chi risponde, scritto e a voce", "formato.nota(chiesto, campo, lettera and not dillo)" in router and "nota=certi + formato.si_o_no(chiesto)" in router)

# Quando la prima parola dice il contrario della frase, si toglie la parola: la frase resta, ed e' giusta.
P = formato.prima_parola
for chiede_, dice_, resta_ in (("è vietato fotografare?", "No, non si fotografa.", "Non si fotografa."), ("è vietato fotografare?", "**No**, non si può.", "Non si può."), ("è vietato fotografare?", "**No, non si può.** Chiedi.", "**Non si può.** Chiedi."),
                              ("possono licenziarmi se sono malato?", "Sì, è vietato licenziarti.", "È vietato licenziarti."), ("perdo la Naspi se mi dimetto?", "Di regola no: se ti dimetti non hai diritto alla NASpI.", "Se ti dimetti non hai diritto alla NASpI."),
                              ("è reato registrare una telefonata?", "Sì, registrare una telefonata è lecito.", "Registrare una telefonata è lecito."), ("è sbagliato dare il latte di mucca a 4 mesi?", "No, non è consigliato prima dell'anno.", "Non è consigliato prima dell'anno."),
                              ("è pericoloso?", "No\n\nNon si può mai fare da soli.", "Non si può mai fare da soli."), ("è vietato fotografare?", "No, è vietato in tutte le sale.", "È vietato in tutte le sale."),
                              ("è vietato fotografare?", "Sì, non è vietato fotografare qui.", "Non è vietato fotografare qui."), ("il capo può licenziarmi in malattia?", "Sì, non può licenziarti finché sei malato.", "Non può licenziarti finché sei malato.")):
    chk(f"contraria: {dice_[:40]!r}", P(chiede_, dice_) == resta_, P(chiede_, dice_))
for chiede_, dice_ in (("è vietato fotografare?", "No, non è vietato."), ("è vietato fotografare?", "Sì, è vietato."), ("è vietato fotografare?", "No, in genere si può, ma non col flash."), ("perdo la patente?", "No, non la perdi."), ("perdo la patente?", "Sì, la perdi."),
                       ("posso fumare sul balcone?", "Sì, non è vietato."), ("posso usarla scaduta?", "No, non puoi usarla."), ("posso usarla scaduta?", "No, serve quella valida."), ("possono licenziarmi?", "No, è vietato."), ("si è accesa la spia dell'olio, posso arrivare a casa?", "No. Ferma l'auto appena puoi."), ("posso tagliare i rami del vicino?", "No: puoi chiedere a lui di tagliarli."),
                       ("posso rifiutarmi?", "Sì, non possono obbligarti."), ("perdo la patente con 5 punti in meno?", "No, la patente si perde solo a zero punti."), ("è pericoloso?", "No, ma è pericoloso se lo fai da solo."), ("è rischioso?", "No, il rischio è minimo."),
                       ("è illegale venderli usati?", "No, se vendi cose tue già usate non devi pagare tasse."), ("posso evitare il canone?", "Sì. Non devi pagarlo se non hai la tv."), ("è illegale venderli?", "No, non devi nemmeno dichiararlo."),
                       ("si può?", "Si può fare in due modi: a mano o con la macchina."), ("è vero che non si può?", "No, non è vero."), ("come si fa?", "No, non si può."), ("è vietato?", "No"), ("", "No, non si può."), ("è vietato?", ""), ("è vietato?", None), (None, "No, non si può.")):
    chk(f"resta com'e': {str(dice_)[:40]!r}", P(chiede_, dice_) == dice_, P(chiede_, dice_))


def a_voce(chiesto_, pezzi_):
    dette = []
    uscita = voce_veloce._Uscita(dette.append, ricevute._filtro_voce(stato={"chiesto": chiesto_, "messages": []}))
    testo_ = ""
    for pezzo_ in pezzi_:
        testo_ += pezzo_
        uscita.avanza(testo_)
    uscita.avanza(testo_, fine=True)
    return "".join(dette), uscita.detto, dette


from app import ricevute, voce_veloce
detta, salvata, _ = a_voce("è vietato buttare le pile nel secco?", ["No", ", ", "non ", "si ", "buttano ", "nel secco. ", "Portale ", "al supermercato."])
chk("a voce il «No» contrario non si sente", detta == salvata == "Non si buttano nel secco. Portale al supermercato.", detta)
detta, _, pezzi_detti = a_voce("è vietato fotografare?", ["No", ", ", "non ", "è ", "vietato", ", ", "ma ", "chiedi ", "prima."])
chk("a voce quello giusto resta", detta == "No, non è vietato, ma chiedi prima." and pezzi_detti[0].startswith("No, non è"), pezzi_detti)
detta, _, pezzi_detti = a_voce("che tempo fa?", ["Oggi ", "piove", ", ", "prendi ", "l'ombrello."])
chk("le altre risposte escono subito", detta == "Oggi piove, prendi l'ombrello." and pezzi_detti[0] == "Oggi ", pezzi_detti)
chk("a voce un «No» da solo si dice", a_voce("è vietato?", ["No."])[0] == "No.")
da = time.perf_counter()
for strano in ("No, " * 9000, "**" * 9000, "Sì\n" * 9000, "non " * 9000):
    P("è vietato fumare?", strano), P(strano, "No, non si può")
chk("veloce anche coi testi strani (prima parola)", time.perf_counter() - da < 0.5, round(time.perf_counter() - da, 2))
chk("si toglie anche dallo scritto", formato.rifinita("è vietato fumare?", "No, non si può fumare qui.") == P("è vietato fumare?", "No, non si può fumare qui.") != "No, non si può fumare qui.")

# Il suo testo in un altro tono (24/12/2026): prima quello che c'era dentro (vigili, rimborsi) lo portava in un altro campo, e le minacce restavano.
for frase_ in ("scrivilo in modo più educato: Basta con la musica alta, la prossima volta chiamo i vigili", "fallo suonare meno arrabbiato: Aspetto il rimborso da tre settimane e nessuno mi risponde", "togli le ripetizioni: La riunione è stata una riunione lunga",
               "rendi più gentile questo messaggio: L'affitto non è arrivato, o paghi o ti sfratto", "riscrivi dando del lei: Ciao Paola, hai dimenticato la giacca da noi", "accorcialo senza togliere niente: Buonasera a tutti, vi scrivo per ricordarvi la riunione di sabato"):
    chk(f"da rifare: {frase_[:45]!r}", campi.campo(frase_) == (campi.TESTO, 2) and formato.da_riscrivere(frase_) and not formato.da_correggere(frase_), campi.campo(frase_))
for frase_ in ("vorrei un materasso più duro: quale mi consigli?", "rendi il soggiorno più luminoso: che colore metto alle pareti?", "dimmi in modo più semplice: che cos'è il TFR?", "scrivimi una mail gentile per il capo", "correggi: qual'è il problema",
               "ho preso un frullatore su internet, è arrivato sabato: fino a quando posso renderlo?", "vorrei renderla ma il negozio dice di no: come faccio a riavere i soldi?"):
    chk(f"non e' da rifare: {frase_[:45]!r}", not formato.da_riscrivere(frase_) or campi.campo(frase_)[0] != campi.TESTO, campi.campo(frase_))
for prima_, dopo_ in (("Il cestino li tiene 30 giorni. Ho verificato i fatti dal manuale di Jack: i passaggi sono quelli indicati.", "Il cestino li tiene 30 giorni."),
                      ("Chiudi qui con una domanda breve o col passo successivo. A chi rivolgersi, se serve qualcuno: un patronato o un avvocato.", "Un patronato o un avvocato."),
                      ("A chi rivolgersi, se serve: il medico di famiglia.", "Il medico di famiglia."), ("chiudi la finestra con una mano e apri la porta.", "chiudi la finestra con una mano e apri la porta.")):
    chk(f"i pezzi interni non si vedono: {prima_[:40]!r}", formato.senza_copiature(prima_) == dopo_, formato.senza_copiature(prima_))
for prima_, dopo_ in (("Le schede dicono che la casa vuota non paga.", "La casa vuota non paga."), ("Secondo la scheda, il termine è di 30 giorni.", "Il termine è di 30 giorni."), ("Attenzione: le schede indicano che serve il modulo.", "Attenzione: serve il modulo."),
                      ("La scheda SIM si toglie così.", "La scheda SIM si toglie così."), ("La scheda tecnica dice che pesa 2 kg.", "La scheda tecnica dice che pesa 2 kg."), ("Il manuale dice che va spenta.", "Il manuale dice che va spenta.")):
    chk(f"le schede non si nominano: {prima_[:40]!r}", formato.senza_copiature(prima_) == dopo_, formato.senza_copiature(prima_))
for frase_, vuole_ in (("scrivi al corriere: il pacco è arrivato rotto sabato e dentro c'era un vaso da 60 euro", True), ("scrivi al mio capo: domani non vengo, ho la febbre", True), ("puoi scrivere alla banca che la carta è bloccata", True),
                       ("scrivi al computer una poesia", False), ("scrivi al plurale: il gatto nero", False), ("scrivi all'inizio del file ciao", False)):
    chk(f"«scrivi al…»: {frase_[:45]!r}", campi.scrivi_a(frase_) == vuole_ and (not vuole_ or campi.campo(frase_) == (campi.TESTO, 2)), campi.campo(frase_))
doppio_ = formato.senza_copiature("```testo\nRegalo una sedia.\n```\n\n```suggerimenti\n- Aggiungere le misure\n```scelta: Vuoi altri dettagli?\n- Sì\n- No, va bene così\n```")
chk("la scelta aperta dentro i suggerimenti sta per conto suo", "- Aggiungere le misure\n```\n\n```scelta\nVuoi altri dettagli?\n- Sì\n- No, va bene così\n```" in doppio_ and doppio_.count("```") == 6, doppio_)
for frase_ in ("mail all'hotel: arriviamo dopo le 23, ci tengono la stanza?", "messaggio per Luca: passi tu a prendere il pane?"):
    chk(f"un testo anche con la domanda: {frase_[:35]!r}", campi.campo(frase_) == (campi.TESTO, 2), campi.campo(frase_))
chk("«accorcialo» rifa' il testo di prima", formato.da_riscrivere("accorcialo", [{"role": "assistant", "content": "```testo\nCiao a tutti\n```"}]) and not formato.da_riscrivere("accorcialo", [{"role": "assistant", "content": "Ciao"}]))
# Il comando sotto il testo vale come sopra (24/12/2026).
SUO_ = "Ciao Paolo, scusa se ti rompo ancora ma non mi hai ridato i soldi della cena, sono passati due mesi e ogni volta trovi una scusa nuova. Fammi sapere quando passi"
for comando_, pezzo_, solo_ in (("dimezzalo", "Subito il suo testo rifatto", True), ("correggi", "Subito il testo corretto", True), ("lo mando così?", "Parli con chi l'ha scritto", False), ("cosa rispondo?", "Subito il testo pronto da copiare", False),
                                ("riassumi", "il succo, in una frase", True), ("traduci in tedesco", "Subito la traduzione", True)):
    for q_ in (f"{comando_}\n\n{SUO_}", f"{SUO_}\n\n{comando_}"):
        campo_, sicuro_ = campi.campo(q_)
        forma_ = formato.stampo(campo_, sicuro_, lungo=formato.testo_lungo(q_, []), correggere=formato.da_correggere(q_), riscrivere=formato.da_riscrivere(q_), speciale=formato.speciale(q_))
        chk(f"la forma giusta sopra e sotto: {comando_!r}", pezzo_ in forma_ and formato.senza_strumenti(q_) == solo_, (campo_, sicuro_, forma_[230:320], formato.senza_strumenti(q_)))
# La sua domanda resta fuori dal testo da mandare, e la forma non da' righe da ricopiare: uscivano «Firma: …» e «Tu/lei: tu» (24/12/2026).
for comando_ in ("è troppo duro?", "lo posso mandare al capo?"):
    for q_ in (f"{comando_}\n\n{SUO_}", f"{SUO_}\n\n{comando_}"):
        forma_ = formato.speciale(q_)
        chk(f"il parere sa qual e' la domanda: {comando_!r}", f"«{comando_}»" in forma_ and "non fa parte del messaggio" in forma_ and "Il messaggio intero non lo riscrivi" in forma_ and "```" not in forma_ and "si firma" not in forma_ and len(forma_) < 950, forma_[:200])
for corpo_, nome_ in (("Sabato mi hai fatto fare una figura pessima davanti a tutti. Così non va. Elena", "Elena"), ("Buongiorno, le confermo che la settimana prossima sarò in ferie. Grazie, Marta", "Marta"),
                      ("Il tuo cane ha abbaiato tutta la notte anche ieri, non si può andare avanti.\nAldo del secondo piano", "Aldo del secondo piano"), ("Il preventivo è oltre quello che possiamo spendere, ci fermiamo qui.\n\nMarta Brambilla", "Marta Brambilla"),
                      ("Ciao Paolo, la cena la facciamo da noi, porta solo il vino e la fame.\nMarco e Franco", "Marco e Franco"), (SUO_, ""), ("Ciao Paolo, per la gita di classe servono ancora venti euro a testa. Grazie", ""),
                      ("Ciao Paolo, per la gita di classe servono ancora venti euro a testa, li raccolgo io.\nSaluti", ""), ("Ciao Paolo, non ho capito se la gita è confermata oppure no. Ci vediamo sabato, Domenica", ""), ("Ciao Paolo, non ho capito se la gita è confermata oppure no\nFammi sapere quando puoi", "")):
    for q_ in (f"{corpo_}\n\nlo mando così?", f"lo mando così?\n\n{corpo_}"):
        chk(f"chi firma: {nome_ or 'nessuno'!r}", campi.chi_firma(q_) == nome_ and (f"si firma «{nome_}»" in formato.speciale(q_)) == bool(nome_), (campi.chi_firma(q_), corpo_[-40:]))
chk("senza un testo sotto non c'e' niente di cui dare un parere", formato.speciale("lo posso mandare al capo?") == "" == campi.il_comando("lo posso mandare al capo?") and campi.il_comando("") == campi.il_comando(None) == "")
chk("un pacco non e' un messaggio", campi.sul_suo_testo("lo posso spedire all'estero? Ho un pacco di 5 chili con dentro olio e vino da mandare a mia zia che abita in Germania") == "")
rifare = formato.stampo(campi.TESTO, 2, riscrivere=True)
chk("il modulo toglie le minacce e tiene i fatti", "minacce" in rifare and "i fatti" in rifare and "```testo" in rifare and len(rifare) < 1150 and "Oggetto" not in rifare)
chk("correggere vince su rifare", "Cambia solo gli errori" in formato.stampo(campi.TESTO, 2, correggere=True, riscrivere=True))
chk("ci pensa chi risponde", "formato.da_riscrivere(chiesto, history)" in router)

# Chi comincia dal genere di testo vuole il testo, anche se dentro ci sono numeri (24/12/2026).
for frase_ in ("un sms ai clienti del negozio: chiudiamo dal 5 al 12, riapriamo il 13. deve stare in 160 caratteri", "descrizione per vendere un tavolo su internet, tra 50 e 70 parole: 160x90, due graffi, 120 euro", "scrivi un ringraziamento ai colleghi per il regalo di compleanno",
               "una mail a tutti i 12 condomini, dobbiamo dividere 480 euro", "mi serve una recensione per il b&b, 4 stelle"):
    chk(f"vuole un testo: {frase_[:45]!r}", campi.campo(frase_) == (campi.TESTO, 2), campi.campo(frase_))
for frase_ in ("whatsapp su tablet: come faccio", "avviso bonario a rate", "la pec entro due mesi per non perdere il diritto", "serve il cartello a righe rosse e bianche", "avvisami alle 8"):
    chk(f"non vuole un testo: {frase_[:45]!r}", campi.campo(frase_)[0] != campi.TESTO, campi.campo(frase_))

# Quello che il programma sa gia' della risposta (24/12/2026): la lunghezza la prova test_misura.py.
chk("ogni campo ha la sua nota", formato.nota("è vietato? massimo 30 parole", campi.TESTO).count("Al massimo 30") == 1 and "«Sì»" in formato.nota("è vietato fumare qui?", campi.DOMANDA)
    and formato.nota("è vietato fumare qui?", campi.TRADUZIONE) == "" == formato.nota("è vietato fumare qui?", campi.TESTO))
chk("per una lettera che ha delle regole, prima del testo c'e' posto per dirle", "prima del blocco" in formato.nota("scrivimi la disdetta della palestra", campi.TESTO, True)
    and "prima del blocco" not in formato.nota("scrivimi la disdetta della palestra", campi.TESTO) + formato.nota("scrivimi la disdetta della palestra", campi.DOMANDA, True))
chk("a una domanda la misura solo se e' della risposta", "Circa 50 parole" in formato.nota("spiegami l'inflazione in 50 parole", campi.DOMANDA) and "Al massimo 5 righe" in formato.nota("cos'è lo spread? massimo 5 righe", campi.DOMANDA)
    and formato.nota("la tesina deve avere almeno 2000 parole, quanto ci metto?", campi.DOMANDA) == "" == formato.nota("quante parole ha una pagina, circa 300 parole?", campi.DOMANDA))
A = formato.vuole_altra_forma
chk("un testo con una lunghezza resta un testo da copiare", not A("scrivi gli auguri, massimo 30 parole", campi.TESTO) and not A("scrivi un ringraziamento in due frasi", campi.TESTO) and A("scrivimi il menu in una tabella", campi.TESTO)
    and A("spiegami lo spread in massimo 50 parole", campi.DOMANDA))
chk("un riassunto corto non ha i punti", A("riassumi in 40 parole: bla", campi.RIASSUNTO) and not A("riassumi in 300 parole: bla", campi.RIASSUNTO) and not A("riassumi in 5 punti: bla", campi.RIASSUNTO))
S = formato.senza_copiature
chk("via «Prima riga:» ricopiato dal modulo", S("Prima riga: parlane di persona, con calma.\n\n- Uno") == "Parlane di persona, con calma.\n\n- Uno" and S("**Prima riga:** parlane con calma e senza fretta.") == "Parlane con calma e senza fretta."
    and S("Prima riga del testo: va bene così.") == "Prima riga del testo: va bene così.", S("Prima riga: parlane di persona, con calma.\n\n- Uno"))
chk("un riquadro aperto e vuoto prima dei pulsanti sparisce", S("Grazie a tutti.\n\n```\n```scelta\nLo adatto?\n- Sì\n- No\n```") == "Grazie a tutti.\n\n```scelta\nLo adatto?\n- Sì\n- No\n```", S("Grazie a tutti.\n\n```\n```scelta\nLo adatto?\n- Sì\n- No\n```"))
SOPRA = "Una cosa non torna: il totale non è la somma delle voci, che fanno 750 euro e non 850.\n\nChiedi di correggere il totale, oppure di spiegare da dove vengono i 100 euro in più."
chk("i pulsanti in un riquadro senza nome", S(SOPRA + "\n\n```\n- Correggi il totale del preventivo\n- Confronta due preventivi\n```") == SOPRA + "\n\n```suggerimenti\n- Correggi il totale del preventivo\n- Confronta due preventivi\n```"
    and S(SOPRA + "\n\n```\n- Controlla l'olio\n- Cambia il filtro\n```").endswith("```\n- Controlla l'olio\n- Cambia il filtro\n```"), S(SOPRA + "\n\n```\n- Correggi il totale del preventivo\n- Confronta due preventivi\n```"))
chk("un riquadro aperto e chiuso senza niente dentro sparisce", S("Tutto torna.\n\n```\n```\n\n```suggerimenti\n- Un altro\n```") == "Tutto torna.\n\n```suggerimenti\n- Un altro\n```" and S("Fatto.\n\n```testo\n\n```") == "Fatto."
    and S("```testo\nCiao\n```\n\n```\n```") == "```testo\nCiao\n```" and S("```python\nx = 1\n```\n\n```testo\nCiao\n```") == "```python\nx = 1\n```\n\n```testo\nCiao\n```",
    (S("Tutto torna.\n\n```\n```\n\n```suggerimenti\n- Un altro\n```"), S("Fatto.\n\n```testo\n\n```")))
for intatto in ("```testo\nCiao\n```\n```suggerimenti\n- Più corto\n```", "```\nls -l\n```\n\n```suggerimenti\n- Più corto\n```", "```python\nx = 1\n```\nFatto."):
    chk(f"i blocchi giusti restano: {intatto[:20]!r}", S(intatto) == intatto, S(intatto))
E = lambda r: formato.rifinita("quanto lo pago?", r)
chk("i soldi hanno due cifre dopo la virgola", E("1. 1.290 × 0,65 = 838,5 €\n\n**Risultato:** 838,5 €") == "1.290 × 0,65 = 838,50 €\n\n**Risultato:** 838,50 €"
    and E("Sono 1.290,5 euro, cioe' € 12,5 al giorno.") == "Sono 1.290,50 euro, cioe' € 12,50 al giorno.", E("Sono 1.290,5 euro, cioe' € 12,5 al giorno."))
chk("un conto di un passo solo non e' un elenco", E("1. 126 € ÷ 4 = 31,50 €\n\n**Risultato:** 31,50 €") == "126 € ÷ 4 = 31,50 €\n\n**Risultato:** 31,50 €"
    and E("1. 94 × 0,15 = 14,10 €\n2. 94 - 14,10 = 79,90 €").startswith("1. 94") and E("```testo\n1. Benvenuti\n```") == "```testo\n1. Benvenuti\n```")
for uguale in ("Costa 12,55 €.", "Vale 3,5 milioni di euro, circa € 3,5 milioni.", "Da 1,5 a 2,5 € al litro.", "Pesa 2,5 kg e costa 10 €.", "Usa cosi':\n\n```python\nprint('2,5 €')\n```", "Sono 1,234 €."):
    chk("e il resto non cambia", E(uguale) == uguale, E(uguale))
chk("anche nel testo da copiare", E("```testo\nIl totale e' 47,5 euro.\n```") == "```testo\nIl totale e' 47,50 euro.\n```", E("```testo\nIl totale e' 47,5 euro.\n```"))
M = lambda f, r: formato.rifinita(f, r)
GENTILE = "rendi più gentile questo messaggio per il vicino: Basta con la musica, la prossima volta chiamo i vigili"
for r, giusta in (("```testo\nBuongiorno, vi chiedo di abbassare la musica dopo mezzanotte. Se continua, sarò costretto a chiamare i vigili.\n```", "```testo\nBuongiorno, vi chiedo di abbassare la musica dopo mezzanotte.\n```"),
                  ("```testo\nTi prego di pagare entro il 30, altrimenti dovrò procedere con lo sfratto. Grazie.\n```", "```testo\nTi prego di pagare entro il 30. Grazie.\n```"),
                  ("```testo\nPotreste abbassare la musica la sera?\nIn caso contrario ci rivolgeremo al nostro avvocato.\nGrazie, Ivana\n```", "```testo\nPotreste abbassare la musica la sera?\nGrazie, Ivana\n```")):
    chk(f"più gentile, senza minacce: {r[9:50]}", M(GENTILE, r) == giusta, M(GENTILE, r))
MINACCIA = "```testo\nLe chiedo di pagare entro il 30. In caso contrario mi rivolgerò al mio avvocato.\n```"
for f in ("rendi più formale questo messaggio: paga entro il 30 o vado dall'avvocato", "rendilo più gentile ma fermo: paga entro il 30 o vado dall'avvocato", "scrivi una diffida: paghi entro il 30 o vado dall'avvocato",
          "come si dice in modo gentile a uno che non paga?"):
    chk(f"se la vuole resta: {f}", M(f, MINACCIA) == MINACCIA, M(f, MINACCIA))
for r in ("```testo\nBuongiorno avvocato, se può mi chiami domani per la pratica di mia madre. Grazie.\n```", "```testo\nIeri sera sono stato costretto a chiamare i vigili, mi dispiace. Vi chiedo di abbassare la musica.\n```", "```testo\nTi denuncio.\n```"):
    chk(f"non è una minaccia, o resterebbe vuoto: {r[9:50]}", M(GENTILE, r) == r, M(GENTILE, r))
for f in ("mail alla professoressa di matematica di mia figlia per chiedere un colloquio la prossima settimana", "email al capo: non ho tempo per il turno di sabato", "messaggio a un cliente che non paga", "lettera al condominio per il rumore", "mail al corriere: il pacco non è arrivato",
          "una mail per chiedere perché non mi è arrivato il rimborso"):
    chk(f"una mail a qualcuno si scrive: {f}", campi.campo(f, []) == (campi.TESTO, 2), campi.campo(f, []))
for f in ("rispondi a un cliente arrabbiato perché il pacco è in ritardo. arriva venerdì", "rispondi alla recensione negativa di un cliente", "rispondi a questo messaggio"):
    chk(f"anche una risposta a un cliente: {f}", campi.campo(f, []) == (campi.TESTO, 2), campi.campo(f, []))
chk("«rispondi a questa domanda» no", campi.campo("rispondi a questa domanda: chi era Garibaldi", [])[1] < 2)
for f in ("riscrivi in modo formale: ciao, ti volevo dire che domani non ce la faccio a venire", "trasforma in un elenco: per la gita servono scarpe comode, un k-way", "metti in ordine alfabetico: zucchine, aglio, pomodori",
          "traduci in inglese per un cliente: La merce partirà lunedì", "correggi: Buongiorno, volevo sapere se", "accorcia questo messaggio: ciao mamma, ti volevo dire"):
    chk(f"il testo c'è già, non serve sapere niente: {f}", formato.lavora_sul_suo(f))
for f in ("come correggere il 730 già inviato", "come si corregge un errore in una fattura", "traduci", "quando si paga il bollo?", "ho sbagliato il modello F24, come lo correggo?", "riassumi la legge 104", "come tolgo la muffa dal muro?", None):
    chk(f"qui serve: {f}", not formato.lavora_sul_suo(f))
for f in ("correggi: Ciao Paola, non o ancora ricevuto il pacco che mi ai spedito", "traduci in inglese: Buongiorno, confermo la prenotazione per due persone", "rendi più gentile: Il tuo cane mi ha rovinato il giardino",
          "riassumi questo testo:\nLa riunione di ieri ha deciso che il negozio chiude il lunedì e apre la domenica mattina, da marzo."):
    chk(f"per sistemare un testo gli strumenti non servono: {f}", formato.senza_strumenti(f))
for f in ("correggi questa mail e mandala a Marco: ciao non o capito quando arrivi domani", "traduci in inglese e fammi un pdf: Buongiorno, confermo la prenotazione per due persone", "correggi: ciao Marco non o capito quando arrivi domani, poi inviala",
          "correggi e salvalo negli appunti: ciao non o capito a che ora vieni", "scrivi una mail al capo", "che tempo fa domani"):
    chk(f"qui sì: {f}", not formato.senza_strumenti(f))
for f in ("mail al comune mandata ieri, non rispondono", "messaggio a un numero che non ho in rubrica", "sms dal corriere: paga 2 euro", "mail che non arrivano su outlook", "lettera a mano o al computer?"):
    chk(f"questa no: {f}", campi.campo(f, [])[1] < 2 or campi.campo(f, [])[0] != campi.TESTO, campi.campo(f, []))
for r, giusta in (("```Oggetto: Richiesta disdetta\n\nBuongiorno,\nvorrei disdire.\n\nGrazie.```", "```testo\nOggetto: Richiesta disdetta\n\nBuongiorno,\nvorrei disdire.\n\nGrazie.\n```"), ("```testo Ciao Marco, ci vediamo alle 8.```", "```testo\nCiao Marco, ci vediamo alle 8.\n```"),
                  ("Ecco:\n\n```python\nprint(1)```", "Ecco:\n\n```python\nprint(1)\n```")):
    chk(f"il segno del riquadro va a capo: {r[:30]!r}", S(r) == giusta, S(r))
for r in ("Usa ```ls -la``` per vedere i file.", "```ls -la``` mostra i file.\n\nPoi:\n\n```bash\ncd casa\n```", "```python\nprint('Ciao Marco, tutto bene')\n```", "```json title=\"a b c d\"\n{}\n```"):
    chk(f"non si tocca: {r[:30]!r}", S(r) == r, S(r))
chk("la stessa frase due volte di fila si dice una volta", S("Sabato festa alle 18. Vi aspettiamo con una bella torta. Vi aspettiamo con una bella torta.") == "Sabato festa alle 18. Vi aspettiamo con una bella torta."
    and S("Sì, è vero. Sì, è vero.") == "Sì, è vero. Sì, è vero.")
AUGURI = "```testo\nCara Teresa, tanti auguri per il tuo matrimonio.\n```\n\n"
chk("«Suggerimenti:» scritto come testo diventa i pulsanti", S(AUGURI + "Suggerimenti:\n- Rendilo più lungo\n- «Aggiungi il nome dello sposo»") == AUGURI + "```suggerimenti\n- Rendilo più lungo\n- Aggiungi il nome dello sposo\n```",
    S(AUGURI + "Suggerimenti:\n- Rendilo più lungo\n- «Aggiungi il nome dello sposo»"))
chk("«Suggerimenti» e sotto un riquadro da copiare: sono pulsanti", S(AUGURI + "Suggerimenti\n```testo\n- Qual è la differenza col biglietto?\n- Come lo firmo?\n```") == AUGURI + "```suggerimenti\n- Qual è la differenza col biglietto?\n- Come lo firmo?\n```",
    S(AUGURI + "Suggerimenti\n```testo\n- Qual è la differenza col biglietto?\n- Come lo firmo?\n```"))
for resta in (AUGURI + "## Suggerimenti\n- Arriva dieci minuti prima\n- Porta il regalo\n\nE divertiti.", "Suggerimenti:\n- Vai presto\n- Porta l'acqua", AUGURI + "Suggerimenti:\n- Uno\n- Due\n\n```scelta\nQuale?\n- A\n- B\n```"):
    chk(f"altrimenti resta: {resta[-40:]!r}", S(resta) == resta, S(resta)[-200:])
PRIMA = "Il pane raffermo si riprende bagnando la crosta con poca acqua e passandolo in forno a 180 gradi per cinque minuti. Se è già a fette basta la padella, un minuto per lato. Va mangiato subito."
IN_FONDO = "\n\n```testo\n- Posso congelarlo dopo?\n- Come faccio il pangrattato\n```"
chk("le proposte finite nel riquadro da copiare tornano pulsanti", S(PRIMA + IN_FONDO) == PRIMA + IN_FONDO.replace("```testo", "```suggerimenti"), S(PRIMA + IN_FONDO)[-120:])
for resta in (PRIMA[:-1] + ". Ecco cosa chiedere al medico:" + IN_FONDO, PRIMA + "\n\n```testo\n- pane\n- latte\n- uova\n```", "Copia questo." + IN_FONDO, PRIMA + IN_FONDO + "\n\nBuon appetito.",
              PRIMA + "\n\n```testo\nCiao Marco,\ncome stai?\n```"):
    chk(f"un testo voluto da lui resta un testo: {resta[-60:]!r}", S(resta) == resta, S(resta)[-200:])

# Con un link il testo sta in fondo al link: senza strumenti non lo si poteva leggere (24/12/2026)
for f, solo in (("riassumi questo articolo https://www.esempio.it/2026/12/20/un-articolo/", False), ("traduci questa pagina: www.esempio.com/en/about-us", False), ("riscrivi questo articolo https://www.esempio.it/articolo in modo più semplice", False),
                ("Metti nella lista della spesa: latte, pane, uova e burro", False), ("Mettimi la sveglia: domani mattina alle 7 e un quarto", False), ("Elenca le mie email di oggi: quelle con allegati importanti", False), ("riassumi i messaggi di Paolo: quelli di ieri sera e stamattina", False),
                ("Riassumi le ultime notizie: economia, politica e sport di oggi", False), ("Converti in euro: 250 dollari e 300 sterline", False), ("Trasforma in audio: Ciao Marta, ci vediamo domani alle 8", False),
                ("Traduci in inglese: ci vediamo domani alle otto davanti alla stazione", True), ("riassumi i miei appunti: la cellula è formata da nucleo, citoplasma e membrana", True), ("riassumi questa mail: Gentile cliente, la informiamo che il servizio sarà sospeso", True),
                ("metti in ordine alfabetico: Marta, Luca, Anna, Giovanni, Bea", True), ("metti in tabella: Marta 30, Luca 25, Anna 41, Gino 18", True), ("dividi in paragrafi: ieri siamo andati al mare poi è piovuto e siamo tornati a casa", True)):
    chk(f"{'lavora sul suo testo' if solo else 'servono gli strumenti'}: {f}", formato.senza_strumenti(f, []) == solo)
for a, b in (("```Oggetto: Disdetta\n\nCiao, sabato non vengo.```", "```testo\nOggetto: Disdetta\n\nCiao, sabato non vengo.\n```"), ("```testo Ciao, non vengo.```\n\nVa bene?", "```testo\nCiao, non vengo.\n```\n\nVa bene?"),
             ("```testo\nCiao\nA presto```", "```testo\nCiao\nA presto\n```"), ("```python\nprint(1)\n```", "```python\nprint(1)\n```"), ("```sql SELECT 1```", "```sql SELECT 1```"), ("Usa ```testo``` cosi'", "Usa ```testo``` cosi'"),
             ("```\nUna riga\n```\nCiao ```", "```\nUna riga\n```\nCiao ```"),
             ("```testo\nVi aspettiamo!\n```suggerimenti\n- Aggiungi l'orario\n```", "```testo\nVi aspettiamo!\n```\n\n```suggerimenti\n- Aggiungi l'orario\n```")):
    chk(f"le virgolette del blocco sulla loro riga: {a[:30]!r}", formato.blocchi_a_capo(a) == b, formato.blocchi_a_capo(a))
for a, b in (("Da 1,5€ a 2,5€ al pezzo", "Da 1,50€ a 2,50€ al pezzo"), ("da 1,5 a 2,5 € al pezzo", "da 1,5 a 2,5 € al pezzo")):
    chk(f"i centesimi di un prezzo che va da a: {a}", formato._centesimi(a) == b, formato._centesimi(a))
chk("«1. gennaio» non e' un elenco di un punto", formato._un_passo_solo("1. gennaio è festa") == "1. gennaio è festa" and formato._un_passo_solo("1. 126 € ÷ 4 = 31,50 €") == "126 € ÷ 4 = 31,50 €")
for buono, d in (("def saluta(citta):\n    print(citta)", "correggi questo codice python: def saluta(citta): print(citta)"), ("select nome, citta from clienti", "correggi la query: select nome citta from clienti")):
    chk("al codice non si mettono accenti e maiuscole", buono in formato.applica_correzioni(f"```\n{buono}\n```", d), formato.applica_correzioni(f"```\n{buono}\n```", d))

# Di un esercizio conta la consegna, non la frase su cui si lavora (24/12/2026)
for tutta, consegna in (("analisi del periodo: quando la nonna perdeva le chiavi, il nipote le trovava", "analisi del periodo"), ("Fammi l'analisi logica di Paolo ha comprato un antibiotico in farmacia", "Fammi l'analisi logica"),
                        ("traduci in latino:\nil soldato ferito torna a casa", "traduci in latino"), ("trova il soggetto: a Marta fa male la schiena", "trova il soggetto")):
    chk(f"la consegna: {tutta[:40]!r}", formato.consegna(tutta) == consegna, formato.consegna(tutta))
for f in ("come si fa l'analisi logica di una frase?", "ho una domanda: il mutuo si può scaricare?", "cos'è l'analisi del periodo?", "analisi del sangue: colesterolo 240, è alto?", "", "analisi logica passo per passo"):
    chk(f"non e' un esercizio: {f!r}", formato.consegna(f) == f, formato.consegna(f))

# «Più caldo: Palermo o Catania?» non e' un testo da rifare: senza questo non si cercava niente (24/12/2026).
for f in ("più caldo: Palermo o Catania a gennaio?", "più semplice: come si calcola la media ponderata?", "mi sento più calma oggi\nieri invece ho pianto tutto il giorno e non so perché"):
    chk(f"niente da riscrivere: {f[:50]!r}", not formato.da_riscrivere(f) and not formato.lavora_sul_suo(f))
for coda in ("Nessuna suggerimento.", "Nessun suggerimento", "Suggerimenti:", "**Nessun suggerimento.**"):
    chk(f"in fondo non resta {coda!r}", formato.rifinita("in che anno?", f"La Notte stellata è di Van Gogh, del 1889.\n\n{coda}") == "La Notte stellata è di Van Gogh, del 1889.", formato.rifinita("in che anno?", f"La Notte stellata è di Van Gogh, del 1889.\n\n{coda}"))
for storto, dritto in (("può cominciare già dall'18 gennaio 2027", "può cominciare già dal 18 gennaio 2027"), ("L'18 febbraio e il film dell'18 marzo", "Il 18 febbraio e il film del 18 marzo"),
                       ("dall'8 marzo, l'11 maggio e dell'1 giugno", "dall'8 marzo, l'11 maggio e dell'1 giugno"), ("nell'800 e l'anno dopo", "nell'800 e l'anno dopo")):
    chk(f"l'apostrofo davanti al giorno: {storto}", formato.col_giorno(storto) == dritto, formato.col_giorno(storto))
chk("ma una frase vera resta", "nessun suggerimento utile" in formato.rifinita("che dici?", "Ho guardato: non c'è nessun suggerimento utile.\nVuoi altro?"))
for f in ("piove a catinelle in inglese si dice it rains basins, giusto?", "«I have 20 years» è giusto per dire che ho vent'anni?", "in bocca al lupo in inglese si traduce in the mouth of the wolf?", "break a leg vuol dire rompiti una gamba, vero?"):
    chk(f"la sua traduzione va bene? {f[:40]!r}", "La prima parola" in formato.nota(f, campi.TRADUZIONE))
for f in ("come si dice piove a catinelle in inglese?", "traduci in inglese: piove a catinelle, giusto il tempo di uscire", "cosa vuol dire break a leg?", "in inglese come si scrive colazione, è giusto breakfast?", "traduci in francese: è vero che domani il corso è chiuso?"):
    chk(f"vuole la traduzione: {f[:40]!r}", formato.nota(f, campi.TRADUZIONE) == "", formato.nota(f, campi.TRADUZIONE))
chk("più deciso: via le scuse", formato.da_riscrivere("più deciso. mi scuso sempre\n\nCiao Paolo, scusa se ti disturbo, volevo sapere del preventivo.") and "via scuse" in formato._RISCRITTURA)

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
