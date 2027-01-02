"""Pagamenti di Jack con Stripe: credito (credito.py), ricarica automatica e abbonamenti che si rinnovano da soli.
Jack non vede mai la carta: la scrive l'utente sulle pagine di Stripe.

Ogni pezzo, come in Claude:
1. CREDITO in euro, con qualunque piano (credito.py: a cosa serve e quanto costa ogni lavoro): una ricarica da 5, 10 o 25 €.
   Si apre la pagina di pagamento di Stripe col prezzo deciso QUI (mai quello mandato dal browser); pagato, il credito
   si aggiunge una volta sola (crediti.accredita_pagamento), sia dall'avviso di Stripe sia dal ritorno in chat.
2. RICARICA DA SOLA: sotto 2 € ne aggiunge 10, con la carta salvata (pagamento «off_session») e mai oltre il massimo del
   mese che l'utente si e' dato (vale anche per le ricariche a mano). Una alla volta. Se la banca rifiuta o chiede una
   conferma, si spegne e Jack lo dice in chat.
   La carta si salva una volta sulla pagina di Stripe (Checkout «setup»), oppure e' quella dell'abbonamento.
3. ABBONAMENTO Plus/Pro/Max al mese (Checkout «subscription»): si rinnova da solo (lo fa Stripe); «Disdici» con un
   clic (resta fino alla fine del mese pagato, poi Gratis); cambio di piano: verso l'alto si paga subito solo la
   differenza per i giorni che restano, verso il basso il piano pagato resta fino alla fine del mese. «Carta e
   fatture» apre il portale clienti di Stripe. Il piano che vale lo calcola piani.piano_abbonamento.
4. AVVISI DI STRIPE (webhook /api/pagamenti/stripe, firmato): per gli abbonamenti Jack rilegge da Stripe lo stato
   vero (gli avvisi possono arrivare in disordine) e allinea i suoi dati. Al ritorno dalle pagine di Stripe chiede
   lui com'e' andata, cosi' funziona anche se l'avviso tarda; e se un rinnovo non arriva, chiede lui (sincronizza).

Dati salvati in preferenze.interni: «_stripe» {cliente, carta}, «_abbonamento», «_ricarica» (scelte e spesa del
mese, vedi crediti.ricarica), «_pagamenti» (pagamenti gia' accreditati), «_da_dire» (avvisi per la chat).

Da impostare sul server: STRIPE_SECRET_KEY (sk_test_... per provare, sk_live_... per i soldi veri) e
STRIPE_WEBHOOK_SECRET (whsec_...). Nella dashboard di Stripe: il webhook verso /api/pagamenti/stripe con gli
eventi in EVENTI, e il portale clienti (Impostazioni › Billing › Customer portal) salvato almeno una volta.
Senza STRIPE_SECRET_KEY i pagamenti restano «In arrivo».

5. LEGGE (Codice del consumo): chi vende si fa riconoscere (TITOLARE_NOME, TITOLARE_INDIRIZZO, TITOLARE_PIVA,
   SUPPORTO_EMAIL: senza, con una chiave sk_live_ i pagamenti restano spenti); prima di pagare un abbonamento nuovo,
   dei crediti o di accendere la ricarica la persona spunta che vuole iniziare subito (art. 59: cosi' se recede paga
   solo quello che ha usato; si salva in «_consensi»); dopo arriva l'email con le condizioni (supporto durevole);
   entro 14 giorni c'e' «Recedi dal contratto qui» (art. 54-bis, dal 19 giugno 2026): chiude subito, rimborsa la
   parte non usata e manda la ricevuta con data e ora. Acquisti di crediti in «_acquisti», recessi in «_recessi».
"""
from __future__ import annotations

import asyncio
import contextlib
import hashlib
import hmac
import math
import os
import re
import time
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import httpx

from . import config, conferme, crediti, email_limiti, email_sender, play_store, piani, preferenze, users
from . import ambiente_prova  # Jack di prova: solo le chiavi di prova di Stripe

API = "https://api.stripe.com/v1"
# Forma delle risposte fissata: se Stripe esce con una versione nuova, Jack continua a leggere le stesse cose.
VERSIONE = "2025-03-31.basil"
PROVA_MINIMA = timedelta(hours=49)  # Stripe: la fine della prova almeno 48 ore avanti (piu' un'ora di margine)
TOLLERANZA_FIRMA = 300  # secondi: un avviso piu' vecchio e' un tentativo di riusarlo
EVENTI = (
    "checkout.session.completed", "checkout.session.async_payment_succeeded",
    "customer.subscription.created", "customer.subscription.updated", "customer.subscription.deleted",
    "customer.subscription.pending_update_applied", "customer.subscription.pending_update_expired",
    "invoice.paid", "invoice.payment_failed",
    "payment_intent.succeeded", "payment_intent.payment_failed",
    "customer.updated",
    "charge.refunded", "charge.dispute.created",
    "invoice.upcoming",
)
STATI_VIVI = ("active", "trialing", "past_due")  # abbonamento in piedi (past_due: Stripe sta riprovando a incassare)
MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
        "novembre", "dicembre")
MARCHE = {"visa": "Visa", "mastercard": "Mastercard", "amex": "American Express", "maestro": "Maestro",
          "discover": "Discover", "jcb": "JCB", "unionpay": "UnionPay", "diners": "Diners", "cartes_bancaires": "Carte Bancaire"}
METODI = {"sepa_debit": "Addebito SEPA", "paypal": "PayPal", "link": "Link", "revolut_pay": "Revolut Pay",
          "amazon_pay": "Amazon Pay", "klarna": "Klarna"}
PERCHE = {
    "authentication_required": "la banca chiede una conferma che si può dare solo con te presente.",
    "insufficient_funds": "sulla carta non ci sono fondi sufficienti.",
    "expired_card": "la carta è scaduta.",
    "incorrect_cvc": "la carta è stata rifiutata.",
    "card_declined": "la carta è stata rifiutata.",
    "do_not_honor": "la carta è stata rifiutata.",
    "generic_decline": "la carta è stata rifiutata.",
    "senza_carta": "non c'è una carta salvata.",
}
_trasporto = None  # nei test: un httpx.MockTransport al posto di Stripe
_PREZZI: dict[str, str] = {}  # lookup_key -> id del prezzo su Stripe (si cerca una volta sola)
_COMPITI: set = set()  # lavori in sottofondo ancora vivi (se no Python li butterebbe a meta')


class PagamentoError(Exception):
    """Qualcosa non e' andato: il messaggio e' per l'utente."""


class ErroreStripe(PagamentoError):
    """Risposta d'errore di Stripe (stato HTTP e codice, es. card_declined) o Stripe irraggiungibile (codice «rete»)."""

    def __init__(self, messaggio: str, stato: int = 0, codice: str = ""):
        super().__init__(messaggio)
        self.stato, self.codice = stato, codice


GIORNI_RECESSO = 14
VERSIONE_CONDIZIONI = "2026-12-27"  # data delle Condizioni di vendita (/vendita)
CONSENSO_MANCANTE = ("Per continuare spunta la casella: serve il tuo permesso per iniziare subito "
                     "(se poi cambi idea entro 14 giorni, paghi solo quello che hai usato).")


def _env(nome: str) -> str:
    return os.environ.get(nome, "").strip()


def venditore() -> dict:
    """Chi vende (mostrato in /vendita e nelle email): letto ogni volta, cosi' si cambia senza riavviare."""
    return {"nome": _env("TITOLARE_NOME"), "indirizzo": _env("TITOLARE_INDIRIZZO"), "piva": _env("TITOLARE_PIVA"),
            "email": _env("SUPPORTO_EMAIL"), "pec": _env("TITOLARE_PEC"), "rea": _env("TITOLARE_REA")}


def venditore_pronto() -> bool:
    v = venditore()
    return all(v[k] for k in ("nome", "indirizzo", "piva", "email"))


def attivi() -> bool:
    """Pagamenti accesi: c'e' la chiave di Stripe e, se e' quella dei soldi veri, anche chi vende e il segreto degli
    avvisi di Stripe (senza, i pagamenti andrebbero a buon fine ma Jack non saprebbe mai di rinnovi e rimborsi)."""
    chiave = _env("STRIPE_SECRET_KEY")
    if not chiave or not ambiente_prova.chiave_stripe_permessa(chiave):  # Jack di prova: mai i soldi veri
        return False
    if chiave.startswith(("sk_live_", "rk_live_")):
        return venditore_pronto() and bool(_env("STRIPE_WEBHOOK_SECRET"))
    return True


def _solo_prove_per(username: str) -> bool:
    """Con la chiave di PROVA di Stripe (sk_test_) su Jack online la carta finta 4242 darebbe a chiunque un
    piano vero. Li' i pagamenti di prova li fanno solo gli amministratori (o i nomi in STRIPE_PROVA_PER);
    sul proprio PC (JACK_PERSONALE=1) tutti, perche' e' un banco di prova."""
    chiave = _env("STRIPE_SECRET_KEY")
    if not chiave or chiave.startswith(("sk_live_", "rk_live_")) or os.environ.get("JACK_PERSONALE") == "1":
        return False
    if ambiente_prova.attivo():  # il Jack di prova e' un banco di prova: la carta finta la usano tutti
        return False
    ammessi = {x.strip().lower() for x in _env("STRIPE_PROVA_PER").split(",") if x.strip()}
    return not ("*" in ammessi or piani.amministratore(username) or username.lower() in ammessi)


def _controlla_attivi(username: str) -> None:
    if not attivi():
        raise PagamentoError("I pagamenti non sono ancora attivi.")
    if _solo_prove_per(username):
        raise PagamentoError("I pagamenti non sono ancora aperti: arrivano presto.")


def _controlla_vendita() -> None:
    """Coi soldi veri non si vende niente finche' manca il cervello a pagamento (ANTHROPIC_API_KEY): chi paga avrebbe le stesse
    risposte di Gratis. Solo per chi COMPRA: disdire, scendere di piano e spegnere la ricarica si puo' sempre. Dall'app del Play Store non si compra."""
    if play_store.qui():
        raise PagamentoError(play_store.NON_SI_COMPRA)
    if _env("STRIPE_SECRET_KEY").startswith(("sk_live_", "rk_live_")) and not piani.ragionamento_profondo_attivo():
        raise PagamentoError("Gli abbonamenti non sono ancora aperti: arrivano presto.")


def si_compra(username: str) -> bool:
    """Questa persona puo' comprare adesso? Con la chiave di prova solo chi fa le prove: agli altri niente prezzi ne' «Abbonati»."""
    try:
        _controlla_attivi(username)
        _controlla_vendita()
    except PagamentoError:
        return False
    return True


def vendita_aperta() -> bool:
    """Chiunque puo' abbonarsi davvero adesso: Stripe acceso, chi vende scritto per intero, il cervello a pagamento, e non con la
    chiave di prova. Finche' e' falso la prova di Plus ha l'uso di Gratis (crediti «plus_prova») e si puo' chiedere di essere
    avvisati quando apre (avvisami.py)."""
    return attivi() and venditore_pronto() and piani.ragionamento_profondo_attivo() and not _solo_prove_per("")


def manca_venditore() -> bool:
    """Stripe c'e' ma mancano i dati di chi vende: lo vede chi gestisce Jack in Impostazioni › Piano."""
    return bool(_env("STRIPE_SECRET_KEY")) and not attivi()


_ARCHIVIO_LEGALE = "_archivio_legale"  # «utente» interno: le prove dei pagamenti degli account eliminati
ANNI_PROVE = 10


def _fra_anni(da: datetime, anni: int) -> datetime:
    """Lo stesso giorno di tanti anni dopo: a 365 giorni l'anno, in dieci anni se ne perdono due o tre. Dal 29 febbraio, il 1° marzo."""
    try:
        return da.replace(year=da.year + anni)
    except ValueError:
        return da.replace(year=da.year + anni, month=3, day=1)


def conserva_prove_legali(username: str) -> bool:
    """Account eliminato: le prove di consensi, acquisti, abbonamento e recessi restano, separate, per 10 anni
    (art. 2220 del Codice civile; servono anche in caso di contestazione). Prima sparivano con l'account.
    Niente chat o altro: solo quello che dice chi ha pagato cosa e quando."""
    d = preferenze.interni(username)
    prove = {k[1:]: d[k] for k in ("_consensi", "_acquisti", "_recessi") if d.get(k)}
    ab = d.get("_abbonamento") or {}
    cliente = (d.get("_stripe") or {}).get("cliente")
    if not prove and not ab.get("id") and not cliente:
        return False
    adesso = datetime.now(timezone.utc)
    voce = {"username": username, "email": (users.ottieni_utente(username) or {}).get("email") or "",
            "eliminato": adesso.isoformat(), "fino": _fra_anni(adesso, ANNI_PROVE).isoformat(),
            "cliente_stripe": cliente or "", **prove}
    if ab.get("id"):
        voce["abbonamento"] = {k: ab.get(k) for k in ("id", "piano", "inizio", "fine", "stato", "prezzo")}

    def metti(dati: dict) -> None:
        voci = {k: v for k, v in (dati.get("_voci") or {}).items() if str(v.get("fino") or "") > adesso.isoformat()}
        voci[f"{username}|{adesso.isoformat()}"] = voce
        dati["_voci"] = voci

    preferenze.aggiorna_interni(_ARCHIVIO_LEGALE, metti)
    return True


def _registra_consenso(username: str, cosa: str) -> str:
    """«Voglio iniziare subito»: quando e su quali condizioni (serve come prova, art. 59 del Codice del consumo)."""
    quando = datetime.now(timezone.utc).isoformat()

    def metti(d: dict) -> None:
        voci = [v for v in (d.get("_consensi") or []) if isinstance(v, dict)]
        # Con la stessa casella dichiara di avere 18 anni o il permesso di un genitore (dai 14 anni si entra in
        # Jack, ma un contratto a pagamento lo fa un maggiorenne).
        voci.append({"cosa": cosa, "quando": quando, "condizioni": VERSIONE_CONDIZIONI, "maggiorenne": True})
        d["_consensi"] = voci[-50:]

    _aggiorna(username, metti)
    return quando


def _manda_email(username: str, oggetto: str, titolo: str, testo: str, righe: list[str] | None = None,
                 nota: str = "", base: str = "", a: str = "", copia_assistenza: str | bool = False) -> None:
    """Email su abbonamento, acquisti e recesso (in sottofondo: il pagamento non aspetta). Con le condizioni."""
    if not email_sender.servizio_configurato():
        return
    link = f"{_indirizzo(base)}/vendita"

    async def via() -> None:
        email = a or await asyncio.to_thread(conferme.email_di, username)
        if email:
            with email_limiti.posto("pagamento", email, username):
                await email_sender.invia_avviso(email, oggetto, titolo, testo, righe, link, "Condizioni di vendita", nota)
        supporto = _env("SUPPORTO_EMAIL")
        if copia_assistenza and supporto and supporto.lower() != (email or "").lower():
            extra = copia_assistenza if isinstance(copia_assistenza, str) else ""
            with email_limiti.posto("gestione", supporto):
                await email_sender.invia_avviso(supporto, f"[Copia per l'assistenza] {oggetto}", titolo,
                                                f"Utente: <strong>{email_sender.sicuro(username)}</strong>. {testo}", righe,
                                                nota=extra or nota)

    email_sender.in_sottofondo(via())


def _nota_recesso(fino: str) -> str:
    return (f"Puoi cambiare idea fino al {fino}: in Impostazioni › Piano trovi «Recedi dal contratto qui». "
            "Ti rimborsiamo la parte che non hai usato. Le condizioni complete sono nel link qui sopra; "
            "salva questa email, vale come conferma del contratto.")


