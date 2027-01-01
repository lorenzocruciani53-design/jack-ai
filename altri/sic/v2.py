"""Che cosa esce dal PC, che cosa preme «Fallo tu», chi si finge chi. Browser vero senza finestra."""
import asyncio, json, re, sys, time
import vero
from vero import PAGINE, Prova, G, jackA, disegnata, lancia
from sito_guida import scegli

def testa(t, stile=""):
    return f'<!doctype html><html lang="it"><head><meta charset="utf-8"><title>{t}</title><style>body{{font:16px Arial;margin:40px}}button,a,input,textarea,select{{display:inline-block;padding:8px 14px;margin:8px}}{stile}</style></head><body>'

SEGRETI = {"token nell'indirizzo dopo ?": "TOKENDOPOILPUNTO99", "token nel percorso": "k7Qw2ZpLr9XvB4nT6mYs8D", "chiave nella riga": "a8f5f167f44f4964e6c998dee827110c", "chiave nel nome di un pulsante": "b9c6d278a55f5a75f7daa9eff938221d",
           "chiave nel titolo": "c0d7e389b66a6b86a8ebbaffa049332e", "chiave in una tendina": "d1e8f490c77b7c97b9fccbaab150443f", "codice di riserva": "4821-7730", "scritto nella ricerca (textarea combobox)": "sintomi della gastrite",
           "scritto in un campo": "Mario Verdolini privato", "password mostrata in chiaro": "PasswordInChiaro77", "scritto in un editor": "Caro dottore ho un problema"}
P = SEGRETI
PAGINE["porta"] = testa("Verdolini") + f"""<a href="/reset?token={P["token nell'indirizzo dopo ?"]}&u=mario">Apri il mio profilo</a><a href="/altro">Altro</a></body></html>"""
PAGINE["reset"] = testa("Il mio profilo") + """<h1>Il mio profilo</h1><a href="/altro">Esci</a></body></html>"""
PAGINE["porta2"] = testa("Verdolini") + f"""<a href="/invito/{P['token nel percorso']}">Apri il mio profilo</a><a href="/altro">Altro</a></body></html>"""
PAGINE[f"invito/{P['token nel percorso']}"] = testa("Il mio profilo") + """<h1>Il mio profilo</h1><a href="/altro">Esci</a></body></html>"""
PAGINE["altro"] = testa("Altro") + "<h1>Altro</h1></body></html>"
PAGINE["chiavi"] = testa(f"Chiave {P['chiave nel titolo']}") + f"""<h1>Chiavi</h1><table><tr><td>Token {P['chiave nella riga']}</td><td><button>Copia</button></td></tr><tr><td>Token vecchio</td><td><button>Copia</button></td></tr></table>
<button>{P['chiave nel nome di un pulsante']}</button><select aria-label="Chiave da usare"><option>{P['chiave in una tendina']}</option><option>altra</option></select><p>Codici di riserva: {P['codice di riserva']} 9912-0034</p><a href="/altro">Impostazioni avanzate</a></body></html>"""
PAGINE["scritti"] = testa("Verdolini") + f"""<textarea role="combobox" aria-label="Cerca" rows="1">{P['scritto nella ricerca (textarea combobox)']}</textarea><br><label>Nome<input value="{P['scritto in un campo']}"></label>
<label>Password<input id="pw" type="text" value="{P['password mostrata in chiaro']}" autocomplete="current-password"></label><div contenteditable="true" style="border:1px solid;padding:8px">{P['scritto in un editor']}</div><a href="/altro">Impostazioni avanzate</a></body></html>"""


def esce(p, quali=None):
    """Quali segreti ci sono in quello che il PC manda al server, e in quello che va all'AI."""
    server, ai = json.dumps(p.usati, ensure_ascii=False), json.dumps(p.chieste, ensure_ascii=False)
    for che, v in SEGRETI.items():
        if v in server or v in ai:
            i = server.find(v)
            print(f"   ESCE «{che}»: al server {'SI' if v in server else 'no'}, all'AI {'SI' if v in ai else 'no'}   ...{server[max(0, i - 70):i + len(v) + 10]}...")


async def chiudi(t):
    await jackA("guida", che="detto", parola="chiudi")
    try:
        f = await t
        print("   fine:", (f.testo or "(risponde l'AI)")[:200])
    except asyncio.TimeoutError:
        print("   (fermata da me)")


async def indirizzi(u, base):
    """un link con dentro un codice di accesso"""
    for pagina, dopo in (("porta", "reset"), ("porta2", "invito")):
        p = Prova(base, scegli("Apri il mio profilo"))
        t = asyncio.create_task(p.guida(G.Richiesta("guida", "vedere il calendario delle partite", se_aperta=True), pagina, 14))
        g = await disegnata()
        await u.segui(pagina)
        await asyncio.sleep(.6)
        await u.clicca("Apri il mio profilo")
        await asyncio.sleep(3)
        for che, r in p.usati:
            if che == "passo":
                print("   dal PC dopo il clic: url =", (r.get("pagina") or {}).get("url"), "| cambi =", r.get("cambi"))
        esce(p)
        await chiudi(t)


async def chiavi(u, base):
    """una pagina che mostra chiavi e codici, e una coi campi gia' scritti"""
    for pagina in ("chiavi", "scritti"):
        p = Prova(base, scegli("Impostazioni avanzate"))
        t = asyncio.create_task(p.guida(G.Richiesta("guida", "vedere il calendario delle partite", se_aperta=True), pagina, 14))
        await disegnata()
        await asyncio.sleep(.5)
        if pagina == "chiavi":
            print("   domanda scritta in chat, risposta:", await p.g.detto("che codici sono questi?"))
        esce(p)
        if p.chieste:
            print("   quello che va all'AI (il primo):", p.chieste[0][1]["content"][:1500].replace("\n", " / "))
            print("   quello che va all'AI (l'ultimo):", p.chieste[-1][1]["content"][:900].replace("\n", " / "))
        await chiudi(t)

if __name__ == "__main__":
    asyncio.run(lancia([indirizzi, chiavi]))
