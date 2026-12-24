"""Correzioni del 20/12/2026 alle richieste «a vuoto» della pagina della chat (static/lavori.js; il battito di
static/impostazioni.js controllato e lasciato com'era). Prima, con Jack aperto e fermo, i lavori in sottofondo si
controllavano ogni 30 secondi anche senza lavori, anche con la pagina nascosta, piu' quattro volte dopo ogni
messaggio. Ora:
- si controlla spesso (ogni 3 o 6 secondi) solo se un lavoro e' davvero in corso;
- senza lavori, un giro ogni 2 minuti;
- con la pagina nascosta, mai (si riparte appena torni);
- dopo un messaggio, una volta mentre Jack risponde e una appena ha finito.
Niente browser: si leggono gli script e si rifanno i conti delle richieste con i numeri scritti li'."""
import os, pathlib, re, sys
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test userebbe i servizi veri.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="")
from app import config, dispositivi
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


leggi = lambda nome: (RADICE / "static" / nome).read_text(encoding="utf-8")  # noqa: E731
lavori, imp = leggi("lavori.js"), leggi("impostazioni.js")

# ---------------------------------------------------------------- il giro dei lavori
giro = lavori[lavori.index("async function aggiorna() {"):lavori.index('document.getElementById("form-invio")')]
ferma, nascosta, chiede = giro.find("clearTimeout(timer);"), giro.find("if (document.hidden) return;"), giro.find('fetch("/api/lavori"')
ver(0 < ferma < nascosta < chiede, "pagina nascosta: il giro si ferma prima di chiedere qualcosa al server (e non si riprogramma)", (ferma, nascosta, chiede))
ver("if (document.hidden) { timer = setTimeout(" not in lavori, "non resta il vecchio giro che continuava anche da nascosta")
m = re.search(r"timer = setTimeout\(aggiorna, lavori\.some\(gira\) \? \(aperto \? (\d+) : (\d+)\) : (\d+)\);", giro)
ver(m is not None, "il prossimo giro dipende dal fatto che un lavoro sia in corso")
aperto, chiuso, fermo = (int(x) for x in m.groups()) if m else (0, 0, 0)
ver(aperto == 3000 and chiuso == 6000, "con un lavoro in corso: ogni 3 secondi col pannello aperto, ogni 6 se e' chiuso", (aperto, chiuso))
ver(fermo == 120000, "senza lavori in corso: un giro ogni 2 minuti (prima ogni 30 secondi)", fermo)
ver('const gira = (l) => l.stato === "in_corso" || l.stato === "interrotto";' in lavori,
    "«in corso» vuol dire un lavoro che gira o che sta per ripartire: quelli finiti, falliti, in attesa o in pausa non fanno correre il giro")
ver(giro.count("setTimeout(aggiorna") == 1 and giro.count("clearTimeout(timer);") == 1, "un solo giro alla volta: ogni giro cancella quello in programma e ne programma uno")
ver(not re.search(r"\b30000\b", lavori), "nessun controllo ogni 30 secondi rimasto")

# Dopo un messaggio: due controlli (prima quattro), e l'evento che li fa partire esiste davvero.
dopo = lavori[lavori.index('document.getElementById("form-invio")'):]
ver('document.getElementById("form-invio")?.addEventListener("submit", () => { setTimeout(aggiorna, 8000); });' in dopo
    and 'window.addEventListener("jack-risposta", () => { setTimeout(aggiorna, 1500); });' in dopo and "forEach((ms) => setTimeout(aggiorna, ms))" not in lavori,
    "dopo un messaggio si guarda una volta mentre Jack risponde e una appena ha finito")
ver(dopo.count("setTimeout(aggiorna") == 2, "e basta: niente altri controlli a tempo", dopo.count("setTimeout(aggiorna"))
ver('window.dispatchEvent(new CustomEvent("jack-risposta"' in leggi("chat-invio.js"), "la pagina avvisa davvero quando Jack ha finito di rispondere")
ver('document.addEventListener("visibilitychange", () => { if (!document.hidden) aggiorna(); });' in dopo, "tornando sulla pagina il giro riparte subito")
ver('<form id="form-invio">' in leggi("chat.html") and 'src="/static/lavori.js"' in leggi("chat.html"), "la pagina della chat carica lavori.js e ha quel modulo d'invio")


def richieste(minuti: int, ogni_ms: int, messaggi: int = 0, per_messaggio: int = 0) -> int:
    """Quante richieste fa una scheda aperta in tot minuti: una subito, poi una a ogni giro, piu' quelle dopo i messaggi."""
    return 1 + (minuti * 60000) // ogni_ms + messaggi * per_messaggio


prima, adesso = richieste(60, 30000, 20, 4), richieste(60, fermo or 1, 20, dopo.count("setTimeout(aggiorna"))
ver(prima == 201 and adesso == 71, "un'ora di Jack aperto con 20 messaggi e nessun lavoro: da 201 richieste a 71", (prima, adesso))
ver(richieste(60, fermo or 1) == 31, "un'ora di Jack aperto e fermo: 31 richieste (prima 121); con la pagina nascosta: nessuna", richieste(60, fermo or 1))

# ---------------------------------------------------------------- il battito (impostazioni.js): controllato, lasciato com'era
battito = imp[imp.index("// Battito: conta il tempo solo se Jack e' in primo piano"):imp.index("// ================================================================ Piano")]
m = re.search(r"setInterval\(\(\) => \{ if \(!document\.hidden && Date\.now\(\) - ultimaMossa < 5 \* 60000\) presenza\((\d+)\); \}, (\d+)\);", battito)
ver(m is not None and m.group(1) == "60" and m.group(2) == "60000", "battito: uno al minuto, solo con la pagina in vista e se la stai usando (mai da nascosta)")
ver("} catch { /* senza rete: si riprova al prossimo giro */ }" in battito and battito.count('fetch("/api/presenza"') == 1,
    "battito: senza rete non succede niente, si riprova al giro dopo")
# Il server considera chiusa l'app che non si fa sentire per FERMO_DOPO secondi: il battito deve restare piu' fitto di cosi'.
ver(dispositivi.FERMO_DOPO >= 2 * 60, "battito: il server aspetta almeno due battiti prima di considerare chiusa l'app", dispositivi.FERMO_DOPO)
ver("min(60, int(" in (RADICE / "app" / "rotte_account.py").read_text(encoding="utf-8"), "battito: il server non conta mai piu' di un minuto per battito")

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
