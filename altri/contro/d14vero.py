"""14 b) nel browser vero: una pagina che si ricarica da sola ogni 6 secondi, e nessuno davanti. Pazienza accorciata a 12 secondi (nel programma sono 600)."""
from vero import *
import vero
def html(titolo, corpo, testa=""): return f'<!doctype html><html lang="it"><head><meta charset="utf-8"><title>{titolo}</title>{testa}</head><body>{corpo}</body></html>'
C = '<p><a href="/x1">Sport</a> <a href="/x2">Meteo</a> <a href="/x3">Abbonamenti</a> <a href="/x4">Dati personali</a></p><h1>Le notizie di oggi</h1>'
PAGINE["ferma.html"] = html("Il Giornale Verdolini", C)
PAGINE["viva.html"] = html("Il Giornale Verdolini", C, '<meta http-equiv="refresh" content="6">')
G.PAZIENZA, G.SPICCHIO = 12, 4
async def niente(u, a): pass
class Assente(Auto):
    async def fa(self, a, qui): pass
vero.Auto = Assente; globals()["Auto"] = Assente
una_guida.__globals__["Auto"] = Assente
async def main():
    for k in ("ferma", "viva"):
        t = time.time(); u, fine, chieste = await una_guida(f"{k}.html", G.Richiesta("guida", "vedere il meteo", se_aperta=True), tempo=75)
        dico(f"{k} (durata {time.time() - t:.0f} s)", u, fine, chieste); print("   quante volte ha mostrato il passo:", len(u.visti), "· esiti:", [x[1].get("esito") for x in u.passi if x[0] == "passo"][-14:])
asyncio.run(main())
