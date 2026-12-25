"""WhatsApp in qualunque lingua, non solo in italiano (25/12/2026).
- whatsapp_vista: la chat aperta, l'ultimo messaggio e di chi e', i non letti, i gruppi, foto e vocali, ore e giorni, chat fissate e silenziate;
- pc_veloce: un messaggio mandato dall'inizio alla fine con WhatsApp in inglese, spagnolo, tedesco…, e mai alla persona sbagliata;
- elementi: le note che il PC mette sull'elenco.
I nomi delle caselle in francese, tedesco, spagnolo e portoghese possono essere scritti in piu' modi: si provano tutti quelli conosciuti. Niente AI, niente PC, niente rete: elenchi finti."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             SECRET_KEY="k", OPENROUTER_API_KEY="", JACK_PERSONALE="")
import asyncio, pathlib, sys, time, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from app import elementi as E, parole_pc as P, pc_veloce as PV, whatsapp_vista as V

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else repr(extra)[:900]); ok &= bool(c)


def elenco(cerca, *righe, filtro="", casella="", tipo="riga", titolo="(3) WhatsApp - Google Chrome"):
    r = ([f"campo di testo: {cerca}"] if cerca else []) + ([f"pulsante: {filtro}"] if filtro else []) + [f"{tipo}: {x}" for x in righe] + ([f"campo di testo: {casella} [cursore qui]"] if casella else [])
    return f"Adesso, finestra «{titolo}» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(r, 16))


# ================================================================== i nomi delle caselle
for nome, chi in {
        "Digita un messaggio per Verdolini": ("Verdolini",), "Digita un messaggio": (), "Type a message": (), "Type a message to Marta": ("Marta",), "Type a message to group Football": ("group Football", "Football"),
        "Escribe un mensaje": (), "Escribe un mensaje para Marta": ("Marta",), "Escribe un mensaje a Marta": ("Marta",), "Escribe aquí un mensaje": (), "Écrivez un message à Marta": ("Marta",),
        "Entrez un message": (), "Saisissez un message pour le groupe Voisins": ("le groupe Voisins", "Voisins"), "Gib eine Nachricht ein": (), "Gib eine Nachricht an Marta ein": ("Marta",),
        "Nachricht an Marta schreiben": ("Marta",), "Nachricht eingeben": (), "Digite uma mensagem": (), "Digite uma mensagem para Marta": ("Marta",), "Escreva uma mensagem para o grupo Vizinhos": ("o grupo Vizinhos", "Vizinhos"),
        "Typ een bericht": (), "Skriv ett meddelande till Marta": ("Marta",), "Введите сообщение": (), "Napisz wiadomość do Marta": ("Marta",)}.items():
    chk(f"la casella dei messaggi: {nome}", P.a_chi_scrive(nome) == chi, P.a_chi_scrive(nome))
for nome in ("Search or start a new chat", "Search or start new chat", "Cerca o avvia una nuova chat", "Buscar un chat o iniciar uno nuevo", "Busca o inicia un nuevo chat", "Rechercher ou démarrer une discussion",
             "Rechercher ou démarrer une nouvelle discussion", "Suchen oder neuen Chat beginnen", "Suche oder beginne einen neuen Chat", "Pesquisar ou começar uma nova conversa", "Procurar ou iniciar nova conversa",
             "Zoek of begin een nieuw gesprek", "Поиск или новый чат", "Szukaj lub rozpocznij nowy czat", "Aratın veya yeni sohbet başlatın", "搜索或开始新聊天", "검색 또는 새 채팅 시작", "Ask Meta AI or Search"):
    chk(f"dove si cerca una chat: {nome}", P.cerca_una_chat(nome) and P.a_chi_scrive(nome) is None)
for nome in ("Cerca nella chat", "Search messages", "Search in chat", "Buscar mensajes en el chat nuevo", "Rechercher un emoji", "Address and search bar", "Barra degli indirizzi e di ricerca", "Search name or number", "Buscar", "Nachrichten suchen",
             "Digita un messaggio per Verdolini", "Type a message to New Chat", "Search GIFs in new chat"):
    chk(f"qui no: {nome}", not P.cerca_una_chat(nome))
for nome in ("Search or start a new chat", "Search messages", "Suchen", "Nome del gruppo", "Address and search bar", "Commento", "", "Message " * 60):
    chk(f"qui non si scrive a nessuno: {nome[:40]}", P.a_chi_scrive(nome) is None, P.a_chi_scrive(nome))

# ================================================================== lo stesso WhatsApp in sei lingue
# (cerca, filtro, casella, righe): Marta ha scritto (3 non letti), nel gruppo ha scritto Piero (1 non letto), Mamma un vocale ieri, a Verdolini ha scritto l'utente, un gruppo silenziato e fissato con un
# messaggio di lunedì, l'idraulico una foto con la data intera, Zoe sta scrivendo, a Ugo c'e' una bozza.
LINGUE = {
    "it": ("Cerca o avvia una nuova chat", "Da leggere 2", "Digita un messaggio per Verdolini", [
        "3 messaggi non letti Marta 21:40 a domani", "1 messaggio non letto gruppo Vicini 21:12 Piero :\xa0 il cane", "Mamma Ieri 0:08", "Verdolini 01:01 Tu :\xa0 tutto ok?",
        "Lettura lunedì Nora Verdi :\xa0 capitolo cinque Chat silenziata Chat fissata", "Idraulico 24/12/2026 Foto", "Zoe 12:05 sta scrivendo…", "Ugo 12:01 Bozza :\xa0 ti volevo"]),
    "en": ("Search or start a new chat", "Unread 2", "Type a message to Verdolini", [
        "3 unread messages Marta 9:40 PM a domani", "1 unread message group Vicini 9:12 PM Piero :\xa0 il cane", "Mamma Yesterday 0:08", "Verdolini 1:01 AM You :\xa0 tutto ok?",
        "Lettura Monday Nora Verdi :\xa0 capitolo cinque Muted chat Pinned chat", "Idraulico 12/24/2026 Photo", "Zoe 12:05 PM typing…", "Ugo 12:01 PM Draft :\xa0 ti volevo"]),
    "es": ("Buscar un chat o iniciar uno nuevo", "No leídos 2", "Escribe un mensaje para Verdolini", [
        "3 mensajes no leídos Marta 9:40 p.\xa0m. a domani", "1 mensaje no leído grupo Vicini 21:12 Piero :\xa0 il cane", "Mamma Ayer 0:08", "Verdolini 1:01 a.\u202fm. Tú :\xa0 tutto ok?",
        "Lettura lunes Nora Verdi :\xa0 capitolo cinque Chat silenciado Chat fijado", "Idraulico 24/12/2026 Foto", "Zoe 12:05 escribiendo…", "Ugo 12:01 Borrador :\xa0 ti volevo"]),
    "fr": ("Rechercher ou démarrer une discussion", "Non lues 2", "Écrivez un message à Verdolini", [
        "3 messages non lus Marta 21:40 a domani", "1 message non lu groupe Vicini 21:12 Piero :\xa0 il cane", "Mamma Hier 0:08", "Verdolini 01:01 Vous :\xa0 tutto ok?",
        "Lettura lundi Nora Verdi :\xa0 capitolo cinque Discussion en sourdine Discussion épinglée", "Idraulico 24/12/2026 Photo", "Zoe 12:05 écrit…", "Ugo 12:01 Brouillon :\xa0 ti volevo"]),
    "de": ("Suchen oder neuen Chat beginnen", "Ungelesen 2", "Nachricht an Verdolini schreiben", [
        "3 ungelesene Nachrichten Marta 21:40 a domani", "1 ungelesene Nachricht Gruppe Vicini 21:12 Piero :\xa0 il cane", "Mamma Gestern 0:08", "Verdolini 01:01 Du :\xa0 tutto ok?",
        "Lettura Montag Nora Verdi :\xa0 capitolo cinque Stummgeschalteter Chat Angehefteter Chat", "Idraulico 24.12.2026 Foto", "Zoe 12:05 schreibt…", "Ugo 12:01 Entwurf :\xa0 ti volevo"]),
    "pt": ("Pesquisar ou começar uma nova conversa", "Não lidas 2", "Digite uma mensagem para Verdolini", [
        "3 mensagens não lidas Marta 21:40 a domani", "1 mensagem não lida grupo Vicini 21:12 Piero :\xa0 il cane", "Mamma Ontem 0:08", "Verdolini 01:01 Você :\xa0 tutto ok?",
        "Lettura segunda-feira Nora Verdi :\xa0 capitolo cinque Conversa silenciada Conversa fixada", "Idraulico 24/12/2026 Foto", "Zoe 12:05 digitando…", "Ugo 12:01 Rascunho :\xa0 ti volevo"]),
}
for k, (cerca, filtro, casella, righe) in LINGUE.items():
    for dove, tipo in (("Windows e sito", "riga"), ("Mac", "voce di elenco")):
        v = V.vista(elenco(cerca, *righe, filtro=filtro, casella=casella, tipo=tipo))
        c = {x.nome: x for x in v.chat}
        chk(f"{k}, {dove}: le otto chat coi nomi giusti", list(c) == ["Marta", "Vicini", "Mamma", "Verdolini", "Lettura", "Idraulico", "Zoe", "Ugo"], list(c))
        chk(f"{k}, {dove}: la lingua si capisce dalle caselle, e la chat aperta e' Verdolini", V.lingue(elenco(cerca, casella=casella)) == {k} and v.aperta == "Verdolini" and not v.dedotta and v.casella[1] == casella,
            (V.lingue(elenco(cerca, casella=casella)), v.aperta))
        chk(f"{k}, {dove}: i non letti", v.da_leggere == 2 and v.filtro == filtro and [(x.nome, x.non_letti, x.gruppo) for x in v.chat if x.non_letti] == [("Marta", 3, False), ("Vicini", 1, True)], (v.da_leggere, v.filtro))
        chk(f"{k}, {dove}: chi ha scritto per ultimo", c["Verdolini"].mio and c["Verdolini"].testo == "tutto ok?" and not c["Marta"].mio and c["Marta"].testo == "a domani" and c["Vicini"].autore == "Piero"
            and c["Vicini"].testo == "il cane" and [x.nome for x in v.chat if x.mio] == ["Verdolini"], (c["Verdolini"], c["Vicini"]))
        chk(f"{k}, {dove}: un gruppo silenziato e fissato, un vocale, una foto", c["Lettura"].testo == "capitolo cinque" and c["Lettura"].gruppo and "vocale" in c["Mamma"].cosa() and c["Idraulico"].cosa() == "una foto",
            (c["Lettura"], c["Mamma"].cosa(), c["Idraulico"].cosa()))
        chk(f"{k}, {dove}: «sta scrivendo» e una bozza non sono l'ultimo messaggio", c["Zoe"].scrive and c["Ugo"].bozza and "stanno scrivendo" in V.ultimo_messaggio(c["Zoe"]) and "BOZZA" in V.ultimo_messaggio(c["Ugo"])
            and not any(x.scrive or x.bozza for x in v.chat if x.nome not in ("Zoe", "Ugo")), (c["Zoe"], c["Ugo"]))
    n = V.nota(elenco(cerca, *righe, filtro=filtro, casella=casella), "Marta?")
    chk(f"{k}: la nota per l'AI dice le stesse cose", "in «Verdolini» l'ultimo messaggio l'ha scritto l'utente" in n and "in «Marta» l'ultimo messaggio l'ha scritto Marta" in n and "«a domani» [NON ancora letto: 3]" in n
        and "In tutto 4 in 2 chat" in n, n)
    n = V.nota(elenco(cerca, *righe[2:4], filtro=filtro), "")
    chk(f"{k}: se i non letti sono piu' in basso si dice quale pulsante cliccare", f"«{filtro}» conta le CHAT" in n and f"clicca «{filtro}»" in n, n)

# ---------------------------------------------------------------- le domande nelle altre lingue
CON = lambda k: elenco(LINGUE[k][0], *LINGUE[k][3], filtro=LINGUE[k][1], casella=LINGUE[k][2])  # noqa: E731
for k, domanda in {"en": "what did Marta write?", "es": "¿qué me ha escrito Marta?", "fr": "que m'a écrit Marta ?", "de": "was hat Marta geschrieben?", "pt": "o que a Marta escreveu?"}.items():
    n = V.nota(CON(k), domanda)
    chk(f"{domanda} → e' una risposta, e quelli prima si guardano", "questa E' la risposta" in n and "«a domani» [NON ancora letto: 3]" in n and "se all'utente servono quelli prima" in n, n)
for k, domanda in {"en": "do I have unread messages?", "es": "¿tengo mensajes sin leer?", "fr": "j'ai des messages non lus ?", "de": "habe ich ungelesene Nachrichten?", "pt": "tenho mensagens não lidas?"}.items():
    chk(f"{domanda} → chi non ne ha si dice in chiaro", "gia' letto: qui nessun messaggio non letto" in V.nota(CON(k), domanda + " Mamma"), V.nota(CON(k), domanda + " Mamma"))
for t in ("text Marta: hi, and tell me what she replies", "escribe a Marta: hola y dime qué responde", "écris à Marta : salut, et dis-moi ce qu'elle répond", "schreib Marta: hallo und sag mir, was sie antwortet",
          "escreve à Marta: oi e me diz o que ela responde", "manda ciao a Marta e aspetta la risposta"):
    chk(f"vuole anche la risposta: {t}", V.vuole_la_risposta(t))
for t in ("text Marta: hi", "tell me a story", "dime la hora", "dis-moi l'heure", "was hat Marta geschrieben?", "scrivi a Marta: ciao"):
    chk(f"qui no: {t}", not V.vuole_la_risposta(t))
v = V.vista(elenco("Search or start a new chat", "The boys 9:00 PM Ugo :\xa0 ok", "Marco Rossi 9:01 PM hi", "Los primos 9:02 PM hola", "Open Space 9:03 PM hi"))
chk("«Marco» detto a meta' si riconosce, «the», «los» e «open» no", list(V.quasi_nominate(v, "open whatsapp and tell me what Marco and the others wrote, los mensajes")) == ["Marco"],
    V.quasi_nominate(v, "open whatsapp and tell me what Marco and the others wrote, los mensajes"))

# ================================================================== le altre lingue: la forma e' la stessa
ALTRE = {
    "nl": ("Zoek of begin een nieuw gesprek", "Ongelezen 2", "Typ een bericht aan Marta", ["3 ongelezen berichten Marta 21:40 A", "Mamma Gisteren 0:08", "Verdolini 01:01 Jij :\xa0 B", "Club maandag Nora :\xa0 C Gedempt gesprek"]),
    "sv": ("Sök eller starta en ny chatt", "Olästa 2", "Skriv ett meddelande till Marta", ["3 olästa meddelanden Marta 21:40 A", "Mamma i går 0:08", "Verdolini 01:01 Du :\xa0 B", "Klubb måndag Nora :\xa0 C"]),
    "pl": ("Szukaj lub rozpocznij nowy czat", "Nieprzeczytane 2", "Napisz wiadomość do Marta", ["3 nieprzeczytane wiadomości Marta 21:40 A", "Mamma wczoraj 0:08", "Verdolini 01:01 Ty :\xa0 B", "Klub poniedziałek Nora :\xa0 C"]),
    "ru": ("Поиск или новый чат", "Непрочитанные 2", "Введите сообщение для Marta", ["3 непрочитанных сообщения Marta 21:40 A", "Mamma вчера 0:08", "Verdolini 01:01 Вы :\xa0 B", "Клуб понедельник Nora :\xa0 C"]),
    "tr": ("Aratın veya yeni sohbet başlatın", "Okunmamış 2", "Marta kişisine bir mesaj yazın", ["3 okunmamış mesaj Marta 21:40 A", "Mamma dün 0:08", "Verdolini 01:01 Siz :\xa0 B", "Kulüp pazartesi Nora :\xa0 C"]),
    "hu": ("Keresés vagy új csevegés indítása", "Olvasatlan 2", "Írj üzenetet Marta részére", ["3 olvasatlan üzenet Marta 21:40 A", "Mamma tegnap 0:08", "Verdolini 01:01 Ön :\xa0 B", "Klub hétfő Nora :\xa0 C"]),
    "ar": ("البحث عن دردشة أو بدء دردشة جديدة", "غير مقروءة 2", "اكتب رسالة إلى Marta", ["\u200f3 رسائل غير مقروءة \u2068Marta\u2069 9:40 م A", "Mamma أمس 0:08", "\u200eVerdolini\u200e 1:01 ص أنت :\xa0 B", "النادي الاثنين Nora :\xa0 C"]),
    "he": ("חיפוש או התחלת צ'אט חדש", "לא נקראו 2", "הקלדת הודעה אל Marta", ["3 הודעות שלא נקראו Marta 21:40 A", "Mamma אתמול 0:08", "Verdolini 1:01 את/ה :\xa0 B", "מועדון יום שני Nora :\xa0 C"]),
    "hi": ("खोजें या नई चैट शुरू करें", "अपठित 2", "Marta को मैसेज टाइप करें", ["3 अपठित मैसेज Marta 9:40 pm A", "Mamma बीता कल 0:08", "Verdolini 1:01 am आप :\xa0 B", "क्लब सोमवार Nora :\xa0 C"]),
    "ja": ("検索または新規チャットを開始", "未読 2", "Martaへのメッセージを入力", ["3件の未読メッセージ Marta 21:40 A", "Mamma 昨日 0:08", "Verdolini 1:01 あなた :\xa0 B", "読書会 月曜日 Nora :\xa0 C"]),
    "zh": ("搜索或开始新聊天", "未读 2", "输入消息给 Marta", ["3条未读消息 Marta 下午9:40 A", "Mamma 昨天 0:08", "Verdolini 上午1:01 你 :\xa0 B", "读书会 星期一 Nora :\xa0 C"]),
    "ko": ("검색 또는 새 채팅 시작", "읽지 않음 2", "Marta 님에게 메시지 입력", ["읽지 않은 메시지 3개 Marta 오후 9:40 A", "Mamma 어제 0:08", "Verdolini 오전 1:01 나 :\xa0 B", "독서 월요일 Nora :\xa0 C"]),
}
for k, (cerca, filtro, casella, righe) in ALTRE.items():
    t = elenco(cerca, *righe, filtro=filtro, casella=casella)
    v = V.vista(t)
    chk(f"{k}: quattro chat, chi ha scritto, i non letti, la chat aperta", V.lingue(t) == {k} and [(c.testo, c.mio, c.autore, c.non_letti) for c in v.chat] == [("A", False, "", 3), ("0:08", False, "", 0), ("B", True, "", 0), ("C", False, "Nora", 0)]
        and [c.nome for c in v.chat][:3] == ["Marta", "Mamma", "Verdolini"] and v.aperta == "Marta" and v.da_leggere == 2 and v.filtro == filtro, (V.lingue(t), v))
chk("tutte le lingue di Jack hanno i loro nove giorni e un «Tu»", all(len(set(V._GIORNI[k].values())) == 9 and V._TU[k] for k in V._LINGUE), [k for k in V._LINGUE if len(set(V._GIORNI[k].values())) != 9])

# ================================================================== forme difficili
NUOVA = "Search or start a new chat"
una = lambda riga, cerca=NUOVA, casella="": (V.vista(elenco(cerca, riga, casella=casella)).chat or [None])[0]  # noqa: E731
for riga, atteso in {
        "Marta 21:40 24.12.2026 va bene": ("Marta", "21:40", "24.12.2026 va bene"), "Marta 2026-12-24 ok": ("Marta", "2026-12-24", "ok"), "Marta 12/24/26 ok": ("Marta", "12/24/26", "ok"), "Marta 12:05 am": ("Marta", "12:05 am", ""),
        "+39 333 123 4567 9:39 AM hello": ("+39 333 123 4567", "9:39 AM", "hello"), "Bob :) 12:30 PM hi": ("Bob :)", "12:30 PM", "hi"), "Marta 9:40 PM Note: buy bread": ("Marta", "9:40 PM", "Note: buy bread"),
        "Team Sunday 9:10 PM Nora Verdi :\xa0 ok": ("Team Sunday", "9:10 PM", "ok"), "Marta Monday look at the muted chat": ("Marta", "Monday", "look at the muted chat"),
        "Marta 9:40 PM see you Muted chat For more options, press left or right arrow key to access context menu": ("Marta", "9:40 PM", "see you"),
        "Marta 9:40 PM for more options, call me": ("Marta", "9:40 PM", "for more options, call me")}.items():
    c = una(riga)
    chk(f"riga: {riga[:60]}", c and (c.nome, c.ora, c.testo) == atteso, c)
c = una("Marta 9:40 am Montag geht es", "Suchen oder neuen Chat beginnen")
chk("in tedesco «9:40 am Montag» e' un messaggio che comincia con «am»", (c.ora, c.testo) == ("9:40", "am Montag geht es"), c)
c = una("Marta 21:40 Rappel : demain à 9h", "Rechercher ou démarrer une discussion")
chk("in francese «Rappel : demain» e' un messaggio, non uno che si chiama Rappel", not c.autore and not c.gruppo and c.testo == "Rappel : demain à 9h", c)
c = una("Amici 9:40 PM Ty :\xa0 hello")
chk("in inglese «Ty» e' uno del gruppo", c.autore == "Ty" and not c.mio, c)
chk("…in polacco sono io", una("Amici 21:40 Ty :\xa0 hello", "Szukaj lub rozpocznij nowy czat").mio)
chk("senza le caselle la lingua non si sa: un nome che sembra un giorno resta nel nome", una("Black Friday 9:10 PM ci siete?", "").nome == "Black Friday" and una("Jack Ma 21:40 hi there", "").nome == "Jack Ma")
c = una("Marta 9:40 PM hello (scelta) [cursore qui]")
chk("lo stato della riga non finisce nel messaggio", c.testo == "hello", c)
v = V.vista(elenco(NUOVA, "Marta 9:40 PM hello (scelta)", "Ugo 9:39 PM hi", casella="Type a message"))
chk("la casella non dice il nome: la chat aperta e' la riga scelta, ma e' solo un'ipotesi", v.aperta == "Marta" and v.dedotta and v.casella[1] == "Type a message", v)
v = V.vista(elenco("Keresés vagy új csevegés indítása", "Anna 21:40 szia", "Anna Rossi 21:39 szia", casella="Írj üzenetet Anna Rossi részére"))
chk("in una forma mai vista vale il nome piu' lungo", v.aperta == "Anna Rossi" and v.dedotta, v.aperta)
v = V.vista(elenco("Keresés vagy új csevegés indítása", "Ann 21:40 szia", casella="Írj üzenetet Anna részére"))
chk("…e un pezzo di nome non basta", not v.aperta and not v.casella, v)
v = V.vista(elenco(NUOVA, "Anna 21:40 hi", casella="Search messages with Anna"))
chk("«Search messages with Anna» non e' la casella dove si scrive", not v.casella, v)
chk("un'altra finestra non e' WhatsApp", V.vista(elenco(NUOVA, "Marta 9:40 PM hello", titolo="Inbox - Mail")) is None)
chk("«राम» e «रीम» sono due persone, e «Mamma ❤️» e' Mamma", V._piano("राम") != V._piano("रीम") and V._piano("Mamma ❤️") == "mamma")

# ================================================================== le note che mette il PC
def el(t, n, x=300, c=False):
    return {"t": t, "n": n, "x": x, "y": 0, "p": False, "v": "", "c": c}


for k, (chat, tu, stato) in {"en": ("Chats", "You", "Status"), "es": ("Chats", "Tú", "Estado"), "de": ("Chats", "Du", "Status"), "fr": ("Discussions", "Vous", "Statut"), "pt": ("Conversas", "Você", "Status")}.items():
    barra, (cerca, _f, casella, righe) = [el("Button", chat, 41), el("Button", stato, 41), el("Button", tu, 41)], LINGUE[k]
    t = E.formatta({"finestra": "WhatsApp - Google Chrome", "elementi": [*barra, el("Edit", cerca), *(el("DataItem", r) for r in righe)]})
    chk(f"{k}: il profilo e le sezioni non sono chat, e la ricerca si chiama col suo nome", f"pulsante: {tu} [= il TUO profilo" in t and f"pulsante: {stato} [= sezione dell'app" in t and f"nel campo «{cerca}»" in t, t[-900:])
    t = E.formatta({"finestra": "WhatsApp - Google Chrome", "elementi": [*barra, el("Edit", cerca), *(el("DataItem", r) for r in righe), el("Edit", casella, 700, True)]})
    chk(f"{k}: con una chat aperta dice quale, e com'e' scritto «Tu»", "(Chat aperta: «Verdolini»" in t and f"con «{tu}:»" in t, t[-900:])
    chk(f"{k}: …e dal PC al server arriva tutto", V.vista(t) and V.vista(t).aperta == "Verdolini" and len(V.vista(t).chat) == 8, V.vista(t))
    t = E.formatta({"finestra": "WhatsApp - Google Chrome", "elementi": [*barra, el("Edit", "Name")]})
    chk(f"{k}: in un'altra sezione dice dove tornare", f"«{chat}» nella barra a sinistra" in t, t[-600:])

# ================================================================== un messaggio mandato, dall'inizio alla fine
PV.PAUSA = 0


class WhatsApp:
    """WhatsApp finto in una lingua. casella: come si chiama il campo dei messaggi («{}» = il nome). sbaglia: cliccando una riga ne apre un'altra."""
    def __init__(s, cerca, casella, chat="Chats", tu="You", rubrica=("Marta", "Marta Bianchi", "Ugo", "Mamá"), aperta="", sezione=False, sbaglia="", accesso=""):
        s.nomi, s.rubrica, s.aperta, s.sezione, s.sbaglia, s.accesso = (cerca, casella, chat, tu), rubrica, aperta, sezione, sbaglia, accesso
        s.scritto, s.mandati, s.verificata = "", [], None

    def leggi(s):
        cerca, casella, chat, tu = s.nomi
        e = [el("Button", chat, 41), el("Button", tu, 41)]
        if s.accesso:
            e = [el("Text", s.accesso)]
        elif not s.sezione:
            e += [el("Edit", cerca)] + [el("DataItem", f"{n} 21:40 ok") for n in s.rubrica if s.scritto.lower() in PV._liscio(n.lower())]
        if s.aperta:
            e.append(el("Edit", casella.format(s.aperta), 700, True))
        return E.formatta({"finestra": "WhatsApp", "elementi": e}, dopo=True)

    async def esegui(s, stato, nome, a):
        cerca, casella, chat, _tu = s.nomi
        if nome == "pc_clicca_elemento":
            if a["nome"] == chat:
                s.sezione = False
            else:
                s.aperta = s.sbaglia or next(n for n in sorted(s.rubrica, key=len, reverse=True) if a["nome"].startswith(n))
        if nome == "pc_scrivi_testo":
            if a["nome"] == cerca:
                s.scritto = PV._liscio(a["testo"].lower())
            else:
                assert a["nome"] == casella.format(s.aperta), a
                s.verificata = stato.get("chat_verificata")
                s.mandati.append((s.aperta, a["testo"], a["manda_a"]))
                stato["mandato_davvero"] = True
                return "MESSAGGIO MANDATO.\n" + s.leggi()
        return s.leggi()

    def manda(s, a, testo="arrivo", **stato):
        s.stato = {"user_message": f"scrivi a {a}: {testo}", **stato}
        s.detto = asyncio.run(PV.messaggio(s.stato, {"a": a, "testo": testo}, s.esegui))
        return s


