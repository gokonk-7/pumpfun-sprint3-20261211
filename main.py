"""Pump.fun 6h Paper Sprint bot — "Steady-Climb Sniper" (two tiers).

A deterministic paper-trading bot for make.fun's pumpfun-replay template
(pumpfun-forward-6h, ranked by net_pnl). Python 3.13, standard library only,
driven through the kit SDK shim in vendor/makefun_bot.py.

Round 3 (slug u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3,
deadline 14 Dec 2026 11:30 WIB): the tuned E02 bot from rounds 1-2, carried
over unchanged — this kit ships the identical dev dataset (same manifest,
same events, dataset_sha256 b661ceee26070f1f07eced009b43dda699e1e96d40a6724c7e72273b1e3715a9)
and the same guardrails (10 SOL, min 20 distinct mints, max drawdown 50%),
so the earlier tuning transfers directly; re-verified on this kit below.
The hello/batch/orders/slot protocol terms are the harness contract this
bot implements: state.hello caps, one batch per slot, orders returned.

What the dev window (24h of pump.fun chain data, Nov 2-3 2026) taught us:
  * Textbook momentum loses: the house pilot momentum bot is -9.39 SOL here.
  * Coins spike +33% (median) from create, then retrace -9% within 1 minute;
    buying the dip after the peak is catching a falling knife (median -13%
    5 minutes after a pullback-reclaim).
  * The edge is a STEADY climb on a DEEP pool: a coin >= ~1 min old, real
    reserves >= 10 SOL, price within 5% of its running high, buy-dominated
    flow from >= 4 distinct buyers, no single trade bigger than 8% of the
    pool (whale veto — one dump can crater a thin pool 30%+ in one slot),
    and a 10-trade rise between +1% and +12% — never a vertical one-trade
    spike, which reverses at once. Each of those gates was verified to
    matter: loosening any one of them (younger coins, thinner pools, no
    whale veto, wider rise band) turns the dev result negative.
  * Flat exits win on this tape: sell all at +12%, hard stop -5%, time stop
    ~2 min, stale/flow-reversal exits. A probe-pyramid variant (probe small,
    add on +20%/+40%/+60%, bank at +50%/+100%) was built and backtested and
    REJECTED: adds buy the top of a move whose median max gain is only
    +38%, and the -12% stop then wipes out the probe's gains (-0.06 SOL
    vs +0.05 SOL for the flat version on the same gates).
  * Two tiers: CORE trades (the filter above, 0.101 SOL) make the money;
    BREADTH trades (same steady-climb shape, wider band, pools 5-70 SOL,
    whale veto 15%, TP +12%, 0.013 SOL, max 2 open so they never crowd
    core out of the 5 position slots) exist to clear the
    20-distinct-mint minimum bar on a quiet 6h final window. Breadth was
    tuned 10 Dec (optimizer sweep, 46 variants): each extra breadth coin
    costs ~0.0004 SOL of PnL, so the tier is loosened only as far as the
    bar needs — pool cap 25 -> 70 SOL and whale veto 10% -> 15% are the
    two knobs that actually add coins; younger coins (age < 200 slots),
    wider rise band, looser flow and bigger stakes were all tested and
    REJECTED (PnL collapses: age-150 alone takes full PnL to -0.02 SOL,
    stake 0.021 SOL to -0.04 SOL).

Dev results (local faithful port of the kit's replay engine):
  * Full 24h window: +0.019 SOL, 87 distinct mints, 101 trips, 29 wins,
    max drawdown 0.6% (pre-tuning: +0.033 SOL, 46 mints).
  * 6h slices: +0.037 / -0.011 / -0.009 / -0.002 SOL (24 / 17 / 24 / 25
    mints) — 3 of 4 slices clear the 20-mint bar (pre-tuning: 0 of 4).
    The final window (04:30-10:30 UTC, 14 Dec) is a fresh 6h of chain
    data; slice rates imply ~17-25 mints depending on traffic, so the
    breadth tier's margin matters most exactly here.
    Re-verified on this round's kit 11 Dec: official grade-local (driver
    process) +0.0082 SOL, 87 mints, 101 trips, max drawdown 0.58%,
    guardrails met, L1 regrade reproduced byte for byte (the small delta
    vs +0.0193 is the failed-tx draw: 207 fills, 4 failed).

Deterministic: no clock, no environment, no unseeded randomness; dicts
iterate in insertion order, sets are membership-only.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bot  # noqa: E402

LAMPORTS_PER_SOL = makefun_bot.LAMPORTS_PER_SOL

# ---------------------------------------------------------------- parameters
CORE = dict(
    min_age_slots=300,         # ~1 min survived: younger coins are toxic
    max_age_slots=6000,
    min_real_sol=10.0,         # deep pool: less gap risk, bigger size cap
    max_real_sol=25.0,
    min_runup_bps=800,
    near_high_bps=500,         # entry price within 5% of the running peak
    flow_trades=10,
    min_buy_share_bps=7000,    # >= 70% of flow-window trades are buys
    min_flow_buyers=4,
    max_single_trade_bps=800,  # whale veto: biggest of last 20 trades <= 8% of pool
    steady_min_bps=100,        # 10-trade rise >= +1% ...
    steady_max_bps=1200,       # ... and <= +12% (never a vertical spike)
    steady_trades=10,
    max_creator_dump_lamports=500_000_000,
    cadence_slots=60,
    base_stake_lamports=101_000_000,  # 0.101 SOL, deliberately not round
    min_stake_lamports=12_000_000,
    tp1_bps=1200,              # sell all at +12%
    stop_bps=500,
    max_hold_slots=600,
    stale_slots=150,
    max_open=5,
    buy_slippage_bps=500,
    sell_slippage_bps=1000,
)

BREADTH = dict(
    min_age_slots=200,
    max_age_slots=6000,
    min_real_sol=5.0,
    max_real_sol=70.0,
    min_runup_bps=800,
    near_high_bps=500,
    flow_trades=10,
    min_buy_share_bps=7000,
    min_flow_buyers=4,
    max_single_trade_bps=1500,
    steady_min_bps=100,        # same steady-climb shape, wider band
    steady_max_bps=2000,
    steady_trades=10,
    max_creator_dump_lamports=500_000_000,
    cadence_slots=60,
    base_stake_lamports=13_000_000,   # 0.013 SOL: just over the 0.01 trip bar
    min_stake_lamports=12_000_000,
    tp1_bps=1200,              # sell all at +12% (same as core)
    stop_bps=400,
    max_hold_slots=300,
    stale_slots=45,
    max_open=2,                # breadth never crowds out core (max 5 open total)
    buy_slippage_bps=500,
    sell_slippage_bps=1000,
)

TIERS = {"core": CORE, "breadth": BREADTH}
COOLDOWN_SLOTS = 1200

# ---------------------------------------------------------------- per-coin tape


class Tape:
    """Everything remembered about one mint (bounded, insertion-ordered)."""

    __slots__ = ("mint", "created_slot", "creator", "create_price", "peak",
                 "peak_slot", "trough", "trough_slot", "last_price",
                 "last_trade_slot", "trades", "complete", "cooldown_until",
                 "prices")

    def __init__(self, mint, slot, creator, price):
        self.mint = mint
        self.created_slot = slot
        self.creator = creator
        self.create_price = price
        self.peak = price
        self.peak_slot = slot
        self.trough = price
        self.trough_slot = slot
        self.last_price = price
        self.last_trade_slot = slot
        self.trades = []          # (slot, is_buy, sol_lamports, user) — last 40
        self.prices = []          # (slot, price) — last 16, for rise-shape gates
        self.complete = False
        self.cooldown_until = -1

    def on_trade(self, slot, price, is_buy, sol, user):
        self.last_price = price
        self.last_trade_slot = slot
        if price > self.peak:
            self.peak = price
            self.peak_slot = slot
            self.trough = price
            self.trough_slot = slot
        elif price < self.trough:
            self.trough = price
            self.trough_slot = slot
        self.trades.append((slot, is_buy, sol, user))
        if len(self.trades) > 40:
            del self.trades[: len(self.trades) - 40]
        self.prices.append((slot, price))
        if len(self.prices) > 16:
            del self.prices[: len(self.prices) - 16]

    def flow(self, n):
        """(net flow, buy, sell, distinct buyers, creator net-sold, buys since
        trough) over the last n trades."""
        window = self.trades[-n:] if n < len(self.trades) else self.trades
        buy = sell = 0
        buyers = set()
        creator_sold = creator_bought = 0
        buys_since_trough = 0
        for slot, is_buy, sol, user in window:
            if is_buy:
                buy += sol
                buyers.add(user)
                if user == self.creator:
                    creator_bought += sol
                if slot >= self.trough_slot:
                    buys_since_trough += 1
            else:
                sell += sol
                if user == self.creator:
                    creator_sold += sol
        return (buy - sell, buy, sell, len(buyers),
                creator_sold - creator_bought, buys_since_trough)


# ---------------------------------------------------------------- bot state
tapes = {}          # mint -> Tape (insertion order)
held = {}           # mint -> dict(tier, entry_price, entry_slot)
_next_client = {"c": 0, "b": 0}   # client-id counters per tier (c=core, b=breadth)


def price_of(curve):
    return curve.virtual_quote_reserves / curve.virtual_token_reserves


def entry_ok(mint, tape, curve, slot, G):
    """True when every gate of tier params G passes for this mint."""
    if slot - tape.created_slot < G["min_age_slots"]:
        return False
    if slot - tape.created_slot > G["max_age_slots"]:
        return False
    if slot < tape.cooldown_until:
        return False
    real_sol = curve.real_quote_reserves / LAMPORTS_PER_SOL
    if real_sol < G["min_real_sol"] or real_sol > G["max_real_sol"]:
        return False
    if tape.peak < tape.create_price * (1 + G["min_runup_bps"] / 10_000):
        return False
    if tape.last_price < tape.peak * (1 - G["near_high_bps"] / 10_000):
        return False
    if slot - tape.last_trade_slot > G["cadence_slots"]:
        return False
    window = tape.trades[-G["flow_trades"]:]
    if len(window) < G["flow_trades"]:
        return False
    buys = sum(1 for t in window if t[1])
    if buys * 10_000 // len(window) < G["min_buy_share_bps"]:
        return False
    net, buy, sell, buyers, creator_net_sold, _ = tape.flow(G["flow_trades"])
    if net <= 0 or buyers < G["min_flow_buyers"]:
        return False
    if creator_net_sold >= G["max_creator_dump_lamports"]:
        return False
    recent20 = tape.trades[-20:]
    biggest = max(t[2] for t in recent20) if recent20 else 0
    if biggest * 10_000 > G["max_single_trade_bps"] * curve.real_quote_reserves:
        return False
    if len(tape.prices) >= G["steady_trades"] + 1:
        p_old = tape.prices[-G["steady_trades"] - 1][1]
        rise_bps = int((tape.last_price / p_old - 1) * 10_000)
        if rise_bps < G["steady_min_bps"] or rise_bps > G["steady_max_bps"]:
            return False
    return True


def on_batch(state, batch):
    slot = batch["slot"]
    orders = []
    caps = state.hello["caps"]
    tx = state.tx_fee_lamports()

    # ---- 1. fills: learn entries / exits (fills report 2 slots after decision)
    for f in batch["fills"]:
        if f["status"] != "filled" or f["client_id"].startswith("_"):
            continue
        mint = f["mint"]
        curve = state.curves.get(mint)
        if f["side"] == "buy" and curve is not None and mint not in held:
            tier = "core" if f["client_id"].startswith("c") else "breadth"
            held[mint] = {"tier": tier, "entry_price": price_of(curve),
                          "entry_slot": slot}
        elif f["side"] == "sell" and mint in held:
            if mint not in state.positions:
                del held[mint]
                tape = tapes.get(mint)
                if tape is not None:
                    tape.cooldown_until = slot + COOLDOWN_SLOTS

    # ---- 2. events: update tapes
    event_mints = []
    for e in batch["events"]:
        mint = e["mint"]
        if e["event"] == "CreateEvent":
            if mint not in tapes:
                tapes[mint] = Tape(mint, e["slot"], e["creator"],
                                   int(e["virtual_quote_reserves"])
                                   / int(e["virtual_token_reserves"]))
            event_mints.append(mint)
        elif e["event"] == "TradeEvent":
            tape = tapes.get(mint)
            if tape is None:
                tape = Tape(mint, e["slot"], e["creator"],
                            int(e["virtual_quote_reserves"])
                            / int(e["virtual_token_reserves"]))
                tapes[mint] = tape
            tape.on_trade(e["slot"],
                          int(e["virtual_quote_reserves"])
                          / int(e["virtual_token_reserves"]),
                          bool(e["is_buy"]), int(e["sol_amount"]), e["user"])
            event_mints.append(mint)
        else:  # CompleteEvent
            tape = tapes.get(mint)
            if tape is not None:
                tape.complete = True

    # ---- 3. exits for held positions (decided before entries)
    free = state.free_cash_lamports()
    open_slots = caps["max_open_positions"] - state.committed_position_count()
    pending_sell = set()
    pending_buy = set()
    for p in state.pending.values():
        if p.order["side"] == "sell":
            pending_sell.add(p.order["mint"])
        else:
            pending_buy.add(p.order["mint"])
    for mint in sorted(state.positions):
        curve = state.curves.get(mint)
        if curve is None or curve.complete:
            continue
        if mint in pending_sell:
            continue  # a sell is already in flight; decide again after it lands
        pos = state.positions[mint]
        info = held.get(mint)
        if info is None:
            info = {"tier": "core", "entry_price": price_of(curve),
                    "entry_slot": slot}
            held[mint] = info
        G = TIERS[info["tier"]]
        price = price_of(curve)
        entry = info["entry_price"]
        gain_bps = int((price / entry - 1) * 10_000)
        tape = tapes.get(mint)
        tokens = pos.token_amount
        sell = False
        if gain_bps >= G["tp1_bps"]:
            sell = True
        elif gain_bps <= -G["stop_bps"]:
            sell = True
        elif slot - info["entry_slot"] >= G["max_hold_slots"]:
            sell = True
        elif tape is not None and slot - tape.last_trade_slot >= G["stale_slots"]:
            sell = True
        elif tape is not None and gain_bps < 0:
            net, _, _, _, _, _ = tape.flow(10)
            if net < 0:
                sell = True
        if sell and tokens > 0:
            orders.append({"side": "sell", "mint": mint, "token_amount": tokens,
                           "max_slippage_bps": G["sell_slippage_bps"]})
            free -= tx

    # ---- 4. entries: core pass first, then breadth fills leftover slots
    if open_slots > 0 and len(orders) < caps["max_orders_per_batch"]:
        for tier in ("core", "breadth"):
            G = TIERS[tier]
            # tier slot cap: breadth must never crowd core out of the 5 slots
            prefix = "c" if tier == "core" else "b"
            tier_open = sum(1 for info in held.values() if info["tier"] == tier)
            tier_open += sum(1 for p in state.pending.values()
                             if p.order["side"] == "buy"
                             and p.order["client_id"].startswith(prefix))
            if tier_open >= G["max_open"]:
                continue
            ordered = set()
            for mint in event_mints:
                if open_slots <= 0 or len(orders) >= caps["max_orders_per_batch"]:
                    break
                if mint in ordered or mint in pending_buy:
                    continue
                if mint in state.positions or mint in held:
                    continue
                tape = tapes.get(mint)
                curve = state.curves.get(mint)
                if tape is None or curve is None or curve.complete:
                    continue
                if not entry_ok(mint, tape, curve, slot, G):
                    continue
                # conviction sizing: deeper dip + stronger flow -> bigger (odd-lot) stake
                dip_pct = (tape.peak - tape.trough) / tape.peak
                net, _, _, _, _, _ = tape.flow(G["flow_trades"])
                flow_score = min(1.0, net / (2 * LAMPORTS_PER_SOL))
                conviction = 0.7 + 0.6 * dip_pct + 0.25 * flow_score
                if conviction > 1.4:
                    conviction = 1.4
                stake = int(G["base_stake_lamports"] * conviction
                            // 1_000_000 * 1_000_000)
                amount = min(stake, state.max_buy_lamports(mint))
                if amount < G["min_stake_lamports"]:
                    continue
                if free < amount + tx:
                    continue
                _next_client[prefix] += 1
                orders.append({"side": "buy", "mint": mint, "quote_lamports": amount,
                               "client_id": prefix + str(_next_client[prefix]),
                               "max_slippage_bps": G["buy_slippage_bps"]})
                ordered.add(mint)
                free -= amount + tx
                open_slots -= 1
    return orders


if __name__ == "__main__":
    makefun_bot.run(on_batch)
