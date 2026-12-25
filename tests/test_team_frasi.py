"""Come parla davvero chi lavora: ogni frase deve finire nella scheda giusta, col dato gia' davanti, senza nessuna AI (25/12/2026).
Settore, frase, chiede di scrivere, cosa ci deve essere nella nota (None: non parla dei suoi dati e resta libera di cercare)."""
import pathlib
import re

qui = pathlib.Path(__file__).resolve().parent / "test_team_accanto.py"
exec(compile(qui.read_text(encoding="utf-8").split("# --- ogni domanda dei mestieri")[0], str(qui), "exec"))   # la stessa azienda inventata di quella prova

FRASI = [
("edilizia","quali assicurazioni scadono a breve",0,"daily"),("edilizia","il ducato quando fa la revisione?",0,"ducato"),("edilizia","che bollo devo pagare per i furgoni",0,""),
("officine","quando vengono a prendere l'olio?",0,"olio esausto"),("officine","hanno portato via 60 kg di batterie",1,"scarico"),("officine","quanto olio esausto abbiamo fermo",0,"120"),
("falegnami","Prepara un ordine a Casa Betulla per 10 pezzi di rovere",1,"fornitore"),("falegnami","fai un ordine a Forniture Larici: 20 viti",1,"ordini_fornitori"),("falegnami","fai un ordine al Condominio Olmi per 2 porte",1,"olmi"),("falegnami","quali ordini dobbiamo ancora mandare?",0,""),
("edilizia","oggi al cantiere di via Roma: posato il manto, 3 persone",1,"due scritture"),("edilizia","che cantieri abbiamo aperti?",0,"cantieri"),
("bar","ieri quanto abbiamo fatto di cassa",0,"640"),("bar","cassa di oggi: 350 contanti e 900 bancomat",1,"giorni"),("bar","quanto abbiamo incassato questa settimana?",0,"chiusure di cassa"),("bar","incasso di oggi 1200",1,"giorni"),
("bar","quanti soldi sono entrati ieri con le carte?",0,"430"),
("bar","chi viene al colloquio?",0,"galassi"),("bar","quando ho il colloquio con serena galassi?",0,"15:00"),("bar","segna che dario ferretti non va bene",1,"ferretti"),("bar","sposta il colloquio di serena a lunedi",1,"galassi"),
("bar","che candidati abbiamo?",0,"galassi"),("bar","mi serve un barista, scrivi l'annuncio",0,"retribuzione"),("bar","quanto mi costa un cameriere a 1400 lordi",0,"contribut"),
("bar","il corso haccp di luca scade il 3 maggio 2027",1,"documenti_azienda"),("bar","cosa c'è da rinnovare?",0,"durc"),("bar","abbiamo il durc in regola?",0,"durc"),("bar","quando scadono gli estintori",0,"estintor"),
("ascensori","chi devo fatturare di canone questo mese?",0,"olmi"),("ascensori","quanto ci entra di canoni al mese?",0,"150"),("ascensori","quando scade il contratto dello studio tigli",0,"tigli"),("ascensori","aggiungi un contratto di manutenzione al bar verdolini, 80 euro al mese",1,"canoni"),("ascensori","disdetta dello studio tigli entro quando?",0,"tigli"),
("ncc","che corse ho domani",0,"aeroporto"),("ncc","domani a che ora parto?",0,"06:00"),("ncc","segna una corsa per il bar verdolini domani alle 9 dalla stazione all'aeroporto, 70 euro",1,"servizi_ncc"),
("gommisti","ce le abbiamo le gomme del condominio olmi?",0,"scaffale 2"),("gommisti","chi ha le gomme da cambiare?",0,"battistrada"),("gommisti","metti le estive della bianchini allo scaffale 9",1,"gomme"),
("ospitalita","chi arriva oggi?",0,"rovere"),("ospitalita","in che camera sta ferretti?",0,"5"),("ospitalita","chi parte dopodomani?",0,"ferretti"),("ospitalita","alloggiati web: chi manca?",0,"rovere"),
("associazioni","cosa si è deciso nell'ultimo consiglio?",0,"via corta"),("associazioni","scrivi il verbale: il consiglio ha deciso di comprare le maglie, 6 presenti",1,"verbali"),
("commercialisti","quali clienti devo riverificare per l'antiriciclaggio?",0,"olmi"),
("edilizia","che targa ha il ducato?",0,"fk123ab"),("edilizia","ho fatto la revisione al daily, la prossima è il 3 marzo 2029",1,"daily"),("noleggio","che cosa è fuori adesso?",0,""),
("ristoranti","chiusura di ieri: 500 contanti 700 carte 120 buoni",1,"giorni"),("ristoranti","quanto abbiamo incassato la settimana scorsa?",0,"settimana scorsa"),("negozi","incassi di oggi?",0,"oggi"),
("caldaie","quali contratti di manutenzione stanno per scadere",0,"tigli"),("caldaie","il canone di olmi passa a 170 euro",1,"olmi"),("bar","chi è il candidato migliore?",0,"galassi"),("bar","segna un colloquio con livia rovere giovedi alle 10",1,"personale"),
("ospitalita","ho comunicato i rovere alla questura",1,"rovere"),("ospitalita","aggiungi un ospite: Livia Rovere, camera 7, da oggi a domenica",1,"ospiti"),("ospitalita","quanta tassa di soggiorno devo versare?",0,""),
("avvocati","di quali clienti scade l'identificazione?",0,"olmi"),
("bar","quanto prende un barista in media?",0,None),("edilizia","ogni quanto si fa la revisione di un furgone?",0,None),("ospitalita","quanto è la tassa di soggiorno a firenze?",0,None),("bar","quanto dura il corso haccp?",0,None),
("bar","come si pulisce la macchina del caffè?",0,None),("officine","quanto olio va in una panda?",0,None),("ospitalita","che documenti servono per aprire un b&b?",0,None),("bar","che cos'è l'haccp?",0,None),("ncc","quanto costa la licenza ncc a roma?",0,None),("bar","dimmi una barzelletta",0,None),("officine","come si smaltisce l'olio esausto?",0,None),("associazioni","come si scrive un verbale?",0,None),
]
capi = {}
for s, frase, scrive, deve in FRASI:
    if s not in capi:
        team_catalogo.SETTORI[s]["moduli"] = list(dict.fromkeys([*team_catalogo.SETTORI[s]["moduli"], "documenti_azienda", "personale"]))
        capi[s] = azienda(s)
    g = A.guarda(frase, capi[s])
    nota = re.sub(r"\.(?=\d{3})", "", A.piatto(g.testo))
    if deve is None:
        ver(not g.suo, f"{s}, non e' dei suoi dati: «{frase}»", nota[:300])
    else:
        ver((g.suo or bool(g.testo)) and bool(scrive) == g.scrive and deve in nota, f"{s}: «{frase}»", (g.suo, g.scrive, nota[:300]))
print(f"{conti['ok']} ok, {conti['fail']} falliti")
raise SystemExit(1 if conti["fail"] else 0)
