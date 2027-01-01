"""I tuoi dati, al sicuro da soli: chi lo accende in Impostazioni › Privacy e sicurezza riceve ogni settimana, all'email
del suo account, una copia dei propri dati (lo stesso contenuto di «Scarica i miei dati») in un file zip.

Niente copie di tutti sul computer di qualcuno: ognuno riceve solo i suoi. Le chat protette dal PIN non partono
mai per email. Se l'invio email non e' configurato sul server, l'interruttore non compare.

In fondo al file: la copia di sicurezza di tutto il database, ogni notte, nell'archivio dei file (copia_database)."""
from __future__ import annotations

import gzip
import io
import json
import os
import re
import secrets
import sys
import tempfile
import time
import zipfile
from datetime import datetime, timedelta, timezone

from . import codice, email_limiti, email_sender, memoria, preferenze, progetti_vivi, registro, storage, users

OGNI = 7 * 24 * 3600
MAX_ZIP = 8 * 2**20  # i servizi email gratuiti accettano allegati fino a ~10 MB


def disponibile() -> bool:
    return bool(email_sender.servizio_configurato())


def scrivi_dati(user: str, con_protette: bool, file) -> None:
    """Tutti i dati dell'utente (come «Scarica i miei dati»), in JSON, dentro `file`. Le chat protette dal PIN solo con con_protette.
    Le chat si leggono e si scrivono una alla volta: tutte insieme, per chi ne ha tante, non starebbero in memoria."""
    from . import ai_router  # pesante: solo quando serve

    def json_di(dato) -> bytes:
        return json.dumps(dato, ensure_ascii=False, indent=1).encode("utf-8")
    protette = storage.conv_bloccate(user)
    profilo = users.ottieni_utente(user) or {}
    tutte = storage.elenca_conversazioni(user)
    chat = [c for c in tutte if con_protette or c["id"] not in protette]
    progetti = [
        {"id": p["id"], "nome": p["name"], "istruzioni": p.get("instructions", ""), **progetti_vivi.da_esportare(p["id"])}
        for p in storage.elenca_progetti(user) if not (p.get("locked") and not con_protette)
    ]
    dati = json_di({
        "esportato_il": datetime.now(timezone.utc).isoformat(),
        "account": {"utente": user, "email": profilo.get("email"), "creato": profilo.get("created_at"),
                    "accesso_con": [k for k in ("google_sub", "apple_sub") if profilo.get(k)]},
        "preferenze": preferenze.ottieni(user),
        "memoria": [f["testo"] for f in memoria.elenca_fatti(ai_router._chiave_memoria(user))],
        "registro": registro.tutte(user),
        "progetti": progetti,
        "conversazioni_protette_escluse": len(tutte) - len(chat),
        "file_e_foto": "Allegati, foto e file creati sono nei messaggi come collegamenti /media/...: si aprono "
                       "dall'account finché esiste.",
        **_altri_dati(user),
    })
    file.write(dati[:dati.rindex(b"}")].rstrip() + b',\n "conversazioni": [')  # l'ultima voce, scritta un pezzo alla volta
    for i, c in enumerate(chat):
        file.write((b",\n" if i else b"\n") + json_di({
            "titolo": c["title"], "progetto": c.get("project_id"), "fissata": bool(c.get("pinned")),
            "messaggi": [{"ruolo": m["role"], "testo": m["content"]} for m in storage.tutti_messaggi(c["id"])],
        }))
    file.write(b"],\n" + b' "file_dei_progetti": [')  # i file di Jack Code: anche questi un progetto alla volta
    primo = True
    for p in progetti:
        try:
            suoi = codice.tutti(user, p["id"])
        except Exception as exc:  # noqa: BLE001 - un progetto che non si legge non ferma gli altri
            print(f"[esporta] file del progetto {p['id']}: {exc!r}", file=sys.stderr)
            suoi = "non disponibile in questo momento"
        if suoi:
            file.write((b"\n" if primo else b",\n") + json_di({"progetto": p["id"], "nome": p["nome"], "file": suoi}))
            primo = False
    file.write(b"]\n}\n")


