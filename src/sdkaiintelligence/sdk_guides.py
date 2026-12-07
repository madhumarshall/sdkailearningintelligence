"""Small, source-backed SDK topic guides; these are not an exhaustive catalog."""

from dataclasses import dataclass, replace

from sdkaiintelligence.anthropic_guides import anthropic_guides
from sdkaiintelligence.bedrock_guides import bedrock_guides
from sdkaiintelligence.chroma_guides import chroma_guides
from sdkaiintelligence.claude_agent_guides import claude_agent_guides
from sdkaiintelligence.copilot_integration_guides import COPILOT_INTEGRATIONS
from sdkaiintelligence.faiss_guides import faiss_guides
from sdkaiintelligence.google_guides import google_guides
from sdkaiintelligence.langchain_guides import langchain_guides
from sdkaiintelligence.langgraph_guides import langgraph_guides
from sdkaiintelligence.nvidia_robotics_guides import nvidia_robotics_guides
from sdkaiintelligence.module_catalog import MCP_MODULES, OPENAI_MODULES, ModuleGuide
from sdkaiintelligence.pgvector_guides import pgvector_guides
from sdkaiintelligence.qdrant_guides import qdrant_guides


@dataclass(frozen=True)
class SdkTopic:
    title: str
    description: str
    api: str
    example: str
    requirements: str
    source: str
    checked_at: str = "2026-12-05"
    group: str = "Fundamentals"
    usage: str = ""
    scenario: str = ""
    architecture: str = ""
    integration: str = ""
    expected: str = ""
    cautions: str = ""
    example_language: str = "python"


