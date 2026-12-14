import csv, hashlib, io, json, math, random, socket, tempfile, unittest, urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from beei.__main__ import download, run, run_recent
from beei.ingest import SOURCE
from beei.current import RECENT_SOURCES
from beei.receipts import statistical_digest, compare_with_archive
from synthetic import reference_hashes

class OfflineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.base=Path(cls.tmp.name); cls.root=cls.base/'inputs'; cls.root.mkdir()
        rng=random.Random(713); d=date(2010,7,18); end=date(2026,5,23); price=20.; rate=1000000.
        with (cls.root/'coin').open('w',newline='') as f:
            w=csv.writer(f); w.writerow(['time','PriceUSD','HashRate','IssTotNtv','FeeTotNtv','SplyCur','BlkCnt'])
            i=0
            while d<=end:
                price*=math.exp(.001+rng.gauss(0,.025)); rate*=math.exp(.0008+rng.gauss(0,.012))
                w.writerow([d.isoformat(),price,rate,500+30*math.sin(i/90),10+rng.random()*4,10000000+i*500,140+rng.random()*8])
                d+=timedelta(days=1); i+=1
        with (cls.root/'ember').open('w',newline='') as f:
            w=csv.writer(f); w.writerow(['Area','Electricity source','Year','Generation (TWh)'])
            for y in range(2010,2026): w.writerow(['World','Demand',y,20000+(y-2010)*500])
        data=[{'period':f'{y}-{m:02d}','stateid':'US','sectorid':'IND','price':str(6+(y-2010)*.03+m*.01),'price-units':'cents per kilowatt-hour'} for y in range(2010,2027) for m in range(1,13)]
        (cls.root/'eiaapi').write_text(json.dumps({'response':{'data':data}}))
        cls.out=cls.base/'out'
        cls.blockers=[patch('socket.socket.connect',side_effect=AssertionError('network access attempted')),patch('socket.create_connection',side_effect=AssertionError('network access attempted')),patch('socket.getaddrinfo',side_effect=AssertionError('network access attempted')),patch('urllib.request.urlopen',side_effect=AssertionError('network access attempted'))]
        for p in cls.blockers: p.start()
        try:
            with reference_hashes(cls.root), patch('beei.current.recent',side_effect=AssertionError('recent called')): cls.result=run(cls.root,cls.out)
            cls.original=(cls.out/'statistics.json').read_bytes()
        finally:
            for p in reversed(cls.blockers): p.stop()
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def setUp(self):
        for name in ('socket.socket.connect','socket.create_connection','socket.getaddrinfo','urllib.request.urlopen'):
            p=patch(name,side_effect=AssertionError('network access attempted')); p.start(); self.addCleanup(p.stop)
    def test_historical_run_without_mobile_sources(self):
        s=self.original.decode(); report=(self.out/'results.md').read_text()
        self.assertIsNone(self.result['recent']); self.assertEqual(set(self.result['sources']),set(SOURCE))
        self.assertFalse(self.result['vintage']['recent_mobile_sources_used'])
        archive=json.loads((Path(__file__).resolve().parents[1]/'results/pilot-1/statistics.json').read_text())
        self.assertTrue(compare_with_archive(self.result,archive))
        for name in ('mempool','blockchain'): self.assertNotIn(name,s); self.assertNotIn(name,report)
    def test_download_historical_only(self):
        class Response(io.BytesIO):
            pass
        for include in (False,True):
            urls=[]
            payloads={v[0]:(self.root/k).read_bytes() for k,v in SOURCE.items()}
            # Invented chart payloads; the download test verifies bytes and requested URLs.
            payloads.update({v[0]:b'synthetic chart' for v in RECENT_SOURCES.values()})
            def fetch(req,timeout):
                urls.append(req.full_url)
                return Response(payloads[req.full_url])
            current={k:(u,hashlib.sha256(payloads[u]).hexdigest()) for k,(u,_) in RECENT_SOURCES.items()}
            with tempfile.TemporaryDirectory() as tmp, reference_hashes(self.root), patch.dict(RECENT_SOURCES,current), patch('urllib.request.urlopen',side_effect=fetch):
                download(Path(tmp),include_recent=include)
            expected=[v[0] for v in SOURCE.values()]+([v[0] for v in RECENT_SOURCES.values()] if include else [])
            self.assertEqual(urls,expected)
    def test_statistics_independent_of_mobile_files(self):
        for name in RECENT_SOURCES: (self.root/name).write_text('poison')
        archive=self.base/'comparison.json'
        archive.write_bytes(self.original)
        with reference_hashes(self.root):
            result=run(self.root,self.base/'second',compare_archive=archive)
        self.assertEqual(compare_with_archive(self.result,result),[])
        self.assertEqual(self.result['sources'],result['sources'])
        self.assertNotEqual(self.result['run']['run_id'],result['run']['run_id'])
    def test_recent_calibration_marked_separate_vintage(self):
        def entries(end):
            return [int(datetime.combine(end-timedelta(days=i),datetime.min.time(),timezone.utc).timestamp()) for i in range(45)]
        (self.root/'mempool').write_text(json.dumps({'hashrates':[{'timestamp':t,'avgHashrate':5e20+i*1e18} for i,t in enumerate(entries(date(2026,12,12)))]}))
        (self.root/'blockchain').write_text(json.dumps({'period':'day','unit':'Hash Rate TH/s','values':[{'x':t,'y':5e8+i*1e6} for i,t in enumerate(entries(date(2026,12,8)))]}))
        with reference_hashes(self.root):
            run_recent(self.root,self.base/'calibration')
        obj=json.loads((self.base/'calibration'/'recent_calibration.json').read_text()); historical=json.loads((self.out/'statistics.json').read_text())
        self.assertEqual(obj['vintage']['id'],'recent-calibration'); self.assertEqual(obj['vintage']['separate_from'],'pilot-1-historical')
        self.assertIsNone(historical['recent']); self.assertEqual(statistical_digest(historical),statistical_digest(self.result))
