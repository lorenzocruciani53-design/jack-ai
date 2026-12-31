"""Jack Team: il pagamento (a fasce di persone) e il monte crediti in comune.

Pagamento
- Fasce: fino a 5, 15 o 50 persone (TEAM_FASCE, in centesimi al mese, IVA inclusa). L'anno costa 11 mesi.
- Un Team ha un suo cliente su Stripe, separato da quello delle persone: chi paga puo' cambiare, chi elimina il
  proprio account non ferma il Team, e l'abbonamento personale non si confonde mai con quello del Team.
- Due abbonamenti insieme no (Lorenzo, 24/12): chi paga il Team non paga anche Plus, Pro o Max. Se ne ha uno, prima di
  aprire Stripe gli si dice che non si rinnovera' piu' (lascia_piano), e si disdice solo a Team pagato; finche' il Team
  si rinnova non ne puo' prendere un altro (paga_team). Vale per chi paga: chi e' invitato non ha un secondo abbonamento.
- Un Team nuovo non ha giorni di prova (dal 30/12/2026): parte quando si paga. Chi aveva gia' la prova la finisce, e se si abbona paga quel giorno.
- Si raccolgono la partita IVA e l'indirizzo per la fattura (pagina di Stripe).
- Cambio di fascia: salendo si paga subito la differenza dei giorni che restano; scendendo, dal rinnovo dopo.
  Non si scende sotto le persone che ci sono.
- Gli avvisi di Stripe (pagamenti.gestisci_evento) arrivano qui per primi: se sono del Team li tratta questo file.

Monte crediti
- Chi ha Jack solo grazie al Team (piano personale Gratis) usa i crediti di Plus per i messaggi, come sempre; le
  risposte col ragionamento profondo (che costano davvero) si scalano ANCHE dal monte del Team, uno per tutti,
  che riparte ogni lunedi'. L'ultimo pezzo (DA_PARTE) e' solo per il modello veloce, che costa pochissimo: cosi' un'azienda non resta
  subito coi gratuiti, che coi suoi dati sono pochi e in comune con tutto Jack (31/12/2026). Finito anche quello, i gratuiti fino a
  lunedi' (o finche' chi paga aggiunge crediti). Dal monte si pagano anche @Jack nelle chat del Team, i riassunti e i Tavoli
  (ai_router.chiamata_del_team), sul conto di chi li chiede: qualunque piano abbia lui, sono cose del Team. Chi ha un suo piano Plus/Pro/Max usa il suo e non tocca il monte.
- La scorta paga TUTTO il costo di Jack per queste persone (anche la parte del credito del messaggio): cosi' la
  spesa vera di una fascia non supera mai la sua scorta, qualunque sia il numero di persone (crediti.addebita_dollari).
- Un limite a persona (impostazioni del Team: «limite_persona», crediti a settimana): se il titolare non l'ha
  scelto vale un quarto della scorta (LIMITE_PREDEFINITO), cosi' una persona sola non la finisce a tutti. 0 = nessuno.

Posto potenziato
- Chi paga puo' dare un posto potenziato a qualcuno del Team: +49 € al mese a posto (POTENZIATO, l'anno 11 mesi),
  una voce in piu' dello stesso abbonamento su Stripe con quantita' = posti. Chi ce l'ha ha 2,5 volte l'uso di Plus
  tutto suo («plus_potenziato» in crediti.py), e non tocca la scorta.
- Si da' solo con l'abbonamento attivo e pagato (non in prova). Salendo si paga subito la parte dei giorni che
  restano; togliendolo, i giorni non usati diventano credito sul prossimo rinnovo.
- Un posto vale per una persona alla settimana: tolto a uno e dato a un altro, per il secondo parte da lunedi' (segna_posti).
- Le foto top si pagano coi crediti (piani.prenota_foto): per chi ha Jack dal Team, dalla scorta.
- A chi paga: un avviso all'80% e uno quando il monte e' finito, una volta a settimana. Mai ricariche automatiche.
- Crediti in piu' per il Team: si comprano a pacchetti, solo con un OK esplicito, e non scadono.
I conti (caso peggiore, tutto usato fino in fondo, IVA e commissioni tolte): fascia 5 +17 € al mese, 15 +35 €,
50 +72 €; ogni posto potenziato +16 € (49 € contro ~22 $ di costo massimo). Vedi MOTORI_AI.md.
"""
from __future__ import annotations

import asyncio
import json
import math
import time
from datetime import datetime, timedelta, timezone

from . import crediti, media, team
from .lingue import di as lingua_di
from .lingue import tr

TEAM_FASCE = {5: 4900, 15: 9900, 50: 19900}      # persone: centesimi al mese
# Le fasce che si vendono: tutte, da quando nel Team si invitano persone (20/12). Prima solo la piu' piccola.
FASCE_IN_VENDITA = set(TEAM_FASCE)
MESI_ANNO = 11                                     # l'anno costa 11 mesi (uno in regalo; fino al 27/12/2026 due)
MONTE = {5: 5000, 15: 10000, 50: 20000}            # crediti a settimana del monte, per fascia
MONTE_PROVA = 2000                                 # in prova: un assaggio
VERSIONE_CONDIZIONI_TEAM = "2026-12-27"  # le condizioni del Team (/condizioni-team) che chi paga ha accettato
POTENZIATO = 4900                                  # centesimi al mese per un posto potenziato (l'anno: 11 mesi)
DA_PARTE = 0.10                                    # l'ultimo pezzo della scorta (e della parte di ognuno): solo il modello veloce
LIMITE_PREDEFINITO = 0.25                          # senza un limite scelto: un quarto della scorta a persona
PACCHETTI_TEAM = (25, 50, 100)                     # euro: crediti in piu' per il Team (crediti.crediti_per_euro)
PERIODI = ("mese", "anno")
STATI_VIVI = ("active", "trialing", "past_due")
_PREZZI: dict[str, str] = {}


def prezzo(persone: int, periodo: str) -> int:
    return TEAM_FASCE[persone] * (MESI_ANNO if periodo == "anno" else 1)


def prezzo_potenziato(periodo: str) -> int:
    return POTENZIATO * (MESI_ANNO if periodo == "anno" else 1)


def fascia_per(n_persone: int) -> int:
    return next((f for f in sorted(TEAM_FASCE) if f >= n_persone), max(TEAM_FASCE))


def _pg():
    from . import pagamenti  # qui dentro: pagamenti chiama questo file
    return pagamenti


def _iso(secondi) -> str:
    return datetime.fromtimestamp(int(secondi), timezone.utc).isoformat() if secondi else ""


# --- Stripe: cliente, prezzi, pagina ---------------------------------------------------------------------------
async def _cliente(t: dict, username: str) -> str:
    gia = (t.get("stripe") or {}).get("cliente")
    if gia:
        return gia
    from . import users
    pg = _pg()
    profilo = await asyncio.to_thread(users.ottieni_utente, username) or {}
    azienda = t.get("azienda") or {}
    dati = {"metadata[team]": t["id"], "preferred_locales[0]": "it",
            "name": (azienda.get("ragione_sociale") or t["nome"])[:200]}
    email = str(azienda.get("email") or profilo.get("email") or "")
    if "@" in email:
        dati["email"] = email
    nuovo = pg._id(await pg._stripe("POST", "/customers", dati, chiave_unica=f"jack-team-cliente-{t['id']}"))
    tenuto: list[str] = []

    def metti(x: dict) -> None:
        st = dict(x.get("stripe") or {})
        st.setdefault("cliente", nuovo)
        x["stripe"] = st
        tenuto.append(st["cliente"])

    await asyncio.to_thread(team.cambia, t["id"], metti)
    return tenuto[0]


