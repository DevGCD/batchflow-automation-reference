# Setup and publication notes / Configuración y publicación

## Current status / Estado actual

The repository provides inactive workflow examples, Python services, a Windows bridge, and table schemas. Public recipe, packaging, KPI, and QC examples are synthetic and labeled `SAMPLE VALUES – replace with your own`.

El repositorio ofrece workflows inactivos, servicios Python, un puente Windows y esquemas de tablas. Los ejemplos públicos de receta, empaque, indicadores y calidad son sintéticos y llevan la marca `SAMPLE VALUES – replace with your own`.

## Required configuration / Configuración necesaria

1. Import the three workflow JSON files into a separate n8n test instance. Keep workflows inactive and Telegram triggers disabled until configuration is complete. `table-schemas.json` documents column definitions and is not a workflow import file.
2. Create separate tables using the 13 schema definitions. Match `sourceReference` to each workflow's placeholder `dataTableId.value`, replace it with your new table ID, and set up the matching bridge references. System columns such as IDs and timestamps are managed by n8n. Do not connect the samples to live production tables.
3. Reconnect Telegram, Microsoft Graph, Anthropic, and mail HTTP authentication credentials. Replace sample operator IDs, recipients, storage folders, and example links. Link the main and staging workflows to the new error handler through n8n settings.
4. Set `BATCHFLOW_QC_SPECS_JSON` in n8n variables (or provide equivalent configuration in the copied Code nodes). It must contain numeric `low` and `high` values for `ABV`, `SG`, `DENSITY`, `BRIX`, and `PH`. The default examples are synthetic; supply your own validated limits to use real measurements. Existing range-validation logic is retained. The sample ranges are not operating specifications.
5. Set `BATCHFLOW_HOLIDAYS_JSON` for the document service and bridge. Format: a JSON object mapping a year string to ISO-date strings. For a synthetic test calendar with no holidays, use `{"2030": []}`. Unknown years stop processing rather than silently computing dates.
6. Provide your own synthetic spreadsheet templates. The document service expects the sheets `Formula_Product_X`, `Baching_Record`, `Log_Batch`, and `Specs`, with the cell layout and sentinel formulas specified in its source. The packaging multiplier in the sentinel is a synthetic example and must match your own template. The Windows bridge also expects tracker columns and layout described in `bridge.py`. There are no original workbooks in this repository.
7. The document payload may include `operator_name`; the public code no longer writes a real person's name. Personal signature images are not supplied.
8. Configure `EWS_SERVER` privately for the mail service. The public example defaults to a reserved `.invalid` domain. Mailbox credentials are provided through HTTP Basic authentication at request time and are not bundled.
9. Copy `bridge/config.example.json` to `bridge/config.json`, adjust placeholder IDs and local paths, and set `N8N_API_KEY` in the process environment. `config.json`, logs, and backup folders are ignored. The `export_n8n.py` utility produces private backups that can contain business data; its outputs must stay outside public version control.
10. The Compose example defines only the two Python services. An isolated n8n installation must share a Docker network with them and resolve `document-service` and `mail-service`. No production reverse proxy, hostname, TLS state, or n8n database is included. Add the calendar environment variable to the document-service environment when testing.

Las instrucciones anteriores describen la configuración de una instancia de pruebas: recrear tablas y credenciales, sustituir los datos de ejemplo, configurar los rangos y calendarios, aportar plantillas ficticias y conectar los servicios en una red aislada. Los archivos no deben importarse directamente sobre producción.

## Validation / Validación

- Python source syntax and JSON parsing.
- JavaScript syntax in all 75 Code nodes.
- Synthetic scaling, QC range checks (including configuration override), and in-memory workbook validation; using synthetic inputs only.
- Workflow node counts, connection targets, and preserved graph structure.
- Inactive workflow exports, disabled Telegram triggers, removed credential references and webhook identifiers, empty pinned and static data.
- Search for known private names, infrastructure hosts, recipients, original IDs, API secrets, and private-key patterns.
- Example configuration and local Markdown link consistency.

No live messages, emails, tracker writes, PDF conversions, or fresh container builds were executed. Runtime behavior still needs a synthetic end-to-end test. Pattern scans cannot prove the absence of every possible secret.

No se enviaron mensajes ni correos, no se escribieron registros de producción, no se convirtieron documentos y no se construyeron contenedores nuevos. Falta una prueba completa con datos ficticios. La búsqueda por patrones no garantiza detectar todos los formatos posibles de secretos.

## Remaining work / Pendientes

- Create synthetic templates and validate an isolated end-to-end installation.
- Capture real workflow screenshots in an isolated editor, review them, and add only individually approved images. Generated previews are not included as screenshots.
- Complete the Impact fields using measured results; MIT licensing is provided in `LICENSE`.
- Review local configuration, fictitious formula examples, and your own templates before deployment.

Quedan pendientes tus propias plantillas y una prueba completa del despliegue de referencia. Los valores de fórmula son ficticios.

## Formula examples

The RATIO tables carry the comment `example values` and use fictitious round numbers. They do not encode a production recipe. Configure and validate your own formulation independently.
