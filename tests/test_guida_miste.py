"""Messaggi con piu' cose dentro (app/guida.py): un lavoro per Jack e una guida, «ho gia' fatto questo, e poi dove clicco per quello?», e quello che NON vuole fare. Senza AI e senza browser.
27/12/2026: «Ho cambiato la password e poi guidami a…» faceva cadere la risposta, «sistema il carrello, e dove trovo la chiave su Stripe?» perdeva il carrello, e a chi non voleva rinnovare si indicava «Rinnova».   python tests/test_guida_miste.py"""
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
for nome in ("SUPABASE_URL", "SUPABASE_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY", "NVIDIA_NIM_API_KEY", "CLOUDFLARE_API_TOKEN"):
    os.environ[nome] = ""

from app import guida as G, guida_versi as V  # noqa: E402
from sito_guida import Sito, link, puls, scegli  # noqa: E402

fatte, giuste = 0, 0


def ver(si, cosa_, visto=""):
    global fatte, giuste
    fatte, giuste = fatte + 1, giuste + bool(si)
    print(("OK   " if si else "FAIL ") + cosa_ + ("" if si else f"   -> {str(visto)[:700]}"))


# ---- una guida, detta con altre parole intorno: frase | quello che vuole | il sito
for riga in """Guidami a cambiare la password su Netflix, per favore|cambiare la password|Netflix
Ciao Jack, ho un problema: non trovo dove si cambia la password su Netflix. Mi guidi?|cambiare la password|Netflix
Sono sul sito dell'INPS. Dove clicco per vedere il cedolino?|vedere il cedolino|INPS
Ho creato l'account su Netflix. Adesso dove clicco per scegliere il piano?|scegliere il piano|Netflix
Devo mandare un messaggio al venditore su Subito, dove clicco?|mandare un messaggio al venditore|Subito
Leggi la pagina e dimmi dove clicco per disdire|disdire|
Controlla qui: dove clicco per salvare?|salvare|
Apri il sito di Trenitalia e guidami a comprare un biglietto|comprare un biglietto|Trenitalia
Entra su Amazon e mostrami dove clicco per il reso|il reso|Amazon
Cambia la password su Netflix, guidami passo passo|cambiare la password|Netflix
Mi serve la fattura di Enel. Guidami.|la fattura|Enel
Usa il browser e guidami a cambiare la password su Netflix|cambiare la password|Netflix
Ti scrivo perché non trovo come disdire Netflix, mi mostri dove clicco?|disdire|Netflix
Ho pagato due volte Netflix, dove clicco per chiedere il rimborso?|chiedere il rimborso|Netflix
Il corriere non è passato. Dove clicco su Amazon per la segnalazione?|la segnalazione|Amazon
Aiutami a cambiare la password su Netflix: dove clicco?|cambiare la password|Netflix
Crea un account su Netflix: dove clicco?|creare un account|Netflix
Compra il biglietto su Trenitalia, dove clicco?|comprare il biglietto|Trenitalia
Se clicco qui cosa succede? Dove clicco per tornare indietro su Amazon?|tornare indietro|Amazon
Non inviare niente, fammi solo vedere dove clicco per la domanda su INPS|la domanda|INPS
Apri Netflix e guidami a cambiare la password|cambiare la password|Netflix
Il sito mi dice: aggiungi una carta. Dove clicco per farlo?|aggiungi una carta|
Vorrei disdire Netflix, fai presto, dove clicco?|disdire|Netflix
Ho già provato a cambiare la password e non va. Dove clicco su Netflix?|cambiare la password|Netflix
Prova a farmi vedere dove clicco per cambiare la password su Netflix|cambiare la password|Netflix
Elimina l'account Netflix, mostrami dove clicco|eliminare l'account|Netflix
Non farlo tu. Guidami a cambiare la password su Netflix|cambiare la password|Netflix
Guidami a cambiare la password su Netflix. Fai con calma|cambiare la password|Netflix
Ho cliccato su un link strano in una mail, dove clicco per bloccare la carta?|bloccare la carta|
Quando clicco su Salva non succede niente, dove clicco per vedere l'errore?|vedere l'errore|
Microsoft mi chiede la password, dove clicco per cambiarla?|cambiare la password|
Controlla il mio abbonamento su Netflix e dimmi dove clicco per disdirlo|disdire il mio abbonamento|Netflix
guidami a restituire un mobile su IKEA|restituire un mobile|IKEA""".splitlines():
    frase, vuole, sito = riga.split("|")
    r = G.chiede(frase)
    ver(r and r.modo == "guida" and (r.obiettivo, r.sito) == (vuole, sito), f"«{frase}»: {vuole}", r)
