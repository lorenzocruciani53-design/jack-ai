"""Due siti finti per le prove della guida «1 Copia → 2 Incolla → 3 Salva»: uno dove si crea una chiave, e uno dove si mette fra le variabili di un server. Fatti come quelli veri: la chiave si vede una volta sola, in un riquadro,
con un'icona per copiarla; di la' i campi compaiono dopo un clic, e «Save» e' spento finche' sono vuoti. Li serve test_guida_pc.py, in un browser vero."""

CHIAVE = "vk-prova-0a1b2c3d4e5f60718293a4b5c6d7e8f9"   # finta: serve solo che sia lunga
_ICONA = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">{}</svg>'
_COPIA = _ICONA.format('<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>')
_X = _ICONA.format('<path d="M6 6l12 12M18 6L6 18"/>')
_STILE = """*{box-sizing:border-box}body{margin:0;font:15px/1.5 Arial,sans-serif;color:#1c2330;background:#fff}a{color:inherit;text-decoration:none}[hidden]{display:none!important}
button{font:inherit;font-weight:600;border:1px solid #d5dae3;border-radius:8px;background:#fff;color:inherit;padding:9px 15px;cursor:pointer}button:disabled{opacity:.45}button.forte{background:#1c2330;border-color:#1c2330;color:#fff}
button.icona{padding:7px;line-height:0;border-color:transparent}input,textarea{font:inherit;width:100%;border:1px solid #cbd2de;border-radius:8px;padding:9px 11px;background:#fff;color:inherit}label{display:block;font-weight:600;font-size:14px;margin:0 0 5px}
nav{display:flex;align-items:center;gap:24px;padding:13px 28px;border-bottom:1px solid #e7eaf0}nav b{font-size:17px;margin-right:auto}h1{font-size:27px;margin:0 0 6px}p{margin:0 0 18px;color:#5a6476}main{max-width:820px;padding:34px 28px}"""


def _pagina(titolo, stile, corpo, js):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{titolo}</title><style nonce="x">{_STILE}{stile}</style></head><body>{corpo}'
            f'<script nonce="x">const q=(i)=>document.getElementById(i);{js}</script></body></html>')


CHIAVI = _pagina("API Keys | Modelli Verdolini", """table{width:100%;border-collapse:collapse;margin-top:26px}td{padding:12px 6px;border-top:1px solid #e7eaf0}td:last-child{text-align:right}code{font:14px Consolas,monospace;color:#3b4557}
.velo{position:fixed;inset:0;background:#0b10208c;display:grid;place-items:center}.velo>div{position:relative;width:440px;background:#fff;border-radius:14px;padding:24px;box-shadow:0 24px 70px #0b102055}h2{margin:0 0 16px;font-size:20px}
.x{position:absolute;right:12px;top:12px}.campo{margin-bottom:16px}.nuova{display:flex;align-items:center;gap:8px;border:1px solid #cbd2de;border-radius:9px;padding:8px 8px 8px 13px;margin-bottom:14px}.nuova code{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}""",
                 f"""<nav><b>Modelli Verdolini</b><a href="#docs">Docs</a><a href="/chiavi.html" aria-current="page">Keys</a><button class="icona" aria-label="Open user menu">{_ICONA.format('<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6"/>')}</button></nav>
<main><h1>API Keys</h1><p>Use a key to call the models from your own program.</p><button class="forte" id="crea">Create API Key</button>
<table><tr><td>lavoro</td><td><code>vk-prova-9a1...f3e</code></td><td><button class="icona vecchia" aria-label="Copy">{_COPIA}</button></td></tr><tr><td>blog</td><td><code>vk-prova-77b...01c</code></td><td><button class="icona vecchia" aria-label="Copy">{_COPIA}</button></td></tr></table></main>
<div class="velo" id="uno" hidden><div role="dialog" aria-modal="true" aria-labelledby="t1"><h2 id="t1">Create a Key</h2><div class="campo"><label for="nome">Name</label><input id="nome" placeholder="e.g. &quot;Chatbot Key&quot;"></div>
<div class="campo"><label for="tetto">Credit limit (optional)</label><input id="tetto" placeholder="Leave blank for unlimited"></div><button class="forte" id="fatta" disabled>Create</button><button class="icona x" aria-label="Close">{_X}</button></div></div>
<div class="velo" id="due" hidden><div role="dialog" aria-modal="true" aria-labelledby="t2"><h2 id="t2">Your new key</h2><div class="nuova"><code id="chiave"></code><button class="icona" id="copia" aria-label="Copy">{_COPIA}</button></div>
<p>Please copy it now and write it down somewhere safe. You will not be able to see it again.</p><button class="icona x" aria-label="Close">{_X}</button></div></div>""",
                 """q("crea").onclick=()=>{q("uno").hidden=false};q("nome").oninput=()=>{q("fatta").disabled=!q("nome").value.trim()};q("fatta").onclick=()=>{q("fatta").disabled=true;setTimeout(()=>{q("uno").hidden=true;q("chiave").textContent="%s";q("due").hidden=false;window.nome=q("nome").value},350)};
for(const x of document.querySelectorAll(".x"))x.onclick=()=>{q("uno").hidden=q("due").hidden=true};for(const x of document.querySelectorAll(".vecchia"))x.onclick=()=>{window.vecchia=1};
const aMano=()=>{const t=document.createElement("textarea");t.value=q("chiave").textContent;q("due").append(t);t.select();document.execCommand("copy");t.remove()};
q("copia").onclick=()=>{const fatta=()=>{window.copiata=1;q("copia").setAttribute("aria-label","Copied")};navigator.clipboard.writeText(q("chiave").textContent).then(fatta,()=>{aMano();fatta()})};""" % CHIAVE)

