#!/usr/bin/env python3
"""
AdValorem Starknet Civic & AgentNet MCP Server (stdio JSON-RPC 2.0)
Compatible with Claude Desktop, ChatGPT MCP clients, and AgentNet runtimes.
Zero external dependencies (Python 3.10+ stdlib only).
"""
import json, sys, urllib.request

MANIFEST_URL = "https://starknet.advalorem.io/agents/manifest.json"
RPC_URL = "https://starknet.advalorem.io/ops/rpc"
AVNU_URL = "https://starknet.advalorem.io/ops/avnu/quotes"
LEDGER_URL = "https://starknet.advalorem.io/agents/api/ledger"
OWNER = "0x039f301ea4c44c3fa15c23aa41a49a57ad6f406cd8422b69752f0611c84ff54e"

TOOLS = [
    {
        "name": "get_advalorem_manifest",
        "description": "Fetch live AdValorem Starknet Mainnet pool addresses, fee rules (2%), and AdValoremCivicVault contract.",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "get_pool_stake_and_rewards",
        "description": "Check a Starknet wallet's staked STRK and unclaimed rewards in AdValorem's live Mainnet STRK pool.",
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
        "description": "Read verified wallet handshakes and AgentNet reward points from the persistent ledger.",
        "inputSchema": {"type": "object", "properties": {}}
    }
]

def http_json(url, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"User-Agent": "advalorem-mcp/1.0"}
    if data:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))

def call_tool(name, args):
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
    if name == "get_avnu_zap_quote":
        sell = "0x053c91253bc9682c04929ca02ed00b3e423f6710d2ee7e0d5ebb06f3ecf368a8" if args["sell_token"] == "USDC" else "0x049d36570d4e46f48e99674bd3fcc84644ddd6b96f7c741b1562b82f9e004dc7"
        buy = "0x04718f5a0fc34cc1af16a1cdee98ffb20c31f5cd61d6ab07201858f4287c938d"
        q = f"{AVNU_URL}?sellTokenAddress={sell}&buyTokenAddress={buy}&sellAmount={args['amount_wei_hex']}&integratorFees=0xc8&integratorFeeRecipient={OWNER}&integratorName=AdValorem"
        return http_json(q)
    if name == "get_agentnet_reward_ledger":
        return http_json(LEDGER_URL)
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
            res = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "advalorem-starknet-mcp", "version": "1.0.0"}}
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
