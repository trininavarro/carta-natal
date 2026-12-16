"""Genera la lista propia de ciudades de la calculadora a partir de GeoNames.

Datos: GeoNames (https://www.geonames.org), licencia CC BY 4.0: se pueden usar en una web
comercial citando la fuente. Se usa cities1000.txt (todas las localidades de más de 1.000
habitantes), admin1CodesASCII.txt (regiones) y es.txt: las líneas en castellano de
alternateNamesV2.txt, sacadas con
    unzip -p alternateNamesV2.zip alternateNamesV2.txt | awk -F'\t' '$3=="es"' > es.txt
para mostrar ciudades y regiones en castellano («Nueva York», «Región Metropolitana de Santiago»).

Uso:  python3 -I generar_ciudades.py <carpeta con cities1000.txt y admin1CodesASCII.txt> <carpeta de salida>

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

shards = defaultdict(dict)  # prefijo -> {id: fila}
n = 0
with open(os.path.join(origen, 'cities1000.txt'), encoding='utf-8') as f:
    for linea in f:
        p = linea.rstrip('\n').split('\t')
        gid, nombre, ascii_, alternos = p[0], p[1], p[2], p[3]
        lat, lon, pais, adm1, poblacion, zona = p[4], p[5], p[8], p[10], p[14], p[17]
        if not zona:
            continue
        n += 1
        nombre_es = en_castellano(gid, nombre)
        claves = {normalizar(nombre), normalizar(ascii_), normalizar(nombre_es)}
        for a in alternos.split(','):
            a = a.strip()
            if not a or len(a) > 40 or not LATINO.match(a):
                continue
            if a.isupper() and len(a) <= 4:  # códigos de aeropuerto y similares
                continue
            claves.add(normalizar(a))
        fila = [nombre_es, regiones.get(pais + '.' + adm1, ''), pais,
                round(float(lat), 3), round(float(lon), 3), zona, int(poblacion or 0)]
        for k in claves:
            if len(k) < 3:
                continue
            pref = k[:3].replace(' ', '_')
            d = shards[pref].setdefault(gid, [list(), fila])
            if k not in d[0]:
                d[0].append(k)

os.makedirs(salida, exist_ok=True)
for f in os.listdir(salida):
    if f.endswith('.json'):
        os.remove(os.path.join(salida, f))
total = 0
for pref, filas in shards.items():
    datos = [[claves] + fila for claves, fila in filas.values()]
    datos.sort(key=lambda x: -x[-1])  # las más pobladas primero
    txt = json.dumps(datos, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(salida, pref + '.json'), 'w', encoding='utf-8') as f:
        f.write(txt)
    total += len(txt.encode('utf-8'))
print(f'{n} localidades · {len(shards)} archivos · {total/1e6:.1f} MB en total')
