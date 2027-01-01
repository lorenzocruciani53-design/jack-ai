"""Le cose fisse che si chiedono sempre: elementi chimici, regioni e capoluoghi, pianeti, costanti, elenchi di scuola, squadre e durata delle partite (1/1/2027).

Solo quello che non cambia: abitanti, record e cariche restano all'AI, che puo' cercare. Gli elementi vengono da Wikidata (CC0), province e regioni da luoghi_dati.json."""
from __future__ import annotations

import re

from . import luoghi

_ELEMENTI = [tuple(x.split(":")) for x in """H:idrogeno He:elio Li:litio Be:berillio B:boro C:carbonio N:azoto O:ossigeno F:fluoro Ne:neon Na:sodio Mg:magnesio Al:alluminio Si:silicio P:fosforo S:zolfo Cl:cloro Ar:argon K:potassio Ca:calcio Sc:scandio Ti:titanio V:vanadio Cr:cromo Mn:manganese Fe:ferro Co:cobalto Ni:nichel Cu:rame Zn:zinco Ga:gallio Ge:germanio As:arsenico Se:selenio Br:bromo Kr:kripton Rb:rubidio Sr:stronzio Y:ittrio Zr:zirconio Nb:niobio Mo:molibdeno Tc:tecnezio Ru:rutenio Rh:rodio Pd:palladio Ag:argento Cd:cadmio In:indio Sn:stagno Sb:antimonio Te:tellurio I:iodio Xe:xeno Cs:cesio Ba:bario La:lantanio Ce:cerio Pr:praseodimio Nd:neodimio Pm:promezio Sm:samario Eu:europio Gd:gadolinio Tb:terbio Dy:disprosio Ho:olmio Er:erbio Tm:tulio Yb:itterbio Lu:lutezio Hf:afnio Ta:tantalio W:tungsteno Re:renio Os:osmio Ir:iridio Pt:platino Au:oro Hg:mercurio Tl:tallio Pb:piombo Bi:bismuto Po:polonio At:astato Rn:radon Fr:francio Ra:radio Ac:attinio Th:torio Pa:protoattinio U:uranio Np:nettunio Pu:plutonio Am:americio Cm:curio Bk:berkelio Cf:californio Es:einsteinio Fm:fermio Md:mendelevio No:nobelio Lr:laurenzio Rf:rutherfordio Db:dubnio Sg:seaborgio Bh:bohrio Hs:hassio Mt:meitnerio Ds:darmstadtio Rg:roentgenio Cn:copernicio Nh:nihonio Fl:flerovio Mc:moscovio Lv:livermorio Ts:tennesso Og:oganesson""".split()]
_CAPOLUOGHI = {"Abruzzo": "L'Aquila", "Basilicata": "Potenza", "Calabria": "Catanzaro", "Campania": "Napoli", "Emilia-Romagna": "Bologna", "Friuli-Venezia Giulia": "Trieste", "Lazio": "Roma", "Liguria": "Genova", "Lombardia": "Milano", "Marche": "Ancona", "Molise": "Campobasso",
               "Piemonte": "Torino", "Puglia": "Bari", "Sardegna": "Cagliari", "Sicilia": "Palermo", "Toscana": "Firenze", "Trentino-Alto Adige": "Trento", "Umbria": "Perugia", "Valle d'Aosta": "Aosta", "Veneto": "Venezia"}
_ART = r"(?:il |lo |la |i |gli |le |l')?"
_FORMULE = {"acqua": "H₂O", "sale": "NaCl", "sale da cucina": "NaCl", "anidride carbonica": "CO₂", "monossido di carbonio": "CO", "ammoniaca": "NH₃", "glucosio": "C₆H₁₂O₆", "zucchero": "C₁₂H₂₂O₁₁", "saccarosio": "C₁₂H₂₂O₁₁", "ozono": "O₃", "metano": "CH₄", "bicarbonato": "NaHCO₃", "bicarbonato di sodio": "NaHCO₃", "acido solforico": "H₂SO₄",
            "acido cloridrico": "HCl", "acido nitrico": "HNO₃", "acqua ossigenata": "H₂O₂", "alcol etilico": "C₂H₅OH", "etanolo": "C₂H₅OH", "soda caustica": "NaOH", "calcare": "CaCO₃", "carbonato di calcio": "CaCO₃", "candeggina": "NaClO, in acqua", "ossigeno": "O₂", "idrogeno": "H₂", "azoto": "N₂", "benzene": "C₆H₆", "propano": "C₃H₈", "butano": "C₄H₁₀"}
