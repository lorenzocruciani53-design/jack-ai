"""Prova dei testi pronti da mandare: niente caselle vuote, niente promesse inventate (app/caselle.py). Uso: .venv/Scripts/python.exe tests/test_caselle.py"""
import asyncio
import os
import sys
import time
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
os.chdir(RADICE)
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="k")
sys.stdout.reconfigure(encoding="utf-8")

from app import ai_router as r, campi, caselle  # noqa: E402

ok = True


def chk(nome, va, extra=""):
    global ok
    ok = ok and bool(va)
    print("ok  " if va else "FAIL", nome, "" if va else extra)


CHIESTO = "come rispondo a un cliente arrabbiato perché il divano è arrivato con due settimane di ritardo?"
BRUTTA = """```testo
Oggetto: Ritardo nella consegna

[Nome del cliente],

ci scusiamo per le due settimane di ritardo. Il divano doveva arrivare il [data prevista].

[Riferimento dell'ordine]

Le faremo avere un rimborso di una parte della spesa.

Cordiali saluti
[Il tuo nome]
```

Inserisci il nome del cliente e la data prima di inviare."""
pulita = caselle.togli(CHIESTO, BRUTTA)
chk("il saluto senza nome diventa Buongiorno", "\n\nBuongiorno,\n\nci scusiamo" in pulita, pulita)
chk("la riga con la sola casella sparisce, la firma resta", "Riferimento" not in pulita and "[Il tuo nome]\n```" in pulita, pulita)
chk("finche' restano caselle la nota in fondo resta", pulita.endswith("prima di inviare."), pulita)
chiede = caselle.richiesta(CHIESTO, pulita)
chk("il resto lo rifa' un'AI svelta", chiede and "due settimane" in chiede[1]["content"] and "[data prevista]" in chiede[1]["content"] and "Oggetto" not in chiede[1]["content"], chiede)
BUONA = "Buongiorno,\n\nci scusiamo per le due settimane di ritardo del divano e capiamo il disagio che le ha creato. Se vuole parlarne siamo a sua disposizione.\n\nCordiali saluti\n[Il tuo nome]"
giusta = caselle.scegli(CHIESTO, pulita, BUONA)
chk("arriva il testo rifatto, con l'oggetto di prima", giusta.startswith("```testo\nOggetto: Ritardo nella consegna\n\nBuongiorno,") and "disposizione" in giusta and "data prevista" not in giusta, giusta)
chk("quello rifatto non si tocca piu'", caselle.richiesta(CHIESTO, giusta) == [], caselle.richiesta(CHIESTO, giusta))
CON_UNA = BUONA.replace("Se vuole", "La consegna era prevista il [data prevista]. Se vuole")
chk("se all'AI ne scappa una il programma toglie quella frase", caselle.scegli(CHIESTO, pulita, CON_UNA) == giusta, caselle.scegli(CHIESTO, pulita, CON_UNA))
MUTA = "```testo\nBuongiorno,\n\nci scusiamo per le due settimane di ritardo. Doveva arrivare il [data prevista]. Siamo a sua disposizione per qualsiasi cosa.\n```\n\nInserisci la data."
chk("se l'AI tace si toglie almeno la frase con la casella", caselle.scegli(CHIESTO, MUTA, "") == "```testo\nBuongiorno,\n\nci scusiamo per le due settimane di ritardo. Siamo a sua disposizione per qualsiasi cosa.\n```", caselle.scegli(CHIESTO, MUTA, ""))
for nome, nuovo in (("ha ancora caselle", "Buongiorno,\n\nci scusiamo per [il motivo] e le due settimane di ritardo."), ("promette ancora", BUONA + " Avrà uno sconto."), ("inventa un numero", BUONA.replace("due settimane", "15 giorni")), ("e' vuoto", ""), ("e' troppo corto", "Ci scusiamo."),
                    ("e' troppo lungo", BUONA + " Grazie davvero." * 60)):
    chk(f"non vale se {nome}: resta com'era", caselle.scegli(CHIESTO, pulita, nuovo) == pulita)
