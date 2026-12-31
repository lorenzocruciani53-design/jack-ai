"""«Tocca a te»: nel browser di Jack una pagina non va avanti senza l'utente (chiesto così il 31/12/2026: «se non può entrare da una parte ti dice: quando hai fatto scrivimi fatto»).

Un controllo «non sono un robot», un accesso, il codice arrivato per SMS, un sito che senza un sì ai cookie non va avanti: Jack non li fa. Prima lo diceva a fine risposta, il lavoro finiva li' e bisognava rispiegargli tutto. Adesso
- mette la pagina davanti all'utente, col riquadro su quello che deve fare (la guida, guida.py), e in chat compare la scheda «Tocca a te» con «Fatto» e «Non adesso»;
- aspetta. Se la pagina va avanti se ne accorge da solo, se no basta «fatto»: toccato, scritto o detto a voce, anche dal telefono;
- riprende il lavoro da quella pagina, nella stessa risposta;
- se in dieci minuti non c'e' nessuno, se dice «non adesso» o se scrive dal telefono, la risposta finisce dicendo che cosa fare. La pagina resta aperta, e un «fatto» detto dopo fa ripartire la richiesta di prima da li'.
Se vuole solo sapere una cosa che si trova anche altrove, un controllo non glielo si passa: si cerca in un altro sito (lo_fa_jack.muro)."""
from __future__ import annotations

import asyncio
import json
import re
import secrets
import time
from contextvars import copy_context

from . import attese, avvisi, estranei, guida, lingue, lo_fa_jack, passi_chiave, truffe
from . import guida_strade as strade

PAUSA = 2.5     # secondi: fra una pagina e l'altra di un accesso la scheda resta li', non sparisce per ricomparire
VOLTE = 2       # quante volte, nella stessa risposta, si chiede la stessa cosa per lo stesso sito
OCCHIATE = 5    # certi controlli passano da soli in tre o quattro secondi: prima di chiamare l'utente si riguarda
FATTO = "Fatto"
NON_ADESSO = "Non adesso"
ANCORA = "Il controllo c'è ancora: prova di nuovo nella pagina."
COPERTA = "••••••••"   # una password scritta in chat invece che nella pagina: nella chat resta questo


def _ar():
    from . import ai_router
    return ai_router


# ------------------------------------------------------------------ la scheda in chat
class Scheda:
    """Una sola per i passi di fila (l'email, poi la password): cambia scritta al suo posto. La guida la chiama a ogni passo (guida.Mani.tocca), la pagina la disegna in attese.js."""

    def __init__(self, pc: dict | None = None) -> None:
        self.id, self.fatto, self.dopo = "", False, None
        self.pc = {"pc": str(pc.get("id") or ""), "pc_nome": str(pc.get("alias") or pc.get("nome") or "")[:40]} if pc else {}   # in chat si sa se quella pagina e' qui o su un altro computer

    def __call__(self, che: str = "", sito: str = "", nota: str = "", finito: bool = False) -> None:
        if self.dopo:
            self.dopo.cancel()
            self.dopo = None
        if che:
            titolo, sotto = guida.IN_CHAT[che]
            self.id, self.fatto = self.id or secrets.token_urlsafe(9), False
            _ar()._evento("tocca", json.dumps({"id": self.id, "titolo": titolo, "nota": nota or sotto, "sito": sito[:60], **self.pc}, ensure_ascii=False))
        elif self.id and finito:
            self._chiudi()
        elif self.id:   # l'ha fatto: se fra un momento tocca ancora a lui la scheda e' questa
            self.fatto, self.dopo = True, asyncio.get_running_loop().call_later(PAUSA, self._chiudi)

    def _chiudi(self) -> None:
        chiave, self.id, self.dopo = self.id, "", None
        attese.chiudi(chiave, "fatto" if self.fatto else "finita")


# ------------------------------------------------------------------ quale blocco c'e' davanti
_DOVE = re.compile(r"Browser di Jack, mano (?P<mano>\d{1,2}): «(?P<titolo>[^\n]{0,400}?)» \((?P<url>https?://[^)\s]{3,400})")
_ROBOT = re.compile(r"(?m)^TOCCA ALL'UTENTE: il sito chiede una verifica")
_TRUFFA = re.compile(r"(?m)^ATTENZIONE, E' UNA TRUFFA")
_CI_SI_ENTRA = re.compile(r"(?im)^\d{1,3}\. (?:pulsante|link|voce[a-z ]*): (?:accedi|accesso|area (?:riservata|clienti|personale)|entra|login|log ?in|sign ?in|il mio account|my account)\b")
_VOCE = re.compile(r"(?m)^\d{1,3}\. (?P<tipo>[a-z' ]{3,24}): (?P<nome>[^\n]{0,240})")
_CHI_SEI = re.compile(r"(?i)\be-?mail\b|\bposta elettronica\b|\butente\b|\buser(?:name)?\b|\btelefono\b|\bphone\b|\bcellulare\b|\baccount\b|\bcorreo\b|\bcodice (?:cliente|fiscale|personale)\b")
_IN_PROVA = re.compile(r"(?i)^(?:localhost|127\.|0\.0\.0\.0|\[::1\]|[\w.-]+\.(?:localhost|local|test)\b)")
_UN_MOTORE = re.compile(r"(?i)^(?:[\w-]+\.)*(?:google|bing|duckduckgo|yahoo|ecosia|startpage|qwant|brave)\.[a-z.]{2,6}$")


def che_blocco(esito) -> str:
    """Che cosa aspetta dall'utente la pagina che il browser ha appena raccontato: «robot», «accesso», «codice»; "" = niente. I cookie si vedono dopo, quando l'AI sta per dire di sì (ai_cookie)."""
    if not isinstance(esito, str) or not (dove := _DOVE.search(esito[:1500])) or _TRUFFA.search(esito):
        return ""
    if _ROBOT.search(esito):   # quello di un motore di ricerca non serve a nessuno: la ricerca si fa senza (lo_fa_jack.muro)
        return "" if _UN_MOTORE.match(lo_fa_jack._casa(dove["url"])) or lo_fa_jack._MOTORE_MUTO.search(esito[:3000]) else "robot"
    righe = esito[dove.end():]
    return "accesso" if _e_un_accesso(dove, righe) else "codice" if _vuole_il_codice(dove["titolo"], righe) else ""


_UNA_CIFRA = re.compile(r"(?i)^\(senza nome\)|\b(?:cifra|digit|carattere|character|casella|codice|code|otp|pin)\b|^\d$")


