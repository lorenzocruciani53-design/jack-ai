"""Una pagina HTML fatta girare senza browser: un documento finto (elementi, eventi, stili) con dentro il JavaScript vero della pagina.
Serve ai giudici dei lavori sui siti: si apre la pagina, si scrive nelle caselle, si premono i pulsanti e si guarda che cosa si vede.

    Pagina(cartella, "prezzi.html").prova("JJ.scrivi('#base', '30')", "JJ.premi('button')", "JJ.testo('#totale')")  ->  [None, None, "12,50"]

Il motore: Node se c'e' (sui computer di GitHub c'e'; qui va bene anche quello dentro a VS Code), se no il motore JavaScript di Windows (cscript con Chakra),
che non capisce `?.` e `??`: in quel caso la prova dice «motore troppo vecchio» con un errore, mai un giudizio falso."""
import glob
import html.entities
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile

NIENTE = 0x08000000


class SenzaMotore(RuntimeError):
    """Su questo computer il JavaScript non si puo' provare: il lavoro si salta, non si boccia."""


def motore():
    """(comando, ambiente in piu') per far girare un file .js, o None."""
    if os.environ.get("MOTORE_JS") != "chakra":
        candidati = [os.environ.get("NODE_BANCO"), shutil.which("node"), r"C:\Program Files\nodejs\node.exe"]
        for dove in (r"C:\hostedtoolcache\windows\node\*\*\node.exe", r"C:\actions*\**\externals\node*\bin\node.exe", r"C:\Program Files\nodejs*\node.exe"):
            if not any(c and pathlib.Path(c).is_file() for c in candidati):
                candidati += sorted(glob.glob(dove, recursive=True), reverse=True)
        for c in candidati:
            if c and pathlib.Path(c).is_file():
                return [c], {}
        code = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Microsoft VS Code/Code.exe"
        if code.is_file() and os.environ.get("GITHUB_ACTIONS") != "true":
            return [str(code)], {"ELECTRON_RUN_AS_NODE": "1"}
    cs = pathlib.Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
    if (cs / "cscript.exe").is_file() and (cs / "chakra.dll").is_file():
        return [str(cs / "cscript.exe"), "//Nologo", "//E:{1b7cd997-e5ff-4932-a7a6-2a9e636da385}"], {}
    return None


def leggi(p):
    grezzo = p.read_bytes()
    for come in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return grezzo.decode(come)
        except UnicodeDecodeError:
            pass


class Pagina:
    def __init__(self, cartella, nome):
        self.cartella, self.nome = pathlib.Path(cartella), nome
        self.errori = []

    def prova(self, *passi, attesa=40):
        """Ogni passo e' una riga di JavaScript con le mani pronte in JJ (scrivi, scegli, spunta, premi, testo, si_vede, quali…). Ritorna i valori; gli errori della pagina in self.errori."""
        m = motore()
        if not m:
            raise SenzaMotore("su questo computer non c'e' un motore JavaScript")
        files = {}
        for p in self.cartella.rglob("*"):
            if p.is_file() and p.suffix.lower() in (".js", ".mjs", ".css", ".html", ".htm", ".json"):
                files[p.relative_to(self.cartella).as_posix().lower()] = leggi(p)
        entita = {k[:-1]: v for k, v in html.entities.html5.items() if k.endswith(";") and len(v) == 1}
        dati = {"files": files, "pagina": self.nome.replace("\\", "/").lower(), "passi": list(passi), "entita": entita}
        d = pathlib.Path(tempfile.mkdtemp(prefix="pagina_"))
        try:
            (d / "prova.js").write_text("var DATI = " + json.dumps(dati, ensure_ascii=True).replace("</", "<\\/") + ";\n" + DOCUMENTO, encoding="utf-8")
            comando, ambiente = m
            r = subprocess.run([*comando, str(d / "prova.js")], cwd=d, capture_output=True, timeout=attesa, stdin=subprocess.DEVNULL,
                               env={**{k: v for k, v in os.environ.items() if k != "NODE_OPTIONS"}, **ambiente}, creationflags=NIENTE)
        except subprocess.TimeoutExpired:
            self.errori = ["la pagina non finisce mai"]
            return [None] * len(passi)
        finally:
            shutil.rmtree(d, ignore_errors=True)
        out = r.stdout.decode("utf-8", "replace")
        k = out.find("@@ESITO@@")
        if k < 0:
            raise RuntimeError(f"la pagina finta non ha risposto: {out[-300:]} {r.stderr.decode('utf-8', 'replace')[-600:]}")
        e = json.loads(out[k + 9:])
        self.errori = e["errori"]
        if "cscript" in str(comando[0]).lower() and any(re.search(r"yntax|xpected|RegExp|invalid", x, re.I) for x in self.errori if not x.startswith("passo ")):
            raise SenzaMotore(f"il motore JavaScript di questo computer e' troppo vecchio per questa pagina: {self.errori[:2]}")
        return e["valori"]