GUIDES: dict[str, tuple[SdkTopic, ...]] = {
    "nvidia-robotics": nvidia_robotics_guides(SdkTopic),
    "openai-agents-python": (
        SdkTopic(
            "Agents and execution",
            "An Agent holds instructions and configuration. Runner executes the agent "
            "and returns a result containing the final output.",
            "agents.Agent, agents.Runner.run_sync, result.final_output",
            """from agents import Agent, Runner

tutor = Agent(name="SDK tutor", instructions="Explain one concept simply.", tools=[])
result = Runner.run_sync(tutor, "What is an agent?")
print(result.final_output)""",
            "Install openai-agents and configure OPENAI_API_KEY. Running calls a model "
            "over the network and may incur charges.",
            "https://openai.github.io/openai-agents-python/quickstart/",
        ),
        SdkTopic(
            "Function tools",
            "A Python function can be exposed as a tool. The agent can decide to call "
            "the function during a run; only provide functions you trust.",
            "agents.decorators.tool, Agent.tools",
            '''from agents import Agent
from agents.decorators import tool

@tool
def add_numbers(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b

calculator = Agent(name="Calculator", tools=[add_numbers])
print(calculator.name)''',
            "Install openai-agents. Creating this configuration does not run the agent; "
            "running it can invoke the supplied function.",
            "https://openai.github.io/openai-agents-python/quickstart/",
        ),
        SdkTopic(
            "Multi-agent handoffs",
            "Handoffs let one agent transfer a conversation to a specialist. This "
            "differs from calling another agent as a tool while retaining control.",
            "Agent.handoffs, Agent.handoff_description",
            """from agents import Agent

specialist = Agent(name="Database specialist", handoff_description="Answers database questions.")
router = Agent(name="Router", handoffs=[specialist])
print(router.name)""",
            "Install openai-agents. This example configures agents but does not run them.",
            "https://openai.github.io/openai-agents-python/handoffs/",
        ),
        SdkTopic(
            "Sessions and conversation history",
            "A session lets the SDK manage conversation history across runs. Choose "
            "a storage backend appropriate to the desired persistence.",
            "agents.SQLiteSession, Runner.run_sync(..., session=...)",
            """from agents import Agent, Runner, SQLiteSession

assistant = Agent(name="Tutor", instructions="Answer briefly.", tools=[])
session = SQLiteSession("academy-demo")
first = Runner.run_sync(assistant, "My favorite language is Java.", session=session)
second = Runner.run_sync(assistant, "What is my favorite language?", session=session)
print(second.final_output)""",
            "Install openai-agents and configure OPENAI_API_KEY. These two runs use "
            "the network and may incur charges.",
            "https://openai.github.io/openai-agents-python/sessions/",
        ),
        SdkTopic(
            "Streaming agent events",
            "A streaming run produces events while the agent is working. Consume "
            "the event iterator until it finishes so the run can complete.",
            "Runner.run_streamed, result.stream_events",
            """import asyncio
from agents import Agent, Runner

async def main():
    agent = Agent(name="Tutor", instructions="Explain briefly.", tools=[])
    result = Runner.run_streamed(agent, "Explain streaming.")
    async for event in result.stream_events():
        print(event.type)

asyncio.run(main())""",
            "Install openai-agents and configure OPENAI_API_KEY. Running calls a model "
            "over the network and may incur charges.",
            "https://openai.github.io/openai-agents-python/streaming/",
        ),
        SdkTopic(
            "Tracing and observability",
            "Tracing records agent runs, including model calls and tool activity. "
            "The SDK documentation says tracing is enabled by default; review data "
            "handling before enabling exports.",
            "agents.set_tracing_disabled",
            """from agents import set_tracing_disabled

set_tracing_disabled(True)
print("Tracing disabled for this process")""",
            "Install openai-agents. This changes tracing configuration in the example process.",
            "https://openai.github.io/openai-agents-python/tracing/",
        ),
    ),
    "openai-python": (
        SdkTopic(
            "Responses API",
            "The Python client sends a request to the Responses API and exposes "
            "the returned text through output_text.",
            "openai.OpenAI, client.responses.create, response.output_text",
            """from openai import OpenAI

client = OpenAI()
response = client.responses.create(model="YOUR_MODEL", input="Explain an SDK.")
print(response.output_text)""",
            "Install openai, configure OPENAI_API_KEY, and replace YOUR_MODEL with "
            "a model available to your account. Running makes a paid network request.",
            "https://github.com/openai/openai-python",
        ),
        SdkTopic(
            "Streaming responses",
            "Streaming returns events as they arrive instead of waiting for the "
            "complete response.",
            "client.responses.create(..., stream=True)",
            """from openai import OpenAI

client = OpenAI()
events = client.responses.create(model="YOUR_MODEL", input="Explain streaming.", stream=True)
for event in events:
    print(event)""",
            "Install openai, configure OPENAI_API_KEY, and replace YOUR_MODEL. "
            "Running makes a network request and may incur charges.",
            "https://github.com/openai/openai-python",
        ),
    ),
    "copilot-sdk": (
        SdkTopic(
            "Python client and runtime",
            "The Microsoft Copilot SDK, previously named GitHub Copilot SDK, provides "
            "a client for an agent runtime. Client setup and runtime startup are separate.",
            "copilot.CopilotClient",
            """from copilot import CopilotClient

client = CopilotClient(mode="coding-agent")
print(type(client).__name__)""",
            "Install microsoft-copilot-sdk. Starting the client can download a runtime "
            "and requires suitable authentication; review tool permissions before use.",
            "https://github.com/microsoft/copilot-sdk/blob/main/python/README.md",
        ),
    ),
    "claude-agent-sdk-python": (
        SdkTopic(
            "Agent configuration and permissions",
            "ClaudeAgentOptions configures an agent session. The documented default "
            "toolset can access local capabilities; an allowed_tools list is an "
            "approval allowlist, not a way to remove other tools.",
            "claude_agent_sdk.ClaudeAgentOptions",
            """from claude_agent_sdk import ClaudeAgentOptions

options = ClaudeAgentOptions(max_turns=1)
print(options.max_turns)""",
            "Install claude-agent-sdk. This example only constructs options; it does "
            "not start an agent or establish a safe no-tools configuration.",
            "https://github.com/anthropics/claude-agent-sdk-python",
        ),
    ),
}

GUIDES["anthropic-python"] = anthropic_guides(SdkTopic)
GUIDES["claude-agent-sdk-python"] += claude_agent_guides(SdkTopic)
GUIDES["google-genai-python"] = google_guides(SdkTopic)
GUIDES["langchain-python"] = langchain_guides(SdkTopic)
GUIDES["langgraph-python"] = langgraph_guides(SdkTopic)
GUIDES["aws-bedrock-python"] = bedrock_guides(SdkTopic)
GUIDES["qdrant"] = qdrant_guides(SdkTopic)
GUIDES["chroma"] = chroma_guides(SdkTopic)
GUIDES["faiss"] = faiss_guides(SdkTopic)
GUIDES["pgvector"] = pgvector_guides(SdkTopic)

