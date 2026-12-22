"""Cosa c'e' ADESSO su WhatsApp, detto in chiaro a Jack.

Dal PC arriva l'elenco di quello che si vede nella finestra (app/elementi.py): una riga per chat, con l'ultimo messaggio.
I dati sono giusti, ma il modello li leggeva male: con «Nonna 01:32 Foto» rispondeva «non ha ancora risposto» (ripeteva
quello che aveva visto prima), con «Da leggere 2» diceva «2 messaggi» (sono 2 chat, e magari non si vedono senza
scorrere). Test notturni, 19-22/12/2026: 7 giusti su 15 nei non letti, 15 su 31 nelle risposte.

Qui l'elenco si legge con delle regole, senza AI, e in fondo si aggiunge quello che ne segue: chi ha scritto per ultimo
nella chat aperta e in quelle nominate dall'utente, quanti messaggi non letti e da chi, e quando l'elenco non basta. Sta
sul server, quindi vale anche per i PC con Jack non ancora aggiornato."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

_ORA = (r"\d{1,2}[:.]\d{2}(?:\s?[AaPp][Mm])?|[Ii]eri|[Oo]ggi|[Ll]uned[iì]|[Mm]arted[iì]|[Mm]ercoled[iì]|[Gg]ioved[iì]|"
        r"[Vv]enerd[iì]|[Ss]abato|[Dd]omenica|\d{1,2}/\d{1,2}(?:/\d{2,4})?")
_FINESTRA = re.compile(r"[Ff]inestra «([^»]*)»")
_RIGA = re.compile(r"(?m)^\s*\d+\.\s+riga: (.*)$")
_CHAT = re.compile(rf"^(?:(\d+) messaggio? non lett[oi]\s+)?(gruppo\s+)?(.+?)\s+({_ORA})(?:\s+(.*))?$")
_DA_LEGGERE = re.compile(r"(?m)^\s*\d+\.\s+[\w ]+: Da leggere(?:\s+(\d+))?\s*$")
_APERTA = re.compile(r"(?mi)^\s*\d+\.\s+(?:campo|area) di testo: (?:digita|scrivi) un messaggio per (.+?)(?: \(contiene «.*)?(?: \[.*)?$")
_CODA = re.compile(r"(?:\s+Chat (?:fissata|silenziata|archiviata))+\s*$")
_MIO = re.compile(r"^Tu\s?:\s*")
_AUTORE = re.compile(r"^([^:]{1,40}?) :\s+")  # nei gruppi: «Nico :  ciao» (con lo spazio prima dei due punti)
# «Calcetto giovedì 21:10 Luca : ci siete?»: il giorno e' nel nome del gruppo, l'ora vera e' quella dopo.
_NOME_CON_ORA = re.compile(rf"^({_ORA})\s+((?:Tu\s?:|[^:]{{1,40}}? :)\s.*)$")
_MEDIA = {"foto": "una foto", "video": "un video", "sticker": "uno sticker", "gif": "una GIF", "documento": "un documento",
          "contatto": "un contatto", "posizione": "una posizione", "audio": "un audio"}
_TAGLI = (80, 200)  # quante lettere di una riga manda il PC (elementi._riga): se sono tutte, il messaggio e' tagliato


@dataclass
class Chat:
    nome: str
    ora: str
    testo: str
    mio: bool = False       # l'ultimo messaggio l'ha scritto l'utente
    autore: str = ""        # nei gruppi, chi l'ha scritto
    non_letti: int = 0
    gruppo: bool = False
    tagliata: bool = False

    def cosa(self) -> str:
        """L'ultimo messaggio a parole: il testo tra virgolette, o che cos'e' se non e' testo."""
        primo = self.testo.split(" ", 1)[0].lower() if self.testo else ""
        if self.testo.lower().startswith("messaggio vocale"):
            return "un messaggio vocale (non si legge: si puo' solo ascoltare)"
        if primo in _MEDIA and (len(self.testo.split()) == 1 or primo in ("foto", "video")):
            resto = self.testo.split(" ", 1)[1] if " " in self.testo else ""
            return _MEDIA[primo] + (f" con scritto «{resto}»" if resto else "")
        if not self.testo:
            return "un messaggio senza testo leggibile"
        return f"«{self.testo}»" + (" (TAGLIATO: il testo intero si legge aprendo la chat e guardando lo schermo)"
                                    if self.tagliata else "")


@dataclass
class Vista:
    chat: list[Chat] = field(default_factory=list)
    aperta: str = ""
    da_leggere: int | None = None   # quante CHAT hanno messaggi non letti (il pulsante «Da leggere N»); None = non si vede

    def cerca(self, nome: str) -> Chat | None:
        n = _piano(nome)
        return next((c for c in self.chat if n and _piano(c.nome) == n), None)


_NOMI_COMUNI = {"messaggi", "messaggio", "chat", "stato", "gruppo", "chiamate", "canali", "community", "tutti"}
# Parole che aprono il nome di una chat senza essere il nome di qualcuno: «Gli amici del mare», «Quelli del corso».
_NON_NOMI = _NOMI_COMUNI | set(
    "gli che chi non con per una uno del dei dal dai nel sul mio mia miei mie tuo tua noi voi lui lei loro della delle "
    "degli dello dalla dalle dagli alla alle agli allo nella sulla questo questa quello quella quelli quelle tutto tutta "
    "tutte solo the whatsapp ultimo ultimi ultima ultime nuovo nuova nuovi nuove oggi ieri domani scrivi leggi manda apri "
    "cosa cose come quando dove".split())
_VUOLE_LEGGERE = re.compile(r"(?i)\blegg|\bscritt|\bscriv(?:e|ono)\b|\bdic(?:e|ono)\b|\bdett[oi]\b|\brispos|\bconversazion|"
                            r"\briassu|\briepilog|\bparla|\bnovit|\bultim[ie]\b")
# «Gli ultimi tre messaggi», «cosa si sono detti», «riassumi la chat»: l'ultimo messaggio da solo non basta.
_PIU_DI_UNO = re.compile(r"(?i)\bultim[ie]\b|\bmessaggi\b|\bconversazion|\briassu|\briepilog|\bparla(?:no|to|te|vano)\b|"
                         r"\b(?:ci siamo|si sono|si stanno)\b|\btutto (?:quello|quanto)\b")
_CHIEDE_I_NON_LETTI = re.compile(r"(?i)\bnon (?:ancora )?(?:ho (?:ancora )?)?lett[oi]\b|\bda leggere\b|\bmessaggi nuovi\b|\bnuovi messaggi\b")
_PARLA_DI_RISPOSTE = re.compile(r"(?i)\brispos|\brispond|\bdice\b|\bscritt|\bscrive\b|\badesso\b|\bora\b")


def _piano(t: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", str(t or "").lower()).split())


def spezza(riga: str) -> tuple | None:
    """La riga di una chat: (messaggi non letti, «gruppo», nome, ora, ultimo messaggio); None se non e' una chat."""
    m = _CHAT.match(" ".join(riga.split()))
    if not m:
        return None
    n, gruppo, nome, ora, resto = m.groups()
    dentro = _NOME_CON_ORA.match(resto or "")
    if dentro:
        nome, ora, resto = f"{nome} {ora}", dentro.group(1), dentro.group(2)
    return n, gruppo, nome.strip(), ora, resto


