"""Jack Team: il valore che si vede.

- RESOCONTO DEL MESE: fatturato, incassato, recuperato dopo un sollecito, preventivi fatti e accettati, schede
  nuove per modulo, Tavoli decisi e compiti, quanto costa il Team. Solo numeri misurati nei moduli; il tempo
  risparmiato e' una STIMA dichiarata (minuti fissi per cosa fatta, scritti qui sotto e nella pagina).
  Lo vede chi gestisce; nei primi 7 giorni del mese in «Oggi» c'e' il resoconto del mese prima, e la prima volta
  che qualcuno apre «Oggi» nel mese nuovo arriva una notifica a chi gestisce.
- ESPORTAZIONE COMPLETA: un archivio ZIP con un Excel per ogni scheda, i PDF dei preventivi e delle fatture, i
  file della fattura elettronica, i verbali dei Tavoli e le chat che la persona puo' leggere (mai le chat private
  degli altri). La puo' fare chi gestisce o paga, anche con il Team fermo: i dati restano vostri.
"""
from __future__ import annotations

import io
import re
import tempfile
import threading
import zipfile
from datetime import date, datetime, timedelta, timezone

from . import team, team_catalogo
from .lingue import di as lingua_di
from .lingue import tr

# Stima del tempo risparmiato: minuti per cosa fatta con Jack (dichiarati nella pagina, mai spacciati per misure)
MINUTI = {"documento": 12, "scheda": 3, "sollecito": 5, "tavolo": 30}
MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
        "novembre", "dicembre")


def _oggi() -> date:
    from . import piani
    return datetime.now(piani._fuso()).date()


def _mese_prima(d: date) -> str:
    primo = d.replace(day=1) - timedelta(days=1)
    return primo.strftime("%Y-%m")


def _confini(mese: str) -> tuple[date, date]:
    anno, m = (int(x) for x in mese.split("-"))
    dal = date(anno, m, 1)
    al = (date(anno + (m == 12), m % 12 + 1, 1)) - timedelta(days=1)
    return dal, al


def nome_mese(mese: str) -> str:
    anno, m = mese.split("-")
    return f"{MESI[int(m) - 1]} {anno}"


def puo_vedere(t: dict | None, username: str) -> bool:
    return bool(t) and (team.gestisce_team(t, username) or team.decide_soldi(t, username))


def resoconto(username: str, mese: str = "") -> dict:
    from . import team_fatture, team_schede, team_tavoli
    t = team.di(username)
    if not puo_vedere(t, username):
        raise ValueError("Il resoconto lo vede chi gestisce il Team.")
    mese = mese if re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", mese or "") else _mese_prima(_oggi())
    dal, al = _confini(mese)
    dentro = lambda iso: (g := _giorno_italiano(iso)) is not None and dal <= g <= al  # noqa: E731
    out: dict = {"mese": mese, "nome_mese": nome_mese(mese), "dal": dal.isoformat(), "al": al.isoformat()}

    soldi = "fatture" in t["moduli"] and team.livello(t, username, "fatture") == "gestisce"
    documenti = 0
    if soldi:
        out["soldi"] = team_fatture.numeri_del_periodo(t, dal, al)
        documenti = sum(1 for d in team_fatture._leggi(t["id"])["documenti"]
                        if dentro(d.get("creato")) and d["stato"] != "storico")
    schede = []
    for m in t["moduli"]:
        if m == "fatture" or m not in team_catalogo.MODULI or team.livello(t, username, m) == "niente":
            continue
        for sid, s in team_catalogo.MODULI[m].get("schede", {}).items():
            righe = team_schede._leggi(t["id"], m, sid)["righe"]
            nuove = sum(1 for r in righe if dentro(r.get("creato")))
            cambiate = sum(1 for r in righe if dentro(r.get("modificato")) and not dentro(r.get("creato")))
            if nuove or cambiate:
                schede.append({"modulo": team_catalogo.MODULI[m]["nome"], "scheda": s["nome"], "nuove": nuove, "aggiornate": cambiate})
    out["schede"] = schede
    tavoli = [v for v in team_tavoli._leggi(t["id"])["tavoli"] if v.get("decisione") and dentro(v["decisione"].get("quando"))]
    compiti = [c for v in tavoli for c in v.get("compiti", [])]
    # I numeri sono di tutto il Team; di cosa si e' discusso lo legge chi gestisce, non chi si occupa solo del
    # pagamento (vede pagamento e dati dell'azienda, non le discussioni).
    out["tavoli"] = {"decisi": len(tavoli), "compiti": len(compiti), "fatti": sum(1 for c in compiti if c.get("fatto")),
                     "titoli": [v["obiettivo"] for v in tavoli][:10] if team.gestisce_team(t, username) else []}
    ab = t.get("abbonamento") or {}
    if team.decide_soldi(t, username) and ab.get("prezzo"):
        out["costo"] = round(ab["prezzo"] / 100 / (12 if ab.get("periodo") == "anno" else 1), 2)  # al mese (l'anno ne ha 12)
    minuti = (documenti * MINUTI["documento"] + sum(x["nuove"] for x in schede) * MINUTI["scheda"]
              + (out.get("soldi") or {}).get("solleciti", 0) * MINUTI["sollecito"] + len(tavoli) * MINUTI["tavolo"])
    out["stima_ore"] = round(minuti / 60, 1)
    out["stima_come"] = (f"Stima: {MINUTI['documento']} minuti per preventivo o fattura, {MINUTI['scheda']} per scheda nuova, "
                         f"{MINUTI['sollecito']} per sollecito, {MINUTI['tavolo']} per Tavolo deciso.")
    out["vuoto"] = not (documenti or schede or tavoli or any((out.get("soldi") or {}).values()))
    return out


