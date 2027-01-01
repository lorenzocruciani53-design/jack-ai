"""Quanto costa dare la riga anche oltre 80 pulsanti uguali: mille righe con «Modifica» e «Elimina»."""
from vera import *
RIGA = "body{margin:0;font:16px/1.5 Arial;padding:24px}button{padding:10px 18px;font:16px Arial}.riga{display:flex;gap:20px;height:44px;width:620px}.riga b{flex:1}"
for n in (300, 700):
    PAGINE[f"righe{n}.html"] = pagina("Elenco", RIGA, "<h1>Elenco</h1>" + "".join(f'<div class="riga"><b>Contatto {i}</b><button>Modifica</button><button>Elimina</button></div>' for i in range(1, n + 1)), "")


async def costo(u, apri, porta):
    for n in (300, 700):
        await apri(f"righe{n}.html")
        tempi = []
        for _ in range(4):
            t = time.time(); r = await jackA("guida", che="vedi", parole_utili=["contatto"]); tempi.append(round(time.time() - t, 2))
        p = r["pagina"]
        dico(f"{n} righe, {n * 2} pulsanti: secondi per leggere", {"tempi": tempi, "con la riga": sum(1 for v in p["voci"].values() if v.get("g")), "voci": len(p["voci"]), "lontane": len(p["lontane"]), "esempio": list(p["voci"].values())[4], "una lontana": list(p["lontane"].values())[-1:]})


if __name__ == "__main__":
    corri({"costo": costo})
