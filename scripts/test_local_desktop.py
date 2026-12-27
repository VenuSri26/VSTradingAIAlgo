"""Run in Windows with python scripts/test_local_desktop.py."""
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from local_desktop import backup


class SnapshotTest(unittest.TestCase):
    def test_committed_wal_and_retention(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            db = root / "data" / "test.db"
            db.parent.mkdir()
            copies = root / "backups"
            copies.mkdir()
            unrelated = copies / "other.sqlite3"
            unrelated.touch()
            with closing(sqlite3.connect(db)) as writer:
                writer.execute("PRAGMA journal_mode=WAL")
                writer.execute("CREATE TABLE journal(id INTEGER)")
                writer.execute("INSERT INTO journal VALUES (1)")
                writer.commit()
                writer.execute("INSERT INTO journal VALUES (2)")
                for _ in range(31):
                    latest = backup(db)
            with closing(sqlite3.connect(copies / latest)) as restored:
                self.assertEqual(restored.execute("SELECT * FROM journal").fetchall(), [(1,)])
            self.assertEqual(len(list(copies.glob("journal-*.sqlite3"))), 30)
            self.assertTrue(unrelated.exists())

    def test_invalid_source_cannot_publish(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "data" / "bad.db"
            db.parent.mkdir()
            db.write_bytes(b"invalid SQLite database" * 100)
            with self.assertRaises(sqlite3.DatabaseError):
                backup(db)
            self.assertEqual(list((Path(folder) / "backups").iterdir()), [])


if __name__ == "__main__":
    unittest.main()
