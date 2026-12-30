"""Preventivi e fatture di Jack Team: documenti, conti, PDF col logo, file per la fattura elettronica (FatturaPA
1.2.2, FPR12), pagina del preventivo per il cliente, QR del bonifico, incassi e solleciti proposti.

Regole di mestiere (Italia):
- numerazione per anno: le fatture e le note di credito insieme, i preventivi a parte. Il numero della fattura si
  da' quando la si emette, mai prima: cosi' cancellare una bozza non lascia buchi. Una fattura emessa non si
  cancella: si fa una nota di credito.
- IVA per riga (22, 10, 5, 4 o 0 con la «natura» dell'esenzione). Regime forfettario: niente IVA (natura N2.2)
  con la sua dicitura, e niente ritenuta.
- bollo virtuale da 2 euro se le righe senza IVA superano 77,47 euro (lo si puo' addebitare al cliente).
- ritenuta d'acconto (di solito 20% per i professionisti) sottratta da quanto il cliente paga.
- il file XML si scarica e si carica nel programma per lo SDI (fase 1); l'invio diretto arrivera' con un
  intermediario.

Chi puo': «gestisce» il modulo fatture fa tutto; chi «usa» (un dipendente a cui il titolare l'ha aperto) prepara
e manda preventivi, ma non vede ne' tocca le fatture e gli incassi.

Tutto sta in un archivio JSON del Team (come le schede), con la stessa serratura.

REGOLA: la serratura vale dentro UN SOLO processo (render.yaml: un solo uvicorn, senza --workers). Con due copie del
server accese insieme due persone potrebbero sovrascriversi, anche sui numeri di fattura: prima di accenderne due,
documenti e numerazione vanno spostati in tabelle vere del database (numero protetto dal database). L'archivio si
riscrive intero a ogni salvataggio: per questo chi non cambia niente non lo riscrive (vedi modifica e link_cliente).
"""
from __future__ import annotations

import copy
import hashlib
import html
import io
import math
import json
import re
import secrets
import unicodedata
import uuid
import zipfile
import zlib
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from xml.etree import ElementTree as ET

from . import argini, media, team, team_mestieri, team_schede, ufficio
from .lingue import di as lingua_di
from .lingue import tr

MODULO, ARCHIVIO = "fatture", "documenti"
TIPI = {"preventivo": "Preventivo", "fattura": "Fattura", "nota": "Nota di credito"}
ALIQUOTE = (22, 10, 5, 4, 0)
NATURE = {
    "N1": "Escluse ex art. 15 DPR 633/72",
    "N2.1": "Non soggette ad IVA ai sensi degli artt. da 7 a 7-septies del DPR 633/72",
    "N2.2": "Non soggette - altri casi",
    "N3.1": "Non imponibili - esportazioni",
    "N3.2": "Non imponibili - cessioni intracomunitarie",
    "N3.3": "Non imponibili - cessioni verso San Marino",
    "N3.5": "Non imponibili - a seguito di dichiarazioni d'intento",
    "N4": "Esenti",
    "N5": "Regime del margine / IVA non esposta in fattura",
    "N6.1": "Inversione contabile - cessione di rottami e altri materiali di recupero",
    "N6.3": "Inversione contabile - subappalto nel settore edile",
    "N6.7": "Inversione contabile - prestazioni comparto edile e settori connessi",
    "N7": "IVA assolta in altro stato UE",
}
FRASE_FORFETTARIO = ("Operazione in franchigia da IVA ai sensi dell'art. 1, commi 54-89, L. 190/2014. "
                     "Operazione non soggetta a ritenuta alla fonte a titolo d'acconto ai sensi dell'art. 1, comma 67, L. 190/2014.")
SOGLIA_BOLLO, BOLLO = 77.47, 2.00
# Casse previdenziali (FatturaPA, DatiCassaPrevidenziale): codice -> nome e contributo di solito chiesto al cliente.
CASSE = {"TC22": ("Rivalsa INPS", 4), "TC01": ("Cassa forense", 4), "TC02": ("Cassa dottori commercialisti", 4),
         "TC03": ("Cassa geometri", 5), "TC04": ("Inarcassa", 4), "TC21": ("ENPAP", 2), "TC17": ("EPPI", 5)}
# Causali della ritenuta (quelle del modello 770): A professionisti, B diritti d'autore, Q agenti monomandatari,
# R agenti plurimandatari.
CAUSALI_RITENUTA = ("A", "B", "Q", "R", "W")  # W: appalti pagati dal condominio (4%)
GIORNI_SOLLECITO = 15
GIORNI_PREVENTIVO_FERMO = 7
MAX_DOCUMENTI = 20000


def _adesso() -> datetime:
    return datetime.now(timezone.utc)


def _oggi() -> date:
    # La data italiana: il server gira in UTC, e tra mezzanotte e le 2 (e a Capodanno) date.today() era ieri.
    return datetime.now(ZoneInfo("Europe/Rome")).date()


def _soldi(x) -> float:
    return round(float(x or 0) + 1e-9, 2)


def euro(x) -> str:
    """1234.5 -> «1.234,50 €»"""
    testo = f"{_soldi(x):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return testo + " €"


# --- archivio ---------------------------------------------------------------------------------------------------
def _leggi(tid: str) -> dict:
    dati = team_schede._leggi(tid, MODULO, ARCHIVIO)
    dati.setdefault("documenti", [])
    dati.setdefault("numeri", {})
    dati.setdefault("registro", [])
    return dati


def _scrivi(tid: str, dati: dict) -> None:
    team_schede._scrivi(tid, MODULO, ARCHIVIO, dati)


def _permesso(username: str, minimo: str = "usa") -> tuple[dict, str]:
    t = team.di(username)
    if not t:
        raise ValueError("Non sei in un Team.")
    liv = team.livello(t, username, MODULO)
    if team.LIVELLI.index(liv) < team.LIVELLI.index(minimo):
        raise ValueError("Preventivi e fatture non sono tra i tuoi moduli." if liv == "niente"
                         else "Le fatture le fa chi gestisce il Team.")
    return t, liv


def _serve_attivo(t: dict) -> None:
    """Finita la prova (o fermo il pagamento) i documenti si leggono e si scaricano, ma non ne escono di nuovi."""
    if not team.attivo(t):
        raise ValueError("Il Team è fermo: chi si occupa del pagamento può farlo ripartire.")


def _puo_vedere(doc: dict, liv: str) -> bool:
    return liv == "gestisce" or doc["tipo"] == "preventivo"


def _annota(dati: dict, username: str, cosa: str, did: str = "") -> None:
    dati["registro"].append({"quando": _adesso().isoformat(timespec="seconds"), "chi": username, "cosa": cosa[:200], "doc": did})
    del dati["registro"][:-2000]


# --- conti ------------------------------------------------------------------------------------------------------
_FERMI = ("emessa", "accettato", "fatturato")


def _conti(doc: dict) -> int:
    """Con quale conto si fanno cassa e ritenuta. 2: le spese anticipate (N1, art. 15) restano fuori. 1: il conto di
    prima, per i documenti gia' usciti cosi': il file e' gia' allo SDI, e rifatto deve tornare uguale."""
    return doc.get("conti") or (1 if doc.get("stato") in _FERMI else 2)


def _regime(t: dict, doc: dict) -> str:
    """Il regime in cui sono nate le righe del documento; senza righe, o se non era segnato (documenti vecchi), quello di oggi."""
    oggi = (t.get("azienda") or {}).get("regime", "ordinario")
    return (doc.get("regime") if doc.get("righe") else "") or oggi


def regime_cambiato(t: dict, doc: dict) -> str:
    """Il regime di oggi, se il documento si puo' ancora cambiare ed e' nato nell'altro. Una nota segue la sua fattura."""
    aperto = doc.get("stato") == "bozza" or (doc["tipo"] == "preventivo" and doc.get("stato") not in ("accettato", "fatturato"))
    oggi = (t.get("azienda") or {}).get("regime", "ordinario")
    return oggi if aperto and not doc.get("rif_fattura") and _regime(t, doc) != oggi else ""


def avviso_regime(t: dict, doc: dict) -> str:
    return f"Questo documento è nato in regime {_regime(t, doc)}: controlla l'IVA delle righe." if regime_cambiato(t, doc) else ""


def _bollo_reso(doc: dict, da_pagare: float) -> float | None:
    """Il bollo messo in conto al cliente si rende una volta sola, con la nota che chiude la fattura: reso a ogni nota,
    l'ultima superava quello che restava. None: non e' una nota con questi dati (decide il documento)."""
    rif = doc.get("rif_fattura") or {}
    if doc.get("tipo") != "nota" or "resta" not in rif:
        return None
    b = float(rif.get("bollo") or 0)
    return b if b and abs(float(rif["resta"]) - da_pagare - b) <= 0.005 else 0.0


def totali(doc: dict, regime: str = "ordinario") -> dict:
    """Imponibile, IVA per aliquota, bollo, ritenuta, totale del documento e quanto il cliente paga davvero.
    Le fatture emesse tengono il regime di quando sono uscite: se poi il Team cambia regime, non cambiano."""
    regime = doc.get("regime") or regime
    vecchi = _conti(doc) == 1
    riepilogo: dict[tuple, dict] = {}
    righe = []
    for r in doc.get("righe", []):
        q = float(r.get("quantita") or 0)
        prezzo = float(r.get("prezzo") or 0)
        sconto = float(r.get("sconto") or 0)
        importo = _soldi(q * prezzo * (1 - sconto / 100))
        aliquota = 0 if regime == "forfettario" else int(r.get("iva", 22))
        natura = (r.get("natura") or "N2.2") if aliquota == 0 else ""
        if regime == "forfettario" and (natura != "N1" or vecchi):  # le spese anticipate restano N1 anche in forfettario
            natura = "N2.2"
        chiave = (aliquota, natura)
        voce = riepilogo.setdefault(chiave, {"aliquota": aliquota, "natura": natura, "imponibile": 0.0, "imposta": 0.0})
        voce["imponibile"] = _soldi(voce["imponibile"] + importo)
        righe.append({**r, "importo": importo, "iva": aliquota, "natura": natura})
    imponibile_righe = _soldi(sum(r["importo"] for r in righe))
    # Le spese anticipate in nome e per conto del cliente (N1, art. 15) non sono compensi: niente cassa, niente ritenuta.
    prestazioni = righe if vecchi else [r for r in righe if r["natura"] != "N1"]
    compensi = _soldi(sum(r["importo"] for r in prestazioni))
    cassa = doc.get("cassa") or {}
    contributo, cassa_iva, cassa_natura = 0.0, 0, ""
    if cassa.get("aliquota") and cassa.get("tipo") in CASSE:
        # Il contributo integrativo va nell'imponibile con l'IVA delle prestazioni (in forfettario senza IVA, N2.2).
        contributo = _soldi(compensi * float(cassa["aliquota"]) / 100)
        if regime == "forfettario":
            cassa_iva, cassa_natura = 0, "N2.2"
        else:
            cassa_iva = max((r["iva"] for r in prestazioni), default=22)
            cassa_natura = "" if cassa_iva else next((r["natura"] for r in prestazioni if r["iva"] == 0), "N2.2")
        if contributo:
            voce = riepilogo.setdefault((cassa_iva, cassa_natura), {"aliquota": cassa_iva, "natura": cassa_natura,
                                                                      "imponibile": 0.0, "imposta": 0.0})
            voce["imponibile"] = _soldi(voce["imponibile"] + contributo)
    for voce in riepilogo.values():
        voce["imposta"] = _soldi(voce["imponibile"] * voce["aliquota"] / 100)
    imponibile = _soldi(sum(v["imponibile"] for v in riepilogo.values()))
    iva = _soldi(sum(v["imposta"] for v in riepilogo.values()))
    senza_iva = _soldi(sum(v["imponibile"] for v in riepilogo.values() if v["aliquota"] == 0 and v["natura"] not in ("N6.1", "N6.3", "N6.7", "N3.1", "N3.2", "N3.3")))
    bollo = BOLLO if senza_iva > SOGLIA_BOLLO and doc.get("bollo", True) is not False else 0.0
    bollo_al_cliente = bollo if doc.get("bollo_al_cliente", True) else 0.0
    rit = doc.get("ritenuta") or {}
    ritenuta = 0.0
    if rit.get("aliquota") and regime != "forfettario":
        # Sui compensi (e sulla rivalsa INPS, che ne fa parte), non sul contributo delle casse professionali.
        base_rit = compensi + (contributo if cassa.get("tipo") == "TC22" else 0)
        ritenuta = _soldi(base_rit * float(rit.get("base", 100)) / 100 * float(rit["aliquota"]) / 100)
    reso = _bollo_reso(doc, _soldi(max(0.0, imponibile + iva - ritenuta)))
    if reso is not None:
        bollo_al_cliente = reso
    totale = _soldi(imponibile + iva + bollo_al_cliente)
    pagato = _soldi(sum(float(p.get("importo") or 0) for p in doc.get("pagamenti", [])))
    stornato = _soldi(sum(float(n.get("importo") or 0) for n in doc.get("note_credito", [])))
    da_pagare = _soldi(max(0.0, totale - ritenuta - stornato))
    return {"righe": righe, "riepilogo": sorted(riepilogo.values(), key=lambda v: (-v["aliquota"], v["natura"])),
            "imponibile": imponibile, "iva": iva, "bollo": bollo, "bollo_al_cliente": bollo_al_cliente,
            "ritenuta": ritenuta, "totale": totale, "stornato": stornato, "da_pagare": da_pagare, "pagato": pagato,
            "contributo": contributo, "imponibile_righe": imponibile_righe, "compensi": compensi, "cassa_iva": cassa_iva, "cassa_natura": cassa_natura,
            "resta": _soldi(max(0.0, da_pagare - pagato))}


def stato_attuale(doc: dict, regime: str = "ordinario", oggi: date | None = None) -> str:
    """Lo stato da mostrare: quello salvato, piu' quello che si calcola (pagata, in parte, scaduta)."""
    oggi = oggi or _oggi()
    s = doc.get("stato", "bozza")
    if doc["tipo"] == "fattura" and s == "emessa" and doc.get("stornata_da"):
        return "stornata"
    if doc["tipo"] == "fattura" and s == "emessa":
        t = totali(doc, regime)
        if t["stornato"] and t["da_pagare"] <= 0:
            return "stornata"
        if t["pagato"] >= t["da_pagare"] > 0:
            return "pagata"
        if doc.get("scadenza") and date.fromisoformat(doc["scadenza"]) < oggi:
            return "scaduta"
        if t["pagato"] > 0:
            return "in parte"
    if doc["tipo"] == "preventivo" and s == "mandato" and doc.get("valido_fino"):
        if date.fromisoformat(doc["valido_fino"]) < oggi:
            return "scaduto"
    return s


NOMI_STATI = {"bozza": "Bozza", "mandato": "Mandato", "accettato": "Accettato", "rifiutato": "Rifiutato",
              "fatturato": "Fatturato", "scaduto": "Scaduto", "emessa": "Emessa", "pagata": "Pagata",
              "in parte": "Pagata in parte", "scaduta": "Scaduta", "storico": "Archivio",
              "stornata": "Stornata", "scartata": "Scartata dallo SDI"}


