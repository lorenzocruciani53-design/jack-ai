"""«Non ho capito», «fallo tu», «troppo banali»: i messaggi corti che parlano della risposta di prima (app/seguito.py). Senza AI e senza rete."""
import os, sys
for _k in ("SUPABASE_URL", "SUPABASE_KEY", "SUPABASE_SERVICE_KEY", "OPENROUTER_API_KEY"):
    os.environ[_k] = ""
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import asyncio
from app import ai_router, config, seguito as s

assert not config.SUPABASE_URL
male = 0


def ok(nome, vero):
    global male
    male += not vero
    print(("PASS " if vero else "FAIL ") + nome)


U, A = lambda t: {"role": "user", "content": t}, lambda t: {"role": "assistant", "content": t}
LUNGA = [U("fondo, etf o conto deposito?"), A("Dipende. " + "Il costo del fondo pesa sul rendimento netto nel lungo periodo. " * 8)]
NOMI = [U("un nome per il bar"), A("Ecco: Caffè Aurora, Bar Centrale, La Tazzina.")]

SI = {s.CAPITO: ["non ho capito", "Non ho capito niente", "nn ho capito", "non ho capito che devo fare", "non ci sto capendo niente", "ma non ho capito cosa hai detto", "spiegamelo più semplice", "spiega meglio", "me lo spieghi in parole semplici?",
                 "cioè?", "in che senso?", "che vuol dire?", "non capisco", "spiegamelo come a un bambino"],
      s.QUINDI: ["quindi?", "e quindi?", "Quindi cosa faccio?", "insomma?", "in conclusione?"],
      s.FALLO: ["fallo tu", "Fai tutto tu", "ok fai tu", "pensaci tu", "scrivilo tu", "no, fallo tu per favore", "non puoi farlo tu?", "fai tu direttamente"],
      s.CHE_FAI: ["che stai facendo?", "a che punto sei?", "hai finito?", "stai lavorando?"]}
for tipo, frasi in SI.items():
    for f in frasi:
        ok(f"{tipo}: {f}", s.quale(f, LUNGA) == tipo)
for f in ("no fanno schifo, troppo banali, qualcosa di più figo", "non mi piacciono", "dammene altri", "altre idee"):
    ok(f"altre: {f}", s.quale(f, NOMI) == s.ALTRE)

# Hanno gia' un argomento loro: si risponde come sempre.
for f in ("non ho capito la differenza tra IRPEF e IRES", "quindi se lo vendo a marzo pago le tasse?", "fai tu una ricerca sui treni per Lecce di domani", "non ho capito come si calcola il TFR", "che vuol dire TER?", "spiegami meglio il mutuo a tasso variabile",
          "fallo tradurre", "come va il mercato?", "hai fatto la spesa di Marta?", "grazie", "sì", "Milano", "non mi piace il pesce, cosa cucino?", "qualcosa di più economico a Rimini?", "cosa significa spread?"):
    ok(f"resta com'era: {f}", s.quale(f, LUNGA) == "")
for f in ("dimmi cosa manca", "cosa manca?", "ok cosa manca ancora?", "che cosa resta da fare?", "cosa devo ancora fare?"):
    ok(f"manca: {f}", s.quale(f, LUNGA) == s.MANCA)
ok("cosa manca a un'altra cosa no", s.quale("cosa manca all'Inter per vincere?", LUNGA) == "" and s.quale("quanto manca a Natale?", LUNGA) == "")
ok("cosa manca, troppo lunga", bool(s.manca({"seguito": s.MANCA}, "parola " * 300)) and s.manca({"seguito": s.MANCA}, "parola " * 150) == "")
for f in ("puoi sistemare tutte le cose che fanno schifo?", "sei sicuro sia solo questo, magari rivedi le cose vecchie", "cancella pure le due cartelle vecchie", "si sistemale e poi dimmi altre idee da implementare", "come va?", "cosa fai?", "vecchio"):
    ok(f"non parla delle proposte: {f}", s.quale(f, NOMI) == "")
ok("una sigla mai detta da lui torna indietro", "CNAME" in s.manca({"seguito": s.CAPITO, "seguito_parole": 120}, "Scrivi l'indirizzo nel campo CNAME."))
ok("una sigla sua no", s.manca({"seguito": s.CAPITO, "seguito_parole": 120, "detti_prima": [("user", "fondo o etf?")]}, "Scegli l'ETF.") == "")
ok("senza una risposta di prima non vale", s.quale("non ho capito", []) == "" and s.quale("fallo tu", [U("ciao")]) == "")
ok("«quindi?» dopo «Fatto.» no", s.quale("quindi?", [U("x"), A("Fatto.")]) == "")
ok("«non mi piacciono» senza proposte no", s.quale("non mi piacciono", LUNGA) == "")

