import type { Locale } from "../types";
import { PageShell } from "../components/PageShell";
import { JsonWorkbench } from "../components/JsonWorkbench";

export default function FinancialResearch({ locale }: { locale: Locale }) {
  const initial = JSON.stringify({ query: "", metadata_filters: {} }, null, 2);
  return <PageShell title={locale === "ar-SA" ? "البحوث المالية" : "Financial research"} description={locale === "ar-SA" ? "استرجاع الأدلة المحلية وفق سياسة مصادر البيانات." : "Retrieve evidence under the local source-approval and retrieval policy."} eyebrow="RESEARCH">
    <div className="notice-card warning"><span className="notice-icon">!</span><div><strong>{locale === "ar-SA" ? "الاسترجاع معطّل افتراضياً" : "Retrieval is disabled by default."}</strong><p>{locale === "ar-SA" ? "لا يعمل مزود تضمين أو نموذج تلقائياً. يتطلب التفعيل موافقة منفصلة." : "No embedding or model provider is started automatically. Explicit enablement is required."}</p></div></div>
    <JsonWorkbench locale={locale} path="/rag/retrieve" initialValue={initial} disabled />
  </PageShell>;
}
