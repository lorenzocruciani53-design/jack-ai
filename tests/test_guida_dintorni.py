"""Le piccole cose intorno a «le cose che puo' fare lui le fa lui» (28/12/2026), trovate provando Jack con un'AI vera e coi siti veri. Niente AI, niente rete."""
import asyncio
import os
import pathlib
import sys
import time

os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8")
from app import ai_router as R, chi_paga, dopo_la_domanda, fine_lavoro, formato, guida, guida_strade as S, pagamenti_detti as P, vuole_fare  # noqa: E402

bene = male = 0


def ver(ok, che, visto=""):
    global bene, male
    if ok:
        bene += 1
    else:
        male += 1
        print("FAIL", che, "  ->", str(visto)[:700])


# ---- «grazie», sotto a «vuoi che proceda con l'acquisto?»: saluta, non compra
TRENI = [{"role": "user", "content": "trovami un treno da Milano a Roma per domani mattina"}, {"role": "assistant", "content": "| 6:34 | 9:40 | Frecciarossa | 102,00 € |\n\nVuoi che proceda con l'acquisto di uno di questi?"}]
for x in ("grazie", "Grazie mille!", "grazie Jack, ciao", "thank you so much", "GRAZIE DI TUTTO"):
    ver(not P.genere(x, TRENI), f"«{x}» saluta e basta", P.genere(x, TRENI))
ver(P.genere("sì, compralo", TRENI), "«sì, compralo» invece e' un acquisto", P.genere("sì, compralo", TRENI))

# ---- la marca della cosa che vuole non e' il sito dove andare
for x in ("trovami una PlayStation 5 usata a Milano", "cerca un divano IKEA usato", "quanto costa una Nintendo Switch"):
    ver(not S.sito(x), f"«{x}»: non e' il sito della marca", S.sito(x))
for x, nome in (("vai sul sito IKEA e cerca un divano", "IKEA"), ("apri il sito PlayStation", "PlayStation"), ("guidami su Decathlon a trovare uno zaino", "Decathlon"), ("guidami a mettere Wikipedia in inglese", "Wikipedia")):
    ver((S.sito(x) or ("",))[0] == nome, f"«{x}»: {nome}", S.sito(x))

# ---- «Gli orari della biblioteca di Rimini»: e' il sito della biblioteca
for x, chi in (("guidami a vedere gli orari della biblioteca di Rimini", "biblioteca di Rimini"), ("guidami a vedere gli orari del museo civico di Verdolino", "museo civico di Verdolino")):
    dove = guida._dove(x)
    ver(chi in dove[0], f"«{x}»", dove)
for parole, posto in ((["La", "Spezia", "domani"], "La Spezia"), (["Il", "Cairo"], "Il Cairo"), (["Bologna", "per"], "Bologna")):
    ver(S._posto(parole).startswith(posto), f"{parole}", S._posto(parole))

# ---- in che lingua e' la pagina, e che lingua vuole
ver(S.in_che_lingua("mettere YouTube in inglese") == ("en", "inglese") and S.in_che_lingua("cambiare la password") == ("", ""), "«in inglese»", S.in_che_lingua("mettere YouTube in inglese"))
for url, si in (("https://en.wikipedia.org/wiki/Main_Page", True), ("https://www.verdolini.it/en-gb/", True), ("https://www.verdolini.it/?hl=en", True), ("https://www.verdolini.it/it/", False), ("https://www.green-verdolini.it/", False), ("https://www.verdolini.it/menu", False)):
    ver(S.pagina_in("en", url) is si, f"{url}: {'inglese' if si else 'no'}")
ver(S.casa_giusta("https://it.wikipedia.org/", "mettere Wikipedia in inglese") == "https://en.wikipedia.org/", "Wikipedia ha un indirizzo per ogni lingua", S.casa_giusta("https://it.wikipedia.org/", "mettere Wikipedia in inglese"))

# ---- «guidami a trovare» vuole trovare
for x, y in (("Guidami a trovare un volo da Bologna a Parigi", "trovami un volo da Bologna a Parigi"), ("guidami su booking a trovare un hotel a Napoli", "trovami un hotel a Napoli"), ("guidami a vedere che film danno stasera", "trovami che film danno stasera"),
             ("guidami a cambiare la password", "guidami a cambiare la password"), ("trovami un hotel", "trovami un hotel")):
    ver(vuole_fare.senza_guidami(x) == y, f"«{x}»", vuole_fare.senza_guidami(x))
