# Technology Stack — Proposed Baseline

**مبدأ الاختيار:** أقل مجموعة مجانية/مفتوحة المصدر تفي بالمتطلبات، محلية قدر الإمكان، مع فصل الواجهات لتجنب الارتباط بمزود واحد. اختيار التقنية لا يعني تثبيتها في Part 01.

| الطبقة | الاختيار المبدئي | الترخيص/الكلفة | لماذا | ما يؤجل |
|---|---|---|---|---|
| IDE | VS Code الحالي | البرنامج مثبت لدى المستخدم؛ راجع شروط Microsoft عند التوزيع | البيئة الحالية المعتمدة | لا تغيير الآن |
| Python | Python 3.12.10 الموجود | لا رسوم اشتراك | متوافق مع البيئة التي أنشئت بالفعل | لا إعادة تثبيت |
| API | FastAPI + Pydantic | MIT لـ FastAPI | واجهات typed وتوثيق OpenAPI | يضاف في Part 02/13 |
| ORM/Migrations | SQLAlchemy + Alembic | Open source؛ تدقيق تراخيص الإصدارات عند التثبيت | فصل النماذج والمخطط والترحيلات | Part 02/03 |
| Database | PostgreSQL | PostgreSQL License، مجاني للاستخدام التجاري | قاعدة علائقية موثوقة ومصدر الحقيقة | Part 03 |
| Vector Search | pgvector داخل PostgreSQL | مفتوح المصدر؛ راجع رخصة المشروع | تقليل عدد الخدمات وقاعدة واحدة للبيانات والمتجهات | Part 08 |
| Raw documents | ملفات محلية على D: + metadata في PostgreSQL | بلا خدمة SaaS | يحافظ على الملفات الأصلية وبصمتها | لا MinIO في MVP |
| Analytics | NumPy + pandas + SciPy | تراخيص مفتوحة؛ تدقيق إصدارات | جداول وحسابات وتحليل علمي | Part 03/04 |
| ML | scikit-learn كبداية؛ PyTorch عند الحاجة | BSD-3-Clause / ترخيص المشروع | نماذج تقليدية قابلة للتقييم قبل نماذج عميقة | Part 07 |
| Backend testing | pytest | مفتوح المصدر | اختبارات وحدة وتكامل | Part 02 onward |
| PDF parsing | pypdf وpdfplumber adapters | تراخيص مفتوحة؛ فحص dependencies | استخراج نص وصفحات وجداول حسب قدرات الملف | Part 08 |
| OCR | Tesseract عند الحاجة | Apache 2.0 | OCR محلي لملفات PDF المصورة | لا تثبيت الآن |
| Orchestration | LangGraph | MIT وفق مستودع المشروع/FAQ الرسمية | graph/state/routing للمسارات المتعددة | Part 09 |
| LLM runtime | Provider interface؛ local-only provider لاحقاً | لا تفعيل لخدمات cloud مدفوعة | عدم الارتباط بمزود؛ حماية التكلفة والخصوصية | اختيار النموذج بعد فحص RAM/GPU والترخيص |
| Embeddings | محلي عبر واجهة قابلة للاستبدال | يجب فحص ترخيص كل نموذج أوزان | دعم عربي/إنجليزي دون اشتراك API | benchmark قبل اختيار النموذج |
| Frontend | React + TypeScript + Vite | React MIT؛ فحص رخصة كل dependency | منظومة ناضجة وواجهة مستقلة | Part 13 |
| Charts | Apache ECharts | Apache-2.0 | رسوم تفاعلية مالية ومتعددة الأشكال | Part 13 |
| Agent/RAG eval | pytest + harness محلي؛ DeepEval اختياري محلياً | DeepEval MIT؛ تجنب/عدم تفعيل منصة SaaS | لا إرسال بيانات خارج الجهاز | Part 10 |
| Experiment tracking | MLflow محلياً | Apache-2.0 | تتبع التجارب والنماذج محلياً | Part 11 |
| Observability | OpenTelemetry + سجل محلي | Apache-2.0 components | traces وmetrics بدون SaaS | Part 11 |
| Data scheduling | Windows Task Scheduler/تشغيل Python بسيط بداية | مدمج بالنظام | أقل تعقيداً محلياً | Airflow لا يدخل MVP |
| Container runtime | لم يُعتمد بعد | لا يُختار إلا runtime مجاني قانونياً ولا يتطلب اشتراكاً أو رسوماً لسياق الاستخدام | يُؤجل التقييم؛ Podman أو التشغيل المحلي المباشر مرشحان | Part 14 |
| Version control | Git الحالي | Git مفتوح المصدر | history وbranches | ضبط هوية المشروع في Part 02 |

## قرارات تقليل التعقيد

- لا ClickHouse في MVP؛ PostgreSQL يكفي حتى تظهر أحجام/استعلامات تحليلية تثبت الحاجة.
- لا MinIO في MVP؛ تخزين ملفات محلي منظم مع metadata وSHA-256.
- لا Qdrant الآن؛ pgvector يقلل خدمة منفصلة. يُعاد تقييمه فقط عبر benchmark.
- لا Redis ما لم تظهر حاجة حقيقية للكاش/الطوابير.
- لا Airflow من اليوم الأول؛ جدولة محلية بسيطة، ثم orchestration بيانات عند زيادة DAGs.
- لا خدمة مراقبة SaaS؛ التتبع محلي.
- لا API LLM مدفوع. لا نموذج سحابي. أي نموذج محلي يخضع لرخصة weights مستقلة.

## ملاحظات على الإصدارات

الإصدارات الدقيقة للحزم لا تُثبت في هذه الوثيقة. تُختار في جزء التنفيذ بعد التحقق من توافق Python 3.12 وWindows ورخصة كل dependency، ثم تُقفل في `pyproject.toml` وlock file. لا يتم `pip install -U` عشوائياً.
