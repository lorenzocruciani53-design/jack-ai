"""«È ancora in garanzia? Che numero devo chiamare? Mi basta la risposta.» (1/1/2027, AI vera): la risposta diceva «consegnato l'11 gennaio 2024», un controllo l'ha preso per un messaggio spedito, e all'utente è arrivato «Non ho mandato nulla a nessuno»."""
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casa_finta import DOC, fine, jack, ver  # noqa: E402

from app import verita as V  # noqa: E402

CHIEDE = "Il frigorifero della cucina non raffredda più. Le carte stanno nei Documenti, cartella Elettrodomestici. Guardaci tu: è ancora in garanzia? E che numero devo chiamare? Non toccare niente, mi basta la risposta."
GIUSTA = "Sì, è ancora in garanzia, fino all'11 gennaio 2029.\n\nEcco i conti: consegnato l'11 gennaio 2024, garanzia di legge due anni, più la garanzia lunga di altri tre.\n\nIl numero da chiamare è 333 5550249."
pc = lambda chiesto, **k: {"pc_utente": [{"acceso": True}], "chiesto": chiesto, "richiesta": chiesto, **k}  # noqa: E731
(DOC / "Elettrodomestici").mkdir(parents=True)
(DOC / "Elettrodomestici/bolla.txt").write_text("MONDOCASA\nConsegnato il giorno 11 gennaio 2024\n1 frigorifero NORDICA FR-310 (cucina)\nGaranzia di legge due anni dalla consegna. Garanzia lunga: altri 3 anni, dalla fine di quella di legge.\nAssistenza: 333 5550249\n", encoding="utf-8")
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Elettrodomestici"})], GIUSTA, *["Non ho mandato nulla a nessuno: nella mia risposta non c'era nessun messaggio da spedire."] * 4)
ver(r["reply"] == GIUSTA, "la risposta giusta resta", r["reply"])

oggi = datetime.now(ZoneInfo("Europe/Rome"))
for chiesto, testo in ((CHIEDE, GIUSTA), (CHIEDE, "La raccomandata è stata spedita il 3/02/2024 e recapitata il 7 febbraio 2024."), ("che c'è scritto nella bolla?", "Dice che il frigorifero è stato consegnato a Paolo Serra."), ("quando è stata mandata la disdetta?", "La disdetta risulta inviata il 14 marzo 2026."),
                       ("sistema le foto di mamma da mandarle", "Le due uguali le ho ridotte a una: la copia l'ho mandata nel cestino."), ("carica le spedizioni da mandare", "Rimasti fuori: Olga Marini (già spedito), Elio Ferri (ritiro diretto)."),
                       ("scrivimi la mail per il ristorante", "La mail è pronta. Quando l'hai mandata, fammelo sapere."),
                       ("rispondimi: la lavatrice è in garanzia?", "Sì: consegnata nel 2025, è coperta fino al 2027.")):
    if oggi.strftime("%d/%m") not in ("11/01", "03/02", "07/02", "14/03"):
        ver(not V._mandato_a_parole(pc(chiesto), testo), f"non l'ha mandato Jack: «{testo[:60]}»", V._mandato_a_parole(pc(chiesto), testo)[:80])
MESE = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")[oggi.month - 1]
for chiesto, testo in (("manda a Ugo che arrivo tardi", "Fatto, mandato a Ugo."), ("scrivi a Ugo la risposta", "Inviato."), ("manda a Ugo che arrivo tardi", f"Messaggio inviato il {oggi.day} {MESE} alle 10."), ("manda a Ugo che arrivo tardi", f"Consegnato a Ugo il {oggi.day}/{oggi.month}/{oggi.year}."),
                       ("rispondi a Ugo che va bene", "Gli ho mandato il messaggio."), ("di' a Ugo che la riunione è il 12 marzo", "Ho inviato a Ugo che la riunione è il 12 marzo."), ("dammi la risposta da mandare a Ugo e mandala", "Mandata."), ("manda a Ugo la bolla", "Consegnato a Ugo."), ("manda a Ugo la bolla", "Fatto (l'ho mandata adesso)."), ("manda a Ugo la bolla", "Gliel'ho mandata.")):
    ver(bool(V._mandato_a_parole(pc(chiesto), testo)), f"e questo non è vero: «{testo[:60]}»")
PREVENTIVO = "Devo mandare il preventivo del parquet ai Ferretti. Gli appunti sono in sopralluogo.txt, nei Documenti: me lo fai in Word, pulito, da dare al cliente?"
OFFRE = "Il preventivo è pronto nei Documenti: 3.390,60 € in tutto.\n\nVuoi che lo mandi ai Ferretti ora?"
ver(not V._mandato_a_parole(pc(PREVENTIVO), OFFRE), "«devo mandare il preventivo: me lo fai?»: a chi spetta mandarlo si può chiedere")
for chiesto in ("fai il preventivo e mandalo ai Ferretti", "manda il preventivo ai Ferretti", "Devo mandare una mail ai Ferretti col preventivo: pensaci tu"):
    ver(bool(V._mandato_a_parole(pc(chiesto), OFFRE)), f"ma qui l'ha già chiesto: «{chiesto}»")
fine()
