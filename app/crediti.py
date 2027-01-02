"""Crediti di Jack: quanto si puo' usare, piano per piano.

Come funziona (pensato per non perdere mai soldi, anche se qualcuno usa tutto):
- 1 credito = un messaggio semplice coi modelli gratuiti. Le risposte di Claude costano quanto
  costano davvero, qualunque modello sia: 1 credito ogni 0,001 $ di spesa (letta dalla risposta di Anthropic), piu' quello del messaggio.
- Due barre, che valgono insieme:
  * le ORE (nel codice «batteria»): il primo messaggio apre le ore del piano (sei con Plus, quattro con Pro; con Max non
    fermano), e quando finiscono si riparte da zero, tutto insieme;
  * la SETTIMANA: riparte ogni lunedi' a mezzanotte (ora italiana), come i video.
- IL CREDITO (campo «extra», 400 unita' = 1 €) si compra in euro, non scade e NON si consuma da solo: dal 23/12/2026
  si spende soltanto per un lavoro col suo prezzo visto prima (credito.py). Lo puo' avere chiunque, anche con Gratis.
- FINITO IL LIMITE CI SI FERMA, con qualunque piano e qualunque limite sia, finche' non riparte (23/12/2026, Lorenzo: «devo
  aspettare che mi si resetti, non passo alla versione gratuita»). La risposta gia' cominciata arriva in fondo (MARGINE), i
  lavori lunghi si mettono in pausa e riprendono da soli (lavori.py), e a un messaggio Jack puo' rispondere da se' appena
  riparte (riparte.py). Prima chi aveva un piano continuava con le riserve gratuite.
- Non contano i saluti e i «grazie» (fino a SALUTI_AL_GIORNO) e il primo «Rigenera» di ogni risposta.
- RICARICA AUTOMATICA (scelte dell'utente in «_ricarica»): quando il credito scende sotto la soglia, pagamenti.py ne
  aggiunge con la carta salvata, mai oltre il tetto del mese. Qui si decide solo QUANDO servirebbe (serve_ricarica).
- Gratis non usa mai Claude: i suoi crediti sono solo messaggi coi modelli gratuiti, che non costano niente.
- Le foto hanno i loro contatori (piani.FOTO): non consumano crediti.
- AVVISI come quelli di Claude (vedi `avvisi`): batteria quasi vuota o che finira' prima di ricaricarsi, settimana
  che a questo ritmo finisce prima di lunedi', chat diventata lunga. Ognuno una volta sola, non a ogni messaggio.
- Si tiene conto di COSA consuma (messaggi, Claude in chat, Jack Code, lavori in sottofondo), per la pagina Piano.

I conti dei piani (caso peggiore, tutto usato ogni settimana) sono in MOTORI_AI.md.
"""
from __future__ import annotations

import asyncio
import contextvars
import math
import os
import time
from datetime import datetime, timedelta

from . import piani, preferenze

ORE_BATTERIA = 6
# Gratis (23/12/2026, deciso con Lorenzo; il 21/12 era 300 al giorno e 1.000 a settimana): fino a 50 messaggi al giorno,
# che ripartono a mezzanotte. I primi SOGLIA_RISERVE_GRATIS del giorno col modello principale; dopo si continua, ma
# rispondono prima le riserve (ai_router: risparmia OpenRouter), cosi' le risposte gratuite, in comune per tutto Jack,
# restano a chi ne ha usate poche. Conta solo il giorno: la batteria e' piu' grande (niente blocchi di poche ore) e la
# settimana e' sette giorni pieni, quindi non ferma mai prima (conta_settimana).
TETTO_GIORNO_GRATIS = int(os.environ.get("TETTO_GIORNO_GRATIS", "50") or 50)
CREDITI = {
    "gratis": {"batteria": max(300, TETTO_GIORNO_GRATIS), "settimana": min(7 * TETTO_GIORNO_GRATIS, 1000),
               "giorno": TETTO_GIORNO_GRATIS},
    # Dal 27/12/2026 (deciso con Lorenzo; prima 1.500, 5.500 e 10.000, tutti ogni 6 ore): le ore cambiano col piano, e ogni volta si
    # puo' usare un quinto della settimana. Con Max non fermano mai («ore»: 0): conta solo la settimana.
    "plus": {"batteria": 360, "settimana": 1800, "ore": 6},
    # Il Gratis a gradini (gratis.py, 31/12/2026, deciso con Lorenzo), quando chi gestisce Jack lo accende: l'AI a pagamento anche a chi
    # non paga, con un massimo al mese per tutti insieme. Per le persone resta «Gratis». «extra»: quanto si aggiunge alla settimana
    # quando nel barattolo c'e' qualcosa (_tetto_settimana).
    "gratis_gradini": {"batteria": 25, "settimana": 75, "ore": 6, "extra": 75},
    # La prova di Plus finche' gli abbonamenti non sono aperti (30/12/2026, deciso con Lorenzo): le funzioni di Plus con l'uso di Gratis.
    # Usa le stesse AI gratuite di tutti, e con 1.800 messaggi a settimana ognuno ne prendeva cinque volte tanto. Quando si vende davvero
    # (pagamenti.vendita_aperta) torna da sola l'uso di Plus. Per le persone resta «Plus».
    "plus_prova": {"batteria": max(300, TETTO_GIORNO_GRATIS), "settimana": min(7 * TETTO_GIORNO_GRATIS, 1000), "giorno": TETTO_GIORNO_GRATIS},
    "pro": {"batteria": 1700, "settimana": 8500, "ore": 4},
    "max": {"batteria": 17000, "settimana": 17000, "ore": 0},
    # Jack Team, posto potenziato (team_pagamenti.potenziato): 2,5 volte Plus, tutto suo, non tocca la scorta
    # del Team. Non e' un piano da scegliere: per le persone resta «Plus» (piani.py). Costa circa mezzo Pro e ne ha circa meta'
    # dell'uso, con gli stessi modelli (col_medio, puo_il_piu_forte).
    "plus_potenziato": {"batteria": 900, "settimana": 4500, "ore": 6},
    # Chi ha Jack dalla scorta del Team (26/12/2026, deciso con Lorenzo): l'uso di Plus senza il limite delle ore. La spesa la ferma gia' la
    # scorta (team_pagamenti.MONTE), che non cambia. Anche questo per le persone resta «Plus».
    "plus_team": {"batteria": 1800, "settimana": 1800, "ore": 0},
}
# Il modello piu' forte costa il doppio dell'altro: con Plus queste risposte a settimana, con Max fino a questa parte della settimana.
FORTI_CON_PLUS = 2
FORTI_CON_MAX = 0.5
# Gratis: oltre questi messaggi del giorno si risponde prima con le riserve (vedi sopra e prenota_messaggio).
SOGLIA_RISERVE_GRATIS = int(os.environ.get("SOGLIA_RISERVE_GRATIS", "20") or 20)
# Cosa legge chi ha Gratis quando il limite si avvicina o finisce: in percentuale, come l'orbita accanto al nome (uso.js), mai
# quanti messaggi. Le traduce la pagina, come le sue scritte: scripts/estrai_frasi.py le prende da qui, coi {} al posto dei numeri.
FRASI_GRATIS = {
    "riserve": "Oggi hai superato il {}% del tuo uso: puoi continuare, ma da qui le risposte sono un po' più semplici. "
               "Con Plus restano sempre al meglio, e c'è il ragionamento più profondo di Jack.",
    "restano": "Uso di oggi: {}%. Riparte a mezzanotte.",
    "finiti": "Hai finito l'uso di oggi: riparte a mezzanotte. "
              "Con Plus hai molto più uso, e c'è il ragionamento più profondo di Jack.",
    # Finche' Plus non si puo' comprare non lo si propone (30/12/2026).
    "riserve_e_basta": "Oggi hai superato il {}% del tuo uso: puoi continuare, ma da qui le risposte sono un po' più semplici.",
    "finiti_e_basta": "Hai finito l'uso di oggi: riparte a mezzanotte.",
}
# Gli altri limiti, a parole: li dicono la voce e le parti di Jack senza la scheda del limite (static/limite.js).
FRASI_FINITI = {
    "ore": "Hai finito l'uso di queste ore: riparte alle {}.",
    "settimana": "Hai finito l'uso di questa settimana: riparte lunedì.",
}
SALUTI_AL_GIORNO = 20      # «ciao», «grazie»: non contano nell'uso, ma nemmeno all'infinito
RIGENERATE_RICORDATE = 60  # le risposte di cui il primo «Rigenera» e' gia' stato regalato
# Una risposta cominciata prima che il limite finisse arriva in fondo con lo stesso cervello: puo' passare il limite al massimo di
# questa parte delle ore del piano, che si ritrova gia' usata quando riparte. Oltre, la finiscono i modelli gratuiti.
MARGINE = 0.15


def _frase_gratis(quale: str) -> str:
    """«riserve» o «finiti»: con la proposta di Plus solo se Plus si puo' prendere davvero."""
    from . import play_store
    return FRASI_GRATIS[quale if _si_vende() and not play_store.qui() else f"{quale}_e_basta"]


