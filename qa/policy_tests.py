import unittest,os,tempfile,sqlite3
from pathlib import Path
from unittest.mock import patch
import public_policy as p
class PolicyTests(unittest.TestCase):
 def test_bounds(self):
  for bad in [{'stock':True,'quantity':1,'repeat':True},{'stock':-1,'quantity':1,'repeat':True},{'stock':0,'quantity':100001,'repeat':True},{'stock':1,'quantity':1,'repeat':'yes'},{'stock':1,'quantity':1,'repeat':False,'x':'y'}]:
   with self.assertRaises(ValueError):p.validate_case('M01',bad)
  with self.assertRaises(ValueError):p.validate_case('R00',{'stock':1,'quantity':1,'repeat':True})
  self.assertIsNone(p.validate_case('R00',None))
 def test_expected_custom(self):
  for stock,q,repeat,want,remaining in [(0,1,False,'REJECTED',0),(21,22,True,'REJECTED',21),(14,14,True,'CONFIRMED',0),(100000,1,False,'CONFIRMED',99999),(12,-1,True,'REJECTED',12)]:
   case,expected=p.case_and_expected({'stock':stock,'quantity':q,'repeat':repeat});self.assertEqual((expected['reported'],expected['remaining'],expected['calls']),(want,remaining,2 if repeat else 1))
 def test_public_quota(self):
  with tempfile.TemporaryDirectory() as tmp,patch.object(p,'ROOT',Path(tmp)),patch.object(p,'PUBLIC',True),patch.object(p,'LIMIT',2),patch.object(p.time,'time',return_value=1000):
   self.assertTrue(p.reserve());self.assertFalse(p.reserve())
   with sqlite3.connect(Path(tmp)/'run-quota.sqlite') as db:db.execute('update usage set last=0')
   self.assertTrue(p.reserve())
   with sqlite3.connect(Path(tmp)/'run-quota.sqlite') as db:db.execute('update usage set last=0')
   self.assertFalse(p.reserve())
if __name__=='__main__':unittest.main()
