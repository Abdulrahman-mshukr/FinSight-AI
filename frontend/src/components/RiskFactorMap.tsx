import { useState, type CSSProperties } from "react";
import type { Locale } from "../types";
import "./RiskFactorMap.css";

type RiskBand = "low" | "moderate" | "elevated" | "high";
type RiskCopy = { en: string; ar: string };
type RiskFactor = {
  id: string;
  score: number;
  name: RiskCopy;
  meaning: RiskCopy;
  impact: RiskCopy;
  action: RiskCopy;
};

const riskFactors: RiskFactor[] = [
  {
    id: "market-volatility",
    score: 72,
    name: { en: "Market volatility", ar: "تقلبات السوق" },
    meaning: { en: "Sensitivity of portfolio value to broad price swings and changing market conditions.", ar: "مدى تأثر قيمة المحفظة بتحركات الأسعار الواسعة وتغير ظروف السوق." },
    impact: { en: "Can amplify short-term valuation changes and increase portfolio drawdown.", ar: "قد تضخم تغيرات التقييم قصيرة الأجل وترفع مستوى التراجع في قيمة المحفظة." },
    action: { en: "Review volatility limits, stress scenarios and concentration in highly correlated holdings.", ar: "راجع حدود التقلب وسيناريوهات الضغط ومدى تركز الأصول شديدة الارتباط." }
  },
  {
    id: "liquidity-pressure",
    score: 46,
    name: { en: "Liquidity pressure", ar: "ضغط السيولة" },
    meaning: { en: "How easily positions could be converted to cash without materially affecting their value.", ar: "مدى سهولة تحويل المراكز إلى نقد دون التأثير الجوهري في قيمتها." },
    impact: { en: "Elevated pressure may delay execution or widen the cost of exiting a position.", ar: "قد يؤدي ارتفاع الضغط إلى تأخر التنفيذ أو زيادة تكلفة التخارج من المركز." },
    action: { en: "Review cash buffers, trading depth assumptions and the time needed to exit larger positions.", ar: "راجع الاحتياطيات النقدية وافتراضات عمق التداول والوقت اللازم للتخارج من المراكز الكبيرة." }
  },
  {
    id: "portfolio-concentration",
    score: 58,
    name: { en: "Portfolio concentration", ar: "تركّز المحفظة" },
    meaning: { en: "The extent to which portfolio exposure depends on a small number of issuers, sectors or themes.", ar: "مدى اعتماد انكشاف المحفظة على عدد محدود من الشركات أو القطاعات أو الموضوعات الاستثمارية." },
    impact: { en: "A single issuer or sector event may have an outsized effect on overall performance.", ar: "قد يؤثر حدث يخص شركة أو قطاعاً واحداً بصورة أكبر من المعتاد في أداء المحفظة." },
    action: { en: "Review issuer and sector weights, correlation clusters and diversification limits.", ar: "راجع أوزان الشركات والقطاعات ومجموعات الارتباط وحدود التنويع." }
  },
  {
    id: "credit-exposure",
    score: 81,
    name: { en: "Credit exposure", ar: "مخاطر الائتمان" },
    meaning: { en: "Potential loss arising when an issuer or borrower cannot meet its financial obligations.", ar: "احتمال الخسارة عندما تعجز جهة إصدار أو جهة مقترضة عن الوفاء بالتزاماتها المالية." },
    impact: { en: "Deteriorating credit quality can affect valuations, income expectations and counterparty confidence.", ar: "قد يؤثر تراجع الجدارة الائتمانية في التقييمات وتوقعات الدخل والثقة بالأطراف المقابلة." },
    action: { en: "Review credit quality assumptions, exposure limits, maturity profiles and watch-list triggers.", ar: "راجع افتراضات الجدارة الائتمانية وحدود الانكشاف وآجال الاستحقاق ومؤشرات المراقبة." }
  },
  {
    id: "interest-rate-sensitivity",
    score: 39,
    name: { en: "Interest-rate sensitivity", ar: "حساسية أسعار الفائدة" },
    meaning: { en: "How changes in market interest rates may affect asset prices, funding costs and cash flows.", ar: "مدى تأثر أسعار الأصول وتكاليف التمويل والتدفقات النقدية بتغير أسعار الفائدة." },
    impact: { en: "Rate movements may change discount rates, borrowing costs and the relative appeal of assets.", ar: "قد تغير تحركات الفائدة معدلات الخصم وتكاليف الاقتراض والجاذبية النسبية للأصول." },
    action: { en: "Review duration, repricing dates and parallel or non-parallel rate shock scenarios.", ar: "راجع المدة المالية ومواعيد إعادة التسعير وسيناريوهات صدمات الفائدة المختلفة." }
  },
  {
    id: "currency-exposure",
    score: 28,
    name: { en: "Currency exposure", ar: "مخاطر العملات" },
    meaning: { en: "Exposure to changes in exchange rates across assets, liabilities and expected cash flows.", ar: "الانكشاف على تغير أسعار الصرف عبر الأصول والالتزامات والتدفقات النقدية المتوقعة." },
    impact: { en: "Exchange-rate movements may change translated values and the cost of foreign-currency obligations.", ar: "قد تغير تحركات أسعار الصرف القيم المحولة وتكلفة الالتزامات المقومة بعملات أجنبية." },
    action: { en: "Review currency mismatches, natural hedges and any approved hedging policy.", ar: "راجع عدم تطابق العملات والتحوط الطبيعي وأي سياسة تحوط معتمدة." }
  },
  {
    id: "drawdown-pressure",
    score: 51,
    name: { en: "Drawdown pressure", ar: "مخاطر التراجع من القمة" },
    meaning: { en: "The scale of a potential decline from a previous portfolio peak.", ar: "حجم الانخفاض المحتمل في قيمة المحفظة مقارنة بأعلى مستوى سابق لها." },
    impact: { en: "A deeper drawdown may make recovery more difficult and challenge portfolio risk limits.", ar: "قد يجعل التراجع الأعمق التعافي أكثر صعوبة ويضغط على حدود مخاطر المحفظة." },
    action: { en: "Review drawdown thresholds, recovery scenarios and the triggers for escalation.", ar: "راجع حدود التراجع وسيناريوهات التعافي ومؤشرات التصعيد." }
  },
  {
    id: "counterparty-exposure",
    score: 67,
    name: { en: "Counterparty exposure", ar: "مخاطر الطرف المقابل" },
    meaning: { en: "Potential loss if a trading, settlement or contractual counterparty fails to perform.", ar: "احتمال الخسارة إذا أخفق طرف مقابل في تنفيذ التزاماته التجارية أو التسوية أو الالتزامات التعاقدية." },
    impact: { en: "A failure may disrupt settlement, access to collateral or expected contractual cash flows.", ar: "قد يعرقل الإخفاق التسوية أو الوصول إلى الضمانات أو التدفقات النقدية التعاقدية المتوقعة." },
    action: { en: "Review counterparty limits, collateral coverage, settlement arrangements and concentration.", ar: "راجع حدود الأطراف المقابلة وتغطية الضمانات وترتيبات التسوية ومستويات التركّز." }
  }
];

