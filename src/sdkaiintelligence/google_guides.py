"""Selected concepts for the Google Gen AI Python SDK."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sdkaiintelligence.sdk_guides import SdkTopic


_SOURCE = "https://github.com/googleapis/python-genai/blob/main/README.md"
_REQUIREMENTS = (
    "Install google-genai 3.x in your application environment. Configure GEMINI_API_KEY "
    "securely and replace YOUR_MODEL with a supported model. Calls use the network, "
    "can incur charges and send inputs to Google."
)
_CLIENT = '''from google import genai

client = genai.Client()
'''


def google_guides(topic_type: type["SdkTopic"]) -> tuple["SdkTopic", ...]:
    return (
        topic_type(
            title="Text generation and client", group="Fundamentals",
            description="The Interactions API sends input to a model and returns an interaction containing output.",
            api="genai.Client, client.interactions.create, interaction.output_text",
            usage="Create a client, select an available model, send input and read the output text. "
                  "Close the client when finished.",
            example=_CLIENT + '''
try:
    result = client.interactions.create(model="YOUR_MODEL", input="Explain API clients briefly.")
    print(result.output_text)
finally:
    client.close()''',
            requirements=_REQUIREMENTS, source=_SOURCE,
            cautions="Validate model output before using it for decisions or executing it.",
        ),
        topic_type(
            title="System instructions and generation settings", group="Fundamentals",
            description="System instructions set application context; generation settings control supported output behavior.",
            api="interactions.create(system_instruction=..., generation_config=...)",
            usage="Pass the instruction separately from user input and set an appropriate output-token limit.",
            example=_CLIENT + '''
try:
    result = client.interactions.create(
        model="YOUR_MODEL",
        system_instruction="Explain terms to a beginner.",
        input="What is an embedding?",
        generation_config={"max_output_tokens": 200},
    )
    print(result.output_text)
finally:
    client.close()''',
            requirements=_REQUIREMENTS, source=_SOURCE,
            cautions="Instructions are not an authorization boundary.",
        ),
        topic_type(
            title="Streaming text", group="Sessions and conversations",
            description="Streaming exposes output events as they arrive instead of waiting for a complete response.",
            api="interactions.create(stream=True), event.event_type",
            usage="Request a stream, consume its events and process text deltas. Handle non-text events separately.",
            example=_CLIENT + '''
try:
    stream = client.interactions.create(
        model="YOUR_MODEL", input="Explain streaming in one sentence.", stream=True,
    )
    for event in stream:
        if event.event_type == "step.delta" and event.delta.type == "text":
            print(event.delta.text, end="", flush=True)
    print()
finally:
    client.close()''',
            requirements=_REQUIREMENTS, source=_SOURCE,
            cautions="A stream can fail or end early; do not treat partial output as a complete answer.",
        ),
        topic_type(
            title="Multi-turn interactions", group="Sessions and conversations",
            description="An interaction ID can continue a server-managed conversation across requests.",
            api="interaction.id, previous_interaction_id",
            usage="Save the first interaction ID, pass it to the next request, and resend any required settings.",
            example=_CLIENT + '''
try:
    first = client.interactions.create(model="YOUR_MODEL", input="My project is called Atlas.")
    reply = client.interactions.create(
        model="YOUR_MODEL", input="What is my project called?",
        previous_interaction_id=first.id,
    )
    print(reply.output_text)
finally:
    client.close()''',
            requirements=_REQUIREMENTS, source=_SOURCE,
            cautions="Conversation state can contain sensitive data; isolate users and review retention settings.",
        ),
        topic_type(
            title="Structured JSON output", group="Structured output",
            description="A response schema requests JSON in a defined shape rather than free-form text.",
            api="interactions.create(response_format=...)",
            usage="Provide a JSON schema, parse the returned text and validate it before using the data.",
            example=_CLIENT + '''
import json

schema = {
    "type": "object",
    "properties": {"summary": {"type": "string"}},
    "required": ["summary"],
}
try:
    result = client.interactions.create(
        model="YOUR_MODEL", input="Summarize what an SDK provides.",
        response_format={"type": "text", "mime_type": "application/json", "schema": schema},
    )
    data = json.loads(result.output_text)
    print(data["summary"])
finally:
    client.close()''',
            requirements=_REQUIREMENTS, source=_SOURCE,
            cautions="JSON shape does not establish factual correctness; validate values against trusted data.",
        ),
        topic_type(
            title="Image input", group="Multimodal input",
            description="An interaction can combine text with image data for a supported model.",
            api="interactions.create(input=[...]), base64",
            usage="Read an approved image, encode it as base64, include its MIME type and send it with a question.",
            example='''import base64
from pathlib import Path
from google import genai

image = base64.b64encode(Path("YOUR_APPROVED_IMAGE.png").read_bytes()).decode("ascii")
with genai.Client() as client:
    result = client.interactions.create(
        model="YOUR_MODEL",
        input=[
            {"type": "text", "text": "Describe the visible diagram."},
            {"type": "image", "data": image, "mime_type": "image/png"},
        ],
    )
    print(result.output_text)''',
            requirements=_REQUIREMENTS + " Replace YOUR_APPROVED_IMAGE.png with an authorized PNG.",
            source=_SOURCE, cautions="The image is sent to Google; do not send confidential images without approval.",
        ),
        topic_type(
            title="Safety settings", group="Safety",
            description="Supported safety settings configure categories and thresholds for a model request.",
            api="interactions.create(safety_settings=...)",
            usage="Select thresholds according to your policy and handle blocked or incomplete results.",
            example=_CLIENT + '''
try:
    result = client.interactions.create(
        model="YOUR_MODEL", input="Explain online safety.",
        safety_settings=[{"type": "hate_speech", "threshold": "block_low_and_above"}],
    )
    print(result.output_text)
finally:
    client.close()''',
            requirements=_REQUIREMENTS, source=_SOURCE,
            cautions="Safety filters do not replace application authorization or human review.",
        ),
    )