def _altri_dati(user: str) -> dict:
    """Il resto (art. 15 e 20 GDPR): promemoria, cose da ricordare, app collegate, dispositivi, piano, Team...
    Ogni parte per conto suo: se una non si legge, le altre arrivano lo stesso."""
    from . import connettori, crediti, dispositivi, promemoria, pubblicate, quotidiano, segnalazioni, team

    def team_mio():
        t = team.di(user)
        if not t:
            return None
        return {"nome": t.get("nome"), "ruolo": team.ruolo(t, user),
                "nota": "I documenti del Team si scaricano dalla pagina del Team, in Impostazioni › «Esporta tutto»."}

    def siti_e_lavori():
        from . import opere, siti_vivi
        return [{"nome": o["c"]["titolo"], "chiesto": o["chiesto"], "stato": o["stato"], "contenuti": o.get("p") or o["c"],
                 "richieste_ricevute": siti_vivi.richieste(user, o["id"], lette=False)} for o in opere.tutte(user).values()]

    def pagamenti_e_recessi():
        # Quello che si riconosce sulla ricevuta: i numeri interni di Stripe (id, pi) restano fuori.
        d = preferenze.interni(user)
        return {
            "acquisti": [{k: a[k] for k in ("quando", "centesimi", "crediti", "receduto", "crediti_resi") if k in a} for a in d.get("_acquisti") or []],
            "consensi": [{k: c[k] for k in ("quando", "cosa", "condizioni", "maggiorenne") if k in c} for c in d.get("_consensi") or []],
            "recessi": [{k: r[k] for k in ("quando", "contratto", "nome", "email", "dichiarazione", "rimborso", "rimborsato") if k in r}
                        for r in d.get("_recessi") or []],
        }

    parti = {
        "messaggi_all_assistenza": lambda: [{"quando": s["creata_at"], "tipo": s["tipo"], "testo": s["testo"], "da": s.get("dove") or ""}
                                            for s in segnalazioni.elenco(1000, username=user)],
        "pagamenti": pagamenti_e_recessi,
        "promemoria": lambda: promemoria.elenca(user, solo_da_fare=False),
        "cose_ricordate": lambda: quotidiano._leggi(user, "cose"),
        "schede_di_studio": lambda: quotidiano._leggi(user, "schede"),
        "abilita_di_jack": lambda: quotidiano._leggi(user, "abilita"),
        "app_online": lambda: pubblicate.elenca(user),
        "siti_e_lavori": siti_e_lavori,
        "app_collegate": lambda: [{"servizio": v["nome_servizio"], "account": v["account"], "dal": v["dal"]}
                                  for v in connettori.elenco(user)],
        "dispositivi": lambda: dispositivi.elenco(user, None),
        "piano_e_uso": lambda: crediti.stato(user),
        "team": team_mio,
    }
    uscita = {}
    for nome, leggi in parti.items():
        try:
            uscita[nome] = leggi()
        except Exception as exc:  # noqa: BLE001 - una parte che non si legge non ferma le altre
            print(f"[esporta] {nome}: {exc!r}", file=sys.stderr)
            uscita[nome] = "non disponibile in questo momento"
    return uscita


def zip_di(user: str) -> tuple[str, bytes | None]:
    """(nome, zip). None se e' troppo grande per un'email."""
    nome = f"jack-i-miei-dati-{time.strftime('%Y-%m-%d')}"
    voce = zipfile.ZipInfo(f"{nome}.json", time.localtime()[:6])
    voce.compress_type = zipfile.ZIP_DEFLATED
    with tempfile.TemporaryFile() as f:
        with zipfile.ZipFile(f, "w") as z, z.open(voce, "w", force_zip64=True) as dentro:
            scrivi_dati(user, False, dentro)
        if f.seek(0, io.SEEK_END) > MAX_ZIP:
            return f"{nome}.zip", None
        f.seek(0)
        return f"{nome}.zip", f.read()


