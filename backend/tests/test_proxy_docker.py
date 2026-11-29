"""Opt-in security regression test against a fresh local Docker stack."""

import os
from http.client import HTTPConnection

import pytest


@pytest.mark.skipif(
    os.environ.get("EVOLUTRONIA_PROXY_TEST") != "1",
    reason="Requires a fresh local Docker test stack on port 18081",
)
def test_proxy_preserva_limite_de_escrituras():
    def request_status(forwarded_for=None):
        connection = HTTPConnection("127.0.0.1", 18081, timeout=5)
        headers = {"Content-Type": "application/json"}

        if forwarded_for is not None:
            headers["X-Forwarded-For"] = forwarded_for

        try:
            connection.request(
                "POST",
                "/api/agentes",
                body="{}",
                headers=headers,
            )
            response = connection.getresponse()
            response.read()
            return response.status
        finally:
            connection.close()

    for _ in range(30):
        assert request_status() == 422

    assert request_status() == 429

    assert request_status("192.0.2.100") == 429
