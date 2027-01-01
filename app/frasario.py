"""Le frasi che si chiedono sempre in un'altra lingua: saluti, viaggio, ristorante, auguri, emergenze (1/1/2027).

Solo queste, e solo se la frase e' tutta qui: «come si dice grazie in giapponese», «buongiorno in tedesco», «frasi utili in spagnolo». Il resto lo traduce l'AI, che legge il senso.
Nelle lingue scritte con altri caratteri accanto c'e' la pronuncia."""
from __future__ import annotations

import re

_LINGUE = {"inglese": "en", "francese": "fr", "spagnolo": "es", "tedesco": "de", "portoghese": "pt", "giapponese": "ja", "greco": "el"}
# italiano (anche detto in altri modi, dopo /) | inglese | francese | spagnolo | tedesco | portoghese | giapponese | greco
_RIGHE = """ciao/ciao quando arrivi | hello | salut | hola | hallo | olá | やあ (yaa) | γεια (ghia)
buongiorno/buon giorno | good morning | bonjour | buenos días | guten Morgen | bom dia | おはようございます (ohayō gozaimasu) | καλημέρα (kaliméra)
buonasera/buona sera | good evening | bonsoir | buenas noches; finché c'è luce, buenas tardes | guten Abend | boa noite; finché c'è luce, boa tarde | こんばんは (konbanwa) | καλησπέρα (kalispéra)
buonanotte/buona notte | good night | bonne nuit | buenas noches | gute Nacht | boa noite | おやすみなさい (oyasuminasai) | καληνύχτα (kaliníchta)
arrivederci | goodbye | au revoir | adiós | auf Wiedersehen | adeus | さようなら (sayōnara) | αντίο (adío)
a domani | see you tomorrow | à demain | hasta mañana | bis morgen | até amanhã | また明日 (mata ashita) | τα λέμε αύριο (ta léme ávrio)
grazie | thank you | merci | gracias | danke | obrigado (se parla un uomo), obrigada (una donna) | ありがとう (arigatō) | ευχαριστώ (efcharistó)
grazie mille/molte grazie/tante grazie | thank you very much | merci beaucoup | muchas gracias | vielen Dank | muito obrigado (un uomo), muito obrigada (una donna) | ありがとうございます (arigatō gozaimasu) | ευχαριστώ πολύ (efcharistó polí)
prego/di niente | you're welcome | de rien | de nada | bitte | de nada | どういたしまして (dō itashimashite) | παρακαλώ (parakaló)
per favore/per piacere | please | s'il vous plaît | por favor | bitte | por favor | お願いします (onegaishimasu) | παρακαλώ (parakaló)
scusa/scusi/mi scusi | sorry; per farsi notare, excuse me | excusez-moi | perdón | Entschuldigung | com licença | すみません (sumimasen) | συγγνώμη (signómi)
mi dispiace | I'm sorry | je suis désolé (un uomo), désolée (una donna) | lo siento | es tut mir leid | sinto muito | ごめんなさい (gomen nasai) | λυπάμαι (lipáme)
sì/si | yes | oui | sí | ja | sim | はい (hai) | ναι (ne)
no | no | non | no | nein | não | いいえ (iie) | όχι (óchi)
come stai | how are you? | comment vas-tu ? | ¿cómo estás? | wie geht es dir? | como você está? (Brasile), como estás? (Portogallo) | お元気ですか (o-genki desu ka) | τι κάνεις; (ti kánis?)
come ti chiami | what's your name? | comment t'appelles-tu ? | ¿cómo te llamas? | wie heißt du? | como você se chama? (Brasile), como te chamas? (Portogallo) | お名前は何ですか (o-namae wa nan desu ka) | πώς σε λένε; (pos se léne?)
piacere/piacere di conoscerti | nice to meet you | enchanté (un uomo), enchantée (una donna) | encantado (un uomo), encantada (una donna) | freut mich | prazer | はじめまして (hajimemashite) | χαίρω πολύ (chéro polí)
ti amo | I love you | je t'aime | te quiero; più forte, te amo | ich liebe dich | eu te amo (Brasile), amo-te (Portogallo) | 愛してる (aishiteru) | σ' αγαπώ (s'agapó)
ti voglio bene | I love you, che vale anche per amici e famiglia | je t'aime beaucoup | te quiero | ich hab dich lieb | gosto muito de você (Brasile), gosto muito de ti (Portogallo) | 大好きだよ (daisuki da yo) | σ' αγαπώ (s'agapó)
mi manchi | I miss you | tu me manques | te echo de menos; in America Latina, te extraño | du fehlst mir | sinto sua falta (Brasile), tenho saudades tuas (Portogallo) | 会いたい (aitai) | μου λείπεις (mu lípis)
buon compleanno/tanti auguri di buon compleanno | happy birthday! | joyeux anniversaire ! | ¡feliz cumpleaños! | alles Gute zum Geburtstag! | feliz aniversário! (Brasile), parabéns! (Portogallo) | お誕生日おめでとう (o-tanjōbi omedetō) | χρόνια πολλά (chrónia pollá)
buon natale | merry Christmas! | joyeux Noël ! | ¡feliz Navidad! | frohe Weihnachten! | feliz Natal! | メリークリスマス (merī kurisumasu) | καλά Χριστούγεννα (kalá Christúghenna)
buon anno/felice anno nuovo | happy new year! | bonne année ! | ¡feliz año nuevo! | frohes neues Jahr! | feliz ano novo! | あけましておめでとうございます (akemashite omedetō gozaimasu) | καλή χρονιά (kalí chroniá)
buona pasqua | happy Easter! | joyeuses Pâques ! | ¡feliz Pascua! | frohe Ostern! | feliz Páscoa! | ハッピーイースター (happī īsutā) | καλό Πάσχα (kaló Páscha)
buona fortuna/in bocca al lupo | good luck! | bonne chance ! | ¡buena suerte! | viel Glück! | boa sorte! | 頑張って (ganbatte) | καλή τύχη (kalí tíchi)
congratulazioni | congratulations! | félicitations ! | ¡felicidades! | herzlichen Glückwunsch! | parabéns! | おめでとうございます (omedetō gozaimasu) | συγχαρητήρια (sincharitíria)
buon viaggio | have a good trip! | bon voyage ! | ¡buen viaje! | gute Reise! | boa viagem! | 良い旅を (yoi tabi o) | καλό ταξίδι (kaló taxídi)
buon appetito | enjoy your meal! | bon appétit ! | ¡buen provecho! | guten Appetit! | bom apetite! | いただきます (itadakimasu), lo dice chi sta per mangiare | καλή όρεξη (kalí órexi)
cin cin | cheers! | santé ! | ¡salud! | prost! | saúde! | 乾杯 (kanpai) | στην υγειά μας (stin iyiá mas)
quanto costa | how much is it? | combien ça coûte ? | ¿cuánto cuesta? | wie viel kostet das? | quanto custa? | いくらですか (ikura desu ka) | πόσο κάνει; (póso káni?)
il conto per favore/il conto | the bill, please | l'addition, s'il vous plaît | la cuenta, por favor | die Rechnung, bitte | a conta, por favor | お会計お願いします (o-kaikei onegaishimasu) | τον λογαριασμό, παρακαλώ (ton loghariazmó, parakaló)
un tavolo per due | a table for two | une table pour deux | una mesa para dos | ein Tisch für zwei | uma mesa para dois | 二人です (futari desu) | ένα τραπέζι για δύο (éna trapézi ya dío)
sono allergico/sono allergico a | I'm allergic to… | je suis allergique à… | soy alérgico a… (un uomo), alérgica (una donna) | ich bin allergisch gegen… | sou alérgico a… (un uomo), alérgica (una donna) | …アレルギーがあります (… arerugī ga arimasu) | είμαι αλλεργικός σε… (íme aleryikós se…), una donna αλλεργική (aleryikí)
dov'è il bagno/dove è il bagno/dov'è la toilette | where is the toilet? | où sont les toilettes ? | ¿dónde está el baño? | wo ist die Toilette? | onde é o banheiro? (Brasile), onde é a casa de banho? (Portogallo) | トイレはどこですか (toire wa doko desu ka) | πού είναι η τουαλέτα; (pu íne i tualéta?)
dov'è la stazione/dove è la stazione | where is the station? | où est la gare ? | ¿dónde está la estación? | wo ist der Bahnhof? | onde é a estação? | 駅はどこですか (eki wa doko desu ka) | πού είναι ο σταθμός; (pu íne o stathmós?)
mi sono perso/mi sono persa | I'm lost | je suis perdu (un uomo), perdue (una donna) | estoy perdido (un uomo), perdida (una donna) | ich habe mich verlaufen | estou perdido (un uomo), perdida (una donna) | 道に迷いました (michi ni mayoimashita) | χάθηκα (cháthika)
non capisco | I don't understand | je ne comprends pas | no entiendo | ich verstehe nicht | não entendo | わかりません (wakarimasen) | δεν καταλαβαίνω (den katalavéno)
non parlo inglese | I don't speak English | je ne parle pas anglais | no hablo inglés | ich spreche kein Englisch | não falo inglês | 英語は話せません (eigo wa hanasemasen) | δεν μιλάω αγγλικά (den miláo angliká)
parli italiano/parla italiano | do you speak Italian? | parlez-vous italien ? | ¿habla italiano? | sprechen Sie Italienisch? | fala italiano? | イタリア語を話せますか (itaria-go o hanasemasu ka) | μιλάτε ιταλικά; (miláte italiká?)
parli inglese/parla inglese | do you speak English? | parlez-vous anglais ? | ¿habla inglés? | sprechen Sie Englisch? | fala inglês? | 英語を話せますか (eigo o hanasemasu ka) | μιλάτε αγγλικά; (miláte angliká?)
può ripetere/puoi ripetere | can you repeat that, please? | pouvez-vous répéter ? | ¿puede repetir? | können Sie das wiederholen? | pode repetir? | もう一度お願いします (mō ichido onegaishimasu) | μπορείτε να το επαναλάβετε; (boríte na to epanalávete?)
aiuto | help! | au secours ! | ¡socorro! | Hilfe! | socorro! | 助けて (tasukete) | βοήθεια (voíthia)
chiamate un'ambulanza/chiami un'ambulanza | call an ambulance! | appelez une ambulance ! | ¡llame a una ambulancia! | rufen Sie einen Krankenwagen! | chame uma ambulância! | 救急車を呼んでください (kyūkyūsha o yonde kudasai) | καλέστε ένα ασθενοφόρο (kaléste éna asthenofóro)
ho bisogno di un medico/ho bisogno di un dottore/mi serve un medico | I need a doctor | j'ai besoin d'un médecin | necesito un médico | ich brauche einen Arzt | preciso de um médico | 医者が必要です (isha ga hitsuyō desu) | χρειάζομαι γιατρό (chriázome yatró)
mi hanno rubato il portafoglio | my wallet has been stolen | on m'a volé mon portefeuille | me han robado la cartera | mein Geldbeutel wurde gestohlen | roubaram a minha carteira | 財布を盗まれました (saifu o nusumaremashita) | μου έκλεψαν το πορτοφόλι (mu éklepsan to portofóli)"""
_FRASI: dict[str, tuple[str, dict[str, str]]] = {}
for _riga in _RIGHE.split("\n"):
    _it, *_altre = [x.strip() for x in _riga.split(" | ")]
    for _come in _it.split("/"):
        _FRASI[_come] = (_it.split("/")[0], dict(zip(_LINGUE.values(), _altre)))
