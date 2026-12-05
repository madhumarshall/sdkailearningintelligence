"""Selected Claude Agent SDK concepts based on the public Python SDK."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sdkaiintelligence.sdk_guides import SdkTopic


_SOURCE = "https://github.com/anthropics/claude-agent-sdk-python/blob/main/README.md"
_REQUIREMENTS = (
    "Install claude-agent-sdk in your application environment and configure an approved "
    "authentication method. Agent requests use the network, may incur charges and can send "
    "prompt or project data. The bundled runtime and tool permissions must be reviewed."
)
_CAUTION = (
    "The default agent toolset can access local capabilities. allowed_tools pre-approves "
    "tools; it does not remove other tools. Review permission mode and explicitly restrict "
    "tools before running against a real project."
)


def claude_agent_guides(topic_type: type["SdkTopic"]) -> tuple["SdkTopic", ...]:
    return (
        topic_type(
            title="One-shot agent query", group="Fundamentals",
            description="A query starts an agent run and yields messages as work progresses.",
            api="claude_agent_sdk.query, ClaudeAgentOptions",
            architecture="Application -> agent runtime -> model and permitted tools -> streamed messages.",
            integration="1. Configure authentication and permissions.\n"
                        "2. Iterate the asynchronous query and process its messages.\n"
                        "3. Handle failures and stop conditions before using the result.",
            example='''import asyncio
from claude_agent_sdk import ClaudeAgentOptions, query

async def main():
    options = ClaudeAgentOptions(max_turns=1)
    async for message in query(prompt="Explain what an SDK is.", options=options):
        print(message)

asyncio.run(main())''',
            expected="Messages from the run are printed; the answer varies.",
            requirements=_REQUIREMENTS, cautions=_CAUTION, source=_SOURCE,
        ),
        topic_type(
            title="Interactive conversations", group="Sessions and conversations",
            description="ClaudeSDKClient maintains a connection for multiple turns of a conversation.",
            api="ClaudeSDKClient.query, ClaudeSDKClient.receive_response",
            architecture="Open client -> send one prompt -> consume its response -> send the next prompt.",
            integration="1. Open a ClaudeSDKClient context.\n"
                        "2. Send each prompt and consume its response before the next turn.\n"
                        "3. Close the context when finished.",
            example='''import asyncio
from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient

async def main():
    options = ClaudeAgentOptions(max_turns=1)
    async with ClaudeSDKClient(options=options) as client:
        for prompt in ("Explain a vector.", "Give a short example."):
            await client.query(prompt)
            async for message in client.receive_response():
                print(message)

asyncio.run(main())''',
            expected="The client prints the messages for each turn.",
            requirements=_REQUIREMENTS, cautions=_CAUTION, source=_SOURCE,
        ),
        topic_type(
            title="Custom in-process MCP tools", group="Tools and integrations",
            description="An application can register Python functions as tools on an in-process MCP server.",
            api="tool, create_sdk_mcp_server, ClaudeAgentOptions.mcp_servers",
            architecture="Agent requests a tool -> SDK MCP server invokes the application function -> result returns to the agent.",
            integration="1. Decorate an async function with its name, description and input schema.\n"
                        "2. Create the in-process server and attach it through mcp_servers.\n"
                        "3. Configure permissions before starting an agent.",
            example='''from claude_agent_sdk import ClaudeAgentOptions, create_sdk_mcp_server, tool

@tool("upper", "Convert text to uppercase", {"text": str})
async def upper(args):
    return {"content": [{"type": "text", "text": args["text"].upper()}]}

server = create_sdk_mcp_server(name="text-tools", tools=[upper])
options = ClaudeAgentOptions(mcp_servers={"text": server})
print(options.mcp_servers)''',
            expected="Constructs the server configuration; it does not start an agent.",
            requirements="Install claude-agent-sdk in your application environment.",
            cautions="Validate tool inputs and authorize side effects. " + _CAUTION, source=_SOURCE,
        ),
        topic_type(
            title="Tool permissions and working directory", group="Security and safety",
            description="Agent options select a working directory and control how requested tools are authorized.",
            api="ClaudeAgentOptions.cwd, disallowed_tools, allowed_tools, permission_mode",
            architecture="Agent requests tool -> configured permission rules decide whether it may run.",
            integration="1. Set cwd to an approved workspace.\n"
                        "2. Explicitly block tools that are not appropriate for the task.\n"
                        "3. Review remaining tools and permission rules before starting the agent.",
            example='''from claude_agent_sdk import ClaudeAgentOptions

options = ClaudeAgentOptions(
    cwd="YOUR_APPROVED_PROJECT",
    disallowed_tools=["Bash", "Write", "Edit"],
    permission_mode="default",
)
print(options.cwd)''',
            expected="Constructs options without starting a runtime.",
            requirements="Install claude-agent-sdk; replace YOUR_APPROVED_PROJECT with an approved path.",
            cautions="Blocking these three tools is not a complete sandbox or a complete tool denylist. "
                     + _CAUTION, source=_SOURCE,
        ),
        topic_type(
            title="Errors and run results", group="Production and reliability",
            description="Runtime startup, connection and execution failures are represented by SDK exceptions.",
            api="CLINotFoundError, CLIConnectionError, ProcessError",
            architecture="Application awaits agent messages -> SDK raises an error if runtime communication fails.",
            integration="1. Catch known SDK failures at the application boundary.\n"
                        "2. Report or log the failure without leaking sensitive content.\n"
                        "3. Decide whether retry is safe for the attempted action.",
            example='''from claude_agent_sdk import CLIConnectionError, ProcessError, query

async def run_task(prompt):
    try:
        async for message in query(prompt=prompt):
            print(message)
    except (CLIConnectionError, ProcessError) as error:
        raise RuntimeError("Agent run failed; inspect runtime status") from error''',
            expected="Failures are surfaced to the caller instead of being treated as success.",
            requirements=_REQUIREMENTS + " The fragment must be called from async application code.",
            cautions="Do not blindly retry runs that may already have caused side effects. " + _CAUTION,
            source=_SOURCE,
        ),
    )
