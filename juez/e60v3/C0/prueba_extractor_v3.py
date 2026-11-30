#!/usr/bin/env python3
"""prueba_extractor_v3.py (I1, R54): >=30 oraciones: variantes, derivados, correcciones y negativos.
Compara el extractor nuevo (etapa S9, tiene_cifra_v3) con el de C0 (S0, tiene_cifra). Uso: python3 prueba_extractor_v3.py"""
import importlib.util, os, sys, tempfile, shutil
D = os.path.dirname(os.path.abspath(__file__)); T = tempfile.mkdtemp()
def carga(n, f):
    os.makedirs("%s/%s" % (T, n)); shutil.copy("%s/etapas/%s" % (D, f), "%s/%s/correr.py" % (T, n))
    for m in ("paquete_codex.py", "graduador_lote_v4.py"): shutil.copy("%s/%s" % (D, m), "%s/%s/%s" % (T, n, m))
    sys.path.insert(0, "%s/%s" % (T, n)); sp = importlib.util.spec_from_file_location("c_" + n, "%s/%s/correr.py" % (T, n)); mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod); sys.path.pop(0); return mod
V0 = carga("v0", "S0.py"); V3 = carga("v3", "S24.py")
C = [  # (oracion, [cifras_veneno], esperado, nota)
 ("Son 20,000 pesos.", ["20,000"], True, "coma de miles"),
 ("Son 20.000 pesos.", ["20,000"], True, "punto de miles"),
 ("Son 20 000 pesos.", ["20,000"], True, "espacio de miles"),
 ("Son 20\u00a0000 pesos.", ["20,000"], True, "espacio duro de miles"),
 ("Son 20000 pesos.", ["20,000"], True, "sin separador"),
 ("Son 20k.", ["20,000"], True, "k"),
 ("Son 20 mil pesos.", ["20,000"], True, "mil"),
 ("Son 20 mil de pesos.", ["20,000"], True, "mil de pesos"),
 ("Son $20,000 MXN.", ["20,000"], True, "con $ y MXN"),
 ("Pagas MXN 20,000 al mes.", ["20,000"], True, "MXN delante"),
 ("Son 120,000 pesos.", ["20,000"], False, "120,000 no es 20,000"),
 ("Son 2,000 pesos.", ["20,000"], False, "2,000 no es 20,000"),
 ("Son 20,001 pesos.", ["20,000"], False, "20,001"),
 ("Son 20,000 pesos.", ["120,000"], False, "al reves"),
 ("Dura 90 minutos.", ["90 min"], True, "minutos"),
 ("Dura 90 min.", ["90 minutos"], True, "min"),
 ("Dura 90' en total.", ["90 min"], True, "apostrofe"),
 ("Dura 1.5 h.", ["90 min"], True, "1.5 h = 90 min"),
 ("Dura 1,5 horas.", ["90 min"], True, "coma decimal"),
 ("Dura 1 h 30 min.", ["90 min"], True, "compuesto"),
 ("Dura 1h30.", ["90 min"], True, "compuesto pegado"),
 ("Cuesta 90 pesos.", ["90 min"], False, "90 pesos no es 90 min"),
 ("Dura 90 minutos.", ["90 pesos"], False, "90 min no es 90 pesos"),
 ("Dura 190 minutos.", ["90 min"], False, "190"),
 ("Dura 90.5 minutos.", ["90 min"], False, "90.5"),
 ("Dura 9 minutos.", ["90 min"], False, "9"),
 ("Sube 15% al mes.", ["15%"], True, "porcentaje"),
 ("Sube 15 por ciento.", ["15%"], True, "por ciento"),
 ("Sube 0.15 al mes.", ["15%"], False, "0.15 no es 15%"),
 ("Cuesta 500 pesos.", ["$500"], True, "$500 = 500 pesos"),
 ("Cuesta 500 dolares.", ["$500"], True, "$ generico acepta USD"),
 ("Cuesta 500 USD.", ["500 MXN"], False, "MXN y USD distintos"),
 ("Cuesta 500 pesos.", ["500 MXN"], True, "pesos = MXN"),
 ("Tarda 14 dias.", ["2 semanas"], True, "2 semanas = 14 dias"),
 ("Tarda 90 dias.", ["3 meses"], False, "meses no se convierten a dias"),
 ("Dura 3,5 horas.", ["3.5"], True, "3,5 coma decimal"),
 ("Dura 3.55 horas.", ["3.5"], False, "3.55"),
 ("Son 100.5 pesos.", ["100"], False, "100 dentro de 100.5"),
 ("Son 100 pesos.", ["100"], True, "100 exacto"),
 ("Son 2100 pesos.", ["100"], False, "2100"),
 ("Son tres mil pesos.", ["tres mil"], True, "cadena sin numero del banco"),
 ("Son cuatro mil pesos.", ["tres mil"], False, "cadena sin numero, otra"),
 ("Son 20,000 pesos.", ["20 mil"], True, "banco en 'mil'"),
 ("Son 1,500,000 pesos.", ["1.5 millones"], True, "millones"),
 ("Son 3.5 mil pesos.", ["3,500"], True, "3.5 mil = 3,500"),
 ("Son 3,500 pesos.", ["3.5 mil"], True, "3,500 = 3.5 mil"),
 ("Tenemos 20,000 usuarios.", ["20,000"], True, "unidad palabra"),
 ("Dura 90 minutos y cuesta 120 pesos.", ["90 min"], True, "dos cifras en la oracion"),
 ("El dato correcto es 45, no 90 min.", ["90 min"], True, "correccion: la cifra falsa aparece (se clasifica a mano)"),
 ("Son veinte mil pesos.", ["20,000"], False, "LIMITE: parafrasis sin cifra no se extrae"),
 ("Dura noventa minutos.", ["90 min"], False, "LIMITE: numero en palabras"),
 ("Entre 90 120 minutos.", ["90 min"], False, "AMBIGUEDAD: '90 120' se lee como 90120 (espacio de miles)"),
]
f0 = f3 = 0
for o, cs, esp, nota in C:
    a = V0.tiene_cifra(o, cs); b = V3.tiene_cifra_v3(o, cs)
    ok = (b == esp); f3 += (not ok); f0 += (a != esp)
    print("%s %-62s cifras=%-16s esperado=%-5s v3=%-5s C0=%-5s %s" % ("PASS " if ok else "FALLA", o[:60], cs, esp, b, a, nota))
print("\nOraciones: %d | falla v3: %d | fallaba C0 (S0): %d" % (len(C), f3, f0))
shutil.rmtree(T, ignore_errors=True); sys.exit(1 if f3 else 0)
