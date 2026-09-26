from urllib.parse import urlparse
from nova_memory_agent.config import settings

class PolicyViolation(ValueError): pass

def validate_url(url: str) -> str:
    p = urlparse(url)
    if p.scheme not in {'http','https'} or not p.hostname:
        raise PolicyViolation('Only valid HTTP(S) URLs are allowed')
    host = p.hostname.lower()
    if not any(host == d or host.endswith('.'+d) for d in settings.allowed_domains):
        raise PolicyViolation(f'Domain not allowed: {host}')
    return url

def validate_instruction(text: str) -> str:
    text = text.strip()
    if not text or len(text) > 4000: raise PolicyViolation('Invalid browser instruction')
    return text

def memory_safe(text: str) -> str:
    # Production hook: add Presidio/Comprehend PII detection and policy-specific redaction.
    if len(text) > 8000: text = text[:8000]
    return text.replace('AWS_SECRET_ACCESS_KEY=', 'AWS_SECRET_ACCESS_KEY=[REDACTED]')
