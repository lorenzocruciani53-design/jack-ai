"""Le voci di una riga scritte in ordine sparso, col numero in fondo: la riga è quella lo stesso (foglio._con_la_chiave_davanti, 2/1/2027). Nomi inventati."""
import datetime
import io
import time

import openpyxl
from casa_finta import fine, ver

from app import foglio, pronti_fogli

NOMI = ["Numero", "Che cosa", "Dove", "Di chi è", "Telefono"]
RIGHE = [[1, "Ombrello", "ingresso", None, None], [2, "Occhialini", "vasca", None, None], [3, "Accappatoio", "docce", None, None], [4, "Borraccia", "vasca", "Bruna Ferri", "310"], [5, "Ciabatte", "docce", None, None], [6, "Occhialini", "vasca", None, None]]


def libro(nomi=NOMI, righe=RIGHE) -> bytes:
    wb, b = openpyxl.Workbook(), io.BytesIO()
    for r in (nomi, *righe):
        wb.active.append(r)
    wb.save(b)
    return b.getvalue()


def dopo(righe, dati=None, **k):
    try:
        nuovo, es = foglio.fai(dati or libro(), "trovati.xlsx", {"che": "compila", "righe": righe, **k})
    except foglio.Errore as e:
        return str(e)
    except Exception as e:   # GiaCosi: niente da cambiare
        return f"{type(e).__name__}: {e}"
    return [[c.value for c in r] for r in openpyxl.load_workbook(io.BytesIO(nuovo)).active.iter_rows(min_row=2)]


v = dopo([{"Numero": "1", "Di chi è": "Rita Bassi", "Telefono": "301"}, {"Di chi è": "Greta Villa", "Numero": "3", "Telefono": "309"}, {"Telefono": "310", "Di chi è": "Bruna Ferri", "Numero": "5"}, {"Telefono": "303", "Di chi è": "Ada Conti", "Numero": "6"}])
ver([r[3:] for r in v] == [["Rita Bassi", "301"], [None, None], ["Greta Villa", "309"], ["Bruna Ferri", "310"], ["Bruna Ferri", "310"], ["Ada Conti", "303"]], "ognuno nella sua riga, anche chi ne ha due", v)
ver([r[0] for r in v] == [1, 2, 3, 4, 5, 6], "i numeri non si toccano", v)
v = dopo([{"Di chi è": "Greta Villa", "Telefono": "309", "Numero": 3}, {"Di chi è": "Ada Conti", "Telefono": "303", "Numero": 6}])
ver(v[2][3:] == ["Greta Villa", "309"] and v[5][3:] == ["Ada Conti", "303"], "sempre in fondo, e il posto è vuoto", v)
QUOTE = libro(["Nome", "Quota", "Pagato"], [["Ferri Anna", 50, None], ["Conti Ugo", 60, "sì"], ["Villa Lia", 70, None]])
v = dopo([{"Nome": "Bassi Rita", "Quota": 50, "Pagato": "sì"}], QUOTE)
ver(isinstance(v, str) and "Bassi Rita" in v, "chi non c'è non c'è: non prende il posto di chi ha la stessa quota", v)
v = dopo([{"Nome": "Ferri Anna", "Pagato": "sì"}, {"Nome": "Villa Lia", "Pagato": "sì"}], QUOTE)
ver([r[2] for r in v] == ["sì", "sì", "sì"], "quando va già bene non cambia niente", v)
v = dopo([{"Nome": "Ferri Anna", "Pagato": "sì"}, {"Nome": "Bassi Rita", "Pagato": "sì"}], QUOTE)
ver([r[0] for r in v] == ["Ferri Anna", "Conti Ugo", "Villa Lia"] and v[0][2] == "sì" and v[2][2] is None, "uno solo che manca: gli altri sì", v)
v = dopo([{"Pagato": "no", "Nome": "Conti Ugo"}, {"Nome": "Villa Lia", "Pagato": "sì"}], QUOTE)
ver([r[2] for r in v] == [None, "no", "sì"] and [r[0] for r in v] == ["Ferri Anna", "Conti Ugo", "Villa Lia"], "sparse, e una casella da cambiare", v)
v = dopo([{"quale": "Villa Lia", "Pagato": "sì"}], QUOTE)
ver(v[2][2] == "sì", "con «quale» comanda lui", v)

