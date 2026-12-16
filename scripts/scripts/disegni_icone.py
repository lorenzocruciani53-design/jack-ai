"""L'icona di Jack: sfondo nero e il logo «Orbita» bianco. La usa crea_icone_app.py."""
from __future__ import annotations

C = 512


def atomo() -> str:
    """Logo «Orbita» (scelto il 16/12/2026): l'atomo ridotto all'essenziale. Due orbite incrociate,
    il nucleo e un solo elettrone in alto a destra, staccato dall'orbita da un anello nero.
    Disegnato su 100x100 e allargato al 64% del quadro, cosi' resta nella zona sicura delle
    icone tonde di Android e si legge anche a 16 pixel."""
    lato = 0.64 * 1024
    scala = lato / 100
    spost = (1024 - lato) / 2
    segno = (
        '<ellipse cx="50" cy="50" rx="41" ry="14.5" fill="none" stroke="#fff" stroke-width="6" transform="rotate(32 50 50)"/>'
        '<ellipse cx="50" cy="50" rx="41" ry="14.5" fill="none" stroke="#fff" stroke-width="6" transform="rotate(-32 50 50)"/>'
        '<circle cx="50" cy="50" r="10.5" fill="#fff"/>'
        '<circle cx="84.8" cy="28.3" r="10.5" fill="#000"/>'
        '<circle cx="84.8" cy="28.3" r="6.8" fill="#fff"/>'
    )
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">'
            f'<rect width="1024" height="1024" fill="#000"/>'
            f'<g transform="translate({spost:.1f} {spost:.1f}) scale({scala:.3f})">{segno}</g></svg>')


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
