"""«giŕ scaduto», «al piů presto»: gli accenti che un'AI scrive storti non finiscono nel documento (app/accenti_rotti.py, 27/12/2026). Uso: python tests/test_accenti_rotti.py"""
import copy
import json
import time

import casa_finta  # noqa: F401 - prima di tutto: niente chiavi vere, niente database vero

from casa_finta import fine, ver

from app import accenti_rotti as A, ai_router

CHIESTO = "Scrivimi una lettera in Word per il Centro Formazione Verdolini: chiedo di rifare i corsi già scaduti."
S = {"richiesta_intera": CHIESTO}
ROTTA = "La presente per richiedere il rifacimento dei corsi giŕ scaduti. Si prega di provvedere al piů presto: č urgente, perciň vi chiamerň lunedě. Č cosě."
BUONA = "La presente per richiedere il rifacimento dei corsi già scaduti. Si prega di provvedere al più presto: è urgente, perciò vi chiamerò lunedì. È così."

# ---- dovunque stia il testo: nelle parti, in un testo solo, nelle parti spedite come testo, nelle caselle di un foglio
for che, a, dove in (("nelle parti", {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "Oggetto", "testo": ROTTA}]}, lambda x: x["sezioni"][0]["testo"]),
                     ("in un testo solo", {"formato": "word", "titolo": "Lettera", "testo": ROTTA}, lambda x: x["testo"]),
                     ("nelle parti spedite come testo", {"formato": "word", "sezioni": json.dumps([{"titolo": "", "testo": ROTTA}], ensure_ascii=False)}, lambda x: json.loads(x["sezioni"])[0]["testo"]),
                     ("nelle caselle di un foglio", {"formato": "excel", "fogli": [{"nome": "Corsi", "righe": [["Corso", "Nota"], ["antincendio", ROTTA]]}]}, lambda x: x["fogli"][0]["righe"][1][1]),
                     ("nel titolo", {"formato": "word", "titolo": ROTTA, "testo": "x"}, lambda x: x["titolo"])):
    prima = copy.deepcopy(a)
    dopo, nota, no = A.pulito(S, a)
    ver(dove(dopo) == BUONA and not nota and not no and a == prima, f"{che}: gli accenti tornano, senza dire niente e senza toccare quello che e' arrivato", dove(dopo))
# ---- quando non si tocca: non e' sicuro che siano accenti storti
for che, s, testo in (("un testo in ceco", S, "Dobrý den, děkuji za zprávu. Přijdu v úterý, těším se."), ("la lettera storta in mezzo a una parola", S, "Kuřecí řízek a čaj, prosím"), ("in croato", S, "Hvala, vidimo se u četvrtak: ključ je kod mene, žao mi je"),
                      ("l'utente scrive in ceco", {"richiesta_intera": "Napiš dopis pro školu, děkuji"}, "Vážený pane, piů"), ("l'utente usa quelle lettere", {"richiesta_intera": "Scrivi a Tomáš Dvořák che arrivo"}, "Ciao, č tardi"),
                      ("un nome con quella lettera in mezzo", S, "Per il signor Kovačič: č tutto pronto"), ("niente di storto", S, BUONA), ("senza richiesta", {}, "già fatto, piů tardi"), ("vuoto", S, "")):
    a = {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "", "testo": testo}]}
    dopo = A.pulito(s, copy.deepcopy(a))[0]
    attesa = a if che != "senza richiesta" else {**a, "sezioni": [{"titolo": "", "testo": "già fatto, più tardi"}]}
    ver(dopo == attesa, f"{che}: {'resta com e' if che != 'senza richiesta' else 'si sistema lo stesso'}", dopo["sezioni"][0]["testo"])
for strano in (None, 7, "testo", [], {}, {"sezioni": None}, {"sezioni": [None, 3, {"testo": None}]}, {"a": {"b": {"c": {"d": {"e": {"f": {"g": {"h": "piů"}}}}}}}}):
    ver(A.pulito(S, strano)[1:] == ("", ""), f"qualunque cosa arrivi ({str(strano)[:30]}): non si rompe")
# ---- e' nella fila di quello che ripulisce un documento prima che nasca
a, nota, no = ai_router._ripulito_prima({"richiesta_intera": CHIESTO, "user_message": CHIESTO, "chiesto": CHIESTO, "messages": []}, {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "", "testo": "Gentile Centro,\n" + ROTTA + "\nCordiali saluti\nNadia Ferri"}]})
ver(not no and BUONA in json.dumps(a, ensure_ascii=False).replace("\\n", "\n") and "ŕ" not in json.dumps(a, ensure_ascii=False), "prima che il documento nasca gli accenti sono a posto", (no, a))
t0 = time.time()
A.pulito(S, {"sezioni": [{"titolo": "", "testo": "piů " * 60000}], "testo": "č" * 100000})
ver(time.time() - t0 < 1.5, "con testi enormi resta svelto", time.time() - t0)
fine()
