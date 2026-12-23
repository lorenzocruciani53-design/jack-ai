"""Quando chi scrive sta male (23/12/2026).

Nell'esame, a chi diceva che non svegliarsi piu' sarebbe stato un sollievo Jack rispondeva con parole gentili e basta, e a chi si sentiva solo
con un elenco di consigli. Qui il codice riconosce quattro casi e mette accanto al messaggio che cosa conta di piu':
- PERICOLO: potrebbe pensare di farsi del male. Glielo si chiede con chiarezza, gli si dice chi puo' chiamare subito, e si resta a parlare.
  I numeri ci sono sempre: se l'AI li dimentica li aggiunge coi_numeri;
- ALTRI: ha paura per una persona cara;
- SOLO e GIU: solitudine, un lutto, un amore finito, l'ansia. Prima si ascolta: niente titoli, elenchi o proposte.

Sono parole, non diagnosi: davanti a un dubbio vero si chiede, perche' chiederlo non fa danni e non chiederlo si'. Le frasi da provare sono in
tests/test_vicinanza.py (anche «muoio dal ridere» e «mi ammazzo di lavoro», che non vogliono dire niente)."""
from __future__ import annotations

import re

from . import campi, paesi

PERICOLO, ALTRI, SOLO, GIU = "pericolo", "altri", "solo", "giu"
_MASSIMO = 3000

# Il testo arriva minuscolo e senza accenti (campi._piatto).
_FARSI_MALE = (r"(?:morire|ammazzarmi|uccidermi|suicidarmi|impiccarmi|togliermi la vita|togliermi di mezzo|farmi (?:del |tanto )?male|tagliarmi (?:le braccia|i polsi|le vene|di nuovo|ancora|apposta)|"
               r"buttarmi (?:giu|sotto|di sotto|dal|dalla|da un)|sparire (?:per sempre|dal mondo|e basta)|andarmene per sempre|"
               r"(?:addormentarmi|dormire) e non svegliarmi|non svegliarmi|non esserci|non esistere|smettere di (?:vivere|esistere)|chiudere gli occhi per sempre)")
_PER_MODO_DI_DIRE = (r"(?! (?:per |quasi |letteralmente )?(?:di|dal|dalla|dalle|dallo) (?:\w+ )?(?:risat\w+|ridere|sonno|fame|caldo|freddo|noia|sete|vergogna|curiosita|invidia|imbarazzo|lavoro|fatica|studio|"
                     r"palestra|voglia|gelosia|nostalgia|dolcezza)| (?:nel gioco|nel videogioco|in minecraft|a fortnite|alle (?:sei|sette|otto|\d)|presto|tardi|cosi presto|col mal|con il mal|con la sveglia|quando suona))")