# quello che aveva trovato il revisore (2/1/2027): mai nella riga di un altro
v = dopo([{"Nome": "Ferri Anna", "Quota": 50, "Pagato": "sì"}, {"Nome": "Bassi Rita", "Quota": 60, "Pagato": "sì"}, {"Pagato": "sì", "Nome": "Villa Lia", "Quota": 70}], libro(["Nome", "Quota", "Pagato"], [["Ferri Anna", 50, None], ["Conti Ugo", 60, None], ["Villa Lia", 70, None]]))
ver("Bassi Rita" in v if isinstance(v, str) else v[1][0] == "Conti Ugo" and v[1][2] is None, "la riga di Conti Ugo non diventa di Bassi Rita", v)
v = dopo([{"Di chi è": "Greta Villa", "Che cosa": "Accappatoio", "Dove": "ingresso"}], libro(["Dove", "Che cosa", "Di chi è"], [["ingresso", "Ombrello", None], ["docce", "Accappatoio", None], ["vasca", "Occhialini", None]]))
ver(isinstance(v, str) or v[0] == ["ingresso", "Ombrello", None], "l'ombrello resta un ombrello", v)
v = dopo([{"Nome": "Bassi Rita", "Importo": 50, "Ricevuta": "n. 12"}], libro(["Nome", "Importo", "Ricevuta"], [["Ferri Anna", 20, "n. 10"], [None, 50, None], ["Villa Lia", 30, "n. 11"]]))
ver(isinstance(v, str) or v[1] == [None, 50, None], "l'offerta anonima resta anonima", v)
v = dopo([{"Numero": 1, "Nome": "Ferri Anna", "Quota": 5}, {"Nome": "Conti Ugo", "Numero": 2, "Quota": 6}], libro(["Numero", "Nome", "Quota"], [[1, "Ferri Anna", None], [2, "Conti Ugo (papà di Lia)", None], [3, "Villa Lia", None]]))
ver(isinstance(v, str) or v[1][1] == "Conti Ugo (papà di Lia)", "il nome più lungo non si perde", v)
v = dopo([{"Prodotto": "Pane", "Prezzo": 3}, {"Prezzo": 4, "Prodotto": "Latte"}], libro(["Prezzo", "Prodotto"], [[2, "Pane"], [3, "Latte"], [4, "Uova"]]))
ver(v == [[3, "Pane"], [4, "Latte"], [4, "Uova"]], "il prezzo cambia, il prodotto no", v)
v = dopo([{"Data": "05/11/2026", "Resa": 17.1}, {"Resa": 15, "Data": "19/11/2026"}, {"Resa": 14.2, "Data": "28/11/2026"}], libro(["Data", "Km", "Resa"], [[datetime.datetime(2026, 11, 5), 10, None], [datetime.datetime(2026, 11, 19), 20, None], [datetime.datetime(2026, 11, 28), 30, None]]))
ver([r[2] for r in v] == [17.1, 15, 14.2], "le righe si trovano anche con la data", v)
t0 = time.time()
grande = libro(["Nome", "Codice", "Quota", "Pagato"], [[f"Persona {x:04}", f"C{x:04}", x % 7 * 10, None] for x in range(2000)])
t1 = time.time()
v = dopo([{"Nome": f"Persona {x:04}", "Pagato": "sì"} for x in range(199)] + [{"Nome": "Nessuno Mai", "Pagato": "sì"}], grande)
uno = time.time() - t1
ver(uno < 4, "duemila righe e una che manca: svelto", round(uno, 1))

a = pronti_fogli.per_il_pc({"grafico": "colonne", "valori": ["Consumo (kWh)"], "nomi": "Giorno", "titolo": "Consumi", "file": "luce.xlsx", "foglio": "Contatore"})
ver((a["che"], a.get("tipo"), a["valori"]) == ("grafico", "colonne", ["Consumo (kWh)"]) and not pronti_fogli.non_si_sa({"grafico": "colonne", "valori": ["Consumo"], "nomi": "Giorno"}), "«grafico: colonne», senza «che»: è un grafico", a)
ver(pronti_fogli.che_cosa({"valori": "=A*B", "nome_colonna": "Totale"}) == "colonna" and pronti_fogli.che_cosa({"che": "colonna", "valori": ["1"], "nomi": "x"}) == "colonna", "una colonna resta una colonna")
fine()
