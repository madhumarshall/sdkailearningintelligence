"""Source-reviewed public Python SDK entry points, not an exhaustive source inventory."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ModuleGuide:
    name: str
    kind: str
    purpose: str
    usage: str
    example: str
    requirements: str
    source: str


MCP_SOURCE = "https://py.sdk.modelcontextprotocol.io/"
OPENAI_SOURCE = (
    "https://github.com/openai/openai-python/blob/"
    "3098933be4ed4bd7fb4f7261679a8fc5c4fe8f26/api.md"
)

MCP_MODULES = (
    ModuleGuide("mcp", "Python package",
        "Main entry point for MCP clients and protocol types.",
        "Create a Client and enter its async context to connect. This fragment needs a running server.",
        '''from mcp import Client

async def list_server_tools():
    async with Client("http://localhost:8000/mcp") as client:
        tools = await client.list_tools()
        return [tool.name for tool in tools.tools]''',
        "MCP Python SDK 2.x; a trusted server on localhost. A remote server needs authentication and TLS.",
        MCP_SOURCE + "client/"),
    ModuleGuide("mcp.server", "Python package",
        "Provides the high-level server used to publish MCP tools, resources and prompts.",
        "Create an MCPServer and register functions; serve it with the MCP CLI.",
        '''from mcp.server import MCPServer

mcp = MCPServer("Calculator")

@mcp.tool()
def multiply(a: int, b: int) -> int:
    """Multiply two integers."""
    return a * b''',
        "MCP Python SDK 2.x and CLI extra; save as server.py and run mcp dev server.py. Inspector needs Node.js.",
        MCP_SOURCE + "servers/tools/"),
    ModuleGuide("mcp.client", "Python package",
        "Contains client, session, context and cache interfaces for interacting with MCP servers.",
        "Use Client as an asynchronous context manager; pass a trusted server URL or a local server for tests.",
        '''from mcp.client import Client

async def list_tools(server_url: str):
    async with Client(server_url) as client:
        result = await client.list_tools()
        return [tool.name for tool in result.tools]''',
        "MCP Python SDK 2.x and a trusted server. Connecting sends requests to that server.",
        MCP_SOURCE + "client/"),
    ModuleGuide("mcp.client.stdio", "Python module",
        "Defines the stdio transport for a client to launch and communicate with a local server process.",
        "Pass StdioServerParameters to Client; entering the client starts the subprocess.",
        '''from mcp import Client, StdioServerParameters

params = StdioServerParameters(command="python", args=["server.py"])
client = Client(params)''',
        "MCP Python SDK 2.x and a trusted local server.py. Construction does not start the process.",
        MCP_SOURCE + "client/transports/"),
    ModuleGuide("mcp.client.streamable_http", "Python module",
        "Implements the Streamable HTTP client transport for remote MCP servers.",
        "Usually pass a URL directly to Client; construct the transport explicitly for advanced configuration.",
        '''from mcp import Client
from mcp.client.streamable_http import streamable_http_client

transport = streamable_http_client("http://localhost:8000/mcp")
client = Client(transport)''',
        "MCP Python SDK 2.x. This only constructs a client; use TLS and authentication for remote servers.",
        MCP_SOURCE + "client/transports/"),
    ModuleGuide("mcp.types", "Python package",
        "Contains MCP protocol request, result and content types; v2 mirrors the separate mcp_types package.",
        "Use the typed objects when working with the low-level protocol or inspecting results.",
        '''from mcp.types import TextContent

content = TextContent(type="text", text="Hello from an MCP tool")
print(content.text)''',
        "MCP Python SDK 2.x. The standalone mcp-types package can be used without the full transport stack.",
        MCP_SOURCE + "api/mcp_types/"),
    ModuleGuide("mcp.server.lowlevel", "Python package",
        "Supports lower-level server handlers where the application manages protocol types and schemas.",
        "Use mcp.server.Server for custom protocol handling when the high-level server is insufficient.",
        '''from mcp.server import Server

server = Server("Custom protocol server")''',
        "MCP Python SDK 2.x. This only constructs a server; handlers and a transport are still required.",
        MCP_SOURCE + "advanced/low-level-server/"),
    ModuleGuide("mcp.shared.exceptions", "Python module",
        "Contains MCPError and related exceptions used to report protocol failures.",
        "Catch specific MCP exceptions at the boundary, report errors, and decide whether retry is appropriate.",
        '''from mcp import MCPError

async def get_tools(client):
    try:
        return await client.list_tools()
    except MCPError as error:
        raise RuntimeError("MCP tool discovery failed") from error''',
        "MCP Python SDK 2.x; get_tools expects a connected client.",
        MCP_SOURCE + "servers/handling-errors/"),
)

_OPENAI_REQUIREMENTS = (
    "Install openai in your application environment and set OPENAI_API_KEY securely. "
    "Replace YOUR_MODEL or IDs; calls use the network, can incur charges, and send data to OpenAI."
)
OPENAI_MODULES = (
    ModuleGuide("openai.OpenAI", "Python client",
        "Synchronous entry point for the OpenAI API.",
        "Construct the client in your application; use its resource attributes to call the API.",
        '''from openai import OpenAI

client = OpenAI()
response = client.responses.create(model="YOUR_MODEL", input="Explain an SDK.")
print(response.output_text)''', _OPENAI_REQUIREMENTS, OPENAI_SOURCE),
    ModuleGuide("client.responses", "Client API resource",
        "Creates and manages model responses, including text and supported tool workflows.",
        "Use responses.create with a model available to your account.",
        '''response = client.responses.create(model="YOUR_MODEL", input="Summarize this document.")
print(response.output_text)''',
        "Fragment assumes an existing OpenAI client. " + _OPENAI_REQUIREMENTS, OPENAI_SOURCE),
    ModuleGuide("client.embeddings", "Client API resource",
        "Converts input into vectors that an application can use for similarity search.",
        "Generate embeddings and store them in a separate compatible index.",
        '''result = client.embeddings.create(model="YOUR_EMBEDDING_MODEL", input="Example text")
vector = result.data[0].embedding
print(len(vector))''',
        "Fragment assumes an existing OpenAI client. " + _OPENAI_REQUIREMENTS, OPENAI_SOURCE),
    ModuleGuide("client.vector_stores", "Client API resource",
        "Manages OpenAI-hosted vector stores used for document retrieval.",
        "List existing stores and use an authorized store with a retrieval workflow.",
        '''for store in client.vector_stores.list():
    print(store.id, store.name)''',
        "Fragment assumes an existing OpenAI client. Listing exposes account metadata. "
        + _OPENAI_REQUIREMENTS, OPENAI_SOURCE),
    ModuleGuide("client.files", "Client API resource",
        "Manages files uploaded to OpenAI for supported API workflows.",
        "List existing files before connecting an approved file to another API feature.",
        '''for file in client.files.list():
    print(file.id, file.filename)''',
        "Fragment assumes an existing OpenAI client. File metadata can be sensitive. "
        + _OPENAI_REQUIREMENTS, OPENAI_SOURCE),
    ModuleGuide("client.models", "Client API resource",
        "Lists and retrieves models exposed to the API account.",
        "List model IDs before selecting a model for your application.",
        '''for model in client.models.list():
    print(model.id)''',
        "Fragment assumes an existing OpenAI client. " + _OPENAI_REQUIREMENTS, OPENAI_SOURCE),
    ModuleGuide("client.moderations", "Client API resource",
        "Classifies potentially harmful text or image content using supported moderation models.",
        "Check approved input before application-specific review or policy decisions.",
        '''result = client.moderations.create(model="YOUR_MODERATION_MODEL", input="Example input")
print(result.results[0].flagged)''',
        "Fragment assumes an existing OpenAI client. " + _OPENAI_REQUIREMENTS, OPENAI_SOURCE),
    ModuleGuide("client.chat.completions", "Client API resource",
        "Provides the Chat Completions interface; it is separate from the Responses interface.",
        "Provide a list of role-tagged messages and inspect the returned choices.",
        '''result = client.chat.completions.create(
    model="YOUR_MODEL",
    messages=[{"role": "user", "content": "Explain a vector."}],
)
print(result.choices[0].message.content)''',
        "Fragment assumes an existing OpenAI client. " + _OPENAI_REQUIREMENTS, OPENAI_SOURCE),
)

MODULES = {"mcp-python": MCP_MODULES, "openai-python": OPENAI_MODULES}

_TOPIC_COMPONENTS = {
    "anthropic-python": (
        ("anthropic.Anthropic", "Python client", "Installation and authentication"),
        ("client.messages", "Client API resource", "Messages API"),
        ("client.models", "Client API resource", "Model discovery"),
        ("client.messages.batches", "Client API resource", "Message batches"),
    ),
    "openai-agents-python": (
        ("agents.Agent / agents.Runner", "Python SDK APIs", "Agents and execution"),
        ("agents.decorators.tool", "Python SDK API", "Function tools"),
        ("agents.SQLiteSession", "Python SDK API", "Sessions and conversation history"),
        ("agents.set_tracing_disabled", "Python SDK API", "Tracing and observability"),
    ),
}


def modules_for(sdk_id: str) -> tuple[ModuleGuide, ...]:
    if sdk_id in MODULES:
        return MODULES[sdk_id]
    if sdk_id not in _TOPIC_COMPONENTS:
        return ()
    from sdkaiintelligence.sdk_guides import topics_for

    topics = {topic.title: topic for topic in topics_for(sdk_id)}
    return tuple(
        ModuleGuide(
            name, kind, topics[title].description,
            topics[title].integration or topics[title].description,
            topics[title].example,
            " ".join(filter(None, (topics[title].requirements, topics[title].cautions))),
            topics[title].source,
        )
        for name, kind, title in _TOPIC_COMPONENTS[sdk_id]
    )
