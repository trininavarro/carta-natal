"""Genera la lista propia de ciudades de la calculadora a partir de GeoNames.

Datos: GeoNames (https://www.geonames.org), licencia CC BY 4.0: se pueden usar en una web
comercial citando la fuente. Se usa cities1000.txt (todas las localidades de más de 1.000
habitantes), admin1CodesASCII.txt (regiones) y es.txt: las líneas en castellano de
alternateNamesV2.txt, sacadas con
    unzip -p alternateNamesV2.zip alternateNamesV2.txt | awk -F'\t' '$3=="es"' > es.txt
para mostrar ciudades y regiones en castellano («Nueva York», «Región Metropolitana de Santiago»).

Desde el 17 dic 2026 (faltaba San Fernando, Chile, porque GeoNames no tiene anotada su población):
- se usa cities500.txt (más de 500 habitantes) para todo el mundo;
- y, para los países de habla hispana, el archivo COMPLETO de cada país (paises/CL.txt, paises/ES.txt…):
  todas las localidades, tengan o no la población anotada (menos barrios, abandonadas, destruidas e históricas);
- comunas_cl.csv (código de comuna, nombre, población del censo 2024, sacado de Wikipedia «Anexo:Comunas de Chile»):
  da la población a las cabeceras de comuna que no la tienen en GeoNames, para que salgan arriba en la búsqueda.

Uso:  python3 -I generar_ciudades.py <carpeta con cities500.txt, admin1CodesASCII.txt, es.txt, paises/ y comunas_cl.csv> <carpeta de salida>

Crea un archivo pequeño por cada grupo de tres letras iniciales (ciudades/san.json, ciudades/val.json…).
La web solo descarga el que necesita según lo que escribe la persona.
"""
import json, os, sys, unicodedata, re
from collections import defaultdict

origen, salida = sys.argv[1], sys.argv[2]

def normalizar(s):
    s = unicodedata.normalize('NFD', s)
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower()
    s = re.sub(r"[^a-z0-9]+", ' ', s).strip()
    return s

LATINO = re.compile(r"^[A-Za-zÀ-ɏ0-9 '’\-\.,()]+$")

# Nombre en castellano de cada lugar: primero el preferido; si no hay, el primero normal
# (no abreviado, ni coloquial ni histórico).
castellano = {}
with open(os.path.join(origen, 'es.txt'), encoding='utf-8') as f:
    for linea in f:
        p = linea.rstrip('\n').split('\t') + [''] * 10
        gid, nombre, pref, corto, coloq, hist = p[1], p[3], p[4], p[5], p[6], p[7]
        if coloq == '1' or hist == '1' or not nombre:
            continue
        nota = 0 if pref == '1' else (1 if corto != '1' else 2)
        if gid not in castellano or nota < castellano[gid][0]:
            castellano[gid] = (nota, nombre)
def en_castellano(gid, nombre):
    return castellano[gid][1] if gid in castellano else nombre

regiones = {}
with open(os.path.join(origen, 'admin1CodesASCII.txt'), encoding='utf-8') as f:
    for linea in f:
        p = linea.rstrip('\n').split('\t')
        # «Comunidad Autónoma de Cataluña» → «Cataluña» (más corto y claro)
        regiones[p[0]] = re.sub(r'^Comunidad Autónoma de (la )?', '', en_castellano(p[3], p[1]))

import csv, glob
comunas = {}
ruta_comunas = os.path.join(origen, 'comunas_cl.csv')
if os.path.exists(ruta_comunas):
    for cod, nom, pob, lat, lon in csv.reader(open(ruta_comunas, encoding='utf-8')):
        comunas[cod] = (normalizar(nom), int(pob), nom, float(lat), float(lon))

FUERA = {'PPLQ', 'PPLW', 'PPLH', 'PPLCH'}  # abandonadas, destruidas, históricas (los barrios PPLX sí: Las Condes, Vitacura…)

# Cada comuna de Chile se puede buscar por su nombre aunque su pueblo principal se llame distinto
# (Natales → Puerto Natales, Isla de Pascua → Hanga Roa): el nombre de la comuna se añade como
# otra forma de buscar su localidad principal (la del mismo nombre o, si no hay, la más poblada).
extra_claves = defaultdict(set)
ruta_cl = os.path.join(origen, 'paises', 'CL.txt')
if comunas and os.path.exists(ruta_cl):
    mejor, adm3 = {}, {}
    for linea in open(ruta_cl, encoding='utf-8'):
        p = linea.rstrip('\n').split('\t')
        if p[7] == 'ADM3':
            adm3[p[12]] = (p[10], p[17])
        if p[6] != 'P' or p[7] in FUERA or p[7] == 'PPLX' or p[12] not in comunas:
            continue
        nota = (normalizar(p[1]) == comunas[p[12]][0], int(p[14] or 0))
        if p[12] not in mejor or nota > mejor[p[12]][0]:
            mejor[p[12]] = (nota, p[0])
    for cod, (nota, gid) in mejor.items():
        extra_claves[gid].add(comunas[cod][0])
    # Comunas sin ninguna localidad en GeoNames (Pudahuel, Huechuraba, Juan Fernández…):
    # se añaden con las coordenadas de su cabecera según Wikipedia.
    comunas_sueltas = [(cod, adm3.get(cod, ('', ''))) for cod in comunas if cod not in mejor]