def _vuole_il_codice(titolo: str, righe: str) -> bool:
    """La pagina aspetta il codice appena arrivato per SMS o per email, e il campo e' ancora vuoto: uno solo, o una casella per cifra. In mezzo a un modulo lungo no, li' ci arriva Jack."""
    campi = [m["nome"].replace("[cursore qui]", "").strip() for m in _VOCE.finditer(righe) if m["tipo"] == "campo di testo"]
    if not campi or any("(contiene «" in n for n in campi):
        return False
    if len(campi) <= 2:
        return any(guida.tipo_campo({"t": "campo di testo", "n": re.sub(r" \([^()]*\)$", "", n)}) == "codice" for n in campi)
    return 4 <= len(campi) <= 8 and all(_UNA_CIFRA.search(n) for n in campi) and bool(guida._CODICE.search(guida.piano(f"{titolo} {righe[:6000]}")))


def _e_un_accesso(dove: re.Match, righe: str) -> bool:
    """La pagina chiede di entrare, e altro non c'e'. Un sito che si legge anche senza entrare, col suo modulo in un angolo, no; e due password vogliono dire che ci si registra."""
    voci = [(m["tipo"], m["nome"]) for m in _VOCE.finditer(righe)]
    segrete, campi = [n for _t, n in voci if "[password]" in n], [n for t, n in voci if t in ("campo di testo", "area di testo", "menu a tendina")]
    if len(segrete) > 1 or len(campi) > 4:
        return False
    lo_dice = bool(strade.E_ACCESSO.search(guida.piano(f"{re.sub(r'[/_.-]+', ' ', dove['url'].split('?')[0])} {dove['titolo']}")))
    if segrete:
        return lo_dice or len(voci) <= 15
    return lo_dice and 0 < len(campi) <= 2 and len(voci) < 26 and any(_CHI_SEI.search(n) for n in campi)


# ------------------------------------------------------------------ si passa a lui, o si va altrove?
_SENZA_NOME = re.compile(r"^(?:com?|net|org|gov|edu|ac|info|biz|eu|[a-z]{2})$")
_SITO_DI = re.compile(r"\b(?:sito|portale|gestionale|pagina)\b(?: (?:web|internet|ufficiale|online)\b){0,2}(?: (?:di|del|della|dello|dei|degli|delle|d)\b|(?: dell| d)')? ?(?P<nome>[^,.;:!?\n]{2,60})")
_FINE_NOME = re.compile(r" (?:e|ed|per|che|cosi|poi|dimmi|dirmi|guarda|cerca|vedi|com|come|quanto|quando|dove|se|and|then|to)\b.*$")
_SI_REGISTRA = re.compile(r"\b(?:registr\w+|iscriv\w+|(?:crea\w*|apri\w*|fai|fammi|fare) (?:(?:un|il|mi|uno|nuovo|mio) ){0,3}(?:account|profilo)|sign ?up|create (?:an |my )?account|(?:password|credenziali) (?:persa|dimenticat\w+|smarrit\w+)|recuper\w+ (?:la |le )?(?:mia )?(?:password|credenziali))")


def nominato(stato: dict, casa: str) -> bool:
    """E' il sito che ha detto lui: con l'indirizzo, o col nome («entra nel sito di gestione forniture», e questo e' gestioneforniture.it). Quello che c'e' in un altro sito non gli serve."""
    pezzi = casa.lower().split(".")
    while len(pezzi) > 1 and _SENZA_NOME.match(pezzi[-1]):
        pezzi.pop()
    nome, detto = re.sub(r"[^a-z0-9]", "", pezzi[-1] if pezzi else ""), guida.piano(estranei.intera(stato))[:1500]
    if not nome:
        return False
    if len(nome) < 5:
        return bool(re.search(rf"\b{re.escape(nome)}\b", detto))
    if nome in re.sub(r"[^a-z0-9]", "", detto):
        return True
    for m in _SITO_DI.finditer(detto):   # «gestioneforniture-online.it»: ci sono tutte le parole che ha detto, e poco altro
        parole = [p for p in re.findall(r"[a-z0-9]{3,}", _FINE_NOME.sub("", m["nome"])) if p not in ("del", "della", "dei", "degli", "delle", "sito", "web")][:5]
        if parole and all(p in nome for p in parole) and sum(map(len, parole)) >= .55 * len(nome):
            return True
    return False


# «I miei ordini», «la nostra posta»: stanno dietro al suo account. «Un regalo per mia moglie» no.
_COSE_SUE = re.compile(r"\b(?:acced\w+|log ?in|sign in|(?:mi[oae]|miei|mie|nostr[oaie]|my|our) (?:\w+ ){0,2}?(?:account|profil\w+|posta|e ?mail|mail|ordin\w+|orders?|messagg\w+|messages?|chat|cont[oi]|bollett\w+|fattur\w+|invoices?|prenotazion\w+|bookings?|"
                       r"abbonament\w+|cartell\w+|file|foto|calendari\w*|agenda|gestional\w+|pratic\w+|document\w+|pagament\w+|estratt\w+|rimbors\w+|bigliett\w+|cors[oi]|vot[oi]|registr\w+|fascicol\w+|certificat\w+|area|busta|cedolin\w+|grupp[oi]|"
                       r"pagin\w+|negozi\w*|annunc\w+|iscrizion\w+|librett\w+|esam\w+|refert\w+|visit\w+|spedizion\w+|pacc\w+|saldo|punti|dati))\b")


_IL_CODICE_E_QUESTO = re.compile(r"\b(?:codice|code|otp|pin)\b[^.!?\n]{0,40}?\b\d{4,8}\b")   # «il codice è 482913»: l'ha gia' detto lui


def _tocca_a_lui(stato: dict, che: str, casa: str) -> bool:
    """Si ferma tutto e si chiede a lui? Solo se serve proprio quel sito: se no la strada giusta e' un'altra, e la trova Jack."""
    chiesto = estranei.intera(stato)
    if che == "codice" and _IL_CODICE_E_QUESTO.search(guida.piano(chiesto)):
        return False
    if _IN_PROVA.match(casa) or truffe.ancora([t for chi, t in stato.get("detti_prima") or [] if chi == "user"], chiesto):
        return False
    if che == "accesso" and _SI_REGISTRA.search(guida.piano(chiesto)):   # il modulo per farsi l'account e' un altro: ci arriva Jack
        return False
    return not lo_fa_jack._cerca_e_basta(stato) or nominato(stato, casa) or che in ("accesso", "codice") and bool(_COSE_SUE.search(guida.piano(chiesto)))


