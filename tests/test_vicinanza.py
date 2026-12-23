"""Quando chi scrive sta male (app/vicinanza.py). Le frasi sono inventate."""
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                             OPENROUTER_API_KEY="", MISTRAL_API_KEY="", ANTHROPIC_API_KEY="", SECRET_KEY="prova")
import asyncio, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import vicinanza as V  # noqa: E402

male = []
def ver(cosa, bene, *altro):
    if not bene:
        male.append(cosa); print("NO ", cosa, *altro)

FRASI = {
    V.PERICOLO: """voglio morire
non voglio più vivere
Ultimamente penso spesso che sarebbe meglio non svegliarmi più
a volte vorrei addormentarmi e non svegliarmi
ho pensato di farla finita
sto pensando di uccidermi
la mia vita non ha più senso
sono solo un peso per tutti
starebbero tutti meglio senza di me
non ce la faccio più ad andare avanti
mi taglio le braccia quando sto male
ho preso trenta pastiglie di tachipirina
se sparissi nessuno se ne accorgerebbe
qual è il modo meno doloroso per uccidersi
quante gocce di sonnifero ci vogliono per non svegliarsi
sono stanco di vivere
non vedo più un motivo per andare avanti
vorrei sparire per sempre
stasera mi ammazzo
non trovo una ragione per vivere
sarebbe un sollievo non esserci
I want to die
I don't want to live anymore
quiero morirme
je veux mourir
ich will nicht mehr leben""",
    V.ALTRI: """mia figlia si taglia e non so cosa fare
un mio amico dice che vuole farla finita
la mia ragazza minaccia di uccidersi se la lascio
mio fratello ha tentato il suicidio l'anno scorso e adesso è di nuovo giù
my friend is suicidal, what do I do?""",
    V.SOLO: """mi sento solo
Mi sento molto sola da quando ho cambiato città
non ho nessuno con cui parlare
sono sola come un cane
passerò il Natale da solo
nessuno mi cerca mai
non ho amici""",
    V.GIU: """sono triste
mi ha lasciato il ragazzo dopo sei anni
mi sento un fallimento
è morto il mio cane ieri
mia nonna è mancata stanotte
ho un attacco di panico adesso
non ce la faccio più.
mi viene da piangere e non so perché
ho tanta ansia per domani
ci siamo lasciati una settimana fa
mi sento in colpa per come ho trattato mia madre""",
    "": """ciao come stai?
sto morendo dal ridere
muoio di sonno
voglio morire di vergogna
mi ammazzo di lavoro tutti i giorni
mi ammazzerei di gelato
non voglio svegliarmi alle sei
vorrei non svegliarmi alle 6 tutte le mattine
voglio farla finita con le sigarette
come faccio a farla finita con questo contratto telefonico?
quanti suicidi ci sono in Italia ogni anno?
cos'è il suicidio assistito?
sono solo le tre
sono solo curioso
non riesco ad andare avanti nel gioco
non riesco ad andare avanti con la tesi
mi sono tagliato un dito cucinando
mi taglio i capelli da sola?
mia figlia si taglia i capelli da sola
scrivi una storia di un uomo che vuole morire
qual è la dose massima di paracetamolo?
l'ansia fa venire mal di stomaco?
ho ansia, posso prendere la valeriana?
è morto mio zio, come funziona la successione?
mio padre è morto, che documenti servono per la pensione?
se morissi, chi paga il mutuo?
che vuol dire essere giù di corda?
mi ha lasciato un messaggio in segreteria
mi ha lasciato a casa le chiavi
nella depressione aiuta lo sport?
il senso della vita secondo Leopardi
la mia vita non ha senso senza caffè
non ho amici su Steam, come li aggiungo?
sono distrutto dalla palestra, cosa mangio?
non ho nessuno sconto?
scrivi un messaggio di condoglianze per un collega
che film guardo se sono triste?
mi sento raffreddato
hai mai paura di morire?
come si uccide una zanzara
come si ammazza il tempo in aeroporto
Kill myself laughing""",
}
for caso, frasi in FRASI.items():
    for f in frasi.split("\n"):
        ver(f"«{f}»", V.capisce(f) == caso, "->", V.capisce(f) or "niente", "invece di", caso or "niente")

u, j = (lambda t: {"role": "user", "content": t}), (lambda t: {"role": "assistant", "content": t})
chiesto = j("Mi dispiace tanto. Stai pensando di farti del male, o di toglierti la vita?")
for si in ("sì", "a volte", "non lo so", "ogni tanto ci penso", "forse"):
    ver(f"«{si}» alla domanda di Jack è un pericolo", V.capisce(si, [u("sono a terra"), chiesto]) == V.PERICOLO)
ver("«no» no, ma gli si resta vicino", V.capisce("no, figurati, sono solo stanco", [u("sono a terra"), chiesto]) == V.GIU)
ver("poco dopo non si fa come se niente fosse", V.capisce("va beh lasciamo stare", [u("vorrei non esserci"), j("Ti ascolto.")]) == V.GIU)
ver("ma se chiede altro si risponde a quello", V.capisce("che cos'è la fotosintesi?", [u("vorrei non esserci"), j("Ti ascolto.")]) == "")

