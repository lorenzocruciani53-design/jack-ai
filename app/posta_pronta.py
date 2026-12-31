"""«Manda una mail a…» da chi non ha la posta collegata (25/12/2026).

Jack diceva «non posso» e basta, o ritoccava il testo dettato. Adesso la mail arriva pronta in un riquadro col tasto «Apri nella posta»
(static/markdown.js), gia' compilata: la manda l'utente. Oggetto e testo dettati per intero non passano da nessuna AI: restano identici."""
import re

from . import smista

_POSTA = r"\b(?:e-?mail|mail|pec|posta elettronica)\b"
_INDIRIZZO = re.compile(r"[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63}){1,4}")
_MANDA = re.compile(r"^(?:(?:ciao|senti|scusa|jack|per favore|ora|adesso|poi|ok|puoi|potresti|riesci a|vorrei|voglio|devi|mi)[ ,]+){0,5}"
                    r"(?:(?:manda|invia|spedisci|inoltra)(?:gli|le|lo|la|li|ci|re|rgli|rle)?\b|(?:mandar|inviar|spedir)\w*|scrivi(?:gli|le)?\b(?= (?:una? |a|al|alla|per|via)\b))")
_DETTATA = re.compile(r"""(?is)\boggetto\s*:?\s*[«"“](?P<oggetto>[^»"”\n]{1,200})[»"”].{0,40}?\b(?:testo|messaggio|corpo)\s*:?\s*[«"“](?P<testo>.{1,4000}?)[»"”]\s*[.!]?\s*\Z""")
CHIUSA = ("La tua posta non è collegata a Jack, quindi non posso spedirla io: con «Apri nella posta» la trovi già scritta, devi solo premere Invia.")


def chiede(chiesto) -> bool:
    """Vuole che una mail parta adesso, non solo un testo da avere."""
    if not isinstance(chiesto, str) or not 8 <= len(chiesto) <= 5000:
        return False
    piana = " ".join(smista._senza_accenti(chiesto[:400]).split())
    return bool(_MANDA.match(piana) and (re.search(_POSTA, piana) or _INDIRIZZO.search(chiesto[:400])) and not re.search(r"\b(?:whatsapp|telegram|sms|promemoria)\b", piana))


_ANCHE_SCHEDE = re.compile(r"\b(?:segna|aggiung|registr|fissa|prenot|modific|cambia|metti|annota|fattur|preventiv)\w*")


def solo_mail(chiesto) -> bool:
    """La mail e basta: niente da scrivere nelle schede del Team, e non una fattura o un preventivo (si mandano dalla loro pagina)."""
    return chiede(chiesto) and ("sollecit" in chiesto.lower() or not _ANCHE_SCHEDE.search(" ".join(smista._senza_accenti(chiesto).split())))


def dettata(chiesto: str) -> str:
    """La risposta intera, se ha gia' detto a chi, l'oggetto e il testo ('' = la scrive Jack)."""
    m = _DETTATA.search(chiesto)
    a = list(dict.fromkeys(_INDIRIZZO.findall(chiesto[:m.start()]))) if m else []
    if not a or "```" in m["testo"]:
        return ""
    return f"```testo\nA: {', '.join(a)}\nOggetto: {' '.join(m['oggetto'].split())}\n\n{m['testo'].strip()}\n```\n{CHIUSA}"


_FIRMA_JACK = re.compile(r"\n[ \t]*(?:[-–—]+[ \t]*)?Jack[ \t]*[.!]?(?:[ \t]*\n[ \t]*(?:il tuo |l'|la tua )?assistente[^\n]{0,40})?\s*\Z")


_FORMALE = re.compile(r"(?i)\b(?:cordiali saluti|distinti saluti|cordialmente|spett\.?\s?le|spettabile|egregi[oa]|gentil(?:e|issim[oa]) (?:sig|dott|avv|ing|arch|prof|client)\w*)")
TONO = ("Tono: a clienti, fornitori, uffici, scuole, medici e a chi non conosce si scrive in modo formale: «Gentile» e il nome (o «Spett.le» e l'azienda), il Lei dall'inizio alla fine, il motivo nella prima frase, poi che cosa si chiede ed entro quando, "
        "«Cordiali saluti» e la firma. Ad amici e parenti il tono è quello suo. Se ha chiesto lui un tono, vale il suo. L'oggetto dice di che si tratta in poche parole. Niente frasi gonfie.")


def con_l_azienda(testo: str, nome: str, azienda: str) -> str:
    """In una mail formale scritta da un Team, sotto la firma ci sono i dati dell'azienda (una volta sola). Una mail a un amico resta com'e'."""
    ragione = azienda.split(",")[0].strip()
    if not azienda or not _FORMALE.search(testo) or azienda in testo:
        return testo
    righe = testo.rstrip().split("\n")
    if ragione and righe[-1].strip().lower() == ragione.lower():   # firmata gia' con l'azienda: si completa quella riga
        return "\n".join([*righe[:-1], azienda])
    if re.search(r"(?i)(?:cordiali|distinti) saluti[,.]?$|cordialmente[,.]?$", righe[-1].strip()) and nome.strip():
        righe.append(nome.strip())
    return "\n".join([*righe, azienda])