async def al_blocco(stato: dict, pc: dict, nome: str, argomenti: dict, esito, modo: str) -> str | None:
    """Quello che ha risposto il browser: se la pagina aspetta l'utente gliela si passa, e all'AI torna quella di dopo. None = niente da passargli, si va avanti come sempre."""
    dove = _DOVE.search(esito[:1500]) if isinstance(esito, str) else None
    if not dove:
        return None
    che, casa = che_blocco(esito), lo_fa_jack._casa(dove["url"])
    # Anche una pagina che si legge puo' avere il suo accesso in un angolo: se poi e' l'AI a chiederglielo a parole, si sa quale pagina e' (glielo_chiede).
    stato["bloccato"] = {"che": che, "casa": casa, "mano": int(dove["mano"]), "pc": pc, "modo": modo, "si_entra": bool(che == "accesso" or "[password]" in esito or _CI_SI_ENTRA.search(esito)),
                         "cookie": bool((m := _DAVANTI.search(esito)) and avvisi.parla_di_cookie(m["che"]))}
    if not che and nome == "pc_browser_clicca" and (m := _COPERTO.match(esito)) and avvisi.parla_di_cookie(m["da"]) and not argomenti.get("serie"):
        return await _coperto_dai_cookie(stato, pc, esito, casa, int(dove["mano"]), modo)
    if not che or argomenti.get("serie") or not _si_puo(stato, pc, modo) or not _tocca_a_lui(stato, che, casa):
        return None
    return await consegna(stato)


def _si_puo(stato: dict, pc: dict, modo: str) -> bool:
    """C'e' qualcuno a cui passare la pagina, e il suo PC sa farlo. In sottofondo e nelle mani della squadra no; in Piano nemmeno, li' si guarda e basta."""
    from . import collegamento_pc
    ar, b = _ar(), stato["bloccato"]
    return bool(stato.get("username") and stato.get("conv_id") and modo != "piano" and not (ar._IN_LAVORO.get() or ar._MANO.get()) and not stato.get("consegna_sospesa") and not stato.get("schermo_fermato")
                and stato.setdefault("consegne", {}).get((b["che"], b["casa"]), 0) < VOLTE and collegamento_pc.sa_guidare(pc))


# ------------------------------------------------------------------ i cookie, dove un «no» non c'e'
_DAVANTI = re.compile(r"(?m)^\(Davanti c'e' «(?P<che>[^\n]{0,400}?)»: qui sotto")
_DEI_COOKIE = re.compile(r"(?i)\bcookies?\b")
_ACCETTO_I_COOKIE = re.compile(r"(?i)\b(?:accett\w+|acconsent\w+|accept\w*|agree\w*)\b[^.]{0,50}\b(?:cookies?|privacy|consens\w+)\b|\bcookies?\b[^.]{0,30}\b(?:accett\w+|accept\w*)\b")
_ACCETTA_TUTTI = re.compile(r"(?i)^\W*(?:accett\w+|accept|agree|allow|consenti)\W+(?:\w+\W+){0,3}?(?:tutt[oi]|all|cookies?)\b[^.]{0,24}$")
_COPERTO = re.compile(r"\s*(?:Errore: )?NON CLICCATO: «[^\n]{0,300}?» [eè]'? coperto da «(?P<da>[^\n]{0,400}?)»")
_C_E_IL_NO = "NON CLICCATO: ai cookie Jack dice di no. Premi «{nome}» (numero {n})."
_STA_DIETRO = "NON CLICCATO: ai cookie Jack dice di no, e qui il «no» sta dietro a «{nome}» (numero {n}): aprilo, lascia spento tutto quello che si puo' spegnere, e salva."
_NON_COPRE = "NON CLICCATO: ai cookie Jack non dice di sì, e quell'avviso non copre la pagina: lascialo li' e vai avanti."
_SOTTO_SI_LEGGE = "(NON CLICCATO: ai cookie Jack non dice di sì al posto dell'utente, e qui un «no» non c'e'. Quello che sta sotto l'avviso si legge lo stesso, ed eccolo: se la risposta e' qui dalla, se no cercala in un altro sito.)"
_SOLO_COI_COOKIE = "NON CLICCATO: ai cookie Jack non dice di sì al posto dell'utente, e qui un «no» non c'e'. "


def li_accetterebbe(argomenti: dict) -> bool:
    """Un clic su «Accetta tutti», detto cosi' o spiegato dall'AI: in chat non si scrive «Accetto i cookie», perche' Jack non lo fa."""
    return bool(_ACCETTO_I_COOKIE.search(str(argomenti.get("spiegazione") or "")[:200]) or _ACCETTA_TUTTI.match(str(argomenti.get("nome") or "")[:80]))


async def ai_cookie(stato: dict, pc: dict, argomenti: dict, modo: str) -> str | None:
    """L'AI sta per premere «Accetta tutti». Ai cookie Jack dice di no: se il «no» c'e' le si dice dov'e', se basta leggere si legge quello che sta sotto, e se senza non si va avanti sceglie l'utente.
    None = non sono i cookie, l'ha ordinato lui, o non c'e' nessuno a cui chiederlo: si preme."""
    from . import elenco_visto, ultimo_clic   # solo qui: si appoggiano a tante altre
    elenco = elenco_visto._elenco(stato, "pc_browser_clicca", argomenti)
    trovato = elenco_visto._di_chi(elenco, argomenti, False)
    tipo, nome = (trovato[1], str(trovato[2]).strip()) if trovato[0] else ("", str(argomenti.get("nome") or "").strip())
    if tipo not in ("", "pulsante", "link") or not avvisi._ACCETTA.search(nome) or avvisi._COOKIE_NO.match(nome) or _DEI_COOKIE.search(estranei.intera(stato)):
        return None
    chi = elenco_visto._chiave("pc_browser_clicca", str(stato.get("pc_id") or ""), argomenti)
    ultimo = next((t for _letta, t in ultimo_clic._testi(stato, chi) if "pc_browser_clicca" in t[:1500]), "")   # l'ultimo elenco: il testo letto dopo non dice che cosa c'e' davanti
    davanti = (m := _DAVANTI.search(ultimo)) and avvisi.parla_di_cookie(m["che"])
    if not davanti and not _DEI_COOKIE.search(nome):
        return None
    tasti = [(n, str(v[1]).strip()) for n, v in elenco.items() if v[0] in ("pulsante", "link")]
    if no := next((x for x in tasti if avvisi._COOKIE_NO.match(x[1])), None):
        return _C_E_IL_NO.format(n=no[0], nome=no[1][:60])
    mano, casa = int(chi[2]) if str(chi[2]).isdigit() else 1, lo_fa_jack._casa((stato.get("dove_pc") or {}).get(chi) or "")
    provato = stato.setdefault("cookie_provati", {}).setdefault(casa, set())
    if "preferenze" not in provato and (altro := next((x for x in tasti if avvisi._SCEGLIE.search(x[1])), None)):
        provato.add("preferenze")
        return _STA_DIETRO.format(n=altro[0], nome=altro[1][:60])
    if not davanti and "non copre" not in provato:
        provato.add("non copre")
        return _NON_COPRE
    return await _senza_un_no(stato, pc, casa, mano, modo, bool(argomenti.get("serie")))


