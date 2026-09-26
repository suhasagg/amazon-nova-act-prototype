from nova_memory_agent.config import settings

def build_agentcore_session_manager(actor_id: str, session_id: str):
    '''Native AgentCore Memory + Strands integration. Returns None for local/dev mode.'''
    if not settings.agentcore_memory_id: return None
    from bedrock_agentcore.memory.integrations.strands.config import AgentCoreMemoryConfig, RetrievalConfig
    from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager
    retrieval = {
      f'/preferences/{actor_id}/': RetrievalConfig(top_k=3, relevance_score=0.45),
      f'/facts/{actor_id}/': RetrievalConfig(top_k=5, relevance_score=0.45),
      f'/summaries/{actor_id}/{session_id}/': RetrievalConfig(top_k=3, relevance_score=0.45),
    }
    cfg=AgentCoreMemoryConfig(memory_id=settings.agentcore_memory_id, actor_id=actor_id,
      session_id=session_id, retrieval_config=retrieval, batch_size=5)
    return AgentCoreMemorySessionManager(cfg, region_name=settings.aws_region)
