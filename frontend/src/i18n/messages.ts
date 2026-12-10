import type { Locale } from "../types";

const messages = {
  "en-GB": {
    appName: "FinSight AI",
    tagline: "Financial intelligence workspace",
    dashboard: "Dashboard",
    analytics: "Financial analytics",
    valuation: "Valuation & DCF",
    portfolio: "Portfolio",
    risk: "Risk & forecasting",
    research: "Financial research",
    reports: "Reports",
    settings: "Settings",
    localWorkspace: "Local workspace",
    apiOnline: "API online",
    apiOffline: "API unavailable",
    notConnected: "Not connected",
    noData: "No approved financial data is connected.",
    deferred: "Dependencies are intentionally deferred until all 14 project parts are complete.",
    open: "Open",
    language: "Language",
    english: "English",
    arabic: "Arabic",
    loading: "Loading…",
    refresh: "Refresh",
    sendRequest: "Send request",
    requestJson: "Request JSON",
    invalidJson: "Invalid JSON",
    requestFailed: "Request failed",
    response: "Response",
    endpoint: "Endpoint",
    disabled: "Disabled by governance policy",
    saveLocal: "This setting is stored in this browser only."
  },
  "ar-SA": {
    appName: "FinSight AI",
    tagline: "منصة الذكاء المالي",
    dashboard: "لوحة المعلومات",
    analytics: "التحليلات المالية",
    valuation: "التقييم والتدفقات النقدية",
    portfolio: "المحفظة الاستثمارية",
    risk: "المخاطر والتنبؤ",
    research: "البحوث المالية",
    reports: "التقارير",
    settings: "الإعدادات",
    localWorkspace: "بيئة عمل محلية",
    apiOnline: "واجهة API متصلة",
    apiOffline: "واجهة API غير متاحة",
    notConnected: "غير متصل",
    noData: "لا توجد بيانات مالية معتمدة متصلة حالياً.",
    deferred: "تم تأجيل تثبيت المكونات إلى ما بعد اكتمال أجزاء المشروع الأربعة عشر.",
    open: "فتح",
    language: "اللغة",
    english: "الإنجليزية",
    arabic: "العربية",
    loading: "جارٍ التحميل…",
    refresh: "تحديث",
    sendRequest: "إرسال الطلب",
    requestJson: "بيانات الطلب بصيغة JSON",
    invalidJson: "صيغة JSON غير صالحة",
    requestFailed: "تعذّر تنفيذ الطلب",
    response: "الاستجابة",
    endpoint: "المسار",
    disabled: "معطّل وفق سياسة الحوكمة",
    saveLocal: "يُحفظ هذا الإعداد في هذا المتصفح فقط."
  }
} as const;

export type MessageKey = keyof typeof messages["en-GB"];

export function t(locale: Locale, key: MessageKey): string {
  return messages[locale][key];
}
