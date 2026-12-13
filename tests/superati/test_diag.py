import pathlib as _pl, tempfile as _tf
RADICE = _pl.Path(__file__).resolve().parent.parent
TEMP = _pl.Path(_tf.gettempdir())
import sys, os, importlib.util, tempfile, pathlib
spec = importlib.util.spec_from_file_location("agg", str(RADICE / "scripts/aggiorna.py"))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
d = pathlib.Path(tempfile.mkdtemp()); m.RADICE = d
ok = True
def chk(n, c):
    global ok; print("OK  " if c else "FAIL", n); ok &= bool(c)
for nome, dati in [("utf8-bom+crlf", b"\xef\xbb\xbfJACK_GITHUB_TOKEN=github_pat_abc\r\nX=1\r\n"),
                   ("utf16", "JACK_GITHUB_TOKEN=github_pat_abc\r\n".encode("utf-16")),
                   ("virgolette", b'JACK_GITHUB_TOKEN="github_pat_abc"\n')]:
    (d / ".env").write_bytes(dati)
    chk(nome, m.leggi_env().get("JACK_GITHUB_TOKEN") == "github_pat_abc")
(d / ".env").write_text("A=1\n")
os.environ.pop("JACK_GITHUB_TOKEN", None)
import io, contextlib
b = io.StringIO()
with contextlib.redirect_stdout(b): r = m.diagnosi()
chk("senza token: spiega e ritorna 1", r == 1 and "JACK_GITHUB_TOKEN" in b.getvalue())
sys.exit(0 if ok else 1)
