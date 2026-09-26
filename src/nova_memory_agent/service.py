from nova_memory_agent.agent import build_agent
from nova_memory_agent.memory.manager import memory_manager

async def run_agent(actor_id: str, session_id: str, prompt: str):
    memory_manager.remember_turn(actor_id,session_id,'user',prompt)
    agent,native=build_agent(actor_id,session_id,prompt)
    pieces=[]
    try:
        async for event in agent.stream_async(prompt):
            pieces.append(str(event)); yield event
        outcome=''.join(pieces)[-8000:]
        memory_manager.remember_turn(actor_id,session_id,'assistant',outcome)
        memory_manager.remember_episode(actor_id,session_id,prompt,outcome,True)
    except Exception as exc:
        memory_manager.remember_episode(actor_id,session_id,prompt,f'{type(exc).__name__}: {exc}',False); raise
    finally:
        if native and hasattr(native,'close'): native.close()
