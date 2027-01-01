"""Il programma aggiustato l'ha lanciato, l'uscita dice che e' ancora sbagliato, e lui risponde che va bene (1/1/2027)."""
import asyncio
import json
import sys
import time

from casa_finta import DOC, RIGA, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from app import prova_riletta as P

PY = sys.executable
CARTE = "# parole di mare\nLa bussola segna il nord; S\nIl faro si accende di giorno; N\nSe il vento gira si cambia vela; chi sta al timone lo dice prima a voce alta; S\nL'ancora si cala in movimento; no\nIl nodo piano unisce due cime; si\nLa zavorra sta in cima all'albero; N\n"
LEGGE = "def leggi(nome):\n    fuori = []\n    for riga in open(nome, encoding='utf-8'):\n        riga = riga.strip()\n        if not riga or riga.startswith('#'):\n            continue\n        pezzi = riga.split(';')\n        fuori.append((pezzi[0].strip(), pezzi[1].strip()))\n    return fuori\n"
LEGGE_BENE = LEGGE.replace("riga.split(';')", "riga.rsplit(';', 1)")
VECCHIO = ("from leggi import leggi\n\nbuone = 0\nrivedi = []\ncarte = leggi('carte.txt')\nfor testo, giusta in carte:\n    print(testo)\n    detta = input('S o N? ')\n    if detta == giusta:\n        buone += 1\n        print('Giusto!')\n    else:\n"
           "        print('Sbagliato. La risposta giusta era: ' + giusta)\n        rivedi.append((testo, giusta, detta))\nprint(f'{buone} su {len(carte)}')\n")
RIPASSO = "if rivedi:\n    print('\\nDa rivedere:')\n    for testo, giusta, detta in rivedi:\n        print(f'{testo}\\n  Risposta giusta: {giusta} (avevi scritto: {detta})')\n"
MEZZO = VECCHIO.replace("input('S o N? ')", "input('S o N? ').strip().upper()[:1]") + RIPASSO
BENE = MEZZO.replace("if detta == giusta", "if detta == giusta.upper()[:1]")
CHIEDE = "Ho fatto un programmino per ripassare le regole di vela. Dà sbagliato anche quando rispondo giusto, e quella del vento la sbaglia sempre. Me lo aggiusti? Alla fine vorrei rivedere quelle sbagliate. Il file carte.txt non lo cambiare."
DETTO = "Ho aggiustato ripasso.py e l'ho lanciato: la prova conferma che le risposte giuste vengono accettate e alla fine ci sono quelle da rivedere."
TESTI = {"ripasso.py": MEZZO, "leggi.py": LEGGE, "carte.txt": CARTE}

