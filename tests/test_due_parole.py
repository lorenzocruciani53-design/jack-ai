"""«ristoranti pesce Lecce», «sushi Milano», «hotel Rimini 2 gennaio»: scritte come in un motore di ricerca valgono come la frase intera (31/12/2026).
E «capodanno» e' quello che viene: il 31 dicembre 2026 l'app cercava «capodanno 2026», cioe' i concerti di un anno prima, e l'AI li dava per quelli di stasera."""
import datetime

from richiesta_intera import CERCATE, esci, in_chat, oggi_e, ver

from app import cerca_bene, da_cercare, due_parole, giorno_giusto, orari_letti, testo_interno

ORA = datetime.datetime(2026, 12, 31, 11, 0)


def cercato(domanda, prima=(), ora=ORA):
    trovata = da_cercare.cosa_cercare(domanda, prima, ora)
    return trovata.testo if trovata else ""


# ---- 1. si cerca subito, con le sue parole
for scritto, attesa in (
        ("ristoranti pesce Lecce", "ristoranti pesce a Lecce"), ("gommista Lecce", "gommista a Lecce"), ("idraulico lecce", "idraulico a lecce"), ("mostre Lecce", "che mostre ci sono a Lecce"),
        ("eventi Lecce capodanno", "che eventi ci sono a Lecce a capodanno 2027"), ("concerti Lecce gennaio", "che concerti ci sono a Lecce a gennaio 2027"), ("mercatini Bari natale", "che mercatini ci sono a Bari a natale 2026"),
        ("offerte lavoro Lecce cameriere", "offerte di lavoro a Lecce cameriere"), ("lavoro cameriere Lecce", "offerte di lavoro cameriere a Lecce"), ("affitto Lecce bilocale", "bilocale affitto a Lecce"), ("affitti Lecce", "case in affitto a Lecce"),
        ("case in vendita Lecce", "case in vendita a Lecce"), ("hotel Rimini 2 gennaio", "hotel a Rimini 2 gennaio"), ("hotel spa Puglia", "hotel spa in Puglia"), ("prezzo iphone 17", "quanto costa iphone 17"), ("iphone 17 prezzo", "quanto costa iphone 17"),
        ("benzina Lecce prezzo", "quanto costa benzina a Lecce"), ("palestra Lecce prezzi", "quanto costa palestra a Lecce"), ("numero comune Lecce", "numero comune a Lecce"), ("guida tv stasera", "che cosa danno in tv 31 dicembre 2026"),
        ("estrazioni lotto oggi", "che numeri sono usciti al lotto oggi"), ("treni Lecce Roma domani", "treni da Lecce a Roma domani"), ("voli Brindisi Milano febbraio", "voli da Brindisi a Milano a febbraio"), ("corso inglese Lecce", "corso di inglese a Lecce"),
        ("baby sitter Lecce", "baby sitter a Lecce"), ("sushi Milano", "dove mangiare sushi a Milano"), ("pizza Lecce", "dove mangiare pizza a Lecce"), ("aperitivo Lecce centro", "dove fare aperitivo a Lecce centro"),
        ("film stasera Lecce", "che film danno a Lecce 31 dicembre 2026"), ("dentista Lecce aperto sabato", "dentista a Lecce aperto sabato"), ("farmacia di turno Lecce", "farmacia di turno Lecce")):
    ver(cercato(scritto) == attesa, f"«{scritto}»: cerca subito", cercato(scritto))

for scritto, ci in (("mostra Caravaggio Palazzo Barberini biglietto prezzo", "caravaggio"), ("quotazione oro", "oro"), ("giornata 18 serie a", "serie a"), ("traffico A14", "a14")):
    ver(ci in cercato(scritto).lower(), f"«{scritto}»: cerca subito", cercato(scritto))
# due parole che hanno anche un altro senso, e un fatto suo accanto (31/12/2026)
for scritto in ("mostra le foto di Lecce", "giornata mondiale della terra", "cambio residenza 16 euro", "cambio gomme invernali 40 euro", "traffico a 5 giga", "traffico a 10 euro", "classifica serie a per mio figlio in carcere"):
    ver(not (x := cercato(scritto)) or not any(p in x for p in ("che mostre", "che partite", "quanto vale", "Ines", "carcere", "traffico in tempo")), f"non e' quello: «{scritto}»", x)

