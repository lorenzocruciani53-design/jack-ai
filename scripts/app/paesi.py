"""Jack locale: il paese dell'utente (scelto da lui o capito dal browser) e le cose pratiche di quel paese.

Per tutti i paesi Jack sa il nome, la valuta e il fuso; per alcuni (all'inizio Italia, Spagna, Francia, Germania,
Regno Unito, Stati Uniti) ha anche numeri utili, feste e scadenze tipiche. Le date delle scadenze possono cambiare
da un anno all'altro: Jack le controlla con la ricerca web prima di dare una data precisa.
"""
from __future__ import annotations

import re
from datetime import datetime

_RE_CODICE = re.compile(r"^[A-Z]{2}$")

# Valuta per paese (ISO 4217). Quelli non elencati: si chiede a Jack di saperla da se'.
VALUTE = {
    "IT": "EUR", "ES": "EUR", "FR": "EUR", "DE": "EUR", "PT": "EUR", "NL": "EUR", "BE": "EUR", "AT": "EUR",
    "IE": "EUR", "FI": "EUR", "GR": "EUR", "LU": "EUR", "SK": "EUR", "SI": "EUR", "EE": "EUR", "LV": "EUR",
    "LT": "EUR", "MT": "EUR", "CY": "EUR", "HR": "EUR", "SM": "EUR", "VA": "EUR", "MC": "EUR", "AD": "EUR",
    "GB": "GBP", "US": "USD", "CH": "CHF", "CA": "CAD", "AU": "AUD", "NZ": "NZD", "JP": "JPY", "CN": "CNY",
    "IN": "INR", "BR": "BRL", "MX": "MXN", "AR": "ARS", "PL": "PLN", "SE": "SEK", "NO": "NOK", "DK": "DKK",
    "CZ": "CZK", "HU": "HUF", "RO": "RON", "BG": "BGN", "TR": "TRY", "RU": "RUB", "UA": "UAH", "ZA": "ZAR",
    "KR": "KRW", "SG": "SGD", "HK": "HKD", "IL": "ILS", "AE": "AED", "SA": "SAR", "EG": "EGP", "MA": "MAD",
    "NG": "NGN", "KE": "KES", "CL": "CLP", "CO": "COP", "PE": "PEN", "TH": "THB", "ID": "IDR", "MY": "MYR",
    "PH": "PHP", "VN": "VND", "PK": "PKR", "BD": "BDT", "AL": "ALL", "RS": "RSD", "IS": "ISK",
}

# Il paese di partenza dal fuso del browser (solo i fusi che dicono il paese senza dubbi).
FUSI = {
    "Europe/Rome": "IT", "Europe/Madrid": "ES", "Atlantic/Canary": "ES", "Europe/Paris": "FR", "Europe/Berlin": "DE",
    "Europe/London": "GB", "Europe/Lisbon": "PT", "Europe/Amsterdam": "NL", "Europe/Brussels": "BE",
    "Europe/Vienna": "AT", "Europe/Zurich": "CH", "Europe/Dublin": "IE", "Europe/Athens": "GR",
    "Europe/Warsaw": "PL", "Europe/Stockholm": "SE", "Europe/Oslo": "NO", "Europe/Copenhagen": "DK",
    "Europe/Prague": "CZ", "Europe/Budapest": "HU", "Europe/Bucharest": "RO", "Europe/Sofia": "BG",
    "Europe/Istanbul": "TR", "Europe/Kyiv": "UA", "Europe/Kiev": "UA", "Europe/Moscow": "RU",
    "Europe/San_Marino": "SM", "Europe/Vatican": "VA", "Europe/Malta": "MT", "Europe/Helsinki": "FI",
    "Asia/Tokyo": "JP", "Asia/Shanghai": "CN", "Asia/Kolkata": "IN", "Asia/Seoul": "KR", "Asia/Singapore": "SG",
    "Asia/Hong_Kong": "HK", "Asia/Jerusalem": "IL", "Asia/Dubai": "AE", "Asia/Riyadh": "SA", "Africa/Cairo": "EG",
    "Africa/Casablanca": "MA", "Africa/Lagos": "NG", "Africa/Nairobi": "KE", "Africa/Johannesburg": "ZA",
    "America/Sao_Paulo": "BR", "America/Mexico_City": "MX", "America/Argentina/Buenos_Aires": "AR",
    "America/Bogota": "CO", "America/Lima": "PE", "America/Santiago": "CL", "Asia/Bangkok": "TH",
    "Asia/Jakarta": "ID", "Asia/Manila": "PH", "Asia/Karachi": "PK", "Asia/Dhaka": "BD",
    "America/New_York": "US", "America/Chicago": "US", "America/Denver": "US", "America/Los_Angeles": "US",
    "America/Phoenix": "US", "America/Anchorage": "US", "Pacific/Honolulu": "US", "America/Detroit": "US",
    "America/Toronto": "CA", "America/Vancouver": "CA", "America/Montreal": "CA", "America/Edmonton": "CA",
    "Australia/Sydney": "AU", "Australia/Melbourne": "AU", "Australia/Brisbane": "AU", "Australia/Perth": "AU",
    "Pacific/Auckland": "NZ",
}

