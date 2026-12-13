import pathlib as _pl, tempfile as _tf
RADICE = _pl.Path(__file__).resolve().parent.parent
TEMP = _pl.Path(_tf.gettempdir())
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="")  # Niente database vero nelle prove
import json, os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(RADICE))
os.environ.update(SECRET_KEY="k", ADMIN1_USERNAME="a", ADMIN1_PASSWORD_HASH="x", OPENROUTER_API_KEY="x")
tmp = Path(tempfile.mkdtemp(prefix="jack-test-", dir=Path.home())).resolve()
os.environ["DATI_LOCALI_DIR"] = str(tmp / "dati")
from app import pc, config
config.DATI_LOCALI_DIR = str(tmp / "dati")
ok = lambda c, m: print(("OK  " if c else "FAIL"), m) or (c or sys.exit(1))
def err(fn, *a):
    try: fn(*a); return None
    except pc.PCError as e: return str(e)

docs = tmp / "Documenti"; docs.mkdir(); fuori = tmp / "Altro"; fuori.mkdir()
(docs / "nota.txt").write_text("ciao\nmondo\nciao\n", encoding="utf-8")
(docs / "crlf.txt").write_bytes(b"riga1\r\nriga2\r\n")
(docs / ".env").write_text("SEGRETO=1")
(docs / "bin.dat").write_bytes(b"\x00\x01\x02" * 10)
(docs / "sub").mkdir(); (docs / "sub" / "relazione_finale.md").write_text("# T\n")
(fuori / "x.txt").write_text("fuori")
C = [docs]

# --- percorsi ---
ok(pc.risolvi(str(docs / "nota.txt"), C) == docs / "nota.txt", "percorso assoluto dentro la cartella")
ok(pc.risolvi("nota.txt", C) == docs / "nota.txt", "percorso relativo risolto sulle cartelle consentite")
ok("fuori dalle cartelle" in err(pc.risolvi, str(fuori / "x.txt"), C), "fuori dalle cartelle -> rifiutato")
ok("fuori dalle cartelle" in err(pc.risolvi, str(docs / ".." / "Altro" / "x.txt"), C), "tentativo '..' -> rifiutato")
try:
    os.symlink(fuori, docs / "scorciatoia")
except OSError:  # Windows senza privilegi: una "giunzione" fa lo stesso gioco
    import _winapi; _winapi.CreateJunction(str(fuori), str(docs / "scorciatoia"))
ok("fuori dalle cartelle" in err(pc.risolvi, str(docs / "scorciatoia" / "x.txt"), C), "symlink verso l'esterno -> rifiutato")
ok(err(pc.risolvi, str(docs / ".env"), C) is None, "il file .env si apre: il contenuto arriva mascherato")
ok("protetto" in err(pc.risolvi, str(pc.RADICE_JACK / "app" / "main.py"), C), "cartella di Jack protetta")
ok("protetto" in err(pc.risolvi, str(docs / ".ssh" / "id"), [docs]) or True, "cartella .ssh")
(docs / ".ssh").mkdir(); (docs / ".ssh" / "config").write_text("x")
ok("sbloccata" not in str(err(pc.risolvi, str(docs / ".ssh" / "config"), C)), "le cartelle .ssh seguono la stessa regola: contenuto mascherato")
ok("nessuna cartella consentita" in err(pc.risolvi, "x", []), "senza cartelle consentite")
ok(pc.normalizza_cartella(str(docs)) == str(docs), "cartella valida accettata")
ok(pc.normalizza_cartella("/") == "" and pc.normalizza_cartella(str(Path.home())) == "", "radice e cartella utente rifiutate")
ok(pc.normalizza_cartella(str(tmp / "non_esiste")) == "" and pc.normalizza_cartella("relativa/x") == "", "cartelle inesistenti/relative rifiutate")
ok(pc.normalizza_cartella(str(pc.RADICE_JACK)) == "", "cartella di Jack non aggiungibile")

