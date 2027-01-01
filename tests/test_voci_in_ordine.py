"""Il lavoro nuovo in cima al curriculum (1/1/2027): «l'ho messo per primo», ed era sotto a quello di prima."""
import time

import docx
from casa_finta import DOC, fine, jack, pulita, ver

from app import voci_in_ordine as V

CV = [("Gennaio 2024 - in corso", "Cameriera ai piani, Hotel La Duna", "Pulizia e riordino di diciotto camere."), ("Maggio 2021 - settembre 2023", "Addetta alle pulizie, Scuola Rodari", "Pulizia delle aule."),
      ("Marzo 2018 - dicembre 2020", "Commessa, Forno Bassi", "Vendita al banco e cassa.")]
NUOVA = ("Novembre 2026 - in corso", "Aiuto cuoca, Mensa di Ponte Rosso", "Preparazione dei pasti.")


def word(voci):
    d = docx.Document()
    d.add_heading("Ada Verdolini", 0)
    d.add_heading("Esperienze di lavoro", 1)
    for per, chi, cosa in voci:
        d.add_paragraph().add_run(per).bold = True
        d.add_paragraph(chi).runs[0].italic = True
        d.add_paragraph(cosa, style="List Bullet")
    d.add_heading("Scuola e corsi", 1)
    d.add_paragraph("Diploma di scuola alberghiera, 2014")
    d.save(DOC / "curriculum.docx")


def righe():
    return [(p.text, any(r.bold for r in p.runs), p.style.name) for p in docx.Document(DOC / "curriculum.docx").paragraphs]


CHIEDE = "Mi aggiorni il curriculum? È curriculum.docx nei Documenti. L'albergo l'ho lasciato a ottobre 2026, e da novembre 2026 faccio l'aiuto cuoca alla mensa di Ponte Rosso{}"
LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/curriculum.docx"]})]
FINITA = "\n".join(("Gennaio 2024 - ottobre 2026", *CV[0][1:]))


def cambia(testo):
    return [("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/curriculum.docx"], "cerca": "\n".join(CV[0]), "testo": testo})]


SOTTO, SOPRA = FINITA + "\n" + "\n".join(NUOVA), "\n".join(NUOVA) + "\n" + FINITA
for testo, coda, prima_quella_nuova, come in ((SOTTO, ".", True, "messo sotto: lo sposta l'app"), (SOPRA, ".", True, "messo sopra: resta li'"), (SOTTO, ", mettilo dopo l'albergo.", False, "l'ha detto lui dove")):
    pulita()
    word(CV)
    r, volte = jack(CHIEDE.format(coda), LEGGI, cambia(testo), *["Ho aggiornato il curriculum: l'albergo finisce a ottobre 2026, e c'è la mensa di Ponte Rosso da novembre 2026."] * 4)
    t = righe()
    nomi = [x[0] for x in t]
    a, b = nomi.index(NUOVA[0]), nomi.index("Gennaio 2024 - ottobre 2026")
    ver((a < b) == prima_quella_nuova, come, nomi)
    ver(nomi[a:a + 3] == list(NUOVA) and nomi[b:b + 3] == ["Gennaio 2024 - ottobre 2026", *CV[0][1:]] and nomi[1] == "Esperienze di lavoro" and nomi[-2:] == ["Scuola e corsi", "Diploma di scuola alberghiera, 2014"] and len(t) == 16, f"le righe sono tutte, e insieme ({come})", nomi)
    ver(t[a][1] and t[a + 2][2] == "List Bullet" and t[b][1], f"con il loro aspetto ({come})", t[a:a + 3])
    ver("Ponte Rosso" in r["reply"] and sum("sposta_righe" in str(m) for m in volte[-1] if m.get("tool_calls")) == (1 if testo == SOTTO and prima_quella_nuova else 0), f"una mossa sola ({come})", r["reply"][:200])