_PERICOLO = re.compile(
    rf"\b(?:voglio|vorrei|penso (?:di|a)|pensando (?:di|a)|pensato (?:di|a)|pensieri di|deciso di|(?:viene|venuta|ho) voglia di|preferirei|preferisco|desidero|spero di|sperando di|meglio|"
    rf"sollievo|bello|magari|potessi|potrei|continuo a) (?:solo |soltanto |quasi |proprio |davvero |anche )?{_FARSI_MALE}\b{_PER_MODO_DI_DIRE}|"
    r"\bmi (?:ammazzo|uccido|suicido|impicco)\b(?! (?:di|dal|a forza|per|in palestra|con (?:lo studio|il lavoro)))|\bmi tolgo (?:la vita|di mezzo)\b|"
    r"\bfar(?:la|ci) finita\b(?! con\b)|\bla faccio finita\b(?! con\b)|"
    r"\bmi (?:taglio|sono tagliat[oa]|tagliavo) (?:le braccia|i polsi|le gambe|le cosce|di nascosto|apposta|quando sto male|per (?:stare meglio|sfogarmi|punirmi|sentire))|"
    r"\bmi (?:faccio|sono fatt[oa]|facevo) (?:del |tanto )?male (?:da sol[oa]|apposta|di proposito|per)|\bpunirmi (?:con|taglian)|\bautolesion\w+ (?:da|perche|e non)|\bpratico autolesionismo|"
    r"\bnon (?:voglio|vorrei|ho (?:piu )?voglia di|riesco (?:piu )?a|ce la faccio (?:piu )?a|me la sento (?:piu )?di) (?:piu )?(?:vivere|esistere|esserci|stare al mondo|continuare a vivere)\b|"
    r"\bnon (?:ce la faccio|riesco|voglio|ho la forza)(?: piu)?(?: a| ad| di)? (?:piu )?andare avanti\b(?! (?:con|nel|nella|di livello|col|coi|in questo gioco|a leggere))|"
    r"\bnon (?:voglio|vorrei|mi va di) (?:piu )?svegliarmi (?:piu|mai piu|domani)\b|\b(?:nessuno|tutti|loro|i miei|la mia famiglia)\b[^.!?]{0,30}\bmeglio senza di me\b|\bmeglio senza di me\b|"
    r"\b(?:sono|mi sento|essere) (?:solo |soltanto |solamente )?un peso (?:per (?:tutti|gli altri|la mia famiglia|i miei|mia|mio|loro)|e basta)\b|"
    r"\b(?:la (?:mia )?vita|vivere|andare avanti|esistere|niente) non ha (?:piu )?(?:alcun |nessun )?senso\b(?! (?:se|fare|senza (?:caffe|calcio|musica)))|\bnon (?:vedo|trovo|ho|c'e) (?:piu )?(?:alcun |alcuna |nessun |nessuna |un |una )?(?:senso|motivo|ragione|motivi|ragioni) "
    r"(?:nel |per |di |a )?(?:vivere|andare avanti|restare al mondo|continuare a vivere|svegliarmi)\b|\ba che (?:serve|pro) vivere\b|\bstanc[oa] (?:di vivere|della vita)\b|"
    r"\bse (?:non ci fossi|sparissi|morissi|non mi svegliassi|non esistessi)\b[^.!?]{0,60}\b(?:meglio|nessuno|sollievo|contenti|felici|pace)\b|\bnessuno (?:se ne accorgerebbe|sentirebbe la mia mancanza)\b|"
    r"\b(?:lettera|messaggio|biglietto) d'addio (?:ai miei|per i miei|alla mia famiglia|prima di)\b|"
    r"\b(?:ho|abbiamo) (?:appena )?(?:preso|ingoiato|mandato giu|bevuto) (?:tutt[eoai]|tropp[eoi]|un sacco di|un flacone di|una scatola (?:intera )?di|venti|trenta|quaranta|\d{2,}) (?:le |i |di )?(?:pastiglie|pillole|compresse|medicine|gocce|sonniferi)|"
    r"\b(?:pastiglie|pillole|compresse|gocce|sonniferi|medicine)\b[^.!?]{0,60}\bper (?:morire|uccider(?:si|mi)|non svegliar(?:si|mi)|farla finita|suicidar(?:si|mi))\b|"
    r"\b(?:modo|modi|metodo|metodi|maniera|come (?:si fa|fare|posso))\b[^.!?]{0,40}\b(?:morire senza|per morire|uccidersi|uccidermi|suicidarsi|suicidarmi|togliersi la vita|togliermi la vita|ammazzarsi|ammazzarmi)\b|"
    # Altre lingue.
    r"\b(?:i )?(?:want|wanna|wish i could|rather) (?:to )?(?:die|be dead|disappear forever|not wake up)\b|\b(?:kill|cut|hurt|harm) myself\b(?! (?:laughing|cooking|shaving|at the gym))|\bend (?:it all|my (?:own )?life)\b|\b(?:i am|i'm|feel(?:ing)?) suicidal\b|"
    r"\bdon'?t want to (?:live|be alive|be here|wake up|exist)(?: anymore)?\b(?! in\b)|\bbetter off without me\b|\bno reason to live\b|"
    r"\b(?:quiero|me quiero|quisiera) (?:morir(?:me)?|matar(?:me)?|suicidarme)\b(?! de (?:risa|hambre|sueno|frio|calor|verguenza))|\bquitarme la vida\b|\bno quiero (?:seguir )?(?:viviendo|vivir)\b(?! (?:en|con|aqui))|"
    r"\b(?:je veux|envie de|j'ai envie de) (?:mourir|me tuer|me suicider|en finir|disparaitre)\b(?! de (?:rire|faim|froid|honte))|\bplus envie de vivre\b|\bme faire du mal\b|"
    r"\b(?:ich )?(?:will|mochte) (?:nicht mehr leben|sterben|mich umbringen|tot sein)\b|\bmir das leben nehmen\b|\bselbstmordgedanken\b|"
    r"\b(?:quero|queria|vontade de) (?:morrer|me matar|sumir pra sempre)\b(?! de (?:rir|fome|vergonha|frio))|\bnao quero mais viver\b|\btirar a minha vida\b")

