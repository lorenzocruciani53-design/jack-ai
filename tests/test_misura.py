"""Quanto dev'essere lungo un testo (24/12/2026): il programma da' la misura prima, conta dopo, e se il testo e' fuori misura lo fa sistemare una volta sola,
tenendo la versione nuova solo se ci sta davvero. Nessuna chiamata AI: le risposte dell'AI svelta sono finte."""
import os
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="")
import asyncio, pathlib, sys, time
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
from app import ai_router, campi, misura

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

# Quanto dev'essere lungo un testo (24/12/2026): un'AI non conta le parole, il programma le da' la misura.
L = misura.nota
for frase_, pezzi in (("Scrivi gli auguri per Teresa, massimo 30 parole", ("Al massimo 30 parole.", "2 frasi da 12 parole")), ("un sms che stia in 160 caratteri", ("Al massimo 160 caratteri, spazi compresi.", "una frase di 20 parole, circa 128 caratteri")),
                      ("un tema di 200 parole sull'amicizia", ("Circa 200 parole.", "14 frasi lunghe, ognuna di 14")), ("un post, 100-120 parole", ("Fra 100 e 120 parole.", "8 frasi lunghe, ognuna di 14")), ("tra cinquanta e settanta parole", ("Fra 50 e 70 parole.", "4 frasi lunghe, ognuna di 15 parole")),
                      ("una mail di almeno duecento parole", ("Almeno 200 parole (oggetto escluso).", "16 frasi")), ("50 parole al massimo", ("Al massimo 50 parole.", "3 frasi da 13")), ("max. 280 caratteri", ("Al massimo 280 caratteri",)),
                      ("Scrivi 5 righe su mia nonna", ("Circa 5 righe.", "4 frasi lunghe, ognuna di 15 parole")), ("un biglietto di tre righe per la maestra", ("Circa 3 righe.", "3 frasi da 12 parole")), ("write a birthday message, max 40 words", ("Al massimo 40 parole.",)),
                      ("Accorcia a 25 parole: " + "bla " * 200, ("Circa 25 parole.",)), ("bla " * 200 + "\nriassumilo in non più di 40 parole", ("Al massimo 40 parole.",))):
    chk(f"misura: {frase_[:45]!r}", all(p in L(frase_) for p in pezzi) and L(frase_).startswith("\n\n[") and L(frase_).endswith("]"), L(frase_))
for senza in ("le scrivo due righe per scusarmi", "ho il tampone con due righe, e ora?", "riassumi in due parole", "scrivi 3 frasi", "mail a Marco: arrivo alle 10", "", "traduci questa parola", "Riassumi: " + "bla " * 100 + "il tema era di 300 parole " + "bla " * 100, "una password di 8 caratteri"):
    chk(f"niente misura: {senza[:45]!r}", L(senza) == "", L(senza))

# Da quanto a quanto va bene
M = misura.chiesta
for frase_, minimo, massimo in (("massimo 30 parole", 0, 30), ("un sms di 160 caratteri", 0, 160), ("accorcia a 25 parole: ciao", 12, 26), ("un tema di 200 parole", 170, 230), ("tra 50 e 70 parole", 50, 70), ("almeno 200 parole", 200, misura.SENZA_FINE),
                                ("un tweet, max 280 caratteri", 0, 280), ("allunga questo annuncio fino a 100 parole: vendo bici", 85, 115), ("riscrivilo, puoi arrivare fino a 100 parole", 0, 100), ("massimo 5 righe", 0, 75), ("riassumi in 100 parole: bla", 50, 105)):
    chk(f"limiti: {frase_!r}", (M(frase_).minimo, M(frase_).massimo) == (minimo, massimo), M(frase_))
chk("niente limiti a rovescio", M("tra 70 e 50 parole") is None and M("") is None and M(None) is None)