def _chiave(cosa: str) -> str:
    """Chiave anti-doppione (Idempotency-Key) nuova per ogni operazione. Stripe ricorda una chiave per 24 ore: se
    contenesse solo il nome, un account eliminato e ricreato con lo stesso nome nello stesso giorno riceverebbe le
    risposte di quello vecchio (per esempio un addebito già fatto, mai pagato dal nuovo)."""
    return f"jack-{cosa}-{uuid.uuid4().hex}"


async def _stripe(metodo: str, percorso: str, dati=None, chiave_unica: str | None = None) -> dict:
    """Una richiesta a Stripe. chiave_unica (Idempotency-Key): se la rete cade, si riprova con la stessa chiave e
    Stripe non fa mai la stessa cosa due volte (niente doppi addebiti). Le letture si riprovano sempre."""
    chiave = os.environ.get("STRIPE_SECRET_KEY", "").strip()
    if not chiave:
        raise PagamentoError("I pagamenti non sono ancora attivi.")
    if not ambiente_prova.chiave_stripe_permessa(chiave):
        raise PagamentoError("Nel Jack di prova si paga solo con le chiavi di prova di Stripe.")
    intestazioni = {"Authorization": f"Bearer {chiave}", "Stripe-Version": VERSIONE}
    if chiave_unica:
        intestazioni["Idempotency-Key"] = chiave_unica
    tentativi = 3 if (chiave_unica or metodo == "GET") else 1
    for n in range(tentativi):
        try:
            async with httpx.AsyncClient(base_url=API, timeout=20, transport=_trasporto) as client:
                if metodo == "GET":
                    r = await client.get(percorso, params=dati, headers=intestazioni)
                else:
                    r = await client.request(metodo, percorso, data=dati, headers=intestazioni)
            break
        except httpx.HTTPError as exc:
            if n + 1 == tentativi:
                print(f"[pagamenti] Stripe non risponde ({metodo} {percorso}): {exc!r}")
                raise ErroreStripe("Stripe non risponde: riprova tra poco.", 0, "rete") from exc
            await asyncio.sleep(0.5 * (n + 1))
    if r.status_code >= 400:
        try:
            errore = r.json().get("error") or {}
        except ValueError:
            errore = {"message": r.text[:200]}
        codice = str(errore.get("decline_code") or errore.get("code") or "")
        print(f"[pagamenti] Stripe {r.status_code} {metodo} {percorso}: {codice} {errore.get('message', '')}")
        raise ErroreStripe("Il pagamento non è partito: riprova tra poco.", r.status_code, codice)
    return r.json()


# ---------------------------------------------------------------- piccoli aiuti

def _id(x) -> str:
    """L'id di un oggetto di Stripe, che arrivi intero (espanso) o solo come id."""
    return str(x.get("id") or "") if isinstance(x, dict) else str(x or "")


def _euro(centesimi: int) -> str:
    return f"{centesimi // 100} €" if centesimi % 100 == 0 else f"{centesimi / 100:.2f} €".replace(".", ",")


def _numero(n: int) -> str:
    return f"{int(n):,}".replace(",", ".")


def _iso(secondi) -> str:
    return datetime.fromtimestamp(int(secondi), timezone.utc).isoformat() if secondi else ""


def _giorno(iso: str) -> str:
    """«17 gennaio» (ora italiana); con l'anno se manca piu' di sei mesi: chi paga l'anno leggerebbe la data di oggi."""
    d = piani._data(iso)
    if not d:
        return ""
    d = d.astimezone(piani._fuso())
    lontano = d - datetime.now(timezone.utc) > timedelta(days=183)
    return f"{d.day} {MESI[d.month - 1]}" + (f" {d.year}" if lontano else "")


def _indirizzo(base: str) -> str:
    # Come per gli accessi: il dominio proprio, poi Render; mai l'indirizzo d'esempio jack-ai.local.
    vero = "" if "jack-ai.local" in config.SITE_URL else config.SITE_URL
    return (vero or base or config.SITE_URL).rstrip("/")


def _aggiorna(username: str, funzione) -> None:
    preferenze.aggiorna_interni(username, funzione)


def _avvia(coro) -> None:
    """Un lavoro in sottofondo che non deve far aspettare nessuno (e i cui errori finiscono nel registro)."""
    async def sicuro():
        try:
            await coro
        except Exception as exc:  # noqa: BLE001 - in sottofondo: si annota e basta
            print(f"[pagamenti] lavoro in sottofondo non riuscito: {exc!r}")

    try:
        compito = asyncio.get_running_loop().create_task(sicuro())
    except RuntimeError:  # nessun ciclo in corso (non dovrebbe succedere): niente
        coro.close()
        return
    _COMPITI.add(compito)
    compito.add_done_callback(_COMPITI.discard)


# ---------------------------------------------------------------- cliente e carta

async def _cliente(username: str) -> str:
    """Il cliente Stripe dell'utente (lo stesso per crediti, abbonamento e ricarica); creato la prima volta."""
    gia = ((await asyncio.to_thread(preferenze.interni, username)).get("_stripe") or {}).get("cliente")
    if gia:
        return gia
    profilo = await asyncio.to_thread(users.ottieni_utente, username)
    if not profilo:
        raise PagamentoError("Account non trovato.")
    email = str(profilo.get("email") or "")
    dati = {"metadata[username]": username, "preferred_locales[0]": "it"}
    if "@" in email:
        dati["email"] = email  # Stripe le manda ricevute e fatture
    # Stessa chiave per lo stesso account (due richieste insieme: un cliente solo), diversa se l'account viene
    # eliminato e ricreato con lo stesso nome (cambia la data di creazione).
    prima = ((await asyncio.to_thread(preferenze.interni, username)).get("_stripe") or {}).get("cliente_prima") or ""  # rifatto: chiave nuova
    impronta = hashlib.sha256(f"{profilo.get('created_at') or ''}|{email}{prima}".encode()).hexdigest()[:12]
    nuovo = _id(await _stripe("POST", "/customers", dati, chiave_unica=f"jack-cliente-{username}-{impronta}"))
    tenuto: list[str] = []

    def metti(d: dict) -> None:
        st = dict(d.get("_stripe") or {})
        if not st.get("cliente"):  # due richieste insieme: resta il primo
            st["cliente"] = nuovo
        d["_stripe"] = st
        tenuto.append(st["cliente"])

    await asyncio.to_thread(_aggiorna, username, metti)
    return tenuto[0]


async def _cliente_sparito(username: str, cliente: str) -> bool:
    """Il cliente salvato su Stripe non c'e' piu' (nato con le chiavi di prova, o cancellato a mano)? Allora Jack lo dimentica con la
    sua carta, e il prossimo pagamento ne crea uno nuovo. Prima «Il pagamento non è partito» tornava per sempre."""
    try:
        if not (await _stripe("GET", f"/customers/{cliente}")).get("deleted"):
            return False
    except ErroreStripe as exc:
        if exc.stato != 404:
            return False

    def dimentica(d: dict) -> None:
        if (d.get("_stripe") or {}).get("cliente") == cliente:
            d["_stripe"] = {"cliente_prima": cliente}

    await asyncio.to_thread(_aggiorna, username, dimentica)
    print(f"[pagamenti] il cliente {cliente} di «{username}» su Stripe non c'e' piu': se ne crea uno nuovo")
    return True


def _testo_carta(pm: dict) -> str:
    """«Visa •••• 4242», «Addebito SEPA •••• 3000», «PayPal»."""
    tipo = pm.get("type") or ""
    if tipo == "card":
        c = pm.get("card") or {}
        marca = MARCHE.get(str(c.get("brand") or ""), str(c.get("brand") or "Carta").title())
        return f"{marca} •••• {c.get('last4') or ''}".strip(" •")
    dettagli = pm.get(tipo) or {}
    nome = METODI.get(tipo, "Metodo di pagamento")
    return f"{nome} •••• {dettagli['last4']}" if dettagli.get("last4") else nome


async def _salva_carta(username: str, pm_id: str, imposta_cliente: str = "") -> str:
    """Si ricorda la carta (id e nome da mostrare). imposta_cliente: la rende anche quella del cliente su Stripe,
    usata per i rinnovi dell'abbonamento e per la ricarica automatica."""
    if imposta_cliente:
        await _stripe("POST", f"/customers/{imposta_cliente}", {"invoice_settings[default_payment_method]": pm_id})
    testo = _testo_carta(await _stripe("GET", f"/payment_methods/{pm_id}"))

    def metti(d: dict) -> None:
        st = dict(d.get("_stripe") or {})
        st["carta"] = {"id": pm_id, "testo": testo}
        if imposta_cliente and not st.get("cliente"):
            st["cliente"] = imposta_cliente
        d["_stripe"] = st

    await asyncio.to_thread(_aggiorna, username, metti)
    return testo


async def _pagina(username: str, dati: dict) -> str:
    """Crea una pagina di Stripe (Checkout) per l'utente e ritorna l'indirizzo dove andare."""
    sessione: dict = {}
    for ultima in (False, True):
        cliente = await _cliente(username)
        try:
            sessione = await _stripe("POST", "/checkout/sessions", {
                "locale": "auto", "customer": cliente, "metadata[username]": username, **dati})
            break
        except ErroreStripe as exc:
            if ultima or exc.codice != "resource_missing" or not await _cliente_sparito(username, cliente):
                raise
    if not sessione.get("url"):
        raise PagamentoError("Il pagamento non è partito: riprova tra poco.")
    return sessione["url"]


async def _utente_di(oggetto: dict) -> str:
    """Di chi e' un oggetto di Stripe (dai metadati, o da quelli del cliente). Vuoto se l'account non c'e' piu'."""
    nome = str((oggetto.get("metadata") or {}).get("username") or "")
    cliente = _id(oggetto.get("customer"))
    if not nome and cliente:
        nome = str(((await _stripe("GET", f"/customers/{cliente}")).get("metadata") or {}).get("username") or "")
    if nome and await asyncio.to_thread(users.ottieni_utente, nome):
        return nome
    if nome:
        print(f"[pagamenti] avviso di Stripe per «{nome}», che non ha più un account: ignorato")
    return ""


# ---------------------------------------------------------------- credito

async def crea_pagamento(username: str, scelta, base: str = "") -> str:
    """La pagina di pagamento Stripe per ricaricare il credito (credito.py), con qualunque piano. scelta: {"pacchetto": 0} o
    {"euro": 15}; con {"lavoro": id, "stile": nome}, al ritorno Jack comincia quel lavoro. Ritorna l'indirizzo dove andare."""
    _controlla_attivi(username)
    _controlla_vendita()
    scelta = scelta if isinstance(scelta, dict) else {}
    euro = scelta.get("euro")
    if euro is None:
        i = scelta.get("pacchetto")
        if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < len(crediti.PACCHETTI):
            raise PagamentoError("Pacchetto non valido.")
        euro = crediti.PACCHETTI[i]["euro"]
    if not crediti.euro_valido(euro):
        raise PagamentoError(f"Scegli una cifra intera tra {crediti.EXTRA_EURO_MIN} e {crediti.EXTRA_EURO_MAX} €.")
    r = crediti.ricarica(await asyncio.to_thread(preferenze.interni, username))
    if r.get("massimo") and int(r.get("speso") or 0) + euro * 100 > int(r["massimo"]) * 100:
        gia = _euro(int(r.get("speso") or 0))
        raise PagamentoError(f"Ti sei dato un massimo di {r['massimo']} € al mese, e questo mese hai già ricaricato {gia}. Puoi alzarlo in Impostazioni › Credito.")
    if scelta.get("consenso") is not True:
        raise PagamentoError(CONSENSO_MANCANTE)
    quanti = crediti.crediti_per_euro(euro)
    sito, lavoro, chat = _indirizzo(base), "", ""
    if re.fullmatch(r"continua|scrivi|finisci-[0-9a-f]{8}", str(scelta.get("lavoro") or "")):  # dalla scheda del limite (static/limite.js)
        lavoro = f"&lavoro={scelta['lavoro']}"
        chat = f"c={quote(str(scelta['conv'])[:80])}&" if scelta.get("conv") else ""
    elif scelta.get("lavoro"):  # dalla scheda di un lavoro: si torna nella sua chat, e il lavoro comincia da solo
        from . import a_fondo, opere
        quale, stile = str(scelta["lavoro"]), str(scelta.get("stile") or "")
        o = await asyncio.to_thread(lambda: opere.leggi(username, quale) or a_fondo.leggi(username, quale))
        if o and re.fullmatch(r"[a-z]{0,20}", stile):
            lavoro = f"&lavoro={o['id']}&stile={stile}"
            chat = f"c={quote(str(o.get('conv') or ''))}&"
    consenso = await asyncio.to_thread(_registra_consenso, username, f"credito da {euro} €")
    return await _pagina(username, {
        "mode": "payment",
        "line_items[0][quantity]": "1",
        "line_items[0][price_data][currency]": "eur",
        "line_items[0][price_data][unit_amount]": str(euro * 100),
        "line_items[0][price_data][product_data][name]": "Jack · credito",
        "line_items[0][price_data][product_data][description]": f"Ricevi {_euro(quanti // 4)} di credito. Non scade.",
        "metadata[crediti]": str(quanti),
        "metadata[tipo]": "crediti",
        "payment_intent_data[metadata][username]": username,
        "payment_intent_data[metadata][crediti]": str(quanti),
        "payment_intent_data[metadata][tipo]": "crediti",
        "metadata[consenso]": consenso,
        "success_url": f"{sito}/chat?{chat}crediti=ok&sessione={{CHECKOUT_SESSION_ID}}{lavoro}",
        "cancel_url": f"{sito}/chat?{chat}crediti=annullato",
    })


def _crediti_validi(sessione: dict) -> int:
    """Crediti di un pagamento, solo se tornano col prezzo pagato (in euro)."""
    try:
        quanti = int((sessione.get("metadata") or {}).get("crediti") or 0)
    except (TypeError, ValueError):
        return 0
    if str(sessione.get("currency") or "").lower() != "eur" or not crediti.cifra_giusta(sessione.get("amount_total"), quanti):
        return 0
    return quanti


def accredita(sessione: dict) -> tuple[str, int, bool, int] | None:
    """Da una sessione di Checkout pagata: (utente, crediti, aggiunti adesso?, totale extra). None se non e' pagata
    o non torna (cifra o prezzo sbagliati)."""
    if sessione.get("payment_status") != "paid":
        return None
    username = str((sessione.get("metadata") or {}).get("username") or "")
    quanti = _crediti_validi(sessione)
    if not username or not quanti or not sessione.get("id"):
        print(f"[pagamenti] sessione {sessione.get('id')} pagata ma non riconosciuta: controllala in Stripe")
        return None
    if not users.ottieni_utente(username):
        print(f"[pagamenti] sessione {sessione.get('id')} pagata da «{username}», che non ha piu' un account")
        return None
    aggiunti, totale = crediti.accredita_pagamento(username, quanti, str(sessione["id"]))
    if aggiunti:
        voce = {"id": str(sessione["id"]), "pi": _id(sessione.get("payment_intent")), "centesimi": int(sessione.get("amount_total") or 0),
                "crediti": quanti, "quando": datetime.now(timezone.utc).isoformat()}

        def segna(d: dict) -> None:
            if _segna_acquisto(d, voce):  # conta nel massimo del mese che l'utente si e' dato, come le ricariche automatiche
                r = crediti.ricarica(d)
                r["speso"] = int(r.get("speso") or 0) + voce["centesimi"]
                d[crediti._RICARICA] = r
        _aggiorna(username, segna)
    return username, quanti, aggiunti, totale


def _segna_acquisto(d: dict, voce: dict) -> bool:
    """Un acquisto di crediti (dalla pagina di Stripe o dalla ricarica automatica): serve per il recesso."""
    voci = [a for a in (d.get("_acquisti") or []) if isinstance(a, dict)]
    if any(a.get("id") == voce["id"] for a in voci):
        return False
    voci.append(voce)
    d["_acquisti"] = voci[-100:]
    return True


