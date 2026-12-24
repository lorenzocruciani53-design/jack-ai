"""Il correttore di bozze (app/bozze.py): gli errori d'italiano nelle risposte di Jack. Le regole sicure subito, il resto da un'AI svelta che dice solo quali parole:
a cambiarle e' il programma, e solo se il cambio e' piccolo. Qui l'AI e' finta."""
import asyncio
import os
import sys

for nome in list(os.environ):
    if nome.endswith(("_API_KEY", "_KEY", "_TOKEN")):
        os.environ[nome] = ""
os.environ.setdefault("SECRET_KEY", "prova")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8")

from app import ai_router, bozze, diretta, rilettura, storage  # noqa: E402

male = 0


def ver(vero, cosa, visto=""):
    global male
    male += not vero
    print(("OK   " if vero else "FAIL ") + cosa, "" if vero else visto)


# ---------------------------------------------------------------- 1. le regole
for prima, dopo in (("Scrivi i obiettivi raggiunti e i ultimi lavori.", "Scrivi gli obiettivi raggiunti e gli ultimi lavori."), ("I errori più comuni sono due.", "Gli errori più comuni sono due."),
                    ("È vietata dal inizio della gravidanza.", "È vietata dall'inizio della gravidanza."), ("Hai tempo fino al **11 gennaio 2027**.", "Hai tempo fino all'**11 gennaio 2027**."),
                    ("Aperto dal 8 marzo, copre il 80% del costo.", "Aperto dall'8 marzo, copre l'80% del costo."), ("Chiedi quale è il prezzo.", "Chiedi qual è il prezzo."),
                    ("Guarda la **TAEG** e la TAN.", "Guarda il **TAEG** e il TAN."), ("La potenza è 3 kw, il consumo 200 kwh.", "La potenza è 3 kW, il consumo 200 kWh."),
                    ("Parla con un'amico o con una altra persona.", "Parla con un amico o con un'altra persona."), ("Attiva il codice sui altri account.", "Attiva il codice sugli altri account.")):
    ver(bozze.regole(prima) == dopo, f"regole: {prima}", bozze.regole(prima))
for giusto in ("Il motivo per il quale è chiuso non si sa.", "La persona alla quale è intestata la bolletta.", "Chiama l'112 o il 118, oppure il 1522.", "Dal 12 al 18 marzo, il 1° aprile e il 110%.", "Tra i ieri e gli oggi di una vita.",
               "I used to live in London and I usually walk.", "Sono le 11.30: il 11:45 non esiste.", "```python\ni ultimi = quale è\n```", "Hai scritto «i obiettivi»: si dice così?", "- perche → perché\n- i amici → gli amici",
               "https://esempio.it/i%20obiettivi?kw=3", "Dai un'occhiata ai nei irregolari.", "J'ai obéi et j'ai établi une liste pour vous avec les amis.", "", "Prego!", "I tuoi amici, i miei zii, gli altri."):
    ver(bozze.regole(giusto) == giusto, f"regole, resta com'e': {giusto[:60]!r}", bozze.regole(giusto))

# ---------------------------------------------------------------- 2. quello che dice l'AI
testo = ("Posrei aiutarti a scrivere la mail. Per la carta d'identiva elettronica vai in Comune: costa 16,79 euro.\n\n- Se hai dubbi contatti il medico.\n- Vuoi aiutarti a pianificare il viaggio alla Uffizi Gallery?\n\n"
         "```testo\nBuongiorno, chiedo un riveduta della bolletta.\n```\n\n```python\nstampa = 'un riveduta'\n```\nHai scritto «un riveduta».")


def detto(*coppie):
    return "\n".join(f"SBAGLIATO: {a}\nGIUSTO: {b}" for a, b in coppie)


nuovo = bozze.applica(testo, detto(("Posrei aiutarti", "Potrei aiutarti"), ("«carta d'identiva»", "«carta d'identità»"), ("contatti il medico", "contatta il medico"), ("Vuoi aiutarti a pianificare", "Vuoi che ti aiuti a pianificare"),
                                 ("Uffizi Gallery", "Galleria degli Uffizi")))
