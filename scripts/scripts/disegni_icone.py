"""L'icona di Jack: sfondo nero e atomo bianco. La usa crea_icone_app.py."""
from __future__ import annotations

C = 512


def atomo() -> str:
    orbite = "".join(
        f'<ellipse cx="{C}" cy="{C}" rx="318" ry="116" transform="rotate({a} {C} {C})" fill="none" stroke="#fff" stroke-width="30"/>'
        for a in (0, 60, 120))
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">'
            f'<rect width="1024" height="1024" fill="#000"/>{orbite}<circle cx="{C}" cy="{C}" r="62" fill="#fff"/></svg>')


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
