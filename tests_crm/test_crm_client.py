import json
from unittest.mock import Mock, patch

import pytest

from crm_client import CRMClient, load_config


def response(payload, status=200):
    result = Mock()
    result.status_code = status
    result.json.return_value = payload
    result.raise_for_status.return_value = None
    return result


@patch("crm_client.requests.post")
def test_creates_deal_when_invoice_is_new(post):
    post.side_effect = [response({"result": []}), response({"result": 7}, 201)]
    result = CRMClient("http://crm", "rest/1/test").update_payment_status("INV-1", "Клиент", 100, "Оплачен")
    assert result["result"] == 7
    assert post.call_args_list[1].args[0].endswith("crm.deal.add.json")


@patch("crm_client.requests.post")
def test_updates_existing_invoice_without_duplicate(post):
    post.side_effect = [response({"result": [{"ID": 3}]}), response({"result": 3})]
    CRMClient("http://crm").update_payment_status("INV-1", "Клиент", 100, "Оплачен")
    assert post.call_args_list[1].args[0].endswith("crm.deal.update.json")


@patch("crm_client.requests.post", side_effect=__import__("requests").RequestException("offline"))
def test_connection_error_is_translated(post):
    with pytest.raises(ConnectionError, match="CRM недоступна"):
        CRMClient("http://crm").find_deal_by_invoice("INV-1")


def test_config_has_no_secret(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"crm_base_url": "http://localhost", "timeout_seconds": 3}), encoding="utf-8")
    assert load_config(path)[0] == "http://localhost"