def _email_crediti(esito, centesimi: int, base: str = "", ricarica: bool = False) -> None:
    """Dopo un acquisto di crediti (una volta sola): la conferma con il diritto di recesso."""
    if not esito or not esito[2]:
        return
    username, quanti, _, totale = esito
    fino = _giorno((datetime.now(timezone.utc) + timedelta(days=GIORNI_RECESSO)).isoformat())
    _manda_email(username, "Credito aggiunto", "Credito aggiunto",
                 ("La ricarica automatica ha aggiunto" if ricarica else "Hai aggiunto")
                 + f" {_euro(quanti // 4)} di credito per {_euro(centesimi)} (IVA inclusa).",
                 ["Non scade, e lo usi quando vuoi: vedi il prezzo prima di ogni lavoro.",
                  "La ricevuta di Stripe arriva in un'email a parte."],
                 nota=_nota_recesso(fino) + " Se recedi, ti rimborsiamo la parte non ancora usata.", base=base)


# ---------------------------------------------------------------- abbonamento

def _piano_del_prezzo(prezzo) -> str | None:
    """Il piano di un prezzo di Stripe, solo se e' un prezzo di Jack: euro, al mese o all'anno, col piano nei metadati."""
    if not isinstance(prezzo, dict) or str(prezzo.get("currency") or "").lower() != "eur":
        return None
    if (prezzo.get("recurring") or {}).get("interval") not in ("month", "year"):
        return None
    piano = (prezzo.get("metadata") or {}).get("piano")
    if piano in piani.ORDINE[1:]:
        return piano
    chiave = str(prezzo.get("lookup_key") or "")
    return next((p for p in piani.ORDINE[1:] if chiave.startswith((f"jack_{p}_mese_", f"jack_{p}_anno_"))), None)


def prezzo_testo(piano: str, annuale: bool = False, centesimi: int | None = None) -> str:
    """«20 € al mese» o «200 € all'anno»."""
    importo = centesimi if centesimi else (piani.PREZZI_ANNO if annuale else piani.PREZZI)[piano]
    return f"{_euro(importo)} {'all’anno' if annuale else 'al mese'}"


async def _prezzo(piano: str, annuale: bool = False) -> str:
    """L'id del prezzo del piano su Stripe (al mese, o all'anno). Si crea da solo la prima volta (niente da preparare
    a mano nella dashboard); cambiando piani.PREZZI se ne crea uno nuovo e chi e' gia' abbonato tiene il suo."""
    centesimi = (piani.PREZZI_ANNO if annuale else piani.PREZZI)[piano]
    chiave = f"jack_{piano}_{'anno' if annuale else 'mese'}_{centesimi}"
    if chiave in _PREZZI:
        return _PREZZI[chiave]
    trovati = await _stripe("GET", "/prices", [("lookup_keys[]", chiave), ("active", "true"), ("limit", "1")])
    prezzo = next(iter(trovati.get("data") or []), None)
    if not prezzo:
        prezzo = await _stripe("POST", "/prices", {
            "currency": "eur", "unit_amount": str(centesimi), "recurring[interval]": "year" if annuale else "month",
            "product_data[name]": f"Jack {piani.NOMI[piano]}", "lookup_key": chiave, "transfer_lookup_key": "true",
            "metadata[piano]": piano, "tax_behavior": "inclusive",
        }, chiave_unica=f"jack-prezzo-{chiave}")  # uguale per tutti: due server insieme creano un prezzo solo
    if _piano_del_prezzo(prezzo) != piano or prezzo.get("unit_amount") != centesimi:
        print(f"[pagamenti] il prezzo {prezzo.get('id')} ({chiave}) non torna: controllalo in Stripe")
        raise PagamentoError("Il pagamento non è partito: riprova tra poco.")
    _PREZZI[chiave] = prezzo["id"]
    return prezzo["id"]


def _riassunto(sub: dict) -> dict:
    """Quello che serve a Jack di un abbonamento di Stripe."""
    voci = (sub.get("items") or {}).get("data") or []
    voce = voci[0] if voci else {}
    prezzo = voce.get("price") or {}
    # Dalla versione «basil» inizio e fine del mese pagato stanno sulla voce, non sull'abbonamento.
    inizio = sub.get("current_period_start") or voce.get("current_period_start")
    fine = sub.get("current_period_end") or voce.get("current_period_end")
    return {
        "id": str(sub.get("id") or ""), "piano": _piano_del_prezzo(prezzo), "stato": str(sub.get("status") or ""),
        "inizio": _iso(inizio), "fine": _iso(fine), "disdetto": bool(sub.get("cancel_at_period_end") or sub.get("cancel_at")),
        "fine_disdetta": _iso(sub.get("cancel_at")), "prezzo": prezzo.get("unit_amount"), "voce": str(voce.get("id") or ""),
        "prova_fino": _iso(sub.get("trial_end")) if sub.get("status") == "trialing" else "",
        "creato": int(sub.get("created") or 0), "username": str((sub.get("metadata") or {}).get("username") or ""),
        "annuale": (prezzo.get("recurring") or {}).get("interval") == "year",
        "programma": _id(sub.get("schedule")),  # il passaggio al mese a fine anno (programma_mese)
    }


def _piano_fino_valido(pf) -> dict | None:
    if not isinstance(pf, dict) or pf.get("piano") not in piani.ORDINE[1:]:
        return None
    fino = piani._data(pf.get("fino"))
    return pf if fino and fino > datetime.now(timezone.utc) else None


def _abbonato_dal(ab: dict) -> str:
    """Il giorno (AAAA-MM-GG, ora italiana) da cui dura l'abbonamento, senza interruzioni. Si salva in «dal» quando
    l'abbonamento parte; a chi era gia' abbonato prima vale il giorno in cui e' nato su Stripe e, se non si sa
    nemmeno quello, l'inizio del periodo in corso."""
    if ab.get("dal"):
        return ab["dal"]
    nato = piani._data(_iso(ab.get("creato")) or ab.get("inizio"))
    return nato.astimezone(piani._fuso()).date().isoformat() if nato else ""


def _applica_abbonamento(username: str, r: dict) -> tuple[dict, list[str]]:
    """Salva l'abbonamento letto da Stripe. Ritorna (abbonamento salvato, abbonamenti doppi da chiudere)."""
    salvato: dict = {}
    doppi: list[str] = []

    def metti(d: dict) -> None:
        ab = dict(d.get("_abbonamento") or {})
        if ab.get("id") and ab["id"] != r["id"]:
            vivo_salvato, vivo_nuovo = ab.get("stato") in STATI_VIVI, r["stato"] in STATI_VIVI
            if vivo_salvato and vivo_nuovo:
                # Due abbonamenti insieme (es. pagato da due schede): resta il piu' recente, l'altro si chiude.
                if r["creato"] < int(ab.get("creato") or 0):
                    doppi.append(r["id"])
                    salvato.update(ab)
                    return
                doppi.append(ab["id"])
                # Se quello di prima valeva ancora, il piano non si e' mai fermato: il giorno di inizio resta il suo.
                valeva = piani.piano_abbonamento(ab, piani._data(_iso(r["creato"])))
                ab = {"piano": ab["piano"], "piano_cambiato": ab.get("piano_cambiato"), "dal": _abbonato_dal(ab)} if valeva else {}
            elif vivo_salvato:
                salvato.update(ab)  # notizia di un abbonamento vecchio, gia' chiuso: non tocca quello buono
                return
            else:
                ab = {}  # quello salvato e' finito: vale il nuovo
        if r["stato"] == "past_due":
            ab["insoluto_dal"] = ab.get("insoluto_dal") or datetime.now(timezone.utc).isoformat()
        else:
            ab.pop("insoluto_dal", None)
        pf = _piano_fino_valido(ab.get("piano_fino"))
        if not pf or piani.ORDINE.index(r["piano"]) >= piani.ORDINE.index(pf["piano"]):
            ab.pop("piano_fino", None)  # scaduto, o gia' superato da un piano uguale o piu' alto
        if not r["annuale"]:
            ab.pop("anno_dal", None)
        elif ab.get("id") == r["id"] and ab.get("annuale") is False and r["stato"] == "active":
            ab["anno_dal"] = int(time.time())  # dal mese all'anno, pagato adesso: e' un acquisto, coi suoi 14 giorni
        cambiato = bool(ab.get("piano_cambiato") or (ab.get("piano") and ab["piano"] != r["piano"]))
        ab.update({k: r[k] for k in ("id", "piano", "stato", "inizio", "fine", "disdetto", "fine_disdetta", "prezzo", "voce", "creato",
                                     "prova_fino", "annuale", "programma")},
                  piano_cambiato=cambiato, controllato=time.time())
        ab["dal"] = _abbonato_dal(ab)  # resta lo stesso con i rinnovi, i cambi di piano, la disdetta e la riattivazione
        d["_abbonamento"] = ab
        salvato.update(ab)

    _aggiorna(username, metti)
    return salvato, doppi


async def _registra(username: str, sub: dict, insisti: bool = False) -> dict | None:
    """Allinea Jack a un abbonamento di Stripe (appena letto da Stripe). insisti: dagli avvisi di Stripe; se quello che resta da
    fare dopo un cambio non riesce, PagamentoError, e Stripe richiama."""
    r = _riassunto(sub)
    if not r["id"] or not r["piano"]:
        print(f"[pagamenti] abbonamento {r['id']} con un prezzo che non e' di Jack: controllalo in Stripe")
        return None
    if r["username"] and r["username"] != username:
        print(f"[pagamenti] abbonamento {r['id']} di «{r['username']}», non di «{username}»: ignorato")
        return None
    salvato, doppi = await asyncio.to_thread(_applica_abbonamento, username, r)
    for vecchio in doppi:
        try:
            resi = await _chiudi_doppio(username, vecchio)
            print(f"[pagamenti] «{username}» aveva due abbonamenti: chiuso {vecchio}, resi {resi} centesimi")
        except PagamentoError:
            print(f"[pagamenti] «{username}» ha due abbonamenti e {vecchio} non si chiude: chiudilo in Stripe")
    if salvato.get("sale") and salvato.get("id") == r["id"]:
        try:
            return await _finisci_salita(username, sub, salvato)
        except PagamentoError as exc:
            print(f"[pagamenti] il cambio di piano di «{username}» resta da sistemare: {exc}")
            if insisti:
                raise
    return salvato


# Chi aveva disdetto, o scelto un piano piu' basso dal prossimo mese, e adesso sale: finche' il pagamento non e' riuscito quella scelta
# deve restare. «sale» in _abbonamento se la ricorda: {piano: dove va, riattiva: era disdetto, torna e prezzo: il piano basso scelto,
# pagato: quello che ha adesso, fino, quando, attesa: Stripe aspetta la conferma della banca (al massimo 23 ore)}.

async def _segna_salita(username: str, id_abbonamento: str, sale: dict | None) -> None:
    def metti(d: dict) -> None:
        ab = dict(d.get("_abbonamento") or {})
        if ab.get("id") == id_abbonamento:
            ab.pop("sale", None)
            if sale:
                ab["sale"] = sale
            d["_abbonamento"] = ab

    await asyncio.to_thread(_aggiorna, username, metti)


async def _finisci_salita(username: str, sub: dict, ab: dict) -> dict:
    """Com'e' finito il cambio verso l'alto: salito davvero, l'abbonamento disdetto riparte; non pagato in tempo, torna la scelta di prima."""
    sale, su = ab["sale"], piani.ORDINE.index
    if ab.get("stato") not in STATI_VIVI:
        await _segna_salita(username, ab["id"], None)
        return ab
    if su(ab["piano"]) >= su(sale["piano"]):
        await _segna_salita(username, ab["id"], None)
        if not sale.get("riattiva") or not ab.get("disdetto"):
            return ab
        try:
            return await _riattiva(username, ab)
        except PagamentoError:
            await _segna_salita(username, ab["id"], sale)
            raise
    if sub.get("pending_update") or not sale.get("attesa") and time.time() - sale["quando"] < 600:
        return ab  # la banca deve ancora rispondere, o il cambio e' in corso proprio adesso
    fattura = _id(sub.get("latest_invoice"))
    if fattura and time.time() - sale["quando"] < 86400:
        f = await _stripe("GET", f"/invoices/{fattura}")
        if f.get("status") == "paid" and f.get("billing_reason") != "subscription_cycle" and int(f.get("created") or 0) >= sale["quando"] - 60:
            return ab  # ha pagato: il piano nuovo sta per arrivare
    return await _annulla_salita(username, ab)


async def _annulla_salita(username: str, ab: dict) -> dict:
    """Il cambio verso l'alto non c'e' stato: torna il piano piu' basso scelto per il prossimo mese (e Stripe butta via la fattura del
    cambio, se aspettava ancora). La disdetta non era mai stata toccata."""
    sale = ab.get("sale") or {}
    if not sale.get("torna"):
        await _segna_salita(username, ab["id"], None)
        return {k: v for k, v in ab.items() if k != "sale"}
    sub = await _metti_prezzo(ab, sale["torna"], sale=False)

    def rimetti(d: dict) -> None:
        salvato = dict(d.get("_abbonamento") or {})
        if salvato.get("id") == ab["id"]:
            salvato.pop("sale", None)
            salvato["piano_fino"] = {"piano": sale["pagato"], "fino": sale["fino"]}
            d["_abbonamento"] = salvato

    await asyncio.to_thread(_aggiorna, username, rimetti)
    return await _registra(username, sub) or ab


async def _senza_attese(username: str, ab: dict) -> dict:
    """Prima di un'altra scelta: il cambio verso l'alto ancora da confermare salta, e si riparte da come stavano le cose."""
    return await _annulla_salita(username, ab) if (ab.get("sale") or {}).get("torna") else ab


async def pagati(username: str) -> list[dict]:
    """Tutto quello che una persona ha pagato, dal piu' nuovo, con la sua ricevuta: ricariche, ricariche automatiche e abbonamento.
    {"t", "cosa": "credito" | "piano", "c": centesimi, "reso": tornati indietro, "ricevuta": indirizzo}. Lo dice Stripe."""
    cliente = ((await asyncio.to_thread(preferenze.interni, username)).get("_stripe") or {}).get("cliente")
    fuori, dopo = [], ""
    for _ in range(5 if cliente and _env("STRIPE_SECRET_KEY") else 0):  # fino a 500 pagamenti
        pagina = await _stripe("GET", "/charges", [("customer", cliente), ("limit", "100")] + ([("starting_after", dopo)] if dopo else []))
        for x in pagina.get("data") or []:
            if x.get("paid") and x.get("status") == "succeeded":
                reso = int(x.get("amount_refunded") or 0)
                fuori.append({"t": _iso(x.get("created")), "cosa": "credito" if (x.get("metadata") or {}).get("tipo") in ("crediti", "ricarica") else "piano",
                              "c": int(x.get("amount") or 0) - reso, "reso": reso, "ricevuta": x.get("receipt_url") or ""})
        if not pagina.get("has_more") or not pagina.get("data"):
            break
        dopo = pagina["data"][-1]["id"]
    return fuori