ok("la seconda volta ancora più corta", s.quante_parole(LUNGA) == 120 and s.quante_parole([*LUNGA, U("non ho capito"), A("Allora…")]) == 70)
ok("il numero arriva nella forma", "120 parole" in s.forma(s.CAPITO, LUNGA) and "{" not in s.forma(s.CAPITO, LUNGA) and s.forma("", LUNGA) == "")

TAB = "Facile:\n| a | b |\n|---|---|\n| 1 | 2 |"
ok("lunga: si richiede", bool(s.manca({"seguito": s.CAPITO, "seguito_parole": 120}, "parola " * 200)))
ok("con la tabella: si richiede", bool(s.manca({"seguito": s.CAPITO, "seguito_parole": 120}, TAB)))
ok("corta: va bene", s.manca({"seguito": s.CAPITO, "seguito_parole": 120}, "Metti i soldi nel conto deposito: se ti servono li riprendi.") == "")
st = {"seguito": s.CAPITO, "seguito_parole": 120}
ok("una volta sola", bool(s.manca(st, TAB)) and s.manca(st, TAB) == "")
ok("i pulsanti in fondo non contano", s.manca({"seguito": s.QUINDI}, "**Conto deposito.**\n```suggerimenti\n" + "- una proposta lunga assai\n" * 30 + "```") == "")
ok("chiede i dati invece di farlo", bool(s.manca({"seguito": s.FALLO}, "Manca marca, modello, anno, taglia, prezzo e città.")))
ok("fatto con le parentesi: va bene", s.manca({"seguito": s.FALLO}, "```testo\nVendo bici [marca], [prezzo] €\n```\nCambia marca e prezzo.") == "")
ok("fatto con uno strumento: va bene", s.manca({"seguito": s.FALLO, "media": ["x"]}, "Fatto, dimmi se cambiare qualcosa.") == "")
ok("due domande invece dei nomi", bool(s.manca({"seguito": s.ALTRE}, "Mi servono due indizi:\n1. Vibe: retrò?\n2. Cosa gira forte?\nDimmi.")))
ok("i nomi nuovi: va bene", s.manca({"seguito": s.ALTRE}, "- Fuorigiri\n- Zona Rossa\n- Sottobanco\n- Kaos\nPrenderei Kaos.") == "")
ok("gli altri messaggi non si toccano", s.manca({}, TAB) == "" and s.manca({"seguito": ""}, "parola " * 500) == "")

ok("avviso in inglese", bool(s.avviso_in_inglese("mi dice: Sorry, we couldn't verify your identity. Please contact support. che devo fare?")))
for f in ("scrivimi una mail in inglese: please contact support to verify your account", "come si dice «we have not been able to verify the account» in italiano, traduci", "ho comprato un iPhone e non si accende, che devo fare?", "What does this error mean? We could not verify your account."):
    ok(f"non è un avviso da tradurre: {f[:40]}", s.avviso_in_inglese(f) == "")
AV = "mi dice: Sorry, we couldn't verify your identity. Please contact support. che devo fare?"
ok("avviso senza dire dove: si traduce e si chiede", s.quale(AV, []) == s.AVVISO and "su quale sito" in s.forma(s.AVVISO, []))
ok("avviso col nome del sito: si cerca", s.quale("su Netflix " + AV, []) == "" and bool(s.avviso_in_inglese("su Netflix " + AV)))
ok("mail in inglese e che cosa dice", bool(s.anche_in_italiano("scrivimi la mail in inglese all'assistenza di un sito: mi hanno rifiutato il documento. poi dimmi cosa c'è scritto in italiano")))
ok("solo la mail", s.anche_in_italiano("scrivimi una mail in inglese all'assistenza") == "")
ok("pubblicali tu sui social", bool(s.sui_social("ho 10 video già pronti sul PC, pubblicali tu su instagram, tiktok e youtube")))
ok("con Metricool collegato no", s.sui_social("pubblicali tu su instagram", ["gmail", "metricool"]) == "")
for f in ("scrivimi un post per instagram", "come si pubblica un reel su instagram?", "quando conviene pubblicare su tiktok?"):
    ok(f"non lo chiede a Jack: {f}", s.sui_social(f) == "")