# --- dati del documento -----------------------------------------------------------------------------------------
_CAMPI_CLIENTE = ("id", "nome", "piva", "cf", "indirizzo", "cap", "comune", "provincia", "nazione", "sdi", "pec", "email", "telefono")


_VIA_CAP_COMUNE = re.compile(r"^(.*?)[,\s]+(\d{5})\s+([^,(]+?)\s*(?:\(?([A-Za-z]{2})\)?)?\s*$")


def _dividi_indirizzo(indirizzo: str) -> dict:
    """«Via Roma 1, 00100 Roma (RM)» -> via, CAP, comune, provincia (se si riconoscono)."""
    m = _VIA_CAP_COMUNE.search(" ".join((indirizzo or "")[:400].split()))
    if not m:
        return {"indirizzo": indirizzo or ""}
    return {"indirizzo": m.group(1).strip(" ,"), "cap": m.group(2), "comune": m.group(3).strip(),
            "provincia": (m.group(4) or "").upper()}



# I Paesi come si scrivono nella scheda Clienti: per nome in italiano (qualcuno anche in inglese) o con la sigla di due lettere.
PAESI = {"IT": "Italia Italy", "AL": "Albania", "AD": "Andorra", "AR": "Argentina", "AU": "Australia", "AT": "Austria", "BE": "Belgio Belgium",
         "BA": "Bosnia Bosnia-Erzegovina", "BR": "Brasile Brazil", "BG": "Bulgaria", "CA": "Canada", "CN": "Cina China", "CY": "Cipro Cyprus",
         "HR": "Croazia Croatia", "DK": "Danimarca Denmark", "AE": "Emirati_Arabi_Uniti Emirati", "EG": "Egitto Egypt", "EE": "Estonia",
         "FI": "Finlandia Finland", "FR": "Francia France", "DE": "Germania Germany Deutschland", "JP": "Giappone Japan", "GR": "Grecia Greece EL",
         "IN": "India", "IE": "Irlanda Ireland", "IS": "Islanda Iceland", "IL": "Israele Israel", "LV": "Lettonia Latvia", "LI": "Liechtenstein",
         "LT": "Lituania Lithuania", "LU": "Lussemburgo Luxembourg", "MK": "Macedonia_del_Nord Macedonia", "MT": "Malta", "MA": "Marocco Morocco",
         "MX": "Messico Mexico", "MD": "Moldavia Moldova", "MC": "Monaco Principato_di_Monaco", "ME": "Montenegro", "NO": "Norvegia Norway",
         "NZ": "Nuova_Zelanda New_Zealand", "NL": "Paesi_Bassi Olanda Netherlands", "PL": "Polonia Poland", "PT": "Portogallo Portugal",
         "GB": "Regno_Unito Gran_Bretagna Inghilterra United_Kingdom UK", "CZ": "Repubblica_Ceca Cechia", "RO": "Romania", "RU": "Russia",
         "SM": "San_Marino", "RS": "Serbia", "SK": "Slovacchia Slovakia", "SI": "Slovenia", "ES": "Spagna Spain", "ZA": "Sudafrica",
         "US": "Stati_Uniti Stati_Uniti_d'America USA United_States", "SE": "Svezia Sweden", "CH": "Svizzera Switzerland", "TN": "Tunisia",
         "TR": "Turchia Turkey", "UA": "Ucraina Ukraine", "HU": "Ungheria Hungary", "VA": "Vaticano Città_del_Vaticano"}
CODICE_SAN_MARINO = "2R4GTO8"  # uno solo per tutte le aziende di San Marino: e' quello del loro ufficio tributario
_SIGLE = {nome.replace("_", " ").casefold(): sigla for sigla, nomi in PAESI.items() for nome in nomi.split()}


def _nazione(paese) -> str:
    """«Germania», «germany», «de» -> DE. Vuoto = Italia. Una sigla di due lettere fuori elenco resta com'e'; un nome che
    non si capisce diventa «?», e prima di emettere si chiede (vedi controlla)."""
    nome = " ".join(str(paese or "").split()).strip(".").casefold()
    return "IT" if not nome else _SIGLE.get(nome) or (nome.upper() if re.fullmatch(r"[a-z]{2}", nome) else "?")


def _cliente_in_ordine(c: dict) -> dict:
    """Partita IVA, codice fiscale e provincia come li vuole la fattura elettronica: in maiuscolo e senza spazi. La
    provincia scritta per esteso resta com'e': le prime due lettere di «Roma» sarebbero Rovigo."""
    c = {**c, "nazione": _nazione(c.get("nazione"))}
    for k in ("piva", "cf", "provincia"):
        if c.get(k):
            c[k] = re.sub(r"\s", "", str(c[k])).upper()
    if c.get("piva") and c["nazione"] == "IT":
        c["piva"] = c["piva"].removeprefix("IT")
    if re.fullmatch(r"\([A-Z]{2}\)", c.get("provincia") or ""):
        c["provincia"] = c["provincia"][1:3]
    return c


def cliente_da_scheda(t: dict, cid: str) -> dict:
    """I dati del cliente presi dalla scheda Clienti (si copiano nel documento: se poi cambiano, il documento resta)."""
    for r in team_schede._leggi(t["id"], "clienti", "clienti")["righe"]:
        if r["id"] == cid:
            v = r["valori"]
            c = {"id": cid, "nome": v.get("nome", ""), "piva": v.get("piva", ""), "cf": v.get("cf", ""),
                 "indirizzo": v.get("indirizzo", ""), "cap": v.get("cap", ""), "comune": v.get("comune", ""),
                 "provincia": v.get("provincia", ""), "email": v.get("email", ""), "telefono": v.get("telefono", ""),
                 "nazione": v.get("paese", "")}
            sdi = (v.get("sdi") or "").strip()
            if "@" in sdi:
                c["pec"] = sdi
            else:
                c["sdi"] = sdi.upper()
            if not c["cap"]:
                c.update({k: x for k, x in _dividi_indirizzo(c["indirizzo"]).items() if x})
            return _cliente_in_ordine(c)
    raise ValueError("Cliente non trovato nella scheda Clienti.")


def _pulisci_righe(righe) -> list[dict]:
    pulite = []
    for r in (righe or [])[:200]:
        descrizione = " ".join(str(r.get("descrizione") or "").split())[:1000]
        if not descrizione:
            continue
        try:
            q = float(str(r.get("quantita", 1)).replace(",", ".") or 1)
            prezzo = float(str(r.get("prezzo", 0)).replace(",", ".") or 0)
            sconto = float(str(r.get("sconto", 0) or 0).replace(",", "."))
            iva = int(float(str(r.get("iva", 22)).replace(",", ".")))
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"Riga «{descrizione[:40]}»: quantità, prezzo, sconto e IVA sono numeri.") from exc
        if not all(math.isfinite(x) and abs(x) < 1e9 for x in (q, prezzo, sconto)):
            raise ValueError(f"Riga «{descrizione[:40]}»: quantità, prezzo, sconto e IVA sono numeri.")
        if iva not in ALIQUOTE:
            raise ValueError(f"Riga «{descrizione[:40]}»: l'IVA può essere {', '.join(map(str, ALIQUOTE))}.")
        if not 0 <= sconto <= 100:
            raise ValueError("Lo sconto va da 0 a 100.")
        natura = str(r.get("natura") or "")
        if iva == 0 and natura not in NATURE:
            natura = "N2.2"
        pulite.append({"descrizione": descrizione, "quantita": round(q, 4), "unita": str(r.get("unita") or "")[:10],
                       "prezzo": round(prezzo, 4), "sconto": round(sconto, 2), "iva": iva,
                       "natura": natura if iva == 0 else ""})
    return pulite


_SOCIETA = re.compile(r"\b(?:s\.? ?r\.? ?l\.?(?: ?s\.?)?|s\. ?p\. ?a|s\.? ?n\.? ?c|s\.? ?a\.? ?s|s\.? ?a\.? ?p\.? ?a|societ[aà]|cooperativa|coop)(?!\w)", re.I)


def tipo_ritenuta(azienda: dict) -> str:
    """RT01 per le persone fisiche, RT02 per le societa'. Lo dice il codice fiscale di chi emette (16 caratteri una
    persona, 11 cifre una societa'); solo se manca si guarda la ragione sociale (srl, snc...; «spa» senza punti no: puo' essere un centro benessere)."""
    cf = re.sub(r"\s", "", str(azienda.get("cf") or ""))
    if cf:
        return "RT02" if re.fullmatch(r"\d{11}", cf) else "RT01"
    return "RT02" if _SOCIETA.search(str(azienda.get("ragione_sociale") or "")) else "RT01"


def _iva_di_adesso(t: dict, doc: dict) -> None:
    """Il Team ha cambiato regime dopo aver scritto il documento: le righe prendono l'IVA di oggi (quella di partenza del
    mestiere), le spese anticipate restano N1. Una bozza di fattura prende anche la data di oggi: col regime nuovo non
    puo' avere un giorno in cui valeva quello vecchio."""
    if not regime_cambiato(t, doc):
        return
    oggi = t["azienda"].get("regime", "ordinario")
    iva, natura = team_mestieri.iva_di_partenza(t.get("settore", ""), oggi)
    for r in doc["righe"]:
        if r.get("natura") != "N1":
            r["iva"], r["natura"] = iva, natura
    doc["regime"] = oggi
    if doc["tipo"] != "preventivo":
        _sposta_data(doc, _oggi().isoformat())


def _sposta_data(doc: dict, nuova: str) -> None:
    """Cambia la data e porta avanti anche la scadenza: se erano 30 giorni per pagare, restano 30."""
    vecchia = doc.get("data")
    if vecchia and doc.get("scadenza") and vecchia < nuova:
        doc["scadenza"] = (date.fromisoformat(doc["scadenza"]) + (date.fromisoformat(nuova) - date.fromisoformat(vecchia))).isoformat()
    doc["data"] = nuova


def _pulisci(doc: dict, entrata: dict, t: dict) -> None:
    if "cliente_id" in entrata and entrata["cliente_id"]:
        doc["cliente"] = cliente_da_scheda(t, str(entrata["cliente_id"]))
    if isinstance(entrata.get("cliente"), dict):
        c = {k: " ".join(str(entrata["cliente"].get(k) or "").split())[:200] for k in _CAMPI_CLIENTE}
        c = _cliente_in_ordine(c)
        c["provincia"] = c["provincia"][:2]
        c["sdi"] = c["sdi"].upper()[:7]
        doc["cliente"] = {**doc.get("cliente", {}), **{k: v for k, v in c.items() if v or k in entrata["cliente"]}}
    if "righe" in entrata:
        doc["righe"] = _pulisci_righe(entrata["righe"])
    for k in ("data", "scadenza", "valido_fino"):
        if k in entrata:
            doc[k] = team_schede._data(entrata[k]) if entrata[k] else ""
    if "note" in entrata:
        doc["note"] = str(entrata["note"] or "").strip()[:2000]
    if "oggetto" in entrata:
        doc["oggetto"] = " ".join(str(entrata["oggetto"] or "").split())[:200]
    if "ritenuta" in entrata:
        rit = entrata["ritenuta"] or {}
        try:
            aliquota = float(str(rit.get("aliquota") or 0).replace(",", ".")) if isinstance(rit, dict) else 0
            base = float(str(rit.get("base") or 100).replace(",", ".")) if isinstance(rit, dict) else 100
        except ValueError as exc:
            raise ValueError("La ritenuta d'acconto è una percentuale, per esempio 20.") from exc
        if not (0 <= aliquota <= 100 and 0 < base <= 100):  # anche NaN e infinito: non passano questi controlli
            raise ValueError("La ritenuta d'acconto è una percentuale, per esempio 20.")
        doc["ritenuta"] = {"aliquota": aliquota, "base": base,
                           "tipo": rit.get("tipo") if rit.get("tipo") in ("RT01", "RT02") else tipo_ritenuta(t["azienda"]),
                           "causale": rit.get("causale") if rit.get("causale") in CAUSALI_RITENUTA else "A"} if aliquota else None
    if "cassa" in entrata:
        cassa = entrata["cassa"] if isinstance(entrata["cassa"], dict) else {}
        tipo = str(cassa.get("tipo") or "")
        try:
            aliquota = float(str(cassa.get("aliquota") if cassa.get("aliquota") is not None else CASSE.get(tipo, ("", 0))[1]).replace(",", "."))
        except ValueError as exc:
            raise ValueError("Il contributo della cassa è una percentuale, per esempio 4.") from exc
        if tipo and (tipo not in CASSE or not 0 < aliquota <= 20):
            raise ValueError("Il contributo della cassa è una percentuale, per esempio 4.")
        doc["cassa"] = {"tipo": tipo, "aliquota": aliquota} if tipo else None
    for k in ("bollo", "bollo_al_cliente"):
        if k in entrata:
            doc[k] = bool(entrata[k])
    if entrata.get("iva_di_adesso"):
        _iva_di_adesso(t, doc)


def _prossimo_numero(dati: dict, tipo: str, anno: int) -> int:
    serie = "preventivo" if tipo == "preventivo" else "fattura"  # fatture e note di credito insieme
    numeri = dati["numeri"].setdefault(str(anno), {})
    numeri[serie] = int(numeri.get(serie, 0)) + 1
    return numeri[serie]


def imposta_numerazione(username: str, ultimo, anno: int | None = None) -> dict:
    """Passati a Jack a meta' anno: l'ultimo numero di fattura gia' usato fuori da Jack. La prossima prende il
    successivo. Non si torna mai indietro rispetto a quelle gia' emesse con Jack (i numeri non si ripetono)."""
    t, liv = _permesso(username, "gestisce")
    anno = int(anno or _oggi().year)
    try:
        ultimo = int(str(ultimo).strip())
    except ValueError as exc:
        raise ValueError("Scrivi il numero dell'ultima fattura, per esempio 37.") from exc
    if not 0 <= ultimo <= 999999:
        raise ValueError("Scrivi il numero dell'ultima fattura, per esempio 37.")
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        numeri = dati["numeri"].setdefault(str(anno), {})
        con_jack = max((int(d.get("numero") or 0) for d in dati["documenti"] if d["tipo"] in ("fattura", "nota")
                        and d.get("anno") == anno and not d.get("numero_esterno") and d["stato"] != "bozza"), default=0)
        if ultimo < con_jack:
            raise ValueError(f"Con Jack nel {anno} sei già arrivato alla fattura {con_jack}: la numerazione non torna indietro.")
        numeri["fattura"] = ultimo
        _annota(dati, username, f"ha fatto ripartire le fatture del {anno} dalla {ultimo + 1}")
        _scrivi(t["id"], dati)
    return {"anno": anno, "prossimo": ultimo + 1}


def numero_leggibile(doc: dict) -> str:
    if doc.get("numero_esterno"):  # importata dallo storico: il numero che aveva
        return str(doc["numero_esterno"])
    return f"{doc['numero']}/{doc['anno']}" if doc.get("numero") else "bozza"


def numero_progressivo(numero, anno) -> int:
    """Da un numero scritto a mano («7», «7/2026», «2026/7», «FT 7», «7/A») il progressivo: 7. 0 se non si capisce."""
    gruppi = re.findall(r"\d+", str(numero or ""))
    anni = {str(anno or ""), str(anno or "")[-2:]}
    utili = [g for g in gruppi if g not in anni] or gruppi[:1]
    return int(utili[0]) if utili and len(utili[0]) <= 7 else 0