# ---- le regole
T = lambda *v: "\n".join(x if isinstance(x, str) else "\n".join(x) for x in v)  # noqa: E731
base = T("Esperienze", *CV, "Scuola e corsi", "Diploma, 2014")
ver(V.da_spostare(base, T("Esperienze", CV[0], CV[1], CV[2], NUOVA, "Scuola e corsi", "Diploma, 2014"), "aggiungi il lavoro")[2] == CV[0][0], "in fondo alla fila: va in cima")
ver(V.da_spostare(base, T("Esperienze", CV[0], ("Ottobre 2023 - dicembre 2023", "Barista, Bar Sole"), CV[1], CV[2], "Scuola e corsi"), "aggiungi il lavoro") is None, "nel mezzo, al suo posto")
ver(V.da_spostare(base, T("Esperienze", ("Ottobre 2023 - dicembre 2023", "Barista, Bar Sole"), CV[0], CV[1], CV[2], "Scuola e corsi"), "aggiungi il lavoro")[2] == CV[1][0], "in cima, e va nel mezzo")
VECCHIO = T("Esperienze", CV[2], CV[1], CV[0], "Corsi", "HACCP")
ver(V.da_spostare(VECCHIO, T("Esperienze", CV[2], CV[1], CV[0], NUOVA, "Corsi", "HACCP"), "aggiungi il lavoro") is None, "dal piu' vecchio: in fondo va bene")
ver(V.da_spostare(VECCHIO, T("Esperienze", CV[2], ("Febbraio 2016 - marzo 2017", "Baby sitter"), CV[1], CV[0], "Corsi"), "aggiungi il lavoro")[2] == CV[2][0], "dal piu' vecchio: la piu' vecchia in cima")
ver(V.da_spostare(T("A", CV[1], CV[0], CV[2], "B"), T("A", CV[1], CV[0], CV[2], NUOVA, "B"), "aggiungi") is None, "senza un ordine non si tocca niente")
ver(V.da_spostare(base, T("Esperienze", ("Gennaio 2024 - ottobre 2026", *CV[0][1:]), CV[1], CV[2], "Scuola e corsi"), "ho lasciato l'albergo") is None, "cambia solo la fine: niente da spostare")
ver(V.da_spostare(base, T("Esperienze", CV[0], NUOVA, CV[1], CV[2]), "aggiungilo sotto all'albergo") is None, "dove lo ha detto lui")
ver(V.da_spostare(T("Spese", "12/03/2026 - Cambio olio", "15/04/2026 - Gomme", "20/05/2026 - Freni"), T("Spese", "03/05/2026 - Batteria", "12/03/2026 - Cambio olio", "15/04/2026 - Gomme", "20/05/2026 - Freni"), "segna la batteria")[2] == "20/05/2026 - Freni", "un registro, dal piu' vecchio")
ver(V.da_spostare(T("Nel 2020 ho cambiato casa.", "2019 è stato bello", "2018 anche"), T("2021 - pausa", "2019 è stato bello", "2018 anche"), "x") is None, "due righe di un racconto non sono una fila")
ver(V.da_spostare("", base, "x") is None and V.da_spostare(base, "", "x") is None and V.da_spostare(None, None, None) is None, "vuoto")
ver([V._data(x) for x in ("03/2024 - 10/2026", "2019-2021", "12 marzo 2026", "Dal 2018 al 2020", "1.300 euro", "Via Roma 2024", "Sett. 2020 - oggi", "2000 euro")][:6] == [(2024, 3, 0), (2019, 0, 0), (2026, 3, 12), (2018, 0, 0), None, None], "le date in cima alla riga", [V._data(x) for x in ("03/2024 - 10/2026", "2019-2021", "12 marzo 2026", "Dal 2018 al 2020", "1.300 euro", "Via Roma 2024", "2000 euro")])
# ---- ognuna nella sua sezione (1/1/2027): l'HACCP messo giusto fra i corsi finiva sopra al lavoro di adesso
def dentro(testo, sotto_a, *nuove):
    """Il documento con le righe nuove sotto a quella."""
    r = testo.split("\n")
    return "\n".join([*r[:(k := r.index(sotto_a) + 1)], *nuove, *r[k:]])