GUIDES["mcp-python"] = (
    SdkTopic(
        title="MCP tools",
        description="A server exposes callable tools; a host can let a model request them. "
                    "The application is responsible for controlling execution.",
        api="mcp.server.MCPServer, @mcp.tool()",
        example='''from mcp.server import MCPServer

mcp = MCPServer("Math helper")

@mcp.tool()
def multiply(a: int, b: int) -> int:
    """Multiply two integers."""
    return a * b''',
        requirements="Requires MCP Python SDK 2.x and its CLI extra in a separate application "
                     "environment. The academy does not install or run the SDK.",
        source="https://py.sdk.modelcontextprotocol.io/servers/tools/",
        group="Server concepts",
        architecture="Host -> MCP client -> tool request -> server validates and executes -> result.",
        integration="1. Save as server.py.\n2. Install a compatible MCP 2.x SDK with CLI support.\n"
                    "3. Use mcp dev server.py and call multiply with two integers.",
        expected="The inspector can discover multiply and return the product.",
        cautions="Validate input and authorize access for real tools. Server code executes with "
                 "its process privileges; never expose sensitive tools without appropriate controls.",
    ),
    SdkTopic(
        title="MCP resources",
        description="Resources expose addressable data that a client application can load as context.",
        api="mcp.server.MCPServer, @mcp.resource(uri)",
        example='''from mcp.server import MCPServer

mcp = MCPServer("Project info")

@mcp.resource("project://summary")
def project_summary() -> str:
    """Return a short project description."""
    return "A sample project for learning MCP."''',
        requirements="Requires MCP Python SDK 2.x and its CLI extra.",
        source="https://py.sdk.modelcontextprotocol.io/servers/resources/",
        group="Server concepts",
        architecture="Host -> client reads URI -> MCP server supplies resource content.",
        integration="1. Save as server.py.\n2. Run mcp dev server.py in your SDK environment.\n"
                    "3. Select Resources and read project://summary.",
        expected="The client receives the sample project description.",
        cautions="Resources can expose private data. Authenticate clients and authorize each "
                 "resource; treat loaded content as untrusted.",
    ),
    SdkTopic(
        title="MCP prompts",
        description="A prompt is a reusable message template selected and filled in by a user.",
        api="mcp.server.MCPServer, @mcp.prompt()",
        example='''from mcp.server import MCPServer

mcp = MCPServer("Review helper")

@mcp.prompt()
def explain_function(function_name: str) -> str:
    """Ask for an explanation of a function."""
    return f"Explain the purpose and inputs of {function_name}."''',
        requirements="Requires MCP Python SDK 2.x and its CLI extra.",
        source="https://py.sdk.modelcontextprotocol.io/servers/prompts/",
        group="Server concepts",
        architecture="User selects prompt -> client supplies arguments -> server returns a message.",
        integration="1. Save as server.py and run mcp dev server.py.\n"
                    "2. Choose the Prompts tab and fill in function_name.",
        expected="A client can render a message asking about the selected function.",
        cautions="Avoid inserting secrets into prompt arguments; clients may send rendered "
                 "messages to a model provider.",
    ),
    SdkTopic(
        title="MCP client and in-process testing",
        description="An MCP client establishes a session and calls tools or reads resources. "
                    "An in-process connection can exercise a local server without opening a port.",
        api="mcp.Client, client.call_tool",
        example='''import asyncio
from mcp import Client
from mcp.server import MCPServer

server = MCPServer("Test")

@server.tool()
def multiply(a: int, b: int) -> int:
    """Multiply two integers."""
    return a * b

async def main():
    async with Client(server) as client:
        result = await client.call_tool("multiply", {"a": 3, "b": 4})
        print(result.structured_content)

asyncio.run(main())''',
        requirements="Requires MCP Python SDK 2.x. This local example does not call a model.",
        source="https://py.sdk.modelcontextprotocol.io/get-started/testing/",
        group="Clients and testing",
        architecture="In-process client -> local MCP server -> multiply tool -> structured result.",
        integration="1. Save the example in a Python environment with MCP 2.x.\n"
                    "2. Run it and inspect the result.\n"
                    "3. For real deployments, configure an appropriate transport and authentication.",
        expected="A structured result containing 12.",
        cautions="This local test does not validate network security or access control.",
    ),
)

