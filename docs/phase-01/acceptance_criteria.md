# Acceptance Criteria — Part 01 and Program Gates

## A. Part 01 — Planning & Architecture Acceptance

| ID | شرط القبول | دليل القبول |
|---|---|---|
| P01-AC-01 | وثيقة نطاق موثقة تشمل الأهداف والحدود والمستخدمين | project_scope.md |
| P01-AC-02 | المتطلبات الوظيفية وغير الوظيفية لها IDs واضحة | requirements/*.md |
| P01-AC-03 | MVP محدد ويمنع التوسع المبكر | mvp_scope.md |
| P01-AC-04 | اختيار تقنية مبدئي مع مبررات وتراخيص | technology_stack.md + ADR |
| P01-AC-05 | مصادر البيانات وحقوقها وحدودها موثقة | data_sources.md + source_register.md |
| P01-AC-06 | System/Data/DB/RAG/Agent/Evaluation/LLMOps architectures موثقة | architecture/*.md |
| P01-AC-07 | تدفق البيانات من المصدر حتى المستخدم موثق | data_flow.md |
| P01-AC-08 | بنية المستودع وخطة الأجزاء الأربعة عشر موثقتان | repository_structure.md + execution_roadmap.md |
| P01-AC-09 | الاختبارات والمخاطر والقرارات المفتوحة محددة | acceptance_criteria.md + risk_register.md + open_decisions.md |
| P01-AC-10 | لا توجد أداة أو خدمة أو API أو ترخيص أو مصدر بيانات يتطلب رسوماً أو اشتراكاً؛ وجميع حقوق البيانات مثبتة | cost_policy.md + data_sources.md + ADR-0002 |

**حالة Part 01:** وثائق معدّة للمراجعة. لا تعتبر معتمدة حتى يراجعها المستخدم ويوافق على القرارات المفتوحة المؤثرة.

## B. Gates لبقية الأجزاء

- Part 02: البيئة نظيفة وقابلة لإعادة الإنشاء، المتغيرات والأسرار محمية، وGit status مفهوم.
- Part 03: connector contract، بيانات المصدر، idempotency، اختبار جودة، وعدم فقد raw.
- Part 04: معادلات وfixtures معروفة النتائج، Decimal، وحدات وعملات وفترات صحيحة.
- Part 05: DCF والمضاعفات/المقارنات قابلة لإعادة الحساب، الحساسية والافتراضات معروضة.
- Part 06: معاملات/توزيعات/عوائد متصالحة مع أمثلة يدوية.
- Part 07: لا data leakage، walk-forward validation، baseline مقارنة، وuncertainty.
- Part 08: parsing/page fidelity، retrieval dataset، citation validator، injection tests.
- Part 09: كل Agent tested in isolation، tool permissions، state transitions، failure/retry tests.
- Part 10: مقاييس ذات تعريفات، golden datasets، quality gates ونتائج محفوظة.
- Part 11: تتبع end-to-end، prompt/model versions، usage/cost telemetry، rollback tested.
- Part 12: سيناريو سؤال معقد كامل من المصدر إلى التقرير مع evidence وfinancial checks.
- Part 13: واجهة عربية/إنجليزية، RTL/LTR، accessibility، API contracts، error handling.
- Part 14: unit/integration/e2e/security/performance، backup & restore، deploy instructions وproof logs.

## C. No invented thresholds

لا تُحدد نسب قبول retrieval/faithfulness أو SLA نهائية قبل إنشاء baseline على بيانات ممثلة وفحص موارد الجهاز. تُسجل الحدود ثم تعتمد كإعدادات versioned بعد مراجعة المستخدم.
