"""Local synthetic authorization and durable event experiment; not a network service."""
import hashlib
import secrets
import sqlite3
import tempfile
from pathlib import Path
from contextlib import closing

PROJECTS = ('omega', 'muse', 'academy')

class Sentinel:
    def __init__(self, db, credentials):
        self.db = db
        self.credentials = dict(credentials)
        db.execute('CREATE TABLE IF NOT EXISTS events(project TEXT NOT NULL, task TEXT NOT NULL, state TEXT NOT NULL, PRIMARY KEY(project, task, state))')
        db.commit()

    def authorize(self, project, token):
        if project not in PROJECTS or project not in self.credentials or not isinstance(token, str):
            raise PermissionError('denied')
        if not secrets.compare_digest(self.credentials[project], hashlib.sha256(token.encode()).digest()):
            raise PermissionError('denied')

    def record(self, project, token, task, state):
        self.authorize(project, token)
        with self.db:
            self.db.execute('INSERT INTO events VALUES(?,?,?)', (project, task, state))

    def events(self, project, token):
        self.authorize(project, token)
        return self.db.execute('SELECT task,state FROM events WHERE project=? ORDER BY rowid', (project,)).fetchall()


def main():
    tokens = {p: secrets.token_hex(32) for p in PROJECTS}
    credentials = {p: hashlib.sha256(t.encode()).digest() for p,t in tokens.items()}
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'events.db'
        with closing(sqlite3.connect(path)) as db:
            s = Sentinel(db, credentials)
            s.record('omega', tokens['omega'], 'fixture:1', 'completed')
            for project, token in [('muse', tokens['omega']), ('omega', 'invalid'), ('unknown', tokens['omega']), ('omega', None)]:
                for operation in (lambda: s.events(project, token), lambda: s.record(project, token, 'bad', 'completed')):
                    try:
                        operation()
                    except PermissionError:
                        pass
                    else:
                        raise AssertionError('unauthorized operation')
        with closing(sqlite3.connect(path)) as db:
            s = Sentinel(db, credentials)
            assert s.events('omega', tokens['omega']) == [('fixture:1', 'completed')]
            assert s.events('muse', tokens['muse']) == []
            assert s.events('academy', tokens['academy']) == []
        print('PASS: 8 denied operations and 3 persistence/isolation assertions')

if __name__ == '__main__':
    main()
