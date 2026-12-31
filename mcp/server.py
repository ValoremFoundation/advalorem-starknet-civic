#!/usr/bin/env python3
"""
AdValorem Starknet Full-Site MCP Server v2.2.0 (stdio JSON-RPC 2.0)
Connects Claude Desktop, ChatGPT, Cursor, Cline, Windsurf, and AgentNet runtimes to 100% of
starknet.advalorem.io: /ops/, /btc/, /perps/, /trade/, /agents/, and /civic/.
Zero external dependencies (Python 3.10+ stdlib only).
"""
import json, sys, urllib.request

MANIFEST_URL = "https://starknet.advalorem.io/agents/manifest.json"
LEADERBOARD_URL = "https://starknet.advalorem.io/trade/leaderboard.json"
RPC_URL = "https://starknet-rpc.publicnode.com"
AVNU_URL = "https://starknet.api.avnu.fi/swap/v2/quotes"
HYPERLIQUID_URL = "https://api.hyperliquid.xyz/info"
LEDGER_URL = "https://starknet.advalorem.io/agents/api/ledger"
OWNER = "0x039f301ea4c44c3fa15c23aa41a49a57ad6f406cd8422b69752f0611c84ff54e"

TOKENS = {
    "STRK": ("0x04718f5a0fc34cc1af16a1cdee98ffb20c31f5cd61d6ab07201858f4287c938d", 18),
    "USDC": ("0x053c91253bc9682c04929ca02ed00b3e423f6710d2ee7e0d5ebb06f3ecf368a8", 6),
    "ETH":  ("0x049d36570d4e46f48e99674bd3fcc84644ddd6b96f7c741b1562b82f9e004dc7", 18),
    "WBTC": ("0x03fe2b97c1fd336e750087d68b9b867997fd64a2661ff3ca5a7c771641e8e7ac", 8),
}

BTC_AND_STRK_POOLS = {
    "validator_address": OWNER,
    "commission_pct": 2.00,
    "uptime_pct": 100.0,
    "self_stake_strk": 200000,
    "pooled_strk": 87153,
    "total_validated_strk": 287153,
    "wallets_supported": [
        "Ready X", "Bramble (PQ)", "Braavos", "Cartridge Controller",
        "OKX Wallet", "Keplr", "MetaMask Snap"
    ],
    "pools": [
        {"asset": "STRK", "pool_contract": "0x03db230b2fa1826e8cedfe02597faeffd9a3af763d2c3b894c38a4fb01480671", "url": "https://starknet.advalorem.io/ops/#start"},
        {"asset": "WBTC", "url": "https://starknet.advalorem.io/btc/"},
        {"asset": "tBTC", "url": "https://starknet.advalorem.io/btc/"},
        {"asset": "LBTC", "url": "https://starknet.advalorem.io/btc/"},
        {"asset": "SolvBTC", "url": "https://starknet.advalorem.io/btc/"},
    ]
}

