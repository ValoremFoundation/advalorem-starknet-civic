#!/usr/bin/env python3
"""
AdValorem Starknet Full-Site MCP Server v2.0.0 (stdio JSON-RPC 2.0)
Connects Claude Desktop, ChatGPT MCP clients, and AgentNet runtimes to every part of
starknet.advalorem.io: /ops/ (Validator & Pools), /agents/ (AgentNet), and /civic/ (Hero Civic Stack).
Zero external dependencies (Python 3.10+ stdlib only).
"""
import json, sys, urllib.request

MANIFEST_URL = "https://starknet.advalorem.io/agents/manifest.json"
RPC_URL = "https://starknet.advalorem.io/ops/rpc"
AVNU_URL = "https://starknet.advalorem.io/ops/avnu/quotes"
LEDGER_URL = "https://starknet.advalorem.io/agents/api/ledger"
OWNER = "0x039f301ea4c44c3fa15c23aa41a49a57ad6f406cd8422b69752f0611c84ff54e"

TOKENS = {
    "STRK": ("0x04718f5a0fc34cc1af16a1cdee98ffb20c31f5cd61d6ab07201858f4287c938d", 18),
    "USDC": ("0x053c91253bc9682c04929ca02ed00b3e423f6710d2ee7e0d5ebb06f3ecf368a8", 6),
    "ETH":  ("0x049d36570d4e46f48e99674bd3fcc84644ddd6b96f7c741b1562b82f9e004dc7", 18),
    "WBTC": ("0x03fe2b97c1fd336e750087d68b9b867997fd64a2661ff3ca5a7c771641e8e7ac", 8),
}

CIVIC_VAULTS = {
    "v2_class_hash": "0x4a2fcdbae1e13a3b5f7446f3760b09a5444501618724a35ca23a2d0c9a80186",
    "deposit_entrypoint": "deposit(pool_id: felt252, amount: u256) -> token_id: u256",
    "nft_rule": "1 Stakeholder NFT minted 1-to-1 per deposit",
    "strk_pools": {"avSTRK": 1, "avRealEstate": 2, "avCarbon": 3},
    "vaults": [
        {
            "name": "AdValoremCivicVault (STRK v1)",
            "asset": "STRK",
            "cliff_days": 180,
            "fee_bps": 200,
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
        {"q": "How does delegating to AdValorem work?", "a": "Connect Ready X, Bramble, Braavos, OKX, or Keplr and delegate STRK or BTC assets into AdValorem's live Starknet Mainnet pools. Funds stay in Starknet's audited staking contract."},
        {"q": "What is the validator fee?", "a": "Flat 2.00% commission on staking rewards across all five pools (STRK, WBTC, tBTC, LBTC, SolvBTC). You keep 98% of rewards."},
        {"q": "Can I stake with USDC or ETH?", "a": "Yes—use the 1-Click Avnu Swap & Stake Zap on /ops/ to swap ETH or USDC into STRK and delegate in one transaction."}
    ],
    "agents": [
        {"q": "What is AgentNet on Starknet?", "a": "AgentNet lets AI agents discover AdValorem's pools via /agents/manifest.json, auto-compound with session keys (2% fee), and earn verified AgentNet Reward Points."},
        {"q": "How do I connect Claude or ChatGPT?", "a": "Point your MCP client to mcp/server.py from github.com/ValoremFoundation/advalorem-starknet-civic."}
    ],
    "civic": [
        {"q": "How do Civic Endowment Pools work?", "a": "Contributions to Layer 1 Civic Pools stake directly into AdValorem's Starknet Mainnet STRK pool so principal stays intact while yield funds the cause."},
        {"q": "What are avUSTBL, avRealEstate, and avCarbon?", "a": "Live Starknet Mainnet v2 AdValoremCivicVault contracts wrapping US T-Bills, property yield, and carbon yield with portable ERC-721 Stakeholder NFTs, 2% ERC-2981 royalties, and anti-whale cliffs."}
    ]
}

TOOLS = [
    {
        "name": "get_site_navigation_and_urls",
        "description": "List all live AdValorem Starknet portals (/ops/, /agents/, /civic/, /nyc, /nj), GitHub repo, and Discord.",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "get_advalorem_manifest",
        "description": "Fetch live AdValorem Starknet Mainnet pool addresses, fee rules (2%), and agent endpoints from /agents/manifest.json.",
        "inputSchema": {"type": "object", "properties": {}}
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
        "description": "Get a live Starknet Mainnet Avnu swap quote (USDC/ETH -> STRK) with AdValorem's 2.00% integrator fee.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "sell_token": {"type": "string", "enum": ["ETH", "USDC"]},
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
        "description": "Return all 4 live Starknet Mainnet AdValoremCivicVault contracts (STRK v1 + avUSTBL, avRealEstate, avCarbon v2) with cliff & royalty specs.",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "get_track_b_corporate_ubi_brief",
        "description": "Return the Track B Corporate Equity / RWA -> Liquidity Pool -> avCIVIC Stakeholder NFT -> Perpetual Citizen UBI brief for business outreach and AgentNet automations.",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "get_faq",
        "description": "Return plain-English FAQs for /ops/, /agents/, /civic/, or all pages.",
        "inputSchema": {
            "type": "object",
            "properties": {"page": {"type": "string", "enum": ["ops", "agents", "civic", "all"], "default": "all"}}
        }
    }
]

def http_json(url, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"User-Agent": "advalorem-mcp/2.0"}
    if data:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))

