# Un file da importare nel Team si legge una riga (o una fattura) alla volta, e ci si ferma appena e' piu' di quanto ci sta. Le righe
# che entrano sono le stesse di sempre. Nessun servizio esterno.
import csv
import io
import json
import os
import sys
import tracemalloc
import zipfile
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
for riga in (RADICE / ".env").read_text(encoding="utf-8", errors="replace").splitlines() if (RADICE / ".env").exists() else []:
    if "=" in riga and not riga.lstrip().startswith("#"):
        os.environ[riga.split("=", 1)[0].strip().removeprefix("export ").strip()] = ""
os.environ.update(SECRET_KEY="prova", JACK_PERSONALE="", DATI_LOCALI="0")

from app import config
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702
assert not config.SUPABASE_URL
from app import argini, attachments, media, team, team_catalogo, team_fatture as F, team_schede as S, users

ok = True


def chk(nome, c, extra=""):
    global ok
    ok &= bool(c)
    print(("OK   " if c else "NO   ") + nome + ("" if c else f"  {str(extra)[:300]}"), flush=True)


def errore(f, *a):
    try:
        f(*a)
        return ""
    except ValueError as exc:
        return str(exc)


def pesata(f, *a):
    """(quello che ritorna, o la frase dell'errore; i MB che sono serviti)."""
    tracemalloc.start()
    prima = tracemalloc.get_traced_memory()[0]
    try:
        esito = f(*a)
    except ValueError as exc:
        esito = str(exc)
    picco = (tracemalloc.get_traced_memory()[1] - prima) / 1e6
    tracemalloc.stop()
    return esito, picco


def foglio(righe, **stile):
    u = io.StringIO(newline="")
    csv.writer(u, **stile).writerows(righe)
    return u.getvalue()


for nome in ("dora", "elio"):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)
    team.crea(nome, "Verdolini", "azienda", next(iter(team_catalogo.SETTORI)), {"nome": "Verdolini srl"}, ["clienti", "fatture"])
    team.cambia_azienda(nome, {"nome": "Verdolini srl", "piva": "01234567897"})
clienti = lambda chi: S._leggi(team.di(chi)["id"], "clienti", "clienti")["righe"]  # noqa: E731
SOLO_NOME, NOME_E_NOTE = {"0": "nome"}, {"0": "nome", "1": "note"}

# ------------------------------------------------------------------ le righe sono quelle di sempre
righe = [["Nome", "Note"], ["Città Sòle", "due\nrighe"], ["", ""], ["Bianchi; e figli", 'dice "sì"'], ["Ultimo", "x|y,z"]]
piene = [r for r in righe if any(r)]
for come, dati in {"virgola": foglio(righe).encode(), "punto e virgola": foglio(righe, delimiter=";").encode("cp1252"),
                   "stanghetta": foglio(righe, delimiter="|", lineterminator="\n").encode()}.items():
    lette = list(S._righe_del_file(dati, "a.csv"))
    chk(f"un CSV con {come}", lette == piene, lette)
chk("uno con la tabulazione, e il segno d'inizio di Excel", list(S._righe_del_file("Nome\tCittà\nBianchi\tForlì\n".encode("utf-8-sig"))) == [["Nome", "Città"], ["Bianchi", "Forlì"]])
chk("le lettere che non sono di nessuna lingua non lo fermano", list(S._righe_del_file(b"nome\n\x81\xff\n")) == [["nome"], ["\x81ÿ"]])
chk("una faccina", list(S._righe_del_file("nome\nCiao 😀\n".encode())) == [["nome"], ["Ciao 😀"]])
vista = S.anteprima_import("dora", "clienti", "clienti", foglio([["Nome", "Note"]] + [[f"C{i}", "n" * 900] for i in range(40)]).encode())
chk("l'anteprima: le prime cinque righe, quante sono, e gli esempi corti", vista["righe"] == 40 and len(vista["esempi"]) == 5 and vista["esempi"][0] == ["C0", "n" * 200]
    and vista["colonne"] == ["Nome", "Note"] and vista["abbinamento"] == NOME_E_NOTE, vista)
for che, dati in (("vuoto", b""), ("solo l'intestazione", b"nome;note\n"), ("righe tutte vuote", b"nome\n\n,,\n")):
    chk(f"{che}: lo dice", all("vuoto" in errore(f, "dora", "clienti", "clienti", dati, *a) for f, a in ((S.anteprima_import, ()), (S.importa, (SOLO_NOME,)))))
