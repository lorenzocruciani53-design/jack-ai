"""Le foto del computer da mettere dentro a un documento, lato PC (2/1/2027).

Un catalogo di quadri «con la foto, il titolo, le misure e il prezzo»: le foto stavano in Immagini, e nel Word era finito scritto «[foto: 1.jpg]». Il documento lo scrive il server (documenti.py), che le foto non le ha:
qui si prendono, dritte, piccole quanto basta per la stampa, e in JPEG. L'originale non si tocca. Le chiede foto_nei_documenti.py, con file_pc, azione «foto_piccole»."""
from __future__ import annotations

import base64
import io
import tempfile
from pathlib import Path

from . import converti, file_pc, scritte_foto

INSIEME = 12                  # quante per volta: il filo col server non porta di piu'
PESO = 4 * 1024 ** 2


def _piccola(p: Path, lato: int, cassetto: Path) -> tuple[bytes, int, int]:
    from PIL import Image
    im = converti._apri(p, cassetto)
    im.thumbnail((lato, lato))
    if im.mode in ("RGBA", "LA", "PA", "P"):   # un disegno col fondo trasparente: su carta il fondo e' bianco, non nero
        im = im.convert("RGBA")
        fondo = Image.new("RGB", im.size, "white")
        fondo.paste(im, mask=im.getchannel("A"))
        im = fondo
    fuori = io.BytesIO()
    im.convert("RGB").save(fuori, "JPEG", quality=84, optimize=True)
    return fuori.getvalue(), *im.size


def prendi(a: dict) -> dict:
    """{"foto": [{chiesta, dove, nome, dati, largo, alto}], "mancano": [[quale, perche']], "ci_sono": [i nomi delle foto in quella cartella]}"""
    from . import pc_strumenti
    try:
        lato = max(200, min(int(a.get("lato") or 1100), 2000))
    except (TypeError, ValueError):
        lato = 1100
    foto, mancano, peso, detta = [], [], 0, str(a.get("cartella") or "").strip()
    with tempfile.TemporaryDirectory(prefix="jack_") as cassetto:
        for t in file_pc._elenco_di(a.get("file"))[:INSIEME]:
            try:
                try:
                    p = file_pc._uno({"file": [t], **({"cartella": detta} if detta else {})})
                except file_pc.Errore:
                    if not detta:
                        raise
                    p = file_pc._uno({"file": [t]})   # il percorso era gia' intero
                if not p.is_file() or not scritte_foto.e_foto(p.name) or pc_strumenti._segreto(p.name):
                    mancano.append([t, "non e' una foto"])
                    continue
                dati, largo, alto = _piccola(p, lato, Path(cassetto))
            except (file_pc.Errore, pc_strumenti.ErrorePC) as exc:
                mancano.append([t, str(exc)[:200]])
                continue
            except OSError as exc:
                mancano.append([t, f"non si apre ({exc.strerror or 'errore'})"])
                continue
            if peso + len(dati) > PESO:
                mancano.append([t, "troppo pesante insieme alle altre"])
                continue
            peso += len(dati)
            foto.append({"chiesta": t, "dove": file_pc.bella(p), "nome": p.name, "dati": base64.b64encode(dati).decode(), "largo": largo, "alto": alto})
    ci_sono = []
    if mancano:
        try:
            li = file_pc.cartella(detta) if detta else file_pc._percorso(foto[0]["dove"]).parent if foto else None
            ci_sono = sorted((x.name for x in li.iterdir() if scritte_foto.e_foto(x.name)), key=lambda n: (len(n), n.lower()))[:60] if li else []
        except (file_pc.Errore, pc_strumenti.ErrorePC, OSError, AttributeError):
            ci_sono = []
    return {"foto": foto, "mancano": mancano, "ci_sono": ci_sono}
