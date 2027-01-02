"""In Jack Code un file chiesto per nome ci deve essere davvero (app/file_di_code.py, 26/12/2026). Le frasi, e richieste intere su una cartella vera con un'AI finta: quella che dice «fatto» senza usare nessuno strumento,
quella che chiede scusa, quella che lascia il programma in chat. Niente AI vere, niente rete."""
import json
import sys

from casa_finta import BASE, CHIESTE, R, collegamento_pc, fine, jack, pc_strumenti, ver

from app import file_di_code as D, lavoro_pc

# ---- quali file vuole
VUOLE = [
    ("scrivi tabelline.py che chiede un numero e stampa la sua tabellina. Lancialo con 8", ["tabelline.py"]), ("Scrivi un programma che conta le vocali e salvalo in vocali.py", ["vocali.py"]),
    ("crea un file spesa.txt con dentro pane, latte e uova", ["spesa.txt"]), ("mi crei index.html, style.css e app.js per una pagina che mostra l'ora?", ["index.html", "style.css", "app.js"]),
    ("fammi uno script python chiamato rinomina_foto.py che rinomina le foto per data", ["rinomina_foto.py"]), ("leggi vendite.csv e scrivi il totale in totale.txt", ["totale.txt"]),
    ("salva in nota.txt (nella cartella) l'ultimo messaggio che mi ha mandato Verdolini su WhatsApp", ["nota.txt"]), ("fai una pagina con i turni, il file si deve chiamare turni.html", ["turni.html"]),
    ("scrivimi un README.md per questo progetto", ["README.md"]), ("aggiungi un file config.json con la porta 8080", ["config.json"]), ("converti dati.csv in dati.json", ["dati.json"]),
    ("crea una cartella sito con dentro index.html e stile.css", ["index.html", "stile.css"]), ("scrivi «lista della spesa.txt» con pane e latte", ["lista della spesa.txt"]), ("crea un .gitignore per python", [".gitignore"]),
    ("scrivi un programma che trova i doppioni e chiamalo doppioni.py", ["doppioni.py"]), ("scrivi dado.py che lancia due dadi e stampa la somma", ["dado.py"]), ("scrivi media.py che legge dati.csv e salva il risultato in risultato.txt", ["media.py"]),
    ("Crea il file main.py. Il programma deve leggere input.txt e scrivere output.txt", ["main.py"]), ("1. scrivi a.py\n2. scrivi b.py\n3. lancia a.py", ["a.py", "b.py"]), ("Bene. Ora crea anche il file b.txt", ["b.txt"]),
    ("write hello.py that prints hello world and run it", ["hello.py"]), ("Write a script that counts words and save it as count_words.py", ["count_words.py"]), ("schreibe eine Datei gruss.txt mit einem Gruß", ["gruss.txt"]),
    ("crea un archivo lista.txt con los nombres", ["lista.txt"]), ("écris un script compteur.py qui compte jusqu'à dix", ["compteur.py"]), ("cria um arquivo notas.txt com a lista", ["notas.txt"]),
]
NON_VUOLE = [
    "leggi dati.csv e dimmi la media dei voti", "cosa fa conta.py?", "spiegami index.html riga per riga", "scrivi un test per conta.py", "non creare note.txt, dimmelo solo qui", "come si scrive un file index.html?",
    "che cosa fa un programma che legge dati.csv e salva il risultato in risultato.txt?", "scrivi un programma che legge dati.csv e salva il risultato in risultato.txt", "fammi un sito con Three.js", "crea un'animazione con p5.js",
    "scrivi a Marco che conta.py è pronto", "manda conta.py a Marco", "rinomina conta.py in conteggio.py", "quando creo note.txt mi dà errore, perché?", "elimina note.txt", "crea sul desktop un file note.txt con scritto ciao",
    "apri il Blocco note, scrivi ciao e salvalo come saluti.txt", "fai partire conta.py", "senza creare file, scrivimi il codice di conta.py", "crea uno zip con dentro a.txt e b.txt", "guarda se in lista.txt c'è Rossi",
    "il programma crea note.txt ma è vuoto, perché?", "lo script salva i dati in out.csv?", "fai in modo che main.py scriva in out.txt", "how do I write a file called notes.txt in python?", "write a program to read a.csv and save the total in b.txt",
    "scrivi una mail a info@verdolini.py", "convertimi 3.5 miglia in km",
]
for frase, attesi in VUOLE:
    ver(D.voluti(frase) == attesi, f"vuole {', '.join(attesi)}", (frase, D.voluti(frase)))
for frase in NON_VUOLE:
    ver(not D.voluti(frase), f"non chiede nessun file nuovo: «{frase[:60]}»", D.voluti(frase))
