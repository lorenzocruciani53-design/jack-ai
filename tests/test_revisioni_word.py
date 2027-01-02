"""«Tieni le correzioni di Paola e togli quelle di Renzo, tranne il giorno della festa, e fammi la versione pulita»: le revisioni di Word (app/revisioni_word.py, 2/1/2027).
I documenti si fanno qui, con l'XML scritto a mano come lo scrive Word. Senza AI, senza rete, senza Word."""
import io
import random
import re
import time
import zipfile

from casa_finta import fine, ver

import docx

from app import revisioni_word as R

P, F, I = "Paola Verdi", "Renzo Fonti", "Ines"
NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
      'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" mc:Ignorable="w14"')
CAPO = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_b = io.BytesIO()
docx.Document().save(_b)
BASE = _b.getvalue()
N = [100]
IMMAGINE = bytes(random.Random(7).randrange(256) for _ in range(5000))


# ------------------------------------------------------------------ i mattoni
def di(chi):
    N[0] += 1
    return f'w:id="{N[0]}" w:author="{chi}" w:date="2027-01-02T10:00:00Z"'


def r(t, aspetto=""):
    return f'<w:r>{"<w:rPr>" + aspetto + "</w:rPr>" if aspetto else ""}<w:t xml:space="preserve">{t}</w:t></w:r>'


def barrato(t):
    return f'<w:r><w:delText xml:space="preserve">{t}</w:delText></w:r>'


def piu(chi, x):
    return f"<w:ins {di(chi)}>{x if x.startswith('<') else r(x)}</w:ins>"


def meno(chi, x):
    return f"<w:del {di(chi)}>{x if x.startswith('<') else barrato(x)}</w:del>"


def p(*pezzi, pr="", fine_=""):
    """fine_: i segni sulla fine del paragrafo, [("ins", chi)]."""
    segni = "".join(f"<w:{che} {di(chi)}/>" for che, chi in fine_)
    pr += f"<w:rPr>{segni}</w:rPr>" if segni else ""
    return f"<w:p>{'<w:pPr>' + pr + '</w:pPr>' if pr else ''}{''.join(pezzi)}</w:p>"


def tabella(*righe):
    return f'<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/></w:tblPr><w:tblGrid><w:gridCol w:w="4000"/><w:gridCol w:w="4000"/></w:tblGrid>{"".join(righe)}</w:tbl>'


def riga(*caselle, segno=""):
    return f"<w:tr>{'<w:trPr>' + segno + '</w:trPr>' if segno else ''}{''.join(c if c.startswith('<w:tc>') else f'<w:tc><w:tcPr><w:tcW w:w=' + chr(34) + '4000' + chr(34) + f' w:type=' + chr(34) + 'dxa' + chr(34) + f'/></w:tcPr>{c}</w:tc>' for c in caselle)}</w:tr>"


SEZIONE = '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr>'


