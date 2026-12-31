"""«Attenzione: ho solo guardato…» in fondo a una risposta in inglese: la nota dell'app e' nella lingua della risposta (app/note_tradotte.py, 26/12/2026). Niente AI, niente rete."""
import ast
import os
import sys
from pathlib import Path

os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import note_tradotte as N, verita  # noqa: E402

RADICE, ok, fatte = Path(__file__).resolve().parent.parent, True, 0


def ver(cond, cosa, dettagli=""):
    global ok, fatte
    fatte += 1
    ok &= bool(cond)
    if not cond:
        print("FAIL", cosa, "  ->", str(dettagli)[:700])


RISPOSTE = {"en": "I opened the folder and I read the three files that you have on the desktop.", "de": "Ich habe den Ordner geöffnet und die drei Dateien gelesen, die auf dem Schreibtisch sind.",
            "fr": "J'ai ouvert le dossier et j'ai lu les trois fichiers que vous avez sur le bureau.", "es": "He abierto la carpeta y he leído los tres archivos que tienes en el escritorio.",
            "pt": "Abri a pasta e li os três ficheiros que você tem na área de trabalho, não há mais nada."}
IT = "Ho aperto la cartella e ho letto i tre file che hai sul desktop."


def piena(frase, valori=("Salva & chiudi", "relazione finale.txt", "Rossi | 12")):
    for v in valori:
        frase = frase.replace("«{}»", f"«{v}»", 1)
    return frase.replace("]({})", "](https://www.verdolini.it/?ss=Rimini&notti=2)").replace("{}", "«12 €» e «13,5»")


# ---- ogni nota, in ogni lingua
for f in (*N.FRASI, *N.PEZZI):
    ver(len(f) == 6 and all(isinstance(x, str) and x for x in f) and len({x.count("{}") for x in f}) == 1, "sei lingue, con gli stessi valori da riempire", f)
for f in N.FRASI:
    it = piena(f[0])
    for lingua, risposta in RISPOSTE.items():
        t = N.nella_sua(risposta + "\n\n" + it, "")
        ver(t.startswith(risposta + "\n\n") and it not in t and "{}" not in t and all(v in t for v in ("Salva & chiudi", "relazione finale.txt", "Rossi | 12", "](https://www.verdolini.it/?ss=Rimini&notti=2)") if v in it), f"{lingua}: {f[0][:60]}", t[-300:])
    ver(N.nella_sua(IT + "\n\n" + it, "") == IT + "\n\n" + it, f"in italiano resta com'e': {f[0][:60]}")
