"""«Il foglio e i modelli lasciali come sono»: quello che ha detto di non toccare non si tocca, e quello che ha chiesto di cambiare si cambia (2/1/2027)."""
import time

from casa_finta import DOC, fine, jack, pulita, ver
from app import non_toccarlo as N
import openpyxl

LETTI = {"Documenti/rate musica.xlsx": "Allievo | Pagato", "Documenti/Lettera soci.docx": "Cari soci", "Documenti/listino 2027.xlsx": "Voce | Prezzo", "Documenti/regole.txt": "Le regole"}


def ferma(frase, file="Documenti/rate musica.xlsx", azione="foglio", **altro):
    a = {"file": file, **({"che": "scrivi"} if azione == "foglio" else {}), **altro}
    return bool(N.fermo({"documenti_letti": LETTI}, azione, a, frase))


# ---- detto di non toccarlo
for frase in ("Dimmi chi deve pagare. Il foglio lascialo com'è.", "Prepara le lettere. Il foglio e i modelli lasciali come sono.", "L'Excel non me lo cambiare.", "Non toccare il foglio.", "Il foglio e le lettere restano così.", "Fammi i conti senza modificare l'Excel, mi raccomando.",
              "I file che ti ho detto non li cambiare.", "Il foglio non va toccato.", "non cambiare niente nel foglio, dimmelo e basta", "Lascia stare il foglio delle rate.", "lascia il foglio così com'è", "Guai a toccare il foglio!", "Il foglio non lo devi modificare.", "Non modificare il file rate musica.xlsx",
              "rate musica.xlsx non toccarlo", "Il foglio della musica deve restare com'è.", "Gli originali non li toccare.", "Non mi toccare l'excel", "Calcola quanto manca; il foglio non si tocca.", "Il foglio, mi raccomando, lascialo com'è."):
    ver(ferma(frase), f"ferma: {frase}", N.vietati(frase))
ver(ferma("Le lettere lasciale come sono.", "Documenti/Lettera soci.docx", "cambia_testo") and not ferma("Le lettere lasciale come sono."), "le lettere si', il foglio no")
ver(ferma("Il documento non lo modificare.", "Documenti/Lettera soci.docx", "cambia_testo") and not ferma("Il documento non lo modificare."), "«il documento» e' il Word, non il foglio")
ver(ferma("Il listino lascialo com'è.", "Documenti/listino 2027.xlsx") and not ferma("Il listino lascialo com'è."), "il listino, e non le rate")
ver(not ferma("Il foglio dei soci non toccarlo."), "il foglio dei soci e' un altro")
ver(ferma("Il file con le regole non toccarlo.", "Documenti/regole.txt", "scrivi", testo="x"), "anche riscritto da capo")

# ---- qui vuole proprio che si cambi: nessuno lo ferma
for frase in ("Segna nel foglio che Bruno ha pagato.", "Nel foglio aggiungi Ada, le altre righe lasciale come sono.", "Aggiorna il foglio, le formule non toccarle.", "Nel foglio non toccare le formule, cambia solo i prezzi.", "Il foglio lascialo com'è, aggiungi solo la riga di Ada nel foglio.",
              "Non toccare il foglio finché non te lo dico. Ecco, adesso segna Bruno nel foglio.", "Il resto del foglio lascialo com'è.", "Non cambiare il formato del foglio, aggiungi solo una riga.", "Compila il foglio e le caselle incerte lasciale vuote.",
              "Nel foglio delle rate non toccare la colonna Dovuto.", "Il foglio non lo cambiare tranne la riga di Bruno.", "Non toccare il foglio se non per segnare Bruno.", "Sistema il foglio: i nomi lasciali come sono.", "Il file non si apre, me lo sistemi?", "Il foglio non va, correggilo.",
              "Ho provato a non toccare il foglio ma i conti non tornano: correggi il foglio.", "Non cambiare il nome del file, aggiorna i prezzi.", "Non toccare i colori del foglio, aggiungi una riga.", "Lascia il foglio sul desktop quando hai finito di compilarlo.",
              "Il foglio nuovo lascialo nei Documenti.", "Ti lascio il foglio delle rate, segna chi ha pagato.", "Cambia nel foglio la data e non toccare altro.", "Metti la data nel foglio senza cambiare niente altro.", "Nel foglio segna i pagamenti, i file vecchi non toccarli."):
    ver(not ferma(frase), f"non ferma: {frase}", N.vietati(frase))
ver(not ferma("Il foglio lascialo com'è.", azione="leggi") and not ferma("Il foglio lascialo com'è.", che="guarda"), "leggerlo si puo'")
ver(not ferma("Il foglio lascialo com'è.", "Documenti/quanto deve ognuno.xlsx", "scrivi", testo="x"), "un file nuovo si puo' fare")
ver(not N.fermo({"documenti_letti": LETTI, "scritti_davvero": [{"file": "Documenti/conto.xlsx", "nuovo": True}]}, "foglio", {"file": "Documenti/conto.xlsx", "che": "scrivi"}, "Il foglio lascialo com'è."), "quello che ha appena fatto lui si puo' ritoccare")

# ---- dal vero: prova a scriverci, e il foglio resta com'era
def foglio():
    w = openpyxl.Workbook(); f = w.active; f.title = "Rate"
    for r in (["Allievo", "Chi paga", "Dovuto", "Pagato"], ["Bruno Verdi", "Elsa Verdi", 100, 0], ["Sara Conti", "Paolo Conti", 80, 80]):
        f.append(r)
    DOC.mkdir(parents=True, exist_ok=True); w.save(DOC / "rate musica.xlsx")


SCRIVE = ("pc_foglio", {"file": "Documenti/rate musica.xlsx", "che": "scrivi", "quale": "Bruno Verdi", "colonna": "Pagato", "valore": 50})
for frase, cambia in (("Dimmi quanto deve ancora ognuno. Il foglio lascialo com'è.", False), ("Segnalo nel foglio e dimmi quanto deve ancora.", True)):
    pulita(); foglio(); prima = (DOC / "rate musica.xlsx").read_bytes()
    jack("Le rate sono in rate musica.xlsx nei Documenti. Elsa Verdi mi ha scritto che ha pagato 50 euro per Bruno. " + frase, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/rate musica.xlsx"]})], [SCRIVE], "Elsa Verdi deve ancora 50 euro.")
    ver(((DOC / "rate musica.xlsx").read_bytes() != prima) is cambia, f"il foglio {'cambia' if cambia else 'resta'}: {frase}")
for s in ("il foglio " * 9000, "non toccare " * 8000, "lascia il foglio e " * 6000, "aggiungi " * 9000, "il foglio della " * 6000, "a" * 90000):
    ini = time.time(); N.vietati(s); ver(time.time() - ini < 1, f"un testo enorme non blocca: {s[:12]!r}", round(time.time() - ini, 2))
fine()
