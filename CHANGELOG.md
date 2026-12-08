# Cambios

## 1.0.0 · 2026-12-07

Primera versión completa de Faro.

- Se retiran las marcas de "prototipo" de la interfaz, la documentación, la CI y los mensajes del motor.
- Evaluación reproducible con un corpus etiquetado (`scripts/evaluate.py`) y resultados guardados en `docs/evaluacion-resultados.json`. Se documentan aciertos, falsos positivos y casos evasivos en `docs/VALIDATION.md`.
- Corrección: los fragmentos y plantillas HTML sin etiqueta `<html>` ya no se marcan como "extensión disfrazada", y un texto plano con extensión `.html` tampoco. Un contenido HTML con otra extensión (por ejemplo `.pdf`) sigue marcándose.
- Pulido de interfaz (títulos equilibrados, transiciones, cifras tabulares y pausa de animación) y del movimiento.
- 37 pruebas automatizadas.

## 0.1.0 · 2026-11

Versión inicial: análisis local de PDF, HTML, texto y Office Open XML con 20 reglas explicables, edición web con Pyodide, historial opcional y reporte imprimible.
