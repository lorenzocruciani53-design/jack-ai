"""«Il file è pronto. Vuoi che lo apra, che lo stampi o che lo sposti?», «sì»: quello che aveva chiesto è finito, e il sì vale per l'offerta (30/12/2026, con un'AI vera: la risposta giusta tornava indietro cinque volte). AI, disco e Blocco note finti.

    python tests/test_offerta_accettata.py
"""
from scritto_in_chat import R, chiedi  # noqa: F401  (vuota le chiavi: va per primo)

from richiesta_intera import Sito, esci, ver as _ver

from app import azioni_pc, dopo_la_domanda as D, estranei as E, fine_lavoro as F, lo_fa_jack as L, verita as V

def ver(nome, va, extra=""):
    _ver(va, nome, extra)


Q = "cerca le tre spiagge più belle del Salento e salvami un file di testo sul desktop con nome e perché"
DENTRO = "**Le tre spiagge più belle del Salento**\n\n1. **Pescoluse (Salve, Lecce)** — «Maldive del Salento», sabbia bianca e finissima.\n2. **Punta Prosciutto (Porto Cesareo, Lecce)** — sabbia bianca, dune e acqua trasparente.\n3. **Porto Selvaggio (Nardò, Lecce)** — area naturale protetta con pineta."
OFFRE = "Vuoi che apra il file davanti a te, che lo stampi o che lo sposti in un'altra cartella?"
PRONTO = f"Il file è pronto sul desktop: «Tre spiagge più belle del Salento.txt».\n\n{DENTRO}\n\nTutte le informazioni le ho prese da viaggi.corriere.it e da altre guide sul Salento. {OFFRE}"
STORIA = [{"role": "user", "content": Q}, {"role": "assistant", "content": PRONTO}]


class BloccoNote(Sito):
    """Il file aperto nel Blocco note, coi suoi menu; nel resto è il sito di sempre."""
    def __init__(self):
        super().__init__()
        self.gesti = []

    def fai(self, azione, a):
        self.gesti.append((azione, dict(a)))
        if azione in ("apri", "apri_file", "apri_programma", "file_apri") or "apri" in azione and "browser" not in azione:
            return ("Aperto Desktop/Tre spiagge più belle del Salento.txt (C:\\Users\\Prova\\Desktop\\Tre spiagge più belle del Salento.txt).\n\nAdesso, finestra «Tre spiagge più belle del Salento.txt - Notepad» (usa questi numeri con pc_clicca_elemento):\n"
                    "1. campo di testo: Text Editor (contiene «Le tre spiagge più belle del Salento 1. Pescoluse (Salve, Le») [cursore qui]\n2. testo:   Ln 1, Col 1\n3. testo:  100%\n4. testo:  UTF-8\n5. voce di menu: Format\n"
                    "Nei menu di questo programma, anche se adesso sono chiusi, ci sono (si scelgono con pc_clicca_elemento, solo «nome» con tutta la strada, per esempio «Edit > Undo»):\n- Edit: Search with Bing... (adesso spento), Time/Date\n- View > Zoom: Restore Default Zoom\n- Help: View Help, Send Feedback")
        return super().fai(azione, a)


APRE = [("pc_apri", {"cosa": "Desktop/Tre spiagge più belle del Salento.txt", "spiegazione": "apro il file", "pc": "PC1"})]


def scena(detto, *risposte, storia=STORIA, apre=APRE):
    s = BloccoNote()
    r, volte, visti = chiedi(detto, *([apre] if apre else []), *risposte, sempre="Non dovevo arrivare fin qui.", sito=s, storia=storia, modo="auto", disco={"Desktop/Tre spiagge più belle del Salento.txt": DENTRO})
    note = [m["content"] for m in visti[-1] if m["role"] == "user" and str(m["content"]).startswith("(Controllo automatico")] if visti else []
    return r["reply"], volte, note, s


