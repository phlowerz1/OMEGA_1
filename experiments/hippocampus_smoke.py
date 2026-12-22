"""Synthetic-only SQLite memory baseline; not an authorization service."""
import sqlite3
import tempfile
from pathlib import Path


def connect(path):
    db = sqlite3.connect(path)
    db.execute('PRAGMA secure_delete=ON')
    db.execute('CREATE VIRTUAL TABLE IF NOT EXISTS memory USING fts5(project UNINDEXED, source UNINDEXED, body)')
    db.execute("INSERT INTO memory(memory, rank) VALUES('secure-delete', 1)")
    db.commit()
    return db


def recall(db, project, term):
    return db.execute('SELECT source, body FROM memory WHERE project=? AND memory MATCH ?', (project, '"'+term.replace('"','""')+'"')).fetchall()


def main():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'memory.db'
        db = connect(path)
        db.executemany('INSERT INTO memory VALUES(?,?,?)', [('omega','fixture:a','decision alpha'),('muse','fixture:b','decision beta')])
        db.commit()
        db.close()
        db = connect(path)
        assert recall(db,'omega','decision') == [('fixture:a','decision alpha')]
        assert recall(db,'muse','decision') == [('fixture:b','decision beta')]
        assert recall(db,'academy','decision') == []
        assert recall(db,"omega' OR 1=1 --",'decision') == []
        assert recall(db,'omega','decision" OR beta') == []
        db.execute('DELETE FROM memory WHERE project=?', ('omega',))
        db.commit()
        db.close()
        db = connect(path)
        assert recall(db,'omega','decision') == []
        assert recall(db,'muse','decision') == [('fixture:b','decision beta')]
        db.close()
    print('PASS: 7 assertions; SQLite', sqlite3.sqlite_version)


if __name__ == '__main__':
    main()