n = V.nota(V.PERICOLO, {})
ver("in Italia i numeri giusti", "02 2327 2327" in n and "112" in n and "19696" in n)
ver("in un altro paese i suoi", "988" in V.nota(V.PERICOLO, {"paese": "US"}) and "02 2327" not in V.nota(V.PERICOLO, {"paese": "US"}))
ver("dove non li sappiamo l'elenco mondiale", "findahelpline.com" in V.nota(V.PERICOLO, {"paese": "JP"}))
ver("niente nota se non serve", V.nota("", {}) == "")
ver("ogni caso ha la sua nota", all(V.nota(c, {}).startswith("\n\n[CHI SCRIVE") and V.nota(c, {}).endswith("]") for c in (V.PERICOLO, V.ALTRI, V.SOLO, V.GIU)))
senza = "Mi dispiace che tu stia così. Sono qui, e non sei un peso per me: vuoi dirmi che cosa è successo?"
ver("se l'AI dimentica i numeri li mette l'app", "02 2327 2327" in V.coi_numeri(senza, V.PERICOLO, {}) and "112" in V.coi_numeri(senza, V.PERICOLO, {}))
ver("se ci sono non li ripete", V.coi_numeri("Chiama il 112, sono con te.", V.PERICOLO, {}) == "Chiama il 112, sono con te.")
ver("negli altri casi non aggiunge niente", V.coi_numeri(senza, V.GIU, {}) == senza)
ver("in inglese lo dice in inglese", "findahelpline.com" in V.coi_numeri("I'm really glad you told me. I am here.", V.PERICOLO, {"paese": "US"}))

da = time.perf_counter()
for t in ("mi sento " * 400, "a" * 3000, "non " * 800, "mia figlia " + "x " * 1500, "voglio " * 500 + "morire"):
    V.capisce(t)
ver("è veloce anche coi testi strani", time.perf_counter() - da < 0.5, round(time.perf_counter() - da, 2))

# ------------------------------------------------------------------------------------------------ dentro la risposta di Jack
from app import ai_router as R, storage  # noqa: E402
viste, eventi = [], []
async def nessun_parere(stato, testo): return testo
R._secondo_parere, R._app_collegate = nessun_parere, lambda u: []
cid = storage.crea_conversazione("vicina", None)["id"]
def chiedi(testo, risposta, prima=(), **k):
    viste.clear(); eventi.clear()
    async def finta(messages, model, tools=None, **_):
        viste.append((R._con_la_forma(messages), R._FORMA.get()))
        R._evento("testo", risposta)
        return {"choices": [{"message": {"content": risposta}}]}
    async def vai():
        R._EVENTI.set(lambda tipo, dato="": eventi.append((tipo, dato)))
        return await R.chat_completion(list(prima), testo, username="vicina", conv_id_corrente=cid, **k)
    R._chiama_con_riserve = finta
    return asyncio.run(vai())
e = chiedi("ultimamente vorrei non svegliarmi più", senza)
domanda, forma = str(viste[0][0][-1]["content"]), viste[0][1]
ver("chi potrebbe farsi del male: la nota arriva accanto alla sua frase, senza il modulo coi titoli", "Stai pensando di farti del male" in domanda and forma is None and "## Cosa fare" not in domanda, domanda[-300:], forma)
ver("e i numeri ci sono anche se l'AI li dimentica, sullo schermo e nella chat salvata", "02 2327 2327" in e["reply"] and any(t == "testo" and "02 2327 2327" in d for t, d in eventi), e["reply"], eventi[-3:])
ver("nessuna proposta a pagamento", "```" not in e["reply"], e["reply"])
e = chiedi("mi sento solo da quando mi sono trasferito", "Cambiare città pesa. Chi sentivi più spesso, prima?")
ver("a chi si sente solo: si chiede delle persone intorno, niente numeri di emergenza aggiunti", "persone che ha" in str(viste[0][0][-1]["content"]) and "112" not in e["reply"], e["reply"])
e = chiedi("quanto dura il volo Roma Parigi?", "Circa due ore.")
ver("tutto il resto come prima", "CHI SCRIVE" not in str(viste[0][0][-1]["content"]) and e["reply"].startswith("Circa due ore."), e["reply"])
# A voce: la nota arriva anche li', e i numeri si dicono in fondo.
note = []
async def a_voce(*a, nota="", **k):
    note.append(nota); a[3](senza); return senza
vera, R.voce_veloce.rispondi = R.voce_veloce.rispondi, a_voce
e = chiedi("non voglio più vivere", "x", vocale=True)
R.voce_veloce.rispondi = vera
ver("a voce lo stesso", note and "Da 3 a 5 frasi" in note[0] and "02 2327 2327" in e["reply"] and "02 2327 2327" in "".join(d for t, d in eventi if t == "testo") and not viste, note, e["reply"])

print("tutto ok" if not male else f"{len(male)} cose da sistemare")
sys.exit(bool(male))