def vista(testo) -> Vista | None:
    """WhatsApp com'e' nell'elenco arrivato dal PC; None se la finestra davanti non e' WhatsApp o non mostra le chat."""
    testo = str(testo or "")
    f = _FINESTRA.search(testo)
    if not f or "whatsapp" not in f.group(1).lower():
        return None
    v = Vista()
    aperta = _APERTA.search(testo)
    if aperta:
        v.aperta = " ".join(aperta.group(1).split())
    letto = _DA_LEGGERE.search(testo)
    if letto:
        v.da_leggere = int(letto.group(1) or 0)
    for grezza in _RIGA.findall(testo):
        pezzi = spezza(grezza)
        if not pezzi:
            continue
        n, gruppo, nome, ora, resto = pezzi
        resto = _CODA.sub("", resto or "")
        c = Chat(nome=nome, ora=ora, testo=resto, non_letti=int(n or 0), gruppo=bool(gruppo),
                 tagliata=len(grezza) in _TAGLI)
        if _MIO.match(resto):
            c.mio, c.testo = True, _MIO.sub("", resto)
        elif _AUTORE.match(resto):
            c.autore, c.testo, c.gruppo = _AUTORE.match(resto).group(1).strip(), _AUTORE.sub("", resto, count=1), True
        if not v.cerca(c.nome):  # la stessa chat puo' comparire piu' volte (la riga intera, di nuovo, solo nome e ora)
            v.chat.append(c)
    return v if v.chat or v.aperta else None