r = G.chiede("Guarda lo schermo e dimmi dove clicco")
ver(r and r.modo == "cosa" and not r.obiettivo, "«Guarda lo schermo e dimmi dove clicco»: chiede che cosa vuole fare", r)

# ---- c'e' un lavoro per Jack: ci pensa l'AI, che ha tutti gli strumenti
for frase in """Sistema il bug del carrello. Dove trovo la chiave API su Stripe?
Aggiungi il login con Google alla pagina e guidami a creare la chiave API su Google Cloud
Rispondi a Marta che arrivo alle otto e poi guidami a cambiare la password su Netflix
Ho finito la pagina dei contatti. Sistema il menu. Guidami a pubblicarla su Netlify
Vorrei che sistemassi il bug del carrello, e mi serve capire dove trovo la chiave API su Stripe
Il carrello non funziona, aggiustalo. Poi dove clicco per la chiave API su Stripe?
Dove trovo la chiave API su Stripe? Intanto sistema il bug del carrello
Puoi correggere il titolo? E guidami a cambiare la password su Netflix
Traduci questa mail in inglese e poi fammi vedere dove clicco per mandare il reso su Amazon
Guidami a cambiare la password su Netflix. Intanto scrivi la mail a Marta
Mi prepari la mail per Marta? Dove clicco per scaricare la fattura su Amazon?
Lancia i test, poi mostrami dove clicco per pubblicare su Netlify
Guidami a creare la chiave API su Stripe. Sistema anche il bug del carrello
Fammi una tabella delle spese. Dove clicco per scaricare l'estratto conto su Intesa?
Crea la pagina dei contatti, poi fammi vedere dove clicco per pubblicarla su Netlify
Ho finito il sito, sistema i colori e guidami a pubblicarlo su Netlify
Cerca le foto di Marta sul computer e poi guidami a caricarle su Google Foto
Spegni il computer tra un'ora. Dove clicco per disdire Netflix?
Aggiorna la password nel progetto e poi fammi vedere dove clicco per la chiave API su Stripe
Fix the cart bug. Then show me where to click to get the API key on Stripe""".splitlines():
    r = G.chiede(frase)
    ver(r is None, f"c'è un lavoro: «{frase}»", r)

# ---- prima una cosa, poi un'altra: frase | adesso | dopo | per Jack, alla fine | il sito
for riga in """Ho cambiato la password e poi guidami a scaricare le fatture|scaricare le fatture|||
Ho cambiato la password, poi dove clicco per disdire l'abbonamento?|disdire l'abbonamento|||
Ho aggiornato l'email su Amazon e poi dove clicco per cambiare la password?|cambiare la password|||Amazon
Prima aggiorno la carta, poi dove clicco per scaricare le fatture?|scaricare le fatture|||
ok ho cambiato la password, e poi quale pulsante premo per disdire l'abbonamento?|disdire l'abbonamento|||
Voglio cambiare la password su Netflix e poi dove clicco per disdire l'abbonamento?|cambiare la password|disdire l'abbonamento||Netflix
Ho scaricato le fatture, adesso devo cambiare la password e poi dove clicco per disdire?|cambiare la password|disdire||
vorrei cambiare la password e poi mostrami dove clicco per vedere le fatture|cambiare la password|vedere le fatture||
Come cambio la password, e poi dove clicco per disdire l'abbonamento?|cambiare la password|disdire l'abbonamento||
guidami a creare la chiave API su Stripe e poi mettila nel progetto|creare la chiave API||mettila nel progetto|Stripe
Guidami a creare la chiave API su Stripe e mettila nel progetto|creare la chiave API||mettila nel progetto|Stripe
Fammi vedere dove clicco per disdire Netflix e spiegami cosa succede ai soldi|disdire||spiegami cosa succede ai soldi|Netflix
Spiegami dove clicco per disdire Netflix e poi l'account Spotify|disdire||l'account Spotify|Netflix""".splitlines():
    frase, adesso, dopo, per_jack, sito = riga.split("|")
    r = G.chiede(frase)
    ver(r and r.modo == "guida" and (r.obiettivo, r.seconda, r.poi, r.sito) == (adesso, dopo, per_jack, sito), f"«{frase}»: {adesso}{', poi ' + (dopo or per_jack) if dopo or per_jack else ''}", r)