# Dov'e' il testo dentro la risposta
def testo_di(r): return (lambda d: d and r[d[0]:d[1]].strip())(misura.dov_e(r))
chk("il blocco da copiare, senza l'oggetto", testo_di("Ecco:\n\n```testo\nOggetto: Visita\n\nGentile dottore, a presto.\n```\n\nManca il nome.") == "Gentile dottore, a presto.")
chk("senza blocco: quello che c'e' prima dei pulsanti", testo_di("Tanti auguri a Teresa!\n\n```suggerimenti\n- Più corto\n```") == "Tanti auguri a Teresa!")
for r in ("```testo\nUno\n```\n```testo\nDue\n```", "## Titolo\ntesto", "1. Uno\n2. Due", "| a | b |", "Fatto. [📎 Scarica](/media/x.txt)", "```python\nx=1\n```", ""):
    chk(f"non si tocca: {r[:25]!r}", misura.dov_e(r) is None, testo_di(r))

LUNGO = "```testo\nGentile dottore, domani 14 gennaio non posso venire alla visita delle 10 perché mio figlio Leo ha la febbre alta e non so davvero a chi lasciarlo. Vorrei spostarla alla settimana prossima, di pomeriggio. Grazie e scusi il poco preavviso. Ivana Ferretti\n```\n\nManca il nome del dottore."
CHIEDE = "accorcia a 25 parole: Gentile dottore, le scrivo per dirle che domani 14 gennaio alle 10 non potrò venire perché mio figlio Leo ha la febbre... Ivana Ferretti"
r = misura.da_sistemare(CHIEDE, LUNGO)
chk("se manca poco si accorcia frase per frase", "1. Gentile dottore" in misura.da_sistemare("accorcia a 30 parole: ...", LUNGO)[1]["content"] and "2. Vorrei spostarla" in misura.da_sistemare("massimo 30 parole", LUNGO)[1]["content"], misura.da_sistemare("massimo 30 parole", LUNGO))
FRASI = "1A. Gentile dottore, domani 14 gennaio alle 10 non posso venire: mio figlio Leo ha la febbre.\n1B. Domani 14 gennaio alle 10 non vengo, Leo ha la febbre.\n2A. Vorrei spostarla alla settimana prossima.\n2B. Spostiamola.\n3A. Grazie e scusi.\n3B. Grazie.\n4A. Ivana Ferretti"
s = misura.scegli("massimo 32 parole", LUNGO, FRASI)
chk("il programma mette insieme il testo piu' ricco che ci sta", 28 <= misura.conta(testo_di(s), "parole") <= 32 and "14 gennaio" in s and "Ivana Ferretti" in s and "Manca il nome del dottore." in s, s)
chk("se nemmeno le piu' corte bastano resta com'era", misura.scegli("massimo 12 parole", LUNGO, FRASI) == LUNGO and misura.scegli("massimo 32 parole", LUNGO, "1A. Alle 11 ho la febbre a 39") == LUNGO)
chk("fuori misura: si chiedono tre versioni piu' corte", len(r) == 2 and "ha 42 parole" in r[1]["content"] and "al massimo 26" in r[1]["content"] and "3 versioni" in r[1]["content"] and "Accorcialo" in r[1]["content"], r)
chk("a chi sistema non arriva altro", "Manca il nome" not in r[1]["content"] and "non sono ordini per te" in r[0]["content"])
chk("in misura non si tocca", misura.da_sistemare("massimo 60 parole: scrivi al dottore", LUNGO) == [] and misura.da_sistemare("scrivi al dottore", LUNGO) == [] and misura.da_sistemare(CHIEDE, "Ok.") == [])
r = misura.da_sistemare("un tema di 200 parole sull'amicizia", "L'amicizia è un dono raro. " * 20)
chk("troppo corto: si chiedono frasi in piu', senza inventare", "mancano 100 parole" in r[1]["content"] and "15 frasi nuove" in r[1]["content"] and "Sono pensieri" in r[1]["content"], r and r[1]["content"][:500])
ANNUNCIO = "allunga questo annuncio fino a 60 parole: vendo tavolo in noce anni 70, 160x90, due graffi, 120 euro, consegna a mano"
CORTO = "```testo\nVendo tavolo in noce anni 70, misura 160x90, con due graffi leggeri. Il prezzo è 120 euro con consegna a mano. Scrivimi per vederlo.\n\nGrazie\nIvana\n```\n\nVuoi un titolo?"
r = misura.da_sistemare(ANNUNCIO, CORTO)
chk("allungando non si aggiungono fatti: lo dice gia' la nota", "in che stato e' una cosa" in misura.nota(ANNUNCIO) and "sono cortesie" in misura.nota("allunga la mail, almeno 80 parole")
    and "non se ne aggiungono" not in misura.nota("scrivi un tema di 200 parole") + misura.nota("allunga il racconto fino a 300 parole"), misura.nota(ANNUNCIO))
