from agents.base_agent import BaseSpecialist
from models.findings import AgentType


class SecurityAgent(BaseSpecialist):
    agent_type: AgentType = "security"
    prompt_version = "security.v1"


class QualityAgent(BaseSpecialist):
    agent_type: AgentType = "quality"
    prompt_version = "quality.v1"


class TestsAgent(BaseSpecialist):
    __test__ = False  # prevent pytest collecting this as a test class
    agent_type: AgentType = "tests"
    prompt_version = "tests.v1"


class DocsAgent(BaseSpecialist):
    agent_type: AgentType = "docs"
    prompt_version = "docs.v1"
