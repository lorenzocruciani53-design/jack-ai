"""Una cosa che non si vede in un programma che ha la sua casella «Cerca»: la cerca l'app."""
import asyncio

import casa_finta as H  # noqa: I001 - per prima: vuota le chiavi
from casa_finta import fine, ver

from app import cerca_nel_programma as C


def no(cosa, dove="Ludoteca - Catalogo", casella="Cerca un titolo"):
    return (f"Errore: In «{dove}» non c'e' niente con «{cosa}» (i numeri dell'ultimo elenco valgono ancora): il programma ha la sua ricerca: pc_scrivi_testo con «nome» = «{casella}», «testo» = «{cosa}», «sostituisci» e «invio». "
            "Se davanti c'e' un avviso («Continua», «Chiudi», «Non ora»), prima chiudilo.")


def prova(cosa, chiesto="Metti nel catalogo i giochi della lettera", vista="Scritto.\n\nAdesso, finestra «Ludoteca»:\n1. voce di elenco: 14 | Il Mulino Matto | 2 - 2\n2. campo di testo: Cerca un titolo", stato=None, a=None, **k):
    fatti, stato = [], stato if stato is not None else {"chiesto": chiesto, "user_message": chiesto}

    async def usa(n, x):
        fatti.append((n, x))
        stato["testo_scritto"] = x.get("testo")
        return vista
    return asyncio.run(C.fai(stato, "pc_elementi", a or {"cerca": cosa}, no(cosa, **k), usa)), fatti, stato


r, f, s = prova("Il Mulino Matto")
ver(len(f) == 1 and f[0][0] == "pc_scrivi_testo" and f[0][1]["nome"] == "Cerca un titolo" and f[0][1]["testo"] == "Il Mulino Matto" and f[0][1]["sostituisci"] and "Ecco le righe trovate" in r and "14 | Il Mulino Matto" in r,
    "lo scrive l'app nella casella del programma, e mostra le righe", (r, f))
ver("testo_scritto" not in s, "una ricerca non resta come testo da mandare", s)
r2, f2, _ = prova("Il Mulino Matto", stato=s)
ver(not f2 and r2.startswith("Errore"), "la stessa cosa una volta sola", r2)
r, f, _ = prova("La Volpe Smemorata")
ver(len(f) == 1 and "non c'e'" in r[:200], "se non c'e' lo dice", r[:300])
for cosa, chiesto, k in (("Salva", "salva tutto", {}), ("Nuovo", "x", {}), ("Titolo", "metti i giochi", {}), ("Anna Verdolini", "scrivi ad Anna", {"dove": "WhatsApp"}), ("Il Mulino Matto", "x", {"casella": "Titolo"}), ("Il Mulino Matto", "x", {"dove": "Posta in arrivo - Outlook"})):
    r, f, _ = prova(cosa, chiesto, **k)
    ver(not f and r.startswith("Errore"), f"non si cerca «{cosa}» {k or ''}", f)
ver(len(prova("Rossetti", "modifica la scheda di Rossetti")[1]) == 1, "una parola sola, se l'ha scritta l'utente")
ver(not prova("Il Mulino Matto", a={"cerca": "Il Mulino Matto", "serie": 1})[1], "mai dentro una fila di gesti")
ver(prova("Il Mulino Matto", vista="Errore: niente")[0].startswith("Errore: In "), "se non si riesce resta la risposta di prima")
ver(prova("Il Mulino Matto", vista="FERMATO: basta")[0].startswith("FERMATO"), "se l'utente ferma, si ferma")
fine()
