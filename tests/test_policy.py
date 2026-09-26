import pytest
from nova_memory_agent.core.policy import validate_url,PolicyViolation
def test_allowed(): assert validate_url('https://docs.aws.amazon.com/x')
def test_blocked():
 with pytest.raises(PolicyViolation): validate_url('https://evil.invalid')