_SPORT = {   # chi e': (giocatori in campo, quanto dura)
    "calcio": ("11, portiere compreso", "**90 minuti**: due tempi da 45, con 15 minuti di intervallo e il recupero. Se serve un vincitore ci sono due supplementari da 15 e poi i rigori"), "basket": ("5", "**40 minuti** effettivi: quattro tempi da 10. In NBA sono 48, quattro da 12"), "pallavolo": ("6", "**non ha un tempo fisso**: vince chi arriva a 3 set. Un set va a 25 punti con 2 di scarto, il quinto a 15"),
    "rugby": ("15 (7 nel rugby a 7, 13 nel rugby a 13)", "**80 minuti**: due tempi da 40"), "pallanuoto": ("7, portiere compreso", "**32 minuti** effettivi: quattro tempi da 8"), "pallamano": ("7, portiere compreso", "**60 minuti**: due tempi da 30"), "calcio a 5": ("5, portiere compreso", "**40 minuti** effettivi: due tempi da 20"),
    "baseball": ("9", "**9 inning**, senza un tempo fisso"), "football americano": ("11", "**60 minuti** effettivi: quattro tempi da 15"), "hockey su ghiaccio": ("6, portiere compreso", "**60 minuti** effettivi: tre tempi da 20"),
}
_SPORT |= {"pallacanestro": _SPORT["basket"], "volley": _SPORT["pallavolo"], "calcetto": _SPORT["calcio a 5"]}
_NATO = "Alfa Bravo Charlie Delta Echo Foxtrot Golf Hotel India Juliett Kilo Lima Mike November Oscar Papa Quebec Romeo Sierra Tango Uniform Victor Whiskey X-ray Yankee Zulu".split()
_CITTA = "Ancona Bologna Como Domodossola Empoli Firenze Genova Hotel Imola Jolly Kappa Livorno Milano Napoli Otranto Padova Quarto Roma Savona Torino Udine Venezia Washington Xilofono York Zara".split()


def _lista(x: str, numeri: bool = False) -> str:
    return "\n".join(f"{i}. {v.strip()}" if numeri else f"- {v.strip()}" for i, v in enumerate(x.split(";"), 1))