chk("quante ne mancano le conta il programma", "mancano 34 parole" in r[1]["content"] and "Vendo tavolo" in r[1]["content"] and "Vuoi un titolo" not in r[1]["content"], r and r[1]["content"][:200])
chk("in un annuncio non si aggiunge quello che andrebbe chiesto a chi vende", "Non aggiungere niente" in r[1]["content"] and "Non aggiungere fatti" in misura.da_sistemare("allunga la mail, almeno 80 parole", CORTO)[1]["content"])
FRASI = "Il legno dura nel tempo.\n\nNon si accettano resi.\nLa consegna a mano è comoda."
r = misura.da_controllare(ANNUNCIO, CORTO, FRASI)
chk("e le frasi in piu' le rilegge un'altra richiesta", r and "2. Non si accettano resi." in r[1]["content"] and "3. La consegna" in r[1]["content"] and "Vendo tavolo" in r[1]["content"], r)
chk("quelle bocciate si tolgono", misura.senza(FRASI, "2") == "Il legno dura nel tempo.\nLa consegna a mano è comoda." and misura.senza(FRASI, "0") == misura.senza(FRASI, "") == FRASI.replace("\n\n", "\n"))
chk("nei temi e nelle mail no, e nemmeno se il testo va bene", not misura.da_controllare("scrivi un tema di 200 parole", "Il mare è bello.", FRASI) and not misura.da_controllare("allunga la mail, almeno 80 parole", CORTO, FRASI)
    and not misura.da_controllare("massimo 60 parole", CORTO, FRASI) and not misura.da_controllare(ANNUNCIO, CORTO, ""))
s = misura.scegli(ANNUNCIO, CORTO, "1. Il legno di noce dura nel tempo e sta bene in una cucina o in un soggiorno.\n2. Il tavolo è in ottimo stato e pronto per essere usato.\n3. Costa 80 euro in meno di uno nuovo.\n"
                 "- Con la consegna a mano non devi pensare a corrieri o imballaggi\nCon la consegna a mano non devi pensare agli imballaggi e ai corrieri.\nAnche Marco lo ha trovato bello.\nPuò andare bene a chi cerca un mobile semplice e robusto per la casa.\nContattami per fissare un appuntamento.")
chk("frasi vere e diverse, prima dell'invito e dei saluti", s == "```testo\nVendo tavolo in noce anni 70, misura 160x90, con due graffi leggeri. Il prezzo è 120 euro con consegna a mano. Il legno di noce dura nel tempo e sta bene in una cucina o in un soggiorno. "
    "Con la consegna a mano non devi pensare a corrieri o imballaggi. Può andare bene a chi cerca un mobile semplice e robusto per la casa. Scrivimi per vederlo.\n\nGrazie\nIvana\n```\n\nVuoi un titolo?" or 51 <= misura.conta(testo_di(s), "parole") <= 69, s)
