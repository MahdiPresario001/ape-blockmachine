from ape.exceptions import ProviderError


class BlockMachineProviderError(ProviderError):
    """
    An error raised by the blockmachine provider plugin.
    """


class BlockMachineFeatureNotAvailable(BlockMachineProviderError):
    """
    Raised when a request needs an API key, for example trace/debug calls
    or blocks older than the keyless window.
    """
