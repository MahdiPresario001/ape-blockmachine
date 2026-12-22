"""
Live tests against the public blockmachine endpoints (keyless).

Run with: ``pytest -m integration``
"""

import time

import pytest
import websocket  # type: ignore
from ape import networks

from ape_blockmachine import NETWORKS
from ape_blockmachine.exceptions import BlockMachineFeatureNotAvailable

pytestmark = pytest.mark.integration

EXPECTED_CHAIN_IDS = {
    "ethereum:mainnet": 1,
    "arbitrum:mainnet": 42161,
    "base:mainnet": 8453,
    "bsc:mainnet": 56,
    "optimism:mainnet": 10,
    "polygon:mainnet": 137,
}
NETWORK_CHOICES = [f"{eco}:{net}" for eco, nets in NETWORKS.items() for net in nets]

# A head block older than this is treated as stale.
MAX_HEAD_AGE_SECONDS = 300


@pytest.fixture(params=NETWORK_CHOICES)
def live_provider(request, monkeypatch):
    monkeypatch.delenv("BLOCKMACHINE_API_KEY", raising=False)
    with networks.parse_network_choice(f"{request.param}:blockmachine") as provider:
        yield request.param, provider


def test_chain_id_and_head(live_provider):
    choice, provider = live_provider
    assert provider.chain_id == EXPECTED_CHAIN_IDS[choice]

    head = provider.get_block("latest")
    assert head.number > 0
    assert time.time() - head.timestamp < MAX_HEAD_AGE_SECONDS


def test_ws_handshake(live_provider):
    _, provider = live_provider
    ws = websocket.WebSocket()
    ws.connect(provider.ws_uri, timeout=15)
    ws.close()


def test_trace_needs_key_when_keyless(live_provider):
    _, provider = live_provider
    with pytest.raises(BlockMachineFeatureNotAvailable):
        provider.make_request("debug_traceBlockByNumber", ["latest", {"tracer": "callTracer"}])