def ultimo_messaggio(c: Chat, si_sa_se_letto: bool = False, risposta: bool = True, chiede_letti: bool = False) -> str:
    if c.mio:
        return (f"in «{c.nome}» l'ultimo messaggio l'ha scritto l'utente ({c.ora}): {c.cosa()}. Fino a questo momento "
                "nessuna risposta dopo")
    chi = c.autore or c.nome
    gia = " [gia' letto: qui nessun messaggio non letto]" if chiede_letti else " [gia' letto]"
    letto = f" [NON ancora letto: {c.non_letti}]" if c.non_letti else gia if si_sa_se_letto else ""
    return (f"in «{c.nome}» l'ultimo messaggio l'ha scritto {chi} ({c.ora}): {c.cosa()}{letto}"
            + (". Se l'utente gli aveva scritto prima di quell'ora, questa E' la risposta" if risposta and not c.gruppo else ""))


def _solo_l_ultimo(c: Chat, richiesta: str, aperta: bool) -> str:
    """Nell'elenco c'e' solo l'ultimo messaggio di ogni chat. Quando puo' servire altro Jack deve sapere dove guardare: a
    «cosa ha scritto Nico nel gruppo?» vedeva solo quello di Marco, e di tre messaggi non letti ne riferiva uno."""
    if not _VUOLE_LEGGERE.search(richiesta) or not (c.gruppo or c.non_letti > 1 or _PIU_DI_UNO.search(richiesta)):
        return ""
    return (f" (qui si vede solo l'ultimo: se all'utente servono quelli prima{', anche di altre persone,' if c.gruppo else ''} "
            f"{'' if aperta else 'apri la chat e '}guarda lo schermo con pc_guarda_schermo)")


def _non_letti(v: Vista) -> str:
    con = [c for c in v.chat if c.non_letti]
    elenco = ", ".join(f"{c.nome} {c.non_letti}" + (" (gruppo)" if c.gruppo else "") for c in con)
    somma = sum(c.non_letti for c in con)
    if v.da_leggere is None:
        return f"messaggi non letti nelle chat che si vedono qui: {elenco}" if con else ""
    if not v.da_leggere and not con:
        return "nessuna chat ha messaggi non letti"
    if len(con) >= v.da_leggere:
        return (f"messaggi non letti: {elenco}. In tutto {somma} in {len(con)} chat; tutte le altre chat sono gia' lette, "
                "anche se l'ultimo messaggio non e' dell'utente")
    qui = f"qui se ne vede solo {len(con)} ({elenco})" if con else "qui non se ne vede nessuna"
    return (f"«Da leggere {v.da_leggere}» conta le CHAT con messaggi non letti, non i messaggi, e {qui}: il resto e' piu' in "
            f"basso. Per sapere quali sono e quanti messaggi hanno clicca «Da leggere {v.da_leggere}». Le righe senza "
            "scritto «messaggi non letti» sono gia' lette")


