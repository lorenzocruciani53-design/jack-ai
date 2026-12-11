const elencoEl = document.getElementById("admin-elenco");

const ICONA_BLOCCA =
  '<svg viewBox="0 0 24 24" class="icona"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>';
const ICONA_SBLOCCA =
  '<svg viewBox="0 0 24 24" class="icona"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 9.9-1"/></svg>';
const ICONA_LINK =
  '<svg viewBox="0 0 24 24" class="icona"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>';
const ICONA_ELIMINA =
  '<svg viewBox="0 0 24 24" class="icona"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg>';

function formattaData(iso) {
  if (!iso) return "";
  return iso.replace("T", " ").slice(0, 16);
}

function badgeStato(u) {
  if (u.stato === "bloccato") {
    const fino = u.bloccato_fino ? ` fino al ${formattaData(u.bloccato_fino)}` : " (permanente)";
    return `<span class="badge badge-bloccato">bloccato${fino}</span>`;
  }
  return '<span class="badge badge-attivo">attivo</span>';
}

async function caricaUtenti() {
  const r = await fetch("/api/admin/utenti");
  if (!r.ok) {
    elencoEl.innerHTML = '<p class="admin-vuoto">Non riesco a caricare gli account.</p>';
    return;
  }
  const dati = await r.json();
  renderizza(dati.utenti || []);
}

function renderizza(utenti) {
  if (utenti.length === 0) {
    elencoEl.innerHTML = '<p class="admin-vuoto">Nessun account creato finora: creane uno qui sopra.</p>';
    return;
  }
  elencoEl.innerHTML = "";
  for (const u of utenti) {
    const riga = document.createElement("div");
    riga.className = "admin-riga";
    const limiteTesto = u.limite_messaggi_giorno ? `${u.limite_messaggi_giorno} messaggi/giorno` : "nessun limite";
    riga.innerHTML = `
      <div class="admin-riga-info">
        <strong class="admin-nome"></strong>
        ${badgeStato(u)}
        <span class="admin-dettaglio"></span>
      </div>
      <div class="admin-riga-azioni">
        ${
          u.stato === "bloccato"
            ? `<button type="button" data-azione="sblocca" title="Sblocca">${ICONA_SBLOCCA}</button>`
            : `<select class="admin-durata">
                 <option value="1">1 ora</option>
                 <option value="24">24 ore</option>
                 <option value="168">7 giorni</option>
                 <option value="0">per sempre</option>
               </select>
               <button type="button" data-azione="blocca" title="Blocca">${ICONA_BLOCCA}</button>`
        }
        <input type="number" class="admin-limite" min="0" placeholder="limite" value="${u.limite_messaggi_giorno || ""}" />
        <button type="button" data-azione="limite" title="Salva limite">OK</button>
        <button type="button" data-azione="invito" title="Nuovo link di invito">${ICONA_LINK}</button>
        <button type="button" data-azione="elimina" title="Elimina account">${ICONA_ELIMINA}</button>
      </div>
    `;
    // Testi messi come testo, mai come HTML: un nome strano non puo' rompere la pagina.
    riga.querySelector(".admin-nome").textContent = u.username;
    riga.querySelector(".admin-dettaglio").textContent = `${limiteTesto} · creato da ${u.creato_da || "?"} il ${formattaData(u.created_at)}`;
    riga.querySelector('[data-azione="blocca"]')?.addEventListener("click", () => blocca(u.username, riga));
    riga.querySelector('[data-azione="sblocca"]')?.addEventListener("click", () => sblocca(u.username));
    riga.querySelector('[data-azione="limite"]').addEventListener("click", () => salvaLimite(u.username, riga));
    riga.querySelector('[data-azione="invito"]').addEventListener("click", () => nuovoInvito(u.username));
    riga.querySelector('[data-azione="elimina"]').addEventListener("click", () => elimina(u.username));
    elencoEl.appendChild(riga);
  }
}

async function blocca(username, riga) {
  const ore = parseInt(riga.querySelector(".admin-durata").value, 10);
  await fetch(`/api/admin/utenti/${encodeURIComponent(username)}/blocca`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ durata_ore: ore }),
  });
  // --- Crea account ---
const formCrea = document.getElementById("admin-crea");
const erroreCrea = document.getElementById("crea-errore");
const esito = document.getElementById("crea-esito");
const campoLink = document.getElementById("esito-link");
const btnCondividi = document.getElementById("esito-condividi");
btnCondividi.hidden = !navigator.share;