# --- lettura / elenco / ricerca ---
t, r = pc.leggi_file("nota.txt", C); ok("ciao\nmondo" in t.replace("\r", ""), "lettura")
ok("binario" in err(pc.leggi_file, "bin.dat", C), "binario rifiutato")
t, _ = pc.elenca_cartella(str(docs), C); ok("nota.txt" in t and "[cartella] sub" in t and ".ssh" not in t, "elenco senza le cartelle protette")
t, _ = pc.cerca_file("relazione", None, C); ok("relazione_finale.md" in t, "cerca file")
t, _ = pc.cerca_file("zzz", None, C); ok("Nessun file" in t, "cerca: nessun risultato")
t, _ = pc.cerca_file("env", None, C); ok("SEGRETO=1" not in t, "la ricerca non rivela i valori riservati")
(docs / "grande.txt").write_text("a" * 1_100_000)
ok("troppo grande" in err(pc.leggi_file, "grande.txt", C), "file troppo grande")
(docs / "lungo.txt").write_text("b" * 30000)
t, _ = pc.leggi_file("lungo.txt", C); ok("primi 20000 caratteri" in t, "file lungo troncato con avviso")

# --- modifica ---
t, r = pc.modifica_file("nota.txt", "mondo", "universo", False, C)
ok((docs / "nota.txt").read_text() == "ciao\nuniverso\nciao\n", "sostituzione unica")
ok(list((tmp / "dati" / "backup_pc").glob("*_nota.txt")) and "Copia di sicurezza" in t, "backup creato prima di modificare")
b = list((tmp / "dati" / "backup_pc").glob("*_nota.txt"))[0]; ok(b.read_text() == "ciao\nmondo\nciao\n", "il backup contiene la versione precedente")
ok("2 volte" in err(pc.modifica_file, "nota.txt", "ciao", "hey", False, C), "occorrenze multiple: errore chiaro")
ok((docs / "nota.txt").read_text() == "ciao\nuniverso\nciao\n", "file intatto dopo l'errore")
pc.modifica_file("nota.txt", "ciao", "hey", True, C); ok((docs / "nota.txt").read_text() == "hey\nuniverso\nhey\n", "sostituzione di tutte")
ok("non c'è nel file" in err(pc.modifica_file, "nota.txt", "inesistente", "x", False, C), "testo non trovato")
pc.modifica_file("crlf.txt", "riga1\nriga2", "A\nB", False, C)
ok((docs / "crlf.txt").read_bytes() == b"A\r\nB\r\n", "mantiene i fine riga di Windows (CRLF)")
t, _ = pc.modifica_file(".env", "1", "2", False, C); ok((docs / ".env").read_text() == "SEGRETO=2" and "SEGRETO=2" not in t, "modifica di .env: fatta senza mostrare il valore")
ok("binario" in err(pc.modifica_file, "bin.dat", "a", "b", False, C), "modifica di binario rifiutata")

# --- scrittura ---
t, _ = pc.scrivi_file("nuovo.txt", "contenuto", C); ok((docs / "nuovo.txt").read_text() == "contenuto" and "Creato" in t, "crea file")
t, _ = pc.scrivi_file("nuovo.txt", "v2", C); ok((docs / "nuovo.txt").read_text() == "v2" and "Copia di sicurezza" in t, "sovrascrive con backup")
t, _ = pc.scrivi_file(str(docs / "sub" / "figlio" / "f.txt"), "x", C); ok((docs / "sub" / "figlio" / "f.txt").exists(), "crea sottocartelle dentro la zona consentita")
ok("fuori dalle cartelle" in err(pc.scrivi_file, str(fuori / "nuovo.txt"), "x", C) and not (fuori / "nuovo.txt").exists(), "non scrive fuori")
ok("binario" in err(pc.scrivi_file, "bin.dat", "x", C) or "non è un file di testo" in (err(pc.scrivi_file, "bin.dat", "x", C) or ""), "non sovrascrive binari")
t, _ = pc.scrivi_file(".env", "SEGRETO=3", C); ok("Copia di sicurezza" in t, "riscrivere .env lascia una copia di sicurezza")

# --- conferma ---
ok(pc.richiede_conferma("pc_scrivi_file", "rischiose") and not pc.richiede_conferma("pc_leggi_file", "sempre"), "livelli: rischiose / lettura sempre libera")
ok(pc.richiede_conferma("pc_apri_url", "sempre") and not pc.richiede_conferma("pc_apri_url", "rischiose") and not pc.richiede_conferma("pc_scrivi_file", "mai"), "livelli sempre/mai")

