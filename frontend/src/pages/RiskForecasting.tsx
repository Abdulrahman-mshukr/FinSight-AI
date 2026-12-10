import type { Locale } from "../types";
import { PageShell } from "../components/PageShell";
import { JsonWorkbench } from "../components/JsonWorkbench";

export default function RiskForecasting({ locale }: { locale: Locale }) {
  const initial = JSON.stringify({ risk: {} }, null, 2);
  return <PageShell title={locale === "ar-SA" ? "المخاطر والتنبؤ" : "Risk & forecasting"} description={locale === "ar-SA" ? "إرسال سلسلة اصطناعية إلى محرك المخاطر والاختبار الخلفي." : "Submit a synthetic observation series to the risk and backtesting engine."} eyebrow="RISK">
    <JsonWorkbench locale={locale} path="/risk/analyse" initialValue={initial} />
  </PageShell>;
}
