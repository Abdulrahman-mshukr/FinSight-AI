import { useEffect, useRef } from "react";
import "./LocaleSwitcher.css";

export type LocaleSwitcherLocale = "en-GB" | "ar-SA";
type LocaleChangeEvent = {
  target: { value: string };
  currentTarget: { value: string };
};
type LocaleSwitcherProps = {
  locale: LocaleSwitcherLocale;
  onChange: (event: LocaleChangeEvent) => void;
  className?: string;
};

export function LocaleSwitcher({ locale, onChange, className = "" }: LocaleSwitcherProps) {
  const isArabic = locale === "ar-SA";
  const rootRef = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    const closeOnOutsidePointer = (event: PointerEvent) => {
      const target = event.target;
      const root = rootRef.current;
      if (target instanceof Node && root && !root.contains(target)) {
        root.open = false;
      }
    };
    document.addEventListener("pointerdown", closeOnOutsidePointer);
    return () => document.removeEventListener("pointerdown", closeOnOutsidePointer);
  }, []);

  const arabicName = "\u0627\u0644\u0639\u0631\u0628\u064a\u0629";
  const arabicChange = "\u062a\u063a\u064a\u064a\u0631 \u0644\u063a\u0629 \u0627\u0644\u0648\u0627\u062c\u0647\u0629";
  const arabicDescription = "\u0627\u0644\u0639\u0631\u0628\u064a\u0629 \u0627\u0644\u0641\u0635\u062d\u0649 \u00b7 \u0645\u0646 \u0627\u0644\u064a\u0645\u064a\u0646 \u0625\u0644\u0649 \u0627\u0644\u064a\u0633\u0627\u0631";

  const choose = (next: LocaleSwitcherLocale, event: { currentTarget: HTMLButtonElement }) => {
    const localeEvent: LocaleChangeEvent = {
      target: { value: next },
      currentTarget: { value: next },
    };
    onChange(localeEvent);
    const details = event.currentTarget.closest("details");
    if (details instanceof HTMLDetailsElement) {
      details.open = false;
      details.querySelector("summary")?.focus();
    }
  };

  return (
    <details
      ref={rootRef}
      className={`fs-locale-switcher ${className}`.trim()}
      dir="ltr"
      onKeyDown={(event) => {
        if (event.key === "Escape") {
          event.currentTarget.open = false;
          event.currentTarget.querySelector("summary")?.focus();
        }
      }}
    >
      <summary
        className="fs-locale-switcher__trigger"
        aria-label={isArabic ? arabicChange : "Change interface language"}
        aria-haspopup="menu"
        title={isArabic ? arabicChange : "Change interface language"}
      >
        <span className="fs-locale-switcher__globe" aria-hidden="true">
          <svg viewBox="0 0 24 24" fill="none">
            <circle cx="12" cy="12" r="8.5" />
            <path d="M3.8 12h16.4M12 3.5c2.2 2.3 3.2 5.1 3.2 8.5s-1 6.2-3.2 8.5c-2.2-2.3-3.2-5.1-3.2-8.5s1-6.2 3.2-8.5Z" />
          </svg>
        </span>
        <span className="fs-locale-switcher__current">{isArabic ? arabicName : "English"}</span>
        <span className="fs-locale-switcher__code">{isArabic ? "AR" : "EN"}</span>
        <svg className="fs-locale-switcher__chevron" viewBox="0 0 20 20" fill="none" aria-hidden="true">
          <path d="m5 7.5 5 5 5-5" />
        </svg>
      </summary>
      <div className="fs-locale-switcher__menu" role="menu" aria-label={isArabic ? arabicChange : "Select interface language"}>
        <div className="fs-locale-switcher__heading">
          <span>{isArabic ? "AR" : "LANGUAGE"}</span>
          <span>{isArabic ? "" : "INTERFACE"}</span>
        </div>
        <button
          type="button"
          role="menuitemradio"
          aria-checked={locale === "en-GB"}
          className="fs-locale-switcher__option"
          onClick={(event) => choose("en-GB", event)}
        >
          <span className="fs-locale-switcher__option-code">EN</span>
          <span className="fs-locale-switcher__option-copy" dir="ltr">
            <strong>English (UK)</strong>
            <small>British English {"\u00b7"} Left to right</small>
          </span>
          {locale === "en-GB" && <span className="fs-locale-switcher__check" aria-hidden="true">{"\u2713"}</span>}
        </button>
        <button
          type="button"
          role="menuitemradio"
          aria-checked={locale === "ar-SA"}
          className="fs-locale-switcher__option"
          onClick={(event) => choose("ar-SA", event)}
        >
          <span className="fs-locale-switcher__option-code">AR</span>
          <span className="fs-locale-switcher__option-copy" dir="rtl">
            <strong>{arabicName}</strong>
            <small>{arabicDescription}</small>
          </span>
          {locale === "ar-SA" && <span className="fs-locale-switcher__check" aria-hidden="true">{"\u2713"}</span>}
        </button>
      </div>
    </details>
  );
}
