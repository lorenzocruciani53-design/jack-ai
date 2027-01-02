"""Le mail salvate come file: lette in chiaro, e gli allegati tirati fuori (app/mail_salvata.py, app/allegati_delle_mail.py, file_pc.estrai, 1/1/2027). Senza AI e senza rete; le mail sono vere, nella casa finta."""
from __future__ import annotations

import io
import struct
import time
from email.message import EmailMessage
from email.policy import SMTP

import casa_finta
from casa_finta import *  # noqa: F401,F403

from app import allegati_delle_mail as x
from app import attachments, documenti, file_pc as F, mail_salvata as M

CHIEDE = ("Ho un negozio e la ragioniera mi ha scritto tre mail con degli allegati. Mio cugino me le ha salvate nei Download, nella cartella mail ragioniera, ma io ci clicco sopra e non si apre niente. Mi tiri fuori gli allegati e li metti tutti in una cartella Allegati sul desktop? "
          "E poi dimmi che cosa devo ancora pagare e entro che giorno.")


def pdf(t: str) -> bytes:
    return documenti.crea("pdf", "", [{"testo": t}])[1]


def mail(oggetto, testo, *allegati, html=True, logo=True, quando="Tue, 05 Jan 2027 10:12:00 +0100") -> EmailMessage:
    m = EmailMessage(policy=SMTP)
    m["From"], m["To"], m["Subject"], m["Date"] = "Studio Verdolini <studio@posta.test>", "Ines Tarli <ines@posta.test>", oggetto, quando
    m.set_content(testo)
    if html:
        m.add_alternative("<html><head><style>p{color:red}</style></head><body><p>" + testo.replace("\n", "<br>") + '</p><img src="cid:logo@posta.test"></body></html>', subtype="html")
        if logo:
            m.get_payload()[1].add_related(b"\x89PNG logo", "image", "png", cid="<logo@posta.test>")
    for n, d in allegati:
        m.add_attachment(d, maintype="application", subtype="pdf" if n.endswith(".pdf") else "octet-stream", filename=n)
    return m


P1, P2, RIC = pdf("MODELLO F24\n\nIVA di dicembre\nTotale da pagare: euro 312,40 entro il 18 gennaio 2027"), pdf("MODELLO F24\n\nContributi\nTotale da pagare: euro 1.043,18 entro il 16 febbraio 2027"), pdf("RICEVUTA\n\nIMU pagata il 15 dicembre 2026")
TRE = {"01 iva.eml": mail("IVA di dicembre", "Le mando il modello.\nA presto", ("F24.pdf", P1)), "02 contributi.eml": mail("Contributi e ricevuta: le due cose", "In allegato il modello.", ("F24.pdf", P2), ("ricevuta IMU.pdf", RIC)),
       "03 novità.eml": mail("Novità del 2027", "La parcella è di 250 euro entro il 31 gennaio.", ("Novità 2027.txt", "Gli scontrini si tengono dieci anni.".encode()))}


def prepara(mail_=TRE) -> None:
    pulita()
    (DOWN / "mail ragioniera").mkdir(parents=True, exist_ok=True)
    for n, m in mail_.items():
        (DOWN / "mail ragioniera" / n).write_bytes(m if isinstance(m, bytes) else m.as_bytes())


