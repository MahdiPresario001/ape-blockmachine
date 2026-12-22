from ape.api import PluginConfig


class RateLimitConfig(PluginConfig):
    """
    Retry settings used when blockmachine answers with HTTP 429.

    Args:
        min_retry_delay (int): Milliseconds to wait before the first retry.
          Defaults to ``1_000``.
        retry_backoff_factor (int): Multiplier applied to the delay after each
          failed attempt. Defaults to ``2``.
        max_retry_delay (int): Upper bound for the delay in milliseconds.
          Defaults to ``30_000``.
        max_retries (int): Maximum number of retries. Defaults to ``3``.
        retry_jitter (int): Random milliseconds (up to this value) added to
          each delay. Defaults to ``250``.
    """

    min_retry_delay: int = 1_000
    retry_backoff_factor: int = 2
    max_retry_delay: int = 30_000
    max_retries: int = 3
    retry_jitter: int = 250


class BlockMachineConfig(PluginConfig):
    """
    Configuration for the blockmachine provider (``blockmachine:`` in ``ape-config.yaml``).

    Args:
        rate_limit (RateLimitConfig): Retry settings for rate-limited requests.
    """

    rate_limit: RateLimitConfig = RateLimitConfig()
