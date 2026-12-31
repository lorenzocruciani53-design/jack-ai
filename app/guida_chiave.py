"""«1 Copia → 2 Incolla → 3 Salva», coi clic dell'utente: una chiave da un sito a un altro (31/12/2026).

Chi scrive «fammi vedere dove clicco per mettere la chiave di OpenRouter su Render» vuole farlo lui. La guida e' quella di sempre (guida.py), fatta due volte in due schede: nel primo sito finche' non
ha copiato la chiave, nel secondo finche' non l'ha incollata e salvata. I tre gesti che contano si vedono grandi, col loro numero; quelli in mezzo (entrare, aprire un menu) restano piccoli.
La chiave passa dagli appunti dell'utente: Jack non la legge e non la ripete. Chi la chiede a Jack («prendi la chiave da OpenRouter e mettila su Render») non passa di qui: fa tutto lui."""
from __future__ import annotations

import re
from dataclasses import replace

from . import guida, rischi
from . import guida_strade as strade

piano = guida.piano
CREARLA, METTERLA = "creare una chiave API", "aggiungere una variabile d'ambiente"
NOMI = {1: "copia", 2: "incolla", 3: "salva"}   # come si chiama ogni passo, qui e nel pannello (static/pannello-browser.js)
GESTI = {"copia": 1, "incolla": 2, "salva": 3}  # il gesto grande di ogni passo
_COPIA = re.compile(r"^(?:copia\w*|copy|kopieren|copier|copiar)\b(?!.{0,24}\b(?:cod(?:e|ice)|snippet|command|comando|prompt|link|url|indirizzo|id|email|e-mail|nome|name|markdown|pagina|page)\b)")
_LA_CHIAVE = re.compile(r"\b(?:chiav[ei]|keys?|tokens?|secrets?|segret[oa]|clave|cle|schlussel|chave|credenzial[ei]|credentials?)\b")
_UN_CODICE = "(un codice lungo)"   # una chiave scritta per intero, come la racconta il PC (pc_guida.CODICE)
_A_PUNTINI = re.compile(r"[•●∙·*]{3,}|\.{3}|…|\bx{4,}")   # «sk-or-v1-9a1…f3»: una chiave vecchia, che il sito non fa piu' vedere intera
_VALORE = re.compile(r"\b(?:values?|valor[ei]?|valeur|wert)\b")
_SOLO_LEI = re.compile(r"^(?:(?:il |la |your |new |tuo |tua |nuovo |nuova )*(?:secret|segreto|token|api ?key|chiave(?: api| segreta)?)|(?:api|access|secret) (?:key|token))(?: value)?\W*$")
_NOME = re.compile(r"\b(?:key|name|nome|variable|variabile|chiave|nombre|nom|clave|schlussel|label|etichetta)\b")
_SI_CHIAMA = re.compile(r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b")   # «OPENROUTER_API_KEY», se l'ha detto lui


def _dice(v: dict) -> list[str]:
    """«NAME_OF_VARIABLE», scritto dentro al campo, sono tre parole."""
    return [x.replace("_", " ") for x in guida.nomi(v)]


class Chiave(guida.Guida):
    copia_i_valori = False   # il nome da riscrivere si vede e basta: un tasto «Copia» li' accanto metterebbe quello negli appunti, al posto della chiave

    def __init__(self, *a, segna, scrive: bool = False, prima: "guida.Guida | None" = None, **k):
        """segna: quanti passi sono fatti, per il pannello (passi_chiave.segna). scrive: i nomi, che non sono segreti, li scrive Jack."""
        super().__init__(*a, prima=prima, **k)
        self.segna, self.scrive, self.fatta, self.di_la, self.ripresa, self.da, self.la = segna, scrive, 0, False, False, self.r.sito, self.r.porta_a[0]
        self.obiettivo, self.strada = CREARLA, strade.strada(CREARLA)   # una di quelle che ha gia' non si puo' quasi mai ricopiare
        if isinstance(prima, Chiave) and prima.di_la:   # si riprende dal secondo sito
            self._passa_di_la()
            self.fatta, self.di_la, self.ripresa = max(prima.fatta, 1), True, True
        self.detta_al_pannello, self.sta_salvando = -1, False
        self._dillo_al_pannello()

    # -------------------------------------------------------------- a che passo si e'
    def _dillo_al_pannello(self) -> None:
        if self.fatta != self.detta_al_pannello:
            self.detta_al_pannello = self.fatta
            self.segna(self.fatta)

    def quale(self, p: guida.Passo) -> int:
        """Di che passo fa parte: quelli dopo di lui il PC li ha gia', e non sono ancora fatti."""
        return p.tappa or min(self.fatta + 1, 3)

    def _come_si_legge(self, p: guida.Passo) -> str:
        return f"{self.quale(p)} · {self.d(NOMI[self.quale(p)])}"

    def per_il_pc(self, p: guida.Passo, quale: int) -> dict:
        d = super().per_il_pc(p, quale)
        if not p.grande:
            d.pop("tappa", None)   # il pianeta col numero e' per i tre gesti grandi: gli altri dicono di che passo fanno parte
        return d | {"passo": self._come_si_legge(p)}

    def _racconta(self, p: guida.Passo) -> None:
        super()._racconta(p)
        if not self.fa_jack:
            self.mani.dire(f"{self.quale(p) if p.grande else self._come_si_legge(p)} · {p.testo}")   # «1 · Copia la chiave», «1 · Copia · Clicca «Create API Key»»

    def _segna(self, p: guida.Passo, r: dict) -> None:
        super()._segna(p, r)
        self.fatta = max(self.fatta, GESTI.get(p.cosa, 0))
        self._dillo_al_pannello()

    def tocca_a_me(self, p: guida.Passo) -> bool:
        """I nomi li scrive Jack: non sono segreti, e se quello della variabile lo copiasse lui negli appunti non ci sarebbe piu' la chiave. I clic li ha chiesti lui."""
        return self.scrive and p.cosa == "campo" and p.fai == "scrivi" and bool(p.valore and p.numero) and p.chiave not in self.non_fatti or super().tocca_a_me(p)

    async def prosegue(self, p: guida.Passo, r: dict):
        """Dopo «Copia» la pagina resta com'era, dopo aver incollato quasi, e certi siti salvano senza dire niente: non vuol dire che non e' successo niente."""
        if p.cosa in GESTI and r.get("esito") == "fatto":
            r = {**r, "vuoto": False, **({"lavora": False} if p.cosa != "salva" else {})}
        return await super().prosegue(p, r)

    # -------------------------------------------------------------- che cosa si fa vedere
    async def scegli(self, vista: guida.Vista):
        passi = await super().scegli(vista)
        self._dillo_al_pannello()   # qui, e non in _da_mettere: quella puo' girare in un altro filo
        return passi

    def _a_modo_suo(self, vista: guida.Vista):
        return self._da_mettere(vista) if self.di_la else self._da_copiare(vista) or self._che_nome(vista) or self._si_vede(vista)

    def _grande(self, n: int, v: dict, cosa: str, testo: str, perche: str, **altro) -> guida.Passo:
        p = self.su(n, v, cosa, **altro)
        p.testo, p.perche, p.fallo, p.grande, p.tappa, p.solo_tu = self.d(testo), perche, "", True, GESTI[cosa], cosa != "salva"
        p.copia, p.incolla = cosa == "copia", cosa == "incolla"
        return p

    @property
    def creata(self) -> bool:
        """Ha gia' premuto «Create API key», in questa guida."""
        return any(self.strada.livelli[0].match(piano(p.nome)) for p in self.fatti)

    def _da_copiare(self, vista: guida.Vista) -> list[guida.Passo]:
        """La chiave e' qui, e c'e' il pulsante che la copia. Quasi tutti la fanno vedere una volta sola, in un riquadro, appena creata: nell'elenco di quelle vecchie si copierebbe un nome, o un pezzo coperto dai puntini."""
        copiano = [(n, v) for n, v in vista.voci if v.get("t") in ("pulsante", "link") and guida.si_puo(v) and any(_COPIA.match(x) for x in guida.nomi(v))]
        if vista.davanti:
            copiano = [x for x in copiano if x[1].get("d")] if _LA_CHIAVE.search(piano(f"{vista.davanti_dice} {vista.capo}")) else []
        elif not _LA_CHIAVE.search(piano(" ".join([vista.capo, vista.titolo, *vista.titoli]))) or not self.creata and any(self.strada.livelli[0].match(x) for _n, v in vista.voci if guida.si_puo(v) for x in guida.nomi(v)):
            copiano = []
        else:
            copiano = [x for x in copiano if not _A_PUNTINI.search(str(x[1].get("g") or ""))]
        sue = [x for x in copiano if _LA_CHIAVE.search(piano(f"{' '.join(guida.nomi(x[1]))} {x[1].get('g') or ''}"))] or copiano
        if not sue:
            return []
        n, v = sue[0]
        p = self._grande(n, v, "copia", "copia la chiave", self.d("quale chiave") if len(sue) > 1 else self.d("clicca", self._chi(v)) if guida.letto(v) else self.d("quella icona"))
        if len(sue) > 1:
            p.numeri = tuple(n for n, _v in sue[:12])
        return [p]

    def _si_vede(self, vista: guida.Vista) -> list[guida.Passo]:
        """Appena creata e' scritta li', nel riquadro o nella pagina (il PC dice solo che c'e' un codice lungo), senza un pulsante per copiarla."""
        detto = vista.davanti_dice if vista.davanti else str(vista.pagina.get("testo") or "")
        return [self._a_mano(vista)] if self.creata and _UN_CODICE in detto and _LA_CHIAVE.search(piano(f"{detto} {vista.capo}")) else []

    def _a_mano(self, vista: guida.Vista) -> guida.Passo:
        """Creata, e un pulsante per copiarla non si vede: la seleziona lui."""
        return guida.Passo(fai="tu", testo=self.d("copia la chiave"), perche=self.d("selezionala", self._tasti("C")), cosa="copia", avanti=True, solo_tu=True, grande=True, tappa=1, copia=True, url=vista.url, schermo=vista.schermo)

    def _tasti(self, lettera: str) -> str:
        return f"{'Cmd' if self.vista.pc[0] == 'mac' else 'Ctrl'} + {lettera}"

    def _campi_qui(self, vista: guida.Vista) -> list[tuple[int, dict]]:
        return [(n, v) for n, v, q in self._campi(vista) if q in ("", "nome", "password", "segreto") and (v.get("d") or not vista.davanti)]

    def _che_nome(self, vista: guida.Vista) -> list[guida.Passo]:
        """Per crearla il sito vuole un nome, che serve solo a riconoscerla nell'elenco: si propone quello del sito dove va."""
        if not (self.creata and _LA_CHIAVE.search(piano(" ".join([vista.davanti_dice, vista.capo, vista.titolo]))) or self.strada.livelli[0].match(piano(vista.davanti or vista.capo))):
            return []
        nome = next(((n, v) for n, v in self._campi_qui(vista) if v.get("t") == "campo di testo" and any(_NOME.search(x) for x in _dice(v))), None)
        if not nome or guida.pieno(nome[1]) or strade.facoltativo(guida.nomi(nome[1])):
            return []
        manda = self._manda(vista, nome[0], strade.MANDA_QUESTO, spento=True)
        return [self.su(*nome, "campo", valore=self.la, motivo=self.d("solo un nome")), *([self.su(*manda, "manda", fai="clicca")] if manda else [])]

    def _dove_va(self, vista: guida.Vista) -> tuple[tuple[int, dict], tuple[int, dict] | None] | None:
        """Il campo della chiave, ancora vuoto, e quello del nome che gli sta accanto: «Key» e «Value», «Name» e «Secret», o «API key» da solo."""
        campi = self._campi_qui(vista)
        quali = [i for i, (_n, v) in enumerate(campi) if any(_VALORE.search(x) for x in _dice(v))] or [i for i, (_n, v) in enumerate(campi) if any(_SOLO_LEI.match(x) for x in _dice(v))]
        for i in quali:
            if not guida.pieno(campi[i][1]):
                return campi[i], self._il_suo_nome(campi, i, quali)
        return None

    @staticmethod
    def _il_suo_nome(campi: list[tuple[int, dict]], i: int, quali: list[int]) -> tuple[int, dict] | None:
        """Il campo del nome che va con quella chiave. Quasi sempre sta prima; dove sta dopo, ci sta in tutte le righe (31/12/2026: due campi accanto raccontati al contrario, e «Salva» restava spento)."""
        def nome(j: int) -> bool:
            return 0 <= j < len(campi) and j not in quali and any(_NOME.search(x) for x in _dice(campi[j][1]))
        verso = next((v for v in (-1, 1) if all(nome(k + v) for k in quali)), None) or next((v for v in (-1, 1) if nome(i + v)), None)
        return campi[i + verso] if verso else None

    def _da_mettere(self, vista: guida.Vista):
        dove = self._dove_va(vista)
        if self.fatta == 2 and self.ripresa and dove:   # la pagina intanto si e' ricaricata, e quello che aveva incollato non c'e' piu'
            self.fatta = 1
        self.ripresa = False
        if self.fatta >= 2:
            qui = self._incollata_qui(vista) if self.fatta == 2 else None
            return [*self._manca_ancora(vista, qui), *self._salva(vista, qui)] if self.fatta == 2 else []
        if not dove:
            return []
        if guida.non_protetta(vista):
            return guida.Fine(self.dice("non protetto", vista.casa))
        (n, v), nome = dove
        qui = self._grande(n, v, "incolla", "incolla qui", self.d("premi", self._tasti("V")), fai="scrivi")
        return [*([self.su(*nome, "campo", valore=self.come_si_chiama, motivo=self.d("di solito"))] if nome and not guida.pieno(nome[1]) else []), qui, *self._salva(vista, n)]

    def _manca_ancora(self, vista: guida.Vista, qui: int | None) -> list[guida.Passo]:
        """Incollata, e «Salva» e' ancora spento: il sito vuole anche il nome, o un altro campo. «Clicca Salva», li', non lo farebbe nessuno."""
        salva = next((v for p in self._salva(vista, qui) for n, v in vista.voci if n == p.numero), None)
        if not salva or "spento" not in guida._stati(salva):
            return []
        campi = self._campi_qui(vista)
        i = next((i for i, (n, _v) in enumerate(campi) if n == qui), None)
        nome = None if i is None else self._il_suo_nome(campi, i, [i])
        if nome and not guida.pieno(nome[1]):
            return [self.su(*nome, "campo", valore=self.come_si_chiama, motivo=self.d("di solito"))]
        return [p for p in self.mancano(vista) if p.numero != qui]

    def _incollata_qui(self, vista: guida.Vista) -> int | None:
        """Il campo dove l'ha incollata, se in questa pagina c'e' ancora."""
        p = next((p for p in reversed(self.fatti) if p.cosa == "incolla"), None)
        stessi = [n for n, v in self._campi_qui(vista) if p and str(v.get("n") or "") == p.nome]
        return stessi[min(p.posto or 0, len(stessi) - 1)] if stessi else None

    def _salva(self, vista: guida.Vista, campo: int | None) -> list[guida.Passo]:
        """Il pulsante che la salva davvero: «Save», anche se sta in alto; se no il primo dopo il campo, «Add secret». Finche' il campo e' vuoto puo' essere spento. campo: quello della chiave, None se non c'e' piu'."""
        posto = {n: i for i, (n, _v) in enumerate(vista.voci)}
        li = posto.get(campo, len(posto))
        buoni = [(-quanto, v["t"] != "pulsante", posto[n] < li, posto[n], n, v) for n, v in vista.voci if v.get("t") in ("pulsante", "link") and not v.get("sotto") and (v.get("d") or not vista.davanti)
                 and (quanto := strade.la_salva(guida.nomi(v))) and (quanto > 1 or posto[n] > li)]
        if not buoni:
            return []
        n, v = min(buoni, key=lambda x: x[:4])[4:]
        return [self._grande(n, v, "salva", "salva", self.d("clicca", self._chi(v)), fai="clicca")]

    @property
    def come_si_chiama(self) -> str:
        """Il nome della variabile: quello che ha detto lui, o quello che si usa di solito («OPENROUTER_API_KEY»)."""
        detto = _SI_CHIAMA.search(str(self.r.sue or ""))
        return detto[0] if detto else re.sub(r"\W+", "_", strade.piano(re.sub(r"(?i)\.(?:com|it|io|ai|org|net|dev|app)$", "", self.da)).upper()).strip("_") + "_API_KEY"

    # -------------------------------------------------------------- quando e' finita
    def arrivata(self, vista: guida.Vista, cambi: list[str] | None = None, detto_dall_ai: bool = False) -> guida.Fine | None:
        if not self.di_la:
            if self.fatta:
                return self.bene("")   # copiata: si va nel secondo sito (_e_dopo)
            if self._da_copiare(vista) or self._che_nome(vista) or self._si_vede(vista):
                return None
            fine = super().arrivata(vista, cambi, detto_dall_ai)
            return replace(fine, debole=True) if fine and fine.bene else fine   # «Chiave creata», e il riquadro con la chiave puo' arrivare un attimo dopo
        if self.fatta < 2:
            fine = super().arrivata(vista, cambi, detto_dall_ai)
            return None if fine and fine.bene else fine   # finche' non e' incollata non e' finita, qualunque cosa dica la pagina
        if self.fatta == 2:   # niente da premere: certi siti salvano da soli, altri hanno il pulsante piu' in la'
            return None if self._salva(vista, self._incollata_qui(vista)) else guida.Fine(self.dice("chiave incollata", self.da, self.la), bene=True, debole=True)
        if self._conferma(vista):   # «Vuoi ripartire adesso?»
            return None
        fine = super().arrivata(vista, cambi, detto_dall_ai)
        if fine and not fine.bene:
            self.fatta = 2   # il sito dice di no: nel pannello «3 · Salva» e' ancora da fare
            self._dillo_al_pannello()
            return fine
        salva = next(p for p in reversed(self.fatti) if p.cosa == "salva")
        ancora = next((v for _n, v in vista.voci if guida.nomi(v) and piano(v.get("n")) == piano(salva.nome) and not v.get("sotto")), None)   # anche spento: vuol dire che sta salvando
        self.sta_salvando = bool(ancora) and "spento" in guida._stati(ancora)
        if fine and not fine.debole or not ancora:
            nome = next((p.valore for p in reversed(self.fatti[self.da_qui:]) if p.cosa == "campo" and p.mio), "")
            return self.bene(" ".join([self.dice("chiave passata", self.da, self.la), *([self.dice("si chiama", nome)] if nome else [])]))
        return guida.Fine(self.dice("chiave salvata", self.da, self.la, guida.corto(salva.nome)), bene=True, debole=True)   # il modulo e' ancora li' com'era

    async def _ancora_un_attimo(self, fine: guida.Fine) -> guida.Vista | guida.Fine:
        """Premuto «Save», il pulsante si spegne finche' il sito non ha finito: «Fatto» si dice dopo, quando si vede com'e' andata (31/12/2026: lo diceva mezzo secondo prima)."""
        for _ in range(8):
            dopo = await super()._ancora_un_attimo(fine)
            if not self.sta_salvando or not isinstance(dopo, guida.Fine) or not dopo.debole:
                break
            fine = dopo
        return dopo

    def _e_dopo(self, fine: guida.Fine) -> bool | guida.Fine:
        if self.prima_di_deviare or self.di_la:
            return super()._e_dopo(fine)
        if not self.fatta:
            self.scelta_pronta = [self._a_mano(self.dopo or self.vista)]
        return True

    def _passa_di_la(self) -> None:
        """Il secondo sito e' un'altra guida, che comincia da capo. I passi gia' fatti restano, per la risposta."""
        self.obiettivo, self.strada = METTERLA, strade.strada(METTERLA)
        self.r = replace(self.r, sito=self.la, url=strade.casa_giusta(self.r.porta_a[1], METTERLA), cerca="", obiettivo=METTERLA)

    async def _da_qui_si_va(self):
        if self.scelta_pronta:
            return await self.guarda()
        if self.di_la:
            return await super()._da_qui_si_va()
        await self.mani.usa("fine", testo=self.d("copiata"))   # da qui quella pagina e' sua: il secondo sito si apre in un'altra scheda, e la chiave resta li' se la deve ricopiare
        self._passa_di_la()
        self.di_la, self.da_qui, self.prima_url, self.apre, self.torna_a = True, len(self.fatti), "", None, ""
        self.entrato = self.accesso_mandato = self.nella_posta = False
        self.vani, self.gia, self.da_evitare, self.suggeriti = set(), {}, [], []
        self.vista = self.vista_prima = self.vista_voluta = guida.Vista(None)
        self.mani.dire(self.dice("apro", self.la))
        return await self._apri(self.r.url)

    def siti(self) -> list[str]:
        """A riprenderla si torna nel sito dove si era, non in quello della chiave."""
        return [x] if self.di_la and (x := rischi.casa(self.r.url)) else super().siti()

    def risposta(self, fine: guida.Fine, pulsanti: bool = True) -> str:
        """Nella pagina «Incolla qui» basta: in chat si dice dove."""
        detti = {"copia": self.d("copiata da", self.da), "incolla": self.d("incollata su", self.la), "salva": self.d("salvata su", self.la)}
        self.fatti = [replace(p, testo=detti[p.cosa]) if p.cosa in detti else p for p in self.fatti]
        return super().risposta(fine, pulsanti)