def _email_di(user: str) -> str:
    u = users.ottieni_utente(user) or {}
    return (u.get("email") or "").strip() if users.email_confermata(u) else ""


def puo_attivarlo(user: str) -> str:
    """"" se si puo' accendere, altrimenti il motivo (detto all'utente)."""
    if not disponibile():
        return "L'invio delle email non e' attivo su questo Jack."
    if not _email_di(user):
        return "Serve un'email confermata nell'account (Impostazioni › Account)."
    return ""


async def manda(user: str) -> bool:
    """Prepara e manda la copia. True se partita."""
    import asyncio

    email = _email_di(user)
    if not email:
        return False
    email_limiti.controlla("comodo", email, user)  # se non puo' partire, non si leggono nemmeno tutti i suoi dati (ogni ora si riprova)
    nome, dati = await asyncio.to_thread(zip_di, user)
    if dati is None:
        corpo = email_sender._pagina(
            "La copia dei tuoi dati", "I tuoi dati sono diventati troppo grandi per un'email: scaricali da Jack, in "
            "Impostazioni › Privacy e sicurezza › «Scarica i miei dati».")
        dati_allegati = None
    else:
        corpo = email_sender._pagina(
            "La copia dei tuoi dati", "Ecco la copia settimanale dei tuoi dati di Jack: account, preferenze, memoria, "
            "registro, progetti e chat (quelle protette dal PIN restano fuori). Tienila al sicuro.",
            nota="La spegni in Impostazioni › Privacy e sicurezza.")
        dati_allegati = [(nome, dati)]
    with email_limiti.posto("comodo", email, user):
        await email_sender.invia_email(email, "La copia settimanale dei tuoi dati di Jack", corpo, dati_allegati)
    return True


def _tocca(user: str) -> bool:
    ultimo = preferenze.interni(user).get("_backup_inviato") or 0
    return time.time() - float(ultimo) >= OGNI


def _segna(user: str) -> None:
    def scrivi(d: dict) -> None:
        d["_backup_inviato"] = int(time.time())
    preferenze.aggiorna_interni(user, scrivi)


async def giro() -> int:
    """Manda la copia a chi l'ha accesa e non la riceve da una settimana. Quante sono partite.
    E' il giro di ogni ora del server: prima fa ripartire le eliminazioni di account rimaste a meta', e alla fine,
    di notte, fa la copia di sicurezza di tutto il database (se l'archivio dei file e' acceso)."""
    import asyncio

    try:
        from . import rotte_account  # qui e non in cima: si porta dietro mezzo Jack
        await rotte_account.riprendi_eliminazioni()
    except Exception as exc:  # noqa: BLE001 - non deve fermare le copie; si riprova tra un'ora
        print(f"[elimina-account] ripresa delle eliminazioni non riuscita: {exc!r}", file=sys.stderr)
    partite = 0
    if disponibile():
        for user in await asyncio.to_thread(preferenze.utenti_con, "backup_settimanale"):
            try:
                if not await asyncio.to_thread(_tocca, user):
                    continue
                if await manda(user):
                    partite += 1
                await asyncio.to_thread(_segna, user)  # anche senza email: si riprova tra una settimana, non ogni ora
            except email_limiti.TroppeEmail as exc:
                if exc.di_tutti:  # finite per oggi: chi resta la riceve a uno dei prossimi giri
                    break
            except Exception as exc:  # noqa: BLE001 - un utente non deve fermare gli altri
                print(f"[backup] {user}: {exc!r}", file=sys.stderr)
    try:
        await asyncio.to_thread(copia_database_se_tocca)  # in un thread a parte: Jack intanto risponde a tutti
    except Exception as exc:  # noqa: BLE001 - si riprova piu' tardi (vedi _tocca_copia_database)
        print(f"[copia-database] NON RIUSCITA: {exc!r}", file=sys.stderr, flush=True)
        await _avvisa_se_copia_ferma()
    try:
        from . import uso_gratis  # il Gratis vicino al limite delle AI gratuite: un'email all'assistenza
        await uso_gratis.controlla()
    except Exception as exc:  # noqa: BLE001 - si riprova tra un'ora
        print(f"[uso-gratis] controllo non riuscito: {exc!r}", file=sys.stderr)
    try:
        from . import posti  # i posti liberi a chi e' in lista d'attesa
        await posti.chiama()
    except Exception as exc:  # noqa: BLE001 - si riprova tra un'ora
        print(f"[posti] giro non riuscito: {exc!r}", file=sys.stderr)
    for cosa in ("posti", "segnalazioni"):  # quello che la Privacy promette di cancellare da solo
        try:
            from . import posti, segnalazioni
            await asyncio.to_thread(posti.pulisci if cosa == "posti" else segnalazioni.pulisci_dal_sito)
        except Exception as exc:  # noqa: BLE001 - si riprova tra un'ora
            print(f"[{cosa}] pulizia non riuscita: {exc!r}", file=sys.stderr)
    try:
        from . import avvisami  # Plus e' aperto: l'email a chi l'aveva chiesta
        await avvisami.manda()
    except Exception as exc:  # noqa: BLE001 - si riprova tra un'ora
        print(f"[avvisami] giro non riuscito: {exc!r}", file=sys.stderr)
    return partite


