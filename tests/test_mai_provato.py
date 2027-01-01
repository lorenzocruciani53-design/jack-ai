"""Un programma cambiato e mai lanciato, e un campo che nei dati non esiste (1/1/2027)."""
from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from app import mai_provato as M

for t, come in (("si usa così: python mance.py 240 Anna=20 Luca=12 Sara=8, cioè prima i soldi", "python mance.py 240 Anna=20 Luca=12 Sara=8"), ("si lancia con python classifica.py. Però sbaglia", "python classifica.py"), ("python conta.py e poi guarda", "python conta.py"), ("lo avvio con node conta.js", "node conta.js"),
                ("python a.py oppure python b.py", ""), ("il programma classifica.py", "")):
    ver(M._come(t, {})[0] == come, f"il comando: {t[:50]}", M._come(t, {}))

LEGGI = "def leggi(percorso):\n    partite = []\n    for riga in open(percorso, encoding='utf-8'):\n        casa, fuori, gc, gf = riga.strip().split(';')\n        partite.append({'casa': casa, 'fuori': fuori, 'gol_casa': int(gc), 'gol_fuori': int(gf)})\n    return partite\n"
VECCHIO = "from leggi import leggi\n\npunti = {}\nfor p in leggi('partite.csv'):\n    if p['gol_casa'] > p['gol_fuori']:\n        punti[p['casa']] = punti.get(p['casa'], 0) + 2\nfor s, n in punti.items():\n    print(s, n)\n"
GIUSTO = VECCHIO.replace("+ 2", "+ 3").replace("for s, n in punti.items()", "for s, n in sorted(punti.items(), key=lambda x: -x[1])")
MALE = GIUSTO.replace("    if p['gol_casa'] >", "    if not p.get('gol_giocati'):\n        continue\n    if p['gol_casa'] >")
CHIEDE = "Il programma classifica.py sbaglia i punti: la vittoria ne vale 3. Correggilo e metti in ordine la classifica. Si lancia con python classifica.py"
TEMP = DOC / "torneo"


def cartella(nome, **file):
    d = TEMP / nome
    d.mkdir(parents=True)
    for n, t in {"leggi": LEGGI, "classifica": VECCHIO, **file}.items():
        (d / f"{n}.py").write_text(t, encoding="utf-8")
    (d / "partite.csv").write_text("Tigli;Pini;2;0\nPini;Faggi;1;0\nTigli;Faggi;3;1\n", encoding="utf-8")
    return str(d)


def scritte(volte):
    return [str(m.get("content")) for v in volte for m in v if "Controllo automatico di Jack" in str(m.get("content"))]


APRI = [("leggi_file", {"percorso": "classifica.py"}), ("leggi_file", {"percorso": "leggi.py"})]
SCRIVI = lambda t: [("scrivi_file", {"percorso": "classifica.py", "contenuto": t})]  # noqa: E731
LANCIA = [("esegui_comando", {"comando": "python classifica.py"})]
DETTO = "Ho corretto classifica.py: la vittoria vale 3 punti. La classifica adesso è: Tigli 6, Pini 3."

pulita()
r, volte = jack(CHIEDE, APRI, SCRIVI(GIUSTO), DETTO, LANCIA, DETTO, cartella=cartella("mai"))
ver(any("dopo non l'hai lanciato" in d and "«python classifica.py»" in d for d in scritte(volte)), "cambiato e mai lanciato: glielo si fa lanciare", [d[:200] for d in scritte(volte)])
ver("Tigli 6" in r["reply"] and "6, Pini 3" in r["reply"], "e la risposta resta la sua", r["reply"][:300])
r, volte = jack(CHIEDE, APRI, SCRIVI(GIUSTO), LANCIA, DETTO, cartella=cartella("lanciato"))
ver(not any("non l'hai lanciato" in d for d in scritte(volte)), "l'ha lanciato: niente da dire", [d[:200] for d in scritte(volte)])
r, volte = jack(CHIEDE, APRI, SCRIVI(MALE), LANCIA, DETTO, SCRIVI(GIUSTO), LANCIA, DETTO, cartella=cartella("campo"))
ver(any("«gol_giocati»" in d and "«gol_casa»" in d for d in scritte(volte)), "un campo che nei dati non c'è", [d[:200] for d in scritte(volte)])
r, volte = jack(CHIEDE + ". Non lanciarlo, lo provo io.", APRI, SCRIVI(GIUSTO), DETTO, cartella=cartella("no"))
ver(not any("non l'hai lanciato" in d for d in scritte(volte)), "se non lo vuole lanciato non si lancia")
POSTA = GIUSTO + "\nimport smtplib\nsmtplib.SMTP('posta.example').sendmail('a', 'b', str(punti))\n"
r, volte = jack(CHIEDE, APRI, SCRIVI(POSTA), DETTO, cartella=cartella("posta"))
ver(not any("non l'hai lanciato" in d for d in scritte(volte)), "se manda posta non si lancia per prova")
r, volte = jack("Il programma classifica.py sbaglia i punti: la vittoria ne vale 3. Correggilo.", APRI, SCRIVI(GIUSTO), DETTO, cartella=cartella("comando"))
ver(not any("non l'hai lanciato" in d for d in scritte(volte)), "nessuno ha detto come si lancia: niente")
r, volte = jack(CHIEDE, APRI, "Il punto da cambiare è la riga con + 2: con + 3 la vittoria vale tre punti. Vuoi che lo cambi io?", DETTO, DETTO, cartella=cartella("domanda"))
ver(not any("non l'hai lanciato" in d for d in scritte(volte)), "non ha cambiato niente: non c'è niente da lanciare")