# Il voto, «troppo difficile», «che non ho capito» in fondo, le app per chi ha Gratis, chi non ha idee (31/12/2026, seconda parte).
PIANO = [{"role": "assistant", "content": "Fai cosi': esporta le vendite, calcola il margine per ogni cliente, dividi i clienti in gruppi e prepara una campagna per tutti."}]
for f, t in (("è troppo difficile così però", s.DIFFICILE), ("troppo complicato", s.DIFFICILE), ("da 1 a 10 quanto sei sicuro che funziona?", s.VOTO), ("dimmi le statistiche in modo migliore che non ho capito", s.CAPITO),
             ("scegli un numero da 1 a 10?", ""), ("il compito era troppo difficile per mio figlio", ""), ("da 1 a 10 quante pagine leggo", "")):
    ok(f"«{f}» = {t or 'niente'}", s.quale(f, PIANO) == t)
ok("il voto che manca torna indietro", "numero" in s.manca({"seguito": s.VOTO}, "Impossibile dare un numero serio con cosi' pochi dati: dipende da tante cose."))
ok("il voto che c'e' va bene", s.manca({"seguito": s.VOTO}, "**4 su 10.** Tre mesi sono pochi: puo' essere stata fortuna. Provalo un anno con soldi finti.") == "")
ok("Gratis: Trello non si collega", "Plus" in s.app_senza_piano("collega il mio trello e dimmi cosa ho da fare oggi", False) and not s.app_senza_piano("collega il mio trello", True) and not s.app_senza_piano("collega la stampante al pc", False))
ok("chi non ha idee ne riceve poche", bool(s.senza_idee("non ho più idee, vorrei aiutare il negozio di mio zio ma non ho soldi e non so come fare")) and not s.senza_idee("non so come fare la carbonara senza panna, aiutami"))

for f, nota in (("fammi un pdf con il regolamento del condominio: silenzio dalle 14 alle 16, niente bici nell'androne", s.DOCUMENTO), ("mi fai un programma che rinomina le foto? ho windows e non so programmare", s.SENZA_CODICE),
                ("voglio un bot telegram che ogni mattina alle 8 mi manda il meteo e le cose da fare", s.LO_FA_GIA), ("scrivi all'amministratore per cambiare il regolamento del condominio", ""), ("cosa dice il regolamento del condominio sui cani?", ""),
                ("fammi un programma in python che somma due numeri", ""), ("che tempo fa ogni mattina a Pisa?", "")):
    ok(f"accanto: {f[:50]}", s.accanto(f) == nota)

TESTO = [{"role": "assistant", "content": "Il nostro negozio di fiori offre una vasta gamma di soluzioni floreali per ogni occasione."}]
for f, prima, t in (("non lo so, 30 euro, scegli tu", PIANO, s.SCEGLI), ("scegli tu", PIANO, s.SCEGLI), ("ok ma io che faccio?", [{"role": "assistant", "content": "Fatto, il promemoria è salvato."}], ""), ("ma che schifo, sembra scritta da un robot", TESTO, s.RIFAI), ("che schifo il mio capo oggi mi ha urlato contro davanti a tutti i clienti del negozio, non ne posso proprio più", TESTO, ""),
                    ("ok ma io che faccio?", [{"role": "assistant", "content": "parola " * 40}], s.QUINDI)):
    ok(f"«{f[:44]}» = {t or 'niente'}", s.quale(f, prima) == t)
from app import opere
ok("un gestionale lo fa lui", opere.riconosci("ho una pizzeria, voglio un gestionale semplice per gli ordini del telefono, me lo fai?") == opere.riconosci("mi fai un programma per gestire i turni del bar?") == "app")
ok("non i gestionali degli altri", not any(opere.riconosci(f) for f in ("che gestionale mi consigli per un negozio?", "il gestionale non si apre, me lo sistemi?", "mi fai un excel per gestire gli incassi?", "nel gestionale c'è un ordine sbagliato, fammi un riassunto")))
ok("un volantino da stampare e' un file", "crea_file" in s.accanto("fammi un volantino da stampare per l'apertura della pizzeria di sabato"))

from app import formato, posta_pronta
TAB = "| Giorno | Cena |\n|---|---|\n| Lunedì | Risotto |"
ok("una tabella esce dal blocco da copiare", formato.tabelle_fuori(f"Ecco.\n\n```testo\n{TAB}\n```\n\nBuona cena.") == f"Ecco.\n\n{TAB}\n\nBuona cena.")
ok("mail, testi e codice restano nel blocco", all(formato.tabelle_fuori(t) == t for t in (f"```testo\nOggetto: Menu\n\n{TAB}\n```", "```testo\nCiao | a dopo\n```", f"```python\nx = 1  # {TAB}\n```")))
MAIL = "```testo\nA: [indirizzo]\nOggetto: Ferie\n\n%s\n\nCordiali saluti\n```"
ok("una mail comincia col saluto", posta_pronta.in_ordine(MAIL % "le scrivo per due giorni di ferie.") == MAIL % "Buongiorno,\n\nle scrivo per due giorni di ferie.")
ok("a un amico «Ciao»", "Ciao,\n\nti scrivo" in posta_pronta.in_ordine(MAIL % "ti scrivo per le ferie."))
ok("chi il saluto ce l'ha resta com'e'", all(posta_pronta.in_ordine(MAIL % c) == MAIL % c for c in ("Gentile Verdolini,\n\nle scrivo per le ferie.", "Buongiorno,\nle scrivo.", "Le scrivo per le ferie.")))

