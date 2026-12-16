"""L'icona di Jack: sfondo nero e atomo bianco. La usa crea_icone_app.py."""
from __future__ import annotations

C = 512


def atomo() -> str:
    """Atomo di Bohr: tre orbite sottili inclinate, ognuna col suo elettrone, e il nucleo.
    Inclinato e con gli elettroni, per non confondersi col simbolo di React (tre ellissi spesse in piano)."""
    import math
    rx, ry, w = 330, 104, 16
    parti = []
    for ang, t in ((20, 25), (80, 200), (140, 300)):
        parti.append(f'<ellipse cx="{C}" cy="{C}" rx="{rx}" ry="{ry}" transform="rotate({ang} {C} {C})" fill="none" stroke="#fff" stroke-width="{w}" stroke-opacity=".92"/>')
        a, r = math.radians(t), math.radians(ang)
        x, y = rx * math.cos(a), ry * math.sin(a)
        ex, ey = C + x * math.cos(r) - y * math.sin(r), C + x * math.sin(r) + y * math.cos(r)
        parti.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="34" fill="#000"/><circle cx="{ex:.1f}" cy="{ey:.1f}" r="24" fill="#fff"/>')
    nucleo = (f'<circle cx="{C}" cy="{C}" r="78" fill="#000"/><circle cx="{C}" cy="{C}" r="64" fill="#fff"/>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">'
            f'<rect width="1024" height="1024" fill="#000"/>{"".join(parti)}{nucleo}</svg>')


def rendi(percorso_png) -> None:
    """Fotografa l'SVG con Chrome (o Edge) a 1024x1024."""
    import pathlib
    import subprocess
    import tempfile
    chrome = next((p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                               r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                               r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe") if pathlib.Path(p).exists()), None)
    if not chrome:
        raise SystemExit("Serve Chrome o Edge per disegnare l'icona.")
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "atomo.svg"
        p.write_text(atomo(), encoding="utf-8")
        subprocess.run([chrome, "--headless", "--disable-gpu", f"--user-data-dir={pathlib.Path(tmp) / 'profilo'}", "--hide-scrollbars",
                        "--force-device-scale-factor=1", "--window-size=1024,1024", f"--screenshot={percorso_png}", p.as_uri()],
                       check=True, capture_output=True, timeout=60)
