"""«Rifai questa stessa chiamata: questa volta parte», e rifatta uguale si sentiva dire «hai gia' provato esattamente questa azione»: il promemoria delle 17, chiesto tre volte, non nasceva mai (26/12/2026).

Chi invita a rifarla, e chi ferma una volta sola per com'e' scritta una cosa, la seconda volta decide di nuovo. Tutto il resto resta fermo: chi ripete uguale di solito sta girando a vuoto."""
import re

from casa_finta import DOC, SC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from app import ragionamento as Q

A = {"nome": "Rossi Anna", "numero": 4}
INVITA = ("NON CLICCATO: prima salva. In «Mensa» hai cambiato «Senza uova», e «Salva scheda» non l'hai premuto. Premi prima «Salva scheda»; se quel cambio non serve piu', rifai questa stessa chiamata: questa volta parte.",
          "NON FATTO: mentre lo diceva l'utente si e' corretto. Vale «alle 16», non «alle 17»: rifai la stessa chiamata con «alle 16».",
          "NON SCRITTO: nel testo hai lasciato «[Nome]». Scrivi al suo posto quello vero.",
          "NON SCRITTO: «Anna non viene perche' ha litigato» racconta una cosa che l'utente ha detto solo a te, per spiegarti perche' si correggeva.",
          "NON SCRITTO: «PER ME: chiedere lo sconto» dice agli altri una cosa che negli appunti l'utente ha segnato per se'.",
          "Errore: Non ho toccato niente: l'utente ha parlato di «fatture», e «foto.jpg» non sembra dello stesso tipo. Se invece va bene cosi', ripeti la stessa identica chiamata.",
          "NON MANDATO (niente e' stato scritto ne' mandato): il controllo prima dell'invio ha un dubbio: «Anna» o «Anna Lavoro»?\nRicontrolla. Se sbaglia, rifai la stessa identica azione.",
          "NON FATTO: questa è «Rossi Anna», e l'utente ha detto proprio «Rossi Annalisa», che è il numero 7: scegli quello. Se vuoi davvero questo, rifai la stessa chiamata.",
          "NON RINOMINATO: hai cambiato i titoli. Rifai la stessa chiamata coi nomi giusti.")   # dal 26/12 conta come non fatta: se insiste passa, la terza volta no
RESTA = ("NON CAMBIATA: «Finocchi» l'hai gia' tolta tu poco fa, e cliccarla ancora la rimette com'era.", "NON CLICCATO: la riga 4 e' «Rossi Anna», e l'utente ha detto «Verdi»: e' la riga 7.", "NON PREMUTO: «Elimina» fa proprio quello che l'utente ha detto di non fare: «non cancellarla».",
         "NON FATTO: l'utente non ha chiesto di stampare niente.", "Errore: «Rossi Anna» non c'e' in questa finestra.", "NON FATTO: quella che va tolta e' la riga 5. Rifai la stessa chiamata con «quale»: «riga 5».")
for nome in ("pc_clicca_elemento", "pc_foglio", "pc_file_cambia", "crea_promemoria"):
    for detto in INVITA:
        if not Q.fallito(nome, detto):
            continue
        q = Q.Quaderno("prova")
        q.registra(nome, A, detto)
        una = q.gia_fallito(nome, A)
        q.registra(nome, A, detto)
        ver(not una and q.gia_fallito(nome, A), f"{nome}: si rifa' una volta, e poi basta: {detto[:60]}", (una, q.gia_fallito(nome, A)))
    for detto in RESTA:
        q = Q.Quaderno("prova")
        q.registra(nome, A, detto)
        ver(q.gia_fallito(nome, A) or not Q.fallito(nome, detto), f"{nome}: uguale non si rifa': {detto[:60]}")

# ---- una richiesta intera: il documento fermato per un segnaposto, e l'AI insiste
pulita()
SCRIVI = [("pc_file_cambia", {"azione": "scrivi", "file": ["avviso portone.txt"], "cartella": "Desktop", "testo": "Si avvisano i condomini che sabato il portone resta aperto per il trasloco di [inserire nome], che ringrazia tutti per la pazienza."})]
r, v = jack("scrivimi un avviso per il portone in un file di testo sul desktop, avviso portone: sabato resta aperto per il trasloco", SCRIVI, SCRIVI, "Fatto: l'avviso è sul desktop.")
nota = [str(m["content"]) for m in v[-1] if m["role"] == "tool"]
ver(nota and nota[0].startswith("NON SCRITTO: nel testo hai lasciato"), "la prima volta si dice che c'e' un segnaposto", nota[:1])
ver((SC / "avviso portone.txt").exists() and not any("hai gia' provato" in x for x in nota), "se insiste il documento nasce", nota)
# ---- l'errore vero del computer invece non si ripete uguale
pulita()
SPOSTA = [("pc_file_cambia", {"azione": "sposta", "file": ["Desktop/non c'e'.txt"], "in": "Documenti"})]
r, v = jack("sposta il file non c'è.txt dal desktop nei documenti", SPOSTA, SPOSTA, "Quel file sul desktop non c'è.")
nota = [str(m["content"]) for m in v[-1] if m["role"] == "tool"]
ver(len(nota) == 2 and re.search("gia' provato", nota[1]) and not list(DOC.iterdir()), "un errore del computer rifatto uguale resta fermo", nota)
fine()