# I paesi che Jack conosce nel dettaglio. Nomi in italiano (Jack li usa nelle istruzioni, non li mostra).
DETTAGLI: dict[str, dict] = {
    "IT": {
        "nome": "Italia", "fuso": "Europe/Rome",
        "numeri": "112 emergenze (unico europeo), 113 polizia, 115 vigili del fuoco, 118 ambulanza, 1515 emergenze "
                  "ambientali, 1522 antiviolenza e stalking",
        "feste": "1 gennaio, 6 gennaio, Pasquetta, 25 aprile, 1 maggio, 2 giugno, 15 agosto, 1 novembre, 8 dicembre, "
                 "25 e 26 dicembre (piu' il santo patrono della citta')",
        "scadenze": [
            "dichiarazione dei redditi (730 precompilato): di solito da fine aprile/maggio a fine settembre",
            "IMU sulle seconde case: acconto a meta' giugno, saldo a meta' dicembre",
            "bollo auto: ogni anno, nel mese di scadenza del bollo (cambia per auto e regione)",
            "revisione auto: la prima a 4 anni dall'immatricolazione, poi ogni 2 anni",
            "carta d'identita' elettronica: dura 10 anni per gli adulti (meno per i minori), si rinnova in Comune",
            "patente B: si rinnova ogni 10 anni fino a 50 anni, poi piu' spesso",
            "canone RAI: e' nella bolletta della luce",
        ],
        "servizi": "SPID o CIE per i servizi online della PA; app IO; pagoPA per pagare tributi e multe; Fascicolo "
                   "sanitario elettronico; CUP della propria regione per prenotare visite; INPS e Agenzia delle Entrate "
                   "online; Trenitalia e Italo per i treni",
    },
    "ES": {
        "nome": "Spagna", "fuso": "Europe/Madrid",
        "numeri": "112 emergenze, 091 Policia Nacional, 062 Guardia Civil, 061 emergenze sanitarie (in molte "
                  "comunita'), 016 violenza di genere",
        "feste": "1 gennaio, 6 gennaio, Venerdi' Santo, 1 maggio, 15 agosto, 12 ottobre, 1 novembre, 6 e 8 dicembre, "
                 "25 dicembre (piu' le feste della comunita' autonoma e del comune)",
        "scadenze": [
            "dichiarazione dei redditi (Renta): di solito da aprile a fine giugno",
            "ITV (revisione auto): la prima a 4 anni, poi ogni 2 anni, ogni anno dopo i 10 anni",
            "DNI: si rinnova ogni 5 o 10 anni secondo l'eta'",
        ],
        "servizi": "Cl@ve o certificato digitale per la PA online; Agencia Tributaria; Seguridad Social; cita previa "
                   "per gli appuntamenti negli uffici; Renfe per i treni",
    },
    "FR": {
        "nome": "Francia", "fuso": "Europe/Paris",
        "numeri": "112 emergenze, 15 SAMU (ambulanza), 17 polizia, 18 vigili del fuoco, 114 emergenze via SMS, "
                  "3919 violenza sulle donne",
        "feste": "1 gennaio, Lunedi' di Pasqua, 1 maggio, 8 maggio, Ascensione, Lunedi' di Pentecoste, 14 luglio, "
                 "15 agosto, 1 novembre, 11 novembre, 25 dicembre",
        "scadenze": [
            "dichiarazione dei redditi online: di solito tra aprile e inizio giugno (la data cambia per dipartimento)",
            "controle technique (revisione auto): il primo a 4 anni, poi ogni 2 anni",
            "taxe fonciere: di solito in autunno",
        ],
        "servizi": "FranceConnect per i servizi pubblici online; impots.gouv.fr; ameli.fr (Assurance Maladie); "
                   "ANTS per patente e documenti; SNCF Connect per i treni",
    },
    "DE": {
        "nome": "Germania", "fuso": "Europe/Berlin",
        "numeri": "112 vigili del fuoco e ambulanza, 110 polizia, 116117 guardia medica",
        "feste": "1 gennaio, Venerdi' Santo, Lunedi' di Pasqua, 1 maggio, Ascensione, Lunedi' di Pentecoste, "
                 "3 ottobre, 25 e 26 dicembre (piu' le feste del Land)",
        "scadenze": [
            "dichiarazione dei redditi (Steuererklaerung): se obbligatoria, di solito entro fine luglio dell'anno "
            "dopo (piu' tardi con un consulente)",
            "TUeV/HU (revisione auto): la prima a 3 anni, poi ogni 2 anni",
            "Personalausweis: dura 10 anni (6 sotto i 24 anni)",
        ],
        "servizi": "ELSTER per le tasse online; Buergeramt per documenti e residenza (con appuntamento); "
                   "Rundfunkbeitrag (canone); Deutsche Bahn per i treni",
    },
    "GB": {
        "nome": "Regno Unito", "fuso": "Europe/London",
        "numeri": "999 o 112 emergenze, 111 NHS per i problemi di salute non urgenti, 101 polizia non urgente",
        "feste": "in Inghilterra e Galles: 1 gennaio, Venerdi' Santo, Lunedi' di Pasqua, bank holiday di inizio e "
                 "fine maggio, bank holiday di fine agosto, 25 e 26 dicembre (Scozia e Irlanda del Nord ne hanno "
                 "alcune diverse)",
        "scadenze": [
            "Self Assessment online: entro il 31 gennaio, per l'anno fiscale chiuso il 5 aprile precedente",
            "MOT (revisione auto): ogni anno dopo i primi 3 anni",
            "TV Licence: si rinnova ogni anno",
        ],
        "servizi": "GOV.UK per i servizi pubblici; HMRC per le tasse; NHS App per il medico e le ricette; "
                   "National Rail per i treni",
    },
    "US": {
        "nome": "Stati Uniti", "fuso": "America/New_York",
        "numeri": "911 emergenze, 988 crisi e salute mentale, 211 servizi sociali locali",
        "feste": "festivita' federali: 1 gennaio, Martin Luther King Day (terzo lunedi' di gennaio), Presidents' Day "
                 "(terzo lunedi' di febbraio), Memorial Day (ultimo lunedi' di maggio), 19 giugno, 4 luglio, Labor "
                 "Day (primo lunedi' di settembre), Columbus/Indigenous Peoples' Day (secondo lunedi' di ottobre), "
                 "11 novembre, Thanksgiving (quarto giovedi' di novembre), 25 dicembre",
        "scadenze": [
            "dichiarazione dei redditi federale (IRS): di solito entro il 15 aprile (in molti stati anche quella "
            "statale)",
            "rinnovo della patente e della registrazione dell'auto: dipende dallo stato (DMV)",
        ],
        "servizi": "IRS.gov per le tasse; il DMV dello stato per patente e auto; USPS per posta e passaporti; "
                   "Amtrak per i treni",
    },
}


