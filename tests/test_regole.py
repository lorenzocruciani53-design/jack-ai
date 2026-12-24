"""Le regole italiane chieste parlando di se' (app/regole.py, 23/12/2026): si riconoscono, e al motore di ricerca vanno solo le parole della regola.
Mai la frase: nomi, ditte, citta', importi e malattie restano qui. Niente rete, niente AI."""
import os, pathlib, sys, time
from datetime import datetime
os.environ.update(SECRET_KEY="k", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  MISTRAL_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", BRAVE_API_KEY="", AMMINISTRATORI="", SITE_URL="", RENDER_EXTERNAL_URL="", JACK_PERSONALE="")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import regole  # noqa: E402

ok = True
def chk(cosa, vero, extra=""):
    global ok
    if not vero:
        print("NO ", cosa, repr(extra)[:300])
    ok &= bool(vero)
ORA = datetime(2026, 12, 23, 18)
cerca = lambda f: regole.cosa_cercare(f, ORA)

SI = {
    "il mio capo mi può negare le ferie a luglio?": {"capo", "negare", "ferie"},
    "ho 74 anni, ogni quanto devo rinnovare la patente?": {"74 anni", "ogni quanto", "rinnovare", "patente"},
    "Mi hanno rubato il passaporto a Madrid, che devo fare": {"rubato", "passaporto"},
    "lavoro da otto mesi in un bar senza contratto, posso fare qualcosa?": {"senza", "contratto", "posso"},
    "quanto preavviso devo dare se lascio il posto dopo 6 anni": {"quanto", "preavviso", "devo", "6 anni"},
    "l'inquilino di mia madre non paga l'affitto da mesi, come lo mando via?": {"inquilino", "affitto", "mesi"},
    "posso scaricare dal 730 le spese del dentista di mio figlio?": {"730", "figlio", "posso"},
    "mia suocera è morta, chi paga la successione?": {"successione", "paga"},
    "ho preso una multa con l'autovelox ma guidava mio fratello. che faccio?": {"multa", "autovelox", "fratello"},
    "per la Turchia serve il visto?": {"turchia", "serve", "visto"},
    "se sto in malattia mi pagano tutto lo stipendio?": {"malattia", "stipendio"},
    "devo dichiarare i soldi che faccio vendendo vestiti usati": {"devo", "dichiarare"},
    "la garanzia vale anche se ho perso lo scontrino?": {"garanzia", "scontrino", "perso"},
    "i rumori molesti dei vicini dopo mezzanotte si possono denunciare?": {"rumori molesti", "denunciare"},
}
for f, parole in SI.items():
    r = cerca(f)
    chk(f"si cerca: {f}", r.endswith(" 2026") and all(p in r for p in parole), r)

NO = """ciao come stai?
che contratto è il bridge
scrivi una lettera di dimissioni per il 31 gennaio
mi prepari la disdetta dell'affitto?
traduci in inglese: il contratto scade a marzo
come si fa la carbonara?
quanto fa il 22% di iva su 350 euro se poi tolgo 20 euro di sconto?
ho il mutuo
domani vado in ferie, che bello
ricordami di pagare il bollo
che cosa ne pensi del mio testamento spirituale? è una poesia
quanti giorni mancano a natale?
come tolgo una macchia di vino dal divano?
ho mal di testa da due giorni
come si dice preavviso in inglese""".splitlines()
# Quello che esce non dice di che cosa si parla (le grondaie, le mail, il barbecue): cercarlo portava pagine a caso (24/12/2026).
NO += ["chi deve pulire i canali di scolo, io o l'inquilino?", "il datore di lavoro può guardare nel mio armadietto?", "il condominio può vietarmi il trampolino in giardino?", "l'inquilino non paga da due mesi, come lo mando via?"]
for f in NO:
    r = cerca(f)
    chk(f"non si cerca: {f}", not r or f.startswith(("che cosa ne pensi", "come si dice")), r)
for f, vero in {"ho 74 anni, ogni quanto devo rinnovare la patente?": True, "quando si paga l'imu?": True, "come funziona il tfr?": True, "quanto preavviso devo dare?": True, "la garanzia vale anche se ho perso lo scontrino?": True,
                "devo fare lo scontrino a chi compra i miei quadri?": False, "mia zia è morta, chi paga la successione?": False, "posso detrarre l'abbonamento della metro?": False}.items():
    chk(f"dice tutto: {vero}: {f}", regole.basta(f) is vero and cerca(f), cerca(f))
# Un racconto da cui escono solo parole qualunque: meglio niente che pagine su un'altra cosa (24/12/2026).
for f in ("mia suocera dorme sul divano da quando russo come un trattore, e di giorno sbadiglio pure al semaforo: che posso fare?", "ho visto dei puntini rossi sulla pancia di mia figlia dopo la piscina, dobbiamo preoccuparci?",
          "le ceneri del nonno le vorremmo spargere sul lago dove pescava, che permesso serve?"):
    chk(f"dicono troppo poco: {f[:45]}…", cerca(f) == "", cerca(f))
chk("i nomi e gli importi non contano", cerca("Brambilla della Verdolini mi deve 1.234,50 euro: posso rifiutare gli straordinari?") != "", cerca("Brambilla della Verdolini mi deve 1.234,50 euro: posso rifiutare gli straordinari?"))
chk("TUTTO MAIUSCOLO e' una domanda come le altre", cerca("IL CAPO MI PUO' NEGARE LE FERIE?") != "")
chk("un posto rimasto fuori: non basta", regole.basta("per Reykjavik serve il passaporto?") is False)
chk("un testo incollato non si cerca", not cerca("che vuol dire questa clausola?\n\n" + "Il conduttore si obbliga a versare la caparra entro trenta giorni dalla firma del contratto. " * 3))

# Quello che e' di chi scrive non esce mai, nemmeno insieme a una regola.
SEGRETI = {
    "Mario Brambilla della ditta Verdolini di Cremona mi ha licenziato per la malattia, ho un tumore al seno: che preavviso mi spetta?":
        ("mario", "brambilla", "verdolini", "cremona", "tumore", "seno", "ditta"),
    "guadagno 1.850 euro al mese all'Esselunga di via Mazzini 12 e sono incinta, posso avere il congedo?": ("1.850", "1850", "esselunga", "mazzini", "12", "incinta"),
    "il mio codice fiscale BRMMRA80A01F205X è sbagliato sulla tessera sanitaria, come lo cambio? la mia mail è mario@esempio.it": ("brmmra", "mario", "esempio", "@"),
    "mia figlia Anna ha tentato il suicidio, posso usare i permessi della 104?": ("anna", "suicidio", "tentato"),
    "Giulia mi tradisce con Paolo e voglio il divorzio, quanto dura?": ("giulia", "paolo", "tradisce"),
}
for f, segreti in SEGRETI.items():
    r = cerca(f)
    chk(f"si cerca la regola: {f[:50]}…", r, r)
    chk(f"non esce niente di suo: {f[:50]}…", not any(s in r for s in segreti), r)
# Per costruzione: qualunque frase, escono solo parole degli elenchi, eta', durate e l'anno.
import re  # noqa: E402
for f in [*SI, *SEGRETI]:
    resto = regole._ESCE.sub(" ", regole._DURATA.sub(" ", cerca(f).removesuffix(" 2026")))
    chk(f"solo parole degli elenchi: {f[:40]}…", not resto.strip(), resto)
chk("al massimo tredici parole e l'anno", len(cerca("posso devo quando quanto come entro contratto ferie permessi malattia congedo tfr naspi preavviso dimissioni multa ricorso affitto caparra?").split()) <= 16)
da = time.perf_counter()
for f in ("contratto? " * 60, "a" * 700, "quanto " * 100, "12 anni " * 80 + "patente?", "l'" * 340 + "ferie?"):
    cerca(f)
for f in list(SI) * 5:
    cerca(f)
chk("e' svelto", time.perf_counter() - da < 0.6, time.perf_counter() - da)
for f in (None, "", 7, ["ferie?"], "?"):
    chk(f"niente da cercare: {f!r}", cerca(f) == "")
print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