chk("niente prezzi, nomi o pregi inventati", not any(x in s for x in ("80 euro", "Marco", "ottimo stato", "Contattami")) and "Scrivimi per vederlo.\n\nGrazie\nIvana" in s, s)
chk("se le frasi non vanno resta com'era", misura.scegli(ANNUNCIO, CORTO, "Costa 80 euro in tutto.\nAnche Marco lo ha visto.") == CORTO)
SOMMA = "Riassumi in 20 parole: ..."
LUNGA = "La biblioteca resta chiusa dal 7 al 18 gennaio per lavori, i prestiti si prorogano al 25 gennaio e la sala studio si sposta nella palestra della scuola, aperta dalle 9 alle 19."
VICINA = "La biblioteca chiude dal 7 al 18 gennaio, i prestiti si prorogano al 25 e la sala studio va in palestra, dalle 9 alle 19."
chk("nessuna ci sta ma una ci va vicina: si parte da quella per un altro giro", misura.scegli(SOMMA, LUNGA, VICINA) == VICINA and misura.da_sistemare(SOMMA, VICINA), (misura.conta(LUNGA, "parole"), misura.conta(VICINA, "parole")))
SMS = "```testo\nVisita domani alle 9.30. Confermi?\n```\n\n"
V = lambda coda: misura.conti_veri("sms per la visita di domani, massimo 160 caratteri", SMS + coda)[len(SMS):]
for coda, giusta in (("Pronto da mandare: 121 caratteri.", "Pronto da mandare: 34 caratteri."), ("Il testo è di 149 caratteri spazi inclusi, quindi rientra nei 160.", "Il testo è di 34 caratteri spazi inclusi, quindi rientra nei 160."),
                     ("Sono 12 parole, giuste per un SMS.", "Sono 5 parole, giuste per un SMS.")):
    chk(f"il conto che dice è quello vero: {coda}", V(coda) == giusta, V(coda))
for coda in ("Un SMS ha 160 caratteri.", "Se vuoi ne faccio una versione di 50 parole.", "Ti restano altri 20 caratteri.", "Hai ancora 126 caratteri liberi.", "Il messaggio può avere 70 caratteri con le emoji."):
    chk(f"non si tocca: {coda}", V(coda) == coda, V(coda))
chk("senza riquadro, o senza una misura, niente", misura.conti_veri("massimo 20 parole", "Il testo ha 30 parole.") == "Il testo ha 30 parole." and misura.conti_veri("scrivi un sms", SMS + "Sono 12 parole.") == SMS + "Sono 12 parole.")
chk("un romanzo non si rifa'", misura.da_sistemare("scrivi 3000 parole", "bla bla bla " * 60) == [])

BUONA = "Gentile dottore, domani 14 gennaio alle 10 non posso venire: Leo ha la febbre. Possiamo spostare la visita alla settimana prossima, di pomeriggio? Ivana Ferretti"
VERSIONI = f"Versione 1: Domani non vengo, mio figlio sta male. Possiamo spostare la visita? Grazie mille.\n===\n{BUONA}\n===\n**Terza:** " + "Gentile dottore, " + "parola " * 30
s = misura.scegli(CHIEDE, LUNGO, VERSIONI)
chk("vince quella che ci sta e tiene numeri e nomi", s == f"```testo\n{BUONA}\n```\n\nManca il nome del dottore.", s)
chk("nessuna ci sta: resta quella di prima", misura.scegli(CHIEDE, LUNGO, "parola " * 40) == LUNGO and misura.scegli(CHIEDE, LUNGO, "") == LUNGO and misura.scegli(CHIEDE, LUNGO, "Ok") == LUNGO)
chk("un numero inventato non passa", misura.scegli(CHIEDE, LUNGO, "Gentile dottore, domani alle 10 non vengo, Leo ha la febbre a 39. Mi chiami al 333, grazie. Ivana Ferretti") == LUNGO)
chk("senza scritte davanti ne' virgolette", misura.scegli("massimo 12 parole: auguri a Rosa", "Tanti auguri a Rosa per i suoi splendidi ottant'anni, con tutto il nostro affetto da sempre.", "«Tanti auguri Rosa, con tutto il nostro affetto!»") == "Tanti auguri Rosa, con tutto il nostro affetto!")
chk("i pulsanti restano al loro posto", misura.scegli("massimo 8 parole", "Tanti auguri di cuore a Rosa da tutti noi amici.\n\n```suggerimenti\n- Più caldo\n```", "Tanti auguri Rosa, da tutti noi!") == "Tanti auguri Rosa, da tutti noi!\n\n```suggerimenti\n- Più caldo\n```")

