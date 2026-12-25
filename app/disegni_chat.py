"""I disegni in Paint visti dalla chat (il mouse lo muove disegno.py, sul PC): che qualita' vuole l'utente, di che colore sono
davvero le cose nella foto e il passo dopo, cioe' salvarli sul computer.

23/12/2026: Jack aveva scelto da solo «dettaglio basso» (sgranato), aveva chiamato rossa una macchina arancione e alla
fine non aveva proposto niente. Adesso:
- la qualita' la decide l'utente: se non l'ha detta si parte subito con «identica alla foto» e intanto gliela si chiede coi
  pulsanti (attese.py); quello che sceglie vale da li' in poi, anche per i disegni dopo della stessa richiesta;
- i colori si misurano sui pixel (colori.py) e il modello li riceve gia' giusti;
- a lavoro finito Jack propone di salvarli spiegando dove e con che nome. La proposta la scrive il codice: con ogni AI e' la
  stessa e i nomi sono quelli veri. Il «sì» toccato si esegue subito, senza ripassare dal modello."""
from __future__ import annotations

import base64
import re
import time

from . import argini, attese, colori

PREDEFINITA = "alto"
VERSIONE_PC = 13   # da qui il programma sul PC sa cambiare qualita' a meta' disegno e salvare i disegni
CARTELLA = "Immagini › Disegni di Jack"

# ------------------------------------------------------------------ la qualita'

_OPZIONI = (("alto", "Identica alla foto", "circa 10 minuti", "circa 10 minuti a foto"),
            ("medio", "Precisa", "circa 5 minuti", "circa 5 minuti a foto"),
            ("basso", "Veloce", "circa 3 minuti, meno sfumature", "circa 3 minuti a foto, meno sfumature"))

_QUALITA = r"(?:dettagli\w*|qualit[aà]|precisione|definizione|risoluzione|quality|detail|calidad|qualit[eé]|qualit[aä]t)"
# In ordine: «al massimo dettaglio, anche se ci metti tanto» e' massimo, non veloce.
_DETTE = (
    ("massimo", rf"\bmassim[oa]\s+(?:di\s+)?{_QUALITA}|{_QUALITA}\s+(?:al\s+)?massim[oa]|\bal massimo\b|\bmaximum (?:quality|detail)|"
                r"\bogni (?:minimo |singolo )?(?:particolare|dettaglio)\b"),
    ("alto", rf"\bidentic\w+|\bugual[ei]\b|\btale e quale\b|\bspiccicat\w+|\bprecis(?:o|a|i|e|issim\w+)\b|\bfedel(?:e|i|issim\w+)\b|"
             rf"\balt[oa]\s+{_QUALITA}|{_QUALITA}\s+alt[oa]|\bdettagliat\w+|\bperfett[oaie]\b|\bcome (?:la|nella) foto\b|"
             r"\bidentical\b|\bexact(?:ly)?\b|\bhigh (?:quality|detail)|\bid[eé]ntic\w+|\bidentique\w*"),
    ("medio", rf"\bmedi[oa]\s+{_QUALITA}|{_QUALITA}\s+medi[oa]|\bvia di mezzo\b|\bmedium (?:quality|detail)"),
    ("basso", rf"\bveloc(?:e|i|emente|issim\w+)\b|\bin fretta\b|\brapid\w*\b|\bdi corsa\b|\b(?:a?bbozz|bozz|schizz)\w+|"
              rf"\bbass[oa]\s+{_QUALITA}|{_QUALITA}\s+bass[oa]|\bpoc[oa] dettagli\w*|\bquick\w*\b|\bfast\b|\bsketch\w*\b|"
              r"\br[aá]pid\w*\b|\brapidement\b|\bvite\b|\bschnell\w*\b"),
)
_DETTE = tuple((livello, re.compile(regola, re.I)) for livello, regola in _DETTE)
# «Non farla veloce» non e' veloce; «non veloce, precisa» e «non veloce ma precisa» sono precise: il «non» si ferma li'.
_NON = re.compile(r"\b(?:non|no|senza|mai|niente|not|without|sin|sans|ohne|nicht)\b"
                  r"(?:[ '’]+(?!(?:ma|per[oò]|bens[iì]|but|sino|pero|mais|sondern|aber)\b)\w+){0,3}[ '’]*$", re.I)


def detta(testo) -> str:
    """La qualita' scritta dall'utente con parole sue («fallo veloce», «identica alla foto»), o «». «Non farla veloce» no."""
    testo = " ".join(str(testo or "").split())
    for livello, regola in _DETTE:
        for m in regola.finditer(testo):
            if not _NON.search(testo[:m.start()][-40:]):
                return livello
    return ""