ver(dopo_la_domanda._da_fare("guidami a scaricare VLC") and not dopo_la_domanda._da_fare("che cos'è VLC?"), "«guidami a scaricare VLC» lo fa Jack")

# ---- «Acquista online» porta a scegliere giorno e posti; alla cassa il clic resta suo
for nome, finestra, si in (("Acquista online", "Uffizi", True), ("Compra i biglietti", "Museo", True), ("Buy tickets", "Museum", True), ("Buy tickets now", "Museum", True), ("Acquista online", "Riepilogo dell'ordine", False), ("Compra i biglietti", "Checkout", False),
                           ("Acquista ora 29 €", "Museo", False), ("Paga", "Museo", False), ("Acquista", "Museo", False)):
    ver(chi_paga.verso_la_biglietteria(nome, finestra) is si, f"«{nome}» in «{finestra}»: {'si entra' if si else 'no'}")
ver(not chi_paga.paga("Acquista online", "Uffizi | Biglietti") and chi_paga.paga("Acquista online", "Riepilogo dell'ordine"), "e vale dove si decide se quel pulsante paga")

# ---- la riga d'esempio copiata nella scheda delle scelte
S3 = "Per quale giorno?\n```scelta\nLa domanda\n- Domani\n- Venerdì\n```"
ver("La domanda" not in formato._RE_LA_DOMANDA.sub(r"\1", S3) and "- Domani" in formato._RE_LA_DOMANDA.sub(r"\1", S3), "«La domanda» sulla prima riga e' l'esempio, non una scelta", formato._RE_LA_DOMANDA.sub(r"\1", S3))
VERA = "```scelta\nPer quale giorno?\n- Domani\n- Venerdì\n```"
ver(formato._RE_LA_DOMANDA.sub(r"\1", VERA) == VERA, "una domanda vera resta")

# ---- una risposta piena di dati non si manda a cercare in altre pagine perche' una riga dice «non indicato»
FILM = "\n".join(f"- Film {x}: 18:30, 21:00" for x in "ABCDE") + "\n- Film F: orario non indicato nella pagina"
ver(len(fine_lavoro._RIGA_COI_NUMERI.findall(FILM)) >= 4 and len(fine_lavoro._RIGA_COI_NUMERI.findall("- Film A: 18:30\n- Film B: orario non indicato")) < 4, "cinque film con gli orari bastano; uno solo no")

# ---- un programma per il computer di prima taglia la pagina a due righe: la si richiede intera, e si taglia qui
RICETTA = "Ricetta\n" + "\n".join(f"Riga di apertura {i}" for i in range(60)) + "\nIngredienti\n" + "\n".join(f"Ingrediente {i}: {i * 10} g" for i in range(1, 9)) + "\n" + "\n".join(f"Passo {i}" for i in range(400))


def leggi(pagine, cerca, letta):
    chieste = []

    async def chiedi(_s, _pc, nome, a):
        chieste.append(a)
        return pagine[a.get("parte", 1) - 1]
    prima, R._chiedi_schermo = R._chiedi_schermo, chiedi
    try:
        return asyncio.run(R._letta_piu_larga({}, {"id": "p"}, {"mano": 1, "cerca": cerca}, letta)), chieste
    finally:
        R._chiedi_schermo = prima


DUE_RIGHE = "Mano 1: «Ricetta» (https://www.verdolini.it/r), dove si parla di «Ingredienti»\nIngredienti\nIngrediente 1: 10 g"
r, chieste = leggi([{"ok": True, "testo": "Mano 1: «Ricetta» (https://www.verdolini.it/r)\n" + RICETTA}], "Ingredienti", DUE_RIGHE)
ver("Ingrediente 8: 80 g" in r and len(chieste) == 1, "con «Ingredienti» si leggono tutti", r[:400])
r, _c = leggi([{"ok": False}], "Ingredienti", DUE_RIGHE)
ver(r == DUE_RIGHE, "se il computer non risponde resta quello che c'era", r)

t0 = time.time()
for x in ("grazie " * 30000, "in inglese " * 20000, "acquista " * 20000, "guidami a trovare " * 9000, "un IKEA usato " * 9000, "- 1" * 40000, "```scelta\n" * 9000):
    P.genere(x, TRENI), S.in_che_lingua(x), chi_paga.verso_la_biglietteria(x), vuole_fare.senza_guidami(x), formato._RE_LA_DOMANDA.sub(r"\1", x), fine_lavoro._RIGA_COI_NUMERI.findall(x)
ver(time.time() - t0 < 6, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")

print(f"{bene}/{bene + male}")
sys.exit(1 if male else 0)
