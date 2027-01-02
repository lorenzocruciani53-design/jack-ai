"""Il manuale di Jack: la voce giusta accanto alla domanda, e niente quando non c'entra (app/manuale.py).
Uso: python tests/test_manuale.py"""
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
sys.stdout.reconfigure(encoding="utf-8")
from app import manuale as m  # noqa: E402

falliti = 0


def ok(vero, cosa):
    global falliti
    falliti += not vero
    print(("ok  " if vero else "NO  ") + cosa)


VOCI = {
    "casa": [
        {"nome": "Calcare sul rubinetto", "chiede": ["macchie bianche sul rubinetto", "togliere il calcare", "rubinetto incrostato", "acqua dura incrostazioni"],
         "sapere": "Aceto o acido citrico su un panno per 20 minuti, poi risciacquare. Mai sul marmo.", "mai": "Raschiare col ferro riga la cromatura."},
        {"nome": "Rubinetto che gocciola", "chiede": ["il rubinetto perde", "goccia che cade di notte", "lavandino gocciola", "cambiare guarnizione"],
         "sapere": "Chiudere l'acqua, svitare la maniglia e cambiare la guarnizione o la cartuccia."},
        {"nome": "Zanzare in casa", "chiede": ["tenere lontane le zanzare", "punture di zanzara di notte", "zanzariere", "zanzare in camera"],
         "anche": ["insetti che ronzano vicino all'orecchio", "pizzicotti pruriginosi sulle caviglie"],
         "sapere": "Zanzariere alle finestre e niente acqua ferma nei sottovasi."},
        {"nome": "Scossa dal rubinetto", "vuole": ["scossa", "corrente", "formicolio"], "chiede": ["prendo la scossa dal rubinetto", "formicolio toccando il rubinetto", "corrente nel rubinetto", "scossa sotto la doccia dal rubinetto"],
         "sapere": "Staccare la corrente dal quadro e chiamare un elettricista: la massa a terra non funziona."},
        {"nome": "Regola vecchia", "chiede": ["bollino vecchio della stufa", "bollino stufa", "stufa a pellet bollino", "controllo stufa"],
         "sapere": "Una regola che non vale più, da non usare mai più nelle risposte.", "fino": "2020-01-01"},
        {"nome": "Avere le mani bucate", "detto": True, "chiede": ["che significa avere le mani bucate", "mani bucate modo di dire", "perché si dice mani bucate", "da dove viene mani bucate"],
         "sapere": "Vuol dire spendere troppo e non riuscire a tenere da parte i soldi."}],
    "legge": [
        {"nome": "Cane che abbaia nel condominio", "chiede": ["il cane del vicino abbaia sempre", "cane abbaia di notte", "vicini cane rumore", "posso tenere un cane in condominio"],
         "sapere": "Il regolamento non può vietare gli animali. Se il rumore è continuo si scrive al vicino, poi all'amministratore."},
        {"nome": "Bolletta mai arrivata", "chiede": ["non mi arriva la bolletta", "bolletta non ricevuta", "bolletta in ritardo", "devo pagare la bolletta che non ho avuto"],
         "sapere": "Va pagata lo stesso: si chiede una copia al fornitore o la si guarda nell'area clienti."}],
}
with tempfile.TemporaryDirectory() as cartella:
    for nome, voci in VOCI.items():
        (Path(cartella) / f"{nome}.json").write_text(json.dumps(voci, ensure_ascii=False), "utf-8")
    (Path(cartella) / "rotto.json").write_text("[{", "utf-8")
    vero, m._indice = m._indice, m._Indice(Path(cartella))

    def primo(domanda):
        return next((v["nome"] for _, _, v in m.trova(domanda)), "")

    for domanda, voce in (("come tolgo le macchie bianche dal rubinetto?", "Calcare sul rubinetto"), ("il rubinetto della cucina gocciola tutta la notte", "Rubinetto che gocciola"),
                          ("rubinetti incrostati, rimedi?", "Calcare sul rubinetto"), ("Il cane dei vicini abbaia di notte, che posso fare?", "Cane che abbaia nel condominio"),
                          ("non mi è arrivata la bolletta, la devo pagare?", "Bolletta mai arrivata"), ("ZANZARE IN CAMERA AIUTO", "Zanzare in casa")):
        ok(primo(domanda) == voce, f"«{domanda}» -> {primo(domanda) or 'niente'}")
    ok(primo("c'è un insetto che mi ronza nell'orecchio") == "Zanzare in casa", "anche con parole che ne' il nome ne' le domande hanno")
    ok(all("anche" not in v for _, v in m._indice.voci), "quelle frasi servono solo a cercare: poi non occupano memoria")
    ok(primo("dal rubinetto prendo una leggera scossa") == "Scossa dal rubinetto" and all("Scossa dal rubinetto" not in [v["nome"] for _, _, v in m.trova(d, 9, tutte=True)] for d in ("rubinetto", "toccando il rubinetto resta sporco", "il rubinetto della doccia")),
       "«vuole»: la voce esce solo con una di quelle parole")
    for domanda in ("quanto è alto il Monte Rosa?", "scrivi una poesia sul mare", "ciao", "", "che tempo fa domani a Lodi?", "mio cugino compra una moto nuova", "bollino della stufa a pellet"):
        ok(primo(domanda) == "", f"niente per «{domanda}»" + (f" (trovato {primo(domanda)})" if primo(domanda) else ""))
    # Chi continua il discorso e chi lo cambia: conta la voce di prima se le parole nuove ci stanno, se no resta possibile e non chiude la porta al web.
    PRIMA = [{"role": "user", "content": "come tolgo il calcare dal rubinetto?"}, {"role": "assistant", "content": "Con l'aceto."}]
    def quali(domanda, vocale=False):
        sicure, forse = m.scelte(domanda, PRIMA, vocale)
        return [v["nome"] for v in sicure], [v["nome"] for v in m.da_sole(forse)]
    for f in ("e se è di marmo?", "perché?", "ah sì, davvero?", "quanto tempo ci devo lasciare?", "e poi lo devo risciacquare?"):
        ok(quali(f) == (["Calcare sul rubinetto"], []) == quali(f, True), f"parla ancora di quella: «{f}» {quali(f)} {quali(f, True)}")
    for f in ("e per rinnovare la patente che devo fare?", "ma le vacanze me le possono negare?", "allora dimmi la capitale del Perù", "un'altra cosa: quanto costa una stufa?"):
        ok(quali(f) == ([], []) == quali(f, True), f"cambia discorso: «{f}» {quali(f)} {quali(f, True)}")
    ok(quali("ma chi ha vinto ieri il Lecce?") == ([], []), "e una parola nuova che li' non c'e' non la rende sicura")
    LUNGO = [*PRIMA, {"role": "user", "content": "e se è di marmo?"}, {"role": "assistant", "content": "Allora niente aceto."}, {"role": "user", "content": "davvero?"}, {"role": "assistant", "content": "Sì."}]
    ok([v["nome"] for v in m.scelte("e quanto lo lascio?", LUNGO)[0]] == ["Calcare sul rubinetto"], "anche tre messaggi dopo")
    ok(m.scelte("e quanto lo lascio?", [*PRIMA, {"role": "user", "content": "ho le zanzare in casa di notte"}, {"role": "assistant", "content": "Zanzariere."}])[0][0]["nome"] == "Zanzare in casa", "vale l'ultimo discorso aperto")
    ok(quali("e la bolletta che non è arrivata la pago?") == (["Bolletta mai arrivata"], []), "e se la cosa nuova e' nel manuale si trova quella")
    for f in ("grazie mille!", "perfetto, ho capito", "ok allora faccio così, ciao", "va bene"):
        ok(quali(f) == ([], []) == quali(f, True) and not m.scelte(f, PRIMA)[1], f"non e' una domanda: «{f}» {quali(f)}")
    # Una parola sola in comune su tante non basta a dire che si parla di quello.
    ok(m.scelte("le zanzare hanno il cuore?", None, True)[0] == [] and primo("in vacanza ho perso un cane di peluche") == "", "una parola sola in comune non basta")
    # Le parole di tutti i giorni e i numeri, da soli, non dicono di che si parla: «che ore sono» prendeva gli straordinari (24/12/2026).
    for f in ("che giorno è?", "3 + 4", "quanto fa 12 per 9", "chiama casa", "ho caldo", "apri la porta", "lascia stare", "vorrei uscire prima"):
        ok(primo(f) == "" and m.scelte(f, None, True)[0] == [], f"«{f}» non prende nessuna voce")
    ok(m.radice("testa") != m.radice("testamento") != m.radice("testo") and m.radice("ferie") != m.radice("ferita") and m.radice("salute") != m.radice("sale")
       and m.radice("letto") != m.radice("lettera") and m.radice("tre") == "3", "parole diverse restano diverse")
    ok(m.radice("macchie") == m.radice("macchiato") and m.radice("fogli") == m.radice("foglio"), "e quelle uguali restano uguali")
    n = m.nota("come tolgo le macchie bianche dal rubinetto?")
    ok("Aceto" in n and "Attenzione: Raschiare" in n and "Zanzariere" not in n and n.startswith("\n\n[") and n.endswith("]"), "la nota porta il fatto e l'errore comune, non le altre voci")
    ok(primo("che vuol dire avere le mani bucate") == primo("avere le mani bucate") == primo("perche' si dice mani bucate") == "Avere le mani bucate"
       and all("Avere le mani bucate" not in [v["nome"] for v in m.scelte(f, None, voce)[0]] and "Avere le mani bucate" not in [v["nome"] for _, v in m.scelte(f, None, voce)[1]]
               for f in ("mi sono bucato le mani col trapano", "ho le mani bucate come faccio a risparmiare", "ho le mani tutte bucate dalle spine") for voce in (True, False)),
       "un modo di dire esce solo a chi ne chiede il significato")
    ok(m.nota("quanto è alto il Monte Rosa?") == "" and m.nota(None) == "", "niente nota quando non c'entra")
    # Due voci vicine: le parole non dicono quale. Per iscritto sceglie l'AI svelta, a voce si danno tutte e due.
    ok(m.nota("come tolgo le macchie bianche dal rubinetto?", vocale=True).count("\n- ") == 1, "a voce una voce sola, se e' quella")
    due = "rubinetto incrostato che perde"
    ok({v["nome"] for v in m.scelte(due, None, True)[0]} == {"Calcare sul rubinetto", "Rubinetto che gocciola"}, f"«{due}»: a voce tutte e due")
    ok(m.scelte(due)[0] == [] and {v["nome"] for _, v in m.scelte(due)[1]} >= {"Calcare sul rubinetto", "Rubinetto che gocciola"}, "per iscritto si sceglie dopo")
    # Con le parole che un'AI manderebbe al web si ritrova la voce che lui racconta con altre parole.
    nomi = lambda cercate, forse=(): [v["nome"] for v in m.ritrovate(cercate, list(forse))]
    ok(nomi("rimuovere calcare rubinetto Italia 2026") == ["Calcare sul rubinetto"], f"dalle parole da cercare alla voce: {nomi('rimuovere calcare rubinetto Italia 2026')}")
    ok(nomi("orari treni Lodi Milano Italia 2026") == [] and nomi("") == [] and nomi("Italia 2026") == [], "se parlano d'altro niente")
    poco = "guarnizione della lavatrice"
    vicina = next(v for _, v in m._indice.voci if v["nome"] == "Rubinetto che gocciola")
    p = m._pesa(poco)[0][0]
    ok((nomi(poco) == []) == (p < m.RITROVATA) and (nomi(poco, [(0.6, vicina)]) == [vicina["nome"]]) == (p >= m.ABBASTANZA), f"a una che somigliava gia' alla domanda basta meno ({p:.2f})")
    lungo = "il rubinetto e la bolletta del cane " * 3000
    da = time.process_time()   # il tempo di lavoro, non l'orologio: su un computer pieno di altre prove l'orologio corre da solo
    m.nota(lungo)
    ok(time.process_time() - da < 0.25, "un testo lunghissimo non lo rallenta")
    # All'avvio il manuale si legge in un thread: chi scrive intanto non aspetta.
    m._indice, m._in_lettura = None, True
    ok(m.scelte("come tolgo le macchie bianche dal rubinetto?") == ([], []) and m._indice is None, "mentre si legge, la domanda va avanti senza")
    m._in_lettura = False
    m.prepara()
    ok(m._indice is not None and not m._in_lettura and m.nota("come tolgo il calcare dal rubinetto?") != "", "poi c'e'")
    m._indice = vero

