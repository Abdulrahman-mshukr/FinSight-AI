import { useEffect, useMemo, useState, type CSSProperties, type FormEvent, type ReactNode } from "react";
import FinSightBrandLogo from "../components/brand/FinSightBrandLogo";
import "./FinSightWorkspace.css";
import { LocaleSwitcher } from "../components/LocaleSwitcher";
import { FinSightSelect } from "../components/FinSightSelect";
import { RiskFactorMap } from "../components/RiskFactorMap";




type Locale = "en-GB" | "ar-SA";
type Theme = "dark" | "light";
type PageKey = "dashboard" | "markets" | "companies" | "statements" | "research" | "portfolio" | "risk" | "aiResearch" | "documents" | "agents" | "evaluation" | "llmops" | "reports" | "settings";

const NAV: { id: PageKey; icon: PageKey }[] = [
  { id: "dashboard", icon: "dashboard" }, { id: "markets", icon: "markets" }, { id: "companies", icon: "companies" },
  { id: "statements", icon: "statements" }, { id: "research", icon: "research" }, { id: "portfolio", icon: "portfolio" },
  { id: "risk", icon: "risk" }, { id: "aiResearch", icon: "aiResearch" }, { id: "documents", icon: "documents" },
  { id: "agents", icon: "agents" }, { id: "evaluation", icon: "evaluation" }, { id: "llmops", icon: "llmops" },
  { id: "reports", icon: "reports" }, { id: "settings", icon: "settings" },
];

const COPY: Record<Locale, Record<string, string>> = {
  "en-GB": {
    dashboard:"Dashboard", markets:"Markets", companies:"Companies", statements:"Financial Statements", research:"Equity Research", portfolio:"Portfolio", risk:"Risk Management", aiResearch:"AI Research", documents:"Financial Documents", agents:"AI Agents", evaluation:"AI Evaluation", llmops:"LLMOps", reports:"Reports", settings:"Settings",
    search:"Search anything...", local:"LOCAL WORKSPACE", offline:"API UNAVAILABLE", demo:"DEMO DATA", welcome:"Welcome to FinSight AI", welcomeSub:"Financial insight for better-informed decisions", marketPerformance:"Market Performance", topMovers:"Top Market Movers", aiInsights:"AI Insights", portfolioSnapshot:"Portfolio Snapshot", latestNews:"Latest News", viewDetails:"View details", marketsOverview:"Saudi Market Overview", turnover:"Turnover", marketCap:"Market Cap", sectorPerformance:"Sector Performance", marketScreener:"Market Screener", globalMarkets:"Global Markets", applyFilters:"Apply filters", allSectors:"All sectors", allSizes:"All sizes", any:"Any", companyExplorer:"Company Explorer", compare:"Compare", watchlist:"Watchlist", addWatchlist:"Add to Watchlist", removeWatchlist:"On Watchlist", overview:"Overview", financials:"Financials", ratios:"Ratios", analysis:"Analysis", peers:"Peers", incomeStatement:"Income Statement", balanceSheet:"Balance Sheet", cashFlow:"Cash Flow", metric:"Metric", year2023:"2023", year2024:"2024", year2025:"2025", growth:"Growth", revenue:"Revenue", netIncome:"Net Income", totalAssets:"Total Assets", freeCashFlow:"Free Cash Flow", calculate:"Calculate", valuationResults:"Valuation Results", fairValue:"Fair Value", portfolioOverview:"Portfolio Overview", totalReturn:"Total Return", ytdReturn:"YTD Return", holdings:"Holdings", volatility:"Volatility", var95:"VaR (95%)", sharpe:"Sharpe Ratio", maxDrawdown:"Max Drawdown", riskHeatmap:"Risk Heatmap", portfolioRisk:"Portfolio Risk", askFinSight:"Ask FinSight AI...", send:"Send", localDemoNotice:"Local demo mode. AI responses require the backend API, which is currently disconnected.", documentLibrary:"Document Library", upload:"Upload", recentDocuments:"Recent Documents", keyInsights:"Key Insights", agentWorkspace:"Agent Workspace", enabled:"Enabled", paused:"Paused", enable:"Enable", pause:"Pause", answerQuality:"Answer Quality", ragAccuracy:"RAG Accuracy", agentSuccess:"Agent Success", modelMonitoring:"Model Monitoring", requests:"Requests", tokens:"Tokens", cost:"Cost", reportBuilder:"Report Builder", generateReport:"Generate Report", includeCharts:"Include charts", includeSources:"Include sources", reportPreview:"Report Preview", appearance:"Appearance", darkMode:"Dark mode", lightMode:"Light mode", language:"Language", layout:"Layout", rightToLeft:"Right to left", leftToRight:"Left to right", apiConnection:"API connection", disconnected:"Disconnected", saveSettings:"Settings are saved locally on this device.", noApiCalls:"This interface uses local demonstration data and does not send requests to the API.", market:"Market", price:"Price", change:"Change", volume:"Volume", sector:"Sector", marketValue:"Market Value", company:"Company", symbol:"Symbol", name:"Name", action:"Action", reportReady:"Report preview generated locally.", documentReady:"Document selected locally. No upload was performed.", researchSaved:"Your prompt is kept in this local screen. Connect the API to generate an AI answer.", period:"Period", day:"1D", week:"1W", month:"1M", quarter:"3M", year:"1Y", searchCompany:"Search for a company...", searchDocuments:"Search documents...", revenueGrowth:"Revenue Growth", operatingMargin:"Operating Margin", wacc:"WACC", terminalGrowth:"Terminal Growth", assumptions:"Assumptions", scenario:"Scenario", baseCase:"Base case", stressCase:"Stress case", bestCase:"Best case", generate:"Generate", downloadCsv:"Download CSV", notifications:"Notifications", sampleData:"Illustrative sample figures — not live market prices.", noResults:"No matching results.", selectCompany:"Select a company to view its profile.", watchlistAdded:"Company added to your local watchlist.", reportType:"Report type", financialReport:"Financial Analysis Report", portfolioReport:"Portfolio Performance Report", riskReport:"Risk & Forecast Report", statementReport:"Financial Statements Report", all:"All", processing:"Local preview", marketNews:"Saudi Aramco announces strong Q1 results", rateNews:"Fed signals cautious approach to rate cuts", globalNews:"Global markets rally amid tech gains", insightsText:"The Saudi market is showing strong momentum, led by banking and energy sectors.", fileTypes:"PDF, XLSX, CSV and DOCX files", assistantLabel:"Research assistant", monitoringLabel:"Local monitoring preview", agentsNote:"Agent controls are local interface settings only. No agent is started.", score:"Score", latency:"Latency", status:"Status", sectorBanks:"Banks", sectorEnergy:"Energy", sectorTelecom:"Telecom", sectorMaterials:"Materials", sectorUtilities:"Utilities", aramco:"Saudi Aramco", rajhi:"Al Rajhi Bank", snb:"Saudi National Bank", stc:"stc", maaden:"Ma’aden", equities:"Equities", bonds:"Bonds", cash:"Cash", stocks:"Stocks", aiWorkspace:"AI Workspace", noLiveData:"Live data is unavailable because the API service is not connected."
  },
  "ar-SA": {
    dashboard:"الرئيسية", markets:"الأسواق المالية", companies:"الشركات", statements:"القوائم المالية", research:"أبحاث الأسهم", portfolio:"المحافظ الاستثمارية", risk:"إدارة المخاطر", aiResearch:"الأبحاث المالية بالذكاء الاصطناعي", documents:"المستندات المالية", agents:"وكلاء الذكاء الاصطناعي", evaluation:"تقييم الذكاء الاصطناعي", llmops:"تشغيل نماذج اللغة وإدارتها", reports:"التقارير", settings:"الإعدادات",
    search:"ابحث في المنصة...", local:"مساحة عمل محلية", offline:"خدمة API غير متصلة", demo:"بيانات تجريبية", welcome:"مرحباً بك في FinSight AI", welcomeSub:"منصة متكاملة للرؤى والتحليلات المالية", marketPerformance:"أداء الأسواق", topMovers:"الأسهم الأكثر تغيراً", aiInsights:"رؤى الذكاء الاصطناعي", portfolioSnapshot:"ملخص المحفظة", latestNews:"آخر الأخبار", viewDetails:"عرض التفاصيل", marketsOverview:"نظرة عامة على السوق السعودي", turnover:"قيمة التداول", marketCap:"القيمة السوقية", sectorPerformance:"أداء القطاعات", marketScreener:"أداة فرز السوق", globalMarkets:"الأسواق العالمية", applyFilters:"تطبيق المرشحات", allSectors:"جميع القطاعات", allSizes:"جميع الأحجام", any:"الكل", companyExplorer:"مستكشف الشركات", compare:"مقارنة", watchlist:"قائمة المتابعة", addWatchlist:"إضافة إلى قائمة المتابعة", removeWatchlist:"ضمن قائمة المتابعة", overview:"نظرة عامة", financials:"البيانات المالية", ratios:"النسب المالية", analysis:"التحليل", peers:"الشركات النظيرة", incomeStatement:"قائمة الدخل", balanceSheet:"قائمة المركز المالي", cashFlow:"قائمة التدفقات النقدية", metric:"المؤشر", year2023:"2023", year2024:"2024", year2025:"2025", growth:"النمو", revenue:"الإيرادات", netIncome:"صافي الربح", totalAssets:"إجمالي الأصول", freeCashFlow:"التدفق النقدي الحر", calculate:"احتساب القيمة", valuationResults:"نتائج التقييم", fairValue:"القيمة العادلة", portfolioOverview:"نظرة عامة على المحفظة", totalReturn:"إجمالي العائد", ytdReturn:"العائد منذ بداية العام", holdings:"المكونات الاستثمارية", volatility:"التقلب", var95:"القيمة المعرضة للمخاطر (VaR) عند مستوى ثقة 95%", sharpe:"نسبة شارب", maxDrawdown:"أقصى تراجع", riskHeatmap:"خريطة المخاطر", portfolioRisk:"مخاطر المحفظة", askFinSight:"اسأل FinSight AI...", send:"إرسال", localDemoNotice:"تعمل هذه الواجهة في وضع العرض المحلي. تتطلب الإجابات الفعلية اتصال الخدمة الخلفية، وهي غير متاحة حالياً.", documentLibrary:"مكتبة المستندات", upload:"رفع ملف", recentDocuments:"المستندات الأخيرة", keyInsights:"أهم المؤشرات", agentWorkspace:"مساحة الوكلاء", enabled:"مفعّل", paused:"متوقف مؤقتاً", enable:"تفعيل", pause:"إيقاف مؤقت", answerQuality:"جودة الإجابات", ragAccuracy:"دقة الاسترجاع المعزز بالتوليد", agentSuccess:"نجاح الوكلاء", modelMonitoring:"مراقبة النماذج", requests:"الطلبات", tokens:"الرموز النصية", cost:"التكلفة", reportBuilder:"منشئ التقارير", generateReport:"إنشاء التقرير", includeCharts:"تضمين الرسوم البيانية", includeSources:"تضمين المصادر", reportPreview:"معاينة التقرير", appearance:"المظهر", darkMode:"الوضع الداكن", lightMode:"الوضع الفاتح", language:"اللغة", layout:"اتجاه الواجهة", rightToLeft:"من اليمين إلى اليسار", leftToRight:"من اليسار إلى اليمين", apiConnection:"اتصال API", disconnected:"غير متصلة", saveSettings:"يتم حفظ الإعدادات محلياً على هذا الجهاز.", noApiCalls:"تستخدم هذه الواجهة بيانات توضيحية محلية ولا ترسل طلبات إلى واجهة API.", market:"السوق", price:"السعر", change:"التغير", volume:"حجم التداول", sector:"القطاع", marketValue:"القيمة السوقية", company:"الشركة", symbol:"الرمز", name:"الاسم", action:"الإجراء", reportReady:"تم إنشاء معاينة التقرير محلياً.", documentReady:"تم اختيار الملف محلياً، ولم يتم رفعه إلى أي خادم.", researchSaved:"حُفظ طلبك في هذه الشاشة محلياً. يلزم اتصال خدمة API لإنتاج إجابة من الذكاء الاصطناعي.", period:"الفترة", day:"يوم", week:"أسبوع", month:"شهر", quarter:"3 أشهر", year:"سنة", searchCompany:"ابحث عن شركة...", searchDocuments:"ابحث في المستندات...", revenueGrowth:"نمو الإيرادات", operatingMargin:"هامش الربح التشغيلي", wacc:"متوسط تكلفة رأس المال", terminalGrowth:"معدل النمو النهائي", assumptions:"الافتراضات", scenario:"السيناريو", baseCase:"الأساسي", stressCase:"سيناريو الضغط", bestCase:"المتفائل", generate:"إنشاء", downloadCsv:"تنزيل CSV", notifications:"الإشعارات", sampleData:"بيانات توضيحية لأغراض العرض فقط؛ ولا تمثل أسعاراً أو قيماً سوقية مباشرة.", noResults:"لا توجد نتائج مطابقة.", selectCompany:"اختر شركة لعرض ملفها.", watchlistAdded:"تمت إضافة الشركة إلى قائمة المتابعة المحلية.", reportType:"نوع التقرير", financialReport:"تقرير التحليل المالي", portfolioReport:"تقرير أداء المحفظة", riskReport:"تقرير المخاطر والتوقعات", statementReport:"تقرير القوائم المالية", all:"الكل", processing:"معاينة محلية", marketNews:"أرامكو تعلن نتائج قوية للربع الأول", rateNews:"الفيدرالي يشير إلى نهج حذر بشأن خفض الفائدة", globalNews:"ارتفاع الأسواق العالمية بدعم مكاسب التقنية", insightsText:"يُظهر السوق السعودي زخماً إيجابياً تقوده قطاعات البنوك والطاقة.", fileTypes:"أنواع الملفات المدعومة: PDF وXLSX وCSV وDOCX", assistantLabel:"مساعد الأبحاث", monitoringLabel:"معاينة مراقبة محلية", agentsNote:"إعدادات الوكلاء محلية فقط، ولا يتم تشغيل أي وكيل.", score:"التقييم", latency:"زمن الاستجابة", status:"الحالة", sectorBanks:"البنوك", sectorEnergy:"الطاقة", sectorTelecom:"الاتصالات", sectorMaterials:"المواد الأساسية", sectorUtilities:"المرافق", aramco:"أرامكو السعودية", rajhi:"مصرف الراجحي", snb:"البنك الأهلي السعودي", stc:"stc", maaden:"معادن", equities:"أسهم", bonds:"سندات", cash:"نقد", stocks:"أسهم", aiWorkspace:"مساحة الذكاء الاصطناعي", noLiveData:"لا تتوفر البيانات المباشرة لأن خدمة API غير متصلة."
  }
};

