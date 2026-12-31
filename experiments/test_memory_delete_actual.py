"""Tests for pinned project-scoped deletion using actual Sentinel and disposable SQLite."""
import hashlib
import secrets
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from hippocampus_smoke import connect
from sentinel_smoke import Sentinel, PROJECTS
from memory_delete import delete_memory
from omega_recovery import Runtime

class DeleteActualTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'fixture.db'
        self.tokens = {p: secrets.token_hex(32) for p in PROJECTS}
        self.creds = {p: hashlib.sha256(t.encode()).digest() for p,t in self.tokens.items()}
        self.rt = Runtime(self.path, self.creds)
        self.source = self.rt.execute('omega', self.tokens['omega'], 'remember', 'synthetic basil note')['task']
        with closing(connect(self.path)) as db, db:
            db.execute('INSERT INTO memory VALUES(?,?,?)', ('muse',self.source,'synthetic basil MUSE'))
            db.execute('INSERT INTO memory VALUES(?,?,?)', ('academy',self.source,'synthetic basil Academy'))
    def matches(self,p):
        return self.rt.execute(p,self.tokens[p],'recall','basil')['result']['matches']
    def test_real_authorization_denies_wrong_token(self):
        with closing(connect(self.path)) as db:
            sentinel=Sentinel(db,self.creds)
            for p,t in [('omega',self.tokens['muse']),('muse',self.tokens['omega']),('omega',None),('omega','bad'),('unknown',self.tokens['omega'])]:
                with self.subTest(p=p), self.assertRaises(PermissionError):
                    delete_memory(db,sentinel,p,t,self.source)
        self.assertEqual(len(self.matches('omega')),1)
        self.assertEqual(len(self.matches('muse')),1)
        self.assertEqual(len(self.matches('academy')),1)
    def test_invalid_ids_do_not_change_data(self):
        with closing(connect(self.path)) as db:
            sentinel=Sentinel(db,self.creds)
            for val in ['',None,1,'x'*24,'a'*23,'A'*24,"a' OR 1=1 --"]:
                with self.subTest(val=val), self.assertRaises(ValueError):
                    delete_memory(db,sentinel,'omega',self.tokens['omega'],val)
        self.assertEqual(len(self.matches('omega')),1)
    def test_scope_and_persistence_and_repeat(self):
        with closing(connect(self.path)) as db:
            sentinel=Sentinel(db,self.creds)
            with db:
                self.assertEqual(delete_memory(db,sentinel,'omega',self.tokens['omega'],self.source),{'deleted':True})
        self.rt=Runtime(self.path,self.creds)
        self.assertEqual(self.matches('omega'),[])
        self.assertEqual(self.matches('muse'),[(self.source,'synthetic basil MUSE')])
        self.assertEqual(self.matches('academy'),[(self.source,'synthetic basil Academy')])
        with closing(connect(self.path)) as db:
            sentinel=Sentinel(db,self.creds)
            with db:
                self.assertEqual(delete_memory(db,sentinel,'omega',self.tokens['omega'],self.source),{'deleted':False})
    def test_caller_transaction_rolls_back_memory_and_events(self):
        task=secrets.token_hex(12)
        with closing(connect(self.path)) as db:
            sentinel=Sentinel(db,self.creds)
            with self.assertRaises(RuntimeError):
                with db:
                    db.execute('INSERT INTO events VALUES(?,?,?)',('omega',task,'started:HIPPOCAMPUS'))
                    self.assertTrue(delete_memory(db,sentinel,'omega',self.tokens['omega'],self.source)['deleted'])
                    raise RuntimeError('synthetic failure')
            self.assertFalse(any(e[0]==task for e in sentinel.events('omega',self.tokens['omega'])))
        self.assertEqual(self.matches('omega'),[(self.source,'synthetic basil note')])
    def test_durable_caller_transaction_commit(self):
        task=secrets.token_hex(12)
        with closing(connect(self.path)) as db:
            sentinel=Sentinel(db,self.creds)
            with db:
                db.execute('INSERT INTO events VALUES(?,?,?)',('omega',task,'started:HIPPOCAMPUS'))
                self.assertTrue(delete_memory(db,sentinel,'omega',self.tokens['omega'],self.source)['deleted'])
                db.execute('INSERT INTO events VALUES(?,?,?)',('omega',task,'completed:HIPPOCAMPUS'))
        self.rt=Runtime(self.path,self.creds)
        self.assertEqual(self.matches('omega'),[])
        with closing(connect(self.path)) as db:
            sentinel=Sentinel(db,self.creds)
            self.assertEqual([e for e in sentinel.events('omega',self.tokens['omega']) if e[0]==task],[(task,'started:HIPPOCAMPUS'),(task,'completed:HIPPOCAMPUS')])
if __name__=='__main__': unittest.main(verbosity=2)
