# Validación de Faro 1.1

## Evidencia disponible

**Pruebas automatizadas (51).** Usan `unittest` y archivos sintéticos creados en memoria o las cuatro muestras inofensivas incluidas. Verifican: PDF legible, formularios y destinos, discrepancia de extensión (incluidos fragmentos HTML y texto con extensión `.html`), reglas sin duplicación, host real con usuario en URL, binarios fuera de alcance, PDF dañado/cifrado/con acciones, relaciones externas de Office, macros como presencia, rechazo de entidades XML, expansión ZIP limitada, límite de enlaces, tamaños vacíos/excesivos, proceso independiente, API de carga real, demostraciones, cabeceras, origen, Host, rutas restringidas, PDF largos (164 páginas), correos `.eml` (remitente, respuesta, autenticación, adjuntos y correos anidados), envío de datos por script, la línea de comandos por lotes (`--format`, `--fail-on`), la lista de archivos del modo sin conexión y la sincronía del catálogo de reglas entre motor, web y `docs/REGLAS.md`. La CI las ejecuta en Linux y Windows con Python 3.10 y 3.12.

**Evaluación con muestras etiquetadas.** `python scripts/evaluate.py` mide el motor con un corpus sintético de 210 muestras inofensivas escritas por el equipo (destinos `.invalid`) y, opcionalmente, con archivos legítimos reales de una carpeta (`--real-dir`). Reglas fijadas antes de medir:

- Un archivo está "marcado" si Faro le asigna 20 puntos o más (revisión recomendada o precaución alta).
- Los pesos de las reglas no se ajustaron con estos resultados.
- El corpus incluye casos directos (que las reglas deben detectar o dejar pasar), phishing **evasivo** que las reglas actuales no cubren y archivos **legítimos que sí activan reglas** (login guardado, PDF con JavaScript, macros corporativas, plantillas remotas, avisos de seguridad, iframes de analítica).

### Resultados con el corpus sintético (210 muestras: 110 con indicadores, 100 legítimas)

| Conjunto | Muestras | VP | FN | FP | VN | Precisión | Sensibilidad | Falsos positivos |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Corpus completo (1.1) | 210 | 90 | 20 | 25 | 75 | 0.783 | 0.818 | 0.250 |
| Solo casos directos (1.1) | 130 | 70 | 0 | 0 | 60 | 1.000 | 1.000 | 0.000 |
| Corpus de la versión 1.0 con el motor 1.0 | 145 | 55 | 15 | 20 | 55 | 0.733 | 0.786 | 0.267 |
| Corpus de la versión 1.0 con el motor 1.1 | 145 | 60 | 10 | 20 | 55 | 0.750 | 0.857 | 0.267 |

Lectura:

- Los casos directos se clasifican sin error porque fueron escritos para ejercitar las reglas; esa cifra mide **cobertura de las reglas, no eficacia**.
- **La mejora de 0.786 a 0.857 en el corpus 1.0 no es independiente:** la regla `html.script_exfil` se creó a partir de los 5 casos de envío con JavaScript que la versión 1.0 no detectaba. Para no medir solo con los casos que la originaron, se escribieron antes de medir dos variantes nuevas: envío con `XMLHttpRequest` y `FormData` (5 de 5 detectadas) y envío con jQuery `.val()` (0 de 5: la regla no lo cubre).
- **Correos (55 muestras nuevas):** se detectaron los 20 casos directos (nombre engañoso, falla de SPF/DMARC, adjunto ejecutable y adjunto HTML con contraseña). Los correos de un dominio parecido con autenticación correcta no se detectan (0 de 5). Los correos que solo desvían la respuesta llegan justo a 20 puntos cuando también usan lenguaje de urgencia.
- **Falsos negativos restantes (20):** texto con dominio parecido, PDF sin indicadores técnicos, envío con jQuery y correos de dominio parecido.
- **Falsos positivos (25):** login guardado de un sitio real, PDF con JavaScript, macros y plantillas corporativas, y listas de correo que rompen la firma DKIM. Un sistema de tickets que responde desde otro dominio suma 15 puntos y queda por debajo del umbral.

### Archivos legítimos reales (solo falsos positivos)

Se analizaron 300 archivos reales y legítimos tomados de `/usr` de un entorno Linux (documentación, plantillas y especificaciones de paquetes instalados): 242 `.txt`, 40 `.pdf`, 17 `.html` y 1 `.pptx`. No se incluyen en el repositorio por sus licencias; la evaluación se reproduce con `--real-dir` sobre cualquier carpeta.

| Versión del motor | Marcados (≥ 20) | Tasa de falsos positivos |
| --- | --- | --- |
| Antes de la corrección (0.1.0) | 14 de 300 | 4.7 % |
| Tras reconocer fragmentos HTML | 10 de 300 | 3.3 % |
| Tras no tratar texto plano con extensión `.html` como discrepancia (1.0.0) | 2 de 300 | 0.7 % |
| Motor 1.1.0 (con correos y regla de script) | 2 de 300 | 0.7 % |

La evaluación encontró un error real: plantillas y fragmentos HTML se marcaban como "extensión disfrazada" (30 puntos). Se corrigió con pruebas de regresión. Los 2 casos restantes son archivos `.txt` (formato txtar de pruebas de Go) que contienen páginas HTML completas; se conservan marcados porque un texto que contiene HTML puede ser un intento de disfrazar el archivo.

## Qué no demuestra esta validación

- No incluye phishing real ni campañas actuales; las muestras sintéticas las escribió el mismo equipo que escribió las reglas, así que la sensibilidad sobre casos directos está inflada por diseño.
- Hay pocos documentos Office reales y ninguno malicioso; el resultado sobre Office no es representativo.
- No se evaluaron correos reales: las 55 muestras de correo son sintéticas.
- No se probó la hipótesis de usabilidad: no se midió si los reportes ayudan a decidir mejor a personas sin conocimientos técnicos.
- Un resultado alto o bajo nunca certifica que un archivo sea malicioso o seguro. No debe anunciarse una "efectividad" a partir del porcentaje de pruebas que pasan.

## Otras comprobaciones

- Interfaz revisada en escritorio y en un celular real (Chrome): inicio, demostraciones con 0, 30 y 60 puntos y resultados en la edición web publicada.
- Accesibilidad: axe-core (Playwright) sin violaciones en escritorio (1366 px) y móvil (390 px) en inicio, reportes de las cuatro demostraciones con sus pestañas, lote, historial, cómo funciona, proyecto y privacidad. Lighthouse 12: accesibilidad, buenas prácticas y SEO al 100 en la compilación local.
- Sin conexión: tras la primera visita se desconectó la red, se recargó la página y la demostración de verificación dio 60 puntos.
- Lote de 7 archivos en la web (escritorio y móvil) con apertura de cada reporte y exportación CSV.
- La impresión a PDF depende del diálogo del navegador; no se verificó en todos los dispositivos ni navegadores móviles distintos de Chrome.

## Trabajo futuro

1. Calibrar pesos con phishing real etiquetado, separando datos de ajuste y de evaluación.
2. Prueba de usabilidad con consentimiento: comparar decisiones de usuarios con y sin Faro, con muestras contrabalanceadas y sin pedir abrir contenido peligroso.
3. Más cobertura de Office (campos, fórmulas) y de phishing evasivo (acciones relativas, envío con bibliotecas como jQuery, dominios parecidos a marcas).
4. Evaluar con correos reales reportados por usuarios, con su consentimiento y sin conservar su contenido.