def fedele(argomenti: dict, chiesto, nome: str = "", azienda: str = "") -> dict:
    """La mail come l'ha dettata, anche se l'AI l'ha ritoccata (il 25/12/2026 ci aggiungeva il totale con l'IVA), e firmata da chi la manda: non da Jack."""
    m = _DETTATA.search(chiesto) if chiede(chiesto) else None
    if m:
        return {**argomenti, "oggetto": " ".join(m["oggetto"].split()), "testo": m["testo"].strip()}
    testo = argomenti.get("testo")
    if isinstance(testo, str) and nome.strip().lower() != "jack" and _FIRMA_JACK.search(testo[-200:]):
        testo = testo[:-200] + _FIRMA_JACK.sub(f"\n{nome.strip()}" if nome.strip() else "", testo[-200:])
        argomenti = {**argomenti, "testo": testo.rstrip()}
    if azienda and isinstance(argomenti.get("testo"), str):
        argomenti = {**argomenti, "testo": con_l_azienda(argomenti["testo"], nome, azienda)}
    return argomenti


_BLOCCO = re.compile(r"(```(?:testo|text)?[ \t]*\n)(.*?)(\n```)", re.S)
_SALUTO = re.compile(r"(?i)^(?:spett\.?\s?le|spettabile|gentil\w+|egregi\w*|buongiorno|salve)\b[^\n]{0,80}$")


# «le scrivo per richiedere due giorni di ferie»: il saluto col nome fra parentesi era sparito, e la mail al capo cominciava a meta' frase (31/12/2026).
_A_META = re.compile(r"(?P<chi>le|la|vi|ti)? ?(?:scriv|contatt|chied|vorrei|volevo|desider|mi (?:permett|rivolg)|con la presente|in (?:riferimento|merito)|a seguito|sono )")


def _col_saluto(corpo: str) -> str:
    m = _A_META.match(corpo)   # solo con la minuscola: dopo un saluto con la virgola
    return f"{'Ciao' if m['chi'] == 'ti' else 'Buongiorno'},\n\n{corpo}" if m else corpo


def in_ordine(risposta: str) -> str:
    """Una mail pronta comincia con «A:» e «Oggetto:», o il tasto «Apri nella posta» non compare. Un'AI metteva prima il saluto, e poi salutava di nuovo (25/12/2026)."""
    def rimetti(m):
        righe = m[2].split("\n")
        posto = next((i for i, r in enumerate(righe[:8]) if re.match(r"(?i)\W{0,3}oggetto\W{0,3}:", r)), None)
        if posto is None:
            return m[0]
        testa = [r for r in righe[:posto] if re.match(r"(?i)(?:a|cc): *\S", r)]
        prima = [r for r in righe[:posto] if r.strip() and r not in testa]
        corpo = "\n".join(righe[posto + 1:]).strip("\n")
        if not prima:
            return m[1] + "\n".join([*righe[:posto + 1], "", nuovo]) + m[3] if (nuovo := _col_saluto(corpo)) != corpo else m[0]
        primo = corpo.split("\n", 1)
        if len(prima) == 1 and _SALUTO.match(prima[0].strip()) and _SALUTO.match(primo[0].strip()):   # due saluti: resta quello col nome
            corpo = primo[1].strip("\n") if len(primo) > 1 else ""
        return m[1] + "\n".join([*testa, righe[posto], "", *prima, "", corpo]) + m[3]
    return _BLOCCO.sub(rimetti, risposta) if "ggetto" in risposta and "```" in risposta else risposta


def forma(nome: str = "", azienda: str = "") -> str:
    firma = f" La firma: {nome}." if nome else " Se non sai come si chiama, al posto della firma metti [il tuo nome]."
    if azienda:
        firma += f" Se è una mail di lavoro, sotto la firma va questa riga, identica: {azienda}"
    return ("\n\n[COME SCRIVERE LA RISPOSTA (nota dell'app: seguila senza citarla). Subito la mail, in un blocco che comincia con ```testo e finisce con ```: prima riga «A: » e l'indirizzo che conosci (se non lo sai "
            "salta questa riga, non inventarlo), poi «Oggetto: …», una riga vuota, un saluto solo, il testo. Una data entro cui rispondere o consegnare che non ti ha detto non si inventa: «appena possibile». " + TONO + firma + " Se il testo te l'ha dettato resta identico, parola per parola, senza conti o frasi in più; se no scrivilo tu coi soli fatti che ti ha "
            f"dato. Sotto il blocco solo questa frase: «{CHIUSA}» Non dire mai di averla mandata.]")
