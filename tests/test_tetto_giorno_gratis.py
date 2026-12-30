"""Gratis: oltre alle barre (6 ore e settimana) c'e' un tetto al giorno, perche' le quote dei servizi AI gratuiti sono
in comune per tutto Jack. Riparte a mezzanotte, il credito restituito torna anche nel conto del giorno, e chi paga non
ha tetto al giorno."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", PIANI_ASSEGNATI="piero:plus", ANTHROPIC_API_KEY="", TETTO_GIORNO_GRATIS="12")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
from datetime import datetime
from app import users, piani, preferenze, crediti, pagamenti
pagamenti.vendita_aperta = lambda: True  # la frase propone Plus solo se si puo' prendere

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

for nome in ("anna", "piero"):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
preferenze.aggiorna_interni("anna", lambda d: d.__setitem__("_prova", {"piano": "plus", "fino": "2000-01-01T00:00:00+00:00"}))
ADESSO = [datetime(2030, 3, 13, 9, 0, tzinfo=piani._fuso()).timestamp()]  # mercoledi'
crediti._ora = lambda: ADESSO[0]

def manda(nome, n):
    fatti, errore = 0, None
    for _ in range(n):
        try:
            crediti.prenota_messaggio(nome); fatti += 1
        except crediti.Esauriti as exc:
            errore = str(exc); break
    return fatti, errore

chk("anna e' su Gratis, col tetto al giorno", piani.piano_di("anna") == "gratis" and crediti.CREDITI["gratis"]["giorno"] == 12)
fatti, errore = manda("anna", 20)
chk("al massimo 12 messaggi oggi, anche con la batteria piena", fatti == 12, fatti)
chk("il messaggio dice che l'uso riparte a mezzanotte e propone Plus",
    errore and "Hai finito l'uso di oggi" in errore and "mezzanotte" in errore and "Plus" in errore, errore)
s = crediti.stato("anna")
chk("stato: 0 rimasti oggi, la settimana conta i 12", s.get("giorno_rimasti") == 0 and s["settimana_rimasti"] == crediti.CREDITI["gratis"]["settimana"] - 12, s)
crediti.restituisci_messaggio("anna")
chk("un credito restituito torna anche nel giorno", crediti.stato("anna").get("giorno_rimasti") == 1)
ADESSO[0] += 4 * 3600  # stesso giorno, batteria ricaricata: il tetto del giorno resta
fatti, _ = manda("anna", 5)
chk("stesso giorno: solo quello restituito", fatti == 1, fatti)
ADESSO[0] = datetime(2030, 3, 14, 0, 1, tzinfo=piani._fuso()).timestamp()  # mezzanotte passata
fatti, _ = manda("anna", 5)
chk("dopo mezzanotte si riparte", fatti == 5 and crediti.stato("anna")["giorno_rimasti"] == 7, fatti)
fatti, _ = manda("piero", 40)
chk("chi paga (Plus) non ha tetto al giorno", fatti == 40 and "giorno_rimasti" not in crediti.stato("piero"), fatti)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
