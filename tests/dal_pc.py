"""Il Jack personale risponde solo al computer su cui gira (app/main.py, _SoloQuestoPC). TestClient si presenta come
«testclient» che cerca «testserver», e viene rifiutato come un estraneo: questo si presenta come il browser del PC."""
from fastapi.testclient import TestClient


def cliente(app, indirizzo: str = "127.0.0.1", sito: str = "http://127.0.0.1:8000", **altro) -> TestClient:
    async def dal_pc(scope, receive, send):
        if scope["type"] in ("http", "websocket"):
            scope = {**scope, "client": (indirizzo, 50000)}
        await app(scope, receive, send)
    return TestClient(dal_pc, base_url=sito, **altro)
