"""Execution provenance and transactional output publication."""
import inspect
import platform
import subprocess
import uuid
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

REPOSITORY = Path(__file__).resolve().parents[1]
PILOT_ARCHIVE = REPOSITORY / 'results' / 'pilot-1'
DEPENDENCIES = ('numpy', 'scipy', 'matplotlib', 'pandas', 'statsmodels', 'patsy')


def validate_output(output):
    output = Path(output).resolve()
    if any(path.name == 'pilot-1' and path.parent.name == 'results'
           for path in (output, *output.parents)):
        raise ValueError('output: results/pilot-1 is immutable; choose a new directory outside the pilot archive')
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError('output: destination must be an empty or new directory; choose a different --output')
    return output


def validate_archive_path(archive, output):
    if archive is None:
        return
    archive, output = Path(archive).resolve(), Path(output).resolve()
    if archive == output or output in archive.parents:
        raise ValueError('compare-archive: archive aliases the output directory; choose an archive outside --output')


@contextmanager
def publish_output(output):
    output = validate_output(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.beei-', dir=output.parent) as temp:
        stage = Path(temp) / 'artifacts'
        stage.mkdir()
        yield stage
        validate_output(output)
        stage.rename(output)


def defaults(function):
    return {name: p.default for name, p in inspect.signature(function).parameters.items()
            if p.default is not inspect.Parameter.empty}


def run_metadata(mode, accept_revision):
    from .ingest import END, ENERGY_KNOWN, CHAIN_LAG, TARIFF_LAG_MONTHS
    from .inference import expanding_predictions, weekly_loss, lag_test
    from .simulation import (COHORTS, SCENARIOS, simulate, BLOCKS_PER_EPOCH,
                             TARGET_BLOCKS_PER_DAY, REFERENCE_HASH_EHS, BASE_PRICE_USD,
                             BASE_SUBSIDY, FEE_BTC_PER_BLOCK, PUE, WORLD_GWH_PER_DAY)
    try:
        commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=REPOSITORY,
                                check=True, capture_output=True, text=True, timeout=5).stdout.strip()
        status = subprocess.run(['git', 'status', '--porcelain'], cwd=REPOSITORY,
                                check=True, capture_output=True, text=True, timeout=5).stdout
        git = {'commit': commit, 'dirty': bool(status)}
    except (OSError, subprocess.SubprocessError):
        git = {'commit': None, 'dirty': None, 'note': 'code version unavailable (outside Git or Git inaccessible)'}
    return {
        'run_id': str(uuid.uuid4()), 'mode': mode, 'accept_revision': accept_revision,
        'started_at_utc': datetime.now(timezone.utc).isoformat(),
        'python': platform.python_version(),
        'dependencies': {name: version(name) for name in DEPENDENCIES}, 'git': git,
        'parameters': {
            'cutoff_utc': END.isoformat(), 'energy_known_from': ENERGY_KNOWN.isoformat(),
            'chain_lag_days': CHAIN_LAG, 'tariff_lag_months': TARIFF_LAG_MONTHS,
            'forecast': defaults(expanding_predictions),
            'bootstrap': defaults(weekly_loss), 'granger': defaults(lag_test),
            'weekly': {'origin': 'Monday UTC close', 'horizon_days': 7, 'price_lookback_days': 29,
                       'protocol_window_days': 7, 'terminal_from_year': 2023},
            'longrun': {'lags': 4, 'adf_level_regression': 'ct', 'adf_difference_regression': 'c',
                        'eg_trend': 'c', 'significance': .05, 'bonferroni_groups': 3,
                        'vecm_rank': 1, 'vecm_deterministic': 'ci'},
            'energy_scenario': {'joules_per_th': 28.2, 'pue': 1.10,
                                'tariff_usd_mwh': 45, 'nonenergy_usd_mwh': 15},
            'recent_scenarios': {'low': [20, 1.05], 'illustrative_2024_asic': [28.2, 1.10],
                                 'high': [35, 1.20]},
            'simulation': {
                'days': defaults(simulate)['days'], 'shock_day': defaults(simulate)['shock_day'],
                'blocks_per_epoch': BLOCKS_PER_EPOCH, 'target_blocks_per_day': TARGET_BLOCKS_PER_DAY,
                'reference_hash_ehs': REFERENCE_HASH_EHS, 'base_price_usd': BASE_PRICE_USD,
                'base_subsidy': BASE_SUBSIDY, 'fee_btc_per_block': FEE_BTC_PER_BLOCK,
                'pue': PUE, 'world_gwh_per_day': WORLD_GWH_PER_DAY,
                'cohorts': [asdict(c) for c in COHORTS], 'scenarios': [asdict(s) for s in SCENARIOS],
                'entry_rate': .015, 'retirement_rate': .008, 'retirement_floor': .55,
                'avoidable_upkeep_usd_per_ehs_day': 8000,
            },
        },
    }