def _giorno_italiano(iso) -> date | None:
    """Il giorno in Italia di una data salvata (gli orari sono in UTC: le 23:30 del 31 in Italia sono gia' il mese
    dopo per UTC... e viceversa). None se la data non si legge."""
    if not iso:
        return None
    try:
        if "T" in str(iso):
            from zoneinfo import ZoneInfo
            quando = datetime.fromisoformat(str(iso))
            return (quando.astimezone(ZoneInfo("Europe/Rome")) if quando.tzinfo else quando).date()
        return date.fromisoformat(str(iso)[:10])
    except ValueError:
        return None


def per_oggi(username: str) -> dict | None:
    """Nei primi 7 giorni del mese: il resoconto del mese prima (una riga per «Oggi»). La prima volta nel mese
    nuovo avvisa chi gestisce."""
    t = team.di(username)
    oggi = _oggi()
    if not puo_vedere(t, username) or oggi.day > 7:
        return None
    mese = _mese_prima(oggi)
    if (t.get("creato") or "")[:7] > mese:
        return None  # il Team non c'era ancora
    avvisa_se_serve(t)
    return {"mese": mese, "nome_mese": nome_mese(mese)}


def avvisa_se_serve(t: dict) -> bool:
    """Nei primi 7 giorni del mese, una volta sola: «il resoconto e' pronto» a chi gestisce. Lo chiama anche il giro
    del server (main.py), cosi' l'avviso arriva il primo del mese anche se nessuno apre l'app."""
    oggi = _oggi()
    mese = _mese_prima(oggi)
    if not t or oggi.day > 7 or (t.get("creato") or "")[:7] > mese or t.get("resoconto_avvisato") == mese:
        return False

    def segna(x: dict):
        gia = x.get("resoconto_avvisato") == mese
        x["resoconto_avvisato"] = mese
        return "gia" if gia else "nuovo"
    if team.cambia(t["id"], segna) == "nuovo":
        _avvisa(t, mese)
        return True
    return False


def _avvisa(t: dict, mese: str) -> None:
    from . import push
    from .team_chat import puo_disturbare
    for u in t["membri"]:
        if puo_vedere(t, u) and puo_disturbare(t, u):
            try:
                l = lingua_di(u)
                push.manda(u, "Jack Team", f"Il resoconto di {nome_mese(mese)} è pronto." if l == "it" else tr(l, "Il resoconto del mese è pronto."), url=f"/team#resoconto/{mese}")
            except Exception as exc:  # noqa: BLE001
                print(f"[team_resoconto] notifica: {exc}")