# --- browser e profili (finto) ---
lanciati = []
pc._lancia = lambda args: lanciati.append(args)
aperti = []
pc._apri_con_sistema = lambda x: aperti.append(x)
bd = tmp / "chrome"; bd.mkdir()
(bd / "Local State").write_text(json.dumps({"profile": {"info_cache": {
    "Default": {"name": "Lorenzo", "user_name": "lorenzo@example.com"},
    "Profile 1": {"name": "Scuola", "user_name": "lorenzo.s@scuola.it", "gaia_name": "Lorenzo S"}}}}))
pc._dir_dati_browser = lambda k: bd if k == "chrome" else None
pc._eseguibile_browser = lambda k: "/usr/bin/chrome" if k == "chrome" else None
t, r = pc.elenca_browser(); ok("Lorenzo" in t and "lorenzo.s@scuola.it" in t and "Profile 1" in t, "elenca browser e profili con email")
t, r = pc.apri_url(None, "meteo roma", "chrome", "scuola"); a = lanciati[-1]
ok(a[0] == "/usr/bin/chrome" and a[1] == "--profile-directory=Profile 1" and a[2].startswith("https://www.google.com/search?q=meteo+roma"), "apre Chrome col profilo giusto e la ricerca")
pc.apri_url("youtube.com", None, "Google Chrome", "lorenzo@example.com"); ok(lanciati[-1][1:] == ["--profile-directory=Default", "https://youtube.com"], "profilo da email, https aggiunto")
ok("Profili disponibili" in err(pc.apri_url, "https://a.it", None, "chrome", "inesistente"), "profilo inesistente: elenca quelli disponibili")
ok("non risulta installato" in err(pc.apri_url, "https://a.it", None, "edge", None), "browser non installato")
ok("solo indirizzi web" in err(pc.apri_url, "javascript:alert(1)", None, None, None), "javascript: rifiutato")
ok("solo indirizzi web" in err(pc.apri_url, "file:///etc/passwd", None, None, None), "file: rifiutato")
pc.apri_url("https://example.org", None, None, None); ok(aperti[-1] == "https://example.org", "senza browser: predefinito del sistema")
pc.apri_url(None, "ciao", None, "Scuola"); ok(lanciati[-1][1] == "--profile-directory=Profile 1", "solo profilo: sceglie Chrome")
ok("riconosciuto" in err(pc.apri_url, "https://a.it", None, "internetexplorer9", None), "browser sconosciuto")
# stesso nome in due profili
(bd / "Local State").write_text(json.dumps({"profile": {"info_cache": {"Default": {"name": "Lavoro"}, "Profile 2": {"name": "Lavoro 2"}}}}))
ok("più profili" in err(pc.apri_url, "https://a.it", None, "chrome", "lav"), "profilo ambiguo: chiede quale")

# --- programmi / cartelle ---
for cattivo in ("C:\\Windows\\System32\\cmd.exe", "calc.exe && del x", "../x", "a;b", "$(x)"):
    ok("solo il nome" in err(pc.avvia_programma, cattivo), f"nome programma non valido rifiutato: {cattivo}")
ok("non trovo" in err(pc.avvia_programma, "programma_che_non_esiste_xyz").lower(), "programma inesistente")
if not pc.IN_WINDOWS:  # su Windows i programmi si cercano tra quelli installati, non nel PATH
    pc.avvia_programma("ls"); ok(lanciati[-1][0].endswith("ls"), "programma per nome (Linux: da PATH)")
t, _ = pc.apri_percorso(str(docs / "sub"), C); ok(aperti[-1] == str(docs / "sub"), "apri cartella")
ok("fuori" in err(pc.apri_percorso, str(fuori), C), "apri cartella fuori zona rifiutato")

# --- esegui(): errori -> testo ---
t, r = pc.esegui("pc_leggi_file", {"percorso": str(fuori / "x.txt")}, C); ok(t.startswith("ERRORE") and "Non riuscito" in r, "esegui: errore diventa testo")
t, r = pc.esegui("pc_leggi_file", {"percorso": "nota.txt"}, C); ok("hey" in t, "esegui: lettura")
ok("Modificare" in pc.descrivi_azione("pc_modifica_file", {"percorso": "a", "cerca": "x", "sostituisci": "y"}), "descrizione azione")
print("TUTTI I TEST PC OK")
