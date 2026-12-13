"""Illustrative deterministic mining model, not a fitted model or price forecast.

The time step for cohort entry/retirement is a day. Blocks are a continuous
expectation; a substep splits each day at any 2016-block retarget boundary.
This approximates Bitcoin's 2015 timestamp intervals and omits stochastic
arrivals, compact target rounding and timestamp manipulation.
"""
from dataclasses import dataclass

BLOCKS_PER_EPOCH = 2016
TARGET_BLOCKS_PER_DAY = 144
TARGET_EPOCH_DAYS = BLOCKS_PER_EPOCH / TARGET_BLOCKS_PER_DAY
REFERENCE_HASH_EHS = 550.0
BASE_PRICE_USD = 100_000.0
BASE_SUBSIDY = 3.125
FEE_BTC_PER_BLOCK = 0.15
PUE = 1.08
WORLD_GWH_PER_DAY = 30_856_000 / 366  # illustrative 2024 leap-year denominator


@dataclass(frozen=True)
class Cohort:
    starting_share: float
    capacity_multiple: float
    joules_per_th: float
    usd_per_mwh: float
    hurdle_usd_per_ehs_day: float


COHORTS = (
    Cohort(0.40, 1.60, 21, 25, 82_000),
    Cohort(0.35, 1.40, 27, 55, 62_000),
    Cohort(0.25, 1.20, 34, 80, 36_000),
)


@dataclass(frozen=True)
class Shock:
    name: str = "baseline"
    price_factor: float = 1.0
    tariff_factor: float = 1.0
    physical_fraction: float = 1.0
    efficiency_factor: float = 1.0  # multiplier on J/TH, not on hashrate
    world_demand_factor: float = 1.0
    capacity_multiple: float | None = None  # common cap on each starting share
    halving_offsets: tuple = ()


