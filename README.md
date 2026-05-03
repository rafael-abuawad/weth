<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="vyper-logo-dark.png">
    <img src="vyper-logo.png" width="140" alt="Vyper logo">
  </picture>
</p>

---

# Permit WETH (Vyper)

Gas-oriented WETH-style wrapper in Vyper: send **native ETH** onchain to mint ERC-20 balance 1:1, burn to unwrap back to the holder’s address, plus **EIP-2612** `permit` and **EIP-5267** `eip712Domain` via [snekmate](https://github.com/pcaversaccio/snekmate) (`eip712_domain_separator`, `ecdsa`). The contract implements standard **[ERC-20](https://eips.ethereum.org/EIPS/eip-20)** and ERC-20 metadata interfaces, **IERC20Permit**, and **IERC5267**. Unwrap uses `raw_call` in `_burn` to deliver native ETH to the owner; see NatSpec in [`src/erc20.vy`](src/erc20.vy) for details. The EIP-712 signing domain is fixed at construction as **`weth-permit`** / **`1`**.

## Contracts

| Path | Description |
|------|-------------|
| [`src/erc20.vy`](src/erc20.vy) | Main implementation: IERC20, IERC20Detailed, IERC20Permit, IERC5267; payable `mint` and receive (`__default__`); `burn` / `burnForm`; `transfer` / `approve` / `transferFrom`; `permit`, `nonces`, `DOMAIN_SEPARATOR`; metadata **Permit WETH** / **pWETH**, **18** decimals |
| [`script/deploy.py`](script/deploy.py) | Deploy entry (`erc20.deploy()`) |
| [`moccasin.toml`](moccasin.toml) | Moccasin project config (snekmate dependency, networks) |
| [`tests/conftest.py`](tests/conftest.py), [`tests/test_erc20.py`](tests/test_erc20.py) | Titanoboa test fixtures and suite |

**Standards:** [EIP-20](https://eips.ethereum.org/EIPS/eip-20), [EIP-2612](https://eips.ethereum.org/EIPS/eip-2612), [EIP-5267](https://eips.ethereum.org/EIPS/eip-5267), [EIP-712](https://eips.ethereum.org/EIPS/eip-712).

## Dependencies

- [Python](https://www.python.org/) **≥ 3.11** (see [`pyproject.toml`](pyproject.toml))
- [Vyper](https://docs.vyperlang.org/) **~= 0.4.3** (see contract pragma in [`src/erc20.vy`](src/erc20.vy))
- [Moccasin](https://github.com/Cyfrin/moccasin) (compile, test, deploy)
- [snekmate](https://github.com/pcaversaccio/snekmate) (declared in [`moccasin.toml`](moccasin.toml))
- [Titanoboa](https://github.com/vyperlang/titanoboa) (test backend via Moccasin)

## Install

```bash
pip install moccasin
mox install
```

If you use [uv](https://github.com/astral-sh/uv) with the repo lockfile:

```bash
uv sync
mox install
```

## Build

```bash
mox compile
```

Artifacts are written under `out/`.

## Test

```bash
mox test
```

With Vyper line coverage (see [`.coveragerc`](.coveragerc)):

```bash
mox test --coverage
```

## Deploy

```bash
mox run deploy
```

For a live network, use a `[networks.*]` section in [`moccasin.toml`](moccasin.toml) and run:

```bash
mox run deploy --network <network-name> --account <keystore>
```

## Behavior summary

- **Deposit / mint:** call payable `mint()` or send ETH with empty calldata (`__default__`); credits `msg.sender` and increases `totalSupply`.
- **Unwrap:** `burn(amount)` from the holder; `burnForm(owner, amount)` after allowance to the caller; native ETH is sent to the burned-from address; reverts if the ETH transfer fails.
- **ERC-20:** `transfer`, `approve`, `transferFrom` with usual semantics.
- **Permit:** EIP-2612-style `permit` with `nonces` and `DOMAIN_SEPARATOR` / exported `eip712Domain()`.

## Reference

- [EIP-20: Token Standard](https://eips.ethereum.org/EIPS/eip-20)
- [EIP-2612: Permit Extension for EIP-20 Signed Approvals](https://eips.ethereum.org/EIPS/eip-2612)
- [EIP-5267: EIP-712 Domain Separator Specification](https://eips.ethereum.org/EIPS/eip-5267)
- [EIP-712: Typed structured data hashing and signing](https://eips.ethereum.org/EIPS/eip-712)
- [Vyper documentation](https://docs.vyperlang.org/)
- [Moccasin documentation](https://cyfrin.github.io/moccasin)
- [Titanoboa documentation](https://titanoboa.readthedocs.io/)

---

*This is an unaudited reference implementation for educational and development purposes. It is not production-ready software. Use at your own risk. The authors accept no liability for losses or damages arising from its use or deployment. The contract is licensed under the GNU Affero General Public License v3.0 only.*