# ---- 2. non si capisce, o e' una cosa sua: decide l'AI, come prima
for scritto in ("riunione Lecce", "fattura Lecce", "compleanno Lecce sabato", "Fulvio Lecce", "Como Lecce", "Lecce Juventus", "costo lavoro", "costi fissi", "prezzo listino clienti", "prezzo corretto", "lavoro Lecce", "lavoro consegnato Lecce", "Lecce", "Lecce calcio",
                "contratto affitto Lecce", "lettera comune Lecce", "mail comune Lecce", "foto Lecce", "appuntamento dentista Lecce", "visita dentista Lecce martedì", "volantino pizzeria Lecce", "logo ristorante Lecce", "curriculum cameriere Lecce", "slogan pizzeria Lecce",
                "nomi pizzeria Lecce", "menu ristorante pesce Lecce", "ricetta pesce", "pizza ricetta", "tema Lecce barocca", "elenco clienti Lecce", "tabella prezzi Lecce", "sede Lecce", "cantiere Lecce", "avvocato Verdolini Lecce", "dentista Verdolini Lecce",
                "pizza Verdolini Lecce", "cena Lecce Ines", "mio idraulico Lecce", "badante mamma Lecce", "psicologo depressione Lecce", "aborto Lecce ospedale", "avvocato violenza Lecce", "hotel a ore Lecce", "debiti Lecce avvocato", "idraulico Lecce chiamato ieri", "ok Lecce", "grazie Lecce"):
    ver(not cercato(scritto) and not due_parole.per_intero(scritto), f"«{scritto}»: resta com'e'", (cercato(scritto), due_parole.per_intero(scritto)))
for detta in ("A quale comune devo scrivere?", "Dimmi per quale città ti serve.", "In quale zona lo cerchi?"):
    prima = [{"role": "user", "content": "scrivi una lettera al comune per la buca in strada"}, {"role": "assistant", "content": detta}]
    ver(not due_parole.per_intero("comune Lecce", prima) and due_parole.cerca("comune Lecce", ORA, prima) is None, f"dopo «{detta}» è una risposta", due_parole.per_intero("comune Lecce", prima))
ver(due_parole.per_intero("gommista Lecce", [{"role": "assistant", "content": "Il ragù va cotto tre ore a fuoco basso."}]) == "trovami gommista a Lecce", "dopo una risposta finita è una richiesta nuova")

# ---- 3. i film, comunque lo dica: stessa domanda per tutte le regole
for detto in ("cosa danno al cinema stasera a Lecce?", "stasera al cinema a Lecce cosa c'è?", "cinema Lecce stasera", "orari cinema Lecce stasera", "programmazione cinema Lecce", "spettacoli cinema Lecce oggi", "film in 3D a Lecce stasera", "film stasera Reggio Emilia",
              "vedi i film di stasera a Lecce", "stasera voglio andare al cinema a Lecce cosa danno"):
    ver(due_parole.per_intero(detto).startswith("che film danno a ") and detto in due_parole.per_intero(detto), f"«{detto}»: chiede i film della città", due_parole.per_intero(detto))
ver(due_parole.per_intero("what's on at the cinema in Lecce tonight") == "what movies are playing in Lecce? what's on at the cinema in Lecce tonight", "in inglese resta in inglese", due_parole.per_intero("what's on at the cinema in Lecce tonight"))
for detto in ("che film danno stasera a Lecce?", "what movies are playing tonight in Lecce?", "voglio aprire un cinema a Lecce", "quanto costa il biglietto del cinema a Lecce", "film girati a Lecce", "ieri ho visto un film al cinema a Lecce", "scrivi un tema sul cinema a Lecce",
              "film stasera in tv", "mi hanno rubato il portafoglio al cinema a Lecce", "domani vado al cinema a Lecce con Ines", "orari palestra e cinema Lecce", "c'è un cinema a Lecce?"):
    ver(not due_parole.per_intero(detto).startswith(("che film", "what movies")), f"«{detto}»: già chiara, o vuole altro", due_parole.per_intero(detto))

