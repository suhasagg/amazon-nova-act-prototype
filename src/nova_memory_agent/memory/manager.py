from nova_memory_agent.config import settings
from nova_memory_agent.core.policy import memory_safe
from nova_memory_agent.memory.models import MemoryRecord, MemoryKind
from nova_memory_agent.memory.local_store import LocalMemoryStore

class MemoryManager:
    def __init__(self): self.store=LocalMemoryStore(settings.sqlite_path)
    def remember_turn(self, actor, session, role, text):
        self.store.put(MemoryRecord(actor,MemoryKind.WORKING,memory_safe(text),session,metadata={'role':role}))
    def remember_episode(self, actor, session, goal, outcome, success=True):
        self.store.put(MemoryRecord(actor,MemoryKind.EPISODIC,memory_safe(f'Goal: {goal}\nOutcome: {outcome}'),session,
          importance=.8 if success else .7, metadata={'success':success}))
    def remember_fact(self, actor, fact, importance=.6):
        self.store.put(MemoryRecord(actor,MemoryKind.SEMANTIC,memory_safe(fact),importance=importance))
    def remember_procedure(self, actor, name, procedure, success_rate=1.0):
        self.store.put(MemoryRecord(actor,MemoryKind.PROCEDURAL,memory_safe(f'{name}: {procedure}'),importance=min(1.,success_rate)))
    def context(self, actor, session, query):
        return {
          'working': self.store.recent(actor,session,settings.working_memory_turns),
          'episodic': self.store.search(actor,MemoryKind.EPISODIC,query,settings.episodic_top_k),
          'semantic': self.store.search(actor,MemoryKind.SEMANTIC,query,settings.semantic_top_k),
          'procedural': self.store.search(actor,MemoryKind.PROCEDURAL,query,settings.procedural_top_k),
        }
    def render_context(self, actor, session, query):
        ctx=self.context(actor,session,query); chunks=[]
        for k,items in ctx.items():
            if items: chunks.append(f'## {k.upper()} MEMORY\n'+'\n'.join('- '+x['text'] for x in items))
        return '\n'.join(chunks) or 'No relevant local memory.'
memory_manager=MemoryManager()
