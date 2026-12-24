"""La cassaforte delle chiavi che firmano le app (scripts/cassaforte.py), con chiavi finte in una cartella di prova.
- in chiaro sul disco non resta niente, ma chi firma trova le stesse chiavi di prima;
- le chiavi in chiaro si tolgono solo quando la copia di riserva e quelle chiuse sono state rilette: se qualcosa va storto restano;
- la copia di riserva si apre solo con la password giusta, e su un PC nuovo rimette tutto a posto;
- la chiave dell'app Android arriva a chi firma senza passare dal disco;
- JACK_ONLINE=1: l'icona del PC apre Jack online, senza chiavi del database qui."""
import asyncio, base64, datetime, importlib.util, json, os, pathlib, shutil, subprocess, sys, tempfile
RADICE = pathlib.Path(__file__).resolve().parent.parent
PROVA = pathlib.Path(tempfile.mkdtemp(prefix="jack_cassaforte_"))
os.environ["JACK_CHIAVI"] = str(PROVA / "Jack-chiavi")
sys.path[:0] = [str(RADICE / "scripts"), str(RADICE), str(RADICE / "tests")]
import cassaforte as c  # noqa: E402

ok = True


def ver(cond, nome, extra=""):
    global ok
    ok = ok and bool(cond)
    print(("OK  " if cond else "FAIL") + " " + nome + ("" if cond else f"  {str(extra)[:400]}"))


def non_ci_riesce(cosa, tipo=c.Cassaforte) -> str:
    try:
        cosa()
        return ""
    except tipo as exc:
        return str(exc) or "si'"


assert c.CARTELLA == PROVA / "Jack-chiavi"  # mai le chiavi vere
from cryptography import x509  # noqa: E402
from cryptography.hazmat.primitives import hashes, serialization as se  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import ec, ed25519  # noqa: E402
from cryptography.hazmat.primitives.serialization import pkcs12  # noqa: E402

import firma_aggiornamenti  # noqa: E402
import firma_android  # noqa: E402


def chiavi_nuove() -> tuple[dict, str, str]:
    """Tre file come quelli veri, e le due meta' pubbliche con cui la cassaforte li riconosce."""
    pem, android, password = ed25519.Ed25519PrivateKey.generate(), ec.generate_private_key(ec.SECP256R1()), "segreto finto " * 3 + os.urandom(8).hex()
    nome, adesso = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "Jack di prova")]), datetime.datetime(2026, 1, 1)
    cert = (x509.CertificateBuilder().subject_name(nome).issuer_name(nome).public_key(android.public_key()).serial_number(7)
            .not_valid_before(adesso).not_valid_after(adesso + datetime.timedelta(days=9000)).sign(android, hashes.SHA256()))
    return ({c.FIRME[0]: pem.private_bytes(se.Encoding.PEM, se.PrivateFormat.PKCS8, se.NoEncryption()),
             c.FIRME[1]: pkcs12.serialize_key_and_certificates(b"jack", android, cert, None, se.BestAvailableEncryption(password.encode())),
             c.FIRME[2]: (password + "\r\n").encode()},
            base64.b64encode(pem.public_key().public_bytes(se.Encoding.Raw, se.PublicFormat.Raw)).decode(), cert.fingerprint(hashes.SHA256()).hex())


FINTE, dei_pc, firma_android.IMPRONTA = chiavi_nuove()
firma_aggiornamenti.chiave_dei_pc = lambda: dei_pc
PASSWORD = "gatto lampada Perù quaranta"
vero_windows = c._windows
if os.name != "nt":  # altrove Windows non c'e': al suo posto uno che gira i byte
    c._windows = lambda dati, chiudi: bytes(b ^ 0x5A for b in dati)


def rifai():
    shutil.rmtree(c.CARTELLA, ignore_errors=True)
    c.CARTELLA.mkdir()
    for n, d in FINTE.items():
        (c.CARTELLA / n).write_bytes(d)
    (c.CARTELLA / c.DOPPIONI[0]).write_bytes(base64.b64encode(FINTE["jack-android-firma.p12"]))
    (c.CARTELLA / "jack-aggiornamenti-pubblica.txt").write_text("pubblica")
    (c.CARTELLA / "LEGGIMI.txt").write_text("vecchio")