chk("un Excel rovinato: lo dice", "Excel" in errore(S.importa, "dora", "clienti", "clienti", b"PK\x03\x04rotto", SOLO_NOME))
esito = S.importa("dora", "clienti", "clienti", foglio([["Nome", "Note"], ["Rossi", "a"], ["", "senza nome"], ["Verdi", "b"]]).encode(), NOME_E_NOTE)
chk("quelle buone entrano, quelle sbagliate no e si sa quali", (esito["aggiunte"], esito["saltate"]) == (2, 1) and esito["motivi"][0].startswith("riga 3:")
    and [r["valori"]["nome"] for r in clienti("dora")] == ["Rossi", "Verdi"], esito)

# ------------------------------------------------------------------ tantissime celle piccole
largo = ("nome," + ",".join(f"c{i}" for i in range(299)) + "\n" + "".join(f"Cliente {r}," + ",".join(f"{(r * 7 + c) % 9973:04d}x" for c in range(299)) + "\n" for r in range(2000))).encode()
for che, f, a in (("anteprima", S.anteprima_import, ()), ("importazione", S.importa, (SOLO_NOME,))):
    esito, picco = pesata(f, "elio", "clienti", "clienti", largo, *a)
    chk(f"{che} di seicentomila celle in {len(largo) / 1e6:.0f} MB: ne servono {picco:.0f}", isinstance(esito, dict) and (esito.get("righe") or esito.get("aggiunte")) == 2000 and picco < 12, (str(esito)[:200], picco))
for che, dati in (("troppe celle", b"nome" + b"," * (S.MAX_CELLE + 1) + b"\na\n"), ("troppi a capo", b'nome\n"' + b"\n" * S.MAX_CELLE + b'"\n'),
                  ("una riga che non finisce", b"nome\n" + b'"a\nb",' * 200_000), ("una riga lunghissima", b"nome\n" + b"a" * (S.RIGA_CSV + 1) + b"\n")):
    esito, picco = pesata(S.importa, "elio", "clienti", "clienti", dati, SOLO_NOME)
    chk(f"{che}: si divide, e sono serviti {picco:.0f} MB", "dividilo" in str(esito) and picco < 12, (esito, picco))
chk("dopo un no non resta occupato niente", argini._occupata == 0, argini._occupata)

# ------------------------------------------------------------------ piu' di quanto ci sta
lette = []
leggi = S._righe_del_file
S._righe_del_file = lambda *a: (lette.append(1) or r for r in leggi(*a))
esito, picco = pesata(S.importa, "elio", "clienti", "clienti", ("nome,note\n" + "".join(f"C{i},{'n' * 4000}\n" for i in range(4900))).encode(), NOME_E_NOTE)
S._righe_del_file = leggi
chk(f"venti mega dove ne stanno otto: si ferma a meta' ({len(lette)} righe su 4900, {picco:.0f} MB) e non scrive niente",
    "pieno" in str(esito) and 1500 < len(lette) < 2100 and picco < 45 and len(clienti("elio")) == 2000, (esito, len(lette), picco))
massimo, S.MAX_RIGHE = S.MAX_RIGHE, 2003
esito = S.importa("elio", "clienti", "clienti", b"nome\n" + b"Nuovo\n" * 10, SOLO_NOME)
S.MAX_RIGHE = massimo
chk("oltre il numero di righe di una scheda: entrano quelle che ci stanno, le altre si contano", (esito["aggiunte"], esito["saltate"], len(clienti("elio"))) == (3, 7, 2003), esito)


# ------------------------------------------------------------------ le fatture vecchie
def fattura(numero, righe=1, cliente="Bianchi srl", corpo=True):
    return ("<?xml version='1.0'?><FatturaElettronica><FatturaElettronicaHeader><CedentePrestatore><DatiAnagrafici><IdFiscaleIVA><IdCodice>01234567897"
            f"</IdCodice></IdFiscaleIVA></DatiAnagrafici></CedentePrestatore><CessionarioCommittente><Denominazione>{cliente}</Denominazione></CessionarioCommittente>"
            "</FatturaElettronicaHeader>" + (f"<FatturaElettronicaBody><DatiGeneraliDocumento><Numero>{numero}</Numero><Data>2024-01-02</Data></DatiGeneraliDocumento>"
            + "<DettaglioLinee><Descrizione>Posa</Descrizione><PrezzoUnitario>10</PrezzoUnitario></DettaglioLinee>" * righe + "</FatturaElettronicaBody>" if corpo else "")
            + "</FatturaElettronica>").encode()