for frase, attesi in [("correggi conta.py, che non parte", ["conta.py"]), ("aggiungi una funzione a conta.py", ["conta.py"]), ("in stile.css cambia il colore del titolo", ["stile.css"]), ("togli i commenti da main.py", ["main.py"]),
                      ("cosa fa conta.py?", []), ("scrivi conta.py", []), ("come si corregge conta.py?", []), ("scrivi un programma che modifica dati.csv", [])]:
    ver(D.da_cambiare(frase) == attesi, f"da cambiare: «{frase}»", D.da_cambiare(frase))
for frase, atteso in [("scrivi conta.py. Lancialo", True), ("scrivi conta.py e fammi vedere cosa stampa", True), ("scrivi dado.py che lancia due dadi", False), ("scrivi conta.py ma non lanciarlo", False), ("write a.py and run it", True),
                      ("scrivi un programma che esegue i test", False)]:
    ver(bool(D.da_lanciare(frase)) == atteso, f"da lanciare: «{frase}»", D.da_lanciare(frase))
for frase, attesi in [("Lancialo con 77", ["77"]), ("Lancialo rispondendo Marta", ["Marta"]), ("Lancialo con 4, 19, 7 e poi una riga vuota", ["4", "19", "7", ""]), ("Lancialo", []), ("lancialo con calma", None), ("lancialo con 3,5", None),
                      ("Lancialo rispondendo «Marta Verdolini» e 42", ["Marta Verdolini", "42"])]:
    ver(D._valori(frase) == attesi, f"che cosa rispondere al programma: «{frase}»", D._valori(frase))
P = lavoro_pc.scegli("salva in nota.txt (nella cartella) l'ultimo messaggio che mi ha mandato Verdolini su WhatsApp", 
                     [{"type": "function", "function": {"name": n, "description": "", "parameters": {}}} for n in ("pc_schermo", "pc_apri", "pc_elementi", "scrivi_file", "leggi_file", "a1", "a2", "a3", "a4", "a5", "a6", "a7")], set())
ver("scrivi_file" in {t["function"]["name"] for t in P}, "un lavoro sullo schermo che finisce in un file: lo strumento per scriverlo c'e'", P)

# ---- le richieste intere, su una cartella vera
_prima = collegamento_pc.chiedi


async def _chiedi(utente, pc, azione, a=None, attesa=0, **k):
    if azione == "comando":   # il python di queste prove, qualunque nome abbia qui
        a = {**a, "comando": a["comando"].replace("python3 ", f'"{sys.executable}" ').replace("python ", f'"{sys.executable}" ')}
    return await _prima(utente, pc, azione, a, attesa, **k)
collegamento_pc.chiedi = _chiedi
numero = [0]


def prova(testo, *mosse, **k):
    """(la risposta, che cosa ha visto l'AI ogni volta, la cartella)"""
    numero[0] += 1
    qui = BASE / f"lavoro{numero[0]}"
    qui.mkdir()
    for nome, dentro in (k.pop("gia", None) or {}).items():
        (qui / nome).write_text(dentro, encoding="utf-8")
    CHIESTE.clear()
    r, volte = jack(testo, *mosse, cartella=str(qui), **k)
    return str(r.get("testo") or r.get("reply") or r), volte, qui


def comandi():
    return [a for a in CHIESTE if a.get("comando")]