print("1. la risposta giusta resta, qualunque delle quattro abbia scritto l'AI")
for i, risposta in enumerate((
        f"Ecco il contenuto del file appena aperto:\n\n{DENTRO}\n\nVuoi che lo stampi, che lo sposti in un'altra cartella o che lo lasci così?",
        f"Il file c'era già sul desktop e l'ho aperto. Ecco cosa c'è scritto dentro:\n\n{DENTRO}\n\nVuoi che lo stampi o che lo sposti in un'altra cartella?",
        f"Il file è già sul desktop e l'ho aperto. Ecco cosa c'è scritto:\n\n{DENTRO}\n\nIl lavoro è finito. Non c'è niente altro da cambiare, a meno che tu non voglia che lo stampi o che lo sposti in un'altra cartella.",
        f"Il lavoro è già completato: il file è sul desktop e l'ho appena aperto davanti a te.\n\nEcco cosa c'è scritto dentro:\n\n{DENTRO}\n\nNon c'è altro da fare sul PC.")):
    for si in ("sì", "ok, aprilo"):
        detta, volte, note, _s = scena(si, risposta)
        ver(f"{i + 1}, «{si}»: due passi e basta", volte == 2 and not note, (volte, [n[:160] for n in note]))
        ver(f"{i + 1}, «{si}»: niente «ho solo guardato» sotto", "solo guardato" not in detta and "Pescoluse" in detta, detta[-220:])

print("2. con le tre alternative non stampa e non sposta da solo")
detta, volte, note, s = scena("sì", f"L'ho aperto.\n\n{DENTRO}\n\nVuoi che lo stampi?")
ver("solo aperto", not [g for g in s.gesti if any(p in str(g).lower() for p in ("stampa", "sposta"))], s.gesti)

print("3. quando il lavoro NON è finito, il sì vale per quello che aveva chiesto")
for q, r, si in (("iscrivimi al corso di nuoto della piscina Verdolini", "Ho compilato il modulo con i tuoi dati. Vuoi che lo invii?", "sì"),
                 ("prenotami un tavolo alla Trattoria Verdolini per domani alle 20", "Ho trovato il sito. Vuoi che compili il modulo?", "sì"),
                 ("scrivi la lettera di disdetta della palestra e mandala", "Ho salvato la lettera sul desktop. Vuoi che la mandi alla palestra?", "sì"),
                 ("rinomina le foto delle vacanze e mettile in ordine", "Non sono riuscito a rinominarne due. Vuoi che le apra?", "sì"),
                 ("aggiungi la spesa di oggi al foglio", "Per ora ho solo aperto il foglio. Vuoi che la scriva in fondo?", "sì"),
                 ("trova il file della spesa e aprilo", "Il file è pronto. Vuoi che lo apra?", "sì"),
                 (Q, PRONTO, "e le spiagge del Gargano?"), (Q, PRONTO, "no grazie, cercami un volo per Parigi"), (Q, PRONTO, "adesso scrivimi una poesia sul mare e salvala")):
    stato = {"chiesto": si, "user_message": si, "detti_prima": [("user", q), ("assistant", r)], "sul_pc": True}
    ver(f"«{q[:44]}» … «{r[-34:]}» «{si[:26]}»", not D.gia_finito(stato), r)
    if si == "sì":
        ver("  e la richiesta di prima resta fra quello che ha chiesto", q in E.chiesto(stato) and q in E.chiesto_da_lui(stato), E.chiesto(stato)[:200])

print("4. quando è finito, vale solo l'offerta")
for q, r, si in ((Q, PRONTO, "sì"), (Q, PRONTO, "ok aprilo"), (Q, PRONTO, "sì, stampalo"), ("rinomina le foto delle vacanze", "Fatto: ho rinominato 12 foto. Vuoi che ti apra la cartella?", "sì grazie"),
                 ("convertimi il pdf in word", "Il documento è pronto. Vuoi che lo apra o che lo sposti in una cartella?", "aprilo"),
                 ("crea un foglio con le spese di dicembre", "Il foglio «Spese dicembre.xlsx» è pronto con 14 righe.\n\n```scelta\nVuoi che lo apra?\n- Sì, aprilo\n- No, va bene così\n```", "Sì, aprilo"),
                 ("scrivimi la lettera di disdetta della palestra e salvala", "Fatto. Ho salvato la lettera sul desktop. Vuoi che la apra?", "va bene")):
    stato = {"chiesto": si, "user_message": si, "detti_prima": [("user", q), ("assistant", r)], "sul_pc": True}
    ver(f"«{q[:40]}» … «{si}»", D.gia_finito(stato), r[-80:])
    ver("  la richiesta di prima non riparte", q not in E.chiesto(stato) and q not in E.chiesto_da_lui(stato) and q not in E.detto_da_lui(stato) and not D.aspettava(stato), E.chiesto(stato)[:200])
    ver("  e resta quello che ha detto Jack", E._senza_i_no(r)[-40:].strip("`\n -") in E.chiesto(stato) and "No, va bene così" not in E.chiesto(stato), E.chiesto(stato)[-160:])

