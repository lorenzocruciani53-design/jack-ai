"""WhatsApp in qualunque lingua, non solo in italiano (25/12/2026).
- whatsapp_vista: la chat aperta, l'ultimo messaggio e di chi e', i non letti, i gruppi, foto e vocali, ore e giorni, chat fissate e silenziate;
- pc_veloce: un messaggio mandato dall'inizio alla fine con WhatsApp in inglese, spagnolo, tedesco…, e mai alla persona sbagliata;
- elementi: le note che il PC mette sull'elenco.
- messaggi_lingue: «text Mum: I'm running late» e le altre richieste, quelle che si capiscono da sole e quelle che vanno lasciate all'AI;
I nomi delle caselle in francese, tedesco, spagnolo e portoghese possono essere scritti in piu' modi: si provano tutti quelli conosciuti. Niente AI, niente PC, niente rete: elenchi finti."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             SECRET_KEY="k", OPENROUTER_API_KEY="", JACK_PERSONALE="")
import asyncio, pathlib, sys, time, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from app import azioni_pc as A, elementi as E, messaggi_lingue as M, parole_pc as P, pc_veloce as PV, whatsapp_vista as V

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

# ================================================================== le richieste: «text Mum: I'm running late»
SI = {   # la richiesta: (a chi, il testo, e' un gruppo)
    "en": {"text Mum: I'm running late": ("Mum", "I'm running late", False), "Text Anna: hi": ("Anna", "hi", False), "text mum: on my way": ("mum", "on my way", False), "hey Jack, please text Dad: running late, start without me": ("Dad", "running late, start without me", False),
           "can you text Priya: see you at 8?": ("Priya", "see you at 8?", False), "message Anna: are you home?": ("Anna", "are you home?", False), "WhatsApp Anna: hi": ("Anna", "hi", False), "text Verdolini on WhatsApp: ok": ("Verdolini", "ok", False),
           "send Anna a message: hi": ("Anna", "hi", False), "send a message to Anna: I'll call you later": ("Anna", "I'll call you later", False), "send a WhatsApp message to the group Football: who's in?": ("Football", "who's in?", True),
           "send a message to the Family group: home by 9": ("Family", "home by 9", True), "write to Anna on WhatsApp: ok": ("Anna", "ok", False), "open WhatsApp and text Mum: happy birthday!": ("Mum", "happy birthday!", False),
           "text the plumber on WhatsApp: when can you come?": ("plumber", "when can you come?", False), "text Mum “I'm running late”": ("Mum", "I'm running late", False), "Text Mum: here it is: https://esempio.it/foto": ("Mum", "here it is: https://esempio.it/foto", False),
           "text Mum: tomorrow at 10:30?\nLet me know": ("Mum", "tomorrow at 10:30?\nLet me know", False), "send Mum on WhatsApp: hi": ("Mum", "hi", False)},
    "es": {"escribe a Mamá por WhatsApp: llego tarde": ("Mamá", "llego tarde", False), "escribe a Marta: hola": ("Marta", "hola", False), "Escríbele a Marta: ya voy": ("Marta", "ya voy", False), "mándale un mensaje a Marta: ya voy": ("Marta", "ya voy", False),
           "manda un mensaje a Marta: estoy en casa": ("Marta", "estoy en casa", False), "envía un mensaje al grupo Fútbol: ¿quién viene?": ("Fútbol", "¿quién viene?", True), "¿puedes escribir a Paula: voy para allá": ("Paula", "voy para allá", False),
           "abre WhatsApp y escribe a Marta: hola": ("Marta", "hola", False), "escribe al fontanero por WhatsApp: ¿cuándo viene?": ("fontanero", "¿cuándo viene?", False), "escribe a la abuela: ya llegamos": ("abuela", "ya llegamos", False)},
    "fr": {"écris à Paul : j'arrive": ("Paul", "j'arrive", False), "Écris à Maman sur WhatsApp : j'arrive": ("Maman", "j'arrive", False), "envoie un message à Marie : à demain": ("Marie", "à demain", False), "envoie un WhatsApp à Marie : ok": ("Marie", "ok", False),
           "écris au groupe Voisins : bonsoir à tous": ("Voisins", "bonsoir à tous", True), "tu peux écrire à Paul : d'accord, à demain": ("Paul", "d'accord, à demain", False), "écris au plombier sur WhatsApp : vous venez quand ?": ("plombier", "vous venez quand ?", False)},
    "de": {"schreib Anna auf WhatsApp: bin gleich da": ("Anna", "bin gleich da", False), "Schreibe Mama: bin gleich da": ("Mama", "bin gleich da", False), "schick Anna eine Nachricht: bin da": ("Anna", "bin da", False), "sende eine Nachricht an Anna: bin da": ("Anna", "bin da", False),
           "schreib bitte dem Klempner auf WhatsApp: wann kommen Sie?": ("Klempner", "wann kommen Sie?", False), "schreib in WhatsApp an die Gruppe Fußball: wer kommt?": ("Fußball", "wer kommt?", True), "kannst du Anna auf WhatsApp schreiben: bis morgen": ("Anna", "bis morgen", False)},
    "pt": {"escreve à Ana: já vou": ("Ana", "já vou", False), "manda uma mensagem para a Ana: já vou": ("Ana", "já vou", False), "envia um WhatsApp ao João: estou em casa": ("João", "estou em casa", False), "manda no grupo Família: cheguei": ("Família", "cheguei", True),
           "escreva para o encanador no WhatsApp: quando pode vir?": ("encanador", "quando pode vir?", False)}}
for lingua, frasi in SI.items():
    for frase, (a, testo, gruppo) in frasi.items():
        c = A.veloce(frase)
        chk(f"da mandare: {frase!r}", c == {"fa": "messaggio", "a": a, "testo": testo, "gruppo": gruppo, "pc": "", "lingua": lingua}, c)
# Con un dubbio ci pensa l'AI: piu' persone o nessuna, un'ora, un testo da comporre, un altro canale, un'altra cosa da fare, un titolo, del codice.
NO = """
text my boss: I'm sick
text her: ok
text Mum and Dad: we're home
text Mum tomorrow: happy birthday
text Mum at 10:30 that I'm late
text Mum tonight at 8: happy birthday
text everyone: party at mine
text Anna: that I'm late
text Anna: tell her I'm late
text Anna: a funny joke about cats
text Anna: to bring the keys
text Anna "I'm late" and tell me if she replies
text Anna: hi, and text Bob: ok
text Anna: hi and tell me when she replies
text Anna 'I'm late'
text Anna that I'm late
text analysis: the quick brown fox
Text Analysis: the quick brown fox
Text Size: 12
Text 1: the cat is on the table
Text A: the cat is on the table
Text II: the cat is on the table
Message Queue: RabbitMQ
Message Body: hello
Message from Anna: hello
Message to the team: hello
Message: hello
Text to translate: good morning
WhatsApp Web: it doesn't load
WhatsApp not working: it says error 5
WhatsApp: it doesn't load
write to file: hello
write to Redis: SET a 1
write to Word: hello
Write to README: installation steps
write a poem to Anna: roses are red
send an email to Anna: hello
send Anna an email: hello
send Anna a message on Telegram: hello
send this photo on WhatsApp: look
write good morning on WhatsApp: now
send the file to Anna: report.pdf
send to Anna https://example.com/x
text Anna https://example.com/x
send files to Anna: a, b, c
write to Anna about dinner: tell her it's off
remind me to text Mum: happy birthday
what should I text Anna: yes or no?
did you text Anna: I'm late?
don't text Anna: I'm late
how do I text Anna: on WhatsApp
text Anna:
text : hello
open the text editor: hello
translate this text message: hola
send a message to confirm: yes
send a WhatsApp message to confirm the appointment: yes
send a message to my boss: I'm sick
send me a message: hello
send Mum a photo: the one from yesterday
write a message to Kafka: {"a": 1}
send a message to Slack: hello
send Mum a photo on WhatsApp: the one from yesterday
escribe a mi jefe: estoy malo
escribe a mano: hola
escribe a máquina: hola
escribe a continuación: hola
escribe al final: hola
escribe a todos: hola
escríbele: hola
escribe a Marta y Paula: hola
escribe a Marta: que llego tarde
escribe a Marta: dile que llego tarde
escribe a Marta mañana: felicidades
escribe a Marta a las 10:30 que llego tarde
escribe un correo a Marta: hola
escribe un poema a Marta: hola
escribe a Marta: hola y luego escribe a Paula: ok
escribe a Marta: hola y dime si responde
no escribas a Marta: hola
manda la foto a Marta: es bonita
manda un mensaje de texto a Marta: hola
no escribir a Marta: hola
écris à la main : bonjour
écris à la fin : bonjour
écris à côté : bonjour
écris au tableau : bonjour
écris à mon chef : je suis malade
écris-lui : bonjour
écris à Paul et Marie : bonjour
écris à Paul : que j'arrive
écris à Paul : dis-lui que j'arrive
écris à Paul demain : bon anniversaire
écris un mail à Paul : bonjour
écris un poème à Paul : bonjour
écris une lettre à Paul : bonjour
envoie un texto à Paul : bonjour
écris à tout le monde : bonjour
n'écris pas à Paul : bonjour
écris à Paul : salut et dis-moi s'il répond
schreib Code: print(1)
schreib Folgendes: Hallo
schreib Text: Hallo
Schreibe Zusammenfassung: Kapitel 1
schreib meiner Mutter: bin da
schreib ihr: bin da
schreib mir: bin da
schreib allen: bin da
schreib Anna und Paul: bin da
schreib Anna: dass ich später komme
schreib Anna: sag ihr, dass ich komme
schreib Anna morgen: alles Gute
schreib Anna um 10:30 dass ich komme
schreib Anna eine Mail: Hallo
schreib Anna einen Brief: Hallo
schreib an die Tafel: Hallo
schreib in die Datei: Hallo
schreib der Reihe nach: eins zwei
schreib den Text: Hallo
schreib Anna: bin da und sag mir, ob sie antwortet
schreib Anna nicht: bin da
schreib Anna nicht auf WhatsApp: bin da
escreve a frase: o gato preto
escreve a seguir: o gato preto
escreve à mão: o gato preto
escreve ao meu chefe: estou doente
escreve a todos: olá
escreve à Ana e ao Paulo: olá
escreve à Ana: que vou chegar tarde
escreve à Ana: diz-lhe que vou chegar tarde
escreve à Ana amanhã: parabéns
escreve um email à Ana: olá
não escrevas à Ana: olá
escreve à Ana: olá e me diz se ela responder
não manda pra Ana: olá
não escrever à Ana: olá
Name: Anna
Subject: hello
Anna: I'm late
https://example.com: hello
def text(a: int): return a
{"text": "Anna: hi"}
mandale a Marta: le foto di ieri
scrivi a Mamma domani: auguri
scrivi a Mamma alle 10:30 che arrivo
manda a Marco https://esempio.it/foto""".strip("\n").split("\n")
chk("con un dubbio ci pensa l'AI", not (presi := [(f, c) for f in NO if (c := A.veloce(f))]), presi)
for f in ("text Mum: hi", "escribe a Marta: hola", "schreib Anna auf WhatsApp: hallo", "écris à Paul : salut", "escreve à Ana: oi", "Text Priya: hi"):   # in qualunque lingua sia l'app
    chk(f"…e con l'app in un'altra lingua e' uguale: {f}", all((A.veloce(f, x) or {}).get("fa") == "messaggio" for x in ("", "it", "en", "es", "fr", "de", "pt", "ja")))