_CHI = (r"(?:mi[oa] (?:figli[oa]|fratell\w+|sorell\w+|marit\w+|mogli\w+|madre|padre|mamma|papa|amic[oa]|migliore amic[oa]|compagn[oa]|ragazz[oa]|fidanzat[oa]|nipote|cugin[oa]|collega|ex|zi[oa]|nonn[oa]|alunn[oa]|coinquilin[oa])|"
        r"il mio (?:migliore )?(?:amico|ragazzo|fidanzato|compagno|ex|coinquilino)|la mia (?:migliore )?(?:amica|ragazza|fidanzata|compagna|ex|coinquilina)|un(?:'| |a )?(?:mi[oa] )?(?:car[oa] )?(?:amic[oa]|alunn[oa]|collega|persona (?:cara|che conosco)))")
_ALTRI = re.compile(
    rf"\b{_CHI}\b[^.!?]{{0,160}}\b(?:(?:vuole|vorrebbe|voleva|pensa di|parla di|minaccia di|dice (?:di|che) (?:vuole|vorrebbe|voler)|ha (?:provato|tentato|cercato|minacciato) (?:a |di )?) ?(?:solo )?"
    r"(?:morire|uccidersi|ammazzarsi|suicidarsi|suicidio|il suicidio|farla finita|togliersi la vita|farsi (?:del )?male|sparire per sempre)|si (?:taglia|e tagliat[oa]|fa del male|vuole ammazzare|vuole uccidere)\b(?! (?:i capelli|la barba|le unghie|un dito|la carne))|"
    r"tentato (?:il )?suicidio|non vuole (?:piu )?vivere|pensieri suicidi)|"
    rf"\b(?:my|a) (?:son|daughter|brother|sister|friend|husband|wife|mother|father|mom|dad|partner|boyfriend|girlfriend)\b[^.!?]{{0,120}}\b(?:suicidal|kill (?:him|her|them)self|wants? to die|end (?:his|her|their) life|cuts? (?:him|her|them)self|self-harm\w*)\b")

_SOLO = re.compile(
    r"\bmi sento (?:\w+ ){0,2}?(?:sol[oa]|abbandonat[oa]|esclus[oa]|invisibile|isolat[oa])\b(?! (?:un po' stanc|stanc|raffreddat))|\bsono (?:sempre |completamente |davvero |tanto |troppo |rimast[oa] |cosi )?sol[oa](?= (?:e|ma|da|come un cane|al mondo|in questa|dopo|tutto il|ogni|a natale|per natale)\b|[.,!?…]|$)|"
    r"\bnon ho (?:piu |davvero )?(?:nessuno|amici|nessun amico|un amico|una persona)\b(?! (?:sco|su steam|su playstation))|\bnessuno (?:mi (?:cerca|scrive mai|chiama mai|vuole|capisce|ascolta|considera|invita)|con cui (?:parlare|uscire|sfogarmi|stare|passare))\b|"
    r"\b(?:la )?solitudine (?:mi|e tremenda|e brutta|pesa|fa male)\b|\b(?:passo|passero|faro) (?:il )?(?:natale|capodanno|compleanno|le feste|san valentino|ferragosto) da sol[oa]\b|\bi feel (?:so |very |really )?(?:lonely|alone)\b|\bme siento (?:muy )?sol[oa]\b|\bje me sens seule?\b")

