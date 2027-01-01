"""I verbi irregolari inglesi: confrontati l'1/1/2027 con l'elenco di Wikipedia, 129 su 129. L'impronta avvisa se uno cambia. Uso: python tests/test_verbi_inglesi.py"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import verbi_inglesi as V  # noqa: E402

male = 0


def chk(nome: str, vero: bool, visto="") -> None:
    global male
    male += not vero
    print("ok  " if vero else "FAIL", nome, "" if vero else str(visto)[:200])


impronta = hashlib.sha256(json.dumps({k: v[:2] for k, v in V.VERBI.items()}, sort_keys=True).encode()).hexdigest()[:16]
chk("nessuna forma è cambiata da quando sono state controllate", impronta == "45b712ff633742ac" and len(V.VERBI) == 129, impronta)
for domanda, dentro in (("past simple di go", "**went**"), ("passato di eat in inglese", "**ate**"), ("participio passato di write", "**written**"), ("paradigma di take", "take, took, taken"), ("go al past simple", "**went**"),
                        ("Paradigma del verbo to be?", "was o were"), ("verbo essere in inglese", "you are"), ("coniuga to have", "he has"), ("verbi irregolari inglesi", "| go | went | gone | andare |"), ("past simple di read", "si legge «red»")):
    chk(domanda, dentro in V.risposta(domanda), V.risposta(domanda))
for domanda in ("past simple di play", "paradigma di andare", "participio passato di rompere", "il verbo avere", "to do", "to do list", "passato di come", "il paradigma della scienza", "verbi irregolari", "verbi irregolari francesi",
                "essere in inglese o in italiano", "le forme di pane", "past simple di go e di take", "passato", "be", "coniuga essere"):
    chk(f"{domanda}: tace", not V.risposta(domanda), V.risposta(domanda))

print("tutto ok" if not male else f"{male} non vanno")
sys.exit(bool(male))