def progressivo_file(doc: dict) -> str:
    """Il progressivo nel nome del file per lo SDI: 5 caratteri, unico per anno e numero (in base 36), cosi' la
    fattura 1 del 2025 e la 1 del 2026 non hanno mai lo stesso nome. Rimandata dopo uno scarto: nome nuovo (lo SDI
    scarta un file con un nome gia' ricevuto): ogni invio in piu' sta 10 milioni piu' avanti (i numeri normali
    arrivano a 10 milioni, 36^5 a circa 60), fino al sesto invio."""
    n = (int(doc.get("anno") or 0) % 100) * 100000 + int(doc.get("numero") or 0)
    n += 10_000_000 * min(max(int(doc.get("invii") or 1), 1) - 1, 5)
    cifre = ""
    while n:
        n, r = divmod(n, 36)
        cifre = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"[r] + cifre
    return cifre.rjust(5, "0")[-5:]


# --- operazioni -------------------------------------------------------------------------------------------------
def crea(username: str, tipo: str, entrata: dict) -> dict:
    t, liv = _permesso(username)
    if tipo not in TIPI:
        raise ValueError("Tipo di documento sconosciuto.")
    if tipo != "preventivo" and liv != "gestisce":
        raise ValueError("Le fatture le fa chi gestisce il Team.")
    _serve_attivo(t)
    oggi = _oggi()
    doc = {"id": uuid.uuid4().hex[:12], "tipo": tipo, "stato": "bozza", "numero": 0, "anno": oggi.year,
           "data": oggi.isoformat(), "cliente": {}, "righe": [], "pagamenti": [], "note": "", "oggetto": "",
           "creato": _adesso().isoformat(timespec="seconds"), "creato_da": username, "solleciti": [], "conti": 2,
           "regime": t["azienda"].get("regime", "ordinario")}  # quello in cui nascono le righe: vedi regime_cambiato
    if tipo == "preventivo":
        doc["valido_fino"] = (oggi + timedelta(days=30)).isoformat()
    else:
        doc["scadenza"] = (oggi + timedelta(days=30)).isoformat()
    _pulisci(doc, entrata, t)
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        if len(dati["documenti"]) >= MAX_DOCUMENTI:
            raise ValueError("Archivio dei documenti pieno.")
        if tipo == "preventivo":  # i preventivi hanno il numero subito: si mandano spesso appena fatti
            doc["numero"] = _prossimo_numero(dati, tipo, oggi.year)
        dati["documenti"].append(doc)
        _annota(dati, username, f"ha creato {TIPI[tipo].lower()} {numero_leggibile(doc)}", doc["id"])
        _scrivi(t["id"], dati)
    return vista(t, doc, liv)


def _trova(dati: dict, did: str, liv: str) -> dict:
    doc = next((d for d in dati["documenti"] if d["id"] == did), None)
    if not doc or not _puo_vedere(doc, liv):
        raise ValueError("Documento non trovato.")
    return doc


def modifica(username: str, did: str, entrata: dict) -> dict:
    t, liv = _permesso(username)
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        doc = _trova(dati, did, liv)
        if doc["stato"] != "scartata":
            # A Team fermo si legge e si scarica: un vecchio preventivo non si rimaneggia per riusarlo. Una fattura
            # scartata dallo SDI invece si puo' correggere comunque (i 5 giorni per rimandarla corrono lo stesso);
            # per rimandarla serve poi il Team attivo, vedi rimanda.
            _serve_attivo(t)
        if doc["tipo"] != "preventivo" and doc["stato"] not in ("bozza", "scartata"):
            raise ValueError("Una fattura emessa non si cambia: fai una nota di credito.")
        if doc["tipo"] == "preventivo" and doc["stato"] in ("accettato", "fatturato"):
            raise ValueError("Questo preventivo è già stato accettato: fanne uno nuovo.")
        nuovo = copy.deepcopy(doc)  # su una copia: se un campo e' sbagliato, l'archivio resta com'era
        if nuovo.get("regime") and not nuovo.get("righe") and not nuovo.get("rif_fattura"):
            nuovo["regime"] = _regime(t, nuovo)  # ancora vuoto: le righe nascono adesso
        _pulisci(nuovo, entrata, t)
        if doc["stato"] == "scartata":  # si rimanda con lo stesso numero e la stessa data
            nuovo.update({k: doc.get(k) for k in ("data", "anno", "numero")})
        if nuovo == doc:
            # Niente di cambiato (la pagina salva prima di ogni azione: PDF, link, emetti...): l'archivio, che si
            # riscrive intero, non si rimanda al database.
            return vista(t, doc, liv)
        nuovo["modificato"] = _adesso().isoformat(timespec="seconds")
        if doc["tipo"] == "preventivo" and doc["stato"] == "mandato" and impronta_preventivo(t, nuovo) != impronta_preventivo(t, doc):
            # Gia' mandato: il link resta lo stesso e mostra la versione nuova; chi aveva aperto quella vecchia non
            # puo' piu' accettarla (vedi accetta_pubblico).
            _annota(dati, username, f"ha cambiato il preventivo {numero_leggibile(doc)} dopo averlo mandato", did)
        dati["documenti"][dati["documenti"].index(doc)] = doc = nuovo
        _scrivi(t["id"], dati)
    return vista(t, doc, liv)


def elimina(username: str, did: str) -> None:
    t, liv = _permesso(username)
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        doc = _trova(dati, did, liv)
        if doc["tipo"] != "preventivo" and doc["stato"] != "bozza":
            raise ValueError("Una fattura emessa non si cancella: fai una nota di credito.")
        if doc["tipo"] == "preventivo" and (doc["stato"] == "fatturato" or (doc["stato"] == "accettato" and liv != "gestisce")):
            raise ValueError("Questo preventivo è già accettato: lo cancella solo chi gestisce i preventivi, se non è fatturato.")
        dati["documenti"].remove(doc)
        _annota(dati, username, f"ha eliminato {TIPI[doc['tipo']].lower()} {numero_leggibile(doc)}", did)
        _scrivi(t["id"], dati)


def controlla(t: dict, doc: dict) -> list[str]:
    """Cosa manca per emettere (fattura elettronica compresa). Lista vuota = tutto a posto."""
    a, c = t.get("azienda", {}), _cliente_in_ordine(doc.get("cliente", {}))
    italiano = c["nazione"] == "IT"
    manca = []
    if not doc.get("righe"):
        manca.append("almeno una riga")
    if not a.get("piva"):
        manca.append("la vostra partita IVA (Impostazioni › Dati dell'azienda)")
    for k, nome in (("indirizzo", "il vostro indirizzo"), ("cap", "il vostro CAP"), ("comune", "il vostro comune")):
        if not a.get(k):
            manca.append(f"{nome} (Impostazioni › Dati dell'azienda)")
    if not c.get("nome"):
        manca.append("il nome del cliente")
    if c["nazione"] == "?":
        manca.append("il Paese del cliente scritto per esteso, per esempio Germania (per l'Italia si lascia vuoto)")
    if italiano and not c.get("piva") and not c.get("cf"):  # un privato estero puo' non avere nessuno dei due
        manca.append("la partita IVA o il codice fiscale del cliente")
    if a.get("cap") and not re.fullmatch(r"\d{5}", a["cap"]):
        manca.append("un vostro CAP di 5 cifre (Impostazioni › Dati dell'azienda)")
    if a.get("provincia") and not re.fullmatch(r"[A-Z]{2}", a["provincia"]):
        manca.append("la vostra provincia in 2 lettere, per esempio RM (Impostazioni › Dati dell'azienda)")
    if italiano:
        if c.get("cap") and not re.fullmatch(r"\d{5}", c["cap"]):
            manca.append("un CAP del cliente di 5 cifre")
        if c.get("provincia") and not re.fullmatch(r"[A-Z]{2}", c["provincia"]):
            manca.append("la provincia del cliente in 2 lettere, per esempio MI")
    if doc.get("data") and doc.get("stato") == "bozza" and doc["data"] > _oggi().isoformat():
        manca.append("una data che non sia nel futuro")
    if italiano and c.get("sdi") and not re.fullmatch(r"[A-Z0-9]{7}", c["sdi"]):
        manca.append("un codice destinatario del cliente di 7 caratteri (quelli di 6 sono degli enti pubblici, "
                     "che Jack per ora non fattura)" if len(c["sdi"]) == 6 else "un codice destinatario del cliente di 7 caratteri")
    if c.get("pec") and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", c["pec"]):
        manca.append("una PEC del cliente scritta bene")
    if c.get("piva") and italiano and not team.partita_iva_valida(c["piva"]):
        manca.append("una partita IVA del cliente giusta")
    # Con la partita IVA si guarda solo finche' si puo' correggere: il file di una fattura gia' uscita si scarica lo stesso.
    if c.get("cf") and italiano and (not c.get("piva") or doc.get("stato") in ("bozza", "scartata")) and not team.codice_fiscale_valido(c["cf"]):
        manca.append("un codice fiscale del cliente giusto")
    for k, nome in (("indirizzo", "l'indirizzo del cliente"), ("cap", "il CAP del cliente"), ("comune", "il comune del cliente")):
        if not c.get(k) and (italiano or k != "cap"):  # il CAP estero nel file non c'e'
            manca.append(nome)
    return manca


PAESI_UE = {"AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "EL", "GR", "ES", "FI", "FR", "HR", "HU", "IE", "LT", "LU",
            "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK"}  # senza l'Italia: li' il VIES non dice se esiste


def partita_iva_nel_vies(nazione: str, piva: str) -> bool | None:
    """Il VIES della Commissione europea: True/False, None se non risponde (allora non si blocca niente). Serve per
    i clienti di altri Paesi UE: senza IVA (inversione contabile) la loro partita IVA deve risultare li'."""
    import httpx
    paese = "EL" if nazione == "GR" else nazione
    numero = re.sub(r"[^A-Za-z0-9]", "", piva or "").upper().removeprefix(paese).removeprefix(nazione)
    if not numero:
        return False
    try:
        r = httpx.get(f"https://ec.europa.eu/taxation_customs/vies/rest-api/ms/{paese}/vat/{numero}", timeout=8)
        dati = r.json() if r.status_code == 200 else {}
    except (httpx.HTTPError, ValueError):
        return None
    if dati.get("userError") not in (None, "VALID", "INVALID"):
        return None  # servizio del Paese fermo, troppe richieste...
    return bool(dati.get("isValid")) if "isValid" in dati else None


def emetti(username: str, did: str) -> dict:
    """Bozza -> fattura emessa: riceve il numero, e da li' non si cambia piu'."""
    t, liv = _permesso(username, "gestisce")
    _serve_attivo(t)
    c = _leggi(t["id"])["documenti"]
    c = (next((d for d in c if d["id"] == did), None) or {}).get("cliente") or {}
    c = _cliente_in_ordine(c)
    if c["nazione"] in PAESI_UE and c.get("piva") and partita_iva_nel_vies(c["nazione"], c["piva"]) is False:
        raise ValueError("La partita IVA del cliente non risulta nel VIES (il registro europeo): controllala, o chiedi "
                         "al cliente se è abilitato alle operazioni intracomunitarie.")
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        doc = _trova(dati, did, liv)
        if doc["tipo"] == "preventivo" or doc["stato"] != "bozza":
            raise ValueError("Si emettono solo le fatture in bozza.")
        if avviso := avviso_regime(t, doc):
            raise ValueError(avviso)  # se no usciva senza IVA (o con l'IVA in forfettario) senza che nessuno se ne accorgesse
        doc["cliente"] = _cliente_in_ordine(doc.get("cliente") or {})
        doc.setdefault("conti", 2)
        manca = controlla(t, doc)
        if manca:
            raise ValueError("Per emetterla manca: " + "; ".join(manca) + ".")
        if doc["tipo"] == "nota" and doc.get("rif_fattura"):
            f = next((d for d in dati["documenti"] if d["id"] == doc["rif_fattura"].get("id")), None)
            regime = _regime_fattura(t, f) if f else t["azienda"].get("regime", "ordinario")
            _segui_fattura(t, doc, f)
            if f and totali(doc, regime)["da_pagare"] > totali(f, regime)["da_pagare"] + 0.005:
                raise ValueError(f"La nota supera quello che resta della fattura ({euro(totali(f, regime)['da_pagare'])}): "
                                 "togli o cambia qualche riga.")
        oggi = _oggi()
        # La data: quella della bozza solo se ha senso (non nel futuro, non piu' vecchia di 12 giorni, il tempo per
        # mandarla allo SDI, e non prima dell'ultima emessa: numeri e date devono andare nello stesso ordine).
        serie = ("preventivo",) if doc["tipo"] == "preventivo" else ("fattura", "nota")
        ultima = max((d["data"] for d in dati["documenti"] if d["tipo"] in serie and d.get("numero") and d.get("data")
                      and d["stato"] not in ("bozza", "storico")), default="")
        data = doc.get("data") or oggi.isoformat()
        if data > oggi.isoformat() or data < (oggi - timedelta(days=12)).isoformat() or (ultima and data < ultima):
            data = oggi.isoformat()
        _sposta_data(doc, data)
        doc["anno"] = date.fromisoformat(data).year
        doc["numero"] = _prossimo_numero(dati, doc["tipo"], doc["anno"])
        doc["stato"] = "emessa"
        doc["emessa"] = _adesso().isoformat(timespec="seconds")
        if not doc.get("rif_fattura") or not doc.get("regime"):  # la nota tiene il regime della sua fattura
            doc["regime"] = t["azienda"].get("regime", "ordinario")  # da qui i conti non cambiano piu'
        doc["azienda_emessa"] = copy.deepcopy(t["azienda"])  # ...e nemmeno i dati di chi la emette (XML, PDF, QR)
        doc["progressivo_invio"] = progressivo_file(doc)
        _applica_nota(t, dati, doc)
        if doc.get("da_preventivo"):
            p = next((d for d in dati["documenti"] if d["id"] == doc["da_preventivo"]), None)
            if p:
                p["stato"] = "fatturato"
        _annota(dati, username, f"ha emesso {TIPI[doc['tipo']].lower()} {numero_leggibile(doc)}", did)
        _scrivi(t["id"], dati)
    return vista(t, doc, liv)


def _regime_fattura(t: dict, f: dict) -> str:
    """Il regime in cui e' uscita una fattura. Quelle importate non l'hanno segnato: se c'e' dell'IVA, era ordinario."""
    return f.get("regime") or ("ordinario" if any(r.get("iva") for r in f.get("righe", [])) else t["azienda"].get("regime", "ordinario"))


def _segui_fattura(t: dict, n: dict, f: dict | None) -> None:
    """La nota rende quello che la fattura ha chiesto: stesso regime e stesso conto, anche se intanto il Team e' passato
    all'altro, e il bollo solo quando la chiude (servono quanto ne resta e il bollo messo in conto al cliente).
    Nel file della nota anche RegimeFiscale resta quello della fattura: DA CONFERMARE DAL COMMERCIALISTA, che potrebbe
    volere quello di chi la emette oggi."""
    if not f:
        return
    n["regime"] = n.get("regime") or _regime_fattura(t, f)
    n["conti"] = _conti(f)
    if "bollo" in f:
        n["bollo"] = f["bollo"]
    tot = totali(f, _regime_fattura(t, f))
    n["rif_fattura"] = {**n["rif_fattura"], "resta": tot["da_pagare"], "bollo": tot["bollo_al_cliente"]}


