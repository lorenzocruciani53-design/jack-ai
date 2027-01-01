"""Gli esiti di questo computer in un pacchetto chiuso: il ramo dove finiscono lo vede chiunque."""
import io, os, pathlib, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import segreti
f = pathlib.Path(os.environ.get("RUNNER_TEMP") or tempfile.gettempdir()) / "chiave_del_giro"
fuori = pathlib.Path("chiusa"); fuori.mkdir(exist_ok=True)
if f.exists():
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for x in sorted(pathlib.Path("uscita").glob("*")):
            if x.is_file():
                z.write(x, x.name)
    (fuori / "uscita.bin").write_bytes(segreti.chiudi(b.getvalue(), f.read_bytes()))
else:
    (fuori / "niente.txt").write_text("la chiave del giro non e' arrivata")
print("chiusi", [(x.name, x.stat().st_size) for x in fuori.iterdir()])