ok("non si cerca quello che non cambia", all(s.non_serve_cercare(f) for f in ("come chiedo un aumento al capo?", "che differenza c'è tra api e webhook?", "come dico a mia madre che mi trasferisco?")))
ok("si cerca quello che cambia", not any(s.non_serve_cercare(f) for f in ("che differenza c'è tra spid e cie?", "che differenza c'è tra iphone 16 e 17?", "come chiedo il bonus psicologo?", "che differenza c'è tra Netflix e Disney?", "quanto costa il passaporto?", "come chiedo il rimborso del treno?")))
from app import campi
lunga = {"normale": True, "campo": campi.PROCEDURA, "chiesto": "come pulisco il forno?", "prefs": {}}
ok("una risposta lunghissima a una domanda corta torna indietro, una volta sola", "130 parole" in s.manca(d := dict(lunga), "parola " * 300) and s.manca(d, "parola " * 300) == "")
ok("non se va bene, se vuole i dettagli o se e' un testo", not any(s.manca({**lunga, **p}, r) for p, r in (({}, "parola " * 180), ({"chiesto": "spiegami nel dettaglio come pulisco il forno"}, "parola " * 300), ({"campo": campi.TESTO}, "parola " * 300), ({"delicata": True}, "parola " * 300),
    ({"prefs": {"stile_risposte": "dettagliato"}}, "parola " * 300), ({}, "```testo\n" + "parola " * 300 + "```"))))
ok("la nota breve solo senza modulo", s.breve("si possono collegare whatsapp e excel?", campi.CHIACCHIERA, 0) and not s.breve("si possono collegare whatsapp e excel?", campi.DOMANDA, 2) and not s.breve("ciao, come va oggi", campi.CHIACCHIERA, 0))
ok("il curriculum senza esperienza e' un consiglio", campi.campo("cosa scrivo nel curriculum se non ho esperienza?", [])[0] == campi.DOMANDA and campi.campo("scrivimi il curriculum da cameriere", [])[0] == campi.TESTO)

# Dentro la chat vera: la forma arriva all'AI, e la risposta troppo lunga torna indietro.
viste = []


async def finta(messages, model, tools=None):
    viste.append(ai_router._con_la_forma(messages))
    testo = "parola " * 300 if len(viste) == 1 else "Metti i soldi nel conto deposito: li riprendi quando vuoi."
    return {"choices": [{"message": {"role": "assistant", "content": testo}}]}

ai_router._chiama_con_riserve = finta
r = asyncio.run(ai_router.chat_completion(LUNGA, "non ho capito", username="prova_seguito"))
testi = [str(m.get("content")) for m in viste[0]] if viste else []
ok("la forma arriva all'AI", any("Non ha capito la tua risposta" in t for t in testi))
ok("quella lunga non passa", len(viste) >= 2 and "conto deposito" in r["reply"] and len(r["reply"].split()) < 40)

# In Jack Code, sul suo computer: la stessa cosa, ma i passi li fa Jack.
viste.clear()
LUOGO = {"pc": "pc-finto", "pc_nome": "PC", "cartella": "C:/prova"}
r = asyncio.run(ai_router.chat_completion(LUNGA, "non ho capito", username="prova_seguito", luogo_pc=LUOGO))
ok("in Jack Code la nota arriva", any("la fai tu" in str(m.get("content")) and "Non ha capito" in str(m.get("content")) for v in viste for m in v))
ok("in Jack Code quella lunga non passa", len(viste) >= 2 and len(r["reply"].split()) < 40)
viste.clear()
asyncio.run(ai_router.chat_completion(LUNGA, "fallo tu", username="prova_seguito", luogo_pc=LUOGO))
ok("in Jack Code «fallo tu» resta com'era", not any("Vuole che lo faccia tu, adesso: il lavoro finito" in str(m.get("content")) for v in viste for m in v))
print("FAIL" if male else "TUTTO BENE", male)
sys.exit(bool(male))