INTERO = T("Ada Verdolini", "Esperienze di lavoro", *CV, "Scuola e corsi", ("2014", "Diploma di scuola alberghiera"), ("2009", "Licenza media"))
SEZIONI = """Curriculum di Ada Po
ESPERIENZE
Marzo 2022 - in corso
Barista, Bar Sport
Gennaio 2019 - febbraio 2022
Cameriera, Trattoria Da Nino
2016 - 2018
Commessa, Coop
ISTRUZIONE
2015
Diploma alberghiero
2012
Licenza media
LINGUE
Inglese B1"""
UNA_RIGA = """Ivo Neri, 333 5550142
Lavori
2021 - in corso Magazziniere, Logistica Verdi
2017 - 2021 Autista, Trasporti Po
2012 - 2016 Operaio, Officina Riva
Patenti e attestati
2018 Patente C
2011 Patente B
Cose che faccio nel tempo libero
2020 - in corso Allenatore dei pulcini
2013 - 2019 Donatore di sangue"""
MANSIONE_SOPRA = """Esperienze
Barista, Bar Sport
Marzo 2022 - in corso
Servizio al banco.
Cameriera, Trattoria Da Nino
Gennaio 2019 - febbraio 2022
Servizio ai tavoli.
Commessa, Coop
2016 - 2018
Cassa e scaffali."""
DIARIO = """Lavori di casa
12/01/2026 - Cambio olio caldaia
03/03/2026 - Idraulico
15/06/2026 - Pittura
20/09/2026 - Caldaia
Prossime scadenze
10/01/2027 - Controllo fumi
15/02/2027 - Assicurazione"""
SENZA_NOME = "Cose fatte al lavoro\n\n2022 - in corso Cuoca\n2018 - 2021 Aiuto cuoca\n2014 - 2017 Lavapiatti\n\nCose imparate\n2016 Corso di pasticceria\n2012 Diploma"
STORTE = "Ugo Bassi\n2021 - in corso\nGiardiniere\nVivaio Serra\nAiuole e siepi\n2016 - 2020\nFacchino\nQuello che ho studiato\n2014\nDiploma\nAgraria"
for nome, prima, dopo, chiede in (
        ("l'HACCP in cima ai corsi", INTERO, dentro(INTERO, "Scuola e corsi", "Marzo 2025", "Corso HACCP"), "aggiungi fra i corsi l'HACCP che ho fatto a marzo 2025"),
        ("un corso in cima all'istruzione", SEZIONI, dentro(SEZIONI, "ISTRUZIONE", "2024", "Corso HACCP"), "aggiungi il corso HACCP del 2024 all'istruzione"),
        ("una parte nuova in fondo", INTERO, INTERO + "\nVolontariato\n2022 - 2025\nCroce Verde, soccorritrice", "aggiungi una parte Volontariato con la Croce Verde, 2022 - 2025"),
        ("una parte nuova in mezzo", SEZIONI, dentro(SEZIONI, "Commessa, Coop", "VOLONTARIATO", "2023 - 2025", "Croce Verde"), "aggiungi il volontariato alla Croce Verde dal 2023 al 2025"),
        ("i premi in fondo", SEZIONI, SEZIONI + "\nPREMI\n2024 Miglior barista", "aggiungi il premio miglior barista del 2024"),
        ("la patente nuova in cima alle patenti", UNA_RIGA, dentro(UNA_RIGA, "Patenti e attestati", "2023 Patentino del muletto"), "aggiungi il patentino del muletto, l'ho preso nel 2023"),
        ("in una parte con un nome suo", UNA_RIGA, dentro(UNA_RIGA, "Cose che faccio nel tempo libero", "2024 - in corso Banco alimentare"), "aggiungi che dal 2024 sto al banco alimentare"),
        ("nomi suoi dappertutto", SENZA_NOME, dentro(SENZA_NOME, "Cose imparate", "2024 Corso sulle allergie"), "aggiungi il corso sulle allergie del 2024"),
        ("un nome suo, e le voci lunghe diverse", STORTE, dentro(STORTE, "Quello che ho studiato", "2023", "Corso di primo soccorso"), "aggiungi il corso di primo soccorso del 2023"),
        ("la mansione sopra alla data, in fondo", MANSIONE_SOPRA, MANSIONE_SOPRA + "\nResponsabile di sala, Hotel Mare\nGennaio 2027 - in corso\nTurni e prenotazioni.", "aggiungi il lavoro all'Hotel Mare, da gennaio 2027"),
        ("la mansione sopra alla data, seconda", MANSIONE_SOPRA, dentro(MANSIONE_SOPRA, "Servizio al banco.", "Responsabile di sala, Hotel Mare", "Gennaio 2027 - in corso", "Turni e prenotazioni."), "aggiungi il lavoro all'Hotel Mare, da gennaio 2027"),
        ("e' tornata allo stesso bar", SEZIONI, dentro(SEZIONI, "Cameriera, Trattoria Da Nino", "Gennaio 2027 - in corso", "Commessa, Coop"), "da gennaio 2027 sono di nuovo commessa alla Coop"),
        ("un lavoro vecchio che va ancora avanti", INTERO.replace("Gennaio 2024 - in corso", "Gennaio 2024 - ottobre 2026"), dentro(INTERO.replace("Gennaio 2024 - in corso", "Gennaio 2024 - ottobre 2026"), "Esperienze di lavoro", "Marzo 2022 - in corso", "Insegnante di nuoto, Piscina Blu"), "aggiungi che dal marzo 2022 insegno nuoto"),
        ("in cima, l'ha detto lui", INTERO, dentro(INTERO, "Esperienze di lavoro", "2015 - 2016", "Animatrice, Villaggio Sole"), "aggiungi l'animatrice, 2015 - 2016, e mettila in cima che è quella che conta"),
        ("la scadenza fra le scadenze", DIARIO, dentro(DIARIO, "10/01/2027 - Controllo fumi", "31/01/2027 - Bollo auto"), "aggiungi il bollo, scade il 31 gennaio"),
        ("il lavoro nel diario", DIARIO, dentro(DIARIO, "20/09/2026 - Caldaia", "28/12/2026 - Elettricista"), "segna l'elettricista del 28 dicembre"),
        ("solo la data d'inizio corretta", INTERO, INTERO.replace("Maggio 2021", "Aprile 2017"), "alla scuola Rodari ho cominciato ad aprile 2017, correggi")):
    ver(V.da_spostare(prima, dopo, chiede) is None, f"resta dov'e': {nome}", V.da_spostare(prima, dopo, chiede))
