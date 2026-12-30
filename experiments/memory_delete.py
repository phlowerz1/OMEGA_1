"""Project-scoped deletion primitive; caller must authorize before use."""
import re


def delete_memory(db, sentinel, project, token, source):
    sentinel.authorize(project, token)
    if not isinstance(source, str) or not re.fullmatch(r'[0-9a-f]{24}', source):
        raise ValueError('Invalid memory ID')
    # Caller owns the transaction, including its task events.
    cursor = db.execute('DELETE FROM memory WHERE project=? AND source=?', (project, source))
    return {'deleted': cursor.rowcount > 0}
