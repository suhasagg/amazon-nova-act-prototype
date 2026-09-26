from bedrock_agentcore import BedrockAgentCoreApp
from nova_memory_agent.service import run_agent
app=BedrockAgentCoreApp()

@app.entrypoint
async def handler(request):
    prompt=request.get('prompt'); actor=request.get('actor_id'); session=request.get('session_id')
    if not all(isinstance(x,str) and x.strip() for x in (prompt,actor,session)): raise ValueError('prompt, actor_id, session_id required')
    if len(prompt)>16000: raise ValueError('prompt too large')
    async for event in run_agent(actor,session,prompt): yield event
if __name__=='__main__': app.run()
