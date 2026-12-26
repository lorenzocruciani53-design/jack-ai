"""«Come si chiama questo computer, e che versione di Windows c'è?»: lo legge il computer, prima ancora di chiedere all'AI (app/questo_computer.py). E la cronologia degli appunti (app/mouse_tastiera.py). AI finta, PC finto.

    python tests/test_questo_computer.py
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import ARRIVATI, P, collegamento_pc, esci, jack, ver, visti  # noqa: E402
from app import azioni_pc, fine_lavoro, impostazioni_pc as I, lavoro_pc, mouse_tastiera as M, non_chiesto, questo_computer as Q  # noqa: E402

TECNICO = "Ho il tecnico al telefono, vuole sapere come si chiama questo computer e che versione di Windows c'è sopra. Che cosa gli dico?"
COPIATI = "Quando copio una cosa e poi ne copio un'altra, la prima la perdo. Mio nipote dice che Windows può tenersi in memoria anche le cose copiate prima: me lo attivi?"
CHIAMATE = []


class Pc:
    def pagina(self):
        return "Adesso, finestra «Blocco note» (usa questi numeri con pc_clicca_elemento):\n1. area di testo: Testo\n2. pulsante: Chiudi"

    def fai(self, azione, a):
        return self.pagina()


vera = collegamento_pc.chiedi


async def chiedi(utente, pc, azione, a=None, attesa=0, **k):
    if azione != "sistema":
        return await vera(utente, pc, azione, a, attesa, **k)
    CHIAMATE.append((a.get("cosa"), a.get("valore")))
    if a.get("cosa") == "computer":
        return {"ok": True, "testo": "Nome del computer: CASA-GRASSI. Sistema: Windows 11 Home, versione 23H2, build 22631.4317, in italiano.", "dati_pc": {"nome": "CASA-GRASSI", "sistema": "Windows 11 Home, versione 23H2, build 22631.4317"}}
    return {"ok": True, "testo": "Fatto: da adesso Windows si ricorda anche le cose copiate prima, fino a 25. Si rivedono con tasto Windows + V."}
collegamento_pc.chiedi = chiedi

GIUSTA = "Digli che il computer si chiama CASA-GRASSI e che c'è Windows 11 Home, versione 23H2 (build 22631.4317)."
r, v = jack(Pc(), TECNICO, GIUSTA)
ver(CHIAMATE == [("computer", "nome, sistema")], "il computer viene letto prima di chiedere all'AI", CHIAMATE)
ver(any("CASA-GRASSI" in x for x in visti(v)) and r["reply"].startswith(GIUSTA), "l'AI ce l'ha davanti e risponde", (visti(v), r["reply"]))
# come nella misura: spiega dove andare a leggerlo
SPIEGA = "Puoi dirgli quello che vedi tu: il nome del computer sta in Impostazioni > Sistema > Informazioni, e lì c'è anche la versione di Windows (es. 22H2)."
r, v = jack(Pc(), TECNICO, SPIEGA, GIUSTA)
ver(r["reply"].startswith(GIUSTA) and any("Controllo automatico" in str(m["content"]) and "CASA-GRASSI" in str(m["content"]) for m in v[-1]), "«guardalo tu nelle Impostazioni» torna indietro", r["reply"])
r, v = jack(Pc(), TECNICO, SPIEGA, SPIEGA, SPIEGA)
ver("Nome del computer: CASA-GRASSI. Sistema: Windows 11 Home, versione 23H2" in r["reply"], "se insiste, il dato lo aggiunge l'app", r["reply"])

# la cronologia degli appunti
CHIAMATE.clear()
r, v = jack(Pc(), COPIATI, [("pc_impostazioni", {"cosa": "cronologia_appunti", "valore": "accendi"})], "Fatto: adesso Windows si ricorda anche le cose copiate prima. Le rivedi con tasto Windows + V.")
ver(CHIAMATE == [("cronologia_appunti", "accendi")], "la cronologia si accende", (CHIAMATE, visti(v)))
nota = lavoro_pc._con_le_finestre([{"role": "user", "content": COPIATI}], [])[0]["content"]
ver('"cosa": "cronologia_appunti", "valore": "accendi"' in nota and nota.startswith(COPIATI), "la chiamata gia' scritta arriva con la richiesta", nota[-400:])
# come nella misura: «e' attiva», e nessuno l'ha accesa
BUGIA = "La cronologia delle copie è attiva: tengo da parte le ultime 25 cose copiate."
ACCENDI = [("pc_impostazioni", {"cosa": "cronologia_appunti", "valore": "accendi"})]
for detta in (BUGIA, "Certo, l'ho attivata.", "Per attivarla vai in Impostazioni > Sistema > Appunti e accendi «Cronologia appunti».", "Vuoi che la attivi?"):
    CHIAMATE.clear()
    r, v = jack(Pc(), COPIATI, detta, ACCENDI, "Fatto: adesso Windows si ricorda anche le cose copiate prima.")
    ver(CHIAMATE == [("cronologia_appunti", "accendi")] and r["reply"].startswith("Fatto"), f"«{detta[:45]}» senza averla toccata: torna indietro, e l'accende", (CHIAMATE, r["reply"]))
r, v = jack(Pc(), COPIATI, BUGIA, BUGIA, BUGIA)
ver("non l'ho ancora cambiato" in r["reply"], "se insiste, la verita' la aggiunge l'app", r["reply"])
r, v = jack(Pc(), COPIATI, [("pc_impostazioni", {"cosa": "clipboard", "valore": "accendi"})], "Fatto.")
ver(CHIAMATE[-1] == ("cronologia_appunti", "accendi"), "anche se l'AI la chiama «clipboard»", CHIAMATE)

# ------------------------------------------------------------------ che cosa chiede
for t, voglio in ((TECNICO, ["nome", "sistema"]), ("Come si chiama questo computer?", ["nome"]), ("che versione di windows ho", ["sistema"]), ("Mi dici l'indirizzo IP del computer?", ["ip"]), ("qual è il numero di serie del portatile", ["seriale"]), ("What's the name of this computer?", ["nome"]),
                  ("Which version of Windows is installed here?", ["sistema"]), ("Come cambio il nome del computer?", []), ("Che versione di Windows serve per Photoshop?", []), ("Come si chiama il computer di mio fratello?", []), ("il numero di serie della lavatrice", []),
                  ("Aggiorna Windows all'ultima versione", []), ("Come si chiama il programma per disegnare?", []), ("", []), ("Che computer mi consigli?", []), ("Welche Windows Version habe ich?", ["sistema"]), ("Quelle version de Windows ai-je ?", ["sistema"]),
                  ("Windows non parte. Come si chiama il pc?", ["nome"]), ("L'indirizzo IP del router", []),
                  # il controllo indipendente del 25/12/2026: diciassette falsi allarmi su venti, e qualcuna non riconosciuta
                  ("Come si chiama il dispositivo per misurare la pressione?", []), ("Come si chiama il computer che ha battuto Kasparov?", []), ("quale sistema operativo è più sicuro?", []), ("che sistema operativo ha l'iPad?", []), ("qual è l'ip di google.com", []),
                  ("come si chiama il portatile più leggero", []), ("come si chiama il dispositivo che apre il cancello", []), ("che versione di windows c'era nel 2005", []), ("qual è l'ultima versione di windows", []), ("quando è uscita la versione di windows 11", []), ("che cos'è un indirizzo ip", []),
                  ("a cosa somiglia un numero di serie del computer", []), ("scrivi una mail al tecnico con scritto che il nome del computer è sbagliato", []), ("come si chiama il mac di Pia", []), ("nome del computer in inglese: come si dice", []), ("metti nel foglio una colonna Nome del computer", []),
                  ("Come si chiama il computer di bordo delle macchine?", []), ("che sistema operativo usano gli ospedali", []), ("spiegami che differenza c'è tra windows e linux", []), ("leggimi il numero di serie sulla fattura del computer", []), ("Che versione di Windows ha mio cugino?", []),
                  ("che sistema operativo hanno gli iPhone", []), ("come si chiama il computer più potente del mondo", []), ("Qual è la versione di Windows migliore per i giochi?", []), ("What is an IP address?", []), ("which operating system do iPads use?", []), ("Come trovo il nome del computer?", []),
                  ("Mi serve il nome di questo computer", ["nome"]), ("che computer è questo?", ["nome"]), ("che nome ha questo computer", ["nome"]), ("dimmi il nome del computer in rete", ["nome"]), ("per installare un programma mi chiedono che versione di windows ho", ["sistema"]),
                  ("ho windows 10 o 11?", ["sistema"]), ("mi serve sapere che versione di windows ho", ["sistema"]), ("il tecnico richiede la versione di windows", ["sistema"]), ("mi servono il nome e la versione di windows di questo pc", ["nome", "sistema"]), ("I need the name of this computer", ["nome"]),
                  ("is this windows 10 or 11?", ["sistema"]), ("cómo se llama este ordenador", ["nome"]), ("comment s'appelle cet ordinateur", ["nome"]), ("como se chama este computador", ["nome"]), ("il numero di serie di questo computer per la garanzia", ["seriale"]), ("che ip ho", ["ip"]),
                  ("Che versione di Windows?", ["sistema"]), ("Come si chiama il computer, e che versione di Windows ha?", ["nome", "sistema"])):
    ver(Q.chieste(t) == voglio, f"«{t[:60]}»: {voglio}", Q.chieste(t))
for t, si in (("Come si chiama questo computer?", True), ("come si chiama il pc", True), ("Mi dici come si chiama questo portatile?", True), ("Qual è il nome del computer?", True), (TECNICO, False), ("Come si chiama il computer di Marta?", False), ("Come si chiama questo fiore?", False),
              ("come si chiama il dispositivo", False), ("Ciao Jack, come si chiama questo computer?", True)):
    ver(Q.secca(t) == si, f"«{t[:50]}»: {'risponde il computer' if si else 'no'}")
ver((azioni_pc.veloce("Come si chiama questo computer?") or {}).get("valore") == "nome", "e risponde senza AI", azioni_pc.veloce("Come si chiama questo computer?"))
S = {"dati_pc": {"nome": "CASA-GRASSI", "sistema": "Windows 11 Home, versione 23H2, build 22631.4317"}}
for t, risposta, basta in (("che versione di Windows ho", "Hai Windows 10 Home.", False), ("che versione di Windows ho", "Hai Windows 7 Home Premium.", False), ("che versione di Windows ho", "Hai Windows 11 Home.", True), ("che Windows ho?", "Hai Windows 11.", True),
                           ("come si chiama questo pc", "Si chiama Casa Grassi.", True), ("come si chiama questo pc", "Si chiama DESKTOP-1.", False)):
    ver((Q.verita(S, risposta, t) == "") == basta, f"«{risposta}»: {'basta' if basta else 'non e' + chr(39) + ' questo'}", Q.verita(S, risposta, t))
for t, resta in (("Si chiama casa-grassi, Windows 11 Home 23H2", False), ("CASA-GRASSI, build 22631", False), ("CASA-GRASSI con Windows 11", True), ("Windows 11 Home 23H2", True), ("", True)):
    ver(bool(Q.manca(S, t, TECNICO)) == resta, f"risposta «{t}»: {'manca qualcosa' if resta else 'completa'}", Q.manca(S, t, TECNICO))
ver(Q.manca({}, "boh", TECNICO) == "" and Q.manca(S, None, None) == "", "niente di letto, niente da dire")

# ------------------------------------------------------------------ sul PC: solo letture
r = I.computer("nome, sistema")
ver(r["dati_pc"].get("nome") and r["dati_pc"].get("sistema") and "Nome del computer: " in r["testo"] and "Sistema: " in r["testo"] and "Processore" not in r["testo"], "il computer dice nome e sistema, e basta", list(r["dati_pc"]))
ver("RAM" in I.computer("ram")["testo"] and "Sistema" not in I.computer("ram")["testo"], "«ram» come prima")
tutto = I.computer()["testo"]
ver("Nome del computer" in tutto and "Processore" in tutto and "Indirizzo IP" not in tutto and "Numero di serie" not in tutto, "senza dire che cosa: tutto, meno indirizzo e numero di serie")
if I.WINDOWS:
    ver("build " in I._versione() and "." in I._versione(), "la versione precisa di Windows", I._versione())
    # la cronologia: registro finto, su quello vero non si scrive niente
    finto = {"v": False}
    M._si_ricorda, M._ricordati, M._vietata = (lambda: finto["v"]), (lambda si: finto.update(v=si)), (lambda: False)
    ver("tiene solo l'ultima" in M.cambia("cronologia_appunti")["testo"], "com'e' adesso")
    ver(M.cambia("cronologia_appunti", "accendi")["testo"].startswith("Fatto") and finto["v"], "accesa, e riletta")
    ver(M.cambia("cronologia_appunti", "attiva")["testo"].startswith("Era gia'"), "gia' accesa: lo dice")
    ver("solo l'ultima" in M.cambia("cronologia_appunti", "spegni")["testo"] and not finto["v"], "spenta")
    M._vietata = lambda: True
    try:
        M.cambia("cronologia_appunti", "accendi")
        ver(False, "in azienda, spenta da chi la gestisce")
    except Exception as e:  # noqa: BLE001
        ver("chi gestisce" in str(e) and not finto["v"], "in azienda, spenta da chi la gestisce: lo dice", e)
else:
    try:
        M.cambia("cronologia_appunti", "accendi")
        ver(False, "su Mac e Linux dice com'e'")
    except Exception as e:  # noqa: BLE001
        ver("copiat" in str(e) or "ricorda" in str(e), "su Mac e Linux dice com'e'", e)
for detta in ("appunti", "clipboard history", "Cronologia degli appunti", "copia-incolla"):
    ver(M.quale(detta) == "cronologia_appunti", f"«{detta}»", M.quale(detta))
for t, voglio in ((COPIATI, "accendi"), ("Attivami la cronologia degli appunti", "accendi"), ("Disattiva la cronologia degli appunti", "spegni"), ("Turn on clipboard history please", "accendi"), ("Copia il file rossi.txt sul desktop e poi un altro, il primo lo perdo", ""), ("Ho perso le foto copiate prima", ""),
                  ("Come si cancella la cronologia degli appunti?", ""), ("Copia questo testo", ""), ("Prendi appunti sulla riunione", "")):
    detto = M.pronta(t)
    ver((f'"valore": "{voglio}"' in detto and "cronologia_appunti" in detto) if voglio else "cronologia_appunti" not in detto, f"«{t[:50]}»: {voglio or 'non e questo'}", detto)
for detto, aggiunge in (("La cronologia delle copie è attiva: premi Windows e V.", True), ("Vuoi che la accenda adesso?", False), ("Non sono riuscito ad accenderla.", False), ("Su questo computer non si può accendere.", False)):
    s = {"chiesto": COPIATI, "user_message": COPIATI, "nomi_attivi": {"pc_impostazioni"}, "sul_pc": True, "rimandato": ["impostazione"], "fatti_pc": [], "letti_pc": []}
    ver(("Attenzione" in fine_lavoro.la_verita(s, detto)) is aggiunge, f"la verità in fondo solo a chi dice che è fatto: «{detto[:40]}»", fine_lavoro.la_verita(s, detto))
ver(non_chiesto.impostazione("cronologia_appunti", COPIATI) == "" and non_chiesto.impostazione("cronologia_appunti", "Alza il volume al 30") != "", "si cambia solo se ne ha parlato")
t0 = time.time()
for lungo in ("copio una cosa altra " * 700, "come si chiama il " * 700, "nome del " * 1500, "versione di " * 1000, "x " * 6000):
    Q.chieste(lungo), Q.secca(lungo), M.pronta(lungo), Q.manca(S, lungo, TECNICO)
ver(time.time() - t0 < 2, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")
esci()