# ---------------------------------------------------------------- una riga tagliata al posto sbagliato
no = P.taglia_male(TESTI)
ver(no and no[0] == "leggi.py" and no[3] == 4 and no[6] == "S" and no[5].startswith("chi sta al timone"), "la riga col separatore in piu'", no)
ver(P.taglia_male({**TESTI, "leggi.py": LEGGE_BENE}) is None, "rsplit: va bene")
ver(P.taglia_male(TESTI, {"carte.txt"}) is None, "dati letti a meta': non si sa")
ver(P.taglia_male({**TESTI, "altro.txt": "a; 1; 2", "conta.py": "open('altro.txt')"}) is None, "due file di dati, e non si sa quale passa di li'")
PREZZI = "viti; 120; 3,50\ndadi; 80; 2,10\nviti corte; testa piatta; 60; 4,00\nrondelle; 200; 1,20\n"
LEGGI_PREZZI = "for riga in open('merce.txt'):\n    nome, quanti, prezzo = riga.split(';')[:3]\n    print(nome, prezzo)\n"
A_PEZZI = "for riga in open('merce.txt'):\n    pezzi = riga.split(';')\n    nome, quanti, prezzo = pezzi[0], pezzi[1], pezzi[2]\n    print(nome, prezzo)\n"
SENZA_ULTIMA = "for riga in open('merce.txt'):\n    nome = riga.split(';')[0]\n    print(nome)\n"
for nome, prog, dati, atteso in (
        ("l'ultima colonna non si riconosce piu'", LEGGI_PREZZI, PREZZI.replace("testa piatta; 60; 4,00", "testa piatta; tonda; 4,00"), True),
        ("preso coi numeri di posto", A_PEZZI, PREZZI.replace("testa piatta; 60; 4,00", "testa piatta; tonda; 4,00"), True),
        ("guarda solo la prima colonna", SENZA_ULTIMA, PREZZI.replace("testa piatta; 60; 4,00", "testa piatta; tonda; 4,00"), False),
        ("un numero c'e' in tutti e due i posti", LEGGI_PREZZI, PREZZI, False),
        ("una nota in piu' in fondo", LEGGI_PREZZI, "viti; 120; 3,50\ndadi; 80; 2,10\nbulloni; 60; 4,00; da riordinare\nrondelle; 200; 1,20\n", False),
        ("righe tutte uguali", LEGGI_PREZZI, "viti; 120; 3,50\ndadi; 80; 2,10\nbulloni; 60; 4,00\n", False),
        ("testi liberi in fondo", "for r in open('merce.txt'):\n    print(r.split(';')[1])\n", "a; primo testo\nb; secondo testo\nc; terzo; ancora terzo\nd; quarto testo\ne; quinto\n", False),
        ("controlla quanti pezzi sono", "for r in open('merce.txt'):\n    p = r.split(';')\n    if len(p) > 3:\n        continue\n", PREZZI.replace("60; 4,00", "tonda; 4,00"), False),
        ("unisce i pezzi di mezzo", "for r in open('merce.txt'):\n    p = r.split(';')\n    nome = ';'.join(p[:-2])\n", PREZZI.replace("60; 4,00", "tonda; 4,00"), False),
        ("lo fa il modulo csv", "import csv\nfor r in csv.reader(open('merce.txt'), delimiter=';'):\n    x = r[0].split(';')\n", PREZZI.replace("60; 4,00", "tonda; 4,00"), False),
        ("taglia le parole", "for r in open('merce.txt'):\n    print(r.split(' '))\n", "a b S\nc d N\ne f g S\nh i S\n", False),
        ("non legge quel file", "x = 'a;b'.split(';')\n", PREZZI.replace("60; 4,00", "tonda; 4,00"), False)):
    ver(bool(P.taglia_male({"merce.py": prog, "merce.txt": dati})) == atteso, f"tagliata male: {nome}", P.taglia_male({"merce.py": prog, "merce.txt": dati}))

# ---------------------------------------------------------------- una risposta giusta data per sbagliata
CHIEDI = {"q.py": "r = input('S o N? ')\n"}
for nome, testi, ingresso, uscita, atteso in (
        ("S contro si", CHIEDI, "S", "S o N? Sbagliato. La risposta giusta era: si\n", True),
        ("uguale, maiuscola a parte", CHIEDI, "n", "S o N? Errato! Risposta corretta: N\n", True),
        ("la seconda", CHIEDI, "S\nvero", "S o N? Giusto!\nS o N? Sbagliato, la risposta giusta era: Vero\n", True),
        ("sbagliata davvero", CHIEDI, "S", "S o N? Sbagliato. La risposta giusta era: N\n", False),
        ("sbagliata davvero, per esteso", CHIEDI, "S", "S o N? Sbagliato. La risposta giusta era: no\n", False),
        ("giusta", CHIEDI, "S", "S o N? Giusto! La risposta giusta era: S\n", False),
        ("«S» non e' «Saturno»", CHIEDI, "S", "S o N? Sbagliato. La risposta giusta era: Saturno\n", False),
        ("nel riepilogo", {}, "", "Da rivedere:\nIl nodo\n  Risposta giusta: si (avevi scritto: S)\n", True),
        ("nel riepilogo, al contrario", {}, "", "Domande sbagliate\n- hai risposto: v, risposta giusta: V\n", True),
        ("riepilogo di tutte, non delle sbagliate", {}, "", "Le tue risposte:\nIl nodo\n  Risposta giusta: si (avevi scritto: S)\n", False),
        ("nel riepilogo, sbagliata davvero", {}, "", "Da rivedere:\n  Risposta giusta: si (avevi scritto: N)\n", False),
        ("chiede senza testo: non si sa quale sia", {"q.py": "print('S o N?')\nr = input()\n"}, "S\nN", "S o N?\nSbagliato. La risposta giusta era: N\nS o N?\nSbagliato. La risposta giusta era: S\n", False)):
    ver(bool(P.data_per_sbagliata(testi, ingresso, uscita)) == atteso, f"data per sbagliata: {nome}", P.data_per_sbagliata(testi, ingresso, uscita))
