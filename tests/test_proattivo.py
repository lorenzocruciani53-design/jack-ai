"""Jack si fa vivo da solo (app/proattivo.py): compleanni, «com'e' andata?», sonno e umore, la domenica sera.
Al massimo una volta al giorno, solo di giorno, mai due volte la stessa cosa, si spegne. Niente AI."""
import os
import pathlib
import sys
from datetime import datetime

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="k", OPENROUTER_API_KEY="",
                  JACK_PERSONALE="", JACK_SFONDO="")
sys.path.insert(0, str(RADICE))
from zoneinfo import ZoneInfo
from app import lingue, memoria, preferenze, proattivo, promemoria, push, registro, storage

conti = {"ok": 0, "fail": 0}


def ver(c, m, extra=""):
    conti["ok" if c else "fail"] += 1
    print("OK  " if c else "FAIL", m, "" if c else extra)


ROMA = ZoneInfo("Europe/Rome")
ore = lambda g, h=10: datetime(2026, 12, g, h, 0, tzinfo=ROMA)  # noqa: E731 - dicembre 2026: il 20 e' domenica

# --- date nei ricordi
ver(proattivo.data_in("Il compleanno di mamma è il 22 dicembre") == (22, 12), "«il 22 dicembre»")
ver(proattivo.data_in("Anna's birthday is March 3rd") == (3, 3), "«March 3rd»")
ver(proattivo.data_in("anniversario di matrimonio: 14/02") == (14, 2), "«14/02»")
ver(proattivo.data_in("Le piace il gelato") is None, "niente data: niente")

# --- compleanni: 3 giorni prima e il giorno stesso
U = "ricordo"
memoria.salva_fatto(U, "Il compleanno di mamma è il 22 dicembre")
memoria.salva_fatto(U, "Abita a Roma dal 12 marzo")  # data ma non e' una ricorrenza
ver(proattivo.scegli(U, ore(18)) is None, "4 giorni prima: ancora niente")
m = proattivo.scegli(U, ore(19))
ver(m and "Tra 3 giorni" in m["titolo"] and "mamma" in m["testo"] and "regalo" in m["testo"], "3 giorni prima: il regalo", m)
ver(proattivo.scegli(U, ore(19, 7)) is None and proattivo.scegli(U, ore(19, 22)) is None, "mai prima delle 9 ne' dopo le 21")
m = proattivo.scegli(U, ore(22))
ver(m and "oggi" in m["titolo"].lower() and "auguri" in m["testo"], "il giorno stesso: gli auguri", m)

# --- invio: chat nuova + notifica, una volta al giorno, mai due volte la stessa
VISTE = []
push.manda = lambda u, t, c, url="/", extra=None: VISTE.append((u, t, c, url)) or 1
proattivo.manda(U, proattivo.scegli(U, ore(19)), ore(19).date())
ver(len(VISTE) == 1 and VISTE[0][3].startswith("/chat?c="), "notifica che apre la chat", VISTE)
conv_id = VISTE[0][3].split("c=")[1]
msgs = storage.tutti_messaggi(conv_id)
ver(msgs and msgs[0]["role"] == "assistant" and "mamma" in msgs[0]["content"], "il messaggio di Jack nella chat")
ver(proattivo.scegli(U, ore(19, 15)) is None, "una sola volta al giorno")
preferenze.aggiorna_interni(U, lambda d: d.pop("_proattivo_giorno"))
ver(proattivo.scegli(U, ore(19, 16)) is None, "mai due volte la stessa cosa")

# --- «com'e' andata?» il giorno dopo un impegno
E = "impegni"
promemoria.ripetizione = promemoria.ripetizione  # usata cosi' com'e'
# I promemoria di questa prova hanno le date del dicembre 2026 simulato qui (ore()): si scrivono direttamente
# nell'archivio, in UTC come li salva promemoria.crea, che pero' rifiuta le date gia' passate (la prova sarebbe
# scaduta da sola il 23/12/2026).
metti = lambda chi, testo, quando: promemoria._ottieni_backend().crea(chi, testo, quando)  # noqa: E731
p = metti(E, "Visita dal dentista", "2026-12-30T09:00:00+00:00")
proattivo._oggi_utente = lambda u, prefs=None: ore(18)  # il promemoria parte il 18
proattivo.segna_evento(p)
proattivo.segna_evento({**metti(E, "Compra il latte", "2026-12-30T10:00:00+00:00")})
del proattivo._oggi_utente
import importlib; importlib.reload(proattivo)  # noqa: E702
m = proattivo.scegli(E, ore(19))
ver(m and "dentista" in m["testo"] and "andata" in m["titolo"], "il giorno dopo: com'e' andata la visita", m)
ver(len(preferenze.interni(E).get("_eventi_recenti") or []) == 1, "«compra il latte» non e' un impegno")
ver(proattivo.scegli(E, ore(20)) is None, "due giorni dopo non si chiede piu'")