const tr = (locale: Locale, key: string) => COPY[locale][key] ?? key;

const LOCAL_TEXT: Record<Locale, Record<string, string>> = {
  "en-GB": {
    "FINANCIAL INTELLIGENCE / OVERVIEW": "FINANCIAL INTELLIGENCE / OVERVIEW",
    "this month": "this month", "Equities": "Equities", "Bonds": "Bonds", "Cash": "Cash", "Equity": "Equities",
    "MARKET INTELLIGENCE": "MARKET INTELLIGENCE", "Saudi Market": "Saudi market", "Global Markets": "Global markets", "Market Screener": "Market screener", "Charts": "Charts",
    "All Sectors": "All sectors", "All Sizes": "All sizes", "Large Cap": "Large-cap", "Mid Cap": "Mid-cap", "Small Cap": "Small-cap", "P/E Ratio": "Price-to-earnings ratio", "Any": "Any", "Under 15": "Below 15", "Above 25": "Above 25",
    "GLOBAL MARKET COVERAGE": "GLOBAL MARKET COVERAGE", "COMPANY INTELLIGENCE": "COMPANY INTELLIGENCE", "Overview": "Overview", "Financials": "Financials", "Ratios": "Key ratios", "Analysis": "Analysis", "Peers": "Peer comparison",
    "Market Cap": "Market capitalisation", "Dividend Yield": "Dividend yield", "52W Range": "52-week range", "Illustrative {tab} data for {company}. Select another tab to explore the company profile.": "Illustrative {tab} data for {company}. Select another tab to explore the company profile.",
    "Operating Income": "Operating profit", "Earnings per Share": "Earnings per share", "Total Liabilities": "Total liabilities", "Shareholders’ Equity": "Shareholders’ equity", "Cash & Equivalents": "Cash and cash equivalents", "Operating Cash Flow": "Cash flow from operating activities", "Capital Expenditure": "Capital expenditure", "Financing Cash Flow": "Cash flow from financing activities",
    "FINANCIAL DATA": "FINANCIAL DATA", "Revenue": "Revenue", "Net Income": "Net profit",
    "VALUATION & EQUITY RESEARCH": "VALUATION & EQUITY RESEARCH", "Discounted cash flow model · Illustrative assumptions": "Discounted cash flow (DCF) model · Illustrative assumptions", "Valuation Model – DCF": "Discounted cash flow valuation", "Valuation recalculated locally from the selected assumptions.": "Valuation recalculated locally using the selected assumptions.", "Upside +13.3%": "Indicative upside: +13.3%", "Illustrative DCF output. Not investment advice or a live quote.": "Illustrative DCF estimate only. This is not investment advice or a live market quote.",
    "WEALTH & ASSET ALLOCATION": "WEALTH & ASSET ALLOCATION", "PORTFOLIO VALUE": "PORTFOLIO VALUE", "Asset Allocation": "Asset allocation", "Weight": "Weight",
    "RISK ANALYTICS": "RISK ANALYTICS", "Portfolio exposure, drawdown and scenario monitoring": "Portfolio exposure, drawdown and scenario analysis", "Within range": "Within the illustrative range", "95% confidence": "95% confidence level", "Historical": "Historical measure", "Low": "Low", "Moderate": "Moderate", "High": "High", "Portfolio Beta": "Portfolio beta", "Concentration": "Concentration", "Liquidity": "Liquidity", "Illustrative scenario result": "Illustrative scenario outcome",
    "AI-POWERED FINANCIAL RESEARCH": "AI-POWERED FINANCIAL RESEARCH", "FinSight Research Assistant": "FinSight Research Assistant", "How can I help with your financial research?": "How can I support your financial research?", "Local demo · No API request": "Local demonstration · No API request is made", "Suggested research": "Suggested research", "Compare Saudi banking sector profitability": "Compare profitability across the Saudi banking sector", "Review Aramco cash flow trends": "Review Saudi Aramco’s cash flow trends", "Summarise portfolio risk exposures": "Summarise portfolio risk exposures", "Explain current valuation assumptions": "Explain the valuation assumptions used in this model",
    "DOCUMENT INTELLIGENCE": "DOCUMENT INTELLIGENCE", "ANNUAL FINANCIAL REPORT": "ANNUAL FINANCIAL REPORT", "Financial Performance": "Financial performance", "Executive overview and key financial indicators": "Executive overview and principal financial indicators", "Revenue increased by 4.2%": "Revenue increased by 4.2%", "Net income grew by 6.1%": "Net profit increased by 6.1%", "Strong cash position": "Strong cash position", "Preview illustration — original document content is not being processed.": "Illustrative preview only. The original document has not been uploaded or processed.",
    "Research Agent": "Research agent", "Financial Agent": "Financial analysis agent", "Valuation Agent": "Valuation agent", "Risk Agent": "Risk analysis agent", "Forecasting Agent": "Forecasting agent", "Reporting Agent": "Reporting agent", "Portfolio Agent": "Portfolio agent", "Orchestrator": "Workflow orchestrator", "AUTONOMOUS WORKFLOWS": "AUTONOMOUS WORKFLOWS",
    "MODEL QUALITY & GOVERNANCE": "MODEL QUALITY & GOVERNANCE", "Evaluation scores shown as illustrative monitoring metrics": "Illustrative model-evaluation metrics; no live evaluation is running.", "Quality metrics": "Quality metrics", "Quality trend": "Quality trend", "Faithfulness": "Faithfulness", "Groundedness": "Groundedness", "Relevance": "Relevance",
    "MODEL OPERATIONS": "MODEL OPERATIONS", "Illustrative": "Illustrative", "Within target": "Within the illustrative target", "Runtime status": "Runtime status", "Local UI": "Local interface", "Available": "Available", "API service": "API service", "Disconnected": "Disconnected", "Model provider": "Model provider", "Not queried": "Not queried", "Agent workers": "Agent workers", "Not started": "Not started",
    "REPORTING & EXPORTS": "REPORTING & EXPORTS", "Create a local report preview from illustrative workspace data": "Create a report preview using illustrative workspace data.", "Financial Analysis Report": "Financial analysis report", "Portfolio Performance Report": "Portfolio performance report", "Risk & Forecast Report": "Risk and forecasting report", "Financial Statements Report": "Financial statements report", "Prepared in local demonstration mode · 28 April 2025": "Prepared in local demonstration mode · Illustrative period: Q1 2025", "Illustrative figures · No external sources queried": "Illustrative figures · No external sources consulted", "Preview ready": "Preview ready",
    "WORKSPACE PREFERENCES": "WORKSPACE PREFERENCES", "Choose the workspace colour scheme": "Choose the workspace colour scheme.", "English and formal Arabic": "English (UK) and Modern Standard Arabic", "Automatically follows the selected language": "The layout direction follows the selected language.", "WORKSPACE": "WORKSPACE", "API OFFLINE": "API UNAVAILABLE", "Local workspace status": "Local workspace status", "Close navigation": "Close navigation", "Close navigation overlay": "Close navigation overlay", "Open navigation": "Open navigation", "Open settings": "Open settings",
    "Sample data": "Sample data", "Overview of sample data": "Overview of sample data", "Turnover": "Turnover", "Market capitalisation": "Market capitalisation", "Sector": "Sector", "Energy": "Energy", "Banks": "Banks", "Telecom": "Telecommunications", "Materials": "Basic materials", "Filters applied locally": "Filters applied locally", "Revenue growth": "Revenue growth", "Net margin": "Net margin", "ROE": "Return on equity", "AST · UTC+3": "Arabia Standard Time · UTC+3", "Section": "Section", "Value": "Value", "Report": "Report", "Mode": "Mode", "Local demonstration": "Local demonstration", "Sources": "Sources", "English (UK)": "English (UK)", "Risk cell": "Risk cell", "Local demonstration workspace": "Local demonstration workspace"
  },
  "ar-SA": {
    "FINANCIAL INTELLIGENCE / OVERVIEW": "الذكاء المالي / نظرة عامة", "this month": "هذا الشهر", "Equities": "الأسهم", "Bonds": "السندات", "Cash": "النقد", "Equity": "الأسهم",
    "MARKET INTELLIGENCE": "ذكاء الأسواق المالية", "Saudi Market": "السوق السعودي", "Global Markets": "الأسواق العالمية", "Market Screener": "أداة فرز الأسواق", "Charts": "الرسوم البيانية",
    "All Sectors": "جميع القطاعات", "All Sizes": "جميع الأحجام", "Large Cap": "الشركات ذات القيمة السوقية الكبيرة", "Mid Cap": "الشركات ذات القيمة السوقية المتوسطة", "Small Cap": "الشركات ذات القيمة السوقية الصغيرة", "P/E Ratio": "مكرر الربحية", "Any": "الكل", "Under 15": "أقل من 15", "Above 25": "أعلى من 25",
    "GLOBAL MARKET COVERAGE": "نطاق تغطية الأسواق العالمية", "COMPANY INTELLIGENCE": "معلومات الشركات وتحليلها", "Overview": "نظرة عامة", "Financials": "البيانات المالية", "Ratios": "النسب المالية", "Analysis": "التحليل", "Peers": "الشركات النظيرة",
    "Market Cap": "القيمة السوقية", "Dividend Yield": "عائد التوزيعات", "52W Range": "نطاق 52 أسبوعاً", "Illustrative {tab} data for {company}. Select another tab to explore the company profile.": "بيانات توضيحية لقسم {tab} تخص {company}. اختر قسماً آخر لاستعراض مزيد من المعلومات عن الشركة.",
    "Operating Income": "الربح التشغيلي", "Earnings per Share": "ربحية السهم", "Total Liabilities": "إجمالي الالتزامات", "Shareholders’ Equity": "حقوق الملكية", "Cash & Equivalents": "النقد وما يعادله", "Operating Cash Flow": "التدفقات النقدية من الأنشطة التشغيلية", "Capital Expenditure": "النفقات الرأسمالية", "Financing Cash Flow": "التدفقات النقدية من الأنشطة التمويلية",
    "FINANCIAL DATA": "البيانات المالية", "Revenue": "الإيرادات", "Net Income": "صافي الربح",
    "VALUATION & EQUITY RESEARCH": "التقييم وأبحاث الأسهم", "Discounted cash flow model · Illustrative assumptions": "نموذج التدفقات النقدية المخصومة · افتراضات توضيحية", "Valuation Model – DCF": "نموذج التقييم بالتدفقات النقدية المخصومة", "Valuation recalculated locally from the selected assumptions.": "أُعيد احتساب التقييم محلياً وفق الافتراضات المحددة.", "Upside +13.3%": "العائد السعري المحتمل: ‎+13.3%", "Illustrative DCF output. Not investment advice or a live quote.": "نتيجة توضيحية لنموذج التدفقات النقدية المخصومة؛ وليست توصية استثمارية أو سعراً سوقياً مباشراً.",
    "WEALTH & ASSET ALLOCATION": "الثروة وتوزيع الأصول", "PORTFOLIO VALUE": "قيمة المحفظة", "Asset Allocation": "توزيع الأصول", "Weight": "الوزن النسبي",
    "RISK ANALYTICS": "تحليل المخاطر", "Portfolio exposure, drawdown and scenario monitoring": "تحليل انكشاف المحفظة والتراجع والسيناريوهات", "Within range": "ضمن النطاق التوضيحي", "95% confidence": "مستوى ثقة 95%", "Historical": "تاريخي", "Low": "منخفض", "Moderate": "متوسط", "High": "مرتفع", "Portfolio Beta": "معامل بيتا للمحفظة", "Concentration": "التركّز الاستثماري", "Liquidity": "السيولة", "Illustrative scenario result": "نتيجة سيناريو توضيحية",
    "AI-POWERED FINANCIAL RESEARCH": "أبحاث مالية مدعومة بالذكاء الاصطناعي", "FinSight Research Assistant": "مساعد FinSight للأبحاث المالية", "How can I help with your financial research?": "كيف يمكنني مساعدتك في أبحاثك المالية؟", "Local demo · No API request": "عرض محلي تجريبي · لا يُرسل أي طلب إلى API", "Suggested research": "موضوعات بحث مقترحة", "Compare Saudi banking sector profitability": "قارن ربحية الشركات في القطاع المصرفي السعودي", "Review Aramco cash flow trends": "حلّل اتجاهات التدفقات النقدية لأرامكو السعودية", "Summarise portfolio risk exposures": "لخّص أوجه المخاطر والانكشاف في المحفظة", "Explain current valuation assumptions": "وضّح الافتراضات المستخدمة في نموذج التقييم",
    "DOCUMENT INTELLIGENCE": "تحليل المستندات المالية", "ANNUAL FINANCIAL REPORT": "التقرير المالي السنوي", "Financial Performance": "الأداء المالي", "Executive overview and key financial indicators": "ملخص تنفيذي وأبرز المؤشرات المالية", "Revenue increased by 4.2%": "ارتفعت الإيرادات بنسبة 4.2%", "Net income grew by 6.1%": "ارتفع صافي الربح بنسبة 6.1%", "Strong cash position": "مركز نقدي قوي", "Preview illustration — original document content is not being processed.": "معاينة توضيحية فقط؛ لم يُرفع المستند الأصلي ولم تتم معالجته.",
    "Research Agent": "وكيل الأبحاث", "Financial Agent": "وكيل التحليل المالي", "Valuation Agent": "وكيل التقييم", "Risk Agent": "وكيل المخاطر", "Forecasting Agent": "وكيل التنبؤات", "Reporting Agent": "وكيل إعداد التقارير", "Portfolio Agent": "وكيل المحافظ الاستثمارية", "Orchestrator": "منسّق سير العمل", "AUTONOMOUS WORKFLOWS": "مسارات العمل المؤتمتة",
    "MODEL QUALITY & GOVERNANCE": "جودة النماذج وحوكمتها", "Evaluation scores shown as illustrative monitoring metrics": "مؤشرات توضيحية لمراقبة جودة النماذج؛ ولا يجري تنفيذ تقييم فعلي حالياً.", "Quality metrics": "مقاييس الجودة", "Quality trend": "اتجاهات الجودة", "Faithfulness": "مدى الالتزام بالمصدر", "Groundedness": "الاستناد إلى المصادر", "Relevance": "مدى الصلة",
    "MODEL OPERATIONS": "تشغيل النماذج وإدارتها", "Illustrative": "قيمة توضيحية", "Within target": "ضمن المستهدف التوضيحي", "Runtime status": "حالة التشغيل", "Local UI": "الواجهة المحلية", "Available": "متاحة", "API service": "خدمة API", "Disconnected": "غير متصلة", "Model provider": "موفّر النموذج", "Not queried": "لم يُستعلم عنه", "Agent workers": "عمليات الوكلاء", "Not started": "لم يبدأ التشغيل",
    "REPORTING & EXPORTS": "التقارير والتصدير", "Create a local report preview from illustrative workspace data": "أنشئ معاينة تقرير محلية باستخدام بيانات توضيحية لمساحة العمل.", "Financial Analysis Report": "تقرير التحليل المالي", "Portfolio Performance Report": "تقرير أداء المحفظة", "Risk & Forecast Report": "تقرير المخاطر والتوقعات", "Financial Statements Report": "تقرير القوائم المالية", "Prepared in local demonstration mode · 28 April 2025": "أُعدّ في وضع العرض المحلي · الفترة التوضيحية: الربع الأول 2025", "Illustrative figures · No external sources queried": "أرقام توضيحية · لم تُستعلم أي مصادر خارجية", "Preview ready": "المعاينة جاهزة",
    "WORKSPACE PREFERENCES": "تفضيلات مساحة العمل", "Choose the workspace colour scheme": "اختر نظام ألوان مساحة العمل.", "English and formal Arabic": "الإنجليزية البريطانية والعربية الفصحى المعاصرة", "Automatically follows the selected language": "يتبع اتجاه الواجهة اللغة المختارة تلقائياً.", "WORKSPACE": "مساحة العمل", "API OFFLINE": "خدمة API غير متصلة", "Local workspace status": "حالة مساحة العمل المحلية", "Close navigation": "إغلاق قائمة التنقل", "Close navigation overlay": "إغلاق طبقة قائمة التنقل", "Open navigation": "فتح قائمة التنقل", "Open settings": "فتح الإعدادات",
    "Sample data": "بيانات توضيحية", "Overview of sample data": "نظرة عامة على البيانات التوضيحية", "Turnover": "قيمة التداول", "Market capitalisation": "القيمة السوقية", "Sector": "القطاع", "Energy": "الطاقة", "Banks": "البنوك", "Telecom": "الاتصالات", "Materials": "المواد الأساسية", "Filters applied locally": "طُبّقت المرشحات محلياً", "Revenue growth": "نمو الإيرادات", "Net margin": "هامش صافي الربح", "ROE": "العائد على حقوق الملكية", "AST · UTC+3": "التوقيت العربي القياسي · UTC+3", "Section": "القسم", "Value": "القيمة", "Report": "التقرير", "Mode": "الوضع", "Local demonstration": "عرض محلي توضيحي", "Sources": "المصادر", "English (UK)": "الإنجليزية البريطانية", "Risk cell": "خلية المخاطر", "Local demonstration workspace": "مساحة عمل للعرض التوضيحي المحلي"
  }
};