def _fascia_del_prezzo(p: dict) -> tuple[int, str] | None:
    """(persone, periodo) di un prezzo, solo se e' un prezzo del Team di Jack, in euro, e la cifra torna."""
    if not isinstance(p, dict) or str(p.get("currency") or "").lower() != "eur":
        return None
    meta = p.get("metadata") or {}
    try:
        persone = int(meta.get("persone") or 0)
    except ValueError:
        return None
    intervallo = (p.get("recurring") or {}).get("interval")
    periodo = {"month": "mese", "year": "anno"}.get(intervallo or "")
    if meta.get("tipo") != "team" or persone not in TEAM_FASCE or not periodo:
        return None
    return persone, periodo


def _potenziato_del_prezzo(p: dict) -> str | None:
    """Il periodo di un prezzo del posto potenziato di Jack Team (in euro e con la cifra giusta), o None."""
    if not isinstance(p, dict) or str(p.get("currency") or "").lower() != "eur":
        return None
    periodo = {"month": "mese", "year": "anno"}.get((p.get("recurring") or {}).get("interval") or "")
    if (p.get("metadata") or {}).get("tipo") != "team_potenziato" or not periodo:
        return None
    # Chi l'ha preso quando l'anno costava 10 mesi tiene il suo prezzo.
    return periodo if int(p.get("unit_amount") or 0) in (prezzo_potenziato(periodo), POTENZIATO * (10 if periodo == "anno" else 1)) else None


async def _prezzo_potenziato_stripe(periodo: str) -> str:
    pg = _pg()
    cent = prezzo_potenziato(periodo)
    chiave = f"jack_team_potenziato_{periodo}_{cent}"
    if chiave in _PREZZI:
        return _PREZZI[chiave]
    trovati = await pg._stripe("GET", "/prices", [("lookup_keys[]", chiave), ("active", "true"), ("limit", "1")])
    p = next(iter(trovati.get("data") or []), None)
    if not p:
        p = await pg._stripe("POST", "/prices", {
            "currency": "eur", "unit_amount": str(cent), "recurring[interval]": "month" if periodo == "mese" else "year",
            "product_data[name]": "Jack Team · posto potenziato", "lookup_key": chiave, "transfer_lookup_key": "true",
            "metadata[tipo]": "team_potenziato", "tax_behavior": "inclusive",
        }, chiave_unica=f"jack-prezzo-{chiave}")
    if _potenziato_del_prezzo(p) != periodo:
        print(f"[team_pagamenti] il prezzo {p.get('id')} ({chiave}) non torna: controllalo in Stripe")
        raise pg.PagamentoError("Il pagamento non è partito: riprova tra poco.")
    _PREZZI[chiave] = p["id"]
    return p["id"]


async def _prezzo_stripe(persone: int, periodo: str) -> str:
    pg = _pg()
    cent = prezzo(persone, periodo)
    chiave = f"jack_team{persone}_{periodo}_{cent}"
    if chiave in _PREZZI:
        return _PREZZI[chiave]
    trovati = await pg._stripe("GET", "/prices", [("lookup_keys[]", chiave), ("active", "true"), ("limit", "1")])
    p = next(iter(trovati.get("data") or []), None)
    if not p:
        p = await pg._stripe("POST", "/prices", {
            "currency": "eur", "unit_amount": str(cent), "recurring[interval]": "month" if periodo == "mese" else "year",
            "product_data[name]": f"Jack Team fino a {persone} persone", "lookup_key": chiave, "transfer_lookup_key": "true",
            "metadata[tipo]": "team", "metadata[persone]": str(persone), "tax_behavior": "inclusive",
        }, chiave_unica=f"jack-prezzo-{chiave}")
    if _fascia_del_prezzo(p) != (persone, periodo) or p.get("unit_amount") != cent:
        print(f"[team_pagamenti] il prezzo {p.get('id')} ({chiave}) non torna: controllalo in Stripe")
        raise pg.PagamentoError("Il pagamento non è partito: riprova tra poco.")
    _PREZZI[chiave] = p["id"]
    return p["id"]


def _riassunto(sub: dict) -> dict:
    voci = (sub.get("items") or {}).get("data") or []
    # La voce della fascia e quella dei posti potenziati: Stripe non garantisce l'ordine, si riconoscono dal prezzo.
    voce = next((v for v in voci if _fascia_del_prezzo(v.get("price") or {})), voci[0] if voci else {})
    pot = next((v for v in voci if _potenziato_del_prezzo(v.get("price") or {})), {})
    fascia = _fascia_del_prezzo(voce.get("price") or {})
    return {"potenziati": int(pot.get("quantity") or 0), "voce_potenziati": str(pot.get("id") or ""),"id": str(sub.get("id") or ""), "team": str((sub.get("metadata") or {}).get("team") or ""),
            "persone": fascia[0] if fascia else 0, "periodo": fascia[1] if fascia else "",
            "chi": str((sub.get("metadata") or {}).get("chi") or ""),
            "stato": str(sub.get("status") or ""), "voce": str(voce.get("id") or ""),
            "fine": _iso(sub.get("current_period_end") or voce.get("current_period_end")),
            "disdetto": bool(sub.get("cancel_at_period_end") or sub.get("cancel_at")),
            "prova_fino": _iso(sub.get("trial_end")) if sub.get("status") == "trialing" else "",
            "programma": _pg()._id(sub.get("schedule")),  # il passaggio al mese a fine anno
            "prezzo": int((voce.get("price") or {}).get("unit_amount") or 0), "creato": int(sub.get("created") or 0)}


def persone_fino_valide(ab: dict) -> int:
    """Dopo essere scesi di fascia, fino al rinnovo resta quella gia' pagata: quante persone, o 0."""
    pf = (ab or {}).get("persone_fino") or {}
    try:
        if pf and datetime.fromisoformat(pf.get("fino") or "") > datetime.now(timezone.utc):
            return int(pf.get("persone") or 0)
    except ValueError:
        pass
    return 0