print("5. «c'è scritto» si legge, «non c'è altro da fare» non è «non lo trovo»")
S = {"chiesto": "salvami un file sul desktop", "fatti_pc": [("pc_apri", "{}", "Aperto")]}
for vuole, t in ((0, "Ecco cosa c'è scritto dentro:"), (0, "Nel contratto è scritto che scade a marzo."), (0, "Le istruzioni sono scritte sul retro."), (1, "Il testo è stato scritto nel file."), (1, "La scheda è stata corretta."), (1, "Ho salvato il file.")):
    ver(t, bool(F._racconta(S, t)) == bool(vuole), F._racconta(S, t))
for vuole, t in ((0, "Non c'è niente altro da cambiare, a meno che tu non voglia che lo stampi."), (0, "Non c'è altro da fare sul PC."), (0, "Non c’è niente da cambiare: è già lì."), (0, "Non serve altro."), (1, "Il file non c'è."), (1, "Non c'è niente nella cartella."),
                 (1, "Nella pagina non trovo il prezzo, e non c'è altro da fare.")):
    ver(t, bool(F._NON_LO_VEDE.search(F._NIENTE_DA_FARE.sub(" ", t))) == bool(vuole))
ver("«apri la cartella» e «vuoi che la apra?»: la stessa cosa", azioni_pc.chiede_quello("La cartella è lì. Vuoi che la apra?", "apri la cartella delle foto"))

print("6. un'offerta in fondo a una risposta completa non è una cosa già chiesta (tre idraulici, e Jack voleva scrivere a uno di loro)")
IDRAULICI = "mi perde il rubinetto, trovami tre idraulici a Bologna col numero di telefono"
for vuole, q, r in ((0, IDRAULICI, "Eccoli. Vuoi che ti scriva un messaggio pronto da mandare a uno di loro su WhatsApp, o che ne cerchi altri in un quartiere di Bologna?"), (0, "trovami una pizzeria a Lecce", "Ecco. Vuoi che ti apra il sito?"),
                    (0, "quanto dista Bari da Lecce?", "Circa 150 km. Vuoi che ti apra la mappa?"), (1, "scrivi a Marco che arrivo tardi", "Il messaggio è pronto. Vuoi che lo mandi a Marco?"), (1, "manda una mail al capo per le ferie", "Vuoi che ti scriva la mail?"),
                    (1, "apri spotify", "Vuoi che ti apra Spotify?"), (1, "chiudi whatsapp", "Vuoi che proceda?"), (1, "rispondi a Lucia", "Vuoi che ti scriva la risposta?")):
    stato = {"chiesto": q, "user_message": q, "detti_prima": [], "pc_utente": [{"acceso": True}], "luogo_pc": {"pc": "p"}, "sul_pc": False}
    ver(f"«{q[:40]}» … «{r[-44:]}»", bool(V._mandato_o_chiede(stato, r)) == bool(vuole), V._mandato_o_chiede(stato, r)[:120])
stato = {"chiesto": "sì", "user_message": "sì", "detti_prima": [("user", "scrivi a Marco che arrivo tardi"), ("assistant", "Vuoi che lo mandi?")], "pc_utente": [{"acceso": True}], "luogo_pc": {"pc": "p"}, "sul_pc": False}
ver("«sì» a «Vuoi che lo mandi?»: non lo si chiede due volte", bool(V._mandato_o_chiede(stato, "Vuoi che lo mandi adesso?")))