def valido(codice: str) -> bool:
    return bool(_RE_CODICE.match(codice or ""))


def da_fuso(fuso: str) -> str:
    """Il paese dal fuso del browser; '' se il fuso non lo dice con certezza."""
    return FUSI.get(fuso or "", "")


def valuta(codice: str) -> str:
    return VALUTE.get((codice or "").upper(), "")


def fuso_valido(fuso: str) -> bool:
    if not fuso or len(fuso) > 64:
        return False
    try:
        from zoneinfo import ZoneInfo
        ZoneInfo(fuso)
        return True
    except Exception:  # noqa: BLE001 - fuso sconosciuto
        return False


def prompt_per(prefs: dict, adesso: datetime | None = None) -> str:
    """Le righe da aggiungere alle istruzioni di Jack per il paese dell'utente ('' se non si sa)."""
    codice = str(prefs.get("paese") or "").upper()
    fuso = str(prefs.get("fuso") or "")
    if not valido(codice):
        return ""
    info = DETTAGLI.get(codice, {})
    nome = info.get("nome") or f"il paese con codice {codice}"
    righe = [f"\n\nPAESE DELL'UTENTE: vive in {nome} (codice {codice})."]
    if valuta(codice):
        righe.append(f"Valuta: {valuta(codice)}: i prezzi e i conti esprimili in questa valuta, se non chiede altro.")
    fuso = fuso if fuso_valido(fuso) else info.get("fuso", "")
    if fuso and fuso != "Europe/Rome":
        try:
            from zoneinfo import ZoneInfo
            ora = (adesso or datetime.now(ZoneInfo(fuso))).astimezone(ZoneInfo(fuso))
            righe.append(f"Il suo fuso orario e' {fuso}: li' adesso sono le {ora:%H:%M} del {ora:%d/%m/%Y}. Usa la "
                         "sua ora per «oggi», «stasera», «domani» e per i promemoria.")
        except Exception:  # noqa: BLE001
            pass
    righe.append("Quando parla di tasse, documenti, burocrazia, sanita', trasporti, numeri utili o feste, rispondi per "
                 "il SUO paese (leggi, enti, siti e numeri di li'), non per l'Italia se non vive in Italia.")
    if info:
        righe.append(f"Numeri utili: {info['numeri']}.")
        righe.append(f"Feste nazionali: {info['feste']}.")
        righe.append("Scadenze tipiche (le date esatte possono cambiare ogni anno: prima di dare una data precisa "
                     "controllala con la ricerca web): " + "; ".join(info["scadenze"]) + ".")
        righe.append(f"Servizi utili: {info['servizi']}.")
        righe.append("Se l'utente nomina una di queste scadenze o un documento in scadenza, offri di mettergli un "
                     "promemoria qualche giorno prima.")
    return " ".join(righe)