ver(N.tradotta("Attenzione: «Glutine» non è spuntata, «Latte» è ancora spuntata.", "en") == "Note: “Glutine” isn't ticked; “Latte” is still ticked.", "due caselle insieme", N.tradotta("Attenzione: «Glutine» non è spuntata, «Latte» è ancora spuntata.", "en"))
misto = "Attenzione: restano da spostare in «Foto 2026»: «a.jpg», «b; c.jpg»; ho spostato anche «c.pdf», che non volevi toccati."
ver("“a.jpg”" in N.tradotta(misto.replace("b; c", "b"), "en") and "you didn't want touched" in N.tradotta(misto.replace("b; c", "b"), "en"), "file rimasti fuori e file toccati", N.tradotta(misto, "en"))
ver(N.nella_sua(verita._NON_FATTO, "rename the files in my folder please").startswith("I didn't do it"), "solo la nota: vale la lingua della richiesta", N.nella_sua(verita._NON_FATTO, "rename the files in my folder please"))
ver(N.nella_sua(verita._NON_FATTO, "rinomina i file della cartella") == verita._NON_FATTO, "chiesto in italiano: in italiano")
ver(N.nella_sua("Otworzyłem folder i przeczytałem trzy pliki, które masz na pulpicie, i to wszystko.\n\nAttenzione: ho solo guardato. Sul computer non ho cambiato niente.").endswith("on the computer."), "una lingua che non c'e': l'inglese")
pagina = "Nella pagina «Palestra Faro Lecce» c'è scritto:\n\n- Abbonamento mensile 39 €\n- Abbonamento annuale 390 €"
ver(N.nella_sua(pagina, "quanto costa l'abbonamento mensile della palestra?") == pagina, "due righe di un sito italiano, e lui ha scritto in italiano: la nota resta in italiano (30/12/2026)", N.nella_sua(pagina, "quanto costa l'abbonamento mensile della palestra?"))
mensile = "L'abbonamento mensile costa 39 €.\n\nQuesto vale per «Palestra Faro Lecce». Per le altre:\n\n- Palestra Faro Bari: Abbonamento mensile 49 €"
ver(N.nella_sua(mensile, "quanto costa l'abbonamento mensile della palestra?") == mensile, "poche parole che non dicono che lingua e', e lui ha scritto in italiano: resta in italiano (30/12/2026)", N.nella_sua(mensile, "quanto costa l'abbonamento mensile della palestra?"))
ver("For the others:" in N.nella_sua(mensile.replace("L'abbonamento mensile costa 39 €.", "The monthly membership is 39 €, and you can cancel it whenever you want."), "how much is the monthly membership?"), "e in inglese, a chi scrive in inglese")
ver(N.nella_sua("Открыл папку и прочитал три файла.\n\nAttenzione: ho solo guardato. Sul computer non ho cambiato niente.").endswith("on the computer."), "e per chi scrive in russo")
for strana in ("", None, "Attenzione: ", "Attenzione: qualcosa che non conosco.", "Attenzione: il cane morde.\n\nI read the file."):
    ver(N.nella_sua(strana, "please") == strana, "quello che non conosce non lo tocca", strana)

# ---- un listino, degli orari, dei nomi: la risposta non dice in che lingua e', e lo dice la richiesta (il revisore, 30/12/2026: «The others are only on in the afternoon.» sotto a una risposta italiana)
NOTE = ("Attenzione: ho solo guardato. Sul computer non ho cambiato niente.", "Gli altri ci sono solo di pomeriggio.")
A_LUI = ["Il Candy combinato costa 289 €, l'Indesit 179 €.", "- **Mensile**: 49 €\n- **Trimestrale**: 129 €\n- **Annuale**: 399 €", "- **Hotel Verdolini**: 95 € a notte, colazione inclusa\n- **Hotel Aurora**: 110 € a notte", "- **Spettacolo**: 20:45\n- **Treno comodo**: 17:45\n- **Ultimo treno utile**: 18:50",
         "Con 45 litri spendi 79,16 €; con 50 litri 87,95 €.", "Il Comune mette 350.000 €.", "Taglio 18 €, taglio e piega 32 €, colore da 45 €.", "- Taglio donna 25,00 €\n- Piega 18,00 €\n- Colore 45,00 €", "Margherita 6,50 €, Diavola 8 €, Capricciosa 9 €.", "Martedì 9–18, mercoledì 9–18, giovedì 9–21.",
         "Frecciarossa 9612: partenza 8:10, arrivo 11:09, binario 7.", "Milano Centrale – Bologna Centrale: 29,90 €", "- iPhone 17: 979 €\n- iPhone 17 Pro: 1.339 €\n- iPhone 17 Pro Max: 1.489 €", "Lenovo IdeaPad Slim 3, 16 GB, 512 GB: 499 €", "PlayStation 5 Slim: 449,99 €. Xbox Series S: 299,99 €.", "Tachipirina 1000: 16 compresse, 6,90 €.",
         "Colazione 8:00–10:00, check-in 14:00, check-out 11:00.", "Massima 9 °C, minima 2 °C, pioggia debole.", "Visita cardiologica 120 €, ecografia 80 €.", "Voli Bari–Londra: Ryanair 34,99 €, easyJet 41,20 €.", "- **See How They Run**: 18:30, 21:00\n- **Jumanji: Open World**: 20:45", "Hotel Aurora, Rimini, 3 stelle: 68 € a notte.",
         "Carta d'identità: 22,20 €.", "Trattoria Da Verdolini, Bari: 19:30–23:00, coperto 2 €.", "Fiat Panda 1.0 Hybrid: 15.950 €. Dacia Sandero: 13.700 €.", "Netflix Standard 13,99 €, con pubblicità 6,99 €.", "Gomme 205/55 R16: Pirelli 89 €, Michelin 97 €.", "Serie A: Inter 41, Napoli 38, Milan 35.", "Volo AZ 1234: decollo 7:05, atterraggio 8:15.",
         "Dottor Verdolini, cardiologo, Lecce: 120 €.", "Superenalotto: 7, 19, 33, 41, 58, 84. Jolly 12.", "Škoda Fabia 17.900 €, Dacia Sandero 13.700 €."]