def dentro():
    return sorted(p.name for p in c.CARTELLA.iterdir())


# ------------------------------------------------------------------ prima di chiudere, e la chiusura
rifai()
ver(all(c.apri(n) == d for n, d in FINTE.items()) and sorted(c.aperte()) == sorted((*c.FIRME, *c.DOPPIONI)), "finche' non si chiude, chi firma usa i file com'erano")
riserva = c.chiudi(PASSWORD)
ver(dentro() == sorted([*(n + ".chiusa" for n in c.FIRME), "jack-aggiornamenti-pubblica.txt", "LEGGIMI.txt", "Jack-chiavi-riserva.jack"]) and c.aperte() == [],
    "chiuse: in chiaro non resta niente", dentro())
ver(all(c.apri(n) == d for n, d in FINTE.items()), "chi firma trova le stesse chiavi")
tutto = b"".join(p.read_bytes() for p in c.CARTELLA.iterdir())
ver(not any(d[:30] in tutto or base64.b64encode(d)[:36] in tutto for d in FINTE.values()) and PASSWORD.encode() not in tutto, "dentro i file non si legge niente, nemmeno la password")
ver("--recupera" in (c.CARTELLA / "LEGGIMI.txt").read_text(encoding="utf-8"), "la cartella dice come si riprendono")

# ------------------------------------------------------------------ la copia di riserva
copia = riserva.read_bytes()
ver(c.decifra(copia, PASSWORD) == FINTE and c.decifra(copia, "  gatto lampada Peru\u0300 quaranta ") == FINTE, "la copia si apre con la password, comunque si scrivano gli accenti")
ver("password" in non_ci_riesce(lambda: c.decifra(copia, PASSWORD + "x")), "con un'altra no")
rotta = bytearray(copia)
rotta[-30] = rotta[-30] ^ 1 or 65
ver(non_ci_riesce(lambda: c.decifra(bytes(rotta), PASSWORD)) and all(non_ci_riesce(lambda: c.decifra(copia[:n], PASSWORD)) for n in (15, 17, 40, 60, 200)), "una copia ritoccata o tagliata non si apre")
scrypt, c.hashlib.scrypt = c.hashlib.scrypt, lambda *a, **k: (_ for _ in ()).throw(ValueError("memory limit exceeded"))
ver(non_ci_riesce(lambda: c.decifra(copia, PASSWORD), ValueError) and "password" not in c.Comandi().chiudi(PASSWORD, PASSWORD)["no"], "se al PC manca la memoria non da' la colpa alla password")
c.hashlib.scrypt = scrypt
ver(set(c.decifra(c.cifra({**FINTE, "../fuori": b"x"}, PASSWORD), PASSWORD)) == set(c.FIRME), "dalla copia escono solo le chiavi")
ver("non e' una copia" in non_ci_riesce(lambda: c.decifra(b"ciao", PASSWORD)), "un file qualsiasi si riconosce")
ver(c.cifra(FINTE, PASSWORD) != c.cifra(FINTE, PASSWORD), "due copie con la stessa password sono diverse")
nuova = c.chiudi("tavolo verde nuvola sedici")
ver(c.decifra(nuova.read_bytes(), "tavolo verde nuvola sedici") == FINTE and non_ci_riesce(lambda: c.decifra(nuova.read_bytes(), PASSWORD)), "persa la password se ne fa un'altra, e vale solo quella")

altrove = PROVA / "chiavetta"
altrove.mkdir()
c.copia_in(altrove / "copia.jack")
ver("fuori da questo PC" in non_ci_riesce(lambda: c.copia_in(c.CARTELLA / c.RISERVA)) and "fuori da questo PC" in non_ci_riesce(lambda: c.copia_in(c.CARTELLA / "altra.jack"))
    and "altra.jack" not in dentro(), "nella stessa cartella non e' una copia: chiede un altro posto")
