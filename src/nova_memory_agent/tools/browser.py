from strands import tool
from nova_memory_agent.config import settings
from nova_memory_agent.core.policy import validate_url, validate_instruction

@tool
def browser_automation(url: str, instruction: str) -> str:
    '''Use Amazon Nova Act for approved browser/UI interaction.''' 
    url=validate_url(url); instruction=validate_instruction(instruction)
    from nova_act import NovaAct
    # Local browser path. For AgentCore Browser, obtain its websocket URL/headers and pass
    # them to NovaAct as documented by AWS; kept isolated here so orchestration is unchanged.
    kwargs={'starting_page':url}
    if settings.nova_act_api_key: kwargs['nova_act_api_key']=settings.nova_act_api_key
    with NovaAct(**kwargs) as nova:
        result=nova.act(instruction)
        return str(result)
