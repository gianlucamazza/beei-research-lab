"""Deterministic, invented observations. Never vendor data or research evidence."""
import csv
import hashlib
import json
import math
import random
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

from beei.ingest import SOURCE
from beei.current import RECENT_SOURCES


def write_sources(root, *, current=True):
    root.mkdir(parents=True, exist_ok=True)
    gen = random.Random(217)
    price, hashrate = 5.0, 17.0
    day = date(2013, 1, 1)
    with (root / 'coin').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['time', 'PriceUSD', 'HashRate', 'IssTotNtv', 'FeeTotNtv', 'SplyCur', 'BlkCnt'])
        while day <= date(2026, 5, 23):
            price += .0005 + gen.gauss(0, .018)
            hashrate += .0005 + gen.gauss(0, .005)
            writer.writerow([day, math.exp(price), math.exp(hashrate),
                             450 + gen.random() * 20, 10 + gen.random() * 5,
                             19_000_000, 144 + gen.randrange(-5, 6)])
            day += timedelta(days=1)
    with (root / 'ember').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Area', 'Year', 'Electricity source', 'Generation (TWh)'])
        for year in range(2010, 2026):
            writer.writerow(['World', year, 'Demand', 25000 + 400 * (year - 2010)])
    rates = [{'period': f'{y}-{m:02}', 'stateid': 'US', 'sectorid': 'IND',
              'price': str(5 + .01 * (y - 2012) + .1 * math.sin(m)),
              'price-units': 'cents per kilowatt-hour'}
             for y in range(2012, 2027) for m in range(1, 13)]
    (root / 'eiaapi').write_text(json.dumps({'response': {'data': rates, 'total': len(rates)}}))
    if current:
        times = [int(datetime(2026, 12, 12, tzinfo=timezone.utc).timestamp()) - i * 86400
                 for i in range(30)]
        (root / 'mempool').write_text(json.dumps({'hashrates': [
            {'timestamp': t, 'avgHashrate': 1e21} for t in times]}))
        (root / 'blockchain').write_text(json.dumps({'period': 'day', 'unit': 'Hash Rate TH/s',
            'values': [{'x': t, 'y': 1e9} for t in times]}))


@contextmanager
def reference_hashes(root):
    """Use fixture hashes as the expected test vintage; no runtime validation bypass."""
    historical = {k: (u, terms, hashlib.sha256((root / k).read_bytes()).hexdigest())
                  for k, (u, terms, _) in SOURCE.items()}
    current = {k: (u, hashlib.sha256((root / k).read_bytes()).hexdigest())
               for k, (u, _) in RECENT_SOURCES.items() if (root / k).exists()}
    with patch.dict(SOURCE, historical), patch.dict(RECENT_SOURCES, current):
        yield
