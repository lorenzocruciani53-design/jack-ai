"""Il vigile che sceglie il modello (ragionamento.valuta): un conto singolo resta al modello veloce, la lunghezza da
sola non e' difficolta', «codice» solo con due indizi o un blocco di codice, «2+2*2?» non e' un saluto.
Solo regole: nessuna chiamata vera."""
import os, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
# Vuote, non tolte: tolte, il file .env le rimetterebbe.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="")
from app import ai_router, ragionamento as rg

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


MAIL = ("Ciao Jack, ti incollo la mail che mi ha mandato il mio capo ieri sera, mi dici in due righe cosa vuole? 'Buonasera a "
        "tutti, vi ricordo che la riunione di lunedì è spostata alle 15 nella sala grande. Portate i report di novembre e le "
        "previsioni per il 2027. Chi non può venire me lo dica entro venerdì. Grazie, Paolo'")
RIASSUNTO = "Fammi un riassunto di questo testo.\n\n" + ("Nel 2024 l'azienda ha fatturato 3 milioni di euro, con 25 dipendenti. " * 10)
TRADUZIONE = "Traduci in inglese questo testo: " + ("Il nostro albergo si trova a 200 metri dal mare e ha 25 camere. " * 6)
LAVORO = ("Sto pensando di cambiare lavoro. Adesso faccio l'impiegato in una ditta di trasporti vicino a casa, mi trovo bene coi "
          "colleghi ma lo stipendio è fermo da anni e non vedo possibilità di crescere. Mi hanno offerto un posto in una ditta "
          "più grande, in un'altra città, con più responsabilità ma anche più ore. Secondo te dovrei accettare? Come faccio a "
          "capire se è la scelta giusta?")
CONTRATTO = ("Analizza questo contratto e dimmi i rischi: "
             + ("Il conduttore si impegna a versare il canone entro il giorno 5 di ogni mese. " * 6))
FORNITORI = ("Ho 3 fornitori: A mi fa 120 euro a pezzo con consegna in 5 giorni, B 110 euro ma con un minimo di 50 pezzi, C 105 "
             "euro ma consegna in 20 giorni e paga lui il trasporto solo sopra i 1000 euro. Io compro circa 30 pezzi al mese e "
             "non posso restare senza merce per più di una settimana. Quale mi conviene? Quanto risparmio in un anno rispetto "
             "ad A?")
CODICE_LUNGO = "Correggi questo codice Python, mi dà errore quando lo lancio:\n```\n" + "def f(x):\n    return x * 2\n" * 12 + "```"

