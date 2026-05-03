# pragma version ~=0.4.3
# pragma nonreentrancy off
"""
@title Modern and Gas-Efficient WETH implementation
@license GNU Affero General Public License v3.0 only
"""

from ethereum.ercs import IERC20
implements: IERC20

from ethereum.ercs import IERC20Detailed
implements: IERC20Detailed

from snekmate.tokens.interfaces import IERC20Permit
implements: IERC20Permit

from snekmate.utils.interfaces import IERC5267
implements: IERC5267

from snekmate.utils import eip712_domain_separator
initializes: eip712_domain_separator
exports: eip712_domain_separator.eip712Domain

from snekmate.utils import ecdsa


# @dev The 32-byte type hash of the `permit` function.
_PERMIT_TYPE_HASH: constant(bytes32) = keccak256(
    "Permit(address owner,address spender,uint256 value,uint256 nonce,uint256 deadline)"
)

_balances: HashMap[address, uint256]
_allowances: HashMap[address, HashMap[address, uint256]]
_total_supply: uint256
_nonces: HashMap[address, uint256]


@deploy
@payable
def __init__():
    eip712_domain_separator.__init__("weth-permit", "1")


@external
@payable
def __default__():
    self._mint(msg.sender, msg.value)


@external
@payable
def mint():
    self._mint(msg.sender, msg.value)


@external
def burn(amount: uint256):
    self._burn(msg.sender, amount)


@external
def burnForm(owner: address, amount: uint256):
    self._allowances[owner][msg.sender] -= amount
    self._burn(owner, amount)



@external
def transfer(to: address, amount: uint256) -> bool:
    self._transfer(msg.sender, to, amount)
    return True


@external
def approve(spender: address, allowance: uint256) -> bool:
    self._approve(msg.sender, spender, allowance)
    return True


@external
def transferFrom(owner: address, to: address, amount: uint256) -> bool:
    self._allowances[owner][msg.sender] -= amount
    self._transfer(owner, to, amount)
    return True


@external
def permit(
    owner: address,
    spender: address,
    amount: uint256,
    deadline: uint256,
    v: uint8,
    r: bytes32,
    s: bytes32,
):
    assert block.timestamp < deadline  # dev: deadline expired

    current_nonce: uint256 = self._nonces[owner]
    self._nonces[owner] += 1

    struct_hash: bytes32 = keccak256(
        abi_encode(
            _PERMIT_TYPE_HASH, owner, spender, amount, current_nonce, deadline
        )
    )
    hash: bytes32 = eip712_domain_separator._hash_typed_data_v4(struct_hash)

    signer: address = ecdsa._recover_vrs(
        hash, convert(v, uint256), convert(r, uint256), convert(s, uint256)
    )
    assert owner == signer

    self._approve(owner, spender, amount)


@external
@view
def totalSupply() -> uint256:
    return self._total_supply


@external
@view
def balanceOf(owner: address) -> uint256:
    return self._balances[owner]


@external
@view
def allowance(owner: address, spender: address) -> uint256:
    return self._allowances[owner][spender]


@external
@view
def nonces(owner: address) -> uint256:
    return self._nonces[owner]


@external
@view
def DOMAIN_SEPARATOR() -> bytes32:
    return eip712_domain_separator._domain_separator_v4()


@external
@view
def name() -> String[11]:
    return "Permit WETH"


@external
@view
def symbol() -> String[6]:
    return "pWETH"


@external
@view
def decimals() -> uint8:
    return 18


@internal
def _mint(to: address, amount: uint256):
    self._balances[to] += amount
    self._total_supply += amount
    log IERC20.Transfer(sender=empty(address), receiver=to, value=amount)


@internal
def _burn(owner: address, amount: uint256):
    self._balances[owner] -= amount
    self._total_supply -= amount

    success: bool = False
    response: Bytes[32] = b""
    success, response = raw_call(owner, b"", max_outsize=32, value=amount, revert_on_failure=False)
    assert success

    log IERC20.Transfer(sender=owner, receiver=empty(address), value=amount)


@internal
def _transfer(owner: address, to: address, amount: uint256):
    self._balances[owner] -= amount
    self._balances[to] += amount
    log IERC20.Transfer(sender=owner, receiver=to, value=amount)


@internal
def _approve(owner: address, spender: address, allowance: uint256):
    self._allowances[owner][spender] = allowance
    log IERC20.Approval(owner=owner, spender=spender, value=allowance)
