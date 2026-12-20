"""I tuoi dati, al sicuro da soli: chi lo accende in Impostazioni › Privacy e sicurezza riceve ogni settimana, all'email
del suo account, una copia dei propri dati (lo stesso contenuto di «Scarica i miei dati») in un file zip.

Niente copie di tutti sul computer di qualcuno: ognuno riceve solo i suoi. Le chat protette dal PIN non partono
mai per email. Se l'invio email non e' configurato sul server, l'interruttore non compare."""
from __future__ import annotations

import io
import json
import sys
import time
import zipfile
from datetime import datetime, timezone

from . import email_sender, memoria, preferenze, registro, storage, users

OGNI = 7 * 24 * 3600
MAX_ZIP = 8 * 2**20  # i servizi email gratuiti accettano allegati fino a ~10 MB


def disponibile() -> bool:
    return bool(email_sender.servizio_configurato())


def dati_utente(user: str, con_protette: bool) -> dict:
    """Tutti i dati dell'utente (come «Scarica i miei dati»). Le chat protette dal PIN solo con con_protette."""
    from . import ai_router  # pesante: solo quando serve

    protette = storage.conv_bloccate(user)
    profilo = users.ottieni_utente(user) or {}
    chat, escluse = [], 0
    for c in storage.elenca_conversazioni(user):
        if c["id"] in protette and not con_protette:
            escluse += 1
            continue
        chat.append({
            "titolo": c["title"], "progetto": c.get("project_id"), "fissata": bool(c.get("pinned")),
            "messaggi": [{"ruolo": m["role"], "testo": m["content"]} for m in storage.tutti_messaggi(c["id"])],
        })
    progetti = [
        {"id": p["id"], "nome": p["name"], "istruzioni": p.get("instructions", "")}
        for p in storage.elenca_progetti(user) if not (p.get("locked") and not con_protette)
    ]
    return {
        "esportato_il": datetime.now(timezone.utc).isoformat(),
        "account": {"utente": user, "email": profilo.get("email"), "creato": profilo.get("created_at"),
                    "accesso_con": [k for k in ("google_sub", "apple_sub") if profilo.get(k)]},
        "preferenze": preferenze.ottieni(user),
        "memoria": [f["testo"] for f in memoria.elenca_fatti(ai_router._chiave_memoria(user))],
        "registro": registro.tutte(user),
        "progetti": progetti,
        "conversazioni": chat,
        "conversazioni_protette_escluse": escluse,
        "file_e_foto": "Allegati, foto e file creati sono nei messaggi come collegamenti /media/...: si aprono "
                       "dall'account finché esiste.",
        **_altri_dati(user),
    }


def _altri_dati(user: str) -> dict:
    """Il resto (art. 15 e 20 GDPR): promemoria, cose da ricordare, app collegate, dispositivi, piano, Team...
    Ogni parte per conto suo: se una non si legge, le altre arrivano lo stesso."""
    from . import connettori, crediti, dispositivi, promemoria, pubblicate, quotidiano, team

    def team_mio():
        t = team.di(user)
        if not t:
            return None
        return {"nome": t.get("nome"), "ruolo": team.ruolo(t, user),
                "nota": "I documenti del Team si scaricano da Impostazioni › Team › «Esporta tutto»."}

    parti = {
        "promemoria": lambda: promemoria.elenca(user, solo_da_fare=False),
        "cose_ricordate": lambda: quotidiano._leggi(user, "cose"),
        "schede_di_studio": lambda: quotidiano._leggi(user, "schede"),
        "app_online": lambda: pubblicate.elenca(user),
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


def zip_di(user: str) -> tuple[str, bytes]:
    dati = json.dumps(dati_utente(user, con_protette=False), ensure_ascii=False, indent=1).encode("utf-8")
    giorno = time.strftime("%Y-%m-%d")
    f = io.BytesIO()
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr(f"jack-i-miei-dati-{giorno}.json", dati)
    return f"jack-i-miei-dati-{giorno}.zip", f.getvalue()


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
    nome, dati = await asyncio.to_thread(zip_di, user)
    if len(dati) > MAX_ZIP:
        corpo = email_sender._pagina(
            "La copia dei tuoi dati", "I tuoi dati sono diventati troppo grandi per un'email: scaricali da Jack, in "
            "Impostazioni › Privacy e sicurezza › «Scarica i miei dati».")
        await email_sender.invia_email(email, "La copia settimanale dei tuoi dati di Jack", corpo)
    else:
        corpo = email_sender._pagina(
            "La copia dei tuoi dati", "Ecco la copia settimanale dei tuoi dati di Jack: account, preferenze, memoria, "
            "registro, progetti e chat (quelle protette dal PIN restano fuori). Tienila al sicuro.",
            nota="La spegni in Impostazioni › Privacy e sicurezza.")
        await email_sender.invia_email(email, "La copia settimanale dei tuoi dati di Jack", corpo, [(nome, dati)])
    return True


def _tocca(user: str) -> bool:
    ultimo = preferenze.interni(user).get("_backup_inviato") or 0
    return time.time() - float(ultimo) >= OGNI


def _segna(user: str) -> None:
    def scrivi(d: dict) -> None:
        d["_backup_inviato"] = int(time.time())
    preferenze.aggiorna_interni(user, scrivi)


async def giro() -> int:
    """Manda la copia a chi l'ha accesa e non la riceve da una settimana. Quante sono partite."""
    import asyncio

    if not disponibile():
        return 0
    partite = 0
    for user in await asyncio.to_thread(preferenze.utenti_con, "backup_settimanale"):
        try:
            if not await asyncio.to_thread(_tocca, user):
                continue
            if await manda(user):
                partite += 1
            await asyncio.to_thread(_segna, user)  # anche senza email: si riprova tra una settimana, non ogni ora
        except Exception as exc:  # noqa: BLE001 - un utente non deve fermare gli altri
            print(f"[backup] {user}: {exc!r}", file=sys.stderr)
    return partite
