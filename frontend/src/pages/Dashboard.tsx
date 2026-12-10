import { useEffect, useState } from "react";
import type { Locale, DashboardSummary, Capabilities } from "../types";
import { apiGet } from "../api/client";
import { t } from "../i18n/messages";
import { PageShell } from "../components/PageShell";
import { MetricCard } from "../components/MetricCard";
import { EmptyState } from "../components/EmptyState";

export default function Dashboard({ locale }: { locale: Locale }) {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [caps, setCaps] = useState<Capabilities | null>(null);
  const [failed, setFailed] = useState(false);
  async function refresh() {
    setFailed(false);
    try {
      const [s, c] = await Promise.all([
        apiGet<DashboardSummary>("/dashboard/summary"),
        apiGet<Capabilities>("/system/capabilities")
      ]);
      setSummary(s); setCaps(c);
    } catch { setFailed(true); }
  }
  useEffect(() => { void refresh(); }, []);
  return (
    <PageShell title={t(locale, "dashboard")} description={locale === "ar-SA" ? "نظرة عامة على جاهزية النظام والقدرات المحلية." : "An overview of local system readiness and available capabilities."} eyebrow="OVERVIEW">
      <div className="metric-grid">
        <MetricCard label={locale === "ar-SA" ? "الشركات المحددة" : "Selected companies"} value={summary?.selected_company_count == null ? "—" : String(summary.selected_company_count)} note={t(locale, "notConnected")} />
        <MetricCard label={locale === "ar-SA" ? "المصادر المعتمدة" : "Approved sources"} value={summary?.approved_source_count == null ? "—" : String(summary.approved_source_count)} note={t(locale, "notConnected")} />
        <MetricCard label={locale === "ar-SA" ? "حالة البيانات" : "Data status"} value={summary?.data_status ?? "—"} note={locale === "ar-SA" ? "لا يتم الاتصال بقاعدة البيانات تلقائياً" : "No automatic database connection"} />
        <MetricCard label={locale === "ar-SA" ? "واجهات API" : "API capabilities"} value={caps ? String(Object.values(caps.features).filter(Boolean).length) : "—"} note={locale === "ar-SA" ? "قدرات مفعّلة" : "Enabled capabilities"} />
      </div>
      {failed ? <EmptyState title={t(locale, "apiOffline")} description={locale === "ar-SA" ? "شغّل واجهة FastAPI المحلية للتحقق من حالة النظام." : "Start the local FastAPI service to retrieve system status."} /> :
        <div className="notice-card"><span className="notice-icon">i</span><div><strong>{t(locale, "noData")}</strong><p>{t(locale, "deferred")}</p></div></div>}
    </PageShell>
  );
}
