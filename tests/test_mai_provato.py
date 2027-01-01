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
fine()