_UTILI = ("buongiorno", "buonasera", "arrivederci", "grazie", "prego", "per favore", "scusa", "sì", "no", "non capisco", "parli inglese", "quanto costa", "il conto per favore", "dov'è il bagno", "dov'è la stazione", "mi sono perso", "ho bisogno di un medico", "aiuto")
_Q = "|".join(_LINGUE)
_COME = re.compile(rf"(?:come (?:si|potrei|posso) (?:dice|dire|scrive)|traduci(?:mi)?|scrivi(?:mi)?|dimmi|come dico|che si dice per) [«\"“']?(.{{2,40}}?)[»\"”']? (?:in|al|allo) ({_Q})|[«\"“']?(.{{2,40}}?)[»\"”']? in ({_Q})|come (?:si|potrei|posso) (?:dice|dire) in ({_Q}) [«\"“']?(.{{2,40}}?)[»\"”']?|(?:traduci|traduzione) in ({_Q}):? [«\"“']?(.{{2,40}}?)[»\"”']?")
_TANTE = re.compile(rf"(?:dammi |dimmi |scrivimi |fammi |mi servono |le |delle |alcune )*(?:frasi|parole|espressioni) (?:utili |base |essenziali |da viaggio |per (?:il viaggio|viaggiare|turisti) |più usate )*(?:in |del |di )({_Q})(?: (?:per (?:il viaggio|viaggiare|turisti)|da viaggio|utili|base))?|frasario (?:di |in )?({_Q})")