const tx = (locale: Locale, text: string): string => LOCAL_TEXT[locale][text] ?? text;

const ICON_PATHS: Record<string, ReactNode> = {
  search: <><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></>,
  bell: <><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/><path d="M10 21h4"/></>,
  user: <><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></>,
  chevron: <path d="m6 9 6 6 6-6"/>,
  chevronRight: <path d="m9 6 6 6-6 6"/>,
  arrowRight: <><path d="M4 12h15"/><path d="m13 6 6 6-6 6"/></>,
  send: <><path d="m22 2-7 20-4-9-9-4z"/><path d="M22 2 11 13"/></>,
  arrow: <><path d="M7 17 17 7"/><path d="M7 7h10v10"/></>,
  grid: <><rect x="3" y="3" width="8" height="8" rx="1.5"/><rect x="13" y="3" width="8" height="8" rx="1.5"/><rect x="3" y="13" width="8" height="8" rx="1.5"/><rect x="13" y="13" width="8" height="8" rx="1.5"/></>,
  globe: <><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18"/></>,
  download: <><path d="M12 3v12m-5-5 5 5 5-5"/><path d="M5 17v4h14v-4"/></>,
  plus: <><path d="M12 5v14M5 12h14"/></>,
  filter: <><path d="M3 5h18l-7 8v5l-4 2v-7L3 5z"/></>,
  close: <><path d="m6 6 12 12M18 6 6 18"/></>,
  sparkles: <><path d="m12 2 1.7 6.3L20 10l-6.3 1.7L12 18l-1.7-6.3L4 10l6.3-1.7L12 2z"/><path d="m19 16 .8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8L19 16z"/></>,
  lightbulb: <><path d="M9 18h6m-5 3h4"/><path d="M8.5 14.5a7 7 0 1 1 7 0c-.8.6-1.2 1.4-1.3 2.5H9.8c-.1-1.1-.5-1.9-1.3-2.5z"/><path d="M12 4v2M5.5 7l1.5 1M18.5 7 17 8"/></>,
  brainCircuit: <><path d="M9 4a3 3 0 0 0-5 2 3 3 0 0 0 0 5 3.5 3.5 0 0 0 2 6 3 3 0 0 0 5 2V5a3 3 0 0 0-2-1z"/><path d="M15 4a3 3 0 0 1 5 2 3 3 0 0 1 0 5 3.5 3.5 0 0 1-2 6 3 3 0 0 1-5 2V5a3 3 0 0 1 2-1z"/><path d="M8 8h2m4 0h2M8 14h2m4 0h2M12 2v20"/></>,
  upload: <><path d="M12 16V4m-5 5 5-5 5 5"/><path d="M4 16v4h16v-4"/></>,
  menu: <><path d="M4 6h16M4 12h16M4 18h16"/></>,
  more: <><circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/></>,
  dashboard: <><rect x="3" y="3" width="8" height="8" rx="1.5"/><rect x="13" y="3" width="8" height="5" rx="1.5"/><rect x="13" y="10" width="8" height="11" rx="1.5"/><rect x="3" y="13" width="8" height="8" rx="1.5"/></>,
  markets: <><path d="M3 20h18M5 17l5-5 3 3 6-8"/><path d="M15 7h4v4"/></>,
  companies: <><rect x="4" y="3" width="16" height="18" rx="1.5"/><path d="M9 7h2m2 0h2M9 11h2m2 0h2M9 15h2m2 0h2M10 21v-3h4v4"/></>,
  statements: <><path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9 12h7M9 16h7"/></>,
  research: <><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5M7 12l2-2 2 1 3-4"/></>,
  portfolio: <><rect x="3" y="7" width="18" height="14" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 12h18M10 12v2h4v-2"/></>,
  risk: <><path d="M12 3 20 6v5c0 5-3.4 8-8 10-4.6-2-8-5-8-10V6z"/><path d="M12 8v5m0 3h.01"/></>,
  aiResearch: <><path d="M9 4a3 3 0 0 0-5 2 3 3 0 0 0 0 5 3.5 3.5 0 0 0 2 6 3 3 0 0 0 5 2V5a3 3 0 0 0-2-1z"/><path d="M15 4a3 3 0 0 1 5 2 3 3 0 0 1 0 5 3.5 3.5 0 0 1-2 6 3 3 0 0 1-5 2V5a3 3 0 0 1 2-1z"/><path d="M8 8h2m4 0h2M8 14h2m4 0h2"/></>,
  documents: <><path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9 13h7M9 17h5"/><path d="M3 7v14"/></>,
  agents: <><rect x="4" y="7" width="16" height="13" rx="3"/><path d="M12 3v4M9 12h.01M15 12h.01M9 16h6M2 11v5m20-5v5"/></>,
  evaluation: <><path d="M4 19a9 9 0 1 1 16 0"/><path d="m12 13 4-4M7 19h10"/><circle cx="12" cy="13" r="1"/></>,
  llmops: <><circle cx="5" cy="6" r="2"/><circle cx="19" cy="6" r="2"/><circle cx="12" cy="18" r="2"/><path d="M7 7.5 10.5 16M17 7.5 13.5 16M7 6h10"/></>,
  reports: <><path d="M4 20V4M4 20h17"/><rect x="7" y="12" width="3" height="5" rx=".5"/><rect x="12" y="8" width="3" height="9" rx=".5"/><rect x="17" y="5" width="3" height="12" rx=".5"/></>,
  settings: <><path d="M4 6h16M4 12h16M4 18h16"/><circle cx="9" cy="6" r="2" fill="currentColor" stroke="none"/><circle cx="15" cy="12" r="2" fill="currentColor" stroke="none"/><circle cx="11" cy="18" r="2" fill="currentColor" stroke="none"/></>,
  newsMarket: <><path d="M3 21h18M5 21V8l7-5 7 5v13"/><path d="M9 21v-7h6v7M8 10h.01M12 10h.01M16 10h.01"/></>,
  newsRates: <><path d="M3 12h4l3-7 4 14 3-7h4"/></>,
  newsGlobal: <><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18"/></>,
  calculator: <><rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 7h8M8 12h2m4 0h2M8 16h2m4 0h2"/></>,
  chart: <><path d="M3 20h18M5 17l5-5 3 2 6-8"/><path d="M15 6h4v4"/></>,
  chartLine: <><path d="M3 20h18M5 16l4-5 4 3 6-8"/><path d="M15 6h4v4"/></>,
  shieldCheck: <><path d="M12 3 20 6v5c0 5-3.4 8-8 10-4.6-2-8-5-8-10V6z"/><path d="m8.5 12 2.2 2.2 4.8-5"/></>,
  activity: <><path d="M3 12h4l3-7 4 14 3-7h4"/></>,
  fileChart: <><path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9 17v-3m3 3v-6m3 6v-4"/></>,
  fileText: <><path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9 12h7M9 16h7"/></>,
  wallet: <><path d="M4 6h15a2 2 0 0 1 2 2v11H5a2 2 0 0 1-2-2V6a3 3 0 0 1 3-3h12"/><path d="M16 12h5M17 12h.01"/></>,
  workflow: <><rect x="3" y="4" width="6" height="6" rx="1.5"/><rect x="15" y="4" width="6" height="6" rx="1.5"/><rect x="9" y="16" width="6" height="5" rx="1.5"/><path d="M9 7h6m-3 0v9"/></>,
  trendingUp: <><path d="M3 17 9 11l4 4 8-9"/><path d="M15 6h6v6"/></>
};

function Icon({ name, className }: { name: string; className?: string }) {
  return <svg className={`fs-icon${className ? ` ${className}` : ""}`} data-icon={name} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">{ICON_PATHS[name] ?? ICON_PATHS.grid}</svg>;
}

function Sparkline({ values, tone = "cyan" }: { values: number[]; tone?: string }) {
  const min = Math.min(...values), max = Math.max(...values), span = max - min || 1;
  const points = values.map((v, i) => `${(i / Math.max(1, values.length - 1)) * 120},${34 - ((v - min) / span) * 28}`).join(" ");
  return <svg className={`fs-spark fs-${tone}`} viewBox="0 0 120 40" preserveAspectRatio="none" aria-hidden="true"><polyline points={points} fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" /></svg>;
}

function LineChart({ height = 190, compact = false }: { height?: number; compact?: boolean }) {
  const series = [
    { values:[20,24,22,31,28,36,35,44,42,51,48,59,62,60,70,74,72,82,79,90], color:"#25c4a5" },
    { values:[14,18,17,23,25,29,34,32,42,45,43,55,58,54,63,66,72,70,82,86], color:"#35a8ff" },
    { values:[10,12,15,13,21,20,25,30,28,36,34,42,46,44,52,57,55,64,68,72], color:"#9d82ff" }
  ];
  const toPoints = (values:number[]) => values.map((v,i)=>`${16+i*28},${145-v*1.25}`).join(" ");
  return <svg className={`fs-line-chart ${compact ? "compact" : ""}`} style={{height}} viewBox="0 0 560 170" preserveAspectRatio="none" role="img" aria-label={document.documentElement.lang==="ar-SA"?"رسم بياني توضيحي لأداء السوق":"Illustrative market performance chart"}>
    {[25,60,95,130].map(y=><line key={y} x1="12" y1={y} x2="550" y2={y} className="fs-chart-grid" />)}
    {series.map((s,i)=><polyline key={i} points={toPoints(s.values)} fill="none" stroke={s.color} strokeWidth={compact?2:2.6} strokeLinecap="round" strokeLinejoin="round" />)}
    {!compact && <g className="fs-chart-axis"><text x="14" y="164">10:00</text><text x="180" y="164">12:00</text><text x="350" y="164">14:00</text><text x="510" y="164">16:00</text></g>}
  </svg>;
}

function Panel({ title, children, action, className = "" }: { title: string; children: ReactNode; action?: ReactNode; className?: string }) {
  return <section className={`fs-panel ${className}`}><div className="fs-panel-head"><h3>{title}</h3>{action}</div>{children}</section>;
}

function PageHeading({ eyebrow, title, subtitle }: { eyebrow: string; title: string; subtitle?: string }) {
  return <div className="fs-page-heading"><div className="fs-eyebrow">{eyebrow}</div><h1>{title}</h1>{subtitle && <p>{subtitle}</p>}</div>;
}

function StatCard({ label, value, change, tone = "cyan", points = [12,18,16,22,20,29,32,35] }: { label:string; value:string; change:string; tone?:string; points?:number[] }) {
  return <div className="fs-stat-card"><div className="fs-stat-top"><span>{label}</span><span className="fs-stat-menu"><Icon name="more"/></span></div><strong><bdi dir="auto">{value}</bdi></strong><div className="fs-stat-bottom"><span className="fs-positive"><bdi dir="auto">{change}</bdi></span><Sparkline values={points} tone={tone}/></div></div>;
}

