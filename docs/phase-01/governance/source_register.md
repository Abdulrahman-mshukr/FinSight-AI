# Source Register — Official References Reviewed

**آخر مراجعة:** 2026-11-30.  
**تنبيه:** هذا سجل بحث تقني/قانوني أولي وليس رأياً قانونياً. راجع الصفحات والشروط مرة أخرى قبل اعتماد أي connector أو إصدار تجاري.

| المجال | المصدر الرسمي | ما يدعمه | ملاحظة |
|---|---|---|---|
| Saudi market data | https://www.saudiexchange.sa/wps/portal/saudiexchange/trading/market-services/market-information-services/market-data | أنواع بيانات السوق، real-time/delayed/end-of-day وMDF | وصف المنتج لا يمنح تلقائياً حق إعادة التوزيع |
| Saudi Exchange fees | https://www.saudiexchange.sa/wps/portal/saudiexchange/rules-guidance/fees | رسوم رخص توزيع/استخدام بيانات | صفحة الرسوم تتضمن رسوماً سنوية لبعض الخدمات؛ راجعها مجدداً |
| Saudi issuer announcements | https://www.saudiexchange.sa/wps/portal/saudiexchange/newsandreports/issuer-news/issuer-announcements | إعلانات المصدرين مع فلاتر السوق والقطاع والفترة | لا تفترض وجود API مجاني أو حق إعادة نشر |
| SEC EDGAR APIs | https://www.sec.gov/search-filings/edgar-application-programming-interfaces | APIs submissions/XBRL بلا API keys | ليس مصدر أسعار أسهم |
| SEC fair access | https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data | حد الوصول العادل وإرشادات scripted access | التزم بالحد الحالي والسياسة عند التنفيذ |
| PostgreSQL license | https://www.postgresql.org/about/licence/ | PostgreSQL License، permissive | لا يغطي ترخيص البيانات التي تخزنها |
| pgvector | https://github.com/pgvector/pgvector | Vector similarity داخل PostgreSQL | فحص نسخة/ترخيص عند التثبيت |
| LangGraph | https://www.langchain.com/langgraph | الصفحة الرسمية تصف LangGraph كمفتوح المصدر MIT ومجاني | لا يعني أن خدمات LangSmith المدارة مجانية |
| FastAPI | https://fastapi.tiangolo.com/ | MIT License | راجع تراخيص dependencies المصاحبة |
| ECharts | https://echarts.apache.org/en/download.html | Apache License 2.0 | خيار للرسوم التفاعلية |
| DeepEval | https://github.com/confident-ai/deepeval | ترخيص MIT للمكتبة | المنصة المستضافة منفصلة؛ لا يلزم استخدامها |
| MLflow | https://mlflow.org/ | يصف المشروع نفسه كمفتوح المصدر Apache 2.0 | يستخدم محلياً، لا خدمة مستضافة |
| OpenTelemetry | https://github.com/open-telemetry/opentelemetry-specification/blob/main/LICENSE | Apache 2.0 | اختيار exporter محلي |
| Docker Desktop license | https://docs.docker.com/subscription-billing/desktop-license/ | متى يكون الاستخدام مجانياً ومتى يحتاج اشتراكاً | لذلك لا نفترض أنه مجاني لكل استخدام تجاري |
| Podman Desktop Windows | https://podman-desktop.io/docs/installation/windows-install | متطلبات WSL2/Hyper-V وبيئة Linux | بديل مرشح؛ لا تثبيت دون فحص متطلبات الجهاز |
| Tesseract OCR | https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE | Apache 2.0 | OCR محلي عند الحاجة |
| pypdf | https://github.com/py-pdf/pypdf/blob/main/pyproject.toml | BSD-3-Clause | فحص dependencies عند التثبيت |
| scikit-learn | https://github.com/scikit-learn/scikit-learn | BSD-3-Clause | ليس بديلاً عن اختبار صلاحية البيانات |

## Important evidence notes

- SEC توضح أن `data.sec.gov` يعرض submissions وXBRL APIs دون API keys. وتذكر سياسة الوصول أن تجاوز 10 طلبات في الثانية قد يؤدي إلى تقييد مؤقت؛ لا تُعامل هذه القيمة كحصة API مضمونة. كما أن هذه الواجهات ليست مصدراً عاماً لأسعار الأسهم اللحظية.
- Saudi Exchange تعرض market-data products متعددة، وصفحة الرسوم تذكر مبالغ سنوية لتراخيص بعض خدمات توزيع البيانات. لذلك لم نعتمد الأسعار السعودية كبيانات مجانية قابلة لإعادة التوزيع.
- تراخيص البرمجيات لا تعالج حقوق المحتوى أو البيانات المالية؛ يلزم تدقيق منفصل لكل مصدر ولكل نموذج أوزان.