print("7. «Vuoi che lo apro, o che aggiunga altro?», «sì»: lo apre, e nessuno cerca «sì» sul web")
SALVATO = "Ho salvato sul desktop il file **Tre spiagge più belle del Salento.txt**:\n\n- **Punta Prosciutto** – sabbia bianca.\n\n"
OFFERTA = "Vuoi che lo apro davanti a te sul PC, o che aggiunga qualcos'altro?"
STORIA_7 = [{"role": "user", "content": Q}, {"role": "assistant", "content": SALVATO + OFFERTA}]
detta, volte, note, s = scena("sì", "L'ho aperto: lo vedi sullo schermo.", storia=STORIA_7)
ver("l'AI buona: apre e risponde, in due passi", volte == 2 and not note and "aperto" in detta, (volte, note, detta))
detta, volte, note, s = scena("sì", APRE, "Eccolo aperto.", storia=STORIA_7, apre=[])
PIGRA = "L'ho già fatto sul PC1: il file è sul desktop.\n\nVuoi che lo apro davanti a te sul PC, o che aggiunga qualcosa?"
detta, volte, note, s = scena("sì", PIGRA, APRE, "Eccolo aperto.", storia=STORIA_7, apre=[])
ver("l'AI pigra che ripete la domanda: glielo si dice, e lo apre", "Eccolo aperto" in detta and any(OFFERTA in n and "«sì»" in n for n in note), (volte, note, detta))
ver("  e il browser non si apre su «sì»", not [g for g in s.gesti if "browser" in g[0]], s.gesti)
for fine, vuole in ((OFFERTA, 1), ("Vuoi che lo apra?", 1), ("Vuoi che aggiunga qualcos'altro?", 1), ("Ti serve altro?", 0)):
    stato = {"chiesto": "sì", "user_message": "sì", "messages": [{"role": "user", "content": "sì"}], "detti_prima": [("user", Q), ("assistant", SALVATO + fine)]}
    ver(f"a lavoro finito, «{fine}» e «sì»", bool(D.gia_finito(stato)) == bool(vuole), D.gia_finito(stato))
for prima, detto in (("Ho preparato la mail per Marco. Vuoi che la invii?", "sì"), ("Ho compilato il modulo: vuoi che lo invii?", "ok"), ("Ho aperto il sito. Vuoi che guardi i prezzi?", "sì")):
    chiede = "manda una mail a Marco per la cena" if "mail" in prima else "compila il modulo e invialo" if "modulo" in prima else "guarda i prezzi sul sito di Verdolini"
    stato = {"chiesto": detto, "user_message": detto, "messages": [{"role": "user", "content": detto}], "detti_prima": [("user", chiede), ("assistant", prima)]}
    ver(f"«{prima[-34:]}» è ancora il lavoro di prima", not D.gia_finito(stato), D.gia_finito(stato))
for detto, cerca in (("sì", False), ("ok", False), ("va bene grazie", False), ("tutti i cinema di Lecce", True)):
    ver(f"«{detto}» {'si cerca' if cerca else 'non si cerca'}", bool(L._per_cercare({"chiesto": detto, "user_message": detto, "messages": [{"role": "user", "content": detto}], "detti_prima": []})) == cerca, L._per_cercare({"chiesto": detto, "user_message": detto, "messages": [], "detti_prima": []}))

# «Vuoi che elimini anche il file «cosa sono.txt»?»: il controllo di fine lavoro rileggeva tutto il lavoro di prima senza i suoi passi, e Jack diceva che non era fatto (1/1/2027)
from app import controllo_finale as CF  # noqa: E402
FOTO = "Mi dividi le foto in cartelle? E se ce n'è qualcuna doppia tienine una sola."
for prima, vuole in (("Le foto sono divise nelle cartelle, e l'ho messa nel cestino la doppia. Vuoi che elimini anche il file cosa sono.txt?", True), ("Ho trovato le foto doppie. Vuoi che le elimini?", False), ("Ho spostato le prime tre. Vuoi che continui anche con le altre?", False),
                     ("Non sono riuscito a spostare la 412. Vuoi che elimini anche il file di testo?", False)):
    stato = {"chiesto": "Sì, procedi.", "user_message": "Sì, procedi.", "messages": [{"role": "user", "content": "Sì, procedi."}], "detti_prima": [("user", FOTO), ("assistant", prima)]}
    che = CF._che_cosa(stato)
    ver(f"«{prima[-44:]}»: {'un\'altra cosa' if vuole else 'è ancora il lavoro di prima'}", bool(D.gia_finito(stato)) == vuole and ((FOTO not in che and "cosa sono.txt" in che) if vuole else FOTO in che), che)

esci()