# --- Le voci vere sono scritte bene, e si trovano in fretta.
giro = subprocess.run([sys.executable, str(RADICE / "scripts" / "manuale.py"), "controlla"], capture_output=True, text=True, encoding="utf-8")
ok(giro.returncode == 0, "le voci vere sono a posto" + ("" if giro.returncode == 0 else ": " + giro.stdout[-400:]))
# Fra tre anni quasi tutte le voci con una scadenza sono passate: Jack non le usa, e non e' un errore. Per chi ne sta scrivendo una si'.
import contextlib  # noqa: E402
import importlib.util  # noqa: E402
import io  # noqa: E402
_spec = importlib.util.spec_from_file_location("manuale_da_riga", RADICE / "scripts" / "manuale.py")
riga = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(riga)
riga.date = type("Fra3Anni", (riga.date,), {"today": classmethod(lambda c: c(2029, 12, 25))})
with contextlib.redirect_stdout(io.StringIO()) as detto:
    tutte, una = riga.controlla([]), riga.controlla(["uffici"])
ok(tutte == 0 and "voci scadute" in detto.getvalue() and una == 1 and "«fino» e' gia' passato" in detto.getvalue(), "una voce scaduta non fa cadere le prove di tutti, ma chi la scrive lo sa")
m._carica()
for f in ("che cos'è il TFR?",):
    ok(any("ISEE" in v["nome"] or "TFR" in v["nome"] for _, v in m.scelte(f)[1]), f"«{f}»: ne parlano in tante, sceglie l'AI svelta")
