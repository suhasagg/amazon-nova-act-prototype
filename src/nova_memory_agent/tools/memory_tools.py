from strands import tool
from nova_memory_agent.memory.manager import memory_manager

@tool
def save_semantic_memory(actor_id: str, fact: str, importance: float=0.6) -> str:
    '''Persist a durable, non-secret fact or preference when it will be useful later.'''
    memory_manager.remember_fact(actor_id,fact,max(0,min(1,importance))); return 'semantic memory saved'

@tool
def save_procedure(actor_id: str, name: str, procedure: str) -> str:
    '''Persist a reusable successful playbook/procedure for future tasks.'''
    memory_manager.remember_procedure(actor_id,name,procedure); return 'procedure saved'