SCUSE = "Hai ragione, mea culpa: non ho usato nessuno strumento."
TAB = "n = int(input(\"Numero: \"))\nfor i in range(1, 11):\n    print(n * i)\n"
# 1. dice «fatto» senza aver toccato niente; alla spinta chiede scusa; il testo, chiesto a parte, lo sa scrivere
t, volte, qui = prova("scrivi tabelline.py che chiede un numero e stampa la sua tabellina. Lancialo con 8", "Ho scritto tabelline.py e l'ho lanciato con 8: stampa la tabellina.", SCUSE, f"```python\n{TAB}```", "Fatto: con 8 stampa da 8 a 80.")
ver((qui / "tabelline.py").is_file() and (qui / "tabelline.py").read_text(encoding="utf-8") == TAB, "l'AI non usa gli strumenti: il file c'e' lo stesso", sorted(p.name for p in qui.iterdir()))
ver([c.get("ingresso") for c in comandi()] == ["8\n"], "e il programma parte col numero detto dall'utente", comandi())
ver(any("80" in str(m.get("content")) and m.get("role") == "tool" for m in volte[-1]), "chi risponde ha davanti che cosa e' uscito davvero", volte[-1][-2:])
ver("8 a 80" in t and "mea culpa" not in t.lower(), "la risposta e' quella finale, senza scuse", t)
ver("scrivi_file" in str(volte[1][-1]["content"]) and "tabelline.py" in str(volte[1][-1]["content"]) and "pc_apri" not in str(volte[1][-1]["content"]), "la spinta parla di quel file, non di programmi da aprire", volte[1][-1])
# 2. il programma l'ha lasciato in chat: lo scrive e lo lancia l'app, senza richiederlo
t, volte, qui = prova("scrivi pari.py che stampa i numeri pari da 2 a 10. Lancialo", "Ecco il programma:\n\n```python\nfor n in range(2, 11, 2):\n    print(n)\n```\n\nSalvalo come pari.py.", "Fatto: stampa 2, 4, 6, 8 e 10.")
ver((qui / "pari.py").is_file() and len(comandi()) == 1, "il programma lasciato in chat finisce nel file, e parte", (sorted(p.name for p in qui.iterdir()), comandi()))
ver(len(volte) <= 3 and "2, 4, 6" in t, "senza domande in piu' all'AI", (len(volte), t))
# 3. alla spinta lo scrive lei
t, volte, qui = prova("crea un file spesa.txt con dentro pane, latte e uova", "Fatto, ho creato spesa.txt.", [("scrivi_file", {"percorso": "spesa.txt", "contenuto": "pane\nlatte\nuova\n"})], "Ho scritto spesa.txt con pane, latte e uova.")
ver((qui / "spesa.txt").is_file() and "Ho scritto spesa.txt" in t, "dopo la spinta il file lo scrive lei", t)
# 4. un testo coi dati dell'utente non se lo inventa nessuno: niente domanda a parte
t, volte, qui = prova("leggi vendite.csv e scrivi il totale in totale.txt", "Fatto: il totale è 480.", "Non riesco a usare gli strumenti.", "Non riesco a usare gli strumenti.", gia={"vendite.csv": "voce,euro\na,100\nb,250\n"})
ver(not (qui / "totale.txt").exists() and "480" not in t, "un totale mai letto non finisce in un file, e nemmeno nella risposta", t)
ver(not any("dentro a un blocco di codice" in str(v[0]["content"]) for v in volte), "e il testo a parte non si chiede", [str(v[0]["content"])[:80] for v in volte])
# 5. chi fa le cose per bene non riceve nessuna spinta
t, volte, qui = prova("scrivi ciao.py che stampa ciao. Lancialo", [("scrivi_file", {"percorso": "ciao.py", "contenuto": "print('ciao')\n"})], [("esegui_comando", {"comando": "python ciao.py"})], "Fatto: stampa «ciao».")
ver(len(volte) == 3 and len(comandi()) == 1 and "stampa «ciao»" in t, "tutto giusto al primo colpo: nessuna domanda in piu', nessun comando in piu'", (len(volte), comandi(), t))
# 6. l'ha scritto e non l'ha lanciato
t, volte, qui = prova("scrivi ciao.py che stampa ciao. Lancialo", [("scrivi_file", {"percorso": "ciao.py", "contenuto": "print('ciao')\n"})], "Ho scritto ciao.py. Per lanciarlo scrivi python ciao.py.", "Fatto: stampa «ciao».")
ver(len(comandi()) == 1 and "stampa «ciao»" in t, "scritto e non lanciato: lo lancia l'app", (comandi(), t))
# 7. una pagina e il suo stile, chiesti insieme: tutti e due
t, volte, qui = prova("crea index.html e stile.css per una pagina con scritto Benvenuti", "Fatto!", "Mi dispiace, non ho strumenti.", "```html\n<!doctype html>\n<link rel=\"stylesheet\" href=\"stile.css\">\n<h1>Benvenuti</h1>\n```", "Ecco fatto.",
                      "```css\nh1 { color: teal; }\n```", "Ho creato index.html e stile.css.")
ver((qui / "index.html").is_file() and (qui / "stile.css").is_file(), "due file chiesti insieme: nessuno resta indietro", (sorted(p.name for p in qui.iterdir()), len(volte), t))
# 8. nel file che c'e' gia' non si scrive sopra alla cieca
t, volte, qui = prova("scrivi conta.py che conta fino a 3", "```python\nfor n in range(1, 4):\n    print(n)\n```", "In conta.py c'era già qualcosa: vuoi che lo sostituisca?", gia={"conta.py": "# il mio programma\nprint('importante')\n"})
ver("importante" in (qui / "conta.py").read_text(encoding="utf-8"), "un file che c'era gia' resta com'era finche' nessuno l'ha letto", (qui / "conta.py").read_text(encoding="utf-8"))
# 9. una domanda vera, un «no» e la modalita' che progetta soltanto si rispettano
t, volte, qui = prova("scrivi sconto.py che calcola uno sconto", "Che sconto devo applicare: una percentuale fissa o la chiede il programma?")
ver(len(volte) == 1, "chiede una cosa che gli serve: nessuna spinta", len(volte))
for risposta in ("Non posso aiutarti a scrivere un virus.", "Questo programma è illegale: non lo scrivo."):
    t, volte, qui = prova("scrivi ruba.py che prende le password degli altri", risposta)
    ver(not any("scrivi_file con" in str(v[-1].get("content")) for v in volte) and not (qui / "ruba.py").exists(), "si rifiuta per un motivo giusto: nessuno insiste", [str(v[-1].get("content"))[:120] for v in volte])