ok("ISEE: che cos'è e a cosa serve" in str(m.scelte("cos'è l'ISEE")[0][:1]), "«cos'è l'ISEE» trova la spiegazione, non gli errori dell'ISEE")
for f in ("quanto dura il periodo di prova", "ogni quanto si cambia il filtro della cappa", "come si toglie una macchia di vino rosso"):
    ok(m.scelte(f, None, True)[0] != [], f"«{f}» invece la trova, anche a voce")
# «Qual è» e «10» non sono parole da cercare: l'ortografia si dice in chiaro, un numero da solo non porta una scheda. E i nomi non dicono di che cosa parla (24/12/2026).
for f, nome in (("si scrive qual è o qual'è?? domani c'è il dettato", "Apostrofo"), ("è giusto scrivere un po' o un pò?", "Apostrofo"), ("si scrive sé stesso o se stesso?", "Accenti"), ("hanno o anno, quale è giusto?", "Ho o o")):
    ok([v["nome"][:len(nome)] for v in m.scelte(f)[0]] == [nome], f"«{f}»: la scheda di grammatica")
ok(m.scelte("domenica saremo in 12, quante uova compro?")[0] == [], "un numero e una parola non bastano: niente scheda dei vaccini")
ok(m._senza_nomi("il cliente Officina Bianchi non paga, io sono Aldo Verdi") == "il cliente non paga, io sono", "i nomi non si cercano: " + m._senza_nomi("il cliente Officina Bianchi non paga, io sono Aldo Verdi"))
ok(m._senza_nomi("sono Italiano e cerco casa") == "sono Italiano e cerco casa" and m._senza_nomi("il cliente non paga") == "il cliente non paga", "le altre parole restano")
for f in ("che ore sono", "quanto fa 2+2?", "che giorno è oggi", "non funziona", "ho sonno", "scegli tu", "quanti anni hai", "la seconda"):
    ok(m.scelte(f, None, True)[0] == [] and m.scelte(f)[0] == [], f"«{f}»: nessuna voce")