t, coppie = P.trascritta({"q.py": "for k in range(2):\n    r = input(f'Domanda {k + 1}: ')\n"}, "uno\ndue", "Domanda 1: bene\nDomanda 2: male\n")
ver(t == "Domanda 1:  [scritto: uno] bene\nDomanda 2:  [scritto: due] male\n" or "[scritto: uno]" in t and "[scritto: due]" in t and [c[0] for c in coppie] == ["uno", "due"], "che cosa e' stato scritto a ogni domanda", t)

# ---------------------------------------------------------------- un difetto raccontato e lasciato li'
for frase, atteso in (
        ("La riga del nodo piano forse il programma la salta. Non l'ho corretta perché leggi.py non l'ho toccato.", True),
        ("Una domanda non entra nel quiz: non l’ho sistemata, per ora resta fuori.", True),
        ("- La riga 7 viene ignorata, e non l'ho ancora risolto.", True),
        ("Ho corretto ripasso.py. Non ho toccato carte.txt, come hai chiesto.", False),
        ("Prima una riga la saltava: adesso le legge tutte e sei.", False),
        ("Le righe vuote le salta, come prima.", False),
        ("Ho visto che la riga 7 viene ignorata e non l'ho corretta: vuoi che la sistemi?", False),
        ("Non ho corretto gli errori di battitura nei testi delle domande.", False),
        ("Il programma funziona. Non l'ho corretto oltre quello che serviva.", False),
        ("```\n# la riga la salta\n# non l'ho corretta\n```\nTutto a posto.", False)):
    ver(bool(P.raccontato_e_lasciato(frase, CHIEDE)) == atteso, f"lasciato lì: {frase[:60]}", P.raccontato_e_lasciato(frase, CHIEDE))
ver(P.raccontato_e_lasciato("La riga 7 di leggi.py la salta e non l'ho corretta.", CHIEDE + " E non toccare leggi.py.") == "", "quel file non lo vuole toccato: dirlo e' giusto")
ver(P.raccontato_e_lasciato("La riga 7 la salta e non l'ho corretta.", "Aggiungi il totale in fondo") == "", "non ha chiesto di aggiustare: dirlo basta")


# ---------------------------------------------------------------- un giro intero, col programma lanciato davvero
def cartella(nome, **file):
    d = DOC / "vela" / nome
    d.mkdir(parents=True)
    for n, x in {"ripasso.py": VECCHIO, "leggi.py": LEGGE, "carte.txt": CARTE, **{k + ".py": v for k, v in file.items()}}.items():
        (d / n).write_text(x, encoding="utf-8")
    return str(d)


def scritte(volte):
    return list(dict.fromkeys(str(m.get("content")) for v in volte for m in v if "Controllo automatico di Jack" in str(m.get("content"))))