VARIABILI = _pagina("Environment · verdolini-server · Nuvola Verdolini", """.pagina{display:grid;grid-template-columns:200px 1fr}aside{border-right:1px solid #e7eaf0;padding:26px 14px;min-height:calc(100vh - 62px)}aside a{display:block;padding:8px 12px;border-radius:8px}aside a[aria-current]{background:#eef1f6;font-weight:600}
h3{margin:22px 0 4px;font-size:17px}.riga{display:grid;grid-template-columns:1fr 1.3fr;gap:10px;margin-bottom:12px}textarea{height:42px;resize:none}.giu{display:flex;gap:10px;margin-top:18px}.giu .forte{margin-left:auto}
#detto{position:fixed;right:24px;bottom:24px;background:#12613c;color:#fff;border-radius:10px;padding:12px 18px;font-weight:600}.messa{display:flex;gap:30px;border-top:1px solid #e7eaf0;padding:13px 4px;font-family:Consolas,monospace}""",
                    f"""<nav><b>Nuvola Verdolini</b><a href="#docs">Docs</a><button class="icona" aria-label="Open account menu">{_ICONA.format('<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6"/>')}</button></nav>
<div class="pagina"><aside><a href="#registro">Logs</a><a href="/variabili.html" aria-current="page">Environment</a><a href="#impostazioni">Settings</a></aside><main><h1>Environment</h1><p>verdolini-server</p>
<h3>Environment Variables</h3><p>Set environment-specific config and secrets (such as API keys), then read those values from your code.</p><div id="messe"></div><button id="altra">Add environment variable</button>
<div id="modulo" hidden><div class="riga"><input id="chi" placeholder="NAME_OF_VARIABLE"><textarea id="valore" placeholder="value"></textarea></div><button id="ancora">Add another</button><div class="giu"><button id="annulla">Cancel</button><button class="forte" id="salva" disabled>Save, rebuild, and deploy</button></div></div></main></div>
<div id="detto" role="status" hidden>Environment updated</div>""",
                    """q("altra").onclick=()=>{q("modulo").hidden=false;q("altra").hidden=true};const guarda=()=>{q("salva").disabled=!(q("chi").value.trim()&&q("valore").value.trim())};q("chi").oninput=q("valore").oninput=guarda;
q("salva").onclick=()=>{q("salva").disabled=true;setTimeout(()=>{window.salvata=[q("chi").value,q("valore").value];const r=document.createElement("div"),a=document.createElement("b"),b=document.createElement("span");r.className="messa";a.textContent=q("chi").value;b.textContent="••••••••••••";
r.append(a,b);q("messe").append(r);q("chi").value=q("valore").value="";q("modulo").hidden=true;q("altra").hidden=false;q("detto").hidden=false},400)};""")
