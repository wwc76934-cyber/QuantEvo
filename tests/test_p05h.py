"""Offline regression checks, using no credentials, historical workspace or API."""
import unittest
from quantevo.p05h.metrics import render,validate
from quantevo.p05h.controller import budget,dispatch
from quantevo.p05h.speed import unpack
from quantevo.p05g.grounding import verify_report_grounding_v3


class Grounding(unittest.TestCase):
    def setUp(self):
        self.r={'exp1':{'statistics':{'mean_rank_ic':.05206,'nw_t10':8.4349},'data_snapshot_sha256':'demo'},
                'exp2':{'backtest':{'fee_2x_ann_excess':-.0324},'data_snapshot_sha256':'demo'}}

    def test_number_context(self):
        line='- Backtest #1 (`exp2`): biweekly Top-50 on v1, 0x/1x/2x fee stress.'
        old=verify_report_grounding_v3(line,None,{'exp2':{'metrics':{'excess_2x':-.0324}}})
        self.assertTrue(any('wrote=1' in e for e in old['report_errors']),old)
        self.assertFalse(validate(line,self.r))
        for neg in ['−','-']:
            self.assertFalse(validate('exp2 excess_2x = '+neg+'3.24%',self.r))
        self.assertFalse(validate('exp1 Rank IC 为 0.05206，nw_t10=8.4349；exp2 excess_2x is -324bps',self.r))

    def test_table_and_strict_failures(self):
        table='| ID | excess_2x |\n| --- | --- |\n| exp2 | −3.24% |'
        self.assertFalse(validate(table,self.r))
        for s in [table.replace('−',''), 'exp99', 'exp1 excess_2x = -3.24%',
                  'exp2 excess_2x = -3.24', 'exp2 excess_2x = 3.24%',
                  'exp1 mean_ic=.05206 nw_t10=7.1', 'exp1 mean_ic=0.05206%']:
            self.assertTrue(validate(s,self.r),s)
        with self.assertRaises(KeyError):render('{{exp2.fake}}',self.r,{'exp2':'abc'})
        with self.assertRaises(KeyError):render('{{exp9.mean_ic}}',self.r,{})

    def test_typed(self):
        out,refs,err=render('exp2 excess_2x={{exp2.fee_2x_ann_excess}}',self.r,{'exp2':'abc'})
        self.assertFalse(err)
        self.assertIn('-3.2400%',out)
        self.assertEqual(refs[0]['source_code_hash'],'abc')
        self.assertEqual(refs[0]['signed_value'],-.0324)
        self.assertEqual(refs[0]['metric_name'],'excess_2x')

    def test_typed_number_cannot_be_rebound_to_prior_subject(self):
        line='exp1 mean_ic={{exp1.mean_ic}}, portfolio excess_2x={{exp2.excess_2x}}'
        hashes={'exp1':'a','exp2':'b'}
        self.assertTrue(render(line,self.r,hashes,frozen_v1=True)[2])
        self.assertFalse(render(line,self.r,hashes)[2])
        self.assertTrue(render(line+' exp2 excess_2x=3.24%',self.r,hashes)[2])


class Controller(unittest.TestCase):
    def test_gate(self):
        s=dict(tools=[],calls=8,limit=24,remaining_cny=1.2,model_wait_s=90,cny=.3,mechanism=True,max_seconds=1200)
        self.assertTrue(budget(s,20)['allow_eval'])
        self.assertFalse(budget(s,1100)['allow_eval'])
        self.assertFalse(budget(dict(s,remaining_cny=.22),20)['allow_eval'])
        self.assertFalse(budget(dict(s,calls=21),20)['allow_eval'])
        self.assertFalse(budget(dict(s,selected={'selected_code_hash':'x'}),20)['allow_eval'])
        self.assertIn('error',dispatch(None,s,{},dict(code='unregistered'),None,10)[0])

    def test_safe_worker(self):
        with self.assertRaisesRegex(ValueError,'KeyError at factor.py line 3') as err:
            unpack(1,b'','{"kind":"KeyError","line":3,"message":"sensitive"}',0,None)
        self.assertNotIn('sensitive',str(err.exception))
        with self.assertRaisesRegex(ValueError,'field missing absent') as err:
            unpack(1,b'','{"kind":"KeyError","line":1,"message":"sensitive"}',0,None,b'return d["missing"]')
        self.assertNotIn('sensitive',str(err.exception))
        with self.assertRaises(ValueError) as err:
            unpack(1,b'','{"kind":"KeyError","line":1}',0,None,b'return d["123456.SH"]')
        self.assertNotIn('123456',str(err.exception))
        with self.assertRaises(ValueError):unpack(0,b'', '',42,None)


class Lifecycle(unittest.TestCase):
    def test_retrieval_and_repair_are_isolated(self):
        from pathlib import Path
        from unittest.mock import patch
        from quantevo.p05h.controller import project
        import tempfile,json
        def tool(i):
            return dict(experiment=i,code='b'*64,source='a'*64,role='main',
                        status='ok',seconds=63,name='eval',reuse=False,eligible=True)
        s=dict(tools=[tool('exp1'),tool('exp2')],arm='B0',delivery=[],limit=24,mechanism=False,
               remaining_cny=1.3,model_wait_s=60,cny=.2,calls=6,max_seconds=1200)
        receipt=dict(statistics={'mean_rank_ic':.01},data_snapshot_sha256='demo')
        with tempfile.TemporaryDirectory() as td, patch('quantevo.p05h.controller.verified',return_value=receipt), patch('quantevo.p05h.repair.verified',return_value=receipt):
            root=Path(td)
            (root/'answers').mkdir()
            msg={'messages':[]}
            summaries=project(root,s,msg,100)
            self.assertEqual([x['id'] for x in summaries],['exp1','exp2'])
            self.assertNotIn('lifecycle',msg['messages'][0]['content'])
            s['delivery']=[dict(call=7,summaries=summaries)]
            (root/'answers/7.json').write_text('{}')
            self.assertFalse(project(root,s,msg,120))
            dispatch(root,s,{},dict(action='get',direction='1',ids=['exp2']),None,125)
            self.assertEqual([x['id'] for x in project(root,s,msg,130)],['exp2'])
            for arm in ['H1','H1R']:
                project(root,dict(s,arm=arm),msg,140)
                packet=json.loads(msg['messages'][-1]['content'].split('): ',1)[1])
                self.assertEqual('comparison' in packet,arm=='H1R')
                self.assertIn('lifecycle',packet)

    def test_frozen_id_cannot_be_replaced(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from quantevo.p05h import digest
        with tempfile.TemporaryDirectory() as td,patch('quantevo.p05h.controller.verified',return_value={}):
            p=Path(td)
            (p/'workspace').mkdir()
            (p/'receipts').mkdir()
            code=p/'workspace/factor.py'
            code.write_bytes(b'newer untested')
            src=p/'receipts/exp1.py'
            src.write_bytes(b'first version')
            s=dict(tools=[dict(eligible=True,experiment='exp1',code=digest(src),name='eval')],max_seconds=1200)
            b=dict(action='select',direction='1',ids=['exp1'],reason='pre-registered')
            self.assertEqual(dispatch(p,s,{},b,None,10)[0],{'frozen':'exp1'})
            self.assertEqual(code.read_bytes(),src.read_bytes())
            self.assertIn('error',dispatch(p,s,{},dict(action='eval',direction='1'),None,11)[0])
            self.assertIn('error',dispatch(p,s,{},b,None,12)[0])


if __name__=='__main__':unittest.main()