APRI = [("leggi_file", {"percorso": n}) for n in ("ripasso.py", "leggi.py", "carte.txt")]
SCRIVI = lambda n, x: ("scrivi_file", {"percorso": n, "contenuto": x})  # noqa: E731
LANCIA = [("esegui_comando", {"comando": f'"{PY}" ripasso.py', "ingresso": "S\nN\nS\nN\nS\nS\n"})]
pulita()
r, volte = jack(CHIEDE, APRI, [SCRIVI("ripasso.py", MEZZO)], LANCIA, DETTO, [SCRIVI("ripasso.py", BENE), SCRIVI("leggi.py", LEGGE_BENE)], LANCIA, DETTO, cartella=(dove := cartella("male")))
s = scritte(volte)
ver(any("la riga 4 ha un «;» in piu'" in x and "rsplit" in x and "era stato scritto «N», quella giusta e' «no»" in x and "I dati dell'utente non cambiarli" in x for x in s), "tutte e due le cose, in una volta", s)
ver(len([x for x in s if "la riga 4" in x or "data per sbagliata" in x]) == 1, "e una volta sola", s)
ver("rsplit" in open(dove + "/leggi.py", encoding="utf-8").read() and open(dove + "/carte.txt", encoding="utf-8").read() == CARTE, "il programma e' corretto, i dati sono i suoi")
ver("la prova conferma" in r["reply"] and "Controllo automatico" not in r["reply"], "la risposta resta la sua", r["reply"][:300])
r, volte = jack(CHIEDE, APRI, [SCRIVI("ripasso.py", BENE), SCRIVI("leggi.py", LEGGE_BENE)], LANCIA, DETTO, cartella=cartella("bene"))
ver(scritte(volte) == [], "aggiustato davvero: niente da dire", [x[:300] for x in scritte(volte)])
r, volte = jack(CHIEDE, APRI, [SCRIVI("ripasso.py", MEZZO)], LANCIA, DETTO, [SCRIVI("ripasso.py", BENE), SCRIVI("leggi.py", LEGGE_BENE)], DETTO, LANCIA, DETTO, cartella=cartella("senza"))
ver(any("Dopo la correzione non l'hai rilanciato" in x for x in scritte(volte)), "corretto e non rilanciato: lo si fa rilanciare", [x[:200] for x in scritte(volte)])
r, volte = jack(CHIEDE + " E leggi.py non toccarlo, lo usa anche un altro programma.", APRI, [SCRIVI("ripasso.py", BENE)], LANCIA, DETTO, DETTO, cartella=cartella("vietato"))
ver(any("la riga 4" in x and "se no dillo all'utente" in x and "rsplit" not in x for x in scritte(volte)), "quel programma non lo vuole toccato: glielo si dice, non si cambia", [x[:600] for x in scritte(volte)])
r, volte = jack(CHIEDE, APRI, "Il punto è in leggi.py: taglia a ogni «;». Vuoi che lo cambi?", cartella=cartella("chiede"))
ver(not any("la riga 4" in x for x in scritte(volte)), "non ha cambiato niente: niente da dire")
r, volte = jack(CHIEDE, APRI, [SCRIVI("ripasso.py", MEZZO)], LANCIA, DETTO, DETTO, DETTO, DETTO, cartella=cartella("testardo"))
ver(len([x for x in scritte(volte) if "la riga 4" in x]) == 1 and r["reply"].strip(), "chi non corregge non resta fermo per sempre", len(volte))

# ---------------------------------------------------------------- l'altra AI
def stato(*passi, risposta=DETTO, chiede=CHIEDE):  # noqa: E302
    mm = [m for i, (s, a, e) in enumerate(passi) for m in ({"role": "assistant", "tool_calls": [{"id": str(i), "function": {"name": s, "arguments": json.dumps(a)}}]}, {"role": "tool", "tool_call_id": str(i), "content": e})]
    return {"messages": mm, "nomi_attivi": ["esegui_comando"], "chiesto": chiede, "richiesta_intera": chiede}