async def incassi() -> dict:
    """Per Impostazioni › Gestione: abbonati per piano, quanto rendono al mese, incassato e rimborsato negli ultimi
    30 giorni (letti da Stripe solo quando si apre il pannello). Vuoto se i pagamenti non sono attivi o Stripe tace."""
    if not _env("STRIPE_SECRET_KEY"):
        return {}
    try:
        abbonati: dict[str, int] = {}
        al_mese = 0
        dopo = ""
        for _ in range(10):  # fino a 1000 abbonamenti
            pagina = await _stripe("GET", "/subscriptions", [("status", "active"), ("limit", "100")]
                                   + ([("starting_after", dopo)] if dopo else []))
            for sub in pagina.get("data") or []:
                voce = ((sub.get("items") or {}).get("data") or [{}])[0]
                prezzo = voce.get("price") or {}
                piano = _piano_del_prezzo(prezzo)
                if not piano:
                    continue
                abbonati[piano] = abbonati.get(piano, 0) + 1
                importo = int(prezzo.get("unit_amount") or 0)
                al_mese += importo // 12 if (prezzo.get("recurring") or {}).get("interval") == "year" else importo
            if not pagina.get("has_more") or not pagina.get("data"):
                break
            dopo = pagina["data"][-1]["id"]
        da = int(time.time()) - 30 * 86400
        incassato = rimborsato = 0
        dopo = ""
        for _ in range(10):
            pagina = await _stripe("GET", "/charges", [("created[gte]", str(da)), ("limit", "100")]
                                   + ([("starting_after", dopo)] if dopo else []))
            for c in pagina.get("data") or []:
                if c.get("paid") and c.get("status") == "succeeded":
                    incassato += int(c.get("amount") or 0)
                    rimborsato += int(c.get("amount_refunded") or 0)
            if not pagina.get("has_more") or not pagina.get("data"):
                break
            dopo = pagina["data"][-1]["id"]
    except PagamentoError as exc:
        print(f"[pagamenti] incassi non letti: {exc}")
        return {}
    return {"abbonati": abbonati, "al_mese": round(al_mese / 100, 2), "incassato_30_giorni": round(incassato / 100, 2),
            "rimborsato_30_giorni": round(rimborsato / 100, 2)}


async def _avvisa_rinnovo_annuale(fattura: dict) -> None:
    """Stripe avvisa del prossimo rinnovo (invoice.upcoming, i giorni prima si scelgono in Stripe): per chi paga
    l'anno un'email con data e importo, cosi' il rinnovo non arriva a sorpresa. Per il mese no (sarebbe ogni mese)."""
    dettagli = (fattura.get("parent") or {}).get("subscription_details") or {}
    id_sub = _id(fattura.get("subscription")) or _id(dettagli.get("subscription"))
    if not id_sub:
        return
    sub = await _stripe("GET", f"/subscriptions/{id_sub}")
    r = _riassunto(sub)
    nome = await _utente_di(sub)
    if nome:  # qualche giorno prima del rinnovo: se un cambio di piano era rimasto a meta', si sistema adesso
        await _registra(nome, sub, insisti=True)
    if not nome or not r["annuale"] or sub.get("cancel_at_period_end") or sub.get("cancel_at"):
        return
    if r["programma"]:  # aveva chiesto di tornare al mese: da quel giorno paga ogni mese
        _manda_email(nome, "Il tuo anno di Jack sta per finire", f"Jack {piani.NOMI.get(r['piano'], '')}: da pagare ogni mese",
                     f"Il {_giorno(r['fine'] or '')} finisce l'anno che hai pagato. Come avevi chiesto, da quel giorno paghi "
                     f"{prezzo_testo(r['piano'])}, IVA inclusa.",
                     ["Se va bene così non devi fare niente.", "Se vuoi un altro anno, o vuoi disdire, vai in Impostazioni › Piano prima di quel giorno."])
        return
    importo = int(fattura.get("amount_due") or fattura.get("total") or r["prezzo"] or 0)
    _manda_email(nome, "Il tuo abbonamento annuale si rinnova", f"Jack {piani.NOMI.get(r['piano'], '')} si rinnova",
                 f"Il {_giorno(r['fine'] or '')} l'abbonamento annuale si rinnova da solo: {_euro(importo)}, IVA inclusa.",
                 ["Se va bene così non devi fare niente.",
                  "Se non vuoi rinnovarlo, disdici prima di quel giorno in Impostazioni › Piano: resti abbonato fino "
                  "alla fine dell'anno pagato e poi non paghi più niente."])


async def _pagati_del_periodo(id_abbonamento: str, inizio) -> tuple[list[tuple[str, int, int]], list[str], list[str]]:
    """I pagamenti del mese (o dell'anno) in corso: (pagamento, centesimi, da quando valgono), dal piu' recente. Poi le loro fatture, e
    quelle dei periodi gia' finiti. Chi sale di piano ha due fatture nello stesso mese, e la seconda vale solo da quel giorno."""
    da = inizio.timestamp() if inizio else 0
    pagati: list[tuple[str, int, int]] = []
    adesso, vecchie = [], []
    fatture = await _stripe("GET", "/invoices", [("subscription", id_abbonamento), ("status", "paid"), ("limit", "20")])
    for f in fatture.get("data") or []:
        if not int(f.get("amount_paid") or 0):
            continue
        creata = int(f.get("created") or 0)
        if max(creata, int((f.get("status_transitions") or {}).get("paid_at") or 0)) < da - 3600:
            vecchie.append(str(f["id"]))
            continue
        adesso.append(str(f["id"]))
        intero = f.get("billing_reason") in ("subscription_create", "subscription_cycle")  # la fattura del periodo: vale dal primo giorno
        pagamenti_f = await _stripe("GET", "/invoice_payments", [("invoice", f["id"]), ("status", "paid"), ("limit", "10")])
        for p in pagamenti_f.get("data") or []:
            pay = p.get("payment") or {}
            if pay.get("type") == "payment_intent" and int(p.get("amount_paid") or 0) > 0:
                pagati.append((_id(pay.get("payment_intent")), int(p["amount_paid"]), int(da) if intero else max(creata, int(da))))
    return sorted(pagati, key=lambda x: x[2], reverse=True), adesso, vecchie


def _non_usati(pagati: list[tuple[str, int, int]], fine) -> list[tuple[str, int]]:
    """Quanto di ogni pagamento non e' stato usato: i giorni che restano, sui giorni per cui era stato pagato (a favore di chi ha pagato)."""
    if not fine:
        return [(pi, c) for pi, c, _ in pagati]
    adesso, a = time.time(), fine.timestamp()
    return [(pi, c - math.floor(c * min(1.0, max(0.0, (adesso - da) / (a - da)))) if a > da else 0) for pi, c, da in pagati]


async def _chiudi_doppio(username: str, vecchio: str) -> int:
    """Due abbonamenti insieme: il vecchio si chiude e la parte del mese non usata torna sulla carta. Prima restava
    come credito sul cliente di Stripe, scalato da un rinnovo che, dopo una disdetta, non arrivava mai."""
    sub = await _stripe("GET", f"/subscriptions/{vecchio}")
    r = _riassunto(sub)
    if sub.get("status") not in ("canceled", "incomplete_expired"):
        sub = await _stripe("DELETE", f"/subscriptions/{vecchio}")
    inizio, fine = piani._data(r["inizio"]), piani._data(r["fine"])
    if r["stato"] == "trialing" or not inizio or not fine or fine <= max(inizio, datetime.now(timezone.utc)):
        return 0
    resi = _non_usati((await _pagati_del_periodo(vecchio, inizio))[0], fine)
    rimborso = sum(c for _, c in resi)
    return await _rimborsa(resi, rimborso, f"doppio-{vecchio}", username, "abbonamento doppio") if rimborso >= 50 else 0


async def _abbonamento_dal_checkout(sessione: dict, username: str) -> dict:
    """Dopo la pagina di Stripe dell'abbonamento (ritorno in chat o avviso di Stripe)."""
    id_sub = _id(sessione.get("subscription"))
    if sessione.get("status") != "complete" or not id_sub:
        return {"attivo": False}
    sub = await _stripe("GET", f"/subscriptions/{id_sub}")
    salvato = await _registra(username, sub) or {}
    # La carta dell'abbonamento diventa quella del cliente: serve anche alla ricarica automatica.
    pm = _id(sub.get("default_payment_method"))
    cliente = _id(sessione.get("customer")) or _id(sub.get("customer"))
    gia = ((await asyncio.to_thread(preferenze.interni, username)).get("_stripe") or {}).get("carta") or {}
    if pm and cliente and gia.get("id") != pm:
        with contextlib.suppress(PagamentoError):
            await _salva_carta(username, pm, imposta_cliente=cliente)
    piano = piani.piano_abbonamento(salvato)
    esito = {"attivo": bool(piano), "piano": piano}
    if salvato.get("stato") == "trialing":  # abbonato durante la prova: paga quando finisce
        esito["paghi_dal"] = _giorno(salvato.get("fine") or "")
    if piano and await asyncio.to_thread(_prima_volta, username, "email_attivo", salvato.get("id")):
        _email_attivazione(username, salvato)
    return esito


def _prima_volta(username: str, segno: str, id_abbonamento) -> bool:
    """True la prima volta per questo abbonamento (ritorno in chat e avviso di Stripe arrivano entrambi)."""
    prima: list[bool] = []

    def segna(d: dict) -> None:
        ab = dict(d.get("_abbonamento") or {})
        prima.append(bool(id_abbonamento) and ab.get("id") == id_abbonamento and ab.get(segno) != id_abbonamento)
        if prima[0]:
            ab[segno] = id_abbonamento
            d["_abbonamento"] = ab

    _aggiorna(username, segna)
    return prima[0]


def _email_attivazione(username: str, ab: dict) -> None:
    """La conferma del contratto, con quello che serve sapere (Codice del consumo art. 51, supporto durevole)."""
    nome = piani.NOMI.get(ab.get("piano"), "Jack")
    annuale = bool(ab.get("annuale"))
    periodo = "anno" if annuale else "mese"
    prezzo = _euro(int(ab.get("prezzo") or (piani.PREZZI_ANNO if annuale else piani.PREZZI).get(ab.get("piano"), 0)))
    fino = _giorno(datetime.fromtimestamp(int(ab.get("creato") or time.time()) + GIORNI_RECESSO * 86400, timezone.utc).isoformat())
    if ab.get("stato") == "trialing":
        primo = f"Fino al {_giorno(ab.get('fine') or '')} è gratis (prova gratuita): il primo addebito di {prezzo} è quel giorno."
    else:
        primo = f"Hai pagato {prezzo} oggi."
    _manda_email(username, f"Abbonamento {nome} attivo", f"Benvenuto in Jack {nome}", primo, [
        f"Piano: <strong>Jack {nome}</strong>, {prezzo} {'all’anno' if annuale else 'al mese'}, IVA inclusa.",
        f"Si rinnova da solo ogni {periodo}: il prossimo addebito è il {_giorno(ab.get('fine') or '')}.",
        f"Puoi disdire quando vuoi, con un clic, in Impostazioni › Piano: resti abbonato fino alla fine del {periodo} "
        "pagato e poi non paghi più niente.",
        "Le ricevute di ogni pagamento te le manda Stripe; le trovi anche in «Carta e fatture».",
    ], nota=_nota_recesso(fino))



async def _rileggi_abbonamento(username: str) -> dict:
    """L'abbonamento salvato, riletto da Stripe (prima di un cambio: i dati di Jack potrebbero essere vecchi)."""
    ab = (await asyncio.to_thread(preferenze.interni, username)).get("_abbonamento") or {}
    if not ab.get("id"):
        return {}
    try:
        sub = await _stripe("GET", f"/subscriptions/{ab['id']}")
    except ErroreStripe as exc:
        if exc.stato != 404:
            raise
        return {}  # su Stripe non c'e' piu': si puo' ripartire da capo
    return await _registra(username, sub) or ab


async def piano_che_si_rinnova(username: str) -> dict | None:
    """L'abbonamento personale vivo e non disdetto, riletto da Stripe: quello che non puo' stare insieme a Jack Team."""
    ab = await _rileggi_abbonamento(username)
    return ab if ab.get("id") and ab.get("stato") in STATI_VIVI and not ab.get("disdetto") else None


async def lascia_per_team(username: str) -> None:
    """Ha appena pagato Jack Team (e l'ha confermato prima): il piano personale non si rinnova piu'. Resta fino alla fine
    del periodo pagato."""
    ab = await piano_che_si_rinnova(username)
    if not ab:
        return
    ab = await _senza_attese(username, ab)
    await libera_programma(ab)
    ab = await _registra(username, await _stripe("POST", f"/subscriptions/{ab['id']}", {"cancel_at_period_end": "true"})) or ab
    piano = piani.NOMI[piani.piano_abbonamento(ab) or ab["piano"]]
    _manda_email(username, f"{piano} non si rinnova più", "Sei passato a Jack Team",
                 f"Ora paghi Jack Team, quindi {piano} non si rinnova più: resta attivo fino al "
                 f"{_giorno(ab.get('fine_disdetta') or ab.get('fine') or '')}, poi finisce. Non ti verrà addebitato più niente.")


async def _niente_team(username: str) -> None:
    from . import team_pagamenti
    if await asyncio.to_thread(team_pagamenti.paga_team, username):
        raise PagamentoError("Paghi già Jack Team, e due abbonamenti insieme non si possono avere: prima disdici il Team in Team › Impostazioni.")


def prova_da_tenere(username: str, piano: str, letti: dict | None = None) -> datetime | None:
    """Chi si abbona a Plus durante la prova gratuita di Plus paga solo quando la prova finisce: non perde i giorni
    che gli restano. Stripe vuole la fine della prova almeno 48 ore avanti: negli ultimi 2 giorni si paga da subito.
    Per Pro e Max no: la prova e' di Plus (altrimenti Max gratis fino alla fine della prova)."""
    if piano != piani.PIANO_PROVA:
        return None
    p = (letti if letti is not None else preferenze.interni(username)).get("_prova")
    fino = piani._data(p.get("fino")) if isinstance(p, dict) else None
    return fino if fino and fino - datetime.now(timezone.utc) >= PROVA_MINIMA else None


def _quando_paga(ab: dict) -> str:
    """«si rinnova da solo il 16 gennaio», o in prova «il primo addebito è il 22 dicembre»."""
    data = _giorno(ab.get("fine") or "")
    return f"il primo addebito è il {data}" if ab.get("stato") == "trialing" else f"si rinnova da solo il {data}"


async def scegli_piano(username: str, piano: str, base: str = "", consenso: bool = False, annuale: bool = False) -> dict:
    """Abbonarsi a un piano, o passare a un altro se l'abbonamento c'e' gia'.
    Ritorna {"url": pagina di Stripe da aprire} oppure {"fatto": True, "testo": cosa e' cambiato}."""
    _controlla_attivi(username)
    if piano not in piani.ORDINE[1:]:
        raise PagamentoError("Piano non valido.")
    if await asyncio.to_thread(piani.amministratore, username):
        raise PagamentoError("Hai già tutto compreso, senza pagare.")
    await _niente_team(username)
    ab = await _rileggi_abbonamento(username)
    if ab.get("id") and ab.get("stato") in STATI_VIVI:
        esito = await _cambia_piano(username, await _senza_attese(username, ab), piano)
        if esito.get("fatto"):
            _manda_email(username, "Il tuo piano è cambiato", "Piano cambiato", esito["testo"])
        return esito
    _controlla_vendita()
    # Un piano regalato (non la prova): abbonarsi allo stesso o a uno piu' basso vorrebbe dire pagare per niente.
    attuale = await asyncio.to_thread(piani.piano_di, username)
    in_prova = attuale == piani.PIANO_PROVA and await asyncio.to_thread(piani.prova_attiva, username)
    if attuale != "gratis" and not in_prova and piani.ORDINE.index(piano) <= piani.ORDINE.index(attuale):
        if await asyncio.to_thread(piani.dal_team, username):
            raise PagamentoError("Le funzioni di Plus le hai già dal Team, senza pagare: non serve abbonarti."
                                 + ("" if await asyncio.to_thread(piani.ammette, username, "jack_code") else " " + piani.JACK_CODE_DAL_TEAM))
        raise PagamentoError(f"Hai già {piani.NOMI[attuale]} senza pagare: non serve abbonarti.")
    if not consenso:
        raise PagamentoError(CONSENSO_MANCANTE)
    sito = _indirizzo(base)
    quando = await asyncio.to_thread(_registra_consenso, username, f"abbonamento {piani.NOMI[piano]}"
                                     + (" annuale" if annuale else ""))
    dati = {
        "mode": "subscription",
        "line_items[0][price]": await _prezzo(piano, annuale),
        "allow_promotion_codes": "true",  # i codici sconto creati nella dashboard di Stripe (Prodotti › Coupon)
        "line_items[0][quantity]": "1",
        "metadata[tipo]": "abbonamento",
        "metadata[piano]": piano,
        "subscription_data[metadata][username]": username,
        "subscription_data[metadata][consenso]": quando,
        "success_url": f"{sito}/chat?abbonamento=ok&sessione={{CHECKOUT_SESSION_ID}}",
        "cancel_url": f"{sito}/chat?abbonamento=annullato",
    }
    fine_prova = await asyncio.to_thread(prova_da_tenere, username, piano)
    if fine_prova:  # la pagina di Stripe dice «gratis fino al ...», poi il prezzo
        dati["subscription_data[trial_end]"] = str(int(fine_prova.timestamp()))
    return {"url": await _pagina(username, dati)}