formCrea.addEventListener("submit", async (e) => {
  e.preventDefault();
  erroreCrea.hidden = true;
  const btn = formCrea.querySelector(".admin-crea-btn");
  btn.disabled = true;
  btn.textContent = "Creo…";
  try {
    const r = await fetch("/api/admin/utenti", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: document.getElementById("crea-nome").value.trim(),
        limite_messaggi_giorno: document.getElementById("crea-limite").value,
      }),
    });
    const dati = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(dati.error || "Non sono riuscito a creare l'account.");
    document.getElementById("esito-nome").textContent = dati.username;
    document.getElementById("esito-giorni").textContent = dati.giorni;
    campoLink.value = dati.link;
    esito.hidden = false;
    document.getElementById("crea-nome").value = "";
    caricaUtenti();
  } catch (err) {
    erroreCrea.textContent = err.message;
    erroreCrea.hidden = false;
  } finally {
    btn.disabled = false;
    btn.textContent = "Crea account";
  }
});

document.getElementById("esito-copia").addEventListener("click", async (e) => {
  campoLink.select();
  try { await navigator.clipboard.writeText(campoLink.value); } catch { document.execCommand?.("copy"); }
  e.target.textContent = "Copiato!";
  setTimeout(() => (e.target.textContent = "Copia"), 1500);
});
btnCondividi.addEventListener("click", () => {
  navigator.share({ title: "Invito a Jack", text: "Ecco il tuo accesso a Jack:", url: campoLink.value }).catch(() => {});
});

caricaUtenti();
}

async function sblocca(username) {
  await fetch(`/api/admin/utenti/${encodeURIComponent(username)}/sblocca`, { method: "POST" });
  // --- Crea account ---
const formCrea = document.getElementById("admin-crea");
const erroreCrea = document.getElementById("crea-errore");
const esito = document.getElementById("crea-esito");
const campoLink = document.getElementById("esito-link");
const btnCondividi = document.getElementById("esito-condividi");
btnCondividi.hidden = !navigator.share;

formCrea.addEventListener("submit", async (e) => {
  e.preventDefault();
  erroreCrea.hidden = true;
  const btn = formCrea.querySelector(".admin-crea-btn");
  btn.disabled = true;
  btn.textContent = "Creo…";
  try {
    const r = await fetch("/api/admin/utenti", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: document.getElementById("crea-nome").value.trim(),
        limite_messaggi_giorno: document.getElementById("crea-limite").value,
      }),
    });
    const dati = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(dati.error || "Non sono riuscito a creare l'account.");
    document.getElementById("esito-nome").textContent = dati.username;
    document.getElementById("esito-giorni").textContent = dati.giorni;
    campoLink.value = dati.link;
    esito.hidden = false;
    document.getElementById("crea-nome").value = "";
    caricaUtenti();
  } catch (err) {
    erroreCrea.textContent = err.message;
    erroreCrea.hidden = false;
  } finally {
    btn.disabled = false;
    btn.textContent = "Crea account";
  }
});

document.getElementById("esito-copia").addEventListener("click", async (e) => {
  campoLink.select();
  try { await navigator.clipboard.writeText(campoLink.value); } catch { document.execCommand?.("copy"); }
  e.target.textContent = "Copiato!";
  setTimeout(() => (e.target.textContent = "Copia"), 1500);
});
btnCondividi.addEventListener("click", () => {
  navigator.share({ title: "Invito a Jack", text: "Ecco il tuo accesso a Jack:", url: campoLink.value }).catch(() => {});
});

caricaUtenti();
}

