"""Perche' «striscia» dopo «scarica» non trova il pulsante, nella copia corretta; e «lunga» nell'originale: quante volte dice vuoto?"""
from base import *
ns_tutto = {"__file__": str(J / "tests/test_guida_pc.py"), "__name__": "base_guida2"}


async def striscia2(u, apri, porta):
    r = await apri("scarica.html")
    x = await passo(u, r, "Per Windows", chi=lambda: u.clicca("Per Windows")) if any(v["n"] == "Per Windows" for v in r["pagina"]["voci"].values()) else None
    dico("scarica", x and {k: v for k, v in x.items() if k != "pagina"})


async def dopo_striscia(u, apri, porta):
    r = await apri("striscia.html")
    dico("voci", {n: (v["n"], v.get("sotto"), v.get("dove")) for n, v in r["pagina"]["voci"].items()})
    dico("lontane", r["pagina"]["lontane"]); dico("davanti", [r["pagina"]["davanti"], r["pagina"]["coperte"]])
    dico("misure", await u.js("[innerWidth, innerHeight, outerWidth, outerHeight, screenX, screenY, document.visibilityState, scrollY, document.readyState, document.querySelector('.b').getBoundingClientRect().top]"))
    await scatta(u, "striscia-dopo")

if __name__ == "__main__":
    corri({"striscia2": striscia2, "dopo_striscia": dopo_striscia})