for k, (cerca, _f, casella, _r) in {**LINGUE, **ALTRE}.items():
    modello = casella.replace("Verdolini", "{}").replace("Marta", "{}")
    w = WhatsApp(cerca, modello).manda("Marta")
    sicura = P.a_chi_scrive(casella) not in (None, ())
    chk(f"{k}: mandato a Marta e non a Marta Bianchi" + ("" if sicura else " (la casella e' in una forma nuova: niente «verificata», decide la conferma)"),
        w.mandati == [("Marta", "arrivo", "Marta su WhatsApp")] and w.verificata == ("Marta" if sicura else "") and w.stato["messaggio_esito"]["esito"] == "mandato", (w.mandati, w.verificata, w.detto[:300]))
EN, ES = LINGUE["en"][0], LINGUE["es"][0]
w = WhatsApp(EN, "Type a message to {}", aperta="Ugo").manda("Marta")
chk("c'era aperta un'altra chat: si cambia", w.mandati == [("Marta", "arrivo", "Marta su WhatsApp")], w.mandati)
w = WhatsApp(EN, "Type a message to {}", aperta="Ugo", sbaglia="Ugo").manda("Marta")
chk("cliccando si apre la chat di un altro: non si manda", not w.mandati and w.detto.startswith("NON MANDATO"), (w.mandati, w.detto[:200]))
w = WhatsApp("Keresés vagy új csevegés indítása", "Írj üzenetet {} részére", aperta="Ugo", sbaglia="Ugo").manda("Marta")
chk("…neanche se la casella e' in una forma nuova", not w.mandati and w.detto.startswith("NON MANDATO"), (w.mandati, w.detto[:200]))
w = WhatsApp(EN, "Type a message").manda("Marta")
chk("la casella non dice il nome: si manda, ma non risulta controllato", w.mandati == [("Marta", "arrivo", "Marta su WhatsApp")] and w.verificata == "", (w.mandati, w.verificata))
w = WhatsApp(EN, "Write something nice").manda("Marta")
chk("una casella che non si riconosce: non si manda, continua l'AI", not w.mandati and "non trovo la casella per scrivere" in w.detto, w.detto[:200])
w = WhatsApp(EN, "Type a message to {}", sezione=True).manda("Marta")
chk("era nel profilo: torna alle chat e manda", w.mandati == [("Marta", "arrivo", "Marta su WhatsApp")], (w.mandati, w.detto[:200]))
w = WhatsApp(ES, "Escribe un mensaje para {}").manda("mama")
chk("«mama» senza accento e' Mamá", w.mandati == [("Mamá", "arrivo", "Mamá su WhatsApp")], (w.mandati, w.detto[:200]))
w = WhatsApp(ES, "Escribe un mensaje para {}", rubrica=("José", "Jose")).manda("Jose")
chk("…ma se c'e' chi si chiama proprio cosi' e' lui", w.mandati == [("Jose", "arrivo", "Jose su WhatsApp")], w.mandati)
w = WhatsApp(EN, "Type a message to {}", rubrica=("Marco Rossi", "Marco Verdi")).manda("Marco")
chk("due Marco: si chiede quale", not w.mandati and w.stato["messaggio_esito"]["quali"] == ["Marco Rossi", "Marco Verdi"], w.detto[:200])
w = WhatsApp(EN, "Type a message to {}", rubrica=("Ugo",)).manda("Marta")
chk("Marta non c'e': non si manda", not w.mandati and w.stato["messaggio_esito"]["esito"] == "non_trovata", w.detto[:200])
chk("il pulsante delle chat, non «archiviate»", PV._PULSANTE_CHAT.search("3. pulsante: Conversas arquivadas\n4. pulsante: Conversas [= sezione dell'app, non una chat]").group(1) == "4")
w = WhatsApp("Something new", "Type a message to {}", rubrica=("Ugo", "Here is the QR code"), aperta="Ugo").manda("Marta")
chk("«QR code» in un messaggio non e' la pagina dell'accesso", w.stato["messaggio_esito"]["esito"] == "errore" and not w.mandati, w.stato["messaggio_esito"])
for scritta in ("Scan the QR code with your phone", "Escanea el código QR", "Scannez le code QR", "Scanne den QR-Code", "Escaneie o QR code", "Отсканируйте QR-код", "扫描二维码"):
    w = WhatsApp(EN, "Type a message to {}", accesso=scritta).manda("Marta")
    chk(f"WhatsApp chiede l'accesso: {scritta}", not w.mandati and w.stato["messaggio_esito"]["esito"] == "accesso", w.detto[:200])