const WORKSPACE_TAB_LABELS_AR: Record<string, string> = {
  "Income Statement": "\u0642\u0627\u0626\u0645\u0629 \u0627\u0644\u062f\u062e\u0644",
  "Balance Sheet": "\u0642\u0627\u0626\u0645\u0629 \u0627\u0644\u0645\u0631\u0643\u0632 \u0627\u0644\u0645\u0627\u0644\u064a",
  "Cash Flow": "\u0627\u0644\u062a\u062f\u0641\u0642\u0627\u062a \u0627\u0644\u0646\u0642\u062f\u064a\u0629",
  "Cash Flow Statement": "\u0642\u0627\u0626\u0645\u0629 \u0627\u0644\u062a\u062f\u0641\u0642\u0627\u062a \u0627\u0644\u0646\u0642\u062f\u064a\u0629",
  "Overview": "\u0646\u0638\u0631\u0629 \u0639\u0627\u0645\u0629",
  "Financials": "\u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a \u0627\u0644\u0645\u0627\u0644\u064a\u0629",
  "Ratios": "\u0627\u0644\u0646\u0633\u0628 \u0627\u0644\u0645\u0627\u0644\u064a\u0629",
  "Analysis": "\u0627\u0644\u062a\u062d\u0644\u064a\u0644",
  "Peers": "\u0627\u0644\u0634\u0631\u0643\u0627\u062a \u0627\u0644\u0646\u0638\u064a\u0631\u0629"
};
function getWorkspaceTabLabel(locale: Locale, label: string): string {
  return locale === "ar-SA" ? (WORKSPACE_TAB_LABELS_AR[label] ?? tx(locale, label)) : tx(locale, label);
}
function Tabs({ items, value, onChange, locale }: { items:string[]; value:string; onChange:(v:string)=>void; locale:Locale }) {
  const moveTabFocus = (event: { key:string; preventDefault:()=>void; currentTarget:HTMLButtonElement }, index: number) => {
    const rtl = locale === "ar-SA";
    let nextIndex = index;
    if (event.key === "Home") nextIndex = 0;
    else if (event.key === "End") nextIndex = items.length - 1;
    else if (event.key === (rtl ? "ArrowLeft" : "ArrowRight")) nextIndex = (index + 1) % items.length;
    else if (event.key === (rtl ? "ArrowRight" : "ArrowLeft")) nextIndex = (index - 1 + items.length) % items.length;
    else return;
    event.preventDefault();
    const buttons = event.currentTarget.parentElement?.querySelectorAll<HTMLButtonElement>('[role="tab"]');
    const nextItem = items[nextIndex];
    if (buttons && buttons[nextIndex]) buttons[nextIndex].focus();
    if (nextItem) onChange(nextItem);
  };
  return <div className="fs-tabs" role="tablist" aria-label={locale === "ar-SA" ? "أقسام مساحة العمل" : "Workspace sections"} dir={locale === "ar-SA" ? "rtl" : "ltr"}>
    {items.map((item,index)=><button type="button" role="tab" aria-selected={value===item} tabIndex={value===item?0:-1} key={item} className={value===item?"active":""} onClick={()=>onChange(item)} onKeyDown={event=>moveTabFocus(event,index)}>{getWorkspaceTabLabel(locale, item)}</button>)}
  </div>;
}

function Dashboard({ locale, go }: { locale:Locale; go:(p:PageKey)=>void }) {
  const [period,setPeriod] = useState("1M");
  const displayDateTime = new Intl.DateTimeFormat(locale,{dateStyle:"medium",timeStyle:"short",timeZone:"Asia/Riyadh",calendar:"gregory",numberingSystem:locale==="ar-SA"?"arab":"latn"}).format(new Date());
  return <>
    <PageHeading eyebrow={tx(locale,"FINANCIAL INTELLIGENCE / OVERVIEW")} title={tr(locale,"dashboard")} subtitle={tr(locale,"sampleData")}/>
    <div className="fs-welcome"><div className="fs-orb"><Icon name="sparkles"/></div><div><h2>{tr(locale,"welcome")}</h2><p>{tr(locale,"welcomeSub")}</p></div><time className="fs-welcome-date" dateTime={new Date().toISOString()} dir={locale==="ar-SA"?"rtl":"ltr"}>{displayDateTime} <span>{tx(locale,"AST · UTC+3")}</span></time></div>
    <div className="fs-stats-grid">
      <StatCard label="TASI" value="12,480.75" change="▲ 1.25%" points={[13,15,14,22,19,28,27,36]}/>
      <StatCard label="S&P 500" value="5,528.75" change="▲ 0.87%" tone="blue" points={[12,17,15,23,26,24,34,37]}/>
      <StatCard label="NASDAQ" value="17,366.13" change="▲ 1.12%" tone="purple" points={[11,16,18,15,24,29,27,38]}/>
      <StatCard label={tx(locale,"Global Markets").toUpperCase()} value="+0.95%" change="▲ 0.95%" tone="teal" points={[12,18,17,28,25,30,38,40]}/>
      <StatCard label={tr(locale,"marketCap").toUpperCase()} value="$112.4T" change="▲ 1.03%" tone="green" points={[10,14,12,22,25,24,31,39]}/>
      <StatCard label={tr(locale,"volume").toUpperCase()} value="$4.8B" change="▲ 12.9%" tone="purple" points={[8,11,13,12,23,22,34,40]}/>
    </div>
    <div className="fs-dashboard-grid">
      <Panel title={tr(locale,"marketPerformance")} className="fs-span-2" action={<div className="fs-periods">{["1D","1W","1M","3M","1Y"].map(p=><button key={p} className={period===p?"active":""} onClick={()=>setPeriod(p)}>{p}</button>)}</div>}>
        <div className="fs-legend"><span><i className="cyan-dot"/>TASI</span><span><i className="blue-dot"/>S&amp;P 500</span><span><i className="purple-dot"/>NASDAQ</span></div><LineChart/>
      </Panel>
      <Panel title={tr(locale,"topMovers")}><MoverList locale={locale}/><button className="fs-text-button" onClick={()=>go("markets")}>{tr(locale,"viewDetails")} <Icon name="arrowRight"/></button></Panel>
      <Panel title={tr(locale,"aiInsights")} className="fs-insight-panel"><div className="fs-insight-orb"><Icon name="lightbulb"/></div><p>{tr(locale,"insightsText")}</p><button className="fs-primary small" onClick={()=>go("aiResearch")}>{tr(locale,"viewDetails")} <Icon name="arrowRight"/></button></Panel>
      <Panel title={tr(locale,"portfolioSnapshot")} className="fs-span-2"><div className="fs-portfolio-snapshot"><div><strong className="fs-total-value">$284,750</strong><div className="fs-positive">▲<bdi dir="ltr">3.24%</bdi> <span className="fs-muted">{tx(locale,"this month")}</span></div><Sparkline values={[10,15,13,22,25,23,35,40,45,43,56,61]} tone="teal"/></div><Donut locale={locale}/> <div className="fs-allocation-legend"><span><i className="cyan-dot"/>{tx(locale,"Equities")} <b><bdi dir="ltr">60%</bdi></b></span><span><i className="purple-dot"/>{tx(locale,"Bonds")} <b><bdi dir="ltr">25%</bdi></b></span><span><i className="gold-dot"/>{tx(locale,"Cash")} <b><bdi dir="ltr">15%</bdi></b></span></div></div></Panel>
      <Panel title={tr(locale,"latestNews")}><NewsList locale={locale}/></Panel>
    </div>
  </>;
}

function MoverList({locale}:{locale:Locale}) {
  const rows = [["ARAMCO",tr(locale,"aramco"),"+2.84%"],["1120",tr(locale,"rajhi"),"+2.12%"],["7010",tr(locale,"stc"),"+1.95%"],["1180",tr(locale,"snb"),"+1.73%"],["1211",tr(locale,"maaden"),"+1.56%"]];
  return <div className="fs-mover-list">{rows.map(r=><div className="fs-mover" key={r[0]}><span className="fs-company-mark">{r[0].slice(0,1)}</span><span className="fs-mover-name"><b>{r[1]}</b><small>{r[0]}</small></span><b className="fs-positive">{r[2]}</b></div>)}</div>;
}

function NewsList({locale}:{locale:Locale}) {
  const ages = locale==="ar-SA" ? ["قبل ٥ دقائق","قبل ٣٠ دقيقة","قبل ساعة"] : ["5 min ago","30 min ago","1 hour ago"];
  return <div className="fs-news-list">{[[tr(locale,"marketNews"),ages[0]],[tr(locale,"rateNews"),ages[1]],[tr(locale,"globalNews"),ages[2]]].map((n,i)=><div className="fs-news-row" key={i}><span className="fs-news-icon"><Icon name={i===0?"newsMarket":i===1?"newsRates":"newsGlobal"}/></span><span>{n[0]}</span><small dir={locale==="ar-SA"?"rtl":"ltr"}>{n[1]}</small></div>)}</div>;
}

function Donut({locale}:{locale:Locale}) {
  return <div className="fs-donut"><div><strong><bdi dir="ltr">60%</bdi></strong><small>{tx(locale,"Equity")}</small></div></div>;
}

