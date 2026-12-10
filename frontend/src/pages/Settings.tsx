import type { Locale } from "../types";
import { PageShell } from "../components/PageShell";

export default function Settings({ locale }: { locale: Locale }) {
  return <PageShell title={locale === "ar-SA" ? "الإعدادات" : "Settings"} description={locale === "ar-SA" ? "اللغة والاتجاه وإعدادات التشغيل المحلي." : "Language, direction and local runtime settings."} eyebrow="PREFERENCES">
    <div className="settings-card">
      <div><span className="field-label">{locale === "ar-SA" ? "سياسة التشغيل" : "Runtime policy"}</span><h3>{locale === "ar-SA" ? "محلي فقط" : "Local only"}</h3><p>{locale === "ar-SA" ? "لا توجد خدمات سحابية أو واجهات مدفوعة." : "No cloud services or paid APIs are configured."}</p></div>
      <div><span className="field-label">{locale === "ar-SA" ? "المكونات الخارجية" : "External dependencies"}</span><h3>{locale === "ar-SA" ? "مؤجلة" : "Deferred"}</h3><p>{locale === "ar-SA" ? "سيتم تثبيتها بعد اكتمال الأجزاء الأربعة عشر واعتماد قائمة موحدة." : "Installation is deferred until all 14 parts are complete and a consolidated list is approved."}</p></div>
      <div><span className="field-label">{locale === "ar-SA" ? "الخطوط" : "Typography"}</span><h3>{locale === "ar-SA" ? "خطوط النظام" : "System fonts"}</h3><p>{locale === "ar-SA" ? "لا يتم تنزيل أو تثبيت خطوط إضافية." : "No additional fonts are downloaded or installed."}</p></div>
    </div>
  </PageShell>;
}