for f, app, lingua in (("manda a Marta: llego tarde", "es", "es"), ("manda a Marta: vou chegar tarde", "pt", "pt"), ("mandale a Marta: ok", "es", "es"), ("manda a Marta: arrivo", "", None), ("manda a Marta: arrivo", "it", None), ("scrivi a Marta: ciao", "es", None), ("manda un WhatsApp a Marta: estoy en casa", "es", "es")):
    c = A.veloce(f, app); chk(f"«{f}» con l'app in {app or 'it'}: {lingua or 'italiano'}", c and c["a"] == "Marta" and c.get("lingua") == lingua, c)
chk("«manda a foto: a de ontem» in portoghese non e' una persona", not any(A.veloce(f, "pt") for f in ("manda a foto: a de ontem", "manda a localização: rua x")))
# Il testo lo compone l'AI, ma che c'e' un messaggio da mandare si capisce lo stesso.
DA_MANDARE = """text my mum that I'm running late
can you text Priya I'll be there at 8?
send Anna a message saying I'm on my way
reply to Paul on WhatsApp that it's fine
tell Anna that I'm late
escribe a mi madre que llego tarde
mándale un mensaje a Marta diciendo que llego tarde
dile a Marta por WhatsApp que ya voy
écris à ma mère sur WhatsApp que j'arrive
envoie un message à Paul pour lui dire que j'arrive
schreib meiner Mutter, dass ich später komme
kannst du Anna auf WhatsApp schreiben, dass ich komme?
escreve à minha mãe que vou chegar tarde
manda uma mensagem à Ana a dizer que já vou""".split("\n")
chk("si capisce che c'e' da mandare un messaggio", not (no := [f for f in DA_MANDARE if "manda" not in A.chiede(f)]), no)
NIENTE_DA_MANDARE = """send me a message when you're done
how do I send a message to a group on WhatsApp?
don't text my mum
did you send a message to Anna?
write a welcome message for the login page
the text my client sent is wrong
tell me that you love me
¿cómo mando un mensaje por WhatsApp?
mándame un mensaje cuando termines
no escribas a Marta por WhatsApp
envoie-moi un message quand c'est fini
dis-moi que tout va bien
n'écris pas à Paul sur WhatsApp
schick mir eine Nachricht, wenn du fertig bist
wie schicke ich eine Nachricht auf WhatsApp?
manda-me uma mensagem quando acabares
escreve um poema""".split("\n")
chk("…e quando non c'e'", not (si := [f for f in NIENTE_DA_MANDARE if A.chiede(f)]), si)
for lingua in M.FRASI:
    chk(f"le frasi in {lingua}: ci sono tutte, e dicono di chi si parla", set(M.FRASI[lingua]) == set(M.FRASI["it"]) and all(("{a}" in x) == ("{a}" in M.FRASI["it"][k]) or k in ("rifiutato", "niente") for k, x in M.FRASI[lingua].items())
        and "Marta" in M.dice(lingua, "mandato", "Marta") and "Piero" in M.dice(lingua, "quale", "P", ("Paolo", "Piero")), M.FRASI[lingua])