function MarketsPage({locale}:{locale:Locale}) {
  const isArabic = locale === "ar-SA";
  const text = (english:string, arabic:string) => isArabic ? arabic : english;

  const [tab,setTab] = useState("Saudi Market");
  const [period,setPeriod] = useState("1D");
  const [instrument,setInstrument] = useState("TASI");
  const [chartStyle,setChartStyle] = useState("area");

  const [sector,setSector] = useState("All Sectors");
  const [size,setSize] = useState("All Sizes");
  const [peRange,setPeRange] = useState("Any");
  const [sortBy,setSortBy] = useState("change");
  const [appliedFilters,setAppliedFilters] = useState({sector:"All Sectors",size:"All Sizes",peRange:"Any"});
  const [filtersApplied,setFiltersApplied] = useState(false);

  const selectMarketMode = (modeKey:string) => {
    setTab(modeKey);
    if (modeKey === "Saudi Market") setInstrument("TASI");
    if (modeKey === "Global Markets") setInstrument("SP500");
  };

  const periods = ["1D","1W","1M","3M","1Y"];
  const modes = [
    {key:"Saudi Market",icon:"markets",title:text("Saudi market","السوق السعودي"),subtitle:text("TASI and sector pulse","تاسي ونبض القطاعات"),tag:text("KSA","السعودية")},
    {key:"Global Markets",icon:"globe",title:text("Global markets","الأسواق العالمية"),subtitle:text("Regional index landscape","مشهد المؤشرات الدولية"),tag:text("GLOBAL","عالمي")},
    {key:"Market Screener",icon:"filter",title:text("Market screener","أداة فرز الأسواق"),subtitle:text("Discover and compare","اكتشف وقارن"),tag:text("SCREENER","الفرز")},
    {key:"Charts",icon:"chartLine",title:text("Chart studio","استوديو الرسوم"),subtitle:text("Explore market signals","استكشف إشارات السوق"),tag:text("CHART LAB","مختبر الرسوم")}
  ];

  const chartSamples: Record<string,number[]> = {
    "1D":[34,37,35,42,40,47,44,51,49,58,55,64,61,69,66,76],
    "1W":[29,32,31,36,34,40,38,45,43,49,47,55,52,61,58,66],
    "1M":[22,25,24,29,31,28,36,34,41,39,47,45,52,55,53,63],
    "3M":[18,21,20,24,28,26,31,29,37,35,43,40,48,46,54,61],
    "1Y":[12,15,17,14,22,20,27,25,31,29,38,35,44,42,51,60]
  };
  const instrumentShift: Record<string,number> = {TASI:0,BANKS:4,ENERGY:-3,SP500:7};
  const chartBase = chartSamples[period] || chartSamples["1D"];
  const shift = instrumentShift[instrument] || 0;
  const chartValues = chartBase.map((value,index)=>value + shift + Math.sin((index+1)*0.78+shift)*2.2);
  const chartMin = Math.min(...chartValues);
  const chartMax = Math.max(...chartValues);
  const chartSpan = chartMax - chartMin || 1;
  const chartPoints = chartValues.map((value,index)=>{
    const x = (index / Math.max(1,chartValues.length-1)) * 720;
    const y = 210 - ((value-chartMin)/chartSpan)*166;
    return x.toFixed(1) + "," + y.toFixed(1);
  }).join(" ");
  const chartLastValue = chartValues[chartValues.length-1] || chartMin;
  const chartLastY = 210 - ((chartLastValue-chartMin)/chartSpan)*166;
  const instrumentMeta: Record<string,{label:string;value:string;change:string}> = {
    TASI:{label:"TASI",value:"12,480.75",change:"+1.25%"},
    BANKS:{label:text("Saudi Banks","البنوك السعودية"),value:"13,842.20",change:"+1.84%"},
    ENERGY:{label:text("Saudi Energy","الطاقة السعودية"),value:"8,214.60",change:"+0.92%"},
    SP500:{label:"S&P 500",value:"5,529.75",change:"+0.87%"}
  };
  const activeInstrument = instrumentMeta[instrument] || instrumentMeta.TASI;

  const saudiStats = [
    {label:text("Turnover","قيمة التداول"),value:"5.2B",change:"+8.7%",icon:"activity"},
    {label:text("Market capitalisation","القيمة السوقية"),value:"2.8T",change:"+1.1%",icon:"wallet"},
    {label:text("Advancing shares","الأسهم المرتفعة"),value:"164",change:text("Illustrative","توضيحي"),icon:"trendingUp"},
    {label:text("Market breadth","اتساع السوق"),value:"68%",change:text("Positive bias","ميل إيجابي"),icon:"chartLine"}
  ];
  const saudiMovers = [
    {ticker:"2222.SR",name:text("Saudi Aramco","أرامكو السعودية"),price:"34.20",change:"+2.84%"},
    {ticker:"1120.SR",name:text("Al Rajhi Bank","مصرف الراجحي"),price:"96.50",change:"+2.12%"},
    {ticker:"7010.SR",name:text("stc","إس تي سي"),price:"42.60",change:"+1.95%"},
    {ticker:"1180.SR",name:text("Saudi National Bank","البنك الأهلي السعودي"),price:"35.80",change:"+1.73%"}
  ];
  const globalIndices = [
    {region:text("United States","الولايات المتحدة"),symbol:"S&P 500",value:"5,529.75",change:"+0.87%",icon:"chartLine"},
    {region:text("United States","الولايات المتحدة"),symbol:"NASDAQ",value:"17,366.13",change:"+1.12%",icon:"activity"},
    {region:text("United States","الولايات المتحدة"),symbol:"DOW JONES",value:"40,227.99",change:"+0.74%",icon:"trendingUp"},
    {region:text("United Kingdom","المملكة المتحدة"),symbol:"FTSE 100",value:"8,431.24",change:"+0.62%",icon:"chartLine"},
    {region:text("Germany","ألمانيا"),symbol:"DAX",value:"17,923.24",change:"+0.58%",icon:"activity"},
    {region:text("Japan","اليابان"),symbol:"NIKKEI 225",value:"38,405.20",change:"+0.41%",icon:"trendingUp"}
  ];
  const candidateRows = [
    {ticker:"2222.SR",name:text("Saudi Aramco","أرامكو السعودية"),sector:"Energy",size:"Large Cap",pe:16.8,price:"34.20",change:2.84},
    {ticker:"1120.SR",name:text("Al Rajhi Bank","مصرف الراجحي"),sector:"Banks",size:"Large Cap",pe:19.4,price:"96.50",change:2.12},
    {ticker:"1180.SR",name:text("Saudi National Bank","البنك الأهلي السعودي"),sector:"Banks",size:"Large Cap",pe:10.8,price:"35.80",change:1.73},
    {ticker:"7010.SR",name:text("stc","إس تي سي"),sector:"Telecom",size:"Large Cap",pe:17.2,price:"42.60",change:1.95},
    {ticker:"1211.SR",name:text("Ma'aden","معادن"),sector:"Materials",size:"Large Cap",pe:28.1,price:"48.30",change:1.56},
    {ticker:"2082.SR",name:text("ACWA Power","أكوا باور"),sector:"Utilities",size:"Mid Cap",pe:31.6,price:"385.00",change:0.84},
    {ticker:"4030.SR",name:text("National Shipping","البحري"),sector:"Transport",size:"Mid Cap",pe:13.2,price:"27.10",change:0.42},
    {ticker:"4001.SR",name:text("Abdullah Al Othaim","أسواق العثيم"),sector:"Consumer",size:"Small Cap",pe:22.4,price:"11.80",change:-0.36}
  ];
  const screenedRows = candidateRows.filter(row=>{
    const sectorOk = appliedFilters.sector === "All Sectors" || row.sector === appliedFilters.sector;
    const sizeOk = appliedFilters.size === "All Sizes" || row.size === appliedFilters.size;
    const peOk = appliedFilters.peRange === "Any" ||
      (appliedFilters.peRange === "Below 15" && row.pe < 15) ||
      (appliedFilters.peRange === "15-25" && row.pe >= 15 && row.pe <= 25) ||
      (appliedFilters.peRange === "Above 25" && row.pe > 25);
    return sectorOk && sizeOk && peOk;
  }).sort((a,b)=>sortBy==="change"?b.change-a.change:sortBy==="pe"?a.pe-b.pe:a.name.localeCompare(b.name));

  const renderChart = () => <svg className={"fs-market-interactive-chart " + (chartStyle==="area"?"is-area":"is-line")} viewBox="0 0 720 250" preserveAspectRatio="none" role="img" aria-label={text("Illustrative market movement chart","رسم توضيحي لحركة السوق")}>
    <defs>
      <linearGradient id="fs-market-chart-fill" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor="#2bbfa8" stopOpacity=".34"/>
        <stop offset="100%" stopColor="#2bbfa8" stopOpacity="0"/>
      </linearGradient>
    </defs>
    {[42,84,126,168,210].map(y=><line key={y} x1="0" y1={y} x2="720" y2={y} className="fs-market-chart-gridline"/>)}
    {chartStyle==="area"&&<polygon points={"0,220 " + chartPoints + " 720,220"} fill="url(#fs-market-chart-fill)"/>}
    <polyline points={chartPoints} fill="none" stroke="#31d0b1" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" vectorEffect="non-scaling-stroke"/>
    <circle cx="720" cy={chartLastY} r="5" fill="#31d0b1" stroke="#d8fff5" strokeWidth="2"/>
    <g className="fs-market-chart-axis"><text x="4" y="244">09:00</text><text x="176" y="244">11:00</text><text x="352" y="244">13:00</text><text x="528" y="244">15:00</text><text x="670" y="244">{text("CLOSE","إغلاق")}</text></g>
  </svg>;

  const renderPeriods = () => <div className="fs-periods fs-market-periods" role="group" aria-label={text("Chart period","الفترة الزمنية للرسم")}>
    {periods.map(item=><button type="button" key={item} aria-pressed={period===item} className={period===item?"active":""} onClick={()=>setPeriod(item)}>{item}</button>)}
  </div>;

  const marketSceneClass =
    tab === "Saudi Market" ? "fs-market-scene--saudi" :
    tab === "Global Markets" ? "fs-market-scene--global" :
    tab === "Market Screener" ? "fs-market-scene--screener" :
    "fs-market-scene--charts";

  return <>
    <PageHeading eyebrow={text("MARKET INTELLIGENCE","ذكاء الأسواق المالية")} title={tr(locale,"markets")} subtitle={tr(locale,"sampleData")}/>
    <div className="fs-market-data-note"><Icon name="activity"/><span>{text("Illustrative demonstration data only · No live market feed is connected.","بيانات توضيحية فقط · لا يوجد اتصال ببيانات سوق مباشرة.")}</span></div>

    <div className="fs-market-mode-tabs" role="tablist" aria-label={text("Market workspaces","مساحات الأسواق")} dir={isArabic?"rtl":"ltr"}>
      {modes.map(mode=><button type="button" role="tab" aria-selected={tab===mode.key} aria-controls="fs-market-mode-panel" tabIndex={tab===mode.key?0:-1} key={mode.key} className={"fs-market-mode-tab " + (tab===mode.key?"active":"")} data-market-mode={mode.key} onClick={()=>selectMarketMode(mode.key)} onKeyDown={event=>{
          const rtl = isArabic;
          const nextKey = rtl ? "ArrowLeft" : "ArrowRight";
          const previousKey = rtl ? "ArrowRight" : "ArrowLeft";
          let nextIndex = modes.findIndex(item=>item.key===mode.key);
          if (event.key === "Home") nextIndex = 0;
          else if (event.key === "End") nextIndex = modes.length-1;
          else if (event.key === nextKey) nextIndex = (nextIndex+1)%modes.length;
          else if (event.key === previousKey) nextIndex = (nextIndex-1+modes.length)%modes.length;
          else return;
          event.preventDefault();
          const buttons = event.currentTarget.parentElement?.querySelectorAll<HTMLButtonElement>('[role="tab"]');
          const nextMode = modes[nextIndex];
          if (!nextMode) return;
          if (buttons && buttons[nextIndex]) buttons[nextIndex].focus();
          selectMarketMode(nextMode.key);
        }}>
        <span className="fs-market-mode-icon"><Icon name={mode.icon}/></span>
        <span className="fs-market-mode-copy"><b>{mode.title}</b><small>{mode.subtitle}</small></span>
        <span className="fs-market-mode-tag">{mode.tag}</span>
      </button>)}
    </div>

    <div id="fs-market-mode-panel" className={"fs-market-scene " + marketSceneClass} key={tab} role="tabpanel" aria-live="polite" dir={isArabic?"rtl":"ltr"}>

      {tab==="Saudi Market"&&<>
        <div className="fs-market-hero fs-market-hero--saudi">
          <div className="fs-market-hero-copy"><span className="fs-market-overline"><Icon name="markets"/> {text("SAUDI EXCHANGE · DEMONSTRATION","السوق السعودي · بيانات توضيحية")}</span><span className="fs-market-index-name"><bdi dir="ltr">TASI</bdi></span><strong className="fs-market-hero-value"><bdi dir="ltr">12,480.75</bdi></strong><div className="fs-market-change"><Icon name="trendingUp"/> +1.25% <span>{text("Illustrative session movement","حركة توضيحية للجلسة")}</span></div></div>
          <div className="fs-market-hero-orbit"><span className="fs-orbit-ring fs-orbit-ring--one"/><span className="fs-orbit-ring fs-orbit-ring--two"/><Icon name="chartLine"/></div>
          <div className="fs-market-hero-foot"><span>{text("SAUDI MARKET PULSE","نبض السوق السعودي")}</span><b>{text("DEMO ENVIRONMENT","بيئة تجريبية")}</b></div>
        </div>

        <div className="fs-market-kpi-grid">
          {saudiStats.map((item,index)=><div className="fs-market-kpi" key={item.label} style={{animationDelay:(index*55)+"ms"}}>
            <span className="fs-market-kpi-icon"><Icon name={item.icon}/></span><small>{item.label}</small><strong>{item.value}</strong><em>{item.change}</em>
          </div>)}
        </div>

        <div className="fs-market-dashboard-grid">
          <Panel title={text("TASI · Market movement","تاسي · حركة السوق")} className="fs-market-chart-panel">
            <div className="fs-market-chart-heading"><div><small>{text("SELECTED PERIOD","الفترة المحددة")}</small><b>{period}</b></div><div className="fs-market-chart-legend"><i/> {text("Illustrative index path","مسار مؤشر توضيحي")}</div></div>
            {renderChart()}
            <div className="fs-market-chart-footer">{renderPeriods()}<span>{text("Synthetic series","سلسلة اصطناعية")}</span></div>
          </Panel>
          <Panel title={text("Sector performance","أداء القطاعات")} className="fs-market-sector-panel">
            <div className="fs-market-sector-list"><SectorBars locale={locale}/></div>
          </Panel>
        </div>

        <Panel title={text("Market leaders · illustrative sample","الأسهم الأكثر حركة · عينة توضيحية")} className="fs-market-movers-panel">
          <div className="fs-market-movers-grid">{saudiMovers.map((item,index)=><div className="fs-market-mover-card" key={item.ticker}>
            <span className="fs-market-mover-rank">{String(index+1).padStart(2,"0")}</span><span className="fs-market-mover-symbol"><bdi dir="ltr">{item.ticker}</bdi></span><b>{item.name}</b><strong><bdi dir="ltr">{item.price} <small>SAR</small></bdi></strong><em><bdi dir="ltr">{item.change}</bdi></em>
          </div>)}</div>
        </Panel>
      </>}

      {tab==="Global Markets"&&<>
        <div className="fs-global-hero">
          <div><span className="fs-market-overline"><Icon name="globe"/> {text("CROSS-MARKET MONITOR","مراقبة الأسواق العالمية")}</span><h2>{text("A connected view of global indices","رؤية مترابطة للمؤشرات العالمية")}</h2><p>{text("Compare regional market snapshots in one analytical space.","قارن لقطات الأسواق الإقليمية ضمن مساحة تحليلية واحدة.")}</p></div>
          <div className="fs-global-hero-mark"><span className="fs-global-glow"/><Icon name="globe"/></div>
          <div className="fs-global-region-strip"><span>{text("AMERICAS","الأمريكتان")} <b>03</b></span><span>{text("EUROPE","أوروبا")} <b>02</b></span><span>{text("ASIA PACIFIC","آسيا والمحيط الهادئ")} <b>01</b></span></div>
        </div>

        <div className="fs-global-index-grid">{globalIndices.map((item,index)=><div className="fs-global-index-card" key={item.symbol} style={{animationDelay:(index*45)+"ms"}}>
          <div className="fs-global-index-top"><span className="fs-global-index-icon"><Icon name={item.icon}/></span><small>{item.region}</small><span className="fs-global-index-live">{text("SAMPLE","عينة")}</span></div>
          <b className="fs-global-index-symbol"><bdi dir="ltr">{item.symbol}</bdi></b><strong><bdi dir="ltr">{item.value}</bdi></strong><em><bdi dir="ltr">{item.change}</bdi></em><div className="fs-global-index-spark"><span style={{height:(32+index*5)+"%"}}/><span style={{height:(50+index*3)+"%"}}/><span style={{height:(43+index*4)+"%"}}/><span style={{height:(68-index*2)+"%"}}/><span style={{height:(80-index*3)+"%"}}/><span style={{height:(62+index)+"%"}}/></div>
        </div>)}</div>

        <div className="fs-global-lower-grid">
          <Panel title={text("Regional activity map","خريطة النشاط الإقليمي")} className="fs-global-map-panel">
            <div className="fs-global-map-visual"><div className="fs-global-map-grid"/><span className="fs-map-node fs-map-node--america"/><span className="fs-map-node fs-map-node--europe"/><span className="fs-map-node fs-map-node--asia"/><span className="fs-map-route fs-map-route--one"/><span className="fs-map-route fs-map-route--two"/><b>{text("NORTH AMERICA","أمريكا الشمالية")}</b><b>{text("EUROPE","أوروبا")}</b><b>{text("ASIA PACIFIC","آسيا والمحيط الهادئ")}</b><small>{text("Illustrative regional coverage","تغطية إقليمية توضيحية")}</small></div>
          </Panel>
          <Panel title={text("Market session overview","نظرة على جلسات الأسواق")} className="fs-session-panel">
            {[{region:text("Americas","الأمريكتان"),session:text("Reference session","جلسة مرجعية"),time:text("New York","نيويورك")},{region:text("Europe","أوروبا"),session:text("Reference session","جلسة مرجعية"),time:text("London","لندن")},{region:text("Asia Pacific","آسيا والمحيط الهادئ"),session:text("Reference session","جلسة مرجعية"),time:text("Tokyo","طوكيو")}].map(item=><div className="fs-session-row" key={item.time}><span className="fs-session-dot"/><div><b>{item.region}</b><small>{item.session}</small></div><em>{item.time}</em></div>)}
          </Panel>
        </div>
      </>}

      {tab==="Market Screener"&&<>
        <div className="fs-screener-intro"><div><span className="fs-market-overline"><Icon name="filter"/> {text("DISCOVERY ENGINE","محرك الاستكشاف")}</span><h2>{text("Find signals across the universe","اكتشف الفرص عبر السوق")}</h2><p>{text("Combine sector, size and valuation filters to refine the illustrative universe.","اجمع مرشحات القطاع والحجم والتقييم لتضييق نطاق العينة التوضيحية.")}</p></div><div className="fs-screener-count"><strong>{screenedRows.length.toString().padStart(2,"0")}</strong><small>{text("MATCHING SAMPLE","نتائج مطابقة")}</small></div></div>
        <Panel title={text("Screening criteria","معايير الفرز")} className="fs-screener-filter-panel">
          <div className="fs-screener-filter-grid">
            <label><span><Icon name="grid"/> {text("Sector","القطاع")}</span><select value={sector} onChange={event=>setSector(event.target.value)}><option value="All Sectors">{text("All sectors","كل القطاعات")}</option><option value="Banks">{text("Banks","البنوك")}</option><option value="Energy">{text("Energy","الطاقة")}</option><option value="Telecom">{text("Telecom","الاتصالات")}</option><option value="Materials">{text("Materials","المواد الأساسية")}</option><option value="Utilities">{text("Utilities","المرافق")}</option><option value="Transport">{text("Transport","النقل")}</option><option value="Consumer">{text("Consumer","الاستهلاك")}</option></select></label>
            <label><span><Icon name="dashboard"/> {text("Market capitalisation","القيمة السوقية")}</span><select value={size} onChange={event=>setSize(event.target.value)}><option value="All Sizes">{text("All sizes","كل الأحجام")}</option><option value="Large Cap">{text("Large cap","كبيرة")}</option><option value="Mid Cap">{text("Mid cap","متوسطة")}</option><option value="Small Cap">{text("Small cap","صغيرة")}</option></select></label>
            <label><span><Icon name="calculator"/> {text("P/E ratio","مكرر الربحية")}</span><select value={peRange} onChange={event=>setPeRange(event.target.value)}><option value="Any">{text("Any range","أي قيمة")}</option><option value="Below 15">{text("Below 15","أقل من 15")}</option><option value="15-25">15–25</option><option value="Above 25">{text("Above 25","أعلى من 25")}</option></select></label>
            <label><span><Icon name="activity"/> {text("Sort results","ترتيب النتائج")}</span><select value={sortBy} onChange={event=>setSortBy(event.target.value)}><option value="change">{text("Daily change","التغير اليومي")}</option><option value="pe">{text("Lowest P/E","أقل مكرر ربحية")}</option><option value="name">{text("Company name","اسم الشركة")}</option></select></label>
          </div>
          <div className="fs-screener-actions"><button type="button" className="fs-secondary" onClick={()=>{setSector("All Sectors");setSize("All Sizes");setPeRange("Any");setSortBy("change");setAppliedFilters({sector:"All Sectors",size:"All Sizes",peRange:"Any"});setFiltersApplied(false);}}>{text("Reset filters","إعادة ضبط المرشحات")}</button><button type="button" className="fs-primary" onClick={()=>{setAppliedFilters({sector,size,peRange});setFiltersApplied(true);}}><Icon name="filter"/> {text("Apply screening","تطبيق الفرز")}</button></div>
          {filtersApplied&&<div className="fs-screener-feedback" role="status"><Icon name="shieldCheck"/> {text("Screening updated locally. No live market query was sent.","تم تحديث نتائج الفرز محلياً. لم يتم إرسال أي طلب إلى بيانات سوق مباشرة.")}</div>}
        </Panel>

        <Panel title={text("Screened companies","الشركات المطابقة")} className="fs-screener-results-panel">
          <div className="fs-screener-table-wrap"><table className="fs-screener-table"><thead><tr><th>{text("Company","الشركة")}</th><th>{text("Sector","القطاع")}</th><th>{text("Market cap","الحجم")}</th><th>P/E</th><th>{text("Illustrative price","السعر التوضيحي")}</th><th>{text("Change","التغير")}</th></tr></thead><tbody>
            {screenedRows.map(row=><tr key={row.ticker}><td><b>{row.name}</b><small><bdi dir="ltr">{row.ticker}</bdi></small></td><td>{text(row.sector,row.sector==="Banks"?"البنوك":row.sector==="Energy"?"الطاقة":row.sector==="Telecom"?"الاتصالات":row.sector==="Materials"?"المواد الأساسية":row.sector==="Utilities"?"المرافق":row.sector==="Transport"?"النقل":"الاستهلاك")}</td><td>{text(row.size,row.size==="Large Cap"?"كبيرة":row.size==="Mid Cap"?"متوسطة":"صغيرة")}</td><td><bdi dir="ltr">{row.pe.toFixed(1)}x</bdi></td><td><bdi dir="ltr">{row.price} SAR</bdi></td><td className={row.change>=0?"is-positive":"is-negative"}><bdi dir="ltr">{row.change>0?"+":""}{row.change.toFixed(2)}%</bdi></td></tr>)}
            {screenedRows.length===0&&<tr><td colSpan={6}><div className="fs-screener-empty"><Icon name="search"/><b>{text("No companies match these filters","لا توجد شركات تطابق هذه المرشحات")}</b><small>{text("Adjust the criteria and apply the screen again.","عدّل المعايير ثم أعد تطبيق الفرز.")}</small></div></td></tr>}
          </tbody></table></div>
          <div className="fs-screener-footer"><span>{text("Illustrative local sample · 8 companies in the sample universe","عينة محلية توضيحية · 8 شركات في نطاق العينة")}</span><span>{screenedRows.length} / 8</span></div>
        </Panel>
      </>}

      {tab==="Charts"&&<>
        <div className="fs-chart-studio-heading"><div><span className="fs-market-overline"><Icon name="chartLine"/> {text("VISUAL ANALYTICS STUDIO","استوديو التحليلات المرئية")}</span><h2>{text("Build a market view","أنشئ عرضاً للسوق")}</h2><p>{text("Switch instruments, time horizons and chart presentation. All series are synthetic demonstrations.","بدّل المؤشرات والأطر الزمنية وطريقة عرض الرسم. جميع السلاسل بيانات اصطناعية توضيحية.")}</p></div><div className="fs-chart-studio-status"><span/> {text("LOCAL DATA LAB","مختبر بيانات محلي")}</div></div>
        <Panel title={text("Chart configuration","إعدادات الرسم")} className="fs-chart-config-panel">
          <div className="fs-chart-config-row">
            <label><span>{text("Instrument","المؤشر")}</span><select value={instrument} onChange={event=>setInstrument(event.target.value)}><option value="TASI">TASI · {text("Saudi main index","المؤشر السعودي")}</option><option value="BANKS">{text("Saudi Banks","البنوك السعودية")}</option><option value="ENERGY">{text("Saudi Energy","الطاقة السعودية")}</option><option value="SP500">S&amp;P 500 · {text("Global reference","مؤشر عالمي مرجعي")}</option></select></label>
            <div className="fs-chart-period-control"><span>{text("Time horizon","الإطار الزمني")}</span>{renderPeriods()}</div>
            <div className="fs-chart-style-control"><span>{text("Visual style","نمط العرض")}</span><div className="fs-chart-style-buttons"><button type="button" className={chartStyle==="area"?"active":""} aria-pressed={chartStyle==="area"} onClick={()=>setChartStyle("area")}><Icon name="chartLine"/> {text("Area","مساحي")}</button><button type="button" className={chartStyle==="line"?"active":""} aria-pressed={chartStyle==="line"} onClick={()=>setChartStyle("line")}><Icon name="activity"/> {text("Line","خطي")}</button></div></div>
          </div>
        </Panel>
        <Panel title={text("Interactive chart canvas","لوحة الرسم التفاعلية")} className="fs-chart-studio-panel">
          <div className="fs-chart-readout"><div><small>{activeInstrument.label}</small><strong><bdi dir="ltr">{activeInstrument.value}</bdi></strong><em><bdi dir="ltr">{activeInstrument.change}</bdi></em></div><span>{text("Illustrative index level","مستوى مؤشر توضيحي")}</span></div>
          <div className="fs-chart-canvas">{renderChart()}</div>
          <div className="fs-chart-canvas-footer"><span>{text("Period","الفترة")}: <b>{period}</b></span><span>{text("Series","السلسلة")}: <b>{activeInstrument.label}</b></span><span>{text("Source","المصدر")}: <b>{text("Synthetic demo","عرض اصطناعي")}</b></span></div>
        </Panel>
        <div className="fs-chart-insight-strip"><div><Icon name="activity"/><span><b>{text("Signal profile","ملف الإشارة")}</b><small>{text("Illustrative positive momentum","زخم إيجابي توضيحي")}</small></span></div><div><Icon name="shieldCheck"/><span><b>{text("Data integrity","سلامة البيانات")}</b><small>{text("No live quote connection","لا يوجد اتصال بأسعار مباشرة")}</small></span></div><div><Icon name="workflow"/><span><b>{text("Interactive controls","عناصر تحكم تفاعلية")}</b><small>{text("Instrument · period · style","المؤشر · الفترة · النمط")}</small></span></div></div>
      </>}
    </div>
  </>;
}

