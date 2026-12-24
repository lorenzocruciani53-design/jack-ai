"""Le tre bozze della pagina Funzioni (static/sito-img/bozza-*.webp), disegnate col motore vero dei siti (app/siti.py).

Uso (dalla cartella del progetto, serve Chrome):  python scripts/sito/bozze.py
Vanno rifatte solo se cambia static/siti.css o il testo qui sotto. Nome, piatti e prezzi sono inventati.
"""
import pathlib, subprocess, sys, tempfile
R = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R))
from PIL import Image
from app import siti
CHROME = next(p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                          "/usr/bin/google-chrome", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") if pathlib.Path(p).exists())
CONTENUTI = {"lingua": "it", "titolo": "Sito della trattoria", "nome": "Trattoria Verdolini", "motto": "Cucina di casa, dal 1987", "icona": "posate",
             "stili": ["tovaglia", "lavagna", "limoni"],
             "sezioni": [{"t": "elenco", "titolo": "Il menu", "voci": [["Tagliatelle al ragù", "11 €"], ["Gnocchi al pomodoro", "10 €"], ["Arrosto con patate", "13 €"], ["Tiramisù", "5 €"]]},
                         {"t": "modulo", "titolo": "Prenota un tavolo", "che": "prenota", "bottone": "Prenota"}]}
L, A = 390, 597  # la misura dei telefonini dell'app (300x459), un po' piu' larga
c = siti.pulisci(CONTENUTI, "sito")
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
    t = pathlib.Path(t)
    for stile in c["stili"]:
        pagina = siti.pagina(c, stile, bozza=True).replace("</head>", "<style>::-webkit-scrollbar{display:none}</style></head>")
        # Chrome senza finestra non scende sotto i 500 punti di larghezza: la pagina sta in un riquadro largo come un telefono.
        (t / "p.html").write_text(pagina, encoding="utf-8")
        (t / "q.html").write_text(f'<body style="margin:0"><iframe src="p.html" style="display:block;border:0;width:{L}px;height:{A}px"></iframe>', encoding="utf-8")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={t / 'chrome'}", "--allow-file-access-from-files", "--force-device-scale-factor=2",
                        "--window-size=700,800", "--virtual-time-budget=8000", f"--screenshot={t / 'f.png'}", (t / "q.html").as_uri()], check=True, capture_output=True, timeout=120)
        fuori = R / "static/sito-img" / f"bozza-{stile}.webp"
        Image.open(t / "f.png").convert("RGB").crop((0, 0, L * 2, A * 2)).resize((480, round(480 * A / L)), Image.LANCZOS).save(fuori, quality=82, method=6)
        print(fuori.name, fuori.stat().st_size)