# (frase, categoria attesa, difficolta' attesa). 0 = chiacchiera senza pensiero, 1 = modello veloce, 2 e 3 = profonda.
FRASI = [
    # --- Un conto singolo gia' scritto: modello veloce con la calcolatrice (prima: voto 2, o «saluto» se cortissimo).
    ("2+2*2?", rg.FATTO, 1),
    ("7 x 8", rg.FATTO, 1),
    ("Quanto fa il 17,5% di 2389,40 euro?", rg.FATTO, 1),
    ("Calcola 15% di 200", rg.FATTO, 1),
    ("Quanto fa 7 più 3 per 2?", rg.FATTO, 1),
    ("Calcola l'IVA al 22% su 1500 euro", rg.FATTO, 1),
    ("Quanto fa 144:12?", rg.FATTO, 1),
    # --- Un conto da impostare (un racconto, una formula da scegliere, una dimostrazione) si ragiona come prima.
    ("Ho 3 mele, ne mangio 2 e poi ne compro il doppio di quelle che mi sono rimaste. Quante mele ho?", rg.RAGIONAMENTO, 2),
    ("Un treno parte alle 9 e va a 120 km/h. A che ora arriva a 300 km?", rg.RAGIONAMENTO, 2),
    ("Quanto costa in tutto? 3 caffè a 1,20 e 2 cornetti a 1,50", rg.RAGIONAMENTO, 2),
    ("Calcola la rata di un mutuo da 150.000 euro a 25 anni al 3%", rg.RAGIONAMENTO, 2),
    ("Dimostra che 1+1=2", rg.RAGIONAMENTO, 2),
    # --- I saluti e le risposte al volo restano istantanei, anche con un numero dentro.
    ("ciao", rg.CHIACCHIERA, 0),
    ("grazie!", rg.CHIACCHIERA, 0),
    ("e poi?", rg.CHIACCHIERA, 0),
    ("al 100%", rg.CHIACCHIERA, 0),
    ("3-4 giorni", rg.CHIACCHIERA, 0),
    ("alle 9:30?", rg.CHIACCHIERA, 0),
    # --- Parole di tutti i giorni: una sola non basta per dire «codice».
    ("mutuo a tasso variabile", rg.FATTO, 1),
    ("La classe di mio figlio va in gita a Roma, cosa gli metto nello zaino?", rg.FATTO, 1),
    ("Qual è la funzione del fegato?", rg.FATTO, 1),
    ("Che programma c'è stasera in tv?", rg.RICERCA, 1),
    ("A che terminale arriva il volo da Londra?", rg.FATTO, 1),
    ("Mi serve il codice fiscale di mia moglie, come lo calcolo?", rg.FATTO, 1),
    ("Il codice sconto non funziona", rg.FATTO, 1),
    ("Compila il modulo per la disdetta", rg.FATTO, 1),
    ("Scrivimi un programma di allenamento per 3 giorni a settimana", rg.FATTO, 1),
    ("Ho un database di clienti in Excel, come lo ordino?", rg.FATTO, 1),
    ("Voglio comprare una libreria per il salotto", rg.FATTO, 1),
    ("Le api fanno il miele", rg.FATTO, 1),
    ("Scrivimi un riassunto di https://github.com/tizio/progetto/pagina.html", rg.FATTO, 1),
    ("Qual è la differenza tra un mutuo a tasso fisso e variabile? Quale conviene?", rg.RAGIONAMENTO, 2),
    # --- Codice vero: un blocco di codice, oppure due indizi.
    ("Ecco:\n```\nciao\n```", rg.CODICE, 1),
    ("Scrivimi una funzione Python che ordina una lista", rg.CODICE, 1),
    ("Mi fai un sito in HTML?", rg.CODICE, 1),
    ("Il file index.html non funziona", rg.CODICE, 1),
    ("C'è un bug nel programma", rg.CODICE, 1),
    ("Il database dei clienti e la query di ricerca sono lenti", rg.CODICE, 1),
    ("Scrivimi uno script che rinomina i file", rg.CODICE, 1),
    ("Scrivimi il codice per un bottone che cambia colore", rg.CODICE, 1),
    ("Mi scrivi il codice di una calcolatrice?", rg.CODICE, 1),
    ("Scrivimi il codice fiscale di Mario Rossi", rg.FATTO, 1),
    ("Dammi il codice per collegare il PC", rg.FATTO, 1),
    ("Che differenza c'è tra C++ e C#?", rg.CODICE, 1),
    ("Perché non va?\nconst x = 5;\nconsole.log(x)", rg.CODICE, 1),
    ("SELECT * FROM utenti WHERE eta > 18 mi dà errore", rg.CODICE, 1),
    (CODICE_LUNGO, rg.CODICE, 2),
    # --- La lunghezza da sola non e' difficolta': un testo incollato con una richiesta semplice resta al veloce...
    (MAIL, rg.RICERCA, 1),
    (RIASSUNTO, rg.FATTO, 1),
    (TRADUZIONE, rg.FATTO, 1),
    # --- ...ma conta ancora quando la richiesta chiede davvero di ragionare.
    (LAVORO, rg.RAGIONAMENTO, 2),
    (CONTRATTO, rg.RAGIONAMENTO, 2),
    (FORNITORI, rg.RAGIONAMENTO, 3),
]
for frase, categoria, difficolta in FRASI:
    v = rg.valuta(frase)
    ver((v.categoria, v.difficolta) == (categoria, difficolta),
        f"{categoria} {difficolta}: {frase[:60]!r}", f"-> invece {v.categoria} {v.difficolta} {v.motivi}")

ver(not any(rg.valuta(f).profonda for f in ("2+2*2?", "Quanto fa il 17,5% di 2389,40 euro?", MAIL, RIASSUNTO, TRADUZIONE)),
    "conto singolo e testo incollato: mai il metodo profondo (per chi paga, mai il modello forte)")

# --- La scelta del modello segue la categoria: una parola comune non manda piu' al modello grande.
ver(ai_router.scegli_modello("Ho un mutuo a tasso variabile: conviene passare al fisso?") == ai_router.MODELLO_GENERICO,
    "«mutuo a tasso variabile»: modello veloce")
ver(ai_router.scegli_modello("La classe di mio figlio va in gita, cosa gli metto nello zaino?") == ai_router.MODELLO_GENERICO,
    "«la classe di mio figlio»: modello veloce")
ver(ai_router.scegli_modello("Scrivimi una funzione Python che ordina una lista") == ai_router.MODELLO_CODICE,
    "codice vero: modello del codice")
ver(ai_router.scegli_modello("Quanto fa il 17,5% di 2389,40 euro?") == ai_router.MODELLO_GENERICO, "conto singolo: modello veloce")

# --- Casi limite: niente, spazi, un testo enorme (si guardano l'inizio e la fine, il blocco di codice su tutto).
ver(all(rg.valuta(t).difficolta == 0 for t in (None, "", "   ", "\n\n")), "messaggio vuoto: nessun errore, chiacchiera")
enorme = "Riassumi questo testo. " + "parola " * 20000 + "\n\nAnalizza pro e contro e dimmi cosa conviene fare."
inizio = time.perf_counter()
v = rg.valuta(enorme)
durata = time.perf_counter() - inizio
ver(v.profonda, "testo enorme con la richiesta in fondo: la richiesta si vede ancora")
ver(durata < 0.5, "testo enorme: lo smistamento non tiene fermo il server", f"{durata:.2f} s")
in_mezzo = "Guarda:\n" + "riga di testo qualunque\n" * 3000 + "```\nprint(1)\n```\n" + "riga di testo qualunque\n" * 3000
ver(rg.valuta(in_mezzo).categoria == rg.CODICE, "blocco di codice in mezzo a un testo enorme: resta codice")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