async def _avvisa_se_copia_ferma() -> None:
    """La copia di tutto il database non riesce da piu' di due giorni: un'email all'assistenza, al piu' una ogni tre
    giorni (una copia che smette di farsi in silenzio e' come non averla). Senza email configurata resta nei log."""
    import asyncio

    from . import config

    try:
        stato = await asyncio.to_thread(preferenze.interni, _STATO_COPIA)
        adesso = time.time()
        if adesso - float(stato.get("_fallita_dal") or adesso) < 2 * 86400:
            return
        if adesso - float(stato.get("_avvisato") or 0) < 3 * 86400 or not (config.SUPPORTO_EMAIL and disponibile()):
            return
        with email_limiti.posto("gestione", config.SUPPORTO_EMAIL):
            await email_sender.invia_avviso(
                config.SUPPORTO_EMAIL, "La copia di sicurezza del database non riesce", "Copia di sicurezza ferma",
                "Da più di due giorni Jack non riesce a fare la copia di sicurezza di tutto il database. Finché non "
                "riparte, l'ultima copia buona resta quella di prima: conviene guardare i log del server.",
                righe=[email_sender.sicuro(stato.get("_errore") or "errore non annotato")],
                nota="Jack riprova da solo due volte al giorno.")
        await asyncio.to_thread(preferenze.aggiorna_interni, _STATO_COPIA, lambda d: d.__setitem__("_avvisato", int(adesso)))
    except Exception as exc:  # noqa: BLE001 - si riprova al prossimo giro
        print(f"[copia-database] avviso all'assistenza non partito: {exc!r}", file=sys.stderr, flush=True)