def lineas():
    vistos = set()
    archivos = sorted(glob.glob(os.path.join(origen, 'paises', '*.txt'))) + [os.path.join(origen, 'cities500.txt')]
    for ruta in archivos:
        completo = os.path.basename(ruta) != 'cities500.txt'
        with open(ruta, encoding='utf-8') as f:
            for linea in f:
                p = linea.rstrip('\n').split('\t')
                if p[0] in vistos:
                    continue
                if completo and (p[6] != 'P' or p[7] in FUERA):
                    continue
                vistos.add(p[0])
                yield p

shards = defaultdict(dict)  # prefijo -> {id: fila}
n = 0
if True:
    for p in lineas():
        gid, nombre, ascii_, alternos = p[0], p[1], p[2], p[3]
        lat, lon, pais, adm1, poblacion, zona = p[4], p[5], p[8], p[10], p[14], p[17]
        if not zona:
            continue
        n += 1
        nombre_es = en_castellano(gid, nombre)
        claves = {normalizar(nombre), normalizar(ascii_), normalizar(nombre_es)} | extra_claves.get(gid, set())
        for a in alternos.split(','):
            a = a.strip()
            if not a or len(a) > 40 or not LATINO.match(a):
                continue
            if a.isupper() and len(a) <= 4:  # códigos de aeropuerto y similares
                continue
            claves.add(normalizar(a))
        if pais == 'CL' and not int(poblacion or 0) and p[12] in comunas and comunas[p[12]][0] == normalizar(nombre):
            poblacion = comunas[p[12]][1]  # cabecera de comuna sin población en GeoNames
        fila = [nombre_es, regiones.get(pais + '.' + adm1, ''), pais,
                round(float(lat), 3), round(float(lon), 3), zona, int(poblacion or 0)]
        for k in claves:
            if len(k) < 3:
                continue
            pref = k[:3].replace(' ', '_')
            d = shards[pref].setdefault(gid, [list(), fila])
            if k not in d[0]:
                d[0].append(k)

for cod, (adm1, zona) in (comunas_sueltas if comunas else []):
    clave, pob, nom, lat, lon = comunas[cod]
    fila = [nom, regiones.get('CL.' + adm1, ''), 'CL', round(lat, 3), round(lon, 3), zona or 'America/Santiago', pob]
    n += 1
    shards[clave[:3].replace(' ', '_')]['cl-' + cod] = [[clave], fila]
print('comunas de Chile añadidas desde Wikipedia:', ', '.join(comunas[c][2] for c, _ in comunas_sueltas))

os.makedirs(salida, exist_ok=True)
for f in os.listdir(salida):
    if f.endswith('.json'):
        os.remove(os.path.join(salida, f))

# Archivos por prefijo. Si un archivo pasa de LIMITE (por ejemplo «san», con miles de «San …»),
# se divide además por una letra más («sanf», «sanj»…) y así hasta que pese poco.
# El archivo de 3 letras se sigue escribiendo entero, para que las páginas antiguas sigan funcionando.
# _divididos.json lista los prefijos divididos: la web baja el archivo más largo que le sirve.
LIMITE = 350_000
divididos = []
total = 0
def escribir(pref, filas):
    global total
    datos = [[claves] + fila for claves, fila in filas.values()]
    datos.sort(key=lambda x: -x[-1])  # las más pobladas primero
    txt = json.dumps(datos, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(salida, pref + '.json'), 'w', encoding='utf-8') as f:
        f.write(txt)
    total += len(txt.encode('utf-8'))
    if len(txt.encode('utf-8')) <= LIMITE or len(pref) >= 12:
        return
    divididos.append(pref)
    hijos = defaultdict(dict)
    for gid, (claves, fila) in filas.items():
        for k in claves:
            if len(k) > len(pref):
                h = k[:len(pref) + 1].replace(' ', '_')
                d = hijos[h].setdefault(gid, [list(), fila])
                d[0].append(k)
    for h, f in hijos.items():
        escribir(h, f)

for pref, filas in shards.items():
    escribir(pref, filas)
with open(os.path.join(salida, '_divididos.json'), 'w', encoding='utf-8') as f:
    json.dump(sorted(divididos), f, separators=(',', ':'))
print(f'{n} localidades · {len(divididos)} prefijos divididos · {total/1e6:.1f} MB en total')