function SectorBars({locale}:{locale:Locale}) {
  const sectors = [[tr(locale,"sectorBanks"),2.8],[tr(locale,"sectorEnergy"),2.1],[tr(locale,"sectorTelecom"),1.9],[tr(locale,"sectorMaterials"),1.5],[tr(locale,"sectorUtilities"),1.2]];
  return <div className="fs-sector-bars" dir={locale==="ar-SA"?"rtl":"ltr"}>{sectors.map(([name,value])=><div key={String(name)}><span>{name}</span><div><i style={{width:`${Number(value)*28}%`}}/></div><b>+{value}%</b></div>)}</div>;
}

function CompaniesPage({locale}:{locale:Locale}) {
  const companies = [{name:tr(locale,"aramco"),ticker:"2222.SR",price:"34.20",change:"+2.84%",sector:"Energy"},{name:tr(locale,"rajhi"),ticker:"1120.SR",price:"96.50",change:"+2.12%",sector:"Banks"},{name:tr(locale,"snb"),ticker:"1180.SR",price:"35.80",change:"+1.73%",sector:"Banks"},{name:tr(locale,"stc"),ticker:"7010.SR",price:"42.60",change:"+1.95%",sector:"Telecom"},{name:tr(locale,"maaden"),ticker:"1211.SR",price:"48.30",change:"+1.56%",sector:"Materials"}];
  const [query,setQuery] = useState("");
  const [selected,setSelected] = useState(companies[0]);
  const [watch,setWatch] = useState(false);
  const [tab,setTab] = useState("Overview");
  const list = companies.filter(c=>(c.name+c.ticker+c.sector).toLowerCase().includes(query.toLowerCase()));
  return <>
    <PageHeading eyebrow={tx(locale,"COMPANY INTELLIGENCE")} title={tr(locale,"companies")} subtitle={tr(locale,"sampleData")}/>
    <div className="fs-toolbar"><div className="fs-search-box"><Icon name="search"/><input dir={locale==="ar-SA"?"rtl":"ltr"} value={query} onChange={e=>setQuery(e.target.value)} placeholder={tr(locale,"searchCompany")}/></div><button className="fs-secondary">{tr(locale,"compare")}</button><button className="fs-secondary">{tr(locale,"watchlist")}</button></div>
    <div className="fs-company-layout"><Panel title={tr(locale,"companyExplorer")} className="fs-company-list"><div className="fs-company-items">{list.map(c=><button key={c.ticker} className={selected.ticker===c.ticker?"active":""} onClick={()=>{setSelected(c);setWatch(false);}}><span className="fs-company-logo">{c.name.slice(0,1)}</span><span><b>{c.name}</b><small><bdi dir="ltr">{c.ticker}</bdi></small></span><span className="fs-company-arrow"><Icon name="chevronRight"/></span></button>)}{list.length===0&&<p className="fs-muted">{tr(locale,"noResults")}</p>}</div></Panel>
      <div className="fs-company-detail"><Panel title={selected.name}><div className="fs-company-price"><div><small><bdi dir="ltr">{selected.ticker}</bdi> · {tx(locale,selected.sector)}</small><strong><bdi dir="ltr">{selected.price} SAR</bdi></strong><span className="fs-positive">▲ {selected.change}</span></div><button className={watch?"fs-secondary":"fs-primary"} onClick={()=>setWatch(!watch)}>{watch?tr(locale,"removeWatchlist"):tr(locale,"addWatchlist")}</button></div><Tabs locale={locale} items={["Overview","Financials","Ratios","Analysis","Peers"]} value={tab} onChange={setTab}/>{tab==="Overview"?<><LineChart height={205}/><div className="fs-company-facts"><div><small>{tx(locale,"Market Cap")}</small><b><bdi dir="ltr">2.05T SAR</bdi></b></div><div><small>{tx(locale,"P/E Ratio")}</small><b><bdi dir="ltr">16.8x</bdi></b></div><div><small>{tx(locale,"Dividend Yield")}</small><b><bdi dir="ltr">3.8%</bdi></b></div><div><small>{tx(locale,"52W Range")}</small><b><bdi dir="ltr">27.40–35.10</bdi></b></div></div></>:<div className="fs-tab-placeholder"><h3>{tx(locale,tab)}</h3><p>{tx(locale,"Illustrative {tab} data for {company}. Select another tab to explore the company profile.").replace("{tab}",tx(locale,tab).toLowerCase()).replace("{company}",selected.name)}</p><div className="fs-inline-stats"><b>{tx(locale,"Revenue growth")} <em>+4.2%</em></b><b>{tx(locale,"Net margin")} <em>21.6%</em></b><b>{tx(locale,"ROE")} <em>18.4%</em></b></div></div>}</Panel></div>
    </div>
    {watch&&<div className="fs-inline-success">{tr(locale,"watchlistAdded")}</div>}
  </>;
}

function StatementsPage({locale}:{locale:Locale}) {
  const [tab,setTab] = useState("Income Statement");
  const rows = tab==="Income Statement"?[[tr(locale,"revenue"),"485.4B","502.7B","521.1B","+3.7%"],[tr(locale,"netIncome"),"112.3B","118.9B","125.6B","+5.6%"],[tx(locale,"Operating Income"),"198.2B","207.4B","215.8B","+4.0%"],[tx(locale,"Earnings per Share"),"1.02","1.08","1.14","+5.6%"]]:tab==="Balance Sheet"?[[tr(locale,"totalAssets"),"1.2T","1.3T","1.4T","+4.8%"],[tx(locale,"Total Liabilities"),"620B","641B","660B","+3.0%"],[tx(locale,"Shareholders’ Equity"),"580B","659B","740B","+12.3%"],[tx(locale,"Cash & Equivalents"),"98B","105B","116B","+10.5%"]]:[[tr(locale,"freeCashFlow"),"156.7B","163.2B","170.5B","+4.5%"],[tx(locale,"Operating Cash Flow"),"220B","228B","241B","+5.7%"],[tx(locale,"Capital Expenditure"),"63B","65B","70B","+7.7%"],[tx(locale,"Financing Cash Flow"),"-21B","-18B","-16B","+11.1%"]];
  return <><PageHeading eyebrow={tx(locale,"FINANCIAL DATA")} title={tr(locale,"statements")} subtitle={tr(locale,"sampleData")}/><Tabs locale={locale} items={["Income Statement","Balance Sheet","Cash Flow"]} value={tab} onChange={setTab}/><Panel title={tr(locale,tab==="Income Statement"?"incomeStatement":tab==="Balance Sheet"?"balanceSheet":"cashFlow")}><div className="fs-table-wrap"><table className="fs-table"><thead><tr><th>{tr(locale,"metric")}</th><th><bdi dir="ltr">2023</bdi></th><th><bdi dir="ltr">2024</bdi></th><th><bdi dir="ltr">2025</bdi></th><th>{tr(locale,"growth")}</th></tr></thead><tbody>{rows.map(r=><tr key={r[0]}>{r.map((v,i)=><td key={i} className={i===4?"fs-positive":""}>{i===0?<bdi dir="auto">{v}</bdi>:<bdi dir="ltr">{v}</bdi>}</td>)}</tr>)}</tbody></table></div><div className="fs-bar-chart"><div className="fs-bar-groups">{[2021,2022,2023,2024,2025].map((y,i)=><div className="fs-bar-group" key={y}><div className="fs-bar-pair"><i style={{height:`${52+i*7}%`}}/><i style={{height:`${30+i*5}%`}}/></div><small>{y}</small></div>)}</div><div className="fs-legend"><span><i className="blue-dot"/>{tx(locale,"Revenue")}</span><span><i className="purple-dot"/>{tx(locale,"Net Income")}</span></div></div></Panel></>;
}