# ---- 1. lette in chiaro
t, _n = attachments.parole_del_file(TRE["02 contributi.eml"].as_bytes(), "02 contributi.eml")
ver("Oggetto: Contributi e ricevuta" in t and "Da: Studio Verdolini <studio@posta.test>" in t and "Data: 05/01/2027, 10:12" in t, "chi, quando, oggetto", t[:300])
ver("euro 1.043,18 entro il 16 febbraio 2027" in t and "IMU pagata il 15 dicembre 2026" in t, "le parole degli allegati", t)
ver("ALLEGATI (2): «F24.pdf», «ricevuta IMU.pdf»" in t and "logo" not in t and "boundary" not in t and "JVBER" not in t, "niente codice, e il disegnino della firma non conta", t[:600])
t, _n = attachments.parole_del_file(TRE["03 novità.eml"].as_bytes(), "03 novità.eml")
ver("Oggetto: Novità del 2027" in t and "La parcella è di 250 euro" in t and "«Novità 2027.txt»" in t and "dieci anni" in t, "gli accenti", t)
solo_html = EmailMessage(policy=SMTP)
solo_html["From"], solo_html["Subject"] = "a@b.test", "Solo pagina"
solo_html.set_content("<html><head><title>no</title><style>.a{x:1}</style></head><body><header>Testata</header><p>Ciao&nbsp;Ines,</p><table><tr><td>Totale</td><td>20 &euro;</td></tr></table>A presto</body></html>", subtype="html")
m = M.apri(solo_html.as_bytes())
ver(m["testo"].split("\n")[:2] == ["Testata", "Ciao Ines,"] and "Totale" in m["testo"] and "20 €" in m["testo"] and "x:1" not in m["testo"] and "no" not in m["testo"].split(), "solo in HTML: le parole, con gli a capo", m["testo"])
ver(M.apri(f"{len(TRE['01 iva.eml'].as_bytes())}\n".encode() + TRE["01 iva.eml"].as_bytes() + b"<?xml version='1.0'?><plist/>", "a.emlx")["allegati"][-1]["dati"] == P1, "quelle di Mail del Mac")
pec = EmailMessage(policy=SMTP)
pec["From"], pec["Subject"] = '"Per conto di: studio@pec.test" <posta-certificata@pec.test>', "POSTA CERTIFICATA: IVA di dicembre"
pec.set_content("Messaggio di posta certificata")
pec.add_attachment(b"<postacert/>", maintype="application", subtype="xml", filename="daticert.xml")
pec.add_attachment(TRE["01 iva.eml"], filename="postacert.eml")
m = M.apri(pec.as_bytes())
ver(m["pec"] and m["oggetto"] == "IVA di dicembre" and [a["nome"] for a in m["allegati"] if not a["disegnino"]] == ["F24.pdf"], "una PEC: conta la mail dentro alla busta", (m["oggetto"], [a["nome"] for a in m["allegati"]]))
girata = mail("Ti giro questa", "Guarda", html=False)
girata.add_attachment(TRE["01 iva.eml"])
m = M.apri(girata.as_bytes())
ver([a["nome"] for a in m["allegati"] if not a["disegnino"]] == ["IVA di dicembre.eml", "F24.pdf"], "una mail attaccata a una mail: lei e il suo allegato", [a["nome"] for a in m["allegati"]])
foto = mail("Foto", "Eccola", html=True, logo=False)
foto.get_payload()[1].add_related(b"\xff\xd8" + b"f" * 200_000, "image", "jpeg", cid="<logo@posta.test>", filename="mare.jpg")
ver([a["nome"] for a in M.apri(foto.as_bytes())["allegati"] if not a["disegnino"]] == ["mare.jpg"], "una foto grande messa nel testo è un allegato")
for rotta in (b"", b"ciao", b"\x00" * 500, b"Subject: =?utf-8?q?rotta=?=\r\nContent-Type: multipart/mixed\r\n\r\n--x", TRE["02 contributi.eml"].as_bytes()[:2500], M._OLE + b"\x00" * 600, M._OLE + b"\xff" * 5000):
    try:
        M.apri(rotta)
        bene = True
    except ValueError:
        bene = True
    except Exception as exc:  # noqa: BLE001
        bene = type(exc).__name__
    ver(bene is True, f"rotta, e non si ferma niente: {rotta[:24]!r}", bene)