def _si_vende() -> bool:
    from . import pagamenti  # qui dentro: pagamenti usa crediti
    return pagamenti.vendita_aperta()


def avviso_riserve() -> str:
    return _frase_gratis("riserve").format(round(100 * SOGLIA_RISERVE_GRATIS / TETTO_GIORNO_GRATIS))


# Crediti extra a cifra libera, in euro interi IVA inclusa: piu' se ne prendono, piu' crediti per euro. I
# pacchetti sono la stessa regola gia' pronta. Guadagno ~44% o piu' anche se finiscono tutti in Claude
# (a 480 per euro: 0,48 $ di Claude per ogni euro, che senza IVA e commissioni vale ~0,87 $). MOTORI_AI.md.
EXTRA_EURO_MIN, EXTRA_EURO_MAX = 5, 200
FASCE_EXTRA = ((25, 480), (10, 450), (5, 400))  # (da quanti euro, crediti per euro), dalla piu' alta


def conta_settimana(regola: dict) -> bool:
    """Il limite della settimana puo' fermare qualcuno? No se e' grande quanto sette giorni pieni: allora basta quello del
    giorno, e chi ha Gratis non si vede davanti due numeri per la stessa cosa."""
    return not regola.get("giorno") or regola["settimana"] < 7 * regola["giorno"]


def conta_ore(regola: dict) -> bool:
    """La batteria di poche ore puo' fermare qualcuno? No con Max, e se e' grande almeno quanto il giorno intero (Gratis)."""
    if regola.get("ore") == 0:
        return False
    return not regola.get("giorno") or regola["batteria"] < regola["giorno"]


def _tetto_settimana(regola: dict) -> int:
    """L'uso della settimana di un piano. Col Gratis a gradini si aggiungono gli extra, finche' il barattolo e' aperto."""
    if regola.get("extra"):
        from . import gratis  # qui dentro: gratis usa crediti
        if gratis.extra_aperti():
            return regola["settimana"] + regola["extra"]
    return regola["settimana"]


def _secondi(regola: dict) -> int:
    """Quanto durano le ore di un piano. Con Max si contano lo stesso, senza fermare: servono a chi poi scende di piano."""
    return (regola.get("ore") or ORE_BATTERIA) * 3600


def _una_volta(regola: dict) -> int:
    """Quanto si puo' usare in una volta: le ore del piano, o con Max (che non le ha) un quinto della settimana."""
    return regola["settimana"] // 5 if regola.get("ore") == 0 else regola["batteria"]


def crediti_per_euro(euro: int) -> int:
    for da, per_euro in FASCE_EXTRA:
        if euro >= da:
            return euro * per_euro
    return 0


def euro_valido(euro) -> bool:
    """Una cifra che si puo' comprare: euro interi (mai True/False o testo), tra il minimo e il massimo."""
    return isinstance(euro, int) and not isinstance(euro, bool) and EXTRA_EURO_MIN <= euro <= EXTRA_EURO_MAX


def cifra_giusta(centesimi, quanti) -> bool:
    """Un pagamento torna? Euro interi nei limiti e non piu' crediti di quanti ne darebbe la fascia piu' alta
    (cosi' un pagamento iniziato poco prima di un cambio di fasce non si perde)."""
    if not isinstance(centesimi, int) or isinstance(centesimi, bool) or centesimi % 100:
        return False
    euro = centesimi // 100
    return euro_valido(euro) and isinstance(quanti, int) and 1 <= quanti <= euro * FASCE_EXTRA[0][1]


PACCHETTI = [{"euro": e, "crediti": crediti_per_euro(e), "prezzo": f"{e} €", "centesimi": e * 100} for e in (5, 10, 25)]
CREDITI_PER_DOLLARO = 1000

# Ricarica automatica: le scelte dell'utente (salvate in «_ricarica») e i loro limiti.
_RICARICA = "_ricarica"
RICARICA_PREDEFINITA = {"attiva": False, "euro": 10, "soglia": 800, "tetto": 30}
SOGLIA_MIN, SOGLIA_MAX = 100, 20000   # unita' di credito sotto cui si ricarica (800 = 2 €)
TETTO_MAX = 1000                      # euro al mese, al massimo
_DA_DIRE = "_da_dire"                 # avvisi dei pagamenti da dire in chat alla prossima risposta
# Chi compra davvero (pagamenti.py la imposta all'avvio): funzione(username) che fa partire la ricarica in sottofondo.
ricarica_automatica = None
_CHIAVE = "_crediti"

# Chi sta usando Jack in questo momento (lo imposta ai_router.chat_completion). Serve a Claude per sapere
# se puo' rispondere e a chi togliere i crediti, senza rileggere i dati a ogni passo.
_UTENTE: contextvars.ContextVar[dict | None] = contextvars.ContextVar("crediti_utente", default=None)
# Da dove arriva il lavoro: "chat", "code" (Jack Code) o "lavoro" (in sottofondo, attivita' programmate). Lo
# impostano main e lavori prima di chiamare Jack; serve solo a dire cosa consuma di piu'.
TIPO: contextvars.ContextVar[str] = contextvars.ContextVar("crediti_tipo", default="chat")
VOCI = {
    "messaggi": "Messaggi in chat",
    "claude": "Risposte col ragionamento profondo",
    "code": "Jack Code",
    "lavoro": "Lavori in sottofondo e attività programmate",
    "squadra": "Squadra di Jack",
    "foto": "Foto top",
}
GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
CHAT_LUNGA_CARATTERI = 40_000   # a questo punto Jack ricorda gia' l'inizio con un riassunto (riassunto_chat.py)
CHAT_LUNGA_MESSAGGI = 40


class Esauriti(Exception):
    """L'uso del piano e' finito: il messaggio dice quando riparte. quale: «ore», «giorno» o «settimana» (vuoto se ne resta, ma
    meno di quanto serve); riparte: quando si puo' scrivere di nuovo (secondi)."""

    def __init__(self, testo: str = "", quale: str = "", riparte: float = 0):
        super().__init__(testo)
        self.quale, self.riparte = quale, float(riparte or 0)

    def per_la_pagina(self) -> dict:
        """Quello che serve alla pagina per dirlo a modo suo (static/limite.js), nella lingua e col fuso di chi guarda."""
        return {"error": str(self), "crediti_finiti": True, "quale": self.quale, "riparte_ts": int(math.ceil(self.riparte))}


def _ora() -> float:
    return time.time()


def _adesso() -> datetime:
    return datetime.fromtimestamp(_ora(), piani._fuso())


def _settimana() -> str:
    anno, numero, _ = _adesso().isocalendar()
    return f"{anno}-W{numero:02d}"


