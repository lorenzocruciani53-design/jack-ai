"""«A che ora c'e' Avengers stasera a Milano Bicocca, e quanto costa?»: insieme agli orari giusti l'AI ha fatto disegnare un negozio di palloni, mostrato nella chat e contato fra le foto del piano (AI vera, 30/12/2026).
Un'immagine si fa se qualcuno ha parlato di figure, o nel dubbio («un drago rosso sopra Roma»): mai accanto a una risposta presa dal web o a un lavoro sul PC. Senza AI e senza rete."""
from __future__ import annotations

import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")
import richiesta_intera as I  # noqa: E402
from app import generatore, media, non_chiesto as N, piani  # noqa: E402

fatte = giuste = 0
FOTO, DISEGNI = [], []   # le foto tolte dal piano, e quelle fatte davvero


def ver(ok, che, visto=""):
    global fatte, giuste
    fatte += 1
    giuste += bool(ok)
    if not ok:
        print("FAIL", che, "\n     visto:", str(visto)[:900])


piani.prenota_foto = lambda u, *_a, **_k: FOTO.append(u) or {"modello": "", "nota": "", "crediti": 0}
piani.restituisci_foto = lambda *_a, **_k: None
generatore.genera_immagine = lambda prompt, *_a, **_k: DISEGNI.append(prompt) or ("image/png", b"x")
media.salva_media = lambda *_a, **_k: "/media/prova.png"

FIGURA = ("genera_immagine", {"prompt": "a small shop selling footballs, warm light"})
CINEMA = "a che ora c'è Avengers stasera a Milano Bicocca, e quanto costa?"
TROVATO = "- UCI Verdolini Bicocca: Avengers Doomsday alle 21:20, sala 4, intero 9,90 € (https://cinemaverdolini.test/bicocca)"
GIUSTA = "Stasera **Avengers: Doomsday** al cinema Bicocca c'è alle **21:20**, e il biglietto intero costa **9,90 €**."


def prova(testo, *mosse, prima=(), trovato=TROVATO):
    FOTO.clear(), DISEGNI.clear()
    r, volte = I.in_chat(prima, testo, *mosse, trovato=trovato, poi="Ecco fatto.")
    return r, volte


# ---- la risposta c'e', e accanto un'immagine che nessuno ha chiesto: resta la risposta
r, volte = prova(CINEMA, [("ricerca_web", {"query": "Avengers UCI Bicocca stasera orari"})], (GIUSTA, [FIGURA]))
ver("21:20" in r["reply"] and "9,90" in r["reply"], "la risposta scritta accanto all'immagine e' quella buona", r["reply"])
ver(not DISEGNI and not FOTO and not r.get("media"), "niente disegno, e la foto del piano resta sua", (DISEGNI, FOTO, r.get("media")))
ver(not any("Nessuna immagine creata" in str(m.get("content")) for v in volte for m in v), "senza un giro in piu'", volte[-1][-1])

# ---- la chiama da sola, senza dire niente: non parte, e l'AI risponde a parole
r, volte = prova(CINEMA, [("ricerca_web", {"query": "Avengers UCI Bicocca stasera orari"})], [FIGURA], GIUSTA)
ver(not DISEGNI and not FOTO and "21:20" in r["reply"], "da sola non parte", (DISEGNI, FOTO, r["reply"]))
ver(any("Nessuna immagine creata" in str(m.get("content")) for v in volte for m in v), "e l'AI sa perche'", volte[-1][-1])
ver("immagin" not in r["reply"].lower(), "a chi ha chiesto non se ne parla", r["reply"])

# ---- quando qualcuno ha parlato di figure, o potrebbe volerne una, si disegna come prima
CHI_LA_VUOLE = ("disegnami un drago rosso sopra Roma", "un drago rosso sopra Roma, al tramonto", "fammi un logo per la pizzeria Verdolini", "mi serve una locandina per la festa di sabato", "crea un'immagine di un cane che corre", "un gatto astronauta in stile fumetto",
                "draw a red dragon over Rome", "dibuja un perro en la playa", "zeichne eine Katze im Weltall", "com'è fatto un ornitorinco?", "mostrami una casa sull'albero", "fammi vedere un tramonto sul mare", "preparami una presentazione sui vulcani",
                "scrivi una favola su un drago e illustrala", "voglio uno sfondo per il telefono con le montagne")
for chiesto in CHI_LA_VUOLE:
    ver(not N.immagine_di_troppo({"chiesto": chiesto, "user_message": chiesto, "messages": [], "nomi_attivi": {"ricerca_web", "genera_immagine"}}), f"«{chiesto}»: si disegna")