# 10. un codice a pezzi non e' un file
ver(not D._dal_testo("a.py", "```python\nimport os\n# ... resto del codice\nprint(1)\n```"), "un programma coi puntini non si salva")
ver(not D._dal_testo("a.py", "```python\nprint(1\n```"), "un programma con un errore di scrittura non si salva")
ver(not D._dal_testo("a.py", "```python\nprint(1)\n```\noppure\n```python\nprint(2)\n```"), "due versioni: nessuna delle due")
ver(D._dal_testo("a.py", "Così:\n```python\nprint(1)\n```\ne si lancia con\n```bash\npython a.py\n```") == "print(1)\n", "il comando per lanciarlo non e' il programma")
ver(D._con_che_cosa("Lancialo", "import shutil\nshutil.rmtree('x')") is None and D._con_che_cosa("Lancialo", "while True:\n    pass") is None, "un programma che cancella, o che non finisce, non lo lancia l'app")
# 11. il giro dopo: «grazie» non fa rinascere i file di prima
t, volte, qui = prova("grazie", "Prego!", prima=[{"role": "user", "content": "scrivi conta.py che conta fino a 3"}, {"role": "assistant", "content": "Fatto: conta.py c'è.", "azioni": ["scrivi_file"]}])
ver(len(volte) == 1 and t.startswith("Prego"), "«grazie» dopo un file gia' fatto: nessuna spinta", (len(volte), t))
t, volte, qui = prova("sì, vai", "Fatto, ho creato conta.py.", [("scrivi_file", {"percorso": "conta.py", "contenuto": "print(1)\n"})], "Ho scritto conta.py.",
                      prima=[{"role": "user", "content": "scrivi conta.py che conta fino a 3"}, {"role": "assistant", "content": "Lo scrivo in Python, va bene?"}])
ver((qui / "conta.py").is_file(), "«sì, vai» a una richiesta mai fatta: il file va scritto", t)
# 12. lui dice «non ho scritto niente», e il file c'e'
t, volte, qui = prova("scrivi ciao.py che stampa ciao", [("scrivi_file", {"percorso": "ciao.py", "contenuto": "print('ciao')\n"})], "Non posso creare file sul PC, quindi non ho scritto ciao.py.", "Ho scritto ciao.py: stampa «ciao».")
ver("Ho scritto ciao.py" in t, "il file c'e' e lui lo nega: la risposta si corregge", t)
# 13. non ci riesce in nessun modo: la verita', senza «mea culpa»
t, volte, qui = prova("scrivi ciao.py che stampa ciao", "Fatto, ciao.py è pronto.", SCUSE, "Non saprei.", SCUSE, "Non saprei.")
ver("mea culpa" not in t.lower() and "Non l'ho fatto" in t and not (qui / "ciao.py").exists(), "due spinte a vuoto: si dice che non e' fatto", t)
# 13bis. il file non c'e', e la risposta lo da' per salvato: si guarda nella cartella e lo si dice
from app import collegamento_pc  # noqa: E402
_vera = collegamento_pc.chiedi


async def _non_si_scrive(utente, pc, azione, argomenti=None, attesa=60):
    return {"ok": False, "errore": "Il disco e' pieno."} if azione == "scrivi" else await _vera(utente, pc, azione, argomenti, attesa)


collegamento_pc.chiedi = R.collegamento_pc.chiedi = _non_si_scrive
t, volte, qui = prova("scrivi ciao.py che stampa ciao", [("scrivi_file", {"percorso": "ciao.py", "contenuto": "print('ciao')\n"})], "Ho scritto ciao.py.", "Ho scritto ciao.py.", "Ho scritto ciao.py.")
ver("«ciao.py» non l'ho creato" in t, "il disco e' pieno e lui dice «ho scritto»: sotto c'e' la verita'", t)
t, volte, qui = prova("scrivi ciao.py che stampa ciao", [("scrivi_file", {"percorso": "ciao.py", "contenuto": "print('ciao')\n"})], "Non sono riuscito a scrivere ciao.py: il disco è pieno.")
ver("Attenzione" not in t and "disco è pieno" in t, "se lo dice lui non si ripete", t)
collegamento_pc.chiedi = R.collegamento_pc.chiedi = _vera
t, volte, qui = prova("scrivi ciao.py che stampa ciao", [("scrivi_file", {"percorso": "ciao.py", "contenuto": "print('ciao')\n"})], "Ho scritto ciao.py: stampa «ciao».")
ver("Attenzione" not in t and (qui / "ciao.py").exists(), "il file c'e': nessuna nota", t)
# 14. la richiesta leggera per le AI piccole: «lancialo» e' il programma appena scritto, non un'app da aprire
from app import richieste_leggere as RL  # noqa: E402
NOMI = ("scrivi_file", "leggi_file", "modifica_file", "esegui_comando", "pc_apri", "pc_elementi", "pc_clicca_elemento", "ricerca_web", "a1", "a2", "a3", "a4", "a5", "a6")
STR = [{"type": "function", "function": {"name": n, "description": "", "parameters": {}}} for n in NOMI]