# ---------------------------------------------------------------- copia di sicurezza di tutto il database
# Il piano gratuito di Supabase non fa copie: una cancellazione sbagliata dall'editor SQL, o una prova fatta per
# errore sul database vero, e chat e abbonamenti di tutti sono persi senza ritorno. Ogni notte Jack legge le tabelle,
# a pagine, e le salva compresse nell'archivio dei file (Cloudflare R2), in una cartella nuova; tiene le ultime 7.
# Usa solo le chiavi che ci sono gia' (database e archivio): senza l'archivio acceso non parte. Si spegne mettendo
# COPIA_DATABASE=0 tra le variabili del server.
# Limiti, da sapere: non e' la fotografia di un istante preciso (le tabelle si leggono una dopo l'altra mentre Jack
# lavora) e non contiene foto e allegati (solo il loro elenco). Le copie vere restano quelle del database (pg_dump,
# o il piano a pagamento di Supabase): questa e' la rete di sicurezza finche' non ci sono.
CARTELLA_COPIE = "copie-database/"
COPIE_DA_TENERE = 7
ORE_COPIA = (1, 2, 3, 4)            # ora UTC: in Italia tra le 2 e le 6 di notte
COPIA_LEGGERA = 100 * 2**20         # fino a 100 MB di dati una copia a notte; oltre, una ogni tre notti (il piano
#                                     gratuito del database ha un tetto al traffico del mese)
MAX_COPIA = 2**30                   # oltre 1 GB la copia si ferma e lo dice: a quel punto servono le copie vere
_PEZZO = 16 * 2**20                 # ogni file della copia: 16 MB di righe prima di comprimerle (uno solo in memoria)
_STATO_COPIA = "_copia_database"    # riga interna: {"_iniziata", "_finita", "_cartella", "_righe", "_peso", "_errore",
#                                     "_fallita_dal", "_avvisato"}
_NOME_COPIA = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z-[0-9a-f]{6}")
# (tabella, colonna che la ordina, colonne, righe per pagina): le righe pesanti si leggono a pagine piccole.
TABELLE_COPIA = (
    ("users", "username", "*", 500),
    ("preferenze_utente", "username", "*", 50),   # piano, crediti, Team... e la foto del profilo: righe grandi
    ("projects", "id", "*", 500),
    ("conversations", "id", "*", 1000),
    ("messages", "id", "*", 200),
    ("memorie_utente", "id", "*", 1000),
    ("promemoria", "id", "*", 1000),
    ("condivisioni", "token", "*", 1000),
    ("push_sottoscrizioni", "id", "*", 1000),
    ("segnalazioni", "id", "*", 200),
    ("file_codice", "id", "*", 50),
    ("media", "id", "id, username, content_type, created_at", 1000),  # solo l'elenco: il contenuto pesa troppo
)


def copia_database_attiva() -> bool:
    """La copia di tutto il database si puo' fare? Servono il database vero e l'archivio dei file, gia' accesi."""
    from . import archivio, config

    if os.environ.get("COPIA_DATABASE", "").strip().lower() in ("0", "no", "off", "false"):
        return False
    return bool(config.SUPABASE_URL and config.SUPABASE_KEY) and archivio.attivo()


def _tocca_copia_database(adesso: float | None = None) -> bool:
    """E' ora di fare la copia? Una a notte (una ogni tre se il database e' grande). La prima parte subito; una
    notte saltata (server fermo) si recupera appena si puo'; una copia non riuscita si riprova dopo due ore, e se
    non riesce da piu' di sei ore al piu' due volte al giorno (ogni tentativo rilegge il database: riprovare giorno
    e notte, per giorni, finirebbe il traffico gratuito del mese e fermerebbe Jack per tutti)."""
    if not copia_database_attiva():
        return False
    adesso = adesso or time.time()
    stato = preferenze.interni(_STATO_COPIA)
    fallita_dal = float(stato.get("_fallita_dal") or 0)
    attesa = (12 if fallita_dal and adesso - fallita_dal > 6 * 3600 else 2) * 3600
    if adesso - float(stato.get("_iniziata") or 0) < attesa:  # la sta facendo un altro server, o e' appena fallita
        return False
    finita = float(stato.get("_finita") or 0)
    pausa = (20 if float(stato.get("_peso") or 0) <= COPIA_LEGGERA else 68) * 3600
    if adesso - finita < pausa:
        return False
    return datetime.fromtimestamp(adesso, timezone.utc).hour in ORE_COPIA or adesso - finita > pausa + 16 * 3600


