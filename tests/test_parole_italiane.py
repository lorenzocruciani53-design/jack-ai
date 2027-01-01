"""Rime, anagrammi e parole con certe lettere (app/parole_italiane.py): ogni parola proposta viene ricontrollata qui, lettera per lettera."""
import os, re, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import parole_italiane as P

male = 0
def chk(nome, va, d=""):
    global male
    if not va:
        male += 1; print("FAIL", nome, str(d)[:200])
def parole(r):
    return re.split(r", |: ", r.split("**")[1]) if "**" in r else []

for q, ci, non in (("cosa fa rima con cuore?", "amore", "cuore"), ("rima con mamma", "fiamma", "mamma"), ("rime con tavolo", "diavolo", "figliolo"), ("parole che fanno rima con gatto", "matto", "gatto"), ("rima con felice", "radice", "calice"),
                   ("rime con città", "verità", "città"), ("anagramma di roma", "ramo", "roma"), ("anagrammi di teatro", "attore", "teatro"), ("parole che iniziano con zu", "zucca", "pazzo"), ("parola di 5 lettere che finisce in ola", "isola", "parola"),
                   ("c_v_llo", "cavallo", "cervello"), ("cruciverba p...a", "pizza", "panda a"), ("parole palindrome", "radar", "cane")):
    p = parole(P.risposta(q)); chk(q, ci in p and non not in p, p)
for w in parole(P.risposta("30 parole di 7 lettere che iniziano con p e finiscono con a")):
    chk("forma", len(w) == 7 and w[0] == "p" and w[-1] in "aà", w)
chk("quante ne chiede", len(parole(P.risposta("10 rime con amore"))) == 10 and len(parole(P.risposta("cinque parole che iniziano con q"))) == 5)
chk("nessun anagramma: lo dice", P.risposta("anagramma di calendario").startswith("Nessuna parola"))
r = P.risposta("che parole posso fare con le lettere r t a o m e")
chk("con le lettere", "amore" in r and all(not set(w) - set("rtaome") for riga in r.split("\n")[2:] for w in riga.split(": ")[1].split(", ")), r)
for q in ("parole d'amore", "una poesia che fa rima con cuore", "rime per bambini", "parole inglesi che iniziano con th", "ciao... come va", "s.p.a.", "www.libero.it", "c*volo", "ok?", "parole che finiscono bene", "parole che iniziano con la a per bambini",
          "che parole usare con un amico triste", "b-a-c-i", "a.c.m.e", "nomi che iniziano con la m"):
    chk("tace: " + q, not P.risposta(q), P.risposta(q))
a = time.perf_counter()
for roba in (None, 7, "", "rima con " + "a" * 20, "parole con le lettere " + "aeiouaeiouae", "_" * 15, "a_" * 7, "parole " + "che iniziano con a " * 5, "anagramma di " + "aeiostrnlcmd"):
    P.risposta(roba)
chk("svelto", time.perf_counter() - a < 2, time.perf_counter() - a)
t, _ = P._testo()
chk("niente parolacce", not re.search(r"\n(?:cazz[oi]|merda|stronzo|puttana|culo|figa)\d*\n", t))
print("FAIL" if male else "tutto ok"); sys.exit(bool(male))
