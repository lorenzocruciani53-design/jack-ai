"""Lo schermo del PC dal vivo sulla PAGINA VERA (static/schermo.js), aperta come da un telefono in un browser senza finestra e con un finto
server: la scheda compare solo quando c'e' la prima immagine, i pezzi si rimettono insieme, una frase tra un gesto e l'altro non la fa andare
e venire, la risposta prende il suo posto; a tutto schermo si chiude con Indietro, con la croce, e quando Jack chiede qualcosa; se il
collegamento non va tornano i passaggi scritti. Senza Chrome o Edge la prova si salta e lo dice."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pagina_vera

COMUNE = r'''
const VISTE = []; // le richieste dello schermo dal vivo, una per collegamento
let esito = 200;
S.su["/api/chat/schermo"] = (init) => {
  const enc = new TextEncoder(), r = { corpo: JSON.parse(init.body), chiusa: false };
  let c;
  const flusso = new ReadableStream({ start(x) { c = x; }, cancel() { r.chiusa = true; } });
  init.signal.addEventListener("abort", () => { r.chiusa = true; try { c.error(new DOMException("via", "AbortError")); } catch { /* gia' chiuso */ } });
  r.manda = (t, d = "") => { if (!r.chiusa) c.enqueue(enc.encode("data:" + JSON.stringify({ t, d }) + "\n\n")); };
  r.finisci = (perche) => { r.manda("fine", { perche }); c.close(); };
  VISTE.push(r);
  return esito === 200 ? new Response(flusso, { status: 200, headers: { "Content-Type": "text/event-stream" } }) : new Response("{}", { status: esito });
};
// Aprire un'immagine e' l'unica cosa che qui va col tempo vero (la fa il browser per conto suo) mentre gli orologi corrono: su un PC lento la prova
// si stufava prima. Qui ogni immagine si riconosce dalla sua lunghezza e si apre subito.
const FIGURE = new Map();
const colora = (w, h, colore) => {
  const c = document.createElement("canvas"), x = c.getContext("2d"), lunga = 100 + FIGURE.size;
  c.width = w; c.height = h; x.fillStyle = colore; x.fillRect(0, 0, w, h);
  FIGURE.set(lunga, c);
  return btoa("RIFF".padEnd(lunga, "."));
};
window.createImageBitmap = async (file) => FIGURE.get(file.size);
const intero = (n, colore, altro = {}) => ({ n, w: 960, h: 540, ms: 40, strada: [[0, 0.5, 0.5]], pezzi: [[0, 0, 960, 540, colora(960, 540, colore)]], intero: true, ...altro });
const pezzo = (n, x, y, w, h, colore, altro = {}) => ({ n, w: 960, h: 540, ms: 40, strada: [], pezzi: [[x, y, w, h, colora(w, h, colore)]], ...altro });
const ora = () => VISTE.at(-1);
const scrivi = async (testo) => { S.manda = null; inputEl.value = testo; formEl.requestSubmit(); await finche(() => S.manda); };
// Qui il tempo corre piu' in fretta del disegno, e il vero IntersectionObserver aspetta un quadro che non arriva: questo dice quello che gli si fa dire.
const OCCHI = new Set();
window.IntersectionObserver = class {
  constructor(f) { this.f = f; }
  observe() { OCCHI.add(this); setTimeout(() => this.f([{ isIntersecting: true }]), 5); }
  disconnect() { OCCHI.delete(this); }
};
const siVede = (si) => { for (const o of OCCHI) o.f([{ isIntersecting: si }]); };
const usaIlPc = (altro = {}) => S.manda({ t: "schermo-pc", d: JSON.stringify({ pc: "p1", nome: "PC1", c: conversazioneAttivaId, vivo: true, ...altro }) });
await finche(() => conversazioneAttivaId && uno("#messaggi .riga.jack") && S.fonte);
S.arriva({ t: "pronto", in_corso: [], attese: [] });
const qui = conversazioneAttivaId;
'''

SCENARI = COMUNE + r'''
// (una copia che sfuma, .sfuma, non conta)
const scheda = () => uno("#messaggi .con-schermo:not(.sfuma) > .schermo-vivo");
const scena = () => uno(".con-schermo:not(.sfuma) .sv-scena, .schermo-grande .sv-scena");
const nome = () => scena()?.querySelector(".sv-nome").textContent;
const punto = (x, y) => { const [r, g, b] = scena().querySelector("canvas").getContext("2d").getImageData(x, y, 1, 1).data; return r > 150 && g < 90 && b < 90 ? "rosso" : g > 110 && r < 90 && b < 90 ? "verde" : b > 150 && r < 90 && g < 90 ? "blu" : `${r},${g},${b}`; };
ver(!!window.SchermoVivo && !JACK_COMPUTER, "da un telefono lo schermo dal vivo c'e'");

// 1. Jack comincia a usare il PC: si chiede lo schermo, e finche' non arriva restano i passaggi
await scrivi("scrivi a Verdolini che arrivo");
S.manda({ t: "stato", d: "Apro WhatsApp…" });
usaIlPc();
ver(await finche(() => VISTE.length === 1), "parte la richiesta dello schermo", VISTE.length);
const prima = ora();
ver(prima.corpo.c === qui && prima.corpo.n === 0 && prima.corpo.largo >= 480 && prima.corpo.largo <= 960 && prima.corpo.chi.length > 4, "per questa chat, da capo, della grandezza giusta", prima.corpo);
prima.manda("pc", { nome: "PC1" });
await pausa(300);
ver(!scheda() && uno(".ragiona.vivo .ragiona-frase").textContent === "Apro WhatsApp", "senza la prima immagine nessun riquadro vuoto: restano i passaggi");
prima.manda("vivo", intero(1, "#ff0000"));
ver(await finche(scheda), "arrivata l'immagine compare la scheda");
ver(nome() === "PC1, dal vivo" && punto(10, 10) === "rosso", "col nome del computer e lo schermo", [nome(), punto(10, 10)]);
ver(tutti(".con-schermo .atomo i").every((e) => getComputedStyle(e).display !== "none" || !e.getAnimations().length), "nessuna pallina gira nascosta: costerebbe a ogni fotogramma");
ver(getComputedStyle(uno(".con-schermo .ragiona-elenco")).display === "none" && uno(".con-schermo .ragiona-frase").textContent === "Apro WhatsApp", "sotto resta il passaggio in corso, senza l'elenco");
ver(scheda().getBoundingClientRect().width > 300 && Math.abs(scena().getBoundingClientRect().width / scena().getBoundingClientRect().height - 16 / 9) < 0.02, "lo schermo ha le sue proporzioni", scena().getBoundingClientRect().toJSON());

// 2. Solo i pezzi cambiati, e il puntatore
prima.manda("vivo", pezzo(2, 96, 96, 96, 48, "#00aa00", { strada: [[0, 0.5, 0.5], [120, 0.25, 0.75]], clic: 20 }));
ver(await finche(() => punto(120, 110) === "verde"), "un pezzo cambiato va al suo posto", punto(120, 110));
ver(punto(10, 10) === "rosso" && punto(300, 110) === "rosso", "e il resto non si tocca");
ver(uno(".sv-punta").classList.contains("c-e") && uno(".sv-punta").style.transform === "translate(25%, 75%)", "il puntatore arriva dov'e' sul PC", uno(".sv-punta").style.transform);
prima.manda("vivo", { n: 2, w: 960, h: 540, ms: 2500, strada: [], pezzi: [], fuori: true });
ver(await finche(() => !uno(".sv-punta").classList.contains("c-e")), "su un altro schermo il puntatore non si vede");

// 3. Una frase tra un gesto e l'altro: lo schermo resta dov'e'
S.manda({ t: "testo", d: "Adesso scrivo " });
S.manda({ t: "testo", d: "il messaggio." });
await pausa(500);
ver(scheda() && !uno(".in-streaming") && !prima.chiusa, "la frase aspetta: la scheda non se ne va");
S.manda({ t: "reset", d: "" });
S.manda({ t: "stato", d: "Scrivo il messaggio" });
await pausa(2500);
ver(scheda() && !tutti("#messaggi .testo-msg").some((x) => x.textContent.includes("Adesso scrivo")) && uno(".con-schermo .ragiona-frase").textContent === "Scrivo il messaggio", "ritirata, non compare piu' da nessuna parte",
  uno(".ragiona-frase")?.textContent);

// 4. In grande, e Indietro
uno(".sv-apri").click();
ver(!!uno(".schermo-grande .sv-scena canvas") && uno(".sv-alto .sg-cosa").textContent === "Scrivo il messaggio", "un tocco: lo schermo a tutto schermo, col passaggio in corso accanto al nome");
ver(await finche(() => VISTE.length === 2) && prima.chiusa && ora().corpo.largo > prima.corpo.largo && ora().corpo.n === 2, "si richiede con piu' punti", [VISTE.length, ora().corpo]);
S.manda({ t: "stato", d: "Mando il messaggio" });
ver(await finche(() => uno(".sg-cosa").textContent === "Mando il messaggio"), "il passaggio cambia anche li'");
ver(!uno(".schermo-grande.libero"), "e si legge");
ver(await finche(() => uno(".schermo-grande.libero"), 3500), "poi le scritte lasciano libero lo schermo");
uno(".schermo-grande canvas").click();
ver(uno(".schermo-grande") && !uno(".schermo-grande.libero"), "un tocco sullo schermo e tornano, senza chiudere niente");
ver(await finche(() => history.state?.jackRiquadro), "Indietro adesso chiude lei, non la pagina", history.state);
history.back();
ver(await finche(() => !uno(".schermo-grande")) && scena()?.parentNode === scheda() && !uno(".sg-cosa"), "Indietro: lo schermo torna nella chat");
ver(document.activeElement === uno(".sv-apri"), "e chi si muove coi tasti resta dov'era", document.activeElement?.className);
const contorno = () => getComputedStyle(document.activeElement).outlineStyle;
ver(contorno() === "none", "ma col dito niente contorno attorno allo schermo (Safari lo metteva)", contorno());
dispatchEvent(new KeyboardEvent("keydown", { key: "Tab" }));
uno(".sv-apri").blur(); uno(".sv-apri").focus();
ver(contorno() === "solid", "e coi tasti si vede, anche sullo stesso pulsante di prima", contorno());
dispatchEvent(new Event("pointerdown"));
ver(await finche(() => VISTE.length === 3) && VISTE[1].chiusa && ora().corpo.largo === prima.corpo.largo, "della misura di prima", ora().corpo);
ora().manda("vivo", intero(9, "#0000ff"));
ver(await finche(() => punto(10, 10) === "blu"), "e va avanti");

// 5. Si guarda solo quello che hai davanti
const davanti = ora();
siVede(false);
ver(davanti.chiusa && scheda(), "scorsa via: non si scarica piu' niente");
siVede(true);
ver(await finche(() => ora() !== davanti) && ora().corpo.n === 9, "torna davanti: si riprende da dov'era", ora().corpo);

// 6. In grande, e Jack chiede qualcosa: la domanda e' nella chat
uno(".sv-apri").click();
await pausa(100);
S.manda({ t: "scelta", d: JSON.stringify({ id: "q1", titolo: "Quale Verdolini?", opzioni: [{ v: "a", t: "Verdolini" }, { v: "b", t: "Verdolini lavoro" }] }) });
ver(await finche(() => !uno(".schermo-grande") && uno('[data-attesa="q1"]')), "Jack chiede qualcosa: la vista grande si chiude e si legge la domanda");
ver(uno('[data-attesa="q1"]').compareDocumentPosition(scheda()) & 4, "la domanda sta sopra lo schermo");

// 7. La risposta vera prende il posto della scheda
const aperta = ora();
S.manda({ t: "testo", d: "Ho scritto a Verdolini che arrivi tra dieci minuti. ".repeat(4) });
ver(await finche(() => uno(".in-streaming .testo-msg")) && !scheda(), "la risposta comincia e lo schermo le lascia il posto");
ver(aperta.chiusa, "e non si scarica piu' niente");
S.finisci("Ho scritto a Verdolini che arrivi tra dieci minuti. ".repeat(4).trim());
ver(await finche(() => !inviandoOra && uno(".azioni-risposta.appena-finita")), "la risposta e' finita");
await pausa(400);
ver(!uno(".schermo-vivo") && !uno("#messaggi .riga.jack:last-child .msg").style.minHeight && tutti("#messaggi .riga.jack:last-child .ragiona-elenco li").length === 3, "resta la riga coi passaggi, e nessun vuoto",
  uno("#messaggi .riga.jack:last-child")?.innerHTML.slice(0, 400));

// 8. Una frase lunga e poi un altro gesto: la scheda torna dov'era, con lo schermo che aveva
await scrivi("e adesso apri il preventivo");
usaIlPc();
await finche(() => ora() && !ora().chiusa);
ora().manda("vivo", intero(1, "#ff0000"));
await finche(scheda);
S.manda({ t: "testo", d: "Prima di aprirlo ti dico che cosa ho visto nella chat con Verdolini: il tavolo e' per otto persone, alle ventuno, e nessuno ha ancora risposto alla domanda sul parcheggio, quindi." });
ver(await finche(() => uno(".in-streaming")), "una frase lunga si legge subito");
S.manda({ t: "reset", d: "" });
ver(await finche(() => scheda() && !uno(".in-streaming")) && punto(10, 10) === "rosso", "Jack riprende col PC: lo schermo torna com'era");
ver(await finche(() => !ora().chiusa), "e si ricollega");

// 9. Lo schermo spento, e il collegamento che non va
ora().manda("vivo", intero(5, "#000000", { nero: true }));
ver(await finche(() => !scheda()) && uno(".ragiona.vivo"), "PC bloccato: niente riquadro nero, tornano i passaggi");
ora().manda("vivo", intero(6, "#00aa00"));
ver(await finche(scheda) && punto(10, 10) === "verde", "sbloccato: torna");
const quante = VISTE.length;
esito = 503;
ora().finisci("dopo");
ver(await finche(() => VISTE.length > quante, 4000) && scheda(), "il PC non risponde: si riprova, e intanto resta l'ultima cosa vista", VISTE.length - quante);
ver(await finche(() => !scheda(), 9000), "se non va, tornano i passaggi scritti");
esito = 200;
ver(await finche(() => VISTE.length === quante + 3, 9000) && ora().corpo.n === 0, "poi risponde di nuovo: si ricomincia dallo schermo intero", [VISTE.length - quante, ora().corpo]);
ora().manda("vivo", intero(1, "#0000ff"));
ver(await finche(scheda) && punto(10, 10) === "blu", "e la scheda torna");
await pausa(8000);
ver(nome() === "PC1", "senza notizie non si dice piu' «dal vivo»", nome());
const muta = VISTE.length;
ora().finisci("dopo");
ver(await finche(() => VISTE.length > muta && !ora().chiusa), "ci si ricollega al server");
ora().manda("pc", { nome: "PC1" });
await pausa(300);
ver(nome() === "PC1", "ma finche' il PC non risponde «dal vivo» non torna", nome());
ora().manda("ok");
ver(await finche(() => nome() === "PC1, dal vivo"), "appena si fa sentire, si'", nome());
const basta = VISTE.length;
ora().finisci("basta");
ver(await finche(() => !scheda()), "per oggi basta: tornano i passaggi");
await pausa(12000);
ver(VISTE.length === basta, "e non si chiede piu'", VISTE.length - basta);
S.finisci("Il preventivo è aperto.");
await finche(() => !inviandoOra);

// 10. Un programma vecchio sul PC: tutto come prima
const quanti = VISTE.length;
await scrivi("e chiudilo");
S.manda({ t: "stato", d: "Chiudo il preventivo" });
usaIlPc({ vivo: false });
await pausa(500);
ver(VISTE.length === quanti && !scheda() && uno(".ragiona.vivo"), "un PC che non lo sa fare: nessuna richiesta, restano i passaggi");
S.finisci("Chiuso.");
await finche(() => !inviandoOra);

// 11. Scritto dal computer, guardato dal telefono: chi apre la chat a meta' lo vede lo stesso
S.inCorso[qui] = { in_corso: true, testo: "manda la foto a Verdolini", parziale: "", g: 0, n: 0, passi: ["Apro WhatsApp"], schermo: JSON.stringify({ pc: "p1", nome: "PC1", c: qui, vivo: true }) };
S.arriva({ t: "inizio", c: qui, u: "manda la foto a Verdolini" });
S.arriva({ t: "schermo", c: qui, d: S.inCorso[qui].schermo });
ver(await finche(() => VISTE.length === quanti + 1), "da un altro dispositivo parte la stessa richiesta", VISTE.length - quanti);
ora().manda("vivo", intero(1, "#ff0000"));
ver(await finche(scheda), "e lo schermo si vede anche li'");
S.arriva({ t: "testo", c: qui, g: 0, n: 0, d: "Mando la foto." });
await pausa(300);
ver(scheda() && !uno(".in-streaming"), "anche li' una frase corta aspetta");
S.arriva({ t: "reset", c: qui, g: 1 });
S.arriva({ t: "testo", c: qui, g: 1, n: 0, d: "Fatto: la foto è arrivata a Verdolini." });
ver(await finche(() => uno(".in-streaming .testo-msg")?.textContent.includes("Fatto"), 6000) && !uno(".in-streaming .testo-msg").textContent.includes("Mando la foto"), "la risposta arriva, senza la frase ritirata", uno(".in-streaming .testo-msg")?.textContent);
'''

COMPUTER = COMUNE + r'''
ver(JACK_COMPUTER && !window.SchermoVivo, "da un computer no: lo schermo ce l'hai davanti");
await scrivi("scrivi a Verdolini che arrivo");
S.manda({ t: "stato", d: "Apro WhatsApp…" });
usaIlPc();
S.manda({ t: "testo", d: "Adesso scrivo." });
ver(await finche(() => uno(".in-streaming")), "il testo si vede subito, come sempre");
S.manda({ t: "reset", d: "" });
ver(await finche(() => uno(".ragiona.vivo:not(.sfuma)")) && !VISTE.length, "e nessuno chiede lo schermo", VISTE.length);
'''

tutto = []
for scenari, telefono in ((SCENARI, True), (COMPUTER, False)):
    esiti = pagina_vera.prova(scenari, telefono=telefono, miei=("schermo.js", "moto.js", "chat-invio.js", "diretta.js"))
    if esiti is None:
        print("SALTATA: qui un browser senza finestra non parte")
        sys.exit(0)
    print("\n".join(esiti))
    tutto += esiti
male = [r for r in tutto if r.startswith("FAIL")]
print("TUTTO OK" if not male else "CI SONO PROBLEMI")
sys.exit(1 if male else 0)