# ---- 4. dentro una chat intera: la ricerca parte da sola, e chi risponde sa che cosa voleva
oggi_e(2026, 12, 31, 11)
r, volte = in_chat([], "gommista Lecce", "Ecco:\n- **Gomme Verdolini**, Via Ugo Verdolini 7, 0832 555 0142\n- **Pneus Aurora**, Via Taranto 947, 0832 555 0177", trovato="- Gomme Verdolini (https://gomme.test): Via Ugo Verdolini 7, Lecce, 0832 555 0142\n- Pneus Aurora (https://pneus.test): Via Taranto 947, Lecce, 0832 555 0177")
ver(CERCATE[:1] == ["gommista a Lecce"] and "Gomme Verdolini" in r["reply"], "«gommista Lecce»: prima si cerca, poi si risponde", (CERCATE, r["reply"][:120]))

# ---- 5. «capodanno» e le altre feste: l'anno giusto
for giorno, domanda, anno in (((2026, 12, 31), "eventi a Lecce a capodanno", 2027), ((2026, 11, 20), "eventi a Lecce a capodanno", 2027), ((2027, 1, 1), "eventi a Lecce a capodanno", 2027), ((2027, 1, 20), "eventi a Lecce a capodanno", 2028), ((2026, 12, 31), "cosa si fa a Bari l'ultimo dell'anno", 2026),
                              ((2026, 12, 31), "cosa fanno a Lecce per la befana", 2027), ((2026, 12, 31), "mercatini di natale a Bari", 2026), ((2026, 12, 31), "mercatini di natale a Bolzano fino a quando ci sono", 2026), ((2026, 12, 31), "cosa fanno a Venezia a carnevale", 2027),
                              ((2027, 6, 1), "cosa fanno a Lecce a pasqua", 2028), ((2026, 12, 31), "concerti a Lecce a gennaio", 2027), ((2027, 6, 1), "concerti a Lecce ad agosto", 2027)):
    uscita = cercato(domanda, ora=datetime.datetime(*giorno, 11, 0))
    ver(uscita.endswith(f" {anno}"), f"il {giorno[2]}/{giorno[1]}/{giorno[0]} «{domanda}» è del {anno}", uscita)
for giorno, cerca, chiesto, attesa in (
        ((2026, 12, 31), "eventi Capodanno 2025 Lecce programma", "eventi Lecce capodanno", "eventi Capodanno 2027 Lecce programma"), ((2026, 12, 31), "concerto capodanno 2026 Lecce", "chi canta a Lecce a capodanno?", "concerto capodanno 2027 Lecce"),
        ((2026, 12, 31), "capodanno 2025/2026 Lecce", "cosa fanno a Lecce a capodanno", "capodanno 2026-2027 Lecce"), ((2026, 12, 31), "capodanno 2027 Lecce", "eventi Lecce capodanno", "capodanno 2027 Lecce"), ((2026, 12, 20), "mercatini natale 2025 Bari", "ci sono i mercatini a Bari?", "mercatini natale 2026 Bari"),
        ((2026, 12, 31), "capodanno 2024 Lecce concerto", "chi cantava a Lecce a capodanno 2024?", "capodanno 2024 Lecce concerto"), ((2026, 12, 31), "concerto capodanno 2026 Lecce", "chi ha cantato l'anno scorso a capodanno a Lecce?", "concerto capodanno 2026 Lecce"),
        ((2026, 12, 31), "natale 2025 incassi cinema", "quanto hanno incassato i film l'anno scorso a natale?", "natale 2025 incassi cinema")):
    uscita = giorno_giusto.anno_giusto(cerca, chiesto, datetime.date(*giorno))
    ver(uscita == attesa, f"«{cerca}», per «{chiesto}»", uscita)
giorni, anno = cerca_bene.di_festa("cosa si fa a capodanno?", datetime.date(2026, 12, 31))
ver(giorni == [datetime.date(2026, 12, 31), datetime.date(2027, 1, 1)] and anno == 2027, "capodanno: la notte del 31 e il primo dell'anno", (giorni, anno))
ver(cerca_bene.di_festa("il prossimo Natale", datetime.date(2026, 12, 28), True)[1] == 2027 and cerca_bene.di_festa("i mercatini di Natale", datetime.date(2026, 12, 28))[1] == 2026 and cerca_bene.di_festa("una giornata al mare", datetime.date(2026, 12, 28)) == ([], 0), "«il prossimo Natale» è quello dopo")
stato = {"chiesto": "eventi a Lecce a capodanno", "messages": []}
ver(giorno_giusto._vecchia(stato, "Il concerto in piazza è mercoledì 31 dicembre 2025 alle 22, con Fulvio Verdolini.", datetime.date(2026, 12, 31))[0] == "31 dicembre 2025", "il programma di un anno fa non passa per quello di stasera", giorno_giusto._vecchia(stato, "Il concerto in piazza è mercoledì 31 dicembre 2025 alle 22, con Fulvio Verdolini.", datetime.date(2026, 12, 31)))
ver(not giorno_giusto._vecchia(stato, "Il concerto in piazza è giovedì 31 dicembre 2026 alle 22, con Fulvio Verdolini.", datetime.date(2026, 12, 31))[0], "quello di stasera resta")

