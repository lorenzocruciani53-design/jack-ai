"""I verbi: ogni forma dell'elenco e' stata confrontata con en.wiktionary.org l'1/1/2027 (22.703 forme di 465 verbi). Qui resta l'impronta:
se cambia, una regola ha toccato dei verbi, e vanno ricontrollati prima di scrivere l'impronta nuova. Uso: python tests/test_coniugazioni.py"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import coniugazioni as C  # noqa: E402

male = 0


def chk(nome: str, vero: bool, visto="") -> None:
    global male
    male += not vero
    print("ok  " if vero else "FAIL", nome, "" if vero else str(visto)[:200])


impronta = hashlib.sha256(json.dumps({v: C.forme(v) for v in C.verbi()}, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]
chk("nessuna forma è cambiata da quando i verbi sono stati controllati", impronta == "0c35b57cb474bdf2", impronta)
for domanda, dentro in (("congiuntivo imperfetto di dire", "che io **dicessi**"), ("coniuga andare al passato remoto", "io **andai**"), ("futuro di venire", "io **verrò**"), ("gerundio di riempire", "**riempiendo**"),
                        ("gerundio di dormire", "**dormendo**"), ("participio passato di rompere", "**rotto**"), ("passato remoto di cuocere", "**cossi**"), ("presente di accadere", "**accadono**"),
                        ("passato prossimo di andare", "sono andat"), ("passato prossimo di accadere", "è accadut"), ("congiuntivo presente di essere", "**sia**"), ("imperativo di dire", "**di'**"),
                        ("coniuga parlare", "parlerebbero")):
    chk(domanda, dentro in C.risposta(domanda), C.risposta(domanda))
for domanda in ("presente di accadere", "passato prossimo di accadere"):
    chk(f"{domanda}: «io accado» non esiste", "io " not in C.risposta(domanda), C.risposta(domanda))
for domanda in ("coniuga accadere", "imperativo di potere", "futuro di verdolinare", "il futuro di mio figlio", "presente di natale", "come andrà il futuro", "regalo per il presente", "imperfetto"):
    chk(f"{domanda}: tace", not C.risposta(domanda), C.risposta(domanda))
chk("463 verbi almeno", len(C.verbi()) >= 463, len(C.verbi()))

print("tutto ok" if not male else f"{male} non vanno")
sys.exit(bool(male))