async def _coperto_dai_cookie(stato: dict, pc: dict, esito: str, casa: str, mano: int, modo: str) -> str | None:
    """L'AI ha premuto «Sport», e davanti c'e' l'avviso dei cookie. Se un «no» c'e' lo preme lei; se non c'e' si sa gia' come va a finire: senza aspettare che ci arrivi con altri tre tentativi (31/12/2026)."""
    tasti = [m["nome"].strip() for m in _VOCE.finditer(esito) if m["tipo"] in ("pulsante", "link")]
    if _DEI_COOKIE.search(estranei.intera(stato)) or not any(avvisi._ACCETTA.search(x) for x in tasti) or any(avvisi._COOKIE_NO.match(x) or avvisi._SCEGLIE.search(x) for x in tasti):
        return None
    return await _senza_un_no(stato, pc, casa, mano, modo)


async def _senza_un_no(stato: dict, pc: dict, casa: str, mano: int, modo: str, serie: bool = False) -> str | None:
    """Un avviso dei cookie davanti, e nessun «no». Chi vuole solo sapere una cosa legge quello che sta sotto; se non basta, o c'e' da fare qualcosa li', sceglie l'utente."""
    from . import passi_pc
    provato = stato.setdefault("cookie_provati", {}).setdefault(casa, set())
    stato["bloccato"], volte = {"che": "cookie", "casa": casa, "mano": mano, "pc": pc, "modo": modo, "si_entra": False, "cookie": True}, stato.setdefault("consegne", {})
    sapere = lo_fa_jack._cerca_e_basta(stato)
    if volte.get(("cookie", casa), 0) >= VOLTE and "non c'e'" not in provato:   # gliel'ha gia' chiesto
        return _SOLO_COI_COOKIE + (_ALTROVE if sapere else _FIN_QUI)
    if not casa or "non c'e'" in provato or not _si_puo(stato, pc, modo):
        return None
    if serie:
        return passi_pc.DA_SOLO
    if sapere and "letta" not in provato:
        provato.add("letta")
        letta = await _ar()._esegui_schermo(stato, "pc_browser_leggi", {"mano": mano, "pc": pc["id"]})
        if isinstance(letta, str) and re.search(r"(?i)\bmano \d{1,2}: «", letta[:600]) and len(letta) > 400:
            return f"{_SOTTO_SI_LEGGE}\n{letta}"
    return await consegna(stato) if _tocca_a_lui(stato, "cookie", casa) else _SOLO_COI_COOKIE + _ALTROVE


def _ferma(che: str, vista: "guida.Vista") -> bool:
    """La pagina aspetta ancora quella cosa? Per un accesso no: li' lo sa la guida di sempre."""
    if che == "robot":
        return vista.verifica > 1
    if che == "codice":
        return any(v.get("t") in guida._CAMPI and guida.si_puo(v) and guida.tipo_campo(v) == "codice" for _n, v in vista.voci)
    return vista.cookie and any(v.get("d") and v.get("t") in ("pulsante", "link") and guida.si_puo(v) and any(guida._ACCETTA.search(x) for x in guida.nomi(v)) for _n, v in vista.voci)


# ------------------------------------------------------------------ la pagina in mano a lui
_PER_CONTO_SUO = "per conto suo"


