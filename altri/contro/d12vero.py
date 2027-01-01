"""Difetto 12a: «Download … to get started» nel browser vero. Nessun file viene scaricato: davanti al pulsante giusto l'utente si ferma."""
from vero import *
STILE = '<style nonce="x">body{margin:40px;font:16px/1.6 Arial}a{margin-right:18px}</style>'
def html(titolo, corpo): return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{titolo}</title>{STILE}</head><body>{corpo}</body></html>'
SOPRA = '<p><a href="/x1">Features</a> <a href="/x2">Support</a> <a href="/x3">Blog</a> '
def coppia(k, scritta):
    PAGINE[f"{k}.html"] = html("Verdolini Chat", SOPRA + f'<a href="/{k}b.html">Download</a></p><h1>Talk with everyone</h1>')
    PAGINE[f"{k}b.html"] = html("Get the app · Verdolini Chat", SOPRA + f'</p><h1>Verdolini Chat for your computer</h1><p>{scritta}</p><p><a href="/VerdoliniSetup.exe">Download for Windows</a></p>')
coppia("p1", "Download the app and start chatting with your friends.")
coppia("p2", "Il download partirà quando premi il pulsante.")
coppia("p3", "Free for everyone.")
async def ferma(u, a): u.fermo = True
async def main():
    for k in sys.argv[1:] or ("p1", "p2", "p3"):
        u, fine, chieste = await una_guida(f"{k}.html", G.Richiesta("guida", "scaricare Verdolini Chat", se_aperta=True), tempo=30, gesti={"Clicca «Download for Windows»": ferma})
        dico(k, u, fine, chieste); [print("     ", x) for x in u.passi if x[0] == "passo"]
asyncio.run(main())
