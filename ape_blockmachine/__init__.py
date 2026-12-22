from ape import plugins


@plugins.register(plugins.Config)
def config_class():
    from .config import BlockMachineConfig

    return BlockMachineConfig


@plugins.register(plugins.ProviderPlugin)
def providers():
    from ._utils import NETWORKS
    from .provider import BlockMachine

    for ecosystem_name, network_names in NETWORKS.items():
        for network_name in network_names:
            yield ecosystem_name, network_name, BlockMachine


def __getattr__(name: str):
    if name == "NETWORKS":
        from ._utils import NETWORKS

        return NETWORKS

    if name == "BlockMachine":
        from .provider import BlockMachine

        return BlockMachine

    if name == "BlockMachineConfig":
        from .config import BlockMachineConfig

        return BlockMachineConfig

    raise AttributeError(name)


__all__ = [
    "NETWORKS",
    "BlockMachine",
    "BlockMachineConfig",
]
