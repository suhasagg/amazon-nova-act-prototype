import asyncio,sys,uuid
from nova_memory_agent.service import run_agent
async def main():
    prompt=' '.join(sys.argv[1:]) or 'Open https://example.com and tell me the heading.'
    async for e in run_agent('local-user',str(uuid.uuid4()),prompt): print(e)
if __name__=='__main__': asyncio.run(main())