ver((altrove / "copia.jack").read_bytes() == nuova.read_bytes(), "la copia si salva anche altrove")
shutil.rmtree(c.CARTELLA)
ver("password" in non_ci_riesce(lambda: c.recupera(altrove / "copia.jack", "sbagliata sbagliata")) and not c.CARTELLA.exists(), "PC nuovo, password sbagliata: non si scrive niente")
ver(c.recupera(altrove / "copia.jack", "tavolo verde nuvola sedici") == sorted(FINTE) and all(c.apri(n) == d for n, d in FINTE.items()) and c.aperte() == []
    and (c.CARTELLA / c.RISERVA).is_file(), "PC nuovo, password giusta: tutto come prima", dentro())

# ------------------------------------------------------------------ quando qualcosa va storto le chiavi restano
for nome, guasto in (("Windows non chiude", ("_windows", lambda d, chiudi: (_ for _ in ()).throw(c.Cassaforte("no")))),
                     ("quella chiusa non si rilegge", ("_windows", lambda d, chiudi: d if chiudi else b"altro")),
                     ("la copia di riserva non si rilegge", ("decifra", lambda *_: {})),
                     ("il disco e' pieno", ("_scrivi", lambda *_: (_ for _ in ()).throw(OSError(28, "Spazio finito"))))):
    rifai()
    prima = getattr(c, guasto[0])
    setattr(c, guasto[0], guasto[1])
    esito = c.Comandi().chiudi(PASSWORD, PASSWORD)
    setattr(c, guasto[0], prima)
    ver(esito.get("no") and all((c.CARTELLA / n).read_bytes() == d == c.apri(n) for n, d in FINTE.items()), f"{nome}: lo dice, e le chiavi sono ancora li'", esito)
rifai()
(c.CARTELLA / "LEGGIMI.txt").unlink()
(c.CARTELLA / "LEGGIMI.txt").mkdir()  # aperto in un altro programma: non si lascia riscrivere
ver(c.Comandi().chiudi(PASSWORD, PASSWORD) == {} and c.aperte() == [] and all(c.apri(n) == d for n, d in FINTE.items()), "il LEGGIMI occupato non ferma la chiusura", dentro())

# ------------------------------------------------------------------ una chiave non si perde mai
foto = lambda: {p.name: p.read_bytes() for p in c.CARTELLA.iterdir() if p.is_file()}  # noqa: E731
rifai()
c.chiudi(PASSWORD)
buona = (c.CARTELLA / c.RISERVA).read_bytes()
for nome in c.FIRME:
    (c.CARTELLA / (nome + ".chiusa")).unlink()
    prima, comandi = foto(), c.Comandi()
    ver(nome in non_ci_riesce(lambda: c.chiudi("un'altra password ancora")) and foto() == prima, f"sparita {nome}: niente copia nuova senza di lei, quella buona resta")
    ver(comandi.stato()["recupera"] and comandi.stato()["manca"] and not comandi.stato()["chiuse"] and comandi.riprendi(PASSWORD) == {} and all(c.apri(n) == d for n, d in FINTE.items())
        and c.mancano() == [], "e la finestra la riprende dalla copia che c'e'", comandi.stato())
(c.CARTELLA / c.RISERVA).unlink()
(c.CARTELLA / (c.FIRME[1] + ".chiusa")).unlink()
s = c.Comandi().stato()
ver(s["manca"] and not s["recupera"] and not s["chiuse"] and s["cartella"] == "Jack-chiavi", "ne manca una e qui non c'e' la copia: lo dice", s)
rifai()
(c.CARTELLA / c.FIRME[2]).unlink()
prima = foto()
ver(c.FIRME[2] in c.Comandi().chiudi(PASSWORD, PASSWORD)["no"] and foto() == prima, "la prima volta senza la password di Android: non comincia")
for nome, dati in ((c.FIRME[0], b""), (c.FIRME[0], chiavi_nuove()[0][c.FIRME[0]]), (c.FIRME[1], b"rovinata"), (c.FIRME[1], chiavi_nuove()[0][c.FIRME[1]]), (c.FIRME[2], b"un'altra")):
    rifai()
    c.chiudi(PASSWORD)
    (c.CARTELLA / nome).write_bytes(dati)  # accanto a quella buona, chiusa, ne finisce una vuota o di un altro
    prima = foto()
    ver("non è la chiave di Jack" in c.Comandi().chiudi(PASSWORD, PASSWORD)["no"] and foto() == prima, f"al posto di {nome} una sbagliata: non ne prende il posto")
