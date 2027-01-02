"""Chi ha scritto cosa: una frase attaccata alla persona sbagliata faceva ritirare dal torneo un'altra coppia (2/1/2027)."""
import time

from casa_finta import fine, ver
from app import chi_ha_scritto as P
from app import programmino as Q

# il testo, e per ogni messaggio chi l'ha scritto e come comincia quello che dice ("" = non si sa chi)
CASI = [
    ('WhatsApp Android', '28/12/26, 18:40 - Ada Neri: Io e Ugo il 5 febbraio non ci siamo\n28/12/26, 18:52 - Bea Moro: Noi ci ritiriamo\nmi dispiace\n29/12/26, 09:10 - Lia Serra: <Media omessi>\n29/12/26, 09:11 - +39 333 1234567: ci sono\n',
     [('Ada Neri', 'Io e Ugo il 5 febbraio n'), ('Bea Moro', 'Noi ci ritiriamo\nmi disp'), ('Lia Serra', '<Media omessi>'), ('+39 333 1234567', 'ci sono')]),
    ('WhatsApp iPhone', '[28/12/26, 18:40:12] Ada Neri: Io e Ugo il 5 febbraio non ci siamo\n[28/12/26, 18:52:01] Bea Moro: Noi ci ritiriamo\n[29/12/26, 09:10:44] ~ Lia: Questo messaggio è stato eliminato.\n',
     [('Ada Neri', 'Io e Ugo il 5 febbraio n'), ('Bea Moro', 'Noi ci ritiriamo'), ('Lia', 'Questo messaggio è stato')]),
    ('due punti e a capo', 'Ada Neri, 28 dicembre\nCi siamo sempre, a presto!\n\nBea Moro, 29 dicembre:\nNoi purtroppo ci ritiriamo.\n\nLia Serra, 30 dicembre\nCi siamo anche noi sempre.',
     [('Ada Neri', 'Ci siamo sempre, a prest'), ('Bea Moro', 'Noi purtroppo ci ritiria'), ('Lia Serra', 'Ci siamo anche noi sempr')]),
    ('due punti e a capo in tutti', 'Ada Neri, 28 dicembre:\nCi siamo sempre, a presto!\n\nBea Moro, 29 dicembre:\nNoi purtroppo ci ritiriamo.',
     [('Ada Neri', 'Ci siamo sempre, a prest'), ('Bea Moro', 'Noi purtroppo ci ritiria')]),
    ('uno col numero di telefono', 'Ada Neri, 28 dicembre\nNoi ci siamo sempre.\n\n+39 333 1234567, 29 dicembre\nNoi purtroppo ci ritiriamo.\n\nLia Serra, 30 dicembre\nCi siamo anche noi sempre.',
     [('Ada Neri', 'Noi ci siamo sempre.'), ('+39 333 1234567', 'Noi purtroppo ci ritiria'), ('Lia Serra', 'Ci siamo anche noi sempr')]),
    ('nome e numero', 'Ada Neri (333 1234567), 28 dicembre\nNoi ci siamo sempre.\n\nBea Moro (333 7654321), 29 dicembre\nCi ritiriamo',
     [('Ada Neri', 'Noi ci siamo sempre.'), ('Bea Moro', 'Ci ritiriamo')]),
    ('uno minuscolo', 'Ada Neri, 28 dicembre\nNoi ci siamo sempre.\n\nbea moro, 29 dicembre\nNoi purtroppo ci ritiriamo.\n\nLia Serra, 30 dicembre\nCi siamo anche noi sempre.',
     [('Ada Neri', 'Noi ci siamo sempre.'), ('bea moro', 'Noi purtroppo ci ritiria'), ('Lia Serra', 'Ci siamo anche noi sempr')]),
    ('ieri / oggi', 'Ada Neri, 28 dicembre\nNoi ci siamo sempre.\n\nLia Serra, 30 dicembre\nCi siamo anche noi sempre.\n\nBea Moro, ieri 18:40\nNoi purtroppo ci ritiriamo.\n\nPia Longo, lunedì\nIl 5 non ci siamo',
     [('Ada Neri', 'Noi ci siamo sempre.'), ('Lia Serra', 'Ci siamo anche noi sempr'), ('Bea Moro', 'Noi purtroppo ci ritiria'), ('Pia Longo', 'Il 5 non ci siamo')]),
    ('senza virgola', 'Ada Neri, 28 dicembre\nNoi ci siamo sempre.\n\nBea Moro 29 dicembre\nNoi purtroppo ci ritiriamo.\n\nLia Serra, 30 dicembre\nCi siamo anche noi',
     [('Ada Neri', 'Noi ci siamo sempre.'), ('Bea Moro', 'Noi purtroppo ci ritiria'), ('Lia Serra', 'Ci siamo anche noi')]),
    ('ora davanti / trattino', 'Ada Neri - 28/12/2026 - 18:40\nNoi ci siamo sempre.\n\nBea Moro - 29/12/2026 18:40\nNoi ci ritiriamo.\n\nLia Serra - 30/12/2026\nAnche noi ci siamo',
     [('Ada Neri', 'Noi ci siamo sempre.'), ('Bea Moro', 'Noi ci ritiriamo.'), ('Lia Serra', 'Anche noi ci siamo')]),
    ('i giorni dentro al messaggio', 'Ada Neri, 28 dicembre\nEcco quando possiamo:\nLunedì (11/01): sì\nMartedì (12/01): no, abbiamo la cena\n\nBea Moro, 29 dicembre\nNoi il 5 febbraio non ci siamo.',
     [('Ada Neri', 'Ecco quando possiamo:\nLu'), ('Bea Moro', 'Noi il 5 febbraio non ci')]),
    ('luogo e data', 'Ada Neri, 28 dicembre\nVi incollo la lettera del circolo:\nLatina, 15 dicembre 2026\nIl circolo resta chiuso venerdì 12 febbraio.\nNoi comunque ci siamo.\n\nBea Moro, 29 dicembre\nNoi il 5 febbraio non ci siamo.',
     [('Ada Neri', 'Vi incollo la lettera de'), ('Bea Moro', 'Noi il 5 febbraio non ci')]),
    ('firma in fondo', 'Ciao, noi il 5 febbraio non ci siamo.\nAda Neri, 28 dicembre\n\nNoi ci ritiriamo, mi dispiace.\nBea Moro, 29 dicembre\n\nNoi ci siamo sempre!\nLia Serra, 30 dicembre',
     [('Ada Neri', 'Ciao, noi il 5 febbraio '), ('Bea Moro', 'Noi ci ritiriamo, mi dis'), ('Lia Serra', 'Noi ci siamo sempre!')]),
    ('mail copiate', 'Da: Ada Neri <ada@example.it>\nInviato: lunedì 28 dicembre 2026 18:40\nA: circolo@example.it\nOggetto: torneo\n\nNoi il 5 febbraio non ci siamo.\n\nDa: Bea Moro <bea@example.it>\nInviato: martedì 29 dicembre 2026 09:12\nA: circolo@example.it\nOggetto: torneo\n\nCi ritiriamo.',
     [('Ada Neri', 'Noi il 5 febbraio non ci'), ('Bea Moro', 'Ci ritiriamo.')]),
    ('Il giorno ... ha scritto', 'Il giorno lun 28 dic 2026 alle ore 18:40 Ada Neri <ada@example.it> ha scritto:\nNoi il 5 febbraio non ci siamo.\n\nIl giorno mar 29 dic 2026 alle ore 9:12 Bea Moro <bea@example.it> ha scritto:\nCi ritiriamo.',
     [('Ada Neri', 'Noi il 5 febbraio non ci'), ('Bea Moro', 'Ci ritiriamo.')]),
    ('nomi lunghi e titoli', 'Maria Grazia De Santis Verdolini, 28 dicembre\nNoi ci siamo sempre.\n\nDott.ssa Ada Neri, 29 dicembre\nNoi ci ritiriamo.\n\nAda Neri e Ugo Pace, 30 dicembre\nCi siamo sempre anche noi\n\nAda Neri (squadra Briscola), 2 gennaio\nCi ritiriamo pure noi',
     [('Maria Grazia De Santis Verdolini', 'Noi ci siamo sempre.'), ('Dott.ssa Ada Neri', 'Noi ci ritiriamo.'), ('Ada Neri e Ugo Pace', 'Ci siamo sempre anche no'), ('Ada Neri', 'Ci ritiriamo pure noi')]),
    ('emoji e soprannomi', 'Ada Neri 🌸, 28 dicembre\nNoi ci siamo sempre.\n\nZio Ugo, 29 dicembre\nNoi ci ritiriamo.\n\nBea ❤️, 30 dicembre\nIl 5 febbraio no',
     [('Ada Neri', 'Noi ci siamo sempre.'), ('Zio Ugo', 'Noi ci ritiriamo.'), ('Bea', 'Il 5 febbraio no')]),
    ('risposta breve', 'Ada Neri, 28 dicembre\nOk\n\nBea Moro, 29 dicembre\nNoi ci ritiriamo.\n\nLia Serra, 30 dicembre\nSì',
     [('Ada Neri', 'Ok'), ('Bea Moro', 'Noi ci ritiriamo.'), ('Lia Serra', 'Sì')]),
    ('messaggio eliminato e foto', 'Ada Neri, 28 dicembre\nMessaggio eliminato\n\nBea Moro, 29 dicembre\n\nLia Serra, 30 dicembre\nNoi ci ritiriamo, scusate',
     [('Ada Neri', 'Messaggio eliminato'), ('Bea Moro', ''), ('Lia Serra', 'Noi ci ritiriamo, scusat')]),
    ('testo prima di tutto', 'Ci ritiriamo noi, scusate!\n\nAda Neri, 28 dicembre\nNoi ci siamo sempre.\n\nBea Moro, 29 dicembre\nNoi anche',
     [('', 'Ci ritiriamo noi, scusat'), ('Ada Neri', 'Noi ci siamo sempre.'), ('Bea Moro', 'Noi anche')]),
    ('nota in fondo', "Ada Neri, 28 dicembre\nNoi ci siamo sempre.\n\nBea Moro, 29 dicembre\nNoi anche siamo presenti.\n\nNOTE MIE\nIl circolo e' chiuso il 12 febbraio. La coppia Serra si ritira.",
     [('Ada Neri', 'Noi ci siamo sempre.'), ('Bea Moro', 'Noi anche siamo presenti'), ('', "NOTE MIE\nIl circolo e' c")]),
    ('appuntamenti, non messaggi', 'Verdi Ada, 12/03: visita di controllo\nNeri Ugo, 14/03: ritiro analisi\nMoro Bea, 15/03: prima visita',
     [('Verdi Ada', 'visita di controllo'), ('Neri Ugo', 'ritiro analisi'), ('Moro Bea', 'prima visita')]),
    ('compleanni', 'Ada Neri, 28 dicembre: regalo un libro\nUgo Pace, 3 gennaio: torta al limone\n',
     [('Ada Neri', 'regalo un libro'), ('Ugo Pace', 'torta al limone')]),
]
for nome, testo, attesi in CASI:
    trovati = [(m["chi"], m["testo"][:24]) for m in P.messaggi(testo)]
    ver(trovati == attesi, nome, (trovati, attesi))
    ver(P.sono(testo), f"{nome}: e' fatto di messaggi")

