# FinSight AI — 14-Part Execution Roadmap

## ترقيم الأجزاء

هذا التقسيم يطابق الخطة ذات 14 جزءاً المتفق عليها. الجزء الأول يجمع مرحلة التخطيط صفر من الوثيقة الأصلية. الأجزاء اللاحقة تقابل مراحل التنفيذ الأصلية مع دمج العرض والتطبيق كما هو موضح.

| Part | الاسم | المخرجات الرئيسية | يعتمد على |
|---:|---|---|---|
| 01 | Project Planning & Architecture | نطاق، متطلبات، قرارات تقنية، تصاميم الأنظمة، خطة واختبارات | — |
| 02 | Development Environment & Repository Foundation | بنية المستودع، إعداد Python/Frontend، Git، config، فحوصات أولية | 01 |
| 03 | Financial Data Engine | connectors، ingestion، ETL، provenance، data quality، تخزين | 01–02 |
| 04 | Financial Analytics | statements، ratios، growth، calculation engine، financial tests | 03 |
| 05 | Equity Research & Valuation | company analysis، DCF، multiples، peer comparison، sensitivity | 03–04 |
| 06 | Portfolio Analytics | portfolios، transactions، returns، allocation، benchmarks | 03–04 |
| 07 | Risk Management & Forecasting | VaR/CVaR، volatility، drawdown، forecasting، backtesting | 03–06 |
| 08 | Financial RAG System | document ingestion، parsing/OCR، chunking، embeddings، hybrid search، citations | 02–03 |
| 09 | Financial AI Agents | tools، shared state، orchestrator، agents، workflow evaluation | 04–08 |
| 10 | AI Evaluation & Monitoring | datasets، evaluators، metrics، quality gates، monitoring dashboard data | 08–09 + 04 |
| 11 | LLMOps | provider adapters، prompt/model versions، tracing، MLflow، release/rollback | 09–10 |
| 12 | AI Research & Reporting | integrated financial assistant، research workflows، reports، evidence pack | 04–11 |
| 13 | Application Development | FastAPI product APIs، React UI، auth/access، Arabic/English, dashboards | 03–12 (incremental integration) |
| 14 | Testing & Deployment | end-to-end tests، security/performance review، backup/restore، deployment docs | 01–13 |

## طريقة تنفيذ كل جزء

كل جزء هو Complete Implementation Package، وليس ملفاً برمجياً واحداً. الحزمة تحتوي على:

1. ملفات منظمة حسب المسؤولية.
2. إعدادات ومتطلبات تشغيل محددة.
3. نقطة تشغيل واضحة.
4. اختبارات وحدة وتكامل واختبارات قبول.
5. شرح المسارات والغرض.
6. نتائج تشغيل حقيقية من جهاز المستخدم.
7. سجل قرار/تغيير عند اللزوم.
8. اعتماد صريح قبل بدء الجزء التالي.

## بوابات التوقف

- لا انتقال إذا فشل اختبار أساسي.
- لا ادعاء بنجاح اختبار لم يُشغّل.
- لا تثبيت أو تنزيل أو تحديث دون عرض السبب والحجم والمتطلبات والموقع والانتظار لموافقة المستخدم.
- لا أدوات أو APIs مدفوعة.
- لا تعديل أو حذف لملف موجود دون فحص ونسخة احتياطية مناسبة.
