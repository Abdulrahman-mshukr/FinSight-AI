import type { Locale } from "../types";
import { t } from "../i18n/messages";
import { LocaleSwitcher } from "./LocaleSwitcher";


export function Header({ locale, apiOnline, onLocaleChange }: {
  locale: Locale;
  apiOnline: boolean;
  onLocaleChange: (locale: Locale) => void;
}) {
  return (
    <header className="topbar">
      <div>
        <div className="eyebrow">{t(locale, "localWorkspace")}</div>
        <div className="topbar-title">{t(locale, "appName")}</div>
      </div>
      <div className="topbar-actions">
        <span className={`connection-pill ${apiOnline ? "online" : "offline"}`}>
          <span className="status-dot" />
          {apiOnline ? t(locale, "apiOnline") : t(locale, "apiOffline")}
        </span>
        <label className="locale-switch">
          <span className="sr-only">{t(locale, "language")}</span>
          <LocaleSwitcher locale={locale} onChange={(event) => onLocaleChange(event.target.value as Locale)} />
        </label>
      </div>
    </header>
  );
}