rifai()
c.chiudi(PASSWORD)
vecchia, vecchie = altrove / "vecchia.jack", dict(FINTE)
vecchia.write_bytes((c.CARTELLA / c.RISERVA).read_bytes())
nuove, dei_pc, firma_android.IMPRONTA = chiavi_nuove()
for n, d in nuove.items():
    (c.CARTELLA / n).write_bytes(d)
ver(c.apri(c.FIRME[0]) == nuove[c.FIRME[0]], "chiavi nuove messe a mano valgono subito")
c.chiudi(PASSWORD)
ver(all(c.apri(n) == d for n, d in nuove.items()) and c.aperte() == [], "e la volta dopo si chiudono quelle")
prima = foto()
ver("chiave di Jack" in c.Comandi(vecchia).riprendi(PASSWORD)["no"] and foto() == prima, "una copia vecchia non riporta le chiavi di prima")
in_mano = c._riconosci
c._riconosci = lambda _s: None
ver("più vecchia" in c.Comandi(vecchia).riprendi(PASSWORD)["no"] and foto() == prima, "nemmeno se fossero buone tutte e due")
monca = altrove / "monca.jack"
monca.write_bytes(c.cifra({n: d for n, d in nuove.items() if n != c.FIRME[1]}, PASSWORD))
ver("tutte le chiavi" in c.Comandi(monca).riprendi(PASSWORD)["no"] and foto() == prima, "una copia incompleta non si usa")
c._riconosci, FINTE = in_mano, nuove
shutil.rmtree(c.CARTELLA)
ver("manca" in non_ci_riesce(lambda: c.apri(c.FIRME[0])) and "non ci sono chiavi" in c.Comandi().chiudi(PASSWORD, PASSWORD)["no"], "senza chiavi lo dice")
if os.name == "nt":
    ver(vero_windows(vero_windows(b"abc", True), False) == b"abc" and "account" in non_ci_riesce(lambda: vero_windows(b"non e' chiuso da questo account", False)),
        "Windows apre solo quello che ha chiuso lui")

# ------------------------------------------------------------------ la password, e che cosa si stampa
for p, d, va in (("corta", "corta", False), ("aaaaaaaaaaaaaaaa", "aaaaaaaaaaaaaaaa", False), (PASSWORD, "un'altra cosa ancora", False), (PASSWORD, PASSWORD + " ", True)):
    ver(bool(non_ci_riesce(lambda: c.password_ok(p, d))) != va, f"password {'buona' if va else 'da rifare'}: {p[:8]}...")
rifai()
r = subprocess.run([sys.executable, "-X", "utf8", str(RADICE / "scripts" / "cassaforte.py"), "--stato"], capture_output=True, text=True, encoding="utf-8", timeout=60)
ver(r.returncode == 0 and "in chiaro" in r.stdout and "segreto finto" not in r.stdout + r.stderr, "--stato dice che cosa c'e', mai il contenuto", r.stdout + r.stderr)

# ------------------------------------------------------------------ chi firma
import firma_android as fa  # noqa: E402

visto = {}


def finto(comando, **opzioni):
    visto.update(comando=comando, ingresso=opzioni.get("input", ""), file=sorted(p.name for p in pathlib.Path(comando[4]).parent.iterdir()))
    pathlib.Path(comando[5]).write_bytes(b"firmata")
    return subprocess.CompletedProcess(comando, 0, f"FIRMATO {fa.IMPRONTA} v1=true", "")