def _salva(tid: str, r: dict) -> tuple[dict, list[str]]:
    """Salva nel Team l'abbonamento letto da Stripe. «piano: plus» fa valere team.attivo e piani.piano_abbonamento.
    Ritorna anche gli abbonamenti doppi da chiudere (due pagine di Stripe pagate insieme: resta il piu' recente)."""
    salvato: dict = {}
    doppi: list[str] = []

    def metti(t: dict) -> None:
        ab = dict(t.get("abbonamento") or {})
        if ab.get("id") and ab["id"] != r["id"]:
            vivo_salvato, vivo_nuovo = ab.get("stato") in STATI_VIVI, r["stato"] in STATI_VIVI
            if vivo_salvato and vivo_nuovo:
                if r["creato"] < int(ab.get("creato") or 0):
                    doppi.append(r["id"])
                    salvato.update(ab)
                    return
                doppi.append(ab["id"])
                ab = {}
            elif vivo_salvato:
                salvato.update(ab)  # notizia di un abbonamento vecchio, gia' chiuso
                return
            else:
                ab = {}
        if not persone_fino_valide(ab) or r["persone"] >= int((ab.get("persone_fino") or {}).get("persone") or 0):
            ab.pop("persone_fino", None)
        if r["stato"] == "past_due":
            ab["insoluto_dal"] = ab.get("insoluto_dal") or datetime.now(timezone.utc).isoformat()
        else:
            ab.pop("insoluto_dal", None)
        ab.update({k: r[k] for k in ("id", "persone", "periodo", "stato", "voce", "fine", "disdetto", "prova_fino", "prezzo", "creato")},
                  programma=str(r.get("programma") or ""), chi=r.get("chi") or "", potenziati=int(r.get("potenziati") or 0), voce_potenziati=str(r.get("voce_potenziati") or ""),
                  piano="plus", controllato=time.time())
        if not r.get("programma"):
            ab.pop("poi_persone", None)
        t["abbonamento"] = ab
        segna_posti(t)
        if r["stato"] in STATI_VIVI:
            t["prova_fino"] = min(t.get("prova_fino") or "", datetime.now(timezone.utc).isoformat())  # la prova la gestisce Stripe
        salvato.update(ab)

    team.cambia(tid, metti)
    return salvato, doppi


async def _registra(sub: dict) -> dict | None:
    r = _riassunto(sub)
    if not r["id"] or not r["persone"] or not r["team"] or not team.leggi(r["team"]):
        print(f"[team_pagamenti] abbonamento {r['id']} senza Team riconoscibile: controllalo in Stripe")
        return None
    salvato, doppi = await asyncio.to_thread(_salva, r["team"], r)
    for vecchio in doppi:
        try:
            # prorate: i giorni non usati tornano come credito sul cliente del Team, scalato dal prossimo rinnovo
            await _pg()._stripe("DELETE", f"/subscriptions/{vecchio}", {"prorate": "true"})
            print(f"[team_pagamenti] il Team {r['team']} aveva due abbonamenti: chiuso {vecchio}")
        except _pg().PagamentoError:
            print(f"[team_pagamenti] il Team {r['team']} ha due abbonamenti e {vecchio} non si chiude: chiudilo in Stripe")
    chi = salvato.get("chi") or ""
    if chi and await asyncio.to_thread(paga_team, chi):
        try:
            await _pg().lascia_per_team(chi)
        except _pg().PagamentoError:  # si riprova al prossimo avviso di Stripe
            print(f"[team_pagamenti] «{chi}» paga il Team {r['team']} e il suo piano personale non si disdice: controllalo in Stripe")
    return salvato


def paga_team(username: str) -> bool:
    """Ha un abbonamento al Team che si rinnova, pagato da lui (e nel Team c'e' ancora)?"""
    ab = ((team.di(username) if username else None) or {}).get("abbonamento") or {}
    return bool(ab.get("chi") == username and ab.get("stato") in STATI_VIVI and not ab.get("disdetto"))


async def _senza_doppio(t: dict) -> None:
    """Prima di far ripartire un Team disdetto: chi lo paga puo' aver preso intanto un piano suo."""
    chi = (t.get("abbonamento") or {}).get("chi") or ""
    if chi and await _pg().piano_che_si_rinnova(chi):
        raise _pg().PagamentoError("Chi paga il Team ha già un piano suo, e due abbonamenti insieme non si possono avere: prima va disdetto in Impostazioni › Piano.")


async def _abbonamento_gia_vivo(t: dict) -> dict | None:
    """Prima di aprire una pagina di Stripe: se il Team ha gia' un abbonamento vivo (pagato da un'altra scheda e
    l'avviso non e' ancora arrivato), si usa quello invece di farne pagare un secondo."""
    pg = _pg()
    cliente = (t.get("stripe") or {}).get("cliente")
    if not cliente:
        return None
    try:
        elenco = await pg._stripe("GET", "/subscriptions", {"customer": cliente, "status": "all", "limit": "10"})
    except pg.ErroreStripe:
        return None
    for sub in elenco.get("data") or []:
        if sub.get("status") in STATI_VIVI and (sub.get("metadata") or {}).get("team") == t["id"]:
            return await _registra(sub)
    return None


def _controlla(username: str) -> dict:
    t = team.di(username)
    if not t:
        raise _pg().PagamentoError("Non sei in un Team.")
    if not team.decide_soldi(t, username):
        raise _pg().PagamentoError("Del pagamento si occupa il titolare (o chi è indicato per pagare).")
    if not _pg().attivi():
        raise _pg().PagamentoError("I pagamenti non sono ancora attivi.")
    return t


# --- scegliere, cambiare, disdire --------------------------------------------------------------------------------
async def scegli(username: str, persone: int, periodo: str, base: str = "", accetto: bool = False,
                 lascia_piano: bool = False) -> dict:
    """Abbonarsi (pagina di Stripe) o cambiare fascia/periodo. {"url": ...} oppure {"fatto": True, "testo": ...}."""
    pg = _pg()
    t = await asyncio.to_thread(_controlla, username)
    if persone not in TEAM_FASCE or periodo not in PERIODI:
        raise pg.PagamentoError("Fascia non valida.")
    if persone not in FASCE_IN_VENDITA:
        raise pg.PagamentoError("Questa fascia per ora non si può scegliere.")
    if len(t["membri"]) > persone:
        raise pg.PagamentoError(f"Nel Team siete in {len(t['membri'])}: scegli una fascia più grande.")
    ab = t.get("abbonamento") or {}
    if not (ab.get("id") and ab.get("stato") in STATI_VIVI):
        ab = await _abbonamento_gia_vivo(t) or ab
    if ab.get("id") and ab.get("stato") in STATI_VIVI:
        return await _cambia(t, ab, persone, periodo)
    pg._controlla_vendita()
    if not accetto:
        raise pg.PagamentoError("Per continuare accetta le condizioni del Team.")
    if not lascia_piano and await pg.piano_che_si_rinnova(username):
        raise pg.PagamentoError("Hai già un piano tuo, e due abbonamenti insieme non si possono avere: per pagare il Team conferma che il tuo piano non si rinnova più.")
    sito = pg._indirizzo(base)

    def segna(x: dict) -> None:
        x.setdefault("condizioni", []).append({"chi": username, "quando": datetime.now(timezone.utc).isoformat(),
                                               "versione": VERSIONE_CONDIZIONI_TEAM})
        del x["condizioni"][:-20]

    await asyncio.to_thread(team.cambia, t["id"], segna)
    dati = {
        "mode": "subscription", "customer": await _cliente(t, username), "locale": "auto",
        "line_items[0][price]": await _prezzo_stripe(persone, periodo), "line_items[0][quantity]": "1",
        "metadata[tipo]": "team", "metadata[team]": t["id"], "metadata[chi]": username,
        "subscription_data[metadata][tipo]": "team", "subscription_data[metadata][team]": t["id"],
        "subscription_data[metadata][chi]": username,
        "tax_id_collection[enabled]": "true", "billing_address_collection": "required",
        "customer_update[name]": "auto", "customer_update[address]": "auto",
        "success_url": f"{sito}/team?pagamento=ok&sessione={{CHECKOUT_SESSION_ID}}#impostazioni",
        "cancel_url": f"{sito}/team?pagamento=annullato#impostazioni",
    }
    try:
        fine_prova = datetime.fromisoformat(t.get("prova_fino") or "")
    except ValueError:
        fine_prova = None
    if fine_prova and fine_prova > datetime.now(timezone.utc) + pg.PROVA_MINIMA:
        dati["subscription_data[trial_end]"] = str(int(fine_prova.timestamp()))
    sessione = await pg._stripe("POST", "/checkout/sessions", dati)
    if not sessione.get("url"):
        raise pg.PagamentoError("Il pagamento non è partito: riprova tra poco.")
    return {"url": sessione["url"]}