_FISSE = (   # (come lo chiedono, la risposta)
    (r"(?:(?:che|quali) (?:colori ha|sono i colori del)la bandiera italiana|(?:i )?colori (?:della )?bandiera (?:italiana|dell'italia|d'italia)|bandiera (?:italiana|d'italia) colori)", "**Verde, bianco e rosso**, in tre bande verticali uguali. Il verde sta dalla parte dell'asta."),
    (r"quant[ei] pianeti (?:ci sono|ha il sistema solare|ci sono nel sistema solare|esistono nel sistema solare|sono)", "**Otto**: Mercurio, Venere, Terra, Marte, Giove, Saturno, Urano e Nettuno. Plutone dal 2006 è un pianeta nano."),
    (r"(?:(?:quali sono |elenco (?:dei )?|nomi dei |dimmi |ordine dei )?(?:i )?pianeti(?: del sistema solare)?(?: in ordine(?: (?:di distanza )?dal sole)?)?|pianeti (?:in )?ordine)", "Dal più vicino al Sole:\n\n" + _lista("Mercurio;Venere;Terra;Marte;Giove;Saturno;Urano;Nettuno", True)),
    (r"(?:qual è )?(?:il )?pianeta (?:più|piu) grande(?: del sistema solare)?", "**Giove**: è largo undici volte la Terra."), (r"(?:qual è )?(?:il )?pianeta (?:più|piu) piccolo(?: del sistema solare)?", "**Mercurio**."),
    (r"(?:qual è )?(?:il )?pianeta (?:più|piu) caldo(?: del sistema solare)?", "**Venere**, circa 460 °C: più di Mercurio, perché la sua atmosfera trattiene il calore."), (r"(?:qual è )?(?:il )?pianeta (?:più|piu) vicino al sole", "**Mercurio**."),
    (r"(?:quant[ei] ossa (?:ha (?:il corpo umano|un adulto|l'uomo|una persona)|ci sono nel corpo umano|abbiamo))", "**206** in un adulto. Alla nascita sono di più, circa 270-300: crescendo alcune si uniscono."),
    (r"quant[ei] denti (?:ha (?:un adulto|una persona|l'uomo)|abbiamo)", "**32** in un adulto, coi quattro denti del giudizio. Quelli da latte sono 20."),
    (r"(?:(?:qual è |quant'è |quanto è )?(?:la )?velocit[aà] della luce|a (?:che|quale) velocit[aà] (?:va|viaggia) la luce)", "**299.792.458 metri al secondo** nel vuoto, circa 300.000 km al secondo."),
    (r"(?:(?:qual è |quant'è |quanto è )?(?:la )?velocit[aà] del suono|a (?:che|quale) velocit[aà] (?:va|viaggia) il suono)", "Circa **343 metri al secondo** nell'aria a 20 °C, cioè 1.235 km/h. In acqua va più di quattro volte più veloce."),
    (r"(?:(?:qual è la |quant'è la )?distanza (?:tra |fra |dalla )?(?:la )?terra (?:e |alla |dalla |- ?)?(?:la )?luna|quanto (?:è (?:lontana|distante)|dista) la luna(?: dalla terra)?)", "In media **384.400 km**. Cambia durante il mese, da circa 363.000 a 405.000."),
    (r"(?:(?:qual è la |quant'è la )?distanza (?:tra |fra |dalla )?(?:la )?terra (?:e |al |dal |- ?)?(?:il )?sole|quanto (?:è lontano|dista) il sole(?: dalla terra)?)", "In media **149,6 milioni di km**. La luce ci mette circa 8 minuti e 20 secondi."),
    (r"(?:(?:qual è |quant'è |quanto vale )?(?:l')?accelerazione (?:di|della) gravit[aà](?: terrestre)?|(?:quanto vale |valore (?:di )?)g (?:in fisica|sulla terra))", "Circa **9,81 m/s²** sulla Terra. Il valore convenzionale è 9,80665."),
    (r"(?:(?:quanto (?:vale|è) |quant'è |valore (?:del |di )?)?(?:il )?pi ?greco|(?:il )?valore (?:del |di )pi ?greco)", "**3,14159265358979**… Le cifre non finiscono mai. Di solito basta 3,14."),
    (r"(?:(?:qual è |quant'è |quanto vale )?(?:il )?numero di (?:avogadro|nepero)|costante di avogadro)", None),
    (r"(?:quant[ei] continenti (?:ci sono|esistono|sono)|(?:quali sono )?(?:i )?continenti)", "A scuola in Italia se ne contano **sei**: Europa, Asia, Africa, America, Oceania e Antartide. Diventano sette se l'America si divide in due, del Nord e del Sud."),
    (r"(?:quant[ei] oceani (?:ci sono|esistono|sono)|(?:quali sono )?(?:gli )?oceani)", "**Cinque**: Pacifico, Atlantico, Indiano, Antartico e Artico. I primi tre sono i più grandi, e molti libri di scuola contano solo quelli."),
    (r"(?:(?:quali sono |dimmi |come si chiamano )?(?:i )?(?:nomi (?:dei )?)?(?:sette|7) nani(?: (?:di biancaneve|nomi|come si chiamano))*)", "**Brontolo, Cucciolo, Dotto, Eolo, Gongolo, Mammolo e Pisolo.**"),
    (r"(?:quali sono )?(?:le )?(?:sette|7) meraviglie(?: del mondo)?(?: antico)?", "Quelle del mondo antico:\n\n" + _lista("la piramide di Cheope a Giza, l'unica ancora in piedi;i giardini pensili di Babilonia;la statua di Zeus a Olimpia;il tempio di Artemide a Efeso;il mausoleo di Alicarnasso;il colosso di Rodi;il faro di Alessandria")
     + "\n\nQuelle scelte col voto del 2007: la Grande Muraglia, Petra, il Cristo Redentore, Machu Picchu, Chichén Itzá, il Colosseo e il Taj Mahal."),
    (r"(?:quali sono )?(?:i )?(?:dieci|10) comandamenti", "Come si imparano a catechismo:\n\n" + _lista("Non avrai altro Dio all'infuori di me;Non nominare il nome di Dio invano;Ricordati di santificare le feste;Onora il padre e la madre;Non uccidere;Non commettere atti impuri;Non rubare;Non dire falsa testimonianza;Non desiderare la donna d'altri;Non desiderare la roba d'altri", True)),
    (r"(?:quali sono )?(?:i )?(?:sette|7) (?:peccati|vizi) capitali", "**Superbia, avarizia, lussuria, invidia, gola, ira e accidia.**"),
    (r"(?:quali sono )?(?:i )?(?:sette|7) re di roma(?: in ordine)?", _lista("Romolo;Numa Pompilio;Tullo Ostilio;Anco Marzio;Tarquinio Prisco;Servio Tullio;Tarquinio il Superbo", True)),
    (r"(?:(?:quali sono |come si chiama(?:va)?no )?(?:i )?(?:nomi (?:dei )?)?(?:dodici |12 )?apostoli(?: nomi)?)", "**Pietro, Andrea, Giacomo di Zebedeo, Giovanni, Filippo, Bartolomeo, Tommaso, Matteo, Giacomo di Alfeo, Giuda Taddeo, Simone e Giuda Iscariota.**"),
    (r"(?:come si chiama(?:va)?no |nomi dei )?(?:i )?(?:tre |3 )?re magi(?: nomi| come si chiama(?:va)?no)?", "**Gaspare, Melchiorre e Baldassarre.** Portarono oro, incenso e mirra."),
    (r"(?:come si chiama(?:va)?no |nomi dei )?(?:i )?(?:tre |3 )moschettieri(?: nomi| come si chiama(?:va)?no)?", "**Athos, Porthos e Aramis.** Il quarto è d'Artagnan."),
    (r"(?:(?:quali|che) (?:sono i )?mesi (?:hanno|con|di|da) (?:31|trentuno) giorni|(?:i )?mesi (?:con|di|da) (?:31|trentuno) giorni)", "Sono **sette**: gennaio, marzo, maggio, luglio, agosto, ottobre e dicembre."),
    (r"(?:(?:quali|che) (?:sono i )?mesi (?:hanno|con|di|da) (?:30|trenta) giorni|(?:i )?mesi (?:con|di|da) (?:30|trenta) giorni)", "Sono **quattro**: aprile, giugno, settembre e novembre."),
    (r"(?:quali sono )?(?:i )?colori primari", "**Rosso, giallo e blu**, per chi dipinge. Gli schermi usano rosso, verde e blu; le stampanti ciano, magenta e giallo."),
    (r"(?:quali sono )?(?:i )?colori secondari", "**Arancione, verde e viola**: rosso e giallo, giallo e blu, rosso e blu."),
    (r"(?:quali sono |quant[ei] sono )?(?:i )?colori (?:dell'|dell |di un |in ordine dell')?arcobaleno(?: in ordine)?", "**Rosso, arancione, giallo, verde, azzurro, indaco e violetto**, da fuori a dentro."),
    (r"(?:quali sono |quant[ei] sono )?(?:le )?note musicali", "Sono sette: **do, re, mi, fa, sol, la, si**. In inglese, dal do: C, D, E, F, G, A, B."),
    (r"(?:quali sono )?(?:i )?(?:(?:dodici|12) )?segni (?:zodiacali|dello zodiaco)(?: in ordine)?", "**Ariete, Toro, Gemelli, Cancro, Leone, Vergine, Bilancia, Scorpione, Sagittario, Capricorno, Acquario e Pesci.**"),
    (r"(?:quali sono )?(?:i )?(?:cinque|5) sensi", "**Vista, udito, olfatto, gusto e tatto.**"), (r"(?:quali sono )?(?:i )?(?:quattro |4 )?punti cardinali", "**Nord, sud, est e ovest.** Il sole sorge verso est e tramonta verso ovest."),
    (r"(?:quant[ei] carte (?:ha|ci sono in) (?:un|il) mazzo(?: di carte)?(?: (?:da (?:poker|briscola|scopa|ramino|burraco)|napoletane|francesi|italiane))?|quant[ei] carte (?:napoletane|francesi) (?:ci sono|sono))", "**40** nel mazzo italiano (briscola, scopa). **52** in quello francese (poker), 54 coi due jolly; per ramino e burraco se ne usano due, 108 carte."),
    (r"(?:il )?fiume (?:più|piu) lungo (?:d'italia|in italia|italiano)|(?:qual è )(?:il )?fiume (?:più|piu) lungo (?:d'italia|in italia)", "Il **Po**, 652 km: nasce dal Monviso e sfocia nell'Adriatico."), (r"(?:qual è )?(?:il )?lago (?:più|piu) grande (?:d'italia|in italia|italiano)", "Il **lago di Garda**, circa 370 km²."),
    (r"(?:qual è )?(?:la )?regione (?:più|piu) grande (?:d'italia|in italia|italiana)", "La **Sicilia**, circa 25.800 km². Per numero di abitanti è la Lombardia."), (r"(?:qual è )?(?:la )?regione (?:più|piu) piccola (?:d'italia|in italia|italiana)", "La **Valle d'Aosta**, circa 3.260 km²: è anche quella con meno abitanti."),
    (r"(?:quant[ei] regioni (?:ha l'italia|ci sono in italia|sono|italiane ci sono|d'italia ci sono))", "**Venti**, cinque a statuto speciale: Valle d'Aosta, Trentino-Alto Adige, Friuli-Venezia Giulia, Sicilia e Sardegna."),
    (r"(?:quali sono )?(?:le )?regioni a statuto speciale", "Sono **cinque**: Valle d'Aosta, Trentino-Alto Adige, Friuli-Venezia Giulia, Sicilia e Sardegna."),
    (r"(?:(?:quali sono |elenco (?:delle )?|dimmi )?(?:tutte )?(?:le )?(?:(?:venti|20) )?regioni (?:d'italia|italiane|dell'italia)(?: (?:con|e) (?:i )?(?:loro )?capoluogh?i)?|(?:quali sono )?(?:i )?capoluoghi (?:di|delle) regione?i?(?: italian[ei])?)", "| Regione | Capoluogo |\n|---|---|\n" + "\n".join(f"| {r} | {c} |" for r, c in _CAPOLUOGHI.items())),
)