def _applica_nota(t: dict, dati: dict, doc: dict) -> None:
    """Una nota di credito emessa toglie il suo importo dalla fattura a cui si riferisce."""
    if doc["tipo"] != "nota" or not doc.get("rif_fattura"):
        return
    f = next((d for d in dati["documenti"] if d["id"] == doc["rif_fattura"].get("id")), None)
    if not f:
        return
    regime = _regime_fattura(t, f)
    importo = totali(doc, regime)["da_pagare"]
    resta = totali(f, regime)["da_pagare"]  # gia' tolte le note di prima
    f.setdefault("note_credito", []).append({"id": doc["id"], "numero": numero_leggibile(doc), "importo": importo})
    if importo >= resta - 0.005:  # tutta: la fattura e' stornata; se no resta da incassare la differenza
        f["stornata_da"] = {"id": doc["id"], "numero": numero_leggibile(doc)}


def _togli_nota(dati: dict, doc: dict) -> None:
    """Il contrario di _applica_nota (nota scartata dallo SDI: per l'Agenzia non c'e')."""
    if doc["tipo"] != "nota" or not doc.get("rif_fattura"):
        return
    f = next((d for d in dati["documenti"] if d["id"] == doc["rif_fattura"].get("id")), None)
    if not f:
        return
    f["note_credito"] = [n for n in f.get("note_credito", []) if n.get("id") != doc["id"]]
    if (f.get("stornata_da") or {}).get("id") == doc["id"]:
        f.pop("stornata_da", None)


GIORNI_PER_RIMANDARE = 5


def segna_scartata(username: str, did: str, motivo: str = "") -> dict:
    """Lo SDI ha scartato il file (ricevuta di scarto): per l'Agenzia la fattura non e' mai stata emessa. Si corregge
    e si rimanda entro 5 giorni con lo stesso numero e la stessa data (circolare 14/E del 2019)."""
    t, liv = _permesso(username, "gestisce")
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        doc = _trova(dati, did, liv)
        if doc["tipo"] == "preventivo" or doc["stato"] != "emessa":
            raise ValueError("Si segnano scartate solo le fatture e le note di credito emesse.")
        if doc.get("numero_esterno"):
            raise ValueError("Le fatture importate dallo storico si correggono nel programma da cui vengono.")
        if doc["tipo"] == "fattura" and doc.get("note_credito"):
            raise ValueError("Su questa fattura ci sono note di credito: segna prima scartate quelle, se lo sono.")
        _togli_nota(dati, doc)
        doc["stato"] = "scartata"
        doc.setdefault("scarti", []).append({"quando": _adesso().isoformat(timespec="seconds"), "motivo": str(motivo or "").strip()[:300]})
        _annota(dati, username, f"ha segnato {TIPI[doc['tipo']].lower()} {numero_leggibile(doc)} come scartata dallo SDI", did)
        _scrivi(t["id"], dati)
    return vista(t, doc, liv)


def rimanda(username: str, did: str) -> dict:
    """Fattura scartata e corretta: torna emessa con lo stesso numero e la stessa data, e un nome di file nuovo (lo
    SDI rifiuta un file con un nome gia' visto). I dati dell'azienda si riprendono: magari l'errore era li'."""
    t, liv = _permesso(username, "gestisce")
    _serve_attivo(t)
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        doc = _trova(dati, did, liv)
        if doc["stato"] != "scartata":
            raise ValueError("Si rimandano solo le fatture scartate dallo SDI.")
        manca = controlla(t, doc)
        if manca:
            raise ValueError("Per rimandarla manca: " + "; ".join(manca) + ".")
        doc["cliente"] = _cliente_in_ordine(doc.get("cliente") or {})
        if doc.get("rif_fattura"):
            _segui_fattura(t, doc, next((d for d in dati["documenti"] if d["id"] == doc["rif_fattura"].get("id")), None))
        else:
            doc.setdefault("conti", 2)  # il file e' da rifare comunque: esce col conto giusto
        doc["stato"] = "emessa"
        doc["azienda_emessa"] = copy.deepcopy(t["azienda"])
        doc["invii"] = int(doc.get("invii") or 1) + 1
        doc["progressivo_invio"] = progressivo_file(doc)
        _applica_nota(t, dati, doc)
        _annota(dati, username, f"ha corretto e rimandato {TIPI[doc['tipo']].lower()} {numero_leggibile(doc)}", did)
        _scrivi(t["id"], dati)
    return vista(t, doc, liv)


def da_preventivo(username: str, did: str) -> dict:
    """Con un tocco: dal preventivo (accettato o no) una fattura in bozza con le stesse righe."""
    t, liv = _permesso(username, "gestisce")
    dati = _leggi(t["id"])
    p = _trova(dati, did, liv)
    if p["tipo"] != "preventivo":
        raise ValueError("Questo non è un preventivo.")
    gia = next((d for d in dati["documenti"] if d.get("da_preventivo") == p["id"] and d["tipo"] == "fattura"), None)
    if gia and gia["stato"] == "bozza":
        return vista(t, gia, liv)  # c'e' gia' la bozza: si riapre quella, niente doppioni
    if gia:
        raise ValueError(f"Da questo preventivo c'è già la fattura {numero_leggibile(gia)}.")
    nuova = crea(username, "fattura", {"righe": p["righe"], "note": p.get("note", ""), "oggetto": p.get("oggetto", "")})
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        f = _trova(dati, nuova["id"], liv)
        doppia = next((d for d in dati["documenti"] if d.get("da_preventivo") == p["id"] and d["tipo"] == "fattura"), None)
        if doppia:  # due clic insieme: l'altra richiesta e' arrivata prima, si tiene la sua e questa si butta
            dati["documenti"].remove(f)
            _scrivi(t["id"], dati)
            return vista(t, doppia, liv)
        f["cliente"] = _cliente_in_ordine(p.get("cliente", {}))
        f["da_preventivo"] = p["id"]
        f["regime"] = p.get("regime") or ""  # le righe sono nate col preventivo; vuoto (preventivi vecchi): vale quello di oggi
        f["ritenuta"] = {**p["ritenuta"], "tipo": tipo_ritenuta(t["azienda"])} if p.get("ritenuta") else None
        f["cassa"] = p.get("cassa")
        _scrivi(t["id"], dati)
    return vista(t, f, liv)


def nota_di_credito(username: str, did: str) -> dict:
    t, liv = _permesso(username, "gestisce")
    dati = _leggi(t["id"])
    f = _trova(dati, did, liv)
    if f["tipo"] != "fattura" or f["stato"] in ("bozza", "scartata"):
        raise ValueError("La nota di credito si fa su una fattura emessa (una scartata dallo SDI si corregge e si rimanda).")
    note = [d for d in dati["documenti"] if d["tipo"] == "nota" and (d.get("rif_fattura") or {}).get("id") == f["id"]]
    bozza = next((d for d in note if d["stato"] == "bozza"), None)
    if bozza:
        return vista(t, bozza, liv)
    if f.get("stornata_da"):
        raise ValueError(f"Questa fattura è già stornata del tutto con la nota {f['stornata_da']['numero']}.")
    # La nota parte con le righe della fattura: per uno storno parziale si tolgono o si cambiano prima di emetterla.
    parziale = " (parte restante)" if f.get("note_credito") else ""
    nota = crea(username, "nota", {"righe": f["righe"], "oggetto": f"Storno fattura {numero_leggibile(f)} del {f['data']}{parziale}"})
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        n = _trova(dati, nota["id"], liv)
        doppia = next((d for d in dati["documenti"] if d["tipo"] == "nota" and d["stato"] == "bozza"
                       and (d.get("rif_fattura") or {}).get("id") == f["id"]), None)
        if doppia:  # due clic insieme: una nota in bozza per questa fattura c'e' gia', questa si butta
            dati["documenti"].remove(n)
            _scrivi(t["id"], dati)
            return vista(t, doppia, liv)
        n["cliente"] = dict(f.get("cliente", {}))
        n["rif_fattura"] = {"id": f["id"], "numero": numero_leggibile(f), "data": f["data"]}
        n["ritenuta"] = f.get("ritenuta")
        n["cassa"] = f.get("cassa")
        n["regime"] = ""
        _segui_fattura(t, n, f)
        _scrivi(t["id"], dati)
    return vista(t, n, liv)


def segna_pagamento(username: str, did: str, importo, quando: str = "", metodo: str = "bonifico") -> dict:
    t, liv = _permesso(username, "gestisce")
    try:
        importo = float(str(importo).replace(",", "."))
        if not math.isfinite(importo) or abs(importo) >= 1e9:  # «nan» e «inf» sono numeri per float(): poi il documento non si apriva piu'
            raise ValueError
        importo = _soldi(importo)
    except (ValueError, OverflowError) as exc:
        raise ValueError("L'importo è un numero.") from exc
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        doc = _trova(dati, did, liv)
        if doc["tipo"] != "fattura" or doc["stato"] == "bozza":
            raise ValueError("Si segnano i pagamenti delle fatture emesse.")
        resta = totali(doc, t["azienda"].get("regime", "ordinario"))["resta"]
        if importo <= 0:  # «pagata»: tutto quello che manca
            importo = resta
        if importo > resta + 0.005:
            raise ValueError(f"Mancano solo {euro(resta)}.")
        doc["pagamenti"].append({"data": team_schede._data(quando) or _oggi().isoformat(), "importo": importo,
                                 "metodo": str(metodo or "bonifico")[:30]})
        _annota(dati, username, f"ha segnato {euro(importo)} incassati su {numero_leggibile(doc)}", did)
        _scrivi(t["id"], dati)
    return vista(t, doc, liv)


def togli_pagamento(username: str, did: str, indice: int) -> dict:
    t, liv = _permesso(username, "gestisce")
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        doc = _trova(dati, did, liv)
        if 0 <= indice < len(doc["pagamenti"]):
            tolto = doc["pagamenti"].pop(indice)
            # nel registro come quando lo si segna: per i soldi si deve sapere chi ha tolto cosa
            _annota(dati, username, f"ha tolto l'incasso di {euro(tolto.get('importo'))} del {_data_it(tolto.get('data'))} "
                                    f"da {numero_leggibile(doc)}", did)
            _scrivi(t["id"], dati)
    return vista(t, doc, liv)


def cambia_stato(username: str, did: str, stato: str) -> dict:
    """Per i preventivi: mandato (a mano), accettato, rifiutato, di nuovo bozza."""
    t, liv = _permesso(username)
    if stato not in ("bozza", "mandato", "accettato", "rifiutato"):
        raise ValueError("Stato non valido.")
    _serve_attivo(t)  # a Team fermo i preventivi si leggono e basta, come in modifica
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        doc = _trova(dati, did, liv)
        if doc["tipo"] != "preventivo":
            raise ValueError("Lo stato si cambia a mano solo nei preventivi.")
        if doc["stato"] == "fatturato":
            raise ValueError("Da questo preventivo è già uscita la fattura: non si cambia più.")
        if doc["stato"] == "accettato" and stato != "accettato" and liv != "gestisce":
            # Come per cancellarlo: chi ha solo «usa» lo riportava a bozza e poi lo cambiava o lo eliminava, e la
            # prova che il cliente aveva accettato spariva in due clic.
            raise ValueError("Questo preventivo è già accettato: lo riapre solo chi gestisce i preventivi.")
        if doc["stato"] == "accettato" and stato == "accettato":
            return vista(t, doc, liv)  # gia' accettato: non si riscrive chi e quando l'aveva accettato
        if stato == "accettato":  # il totale accettato non si muove piu', nemmeno se il Team cambia regime
            doc["regime"], doc["conti"] = _regime(t, doc), _conti(doc)
        doc["stato"] = stato
        if stato == "mandato":
            doc["mandato"] = _adesso().isoformat(timespec="seconds")
        if stato == "accettato":  # segnato a mano (al telefono, di persona): si tiene lo stesso cosa e' stato accettato
            doc["accettazione"] = {"nome": f"segnato da {team.nome_di(username)}",
                                   "quando": _adesso().isoformat(timespec="seconds"), **_cosa_accettato(t, doc)}
        _annota(dati, username, f"ha segnato il preventivo {numero_leggibile(doc)} come {NOMI_STATI[stato].lower()}", did)
        _scrivi(t["id"], dati)
    if stato == "accettato":
        _avvisa_accettato(t, doc, team.nome_di(username))
    return vista(t, doc, liv)


# --- viste ------------------------------------------------------------------------------------------------------
def vista(t: dict, doc: dict, liv: str = "gestisce") -> dict:
    regime = _regime(t, doc)
    v = {k: x for k, x in doc.items() if k not in ("token",)}
    v["conti"] = _conti(doc)  # la pagina rifa' i conti mentre si scrive: con lo stesso conto
    if doc.get("regime"):
        v["regime"] = regime
    v["regime_cambiato"], v["avviso_regime"] = regime_cambiato(t, doc), avviso_regime(t, doc)
    v["numero_leggibile"] = numero_leggibile(doc)
    v["stato_attuale"] = stato_attuale(doc, regime)
    v["nome_stato"] = NOMI_STATI.get(v["stato_attuale"], v["stato_attuale"])
    v["solo_carta"] = team_mestieri.solo_carta(t.get("settore", ""), doc)
    v["totali"] = totali(doc, regime)
    v["link_cliente"] = f"/p/{doc['token']}" if doc.get("token") else ""
    v["puo_modificare"] = (doc["tipo"] == "preventivo" and doc["stato"] not in ("accettato", "fatturato")) or doc["stato"] in ("bozza", "scartata")
    if doc["stato"] != "scartata" and not team.attivo(t):
        # Team fermo: sola lettura, come in modifica. La pagina salva prima di aprire il PDF solo se si puo'
        # modificare: cosi' a Team fermo il PDF si apre lo stesso, senza l'errore del salvataggio.
        v["puo_modificare"] = False
    if doc["stato"] == "scartata" and doc.get("scarti"):
        quando = date.fromisoformat(doc["scarti"][-1]["quando"][:10])
        v["rimandare_entro"] = (quando + timedelta(days=GIORNI_PER_RIMANDARE)).isoformat()
    return v