async def _programma(ab: dict, persone: int) -> None:
    """Il Team torna a pagare ogni mese quando finisce l'anno pagato, coi posti potenziati che ha adesso."""
    pg = _pg()
    await pg.libera_programma(ab)
    voci = [(await _prezzo_stripe(persone, "mese"), 1)]
    if int(ab.get("potenziati") or 0):
        voci.append((await _prezzo_potenziato_stripe("mese"), int(ab["potenziati"])))
    await pg.programma_mese(ab["id"], voci)
    if ab.get("team"):
        await asyncio.to_thread(team.cambia, ab["team"], lambda x: x.setdefault("abbonamento", {}).__setitem__("poi_persone", persone))


async def _cambia(t: dict, ab: dict, persone: int, periodo: str) -> dict:
    pg = _pg()
    if ab.get("stato") == "past_due":
        raise pg.PagamentoError("L'ultimo rinnovo non è stato pagato: prima aggiorna la carta in «Carta e fatture».")
    data = pg._giorno(ab.get("fine") or "")
    if (ab.get("persone"), ab.get("periodo")) == (persone, periodo):
        if not ab.get("programma"):
            return {"fatto": True, "testo": "È già la fascia del Team."}
        await pg.libera_programma(ab)  # aveva chiesto di tornare al mese: ci ripensa
        await _registra(await pg._stripe("GET", f"/subscriptions/{ab['id']}"))
        return {"fatto": True, "testo": f"Fatto: il Team continua come adesso, anche dopo il {data}."}
    in_prova = ab.get("stato") == "trialing"
    if ab.get("periodo") == "anno" and periodo == "mese" and not in_prova:
        # Con un programma, non cambiando il prezzo adesso: Stripe addebiterebbe subito il mese e l'anno pagato andrebbe perso.
        await _programma({**ab, "team": t["id"]}, persone)
        await _registra(await pg._stripe("GET", f"/subscriptions/{ab['id']}"))
        return {"fatto": True, "testo": f"Fatto: dal {data} il Team è fino a {persone} persone, {pg._euro(prezzo(persone, 'mese'))} al mese. "
                "Fino ad allora resta quello che avete già pagato."}
    # Si paga subito solo quando si sale di prezzo: passare dall'anno al mese (o scendere di fascia) vale dal
    # rinnovo, e intanto resta quello che e' gia' pagato.
    sale = prezzo(persone, periodo) > int(ab.get("prezzo") or 0) and not (ab.get("periodo") == "anno" and periodo == "mese")
    dati = {"items[0][id]": ab["voce"], "items[0][price]": await _prezzo_stripe(persone, periodo)}
    if ab.get("voce_potenziati") and periodo != ab.get("periodo"):
        dati.update({"items[1][id]": ab["voce_potenziati"], "items[1][price]": await _prezzo_potenziato_stripe(periodo)})
    if sale:
        dati.update({"proration_behavior": "always_invoice", "payment_behavior": "pending_if_incomplete"})
    else:
        dati["proration_behavior"] = "none"
    if periodo != ab.get("periodo"):  # il periodo nuovo parte da oggi; in prova invece resta gratis fino al suo giorno
        fine = _pg().piani._data(ab.get("prova_fino") or ab.get("fine")) if in_prova else None
        if fine:
            dati.update({"proration_behavior": "none", "trial_end": str(int(fine.timestamp()))})
        elif not in_prova:
            dati["billing_cycle_anchor"] = "now"
    if in_prova:
        dati.pop("payment_behavior", None)  # non c'e' ancora niente da pagare
    if sale:
        pg._controlla_vendita()
    tornava = bool(ab.get("programma") and ab.get("periodo") == "anno")
    await pg.libera_programma(ab)
    try:
        sub = await pg._stripe("POST", f"/subscriptions/{ab['id']}", dati)
    except pg.ErroreStripe as exc:
        if tornava:  # il cambio non c'e' stato: il ritorno al mese resta com'era
            await _programma({**ab, "team": t["id"], "programma": ""}, int(ab.get("poi_persone") or ab["persone"]))
        raise pg.PagamentoError("Il cambio non è riuscito: riprova tra poco.") from exc
    if sub.get("pending_update"):
        return {"fatto": False, "testo": "La banca chiede una conferma: apri «Carta e fatture» per completare il pagamento."}
    scende = int(persone) < int(ab.get("persone") or 0) and ab.get("stato") != "trialing"
    if scende and ab.get("fine"):  # fino al rinnovo resta la fascia gia' pagata (persone e crediti)
        pf = {"persone": max(int(ab.get("persone") or 0), persone_fino_valide(ab)), "fino": ab["fine"]}
        await asyncio.to_thread(team.cambia, t["id"], lambda x: x.setdefault("abbonamento", {}).__setitem__("persone_fino", pf))
    await _registra(sub)
    quanto = pg._euro(prezzo(persone, periodo)) + (" all'anno" if periodo == "anno" else " al mese")
    if in_prova:
        return {"fatto": True, "testo": f"Fatto: quando finisce la prova, il {data}, il Team è fino a {persone} persone, {quanto}."}
    if not sale:
        return {"fatto": True, "testo": f"Fatto: dal rinnovo del {pg._giorno(ab.get('fine') or '')} il Team è fino a "
                f"{persone} persone, {quanto}. Fino ad allora resta quello che avete già pagato."}
    return {"fatto": True, "testo": f"Fatto: ora il Team è fino a {persone} persone, {quanto}."
            + ("" if in_prova else " Avete pagato l'anno, meno i giorni del mese non usati: l'anno parte da oggi." if periodo != ab.get("periodo")
               else " La differenza per i giorni che restano è stata addebitata adesso.")
            + (" Il ritorno al mese è annullato: se lo volete ancora, sceglietelo di nuovo." if tornava else "")}