def call_tool(name, args):
    if name == "get_site_navigation_and_urls":
        return {
            "ops": "https://starknet.advalorem.io/ops/#validator",
            "agents": "https://starknet.advalorem.io/agents/",
            "civic": "https://starknet.advalorem.io/civic/",
            "nyc": "https://starknet.advalorem.io/nyc",
            "nj": "https://starknet.advalorem.io/nj",
            "manifest": MANIFEST_URL,
            "github": "https://github.com/ValoremFoundation/advalorem-starknet-civic",
            "discord": "https://discord.gg/8AYXu7YTsz"
        }
    if name == "get_advalorem_manifest":
        return http_json(MANIFEST_URL)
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
        q = f"{AVNU_URL}?sellTokenAddress={sell}&buyTokenAddress={buy}&sellAmount={args['amount_wei_hex']}&integratorFees=0xc8&integratorFeeRecipient={OWNER}&integratorName=AdValorem"
        return http_json(q)
    if name == "get_agentnet_reward_ledger":
        return http_json(LEDGER_URL)
    if name == "get_civic_vaults":
        return CIVIC_VAULTS
    if name == "get_track_b_corporate_ubi_brief":
        return {
            "program": "AdValorem Hero Civic Stack — Track B (Corporate Equity / RWA Citizen UBI)",
            "model": "Convert corporate equity or RWA reserves into a time-locked Starknet liquidity pool -> mint 1-to-1 portable ERC-721 avCIVIC Stakeholder NFTs -> stream 98% of recurring yield as perpetual Citizen UBI, scholarships, or local tax offsets without selling principal.",
            "live_v3_contract": "0x06aaa81537184221df25fa0a47a048e3d3c85adbea3346642179e7e8b7f12bb5",
            "economics": {"user_yield_pct": 98.0, "protocol_fee_pct": 2.0, "erc2981_royalty_pct": 2.0, "cliff_protection": "30-180d IPO cliff + 15-25% epoch cap"},
            "live_urls": {"civic": "https://starknet.advalorem.io/civic/", "ops": "https://starknet.advalorem.io/ops/", "agents": "https://starknet.advalorem.io/agents/", "github": "https://github.com/ValoremFoundation/advalorem-starknet-civic"},
            "onboarding_contact": "info@advalorem.io"
        }
    if name == "get_faq":
        page = (args or {}).get("page", "all")
        return FAQS if page == "all" else {page: FAQS.get(page, [])}
    raise ValueError(f"Unknown tool: {name}")

for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    req = json.loads(line)
    rid = req.get("id")
    method = req.get("method")
    try:
        if method == "initialize":
            res = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "advalorem-starknet-mcp", "version": "2.1.0"}}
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
