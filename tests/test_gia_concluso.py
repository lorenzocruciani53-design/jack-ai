"""«Sì, prenota pure», e i posti li aveva gia' prenotati nella risposta di prima: non si prenota due volte (app/gia_concluso.py, 26/12/2026). AI finta, sito e programma finti.

    python tests/test_gia_concluso.py
"""
import time

from richiesta_intera import R, esci, jack, ver

from app import dopo_la_domanda, elenco_visto as V, gia_concluso as G, modulo_a_posto

CHIESTO = "prenotami un'ora di campo da tennis sul sito circolo-verdolini.test, sabato 9 gennaio alle 17, a nome Dario Lupi, 333 5550142"


class Circolo:
    """Un modulo e la sua conferma. Se il modulo arriva due volte, prenota due volte."""
    CASA, TITOLO = "https://circolo-verdolini.test", "Circolo Tennis Verdolini"
    campi = [("campo di testo", "Giorno"), ("campo di testo", "Ora"), ("campo di testo", "Nome e cognome"), ("campo di testo", "Telefono"), ("casella", "Mandatemi le novità del circolo"), ("pulsante", "Prenota il campo")]

    def __init__(self):
        self.dove, self.dentro, self.spunta, self.partite, self.gesti = "/", {}, False, [], []

    def voci(self):
        fuori = [("link", "Home", ""), ("link", "Prenota", "")]
        if self.dove == "/prenota":
            fuori += [(t, n, ("(spuntata)" if self.spunta else "(non spuntata)") if t == "casella" else f"(contiene «{self.dentro[n]}»)" if self.dentro.get(n) else "") for t, n in self.campi]
        return fuori

    def righe(self):
        if self.dove == "/fatto":
            return ["Campo prenotato", f"Prenotazione CT-{100 + len(self.partite)}", *(f"{k}: {v}" for k, v in self.partite[-1].items())]
        return ["Prenota il campo", *(n for _t, n in self.campi)] if self.dove == "/prenota" else ["Benvenuti al circolo"]

    def pagina(self, nota=""):
        return (f"Browser di Jack, mano 1: «{self.TITOLO}» ({self.CASA}{self.dove}){nota}. Usa questi numeri con pc_browser_clicca (mano 1):\n" + "\n".join(f"{i}. {t}: {n} {d}".rstrip() for i, (t, n, d) in enumerate(self.voci(), 1))
                + "\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join("· " + r for r in self.righe()))

    def fai(self, azione, a):
        self.gesti.append((azione, str(a.get("nome") or a.get("url") or ""), a.get("acceso")))
        if azione == "browser_apri":
            self.dove, self.dentro = "/" + str(a.get("url") or "").split(".test")[-1].strip("/"), {}
        elif azione == "browser_leggi":
            return f"Mano 1: «{self.TITOLO}» ({self.CASA}{self.dove})\n" + "\n".join(self.righe())
        elif azione in ("browser_clicca", "browser_scrivi"):
            voci, nome = self.voci(), str(a.get("nome") or "").partition(": ")[2] or str(a.get("nome") or "")
            t, n, _d = voci[int(a["numero"]) - 1] if a.get("numero") else next((v for v in voci if v[1] == nome), ("", "", ""))
            if not n:
                return f"Errore: Nella pagina non c'è «{nome}»."
            if azione == "browser_scrivi":
                self.dentro[n] = str(a.get("testo") or "")
            elif t == "casella":
                self.spunta = bool(a["acceso"]) if isinstance(a.get("acceso"), bool) else not self.spunta
            elif t == "link":
                self.dove, self.dentro = "/prenota" if n == "Prenota" else "/", {}
                return self.pagina(f" (CONTROLLO: adesso sei su «{self.TITOLO}» ({self.CASA}{self.dove}).)")
            elif t == "pulsante":
                self.partite.append(dict(self.dentro))
                self.dove = "/fatto"
                return self.pagina(f" (CONTROLLO: adesso sei su «{self.TITOLO}» ({self.CASA}/fatto).)")
        return self.pagina()


S = lambda nome, testo: ("pc_browser_scrivi", {"mano": 1, "nome": nome, "testo": testo})  # noqa: E731
C = lambda nome, **altro: ("pc_browser_clicca", {"mano": 1, "nome": nome, **altro})  # noqa: E731
APRE = [("pc_browser_apri", {"mano": 1, "url": "https://circolo-verdolini.test/"})]
DATI = [S("Giorno", "09/01/2027"), S("Ora", "17:00"), S("Nome e cognome", "Dario Lupi"), S("Telefono", "333 5550142")]
TUTTO = (APRE, [C("Prenota")], DATI, [C("Prenota il campo")])
FATTO = "Ho prenotato il campo per sabato 9 gennaio alle 17, a nome Dario Lupi: prenotazione CT-101."


def due_giri(ultima, detto, *mosse, prima_richiesta=CHIESTO):
    """Il primo giro prenota e finisce con «ultima»; nel secondo l'utente dice «detto», e l'AI prova a rifare tutto (o quello che le si dice)."""
    G._FATTI.clear()
    s = Circolo()
    r1, _v = jack(s, prima_richiesta, *TUTTO, ultima)
    ver(len(s.partite) == 1, f"[{detto[:30]}] il primo giro prenota una volta", (s.partite, str(r1)[-400:]))
    storia = [{"role": "user", "content": prima_richiesta}, {"role": "assistant", "content": ultima}]
    r2, volte = jack(s, detto, *(mosse or (*TUTTO, "Non riesco a completare la prenotazione.")), prima=storia, stessa_chat=True)
    return s, str(r2.get("reply")), volte


# ---- il lavoro vero: «Tutto a posto?», «sì, prenota pure»
for ultima, detto in ((f"{FATTO} Tutto a posto?", "sì, prenota pure"), (f"{FATTO} Va bene così?", "ok procedi"), (f"{FATTO}\n\nTi torna tutto?", "Sì"), ("Il modulo è pronto. Vuoi che prenoti il campo?", "sì, prenota pure"),
                      ("Ho compilato tutto. Procedo con la prenotazione?", "si vai"), ("Confermi la prenotazione?", "confermo")):
    s, r, volte = due_giri(ultima, detto)
    ver(len(s.partite) == 1 and not volte, f"«{detto}»: niente seconda prenotazione, e nemmeno una domanda all'AI", (s.partite, len(volte)))
    ver("già fatto" in r and "CT-101" in r and "Non riesco" not in r, f"«{detto}»: gli si dice che è già fatto, col codice", r)
s, r, volte = due_giri(f"{FATTO} Tutto a posto?", "sì, grazie mille")
ver("già fatto" in r and "Non l'ho ripetuto" not in r and len(s.partite) == 1, "a un «sì, grazie» non si parla di ripetere", r)
s, r, volte = due_giri(f"{FATTO} Tutto a posto?", "ok")
ver(r.count("\n") == 0 and len(r) < 200, "e la risposta resta corta", r)

# ---- «C'è qualcos'altro che ti serve?», «sì»: che cosa non l'ha detto. Non si rifa' niente (31/12/2026)
for ultima, detto in ((f"{FATTO}\n\nC'è qualcos'altro che ti serve?", "sì"), (f"{FATTO} Vuoi che faccia altro?", "Sì grazie"), (f"{FATTO} Ti serve altro?", "si")):
    s, r, volte = due_giri(ultima, detto)
    ver(len(s.partite) == 1 and not volte, f"«{ultima[-30:]}», «{detto}»: niente rifatto, e nessuna domanda all'AI", (s.partite, len(volte)))
    ver(r == "Dimmi pure: che cosa ti serve?", f"«{detto}»: gli si chiede che cosa", r)
for ultima, detto in ((f"{FATTO} C'è qualcos'altro che ti serve?", "sì, che tempo fa domani?"), (f"{FATTO} C'è qualcos'altro che ti serve?", "no"), (f"{FATTO} Vuoi che prenoti anche domenica?", "sì"), (FATTO, "sì"), (f"{FATTO} Vuoi che lo segni nel calendario, o che faccia altro?", "sì"), (f"{FATTO} Vuoi che cerchi altro in quel circolo?", "sì"), (f"{FATTO} C'è qualcos'altro che ti serve?", "procedi")):
    ver(G.vuole_altro(detto, ultima) == "", f"«{ultima[-34:]}», «{detto}»: ci pensa l'AI", G.vuole_altro(detto, ultima))
for d in ("C'è qualcos'altro che ti serve?", "Ti serve altro?", "Vuoi che faccia altro?", "Hai bisogno di altro?", "Posso fare altro per te?", "C’è altro che posso fare per te?", "Is there anything else you need?", "Can I help you with anything else?", "Brauchst du noch etwas?",
          "As-tu besoin d'autre chose ?", "¿Necesitas algo más?", "Precisa de mais alguma coisa?"):
    ver(G.solo_cortesia(f"Fatto. {d}"), f"di cortesia: «{d}»")
ver(G.vuole_altro("yes please", "Done. Is there anything else you need?", "en") == "Go ahead: what do you need?" and G.vuole_altro("sì", "Fatto. Ti serve altro?", "nl") == "", "nella lingua della chat; in una lingua che non conosce ci pensa l'AI")
GIA = "L'ho già fatto prima:\n\n- Sul sito del circolo ho prenotato il campo per sabato alle 17.\n- La prenotazione è la CT-101.\n\nTi serve altro?"
s, r, volte = due_giri(f"{FATTO} C'è qualcos'altro che ti serve?", "va bene, fallo", APRE, GIA, *TUTTO, "Ho prenotato il campo.")
ver(len(s.partite) == 1 and "CT-101" in r and "già fatto" in r and "in questa richiesta hai solo letto" not in str(volte), "«L'ho già fatto prima» è vero, e non lo si rimanda a rifarlo", (s.partite, len(volte), r))
s, r, volte = due_giri(f"{FATTO} Vuoi che prenoti anche domenica alle 17?", "sì", APRE, "Ho prenotato il campo anche per domenica alle 17.", "Non l'ho prenotato.", "Non l'ho prenotato.")
ver("hai solo letto" in str(volte) or "Attenzione" in r or "Non l'ho prenotato" in r, "ma se dice di averne prenotato un altro, e ha solo guardato, torna indietro come sempre", (len(volte), r))
G._FATTI.clear()
s = Circolo()
r, volte = jack(s, "sì", APRE, GIA, "Non l'ho prenotato.", "Non l'ho prenotato.", prima=[{"role": "user", "content": CHIESTO}, {"role": "assistant", "content": "Vuoi che prenoti il campo?"}])
ver(not s.partite and r["reply"] != GIA, "e «l'ho già fatto» senza averlo mai fatto non passa", (len(volte), r["reply"]))
s, r, volte = due_giri(f"{FATTO} C'è qualcos'altro che ti serve?", "va bene, fallo", *TUTTO, "Ho prenotato il campo.")
ver(len(s.partite) == 1 and G.FERMO in str(volte[-1]), "e se rifà tutto lo stesso, «qualcos'altro» non apre la porta a una seconda prenotazione", (s.partite, r))
s, r, volte = due_giri(f"{FATTO} C'è qualcos'altro che ti serve?", "va bene, fallo", APRE, "L'ho già pagato con la tua carta, tutto a posto.", "Non ho pagato niente.", "Non ho pagato niente.")
ver("già pagato" not in r, "e «già pagato» non lo si crede mai", r)

# ---- quando invece si va avanti
s, r, volte = due_giri(f"{FATTO} Vuoi che ne prenoti un altro uguale?", "sì, prenota pure", *TUTTO, "Fatto, prenotato anche il secondo.")
ver(len(s.partite) == 2, "ne vuole un altro uguale: si prenota", (s.partite, r))
s, r, volte = due_giri(f"{FATTO} Tutto a posto?", "sì, e prenotane un'altra uguale per mia sorella", *TUTTO, "Fatto, anche per lei.")
ver(len(s.partite) == 2, "lo dice lui che ne vuole un'altra", (s.partite, r))
s, r, volte = due_giri(f"{FATTO} Tutto a posto?", "sì, prenota pure anche domenica alle 10", APRE, [C("Prenota")], [S("Giorno", "10/01/2027"), S("Ora", "10:00"), *DATI[2:]], [C("Prenota il campo")], "Prenotato anche domenica alle 10.")
ver(len(s.partite) == 2 and s.partite[-1]["Ora"] == "10:00", "un altro giorno è un'altra prenotazione", (s.partite, r))
s, r, volte = due_giri("Il campo è prenotato. Vuoi che prenoti il ritorno?", "sì", "Per il ritorno mi serve l'ora.")
ver(bool(volte), "«Vuoi che prenoti il ritorno?»: del ritorno non sa niente, e ci pensa l'AI", r)
tutto = "\n".join(str(m["content"]) for m in volte[0])
ver("GIA' FATTO nella risposta di prima" in tutto and "CT-101" in tutto, "ma l'AI sa che cosa è già partito", tutto[-1500:])
s, r, volte = due_giri(f"{FATTO} Non sono riuscito a mettere il telefono: manca. Procedo lo stesso?", "sì", "Va bene.")
ver(bool(volte), "se Jack ha detto che manca qualcosa non si risponde «già fatto»", r)

# ---- la stessa richiesta scritta di nuovo, o l'AI che rimanda il modulo uguale
s, r, volte = due_giri(FATTO, "ma il campo da tennis l'hai prenotato davvero? controlla sul sito", *TUTTO, "Ho rifatto la prenotazione.")
ver(len(s.partite) == 1 and G.FERMO in str(volte[-1]), "chiede se l'ha fatto, e l'AI rimandava il modulo uguale: fermata", (s.partite, r))
ver("Attenzione: era già fatto, e non l'ho ripetuto." in r, "e la verità sta in fondo alla risposta", r)
ver("non l'ho premuto" not in r, "senza aggiungere che «Prenota il campo» non è stato premuto e che non è salvato: era già partito (27/12/2026)", r)
s, r, volte = due_giri(FATTO, "prenota di nuovo lo stesso campo, uguale", *TUTTO, "Fatto, ce ne sono due.")
ver(len(s.partite) == 2, "«di nuovo»: lo vuole", (s.partite, r))
G._FATTI.clear()
s = Circolo()
r, volte = jack(s, CHIESTO, *TUTTO, *TUTTO, FATTO)
ver(len(s.partite) == 1 and "gia' mandato poco fa" in str(volte[-1]), "nella stessa risposta l'AI ricomincia da capo: il secondo modulo non parte", (s.partite, str(volte[-1])[-900:]))
ver("Attenzione" not in str(r.get("reply")) or "già fatto" in str(r.get("reply")), "e la risposta giusta resta giusta", r.get("reply"))

# ---- «Rigenera»: la stessa richiesta riparte, senza niente prima
s = Circolo()
jack(s, CHIESTO, *TUTTO, FATTO)
r, volte = jack(s, CHIESTO, *TUTTO, "Non riesco a prenotare.", stessa_chat=True)
ver(len(s.partite) == 1 and "è già fatto" in r["reply"] and "CT-101" in r["reply"], "«Rigenera»: non si prenota un'altra volta, e lo dice", (s.partite, r["reply"]))

# ---- un'altra chat, o ore dopo
G._FATTI.clear()
s = Circolo()
jack(s, CHIESTO, *TUTTO, FATTO)
storia = [{"role": "user", "content": CHIESTO}, {"role": "assistant", "content": f"{FATTO} Tutto a posto?"}]
ver(G.risposta("prova_diverso", "c1", "sì", CHIESTO, storia[1]["content"]) != "" and G.risposta("prova_diverso", "c2", "sì", CHIESTO, storia[1]["content"]) == "" and G.risposta("un_altro", "c1", "sì", CHIESTO, storia[1]["content"]) == "",
    "vale solo per questa chat e per questo utente")
ver(G.risposta("prova_diverso", "c1", "sì", "che tempo fa domani?", storia[1]["content"]) == "", "e solo per la risposta appena prima")
for r_ in G._FATTI[("prova_diverso", "c1")]:
    ver("Lupi" not in str(r_["valori"]) and "5550142" not in str(r_["valori"]), "dei dati dell'utente in memoria resta solo un'impronta", r_["valori"])
    r_["quando"] -= G.DURA + 1
ver(G.risposta("prova_diverso", "c1", "sì", CHIESTO, storia[1]["content"]) == "" and not G._FATTI, "dopo qualche ora si dimentica")
for i in range(G.MASSIMO_CHAT + 20):
    G._segna({"username": "u", "conv_id": f"k{i}"}, {"quando": time.time()})
ver(len(G._FATTI) == G.MASSIMO_CHAT, "e la memoria non cresce all'infinito", len(G._FATTI))
G._FATTI.clear()

# ---- le lingue
for lingua, ultima, detto, atteso in (("en", "The court is booked. Is everything ok?", "yes, go ahead", "already done"), ("de", "Der Platz ist gebucht. Alles in Ordnung?", "ja, bitte", "schon erledigt"), ("fr", "C'est réservé. C'est bon ?", "oui, vas-y", "déjà fait"),
                                      ("es", "Está reservado. ¿Todo bien?", "sí, adelante", "ya está hecho"), ("pt", "Está reservado. Tudo certo?", "sim, pode", "já está feito")):
    G._FATTI[("u", "k")] = [{"quando": time.time(), "turno": 1, "detto": "x", "dove": "circolo-verdolini.test", "bottone": "Prenota il campo", "dice": ["Campo prenotato", "CT-101"], "valori": {}, "ancora": False}]
    r = G.risposta("u", "k", detto, "x", ultima, lingua)
    ver(atteso in r and "CT-101" in r, f"in {lingua}", r)
ver(G.risposta("u", "k", "sì", "x", "Tutto a posto?", "ja") == "", "una lingua che non sappiamo: ci pensa l'AI")
G._FATTI.clear()

# ---- che cos'è un sì
for detto in ("sì", "Si", "ok", "okay grazie", "sì, prenota pure", "va bene così", "perfetto, procedi", "Sì, confermo!", "certo, vai", "yes please", "ja, genau", "sí, está bien", "ok 👍", "va bene, manda pure", "sì sì"):
    ver(G.solo_un_si(detto), f"è un sì: {detto}")
for detto in ("sì, ma siamo in 5", "sì, un'altra", "no", "grazie", "sì, alle 18", "sì, anche per Marco", "ok ma cambia il telefono", "sì?", "prenota un tavolo per domani", "", "sì, quello di Paolo", "va bene domani", "non va bene", "sì, ma senza il pranzo"):
    ver(not G.solo_un_si(detto), f"non è un sì e basta: {detto}")
for domanda in ("Fatto. Tutto a posto?", "Va bene così?", "Ti torna?", "È tutto corretto?", "Ho finito, ok?", "Confermi?", "Is that right?", "Passt das so?", "C'est bon ?", "¿Está bien así?"):
    ver(G._VA_BENE.search(G._ultima_domanda(domanda)), f"chiede se va bene: {domanda}")
for domanda in ("Vuoi che aggiunga il pranzo?", "Quale Conti intendi?", "A che ora?", "Per quante persone?", "Va bene se metto il 12?", "Ti serve altro?", "Preferisci mattina o pomeriggio?"):
    ver(not G._VA_BENE.search(G._ultima_domanda(domanda)), f"chiede un'altra cosa: {domanda}")

# ---- nel programma del computer: «Registra»
PAGA = "nel programma del condominio registra il pagamento di Verdolini, 64 euro"
COL = "Interno | Nome | Quota | Stato"


def finestra(importo, scelta=3, riga="3 | Verdolini Sara | 64,00 euro | Da pagare"):
    altre = {3: riga, 4: "4 | Longo Fabio | 64,00 euro | Da pagare"}
    return (f"Adesso, finestra «Condominio Facile 5» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: {COL})\n" + "\n".join(f"{i - 2}. voce di elenco: {r}{' (scelta)' if i == scelta else ''}" for i, r in altre.items())
            + f"\n3. campo di testo: Importo (contiene «{importo}»)\n4. campo di testo: Causale (contiene «quota di dicembre»)\n5. pulsante: Registra il pagamento")


def programma(testo, chiesto, prima=(), conv="c9"):
    s = {"pc_id": "p", "username": "u", "conv_id": conv, "chiesto": chiesto, "user_message": chiesto, "messages": [{"role": "user", "content": chiesto}], "letti_pc": [testo], "detti_prima": list(prima), "sul_pc": True}
    V.segna(s, "p", "schermo_elementi", {}, {"ok": True, "testo": testo})
    return s


A = {"numero": 5, "nome": "Registra il pagamento"}
ESITO = "Cliccato «Registra il pagamento». (CONTROLLO: il programma ha risposto «Pagamento registrato, ricevuta 418». Aveva solo «OK», e l'ho gia' chiuso.)"


def registra(s, esito=ESITO):
    righe = [V.crude(s, "pc_clicca_elemento", A).get(n, "") for n in V.righe_scelte(s, "pc_clicca_elemento", A)]
    G.premuto(s, "pc_clicca_elemento", A, esito, V._elenco(s, "pc_clicca_elemento", A), righe)


G._FATTI.clear()
registra(programma(finestra("64,00"), PAGA))
DOPO = [("user", PAGA), ("assistant", "Ho registrato il pagamento di Verdolini, 64 euro. Tutto a posto?")]
ver("ricevuta 418" in G.risposta("u", "c9", "sì", PAGA, DOPO[1][1]) and "il programma" in G.risposta("u", "c9", "sì", PAGA, DOPO[1][1]), "anche un programma: «sì» non registra due volte", G.risposta("u", "c9", "sì", PAGA, DOPO[1][1]))
s = programma(finestra("64,00"), "sì", DOPO)
no = G.fermo(s, "pc_clicca_elemento", A)
ver(no.startswith(G.FERMO) and "ricevuta 418" in no, "e se l'AI ci riprova si ferma", no)
ver(G.verita(s, "Non sono riuscito a registrarlo.").startswith("Bene, è già fatto") and G.verita(s, "Era già registrato.") == "Era già registrato.", "la risposta dice il vero", G.verita(s, "Non sono riuscito a registrarlo."))
ver(G.fermo(programma(finestra("64,00", scelta=4), "registra 64 euro anche per Longo", DOPO), "pc_clicca_elemento", A) == "", "un'altra riga scelta, gli stessi 64 euro: si registra")
ver(G.fermo(programma(finestra("64,00", scelta=4), "adesso Longo, 64 euro", DOPO), "pc_clicca_elemento", A) == "", "una richiesta nuova in un programma non si ferma mai")
ver(G.fermo(programma(finestra("64,00"), PAGA), "pc_clicca_elemento", A).startswith(G.FERMO), "la stessa frase un'altra volta («Rigenera»): non si registra due volte")
ver(G.fermo(programma(finestra("64,00"), "sì", [("user", PAGA), ("assistant", "Fatto. Vuoi che registri anche quello di Longo?")]), "pc_clicca_elemento", A) == "", "«anche quello di Longo?» «sì»: si va avanti")
for che, esito in (("rifiutato", "NON ACCETTATO: hai premuto «Registra il pagamento», ma il programma ha risposto «Manca l'importo»"), ("non premuto", "NON PREMUTO: prima controlla."), ("a vuoto", "SENZA EFFETTO. Cliccato."),
                   ("si lamenta", "Cliccato «Registra il pagamento». (CONTROLLO: il programma ha risposto «Importo non valido». Aveva solo «OK», e l'ho gia' chiuso.)")):
    G._FATTI.clear()
    registra(programma(finestra("64,00"), PAGA), esito)
    ver(not G._FATTI, f"{che}: non è fatto, e non si ricorda", G._FATTI)
G._FATTI.clear()

# ---- «Tutto a posto?» «sì»: la richiesta di prima non riparte
registra(programma(finestra("64,00"), PAGA))
s = programma(finestra("64,00"), "sì", DOPO)
ver(dopo_la_domanda.aspettava(s) == "", "la richiesta di prima non riparte da capo", dopo_la_domanda.aspettava(s))
G._FATTI.clear()
s = programma(finestra("64,00"), "sì", [("user", PAGA), ("assistant", "Devo registrare 64 euro per Verdolini. Procedo?")])
ver(dopo_la_domanda.aspettava(s) == PAGA, "ma se non era ancora fatto sì", dopo_la_domanda.aspettava(s))

# ---- «Mandatemi le novità» non è il pulsante che manda, e chi ha detto di no non se la trova spuntata
NO = CHIESTO + ". le novità non mandarmele"
for clic in (C("Mandatemi le novità del circolo"), C("casella: Mandatemi le novità del circolo"), C("Mandatemi le novità del circolo", acceso=True), ("pc_browser_clicca", {"mano": 1, "numero": 7})):
    G._FATTI.clear()
    s = Circolo()
    r, volte = jack(s, NO, APRE, [C("Prenota")], [*DATI, clic], [C("Prenota il campo")], FATTO)
    ver(len(s.partite) == 1 and not s.spunta, f"non spuntata, col clic {clic[1]}", (s.spunta, s.gesti[-6:]))
    s = Circolo()
    s.spunta = True
    r, volte = jack(s, NO, APRE, [C("Prenota")], [*DATI, clic], [C("Prenota il campo")], FATTO)
    ver(not s.spunta, f"   e se il sito la dà già spuntata, tolta ({clic[1]})", (s.spunta, s.gesti[-6:]))
G._FATTI.clear()
s = Circolo()
r, volte = jack(s, CHIESTO + ". e mandatemi pure le novità del circolo", APRE, [C("Prenota")], [*DATI, C("Mandatemi le novità del circolo")], [C("Prenota il campo")], FATTO)
ver(s.spunta, "chi le vuole, invece, le riceve", s.gesti[-6:])
ver(modulo_a_posto._bottone({"nome": "casella: Mandatemi le novità"}) == "" and modulo_a_posto._bottone({"nome": "pulsante: Manda il modulo"}) == "Manda il modulo", "una casella non è mai «il pulsante che sta per premere»")

# ---- quello che ha trovato chi ha riletto (27/12/2026)
# «me ne servono due», «prenotalo due volte»: la seconda la vuole lui. Prima veniva fermata, con «era già fatto, e non l'ho ripetuto».
for detto in ("me ne servono due, fanne una identica", "prenotane due, non una sola", "raddoppia la prenotazione", "ne voglio 2, prenota ancora", "fammi la stessa prenotazione, ce ne vogliono due", "serve un campo in più, uguale", "prenotalo due volte", "fanne un duplicato",
              "fammene due", "book it twice"):
    ver(bool(G._UN_ALTRO.search(G._detto(detto))), f"ne vuole un altro: {detto}")
for detto in (CHIESTO, "sì, prenota pure", "ok", "sì, grazie", "ma il campo da tennis l'hai prenotato davvero? controlla sul sito", "conferma la prenotazione per 4 persone", "prenota una camera doppia per sabato", "per le persone 4 va bene"):
    ver(not G._UN_ALTRO.search(G._detto(detto)), f"non ne chiede un altro: {detto[:60]}")
for detto in ("me ne servono due, fanne una identica", "prenotalo due volte, siamo in otto e ci servono due campi"):
    s, r, volte = due_giri(FATTO, detto, *TUTTO, "Fatto, ho prenotato anche il secondo campo.")
    ver(len(s.partite) == 2 and "Attenzione" not in r, f"«{detto[:40]}»: la seconda parte, e non si dice «era già fatto»", (s.partite, r))


# Il giorno e l'ora si scelgono con un link, e nel modulo restano nome e telefono: domenica aveva «gli stessi dati» di sabato, e non partiva.
class Orari(Circolo):
    ORE = ["sabato 9 gennaio ore 17:00", "domenica 10 gennaio ore 10:00"]
    campi = [("campo di testo", "Nome e cognome"), ("campo di testo", "Telefono"), ("pulsante", "Prenota il campo")]
    scelto = ""

    def voci(self):
        if self.dove == "/prenota":
            return [("link", "Cambia orario", ""), *((t, n, f"(contiene «{self.dentro[n]}»)" if self.dentro.get(n) else "") for t, n in self.campi)]
        return [("link", o, "") for o in self.ORE] if self.dove == "/" else [("link", "Home", "")]

    def righe(self):
        if self.dove == "/fatto":
            return ["Campo prenotato", self.partite[-1]["quando"], f"Prenotazione CT-{100 + len(self.partite)}"]
        return ["Scegli un orario libero", *self.ORE] if self.dove == "/" else [f"Hai scelto: {self.scelto}", "Nome e cognome", "Telefono"]

    def fai(self, azione, a):
        if azione == "browser_clicca":
            voci, nome = self.voci(), str(a.get("nome") or "").partition(": ")[2] or str(a.get("nome") or "")
            t, n, _d = voci[int(a["numero"]) - 1] if a.get("numero") else next((v for v in voci if v[1] == nome), ("", "", ""))
            if t == "link" and n in self.ORE:
                self.dove, self.scelto, self.dentro = "/prenota", n, {}
                return self.pagina(f" (CONTROLLO: adesso sei su «{self.TITOLO}» ({self.CASA}/prenota).)")
            if t == "pulsante":
                self.dentro = {**self.dentro, "quando": self.scelto}
        return super().fai(azione, a)


SABATO = "prenotami il campo da tennis su circolo-verdolini.test sabato 9 gennaio alle 17, a nome Dario Lupi, 333 5550142"
CHI_E = [S("Nome e cognome", "Dario Lupi"), S("Telefono", "333 5550142")]
PRESO = "Ho prenotato il campo per sabato 9 gennaio alle 17: prenotazione CT-101."


def col_link(detto, quale):
    """Sabato e' prenotato; poi l'utente dice «detto», e l'AI sceglie l'orario numero «quale» e rimanda il modulo con lo stesso nome e lo stesso telefono."""
    G._FATTI.clear()
    s = Orari()
    jack(s, SABATO, APRE, [C(Orari.ORE[0])], CHI_E, [C("Prenota il campo")], PRESO)
    r, volte = jack(s, detto, APRE, [C(Orari.ORE[quale])], CHI_E, [C("Prenota il campo")], "Prenotato.", "Prenotato.", prima=[{"role": "user", "content": SABATO}, {"role": "assistant", "content": PRESO}], stessa_chat=True)
    return s, str(r.get("reply")), volte


for detto in ("adesso prenotami il campo domenica 10 alle 10, stessi dati", "prenota il campo da tennis per domenica 10 gennaio alle 10 a nome Dario Lupi, 333 5550142"):
    s, r, volte = col_link(detto, 1)
    ver([p["quando"] for p in s.partite] == Orari.ORE and "Attenzione" not in r, f"un altro giorno, scelto con un link: parte ({detto[:45]})", (s.partite, r))
for detto, perche in ((SABATO, "la stessa frase un'altra volta"), ("ma il campo l'hai prenotato davvero? controlla sul sito", "chiede solo se e' fatto"), ("allora prenotalo: sabato 9 alle 17", "ripete il giorno di prima")):
    s, r, volte = col_link(detto, 0)
    ver(len(s.partite) == 1 and G.FERMO in str(volte[-1]), f"lo stesso giorno, con lo stesso link, resta fermato: {perche}", (s.partite, r))
for prima, adesso, altro in ((SABATO, "adesso prenotami il campo domenica 10 alle 10, stessi dati", True), (SABATO, "ho detto alle 18", True), (SABATO, "prenotalo anche per cena", True), (SABATO, "sì, prenota pure per sabato 9 alle 17", False),
                             (SABATO, "prenotalo per le 17:00 di sabato", False), (SABATO, "ma il campo l'hai prenotato davvero?", False), (SABATO, SABATO, False), ("", "", False)):
    ver(G._altro_giorno(prima, adesso) is altro, f"{'un altro giorno o un' + chr(39) + 'altra ora' if altro else 'niente di nuovo'}: {adesso[:50]}")


# Il sito prende il modulo e risponde di no con parole gentili: non e' «fatto», e a chi riprova non si dice «è già fatto: il sito ha risposto «Spiacenti…»».
class Pieno(Circolo):
    no = ()

    def righe(self):
        return list(self.no) if self.dove == "/fatto" else super().righe()


for no in (["Spiacenti, per la data inserita non ci sono posti disponibili"], ["Grazie, ma per questa data siamo al completo"], ["Richiesta ricevuta, ma il campo non è disponibile: scegli un altro orario"], ["Grazie per la richiesta", "Sabato 9 gennaio siamo al completo"]):
    G._FATTI.clear()
    s = Pieno()
    s.no = no
    r, volte = jack(s, CHIESTO, *TUTTO, "Il sito dice che non c'è posto.")
    ver(not G._FATTI and G.risposta("prova_diverso", "c1", "sì, prenota pure", CHIESTO, "Il sito dice che non c'è posto. Riprovo?") == "", f"«{no[0][:45]}»: un no gentile non e' una prenotazione fatta", dict(G._FATTI))
    r, volte = jack(s, CHIESTO, *TUTTO, "Il sito dice ancora che non c'è posto.", stessa_chat=True)
    ver(len(s.partite) == 2 and G.FERMO not in str(volte[-1]) and "già fatto" not in str(r.get("reply")), "   e chi riprova non si sente dire che è già fatto", (len(s.partite), r.get("reply")))
G._FATTI.clear()

# ---- veloce anche con testi enormi
t0 = time.perf_counter()
for brutto in ("sì " * 5000, "a" * 20000, "?" * 20000, "tutto " * 4000 + "?", " " * 20000 + "?", "va bene " * 3000 + "?", ("\n" * 50 + "x") * 300 + "?"):
    G.solo_un_si(brutto), G._ultima_domanda(brutto), G._VA_BENE.search(brutto[-400:]), G._finito(brutto), G._UN_ALTRO.search(brutto[:4000])
ver(time.perf_counter() - t0 < 1.0, "veloce", time.perf_counter() - t0)
_ = R
for prima_, adesso_, altro in (("prenota un tavolo per sabato 9 gennaio alle 20:30 per quattro","sì, prenota per 4 persone",0),("prenota sabato 9 alle 20:30","conferma per sabato sera",0),("prenota sabato 9 alle 17","adesso prenotami il campo domenica 10 alle 10",1),("prenota sabato alle 17","prenota sabato alle 18",1),("prenota il 9 gennaio","prenota il 10 gennaio",1),("prenota il 9/1 alle 20.30","ok vai, il 9 gennaio alle 20:30",0),("prenota il campo sabato","fallo per domani",1)):
    ver(G._altro_giorno(prima_, adesso_) is bool(altro), f"{'un altro giorno' if altro else 'la stessa prenotazione'}: «{adesso_}»")
# un sì che ripete la richiesta di prima, a lavoro finito (27/12/2026)
PRIMA_ = "Una mamma ci ha regalato cinque giochi e nei Documenti c'è la lettera dove ha scritto le caratteristiche. Me li metti nel catalogo? Quelli nuovi stanno nello scaffale D."
for detto_, si_ in (("Sì sì, metti tutto come c'è scritto nella lettera!", True), ("Ok, metti i giochi nel catalogo", True), ("Sì, e poi stampami l'elenco", False), ("Sì, ma cambia lo scaffale", False), ("Sì, mettine altri due", False),
                    ("Metti tutto nel catalogo", False), ("Sì, avvisa la mamma su WhatsApp", False), ("Sì, 3 copie", False), ("sì " * 5000, False)):
    ver(G._ripete(detto_, PRIMA_) is si_, f"{'ripete la richiesta di prima' if si_ else 'chiede altro'}: «{detto_[:60]}»")
esci()
