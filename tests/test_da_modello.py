"""«C'è il modello in Word e l'Excel con gli iscritti: me ne fai uno per ognuno?» (1/1/2027). Un documento per ogni persona, dal suo modello: nomi inventati, niente AI, niente rete."""
import datetime
import html
import io
import json
import re
import time
import zipfile

import casa_finta
from casa_finta import DOC, DOMANDE, DOWN, RIGA, fine, jack, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import openpyxl

from app import al_posto_suo, da_modello as M, fine_lavoro, programmino as P

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
PAC, UFF = "http://schemas.openxmlformats.org/package/2006", "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
FOTO = b"\x89PNG\r\n\x1a\n" + bytes(range(256)) * 20


def word(righe, testata="", piede="", grezzo="", in_piu=()):
    """Un .docx vero. Un paragrafo per riga, **grassetto**; «|» divide la scritta in più pezzi, come fa Word quando si corregge."""
    def pezzi(t):
        return "".join(f"<w:r>{'<w:rPr><w:b/></w:rPr>' if i % 2 else ''}<w:t xml:space=\"preserve\">{html.escape(y, quote=False)}</w:t></w:r>" for i, x in enumerate(t.split("**")) for y in x.split("|") if y)
    mime, rel = "application/vnd.openxmlformats-officedocument.wordprocessingml", UFF
    f = io.BytesIO()
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="{PAC}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   f'<Default Extension="png" ContentType="image/png"/><Override PartName="/word/document.xml" ContentType="{mime}.document.main+xml"/><Override PartName="/word/header1.xml" ContentType="{mime}.header+xml"/><Override PartName="/word/footer1.xml" ContentType="{mime}.footer+xml"/></Types>')
        z.writestr("_rels/.rels", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{PAC}/relationships"><Relationship Id="rId1" Type="{rel}/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/_rels/document.xml.rels", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{PAC}/relationships"><Relationship Id="rId1" Type="{rel}/header" Target="header1.xml"/><Relationship Id="rId2" Type="{rel}/footer" Target="footer1.xml"/></Relationships>')
        z.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="{W}" xmlns:r="{rel}"><w:body>{grezzo or "".join(f"<w:p>{pezzi(x)}</w:p>" for x in righe)}'
                   '<w:sectPr><w:headerReference w:type="default" r:id="rId1"/><w:footerReference w:type="default" r:id="rId2"/></w:sectPr></w:body></w:document>')
        z.writestr("word/header1.xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:hdr xmlns:w="{W}"><w:p>{pezzi(testata)}</w:p></w:hdr>')
        z.writestr("word/footer1.xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr xmlns:w="{W}"><w:p>{pezzi(piede)}</w:p></w:ftr>')
        z.writestr("word/media/logo.png", FOTO)
        for n, x in in_piu:
            z.writestr(n, x)
    return f.getvalue()


def si_legge(dati, parte="word/document.xml"):
    with zipfile.ZipFile(io.BytesIO(dati) if isinstance(dati, bytes) else dati) as z:
        x = z.read(parte).decode("utf-8")
    return html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</w:p>|<w:br/>|</text:p>|<text:line-break/>", "\n", x))).strip()


def excel(dove, **fogli):
    w = openpyxl.Workbook()
    w.remove(w.active)
    for n, righe in fogli.items():
        f = w.create_sheet(n)
        for r in righe:
            f.append(r)
    dove.parent.mkdir(parents=True, exist_ok=True)
    w.save(dove)


def non_va(f, *a, **k):
    try:
        f(*a, **k)
    except (P.Fermo, M.Errore) as exc:
        return str(exc)
    return ""


D = datetime.date
# ------------------------------------------------------------------ i posti da riempire
ATTESTATO = ["Attestato di frequenza", "Si attesta che", "**[NOME E COGNOME]**", "nato/a a [LUOGO] il [DATA DI NASCITA]", "ha seguito il corso di innesto per un totale di **[O|RE]** ore su 12.", "Norma, 20 dicembre 2026", "Il presidente ____________"]
MODELLO = word(ATTESTATO, "Circolo Le Due Querce - anno [ANNO]", "Circolo Le Due Querce, via dei Gelsi 4")
m = M.leggi(MODELLO, "Documenti/Corso/modello attestato.docx")
ver(M.nomi_dei_posti(m) == ["ANNO", "NOME E COGNOME", "LUOGO", "DATA DI NASCITA", "ORE", "spazio 1"], "i posti, anche spezzati e nell'intestazione", m["posti"])
ver("per un totale di {{ORE}} ore" in m["testo"] and "nato/a a {{LUOGO}}" in m["testo"], "il modello come lo vede l'AI", m["testo"])
VALORI = {"ANNO": "2026", "NOME E COGNOME": "Ada & Bo < Neri >", "LUOGO": "Latina", "DATA DI NASCITA": "12 marzo 1971", "ORE": "9"}
f = M.riempi(m, VALORI)
ver(si_legge(f) == "Attestato di frequenza\nSi attesta che\nAda & Bo < Neri >\nnato/a a Latina il 12 marzo 1971\nha seguito il corso di innesto per un totale di 9 ore su 12.\nNorma, 20 dicembre 2026\nIl presidente ____________", "riempito, e «Latina» non diventa «LATINA»", si_legge(f))
with zipfile.ZipFile(io.BytesIO(f)) as z, zipfile.ZipFile(io.BytesIO(MODELLO)) as prima:
    ver(z.namelist() == prima.namelist() and z.read("word/media/logo.png") == FOTO and z.read("word/footer1.xml") == prima.read("word/footer1.xml") and z.testzip() is None, "la foto e il piè di pagina sono quelli del modello")
    ver(b"<w:rPr><w:b/></w:rPr><w:t xml:space=\"preserve\">Ada &amp; Bo &lt; Neri &gt;</w:t>" in z.read("word/document.xml"), "il grassetto resta", z.read("word/document.xml"))
ver(si_legge(f, "word/header1.xml") == "Circolo Le Due Querce - anno 2026", "il posto nell'intestazione", si_legge(f, "word/header1.xml"))
ver(M.rimasti(m, f) == ["spazio 1"] and M.rimasti(m, M.riempi(m, {})) == M.nomi_dei_posti(m), "quello che resta da riempire", M.rimasti(m, f))
ver("nata a Latina" in si_legge(M.riempi(m, VALORI, "F")) and "nato a Latina" in si_legge(M.riempi(m, VALORI, "M")), "nato o nata, quando si sa")
with zipfile.ZipFile(io.BytesIO(M.riempi(m, VALORI, None, True))) as z:
    ver(sorted(z.namelist()) == ["word/document.xml", "word/header1.xml"], "pesante: viaggiano solo le parti cambiate", z.namelist())
POSTI = [("Foo [x] [ ] [1] [Foglio: Uno] [NOME]", ["[NOME]"]), ("Capitolo 1 ........ 3", []), ("il __/__/____ alle ____", ["__/__/____", "____"]), ("{nome} <<cognome>> <email> <a@b.test> %IMPORTO% «Nome»", ["{nome}", "<<cognome>>", "<email>", "%IMPORTO%"]),
         ("Dear XXX, [NAME]", ["XXX", "[NAME]"]), ("<table> e <b>Ada</b>, {{Table}}", ["{{Table}}"]), ("50% di sconto e 20% in più, $5 e $6", []), ("dal gg/mm/aaaa", ["gg/mm/aaaa"]), ("Art. 3 [omissis] ... e poi", []), ("[____] [Nome del cliente]", ["[____]", "[Nome del cliente]"]), ("Firma e/o timbro, entrata/uscita, 90 km/h, 24/12", [])]
for frase, attesi in POSTI:
    trovati = [frase[a:b] for a, b, _c, che in M._chiavi([(frase, False)])[0]]
    ver(trovati == attesi, f"i posti in «{frase}»", trovati)
ver([c for _a, _b, c, _che in M._chiavi([("[NOME] e [Nome] e ____", False), ("____", False), ("____", True)])[0]] == ["NOME", "NOME", "spazio 1"] and M._chiavi([("____", False), ("x ____", False), ("____", True)])[2][0][2] == "spazio 1", "lo stesso posto due volte è uno solo")
for due, (lui, lei) in {"Sig./Sig.ra": ("Sig.", "Sig.ra"), "Gent.mo/ma": ("Gent.mo", "Gent.ma"), "lavoratore/trice": ("lavoratore", "lavoratrice"), "il/la": ("il", "la"), "he/she": ("he", "she"), "iscritto/a": ("iscritto", "iscritta"), "Gentile/Egregio": ("Egregio", "Gentile"), "dott./ssa": ("dott.", "dott.ssa")}.items():
    x = M._chiavi([(f"al {due} Neri", False)])[0]
    ver(len(x) == 1 and x[0][2].split("\x00") == [lui, lei], f"«{due}»", x)

# I campi unione di Word: diventano testo, se no alla prima stampa tornano com'erano
CAMPI = ('<w:p><w:r><w:t xml:space="preserve">Caro </w:t></w:r><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> MERGEFIELD Nome_cliente \\* MERGEFORMAT </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r>'
         '<w:r><w:rPr><w:b/></w:rPr><w:t>«Nome_cliente»</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r><w:r><w:t>, pagina </w:t></w:r><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText> PAGE </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r>'
         '<w:r><w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p><w:p><w:fldSimple w:instr=" MERGEFIELD Importo "><w:r><w:t>«Importo»</w:t></w:r></w:fldSimple></w:p><w:p><w:r><w:t>detto «Il cliente»</w:t></w:r></w:p>')
u = M.leggi(word([], grezzo=CAMPI, in_piu=[("word/settings.xml", f'<w:settings xmlns:w="{W}"><w:mailMerge><w:dataType w:val="native"/></w:mailMerge><w:zoom/></w:settings>')]), "lettera.docx")
f = M.riempi(u, {"Nome cliente": "Ivo", "Importo": "30,00"})
with zipfile.ZipFile(io.BytesIO(f)) as z:
    x, s = z.read("word/document.xml").decode(), z.read("word/settings.xml").decode()
ver(M.nomi_dei_posti(u) == ["Nome cliente", "Importo"] and "MERGEFIELD" not in x and " PAGE " in x and si_legge(f).startswith("Caro Ivo, pagina  PAGE 1\n30,00\ndetto «Il cliente»") and "mailMerge" not in s and "<w:zoom/>" in s, "i campi unione di Word", x[200:])


def libre(righe, modello=False):
    f, t = io.BytesIO(), "application/vnd.oasis.opendocument.text" + ("-template" if modello else "")
    with zipfile.ZipFile(f, "w") as z:
        z.writestr("mimetype", t)
        z.writestr("content.xml", '<?xml version="1.0" encoding="UTF-8"?><office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"><office:body><office:text>'
                   + "".join(f"<text:p>{html.escape(r, quote=False)}</text:p>" for r in righe) + "</office:text></office:body></office:document-content>")
        z.writestr("META-INF/manifest.xml", f'<?xml version="1.0"?><manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0"><manifest:file-entry manifest:full-path="/" manifest:media-type="{t}"/></manifest:manifest>')
    return f.getvalue()


o = M.leggi(libre(["Gentile {{nome}},", "la quota è di {{quota}} euro."], True), "lettera.ott")
f = M.riempi(o, {"nome": "Ada Neri", "quota": "30,00"})
with zipfile.ZipFile(io.BytesIO(f)) as z:
    ver(si_legge(f, "content.xml") == "Gentile Ada Neri,\nla quota è di 30,00 euro." and z.read("mimetype") == b"application/vnd.oasis.opendocument.text" and b"-template" not in z.read("META-INF/manifest.xml") and z.infolist()[0].filename == "mimetype", "un modello di LibreOffice", si_legge(f, "content.xml"))
t = M.leggi("Ciao [NOME],\r\nci vediamo il [GIORNO].\r\n".encode(), "invito.txt")
ver(M.riempi(t, {"NOME": "Ada", "GIORNO": "3 maggio"}).split("\n")[:2] == ["Ciao Ada,", "ci vediamo il 3 maggio."], "un modello di testo", M.riempi(t, {"NOME": "Ada"}))

# ------------------------------------------------------------------ quando serve
SI = ["Me ne fai uno per ognuno di quelli che hanno fatto almeno 9 ore? C'è il modello in Word", "fammi le lettere per i soci usando il modello", "create one letter for each customer from the template", "prepara i solleciti ai clienti che non hanno pagato",
      "generami gli attestati di tutti gli iscritti", "fammi la stampa unione", "Erstelle für jeden Kunden einen Brief", "Fais une lettre pour chaque client", "compila il contratto per tutti i nuovi assunti", "devo mandare un invito a ogni socio, me li prepari?"]
NO = ["fai un riassunto del modello", "quanti sono gli iscritti?", "compila il modello per Ada Neri", "fammi un file unico con tutte le lettere per i soci", "apri il modello e dimmi che cosa c'è scritto", "aggiungi una riga per ogni socio nella tabella", "a chi scade la tessera?", ""]
for q in SI:
    ver(M.vuole(q), f"ne vuole uno per ognuno: «{q}»")
for q in NO:
    ver(not M.vuole(q), f"no: «{q}»")
ver(M.prima_vede("prima di crearli fammi vedere chi ne ha diritto") and M.prima_vede("show me first") and not M.prima_vede("fammeli, e dimmi chi resta fuori"), "prima li vuole vedere")

# ------------------------------------------------------------------ il programma
# Ivo Conti ha saltato la seconda: se la casella vuota sparisce le sue tre «x» valgono 8 ore, e resta senza (1/1/2027)
LEZIONI = [D(2026, 11, 7), D(2026, 11, 14), D(2026, 11, 21), D(2026, 11, 28)]
ISCRITTI = [["Neri", "Ada", "Latina", D(1971, 3, 12)], ["Conti", "Ivo", "Priverno", D(1988, 9, 5)], ["Conti", "Ida", "Sezze", D(1965, 1, 30)], ["Moro", "Dina", None, D(1995, 6, 1)], ["Ferri", "Ugo", "Cori", D(1958, 11, 8)]]
PRESENZE = [["Conti Ida", "x", None, "x", None], ["Moro Dina", "x", "x", "x", "x"], ["Neri Ada", "x", "x", "x", "x"], ["Ferri Ugo", None, None, "x", None], ["Conti Ivo", "x", None, "x", "x"]]


def il_corso(dove="Corso innesto", modello=MODELLO, nome="modello attestato.docx"):
    d = DOC / dove
    d.mkdir(parents=True, exist_ok=True)
    (d / nome).write_bytes(modello)
    excel(d / "corso.xlsx", Iscritti=[["Corso di innesto"], [], ["Cognome", "Nome", "Nato/a a", "Il"], *ISCRITTI], Presenze=[["Presenze"], ["Cognome e nome", *LEZIONI], ["ore della lezione", 3, 3, 2, 4], *PRESENZE])
    return d


CHIEDE = ("Nei Documenti, cartella Corso innesto, c'è il modello in Word e c'è l'Excel con gli iscritti e le presenze. Me ne fai uno per ognuno di quelli che hanno fatto almeno 9 ore? Ogni attestato in un Word suo, col nome della persona nel nome del file. Il corso era del 2026. "
          "Se ti manca qualche dato dimmelo.")
PROG = """```python
date = [c for c in fogli['Presenze'][0] if c != 'Cognome e nome']
quanto = next(r for r in fogli['Presenze'] if r['Cognome e nome'] == 'ore della lezione')
fatte = {}
for r in fogli['Presenze']:
    fatte[r['Cognome e nome'].lower()] = sum(numero(quanto[d]) for d in date if r[d] == 'x')
documenti, esclusi = [], []
for r in fogli['Iscritti']:
    chi = r['Cognome'] + ' ' + r['Nome']
    h = fatte[chi.lower()]
    if h < 9:
        esclusi.append(f"{chi}: {int(h)} ore su 9")
        continue
    documenti.append({'file': 'Attestato ' + chi, 'ANNO': '2026', 'NOME E COGNOME': r['Nome'] + ' ' + r['Cognome'], 'LUOGO': r['Nato/a a'] or MANCA, 'DATA DI NASCITA': data_a_parole(r['Il']), 'ORE': h, 'spazio 1': None})
note = ['ore sommate lezione per lezione']
```"""
TT = {"Iscritti": [dict(zip(("Cognome", "Nome", "Nato/a a", "Il"), r)) for r in ISCRITTI], "Presenze": [dict(zip(("Cognome e nome", "a", "b", "c", "d"), r)) for r in [["ore della lezione", 3, 3, 2, 4], *PRESENZE]]}
c = M.fai(M.codice(PROG), TT, m, CHIEDE)
ver([d["file"] for d in c["documenti"]] == ["Attestato Neri Ada", "Attestato Conti Ivo", "Attestato Moro Dina"] and c["esclusi"] == ["Conti Ida: 5 ore su 9", "Ferri Ugo: 2 ore su 9"], "chi ne ha diritto e chi no", c)
ver(c["documenti"][1]["valori"] == {"ANNO": "2026", "NOME E COGNOME": "Ivo Conti", "LUOGO": "Priverno", "DATA DI NASCITA": "5 settembre 1988", "ORE": "9"} and c["documenti"][2]["mancano"] == ["LUOGO"] and "LUOGO" not in c["documenti"][2]["valori"] and not c["documenti"][0]["mancano"], "i dati, e quello che manca", c["documenti"])
ver(c["documenti"][2]["valori"]["DATA DI NASCITA"] == "1° giugno 1995", "il primo del mese", c["documenti"][2])
ver(not non_va(M.controlla, m, c), "uno fatto davvero e riletto", non_va(M.controlla, m, c))
SOLO = "documenti = [{'file': r['Cognome'] + ' ' + r['Nome'], 'ANNO': '2026', 'NOME E COGNOME': r['Nome'], 'LUOGO': r['Nato/a a'] or MANCA, 'DATA DI NASCITA': r['Il'], 'ORE': 9, 'spazio 1': None} for r in fogli['Iscritti']]\n"
c = M.fai(SOLO, TT, m, CHIEDE)
ver(c["documenti"][0]["valori"]["DATA DI NASCITA"] == "12 marzo 1971", "una data lasciata com'è: a parole, se il modello ha i mesi a parole", c["documenti"][0])
for prog, dice in [("documenti = []", "vuota"), (SOLO.replace("'file': r['Cognome'] + ' ' + r['Nome']", "'file': r['Cognome']"), "«Conti»"), (SOLO.replace("'ORE': 9, ", ""), "'ORE'"), (SOLO.replace("'ORE': 9", "'ORE': 9, 'TITOLO': 'x'"), "'TITOLO'"),
                   (SOLO.replace("r['Nato/a a'] or MANCA", "f\"{r['Nato/a a']}\""), "MANCA"), (SOLO.replace("fogli['Iscritti']]", "fogli['Iscritti'][:3]]"), "i conti non tornano"), (SOLO.replace("r['Nato/a a'] or MANCA", "r['Nato/a a'] or 'Frosinone'"), "Frosinone"),
                   (SOLO.replace("'ORE': 9", "'ORE': '[ORE]'"), "non e' riempito"), (SOLO.replace("'file': r['Cognome'] + ' ' + r['Nome']", "'file': ''"), "nome del file"),
                   ("documenti = [{'file': f'a{i}', 'ANNO': '2026', 'NOME E COGNOME': 'Ada', 'LUOGO': MANCA, 'DATA DI NASCITA': None, 'ORE': 9, 'spazio 1': None} for i in range(5)]", "stesse cose")]:
    no = non_va(M.fai, prog, TT, m, CHIEDE)
    ver(dice in no, f"si ferma: {dice}", no)
c = M.fai(SOLO.replace("'file': r['Cognome'] + ' ' + r['Nome']", "'file': r['Cognome']").replace("fogli['Iscritti']]", "fogli['Iscritti'][:3]]"), TT, m, CHIEDE, None, True)
ver([d["file"] for d in c["documenti"]] == ["Neri", "Conti", "Conti 2"] and "righe sono" in c["note"][-1], "se lo rimanda uguale si prende, coi nomi diversi", c)
ver(M.codice("NIENTE") == "" and M.codice("```python\ndocumenti = []\n```") == "documenti = []", "NIENTE è niente")
q = M.domanda(CHIEDE, m, TT, {})[1]["content"]
ver("{{ORE}} ore" in q and "sesso" not in q and "MANCA" in q and "data_a_parole" in q and M.domanda(CHIEDE, m, TT, {}, None, "e' vuota", "x = 1")[-1]["content"].startswith("Non va: e' vuota"), "la domanda", q[:400])
CF = {"Soci": [{"Nome": "Ada Neri", "Codice fiscale": "NREDAA71C52E472X"}, {"Nome": "Ivo Conti", "Codice fiscale": "CNTVIO88P05G698Y"}]}
c = M.fai("documenti = [{'file': r['Nome'], 'ANNO': '2026', 'NOME E COGNOME': r['Nome'], 'LUOGO': None, 'DATA DI NASCITA': None, 'ORE': 9, 'spazio 1': None, 'sesso': sesso(r['Codice fiscale'])} for r in fogli['Soci']]", CF, m, "attestati 2026")
ver(M.c_e_il_sesso(CF) and not M.c_e_il_sesso(TT) and [d["sesso"] for d in c["documenti"]] == ["F", "M"] and "sesso(x)" in M.domanda("", m, CF, {})[1]["content"] and c["lasciati"] == ["LUOGO", "DATA DI NASCITA"] and not c["documenti"][0]["mancano"], "uomo o donna dal codice fiscale", c)

# ------------------------------------------------------------------ le funzioni nuove dei programmini
ver([P.data_a_parole(x) for x in ("12/03/1971", "2027-03-01", D(2026, 8, 9), "boh", None)] == ["12 marzo 1971", "1° marzo 2027", "9 agosto 2026", None, None] and P.data_a_parole("2026-08-09", "en") == "9 August 2026" and P.data_a_parole("2026-08-09", "es") == "9 de agosto de 2026" and P.data_a_parole("2026-08-09", "de") == "9. August 2026", "le date a parole")
ver([P.soldi(x) for x in (1250.5, "1.250,50 €", 3, "boh")] == ["1.250,50", "1.250,50", "3,00", None] and P.soldi(1250.5, "en") == "1,250.50", "i soldi")
ver([P.sesso(x) for x in ("F", "Sig.ra", "Sig.", "m", "Andrea", "Ada", None, "NREDAA71C52E472X", "CNTVIO88P05G698Y")] == ["F", "F", "M", "M", None, None, None, "F", "M"], "uomo o donna, solo se c'è scritto")


# ------------------------------------------------------------------ un giro intero
def risponde(*risposte):
    """L'AI a cui si chiede il programma: una risposta per volta, e le altre domande a parte non sono sue."""
    coda, RIGA_DETTE[:] = list(risposte), []

    def riga(messaggi, *_a, **_k):
        if "IL MODELLO «" not in messaggi[-1]["content"] and not any("IL MODELLO «" in str(x["content"]) for x in messaggi):
            return None
        RIGA_DETTE.append(messaggi[-1]["content"])
        return coda.pop(0) if len(coda) > 1 else coda[0]
    RIGA[0] = riga


RIGA_DETTE = []
LEGGI = [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Corso innesto", "file": ["modello attestato.docx", "corso.xlsx"]})]
CREA = [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/Corso innesto/DOCUMENTI PREPARATI"], "testo": "DOCUMENTI PREPARATI"})]
DETTO = "Ho creato 3 attestati nella cartella Corso innesto: Ada Neri, Ivo Conti e Dina Moro. A Dina Moro manca il luogo di nascita: il posto è rimasto da riempire. Restano fuori Ida Conti (5 ore) e Ugo Ferri (2 ore)."
TRE = ["Attestato Conti Ivo.docx", "Attestato Moro Dina.docx", "Attestato Neri Ada.docx", "corso.xlsx", "modello attestato.docx"]


def li(d):
    return sorted(p.name for p in d.iterdir())


pulita()
d = il_corso()
prima = {p.name: p.read_bytes() for p in d.iterdir()}
risponde(PROG)
r, volte = jack(CHIEDE, LEGGI, CREA, DETTO, cartella=str(DOC))
visto = json.dumps(volte[-1], ensure_ascii=False)
ver(li(d) == TRE and all((d / n).read_bytes() == b for n, b in prima.items()), "tre attestati, e il modello e l'Excel com'erano", li(d))
ver(si_legge(d / TRE[2]).split("\n")[2:5] == ["Ada Neri", "nato/a a Latina il 12 marzo 1971", "ha seguito il corso di innesto per un totale di 12 ore su 12."] and "nato/a a [LUOGO] il 1° giugno 1995" in si_legge(d / TRE[1]) and "9 ore su 12" in si_legge(d / TRE[0]), "dentro ci sono i dati giusti", si_legge(d / TRE[1]))
ver(si_legge(d / TRE[0], "word/header1.xml") == "Circolo Le Due Querce - anno 2026" and zipfile.ZipFile(d / TRE[0]).read("word/media/logo.png") == FOTO, "con l'intestazione e il logo del modello")
ver("DOCUMENTI GIA' PREPARATI" in visto and "Conti Ida: 5 ore su 9" in visto and "Creati dal modello, controllati: 3 documenti" in visto and "Attestato Moro Dina»: LUOGO" in visto and len(RIGA_DETTE) == 1, "che cosa sa l'AI", visto[-3000:])
ver(r["reply"].startswith("Ho creato 3 attestati") and len(volte) == 3, "e la risposta va bene così", (len(volte), r["reply"][:300]))
ver(not DOMANDE, "l'ha chiesto lui: nessuna conferma", DOMANDE)

# Risponde senza averli creati, o li mostra e chiede: li crea l'app
for nome, risposta in {"risponde e basta": "Gli attestati spettano ad Ada Neri, Ivo Conti e Dina Moro.", "chiede se crearli": "Spettano ad Ada Neri, Ivo Conti e Dina Moro. Li creo?", "fa una domanda vera": "Ho i dati. Dina Moro dov'è nata? Senza il luogo di nascita non posso finire il suo."}.items():
    pulita()
    d = il_corso()
    risponde(PROG)
    r, volte = jack(CHIEDE, LEGGI, risposta, DETTO, cartella=str(DOC))
    ver(li(d) == TRE and r["reply"].startswith("Ho creato 3"), f"{nome}: li crea l'app", (li(d), r["reply"][:200]))

# Non dice che manca un dato: glielo si fa dire
pulita()
d = il_corso()
risponde(PROG)
r, volte = jack(CHIEDE, LEGGI, CREA, "Fatto, ho creato i 3 attestati nella cartella Corso innesto.", DETTO, cartella=str(DOC))
ver(r["reply"].startswith("Ho creato 3 attestati") and any("manca un dato" in str(x["content"]) for x in volte[-1]) and li(d) == TRE, "il dato che manca si dice", (r["reply"][:200], str(volte[-1][-1])[:600]))

# Li scrive a mano: una volta la si ferma, e quelli fatti sono col modello
pulita()
d = il_corso()
risponde(PROG)
A_MANO = [("crea_file", {"tipo": "word", "titolo": "Attestato Ada Neri", "sezioni": [{"testo": "Si attesta che Ada Neri ha fatto 20 ore."}]})]
r, volte = jack(CHIEDE, LEGGI, A_MANO, CREA, DETTO, cartella=str(DOC))
ver("NON FATTO: quei documenti sono gia' preparati" in json.dumps(volte[-1], ensure_ascii=False) and li(d) == TRE, "scritto a mano: no", (li(d), json.dumps(volte[-1], ensure_ascii=False)[-1500:]))

# Il foglio letto da solo: il modello lo apre l'app, e non c'e' un altro programma che conta le ore
pulita()
d = il_corso()
risponde(PROG)
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/Corso innesto/corso.xlsx"]})], CREA, DETTO, cartella=str(DOC))
ver(li(d) == TRE and "l'ha aperto l'app" in json.dumps(volte[1], ensure_ascii=False), "letta solo la tabella: il modello lo apre l'app", (li(d), json.dumps(volte[1], ensure_ascii=False)[-1500:]))
pulita()
d = il_corso()
risponde(PROG)
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/Corso innesto/modello attestato.docx"]})], CREA, DETTO, cartella=str(DOC))
ver(li(d) == TRE, "letto solo il modello: la tabella la apre l'app", li(d))

# Il programma sbagliato torna indietro; quello che non si aggiusta lascia fare a lei, e il file col nome segnaposto non nasce mai
pulita()
d = il_corso()
risponde("documenti = [", PROG)
jack(CHIEDE, LEGGI, CREA, DETTO, cartella=str(DOC))
ver(li(d) == TRE and len(RIGA_DETTE) == 2 and "Non va: " in RIGA_DETTE[1], "il programma corretto al secondo giro", (li(d), RIGA_DETTE[1:]))
for storto in ("NIENTE", "documenti = [1 / 0]"):
    pulita()
    d = il_corso()
    risponde(storto)
    r, volte = jack(CHIEDE, LEGGI, CREA, "Non ci sono riuscito.", cartella=str(DOC))
    ver(li(d) == ["corso.xlsx", "modello attestato.docx"] and "DOCUMENTI GIA' PREPARATI" not in json.dumps(volte[-1], ensure_ascii=False) and "nessun documento preparato" in json.dumps(volte[-1], ensure_ascii=False), f"«{storto}»: niente di preparato, niente file", li(d))

# Ce n'e' gia' uno, scritto da lui: non si tocca
pulita()
d = il_corso()
(d / "Attestato Neri Ada.docx").write_bytes(word(["il mio"]))
risponde(PROG)
r, volte = jack(CHIEDE, LEGGI, CREA, DETTO, cartella=str(DOC))
ver(si_legge(d / "Attestato Neri Ada.docx") == "il mio" and "Ada Neri" in si_legge(d / "Attestato Neri Ada (2).docx") and "c'era gia'" in json.dumps(volte[-1], ensure_ascii=False), "quello che c'era resta, il nuovo è «(2)»", li(d))

# In una cartella nuova, detta da lui; solo alcuni; e rifarli no
pulita()
d = il_corso()
risponde(PROG.replace("note = [", "cartella = 'Attestati pronti'\nnote = ["))
r, volte = jack(CHIEDE + " Mettili in una cartella nuova che si chiama Attestati pronti.", LEGGI, [("pc_file_cambia", {**json.loads(json.dumps(CREA[0][1])), "file": ["Documenti/Corso innesto/Attestati pronti/DOCUMENTI PREPARATI"]})], DETTO, cartella=str(DOC))
ver(li(d) == ["Attestati pronti", "corso.xlsx", "modello attestato.docx"] and li(d / "Attestati pronti") == TRE[:3], "nella cartella detta", (li(d), json.dumps(volte[-1], ensure_ascii=False)[-900:]))
ver(M.dove_metterli(m, "Attestati pronti") == "Documenti/Corso/Attestati pronti" and M.dove_metterli(m, "") == "Documenti/Corso" and M.dove_metterli(m, "Desktop/Pronti") == "Desktop/Pronti" and M.dove_metterli(m, "cartella Corso") == "Documenti/Corso", "dove vanno")
pulita()
d = il_corso()
risponde(PROG)
s = stato(CHIEDE)
letto = leggi(s, azione="leggi", cartella="Documenti/Corso innesto", file=["modello attestato.docx", "corso.xlsx"])
ver("DOCUMENTI GIA' PREPARATI" in letto and s["da_fare_lei"] == s["da_fare_comunque"] == [s["dal_modello"]["chiamata"]], "preparati, e promessi", letto[-800:])
uno = usa(s, **{**s["dal_modello"]["chiamata"][1], "nomi": ["Attestato Conti Ivo"]})
ver(li(d) == [TRE[0], *TRE[3:]] and "1 documento in" in uno, "solo quello che dice", (li(d), uno))
ver("non e' fra i documenti" in usa(s, **{**s["dal_modello"]["chiamata"][1], "nomi": ["Attestato Verdi"]}), "uno che non c'è")
tutti = usa(s, **s["dal_modello"]["chiamata"][1])
ver(li(d) == TRE and "GIA' FATTI" in usa(s, **s["dal_modello"]["chiamata"][1]) and li(d) == TRE and not s["da_fare_lei"] and not s["da_fare_comunque"], "il resto, e poi basta", (li(d), tutti))
ver([x["testo"][:36] for x in s["ricevute"]][-1].startswith("Creati 3 documenti dal modello") and len(s["ricevute"]) <= 2, "una ricevuta sola", s["ricevute"])
ver(M.fermo(s, "scrivi", {"azione": "scrivi", "file": ["Attestato Neri Ada.txt"], "testo": "x"}) == "", "dopo averli creati non ferma più niente")

# Letta un'altra tabella si rifanno; e se quella non c'entra, restano quelli di prima
pulita()
d = il_corso()
excel(d / "quote.xlsx", Quote=[["Socio", "Quota"], ["Ada Neri", 30], ["Ivo Conti", 30]])
for seconda, quanti in (("NIENTE", 3), (PROG.replace("if h < 9", "if h < 12"), 2)):
    risponde(PROG, seconda)
    s = stato(CHIEDE)
    leggi(s, azione="leggi", cartella="Documenti/Corso innesto", file=["modello attestato.docx", "corso.xlsx"])
    leggi(s, azione="leggi", file=["Documenti/Corso innesto/quote.xlsx"])
    ver(len(RIGA_DETTE) == 2 and len(s["dal_modello"]["documenti"]) == quanti and s["da_fare_comunque"] == [s["dal_modello"]["chiamata"]] == s["da_fare_lei"], f"un'altra tabella: {quanti}", (len(RIGA_DETTE), s["da_fare_lei"]))

# Fermo: una volta sola, e poi l'app non li fa più
s = stato(CHIEDE)
leggi(s, azione="leggi", cartella="Documenti/Corso innesto", file=["modello attestato.docx", "corso.xlsx"])
a = {"azione": "scrivi", "file": ["Documenti/Corso innesto/Attestato Ada Neri.docx"], "testo": "x"}
ver(M.fermo(s, "scrivi", {**a, "file": ["Documenti/Corso innesto/Elenco attestati.txt"]}) == "" and M.fermo(s, "scrivi", a).startswith("NON FATTO") and M.fermo(s, "scrivi", a) == "" and not s["da_fare_lei"] and al_posto_suo.chiamata(s, "", "Fatto.") is None, "insiste: fa lei, e l'app no", s["da_fare_lei"])
s["dal_modello"].pop("detto")
ver("Conti Ida: 5 ore su 9" in M.fermo(s, "scrivi", {**a, "file": ["Attestato Ida Conti.docx"]}), "a chi non ne ha diritto")
s["dal_modello"].pop("detto")
ver(M.fermo(s, "copia", {"azione": "copia", "file": ["Documenti/Corso innesto/modello attestato.docx"], "nomi": ["a.docx"]}).startswith("NON FATTO"), "il modello copiato uno per volta")

# Un permesso solo, con davanti l'elenco; e se dice di no, niente
pulita()
d = il_corso()
risponde(PROG)
s = stato(CHIEDE, modo="chiedi")
leggi(s, azione="leggi", cartella="Documenti/Corso innesto", file=["modello attestato.docx", "corso.xlsx"])
casa_finta.RISPOSTA[0] = "NON FATTO: l'utente ha detto di no."
ver(usa(s, **s["dal_modello"]["chiamata"][1]) == casa_finta.RISPOSTA[0] and li(d) == ["corso.xlsx", "modello attestato.docx"], "ha detto di no", li(d))
casa_finta.RISPOSTA[0] = ""
DOMANDE.clear()
usa(s, **s["dal_modello"]["chiamata"][1])
ver(li(d) == TRE and len(DOMANDE) == 1 and "Attestato Moro Dina.docx" in json.dumps(DOMANDE[0][2], ensure_ascii=False) and "gia_permessi" not in s, "un permesso solo per tutti", DOMANDE)

# «Prima fammi vedere chi»: si prepara e si aspetta
pulita()
d = il_corso()
risponde(PROG)
r, volte = jack(CHIEDE + " Prima di crearli fammi vedere a chi spettano.", LEGGI, "Spettano ad Ada Neri, Ivo Conti e Dina Moro. Li creo?", cartella=str(DOC))
ver(li(d) == ["corso.xlsx", "modello attestato.docx"] and "aspetta il suo sì" in json.dumps(volte[1], ensure_ascii=False), "prima li vuole vedere: si aspetta", li(d))

risponde(PROG)
r, volte = jack("sì, creali", CREA, LEGGI, DETTO, prima=({"role": "user", "content": CHIEDE + " Prima di crearli fammi vedere a chi spettano."}, {"role": "assistant", "content": "Spettano ad Ada Neri, Ivo Conti e Dina Moro. Li creo?"}), cartella=str(DOC))
ver(li(d) == TRE and "aspetta il suo sì" not in json.dumps(volte[-1], ensure_ascii=False), "e dopo il suo sì si fanno", (li(d), json.dumps(volte[-1], ensure_ascii=False)[-1500:]))

# In PDF: nascono come il modello, e la chiamata per convertirli è già scritta
pulita()
d = il_corso()
risponde(PROG)
s = stato(CHIEDE + " Li vorrei in PDF.")
leggi(s, azione="leggi", cartella="Documenti/Corso innesto", file=["modello attestato.docx", "corso.xlsx"])
esito = usa(s, **s["dal_modello"]["chiamata"][1])
ver('"azione": "converti"' in esito and "Corso innesto/Attestato Neri Ada.docx" in esito and not M.in_pdf(CHIEDE), "li vuole in PDF", esito)

# Un .xlsx e un modello, ma vuole sapere un'altra cosa: zitto
pulita()
d = il_corso()
risponde(PROG)
for q in ("Nei Documenti, cartella Corso innesto: quante ore ha fatto Ivo Conti?", "Nella cartella Corso innesto dei Documenti riassumimi il modello e l'elenco degli iscritti"):
    r, volte = jack(q, LEGGI, "Ivo Conti ha fatto 9 ore.", cartella=str(DOC))
    ver(not RIGA_DETTE and "DOCUMENTI GIA' PREPARATI" not in json.dumps(volte[-1], ensure_ascii=False), f"zitto: «{q[-40:]}»", RIGA_DETTE)

# Tanti insieme: poche domande al computer per ognuno
pulita()
d = DOC / "Tanti"
d.mkdir()
(d / "modello lettera.docx").write_bytes(word(["Cara [NOME],", "la quota del [ANNO] è di [QUOTA] euro."]))
excel(d / "soci.xlsx", Soci=[["Nome", "Quota"], *[[f"Socia {chr(65 + i // 26)}{chr(97 + i % 26)}ra", 20 + i] for i in range(60)]])
risponde("documenti = [{'file': 'Lettera ' + r['Nome'], 'NOME': r['Nome'], 'ANNO': 2027, 'QUOTA': r['Quota']} for r in fogli['Soci']]")
s = stato("Nella cartella Tanti dei Documenti c'è il modello della lettera e l'elenco delle socie: preparami una lettera per ogni socia per la quota del 2027")
leggi(s, azione="leggi", cartella="Documenti/Tanti", file=["modello lettera.docx", "soci.xlsx"])
casa_finta.CHIESTE.clear()
via = time.time()
esito = usa(s, **s["dal_modello"]["chiamata"][1])
ver(len(li(d)) == 62 and len(casa_finta.CHIESTE) <= 65 and time.time() - via < 20, "sessanta lettere: una domanda al computer per ognuna", (len(li(d)), len(casa_finta.CHIESTE), round(time.time() - via, 1)))
ver(si_legge(d / "Lettera Socia Bcra.docx") == "Cara Socia Bcra,\nla quota del 2027 è di 48,00 euro." and len(esito) < 4000, "l'ultima è giusta come la prima", (li(d)[:3], esito[:600]))

# ------------------------------------------------------------------ altri modelli
pulita()
S = DOC / "Solleciti"
S.mkdir()
(S / "lettera sollecito.docx").write_bytes(word(["Spett.le <<Cliente>>", "ci risulta da pagare la fattura n. <<Numero>> del <<Data>>, di € <<Importo>>.", "Totale: € <<Importo>>"], "Falegnameria Pioppo"))
excel(S / "fatture.xlsx", Fatture=[["Numero", "Data", "Cliente", "Importo", "Pagata"], [12, D(2026, 9, 3), "Trattoria Il Faro", 1250.5, "no"], [13, D(2026, 9, 9), "Bar Sole", 80, "sì"], [14, D(2026, 10, 1), "Officina Lupo", 300, "no"]])
risponde("documenti = [{'file': f\"Sollecito {r['Cliente']}\", 'Cliente': r['Cliente'], 'Numero': r['Numero'], 'Data': r['Data'], 'Importo': r['Importo']} for r in fogli['Fatture'] if r['Pagata'] == 'no']\nesclusi = [r['Cliente'] + ': pagata' for r in fogli['Fatture'] if r['Pagata'] != 'no']")
jack("Nei Documenti, cartella Solleciti, c'è la lettera: preparane una per ogni cliente che non ha pagato, prendi i dati da fatture.xlsx", [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Solleciti", "file": ["lettera sollecito.docx", "fatture.xlsx"]})], "Ecco, due solleciti: Trattoria Il Faro e Officina Lupo.", cartella=str(DOC))
ver(li(S) == ["Sollecito Officina Lupo.docx", "Sollecito Trattoria Il Faro.docx", "fatture.xlsx", "lettera sollecito.docx"], "i solleciti", li(S))
ver(si_legge(S / "Sollecito Trattoria Il Faro.docx") == "Spett.le Trattoria Il Faro\nci risulta da pagare la fattura n. 12 del 03/09/2026, di € 1.250,50.\nTotale: € 1.250,50", "l'importo e la data come si scrivono", si_legge(S / "Sollecito Trattoria Il Faro.docx") if (S / "Sollecito Trattoria Il Faro.docx").exists() else "")

pulita()
(DOWN / "invitation template.docx").write_bytes(word(["Dear {{Guest}},", "you are invited on {{Date}} at the Old Mill.", "Table {{Table}}"]))
excel(DOWN / "guests.xlsx", Guests=[["Guest", "Date", "Table"], ["Mr Reed", D(2027, 5, 8), 3], ["Mrs Hill", D(2027, 5, 9), None]])
risponde("documenti = [{'file': 'Invitation ' + r['Guest'], 'Guest': r['Guest'], 'Date': data_a_parole(r['Date'], 'en'), 'Table': r['Table'] or MANCA} for r in fogli['Guests']]")
r, volte = jack("In Downloads there is invitation template.docx and guests.xlsx: please make one invitation for each guest", [("pc_file_leggi", {"azione": "leggi", "cartella": "Download", "file": ["invitation template.docx", "guests.xlsx"]})], [("pc_file_cambia", {"azione": "scrivi", "file": ["Download/DOCUMENTI PREPARATI"], "testo": "DOCUMENTI PREPARATI"})],
                "I made 2 invitations in Downloads. For Mrs Hill the table is missing.", cartella=str(DOC))
ver(li(DOWN) == ["Invitation Mr Reed.docx", "Invitation Mrs Hill.docx", "guests.xlsx", "invitation template.docx"] and si_legge(DOWN / "Invitation Mr Reed.docx") == "Dear Mr Reed,\nyou are invited on 8 May 2027 at the Old Mill.\nTable 3" and r["reply"].startswith("I made 2"), "gli inviti in inglese", (li(DOWN), r["reply"], si_legge(DOWN / "Invitation Mr Reed.docx"), json.dumps(volte[-1], ensure_ascii=False)[-900:]))

pulita()
(DOC / "etichetta.txt").write_text("[PRODOTTO]\nlotto [LOTTO] - da consumare entro il [SCADENZA]\n", "utf-8")
(DOC / "vasetti.csv").write_text("Prodotto;Lotto;Scadenza\nMiele di acacia;L1;31/12/2027\nMiele di castagno;L2;30/11/2027\nPolline;L3;15/10/2027\n", "utf-8")
risponde("documenti = [{'file': 'Etichetta ' + r['Prodotto'], 'PRODOTTO': r['Prodotto'], 'LOTTO': r['Lotto'], 'SCADENZA': r['Scadenza']} for r in fogli['vasetti']]")
jack("Nei Documenti c'è etichetta.txt, che è il modello, e vasetti.csv: fammi un'etichetta per ogni prodotto", [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti", "file": ["etichetta.txt", "vasetti.csv"]})], "Ecco le 3 etichette.", cartella=str(DOC))
ver((DOC / "Etichetta Polline.txt").exists() and (DOC / "Etichetta Polline.txt").read_text("utf-8").split("\n")[:2] == ["Polline", "lotto L3 - da consumare entro il 15/10/2027"] and len(li(DOC)) == 5, "le etichette, da un testo e un CSV", li(DOC))

pulita()
d = il_corso(modello=libre(["Si attesta che [NOME E COGNOME]", "nato/a a [LUOGO] il [DATA DI NASCITA]", "anno [ANNO], ore [ORE], firma ________"]), nome="modello attestato.odt")
risponde(PROG)
jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Corso innesto", "file": ["modello attestato.odt", "corso.xlsx"]})], CREA, DETTO, cartella=str(DOC))
ver((d / "Attestato Conti Ivo.odt").exists() and "Si attesta che Ivo Conti" in si_legge(d / "Attestato Conti Ivo.odt", "content.xml"), "un modello di LibreOffice, sul computer", li(d))

# ------------------------------------------------------------------ com'è attaccato, e i testi enormi
ver(fine_lavoro._CONTROLLI["dal modello"]({}, "ciao") == "" and "dal modello" in fine_lavoro._ANCHE_SE_CHIEDE, "il controllo alla fine")
via = time.time()
grande = "[a " * 60_000 + "_ " * 50_000 + "nato/" * 40_000 + "<<" * 50_000 + "{" * 50_000
M._chiavi([(grande[:190_000], False)]), M._quanti_posti(grande), M.vuole(grande), M.prima_vede("prima di " * 50_000), M._senza_campi("MERGEFIELD " + "<w:r><w:instrText>" * 20_000, set()), M._senza_campi("MERGEFIELD " + "<w:fldSimple w:instr=\"" * 20_000, set())
ver(time.time() - via < 3, "i testi enormi", round(time.time() - via, 2))
via = time.time()
grosso = M.leggi(word([f"Riga {i} del contratto, articolo [NOME] e [DATA]" for i in range(4000)]), "c.docx")
for _ in range(3):
    M.riempi(grosso, {"NOME": "Ada", "DATA": "oggi"})
ver(time.time() - via < 12, "un contratto lunghissimo", round(time.time() - via, 2))
RIGA[0] = None
# ---- due modelli, e quale va a chi lo dicono le regole («primo» e «secondo» sollecito: la scuola di musica, 2/1/2027)
def due_modelli():
    d = DOC / "modelli"
    d.mkdir(parents=True, exist_ok=True)
    (d / "primo avviso.docx").write_bytes(word(["Gentile [NOME],", "il libro **[LIBRO]** andava riportato il [SCADENZA]. Lo aspettiamo.", "La biblioteca"], "Biblioteca Le Due Querce"))
    (d / "secondo avviso.docx").write_bytes(word(["Gentile [NOME],", "è il secondo avviso per **[LIBRO]**. Sono dovuti [PENALE] euro.", "La biblioteca"], "Biblioteca Le Due Querce"))
    (DOC / "regole avvisi.docx").write_bytes(word(["Come si avvisa", "Dopo 15 giorni di ritardo parte il primo avviso.", "Dopo 60 giorni parte il secondo avviso, con 10 euro di penale.", "Prima dei 15 giorni non si scrive a nessuno."]))
    excel(DOC / "prestiti fuori.xlsx", Prestiti=[["Nome", "Libro", "Scadenza"], ["Ada Neri", "Il bosco", datetime.datetime(2026, 12, 20)], ["Ivo Conti", "La luna", datetime.datetime(2026, 10, 1)], ["Dina Moro", "Il mare", datetime.datetime(2027, 1, 10)]])
    return d


CHIEDE_2 = ("In biblioteca devo avvisare chi è in ritardo. I prestiti sono in prestiti fuori.xlsx nei Documenti e come si fa è scritto in regole avvisi.docx, lì accanto. Le lettere da usare sono nella cartella modelli, sempre lì. Mi prepari quelle che servono, in Word, una per file, col nome della persona? "
            "Mettile in una cartella avvisi, nei Documenti. Oggi è il 18 gennaio 2027.")
LEGGI_2 = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/prestiti fuori.xlsx", "Documenti/regole avvisi.docx", "Documenti/modelli/primo avviso.docx", "Documenti/modelli/secondo avviso.docx"]})]
PROG_2 = """```python
documenti, esclusi = [], []
for r in fogli['Prestiti']:
    giorni = (data('18/01/2027') - data(r['Scadenza'])).days
    if giorni < 15:
        esclusi.append(f"{r['Nome']}: {giorni} giorni su 15")
    elif giorni < 60:
        documenti.append({'modello': 'primo avviso', 'file': 'Avviso ' + r['Nome'], 'NOME': r['Nome'], 'LIBRO': r['Libro'], 'SCADENZA': r['Scadenza'].strftime('%d/%m/%Y')})
    else:
        documenti.append({'modello': 'secondo avviso', 'file': 'Avviso ' + r['Nome'], 'NOME': r['Nome'], 'LIBRO': r['Libro'], 'PENALE': 10})
cartella = 'avvisi'
note = ['15 giorni il primo, 60 il secondo']
```"""
DETTO_2 = "Ho preparato 2 avvisi nella cartella avvisi, nei Documenti: il primo per Ada Neri, il secondo per Ivo Conti con 10 euro di penale. Dina Moro è a 8 giorni e per ora non serve."
def risponde_2(prog):
    def riga(messaggi, *_a, **_k):
        if not any("I MODELLI SONO 2" in str(x["content"]) for x in messaggi):
            return None
        RIGA_DETTE.append(messaggi[-1]["content"])
        return prog
    RIGA_DETTE[:], RIGA[0] = [], riga
pulita()
d = due_modelli()
prima = {p: p.read_bytes() for p in DOC.rglob("*.*") if p.is_file()}
risponde_2(PROG_2)
r, volte = jack(CHIEDE_2, LEGGI_2, [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/avvisi/DOCUMENTI PREPARATI"], "testo": "DOCUMENTI PREPARATI"})], DETTO_2, cartella=str(DOC))
fatti = li(DOC / "avvisi") if (DOC / "avvisi").is_dir() else []
visto = json.dumps(volte[-1], ensure_ascii=False)
ver(fatti == ["Avviso Ada Neri.docx", "Avviso Ivo Conti.docx"], "due avvisi, nella cartella detta", (fatti, visto[-1500:]))
if fatti:
    ver("Il bosco andava riportato il 20/12/2026" in si_legge(DOC / "avvisi" / fatti[0]) and "secondo avviso per La luna. Sono dovuti 10,00 euro" in si_legge(DOC / "avvisi" / fatti[1]).replace("10 euro", "10,00 euro"), "a ognuno la lettera sua", [si_legge(DOC / "avvisi" / x) for x in fatti])
    ver(si_legge(DOC / "avvisi" / fatti[1], "word/header1.xml") == "Biblioteca Le Due Querce", "con l'intestazione del suo modello")
ver(all(p.read_bytes() == b for p, b in prima.items()), "il foglio e i modelli come erano")
ver("dai modelli «primo avviso.docx», «secondo avviso.docx»" in visto and "(dal modello «secondo avviso.docx»)" in visto and len(RIGA_DETTE) == 1 and "(i suoi posti: 'NOME', 'LIBRO', 'PENALE')" in RIGA_DETTE[0] and "regole avvisi.docx" in RIGA_DETTE[0], "che cosa sa l'AI", (RIGA_DETTE[:1], visto[-2500:]))
mm_ = M.insieme([M.leggi(p.read_bytes(), f"Documenti/modelli/{p.name}") for p in sorted(d.iterdir())])
TT_2 = {"Prestiti": [{"Nome": "Ada Neri", "Libro": "Il bosco"}, {"Nome": "Ivo Conti", "Libro": "La luna"}]}
buono_ = "documenti = [{'modello': 'primo avviso', 'file': r['Nome'], 'NOME': r['Nome'], 'LIBRO': r['Libro'], 'SCADENZA': MANCA} for r in fogli['Prestiti']]"
ver(not non_va(M.fai, buono_, TT_2, mm_, CHIEDE_2) and [x["modello"] for x in M.fai(buono_, TT_2, mm_, CHIEDE_2)["documenti"]] == ["primo avviso.docx"] * 2, "tutti col primo", non_va(M.fai, buono_, TT_2, mm_, CHIEDE_2))
ver(not non_va(M.fai, buono_.replace("'primo avviso'", "'Primo avviso.docx'"), TT_2, mm_, CHIEDE_2), "il nome col tipo va bene")
for cambia_, in_, dice in (("'modello': 'primo avviso', ", "", "quale modello usa"), ("'primo avviso'", "'terzo avviso'", "quale modello usa"), ("'primo avviso'", "'secondo avviso'", "'SCADENZA' non c'e'"), (", 'SCADENZA': MANCA", "", "non hai detto che cosa va in 'SCADENZA'")):
    ver(dice in non_va(M.fai, buono_.replace(cambia_, in_), TT_2, mm_, CHIEDE_2), f"si ferma: {dice}", non_va(M.fai, buono_.replace(cambia_, in_), TT_2, mm_, CHIEDE_2))
T_ = {"Documenti/prestiti fuori.xlsx": None}
LETTI_2 = {"Documenti/modelli/primo avviso.docx": "Gentile [NOME], il libro [LIBRO] del [SCADENZA]", "Documenti/modelli/secondo avviso.docx": "Gentile [NOME], il libro [LIBRO], [PENALE] euro", "Documenti/prestiti.csv": "Nome;Libro;Scadenza\nAda;Il bosco;20/12/2026\nIvo;La luna;1/10/2026"}
ver(M.serve({}, CHIEDE_2, LETTI_2) == (["Documenti/modelli/primo avviso.docx", "Documenti/modelli/secondo avviso.docx"], ["Documenti/prestiti.csv"]), "due modelli insieme", M.serve({}, CHIEDE_2, LETTI_2))
ver(M.serve({}, "col modello del secondo avviso fammi una lettera per ognuno", LETTI_2) == (["Documenti/modelli/secondo avviso.docx"], ["Documenti/prestiti.csv"]), "ne nomina uno: quello", M.serve({}, "col modello del secondo avviso fammi una lettera per ognuno", LETTI_2))
ver(M.serve({}, CHIEDE_2, {k.replace("modelli/secondo", "vecchi/secondo"): v for k, v in LETTI_2.items()}) is None, "due modelli in due cartelle diverse: non si sceglie")
for detta_, chiesto_, dove_ in (("avvisi", CHIEDE_2, "Documenti/avvisi"), ("avvisi, nei Documenti", "", "Documenti/avvisi"), ("Avvisi sul desktop", "", "Desktop/Avvisi"), ("avvisi", "salvali nei Documenti in una cartella avvisi", "Documenti/avvisi"), ("avvisi", "mettile in una cartella nuova che si chiama avvisi", "Documenti/modelli/avvisi"), ("avvisi", "salvale in avvisi, una cartella nuova nei Documenti", "Documenti/avvisi")):
    ver(M.dove_metterli(mm_, M._col_posto(detta_, chiesto_)) == dove_, f"la cartella: {detta_!r} {chiesto_[-50:]!r}", M.dove_metterli(mm_, M._col_posto(detta_, chiesto_)))
for q_, si_ in (("mi prepari le lettere col modello, una per file?", True), ("fammi gli attestati dal modello, ognuno nel suo file", True), ("prepara i solleciti dai modelli, una lettera a famiglia", True), ("prepara i contratti che mancano, un Word ciascuno, coi modelli nella cartella", True), ("crea i diplomi dal modello: ognuno in un documento suo", True),
                ("fammi una lettera dal modello", False), ("fammi un riassunto del modello, una pagina per file", False), ("unisci le lettere in un file solo", False)):
    ver(M.vuole(q_, "modello.docx") is si_, f"{'uno per ognuno' if si_ else 'no'}: {q_}")
M._col_posto("a", "a nei " * 2000), M._UNO_PER.search("un per " * 20_000), M._UNO_PER.search("un'" * 30_000)
# ---- la cartella giusta, uno solo o uno per ognuno, il modello col punto nel nome (2/1/2027)
CARTELLE = [  # quello che scrive il programma, la richiesta, dove devono finire
("lettere","Fammi le lettere, sul Desktop ci sono i modelli, mettile in una cartella lettere nei Documenti.","Documenti/lettere"),
("lettere","preparami le lettere nei documenti trovi i modelli e il foglio poi salvale in una cartella lettere sul desktop","Desktop/lettere"),
("solleciti","Prepara i solleciti. I modelli stanno nella cartella solleciti nei Download, tu mettili in una cartella solleciti nei Documenti.","Documenti/solleciti"),
("avvisi","Mi servono gli avvisi: nei Documenti c'è il foglio. Mettili sul Desktop in una cartella avvisi.","Desktop/avvisi"),
("avvisi","Mi servono gli avvisi, nei Documenti c'è il foglio. Mettili sul Desktop in una cartella avvisi.","Desktop/avvisi"),
("contratti","Dal foglio dei contratti nei Documenti prepara un contratto per ogni persona e mettili in una cartella contratti sul Desktop.","Desktop/contratti"),
("attestati","Ho il modello degli attestati nei Download. Fanne uno per ognuno, in una cartella attestati sul Desktop.","Desktop/attestati"),
("attestati","Il modello degli attestati nei Download è quello giusto. Uno per ognuno nella cartella attestati.","Documenti/scuola/modelli/attestati"),
("solleciti pronti","mettili in una cartella solleciti pronti sul desktop","Desktop/solleciti pronti"),
("avvisi gennaio","mettili nella cartella avvisi gennaio dentro i Documenti","Documenti/avvisi gennaio"),
("avvisi","mettili nella cartella avvisi che sta nei Documenti","Documenti/avvisi"),
("avvisi","mettili nella cartella «avvisi» dei Documenti","Documenti/avvisi"),
("avvisi","mettili in Documenti/avvisi","Documenti/avvisi"),
("avvisi","mettili nei documenti, cartella avvisi","Documenti/avvisi"),
("avvisi","nei Documenti fai una cartella avvisi e mettili lì","Documenti/avvisi"),
("avvisi","crea nei Documenti la cartella avvisi e mettili lì","Documenti/avvisi"),
("avvisi","crea sul desktop una cartella che si chiama avvisi","Desktop/avvisi"),
("avvisi","Mettili in una nuova cartella sul Desktop chiamata avvisi","Desktop/avvisi"),
("avvisi","Mettili in una cartella sul Desktop, chiamala avvisi","Desktop/avvisi"),
("avvisi","mettili sul Desktop, nella cartella avvisi","Desktop/avvisi"),
("avvisi","mettili sul mio desktop in avvisi","Desktop/avvisi"),
("avvisi","mettili nella cartella avvisi della scrivania","Desktop/avvisi"),
("avvisi","Gli avvisi dei Documenti sono vecchi. Mettili nella cartella avvisi accanto ai modelli.","Documenti/scuola/modelli/avvisi"),
]
for detta, chiede, giusta in CARTELLE:
    ver((dove := M.dove_metterli({"dove": "Documenti/scuola/modelli/lettera.docx"}, M._col_posto(detta, chiede))) == giusta, f"la cartella: {chiede[:70]}", dove)
UNO_SOLO = ["I dati stanno in due file diversi. Prepara il contratto per Ada Neri dal modello.","compila il modello per Ada Neri, i dati sono in due documenti separati","Fammi un documento a nome di Ada Neri col modello","Prepara una ricevuta a nome di Ada Neri dal modello","fammi una lettera per persona di fiducia dal modello, è per Ada Neri","Compila il modello della delega a nome mio","Fammi dal modello un contratto a cliente nuovo, Ada Neri","Scrivi una lettera a famiglia Neri usando il modello","Prepara la lettera alla famiglia Neri dal modello","Compila il modello con i dati di Ada Neri","Fammi dal modello una lettera per cliente Ada Neri","Dal modello fai il contratto di Ada Neri, i due file separati dell'anno scorso lasciali stare"]
for chiede in UNO_SOLO:
    ver(not M.vuole(chiede, "modello contratto.docx"), f"uno solo: {chiede[:70]}")
for chiede in ("compila il modello per ogni socio", "fammi un contratto per cliente", "prepara le lettere in file separati dal modello", "fammi una ricevuta a persona", "fai un attestato per alunno col modello", "prepara i contratti dal modello, uno per ognuno di quelli di Latina", "fanne un file per nome"):
    ver(M.vuole(chiede, "modello contratto.docx"), f"uno per ognuno: {chiede}")
mk_ = lambda dove: {"dove": dove, "testo": "[NOME] [X]", "posti": {"NOME": "nome", "X": "nome"}, "righe": [], "tipo": ".txt", "famiglia": ""}  # noqa: E731
tre_ = M.insieme([mk_("D/sollecito.bis.docx"), mk_("D/avviso n.uno.docx"), mk_("D/sollecito.docx")])
ver([(M.il_suo(tre_, q) or {}).get("dove") for q in ("sollecito.bis", "avviso n.uno", "«Sollecito»", "sollecito.bis.docx", " sollecito.docx", None, 5)] == ["D/sollecito.bis.docx", "D/avviso n.uno.docx", "D/sollecito.docx", "D/sollecito.bis.docx", "D/sollecito.docx", None, None], "il modello col punto nel nome")

DUE_ = {"Documenti/m/sollecito.docx": "Gentile [NOME], deve [IMPORTO]", "Documenti/m/secondo sollecito.docx": "Gentile [NOME], deve ancora [IMPORTO] e [PENALE]", "Documenti/rate.csv": "Nome;Importo;Giorni\nAda Neri;50;10\nIvo Conti;30;70"}
for chiede, quanti in (("Prepara i solleciti dai modelli, uno per ognuno: dopo 60 giorni il secondo sollecito, prima quello normale.", 2), ("Prepara i solleciti per tutti. Chi è oltre 60 giorni deve avere il secondo sollecito.", 2), ("prepara i solleciti dai modelli, uno per ognuno", 2),
                       ("prepara il secondo sollecito per tutti", 1)):
    ver(len((M.serve({}, chiede, DUE_) or ([],))[0]) == quanti, f"quanti modelli: {chiede}", M.serve({}, chiede, DUE_))
RIGA[0] = None
# ---- «sul desktop» non e' una cartella accanto al modello, e «i contratti dei nuovi assunti» sono tanti (un revisore, 2/1/2027)
MIO = {"dove": "Documenti/nuoto/modelli/ricevuta.docx"}
for detta, chiesto, atteso in (("sul desktop", "metti tutto sul desktop", "Desktop"), ("", "metti tutto sul desktop", "Desktop"), ("nei documenti", "mettile nei documenti", "Documenti"), ("nei miei documenti", "x", "Documenti"), ("sulla scrivania", "x", "Desktop"), ("nei download", "x", "Download"),
                               ("sul desktop nella cartella ricevute", "x", "Desktop/ricevute"), ("desktop, cartella ricevute", "x", "Desktop/ricevute"), ("stessa cartella", "x", "Documenti/nuoto/modelli"), ("accanto al modello", "x", "Documenti/nuoto/modelli"), ("nella cartella del modello", "x", "Documenti/nuoto/modelli"),
                               ("ricevute", "nella cartella nuoto che sta nei documenti fai una cartella ricevute", "Documenti/nuoto/ricevute"), ("nuoto", "mettile nella cartella nuoto", "Documenti/nuoto"), ("ricevute", "mettile in una cartella ricevute dentro scaricati", "Download/ricevute"),
                               ("inviti festa", "fammi una cartella nuova sul desktop, chiamala inviti festa, e mettici tutto", "Desktop/inviti festa"), ("ricevute", "mettile nella cartella ricevute", "Documenti/nuoto/modelli/ricevute"), ("documenti pronti", "x", "Documenti/nuoto/modelli/documenti pronti"),
                               ("", "fai le ricevute", "Documenti/nuoto/modelli"), ("", "il foglio sta nei documenti, fai le ricevute", "Documenti/nuoto/modelli")):
    ver((dove := M.dove_metterli(MIO, M._col_posto(detta, chiesto))) == atteso, f"«{detta}» | {chiesto[:60]}", dove)
for chiesto, modello, si in (("compilami i contratti dei nuovi assunti", "contratto.docx", True), ("fai tutte le tessere dei soci", "tessera.docx", True), ("fai gli inviti, gli invitati sono nell'excel", "invito.docx", True), ("preparami gli attestati del corso, i nomi sono in excel", "attestato.docx", True),
                             ("a ogni famiglia va una lettera, falle tu", "lettera.docx", True), ("compila la scheda di Bianchi, Dotti e Marchetti", "scheda.docx", True), ("fai una lettera sola valida per tutti", "lettera.docx", False),
                             ("scrivimi un preventivo per il signor Nardi con tutti i lavori del foglio", "preventivo.docx", False), ("riempi il verbale con le presenze di ieri sera", "verbale.docx", False)):
    ver(M.vuole(chiesto, modello) is si, f"{'tanti' if si else 'uno'}: {chiesto}")
CARTELLINO = {"D/cartellino.docx": "Ciao, sono [NOME]", "D/soci.csv": "Nome;Quota\nAda;10\nBea;20\nIvo;30"}
ver(M.serve({}, "fammi un cartellino per ognuno", CARTELLINO) and not M.serve({}, "fammi un cartellino per ognuno", {"D/appunti.docx": "Ricorda [Ada] domani", "D/soci.csv": CARTELLINO["D/soci.csv"]}), "un posto solo: basta se il file si chiama cosi'")
fine()