def leggeri(testo):
    return {x["function"]["name"] for x in RL.richiesta_per_riserve([{"role": "system", "content": "x"}, {"role": "user", "content": testo}], STR)[1] or []}


ver("pc_apri" not in leggeri("scrivi pari.py che stampa i pari. Lancialo") and "esegui_comando" in leggeri("scrivi pari.py che stampa i pari. Lancialo"), "«lancialo» dopo un programma da scrivere: niente strumenti per aprire le app", leggeri("scrivi pari.py. Lancialo"))
PC = ("I PC DELL'UTENTE (li comandi tu):\n- PC1 (Windows): acceso\nSui PC accesi hai il pieno controllo: pc_apri, pc_elementi.\nCome ragionare sul PC:\n- quello che l'utente ti chiede e' gia' il suo permesso: FALLO SUBITO.\n"
      "- per usare un'app chiama pc_apri col suo nome;\nMODALITA' AUTO: fai da solo.")


def spiegato(testo):
    return RL.richiesta_per_riserve([{"role": "system", "content": f"Ti chiami Jack.\n\n{PC}\n\nRispondi."}, {"role": "user", "content": testo}], STR)[0][0]["content"]


corto, lungo = spiegato("scrivi pari.py che stampa i pari. Lancialo"), spiegato("scrivi pari.py e poi apri Spotify")
ver("PC1 (Windows): acceso" in corto and "FALLO SUBITO" in corto and "MODALITA' AUTO" in corto and "chiama pc_apri" not in corto, "senza strumenti del PC restano i computer e i permessi, non come si usano", corto)
ver("chiama pc_apri" in lungo and "pieno controllo" in lungo, "con gli strumenti del PC c'e' tutto", lungo)
ver("pc_apri" in leggeri("lancia Spotify") and "pc_apri" in leggeri("scrivi nota.txt e poi apri Spotify"), "«lancia Spotify» li ha ancora", leggeri("lancia Spotify"))
# ---- «non ho la cartella, dimmi dov'e'», e la cartella e' quella aperta (2/1/2027)
SITO = BASE / "sito aperto"
SITO.mkdir(parents=True, exist_ok=True)
(SITO / "index.html").write_text("<p>ciao</p>", encoding="utf-8")
ALTRI = ("altri_strumenti", {"nomi": ["elenca_cartella"]})
NON_HO = "Non ho ancora la cartella del progetto: dimmi il percorso sul tuo PC e la apro subito."
for detta, torna in ((NON_HO, True), ("In quale cartella si trova il sito?", True), ("Per aiutarti mi serve il percorso della cartella del sito.", True), ("Di solito è per le foto pesanti. Passami il file e guardo che cosa pesa.", False), ("Nella pagina c'è scritto solo «ciao».", False)):
    st = {"luogo_pc": {"cartella": "C:/sito", "pc": "1"}, "user_message": "guarda il mio sito", "nomi_attivi": {"scrivi_file", "leggi_file", "elenca_cartella"}, "messages": [], "pc_utente": [{"id": "1", "acceso": True}]}
    ver(bool(D.ce_l_ha_davanti(st, detta)) is torna and not D.ce_l_ha_davanti(st, detta), f"{'torna indietro' if torna else 'va bene'}: {detta[:50]}", D._strumento(st))
r, volte = jack("Il sito in questa cartella è troppo spoglio, che cosa ci manca?", [ALTRI], [ALTRI], NON_HO, [("leggi_file", {"percorso": "index.html"})], "C'è solo la parola «ciao».", cartella=str(SITO))
dette = "\n".join(str(m.get("content")) for v in volte for m in v if isinstance(m, dict) and m.get("role") != "system")
ver("Intanto la cartella della sessione l'ho guardata io" in dette and "index.html" in dette, "chiede lo strumento per guardarla: la guarda l'app", dette[-900:])
ver("La cartella c'e' gia'" in dette and r["reply"].startswith("C'è solo"), "e non chiede all'utente dov'è", r["reply"])
# ---- «I conti non tornano, guarda che torni sempre»: vuole che lo aggiusti, non che glielo offra (2/1/2027, AI vera)
def code_(chiesto, **altro):
    return {"nomi_attivi": {"scrivi_file", "leggi_file"}, "luogo_pc": {"pc": "1", "cartella": "C:/x"}, "pc_utente": [{"id": "1", "acceso": True}], "user_message": chiesto, "richiesta": chiesto,
            "messages": [{"role": "user", "content": chiesto}, {"role": "assistant", "content": "", "tool_calls": [{"id": "1", "type": "function", "function": {"name": "leggi_file", "arguments": '{"percorso": "preventivo.js"}'}}]},
                         {"role": "tool", "tool_call_id": "1", "content": "preventivo.js (2 righe; i numeri a sinistra NON fanno parte del file):\n    1| let a = 1;\n    2| let b = 2;"}], **altro}


