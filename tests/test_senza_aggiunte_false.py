"""Le aggiunte che rovinavano una risposta giusta (30/12/2026): citazioni e telefoni a memoria, titoli da riempire, «domani» che era oggi, un reclamo che chiede quello che non spetta.

Da lanciare con: python tests/test_senza_aggiunte_false.py"""
import os
import sys
from datetime import date, datetime
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
for nome in ("SUPABASE_URL", "SUPABASE_KEY", "DATI_LOCALI"):
    os.environ[nome] = ""
sys.stdout.reconfigure(encoding="utf-8")
from app import campi, cielo, formato, premesse, senza_prove, tempo  # noqa: E402

ko = 0


def chk(nome, ok, cosa=""):
    global ko
    ko += not ok
    print(("ok   " if ok else "FAIL ") + nome + ("" if ok else f"  → {cosa!r}"))


P = senza_prove.pulita
chk("via l'articolo a memoria", P("Vi spettano due terzi (art. 542 c.c.) in tutto.", "") == "Vi spettano due terzi in tutto.", P("Vi spettano due terzi (art. 542 c.c.) in tutto.", ""))
chk("resta se sta nel manuale", "(art. 537" in P("Vi spettano due terzi (art. 537 c.c.).", "Soli figli: articolo 537, due terzi."))
chk("resta se chiede la legge", "(art. 542" in P("Due terzi (art. 542 c.c.).", "", "che articolo lo dice?"))
chk("decreto con l'anno", P("Non serve più: la legge (art. 3-bis DL 71/2011) l'ha tolto.", "") == "Non serve più: la legge l'ha tolto.")
chk("una parentesi normale resta", P("Porta un documento (carta d'identità o passaporto).", "") == "Porta un documento (carta d'identità o passaporto).")
chk("«legge» in una parentesi normale", "(l'età conta)" in P("Dipende (l'età conta).", ""))
righe = "Ci sono numeri gratuiti:\n- **Telefono Amico**: 02 2327 2327\n- **Numero verde depressione**: 800 860 099\n- **Emergenza**: 112\n\nVuoi parlarne?"
chk("numero verde inventato", "800 860 099" not in P(righe, "") and "02 2327 2327" in P(righe, "") and "112" in P(righe, "") and "Vuoi parlarne?" in P(righe, ""), P(righe, ""))
chk("numero letto in una pagina", "800 860 099" in P(righe, "chiama l'800-860099"))
chk("consolato inventato", P("Vai al consolato (tel. +49 30 5550100) con la denuncia.", "") == "Vai al consolato con la denuncia.", P("Vai al consolato (tel. +49 30 5550100) con la denuncia.", ""))
chk("il numero scritto da lui", "+39 333 555 0142" in P("Chiama +39 333 555 0142.", "", "il mio numero è +39 333 555 0142"))
for t in ("Costa 1.250 euro, IVA compresa.", "Dal 2026-12-30 al 2027-01-15.", "Il codice è 0123456789012.", "16 × 800 = 12.800 €", "Sono 800 300 volte.", "IBAN IT60 X054 2811 1010 0000 0123 456"):
    chk(f"non tocca «{t[:24]}»", P(t, "") == t, P(t, ""))
testo = "```testo\nChiamami allo 02 5550 1234 (art. 5 legge 10).\n```"
chk("un testo da copiare non si tocca", P(testo, "") == testo)
chk("non resta mai vuota", P("800 555 0199", "").strip() != "")
for strano in (None, "", 5, "(" * 3000, "0" * 5000, "(art. " * 800, "+39 " * 2000):
    P(strano, "")

for campo in (campi.DELICATO, campi.DECISIONE):
    chk(f"{campo}: niente titoli da riempire", "\n## " not in formato.STAMPI[campo] and "Niente titoli" in formato.STAMPI[campo] or "niente titoli" in formato.STAMPI[campo])
S = formato.traduzione_da_controllare
chk("chiede se la sua si dice", S('"piove sul bagnato" in inglese si dice "it rains on the wet" giusto? lo metto in una mail') and S("«I have 20 years» va bene o no?"))
chk("chi vuole solo tradurre no", not S('come si dice "piove sul bagnato" in inglese?') and not S("traduci: ci vediamo domani, va bene?"))
chk("la forma arriva", "non si dice" in formato.stampo(campi.TRADUZIONE, 2, speciale=formato.speciale('"in bocca al lupo" in inglese si dice "in mouth of wolf" vero?')))
T = formato.senza_strumenti
chk("tabella dai suoi appunti", T("fammi una tabella chi fa cosa e entro quando\n\nLa sala la prenota Serena entro il 10 maggio, il catering lo sente Davide entro il 15."))
chk("ma in Excel no", not T("fammi una tabella in excel chi fa cosa\n\nLa sala la prenota Serena entro il 10 maggio, il catering lo sente Davide entro il 15."))
chk("tabella di cose da sapere", not T("fammi una tabella dei prezzi dei voli per Lisbona a marzo"))

mer = datetime(2026, 12, 30, 13)
chk("da venerdì sono cinque giorni", any("5 giorni" in f for f in tempo.fatti("non parlo con nessuno da venerdì. tu sei l'unico", mer)), tempo.fatti("non parlo con nessuno da venerdì. tu sei l'unico", mer))
for no in ("sono in ferie da venerdì a domenica", "sono libero da venerdì in poi", "ho un impegno da venerdì prossimo"):
    chk(f"«{no}» no", not any("sono passati" in f for f in tempo.fatti(no, mer)), tempo.fatti(no, mer))

oggi = date(2026, 12, 30)
n = cielo.nota(cielo.Cielo(luogo="Trento", giorno=None, ultimo=date(2027, 1, 1), fuori=True) if "fuori" in getattr(cielo.Cielo, "_fields", ()) else cielo.trova("che tempo fa a Trento nei prossimi tre giorni", oggi),
               "Meteo per Trento:\n- mercoledì 30 dicembre: nuvoloso, 1–8 °C, pioggia 15%\n- giovedì 31 dicembre: sereno, 0–9 °C, pioggia 5%\n- venerdì 1 gennaio: neve, -2–2 °C, pioggia 85%", oggi)
chk("oggi, domani e dopodomani scritti", "mercoledì 30 dicembre (oggi)" in n and "giovedì 31 dicembre (domani)" in n and "venerdì 1 gennaio (dopodomani)" in n, n)

p = premesse.trova("il volo Cagliari Torino è arrivato con un'ora e dieci di ritardo, fammi il reclamo per avere i 250 euro", oggi)
lettera = ("Non spettano.\n\n```testo\nOggetto: Reclamo ritardo volo AZ1 – richiesta compensazione pecuniaria\n\nGentile compagnia,\nil volo è arrivato con 1 ora e 10 minuti di ritardo.\n"
           "Chiedo la compensazione prevista dal Regolamento UE 261/2004.\n\nCordiali saluti\n```")
g = premesse.testo_giusto(lettera, p)
chk("il reclamo non chiede i 250 euro", p and "compensazione" not in g and "261" not in g and "Oggetto: Reclamo ritardo volo AZ1" in g and "rimborso delle spese" in g and "1 ora e 10" in g, g)
print("TUTTO OK" if not ko else f"{ko} FAIL")
sys.exit(bool(ko))
