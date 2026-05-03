import boa
from eth_account import Account
from eth_utils import to_checksum_address

from conftest import OTHER_SIGNER_KEY, sign_permit

# --- deployment & metadata ---


def test_erc20_name(erc20_contract):
    assert erc20_contract.name() == "Permit WETH"


def test_erc20_symbol(erc20_contract):
    assert erc20_contract.symbol() == "pWETH"


def test_erc20_decimals(erc20_contract):
    assert erc20_contract.decimals() == 18


def test_eip712_domain_matches_constructor(erc20_contract):
    bitmap, name, version, chain_id, verifying_contract, salt, extensions = (
        erc20_contract.eip712Domain()
    )
    # ERC-5267 bitmap 0x0f (name, version, chainId, verifyingContract); boa may return bytes1.
    bm = int(bitmap) if isinstance(bitmap, int) else int.from_bytes(bytes(bitmap), "big")
    assert bm == 15
    assert name == "weth-permit"
    assert version == "1"
    assert verifying_contract == erc20_contract.address
    assert salt == b"\x00" * 32
    assert extensions == []
    assert chain_id == erc20_contract.eval("chain.id")


def test_domain_separator_matches_module_view(erc20_contract):
    assert erc20_contract.DOMAIN_SEPARATOR() == erc20_contract.eval(
        "eip712_domain_separator._domain_separator_v4()"
    )


# --- mint / deposit ---


def test_deposit_mints_with_fallback(erc20_contract, bob):
    assert erc20_contract.balanceOf(bob) == 0
    assert erc20_contract.totalSupply() == 0
    with boa.env.prank(bob):
        mint_amount = int(0.5 * 10**18)
        boa.env.raw_call(to_address=erc20_contract.address, value=mint_amount)
    assert erc20_contract.balanceOf(bob) == mint_amount
    assert erc20_contract.totalSupply() == mint_amount


def test_multiple_mints_with_fallback(erc20_contract, users):
    mint_amount = int(0.5 * 10**18)
    for user in users:
        assert erc20_contract.balanceOf(user) == 0
        with boa.env.prank(user):
            boa.env.raw_call(to_address=erc20_contract.address, value=mint_amount)
        assert erc20_contract.balanceOf(user) == mint_amount
    total_supply = len(users) * mint_amount
    assert erc20_contract.totalSupply() == total_supply


def test_single_mint(erc20_contract, bob):
    assert erc20_contract.balanceOf(bob) == 0
    assert erc20_contract.totalSupply() == 0
    with boa.env.prank(bob):
        mint_amount = int(0.5 * 10**18)
        erc20_contract.mint(value=mint_amount)
    assert erc20_contract.balanceOf(bob) == mint_amount
    assert erc20_contract.totalSupply() == mint_amount


def test_multiple_mints(erc20_contract, users):
    mint_amount = int(0.5 * 10**18)
    for user in users:
        assert erc20_contract.balanceOf(user) == 0
        with boa.env.prank(user):
            erc20_contract.mint(value=mint_amount)
        assert erc20_contract.balanceOf(user) == mint_amount
    total_supply = len(users) * mint_amount
    assert erc20_contract.totalSupply() == total_supply


# --- transfer / approve / transferFrom ---


def test_transfer_updates_balances_constant_supply(erc20_contract, bob, alice):
    amount = 10**18
    with boa.env.prank(bob):
        erc20_contract.mint(value=amount)
    with boa.env.prank(bob):
        assert erc20_contract.transfer(alice, amount) is True
    assert erc20_contract.balanceOf(bob) == 0
    assert erc20_contract.balanceOf(alice) == amount
    assert erc20_contract.totalSupply() == amount


def test_approve_sets_allowance(erc20_contract, bob, alice):
    allowance = 123456789
    with boa.env.prank(bob):
        assert erc20_contract.approve(alice, allowance) is True
    assert erc20_contract.allowance(bob, alice) == allowance


def test_transferFrom_spends_allowance(erc20_contract, bob, alice, charlie):
    amount = 10**18
    with boa.env.prank(bob):
        erc20_contract.mint(value=amount)
    with boa.env.prank(bob):
        erc20_contract.approve(alice, amount)
    with boa.env.prank(alice):
        assert erc20_contract.transferFrom(bob, charlie, amount) is True
    assert erc20_contract.balanceOf(bob) == 0
    assert erc20_contract.balanceOf(charlie) == amount
    assert erc20_contract.allowance(bob, alice) == 0