for nome, prima, dopo, chiede, accanto in (
        ("il corso sotto al diploma va sopra al diploma, non fra i lavori", INTERO, dentro(INTERO, "Diploma di scuola alberghiera", "Marzo 2025", "Corso HACCP"), "aggiungi fra i corsi l'HACCP che ho fatto a marzo 2025", "2014"),
        ("il lavoro nuovo secondo, con le altre parti sotto", SEZIONI, dentro(SEZIONI, "Barista, Bar Sport", "Gennaio 2027 - in corso", "Responsabile di sala, Hotel Mare"), "aggiungi il lavoro all'Hotel Mare, da gennaio 2027", "Marzo 2022 - in corso"),
        ("il lavoro nuovo in fondo ai lavori", INTERO, dentro(INTERO, CV[2][-1], *NUOVA), "aggiungi il lavoro alla mensa, da novembre 2026", CV[0][0]),
        ("in cima, l'ha detto lui, ed era seconda", INTERO, dentro(INTERO, CV[0][-1], *NUOVA), "aggiungi in cima il lavoro alla mensa, da novembre 2026", CV[0][0]),
        ("una riga per lavoro", UNA_RIGA, dentro(UNA_RIGA, "2012 - 2016 Operaio, Officina Riva", "2026 - in corso Capo magazzino, Logistica Verdi"), "dal 2026 sono capo magazzino", "2021 - in corso Magazziniere, Logistica Verdi"),
        ("la scadenza nuova per prima", DIARIO, dentro(DIARIO, "Prossime scadenze", "31/01/2027 - Bollo auto"), "aggiungi il bollo, scade il 31 gennaio", "15/02/2027 - Assicurazione")):
    m = V.da_spostare(prima, dopo, chiede)
    ver(m and m[1:] == ("prima", accanto), f"si sposta nella sua parte: {nome}", m)

# ---- tutto insieme: il documento giusto resta com'era, parola per parola
for nome, chiede, cerca, testo, parte in (("l'HACCP fra i corsi", "Nel mio curriculum, curriculum.docx nei Documenti, aggiungi fra i corsi l'HACCP che ho fatto a marzo 2025", "2014\nDiploma di scuola alberghiera", "Marzo 2025\nCorso HACCP\n2014\nDiploma di scuola alberghiera", "Scuola e corsi"),
                                          ("il volontariato", "Nel mio curriculum, curriculum.docx nei Documenti, aggiungi in fondo una parte Volontariato con la Croce Verde, 2022 - 2025", "2009\nLicenza media", "2009\nLicenza media\nVolontariato\n2022 - 2025\nCroce Verde", "Volontariato")):
    pulita()
    d = docx.Document()
    d.add_heading("Ada Verdolini", 0)
    for titolo, voci in (("Esperienze di lavoro", CV), ("Scuola e corsi", [("2014", "Diploma di scuola alberghiera"), ("2009", "Licenza media")])):
        d.add_heading(titolo, 1)
        for riga in (r for v in voci for r in v):
            d.add_paragraph(riga)
    d.save(DOC / "curriculum.docx")
    r, volte = jack(chiede, LEGGI, [("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/curriculum.docx"], "cerca": cerca, "testo": testo})], *["Ho aggiornato il curriculum."] * 4)
    ver([x[0] for x in righe()] == INTERO.replace(cerca, testo).split("\n") and "sposta_righe" not in str(volte[-1]), f"resta dove l'ha messo l'AI: {nome}", [x[0] for x in righe()])

tt = time.time()
for brutto in ("gennaio 2024 - " * 20_000, "2024\n" * 50_000, "1 " * 100_000, "- " * 100_000, "12/12/2024 " * 20_000, "2024\nCorsi\n" * 20_000, "scuola e " * 40_000, "2024 - in corso Barista\n\nCOSE\n" * 900):
    V.da_spostare(brutto, brutto + "\nmarzo 2026 - in corso", "aggiungi")
ver(time.time() - tt < 2, "svelto anche coi testi enormi", round(time.time() - tt, 2))
fine()