# --- esportazione completa --------------------------------------------------------------------------------------
def _nome(s: str, n: int = 60) -> str:
    return (re.sub(r'[\\/:*?"<>|\r\n\t]+', " ", str(s or "")).strip() or "senza nome")[:n].strip()


def _excel(t: dict, modulo: str, scheda: str, righe: list[dict], liv: str, username: str = "") -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font
    from . import team_schede
    definizione = team_schede.definizione(modulo, scheda)
    campi = [c for c in team_schede.campi_visibili(modulo, scheda, liv) if c["tipo"] not in ("foto", "firma")]
    titoli = {}
    for c in campi:
        if c["tipo"] == "rif" and c.get("a"):  # nel catalogo la scheda collegata e' in «a» (es. clienti.clienti)
            m, _, s = c["a"].partition(".")
            if team.livello(t, username, m) == "niente":
                continue  # la scheda collegata non e' tra le sue: restano gli id, come nell'app
            titoli.update({r["id"]: team_schede.titolo_riga(m, s, r["valori"]) for r in team_schede._leggi(t["id"], m, s)["righe"]})
    wb = Workbook()
    ws = wb.active
    ws.title = _nome(definizione["nome"], 31)
    ws.append([c["nome"] for c in campi] + ["Aggiunto il", "Da"])
    for cella in ws[1]:
        cella.font = Font(bold=True)
    for r in righe:
        fila = []
        for c in campi:
            v = r["valori"].get(c["id"])
            if c["tipo"] == "rif":
                v = titoli.get(v, "")  # mai gli id interni nel file
            elif c["tipo"] == "persona":
                v = team.nome_di(v) if v else ""
            elif c["tipo"] == "spunta":
                v = "sì" if v else ""
            elif isinstance(v, (list, dict)):
                v = ", ".join(map(str, v)) if isinstance(v, list) else str(v)
            fila.append(team_schede.cella_excel(v))
        ws.append(fila + [(r.get("creato") or "")[:10], team_schede.cella_excel(team.nome_di(r.get("creato_da") or ""))])
    uscita = io.BytesIO()
    wb.save(uscita)
    return uscita.getvalue()


_una_alla_volta = threading.Semaphore(1)  # il server gratuito ha poca memoria: un archivio alla volta


def esporta(username: str) -> tuple[str, bytes]:
    """Tutto il Team in un archivio ZIP: (nome del file, byte). Per i test e per archivi piccoli."""
    nome, f = esporta_su_file(username)
    with f:
        f.seek(0)
        return nome, f.read()


def esporta_su_file(username: str):
    """Tutto il Team in un archivio ZIP scritto su un file temporaneo (non tutto in memoria): (nome, file aperto).
    Chi lo riceve lo chiude (e il file sparisce)."""
    t = team.di(username)
    if not puo_vedere(t, username):
        raise ValueError("L'esportazione la fa chi gestisce il Team o chi paga.")
    if not _una_alla_volta.acquire(timeout=60):
        raise ValueError("Si sta già preparando un altro archivio: riprova tra qualche minuto.")
    f = tempfile.TemporaryFile()
    try:
        nome = _scrivi_archivio(t, username, f)
    except BaseException:
        f.close()
        raise
    finally:
        _una_alla_volta.release()
    return nome, f