LUI = ["Dune UCI Bicocca 21:00?", "quanto costa il taglio su negoziofaro.test? guarda sul sito", "Jumanji Open World UCI Cinemas Bicocca Milano 21:00?", "prezzo iPhone 17 Pro", "iPhone 17 Pro 256 GB Unieuro MediaWorld Amazon", "hotel Rimini 3 stelle", "Napoli Juventus", "Škoda Fabia 1.0 TSI", "treni Bari Lecce stasera"]
for nota in NOTE:
    male = {(r[:40], q): t[-60:] for r in A_LUI for q in LUI if not (t := N.nella_sua(f"{r}\n\n{nota}", q)).endswith(nota)}
    ver(not male, f"a chi scrive in italiano la nota arriva in italiano: «{nota[:30]}» ({len(A_LUI) * len(LUI)} coppie)", male)
A_LORO = {
    "en": (["what's on tonight at the UCI Bicocca?", "how much is a haircut?", "Dune showtimes tonight", "opening hours of the museum", "is the pharmacy open now?"], ["- **Haircut**: 18 €\n- **Color**: from 45 €", "The shop opens at 9:00 and closes at 18:00.", "Tickets are 12 €, 8 € for students.", "- **Dune**: 21:40", "Candy 289 €, Indesit 179 €."]),
    "de": (["wann öffnet der Laden?", "was kostet ein Haarschnitt?", "Züge von Bari nach Lecce", "Öffnungszeiten Museum"], ["- **Haarschnitt**: 18 €", "Montag geschlossen, Dienstag bis Samstag 9:00–19:00.", "Der Eintritt kostet 12 €.", "- **Dune**: 21:40", "Candy 289 €, Indesit 179 €."]),
    "fr": (["à quelle heure ouvre le magasin ?", "combien coûte une coupe ?", "horaires du musée", "trains de Bari à Lecce"], ["- **Coupe** : 18 €", "Fermé le lundi ; du mardi au samedi 9h00–19h00.", "L'entrée coûte 12 €.", "- **Dune** : 21h40", "Candy 289 €, Indesit 179 €."]),
    "es": (["¿a qué hora abre la tienda?", "cuánto cuesta un corte de pelo", "horario del museo", "trenes de Bari a Lecce"], ["- **Corte**: 18 €", "Cerrado los lunes; de martes a sábado 9:00–19:00.", "La entrada cuesta 12 €.", "- **Dune**: 21:40", "Candy 289 €, Indesit 179 €."]),
    "pt": (["a que horas abre a loja?", "quanto custa um corte de cabelo?", "horário do museu", "comboios de Bari para Lecce"], ["- **Corte**: 18 €", "Fechado às segundas; de terça a sábado 9:00–19:00.", "A entrada custa 12 €.", "- **Dune**: 21:40", "Candy 289 €, Indesit 179 €."])}
