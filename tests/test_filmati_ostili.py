"""Un «filmato» che in realta' e' un elenco di indirizzi (HLS, DASH, concat): Jack non va a prenderli. I filmati e gli audio veri si aprono
tutti come prima, da disco e dall'archivio (23/12/2026). ffmpeg vero, piccoli server qui dentro, niente rete."""
import os
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", SECRET_KEY="k", RENDER_EXTERNAL_URL="")
import datetime, http.server, ipaddress, pathlib, ssl, subprocess, sys, tempfile, threading
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import imageio_ffmpeg
from app import attachments

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


FF = imageio_ffmpeg.get_ffmpeg_exe()
D = pathlib.Path(tempfile.mkdtemp(prefix="jack-filmati-"))
chiamate = []


class Server(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        file = D / self.path.split("?")[0].lstrip("/")
        if self.path.startswith("/spia"):
            chiamate.append(self.path)
        if not file.is_file():
            self.send_error(404)
            return
        dati = file.read_bytes()
        da, a = 0, len(dati) - 1
        if (intervallo := self.headers.get("Range", "")).startswith("bytes="):
            x, y = intervallo[6:].split("-")
            da, a = int(x), int(y) if y else a
        self.send_response(206 if intervallo else 200)
        self.send_header("Content-Length", str(max(0, a + 1 - da)))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {da}-{a}/{len(dati)}")
        self.end_headers()
        try:
            self.wfile.write(dati[da:a + 1])
        except OSError:
            pass

    def log_message(self, *a):
        pass


def server(cifrato: bool) -> str:
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Server)
    if cifrato:
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        chiave, nome, ora = ec.generate_private_key(ec.SECP256R1()), x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "prova")]), datetime.datetime.now(datetime.timezone.utc)
        certo = (x509.CertificateBuilder().subject_name(nome).issuer_name(nome).public_key(chiave.public_key()).serial_number(1)
                 .not_valid_before(ora - datetime.timedelta(days=1)).not_valid_after(ora + datetime.timedelta(days=2))
                 .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]), False).sign(chiave, hashes.SHA256()))
        pem = D / "chiave.pem"
        pem.write_bytes(certo.public_bytes(serialization.Encoding.PEM) + chiave.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        contesto = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        contesto.load_cert_chain(pem)
        s.socket = contesto.wrap_socket(s.socket, server_side=True)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http{'s' if cifrato else ''}://127.0.0.1:{s.server_port}"


class SenzaCertificato:
    """Il server di prova ha un certificato fatto in casa: solo qui quel controllo di ffmpeg si salta. Quello di R2 e' vero."""
    TimeoutExpired, CalledProcessError, CompletedProcess = subprocess.TimeoutExpired, subprocess.CalledProcessError, subprocess.CompletedProcess

    @staticmethod
    def run(comando, **k):
        i = comando.index("-i")
        return subprocess.run([*comando[:i], *(["-tls_verify", "0"] if comando[i + 1].startswith("https") else []), *comando[i:]], **k)


attachments.subprocess = SenzaCertificato


def durata(dove) -> float | None:
    try:
        return attachments.durata(str(dove))
    except attachments.AttachmentError:
        return None


libero, archivio = server(False), server(True)
suono = ["-f", "lavfi", "-i", "sine=frequency=440:duration=3"]
quadro = ["-f", "lavfi", "-i", "testsrc=duration=3:size=160x120:rate=5"]
fatti = {"a.mp4": quadro + suono + ["-pix_fmt", "yuv420p", "-shortest"], "a.mov": quadro + ["-pix_fmt", "yuv420p"], "a.mkv": quadro + ["-pix_fmt", "yuv420p"],
         "a.webm": quadro + ["-c:v", "libvpx", "-b:v", "100k", "-pix_fmt", "yuv420p"], "a.avi": quadro, "a.mpg": ["-f", "lavfi", "-i", "testsrc=duration=3:size=160x120:rate=25"],
         "a.ts": quadro + ["-pix_fmt", "yuv420p"], "a.gif": quadro, "a.3gp": quadro + ["-c:v", "libx264", "-pix_fmt", "yuv420p"], "a.flv": quadro + ["-pix_fmt", "yuv420p"], "a.wmv": quadro,
         "a.mp3": suono, "a.wav": suono, "a.m4a": suono, "a.flac": suono, "a.ogg": suono + ["-c:a", "libopus"], "a.aac": suono, "a.aiff": suono}
with open(os.devnull, "wb") as via:
    for nome, come in fatti.items():
        subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", *come, str(D / nome)], stdout=via, stderr=via, timeout=60)
aperti = {nome: durata(D / nome) for nome in fatti}
ver(all((d or 0) > 1 for d in aperti.values()), f"i {len(fatti)} tipi di filmato e di audio di sempre si aprono", aperti)
ver((durata(f"{archivio}/a.mp4") or 0) > 2 and (durata(f"{archivio}/a.mp3") or 0) > 2, "anche dall'archivio, con l'indirizzo")
ver((attachments._fotogramma(str(D / "a.mp4"), 1.0, str(D / "f.jpg")) or b"")[:2] == b"\xff\xd8", "e se ne prende un fotogramma")

HLS = "#EXTM3U\n#EXT-X-VERSION:3\n#EXT-X-TARGETDURATION:5\n#EXT-X-MEDIA-SEQUENCE:0\n#EXTINF:3.0,\n{0}\n#EXT-X-ENDLIST\n"
DASH = ('<?xml version="1.0"?><MPD xmlns="urn:mpeg:dash:schema:mpd:2011" type="static" mediaPresentationDuration="PT3S" minBufferTime="PT1S" '
        'profiles="urn:mpeg:dash:profile:isoff-on-demand:2011"><Period duration="PT3S"><AdaptationSet mimeType="video/mp4"><Representation id="1" bandwidth="1000" codecs="avc1.4d401e" '
        'width="160" height="120"><BaseURL>{0}</BaseURL><SegmentBase indexRange="0-100"><Initialization range="0-50"/></SegmentBase></Representation></AdaptationSet></Period></MPD>')
furbi = {"hls.mp4": HLS.format(f"{libero}/spia-hls.ts"), "hls-file.mp4": HLS.format("a.ts"), "dash.mp4": DASH.format(f"{libero}/spia-dash.mp4"),
         "concat.mp4": f"ffconcat version 1.0\nfile '{libero}/spia-concat.ts'\n", "concat-file.mp4": "ffconcat version 1.0\nfile 'a.ts'\n",
         "voce.sdp": f"v=0\no=- 0 0 IN IP4 127.0.0.1\ns=x\nc=IN IP4 127.0.0.1\nt=0 0\nm=audio 5004 RTP/AVP 0\n"}
for nome, testo in furbi.items():
    (D / nome).write_text(testo, encoding="utf-8")
subprocess.run([FF, "-hide_banner", "-tls_verify", "0", "-i", f"{archivio}/hls.mp4"], capture_output=True, timeout=60)
print("     (senza il limite ffmpeg sarebbe andato a prendere:", chiamate or "niente, in questa versione", ")")
chiamate.clear()
for nome in furbi:
    ver(durata(D / nome) is None and durata(f"{archivio}/{nome}") is None, f"{nome}: non e' un filmato, ne' da disco ne' dall'archivio")
    ver(attachments._fotogramma(f"{archivio}/{nome}", 0, str(D / "g.jpg")) is None, f"{nome}: nessun fotogramma")
ver(not chiamate, "e nessuno degli indirizzi scritti dentro viene aperto", chiamate)
print("TUTTO OK" if ok else "QUALCOSA NON VA", flush=True)
os._exit(0 if ok else 1)