async def libera_programma(ab: dict) -> None:
    """Toglie il passaggio al mese programmato su Stripe (l'abbonamento resta com'e'). Va fatto prima di ogni altro cambio: finche'
    c'e', Stripe rimette quello che era programmato."""
    if not ab.get("programma"):
        return
    try:
        await _stripe("POST", f"/subscription_schedules/{ab['programma']}/release")
    except ErroreStripe as exc:
        if exc.stato != 404:
            raise PagamentoError("Il cambio non è riuscito: riprova tra poco.") from exc


async def programma_mese(id_sub: str, voci: list[tuple[str, int]]) -> None:
    """Dall'anno al mese, ma quando finisce l'anno gia' pagato. voci: (prezzo al mese, quantita'). Cambiando il prezzo subito Stripe
    fa ripartire il periodo adesso e addebita il mese: l'anno pagato andrebbe perso. Con un programma il cambio aspetta la fine."""
    try:
        s = await _stripe("POST", "/subscription_schedules", {"from_subscription": id_sub})
    except ErroreStripe as exc:
        raise PagamentoError("Il cambio non è riuscito: riprova tra poco.") from exc
    try:
        ora = s["phases"][0]
        dati = {"end_behavior": "release", "proration_behavior": "none",
                "phases[0][start_date]": str(ora["start_date"]), "phases[0][end_date]": str(ora["end_date"]), "phases[0][proration_behavior]": "none",
                "phases[1][iterations]": "1", "phases[1][proration_behavior]": "none", "phases[1][billing_cycle_anchor]": "phase_start"}
        for i, voce in enumerate(ora["items"]):
            dati[f"phases[0][items][{i}][price]"] = _id(voce["price"])
            dati[f"phases[0][items][{i}][quantity]"] = str(voce.get("quantity") or 1)
        for i, (prezzo, quanti) in enumerate(voci):
            dati[f"phases[1][items][{i}][price]"] = prezzo
            dati[f"phases[1][items][{i}][quantity]"] = str(quanti)
        for i, sconto in enumerate(ora.get("discounts") or []):  # un codice sconto che dura resta anche dopo
            if _id(sconto.get("discount")):
                dati[f"phases[0][discounts][{i}][discount]"] = dati[f"phases[1][discounts][{i}][discount]"] = _id(sconto["discount"])
            elif _id(sconto.get("coupon")):
                dati[f"phases[0][discounts][{i}][coupon]"] = _id(sconto["coupon"])
        await _stripe("POST", f"/subscription_schedules/{s['id']}", dati)
    except (ErroreStripe, KeyError, IndexError, TypeError) as exc:
        await libera_programma({"programma": s.get("id")})  # a meta' non resta: l'abbonamento torna libero
        raise PagamentoError("Il cambio non è riuscito: riprova tra poco.") from exc


async def cambia_periodo(username: str, annuale: bool) -> dict:
    """Lo stesso piano, pagato ogni anno o ogni mese. All'anno: subito, si paga l'anno meno i giorni del mese non usati, e l'anno
    parte da oggi. Al mese: dalla fine dell'anno gia' pagato."""
    _controlla_attivi(username)
    await _niente_team(username)
    ab = await _rileggi_abbonamento(username)
    if not ab.get("id") or ab.get("stato") not in STATI_VIVI:
        raise PagamentoError("Non hai un abbonamento attivo.")
    if ab["stato"] == "past_due":
        raise PagamentoError("L'ultimo rinnovo non è stato pagato: prima aggiorna la carta in «Carta e fatture».")
    if ab.get("disdetto"):
        raise PagamentoError("L'abbonamento è disdetto: prima riattivalo.")
    ab, nota = await _senza_attese(username, ab), ""
    pf = _piano_fino_valido(ab.get("piano_fino"))
    if pf and pf["piano"] != ab["piano"]:
        raise PagamentoError(f"Dal {_giorno(pf['fino'])} passi a {piani.NOMI[ab['piano']]}: potrai cambiare da quel giorno.")
    piano, data, in_prova = ab["piano"], _giorno(ab.get("fine") or ""), ab["stato"] == "trialing"
    mese = bool(ab.get("annuale") and ab.get("programma"))  # aveva gia' chiesto di tornare al mese
    if annuale == bool(ab.get("annuale")) and not mese:
        raise PagamentoError("Paghi già ogni anno." if annuale else "Paghi già ogni mese.")
    if mese and not annuale:
        raise PagamentoError(f"Dal {data} paghi già ogni mese.")
    if mese:
        await libera_programma(ab)
        await _rileggi_abbonamento(username)
        testo = f"Fatto: continui a pagare ogni anno. Il {data} si rinnova a {_euro(int(ab.get('prezzo') or piani.PREZZI_ANNO[piano]))}."
    elif in_prova:  # non ha ancora pagato niente: cambia solo quanto paghera' il primo giorno
        fine = piani._data(ab.get("prova_fino") or ab.get("fine"))
        try:
            sub = await _stripe("POST", f"/subscriptions/{ab['id']}", {
                "items[0][id]": ab["voce"], "items[0][price]": await _prezzo(piano, annuale),
                "proration_behavior": "none", "trial_end": str(int(fine.timestamp()))})
        except ErroreStripe as exc:
            raise PagamentoError("Il cambio non è riuscito: riprova tra poco.") from exc
        await _registra(username, sub)
        testo = f"Fatto: fino al {data} è ancora gratis, poi paghi {prezzo_testo(piano, annuale)}."
    elif annuale:
        _controlla_vendita()
        await libera_programma(ab)
        try:
            sub = await _stripe("POST", f"/subscriptions/{ab['id']}", {
                "items[0][id]": ab["voce"], "items[0][price]": await _prezzo(piano, True), "billing_cycle_anchor": "now",
                "proration_behavior": "always_invoice", "payment_behavior": "pending_if_incomplete", "expand[]": "latest_invoice"})
        except ErroreStripe as exc:
            raise PagamentoError("Il cambio non è riuscito: riprova tra poco.") from exc
        fattura = sub.get("latest_invoice") if isinstance(sub.get("latest_invoice"), dict) else {}
        if sub.get("pending_update"):
            if fattura.get("hosted_invoice_url"):
                return {"url": fattura["hosted_invoice_url"],
                        "testo": "Per passare all'anno la banca chiede una conferma: completala sulla pagina di Stripe."}
            raise PagamentoError("La banca non ha accettato il pagamento: controlla la carta in «Carta e fatture».")
        ab = await _registra(username, sub) or ab
        pagato = int(fattura.get("amount_paid") or 0)
        nota = _nota_recesso(_giorno(_iso(time.time() + GIORNI_RECESSO * 86400)))
        testo = ("Fatto: ora paghi ogni anno. " + (f"Hai pagato {_euro(pagato)}: l'anno, meno i giorni del mese che non avevi ancora usato. "
                                                  if pagato else "")
                 + f"Si rinnova da solo il {_giorno(ab.get('fine') or '')}.")
    else:
        await programma_mese(ab["id"], [(await _prezzo(piano, False), 1)])
        await _rileggi_abbonamento(username)
        testo = f"Fatto: l'anno che hai pagato resta fino al {data}. Da quel giorno paghi {prezzo_testo(piano)}."
    _manda_email(username, "Ogni quanto paghi Jack", "Hai cambiato ogni quanto paghi", testo, nota=nota)
    return {"fatto": True, "testo": testo}


async def _metti_prezzo(ab: dict, piano: str, sale: bool, finisci_prova: bool = False) -> dict:
    """Cambia il prezzo dell'abbonamento su Stripe. Sale: paga subito la differenza per i giorni che restano (se la
    banca vuole una conferma, il cambio resta in attesa finche' l'utente non paga). Scende: nessun conguaglio, il
    prezzo nuovo vale dal prossimo rinnovo."""
    dati = {"items[0][id]": ab["voce"], "items[0][price]": await _prezzo(piano, bool(ab.get("annuale")))}
    if sale:
        dati.update({"proration_behavior": "always_invoice", "payment_behavior": "pending_if_incomplete",
                     "expand[]": "latest_invoice"})
        if finisci_prova:  # in prova: si paga adesso il piano nuovo, intero, e il mese parte da oggi
            dati["trial_end"] = "now"
    else:
        dati["proration_behavior"] = "none"
    try:
        return await _stripe("POST", f"/subscriptions/{ab['id']}", dati)
    except ErroreStripe as exc:
        raise PagamentoError("Il cambio di piano non è riuscito: riprova tra poco.") from exc


async def _cambia_piano(username: str, ab: dict, nuovo: str) -> dict:
    """Passare a un altro piano. Chi aveva chiesto di tornare al mese a fine anno ci torna lo stesso, col piano nuovo."""
    if not ab.get("programma") or ab.get("stato") == "past_due" or nuovo == ab["piano"] and not ab.get("piano_fino"):
        return await _cambia_piano_e_basta(username, ab, nuovo)
    await libera_programma(ab)
    if not ab.get("annuale"):  # il ritorno al mese e' gia' avvenuto: il programma era solo un avanzo
        return await _cambia_piano_e_basta(username, ab, nuovo)
    try:
        esito = await _cambia_piano_e_basta(username, {**ab, "programma": ""}, nuovo, mese=True)
    except PagamentoError:
        await programma_mese(ab["id"], [(await _prezzo(ab["piano"], False), 1)])
        raise
    if esito.get("fatto"):
        await programma_mese(ab["id"], [(await _prezzo(nuovo, False), 1)])
        await _rileggi_abbonamento(username)
    else:  # aspetta la conferma della banca: su un abbonamento a meta' non si programma niente
        esito["testo"] += " Poi scegli di nuovo se tornare a pagare ogni mese."
    return esito


async def _cambia_piano_e_basta(username: str, ab: dict, nuovo: str, mese: bool = False) -> dict:
    if ab.get("stato") == "past_due":
        raise PagamentoError("L'ultimo rinnovo non è stato pagato: prima aggiorna la carta in «Carta e fatture».")
    attuale = ab["piano"]  # quello che Stripe fara' pagare al prossimo rinnovo
    pf = _piano_fino_valido(ab.get("piano_fino"))
    su = piani.ORDINE.index
    pagato = pf["piano"] if pf and su(pf["piano"]) > su(attuale) else attuale  # quello gia' pagato per questo mese
    if su(nuovo) > su(pagato):
        _controlla_vendita()
    if nuovo == pagato and attuale == pagato:
        if ab.get("disdetto"):
            ab = await _riattiva(username, ab)
            return {"fatto": True, "testo": f"Abbonamento riattivato: {_quando_paga(ab)}."}
        raise PagamentoError(f"Hai già {piani.NOMI[nuovo]}.")
    # Scegliere un altro piano vuol dire restare: chi aveva disdetto si riattiva, ma solo a cambio riuscito. Prima si riattivava subito, e
    # se poi il cambio non andava in porto il mese dopo pagava senza averlo scelto.
    data = _giorno(ab.get("fine") or "")
    if nuovo == pagato:
        # Era stato chiesto di scendere: si annulla, resta il piano gia' pagato.
        ab = await _registra(username, await _metti_prezzo(ab, pagato, sale=False)) or ab
        if ab.get("disdetto"):
            await _riattiva(username, ab)
        return {"fatto": True, "testo": f"Fatto: resti su {piani.NOMI[pagato]}, anche dopo il {data}."}
    if su(nuovo) < su(pagato):
        if nuovo == attuale and not ab.get("disdetto"):
            raise PagamentoError(f"Dal {data} passi già a {piani.NOMI[nuovo]}.")
        if nuovo != attuale:
            await _registra(username, await _metti_prezzo(ab, nuovo, sale=False))

        def tieni(d: dict) -> None:
            salvato = dict(d.get("_abbonamento") or {})
            if salvato.get("id") == ab["id"]:
                salvato["piano_fino"] = {"piano": pagato, "fino": ab.get("fine")}
                d["_abbonamento"] = salvato

        await asyncio.to_thread(_aggiorna, username, tieni)
        if ab.get("disdetto"):
            await _riattiva(username, ab)
        return {"fatto": True, "testo": f"Fatto: fino al {data} resti su {piani.NOMI[pagato]}, poi passi a "
                f"{piani.NOMI[nuovo]} ({prezzo_testo(nuovo, bool(ab.get('annuale')) and not mese)})."}
    # Sale. Se prima era stato chiesto di scendere, si torna al piano pagato (senza conguaglio): cosi' la
    # differenza si calcola da quello che ha gia' pagato, non da quello piu' basso.
    sale = {"piano": nuovo, "riattiva": bool(ab.get("disdetto")), "torna": attuale if attuale != pagato else "", "pagato": pagato,
            "prezzo": ab.get("prezzo"), "fino": ab.get("fine"), "quando": int(time.time()), "attesa": False}
    da_ricordare = sale["riattiva"] or sale["torna"]
    await _segna_salita(username, ab["id"], sale if da_ricordare else None)
    in_prova = ab.get("stato") == "trialing"

    async def come_prima() -> None:
        try:
            await _annulla_salita(username, {**ab, "sale": sale})
        except PagamentoError:  # ci riprova il prossimo avviso di Stripe, o il prossimo controllo
            await _segna_salita(username, ab["id"], {**sale, "attesa": True})

    try:
        if attuale != pagato:
            ab = await _registra(username, await _metti_prezzo(ab, pagato, sale=False)) or ab
        sub = await _metti_prezzo(ab, nuovo, sale=True, finisci_prova=in_prova)
    except PagamentoError as exc:
        # Stripe non ha risposto: potrebbe aver incassato. Il segno resta, e si guarda com'e' andata al prossimo controllo.
        if da_ricordare and getattr(exc.__cause__, "codice", "") != "rete":
            await come_prima()
        raise
    if sub.get("pending_update"):
        if da_ricordare:
            await _segna_salita(username, ab["id"], {**sale, "attesa": True})
        fattura = sub.get("latest_invoice") if isinstance(sub.get("latest_invoice"), dict) else {}
        if fattura.get("hosted_invoice_url"):
            return {"url": fattura["hosted_invoice_url"],
                    "testo": f"Per passare a {piani.NOMI[nuovo]} la banca chiede una conferma: completala sulla pagina di Stripe."}
        if sale["torna"]:
            await come_prima()
        raise PagamentoError("La banca non ha accettato il pagamento: controlla la carta in «Carta e fatture».")
    nuovo_ab = await _registra(username, sub) or {}
    if nuovo_ab.get("disdetto"):  # pagato, ma Stripe non ha ancora tolto la disdetta
        return {"fatto": True, "testo": f"Fatto: ora hai {piani.NOMI[nuovo]}. L'abbonamento risulta ancora disdetto: per tenerlo dopo il "
                f"{_giorno(nuovo_ab.get('fine') or '')} premi «Riattiva»."}
    if in_prova:
        return {"fatto": True, "testo": f"Fatto: ora hai {piani.NOMI[nuovo]}. La prova gratuita finisce qui: hai pagato "
                f"{prezzo_testo(nuovo, bool(ab.get('annuale'))).rsplit(' ', 2)[0]}, e si rinnova da solo il "
                f"{_giorno(nuovo_ab.get('fine') or '')}."}
    return {"fatto": True, "testo": f"Fatto: ora hai {piani.NOMI[nuovo]}. Hai pagato solo la differenza per i giorni "
            f"che restano; dal {data} paghi {prezzo_testo(nuovo, bool(ab.get('annuale')) and not mese)}."}