def copia_database_se_tocca() -> dict | None:
    """Fa la copia se e' ora, poi butta quelle vecchie. Ritorna il resoconto, o None se non toccava."""
    if not _tocca_copia_database():
        return None
    preferenze.aggiorna_interni(_STATO_COPIA, lambda d: d.__setitem__("_iniziata", int(time.time())))
    try:
        resoconto = copia_database()
    except Exception as exc:
        errore = repr(exc)[:300]

        def fallita(d: dict) -> None:
            d["_errore"] = errore
            d.setdefault("_fallita_dal", int(time.time()))  # da quando non riesce: dopo due giorni parte un avviso

        preferenze.aggiorna_interni(_STATO_COPIA, fallita)
        raise

    def fatta(d: dict) -> None:
        for k in ("_errore", "_fallita_dal", "_avvisato"):
            d.pop(k, None)
        d.update({"_finita": int(time.time()), "_cartella": resoconto["cartella"], "_righe": resoconto["righe"],
                  "_peso": resoconto["peso"]})

    preferenze.aggiorna_interni(_STATO_COPIA, fatta)
    print(f"[copia-database] fatta: {resoconto['righe']} righe, {resoconto['peso'] // 1024} KB, in "
          f"{resoconto['cartella']}" + ("" if resoconto["completa"] else " (NON COMPLETA: troppo grande)"),
          file=sys.stderr, flush=True)
    try:
        _butta_copie_vecchie()
    except Exception as exc:  # noqa: BLE001 - la copia di stanotte c'e': le vecchie si buttano domani
        print(f"[copia-database] copie vecchie non cancellate: {exc!r}", file=sys.stderr, flush=True)
    return resoconto


def _con_riprova(leggi, volte: int = 3):
    """Una lettura del database; se non risponde si riprova (dopo 1 e 3 secondi), poi l'errore sale."""
    for prova in range(volte):
        try:
            return leggi()
        except Exception:  # noqa: BLE001
            if prova == volte - 1:
                raise
            time.sleep(1 + 2 * prova)


def copia_database() -> dict:
    """Legge tutte le tabelle e le carica nell'archivio, in una cartella nuova (un file .jsonl.gz ogni 16 MB di righe:
    una riga del database per riga, in JSON). Alla fine scrive FATTO.json con quante righe ha ogni tabella: una
    cartella senza quel file e' una copia rimasta a meta' e non va usata. Ritorna lo stesso resoconto."""
    from supabase import create_client

    from . import archivio, config

    archivio.prepara()  # la prima volta su questo server: se il contenitore dei file non c'e' ancora, lo crea
    client = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)
    adesso = datetime.now(timezone.utc)
    cartella = f"{CARTELLA_COPIE}{adesso.strftime('%Y-%m-%dT%H-%M-%SZ')}-{secrets.token_hex(3)}/"
    resoconto = {"cartella": cartella, "iniziata": adesso.isoformat(), "tabelle": {}, "righe": 0, "peso": 0,
                 "completa": True, "nota": "media: solo l'elenco dei file, non il contenuto"}
    for tabella, chiave, colonne, per_pagina in TABELLE_COPIA:
        if resoconto["peso"] >= MAX_COPIA:
            resoconto["completa"] = False
            break
        try:
            esito = _copia_tabella(client, cartella, tabella, chiave, colonne, per_pagina, MAX_COPIA - resoconto["peso"])
        except Exception as exc:  # noqa: BLE001
            if getattr(exc, "code", "") not in ("PGRST205", "42P01"):
                raise  # il database non risponde: la copia non vale, si riprova piu' tardi
            # La tabella non e' mai stata creata su questo database (schema.sql non rieseguito): le altre si copiano.
            esito = {"righe": 0, "file": 0, "peso": 0, "tutta": True, "manca": True}
        resoconto["tabelle"][tabella] = esito
        resoconto["righe"] += esito["righe"]
        resoconto["peso"] += esito["peso"]
        resoconto["completa"] &= esito["tutta"]
    resoconto["finita"] = datetime.now(timezone.utc).isoformat()
    archivio.carica(cartella + ("FATTO.json" if resoconto["completa"] else "INCOMPLETA.json"),
                    json.dumps(resoconto, ensure_ascii=False, indent=1).encode("utf-8"), "application/json")
    return resoconto


