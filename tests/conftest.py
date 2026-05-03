import pytest
import boa
from eth_account import Account
from eth_utils import to_checksum_address
from src import erc20

# Deterministic keys for permit tests only (never use on mainnet).
PERMIT_OWNER_KEY = "0x" + "01" * 32
OTHER_SIGNER_KEY = "0x" + "02" * 32


@pytest.fixture
def users():
    addresses = [boa.env.generate_address() for _ in range(10)]
    for addr in addresses:
        boa.env.set_balance(addr, int(100 * 10**18))
    return addresses


@pytest.fixture
def bob(users):
    return users[0]


@pytest.fixture
def alice(users):
    return users[1]


@pytest.fixture
def charlie(users):
    return users[2]


@pytest.fixture
def erc20_contract():
    return erc20.deploy()


@pytest.fixture
def permit_owner():
    acct = Account.from_key(PERMIT_OWNER_KEY)
    boa.env.set_balance(acct.address, 100 * 10**18)
    return acct


def sign_permit(
    contract,
    sign_with: Account,
    owner_address: str,
    spender_address: str,
    value: int,
    nonce: int,
    deadline: int,
):
    """Sign EIP-2612 Permit; message.owner must match the intended on-chain owner."""
    _, name, version, chain_id, verifying_contract, _, _ = contract.eip712Domain()
    vc = to_checksum_address(verifying_contract)
    owner = to_checksum_address(owner_address)
    spender = to_checksum_address(spender_address)

    full_message = {
        "types": {
            "EIP712Domain": [
                {"name": "name", "type": "string"},
                {"name": "version", "type": "string"},
                {"name": "chainId", "type": "uint256"},
                {"name": "verifyingContract", "type": "address"},
            ],
            "Permit": [
                {"name": "owner", "type": "address"},
                {"name": "spender", "type": "address"},
                {"name": "value", "type": "uint256"},
                {"name": "nonce", "type": "uint256"},
                {"name": "deadline", "type": "uint256"},
            ],
        },
        "primaryType": "Permit",
        "domain": {
            "name": name,
            "version": version,
            "chainId": chain_id,
            "verifyingContract": vc,
        },
        "message": {
            "owner": owner,
            "spender": spender,
            "value": value,
            "nonce": nonce,
            "deadline": deadline,
        },
    }

    signed = sign_with.sign_typed_data(full_message=full_message)
    sig = signed.signature
    v = int(sig[64])
    if v < 27:
        v += 27
    r = sig[0:32]
    s = sig[32:64]
    return v, r, s