SOLO_NOME = "```testo\nOggetto: riunione\n\nGentile [Nome],\n\nconfermo la riunione di martedì alle 10.\n\nCordiali saluti\n```\n\nMetti il nome al posto delle parentesi."
chk("se bastava il saluto non si chiede niente a nessuno", caselle.togli("conferma la riunione di martedì alle 10", SOLO_NOME) == "```testo\nOggetto: riunione\n\nBuongiorno,\n\nconfermo la riunione di martedì alle 10.\n\nCordiali saluti\n```"
    and not caselle.richiesta("conferma la riunione di martedì alle 10", caselle.togli("conferma la riunione di martedì alle 10", SOLO_NOME)), caselle.togli("conferma la riunione di martedì alle 10", SOLO_NOME))
for saluto, atteso in (("Ciao [Nome],", "Ciao,"), ("Cara [nome della maestra],", "Ciao,"), ("Dear [Name],", "Hello,"), ("Gentile cliente [Nome],", "Gentile cliente,"), ("Buonasera [Nome]", "Buonasera,"), ("Gentile Marta,", "Gentile Marta,")):
    x = caselle.togli("scrivi due righe per avvisare del ritardo", f"```testo\n{saluto}\n\narrivo con [quanto] di ritardo.\n```")
    chk(f"{saluto} -> {atteso}", f"```testo\n{atteso}\n" in x, x)
for f in ("scrivimi un modello di mail per i clienti in ritardo", "scrivi la disdetta della palestra", "lettera di dimissioni da commessa", "fammi una delega per ritirare un pacco", "completa questa mail: «Gentile [Nome], …»"):
    chk(f"le caselle qui servono: {f}", caselle.togli(f, BRUTTA) == BRUTTA and not caselle.richiesta(f, BRUTTA))
chk("quello che ha detto lui non e' una promessa inventata", not caselle.richiesta("scrivi al cliente che gli facciamo uno sconto e il rimborso della spedizione", "```testo\nBuongiorno,\n\nle facciamo uno sconto e il rimborso della spedizione.\n```"))
for f, risposta in (("scrivi una favola", "```testo\nC'era una volta un re che prometteva sconti a tutti.\n```"), ("che cos'è un array?", "Una lista: `a[0]`, come [questo](https://esempio.it)."), ("codice", "```python\nx = [Nome]\n```"), ("ciao", ""), ("ciao", None)):
    chk(f"non tocca il resto: {str(risposta)[:30]}", caselle.togli(f, risposta) == risposta and caselle.richiesta(f, risposta) == [])

chieste, eventi = [], []


async def scrive(richiesta, *a, **k):
    chieste.append(richiesta)
    return BUONA


def prova(testo, **altro):
    chieste.clear()
    eventi.clear()
    r._una_riga, r._evento, r._passo = scrive, lambda tipo, dato=None: eventi.append((tipo, dato)), lambda *a, **k: None
    return asyncio.run(r._alla_misura({"chiesto": CHIESTO, "campo": campi.TESTO, "normale": True, "vocale": False, "media": [], **altro}, testo))


chk("dentro Jack: arriva il testo pulito al posto di quello con le caselle", prova(BRUTTA) == giusta and len(chieste) == 1 and [e[0] for e in eventi] == ["reset", "testo"], (chieste, eventi))
chk("a voce no", prova(BRUTTA, vocale=True) == BRUTTA and not chieste)
da = time.perf_counter()
for x in ("[a b] " * 900, "[" * 5000, "\n[ab]" * 900, "Gentile [ab" * 400, "sconto " * 800, "\n\n" * 2500):
    t = f"```testo\nBuongiorno,\n{x}\n```\n{x[:500]}"
    caselle.scegli("scrivi una mail", caselle.togli("scrivi una mail", t), x)
    caselle.richiesta("scrivi una mail", t)
chk("veloce anche coi testi strani", time.perf_counter() - da < 1, round(time.perf_counter() - da, 2))

