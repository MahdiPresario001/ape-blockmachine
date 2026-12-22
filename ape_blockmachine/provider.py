import os
from collections.abc import Iterable
from typing import Any

from ape.api import UpstreamProvider
from ape.exceptions import ProviderError
from ape.utils import request_with_retry
from ape_ethereum.provider import Web3Provider
from requests.exceptions import HTTPError
from web3 import HTTPProvider, Web3
from web3.gas_strategies.rpc import rpc_gas_price_strategy

try:
    from web3.middleware import ExtraDataToPOAMiddleware  # type: ignore
except ImportError:
    from web3.middleware import (  # type: ignore
        geth_poa_middleware as ExtraDataToPOAMiddleware,  # noqa: N812
    )

from ._utils import NETWORKS, POA_CHAIN_IDS
from .exceptions import BlockMachineFeatureNotAvailable, BlockMachineProviderError

API_KEY_ENV_VAR = "BLOCKMACHINE_API_KEY"

# Substrings of blockmachine error messages that mean "this needs an API key".
_KEY_REQUIRED_MESSAGES = ("require a paid plan", "use an API key")


def _get_api_key() -> str | None:
    return os.environ.get(API_KEY_ENV_VAR) or None


class BlockMachine(Web3Provider, UpstreamProvider):
    """
    A web3 provider using an HTTP connection to blockmachine.

    Without ``BLOCKMACHINE_API_KEY`` set, requests are keyless (free tier).
    With it set, the key is sent as an ``Authorization: Bearer`` header;
    it is never part of the URL.

    Docs: https://blockmachine.io
    """

    @property
    def _host(self) -> str:
        ecosystem_name = self.network.ecosystem.name
        network_name = self.network.name
        try:
            return NETWORKS[ecosystem_name][network_name]
        except KeyError as err:
            raise ProviderError(
                f"blockmachine does not serve '{ecosystem_name}:{network_name}'."
            ) from err

    @property
    def uri(self) -> str:
        """
        blockmachine HTTPS endpoint for the active network (no credentials in it).
        """
        return f"https://{self._host}"

    @property
    def http_uri(self) -> str:
        # NOTE: Overriding `Web3Provider.http_uri` implementation
        return self.uri

    @property
    def ws_uri(self) -> str:
        # NOTE: Overriding `Web3Provider.ws_uri` implementation.
        # Informational: this provider connects over HTTP.
        return f"wss://{self._host}"

    @property
    def connection_str(self) -> str:
        return self.uri

    @property
    def _request_headers(self) -> dict[str, str]:
        headers = self.network_manager.get_request_headers(
            self.network.ecosystem.name, self.network.name, self.name
        )
        if api_key := _get_api_key():
            headers["Authorization"] = f"Bearer {api_key}"

        return dict(headers)

    def connect(self):
        self._web3 = Web3(HTTPProvider(self.uri, request_kwargs={"headers": self._request_headers}))
        try:
            chain_id = self._web3.eth.chain_id
        except HTTPError as err:
            if err.response is not None and err.response.status_code in (401, 403):
                raise BlockMachineProviderError(
                    f"blockmachine rejected the API key in ${API_KEY_ENV_VAR} "
                    f"(HTTP {err.response.status_code})."
                ) from err

            raise

        self.network.verify_chain_id(chain_id)

        if (
            chain_id in POA_CHAIN_IDS or self.network.inject_poa_middleware
        ) and ExtraDataToPOAMiddleware not in self._web3.middleware_onion:
            self._web3.middleware_onion.inject(ExtraDataToPOAMiddleware, layer=0)

        self._web3.eth.set_gas_price_strategy(rpc_gas_price_strategy)

    def disconnect(self):
        self._web3 = None

    def _make_request_with_retry(self, rpc: str, parameters: Iterable | None = None) -> Any:
        rate_limit = self.config.rate_limit
        return request_with_retry(
            lambda: self._make_request(rpc, parameters=parameters),
            min_retry_delay=rate_limit.min_retry_delay,
            retry_backoff_factor=rate_limit.retry_backoff_factor,
            max_retry_delay=rate_limit.max_retry_delay,
            max_retries=rate_limit.max_retries,
            retry_jitter=rate_limit.retry_jitter,
            is_rate_limit=_is_rate_limit,
        )

    def _make_request(self, rpc: str, parameters: Iterable | None = None) -> Any:
        try:
            return super()._make_request(rpc, parameters=parameters)
        except ProviderError as err:
            message = str(err)
            if any(m in message for m in _KEY_REQUIRED_MESSAGES) and not isinstance(
                err, BlockMachineFeatureNotAvailable
            ):
                hint = "" if _get_api_key() else f" Set ${API_KEY_ENV_VAR} to use an API key."
                raise BlockMachineFeatureNotAvailable(f"{message}.{hint}") from err

            raise


def _is_rate_limit(err: Exception) -> bool:
    return (
        isinstance(err, HTTPError) and err.response is not None and err.response.status_code == 429
    )