# --- Un ordine non e' una domanda, una parola sola non dice quale voce.
for f in ("apri whatsapp", "mi leggi le mail?", "puoi spegnere il pc?", "ok jack, blocca lo schermo", "ricordami di pagare il bollo domani", "svuota il cestino", "fai uno screenshot"):
    ok(m.e_un_comando(f) and m.scelte(f, None, True) == ([], []) and m.scelte(f) == ([], []), f"«{f}»: lo fa Jack, il manuale non c'entra")
for f in ("bloccare un numero su whatsapp", "mi chiama sempre un call center", "manda una mail al padrone di casa per disdire l'affitto", "apri whatsapp e dimmi come si blocca uno",
          "copia della cartella clinica", "avvisi di pagamento arrivati a casa", "la sveglia non suona", "mi manda messaggi di insulti", "chiama il 112?"):
    ok(not m.e_un_comando(f), f"«{f}»: invece e' una domanda")
for f in ("whatsapp", "affitto", "sono stanco"):
    ok(m.scelte(f, None, True)[0] == [] and m.scelte(f)[0] == [], f"«{f}» da sola non basta")
# --- Scritta parola per parola in una scheda sola: e' quella, anche se sono due parole di tutti i giorni (2/1/2027).
for f, nome in (("sento poco", "Udito che cala"), ("Mangio troppo.", "Mangiare troppo"), ("voglio separarmi", "Separarsi e divorziare"), ("mi sono scottato la lingua con il caffè", "Lingua o palato"), ("raffreddore", "Raffreddore")):
    ok([v["nome"][:len(nome)] for v in m.scelte(f)[0]] == [nome], f"«{f}»: {[v['nome'] for v in m.scelte(f)[0]]}")
