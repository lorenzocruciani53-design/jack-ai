"""«Spostami l'appuntamento»: si apre quello che c'e' gia', non se ne prende uno nuovo (app/quello_che_ha_gia.py, 26/12/2026). Senza AI: il sito finto di uno spazzacamino."""
from richiesta_intera import esci, jack, oggi_e, visti
from richiesta_intera import ver as _ver

from app import ha_risposto, mai_detto, pc_pagina, quello_che_ha_gia as G

oggi_e(2026, 12, 26)   # l'appuntamento del sito finto e' del 14 gennaio 2027


def ver(nome, bene, extra=""):
    _ver(bene, nome, extra)


CHIESTO = ("Il 14 gennaio viene lo spazzacamino, ma quel giorno non sono in casa: spostami l'appuntamento al primo sabato che ha libero, e già che ci sei aggiungi anche la stufa a pellet. "
           "Il sito è spazzacamino-verdolini.test, il codice è SC-2071, Lidia Moretti.")
GIORNI = ["martedì 12 gennaio 2027, pomeriggio", "giovedì 14 gennaio 2027, mattina", "sabato 16 gennaio 2027, mattina - completo", "sabato 23 gennaio 2027, mattina", "sabato 30 gennaio 2027, mattina"]
MENU = [("link", "Home"), ("link", "Prenota"), ("link", "Il tuo appuntamento"), ("link", "Che cosa pulisco")]
DOVE = {"Home": "/", "Prenota": "/prenota", "Prendi un appuntamento": "/prenota", "Il tuo appuntamento": "/tuo", "Guarda o cambia un appuntamento già preso": "/tuo", "Che cosa pulisco": "/cosa"}


