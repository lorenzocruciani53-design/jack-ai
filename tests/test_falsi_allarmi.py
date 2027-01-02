"""Quello che il programma fa senza AI (fogli, sorteggi, conti, timer) non parte da solo: si prova su tutte le frasi delle schede e delle domande (31/12/2026).

«Pesce fresco: come si riconosce, quanto dura» diventava un sorteggio, «un regalo per la nonna, le piacciono i cruciverba» un cruciverba."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="")
os.environ.setdefault("SECRET_KEY", "t")
import json, pathlib, re, sys
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
from app import animali, compiti_svelti, comuni, cose_fisse, frasario, indovinelli, parole_italiane, santi, si_sa, sole_e_luna, verbi_inglesi
from app import a_caso, codice_fiscale, coniugazioni, cucina, feste_e_giorni, formule_svelte, giochi, luoghi, misure_svelte, soldi_svelti, turni, conti_di_scuola, conti_esatti, da_stampare, dubbi_di_italiano, lettere_e_parole, pronte, risposte_svelte, timer_detto

from datetime import datetime
from zoneinfo import ZoneInfo
ORA = datetime(2027, 1, 1, 9, 20, tzinfo=ZoneInfo("Europe/Rome"))
GIUSTE = {"19 marzo è festa?", "il 2 novembre si lavora?", "il 4 ottobre si lavora", "il 6 gennaio è festa?", "metti un timer di 10 minuti", "quando torna l'ora solare", "quando è Pasquetta nel 2027", "quando è carnevale 2027", "quando è pasqua nel 2027",
          "logaritmo in base 2 di 8", "numero antiviolenza", "numero dei pompieri", "numero dell'ambulanza", "seno di 30 gradi",
          "arancie o arance", "ciliege o ciliegie si scrive", "il plurale di camicia?", "nessun altro con l'apostrofo o senza", "nessun altro o nessun'altro", "plurale di dialogo", "plurale di osso", "plurale di psicologo", "senti quanto sale metto nell'acqua per mezzo chilo di pasta", "plurale di spiaggia", "plurale di uovo",
          "si scrive qual è o qual'è con l'apostrofo", "un amico o un'amico con l'apostrofo",
          "180 statico quanto è ventilato", "Quanta pasta a testa", "capitale degli stati uniti", "capitale del brasile", "capitale del canada", "capitale del marocco", "capitale dell'australia?", "capitale dell'olanda", "capitale della nigeria", "capitale della nuova zelanda", "capitale della turchia", "qual è la capitale dell'australia", "che percentuale è 12 su 80", "quanta idropittura compro per 60 metri quadri", "quanta pasta per 20 persone", "quanta pasta per 4", "quanta pasta per 7 persone", "quanto deve cuocere un uovo sodo",
          "come si scrive ventitré", "dieci alla nona", "media di 7 8 6 9 e 5", "piede di 25 cm che numero di scarpe porto", "ponti 2027", "il 1492 in che secolo è", "il Quattrocento che secolo è", "in che secolo è il 1492", "quando è il black friday 2027", "quando è la festa della mamma", "quanti giorni passano tra il 3 marzo e il 25 aprile", "se avrei o se avessi"}
frasi = set()
for f in [*RADICE.glob("scripts/**/*.json"), *RADICE.glob("app/manuale_dati/*.json")]:
    for x in re.findall(r'"((?:[^"\\]|\\.){8,600})"', f.read_text(encoding="utf-8", errors="replace")):
        try:
            frasi.add(json.loads(f'"{x}"'))
        except ValueError:
            pass
GIUSTE |= {"dividi 1250 euro in 3 parti uguali"} | set((RADICE / "tests" / "giuste_senza_ai.txt").read_text(encoding="utf-8").splitlines())   # rilette una per una l'1/1/2027
_QUALE, _QUANTE = map(int, os.environ.get("PARTE", "1/1").split("/"))   # PARTE=1/4, 2/4…: le stesse frasi divise fra piu' programmi, sul PC; senza, tutte
prese = [(m.__name__, x[:120]) for x in sorted(frasi - GIUSTE)[_QUALE - 1::_QUANTE] for m, g in ((da_stampare, da_stampare.chiesto), (a_caso, a_caso.risposta), (conti_esatti, conti_esatti.risposta), (codice_fiscale, codice_fiscale.risposta), (timer_detto, timer_detto.chiesto), (lettere_e_parole, lettere_e_parole.risposta), (risposte_svelte, lambda x: risposte_svelte.risposta(x, ORA)), (conti_di_scuola, conti_di_scuola.risposta), (dubbi_di_italiano, dubbi_di_italiano.risposta), (cucina, cucina.risposta), (luoghi, luoghi.risposta), (formule_svelte, formule_svelte.risposta), (misure_svelte, misure_svelte.risposta), (soldi_svelti, lambda x: soldi_svelti.risposta(x, ORA.date())), (coniugazioni, coniugazioni.risposta), (giochi, giochi.risposta), (feste_e_giorni, lambda x: feste_e_giorni.risposta(x, ORA.date())), (turni, lambda x: turni.risposta(x, ORA.date())), (santi, lambda x: santi.risposta(x, ORA)), (sole_e_luna, lambda x: sole_e_luna.risposta(x, ORA)), *((m, m.risposta) for m in (parole_italiane, si_sa, comuni, verbi_inglesi, frasario, cose_fisse, indovinelli, animali, compiti_svelti)), (pronte, lambda x: pronte._PRIMA.match(x) and pronte.risposta(x, ORA))) if g(x)]
bene = len(frasi) > 20_000 and not prese
print(("OK  " if bene else "FAIL"), f"nessun falso allarme su {len(frasi)} frasi", prese[:60] or "")
print("\ntutto ok" if bene else "\nCI SONO ERRORI")
sys.exit(0 if bene else 1)