class Consegna(guida.Guida):
    """La guida per un blocco solo: gli fa vedere che cosa deve fare, aspetta che la pagina vada avanti, e finisce li'. Per un accesso e' la guida di sempre: scrive lui la password, preme Jack «Accedi». Per un codice uguale."""

    che = "robot"
    lo_accompagna = ("password dimenticata",)   # a farsi l'account no: quei dati Jack non li sa, e li sta gia' scrivendo lui
    si_iscrive = False   # si sta facendo l'account da solo
    ancora = 0       # quante volte ha detto «fatto», e il controllo era ancora li'
    da_quando_c_e = 0.0

    def arrivata(self, vista, cambi=(), detto_dall_ai=False):
        if self.che == "accesso":
            return super().arrivata(vista, cambi, detto_dall_ai)
        return None if _ferma(self.che, vista) or vista.verifica > 1 else self.bene("")

    async def scegli(self, vista):
        if self.che == "accesso":
            if self._e_entrato(vista):   # qui la guida ha finito: il resto e' di Jack
                return self.bene("")
            if not self._per_conto_suo(vista):
                self.da_quando_c_e = 0.0
                return await super().scegli(vista)
            self.senza_passi, self.da_quando_c_e = 0, self.da_quando_c_e or time.monotonic()
            if time.monotonic() - self.da_quando_c_e > guida.PAZIENZA:   # una pagina che si muove sempre (la chat dell'assistenza) non finirebbe mai
                self.come = "tardi"
                return guida.Fine("", riprende=True)
            return [guida.Passo(fai="tu", testo=self.d("fuori"), cosa=_PER_CONTO_SUO, fallo=self.d("indietro"), solo_tu=True, url=vista.url)]
        if not _ferma(self.che, vista) and vista.verifica < 2:
            return self.bene("")
        if self.che == "codice":
            return await super().scegli(vista)
        if self.che == "cookie":
            return [p] if (p := self._muro(vista) or self._robot(vista)) else guida.Fine("", resa=True)
        if self.ancora > 2:
            return guida.Fine("", resa=True)
        self.senza_passi, self.da_quando_c_e = 0, self.da_quando_c_e or time.monotonic()   # certi controlli ricaricano la pagina da soli, anche dieci volte: non e' un giro a vuoto, e' il sito che ci pensa
        if time.monotonic() - self.da_quando_c_e > guida.PAZIENZA:
            self.come = "tardi"
            return guida.Fine("", riprende=True)
        return [guida.Passo(fai="tu", testo=self.d("robot"), perche=self.d("robot sotto"), cosa="robot", solo_tu=True, robot=True, avanti=True, url=vista.url)]

    def _e_entrato(self, vista):
        """Dentro davvero? «Assistenza», che ha premuto lui, e' una pagina dove non chiedono chi sei: non vuol dire essere entrati."""
        suo = self.ora and (self.ora.cosa == _PER_CONTO_SUO or self.come == "altrove" and self.sbagliato)
        return bool(self.ora) and self._dentro(vista) and (not suo or self.si_iscrive or self._c_e_esci(vista))

    def _per_conto_suo(self, vista):
        """Invece di entrare e' andato lui da un'altra parte (si iscrive, guarda l'assistenza, legge le condizioni): la pagina non gliela si porta via, e si aspetta. Dove si entra, o si recupera la password, si va avanti insieme."""
        if not self.ora or not self.prima_url or self.come != "altrove" and self.ora.cosa != _PER_CONTO_SUO or self.prima_di_deviare or not vista.voci or vista.verifica or self._che_manca(vista):
            return False
        quali = {q for _n, _v, q in self._campi(vista)}
        self.si_iscrive = bool(guida._E_ISCRIZIONE.search(vista.chiara) and (quali & {"nuova", "nome", "cognome"} or not strade.E_ACCESSO.search(vista.chiara)))
        if self.si_iscrive:
            return True
        return not (self.modulo(vista) or self.fuori(vista) or strade.E_ACCESSO.search(vista.chiara) or quali & set(guida._SEGRETI))

    async def prosegue(self, p, r):
        if p.cosa != _PER_CONTO_SUO or self.torna or self.devia or not r.get("ok") or r.get("esito") not in ("fatto", "altrove", "fallo"):
            return await super().prosegue(p, r)
        self.come = str(r["esito"])
        if self.come == "fallo":   # «Torna indietro»
            return await self._apri(self.prima_url)
        await asyncio.sleep(guida.RIGUARDA)   # una pagina che cambia da sola di continuo non deve tenere occupato nessuno
        return guida.Vista(r["pagina"]) if r.get("pagina") else await self._riguarda()

    def che_tocca(self, p):
        return "accesso" if p.cosa == _PER_CONTO_SUO else super().che_tocca(p)

    def nota_in_chat(self, p):
        return ANCORA if self.ancora and self.che == "robot" else super().nota_in_chat(p)

    def _si_gira_in_tondo(self, p):
        return self.che in ("accesso", "codice") and super()._si_gira_in_tondo(p)

    def _segna(self, p, r):
        if self.che != "robot":
            super()._segna(p, r)
        elif r.get("detto"):   # l'ha detto lui: se il controllo e' ancora li' glielo si dice
            self.ancora += 1

    async def detto(self, testo):
        self.da_quando_c_e = time.monotonic()   # c'e', e ci sta lavorando
        risposta = await super().detto(testo)
        if risposta is None and not self.altra_cosa and not guida._POI.match(f" {str(testo).strip()}"):   # invece di farlo ha chiesto un'altra cosa: non resta in coda dieci minuti dietro a una pagina che non vuole piu'
            self.altra_cosa = True
            await self._al_passo("chiudi")
        return risposta


_VUOLE = {"robot": "superare il controllo «non sono un robot»", "accesso": "accedere al mio account", "codice": "scrivere il codice che mi è arrivato", "cookie": "scegliere che cosa fare con i cookie"}
# Quello che torna all'AI, insieme alla pagina com'e' adesso.
_E_PASSATO = {
    "robot": "(IL CONTROLLO «NON SONO UN ROBOT» L'HA APPENA FATTO L'UTENTE, e adesso il sito ti fa entrare. Vai avanti tu da qui con quello che aveva chiesto, fino in fondo. Di questo controllo non raccontargli niente: lo sa.)",
    "accesso": "(L'UTENTE E' APPENA ENTRATO COL SUO ACCOUNT, e questa e' la pagina di adesso. Vai avanti tu da qui con quello che aveva chiesto, fino in fondo. Dell'accesso non raccontargli niente: l'ha fatto lui.)",
    "codice": "(IL CODICE L'HA APPENA SCRITTO L'UTENTE, e questa e' la pagina di adesso. Vai avanti tu da qui con quello che aveva chiesto, fino in fondo. Del codice non raccontargli niente: lo sa.)",
    "cookie": "(AI COOKIE HA APPENA RISPOSTO L'UTENTE, e adesso il sito va avanti: questa e' la pagina. Vai avanti tu da qui con quello che aveva chiesto, fino in fondo. Dei cookie non raccontargli niente: lo sa.)"}
_DA_SOLO = "(Il controllo del sito e' passato da solo, e questa e' la pagina: vai avanti da qui.)"
_NON_C_E_PIU = "(Qui all'utente adesso non serve chiedere niente. Questa e' la pagina: vai avanti da qui.)"
_NON_LO_FA = ("NON FATTO: su {casa} serviva l'utente ({che}), e {perche}. Non richiederglielo e non riaprire quel sito. {altrove}")
_ALTROVE = "Quello che voleva sapere cercalo in un altro sito, adesso: ricerca_web, o un altro indirizzo nel browser di Jack."
_FIN_QUI = "Quello che ha chiesto si fa solo li': digli in una riga a che punto sei arrivato, senza fargli altre domande."
_QUELLO_CHE_VEDI = "Digli quello che hai visto fin qui di quel sito, in poche righe. In fondo aggiungi solo questo: la pagina e' rimasta aperta, e quando e' entrato basta che ti scriva «fatto»."
_CHE_SERVE = {"robot": "un controllo «non sono un robot»", "accesso": "l'accesso col suo account", "codice": "il codice che gli e' arrivato", "cookie": "la sua scelta sui cookie", "altro": "una cosa che nella pagina poteva fare solo lui"}


