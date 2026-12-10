from __future__ import annotations

from typing import Any, Sequence

from .contracts import AgentResult


class ReportingAgent:
    name = "reporting"

    def compose(
        self, question: str, locale: str, results: Sequence[AgentResult],
        *, run_id: str, warnings: Sequence[str] = (),
    ) -> dict[str, Any]:
        successful = [item for item in results if item.status == "succeeded"]
        incomplete = [item for item in results if item.status != "succeeded"]
        if not results:
            status = "needs_clarification"
        elif incomplete and successful:
            status = "partial"
        elif incomplete:
            status = "failed"
        else:
            status = "completed"
        message_en = {
            "completed": "The requested agent tasks completed. Review the structured results, evidence and calculation assumptions below.",
            "partial": "Some agent tasks completed; other tasks were blocked or failed. The result is incomplete.",
            "failed": "The requested agent tasks did not produce a complete result. No unsupported conclusion has been generated.",
            "needs_clarification": "The request could not be safely mapped to a supported specialist task. Specify the required agent or task type.",
        }
        message_ar = {
            "completed": "اكتملت مهام الوكلاء المطلوبة. راجع النتائج المنظمة والأدلة وافتراضات الحساب أدناه.",
            "partial": "اكتملت بعض مهام الوكلاء، بينما تعذّر تنفيذ مهام أخرى أو فشلت. النتيجة غير مكتملة.",
            "failed": "لم تنتج مهام الوكلاء المطلوبة نتيجة مكتملة. لم يتم إنشاء استنتاج غير مدعوم.",
            "needs_clarification": "تعذر تصنيف الطلب بأمان ضمن مهام الوكلاء المدعومة. حدد الوكيل أو نوع المهمة المطلوب.",
        }
        return {
            "schema_version": 1,
            "run_id": run_id,
            "status": status,
            "locale": locale,
            "question": question,
            "message": message_ar[status] if locale == "ar-SA" else message_en[status],
            "sections": [
                {
                    "agent_name": item.agent_name,
                    "status": item.status,
                    "output": item.output,
                    "citations": item.citations,
                    "calculations": item.calculations,
                    "warnings": item.warnings,
                    "error_code": item.error_code,
                }
                for item in results
            ],
            "evidence_policy": {
                "citations_are_preserved": True,
                "unsupported_claims_are_not_invented": True,
                "financial_calculations_are_delegated_to_domain_engines": True,
                "forecast_is_not_a_guarantee_or_investment_recommendation": True,
            },
            "warnings": list(warnings) + [warning for item in results for warning in item.warnings],
            "completed_agents": [item.agent_name for item in successful],
            "incomplete_agents": [item.agent_name for item in incomplete],
        }
