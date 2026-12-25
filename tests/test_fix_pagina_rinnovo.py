"""Correzione del 20/12/2026 al messaggio che compare tornando dal pagamento di un abbonamento
(static/impostazioni.js, ritornoPagamento). Prima diceva sempre «Si rinnova da solo ogni mese», anche a chi aveva
appena scelto di pagare ogni anno. Ora la pagina rilegge l'account (il server dice gia' se l'abbonamento e' annuale:
pagamenti.abbonamento.annuale in /api/whoami) e scrive «ogni anno» o «ogni mese»; se quella lettura non riesce non
dice ogni quanto si rinnova, cosi' non scrive mai una cosa che puo' essere falsa.
Qui non si tocca niente dei piani, dei prezzi o di Stripe: si guarda solo il messaggio.
Niente browser e niente servizi veri: il server gira in memoria, la regola scritta nella pagina e' ricopiata in
python e provata con i dati veri che il server manda."""
import os, pathlib, re, sys
from datetime import datetime, timedelta, timezone
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test userebbe i servizi veri.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", ANTHROPIC_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="",
                  BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="",
                  R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="", AMMINISTRATORI="", PIANI_ASSEGNATI="", SITE_URL="")
import importlib.util
from fastapi.testclient import TestClient
from app import config, main, preferenze, users
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


# ---------------------------------------------------------------- il dato che il server manda gia'
def entra(nome):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)
    c = TestClient(main.app, follow_redirects=False)
    c.post("/login", data={"username": f"{nome}@esempio.it", "password": "password-123"})
    return c


def account_con(nome: str, abbonamento: dict | None) -> dict:
    """Quello che /api/whoami risponde a una persona con quell'abbonamento salvato."""
    c = entra(nome)
    if abbonamento:
        preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_abbonamento", dict(abbonamento)))
    r = c.get("/api/whoami")
    assert r.status_code == 200, r.text
    return r.json()


tra_un_po = (datetime.now(timezone.utc) + timedelta(days=20)).isoformat()
annuale = account_con("ada.anno", {"piano": "plus", "stato": "active", "fine": tra_un_po, "annuale": True})
mensile = account_con("mino.mese", {"piano": "pro", "stato": "active", "fine": tra_un_po})
nessuno = account_con("nino.niente", None)
ver(annuale["pagamenti"]["abbonamento"]["annuale"] is True and annuale["pagamenti"]["abbonamento"]["piano"] == "plus",
    "server: /api/whoami dice che l'abbonamento e' annuale", annuale["pagamenti"].get("abbonamento"))
ver(mensile["pagamenti"]["abbonamento"]["annuale"] is False, "server: per quello mensile dice di no", mensile["pagamenti"].get("abbonamento"))
ver(nessuno["pagamenti"]["abbonamento"] is None, "server: chi non ha un abbonamento non ne ha uno finto", nessuno["pagamenti"].get("abbonamento"))

# ---------------------------------------------------------------- la regola scritta nella pagina
imp = (RADICE / "static" / "impostazioni.js").read_text(encoding="utf-8")
ritorno = imp[imp.index("async function ritornoPagamento() {"):]
inizio = ritorno.index("if (d.pagato || d.attivo || d.salvata) {")
blocco = ritorno[inizio:ritorno.index('return apri(d.ricarica ? "credito" : "abbonamento");', inizio)]
REGOLE = ['await richieste.get("/api/whoami");', "const prima = account;", "await annunciaAccount();",
          'const ab = d.tipo === "abbonamento" && account !== prima ? account?.pagamenti?.abbonamento : null;',
          'const ogni = !ab ? "" : ab.annuale ? "anno" : "mese";', 'avviso(d.tipo === "abbonamento" && ogni === "anno" ? (d.paghi_dal ? `', ': d.tipo === "abbonamento" && ogni === "mese" ? (d.paghi_dal ? `',
          ': d.tipo === "abbonamento" ? (d.paghi_dal ? `']
posti = [blocco.find(r) for r in REGOLE]
ver(all(p >= 0 for p in posti) and posti == sorted(posti), "pagina: prima rilegge l'account, poi sceglie la frase (anno, mese, o nessuno dei due)",
    [r for r, p in zip(REGOLE, posti) if p < 0] or posti)
cambi = re.findall(r"(?<!const )(?<![\w.])account = [^;]*", imp)
ver(cambi == ["account = {}", "account = r.dati"] and "if (r.ok) { account = r.dati;" in imp,
    "pagina: «account» cambia solo quando una lettura riesce (cosi' si capisce se quella fresca e' riuscita)", cambi)
