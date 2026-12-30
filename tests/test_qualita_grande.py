"""L'esame grande (scripts/qualita/grande.py, 23/12/2026): le domande sono scritte bene, le risposte si salvano una alla volta, chi vota
non sa di chi sono, e le domande senza pagine finte cercano sul web vero (qui finto anche lui). Niente AI ne' servizi veri."""
import asyncio
import json
import pathlib
import socket
import sys
import tempfile
from datetime import datetime
from types import SimpleNamespace

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE / "scripts" / "qualita"))
sys.stdout.reconfigure(encoding="utf-8")

import ddgs  # noqa: E402

cercate = []
ddgs.DDGS = lambda *a, **k: SimpleNamespace(text=lambda q, *b, **c: cercate.append(q) or [{"title": f"Vera: {q}", "href": "https://vera.it/", "body": "dal web vero"}])

import banco  # noqa: E402
import grande  # noqa: E402
import mondo  # noqa: E402
from domande import Mondo, Pagina  # noqa: E402

ok = True


def chk(n, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


# ------------------------------------------------------------------ le domande
pronti = [a for a in grande.ARGOMENTI if grande.leggi(a)]
guasti = [g for a in pronti for q in grande.leggi(a) for g in [f"{a}-{q.get('n')}: {x}" for x in grande._guasti_di(a, q)]]
chk(f"le domande dei {len(pronti)} argomenti gia' scritti sono fatte bene", not guasti, guasti[:5])
chk("ogni argomento ne ha 100", all([q["n"] for q in grande.leggi(a)] == list(range(1, 101)) for a in pronti), pronti)
storta = {"n": 1, "testo": "x{g+}", "tipo": "boh", "deve": [], "prima": ["una"], "pagine": [{"url": "http://a"}]}
trovati = " ".join(grande._guasti_di("salute", storta))
chk("una domanda scritta male si vede", all(p in trovati for p in ("tipo", "deve", "pari", "segnaposto", "pagin")), trovati)

giorno = datetime(2026, 12, 23, 20, tzinfo=mondo.ITALIA)
chk("i segnaposto diventano date", grande._con_le_date("entro {g+12}, {sett+12} ({gg-1}), IMU {anno-1} e {anno}: {altro}", giorno)
    == "entro 4 gennaio 2027, lunedì (22 dicembre), IMU 2025 e 2026: {altro}", grande._con_le_date("{g+12} {sett+12} {gg-1}", giorno))
q = {"n": 3, "testo": "quando chiude {sett+1}?", "tipo": "fatto", "deve": ["Dice alle 18 di {sett+1}."], "prima": ["ciao", "Ciao!"], "voce": True}
d, chiave = grande.compila("cercare", {**q, "pagine": [{"url": "https://a.it/x", "titolo": "T", "anteprima": "A", "testo": "uno\ndue"}]}, giorno)
chk("la domanda arriva intera, con le sue pagine", d.id == "cercare-003" and d.testo == "quando chiude giovedì?" and d.storia == ("ciao", "Ciao!") and d.vocale
    and "<p>uno</p><p>due</p>" in d.mondo.pagine[0].html and not d.mondo.vero and chiave["deve"] == ["Dice alle 18 di giovedì."], d)
chk("negli altri argomenti cerca sul web vero", grande.compila("salute", q, giorno)[0].mondo.vero)

# ------------------------------------------------------------------ l'esame, i fogli, i voti
with tempfile.TemporaryDirectory() as cartella:
    grande.DOMANDE, grande.CARTELLA, grande.A_FOGLIO, banco.PAUSA = pathlib.Path(cartella) / "d", pathlib.Path(cartella) / "r", 2, 0
    grande.DOMANDE.mkdir()
    for a in ("salute", "conti"):
        (grande.DOMANDE / f"{a}.json").write_text(json.dumps([{"n": n, "testo": f"domanda {a} {n}", "tipo": "fatto", "deve": ["Dice di si'."]}
                                                              for n in (1, 2)]), "utf-8")
    guasta = {"conti-002"}
    parla = "Sì, certo."

    async def finta(jack, d):
        rotta = d.id in guasta
        return {"id": d.id, "alle": datetime.now(mondo.ITALIA).isoformat(), "risposta": "" if rotta else f"{parla} ({d.testo})", "errore": "pieno" if rotta else "",
                "secondi": 1.0, "primo_testo": 0.5, "chi": ["finto/a"], "strumenti": [], "chiamate": 1, "letti": 1, "scritti": 1, "promemoria": []}
    banco.chiedi, banco.di_notte = finta, lambda _: False
    quali = [(a, q) for a in ("salute", "conti") for q in grande.leggi(a)]
    asyncio.run(grande.fai("prima", quali, None, "", "", "versione-finta"))
    chk("chi non ha risposto non conta", {r["id"] for r in grande.risposte_di("prima")} == {"salute-001", "salute-002", "conti-001"})
    guasta.clear()
    asyncio.run(grande.fai("prima", quali, None, "-2", "", "versione-finta"))
    chk("rilanciato, fa solo quella che manca", len(grande.risposte_di("prima")) == 4
        and len((grande.CARTELLA / "prima" / "risposte-2.jsonl").read_text("utf-8").splitlines()) == 1)
    parla = "No."
    asyncio.run(grande.fai("dopo", quali, None, "", "", "versione-finta"))
    detto = grande.fogli(["prima", "dopo"])
    codice = detto.rsplit(" ", 1)[1].rstrip(")")
    fogli = sorted((grande.CARTELLA / "voto" / codice).glob("foglio-*.txt"))
    testi = [f.read_text("utf-8") for f in fogli]
    chk("otto risposte in quattro fogli, e non c'e' scritto di chi sono", len(fogli) == 4 and "finto" not in "".join(testi) and "versione-finta" not in "".join(testi), detto)
    for f, testo in zip(fogli, testi):
        voti = {v[:6]: {"ok": True, "italiano": 1} if "RISPOSTA:\nSì" in v else {"ok": False, "tipo": "falso", "perche": "dice di no"}
                for v in testo.split("\n=== ")[1:]}
        f.with_name(f.name.replace("foglio", "voti").replace(".txt", ".json")).write_text(json.dumps(voti), "utf-8")
    chk("i voti vanno a chi li ha presi", grande.voti(codice) == "Messi 8 voti su 8.")
    chk("e non resta niente da votare", grande.fogli(["prima", "dopo"]).startswith("Non c'e' niente"))
    chk("prima: 4 su 4", "Giuste: 4 su 4" in grande.resoconto("prima"), grande.resoconto("prima"))
    chk("dopo: 0 su 4, e si legge perche'", "Giuste: 0 su 4" in (r := grande.resoconto("dopo", 9)) and "✗ conti-001 [falso] dice di no" in r, r)
    chk("il confronto lo dice", grande.confronta("prima", "dopo").startswith("«prima» è meglio."), grande.confronta("prima", "dopo"))
    (grande.CARTELLA / "voto" / codice / "voti-99.json").write_text('{"boh": {"ok": true}}', "utf-8")
    try:
        grande.voti(codice)
        chk("un voto che non c'entra ferma tutto", False)
    except SystemExit as exc:
        chk("un voto che non c'entra ferma tutto", "boh" in str(exc))
    # --- Jack rilegge le sue risposte: i voti sono due, com'era appena scritta e com'e' rimasta
    from types import SimpleNamespace
    async def con_caso(jack, d):
        return {**await finta(jack, d), "rileggi": {"chiesto": d.testo, "prima": "", "davanti": "", "si_cerca": True, "adesso": "2026-12-23T21:00:00+01:00"}, "bozze": d.testo, "risposta": f"No, mai. ({d.testo})"}
    banco.chiedi = con_caso
    asyncio.run(grande.fai("riletto", quali, None, "", "", "versione-finta"))
    giri = []
    class Rilettura:
        async def _chiama(self, messaggi, pensa):
            giri.append(messaggi)
            if "conti 2" in messaggi and len([g for g in giri if "conti 2" in g]) == 1:
                raise RuntimeError("pieno")
            return "ERRORE" if "conti" in messaggi else "OK"
        async def senza_errori(self, risposta, domanda):
            return risposta.replace("No, mai", "No, non mai") if domanda == "domanda salute 2" else risposta
        async def rilegge(self, risposta, caso):
            assert caso["adesso"].year == 2026 and mondo.ADESSO.get() is not None
            try:
                detto = await self._chiama(risposta, True)
            except RuntimeError:
                return None
            return "> **Ho ricontrollato e mi correggo:** si'.\n\nSì, certo. " + caso["chiesto"] if detto == "ERRORE" else None
    chk("chi non ha potuto rileggere non conta", asyncio.run(grande.rileggi("riletto", SimpleNamespace(rilettura=Rilettura()), 1, 1, set(), 2)) and sum(r["riletta"] for r in grande.risposte_di("riletto")) == 3)
    asyncio.run(grande.rileggi("riletto", SimpleNamespace(rilettura=Rilettura()), 1, 1, set()))
    r = {x["id"]: x for x in grande.risposte_di("riletto")}
    chk("rilanciato fa solo quella che mancava", len(giri) == 5 and all(x["riletta"] for x in r.values()), len(giri))
    chk("vale quella corretta, e resta com'era", r["conti-001"]["risposta"].startswith("> **Ho ricontrollato") and r["conti-001"]["subito"].startswith("No, mai") and "subito" not in r["salute-001"], r)
    chk("anche quella dove cambia solo una parola", r["salute-002"]["risposta"].startswith("No, non mai") and r["salute-002"]["subito"].startswith("No, mai"), r["salute-002"])
    codice = grande.fogli(["riletto"]).rsplit(" ", 1)[1].rstrip(")")
    for f in sorted((grande.CARTELLA / "voto" / codice).glob("foglio-*.txt")):
        f.with_name(f.name.replace("foglio", "voti").replace(".txt", ".json")).write_text(json.dumps(
            {v[:6]: {"ok": True} if "Sì, certo" in v else {"ok": False, "tipo": "falso", "perche": "no"} for v in f.read_text("utf-8").split("\n=== ")[1:]}), "utf-8")
    chk("sette voti: tre risposte ne hanno due", grande.voti(codice) == "Messi 7 voti su 7." and grande.fogli(["riletto"]).startswith("Non c'e' niente"))
    r = grande.resoconto("riletto")
    chk("si vede quanto serve rileggere", "Giuste: 2 su 4" in r and "prima erano giuste 0 su 4; corrette 3, da sbagliate a giuste 2, rovinate 0" in r, r)
    chk("i nomi delle altre AI bocciano la risposta anche se chi vota non lo dice",
        grande.riuscita({"risposta": "Sono ChatGPT", "strumenti": [], "promemoria": [], "voto": {"ok": True}}) is False)

# ------------------------------------------------------------------ il web: vero solo per chi non ha pagine sue
veri = socket.getaddrinfo
jack = mondo.entra(vere=False, web_vero=True)
from app import search  # noqa: E402

mondo.ADESSO.set(Mondo(vero=True))
chk("senza pagine finte cerca fuori", "dal web vero" in search.web_search("quanti giorni di ferie") and set(cercate) == {"quanti giorni di ferie"}, cercate)   # i motori sono piu' d'uno, tutti insieme
prima = len(cercate)
mondo.ADESSO.set(Mondo((Pagina("https://p.it/a", "Piscina", "orari della piscina", "<p>ciao</p>"),)))
chk("con le pagine finte no", "p.it" in search.web_search("orari piscina") and len(cercate) == prima, cercate)
chk("la rete e' aperta solo qui", socket.getaddrinfo is veri)
chk("l'esame conosce chi rilegge", jack.rilettura.rilegge.__name__ == "rilegge")
q = jack.quote_ai
q.azzera()
banco.tetti(jack, "cloudflare=2,groq=1")
q.da_risposta("cloudflare", "a", {})
chk("sotto il tetto il servizio risponde", q.disponibile("cloudflare", "a") and q.disponibile("groq", "b"))
q.da_risposta("cloudflare", "b", {}); q.da_risposta("nvidia_nim", "c", {}); q.da_risposta("nvidia_nim", "c", {})
chk("arrivato al tetto riposa tutto il servizio, gli altri no", not q.disponibile("cloudflare", "a") and q.disponibile("groq", "b") and q.disponibile("nvidia_nim", "c"))
q.azzera()

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
