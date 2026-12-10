import sys, unittest, json, datetime as dt
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import sync
SEEDS={s['id']:s for s in json.loads((sync.ROOT/'scripts/seed.json').read_text())}
NOW=sync.parse_at('2026-12-10T08:00:00Z')
def entry(id,year,deadline,abstract=None,zone='AoE',comment=''):
    t={'deadline':deadline,'comment':comment}
    if abstract:t['abstract_deadline']=abstract
    return {'title':SEEDS[id]['name'],'confs':[{'year':year,'timezone':zone,'link':'https://example.org/cfp','timeline':[t]}]}
class SyncTests(unittest.TestCase):
    def test_aoe(self):self.assertEqual(sync.iso(sync.stamp('2027-01-04 23:59:59','AoE')),'2027-01-05T11:59:59Z')
    def test_pt_dst(self):self.assertEqual(sync.iso(sync.stamp('2027-07-01 23:59:59','PT')),'2027-07-02T06:59:59Z')
    def test_invalid(self):self.assertIsNone(sync.stamp('TBD','AoE'));self.assertIsNone(sync.stamp('2027-02-30','AoE'));self.assertIsNone(sync.stamp('2027-01-01','invalid'))
    def test_published(self):
        r=sync.select(SEEDS['neurips'],[entry('neurips',2027,'2027-05-12 23:59:59','2027-05-10 23:59:59')],NOW)
        self.assertEqual((r['status'],r['full'],r['abstract']),('published','2027-05-12','2027-05-10'))
    def test_tbd_remains_estimate(self):self.assertEqual(sync.select(SEEDS['neurips'],[entry('neurips',2027,'TBD')],NOW)['status'],'estimate')
    def test_skip_workshop(self):self.assertEqual(sync.select(SEEDS['neurips'],[entry('neurips',2027,'2027-04-01',comment='workshop')],NOW)['status'],'estimate')
    def test_rollover(self):
        r=sync.select(SEEDS['acl'],[],sync.parse_at('2027-08-01T00:00:00Z'));self.assertEqual((r['year'],r['status'],r['full']),(2028,'estimate','2028-01-04'))
    def test_seed_preserved_on_gap(self):self.assertEqual(sync.select(SEEDS['acl'],[entry('acl',2027,'TBD')],NOW)['status'],'official')
    def test_prior_snapshot_retained(self):
        r=sync.select(SEEDS['neurips'],[entry('neurips',2027,'2027-05-12')],NOW);self.assertEqual(sync.select(SEEDS['neurips'],[],NOW,r)['full'],'2027-05-12')
    def test_date_change(self):
        r=sync.select(SEEDS['neurips'],[entry('neurips',2027,'2027-05-12')],NOW);self.assertEqual(sync.select(SEEDS['neurips'],[entry('neurips',2027,'2027-05-14')],NOW,r)['full'],'2027-05-14')
    def test_official_requires_matching_dates(self):
        seed=SEEDS['sigir']
        official=sync.select(seed,[entry('sigir',2027,'2027-01-21','2027-01-14')],NOW)
        changed=sync.select(seed,[entry('sigir',2027,'2027-01-22','2027-01-14')],NOW,official)
        self.assertEqual((official['status'],official['url']),('official',seed['url']))
        self.assertEqual((changed['status'],changed['full']),('published','2027-01-22'))
    def test_github_fallback_paths(self):
        sources={f'{sync.RAW}/{path}':entry(id,2027,'2027-08-01') for id,path in sync.RAW_PATHS.items()}
        self.assertEqual(sync.RAW_PATHS['kdd'],'DB/sigkdd.yml')
        self.assertEqual(sync.RAW_PATHS['neurips'],'AI/nips.yml')
        with patch.object(sync,'fetch',side_effect=lambda url:sources.get(url,[])):
            records,source=sync.load_records(list(SEEDS.values()))
        self.assertEqual((len(records),source),(13,sync.RAW))
    def test_kdd_round(self):
        r=sync.select(SEEDS['kdd'],[entry('kdd',2027,'2026-08-01',comment='First cycle'),entry('kdd',2027,'2027-01-25',comment='Second cycle')],NOW);self.assertEqual(r['full'],'2027-01-25')
    def test_abstract_after_full_rejected(self):self.assertEqual(sync.select(SEEDS['neurips'],[entry('neurips',2027,'2027-05-12','2027-05-13')],NOW)['status'],'estimate')
if __name__=='__main__':unittest.main()
