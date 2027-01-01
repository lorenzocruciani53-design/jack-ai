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
print("\nTutto a posto." if not fallite else f"\n{fallite} da guardare")
sys.exit(bool(fallite))