GUIDES["openai-agents-python"] += (
    SdkTopic(
        title="RAG with hosted file search",
        description="Retrieval augmented generation (RAG) retrieves relevant material before "
                    "the model answers. FileSearchTool searches an OpenAI-hosted vector store.",
        api="agents.FileSearchTool, agents.Agent, agents.Runner.run_sync",
        example='''from agents import Agent, FileSearchTool, Runner

agent = Agent(
    name="Knowledge assistant",
    instructions="Use the file search tool to answer from the supplied documents.",
    tools=[FileSearchTool(vector_store_ids=["YOUR_VECTOR_STORE_ID"], max_num_results=3)],
)
result = Runner.run_sync(agent, "What does our onboarding guide say about access?")
print(result.final_output)''',
        requirements="Install openai-agents; configure OPENAI_API_KEY and create an OpenAI "
                     "vector store containing approved files. Replace YOUR_VECTOR_STORE_ID. "
                     "Running sends data to OpenAI and may incur charges.",
        source="https://openai.github.io/openai-agents-python/tools/",
        group="RAG and vector search",
        scenario="Answer questions about a collection of approved internal guides.",
        architecture="Question -> agent -> hosted file search -> vector store -> retrieved "
                     "content -> model response. Uploading and indexing files is a separate step.",
        integration="1. Create a vector store and upload permitted files using OpenAI's API.\n"
                    "2. Replace YOUR_VECTOR_STORE_ID with its identifier.\n"
                    "3. Run the example and inspect results against the source documents.",
        expected="A model answer informed by matching indexed files when the tool is used.",
        cautions="Search results may be irrelevant or contain instructions from untrusted "
                 "documents. Enforce access controls and verify answers; tool use is model-directed.",
    ),
)

