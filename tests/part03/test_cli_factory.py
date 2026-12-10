from pathlib import Path

import httpx
import pytest

from finsight.cli import main
from finsight.ingestion.connectors import ConnectorFactoryError, LocalCsvUploadConnector, SecEdgarConnector, build_connector


def test_connector_factory_constructs_without_network_io(project_root: Path):
    upload = build_connector("user-upload-pending", project_root)
    assert isinstance(upload, LocalCsvUploadConnector)
    sec = build_connector(
        "sec-edgar-candidate", project_root,
        user_agent="FinSightAI/0.1 contact: test@example.com",
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json={"x": 1})),
        sleeper=lambda _: None,
    )
    assert isinstance(sec, SecEdgarConnector)
    sec.close()
    with pytest.raises(ConnectorFactoryError):
        build_connector("unknown-source", project_root)


def test_scope_cli_returns_explicit_selection_without_claiming_source_approval(project_root: Path, capsys):
    result = main(["scope", "--root", str(project_root), "--market", "US", "--company", "320193"])
    assert result == 0
    import json
    output = json.loads(capsys.readouterr().out)
    assert output["selected_company_ids"] == ["0000320193"]
    assert output["source_state"] == "pending_source_rights_and_connector_approval"
    assert output["coverage_claims"]["claim_full_market_coverage"] is False


def test_scope_cli_rejects_wildcard(project_root: Path, capsys):
    result = main(["scope", "--root", str(project_root), "--market", "US", "--company", "*"])
    assert result == 2
    assert 'Wildcard' in capsys.readouterr().out