def elenco(username: str, tipo: str = "", stato: str = "", cerca: str = "") -> dict:
    t, liv = _permesso(username)
    regime = t["azienda"].get("regime", "ordinario")
    parole = [p for p in (cerca or "").lower().split() if p]
    uscita = []
    for d in _leggi(t["id"])["documenti"]:
        if not _puo_vedere(d, liv) or (tipo and d["tipo"] != tipo):
            continue
        s = stato_attuale(d, regime)
        if stato and s != stato:
            continue
        testo = f"{d.get('cliente', {}).get('nome', '')} {d.get('oggetto', '')} {numero_leggibile(d)} " + \
            " ".join(r["descrizione"] for r in d.get("righe", []))
        if parole and not all(p in testo.lower() for p in parole):
            continue
        tot = totali(d, regime)
        uscita.append({"id": d["id"], "tipo": d["tipo"], "numero_leggibile": numero_leggibile(d), "data": d.get("data"),
                       "cliente": d.get("cliente", {}).get("nome", ""), "oggetto": d.get("oggetto", ""),
                       "totale": tot["totale"], "resta": tot["resta"], "stato": s, "nome_stato": NOMI_STATI.get(s, s),
                       "scadenza": d.get("scadenza", "")})
    uscita.sort(key=lambda x: (x["data"] or "", x["numero_leggibile"]), reverse=True)
    riassunto = {}
    if liv == "gestisce":
        fatture = [x for x in uscita if x["tipo"] == "fattura" and x["stato"] not in ("bozza", "storico", "stornata", "scartata")]
        riassunto = {"da_incassare": _soldi(sum(x["resta"] for x in fatture)),
                     "scadute": _soldi(sum(x["resta"] for x in fatture if x["stato"] == "scaduta")),
                     "n_scadute": len([x for x in fatture if x["stato"] == "scaduta"])}
    if liv == "gestisce":
        anno = _oggi().year
        riassunto["prossimo_numero"] = int(_leggi(t["id"])["numeri"].get(str(anno), {}).get("fattura", 0)) + 1
    return {"documenti": uscita[:500], "totale": len(uscita), "riassunto": riassunto, "livello": liv}


def leggi(username: str, did: str) -> dict:
    t, liv = _permesso(username)
    return vista(t, _trova(_leggi(t["id"]), did, liv), liv)


# --- pagina del preventivo per il cliente -----------------------------------------------------------------------
def impronta_preventivo(t: dict, doc: dict) -> str:
    """Cambia se cambia qualcosa che il cliente legge: chi accetta, accetta proprio quella versione."""
    tot = totali(doc, t["azienda"].get("regime", "ordinario"))
    leggibile = {k: doc.get(k) for k in ("oggetto", "note", "valido_fino", "data", "righe")}
    leggibile["totale"] = tot["totale"]
    return hashlib.sha256(json.dumps(leggibile, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _cosa_accettato(t: dict, doc: dict) -> dict:
    tot = totali(doc, t["azienda"].get("regime", "ordinario"))
    return {"versione": impronta_preventivo(t, doc), "totale": tot["totale"], "oggetto": doc.get("oggetto") or "",
            "righe": [{k: r.get(k) for k in ("descrizione", "quantita", "unita", "prezzo", "importo")} for r in tot["righe"]]}


def _mid_pubblico(token: str) -> str:
    return "tpub" + token


def link_cliente(username: str, did: str) -> str:
    """Il link da mandare al cliente: legge il preventivo, firma col suo nome e accetta. Senza account."""
    t, liv = _permesso(username)
    _serve_attivo(t)
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        doc = _trova(dati, did, liv)
        if doc["tipo"] != "preventivo":
            raise ValueError("Il link per il cliente si fa per i preventivi.")
        if not doc.get("righe"):
            raise ValueError("Il preventivo è vuoto.")
        cambiato = False
        if not doc.get("token"):
            doc["token"] = secrets.token_urlsafe(18)
            corpo = json.dumps({"team": t["id"], "doc": doc["id"]}).encode()
            media._ottieni_backend().salva(team.proprietario(t["id"]), "application/json", corpo, media_id=_mid_pubblico(doc["token"]))
            cambiato = True
        if doc["stato"] == "bozza":
            doc["stato"] = "mandato"
            doc["mandato"] = _adesso().isoformat(timespec="seconds")
            cambiato = True
        if cambiato:  # il link c'era gia' e il preventivo era gia' mandato: l'archivio non si riscrive
            _scrivi(t["id"], dati)
    return f"/p/{doc['token']}"


def _da_token(token: str) -> tuple[dict, dict] | None:
    if not re.fullmatch(r"[A-Za-z0-9_-]{20,40}", token or ""):
        return None
    trovato = media._ottieni_backend().ottieni(_mid_pubblico(token))
    if not trovato:
        return None
    try:
        rif = json.loads(trovato[1])
    except ValueError:
        return None
    t = team.leggi(rif.get("team", ""))
    if not t:
        return None
    doc = next((d for d in _leggi(t["id"])["documenti"] if d["id"] == rif.get("doc") and d.get("token") == token), None)
    return (t, doc) if doc else None


def pagina_pubblica(token: str) -> str | None:
    trovato = _da_token(token)
    if not trovato:
        return None
    t, doc = trovato
    return _html_preventivo(t, doc)


def accetta_pubblico(token: str, nome: str, versione: str = "") -> str | None:
    """Il cliente accetta dal link: si segna chi, quando, cosa (righe e totale della versione che ha letto), e il
    Team riceve la notifica. Se intanto il preventivo e' cambiato, non vale: rilegge quello nuovo."""
    nome = " ".join(str(nome or "").split())[:80]
    if len(nome) < 3:
        raise ValueError("Scrivi nome e cognome.")
    trovato = _da_token(token)
    if not trovato:
        return None
    t, doc = trovato
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        doc = next((d for d in dati["documenti"] if d["id"] == doc["id"]), None)
        if not doc:
            return None
        if doc["stato"] in ("accettato", "fatturato"):
            return _html_preventivo(t, doc)
        if doc["stato"] != "mandato":  # rifiutato, o tornato in bozza perche' lo stanno cambiando
            raise ValueError("Questo preventivo non si può più accettare: chiedine uno aggiornato.")
        if stato_attuale(doc, t["azienda"].get("regime", "ordinario")) == "scaduto":
            raise ValueError("Questo preventivo è scaduto: chiedine uno aggiornato.")
        if versione != impronta_preventivo(t, doc):
            raise ValueError("Il preventivo è stato aggiornato mentre lo leggevi: questa è la versione nuova. "
                             "Controllala e, se va bene, accetta di nuovo.")
        doc["regime"], doc["conti"] = _regime(t, doc), _conti(doc)  # come in cambia_stato
        doc["stato"] = "accettato"
        doc["accettazione"] = {"nome": nome, "quando": _adesso().isoformat(timespec="seconds"), **_cosa_accettato(t, doc)}
        _annota(dati, "cliente", f"{nome} ha accettato il preventivo {numero_leggibile(doc)} dal link", doc["id"])
        _scrivi(t["id"], dati)
    _avvisa_accettato(t, doc, nome)
    return _html_preventivo(t, doc)


def _avvisa_accettato(t: dict, doc: dict, chi: str) -> None:
    from . import push
    quanto = euro(totali(doc, t["azienda"].get("regime", "ordinario"))["totale"])
    testo = f"{chi} ha accettato il preventivo {numero_leggibile(doc)} ({quanto})."
    from .team_chat import puo_disturbare
    for u in t["membri"]:
        if team.livello(t, u, MODULO) != "niente" and puo_disturbare(t, u):
            try:
                l = lingua_di(u)
                push.manda(u, tr(l, "Preventivo accettato"), tr(l, "{} ha accettato il preventivo {} ({}).", chi, numero_leggibile(doc), quanto), url="/team#modulo/fatture")
            except Exception as exc:  # noqa: BLE001
                print(f"[team_fatture] notifica: {exc}")
    team_schede._avvisa(t, "", {"tipo": "preventivo_accettato", "modulo": MODULO, "testo": testo})


def _voci_cassa(doc: dict, tot: dict) -> list[tuple[str, float]]:
    """Come si arriva dalle righe all'imponibile quando c'e' il contributo della cassa (PDF e pagina del cliente)."""
    if not tot["contributo"]:
        return []
    spese = _soldi(tot["imponibile_righe"] - tot["compensi"])
    return [("Compensi", tot["compensi"]), (f"{CASSE[doc['cassa']['tipo']][0]} {_num(doc['cassa']['aliquota'])}%", tot["contributo"]),
            *([("Spese anticipate", spese)] if spese else [])]


def _html_preventivo(t: dict, doc: dict) -> str:
    a, c = t.get("azienda", {}), doc.get("cliente", {})
    tot = totali(doc, a.get("regime", "ordinario"))
    e = html.escape
    righe = "".join(
        f"<tr><td>{e(r['descrizione'])}{('<br><span class=muto>sconto ' + e(_num(r['sconto'])) + '%</span>') if r.get('sconto') else ''}</td><td class=n>{e(_num(r['quantita']))} {e(r.get('unita') or '')}</td>"
        f"<td class=n>{e(euro(r['prezzo']))}</td><td class=n>{e(euro(r['importo']))}</td></tr>" for r in tot["righe"])
    iva = "".join(f"<tr><td colspan=3>IVA {v['aliquota']}%{(' (' + v['natura'] + ')') if v['natura'] else ''} su {e(euro(v['imponibile']))}</td>"
                  f"<td class=n>{e(euro(v['imposta']))}</td></tr>" for v in tot["riepilogo"])
    cassa = "".join(f"<tr><td colspan=3>{e(nome)}</td><td class=n>{e(euro(x))}</td></tr>" for nome, x in _voci_cassa(doc, tot))
    accettato = doc["stato"] in ("accettato", "fatturato")
    scaduto = stato_attuale(doc, a.get("regime", "ordinario")) == "scaduto"
    if accettato:
        azione = f"<p class=ok>Accettato da {e((doc.get('accettazione') or {}).get('nome', ''))}. Grazie!</p>"
    elif scaduto:
        azione = "<p class=no>Questo preventivo è scaduto: chiedine uno aggiornato.</p>"
    elif doc["stato"] != "mandato":  # rifiutato o tornato in bozza: accetta_pubblico direbbe di no comunque
        azione = "<p class=no>Questo preventivo non si può più accettare: chiedine uno aggiornato.</p>"
    else:
        azione = ("<form method=post><label>Per accettare scrivi nome e cognome<input name=nome required minlength=3 "
                  f"autocomplete=name></label><input type=hidden name=versione value={impronta_preventivo(t, doc)}>"
                  "<button>Accetto il preventivo</button></form>")
    logo = '<img class=logo src="data:image/jpeg;base64,{}" alt="">'.format(
        __import__("base64").b64encode(team.logo(t)).decode()) if team.logo(t) else ""
    return f"""<!DOCTYPE html><html lang=it><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<meta name=robots content=noindex><title>Preventivo {e(numero_leggibile(doc))} · {e(a.get('ragione_sociale', ''))}</title>
<style>body{{margin:0;font:16px/1.5 -apple-system,system-ui,Segoe UI,Roboto,sans-serif;color:#1b1b1b;background:#f6f6f5}}
main{{max-width:760px;margin:0 auto;padding:28px 20px 60px;background:#fff;min-height:100vh;box-sizing:border-box}}
.logo{{max-height:56px;max-width:180px}} h1{{font-size:1.4em;margin:18px 0 4px}} .muto{{color:#6b6b69;font-size:.92em}}
table{{width:100%;border-collapse:collapse;margin:20px 0;font-size:.94em}} td,th{{padding:8px 6px;border-bottom:1px solid #e5e5e3;text-align:left;vertical-align:top}}
.n{{text-align:right;white-space:nowrap}} .tot td{{font-weight:700;border-bottom:0;font-size:1.05em}}
form{{margin-top:24px;display:flex;flex-direction:column;gap:12px}} label{{display:flex;flex-direction:column;gap:6px;font-size:.92em;color:#6b6b69}}
input{{font:inherit;padding:11px 12px;border:1px solid #d4d4d1;border-radius:10px;color:#1b1b1b}}
button{{font:inherit;font-weight:600;padding:12px 18px;border:0;border-radius:10px;background:#1b1b1b;color:#fff;cursor:pointer}}
.ok{{padding:14px;border-radius:10px;background:#ecfdf3;color:#15803d;font-weight:600}} .no{{padding:14px;border-radius:10px;background:#fef3f2;color:#b42318}}
.note{{white-space:pre-wrap}}</style></head><body><main>
{logo}<div class=muto>{e(a.get('ragione_sociale', ''))}{(' · P.IVA ' + e(a['piva'])) if a.get('piva') else ''}</div>
<h1>Preventivo {e(numero_leggibile(doc))}</h1><div class=muto>Per {e(c.get('nome', ''))} · {e(_data_it(doc.get('data')))}
{(' · valido fino al ' + e(_data_it(doc['valido_fino']))) if doc.get('valido_fino') else ''}</div>
{('<p><strong>' + e(doc['oggetto']) + '</strong></p>') if doc.get('oggetto') else ''}
<table><thead><tr><th>Descrizione</th><th class=n>Quantità</th><th class=n>Prezzo</th><th class=n>Importo</th></tr></thead><tbody>{righe}{cassa}
<tr><td colspan=3>Imponibile</td><td class=n>{e(euro(tot['imponibile']))}</td></tr>{iva}
{('<tr><td colspan=3>Bollo</td><td class=n>' + e(euro(tot['bollo_al_cliente'])) + '</td></tr>') if tot['bollo_al_cliente'] else ''}
<tr class=tot><td colspan=3>Totale</td><td class=n>{e(euro(tot['totale']))}</td></tr></tbody></table>
{('<p class=note>' + e(doc['note']) + '</p>') if doc.get('note') else ''}
{('<p class="muto note">' + e(FRASE_FORFETTARIO) + '</p>') if _regime(t, doc) == 'forfettario' else ''}
<p><a href="/p/{e(doc['token'])}/pdf" style="color:#1b1b1b">Scarica il PDF</a></p>
{azione}</main></body></html>"""


def _num(x) -> str:
    x = float(x or 0)
    return (f"{x:.4f}".rstrip("0").rstrip(".") if x != int(x) else str(int(x))).replace(".", ",")


def _data_it(iso: str | None) -> str:
    try:
        return date.fromisoformat(str(iso)[:10]).strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return ""


# --- QR del bonifico (standard europeo EPC) ---------------------------------------------------------------------
def qr_bonifico(t: dict, doc: dict):
    """Il QR che le app delle banche leggono per riempire il bonifico (beneficiario, IBAN, importo, causale)."""
    t = _al_momento(t, doc)
    a = t.get("azienda", {})
    if not a.get("iban"):
        return None
    import segno.helpers
    tot = totali(doc, a.get("regime", "ordinario"))
    # Quello che il cliente bonifica davvero: senza la ritenuta (la versa lui al fisco) e senza gli incassi gia' fatti.
    importo = tot["resta"] if doc["tipo"] == "fattura" else _soldi(tot["totale"] - tot["ritenuta"])
    if importo <= 0:
        return None
    causale = f"{TIPI[doc['tipo']]} {numero_leggibile(doc)} del {_data_it(doc.get('data'))}"[:140]
    return segno.helpers.make_epc_qr(name=(a.get("ragione_sociale") or t["nome"])[:70], iban=a["iban"],
                                      amount=importo, text=causale)


# --- PDF ------------------------------------------------------------------------------------------------------
def pdf(username: str, did: str) -> tuple[str, bytes]:
    t, liv = _permesso(username)
    doc = _trova(_leggi(t["id"]), did, liv)
    return _nome_file(t, doc, "pdf"), crea_pdf(t, doc)


def _nome_file(t: dict, doc: dict, estensione: str) -> str:
    cliente = re.sub(r"[^A-Za-z0-9]+", "_", doc.get("cliente", {}).get("nome", ""))[:30].strip("_")
    return f"{TIPI[doc['tipo']].replace(' ', '_')}_{doc.get('numero') or 'bozza'}_{doc.get('anno')}{('_' + cliente) if cliente else ''}.{estensione}"


def crea_pdf(t: dict, doc: dict) -> bytes:
    from .documenti import _a_capo, _larghezza, _latino, _pdf_str
    t = _al_momento(t, doc)
    # Helvetica nel PDF scrive solo le lettere dell'Europa occidentale: i segni comuni (→, ✓, ł...) prendono il piu'
    # vicino, le lettere di un altro alfabeto diventano «?» e si segnano qui (la fattura vera, l'XML, le ha giuste).
    perse: list[str] = []

    def latino(s) -> str:
        return _latino(str(s), perse, [])
    a, c = t.get("azienda", {}), doc.get("cliente", {})
    regime = doc.get("regime") or a.get("regime", "ordinario")
    tot = totali(doc, regime)
    L, A, M = 595.0, 842.0, 48.0
    pagine: list[list[str]] = [[]]
    y = [A - M]

    def nuova_pagina():
        pagine.append([])
        y[0] = A - M

    def spazio(h):
        if y[0] - h < M + 20:
            nuova_pagina()

    def testo(x, yy, s, corpo=9.5, grassetto=False, destra=False, colore="0 g"):
        s = latino(s)
        if destra:
            x -= _larghezza(s, corpo, grassetto)
        pagine[-1].append(f"{colore} BT /{'F2' if grassetto else 'F1'} {corpo:g} Tf {x:.1f} {yy:.1f} Td {_pdf_str(s)} Tj ET 0 g")

    def linea(x1, y1, x2, y2, grigio=0.85):
        pagine[-1].append(f"{grigio} G 0.6 w {x1:.1f} {y1:.1f} m {x2:.1f} {y2:.1f} l S 0 G")

    # Intestazione: logo a sinistra, i vostri dati sotto; a destra tipo, numero, data.
    immagine = team.logo(t)
    alto = A - M
    if immagine:
        from PIL import Image
        w, h = Image.open(io.BytesIO(immagine)).size
        scala = min(150 / w, 54 / h)
        pagine[-1].append(f"q {w * scala:.1f} 0 0 {h * scala:.1f} {M:.1f} {alto - h * scala:.1f} cm /Logo Do Q")
        alto -= h * scala + 10
    righe_noi = [a.get("ragione_sociale") or t["nome"], a.get("indirizzo", ""),
                 " ".join(x for x in (a.get("cap", ""), a.get("comune", ""), f"({a['provincia']})" if a.get("provincia") else "") if x),
                 f"P.IVA {a['piva']}" if a.get("piva") else "", f"C.F. {a['cf']}" if a.get("cf") and a.get("cf") != a.get("piva") else "",
                 a.get("email", ""), a.get("pec", "") and f"PEC {a['pec']}", a.get("telefono", "")]
    for i, r in enumerate(x for x in righe_noi if x):
        testo(M, alto - 10 - i * 12, r, 10 if i == 0 else 8.5, grassetto=i == 0)
        y[0] = alto - 10 - i * 12
    titolo = f"{TIPI[doc['tipo']]} n. {numero_leggibile(doc)}" if doc.get("numero") else f"{TIPI[doc['tipo']]} (bozza)"
    testo(L - M, A - M - 14, titolo, 15, True, destra=True)
    testo(L - M, A - M - 30, f"del {_data_it(doc.get('data'))}", 9.5, destra=True)
    if doc.get("valido_fino"):
        testo(L - M, A - M - 43, f"valido fino al {_data_it(doc['valido_fino'])}", 8.5, destra=True, colore="0.42 g")
    if doc.get("rif_fattura"):
        testo(L - M, A - M - 43, f"rif. fattura {doc['rif_fattura']['numero']} del {_data_it(doc['rif_fattura']['data'])}", 8.5, destra=True)

    # Cliente, a destra sotto il titolo
    y_cliente = min(y[0], A - M - 60) - 18
    xc = L / 2 + 20
    testo(xc, y_cliente, "Spett.le", 8, colore="0.42 g")
    righe_cliente = [c.get("nome", ""), c.get("indirizzo", ""),
                     " ".join(x for x in (c.get("cap", ""), c.get("comune", ""), f"({c['provincia']})" if c.get("provincia") else "") if x),
                     PAESI.get(c.get("nazione") or "IT", c.get("nazione") or "").split(" ")[0].replace("_", " ") if (c.get("nazione") or "IT") not in ("IT", "?") else "",
                     f"P.IVA {c['piva']}" if c.get("piva") else "", f"C.F. {c['cf']}" if c.get("cf") else "",
                     f"Cod. destinatario {c['sdi']}" if c.get("sdi") else (f"PEC {c['pec']}" if c.get("pec") else "")]
    k = 0
    for r in righe_cliente:
        if r:
            for pezzo in _a_capo(latino(r), 9.5, L - M - xc, k == 0):
                k += 1
                testo(xc, y_cliente - k * 12, pezzo, 9.5, grassetto=k == 1)
    y[0] = min(y[0], y_cliente - k * 12) - 26
    if doc.get("oggetto"):
        testo(M, y[0], "Oggetto: " + doc["oggetto"], 10, True)
        y[0] -= 18

    # Tabella delle righe
    colonne = [("Descrizione", M, "s"), ("Q.tà", 330, "d"), ("Prezzo", 400, "d"), ("Sc.%", 438, "d"), ("IVA", 470, "d"), ("Importo", L - M, "d")]

    def intestazione():
        spazio(30)
        for nome, x, al in colonne:
            testo(x, y[0], nome, 8, True, destra=al == "d", colore="0.42 g")
        y[0] -= 6
        linea(M, y[0], L - M, y[0], 0.6)
        y[0] -= 13
    intestazione()
    for r in tot["righe"]:
        pezzi = _a_capo(latino(r["descrizione"]), 9.5, 330 - M - 40)
        altezza = len(pezzi) * 12 + 6
        if y[0] - altezza < M + 20:
            nuova_pagina()
            intestazione()
        for i, p in enumerate(pezzi):
            testo(M, y[0] - i * 12, p, 9.5)
        valori = [f"{_num(r['quantita'])} {r.get('unita') or ''}".strip(), euro(r["prezzo"]).replace(" €", ""),
                  _num(r.get("sconto") or 0) if r.get("sconto") else "", f"{r['iva']}%" if r["iva"] else r["natura"],
                  euro(r["importo"]).replace(" €", "")]
        for (nome, x, _al), v in zip(colonne[1:], valori):
            testo(x, y[0], v, 9.5, destra=True)
        y[0] -= altezza
        linea(M, y[0] + 8, L - M, y[0] + 8)

    # Totali e riepilogo IVA
    spazio(130)
    y[0] -= 8
    xs, xd = 340, L - M

    def riga_tot(nome, valore, grassetto=False, corpo=9.5):
        testo(xs, y[0], nome, corpo, grassetto)
        testo(xd, y[0], valore, corpo, grassetto, destra=True)
        y[0] -= corpo + 5
    for nome, x in _voci_cassa(doc, tot):
        riga_tot(nome, euro(x))
    riga_tot("Imponibile", euro(tot["imponibile"]))
    for v in tot["riepilogo"]:
        if v["aliquota"]:
            riga_tot(f"IVA {v['aliquota']}% su {euro(v['imponibile'])}", euro(v["imposta"]))
        else:
            riga_tot(f"Senza IVA ({v['natura']})", euro(v["imponibile"]))
    if tot["bollo"] or tot["bollo_al_cliente"]:
        riga_tot("Bollo" + ("" if tot["bollo_al_cliente"] else " (a carico nostro)"), euro(tot["bollo_al_cliente"] or tot["bollo"]))
    linea(xs, y[0] + 8, xd, y[0] + 8, 0.6)
    y[0] -= 2
    riga_tot("Totale", euro(tot["totale"]), True, 11.5)
    if tot["ritenuta"]:
        rit = doc["ritenuta"]
        riga_tot(f"Ritenuta d'acconto {_num(rit['aliquota'])}%", "- " + euro(tot["ritenuta"]))
        riga_tot("Netto a pagare", euro(tot["da_pagare"]), True, 11)

    # Note, diciture di legge, pagamento con QR
    y[0] -= 10
    diciture = []
    if regime == "forfettario":
        diciture.append(FRASE_FORFETTARIO)
    for v in tot["riepilogo"]:
        if v["natura"] and v["natura"] != "N2.2":
            diciture.append(f"{v['natura']}: {NATURE.get(v['natura'], '')}.")
    if tot["bollo"]:
        diciture.append("Imposta di bollo assolta in modo virtuale ai sensi dell'art. 6 del D.M. 17 giugno 2014.")
    if doc["tipo"] != "preventivo" and doc.get("numero"):
        diciture.append("Copia di cortesia: l'originale è la fattura elettronica trasmessa allo SDI.")
    for blocco in ([doc["note"]] if doc.get("note") else []) + diciture:
        for p in _a_capo(latino(blocco), 8.5, L - 2 * M):
            spazio(12)
            testo(M, y[0], p, 8.5, colore="0.3 g")
            y[0] -= 11
        y[0] -= 3
    qr = qr_bonifico(t, doc)
    if a.get("iban") and doc["tipo"] != "nota":
        spazio(110)
        y[0] -= 8
        testo(M, y[0], "Pagamento", 10, True)
        y[0] -= 14
        info = [f"Bonifico a {a.get('ragione_sociale') or t['nome']}", f"IBAN {a['iban']}" + (f" · {a['banca']}" if a.get("banca") else "")]
        if doc.get("scadenza") and doc["tipo"] == "fattura":
            info.append(f"Entro il {_data_it(doc['scadenza'])}")
        info.append(f"Causale: {TIPI[doc['tipo']]} {numero_leggibile(doc)}")
        y_qr = y[0] + 10
        for r in info:
            testo(M, y[0], r, 9)
            y[0] -= 12
        if qr:
            matrice = [list(r) for r in qr.matrix]
            lato = 84.0
            passo = lato / len(matrice)
            x0, y0 = L - M - lato, y_qr - lato
            quadrati = [f"{x0 + j * passo:.2f} {y0 + (len(matrice) - 1 - i) * passo:.2f} {passo + 0.02:.2f} {passo + 0.02:.2f} re"
                        for i, r in enumerate(matrice) for j, v in enumerate(r) if v]
            pagine[-1].append("0 g " + " ".join(quadrati) + " f")
            testo(L - M, y0 - 10, "Inquadralo con l'app della banca", 7, destra=True, colore="0.42 g")
            y[0] = min(y[0], y0 - 16)

    if perse:
        # Solo quante: sono pezzi di nomi e indirizzi, nei log non ci vanno.
        print(f"[team_fatture] PDF di {doc.get('id', '?')}: {len(perse)} lettere di un altro alfabeto uscite come «?»")

    # Scrittura del file
    oggetti: list[bytes] = [b"", b""]

    def nuovo(corpo: bytes) -> int:
        oggetti.append(corpo)
        return len(oggetti)
    f1 = nuovo(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    f2 = nuovo(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    risorse_img = ""
    if immagine:
        from PIL import Image
        w, h = Image.open(io.BytesIO(immagine)).size
        img = nuovo(b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceRGB /BitsPerComponent 8 "
                    b"/Filter /DCTDecode /Length %d >>\nstream\n" % (w, h, len(immagine)) + immagine + b"\nendstream")
        risorse_img = f" /XObject << /Logo {img} 0 R >>"
    figlie = []
    for n, comandi in enumerate(pagine, 1):
        if len(pagine) > 1:
            comandi = comandi + [f"0.42 g BT /F1 7.5 Tf {L / 2 - 8:.1f} 26 Td ({n}/{len(pagine)}) Tj ET 0 g"]
        flusso = "\n".join(comandi).encode("latin-1")
        contenuto = nuovo(b"<< /Length %d >>\nstream\n" % len(flusso) + flusso + b"\nendstream")
        figlie.append(nuovo(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {L:g} {A:g}] /Resources << /Font << /F1 {f1} 0 R "
                            f"/F2 {f2} 0 R >>{risorse_img} >> /Contents {contenuto} 0 R >>".encode()))
    oggetti[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    oggetti[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in figlie)}] /Count {len(figlie)} >>".encode()
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    posizioni = []
    for i, corpo in enumerate(oggetti, 1):
        posizioni.append(len(out))
        out += b"%d 0 obj\n" % i + corpo + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(oggetti) + 1)
    out += b"".join(b"%010d 00000 n \n" % p for p in posizioni)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(oggetti) + 1, xref)
    return bytes(out)