for lingua, (chiede, risposte) in A_LORO.items():
    male = {(r[:40], q): t[-60:] for r in risposte for q in chiede for nota in NOTE if not (t := N.nella_sua(f"{r}\n\n{nota}", q)).endswith(N.tradotta(nota, lingua))}
    ver(not male, f"{lingua}: chi scrive cosi' ha la nota nella sua lingua ({len(chiede) * len(risposte)} coppie)", male)
# le voci di un sito italiano non dicono in che lingua scrive lui; e sopra alla sua richiesta ai_router.py mette quello che ha scritto l'AI
for lingua, (chiede, _r) in A_LORO.items():
    VOCI = "- Taglio donna: 27 €\n- Piega: 18 €\n- Colore da 45 €"
    ver(all(N.nella_sua(f"{VOCI}\n\n{NOTE[0]}", f"{VOCI}\n{VOCI}\n{q}").endswith(N.tradotta(NOTE[0], lingua)) for q in chiede), f"{lingua}: le voci del sito sono in italiano, lui no", {q: N.nella_sua(f"{VOCI}\n\n{NOTE[0]}", f"{VOCI}\n{VOCI}\n{q}")[-60:] for q in chiede})
ver(N.nella_sua(RISPOSTE["en"] + "\n\n" + NOTE[0], "scrivimi in inglese che cosa hai fatto").endswith(N.tradotta(NOTE[0], "en")), "una risposta tutta in inglese: la nota e' in inglese anche se l'ha chiesto in italiano")

# ---- nessuna nota dimenticata: i pezzi scritti nel codice devono essere tutti qui
# ---- le righe copiate da un sito inglese non dicono in che lingua parla l'utente (30/12/2026: «e per i bambini?», e sopra al listino c'era scritto «The page … says»)
LISTINO = "Nella pagina «Tickets» c'è scritto:\n\n- Adult tickets are 9 € each\n- Children under 12 are free"
ver(N.nella_sua(LISTINO, "e quanto costa per i bambini?") == LISTINO, "ha chiesto in italiano: la nota resta in italiano", N.nella_sua(LISTINO, "e quanto costa per i bambini?")[:120])
ver(not N.nella_sua(LISTINO, "how much is it for the kids?").startswith("Nella pagina"), "ha chiesto in inglese: la nota e' in inglese", N.nella_sua(LISTINO, "how much is it for the kids?")[:120])

TUTTE = " ".join(f[0] for f in (*N.FRASI, *N.PEZZI))
for modulo in ("fine_lavoro", "ai_router", "mai_salvato", "nessuno_fuori", "quello_giusto", "spunte", "appunti_interi", "in_ordine", "quanti_nel_modulo", "due_colonne", "un_file_per_riga", "mai_aperti"):
    for nodo in ast.walk(ast.parse((RADICE / "app" / f"{modulo}.py").read_text(encoding="utf-8"))):
        if not isinstance(nodo, (ast.Return, ast.Assign)) or not nodo.value or not any(isinstance(x, ast.Constant) and isinstance(x.value, str) and "Attenzione: " in x.value for x in ast.walk(nodo.value)):
            continue
        for x in ast.walk(nodo.value):
            if isinstance(x, ast.Constant) and isinstance(x.value, str) and len(pezzo := x.value.replace("\n", "").replace("Attenzione: ", "").strip(" .,:;«»")) > 7 and " " in pezzo:
                ver(pezzo in TUTTE, f"{modulo}.py: questa nota manca in app/note_tradotte.py", pezzo)
for nome in ("_NOTA_ONESTA", "_NOTA_TOLTA", "_NOTA_PROMESSA", "_NON_FATTO", "_NON_HO_GUARDATO", "_FATTO_IN_PARTE", "_NON_ONLINE", "_NON_RISULTA"):
    ver(getattr(verita, nome) in {f[0] for f in N.FRASI}, f"verita.{nome} e' tradotta", getattr(verita, nome))
print(f"{fatte} controlli\n" + ("TUTTO OK" if ok else "CI SONO ERRORI"))
sys.exit(0 if ok else 1)