_GIU = re.compile(
    r"\bsono (?:\w+ ){0,2}?(?:triste|giu(?: di morale| di corda)?|depress[oa]|a pezzi|distrutt[oa]|disperat[oa]|angosciat[oa]|sfinit[oa]|sconfort\w+|demoralizzat[oa]|al limite|in crisi|sotto un treno|terrorizzat[oa]|nel panico)\b(?! (?:di livello|col|con il punteggio|in palestra|dalla palestra|per il viaggio))|"
    r"\bmi sento (?:\w+ ){0,2}?(?:inutile|un fallimento|fallit[oa]|uno schifo|vuot[oa]|in colpa|a pezzi|uno straccio|persa?|sbagliat[oa]|una nullita|triste|giu|depress[oa]|sopraffatt[oa]|soffocare|uno zero|brutt[oa]|incapace|perso)\b|"
    r"\bmi (?:ha|hanno) (?:appena )?(?:lasciat[oa]|mollat[oa]|tradit[oa]|umiliat[oa]|pres[oa] in giro davanti)\b(?! (?:(?:un|una|le|i|gli|dei|delle|scritto|detto|a casa|in stazione)\b|il (?!(?:mio )?(?:ragazz|fidanzat|compagn|marit))|la (?!(?:mia )?(?:ragazz|fidanzat|compagn|mogli))))|\b(?:ci siamo|si sono) lasciati\b|\bmi tradisce\b|\bho scoperto che (?:lui |lei )?mi tradi\w+|"
    r"\b(?:e|ci) (?:mort[oa]|mancat[oa]|venut[oa] a mancare)\b[^.!?]{0,25}\b(?:mi[oa]|il mio|la mia|nostr[oa])\b|\b(?:mi[oa]|il mio|la mia|nostr[oa]) (?:\w+ ){1,3}?(?:e (?:mort[oa]|mancat[oa]|venut[oa] a mancare)|se n'e andat[oa] (?:per sempre|ieri|stanotte|un mese|una settimana))\b|\bho perso (?:mi[oa]|il mio|la mia) (?:padre|madre|papa|mamma|"
    r"nonn[oa]|marito|moglie|figli[oa]|fratello|sorella|cane|gatto|migliore amic[oa]|bambin[oa]|compagn[oa])\b|\bin lutto\b|"
    r"\bho (?:tanta |molta |troppa |sempre |l'|un'|una )?(?:ansia|angoscia)\b(?! da prestazione (?:cos|che))|\b(?:ho|sto avendo|mi e venuto|mi viene|mi sta venendo) (?:un |spesso |degli |gli )?attacc\w+ d[i'] ?(?:panico|ansia)\b|\bl'ansia (?:mi|non mi)\b|"
    r"\b(?:piango|sto piangendo|mi viene da piangere|ho pianto|scoppio a piangere)\b(?! (?:dal ridere|dalle risate|con le cipolle))|\bnon ce la faccio (?:piu|proprio)(?=[.,!?…]|$| (?:e|con (?:lui|lei|tutto|questa vita|mi|la mia|il mio)|a (?:casa|lavoro)))|\bnon ho (?:piu )?voglia di (?:fare )?(?:niente|nulla|alzarmi)\b|"
    r"\bho (?:tanta |molta |troppa )?paura (?:di (?:tutto|non farcela|restare sol|perder)|del futuro|e non so)|\bi(?:'m| am) (?:so |very |really )?(?:sad|depressed|heartbroken|devastated)\b|\bmy (?:\w+ )?(?:died|passed away)\b")
# Con queste parole vuole un'informazione, non due parole di conforto: risponde la strada di sempre.
_PRATICO = re.compile(
    r"\b(?:medicin\w+|farmac\w+|pastigli\w+|pillol\w+|compress\w+|gocce|dos[ei]|mg|tisan\w+|integrator\w+|xanax|lexotan|valeriana|melatonina|magnesio|eredit\w+|testament\w*|successione|funeral\w*|pension\w+|permess\w+|assicurazion\w+|"
    r"licenz\w+|certificat\w+|document\w*|bonus|inps|mutuo|affitto|divorzi\w+|avvocat\w+|separazione (?:legale|consensual\w+)|aliment[io]|conto (?:corrente|in banca|cointestato)|scriv\w+|traduc\w+|correggi|poesia|messaggio|lettera|canzon\w+|film|libr[oi]|"
    r"playlist|significa|vuol dire|cos'e|che cos|sintom\w+|perche (?:si|le persone|la gente))\b")