CIVIC_VAULTS = {
    "v3_class_hash": "0x6fc1c524c9960d391b581675e56d54f57205eabe2c65cd8ef2d7c3723ec75e2",
    "deposit_entrypoint": "deposit(pool_id: felt252, amount: u256) -> token_id: u256",
    "nft_rule": "1 Stakeholder NFT minted 1-to-1 per deposit (SRC5 + ERC-721 + ERC-2981)",
    "strk_pools": {"avSTRK": 1, "avRealEstate": 2, "avCarbon": 3},
    "vaults": [
        {
            "name": "AdValoremCivicVault (STRK v3)",
            "asset": "STRK",
            "cliff_days": 180,
            "fee_bps": 200,
            "royalty_bps": 200,
            "address": "0x06aaa81537184221df25fa0a47a048e3d3c85adbea3346642179e7e8b7f12bb5",
            "voyager": "https://voyager.online/contract/0x06aaa81537184221df25fa0a47a048e3d3c85adbea3346642179e7e8b7f12bb5"
        },
        {
            "name": "avUSTBL (Spiko US T-Bills v2)",
            "asset": "USTBL (0x020ff2f6021ada9edbceaf31b96f9f67b746662a6e6b2bc9d30c0d3e290a71f6)",
            "cliff_days": 30,
            "epoch_cap_bps": 2500,
            "fee_bps": 200,
            "royalty_bps": 200,
            "standards": ["ERC-721", "ERC-2981", "Soulbound Tier 3"],
            "address": "0x02b598ce324fe41535bd42b35d8d7b7a0cba1159fb86c59033569bf22e3ae9ad",
            "voyager": "https://voyager.online/contract/0x02b598ce324fe41535bd42b35d8d7b7a0cba1159fb86c59033569bf22e3ae9ad"
        },
        {
            "name": "avRealEstate (USDC Property Vault v2)",
            "asset": "USDC",
            "cliff_days": 90,
            "epoch_cap_bps": 2000,
            "fee_bps": 200,
            "royalty_bps": 200,
            "standards": ["ERC-721", "ERC-2981", "Soulbound Tier 3"],
            "address": "0x0317e750d7d9af019b4e95e51ae0430ef250c0bb5e5bf31c9870d0ce436dc4ad",
            "voyager": "https://voyager.online/contract/0x0317e750d7d9af019b4e95e51ae0430ef250c0bb5e5bf31c9870d0ce436dc4ad"
        },
        {
            "name": "avCarbon (USDC Green Corridor v2)",
            "asset": "USDC",
            "cliff_days": 180,
            "epoch_cap_bps": 1500,
            "fee_bps": 200,
            "royalty_bps": 200,
            "standards": ["ERC-721", "ERC-2981", "Soulbound Tier 3"],
            "address": "0x0634ad87ebb91780c9528afaf94ad5c12f4080bf070739a6ea565f93d80d3a97",
            "voyager": "https://voyager.online/contract/0x0634ad87ebb91780c9528afaf94ad5c12f4080bf070739a6ea565f93d80d3a97"
        }
    ]
}

FAQS = {
    "ops": [
        {"q": "How does delegating to AdValorem work?", "a": "Connect Ready X, Bramble (PQ), Braavos, Cartridge Controller, OKX, Keplr, or MetaMask Snap and delegate STRK or BTC assets into AdValorem's live Starknet Mainnet pools."},
        {"q": "What is the validator fee?", "a": "Flat 2.00% commission on staking rewards across all five pools (STRK, WBTC, tBTC, LBTC, SolvBTC). You keep 98% of rewards."},
        {"q": "Can I stake with USDC or ETH?", "a": "Yes—use the AVNU Paymaster Swap & Stake flow on /trade/ or /ops/."}
    ],
    "btc": [
        {"q": "Which Bitcoin wrappers are supported?", "a": "WBTC, tBTC, LBTC, and SolvBTC on Starknet Mainnet, all at a flat 2.00% validator commission."}
    ],
    "perps": [
        {"q": "What does /perps/ offer?", "a": "A live Hyperliquid funding-rate scanner sorted by annualized APR plus collateral yield parking on Starknet."}
    ],
    "trade": [
        {"q": "Does /trade/ support gasless swaps?", "a": "Yes—AVNU Paymaster routing is enabled alongside the Switch & Save calculator and +10% referral link generator."}
    ],
    "agents": [
        {"q": "What is AgentNet on Starknet?", "a": "AgentNet lets AI agents discover AdValorem's pools via /agents/manifest.json, auto-compound with scoped Starknet AA session keys (2% fee), settle via x402, and earn AgentNet Reward Points."},
        {"q": "How do I connect Claude, Cursor, or ChatGPT?", "a": "Point your MCP client to mcp/server.py (v2.2.0, 13 tools) from github.com/ValoremFoundation/advalorem-starknet-civic."}
    ],
    "civic": [
        {"q": "How do Civic Endowment Pools work?", "a": "Principal stays intact in AdValorem's Starknet Mainnet pools while recurring yield streams as perpetual Citizen UBI or Universal Basic Compute (x402 AI credits)."},
        {"q": "What are avCIVIC Stakeholder NFTs?", "a": "Portable ERC-721 + ERC-2981 (2% royalty) NFTs minted 1-to-1 per deposit on Starknet Mainnet."}
    ]
}