_CERCA = tuple((re.compile(f"(?i){c}"), d) for c, d in _FISSE)


def _elemento(t: str) -> str:
    nomi, sigle = {n: i for i, (_s, n) in enumerate(_ELEMENTI, 1)}, {s: i for i, (s, _n) in enumerate(_ELEMENTI, 1)}
    i = 0
    if m := re.fullmatch(r"(?i)(?:(?:qual è|qual'è|che|dimmi) )?(?:il )?(?:simbolo(?: chimico)?|numero atomico|sigla chimica) (?:ha |di |del |dello |della |dell'|degli )?([a-z]{3,13})|(?:tavola periodica|elemento(?: chimico)?) ([a-z]{3,13})|([a-z]{3,13}) (?:simbolo chimico|numero atomico)", t):
        i = nomi.get((m[1] or m[2] or m[3]).lower(), 0)
    elif m := re.fullmatch(r"(?:[Cc]he|[Qq]uale) elemento(?: chimico)? è (?:il |lo |l')?([A-Z]?[a-z]{0,2}|[A-Z]{2})|([A-Za-z]{1,2}) (?:che|quale) elemento(?: chimico)? è|(?:[Ss]imbolo|[Ee]lemento) (?:chimico )([A-Za-z]{1,2})|(?:[Cc]osa|[Cc]he cosa) (?:è|significa|indica) ([A-Z][a-z]?) (?:in chimica|nella tavola periodica)", t):
        i = sigle.get((m[1] or m[2] or m[3] or m[4] or "").capitalize(), 0)
    elif m := re.fullmatch(r"(?i)(?:(?:che|quale) elemento(?: chimico)? (?:ha (?:il )?)|elemento(?: chimico)? (?:con )?(?:il )?)numero atomico (\d{1,3})|numero atomico (\d{1,3})(?: (?:che|quale) elemento è)?", t):
        i = int(m[1] or m[2])
    if not 1 <= i <= len(_ELEMENTI):
        return ""
    s, n = _ELEMENTI[i - 1]
    return f"**{n.capitalize()}**: simbolo **{s}**, numero atomico **{i}**."