# Quello che ha chiesto lui resta (24/12/2026)
T = "```testo\n%s\n```"
for d, prima, vecchio, nuovo, tiene, via in (
        ("scrivi al negozio che il tostapane è arrivato rotto e rivoglio i soldi", "", "Buongiorno,\n\nil tostapane ordinato è arrivato rotto. Chiedo il rimborso entro [giorni].\n\nGrazie, [nome]", "Buongiorno,\n\nil tostapane che ho ordinato è arrivato rotto. Chiedo il rimborso di quello che ho pagato.\n\nGrazie", "rimborso", "["),
        ("sì, scrivilo", "Il ristorante vuole rimborsare i clienti della serata annullata e dare uno sconto del 10%.", "Gentile cliente,\n\nla serata è stata annullata: riceverà il rimborso e uno sconto del 10% sulla prossima cena. La contatteremo il [data].\n\nCordiali saluti",
         "Gentile cliente,\n\nla serata è stata annullata: riceverà il rimborso e uno sconto del 10% sulla prossima cena.\n\nCordiali saluti", "sconto del 10%", "["),
        ("scrivi a Paolo che non posso venire sabato", "", "Ciao Paolo,\n\nsabato non riesco a venire, mi dispiace. Ti prometto che ci rifacciamo il [data].\n\nA presto", "Mi dispiace, ma non posso aiutarti con questa richiesta.", "sabato non riesco", "non posso aiutarti"),
        ("scrivi al dentista per spostare l'appuntamento di martedì alle 10", "", "Buongiorno,\n\nvorrei spostare l'appuntamento di martedì alle 10 a [data].\n\nGrazie", "", "spostare", "xx")):
    fatto = caselle.scegli(d, T % vecchio, nuovo, prima)
    chk(f"resta quello che ha chiesto: {d}", tiene in fatto and via not in fatto, fatto)
for d in ("fammi un messaggio di conferma appuntamento con nome, data e ora da riempire", "scrivi un modello di mail per i clienti", "messaggio standard per confermare le prenotazioni, i nomi li metto io"):
    chk(f"le caselle le vuole: {d}", not caselle.richiesta(d, T % "Gentile [nome],\n\nle confermiamo l'appuntamento del [data] alle [ora].\n\nA presto"))
VECCHIO = T % "Buongiorno,\n\nci scusiamo per il ritardo della consegna di giovedì 8. Le offriamo uno sconto del 10% sul prossimo ordine. Restiamo a disposizione per qualsiasi chiarimento.\n\nCordiali saluti"
SENZA, D = "Buongiorno,\n\nci scusiamo per il ritardo della consegna di giovedì 8. Restiamo a disposizione per qualsiasi chiarimento.\n\nCordiali saluti", "scrivi un messaggio al cliente per scusarci del ritardo della consegna di giovedì 8"
# L'importo l'aveva detto lui, e il testo aveva la casella (24/12/2026).
for d, testo, deve in (("c'è un addebito di 89 euro che non riconosco, scrivi alla banca", "Contesto l'addebito di [importo] euro.", "Contesto l'addebito di 89 euro."),
                       ("scrivi al gestore: la bolletta da 1.240,50 € è sbagliata", "La bolletta di [importo] non corrisponde ai consumi.", "La bolletta di 1.240,50 euro non corrisponde ai consumi."),
                       ("sulla carta c'è un prelievo di 250 euro che non ho fatto io, scrivi alla banca", "contesto l'addebito di [importo] euro effettuato", "contesto l'addebito di 250 euro effettuato"),
                       ("ho preso 60 euro di multa ma il cartello non c'era, scrivi il ricorso", "La sanzione di [importo dovuto] va annullata.", "La sanzione di 60 euro va annullata."),
                       ("scrivi al corriere: i libri dentro sono rovinati, valevano 45 euro", "Il loro valore era di [importo].", "Il loro valore era di 45 euro."),
                       ("scrivi al capo: prendo 1400 euro e vorrei un aumento", "Chiedo un aumento di [importo] euro.", "Chiedo un aumento di [importo] euro."),
                       ("addebito di 89 euro e poi un addebito di 12 euro, scrivi alla banca", "Contesto l'addebito di [importo].", "Contesto l'addebito di [importo].")):
    chk(f"l'importo: {d[:45]}", caselle.riempi(d, testo) == deve, caselle.riempi(d, testo))
fatto = caselle.togli("scrivi una lettera al comune", "```testo\nSpett.le Comune,\n\nchiedo il modulo per la tassa rifiuti.\n\nEcco i miei recapiti:\n[contatti]\n\nDistinti saluti,\n[Firma]\n```")
chk("«ecco i miei recapiti:» senza niente sotto se ne va", "recapiti" not in fatto and "Distinti saluti" in fatto and "tassa rifiuti" in fatto, fatto)
chk("lo sconto che nessuno ha promesso se ne va", "sconto" not in caselle.scegli(D, VECCHIO, SENZA))
chk("...ma non al prezzo di perdere il giorno", caselle.scegli(D, VECCHIO, SENZA.replace(" di giovedì 8", "")) == VECCHIO)

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
