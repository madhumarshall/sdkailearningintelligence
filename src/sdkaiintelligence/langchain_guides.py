"""Selected LangChain Python concepts."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sdkaiintelligence.sdk_guides import SdkTopic


_REQUIREMENTS = (
    "Install langchain and langchain-openai in your application environment, set "
    "OPENAI_API_KEY securely and replace YOUR_MODEL with an available OpenAI model. "
    "Model requests send data to the provider and may incur charges."
)


def langchain_guides(topic_type: type["SdkTopic"]) -> tuple["SdkTopic", ...]:
    return (
        topic_type(
            title="Chat models", group="Fundamentals",
            description="A chat model integration gives LangChain an interface to a model provider.",
            api="langchain.chat_models.init_chat_model, model.invoke",
            usage="Initialize a provider-qualified model, invoke it with input, and inspect its response.",
            example='''from langchain.chat_models import init_chat_model

model = init_chat_model("openai:YOUR_MODEL")
answer = model.invoke("Explain a vector index in one sentence.")
print(answer.content)''',
            requirements=_REQUIREMENTS,
            cautions="Validate output and limit what data is sent to the provider.",
            source="https://github.com/langchain-ai/langchain/blob/master/README.md",
        ),
        topic_type(
            title="Agent with a custom tool", group="Agents and tools",
            description="An agent can ask a model to select an application-defined tool, execute it and continue.",
            api="langchain.agents.create_agent, langchain.tools.tool",
            usage="Define a typed tool, attach it to the agent, and invoke the agent with a user message.",
            example='''from langchain.agents import create_agent
from langchain.tools import tool

@tool
def word_length(word: str) -> int:
    """Count characters in a word."""
    return len(word)

agent = create_agent(model="openai:YOUR_MODEL", tools=[word_length])
result = agent.invoke({"messages": [{"role": "user", "content": "Count letters in atlas."}]})
print(result["messages"][-1].content)''',
            requirements=_REQUIREMENTS,
            cautions="The model decides whether to call the tool. Validate tool inputs and authorize "
                     "any real side effects; never expose unrestricted execution.",
            source="https://docs.langchain.com/oss/python/langchain/agents",
        ),
        topic_type(
            title="Structured agent output", group="Structured output",
            description="A schema can constrain an agent's final response into structured data.",
            api="create_agent(response_format=...), result['structured_response']",
            usage="Define a schema, pass its type to create_agent and read the structured_response from the result.",
            example='''from langchain.agents import create_agent
from pydantic import BaseModel

class Summary(BaseModel):
    explanation: str

agent = create_agent(model="openai:YOUR_MODEL", tools=[], response_format=Summary)
result = agent.invoke({"messages": [{"role": "user", "content": "Explain what an SDK is."}]})
print(result["structured_response"].explanation)''',
            requirements=_REQUIREMENTS + " The example also uses pydantic.",
            cautions="Schema validation does not establish that the generated content is factually correct.",
            source="https://docs.langchain.com/oss/python/langchain/structured-output",
        ),
    )
