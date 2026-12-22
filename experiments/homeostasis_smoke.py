"""Synthetic recovery drill; no production data or credentials."""
import sqlite3
import tempfile
from pathlib import Path
from contextlib import closing
from hippocampus_smoke import connect, recall


def main():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        with closing(connect(root / 'live.db')) as live:
            live.executemany('INSERT INTO memory VALUES(?,?,?)', [('omega','fixture:a','decision alpha'),('muse','fixture:b','decision beta')])
            live.commit()
            with closing(sqlite3.connect(root / 'snapshot.db')) as snapshot:
                live.backup(snapshot)
            live.execute('DELETE FROM memory WHERE project=?', ('omega',))
            live.commit()
            assert recall(live,'omega','decision') == []
        with closing(sqlite3.connect(root / 'snapshot.db')) as snapshot:
            with closing(sqlite3.connect(root / 'restored.db')) as restored:
                snapshot.backup(restored)
        with closing(connect(root / 'restored.db')) as restored:
            assert restored.execute('PRAGMA integrity_check').fetchone() == ('ok',)
            assert recall(restored,'omega','decision') == [('fixture:a','decision alpha')]
            assert recall(restored,'muse','decision') == [('fixture:b','decision beta')]
            assert recall(restored,'academy','decision') == []
        print('PASS: 5 recovery assertions; SQLite', sqlite3.sqlite_version)


if __name__ == '__main__':
    main()
