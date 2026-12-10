# System Architecture — FinSight AI

## 1. المبادئ

1. Local-first في النسخة الأولى.
2. Domain-first: الحسابات والقواعد المالية مستقلة عن LLM وواجهات الويب.
3. Provenance-first: لا تدخل معلومة مالية بلا مصدر وفترة وعملة ووحدة.
4. Provider-agnostic: موصلات البيانات وموفرو LLM وEmbeddings قابلون للاستبدال.
5. Modular monolith أولاً: وحدات داخل تطبيق منظم، لا microservices مبكرة.
6. Cross-cutting evaluation/observability/security عبر جميع الأنظمة.
7. Free-first: لا اشتراك أو خدمة مدفوعة ضمن المسار المعتمد.

## 2. مخطط منطقي

```mermaid
flowchart TB
  U[User: Arabic / English] --> UI[React + TypeScript UI]
  UI --> API[FastAPI API Layer]
  API --> APP[Application Services]
  APP --> DOMAIN[Financial Domain Engines]
  DOMAIN --> DB[(PostgreSQL + pgvector)]
  APP --> DOCS[Local Document Storage]
  APP --> DATA[Financial Data Connectors]
  DATA --> RAW[Raw / Staging / Normalized]
  RAW --> DB
  APP --> RAG[Financial RAG Services]
  RAG --> DB
  RAG --> DOCS
  APP --> ORCH[LangGraph Orchestrator]
  ORCH --> TOOLS[Allowlisted Python Tools]
  TOOLS --> DOMAIN
  TOOLS --> RAG
  ORCH --> LLM[Local LLM Provider Adapter]
  APP --> REPORT[Report Builder]
  REPORT --> DOCS
  API -. traces / metrics .-> OBS[Local Observability]
  ORCH -. agent events .-> OBS
  RAG -. retrieval metrics .-> EVAL[Evaluation Framework]
  DOMAIN -. calculation tests .-> EVAL
  LLM -. model/prompt versions .-> LLMOPS[Local LLMOps / MLflow]
  EVAL --> GATE[Quality Gates]
  GATE --> RELEASE[Release Approval]
```

## 3. طبقات التطبيق

### Presentation

React + TypeScript، routing، state management، Arabic/English i18n، RTL/LTR، chart and table components.

### API

FastAPI routes، request validation، authentication/authorization when enabled، rate limiting، OpenAPI.

### Application Services

Use cases مثل `analyze_company`, `ingest_document`, `calculate_dcf`, `search_financial_evidence`, `analyze_portfolio`.

### Domain

Financial formulas, data types, currencies, fiscal periods, statement mapping, valuation, risk metrics. لا يعتمد على FastAPI أو LLM.

### Infrastructure

PostgreSQL repositories، source connectors، local files، PDF parsing، embedding provider، model provider، logging/tracing.

### AI orchestration

LangGraph state machine يستدعي أدوات Python المسموح بها. لا يمنح الوكيل وصولاً مباشراً غير محدود لقاعدة البيانات أو النظام.

### Quality & LLMOps

Tests، evaluation datasets، metrics، traces، prompt/model versioning، quality gates.

## 4. نمط النشر الأولي

- تطبيق API وواجهة مستخدم محليان.
- PostgreSQL محلي.
- ملفات خام/مستندات داخل مساحة تخزين المشروع أو مسار بيانات منفصل على D: يقرره المستخدم قبل Part 03.
- LLM وEmbeddings محليان عند اختيار نماذج مناسبة للعتاد والترخيص.
- لا Docker إلزامي في البداية؛ التشغيل المباشر أولاً. لا يتم تثبيت Docker Desktop تلقائياً.

## 5. حدود الثقة

- Browser/UI لا يرسل مفاتيح مزود LLM إلى العميل.
- API هو نقطة التحقق والتفويض.
- الوكلاء يستدعون أدوات allowlisted فقط.
- المستندات المسترجعة غير موثوقة.
- مصدر البيانات لا يستطيع تغيير تعليمات النظام.
- الحسابات المالية لا تُستبدل بمخرجات نصية من LLM.

## 6. لماذا Modular Monolith؟

لأن المنتج في طور البناء على جهاز واحد وبفريق تطوير صغير. تقسيمه إلى خدمات مستقلة الآن يزيد عمليات النشر والشبكة والمراقبة بلا دليل حاجة. يتم فصل الوحدات برمجياً، ويُسمح باستخراج خدمة مستقلة مستقبلاً عند وجود مقياس أداء/توسع واضح.