def _scrivi_archivio(t: dict, username: str, zbuf) -> str:
    from . import team_chat, team_fatture, team_schede, team_tavoli  # noqa: F401
    tid = t["id"]
    usati: set[str] = set()

    def unico(percorso: str) -> str:
        """Due file con lo stesso nome nello ZIP si sovrascrivono quando si apre: il secondo diventa «(2)»."""
        base, punto, est = percorso.rpartition(".")
        n, nuovo = 1, percorso
        while nuovo.lower() in usati:
            n += 1
            nuovo = f"{base} ({n}).{est}" if punto else f"{percorso} ({n})"
        usati.add(nuovo.lower())
        return nuovo
    leggimi = [f"Team {t['nome']} · esportato il {_oggi().strftime('%d/%m/%Y')} da {team.nome_di(username)}", "",
               "Schede/: un Excel per ogni scheda dei moduli (foto e firme restano nell'app).",
               "Documenti/: i PDF dei preventivi, delle fatture e delle note di credito.",
               "Fattura elettronica/: i file XML delle fatture emesse, da caricare nel vostro programma.",
               "Tavoli/: i verbali dei Tavoli a cui hai partecipato.", "Chat/: le chat che puoi leggere (non le chat private degli altri).", ""]
    saltati = []
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as z:
        for m in t["moduli"]:  # ognuno esporta quello che vede nell'app, al suo livello
            liv = team.livello(t, username, m)
            if m == "fatture" or m not in team_catalogo.MODULI or liv == "niente":
                continue
            for sid, s in team_catalogo.MODULI[m].get("schede", {}).items():
                righe = team_schede._leggi(tid, m, sid)["righe"]
                if righe:
                    z.writestr(unico(f"Schede/{_nome(team_catalogo.MODULI[m]['nome'])} - {_nome(s['nome'])}.xlsx"), _excel(t, m, sid, righe, liv, username))
        if team.livello(t, username, "fatture") == "gestisce":
            for d in team_fatture._leggi(tid)["documenti"]:
                if d["stato"] == "storico":
                    continue
                try:
                    z.writestr(unico(f"Documenti/{team_fatture._nome_file(t, d, 'pdf')}"), team_fatture.crea_pdf(t, d))
                except Exception as exc:  # noqa: BLE001 - un documento rotto non ferma l'esportazione
                    saltati.append(f"PDF di {team_fatture.numero_leggibile(d)}: {exc}")
                if d["tipo"] in ("fattura", "nota") and d["stato"] != "bozza":
                    if perche := team_fatture.senza_xml(t, d):  # spese mediche a un privato, scartate: quel file non si deve mandare
                        saltati.append(f"XML di {team_fatture.numero_leggibile(d)}: {perche}")
                        continue
                    try:
                        nome, dati = team_fatture.crea_xml(t, d)
                        z.writestr(unico(f"Fattura elettronica/{nome}"), dati)
                    except Exception as exc:  # noqa: BLE001
                        saltati.append(f"XML di {team_fatture.numero_leggibile(d)}: {exc}")
        for v in team_tavoli._leggi(tid)["tavoli"]:
            if username not in v["partecipanti"]:
                continue  # come nell'app: i Tavoli li vede chi c'era
            try:
                z.writestr(unico(f"Tavoli/{v['creato'][:10]} {_nome(v['obiettivo'])}.txt"), team_tavoli.verbale(username, v["id"]))
            except ValueError:
                continue
        indice = team_chat._indice(tid)
        for c in indice.get("conversazioni", {}).values():
            if not team_chat._puo_leggere(t, c, username):
                continue
            nome = team_chat._vista_conv(t, c, username, 0, False)["nome"]
            righe = []
            for mese in c.get("mesi", []):
                for msg in team_chat._messaggi(tid, c["id"], mese)["messaggi"]:
                    if msg.get("cancellato") or (msg.get("privato_per") and msg["privato_per"] != username):
                        continue
                    autore = "Jack" if msg["autore"] == team_chat.JACK else team.nome_di(msg["autore"])
                    righe.append(f"[{msg['quando'][:16].replace('T', ' ')}] {autore}: {msg['testo']}"
                                 + (" (foto)" if msg.get("file") else ""))
            if righe:
                z.writestr(unico(f"Chat/{_nome(nome)}.txt"), "\n".join(righe) + "\n")
        if saltati:
            leggimi += ["Non esportati (da controllare nell'app):"] + [f"- {x}" for x in saltati]
        z.writestr("LEGGIMI.txt", "\n".join(leggimi) + "\n")
    return f"Jack Team {_nome(t['nome'], 40)} {_oggi().isoformat()}.zip"
