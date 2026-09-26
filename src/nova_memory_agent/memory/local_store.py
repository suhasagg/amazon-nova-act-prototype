import json, sqlite3, math, re
from pathlib import Path
from nova_memory_agent.memory.models import MemoryRecord, MemoryKind

class LocalMemoryStore:
    '''Durable fallback/reference store. Replace with DynamoDB/OpenSearch/pgvector at scale.'''
    def __init__(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute('''CREATE TABLE IF NOT EXISTS memories(id INTEGER PRIMARY KEY, actor TEXT, session TEXT,
          kind TEXT, text TEXT, importance REAL, metadata TEXT, created TEXT)''')
        self.db.commit()
    def put(self, r: MemoryRecord):
        self.db.execute('INSERT INTO memories(actor,session,kind,text,importance,metadata,created) VALUES(?,?,?,?,?,?,?)',
          (r.actor_id,r.session_id,r.kind.value,r.text,r.importance,json.dumps(r.metadata),r.created_at)); self.db.commit()
    @staticmethod
    def _tokens(s): return set(re.findall(r'[a-z0-9_]+', s.lower()))
    def search(self, actor: str, kind: MemoryKind, query: str, top_k=5):
        rows=self.db.execute('SELECT text,importance,metadata,created FROM memories WHERE actor=? AND kind=?',(actor,kind.value)).fetchall()
        q=self._tokens(query); scored=[]
        for text,imp,meta,created in rows:
            t=self._tokens(text); lexical=len(q&t)/max(1,math.sqrt(len(q)*max(1,len(t))))
            scored.append((0.8*lexical+0.2*imp, {'text':text,'importance':imp,'metadata':json.loads(meta),'created_at':created}))
        return [x[1] for x in sorted(scored,key=lambda x:x[0],reverse=True)[:top_k] if x[0]>0.15]
    def recent(self, actor, session, limit=12):
        rows=self.db.execute('SELECT text,metadata,created FROM memories WHERE actor=? AND session=? AND kind=? ORDER BY id DESC LIMIT ?',
          (actor,session,MemoryKind.WORKING.value,limit)).fetchall()
        return [{'text':x[0],'metadata':json.loads(x[1]),'created_at':x[2]} for x in reversed(rows)]