def nominate(v: Vista, richiesta) -> list[Chat]:
    """Le chat dell'elenco che l'utente nomina nella richiesta."""
    richiesta = richiesta if isinstance(richiesta, str) else ""
    r = f" {_piano(richiesta)} "
    # Una chat che si chiama come una parola di tutti i giorni («Messaggi», «Stato») conta solo se scritta uguale.
    return [c for c in v.chat if len(_piano(c.nome)) >= 3 and f" {_piano(c.nome)} " in r
            and (_piano(c.nome) not in _NOMI_COMUNI or re.search(rf"\b{re.escape(c.nome)}\b", richiesta))]


def quasi_nominate(v: Vista, richiesta) -> dict[str, list[Chat]]:
    """«Cosa mi ha scritto Marco?», e in rubrica e' «Marco Rossi»: il nome detto dall'utente -> le chat che cominciano
    cosi'. Non e' detto che sia la persona giusta («Mamma di Giulia» non e' Mamma): chi lo usa deve dirlo."""
    r = f" {_piano(richiesta if isinstance(richiesta, str) else '')} "
    giuste, quasi = nominate(v, richiesta), {}
    for c in v.chat:
        p = _piano(c.nome).split()
        if (len(p) > 1 and len(p[0]) >= 3 and p[0] not in _NON_NOMI and f" {p[0]} " in r and c not in giuste
                and not any(_piano(g.nome).split()[0] == p[0] for g in giuste)):
            quasi.setdefault(p[0].capitalize(), []).append(c)
    return quasi


def nota(testo, richiesta="") -> str:
    """Da aggiungere in fondo all'elenco del PC: cosa c'e' adesso su WhatsApp. "" se non c'e' niente da dire."""
    v = vista(testo)
    if not v:
        return ""
    righe = []
    aperta = v.cerca(v.aperta)
    richiesta = richiesta if isinstance(richiesta, str) else ""
    risposte, chiede_letti = bool(_PARLA_DI_RISPOSTE.search(richiesta)), bool(_CHIEDE_I_NON_LETTI.search(richiesta))

    def riga(c: Chat, sicura: bool = True) -> str:
        return (ultimo_messaggio(c, v.da_leggere is not None, sicura and (risposte or c is aperta), chiede_letti)
                + _solo_l_ultimo(c, richiesta, c is aperta))

    for c in ([aperta] if aperta else []) + [c for c in nominate(v, richiesta) if c is not aperta][:4]:
        righe.append(riga(c))
    for detto, chat in quasi_nominate(v, richiesta).items():
        chat = [c for c in chat if c is not aperta][:3]
        if chat:
            righe.append(f"qui nessuna chat si chiama solo «{detto}»; comincia cosi': " + "; ".join(riga(c, False) for c in chat)
                         + ". Se non sei sicuro che sia la persona giusta cerca il nome, e all'utente di' il nome intero")
    if v.aperta and not aperta:
        righe.append(f"la chat aperta e' «{v.aperta}», ma la sua riga (con l'ultimo messaggio) non e' in questo elenco: "
                     "cercala con pc_elementi o scorri")
    letti = _non_letti(v)
    if letti:
        righe.append(letti)
    if not righe:
        return ""
    return ("\n\nADESSO SU WHATSAPP (letto in questo istante: vale piu' di quello che avevi visto o detto prima):\n- "
            + ".\n- ".join(righe) + ".")


# «Scrivi a Mamma e dimmi cosa risponde», «manda ciao a Luca e aspetta la risposta».
_VUOLE_LA_RISPOSTA = re.compile(
    r"(?i)\b(?:dimmi|fammi sapere|leggimi|riferiscimi|riportami|scrivimi|mi dici|voglio sapere|aspetta|attendi)\b"
    r"[^.!?\n]{0,60}\b(?:rispond\w*|rispost\w*|dice|scrive)\b")


def vuole_la_risposta(richiesta) -> bool:
    return isinstance(richiesta, str) and bool(_VUOLE_LA_RISPOSTA.search(richiesta))