with tempfile.TemporaryDirectory() as t:
    veri = fa.scarica, fa.subprocess.run, fa.APKSIG_SHA256, fa.JAVA
    import hashlib

    fa.scarica, fa.APKSIG_SHA256, fa.JAVA = lambda _i: b"libreria", hashlib.sha256(b"libreria").hexdigest(), [pathlib.Path(sys.executable)]
    fa.subprocess.run = finto
    try:
        firmata = fa.firma(b"apk", pathlib.Path(t))
    finally:
        fa.scarica, fa.subprocess.run, fa.APKSIG_SHA256, fa.JAVA = veri
password, chiave = visto["ingresso"].splitlines()
ver(firmata == b"firmata" and base64.b64decode(chiave) == FINTE["jack-android-firma.p12"] and password.encode() == FINTE["jack-android-firma.password.txt"].strip(),
    "app Android: la chiave arriva a chi firma")
ver(visto["file"] == ["apksig.jar", "entrata.apk"] and not any("Jack-chiavi" in str(x) or "segreto" in str(x) for x in visto["comando"]),
    "e non passa dal disco ne' dai comandi", visto["comando"])
java = (RADICE / "mobile" / "firma" / "FirmaApk.java").read_text(encoding="utf-8")
ver("System.in" in java and "a[2]" not in java and "a[3]" not in java, "chi firma la legge dall'ingresso")
ver("apri(CHIAVE)" in (RADICE / "scripts" / "firma_aggiornamenti.py").read_text(encoding="utf-8"), "aggiornamenti per computer: dalla cassaforte")

# ------------------------------------------------------------------ l'icona del PC
spec = importlib.util.spec_from_file_location("app_jack_prova", RADICE / "scripts" / "scripts" / "app_jack.py")
aj = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aj)
aj.RADICE = PROVA
fatto = []
aj.identita_windows = lambda: None
aj.programma_online = lambda: type("Finto", (), {"main": staticmethod(lambda: fatto.append("online")), "sfondo": staticmethod(lambda: 7)})
aj.scegli_porta = lambda: (_ for _ in ()).throw(RuntimeError("qui"))
for testo, online in ((None, False), ("SITE_NAME=Jack\n", False), ("#JACK_ONLINE=1\n", False), ("JACK_ONLINE=0\n", False), ("SITE_NAME=Jack\r\nJACK_ONLINE='1'\r\n", True), ("JACK_ONLINE = 1\n", True)):
    (PROVA / ".env").unlink(missing_ok=True) if testo is None else (PROVA / ".env").write_bytes(testo.encode())
    fatto.clear()
    argomenti, sys.argv = sys.argv, ["app_jack.py"]
    qui = non_ci_riesce(aj.main, RuntimeError)
    sys.argv = argomenti
    ver((fatto == ["online"] and not qui) if online else (not fatto and qui == "qui"), f"icona: {testo!r} -> {'Jack online' if online else 'quello di qui'}", (fatto, qui))
ver(aj.sottofondo() == 7, "il sottofondo e' quello di prima")

# ------------------------------------------------------------------ la finestra
import pilota  # noqa: E402


