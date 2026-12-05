"""Selected LangGraph Python workflow concepts."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sdkaiintelligence.sdk_guides import SdkTopic


_GRAPH_SOURCE = "https://docs.langchain.com/oss/python/langgraph/graph-api"


def langgraph_guides(topic_type: type["SdkTopic"]) -> tuple["SdkTopic", ...]:
    return (
        topic_type(
            title="State, nodes and edges", group="Graph fundamentals",
            description="A graph carries shared state through nodes; edges determine which node runs next.",
            api="StateGraph, START, END, add_node, add_edge, compile, invoke",
            usage="Define a state schema, add node functions and edges, compile the graph, then invoke it.",
            example='''from typing import TypedDict
from langgraph.graph import END, START, StateGraph

class State(TypedDict):
    text: str

def normalize(state: State):
    return {"text": state["text"].strip().lower()}

builder = StateGraph(State)
builder.add_node("normalize", normalize)
builder.add_edge(START, "normalize")
builder.add_edge("normalize", END)
graph = builder.compile()
print(graph.invoke({"text": "  Hello SDK  "}))''',
            requirements="Install langgraph in your application environment. This example does not call a model.",
            expected="The resulting state contains the normalized text.",
            cautions="Nodes can perform arbitrary side effects; validate inputs and authorize operations.",
            source=_GRAPH_SOURCE,
        ),
        topic_type(
            title="State reducers", group="Graph fundamentals",
            description="A reducer controls how a node's update is merged into a state field.",
            api="typing.Annotated, StateGraph",
            usage="Annotate a state field with a reducer when updates should combine instead of replace.",
            example='''from operator import add
from typing import Annotated, TypedDict
from langgraph.graph import END, START, StateGraph

class State(TypedDict):
    tags: Annotated[list[str], add]

def tag(state: State):
    return {"tags": ["reviewed"]}

builder = StateGraph(State)
builder.add_node("tag", tag)
builder.add_edge(START, "tag")
builder.add_edge("tag", END)
graph = builder.compile()
print(graph.invoke({"tags": ["draft"]}))''',
            requirements="Install langgraph. This example runs locally without a model.",
            expected="The state combines the draft and reviewed tags.",
            cautions="The default for a state field without a reducer is replacement, not appending.",
            source=_GRAPH_SOURCE,
        ),
        topic_type(
            title="Checkpoints and thread state", group="Memory and persistence",
            description="A checkpointer saves graph state per thread so an application can inspect or resume it.",
            api="InMemorySaver, StateGraph.compile(checkpointer=...), thread_id",
            usage="Compile a graph with a checkpointer and pass a thread ID in the invocation configuration.",
            example='''from typing import TypedDict
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

class State(TypedDict):
    message: str

def add_marker(state: State):
    return {"message": state["message"] + " [processed]"}

builder = StateGraph(State)
builder.add_node("process", add_marker)
builder.add_edge(START, "process")
builder.add_edge("process", END)
graph = builder.compile(checkpointer=InMemorySaver())
config = {"configurable": {"thread_id": "example-thread"}}
print(graph.invoke({"message": "Hello"}, config))
print(graph.get_state(config).values)''',
            requirements="Install langgraph. This example stores checkpoints in process memory only.",
            cautions="In-memory checkpoints are lost on restart. Production storage requires access control, "
                     "retention policies and a suitable persistent checkpointer.",
            source="https://docs.langchain.com/oss/python/langgraph/persistence",
        ),
    )