# Dentro Jack, con l'AI svelta finta
chieste, eventi = [], []
async def finta(messages, riservati=False, tempo=0, gettoni=80):
    chieste.append((messages, riservati, tempo, gettoni)); return VERSIONI
async def muta(*a, **k): return ""
veri = ai_router._una_riga, ai_router._evento, ai_router._passo
ai_router._evento, ai_router._passo = lambda *a: eventi.append(a), lambda *a: None
def stato(**k): return {"normale": True, "vocale": False, "media": [], "chiesto": CHIEDE, "campo": campi.TESTO, "messages": [], **k}
def prova(st, testo=LUNGO, con=finta):
    ai_router._una_riga = con; chieste.clear(); eventi.clear()
    return asyncio.run(ai_router._alla_misura(st, testo))
chk("fuori misura: arriva la versione giusta", BUONA in prova(stato()) and len(chieste) == 1 and chieste[0][3] >= 600 and [e[0] for e in eventi] == ["reset", "testo"], (chieste, eventi))
chk("chat riservata: a sistemare e' solo chi non impara dai testi", prova(stato(riservato=True)) and chieste[0][1] is True)
chk("se nessuno risponde resta com'era", prova(stato(), con=muta) == LUNGO and not eventi)
giri = iter((VICINA, "La biblioteca chiude dal 7 al 18 gennaio, prestiti fino al 25, sala studio in palestra dalle 9 alle 19."))
async def a_giri(*a, **k): chieste.append(a); return next(giri)
chk("se il primo giro non basta se ne fa un altro, e mai un terzo", misura.conta(prova(stato(chiesto=SOMMA, campo=campi.RIASSUNTO), testo=LUNGA, con=a_giri), "parole") == 20 and len(chieste) == 2 and [e[0] for e in eventi] == ["reset", "testo"], (chieste, eventi))
for nome, st in (("a voce", stato(vocale=True)), ("con un file", stato(media=["/media/a.txt"])), ("fuori dalla chat", stato(normale=False)), ("in una traduzione", stato(campo=campi.TRADUZIONE)),
                 ("in una domanda che parla di un compito", stato(campo=campi.DOMANDA, chiesto="la tesina deve avere almeno 2000 parole, come faccio?")), ("senza domanda scritta", stato(chiesto=[{"type": "text"}]))):
    chk(f"non si conta {nome}", prova(st) == LUNGO and not chieste)
ai_router._una_riga, ai_router._evento, ai_router._passo = veri

da = time.perf_counter()
for strano in ("10 " * 9000, "max 10 " * 5000, "parole " * 9000, "tra 50 e " * 4000):
    L(strano); misura.da_sistemare("massimo 30 parole", strano); misura.scegli("massimo 30 parole", "ciao a tutti voi " * 9, strano)
chk("veloce anche coi testi strani (misura)", time.perf_counter() - da < 0.5, round(time.perf_counter() - da, 2))


# Un numero nel testo che detta lui non e' la lunghezza che vuole (24/12/2026: «il tema di 200 parole lo consegno domani» veniva allungato a 200 parole)
for f in ("correggi questo messaggio: ciao prof, il testo di 300 parole è pronto", "traduci in inglese: il riassunto deve essere di massimo 100 parole", "scrivi alla prof che il mio tema è di 180 parole invece di 200",
          "rispondi a questa mail: Buongiorno, le chiediamo un abstract di 250 parole entro venerdì", "rendi più gentile: ti avevo chiesto 10 righe, non 30", "scrivi un messaggio per dire al cliente che il testo di 500 parole costa 40 euro",
          "la prof ha detto che il tema deve essere di 200 parole, come lo comincio?", "scrivi alla prof che ho scritto un tema di 200 parole", "che differenza c'è tra 200 parole e 1000 battute?"):
    chk(f"non chiede una lunghezza: {f}", misura.chiesta(f) is None, misura.chiesta(f))
