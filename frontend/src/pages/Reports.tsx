import { useState } from "react";
import type { Locale } from "../types";
import { PageShell } from "../components/PageShell";
import { JsonWorkbench } from "../components/JsonWorkbench";

export default function Reports({ locale }: { locale: Locale }) {
  const [tab, setTab] = useState<"render" | "compose" | "export">("render");
  const labels = locale === "ar-SA" ? { render: "عرض تقرير", compose: "إنشاء تقرير", export: "تصدير" } : { render: "Render report", compose: "Compose report", export: "Export" };
  const endpoint = tab === "render" ? "/reports/render" : tab === "compose" ? "/reports/compose" : "/reports/export";
  const value = tab === "render" ? { report: { title: "Report preview", sections: [] }, format: "markdown" } :
    tab === "compose" ? { report_type: "financial-analysis", subject: "", locale: "en-GB", evidence_bundle: {}, fact_pack: {}, draft: {} } :
    { report: {}, format: "markdown", filename: "report.md" };
  return <PageShell title={locale === "ar-SA" ? "التقارير" : "Reports"} description={locale === "ar-SA" ? "إنشاء التقارير وعرضها وتصديرها عبر مسارات واضحة." : "Compose, render and export reports through explicit API operations."} eyebrow="REPORTING">
    <div className="tabs" role="tablist">
      {(["render", "compose", "export"] as const).map((name) => <button key={name} role="tab" aria-selected={tab === name} className={tab === name ? "tab active" : "tab"} onClick={() => setTab(name)}>{labels[name]}</button>)}
    </div>
    {tab === "export" && <div className="notice-card warning"><span className="notice-icon">!</span><div><strong>{locale === "ar-SA" ? "التصدير معطّل افتراضياً" : "Export is disabled by default."}</strong><p>{locale === "ar-SA" ? "يتطلب كتابة الملفات تفعيلًا صريحاً، وسيكون الإنشاء حصرياً دون استبدال الملفات." : "File writes require explicit enablement and must use exclusive creation without overwriting."}</p></div></div>}
    <JsonWorkbench locale={locale} path={endpoint} initialValue={JSON.stringify(value, null, 2)} disabled={tab === "export"} />
  </PageShell>;
}