# ---- una riga che sembra il nome di qualcuno e non si capisce: meglio dire che non si sa
for testo in ("Ada Neri, 28 dicembre\nNoi ci siamo sempre.\n\nBea & C. Snc/2, 29 dicembre\nNoi purtroppo ci ritiriamo.\n\nLia Serra, 30 dicembre\nCi siamo anche noi.",
              "Ada Neri, 28 dicembre\nNoi ci siamo sempre.\n\nBea #1 29/12\nNoi ci ritiriamo.\n\nLia Serra, 30 dicembre\nCi siamo anche noi."):
    ver(not P.sono(testo), f"c'e' un dubbio: {testo[45:66]!r}", P.messaggi(testo))
# ---- questi non sono messaggi
for testo in ("", "Cari soci,\nci vediamo il 28 dicembre.\nAda Neri", "Latina, 15 dicembre 2026\n\nGentile cliente, la informiamo che il contratto scade.\n\nCordiali saluti", "Lunedì 11 gennaio: palestra\nMartedì 12 gennaio: piscina\nMercoledì 13 gennaio: riposo",
              "Scadenza, 12/03\nbollo auto\n\nTotale, 14/03\n35 euro", "Nome | Data\nAda | 12/03\nBea | 14/03", None, 7):
    ver(not P.sono(testo), f"non sono messaggi: {str(testo)[:30]!r}", P.messaggi(testo))
