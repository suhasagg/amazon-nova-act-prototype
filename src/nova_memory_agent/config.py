from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    aws_region: str = 'us-west-2'
    bedrock_model_id: str = 'us.amazon.nova-premier-v1:0'
    agentcore_memory_id: str | None = None
    default_start_url: str = 'https://example.com'
    allow_domains: str = 'example.com,aws.amazon.com,docs.aws.amazon.com'
    sqlite_path: str = '/tmp/nova-agent-memory.db'
    working_memory_turns: int = 12
    semantic_top_k: int = 5
    episodic_top_k: int = 5
    procedural_top_k: int = 3
    memory_ttl_days: int = 90
    enable_agentcore_browser: bool = False
    nova_act_api_key: str | None = None

    @property
    def allowed_domains(self) -> set[str]:
        return {x.strip().lower() for x in self.allow_domains.split(',') if x.strip()}
settings = Settings()
