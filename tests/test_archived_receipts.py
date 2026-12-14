import copy, json, tempfile, unittest
from pathlib import Path
from beei.__main__ import table
from beei.current import RECENT_SOURCES
from beei.ingest import SOURCE
from beei.receipts import compare_with_archive, statistical_digest
from beei.simulation import run_scenarios

ARCHIVE=Path(__file__).resolve().parents[1]/'results'/'pilot-1'

class ArchivedReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.archive=json.loads((ARCHIVE/'statistics.json').read_text())
    def test_simulation_matches_archived_receipts(self):
        sim=run_scenarios()
        result={s:{str(r['day']):r for r in sim if r['scenario']==s and r['day'] in (27,28,195)} for s in dict.fromkeys(r['scenario'] for r in sim)}
        self.assertEqual(result,self.archive['simulation'])
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'simulation.csv'; table(p,sim); self.assertEqual(p.read_bytes(),(ARCHIVE/'simulation.csv').read_bytes())
    def test_archived_statistical_digest_pinned(self):
        self.assertEqual(statistical_digest(self.archive),'7d474611f7fd77b4787a6102f532f21979595d868db466081f963a582b36df53')
        for k in SOURCE: self.assertEqual(self.archive['sources'][k]['sha256'],SOURCE[k][2])
    def test_compare_with_archive(self):
        self.assertEqual(compare_with_archive(self.archive,self.archive),[])
        obj=copy.deepcopy(self.archive); obj['forecasts']['target']['before_2023']['energy_vs_network']['incremental_r2']+=1
        self.assertEqual(compare_with_archive(obj,self.archive),['forecasts.target.before_2023.energy_vs_network.incremental_r2'])
        obj=copy.deepcopy(self.archive); obj['sources']['coin']['sha256']='changed'
        self.assertEqual(compare_with_archive(obj,self.archive),['sources.coin.sha256'])
        obj=copy.deepcopy(self.archive); obj['coverage']['weekly_origins']=200
        self.assertTrue(compare_with_archive(obj,self.archive))
    def test_manifest_exposes_three_historical_snapshots(self):
        self.assertEqual(tuple(SOURCE),('coin','ember','eiaapi')); self.assertEqual(tuple(RECENT_SOURCES),('mempool','blockchain'))
        self.assertTrue(set(SOURCE).isdisjoint(RECENT_SOURCES))
