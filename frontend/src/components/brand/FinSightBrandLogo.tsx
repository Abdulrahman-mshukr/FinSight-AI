import type { CSSProperties } from "react";
import "./FinSightBrandLogo.css";
import type { Locale } from "../../types";

export type FinSightLogoBackground = "dark" | "light";
export type FinSightLogoLayout = "horizontal" | "stacked";

export interface FinSightBrandLogoProps {
  locale: Locale;
  background?: FinSightLogoBackground;
  layout?: FinSightLogoLayout;
  width?: number | string;
  className?: string;
}

/**
 * Official FinSight AI brand logo.
 * Uses the approved local SVG assets.
 */
export function FinSightBrandLogo({
  locale,
  background = "light",
  layout = "horizontal",
  width,
  className = "",
}: FinSightBrandLogoProps) {
  const assetName = `finsight-logo-${layout}-${background}${locale === "ar-SA" ? "-ar" : ""}.svg`;

  const style =
    width === undefined
      ? undefined
      : ({
          "--finsight-brand-logo-width":
            typeof width === "number" ? `${width}px` : width,
        } as CSSProperties);

  const classes = [
    "finsight-brand-logo",
    `finsight-brand-logo--${layout}`,
    `finsight-brand-logo--${background}`,
    className,
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <span className={classes} style={style}>
      <img
        src={`/brand/${assetName}`}
        alt="FinSight AI"
        decoding="async"
      />
    </span>
  );
}

export default FinSightBrandLogo;