GUIDES["nvidia-nemo-agent-toolkit"] = (
    SdkTopic(
        title="Agent workflow with NVIDIA NIM",
        description="NeMo Agent Toolkit connects a configured agent, model and tools. "
                    "NVIDIA NIM is a separate inference service used by this workflow.",
        api="nat run, workflow._type: react_agent, llms._type: nim",
        example="""functions:
  wiki:
    _type: wiki_search
    max_results: 2
llms:
  model:
    _type: nim
    model_name: YOUR_NIM_MODEL
    temperature: 0.0
workflow:
  _type: react_agent
  tool_names: [wiki]
  llm_name: model""",
        example_language="yaml",
        requirements="Install nvidia-nat[langchain] in your own environment, configure "
                     "NVIDIA_API_KEY and choose an accessible NIM model. The Wikipedia tool "
                     "and model use external services; charges or rate limits may apply.",
        source="https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/main/docs/source/index.md",
        group="Fundamentals and agents",
        architecture="Input -> NAT workflow -> agent -> NIM model and optional tool calls -> answer.",
        integration="1. Save the example as workflow.yml; replace YOUR_NIM_MODEL.\n"
                    '2. Run: nat run --config_file workflow.yml --input "Explain agent tools".\n'
                    "3. The toolkit chooses when to call the wiki tool and returns an answer.",
        scenario="Build an agent that can look up public facts before answering.",
        expected="A workflow result; model and tool behavior can vary.",
        cautions="The workflow can send prompts to NVIDIA and queries to Wikipedia. "
                 "Review data handling and tool access before use.",
    ),
    SdkTopic(
        title="Embeddings for RAG",
        description="Embedders turn text into vectors for semantic retrieval. NAT provides "
                    "configuration for NIM and other providers; embeddings alone are not a vector store.",
        api="workflow configuration: embedders, _type: nim",
        example="""embedders:
  knowledge_vectors:
    _type: nim
    model_name: YOUR_EMBEDDING_MODEL""",
        example_language="yaml",
        requirements="Install the appropriate NAT plugin and configure an accessible NIM "
                     "embedding model and credentials. A vector store and ingestion pipeline "
                     "are separate requirements. Remote calls may send data and incur charges.",
        source="https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/main/docs/source/build-workflows/embedders.md",
        group="RAG and vector search",
        architecture="Documents -> chunks -> embedder -> vectors -> external index; "
                     "queries use the compatible embedder before vector search.",
        integration="1. Add this fragment to your workflow configuration and select an available "
                    "embedding model.\n2. Use a compatible ingestion process and index.\n"
                    "3. Connect an appropriate retriever in your workflow.",
        expected="A named embedder configuration, not a complete runnable workflow.",
        cautions="Use compatible vectors and index dimensions. Check privacy and access controls "
                 "before sending documents to an external embedding service.",
    ),
    SdkTopic(
        title="RAG retrievers and vector stores",
        description="Retrievers search a configured data store and return relevant content. "
                    "NAT documents NIM retriever and Milvus integrations.",
        api="retrievers, nemo_retriever, retriever_tool",
        example="""retrievers:
  knowledge:
    _type: nemo_retriever
    uri: http://localhost:8000
    collection_name: YOUR_COLLECTION
    top_k: 5
functions:
  lookup:
    _type: retriever_tool
    retriever: knowledge
    topic: "Approved knowledge documents" """,
        example_language="yaml",
        requirements="Requires a running compatible retriever service with an indexed collection "
                     "and the relevant plugin. Replace URI and collection for your deployment.",
        source="https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/main/docs/source/build-workflows/retrievers.md",
        group="RAG and vector search",
        architecture="Agent -> retriever tool -> retriever service -> indexed documents -> "
                     "retrieved passages -> agent. Data ingestion is separate.",
        integration="1. Provision and populate the retriever collection.\n"
                    "2. Add the configuration fragment and supply a reachable service URI.\n"
                    "3. Attach lookup to a compatible agent workflow and test relevance.",
        expected="A retriever and tool configuration; this fragment is not a complete workflow.",
        cautions="localhost is a local example, not a deployed service. Secure the service, "
                 "enforce document permissions, and treat retrieved text as untrusted.",
    ),
    SdkTopic(
        title="Evaluate an agent workflow",
        description="NAT evaluation runs a workflow against a dataset and measures its outputs "
                    "using configured evaluators.",
        api="nat eval, eval.general.dataset, eval.evaluators",
        example='nat eval --config_file YOUR_EVALUATION_CONFIG.yml',
        example_language="bash",
        requirements="Install nvidia-nat[eval], prepare a compatible workflow, evaluation "
                     "configuration and dataset, and configure any required model credentials.",
        source="https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/main/docs/source/improve-workflows/evaluate.md",
        group="Evaluation and production",
        architecture="Dataset -> workflow runs -> evaluators -> output and score artifacts.",
        integration="1. Define a workflow, dataset and evaluators in your configuration.\n"
                    "2. Replace YOUR_EVALUATION_CONFIG.yml and run the command.\n"
                    "3. Compare output artifacts and scores before deploying changes.",
        expected="Evaluation artifacts in the configured output directory.",
        cautions="Evaluation can execute tools and model calls, create files and incur charges. "
                 "Use approved test data and limit concurrency.",
    ),
    SdkTopic(
        title="MCP tools",
        description="NAT can discover selected tools from an MCP server and make them "
                    "available to an agent workflow.",
        api="function_groups, mcp_client, include, tool_names",
        example="""function_groups:
  documentation:
    _type: mcp_client
    server:
      transport: streamable-http
      url: http://localhost:9901/mcp
    include:
      - search_docs
workflow:
  _type: react_agent
  tool_names: [documentation]
  llm_name: nim_llm""",
        example_language="yaml",
        requirements="Install nvidia-nat[mcp] plus your agent/model integration. "
                     "Requires a running trusted MCP server and model configuration.",
        source="https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/main/docs/source/build-workflows/mcp-client.md",
        group="Tools and integrations",
        architecture="Agent -> MCP client function group -> MCP server -> selected tool.",
        integration="1. Replace the server URL and tool name for a trusted server.\n"
                    "2. Add the LLM definition and authentication configuration to the workflow.\n"
                    "3. Run the workflow and check the tool's permissions and output.",
        expected="A workflow configuration fragment exposing the included MCP tool.",
        cautions="An MCP tool may access external systems or change data. Use least privilege, "
                 "authenticated transport and only trusted servers.",
    ),
    SdkTopic(
        title="A2A multi-agent delegation",
        description="An A2A client connects a per-user workflow to a remote agent's "
                    "advertised skills for delegation.",
        api="function_groups, a2a_client, per_user_react_agent",
        example="""function_groups:
  specialist:
    _type: a2a_client
    url: http://localhost:11000
    task_timeout: 60
workflow:
  _type: per_user_react_agent
  tool_names: [specialist]
  llm_name: nim_llm""",
        example_language="yaml",
        requirements="Install nvidia-nat[a2a], configure a model and a reachable A2A "
                     "server, and configure authentication where required.",
        source="https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/main/docs/source/build-workflows/a2a-client.md",
        group="Tools and integrations",
        architecture="Per-user NAT agent -> A2A client -> remote agent -> task result.",
        integration="1. Supply the trusted remote agent endpoint.\n"
                    "2. Define the LLM and any required authentication.\n"
                    "3. Test delegation with the per-user workflow.",
        expected="A configuration fragment for delegation, not a complete running server.",
        cautions="A2A clients require per-user workflows; authenticate users and services, "
                 "and protect any information sent to the remote agent.",
    ),
)

_COPILOT_FEATURES = "https://github.com/microsoft/copilot-sdk/blob/main/docs/features/"


def _copilot_feature(
    group: str, title: str, description: str, usage: str, scenario: str, page: str
) -> SdkTopic:
    return SdkTopic(
        title=title,
        description=description,
        api="Specific APIs have not been reviewed yet.",
        example="",
        requirements=(
            "Language support and configuration have not been reviewed yet. "
            "Model calls require authentication, may use the network and can incur charges."
        ),
        source=_COPILOT_FEATURES + page + ".md",
        group=group,
        usage=usage,
        scenario=scenario,
    )