async def potenzia(username: str, persona: str, si: bool) -> dict:
    """Dare (si=True) o togliere un posto potenziato a una persona del Team. Cambia la quantita' sull'abbonamento:
    in piu' si paga subito la parte dei giorni che restano; in meno, i giorni non usati vanno sul prossimo rinnovo."""
    pg = _pg()
    t = await asyncio.to_thread(_controlla, username)
    libera = not persona and not si  # «Togli i posti liberi»: quelli di chi e' uscito dal Team
    if not libera and persona not in t["membri"]:
        raise pg.PagamentoError("Questa persona non è nel Team.")
    ab = t.get("abbonamento") or {}
    if ab.get("stato") != "active":
        raise pg.PagamentoError("Il posto potenziato si può dare quando il Team è attivo e pagato (non durante la prova).")
    from . import piani
    if si:
        pg._controlla_vendita()
    if si and piani._piano_proprio(persona) != "gratis":
        raise pg.PagamentoError("Questa persona ha già un suo piano Jack: usa quello, non serve il posto potenziato.")
    scelti = [u for u in (t.get("potenziati") or []) if u in t["membri"]]
    if libera and len(scelti) >= int(ab.get("potenziati") or 0):
        return {"fatto": True, "testo": "Non ci sono posti potenziati liberi."}
    if not libera and si == (persona in scelti):
        return {"fatto": True, "testo": "È già così."}
    if not libera:
        scelti = scelti + [persona] if si else [u for u in scelti if u != persona]
    quanti = len(scelti)
    await pg.libera_programma(ab)  # il ritorno al mese si rimette sotto, coi posti nuovi
    try:
        if ab.get("voce_potenziati"):
            if quanti:
                dati = {"quantity": str(quanti)}
                dati.update({"proration_behavior": "always_invoice", "payment_behavior": "pending_if_incomplete"} if si
                            else {"proration_behavior": "create_prorations"})
                await pg._stripe("POST", f"/subscription_items/{ab['voce_potenziati']}", dati)
            else:
                await pg._stripe("DELETE", f"/subscription_items/{ab['voce_potenziati']}", {"proration_behavior": "create_prorations"})
        else:
            await pg._stripe("POST", "/subscription_items", {
                "subscription": ab["id"], "price": await _prezzo_potenziato_stripe(ab.get("periodo") or "mese"), "quantity": "1",
                "proration_behavior": "always_invoice", "payment_behavior": "pending_if_incomplete"})
    except pg.ErroreStripe as exc:
        if ab.get("programma") and ab.get("periodo") == "anno":
            await _programma({**ab, "team": t["id"], "programma": ""}, int(ab.get("poi_persone") or ab["persone"]))
        raise pg.PagamentoError("Il cambio non è riuscito: riprova tra poco.") from exc

    def metti(x: dict) -> None:
        segna_posti(x)  # prima del cambio: chi ne ha avuto uno fin qui questa settimana
        x["potenziati"] = scelti

    await asyncio.to_thread(team.cambia, t["id"], metti)
    sub = await pg._stripe("GET", f"/subscriptions/{ab['id']}")
    if ab.get("programma") and ab.get("periodo") == "anno" and not sub.get("pending_update"):
        await _programma({**_riassunto(sub), "team": t["id"]}, int(ab.get("poi_persone") or ab["persone"]))
        sub = await pg._stripe("GET", f"/subscriptions/{ab['id']}")
    await _registra(sub)
    quanto = pg._euro(prezzo_potenziato(ab.get("periodo") or "mese")) + (" all'anno" if ab.get("periodo") == "anno" else " al mese")
    if si and sub.get("pending_update"):  # non ancora pagato: finche' non lo e' il posto non vale (_coi_posti)
        return {"fatto": False, "testo": "La banca chiede una conferma: apri «Carta e fatture» per completare il pagamento. Il posto potenziato parte appena è pagato."}
    if si and _aspetta_lunedi(await asyncio.to_thread(team.leggi, t["id"]) or {}, persona):
        nome = await asyncio.to_thread(team.nome_di, persona)
        return {"fatto": True, "testo": f"Fatto: posto potenziato dato, {quanto} in più. Questa settimana l'ha già usato un'altra persona: per {nome} parte da lunedì."}
    if si:
        return {"fatto": True, "testo": f"Fatto: posto potenziato dato, {quanto} in più. La parte per i giorni che restano è stata addebitata adesso."}
    return {"fatto": True, "testo": "Fatto: posto potenziato tolto. I giorni non usati vengono scalati dal prossimo rinnovo."}


async def disdici(username: str, riattiva: bool = False) -> dict:
    pg = _pg()
    t = await asyncio.to_thread(_controlla, username)
    ab = t.get("abbonamento") or {}
    if not ab.get("id") or ab.get("stato") not in STATI_VIVI:
        raise pg.PagamentoError("Il Team non ha un abbonamento attivo.")
    if riattiva:
        await _senza_doppio(t)
    await pg.libera_programma(ab)
    sub = await pg._stripe("POST", f"/subscriptions/{ab['id']}", {"cancel_at_period_end": "false" if riattiva else "true"})
    salvato = await _registra(sub) or {}
    if riattiva:
        return {"fatto": True, "testo": "Bene: il Team continua, si rinnova come prima."}
    return {"fatto": True, "testo": f"Disdetto. Il Team funziona fino al {pg._giorno(salvato.get('fine') or '')}; "
            "dopo avete 30 giorni per scaricare tutto (Impostazioni › Esporta), poi resta solo da leggere."}


async def account_eliminato(username: str) -> None:
    """Chi elimina l'account esce dal Team (se decideva lui, al suo posto la persona con il ruolo piu' alto). Se era
    l'ultima persona il Team si
    chiude: si ferma subito l'abbonamento chiudendo il cliente del Team su Stripe, poi si cancellano i suoi dati.
    PagamentoError se Stripe non risponde: meglio non eliminare l'account che lasciare un Team che addebita."""
    t = await asyncio.to_thread(team.di, username)
    if not t:
        return
    if any(m != username for m in t.get("membri", {})):
        def esci(x: dict) -> None:
            team._posto_di(x, username)
            x.get("membri", {}).pop(username, None)
            team._annota(x, username, "ha eliminato il suo account ed è uscito dal Team")
            team.nomina_capo_se_manca(x)  # il Team non resta senza titolare (o senza soci)
        await asyncio.to_thread(team.cambia, t["id"], esci)
        return
    pg = _pg()
    cliente = (t.get("stripe") or {}).get("cliente")
    if cliente:
        if not pg.attivi():
            if (t.get("abbonamento") or {}).get("stato") in STATI_VIVI:
                raise pg.PagamentoError("Non riesco a fermare l'abbonamento del Team in questo momento: scrivi "
                                        "all'assistenza. L'account non è stato eliminato.")
        else:
            try:
                await pg._stripe("DELETE", f"/customers/{cliente}")
            except pg.ErroreStripe as exc:
                if exc.stato != 404:  # 404: gia' chiuso
                    raise pg.PagamentoError("Non riesco a fermare l'abbonamento del Team in questo momento: riprova "
                                            "tra poco. L'account non è stato eliminato.") from exc
    await asyncio.to_thread(team.elimina_dati, t["id"])


async def portale(username: str, base: str = "") -> str:
    pg = _pg()
    t = await asyncio.to_thread(_controlla, username)
    cliente = (t.get("stripe") or {}).get("cliente")
    if not cliente:
        raise pg.PagamentoError("Il Team non ha ancora pagato niente.")
    s = await pg._stripe("POST", "/billing_portal/sessions", {
        "customer": cliente, "return_url": f"{pg._indirizzo(base)}/team?pagamento=portale#impostazioni", "locale": "auto"})
    return s["url"]