ver(all(x in nuovo for x in ("Potrei aiutarti a scrivere", "carta d'identità elettronica", "contatta il medico", "Vuoi che ti aiuti a pianificare", "Galleria degli Uffizi", "16,79 euro")), "le parole sbagliate cambiano, il resto no", nuovo)
# I cambi che non vanno fatti, anche se l'AI li propone (misurati il 24/12/2026 su 98 risposte)
for prima, a, b in (("Si parla di caparra confirmatoria se c'è un accordo.", "caparra confirmatoria", "caparra confirmativa"), ("Quello dell'isola di Andaman è azzurro.", "di Andaman", "del Andaman"),
                    ("Capita di sentirsi così confusa dopo una lite.", "così confusa", "così confuso"), ("Ne hai scritte troppo poche per oggi.", "troppo poche", "troppe poche"),
                    ("Il prezzo in negozio è scritto sul cartellino.", "in negozio", "in negozio in negozio"), ("Se non bastasse, chiama il tecnico domani.", "non bastasse, chiama", "non bastasse,, chiama"),
                    ("Vuoi che te la prepari anche in inglese?", "che te la prepari", "che gliela prepari"), ("Nel loro impianto si separa la carta.", "Nel loro impianto", "Nel suo impianto"),
                    ("Capita per un lasciato acceso di notte.", "un lasciato acceso", "un fornello lasciato acceso"), ("Sei obbligato a rispondere entro lunedì.", "obbligato a rispondere", "obbligato (corretto) a rispondere")):
    ver(bozze.applica(prima, detto((a, b))) == prima, f"non si fa: «{a}» → «{b}»", bozze.applica(prima, detto((a, b))))
for prima, a, b, dopo in (("Poi solleciti per iscritto la banca.", "solleciti per iscritto", "sollecita per iscritto", "Poi sollecita per iscritto la banca."),
                          ("Chiedete sempre una ricevuta firmata.", "Chiedete sempre", "Chiedi sempre", "Chiedi sempre una ricevuta firmata."),
                          ("Se non hai ancora ricevuta conferma, chiama.", "ricevuta conferma", "ricevuto conferma", "Se non hai ancora ricevuto conferma, chiama.")):
    ver(bozze.applica(prima, detto((a, b))) == dopo, f"si fa: «{a}» → «{b}»", bozze.applica(prima, detto((a, b))))
nuovo = bozze.applica(testo, detto(("chiedo un riveduta", "chiedo una revisione")))
ver("chiedo una revisione della bolletta" in nuovo and "stampa = 'un riveduta'" in nuovo and "«un riveduta»" in nuovo, "nel testo da mandare si', nel codice e nelle parole citate no", nuovo)
for a, b, perche in (("costa 16,79 euro", "costa 17,79 euro", "un numero"), ("vai in Comune", "non vai in Comune", "un «non»"), ("vai in Comune", "vai in Questura", "un nome"), ("Se hai dubbi", "Se per caso tu avessi mai qualche dubbio in proposito", "una frase allungata"),
                     ("scrivere la mail", "telefonare al direttore", "un'altra cosa"), ("queste parole non ci sono", "queste parole non ci sono piu'", "un pezzo che non c'e'"), ("il viaggio", "il viaggio", "uguale"), ("la", "il", "una parolina sola")):
    ver(bozze.applica(testo, detto((a, b))) == testo, f"non si tocca: {perche}", bozze.applica(testo, detto((a, b))))
ver(bozze.applica(testo, "OK") == testo and bozze.applica(testo, "") == testo and bozze.applica(testo, "Non ho trovato errori.") == testo, "niente errori: resta com'e'")
ver(bozze.applica(testo, detto(*[("Posrei aiutarti", "Potrei aiutarti")] * 9)) == testo, "nove correzioni: sta riscrivendo, non si tocca")
ver(bozze.applica("Il cane di Marta dorme sempre sul divano rosso.", detto(("cane di Marta dorme", "cane di Marta riposa")), "che fa il cane di Marta dorme?") == "Il cane di Marta dorme sempre sul divano rosso.", "le parole di chi ha scritto restano")
ver(bozze.applica("Se piove i ombrelli servono. Se nevica i ombrelli servono.", detto(("i ombrelli servono", "gli ombrelli servono"))).count("gli ombrelli") == 2, "lo stesso errore due volte: tutt'e due")
ver(bozze.richiesta("Prego!") is None and bozze.richiesta("```python\n" + "x = 1\n" * 50 + "```") is None and bozze.richiesta("La tua carta d'identità dura dieci anni, poi va rifatta in Comune con una foto nuova.")[1]["role"] == "user", "le risposte corte e il codice non si rileggono")

# ---------------------------------------------------------------- 3. in sottofondo, dopo aver salvato
eventi, chieste = [], []
diretta.attesa = lambda utente, chat, e, a_tutte=False: eventi.append(e)
diretta.qualcuno_aspetta = lambda *_: False


