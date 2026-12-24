"""Una risposta riletta e corretta da Jack (app/rilettura.py) sulla PAGINA VERA, aperta in un browser senza finestra e con un finto server: cambia solo quel
messaggio, in cima c'e' scritto che cosa e' cambiato, quello che stai leggendo non si sposta, e una chat che non hai davanti non si tocca. Senza Chrome o Edge
la prova si salta e lo dice."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pagina_vera

SCENARI = r'''
const nota = "> **Ho ricontrollato e mi correggo:** il riso cotto dura due giorni, non una settimana.\n\n";
const lungo = (n) => Array.from({ length: n }, (_, i) => `Consiglio numero ${i + 1}: metti gli avanzi in un contenitore chiuso, scrivi la data sopra e tienili nel ripiano più freddo del frigorifero.`).join("\n\n");
const righe = () => tutti("#messaggi .riga.jack");
const avvisoVisibile = () => !uno("#avviso").hidden && uno("#avviso").textContent.includes("ricontrollato");
const chat = async (id, msgs) => { S.chat[id] = msgs; await apriConversazione(id); await finche(() => conversazioneAttivaId === id && righe().length === msgs.filter((m) => m.role === "assistant").length); await pausa(500); };
const m = (role, content) => ({ role, content, created_at: new Date().toISOString() });
await finche(() => conversazioneAttivaId && righe().length && S.fonte);
S.arriva({ t: "pronto", in_corso: [], attese: [] });

// 1. La risposta che hai davanti: cambia lei, e in cima c'e' scritto che cosa
const qui = conversazioneAttivaId, altra = S.elenco.find((c) => c.id !== qui).id;
await chat(qui, [m("user", "quanto dura il risotto?"), m("assistant", "In frigo dura **una settimana**."), m("user", "e il ragù?"), m("assistant", "Tre giorni.")]);
const ultima = righe()[1];
S.chat[qui][1].content = nota + "In frigo dura **due giorni**.";
S.arriva({ t: "corretta", c: qui, i: 1 });
ver(await finche(() => righe()[0].textContent.includes("mi correggo")), "la risposta cambia da sola", righe()[0].textContent);
ver(righe().length === 2 && !uno("#messaggi").textContent.includes("dura una settimana") && righe()[0].textContent.includes("dura due giorni"), "quella sbagliata non c'e' piu'", uno("#messaggi").textContent);
ver(righe()[0].querySelector(".markdown > blockquote:first-child, .msg blockquote")?.textContent.includes("il riso cotto dura due giorni"), "che cosa e' cambiato sta in cima, staccato dal resto", righe()[0].innerHTML.slice(0, 300));
ver(righe()[1] === ultima && ultima.isConnected, "le altre non si toccano");
ver(righe()[0].dataset.indice === "1" && righe()[0].querySelector(".btn-copia-risposta"), "coi suoi pulsanti");
ver(tutti("#messaggi .btn-rigenera").length === 1 && ultima.querySelector(".btn-rigenera"), "«Rigenera» resta solo sull'ultima");
ver(!avvisoVisibile(), "si vede: niente avviso in piu'");
ver(messaggiDallaCache(qui).messaggi[1].content.includes("mi correggo"), "anche la copia salvata sul dispositivo e' quella giusta");

// 2. Una chat che non hai davanti
const chieste = S.mandate.length;
S.arriva({ t: "corretta", c: altra, i: 1 });
await pausa(200);
ver(conversazioneAttivaId === qui && righe().length === 2, "un'altra chat: qui non succede niente");

// 3. Stai leggendo in mezzo a una risposta lunga: il testo resta fermo, e una riga dice dove guardare
await chat(qui, [m("user", "consigli per gli avanzi"), m("assistant", "In frigo durano una settimana.\n\n" + lungo(40))]);
const zona = uno("#messaggi");
zona.dispatchEvent(new WheelEvent("wheel", { deltaY: -400 }));
zona.scrollTop = Math.round(zona.scrollHeight * 0.55);
await pausa(250);
const cima = zona.getBoundingClientRect().top;
const paragrafo = (n) => [...righe()[0].querySelectorAll("p")].find((p) => p.textContent.startsWith(`Consiglio numero ${n}:`));
const letto = Array.from({ length: 40 }, (_, i) => i + 1).find((n) => paragrafo(n).getBoundingClientRect().top >= cima + 20);
const dove = paragrafo(letto).getBoundingClientRect().top;
S.chat[qui][1].content = nota + "In frigo durano due giorni.\n\n" + lungo(40);
S.arriva({ t: "corretta", c: qui, i: 1 });
ver(await finche(() => righe()[0].textContent.includes("mi correggo")), "la risposta lunga cambia");
ver(Math.abs(paragrafo(letto).getBoundingClientRect().top - dove) <= 1.5, "quello che leggevi non si sposta", [letto, dove, paragrafo(letto).getBoundingClientRect().top]);
ver(await finche(avvisoVisibile, 1000), "un avviso dice che c'e' scritto in cima", uno("#avviso").textContent);
uno("#avviso").hidden = true;

// 4. La stai copiando: aspetta che tu abbia finito
await chat(qui, [m("user", "quanto dura il risotto?"), m("assistant", "In frigo dura una settimana.")]);
const testo = righe()[0].querySelector("p").firstChild;
getSelection().setBaseAndExtent(testo, 0, testo, 8);
S.chat[qui][1].content = nota + "In frigo dura due giorni.";
S.arriva({ t: "corretta", c: qui, i: 1 });
await pausa(1500);
ver(!righe()[0].textContent.includes("mi correggo") && String(getSelection()) === "In frigo", "col testo selezionato non cambia sotto le dita", String(getSelection()));
getSelection().removeAllRanges();
ver(await finche(() => righe()[0].textContent.includes("mi correggo"), 9000), "poi cambia");

// 5. Mentre Jack risponde alla domanda dopo: cambia quella prima, e la nuova arriva in fondo come sempre
S.chat[qui][1].content = "In frigo dura una settimana.";
await chat(altra, [m("user", "x"), m("assistant", "y")]);
await chat(qui, S.chat[qui]);
inputEl.value = "e in freezer?"; formEl.requestSubmit();
await finche(() => S.manda && inviandoOra);
S.manda({ t: "testo", d: "In freezer " });
await pausa(300);
S.chat[qui][1].content = nota + "In frigo dura due giorni.";
S.arriva({ t: "corretta", c: qui, i: 1 });
ver(await finche(() => righe()[0].textContent.includes("mi correggo")) && inviandoOra, "cambia anche mentre Jack scrive la risposta dopo");
S.manda({ t: "testo", d: "tre mesi." });
S.finisci("In freezer tre mesi.");
ver(await finche(() => !inviandoOra && righe().length === 2 && righe()[1].textContent.includes("In freezer tre mesi.")), "e quella arriva intera", uno("#messaggi").textContent);
ver(righe()[0].textContent.includes("mi correggo") && tutti("#messaggi .riga.utente").length === 2, "senza rovinare niente", uno("#messaggi").textContent);

// 5b. Solo una parola scritta meglio (app/bozze.py), subito dopo la fine: aspetta che la pagina abbia finito, e non dice niente
uno("#avviso").hidden = true;
inputEl.value = "e fuori dal frigo?"; formEl.requestSubmit();
await finche(() => S.manda && inviandoOra);
S.manda({ t: "testo", d: "Fuori dal frigo durano due ore, se i avanzi sono caldi." });
await pausa(300);
S.chat[qui].push(m("user", "e fuori dal frigo?"), m("assistant", "Fuori dal frigo durano due ore, se gli avanzi sono caldi."));
S.arriva({ t: "corretta", c: qui, i: S.chat[qui].length - 1, zitta: true });
await pausa(300);
S.finisci("Fuori dal frigo durano due ore, se i avanzi sono caldi.");
await finche(() => !inviandoOra);
ver(await finche(() => righe().at(-1).textContent.includes("gli avanzi sono caldi"), 5000), "la parola giusta arriva dopo la fine, e resta", righe().at(-1).textContent);
ver(!uno("#messaggi").textContent.includes("se i avanzi") && !avvisoVisibile(), "senza avvisi", uno("#avviso").textContent);

// 6. Messaggi che non ci sono piu', o che sono tuoi
S.arriva({ t: "corretta", c: qui, i: 0 });
S.arriva({ t: "corretta", c: qui, i: 77 });
await pausa(200);
ver(righe().length === 3 && tutti("#messaggi .riga.utente").length === 3, "se quel messaggio non c'e' piu' non succede niente");
'''

righe = pagina_vera.prova(SCENARI, miei=("diretta.js", "chat-invio.js", "chat-messaggi.js", "moto.js"))
if righe is None:
    print("SALTATA  nessun browser (Chrome o Edge) utilizzabile: la prova sulla pagina vera non e' stata fatta")
    sys.exit(0)
print("\n".join(righe))
ok = not any(r.startswith("FAIL") for r in righe) and any(r.endswith("arrivato in fondo") for r in righe)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