# ---- 6. «18.20 / 10,90€» e' un orario col prezzo, «4.50 / 5» un voto
for scritto, ore in (("18.20 / 10,90€", ["18.20"]), ("18.20 / 10 €", ["18.20"]), ("4.50 / 5", []), ("voto 4.50 su 5", []), ("8.15 / 10", []), ("4.50/5 stelle", [])):
    ver([x[3] for x in orari_letti._ore(scritto)] == ore, f"«{scritto}»", orari_letti._ore(scritto))

# ---- 7. le scuse a un controllo che chi legge non ha visto
passi = [{"role": "assistant", "content": "", "tool_calls": [{"id": "1", "function": {"name": "ricerca_web", "arguments": "{}"}}]}, {"role": "tool", "content": "Hotel Aurora 72 €", "tool_call_id": "1"}, {"role": "assistant", "content": "…"}, {"role": "user", "content": "(Controllo automatico di Jack, non dell'utente) Non l'hai letto: 90 €."}]
ELENCO = "**Hotel a Rimini, 2 gennaio**\n- Hotel Aurora: 72 € a notte, colazione compresa, a due passi dal mare."
SCUSE = "Ho messo un range per i 4 stelle che non c'era nei risultati. Ecco la risposta corretta solo con i prezzi che leggo davvero nelle fonti.\n\n"
ver(testo_interno.da_mostrare([{"role": "user", "content": "hotel Rimini 2 gennaio"}, *passi], SCUSE + ELENCO) == ELENCO, "via le scuse, resta l'elenco", testo_interno.da_mostrare([{"role": "user", "content": "hotel Rimini 2 gennaio"}, *passi], SCUSE + ELENCO)[:90])
ver(testo_interno.da_mostrare([{"role": "user", "content": "quel prezzo è sbagliato"}, *passi], SCUSE + ELENCO).startswith("Ho messo"), "se si era lamentato lui restano")
ALTRE = "Ho inserito fasce e cifre che non vengono dalle fonti lette. "
ver("Ho inserito" not in testo_interno.da_mostrare([{"role": "user", "content": "hotel Rimini 2 gennaio"}, *passi], ALTRE + ELENCO), "anche dette senza articolo", testo_interno.da_mostrare([{"role": "user", "content": "hotel Rimini 2 gennaio"}, *passi], ALTRE + ELENCO)[:200])
# ---- 3. le vecchie chat: per una risposta presa dal web servono due parole in comune, per tutte le altre domande ne basta una come prima (31/12/2026)
from app import ai_router  # noqa: E402

chieste, vera = {}, ai_router._ricerca_automatica_passato
ai_router._ricerca_automatica_passato = lambda utente, testo, chat="", protetta=False, simili=None, progetto="", stretta=False: chieste.update({testo: stretta}) or ""
for testo, web in (("ristoranti pesce Lecce", True), ("che film danno stasera a Lecce?", True), ("che film danno stasera al cinema?", True), ("cosa danno stasera in tv?", True),
                   ("ti ricordi che cosa volevo regalare a Ines per la laurea?", False), ("come va il trasloco di Fulvio?", False), ("che cosa avevamo deciso per il preventivo Verdolini?", False), ("scrivimi una poesia per Ines", False)):
    in_chat((), testo, "Ecco.", "Ecco.", trovato="- Una pagina (https://verdolini.test/a)", poi="Ecco.")
    ver(chieste.get(testo) is web, f"«{testo}»: {'due parole in comune' if web else 'una basta'}", chieste)
ai_router._ricerca_automatica_passato = vera

esci()