def _domanda(quante: int) -> dict:
    return {"argomento": "qualita", "titolo": "Che qualità vuoi?", "consigliata": PREDEFINITA,
            "nota": "Ho già cominciato con quella identica alla foto. Se ne tocchi un'altra, cambio da qui in poi.",
            "avviso": "Sto copiando la foto in Paint: che qualità vuoi?" if quante < 2 else
                      "Sto copiando le foto in Paint: che qualità vuoi?",
            "opzioni": [{"v": v, "t": t, "n": a_foto if quante > 1 else n} for v, t, n, a_foto in _OPZIONI]}


def qualita(stato: dict, versione_pc, quante: int, manda, cambia) -> str:
    """Con che qualita' comincia un disegno. Quella detta dall'utente (o scelta prima, in questa risposta); se no «alto», e
    intanto gliela si chiede: una domanda sola per risposta, che non ferma il lavoro. manda(json) la fa arrivare in chat,
    cambia(livello) la dice al PC."""
    gia = stato.get("qualita_disegni") or detta(stato.get("chiesto") if stato.get("chiesto") is not None else stato.get("user_message"))
    if gia:
        stato["qualita_disegni"] = gia
        return gia
    nuovo = str(versione_pc or "").isdigit() and int(versione_pc) >= VERSIONE_PC
    if nuovo and not stato.get("vocale") and "domanda_qualita" not in stato:
        async def scelta(livello: str) -> None:
            stato["qualita_disegni"] = livello
            await cambia(livello)

        stato["domanda_qualita"] = attese.chiedi(manda, _domanda(quante), scelta)
    return PREDEFINITA


# ------------------------------------------------------------------ i colori veri

def colori_misurati(urls: list[str]) -> str:
    """Una riga per foto coi colori contati sui pixel, da dare a chi la descrive. «» se non si riescono a leggere."""
    righe = []
    for i, url in enumerate(urls[:8], 1):
        try:
            trovati = colori.principali(argini.apri_foto(base64.b64decode(str(url).split(",", 1)[-1]), 960))
        except Exception:  # noqa: BLE001 - foto rovinata: si descrive senza
            continue
        soggetto = colori.del_soggetto(trovati)
        righe.append(f"foto {i}: {colori.a_parole(trovati)}" + (f"; il colore acceso al centro e' {soggetto}" if soggetto else ""))
    return "\n".join(righe)


# ------------------------------------------------------------------ i disegni finiti in una chat

_FATTI: dict[tuple[str, str], tuple[float, list[dict]]] = {}   # (utente, chat) -> (quando, [{id, pc, nome, file}])
DURATA = 12 * 3600


def _nome(titolo, posto: int) -> str:
    """Il titolo dato dal modello («Vespa 50 Special») come nome di file."""
    pulito = " ".join(re.sub(r'[\\/:*?"<>|\n\r\t]+', " ", str(titolo or "")).split()).strip(" .")
    pulito = re.sub(r"\.(?:png|jpe?g|bmp)$", "", pulito, flags=re.I)[:60].strip()
    return (pulito[:1].upper() + pulito[1:]) if pulito else f"Disegno {posto}"


def di(utente: str, chat: str) -> list[dict]:
    quando, voci = _FATTI.get((utente, chat)) or (0, [])
    return voci if time.time() - quando < DURATA else []


def da_salvare(utente: str, chat: str) -> list[dict]:
    return [v for v in di(utente, chat) if not v.get("file")]


def ricorda(utente: str, chat: str, pc: str, disegno: dict, titolo) -> dict:
    """Un disegno appena finito: per proporre di salvarlo e trovarlo quando l'utente dice di si'."""
    adesso = time.time()
    for chiave in [k for k, (t, _) in _FATTI.items() if adesso - t > DURATA]:
        _FATTI.pop(chiave, None)
    voci = di(utente, chat)
    nome, volta = _nome(titolo, len(voci) + 1), 2
    base = nome
    while any(v["nome"].lower() == nome.lower() for v in voci):   # la stessa foto rifatta: «Vespa 2», non due uguali
        nome, volta = f"{base} {volta}", volta + 1
    voce = {"id": str(disegno.get("id") or ""), "pc": pc, "nome": nome, "file": "", **({"dove": str(disegno["dove"])[:40]} if disegno.get("dove") else {})}
    _FATTI[(utente, chat)] = (adesso, (voci + [voce])[-12:])
    return voce


def nomi_dati(voci: list[dict], nomi) -> list[str]:
    """I nomi da usare: quelli detti dall'utente, in ordine; dove manca, quello proposto."""
    detti = [n for n in (nomi if isinstance(nomi, list) else [nomi] if nomi else []) if str(n or "").strip()]
    return [_nome(detti[i], i + 1) if i < len(detti) else v["nome"] for i, v in enumerate(voci)]


