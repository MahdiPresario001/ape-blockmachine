# Ecosystem -> network -> blockmachine RPC host.
# Only pairs that exist in Ape (core or an official ApeWorX ecosystem plugin)
# and that blockmachine serves. blockmachine serves mainnets only.
NETWORKS: dict[str, dict[str, str]] = {
    "ethereum": {"mainnet": "rpc-eth.blockmachine.io"},
    "arbitrum": {"mainnet": "rpc-arbitrum.blockmachine.io"},
    "base": {"mainnet": "rpc-base.blockmachine.io"},
    "bsc": {"mainnet": "rpc-bsc.blockmachine.io"},
    "optimism": {"mainnet": "rpc-optimism.blockmachine.io"},
    "polygon": {"mainnet": "rpc-polygon.blockmachine.io"},
}

# Chains that were PoA at some point and need web3's extra-data middleware.
POA_CHAIN_IDS = (
    10,  # Optimism
    56,  # BSC
    137,  # Polygon
    8453,  # Base
)