def pacco(fatture):
    u = io.BytesIO()
    with zipfile.ZipFile(u, "w", zipfile.ZIP_DEFLATED) as z:
        for n, f in enumerate(fatture):
            z.writestr(f"{n}.xml", f)
    return u.getvalue()


documenti = lambda chi: F._leggi(team.di(chi)["id"])["documenti"]  # noqa: E731
aperte = []
quali = F._fatture_nel_file
F._fatture_nel_file = lambda d: (aperte.append(1) or f for f in quali(d))
grosso = pacco(fattura(n, 30_000) for n in range(12))
esito, picco = pesata(F.importa_storico, "dora", grosso)
chk(f"un pacco da {len(grosso) // 1000} KB con centinaia di migliaia di righe: si ferma alla fattura {len(aperte)} su 12, con {picco:.0f} MB, e non scrive niente",
    "pieno" in str(esito) and len(aperte) < 6 and picco < 110 and not documenti("dora") and len(clienti("dora")) == 2, (esito, len(aperte), picco))
F._fatture_nel_file = quali
chk("...e non resta occupato niente", argini._occupata == 0, argini._occupata)
lunghi = pacco(fattura(n, cliente=chr(65 + n) * 3_000_000, corpo=False) for n in range(12))
esito, picco = pesata(F.importa_storico, "dora", lunghi)
chk(f"nomi lunghi tre milioni di lettere non restano in memoria ({picco:.0f} MB)", picco < 30, (esito, picco))
esito = F.importa_storico("elio", pacco([fattura(1), fattura(2, 3), fattura(2), fattura(3, cliente="Neri srl")]))
chk("quelle vere entrano come sempre", (esito["fatture"], esito["clienti_nuovi"], esito["gia_presenti"]) == (3, 2, 1) and len(documenti("elio")) == 3
    and documenti("elio")[1]["righe"][0]["prezzo"] == 10, esito)
massimo, media.MASSIMO_ARCHIVIO = media.MASSIMO_ARCHIVIO, 900
esito = errore(F.importa_storico, "elio", pacco([fattura(9, cliente="Gialli srl")]))
media.MASSIMO_ARCHIVIO = massimo
chk("la scheda dei clienti e' piena: lo dice, invece di saltarli", "pieno" in esito and len(documenti("elio")) == 3, esito)
pieno = media.Raccolta(S._mid(team.di("elio")["id"], F.MODULO, F.ARCHIVIO))
chk("si parte da quello che nell'archivio c'e' gia'", pieno.pesa == len(json.dumps(F._leggi(team.di("elio")["id"]), ensure_ascii=False, separators=(",", ":")).encode()), pieno.pesa)

# ------------------------------------------------------------------ gli allegati di testo in chat
lungo = ("riga di prova 😀 " + "a" * 100 + "\n").encode() * 150_000
(testo, nota), picco = pesata(attachments.estrai_testo, lungo, "text/csv")
chk(f"di un testo da {len(lungo) // 10**6} MB si apre solo la parte che si tiene ({picco:.0f} MB)", len(testo) == attachments.TESTO_MASSIMO and nota and picco < 55, (len(testo), nota, picco))
for lingua, dati in (("cinese", ("中" * (attachments.TESTO_MASSIMO + 5)).encode()), ("in UTF-16", ("à" * (attachments.TESTO_MASSIMO + 5)).encode("utf-16"))):
    testo, nota = attachments.estrai_testo(dati, "text/plain")
    chk(f"uno {lingua} entra tutto, fino al massimo, e dice che continua", len(testo) == attachments.TESTO_MASSIMO and nota, (len(testo), nota))
chk("uno corto e' intero", attachments.estrai_testo("però sì.".encode("cp1252"), "text/plain") == ("però sì.", ""))

print("TUTTO OK" if ok else "QUALCOSA NON VA", flush=True)
sys.exit(0 if ok else 1)
