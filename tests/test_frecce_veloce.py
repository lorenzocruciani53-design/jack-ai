"""Disegno in Paint con le frecce aiutanti e «fai veloce» dalla chat (21/12). Niente mouse vero, niente PC vero.
- quante frecce: dipende dal lavoro; i tratti divisi in fasce e presi a turno (ogni freccia la sua parte);
- «fai veloce»: righe vicine unite per un pennello grosso, molti meno tratti, nessun pezzo perso;
- la cornice: il segno «veloce» e il file delle frecce; il PC risponde a «schermo_veloce»;
- la chat: /api/chat/veloce accelera solo se Jack sta usando un PC."""
import asyncio, json, os, pathlib, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="",
                  NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="", SECRET_KEY="t",
                  JACK_PERSONALE="", JACK_PC_DATI=tempfile.mkdtemp())
from app import ai_router, collegamento_pc, cornice, disegno

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


# --- quante frecce
ver(disegno.quante_frecce(50) == 1, "un lavoro piccolo: una freccia")
ver(1 < disegno.quante_frecce(3000) < disegno.quante_frecce(40000) == 12, "piu' lavoro, piu' frecce (al massimo 12)",
    (disegno.quante_frecce(3000), disegno.quante_frecce(40000)))

# --- a turno: ogni fascia la sua parte, tutti i tratti una volta, il primo resta il primo
tratti = [[0, 10, y] for y in range(0, 400, 2)]
ordine = disegno.a_turno(tratti, 4, 400)
ver(sorted(map(id, (t for _, t in ordine))) == sorted(map(id, tratti)), "nessun tratto perso o doppio")
ver(ordine[0][1] is tratti[0], "il primo tratto resta il primo (controllo del colore)")
ver([z for z, _ in ordine[1:5]] != [0, 0, 0, 0] and {z for z, _ in ordine[:8]} == {0, 1, 2, 3}, "le fasce si alternano",
    [z for z, _ in ordine[:8]])
ver(disegno.a_turno(tratti, 1, 400) == [(0, t) for t in tratti], "una freccia: ordine di sempre")

# --- ingrossa: meno tratti, stessa area coperta
fine = [[10, 50, y] for y in range(1, 100, 2)] + [[60, 90, y] for y in range(1, 100, 2)]
grossi = disegno.ingrossa(fine, 2, 6)
ver(len(grossi) <= len(fine) / 2.9, "col pennello grosso molti meno tratti", (len(fine), len(grossi)))
coperti = {(x, y) for x0, x1, y in fine for x in range(x0, x1 + 1)}
ver(all(any(g[0] <= x <= g[1] and abs(g[2] - y) <= 3 for g in grossi) for x, y in coperti), "nessun pezzo perso")
ver(disegno.ingrossa(fine, 2, 2) == fine, "stesso pennello: uguale")

# --- la cornice: segno «veloce» e file delle frecce
inizio = time.time() - 1
ver(not cornice.veloce_chiesto(inizio), "nessun «veloce» all'inizio")
cornice.veloce()
ver(cornice.veloce_chiesto(inizio) and not cornice.veloce_chiesto(time.time() + 5), "«veloce» chiesto: vale per il lavoro di adesso")
os.environ.pop("JACK_SENZA_CORNICE", None)
cornice.frecce([(10, 20), (30, 40)])
lette = cornice._leggi_frecce()
ver([(x, y) for x, y, _, _ in lette] == [(10, 20), (30, 40)], "le frecce arrivano alla cornice", lette)
ver([c for _, _, c, _ in lette] == list(cornice.COLORI_MANI[:2]), "senza colore: quello della mano col suo numero")
cornice.frecce([{"x": 5, "y": 6, "colore": "#123456", "etichetta": "  Ryanair   voli  "},
                {"x": 7, "y": 8, "colore": "rosso; cattivo", "etichetta": "x" * 80}] + [(1, 1)] * 30)