def documento(corpo, testata="", note="", commenti="", impostazioni="<w:trackRevisions/>", coda=SEZIONE, in_piu=(), come="utf-8"):
    """Un .docx vero: quello di python-docx, col nostro testo e i pezzi in piu'."""
    z, f = zipfile.ZipFile(io.BytesIO(BASE)), io.BytesIO()
    tipi, rels, pezzi = "", "", {"word/media/foto.png": IMMAGINE}
    ct, rt = "application/vnd.openxmlformats-officedocument.wordprocessingml.", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
    for nome, dentro, tag in (("header9", testata, "hdr"), ("footnotes", note, "footnotes"), ("comments", commenti, "comments")):
        if dentro:
            pezzi[f"word/{nome}.xml"] = (CAPO + f"<w:{tag} {NS}>{dentro}</w:{tag}>").encode()
            tipi += f'<Override PartName="/word/{nome}.xml" ContentType="{ct}{nome.rstrip("9")}+xml"/>'
            rels += f'<Relationship Id="rId9{nome}" Type="{rt}{nome.rstrip("9")}" Target="{nome}.xml"/>'
    if commenti:
        for nome, anno in (("commentsExtended", "2011"), ("commentsIds", "2016/09"), ("commentsExtensible", "2018/08")):
            pezzi[f"word/{nome}.xml"] = (CAPO + f'<w15:x xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml"/>').encode()
            tipi += f'<Override PartName="/word/{nome}.xml" ContentType="{ct}{nome}+xml"/>'
            rels += f'<Relationship Id="rId8{nome}" Type="http://schemas.microsoft.com/office/{anno}/relationships/{nome}" Target="{nome}.xml"/>'
        pezzi["word/_rels/comments.xml.rels"] = (CAPO + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>').encode()
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as w:
        for v in z.infolist():
            d = z.read(v)
            if v.filename == "word/document.xml":
                d = (CAPO.replace("UTF-8", come.upper()) + f"<w:document {NS}><w:body>{corpo}{coda}</w:body></w:document>").encode(come)
            elif v.filename == "[Content_Types].xml":
                d = d.replace(b"</Types>", ('<Default Extension="png" ContentType="image/png"/>' * (b'"png"' not in d) + tipi + "</Types>").encode())
            elif v.filename == "word/_rels/document.xml.rels":
                d = d.replace(b"</Relationships>", (rels + "</Relationships>").encode())
            elif v.filename == "word/settings.xml":
                d = re.sub(rb"(<w:settings\b[^<>]*>)", lambda m: m[1] + impostazioni.encode(), d)
            w.writestr(v.filename, d)
        for n, d in [*pezzi.items(), *in_piu]:
            w.writestr(n, d)
    return f.getvalue()


def pezzo(dati, nome="word/document.xml"):
    z = zipfile.ZipFile(io.BytesIO(dati))
    return z.read(nome).decode() if nome in z.namelist() else ""


def corpo(dati):
    return re.search(r"<w:body>(.*)</w:body>", pezzo(dati), re.S)[1].replace(SEZIONE, "")


def righe(dati):
    """I paragrafi come li legge un altro programma (python-docx), tabelle comprese: cosi' non e' il modulo a darsi ragione da solo."""
    fuori = []
    for b in docx.Document(io.BytesIO(dati)).iter_inner_content():
        fuori += [" | ".join(c.text for c in x.cells) for x in b.rows] if hasattr(b, "rows") else [b.text]
    return fuori


def fatto(corpo_, tieni, rifiuta, **k):
    return righe(R.applica(documento(corpo_), tieni, rifiuta, **k)[0])


def errore(fai):
    try:
        fai()
        return ""
    except R.Errore as exc:
        return str(exc)


# ------------------------------------------------------------------ le parole
C = p(r("La quota è di "), meno(P, "30"), piu(P, "35"), r(" euro"), piu(F, " a testa"), meno(F, " al mese"), r("."))
D = documento(C)
ver(fatto(C, [P, F], []) == ["La quota è di 35 euro a testa."], "tutte accettate", fatto(C, [P, F], []))
ver(fatto(C, [], [P, F]) == ["La quota è di 30 euro al mese."], "tutte rifiutate: torna com'era, anche le parole barrate", fatto(C, [], [P, F]))
ver(fatto(C, [P], [F]) == ["La quota è di 35 euro al mese."], "Paola sì, Renzo no")
ver(fatto(C, [F], [P]) == ["La quota è di 30 euro a testa."], "Renzo sì, Paola no")
n, detto = R.applica(D, [P], [F])
ver(detto == {"accettate": 1, "rifiutate": 1, "commenti": 0}, "quante: una parola cambiata è una correzione sola", detto)
ver("w:ins" not in pezzo(n) and "w:del" not in pezzo(n) and "w:author" not in pezzo(n) and "trackRevisions" not in pezzo(n, "word/settings.xml"), "non resta un segno, e Word smette di segnare")
ver('<w:t xml:space="preserve"> al mese</w:t>' in pezzo(n) and "delText" not in pezzo(n), "il barrato torna testo, con il suo spazio")
n, detto = R.applica(D, [P], [])
ver(detto["accettate"] == 1 and "w:author=\"Renzo Fonti\"" in pezzo(n) and "Paola" not in pezzo(n) and pezzo(n).count("delText") == 2 and "trackRevisions" in pezzo(n, "word/settings.xml"), "di chi non si dice niente resta in revisione", pezzo(n))
ver(righe(R.applica(n, [], [F])[0]) == ["La quota è di 35 euro al mese."], "e si decide dopo")
ver(R.autori(D) == {P: {"aggiunte": ["35"], "tolte": ["30"], "commenti": []}, F: {"aggiunte": ["a testa"], "tolte": ["al mese"], "commenti": []}}, "chi ha cambiato che cosa", R.autori(D))
ver(fatto(p(r("Totale "), f'<w:del {di(F)}><w:r><w:delInstrText> DATE </w:delInstrText></w:r></w:del>'), [], [F]) == ["Totale "] and "<w:instrText> DATE" in pezzo(R.applica(documento(p(f'<w:del {di(F)}><w:r><w:delInstrText> DATE </w:delInstrText></w:r></w:del>')), [], [F])[0]), "un campo barrato torna campo")
S = (f'<w:moveFromRangeStart w:id="1" w:author="{F}" w:name="move1"/>' + f"<w:moveFrom {di(F)}>{r('Chi viene porta il dolce. ')}</w:moveFrom>" + '<w:moveFromRangeEnd w:id="1"/>' + r("Alle 20 si cena. ")
     + f'<w:moveToRangeStart w:id="2" w:author="{F}" w:name="move1"/>' + f"<w:moveTo {di(F)}>{r('Chi viene porta il dolce. ')}</w:moveTo>" + '<w:moveToRangeEnd w:id="2"/>')
ver(fatto(p(S), [F], []) == ["Alle 20 si cena. Chi viene porta il dolce. "] and fatto(p(S), [], [F]) == ["Chi viene porta il dolce. Alle 20 si cena. "], "un testo spostato", fatto(p(S), [F], []))
ver("move" not in pezzo(R.applica(documento(p(S)), [F], [])[0]) and pezzo(R.applica(documento(p(S)), [P], [])[0]).count("RangeEnd") == 2, "i segni intorno se ne vanno con lui, o restano con lui")
# ------------------------------------------------------------------ una dentro l'altra
A = p(r("Si parte "), piu(P, r("sabato ") + meno(F, "mattina ")), r("dalla piazza."))
for tieni, rifiuta, atteso in (([P, F], [], "Si parte sabato dalla piazza."), ([P], [F], "Si parte sabato mattina dalla piazza."), ([F], [P], "Si parte dalla piazza."), ([], [P, F], "Si parte dalla piazza.")):
    ver(fatto(A, tieni, rifiuta) == [atteso], f"Renzo toglie una parola aggiunta da Paola: tieni {tieni}", fatto(A, tieni, rifiuta))
n = R.applica(documento(A), [], [F])[0]
ver(re.search(r'<w:ins [^<>]*Paola[^<>]*>.*sabato .*<w:t xml:space="preserve">mattina </w:t>.*</w:ins>', corpo(n)) and "delText" not in corpo(n), "Renzo rifiutato, Paola da decidere: la parola torna, dentro all'aggiunta di lei", corpo(n))
n = R.applica(documento(A), [P], [])[0]
ver("Paola" not in corpo(n) and '<w:delText xml:space="preserve">mattina ' in corpo(n), "Paola accettata, Renzo da decidere: il suo barrato resta barrato", corpo(n))
solo = R.applica(documento(p(r("a"), piu(P, meno(F, "b")), r("c"))), [F], [])[0]
ver(righe(solo) == ["ac"] and "w:ins" not in corpo(solo), "un'aggiunta rimasta vuota non lascia il guscio", corpo(solo))
# ------------------------------------------------------------------ paragrafi
T = p(r("Uno"), fine_=[("ins", F)], pr='<w:pStyle w:val="Heading1"/>') + p(piu(F, "Due")) + p(r("Tre"))
ver(fatto(T, [F], []) == ["Uno", "Due", "Tre"] and fatto(T, [], [F]) == ["Uno", "Tre"], "un paragrafo aggiunto andando a capo, come lo scrive Word", fatto(T, [], [F]))
T = p(r("Uno")) + p(piu(F, "Due"), fine_=[("ins", F)]) + p(r("Tre"))
ver(fatto(T, [F], []) == ["Uno", "Due", "Tre"] and fatto(T, [], [F]) == ["Uno", "Tre"], "un paragrafo aggiunto intero", fatto(T, [], [F]))
T = p(r("Uno")) + p(meno(P, "Due"), fine_=[("del", P)]) + p(r("Tre"))
ver(fatto(T, [P], []) == ["Uno", "Tre"] and fatto(T, [], [P]) == ["Uno", "Due", "Tre"], "un paragrafo cancellato intero", fatto(T, [P], []))
T = p(r("Ciao "), pr='<w:pStyle w:val="Heading1"/>', fine_=[("del", P)]) + p(r("a tutti"), pr='<w:jc w:val="right"/>')
n = R.applica(documento(T), [P], [])[0]
ver(righe(n) == ["Ciao a tutti"] and '<w:jc w:val="right"/>' in corpo(n) and "Heading1" not in corpo(n), "due paragrafi uniti: l'aspetto è di quello la cui fine resta", corpo(n))
ver(fatto(p(r("A"), fine_=[("del", P)]) + p(r("B"), fine_=[("del", P)]) + p(r("C")), [P], []) == ["ABC"], "tre di fila")
ver(fatto(p(r("A")) + p(r("B"), fine_=[("ins", P), ("del", F)]) + p(r("C")), [P], [F]) == ["A", "B", "C"] and fatto(p(r("A")) + p(r("B"), fine_=[("ins", P), ("del", F)]) + p(r("C")), [P, F], []) == ["A", "BC"], "una fine aggiunta da una e tolta dall'altro")
T = p(r("Elenco:")) + p(piu(F, "Ultimo"), fine_=[("ins", F)])
ver(fatto(T, [], [F]) == ["Elenco:"], "l'ultimo paragrafo del documento, aggiunto e rifiutato", fatto(T, [], [F]))
T = p(r("Prima"), fine_=[("del", P)]) + tabella(riga(p(r("x")), p(r("y")))) + p(r("Dopo"))
ver(fatto(T, [P], []) == ["Prima", "x | y", "Dopo"], "prima di una tabella un paragrafo con del testo resta un paragrafo", fatto(T, [P], []))
T = p(meno(P, "Via"), fine_=[("del", P)]) + tabella(riga(p(r("x")), p(r("y")))) + p(r("Dopo"))
ver(fatto(T, [P], []) == ["x | y", "Dopo"], "e uno vuoto sparisce", fatto(T, [P], []))
T = p('<w:bookmarkStart w:id="5" w:name="qui"/>', meno(P, "Via"), fine_=[("del", P)]) + p(r("Resta"), '<w:bookmarkEnd w:id="5"/>')
n = R.applica(documento(T), [P], [])[0]
ver(righe(n) == ["Resta"] and corpo(n).count("bookmark") == 2, "un segnalibro a cavallo non perde metà", corpo(n))
n = R.applica(documento(p(r("a"), piu(P, '<w:bookmarkStart w:id="5" w:name="qui"/>' + r("b")), r("c"), '<w:bookmarkEnd w:id="5"/>')), [], [P])[0]
ver(righe(n) == ["ac"] and "bookmarkStart" in corpo(n), "nemmeno se cominciava dentro alle parole tolte")
# ------------------------------------------------------------------ tabelle
T = tabella(riga(p(r("Pane")), p(r("2"))), riga(p(piu(F, "Vino")), p(piu(F, "6")), segno=f"<w:ins {di(F)}/>"), riga(p(meno(P, "Olio")), p(meno(P, "1")), segno=f"<w:del {di(P)}/>")) + p(r("Fine"))
ver(fatto(T, [P, F], []) == ["Pane | 2", "Vino | 6", "Fine"] and fatto(T, [], [P, F]) == ["Pane | 2", "Olio | 1", "Fine"] and fatto(T, [P], [F]) == ["Pane | 2", "Fine"], "righe di tabella aggiunte e tolte", fatto(T, [P], [F]))
ver(R.applica(documento(T), [P], [F])[1] == {"accettate": 1, "rifiutate": 1, "commenti": 0} and R.autori(documento(T))[F]["aggiunte"] == ["Vino | 6"], "una riga intera è una correzione sola", R.autori(documento(T)))
T = tabella(riga(p(r("solo")), p(r("questa")), segno=f"<w:ins {di(F)}/>")) + p(r("Fine"))
ver(righe(R.applica(documento(T), [], [F])[0]) == ["Fine"] and "w:tbl>" not in corpo(R.applica(documento(T), [], [F])[0]), "una tabella rimasta senza righe non c'è più")
casella = lambda segno, t: f'<w:tc><w:tcPr><w:tcW w:w="2000" w:type="dxa"/>{segno}</w:tcPr>{p(r(t))}</w:tc>'  # noqa: E731
T = tabella(riga(casella("", "a"), casella(f"<w:cellIns {di(F)}/>", "b"), casella(f"<w:cellDel {di(P)}/>", "c"))) + p()
ver(fatto(T, [P], [F])[0] == "a" and fatto(T, [F], [P])[0] == "a | b | c" and "cellIns" not in corpo(R.applica(documento(T), [F], [P])[0]), "caselle aggiunte e tolte", fatto(T, [P], [F]))
T = tabella(riga(casella("", "a"), casella(f'<w:cellMerge {di(F)} w:vMerge="rest"/>', "b"))) + p()
ver('<w:tcW w:w="2000" w:type="dxa"/><w:vMerge w:val="restart"/></w:tcPr>' in corpo(R.applica(documento(T), [F], [])[0]) and "erge" not in corpo(R.applica(documento(T), [], [F])[0]), "caselle unite")
T = tabella(riga("<w:tc>" + p(meno(P, "via"), fine_=[("del", P)]) + "</w:tc>", p(r("y")))) + p()
ver(re.search(r"<w:tc><w:p(?:/>|>)", corpo(R.applica(documento(T), [P], [])[0])) and fatto(T, [P], [])[0] == " | y", "una casella svuotata tiene il suo paragrafo, se no Word non apre il file", corpo(R.applica(documento(T), [P], [])[0]))
# ------------------------------------------------------------------ l'aspetto
G = p(f'<w:r><w:rPr><w:b/><w:rPrChange {di(P)}><w:rPr><w:i/></w:rPr></w:rPrChange></w:rPr><w:t>Nota</w:t></w:r>')
ver("<w:r><w:rPr><w:b/></w:rPr><w:t>Nota" in corpo(R.applica(documento(G), [P], [])[0]) and "<w:r><w:rPr><w:i/></w:rPr><w:t>Nota" in corpo(R.applica(documento(G), [], [P])[0]), "grassetto accettato, corsivo ritrovato", corpo(R.applica(documento(G), [], [P])[0]))
G2 = p(f'<w:r><w:rPr><w:b/><w:rPrChange {di(P)}><w:rPr/></w:rPrChange></w:rPr><w:t>Nota</w:t></w:r>')
ver(corpo(R.applica(documento(G2), [], [P])[0]) == "<w:p><w:r><w:t>Nota</w:t></w:r></w:p>", "non aveva nessun aspetto: torna senza", corpo(R.applica(documento(G2), [], [P])[0]))
ver(R.autori(documento(G)) == {P: {"aggiunte": [], "tolte": [], "commenti": []}} and R.applica(documento(G), [P], [])[1]["accettate"] == 1, "chi ha cambiato solo l'aspetto c'è lo stesso")
G = p(r("Titolo"), pr=f'<w:jc w:val="center"/><w:rPr><w:b/><w:ins {di(F)}/></w:rPr><w:pPrChange {di(P)}><w:pPr><w:jc w:val="left"/></w:pPr></w:pPrChange>'.replace("<w:b/><w:ins", "<w:ins").replace("/></w:rPr>", "/><w:b/></w:rPr>"))
n = corpo(R.applica(documento(G + p()), [], [P])[0])
ver('<w:pPr><w:jc w:val="left"/><w:rPr><w:ins ' in n and "pPrChange" not in n and "<w:b/>" in n, "il paragrafo torna com'era, e il segno di un altro sulla sua fine resta", n)
G = f'<w:sectPr><w:headerReference w:type="default" r:id="rId9header9"/><w:pgSz w:w="16838" w:h="11906" w:orient="landscape"/><w:sectPrChange {di(P)}><w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr></w:sectPrChange></w:sectPr>'
n = pezzo(R.applica(documento(p(r("x")), testata=p(r("Testa")), coda=G), [], [P])[0])
ver('<w:sectPr><w:headerReference w:type="default" r:id="rId9header9"/><w:pgSz w:w="11906" w:h="16838"/></w:sectPr>' in n, "la pagina torna dritta e non perde l'intestazione", n[-400:])
G = tabella(riga(p(r("x")), p(r("y")))).replace('<w:tblW w:w="0" w:type="auto"/>', f'<w:tblW w:w="9000" w:type="dxa"/><w:tblPrChange {di(P)}><w:tblPr><w:tblW w:w="0" w:type="auto"/></w:tblPr></w:tblPrChange>').replace("</w:tblGrid>", '<w:tblGridChange w:id="1"><w:tblGrid><w:gridCol w:w="1111"/><w:gridCol w:w="2222"/></w:tblGrid></w:tblGridChange></w:tblGrid>') + p()
no, si = corpo(R.applica(documento(G), [], [P])[0]), corpo(R.applica(documento(G), [P], [])[0])
ver('<w:tblPr><w:tblW w:w="0" w:type="auto"/></w:tblPr><w:tblGrid><w:gridCol w:w="1111"/><w:gridCol w:w="2222"/></w:tblGrid>' in no and '<w:tblPr><w:tblW w:w="9000" w:type="dxa"/></w:tblPr><w:tblGrid><w:gridCol w:w="4000"/><w:gridCol w:w="4000"/></w:tblGrid>' in si, "la larghezza di una tabella e delle sue colonne", no)
# ------------------------------------------------------------------ commenti
LATO = (f'<w:comment w:id="0" w:author="{I}" w:initials="I">{p(r("Siamo sicuri del prezzo?"))}</w:comment><w:comment w:id="1" w:author="{F}">{p(r("Sì: l’ho chiesto &amp; confermato"))}</w:comment>')
K = p(r("Costa "), '<w:commentRangeStart w:id="0"/>', meno(P, "10"), piu(P, "12"), r(" euro"), '<w:commentRangeEnd w:id="0"/>', '<w:r><w:rPr><w:rStyle w:val="Rimandocommento"/></w:rPr><w:commentReference w:id="0"/></w:r>', r(" a testa."),
      '<w:commentRangeStart w:id="1"/><w:commentRangeEnd w:id="1"/><w:r><w:commentReference w:id="1"/></w:r>')
DK = documento(K, commenti=LATO)
ver(R.commenti(DK) == [{"chi": I, "testo": "Siamo sicuri del prezzo?", "su": "12 euro"}, {"chi": F, "testo": "Sì: l’ho chiesto & confermato", "su": ""}], "i commenti, chi li ha fatti e su che cosa", R.commenti(DK))
ver(R.autori(DK)[I]["commenti"] == ["Siamo sicuri del prezzo?"] and list(R.autori(DK)) == [P, I, F] and R.da_decidere(DK) == [P], "chi ha scritto solo un commento non ha correzioni da decidere", R.autori(DK))
n, detto = R.applica(DK, [P], [])
nomi = zipfile.ZipFile(io.BytesIO(n)).namelist()
ver(righe(n) == ["Costa 12 euro a testa."] and detto["commenti"] == 2 and "comment" not in pezzo(n) and "Rimandocommento" not in pezzo(n), "i commenti via dal testo, col loro rimando", corpo(n))
ver(not [x for x in nomi if "comment" in x] and "comments" not in pezzo(n, "[Content_Types].xml") and "omments" not in pezzo(n, "word/_rels/document.xml.rels"), "e via i loro pezzi, e chi li nominava", nomi)
n, detto = R.applica(DK, [P], [], togli_commenti=False)
ver(detto["commenti"] == 0 and len(R.commenti(n)) == 2 and pezzo(n).count("commentRange") == 4, "se restano, restano interi")
n = R.applica(documento(p(r("a"), piu(F, '<w:commentRangeStart w:id="0"/>' + r("b") + '<w:commentRangeEnd w:id="0"/><w:r><w:commentReference w:id="0"/></w:r>'), '<w:commentRangeStart w:id="1"/>', r("c"), '<w:commentRangeEnd w:id="1"/><w:r><w:commentReference w:id="1"/></w:r>'), commenti=LATO), [], [F], togli_commenti=False)[0]
ver([x["chi"] for x in R.commenti(n)] == [F] and righe(n) == ["ac"], "se ne vanno solo le parole commentate: il loro commento se ne va con loro", R.commenti(n))
# ------------------------------------------------------------------ intestazioni, note, caselle di testo
NOTE = f'<w:footnote w:type="separator" w:id="-1">{p("<w:r><w:separator/></w:r>")}</w:footnote><w:footnote w:id="2">{p(r("Vecchia "), piu(P, "nota"))}</w:footnote><w:footnote w:id="3">{p(r("Nota di Renzo"))}</w:footnote>'
DN = documento(p(r("Testo"), '<w:r><w:footnoteReference w:id="2"/></w:r>', piu(F, '<w:r><w:footnoteReference w:id="3"/></w:r>')), testata=p(r("Circolo "), meno(F, "Aurora"), piu(F, "Tramonto")), note=NOTE, coda=SEZIONE.replace("<w:pgSz", '<w:headerReference w:type="default" r:id="rId9header9"/><w:pgSz'))
n, detto = R.applica(DN, [P], [F])
ver(R._testo(pezzo(n, "word/header9.xml")).strip() == "Circolo Aurora" and "Vecchia nota" in R._testo(pezzo(n, "word/footnotes.xml")) and detto == {"accettate": 1, "rifiutate": 2, "commenti": 0}, "intestazione e note a piè di pagina", (detto, pezzo(n, "word/header9.xml")))
ver("Nota di Renzo" not in pezzo(n, "word/footnotes.xml") and "separator" in pezzo(n, "word/footnotes.xml") and "Nota di Renzo" in pezzo(R.applica(DN, [P, F], [])[0], "word/footnotes.xml"), "via il numerino, via la nota")
ver([(x["n"], x["chi"]) for x in R.elenco(DN)] == [(1, F), (2, F), (3, P)], "i numeri vanno avanti da un pezzo all'altro", R.elenco(DN))
riquadro = lambda t: f"<w:txbxContent>{p(r('Orario '), t)}</w:txbxContent>"  # noqa: E731
X = p(r("Avviso"), f'<w:r><mc:AlternateContent><mc:Choice Requires="wps">{riquadro(meno(F, "9") + piu(F, "10"))}</mc:Choice><mc:Fallback><w:pict>{riquadro(meno(F, "9") + piu(F, "10"))}</w:pict></mc:Fallback></mc:AlternateContent></w:r>', piu(P, " importante"))
n, detto = R.applica(documento(X), [P], [F])
ver(pezzo(n).count(">9</w:t>") == 2 and ">10<" not in pezzo(n) and detto == {"accettate": 1, "rifiutate": 1, "commenti": 0}, "una casella di testo è scritta due volte: si cambiano tutt'e due, e si conta una volta", detto)
ver(pezzo(R.applica(documento(X), [P], [F], salvo={1})[0]).count(">10</w:t>") == 2 and R.elenco(documento(X))[0]["dove"] == "Orario …", "anche per un'eccezione", R.elenco(documento(X)))
n = R.applica(documento(p('<w:hyperlink r:id="rId1">' + piu(F, "il sito") + "</w:hyperlink>", r("ciao"))), [], [F])[0]
ver(corpo(n) == p(r("ciao")), "un collegamento rimasto senza parole", corpo(n))
Q = p(r("Data: "), f'<w:customXmlInsRangeStart w:id="7" w:author="{F}"/><w:sdt><w:sdtPr><w:tag w:val="data"/></w:sdtPr><w:sdtContent><w:customXmlInsRangeEnd w:id="7"/>{r("5 giugno")}<w:customXmlInsRangeStart w:id="8" w:author="{F}"/></w:sdtContent></w:sdt><w:customXmlInsRangeEnd w:id="8"/>')
no, si = corpo(R.applica(documento(Q), [], [F])[0]), corpo(R.applica(documento(Q), [F], [])[0])
ver(no == p(r("Data: "), r("5 giugno")) and "<w:sdt>" in si and "customXml" not in si and R._testo(si).split() == ["Data:", "5", "giugno"], "un riquadro messo intorno a un testo: rifiutato se ne va lui, e il testo resta", (no, si))
# ------------------------------------------------------------------ quello che non c'entra resta uguale
prima, dopo = zipfile.ZipFile(io.BytesIO(DK)), zipfile.ZipFile(io.BytesIO(R.applica(DK, [P], [])[0]))
toccati = {"word/document.xml", "word/settings.xml", "[Content_Types].xml", "word/_rels/document.xml.rels"}
ver(all(prima.read(x) == dopo.read(x) for x in dopo.namelist() if x not in toccati) and dopo.read("word/media/foto.png") == IMMAGINE and dopo.testzip() is None, "immagini, stili e caratteri byte per byte")
ver([x for x in prima.namelist() if x in dopo.namelist()] == dopo.namelist() and pezzo(R.applica(D, [P], [F])[0]).startswith(CAPO + f"<w:document {NS}>"), "stesso ordine, stessi nomi corti dei pezzi")
pulito = documento(p(r("Niente")), impostazioni="")
ver(R.applica(pulito, [P], [F]) == (pulito, {"accettate": 0, "rifiutate": 0, "commenti": 0}) and R.autori(pulito) == {} and R.elenco(pulito) == [] and R.commenti(pulito) == [], "niente da fare: gli stessi byte")
ver(righe(R.applica(documento(C, come="utf-16"), [P], [F])[0]) == ["La quota è di 35 euro al mese."], "un documento scritto in UTF-16")
ver(fatto(C.replace(F, "D&apos;Angelo &amp; Figli"), ["D'Angelo & Figli"], [P]) == ["La quota è di 30 euro a testa."] and "D'Angelo & Figli" in R.autori(documento(C.replace(F, "D&apos;Angelo &amp; Figli"))), "un nome con l'apostrofo e la «&»")
ver(fatto("<!-- Paola <w:ins> -->" + C, [P], [F]) == ["La quota è di 35 euro al mese."], "una nota dell'XML in mezzo")
# ------------------------------------------------------------------ file rotti, chiusi, ostili
ver(all(R.autori(x) == {} and R.elenco(x) == [] and R.commenti(x) == [] and R.da_decidere(x) == [] and errore(lambda x=x: R.applica(x, [P], [])) for x in (b"", b"PK\x03\x04rotto", D[:-400], D[:900], b"ciao" * 99, None, "testo", BASE[:5000])), "file rotti: {} e un perché, mai un guasto")
ver(R.autori(documento(C.replace("</w:ins>", "", 1))) == {} and errore(lambda: R.applica(documento(C.replace("</w:ins>", "", 1)), [P], [])), "XML rotto")
i = D.rfind(b"PK\x01\x02")
strano = D[:i + 6] + b"\xff" + D[i + 7:]
ver(R.autori(strano) == {} and "rovinato" in errore(lambda: R.applica(strano, [P], [F])), "un byte guasto nell'indice dello zip")
bomba = io.BytesIO()
with zipfile.ZipFile(bomba, "w", zipfile.ZIP_DEFLATED) as w:
    for v in zipfile.ZipFile(io.BytesIO(D)).infolist():
        d = zipfile.ZipFile(io.BytesIO(D)).read(v)
        w.writestr(v.filename, d.replace(CAPO.encode(), CAPO.encode() + b'<!DOCTYPE x [<!ENTITY a "aaaa"><!ENTITY f SYSTEM "file:///c:/windows/win.ini">]>').replace(b"La quota", b"&f;&a;") if v.filename == "word/document.xml" else d)
ver(R.autori(bomba.getvalue()) == {} and errore(lambda: R.applica(bomba.getvalue(), [P], [])), "definizioni ed entità: non si apre nemmeno")
gonfio = documento(C, in_piu=[("word/media/a.bin", b"\0" * 1000)])
i = gonfio.rfind(b"word/media/a.bin") - 46
finto = gonfio[:i + 24] + (0xFFFFFF00).to_bytes(4, "little") + gonfio[i + 28:]
ver("grande" in errore(lambda: R.applica(finto, [P], [])) and R.autori(finto) == {}, "uno zip che dice di pesare quattro giga")
ver("grande" in errore(lambda: R.applica(documento("<w:p/>" * 3_000_100), [P], [])), "tre milioni di segni")
ver(errore(lambda: R.applica(documento("<w:sdt><w:sdtContent>" * 5000 + C + "</w:sdtContent></w:sdt>" * 5000), [P], [])), "cinquemila pezzi uno dentro l'altro")
ver("protetto" in errore(lambda: R.applica(documento(C, impostazioni='<w:documentProtection w:edit="trackedChanges" w:enforcement="1"/>'), [P], [])), "protetto: lo dice")
ver("firma" in errore(lambda: R.applica(documento(C, in_piu=[("_xmlsignatures/sig1.xml", b"<a/>")]), [P], [])), "firmato: lo dice")
ver("Paola Verdi" in errore(lambda: R.applica(D, [P], ["paola  verdi"])) and "99" in errore(lambda: R.applica(D, [P], [F], salvo={99})) and F in errore(lambda: R.applica(D, [P], [], salvo={2})), "da tutt'e due le parti, un numero che non c'è, un'eccezione senza la regola")
# ------------------------------------------------------------------ una per una: il giorno sì, l'ora no
W = p(r("La festa si fa sabato "), meno(F, "12"), piu(F, "5"), r(" giugno 2027 alle "), meno(F, "18"), piu(F, "20"), r(", "), meno(P, "al parco"), piu(P, "in piazza"), r(".")) + p(r("Portate le sedie."), fine_=[("ins", F)]) + p(piu(F, "Il parcheggio costa 3 euro."))
DW = documento(W + p(r("Ciao")), commenti=LATO)
e = R.elenco(DW)
ver([(x["n"], x["chi"], x["togli"], x["metti"], x["che"]) for x in e] == [(1, F, "12", "5", "parole"), (2, F, "18", "20", "parole"), (3, P, "al parco", "in piazza", "parole"), (4, F, "", "Il parcheggio costa 3 euro.", "paragrafo")], "l'elenco: «12» → «5» è una sola", e)
ver(e[0]["dove"] == "La festa si fa sabato … giugno 2027 alle 20, in piazza." and e[3]["dove"] == "Portate le sedie. …", "con le parole lì intorno", [x["dove"] for x in e])
VIA = "La festa si fa sabato 12 giugno 2027 alle 18, in piazza."
ver(righe(R.applica(DW, [P], [F])[0]) == [VIA, "Portate le sedie.", "Ciao"], "senza eccezioni")
n, detto = R.applica(DW, [P], [F], salvo={1})
ver(righe(n) == [VIA.replace("12", "5"), "Portate le sedie.", "Ciao"] and detto == {"accettate": 2, "rifiutate": 2, "commenti": 2}, "il giorno di Renzo si tiene, l'ora lì accanto no", (righe(n), detto))
ver(righe(R.applica(DW, [P], [F], salvo={4})[0]) == [VIA, "Portate le sedie.", "Il parcheggio costa 3 euro.", "Ciao"], "si tiene il paragrafo aggiunto, e va a capo al posto giusto", righe(R.applica(DW, [P], [F], salvo={4})[0]))
ver(righe(R.applica(DW, [P], [F], salvo={3})[0])[0] == VIA.replace("in piazza", "al parco"), "una di chi si tiene, al contrario, si rifiuta")
E = p(r("Uno"), fine_=[("ins", F)]) + p(piu(F, "Due"), fine_=[("ins", F)]) + p(piu(F, "Tre"), fine_=[("ins", F)]) + p(piu(F, "Quattro")) + p(r("Fine"))
ver([x["metti"] for x in R.elenco(documento(E))] == ["Due", "Tre", "Quattro"] and fatto(E, [], [F], salvo={2}) == ["Uno", "Tre", "Fine"], "tre paragrafi aggiunti di fila: se ne tiene uno", (R.elenco(documento(E)), fatto(E, [], [F], salvo={2})))
E = p(r("Uno")) + "".join(p(piu(F, t), fine_=[("ins", F)]) for t in ("Due", "Tre", "Quattro")) + p(r("Fine"))
ver([x["metti"] for x in R.elenco(documento(E))] == ["Due", "Tre", "Quattro"] and fatto(E, [], [F], salvo={2}) == ["Uno", "Tre", "Fine"], "anche se l'ha scritti un altro programma", fatto(E, [], [F], salvo={2}))
ver([(x["togli"], x["metti"]) for x in R.elenco(documento(p(S)))] == [("Chi viene porta il dolce.",) * 2] and fatto(p(S), [], [F], salvo={1}) == fatto(p(S), [F], []), "un testo spostato è una correzione sola: non se ne tiene metà", R.elenco(documento(p(S))))
G = p(r("La "), *[f'<w:r><w:rPr><w:b/><w:rPrChange {di(P)}><w:rPr/></w:rPrChange></w:rPr><w:t xml:space="preserve">{t}</w:t></w:r>' for t in ("quota ", "nuova")], r(" vale da marzo."))
ver(R.elenco(documento(G)) == [{"n": 1, "chi": P, "togli": "", "metti": "", "dove": "La quota nuova vale da marzo.", "che": "formato"}], "due parole in grassetto di fila: un cambio d'aspetto", R.elenco(documento(G)))
# ---- un giudice che non sa niente del modulo: il documento e' una fila di lettere e di «a capo», ognuna con le sue correzioni
caso = random.Random(2027)
storti = []
for giro in range(150):
    fila = []   # (testo, [(che, chi)]) ; "¶" = fine di paragrafo
    for _ in range(caso.randrange(4, 26)):
        segni = caso.choice([[], [], [("+", caso.choice([P, F]))], [("-", caso.choice([P, F]))], [("+", P), ("-", F)], [("+", F), ("-", P)]])
        fila.append(("¶" if caso.random() < .25 else caso.choice(["sole ", "mare ", "pane ", "vento ", "12 ", "via "]), segni))
    fila.append(("¶", []))
    xml, pezzi = "", ""
    for t, segni in fila:
        if t == "¶":
            xml, pezzi = xml + p(pezzi, fine_=[("ins" if c == "+" else "del", chi) for c, chi in segni]), ""
            continue
        x = barrato(t) if any(c == "-" for c, _ in segni) else r(t)
        for c, chi in segni[::-1]:
            x = piu(chi, x) if c == "+" else meno(chi, x)
        pezzi += x
    dati = documento(xml, impostazioni="")
    tieni = caso.choice([[P], [F], [P, F], []])
    rifiuta = [c for c in (P, F) if c not in tieni]
    resta = "".join(t for t, segni in fila if all((c == "+") == (chi in tieni) for c, chi in segni))
    numeri = {x["n"] for x in R.elenco(dati) if x["chi"] in rifiuta}
    a, b, c = (righe(x) for x in (R.applica(dati, tieni, rifiuta)[0], R.applica(R.applica(dati, tieni, [])[0], [], rifiuta)[0], R.applica(dati, [P, F], [], salvo=numeri)[0]))
    if not a == b == c == resta.split("¶")[:-1]:
        storti.append((xml, tieni, resta.split("¶")[:-1], a, b, c))
ver(not storti, "150 documenti a caso: insieme, uno alla volta o numero per numero viene lo stesso testo, ed è quello giusto", (len(storti), storti[:1]))
# ------------------------------------------------------------------ che cosa ha chiesto
DUE, TRE = [P, F], [P, F, I]


def vuole(chi, segni, ecc=(), dire=False):
    """«+-c»: la prima si tiene, il secondo no, i commenti via."""
    return None if segni is None else {"tieni": [c for c, s in zip(chi, segni) if s == "+"], "rifiuta": [c for c, s in zip(chi, segni) if s == "-"], "commenti": segni.endswith("c"), "eccezioni": list(ecc), "commenti_da_dire": dire}


for chi, segni, frasi in (
        (DUE, "+-c", ("tieni le correzioni di Paola e togli quelle di Renzo, e fammi la versione pulita per la stampa", "tieni le correzioni di paola togli quelle di renzo e fammi la versione pulita per la stampa", "fammi la versione pulita con solo le correzioni di Paola",
                      "togli solo le correzioni di Renzo e fammi la versione pulita", "le correzioni di Paola sì e quelle di Renzo no, e dammelo senza più segni di revisione")),
        (DUE, "++", ("accetta tutte le modifiche", "mi accetti tutte le modifiche per favore?", "le modifiche accettale tutte", "accetta le correzioni di Paola e di Renzo", "accetta le modifiche e mandalo a Renzo", "nel contratto di Paola accetta tutte le modifiche",
                     "fammi la versione pulita: accetta tutte le modifiche e tieni i commenti")),
        (DUE, "--", ("rifiuta tutte le modifiche", "togli tutte le correzioni", "le modifiche rifiutale tutte")), (DUE, "--c", ("rifiuta tutte le revisioni e leva i commenti",)),
        (DUE, "+-", ("accetta quelle di Paola e rifiuta quelle di Renzo", "solo quelle di Paola", "vanno bene solo le correzioni di Paola", "le correzioni di paola vanno bene quelle di renzo no", "le correzioni di paola si quelle di renzo no",
                     "non voglio le correzioni di Renzo, tieni quelle di Paola", "dove ha corretto Renzo lascia com'era, le modifiche di Paola tienile", "accetta tutte le modifiche tranne quelle di Renzo", "accetta le correzioni di Paola e rifiuta tutte le altre",
                     "Scarta le revisioni di Fonti e accetta quelle della dott.ssa Verdi", "Paola ha corretto il contratto: tieni le sue correzioni e togli quelle di Renzo", "correzioni: Paola sì, Renzo no", "le modifiche di Paola sono giuste, quelle di Renzo toglile",
                     "Le correzioni di Paola le tieni, quelle di Renzo le togli.", "nel file ci sono le correzioni di paola e di renzo tieni quelle di paola e togli quelle di renzo", "ignora le modifiche di Renzo e accetta quelle di Paola",
                     "tieni le correzioni di Paola e togli quelle di Renzo ma lascia il resto com'è", "tra le modifiche tieni quelle della signora Verdi e leva quelle del signor Fonti, poi stampamelo", "Puoi togliere le revisioni di Renzo lasciando quelle di Paola?",
                     "le modifiche di Renzo non vanno bene, quelle di Paola vanno bene", "via le correzioni di Renzo, restano quelle di Paola", "tieni quello che ha corretto Paola e togli quello che ha corretto Renzo", "togli tutte le modifiche tranne quelle di Paola",
                     "dammi il contratto con le modifiche di Paola accettate e quelle di Renzo rifiutate")),
        (TRE, "+--", ("tieni solo le correzioni di Paola", "accetta le correzioni di Paola e rifiuta quelle degli altri")), (TRE, "+-+", ("le correzioni di Paola e Ines sì, quelle di Renzo no", "accetta tutte le modifiche tranne quelle di Renzo")),
        ([F], "-", ("togli le correzioni di Renzo",)), ([], "c", ("leva i commenti dal documento",)),
        (["Renzo D'Angelo", "Niccolò Bè"], "+-", ("accetta le modifiche di Renzo D’Angelo e rifiuta quelle di Niccolo",)),
        (DUE, None, ("tieni le correzioni di Paola", "togli solo le correzioni di Renzo", "correggi le date di Paola nel foglio", "fammi la versione pulita", "togli i commenti", "quali sono le modifiche di Paola?", "come faccio ad accettare tutte le modifiche?",
                     "le correzioni di Paola vanno bene?", "accetta le modifiche di Paola al capitolo 2 e rifiuta quelle di Renzo", "tieni le correzioni giuste e togli quelle sbagliate", "tieni le correzioni di Paola e togli quelle di Marco",
                     "tieni le ricette di Paola e togli quelle di Renzo", "fai queste modifiche: togli Renzo dall'elenco e tieni Paola", "annulla le modifiche", "togli le modifiche che hai fatto", "togli tutte le revisioni e fammi la versione pulita",
                     "togli le modifiche di Renzo e dimmi quante sono quelle di Paola", "accetta le aggiunte e rifiuta le cancellazioni", "togli i commenti di Renzo e accetta tutte le modifiche", "tieni le mie correzioni e togli quelle di Renzo",
                     "tieni le correzioni di Paola e lascia in sospeso quelle di Renzo", "accetta le modifiche importanti", "accetta tutte le modifiche che non cambiano il prezzo", "accetta tutte le modifiche di Paola e Renzo solo se non cambiano il prezzo", "accetta tutte le modifiche di Paola e solo il titolo di Renzo",
                     "accetta le modifiche di Paola. Per quelle di Renzo decido io dopo", "accetta le modifiche di Paola e di Renzo non tenere niente", "accetta più o meno tutte le modifiche", "che correzioni ha fatto Renzo? e Paola?", "accetta e rifiuta tutte le modifiche", "tieni le correzioni di Paola sul prezzo e togli quelle di Renzo", "dividi il conto: Paola sì, Renzo no", "")),
        (TRE, None, ("tieni le correzioni di Paola e togli quelle di Renzo", "tieni le correzioni di Paola, quelle di Ines e quelle di Renzo no")), ([P, "Paola Neri"], None, ("accetta le modifiche di Paola e rifiuta le altre",))):
    sbagliate = [(f, a) for f in frasi if (a := R.capisci(f, chi)) != vuole(chi, segni)]
    ver(not sbagliate, f"{len(frasi)} richieste: {segni or 'nel dubbio non si decide'} ({', '.join(chi) or 'solo commenti'})", sbagliate)
# ---- le eccezioni, con le parole dell'utente
VERA = ("Quelle di Paola tienile tutte. Quelle di Renzo no, rimetti com'era scritto prima, tranne il giorno della festa, che lì ha ragione lui. Fammi un Word nuovo, pulito, senza più correzioni né commenti. "
        "I commenti però scrivimeli qui, con chi li ha fatti")
ver(R.capisci(VERA, DUE) == vuole(DUE, "+-c", ["il giorno della festa, che lì ha ragione lui"], True), "il caso vero", R.capisci(VERA, DUE))
ver(R.capisci(VERA, TRE) is None, "ma se nel file c'è anche Ines, di lei non ha detto niente")
for frase, atteso in (("tieni le correzioni di paola e togli quelle di renzo tranne il giorno della festa e fammi la versione pulita", vuole(DUE, "+-c", ["il giorno della festa"])), ("Accetta tutte le modifiche, a parte la frase sul parcheggio.", vuole(DUE, "++", ["la frase sul parcheggio"])),
                      ("Le correzioni di Paola tienile. Quelle di Renzo toglile, ma il giorno della festa è giusto.", vuole(DUE, "+-", ["il giorno della festa è giusto"])), ("Le correzioni di Paola tienile, quelle di Renzo toglile, il giorno della festa lascialo", vuole(DUE, "+-", ["il giorno della festa lascialo"])),
                      ("accetta tutte le modifiche tranne quelle di Renzo sul prezzo", vuole(DUE, "++", ["quelle di Renzo sul prezzo"])), ("accetta tutte le modifiche e dimmi che cosa dicono i commenti", vuole(DUE, "++", dire=True)),
                      ("accetta tutte le modifiche, togli i commenti ma scrivimeli qui", vuole(DUE, "++c", dire=True)), ("togli tutti i commenti tranne quello di Ines", None),
                      ("tieni le correzioni di Paola e togli quelle di Renzo e poi l'orario e la data lasciali", vuole(DUE, "+-", ["l'orario e la data lasciali"])), ("accetta le modifiche di Paola, rifiuta quelle di Renzo ma tieni l'orario", vuole(DUE, "+-", ["tieni l'orario"])),
                      ("tieni le correzioni di Paola tranne l'orario, e togli quelle di Renzo tranne il giorno", vuole(DUE, "+-", ["l'orario", "il giorno"])), ("tieni le correzioni di Paola e togli quelle di Renzo, ma sull'orario ha ragione lui", vuole(DUE, "+-", ["sull'orario ha ragione lui"])),
                      ("accetta tutte le modifiche e lascialo sul desktop", vuole(DUE, "++")), ("accetta le modifiche di Paola, di Renzo tieni solo l'orario", None)):
    ver(R.capisci(frase, DUE) == atteso, f"«{frase[:70]}»", R.capisci(frase, DUE))
# ---- il revisore, 2/1/2027: «lascia», «le altre le guardo io» e «fammene due» sono cose ancora da decidere; il «sì» e il «no» rispondono al verbo di prima
MARIO = ["Mario Bruni"]
for chi, segni, frasi in (
        (DUE, None, ("Accetta le modifiche di Paola e lascia quelle di Renzo", "Accetta le modifiche di Paola, le altre le guardo io", "Accetta le modifiche di Paola, quelle di Renzo tienile da parte", "Accetta le modifiche di Paola e conserva quelle di Renzo per dopo", "Accetta le modifiche di Paola e mantieni quelle di Renzo come revisioni",
                     "Accetta tutte le modifiche, ma dove Paola e Renzo litigano tieni quelle di Paola", "Accetta tutte le modifiche tranne dove Paola e Renzo non sono d'accordo", "Accetta le modifiche di Paola, lascia le altre", "Quando Paola conferma, accetta tutte le modifiche", "Accetta le modifiche di Paola, le altre me le mandi", "Ho visto le correzioni di Paola, quelle di Renzo toglile")),
        (DUE, None, ("Fammi due versioni: una con le correzioni di Paola e una con quelle di Renzo", "Fammi due copie pulite, una con le correzioni di Paola e l'altra con quelle di Renzo", "Prima fammi vedere il testo con le correzioni di Paola, poi con quelle di Renzo", "Fammi un file con le correzioni di Paola e poi uno con quelle di Renzo",
                     "Fammi due file: uno con le correzioni di Paola e uno con quelle di Renzo")),
        (DUE, "+-", ("Le correzioni di Paola non vanno tolte, quelle di Renzo sì", "Non vorrei perdere le correzioni di Paola, quelle di Renzo via", "Le correzioni di Renzo vanno tolte, quelle di Paola no", "Togli le modifiche di Renzo e non quelle di Paola", "Le correzioni di Paola non sono sbagliate, quelle di Renzo sì",
                     "Senza perdere le correzioni di Paola, togli quelle di Renzo", "Accetta le modifiche di Paola e non quelle di Renzo", "Togli le correzioni di Renzo, quelle di Paola sì", "Togli le correzioni di Renzo e lascia quelle di Paola", "Le correzioni di Renzo non servono, quelle di Paola sì")),
        (DUE, "-+", ("Le correzioni di Paola non sono giuste, quelle di Renzo sì", "Le correzioni di Paola non vanno accettate, quelle di Renzo sì")), (DUE, "--", ("Le correzioni di Paola no, quelle di Renzo no",)),
        (DUE, "++", ("Tieni le correzioni di Paola e anche quelle di Renzo", "Accetta prima le modifiche di Paola e poi quelle di Renzo")),
        ([F], None, ("Applica queste modifiche: la festa è sabato 19 giugno", "Inserisci queste modifiche: la festa è sabato 19 giugno", "Metti queste modifiche: la festa è sabato 19", "Applica le modifiche: la festa è sabato 19 giugno", "Applica le seguenti modifiche: la festa è sabato 19")),
        ([F], "+", ("Applica le modifiche di Renzo", "Accetta queste modifiche")),
        # una lettera, una domanda, un elenco, un'altra cosa da fare: qui non si ordina niente
        (DUE, None, ("Scrivimi qui in chat una mail per Renzo: accettiamo le sue modifiche e rifiutiamo quelle di Paola", "Paola dice di accettare tutte le modifiche, Renzo di rifiutarle: tu che dici?", "Riassumimelo con le correzioni di Paola e quelle di Renzo", "Rispondi a Paola che accetto tutte le modifiche", "Confronta l'originale con le modifiche di Paola e quelle di Renzo",
                     "Di' a Renzo che accettiamo le sue modifiche e rifiutiamo quelle di Paola", "Ricordami di accettare tutte le modifiche", "Il capo ha detto di accettare tutte le modifiche", "Scrivi nel documento che accettiamo tutte le modifiche", "Mi stampi il contratto con le modifiche di Paola e quelle di Renzo?", "Fammi una tabella con tutte le correzioni",
                     "Mettimi le correzioni di Paola e quelle di Renzo in un foglio excel", "Le modifiche di Paola vanno bene, quelle di Renzo no: scrivi una mail a tutti e due", "Tieni le correzioni di Paola e togli quelle di Renzo: che ne dici?", "Traduci in inglese: accetta tutte le modifiche")),
        (MARIO, None, ("Fammi un Excel con tutte le correzioni di Mario", "Com'era il contratto senza le modifiche di Mario?", "Traducimi il contratto con le modifiche di Mario", "Stampami il contratto con le modifiche di Mario", "Apri il contratto con le modifiche di Mario", "Stampami contratto.docx con le modifiche di Mario", "Mandami il contratto con le modifiche di Mario",
                       "Fammi leggere il contratto con le modifiche di Mario")),
        # l'altro lavoro c'e', ma l'ordine e' chiaro lo stesso
        (DUE, "++", ("Accetta tutte le modifiche e scrivi a Renzo che le sue vanno bene", "Apri il contratto e accetta tutte le modifiche", "Accetta tutte le modifiche e poi traducilo in inglese", "Accetta tutte le modifiche e fammi un riassunto", "Le modifiche vanno tutte bene, stampamelo", "Nei Documenti c'è la lettera per il Comune. Accetta tutte le modifiche")),
        (DUE, "+-", ("Tieni le correzioni di Paola e togli quelle di Renzo, poi scrivi una mail a Renzo per dirglielo", "Ho ricevuto una mail da Renzo. Tieni le correzioni di Paola e togli quelle di Renzo", "Apri il contratto: accetta le modifiche di Paola e rifiuta quelle di Renzo", "Le correzioni di Paola sì, quelle di Renzo no. Poi stampamelo")),
        (DUE, "+-c", ("Mandami la versione pulita: tieni le correzioni di Paola e togli quelle di Renzo",))):
    sbagliate = [(f, a) for f in frasi if (a := R.capisci(f, chi)) != vuole(chi, segni)]
    ver(not sbagliate, f"{len(frasi)} richieste del revisore: {segni or 'nel dubbio non si decide'} ({frasi[0][:60]}…)", sbagliate)
# ---- il secondo revisore, 2/1/2027: chi e' nominato, e non si capisce che cosa farne, ferma tutto: mai «tieni» per difetto
for chi, segni, frasi in (
        (DUE, None, ("Di Paola tieni tutto, di Renzo niente correzioni", "Accetta le correzioni di Paola, quelle di Renzo mettimele in un elenco", "Accetta le modifiche di Paola, su quelle di Renzo metti un commento", "Accetta le modifiche di Paola, quelle di Renzo scrivimele qui", "Accetta le correzioni di Paola e quelle di Renzo spiegamele", "Tieni le correzioni di Paola, di Renzo solo i commenti",
                     "Accetta le correzioni di Paola, Renzo lo sento domani", "Accetta le correzioni di Paola, quelle di Renzo mettile in rosso", "Tieni le correzioni di Paola, con Renzo ci parlo io", "Accetta tutte le modifiche, di Renzo zero", "Togli le correzioni di Paola e quelle di Renzo copiale in un altro file", "Accetta tutto di Paola e nulla di Renzo", "Accetta tutte le modifiche, di Paola",
                     "Le correzioni di Paola toglile, anzi no tienile, e togli quelle di Renzo")),
        (TRE, None, ("Tieni le correzioni di Paola, togli quelle di Renzo, quelle di Ines mettimele in un elenco", "Tieni tutte le correzioni, di Ines niente")),
        (DUE, "++", ("Paola e Renzo hanno corretto il testo, accetta tutte le modifiche", "L'hanno riletto Paola e Renzo. Accetta tutte le modifiche e dallo a Renzo", "Accetta tutte le modifiche, di Paola e di Renzo", "Nel contratto di Paola accetta tutte le modifiche", "Accetta tutte le modifiche e mandalo a Renzo", "Accetta le modifiche di Paola e quelle di Renzo")),
        (DUE, "+-", ("Le correzioni di Paola tienile e quelle di Renzo toglile", "Tieni le correzioni di Paola, Renzo lascialo perdere", "Ho sentito Renzo ieri. Tieni le correzioni di Paola e togli quelle di Renzo"))):
    sbagliate = [(f, a) for f in frasi if (a := R.capisci(f, chi)) != vuole(chi, segni)]
    ver(not sbagliate, f"{len(frasi)} richieste con un nome: {segni or 'senza una decisione chiara si tace'} ({frasi[0][:60]}…)", sbagliate)
ver(R.solo_l_ordine("Accetta tutte le modifiche e scrivi a Renzo che le sue non vanno") == "Accetta tutte le modifiche e " and R.solo_l_ordine(VERA) == VERA and R.non_e_un_ordine("Scrivimi una mail per Renzo. Accettiamo tutte le modifiche.") and not R.non_e_un_ordine("Le correzioni di Paola sì, quelle di Renzo no"), "la lettera si toglie, e quello che resta e' l'ordine", R.solo_l_ordine("Accetta tutte le modifiche e scrivi a Renzo che le sue non vanno"))
ver(not R.resta_aperto(VERA + ", che ci penso io") and R.resta_aperto("Accetta quelle di Paola, alle altre ci penso io"), "«ai commenti ci penso io» non lascia niente in sospeso")
# ---- quello che legge l'AI
t = R.nota({"avviso festa.docx": DW, "foto.png": IMMAGINE, "vuoto.docx": pulito}, VERA)
ver(t.startswith("\n\nREVISIONI DI WORD in «avviso festa.docx», lette da un programma:\n1. Renzo Fonti: «12» → «5», in «La festa si fa sabato … giugno 2027") and t.count("REVISIONI DI WORD") == 1, "la nota per l'AI", t)
ver("- Ines: «Siamo sicuri del prezzo?»" in t and "Si tengono le correzioni di Paola Verdi (3)." in t and "quelle di Renzo Fonti (1, 2, 4)." in t and "solo i numeri" in t and "«il giorno della festa, che lì ha ragione lui»" in t and "scrivili tutti" in t, "i commenti, che cosa si terrà, e che le resta da dire solo i numeri", t)
ver("eccezioni" not in R.nota({"a.docx": DW}, "accetta tutte le modifiche") and R.nota({"a.docx": DW}, "traduci il documento in inglese") == "" and R.nota({"a.docx": b"PK rotto", "b.txt": b"ciao"}, VERA) == "" and R.nota({}, VERA) == "", "se non è questa richiesta, niente")
# ------------------------------------------------------------------ testi enormi
lungo = "parola " * 30_000
for nome, fai, tetto in (("200.000 lettere in una correzione", lambda: R.applica(documento(p(r(lungo), piu(P, lungo), meno(F, lungo))), [P], [F]), 3), ("ventimila correzioni", lambda: R.applica(documento("".join(p(r("a"), meno(F, "b"), piu(P, "c")) for _ in range(10_000))), [P], [F]), 12),
                         ("l'elenco di diecimila", lambda: R.elenco(documento("".join(p(r("a"), meno(F, "b"), piu(P, "c")) for _ in range(5_000)))), 8), ("una riga sola con cinquemila correzioni", lambda: R.elenco(documento(p(*[r("a ") + meno(F, "b ") for _ in range(5_000)]))), 8),
                         ("un nome lungo", lambda: R.autori(documento(p(piu("x" * 200_000, "b")))), 3), ("un segno mai chiuso", lambda: R.autori(documento("<" + "a" * 200_000)), 3)):
    t0 = time.time()
    fai() if "mai chiuso" not in nome else errore(fai)
    ver(time.time() - t0 < tetto, f"resta svelto: {nome}", time.time() - t0)
for nome, t in (("una parola", "tieni " * 40_000), ("nomi", "le correzioni di Paola e Renzo " * 7_000), ("spazi", " " * 200_000), ("virgole", "tranne," * 30_000), ("fino al limite", ("tieni le correzioni di Paola e " * 99)[:1990]), ("no", ("no, quelle di Renzo no e " * 99)[:1990]),
                ("ma", ("ma il giorno, " * 200)[:1990]), ("commenti", ("dimmi i commenti e i " * 200)[:1990]), ("tranne", ("tranne il giorno " * 200)[:1990]), ("lettere", "a" * 1990), ("e il", ("e il giorno e la data " * 99)[:1990]), ("lascialo", ("e il giorno lascialo, ma l'ora però " * 99)[:1990]), ("com'era", ("lascia " * 400)[:1990])):
    t0 = time.time()
    R.capisci(t, TRE)
    ver(time.time() - t0 < 1.5, f"una richiesta enorme: {nome}", time.time() - t0)
for nome, t in (("mail", "scrivi a Renzo una mail e " * 300), ("prima", "dimmi, " * 1500), ("accetta", "accetta le altre " * 400), ("dove", "dove Paola e " * 500), ("queste", "metti queste " * 500), ("foglio", "metti le cose in un " * 400), ("spazi", "tranne" + " " * 1900 + "e"), ("punti", "." * 6000), ("domande", "come? " * 1000)):
    t0 = time.time()
    R.solo_l_ordine(t), R.resta_aperto(t), R.capisci(t[:1990], TRE)
    ver(time.time() - t0 < 1.5, f"un altro lavoro, enorme: {nome}", time.time() - t0)
fine()