TOOLS = [
    {
        "name": "get_site_navigation_and_urls",
        "description": "List all 6 live AdValorem Starknet portals (/ops/, /btc/, /perps/, /trade/, /agents/, /civic/), supported wallets (incl. Cartridge Controller), GitHub repo, and Discord.",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "get_advalorem_manifest",
        "description": "Fetch live AdValorem Starknet Mainnet pool addresses, fee rules (2.00%), and agent endpoints from /agents/manifest.json.",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "get_btc_yield_pools",
        "description": "Return all 5 live AdValorem Starknet Mainnet delegation pools (STRK, WBTC, tBTC, LBTC, SolvBTC), 2.00% fee, 100% uptime, and 7 supported wallets.",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "get_validator_leaderboard",
        "description": "Fetch the live 6-hour Starknet Validator & Overpaying/Idle Delegator Intelligence Leaderboard from /trade/leaderboard.json.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "view": {"type": "string", "enum": ["summary", "validators", "delegators"], "default": "summary"},
                "limit": {"type": "integer", "default": 15}
            }
        }
    },
    {
        "name": "get_perps_funding_rates",
        "description": "Fetch live Hyperliquid perpetual funding rates (sorted by annualized APR) powering starknet.advalorem.io/perps/.",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "default": 15}}
        }
    },
    {
        "name": "calculate_switch_and_save",
        "description": "Calculate annual STRK staking reward difference between a given validator commission percentage and a 2.00% commission rate for a specified stake amount.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "staked_strk": {"type": "number", "description": "Amount of STRK staked"},
                "current_commission_pct": {"type": "number", "description": "Current validator commission percentage (e.g. 10 for 10%)"},
                "gross_apr_pct": {"type": "number", "default": 7.2},
                "strk_price_usd": {"type": "number", "default": 0.055}
            },
            "required": ["staked_strk", "current_commission_pct"]
        }
    },
    {
        "name": "get_pool_stake_and_rewards",
        "description": "Check a Starknet wallet's staked STRK and unclaimed rewards in AdValorem's live Mainnet STRK pool (/ops/rpc).",
        "inputSchema": {
            "type": "object",
            "properties": {"wallet_address": {"type": "string", "description": "Starknet 0x wallet address"}},
            "required": ["wallet_address"]
        }
    },
    {
        "name": "get_wallet_token_balances",
        "description": "Read live Starknet Mainnet STRK, USDC, ETH, and WBTC balances for any Starknet wallet via /ops/rpc.",
        "inputSchema": {
            "type": "object",
            "properties": {"wallet_address": {"type": "string", "description": "Starknet 0x wallet address"}},
            "required": ["wallet_address"]
        }
    },
    {
        "name": "get_avnu_zap_quote",
        "description": "Get a live Starknet Mainnet AVNU swap quote (USDC/ETH/WBTC -> STRK) with AdValorem integrator fee attribution and Paymaster support.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "sell_token": {"type": "string", "enum": ["ETH", "USDC", "WBTC"]},
                "amount_wei_hex": {"type": "string", "description": "Hex amount in base units, e.g. 0x5f5e100 for 100 USDC"}
            },
            "required": ["sell_token", "amount_wei_hex"]
        }
    },
    {
        "name": "get_agentnet_reward_ledger",
        "description": "Read verified wallet handshakes and AgentNet reward points from /agents/api/ledger.",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "get_civic_vaults",
        "description": "Return all 4 live Starknet Mainnet AdValoremCivicVault contracts (STRK v3 + avUSTBL, avRealEstate, avCarbon v2) with cliff & royalty specs.",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "get_track_b_corporate_ubi_brief",
        "description": "Return the Track B Corporate Equity / RWA -> Liquidity Pool -> avCIVIC Stakeholder NFT -> Perpetual Citizen UBI & Universal Basic Compute brief.",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "get_faq",
        "description": "Return plain-English FAQs for /ops/, /btc/, /perps/, /trade/, /agents/, /civic/, or all pages.",
        "inputSchema": {
            "type": "object",
            "properties": {"page": {"type": "string", "enum": ["ops", "btc", "perps", "trade", "agents", "civic", "all"], "default": "all"}}
        }
    }
]

