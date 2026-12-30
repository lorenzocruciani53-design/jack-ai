"""Le notifiche di Jack sul Mac, col centro notifiche di Apple.

Le mostra «Jack in sottofondo», cosi' arrivano anche a finestra chiusa; il permesso lo chiede la finestra, quando l'utente tocca
«Attiva» (vale per tutti e due: per il Mac sono la stessa app). Toccando una notifica il Mac apre Jack, e `ascolta` dice alla finestra
a quale pagina andare.
Solo questo sistema, mai insieme a quello vecchio (NSUserNotification): provati insieme, il 30/12/2026, il Mac negava il permesso."""
from __future__ import annotations

import threading
import uuid

ATTESA_PERMESSO = 100  # secondi: la domanda del Mac resta li' finche' qualcuno risponde
_VIVI: dict = {}       # chi ascolta i tocchi: il centro notifiche non lo tiene in vita


def _centro():
    import UserNotifications as un
    return un, un.UNUserNotificationCenter.currentNotificationCenter()


def _aspetta(fai, secondi: float):
    """Il Mac risponde piu' tardi, da un altro filo: qui si aspetta. None = non ha risposto."""
    arrivata, detto = threading.Event(), []

    def risposta(*cose) -> None:
        detto.append(cose)
        arrivata.set()

    fai(risposta)
    return detto[0] if arrivata.wait(secondi) else None


def stato() -> str:
    """«si», «chiedi», «bloccate» o «no» (qui non si puo'), con le parole della pagina (static/avvisi.js)."""
    try:
        _un, centro = _centro()
        r = _aspetta(centro.getNotificationSettingsWithCompletionHandler_, 5)
        if not r:
            return "no"
        permesso = int(r[0].authorizationStatus())   # 0 mai chiesto, 1 negato, 2 dato, 3 dato in silenzio
    except Exception:  # noqa: BLE001 - provando dal codice, fuori da Jack.app, il Mac non le lascia mandare
        return "no"
    return {0: "chiedi", 1: "bloccate"}.get(permesso, "si")


def chiedi() -> str:
    """La domanda del Mac («Jack vuole mandarti notifiche»). Torna lo stato di dopo."""
    if stato() == "chiedi":
        try:
            un, centro = _centro()
            cosa = un.UNAuthorizationOptionAlert | un.UNAuthorizationOptionSound
            _aspetta(lambda f: centro.requestAuthorizationWithOptions_completionHandler_(cosa, f), ATTESA_PERMESSO)
        except Exception:  # noqa: BLE001
            return "no"
    return stato()


def mostra(titolo: str, corpo: str, url: str = "/chat", segno: str = "") -> bool:
    """segno: una notifica con lo stesso segno prende il posto di quella di prima."""
    try:
        if stato() != "si":
            return False
        un, centro = _centro()
        dentro = un.UNMutableNotificationContent.alloc().init()
        dentro.setTitle_(str(titolo or "Jack")[:120])
        dentro.setBody_(str(corpo or "")[:500])
        dentro.setSound_(un.UNNotificationSound.defaultSound())
        dentro.setUserInfo_({"url": str(url or "/chat")[:500]})
        richiesta = un.UNNotificationRequest.requestWithIdentifier_content_trigger_(str(segno or uuid.uuid4())[:100], dentro, None)
        r = _aspetta(lambda f: centro.addNotificationRequest_withCompletionHandler_(richiesta, f), 5)
        return bool(r) and r[0] is None
    except Exception:  # noqa: BLE001
        return False


def ascolta(toccata) -> bool:
    """toccata(url) quando si tocca una notifica. Da chiamare prima di aprire la finestra: se e' stato il tocco ad aprire Jack, il Mac
    lo dice subito. Con Jack davanti la notifica si vede lo stesso."""
    try:
        from Foundation import NSObject
        un, centro = _centro()

        class JackAscoltaNotifiche(NSObject):
            def userNotificationCenter_willPresentNotification_withCompletionHandler_(self, _centro, _notifica, fatto):
                fatto(un.UNNotificationPresentationOptionBanner | un.UNNotificationPresentationOptionList | un.UNNotificationPresentationOptionSound)

            def userNotificationCenter_didReceiveNotificationResponse_withCompletionHandler_(self, _centro, risposta, fatto):
                try:
                    if risposta.actionIdentifier() == un.UNNotificationDefaultActionIdentifier:
                        toccata(str((risposta.notification().request().content().userInfo() or {}).get("url") or "/chat"))
                finally:
                    fatto()

        _VIVI["ascolta"] = JackAscoltaNotifiche.alloc().init()
        centro.setDelegate_(_VIVI["ascolta"])
        return True
    except Exception:  # noqa: BLE001 - senza, il tocco apre Jack e basta
        return False