_COPILOT_GROUPS = (
    ("Fundamentals and setup", (
        ("The agent loop", "The runtime processes prompts through turns and tool calls until completion.",
         "Understand turns, tool calls and completion signals before integrating a session.",
         "A coding assistant receives a request, uses a tool and returns a final answer.", "agent-loop"),
    )),
    ("Sessions and conversations", (
        ("Streaming events", "Streaming provides events as work happens instead of waiting for the final response.",
         "Enable streaming and subscribe to session events; distinguish transient deltas from persisted events.",
         "Display text incrementally in a chat interface.", "streaming-events"),
        ("Steering and queueing", "Message delivery can steer ongoing work or queue a message for later.",
         "Choose immediate steering or sequential queueing for the desired interaction.",
         "Queue a follow-up question while the current response is running.", "steering-and-queueing"),
        ("Session persistence", "Session storage allows conversations to be resumed across restarts.",
         "Configure session storage and resume a saved session as described in the guide.",
         "Resume a development conversation after restarting the application.", "session-persistence"),
        ("Context clearing", "Context clearing replaces model-facing conversation context while retaining session identity and configuration.",
         "Detailed configuration and restrictions have not been reviewed yet.",
         "A terminal tool replaces old context with a concise handoff.", "context-management"),
        ("Remote sessions", "Remote sessions share locally hosted sessions through Mission Control.",
         "Follow the guide to share a local session to GitHub web or mobile.",
         "Continue monitoring a local session from a mobile device.", "remote-sessions"),
        ("Cloud sessions", "Cloud sessions run on GitHub-hosted compute through Mission Control.",
         "Follow the cloud session guide and check its requirements before creating a session.",
         "Run a task on hosted compute instead of the local machine.", "cloud-sessions"),
        ("Auto mode recovery", "Auto mode recovery offers a retry when an explicitly selected model is degraded, overloaded or rate limited.",
         "The recovery procedure has not been reviewed yet; not every model error is retryable.",
         "Offer an Auto retry after a model reports overload.", "auto-mode-recovery"),
    )),
    ("Tools and integrations", (
        ("MCP servers", "MCP servers connect external tools to an SDK session.",
         "Configure a trusted local or remote MCP server and grant only necessary access.",
         "Connect a read-only documentation server to answer project questions.", "mcp"),
        ("Changing tools", "A client can replace the tools it supplies to an existing session.",
         "Use the documented live-session tool update procedure.",
         "Replace the available client tools when the user changes tasks.", "changing-tools"),
        ("Image input", "Image attachments let a session receive visual input.",
         "Attach an image using the mechanism supported by your SDK language.",
         "Ask an assistant to explain an attached architecture diagram.", "image-input"),
        ("Citations", "Citations connect assistant responses to their supporting sources.",
         "Use the citation information described in the guide when presenting a response.",
         "Show the supporting source next to a generated answer.", "citations"),
    )),
    ("Agents, skills and customization", (
        ("Custom agents", "Custom agents define specialized sub-agents with scoped instructions and tools.",
         "Define a custom agent and limit its tool access to what its task needs.",
         "Delegate a documentation task to a specialist with a narrow tool scope.", "custom-agents"),
        ("Fleet mode", "Fleet mode dispatches independent workstreams to multiple sub-agents in parallel.",
         "Use fleet mode for work that can be divided into independent tasks.",
         "Assign separate modules to sub-agents for independent analysis.", "fleet-mode"),
        ("Skills", "Skills load reusable prompt modules from directories.",
         "Create or select a trusted skill directory and configure it as documented.",
         "Reuse a team review procedure in more than one session.", "skills"),
        ("Plugin directories", "Plugins bundle skills, hooks, MCP servers and agents for loading together.",
         "Configure a trusted plugin directory and review all bundled capabilities.",
         "Package a team's agent and skill definitions together.", "plugin-directories"),
        ("Customization locations", "Customization locations help discover instructions and agent resources in packages and directories.",
         "Configuration for customization locations has not been reviewed yet; trust only approved resources.",
         "Load a project-specific skill from a vendored directory.", "customization-locations"),
        ("Hooks", "Hooks intercept session lifecycle or tool activity and can modify behavior.",
         "Register the appropriate hook and review its effects on tool execution and data.",
         "Inspect a tool request before it runs.", "hooks"),
    )),
    ("Security and safety", (
        ("Shell password prompts", "Shell password prompts let users answer supported prompts without the model seeing the answer.",
         "The prompt handling procedure and supported commands have not been reviewed yet.",
         "A user answers an SSH password prompt directly rather than placing a password in a model prompt.",
         "shell-password-prompts"),
        ("AI content provenance", "Content provenance describes what the SDK does and does not mark as AI-generated.",
         "Specific provenance markings have not been reviewed yet; do not assume generated content is marked.",
         "Determine whether generated files carry the markings your policy requires.", "content-provenance"),
    )),
    ("Usage, limits and diagnostics", (
        ("Session limits", "Session limits set an AI Credits budget and expose budget events.",
         "Configure a session budget and observe the associated events.",
         "Set a budget for a long-running task and notify the user when it is reached.", "session-limits"),
        ("Usage and billing", "Usage events and quota APIs expose token and credit information; some APIs are experimental.",
         "Read the documented usage events and distinguish unavailable data from zero usage.",
         "Display reported usage after a session without assuming missing values are zero.", "usage-and-billing"),
        ("Client info", "Client information identifies an application and integration for runtime telemetry attribution.",
         "Set the documented identity fields for your application.",
         "Distinguish usage from two applications using the SDK.", "client-info"),
        ("Offline task analytics", "Offline analytics classifies archived trajectories and supports validation and retries.",
         "Provide supported archived trajectory input and handle validation or measurement failures.",
         "Analyze archived task trajectories after a run.", "task-analytics"),
    )),
)