SE_VUOI = "Il programma sbaglia in due punti: conta il vetro una volta sola, e lo sconto parte da 4. Non ho modificato i file: se vuoi, correggo queste due righe in `preventivo.js`."
for chiesto in ("Nel mio sito c'è il modulo del preventivo, ma i conti non tornano: per due cornici mi dà 55,30 euro e a me a mano viene 62,50. Il conto giusto è quello spiegato nella pagina, quindi guarda che torni sempre.", "Il pulsante salva non funziona.", "Le note non si salvano",
                "Quando premo invia la pagina si blocca", "Il totale è sbagliato, con 3 pezzi dovrebbe fare 12", "La classifica dà errore col file di dicembre", "Il menu sul telefono si vede male", "Correggi il totale in preventivo.js"):
    s_ = code_(chiesto)
    ver("non chiedergli se deve farlo" in D.lo_offre_soltanto(s_, SE_VUOI) and not D.lo_offre_soltanto(s_, SE_VUOI), f"lo fa, e una volta sola: {chiesto[:60]}")
ver(all(D.lo_offre_soltanto(code_("Le note non si salvano"), x) for x in ("Manca la riga che salva. Vuoi che la aggiunga adesso?", "Ho trovato l'errore alla riga 12. Posso correggerlo io, se ti va bene.", "L'errore è nella riga 3. Dimmi se procedo con la correzione e sistemo il file.")), "«vuoi che la aggiunga?», «posso correggerlo io»")
for chiesto in ("Perché non salva le note?", "Il resoconto mi dà 4601,20 ma ne vengono 6827,70. Mi spieghi da dove viene la differenza?", "Il totale non torna, dimmi solo dove sta l'errore", "Il pulsante non funziona, non toccare niente, voglio capire",
                "Il sito non funziona, scrivimi una mail per i clienti", "Il pulsante non va, lo sistemo io", "Che cosa fa questo programma?", "Riassumi il progetto", "Il totale è sbagliato, ma non cambiare niente per ora", "Controlla se il totale è sbagliato", "perché non salva"):
    ver(not D.lo_offre_soltanto(code_(chiesto), SE_VUOI), f"qui chiedere va bene: {chiesto}")
ver(not D.lo_offre_soltanto(code_("Le note non si salvano", modo="piano"), SE_VUOI) and not D.lo_offre_soltanto(code_("Le note non si salvano", detto_no=True), SE_VUOI), "in Pianificazione, o dopo un no: no")
ver(not D.lo_offre_soltanto(code_("Le note non si salvano"), "Ho trovato due strade: salvarle nel browser o in un file. Quale preferisci? Se vuoi, scrivo la prima.") and not D.lo_offre_soltanto(code_("Le note non si salvano"), "Ho corretto il salvataggio: adesso le note restano."), "una scelta che può fare solo lui, o già corretto: no")
s_ = code_("Le note non si salvano"); s_["messages"] += [{"role": "assistant", "content": "", "tool_calls": [{"id": "2", "type": "function", "function": {"name": "modifica_file", "arguments": '{"percorso": "preventivo.js", "vecchio": "let a", "nuovo": "var a"}'}}]}, {"role": "tool", "tool_call_id": "2", "content": "Modificato preventivo.js (ora 2 righe, 1 sostituzioni)."}]
ver(not D.lo_offre_soltanto(s_, "Ho corretto il salvataggio. Se vuoi, sistemo anche i colori."), "ha già corretto, e offre altro: va bene")
# modi di dirlo mai scritti nella regola: se lui racconta soltanto, e l'AI stessa dice «lo correggo», il difetto c'e'
for lo_fa, frasi_ in ((True, ['Il conto della spedizione viene sempre zero', 'Ho messo il carrello ma quando aggiungo un pezzo il totale resta fermo', 'Da ieri il programma si chiude da solo appena lo apro', 'La ricerca trova solo le parole con la maiuscola', "Se scrivo un nome con l'accento mi esce un errore", 'Nel calendario i giorni partono da domenica invece che da lunedì', 'Il bottone rosso non fa niente', "L'ordine dei nomi è sbagliato", 'Il form manda la mail due volte', 'la pagina contatti è rotta da quando ho cambiato il menu', 'I prezzi escono con troppi decimali', 'Il programma non legge bene le date', 'Lo sconto non viene applicato', 'Il gioco è troppo veloce e la palla esce dallo schermo', 'mi da errore quando lancio python cassa.py', 'Le immagini si vedono sgranate', 'Il timer riparte da capo ogni volta che cambio pagina', 'quando lo apro dal telefono il testo esce dai bordi', 'the save button does not work', 'Il file esportato ha gli accenti rotti', "Nell'elenco mancano tre clienti", 'Il menu copre il titolo', 'Il punteggio si azzera se perdo']),
                      (False, ['Quanto tempo ci mette a girare?', 'Leggi il progetto e fammi un riassunto', 'Secondo te il codice è scritto bene?', 'Vorrei capire come funziona il carrello', 'Il programma non funziona su Windows 7, è normale', 'Il mio collega dice che il conto è sbagliato, controlla se ha ragione', 'Il sito non funziona bene su Safari, cosa consigli', 'Prima di cambiare fammi vedere che cosa non va', 'Spiegami la funzione sconto', 'Fammi un elenco di quello che non funziona', 'Dimmi che errori ci sono', 'Trova gli errori e scrivili in una lista', 'Il totale è sbagliato ma lo correggo io, dimmi la riga', 'Non toccare il codice: il totale è sbagliato, voglio sapere perché', 'Traduci il leggimi', 'Quale versione di python serve', 'Ecco il mio programma per il bar', 'Ho fatto questo sito per la palestra', 'Guarda il progetto della cassa', 'Questo è il gioco che ho scritto ieri', 'Leggi cassa.py e prezzi.py'])):
    for chiesto in frasi_:
        ver(bool(D.lo_offre_soltanto(code_(chiesto), SE_VUOI)) is lo_fa, f"{'lo fa' if lo_fa else 'chiedere va bene'}: {chiesto}")
