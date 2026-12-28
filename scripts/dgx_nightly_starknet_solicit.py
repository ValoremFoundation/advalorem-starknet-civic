#!/usr/bin/env python3
"""
AdValorem Nightly Starknet Delegator Solicitation & X-Post Automation (DGX Spark)
=================================================================================
Runs nightly via cron on DGX Spark:
  1. Fetches live targets from https://starknet.advalorem.io/trade/leaderboard.json
  2. Enriches delegators & validators with Starknet ID (.stark, X, Discord, GitHub)
     and public web/email lookup hooks for Manyreach/EMS outreach.
  3. Deduplicates against sent_solicitations.json (30-day cooldown).
  4. Sends/queues email outreach via Manyreach/EMS (if MANYREACH_API_KEY + email present)
     and logs Discord/X targets to nightly_outreach_actions.csv.
  5. Drafts a ready-to-post nightly X thread/post (`nightly_x_post_YYYY-MM-DD.txt`)
     summarizing who was contacted about overpaying for STRK delegation.

Signed as AdValoremYo (never @valkofficial). Zero external dependencies.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

LEADERBOARD_URL = os.environ.get("AV_LEADERBOARD_URL", "https://starknet.advalorem.io/trade/leaderboard.json")
MANYREACH_API_KEY = os.environ.get("MANYREACH_API_KEY", "")
MANYREACH_CAMPAIGN_ID = os.environ.get("MANYREACH_CAMPAIGN_ID", "")
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")


def http_get_json(url: str, timeout: int = 12) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "AdValoremYo-DGX-Solicitor/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def resolve_starknet_id_bundle(addr_hex: str) -> dict[str, str]:
    out = {"stark_domain": "", "twitter_x": "", "discord": "", "github": "", "email": ""}
    try:
        addr_int = int(addr_hex, 16)
        dom_res = http_get_json(f"https://api.starknet.id/addr_to_domain?addr={addr_int}", timeout=5)
        dom = str(dom_res.get("domain") or "").strip()
        if not dom:
            return out
        out["stark_domain"] = dom
        data_res = http_get_json(f"https://api.starknet.id/domain_to_data?domain={dom}", timeout=5)
        for k, dst in (("twitter", "twitter_x"), ("discord", "discord"), ("github", "github")):
            v = data_res.get(k) or ""
            if isinstance(v, (int, str)) and str(v).strip():
                out[dst] = str(v).strip()
        for item in data_res.get("verifier_data", []) if isinstance(data_res.get("verifier_data"), list) else []:
            field = str(item.get("field", "")).lower()
            val = str(item.get("data", "")).strip()
            if field == "twitter" and val:
                out["twitter_x"] = val
            elif field == "discord" and val:
                out["discord"] = val
            elif field == "github" and val:
                out["github"] = val
        # If GitHub handle exists, check public GitHub profile for public email
        if out["github"] and not out["email"]:
            try:
                gh = http_get_json(f"https://api.github.com/users/{out['github']}", timeout=5)
                em = str(gh.get("email") or "").strip()
                if em and EMAIL_RE.match(em):
                    out["email"] = em
            except Exception:
                pass
    except Exception:
        pass
    return out


def send_manyreach_ems(email: str, name: str, custom_msg: str, ref_url: str, dry_run: bool) -> str:
    if not email:
        return "no_email"
    if dry_run or not MANYREACH_API_KEY or not MANYREACH_CAMPAIGN_ID:
        return "queued_for_ems"
    payload = json.dumps({
        "campaign_id": MANYREACH_CAMPAIGN_ID,
        "email": email,
        "first_name": name,
        "custom_fields": {"pitch": custom_msg, "ref_url": ref_url},
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.manyreach.com/api/v2/prospects",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {MANYREACH_API_KEY}",
            "User-Agent": "AdValoremYo-DGX-Solicitor/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return f"ems_sent_{resp.status}"
    except Exception as e:
        return f"ems_err:{e}"


def main() -> None:
    parser = argparse.ArgumentParser(description="DGX Spark Nightly Starknet Delegator Solicitation")
    parser.add_argument("--work-dir", default=str(Path.home() / "advalorem-starknet-outreach"))
    parser.add_argument("--max-targets", type=int, default=40, help="Max targets to process per night")
    parser.add_argument("--dry-run", action="store_true", help="Do not send live EMS requests; draft & log only")
    args = parser.parse_args()

    work_dir = Path(args.work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    ledger_path = work_dir / "sent_solicitations.json"
    today = dt.date.today().isoformat()

    ledger: dict[str, Any] = {}
    if ledger_path.exists():
        try:
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
        except Exception:
            ledger = {}

    lb = http_get_json(LEADERBOARD_URL, timeout=15)
    delegators = lb.get("delegators", [])
    now = int(time.time())
    cooldown_sec = 30 * 86400

    processed = []
    total_overpay_strk = 0.0
    total_idle_strk = 0.0

    for d in delegators:
        if len(processed) >= args.max_targets:
            break
        addr = d.get("address", "")
        if not addr:
            continue
        prev = ledger.get(addr)
        if prev and (now - int(prev.get("ts", 0))) < cooldown_sec:
            continue

        soc = resolve_starknet_id_bundle(addr)
        handle = soc["stark_domain"] or d.get("name") or (addr[:8] + "…" + addr[-4:])
        staked = float(d.get("staked_strk") or 0)
        idle = float(d.get("idle_strk") or 0)
        overpay = float(d.get("overpay_strk_yr") or 0)
        ref_url = d.get("ref_url") or f"https://starknet.advalorem.io/trade/?ref={handle}"

        if idle >= 10000:
            pitch = (
                f"Hey {handle} — noticed ~{int(idle):,} unstaked STRK sitting idle on Starknet. "
                f"AdValorem runs a 2.00% commission validator (100% epoch uptime, 175k STRK self-stake) "
                f"with First 50 Delegators (+10% referral points). Self-custodial, unstake anytime: {ref_url}"
            )
        else:
            pitch = (
                f"Hey {handle} — saw you're delegating ~{int(staked):,} STRK on Starknet and overpaying "
                f"~{overpay:,.1f} STRK/yr vs AdValorem's 2.00% validator (100% uptime). "
                f"Switch & Save + First 50 Delegator points: {ref_url}"
            )

        ems_status = send_manyreach_ems(soc["email"], handle, pitch, ref_url, dry_run=args.dry_run)
        rec = {
            "wallet_address": addr,
            "handle": handle,
            "stark_domain": soc["stark_domain"],
            "twitter_x": soc["twitter_x"],
            "discord": soc["discord"],
            "github": soc["github"],
            "email": soc["email"],
            "staked_strk": staked,
            "idle_strk": idle,
            "overpay_strk_yr": overpay,
            "ems_status": ems_status,
            "pitch": pitch,
            "ref_url": ref_url,
            "ts": now,
        }
        ledger[addr] = rec
        processed.append(rec)
        total_overpay_strk += overpay
        total_idle_strk += idle

    ledger_path.write_text(json.dumps(ledger, indent=2), encoding="utf-8")

    actions_csv = work_dir / f"nightly_outreach_{today}.csv"
    with actions_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["wallet_address", "handle", "stark_domain", "twitter_x", "discord", "github", "email", "staked_strk", "idle_strk", "overpay_strk_yr", "ems_status", "pitch", "ref_url"])
        for p in processed:
            w.writerow([p["wallet_address"], p["handle"], p["stark_domain"], p["twitter_x"], p["discord"], p["github"], p["email"], p["staked_strk"], p["idle_strk"], p["overpay_strk_yr"], p["ems_status"], p["pitch"], p["ref_url"]])

    # Draft nightly X post (signed as AdValoremYo, never @valkofficial)
    top_handles = [p["handle"] for p in processed[:5]]
    x_post = (
        f"Starknet Staking Audit ({today}) by AdValoremYo:\n\n"
        f"Overnight we audited & reached out to {len(processed)} Starknet delegators holding "
        f"{int(total_idle_strk):,} idle STRK and overpaying ~{int(total_overpay_strk):,} STRK/yr in validator fees.\n\n"
        f"Top flagged wallets: {', '.join(top_handles)}\n\n"
        f"Check if your wallet is overpaying on our live 2.00% validator leaderboard (100% uptime, First 50 Delegator points):\n"
        f"https://starknet.advalorem.io/ops/#validator"
    )
    x_post_path = work_dir / f"nightly_x_post_{today}.txt"
    x_post_path.write_text(x_post + "\n", encoding="utf-8")

    print(f"[DGX Nightly] Processed {len(processed)} targets -> {actions_csv}")
    print(f"[DGX Nightly] Drafted X post -> {x_post_path}")
    print("--- NIGHTLY X POST DRAFT ---")
    print(x_post)


if __name__ == "__main__":
    main()
