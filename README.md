# BatchFlow Automation

[English](README.md) · [Español](README.es.md)

An n8n-based workflow for production batch tracking and quality control. Operators use a messaging bot to open batches, submit instrument photos, confirm readings, and generate documents. The process connects cloud automation with a local Excel production tracker.

## Publication status

Reference implementation with anonymized source. Workflows are inactive and need local configuration and your own spreadsheet templates. Formula values are fictitious. A fresh end-to-end deployment has not been tested.

## Workflow

```mermaid
flowchart TD
    A[Operator opens a batch in Telegram] --> B[n8n creates batch state]
    B --> C[Calculate formula and prepare documents]
    C --> D[Submit instrument photo]
    D --> E[AI proposes a reading]
    E --> F{Operator confirms}
    F -->|No| D
    F -->|Yes| H[Save reading and evidence]
    C --> G[Enter result manually]
    G --> H
    H --> I{Closing requirements met}
    I -->|No| D
    I -->|Yes| J[Generate PDF package]
    J --> K[Store documents in OneDrive]
    K --> L[Send closing notification]
    K --> M[Queue tracker update]
    M --> N[Local Python bridge]
    N --> O[Update existing Excel batch row]
```

This is a functional overview, not an exact node map. Manual entry provides an alternative to photo interpretation. AI-generated readings require human confirmation.

## Components

| Component | Responsibility |
|---|---|
| Telegram bot | Batch commands, photos, status, and confirmations. |
| n8n and Data Tables | Orchestration, batch state, readings, and synchronization queues. |
| Vision model | Propose instrument readings from photos. |
| Document service | Generate formula, batching record, batch log, specifications, and a combined PDF using Python, FastAPI, openpyxl, and LibreOffice. |
| OneDrive and Microsoft Graph | Store documents and evidence by batch. |
| Mail service | Send closing notifications through Exchange. |
| Local Windows bridge | Synchronize results with Excel through a scheduled Python task. |

The local bridge is needed because the cloud service cannot directly access the internal network share. It finds an existing tracker row by batch number instead of creating a new row.

## Workflow images

These diagrams are rendered directly from the anonymized exports, preserving node positions and connections. Click an image to open the SVG and zoom in. They are diagrams, not editor screenshots.

### Enlarged sections

| Detail 1 | Detail 2 |
|---|---|
| [![Upper-left section](docs/images/workflow-detail-1.svg)](docs/images/workflow-detail-1.svg) | [![Upper-right section](docs/images/workflow-detail-2.svg)](docs/images/workflow-detail-2.svg) |

| Detail 3 | Detail 4 |
|---|---|
| [![Lower-left section](docs/images/workflow-detail-3.svg)](docs/images/workflow-detail-3.svg) | [![Lower-right section](docs/images/workflow-detail-4.svg)](docs/images/workflow-detail-4.svg) |

The detail views overlap at the edges to help follow connections. For the source files, see [main workflow](workflows/batch-processing.json), [staging workflow](workflows/batch-processing-staging.json), and [error handler](workflows/error-handler.json). Public images are enabled individually in `.gitignore`; private images remain excluded.

## Privacy and configuration

Production batches, operational tests, backups, internal documents, spreadsheets, certificates, private keys, signatures, and local configuration are excluded from publication.

Credentials, operator IDs, table references, storage links, private QC limits, and internal calendars have been removed or replaced. Public numeric examples are synthetic. All exported workflows are inactive, Telegram triggers are disabled, and saved execution data is absent. The mail server and document operator name are configurable. Proprietary spreadsheet templates and signatures are not included.

Configure secrets through n8n credentials or an external secret store. The bridge reads its API key from `N8N_API_KEY`. See [setup and publication notes](docs/setup.md) for configuration requirements, validation performed, and remaining work.

## Documentation

- [Spanish README](README.es.md)

## Repository contents

- `services/document-service/`: PDF generation source and container build.
- `services/mail-service/`: mail source and container build; unrelated integrations were omitted.
- `bridge/`: tracker synchronization, private backup utility, and configuration example.
- `workflows/`: main workflow (171 nodes), staging workflow (171 nodes), error handler (3 nodes), and 13 table schemas without rows.
- `compose.yaml`: isolated service example with no published ports or production infrastructure.
- [Setup and remaining work](docs/setup.md)

## Impact

- Batch processing went from ~20 min to ~6 min per batch (estimated).
- 45 production batches reported between August 14 and December 16, 2026.
- ~10.5 operator hours saved across those batches (estimated).

Method: retrospective estimates from one operator; estimated time saved = 45 × (20 − 6) / 60. No repeated timed trials or validated conservative range are available.

Figures come from production use in a beverage plant and are self-reported estimates.

## License

[MIT](LICENSE).

## Author

DevGCD