# --- fattura elettronica (FatturaPA 1.2.2, formato FPR12) ------------------------------------------------------
NS = "http://ivaservizi.agenziaentrate.gov.it/docs/xsd/fatture/v1.2"


def xml(username: str, did: str) -> tuple[str, bytes]:
    t, liv = _permesso(username, "gestisce")
    doc = _trova(_leggi(t["id"]), did, liv)
    if perche := senza_xml(t, doc):
        raise ValueError(perche)
    return crea_xml(t, doc)


def senza_xml(t: dict, doc: dict) -> str:
    """Perche' di questo documento non si fa il file per lo SDI ("" se si fa). Vale per il pulsante e per l'esportazione."""
    if doc["tipo"] == "preventivo" or doc["stato"] == "bozza":
        return "Il file per la fattura elettronica si fa dalle fatture emesse."
    if doc["stato"] == "scartata":
        return "Questa fattura è stata scartata dallo SDI: correggila e premi «Rimanda», poi scarica il file nuovo."
    if team_mestieri.solo_carta(t.get("settore", ""), doc):
        return "Le prestazioni mediche a un privato non vanno in fattura elettronica: consegna il PDF e comunica la spesa al Sistema Tessera Sanitaria."
    return ""


def _f2(x) -> str:
    return f"{_soldi(x):.2f}"


def _dec(x) -> str:
    """Quantita' e prezzo unitario: da 2 a 8 decimali, cosi' quantita' x prezzo torna col PrezzoTotale (0,125 resta 0,125)."""
    s = f"{float(x):.8f}".rstrip("0")
    intero, _, decimali = s.partition(".")
    testo = f"{intero}.{decimali.ljust(2, '0')}"
    return "0.00" if testo == "-0.00" else testo  # lo zero non ha il meno


def _testo_xml(s: str, n: int) -> str:
    """Solo caratteri che lo SDI accetta (Latin-1 senza controlli), al massimo n."""
    s = " ".join(str(s or "").split())
    s = s.replace("€", "EUR").replace("’", "'").replace("“", '"').replace("”", '"').replace("–", "-").replace("—", "-")
    s = s.encode("latin-1", "replace").decode("latin-1")
    s = "".join(ch for ch in s if ch >= " " and not "\x7f" <= ch <= "\x9f")  # niente caratteri di controllo
    return s[:n]


def _ascii_xml(s: str, n: int) -> str:
    """Per i campi dove lo schema vuole solo lettere e cifre semplici (l'unita' di misura): «m²» diventa «m2»,
    «metà» «meta». Con «m²» nel file lo SDI lo scartava come non conforme."""
    s = unicodedata.normalize("NFKD", " ".join(str(s or "").split()))
    return "".join(ch for ch in s if " " <= ch <= "~")[:n].strip()


