# Financial Data Architecture

## 1. Pipeline

```mermaid
flowchart LR
  SRC[Approved Sources / User Files] --> CON[Data Connectors]
  CON --> RAW[Immutable Raw Landing]
  RAW --> HASH[SHA-256 + Source Metadata]
  HASH --> PARSE[Parse / Extract]
  PARSE --> STAGE[Staging Tables]
  STAGE --> NORM[Normalize Names, Periods, Currency, Units]
  NORM --> DQ[Quality Rules & Reconciliation]
  DQ -->|Pass| CORE[Canonical Financial Data]
  DQ -->|Fail| QUAR[Quarantine + Error Report]
  CORE --> ANALYTICS[Financial Calculation Engine]
  CORE --> RAG[Document Indexing]
```

## 2. Connector Contract

كل Connector يقدم:

- `source_id`, `provider_name`, `source_uri`.
- `fetch()` أو `import_file()` مع مدخلات صريحة.
- `parse()` لإرجاع records أولية مع metadata.
- `normalize()` دون فقد النص/القيمة الأصلية.
- `validate()` لإجراء فحوصات مخطط وجودة.
- `provenance()` لتسجيل وقت النشر والجمع والملف وبصمته.
- rate limit وtimeout وretry مع backoff.

لا يعرف Business Domain اسم مزود خارجي؛ يعرف `FinancialDataProvider` interface.

## 3. مناطق التخزين

- `raw/`: النسخ الأصلية، append-only قدر الإمكان.
- `staging/`: مخرجات الاستخراج المؤقتة.
- `processed/`: البيانات الموحدة التي اجتازت الفحوصات.
- `documents/`: التقارير والملفات الأصلية.
- `exports/`: التقارير التي يصدرها المستخدم.
- `quarantine/`: سجلات مرفوضة أو غير متسقة مع سبب الرفض.

المجلدات الفعلية تُنشأ في Part 03 بعد اعتماد سياسة التخزين والنسخ الاحتياطي. لا نضع ملفات بيانات ضخمة داخل Git.

## 4. Standard Financial Fact

كل fact منظم يحمل بحد أدنى:

- company/security identifier
- metric/concept + original label
- value (Decimal)
- currency + unit + scale
- period type (instant/duration), period start/end أو instant date
- fiscal year/quarter عند التوفر
- filing/publication date
- source ID / document ID / page / table / URL
- extraction method and confidence
- mapping version and validation status

## 5. Data Quality Rules

1. Schema validation.
2. Required fields and null profile.
3. Duplicate detection with natural key and source version.
4. Currency/unit consistency.
5. Period overlap and fiscal calendar checks.
6. Statement arithmetic checks where definitions permit.
7. Balance sheet balance check with tolerance configurable and reported.
8. Outlier checks as warning, not automatic deletion.
9. Corporate action/adjustment metadata for prices.
10. Reconciliation: raw record count vs accepted/rejected counts.

## 6. Idempotency and Recovery

- كل import job له `job_id`, `source_id`, `file_hash`, state, started/finished, counts.
- unique keys prevent duplicate import on rerun.
- partial failure records the completed checkpoint.
- raw files are never overwritten automatically.
- correction arrives as a new source version; prior fact remains traceable.

## 7. Currency and Units

- Store original amount, currency, scale and unit exactly as reported.
- Any conversion creates a derived record containing FX source, FX timestamp, rate and formula.
- Display rounding is separate from stored precision.
- Never assume all values in one report are SAR or USD.
