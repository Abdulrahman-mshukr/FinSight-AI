from __future__ import annotations

import re
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
import csv
import hashlib
import os

import httpx

from ..contracts import FinancialFact, Provenance
from ..source_registry import SourceRegistryError, load_source_card
from .archive import archive_provider_response
from .base import ConnectorApprovalError, JsonHttpClient

_CIK_RE = re.compile(r"^\d{1,10}$")
_SEC_ACTIONS = {"external_api_retrieval", "local_archive", "local_normalization"}

# Priority order is deliberate: more specific standardized tags precede legacy aliases.
_US_GAAP_METRICS: dict[str, tuple[str, tuple[str, ...]]] = {
    "revenue": ("income_statement", (
        "RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet",
    )),
    "cost_of_revenue": ("income_statement", ("CostOfRevenue", "CostOfGoodsAndServicesSold")),
    "gross_profit": ("income_statement", ("GrossProfit",)),
    "net_income": ("income_statement", ("NetIncomeLoss", "ProfitLoss")),
    "operating_income": ("income_statement", ("OperatingIncomeLoss",)),
    "basic_eps": ("income_statement", ("EarningsPerShareBasic",)),
    "diluted_eps": ("income_statement", ("EarningsPerShareDiluted",)),
    "assets": ("balance_sheet", ("Assets",)),
    "current_assets": ("balance_sheet", ("AssetsCurrent",)),
    "liabilities": ("balance_sheet", ("Liabilities",)),
    "current_liabilities": ("balance_sheet", ("LiabilitiesCurrent",)),
    "stockholders_equity": ("balance_sheet", ("StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest")),
    "cash_and_equivalents": ("balance_sheet", ("CashAndCashEquivalentsAtCarryingValue",)),
    "inventory": ("balance_sheet", ("InventoryNet",)),
    "accounts_receivable": ("balance_sheet", ("AccountsReceivableNetCurrent",)),
    "operating_cash_flow": ("cash_flow", ("NetCashProvidedByUsedInOperatingActivities",)),
    "investing_cash_flow": ("cash_flow", ("NetCashProvidedByUsedInInvestingActivities",)),
    "financing_cash_flow": ("cash_flow", ("NetCashProvidedByUsedInFinancingActivities",)),
    "capital_expenditure": ("cash_flow", ("PaymentsToAcquirePropertyPlantAndEquipment",)),
    "depreciation_amortization": ("cash_flow", ("DepreciationDepletionAndAmortization",)),
}


