import { NavLink } from "react-router";
import type { Locale } from "../types";
import { t } from "../i18n/messages";
import FinSightBrandLogo from "./brand/FinSightBrandLogo";

const items = [
  ["/", "dashboard", "◫"],
  ["/analytics", "analytics", "▥"],
  ["/valuation", "valuation", "◇"],
  ["/portfolio", "portfolio", "◈"],
  ["/risk", "risk", "⌁"],
  ["/research", "research", "⌕"],
  ["/reports", "reports", "▤"],
  ["/settings", "settings", "⚙"]
] as const;

export function Sidebar({ locale }: { locale: Locale }) {
  return (
    <aside className="sidebar">
      <div className="brand" dir="ltr">
        <FinSightBrandLogo locale={locale}
          background="dark"
          layout="horizontal"
          width={205}
        />
      </div>
      <nav className="nav-list" aria-label={locale === "ar-SA" ? "التنقل الرئيسي" : "Primary navigation"}>
        {items.map(([to, key, icon]) => (
          <NavLink key={to} to={to} end={to === "/"} className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}>
            <span className="nav-icon" aria-hidden="true">{icon}</span>
            <span>{t(locale, key)}</span>
          </NavLink>
        ))}
      </nav>
      <div className="sidebar-footer">
        <span className="status-dot" />
        <span>{t(locale, "localWorkspace")}</span>
      </div>
    </aside>
  );
}