DOCUMENTO = r"""
(function () {
"use strict";
var NODE = typeof process !== "undefined" && !!process.versions;
var G = Function("return this")();
var ERRORI = [];
function sbaglio(e, dove) { ERRORI.push((dove ? dove + ": " : "") + (e && (e.name || e.message) ? e.name + ": " + e.message : String(e))); }
var VUOTI = {area:1,base:1,br:1,col:1,embed:1,hr:1,img:1,input:1,link:1,meta:1,param:1,source:1,track:1,wbr:1};
var GREZZI = {script:1,style:1,textarea:1,title:1,noscript:0};

// ---------------------------------------------------------------- eventi
class Evento {
  constructor(type, o) { o = o || {}; this.type = type; this.bubbles = !!o.bubbles; this.cancelable = o.cancelable !== false; this.detail = o.detail; this.key = o.key; this.data = o.data;
    this.defaultPrevented = false; this._ferma = false; this._subito = false; this.target = null; this.currentTarget = null; this.isTrusted = true; this.timeStamp = ORA; }
  preventDefault() { if (this.cancelable) this.defaultPrevented = true; }
  get returnValue() { return !this.defaultPrevented; }
  set returnValue(v) { if (v === false) this.preventDefault(); }
  stopPropagation() { this._ferma = true; }
  stopImmediatePropagation() { this._ferma = this._subito = true; }
  composedPath() { var v = [], n = this.target; while (n) { v.push(n); n = n.parentNode; } return v; }
}
class Bersaglio {
  constructor() { Object.defineProperty(this, "_ascolta", { value: {}, enumerable: false }); }
  addEventListener(t, f, o) { if (!f) return; var v = this._ascolta[t] || (this._ascolta[t] = []); if (!v.some(x => x.f === f)) v.push({ f: f, una: !!(o && o.once) }); }
  removeEventListener(t, f) { this._ascolta[t] = (this._ascolta[t] || []).filter(x => x.f !== f); }
  _qui(e) {
    e.currentTarget = this;
    var fai = this["on" + e.type];
    if (typeof fai !== "function" && this.getAttribute && this.getAttribute("on" + e.type) != null) {
      try { fai = NODE ? new Function("event", this.getAttribute("on" + e.type)) : G.JJ_dentro("(function (event) {" + this.getAttribute("on" + e.type) + "\n})"); } catch (x) { sbaglio(x, "on" + e.type); fai = null; }
    }
    if (typeof fai === "function") { try { if (fai.call(this, e) === false) e.preventDefault(); } catch (x) { sbaglio(x, "on" + e.type); } }
    (this._ascolta[e.type] || []).slice().forEach(x => {
      if (e._subito) return;
      if (x.una) this.removeEventListener(e.type, x.f);
      try { if (typeof x.f === "function") x.f.call(this, e); else x.f.handleEvent(e); } catch (y) { sbaglio(y, e.type); }
    });
  }
  dispatchEvent(e) {
    e.target = this;
    var via = [this], n = this.parentNode;
    while (n) { via.push(n); n = n.parentNode; }
    if (via[via.length - 1] === document && this !== document) via.push(window);
    for (var i = 0; i < via.length; i++) { if (i && (!e.bubbles || e._ferma)) break; via[i]._qui(e); }
    return !e.defaultPrevented;
  }
}

// ---------------------------------------------------------------- nodi
class Nodo extends Bersaglio {
  constructor() { super(); this.childNodes = []; this.parentNode = null; }
  get parentElement() { return this.parentNode instanceof Elemento ? this.parentNode : null; }
  get ownerDocument() { return document; }
  get isConnected() { var n = this; while (n.parentNode) n = n.parentNode; return n === document; }
  get firstChild() { return this.childNodes[0] || null; }
  get lastChild() { return this.childNodes[this.childNodes.length - 1] || null; }
  _fratello(k) { if (!this.parentNode) return null; var v = this.parentNode.childNodes; return v[v.indexOf(this) + k] || null; }
  get nextSibling() { return this._fratello(1); }
  get previousSibling() { return this._fratello(-1); }
  get nextElementSibling() { var n = this.nextSibling; while (n && !(n instanceof Elemento)) n = n.nextSibling; return n; }
  get previousElementSibling() { var n = this.previousSibling; while (n && !(n instanceof Elemento)) n = n.previousSibling; return n; }
  get children() { return lista(this.childNodes.filter(n => n instanceof Elemento)); }
  get childElementCount() { return this.children.length; }
  get firstElementChild() { return this.children[0] || null; }
  get lastElementChild() { var v = this.children; return v[v.length - 1] || null; }
  hasChildNodes() { return this.childNodes.length > 0; }
  contains(n) { while (n) { if (n === this) return true; n = n.parentNode; } return false; }
  getRootNode() { var n = this; while (n.parentNode) n = n.parentNode; return n; }
  remove() { if (this.parentNode) { var v = this.parentNode.childNodes; v.splice(v.indexOf(this), 1); this.parentNode = null; } }
  insertBefore(n, prima) {
    var tanti = n instanceof Frammento ? n.childNodes.slice() : [n];
    tanti.forEach(x => { x.remove(); var v = this.childNodes, k = prima ? v.indexOf(prima) : v.length; v.splice(k < 0 ? v.length : k, 0, x); x.parentNode = this; });
    return n;
  }
  appendChild(n) { return this.insertBefore(n, null); }
  removeChild(n) { if (n.parentNode !== this) throw new Error("removeChild: non e' un figlio"); n.remove(); return n; }
  replaceChild(a, b) { this.insertBefore(a, b); b.remove(); return b; }
  append() { nodi(arguments).forEach(n => this.appendChild(n)); }
  prepend() { var primo = this.firstChild; nodi(arguments).forEach(n => this.insertBefore(n, primo)); }
  replaceChildren() { this.childNodes.slice().forEach(n => n.remove()); nodi(arguments).forEach(n => this.appendChild(n)); }
  before() { nodi(arguments).forEach(n => this.parentNode.insertBefore(n, this)); }
  after() { var dopo = this.nextSibling, p = this.parentNode; nodi(arguments).forEach(n => p.insertBefore(n, dopo)); }
  replaceWith() { var p = this.parentNode, dopo = this.nextSibling; this.remove(); nodi(arguments).forEach(n => p.insertBefore(n, dopo)); }
  get textContent() { return this.childNodes.map(n => n instanceof Commento ? "" : n.textContent).join(""); }
  set textContent(t) { this.childNodes.slice().forEach(n => n.remove()); if (t !== "" && t != null) this.appendChild(new Testo(String(t))); }
  _tutti() { var v = []; (function giro(n) { n.childNodes.forEach(x => { if (x instanceof Elemento) { v.push(x); giro(x); } }); })(this); return v; }
  querySelectorAll(s) { var g = gruppi(s); return lista(this._tutti().filter(e => g.some(c => combacia(e, c, this)))); }
  querySelector(s) { return this.querySelectorAll(s)[0] || null; }
  getElementsByTagName(t) { t = t.toLowerCase(); return lista(this._tutti().filter(e => t === "*" || e.localName === t)); }
  getElementsByClassName(c) { var q = c.split(/\s+/).filter(Boolean); return lista(this._tutti().filter(e => q.every(x => e.classList.contains(x)))); }
  getElementsByName(n) { return lista(this._tutti().filter(e => e.getAttribute("name") === n)); }
  normalize() {}
}
Nodo.ELEMENT_NODE = 1; Nodo.TEXT_NODE = 3;
function nodi(a) { return Array.prototype.slice.call(a).map(x => x instanceof Nodo ? x : new Testo(String(x))); }
function lista(v) { Object.defineProperty(v, "item", { value: i => v[i] || null, enumerable: false }); Object.defineProperty(v, "namedItem", { value: n => v.filter(e => e.id === n || e.getAttribute("name") === n)[0] || null, enumerable: false }); return v; }

class Testo extends Nodo {
  constructor(t) { super(); this.data = t; }
  get nodeType() { return 3; } get nodeName() { return "#text"; }
  get textContent() { return this.data; } set textContent(t) { this.data = String(t); }
  get nodeValue() { return this.data; } set nodeValue(t) { this.data = String(t); }
  cloneNode() { return new Testo(this.data); }
}
class Commento extends Nodo { constructor(t) { super(); this.data = t; } get nodeType() { return 8; } get nodeName() { return "#comment"; } get textContent() { return this.data; } cloneNode() { return new Commento(this.data); } }
class Frammento extends Nodo { get nodeType() { return 11; } get nodeName() { return "#document-fragment"; } cloneNode(f) { var n = new Frammento(); if (f) this.childNodes.forEach(x => n.appendChild(x.cloneNode(true))); return n; } }

class Classi {
  constructor(e) { this._e = e; }
  _v() { return (this._e.getAttribute("class") || "").split(/\s+/).filter(Boolean); }
  _m(v) { this._e.setAttribute("class", v.join(" ")); }
  get length() { return this._v().length; } get value() { return this._e.className; }
  item(i) { return this._v()[i] || null; }
  contains(c) { return this._v().indexOf(c) >= 0; }
  add() { var v = this._v(); Array.prototype.forEach.call(arguments, c => { if (v.indexOf(c) < 0) v.push(c); }); this._m(v); }
  remove() { var via = Array.prototype.slice.call(arguments); this._m(this._v().filter(c => via.indexOf(c) < 0)); }
  toggle(c, si) { var ora = this.contains(c), vuole = si === undefined ? !ora : !!si; if (vuole) this.add(c); else this.remove(c); return vuole; }
  replace(a, b) { if (!this.contains(a)) return false; this.remove(a); this.add(b); return true; }
  forEach(f) { this._v().forEach(f); }
  toString() { return this._e.className; }
  [Symbol.iterator]() { return this._v()[Symbol.iterator](); }
}
function trattini(s) { return s.slice(0, 2) === "--" ? s : s.replace(/[A-Z]/g, c => "-" + c.toLowerCase()); }
function gobbe(s) { return s.replace(/-([a-z])/g, (_, c) => c.toUpperCase()); }
function dichiarazioni(t) {
  var fuori = [];
  spezza(t, ";").forEach(d => { var k = d.indexOf(":"); if (k > 0) { var v = d.slice(k + 1).trim(), imp = /!\s*important\s*$/i.test(v); fuori.push({ nome: d.slice(0, k).trim().toLowerCase(), valore: v.replace(/!\s*important\s*$/i, "").trim(), importante: imp }); } });
  return fuori;
}
function spezza(t, sep) { var fuori = [], ora = "", dentro = 0, virg = ""; for (var i = 0; i < t.length; i++) { var c = t[i]; if (virg) { if (c === virg) virg = ""; } else if (c === '"' || c === "'") virg = c; else if (c === "(" || c === "[") dentro++; else if (c === ")" || c === "]") dentro--; if (c === sep && !dentro && !virg) { fuori.push(ora); ora = ""; } else ora += c; } fuori.push(ora); return fuori; }
function stileDi(e) {
  var fai = {
    _v: () => dichiarazioni(e.getAttribute("style") || ""),
    _m: v => { if (v.length) e.setAttribute("style", v.map(d => d.nome + ": " + d.valore + (d.importante ? " !important" : "")).join("; ") + ";"); else e.removeAttribute("style"); },
    getPropertyValue: n => { var x = fai._v().filter(d => d.nome === n)[0]; return x ? x.valore : ""; },
    setProperty: (n, v, imp) => { var q = fai._v().filter(d => d.nome !== n); if (v !== "" && v != null) q.push({ nome: n, valore: String(v), importante: imp === "important" }); fai._m(q); },
    removeProperty: n => { fai.setProperty(n, ""); }
  };
  return new Proxy(fai, {
    get: (o, n) => typeof n !== "string" ? undefined : n in o ? o[n] : n === "cssText" ? (e.getAttribute("style") || "") : fai.getPropertyValue(trattini(n)),
    set: (o, n, v) => { if (n === "cssText") { if (v) e.setAttribute("style", v); else e.removeAttribute("style"); } else fai.setProperty(trattini(n), v); return true; }
  });
}
var CAMPI = { input: 1, select: 1, textarea: 1, button: 1, output: 1, fieldset: 1 };
class Elemento extends Nodo {
  constructor(tag) { super(); this.localName = tag; this._a = new Map(); this._valore = undefined; this._spunta = undefined; this._errore = ""; }
  get nodeType() { return 1; }
  get tagName() { return this.localName.toUpperCase(); } get nodeName() { return this.tagName; }
  getAttribute(n) { n = n.toLowerCase(); return this._a.has(n) ? this._a.get(n) : null; }
  setAttribute(n, v) { this._a.set(n.toLowerCase(), String(v)); }
  removeAttribute(n) { this._a.delete(n.toLowerCase()); }
  hasAttribute(n) { return this._a.has(n.toLowerCase()); }
  toggleAttribute(n, si) { var vuole = si === undefined ? !this.hasAttribute(n) : !!si; if (vuole) { if (!this.hasAttribute(n)) this.setAttribute(n, ""); } else this.removeAttribute(n); return vuole; }
  getAttributeNames() { return Array.from(this._a.keys()); }
  get attributes() { return Array.from(this._a).map(x => ({ name: x[0], value: x[1] })); }
  get className() { return this.getAttribute("class") || ""; } set className(v) { this.setAttribute("class", v); }
  get classList() { return new Classi(this); }
  get style() { return stileDi(this); } set style(v) { this.setAttribute("style", v); }
  get dataset() { var e = this; return new Proxy({}, { get: (_, n) => { if (typeof n !== "string") return undefined; var v = e.getAttribute("data-" + trattini(n)); return v === null ? undefined : v; }, set: (_, n, v) => { e.setAttribute("data-" + trattini(n), v); return true; },
    has: (_, n) => e.hasAttribute("data-" + trattini(String(n))), deleteProperty: (_, n) => { e.removeAttribute("data-" + trattini(n)); return true; }, ownKeys: () => e.getAttributeNames().filter(x => x.slice(0, 5) === "data-").map(x => gobbe(x.slice(5))), getOwnPropertyDescriptor: () => ({ enumerable: true, configurable: true }) }); }
  matches(s) { return gruppi(s).some(c => combacia(this, c, null)); }
  closest(s) { var n = this; while (n instanceof Elemento) { if (n.matches(s)) return n; n = n.parentNode; } return null; }
  cloneNode(f) { var n = new Elemento(this.localName); this._a.forEach((v, k) => n._a.set(k, v)); n._valore = this._valore; n._spunta = this._spunta; if (f) this.childNodes.forEach(x => n.appendChild(x.cloneNode(true))); return n; }
  get innerHTML() { return this.childNodes.map(scrive).join(""); }
  set innerHTML(t) { this.childNodes.slice().forEach(n => n.remove()); leggiHtml(String(t == null ? "" : t), this, false, this.localName); }
  get outerHTML() { return scrive(this); }
  set outerHTML(t) { this.insertAdjacentHTML("beforebegin", t); this.remove(); }
  get innerText() { return sopra(this); } set innerText(t) { var v = String(t).split("\n"); this.textContent = ""; v.forEach((x, i) => { if (i) this.appendChild(new Elemento("br")); if (x) this.appendChild(new Testo(x)); }); }
  insertAdjacentElement(dove, n) { dove = dove.toLowerCase(); if (dove === "beforebegin") this.before(n); else if (dove === "afterend") this.after(n); else if (dove === "afterbegin") this.prepend(n); else this.append(n); return n; }
  insertAdjacentText(dove, t) { this.insertAdjacentElement(dove, new Testo(t)); }
  insertAdjacentHTML(dove, t) { var f = new Frammento(); leggiHtml(String(t), f, false, this.localName); this.insertAdjacentElement(dove, f); }
  get form() { var f = this.getAttribute("form"); return f ? document.getElementById(f) : this.closest("form"); }
  get labels() { return lista(document._tutti().filter(l => l.localName === "label" && (this.id && l.getAttribute("for") === this.id || l.contains(this)))); }
  get control() { var f = this.getAttribute("for"); return f ? document.getElementById(f) : this.querySelector("input,select,textarea"); }
  get htmlFor() { return this.getAttribute("for") || ""; } set htmlFor(v) { this.setAttribute("for", v); }
  get type() { var t = this.getAttribute("type"); if (this.localName === "button") return (t || "submit").toLowerCase(); if (this.localName === "select") return "select-one"; if (this.localName === "textarea") return "textarea"; return (t || (this.localName === "input" ? "text" : "")).toLowerCase(); }
  set type(v) { this.setAttribute("type", v); }
  get options() { return lista(this._tutti().filter(e => e.localName === "option")); }
  get selectedIndex() { var v = this.options, k = -1; v.forEach((o, i) => { if (o._spunta) k = i; }); if (k < 0) v.forEach((o, i) => { if (o._spunta === undefined && o.hasAttribute("selected")) k = i; }); return k < 0 && v.length ? 0 : k; }
  set selectedIndex(i) { this.options.forEach((o, k) => { o._spunta = k === i; }); }
  get selectedOptions() { var o = this.options[this.selectedIndex]; return lista(o ? [o] : []); }
  get selected() { var s = this.closest("select"); return s ? s.options[s.selectedIndex] === this : !!this._spunta; }
  set selected(v) { var s = this.closest("select"); if (s && v) s.selectedIndex = s.options.indexOf(this); else this._spunta = !!v; }
  get text() { return this.textContent.replace(/\s+/g, " ").trim(); } set text(t) { this.textContent = t; }
  get index() { var s = this.closest("select"); return s ? s.options.indexOf(this) : 0; }
  get value() {
    if (this.localName === "select") { var o = this.options[this.selectedIndex]; return o ? o.value : ""; }
    if (this.localName === "option") { var v = this.getAttribute("value"); return v === null ? this.text : v; }
    if (this.localName === "textarea" || this.localName === "output") return this._valore === undefined ? this.textContent : this._valore;
    if (this.localName === "li") return +this.getAttribute("value") || 0;
    if (this._valore !== undefined) return this._valore;
    var a = this.getAttribute("value"); return a !== null ? a : this.type === "checkbox" || this.type === "radio" ? "on" : this.localName === "input" || this.localName === "button" ? "" : undefined;
  }
  set value(v) {
    v = v == null ? "" : String(v);
    if (this.localName === "select") { var k = -1; this.options.forEach((o, i) => { if (k < 0 && o.value === v) k = i; }); this.options.forEach((o, i) => { o._spunta = i === k; }); return; }
    if (this.localName === "option" || this.type === "checkbox" || this.type === "radio") { this.setAttribute("value", v); return; }
    if (this.localName === "output") { this.textContent = v; return; }
    if (this.type === "number" && !/^-?(\d+\.?\d*|\.\d+)(e[+-]?\d+)?$/i.test(v)) v = "";
    this._valore = v;
  }
  get valueAsNumber() { return this.value.trim() === "" ? NaN : Number(this.value); } set valueAsNumber(n) { this.value = isNaN(n) ? "" : String(n); }
  get defaultValue() { return this.getAttribute("value") || ""; }
  get checked() { return this._spunta === undefined ? this.hasAttribute("checked") : this._spunta; }
  set checked(v) { this._spunta = !!v; if (v && this.type === "radio") { var n = this.getAttribute("name"), f = this.form; document._tutti().forEach(e => { if (e !== this && e.localName === "input" && e.type === "radio" && n && e.getAttribute("name") === n && e.form === f) e._spunta = false; }); } }
  get elements() { var v = lista(this._tutti().filter(e => CAMPI[e.localName])); var nomi = {}; v.forEach(e => { [e.getAttribute("name"), e.id].forEach(n => { if (n) (nomi[n] = nomi[n] || []).indexOf(e) < 0 && nomi[n].push(e); }); });
    Object.keys(nomi).forEach(n => { if (!(n in v)) { var g = nomi[n], x = g[0]; if (g.length > 1) { x = lista(g); Object.defineProperty(x, "value", { get: () => { var s = g.filter(e => e.checked)[0]; return s ? s.value : ""; }, set: q => g.forEach(e => { if (e.value === q) e.checked = true; }) }); } Object.defineProperty(v, n, { value: x, enumerable: false }); } }); return v; }
  get length() { return this.localName === "form" ? this.elements.length : this.localName === "select" ? this.options.length : undefined; }
  get validity() { var m = motivo(this); return { valid: !m, customError: m === "suo", valueMissing: m === "manca", rangeUnderflow: m === "min", rangeOverflow: m === "max", stepMismatch: m === "step", patternMismatch: m === "pattern", typeMismatch: m === "tipo", badInput: false }; }
  get validationMessage() { return this._errore || (motivo(this) ? "Valore non valido" : ""); }
  get willValidate() { return true; }
  setCustomValidity(t) { this._errore = t || ""; }
  checkValidity() { return (this.localName === "form" ? this.elements : [this]).filter(e => motivo(e)).map(e => e.dispatchEvent(new Evento("invalid"))).length === 0; }
  reportValidity() { return this.checkValidity(); }
  submit() { NAVIGATO = true; }
  requestSubmit(chi) { if (!this.hasAttribute("novalidate") && !(chi && chi.hasAttribute("formnovalidate")) && !this.noValidate && !this.checkValidity()) return; var e = new Evento("submit", { bubbles: true }); e.submitter = chi || null; if (this.dispatchEvent(e)) NAVIGATO = true; }
  reset() { if (!this.dispatchEvent(new Evento("reset", { bubbles: true }))) return; this._tutti().forEach(e => { e._valore = undefined; e._spunta = undefined; }); }
  click() { premiVero(this); }
  focus() { document.activeElement = this; this.dispatchEvent(new Evento("focus")); this.dispatchEvent(new Evento("focusin", { bubbles: true })); }
  blur() { this.dispatchEvent(new Evento("blur")); this.dispatchEvent(new Evento("focusout", { bubbles: true })); }
  select() {} setSelectionRange() {} scrollIntoView() {} scrollTo() {} animate() { return { finished: Promise.resolve(), onfinish: null, cancel() {} }; }
  showModal() { this.setAttribute("open", ""); } show() { this.setAttribute("open", ""); } close() { this.removeAttribute("open"); }
  getBoundingClientRect() { var s = siVede(this); return { x: 0, y: 0, top: 0, left: 0, right: s ? 100 : 0, bottom: s ? 20 : 0, width: s ? 100 : 0, height: s ? 20 : 0 }; }
  get offsetParent() { return siVede(this) ? this.parentElement : null; }
  get offsetHeight() { return siVede(this) ? 20 : 0; } get offsetWidth() { return siVede(this) ? 100 : 0; } get offsetTop() { return 0; } get scrollHeight() { return 20; } get clientWidth() { return 100; } get clientHeight() { return 20; }
  get content() { var f = new Frammento(); this.childNodes.forEach(n => f.appendChild(n.cloneNode(true))); return f; }
}
["id", "name", "title", "placeholder", "href", "src", "alt", "min", "max", "step", "rel", "target", "lang", "dir", "pattern", "role", "autocomplete", "inputMode", "colSpan", "rowSpan", "action", "method"].forEach(n => Object.defineProperty(Elemento.prototype, n, { configurable: true, get() { return this.getAttribute(n) || ""; }, set(v) { this.setAttribute(n, v); } }));
["hidden", "disabled", "required", "readOnly", "multiple", "open", "noValidate", "autofocus"].forEach(n => Object.defineProperty(Elemento.prototype, n, { configurable: true, get() { return this.hasAttribute(n); }, set(v) { this.toggleAttribute(n, !!v); } }));
["ariaLabel", "ariaLive", "ariaHidden", "ariaExpanded"].forEach(n => Object.defineProperty(Elemento.prototype, n, { configurable: true, get() { return this.getAttribute("aria-" + n.slice(4).toLowerCase()); }, set(v) { this.setAttribute("aria-" + n.slice(4).toLowerCase(), v); } }));

function motivo(e) {
  if (!CAMPI[e.localName] || e.localName === "button" || e.disabled) return "";
  if (e._errore) return "suo";
  var v = e.value;
  if (e.required && (e.type === "checkbox" ? !e.checked : e.type === "radio" ? !document._tutti().some(x => x.type === "radio" && x.name === e.name && x.checked) : !v)) return "manca";
  if (!v || e.localName !== "input") return "";
  if (e.type === "number" || e.type === "range") {
    var n = Number(v), st = e.getAttribute("step"), b = e.getAttribute("min");
    if (b !== null && b !== "" && n < +b) return "min";
    if (e.getAttribute("max") && n > +e.getAttribute("max")) return "max";
    if (st !== "any") { var p = +(st || 1) || 1, q = (n - (+b || 0)) / p; if (Math.abs(q - Math.round(q)) > 1e-6) return "step"; }
  }
  if (e.getAttribute("pattern") && !new RegExp("^(?:" + e.getAttribute("pattern") + ")$").test(v)) return "pattern";
  if (e.type === "email" && !/^[^\s@]+@[^\s@]+$/.test(v)) return "tipo";
  return "";
}

// ---------------------------------------------------------------- selettori
var _gruppi = {};
function gruppi(s) { s = String(s); if (!_gruppi[s]) _gruppi[s] = spezza(s, ",").map(x => catena(x.trim())); return _gruppi[s]; }
function catena(s) {
  if (!s) throw new SyntaxError("selettore vuoto");
  var parti = [], lega = " ", i = 0;
  while (i < s.length) {
    var m = /^\s*([>+~])\s*|^\s+/.exec(s.slice(i));
    if (m) { lega = (m[1] || " "); i += m[0].length; if (i >= s.length) break; if (!parti.length && m[1]) parti.push({ lega: " ", prove: [{ t: "ps", n: "scope" }] }); }
    var p = { lega: lega, prove: [] }, da = i;
    while (i < s.length && !/[\s>+~]/.test(s[i])) {
      var r = s.slice(i), q;
      if ((q = /^\*/.exec(r))) { }
      else if ((q = /^#((?:\\.|[\w\u0080-\uffff-])+)/.exec(r))) p.prove.push({ t: "id", n: q[1].replace(/\\/g, "") });
      else if ((q = /^\.((?:\\.|[\w\u0080-\uffff-])+)/.exec(r))) p.prove.push({ t: "cl", n: q[1].replace(/\\/g, "") });
      else if ((q = /^\[\s*([\w:-]+)\s*(?:([~|^$*]?=)\s*(?:"([^"]*)"|'([^']*)'|([^\]\s]+))\s*([iIsS])?\s*)?\]/.exec(r))) p.prove.push({ t: "at", n: q[1].toLowerCase(), o: q[2], v: q[3] !== undefined ? q[3] : q[4] !== undefined ? q[4] : q[5], i: /i/i.test(q[6] || "") });
      else if ((q = /^::[\w-]+(\([^)]*\))?/.exec(r))) p.prove.push({ t: "mai" });
      else if ((q = /^:([\w-]+)/.exec(r))) { var arg = null, lung = q[0].length; if (r[lung] === "(") { var d = 0, k = lung; do { if (r[k] === "(") d++; if (r[k] === ")") d--; k++; } while (d && k < r.length); arg = r.slice(lung + 1, k - 1); lung = k; } q = [r.slice(0, lung)]; p.prove.push({ t: "ps", n: /^:([\w-]+)/.exec(r)[1].toLowerCase(), a: arg }); }
      else if ((q = /^[a-zA-Z][\w-]*/.exec(r)) && i === da) p.prove.push({ t: "tag", n: q[0].toLowerCase() });
      else throw new SyntaxError("'" + s + "' is not a valid selector");
      i += q[0].length;
    }
    parti.push(p); lega = " ";
  }
  return parti;
}
function nella(a, k) { a = a.replace(/\s+/g, "").toLowerCase(); if (a === "odd") a = "2n+1"; if (a === "even") a = "2n"; var m = /^([+-]?\d*)n([+-]\d+)?$/.exec(a); if (!m) return k === +a; var p = m[1] === "" || m[1] === "+" ? 1 : m[1] === "-" ? -1 : +m[1], b = +(m[2] || 0); return p === 0 ? k === b : (k - b) / p >= 0 && (k - b) % p === 0; }
function va(e, p, scope) {
  return p.prove.every(q => {
    if (q.t === "tag") return e.localName === q.n;
    if (q.t === "id") return e.id === q.n;
    if (q.t === "cl") return e.classList.contains(q.n);
    if (q.t === "mai") return false;
    if (q.t === "at") { var v = e.getAttribute(q.n); if (v === null) return false; if (!q.o) return true; var w = q.v; if (q.i) { v = v.toLowerCase(); w = w.toLowerCase(); } return q.o === "=" ? v === w : q.o === "^=" ? w !== "" && v.slice(0, w.length) === w : q.o === "$=" ? w !== "" && v.slice(-w.length) === w : q.o === "*=" ? w !== "" && v.indexOf(w) >= 0 : q.o === "~=" ? v.split(/\s+/).indexOf(w) >= 0 : v === w || v.slice(0, w.length + 1) === w + "-"; }
    var fr = () => e.parentNode ? e.parentNode.children : [e], stessi = () => fr().filter(x => x.localName === e.localName);
    switch (q.n) {
      case "scope": return scope instanceof Elemento ? e === scope : e.localName === "html"; case "root": return e.localName === "html";
      case "not": return !gruppi(q.a).some(c => combacia(e, c, scope)); case "is": case "where": case "matches": return gruppi(q.a).some(c => combacia(e, c, scope));
      case "has": return gruppi(q.a).some(c => e._tutti().some(x => combacia(x, c, e)));
      case "checked": return e.localName === "option" ? e.selected : (e.type === "checkbox" || e.type === "radio") && e.checked;
      case "disabled": return e.disabled; case "enabled": return !!CAMPI[e.localName] && !e.disabled; case "required": return e.required;
      case "empty": return !e.childNodes.length; case "first-child": return fr()[0] === e; case "last-child": return fr()[fr().length - 1] === e; case "only-child": return fr().length === 1;
      case "first-of-type": return stessi()[0] === e; case "last-of-type": return stessi()[stessi().length - 1] === e;
      case "nth-child": return nella(q.a, fr().indexOf(e) + 1); case "nth-last-child": return nella(q.a, fr().length - fr().indexOf(e)); case "nth-of-type": return nella(q.a, stessi().indexOf(e) + 1);
      case "valid": return !motivo(e); case "invalid": return !!motivo(e); case "placeholder-shown": return !e.value && e.hasAttribute("placeholder"); case "link": case "any-link": return e.localName === "a" && e.hasAttribute("href");
      case "target": case "hover": case "focus": case "active": case "visited": case "focus-visible": case "focus-within": return false;
      default: return false;
    }
  });
}
function combacia(e, c, scope) {
  function da(n, i) {
    if (!va(n, c[i], scope)) return false;
    if (!i) return true;
    var l = c[i].lega, p = n.parentNode;
    if (l === ">") return p instanceof Elemento && da(p, i - 1);
    if (l === "+") { var f = n.previousElementSibling; return !!f && da(f, i - 1); }
    if (l === "~") { var g = n.previousElementSibling; while (g) { if (da(g, i - 1)) return true; g = g.previousElementSibling; } return false; }
    while (p instanceof Elemento) { if (da(p, i - 1)) return true; p = p.parentNode; }
    return false;
  }
  return da(e, c.length - 1);
}
function peso(c) { var a = 0, b = 0, d = 0; c.forEach(p => p.prove.forEach(q => { if (q.t === "id") a++; else if (q.t === "tag") d++; else if (q.t === "ps" && (q.n === "not" || q.n === "is")) { var w = gruppi(q.a).map(peso).sort((x, y) => y - x)[0]; a += Math.floor(w / 1e6); b += Math.floor(w / 1e3) % 1e3; d += w % 1e3; } else if (!(q.t === "ps" && q.n === "where")) b++; })); return a * 1e6 + b * 1e3 + d; }

// ---------------------------------------------------------------- stili: quello che serve per sapere se una cosa si vede
function media(t) {
  return spezza(t, ",").some(x => { x = x.toLowerCase(); if (/\bprint\b/.test(x) && !/not\s+print/.test(x)) return false; if (/prefers-|hover\s*:\s*none|pointer\s*:\s*coarse|orientation\s*:\s*portrait/.test(x)) return false;
    var ok = true; x.replace(/(min|max)-width\s*:\s*([\d.]+)(px|em|rem)/g, (_, q, n, u) => { n = +n * (u === "px" ? 1 : 16); if (q === "min" ? 1280 < n : 1280 > n) ok = false; }); x.replace(/\(\s*width\s*(<=?|>=?)\s*([\d.]+)(px|em|rem)/g, (_, q, n, u) => { n = +n * (u === "px" ? 1 : 16); if (q[0] === "<" ? 1280 > n : 1280 < n) ok = false; }); return ok; });
}
function regole(t, fuori) {
  t = t.replace(/\/\*[\s\S]*?\*\//g, "");
  var i = 0;
  while (i < t.length) {
    var a = t.indexOf("{", i), pv = t.indexOf(";", i);
    if (a < 0) break;
    var testa = t.slice(i, a).trim();
    if (testa[0] === "@" && pv >= 0 && pv < a) { i = pv + 1; continue; }
    var d = 1, k = a + 1; while (k < t.length && d) { if (t[k] === "{") d++; if (t[k] === "}") d--; k++; }
    var corpo = t.slice(a + 1, k - 1); i = k;
    if (testa[0] === "@") { if (/^@media/i.test(testa) ? media(testa.slice(6)) : /^@(supports|layer|container)/i.test(testa)) regole(corpo, fuori); continue; }
    var dic = dichiarazioni(corpo);
    spezza(testa, ",").forEach(s => { try { var c = catena(s.trim()); fuori.push({ c: c, peso: peso(c), d: dic }); } catch (x) { } });
  }
  return fuori;
}
var _foglio = { chiave: null, r: [] };
function foglio() {
  var pezzi = [];
  document._tutti().forEach(e => {
    if (e.localName === "style" && media(e.getAttribute("media") || "all")) pezzi.push(e.textContent);
    if (e.localName === "link" && /stylesheet/i.test(e.rel) && !e.disabled && media(e.getAttribute("media") || "all")) { var f = DATI.files[risolvi(e.getAttribute("href") || "")]; if (f) pezzi.push(f); }
  });
  var k = pezzi.join("\u0001");
  if (_foglio.chiave !== k) _foglio = { chiave: k, r: pezzi.reduce((v, p) => regole(p, v), []) };
  return _foglio.r;
}
function calcola(e, nome) {
  var meglio = null, v = null;
  if (nome === "display" && (e.hasAttribute("hidden") || { script: 1, style: 1, template: 1, head: 1, meta: 1, link: 1, title: 1, datalist: 1, noscript: 1 }[e.localName] || e.localName === "dialog" && !e.open || e.localName === "input" && e.type === "hidden")) v = "none";
  foglio().forEach((r, i) => { r.d.forEach(d => { if (d.nome !== nome) return; var q = [d.importante ? 1 : 0, 0, r.peso, i]; if (meglio && confronta(q, meglio) < 0) return; if (!combacia(e, r.c, null)) return; meglio = q; v = d.valore; }); });
  dichiarazioni(e.getAttribute("style") || "").forEach(d => { if (d.nome !== nome) return; var q = [d.importante ? 1 : 0, 1, 0, 0]; if (!meglio || confronta(q, meglio) >= 0) { meglio = q; v = d.valore; } });
  return v;
}
function confronta(a, b) { for (var i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] - b[i]; return 0; }
function siVede(e) {
  var vis = null;
  for (var n = e; n instanceof Elemento; n = n.parentNode) {
    if (/^none$/i.test(calcola(n, "display") || "")) return false;
    if (n.parentNode instanceof Elemento && n.parentNode.localName === "details" && !n.parentNode.open && n.localName !== "summary") return false;
    if (vis === null) { var w = calcola(n, "visibility"); if (w && w !== "inherit") vis = w; }
    var op = calcola(n, "opacity"); if (op !== null && parseFloat(op) === 0) return false;
    if (!n.parentNode) return false;
  }
  return !/^(hidden|collapse)$/i.test(vis || "");
}
function sopra(e) {   // il testo che si vede
  if (e instanceof Testo) return e.data.replace(/[ \t\r\n\f]+/g, " ");
  if (!(e instanceof Elemento)) return "";
  if (e.localName === "br") return "\n";
  if (e.isConnected && /^none$/i.test(calcola(e, "display") || "")) return "";
  if (e.localName === "textarea" || e.localName === "select") return "";
  var t = e.childNodes.map(sopra).join("");
  return /^(p|div|li|ul|ol|h[1-6]|section|article|header|footer|main|tr|table|form|fieldset|nav|aside|figure|dl|dt|dd)$/.test(e.localName) ? "\n" + t + "\n" : /^t[dh]$/.test(e.localName) ? t + "\t" : t;
}

// ---------------------------------------------------------------- leggere e scrivere l'HTML
function decifra(t) { return t.replace(/&(#x[0-9a-f]+|#\d+|[a-z][a-z0-9]*);?/gi, (tutto, n) => { if (n[0] === "#") { var c = /^#x/i.test(n) ? parseInt(n.slice(2), 16) : +n.slice(1); return c ? String.fromCodePoint(c) : tutto; } var v = DATI.entita[n]; return v && (tutto.slice(-1) === ";" || /^(amp|lt|gt|quot|nbsp)$/.test(n)) ? v : tutto; }); }
function scrive(n) {
  if (n instanceof Testo) return n.parentNode && GREZZI[n.parentNode.localName] && n.parentNode.localName !== "title" && n.parentNode.localName !== "textarea" ? n.data : n.data.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/\u00a0/g, "&nbsp;");
  if (n instanceof Commento) return "<!--" + n.data + "-->";
  var a = n.localName ? n.attributes.map(x => " " + x.name + '="' + x.value.replace(/&/g, "&amp;").replace(/"/g, "&quot;") + '"').join("") : "";
  return "<" + n.localName + a + ">" + (VUOTI[n.localName] ? "" : n.childNodes.map(scrive).join("") + "</" + n.localName + ">");
}
var CHIUDE = { li: /^(li)$/, p: /^(p)$/, td: /^(td|th)$/, th: /^(td|th)$/, tr: /^(tr|td|th)$/, option: /^(option)$/, optgroup: /^(option|optgroup)$/, dt: /^(dt|dd)$/, dd: /^(dt|dd)$/, tbody: /^(thead|tbody|tr|td|th)$/, tfoot: /^(tbody|tr|td|th)$/ };
var BLOCCHI = /^(address|article|aside|blockquote|div|dl|fieldset|footer|form|h[1-6]|header|hr|main|nav|ol|p|pre|section|table|ul|details|figure)$/;
var ARGINE = { li: /^(ul|ol|menu)$/, td: /^(table)$/, th: /^(table)$/, tr: /^(table)$/, tbody: /^(table)$/, tfoot: /^(table)$/, option: /^(select|datalist)$/, optgroup: /^(select)$/, dt: /^(dl)$/, dd: /^(dl)$/ };
function leggiHtml(t, radice, intera, dentro) {
  var ora = radice, i = 0;
  function apri(tag) {
    if (intera && ora === document && tag !== "html") { var h = document.documentElement || document.appendChild(new Elemento("html")); ora = h; }
    if (intera && ora.localName === "html" && tag !== "head" && tag !== "body") { if (document.body) ora = document.body; else if (/^(meta|title|link|style|script|base|noscript|template)$/.test(tag) && !document.head) ora = ora.appendChild(new Elemento("head")); else ora = ora.appendChild(new Elemento("body")); }
    if (intera && ora.localName === "head" && !/^(meta|title|link|style|script|base|noscript|template)$/.test(tag)) { if (tag === "body") ora = ora.parentNode; else ora = ora.parentNode.appendChild(new Elemento("body")); }
  }
  function chiudi(re, argine) { var n = ora; while (n && n !== radice && n instanceof Elemento) { if (re.test(n.localName)) { ora = n.parentNode; n = ora; continue; } if (argine && argine.test(n.localName)) return; if (!argine) return; n = n.parentNode; } }
  while (i < t.length) {
    if (t[i] !== "<") { var k = t.indexOf("<", i); if (k < 0) k = t.length; var s = decifra(t.slice(i, k)); i = k; if (ora === document || ora.localName === "html" || (ora.localName === "head" && intera)) { if (!s.trim()) continue; apri("#testo"); } ora.appendChild(new Testo(s)); continue; }
    if (t.substr(i, 4) === "<!--") { var f = t.indexOf("-->", i + 4); if (f < 0) f = t.length; ora.appendChild(new Commento(t.slice(i + 4, f))); i = f + 3; continue; }
    if (/^<[!?]/.test(t.substr(i, 2))) { i = t.indexOf(">", i) + 1 || t.length; continue; }
    var c = /^<\/([a-zA-Z][\w:-]*)[^>]*>/.exec(t.slice(i, i + 200));
    if (c) { i += c[0].length; var nome = c[1].toLowerCase(), n = ora; if (nome === "body" || nome === "html") continue; while (n instanceof Elemento && n !== radice && n.localName !== nome) n = n.parentNode; if (n instanceof Elemento && n !== radice) ora = n.parentNode; continue; }
    var a = /^<([a-zA-Z][\w:-]*)/.exec(t.slice(i, i + 80));
    if (!a) { ora.appendChild(new Testo("<")); i++; continue; }
    i += a[0].length;
    var e = new Elemento(a[1].toLowerCase()), re = /\s*(?:\/(?!>))?\s*([^\s=>\/"']+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?|\s*(\/?>)/y, m;
    re.lastIndex = i;
    while ((m = re.exec(t))) { i = re.lastIndex; if (m[5]) break; var an = m[1].toLowerCase(); if (!e._a.has(an)) e._a.set(an, decifra(m[2] !== undefined ? m[2] : m[3] !== undefined ? m[3] : m[4] !== undefined ? m[4] : "")); }
    if (!m) { i = t.length; }
    var tag = e.localName;
    if (intera && tag === "html") { if (!document.documentElement) { document.appendChild(e); } ora = document.documentElement; continue; }
    if (intera && tag === "body" && document.body) { continue; }
    apri(tag);
    if (BLOCCHI.test(tag)) chiudi(/^p$/, null);
    if (CHIUDE[tag]) chiudi(CHIUDE[tag], ARGINE[tag]);
    ora.appendChild(e);
    if (VUOTI[tag]) continue;
    if (GREZZI[tag]) {
      var fine = new RegExp("</" + tag + "\\s*>", "ig"); fine.lastIndex = i; var z = fine.exec(t), j = z ? z.index : t.length, g = t.slice(i, j); i = z ? j + z[0].length : j;
      if (tag === "textarea" && g[0] === "\n") g = g.slice(1);
      if (g) e.appendChild(new Testo(tag === "title" || tag === "textarea" ? decifra(g) : g));
      if (tag === "script" && intera) copione(e);
      continue;
    }
    ora = e;
  }
}

// ---------------------------------------------------------------- gli script
function risolvi(via) { via = String(via).split(/[?#]/)[0]; try { via = decodeURIComponent(via); } catch (x) { } if (/^[a-z][a-z0-9+.-]*:|^\/\//i.test(via)) return "::fuori"; var v = via[0] === "/" ? [] : DATI.pagina.split("/").slice(0, -1); via.replace(/\\/g, "/").split("/").forEach(x => { if (x === "..") v.pop(); else if (x && x !== ".") v.push(x); }); return v.join("/").toLowerCase(); }
var dopo = [];
function gira(codice, nome) {
  try {
    if (NODE) require("vm").runInThisContext(codice, { filename: nome });
    else G.JJ_dentro(codice + "\n;JJ_dentro = function (JJ_c) { return eval(JJ_c); };");   // col motore di Windows ogni script vede i nomi (let, const) di quelli prima
  } catch (x) { sbaglio(x, nome); }
}
function copione(e) {
  var tipo = (e.getAttribute("type") || "").toLowerCase();
  if (tipo && !/javascript|^module$/.test(tipo)) return;
  var src = e.getAttribute("src"), codice = src !== null ? DATI.files[risolvi(src)] : e.textContent, nome = src !== null ? src : "script della pagina";
  if (codice === undefined) { if (risolvi(src) !== "::fuori") ERRORI.push("manca lo script " + src); else ERRORI.push("script da internet: " + src); return; }
  if (tipo === "module") { dopo.push(() => gira("(function(){'use strict';" + codice + "\n})()", nome)); return; }
  if (src !== null && (e.hasAttribute("defer") || e.hasAttribute("async"))) { dopo.push(() => gira(codice, nome)); return; }
  document.currentScript = e; gira(codice, nome); document.currentScript = null;
}

// ---------------------------------------------------------------- tempo finto
var ORA = 0, conti = 1, coda = [];
function metti(f, ms, ogni, a) { var id = conti++; coda.push({ id: id, quando: ORA + Math.max(0, +ms || 0), f: f, ogni: ogni ? Math.max(1, +ms || 1) : 0, a: a }); return id; }
function passa(ms) {
  var fine = ORA + ms, giri = 0;
  for (;;) {
    var k = -1; coda.forEach((x, i) => { if (x.quando <= fine && (k < 0 || x.quando < coda[k].quando)) k = i; });
    if (k < 0 || ++giri > 3000) break;
    var c = coda[k]; ORA = Math.max(ORA, c.quando);
    if (c.ogni) c.quando += c.ogni; else coda.splice(k, 1);
    try { if (typeof c.f === "function") c.f.apply(window, c.a || []); else (0, eval)(String(c.f)); } catch (x) { sbaglio(x, "setTimeout"); }
  }
  ORA = fine;
}

// ---------------------------------------------------------------- documento e finestra
var NAVIGATO = false, AVVISI = [];
class Documento extends Nodo {
  get nodeType() { return 9; } get nodeName() { return "#document"; }
  get documentElement() { return this.children[0] || null; }
  get head() { var h = this.documentElement; return h ? h.children.filter(e => e.localName === "head")[0] || null : null; }
  get body() { var h = this.documentElement; return h ? h.children.filter(e => e.localName === "body")[0] || null : null; }
  get title() { var t = this.querySelector("title"); return t ? t.text : ""; } set title(v) { var t = this.querySelector("title"); if (t) t.textContent = v; }
  get forms() { var v = this.getElementsByTagName("form"); v.forEach(f => { if (f.name) v[f.name] = f; if (f.id) v[f.id] = f; }); return v; }
  get images() { return this.getElementsByTagName("img"); } get links() { return this.querySelectorAll("a[href]"); } get scripts() { return this.getElementsByTagName("script"); } get styleSheets() { return []; }
  get defaultView() { return window; } get fonts() { return { ready: Promise.resolve() }; } get hidden() { return false; } get visibilityState() { return "visible"; } get location() { return G.location; }
  getElementById(id) { return this._tutti().filter(e => e.id === String(id))[0] || null; }
  createElement(t) { return new Elemento(String(t).toLowerCase()); } createElementNS(_, t) { return new Elemento(String(t).toLowerCase()); }
  createTextNode(t) { return new Testo(String(t)); } createComment(t) { return new Commento(t); } createDocumentFragment() { return new Frammento(); } createEvent() { var e = new Evento(""); e.initEvent = (t, b) => { e.type = t; e.bubbles = !!b; }; return e; }
  importNode(n, f) { return n.cloneNode(f); } write() { ERRORI.push("document.write"); } execCommand() { return false; } hasFocus() { return true; }
}
class Dati {
  constructor(f) { this._v = []; if (f) f.elements.forEach(e => { var n = e.name; if (!n || e.disabled || /^(submit|button|reset|image)$/.test(e.type) || (/^(checkbox|radio)$/.test(e.type) && !e.checked)) return; this._v.push([n, e.value]); }); }
  get(n) { var x = this._v.filter(p => p[0] === n)[0]; return x ? x[1] : null; } getAll(n) { return this._v.filter(p => p[0] === n).map(p => p[1]); } has(n) { return this._v.some(p => p[0] === n); }
  append(n, v) { this._v.push([n, String(v)]); } set(n, v) { this.delete(n); this.append(n, v); } delete(n) { this._v = this._v.filter(p => p[0] !== n); }
  entries() { return this._v[Symbol.iterator](); } keys() { return this._v.map(p => p[0])[Symbol.iterator](); } values() { return this._v.map(p => p[1])[Symbol.iterator](); } forEach(f) { this._v.forEach(p => f(p[1], p[0], this)); } [Symbol.iterator]() { return this.entries(); }
}
function magazzino() { var m = new Map(); return { getItem: k => m.has(String(k)) ? m.get(String(k)) : null, setItem: (k, v) => { m.set(String(k), String(v)); }, removeItem: k => { m.delete(String(k)); }, clear: () => m.clear(), key: i => Array.from(m.keys())[i] || null, get length() { return m.size; } }; }
var document = new Documento(); document.readyState = "loading"; document.activeElement = null; document.cookie = ""; document.currentScript = null;
var window = G;
["addEventListener", "removeEventListener", "dispatchEvent", "_qui"].forEach(n => dai(n, Bersaglio.prototype[n]));
function dai(n, v) { try { Object.defineProperty(G, n, { value: v, writable: true, configurable: true, enumerable: false }); } catch (x) { G[n] = v; } }
dai("_ascolta", {}); dai("window", G); dai("self", G); dai("globalThis", G); dai("parent", G); dai("top", G); dai("document", document);
class Guarda { constructor(f) { this.f = f; } observe() { } unobserve() { } disconnect() { } takeRecords() { return []; } }
var nomi = { Event: Evento, CustomEvent: Evento, InputEvent: Evento, KeyboardEvent: Evento, MouseEvent: Evento, FocusEvent: Evento, SubmitEvent: Evento, PointerEvent: Evento, Node: Nodo, Text: Testo, Element: Elemento, HTMLElement: Elemento, HTMLInputElement: Elemento, HTMLFormElement: Elemento, HTMLSelectElement: Elemento,
  DocumentFragment: Frammento, Document: Documento, FormData: Dati, MutationObserver: Guarda, IntersectionObserver: Guarda, ResizeObserver: Guarda, localStorage: magazzino(), sessionStorage: magazzino(),
  navigator: { language: "it-IT", languages: ["it-IT", "it"], userAgent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36", onLine: true, clipboard: { writeText: () => Promise.resolve() } },
  location: { href: "file:///C:/sito/" + DATI.pagina, protocol: "file:", pathname: "/C:/sito/" + DATI.pagina, search: "", hash: "", host: "", hostname: "", origin: "null", reload() { NAVIGATO = true; }, assign() { NAVIGATO = true; }, replace() { NAVIGATO = true; } },
  history: { pushState() { }, replaceState() { }, back() { }, length: 1, state: null }, screen: { width: 1280, height: 800 }, innerWidth: 1280, innerHeight: 800, devicePixelRatio: 1, scrollX: 0, scrollY: 0, pageYOffset: 0, scrollTo() { }, scrollBy() { }, print() { }, open() { return null; }, close() { },
  alert: t => { AVVISI.push(String(t)); }, confirm: t => { AVVISI.push(String(t)); return true; }, prompt: t => { AVVISI.push(String(t)); return null; },
  matchMedia: q => ({ matches: media(q), media: q, addEventListener() { }, removeEventListener() { }, addListener() { } }), getComputedStyle: e => new Proxy({ getPropertyValue: n => calcola(e, n) || "" }, { get: (o, n) => typeof n !== "string" ? undefined : n in o ? o[n] : calcola(e, trattini(n)) || (n === "display" ? "block" : n === "visibility" ? "visible" : "") }),
  setTimeout: function (f, ms) { return metti(f, ms, false, Array.prototype.slice.call(arguments, 2)); }, setInterval: function (f, ms) { return metti(f, ms, true, Array.prototype.slice.call(arguments, 2)); }, clearTimeout: id => { coda = coda.filter(x => x.id !== id); }, clearInterval: id => { coda = coda.filter(x => x.id !== id); },
  requestAnimationFrame: f => metti(() => f(ORA), 16), cancelAnimationFrame: id => { coda = coda.filter(x => x.id !== id); }, requestIdleCallback: f => metti(() => f({ timeRemaining: () => 10, didTimeout: false }), 1), fetch: () => Promise.reject(new TypeError("Failed to fetch")),
  CSS: { escape: s => String(s).replace(/[^\w-]/g, "\\$&"), supports: () => true }, console: { log() { }, info() { }, warn() { }, debug() { }, table() { }, error() { }, group() { }, groupEnd() { } }, Image: function () { return new Elemento("img"); }, Option: function (t, v) { var o = new Elemento("option"); o.textContent = t; if (v !== undefined) o.setAttribute("value", v); return o; } };
var veroSubito = G.setImmediate, veroFuori = NODE ? process.stdout : null;
Object.keys(nomi).forEach(n => dai(n, nomi[n]));
// quello che in un browser non c'e': se la pagina lo usa, deve rompersi come si romperebbe li'
if (NODE) { ["process", "Buffer", "module", "exports", "global", "setImmediate", "clearImmediate"].forEach(n => { try { delete G[n]; } catch (x) { } }); }

// ---------------------------------------------------------------- le mani: quello che fa una persona
function premiVero(e) {
  if (e.disabled) return;
  var t = e.type, prima = e.checked, spunta = e.localName === "input" && (t === "checkbox" || t === "radio");
  if (spunta) e.checked = t === "radio" ? true : !prima;
  var ev = new Evento("click", { bubbles: true });
  if (!e.dispatchEvent(ev)) { if (spunta) e.checked = prima; return; }
  if (spunta) { if (e.checked !== prima) { e.dispatchEvent(new Evento("input", { bubbles: true })); e.dispatchEvent(new Evento("change", { bubbles: true })); } return; }
  var b = e.closest("button,input"), f = b && b.form;
  if (f && (b.type === "submit" || b.type === "image") && !b.disabled) f.requestSubmit(b); else if (f && b.type === "reset") f.reset();
  var l = e.closest("label"); if (l && !e.closest("input,select,textarea,button") && l.control) premiVero(l.control);
  var s = e.closest("summary"); if (s && s.parentNode.localName === "details") s.parentNode.open = !s.parentNode.open;
}
function trova(x) { var e = typeof x === "string" ? document.querySelector(x) : x; if (!e) throw new Error("nella pagina non c'e' " + x); return e; }
function corto(e) { return e && { tag: e.localName, id: e.id, tipo: e.type, nome: e.name, testo: e.textContent.replace(/\s+/g, " ").trim().slice(0, 200), visibile: siVede(e) }; }
var mani = {
  premi: x => { premiVero(trova(x)); },
  scrivi: (x, t) => { var e = trova(x); e.focus(); t = String(t); var v = e.type === "number" ? t.replace(",", ".") : t; e.dispatchEvent(new Evento("keydown", { bubbles: true, key: t.slice(-1) })); e.value = v; e.dispatchEvent(new Evento("input", { bubbles: true, data: t })); e.dispatchEvent(new Evento("keyup", { bubbles: true, key: t.slice(-1) })); e._cambiato = true; },
  esci: x => { var e = trova(x); if (e._cambiato) { e._cambiato = false; e.dispatchEvent(new Evento("change", { bubbles: true })); } e.blur(); },
  scegli: (x, v) => { var e = trova(x); e.value = v; if (e.value !== String(v)) { var k = e.options.map(o => o.text.toLowerCase()).indexOf(String(v).toLowerCase()); if (k < 0) throw new Error("nell'elenco non c'e' " + v); e.selectedIndex = k; } e.dispatchEvent(new Evento("input", { bubbles: true })); e.dispatchEvent(new Evento("change", { bubbles: true })); },
  spunta: (x, si) => { var e = trova(x); if (e.checked !== !!si) premiVero(e); },
  invio: x => { var e = trova(x), k = new Evento("keydown", { bubbles: true, key: "Enter" }); if (e.dispatchEvent(k) && e.form && e.localName === "input") { var b = e.form.elements.filter(q => q.type === "submit")[0]; if (b) premiVero(b); else e.form.requestSubmit(); } },
  testo: x => { var e = typeof x === "string" ? document.querySelector(x) : x; return e ? sopra(e).replace(/[ \t]*\n\s*/g, "\n").trim() : null; },
  si_vede: x => { var e = typeof x === "string" ? document.querySelector(x) : x; return !!e && siVede(e); },
  quali: s => document.querySelectorAll(s).map(corto), navigato: () => NAVIGATO, avvisi: () => AVVISI.slice(), tutta: () => document.documentElement.outerHTML
};
if (!NODE) dai("JJ_dentro", eval);
dai("JJ", mani);   // un nome solo, che le pagine non usano

// ---------------------------------------------------------------- si parte
function esce(v) { var t = "@@ESITO@@" + JSON.stringify(v).replace(/[\u007f-\uffff]/g, c => "\\u" + ("000" + c.charCodeAt(0).toString(16)).slice(-4)); if (veroFuori) veroFuori.write(t); else WScript.Echo(t); }
leggiHtml(DATI.files[DATI.pagina] || "", document, true, "");
dopo.forEach(f => f());
document.readyState = "interactive"; document.dispatchEvent(new Evento("DOMContentLoaded", { bubbles: true }));
document.readyState = "complete"; window.dispatchEvent(new Evento("load"));
var valori = [];
function passo(p) { try { var v = NODE ? (0, eval)(p) : G.JJ_dentro(p); valori.push(v === undefined ? null : v); } catch (x) { ERRORI.push("passo " + p + ": " + x.message); valori.push(null); } }
if (veroSubito) {
  var respiro = () => new Promise(f => veroSubito(f));
  (async function () { await respiro(); passa(1000); await respiro(); for (var i = 0; i < DATI.passi.length; i++) { passo(DATI.passi[i]); await respiro(); passa(1500); await respiro(); } esce({ valori: valori, errori: ERRORI }); })();
} else { passa(1000); DATI.passi.forEach(p => { passo(p); passa(1500); }); esce({ valori: valori, errori: ERRORI }); }
})();
"""
