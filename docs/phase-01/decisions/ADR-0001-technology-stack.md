# ADR-0001: Baseline Technology Stack

- **Status:** Proposed — pending user approval
- **Date:** 2026-11-30

## Context

FinSight AI يحتاج هندسة بيانات وAPI وواجهة ويب وFinancial RAG ووكلاء وتقييم وLLMOps، مع شرط عدم استخدام اشتراكات أو خدمات مدفوعة.

## Decision

اعتماد خط أساس مبدئي: Python 3.12، FastAPI، React + TypeScript + Vite، PostgreSQL، pgvector، LangGraph، pytest، evaluation harness محلي، MLflow local وOpenTelemetry. تخزين الملفات محلياً في D:. استخدام ECharts للرسوم.

## Consequences

- قاعدة بيانات واحدة تقلل التعقيد.
- يفصل الكود المالي عن LLM.
- لا حاجة لخدمات SaaS إلزامية.
- يتطلب اختيار model/embedding بعد فحص الجهاز ومراجعة رخصة الأوزان.
- قد يلزم إضافة ClickHouse أو Qdrant أو object storage لاحقاً إذا أثبتت المقاييس الحاجة.

## Alternatives not selected now

- Qdrant منفصل: يؤجل لتجنب خدمة إضافية؛ pgvector كافٍ أولاً.
- ClickHouse: يؤجل حتى توجد workload تحليلية كبيرة.
- MinIO: يؤجل؛ filesystem محلي يكفي MVP.
- Airflow: يؤجل؛ جدولة محلية بسيطة في البداية.
- Docker Desktop: ليس شرطاً ولا يُعتمد حالياً. يُختار runtime مجاني لا يفرض رسوماً أو اشتراكاً على سيناريو الاستخدام، أو يُستخدم التشغيل المحلي المباشر.