def test_transferFrom_insufficient_allowance_reverts(erc20_contract, bob, alice, charlie):
    amount = 10**18
    with boa.env.prank(bob):
        erc20_contract.mint(value=amount)
    with boa.env.prank(bob):
        erc20_contract.approve(alice, amount // 2)
    with boa.reverts(compiler="safesub"):
        with boa.env.prank(alice):
            erc20_contract.transferFrom(bob, charlie, amount)


# --- burn / burnForm ---


def test_burn_returns_native_and_updates_supply(erc20_contract, bob):
    amount = 10**18
    with boa.env.prank(bob):
        erc20_contract.mint(value=amount)
    half = amount // 2
    eth_before = boa.env.get_balance(bob)
    with boa.env.prank(bob):
        erc20_contract.burn(half)
    assert erc20_contract.balanceOf(bob) == amount - half
    assert erc20_contract.totalSupply() == amount - half
    assert boa.env.get_balance(bob) == eth_before + half


def test_burnForm_burns_from_owner_with_allowance(erc20_contract, bob, alice):
    amount = 10**18
    with boa.env.prank(bob):
        erc20_contract.mint(value=amount)
    with boa.env.prank(bob):
        erc20_contract.approve(alice, amount)
    half = amount // 2
    bob_eth_before = boa.env.get_balance(bob)
    with boa.env.prank(alice):
        erc20_contract.burnForm(bob, half)
    assert erc20_contract.balanceOf(bob) == amount - half
    assert erc20_contract.allowance(bob, alice) == amount - half
    assert boa.env.get_balance(bob) == bob_eth_before + half


def test_burnForm_insufficient_allowance_reverts(erc20_contract, bob, alice):
    amount = 10**18
    with boa.env.prank(bob):
        erc20_contract.mint(value=amount)
    with boa.env.prank(bob):
        erc20_contract.approve(alice, amount // 2)
    with boa.reverts(compiler="safesub"):
        with boa.env.prank(alice):
            erc20_contract.burnForm(bob, amount)


# --- permit ---


def test_permit_sets_allowance_and_increments_nonce(
    erc20_contract, permit_owner, alice
):
    owner = to_checksum_address(permit_owner.address)
    spender = to_checksum_address(alice)
    value = 10**18
    deadline = 2**256 - 1
    nonce = erc20_contract.nonces(owner)
    assert nonce == 0

    v, r, s = sign_permit(
        erc20_contract, permit_owner, owner, spender, value, nonce, deadline
    )
    erc20_contract.permit(owner, spender, value, deadline, v, r, s)

    assert erc20_contract.allowance(owner, spender) == value
    assert erc20_contract.nonces(owner) == nonce + 1


def test_permit_expired_deadline_reverts(erc20_contract, permit_owner, alice):
    owner = to_checksum_address(permit_owner.address)
    spender = to_checksum_address(alice)
    value = 10**18
    deadline = boa.env.timestamp + 60
    nonce = erc20_contract.nonces(owner)
    v, r, s = sign_permit(
        erc20_contract, permit_owner, owner, spender, value, nonce, deadline
    )
    boa.env.time_travel(seconds=120)
    with boa.reverts(dev="deadline expired"):
        erc20_contract.permit(owner, spender, value, deadline, v, r, s)


def test_permit_wrong_signer_reverts(erc20_contract, permit_owner, alice):
    owner = to_checksum_address(permit_owner.address)
    spender = to_checksum_address(alice)
    value = 10**18
    deadline = 2**256 - 1
    nonce = erc20_contract.nonces(owner)
    other = Account.from_key(OTHER_SIGNER_KEY)
    v, r, s = sign_permit(
        erc20_contract, other, owner, spender, value, nonce, deadline
    )
    with boa.reverts():
        erc20_contract.permit(owner, spender, value, deadline, v, r, s)


# --- balance / allowance reverts ---


def test_transfer_exceeds_balance_reverts(erc20_contract, bob, alice):
    with boa.env.prank(bob):
        erc20_contract.mint(value=10**18)
    with boa.reverts(compiler="safesub"):
        with boa.env.prank(bob):
            erc20_contract.transfer(alice, 2 * 10**18)


def test_burn_exceeds_balance_reverts(erc20_contract, bob):
    with boa.env.prank(bob):
        erc20_contract.mint(value=10**18)
    with boa.reverts(compiler="safesub"):
        with boa.env.prank(bob):
            erc20_contract.burn(2 * 10**18)
