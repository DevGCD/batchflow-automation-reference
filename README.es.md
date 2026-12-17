# BatchFlow Automation

[English](README.md) · [Español](README.es.md)

Automatización del seguimiento de lotes de producción y control de calidad mediante n8n. Los operadores usan un bot de mensajería para abrir lotes, enviar fotografías de instrumentos, confirmar lecturas y generar documentos. El proceso conecta la automatización en la nube con un registro de producción en Excel dentro de una red local.

## Estado de la publicación

Implementación de referencia con código anonimizado. Los workflows están inactivos y requieren configuración local y tus propias plantillas de hojas de cálculo. Los valores de la fórmula son ficticios. No se ha probado un despliegue nuevo de extremo a extremo.

## Flujo de trabajo

```mermaid
flowchart TD
    A[Operador abre lote en Telegram] --> B[n8n crea estado del lote]
    B --> C[Calcular formula y preparar documentos]
    C --> D[Enviar fotografia de instrumento]
    D --> E[IA propone una lectura]
    E --> F{Operador confirma}
    F -->|No| D
    F -->|Si| H[Guardar lectura y evidencia]
    C --> G[Ingresar resultado manual]
    G --> H
    H --> I{Requisitos de cierre completos}
    I -->|No| D
    I -->|Si| J[Generar paquete PDF]
    J --> K[Guardar documentos en OneDrive]
    K --> L[Enviar notificacion de cierre]
    K --> M[Encolar actualizacion del registro]
    M --> N[Puente Python local]
    N --> O[Actualizar fila existente en Excel]
```

Este diagrama resume el proceso funcional; no representa cada nodo del workflow. La entrada manual ofrece una alternativa a la interpretación de fotografías. Las lecturas propuestas por IA requieren confirmación humana.

## Componentes

| Componente | Responsabilidad |
|---|---|
| Bot de Telegram | Comandos de lotes, fotografías, consultas de estado y confirmaciones. |
| n8n y Data Tables | Orquestación, estado de lotes, lecturas y colas de sincronización. |
| Modelo de visión | Proponer lecturas de instrumentos a partir de fotografías. |
| Servicio de documentos | Generar fórmula, registro de batching, log de lote, especificaciones y PDF combinado mediante Python, FastAPI, openpyxl y LibreOffice. |
| OneDrive y Microsoft Graph | Almacenar documentos y evidencias por lote. |
| Servicio de correo | Enviar notificaciones de cierre mediante Exchange. |
| Puente local de Windows | Sincronizar resultados con Excel mediante una tarea Python programada. |

El puente local es necesario porque el servicio en la nube no accede directamente al recurso de red interno. Busca una fila existente por número de lote, en lugar de crear una nueva.

## Imágenes de los workflows

Estos diagramas se generan directamente desde los exports anonimizados y conservan las posiciones y conexiones de los nodos. Haz clic en una imagen para abrir el SVG y ampliarlo. Son diagramas, no capturas del editor.

### Fragmentos ampliados

| Detalle 1 | Detalle 2 |
|---|---|
| [![Sección superior izquierda](docs/images/workflow-detail-1.svg)](docs/images/workflow-detail-1.svg) | [![Sección superior derecha](docs/images/workflow-detail-2.svg)](docs/images/workflow-detail-2.svg) |

| Detalle 3 | Detalle 4 |
|---|---|
| [![Sección inferior izquierda](docs/images/workflow-detail-3.svg)](docs/images/workflow-detail-3.svg) | [![Sección inferior derecha](docs/images/workflow-detail-4.svg)](docs/images/workflow-detail-4.svg) |

Los fragmentos se superponen en los bordes para facilitar el seguimiento de las conexiones. Consulta también el [workflow principal](workflows/batch-processing.json), el [workflow de pruebas](workflows/batch-processing-staging.json) y el [manejador de errores](workflows/error-handler.json). Solo estas imágenes públicas tienen excepciones individuales en `.gitignore`; las privadas siguen excluidas.

## Privacidad y configuración

Se excluyen de la publicación lotes reales, pruebas operativas, respaldos, documentos internos, hojas de cálculo, certificados, claves privadas, firmas y configuración local.

Se retiraron o sustituyeron credenciales, IDs de operadores, referencias de tablas, enlaces de almacenamiento, límites privados de calidad y calendarios internos. Los ejemplos numéricos publicados son sintéticos. Todos los workflows exportados están inactivos, sus triggers de Telegram están deshabilitados y no incluyen datos guardados de ejecuciones. El servidor de correo y el nombre del operador de documentos son configurables. No se incluyen plantillas propietarias ni firmas.

Configura los secretos en n8n o en un gestor externo. El puente lee su API key desde `N8N_API_KEY`. Consulta las [notas de configuración y publicación](docs/setup.md) para conocer los requisitos, las comprobaciones realizadas y el trabajo pendiente.

## Documentación

- [README en inglés](README.md)

## Contenido del repositorio

- `services/document-service/`: generación de PDF y archivos de contenedor.
- `services/mail-service/`: servicio de correo; se omitieron integraciones ajenas al proyecto.
- `bridge/`: sincronización del registro, utilidad de respaldo privado y configuración de ejemplo.
- `workflows/`: workflow principal (171 nodos), pruebas (171 nodos), errores (3 nodos) y 13 esquemas de tablas sin registros.
- `compose.yaml`: ejemplo aislado de servicios, sin puertos publicados ni infraestructura de producción.
- [Configuración y pendientes](docs/setup.md)

## Impacto

- El proceso pasó de ~20 min a ~6 min por lote (estimado).
- 45 lotes de producción declarados entre el 14 de agosto y el 16 de diciembre de 2026.
- ~10,5 horas de trabajo ahorradas en esos lotes (estimado).

Método: estimaciones retrospectivas de una sola persona; tiempo ahorrado estimado = 45 × (20 − 6) / 60. No se dispone de cronometrajes repetidos ni de un rango conservador validado.

Las cifras provienen del uso en producción en una planta de bebidas y son estimaciones declaradas por el operador.

## Licencia

[MIT](LICENSE).

## Autor

DevGCD
