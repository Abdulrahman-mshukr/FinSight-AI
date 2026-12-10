import type { Locale } from "../types";
import { PageShell } from "../components/PageShell";
import { JsonWorkbench } from "../components/JsonWorkbench";

export default function FinancialAnalytics({ locale }: { locale: Locale }) {
  const initial = JSON.stringify({ records: [] }, null, 2);
  return <PageShell title={locale === "ar-SA" ? "التحليلات المالية" : "Financial analytics"} description={locale === "ar-SA" ? "تحليل السجلات المالية عبر محرك FinSight المعتمد." : "Analyse financial fact records through the approved FinSight analytics engine."} eyebrow={locale === "ar-SA" ? "التحليلات" : "ANALYTICS"}>
    <div className="notice-card"><span className="notice-icon">i</span><div><strong>{locale === "ar-SA" ? "لا ترسل بيانات حقيقية في هذه المرحلة" : "Do not submit real financial data at this stage."}</strong><p>{locale === "ar-SA" ? "تتطلب هذه العملية موائم خدمة محلية. استخدم بيانات اختبار اصطناعية فقط." : "This operation requires a local service adapter. Use synthetic test fixtures only."}</p></div></div>
    <JsonWorkbench locale={locale} path="/analytics/financial-statements" initialValue={initial} />
  </PageShell>;
}