r, _ = prova("disegnami un drago rosso sopra Roma", [FIGURA], "Ecco il tuo drago.", trovato="")
ver(len(DISEGNI) == 1 and len(FOTO) == 1, "e parte davvero, contando una foto", (DISEGNI, FOTO, r["reply"]))
r, _ = prova("e adesso sopra Napoli, di notte", [FIGURA], "Ecco il drago su Napoli.", prima=[{"role": "user", "content": "disegnami un drago rosso sopra Roma"}, {"role": "assistant", "content": "Ecco il tuo drago."}], trovato="")
ver(len(DISEGNI) == 1, "anche alla seconda richiesta, che di figure non parla piu'", (DISEGNI, r["reply"]))

# ---- e chi chiede un dato, o un lavoro sul PC, no
CHI_NO = ("che tempo fa domani a Lecce?", "quanto costa il treno da Bari a Roma domani mattina?", CINEMA, "trovami una palestra con piscina a Verona", "a che ora apre la farmacia centrale di Lecce?", "what time does the British Museum open tomorrow?",
          "quando gioca il Napoli la prossima partita?", "mi scade la patente, quanto costa rinnovarla?")
for chiesto in CHI_NO:
    ver(N.immagine_di_troppo({"chiesto": chiesto, "user_message": chiesto, "messages": [], "nomi_attivi": {"ricerca_web", "genera_immagine"}, "letto_web": True}), f"«{chiesto}»: niente disegni")
for altro in ({"con_foto": True}, {"con_allegati": True}, {"detti_prima": [("user", "fammi un logo"), ("assistant", "Ecco il logo.")]}):
    ver(not N.immagine_di_troppo({"chiesto": CINEMA, "user_message": CINEMA, "messages": [], "letto_web": True, **altro}), f"con {next(iter(altro))} nel dubbio si disegna")
ver(N.immagine_di_troppo({"chiesto": "riordina i download", "user_message": "riordina i download", "messages": [], "sul_pc": True}), "un lavoro sul PC non ne vuole")

# ---- le due cose insieme: solo se la risposta e' davvero una risposta
stato = {"chiesto": CINEMA, "user_message": CINEMA, "messages": [], "letto_web": True}


def msg(testo, *nomi):
    return {"role": "assistant", "content": testo, "tool_calls": [{"id": str(i), "type": "function", "function": {"name": n, "arguments": "{}"}} for i, n in enumerate(nomi)]}


ver(N.solo_figure(stato, msg(GIUSTA, "genera_immagine")) and N.solo_figure(stato, msg(GIUSTA, "genera_immagine", "genera_video")), "risposta e figura")
ver(not N.solo_figure(stato, msg("Cerco.", "genera_immagine")), "«Cerco.» non e' una risposta")
ver(not N.solo_figure(stato, msg(GIUSTA, "genera_immagine", "ricerca_web")), "se cerca ancora, cerca")
ver(not N.solo_figure(stato, msg(GIUSTA)) and not N.solo_figure(stato, {"role": "assistant", "content": None}), "senza chiamate, o senza testo, niente")

# ---- «ristoranti pesce Lecce»: senza articoli non si capiva in che lingua era, e un disegno s'e' preso il posto dell'elenco (computer vero, 31/12/2026)
CORTA = "ristoranti pesce Lecce"
ELENCO = "Ecco dove mangiare pesce a Lecce:\n" + "\n".join(f"- **Osteria Verdolini {n}**, via del Porto {n}, 0832 0000{n}: pesce del giorno, chiuso il lunedì." for n in range(10, 18))
PIATTO = ("genera_immagine", {"prompt": "a plate of fresh fish, restaurant by the sea"})
r, volte = prova(CORTA, (ELENCO, [PIATTO]), "Ho elencato una ventina di ristoranti con indirizzo e telefono.", trovato=ELENCO)
ver("Osteria Verdolini 17" in r["reply"] and not DISEGNI and not FOTO, "in chat resta l'elenco, e niente disegno", (DISEGNI, FOTO, r["reply"][:300]))
r, volte = I.jack(I.Sito(), CORTA, [("ricerca_web", {"query": CORTA})], (ELENCO, [PIATTO]), "Ho elencato una ventina di ristoranti con indirizzo e telefono.")
ver("Osteria Verdolini 17" in r["reply"], "in Jack Code anche", r["reply"][:300])

print(f"{giuste}/{fatte}")
sys.exit(giuste != fatte)
