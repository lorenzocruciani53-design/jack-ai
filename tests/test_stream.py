import json
import sys
import time

import httpx

B = "http://127.0.0.1:8131"
ok = True


def chk(n, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


# I due server finti (OpenRouter finto e Jack collegato a lui) partono da soli se non sono gia' accesi.
import atexit
import pathlib
import subprocess

_CARTELLA = pathlib.Path(__file__).resolve().parent
_accesi = []


def _risponde(url):
    try:
        return httpx.get(url, timeout=1).status_code < 500
    except httpx.HTTPError:
        return False


for _script, _url in (("fake_or.py", "http://127.0.0.1:8130/log"), ("server_stream.py", B + "/login")):
    if not _risponde(_url):
        _accesi.append(subprocess.Popen([sys.executable, str(_CARTELLA / _script)], stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL))
        for _ in range(120):
            if _risponde(_url):
                break
            time.sleep(0.25)
        else:
            sys.exit(f"{_script} non parte")
atexit.register(lambda: [p.terminate() for p in _accesi])

c = httpx.Client(base_url=B, timeout=30, follow_redirects=False)
r = c.post("/login", data={"username": "lorenzo.cruciani", "password": "testpass"})
assert r.status_code in (200, 303), r.status_code


def stream(msg, conv="", **extra):
    ev = []
    with c.stream("POST", "/api/chat", data={"message": msg, "conversation_id": conv, "stream": "1", **extra}) as r:
        ct = r.headers.get("content-type", "")
        for riga in r.iter_lines():
            if riga.startswith("data:"):
                ev.append(json.loads(riga[5:]))
    return ct, ev


ct, ev = stream("ciao")
chk("content-type SSE", ct.startswith("text/event-stream"), ct)
testi = [e["d"] for e in ev if e["t"] == "testo"]
chk("testo a pezzi (>1)", len(testi) > 1, str(ev))
fine = ev[-1]
chk("ultimo evento = fine ok", fine["t"] == "fine" and fine["d"]["status"] == 200)
# (lo spazio in fondo, che l'AI finta manda, la risposta finita non ce l'ha: formato.uniforma)
chk("testo ricomposto == reply", "".join(testi).rstrip() == fine["d"]["corpo"]["reply"] == "Ciao, **mondo**!", fine["d"]["corpo"]["reply"])
conv = fine["d"]["corpo"]["conversation_id"]
chk("titolo generato e NON mescolato al testo", fine["d"]["corpo"].get("title") == "Saluto di prova" and "Saluto" not in "".join(testi))
m = c.get(f"/api/conversations/{conv}/messages").json()["messages"]
chk("salvata in archivio (2 messaggi)", [x["role"] for x in m] == ["user", "assistant"] and m[1]["content"] == "Ciao, **mondo**!", str(m))

# strumento: testo prima, reset, stato, poi risposta finale
ct, ev = stream("ricorda che amo il tè", conv)
tipi = [e["t"] for e in ev]
chk("eventi: testo, reset, stato, testo, fine", "reset" in tipi and "stato" in tipi and tipi[-1] == "fine", str(tipi))
chk("reset prima dello stato", tipi.index("reset") < tipi.index("stato"))
dopo = "".join(e["d"] for e in ev[tipi.index("stato"):] if e["t"] == "testo")
chk("risposta dopo lo strumento", dopo == "Fatto, ho salvato." == ev[-1]["d"]["corpo"]["reply"], dopo)
mem = c.get("/api/memoria").json()
chk("lo strumento ha davvero salvato (argomenti ricomposti)", "tè" in json.dumps(mem, ensure_ascii=False), str(mem))

# errore 429 -> evento fine con status 502 e messaggio chiaro
ct, ev = stream("errore429 ora", conv)
chk("errore: fine con 502 e messaggio", ev[-1]["t"] == "fine" and ev[-1]["d"]["status"] == 502 and "richiesto" in ev[-1]["d"]["corpo"]["error"], str(ev[-1]))

# errore a meta' flusso
ct, ev = stream("midstream prova", conv)
chk("errore a meta' flusso gestito", ev[-1]["t"] == "fine" and ev[-1]["d"]["status"] == 502, str(ev[-1]))

# non in streaming: invariato
r = c.post("/api/chat", data={"message": "ciao normale", "conversation_id": conv})
chk("senza stream: JSON classico", r.status_code == 200 and r.json()["reply"] == "risposta non in streaming", r.text)

# Stop: il pulsante ferma il lavoro (chiudere l'app non basta: la risposta va avanti).
n0 = len(c.get(f"/api/conversations/{conv}/messages").json()["messages"])
with c.stream("POST", "/api/chat", data={"message": "lento per favore", "conversation_id": conv, "stream": "1", "id_invio": "prova-stop"}) as r:
    visti = 0
    for riga in r.iter_lines():
        if riga.startswith("data:") and '"testo"' in riga:
            visti += 1
        if visti >= 5:
            break
    httpx.post(B + "/api/chat/ferma", json={"id": "prova-stop"}, cookies=c.cookies)
time.sleep(1.5)
m = c.get(f"/api/conversations/{conv}/messages").json()["messages"]
chk("Stop: salvati utente + risposta parziale", len(m) == n0 + 2 and m[-1]["role"] == "assistant" and "parola0" in m[-1]["content"] and "interrotta" in m[-1]["content"], str(m[-2:]))
chk("Stop: la risposta non e' completa", "parola59" not in m[-1]["content"])

# Stop premuto da un ALTRO dispositivo (per chat): chi aspettava la risposta riceve la fine e non resta su
# «Sto pensando» per sempre (simulazione 21/12 con 120 utenti: il PC restava fermo all'infinito).
import threading
fine_altrove = {}
def _aspetta():
    t0 = time.time()
    with c.stream("POST", "/api/chat", data={"message": "lento per favore", "conversation_id": conv, "stream": "1",
                                             "id_invio": "prova-stop-altrove"}, timeout=40) as r:
        for riga in r.iter_lines():
            if riga.startswith("data:") and '"fine"' in riga:
                fine_altrove.update(json.loads(riga[5:])["d"], secondi=time.time() - t0)
                return
th = threading.Thread(target=_aspetta)
th.start()
time.sleep(1.0)
httpx.post(B + "/api/chat/ferma", json={"conv_id": conv}, cookies=c.cookies)  # l'altro dispositivo: solo la chat
th.join(25)
chk("Stop da un altro dispositivo: chi aspettava riceve la fine", fine_altrove.get("corpo", {}).get("fermato") is True
    and fine_altrove.get("secondi", 99) < 10, str(fine_altrove)[:200])
chk("e la chat si riapre con la parte gia' scritta", fine_altrove.get("corpo", {}).get("salvato") is True, str(fine_altrove)[:200])

ct, ev = stream("fai il conto", conv)
chk("calcola via Jack", "TOOL:12*12+sqrt(16) = 148" == ev[-1]["d"]["corpo"]["reply"], ev[-1]["d"]["corpo"]["reply"])
ct, ev = stream("che ora e data e' a Tokyo", conv)
chk("data_ora via Jack", "Asia/Tokyo" in ev[-1]["d"]["corpo"]["reply"] and "ore " in ev[-1]["d"]["corpo"]["reply"], ev[-1]["d"]["corpo"]["reply"])
ct, ev = stream("che meteo fa", conv)
chk("meteo senza rete: messaggio chiaro, nessun crash", ev[-1]["d"]["status"] == 200 and "TOOL:" in ev[-1]["d"]["corpo"]["reply"], str(ev[-1])[:200])

# ripiego su un altro modello
def modelli(): return [x["model"] for x in httpx.get("http://127.0.0.1:8130/log").json() if x["stream"]]
httpx.get("http://127.0.0.1:8130/log/reset")
ct, ev = stream("ratelimit sul principale", conv)
r_ = ev[-1]["d"]
m_ = modelli()
chk("429 al minuto: risponde un modello alternativo", r_["status"] == 200 and len(m_) == 2 and m_[0] != m_[1] and m_[1] in r_["corpo"]["reply"], f"{str(r_)[:200]} {m_}")
httpx.get("http://127.0.0.1:8130/log/reset")
ct, ev = stream("giu503 adesso", conv)
m_ = modelli()
chk("errore server 503: ripiego", ev[-1]["d"]["status"] == 200 and len(m_) == 2 and m_[1] in ev[-1]["d"]["corpo"]["reply"], f"{str(ev[-1])[:200]} {m_}")
httpx.get("http://127.0.0.1:8130/log/reset")
ct, ev = stream("tuttigiu", conv)
chk("tutti i modelli giu': errore chiaro dopo piu' tentativi", ev[-1]["d"]["status"] == 502 and ev[-1]["d"]["corpo"]["error"] and len(modelli()) >= 2, f"{ev[-1]} {modelli()}")
httpx.get("http://127.0.0.1:8130/log/reset")
r = c.post("/api/chat", data={"message": "ratelimit senza stream", "conversation_id": conv})
chk("ripiego anche senza streaming", r.status_code == 200 and "Risposta da" in r.json()["reply"], r.text[:200])
# Per ultimo: finito il limite del giorno, OpenRouter resta a riposo e non lo si richiama.
httpx.get("http://127.0.0.1:8130/log/reset")
ct, ev = stream("limitegiorno", conv)
chk("limite GIORNALIERO: nessun ripiego (1 sola chiamata) e messaggio chiaro", ev[-1]["d"]["status"] == 502 and ev[-1]["d"]["corpo"]["error"] and len(modelli()) == 1, f"{ev[-1]} {modelli()}")

# nessun errore residuo: il server risponde ancora
chk("server vivo", c.get("/api/whoami").status_code == 200)
sys.exit(0 if ok else 1)