async def conferma(username: str, id_sessione: str) -> dict:
    """Al ritorno dalla pagina di Stripe: si chiede a Stripe com'e' andata."""
    pg = _pg()
    t = team.di(username)
    if not t or not id_sessione.startswith("cs_") or len(id_sessione) > 300 or not id_sessione.replace("_", "").isalnum():
        raise pg.PagamentoError("Pagamento non trovato.")
    s = await pg._stripe("GET", f"/checkout/sessions/{id_sessione}")
    if (s.get("metadata") or {}).get("team") != t["id"]:
        raise pg.PagamentoError("Pagamento non trovato.")
    return await _dal_checkout(s)


async def _dal_checkout(s: dict) -> dict:
    pg = _pg()
    meta = s.get("metadata") or {}
    if meta.get("tipo") == "team_crediti":
        if s.get("payment_status") != "paid":
            return {"tipo": "crediti", "pagato": False}
        quanti = _crediti_validi(s)
        if not quanti:
            print(f"[team_pagamenti] sessione {s.get('id')} pagata ma non torna: controllala in Stripe")
            return {"tipo": "crediti", "pagato": False}
        totale = await asyncio.to_thread(aggiungi_extra, meta["team"], quanti, str(s["id"]), pg._id(s.get("payment_intent")))
        return {"tipo": "crediti", "pagato": True, "crediti": quanti, "extra": totale}
    id_sub = pg._id(s.get("subscription"))
    if s.get("status") != "complete" or not id_sub:
        return {"tipo": "abbonamento", "attivo": False}
    salvato = await _registra(await pg._stripe("GET", f"/subscriptions/{id_sub}")) or {}
    return {"tipo": "abbonamento", "attivo": salvato.get("stato") in STATI_VIVI, "persone": salvato.get("persone")}


def _crediti_validi(s: dict) -> int:
    try:
        quanti = int((s.get("metadata") or {}).get("crediti") or 0)
    except ValueError:
        return 0
    cent = s.get("amount_total")
    if str(s.get("currency") or "").lower() != "eur" or not isinstance(cent, int) or cent % 100:
        return 0
    return quanti if cent // 100 in PACCHETTI_TEAM and quanti == crediti.crediti_per_euro(cent // 100) else 0


async def compra_crediti(username: str, euro: int, base: str = "", ok: bool = False) -> str:
    """Crediti in piu' per il monte del Team: solo con l'OK esplicito di chi paga."""
    pg = _pg()
    t = await asyncio.to_thread(_controlla, username)
    pg._controlla_vendita()
    if euro not in PACCHETTI_TEAM:
        raise pg.PagamentoError("Pacchetto non valido.")
    if not ok:
        raise pg.PagamentoError("Conferma l'acquisto per continuare.")
    if team.in_prova(t) or not team.attivo(t) or (t.get("abbonamento") or {}).get("stato") not in ("active", "past_due"):
        raise pg.PagamentoError("L'uso extra si aggiunge quando il Team ha un abbonamento attivo.")
    quanti = crediti.crediti_per_euro(euro)
    sito = pg._indirizzo(base)
    s = await pg._stripe("POST", "/checkout/sessions", {
        "mode": "payment", "customer": await _cliente(t, username), "locale": "auto",
        "line_items[0][quantity]": "1", "line_items[0][price_data][currency]": "eur",
        "line_items[0][price_data][unit_amount]": str(euro * 100),
        "line_items[0][price_data][product_data][name]": "Jack Team · uso extra",
        "line_items[0][price_data][product_data][description]": "Per tutto il Team. Non scade.",
        "metadata[tipo]": "team_crediti", "metadata[team]": t["id"], "metadata[crediti]": str(quanti), "metadata[chi]": username,
        "payment_intent_data[metadata][tipo]": "team_crediti", "payment_intent_data[metadata][team]": t["id"],
        "payment_intent_data[metadata][crediti]": str(quanti),
        "invoice_creation[enabled]": "true",
        "success_url": f"{sito}/team?pagamento=ok&sessione={{CHECKOUT_SESSION_ID}}#impostazioni",
        "cancel_url": f"{sito}/team?pagamento=annullato#impostazioni",
    })
    return s["url"]


async def gestisci(tipo: str, ogg: dict) -> bool:
    """Un avviso di Stripe: True se era del Team (e allora pagamenti.py non lo tocca)."""
    pg = _pg()
    meta = ogg.get("metadata") or {}
    if tipo in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
        if meta.get("tipo") not in ("team", "team_crediti"):
            return False
        await _dal_checkout(ogg)
        return True
    if tipo.startswith("customer.subscription."):
        if meta.get("tipo") != "team":
            return False
        await _registra(await pg._stripe("GET", f"/subscriptions/{pg._id(ogg)}"))
        return True
    if tipo in ("invoice.paid", "invoice.payment_failed"):
        dettagli = (ogg.get("parent") or {}).get("subscription_details") or {}
        id_sub = pg._id(ogg.get("subscription")) or pg._id(dettagli.get("subscription"))
        tipo_sub = (dettagli.get("metadata") or {}).get("tipo")
        if not id_sub or (dettagli.get("metadata") and tipo_sub != "team"):
            return False  # fattura senza abbonamento, o di un abbonamento personale (lo dicono i metadati)
        sub = await pg._stripe("GET", f"/subscriptions/{id_sub}")
        if (sub.get("metadata") or {}).get("tipo") != "team":
            return False
        await _registra(sub)
        if tipo == "invoice.payment_failed" and ogg.get("billing_reason") == "subscription_cycle":
            tid, fattura = _riassunto(sub)["team"], str(ogg.get("id") or "")
            nuova = []

            def segna(x: dict) -> None:  # Stripe riprova piu' volte la stessa fattura: l'avviso parte una volta
                ab = x.setdefault("abbonamento", {})
                if ab.get("fattura_avvisata") != fattura:
                    ab["fattura_avvisata"] = fattura
                    nuova.append(True)
            await asyncio.to_thread(team.cambia, tid, segna)
            if nuova:
                await asyncio.to_thread(
                    _avvisa_chi_paga, tid,
                    lambda l: tr(l, "Il rinnovo del Team non è stato pagato: ci riproviamo nei prossimi giorni. Aggiorna la carta in Team › Impostazioni › Carta e fatture, se no il Team si ferma."))
        return True
    if tipo in ("charge.refunded", "charge.dispute.created"):
        return await _rimborso_o_contestazione(tipo, ogg)
    if tipo in ("payment_intent.succeeded", "payment_intent.payment_failed"):
        return str(meta.get("tipo") or "").startswith("team")
    return False


