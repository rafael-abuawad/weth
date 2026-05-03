from src import erc20
from moccasin.boa_tools import VyperContract


def deploy() -> VyperContract:
    weth: VyperContract = erc20.deploy()
    return weth


def moccasin_main() -> VyperContract:
    return deploy()