lette = cornice._leggi_frecce()
ver(lette[0] == (5, 6, "#123456", "Ryanair voli") and lette[1][2] == cornice.COLORI_MANI[1] and len(lette[1][3]) == 24,
    "colore ed etichetta di ogni mano (un colore strano non passa)", lette[:2])
ver(len(lette) == cornice.MAX_FRECCE == 20, "al massimo 20 frecce", len(lette))
cornice._FRECCE.write_text("[[3, 4], [5, 6]]", encoding="utf-8")  # come scrive il Jack di prima
ver(cornice._leggi_frecce() == [(3, 4, cornice.COLORI_MANI[0], ""), (5, 6, cornice.COLORI_MANI[1], "")],
    "la cornice nuova legge anche le frecce del Jack di prima")
from app import squadra
ver(tuple(squadra.COLORI) == tuple(cornice.COLORI_MANI), "stessi colori nel riquadro in chat e sul PC")
d = cornice.Disegni(400, 300, 1.25)
im = d.aiutante("#2ec27e", "Ryanair")
ver(im.size == d.grande_aiutante and im.getpixel((d.punta + 3, d.punta + 8))[:3] != (0, 0, 0)
    and d.aiutante("#2ec27e", "Ryanair") is im, "la freccia colorata con l'etichetta si disegna una volta sola")
cornice.frecce(None)
ver(cornice._leggi_frecce() == [], "a lavoro finito nessuna freccia")
cornice.muove(True)
ver(cornice._MUOVE.exists(), "la cornice sa quando il mouse lo muove Jack")
cornice.muove(False)
ver(not cornice._MUOVE.exists(), "e quando smette")

# --- il PC risponde a «schermo_veloce»
from app import pc_schermo
prima = time.time() - 0.5
ver(pc_schermo.esegui("schermo_veloce", {}) == {"ok": True} and cornice.veloce_chiesto(prima), "il PC accelera")

# --- il server: accelera solo se Jack sta usando un PC
chieste = []


async def chiedi_finto(utente, pc_id, azione, a=None, attesa=60):
    chieste.append((utente, pc_id, azione))
    return {"ok": True}

collegamento_pc.chiedi = chiedi_finto
ver(asyncio.run(ai_router.accelera_schermo("lorenzo")) is False and not chieste, "senza PC in uso: niente")
ai_router._usa_schermo({"username": "lorenzo", "conv_id": "chat1"}, "pc1")
ver(asyncio.run(ai_router.accelera_schermo("lorenzo", "chat2")) is False and not chieste, "scritto in un'altra chat: niente")
ver(asyncio.run(ai_router.accelera_schermo("lorenzo", "chat1")) is True and chieste == [("lorenzo", "pc1", "schermo_veloce")],
    "PC in uso: il PC riceve «veloce»", chieste)
ver("schermo_veloce" in collegamento_pc._SENZA_AVVISO, "nessun avviso per «veloce»")

# --- la chat: «fai veloce» mentre Jack lavora non si accoda
js = (pathlib.Path(__file__).resolve().parents[1] / "static" / "chat-invio.js").read_text(encoding="utf-8")
ver("/api/chat/veloce" in js and "RE_VELOCE" in js, "la chat manda «fai veloce» subito")
import re
regola = re.search(r"const RE_VELOCE = /(.+)/i;", js).group(1).replace("\\s", r"\s")
for frase, si in (("fai veloce", True), ("più veloce!", True), ("sbrigati", True), ("veloce", True), ("Dai, fai presto", True),
                  ("fai veloce una ricerca sui voli", False), ("quanto è veloce un ghepardo?", False)):
    ver(bool(re.match(regola, frase, re.I)) == si, f"«{frase}» {'accelera' if si else 'e un messaggio normale'}")
ver("«fai veloce»" in json.dumps(ai_router.TOOLS_SCHERMO, ensure_ascii=False), "Jack dice all'utente che puo' scrivere «fai veloce»")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
