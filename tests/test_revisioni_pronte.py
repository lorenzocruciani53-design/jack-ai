"""«Quelle di Paola tienile, quelle di Renzo no, tranne il giorno della festa: fammi un Word nuovo, pulito» (app/revisioni_pronte.py, 2/1/2027): la richiesta intera, con l'AI che riscrive tutto a mano."""
import asyncio
import io
import random
import re
import zipfile

from casa_finta import DOC, RIGA, fine, jack, pulita, ver

import docx

from app import revisioni_pronte as Q, revisioni_word as R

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



CORPO = (p(r("Dopo due anni di lavori, piazza della Fornace ha "), meno(P, "di nuovo"), piu(P, "finalmente"), r(" i suoi tigli e una fontana che funziona.")) + p(r("La festa si fa sabato "), meno(F, "12"), piu(F, "5"), r(" giugno 2027, "), meno(F, "dalle quattro del pomeriggio"), piu(F, "dalle sei di sera"), r(", con la banda."))
         + p(r("Il fabbro Verdolini ha rifatto la ringhiera e non ha voluto "), meno(P, "una lira"), piu(P, "un euro"), r(".")) + p(piu(F, "Io però quei soldi li avrei spesi per un parcheggio."), fine_=[("ins", F)]) + p(r("Un grazie alla signora che ha innaffiato le piante "), meno(F, "tutta l'estate"), piu(F, "ogni tanto"), r(".")))
GIUSTO = ["Dopo due anni di lavori, piazza della Fornace ha finalmente i suoi tigli e una fontana che funziona.", "La festa si fa sabato 5 giugno 2027, dalle quattro del pomeriggio, con la banda.", "Il fabbro Verdolini ha rifatto la ringhiera e non ha voluto un euro.", "Un grazie alla signora che ha innaffiato le piante tutta l'estate."]
LATO = "".join(f'<w:comment {di(chi)}><w:p><w:r><w:t>{t}</w:t></w:r></w:p></w:comment>' for chi, t in ((P, "Qui ci starebbe bene una foto dei tigli."), (F, "Sei sicura che si chiami Verdolini? Per me è Verdolino.")))
VERA = ("Ho scritto un articolo per il giornalino, è articolo piazza, un Word nei Documenti. L'hanno riletto Paola e Renzo e ci hanno lasciato le loro correzioni, quelle colorate di Word. Quelle di Paola tienile tutte. Quelle di Renzo no, rimetti com'era scritto prima, tranne il giorno della festa, che lì ha ragione lui. "
        "Fammi un Word nuovo, pulito, da mandare in stampa: senza più correzioni né commenti. I commenti però scrivimeli qui, con chi li ha fatti, che ci penso io.")
righe = lambda f: [x.text for x in docx.Document(str(f)).paragraphs if x.text.strip()]  # noqa: E731
DOMANDE, CHI = [], []