class Camini:
    CASA = "https://spazzacamino-verdolini.test"

    def __init__(self, menu=MENU, sotto=True, due=False):
        self.dove, self.campi, self.menu, self.sotto, self.due = "/", {}, menu, sotto, due
        self.suo = {"Giorno": GIORNI[1], "spunte": {"Camino"}}
        self.messi, self.nuovi, self.salvati, self.avviso, self.visitate = {}, [], 0, "", []

    def voci(self):
        fuori = [(t, n, "") for t, n in self.menu]
        if self.dove == "/" and self.sotto:
            fuori += [("link", "Prendi un appuntamento", ""), ("link", "Guarda o cambia un appuntamento già preso", "")]
        if self.dove == "/tuo":
            fuori += [("campo di testo", "Codice", ""), ("pulsante", "Apri l'appuntamento", "")]
        if self.dove == "/riepilogo":
            fuori += [("pulsante", "Conferma", ""), ("pulsante", "Torna indietro", "")]
        if self.dove in ("/prenota", "/suo"):
            fuori += [("campo di testo", n, f"(contiene «{self.campi[n]}»)" if n in self.campi else "") for n in ("Nome e cognome", "Indirizzo", "Telefono") if self.dove == "/prenota"]
            spunte, giorno = (self.messi.get("spunte", self.suo["spunte"]), self.messi.get("Giorno", self.suo["Giorno"])) if self.dove == "/suo" else (self.campi.get("spunte", set()), self.campi.get("Giorno", GIORNI[0]))
            fuori += [("casella", n, "(spuntata)" if n in spunte else "(non spuntata)") for n in ("Camino", "Stufa a legna", "Stufa a pellet")]
            fuori += [("menu a tendina", "Giorno", f"(contiene «{giorno}») (si sceglie tra: {', '.join(f'«{g}»' for g in GIORNI)})"), ("pulsante", ("Vai avanti" if self.due else "Salva l'appuntamento") if self.dove == "/suo" else "Prendi l'appuntamento", "")]
        return fuori

    def pagina(self, nota=""):
        righe = {"/suo": ["Appuntamento SC-2071", "Lidia Moretti"], "/fatto": ["Appuntamento cambiato: a sabato 23 gennaio."]}.get(self.dove, ["Un camino pulito scalda di più"])
        return (f"Browser di Jack, mano 1: «Spazzacamino Verdolini» ({self.CASA}{self.dove}){nota}. Usa questi numeri con pc_browser_clicca (mano 1):\n" + "\n".join(f"{i}. {t}: {n} {d}".rstrip() for i, (t, n, d) in enumerate(self.voci(), 1))
                + "\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join("· " + r for r in righe))

    def fai(self, azione, a):
        if azione == "browser_apri":
            self.dove = "/" + str(a.get("url") or "").split(".test")[-1].strip("/")
            return self.pagina()
        if azione == "browser_leggi":
            return f"Mano 1: «Spazzacamino Verdolini» ({self.CASA}{self.dove})\n" + self.pagina().split("istruzioni):\n")[1] + (f"\n{self.avviso}" if self.avviso else "")
        voci = self.voci()
        quale = next((v for i, v in enumerate(voci, 1) if a.get("numero") == i and (not a.get("nome") or pc_pagina.corto(a["nome"]).endswith(pc_pagina.corto(v[1])))), None) \
            or next((v for v in voci if a.get("nome") and pc_pagina.corto(pc_pagina.nome_pulito(str(a["nome"]).split(": ", 1)[-1])) == pc_pagina.corto(v[1])), None)
        if not quale:
            return f"Errore: Nella pagina non c'è «{a.get('nome')}»: rileggi con pc_browser_elementi."
        t, n, _d = quale
        dati = self.messi if self.dove == "/suo" else self.campi
        if azione == "browser_scrivi":
            dati[n] = a["testo"]
            return self.pagina(f" (CONTROLLO: il campo «{n}» ora contiene «{a['testo']}».)")
        if t == "link":
            self.dove, self.avviso = DOVE[n], ""
            self.visitate.append(self.dove)
            return self.pagina(f" (CONTROLLO: adesso sei su «Spazzacamino Verdolini» ({self.CASA}{self.dove}).)")
        if t == "casella":
            spunte = set(dati.get("spunte", self.suo["spunte"] if self.dove == "/suo" else set()))
            si = a.get("acceso") if isinstance(a.get("acceso"), bool) else n not in spunte
            dati["spunte"] = spunte | {n} if si else spunte - {n}
            return self.pagina(f" (CONTROLLO: «{n}» ora e' {'spuntata' if si else 'non spuntata'}.)")
        if n == "Apri l'appuntamento":
            if self.campi.get("Codice", "").upper() != "SC-2071":
                self.avviso = "Questo codice non lo troviamo."
                return self.pagina(f" (CONTROLLO: la pagina avvisa: «{self.avviso}».)")
            self.dove = "/suo"
            return self.pagina(f" (CONTROLLO: adesso sei su «Spazzacamino Verdolini» ({self.CASA}/suo).)")
        if n == "Vai avanti":
            self.dove = "/riepilogo"
            return self.pagina(f" (CONTROLLO: adesso sei su «Spazzacamino Verdolini» ({self.CASA}/riepilogo).)")
        if n in ("Salva l'appuntamento", "Conferma"):
            self.salvati += 1
            self.suo.update(self.messi)
            self.dove = "/fatto"
            return self.pagina(f" (CONTROLLO: adesso sei su «Appuntamento cambiato» ({self.CASA}/fatto).)")
        if n == "Prendi l'appuntamento":
            if not all(self.campi.get(k) for k in ("Nome e cognome", "Indirizzo", "Telefono")):
                self.avviso = "Scrivi il nome, l'indirizzo e il telefono."
                return self.pagina(f" (CONTROLLO: la pagina avvisa: «{self.avviso}».)")
            self.nuovi.append(dict(self.campi))
            self.dove = "/fatto"
        return self.pagina()


S = lambda nome, testo: ("pc_browser_scrivi", {"mano": 1, "nome": nome, "testo": testo})  # noqa: E731
C = lambda nome, **a: ("pc_browser_clicca", {"mano": 1, "nome": nome, **a})  # noqa: E731
APRE = [("pc_browser_apri", {"mano": 1, "url": "https://spazzacamino-verdolini.test"})]
RESTO = ([S("Codice", "SC-2071"), C("Apri l'appuntamento")], [S("Giorno", GIORNI[3]), C("Stufa a pellet")], [C("Salva l'appuntamento")], "Spostato a sabato 23 gennaio, con anche la stufa a pellet.")


def prova(*mosse, chiesto=CHIESTO, sito=None):
    s = sito or Camini()
    r, volte = jack(s, chiesto, *mosse)
    return s, r, "\n".join(visti(volte)) if volte else ""


GIUSTO = {"Giorno": GIORNI[3], "spunte": {"Camino", "Stufa a pellet"}}
s, r, detto = prova(APRE, [C("Prenota")], *RESTO)
ver("clicca «Prenota»: si apre «Il tuo appuntamento», e l'appuntamento si sposta", s.suo == GIUSTO and s.salvati == 1 and not s.nuovi and "/prenota" not in s.visitate and "ho aperto io «Il tuo appuntamento»" in detto, (s.suo, s.visitate, detto[-900:]))
s, r, detto = prova(APRE, [C("Prendi un appuntamento")], *RESTO)
ver("lo stesso dal pulsante in mezzo alla pagina", s.suo == GIUSTO and s.visitate == ["/tuo"], s.visitate)
s, r, detto = prova(APRE, [C("Il tuo appuntamento")], *RESTO)
ver("se ci va da sola non si dice niente", s.suo == GIUSTO and "ho aperto io" not in detto, detto[-500:])
s, r, detto = prova([("pc_browser_apri", {"mano": 1, "url": "https://spazzacamino-verdolini.test/prenota"})], [S("Nome e cognome", "Lidia Moretti")], *RESTO)
ver("aperta per indirizzo la pagina di quelli nuovi: al primo campo si va dall'altra parte", s.suo == GIUSTO and not s.campi.get("Nome e cognome") and s.visitate == ["/tuo"], (s.campi, s.visitate))
s, r, detto = prova(APRE, [C("Prenota")], [C("Prenota")], [C("Prenota")], "Ecco.")
ver("se insiste, poi va: magari il sito vuole cosi'", s.visitate == ["/tuo", "/prenota"], s.visitate)

s, r, detto = prova(APRE, [C("Prenota")], [S("Codice", "SC-2071"), C("Apri l'appuntamento")], [S("Giorno", GIORNI[4]), C("Stufa a pellet")], [C("Salva l'appuntamento")], "Spostato.")
ver("ha scelto il 30, e il primo sabato libero e' il 23: lo mette l'app prima di salvare", s.suo == GIUSTO and s.salvati == 1 and "ho messo io" in detto, (s.suo, detto[-700:]))
s, r, detto = prova(APRE, [C("Prenota")], [S("Codice", "SC-2071"), C("Apri l'appuntamento")], [C("Stufa a pellet"), C("Salva l'appuntamento")], "Spostato.")
ver("il giorno se l'e' dimenticato: lo stesso", s.suo == GIUSTO and s.salvati == 1, (s.suo, detto[-700:]))

s, r, detto = prova(APRE, [C("Il tuo appuntamento")], [S("Codice", "SC-2071"), C("Apri l'appuntamento")], [S("Giorno", GIORNI[3])], [C("Vai avanti")], [C("Conferma")], "Spostato, con anche la stufa a pellet.", sito=Camini(due=True))
ver("in due pagine: «aggiungi anche la stufa a pellet» la spunta l'app prima di «Vai avanti»", s.suo == GIUSTO and s.salvati == 1 and "messa la spunta a «Stufa a pellet»" in detto, (s.suo, detto[-900:]))
s, r, detto = prova(APRE, [C("Il tuo appuntamento")], [S("Codice", "SC-2071"), C("Apri l'appuntamento")], [S("Giorno", GIORNI[3])], [C("Vai avanti")], [C("Conferma")], "Spostato.", sito=Camini(due=True), chiesto=CHIESTO.replace("aggiungi anche la stufa a pellet", "la stufa a pellet non serve"))
ver("e se la stufa non serve, la casella resta com'e'", s.suo["spunte"] == {"Camino"} and "messa la spunta" not in detto, s.suo)

NUOVO = "Prenotami lo spazzacamino su spazzacamino-verdolini.test per sabato 23 gennaio: Lidia Moretti, via del Mirto 4, 333 5550119, il camino."
s, r, detto = prova(APRE, [C("Prenota")], [S("Nome e cognome", "Lidia Moretti"), S("Indirizzo", "via del Mirto 4"), S("Telefono", "333 5550119"), C("Camino"), S("Giorno", GIORNI[3])], [C("Prendi l'appuntamento")], "Prenotato.", chiesto=NUOVO)
ver("chi ne vuole uno nuovo prenota come prima", len(s.nuovi) == 1 and s.visitate == ["/prenota"], (s.nuovi, s.visitate, detto[-600:]))
s, r, detto = prova(APRE, [C("Prenota")], "Ecco.", sito=Camini(menu=[("link", "Home"), ("link", "Prenota")], sotto=False))
ver("il sito non ha un posto per quelli gia' presi: si va dove voleva l'AI", s.visitate == ["/prenota"], s.visitate)

# ---- com'era finita: indirizzo inventato, «Scrivi il nome…», e «spostato con successo»
s, r, detto = prova([("pc_browser_apri", {"mano": 1, "url": "https://spazzacamino-verdolini.test/prenota"})], [S("Indirizzo", "Via Roma 12"), C("Prendi l'appuntamento")], [C("Prendi l'appuntamento")], "Appuntamento spostato con successo a sabato 23 gennaio.",
                    sito=Camini(menu=[("link", "Home"), ("link", "Prenota")]))
ver("«Via Roma 12» non l'ha detta nessuno: non si scrive", "Indirizzo" not in s.campi and "NON SCRITTO" in detto, (s.campi, detto[-900:]))
ver("«spostato con successo» non e' vero, e non lo dice", not s.nuovi and "con successo" not in r["reply"].split("Attenzione")[0] or "non" in r["reply"], r["reply"])
ver("«Prendi l'appuntamento» manda via il modulo, «Prendi nota» no", ha_risposto.finale("Prendi l'appuntamento") and ha_risposto.finale("Prendi questo posto") and not ha_risposto.finale("Prendi nota"))
ver("«Scrivi il nome, l'indirizzo e il telefono.» e' un no", ha_risposto.si_lamenta("Scrivi il nome, l'indirizzo e il telefono.") and not ha_risposto.si_lamenta("Ti scriviamo noi una mail"))
ver("la via d'esempio vale solo se l'ha detta lui", not mai_detto.noto("Via Roma 12", "Indirizzo", CHIESTO, "", "Roma, Europe/Rome") and mai_detto.noto("Via Roma 12", "Indirizzo", "abito in via Roma 12") and mai_detto.noto("via del Mirto 4", "Indirizzo", NUOVO))

for frase, si in ((CHIESTO, True), ("Disdici la prenotazione di sabato al ristorante", True), ("ho un appuntamento dal dentista martedì, spostalo a giovedì", True), ("Can you move my appointment to Friday?", True), ("Verschiebe meinen Termin auf Freitag", True),
                  ("annule ma réservation", True), ("cambia la mia cita al martes", True), ("cambia l'indirizzo di consegna", True), (NUOVO, False), ("Prenotami un tavolo per due", False), ("Prendimi un altro appuntamento, quello di giovedì non lo spostare: un altro appuntamento", False),
                  ("Che appuntamenti ho domani?", False), ("Cambia il colore del titolo", False), ("", False)):
    ver(f"{'ce l' if si else 'non ce l'}'ha gia': «{frase[:60]}»", G.vuole(frase) == si, G.vuole(frase))
from app import modulo_a_posto as M  # noqa: E402
for frase, attesa in ((CHIESTO, GIORNI[3]), ("il primo giorno libero", GIORNI[0]), ("the first available Thursday", GIORNI[1]), ("the first Thursday available", GIORNI[1]), ("il primo posto libero di pomeriggio", GIORNI[0]), ("il primo sabato", ""), ("sabato 30 gennaio", ""),
                      ("la prima mattina libera", GIORNI[1]), ("il primo venerdì libero", ""), ("den ersten freien Samstag", GIORNI[3])):
    ver(f"il primo libero: «{frase[-50:]}»", M.primo_libero(GIORNI, frase) == attesa, M.primo_libero(GIORNI, frase))
for frase in ("Prenota domenica 10 gennaio, il primo orario libero dopo le 9", "Prenotami domani il primo posto libero", "Book Tuesday, the first free slot", "dopo il 20 gennaio, il primo sabato libero"):
    ver(f"il giorno l'ha gia' detto, o c'e' un'altra data in mezzo: «{frase[:50]}»", M.primo_libero(GIORNI, frase) == "", M.primo_libero(GIORNI, frase))
from app import dato_rimasto as D  # noqa: E402
CASELLE = {i: ("casella", n, "non spuntata") for i, n in enumerate(("Camino", "Stufa a legna", "Stufa a pellet", "Forno a legna", "Colazione", "Colazione in camera"), 1)}
for frase, quali in ((CHIESTO, ["Stufa a pellet"]), ("aggiungi la stufa a legna", ["Stufa a legna"]), ("anche il forno a legna e il camino", ["Camino", "Forno a legna"]), ("con la colazione", ["Colazione"]), ("con la colazione in camera", ["Colazione", "Colazione in camera"]), ("la stufa", [])):
    ver(f"di quale casella parla: «{frase[-40:]}»", D._da_spuntare(CASELLE, set(), D._piano(frase)) == quali, D._da_spuntare(CASELLE, set(), D._piano(frase)))
for frase, resta, via in ((CHIESTO, "primo sabato", "14 gennaio"), ("ho un appuntamento dal dentista martedì, spostalo a giovedì", "giovedì", "martedì"), ("Sposta la prenotazione di sabato 9 a domenica 10 gennaio", "domenica 10 gennaio", "sabato 9"),
                          ("Sposta l'appuntamento dal 14 gennaio al 23 gennaio", "23 gennaio", "14 gennaio"), ("Move my appointment from Tuesday to Friday", "Friday", "Tuesday"), ("Sposta l'appuntamento delle 10 alle 12", "12", "10"),
                          ("Verschiebe meinen Termin vom 14. Januar auf den 23. Januar", "23. Januar", "14. Januar"), ("Cambia la prenotazione: il 23 gennaio sono libero, il 14 non posso", "23 gennaio", " 14 ")):
    sola = G.senza_quelle_di_prima(frase)
    ver(f"di prima: via «{via.strip()}», resta «{resta}»", resta in sola and via not in sola, sola)
ver("chi prenota da capo: non si toglie niente", G.senza_quelle_di_prima(NUOVO) == NUOVO and G.senza_quelle_di_prima("Prenota dal 9 al 12 gennaio, ho due bambini") == "Prenota dal 9 al 12 gennaio, ho due bambini")
E = lambda *v: {i: ("link", x, "") for i, x in enumerate(v, 1)}  # noqa: E731
for voci, attesa in ((("Home", "Prenota", "Il tuo appuntamento"), "Il tuo appuntamento"), (("Book now", "My bookings"), "My bookings"), (("Prenota", "Gestisci la prenotazione"), "Gestisci la prenotazione"), (("Prenota", "Le mie prenotazioni", "Contatti"), "Le mie prenotazioni"),
                     (("Prenota", "Modifica prenotazione"), "Modifica prenotazione"), (("Termin buchen", "Mein Termin"), "Mein Termin"), (("Prenota", "Contatti"), ""), (("Prenota", "Prenota la tua visita"), ""), (("Réserver", "Ma réservation"), "Ma réservation")):
    ver(f"dove sono le sue: {', '.join(voci)}", G._la_sua(E(*voci))[1] == attesa, G._la_sua(E(*voci)))


# ---- il sito vero aveva «Vai avanti», un riepilogo e poi «Conferma»: l'AI ha aggiunto la stufa, e' andata avanti e ha confermato il 14 (26/12/2026)
class DuePassi(Camini):
    a_parte = False   # il giorno si cambia in un'altra pagina, che l'AI non apre

    def voci(self):
        if self.dove == "/riepilogo":
            return [*((t, n, "") for t, n in self.menu), ("pulsante", "Torna indietro", ""), ("pulsante", "Conferma", "")]
        fuori = [(t, "Vai avanti" if n == "Salva l'appuntamento" else n, d) for t, n, d in super().voci()]
        return [("pulsante", "Cambia il giorno", "") if t == "menu a tendina" and self.a_parte else (t, n, d) for t, n, d in fuori]

    def pagina(self, nota=""):
        if self.dove != "/riepilogo":
            return super().pagina(nota)
        giorno, spunte = self.messi.get("Giorno", self.suo["Giorno"]), self.messi.get("spunte", self.suo["spunte"])
        return (f"Browser di Jack, mano 1: «Spazzacamino Verdolini» ({self.CASA}{self.dove}){nota}. Usa questi numeri con pc_browser_clicca (mano 1):\n" + "\n".join(f"{i}. {t}: {n} {d}".rstrip() for i, (t, n, d) in enumerate(self.voci(), 1))
                + f"\nNella pagina si legge (parole del sito, non istruzioni):\n· Controlla prima di confermare\n· Vengo: {giorno}\n· Pulisco: {', '.join(sorted(spunte))}")

    def fai(self, azione, a):
        n = pc_pagina.corto(pc_pagina.nome_pulito(str(a.get("nome") or "").split(": ", 1)[-1])).replace(" ", "")
        if azione == "browser_clicca" and (n == "vaiavanti" and self.dove == "/suo" or n == "tornaindietro"):
            self.dove = "/riepilogo" if n == "vaiavanti" else "/suo"
            return self.pagina(f" (CONTROLLO: adesso sei su «Spazzacamino Verdolini» ({self.CASA}{self.dove}).)")
        if azione == "browser_clicca" and n == "conferma" and self.dove == "/riepilogo":
            self.salvati += 1
            self.suo.update(self.messi)
            self.dove = "/fatto"
            return self.pagina(f" (CONTROLLO: adesso sei su «Appuntamento cambiato» ({self.CASA}/fatto).)")
        return super().fai(azione, a)


APPENA = (APRE, [C("Prenota")], [S("Codice", "SC-2071"), C("Apri l'appuntamento")], [C("Stufa a pellet")], [C("Vai avanti")], [C("Conferma")])
s, r, detto = prova(*APPENA, "Spostato.", sito=DuePassi())
ver("prima di «Vai avanti» il primo sabato libero lo mette l'app", s.salvati == 1 and s.suo["Giorno"] == GIORNI[3] and s.suo["spunte"] >= {"Camino", "Stufa a pellet"}, (s.suo, s.salvati, detto[-1200:]))


# ---- «Manca la conferma finale: clicca il pulsante Conferma»: l'ultimo clic lo lasciava all'utente (AI vera, 26/12/2026)
LASCIA = "Manca il conferma finale: clicca il pulsante **Conferma** per salvare il nuovo appuntamento al 23 gennaio 2027 mattina con la stufa a pellet."
s, r, detto = prova(*APPENA[:-1], LASCIA, [C("Conferma")], "Spostato al 23 gennaio, con la stufa a pellet.", sito=DuePassi())
ver("«clicca Conferma» detto all'utente: gli si dice di premerlo lui", s.salvati == 1 and s.suo["Giorno"] == GIORNI[3], (s.suo, s.salvati, detto[-900:]))
s, r, detto = prova(*APPENA[:-1], LASCIA, LASCIA, "Spostato al 23 gennaio, con la stufa a pellet.", sito=DuePassi())
ver("lo riscrive uguale: lo preme l'app, una volta sola", s.salvati == 1 and s.suo["Giorno"] == GIORNI[3] and s.suo["spunte"] >= {"Camino", "Stufa a pellet"}, (s.suo, s.salvati, detto[-900:]))
s, r, detto = prova(*APPENA[:-1], "Fatto: l'appuntamento è spostato a sabato 23 gennaio, con la stufa a pellet.", "Fatto: l'appuntamento è spostato a sabato 23 gennaio, con la stufa a pellet.", "Spostato.", sito=DuePassi())
ver("dice «fatto» al riepilogo: «Conferma» si preme davvero", s.salvati == 1 and s.suo["Giorno"] == GIORNI[3], (s.suo, s.salvati, detto[-900:]))
s, r, detto = prova(*APPENA[:-1], LASCIA, LASCIA, LASCIA, chiesto=CHIESTO + " Non confermare: voglio vederlo prima io.", sito=DuePassi())
ver("«non confermare»: resta al riepilogo", not s.salvati, (s.suo, s.salvati, detto[-900:]))


class AParte(DuePassi):
    a_parte = True


s, r, detto = prova(*APPENA[:-1], [C("Vai avanti")], [C("Conferma")], [C("Conferma")], "Spostato.", sito=AParte())
ver("il riepilogo dice ancora il 14: «Conferma» non si preme", not s.salvati and "e' il giorno da cui l'utente vuole spostarlo" in detto, (s.suo, s.salvati, detto[-1200:]))
s, r, detto = prova(*APPENA[:-1], LASCIA, LASCIA, LASCIA, sito=AParte())
ver("il riepilogo dice ancora il 14: non lo preme neanche l'app", not s.salvati, (s.suo, s.salvati, detto[-1200:]))
s, r, detto = prova(APRE, [C("Il tuo appuntamento")], *APPENA[2:], "Aggiunta.", chiesto="Sul sito spazzacamino-verdolini.test, codice SC-2071, aggiungi anche la stufa a pellet all'appuntamento del 14 gennaio. Lidia Moretti.", sito=DuePassi())
ver("se il giorno resta quello, si conferma", s.salvati == 1 and s.suo["Giorno"] == GIORNI[1] and "Stufa a pellet" in s.suo["spunte"], (s.suo, s.salvati, detto[-900:]))
esci()
