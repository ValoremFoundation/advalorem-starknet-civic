#!/usr/bin/env python3
"""
AdValorem Starknet Delegator Solicitation Generator (#2)
========================================================
Reads data/top_overpaying_delegators.csv produced by the 6-hour indexer
and generates personalized X DM, Discord DM, and Manyreach Email outreach
copy for the highest-ROI idle-STRK and overpaying delegators.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate personalized Starknet delegator outreach")
    parser.add_argument("--csv", default="/mnt/mev-dumps/searchernet-starknet/validator/data/top_overpaying_delegators.csv")
    parser.add_argument("--out", default="/mnt/mev-dumps/searchernet-starknet/validator/data/outreach_queue.csv")
    parser.add_argument("--limit", type=int, default=50)
    args = parser.parse_args()

    src = Path(args.csv)
    if not src.exists():
        raise SystemExit(f"Input CSV not found: {src}")

    rows = []
    with src.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            staked = float(r.get("staked_strk") or 0)
            idle = float(r.get("idle_strk") or 0)
            if staked + idle < 1000:
                continue
            rows.append((staked + idle, r))

    rows.sort(key=lambda x: x[0], reverse=True)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with out_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["wallet_address", "stark_domain", "staked_strk", "idle_strk", "x_or_discord_dm", "email_subject", "email_body", "referral_url"])
        for _, r in rows[: args.limit]:
            addr = r["wallet_address"]
            handle = r["stark_domain"] or (addr[:8] + "…" + addr[-4:])
            staked = float(r.get("staked_strk") or 0)
            idle = float(r.get("idle_strk") or 0)
            ref = r["referral_url"]

            if idle >= 10000:
                dm = (
                    f"Hey {handle} — noticed ~{int(idle):,} unstaked STRK sitting idle on Starknet. "
                    f"AdValorem runs a 2.00% commission validator (100% epoch uptime, 175k STRK self-stake) "
                    f"with First 50 Delegator +10% referral points. Self-custodial, unstake anytime: {ref}"
                )
                subj = f"{int(idle):,} idle STRK earning 0% — 2.00% Starknet validator option"
            else:
                dm = (
                    f"Hey {handle} — saw you're staking ~{int(staked):,} STRK on Starknet. "
                    f"If you're paying 5%–10% validator commission, switching to AdValorem (2.00% fee, "
                    f"100% epoch uptime) raises your net yield + unlocks First 50 Delegator points: {ref}"
                )
                subj = f"Cut your Starknet staking fee to 2.00% ({handle})"

            body = (
                f"Hi {handle},\n\n"
                f"{dm}\n\n"
                f"Live validator leaderboard & Switch & Save calculator:\n"
                f"https://starknet.advalorem.io/ops/#validator\n\n"
                f"— AdValorem Starknet Validator (0x039f301e…ff54e)"
            )
            w.writerow([addr, r["stark_domain"], round(staked, 2), round(idle, 2), dm, subj, body, ref])

    print(f"[Outreach] Generated {min(len(rows), args.limit)} personalized outreach drafts -> {out_path}")


if __name__ == "__main__":
    main()
