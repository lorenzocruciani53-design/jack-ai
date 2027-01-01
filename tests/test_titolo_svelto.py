"""Poche parole che sono il titolo di una scheda bastano; quelle che non dicono che cosa si vuole sapere no (manuale._il_titolo)."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
for _n in ("SUPABASE_URL", "SUPABASE_KEY", "GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY", "NVIDIA_API_KEY"):
    os.environ[_n] = ""
from app import manuale  # noqa: E402

fallite = 0
for domanda, atteso in (("pesto", "Pesto"), ("ragù", "Ragù"), ("fascismo", "Fascismo"), ("sono stressato", "Sono stressato"), ("neonato giallo", "Neonato giallo"), ("come si fa l'hummus", "Hummus"),
                        ("la peste", ""), ("whatsapp", ""), ("albero", ""), ("la doccia", ""), ("vitamina", ""), ("olio", ""), ("piatto", ""), ("stipendio", ""), ("perché", ""), ("quanto costa", ""), ("foto cancellate per sbaglio ieri sera dal telefono di mia zia", "")):
    trovate = [v["nome"] for v in manuale._il_titolo(domanda)]
    ok = (trovate and trovate[0].startswith(atteso)) if atteso else not trovate
    if domanda.startswith("come si fa l'hummus"):
        ok = ok or any(v["nome"].startswith("Hummus") for v in manuale._la_stessa(domanda))
    fallite += not ok
    print("ok  " if ok else "FAIL", domanda, trovate)
from app import verita  # noqa: E402
for domanda, si in (("Programmami 3 giorni a Lisbona a fine aprile, budget basso", True), ("Preparami un menu per 3 giorni", True), ("programmami una dieta di 7 giorni", True), ("programmami un promemoria ogni lunedì a Roma", False),
                    ("preparami un menu in pdf e mandalo a Marco", False), ("programma un messaggio per domani", False), ("creami un piano di studio e salvalo nel calendario", False)):
    ok = verita.un_piano_da_scrivere(domanda, verita.cose_chieste(domanda)) is si
    fallite += not ok
    print("ok  " if ok else "FAIL", domanda)
ok = [v["nome"][:7] for v in manuale.scelte("Programmami 3 giorni a Lisbona a fine aprile, budget basso")[0]] == ["Lisbona"]
fallite += not ok
print("ok  " if ok else "FAIL", "l'itinerario della città, anche con mese e budget")
from app import formato  # noqa: E402
q = "Programmami 3 giorni a Lisbona a fine aprile, budget basso"
for nome, avuto, atteso in (
        ("un prezzo a memoria si toglie", formato.senza_prezzi_a_memoria(q, "Palácio da Pena (14 € parco+palazzo) e Regaleira (11 €).", ""), "Palácio da Pena e Regaleira."),
        ("resta il resto della parentesi", formato.senza_prezzi_a_memoria(q, "Torre (riaperta a maggio 2026, biglietto 6 €, si entra a orario)", ""), "Torre (riaperta a maggio 2026, si entra a orario)"),
        ("un prezzo letto resta", formato.senza_prezzi_a_memoria(q, "Torre (15 €)", "La torre costa 15 euro"), "Torre (15 €)"),
        ("fuori dai viaggi non si tocca", formato.senza_prezzi_a_memoria("quanto costa una pizza?", "Una pizza (8 €)", ""), "Una pizza (8 €)")):
    fallite += avuto != atteso
    print("ok  " if avuto == atteso else "FAIL", nome, avuto)
print("\nTutto a posto." if not fallite else f"\n{fallite} da guardare")
sys.exit(bool(fallite))
