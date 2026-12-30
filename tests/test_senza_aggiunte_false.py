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
for letto, detto in (("V.le Marche 14 - tel. 0832/123456", "Telefono 0832 123456."), ("T: 0805551234", "Chiama lo +39 080 5551234."), ("Tel. +39 (0)832 12 34 56", "Telefono: 0832 123456."), ("tel:+390805551234", "Il numero è 080 555 12 34."),
                     ("Numero verde 800.123.456", "Chiama l'800 123 456."), ("0881-777888", "Lo studio risponde allo 0881 777888."), ("cell. 333/5550142", "Il cellulare è +39 333 5550142."), ("centralino 0831 - 123 111", "Centralino: 0831 123111.")):
    chk(f"lo stesso numero scritto in un altro modo: {letto}", P(detto, letto) == detto, P(detto, letto))
chk("un numero diverso no", "0832" not in P("Lo studio è in centro. Telefono 0832 123457.", "tel. 0832/123456"), P("Lo studio è in centro. Telefono 0832 123457.", "tel. 0832/123456"))
chk("nemmeno se le cifre vengono da due numeri vicini", "0832" not in P("Lo studio è in centro. Telefono 0832 551234.", "fax 080 0832, poi tel. 551234"), P("Lo studio è in centro. Telefono 0832 551234.", "fax 080 0832, poi tel. 551234"))
chk("consolato inventato", P("Vai al consolato (tel. +49 30 5550100) con la denuncia.", "") == "Vai al consolato con la denuncia.", P("Vai al consolato (tel. +49 30 5550100) con la denuncia.", ""))
chk("il numero scritto da lui", "+39 333 555 0142" in P("Chiama +39 333 555 0142.", "", "il mio numero è +39 333 555 0142"))
for t in ("Costa 1.250 euro, IVA compresa.", "Dal 2026-12-30 al 2027-01-15.", "Il codice è 0123456789012.", "16 × 800 = 12.800 €", "Sono 800 300 volte.", "IBAN IT60 X054 2811 1010 0000 0123 456"):
    chk(f"non tocca «{t[:24]}»", P(t, "") == t, P(t, ""))
testo = "```testo\nChiamami allo 02 5550 1234 (art. 5 legge 10).\n```"
chk("un testo da copiare non si tocca", P(testo, "") == testo)
chk("non resta mai vuota", P("800 555 0199", "").strip() != "")
for strano in (None, "", 5, "(" * 3000, "0" * 5000, "(art. " * 800, "+39 " * 2000):
    P(strano, "")

chk("etichette HTML", P('**<font style="color:yellow">Non fai bene</font>**: i bambini li vede.', "") == "**Non fai bene**: i bambini li vede.")
chk("il codice HTML chiesto resta", "<span>" in P("Usa <span> qui (così).", "", "come si usa span in html?"))
chk("il manuale non si nomina", P("Usa 5 uova (sono le dosi esatte del manuale per quel diametro).", "") == "Usa 5 uova." and P("## Principi che servono sempre (dal manuale italiano)", "") == "## Principi che servono sempre")
chk("un manuale vero resta", "(vedi etichetta o manuale)" in P("Guarda i Wh (vedi etichetta o manuale).", ""))
chk("numero storpiato", "803 164" in P("Chiama l'INPS allo 083 164 oggi.", "") and "083" not in P("Chiama l'INPS allo 083 164 oggi.", ""), P("Chiama l'INPS allo 083 164 oggi.", ""))
chk("un numero qualunque no", P("Sono 308 164 abitanti in tutto (circa).", "") == "Sono 308 164 abitanti in tutto (circa).")

chk("«Esatto. No»", P("Esatto.\n\nNo, non è uguale: il miele è più dolce.", "").startswith("No, non è uguale"))
chk("«Sì. Non» resta", P("Sì. Non serve altro (davvero).", "") == "Sì. Non serve altro (davvero).")
chk("118 non è la Polizia", "118" not in P("Chiama il numero verde 118 (Polizia di Stato) o la Questura.", "") and "118" in P("Chiama il 118 (ambulanza).", ""))
chk("il manuale è chiaro", P("No, non scappare. Il manuale è chiaro: «Non andare via di nascosto».", "") == "No, non scappare. «Non andare via di nascosto».", P("No, non scappare. Il manuale è chiaro: «Non andare via di nascosto».", ""))
from app import vicinanza  # noqa: E402

chk("a chi sta per scuotere il neonato niente 1522", "1522" not in vicinanza.coi_numeri("Mettilo nella culla.", vicinanza.VIOLENZA, {}, "piange da un'ora, mi viene da scuoterlo"))
chk("a chi subisce violenza sì", "1522" in vicinanza.coi_numeri("Mi dispiace.", vicinanza.VIOLENZA, {}, "mio marito mi picchia"))
from app import manuale  # noqa: E402

M = lambda d, h=None: [v["nome"] for v in manuale.scelte(d, h)[0]]  # noqa: E731
for d, h, vuole in (("parto per la spagna con la carta di identità di carta, quella vecchia, scade tra due anni quindi a posto", None, "Carta d'identità di carta"),
                    ("posso volare a parigi con la carta d'identità cartacea?", None, "Carta d'identità di carta"),
                    ("mi hanno licenziato, il rapporto finisce il 31 marzo 2027. entro che giorno devo chiedere la naspi al massimo?", None, "NASpI: domanda entro 68"),
                    ("ma posso uscire a fare la spesa?? a che ora passa il medico", [{"role": "user", "content": "sono a casa in malattia"}], "Visita fiscale"),
                    ("sì e ci ho scritto utente, password e pure il codice che mi è arrivato", [{"role": "user", "content": "mi è arrivata una mail della banca che chiedeva di confermare i dati"}, {"role": "assistant", "content": "Hai cliccato?"}], "Password e codice")):
    chk(f"scheda giusta: «{d[:50]}»", M(d, h) and M(d, h)[0].startswith(vuole), M(d, h))
chk("la lettera sulla ricetta", M("sulla ricetta vicino c'è scritto B, entro quanto me la devono fare allora")[:1] == ["Lista d'attesa troppo lunga per visite ed esami"], M("sulla ricetta vicino c'è scritto B, entro quanto me la devono fare allora"))
for d, non in (("quanto dura la naspi?", "NASpI: domanda entro"), ("come faccio la carta d'identità elettronica?", "Carta d'identità di carta"), ("mi sono dimenticato la password della mail", "Password e codice"),
               ("con la 104 sono esonerato dalla visita fiscale?", "Visita fiscale: in che orari")):
    chk(f"non c'entra: «{d}»", not any(n.startswith(non) for n in M(d)), M(d))
chk("la ricetta è la sua: niente dosi di un'altra", M("quindi se la ricetta vuole 3 uova e 150 g di zucchero quanto metto?") == [])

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

from app import manuale as _man  # noqa: E402
for q, si in (("friggendo mi è schizzato l'olio sul polso, è rosso", True), ("mi sono scottata con il forno", True), ("a quanti gradi l'olio per friggere", False), ("mi è caduto il telefono in acqua", False)):
    trovata = [v["nome"] for v in _man._da_non_sbagliare(q)]
    chk(f"scheda delle ustioni {'sì' if si else 'no'}: {q}", bool(trovata) == si and (not si or trovata[0].startswith("Ustione")), trovata)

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
