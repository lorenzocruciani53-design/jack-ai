# Collegare un Mac: file scaricabile ed eseguibile, avvio automatico, Jack sa che e' un Mac.
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1")  # Niente servizi veri nelle prove
import io, pathlib, sys, tempfile, zipfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import ai_router as r, collegamento_pc as c, pc


def ok(cond, m):
    print("OK  " if cond else "FAIL", m, flush=True)
    if not cond:
        sys.exit(1)


z = zipfile.ZipFile(io.BytesIO(c.installatore_mac("https://jack.example", "mario rossi", "jack2.x.y")))
voce = z.infolist()[0]
testo = z.read(voce).decode()
ok(voce.filename.endswith(".command") and voce.external_attr >> 16 == 0o100755, "il file del Mac resta eseguibile")
ok(testo.startswith("#!/bin/bash\n") and "\r" not in testo and '-m app.collega_pc "https://jack.example" "jack2.x.y" "mario rossi"' in testo,
   "lo script collega l'account giusto")
(pathlib.Path(tempfile.gettempdir()) / "jack-collega-mac.sh").write_text(testo, encoding="utf-8", newline="\n")

c._AGENTI["u"] = {"MacBook": {"sistema": "darwin"}}
ok(c.sistema("u") == "mac", "riconosce il Mac collegato")
c._AGENTI["u"]["PC"] = {"sistema": "win32"}
ok(c.sistema("u") == "" and c.sistema("nessuno") == "", "con un PC Windows insieme resta tutto com'era")

piccoli, _ = r._stretto([{"role": "system", "content": "s" + r.NOTA_MAC}, {"role": "user", "content": "apri safari"}], pc.TOOLS_PC)
ok("E' UN MAC" in piccoli[0]["content"], "anche la richiesta ridotta sa che e' un Mac")

casa = pathlib.Path(tempfile.mkdtemp())
vera, sistema = pathlib.Path.home, sys.platform
pathlib.Path.home, sys.platform = classmethod(lambda cls: casa), "darwin"
try:
    c.imposta_avvio_automatico(True)
    ok(c.avvio_automatico_presente() and b"app.agente_pc" in c._file_avvio_mac().read_bytes(), "sul Mac riparte all'accensione")
    c.imposta_avvio_automatico(False)
    ok(not c.avvio_automatico_presente(), "e si puo' togliere")
finally:
    pathlib.Path.home, sys.platform = vera, sistema