# ================================================================== testi enormi: niente si blocca
GRANDI = ["1. riga: " + "a" * 200_000, "1. riga: " + "3 unread messages " * 9000, "1. riga: " + "Marta 21:40 " * 15000, "1. riga: " + ":" * 100_000, "1. riga: " + "Muted chat " * 15000, "1. riga: " + " " * 100_000 + "x",
          "1. campo di testo: " + "Type a message to " * 9000, "1. campo di testo: " + "search " * 25000, "1. campo di testo: " + "a " * 100_000, "9" * 100_000 + ". riga: x", "1. riga: " + "9" * 5000 + " unread messages Marta 21:40",
          "\n".join(f"{i}. riga: 3 unread messages Marta{i} 9:40 PM hello" for i in range(600)), "\n" * 100_000, "1. pulsante: Unread " + "9" * 50_000, "1. riga: " + "राम " * 30_000]
for g in GRANDI:
    t0 = time.process_time()
    V.nota("finestra «WhatsApp»\n" + g, g[:20_000]); V.lingue(g); V.ricerca(g); V.casella(g); PV.scegli_chat(g, "Marta"); PV._SENZA_ACCESSO.search(g); PV._PULSANTE_CHAT.search(g); V.senza_non_letti(g); V.scritto_da_me(g)
    s = time.process_time() - t0
    chk(f"testo enorme: {g[:40]!r} ({s:.1f} s)", s < 6)   # su un computer fermo il piu' lento ci mette un secondo
for g in ("text " * 340, "text Mum: " + "text Bob " * 180, "send " + "a message " * 170, "escribe a " * 160 + ":", "écris à " * 200, "schreib Anna " * 130 + ": x", "manda uma mensagem " * 80, "text Anna " + "«" * 1600, "text Mum: " + "and text " * 180,
          "send a message to " + "a" * 1600, " " * 1600 + "text Mum: x", "text Mum" + " " * 1600 + ": x", "please " * 230 + "text Mum: x", "tell Anna " * 160, "envoie un " * 160, "x" * 200_000, "text my " * 25_000):
    t0 = time.process_time()
    A.veloce(g); A.chiede(g); M.comando(g, "es"); M.vuole_mandare(g[:4000])
    chk(f"richiesta enorme: {g[:30]!r}", time.process_time() - t0 < 3, time.process_time() - t0)
for f in (P.a_chi_scrive, P.cerca_una_chat):
    t0 = time.process_time()
    for parola in ("a ", "type ", "message ", "to ", "group ", "search ", "new ", "chat ", "Nachricht an ", " ", "é", "を"):
        f(parola * 50_000)
    chk(f"nomi enormi: {f.__name__}", time.process_time() - t0 < 3, time.process_time() - t0)

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