ver([m["chi"] for m in P.messaggi("Marco Conti, 3 marzo\nIo ci sono.\n\nGiovanna Serra, 4 marzo\nIo invece no.\n\nMaria, 5 marzo\nForse vengo.")] == ["Marco Conti", "Giovanna Serra", "Maria"], "Marco non e' marzo, Giovanna non e' giovedi'")

# ---- una chat di WhatsApp letta battuta per battuta: i numeri senza nome e i nomi con le faccine
CHAT = "28/12/26, 18:40 - I messaggi sono crittografati end-to-end.\n28/12/26, 18:41 - Ada Neri: Noi ci siamo\n28/12/26, 18:42 - Bea Moro 🌸: anche noi\n28/12/26, 18:43 - +39 333 1234567: noi ci ritiriamo\n28/12/26, 18:44 - Bea Moro 🌸: peccato\nci mancherete\n28/12/26, 18:46 - Ada Neri: ok"
ver([(b["chi"], b["testo"], b["prima_chi"]) for b in Q.battute(CHAT)] == [("Ada Neri", "Noi ci siamo", ""), ("Bea Moro", "anche noi", "Ada Neri"), ("+39 333 1234567", "noi ci ritiriamo", "Bea Moro"), ("Bea Moro", "peccato\nci mancherete", "+39 333 1234567"), ("Ada Neri", "ok", "Bea Moro")], "la chat, battuta per battuta", Q.battute(CHAT))
for s in ("Ada Neri, 28 dicembre\n" * 15000, "a" * 400000, "Ada " * 90000, "28/12/26, 18:40 - Ada: x\n" * 15000, "Da: a\nInviato: 3\n" * 20000, "il giorno 3 " * 30000, ("parola " * 300 + "\n") * 180, "+39 333 " * 40000, "Da: " + "<" * 300000):
    ini = time.time()
    P.sono(s), Q.battute(s)
    ver(time.time() - ini < 3, f"un testo enorme non blocca: {s[:14]!r}", round(time.time() - ini, 2))
# ---- una riga che finisce con un giorno e' quello che ha scritto, non chi (un revisore, 2/1/2027)
for detto in ("Ho pagato ieri", "Vengo volentieri", "Bonifico fatto ieri", "Gioco solo venerdì", "Torno lunedì sera", "Libera martedì", "Partiamo domenica", "Confermo 15 gennaio", "Ti chiamo dopo 18:30", "Giochiamo contro Ugo Verdi, 15 gennaio"):
    for davanti in ("", "Ciao a tutti!\n\n"):
        mm = P.messaggi(f"Ada Neri, 28 dicembre\n{davanti}{detto}\n\nBea Moro, 29 dicembre\nCi ritiriamo, mi dispiace.\n\nIvo Conti, 30 dicembre\nIo ci sono tutti i venerdì.\n\nugo verdi, 30 dicembre\nPer me va bene giocare alle nove.")
        ver([m["chi"].lower() for m in mm] == ["ada neri", "bea moro", "ivo conti", "ugo verdi"] and detto in mm[0]["testo"], f"{'dopo una riga vuota' if davanti else 'subito sotto'}: {detto}", [(m["chi"], m["testo"][:40]) for m in mm])
fine()
