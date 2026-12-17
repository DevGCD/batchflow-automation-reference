# Capturas públicas de workflows

Se pueden adjuntar capturas de n8n al README usando imágenes guardadas en este repositorio. Los README incluyen diagramas SVG generados desde los exports anonimizados, mostrados como cuatro fragmentos ampliables. Conservan las posiciones y conexiones de los nodos; no son capturas del editor. Las capturas reales podrán añadirse siguiendo esta guía.

## Preparación

1. Preparar una copia del workflow con datos ficticios y sin conexiones a producción.
2. Retirar credenciales, nombres e identificadores de credenciales, URLs de webhooks, dominios privados, correos, identificadores de usuarios y rutas internas.
3. Vaciar datos fijados y resultados de ejecución. Revisar el código, incluidos RATIO, rangos, cantidades, costos y nombres de receta. Publicar únicamente datos sintéticos marcados `SAMPLE VALUES – replace with your own`.
4. Exportar fragmentos legibles de resultados, cierre y sincronización. Usar Ingredient A, Ingredient B y Product X como nombres de ejemplo. Los README muestran únicamente los fragmentos.
5. Revisar visualmente cada imagen antes de habilitarla. No usar solamente un rectángulo editable para ocultar información: exportar una imagen aplanada sin esos datos.

## Cómo adjuntarlas

Por ejemplo, después de revisar `docs/images/workflow-general.png`, agregar al final de `.gitignore` la excepción exacta:

```gitignore
!/docs/images/workflow-general.png
```

Luego agregar al README:

```markdown
![Vista general del workflow de automatización](docs/images/workflow-general.png)
```

Crear la carpeta y agregar la excepción únicamente cuando exista una captura revisada. Mantener el bloqueo general para fotografías de planta y firmas.

El diagrama Mermaid del README ya permite explicar el proceso sin publicar capturas ni habilitar imágenes.
