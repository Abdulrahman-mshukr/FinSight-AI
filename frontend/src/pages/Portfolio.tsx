import type { Locale } from "../types";
import { PageShell } from "../components/PageShell";
import { JsonWorkbench } from "../components/JsonWorkbench";

export default function Portfolio({ locale }: { locale: Locale }) {
  const initial = JSON.stringify({ portfolio: {} }, null, 2);
  return <PageShell title={locale === "ar-SA" ? "المحفظة الاستثمارية" : "Portfolio"} description={locale === "ar-SA" ? "تحليل المحفظة والمعاملات والأوزان." : "Portfolio composition, transactions, allocations and performance."} eyebrow="PORTFOLIO">
    <JsonWorkbench locale={locale} path="/portfolios/analyse" initialValue={initial} />
  </PageShell>;
}