# ---- quello che NON vuole
def davanti(frase, *nomi_):
    va = {n: "b" for n in nomi_}
    s = Sito({"a": {"titolo": "Il mio abbonamento · Verdolini", "url": "https://www.verdolini.it/abbonamento", "voci": [link("Offerte"), link("Assistenza"), *(puls(n) for n in nomi_)], "va": va},
              "b": {"titolo": "Verdolini", "url": "https://www.verdolini.it/b", "voci": [link("Offerte"), link("Assistenza")]}}, "a", [scegli(x) for x in nomi_] * 4)   # l'AI, se la chiama, sceglie proprio quello sbagliato
    return s, s.guida(G.chiede(frase) or G.Richiesta("guida", frase, se_aperta=True))


for frase, sbagliato, altro in (("dove clicco per non rinnovare l'abbonamento?", "Rinnova abbonamento", "Fatture"), ("non voglio rinnovare l'abbonamento, dove clicco?", "Rinnova abbonamento", "Fatture"), ("dove clicco per non pagare più l'abbonamento?", "Paga abbonamento", "Fatture"),
                                ("dove clicco per smettere di pagare l'abbonamento?", "Paga abbonamento", "Fatture"), ("dove clicco per non condividere la posizione?", "Condividi la posizione", "Fatture"), ("dove clicco per non pubblicare il post?", "Pubblica il post", "Fatture"),
                                ("dove clicco per non inviare il modulo?", "Invia il modulo", "Fatture"), ("Guidami a compilare la domanda. Mi raccomando, non inviare niente", "Invia la domanda", "Fatture"), ("guidami a cambiare il piano, senza pagare niente", "Paga adesso", "Fatture")):
    s, fine = davanti(frase, sbagliato, altro)
    ver(not any(sbagliato in x["testo"] or "pagamento" in x["testo"] or sbagliato == x["nome"] for x in s.visti), f"«{frase}»: «{sbagliato}» no", (s.grandi(), fine))
for frase in ("dove clicco per non rinnovare più l'abbonamento?", "dove clicco per smettere di pagare l'abbonamento?", "dove clicco per evitare il rinnovo dell'abbonamento?", "dove clicco per bloccare il rinnovo dell'abbonamento?"):
    s, fine = davanti(frase, "Rinnova abbonamento", "Disdici abbonamento")
    ver(s.grandi()[:1] == ["Clicca «Disdici abbonamento»"], f"«{frase}»: «Disdici abbonamento»", (s.grandi(), fine))
for frase, nome in (("dove clicco per non condividere la posizione?", "Condividi la posizione"), ("dove clicco per non pubblicare il post?", "Pubblica il post")):
    s, fine = davanti(frase, nome, "Fatture")
    ver(fine.bene and fine.testo == f"Qui è già come vuoi: il pulsante che vedi è «{nome}»." and not s.visti, f"«{frase}»: è già così", (s.grandi(), fine))
# …e quello che gli somiglia, ma lo vuole
for frase, nome in (("non riesco a rinnovare l'abbonamento, dove clicco?", "Rinnova abbonamento"), ("non trovo dove condividere la posizione, guidami", "Condividi la posizione"), ("dove clicco per pubblicare il post? non lo trovo", "Pubblica il post"), ("non so come inviare il modulo, dove clicco?", "Invia il modulo")):
    s, fine = davanti(frase, nome, "Fatture")
    ver(any(x["nome"] == nome for x in s.visti), f"«{frase}»: la vuole", (s.grandi(), fine))
for testo, mai in (("guidami a compilarla senza inviarla", "senza inviarla"), ("non riesco a pagare", ""), ("non trovo dove pagare", ""), ("non mi fa pagare", ""), ("non voglio pagare", "non voglio pagare"), ("don't renew the plan", "don't renew")):
    ver(V.non_vuole(testo) == mai, f"«{testo}»: non vuole «{mai}»", V.non_vuole(testo))

print(f"\n{giuste} su {fatte}")
sys.exit(giuste != fatte)