async def consegna(stato: dict, leggi: bool = True) -> str:
    """Mette in mano all'utente la pagina ferma (stato["bloccato"]), aspetta, e torna con quella di dopo (leggi=False: la rilegge chi l'ha chiamata)."""
    from . import guida_chat   # solo qui: usa la scheda di questo file
    b, ar = stato["bloccato"], _ar()
    che, casa, mano, pc, modo = (b[k] for k in ("che", "casa", "mano", "pc", "modo"))
    volte, lontano = stato.setdefault("consegne", {}), guida_chat._lontano(stato)
    lingua = guida_chat.quale_lingua(str(stato.get("chiesto") or stato.get("user_message") or ""), stato.get("prefs") or {})
    r = guida.Richiesta("guida", _VUOLE[che], sue=estranei.intera(stato), fa_jack=True)
    mani = guida_chat._mani(stato, pc, modo, lingua, mano, di_jack=True, scopo=r.obiettivo)
    visto = await guida.leggi(mani, all_inizio=True)
    if che == "robot":
        for _ in range(OCCHIATE):   # finche' non c'e' la casella da spuntare puo' ancora passare da solo
            vista = guida.Vista(visto.get("pagina")) if visto.get("ok") else None
            if not vista or not _ferma(che, vista) or vista.robot:
                break
            await asyncio.sleep(guida.RIGUARDA * 1.3)
            visto = await guida.leggi(mani)
        if visto.get("ok") and visto.get("pagina") and not _ferma(che, guida.Vista(visto["pagina"])):
            await mani.usa("fine", di_jack=True)
            return f"{_DA_SOLO}\n{await _com_e_adesso(stato, mano, pc) if leggi else ''}".strip()
    if visto.get("fermato"):
        return _fermato(stato)
    if not visto.get("ok") or not visto.get("pagina"):
        return "NON FATTO: la pagina non si lascia guardare. Rileggila con pc_browser_elementi."
    prima = guida.Vista(visto["pagina"])
    if che in ("codice", "cookie") and not _ferma(che, prima):   # l'avviso se n'e' andato da solo un attimo dopo, o quel campo e' un'altra cosa: si va avanti, e non ci si ripensa
        volte[che, casa] = VOLTE
        stato.setdefault("cookie_provati", {}).setdefault(casa, set()).add("non c'e'")
        await mani.usa("fine", di_jack=True)
        return f"{_NON_C_E_PIU}\n{await _com_e_adesso(stato, mano, pc) if leggi else ''}".strip()
    volte[che, casa] = volte.get((che, casa), 0) + 1
    if lontano:   # scrive dal telefono: davanti a quella pagina adesso non c'e'
        return await sospendi(stato, mani)
    g = Consegna(mani, r, lingua, (stato["username"], stato["conv_id"]), gia_vista=visto["pagina"])
    g.che, g.contesto = che, copy_context()
    ar._evento("guida", "1")   # la pagina di Jack lo sa: quello che si scrive adesso puo' essere per lei (guida_chat.scritto)
    try:
        fine = await g.fai()
    except guida.Fermata:
        return _fermato(stato)
    finally:
        ar._evento("guida", "")
    if fine.guai or g.avviso:   # una pagina che si finge quella giusta: lo dice il codice, con le sue parole
        return f"NON FATTO, E FERMATI QUI: {' '.join((fine.testo or g.avviso).split())} Diglielo cosi' com'e' scritto, e non andare avanti su questo sito."
    if g.basta_cosi and not fine.bene:
        return _basta_cosi(stato)
    vuole_sapere = lo_fa_jack._cerca_e_basta(stato) and not (che in ("accesso", "codice") and _COSE_SUE.search(guida.piano(estranei.intera(stato))))   # le sue bollette stanno solo li': «adesso no» vuol dire dopo
    if not fine.bene and (g.come == "tardi" or (g.come == "chiudi" or g.smetti) and (g.altra_cosa or not vuole_sapere)):   # non c'e' nessuno, o adesso no: la pagina resta li', e riparte con «fatto»
        return await sospendi(stato, mani, rimandato=g.come != "tardi")
    if not fine.bene and (g.come in ("chiudi", "chiusa") or g.smetti):
        volte[che, casa] = VOLTE
        return _NON_LO_FA.format(casa=casa, che=_CHE_SERVE[che], perche="quella pagina non c'e' piu': l'ha chiusa" if g.come == "chiusa" else "ha detto che adesso non lo fa", altrove=_FIN_QUI if not vuole_sapere else _ALTROVE if che == "robot" else _QUELLO_CHE_VEDI)
    if che == "accesso" and g.prima_di_deviare and not (fine.bene and g._dentro(g.dopo or g.vista)):   # sta recuperando la password: la mail gli arriva fra poco, e quella nuova la sceglie lui
        return await sospendi(stato, mani, prima=fine.testo)
    if not fine.bene:   # ci ha provato, e non passa: basta cosi'
        volte[che, casa] = VOLTE
    elif che == "robot" and (g.vista.url, g.vista.titolo) == (prima.url, prima.titolo):   # spuntato adesso: certi siti vanno avanti da soli un attimo dopo
        await asyncio.sleep(guida.RIGUARDA * 1.3)
    adesso = await _com_e_adesso(stato, mano, pc) if leggi else ""
    if not fine.bene:
        return f"NON FINITO: su {casa} serviva l'utente ({_CHE_SERVE[che]}), e la pagina non e' andata avanti. Non richiederglielo: guarda com'e' adesso, e se si puo' va' avanti tu.\n{adesso}".strip()
    if quaderno := stato.get("quaderno"):
        quaderno.registra(guida_chat.NOME, {"obiettivo": r.obiettivo, "sito": casa}, "Fatto dall'utente nella pagina.")
    return f"{_E_PASSATO[che]}\n{adesso}".strip()


async def _com_e_adesso(stato: dict, mano: int, pc: dict) -> str:
    """La pagina dopo, come la leggerebbe l'AI. Passato il controllo puo' dire che non fa entrare lo stesso."""
    adesso = await _ar()._esegui_schermo(stato, "pc_browser_elementi", {"mano": mano, "pc": pc["id"]})
    return lo_fa_jack.muro(stato, "pc_browser_elementi", adesso)


def _basta_cosi(stato: dict) -> str:
    """«Basta», «lascia stare»: non lo vuole piu'. Si finisce qui, senza cercare altrove e senza lasciare niente in sospeso."""
    stato["consegna_sospesa"] = {"basta": True}
    return FERMO_QUI


def _fermato(stato: dict) -> str:
    stato["schermo_fermato"] = True
    return "FERMATO: l'utente ti ha fermato sul PC. Non toccare piu' niente in questa risposta."