async def finestra():
    async with pilota.Browser() as b:
        s = await b.scheda()
        for recupera, chiuse in ((False, False), (False, True), (True, False)):
            await s.apri("data:text/html;base64," + base64.b64encode(c.pagina().encode()).decode(), attesa=0.1)
            await s.valuta("""(() => { window.fatti = []; const no = [];
                window.pywebview = { api: { stato: async () => (%s), chiudi: async (a, b) => { fatti.push(["chiudi", a, b]); return a === "giusta" ? {} : { no: "Troppo facile" }; },
                    riprendi: async (a) => { fatti.push(["riprendi", a]); return a === "giusta" ? {} : { no: "La password non è quella giusta" }; },
                    salva: async () => { fatti.push(["salva"]); return { dove: "E:\\\\", qui: %s }; }, fine: () => fatti.push(["fine"]) } };
                dispatchEvent(new Event("pywebviewready")); })()""" % (json.dumps({"recupera": recupera, "chiuse": chiuse, "manca": recupera, "cartella": "Jack-chiavi"}), "true" if chiuse else "false"))
            await asyncio.sleep(0.2)
            r = await s.valuta("""(async () => { const v = (id) => { const e = document.getElementById(id); return !!e.offsetParent; }, t = (id) => document.getElementById(id).textContent, a = () => new Promise((f) => setTimeout(f, 60));
                const uno = { p2: v("p2"), vai: t("vai"), cosa: t("cosa") }; p1.value = "x"; p2.value = "x"; vai.click(); await a(); const due = { dice: t("dice"), classe: dice.className, dopo: v("dopo"), acceso: !vai.disabled };
                p1.value = p2.value = "giusta"; vai.click(); await a(); const tre = { prima: v("prima"), dopo: v("dopo"), riserva: v("riserva"), vuote: !p1.value && !p2.value };
                if (v("salva")) { salva.click(); await a(); } const dove4 = t("dove"); fine.click(); await a(); return { uno, due, tre, dove4, fatti, largo: document.documentElement.scrollWidth <= innerWidth }; })()""".replace("dice.className", 'document.getElementById("dice").className'))
            caso = "recupero" if recupera else "gia' chiuse" if chiuse else "prima volta"
            if not isinstance(r, dict) or "uno" not in r:
                ver(False, f"finestra, {caso}", r)
                continue
            ver(r["uno"]["p2"] != recupera and r["uno"]["vai"] == {"recupero": "Riprendi le chiavi", "gia' chiuse": "Fai una copia nuova", "prima volta": "Chiudi le chiavi"}[caso], f"finestra, {caso}: chiede il giusto", r["uno"])
            ver("no" in r["due"]["classe"] and r["due"]["dice"] and not r["due"]["dopo"] and r["due"]["acceso"], f"finestra, {caso}: se non va lo dice e si riprova", r["due"])
            ver(not r["tre"]["prima"] and r["tre"]["dopo"] and r["tre"]["riserva"] != recupera and r["tre"]["vuote"], f"finestra, {caso}: fatto, e la password sparisce", r["tre"])
            ver([f[0] for f in r["fatti"]] == ["riprendi", "riprendi", "fine"] if recupera else [f[0] for f in r["fatti"]] == ["chiudi", "chiudi", "salva", "fine"] and "E:" in r["dove4"]
                and ("ancora su questo PC" in r["dove4"]) == chiuse, f"finestra, {caso}: i pulsanti fanno il loro", (r["fatti"], r["dove4"]))
            ver(not s.errori and r["largo"], f"finestra, {caso}: niente storture", s.errori)
            ver(("manca una delle chiavi" in r["uno"]["cosa"]) == recupera, f"finestra, {caso}: dice che cosa succede", r["uno"])
        await s.apri("data:text/html;base64," + base64.b64encode(c.pagina().encode()).decode(), attesa=0.1)
        r = await s.valuta("""(async () => { window.pywebview = { api: { stato: async () => ({ recupera: false, manca: true, chiuse: false, cartella: "Jack-chiavi" }) } }; dispatchEvent(new Event("pywebviewready"));
            await new Promise((f) => setTimeout(f, 100)); return { cosa: cosa.textContent + come.textContent, modulo: !!modulo.offsetParent }; })()""")
        ver("manca una delle chiavi" in r["cosa"] and "Jack-chiavi" in r["cosa"] and not r["modulo"], "finestra, manca una chiave e non c'e' la copia: dice dove cercarla, e non chiede password", r)


ver("http" not in c.PAGINA.replace("http-equiv", ""), "la finestra non prende niente da internet")
if pilota.si_puo():
    asyncio.run(finestra())
else:
    print("--  qui un browser non parte: la finestra si prova altrove")
shutil.rmtree(PROVA, ignore_errors=True)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
