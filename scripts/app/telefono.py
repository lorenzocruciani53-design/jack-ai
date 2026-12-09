"""Collegamento del telefono a Jack che gira sul PC (stessa rete Wi-Fi di casa).

Per default Jack ascolta solo su questo computer (127.0.0.1). Se l'utente lo chiede,
al prossimo avvio ascolta anche sulla rete di casa e il telefono si collega all'indirizzo
mostrato in Impostazioni (con codice QR). Il controllo del PC resta comunque possibile solo
dalla finestra sul computer stesso (vedi _pc_disponibile in main.py)."""
from __future__ import annotations

import os
import socket
from pathlib import Path

from . import config

PORTA = int(os.environ.get("JACK_PORTA", "8000") or 8000)


def _file_flag() -> Path:
    return Path(config.DATI_LOCALI_DIR) / "rete_locale.flag"


def richiesto() -> bool:
    """L'utente ha chiesto di aprire Jack anche al telefono (vale dal prossimo avvio)."""
    return _file_flag().exists()


def imposta(attivo: bool) -> None:
    f = _file_flag()
    if attivo:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("1", encoding="utf-8")
    else:
        f.unlink(missing_ok=True)


def attivo_ora() -> bool:
    """Il server sta davvero ascoltando sulla rete (lo comunica chi lo ha avviato)."""
    return os.environ.get("JACK_ASCOLTO", "127.0.0.1") not in ("127.0.0.1", "localhost", "::1")


def ip_locale() -> str | None:
    """Indirizzo del PC sulla rete di casa. Non invia nulla: serve solo a scegliere l'interfaccia."""
    for destinazione in ("10.255.255.255", "192.168.255.255", "172.31.255.255"):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.settimeout(0.2)
            s.connect((destinazione, 1))
            ip = s.getsockname()[0]
            if ip and not ip.startswith(("127.", "0.")):
                return ip
        except OSError:
            continue
        finally:
            s.close()
    try:
        ip = socket.gethostbyname(socket.gethostname())
        return None if ip.startswith("127.") else ip
    except OSError:
        return None


def indirizzo() -> str | None:
    ip = ip_locale()
    return f"http://{ip}:{PORTA}" if ip else None


def qr_svg(testo: str) -> str:
    import segno

    return segno.make(testo, error="m").svg_inline(scale=5, border=2, dark="#111111", light="#ffffff")