frasi = re.findall(r"`(Fatto: ora hai [^`]*)`", blocco)
anno = [f for f in frasi if "ogni anno" in f]
mese = [f for f in frasi if "ogni mese" in f]
senza = [f for f in frasi if "ogni " not in f]
ver(len(frasi) == 6 and len(anno) == len(mese) == len(senza) == 2, "pagina: sei frasi intere (anno, mese, senza periodo; con e senza i giorni gratis)", frasi)
ver(all(sum("paghi_dal" in f for f in gruppo) == 1 for gruppo in (anno, mese, senza)), "pagina: ogni gruppo ha la frase per chi e' ancora in prova e quella per chi paga subito")
codice = "\n".join(r for r in blocco.splitlines() if not r.strip().startswith("//"))  # senza le righe di commento
ver(codice.count("ogni mese") == 2 and codice.index('ogni === "mese"') < codice.index("ogni mese")
    and codice.count("ogni anno") == 2 and codice.index('ogni === "anno"') < codice.index("ogni anno"),
    "pagina: «ogni mese» si scrive solo se l'abbonamento e' davvero mensile")


def messaggio(d: dict, fresco: dict | None) -> str:
    """La regola qui sopra, in python. fresco: l'account riletto dopo la conferma (None se la lettura non e' riuscita)."""
    ab = ((fresco.get("pagamenti") or {}).get("abbonamento") if fresco is not None else None) if d["tipo"] == "abbonamento" else None
    ogni = "" if not ab else "anno" if ab.get("annuale") else "mese"
    gruppo = anno if ogni == "anno" else mese if ogni == "mese" else senza
    frase = next(f for f in gruppo if ("paghi_dal" in f) == bool(d.get("paghi_dal")))
    return frase.replace("${nomePiano(d.piano)}", d["piano"].capitalize()).replace("${d.paghi_dal}", d.get("paghi_dal") or "")


ver(messaggio({"tipo": "abbonamento", "piano": "plus"}, annuale) == "Fatto: ora hai Plus. Si rinnova da solo ogni anno, e lo disdici quando vuoi.",
    "abbonamento annuale appena fatto: «si rinnova da solo ogni anno»", messaggio({"tipo": "abbonamento", "piano": "plus"}, annuale))
ver(messaggio({"tipo": "abbonamento", "piano": "pro"}, mensile) == "Fatto: ora hai Pro. Si rinnova da solo ogni mese, e lo disdici quando vuoi.",
    "abbonamento mensile: «ogni mese», come prima")
ver(messaggio({"tipo": "abbonamento", "piano": "plus", "paghi_dal": "9 gennaio"}, annuale)
    == "Fatto: ora hai Plus. Fino al 9 gennaio è ancora gratis, poi si rinnova da solo ogni anno. Lo disdici quando vuoi.",
    "annuale scelto durante la prova gratuita: «poi si rinnova da solo ogni anno»")
ver(messaggio({"tipo": "abbonamento", "piano": "plus", "paghi_dal": "9 gennaio"}, mensile)
    == "Fatto: ora hai Plus. Fino al 9 gennaio è ancora gratis, poi si rinnova da solo ogni mese. Lo disdici quando vuoi.",
    "mensile scelto durante la prova gratuita: «ogni mese», come prima")
ver(messaggio({"tipo": "abbonamento", "piano": "max"}, None) == "Fatto: ora hai Max. Si rinnova da solo, e lo disdici quando vuoi."
    and messaggio({"tipo": "abbonamento", "piano": "max", "paghi_dal": "9 gennaio"}, nessuno)
    == "Fatto: ora hai Max. Fino al 9 gennaio è ancora gratis, poi si rinnova da solo. Lo disdici quando vuoi.",
    "account non riletto, o abbonamento non ancora visibile: la frase non dice ogni quanto (mai una cosa falsa)")
ver('if (d.tipo === "crediti") { window.JackCredito?.tornato(lavoro, stile); return lavoro ? undefined : apri("credito"); }' in blocco
    and 'd.ricarica ? "Carta salvata: la ricarica da sola è accesa." : "Carta salvata."' in blocco,
    "il credito lo dice la pagina Credito (o la scheda del lavoro), e la carta salvata dice se la ricarica da sola e' accesa")

# Le frasi nuove sono frasi intere: chi raccoglie le frasi da tradurre (scripts/estrai_frasi.py) le trova tutte.
estrattore = RADICE / "scripts" / "estrai_frasi.py"
if estrattore.exists():
    spec = importlib.util.spec_from_file_location("estrai_frasi_per_test", estrattore)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)  # definisce solo funzioni: il file delle frasi lo scrive solo se lanciato a mano
    estratte = set(modulo.frasi())
    attese = {re.sub(r"\$\{[^}]*\}", "{}", f) for f in frasi}
    ver(attese <= estratte, "le sei frasi sono intere: finiscono tutte tra quelle da tradurre", sorted(attese - estratte))
else:
    print("OK   (scripts/estrai_frasi.py non c'e': salto il controllo sulle frasi da tradurre)")

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