async function salvaLimite(username, riga) {
  const valore = riga.querySelector(".admin-limite").value;
  const limite = valore === "" ? 0 : parseInt(valore, 10);
  await fetch(`/api/admin/utenti/${encodeURIComponent(username)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ limite_messaggi_giorno: limite || null }),
  });
  // --- Crea account ---
const formCrea = document.getElementById("admin-crea");
const erroreCrea = document.getElementById("crea-errore");
const esito = document.getElementById("crea-esito");
const campoLink = document.getElementById("esito-link");
const btnCondividi = document.getElementById("esito-condividi");
btnCondividi.hidden = !navigator.share;

formCrea.addEventListener("submit", async (e) => {
  e.preventDefault();
  erroreCrea.hidden = true;
  const btn = formCrea.querySelector(".admin-crea-btn");
  btn.disabled = true;
  btn.textContent = "Creo…";
  try {
    const r = await fetch("/api/admin/utenti", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: document.getElementById("crea-nome").value.trim(),
        limite_messaggi_giorno: document.getElementById("crea-limite").value,
      }),
    });
    const dati = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(dati.error || "Non sono riuscito a creare l'account.");
    document.getElementById("esito-nome").textContent = dati.username;
    document.getElementById("esito-giorni").textContent = dati.giorni;
    campoLink.value = dati.link;
    esito.hidden = false;
    document.getElementById("crea-nome").value = "";
    caricaUtenti();
  } catch (err) {
    erroreCrea.textContent = err.message;
    erroreCrea.hidden = false;
  } finally {
    btn.disabled = false;
    btn.textContent = "Crea account";
  }
});

document.getElementById("esito-copia").addEventListener("click", async (e) => {
  campoLink.select();
  try { await navigator.clipboard.writeText(campoLink.value); } catch { document.execCommand?.("copy"); }
  e.target.textContent = "Copiato!";
  setTimeout(() => (e.target.textContent = "Copia"), 1500);
});
btnCondividi.addEventListener("click", () => {
  navigator.share({ title: "Invito a Jack", text: "Ecco il tuo accesso a Jack:", url: campoLink.value }).catch(() => {});
});

caricaUtenti();
}

async function nuovoInvito(username) {
  const r = await fetch(`/api/admin/utenti/${encodeURIComponent(username)}/invito`, { method: "POST" });
  const dati = await r.json();
  if (dati.link) {
    await navigator.clipboard.writeText(dati.link).catch(() => {});
    alert(`Link copiato:\n${dati.link}`);
  }
}

async function elimina(username) {
  if (!confirm(`Eliminare definitivamente l'account '${username}'?`)) return;
  await fetch(`/api/admin/utenti/${encodeURIComponent(username)}`, { method: "DELETE" });
  // --- Crea account ---
const formCrea = document.getElementById("admin-crea");
const erroreCrea = document.getElementById("crea-errore");
const esito = document.getElementById("crea-esito");
const campoLink = document.getElementById("esito-link");
const btnCondividi = document.getElementById("esito-condividi");
btnCondividi.hidden = !navigator.share;

formCrea.addEventListener("submit", async (e) => {
  e.preventDefault();
  erroreCrea.hidden = true;
  const btn = formCrea.querySelector(".admin-crea-btn");
  btn.disabled = true;
  btn.textContent = "Creo…";
  try {
    const r = await fetch("/api/admin/utenti", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: document.getElementById("crea-nome").value.trim(),
        limite_messaggi_giorno: document.getElementById("crea-limite").value,
      }),
    });
    const dati = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(dati.error || "Non sono riuscito a creare l'account.");
    document.getElementById("esito-nome").textContent = dati.username;
    document.getElementById("esito-giorni").textContent = dati.giorni;
    campoLink.value = dati.link;
    esito.hidden = false;
    document.getElementById("crea-nome").value = "";
    caricaUtenti();
  } catch (err) {
    erroreCrea.textContent = err.message;
    erroreCrea.hidden = false;
  } finally {
    btn.disabled = false;
    btn.textContent = "Crea account";
  }
});

document.getElementById("esito-copia").addEventListener("click", async (e) => {
  campoLink.select();
  try { await navigator.clipboard.writeText(campoLink.value); } catch { document.execCommand?.("copy"); }
  e.target.textContent = "Copiato!";
  setTimeout(() => (e.target.textContent = "Copia"), 1500);
});
btnCondividi.addEventListener("click", () => {
  navigator.share({ title: "Invito a Jack", text: "Ecco il tuo accesso a Jack:", url: campoLink.value }).catch(() => {});
});

caricaUtenti();
}

// --- Crea account ---
const formCrea = document.getElementById("admin-crea");
const erroreCrea = document.getElementById("crea-errore");
const esito = document.getElementById("crea-esito");
const campoLink = document.getElementById("esito-link");
const btnCondividi = document.getElementById("esito-condividi");
btnCondividi.hidden = !navigator.share;

formCrea.addEventListener("submit", async (e) => {
  e.preventDefault();
  erroreCrea.hidden = true;
  const btn = formCrea.querySelector(".admin-crea-btn");
  btn.disabled = true;
  btn.textContent = "Creo…";
  try {
    const r = await fetch("/api/admin/utenti", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: document.getElementById("crea-nome").value.trim(),
        limite_messaggi_giorno: document.getElementById("crea-limite").value,
      }),
    });
    const dati = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(dati.error || "Non sono riuscito a creare l'account.");
    document.getElementById("esito-nome").textContent = dati.username;
    document.getElementById("esito-giorni").textContent = dati.giorni;
    campoLink.value = dati.link;
    esito.hidden = false;
    document.getElementById("crea-nome").value = "";
    caricaUtenti();
  } catch (err) {
    erroreCrea.textContent = err.message;
    erroreCrea.hidden = false;
  } finally {
    btn.disabled = false;
    btn.textContent = "Crea account";
  }
});

document.getElementById("esito-copia").addEventListener("click", async (e) => {
  campoLink.select();
  try { await navigator.clipboard.writeText(campoLink.value); } catch { document.execCommand?.("copy"); }
  e.target.textContent = "Copiato!";
  setTimeout(() => (e.target.textContent = "Copia"), 1500);
});
btnCondividi.addEventListener("click", () => {
  navigator.share({ title: "Invito a Jack", text: "Ecco il tuo accesso a Jack:", url: campoLink.value }).catch(() => {});
});

caricaUtenti();
