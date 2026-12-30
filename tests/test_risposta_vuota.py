"""«\\n\\n» non e' una risposta (30/12/2026): dopo sei ricerche arrivava un riquadro bianco. Si richiede a un'altra AI, e se tace anche lei si dice.

Da lanciare con: python tests/test_risposta_vuota.py"""
import asyncio
import os
import re
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
esempio = RADICE / ".env.example"
for nome in (re.findall(r"(?m)^#?\s*([A-Z][A-Z0-9_]+)=", esempio.read_text("utf-8")) if esempio.exists() else []) + ["SUPABASE_URL", "SUPABASE_KEY", "DATI_LOCALI"]:
    if re.search(r"KEY|TOKEN|URL|SECRET|PASS|DATI|ACCOUNT", nome):
        os.environ[nome] = ""
os.environ["SECRET_KEY"] = "prova"
sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router as r  # noqa: E402

ko = 0


def prova(nome, prima, poi, vuole):
    global ko
    chieste = []

    async def finta(messages, model, tools=None, **_):
        chieste.append(tools)
        return {"choices": [{"message": {"content": poi}}]}

    async def com_e(stato, testo, *_, **__):
        return testo
    r._chiama_con_riserve, r._alla_misura, r._secondo_parere = finta, com_e, com_e
    r._chiudi = lambda stato, testo: {"reply": testo}
    stato = {"username": "prova", "messages": [{"role": "user", "content": "che telefono prendo alla nonna?"}], "model": "x", "media": [], "chiesto": "che telefono prendo alla nonna?", "conv_id": ""}
    detto = asyncio.run(r._finale(stato, {"role": "assistant", "content": prima}))["reply"]
    ok = vuole in detto
    ko += not ok
    print(("ok   " if ok else "FAIL ") + nome + ("" if ok else f" → {detto!r}"), len(chieste))


prova("due righe vuote: si richiede", "\n\n", "Un telefono coi tasti grandi e WhatsApp.", "tasti grandi")
prova("se tacciono tutte, si dice", "\n\n", " \n", "Non sono riuscito")
prova("una risposta vera passa com'è", "Prendi quello coi tasti grandi.", "MAI", "Prendi quello coi tasti grandi.")
print("TUTTO OK" if not ko else f"{ko} FAIL")
sys.exit(bool(ko))
