# Cambios

## 1.1.0 · 2026-12-07

Versión preparada para uso en organizaciones.

- **Correos `.eml`:** nombre de remitente engañoso, respuestas a otro dominio, fallas de SPF/DKIM/DMARC registradas por el servidor, cuerpo HTML/texto y hasta 10 adjuntos analizados con el mismo motor. Cuatro reglas nuevas y demostración "Correo de suplantación".
- **Nueva regla `html.script_exfil`:** script que lee lo escrito en la página y lo envía a otro sitio.
- **Análisis por lotes:** hasta 20 archivos en la web con tabla resumen y exportación CSV/JSON; en la línea de comandos, varios archivos o carpetas (`-r`), `--format json|jsonl|csv|tabla` y `--fail-on medium|high` (código de salida 3).
- **Uso sin conexión e instalación como aplicación** en la edición web (service worker y manifest); nunca guarda los archivos analizados.
- **Accesibilidad WCAG 2.1 AA:** 46 colores ajustados al contraste mínimo y jerarquía de títulos corregida; axe-core sin violaciones.
- **Privacidad y términos** dentro de la aplicación y vista previa para compartir el enlace.
- **Guía para organizaciones** (`docs/EMPRESAS.md`) y evaluación ampliada a 210 muestras.
- 51 pruebas automatizadas.

## 1.0.0 · 2026-12-07

Primera versión completa de Faro.

- Se retiran las marcas de "prototipo" de la interfaz, la documentación, la CI y los mensajes del motor.
- Evaluación reproducible con un corpus etiquetado (`scripts/evaluate.py`) y resultados guardados en `docs/evaluacion-resultados.json`. Se documentan aciertos, falsos positivos y casos evasivos en `docs/VALIDATION.md`.
- Corrección: los fragmentos y plantillas HTML sin etiqueta `<html>` ya no se marcan como "extensión disfrazada", y un texto plano con extensión `.html` tampoco. Un contenido HTML con otra extensión (por ejemplo `.pdf`) sigue marcándose.
- Pulido de interfaz (títulos equilibrados, transiciones, cifras tabulares y pausa de animación) y del movimiento.
- 37 pruebas automatizadas.

## 0.1.0 · 2026-11

Versión inicial: análisis local de PDF, HTML, texto y Office Open XML con 20 reglas explicables, edición web con Pyodide, historial opcional y reporte imprimible.