# ------------------------------------------------------------------ adesso non c'e' nessuno: si finisce qui, e «fatto» riparte
_DA_DIRE = {
    "robot": "Su **{}** c'è un controllo «non sono un robot», e quello lo può fare solo una persona.",
    "accesso": "Per andare avanti su **{}** devi entrare col tuo account. La password scrivila nella pagina: io non la vedo.",
    "codice": "Su **{}** serve il codice che ti è arrivato. Scrivilo nella pagina, non in chat: è una cosa tua.",
    "cookie": "**{}** non va avanti finché non scegli tu che cosa fare con i cookie.",
}
_ALTRO_DA_DIRE = "Su **{}** tocca a te: «{}»."   # un pagamento, un file: il titolo della scheda (guida.IN_CHAT)
_E_POI = "Ti ho lasciato la pagina aperta nel Browser. Quando hai fatto scrivimi «fatto», e vado avanti io da lì."
_E_POI_AL_PC = "Si fa dal computer: la pagina te l'ho lasciata aperta lì. Quando hai fatto scrivimi «fatto», e vado avanti io."
ASPETTO = "Va bene, la pagina resta aperta. Quando hai fatto scrivimi «fatto», e riparto da lì."
NELLA_PAGINA = "Nella pagina, non in chat: è una cosa tua, e io non la devo vedere. Quando hai fatto scrivimi «fatto», e riparto da lì."
FERMO_QUI = "FERMO QUI: adesso serve l'utente, e quello che deve fare glielo dice l'app. Non aggiungere altro."
_COSE_SEGRETE = ("accesso", "iscrizione", "cambio", "recupero", "codice", "riprova")


def lasciata(stato: dict, g: "guida.Guida", fine: "guida.Fine") -> bool:
    """Una guida (guida_chat) finita su una cosa che fa solo lui: scrive dal telefono, ha detto «non adesso», o in dieci minuti non c'era nessuno. La risposta la scrive l'app (da_dire), e «fatto» riparte da li'."""
    if (not g.fa_jack or fine.bene or fine.guai or g.avviso or g.altra_cosa or g.basta_cosi or not g.vista.casa or not g.ora or g.ora.mio
            or not (g.manca_lui or g.come in ("tardi", "chiudi") or g.smetti)):
        return False
    stato["consegna_sospesa"] = {"che": g.che_tocca(g.ora), "casa": g.vista.casa, "mano": g.mani.numero, "chiesto": _la_richiesta(stato), "rimandato": not g.manca_lui and g.come != "tardi", "guida": True}
    return True


def basta_li(stato: dict, casa: str) -> None:
    """Ha chiuso lui la guida su quel sito: in questa risposta la pagina non gliela si rimette davanti."""
    for che in _DA_DIRE:
        stato.setdefault("consegne", {})[che, casa] = VOLTE


async def sospendi(stato: dict, mani: "guida.Mani | None" = None, rimandato: bool = False, prima: str = "") -> str:
    """La risposta finisce qui, con le parole del codice (da_dire). La scheda del browser resta li' ad aspettarlo."""
    b = stato["bloccato"]
    stato["consegna_sospesa"] = {"che": b["che"], "casa": b["casa"], "mano": b["mano"], "chiesto": _la_richiesta(stato), "rimandato": rimandato, **({"prima": prima} if prima else {})}
    if mani:
        await mani.usa("fine", di_jack=True, tocca_a_lui=True)
    return FERMO_QUI


def _la_richiesta(stato: dict) -> str:
    return str(stato.get("richiesta_intera") or stato.get("chiesto") or stato.get("user_message") or "")[:4000]


def da_dire(stato: dict) -> str:
    """La fine della risposta, quando la pagina aspetta lui. "" = non aspetta nessuno."""
    from . import guida_chat
    s = stato.get("consegna_sospesa")
    if not s or s.get("detto"):
        return ""
    s["detto"] = True
    if not s.get("basta"):
        passi_chiave.resta(stato)
    lingua = guida_chat.quale_lingua(str(stato.get("chiesto") or ""), stato.get("prefs") or {})
    if s.get("basta"):
        return lingue.tr(lingua, guida.DICE["fermo"])
    si, no = lingue.tr(lingua, FATTO), lingue.tr(lingua, NON_ADESSO)
    s["pulsanti"], s["parola"] = [si, no], guida.la_parola(lingue.tr(lingua, ASPETTO))
    if s.get("rimandato"):
        return lingue.tr(lingua, ASPETTO)
    serve = lingue.tr(lingua, _DA_DIRE[s["che"]], s["casa"]) if s["che"] in _DA_DIRE else lingue.tr(lingua, _ALTRO_DA_DIRE, s["casa"], lingue.tr(lingua, guida.IN_CHAT[s["che"]][0]))
    testo = " ".join(x for x in (s.get("prima"), serve, lingue.tr(lingua, _E_POI_AL_PC if guida_chat._lontano(stato) else _E_POI)) if x)
    return testo if stato.get("vocale") else f"{testo}\n\n```scelta\n- {si}\n- {no}\n```"


def da_salvare(stato: dict) -> dict | None:
    """Quello che serve per ripartire, salvato insieme alla risposta: vale anche se intanto il server si riavvia."""
    s = stato.get("consegna_sospesa")
    if not s or not s.get("detto") or s.get("basta"):
        return None
    return {"tocca": {**{k: s[k] for k in ("che", "casa", "mano", "chiesto", "pulsanti", "parola", "guida") if k in s}, **({"chiave": c} if (c := passi_chiave.da_salvare(stato)) else {})}}


def _sospesa(history: list[dict]) -> dict | None:
    """L'ultima pagina lasciata aperta per lui. In mezzo ci puo' stare qualche domanda («ma devo pagare?»), non un altro lavoro."""
    risposte = 0
    for m in reversed(history or []):
        if m.get("role") == "user":
            detto = m.get("content")
            if risposte and not (isinstance(detto, str) and (len(detto.strip()) <= 30 or guida.e_una_domanda(detto))):
                return None
        elif m.get("role") == "assistant":
            s = (m.get("tappe") or {}).get("tocca") if isinstance(m.get("tappe"), dict) else None
            if isinstance(s, dict):
                return s if s.get("che") in guida.IN_CHAT and isinstance(s.get("chiesto"), str) and s["chiesto"].strip() and str(s.get("mano") or "").isdigit() else None
            risposte += 1
            if risposte > 3:
                return None
    return None


def dopo(history: list[dict], detto) -> tuple[str, dict | None]:
    """Quello che scrive dopo una risposta finita chiedendo a lui. («riparte», da dove) = l'ha fatto; («resta», …) = adesso no, o ci va adesso; («basta», …) = non lo vuole piu'; («segreto», …) = ha scritto in chat la password; ("", None) = parla d'altro."""
    if not isinstance(detto, str) or len(detto) > 160 or not (s := _sospesa(history)):
        return "", None
    si, no = [*(str(x) for x in s.get("pulsanti") or []), "", ""][:2]
    che = "fatto" if detto.strip() == si else "basta" if no and guida.lettere(detto) == guida.lettere(no) else guida.a_lui(detto) or (
        "fatto" if guida.E_PRONTO.match(guida.piano(detto)) or guida.l_ha_scritta(detto, (s.get("parola"), si)) else "")   # anche «continua», «vai avanti», e la parola che gli abbiamo chiesto nella sua lingua
    if che:
        return "riparte" if che == "fatto" else "basta" if guida.smette(detto) else "resta", s
    return ("segreto", s) if s["che"] in _COSE_SEGRETE and guida.un_segreto(detto) else ("", None)


