"""Prepara la calculadora para pegarla en un bloque de código de GoHighLevel.

GoHighLevel muestra la página en soytrininavarro.com/calculadoracartanatal y el motor
(Swiss Ephemeris) y las ciudades se cargan desde GitHub Pages.

Uso (desde la carpeta calculadora-carta):  python3 -I herramientas/preparar_ghl.py
Crea ghl/calculadora-GHL.html: se pega entero en el bloque «Código personalizado» de GHL.
Para copiarlo sin romper los acentos:
    LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8 pbcopy < ghl/calculadora-GHL.html
"""
import os, re

BASE = 'https://trininavarro.github.io/carta-natal/'

h = open('index.html', encoding='utf-8').read()
cabeza = h[h.index('<head>') + 6:h.index('</head>')]
cuerpo = h[h.index('<body>') + 6:h.index('</body>')]

# De la cabecera solo sirven las fuentes y los estilos (el título se pone en los ajustes SEO de GHL)
partes = re.findall(r'<link[^>]+>|<style>.*?</style>', cabeza, re.S)
cabeza = '\n'.join(partes)

# Rutas absolutas a GitHub Pages
cuerpo = cuerpo.replace('<script type="module" src="motor.js"></script>',
                        '<script type="module" src="' + BASE + 'motor.js"></script>')
assert BASE + 'motor.js' in cuerpo
antes = cuerpo
cuerpo = cuerpo.replace("fetch('ciudades/'+pref+'.json')", "fetch('" + BASE + "ciudades/'+pref+'.json')")
assert cuerpo != antes, 'no encontré la carga de ciudades'

# GHL mete el bloque en una caja centrada: lo sacamos a todo el ancho de la pantalla
cabeza += """
<style>
.cc-raiz{width:100vw;position:relative;left:50%;margin-left:-50vw;background:var(--crema);overflow-x:clip}
html{background:#F5EEE6}
.c-section:has(.cc-raiz),.c-row:has(.cc-raiz),.c-column:has(.cc-raiz){padding:0!important;margin:0!important}
</style>"""
cuerpo = '<div class="cc-raiz">\n' + cuerpo.strip() + '\n</div>'

os.makedirs('ghl', exist_ok=True)
salida = os.path.join('ghl', 'calculadora-GHL.html')
with open(salida, 'w', encoding='utf-8') as f:
    f.write('<!-- Calculadora de carta natal · Trini Navarro · código: https://github.com/trininavarro/carta-natal (AGPL) -->\n')
    f.write(cabeza + '\n' + cuerpo.strip() + '\n')
print(salida, os.path.getsize(salida), 'bytes')
