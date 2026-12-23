"""Il Jack personale comanda il PC su cui gira: risponde solo a chi e' seduto li' (app/main.py, _SoloQuestoPC). Non agli altri
computer della rete, e nemmeno a un sito aperto nel browser dello stesso PC. Il Jack online non cambia."""
import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
from esegui_tutti import CHIAVI_VUOTE  # noqa: E402

os.environ.update({k: "" for k in (*CHIAVI_VUOTE, "DATI_LOCALI", "RENDER_EXTERNAL_URL", "SITE_URL", "AMMINISTRATORI")})
os.environ.update(SECRET_KEY="t", JACK_PERSONALE="1")
from dal_pc import cliente  # noqa: E402
from app import collegamento_pc, main  # noqa: E402

ok = True


def chk(nome, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", nome, "" if c else extra)
    ok &= bool(c)


def fuori(chi, metodo="get", percorso="/", **k) -> bool:
    r = getattr(cliente(main.app, *chi, follow_redirects=False), metodo)(percorso, **k)
    return r.status_code == 403 and "solo dal suo computer" in r.text


QUI, CASA, ALTRO_SITO = "http://127.0.0.1:8000", "192.168.1.77", {"origin": "https://altrosito.example"}
DATI = {"username": "a", "password": "b"}
chk("la prova usa il Jack personale", collegamento_pc.locale())
chk("un altro computer della rete", fuori((CASA, "http://192.168.1.20:8000")) and fuori((CASA, "http://192.168.1.20:8000"), "post", "/registrati", data=DATI))
chk("un altro computer che dice di essere questo", fuori((CASA, QUI)) and fuori((CASA, QUI), headers={"x-forwarded-for": "127.0.0.1"}))
chk("un sito con un nome suo che porta a questo PC", fuori(("127.0.0.1", "http://altrosito.example:8000")) and fuori(("127.0.0.1", "http://localhost.altrosito.example")))
chk("un modulo mandato da un altro sito", fuori(("127.0.0.1", QUI), "post", "/login", data=DATI, headers=ALTRO_SITO)
    and fuori(("127.0.0.1", QUI), "post", "/login", data=DATI, headers={"origin": "null"}))
for sito in (QUI, "http://localhost:8000", "http://prova.localhost:8000"):
    chk(f"da questo PC, {sito}", not fuori(("127.0.0.1", sito)) and not fuori(("127.0.0.1", sito), "post", "/login", data=DATI, headers={"origin": sito}))
chk("un programma di questo PC", not fuori(("127.0.0.1", QUI), "post", "/login", data=DATI))


def da_qui(chi="127.0.0.1", host=("127.0.0.1:8000",), tipo="http", **altre):
    return main._SoloQuestoPC._da_qui({"type": tipo, "method": "GET", "client": chi and (chi, 1),
                                       "headers": [(b"host", h.encode()) for h in host] + [(k.encode(), v.encode()) for k, v in altre.items()]})


chk("IPv6", da_qui("::1", ("[::1]:8000",)) and not da_qui("fe80::1234", ("[::1]:8000",)) and not da_qui("::ffff:192.168.1.77"))
chk("richieste storte", not da_qui(None) and not da_qui(host=()) and not da_qui(host=("127.0.0.1", "altrosito.example")) and not da_qui(host=("127.0.0.1 altrosito.example",)))
chk("un canale aperto da un altro sito no, da Jack si'", not da_qui(tipo="websocket", origin="https://altrosito.example") and da_qui(tipo="websocket", origin=QUI))
os.environ["JACK_PERSONALE"] = ""
chk("il Jack online risponde a tutti", not fuori((CASA, "https://jack.example")) and not fuori((CASA, "https://jack.example"), "post", "/login", data=DATI))

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
