"""Double-entry ledger with idempotent transfers (payments-style core). SQLite, integer cents."""
import sqlite3

class InsufficientFunds(Exception): pass

class Ledger:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS accounts(id TEXT PRIMARY KEY, allow_negative INT DEFAULT 0);
        CREATE TABLE IF NOT EXISTS transfers(key TEXT PRIMARY KEY, src TEXT, dst TEXT, amount INT CHECK(amount>0));
        CREATE TABLE IF NOT EXISTS entries(id INTEGER PRIMARY KEY, transfer_key TEXT, account TEXT, delta INT);""")

    def open(self, acct, allow_negative=False):
        self.db.execute("INSERT OR IGNORE INTO accounts VALUES(?,?)", (acct, int(allow_negative)))

    def balance(self, acct):
        return self.db.execute("SELECT COALESCE(SUM(delta),0) FROM entries WHERE account=?", (acct,)).fetchone()[0]

    def transfer(self, key, src, dst, amount):
        """Retrying with the same key never double-charges; reusing a key with different args is an error."""
        self.db.execute("BEGIN IMMEDIATE")           # serialize writers so the balance check can't race
        try:
            row = self.db.execute("SELECT src,dst,amount FROM transfers WHERE key=?", (key,)).fetchone()
            if row:
                if row != (src, dst, amount): raise ValueError("idempotency key reused with different request")
                self.db.execute("COMMIT"); return "replayed"
            neg = self.db.execute("SELECT allow_negative FROM accounts WHERE id=?", (src,)).fetchone()
            if neg is None or self.db.execute("SELECT 1 FROM accounts WHERE id=?", (dst,)).fetchone() is None:
                raise KeyError("unknown account")
            if not neg[0] and self.balance(src) < amount: raise InsufficientFunds(src)
            self.db.execute("INSERT INTO transfers VALUES(?,?,?,?)", (key, src, dst, amount))
            self.db.executemany("INSERT INTO entries(transfer_key,account,delta) VALUES(?,?,?)",
                                [(key, src, -amount), (key, dst, amount)])
            self.db.execute("COMMIT"); return "applied"
        except Exception:
            self.db.execute("ROLLBACK"); raise

    def reconcile(self):
        """Invariants: all entries net to zero, and every transfer has exactly two entries."""
        total = self.db.execute("SELECT COALESCE(SUM(delta),0) FROM entries").fetchone()[0]
        bad = self.db.execute("SELECT COUNT(*) FROM transfers t WHERE (SELECT COUNT(*) FROM entries e WHERE e.transfer_key=t.key)!=2").fetchone()[0]
        return total == 0 and bad == 0
