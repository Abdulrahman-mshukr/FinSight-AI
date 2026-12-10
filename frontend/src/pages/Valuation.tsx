import type { Locale } from "../types";
import { PageShell } from "../components/PageShell";
import { JsonWorkbench } from "../components/JsonWorkbench";

export default function Valuation({ locale }: { locale: Locale }) {
  const initial = JSON.stringify({ valuation: {} }, null, 2);
  return <PageShell title={locale === "ar-SA" ? "التقييم والتدفقات النقدية" : "Valuation & DCF"} description={locale === "ar-SA" ? "واجهة طلبات التقييم باستخدام محرك DCF القائم." : "Submit valuation requests to the existing DCF engine."} eyebrow="VALUATION">
    <JsonWorkbench locale={locale} path="/valuation/dcf" initialValue={initial} />
  </PageShell>;
}
