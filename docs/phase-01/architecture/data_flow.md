# End-to-End Data Flow

## 1. Data ingestion flow

```mermaid
sequenceDiagram
  participant S as Approved Source / User File
  participant C as Connector
  participant R as Raw Store
  participant P as Parser/Normalizer
  participant Q as Quality Rules
  participant DB as PostgreSQL
  S->>C: Fetch/import with source metadata
  C->>R: Preserve original bytes + SHA-256
  C->>P: Parsed source records
  P->>Q: Normalized candidate facts
  Q->>DB: Validated facts + provenance
  Q-->>C: Rejected records + reasons
```

## 2. Research query flow

```mermaid
sequenceDiagram
  participant U as User
  participant UI as React UI
  participant API as FastAPI
  participant O as Orchestrator
  participant R as Financial RAG
  participant F as Financial Tools
  participant L as Local LLM
  participant E as Evaluation/Trace
  U->>UI: Ask company/financial question
  UI->>API: Query + selected context
  API->>O: Create typed research run
  O->>R: Retrieve evidence with filters
  R-->>O: Chunks + source/page citations
  O->>F: Request exact financial calculation
  F-->>O: Deterministic result + formula/input references
  O->>L: Compose answer from evidence and calculations
  L-->>O: Structured answer draft
  O->>E: Trace + citation/evidence checks
  E-->>O: Validation/warnings
  O-->>API: Answer + citations + limitations
  API-->>UI: Renderable response
  UI-->>U: Evidence-led answer
```

## 3. Cross-cutting observability

Evaluation, security checks, lineage and trace events surround each stage; they are not a final isolated step. Data quality gates surround ingestion, and AI quality gates surround model/RAG/agent releases.

## 4. User-visible states

Every long workflow displays: queued, running, waiting for data, waiting for approval (where relevant), completed, partial, failed or cancelled. Partial results must be labeled partial.

## 5. Data state distinctions

- raw external source
- normalized source fact
- derived system calculation
- retrieval evidence
- LLM interpretation
- forecast/scenario
- synthetic test value

The UI must visually distinguish these classes.