def prova(*mosse, chiesto=VERA, corpo=CORPO, risponde='{"numeri": [2]}', commenti=LATO, modo="auto", dice_chi=""):
    """(la risposta, quello che ha letto l'AI, i Word che ci sono adesso)"""
    pulita()
    DOC.mkdir(parents=True, exist_ok=True)
    (DOC / "articolo piazza.docx").write_bytes(documento(corpo, commenti=commenti))
    prima = (DOC / "articolo piazza.docx").read_bytes()
    DOMANDE.clear(), CHI.clear()

    def finta(messaggi, *_a, **_k):
        if "correzioni di un documento" in str(messaggi[0]["content"]):
            DOMANDE.append(messaggi[1]["content"])
            return risponde
        if "correzioni lasciate in un documento" in str(messaggi[0]["content"]):
            CHI.append(messaggi[1]["content"])
            return dice_chi
        return None
    RIGA[0] = finta
    r_, volte = jack(chiesto, [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti", "file": "articolo piazza.docx"})], *mosse, modo=modo)
    RIGA[0] = None
    ver((DOC / "articolo piazza.docx").read_bytes() == prima or "stesso file" in chiesto, "quello con le correzioni resta com'era")
    return r_, str(volte), {f.name: righe(f) for f in DOC.glob("*.docx") if f.name != "articolo piazza.docx"}


DICE = "Fatto: il Word pulito è pronto nei Documenti. I commenti: Paola Verdi dice che ci starebbe bene una foto dei tigli; Renzo Fonti chiede se sei sicura che si chiami Verdolini, per lui è Verdolino."
n_giorno = next(x["n"] for x in R.elenco(documento(CORPO)) if x["metti"] == "5")
ver(n_giorno == 2, "il giorno della festa è la seconda", [(x["n"], x["metti"]) for x in R.elenco(documento(CORPO))])
# l'AI non fa niente e dice «fatto»: lo scrive l'app
r_, s_, ci = prova(DICE, DICE, DICE, DICE)
ver(len(DOMANDE) == 1 and "tranne" not in DOMANDE[0].split("eccezione:")[0][-5:] and list(ci.values()) == [GIUSTO], "il Word pulito c'è, ed è giusto", (DOMANDE, ci))
ver("IL DOCUMENTO SENZA CORREZIONI E" in s_, "l'AI lo sa")
nuovo = next(f for f in DOC.glob("*.docx") if f.name != "articolo piazza.docx")
ver(R.elenco(nuovo.read_bytes()) == [] and R.commenti(nuovo.read_bytes()) == [], "senza correzioni né commenti")
ver("Verdolino" in r_["reply"] and "foto" in r_["reply"], "la risposta ha i commenti", r_["reply"])
# l'AI lo riscrive a mano, con la frase di Renzo dentro e il nome cambiato: si scrive quello del programma
A_MANO = "\n".join([*GIUSTO[:2], GIUSTO[2].replace("Verdolini", "Verdolino"), "Io però quei soldi li avrei spesi per un parcheggio.", GIUSTO[3]])
r_, s_, ci = prova([("pc_file_cambia", {"azione": "scrivi", "file": "Documenti/articolo piazza pulito.docx", "testo": A_MANO})], DICE, DICE, DICE)
ver(list(ci.values()) == [GIUSTO] and "articolo piazza pulito.docx" in ci, "riscritto a mano: si tiene quello giusto, col nome che ha dato l'AI", (ci, s_[-900:]))
# con crea_file: fermata una volta
r_, s_, ci = prova([("crea_file", {"formato": "word", "titolo": "La piazza", "sezioni": [{"titolo": "", "testo": A_MANO}]})], DICE, DICE, DICE)
ver("NON CREATO ANCORA: il documento pulito" in s_ and list(ci.values()) == [GIUSTO], "con crea_file: fermata, e poi c'è quello giusto", (ci, s_[-600:]))
# la risposta senza commenti
r_, s_, ci = prova("Fatto: il Word pulito è pronto nei Documenti.", "Fatto: il Word pulito è pronto nei Documenti.", DICE, DICE, DICE)
ver("mancano dei commenti" in s_ and "Verdolino" in r_["reply"], "i commenti che mancano si fanno dire", (r_["reply"], s_[-700:]))
# la domanda a parte non risponde bene: niente di pronto, ma l'elenco c'e'
for storta in ("", "non lo so", '{"numeri": [99]}'):
    r_, s_, ci = prova(DICE, DICE, DICE, risponde=storta)
    ver("IL DOCUMENTO SENZA CORREZIONI E" not in s_ and "REVISIONI DI WORD in" in s_ and not ci, f"risposta a parte «{storta}»: non si tira a indovinare", ci)
# accetta tutto: nessuna domanda a parte
r_, s_, ci = prova(DICE, DICE, DICE, chiesto="Nei Documenti c'è articolo piazza, un Word con le correzioni: accetta tutte le modifiche e togli i commenti, fammi la versione pulita")
ver(not DOMANDE and len(ci) == 1 and "parcheggio" in str(ci) and "5 giugno 2027, dalle sei di sera" in str(ci), "accetta tutte", ci)
# c'e' anche Ines, e di lei non ha detto niente
r_, s_, ci = prova("Delle correzioni di Ines che cosa faccio?", "Delle correzioni di Ines che cosa faccio?", "Delle correzioni di Ines che cosa faccio?", corpo=CORPO + p(r("Ciao "), piu(I, "a tutti")))
ver("Delle correzioni di Ines l'utente non ha detto niente" in s_ and not ci, "un terzo di cui non ha parlato: si chiede", ci)
# un Word senza correzioni, o un'altra richiesta: niente
r_, s_, ci = prova(DICE, DICE, DICE, corpo=p(r("Ciao a tutti")), commenti="")
ver("REVISIONI DI WORD" not in s_ and "IL DOCUMENTO SENZA CORREZIONI E" not in s_, "un Word senza correzioni: niente")
r_, s_, ci = prova("L'articolo parla della piazza.", "L'articolo parla della piazza.", chiesto="Nei Documenti c'è articolo piazza: di che cosa parla?")
ver("REVISIONI DI WORD" not in s_ and "IL DOCUMENTO SENZA CORREZIONI E" not in s_ and not ci, "«di che cosa parla?»: niente")
# a voce, senza punti: le regole non si fidano, e si chiede a parte chi si tiene
A_VOCE = "ho scritto un articolo che si chiama articolo piazza ed è un word nei documenti l'hanno riletto paola e renzo con le correzioni colorate di word quelle di paola le voglio tutte mentre renzo non ha capito niente quindi torna a com'era prima però il giorno della festa è giusto il suo fammi il word pulito"
BENE = '{"autori": {"1": "tieni", "2": "rifiuta"}, "eccezioni": ["il giorno della festa è giusto il suo"], "togli_commenti": true, "vuole_leggere_i_commenti": false}'
r_, s_, ci = prova(DICE, DICE, DICE, DICE, chiesto=A_VOCE, dice_chi=BENE)
ver(len(CHI) == 1 and "1. Paola Verdi\n2. Renzo Fonti" in CHI[0] and list(ci.values()) == [GIUSTO], "a voce, senza punti: lo stesso Word", (CHI, ci))
for storta in ("", "boh", BENE.replace('"rifiuta"', '"non detto"'), BENE.replace("il giorno della festa è giusto il suo", "tranne il prezzo del parcheggio"), BENE.replace('"2"', '"3"'), BENE.replace("[", "[7, "), "{}", "[]", '{"autori": [], "eccezioni": []}'):
    ver(Q._chi_detto(storta, A_VOCE, [P, F]) is None, f"la risposta a parte non torna: {storta[:50]}")
ver(Q._quello_che_decide("Ho scritto una lettera. Le correzioni di Paola tienile. Poi mandalo in stampa. Quelle di Renzo no!") == "Le correzioni di Paola tienile. Quelle di Renzo no!", "le frasi che raccontano non contano", Q._quello_che_decide("Ho scritto una lettera. Le correzioni di Paola tienile. Poi mandalo in stampa. Quelle di Renzo no!"))
# ---- il revisore, 2/1/2027: si scrive sopra all'originale solo se l'ha chiesto chiaro
for si, frasi in ((True, ("fallo sullo stesso file", "Fai tutto nello stesso file, non farne un altro", "Sovrascrivi l'originale", "senza farne un altro file", "correggilo direttamente lì", "scrivi direttamente su quello")),
                  (False, ("Voglio lo stesso documento pulito, in un altro file", "In questo documento ci sono le correzioni di Paola e di Renzo, fammi un Word nuovo pulito", "Su questo file hanno lavorato Paola e Renzo, fammi una copia pulita", "Mi serve lo stesso documento ma pulito", "non sovrascrivere il file", "senza sovrascrivere",
                           "non farlo sullo stesso file", "Fammi lo stesso documento senza correzioni", "i commenti scrivimeli direttamente qui", "salvalo nello stesso file? no, in uno nuovo", "Lo stesso file ma pulito", "non scrivere direttamente nel file", "Non sovrascrivere lo stesso file, fammene un altro", VERA))):
    male = [f for f in frasi if Q._li_sopra(f) is not si]
    ver(not male, f"{len(frasi)} richieste: {'li sopra' if si else 'in un file nuovo'}", male)
DOVE = "Nei Documenti c'è articolo piazza, un Word con le correzioni. "
for chiesto in ("Accetta tutte le modifiche e togli i commenti: voglio lo stesso documento pulito, in un altro file", "In questo documento hanno lavorato Paola e Renzo: accetta tutte le modifiche e togli i commenti"):
    r_, s_, ci = prova(DICE, DICE, DICE, chiesto=DOVE + chiesto)
    ver(len(ci) == 1 and "parcheggio" in str(ci), f"un file nuovo, e l'originale intatto: {chiesto[:50]}", ci)
# una lettera, un parere, un riassunto, le modifiche dettate: nessun Word, neanche se l'AI a parte direbbe di si'
for chiesto in ("Scrivimi qui in chat una mail per Renzo: accettiamo le sue modifiche e rifiutiamo quelle di Paola", "Paola dice di accettare tutte le modifiche, Renzo di rifiutarle: tu che dici?", "Riassumimelo con le correzioni di Paola e quelle di Renzo", "Applica queste modifiche: la festa è sabato 19 giugno"):
    r_, s_, ci = prova("Ecco.", "Ecco.", "Ecco.", chiesto=DOVE + chiesto, dice_chi=BENE.replace('["il giorno della festa è giusto il suo"]', "[]"))
    ver(not ci and "IL DOCUMENTO SENZA CORREZIONI E" not in s_, f"nessun Word non chiesto: {chiesto[:60]}", ci)
# «le altre le guardo io», due versioni: si chiede
for chiesto in ("Accetta le modifiche di Paola, le altre le guardo io", "Fammi due versioni: una con le correzioni di Paola e una con quelle di Renzo"):
    r_, s_, ci = prova("Quelle di Renzo le lascio da vedere?", "Quelle di Renzo le lascio da vedere?", "Quelle di Renzo le lascio da vedere?", chiesto=DOVE + chiesto, dice_chi=BENE.replace('["il giorno della festa è giusto il suo"]', "[]"))
    ver(not ci and "REVISIONI DI WORD in" in s_ and "Chiediglielo" in s_, f"resta una cosa da decidere, e si chiede: {chiesto[:60]}", (ci, s_[-700:]))
# il file intero arriva dal PC solo se si parla di correzioni
PRESI = []


async def prendi_(dove, *_a, **_k):
    PRESI.append(dove)
    return documento(CORPO, commenti=LATO), "articolo piazza.docx", dove


async def chiedi_(*_a, **_k):
    return ""
for chiesto, quanti in (("Riassumimi la relazione", 0), ("Di che cosa parla?", 0), ("Traducimi il contratto in inglese", 0), ("Scrivi una mail a Renzo: accettiamo tutte le modifiche", 0), ("Accetta tutte le modifiche e togli i commenti", 1), ("Chi ha lasciato dei commenti?", 1)):
    PRESI.clear()
    asyncio.run(Q.nota({"sul_pc": True}, chiesto, {"Documenti/articolo piazza.docx": "La festa si fa sabato 5 giugno"}, prendi_, chiedi_))
    ver(len(PRESI) == quanti, f"{'si prende' if quanti else 'non si prende'} il file intero: {chiesto}", PRESI)
# ---- il secondo revisore, 2/1/2027: «evita di sovrascriverlo» scriveva sopra all'originale. Si fa solo con un ordine diretto, da solo e dopo la richiesta
ORDINE = "Nei Documenti c'è articolo piazza, un Word con le correzioni. Tieni le correzioni di Paola e togli quelle di Renzo"
for si, frasi in ((True, ("salvalo sullo stesso file", "scrivi sopra a quello", "non farmene un altro", "modifica direttamente l'originale", "sovrascrivilo pure", "Mettilo al posto di quello di prima", "puoi sovrascriverlo", "rimettimelo nello stesso file dove stava", "sostituisci il vecchio file con quello nuovo", "Scrivilo lì sopra")),
                  (False, ("Evita di sovrascriverlo, mi raccomando", "Paola e Renzo hanno lavorato sullo stesso file", "se lo sovrascrivi perdo tutto", "guai se lo sovrascrivi", "attento a non sovrascrivere", "ho paura che sovrascrivi l'originale", "non vorrei sovrascrivere l'originale", "mai sovrascrivere l'originale", "Renzo ha sovrascritto il mio file ieri",
                           "nello stesso documento ci sono anche i commenti di Ines, toglili", "hanno corretto tutti e due sullo stesso documento", "Renzo dice: sovrascrivi l'originale", "Renzo è fatto così, modifica direttamente l'originale", "Sovrascrivi? Meglio di no", "Sovrascrivi il file. Anzi no", "c'è il rischio di sovrascriverlo", "Posso sovrascriverlo?",
                           "l'originale era sullo stesso file", "tieni l'originale", "usa l'originale come modello", "Salvalo sullo stesso file, se Paola è d'accordo", "Occhio a non salvare sopra all'originale"))):
    male = [x for f in frasi for x in (f, f"{ORDINE}. {f}", f"{ORDINE}, {f}", f"{f}. {ORDINE}") if Q._li_sopra(x) is not si]
    ver(not male, f"{len(frasi)} modi di dirlo: {'li sopra' if si else 'in un file nuovo'}", male)
for chiesto in (ORDINE + ", fammi la versione pulita. Evita di sovrascriverlo, mi raccomando.", "Paola e Renzo hanno lavorato sullo stesso file. " + ORDINE + "."):
    r_, s_, ci = prova(DICE, DICE, DICE, chiesto=chiesto.replace("sullo stesso file", "tutti e due sullo stesso documento"))   # con «stesso file» prova() non guarda l'originale
    ver(len(ci) == 1 and "parcheggio" not in str(ci), f"l'originale resta, e il pulito e' un altro file: {chiesto[-60:]}", ci)
# anche se l'AI chiede di scriverlo li' sopra
r_, s_, ci = prova([("pc_file_cambia", {"azione": "scrivi", "file": "Documenti/articolo piazza.docx", "testo": A_MANO, "sostituisci": True})], DICE, DICE, DICE, chiesto=ORDINE + ". Evita di sovrascriverlo.")
ver(len(ci) == 1, "l'AI prova a scrivere sopra: il file e' nuovo lo stesso", ci)
# nominato, ma senza dire che cosa farne: mai «tieni» per difetto, si chiede
for chiesto in ("Di Paola tieni tutto, di Renzo niente correzioni.", "Accetta le correzioni di Paola, quelle di Renzo mettimele in un elenco.", "Accetta tutte le modifiche. Quelle di Renzo mettimele in un elenco."):
    r_, s_, ci = prova("E quelle di Renzo?", "E quelle di Renzo?", "E quelle di Renzo?", chiesto=DOVE + chiesto)
    ver(not ci and "REVISIONI DI WORD in" in s_ and "Chiediglielo" in s_, f"si chiede di Renzo: {chiesto[:60]}", (ci, s_[-500:]))
# il blocco: una volta sola, e dice come passare
c_ = {"revisioni": {"adesso": GIUSTO, "fatto": "", "dove": "Documenti/articolo piazza.docx", "regole": {"tieni": [P], "rifiuta": [F], "commenti": True, "eccezioni": []}, "righe": [], "salvo": [], "lato": [], "via": 0, "resta": True, "in": "Documenti/articolo piazza (versione nuova).docx"}}
suo = {"formato": "word", "titolo": "La piazza", "sezioni": [{"titolo": "", "testo": "\n".join(GIUSTO)}]}
ver("ripeti la chiamata com'era" in Q.fermo(c_, suo) and Q.fermo(c_, suo) == "", "fermato una volta, la stessa chiamata ripetuta passa")
fine()