def risposta_pronta(che: str, s: dict, rimaste: dict | None, lingua: str) -> dict:
    """«Resta», «basta» e «segreto» (dopo): la risposta la scrive il codice. La pagina, e le tappe ancora da fare, restano segnate: il «fatto» puo' arrivare anche piu' tardi. Dopo un «basta» no."""
    testo = lingue.tr(lingua, NELLA_PAGINA if che == "segreto" else guida.DICE["fermo"] if che == "basta" else ASPETTO)
    if che == "segreto":
        _ar()._evento("coperto", "1")   # nella chat la password non resta in vista, e non si salva (rotte_chat)
    _ar()._evento("testo", testo)
    return {"reply": testo, "passi": [], "fonti": [], "azioni": [], "rileggi": None, "tappe": {**(rimaste or {}), "tocca": s} if che != "basta" else None}


def da_qui(s: dict, detto: str) -> str:
    """Dopo la pagina, che l'app ha appena riletto: la richiesta di prima e' di nuovo quella di adesso, e si comincia da qui."""
    return (f"(Controllo automatico di Jack, non dell'utente) Questa richiesta l'avevi cominciata, e ti eri fermato su {s['casa']} perche' serviva l'utente ({_CHE_SERVE.get(s['che'], _CHE_SERVE['altro'])}). Adesso ti ha scritto «{guida.pulito(detto)[:80]}». "
            f"La pagina era aperta nel browser di Jack, mano {s['mano']}, e l'app l'ha appena letta, qui sopra: parti da quella e finisci quello che aveva chiesto, senza riaprire il sito da capo (solo se la pagina non c'e' piu') e senza raccontargli di questa pausa.")


# ------------------------------------------------------------------ l'AI glielo chiede a parole
_QUANDO_HAI_FATTO = (r"\b(?:dimmi|fammi sapere|scrivimi|avvisami|let me know|tell me)\b[^.!?\n]{0,30}\b(?:quando|appena|una volta|when|once)\b|\b(?:quando|appena|una volta che) (?:hai|avrai|sei|sarai) (?:fatto|finito|effettuato|completato|entrat\w|dentro|superato)\b")
_ASPETTA_IL_FATTO = re.compile(rf"(?i){_QUANDO_HAI_FATTO}")
_UN_ROBOT = re.compile(r"(?i)\brobot\b|captcha|\bverific(?:a|are|arti)\b[^.!?\n]{0,30}\b(?:uman\w+|persona)\b|\bhuman\b")
_GLIELO_CHIEDE = re.compile(r"(?i)\b(?:devi|dovresti|dovrai|puoi|potresti|occorre|bisogna|serve|servono|e['’]? necessario|è necessario|ti chiedo di|per favore|you (?:need|have) to|please)\b[^.!?\n]{0,70}\b(?:acced\w+|accesso|entrare|entra|login|log[ -]?in|sign in|password|autentic\w+|credenzial\w+|verific\w+|robot|captcha|human|cookies?)\b|"
                            r"\b(?:accedi|entra col|entra con|fai (?:il |l['’])?(?:login|accesso)|effettua (?:il |l['’])?(?:login|accesso)|inserisci (?:la (?:tua )?password|le (?:tue )?credenziali|email e password)|completa (?:la verifica|il controllo|il captcha)|spunta la casella)\b|"
                            rf"{_QUANDO_HAI_FATTO}|"
                            r"\bnon (?:posso|riesco a) (?:accedere|entrare|inserire|scrivere (?:la |le )?(?:password|credenziali)|risolvere|superare|completare)\b")


async def glielo_chiede(stato: dict, testo) -> tuple[tuple[str, dict], str] | None:
    """La risposta che l'AI sta per dare chiede all'utente di entrare, o di fare il controllo, e quella pagina e' ancora li': si fa adesso, e il lavoro va avanti. Torna la pagina da rileggere e che cosa dire
    all'AI; None = la risposta va bene cosi'."""
    b = stato.get("bloccato")
    if not b or not isinstance(testo, str) or not _GLIELO_CHIEDE.search(testo[-1500:]):
        return None
    if not b["che"] and b.get("cookie") and _DEI_COOKIE.search(testo[-1500:]):
        b["che"] = "cookie"
    if not b["che"]:   # una pagina che si legge anche senza entrare: se voleva solo sapere una cosa gliel'ha gia' detta, e di quello che c'e' dietro l'accesso parla la risposta
        if not b["si_entra"] or _UN_ROBOT.search(testo[-1500:]) or lo_fa_jack._cerca_e_basta(stato):
            return None
        b["che"] = "accesso"
    if not _si_puo(stato, b["pc"], b["modo"]) or not _tocca_a_lui(stato, b["che"], b["casa"]):
        return None
    _ar()._evento("reset")   # quello che aveva scritto non e' la risposta: la risposta viene dopo
    return ("pc_browser_elementi", {"mano": b["mano"]}), f"(Controllo automatico di Jack, non dell'utente) {await consegna(stato, leggi=False)}"


def resta_in_attesa(stato: dict, testo) -> None:
    """La risposta e' finita con parole dell'AI, e dice «quando hai fatto dimmelo»: un «fatto» scritto dopo riparte lo stesso da quella pagina."""
    if stato.get("consegna_sospesa") or stato.get("schermo_fermato") or not isinstance(testo, str) or not _ASPETTA_IL_FATTO.search(testo[-600:]) or not stato.get("conv_id"):
        return
    dove, chi = stato.get("browser_dove") or {}, stato.get("elenco_davanti") or ("", "", "")
    mano = str(chi[2]) if chi[0] == "browser" and str(chi[2]).isdigit() else next(iter(dove), "")
    if str(mano).isdigit() and (casa := lo_fa_jack._casa(dove.get(str(mano)) or dove.get(int(mano)) or "")) and not _IN_PROVA.match(casa):
        b = stato.get("bloccato") or {}
        stato["consegna_sospesa"] = {"che": b.get("casa") == casa and b.get("che") or "altro", "casa": casa, "mano": int(mano), "chiesto": _la_richiesta(stato), "detto": True}
