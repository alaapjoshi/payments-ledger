import os, tempfile, threading, unittest
from ledger import Ledger, InsufficientFunds

def mk(path=":memory:"):
    l = Ledger(path); l.open("bank", allow_negative=True); l.open("a"); l.open("b")
    l.transfer("fund", "bank", "a", 1000); return l

class T(unittest.TestCase):
    def test_idempotent_retry(self):
        l = mk(); self.assertEqual(l.transfer("k1","a","b",300), "applied")
        self.assertEqual(l.transfer("k1","a","b",300), "replayed")
        self.assertEqual((l.balance("a"), l.balance("b")), (700, 300))
    def test_key_reuse_with_different_amount_rejected(self):
        l = mk(); l.transfer("k1","a","b",300)
        with self.assertRaises(ValueError): l.transfer("k1","a","b",301)
    def test_overdraft_rejected_and_nothing_written(self):
        l = mk()
        with self.assertRaises(InsufficientFunds): l.transfer("k2","a","b",5000)
        self.assertEqual(l.balance("a"), 1000); self.assertTrue(l.reconcile())
    def test_concurrent_spend_cannot_overdraw(self):
        f = os.path.join(tempfile.mkdtemp(), "l.db"); mk(f); res = []
        def go(i):
            l = Ledger(f); l.db.execute("PRAGMA busy_timeout=5000")
            try: res.append(l.transfer(f"c{i}","a","b",600))
            except InsufficientFunds: res.append("denied")
        ts = [threading.Thread(target=go, args=(i,)) for i in range(5)]
        [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(sorted(res), ["applied"] + ["denied"]*4)
        self.assertTrue(Ledger(f).reconcile())
if __name__ == "__main__": unittest.main()
