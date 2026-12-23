# AdValorem Starknet Civic Stack & Autonomous Agent Hub

![Starknet Mainnet](https://img.shields.io/badge/Starknet-Mainnet%20Live-4deac8?style=for-the-badge)
![Post-Quantum Ready](https://img.shields.io/badge/Security-STARK%20%2B%20Bramble%20PQ-8b7cff?style=for-the-badge)
![Commission](https://img.shields.io/badge/Protocol%20Fee-2.00%25-f0c475?style=for-the-badge)
![MCP Ready](https://img.shields.io/badge/AI%20Agents-MCP%20Server%20Included-5aa8ff?style=for-the-badge)

> **Cryptographic Public Finance, Autonomous AI Agent Staking, and Post-Quantum Civic Endowment Vaults on Starknet Mainnet.**

## Live Portals
- **Validator & Multi-Pool Staking (STRK + 4 BTC Pools):** https://starknet.advalorem.io/ops/#validator
- **AgentNet × Starknet Autonomous Hub:** https://starknet.advalorem.io/agents/
- **The Hero Civic Stack (`/civic`, `/nyc`, `/nj`):** https://starknet.advalorem.io/civic/
- **Machine-Readable Agent Manifest:** https://starknet.advalorem.io/agents/manifest.json
- **Discord Community:** https://discord.gg/8AYXu7YTsz

## Live Starknet Mainnet Contracts
| Component | Address / Endpoint |
|---|---|
| **Validator Owner / Fee Recipient (2.00%)** | `0x039f301ea4c44c3fa15c23aa41a49a57ad6f406cd8422b69752f0611c84ff54e` |
| **AdValorem STRK Delegation Pool** | `0x03db230b2fa1826e8cedfe02597faeffd9a3af763d2c3b894c38a4fb01480671` |
| **AdValorem WBTC Pool** | `0x00b09d85b9f4beb7bf4199da1bd89ae220aec5c09684f82ca37270691a3a1df8` |
| **AdValorem tBTC Pool** | `0x066742bb29d1809a6f082df31bb3aa443c83a96f13fd59c6344b5fb1d91fd973` |
| **AdValorem LBTC Pool** | `0x01df18349e992aef28f3915b8810be025777efccd8254b77bbede3133218a045` |
| **AdValorem SolvBTC Pool** | `0x006fe9a33732ceee5aa5e4df62f389fc3cc88ac8ddd47f2453e1ca207bee38bfe` |
| **AdValoremCivicVault (SN_MAIN)** | `0x0000103066c722681928a9202945328bce8ebe69e52dab7fb33235788e7b3859` |

## Architecture
1. **Layer 1 — Civic Pools (`/civic`, `/nyc`, `/nj`):** Permanent, yield-bearing municipal and charitable endowment vaults (starting with **Love of Humanity** accepting live USDC & STRK auto-staked into AdValorem's STRK pool).
2. **Layer 2 — Valorem Vaults (`AdValoremCivicVault`):** Cairo 2.x smart contracts featuring **180-day IPO cliffs**, **50% daily anti-whale caps**, **ERC-721 + ERC-2981 (2.00% royalties)** Stakeholder NFTs, and **Soulbound Milestone Proof NFTs**.
3. **MCP Server for ChatGPT & Claude (`mcp/server.py`):** Zero-dependency JSON-RPC MCP server letting AI agents discover live pools, check wallet stakes/rewards, fetch Avnu 2% swap quotes, and inspect the AgentNet reward ledger.

## Quickstart: Run the MCP Server (Claude Desktop / ChatGPT)
```bash
python3 mcp/server.py
```
Add `mcp/claude_desktop_config.json` to your Claude Desktop or MCP-compatible client to give AI agents direct read & quote access to AdValorem's Starknet Mainnet stack.


### Mainnet v2 RWA Vaults (`ERC-721 + ERC-2981 2% Royalties + Soulbound`)

| Vault | Underlying Asset | Cliff / Epoch Cap | Mainnet Contract Address |
| :--- | :--- | :--- | :--- |
| **v2 Class Hash** | Cairo 2.18 | ERC-721 + ERC-2981 | [`0x4a2fcdbae1e13a3b5f7446f3760b09a5444501618724a35ca23a2d0c9a80186`](https://voyager.online/class/0x04a2fcdbae1e13a3b5f7446f3760b09a5444501618724a35ca23a2d0c9a80186) |
| **`avUSTBL`** | Spiko US T-Bills (`USTBL`) | 30d cliff · 25% cap | [`0x02b598ce324fe41535bd42b35d8d7b7a0cba1159fb86c59033569bf22e3ae9ad`](https://voyager.online/contract/0x02b598ce324fe41535bd42b35d8d7b7a0cba1159fb86c59033569bf22e3ae9ad) |
| **`avRealEstate`** | Mainnet `USDC` | 90d cliff · 20% cap | [`0x0317e750d7d9af019b4e95e51ae0430ef250c0bb5e5bf31c9870d0ce436dc4ad`](https://voyager.online/contract/0x0317e750d7d9af019b4e95e51ae0430ef250c0bb5e5bf31c9870d0ce436dc4ad) |
| **`avCarbon`** | Mainnet `USDC` | 180d cliff · 15% cap | [`0x0634ad87ebb91780c9528afaf94ad5c12f4080bf070739a6ea565f93d80d3a97`](https://voyager.online/contract/0x0634ad87ebb91780c9528afaf94ad5c12f4080bf070739a6ea565f93d80d3a97) |

- **v3 Full-Marketplace ERC-721 + ERC-2981 (2% Royalty) Civic Vault:** [`0x06aaa81537184221df25fa0a47a048e3d3c85adbea3346642179e7e8b7f12bb5`](https://voyager.online/contract/0x06aaa81537184221df25fa0a47a048e3d3c85adbea3346642179e7e8b7f12bb5) (Class: `0x6fc1c524c9960d391b581675e56d54f57205eabe2c65cd8ef2d7c3723ec75e2` · SRC5 + ERC-721Metadata + `Transfer`/`Approval` events for Element, Pyramid, Flex, Unframed, Ready X, Braavos, Voyager)


### MCP Server v2.1.0 (`mcp/server.py` — 9 Live Tools)

Zero-dependency Python 3.10+ stdio MCP server compatible with Claude Desktop, ChatGPT, Qwen, and AgentNet:
1. `get_site_navigation_and_urls`
2. `get_advalorem_manifest`
3. `get_pool_stake_and_rewards`
4. `get_wallet_token_balances`
5. `get_avnu_zap_quote`
6. `get_agentnet_reward_ledger`
7. `get_civic_vaults`
8. `get_track_b_corporate_ubi_brief`
9. `get_faq`

- **Validator Self-Stake:** `175,200 STRK` on Starknet Mainnet (`SN_MAIN`), 5 live pools (`STRK`, `WBTC`, `tBTC`, `LBTC`, `SolvBTC`) at a flat `2.00%` fee.