# ---- 2. Outlook (.msg): la scatola la fa la prova
def msg(radice: dict) -> bytes:
    """Un .msg piccolo: {nome: byte, oppure dict}. Tutto in settori grandi o piccoli, come fa Outlook."""
    voci: list = []

    def metti(nome, che) -> int:
        k = len(voci)
        voci.append([nome, che, 0xFFFFFFFF, 0xFFFFFFFF])
        if isinstance(che, dict):
            figli = [metti(n, c) for n, c in che.items()]
            for a, b in zip(figli, figli[1:]):
                voci[a][3] = b   # una catena a destra: le regole di Outlook la leggono uguale
            voci[k][2] = figli[0] if figli else 0xFFFFFFFF
        return k
    metti("Root Entry", radice)
    mini, minifat, settori, fat, inizi = b"", [], [], [], {}

    def grandi(d: bytes) -> int:
        primo, n = len(settori), max(1, -(-len(d) // 512))
        for i in range(n):
            settori.append(d[i * 512:(i + 1) * 512].ljust(512, b"\0"))
            fat.append(len(settori) if i < n - 1 else 0xFFFFFFFE)
        return primo
    for k, (_n, che, _f, _d) in enumerate(voci):
        if isinstance(che, bytes):
            if len(che) < 4096:
                n = -(-len(che) // 64)
                inizi[k] = len(minifat) if n else 0xFFFFFFFE
                minifat += [len(minifat) + i + 1 for i in range(n - 1)] + ([0xFFFFFFFE] if n else [])
                mini += che.ljust(n * 64, b"\0")
            else:
                inizi[k] = grandi(che)
    inizi[0], im = grandi(mini), grandi(struct.pack(f"<{len(minifat)}I", *minifat).ljust(512, b"\xff"))
    elenco = b"".join(n.encode("utf-16-le").ljust(64, b"\0") + struct.pack("<HBB3I", len(n) * 2 + 2, 5 if k == 0 else 1 if isinstance(c, dict) else 2, 1, 0xFFFFFFFF, d, f) + b"\0" * 36
                      + struct.pack("<IQ", inizi.get(k, 0), len(mini) if k == 0 else len(c) if isinstance(c, bytes) else 0) for k, (n, c, f, d) in enumerate(voci))
    iv = grandi(elenco.ljust(-(-len(elenco) // 512) * 512, b"\0"))
    quante = -(-(len(fat) + 4) // 128)
    dove = [len(settori) + i for i in range(quante)]
    fat += [0xFFFFFFFD] * quante
    tavola = struct.pack(f"<{len(fat)}I", *fat).ljust(quante * 512, b"\xff")
    capo = M._OLE + b"\0" * 16 + struct.pack("<HHHHH", 0x3E, 3, 0xFFFE, 9, 6) + b"\0" * 6 + struct.pack("<9I", 0, quante, iv, 0, 4096, im, 1, 0xFFFFFFFE, 0) + struct.pack("<109I", *dove, *[0xFFFFFFFF] * (109 - quante))
    return capo + b"".join(settori) + tavola


U = lambda t: t.encode("utf-16-le")  # noqa: E731
OUT = msg({"__substg1.0_0037001F": U("Offerta caldaia"), "__substg1.0_0C1A001F": U("Fulvio Verdolini"), "__substg1.0_5D01001F": U("fulvio@posta.test"), "__substg1.0_0E04001F": U("Ines Tarli"), "__substg1.0_1000001F": U("Ecco l'offerta, è di 1.200 euro.\r\nSaluti"),
           "__properties_version1.0": b"\0" * 32 + struct.pack("<IIQ", 0x00390040, 6, 134122950000000000),
           "__attach_version1.0_#00000000": {"__substg1.0_3707001F": U("offerta.pdf"), "__substg1.0_37010102": P1, "__properties_version1.0": b"\0" * 8},
           "__attach_version1.0_#00000001": {"__substg1.0_3704001F": U("nota.txt"), "__substg1.0_37010102": b"si puo' pagare a rate"}})
m = M.apri(OUT, "offerta.msg")
ver(m["oggetto"] == "Offerta caldaia" and m["da"] == "Fulvio Verdolini <fulvio@posta.test>" and "1.200 euro" in m["testo"] and m["data"].startswith("0") or m["data"][2:3] == "/", "una mail di Outlook", {k: v for k, v in m.items() if k != "allegati"})
ver([(a["nome"], a["dati"]) for a in m["allegati"]] == [("offerta.pdf", P1), ("nota.txt", b"si puo' pagare a rate")], "e i suoi allegati, byte per byte", [(a["nome"], len(a["dati"])) for a in m["allegati"]])
ver("312,40" in attachments.parole_del_file(OUT, "offerta.msg")[0], "letta col testo degli allegati")

# ---- 3. tirati fuori, sul PC
prepara()
e = F.esegui({"azione": "estrai", "file": [f"Download/mail ragioniera/{n}" for n in TRE], "in": "Desktop/Allegati"})
li = SC / "Allegati"
ver(e["ok"] and sorted(p.name for p in li.iterdir()) == ["F24 (Contributi e ricevuta le due cose).pdf", "F24 (IVA di dicembre).pdf", "Novità 2027.txt", "ricevuta IMU.pdf"], "tutti, e i due F24 diversi non si coprono", (e, sorted(p.name for p in li.iterdir()) if li.exists() else ""))
ver((li / "F24 (IVA di dicembre).pdf").read_bytes() == P1 and (li / "F24 (Contributi e ricevuta le due cose).pdf").read_bytes() == P2, "ognuno col suo contenuto")
ver(len(list((DOWN / "mail ragioniera").iterdir())) == 3, "le mail restano dove sono")
e = F.esegui({"azione": "estrai", "cartella": "Download/mail ragioniera", "in": "Desktop/Allegati"})
ver(e["ok"] and e["quanti"] == 0 and "gia' tutti" in e["testo"] and len(list(li.iterdir())) == 4, "rifatto: non ci sono doppioni", e)
e = F.esegui({"azione": "annulla"})
ver(e["ok"] and not li.exists() or not list(li.iterdir()), "«annulla» li toglie", (e, li.exists() and list(li.iterdir())))
prepara({**TRE, "04.eml": mail("Di nuovo", "ancora", ("F24.pdf", P1), ("fattura.pdf.exe", b"MZ"), ("..\\..\\fuori.txt", b"x"), ("a:b?.txt", b"y")), "05.eml": mail("Niente", "solo testo"), "note.txt": b"non sono una mail"})
e = F.esegui({"azione": "estrai", "file": ["Download/mail ragioniera/*.eml"], "in": "Desktop/Allegati"})
nomi = sorted(p.name for p in li.iterdir())
ver(e["ok"] and nomi == ["F24 (Contributi e ricevuta le due cose).pdf", "F24 (IVA di dicembre).pdf", "Novità 2027.txt", "a b .txt".replace(" .", "."), "fuori.txt", "ricevuta IMU.pdf"], "lo stesso due volte una volta sola, niente programmi, niente fuori dalla cartella", nomi)
ver("fattura.pdf.exe" in e["testo"] and "virus" in e["testo"] and "Senza allegati: «05.eml»" in e["testo"], "e lo dice", e["testo"])
e = F.esegui({"azione": "estrai", "file": ["Download/mail ragioniera/05.eml"], "in": "Desktop/Vuota"})
ver(not e["ok"] and "non ci sono allegati" in e["errore"] and not (SC / "Vuota").exists(), "senza allegati lo dice, e non fa la cartella", e)
e = F.esegui({"azione": "estrai", "file": ["Download/mail ragioniera/01 iva.eml"]})
ver(e["ok"] and (DOWN / "mail ragioniera" / "Allegati 01 iva" / "F24.pdf").is_file(), "senza dire dove: accanto alla mail, col suo nome", e)
e = F.esegui({"azione": "estrai", "file": ["Download/mail ragioniera/01 iva.eml"], "in": "Desktop/Prova", "prova": True})
ver(e["ok"] and not (SC / "Prova").exists(), "la prova non scrive niente", e)
import zipfile  # noqa: E402
with zipfile.ZipFile(DOWN / "foto.zip", "w") as z:
    z.writestr("a.txt", "a")
e = F.esegui({"azione": "estrai", "file": ["Download/foto.zip"], "in": "Desktop/Foto"})
ver(e["ok"] and (SC / "Foto" / "a.txt").is_file(), "gli zip come prima", e)

# ---- 4. che cosa ha chiesto
for t, v, d in ((CHIEDE, True, "Desktop/Allegati"), ("estrai gli allegati dalle mail nei Documenti e salvali in Documenti/Bollette", True, "Documenti/Bollette"), ("tirami fuori gli allegati da questa mail", True, ""), ("salvami gli allegati sul desktop", True, "Desktop"),
                ("metti gli allegati delle mail nella cartella Fatture 2027 dei documenti", True, "Documenti/Fatture 2027"), ("gli allegati di quelle mail mettimeli in una cartella sul desktop che si chiama Carte", True, "Desktop/Carte"), ("leggimi la mail e dimmi che cosa dicono gli allegati", False, ""),
                ("save the attachments from these emails in a folder called Bills on the desktop", True, "Desktop/Bills"), ("che cosa devo pagare?", False, ""), ("tira fuori gli allegati dalle mail che ho sul desktop", True, "")):
    ver(x.vuole(t) == v and (not v or x.dove(t) == d), f"{t[-70:]!r}", (x.vuole(t), x.dove(t)))

# ---- 5. il giro intero
LEGGE = [("pc_file_leggi", {"azione": "leggi", "cartella": "Download/mail ragioniera", "file": list(TRE)})]
DICE = "Ho messo gli allegati nella cartella Allegati sul desktop. Devi ancora pagare: l'IVA, 312,40 euro entro il 18 gennaio; i contributi, 1.043,18 euro entro il 16 febbraio; la parcella, 250 euro entro il 31 gennaio. L'IMU è già pagata."
prepara()
r, volte = jack(CHIEDE, LEGGE, *[DICE] * 4)
visto = "\n".join(str(m.get("content")) for m in volte[1])
ver("312,40 entro il 18 gennaio" in visto and '"azione": "estrai"' in visto and '"in": "Desktop/Allegati"' in visto, "lette in chiaro, con la chiamata pronta", visto[-900:])
ver(li.is_dir() and len(list(li.iterdir())) == 4, "l'AI dice fatto e non l'ha fatto: li tira fuori l'app", list(li.iterdir()) if li.is_dir() else "")
ver("312,40" in r["reply"] and "250" in r["reply"], "la risposta resta", r["reply"][:300])
prepara()
r, volte = jack(CHIEDE, LEGGE, [("pc_file_cambia", {"azione": "copia", "cartella": "Download/mail ragioniera", "file": [f"Download/mail ragioniera/{n}" for n in TRE], "in": "Desktop/Allegati"})], *[DICE] * 4)
ver(li.is_dir() and sorted(p.suffix for p in li.iterdir()) == [".pdf", ".pdf", ".pdf", ".txt"], "copiare le mail non è tirare fuori gli allegati", list(li.iterdir()) if li.is_dir() else "")
prepara()
r, volte = jack("leggimi le mail nella cartella mail ragioniera dei Download: che cosa devo pagare?", LEGGE, DICE.split(". ", 1)[1])
ver(not li.exists() and "GLI ALLEGATI DI QUESTE MAIL" not in str(volte), "se non li vuole fuori, non si tirano fuori", list(SC.iterdir()))

# ---- 5b. trovati dalla rilettura (1/1/2027, sera)
for t in ("Non tirarmi fuori gli allegati, dimmi solo che cosa dicono", "gli allegati li ho già salvati io, leggimi le mail", "ti avevo chiesto di salvare gli allegati, l'hai fatto?", "dammi un riassunto delle mail e degli allegati", "vorrei sapere che cosa c'è negli allegati",
          "prendi le mail nei Download e dimmi che cosa dicono gli allegati", "estrai dagli allegati gli importi e fammi una tabella", "metti in un elenco gli allegati che ci sono", "come si salvano gli allegati di una mail?", "scrivi una mail e metti in allegato il contratto",
          "non c'è bisogno di tirare fuori gli allegati", "gli allegati non me li salvare", "rispondi alla mail e metti gli allegati che ti ho detto", "sposta le mail con gli allegati nella cartella Archivio", "estrai solo i pdf allegati", "don't save the attachments, what do they say?", "metti gli allegati in ordine di data"):
    ver(not x.vuole(t), f"non li vuole fuori: {t[:60]!r}")
for t, d in (("riesci a tirarmi fuori gli allegati?", ""), ("non riesco ad aprire gli allegati, me li salvi sul desktop?", "Desktop"), ("le mail hanno degli allegati me li tiri fuori", ""), ("ci clicco e non si apre tirami fuori gli allegati", ""), ("mi salvi gli allegati in Documenti", "Documenti"),
             ("estrai gli allegati dalle mail e mettili sul desktop", "Desktop"), ("tira fuori gli allegati e salvali sul desktop in una cartella che si chiama Ragioniera", "Desktop/Ragioniera"), ("salvami gli allegati nella cartella Bollette che ho sul desktop", "Desktop/Bollette"),
             ("salvami gli allegati nella cartella Bollette", "…"), ("tira fuori tutti gli allegati dalle mail nella cartella ragioniera", ""), ("save all the attachments to the desktop", "Desktop")):
    ver(x.vuole(t) and x.dove(t) == d, f"li vuole fuori: {t[:60]!r}", (x.vuole(t), x.dove(t)))
for t, dice in (("leggi le mail nella cartella mail ragioniera dei Download. Non tirarmi fuori gli allegati, dimmi solo quanto devo pagare", DICE.split(". ", 1)[1]), ("fammi un riassunto delle mail nella cartella mail ragioniera dei Download e degli allegati", DICE.split(". ", 1)[1])):
    prepara()
    jack(t, LEGGE, *[dice] * 3)
    ver(len([p for p in CASA.rglob("*") if p.is_file()]) == 3, f"e l'app non li tira fuori da sola: {t[-50:]!r}", [str(p) for p in CASA.rglob("*") if p.is_file()])
st = {}
ver(x.nota(st, "tirami fuori gli allegati della mail dell'IVA", {n: "ALLEGATI (1): «a»\nALLEGATI (1)" for n in TRE}) == "" and not st, "ne vuole una, e ne ha lette tre: non tutti")
ver('"in": "…"' in x.nota({}, "salvami gli allegati nella cartella Bollette", {"a.eml": "\nALLEGATI (1): «a»"}), "la cartella detta e non capita: la mette l'AI")


def busta(tipo, oggetto, fuori, base64_=True, nome="postacert.eml") -> bytes:
    import base64
    d = TRE["01 iva.eml"].as_bytes()
    return (f"From: posta-certificata@pec.test\r\nTo: ines@pec.test\r\nSubject: {oggetto}\r\nDate: Mon, 04 Jan 2027 23:30:00 +0000\r\nMIME-Version: 1.0\r\nContent-Type: multipart/mixed; boundary=\"q\"\r\n\r\n--q\r\nContent-Type: text/plain\r\n\r\n{fuori}\r\n--q\r\n"
            f"Content-Type: {tipo}; name=\"{nome}\"\r\nContent-Disposition: attachment; filename=\"{nome}\"\r\n" + ("Content-Transfer-Encoding: base64\r\n" if base64_ else "") + "\r\n").encode() + (base64.encodebytes(d) if base64_ else d) + b"\r\n--q--\r\n"


veri = lambda m: [a["nome"] for a in m["allegati"] if not a["disegnino"]]  # noqa: E731
for come in (("message/rfc822", False), ("message/rfc822", True), ("application/octet-stream", True)):
    m = M.apri(busta(come[0], "POSTA CERTIFICATA: IVA", "Messaggio di posta certificata", come[1]))
    ver(m["pec"] and m["oggetto"] == "IVA di dicembre" and veri(m) == ["F24.pdf"], f"la PEC, scritta in un altro modo: {come}", (m["oggetto"], veri(m)))
t = attachments.parole_del_file(busta("message/rfc822", "CONSEGNA: IVA", "Il giorno 05/01/2027 il messaggio e' stato consegnato nella casella di destinazione.", False), "r.eml")[0]
ver("consegnato nella casella" in t and "Oggetto: CONSEGNA: IVA" in t and "Le mando il modello" in t, "la ricevuta di consegna dice che è arrivata", t[:500])
t = attachments.parole_del_file(busta("application/octet-stream", "Ti giro questa", "Guarda", nome="iva.eml"), "r.eml")[0]
ver("«iva.eml», «F24.pdf»" in t and "Le mando il modello" in t and "Data: 05/01/2027, 00:30" in t, "la mail girata: si legge anche lei; e l'ora è quella di qui", t[:700])
grezza = "From: José <a@b.test>\r\nSubject: Novità e perché\r\nContent-Type: multipart/mixed; boundary=b\r\n\r\n--b\r\nContent-Type: application/pdf\r\nContent-Disposition: attachment; filename=\"Perché.pdf\"\r\n\r\nABC\r\n--b--\r\n"
for c in ("utf-8", "cp1252"):
    m = M.apri(grezza.encode(c))
    ver((m["oggetto"], m["da"], veri(m)) == ("Novità e perché", "José <a@b.test>", ["Perché.pdf"]), f"gli accenti scritti come viene, {c}", (m["oggetto"], m["da"], veri(m)))
for n, d in (("mail una dentro l'altra", b"From: a@b.test\r\n" + b"Content-Type: message/rfc822\r\n\r\n" * 3000), ("parti una dentro l'altra", b"From: a@b.test\r\n" + b"".join(b"Content-Type: multipart/mixed; boundary=b%d\r\n\r\n--b%d\r\n" % (i, i) for i in range(1500)))):
    try:
        M.apri(d)
        bene = "aperta"
    except ValueError:
        bene = ""
    except RecursionError:
        bene = "RecursionError"
    ver(not bene, f"tremila {n}: non è una mail, e non cade niente", bene)
DENTRO = {"__substg1.0_0037001F": U("Preventivo tetto"), "__substg1.0_1000001F": U("Il tetto costa 4.000 euro"), "__properties_version1.0": b"\0" * 40}
t = attachments.parole_del_file(msg({"__substg1.0_0037001F": U("Inoltro"), "__properties_version1.0": b"\0" * 40, "__attach_version1.0_#00000000": {"__substg1.0_3701000D": DENTRO}}), "a.msg")[0]
ver("«Preventivo tetto.eml»" in t and "4.000 euro" in t, "Outlook, con una mail attaccata: non «Non ha allegati»", t)
firmata = EmailMessage(policy=SMTP)
firmata.set_content("Messaggio di posta certificata")
firmata.add_attachment(TRE["01 iva.eml"], filename="postacert.eml")
m = M.apri(msg({"__substg1.0_0037001F": U("POSTA CERTIFICATA: IVA"), "__properties_version1.0": b"\0" * 40, "__attach_version1.0_#00000000": {"__substg1.0_3707001F": U("smime.p7m"), "__substg1.0_37010102": firmata.as_bytes()}}), "pec.msg")
ver(m["pec"] and m["oggetto"] == "IVA di dicembre" and veri(m) == ["F24.pdf"], "la PEC salvata da Outlook: i suoi allegati, non «smime.p7m»", (m["oggetto"], veri(m)))
prepara({"a.eml": mail("Nomi", "x", ("???", b"1"), ("CON.pdf", b"2"), ("aux.txt", b"3"), ("foto\u202egpj.txt", b"4"), ("a.vhdx", b"5"), ("b.settingcontent-ms", b"6"), ("vuoto.pdf", b""))})
e = F.esegui({"azione": "estrai", "file": ["Download/mail ragioniera/a.eml"], "in": "Desktop/Allegati"})
nomi = sorted(p.name for p in li.iterdir()) if li.exists() else []
ver(e["ok"] and nomi == ["_CON.pdf", "_aux.txt", "allegato 1", "foto gpj.txt", "vuoto.pdf"] and "a.vhdx" in e["testo"] and "Vuoti, zero byte" in e["testo"], "i nomi che Windows non vuole, e altri programmi", (e, nomi))
prepara({"a.eml": mail("Tagliata", "x", ("grande.bin", b"\1" * 9000)).as_bytes()[:-3000]})
e = F.esegui({"azione": "estrai", "file": ["Download/mail ragioniera/a.eml"], "in": "Desktop/Allegati"})
ver(e["ok"] and "finisce a meta'" in e["testo"], "la mail tagliata: lo dice", e)

# ---- 6. i testi enormi
for pezzo in ("<", "<a", "<style>", "<head ", "a", " ", "&", "<br", "</p", "\n", "allegati ", "metti gli allegati in una cartella ", "allegati nei ", "Desktop/", "gli allegati li ", "non mi ", "salva gli ", "sul desktop che si chiama ", "allegati della "):
    t = pezzo * (200_000 // len(pezzo))
    prima = time.thread_time()
    M.senza_codice(t), x.vuole(t), x.dove(t), M.apri(b"From: a\r\nSubject: " + t[:60_000].encode() + b"\r\n\r\n" + t.encode())
    ver(time.thread_time() - prima < 1.5, f"in poco tempo: {pezzo!r}", round(time.thread_time() - prima, 2))
# ---- il freno: la mail spostata al posto dei suoi allegati, ma non se va spostata anche lei
FRENO = lambda detto: x.fermo({"allegati_da_tirare": ["Download/a.eml"]}, "sposta", {"azione": "sposta", "file": ["Download/a.eml"], "in": "Documenti/Archivio"}, detto)  # noqa: E731
ver(FRENO("Mettimi gli allegati delle mail in una cartella sul desktop").startswith("NON FATTO") and FRENO("Metti i PDF che stanno nelle mail in una cartella").startswith("NON FATTO"), "gli allegati, non le mail")
for detto in ("Tirami fuori gli allegati e poi sposta le mail in Archivio", "Salvami gli allegati sul desktop e archivia anche le tre mail", "Estrai gli allegati, e copia quelle mail nei Documenti"):
    ver(FRENO(detto) == "", f"vanno spostate anche le mail: {detto[-35:]}", FRENO(detto))
# ---- a voce
for detto, si in (("gli allegati delle mail li voglio in una cartella sul desktop", True), ("gli allegati di quelle tre mail mi servono sul desktop", True), ("gli allegati delle mail non li voglio", False), ("gli allegati delle mail li voglio leggere con te", False), ("gli allegati mi servono? dimmelo tu", False)):
    ver(x.vuole(detto) == si, f"a voce: {detto}", x.vuole(detto))
# ---- «attaccati» invece di «allegati» (2/1/2027)
for t, v, d in (("tira fuori i pdf attaccati a queste mail", True, ""), ("Salvami sul desktop i file attaccati alle mail dei fornitori", True, "Desktop"), ("stacca i documenti attaccati nelle mail di marzo e mettili sul desktop", True, "Desktop"),
                ("dimmi che cosa dicono i fogli attaccati alla mail", False, ""), ("il foglio attaccato alla porta: fammene un altro", False, "")):
    ver(x.vuole(t) is v and (not v or x.dove(t) == d), f"attaccati: {t[:60]!r}", (x.vuole(t), x.dove(t)))
fine()