def _copia_tabella(client, cartella: str, tabella: str, chiave: str, colonne: str, per_pagina: int, resta: int) -> dict:
    """Una tabella, a pagine, in ordine di chiave: ogni pagina riparte da dopo l'ultima riga letta, cosi' le righe
    aggiunte o tolte intanto non ne fanno saltare o ripetere altre. In memoria c'e' una pagina sola alla volta."""
    from . import archivio

    righe = parti = peso = nel_pezzo = 0
    ultimo = None
    corpo = io.BytesIO()
    compresso = gzip.GzipFile(fileobj=corpo, mode="wb", compresslevel=5)

    def chiudi_pezzo() -> None:
        nonlocal corpo, compresso, parti, nel_pezzo
        compresso.close()
        parti += 1
        archivio.carica(f"{cartella}{tabella}-{parti:04d}.jsonl.gz", corpo.getvalue(), "application/gzip")
        corpo = io.BytesIO()
        compresso = gzip.GzipFile(fileobj=corpo, mode="wb", compresslevel=5)
        nel_pezzo = 0

    def pagina_dopo(da) -> list:
        q = client.table(tabella).select(colonne).order(chiave).limit(per_pagina)
        return (q.gt(chiave, da) if da is not None else q).execute().data or []

    tutta = True
    while True:
        pagina = _con_riprova(lambda: pagina_dopo(ultimo))
        for r in pagina:
            riga = (json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
            compresso.write(riga)
            nel_pezzo += len(riga)
            peso += len(riga)
        righe += len(pagina)
        if nel_pezzo >= _PEZZO:
            chiudi_pezzo()
        if not pagina:  # si va avanti fino alla pagina vuota: il database puo' dare meno righe di quelle chieste
            break
        if peso >= resta:  # troppo grande per questo modo di fare le copie: ci si ferma, e resta scritto
            tutta = False
            break
        ultimo = pagina[-1][chiave]
        time.sleep(0.05)  # un respiro tra una pagina e l'altra: il server intanto deve rispondere a chi lo usa
    if nel_pezzo:
        chiudi_pezzo()
    return {"righe": righe, "file": parti, "peso": peso, "tutta": tutta}


def _butta_copie_vecchie() -> int:
    """Tiene le ultime 7 copie finite; butta le altre e quelle rimaste a meta' da piu' di due giorni. Tocca solo le
    cartelle create da copia_database (quelle col nome fatto di data e ora). Ritorna quanti file ha cancellato."""
    from . import archivio

    cartelle: dict[str, list[str]] = {}
    for chiave, _ in archivio.elenca(CARTELLA_COPIE):
        nome = chiave[len(CARTELLA_COPIE):].split("/", 1)[0]
        if _NOME_COPIA.fullmatch(nome):
            cartelle.setdefault(nome, []).append(chiave)
    finite = sorted(n for n, chiavi in cartelle.items() if f"{CARTELLA_COPIE}{n}/FATTO.json" in chiavi)
    da_tenere = set(finite[-COPIE_DA_TENERE:])
    limite = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%dT%H-%M-%SZ")
    via = [c for nome, chiavi in cartelle.items()
           if nome not in da_tenere and (nome in finite or nome < limite) for c in chiavi]
    archivio.elimina(via)
    return len(via)


def copie_database() -> list[str]:
    """Le cartelle delle copie finite che ci sono nell'archivio, dalla piu' vecchia alla piu' recente."""
    from . import archivio

    return sorted(chiave[:-len("FATTO.json")] for chiave, _ in archivio.elenca(CARTELLA_COPIE)
                  if chiave.endswith("/FATTO.json"))


def leggi_copia(cartella: str, tabella: str):
    """Le righe di una tabella da una copia, una alla volta: per controllarla o per rimettere a posto i dati."""
    from . import archivio

    for chiave, _ in sorted(archivio.elenca(f"{cartella}{tabella}-")):
        dati = archivio.scarica(chiave)
        if dati is None:
            raise RuntimeError(f"manca un pezzo della copia: {chiave}")
        for riga in gzip.decompress(dati).split(b"\n"):
            if riga:
                yield json.loads(riga)