def _al_momento(t: dict, doc: dict) -> dict:
    """Il Team con i dati dell'azienda di quando il documento e' uscito: una fattura emessa non cambia piu' se poi si
    cambiano indirizzo, IBAN o partita IVA (prima l'XML e il PDF si rifacevano con i dati di oggi)."""
    fermi = doc.get("azienda_emessa")
    return {**t, "azienda": fermi} if isinstance(fermi, dict) else t


def _piva_senza_prefisso(nazione: str, piva: str) -> str:
    """Nel file il Paese sta in IdPaese e il numero in IdCodice: «DE123456789» per un cliente tedesco diventa
    «123456789» (la Grecia nelle partite IVA si scrive «EL»). Se non c'e' il prefisso, resta com'e'."""
    numero = re.sub(r"[^A-Za-z0-9]", "", piva or "").upper()
    for prefisso in ({"GR": "EL"}.get(nazione, nazione), nazione):
        # In Svizzera «CHE» fa parte del numero (CHE-123.456.789): non e' il prefisso del Paese, e non si toglie.
        if prefisso and numero.startswith(prefisso) and len(numero) > len(prefisso) and not numero.startswith("CHE"):
            return numero[len(prefisso):][:28]
    return numero[:28]


def crea_xml(t: dict, doc: dict) -> tuple[str, bytes]:
    t = _al_momento(t, doc)
    manca = controlla(t, doc)
    if manca:
        raise ValueError("Per il file della fattura elettronica manca: " + "; ".join(manca) + ".")
    a, c = t["azienda"], _cliente_in_ordine(doc["cliente"])
    regime = doc.get("regime") or a.get("regime", "ordinario")
    tot = totali(doc, regime)
    ET.register_namespace("p", NS)
    radice = ET.Element(f"{{{NS}}}FatturaElettronica", {"versione": "FPR12"})

    def sotto(padre, nome, valore=None):
        el = ET.SubElement(padre, nome)
        if valore is not None:
            el.text = str(valore)
        return el

    testa = sotto(radice, "FatturaElettronicaHeader")
    tr = sotto(testa, "DatiTrasmissione")
    idt = sotto(tr, "IdTrasmittente")
    sotto(idt, "IdPaese", "IT")
    sotto(idt, "IdCodice", a.get("cf") or a["piva"])
    sotto(tr, "ProgressivoInvio", progressivo_file(doc))
    sotto(tr, "FormatoTrasmissione", "FPR12")
    estero = (c.get("nazione") or "IT") != "IT"
    sotto(tr, "CodiceDestinatario", CODICE_SAN_MARINO if c.get("nazione") == "SM" and c.get("piva") else "XXXXXXX" if estero else (c.get("sdi") or "0000000"))
    if c.get("pec") and not c.get("sdi") and not estero:
        sotto(tr, "PECDestinatario", c["pec"])

    ced = sotto(testa, "CedentePrestatore")
    da = sotto(ced, "DatiAnagrafici")
    fi = sotto(da, "IdFiscaleIVA")
    sotto(fi, "IdPaese", "IT")
    sotto(fi, "IdCodice", a["piva"])
    if a.get("cf"):
        sotto(da, "CodiceFiscale", a["cf"])
    sotto(sotto(da, "Anagrafica"), "Denominazione", _testo_xml(a.get("ragione_sociale") or t["nome"], 80))
    sotto(da, "RegimeFiscale", "RF19" if regime == "forfettario" else "RF01")
    sede = sotto(ced, "Sede")
    sotto(sede, "Indirizzo", _testo_xml(a["indirizzo"], 60))
    sotto(sede, "CAP", a["cap"])
    sotto(sede, "Comune", _testo_xml(a["comune"], 60))
    if a.get("provincia"):
        sotto(sede, "Provincia", a["provincia"])
    sotto(sede, "Nazione", "IT")

    ces = sotto(testa, "CessionarioCommittente")
    da = sotto(ces, "DatiAnagrafici")
    if c.get("piva"):
        fi = sotto(da, "IdFiscaleIVA")
        sotto(fi, "IdPaese", c.get("nazione") or "IT")
        sotto(fi, "IdCodice", _piva_senza_prefisso(c.get("nazione") or "IT", c["piva"]))
    elif estero:  # privato estero senza partita IVA: il suo codice nel Paese, o il codice convenzionale
        fi = sotto(da, "IdFiscaleIVA")
        sotto(fi, "IdPaese", c.get("nazione"))
        sotto(fi, "IdCodice", re.sub(r"[^A-Za-z0-9]", "", c.get("cf") or "")[:28] or "99999999999")
    if c.get("cf") and not estero and re.fullmatch(r"[A-Z0-9]{11,16}", c["cf"]):  # se no lo SDI scarta tutto il file
        sotto(da, "CodiceFiscale", c["cf"])
    sotto(sotto(da, "Anagrafica"), "Denominazione", _testo_xml(c["nome"], 80))
    sede = sotto(ces, "Sede")
    sotto(sede, "Indirizzo", _testo_xml(c["indirizzo"], 60))
    sotto(sede, "CAP", c["cap"] if not estero else "00000")
    sotto(sede, "Comune", _testo_xml(c["comune"], 60))
    if c.get("provincia") and not estero:
        sotto(sede, "Provincia", c["provincia"])
    sotto(sede, "Nazione", c.get("nazione") or "IT")

    corpo = sotto(radice, "FatturaElettronicaBody")
    dg = sotto(sotto(corpo, "DatiGenerali"), "DatiGeneraliDocumento")
    sotto(dg, "TipoDocumento", "TD04" if doc["tipo"] == "nota" else "TD01")
    sotto(dg, "Divisa", "EUR")
    sotto(dg, "Data", doc["data"])
    sotto(dg, "Numero", numero_leggibile(doc))
    if tot["ritenuta"]:
        rit = sotto(dg, "DatiRitenuta")
        sotto(rit, "TipoRitenuta", doc["ritenuta"].get("tipo", "RT01"))
        sotto(rit, "ImportoRitenuta", _f2(tot["ritenuta"]))
        sotto(rit, "AliquotaRitenuta", _f2(doc["ritenuta"]["aliquota"]))
        sotto(rit, "CausalePagamento", doc["ritenuta"].get("causale") or "A")
    if tot["bollo"]:
        bollo = sotto(dg, "DatiBollo")
        sotto(bollo, "BolloVirtuale", "SI")
        sotto(bollo, "ImportoBollo", _f2(tot["bollo"]))
    if tot["contributo"]:
        cp = sotto(dg, "DatiCassaPrevidenziale")
        sotto(cp, "TipoCassa", doc["cassa"]["tipo"])
        sotto(cp, "AlCassa", _f2(doc["cassa"]["aliquota"]))
        sotto(cp, "ImportoContributoCassa", _f2(tot["contributo"]))
        sotto(cp, "ImponibileCassa", _f2(tot["compensi"]))
        sotto(cp, "AliquotaIVA", _f2(tot["cassa_iva"]))
        if tot["ritenuta"] and doc["cassa"]["tipo"] == "TC22":
            sotto(cp, "Ritenuta", "SI")
        if tot["cassa_natura"]:
            sotto(cp, "Natura", tot["cassa_natura"])
    sotto(dg, "ImportoTotaleDocumento", _f2(tot["totale"]))
    causali = [x for x in (doc.get("oggetto"), FRASE_FORFETTARIO if regime == "forfettario" else "") if x]
    for causale in causali:
        sotto(dg, "Causale", _testo_xml(causale, 200))
    if doc.get("rif_fattura"):
        fc = sotto(sotto(corpo.find("DatiGenerali"), "DatiFattureCollegate"), "IdDocumento", doc["rif_fattura"]["numero"])
        del fc

    beni = sotto(corpo, "DatiBeniServizi")
    righe = list(tot["righe"])
    if tot["bollo_al_cliente"]:  # il bollo addebitato al cliente e' una riga fuori campo IVA
        righe.append({"descrizione": "Imposta di bollo", "quantita": 1, "prezzo": tot["bollo_al_cliente"], "sconto": 0,
                      "iva": 0, "natura": "N1", "importo": tot["bollo_al_cliente"], "unita": ""})
    for n, r in enumerate(righe, 1):
        linea = sotto(beni, "DettaglioLinee")
        sotto(linea, "NumeroLinea", n)
        sotto(linea, "Descrizione", _testo_xml(r["descrizione"], 1000))
        # Nel file la quantita' non puo' avere il meno (lo schema non lo ammette, il prezzo si'): «-1 x 50» si scrive
        # «1 x -50», con lo stesso totale.
        q, prezzo = float(r["quantita"] or 0), float(r["prezzo"] or 0)
        if q < 0:
            q, prezzo = -q, -prezzo
        sotto(linea, "Quantita", _dec(q))
        unita = _ascii_xml(r.get("unita"), 10)
        if unita:
            sotto(linea, "UnitaMisura", unita)
        sotto(linea, "PrezzoUnitario", _dec(prezzo))
        if r.get("sconto"):
            sm = sotto(linea, "ScontoMaggiorazione")
            sotto(sm, "Tipo", "SC")
            sotto(sm, "Percentuale", _f2(r["sconto"]))
        sotto(linea, "PrezzoTotale", _f2(r["importo"]))
        sotto(linea, "AliquotaIVA", _f2(r["iva"]))
        if tot["ritenuta"] and r["descrizione"] != "Imposta di bollo" and (r["natura"] != "N1" or _conti(doc) == 1):
            sotto(linea, "Ritenuta", "SI")
        if r["natura"]:
            sotto(linea, "Natura", r["natura"])
    riepilogo = [dict(v) for v in tot["riepilogo"]]
    if tot["bollo_al_cliente"]:
        # Un riepilogo solo per aliquota e natura: se ci sono gia' righe N1, il bollo si somma a quello (prima ne
        # uscivano due uguali).
        gia_n1 = next((v for v in riepilogo if v["aliquota"] == 0 and v["natura"] == "N1"), None)
        if gia_n1:
            gia_n1["imponibile"] = _soldi(gia_n1["imponibile"] + tot["bollo_al_cliente"])
        else:
            riepilogo.append({"aliquota": 0, "natura": "N1", "imponibile": tot["bollo_al_cliente"], "imposta": 0})
    for v in riepilogo:
        rp = sotto(beni, "DatiRiepilogo")
        sotto(rp, "AliquotaIVA", _f2(v["aliquota"]))
        if v["natura"]:
            sotto(rp, "Natura", v["natura"])
        sotto(rp, "ImponibileImporto", _f2(v["imponibile"]))
        sotto(rp, "Imposta", _f2(v["imposta"]))
        if v["natura"]:
            sotto(rp, "RiferimentoNormativo", _testo_xml(
                "Art. 1 c. 54-89 L. 190/2014" if regime == "forfettario" and v["natura"] == "N2.2" else NATURE.get(v["natura"], ""), 100))
        elif v["aliquota"]:
            sotto(rp, "EsigibilitaIVA", "I")

    if doc["tipo"] == "fattura":
        pag = sotto(corpo, "DatiPagamento")
        sotto(pag, "CondizioniPagamento", "TP02")
        dp = sotto(pag, "DettaglioPagamento")
        sotto(dp, "ModalitaPagamento", "MP05")
        if doc.get("scadenza"):
            sotto(dp, "DataScadenzaPagamento", doc["scadenza"])
        # Totale meno ritenuta, SENZA togliere le note di credito venute dopo: il file si rifa' a ogni
        # scaricamento e deve restare uguale a quello mandato allo SDI.
        sotto(dp, "ImportoPagamento", _f2(_soldi(max(0.0, tot["totale"] - tot["ritenuta"]))))
        if a.get("iban"):
            sotto(dp, "IBAN", a["iban"])

    ET.indent(radice)
    dati = b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(radice, encoding="utf-8")
    nome = f"IT{a['piva']}_{progressivo_file(doc)}.xml"
    return nome, dati


# --- import dello storico: file XML di fatture (anche dentro uno ZIP, anche firmati .p7m) ----------------------
def _xml_da_byte(dati: bytes) -> bytes | None:
    inizio = dati.find(b"<?xml")
    if inizio < 0:
        inizio = dati.find(b"FatturaElettronica")
        inizio = dati.rfind(b"<", 0, inizio) if inizio > 0 else -1
    if inizio < 0:
        try:  # .p7m in base64
            import base64
            return _xml_da_byte(base64.b64decode(dati, validate=False))
        except Exception:  # noqa: BLE001
            return None
    fine = dati.rfind(b"FatturaElettronica>")
    return dati[inizio:fine + len(b"FatturaElettronica>")] if fine > inizio else None


def _senza_ns(el):
    for x in el.iter():
        if isinstance(x.tag, str) and "}" in x.tag:
            x.tag = x.tag.split("}", 1)[1]
    return el


def _con_lo_sconto(q: float, prezzo: float, totale_riga: str) -> tuple[float, float, float]:
    """Quantita', prezzo e sconto di una riga importata, in modo che il totale torni col PrezzoTotale del file
    (prima lo sconto si perdeva e i totali dell'archivio non tornavano). Se lo sconto non si puo' scrivere come
    percentuale (sconto in euro, maggiorazione), la riga diventa «1 x PrezzoTotale»."""
    # «nan», «inf» e numeri enormi come nelle righe scritte a mano (_pulisci_righe): un NaN nell'archivio non si
    # puo' spedire alla pagina, e l'elenco dei documenti non si aprirebbe piu'.
    if not all(math.isfinite(x) and abs(x) < 1e9 for x in (q, prezzo)):
        raise ValueError("numero non valido")
    try:
        totale = float(totale_riga)
    except ValueError:
        return q, prezzo, 0.0
    if not (math.isfinite(totale) and abs(totale) < 1e9):
        raise ValueError("numero non valido")
    pieno = q * prezzo
    # Anche quando e' l'arrotondamento a dare il totale del file (1,5 x 35,55 = 53,325, nel file 53,33): la riga
    # resta com'e', con la sua quantita' e il suo prezzo.
    if abs(pieno - totale) < 0.005 or abs(_soldi(pieno) - totale) < 0.005:
        return q, prezzo, 0.0
    if pieno and 0 <= totale / pieno < 1:
        for cifre in (0, 1, 2):  # prima lo sconto tondo (10), poi 12,5, poi 4,99: su una riga piccola il 10% diventava «10,01»
            sconto = round((1 - totale / pieno) * 100, cifre)
            if abs(_soldi(pieno * (1 - sconto / 100)) - totale) < 0.005:
                return q, prezzo, sconto
    return 1.0, totale, 0.0


XML_FATTURA = 5 * 1024 * 1024   # byte: quanto una fattura puo' pesare per lo SDI, coi suoi allegati
XML_APERTE = 150 * 1024 * 1024  # di tutte quelle di uno ZIP, una volta aperte
XML_PEZZI = 200_000             # tag, o attributi, di una fattura: con cosi' tanti non lo e'