def _elenco(nomi: list[str]) -> str:
    tra = [f"«{n}»" for n in nomi]
    return tra[0] if len(tra) == 1 else ", ".join(tra[:-1]) + " e " + tra[-1]


_SALVA_UNO, _SALVA_TUTTI = "Lo salvo sul PC?", "Li salvo sul PC?"
_CHIEDE_NOME, _CHIEDE_NOMI = "Come lo chiamo?", "Come li chiamo?"


def _dove(voci: list[dict]) -> str:
    """Il programma dove sono: Paint, o quello che ha nominato l'utente."""
    tutti = list(dict.fromkeys(v.get("dove") or "Paint" for v in voci))
    return tutti[0] if len(tutti) == 1 else " e ".join([", ".join(tutti[:-1]), tutti[-1]]) if tutti else "Paint"


def proposta(voci: list[dict]) -> str:
    """Il passo dopo un disegno: cosa succede se non si salva, dove finisce e come si chiama. Poi i tre pulsanti."""
    nomi, dove = [v["nome"] for v in voci], _dove(voci)
    if len(nomi) == 1:
        return (f"Il disegno è ancora aperto in {dove} ma non è salvato: chiudendo {dove} si perde. Posso salvartelo io in "
                f"**{CARTELLA}**, col nome {_elenco(nomi)}.\n\n```scelta\n{_SALVA_UNO}\n- Sì, salvalo così\n- Sì, ma con un altro nome\n"
                f"- No, lascialo in {dove}\n```")
    return (f"I disegni sono ancora aperti in {dove} ma non sono salvati: chiudendo {dove} si perdono. Posso salvarteli io in "
            f"**{CARTELLA}**, coi nomi {_elenco(nomi)}.\n\n```scelta\n{_SALVA_TUTTI}\n- Sì, salvali così\n- Sì, ma con altri nomi\n"
            f"- No, lasciali in {dove}\n```")


def nota_finale(voci: list[dict], pulsanti: bool, vocale: bool) -> str:
    """Per il modello, con l'esito del disegno: chi propone di salvare. Con i pulsanti lo fa l'app; a voce o in un'altra lingua lui."""
    comincia = " Di' in 1-2 frasi com'e' venuto, coi colori veri."
    if pulsanti:
        return (comincia + " NON proporre tu di salvarlo e non scrivere pulsanti: la proposta di salvarlo, col nome e la cartella, la "
                "aggiunge l'app sotto la tua risposta.")
    nomi = _elenco([v["nome"] for v in voci if not v.get("file")] or ["Disegno"])
    return (comincia + f" Quando hai finito proponi tu di salvare: spiega che chiudendo {_dove(voci)} si perde e che lo metti in {CARTELLA}, col "
            f"nome {nomi}; se dice di si' usa pc_salva_disegni." + ("" if vocale else " Nella lingua dell'utente, con un blocco ```scelta "
                                                                    "(si', altro nome, no)."))


_BLOCCHI = re.compile(r"\n*```(?:scelta|suggeriment\w*)[^\n]*\n.*?(?:```|\Z)", re.S)


def con_proposta(stato: dict, testo: str) -> str:
    """La risposta che chiude un disegno, con la proposta di salvarlo in fondo (una serie di pulsanti sola: la nostra)."""
    fatti = [v for v in stato.get("disegni_fatti") or [] if not v.get("file")]
    if not fatti or stato.get("vocale"):
        return testo
    return (_BLOCCHI.sub("", str(testo or "")).rstrip() + "\n\n" + proposta(fatti)).strip()


# ------------------------------------------------------------------ cosa risponde l'utente

_SALVA = re.compile(r"(?i)^\W*(?:s[iì]\W+|ok\W+|certo\W+|va bene\W+|dai\W+|allora\W+|jack\W+)*(?:(?:mi |me )?(?:li |lo |la |le )?(?:puoi |potresti )?"
                    r"salva(?:li|lo|la|le|mi|meli|melo|mela|mele|re)?)(?:\W+(?:cos[iì]|pure|tutti|entrambi|i disegni|il disegno|"
                    r"sul (?:pc|computer)|quest[ioae]|tutti e due|due|in immagini|grazie|per favore|foto|le))*\W*$")