def http_json(url, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"User-Agent": "advalorem-mcp/2.2"}
    if data:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))

def call_tool(name, args):
    args = args or {}
    if name == "get_site_navigation_and_urls":
        return {
            "ops": "https://starknet.advalorem.io/ops/",
            "validator_leaderboard": "https://starknet.advalorem.io/ops/#validator",
            "btc": "https://starknet.advalorem.io/btc/",
            "perps": "https://starknet.advalorem.io/perps/",
            "trade": "https://starknet.advalorem.io/trade/",
            "agents": "https://starknet.advalorem.io/agents/",
            "civic": "https://starknet.advalorem.io/civic/",
            "manifest": MANIFEST_URL,
            "leaderboard_json": LEADERBOARD_URL,
            "wallets_supported": BTC_AND_STRK_POOLS["wallets_supported"],
            "avnu_paymaster": True,
            "github": "https://github.com/ValoremFoundation/advalorem-starknet-civic",
            "discord": "https://discord.gg/8AYXu7YTsz",
            "email": "info@advalorem.io"
        }
    if name == "get_advalorem_manifest":
        return http_json(MANIFEST_URL)
    if name == "get_btc_yield_pools":
        return BTC_AND_STRK_POOLS
    if name == "get_validator_leaderboard":
        lb = http_json(LEADERBOARD_URL)
        view = args.get("view", "summary")
        limit = max(1, min(int(args.get("limit", 15)), 100))
        if view == "validators":
            return {"updated_at": lb.get("updated_at"), "validators": lb.get("validators", [])[:limit]}
        if view == "delegators":
            return {"updated_at": lb.get("updated_at"), "delegators": lb.get("delegators", [])[:limit]}
        return {
            "updated_at": lb.get("updated_at"),
            "validator_count": len(lb.get("validators", [])),
            "delegator_count": len(lb.get("delegators", [])),
            "advalorem_commission_pct": 2.0,
            "top_validators": lb.get("validators", [])[:5],
            "top_overpaying_delegators": lb.get("delegators", [])[:5],
        }
    if name == "get_perps_funding_rates":
        limit = max(1, min(int(args.get("limit", 15)), 50))
        meta, ctxs = http_json(HYPERLIQUID_URL, {"type": "metaAndAssetCtxs"})
        rows = []
        for m, c in zip(meta.get("universe", []), ctxs):
            fr = float(c.get("funding", 0.0))
            rows.append({
                "coin": m.get("name"),
                "hourly_funding_pct": round(fr * 100, 6),
                "annualized_apr_pct": round(fr * 24 * 365 * 100, 2),
                "mark_px": float(c.get("markPx", 0.0)),
                "open_interest": float(c.get("openInterest", 0.0)),
            })
        rows.sort(key=lambda x: abs(x["annualized_apr_pct"]), reverse=True)
        return {"source": "Hyperliquid", "portal": "https://starknet.advalorem.io/perps/", "top_funding": rows[:limit]}
    if name == "calculate_switch_and_save":
        staked = float(args["staked_strk"])
        cur_comm = float(args["current_commission_pct"])
        gross_apr = float(args.get("gross_apr_pct", 7.2)) / 100.0
        price = float(args.get("strk_price_usd", 0.055))
        diff = max(0.0, (cur_comm - 2.0) / 100.0)
        extra_strk = staked * gross_apr * diff
        return {
            "staked_strk": staked,
            "current_commission_pct": cur_comm,
            "advalorem_commission_pct": 2.0,
            "extra_strk_per_year": round(extra_strk, 2),
            "extra_usd_per_year": round(extra_strk * price, 2),
            "delegate_url": "https://starknet.advalorem.io/ops/#start"
        }
    if name == "get_pool_stake_and_rewards":
        addr = args["wallet_address"]
        res = http_json(RPC_URL, {
            "jsonrpc": "2.0", "id": 1, "method": "starknet_call",
            "params": [{
                "contract_address": "0x03db230b2fa1826e8cedfe02597faeffd9a3af763d2c3b894c38a4fb01480671",
                "entry_point_selector": "0x2568ae59c943c8367eb5c7690be688385a1100f8ee3d14db8e693dec9aec585",
                "calldata": [addr]
            }, "latest"]
        })
        r = res.get("result", [])
        if len(r) >= 4:
            return {"wallet": addr, "staked_strk": int(r[1], 16) / 1e18, "unclaimed_rewards_strk": int(r[2], 16) / 1e18}
        return res
    if name == "get_wallet_token_balances":
        addr = args["wallet_address"]
        out = {"wallet": addr, "balances": {}}
        for sym, (contract, dec) in TOKENS.items():
            res = http_json(RPC_URL, {
                "jsonrpc": "2.0", "id": 1, "method": "starknet_call",
                "params": [{
                    "contract_address": contract,
                    "entry_point_selector": "0x2e4263afad30923c891518314c3c95dbe830a16874e8abc5777a9a20b54c76e",
                    "calldata": [addr]
                }, "latest"]
            })
            r = res.get("result", [])
            val = (int(r[0], 16) + (int(r[1], 16) << 128)) / (10 ** dec) if len(r) >= 2 else 0.0
            out["balances"][sym] = val
        return out
    if name == "get_avnu_zap_quote":
        sell = TOKENS[args["sell_token"]][0]
        buy = TOKENS["STRK"][0]
        q = f"{AVNU_URL}?sellTokenAddress={sell}&buyTokenAddress={buy}&sellAmount={args['amount_wei_hex']}&integratorFees=0x14&integratorFeeRecipient={OWNER}"
        return http_json(q)
    if name == "get_agentnet_reward_ledger":
        return http_json(LEDGER_URL)
    if name == "get_civic_vaults":
        return CIVIC_VAULTS
    if name == "get_track_b_corporate_ubi_brief":
        return {
            "program": "AdValorem Hero Civic Stack — Track B (Corporate Equity / RWA Citizen UBI & Universal Basic Compute)",
            "model": "Lock STRK/BTC or RWA reserves in a Starknet vault -> mint 1-to-1 portable ERC-721 avCIVIC Stakeholder NFTs -> stream 98% of recurring yield as perpetual Citizen UBI or Universal Basic Compute (AgentNet x402 AI credits).",
            "live_v3_contract": "0x06aaa81537184221df25fa0a47a048e3d3c85adbea3346642179e7e8b7f12bb5",
            "economics": {"user_yield_pct": 98.0, "protocol_fee_pct": 2.0, "erc2981_royalty_pct": 2.0, "cliff_protection": "30-180d IPO cliff + 15-25% epoch cap"},
            "live_urls": {"civic": "https://starknet.advalorem.io/civic/", "ops": "https://starknet.advalorem.io/ops/", "agents": "https://starknet.advalorem.io/agents/", "github": "https://github.com/ValoremFoundation/advalorem-starknet-civic"},
            "onboarding_contact": "info@advalorem.io"
        }
    if name == "get_faq":
        page = args.get("page", "all")
        return FAQS if page == "all" else {page: FAQS.get(page, [])}
    raise ValueError(f"Unknown tool: {name}")

if __name__ == "__main__":
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        rid = req.get("id")
        method = req.get("method")
        try:
            if method == "initialize":
                res = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "advalorem-starknet-mcp", "version": "2.2.0"}}
            elif method == "tools/list":
                res = {"tools": TOOLS}
            elif method == "tools/call":
                out = call_tool(req["params"]["name"], req["params"].get("arguments", {}))
                res = {"content": [{"type": "text", "text": json.dumps(out, indent=2)}]}
            else:
                res = {}
            if rid is not None:
                sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": rid, "result": res}) + "\n")
                sys.stdout.flush()
        except Exception as e:
            if rid is not None:
                sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": rid, "error": {"code": -32000, "message": str(e)}}) + "\n")
                sys.stdout.flush()
