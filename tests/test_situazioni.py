"""Chi ha comprato una cosa e la vuole rendere o far riparare, e chi e' in affitto, riceve la scheda dei suoi diritti e non quella dell'oggetto (situazioni.py, 24/12/2026).
Frasi inventate, niente rete. Uso: python tests/test_situazioni.py"""
import os
import sys
import time
from pathlib import Path

os.environ.update(SECRET_KEY="k", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  MISTRAL_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", BRAVE_API_KEY="", AMMINISTRATORI="", SITE_URL="", RENDER_EXTERNAL_URL="")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import manuale, situazioni as S  # noqa: E402
# Le schede vere, come il giorno in cui si sono scritte: qui si prova quando una scheda c'entra, non se e' scaduta (quella del biglietto aereo in autunno).
manuale.date = type("QuelGiorno", (manuale.date,), {"today": classmethod(lambda c: c(2026, 12, 25))})

male = 0


def ver(cosa, bene, *altro):
    global male
    if not bene:
        male += 1
        print("FAIL", cosa, *altro)


# ---------------------------------------------------------------- la scheda giusta, qualunque sia l'oggetto
SI = {
    S.RIPENSARCI: ["ho comprato un frullatore online ma fa troppo rumore, posso renderlo?", "il tapis roulant che ho ordinato sul sito non mi serve più, posso ridarlo?", "ho ordinato un tv online, ci ho ripensato. chi paga il corriere per restituirlo?",
                   "comprate scarpe da corsa online, sono troppo strette, come faccio il reso?", "ho aperto la scatola delle cuffie comprate online, posso ancora renderle?"],
    S.IN_NEGOZIO: ["ho comprato un giubbotto in negozio ma a casa non mi piace, me lo devono cambiare?", "il negozio di scarpe mi fa solo un buono e non i soldi, può farlo?", "ho comprato un vestito in un outlet, posso cambiare taglia?",
                   "ho preso una sciarpa in negozio, mai usata, posso riavere i soldi?"],
    S.GARANZIA: ["la lavastoviglie si è rotta dopo un anno e mezzo, chi la ripara?", "le cuffie bluetooth non si caricano più dopo 10 mesi, il negozio mi dice di scrivere alla marca", "il materasso dopo un anno ha fatto la fossa, vale la garanzia?",
                 "il forno nuovo non scalda bene, il negozio dice che devo pagare io il tecnico", "ho preso un orologio su amazon, dopo 8 mesi si è fermato e non funziona più. a chi mi rivolgo?", "la garanzia del frigo copre anche la guarnizione?",
                 "la planetaria comprata a maggio fa le bizze e il negozio dice di arrangiarmi con la marca",
                 "il letto nuovo ha una gamba rotta, posso farmi ridare i soldi?"],
    S.SENZA_SCONTRINO: ["ho perso lo scontrino del ferro da stiro, la garanzia vale lo stesso?"],
    S.DOPO_RIPARAZIONE: ["il frigo è già stato riparato una volta in garanzia, riparte da capo?"],
    S.ARRIVATO_ROTTO: ["mi è arrivato lo specchio rotto dal corriere, che faccio?", "ho ordinato un tappeto blu e me ne hanno mandato uno rosso", "il lettino ordinato su un sito è arrivato senza le viti", "ho ricevuto il tavolo che avevo ordinato e una gamba è spezzata",
                       "il divano è arrivato con una gamba rotta, voglio i soldi indietro", "le sedie nuove sono arrivate con lo schienale scheggiato"],
    S.MAI_ARRIVATO: ["ho ordinato un passeggino tre settimane fa e non è ancora arrivato", "non mi è ancora arrivato il pacco ordinato il mese scorso, cosa posso fare?"],
    S.MOBILI: ["la cucina ordinata a settembre non è ancora arrivata, posso annullare?"],
    S.SEGNATO_CONSEGNATO: ["il pacco con le scarpe risulta consegnato ma io non ho niente", "il corriere dice che ha consegnato il pacco ma in casa non c'è nessun pacco"],
    S.USATO: ["ho comprato una bici usata da un privato e il cambio è rotto, posso chiedere i soldi indietro?", "la macchina usata presa dal concessionario ha il motore che fa rumore dopo un mese"],
    S.REGALO: ["mi hanno regalato un maglione che non mi sta, posso cambiarlo?", "a natale ho ricevuto in regalo un profumo che non mi piace, il negozio me lo cambia?"],
    S.NON_SI_RENDE: ["ho ordinato delle tende su misura online e non mi piacciono, posso renderle?"],
    S.IN_AFFITTO: ["nell'appartamento in affitto si è bruciato il forno, tocca a me ripagarlo?", "sono in affitto e la porta blindata non chiude più, chi la aggiusta?", "si è rotta la caldaia nella casa in affitto, chi la ripara?"],
    S.CON_LA_MUFFA: ["la casa in affitto è piena di muffa, il proprietario non fa niente"],
}
for nome, frasi in SI.items():
    ver(f"la scheda c'e' ancora nel manuale: {nome}", manuale.voce(nome))
    for f in frasi:
        ver(f, S.schede(f)[:1] == [nome], S.schede(f), "doveva", nome)
        ver(f"nel manuale: {f}", nome in [v["nome"] for v in manuale.scelte(f)[0]], [v["nome"] for v in manuale.scelte(f)[0]])
        ver(f"a voce: {f}", nome in [v["nome"] for v in manuale.scelte(f, vocale=True)[0]])
ver("tutte le schede ci sono", all(manuale.voce(n) for n in S.NOMI), [n for n in S.NOMI if not manuale.voce(n)])

# ---------------------------------------------------------------- le parole sono le stesse, il discorso no
NO = ["il telefono non si accende più, cosa faccio?", "la lavatrice non scarica più, da dove comincio?", "che frullatore mi consigli di comprare?", "il volo è stato cancellato, mi rimborsano?", "ho perso lo scontrino, posso scaricare la visita dal 730?",
      "posso restituire la caparra all'inquilino?", "il treno era in ritardo, ho diritto al rimborso?", "mi è arrivata una bolletta sbagliata", "ho preso la medicina e non funziona, ne prendo un'altra?", "dopo 6 anni la lavastoviglie si è rotta, conviene ripararla?",
      "scrivi un messaggio per rimandare la cena", "ho cambiato idea, scrivimelo più corto", "come faccio a riavere i soldi prestati a un amico?", "il mio capo non mi rimborsa le trasferte", "vendo un armadio online, come scrivo l'annuncio?",
      "un cliente vuole indietro i soldi, che gli scrivo?", "ho rotto lo schermo del telefono, quanto costa ripararlo?", "quale regalo faccio a mia suocera?", "mi sono rotto il polso dopo due mesi di palestra", "si è rotta la relazione con mio fratello, che faccio?",
      "ho preso un cane e non mi trovo, posso ridarlo?", "quanto preavviso devo dare per lasciare la casa in affitto?", "il proprietario può entrare in casa senza avvisare?", "affitto con cedolare secca: conviene?", "ciao", "", None,
      "mio zio è arrivato al pronto soccorso con una gamba rotta, quanto aspetta?", "mio padre ha una gamba rotta, che devo fare col lavoro nuovo?", "la sedia ha una gamba rotta, come la incollo?", "mi sono rotto una gamba cadendo dal letto nuovo, chi mi paga?"]
for f in NO:
    ver(f"non c'entra: {f}", S.schede(f) == [], S.schede(f))

# «Gamba rotta» e «soldi indietro» portavano il biglietto aereo di chi si e' fatto male: serve una parola di viaggio (24/12/2026).
AEREO = "Non posso più partire: soldi del biglietto aereo"
for f, si in (("il letto ha una gamba rotta, rivoglio i miei soldi", False), ("mi sono rotto una gamba, chi mi ridà i soldi della palestra?", False), ("la poltrona ha una gamba rotta e non mi ridanno i soldi", False),
              ("mi sono rotto una gamba e ho il volo venerdì, riavrò i soldi?", True), ("ho la febbre alta e domani dovevo partire in aereo, mi ridanno i soldi?", True)):
    sicure, forse = manuale.scelte(f)
    ver(f"il biglietto aereo {'c entra' if si else 'non c entra'}: {f}", (AEREO in [v["nome"] for v in sicure] + [v["nome"] for _, v in forse]) == si, [v["nome"] for v in sicure], [v["nome"] for _, v in forse])

# ---------------------------------------------------------------- quando non si capisce che cosa e' successo sceglie l'AI svelta, fra poche
FORSE = {"la giostrina per il lettino che avevo ordinato fa un ronzio che non mi convince": S.GARANZIA, "comprato online un giradischi, il braccio balla e i soldi non me li danno": S.ARRIVATO_ROTTO}
for f, nome in FORSE.items():
    sicure, forse = manuale.scelte(f)
    ver(f"fra le possibili: {f}", not sicure and nome in [v["nome"] for _, v in forse] and len(forse) <= manuale.IN_FORSE_PAROLE, [v["nome"] for v in sicure], [v["nome"] for _, v in forse])
    ver("  e da sole non bastano", nome not in [v["nome"] for v in manuale.da_sole(forse)] and [p for p, _ in forse] == sorted((p for p, _ in forse), reverse=True), forse[:2] and [(p, v["nome"]) for p, v in forse])
    ver("  a voce niente", manuale.scelte(f, vocale=True)[1] == [])
ver("mai piu' di quattro", all(len(S.possibili(f)) <= 4 for v in SI.values() for f in v))
# Un lutto e il lavoro (24/12/2026): la scheda del permesso, e solo quando c'entra il lavoro di chi scrive.
for f in ("è morto mio nonno ieri e lunedì dovrei lavorare, quanti giorni mi spettano?", "è venuta a mancare mia zia, mi pagano i giorni per il funerale?", "ho perso mia madre, quanti giorni di permesso ho?",
          "ieri se n'è andata mia nonna, posso stare a casa dal lavoro?", "funerale di mio suocero giovedì, devo prendere le ferie?"):
    ver(f"il permesso per lutto: {f[:45]!r}", S.schede(f)[:1] == [S.PER_LUTTO], S.schede(f))
for f in ("è morto il mio cane ieri, posso stare a casa dal lavoro?", "mio zio è morto sul lavoro, che diritti ha la famiglia?", "è morto il papà di un mio collega, scrivo un messaggio?", "è morto mio padre e non riesco a smettere di piangere",
          "mia madre è andata in ferie, quanti giorni ho per innaffiare?", "ho perso il treno per andare al lavoro, che faccio?", "mio nonno prende la pensione, quanti giorni mi mancano?",
          "mio padre ci ha lasciato la casa al mare, quanti giorni ho di ferie per sistemarla?", "è morto il telefono di mia nonna, devo lavorare lunedì, chi lo aggiusta?"):
    ver(f"qui il permesso non c'entra: {f[:45]!r}", S.PER_LUTTO not in S.schede(f), S.schede(f))
ver("un discorso diverso non le apre", not any(S.possibili(f) for f in ("che tempo fa domani?", "come si fa la carbonara?", "ho litigato con mia sorella", "quanti giorni mancano a pasqua?", "", None)))

# ---------------------------------------------------------------- la domanda dopo, e una scheda piu' precisa
prima = [{"role": "user", "content": "ho comprato un frullatore online ma fa troppo rumore, posso renderlo?"}, {"role": "assistant", "content": "Sì, entro 14 giorni."}]
ver("«e chi paga la spedizione?» resta sul discorso", S.RIPENSARCI in [v["nome"] for x in manuale.scelte("e chi paga la spedizione?", prima) for v in [y[1] if isinstance(y, tuple) else y for y in x]])
ver("una scheda piu' precisa va prima", [v["nome"] for v in manuale.scelte("ho comprato un materasso online e non mi trovo bene, posso renderlo?")[0]][:1] != [], [v["nome"] for v in manuale.scelte("ho comprato un materasso online e non mi trovo bene, posso renderlo?")[0]])

inizio = time.perf_counter()
for lunga in ("ho comprato online " * 27, "a" * 499, "non si " * 70, ("ordinato " + "x " * 120) * 2, "consegnato " * 45, "il pacco è arrivato " * 24):
    S.schede(lunga), S.possibili(lunga)
ver("resta veloce anche su un testo strano", time.perf_counter() - inizio < 1.0, round(time.perf_counter() - inizio, 2))

print("QUALCOSA NON VA" if male else "TUTTO OK")
sys.exit(1 if male else 0)