function ResearchPage({locale}:{locale:Locale}) {
  const [growth,setGrowth]=useState(5.0),[margin,setMargin]=useState(18.0),[wacc,setWacc]=useState(8.5),[terminal,setTerminal]=useState(2.5);
  const [fair,setFair]=useState(38.75),[calculated,setCalculated]=useState(false);
  const calculate=()=>{const base=34.2*(1+growth/100)*(margin/18)*(8.5/Math.max(1,wacc))*(1+terminal/100);setFair(Math.max(1,base));setCalculated(true);};
  type NumericField = { label:string; value:number; setter:typeof setGrowth; unit:string };
  const fields:NumericField[] = [
    {label:tr(locale,"revenueGrowth"),value:growth,setter:setGrowth,unit:"%"},
    {label:tr(locale,"operatingMargin"),value:margin,setter:setMargin,unit:"%"},
    {label:tr(locale,"wacc"),value:wacc,setter:setWacc,unit:"%"},
    {label:tr(locale,"terminalGrowth"),value:terminal,setter:setTerminal,unit:"%"}
  ];
  return <><PageHeading eyebrow={tx(locale,"VALUATION & EQUITY RESEARCH")} title={tr(locale,"research")} subtitle={tx(locale,"Discounted cash flow model · Illustrative assumptions")}/><div className="fs-research-grid"><Panel title={tx(locale,"Valuation Model – DCF")}><div className="fs-input-list">{fields.map(field=><label key={field.label} className="fs-range-field"><span>{field.label}</span><div><input type="number" min="0" max="100" step="0.1" value={field.value} onChange={e=>field.setter(Number(e.target.value))}/><small>{field.unit}</small></div></label>)}</div><button className="fs-primary fs-full" onClick={calculate}>{tr(locale,"calculate")}</button>{calculated&&<div className="fs-inline-success">{tx(locale,"Valuation recalculated locally from the selected assumptions.")}</div>}</Panel><Panel title={tr(locale,"valuationResults")} className="fs-valuation-result"><div className="fs-fair-value-label">{tr(locale,"fairValue")}</div><div className="fs-fair-value"><bdi dir="ltr">{fair.toFixed(2)} <small>SAR</small></bdi></div><div className="fs-positive">{tx(locale,"Upside +13.3%")}</div><LineChart height={230}/><small className="fs-muted">{tx(locale,"Illustrative DCF output. Not investment advice or a live quote.")}</small></Panel></div></>;
}
function PortfolioPage({locale}:{locale:Locale}) {
  const holdings=[["Saudi Aramco","2222.SR","SAR 62,450","22%","+4.8%"],["Al Rajhi Bank","1120.SR","SAR 48,200","17%","+8.2%"],["stc","7010.SR","SAR 39,100","14%","+5.1%"],["Saudi National Bank","1180.SR","SAR 33,700","12%","+3.6%"],[tx(locale,"Cash"),"—","SAR 42,700","15%","+0.0%"]];
  return <><PageHeading eyebrow={tx(locale,"WEALTH & ASSET ALLOCATION")} title={tr(locale,"portfolio")} subtitle={tr(locale,"sampleData")}/><div className="fs-stats-grid fs-stats-three"><StatCard label={tx(locale,"PORTFOLIO VALUE")} value="$284,750" change="▲ 3.24%"/><StatCard label={tr(locale,"totalReturn")} value="+12.8%" change="▲ 2.1%" tone="green"/><StatCard label={tr(locale,"ytdReturn")} value="+8.7%" change="▲ 1.4%" tone="purple"/></div><div className="fs-dashboard-grid"><Panel title={tr(locale,"portfolioOverview")} className="fs-span-2"><div className="fs-portfolio-chart"><LineChart height={220}/></div></Panel><Panel title={tx(locale,"Asset Allocation")}><div className="fs-allocation-large"><Donut locale={locale}/> <div className="fs-allocation-legend"><span><i className="cyan-dot"/>{tx(locale,"Equities")} <b><bdi dir="ltr">60%</bdi></b></span><span><i className="purple-dot"/>{tx(locale,"Bonds")} <b><bdi dir="ltr">25%</bdi></b></span><span><i className="gold-dot"/>{tx(locale,"Cash")} <b><bdi dir="ltr">15%</bdi></b></span></div></div></Panel></div><Panel title={tr(locale,"holdings")}><div className="fs-table-wrap"><table className="fs-table"><thead><tr><th>{tr(locale,"company")}</th><th>{tr(locale,"symbol")}</th><th>{tr(locale,"marketValue")}</th><th>{tx(locale,"Weight")}</th><th>{tr(locale,"change")}</th></tr></thead><tbody>{holdings.map(r=><tr key={r[1]}>{r.map((v,i)=><td key={i} className={i===4?"fs-positive":""}>{i===0?<bdi dir="auto">{v}</bdi>:<bdi dir="ltr">{v}</bdi>}</td>)}</tr>)}</tbody></table></div></Panel></>;
}

function RiskPage({locale}:{locale:Locale}) {
  
  const [scenario,setScenario]=useState("Base case");
  return <><PageHeading eyebrow={tx(locale,"RISK ANALYTICS")} title={tr(locale,"risk")} subtitle={tx(locale,"Portfolio exposure, drawdown and scenario monitoring")}/><div className="fs-stats-grid fs-stats-four"><StatCard label={tr(locale,"volatility")} value="14.2%" change={tx(locale,"Within range")}/><StatCard label={tr(locale,"var95")} value="$28.5K" change={tx(locale,"95% confidence")} tone="purple"/><StatCard label={tr(locale,"sharpe")} value="1.23" change="+0.08" tone="green"/><StatCard label={tr(locale,"maxDrawdown")} value="-12.8%" change={tx(locale,"Historical")} tone="purple"/></div><div className="fs-dashboard-grid"><Panel title={tr(locale,"riskHeatmap")} className="fs-span-2"><RiskFactorMap locale={locale} /><div className="fs-legend"><span><i className="green-dot"/>{tx(locale,"Low")}</span><span><i className="gold-dot"/>{tx(locale,"Moderate")}</span><span><i className="red-dot"/>{tx(locale,"High")}</span></div></Panel><Panel title={tr(locale,"portfolioRisk")}><LineChart height={190}/><div className="fs-risk-summary"><b>{tx(locale,"Portfolio Beta")} <em><bdi dir="ltr">0.92</bdi></em></b><b>{tx(locale,"Concentration")} <em><bdi dir="ltr">18.4%</bdi></em></b><b>{tx(locale,"Liquidity")} <em>{tx(locale,"High")}</em></b></div></Panel></div><Panel title={tr(locale,"scenario")}><div className="fs-scenario-row">{["Base case","Stress case","Best case"].map(s=><button key={s} className={scenario===s?"active":""} onClick={()=>setScenario(s)}>{tr(locale,s=== "Base case"?"baseCase":s==="Stress case"?"stressCase":"bestCase")}</button>)}</div><div className="fs-scenario-result"><span>{tx(locale,scenario==="Base case"?"Base case":scenario==="Stress case"?"Stress case":"Best case")}</span><strong>{scenario==="Stress case"?"-18.6%":scenario==="Best case"?"+16.2%":"+8.4%"}</strong><small>{tx(locale,"Illustrative scenario result")}</small></div></Panel></>;
}

function AiResearchPage({locale}:{locale:Locale}) {
  const [prompt,setPrompt]=useState(locale==="ar-SA"?"حلّل الأداء المالي لأرامكو السعودية وقدّم رؤى استثمارية.":"Analyse Saudi Aramco’s financial performance and provide investment insights.");
  const [submitted,setSubmitted]=useState(false);
  const submit=(e:FormEvent)=>{e.preventDefault();setSubmitted(true);};
  return <><PageHeading eyebrow={tx(locale,"AI-POWERED FINANCIAL RESEARCH")} title={tr(locale,"aiResearch")} subtitle={tr(locale,"assistantLabel")}/><div className="fs-ai-layout"><Panel title={tx(locale,"FinSight Research Assistant")} className="fs-ai-chat"><div className="fs-ai-welcome"><div className="fs-insight-orb"><Icon name="brainCircuit"/></div><div><h3>{tx(locale,"How can I help with your financial research?")}</h3><p>{tr(locale,"localDemoNotice")}</p></div></div><form onSubmit={submit}><textarea dir={locale==="ar-SA"?"rtl":"ltr"} value={prompt} onChange={e=>setPrompt(e.target.value)} rows={5} placeholder={tr(locale,"askFinSight")}/><div className="fs-chat-actions"><small>{tx(locale,"Local demo · No API request")}</small><button className="fs-primary" type="submit">{tr(locale,"send")} <Icon name="send"/></button></div></form>{submitted&&<div className="fs-local-response"><b>{tr(locale,"processing")}</b><p>{tr(locale,"researchSaved")}</p><code>{prompt}</code></div>}</Panel><Panel title={tx(locale,"Suggested research")}><div className="fs-suggestions">{["Compare Saudi banking sector profitability","Review Aramco cash flow trends","Summarise portfolio risk exposures","Explain current valuation assumptions"].map((q,i)=><button key={q} onClick={()=>{setPrompt(q);setSubmitted(false);}}>{tx(locale,q)}<span className="fs-ai-topic-icon" data-topic-icon={i===0?"chartLine":i===1?"activity":i===2?"shieldCheck":"calculator"}><Icon name={i===0?"chartLine":i===1?"activity":i===2?"shieldCheck":"calculator"}/></span></button>)}</div></Panel></div></>;
}

function DocumentsPage({locale}:{locale:Locale}) {
  const docs=[{name:"Saudi Aramco Annual Report 2024.pdf",type:"PDF",size:"8.4 MB",date:"28 Apr 2025"},{name:"Q1 2025 Financial Results.xlsx",type:"XLSX",size:"1.2 MB",date:"21 Apr 2025"},{name:"Saudi Banking Sector Review.pdf",type:"PDF",size:"4.1 MB",date:"16 Apr 2025"},{name:"Portfolio Holdings.csv",type:"CSV",size:"24 KB",date:"10 Apr 2025"}];
  const [query,setQuery]=useState("");
  const [selected,setSelected]=useState(docs[0].name);
  const [fileName,setFileName]=useState("");
  const filtered=docs.filter(d=>d.name.toLowerCase().includes(query.toLowerCase()));
  return <><PageHeading eyebrow={tx(locale,"DOCUMENT INTELLIGENCE")} title={tr(locale,"documents")} subtitle={tr(locale,"fileTypes")}/><div className="fs-toolbar"><div className="fs-search-box"><Icon name="search"/><input dir={locale==="ar-SA"?"rtl":"ltr"} value={query} onChange={e=>setQuery(e.target.value)} placeholder={tr(locale,"searchDocuments")}/></div><label className="fs-primary fs-upload-button">{tr(locale,"upload")} <Icon name="upload"/><input type="file" accept=".pdf,.xlsx,.xls,.csv,.docx" onChange={e=>setFileName(e.target.files?.[0]?.name??"")}/></label></div>{fileName&&<div className="fs-inline-success">{fileName} — {tr(locale,"documentReady")}</div>}<div className="fs-doc-layout"><Panel title={tr(locale,"documentLibrary")}><div className="fs-doc-list">{filtered.map(d=><button key={d.name} className={selected===d.name?"active":""} onClick={()=>setSelected(d.name)}><span className="fs-file-type">{d.type}</span><span><b><bdi dir="ltr">{d.name}</bdi></b><small dir="ltr"><bdi>{d.size}</bdi> · <bdi>{d.date}</bdi></small></span></button>)}{filtered.length===0&&<p className="fs-muted">{tr(locale,"noResults")}</p>}</div></Panel><Panel title={selected}><div className="fs-document-preview"><div className="fs-paper"><div className="fs-paper-brand" dir="ltr">FINSIGHT <b>AI</b></div><small>{tx(locale,"ANNUAL FINANCIAL REPORT")}</small><h2>{tx(locale,"Financial Performance")}</h2><p>{tx(locale,"Executive overview and key financial indicators")}</p><div className="fs-paper-line wide"/><div className="fs-paper-line"/><div className="fs-paper-line medium"/><div className="fs-paper-highlight"/><div className="fs-paper-chart"><i/><i/><i/><i/><i/></div><div className="fs-paper-line wide"/><div className="fs-paper-line medium"/></div><div className="fs-document-insights"><h4>{tr(locale,"keyInsights")}</h4><p><Icon name="trendingUp"/> {tx(locale,"Revenue increased by 4.2%")}</p><p><Icon name="trendingUp"/> {tx(locale,"Net income grew by 6.1%")}</p><p><Icon name="wallet"/> {tx(locale,"Strong cash position")}</p><p className="fs-muted">{tx(locale,"Preview illustration — original document content is not being processed.")}</p></div></div></Panel></div></>;
}

function AgentsPage({locale}:{locale:Locale}) {
  const [states,setStates]=useState([false,false,false,false,false,false,false,false]);
  const names=["Research Agent","Financial Agent","Valuation Agent","Risk Agent","Forecasting Agent","Reporting Agent","Portfolio Agent","Orchestrator"];
  const iconNames=["search","fileText","calculator","shieldCheck","chartLine","fileChart","portfolio","workflow"];
  return <><PageHeading eyebrow={tx(locale,"AUTONOMOUS WORKFLOWS")} title={tr(locale,"agents")} subtitle={tr(locale,"agentsNote")}/><div className="fs-agent-grid">{names.map((name,i)=><div className="fs-agent-card" key={name}><div className="fs-agent-icon"><Icon name={iconNames[i]}/></div><h3>{tx(locale,name)}</h3><span className={states[i]?"fs-agent-enabled":"fs-agent-paused"}>{states[i]?tr(locale,"enabled"):tr(locale,"paused")}</span><button className="fs-secondary" onClick={()=>setStates(prev=>prev.map((v,j)=>j===i?!v:v))}>{states[i]?tr(locale,"pause"):tr(locale,"enable")}</button></div>)}</div><div className="fs-inline-notice">{tr(locale,"agentsNote")}</div></>;
}