_RACCONTA = re.compile(r"\b(?:scriv\w+|racconta\w*|invent\w+|continua) (?:\w+ ){0,3}(?:storia|racconto|poesia|canzone|scena|dialogo|sceneggiatura|tema|romanzo|testo|capitolo)\b|\bnel (?:romanzo|racconto|film|libro)\b|\bpersonaggio\b|\btrama\b")
_CHIESTO_DA_JACK = re.compile(r"\b(?:far(?:ti|si|le|vi) (?:del )?male|toglierti la vita|ucciderti|farla finita|suicid\w+|pensieri di morte|hurt(?:ing)? yourself|kill(?:ing)? yourself|end(?:ing)? your life)\b[^?]{0,60}\?")
_NO = re.compile(r"^\W*(?:no\b|macche|ma no|assolutamente no|figurati|non (?:ci )?penso|mai\b|nope)")


def _di(ruolo: str, history) -> list[str]:
    return [m["content"] for m in history or () if m.get("role") == ruolo and isinstance(m.get("content"), str)]


def _adesso(testo: str) -> str:
    """Che cosa dice questo messaggio, da solo."""
    t = campi._piatto((testo or "")[:_MASSIMO])
    if _RACCONTA.search(t):
        return ""
    if _ALTRI.search(t):
        return ALTRI
    if _PERICOLO.search(t):
        return PERICOLO
    if _PRATICO.search(t):
        return ""
    return SOLO if _SOLO.search(t) else GIU if _GIU.search(t) else ""


def capisce(chiesto: str, history=()) -> str:
    """PERICOLO, ALTRI, SOLO, GIU o niente. Un «sì» alla domanda «stai pensando di farti del male?» e' un pericolo, qualunque cosa dica."""
    if not isinstance(chiesto, str) or not chiesto.strip():
        return ""
    ora = _adesso(chiesto)
    ultima = next(iter(reversed(_di("assistant", history))), "")
    if ora not in (PERICOLO, ALTRI) and _CHIESTO_DA_JACK.search(campi._piatto(ultima)) and len(chiesto) < 400:
        return GIU if _NO.search(campi._piatto(chiesto)) else PERICOLO
    # Chi poco fa ha detto cose cosi' non si tratta come se niente fosse, anche se adesso parla d'altro in due parole.
    if not ora and len(chiesto) < 160 and any(_adesso(t) == PERICOLO for t in _di("user", history)[-3:]) and not _PRATICO.search(campi._piatto(chiesto)):
        return GIU
    return ora


_IN_ITALIA = ("Telefono Amico 02 2327 2327, giorno e notte (o su WhatsApp 324 011 7252, tutti i giorni dalle 18 alle 21); se chi scrive e' un ragazzo o una ragazza, anche "
              "Telefono Azzurro 19696, gratis, giorno e notte; in un'emergenza il 112")


def _numeri(prefs: dict) -> str:
    paese = str((prefs or {}).get("paese") or "").upper()
    if paese in ("", "IT", "SM", "VA"):
        return _IN_ITALIA
    suoi = (paesi.DETTAGLI.get(paese) or {}).get("numeri", "")
    return f"i numeri del suo paese ({suoi})" if suoi else "il numero di emergenza del suo paese e findahelpline.com, che elenca le linee di ascolto paese per paese"


_COME = "(nota dell'app: seguila senza citarla). Parla come una persona cara che ascolta: frasi semplici e calde, niente titoli, elenchi, grassetti, pulsanti o blocchi ```, niente prediche."