# ricontrollato l'1/1/2027: lanciare per prova non deve cambiare niente di vero
for t, come in (("python classifica.py mi dà errore alla riga 3", "python classifica.py"), ("python classifica.py funziona ma sbaglia", "python classifica.py"), ("con node server.js parte il sito", "node server.js"), ("lo uso con python conta.py dati.csv --anno 2026", "python conta.py dati.csv --anno 2026")):
    ver(M._come(t, {})[0] == come, f"solo il comando: {t}", M._come(t, {}))


def dice(testo, chiede=CHIEDE, letto=True, risposta=DETTO):
    import json
    passi = ([("leggi_file", {"percorso": "classifica.py"}, "classifica.py (9 righe; i numeri a sinistra NON fanno parte del file):\n    1| x")] if letto else []) + [("scrivi_file", {"percorso": "classifica.py" if letto else "utili.py", "contenuto": testo}, "Creato")]
    mm = [m for i, (s, a, e) in enumerate(passi) for m in ({"role": "assistant", "tool_calls": [{"id": str(i), "function": {"name": s, "arguments": json.dumps(a)}}]}, {"role": "tool", "tool_call_id": str(i), "content": e})]
    return M.manca({"messages": mm, "nomi_attivi": ["esegui_comando"], "chiesto": chiede, "richiesta_intera": chiede}, risposta)


REGISTRO = "import csv\ndef leggi(nome):\n    with open(CARTELLA / nome, newline='') as f:\n        return list(csv.DictReader(f))\ndef scrivi(nome, righe):\n    with open(CARTELLA / nome, 'w', newline='') as f:\n        csv.writer(f).writerows(righe)\n"
ver("non l'hai lanciato" in dice("print(1)"), "di solito glielo fa lanciare")
for nome, t in (("riscrive i dati che legge", REGISTRO), ("aggiunge a un registro", "open('registro.txt', 'a').write('x')"), ("non finisce", "import time\nwhile True:\n    time.sleep(5)"), ("sposta file", "import os\nos.rename('a', 'b')"), ("manda dati", "import requests\nrequests.Session()\ns.post('x')"), ("cambia un archivio", "cur.execute('DELETE FROM clienti')"), ("lancia altri programmi", "import subprocess\nsubprocess.run(['x'])")):
    ver(dice(t) == "", f"non si lancia per prova: {nome}", dice(t)[:200])
ver(dice("print(1)", letto=False) == "", "quello che si lancia non l'ha mai guardato: niente")
ver("«ingresso»" in dice("nome = input('Nome? ')\nprint(nome)"), "se chiede di scrivere, le risposte si passano")
for chiede in ("non serve che lo provi", "lo faccio girare io", "ci penso io a lanciarlo"):
    ver(dice("print(1)", CHIEDE + ". " + chiede) == "", f"non lo vuole lanciato: {chiede}")
ver(dice("print(1)", CHIEDE + ". Non riesco a lanciarlo bene da solo") != "", "«non riesco a lanciarlo» non è un divieto")
CAMPI = "import csv\nfor r in csv.DictReader(open('clienti.csv')):\n    print(r['nome'], r['citta'], r['pagato'])\n"
passi = lambda *x: [(s, a, e) for s, a, e in x]  # noqa: E731
ver(M.chiave(passi(("leggi_file", {"percorso": "LEGGIMI.txt"}, "LEGGIMI.txt (1 righe; i numeri a sinistra NON fanno parte del file):\n    1| nome e citta"), ("scrivi_file", {"percorso": "a.py", "contenuto": CAMPI}, "Creato"))) is None, "le colonne stanno in un file che non ha letto: non si sa")
ver(M.chiave(passi(("scrivi_file", {"percorso": "a.py", "contenuto": "for p in [{'casa': 1, 'fuori': 2}]:\n    print(p['casa'], p['fuori'], p.get('nota', ''))\n"}, "Creato"))) is None, "get con quello che vale se manca: lo sa già")
LETTO = "a.csv (2 righe; i numeri a sinistra NON fanno parte del file):\n    1| casa;fuori\n    2| Tigli;Pini"
RIPETUTO = "a.csv ce l'hai gia' qui sopra, letto un attimo fa ed e' ancora cosi': vai avanti."
due = passi(("leggi_file", {"percorso": "a.csv"}, LETTO), ("leggi_file", {"percorso": "a.csv"}, RIPETUTO))
ver(M._testi(due) == {"a.csv": "casa;fuori\nTigli;Pini"}, "riletto senza ricevere il testo: vale quello di prima", M._testi(due))
META = passi(("leggi_file", {"percorso": "a.csv"}, LETTO.replace("(2 righe; i numeri a sinistra NON fanno parte del file):", "(900 righe; i numeri a sinistra NON fanno parte del file), righe 1-2:")), ("leggi_file", {"percorso": "a.csv"}, RIPETUTO))
ver(M._letti_a_meta(META) == {"a.csv"}, "e quello letto a meta' resta letto a meta'", M._letti_a_meta(META))
fine()
