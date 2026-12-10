import { useEffect, useId, useRef, useState } from "react";
import "./FinSightSelect.css";

export type FinSightSelectOption = {
  value: string;
  label: string;
};

export type FinSightSelectProps = {
  locale: "en-GB" | "ar-SA";
  value: string;
  onChange: (value: string) => void;
  options: readonly FinSightSelectOption[];
  ariaLabel: string;
  icon?: "report" | "palette" | "filter";
  className?: string;
};

export function FinSightSelect({
  locale,
  value,
  onChange,
  options,
  ariaLabel,
  icon = "filter",
  className = "",
}: FinSightSelectProps) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const optionRefs = useRef<Array<HTMLButtonElement | null>>([]);
  const listboxId = `fs-select-${useId()}`;
  const isArabic = locale === "ar-SA";
  const selectedIndex = Math.max(0, options.findIndex((option) => option.value === value));
  const selected = options[selectedIndex];

  useEffect(() => {
    if (!open) return;
    const closeOnOutsidePointer = (event: PointerEvent) => {
      const target = event.target;
      if (target instanceof Node && rootRef.current && !rootRef.current.contains(target)) {
        setOpen(false);
      }
    };
    document.addEventListener("pointerdown", closeOnOutsidePointer);
    return () => document.removeEventListener("pointerdown", closeOnOutsidePointer);
  }, [open]);

  const focusOption = (index: number) => {
    const safeIndex = Math.min(Math.max(index, 0), options.length - 1);
    optionRefs.current[safeIndex]?.focus();
  };

  const chooseOption = (option: FinSightSelectOption) => {
    onChange(option.value);
    setOpen(false);
    requestAnimationFrame(() => triggerRef.current?.focus());
  };

  const toggleMenu = () => setOpen((current) => !current);

  return (
    <div
      ref={rootRef}
      className={`fs-select${open ? " is-open" : ""}${icon === "report" ? " fs-select--report" : ""}${icon === "palette" ? " fs-select--palette" : ""} ${className}`.trim()}
      dir={isArabic ? "rtl" : "ltr"}
      onKeyDown={(event) => {
        if (event.key === "Escape") {
          event.preventDefault();
          setOpen(false);
          triggerRef.current?.focus();
          return;
        }
        if (!["ArrowDown", "ArrowUp", "Home", "End"].includes(event.key)) return;
        event.preventDefault();
        if (!open) {
          const openAtEnd = event.key === "End";
          setOpen(true);
          requestAnimationFrame(() => {
            const initial = openAtEnd ? options.length - 1 : selectedIndex;
            focusOption(initial);
          });
          return;
        }
        const currentIndex = optionRefs.current.findIndex((item) => item === document.activeElement);
        const base = currentIndex >= 0 ? currentIndex : selectedIndex;
        if (event.key === "Home") focusOption(0);
        else if (event.key === "End") focusOption(options.length - 1);
        else if (event.key === "ArrowDown") focusOption((base + 1) % options.length);
        else focusOption((base - 1 + options.length) % options.length);
      }}
      onBlur={(event) => {
        const next = event.relatedTarget;
        if (!(next instanceof Node) || !event.currentTarget.contains(next)) setOpen(false);
      }}
    >
      <button
        ref={triggerRef}
        type="button"
        className={`fs-select__trigger${open ? " is-open" : ""}`}
        aria-label={ariaLabel}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={listboxId}
        onClick={toggleMenu}
      >
        <span className="fs-select__icon" aria-hidden="true">
          {icon === "report" ? (
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M7 3.8h7l4.2 4.2v12.2H7z" />
              <path d="M14 3.8V8h4.2M10 12h5M10 15.5h5M10 19h3" />
            </svg>
          ) : icon === "palette" ? (
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M12 3.7a8.3 8.3 0 1 0 0 16.6h1.1a1.8 1.8 0 0 0 1.2-3.1l-.4-.4a1.7 1.7 0 0 1 1.2-2.9h1.2A3.9 3.9 0 0 0 20.2 10C20.2 6.5 16.5 3.7 12 3.7Z" />
              <circle cx="7.9" cy="10" r="1" /><circle cx="11.8" cy="7.6" r="1" /><circle cx="15.6" cy="9" r="1" />
            </svg>
          ) : (
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M4 6h16M7 12h10M10 18h4" /><circle cx="8" cy="6" r="1.5" /><circle cx="15" cy="12" r="1.5" /><circle cx="12" cy="18" r="1.5" />
            </svg>
          )}
        </span>
        <span className="fs-select__value" dir="auto">{selected?.label ?? value}</span>
        <span className="fs-select__status" aria-hidden="true">{isArabic ? "AR" : "EN"}</span>
        <svg className="fs-select__chevron" viewBox="0 0 20 20" fill="none" aria-hidden="true"><path d="m5 7.5 5 5 5-5" /></svg>
      </button>

      {open && (
        <div className="fs-select__menu" id={listboxId} role="listbox" aria-label={ariaLabel}>
          <div className="fs-select__menu-heading">
            <span>{isArabic ? "\u0627\u0644\u062e\u064a\u0627\u0631\u0627\u062a \u0627\u0644\u0645\u062a\u0627\u062d\u0629" : "AVAILABLE OPTIONS"}</span>
            <span>{String(options.length).padStart(2, "0")}</span>
          </div>
          {options.map((option, index) => {
            const active = option.value === value;
            return (
              <button
                key={option.value}
                ref={(element) => { optionRefs.current[index] = element; }}
                type="button"
                role="option"
                aria-selected={active}
                tabIndex={-1}
                className={`fs-select__option${active ? " is-selected" : ""}`}
                onClick={() => chooseOption(option)}
              >
                <span className="fs-select__index" aria-hidden="true">{String(index + 1).padStart(2, "0")}</span>
                <span className="fs-select__option-label" dir="auto">{option.label}</span>
                {active && <span className="fs-select__check" aria-hidden="true"><svg className="fs-select__check-icon" viewBox="0 0 20 20" aria-hidden="true" focusable="false"><path d="M4 10.5l4 4L16 6.5" /></svg></span>}
              </button>
            );
          })}
          <div className="fs-select__menu-footer"><span />{isArabic ? "\u0627\u062e\u062a\u0631 \u0644\u0644\u0645\u062a\u0627\u0628\u0639\u0629" : "SELECT TO APPLY"}</div>
        </div>
      )}
    </div>
  );
}