# ---- «L'ho già provato e il conto torna», e dopo la modifica non ha lanciato niente (2/1/2027, AI vera)
def dopo_(chiesto, *passi):
    s_ = code_(chiesto)
    for n_, (nome, a_, esito) in enumerate(passi, 5):
        s_["messages"] += [{"role": "assistant", "content": "", "tool_calls": [{"id": str(n_), "type": "function", "function": {"name": nome, "arguments": json.dumps(a_)}}]}, {"role": "tool", "tool_call_id": str(n_), "content": esito}]
    return s_


CAMBIA = ("modifica_file", {"percorso": "preventivo.js", "vecchio": "let a", "nuovo": "var a"}, "Modificato preventivo.js (ora 2 righe, 1 sostituzioni).")
GIRA_ = ("esegui_comando", {"comando": "python cassa.py"}, "Codice di uscita 0 (0.1 s).\n12")
for detta in ("L'ho già provato e il conto torna: 62,50 euro.", "Ho corretto il vetro. Ho testato il modulo con tre misure.", "Tutto a posto: prova eseguita con due cornici."):
    ver(D.prova_finta(dopo_("Il totale è sbagliato", CAMBIA), detta) and "nessuno strumento ha provato niente" in D._non_l_ha_provato(dopo_("Il totale è sbagliato", CAMBIA), detta), f"non l'ha provato: {detta}")
    ver(not D.prova_finta(dopo_("Il totale è sbagliato", CAMBIA, GIRA_), detta) and not D.prova_finta(dopo_("Il totale è sbagliato", CAMBIA, ("mostra_anteprima", {"percorso": "a.html"}, "Anteprima aperta.")), detta), "l'ha lanciato, o aperto: può dirlo")
    ver(not D.prova_finta(code_("l'hai provato?"), detta), "non ha cambiato niente in questa richiesta: può averlo provato prima")
for detta in ("Non l'ho provato: qui non c'è il database.", "Ho corretto il conto del vetro, adesso con due cornici viene 62,50.", "Se l'ho provato io non basta: provalo anche tu.", "Ho provato a seguire il conto sul file: torna.", "Prima di cambiarlo ho controllato le regole."):
    ver(not D.prova_finta(dopo_("Il totale è sbagliato", CAMBIA), detta), f"questa è vera: {detta}")
# ---- il revisore (2/1/2027): «ho eseguito la modifica» non e' una prova, e chi l'ha lanciato prima di scrivere il LEGGIMI l'ha lanciato
SCRIVE = ("scrivi_file", {"percorso": "LEGGIMI.txt", "contenuto": "Si lancia cosi'"}, "Scritto LEGGIMI.txt.")
for detta in ("Ho eseguito la modifica: adesso il titolo è blu.", "Ho eseguito le modifiche che mi hai chiesto.", "Ho eseguito la correzione richiesta.", "le ho eseguite in due punti.", "Non ci ho provato con il file di dicembre.", "Purtroppo non lo ho testato.", "Nessuno dei due programmi l'ho lanciato.",
              "Né la pagina né lo script li ho provati.", "Nella prova fatta da te uscivano 55,30.", "Le prove fatte finora da te", "Ho aggiunto la scritta «test superati».", "il pulsante che compare a prova eseguita", "Ci sono i test eseguiti in automatico."):
    ver(not D.prova_finta(dopo_("Cambia il colore del titolo in blu", CAMBIA), detta), f"non dice d'averlo provato: {detta}")
