from nova_memory_agent.memory.local_store import LocalMemoryStore
from nova_memory_agent.memory.models import MemoryRecord,MemoryKind

def test_memory_is_actor_scoped(tmp_path):
 s=LocalMemoryStore(str(tmp_path/'m.db')); s.put(MemoryRecord('a',MemoryKind.SEMANTIC,'likes distributed systems')); s.put(MemoryRecord('b',MemoryKind.SEMANTIC,'likes painting'))
 assert s.search('a',MemoryKind.SEMANTIC,'distributed')[0]['text']=='likes distributed systems'
 assert not s.search('a',MemoryKind.SEMANTIC,'painting')