def _regione(t: str) -> str:
    regioni = {r.lower().replace("-", " "): r for r in _CAPOLUOGHI} | {"emilia": "Emilia-Romagna", "friuli": "Friuli-Venezia Giulia", "trentino": "Trentino-Alto Adige"}
    m = re.fullmatch(r"(?i)(?:qual è |dimmi )?(?:il )?(capoluogo)(?: di regione)? (?:di |del |dello |della |dell'|delle )(?:regione )?(.{5,24})|(?:quali sono |elenco (?:delle )?|quante sono |quante )?(?:le )?(province)(?: (?:ci sono|sono|ha))? (?:di |in |nel |nello |nella |nell'|nelle |del |dello |della |dell'|delle |il |lo |la |l'|le )(?:regione )?(.{5,24})|(?:quali|quante) (province) (?:ha|hanno|ci sono) (?:il |lo |la |l'|le |in |nel |nella |nelle |nell')(.{5,24})", t)
    if not m or not (r := regioni.get((m[2] or m[4] or m[6]).lower().replace("-", " ").strip())):
        return ""
    if m[1]:
        return f"**{_CAPOLUOGHI[r]}**."
    if r == "Sardegna":   # le sue province stanno cambiando
        return ""
    p = sorted((n, s) for s, (n, reg) in luoghi._dati()["sigle"].items() if reg == r)
    return (f"**{len(p)} province**: " if len(p) > 1 else "Una sola: ") + ", ".join(f"{n} ({s})" for n, s in p) + "." if p else ""


