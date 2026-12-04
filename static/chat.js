const messaggiEl = document.getElementById("messaggi");
const formEl = document.getElementById("form-invio");
const inputEl = document.getElementById("input-messaggio");
const leggiVoceEl = document.getElementById("leggi-voce");
const btnMic = document.getElementById("btn-mic");
const btnAllega = document.getElementById("btn-allega");
const inputFile = document.getElementById("input-file");
const allegatoAnteprima = document.getElementById("allegato-anteprima");
const allegatoNome = document.getElementById("allegato-nome");
const btnRimuoviAllegato = document.getElementById("btn-rimuovi-allegato");

function aggiungiMessaggio(ruolo, testo) {
  const div = document.createElement("div");
  div.className = "msg " + (ruolo === "user" ? "utente" : ruolo === "assistant" ? "jack" : "errore");
  div.textContent = testo;
  messaggiEl.appendChild(div);
  messaggiEl.scrollTop = messaggiEl.scrollHeight;
  return div;
}

async function caricaStoria() {
  const r = await fetch("/api/history");
  if (!r.ok) return;
  const dati = await r.json();
  for (const m of dati.messages) {
    if (m.role === "user" || m.role === "assistant") {
      aggiungiMessaggio(m.role, m.content);
    }
  }
}

function leggiAVoce(testo) {
  if (!leggiVoceEl.checked || !("speechSynthesis" in window)) return;
  const u = new SpeechSynthesisUtterance(testo);
  u.lang = "it-IT";
  window.speechSynthesis.speak(u);
}

function rimuoviAllegato() {
  inputFile.value = "";
  allegatoAnteprima.hidden = true;
}

async function inviaMessaggio(testo, file) {
  aggiungiMessaggio("user", file ? `📎 ${file.name}${testo ? " — " + testo : ""}` : testo);
  const corpo = new FormData();
  corpo.append("message", testo);
  if (file) corpo.append("file", file);
  try {
    const r = await fetch("/api/chat", { method: "POST", body: corpo });
    const dati = await r.json();
    if (!r.ok) {
      aggiungiMessaggio("errore", dati.error || "Errore sconosciuto");
      return;
    }
    aggiungiMessaggio("assistant", dati.reply);
    leggiAVoce(dati.reply);
  } catch (e) {
    aggiungiMessaggio("errore", "Errore di rete: " + e.message);
  }
}

btnAllega.addEventListener("click", () => inputFile.click());

inputFile.addEventListener("change", () => {
  const file = inputFile.files[0];
  if (!file) return;
  allegatoNome.textContent = file.name;
  allegatoAnteprima.hidden = false;
});

btnRimuoviAllegato.addEventListener("click", rimuoviAllegato);

formEl.addEventListener("submit", (e) => {
  e.preventDefault();
  const testo = inputEl.value.trim();
  const file = inputFile.files[0] || null;
  if (!testo && !file) return;
  inputEl.value = "";
  inviaMessaggio(testo, file);
  rimuoviAllegato();
});

inputEl.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    formEl.requestSubmit();
  }
});

// Riconoscimento vocale (microfono) - Web Speech API, gratis, lato browser.
const SpeechRecognitionImpl = window.SpeechRecognition || window.webkitSpeechRecognition;
let riconoscimento = null;
let ascoltoAttivo = false;

if (SpeechRecognitionImpl) {
  riconoscimento = new SpeechRecognitionImpl();
  riconoscimento.lang = "it-IT";
  riconoscimento.interimResults = false;

  riconoscimento.onresult = (event) => {
    const testo = event.results[0][0].transcript;
    inputEl.value = testo;
  };
  riconoscimento.onend = () => {
    ascoltoAttivo = false;
    btnMic.classList.remove("attivo");
  };
  riconoscimento.onerror = () => {
    ascoltoAttivo = false;
    btnMic.classList.remove("attivo");
  };

  btnMic.addEventListener("click", () => {
    if (ascoltoAttivo) {
      riconoscimento.stop();
      return;
    }
    ascoltoAttivo = true;
    btnMic.classList.add("attivo");
    riconoscimento.start();
  });
} else {
  btnMic.disabled = true;
  btnMic.title = "Riconoscimento vocale non supportato da questo browser (prova Chrome/Edge)";
}

caricaStoria();

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/static/sw.js").catch(() => {});
}