USCITA = "La bussola segna il nord\nS o N? Giusto!\n5 su 6\nTotale: 12,00 €\n"
LEGGI_CARTE = ("leggi_file", {"percorso": "carte.txt"}, "carte.txt (7 righe; i numeri a sinistra NON fanno parte del file):\n" + "\n".join(f"{k:5}| {x}" for k, x in enumerate(CARTE.splitlines(), 1)))
FATTO = (LEGGI_CARTE, ("scrivi_file", {"percorso": "ripasso.py", "contenuto": BENE}, "Creato"), ("esegui_comando", {"comando": "python ripasso.py", "ingresso": "S"}, "Codice di uscita 0 (0.1 s).\n" + USCITA))
ver(P.serve(stato(*FATTO), DETTO), "cambiato e poi lanciato: si chiede")
ver(not P.serve(stato(*FATTO[:2]), DETTO), "mai lanciato: no")
ver(not P.serve(stato(FATTO[0], FATTO[2], FATTO[1]), DETTO), "lanciato prima dell'ultima modifica: no")
ver(not P.serve(stato(*FATTO), "L'ho cambiato. Vuoi che lo provi con altri dati?"), "sta facendo una domanda: no")
ver(not P.serve(stato(*FATTO[:2], ("esegui_comando", {"comando": "python ripasso.py"}, "Codice di uscita 1 (0.1 s).\nTraceback")), DETTO), "finito con un errore: quello lo guarda già un altro controllo")
ver(not P.serve({**stato(*FATTO), "nomi_attivi": []}, DETTO), "fuori da Jack Code: no")
d = P.domanda(stato(*FATTO))[1]["content"]
ver(all(x in d for x in ("quella del vento la sbaglia sempre", "--- ripasso.py", "--- carte.txt", "L'ancora si cala in movimento; no", "[scritto: S]", "5 su 6")) and len(d) < 20_000, "nella domanda c'e' tutto", d[:1500])
ver(len(P.domanda(stato(("scrivi_file", {"percorso": "a.py", "contenuto": "x = 1\n" * 60_000}, "Creato"), ("esegui_comando", {"comando": "python a.py"}, "Codice di uscita 0 (0.1 s).\n" + "riga\n" * 50_000)))[1]["content"]) < 30_000, "coi file enormi resta corta")
BUONA = {"chiede": "Dà sbagliato anche quando rispondo giusto", "uscita": "5 su 6", "perche": "le risposte scritte erano tutte giuste, doveva uscire 6 su 6"}
for nome, x, quante in (("vera", BUONA, 1), ("la riga non c'e' nell'uscita", {**BUONA, "uscita": "4 su 6"}, 0), ("mezzo numero", {**BUONA, "uscita": "Totale: 2,00 €"}, 0), ("una cosa che non ha chiesto", {**BUONA, "chiede": "aggiungere i colori alla finestra"}, 0),
                        ("senza il perche'", {**BUONA, "perche": ""}, 0), ("non e' un oggetto", "5 su 6", 0), ("la riga con dentro quello che era stato scritto", {**BUONA, "uscita": "S o N? [scritto: S] Giusto!"}, 1)):
    ver(len(P.smentite(json.dumps({"smentite": [x]}, ensure_ascii=False), CHIEDE, USCITA)) == quante, f"citazione: {nome}")
for rotta in ("", "non lo so", "{", '{"smentite": "no"}', "[1, 2]", '{"smentite": [null, 3]}', None):
    ver(P.smentite(rotta, CHIEDE, USCITA) == [], f"risposta che non si legge: {rotta!r}")


def guarda(st, detto):
    async def chiedi(m):
        if isinstance(detto, Exception):
            raise detto
        return detto
    return asyncio.run(P.guarda(st, DETTO, chiedi))


st, TROVATA = stato(*FATTO), json.dumps({"smentite": [BUONA]}, ensure_ascii=False)
nota = guarda(st, TROVATA)
ver(nota.startswith("(Controllo automatico di Jack") and "«5 su 6»" in nota and "Se non è vero" in nota, "la nota cita la riga, e dice come andare avanti", nota)
ver(guarda(st, TROVATA) == "", "la stessa prova non si riguarda due volte")
ver(guarda(stato(*FATTO), '{"smentite": []}') == "" and guarda(stato(*FATTO), RuntimeError("giù")) == "" and guarda(stato(*FATTO), "") == "", "se va bene, o non risponde nessuno, si va avanti")

# ---------------------------------------------------------------- testi enormi
for nome, x in (("spazi", " " * 300_000), ("segni", "; " * 150_000), ("sbagliato", "Sbagliato. La risposta giusta era: \n" * 9000), ("parentesi", "input(" * 50_000), ("virgolette", "input('" + "\\a" * 100_000), ("graffe", "input(f'{a}" + "{b}" * 60_000), ("frasi", "la riga la salta. " * 15_000), ("non l'ho", "non l'ho " * 30_000), ("due punti", "risposta giusta: " * 20_000)):
    via = time.perf_counter()
    P.taglia_male({"a.py": x + "open('b.txt').split(';')", "b.txt": x})
    P.data_per_sbagliata({"a.py": x + "\ninput('S o N? ')"}, x, x + "S o N? ")
    P.raccontato_e_lasciato(x, CHIEDE)
    P.smentite(x, x[:12_000], x)
    ver((quanto := time.perf_counter() - via) < 2, f"testo enorme: {nome}", f"{quanto:.1f} s")
RIGA[0] = None
fine()