class SecEdgarConnector:
    """SEC company submissions/XBRL reader. Network calls are blocked until source approval."""

    source_id = "sec-edgar-candidate"
    provider_name = "U.S. Securities and Exchange Commission EDGAR"
    base_url = "https://data.sec.gov"
    mapping_version = "sec-us-gaap-v1"

    def __init__(
        self,
        project_root: Path,
        user_agent: str,
        *,
        client: JsonHttpClient | None = None,
        transport: httpx.BaseTransport | None = None,
        sleeper=None,
    ) -> None:
        self.project_root = Path(project_root).resolve()
        normalized_agent = user_agent.strip() if isinstance(user_agent, str) else ""
        if not re.search(r"FinSightAI/\d+\.\d+(?:\.\d+)?", normalized_agent, re.IGNORECASE) or not re.search(
            r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", normalized_agent, re.IGNORECASE
        ):
            raise ValueError("SEC User-Agent must include FinSightAI/version and a valid contact email")
        self.user_agent = normalized_agent
        self._client = client or JsonHttpClient(
            user_agent=self.user_agent,
            base_url=self.base_url,
            timeout_seconds=15.0,
            transport=transport,
            sleeper=sleeper or __import__("time").sleep,
        )
        self._owns_client = client is None
        self.last_archives: dict[str, dict[str, Any]] = {}

    def _require_source_approval(self) -> None:
        try:
            card = load_source_card(self.project_root, self.source_id)
            card.require_approved(_SEC_ACTIONS)
        except SourceRegistryError as exc:
            raise ConnectorApprovalError(str(exc)) from exc

    @staticmethod
    def normalize_cik(cik: str) -> str:
        value = str(cik).strip()
        if not _CIK_RE.fullmatch(value):
            raise ValueError("CIK must contain 1 to 10 digits")
        return value.zfill(10)

    def fetch_submissions(self, cik: str) -> dict[str, Any]:
        self._require_source_approval()
        normalized = self.normalize_cik(cik)
        path = f"/submissions/CIK{normalized}.json"
        payload, raw_bytes = self._client.get_json_with_bytes(path)
        self.last_archives["submissions"] = archive_provider_response(
            self.project_root, self.source_id, "submissions", f"{self.base_url}{path}", raw_bytes
        )
        return payload

    @staticmethod
    def parse_submissions(payload: dict[str, Any]) -> list[dict[str, Any]]:
        """Parse recent filing metadata without downloading filing documents."""
        filings = payload.get("filings", {}) if isinstance(payload, dict) else {}
        recent = filings.get("recent", {}) if isinstance(filings, dict) else {}
        if not isinstance(recent, dict):
            raise ValueError("SEC submissions payload is missing filings.recent")
        accession_numbers = recent.get("accessionNumber", [])
        forms = recent.get("form", [])
        filed_dates = recent.get("filingDate", [])
        report_dates = recent.get("reportDate", [])
        primary_documents = recent.get("primaryDocument", [])
        lengths = {len(value) for value in (accession_numbers, forms, filed_dates, report_dates, primary_documents) if isinstance(value, list)}
        if len(lengths) > 1 or any(not isinstance(value, list) for value in (accession_numbers, forms, filed_dates, report_dates, primary_documents)):
            raise ValueError("SEC submissions recent filing arrays have inconsistent shapes")
        output = []
        for accession, form, filed, report, document in zip(
            accession_numbers, forms, filed_dates, report_dates, primary_documents
        ):
            if not accession or not form or not filed:
                continue
            output.append({
                "accession_number": str(accession),
                "form": str(form),
                "filed_at": str(filed),
                "report_period_end": str(report) if report else None,
                "primary_document": str(document) if document else None,
            })
        return output

    def fetch_company_facts(self, cik: str) -> dict[str, Any]:
        self._require_source_approval()
        normalized = self.normalize_cik(cik)
        path = f"/api/xbrl/companyfacts/CIK{normalized}.json"
        payload, raw_bytes = self._client.get_json_with_bytes(path)
        self.last_archives["companyfacts"] = archive_provider_response(
            self.project_root, self.source_id, "companyfacts", f"{self.base_url}{path}", raw_bytes
        )
        return payload

    @staticmethod
    def parse_company_facts(payload: dict[str, Any], source_id: str = "sec-edgar-candidate") -> list[FinancialFact]:
        if not isinstance(payload, dict):
            raise ValueError("SEC companyfacts payload must be an object")
        cik = payload.get("cik")
        if cik is None:
            raise ValueError("SEC companyfacts payload is missing cik")
        company_id = str(cik).zfill(10)
        company_name = str(payload.get("entityName") or f"SEC registrant {company_id}")[:300]
        facts_root = payload.get("facts", {})
        if not isinstance(facts_root, dict):
            raise ValueError("SEC companyfacts facts field must be an object")

        output: list[FinancialFact] = []
        seen: set[tuple[str, str, str, str, str]] = set()
        for taxonomy in ("us-gaap",):
            taxonomy_facts = facts_root.get(taxonomy, {})
            if not isinstance(taxonomy_facts, dict):
                continue
            for metric_name, (statement_type, aliases) in _US_GAAP_METRICS.items():
                selected = next((tag for tag in aliases if tag in taxonomy_facts), None)
                if selected is None:
                    continue
                concept = taxonomy_facts[selected]
                if not isinstance(concept, dict) or not isinstance(concept.get("units"), dict):
                    continue
                label = str(concept.get("label") or selected)
                for unit_name, observations in concept["units"].items():
                    if not isinstance(observations, list):
                        continue
                    currency = unit_name[:3] if re.fullmatch(r"[A-Z]{3}(?:/.*)?", str(unit_name)) else None
                    for item in observations:
                        if not isinstance(item, dict) or not item.get("end") or "val" not in item:
                            continue
                        try:
                            end_date = date.fromisoformat(str(item["end"]))
                            start_date = date.fromisoformat(str(item["start"])) if item.get("start") else None
                            amount = Decimal(str(item["val"]))
                            if not amount.is_finite():
                                continue
                        except (ValueError, InvalidOperation):
                            continue

                        if start_date is None:
                            period_kind = "instant"
                            period_type = "instant"
                        else:
                            period_kind = "duration"
                            days = (end_date - start_date).days + 1
                            form = str(item.get("form", ""))
                            fp = str(item.get("fp", "")).upper()
                            # Never label a 6-month YTD duration as a quarter merely because fp=Q2.
                            # The source interval determines the period class; fiscal labels are preserved separately.
                            if days >= 300:
                                period_type = "annual"
                            elif 70 <= days <= 110:
                                period_type = "quarterly"
                            elif 25 <= days <= 35:
                                period_type = "monthly"
                            else:
                                period_type = "other"

                        accession = str(item.get("accn") or item.get("filed") or "unknown")
                        external_id = ":".join((accession, taxonomy, selected, str(unit_name), str(item.get("start", "")), str(item["end"])))
                        identity = (metric_name, str(unit_name), str(item.get("start", "")), str(item["end"]), accession)
                        if identity in seen:
                            continue
                        seen.add(identity)
                        filed_date = None
                        if item.get("filed"):
                            try:
                                filed_date = datetime.combine(date.fromisoformat(str(item["filed"])), datetime.min.time(), tzinfo=timezone.utc)
                            except ValueError:
                                filed_date = None
                        provenance = Provenance(
                            source_id=source_id,
                            collected_at=datetime.now(timezone.utc),
                            external_record_id=external_id,
                            source_uri=f"{SecEdgarConnector.base_url}/api/xbrl/companyfacts/CIK{company_id}.json",
                            published_at=filed_date,
                            updated_at=filed_date,
                            original_label=label,
                            extraction_method="sec-companyfacts-xbrl",
                            confidence=Decimal("1"),
                            mapping_version=SecEdgarConnector.mapping_version,
                            reported_timezone="America/New_York",
                            is_synthetic=False,
                        )
                        fy = item.get("fy")
                        try:
                            fiscal_year = int(fy) if fy is not None else None
                        except (TypeError, ValueError):
                            fiscal_year = None
                        output.append(FinancialFact(
                            company_id=company_id,
                            company_name=company_name,
                            metric_name=metric_name,
                            metric_value=amount,
                            currency=currency,
                            unit=str(unit_name),
                            period_kind=period_kind,
                            period_type=period_type,
                            period_start=start_date,
                            period_end=end_date,
                            fiscal_year=fiscal_year,
                            fiscal_period=str(item.get("fp"))[:8] if item.get("fp") else None,
                            scale=0,
                            statement_type=statement_type,
                            original_concept=f"{taxonomy}:{selected}",
                            source_version=accession,
                            provenance=provenance,
                        ))
        return sorted(output, key=lambda fact: (fact.period_end, fact.statement_type, fact.metric_name))

    def fetch(self, identifier: str) -> dict[str, Any]:
        """Fetch companyfacts for an explicitly supplied CIK; approval is checked first."""
        return self.fetch_company_facts(identifier)

    def parse(self, payload: dict[str, Any]) -> list[dict[str, Any]]:
        return [fact.to_dict() for fact in self.parse_company_facts(payload, self.source_id)]

    @staticmethod
    def provenance(record: dict[str, Any]) -> Provenance:
        raw = record.get("provenance") if isinstance(record, dict) else None
        if not isinstance(raw, dict):
            raise ValueError("SEC normalized record is missing provenance")
        def parse_time(value: str | None):
            if value is None:
                return None
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                raise ValueError("Provenance timestamp must include a timezone")
            return parsed
        return Provenance(
            source_id=str(raw["source_id"]),
            collected_at=parse_time(raw["collected_at"]),
            external_record_id=raw.get("external_record_id"),
            source_uri=raw.get("source_uri"),
            published_at=parse_time(raw.get("published_at")),
            updated_at=parse_time(raw.get("updated_at")),
            original_label=raw.get("original_label"),
            extraction_method=raw.get("extraction_method", "sec-companyfacts-xbrl"),
            confidence=Decimal(str(raw["confidence"])) if raw.get("confidence") is not None else None,
            mapping_version=raw.get("mapping_version", SecEdgarConnector.mapping_version),
            reported_timezone=raw.get("reported_timezone"),
            is_synthetic=bool(raw.get("is_synthetic", False)),
        )

    @classmethod
    def normalize(cls, records: list[dict[str, Any]]) -> list[FinancialFact]:
        normalized: list[FinancialFact] = []
        for row in records:
            if not isinstance(row, dict):
                raise ValueError("SEC parsed records must be objects")
            provenance = cls.provenance(row)
            normalized.append(FinancialFact(
                company_id=str(row["company_id"]),
                company_name=str(row["company_name"]),
                metric_name=str(row["metric_name"]),
                metric_value=Decimal(str(row["metric_value"])),
                currency=row.get("currency"),
                unit=str(row["unit"]),
                period_kind=str(row["period_kind"]),
                period_type=str(row["period_type"]),
                period_start=date.fromisoformat(row["period_start"]) if row.get("period_start") else None,
                period_end=date.fromisoformat(row["period_end"]),
                fiscal_year=int(row["fiscal_year"]) if row.get("fiscal_year") is not None else None,
                fiscal_period=row.get("fiscal_period"),
                scale=int(row.get("scale", 0)),
                statement_type=str(row.get("statement_type", "other")),
                original_concept=row.get("original_concept"),
                source_version=str(row.get("source_version", "1")),
                provenance=provenance,
                is_delayed=row.get("is_delayed"),
                adjustment_type=row.get("adjustment_type"),
            ))
        return normalized

    def validate(self, records: list[FinancialFact]) -> list[dict[str, Any]]:
        from ..quality_rules import (
            load_quality_policy, validate_balance_sheet_sets,
            validate_fact_set, validate_period_sequence,
        )
        policy = load_quality_policy(self.project_root)
        issues = (
            validate_fact_set(records, policy=policy)
            + validate_period_sequence(records, policy=policy)
            + validate_balance_sheet_sets(records, policy=policy)
        )
        return [issue.to_dict() for issue in issues]

    @staticmethod
    def to_ingestion_rows(records: list[FinancialFact]) -> list[dict[str, Any]]:
        """Flatten normalized facts to the shared structured-ingestion row contract."""
        rows: list[dict[str, Any]] = []
        for fact in records:
            provenance = fact.provenance
            rows.append({
                "company_id": fact.company_id,
                "company_name": fact.company_name,
                "period_end": fact.period_end.isoformat(),
                "period_start": fact.period_start.isoformat() if fact.period_start else "",
                "period_kind": fact.period_kind,
                "period_type": fact.period_type,
                "fiscal_year": fact.fiscal_year or "",
                "fiscal_period": fact.fiscal_period or "",
                "metric_name": fact.metric_name,
                "metric_value": str(fact.metric_value),
                "currency": fact.currency or "",
                "unit": fact.unit,
                "scale": fact.scale,
                "source_id": provenance.source_id,
                "source_version": fact.source_version,
                "published_at": provenance.published_at.isoformat() if provenance.published_at else "",
                "filed_at": provenance.published_at.date().isoformat() if provenance.published_at else "",
                "updated_at": provenance.updated_at.isoformat() if provenance.updated_at else "",
                "observed_at": provenance.collected_at.isoformat(),
                "source_url": provenance.source_uri or "",
                "external_record_id": provenance.external_record_id or "",
                "original_concept": fact.original_concept or "",
                "original_label": provenance.original_label or "",
                "reported_timezone": provenance.reported_timezone or "",
                "extraction_method": provenance.extraction_method,
                "confidence": str(provenance.confidence) if provenance.confidence is not None else "",
                "mapping_version": provenance.mapping_version,
                "is_synthetic": provenance.is_synthetic,
                "is_delayed": fact.is_delayed if fact.is_delayed is not None else "",
                "adjustment_type": fact.adjustment_type or "",
            })
        return rows

    def ingest_company_facts(self, cik: str, output_csv: Path | None = None) -> dict[str, Any]:
        """Fetch, archive, normalize and stage one explicitly selected SEC registrant.

        This performs network access only after SEC source approval and writes only local
        immutable raw evidence plus content-addressed derived ingestion artifacts. It never
        connects to PostgreSQL.
        """
        payload = self.fetch_company_facts(cik)
        parsed = self.parse(payload)
        facts = self.normalize(parsed)
        quality_issues = self.validate(facts)
        if not facts:
            raise ValueError("SEC companyfacts response contained no supported mapped financial facts")

        rows = self.to_ingestion_rows(facts)
        if output_csv is None:
            # Keep the staging filename short enough for Windows path limits.
            # The final immutable export name below uses the full normalized-CSV SHA-256.
            output_csv = (
                self.project_root / "data" / "connector_exports" / self.source_id
                / f"CIK{self.normalize_cik(cik)}.csv"
            )
        output_csv = Path(output_csv).resolve()
        try:
            output_csv.relative_to(self.project_root)
        except ValueError as exc:
            raise ValueError("SEC normalized CSV output must remain inside the FinSight AI project root") from exc
        output_csv.parent.mkdir(parents=True, exist_ok=True)
        columns = [
            "company_id", "company_name", "period_end", "period_type", "metric_name",
            "metric_value", "currency", "unit", "source_id", "source_version",
            "period_start", "period_kind", "fiscal_year", "fiscal_period", "scale",
            "statement_type", "published_at", "filed_at", "updated_at", "observed_at", "source_url",
            "external_record_id", "original_concept", "original_label", "reported_timezone",
            "extraction_method", "confidence", "mapping_version", "is_synthetic",
            "is_delayed", "adjustment_type",
        ]
        temp_csv = output_csv.with_name(output_csv.name + f".{os.getpid()}.partial")
        if temp_csv.exists():
            raise FileExistsError(f"SEC temporary export already exists; refusing to overwrite: {temp_csv}")
        try:
            with temp_csv.open("x", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="raise")
                writer.writeheader()
                writer.writerows(rows)
                stream.flush()
                os.fsync(stream.fileno())
            content_hash = hashlib.sha256(temp_csv.read_bytes()).hexdigest()
            # The final target is content-addressed by the full CSV hash. Avoid
            # including the raw-response hash a second time: that made the basename
            # exceed Windows MAX_PATH in deep isolated test/temp directories.
            final_csv = output_csv.with_name(
                f"CIK{self.normalize_cik(cik)}-{content_hash}{output_csv.suffix}"
            )
            if final_csv.exists():
                if hashlib.sha256(final_csv.read_bytes()).hexdigest() != content_hash:
                    raise FileExistsError(f"SEC normalized export path exists with a different hash: {final_csv}")
                temp_csv.unlink()
            else:
                try:
                    with temp_csv.open("rb") as source, final_csv.open("xb") as target:
                        while True:
                            block = source.read(1024 * 1024)
                            if not block:
                                break
                            target.write(block)
                        target.flush()
                        os.fsync(target.fileno())
                except FileExistsError:
                    raise FileExistsError(f"SEC normalized export already exists: {final_csv}")
                except Exception:
                    if final_csv.exists():
                        final_csv.unlink()
                    raise
                if hashlib.sha256(final_csv.read_bytes()).hexdigest() != content_hash:
                    final_csv.unlink()
                    raise OSError("SEC normalized CSV verification failed after exclusive write")
            if temp_csv.exists():
                temp_csv.unlink()
        finally:
            if temp_csv.exists():
                temp_csv.unlink()

        from ..pipeline import ingest_csv
        # The SEC action set intentionally excludes synthetic-only and user-upload permissions.
        result = ingest_csv(
            final_csv, self.project_root, self.source_id,
            required_actions={"external_api_retrieval", "local_archive", "local_normalization"},
        )
        return {
            "status": "completed",
            "source_id": self.source_id,
            "cik": self.normalize_cik(cik),
            "facts_extracted": len(facts),
            "quality_issues": quality_issues,
            "raw_archive": self.last_archives["companyfacts"],
            "normalized_csv": str(final_csv.relative_to(self.project_root)),
            "ingestion": result,
            "database": "NOT_CONNECTED",
        }

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "SecEdgarConnector":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