def _inizio_settimana() -> datetime:
    adesso = _adesso()
    return (adesso - timedelta(days=adesso.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)


def _oggi() -> str:
    """Il giorno in Italia (il tetto del giorno riparte a mezzanotte, come foto e allegati)."""
    return _adesso().strftime("%Y-%m-%d")


def _lunedi_prossimo() -> datetime:
    return _inizio_settimana() + timedelta(days=7)


def _mezzanotte() -> datetime:
    """Quando ripartono i limiti del giorno: la prossima mezzanotte in Italia."""
    return (_adesso() + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)


def _piano(username: str) -> str:
    """Il piano per i conti dei crediti: quello della persona, o per chi ha Jack dal Team «plus_team» (la scorta in comune) e
    «plus_potenziato» (il posto potenziato); per chi sta provando Plus prima che si venda, «plus_prova»."""
    piano = piani.piano_di(username)
    if piano == "plus" and piani._piano_proprio(username) == "gratis":
        from . import team_pagamenti  # qui dentro: team_pagamenti usa crediti
        if team_pagamenti.potenziato(username):
            return "plus_potenziato"
        if team_pagamenti.dal_monte(username):
            return "plus_team"
    elif piano == piani.PIANO_PROVA and not _si_vende() and piani.nella_prova(username):
        return "plus_prova"
    if piano == "gratis":
        from . import gratis  # qui dentro: gratis usa crediti
        if gratis.acceso():
            return "gratis_gradini"
    return piano


def del_gratis(piano: str) -> bool:
    """E' uno dei due Gratis (quello di sempre o quello a gradini)?"""
    return piano in ("gratis", "gratis_gradini")


def regola_del_gratis() -> dict:
    """I limiti di Gratis come sono adesso, per chi li deve raccontare (pagina Piano, assistenza, Termini, Jack)."""
    from . import gratis
    return CREDITI["gratis_gradini" if gratis.acceso() else "gratis"]


def _voce(tipo: str, claude: bool) -> str:
    return tipo if tipo in ("code", "lavoro", "squadra") else ("claude" if claude else "messaggi")


# I conti di un piano, e il limite con cui si passano da un piano all'altro (il giorno ce l'ha solo Gratis: vale la settimana).
_CONTI = (("batteria_usata", "batteria"), ("settimana_usati", "settimana"), ("giorno_usati", "settimana"))


def _titolo(dati: dict) -> str:
    """Chi paga il piano di questa persona: il suo abbonamento (col suo numero), il Team, o nessuno (prova, regalo)."""
    ab = dati.get("_abbonamento")
    if piani.piano_abbonamento(ab):
        return str(ab.get("id") or "abbonamento")
    return "team" if dati.get("_team") else ""


def _passa_di_piano(s: dict, piano: str, titolo: str) -> None:
    """Il piano e' cambiato: i conti passano a quello nuovo.
    - Scendendo (fine della prova, disdetta) l'uso resta nella stessa PERCENTUALE, non negli stessi numeri: se no chi aveva
      usato mezzo Plus si ritrovava Gratis pieno, bloccato fino a lunedi'.
    - Salendo restano i numeri: chi sale ha davvero piu' spazio. Ma scendere e risalire non e' un modo per ricominciare:
      quello che scendendo e' sparito dai conti («in_meno») torna, fino alla percentuale che si era gia' usata. Prima un posto
      potenziato tolto e ridato, o un abbonamento chiuso col recesso e rifatto, facevano ripartire i limiti ogni volta.
    - Chi dopo la prova si abbona, o passa a un abbonamento nuovo, ricomincia coi numeri che ha: ha appena pagato. Non se
      questa settimana si e' fatto ridare i soldi di quello di prima (segna_reso)."""
    prima, regola = s["piano"], CREDITI[piano]
    alto = s.pop("alto", None) or {"piano": prima, "titolo": s.get("titolo") or "", "in_meno": {}}
    sale = regola["settimana"] > CREDITI[prima]["settimana"]
    if sale and titolo and titolo != alto["titolo"] and s.get("reso") != _settimana():
        return
    cima, in_meno = CREDITI[alto["piano"]], {}
    for campo, limite in _CONTI:
        usati = float(s.get(campo) or 0)
        davvero = usati + float(alto["in_meno"].get(campo) or 0)
        nuovi = max(usati * min(1, regola[limite] / CREDITI[prima][limite]), davvero * min(1, regola[limite] / cima[limite]))
        if campo == "batteria_usata" and "plus_team" in (prima, piano):
            # Con la scorta del Team le ore non contano. Entrando si segna quanto si era usato in queste ore; uscendo lo si ritrova, se no
            # il giro le ricaricherebbe. E chi sale (il posto potenziato, appena pagato) ne trova libera meta', non un blocco.
            if piano == "plus_team":
                s["ore_prima"] = [davvero, s.get("batteria_fine")]
            else:
                quante, fine = s.pop("ore_prima", None) or (0, None)
                nuovi = max(min(nuovi, regola[limite] / 2) if sale else nuovi, quante if fine == s.get("batteria_fine") else 0)
        s[campo] = nuovi if campo == "batteria_usata" else int(math.ceil(nuovi - 1e-6))
        if davvero - s[campo] > 0:
            in_meno[campo] = davvero - s[campo]
    if in_meno:
        s["alto"] = {"piano": alto["piano"] if cima["settimana"] >= regola["settimana"] else piano,
                     "titolo": alto["titolo"] if sale else s.get("titolo") or "", "in_meno": in_meno}


def _cambia_titolo(s: dict, piano: str, titolo: str) -> None:
    """Il piano adesso lo paga qualcun altro (il Team, un abbonamento, nessuno). Chi torna a uno che aveva gia' lo ritrova almeno alla
    percentuale a cui l'aveva lasciato: se no uscire dal Team coi crediti finiti, abbonarsi, recedere e rientrare li ricaricava."""
    lasciati = {**(s.get("lasciati") or {}),
                s["titolo"]: {campo: float(s.get(campo) or 0) / CREDITI[s["piano"]][limite] for campo, limite in _CONTI}}
    if titolo not in ("", "team", *lasciati) and s["piano"] != "gratis" and s.get("reso") != _settimana():
        # Un abbonamento nuovo, pagato: riparte come chi era passato da Gratis. Chi aveva finito la settimana del Team e se ne comprava
        # uno uguale, se no, restava fermo fino a lunedi' anche con quello.
        _passa_di_piano(s, "gratis", "")
        s.update(piano="gratis", titolo="")
    if s["piano"] != piano:
        _passa_di_piano(s, piano, titolo)
    suo = lasciati.pop(titolo, {})
    for campo, limite in _CONTI:
        almeno = suo.get(campo, 0) * CREDITI[piano][limite]
        if almeno > float(s.get(campo) or 0):
            s[campo] = almeno if campo == "batteria_usata" else int(math.ceil(almeno - 1e-6))
    s["lasciati"] = dict(list(lasciati.items())[-6:])


def _conto_nuovo(s: dict, campo: str) -> None:
    """Le ore, il giorno o la settimana sono ripartiti: quello che si era usato prima col piano piu' alto non conta piu'."""
    if s.get("lasciati"):
        lasciati = {chi: {k: v for k, v in quote.items() if k != campo} for chi, quote in s["lasciati"].items()}
        s["lasciati"] = {chi: quote for chi, quote in lasciati.items() if any(quote.values())}
        if not s["lasciati"]:
            del s["lasciati"]
    alto = s.get("alto")
    if alto and campo in alto["in_meno"]:
        in_meno = {k: v for k, v in alto["in_meno"].items() if k != campo}
        if in_meno:
            s["alto"] = {**alto, "in_meno": in_meno}
        else:
            del s["alto"]


def segna_reso(dati: dict) -> None:
    """Abbonamento rimborsato (recesso, contestazione), sui dati gia' aperti: chi si riabbona nella stessa settimana ritrova l'uso
    che aveva, non limiti nuovi (_passa_di_piano). Chi torna nel Team o a Gratis anche (_cambia_titolo)."""
    dati[_CHIAVE] = {**(dati.get(_CHIAVE) or {}), "reso": _settimana()}


def _stato(dati: dict, piano: str) -> dict:
    """Stato aggiornato ad adesso: la batteria si e' ricaricata per il tempo passato, la settimana e' nuova?"""
    regola = CREDITI[piano]
    s = dict(dati.get(_CHIAVE) or {})
    adesso = _ora()
    titolo = _titolo(dati)
    if s.get("piano") in CREDITI and s.get("titolo", titolo) != titolo:
        _cambia_titolo(s, piano, titolo)
    elif s.get("piano") in CREDITI and s["piano"] != piano:
        _passa_di_piano(s, piano, titolo)
    s.update(piano=piano, titolo=titolo)
    _ore(s, regola, adesso)
    if s.get("settimana") != _settimana():
        # Lo sforamento (una risposta gia' partita che costava piu' dei crediti rimasti) passa alla settimana nuova:
        # prima il lunedi' spariva, e ogni settimana si poteva andare oltre il tetto di una risposta grossa.
        sforato = max(0, int(s.get("settimana_usati") or 0) - regola["settimana"] - regola.get("extra", 0)) if s.get("settimana") else 0
        s.update(settimana=_settimana(), settimana_usati=sforato, per_tipo={}, avviso_settimana=0, forti=[0, 0])
        _conto_nuovo(s, "settimana_usati")
    if s.get("giorno") != _oggi():
        s.update(giorno=_oggi(), giorno_usati=0, saluti=0)
        _conto_nuovo(s, "giorno_usati")
    s["extra"] = max(0, int(s.get("extra") or 0))
    s["per_tipo"] = dict(s.get("per_tipo") or {})
    s["ultimi"] = [x for x in (s.get("ultimi") or []) if adesso - x[0] <= 3600][-60:]  # per il ritmo dell'ultima ora
    return s


def _ore(s: dict, regola: dict, adesso: float) -> None:
    """Le ore cominciano col primo messaggio e ripartono da zero tutte insieme, come la settimana. Fino al 23/12/2026 si
    ricaricavano un po' alla volta: finito il limite si scriveva un messaggio al minuto, ne' fermi ne' liberi. Quello che e'
    andato oltre (una risposta gia' cominciata) passa alle ore dopo."""
    usata = float(s.get("batteria_usata") or 0)
    fine = float(s.get("batteria_fine") or 0)
    if usata > 0 and not fine:  # i conti di prima del 23/12/2026: l'ultima volta che erano stati aggiornati
        fine = float(s.pop("batteria_ora", 0) or adesso) + _secondi(regola)
    fine = min(fine, adesso + _secondi(regola))   # e' passato a un piano con le ore piu' corte
    finite = usata <= 0 or fine <= adesso
    while usata > 0 and fine <= adesso:
        usata, fine = max(0.0, usata - regola["batteria"]), fine + _secondi(regola)
    s.pop("batteria_ora", None)
    s.update(batteria_usata=usata, batteria_fine=fine if usata > 0 else 0)
    if finite:
        _conto_nuovo(s, "batteria_usata")


def in_piu(s: dict) -> int:
    """L'uso comprato con «Continua subito» (credito.continua) che resta: non scade, e si usa solo quando quello del piano e' finito."""
    return max(0, int(s.get("in_piu") or 0))


def _del_team(s: dict) -> dict:
    """I conti di chi usa la scorta del Team, senza l'uso che si e' comprato da se': una risposta la paga l'una o l'altro, mai tutti e due."""
    return {**s, "in_piu": 0}


def _margini(s: dict, piano: str) -> float:
    del_piano, comprato = _margini_piano(s, piano), in_piu(s)
    return max(0, del_piano) + comprato if comprato else del_piano


def _margini_piano(s: dict, piano: str) -> float:
    """Quanto resta nel limite piu' stretto: sotto zero se una risposta gia' cominciata e' andata oltre."""
    regola = CREDITI[piano]
    limiti = [] if regola.get("ore") == 0 else [regola["batteria"] - s["batteria_usata"]]
    if conta_settimana(regola):
        limiti.append(_tetto_settimana(regola) - s["settimana_usati"])
    if regola.get("giorno"):
        limiti.append(regola["giorno"] - int(s.get("giorno_usati") or 0))
    return min(limiti)


def _disponibili_piano(s: dict, piano: str) -> int:
    return max(0, math.floor(_margini(s, piano)))


def _togli(s: dict, piano: str, quanti: int, voce: str = "messaggi", dal_team: bool = False) -> None:
    """Dalle barre del piano. Una risposta gia' partita puo' portarle un po' sotto lo zero: si ricaricano dopo.
    dal_team: la paga la scorta del Team, e l'uso comprato dalla persona non si tocca."""
    s["per_tipo"][voce] = int(s["per_tipo"].get(voce) or 0) + quanti
    if comprato := 0 if dal_team else in_piu(s):  # prima quello che resta del piano, poi l'uso in piu'; oltre, di nuovo dal piano (si conta dopo)
        presi = min(comprato, max(0, quanti - max(0, math.floor(_margini_piano(s, piano)))))
        s["in_piu"] = comprato - presi
        quanti -= presi
        if not quanti:
            return
    s["ultimi"].append([_ora(), quanti])
    if not s.get("batteria_fine"):
        s["batteria_fine"] = _ora() + _secondi(CREDITI[piano])
    s["batteria_usata"] += quanti
    s["settimana_usati"] = int(s["settimana_usati"]) + quanti
    s["giorno_usati"] = int(s.get("giorno_usati") or 0) + quanti


def _puo(s: dict, piano: str) -> bool:
    return _disponibili_piano(s, piano) >= 1


def _puo_finire(s: dict, piano: str) -> bool:
    """La risposta gia' cominciata va avanti anche a limite appena finito, entro il MARGINE."""
    return _margini(s, piano) > -MARGINE * _una_volta(CREDITI[piano])


def _in_fondo(s: dict, piano: str, tipo: str) -> int:
    """Quanto puo' ancora costare quello che e' gia' cominciato. Un passo di un lavoro lungo ha piu' spazio: se non ci stesse lo
    farebbero i modelli gratuiti, e invece il lavoro si mette in pausa subito dopo (lavori.py). Quello che va oltre si conta dopo."""
    if not _puo_finire(s, piano):
        return 0
    return max(0, math.floor(_margini(s, piano) + (1 if tipo == "lavoro" else MARGINE) * _una_volta(CREDITI[piano])))


def _fermo(s: dict, piano: str) -> tuple[str, float] | None:
    """Il limite che ferma Jack adesso: nessuno, finche' c'e' uso in piu'."""
    return None if in_piu(s) else _limite_finito(s, piano)


def _limite_finito(s: dict, piano: str) -> tuple[str, float] | None:
    """Quale limite e' finito e quando si puo' scrivere di nuovo; None se ne resta. Se ne e' finito piu' d'uno, l'ultimo a ripartire."""
    regola, finiti = CREDITI[piano], []
    if conta_settimana(regola) and _tetto_settimana(regola) - s["settimana_usati"] < 1:
        finiti.append(("settimana", _lunedi_prossimo().timestamp()))
    if regola.get("giorno") and regola["giorno"] - int(s.get("giorno_usati") or 0) < 1:
        finiti.append(("giorno", _mezzanotte().timestamp()))
    if regola.get("ore") != 0 and regola["batteria"] - s["batteria_usata"] < 1:
        usata, fine = s["batteria_usata"] - regola["batteria"], s["batteria_fine"]
        while regola["batteria"] - usata < 1:  # andata cosi' oltre che anche le ore dopo nascono finite
            usata, fine = usata - regola["batteria"], fine + _secondi(regola)
        finiti.append(("ore", fine))
    return max(finiti, key=lambda f: f[1]) if finiti else None


def _quando(ts: float) -> str:
    """«alle 18:40», «domani alle 09:10», «a mezzanotte», «lunedì»."""
    momento = datetime.fromtimestamp(ts, piani._fuso())
    tra = (momento.date() - datetime.fromtimestamp(_ora(), piani._fuso()).date()).days
    ora = momento.strftime("%H:%M")
    if tra > 1:
        return ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")[momento.weekday()]
    return "a mezzanotte" if tra == 1 and ora == "00:00" else f"domani alle {ora}" if tra == 1 else f"alle {ora}"


def _messaggio_finiti(quale: str, riparte: float) -> str:
    """A parole, per la voce e per chi non ha la scheda del limite (static/limite.js)."""
    if quale == "giorno":  # solo Gratis, e la prova finche' non si vende
        return _frase_gratis("finiti")
    return FRASI_FINITI[quale].format(datetime.fromtimestamp(riparte, piani._fuso()).strftime("%H:%M"))


# ---------------------------------------------------------------- ricarica automatica (quando servirebbe)

def _mese() -> str:
    return _adesso().strftime("%Y-%m")


def ricarica(dati: dict) -> dict:
    """Le scelte della ricarica automatica, aggiornate ad adesso (mese nuovo: la spesa del mese riparte da zero)."""
    r = {**RICARICA_PREDEFINITA, **(dati.get(_RICARICA) or {})}
    if r.get("mese") != _mese():
        r.update(mese=_mese(), speso=0, avviso_tetto=False)
    return r


def ricarica_possibile(r: dict, ora: float) -> bool:
    """Accesa, nessuna in corso (una alla volta; dopo 10 minuti si considera persa), non subito dopo un'altra
    e dentro il tetto del mese."""
    if not r.get("attiva"):
        return False
    if ora - float(r.get("in_corso") or 0) < 600 or ora - float(r.get("ultima_ts") or 0) < 60:
        return False
    in_attesa = int(r.get("in_attesa") or 0) if r.get("pi") else 0
    if in_attesa and ora - float(r.get("pi_ts") or 0) < 8 * 86400:
        return False  # un addebito (es. SEPA) aspetta ancora la banca: una alla volta
    return int(r.get("speso") or 0) + in_attesa + int(r["euro"]) * 100 <= int(r["tetto"]) * 100


def serve_ricarica(dati: dict, s: dict) -> bool:
    """Dopo aver speso del credito (credito.py): e' sceso sotto la soglia, e la ricarica automatica puo' partire?"""
    if not (dati.get(_RICARICA) or {}).get("attiva"):
        return False
    r = ricarica(dati)
    return s["extra"] < int(r["soglia"]) and ricarica_possibile(r, _ora())


def da_dire(dati: dict, testo: str, tipo: str = "pagamenti") -> None:
    """Un avviso dei pagamenti da dire in chat sotto la prossima risposta (al massimo gli ultimi 5)."""
    dati[_DA_DIRE] = (list(dati.get(_DA_DIRE) or []) + [{"tipo": tipo, "testo": testo}])[-5:]


# ---------------------------------------------------------------- uso dalla chat

def _regalato(s: dict, regalo: str) -> bool:
    """Questo messaggio non conta? regalo: «saluto», o «rigenera:chat:posizione» (solo la prima volta di ogni risposta)."""
    if regalo == "saluto":
        if int(s.get("saluti") or 0) >= SALUTI_AL_GIORNO:
            return False
        s["saluti"] = int(s.get("saluti") or 0) + 1
        return True
    if not regalo or regalo in (s.get("rigenerate") or []):
        return False
    s["rigenerate"] = [*(s.get("rigenerate") or []), regalo][-RIGENERATE_RICORDATE:]
    return True


def prenota_messaggio(username: str, tipo: str = "chat", quanti: int = 1, regalo: str = "") -> dict:
    """Toglie 1 credito prima di rispondere. Esauriti se il limite e' finito: da li' ci si ferma, con qualunque piano, finche'
    riparte. regalo: vedi _regalato (a limite finito ci si ferma lo stesso). Ritorna {"abbonamento": chiedere a Stripe del
    rinnovo, dopo e in sottofondo?, "solo_riserve": rispondere prima con le riserve?} (letti insieme ai conti, senza costi in piu')."""
    dopo = {"abbonamento": False, "solo_riserve": False}
    if not username or piani._senza_limiti(username):
        if finto := limite_finto(username):
            raise Esauriti(_messaggio_finiti(*finto), *finto)
        return dopo
    piano, gratuite = _piano(username), False
    if piano == "gratis_gradini":
        from . import gratis
        quanti, gratuite = 1, not gratis.base_aperta()   # un lavoro lungo non si paga prima: toglie quello che costa davvero
    finiti: list[Esauriti] = []

    def conta(dati: dict) -> None:
        s = _stato(dati, piano)
        ab = dati.get("_abbonamento") or {}
        # Anche quando un cambio di piano aspetta la banca (pagamenti._finisci_salita): se l'avviso di Stripe si perde, si chiede a lui.
        dopo["abbonamento"] = piani.abbonamento_da_controllare(ab, _ora()) or bool(ab.get("sale")) and _ora() - float(ab.get("controllato") or 0) > 3600
        for vecchio in ("presi_dagli_extra", "semplici", "ultimo_semplice", "avviso_semplici"):
            s.pop(vecchio, None)  # non servono piu' (23/12/2026)
        fermo = _fermo(s, piano)
        restano = _disponibili_piano(s, piano)
        regalato = not fermo and quanti == 1 and _regalato(s, regalo)
        s["ultimo_regalo"] = regalo if regalato else ""
        if fermo:
            finiti.append(Esauriti(_messaggio_finiti(*fermo), *fermo))
        elif not regalato and restano < quanti:
            finiti.append(Esauriti(f"Per questo servono {quanti} crediti e ora ne hai {restano}.",
                                   riparte=_mezzanotte().timestamp() if CREDITI[piano].get("giorno") else s["batteria_fine"]))
        elif not regalato:
            _togli(s, piano, quanti, _voce(tipo, False))
        # Gratis oltre i primi messaggi del giorno: chi chiama fa rispondere prima le riserve (ai_router.solo_riserve).
        dopo["solo_riserve"] = del_gratis(piano) and int(s.get("giorno_usati") or 0) > SOGLIA_RISERVE_GRATIS and (piano == "gratis" or gratuite)
        dati[_CHIAVE] = s

    preferenze.aggiorna_interni(username, conta)
    if finiti:
        raise finiti[0]
    return dopo


def restituisci_messaggio(username: str, tipo: str = "chat", quanti: int = 1) -> None:
    """Jack non e' riuscito a rispondere: il credito torna indietro (se era un saluto o il primo «Rigenera», torna il regalo)."""
    if not username or piani._senza_limiti(username):
        return
    piano = _piano(username)
    if piano == "gratis_gradini":
        quanti = 1

    def ridai(dati: dict) -> None:
        s = _stato(dati, piano)
        regalo = s.pop("ultimo_regalo", "") if quanti == 1 else ""
        if regalo == "saluto":
            s["saluti"] = max(0, int(s.get("saluti") or 0) - 1)
        elif regalo:
            s["rigenerate"] = [r for r in s.get("rigenerate") or [] if r != regalo]
        elif "in_piu" in s and _margini_piano(s, piano) < 1:  # veniva dall'uso in piu'
            s["in_piu"] = in_piu(s) + quanti
        else:
            s["batteria_usata"] = max(0.0, s["batteria_usata"] - quanti)
            s["settimana_usati"] = max(0, int(s["settimana_usati"]) - quanti)
            s["giorno_usati"] = max(0, int(s.get("giorno_usati") or 0) - quanti)
            voce = _voce(tipo, False)
            s["per_tipo"][voce] = max(0, int(s["per_tipo"].get(voce) or 0) - quanti)
        dati[_CHIAVE] = s

    preferenze.aggiorna_interni(username, ridai)


def limite_finto(username: str) -> tuple[str, float] | None:
    """Chi amministra Jack, mentre lo prova come un cliente (credito.imposta_prova), puo' far finta di aver finito il limite."""
    c = (preferenze.interni(username).get("_credito") or {}) if username else {}
    fino = float(c.get("limite_finto") or 0) if c.get("prova") else 0
    return ("ore", fino) if fino > _ora() else None


def quando(ts: float) -> str:
    """«alle 18:40», «domani alle 09:00», in ora italiana."""
    return _quando(ts)


def dice(username: str) -> str:
    """Il messaggio del limite finito, a parole («» se ne resta)."""
    finito = fermo(username)
    return _messaggio_finiti(*finito) if finito else ""


def fermo(username: str) -> tuple[str, float] | None:
    """Il limite di questa persona e' finito? (quale, quando riparte), senza togliere niente."""
    if not username:
        return None
    if piani._senza_limiti(username):
        return limite_finto(username)
    piano = _piano(username)
    return _fermo(_stato(preferenze.interni(username), piano), piano)


def _chi(username: str) -> dict | None:
    if not username:
        return None
    if piani._profilo(username) == {}:
        # Nomi che non sono account veri (il banco di prova di Jack, lavori interni «_...»): nessun conto.
        # Un account che non c'e' piu' (eliminato, ma un vecchio dispositivo ancora dentro) NON e' interno:
        # prima usava Claude gratis. Diventa Gratis, senza Claude.
        if username.startswith(("_", "banco_")) or os.environ.get("JACK_PERSONALE") == "1":
            # Il banco di prova («banco_...») non usa mai il modello a pagamento: le sue domande difficili
            # finivano sul modello forte a spese di chi gestisce Jack, senza che nessuno le pagasse.
            return {"username": username, "interno": True, "claude": not username.startswith("banco_"), "tipo": TIPO.get()}
        return {"username": username, "piano": "gratis", "conto": "gratis", "claude": False, "tipo": TIPO.get()}
    if piani._senza_limiti(username):
        return {"username": username, "senza_limiti": True, "claude": True, "tipo": TIPO.get()}
    piano = _piano(username)  # database irraggiungibile: Gratis, cioe' prudenti
    dati = preferenze.interni(username)
    s = _stato(dati, piano)
    tid = ""
    if piano != "gratis" and dati.get("_team") and not (in_piu(s) and _limite_finito(s, piano)):
        # Solo chi e' in un Team: per gli altri nessuna lettura in piu'. Chi ha finito il suo limite e va avanti con l'uso che si e'
        # comprato (credito.continua) lo paga lui: la scorta del Team non c'entra.
        from . import team_pagamenti  # qui dentro: team_pagamenti usa crediti
        tid = team_pagamenti.dal_monte(username)
    conti = _del_team(s) if tid else s
    gradini = piano == "gratis_gradini"
    # «piano»: quello che la persona ha (a gradini resta «gratis», per tutto quello che guarda cosa puo' fare). «conto»: con che limiti si conta.
    chi = {"username": username, "piano": "gratis" if gradini else piano, "conto": piano,
           "claude": piano != "gratis" and _puo_finire(conti, piano), "tipo": TIPO.get(),
           **({"gradini": True, "in_extra": s["settimana_usati"] > CREDITI[piano]["settimana"]} if gradini else {}),
           "forti": s.get("forti") or [0, 0],
           "disponibili": _disponibili_piano(conti, piano), "in_fondo": _in_fondo(conti, piano, TIPO.get()), "fermo": _fermo(s, piano),
           # Prova, regalo per un invito o piano assegnato: si', ma senza finire il tetto di chi paga (provider_claude)
           # Anche chi si e' abbonato durante la prova: finche' dura non ha ancora pagato niente.
           "non_pagante": not del_gratis(piano) and not dati.get("_team") and (not piani.piano_abbonamento(dati.get("_abbonamento"))
                                                                          or dati["_abbonamento"].get("stato") == "trialing")}
    if tid:  # Jack solo grazie al Team: il ragionamento profondo si scala anche dal monte del Team
        chi["team"] = tid
        chi["team_rimasti"], chi["team_pensare"] = team_pagamenti.rimasti(tid, username), team_pagamenti.per_pensare(tid, username)
        chi["paga_team"] = team_pagamenti.chi_paga(tid) == username
        if team_pagamenti.in_prova(tid):
            # Team in prova: nessuno ha ancora pagato. Come la prova personale, non puo' finire il tetto di spesa
            # di chi paga (provider_claude): prima i membri di un Team in prova contavano come paganti.
            chi["non_pagante"] = True
        chi["claude"] = chi["claude"] and chi["team_rimasti"] > 0
    return chi


def chi_scrive() -> dict | None:
    """Chi sta usando Jack in questa risposta, come l'ha letto inizia() (piano, se e' senza limiti...): None fuori da
    una risposta. Serve a Jack per sapere col piano di chi sta lavorando, senza letture in piu'."""
    return _UTENTE.get()


def in_prova_stretta() -> bool:
    """In questa risposta scrive chi prova Plus prima che si venda: meno passi per messaggio (ai_router, tappe)."""
    return (_UTENTE.get() or {}).get("piano") == "plus_prova"


async def inizia(username: str) -> None:
    """All'inizio di una risposta: chi e', che piano ha, se Claude puo' lavorare per lui (una lettura sola,
    fuori dal ciclo principale, cosi' le altre chat non aspettano)."""
    if (_UTENTE.get() or {}).get("prezzo"):
        return  # un lavoro col suo prezzo (a_carico_del_prezzo): il conto resta quello
    tipo = TIPO.get()  # letto qui: il thread ha una copia del contesto, ma conviene essere espliciti
    chi = await asyncio.to_thread(_chi, username)
    if chi:
        chi["tipo"] = tipo
        chi["prepagati"] = 1  # il credito del messaggio: copre la prima parte del modello veloce (addebita_dollari)
    _UTENTE.set(chi)


def a_carico_del_prezzo(username: str, tetto: float, gradini: bool = False) -> dict:
    """Un lavoro col suo prezzo (opere.py, a_fondo.py): lo fa il cervello migliore senza togliere niente dal piano, la spesa e' nel
    prezzo. tetto: i dollari che puo' costare; oltre, lo finiscono i modelli gratuiti. Ritorna il conto, con quanto e' «costato».
    Vale anche dentro ogni risposta (crediti_liberi): prima si guardava solo dopo, e una sola risposta lunghissima lo passava di dieci volte."""
    chi = {"username": username, "interno": True, "claude": tetto > 0, "tipo": "lavoro", "prezzo": True, "tetto": tetto, "costato": 0.0, "in_volo": 0}
    if gradini:  # il sito della settimana di chi ha Gratis: non lo paga nessuno, conta nel massimo del mese (gratis.py)
        chi["gradini"] = True
    _UTENTE.set(chi)
    return chi


# Crediti stimati delle chiamate a Claude ancora in corso, per persona. Gli aiutanti di un lavoro (fino a 4 insieme)
# prima partivano tutti con gli stessi crediti e insieme li superavano anche di parecchio (un passo del ragionamento
# profondo puo' costare piu' di un dollaro). Ora un passo in piu' parte solo se restano crediti oltre a quelli
# gia' impegnati dagli altri; se no fa il passo coi modelli gratuiti.
STIMA_CLAUDE = {"veloce": 5, "profondo": 300}   # con quello di mezzo e col forte si passa sempre il massimo vero (provider_claude.chiama)
_IN_VOLO: dict[str, int] = {}
# Una risposta cominciata sotto il tetto del prezzo lo puo' passare al massimo di questo: tolte IVA e commissioni, anche con la
# ricarica piu' conveniente restano circa 0,70 $ per ogni euro di prezzo, e il tetto e' 0,60 (credito.tetto).
IN_FONDO_AL_PREZZO = 1.15


def conto_del_team(tid: str, username: str) -> dict:
    """Chi paga @Jack nelle chat del Team, i riassunti e i Tavoli: solo la scorta del Team, sulla parte di chi li chiede. Il suo piano, se ne ha
    uno, e il suo limite della settimana non c'entrano (ai_router.chiamata_del_team)."""
    from . import team_pagamenti
    restano = team_pagamenti.rimasti(tid, username)
    return {"username": username, "piano": "plus_team", "conto": "plus_team", "tipo": "team", "team": tid, "solo_scorta": True, "claude": restano > 0,
            "team_rimasti": restano, "team_pensare": team_pagamenti.per_pensare(tid, username), "disponibili": restano, "in_fondo": restano,
            "non_pagante": team_pagamenti.in_prova(tid)}


def liberi_per_pensare() -> int | None:
    """Come crediti_liberi(in_fondo=True), per i modelli che costano di piu': nel Team l'ultimo pezzo della scorta resta al veloce."""
    chi, liberi = _UTENTE.get(), crediti_liberi(in_fondo=True)
    if liberi is None or not chi.get("team") or chi.get("prezzo") or chi.get("team_pensare") is None:
        return liberi
    return min(liberi, int(chi["team_pensare"]) - _IN_VOLO.get(chi["username"], 0))


def dalla_scorta() -> bool:
    """Questa risposta la paga la scorta del Team?"""
    chi = _UTENTE.get() or {}
    return bool(chi.get("team")) and not chi.get("prezzo")


def crediti_liberi(in_fondo: bool = False) -> int | None:
    """Quanti crediti puo' ancora spendere adesso chi sta usando Jack: quelli del piano, non oltre quello che
    gli resta nel monte del Team, meno quelli gia' impegnati dagli altri passi in corso. None = senza conti.
    in_fondo: compreso il margine per finire quello che e' gia' cominciato."""
    chi = _UTENTE.get()
    if chi and chi.get("prezzo"):  # un lavoro col suo prezzo: quello che resta del suo tetto
        tetto = chi["tetto"] * (IN_FONDO_AL_PREZZO if in_fondo else 1)
        return round((tetto - chi["costato"]) * CREDITI_PER_DOLLARO) - chi["in_volo"]
    if not chi or chi.get("interno") or chi.get("senza_limiti") or not chi.get("username"):
        return None
    liberi = int(chi.get("in_fondo" if in_fondo else "disponibili") or 0)
    if chi.get("team"):
        liberi = min(liberi, int(chi.get("team_rimasti") or 0))
    return liberi - _IN_VOLO.get(chi["username"], 0)


def riserva_claude(veloce: bool = False, massimo: int | None = None) -> int | None:
    """Prima di chiamare Claude: impegna la stima (o `massimo`, quanto puo' costare al piu' quel passo). None se
    gli altri passi in corso hanno gia' impegnato tutto, o se il massimo non ci sta nei crediti liberi."""
    chi = _UTENTE.get()
    if chi and chi.get("prezzo"):
        stima = massimo if massimo is not None else STIMA_CLAUDE["veloce" if veloce else "profondo"]
        if crediti_liberi(in_fondo=True) < stima:
            return None
        chi["in_volo"] += stima
        return stima
    if not chi or chi.get("interno") or chi.get("senza_limiti") or not chi.get("username"):
        return 0
    stima = massimo if massimo is not None else STIMA_CLAUDE["veloce" if veloce else "profondo"]
    impegnati = _IN_VOLO.get(chi["username"], 0)
    if massimo is not None and (liberi_per_pensare() or 0) < massimo:
        return None
    if impegnati and int(chi.get("in_fondo") or 0) - impegnati < 1:
        return None
    _IN_VOLO[chi["username"]] = impegnati + stima
    return stima


def libera_claude(stima: int) -> None:
    chi = _UTENTE.get()
    if not stima or not chi or not chi.get("username"):
        return
    if chi.get("prezzo"):
        chi["in_volo"] = max(0, chi["in_volo"] - stima)
        return
    resto = _IN_VOLO.get(chi["username"], 0) - stima
    if resto > 0:
        _IN_VOLO[chi["username"]] = resto
    else:
        _IN_VOLO.pop(chi["username"], None)


def paga_il_modello_veloce() -> bool:
    """Chi sta scrivendo ha un piano (anche in prova) e crediti: i suoi messaggi li fa il modello veloce di Claude.
    Mai per Gratis, per il banco di prova e per i lavori interni («_...»): a Lorenzo non devono costare."""
    chi = _UTENTE.get()
    return bool(chi and chi.get("claude") and not chi.get("interno"))


def puo_il_piu_forte() -> bool:
    """Il modello che costa il doppio, per le domande che lo meritano (ai_router._forza): con Max fino a meta' della settimana, con Pro
    e col posto potenziato del Team sempre, con Plus due risposte a settimana (quella gia' cominciata finisce con lui). Non chi non ha
    pagato, ne' un lavoro col suo prezzo: il prezzo e' fatto sull'altro. Di chi usa la scorta del Team solo chi lo paga, due come con
    Plus: spende piu' di un Plus e un piano suo non lo puo' prendere. Per gli altri no, finirebbero la scorta a tutti."""
    chi = _UTENTE.get()
    if not chi or chi.get("prezzo") or chi.get("gradini"):
        return False
    if chi.get("senza_limiti"):
        return True
    if chi.get("non_pagante") or chi.get("team") and not chi.get("paga_team"):
        return False
    piano, (risposte, usati) = chi.get("piano"), chi.get("forti") or (0, 0)
    if piano == "max":
        return usati < FORTI_CON_MAX * CREDITI["max"]["settimana"]
    return piano in ("pro", "plus_potenziato") or piano in ("plus", "plus_team") and (bool(chi.get("col_forte")) or risposte < FORTI_CON_PLUS)


def col_medio(veloce: bool) -> bool:
    """Tocca al modello di mezzo? Nei messaggi normali (veloce) con Pro, Max e il posto potenziato, al posto di quello veloce; in quelli impegnativi con
    Plus, al posto di quello forte. Le mani della squadra restano col veloce: sono tante, e il loro costo si dice prima."""
    chi = _UTENTE.get()
    if not chi or chi.get("prezzo") or chi.get("interno") or chi.get("gradini"):
        return False
    if veloce:
        return chi.get("tipo") != "squadra" and (bool(chi.get("senza_limiti")) or chi.get("piano") in ("pro", "max", "plus_potenziato") and not chi.get("non_pagante"))
    return chi.get("piano") in ("plus", "plus_team") or bool(chi.get("piano") and chi.get("non_pagante"))


def coi_gradini() -> bool:
    """In questa risposta scrive chi ha il Gratis a gradini (o si fa il suo sito): la spesa e' quella di gratis.py, non quella di chi paga."""
    return bool((_UTENTE.get() or {}).get("gradini"))


def nell_extra() -> bool:
    """Come sopra, e i messaggi suoi della settimana sono finiti: questa risposta la paga il barattolo."""
    return bool((_UTENTE.get() or {}).get("in_extra"))


def solo_veloce() -> bool:
    """Col Gratis a gradini risponde sempre il modello veloce: una sola risposta degli altri finirebbe la settimana. E cosi' nel Team, quando
    della scorta resta solo il pezzo messo da parte (team_pagamenti.DA_PARTE)."""
    chi = _UTENTE.get() or {}
    return not chi.get("prezzo") and (bool(chi.get("gradini")) or bool(chi.get("team")) and chi.get("team_pensare") == 0)


def non_pagante() -> bool:
    chi = _UTENTE.get()
    return bool(chi and chi.get("non_pagante"))


def claude_permesso() -> bool:
    """Puo' rispondere Claude (che costa) per chi sta usando Jack adesso? Gratis no; gli altri finche' hanno crediti.
    Se non si sa chi e' (assistenza, lavagna, titoli, riassunti...) no: prima era si', e quando i gratuiti erano
    fermi rispondeva il modello a pagamento senza che nessuno venisse addebitato."""
    chi = _UTENTE.get()
    return bool(chi and chi.get("claude"))


async def addebita_dollari(costo: float, veloce: bool = False, piu_forte: bool = False) -> None:
    """Dopo una risposta di Claude: toglie i crediti che e' costata a chi sta usando Jack. Col modello veloce il
    credito gia' pagato per il messaggio ne copre la prima parte: un messaggio normale resta 1 credito (o 2)."""
    chi = _UTENTE.get()
    if chi and chi.get("prezzo"):
        chi["costato"] += max(0.0, costo)
        chi["claude"] = chi["claude"] and chi["costato"] < chi["tetto"]
        if chi.get("gradini") and costo > 0:
            from . import credito
            await asyncio.to_thread(credito.costato_sito, chi["username"], costo)
        return
    if not chi or chi.get("interno") or chi.get("senza_limiti") or costo <= 0:
        return
    quanti = max(1, math.ceil(costo * CREDITI_PER_DOLLARO))
    chi["spesi"] = int(chi.get("spesi") or 0) + quanti  # quanto e' costato questo lavoro: torna indietro se non piace (opere.py)
    if chi.get("team"):
        # La scorta del Team paga TUTTO quello che Jack costa per chi ha Jack solo grazie al Team, anche la parte
        # coperta dal credito del messaggio. Prima quella parte non la vedeva: la spesa vera cresceva con le
        # persone mentre il prezzo del Team resta fisso (50 persone che lo usano tanto = in perdita).
        from . import team_pagamenti
        await asyncio.to_thread(team_pagamenti.addebita, chi["team"], chi["username"], quanti)
        chi["team_rimasti"] = await asyncio.to_thread(team_pagamenti.rimasti, chi["team"], chi["username"])
        chi["team_pensare"] = await asyncio.to_thread(team_pagamenti.per_pensare, chi["team"], chi["username"])
        chi["claude"] = chi["claude"] and chi["team_rimasti"] > 0
        if chi.get("solo_scorta"):
            return
    if veloce:
        coperti = min(quanti, int(chi.get("prepagati") or 0))
        chi["prepagati"] = int(chi.get("prepagati") or 0) - coperti
        quanti -= coperti
        if quanti <= 0:
            return
    piano = chi.get("conto") or chi["piano"]

    def togli(dati: dict) -> None:
        s = _stato(dati, piano)
        _togli(s, piano, quanti, _voce(chi.get("tipo") or "chat", not veloce), bool(chi.get("team")))
        if piu_forte:   # quante risposte (una sola anche con piu' passi) e quanti crediti, questa settimana
            risposte, usati = s.get("forti") or [0, 0]
            s["forti"] = chi["forti"] = [risposte + (not chi.get("col_forte")), usati + quanti]
            chi["col_forte"] = True
        dati[_CHIAVE] = s
        conti = _del_team(s) if chi.get("team") else s
        chi["claude"] = _puo_finire(conti, piano)  # finito a meta': questa risposta arriva in fondo cosi' (MARGINE)
        chi["disponibili"], chi["in_fondo"] = _disponibili_piano(conti, piano), _in_fondo(conti, piano, chi.get("tipo") or "chat")
        if chi.get("gradini"):
            chi["in_extra"] = s["settimana_usati"] > CREDITI[piano]["settimana"]
        chi["fermo"] = _fermo(s, piano)  # i lavori lunghi si mettono in pausa (lavori.py)

    await asyncio.to_thread(preferenze.aggiorna_interni, chi["username"], togli)
    if chi.get("team"):
        chi["claude"] = chi["claude"] and int(chi.get("team_rimasti") or 0) > 0


# ---------------------------------------------------------------- foto top

def puo_pagare_foto(username: str, quanti: int) -> bool:
    """Una foto top (modello a pagamento, piani.prenota_foto) si paga coi crediti, come il ragionamento profondo:
    solo chi paga (non Gratis, non la prova: a chi gestisce Jack non devono costare), e solo se i crediti che
    restano (e nel Team la scorta e il limite a persona) bastano. Cosi' la spesa massima di ogni piano non cambia."""
    chi = _chi(username)
    if not chi:
        return False
    if chi.get("senza_limiti") or (chi.get("interno") and chi.get("claude")):
        return True
    if chi.get("interno") or chi.get("piano") == "gratis" or chi.get("non_pagante"):
        return False
    liberi = int(chi.get("disponibili") or 0)
    if chi.get("team"):
        liberi = min(liberi, int(chi.get("team_rimasti") or 0))
    return liberi >= quanti


def paga_foto(username: str, quanti: int) -> None:
    """Dopo una foto top riuscita: i suoi crediti, dalle barre e, nel Team, dalla scorta."""
    chi = _chi(username)
    if not chi or chi.get("interno") or chi.get("senza_limiti") or quanti <= 0:
        return
    if chi.get("team"):
        from . import team_pagamenti
        team_pagamenti.addebita(chi["team"], username, quanti)
    piano = chi["piano"]

    def togli(dati: dict) -> None:
        s = _stato(dati, piano)
        _togli(s, piano, quanti, "foto", bool(chi.get("team")))
        dati[_CHIAVE] = s

    preferenze.aggiorna_interni(username, togli)


# ---------------------------------------------------------------- credito comprato e stato

def aggiungi_extra(username: str, quanti: int) -> int:
    """Aggiunge credito (dopo un pagamento, o regalato). Ritorna il nuovo totale, in unita'."""
    totale = [0]
    piano = _piano(username)

    def metti(dati: dict) -> None:
        s = _stato(dati, piano)
        s["extra"] = max(0, s["extra"] + int(quanti))
        dati[_CHIAVE] = s
        totale[0] = s["extra"]
        _partenza(dati, s["extra"])

    preferenze.aggiorna_interni(username, metti)
    return totale[0]


def _partenza(dati: dict, extra: int) -> None:
    """Il credito dopo l'ultima ricarica: l'orbita del credito (credito.py) si misura da qui."""
    dati["_credito"] = {**(dati.get("_credito") or {}), "partenza": extra}


def accredita_pagamento(username: str, quanti: int, id_pagamento: str) -> tuple[bool, int]:
    """Crediti extra comprati: si aggiungono UNA volta sola per pagamento (Stripe puo' avvisare piu' volte, e
    anche il ritorno dalla pagina di pagamento li conferma). Ritorna (aggiunti adesso?, totale extra)."""
    esito = [False, 0]
    piano = _piano(username)

    def metti(dati: dict) -> None:
        esito[0], esito[1] = accredita_in(dati, piano, quanti, id_pagamento)

    preferenze.aggiorna_interni(username, metti)
    return esito[0], esito[1]


def accredita_in(dati: dict, piano: str, quanti: int, id_pagamento: str) -> tuple[bool, int]:
    """Come accredita_pagamento, ma sui dati gia' aperti (dentro preferenze.aggiorna_interni)."""
    fatti = list(dati.get("_pagamenti") or [])
    s = _stato(dati, piano)
    aggiunti = id_pagamento not in fatti
    if aggiunti:
        s["extra"] += int(quanti)
        fatti.append(id_pagamento)
        dati["_pagamenti"] = fatti[-500:]
        _partenza(dati, s["extra"])
    dati[_CHIAVE] = s
    return aggiunti, s["extra"]


# ---------------------------------------------------------------- avvisi, come quelli di Claude

def _giorno(momento: datetime) -> str:
    oggi = _adesso().date()
    if momento.date() == oggi:
        return "oggi"
    if momento.date() == oggi + timedelta(days=1):
        return "domani"
    return GIORNI[momento.weekday()]


def _minuti_batteria(s: dict, regola: dict) -> float | None:
    """A questo ritmo (ultima mezz'ora), tra quanti minuti finisce l'uso di queste ore? None se prima riparte da zero."""
    ritmo = sum(q for ts, q in s["ultimi"] if _ora() - ts <= 1800) / 30
    rimasti = regola["batteria"] - s["batteria_usata"]
    minuti = rimasti / ritmo if ritmo > 0 and rimasti > 0 else None
    return minuti if minuti is not None and _ora() + minuti * 60 < s["batteria_fine"] else None


def _previsione_settimana(s: dict, regola: dict) -> tuple[datetime | None, str]:
    """(quando finiscono, frase): a questo ritmo i crediti della settimana arrivano a lunedi'?"""
    usati = int(s["settimana_usati"])
    giorni = max(0.25, (_adesso() - _inizio_settimana()).total_seconds() / 86400)
    settimana = _tetto_settimana(regola)
    if usati <= 0 or settimana - usati < 1:  # niente da prevedere: non cominciata, o gia' finita
        return None, ""
    fine = _adesso() + timedelta(days=max(0, settimana - usati) / (usati / giorni))
    if fine >= _lunedi_prossimo():
        return None, "A questo ritmo arrivi tranquillo a lunedì."
    return fine, f"A questo ritmo finisce {_giorno(fine)}."


def avvisi(username: str, messaggi_prima: int = 0, caratteri_prima: int = 0, caratteri_dopo: int = 0) -> list[dict]:
    """Dopo una risposta: cosa dire, una volta sola, perche' l'utente usi bene il suo piano.
    [{"tipo": "crediti" | "chat_lunga", "testo": ...}]"""
    fuori: list[dict] = []
    if not username:
        return fuori
    senza = piani._senza_limiti(username)
    piano = "max" if senza else _piano(username)
    if not senza:
        regola = CREDITI[piano]

        def guarda(dati: dict) -> None:
            # Prima gli avvisi dei pagamenti (ricarica fatta o non riuscita, rinnovo non pagato...): una volta sola.
            fuori.extend(dati.pop(_DA_DIRE, None) or [])
            vecchio = dict(dati.get(_CHIAVE) or {})
            s = _stato(dati, piano)
            # Gratis oltre la soglia del giorno: si dice una volta al giorno che le risposte diventano piu' semplici.
            if (piano == "gratis" and int(s.get("giorno_usati") or 0) > SOGLIA_RISERVE_GRATIS
                    and s.get("avviso_riserve") != s.get("giorno")):
                s["avviso_riserve"] = s.get("giorno")
                fuori.append({"tipo": "crediti", "testo": avviso_riserve()})
            # Finito con questa risposta: lo dice la scheda del limite (static/limite.js), con quando riparte. Niente avvisi in piu'.
            finito = _limite_finito(s, piano)
            # Tetto del giorno: quando ne resta un quinto si dice a che punto si e', una volta al giorno. Cosi' la fine non
            # arriva all'improvviso (dal 23/12/2026 il Gratis ne ha 50, non piu' 300).
            restano = regola["giorno"] - int(s.get("giorno_usati") or 0) if regola.get("giorno") else 0
            if 0 < restano <= regola.get("giorno", 0) // 5 and s.get("avviso_giorno") != s.get("giorno") and not finito:
                s["avviso_giorno"] = s.get("giorno")
                fuori.append({"tipo": "crediti", "testo": FRASI_GRATIS["restano"].format(round(100 - 100 * restano / regola["giorno"]))})
            uso_b = s["batteria_usata"] / regola["batteria"] if conta_ore(regola) or regola.get("giorno") else 0
            uso_s = int(s["settimana_usati"]) / _tetto_settimana(regola) if conta_settimana(regola) else 0
            # Settimana: al 50% solo se a questo ritmo non arriva a lunedi'; al 75% e al 90% sempre.
            soglia = next((x for x in (90, 75, 50) if uso_s * 100 >= x), 0)
            if soglia > int(s.get("avviso_settimana") or 0):
                s["avviso_settimana"] = soglia
                fine, frase = _previsione_settimana(s, regola)
                if (soglia >= 75 or fine) and not finito:
                    frase = frase[:-1] + ", prima che riparta lunedì." if fine else frase
                    fuori.append({"tipo": "crediti", "testo": f"Hai usato il {soglia}% del limite della settimana. {frase}"})
            # Le ore: all'80%, o prima se a questo ritmo finiscono entro mezz'ora. Si riarma quando ripartono.
            if uso_b < 0.4:
                s["avviso_batteria"] = False
            minuti = _minuti_batteria(s, regola)
            if not finito and not any(x["tipo"] == "crediti" for x in fuori) and not s.get("avviso_batteria") and (uso_b >= 0.8 or (uso_b >= 0.5 and minuti is not None and minuti <= 30)):
                s["avviso_batteria"] = True
                ritmo = f" A questo ritmo lo raggiungi tra circa {max(1, round(minuti))} minuti." if minuti is not None and minuti <= 90 else ""
                fuori.append({"tipo": "crediti", "testo": f"Hai usato il {min(100, round(uso_b * 100))}% del limite di queste ore.{ritmo} "
                              f"Si ricarica da solo: torna a 0% {_quando(s['batteria_fine'])}."})
            # Si salva solo se e' cambiato un avviso. Il resto (batteria ricaricata col tempo, giorno o settimana
            # nuovi) si ricalcola uguale alla prossima lettura: prima ogni risposta riscriveva la riga intera.
            if any((s.get(k) or 0) != (vecchio.get(k) or 0) for k in ("avviso_riserve", "avviso_giorno", "avviso_settimana", "avviso_batteria")):
                dati[_CHIAVE] = s

        preferenze.aggiorna_interni(username, guarda)
    if (caratteri_prima < CHAT_LUNGA_CARATTERI <= caratteri_dopo
            or messaggi_prima < CHAT_LUNGA_MESSAGGI <= messaggi_prima + 2):
        costo = (", così consuma meno" if piano != "gratis" and not senza else "")  # a gradini si': li' una chat lunga costa
        fuori.append({"tipo": "chat_lunga", "testo": "Questa chat è diventata lunga: Jack ora ne ricorda l'inizio con un riassunto "
                      f"(le tue richieste restano parola per parola){costo}. Per un argomento nuovo conviene comunque una chat nuova."})
    return fuori


def stato(username: str) -> dict:
    """Per Impostazioni › Piano: quanto resta nelle due barre, quando si ricaricano, il credito e le regole."""
    regole = {"piani": {k: regola_del_gratis() if k == "gratis" else v for k, v in CREDITI.items() if k in piani.ORDINE}, "pacchetti": PACCHETTI, "fasce": FASCE_EXTRA,
              "euro_min": EXTRA_EURO_MIN, "euro_max": EXTRA_EURO_MAX, "soglia_riserve": SOGLIA_RISERVE_GRATIS}
    if not username:
        return {"senza_limiti": False, **regole}
    if piani._senza_limiti(username):
        finto = limite_finto(username)
        return {"senza_limiti": True, **({"fermo": {"quale": finto[0], "riparte_ts": int(math.ceil(finto[1]))}} if finto else {}), **regole}
    piano = _piano(username)
    s = _stato(preferenze.interni(username), piano)
    regola = CREDITI[piano]
    if regola.get("extra"):  # gli extra allungano la settimana: la barra si misura su quella vera
        regola = {k: v for k, v in regola.items() if k != "extra"} | {"settimana": _tetto_settimana(regola)}
    piena = s["batteria_fine"]
    finisce, previsione = _previsione_settimana(s, regola)
    fermo = _fermo(s, piano)
    return {
        "senza_limiti": False, **regole,
        # La regola di questa persona (col posto potenziato del Team non e' quella del suo piano) e quali limiti possono
        # fermarla davvero: la pagina Piano e l'orbita accanto al nome (uso.js) mostrano solo quelli.
        "regola": regola, "conta_ore": conta_ore(regola), "conta_settimana": conta_settimana(regola),
        # Il limite e' finito: quale, e quando si puo' scrivere di nuovo. La chat mostra la scheda sopra la casella (limite.js).
        "fermo": {"quale": fermo[0], "riparte_ts": int(math.ceil(fermo[1]))} if fermo else None,
        "batteria_rimasti": max(0, math.floor(regola["batteria"] - s["batteria_usata"])),
        "batteria_piena": _quando(piena) if piena else "",
        "ore_batteria": regola.get("ore", ORE_BATTERIA),
        "batteria_piena_ts": int(math.ceil(piena)),  # la pagina scrive da se' l'ora e il giorno, nella lingua dell'app (uso.js)
        "settimana_rimasti": max(0, regola["settimana"] - int(s["settimana_usati"])),
        "settimana_riparte": _lunedi_prossimo().isoformat(),
        "giorno_riparte": _mezzanotte().isoformat(),  # messaggi di Gratis, foto e file allegati di tutti
        **({"giorno_rimasti": max(0, regola["giorno"] - int(s.get("giorno_usati") or 0))} if regola.get("giorno") else {}),
        "extra": s["extra"],
        "in_piu": round(100 * in_piu(s) / max(1, in_piu(s), int(s.get("in_piu_di") or 0))),  # in percentuale, come tutto l'uso
        "previsione": previsione,
        "settimana_finisce_ts": int(finisce.timestamp()) if finisce else 0,
        "settimana_basta": bool(previsione) and not finisce,
        "per_tipo": [{"voce": VOCI[k], "crediti": v} for k, v in sorted(s["per_tipo"].items(), key=lambda x: -x[1])
                     if k in VOCI and v > 0],
    }
