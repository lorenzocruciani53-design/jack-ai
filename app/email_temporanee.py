"""Caselle email «usa e getta»: spariscono dopo pochi minuti, quindi non servono a recuperare l'account e
servirebbero solo a prendere la prova gratuita piu' volte. Non si accettano per creare un account o cambiare email.

L'elenco tiene i servizi piu' usati; se ne compare uno nuovo basta aggiungerlo qui (o nella variabile
EMAIL_TEMPORANEE_EXTRA su Render, separati da virgola, senza aggiornare Jack).
"""
from __future__ import annotations

import os

DOMINI = frozenset("""
10minutemail.com 10minutemail.net 10minemail.com 20minutemail.com 1secmail.com 1secmail.net 1secmail.org
33mail.com anonbox.net anonymbox.com binkmail.com bobmail.info burnermail.io chacuo.net cool.fr.nf
courriel.fr.nf crazymailing.com deadaddress.com discard.email discardmail.com discardmail.de dispostable.com
dropmail.me e4ward.com emailfake.com emailondeck.com emailtemporanea.com emailtemporanea.net emailtemporario.com.br
emltmp.com fakeinbox.com fakemail.net fakemailgenerator.com filzmail.com getairmail.com getnada.com
guerrillamail.biz guerrillamail.com guerrillamail.de guerrillamail.info guerrillamail.net guerrillamail.org
guerrillamailblock.com grr.la harakirimail.com inboxbear.com inboxkitten.com incognitomail.org jetable.fr.nf
jetable.org kasmail.com mail.tm mail-temp.com mail7.io mailcatch.com maildrop.cc mailinator.com mailinator.net
mailinator2.com mailnesia.com mailnull.com mailpoof.com mailsac.com mailtemp.it mailtothis.com meltmail.com
mintemail.com minuteinbox.com moakt.com mohmal.com monumentmail.com mt2015.com mytemp.email mytrashmail.com
nada.email nospam.ze.tc nowmymail.com owlymail.com pokemail.net rcpt.at sharklasers.com spam4.me spambog.com
spambox.us spamgourmet.com spamhole.com spaml.de spamspot.com speed.1s.fr tafmail.com tempail.com tempemail.net
tempinbox.com tempm.com temp-mail.io temp-mail.org tempmail.com tempmail.de tempmail.net tempmail.plus
tempmailo.com tempmailaddress.com tempr.email tempsky.com throwam.com throwawaymail.com tmail.ws tmailor.com
tmpmail.net tmpmail.org trash-mail.com trashmail.com trashmail.de trashmail.io trashmail.me trashmail.net
trbvm.com wegwerfmail.de wegwerfmail.net yopmail.com yopmail.fr yopmail.net zetmail.com
""".split())


def e_temporanea(email: str) -> bool:
    """L'email e' di un servizio usa e getta (anche un suo sottodominio, es. x.mailinator.com)?"""
    dominio = str(email or "").strip().lower().rpartition("@")[2]
    if not dominio:
        return False
    extra = {d.strip().lower() for d in os.environ.get("EMAIL_TEMPORANEE_EXTRA", "").split(",") if d.strip()}
    pezzi = dominio.split(".")
    return any(".".join(pezzi[i:]) in DOMINI or ".".join(pezzi[i:]) in extra for i in range(len(pezzi) - 1))


MESSAGGIO = ("Usa un'email che tieni: quelle temporanee spariscono dopo pochi minuti e non potresti più "
             "recuperare l'account.")
