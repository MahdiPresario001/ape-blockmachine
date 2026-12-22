import ape
import pytest
from web3 import Web3

from ape_blockmachine.provider import API_KEY_ENV_VAR


@pytest.fixture
def networks():
    return ape.networks


@pytest.fixture
def no_api_key(monkeypatch):
    monkeypatch.delenv(API_KEY_ENV_VAR, raising=False)


@pytest.fixture
def api_key(monkeypatch):
    key = "TEST_KEY_123"
    monkeypatch.setenv(API_KEY_ENV_VAR, key)
    return key


@pytest.fixture
def mock_web3(mocker):
    mock = mocker.MagicMock(spec=Web3)
    mock.eth = mocker.MagicMock()
    mock.provider = mocker.MagicMock()
    return mock


@pytest.fixture
def provider(networks):
    return networks.ethereum.mainnet.get_provider("blockmachine")