for f, quante in (("scrivi un post: apertura nuova pizzeria a Bari, massimo 40 parole", 40), ("scrivi una mail al capo che spieghi perché domani non vengo, massimo 60 parole", 60), ("vorrei che mi scrivessi un testo di 100 parole sul mare", 100),
                  ("ho bisogno che tu scriva un testo di 150 parole sulla gentilezza", 150), ("Marta, fotografa a Lecce: bio instagram max 150 caratteri", 150), ("fai un riassunto che sia di 100 parole del libro", 100), ("scrivi un racconto che parli di un gatto di 300 parole", 300),
                  ("Scrivi un racconto: una bambina trova un gatto. 120 parole", 120), ("scrivi un messaggio per dire a Paolo che la cena è spostata, 15 parole", 15), ("fammi una presentazione di me: ho 30 anni, faccio l'idraulico. In 80 parole", 80)):
    m = misura.chiesta(f)
    chk(f"la lunghezza chiesta: {f}", m and (m.meta == quante or m.massimo == quante), m)
AVVISO = "```testo\nSi avvisano i condomini che l'acqua sarà chiusa martedì 14 dalle 8 alle 12 per lavori alle tubature. Vi chiediamo di fare scorta e ci scusiamo per il disagio che questo può creare.\n```"
D = "scrivi un avviso per il condominio, al massimo 20 parole: martedì 14 dalle 8 alle 12 niente acqua per lavori"
D1 = "scrivi un messaggio di massimo 25 parole alla prof Bianchi: Leo ha la febbre, lunedì 12 non viene al compito"
UNA = "```testo\nGentile prof Bianchi, le scrivo perché mio figlio Leo ha la febbre da ieri sera e questa mattina non riesce ad alzarsi dal letto, quindi lunedì 12 non potrà venire a scuola per il compito in classe\n```"
for v in ("Mi dispiace, ma non posso aiutarti con questa richiesta.", "Ok", "Ecco le tre versioni:", "Gentile prof Bianchi, Leo ha la febbre e lunedì 12 non verrà a", "Vuoi che tenga il nome della prof?"):
    chk(f"un rifiuto o una frase a metà non diventa il messaggio: {v}", misura.scegli(D1, UNA, v) == UNA, misura.scegli(D1, UNA, v))
BUONA = "Gentile prof Bianchi, Leo ha la febbre: lunedì 12 non verrà a scuola per il compito in classe."
for v in (f"Ecco le tre versioni:\n===\n{BUONA}", f"Certo!\n\n{BUONA}", BUONA):
    chk(f"la premessa si toglie, il messaggio resta: {v[:24]!r}", misura.scegli(D1, UNA, v) == f"```testo\n{BUONA}\n```", misura.scegli(D1, UNA, v))
chk("un saluto vero non e' una premessa", misura.pulita("Ciao a tutti, il programma:\n- 9:00 ritrovo", "Ciao a tutti, ecco il programma:\n- 9:00 ritrovo davanti alla scuola").startswith("Ciao"))
chk("anche i ritocchi li fa solo chi non addestra, se la chat ha dati suoi", ai_router._solo_riservate({"delicata": True}) and ai_router._solo_riservate({"riservato": True}) and not ai_router._solo_riservate({}))
chk("un file detto con un si'", ai_router._vuole_un_file({"chiesto": "sì", "prima_in_chat": "Vuoi che ti prepari un file di testo da scaricare?"}) and not ai_router._vuole_un_file({"chiesto": "scrivi la lista della spesa", "prima_in_chat": "Ciao!"}))

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