# ================================================================== testi enormi: niente si blocca
GRANDI = ["1. riga: " + "a" * 200_000, "1. riga: " + "3 unread messages " * 9000, "1. riga: " + "Marta 21:40 " * 15000, "1. riga: " + ":" * 100_000, "1. riga: " + "Muted chat " * 15000, "1. riga: " + " " * 100_000 + "x",
          "1. campo di testo: " + "Type a message to " * 9000, "1. campo di testo: " + "search " * 25000, "1. campo di testo: " + "a " * 100_000, "9" * 100_000 + ". riga: x", "1. riga: " + "9" * 5000 + " unread messages Marta 21:40",
          "\n".join(f"{i}. riga: 3 unread messages Marta{i} 9:40 PM hello" for i in range(1500)), "\n" * 100_000, "1. pulsante: Unread " + "9" * 50_000, "1. riga: " + "राम " * 30_000]
for g in GRANDI:
    t0 = time.process_time()
    V.nota("finestra «WhatsApp»\n" + g, g[:20_000]); V.lingue(g); V.ricerca(g); V.casella(g); PV.scegli_chat(g, "Marta"); PV._SENZA_ACCESSO.search(g); PV._PULSANTE_CHAT.search(g); V.senza_non_letti(g); V.scritto_da_me(g)
    s = time.process_time() - t0
    chk(f"testo enorme: {g[:40]!r} ({s:.1f} s)", s < 2.5)
for f in (P.a_chi_scrive, P.cerca_una_chat):
    t0 = time.process_time()
    for parola in ("a ", "type ", "message ", "to ", "group ", "search ", "new ", "chat ", "Nachricht an ", " ", "é", "を"):
        f(parola * 50_000)
    chk(f"nomi enormi: {f.__name__}", time.process_time() - t0 < 1, time.process_time() - t0)

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