ok("Udito che cala: cosa fare" not in [v["nome"] for v in m.scelte("sento poco", [{"role": "user", "content": "come alzo il volume di WhatsApp?"}, {"role": "assistant", "content": "Ecco come si fa."}])[0]], "«sento poco» a discorso iniziato parla di quello di prima")
_persa = [(q, v["nome"]) for _, v in m._carica().voci if not v.get("detto") and v.get("fino", "9999") >= "2027-01-02" for q in v["chiede"] if v["nome"] not in [x["nome"] for x in m.scelte(q)[0]]]
ok(len(_persa) <= 6, f"quasi ogni domanda scritta in una scheda porta a quella scheda: {_persa}")
# --- La guida di Jack su se' stesso solo quando si parla di Jack: «come disdico la palestra» se la portava dietro, con «usa SOLO questo» (24/12/2026).
from app import ai_router as _r, istruzioni as _i  # noqa: E402
for f in ("come disdico l'abbonamento?", "non mi arrivano i promemoria", "ho dimenticato la password", "voglio il rimborso", "ho pagato con la carta ma l'abbonamento non è attivo", "come disdico Jack?", "posso pagare l'abbonamento con postepay?"):
    ok(_i.guida_jack(f, None, bool(m.scelte(f)[0])) != "", f"«{f}»: qui la guida di Jack serve")
for f in ("come disdico la palestra?", "Jack, come disdico la palestra?", "come si disdice il canone rai", "il volo è stato cancellato, mi rimborsano?", "ho sbagliato tre volte il pin della carta", "ho dimenticato la password di accesso a Windows, come entro?",
          "la società telefonica vuole una penale per la disdetta"):
    ok(_i.guida_jack(f, None, bool(m.scelte(f)[0])) == "" and not _r._su_jack(f), f"«{f}»: non si parla di Jack")
_prima = lambda f: [{"role": "user", "content": f}, {"role": "assistant", "content": "Ecco come si fa."}]
ok(_i.guida_jack("e se cambio idea?", _prima("come disdico l'abbonamento?")) != "" and _i.guida_jack("e se cambio idea?", _prima("come disdico la palestra?")) == "", "anche quando si continua il discorso")

da = time.process_time()
for _ in range(50):
    m.nota("mi si è rotta la caldaia e il padrone di casa non vuole pagare, che faccio?")
ok((time.process_time() - da) / 50 < 0.02, f"trovare la voce prende {(time.process_time() - da) * 20:.1f} millesimi di secondo")

print("\ntutto ok" if not falliti else f"\n{falliti} da guardare")
sys.exit(1 if falliti else 0)