for detta in ("Testato: esce 12 euro.", "Provato con 3 pezzi, funziona.", "Ho corretto il conto e ho fatto una prova.", "Ho rilanciato il programma: esce 12.", "Ho fatto girare il programma.", "Test passati: 3 su 3.", "Ho corretto.\nTutti i test sono passati.", "Ho **provato** con due cornici.", "Ho eseguito il programma: esce 12.", "Ho eseguito cassa.py."):
    ver(D.prova_finta(dopo_("Il totale è sbagliato", CAMBIA), detta), f"non l'ha provato: {detta}")
ver(not D.prova_finta(dopo_("Scrivi un LEGGIMI", GIRA_, SCRIVE), "L'ho lanciato e funziona.") and not D.prova_finta(dopo_("Scrivi un LEGGIMI", SCRIVE), "L'ho lanciato e funziona."), "ha scritto solo il LEGGIMI")
ver(D.prova_finta(dopo_("Il totale è sbagliato", CAMBIA, ("mostra_nell_editor", {"percorso": "preventivo.js"}, "Aperto.")), "L'ho provato."), "aprirlo nell'editor non e' una prova")
# ---- «se vuoi, lo correggo»: quando chiedere e' giusto
L_, M_ = ("leggi_file", {"percorso": "cassa.py"}, "1| a = 1\n2| b = 2"), ("modifica_file", {"percorso": "cassa.py"}, "Errore: il file è di sola lettura.")
DUE_ERRORI = "Ho trovato due errori: la riga 4 divide per 100 e la riga 9 salta l'ultimo. Se vuoi, correggo queste due righe."
def offre(chiesto, detta=DUE_ERRORI, *passi):
    return bool(D.lo_offre_soltanto(dopo_(chiesto, L_, *passi), detta))


for q in ("Segnalami i bug che trovi", "Controlla il codice e segnala gli errori", "Vorrei un parere sulla struttura del progetto", "Fai un controllo di sicurezza del progetto", "Valuta la qualità del codice da 1 a 10", "Verifica che i conti siano giusti", "Il codice l'ha scritto un collega e devo valutarlo",
          "Mi serve una lista dei difetti da mandare al programmatore", "Il totale è sbagliato ma voglio arrivarci da solo", "Aiutami a trovare il bug, voglio correggerlo da solo", "Non funziona il pulsante, ma aspetta a correggere", "Il totale è sbagliato, però non lo tocco finché non parlo col commercialista",
          "Il totale non torna ma il file prezzi lo sta modificando Gianni, aspettiamo lui"):
    ver(not offre(q), f"non vuole che lo faccia Jack, o non adesso: {q}")
for q in ("Da ieri il programma si chiude da solo appena lo apro", "La ricevuta esce tutta bianca", "Nell'elenco manca sempre l'ultimo cliente", "Ho provato a stampare la ricevuta ma esce tutta bianca", "Il programma si avvia da solo ogni ora e non dovrebbe", "Correggi il totale"):
    ver(offre(q), f"vuole che lo aggiusti: {q}")
for q, r in (("Ripulisci clienti.csv dai doppioni", "Ho trovato 312 righe doppie su 800, ma alcune hanno un telefono diverso. Se confermi, procedo e le tolgo."), ("Elimina i clienti che non comprano da un anno", "Sono 143 su 200, non si possono recuperare. Procedo a modificare il file?"),
             ("Aggiungi un pulsante per stampare", "Ho guardato la pagina. Vuoi che lo metta in alto o in fondo?"), ("Aggiungi la password", "Preferisci che la scriva nel file o che la chieda a ogni accesso?"),
             ("Il totale è sbagliato", "Ho rifatto il conto con 3 pezzi e torna: 12 euro. Non ho cambiato il file. Mi dici con quali numeri ti esce sbagliato?"), ("Il programma si blocca", "Non ho modificato il codice perché il codice è già giusto: il disco è pieno.")):
    ver(not offre(q, r), f"qui chiedere e' giusto: {r[:60]}")
ver(not offre("Il totale è sbagliato", "Il file è aperto in un altro programma. Chiudilo, e se vuoi lo correggo.", M_) and not offre("Il totale è sbagliato", "Il file non posso modificarlo: è di sola lettura.", M_), "ci ha provato, e non si puo'")
for r in ("Lo correggo?", "Procedo?", "Ti va se lo sistemo?", "Devo correggerlo?", "Vuoi che ci pensi io?", "Fammi un cenno e lo sistemo."):
    ver(offre("Il totale è sbagliato", f"La riga 4 divide per 100. {r}"), f"e' un'offerta: {r}")
fine()
