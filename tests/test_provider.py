import pytest
from ape.exceptions import NetworkMismatchError, ProviderError, ProviderNotFoundError
from requests import HTTPError

from ape_blockmachine import NETWORKS
from ape_blockmachine.exceptions import (
    BlockMachineFeatureNotAvailable,
    BlockMachineProviderError,
)
from ape_blockmachine.provider import BlockMachine

NETWORK_CHOICES = [f"{eco}:{net}" for eco, nets in NETWORKS.items() for net in nets]

EXPECTED_HOSTS = {
    "ethereum:mainnet": "rpc-eth.blockmachine.io",
    "arbitrum:mainnet": "rpc-arbitrum.blockmachine.io",
    "base:mainnet": "rpc-base.blockmachine.io",
    "bsc:mainnet": "rpc-bsc.blockmachine.io",
    "optimism:mainnet": "rpc-optimism.blockmachine.io",
    "polygon:mainnet": "rpc-polygon.blockmachine.io",
}


def _get_provider(networks, choice):
    eco, net = choice.split(":")
    return networks.get_ecosystem(eco).get_network(net).get_provider("blockmachine")


def test_registered_networks_match_expected():
    assert sorted(NETWORK_CHOICES) == sorted(EXPECTED_HOSTS)


@pytest.mark.parametrize("choice", NETWORK_CHOICES)
def test_provider_registered(networks, choice):
    provider = _get_provider(networks, choice)
    assert isinstance(provider, BlockMachine)
    assert provider.name == "blockmachine"


@pytest.mark.parametrize("choice", NETWORK_CHOICES)
def test_uris(networks, choice, no_api_key):
    provider = _get_provider(networks, choice)
    host = EXPECTED_HOSTS[choice]
    assert provider.uri == f"https://{host}"
    assert provider.http_uri == f"https://{host}"
    assert provider.ws_uri == f"wss://{host}"
    assert provider.connection_str == f"https://{host}"


def test_testnets_not_registered(networks):
    with pytest.raises(ProviderNotFoundError):
        networks.ethereum.sepolia.get_provider("blockmachine")


def test_no_api_key_means_no_auth_header(provider, no_api_key):
    assert "Authorization" not in provider._request_headers


def test_api_key_sent_as_bearer_header_not_in_url(provider, api_key):
    assert provider._request_headers["Authorization"] == f"Bearer {api_key}"
    assert api_key not in provider.uri
    assert api_key not in provider.ws_uri
    assert api_key not in provider.connection_str


def test_connect_passes_headers(mocker, provider, api_key, mock_web3):
    http_provider = mocker.patch("ape_blockmachine.provider.HTTPProvider")
    mocker.patch("ape_blockmachine.provider.Web3", return_value=mock_web3)
    mock_web3.eth.chain_id = 1
    provider.connect()
    args, kwargs = http_provider.call_args
    assert args[0] == "https://rpc-eth.blockmachine.io"
    assert kwargs["request_kwargs"]["headers"]["Authorization"] == f"Bearer {api_key}"
    mock_web3.eth.set_gas_price_strategy.assert_called_once()


def test_connect_injects_poa_middleware_on_poa_chains(mocker, networks, mock_web3, no_api_key):
    provider = networks.polygon.mainnet.get_provider("blockmachine")
    mocker.patch("ape_blockmachine.provider.HTTPProvider")
    mocker.patch("ape_blockmachine.provider.Web3", return_value=mock_web3)
    mock_web3.eth.chain_id = 137
    provider.connect()
    mock_web3.middleware_onion.inject.assert_called_once()


def test_connect_rejects_wrong_chain(mocker, provider, mock_web3, no_api_key):
    mocker.patch("ape_blockmachine.provider.HTTPProvider")
    mocker.patch("ape_blockmachine.provider.Web3", return_value=mock_web3)
    mock_web3.eth.chain_id = 137
    with pytest.raises(NetworkMismatchError):
        provider.connect()


def test_connect_rejected_key(mocker, provider, api_key, mock_web3):
    mocker.patch("ape_blockmachine.provider.HTTPProvider")
    mocker.patch("ape_blockmachine.provider.Web3", return_value=mock_web3)
    response = mocker.MagicMock()
    response.status_code = 401
    type(mock_web3.eth).chain_id = mocker.PropertyMock(side_effect=HTTPError(response=response))
    with pytest.raises(BlockMachineProviderError, match="rejected the API key") as info:
        provider.connect()

    assert api_key not in str(info.value)


@pytest.mark.parametrize(
    "message",
    [
        "tracing methods require a paid plan",
        "keyless requests are served for the most recent 10000 blocks only; "
        "block 0 is older than that; use an API key for older blocks",
    ],
)
def test_key_required_errors(provider, mock_web3, no_api_key, message):
    provider._web3 = mock_web3
    mock_web3.provider.make_request.return_value = {
        "jsonrpc": "2.0",
        "id": 1,
        "error": {"code": -32000, "message": message},
    }
    with pytest.raises(BlockMachineFeatureNotAvailable, match="BLOCKMACHINE_API_KEY"):
        provider.make_request("debug_traceTransaction", ["0x00"])


def test_other_errors_pass_through(provider, mock_web3, no_api_key):
    provider._web3 = mock_web3
    mock_web3.provider.make_request.return_value = {
        "jsonrpc": "2.0",
        "id": 1,
        "error": {"code": -32000, "message": "missing trie node"},
    }
    with pytest.raises(ProviderError, match="missing trie node") as info:
        provider.make_request("eth_getBalance", ["0x0", "0x1"])

    assert not isinstance(info.value, BlockMachineFeatureNotAvailable)


def test_make_request_retries_on_429(mocker, provider, mock_web3):
    provider._web3 = mock_web3
    calls = {"n": 0}

    def side_effect(rpc, params):
        calls["n"] += 1
        if calls["n"] < 3:
            response = mocker.MagicMock()
            response.status_code = 429
            raise HTTPError(response=response)
        return {"jsonrpc": "2.0", "id": 1, "result": "0x1"}

    mocker.patch.object(provider.config.rate_limit, "min_retry_delay", 1)
    mocker.patch.object(provider.config.rate_limit, "retry_jitter", 1)
    mock_web3.provider.make_request.side_effect = side_effect
    assert provider.make_request("eth_chainId", []) == "0x1"
    assert calls["n"] == 3


def test_make_request_empty_result(provider, mock_web3):
    provider._web3 = mock_web3
    mock_web3.provider.make_request.return_value = {"jsonrpc": "2.0", "id": 1, "result": []}
    assert provider.make_request("eth_getLogs", [{}]) == []