# --- sonno e umore: dati sulla salute, spento finche' l'utente non lo accende (20/12)
S = "dorme-poco"
ver(not preferenze.ottieni(S)["pro_benessere"], "sonno e umore: spento di base")
preferenze.imposta(S, {"pro_benessere": True})
registro.aggiungi(S, [{"categoria": "sonno", "descrizione": "ore", "valore": 7.5, "unita": "ore", "data": f"2026-12-{g:02d}"} for g in range(5, 14)])
registro.aggiungi(S, [{"categoria": "sonno", "descrizione": "ore", "valore": 5, "unita": "ore", "data": f"2026-12-{g:02d}"} for g in (17, 18, 19)])
m = proattivo.scegli(S, ore(19))
ver(m and "sonno" in m["titolo"].lower(), "dorme molto meno del solito: un pensiero sul sonno", m)
G = "giu"
preferenze.imposta(G, {"pro_benessere": True})
registro.aggiungi(G, [{"categoria": "diario", "descrizione": "giornata", "valore": 3, "unita": "umore", "data": f"2026-12-{g:02d}"} for g in (17, 18, 19)])
m = proattivo.scegli(G, ore(19))
ver(m and "Come stai" in m["titolo"], "umore giu' da giorni: come stai?", m)

# --- la domenica sera
D = "domenica"
metti(D, "Consegna la relazione", "2026-12-23T08:00:00+00:00")
ver(proattivo.scegli(D, ore(20, 12)) is None, "domenica mattina: ancora niente")
m = proattivo.scegli(D, ore(20, 18))
ver(m and "settimana" in m["titolo"] and "relazione" in m["testo"], "domenica sera: la settimana che arriva", m)
ver(proattivo.scegli(D, ore(19, 18)) is None, "di sabato niente riepilogo")

# --- si spegne, tutto o un tipo alla volta
preferenze.imposta(D, {"pro_domenica": False})
ver(proattivo.scegli(D, ore(20, 18)) is None, "spento il riepilogo della domenica")
preferenze.imposta(G, {"proattivo": False})
ver(proattivo.scegli(G, ore(19)) is None, "spento tutto")
ver(preferenze.valida({"pro_eventi": "si"})[1], "valori non validi rifiutati")

# --- nella lingua dell'app
ver(lingue.tr("it", "Tra {} giorni: «{}»", 3, "x") == "Tra 3 giorni: «x»", "italiano: i {} si riempiono")
lingue._dizionario.cache_clear()
lingue._dizionario.__wrapped__  # noqa: B018 - esiste
orig = lingue._dizionario
lingue._dizionario = lambda c: {"Ieri avevi «{}». Com'è andata? Raccontami, se ti va.": "Yesterday you had «{0}». How did it go?"} if c == "en" else {}
ver(lingue.tr("en", "Ieri avevi «{}». Com'è andata? Raccontami, se ti va.", "a test") == "Yesterday you had «a test». How did it go?",
    "in inglese col dizionario dell'app")
ver(lingue.tr("en", "Frase non tradotta {}", 1) == "Frase non tradotta 1", "frase che manca: resta in italiano")
preferenze.imposta(E, {"lingua_app": "en"})
ver(lingue.di(E) == "en" and lingue.di("nessuno") == "it", "la lingua dell'app dell'utente")
lingue._dizionario = orig

# --- il giro passa solo da chi ha le notifiche
VISTE.clear()
push.iscritti = lambda: [S]
proattivo._oggi_utente = lambda u, prefs=None: ore(19)
ver(proattivo.giro() == 1 and VISTE and VISTE[0][0] == S, "il giro manda a chi ha le notifiche")
ver(proattivo.giro() == 0, "e al giro dopo non rimanda")

# --- pagina
imp = (RADICE / "static" / "impostazioni.js").read_text(encoding="utf-8")
ver("Jack si fa vivo da solo" in imp and "pro_compleanni" in imp, "Impostazioni › Notifiche: gli interruttori")
ver('id: "jack-si-fa-vivo"' in (RADICE / "static" / "novita.js").read_text(encoding="utf-8"), "passo novita'")
from app import main
avvio = [f.__name__ for f in main.app.router.on_startup]
# _controlla_segno (app/ambiente_prova.py): sul Jack vero parte in sottofondo, non fa aspettare la prima pagina.
ver([f for f in avvio if f != "_controlla_segno"] == ["_avvia_ciclo_promemoria"], "all'avvio parte solo l'avvio dei giri (che non blocca)", avvio)
ver("asyncio.create_task(_ciclo_proattivo())" in (RADICE / "app" / "main.py").read_text(encoding="utf-8"), "il giro parte con il server")

print(f"\n{conti['ok']} ok, {conti['fail']} fail")
sys.exit(1 if conti["fail"] else 0)