def _fatture_nel_file(dati: bytes):
    """Gli XML di un file (uno, o uno ZIP che ne contiene tanti), uno alla volta: tutti insieme riempirebbero la memoria."""
    if dati[:2] != b"PK":
        if len(dati) > 2 * XML_FATTURA:
            raise ValueError("Questa fattura è troppo grande: se sono tante, mettile in uno ZIP.")
        yield dati
        return
    try:
        with argini.posto(media.MEMORIA_IMPORT), ufficio.apri_archivio(dati) as z:
            scelti = [i for i in z.infolist()[:5000] if i.file_size < XML_FATTURA and re.search(r"\.(xml|p7m)$", i.filename, re.I)
                      and i.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)]
            if sum(i.file_size for i in scelti) > XML_APERTE:
                raise ValueError("Lo ZIP è troppo grande: dividilo in più parti.")
            for info in scelti:
                with z.open(info) as f:
                    contenuto = f.read(XML_FATTURA + 1)  # mai oltre quello che dichiara
                if len(contenuto) <= XML_FATTURA:
                    yield contenuto
    except argini.TroppoGrande as exc:
        raise ValueError(f"Lo ZIP {exc}") from exc
    except (zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError, RuntimeError) as exc:  # rovinato, o con la password
        raise ValueError("Lo ZIP è rovinato, o ha una password.") from exc


def importa_storico(username: str, dati: bytes, nome: str = "") -> dict:
    """Dalle fatture XML vecchie: i clienti (nuovi) nella scheda Clienti e le fatture emesse nell'archivio, segnate
    come «Archivio». Le fatture ricevute (dai fornitori) si contano e basta."""
    t, liv = _permesso(username, "gestisce")
    _serve_attivo(t)  # a Team fermo non entrano documenti nuovi, nemmeno quelli vecchi (come l'import delle schede)
    piva = t["azienda"].get("piva", "")
    if not piva:
        raise ValueError("Prima metti la vostra partita IVA in Impostazioni › Dati dell'azienda.")
    esito = {"fatture": 0, "clienti_nuovi": 0, "ricevute": 0, "illeggibili": 0, "gia_presenti": 0}
    clienti = team_schede._leggi(t["id"], "clienti", "clienti")["righe"]
    conosciuti = {(r["valori"].get("piva") or r["valori"].get("cf") or r["valori"].get("nome", "")).upper() for r in clienti}
    # Solo fatture e note: i preventivi hanno una numerazione loro (il preventivo 7 non e' la fattura 7). Fatture e
    # note di credito si contano a parte, come fa lo SDI per i doppioni: in altri programmi la nota 1 e la fattura 1
    # dello stesso anno sono due documenti. Quelle fatte con Jack si riconoscono sia come «7» sia come «7/2026».
    documenti_esistenti = set()
    for d in _leggi(t["id"])["documenti"]:
        if d["tipo"] not in ("fattura", "nota") or not (d.get("numero_esterno") or d.get("numero")):
            continue
        documenti_esistenti.add((d["tipo"], d.get("anno"), str(d.get("numero_esterno") or d.get("numero"))))
        if not d.get("numero_esterno"):
            documenti_esistenti.add((d["tipo"], d.get("anno"), numero_leggibile(d)))
    nuovi_doc = media.Raccolta(team_schede._mid(t["id"], MODULO, ARCHIVIO))
    # si scrivono tutti insieme alla fine: prima ogni cliente riscriveva tutta la scheda
    clienti_nuovi = media.Raccolta(team_schede._mid(t["id"], "clienti", "clienti"))
    try:
        liv_clienti = team_schede._permesso(username, "clienti")[1]
    except ValueError:  # chi importa non ha il modulo Clienti: entrano solo le fatture
        liv_clienti = ""
    for grezzo in _fatture_nel_file(dati):
        corpo = _xml_da_byte(grezzo)
        if corpo and max(corpo.count(b"<"), corpo.count(b"=")) > XML_PEZZI:
            corpo = None
        try:
            radice = _senza_ns(ET.fromstring(corpo)) if corpo else None
        except ET.ParseError:
            radice = None
        if radice is None:
            esito["illeggibili"] += 1
            continue
        ced = radice.find(".//CedentePrestatore/DatiAnagrafici/IdFiscaleIVA/IdCodice")
        if ced is None or ced.text != piva:
            esito["ricevute"] += 1
            continue
        ces = radice.find(".//CessionarioCommittente")
        trova = lambda base, p: (base.findtext(p) or "").strip()[:1000] if base is not None else ""  # noqa: E731
        nome_cli = trova(ces, ".//Denominazione") or " ".join(x for x in (trova(ces, ".//Nome"), trova(ces, ".//Cognome")) if x)
        cliente = {"nome": nome_cli, "piva": trova(ces, ".//IdFiscaleIVA/IdCodice"), "cf": trova(ces, ".//CodiceFiscale"),
                   "indirizzo": trova(ces, ".//Sede/Indirizzo"), "cap": trova(ces, ".//Sede/CAP"),
                   "comune": trova(ces, ".//Sede/Comune"), "provincia": trova(ces, ".//Sede/Provincia"),
                   "nazione": trova(ces, ".//Sede/Nazione") or "IT", "sdi": trova(radice, ".//CodiceDestinatario")}
        chiave = (cliente["piva"] or cliente["cf"] or cliente["nome"]).upper()
        if chiave and chiave not in conosciuti and liv_clienti:
            conosciuti.add(chiave)
            try:
                pulite = team_schede._valori(t, "clienti", "clienti", liv_clienti, {
                    "nome": cliente["nome"] or chiave, "piva": cliente["piva"], "cf": cliente["cf"],
                    "indirizzo": cliente["indirizzo"], "cap": cliente["cap"], "comune": cliente["comune"],
                    "provincia": cliente["provincia"], "sdi": cliente["sdi"] if cliente["sdi"] not in ("0000000", "XXXXXXX", CODICE_SAN_MARINO) else "",
                    "paese": "" if cliente["nazione"] == "IT" else cliente["nazione"],
                    "tipo": "Azienda" if cliente["piva"] else "Privato"})
            except ValueError:
                pass
            else:
                ora = _adesso().isoformat(timespec="seconds")
                nuovo = {"id": uuid.uuid4().hex[:12], "valori": pulite, "creato": ora, "creato_da": username,
                         "modificato": ora, "modificato_da": username}
                clienti_nuovi.append(nuovo)
                cliente["id"] = nuovo["id"]
        for body in radice.findall("FatturaElettronicaBody"):
            numero, data_doc = trova(body, ".//DatiGeneraliDocumento/Numero"), trova(body, ".//DatiGeneraliDocumento/Data")
            anno = int(data_doc[:4]) if data_doc[:4].isdigit() else _oggi().year
            tipo = "nota" if trova(body, ".//TipoDocumento") == "TD04" else "fattura"
            if (tipo, anno, numero) in documenti_esistenti:
                esito["gia_presenti"] += 1
                continue
            documenti_esistenti.add((tipo, anno, numero))
            righe = []
            for ln in body.findall(".//DettaglioLinee"):
                try:
                    q, prezzo = float(trova(ln, "Quantita") or 1), float(trova(ln, "PrezzoUnitario") or 0)
                    q, prezzo, sconto = _con_lo_sconto(q, prezzo, trova(ln, "PrezzoTotale"))
                    righe.append({"descrizione": trova(ln, "Descrizione"), "quantita": q,
                                  "unita": trova(ln, "UnitaMisura")[:10], "prezzo": prezzo,
                                  "sconto": sconto, "iva": int(float(trova(ln, "AliquotaIVA") or 0)), "natura": trova(ln, "Natura")})
                except (ValueError, OverflowError):
                    continue
            righe = [r for r in righe if r["iva"] in ALIQUOTE and r["descrizione"]]
            nuovi_doc.append({"id": uuid.uuid4().hex[:12], "tipo": tipo, "stato": "storico", "numero": 0,
                              "numero_esterno": numero, "anno": anno, "data": data_doc, "cliente": cliente, "righe": righe,
                              "pagamenti": [], "note": "", "oggetto": "", "solleciti": [],
                              "creato": _adesso().isoformat(timespec="seconds"), "creato_da": username})
            esito["fatture"] += 1
    if clienti_nuovi:
        with team.serratura(t["id"]):
            scheda = team_schede._leggi(t["id"], "clienti", "clienti")
            clienti_nuovi = clienti_nuovi[:max(0, team_schede.MAX_RIGHE - len(scheda["righe"]))]
            if clienti_nuovi:
                scheda["righe"].extend(clienti_nuovi)
                team_schede._annota(scheda, username, f"ha importato {len(clienti_nuovi)} clienti dalle fatture vecchie")
                team_schede._scrivi(t["id"], "clienti", "clienti", scheda)
        esito["clienti_nuovi"] = len(clienti_nuovi)
    if nuovi_doc:
        with team.serratura(t["id"]):
            archivio = _leggi(t["id"])
            archivio["documenti"].extend(nuovi_doc[:MAX_DOCUMENTI - len(archivio["documenti"])])
            # la numerazione riparte dopo l'ultima importata: mai due fatture con lo stesso numero nello stesso anno
            for d in nuovi_doc:
                n = numero_progressivo(d.get("numero_esterno"), d.get("anno"))
                if n and d.get("anno"):
                    numeri = archivio["numeri"].setdefault(str(d["anno"]), {})
                    numeri["fattura"] = max(int(numeri.get("fattura", 0)), n)
            _annota(archivio, username, f"ha importato {len(nuovi_doc)} fatture vecchie")
            _scrivi(t["id"], archivio)
    return esito


# --- proposte di ogni giorno: solleciti, preventivi fermi ------------------------------------------------------
def proposte(t: dict, oggi: date | None = None) -> list[dict]:
    """Le cose che fanno entrare soldi, pronte da fare: Jack le propone, le persone decidono (niente parte da solo)."""
    oggi = oggi or _oggi()
    regime = t.get("azienda", {}).get("regime", "ordinario")
    uscita = []
    for d in _leggi(t["id"])["documenti"]:
        s = stato_attuale(d, regime, oggi)
        ultimo = max([x.get("quando", "") for x in d.get("solleciti", [])] or [""])
        if ultimo and (oggi - date.fromisoformat(ultimo[:10])).days < GIORNI_SOLLECITO:
            continue
        nome = d.get("cliente", {}).get("nome", "")
        if d["tipo"] == "fattura" and s == "scaduta":
            tot = totali(d, regime)
            giorni = (oggi - date.fromisoformat(d["scadenza"])).days
            uscita.append({"id": f"sollecito:{d['id']}", "tipo": "sollecito", "doc": d["id"], "cliente": nome,
                           "email": d.get("cliente", {}).get("email", ""), "importo": tot["resta"], "giorni": giorni,
                           "titolo": f"Sollecito a {nome}",
                           "dettaglio": f"Fattura {numero_leggibile(d)}: {euro(tot['resta'])}, scaduta da {giorni} {'giorno' if giorni == 1 else 'giorni'}",
                           "testo": testo_sollecito(t, d, tot["resta"], len(d.get("solleciti", [])))})
        elif d["tipo"] == "preventivo" and s == "mandato" and d.get("mandato"):
            giorni = (oggi - datetime.fromisoformat(d["mandato"]).date()).days
            if giorni >= GIORNI_PREVENTIVO_FERMO:
                uscita.append({"id": f"preventivo:{d['id']}", "tipo": "preventivo_fermo", "doc": d["id"], "cliente": nome,
                               "email": d.get("cliente", {}).get("email", ""), "giorni": giorni,
                               "importo": totali(d, regime)["totale"], "titolo": f"Risenti {nome}",
                               "dettaglio": f"Preventivo {numero_leggibile(d)} mandato {giorni} giorni fa, nessuna risposta",
                               "testo": testo_richiamo_preventivo(t, d)})
    return uscita


def testo_sollecito(t: dict, d: dict, importo: float, gia: int) -> str:
    a = t["azienda"]
    firma = a.get("ragione_sociale") or t["nome"]
    gentile = gia == 0
    return (f"Gentile {d.get('cliente', {}).get('nome', 'cliente')},\n\n"
            + ("forse è sfuggita: " if gentile else "le ricordiamo di nuovo che ")
            + f"la fattura n. {numero_leggibile(d)} del {_data_it(d['data'])}, di {euro(importo)}, era in scadenza il "
            f"{_data_it(d['scadenza'])} e non risulta ancora pagata.\n\n"
            + (f"Può fare il bonifico all'IBAN {a['iban']}, causale «Fattura {numero_leggibile(d)}».\n\n" if a.get("iban") else "")
            + "Se l'ha già pagata, non tenga conto di questo messaggio e ci scusi.\n\n"
            + f"Grazie,\n{firma}")


def testo_richiamo_preventivo(t: dict, d: dict) -> str:
    firma = t["azienda"].get("ragione_sociale") or t["nome"]
    return (f"Gentile {d.get('cliente', {}).get('nome', 'cliente')},\n\n"
            f"le scrivo per sapere se ha avuto modo di guardare il preventivo n. {numero_leggibile(d)} che le abbiamo mandato "
            f"il {_data_it(d.get('mandato', d['data']))}. Se ha domande o vuole cambiare qualcosa, siamo a disposizione.\n\n"
            f"Un saluto,\n{firma}")


def segna_proposta(username: str, pid: str, azione: str) -> None:
    """fatto: il sollecito e' partito (non si ripropone per 15 giorni). ignora: idem, senza contarlo."""
    t, liv = _permesso(username, "gestisce")
    _tipo, _, did = pid.partition(":")
    with team.serratura(t["id"]):
        dati = _leggi(t["id"])
        doc = _trova(dati, did, liv)
        doc.setdefault("solleciti", []).append({"quando": _oggi().isoformat(), "chi": username, "azione": azione})
        _scrivi(t["id"], dati)


def numeri_del_periodo(t: dict, dal: date, al: date) -> dict:
    """Per il resoconto: fatturato, incassato, preventivi, solleciti nel periodo (solo numeri misurati)."""
    regime = t.get("azienda", {}).get("regime", "ordinario")
    fatturato = incassato = recuperato = 0.0
    preventivi = accettati = solleciti = 0
    valore_accettati = 0.0
    for d in _leggi(t["id"])["documenti"]:
        giorno = date.fromisoformat((d.get("data") or "1970-01-01")[:10])
        if d["tipo"] == "fattura" and d["stato"] not in ("bozza", "storico", "scartata") and dal <= giorno <= al:
            fatturato += totali(d, regime)["imponibile"]
        if d["tipo"] == "nota" and d["stato"] == "emessa" and dal <= giorno <= al:
            fatturato -= totali(d, regime)["imponibile"]
        for p in d.get("pagamenti", []):
            if dal <= date.fromisoformat(p["data"]) <= al:
                incassato += p["importo"]
                if any(date.fromisoformat(s["quando"]) <= date.fromisoformat(p["data"]) and s.get("azione") == "fatto"
                       for s in d.get("solleciti", [])):
                    recuperato += p["importo"]
        solleciti += len([s for s in d.get("solleciti", []) if s.get("azione") == "fatto" and dal <= date.fromisoformat(s["quando"]) <= al])
        if d["tipo"] == "preventivo" and dal <= giorno <= al:
            preventivi += 1
            if d["stato"] in ("accettato", "fatturato"):
                accettati += 1
                valore_accettati += totali(d, regime)["imponibile"]
    return {"fatturato": _soldi(fatturato), "incassato": _soldi(incassato), "recuperato": _soldi(recuperato),
            "solleciti": solleciti, "preventivi": preventivi, "accettati": accettati, "valore_accettati": _soldi(valore_accettati)}