def _compitare(t: str) -> str:
    """«Alfabeto NATO», «Rossi nell'alfabeto NATO», «come si fa lo spelling di Verdolini»."""
    if re.fullmatch(r"(?i)(?:l')?alfabeto (?:fonetico |telefonico )?(?:della )?nato|alfabeto (?:fonetico|aeronautico)(?: internazionale)?", t):
        return "\n".join(f"- **{x[0]}** {x}" for x in _NATO)
    if re.fullmatch(r"(?i)(?:l')?alfabeto (?:telefonico|con le citt[aà]|delle citt[aà])(?: italiano)?|spelling (?:italiano|con le citt[aà])", t):
        return "\n".join(f"- **{x[0]}** {x}" for x in _CITTA)
    m = re.fullmatch(r"(?i)(?:scrivi |come si (?:scrive|dice|fa) |traduci )?[«\"“]?([a-z]{2,20})[»\"”]? (?:nell'|in |con l')(?:alfabeto )(?:fonetico )?(?:della )?(?:nato|internazionale|fonetico)|(?:(?:come si fa |fammi |fai )?(?:lo )?spelling (?:di |del nome |del cognome |della parola |telefonico di )+)[«\"“]?([a-z]{2,20})[»\"”]?", t)
    if not m:
        return ""
    return ", ".join((_NATO if m[1] else _CITTA)[ord(c) - 97] for c in (m[1] or m[2]).lower()) + "."


def risposta(testo) -> str:
    if not isinstance(testo, str) or not 5 <= len(testo) <= 90 or "\n" in testo.strip():
        return ""
    t = " ".join(testo.replace("’", "'").split()).strip(" ?!.,")
    for cerca, detto in _CERCA:
        if cerca.fullmatch(t):
            return detto or ("**2,718281828459**…: è la base dei logaritmi naturali, e si scrive «e»." if "nepero" in t.lower() else "**6,02214076 × 10²³**: quante particelle ci sono in una mole.")
    if m := re.fullmatch(rf"(?i)(?:(?:qual è |che |dimmi )?(?:la )?formula(?: chimica)?(?: (?:ha|di|del|dello|della|dell'|degli))?|composizione chimica (?:di|del|dello|della|dell')) ?{_ART}([a-z ]{{3,24}})", t):
        if f := _FORMULE.get(m[1].lower()):
            return f"**{f}**."
    if m := re.fullmatch(r"(?i)(?:in )?quant[ie] (?:giocatori|persone|sono|si è|si gioca|si)(?: (?:ci sono|giocano|ha|sono|in campo|servono|gioca))* (?:in |nel(?:la|l')? ?|a |una |per )(?:una |un )?(?:squadra|partita|squadre)? ?(?:di |da |a )?(.{5,20})|(?:quanto dura|durata(?: di)?|quanto è lunga) (?:una |la )?partita (?:di |a )(.{5,20})", t):
        s = _SPORT.get((m[1] or m[2]).lower())
        if s:
            return f"**{s[0].split(',')[0].split(' (')[0]}**{s[0][len(s[0].split(',')[0].split(' (')[0]):]} in campo per squadra." if m[1] else f"Una partita di {m[2].lower()} {'dura ' if not s[1].startswith('**non') else ''}{s[1]}."
    return _elemento(t) or _regione(t) or _compitare(t)
