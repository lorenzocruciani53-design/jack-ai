"""«Jack ha bisogno di te» sulla PAGINA VERA (static/attese.js), aperta in un browser senza finestra e con un finto server:
la domanda sulla qualita' compare nella chat mentre Jack lavora, una volta sola; toccata una risposta parte la scelta e resta
scritto cos'hai scelto; se rispondi da un altro dispositivo si chiude da sola; se sei in un'altra chat c'e' un avviso con «Apri»;
e la notifica parte solo se non hai Jack davanti. Senza Chrome o Edge la prova si salta e lo dice."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pagina_vera

SCENARI = r'''
const domanda = (id) => ({ id, argomento: "qualita", titolo: "Che qualità vuoi?", nota: "Ho già cominciato con quella identica alla foto.", consigliata: "alto",
  opzioni: [{ v: "alto", t: "Identica alla foto", n: "circa 10 minuti" }, { v: "medio", t: "Precisa", n: "circa 5 minuti" }, { v: "basso", t: "Veloce", n: "circa 3 minuti, meno sfumature" }] });
const permesso = (id) => ({ id, tipo: "comando", pc: "PC1", cartella: "", comando: "winget upgrade --id Mozilla.Firefox", modo: "chiedi", perche: "C'è una versione nuova",
  parole: { titolo: "Aggiorno Firefox su PC1?", si: "Aggiorna", testo: "winget upgrade --id Mozilla.Firefox", mono: true, luogo: "C:\\Lavoro", rischio: "", modello: ["Aggiorno {} su {}?", "Firefox", "PC1"] } });
const scheda = (id) => uno(`#messaggi [data-attesa="${id}"]`);
const visti = () => S.dette("/api/attesa/vista").map((x) => x.id);
const avvisata = () => uno(".avviso-attesa");
const scrivi = async (testo) => { inputEl.value = testo; formEl.requestSubmit(); await finche(() => S.manda); };
const chiedi = (id) => S.manda({ t: "scelta", d: JSON.stringify(domanda(id)) });

await finche(() => conversazioneAttivaId && uno("#messaggi .riga.jack") && S.fonte);
S.arriva({ t: "pronto", in_corso: [], attese: [] });
const qui = conversazioneAttivaId, altra = S.elenco.find((c) => c.id !== qui).id;
ver(!!qui, "la pagina si apre su una chat", qui);

// 1. Jack lavora e chiede: scheda nella chat, sopra «Sto pensando», una volta sola
await scrivi("copia questa foto in Paint");
S.manda({ t: "stato", d: "Ricopio in Paint…" });
chiedi("q1");
ver(await finche(() => scheda("q1")), "la domanda compare nella chat mentre Jack lavora");
const s1 = scheda("q1");
ver(s1.querySelector(".jk-scelta-domanda").textContent === "Che qualità vuoi?", "col titolo");
ver(s1.querySelectorAll(".jk-opzione").length === 3 && s1.textContent.includes("circa 10 minuti"), "tre risposte col tempo di ognuna", s1.textContent);
ver(s1.querySelectorAll(".jk-consigliata").length === 1 && s1.querySelector(".jk-opzione .jk-consigliata"), "una sola e' quella consigliata");
ver(!!uno("#messaggi .ragiona.vivo") && (s1.compareDocumentPosition(uno("#messaggi .ragiona.vivo")) & 4), "Jack sotto continua a lavorare");
ver(visti().join() === "q1", "la pagina dice che l'hai davanti: niente notifica", visti());
S.arriva({ t: "attesa", c: qui, k: "scelta", id: "q1", url: `/chat?c=${qui}`, d: domanda("q1") });
await pausa(100);
ver(tutti('[data-attesa="q1"]').length === 1, "arrivata anche dalla diretta: resta una sola");

// 2. Toccata: parte la scelta, e si legge cosa hai scelto
s1.querySelector('[data-valore="basso"]').click();
await pausa(100);
ver(JSON.stringify(S.dette("/api/attesa/scegli")) === '[{"id":"q1","valore":"basso"}]', "toccata «Veloce»: la scelta parte", S.dette("/api/attesa/scegli"));
ver(s1.querySelector(".jk-attesa").classList.contains("chiusa") && s1.querySelector(".scelto b").textContent === "Veloce"
  && s1.querySelector(".jk-attesa-nota").textContent.includes("cambio da qui in poi"), "e resta scritto cosa hai scelto", s1.textContent);
s1.querySelector('[data-valore="alto"]').click();
S.arriva({ t: "attesa-chiusa", c: qui, id: "q1", esito: "basso" });
await pausa(100);
ver(S.dette("/api/attesa/scegli").length === 1 && s1.querySelectorAll(".scelto").length === 1, "non si sceglie due volte");

// 3. La risposta finale, con la proposta e i suoi pulsanti
S.finisci("Ecco la Vespa.\n\n![media](/media/x.jpg)\n\nPosso salvartela.\n\n```scelta\nLa salvo sul PC?\n- Sì, salvala così\n- No, lasciala in Paint\n```");
ver(await finche(() => !inviandoOra && tutti("#messaggi .jk-scelta:not(.jk-attesa) .jk-opzione").length === 2), "a lavoro finito: la proposta coi pulsanti",
  uno("#messaggi")?.lastElementChild?.textContent);
S.manda = null;

// 4. Senza rete la scelta non si perde: si puo' ritoccare
await scrivi("un'altra foto");
chiedi("q2");
await finche(() => scheda("q2"));
S.online = false;
scheda("q2").querySelector('[data-valore="medio"]').click();
await finche(() => !scheda("q2").querySelector(".jk-attesa.chiusa"));
ver(!scheda("q2").querySelector(".jk-attesa").classList.contains("chiusa") && !scheda("q2").querySelector(".scelto"), "senza rete: torna da scegliere");
S.online = true;
// 5. Risposta da un altro dispositivo: si chiude da sola con quella scelta
S.arriva({ t: "attesa-chiusa", c: qui, id: "q2", esito: "medio" });
await pausa(100);
ver(scheda("q2").querySelector(".jk-attesa.chiusa .scelto b")?.textContent === "Precisa", "risposto dal telefono: anche qui si vede «Precisa»");
// 6. Finito senza risposta: la domanda sparisce
chiedi("q3");
await finche(() => scheda("q3"));
S.arriva({ t: "attesa-chiusa", c: qui, id: "q3", esito: "finita" });
await pausa(100);
ver(!scheda("q3"), "il lavoro e' finito senza risposta: la domanda se ne va");

// 7. Un permesso: la scheda che c'era gia', e se rispondi altrove lo dice
S.manda({ t: "consenso", d: JSON.stringify(permesso("p1")) });
ver(await finche(() => scheda("p1")), "il permesso compare");
ver(scheda("p1").querySelector(".cs-domanda").textContent === "Aggiorno Firefox su PC1?" && scheda("p1").querySelector(".cs-comando").textContent === "winget upgrade --id Mozilla.Firefox"
  && scheda("p1").textContent.includes("C:\\Lavoro"), "in parole semplici, col comando vero sotto e dove", scheda("p1").textContent);
ver([...scheda("p1").querySelectorAll(".cs-azioni button")].map((b) => b.textContent).join("|") === "No|Aggiorna|Sempre in questa chat", "coi pulsanti giusti", scheda("p1").querySelector(".cs-azioni").textContent);
ver(scheda("p1").querySelector(".cs-testa .sc").dataset.stato === "serve", "e il segno «tocca a te», lo stesso del menu");
S.arriva({ t: "attesa", c: qui, k: "consenso", id: "p1", url: "", d: permesso("p1") });
await pausa(50);
ver(tutti('[data-attesa="p1"]').length === 1, "una volta sola");
S.arriva({ t: "attesa-chiusa", c: qui, id: "p1", esito: "si" });
await pausa(600);
window.dispatchEvent(new CustomEvent("jack-consenso", { detail: JSON.stringify({ id: "p2", tipo: "novissimo", comando: "<b>cosa</b>", dove: "Drive" }) }));
ver(scheda("p2").querySelector(".cs-domanda").textContent === "Posso andare avanti?" && scheda("p2").textContent.includes("<b>cosa</b>") && scheda("p2").textContent.includes("Drive"),
  "un permesso che la pagina non conosce si legge lo stesso", scheda("p2").textContent);
scheda("p2").remove();
ver(scheda("p1").textContent.includes("da un altro dispositivo") && !scheda("p1").querySelector(".cs-azioni button"), "risposto altrove: lo dice, senza pulsanti",
  scheda("p1").querySelector(".cs-azioni")?.textContent);
S.finisci("Fatto.");
await finche(() => !inviandoOra);

// 8. Sei in un'altra chat: avviso in alto, con «Apri»
S.inCorso[altra] = { in_corso: true, testo: "disegnala", parziale: "", n: 0, g: 0, attese: [{ k: "scelta", d: domanda("q4") }] };
S.arriva({ t: "attesa", c: altra, k: "scelta", id: "q4", url: `/chat?c=${altra}`, d: domanda("q4") });
ver(await finche(avvisata, 2000), "in un'altra chat: avviso «Jack ha bisogno di te»");
ver(avvisata().textContent.includes("Jack ha bisogno di te") && avvisata().textContent.includes(`Chat ${altra}`), "dice in quale chat", avvisata().textContent);
ver(!scheda("q4"), "la scheda non finisce nella chat sbagliata");
ver(visti().includes("q4"), "avvisato qui: niente notifica");
S.arriva({ t: "attesa", c: altra, k: "scelta", id: "q4", url: `/chat?c=${altra}`, d: domanda("q4") });
ver(tutti(".avviso-attesa").length === 1, "un avviso solo");
avvisata().querySelector("button").click();
ver(await finche(() => conversazioneAttivaId === altra && scheda("q4")), "«Apri»: si apre quella chat, con la domanda", conversazioneAttivaId);
ver(!avvisata(), "e l'avviso se ne va");
delete S.inCorso[altra];
S.arriva({ t: "attesa-chiusa", c: altra, id: "q4", esito: "alto" });
S.arriva({ t: "attesa", c: qui, k: "scelta", id: "q5", url: `/chat?c=${qui}`, d: domanda("q5") });
await finche(avvisata, 2000);
S.arriva({ t: "attesa-chiusa", c: qui, id: "q5", esito: "basso" });
ver(!avvisata(), "risposto altrove: l'avviso sparisce");

// 9. Chat col PIN: in diretta arriva solo «c'e' qualcosa»; la scheda la chiede la pagina
S.inCorso[altra] = { in_corso: true, testo: "", attese: [{ k: "scelta", d: domanda("q6") }] };
S.arriva({ t: "attesa", c: altra, k: "scelta", id: "q6", url: `/chat?c=${altra}` });
ver(await finche(() => scheda("q6")), "chat col PIN aperta qui: la scheda arriva lo stesso");
delete S.inCorso[altra];

// 10. Ricollegati: quelle finite nel frattempo si chiudono, quelle nuove compaiono
S.arriva({ t: "pronto", in_corso: [altra], attese: [] });
await pausa(50);
ver(!!scheda("q6"), "una scheda appena arrivata non si chiude per un elenco partito prima di lei");
await pausa(9000);
S.inCorso[altra] = { in_corso: true, testo: "", attese: [{ k: "scelta", d: domanda("q7") }] };
S.arriva({ t: "pronto", in_corso: [altra], attese: [{ c: altra, id: "q7", k: "scelta", url: "" }] });
ver(await finche(() => scheda("q7") && !scheda("q6")), "tornata la rete: via la vecchia, ecco la nuova", tutti("[data-attesa]").map((r) => r.dataset.attesa));

// 11. La notifica parte se al computer non c'e' nessuno: la pagina non dice «l'ho vista» finche' non torni
const vero = Date.now;
Date.now = () => vero() + 10 * 60000;
S.arriva({ t: "attesa", c: altra, k: "scelta", id: "q8", url: "", d: domanda("q8") });
await pausa(100);
ver(!!scheda("q8") && !visti().includes("q8"), "nessuno al computer da dieci minuti: non dice che l'hai vista");
window.dispatchEvent(new PointerEvent("pointermove"));
await pausa(50);
ver(visti().includes("q8"), "muovi il mouse: adesso si'");
Date.now = () => vero() + 20 * 60000;
S.arriva({ t: "attesa", c: altra, k: "scelta", id: "q9", url: "", d: domanda("q9") });
await pausa(100);
const nonAncora = !visti().includes("q9");
window.jackMosso = Date.now(); // lo scrive un riquadro affiancato quando ci muovi il mouse sopra
await pausa(2300);
ver(nonAncora && visti().includes("q9"), "mosso il mouse in un riquadro accanto: vale anche qui");
Date.now = vero;

// 12. Toccata la notifica con Jack gia' aperto: si apre la chat, senza ricaricare la pagina
if (navigator.serviceWorker) {
  const c = new MessageChannel();
  let detto = null;
  c.port1.onmessage = (e) => { detto = e.data; };
  const m = new Event("message");
  Object.assign(m, { data: { tipo: "apri-chat", url: `/chat?c=${qui}` }, ports: [c.port2] });
  navigator.serviceWorker.dispatchEvent(m);
  ver(await finche(() => detto === true && conversazioneAttivaId === qui, 3000), "notifica toccata: si apre quella chat", [detto, conversazioneAttivaId]);
}

// 13. «Tocca a te»: una pagina del browser di Jack aspetta una cosa che puoi fare solo tu (app/tocca_a_te.py, 31/12/2026)
const cosa = (id, x = {}) => ({ id, titolo: "Tocca a te · Entra col tuo account", nota: "Email e password le scrivi tu, nella pagina.", sito: "verdolini.example", pc: "p1", pc_nome: "PC di Ines", ...x });
const tasto = (id, parola) => scheda(id).querySelector(`[data-parola="${parola}"]`);
let presa = true;
S.su["/api/chat/guida"] = () => new Response(JSON.stringify({ ok: true, preso: presa }), { headers: { "Content-Type": "application/json" } });
await scrivi("apri il gestionale e dimmi le fatture aperte");
const tocca = (id, x) => S.manda({ t: "tocca", d: JSON.stringify(cosa(id, x)) });
tocca("t1");
ver(await finche(() => scheda("t1")), "un accesso da fare: la scheda compare nella chat mentre Jack lavora");
const t1 = scheda("t1");
ver(t1.querySelector(".cs-domanda").textContent === "Tocca a te · Entra col tuo account" && t1.querySelector(".cs-perche").textContent === "Email e password le scrivi tu, nella pagina.", "dice cosa fare", t1.textContent);
ver(t1.querySelector(".cs-dove").textContent.trim() === "verdolini.example · PC di Ines" && t1.querySelector(".cs-dove").disabled, "e in che sito: da un altro dispositivo anche su che computer", t1.querySelector(".cs-dove").textContent);
ver(t1.querySelector(".cs-poi").textContent.includes("scrivimi «fatto»") && [...t1.querySelectorAll(".cs-azioni button")].map((b) => b.textContent).join("|") === "Non adesso|Fatto", "«quando hai fatto scrivimi fatto», coi due pulsanti", t1.textContent);
ver(t1.querySelector(".cs-testa .sc").dataset.stato === "serve", "col segno «tocca a te», lo stesso del menu");
tocca("t1", { titolo: "Tocca a te · Scrivi la password" });
await pausa(100);
ver(tutti('[data-attesa="t1"]').length === 1 && scheda("t1").querySelector(".cs-domanda").textContent === "Tocca a te · Scrivi la password", "dall'email alla password cambia scritta, e resta una sola", tutti('[data-attesa="t1"]').length);
S.arriva({ t: "attesa", c: qui, k: "tocca", id: "t1", url: "", d: cosa("t1", { titolo: "Tocca a te · Scrivi la password" }) });
await pausa(50);
ver(tutti('[data-attesa="t1"]').length === 1, "arrivata anche dalla diretta: sempre una");
tasto("t1", "fatto").click();
tasto("t1", "fatto").click();
await pausa(150);
ver(JSON.stringify(S.dette("/api/chat/guida")) === JSON.stringify([{ conv_id: qui, testo: "fatto" }]), "toccato «Fatto» arriva una volta sola", S.dette("/api/chat/guida"));
ver(tasto("t1", "fatto").disabled && tasto("t1", "fatto").classList.contains("premuto") && !!scheda("t1"), "e finche' Jack guarda la scheda resta li', col pulsante premuto");
S.arriva({ t: "attesa-chiusa", c: qui, id: "t1", esito: "fatto" });
await pausa(100);
ver(scheda("t1").querySelector(".cs-esito")?.textContent === "Fatto, vado avanti" && !scheda("t1").querySelector(".cs-azioni button"), "visto che ci sei riuscito: «Fatto, vado avanti»", scheda("t1").textContent);
tocca("t2", { titolo: "Tocca a te · Conferma che non sei un robot" });
await finche(() => scheda("t2"));
S.online = false;
tasto("t2", "non adesso").click();
await finche(() => !tasto("t2", "non adesso").disabled);
ver(!tasto("t2", "fatto").disabled && !tasto("t2", "non adesso").classList.contains("premuto"), "senza rete: si puo' ritoccare");
S.online = true;
presa = false;
tasto("t2", "non adesso").click();
ver(await finche(() => !scheda("t2")), "la pagina non aspettava piu': la scheda se ne va");
tocca("t3");
await finche(() => scheda("t3"));
S.arriva({ t: "attesa-chiusa", c: qui, id: "t3", esito: "basta" });
await pausa(100);
ver(!scheda("t3"), "«non adesso»: via anche la scheda, lo dice la risposta");
// la password scritta in chat invece che nella pagina
const mie = () => tutti("#messaggi .riga.utente, #messaggi .riga.user").map((r) => r.textContent.trim());
S.finisci("Prendo le fatture.");
await finche(() => !inviandoOra);
S.manda = null;
await scrivi("Pippo1234!");
S.manda({ t: "coperto", d: "" });
await pausa(100);
ver(!uno("#messaggi").textContent.includes("Pippo1234!") && uno("#messaggi").textContent.includes("••••••••"), "una password scritta in chat si copre", mie());
S.finisci("Quella scrivila nella pagina, non in chat.");
await finche(() => !inviandoOra);
ver(!uno("#messaggi").textContent.includes("Pippo1234!"), "e resta coperta");
'''

righe = pagina_vera.prova(SCENARI, miei=("attese.js", "diretta.js", "chat-invio.js", "chat-messaggi.js", "jackcode.js"))
if righe is None:
    print("SALTATA  nessun browser (Chrome o Edge) utilizzabile: la prova sulla pagina vera non e' stata fatta")
    sys.exit(0)
print("\n".join(righe))
ok = not any(r.startswith("FAIL") for r in righe) and any(r.endswith("arrivato in fondo") for r in righe)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
