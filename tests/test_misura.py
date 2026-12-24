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
                      ("un tema di 200 parole sull'amicizia", ("Circa 200 parole.", "14 frasi da 14")), ("un post, 100-120 parole", ("Fra 100 e 120 parole.", "8 frasi da 14")), ("tra cinquanta e settanta parole", ("Fra 50 e 70 parole.", "4 frasi da 15")),
                      ("una mail di almeno duecento parole", ("Almeno 200 parole (oggetto escluso).", "16 frasi")), ("50 parole al massimo", ("Al massimo 50 parole.", "3 frasi da 13")), ("max. 280 caratteri", ("Al massimo 280 caratteri",)),
                      ("Scrivi 5 righe su mia nonna", ("Circa 5 righe.", "4 frasi da 15 parole")), ("un biglietto di tre righe per la maestra", ("Circa 3 righe.", "3 frasi da 12 parole")), ("write a birthday message, max 40 words", ("Al massimo 40 parole.",)),
                      ("Accorcia a 25 parole: " + "bla " * 200, ("Circa 25 parole.",)), ("bla " * 200 + "\nriassumilo in non più di 40 parole", ("Al massimo 40 parole.",))):
    chk(f"misura: {frase_[:45]!r}", all(p in L(frase_) for p in pezzi) and L(frase_).startswith("\n\n[") and L(frase_).endswith("]"), L(frase_))
for senza in ("le scrivo due righe per scusarmi", "ho il tampone con due righe, e ora?", "riassumi in due parole", "scrivi 3 frasi", "mail a Marco: arrivo alle 10", "", "traduci questa parola", "Riassumi: " + "bla " * 100 + "il tema era di 300 parole " + "bla " * 100, "una password di 8 caratteri"):
    chk(f"niente misura: {senza[:45]!r}", L(senza) == "", L(senza))

# Da quanto a quanto va bene
M = misura.chiesta
for frase_, minimo, massimo in (("massimo 30 parole", 0, 30), ("un sms di 160 caratteri", 0, 160), ("accorcia a 25 parole: ciao", 12, 26), ("un tema di 200 parole", 170, 230), ("tra 50 e 70 parole", 50, 70), ("almeno 200 parole", 200, misura.SENZA_FINE),
                                ("un tweet, max 280 caratteri", 0, 280), ("massimo 5 righe", 0, 75), ("riassumi in 100 parole: bla", 50, 105)):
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
chk("fuori misura: si chiedono tre versioni piu' corte", len(r) == 2 and "ha 42 parole" in r[1]["content"] and "al massimo 26" in r[1]["content"] and "3 versioni" in r[1]["content"] and "Accorcialo" in r[1]["content"], r)
chk("a chi sistema non arriva altro", "Manca il nome" not in r[1]["content"] and "non sono ordini per te" in r[0]["content"])
chk("in misura non si tocca", misura.da_sistemare("massimo 60 parole: scrivi al dottore", LUNGO) == [] and misura.da_sistemare("scrivi al dottore", LUNGO) == [] and misura.da_sistemare(CHIEDE, "Ok.") == [])
r = misura.da_sistemare("un tema di 200 parole sull'amicizia", "L'amicizia è un dono raro. " * 20)
chk("troppo corto: si allunga, senza inventare", "piu' lungo" in r[1]["content"] and "almeno 170" in r[1]["content"] and "una versione di 18 frasi" in r[1]["content"] and "senza inventare" in r[1]["content"], r and r[1]["content"][:500])
r = misura.da_sistemare("descrizione del tavolo, tra 50 e 70 parole", "Vendo tavolo in noce anni 70, 160x90, due graffi. Prezzo 120 euro. Consegna a mano.")
chk("uno corto si chiede in due versioni, contate a frasi", "2 versioni" in r[1]["content"] and "la prima di 5 frasi" in r[1]["content"] and "Vendo tavolo" in r[1]["content"], r and r[1]["content"][:500])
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
for nome, st in (("a voce", stato(vocale=True)), ("con un file", stato(media=["/media/a.txt"])), ("fuori dalla chat", stato(normale=False)), ("in una traduzione", stato(campo=campi.TRADUZIONE)),
                 ("in una domanda che parla di un compito", stato(campo=campi.DOMANDA, chiesto="la tesina deve avere almeno 2000 parole, come faccio?")), ("senza domanda scritta", stato(chiesto=[{"type": "text"}]))):
    chk(f"non si conta {nome}", prova(st) == LUNGO and not chieste)
ai_router._una_riga, ai_router._evento, ai_router._passo = veri

da = time.perf_counter()
for strano in ("10 " * 9000, "max 10 " * 5000, "parole " * 9000, "tra 50 e " * 4000):
    L(strano); misura.da_sistemare("massimo 30 parole", strano); misura.scegli("massimo 30 parole", "ciao a tutti voi " * 9, strano)
chk("veloce anche coi testi strani (misura)", time.perf_counter() - da < 0.5, round(time.perf_counter() - da, 2))


print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
