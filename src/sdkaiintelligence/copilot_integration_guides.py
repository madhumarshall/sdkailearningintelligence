"""Original integration notes based on the linked Copilot SDK documentation."""

from dataclasses import dataclass


@dataclass(frozen=True)
class IntegrationGuide:
    architecture: str
    integration: str
    api: str
    example: str
    expected: str
    cautions: str
    requirements: str


COPILOT_INTEGRATIONS: dict[str, IntegrationGuide] = {
    "The agent loop": IntegrationGuide(
        architecture=(
            "Your application -> SDK session -> Copilot runtime -> model. The SDK "
            "transports requests and events; the runtime manages the loop. The model "
            "may request tools. Their results are added to the conversation and the "
            "runtime calls the model again until it finishes."
        ),
        integration=(
            "1. Create a client and a session using an explicit client mode and your "
            "application's permission policy.\n"
            "2. Subscribe to session events before sending a prompt if your UI needs progress.\n"
            "3. Call send_and_wait for a response after the session becomes idle. "
            "Handle errors and timeouts in your application.\n"
            "4. Return the assistant message to the caller; retain the session ID "
            "if you need to resume the conversation."
        ),
        api="CopilotClient.create_session, session.on, session.send_and_wait, AssistantMessageData",
        example='''from copilot.session_events import AssistantMessageData

async def answer(session, question):
    # session is already configured with the application's permission policy.
    unsubscribe = session.on(lambda event: print("event:", event.type))
    try:
        response = await session.send_and_wait(question)
        if response is None or not isinstance(response.data, AssistantMessageData):
            raise RuntimeError("No assistant message was returned")
        return response.data.content
    finally:
        unsubscribe()''',
        expected=(
            "Calling answer(session, 'Explain this project') reports session events "
            "and returns the assistant's text. The model may request tools; it is "
            "not guaranteed to do so."
        ),
        cautions=(
            "session.idle means processing stopped, not that the business task succeeded; "
            "session.task_complete is optional. A turn is one model call in the loop; "
            "compaction can make additional model calls. Multiple requested tools can "
            "run concurrently, so protect shared state inside handlers."
        ),
        requirements=(
            "Python example fragment: install microsoft-copilot-sdk, authenticate, "
            "start the runtime and supply an existing configured session. This makes "
            "model requests and may run permitted tools, use the network and incur charges."
        ),
    ),
    "Streaming events": IntegrationGuide(
        architecture=(
            "The runtime emits session events to your application. Streaming adds "
            "transient message deltas; complete messages and tool results are persisted "
            "events. Transient deltas are not replayed when a session resumes."
        ),
        integration=(
            "1. Create the session with events={'streaming': True}.\n"
            "2. Register session.on before sending the prompt.\n"
            "3. Append assistant message deltas to the current UI response. "
            "Use idle and error signals to manage request state.\n"
            "4. Remove the subscription when no longer needed."
        ),
        api="session.on, SessionEventType.ASSISTANT_MESSAGE_DELTA, SessionEventType.SESSION_IDLE",
        example='''from copilot.session_events import SessionEventType

def stream_to_ui(session, append_text):
    def handle(event):
        if event.type == SessionEventType.ASSISTANT_MESSAGE_DELTA:
            append_text(event.data.delta_content)
        elif event.type == SessionEventType.SESSION_IDLE:
            print("Response processing stopped")

    return session.on(handle)''',
        expected="Each text delta is passed to append_text; idle reports that processing stopped.",
        cautions=(
            "Enable streaming at session creation. Do not treat deltas as durable history; "
            "handle errors separately. A late subscription can miss early events."
        ),
        requirements=(
            "Python fragment requires a configured streaming-enabled session and a UI "
            "callback. Sending a prompt can call a model and permitted tools."
        ),
    ),
    "MCP servers": IntegrationGuide(
        architecture=(
            "Your session exposes MCP tools to the model through the Copilot runtime. "
            "A local server communicates over standard input/output; a remote server "
            "uses HTTP or SSE. Tool results become context for subsequent model turns."
        ),
        integration=(
            "1. Provision a trusted MCP server and confirm its real tool names.\n"
            "2. Add its configuration under mcp['servers'] during session creation.\n"
            "3. Limit exposed tools and apply a least-privilege permission policy.\n"
            "4. Send a task and handle permission requests, tool failures and the response."
        ),
        api="CopilotClient.create_session(mcp=...), mcp['servers'], local server tools",
        example='''async def create_docs_session(client, permissions):
    mcp = {
        "servers": {
            "docs": {
                "type": "local",
                "command": "python",
                "args": ["./trusted_docs_server.py"],
                "tools": ["read_docs"],
            }
        }
    }
    return await client.create_session(model="auto", permissions=permissions, mcp=mcp)''',
        expected=(
            "The created session can offer read_docs from the configured server. "
            "A model may choose whether to call that tool."
        ),
        cautions=(
            "The server path and tool name are placeholders, not bundled software. "
            "MCP can execute code and access data. Trust the server, scope its "
            "credentials and review tool permissions. MCP support is evolving."
        ),
        requirements=(
            "Python fragment requires a started client, an application-defined "
            "permission policy and an actual compatible MCP server."
        ),
    ),
    "Custom tools": IntegrationGuide(
        architecture=(
            "A tool definition gives the model a name, description and parameter schema; "
            "the SDK invokes your handler if the runtime requests that tool. Its result "
            "is returned to the model for another turn."
        ),
        integration=(
            "1. Define a typed parameter model and an async handler.\n"
            "2. Decorate the handler with define_tool and add it to "
            "tools['definitions'] when creating the session.\n"
            "3. Start with read-only tools and validate inputs and authorization in "
            "the handler; process tool errors explicitly."
        ),
        api="copilot.tools.define_tool, pydantic.BaseModel, create_session(tools=...)",
        example='''from copilot.tools import define_tool
from pydantic import BaseModel

class TopicRequest(BaseModel):
    topic: str

@define_tool(description="Look up a short explanation of an SDK topic")
async def lookup_topic(params: TopicRequest) -> dict:
    topics = {"session": "A session keeps a conversation's context."}
    if params.topic not in topics:
        return {"error": "Unknown topic"}
    return {"topic": params.topic, "description": topics[params.topic]}

async def create_tutor_session(client, permissions):
    return await client.create_session(
        model="auto",
        permissions=permissions,
        tools={"definitions": [lookup_topic]},
    )''',
        expected=(
            "The session offers lookup_topic. If the model requests topic='session', "
            "the handler returns a small dictionary; other topics return an error."
        ),
        cautions=(
            "A model chooses whether to request a tool. Never trust model-supplied "
            "arguments for authorization. Tools with side effects need explicit "
            "permission and concurrency controls."
        ),
        requirements=(
            "Python fragment requires microsoft-copilot-sdk, pydantic, a started client "
            "and an application-defined permission policy. No real database is accessed."
        ),
    ),
    "Session persistence": IntegrationGuide(
        architecture=(
            "The runtime associates conversation history and tool state with a session "
            "ID and persists state after the first handled message. A later client can "
            "resume that ID when it can access the same session storage."
        ),
        integration=(
            "1. Give each application conversation a unique session_id.\n"
            "2. Send the first message and store the ID with the authenticated user.\n"
            "3. On a later request, authorize access to that ID, start a client with "
            "access to its storage, and call resume_session.\n"
            "4. Reapply required permission and session configuration on resume."
        ),
        api="client.create_session(session_id=...), client.resume_session, session.session_id",
        example='''async def begin(client, permissions, session_id):
    session = await client.create_session(
        session_id=session_id, model="auto", permissions=permissions
    )
    await session.send_and_wait("Remember that this project uses Python.")
    return session.session_id

async def continue_session(client, permissions, session_id):
    session = await client.resume_session(session_id, permissions=permissions)
    return await session.send_and_wait("What language does this project use?")''',
        expected=(
            "After begin has handled a message, continue_session resumes that conversation "
            "and asks a follow-up. The actual answer is model-dependent."
        ),
        cautions=(
            "A session ID is not authorization. Isolate storage and remembered permissions "
            "between users or tenants. Do not assume transient streaming events are replayed."
        ),
        requirements=(
            "Python fragments require started clients, approved permission callbacks and "
            "shared session storage. Calls contact a model and may incur charges."
        ),
    ),
    "Hooks": IntegrationGuide(
        architecture=(
            "A hook is a callback at a session lifecycle point. Pre-tool hooks run "
            "before a tool, post-tool hooks after a successful tool result, and separate "
            "failure hooks handle tool failures."
        ),
        integration=(
            "1. Implement only the callbacks you need.\n"
            "2. Pass them in hooks['handlers'] during create or resume.\n"
            "3. Returning None leaves the default behavior unchanged. "
            "Use documented decision outputs only when intentionally changing behavior.\n"
            "4. Keep audit data minimal and never log secrets or full prompts by default."
        ),
        api="create_session(hooks={'handlers': ...}), on_session_start, on_pre_tool_use",
        example='''async def session_started(input_data, invocation):
    print("A session started")
    return None

async def create_observed_session(client, permissions):
    return await client.create_session(
        model="auto",
        permissions=permissions,
        hooks={"handlers": {"on_session_start": session_started}},
    )''',
        expected="The start callback reports the lifecycle event without approving or modifying a tool call.",
        cautions=(
            "Hooks can change execution and may expose sensitive data. This callback is "
            "not a permission policy. Repository hooks need workspace trust."
        ),
        requirements="Python fragment requires a started client and a separately configured permission policy.",
    ),
    "Custom agents": IntegrationGuide(
        architecture=(
            "A parent session can delegate to a named specialist with its own prompt "
            "and tool list. The specialist runs as a sub-agent, and lifecycle events "
            "are visible to the parent session."
        ),
        integration=(
            "1. Define a name, focused description, prompt and restricted tool list.\n"
            "2. Supply definitions under agents when creating the session.\n"
            "3. Handle sub-agent events and results in the parent application.\n"
            "4. Configure the separate built-in-agent allowlist when necessary."
        ),
        api="create_session(agents={'definitions': ...}), agents['included_builtin_agents']",
        example='''async def create_research_session(client, permissions):
    agents = {
        "definitions": [{
            "name": "sdk_researcher",
            "description": "Explains SDK source code without modifying files",
            "prompt": "Explain the requested code. Do not modify files.",
            "tools": ["grep", "glob", "view"],
        }],
        "included_builtin_agents": [],
    }
    return await client.create_session(
        model="auto", permissions=permissions, agents=agents
    )''',
        expected=(
            "The session has one named custom agent; built-in sub-agents are excluded. "
            "Automatic delegation is model/runtime dependent."
        ),
        cautions=(
            "The built-in allowlist does not disable custom agents. Confirm tool names "
            "and access in your runtime. An instruction alone is not an authorization boundary."
        ),
        requirements="Python fragment requires a started client and a suitable permission policy.",
    ),
    "Skills": IntegrationGuide(
        architecture=(
            "A skill is a named directory containing SKILL.md instructions. The runtime "
            "discovers skills from configured directories and can inject their content "
            "into the session context."
        ),
        integration=(
            "1. Create a trusted skill directory with a SKILL.md describing its purpose "
            "and instructions.\n"
            "2. Configure its parent directory using skills['directories'].\n"
            "3. Optionally exclude names using skills['disabled_skills']; send a task "
            "that can benefit from the skill."
        ),
        api="create_session(skills={'directories': ..., 'disabled_skills': ...})",
        example='''async def create_skilled_session(client, permissions):
    return await client.create_session(
        model="auto",
        permissions=permissions,
        skills={"directories": ["./team_skills"], "disabled_skills": []},
    )''',
        expected=(
            "The runtime searches team_skills for skill directories. For example, "
            "team_skills/sdk-review/SKILL.md can describe a review workflow."
        ),
        cautions=(
            "The path is a placeholder and must exist. Treat skill instructions as "
            "trusted configuration; a skill does not itself enforce tool permissions."
        ),
        requirements="Python fragment requires a started client, a permission policy and a local skill directory.",
    ),
    "Session limits": IntegrationGuide(
        architecture=(
            "A session can set a soft AI Credits budget and a per-request model-turn "
            "limit. These measure different things: credits bound spending approximately; "
            "turns limit the number of logical model calls in a request."
        ),
        integration=(
            "1. Set execution['limits']['max_ai_credits'] when creating or resuming.\n"
            "2. Optionally set execution['max_tool_turns'] for each new request.\n"
            "3. Monitor budget and session.error events and report limit failures "
            "rather than treating them as successful answers."
        ),
        api="create_session(execution=...), max_ai_credits, max_tool_turns",
        example='''async def create_bounded_session(client, permissions):
    return await client.create_session(
        model="auto",
        permissions=permissions,
        execution={"limits": {"max_ai_credits": 30}, "max_tool_turns": 4},
    )''',
        expected=(
            "The session has a 30-credit soft cap and up to four logical model "
            "turns per new request; hitting a turn limit can produce session.error."
        ),
        cautions=(
            "The credits limit is checked after calls, so one response can exceed it; "
            "the documented minimum is 30. A turn limit includes a text-only turn and "
            "does not prevent tools requested on the final allowed turn from running."
        ),
        requirements="Python fragment requires a started client and a suitable permission policy.",
    ),
    "Steering and queueing": IntegrationGuide(
        architecture=(
            "When a session is busy, immediate mode requests a course correction; "
            "enqueue mode waits for earlier work and processes follow-ups in order. "
            "A send acknowledgement confirms acceptance, not completion."
        ),
        integration=(
            "1. Send the initial task using session.send.\n"
            "2. Send a correction with mode='immediate', or a later task with "
            "mode='enqueue'.\n"
            "3. Monitor session events for completion and errors rather than "
            "assuming send means the work is finished."
        ),
        api="session.send(prompt, mode='immediate' | 'enqueue')",
        example='''async def add_followup(session):
    await session.send("Explain the architecture.")
    await session.send("Focus on the session lifecycle.", mode="immediate")
    await session.send("Then summarize the integration steps.", mode="enqueue")''',
        expected="The correction is offered during ongoing work; the summary is queued for later.",
        cautions=(
            "Immediate delivery is best effort. It cannot undo a tool call already "
            "under way and may become a queued message if the turn has finished. "
            "Do not blindly resend an accepted message."
        ),
        requirements="Python fragment requires an existing session; sends may use a model and permitted tools.",
    ),
    "Changing tools": IntegrationGuide(
        architecture=(
            "The experimental session.tools.set RPC replaces the complete set of "
            "client-supplied tools for a live session. It does not replace built-in, "
            "MCP, plugin or other clients' tools."
        ),
        integration=(
            "1. Create a session and define tools using the same API as session creation.\n"
            "2. Call set_tools with the complete replacement list.\n"
            "3. Pass an empty list to remove this client's tools. Handle unsupported "
            "runtime versions and replacement errors."
        ),
        api="session.set_tools(tool_list)",
        example='''async def switch_to_read_only(session, read_tool):
    await session.set_tools([read_tool])

async def remove_client_tools(session):
    await session.set_tools([])''',
        expected="The first call replaces this client's tools; the second removes them.",
        cautions=(
            "Experimental; align the SDK and runtime versions. Removing client tools "
            "does not disable built-in, MCP, plugin or other clients' tools."
        ),
        requirements="Python fragment requires an existing compatible session and a defined, trusted read_tool.",
    ),
    "Image input": IntegrationGuide(
        architecture=(
            "The runtime reads a file attachment and sends its image data to a "
            "vision-capable model. Blob attachments instead carry base64 data directly."
        ),
        integration=(
            "1. Select a model with vision support.\n"
            "2. Supply an absolute image path using an attachment of type 'file'.\n"
            "3. Subscribe to response events or wait for the result, and handle "
            "invalid files and model errors."
        ),
        api="session.send(prompt, attachments=[{'type': 'file', 'path': ...}])",
        example='''async def describe_image(session, absolute_image_path):
    return await session.send(
        "Explain the architecture shown in this image.",
        attachments=[{"type": "file", "path": absolute_image_path}],
    )''',
        expected="The send call accepts a prompt with an image attachment and returns a message identifier.",
        cautions=(
            "The image is sent to a model. Obtain authorization and remove sensitive "
            "information before sending; the model must support vision."
        ),
        requirements="Python fragment requires an existing session and an absolute path to an authorized image.",
    ),
    "Usage and billing": IntegrationGuide(
        architecture=(
            "The runtime emits per-model-call assistant.usage events. Other RPCs "
            "report session totals and account quota; some are experimental. "
            "Live usage events are transient and are not replayed on resume."
        ),
        integration=(
            "1. Create a session with events={'streaming': True}.\n"
            "2. Subscribe to assistant usage events before sending a request.\n"
            "3. Record only the needed fields and distinguish missing values from zero.\n"
            "4. Use the separate session metrics or account quota APIs when their "
            "scope matches the question."
        ),
        api="SessionEventType.ASSISTANT_USAGE, session.on, session.usage.getMetrics (experimental)",
        example='''from copilot.session_events import SessionEventType

def observe_usage(session, record):
    def handle(event):
        if event.type == SessionEventType.ASSISTANT_USAGE:
            data = event.data
            record({"model": data.model, "input_tokens": data.input_tokens,
                    "output_tokens": data.output_tokens, "cost": data.cost})
    return session.on(handle)''',
        expected="Each usage event is passed to the application callback without replacing missing values with zero.",
        cautions=(
            "Input tokens already include cached tokens; do not add them again. "
            "A per-call cost multiplier is not necessarily a currency amount. "
            "Experimental RPCs require compatible SDK and runtime versions."
        ),
        requirements="Python fragment requires an existing streaming-enabled session and a record callback.",
    ),
    "Client info": IntegrationGuide(
        architecture=(
            "Client identity is sent during the runtime connection handshake to "
            "attribute activity to an application and, optionally, an integration."
        ),
        integration=(
            "1. Decide whether this is a distinct application; leave client info "
            "unset for an ordinary one-off script.\n"
            "2. Supply an application name and version when creating CopilotClient.\n"
            "3. Start the client and manage its lifecycle in your application."
        ),
        api="CopilotClient(mode=..., client_info=...)",
        example='''from copilot import CopilotClient

client = CopilotClient(
    mode="coding-agent",
    client_info={"application_name": "sdk-tutor", "application_version": "1.0.0"},
)''',
        expected="Client construction records the supplied identity for the connection; it does not start the client.",
        cautions=(
            "Attribution is advisory and changes request identity as well as telemetry "
            "attribution. Do not put user data, credentials or sensitive values in these fields."
        ),
        requirements="Install microsoft-copilot-sdk. Choose mode='empty' for multi-user servers.",
    ),
    "Fleet mode": IntegrationGuide(
        architecture=(
            "A parent session coordinates independent sub-agents and combines their "
            "results. The runtime's fleet pattern uses task dispatch and shared todo "
            "coordination, not implicit shared conversational memory."
        ),
        integration=(
            "1. Split a task into independent, bounded workstreams.\n"
            "2. Explicitly start fleet with a prompt describing the desired work.\n"
            "3. Observe sub-agent lifecycle events, failures and completion before "
            "presenting the combined result."
        ),
        api="copilot.rpc.FleetStartRequest, session.rpc.fleet.start",
        example='''from copilot.rpc import FleetStartRequest

async def start_review(session):
    result = await session.rpc.fleet.start(
        FleetStartRequest(prompt="Review the API and documentation independently.")
    )
    if not result.started:
        raise RuntimeError("Fleet mode did not start")
    return result''',
        expected="The call requests fleet startup; started does not mean the workers have completed.",
        cautions=(
            "Experimental API: align SDK and runtime versions. Parallel agents can "
            "consume additional resources and use permitted tools. Avoid overlapping "
            "edits or tasks with unresolved dependencies."
        ),
        requirements="Python fragment requires an existing session and explicit permission to start parallel work.",
    ),
    "Multi-tenancy and isolation": IntegrationGuide(
        architecture=(
            "The application authenticates users and maps each request to an isolated "
            "session. In shared servers, empty mode disables ambient CLI-style "
            "capabilities by default; the application must opt in to what it needs."
        ),
        integration=(
            "1. Construct the shared-server client with mode='empty'.\n"
            "2. Authenticate and authorize each user in your application.\n"
            "3. Create a unique session per user/task, supply scoped credentials and "
            "explicit tools, and isolate session storage and remembered permissions.\n"
            "4. Enforce access checks on every resume and tool invocation."
        ),
        api="CopilotClient(mode='empty'), create_session(session_id=..., github=..., tools=...)",
        example='''from copilot import CopilotClient

def make_server_client():
    return CopilotClient(mode="empty")

async def create_user_session(client, user_token, session_id, permissions):
    return await client.create_session(
        session_id=session_id,
        model="auto",
        github={"token": user_token},
        permissions=permissions,
    )''',
        expected="A client is configured for empty mode; the session uses the caller-supplied identity and ID.",
        cautions=(
            "Empty mode alone is not tenant isolation. Never log tokens; use approved "
            "short-lived per-user credentials and independently isolate storage and "
            "authorization. Avoid coding-agent mode for shared servers."
        ),
        requirements="Python fragments require a started client, application authentication and a permission policy.",
    ),
    "Citations": IntegrationGuide(
        architecture="The runtime sends citable input to the provider and may receive citation metadata "
                     "on an assistant message. Availability depends on the provider and input.",
        integration="1. Enable citations when creating or resuming a session.\n"
                    "2. Supply approved citable source material.\n"
                    "3. Read the optional citations on assistant message events and render the references.",
        api="CopilotClient.create_session(inference={'enable_citations': True})",
        example='''async def make_cited_session(client, permissions):
    return await client.create_session(
        permissions=permissions,
        inference={"enable_citations": True},
    )''',
        expected="Creates a session that requests citations; a given response may have none.",
        cautions="Citations are experimental, provider support varies, and references are not guaranteed. "
                 "Check cited material and enforce access controls.",
        requirements="Python fragment requires a started Copilot SDK client and an explicit permission policy. "
                     "Subsequent model requests can send data and incur charges.",
    ),
    "Plugin directories": IntegrationGuide(
        architecture="A trusted plugin directory groups capabilities such as skills or MCP configuration "
                     "for discovery by a spawned runtime.",
        integration="1. Prepare and review a supported plugin directory.\n"
                    "2. Pass its path to a spawned stdio runtime using --plugin-dir.\n"
                    "3. Start the client only after reviewing the plugin's capabilities.",
        api="SpawnedStdioRuntimeConnection(args=...), CopilotClient(runtime=...)",
        example='''from copilot import CopilotClient, SpawnedStdioRuntimeConnection

runtime = SpawnedStdioRuntimeConnection(args=("--plugin-dir", "YOUR_TRUSTED_PLUGIN"))
client = CopilotClient(mode="coding-agent", runtime=runtime)''',
        expected="Constructs client configuration; the runtime is not started by this fragment.",
        cautions="Plugins can include tools and other executable capabilities. Trust and review the "
                 "directory before starting the runtime; loading does not grant authorization.",
        requirements="Install microsoft-copilot-sdk and replace YOUR_TRUSTED_PLUGIN with an approved plugin path.",
    ),
    "OpenTelemetry": IntegrationGuide(
        architecture="The SDK configures telemetry on an owned runtime and propagates trace context "
                     "between the application and runtime.",
        integration="1. Choose an approved OTLP collector.\n"
                    "2. Configure the client before starting its owned runtime.\n"
                    "3. Review exported fields and verify traces in the collector.",
        api="CopilotClient(observability={'telemetry': ...})",
        example='''from copilot import CopilotClient

client = CopilotClient(
    mode="coding-agent",
    observability={"telemetry": {
        "otlp_endpoint": "http://localhost:4318",
        "capture_content": False,
    }},
)''',
        expected="Configures a client to export telemetry after its runtime starts; no request is sent yet.",
        cautions="Telemetry can contain sensitive metadata. Use an approved collector and protect "
                 "network traffic. This configuration is rejected when attaching to an existing runtime server.",
        requirements="Install microsoft-copilot-sdk and use a trusted collector. The example uses a local endpoint.",
    ),
    "Remote sessions": IntegrationGuide(
        architecture="The runtime exports session history to Mission Control so the user can view it "
                     "on GitHub web or mobile.",
        integration="1. Authenticate an eligible user and create a local session.\n"
                    "2. Enable export mode for that session and present the returned URL securely.\n"
                    "3. Disable export when sharing is no longer needed.",
        api="RemoteEnableRequest, RemoteSessionMode.EXPORT, session.rpc.remote.enable/disable",
        example='''from copilot.rpc import RemoteEnableRequest, RemoteSessionMode

async def enable_history_export(session):
    result = await session.rpc.remote.enable(
        RemoteEnableRequest(mode=RemoteSessionMode.EXPORT)
    )
    return result.url

async def stop_history_export(session):
    await session.rpc.remote.disable()''',
        expected="The first function enables read-only history export and returns a URL; the second stops it.",
        cautions="This API is experimental and exports potentially sensitive session history. "
                 "Export mode is not remote steering. Share the URL only with authorized users.",
        requirements="Python fragment requires a configured local session, authenticated GitHub identity "
                     "and explicit authorization to share its history.",
    ),
    "Cloud sessions": IntegrationGuide(
        architecture="A session is created for a GitHub-hosted worker rather than executing the task locally.",
        integration="1. Confirm cloud-agent access, GitHub authentication and organization policy.\n"
                    "2. Supply repository context and a scoped permission policy.\n"
                    "3. Create the session and send work only after it connects.",
        api="CloudSessionOptions, CloudSessionRepository, client.create_session",
        example='''from copilot import CloudSessionOptions, CloudSessionRepository

async def make_cloud_session(client, permissions):
    return await client.create_session(
        permissions=permissions,
        cloud=CloudSessionOptions(
            repository=CloudSessionRepository(
                owner="YOUR_ORG", name="YOUR_REPOSITORY", branch="YOUR_BRANCH",
            )
        ),
    )''',
        expected="Requests a cloud session for the specified repository when the worker connects.",
        cautions="This provisions remote work and can incur charges or expose repository data. "
                 "Confirm authorization, organization policy and tool permissions first.",
        requirements="Requires a started client, cloud-agent entitlement, authentication and an explicit "
                     "permission policy. Replace repository placeholders.",
    ),
    "Bring your own key (BYOK)": IntegrationGuide(
        architecture="A named inference provider is configured on the session independently of GitHub identity.",
        integration="1. Choose an approved provider endpoint and model.\n"
                    "2. Supply the API key securely through the environment and configure a named provider.\n"
                    "3. Create a session with your application's permission policy.",
        api="client.create_session(github=..., inference=...)",
        example='''import os

async def make_byok_session(client, permissions):
    return await client.create_session(
        model="YOUR_MODEL",
        permissions=permissions,
        github={"capi": {"enabled": False}},
        inference={
            "default_provider": "approved",
            "providers": [{
                "name": "approved",
                "type": "openai",
                "base_url": "YOUR_APPROVED_ENDPOINT",
                "wire_api": "responses",
                "api_key": os.environ["FOUNDRY_API_KEY"],
            }],
        },
    )''',
        expected="Configures a session for the named OpenAI-compatible provider.",
        cautions="Never hardcode or log API keys. Verify the endpoint, model, TLS and data-handling "
                 "policy; model requests may incur provider charges.",
        requirements="Python fragment requires a started client, permission policy, an approved compatible "
                     "endpoint and FOUNDRY_API_KEY in the environment. Replace placeholders.",
    ),
    "Server-to-server authentication": IntegrationGuide(
        architecture="An organization-scoped GitHub App installation token identifies automation "
                     "without relying on a signed-in user.",
        integration="1. Configure the GitHub App and organization policy for Copilot requests.\n"
                    "2. Obtain an appropriately scoped, short-lived installation token securely.\n"
                    "3. Supply the token explicitly and disable fallback to a logged-in user.",
        api="CopilotClient(github={'token': ..., 'use_logged_in_user': False})",
        example='''import os
from copilot import CopilotClient

client = CopilotClient(
    mode="coding-agent",
    github={"token": os.environ["INSTALLATION_TOKEN"], "use_logged_in_user": False},
)''',
        expected="Constructs client configuration using the provided token; it does not start the runtime.",
        cautions="Installation tokens expire and grant organizational access. Never print or store the token "
                 "in source; follow least privilege and rotate it securely.",
        requirements="Install microsoft-copilot-sdk and provide an approved installation token in "
                     "INSTALLATION_TOKEN through a secure environment.",
    ),
}