function getRiskBand(score: number): RiskBand {
  if (score < 35) return "low";
  if (score < 55) return "moderate";
  if (score < 75) return "elevated";
  return "high";
}

export function RiskFactorMap({ locale }: { locale: Locale }) {
  const isArabic = locale === "ar-SA";
  const [selectedId, setSelectedId] = useState("market-volatility");
  const selected = riskFactors.find((factor) => factor.id === selectedId) ?? riskFactors[0]!;

  const copy = {
    title: isArabic ? "خريطة عوامل المخاطر" : "Risk factor map",
    intro: isArabic
      ? "اختر أحد العوامل لعرض معناه وتأثيره وخطوة المراجعة المقترحة."
      : "Select a factor to understand what it means, its potential impact and a suggested review action.",
    demo: isArabic ? "بيانات اصطناعية توضيحية · ليست تقييماً فعلياً" : "SYNTHETIC DEMO · NOT AN ACTUAL RISK ASSESSMENT",
    legend: isArabic ? "مستويات المؤشر" : "INDICATOR LEVELS",
    low: isArabic ? "منخفض" : "Low",
    moderate: isArabic ? "متوسط" : "Moderate",
    elevated: isArabic ? "مرتفع" : "Elevated",
    high: isArabic ? "حرج" : "Critical",
    selected: isArabic ? "العامل المحدد" : "SELECTED FACTOR",
    score: isArabic ? "درجة توضيحية" : "ILLUSTRATIVE SCORE",
    outOf: isArabic ? "من 100" : "out of 100",
    meaning: isArabic ? "ماذا يعني هذا العامل؟" : "WHAT THIS FACTOR MEANS",
    impact: isArabic ? "الأثر المحتمل" : "POTENTIAL IMPACT",
    action: isArabic ? "خطوة المراجعة المقترحة" : "SUGGESTED REVIEW ACTION",
    selectedState: isArabic ? "محدد" : "SELECTED",
    view: isArabic ? "عرض التفاصيل" : "VIEW DETAILS",
    local: isArabic ? "التحديد محلي داخل الواجهة ولا يرسل طلباً إلى خدمة خارجية." : "Selection stays in this interface and does not send an external request."
  };

  const bandLabels: Record<RiskBand, string> = {
    low: copy.low,
    moderate: copy.moderate,
    elevated: copy.elevated,
    high: copy.high
  };

  return (
    <section className="fs-risk-map" dir={isArabic ? "rtl" : "ltr"} aria-label={copy.title}>
      <div className="fs-risk-map__heading">
        <div>
          <span className="fs-risk-map__eyebrow">{isArabic ? "مراقبة المخاطر" : "RISK MONITOR"}</span>
          <p className="fs-risk-map__intro">{copy.intro}</p>
        </div>
        <span className="fs-risk-map__demo">{copy.demo}</span>
      </div>

      <div className="fs-risk-map__legend" aria-label={copy.legend}>
        <span className="fs-risk-map__legend-title">{copy.legend}</span>
        {(["low", "moderate", "elevated", "high"] as const).map((band) => (
          <span className={`fs-risk-map__legend-item is-${band}`} key={band}>
            <i aria-hidden="true" />
            {bandLabels[band]}
          </span>
        ))}
      </div>

      <div className="fs-risk-map__grid" role="group" aria-label={copy.title}>
        {riskFactors.map((factor, index) => {
          const band = getRiskBand(factor.score);
          const isSelected = selectedId === factor.id;
          const name = isArabic ? factor.name.ar : factor.name.en;
          return (
            <button
              type="button"
              key={factor.id}
              className={`fs-risk-map__tile is-${band}${isSelected ? " is-selected" : ""}`}
              aria-pressed={isSelected}
              aria-label={isArabic
                ? `${name}، ${factor.score} ${copy.outOf}، ${bandLabels[band]}`
                : `${name}, ${factor.score} ${copy.outOf}, ${bandLabels[band]}`}
              onClick={() => setSelectedId(factor.id)}
            >
              <span className="fs-risk-map__tile-top">
                <span className="fs-risk-map__index">{String(index + 1).padStart(2, "0")}</span>
                <span className="fs-risk-map__score">{factor.score}<small>/100</small></span>
              </span>
              <span className="fs-risk-map__name">{name}</span>
              <span className="fs-risk-map__meter" aria-hidden="true">
                <i style={{ width: `${factor.score}%` }} />
              </span>
              <span className="fs-risk-map__tile-bottom">
                <span className={`fs-risk-map__band is-${band}`}>{bandLabels[band]}</span>
                <span className="fs-risk-map__tile-action">{isSelected ? copy.selectedState : copy.view}</span>
              </span>
            </button>
          );
        })}
      </div>

      <div className="fs-risk-map__detail" id="fs-risk-map-selected-detail" aria-live="polite" aria-atomic="true">
        <div className="fs-risk-map__detail-copy">
          <span className="fs-risk-map__detail-eyebrow">{copy.selected}</span>
          <h3>{isArabic ? selected.name.ar : selected.name.en}</h3>
          <div className="fs-risk-map__detail-block">
            <span>{copy.meaning}</span>
            <p>{isArabic ? selected.meaning.ar : selected.meaning.en}</p>
          </div>
          <div className="fs-risk-map__detail-columns">
            <div>
              <span>{copy.impact}</span>
              <p>{isArabic ? selected.impact.ar : selected.impact.en}</p>
            </div>
            <div>
              <span>{copy.action}</span>
              <p>{isArabic ? selected.action.ar : selected.action.en}</p>
            </div>
          </div>
        </div>
        <aside className={`fs-risk-map__score-card is-${getRiskBand(selected.score)}`}>
          <span className="fs-risk-map__score-label">{copy.score}</span>
          <div
            className="fs-risk-map__score-ring"
            style={{ "--risk-score": `${selected.score}%` } as CSSProperties}
            role="img"
            aria-label={`${selected.score} ${copy.outOf}`}
          >
            <strong>{selected.score}</strong>
            <small>/100</small>
          </div>
          <span className={`fs-risk-map__score-band is-${getRiskBand(selected.score)}`}>
            {bandLabels[getRiskBand(selected.score)]}
          </span>
        </aside>
      </div>
      <p className="fs-risk-map__footnote">{copy.local}</p>
    </section>
  );
}