# The feature index is a navigation map, not a promise that every API has a
# reviewed code example or identical support in every SDK language.
GUIDES["copilot-sdk"] = (
    GUIDES["copilot-sdk"][0],
    *(
        _copilot_feature(group, title, description, usage, scenario, page)
        for group, entries in _COPILOT_GROUPS
        for title, description, usage, scenario, page in entries
    ),
)

def _copilot_document(
    group: str, title: str, description: str, usage: str, scenario: str, path: str
) -> SdkTopic:
    topic = _copilot_feature(group, title, description, usage, scenario, "agent-loop")
    return replace(topic, source="https://github.com/microsoft/copilot-sdk/blob/main/docs/" + path)


GUIDES["copilot-sdk"] += (
    _copilot_document(
        "Security and safety", "Authentication",
        "Authentication connects the SDK to an authorized account or provider.",
        "Supported authentication methods have not been reviewed for this overview; protect credentials.",
        "Use an approved GitHub identity for a developer's local application.", "auth/README.md",
    ),
    _copilot_document(
        "Security and safety", "Bring your own key (BYOK)",
        "BYOK uses your own supported provider credentials for model access.",
        "Follow the provider-specific BYOK instructions and keep keys out of code and logs.",
        "Use an organization's approved provider configuration.", "auth/byok.md",
    ),
    _copilot_document(
        "Security and safety", "Server-to-server authentication",
        "Server-to-server authentication supports organization-attributed automation.",
        "Review the supported token types and permissions in the official guide.",
        "Authenticate approved automation with a GitHub App installation token.",
        "auth/server-to-server-tokens.md",
    ),
    _copilot_document(
        "Fundamentals and setup", "Runtime and deployment",
        "The SDK needs a compatible runtime; deployment options include in-process and external runtimes.",
        "Runtime acquisition and deployment steps have not been reviewed yet.",
        "Bundle or supply the runtime when deploying an application.", "setup/README.md",
    ),
    _copilot_document(
        "Fundamentals and setup", "Multi-tenancy and isolation",
        "Multi-tenant deployments need deliberate feature configuration and session isolation.",
        "Review empty client mode, session isolation and deployment guidance before serving multiple users.",
        "Isolate sessions in an application used by multiple customers.", "setup/multi-tenancy.md",
    ),
    _copilot_document(
        "Tools and integrations", "Custom tools",
        "Custom tools allow a session to call application-defined code.",
        "Define and register a tool using your SDK language's getting-started guide.",
        "Provide a narrowly scoped function that returns weather information.", "getting-started.md",
    ),
    _copilot_document(
        "Usage, limits and diagnostics", "OpenTelemetry",
        "OpenTelemetry instrumentation helps observe SDK operations and propagate trace context.",
        "Configure telemetry as described in the official guide and review exported data.",
        "Trace an SDK operation alongside the rest of an application.", "observability/opentelemetry.md",
    ),
    _copilot_document(
        "Usage, limits and diagnostics", "Troubleshooting and compatibility",
        "Troubleshooting and compatibility guides help diagnose SDK and runtime issues.",
        "Specific debugging and SDK-versus-CLI compatibility checks have not been reviewed yet.",
        "Investigate a runtime startup failure before changing application code.",
        "troubleshooting/debugging.md",
    ),
)

