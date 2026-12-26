# Quick Start

Use the [blockmachine](https://blockmachine.io) RPC provider plugin to connect Ape to blockmachine's public endpoints.
The `ape-blockmachine` plugin supports the following ecosystems (mainnets only):

| Ape network                     | Chain ID | Endpoint                               | Ecosystem plugin |
| ------------------------------- | -------- | -------------------------------------- | ---------------- |
| `ethereum:mainnet:blockmachine` | 1        | `https://rpc-eth.blockmachine.io`      | built in         |
| `arbitrum:mainnet:blockmachine` | 42161    | `https://rpc-arbitrum.blockmachine.io` | `ape-arbitrum`   |
| `base:mainnet:blockmachine`     | 8453     | `https://rpc-base.blockmachine.io`     | `ape-base`       |
| `bsc:mainnet:blockmachine`      | 56       | `https://rpc-bsc.blockmachine.io`      | `ape-bsc`        |
| `optimism:mainnet:blockmachine` | 10       | `https://rpc-optimism.blockmachine.io` | `ape-optimism`   |
| `polygon:mainnet:blockmachine`  | 137      | `https://rpc-polygon.blockmachine.io`  | `ape-polygon`    |

## Dependencies

- [Python 3](https://www.python.org/downloads) version 3.10 or greater.
- [Ape](https://github.com/ApeWorX/ape) 0.8. Versions follow Ape's: `ape-blockmachine` 0.8.x works with Ape 0.8.x.

## Installation

### via `ape`

```bash
ape plugins install blockmachine
```

### via `pip`

You can install the latest release via [`pip`](https://pypi.org/project/pip/):

```bash
pip install ape-blockmachine
```

### via source

You can clone the repository and install for development:

```bash
git clone https://github.com/MahdiPresario001/ape-blockmachine.git
cd ape-blockmachine
uv sync --group dev
```

## Quick Usage

**NOTE**: For networks other than Ethereum, install the matching ecosystem plugin too, for example:

```bash
ape plugins install arbitrum base bsc optimism polygon
```

To use blockmachine in most commands, set it via the `--network` option:

```bash
ape console --network ethereum:mainnet:blockmachine
```

To connect to blockmachine from a Python script, use the `networks` top-level manager:

```python
from ape import networks

with networks.parse_network_choice("base:mainnet:blockmachine") as provider:
    print(provider.chain_id, provider.get_block("latest").number)
```

To make blockmachine the default provider for a network, add this to your `ape-config.yaml`:

```yaml
ethereum:
  mainnet:
    default_provider: blockmachine
```

### API key

No key is needed to get started: without one, requests are keyless and served at the free-tier limit.

For paid traffic, set your API key in the `BLOCKMACHINE_API_KEY` environment variable, either in your current terminal session or in your shell RC file (e.g. `.bashrc`):

```bash
export BLOCKMACHINE_API_KEY=<your-api-key>
```

The plugin sends the key as an `Authorization: Bearer <key>` header.
It is never put in the URL, so it does not show up in Ape's connection strings or logs.
When the variable is unset, the plugin connects keyless.

Some requests need a key.
Keyless requests are limited to recent blocks, and trace/debug methods (for example `debug_traceTransaction`) require a paid plan.
In these cases the plugin raises `BlockMachineFeatureNotAvailable` with blockmachine's message.
If the key is rejected, connecting raises `BlockMachineProviderError`.

### Configuration

Requests that get an HTTP 429 response are retried with backoff.
You can tune this in your `ape-config.yaml`:

```yaml
blockmachine:
  rate_limit:
    min_retry_delay: 1000  # milliseconds
    retry_backoff_factor: 2
    max_retry_delay: 30000  # milliseconds
    max_retries: 3
    retry_jitter: 250  # milliseconds
```

## Development

Unit tests do not need network access or a key:

```bash
uv run pytest
```

Live tests connect keyless to every supported network and check the chain ID, a recent head block, the websocket endpoint, and that trace calls ask for a key:

```bash
uv run pytest -m integration
```

To build the docs locally:

```bash
uv sync --group docs
uv run sphinx-ape build .
```
