import { useState } from "react";
import { apiPost, ApiClientError } from "../api/client";
import type { Locale } from "../types";
import { t } from "../i18n/messages";

export function JsonWorkbench({ locale, path, initialValue, disabled = false }: {
  locale: Locale;
  path: string;
  initialValue: string;
  disabled?: boolean;
}) {
  const [payload, setPayload] = useState(initialValue);
  const [result, setResult] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit() {
    setError("");
    setResult("");
    let parsed: unknown;
    try {
      parsed = JSON.parse(payload);
    } catch {
      setError(t(locale, "invalidJson"));
      return;
    }
    setBusy(true);
    try {
      const response = await apiPost<unknown>(path, parsed);
      setResult(JSON.stringify(response, null, 2));
    } catch (reason) {
      const apiError = reason instanceof ApiClientError ? reason : new Error(t(locale, "requestFailed"));
      setError(apiError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="workbench">
      <div className="workbench-meta">
        <span className="field-label">{t(locale, "endpoint")}</span>
        <code>POST /api/v1{path}</code>
      </div>
      <label className="field-label" htmlFor={`json-${path}`}>{t(locale, "requestJson")}</label>
      <textarea id={`json-${path}`} value={payload} onChange={(event) => setPayload(event.target.value)} spellCheck={false} />
      <div className="workbench-actions">
        <button className="button button-primary" type="button" onClick={submit} disabled={disabled || busy}>
          {busy ? t(locale, "loading") : t(locale, "sendRequest")}
        </button>
      </div>
      {disabled && <p className="inline-notice">{t(locale, "disabled")}</p>}
      {error && <div className="result-panel error" role="alert">{error}</div>}
      {result && <div className="result-panel"><div className="field-label">{t(locale, "response")}</div><pre>{result}</pre></div>}
    </div>
  );
}
