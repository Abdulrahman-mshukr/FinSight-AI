# Bilingual Language, Direction, Numbers and Typography Standard

**Status:** Mandatory cross-cutting project standard.  
**Applies to:** All 14 project parts, frontend, backend contracts and user-facing outputs.

## 1. Languages

- English: British English only, locale `en-GB`, left-to-right (`LTR`). Use British spelling and terminology, including `organisation`, `analyse`, `colour` and `centre`.
- Arabic: Modern Standard Arabic only, language tag `ar`, Saudi formatting locale `ar-SA`, right-to-left (`RTL`). Avoid colloquial dialect in labels, explanations, alerts and reports.
- Language switching must update language metadata, direction and locale-aware formatting together. Translation resources must use stable keys rather than scattered hard-coded labels.

## 2. Digits and mixed-direction content

- English presentation uses Western digits: `0123456789` (`latn`).
- Arabic presentation uses Arabic-Indic digits: `٠١٢٣٤٥٦٧٨٩` (`arab`). This is the user's selected requirement and must not be silently changed.
- Numeric values, dates, percentages, tickers, identifiers, URLs and currency amounts inside RTL text remain ordered left-to-right and are isolated with a bidirectional-safe element such as HTML `bdi`.
- Changing displayed digits must never change stored values, calculations, identifiers or API data.
- API payloads remain locale-neutral. Store dates as ISO 8601 and currency identifiers as ISO 4217. Financial amounts must retain exact decimal representation; do not use binary floating point for financial calculations.
- Currency conversion must be explicit and traceable. Never infer or silently convert a currency.

## 3. Dates and financial formatting

- Financial periods use the Gregorian calendar by default in both languages. A separately labelled Hijri display may be considered later, but must not silently replace Gregorian financial periods.
- Human-readable date presentation is locale-aware; machine-readable API dates use ISO 8601.
- Currency presentation must identify the currency where ambiguity is possible and preserve the currency's appropriate precision.
- Signs, decimal separators, grouping separators, percentages, basis points, zero and negative values must remain unambiguous in LTR and RTL contexts.

## 4. Typography

Use `config/ui/typography.json` as the initial design-token source of truth. The baseline uses system font stacks only:

- Latin: `Segoe UI`, `Arial`, `sans-serif`.
- Arabic: `Tahoma`, `Segoe UI`, `Arial`, `sans-serif`.

The minimum text size is 14px, with a 16px body baseline. The initial heading sizes, font weights and language-specific line heights are defined in the typography token file. Check local font availability during UI implementation. Do not download or install fonts without the user's prior approval.

## 5. Frontend and backend responsibilities

- Frontend implementation must set `lang` and `dir` at the appropriate document or component boundary, use logical CSS properties, preserve reading order, and isolate mixed-direction financial values.
- Backend services must preserve Unicode text, language metadata and exact financial values. API and JSON data remain machine-readable and locale-neutral; they do not themselves define a font or visual text size.
- User-facing backend-generated reports and documents must receive an explicit locale and preserve the requested direction, typography and numeric isolation. Validate these outputs in the relevant reporting part.

## 6. Acceptance across the 14 parts

Each part must test the bilingual requirements relevant to the components it introduces. Tests must cover language metadata, LTR/RTL direction, the correct digit set, mixed Arabic/Latin content, numeric signs and precision, dates, currencies and text encoding as applicable. Frontend and reporting parts must additionally test actual rendered layout, typography, readability, charts, tables, tooltips, forms and exports.

No part may introduce a remote font, dependency, extension, service or other downloadable component without the user's explicit approval. This standard does not override the free-only cost policy.
