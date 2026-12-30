"""I link ai video: YouTube si guarda, TikTok si legge dalle pagine fatte per gli altri siti, e quello che non si e' visto si dice."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="k", GOOGLE_API_KEY="", GROQ_API_KEY="", OPENROUTER_API_KEY="")
import asyncio, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import httpx
from app import config, link_video as lv, webpage

falliti = 0


def ver(cond, nome, extra=""):
    global falliti
    falliti += not cond
    print(("OK   " if cond else "FAIL ") + nome + (f"  {extra}" if not cond else ""))


ID = "jNQXAC9IVRw"
buoni = [f"https://www.youtube.com/watch?v={ID}&t=3", f"https://youtu.be/{ID}?si=x", f"https://m.youtube.com/shorts/{ID}", f"https://www.youtube.com/live/{ID}"]
ver(all(lv.youtube(u) == ID for u in buoni), "i link di YouTube si riconoscono tutti")
ver(not any(lv.youtube(u) for u in ("https://www.youtube.com/@canale", f"https://finto.com/watch?v={ID}", f"https://youtube.com.finto.it/watch?v={ID}", "https://youtu.be/", "https://www.youtube.com/watch?v=../../x")), "canali e siti finti no")

config.GOOGLE_API_KEY = "finta"
chieste, stati = [], []


def google(r):
    chieste.append((str(r.url), json.loads(r.content)))
    s = stati.pop(0) if stati else 200
    return httpx.Response(s, json={"candidates": [{"content": {"parts": [{"text": "pensieri", "thought": True}, {"text": "Un ragazzo davanti agli elefanti."}]}}]} if s == 200 else {})


lv.TRASPORTO = httpx.MockTransport(google)
stato = {"id": "107955", "uniqueId": "nina.prova", "nickname": "Nina", "signature": "Ricette", "followerCount": 1200, "followingCount": 2, "heartCount": 9}
VID = "7724477482014887199"
pagina = '<script id="__FRONTITY_CONNECT_STATE__" type="application/json">' + json.dumps({"source": {"data": {"/embed/@nina.prova": {
    "userInfo": stato, "videoList": [{"id": VID, "desc": "La torta di mele", "coverUrl": "https://p16-common-sign.tiktokcdn-eu.com/a.jpg", "playCount": 451}]}}}}) + "</script>"
viste = []


def fuori(r):
    u = str(r.url); viste.append(u)
    if r.url.host == "vm.tiktok.com":
        return httpx.Response(302, headers={"location": f"https://www.tiktok.com/@nina.prova/video/{VID}?x=1"} if "buono" in u else {"location": "https://finto.it/@a/video/123456789"})
    if "/embed/@nina.prova" in u:
        return httpx.Response(200, text=pagina)
    if "tiktok.com/oembed" in u:
        return httpx.Response(200, json={"title": "La torta di mele #dolci", "author_name": "Nina", "thumbnail_url": "https://p16-common-sign.tiktokcdn-eu.com/a.jpg"})
    if "tiktokcdn" in u:
        return httpx.Response(200, content=b"\xff\xd8foto", headers={"content-type": "image/jpeg"})
    if "youtube.com/oembed" in u:
        return httpx.Response(200, json={"title": "Me at the zoo", "author_name": "jawed"})
    return httpx.Response(404)


webpage._cliente = lambda attesa, massimo=0: httpx.AsyncClient(transport=httpx.MockTransport(fuori))
webpage._host_consentito = lambda url: None
leggi = lambda u: asyncio.run(webpage.leggi_pagina(u))

t = leggi(buoni[0])
ver("Me at the zoo" in t and "GUARDATO" in t and "elefanti" in t and "pensieri" not in t and "non posso guardare" not in t, "YouTube: titolo e quello che si vede", t)
parti = chieste[0][1]["contents"][0]["parts"]
ver(parti[0]["file_data"]["file_uri"].endswith("watch?v=" + ID) and parti[0]["video_metadata"]["end_offset"] == "900s", "parte solo il link pulito, fino a 15 minuti")
leggi(buoni[1])
ver(len(chieste) == 1, "lo stesso video non si guarda due volte")
lv._VISTI.clear(); stati[:] = [503]
ver("elefanti" in leggi(buoni[0]) and len(chieste) == 3 and chieste[1][0] != chieste[2][0], "il primo occupato: risponde l'altro")
lv._VISTI.clear(); stati[:] = [403]
t = leggi(buoni[0])
ver("GUARDATO" not in t and "Me at the zoo" in t and "non posso guardare" in t, "video privato: titolo, e dice che non l'ha visto", t)
stati.clear()

t = leggi("https://www.tiktok.com/@nina.prova")
ver("Ricette" in t and "1200" in t and "La torta di mele" in t and "non li hai guardati" in t, "profilo TikTok: chi e', e i video recenti", t)
for u, che in ((f"https://www.tiktok.com/@nina.prova/video/{VID}", "questo video"), (f"https://www.tiktok.com/@nina.prova/photo/{VID}", "queste foto"), ("https://vm.tiktok.com/buono/", "questo video")):
    t = leggi(u)
    ver("La torta di mele #dolci" in t and "copertina: Un ragazzo" in t and f"NON hai visto {che}" in t and "451" in t, f"TikTok {u[22:40]}: descrizione, copertina e cosa manca", t)
viste.clear()
try:
    leggi("https://vm.tiktok.com/cattivo/")
except webpage.LetturaLinkError:
    pass
ver(not any("finto.it" in u for u in viste), "un link corto che esce da TikTok non si segue", viste)
ver(asyncio.run(lv._copertina("https://finto.it/a.jpg", "9")) == "" == asyncio.run(lv._copertina("https://tiktokcdn.com.finto.it/a.jpg", "8")), "copertine solo da TikTok")
config.GOOGLE_API_KEY = ""; lv._VISTI.clear()
t = leggi(f"https://www.tiktok.com/@nina.prova/video/{VID}")
ver("La torta di mele" in t and "nella copertina:" not in t, "senza la chiave resta la descrizione")
print("TUTTO OK" if not falliti else f"{falliti} FALLITI"); sys.exit(bool(falliti))