async def finta(messaggi, pensa, tempo=0, gettoni=0):
    chieste.append((messaggi[1]["content"], pensa))
    if finta.dice is None:
        raise RuntimeError   # nessuna AI libera
    return finta.dice
rilettura._chiama = finta
storage._backend = None
salvate = {}


def correggi(chat, posizione, prima, dopo):
    if salvate.get((chat, posizione)) != prima:
        return False
    salvate[(chat, posizione)] = dopo
    return True
storage.correggi_risposta = correggi
RISPOSTA = "Per rinnovare la carta d'identiva elettronica vai in Comune con due foto e il codice fiscale."


async def giro(dice, domanda="come rinnovo la carta?", caso=None, cambiata=False):
    eventi.clear(); chieste.clear()
    finta.dice = dice
    salvate[("c", 1)] = "altro" if cambiata else RISPOSTA
    lavoro = rilettura.parti("u", "c", 1, RISPOSTA, caso, domanda)
    if lavoro:
        await lavoro
    return salvate[("c", 1)]


async def tutto():
    x = await giro(detto(("carta d'identiva elettronica", "carta d'identità elettronica")))
    ver("carta d'identità elettronica" in x and eventi == [{"t": "corretta", "c": "c", "i": 1, "zitta": True}], "corretta e salvata, e la pagina lo sa senza avvisi", (x, eventi))
    x = await giro("OK")
    ver(x == RISPOSTA and not eventi and chieste[0][1] is False, "senza errori non succede niente, e a un'AI svelta", (eventi, chieste))
    x = await giro(None)
    ver(x == RISPOSTA and not eventi, "nessuna AI libera: resta com'era", eventi)
    x = await giro(detto(("carta d'identiva elettronica", "carta d'identità elettronica")), cambiata=True)
    ver(x == "altro" and not eventi, "se intanto il messaggio e' cambiato non si tocca")
    ver(rilettura.parti("u", "c", 1, RISPOSTA, None) is None and rilettura.parti("u", "c", 1, RISPOSTA, None, "") is None, "chat riservata o altra lingua: non parte")
    letti = []

    async def rilegge(testo, caso):
        letti.append(testo)
        return "> **Ho ricontrollato e mi correggo:** serve una foto.\n\n" + testo
    vera, rilettura.rilegge = rilettura.rilegge, rilegge
    x = await giro(detto(("carta d'identiva elettronica", "carta d'identità elettronica")), caso={"chiesto": "x"})
    ver(letti == [RISPOSTA.replace("identiva", "identità")] and x.startswith("> **Ho ricontrollato") and "identità" in x and [e.get("zitta") for e in eventi] == [True, None], "prima l'italiano, poi i fatti sulla risposta gia' pulita", (letti, x, eventi))
    rilettura.rilegge = vera
    rilettura.ACCESA = False
    ver(rilettura.parti("u", "c", 1, RISPOSTA, None, "x") is None, "RILETTURA=0 spegne anche questa")
    rilettura.ACCESA = True
asyncio.run(tutto())

# ---------------------------------------------------------------- 4. quali risposte
stato = {"normale": True, "chiesto": "come rinnovo la carta?", "prefs": {}, "media": []}


def tocca(modello="nvidia/nemotron-3.5-super-vl-120b-a12b", **altro):
    ai_router._MODELLO_FISSO.set({"_ultimo": ("nvidia_nim", modello)} if modello else {})
    return ai_router._con_le_bozze({**stato, **altro}, RISPOSTA)


ver(tocca() == "come rinnovo la carta?" and tocca("openai/gpt-oss-120b") and tocca("nvidia/nemotron-3.5-lightning-30b-a3b"), "quelle delle AI che fanno errori")
ver(not tocca("@cf/google/gemma-4-26b-a4b-it") and not tocca("claude-opus-5-6") and not tocca(""), "non quelle di Gemma, di chi paga o del programma")
ver(not any((tocca(riservato=True), tocca(delicata=True), tocca(conv_protetta=True), tocca(prefs={"lingua": "en"}), tocca(chiesto="How do I renew my ID card in Italy?"), tocca(versi=(4, "nonna")), tocca(chiesto="correggi: o visto un film"),
                 tocca(media=["/media/x.png"]), tocca(normale=False))), "chat riservate, altre lingue, poesie, testi da correggere, foto: no")

print("\nTUTTO OK" if not male else f"\n{male} NON VANNO")
sys.exit(bool(male))