_SI = re.compile(r"(?i)^\W*(?:s[iì]|ok(?:ay)?|certo|va bene|vai|dai|perfetto|yes|procedi|fallo|s[iì] grazie|s[iì] dai)\W*(?:cos[iì]|grazie|pure)?\W*$")
_ALTRI_NOMI = re.compile(r"(?i)\baltr[oi] nom[ei]\b|\bcambia(?:re|mo)? (?:i |il )?nom[ei]\b")
_LASCIA = re.compile(r"(?i)^\W*no\b.{0,40}$")


def intenzione(testo, di_jack: str, voci: list[dict]) -> tuple[str, list[str]]:
    """Cosa vuole chi risponde alla proposta di salvare: («salva» | «nomi» | «lascia» | «», nomi scritti dall'utente)."""
    testo = " ".join(str(testo or "").split())
    if not testo or not voci:
        return "", []
    di_jack = str(di_jack or "")
    chiesto = _SALVA_UNO in di_jack or _SALVA_TUTTI in di_jack
    if _SALVA.match(testo) or (chiesto and _SI.match(testo)):
        return "salva", []
    if chiesto and _ALTRI_NOMI.search(testo):
        return "nomi", []
    if chiesto and _LASCIA.match(testo):
        return "lascia", []
    if (_CHIEDE_NOME in di_jack or _CHIEDE_NOMI in di_jack) and "?" not in testo and len(testo) <= 60 * len(voci):
        detti = _nomi_scritti(testo, len(voci))
        if detti:
            return "salva", detti
    return "", []


def _nomi_scritti(testo: str, quanti: int) -> list[str]:
    """«Vespa e Generale Lee» -> ["Vespa", "Generale Lee"]. Se i nomi non tornano col numero dei disegni: niente (ci pensa l'AI)."""
    tra = re.findall(r"[«\"“']([^«»\"“”']{1,60})[»\"”']", testo)
    if len(tra) == quanti:
        return [t.strip() for t in tra]
    testo = re.sub(r"(?i)^\W*(?:chiama(?:li|lo|la|le)|metti|scrivi|allora|ok|nome|nomi)\W+", "", testo).strip(" .")
    if not testo or re.match(r"(?i)(?:no|s[iì]|non|boh|come|cosa|che|decidi|fai|scegli|annulla|lascia)\b", testo):
        return []
    if quanti == 1:
        return [testo]
    for regola in (r"\s*[,;\n]\s*(?:e\s+)?", r"\s+e\s+"):
        parti = [p.strip(" .") for p in re.split(regola, testo) if p.strip(" .")]
        if len(parti) == quanti:
            return parti
    return []


def chiedi_nomi(voci: list[dict]) -> str:
    if len(voci) == 1:
        return f"{_CHIEDE_NOME} Scrivimi il nome e lo salvo in **{CARTELLA}**."
    return (f"{_CHIEDE_NOMI} Scrivimi i {len(voci)} nomi separati da una virgola, nello stesso ordine "
            f"({_elenco([v['nome'] for v in voci])}), e li salvo in **{CARTELLA}**.")


def lasciati(voci: list[dict]) -> str:
    return (f"Va bene, resta aperto in {_dove(voci)}. Se cambi idea scrivimi «salvalo»." if len(voci) == 1 else
            f"Va bene, restano aperti in {_dove(voci)}. Se cambi idea scrivimi «salvali».")


def salvati(voci: list[dict], file: list[str], cartella: str) -> str:
    """La risposta dopo il salvataggio: i nomi sono quelli dei file che il PC ha visto davvero."""
    for v, f in zip(voci, file):
        v["file"] = str(f)
    nomi = [re.split(r"[\\/]", str(f))[-1] for f in file]
    dove = CARTELLA if re.search(r"[\\/]Disegni di Jack$", str(cartella or "")) else str(cartella or CARTELLA)
    if len(nomi) == 1:
        return f"Salvato in **{dove}**: «{nomi[0]}». Per cambiargli nome basta che me lo dici."
    return f"Salvati in **{dove}**:\n" + "\n".join(f"- «{n}»" for n in nomi) + "\n\nPer cambiare un nome basta che me lo dici."


def nel_prompt(utente: str, chat: str) -> str:
    """I disegni di questa chat, per il modello: cosi' «salvali», «chiamali ...», «rifai la prima» si capiscono."""
    voci = di(utente, chat)
    if not voci:
        return ""
    righe = "; ".join(f"{i}. «{v['nome']}» ({'salvato: ' + v['file'] if v.get('file') else 'NON ancora salvato'})" for i, v in enumerate(voci, 1))
    return (f"\n\nDISEGNI GIA' FINITI IN {_dove(voci).upper()} in questa chat: {righe}. Per salvarli (o cambiargli nome) usa pc_salva_disegni coi nomi "
            f"che dice l'utente: finiscono in {CARTELLA}. Non rifarli per salvarli.")