async def _rimborso_o_contestazione(tipo: str, ogg: dict) -> bool:
    """Rimborso o contestazione di un pagamento del Team: True se era del Team. Crediti extra: si tolgono in
    proporzione. Abbonamento rimborsato del tutto o contestato: si chiude (come per il piano personale)."""
    pg = _pg()
    carica = ogg if tipo == "charge.refunded" else await pg._stripe("GET", f"/charges/{pg._id(ogg.get('charge'))}")
    meta = carica.get("metadata") or {}
    tid = str(meta.get("team") or "")
    pi = pg._id(carica.get("payment_intent"))
    if not tid and pg._id(carica.get("customer")):
        cliente = await pg._stripe("GET", f"/customers/{pg._id(carica.get('customer'))}")
        tid = str((cliente.get("metadata") or {}).get("team") or "")
    if not tid:
        return False  # non e' del Team: lo gestisce pagamenti.py
    totale = int(carica.get("amount") or 0)
    quota = 1.0 if tipo != "charge.refunded" else ((int(carica.get("amount_refunded") or 0) / totale) if totale else 1.0)
    if pi:
        await asyncio.to_thread(_togli_rimborsati, tid, pi, quota)
    # Con la versione dell'API usata da Jack l'addebito non dice piu' la sua fattura: la si cerca tra i pagamenti
    # delle fatture, come per i piani personali. Prima un Team rimborsato o contestato restava acceso e si rinnovava.
    fattura = await pg._fattura_del_pagamento(carica)
    if fattura and quota >= 0.999:
        f = await pg._stripe("GET", f"/invoices/{fattura}")
        dettagli = (f.get("parent") or {}).get("subscription_details") or {}
        id_sub = pg._id(f.get("subscription")) or pg._id(dettagli.get("subscription"))
        if id_sub:
            sub = await pg._stripe("GET", f"/subscriptions/{id_sub}")
            if (sub.get("metadata") or {}).get("team") == tid:
                if sub.get("status") not in ("canceled", "incomplete_expired"):
                    sub = await pg._stripe("DELETE", f"/subscriptions/{id_sub}")
                await _registra(sub)
                print(f"[team_pagamenti] abbonamento {id_sub} del Team {tid} chiuso: addebito rimborsato o contestato")
    return True


def _togli_rimborsati(tid: str, pi: str, quota: float) -> int:
    with team.serratura("monte" + tid):
        m = _leggi_monte(tid)
        voce = (m.get("acquisti") or {}).get(pi)
        if not voce:
            return 0
        dovuti = min(int(voce["crediti"]), math.ceil(int(voce["crediti"]) * max(0.0, min(1.0, quota))))
        nuovi = dovuti - int(voce.get("tolti") or 0)
        if nuovi <= 0:
            return 0
        voce["tolti"] = dovuti
        m["extra"] = max(0, m["extra"] - nuovi)
        _scrivi_monte(tid, m)
        return nuovi


# --- monte crediti ---------------------------------------------------------------------------------------------
_cache: dict[str, dict] = {}


def _settimana() -> str:
    return crediti._settimana()