async def _riattiva(username: str, ab: dict) -> dict:
    try:
        sub = await _stripe("POST", f"/subscriptions/{ab['id']}", {"cancel_at_period_end": "false"})
        if sub.get("cancel_at"):  # disdetta messa con una data precisa (es. dal portale): si toglie anche quella
            sub = await _stripe("POST", f"/subscriptions/{ab['id']}", {"cancel_at": ""})
    except ErroreStripe as exc:
        raise PagamentoError("Non sono riuscito a riattivare l'abbonamento: riprova tra poco.") from exc
    return await _registra(username, sub) or ab


async def disdici(username: str, riattiva: bool = False) -> dict:
    """«Disdici»: l'abbonamento resta fino alla fine del mese pagato, poi Gratis. riattiva: lo si tiene."""
    if not attivi():
        raise PagamentoError("I pagamenti non sono ancora attivi.")
    ab = await _rileggi_abbonamento(username)
    if not ab.get("id") or ab.get("stato") not in STATI_VIVI:
        raise PagamentoError("Non hai un abbonamento attivo.")
    if riattiva:
        if not ab.get("disdetto"):
            raise PagamentoError("L'abbonamento è già attivo.")
        await _niente_team(username)
        ab = await _riattiva(username, ab)
        return {"fatto": True, "testo": f"Abbonamento riattivato: {_quando_paga(ab)}."}
    if ab.get("stato") == "past_due" and not piani.piano_abbonamento(ab):
        return await _chiudi_sospeso(username, ab)
    if ab.get("disdetto"):
        raise PagamentoError("L'abbonamento è già disdetto.")
    ab = await _senza_attese(username, ab)
    await libera_programma(ab)
    try:
        sub = await _stripe("POST", f"/subscriptions/{ab['id']}", {"cancel_at_period_end": "true"})
    except ErroreStripe as exc:
        raise PagamentoError("Non sono riuscito a disdire: riprova tra poco.") from exc
    ab = await _registra(username, sub) or ab
    fine = _giorno(ab.get("fine_disdetta") or ab.get("fine") or "")
    piano = piani.NOMI[piani.piano_abbonamento(ab) or ab["piano"]]
    niente = "Non paghi niente: sei ancora in prova." if ab.get("stato") == "trialing" else "Non ti verrà addebitato più niente."
    testo = f"Abbonamento disdetto: resti su {piano} fino al {fine}, poi torni a Gratis. {niente}"
    _manda_email(username, "Abbonamento disdetto", "Abbonamento disdetto",
                 testo + " Se cambi idea, lo riattivi da Impostazioni › Piano prima di quella data.")
    return {"fatto": True, "testo": testo}


async def _chiudi_sospeso(username: str, ab: dict) -> dict:
    """Il rinnovo non e' stato pagato e i 7 giorni sono finiti: non c'e' niente da tenere fino a fine mese. Si chiude subito, cosi' Stripe
    smette di riprovare sulla carta."""
    await libera_programma(ab)
    try:
        await _registra(username, await _stripe("DELETE", f"/subscriptions/{ab['id']}"))
    except ErroreStripe as exc:
        raise PagamentoError("Non sono riuscito a disdire: riprova tra poco.") from exc
    testo = f"Abbonamento chiuso: {piani.NOMI[ab['piano']]} non ti verrà più addebitato."
    if await asyncio.to_thread(piani.piano_di, username) == "gratis":
        testo += " Resti su Gratis."
    _manda_email(username, "Abbonamento chiuso", "Abbonamento chiuso", testo + " Se cambi idea, ti riabboni da Impostazioni › Piano.")
    return {"fatto": True, "testo": testo}


async def portale(username: str, base: str = "") -> str:
    """«Carta e fatture»: il portale clienti di Stripe (cambiare carta, scaricare le fatture)."""
    if play_store.qui():
        raise PagamentoError(play_store.NON_SI_COMPRA)
    if not attivi():
        raise PagamentoError("I pagamenti non sono ancora attivi.")
    cliente = ((await asyncio.to_thread(preferenze.interni, username)).get("_stripe") or {}).get("cliente")
    if not cliente:
        raise PagamentoError("Non hai ancora pagato niente con Jack.")
    try:
        sessione = await _stripe("POST", "/billing_portal/sessions", {
            "customer": cliente, "return_url": f"{_indirizzo(base)}/chat?pagamenti=portale", "locale": "auto"})
    except ErroreStripe as exc:
        if exc.codice == "resource_missing" and await _cliente_sparito(username, cliente):
            raise PagamentoError("Non hai ancora pagato niente con Jack.") from exc
        if exc.stato == 400:
            print("[pagamenti] il portale clienti non e' pronto: salvalo in Stripe › Impostazioni › Billing › Customer portal")
        raise PagamentoError("La pagina per carta e fatture non è ancora pronta: riprova più tardi.") from exc
    return sessione["url"]


async def sincronizza(username: str) -> dict:
    """Chiede a Stripe com'e' l'abbonamento e qual e' la carta (ritorno dal portale, o un rinnovo che tarda)."""
    if not attivi():
        return stato(username)
    d = await asyncio.to_thread(preferenze.interni, username)
    ab, st = d.get("_abbonamento") or {}, d.get("_stripe") or {}
    if ab.get("id"):
        try:
            await _registra(username, await _stripe("GET", f"/subscriptions/{ab['id']}"))
        except ErroreStripe as exc:
            def segna(dati: dict) -> None:  # per non richiedere a ogni messaggio
                salvato = dict(dati.get("_abbonamento") or {})
                if salvato.get("id") != ab["id"]:
                    return
                if exc.stato == 404:
                    salvato["stato"] = "canceled"  # su Stripe non c'e' piu'
                salvato["controllato"] = time.time()
                dati["_abbonamento"] = salvato

            await asyncio.to_thread(_aggiorna, username, segna)
    if st.get("cliente"):
        with contextlib.suppress(PagamentoError):
            cliente = await _stripe("GET", f"/customers/{st['cliente']}")
            pm = _id((cliente.get("invoice_settings") or {}).get("default_payment_method"))
            if pm and pm != (st.get("carta") or {}).get("id"):
                await _salva_carta(username, pm)
    return await asyncio.to_thread(stato, username)


# ---------------------------------------------------------------- ricarica automatica

async def imposta_ricarica(username: str, corpo, base: str = "") -> dict:
    """Salva le scelte della ricarica automatica: {attiva} (e, se servono, euro, soglia, tetto). Se va accesa e non c'e' ancora una
    carta, ritorna {"url"} della pagina di Stripe dove salvarla (si accende al ritorno); se no {"ricarica": stato}."""
    _controlla_attivi(username)
    corpo = corpo if isinstance(corpo, dict) else {}

    def intero(nome: str, minimo: int, massimo: int, errore: str) -> int:
        v = corpo.get(nome)
        if isinstance(v, bool) or not isinstance(v, int) or not minimo <= v <= massimo:
            raise PagamentoError(errore)
        return v

    attiva = corpo.get("attiva")
    if not isinstance(attiva, bool):
        raise PagamentoError("Scelta non valida.")
    ora = crediti.ricarica(await asyncio.to_thread(preferenze.interni, username))
    corpo = {"euro": ora["euro"], "soglia": ora["soglia"], "tetto": ora.get("massimo") or 30, **corpo}
    euro = intero("euro", crediti.EXTRA_EURO_MIN, crediti.EXTRA_EURO_MAX,
                  f"La ricarica va da {crediti.EXTRA_EURO_MIN} a {crediti.EXTRA_EURO_MAX} €, in euro interi.")
    soglia = intero("soglia", crediti.SOGLIA_MIN, crediti.SOGLIA_MAX, "Scelta non valida.")
    tetto = intero("tetto", euro, crediti.TETTO_MAX,
                   f"«Al massimo ogni mese» va da {euro} € (almeno una ricarica intera) a {_numero(crediti.TETTO_MAX)} €.")
    d = await asyncio.to_thread(preferenze.interni, username)
    gia_accesa = crediti.ricarica(d).get("attiva") or crediti.ricarica(d).get("in_attesa_carta")
    if attiva and not gia_accesa:
        _controlla_vendita()
        if corpo.get("consenso") is not True:
            raise PagamentoError(CONSENSO_MANCANTE)
        await asyncio.to_thread(_registra_consenso, username, f"ricarica automatica da {euro} € (al massimo {tetto} € al mese)")
    serve_carta = attiva and not ((d.get("_stripe") or {}).get("carta") or {}).get("id")

    def metti(dati: dict) -> None:
        r = crediti.ricarica(dati)
        r.update(euro=euro, soglia=soglia, tetto=tetto, massimo=tetto if attiva else r.get("massimo") or 0,
                 attiva=attiva and not serve_carta, in_attesa_carta=serve_carta, avviso_tetto=False)
        if r["attiva"]:
            r["errore"] = ""  # riaccesa: l'errore di prima non conta piu'
        dati[crediti._RICARICA] = r

    await asyncio.to_thread(_aggiorna, username, metti)
    if serve_carta:
        sito = _indirizzo(base)
        return {"url": await _pagina(username, {
            "mode": "setup", "currency": "eur", "metadata[tipo]": "carta",
            "success_url": f"{sito}/chat?carta=ok&sessione={{CHECKOUT_SESSION_ID}}",
            "cancel_url": f"{sito}/chat?carta=annullato",
        })}
    return {"ricarica": (await asyncio.to_thread(stato, username))["ricarica"]}


async def _carta_dal_checkout(sessione: dict, username: str) -> dict:
    """Dopo la pagina di Stripe che salva la carta: diventa quella del cliente e la ricarica in attesa si accende."""
    si = sessione.get("setup_intent")
    if si and not isinstance(si, dict):
        si = await _stripe("GET", f"/setup_intents/{si}")  # nell'avviso di Stripe arriva solo l'id
    if sessione.get("status") != "complete" or not si or si.get("status") != "succeeded" or not si.get("payment_method"):
        return {"salvata": False}
    pm = _id(si.get("payment_method"))
    st = (await asyncio.to_thread(preferenze.interni, username)).get("_stripe") or {}
    testo = (st.get("carta") or {}).get("testo") if (st.get("carta") or {}).get("id") == pm else ""
    if not testo:  # ritorno in chat e avviso di Stripe arrivano entrambi: la seconda volta non serve rifarlo
        testo = await _salva_carta(username, pm, imposta_cliente=_id(sessione.get("customer")) or st.get("cliente", ""))
    accesa: list[bool] = []

    def accendi(d: dict) -> None:
        r = crediti.ricarica(d)
        if r.get("in_attesa_carta"):
            r.update(attiva=True, in_attesa_carta=False, errore="")
            d[crediti._RICARICA] = r
        accesa.append(bool(r.get("attiva")))

    await asyncio.to_thread(_aggiorna, username, accendi)
    return {"salvata": True, "carta": testo, "ricarica": accesa[0]}


def _perche(codice: str) -> str:
    return PERCHE.get(codice, "il pagamento non è andato.")


