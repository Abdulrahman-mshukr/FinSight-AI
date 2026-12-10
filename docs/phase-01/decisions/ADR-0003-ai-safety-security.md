# ADR-0003: AI Safety, Security, and Financial Integrity

- **Status:** Proposed — pending user approval
- **Date:** 2026-11-30

## Decision

- محرك Python مستقل ينفذ كل الحسابات المالية؛ LLM لا يحسب القيم الحرجة ذهنياً.
- كل أداة Agent محددة المخطط والصلاحيات وtimeout وحدود المخرجات.
- منع SQL حر وshell وarbitrary code execution للوكيل.
- المستندات المسترجعة بيانات غير موثوقة، ولا تُعامل كتعليمات.
- لا شراء/بيع أو إجراء خارجي ذي أثر دون موافقة بشرية؛ ولا توجد وظائف تداول في MVP.
- حفظ traces منظمة ومفيدة للتدقيق، دون السلسلة الداخلية الخاصة للنموذج أو أسرار المستخدم.
- نتائج AI تفصل بين fact/calculation/inference/assumption/forecast.

## Rationale

هذه الضوابط تقلل مخاطر هلوسة الحسابات، والحقن الفوري، والصلاحيات الزائدة، والتضليل بشأن مصدر الرقم.