def simulate(shock=Shock(), *, days=196, shock_day=28):
    """Return one row per day; scenario drivers become active at shock_day.

    Merchants dispatch if expected revenue covers avoidable electricity cost.
    Entry needs electricity plus an illustrative full-cost hurdle; retirement
    occurs more slowly when revenue fails electricity plus avoidable upkeep.
    Installation decisions use the latest difficulty and apply next day.
    No liquidation, financing feedback, fees response or endogenous price.
    """
    if days < 1 or shock_day < 0:
        raise ValueError("days must be positive and shock_day nonnegative")
    if min(shock.price_factor, shock.tariff_factor, shock.efficiency_factor,
           shock.world_demand_factor) <= 0 or not 0 <= shock.physical_fraction <= 1:
        raise ValueError("invalid scenario factor")
    if shock.capacity_multiple is not None and shock.capacity_multiple <= 0:
        raise ValueError("capacity_multiple must be positive")

    installed = [c.starting_share for c in COHORTS]
    difficulty = 1.0
    epoch_blocks, epoch_time, cumulative_blocks = 0.0, 0.0, 0.0
    rows = []
    neutral = Shock()

    for day in range(days):
        driver = shock if day >= shock_day else neutral
        price = BASE_PRICE_USD * driver.price_factor
        halves = sum(day >= shock_day + offset for offset in driver.halving_offsets)
        subsidy = BASE_SUBSIDY / 2**halves
        reward_usd = (subsidy + FEE_BTC_PER_BLOCK) * price
        mwh_per_ehs_day = [24 * c.joules_per_th * PUE * driver.efficiency_factor
                           for c in COHORTS]
        electricity_cost = [mwh * c.usd_per_mwh * driver.tariff_factor
                            for mwh, c in zip(mwh_per_ehs_day, COHORTS)]
        ceilings = [c.starting_share * min(c.capacity_multiple, driver.capacity_multiple)
                    if driver.capacity_multiple is not None
                    else c.starting_share * c.capacity_multiple for c in COHORTS]
        installed = [min(s, ceiling) for s, ceiling in zip(installed, ceilings)]

        def revenue_per_ehs_day(d):
            return TARGET_BLOCKS_PER_DAY * reward_usd / (REFERENCE_HASH_EHS * d)

        time_left = 1.0
        daily_blocks, daily_hash, gwh, power_cost_usd = 0.0, 0.0, 0.0, 0.0
        retargets = 0
        while time_left > 1e-12:
            rev = revenue_per_ehs_day(difficulty)
            active = [s * driver.physical_fraction if rev >= cost else 0.0
                      for s, cost in zip(installed, electricity_cost)]
            ratio = sum(active)
            block_rate = TARGET_BLOCKS_PER_DAY * ratio / difficulty
            to_boundary = ((BLOCKS_PER_EPOCH - epoch_blocks) / block_rate
                           if block_rate > 0 else float("inf"))
            step = min(time_left, to_boundary)
            produced = block_rate * step
            daily_blocks += produced
            daily_hash += ratio * step
            gwh += REFERENCE_HASH_EHS * step * sum(
                s * mwh for s, mwh in zip(active, mwh_per_ehs_day)) / 1000
            power_cost_usd += REFERENCE_HASH_EHS * step * sum(
                s * cost for s, cost in zip(active, electricity_cost))
            epoch_time += step
            epoch_blocks += produced
            time_left -= step
            if to_boundary <= step + 1e-12:
                # Consensus clamps the target-timespan multiplier to 1/4…4.
                difficulty *= TARGET_EPOCH_DAYS / min(
                    max(epoch_time, TARGET_EPOCH_DAYS / 4), TARGET_EPOCH_DAYS * 4)
                epoch_blocks, epoch_time = 0.0, 0.0
                retargets += 1

        cumulative_blocks += daily_blocks
        revenue = daily_blocks * reward_usd
        rows.append({
            "scenario": shock.name, "day": day, "price_usd": price,
            "difficulty_ratio": difficulty, "hashrate_ratio": daily_hash,
            "installed_ratio": sum(installed), "electricity_gwh_day": gwh,
            "energy_share_pct": 100 * gwh / (WORLD_GWH_PER_DAY * driver.world_demand_factor),
            "blocks": daily_blocks, "cumulative_blocks": cumulative_blocks,
            "retargets": retargets, "subsidy_btc": subsidy,
            "revenue_usd_day": revenue, "power_cost_usd_day": power_cost_usd,
            "operating_beei": revenue / power_cost_usd if power_cost_usd else None,
        })
        rev = revenue_per_ehs_day(difficulty)
        for i, c in enumerate(COHORTS):
            if rev > electricity_cost[i] + c.hurdle_usd_per_ehs_day:
                installed[i] += 0.015 * (ceilings[i] - installed[i])
            elif rev < electricity_cost[i] + 8_000:
                # Some equipment is mothballed rather than scrapped; avoids
                # equating current dispatch with installed capacity.
                floor = 0.55 * min(c.starting_share, ceilings[i])
                installed[i] += 0.008 * (floor - installed[i])
    return rows


SCENARIOS = (
    Shock(),
    Shock("price_crash", price_factor=0.55),
    Shock("price_rally", price_factor=1.6),
    Shock("power_cost_double", tariff_factor=2.0),
    Shock("cheap_power", tariff_factor=0.55),
    Shock("hash_shock", physical_fraction=0.65),
    Shock("asic_efficiency", efficiency_factor=0.70),
    # Deliberately accelerated stress test, not a mainnet calendar prediction.
    Shock("two_halvings", halving_offsets=(0, 84)),
    Shock("world_supply", world_demand_factor=1.20),
    Shock("saturation", price_factor=1.6, capacity_multiple=1.05),
)


def run_scenarios(*, days=196, shock_day=28):
    """Run a deterministic suite; compare 'saturation' with 'price_rally'."""
    return [r for s in SCENARIOS for r in simulate(s, days=days, shock_day=shock_day)]