GUIDES["copilot-sdk"] = tuple(
    replace(
        topic,
        architecture=guide.architecture,
        integration=guide.integration,
        api=guide.api,
        example=guide.example,
        expected=guide.expected,
        cautions=guide.cautions,
        requirements=guide.requirements,
    )
    if (guide := COPILOT_INTEGRATIONS.get(topic.title)) else topic
    for topic in GUIDES["copilot-sdk"]
)


def _component_topic(module: ModuleGuide, title: str, group: str) -> SdkTopic:
    return SdkTopic(
        title=title,
        group=group,
        description=module.purpose,
        api=f"{module.name} ({module.kind})",
        example=module.example,
        requirements=module.requirements,
        source=module.source,
        usage=module.usage,
    )


_OPENAI_COMPONENT_TOPICS = (
    (0, "Client setup and authentication", "Fundamentals"),
    (2, "Embeddings and vectors", "RAG and vector search"),
    (3, "Vector stores", "RAG and vector search"),
    (4, "Files", "Files and data"),
    (5, "Model discovery", "Fundamentals"),
    (6, "Moderation", "Safety"),
    (7, "Chat completions", "Sessions and conversations"),
)
GUIDES["openai-python"] += tuple(
    _component_topic(OPENAI_MODULES[index], title, group)
    for index, title, group in _OPENAI_COMPONENT_TOPICS
)

_MCP_COMPONENT_TOPICS = (
    (3, "Stdio transport", "Transports and connections"),
    (4, "Streamable HTTP transport", "Transports and connections"),
    (5, "Protocol data types", "Protocol and advanced APIs"),
    (6, "Low-level server", "Protocol and advanced APIs"),
    (7, "Protocol errors", "Protocol and advanced APIs"),
)
GUIDES["mcp-python"] += tuple(
    _component_topic(MCP_MODULES[index], title, group)
    for index, title, group in _MCP_COMPONENT_TOPICS
)

_STARTER_USAGE = {
    "openai-python": {
        "Responses API": "Create an OpenAI client, select an available model, send input "
                         "through responses.create and read output_text.",
        "Streaming responses": "Set stream=True on responses.create, then consume events "
                               "until completion and handle stream failures.",
    },
    "openai-agents-python": {
        "Agents and execution": "Create an Agent with a name and instructions, then run it "
                                "with Runner and inspect the final output.",
        "Function tools": "Decorate a trusted function as a tool and supply it when creating "
                          "the Agent. Authorize and validate tool calls.",
        "Multi-agent handoffs": "Create a specialist agent and add it to the router's handoffs; "
                                "provide descriptions so the model can select a specialist.",
        "Sessions and conversation history": "Create a session and pass it to consecutive "
                                             "runs so the SDK can manage conversation history.",
        "Streaming agent events": "Start a streamed run and consume the asynchronous event "
                                  "iterator to display progress and handle completion.",
        "Tracing and observability": "Choose whether traces may be exported. Disable tracing "
                                     "before a run when the data-handling policy requires it.",
    },
    "copilot-sdk": {
        "Python client and runtime": "Construct a CopilotClient with a mode appropriate for "
                                     "your application. Starting it initializes the runtime.",
    },
    "claude-agent-sdk-python": {
        "Agent configuration and permissions": "Set ClaudeAgentOptions before starting the agent; "
                                             "review available tools and enforce a permission policy.",
    },
}
for sdk_id, descriptions in _STARTER_USAGE.items():
    GUIDES[sdk_id] = tuple(
        replace(topic, usage=descriptions[topic.title]) if topic.title in descriptions else topic
        for topic in GUIDES[sdk_id]
    )

_TOPIC_GROUPS = {
    "Function tools": "Tools and integrations",
    "Multi-agent handoffs": "Agents and coordination",
    "Sessions and conversation history": "Sessions and conversations",
    "Streaming agent events": "Sessions and conversations",
    "Streaming responses": "Sessions and conversations",
    "Tracing and observability": "Usage and diagnostics",
}


def topics_for(sdk_id: str) -> tuple[SdkTopic, ...]:
    """Return only the reviewed topics for the exact SDK identifier."""
    return GUIDES.get(sdk_id, ())


def groups_for(sdk_id: str) -> tuple[tuple[str, tuple[SdkTopic, ...]], ...]:
    """Group available topics without mixing providers or implying full coverage."""
    groups: dict[str, list[SdkTopic]] = {}
    for topic in topics_for(sdk_id):
        group = _TOPIC_GROUPS.get(topic.title, topic.group)
        if sdk_id == "copilot-sdk" and topic.title == "Python client and runtime":
            group = "Fundamentals and setup"
        groups.setdefault(group, []).append(topic)
    return tuple((name, tuple(topics)) for name, topics in groups.items())
