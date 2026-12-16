# Tu carta natal, tu mapa de ruta

Calculadora de carta natal de **Trini Navarro** · [soytrininavarro.com](https://soytrininavarro.com) · [@compartiendo.caminos](https://instagram.com/compartiendo.caminos)

La persona escribe su fecha, su hora y su lugar de nacimiento, y ve su Sol, su Luna, su Ascendente, la rueda de su carta, sus planetas y sus casas.

## Cómo funciona
- **Todo se calcula en el navegador.** No hace falta servidor y no se guarda ningún dato.
- **Cálculo astronómico:** [Swiss Ephemeris](https://www.astro.com/swisseph/) de Astrodienst AG, compilada para el navegador (`vendor/swisseph`, paquete `swisseph-wasm` 1.0.0). Zodiaco tropical, casas Plácidus y Nodo Norte verdadero.
- **Ciudades:** lista propia hecha con datos de [GeoNames](https://www.geonames.org) (CC BY 4.0), en `ciudades/`. Se genera con `herramientas/generar_ciudades.py`.
- **Hora local a hora universal:** con la base de husos horarios del navegador, que incluye los cambios históricos de horario de verano.

## Archivos
- `index.html`: la página (diseño y pantalla de resultados).
- `motor.js`: el motor de cálculo.
- `vendor/swisseph/`: Swiss Ephemeris (ver `ORIGEN.txt`).
- `ciudades/`: la lista de ciudades.

Para probarla en un ordenador hace falta un servidor local, por ejemplo `python3 -m http.server` dentro de esta carpeta.

## Licencia
El código de este proyecto se publica con la licencia **GNU AGPL v3** (ver `LICENSE`), la misma de Swiss Ephemeris en su versión libre.
La licencia cubre el código. El nombre y la marca de Trini Navarro / Compartiendo Caminos no se pueden usar sin su permiso.