function Gauge({value,label}:{value:number;label:string}) {
  return <div className="fs-gauge"><div className="fs-gauge-ring" style={{"--gauge-value":`${value}%`} as CSSProperties}><strong><bdi dir="ltr">{value}%</bdi></strong></div><span>{label}</span></div>;
}

function EvaluationPage({locale}:{locale:Locale}) {
  return <><PageHeading eyebrow={tx(locale,"MODEL QUALITY & GOVERNANCE")} title={tr(locale,"evaluation")} subtitle={tx(locale,"Evaluation scores shown as illustrative monitoring metrics")}/><div className="fs-evaluation-grid"><Panel title={tx(locale,"Quality metrics")}><div className="fs-gauges"><Gauge value={92} label={tr(locale,"answerQuality")}/><Gauge value={95} label={tr(locale,"ragAccuracy")}/><Gauge value={93} label={tr(locale,"agentSuccess")}/></div></Panel><Panel title={tx(locale,"Quality trend")}><LineChart height={220}/><div className="fs-inline-stats"><b>{tx(locale,"Faithfulness")} <em><bdi dir="ltr">94.2%</bdi></em></b><b>{tx(locale,"Groundedness")} <em><bdi dir="ltr">96.1%</bdi></em></b><b>{tx(locale,"Relevance")} <em><bdi dir="ltr">91.8%</bdi></em></b></div></Panel></div></>;
}

function LlmOpsPage({locale}:{locale:Locale}) {
  return <><PageHeading eyebrow={tx(locale,"MODEL OPERATIONS")} title={tr(locale,"llmops")} subtitle={tr(locale,"monitoringLabel")}/><div className="fs-stats-grid fs-stats-four"><StatCard label={tr(locale,"requests")} value="1.2M" change={tx(locale,"Illustrative")}/><StatCard label={tr(locale,"tokens")} value="45.2B" change={tx(locale,"Illustrative")} tone="blue"/><StatCard label={tr(locale,"cost")} value="$12.8K" change={tx(locale,"Illustrative")} tone="purple"/><StatCard label={tr(locale,"latency")} value="420 ms" change={tx(locale,"Within target")} tone="green"/></div><div className="fs-dashboard-grid"><Panel title={tr(locale,"modelMonitoring")} className="fs-span-2"><LineChart height={240}/></Panel><Panel title={tx(locale,"Runtime status")}><div className="fs-runtime-list"><div><span className="fs-status-indicator"/>{tx(locale,"Local UI")} <b>{tx(locale,"Available")}</b></div><div><span className="fs-status-indicator idle"/>{tx(locale,"API service")} <b>{tx(locale,"Disconnected")}</b></div><div><span className="fs-status-indicator idle"/>{tx(locale,"Model provider")} <b>{tx(locale,"Not queried")}</b></div><div><span className="fs-status-indicator idle"/>{tx(locale,"Agent workers")} <b>{tx(locale,"Not started")}</b></div></div></Panel></div></>;
}

function ReportsPage({locale}:{locale:Locale}) {
  const [type,setType]=useState("Financial Analysis Report");
  const [charts,setCharts]=useState(true),[sources,setSources]=useState(true),[generated,setGenerated]=useState(false);
  const download=()=>{const rows=[[tx(locale,"Section"),tx(locale,"Value")],[tx(locale,"Report"),tx(locale,type)],[tx(locale,"Mode"),tx(locale,"Local demonstration")],[tx(locale,"Charts"),String(charts)],[tx(locale,"Sources"),String(sources)]];const csv="\uFEFF"+rows.map(row=>row.map(value=>'"'+String(value).split('"').join('""')+'"').join(",")).join("\r\n");const blob=new Blob([csv],{type:"text/csv;charset=utf-8"});const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download="finsight-report-preview.csv";a.click();URL.revokeObjectURL(url);};
  return <><PageHeading eyebrow={tx(locale,"REPORTING & EXPORTS")} title={tr(locale,"reports")} subtitle={tx(locale,"Create a local report preview from illustrative workspace data")}/><div className="fs-report-layout"><Panel title={tr(locale,"reportBuilder")}><label className="fs-form-label">{tr(locale,"reportType")}<FinSightSelect locale={locale} value={type} onChange={value => {setType(value);setGenerated(false);}} options={[{ value: "Financial Analysis Report", label: tx(locale,"Financial Analysis Report") }, { value: "Portfolio Performance Report", label: tx(locale,"Portfolio Performance Report") }, { value: "Risk & Forecast Report", label: tx(locale,"Risk & Forecast Report") }, { value: "Financial Statements Report", label: tx(locale,"Financial Statements Report") }]} ariaLabel={tr(locale, "reportType")} icon="report" /></label><label className="fs-check"><input type="checkbox" checked={charts} onChange={e=>setCharts(e.target.checked)}/>{tr(locale,"includeCharts")}</label><label className="fs-check"><input type="checkbox" checked={sources} onChange={e=>setSources(e.target.checked)}/>{tr(locale,"includeSources")}</label><button className="fs-primary fs-full" onClick={()=>setGenerated(true)}>{tr(locale,"generateReport")}</button>{generated&&<div className="fs-inline-success">{tr(locale,"reportReady")}</div>}</Panel><Panel title={tr(locale,"reportPreview")}><div className="fs-report-paper"><div className="fs-paper-brand">FINSIGHT <b>AI</b></div><div className="fs-eyebrow">{tx(locale,"FINANCIAL INTELLIGENCE / OVERVIEW")}</div><h2>{tx(locale,type)}</h2><p>{locale==="ar-SA"?"تم إعداد هذا التقرير في الوضع التجريبي المحلي · ٢٨ أبريل ٢٠٢٥":"Prepared in local demonstration mode · 28 April 2025"}</p>{charts&&<div className="fs-report-chart"><LineChart height={120}/></div>}<div className="fs-paper-line wide"/><div className="fs-paper-line"/><div className="fs-paper-line medium"/>{sources&&<small className="fs-muted">{tx(locale,"Illustrative figures · No external sources queried")}</small>}{generated&&<div className="fs-report-actions"><button className="fs-secondary" onClick={download}>{tr(locale,"downloadCsv")}</button><span className="fs-positive">{tx(locale,"Preview ready")}</span></div>}</div></Panel></div></>;
}

function SettingsPage({locale,theme,setTheme,setLocale}:{locale:Locale;theme:Theme;setTheme:(v:Theme)=>void;setLocale:(v:Locale)=>void}) {
  return <><PageHeading eyebrow={tx(locale,"WORKSPACE PREFERENCES")} title={tr(locale,"settings")} subtitle={tr(locale,"saveSettings")}/><div className="fs-settings-grid"><Panel title={tr(locale,"appearance")}><div className="fs-setting-row"><div><b>{tr(locale,"appearance")}</b><small>{tx(locale,"Choose the workspace colour scheme")}</small></div><FinSightSelect locale={locale} value={theme} onChange={value => setTheme(value as Theme)} options={[{ value: "dark", label: tr(locale,"darkMode") }, { value: "light", label: tr(locale,"lightMode") }]} ariaLabel={tr(locale, "appearance")} icon="palette" /></div><div className="fs-setting-row"><div><b>{tr(locale,"language")}</b><small>{tx(locale,"English and formal Arabic")}</small></div><LocaleSwitcher locale={locale} onChange={e=>setLocale(e.target.value as Locale)} /></div><div className="fs-setting-row"><div><b>{tr(locale,"layout")}</b><small>{tx(locale,"Automatically follows the selected language")}</small></div><strong className="fs-setting-value">{locale==="ar-SA"?tr(locale,"rightToLeft"):tr(locale,"leftToRight")}</strong></div></Panel><Panel title={tr(locale,"apiConnection")}><div className="fs-api-card"><span className="fs-offline-dot"/><div><b>{tr(locale,"disconnected")}</b><small>{tr(locale,"noApiCalls")}</small></div></div><div className="fs-local-note">{tr(locale,"saveSettings")}</div></Panel></div></>;
}

export default function FinSightWorkspace() {
  const [locale,setLocaleState]=useState<Locale>(()=>localStorage.getItem("finsight.locale")==="ar-SA"?"ar-SA":"en-GB");
  const [theme,setThemeState]=useState<Theme>(()=>localStorage.getItem("finsight.ui.theme")==="light"?"light":"dark");
  const [page,setPage]=useState<PageKey>("dashboard");
  const [search,setSearch]=useState("");
  const [showNotifications,setShowNotifications]=useState(false);
  const [mobileNav,setMobileNav]=useState(false);
  const [notice,setNotice]=useState("");
  const isRtl=locale==="ar-SA";
  const visibleNav=useMemo(()=>NAV.filter(n=>tr(locale,n.id).toLowerCase().includes(search.toLowerCase())),[locale,search]);
  const changeLocale=(v:Locale)=>{setLocaleState(v);localStorage.setItem("finsight.locale",v);};
  const changeTheme=(v:Theme)=>{setThemeState(v);localStorage.setItem("finsight.ui.theme",v);};
  useEffect(()=>{document.documentElement.lang=locale;document.documentElement.dir=isRtl?"rtl":"ltr";document.documentElement.dataset.theme=theme;document.title=locale==="ar-SA"?"FinSight AI | منصة الذكاء المالي":"FinSight AI | Financial Intelligence";},[locale,isRtl,theme]);
  useEffect(()=>{if(!notice)return;const timer=window.setTimeout(()=>setNotice(""),3200);return()=>window.clearTimeout(timer);},[notice]);
  const title=tr(locale,page);
  const go=(next:PageKey)=>{setPage(next);setSearch("");setMobileNav(false);};
  const renderPage=()=>{
    switch(page){
      case "dashboard":return <Dashboard locale={locale} go={go}/>;
      case "markets":return <MarketsPage locale={locale}/>;
      case "companies":return <CompaniesPage locale={locale}/>;
      case "statements":return <StatementsPage locale={locale}/>;
      case "research":return <ResearchPage locale={locale}/>;
      case "portfolio":return <PortfolioPage locale={locale}/>;
      case "risk":return <RiskPage locale={locale}/>;
      case "aiResearch":return <AiResearchPage locale={locale}/>;
      case "documents":return <DocumentsPage locale={locale}/>;
      case "agents":return <AgentsPage locale={locale}/>;
      case "evaluation":return <EvaluationPage locale={locale}/>;
      case "llmops":return <LlmOpsPage locale={locale}/>;
      case "reports":return <ReportsPage locale={locale}/>;
      case "settings":return <SettingsPage locale={locale} theme={theme} setTheme={changeTheme} setLocale={changeLocale}/>;
    }
  };
  return <div className={`fs-app ${theme} ${isRtl?"rtl":"ltr"}`} dir={isRtl?"rtl":"ltr"} lang={locale}>
    <aside className={`fs-sidebar ${mobileNav?"mobile-open":""}`}>
      <div className="fs-brand" dir="ltr"><FinSightBrandLogo locale={locale} background="dark" layout="horizontal" width={185}/><button className="fs-mobile-close" onClick={()=>setMobileNav(false)} aria-label={tx(locale,"Close navigation")}><Icon name="close"/></button></div>
      <div className="fs-sidebar-caption">{tx(locale,"WORKSPACE")}</div>
      <nav className="fs-nav">{NAV.map(item=><button key={item.id} className={page===item.id?"active":""} onClick={()=>go(item.id)}><span className="fs-nav-icon"><Icon name={item.icon}/></span><span>{tr(locale,item.id)}</span>{page===item.id&&<i/>}</button>)}</nav>
      <div className="fs-sidebar-bottom"><div className="fs-sidebar-status"><span className="fs-status-indicator"/><span>{tr(locale,"local")}</span></div><small>FinSight AI</small></div>
    </aside>
    {mobileNav&&<button className="fs-mobile-backdrop" onClick={()=>setMobileNav(false)} aria-label={tx(locale,"Close navigation overlay")}/>}
    <main className="fs-main">
      <header className="fs-topbar"><button className="fs-mobile-menu" onClick={()=>setMobileNav(true)} aria-label={tx(locale,"Open navigation")}><Icon name="menu"/></button><div className="fs-global-search"><Icon name="search"/><input dir={isRtl?"rtl":"ltr"} value={search} onChange={e=>setSearch(e.target.value)} placeholder={tr(locale,"search")}/>{search&&<div className="fs-search-results">{visibleNav.map(n=><button key={n.id} onClick={()=>go(n.id)}><Icon name={n.icon}/> {tr(locale,n.id)}</button>)}{visibleNav.length===0&&<span>{tr(locale,"noResults")}</span>}</div>}</div><div className="fs-top-actions"><span className="fs-demo-badge">{tr(locale,"demo")}</span><span className="fs-api-badge" dir="ltr"><i/>{tx(locale,"API OFFLINE")}</span><button className="fs-icon-button" onClick={()=>setShowNotifications(!showNotifications)} aria-label={tr(locale,"notifications")}><Icon name="bell"/><i/></button><button className="fs-avatar" onClick={()=>go("settings")} aria-label={tx(locale,"Open settings")}>FS</button><LocaleSwitcher locale={locale} onChange={e=>changeLocale(e.target.value as Locale)} className="fs-language-select" /></div>
        {showNotifications&&<div className="fs-notification-popover"><b>{tr(locale,"notifications")}</b><p>{tr(locale,"noLiveData")}</p><small>{tx(locale,"Local workspace status")}</small></div>}
      </header>
      <div className="fs-content"><div className="fs-page-topline"><span>{tr(locale,"local")}</span><span className="fs-breadcrumb">{tx(locale,"WORKSPACE")} <b>/</b> {title}</span></div>{renderPage()}<footer className="fs-footer"><span>© 2026 FinSight AI</span><span>{tr(locale,"sampleData")} · {tx(locale,"Local demonstration workspace")}</span></footer></div>
    </main>
    {notice&&<div className="fs-toast">{notice}</div>}
  </div>;
}