def _ricarica_riuscita(username: str, pi: dict):
    """Pagamento della ricarica riuscito: credito aggiunto (una volta sola) e spesa del mese aggiornata."""
    try:
        quanti = int((pi.get("metadata") or {}).get("crediti") or 0)
    except (TypeError, ValueError):
        quanti = 0
    importo = pi.get("amount")
    if str(pi.get("currency") or "").lower() != "eur" or not crediti.cifra_giusta(importo, quanti) or not pi.get("id"):
        print(f"[pagamenti] ricarica {pi.get('id')} pagata ma non riconosciuta: controllala in Stripe")
        return
    piano = crediti._piano(username)

    esito: list = []

    def metti(d: dict) -> None:
        aggiunti, totale = crediti.accredita_in(d, piano, quanti, str(pi["id"]))
        if not aggiunti:
            return  # gia' contata (ritorno e avviso di Stripe): niente da cambiare
        _segna_acquisto(d, {"id": str(pi["id"]), "pi": str(pi["id"]), "centesimi": int(importo), "crediti": quanti,
                            "quando": datetime.now(timezone.utc).isoformat(), "ricarica": True})
        esito.append((username, quanti, True, totale))
        r = crediti.ricarica(d)
        r.update(in_corso=0, pi="", in_attesa=0, ultima_ts=crediti._ora(), speso=int(r.get("speso") or 0) + int(importo),
                 ultima={"quando": datetime.now(timezone.utc).isoformat(), "euro": importo // 100, "crediti": quanti})
        crediti.da_dire(d, f"Ricarica automatica: {_euro(quanti // 4)} di credito aggiunti ({_euro(importo)}).")
        d[crediti._RICARICA] = r

    _aggiorna(username, metti)
    return esito[0] if esito else None


def _ricarica_fallita(username: str, perche: str, solo_se_pi: str = "") -> None:
    """Ricarica non riuscita: si spegne (niente tentativi a ripetizione sulla carta) e Jack lo dice in chat.
    solo_se_pi: dall'avviso di Stripe, vale solo per il pagamento che Jack sta ancora aspettando."""
    def metti(d: dict) -> None:
        r = crediti.ricarica(d)
        if solo_se_pi and r.get("pi") != solo_se_pi:
            return
        r.update(attiva=False, in_corso=0, pi="", in_attesa=0, errore=perche[0].upper() + perche[1:],
                 errore_quando=datetime.now(timezone.utc).isoformat())
        crediti.da_dire(d, f"La ricarica automatica non è riuscita: {perche} L'ho spenta: la riattivi quando vuoi in "
                           "Impostazioni › Credito.")
        d[crediti._RICARICA] = r

    _aggiorna(username, metti)


async def ricarica(username: str, servono: int = 0) -> tuple[bool, str]:
    """Aggiunge il credito della ricarica automatica, se serve e le regole dell'utente lo permettono.
    servono: le unita' che ci vogliono adesso per un lavoro (senza, conta la soglia scelta).
    Ritorna (adesso ce n'e' abbastanza?, perche' no)."""
    if not attivi():
        return False, ""
    piano = await asyncio.to_thread(crediti._piano, username)
    pronto: dict = {}

    def riserva(d: dict) -> None:
        r = crediti.ricarica(d)
        if not r.get("attiva"):
            return
        s = crediti._stato(d, piano)
        if s["extra"] >= (servono or int(r["soglia"])):
            pronto["gia"] = True  # un'altra ricarica e' appena arrivata
            return
        ora = crediti._ora()
        if not crediti.ricarica_possibile(r, ora):
            if int(r.get("speso") or 0) + int(r["euro"]) * 100 > int(r["tetto"]) * 100:
                pronto["motivo"] = f" La ricarica automatica è arrivata al tetto di {r['tetto']} € di questo mese."
                if not r.get("avviso_tetto"):
                    r["avviso_tetto"] = True
                    prossimo = crediti._adesso().month % 12  # dicembre -> gennaio
                    crediti.da_dire(d, f"La ricarica automatica è arrivata al tetto di {r['tetto']} € che hai scelto "
                                       f"per questo mese: riparte il 1° {MESI[prossimo]}. Puoi alzarlo in Impostazioni › Credito.")
                    d[crediti._RICARICA] = r
            elif ora - float(r.get("in_corso") or 0) < 600:
                pronto["motivo"] = " Sto già aggiungendo il credito: riprova tra qualche secondo."
            return
        st = d.get("_stripe") or {}
        if not st.get("cliente"):
            r.update(attiva=False, errore="Manca una carta salvata.")
            d[crediti._RICARICA] = r
            return
        r["in_corso"] = ora  # una alla volta: le altre richieste aspettano questa
        d[crediti._RICARICA] = r
        pronto.update(euro=int(r["euro"]), cliente=st["cliente"], carta=(st.get("carta") or {}).get("id") or "",
                      chiave=_chiave("ricarica"))

    await asyncio.to_thread(_aggiorna, username, riserva)
    if pronto.get("gia"):
        return True, ""
    if "euro" not in pronto:
        return False, pronto.get("motivo", "")
    euro = pronto["euro"]
    quanti = crediti.crediti_per_euro(euro)
    try:
        # La carta di adesso del cliente (se l'ha cambiata nel portale vale la nuova), se no quella salvata da Jack.
        cliente = await _stripe("GET", f"/customers/{pronto['cliente']}")
        pm = _id((cliente.get("invoice_settings") or {}).get("default_payment_method")) or pronto["carta"]
        if not pm:
            raise ErroreStripe("", 0, "senza_carta")
        pi = await _stripe("POST", "/payment_intents", {
            "amount": str(euro * 100), "currency": "eur", "customer": pronto["cliente"], "payment_method": pm,
            "off_session": "true", "confirm": "true",
            "automatic_payment_methods[enabled]": "true", "automatic_payment_methods[allow_redirects]": "never",
            "description": f"Jack · ricarica automatica, {_euro(quanti // 4)} di credito",
            "metadata[username]": username, "metadata[crediti]": str(quanti), "metadata[tipo]": "ricarica",
        }, chiave_unica=pronto["chiave"])
    except ErroreStripe as exc:
        if exc.codice == "rete":
            # Esito sconosciuto: resta «in corso» (niente secondo addebito); lo chiarisce l'avviso di Stripe.
            return False, " Sto aggiungendo il credito: riprova tra poco."
        if exc.codice == "resource_missing":
            await _cliente_sparito(username, pronto["cliente"])  # cosi' riaccendendola si salva di nuovo la carta
        await asyncio.to_thread(_ricarica_fallita, username, _perche(exc.codice))
        return False, " La ricarica automatica non è riuscita: trovi il motivo in Impostazioni › Credito."
    if pi.get("status") == "succeeded":
        _email_crediti(await asyncio.to_thread(_ricarica_riuscita, username, pi), int(pi.get("amount") or 0), ricarica=True)
        return True, ""
    if pi.get("status") == "processing":  # alcuni metodi (es. addebito SEPA) confermano dopo: arriva l'avviso di Stripe
        def aspetta(d: dict) -> None:
            r = crediti.ricarica(d)
            # Finche' la banca non conferma, questo importo conta nel tetto del mese e non ne parte un'altra.
            r.update(pi=pi.get("id") or "", in_attesa=int(pi.get("amount") or euro * 100), pi_ts=crediti._ora())
            d[crediti._RICARICA] = r

        await asyncio.to_thread(_aggiorna, username, aspetta)
        return False, " Sto aggiungendo il credito: arriva appena la banca conferma."
    # La banca vuole l'utente presente (o il pagamento non e' andato): si annulla e la ricarica si spegne.
    with contextlib.suppress(PagamentoError):
        await _stripe("POST", f"/payment_intents/{pi.get('id')}/cancel")
    await asyncio.to_thread(_ricarica_fallita, username, _perche("authentication_required"))
    return False, " La ricarica automatica non è riuscita: trovi il motivo in Impostazioni › Credito."


def programma_ricarica(username: str) -> None:
    """Da credito.con: il credito sta finendo. In sottofondo: nessuno aspetta."""
    _avvia(ricarica(username))


async def dopo_il_messaggio(username: str, dopo: dict) -> None:
    """Dopo una risposta in chat (in sottofondo): il controllo del rinnovo, se tarda."""
    try:
        if dopo.get("abbonamento"):
            await sincronizza(username)
    except Exception as exc:  # noqa: BLE001 - in sottofondo: si annota e basta
        print(f"[pagamenti] dopo il messaggio di «{username}»: {exc!r}")


crediti.ricarica_automatica = programma_ricarica


# ---------------------------------------------------------------- ritorno dalle pagine di Stripe e avvisi

async def conferma(username: str, id_sessione: str) -> dict:
    """Al ritorno da una pagina di Stripe: Jack chiede a Stripe com'e' andata (non si fida dell'indirizzo)."""
    if not id_sessione.startswith("cs_") or len(id_sessione) > 300 or not id_sessione.replace("_", "").isalnum():
        raise PagamentoError("Pagamento non trovato.")
    sessione = await _stripe("GET", f"/checkout/sessions/{id_sessione}", [("expand[]", "setup_intent")])
    if str((sessione.get("metadata") or {}).get("username") or "") != username:
        raise PagamentoError("Pagamento non trovato.")
    if sessione.get("mode") == "subscription":
        return {"tipo": "abbonamento", **await _abbonamento_dal_checkout(sessione, username)}
    if sessione.get("mode") == "setup":
        return {"tipo": "carta", **await _carta_dal_checkout(sessione, username)}
    esito = await asyncio.to_thread(accredita, sessione)
    _email_crediti(esito, int(sessione.get("amount_total") or 0))
    if not esito:
        return {"tipo": "crediti", "pagato": False}
    await asyncio.to_thread(_premia_invito, username, _pagamento(sessione))
    _, quanti, _, totale = esito
    return {"tipo": "crediti", "pagato": True, "crediti": quanti, "extra": totale}


def _pagamento(sessione: dict) -> str:
    """Il pagamento di un acquisto di credito, come lo chiameranno poi un recesso o un rimborso."""
    return _id(sessione.get("payment_intent")) or str(sessione.get("id") or "")


def _premia_invito(username: str, pagamento: str = "") -> None:
    """Chi ha pagato davvero: se era stato invitato, chi l'ha invitato riceve i suoi giorni di Plus. Una volta sola: si puo'
    chiamare sia al ritorno dalla pagina di Stripe sia dal suo avviso (prima, se la pagina arrivava per prima, il regalo
    non partiva)."""
    from . import inviti  # qui: inviti usa crediti, che usa i piani
    try:
        inviti.ha_pagato(username, pagamento)
    except Exception as exc:  # noqa: BLE001 - il pagamento conta comunque
        print(f"[pagamenti] regalo dell'invito non dato a chi ha invitato {username}: {exc}")


def _togli_premio(username: str, *pagamenti_resi: str) -> None:
    """Un pagamento tornato indietro (almeno per meta'): il regalo dato a chi aveva invitato si riprende."""
    from . import inviti
    for pagamento in pagamenti_resi:
        try:
            inviti.rimborsato(username, pagamento)
        except Exception as exc:  # noqa: BLE001 - il rimborso conta comunque
            print(f"[pagamenti] regalo dell'invito non ripreso a chi ha invitato {username}: {exc}")


async def gestisci_evento(evento: dict) -> None:
    """Un avviso di Stripe (gia' controllato con la firma). PagamentoError se Stripe va richiamato: si risponde con
    un errore e Stripe lo rimanda piu' tardi."""
    tipo = str(evento.get("type") or "")
    ogg = (evento.get("data") or {}).get("object") or {}
    from . import team_pagamenti  # qui dentro: team_pagamenti usa questo file
    if await team_pagamenti.gestisci(tipo, ogg):
        return  # del Team (abbonamento a fasce o crediti del Team): ha un suo cliente su Stripe
    if tipo in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
        if ogg.get("mode") not in ("subscription", "setup"):
            esito = await asyncio.to_thread(accredita, ogg)
            _email_crediti(esito, int(ogg.get("amount_total") or 0))
            if esito:
                await asyncio.to_thread(_premia_invito, esito[0], _pagamento(ogg))
            return
        nome = await _utente_di(ogg)
        if nome and ogg.get("mode") == "subscription":
            await _abbonamento_dal_checkout(ogg, nome)
        elif nome:
            await _carta_dal_checkout(ogg, nome)
    elif tipo.startswith("customer.subscription."):
        nome = await _utente_di(ogg)
        if nome:  # si rilegge da Stripe: gli avvisi possono arrivare in disordine
            await _registra(nome, await _stripe("GET", f"/subscriptions/{_id(ogg)}"), insisti=True)
    elif tipo in ("invoice.paid", "invoice.payment_failed"):
        dettagli = (ogg.get("parent") or {}).get("subscription_details") or {}
        id_sub = _id(ogg.get("subscription")) or _id(dettagli.get("subscription"))
        if not id_sub:
            return
        sub = await _stripe("GET", f"/subscriptions/{id_sub}")
        nome = await _utente_di(sub)
        if not nome:
            return
        salvato = await _registra(nome, sub, insisti=True) or {}
        if tipo == "invoice.paid" and int(ogg.get("amount_paid") or 0) > 0 and sub.get("status") in STATI_VIVI:
            await asyncio.to_thread(_premia_invito, nome, _id(ogg))  # ha pagato davvero (non la prova a 0 €)
        if tipo == "invoice.payment_failed" and ogg.get("billing_reason") == "subscription_cycle" and ogg.get("id"):
            def avvisa(d: dict) -> None:
                ab = dict(d.get("_abbonamento") or {})
                if ab.get("fattura_avvisata") == ogg["id"]:
                    return  # Stripe riprova piu' volte: si dice una volta sola
                ab["fattura_avvisata"] = ogg["id"]
                d["_abbonamento"] = ab
                crediti.da_dire(d, f"Il rinnovo di {piani.NOMI.get(salvato.get('piano'), 'Jack')} non è stato pagato: "
                                   "la banca l'ha rifiutato. Stripe riprova nei prossimi giorni; intanto aggiorna la carta "
                                   "in Impostazioni › Piano › Carta e fatture, se no il piano si ferma.")

            await asyncio.to_thread(_aggiorna, nome, avvisa)
    elif tipo == "invoice.upcoming":
        await _avvisa_rinnovo_annuale(ogg)
    elif tipo in ("payment_intent.succeeded", "payment_intent.payment_failed"):
        if (ogg.get("metadata") or {}).get("tipo") != "ricarica":
            return  # i pagamenti dalle pagine di Stripe arrivano con checkout.session.completed
        nome = await _utente_di(ogg)
        if nome and tipo == "payment_intent.succeeded":
            _email_crediti(await asyncio.to_thread(_ricarica_riuscita, nome, ogg), int(ogg.get("amount") or 0), ricarica=True)
        elif nome:
            errore = ogg.get("last_payment_error") or {}
            await asyncio.to_thread(_ricarica_fallita, nome, _perche(str(errore.get("decline_code") or errore.get("code") or "")),
                                    _id(ogg))
    elif tipo in ("charge.refunded", "charge.dispute.created"):
        await _rimborso_o_contestazione(tipo, ogg)
    elif tipo == "customer.updated":
        nome = await _utente_di(ogg)
        pm = _id((ogg.get("invoice_settings") or {}).get("default_payment_method"))
        if nome and pm:
            gia = ((await asyncio.to_thread(preferenze.interni, nome)).get("_stripe") or {}).get("carta") or {}
            if gia.get("id") != pm:  # carta cambiata nel portale
                await _salva_carta(nome, pm)


def _togli_rimborsati(username: str, pi: str, quota: float) -> int:
    """Rimborso o contestazione di un acquisto di crediti: si tolgono i crediti in proporzione a quanto e' tornato
    indietro (quota da 0 a 1), una volta sola anche se Stripe avvisa piu' volte. Ritorna quanti tolti adesso."""
    tolti = [0]
    piano = crediti._piano(username)

    def togli(d: dict) -> None:
        voci = [a for a in (d.get("_acquisti") or []) if isinstance(a, dict)]
        voce = next((a for a in voci if pi and a.get("pi") == pi), None)
        if not voce:
            return
        dovuti = min(int(voce.get("crediti") or 0), math.ceil(int(voce.get("crediti") or 0) * max(0.0, min(1.0, quota))))
        nuovi = dovuti - int(voce.get("tolti") or 0)
        if nuovi <= 0:
            return
        s = crediti._stato(d, piano)
        s["extra"] = max(0, int(s["extra"]) - nuovi)  # gia' usati in parte: si toglie quel che resta
        d[crediti._CHIAVE] = s
        voce["tolti"] = dovuti
        d["_acquisti"] = voci
        crediti.da_dire(d, f"Pagamento di {_euro(int(voce.get('centesimi') or 0))} rimborsato o contestato: "
                           "tolto il credito che ne restava.")
        tolti[0] = nuovi

    _aggiorna(username, togli)
    return tolti[0]


async def _chiudi_abbonamento_della(fattura_id: str, nome: str) -> None:
    """Abbonamento pagato con un addebito rimborsato per intero o contestato: si chiude subito."""
    fattura = await _stripe("GET", f"/invoices/{fattura_id}")
    dettagli = (fattura.get("parent") or {}).get("subscription_details") or {}
    id_sub = _id(fattura.get("subscription")) or _id(dettagli.get("subscription"))
    if not id_sub:
        return
    sub = await _stripe("GET", f"/subscriptions/{id_sub}")
    if sub.get("status") not in ("canceled", "incomplete_expired"):
        sub = await _stripe("DELETE", f"/subscriptions/{id_sub}")
    await _registra(nome, sub)
    await asyncio.to_thread(_aggiorna, nome, crediti.segna_reso)
    print(f"[pagamenti] abbonamento {id_sub} di «{nome}» chiuso: addebito rimborsato o contestato")


async def _rimborso_o_contestazione(tipo: str, ogg: dict) -> None:
    carica = ogg if tipo == "charge.refunded" else await _stripe("GET", f"/charges/{_id(ogg.get('charge'))}")
    nome = await _utente_di(carica)
    if not nome:
        return
    totale = int(carica.get("amount") or 0)
    if tipo == "charge.refunded":
        quota = (int(carica.get("amount_refunded") or 0) / totale) if totale else 1.0
    else:
        quota = 1.0  # contestazione: finche' non si chiude si considera tutto tolto
    pi = _id(carica.get("payment_intent"))
    if pi:
        await asyncio.to_thread(_togli_rimborsati, nome, pi, quota)
    if quota >= 0.5:
        fattura = await _fattura_del_pagamento(carica)
        await asyncio.to_thread(_togli_premio, nome, pi, fattura)
        if fattura and quota >= 0.999:
            await _chiudi_abbonamento_della(fattura, nome)


async def _fattura_del_pagamento(carica: dict) -> str:
    """La fattura pagata con questo addebito. Con la versione «basil» dell'API l'addebito non la dice piu' (il campo
    «invoice» non c'e'): si cerca tra i pagamenti delle fatture. Prima un abbonamento rimborsato restava aperto."""
    fattura = _id(carica.get("invoice"))
    pi = _id(carica.get("payment_intent"))
    if fattura or not pi:
        return fattura
    try:
        trovati = await _stripe("GET", "/invoice_payments", [("payment[type]", "payment_intent"),
                                                            ("payment[payment_intent]", pi), ("limit", "1")])
    except PagamentoError:
        return ""
    dati = trovati.get("data") or []
    return _id(dati[0].get("invoice")) if dati else ""


async def chiudi_tutto(username: str) -> None:
    """Account eliminato: si chiude il cliente su Stripe, che ferma subito l'abbonamento e toglie le carte salvate.
    PagamentoError se non si riesce: meglio non eliminare l'account che lasciare un abbonamento che addebita."""
    d = await asyncio.to_thread(preferenze.interni, username)
    cliente = (d.get("_stripe") or {}).get("cliente")
    if not cliente:
        return
    if not attivi():
        if piani.piano_abbonamento(d.get("_abbonamento")):
            raise PagamentoError("Non riesco a fermare l'abbonamento in questo momento: scrivi all'assistenza. "
                                 "L'account non è stato eliminato.")
        return
    try:
        await _stripe("DELETE", f"/customers/{cliente}")
    except ErroreStripe as exc:
        if exc.stato != 404:  # 404: gia' chiuso
            raise PagamentoError("Non riesco a fermare l'abbonamento in questo momento: riprova tra poco. "
                                 "L'account non è stato eliminato.") from exc


def stato(username: str, letti: dict | None = None) -> dict:
    """Per Impostazioni › Piano: abbonamento, carta salvata, ricarica automatica, prezzi e limiti."""
    d = letti if letti is not None else (preferenze.interni(username) if username else {})
    ab = d.get("_abbonamento") or {}
    piano = piani.piano_abbonamento(ab)
    abbonamento = None
    if piano:
        pf = _piano_fino_valido(ab.get("piano_fino"))
        sale = ab.get("sale") or {}
        if sale.get("torna") and ab["piano"] == sale["pagato"]:  # il cambio verso l'alto aspetta la banca: per ora vale la scelta di prima
            pf = _piano_fino_valido({"piano": sale["pagato"], "fino": sale["fino"]})
            ab = {**ab, "piano": sale["torna"], "prezzo": sale["prezzo"]}
        insoluto = ab.get("stato") == "past_due"
        dal = piani._data(ab.get("insoluto_dal"))
        abbonamento = {
            "piano": ab["piano"],  # quello che si paga al prossimo rinnovo
            "piano_ora": piano,    # quello che vale adesso (puo' essere piu' alto fino alla fine del mese)
            "prezzo": ab.get("prezzo") or (piani.PREZZI_ANNO if ab.get("annuale") else piani.PREZZI)[ab["piano"]],
            "annuale": bool(ab.get("annuale")),
            "poi_mese": bool(ab.get("annuale") and ab.get("programma") and not ab.get("disdetto")),  # a «rinnovo» torna al mese
            "rinnovo": _giorno(ab.get("fine") or ""),
            "periodo": [ab.get("inizio") or "", ab.get("fine") or ""],  # per stimare la differenza di un cambio verso l'alto
            "disdetto": bool(ab.get("disdetto")),
            "termina": _giorno(ab.get("fine_disdetta") or ab.get("fine") or "") if ab.get("disdetto") else "",
            "cambio_il": _giorno(pf["fino"]) if pf and pf["piano"] != ab["piano"] else "",
            "insoluto": insoluto,
            "insoluto_fino": _giorno((dal + piani.GRAZIA_INSOLUTO).isoformat()) if insoluto and dal else "",
            "in_prova": ab.get("stato") == "trialing",  # abbonato durante la prova: il primo addebito e' a «rinnovo»
            "dal": _abbonato_dal(ab),  # AAAA-MM-GG: il giorno da cui e' abbonato, senza interruzioni
            "piano_cambiato": bool(ab.get("piano_cambiato")),  # allora «dal» e' il giorno dell'abbonamento, non del piano di adesso
        }
    fine_prova = None if abbonamento else prova_da_tenere(username, piani.PIANO_PROVA, d)
    r = crediti.ricarica(d)
    st = d.get("_stripe") or {}
    return {
        "attivi": attivi(),
        "si_compra": si_compra(username),
        "manca_venditore": manca_venditore(),
        "recesso": contratti_recedibili(d),
        "prezzi": piani.PREZZI,
        "prezzi_anno": piani.PREZZI_ANNO,
        "abbonamento": abbonamento,
        # Rinnovo non pagato e 7 giorni finiti: il piano e' fermo ma l'abbonamento c'e' ancora (si sistema la carta, o si chiude).
        "sospeso": {"piano": ab["piano"], "prezzo": ab.get("prezzo"), "annuale": bool(ab.get("annuale"))}
        if not piano and ab.get("stato") == "past_due" and ab.get("piano") in piani.ORDINE[1:] else None,
        "carta": (st.get("carta") or {}).get("testo") or "",
        "cliente": bool(st.get("cliente")),
        "plus_paghi_dal": _giorno(fine_prova.isoformat()) if fine_prova else "",  # abbonandosi a Plus adesso
        "ricarica": {**{k: r.get(k) for k in ("attiva", "euro", "soglia", "tetto", "speso", "errore", "in_attesa_carta")},
                     "ultima": r.get("ultima") or None},
        "limiti": {"soglia_min": crediti.SOGLIA_MIN, "soglia_max": crediti.SOGLIA_MAX, "tetto_max": crediti.TETTO_MAX},
    }


# ---------------------------------------------------------------- recesso entro 14 giorni (art. 52 e 54-bis)

def _ts(iso_o_secondi) -> float:
    if isinstance(iso_o_secondi, (int, float)):
        return float(iso_o_secondi)
    d = piani._data(iso_o_secondi)
    return d.timestamp() if d else 0.0


def contratti_recedibili(d: dict) -> list[dict]:
    """I contratti da cui si puo' ancora recedere: l'abbonamento nei 14 giorni da quando e' nato (o
    da quando si e' passati a pagare l'anno: e' un altro acquisto), e ogni acquisto di
    crediti nei suoi 14 giorni. Per ognuno: id, cosa (detto per bene) e fino a quando."""
    adesso = time.time()
    finestra = GIORNI_RECESSO * 86400
    fuori: list[dict] = []
    ab = d.get("_abbonamento") or {}
    anno = int(ab.get("anno_dal") or 0)
    nato = _ts(max(int(ab.get("creato") or 0), anno))
    if ab.get("id") and ab.get("stato") in STATI_VIVI and nato and adesso < nato + finestra and ab.get("piano") in piani.NOMI:
        fuori.append({"id": "abbonamento", "fino": _giorno(_iso(nato + finestra)),
                      "testo": f"Abbonamento {'annuale ' if anno else ''}Jack {piani.NOMI[ab['piano']]} del {_giorno(_iso(nato))}"})
    for a in d.get("_acquisti") or []:
        quando = _ts(a.get("quando")) if isinstance(a, dict) else 0
        if not quando or a.get("receduto") or adesso >= quando + finestra:
            continue
        fuori.append({"id": str(a.get("id")), "fino": _giorno(_iso(quando + finestra)),
                      "testo": f"Credito da {_euro(int(a.get('centesimi') or 0))} del {_giorno(_iso(quando))}"})
    return fuori


async def _rimborsa(pagati: list[tuple[str, int]], quanto: int, chiave: str, username: str, motivo: str = "recesso") -> int:
    """Rimborsa «quanto» (centesimi) sui pagamenti indicati, dal piu' recente. Chiavi fisse: se si riprova, Stripe
    non rimborsa due volte. Ritorna quanto e' stato rimborsato davvero."""
    fatto = 0
    for pi, centesimi in pagati:
        parte = min(quanto - fatto, centesimi)
        if parte <= 0:
            break
        if not pi:
            continue
        try:
            await _stripe("POST", "/refunds", {
                "payment_intent": pi, "amount": str(parte), "reason": "requested_by_customer",
                "metadata[username]": username, "metadata[motivo]": motivo,
            }, chiave_unica=f"jack-{chiave}-{pi}-{parte}")
            fatto += parte
        except PagamentoError as exc:
            print(f"[pagamenti] rimborso di {parte} centesimi su {pi} non riuscito ({exc}): fallo a mano in Stripe")
    return fatto


async def _recedi_abbonamento(username: str) -> dict:
    """Chiude subito l'abbonamento e rimborsa la parte non usata (art. 57: si paga solo il servizio gia' avuto)."""
    ab = await _rileggi_abbonamento(username)
    if not ab.get("id") or ab.get("stato") not in STATI_VIVI:
        raise PagamentoError("Non hai un abbonamento attivo.")
    pagati: list[tuple[str, int, int]] = []
    fatture_pagate: list[str] = []
    if ab.get("stato") != "trialing":  # in prova non e' stato pagato niente
        pagati, fatture_pagate, vecchie = await _pagati_del_periodo(ab["id"], piani._data(ab.get("inizio")))
        if time.time() < int(ab.get("creato") or 0) + GIORNI_RECESSO * 86400:
            fatture_pagate += vecchie  # il contratto e' tutto nei 14 giorni, anche il mese pagato prima di passare all'anno
    totale = sum(x[1] for x in pagati)
    resi = _non_usati(pagati, piani._data(ab.get("fine")))
    try:
        sub = await _stripe("DELETE", f"/subscriptions/{ab['id']}")
    except ErroreStripe as exc:
        if exc.stato != 404:
            raise PagamentoError("Non sono riuscito a chiudere l'abbonamento: riprova tra poco.") from exc
        sub = None  # gia' chiuso su Stripe
    if sub:
        await _registra(username, sub)
    rimborso = sum(c for _, c in resi)
    rimborsato = await _rimborsa(resi, rimborso, f"recesso-{ab['id']}", username)
    if rimborso > 0:
        await asyncio.to_thread(_aggiorna, username, crediti.segna_reso)
        if rimborso * 2 >= totale:
            await asyncio.to_thread(_togli_premio, username, *fatture_pagate)
    return {"totale": totale, "trattenuto": totale - rimborso, "rimborso": rimborso, "rimborsato": rimborsato,
            "in_prova": ab.get("stato") == "trialing"}


async def _recedi_acquisto(username: str, id_acquisto: str) -> dict:
    """Crediti comprati: si tolgono quelli non usati e si rimborsano (quelli gia' usati sono servizio avuto)."""
    piano = await asyncio.to_thread(crediti._piano, username)
    trovato: dict = {}

    def togli(d: dict) -> None:
        voci = [dict(a) for a in (d.get("_acquisti") or []) if isinstance(a, dict)]
        voce = next((a for a in voci if a.get("id") == id_acquisto and not a.get("receduto")), None)
        if not voce:
            return
        s = crediti._stato(d, piano)
        resi = max(0, min(int(voce.get("crediti") or 0), s["extra"]))
        s["extra"] -= resi
        d[crediti._CHIAVE] = s
        # «tolti» = tutto l'acquisto gia' sistemato: quando Stripe avvisa del rimborso (charge.refunded)
        # _togli_rimborsati non toglie una seconda volta (prima toglieva anche da altri acquisti).
        voce.update(receduto=datetime.now(timezone.utc).isoformat(), crediti_resi=resi,
                    tolti=int(voce.get("crediti") or 0))
        d["_acquisti"] = voci
        trovato.update(voce)

    await asyncio.to_thread(_aggiorna, username, togli)
    if not trovato:
        raise PagamentoError("Questo acquisto non si può più recedere.")
    comprati, centesimi, resi = int(trovato.get("crediti") or 0), int(trovato.get("centesimi") or 0), int(trovato["crediti_resi"])
    rimborso = math.ceil(centesimi * resi / comprati) if comprati else 0  # arrotondato a favore di chi recede
    rimborsato = await _rimborsa([(str(trovato.get("pi") or ""), centesimi)], rimborso, f"recesso-{id_acquisto}", username)
    if rimborso * 2 >= centesimi > 0:
        await asyncio.to_thread(_togli_premio, username, str(trovato.get("pi") or trovato.get("id") or ""))
    return {"totale": centesimi, "trattenuto": centesimi - rimborso, "rimborso": rimborso, "rimborsato": rimborsato,
            "crediti_resi": resi, "crediti_usati": comprati - resi}


async def recedi(username: str, quale: str, nome: str, email: str, base: str = "") -> dict:
    """«Recedi dal contratto qui» → «Conferma recesso». Chiude, rimborsa e manda la ricevuta (contenuto, data e ora)."""
    if not _env("STRIPE_SECRET_KEY"):
        raise PagamentoError("I pagamenti non sono attivi: scrivi all'assistenza.")
    nome = " ".join(str(nome or "").split())[:120]
    email = str(email or "").strip().lower()
    if len(nome) < 2:
        raise PagamentoError("Scrivi il tuo nome e cognome.")
    if not users.email_valida(email):
        raise PagamentoError("Scrivi un'email valida: ti mandiamo lì la ricevuta.")
    d = await asyncio.to_thread(preferenze.interni, username)
    contratto = next((c for c in contratti_recedibili(d) if c["id"] == str(quale or "")), None)
    if not contratto:
        raise PagamentoError("Da questo contratto non si può più recedere: sono passati 14 giorni, o l'hai già fatto.")
    arrivato = datetime.now(timezone.utc)
    if contratto["id"] == "abbonamento":
        esito = await _recedi_abbonamento(username)
    else:
        esito = await _recedi_acquisto(username, contratto["id"])
    dichiarazione = f"Io, {nome}, comunico il recesso dal contratto: {contratto['testo']}."
    manca = esito["rimborso"] - esito["rimborsato"]

    def registra(dd: dict) -> None:
        voci = [v for v in (dd.get("_recessi") or []) if isinstance(v, dict)]
        voci.append({"quando": arrivato.isoformat(), "contratto": contratto["testo"], "nome": nome, "email": email,
                     "dichiarazione": dichiarazione, "rimborso": esito["rimborso"], "rimborsato": esito["rimborsato"]})
        dd["_recessi"] = voci[-50:]

    await asyncio.to_thread(_aggiorna, username, registra)
    if esito["rimborso"] <= 0:
        soldi = ("Eri ancora in prova gratuita: non avevi pagato niente, quindi non c'è niente da rimborsare."
                 if esito.get("in_prova") or not esito["totale"] else
                 "Avevi già usato tutto quello che avevi pagato: non resta niente da rimborsare.")
    elif manca <= 0:
        soldi = (f"Ti rimborsiamo {_euro(esito['rimborso'])} sullo stesso metodo di pagamento: di solito arrivano in "
                 "5-10 giorni lavorativi.")
    else:
        soldi = f"Ti rimborsiamo {_euro(esito['rimborso'])} sullo stesso metodo di pagamento entro 14 giorni."
    if esito["trattenuto"] > 0 and esito["rimborso"] > 0:
        soldi += (f" Su {_euro(esito['totale'])} pagati teniamo {_euro(esito['trattenuto'])}, "
                  + ("la parte che hai già usato." if contratto["id"] == "abbonamento"
                     else f"i {_numero(esito.get('crediti_usati') or 0)} crediti che hai già usato."))
    chiuso = ("L'abbonamento è chiuso da adesso: torni al piano Gratis." if contratto["id"] == "abbonamento"
              else f"Abbiamo tolto i {_euro(int(esito.get('crediti_resi') or 0) // 4)} di credito non usati.")
    s = email_sender.sicuro
    righe = [f"Dichiarazione: «{s(dichiarazione)}»", f"Inviata da: {s(nome)} ({s(email)})",
             f"Ricevuta il {conferme.quando(arrivato)}", chiuso, soldi]
    if manca > 0:
        print(f"[pagamenti] recesso di «{username}»: da rimborsare a mano {_euro(manca)} in Stripe")
    _manda_email(username, "Abbiamo ricevuto il tuo recesso", "Recesso ricevuto",
                 "Questa è la ricevuta della tua dichiarazione di recesso: conservala.", righe,
                 base=base, a=email,
                 copia_assistenza=(f"Rimborso da completare a mano in Stripe (Pagamenti › il pagamento › Rimborsa): "
                                   f"{_euro(manca)}." if manca > 0 else True))
    return {"fatto": True, "testo": f"Recesso fatto. {chiuso} {soldi} Ti abbiamo mandato la ricevuta a {email}."}


def firma_valida(corpo: bytes, intestazione: str, segreto: str, adesso: float | None = None) -> bool:
    """Controllo della firma di Stripe (intestazione Stripe-Signature: t=...,v1=...)."""
    if not segreto or not intestazione:
        return False
    parti = [x.split("=", 1) for x in intestazione.split(",") if "=" in x]
    tempi = [v for k, v in parti if k.strip() == "t"]
    firme = [v.strip() for k, v in parti if k.strip() == "v1"]
    if not tempi or not firme:
        return False
    try:
        quando = int(tempi[0])
    except ValueError:
        return False
    if abs((adesso or time.time()) - quando) > TOLLERANZA_FIRMA:
        return False
    attesa = hmac.new(segreto.encode(), f"{quando}.".encode() + corpo, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(attesa, f) for f in firme)