def _maiuscola(x: str) -> str:
    return x[:2].upper() + x[2:] if x[:1] in "¡¿" else x[:1].upper() + x[1:]


def risposta(testo) -> str:
    if not isinstance(testo, str) or not 5 <= len(testo) <= 80 or "\n" in testo.strip():
        return ""
    t = " ".join(testo.replace("’", "'").split()).strip(" ?!.,").lower()
    if m := _TANTE.fullmatch(t):
        lingua = m[1] or m[2]
        return f"| Italiano | {_maiuscola(lingua)} |\n|---|---|\n" + "\n".join(f"| {_maiuscola(x)} | {_maiuscola(_FRASI[x][1][_LINGUE[lingua]])} |" for x in _UTILI)
    m = _COME.fullmatch(t)
    if not m:
        return ""
    cosa, lingua = (m[1], m[2]) if m[1] else (m[3], m[4]) if m[3] else (m[6], m[5]) if m[6] else (m[8], m[7])
    trovata = _FRASI.get(cosa.strip(" ?!.,"))
    if not trovata:
        return ""
    detto = trovata[1][_LINGUE[lingua]]
    corpo = re.match(r"(?:[^(;,]|;(?= \(|$))+(?:, (?:s'il|por|please|bitte|παρ)[^(;,]*)?", detto)[0].strip()
    return f"**{_maiuscola(corpo)}**" + detto[len(corpo):].rstrip() + ("" if detto[-1] in "!?…)" or corpo[-1] in "!?…;" and corpo == detto else ".")