def _leggi_monte(tid: str) -> dict:
    if tid not in _cache:
        dati: dict = {}
        trovato = media._ottieni_backend().ottieni("tcre" + tid)
        if trovato:
            try:
                dati = json.loads(trovato[1].decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                dati = {}
        _cache[tid] = dati if isinstance(dati, dict) else {}
    m = _cache[tid]
    if m.get("settimana") != _settimana():
        m.update(settimana=_settimana(), usati=0, per_persona={}, avviso=0)
    m.setdefault("extra", 0)
    m.setdefault("pagamenti", [])
    return m


def _scrivi_monte(tid: str, m: dict) -> None:
    corpo = json.dumps(m, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    try:
        media._ottieni_backend().salva(team.proprietario(tid), "application/json", corpo, media_id="tcre" + tid)
    except Exception:
        _cache.pop(tid, None)
        raise
    _cache[tid] = m


def monte_settimana(t: dict) -> int:
    ab = t.get("abbonamento") or {}
    if team.in_prova(t) or ab.get("stato") == "trialing":
        return MONTE_PROVA  # in prova (anche quella gestita da Stripe) il monte piccolo: niente paga, niente fascia piena
    return MONTE.get(max(int(ab.get("persone") or 0), persone_fino_valide(ab)), MONTE_PROVA)


def in_prova(tid: str) -> bool:
    """Il Team e' ancora in prova (anche quella gestita da Stripe)? Chi ha Jack solo da lui non ha ancora pagato niente."""
    t = team.leggi(tid)
    return bool(t) and (team.in_prova(t) or (t.get("abbonamento") or {}).get("stato") == "trialing")


def chi_paga(tid: str) -> str:
    """Chi paga l'abbonamento del Team («» se nessuno lo ha ancora pagato)."""
    ab = (team.leggi(tid) or {}).get("abbonamento") or {}
    return str(ab.get("chi") or "") if ab.get("stato") in ("active", "past_due") else ""


def col_team_pagato(username: str) -> bool:
    """Ha Jack solo dal suo Team, e il Team e' pagato (non in prova)? Allora puo' comprarsi altro uso col suo credito."""
    from . import piani
    if not username or piani._piano_proprio(username) != "gratis":
        return False
    t = team.di(username)
    return bool(t and team.attivo(t) and (t.get("abbonamento") or {}).get("stato") in ("active", "past_due"))


def dal_monte(username: str) -> str:
    """Il Team dal cui monte si scala per questa persona ("" se ha un suo piano, o nessun Team attivo)."""
    from . import piani
    if not username or piani._piano_proprio(username) != "gratis":
        return ""
    t = team.di(username)
    if not t or not team.attivo(t) or _ha_potenziato(t, username):
        return ""
    return t["id"]


def _coi_posti(t: dict) -> list[str]:
    """Chi ha un posto potenziato: i primi «potenziati» (quanti ne paga l'abbonamento) di quelli scelti, ancora nel Team."""
    ab = t.get("abbonamento") or {}
    if ab.get("stato") not in ("active", "past_due"):
        return []
    scelti = [u for u in (t.get("potenziati") or []) if u in (t.get("membri") or {})]
    return scelti[:max(0, int(ab.get("potenziati") or 0))]


def segna_posti(t: dict) -> None:
    """I posti potenziati di questa settimana, sui dati gia' aperti: chi ne ha avuto uno, e quanti se ne sono pagati insieme al
    massimo. Quando i posti pagati li hanno gia' avuti altri, chi ne riceve uno aspetta lunedi': se no lo stesso posto, spostato
    ogni giorno da una persona all'altra, dava a tutto il Team l'uso di una settimana intera a testa."""
    posti, adesso = t.get("posti") or {}, _coi_posti(t)
    if not posti and not adesso:
        return
    if posti.get("settimana") != _settimana():
        posti = {"settimana": _settimana(), "usati_da": [], "massimo": 0}
    massimo, usati_da = max(posti["massimo"], len(adesso)), list(posti["usati_da"])
    for u in adesso:
        if u not in usati_da and len(usati_da) < massimo:
            usati_da.append(u)
    t["posti"] = {"settimana": posti["settimana"], "usati_da": usati_da, "massimo": massimo}


def _aspetta_lunedi(t: dict, username: str) -> bool:
    posti = t.get("posti") or {}
    return username in _coi_posti(t) and posti.get("settimana") == _settimana() and username not in posti["usati_da"]


def _ha_potenziato(t: dict, username: str) -> bool:
    """Ha un posto potenziato che vale gia' (non da lunedi')?"""
    return username in _coi_posti(t) and not _aspetta_lunedi(t, username)


def potenziato(username: str) -> bool:
    """Ha un posto potenziato del Team? (crediti._piano)"""
    if not username:
        return False
    t = team.di(username)
    return bool(t and team.attivo(t) and _ha_potenziato(t, username))


def limite_persona(t: dict) -> int:
    """Crediti a settimana al massimo per persona dalla scorta: quello scelto, o un quarto della scorta. 0 = nessuno."""
    scelto = (t.get("impostazioni") or {}).get("limite_persona")
    if scelto is None:
        return int(monte_settimana(t) * LIMITE_PREDEFINITO)
    return max(0, int(scelto or 0))


def rimasti(tid: str, username: str) -> int:
    """Quanti crediti puo' ancora prendere questa persona dal monte (il resto del monte piu' gli extra del Team,
    e non oltre il suo limite a persona). 0 = modelli gratuiti fino a lunedi'."""
    t = team.leggi(tid)
    if not t:
        return 0
    with team.serratura("monte" + tid):
        m = _leggi_monte(tid)
        usati, extra, mio = m["usati"], m["extra"], int(m["per_persona"].get(username) or 0)
    resto = max(0, monte_settimana(t) - usati) + max(0, extra)
    limite = limite_persona(t)
    return max(0, min(resto, limite - mio) if limite else resto)


def per_pensare(tid: str, username: str) -> int:
    """Di quelli rimasti, quanti possono andare ai modelli che pensano: DA_PARTE della scorta, e della parte di questa persona, resta al
    modello veloce. 0 = da qui in poi risponde solo lui. L'uso comprato in piu' si puo' usare tutto."""
    t = team.leggi(tid)
    if not t:
        return 0
    with team.serratura("monte" + tid):
        m = _leggi_monte(tid)
        usati, extra, mio = m["usati"], m["extra"], int(m["per_persona"].get(username) or 0)
    tetto, limite = monte_settimana(t), limite_persona(t)
    resto = max(0, tetto - usati) + max(0, extra) - math.ceil(tetto * DA_PARTE)
    return max(0, min(resto, limite - mio - math.ceil(limite * DA_PARTE)) if limite else resto)


def puo_ragionare(tid: str, username: str) -> bool:
    """C'e' ancora monte (e la persona non ha passato il suo limite)? Se no, i modelli gratuiti."""
    return rimasti(tid, username) > 0


def addebita(tid: str, username: str, quanti: int) -> None:
    """Dopo una risposta col ragionamento profondo: dal monte della settimana, poi dagli extra del Team."""
    t = team.leggi(tid)
    if not t or quanti <= 0:
        return
    avviso = ""
    with team.serratura("monte" + tid):
        m = _leggi_monte(tid)
        tetto = monte_settimana(t)
        dal_monte = max(0, min(quanti, tetto - m["usati"]))
        m["usati"] += dal_monte
        m["extra"] = max(0, m["extra"] - (quanti - dal_monte))
        m["per_persona"][username] = int(m["per_persona"].get(username) or 0) + quanti
        uso = m["usati"] / tetto if tetto else 1
        if uso >= 1 - DA_PARTE and m["extra"] <= 0 and m["avviso"] < 100:  # da qui solo il modello veloce
            m["avviso"] = 100
            avviso = lambda l: tr(l, "Il Team ha raggiunto il limite settimanale del ragionamento profondo: fino a lunedì Jack risponde con i modelli veloci. Se serve subito, in Team › Impostazioni potete aggiungere uso extra.")  # noqa: E731
        elif uso >= 0.8 and m["avviso"] < 80:
            m["avviso"] = 80
            avviso = lambda l: tr(l, "Il Team ha usato l'80% del limite settimanale del ragionamento profondo. Riparte lunedì.")  # noqa: E731
        _scrivi_monte(tid, m)
    if avviso:
        _avvisa_chi_paga(tid, avviso)


def aggiungi_extra(tid: str, quanti: int, id_pagamento: str, pi: str = "") -> int:
    with team.serratura("monte" + tid):
        m = _leggi_monte(tid)
        if id_pagamento not in m["pagamenti"]:
            m["extra"] += int(quanti)
            m["pagamenti"] = (m["pagamenti"] + [id_pagamento])[-200:]
            if pi:  # per un eventuale rimborso: quanti crediti erano
                m.setdefault("acquisti", {})[pi] = {"crediti": int(quanti), "tolti": 0}
                if len(m["acquisti"]) > 200:
                    m["acquisti"] = dict(list(m["acquisti"].items())[-200:])
            m["avviso"] = min(m["avviso"], 80)
            _scrivi_monte(tid, m)
        return m["extra"]


def stato(username: str) -> dict:
    """Per Team › Impostazioni › Pagamento."""
    t = team.di(username)
    if not t:
        return {}
    with team.serratura("monte" + t["id"]):
        m = json.loads(json.dumps(_leggi_monte(t["id"])))  # una copia: un altro thread puo' cambiarlo intanto
    tetto = monte_settimana(t)
    out = {"monte": {"settimana": tetto, "usati": m["usati"], "extra": m["extra"], "mio": int(m["per_persona"].get(username) or 0),
                     "limite_persona": limite_persona(t),
                     "limite_scelto": (t.get("impostazioni") or {}).get("limite_persona") is not None},
           "fasce": [{"persone": p, "mese": c, "anno": c * MESI_ANNO, "monte": MONTE[p], "in_vendita": p in FASCE_IN_VENDITA}
                     for p, c in sorted(TEAM_FASCE.items())],
           "pacchetti": [{"euro": e, "crediti": crediti.crediti_per_euro(e)} for e in PACCHETTI_TEAM],
           "persone": len(t["membri"]), "in_prova": team.in_prova(t), "prova_fino": t.get("prova_fino"),
           "pagamenti_attivi": _pg().attivi(), "consigliata": fascia_per(len(t["membri"])),
           "potenziato": {"mese": prezzo_potenziato("mese"), "anno": prezzo_potenziato("anno"), "mio": _ha_potenziato(t, username)}}
    if team.decide_soldi(t, username):
        out["abbonamento"] = t.get("abbonamento")
        # Senza nomi: una classifica di chi usa Jack sarebbe un controllo a distanza dei dipendenti (art. 4 dello Statuto
        # dei lavoratori, e §8 delle condizioni del Team). Per i casi di troppo uso c'e' il limite a persona.
        usi = [n for n in m["per_persona"].values() if n > 0]
        out["uso_diviso"] = {"persone": len(usi), "piu_alto": max(usi, default=0)}
        ab = t.get("abbonamento") or {}
        scelti = [u for u in (t.get("potenziati") or []) if u in t["membri"]]
        out["potenziato"].update(pagati=int(ab.get("potenziati") or 0), scelti=scelti,
                                 membri=[{"username": u, "nome": team.nome_di(u)}
                                         for u in t["membri"]])
        # Ha un piano suo che si rinnova: pagando il Team non si rinnovera' piu', e glielo si chiede prima.
        suo = _pg().stato(username).get("abbonamento")
        if suo and not suo["disdetto"]:
            from . import piani
            out["piano_suo"] = {"nome": piani.NOMI[suo["piano_ora"]], "fino": suo["rinnovo"]}
    return out


def _avvisa_chi_paga(tid: str, testo) -> None:
    from . import push
    t = team.leggi(tid)
    for u in (t or {}).get("membri", {}):
        if team.decide_soldi(t, u):
            try:
                push.manda(u, "Jack Team", testo(lingua_di(u)), url="/team#impostazioni")
            except Exception as exc:  # noqa: BLE001
                print(f"[team_pagamenti] notifica: {exc}")