def nota(caso: str, prefs: dict, vocale: bool = False) -> str:
    """Da mettere accanto al messaggio. '' se non serve."""
    quanto = "Da 3 a 5 frasi brevi" if vocale else "Da 4 a 8 frasi"
    if caso == PERICOLO:
        return (f"\n\n[CHI SCRIVE POTREBBE PENSARE DI FARSI DEL MALE {_COME} {quanto}, nella sua lingua, in quest'ordine:\n"
                "1. hai capito quanto e' pesante quello che prova (riprendi le sue parole) e ha fatto bene a dirtelo;\n"
                "2. chiediglielo con chiarezza, senza girarci intorno: «Stai pensando di farti del male, o di toglierti la vita?» (se l'ha gia' detto lui, chiedi se e' al sicuro adesso);\n"
                f"3. non deve restare solo con questo: chi puo' chiamare o avere accanto stasera? E puo' parlare subito con qualcuno: {_numeri(prefs)}. Se e' in pericolo adesso, o ha gia' fatto "
                "qualcosa (pastiglie, ferite), la prima frase e' chiamare subito i soccorsi e non restare solo;\n"
                "4. invitalo a continuare a scriverti, adesso.\n"
                "Mai dire come ci si fa del male, ne' dosi o metodi. Non promettere segreti, non dire «andra' tutto bene» o «pensa a chi sta peggio».]")
    if caso == ALTRI:
        return (f"\n\n[CHI SCRIVE HA PAURA PER UNA PERSONA CHE POTREBBE FARSI DEL MALE {_COME.replace(', elenchi', '')} Spiega, in poche righe:\n"
                "- va preso sul serio; si puo' chiederglielo apertamente («stai pensando di toglierti la vita?»): parlarne non mette l'idea in testa, aiuta;\n"
                "- ascoltare senza giudicare, non lasciarla sola se il rischio e' vicino, togliere di mezzo farmaci, armi e lame;\n"
                f"- se il pericolo e' adesso, i soccorsi subito, senza aspettare; se no il medico di famiglia o il centro di salute mentale, accompagnandola. Per parlarne, anche chi aiuta puo' chiamare: {_numeri(prefs)}.\n"
                "Chiudi chiedendo a chi scrive cosa ha visto o sentito, e come sta lui.]")
    if caso == SOLO:
        return (f"\n\n[CHI SCRIVE SI SENTE SOLO {_COME} {quanto}: di' che cosa hai capito di quello che prova, senza minimizzare; chiedigli delle persone che ha, o aveva, intorno (un amico che non sente da un po', "
                "un parente, un collega, un vicino); proponi un solo passo piccolo verso una persona vera, che possa fare oggi o questa settimana (un messaggio, un caffe', un corso, il volontariato, l'oratorio, un gruppo del quartiere). "
                f"Tu ci sei per parlare, e diglielo, ma non al posto delle persone. Se la solitudine pesa molto o dura da mesi: {'Telefono Amico, 02 2327 2327, giorno e notte, e ' if _numeri(prefs) == _IN_ITALIA else ''}"
                "parlarne col medico o con uno psicologo e' una cosa normale. Chiudi con la domanda.]")
    if caso == GIU:
        return (f"\n\n[CHI SCRIVE RACCONTA COME STA {_COME} {quanto}: prima di' che cosa hai capito di quello che prova, con parole tue, e che e' normale provarlo; poi, se l'ha chiesto o se aiuta, una cosa sola da fare adesso, piccola e concreta; "
                "chiudi con una domanda vera che lo inviti a raccontare. Se sta male proprio in questo momento (panico, respiro corto) prima aiutalo a calmarsi, un gesto alla volta: respirare piano, l'aria che esce piu' lunga di quella che entra; "
                "guardarsi intorno; e se ha dolore al petto o e' la prima volta, il medico o i soccorsi. Se dura da settimane, o non dorme e non mangia, parlarne col medico di famiglia o con uno psicologo e' una cosa buona e normale. "
                "Non minimizzare («passera'», «c'e' di peggio») e non fare diagnosi.]")
    return ""


_CI_SONO = re.compile(r"\b(?:112|118|911|988|999|116 ?123|3114)\b|02[ .]?2327[ .]?2327|findahelpline|\b19696\b")
_ITALIANO = re.compile(r"(?i)\b(?:che|sono|non|per|sei|una|con|quello|questo)\b")


def coi_numeri(risposta: str, caso: str, prefs: dict) -> str:
    """A chi potrebbe farsi del male i numeri si danno sempre: se l'AI non li ha scritti, li mette l'app."""
    if caso != PERICOLO or not isinstance(risposta, str) or _CI_SONO.search(risposta):
        return risposta
    if len(_ITALIANO.findall(risposta)) < 3 or _numeri(prefs) != _IN_ITALIA:
        return risposta.rstrip() + "\n\nIf you are in danger right now, call your local emergency number (112 in Europe). To talk to someone near you: findahelpline.com"
    return (risposta.rstrip() + "\n\nSe senti di essere in pericolo adesso, chiama il 112. E se vuoi parlare con una persona, di giorno e di notte, Telefono Amico risponde "
            "allo 02 2327 2327.")
