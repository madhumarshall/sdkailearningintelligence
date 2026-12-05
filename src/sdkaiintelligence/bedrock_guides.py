"""Selected Amazon Bedrock Runtime concepts using boto3."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sdkaiintelligence.sdk_guides import SdkTopic


_REQUIREMENTS = (
    "Install boto3 and configure an approved AWS profile with least-privilege permissions. "
    "Replace YOUR_PROFILE, YOUR_REGION and YOUR_MODEL with authorized values. "
    "Inference requests use the network, send input to AWS and may incur charges."
)
_CLIENT = '''import boto3

session = boto3.Session(profile_name="YOUR_PROFILE", region_name="YOUR_REGION")
client = session.client("bedrock-runtime")
'''


def bedrock_guides(topic_type: type["SdkTopic"]) -> tuple["SdkTopic", ...]:
    return (
        topic_type(
            title="Converse with a model", group="Fundamentals",
            description="Converse provides a common message interface for Bedrock models that support it.",
            api="boto3.Session, bedrock-runtime.converse",
            usage="Select an authorized AWS profile and region, choose a supported model, send messages "
                  "and inspect the returned content and stop reason.",
            example=_CLIENT + '''
result = client.converse(
    modelId="YOUR_MODEL",
    messages=[{"role": "user", "content": [{"text": "Explain what an SDK is."}]}],
    inferenceConfig={"maxTokens": 200},
)
for block in result["output"]["message"]["content"]:
    if "text" in block:
        print(block["text"])
print("Stop reason:", result["stopReason"])''',
            requirements=_REQUIREMENTS,
            cautions="Model access and Converse support vary by account and region. "
                     "Use only approved content and validate the model response.",
            source="https://docs.aws.amazon.com/boto3/latest/reference/services/bedrock-runtime/client/converse.html",
        ),
        topic_type(
            title="Stream a conversation", group="Sessions and streaming",
            description="ConverseStream returns an event stream while the model generates its response.",
            api="bedrock-runtime.converse_stream, contentBlockDelta",
            usage="Call converse_stream for a streaming-capable model and consume text deltas. "
                  "Handle other events and failures in production.",
            example=_CLIENT + '''
result = client.converse_stream(
    modelId="YOUR_MODEL",
    messages=[{"role": "user", "content": [{"text": "Explain streaming briefly."}]}],
)
stream = result["stream"]
try:
    for event in stream:
        delta = event.get("contentBlockDelta", {}).get("delta", {})
        if "text" in delta:
            print(delta["text"], end="", flush=True)
    print()
finally:
    stream.close()''',
            requirements=_REQUIREMENTS + " The model and IAM policy must support streaming.",
            cautions="A stream may fail after partial output. Do not treat partial text as a completed response.",
            source="https://docs.aws.amazon.com/boto3/latest/reference/services/bedrock-runtime/client/converse_stream.html",
        ),
        topic_type(
            title="Discover foundation models", group="Model discovery",
            description="The Bedrock control-plane client lists foundation model metadata for an account and region.",
            api="bedrock.list_foundation_models",
            usage="Create a Bedrock control-plane client for the selected region and inspect returned model IDs "
                  "and streaming support before choosing a model.",
            example='''import boto3

session = boto3.Session(profile_name="YOUR_PROFILE", region_name="YOUR_REGION")
client = session.client("bedrock")
result = client.list_foundation_models(byOutputModality="TEXT")
for model in result["modelSummaries"][:10]:
    print(model["modelId"], model["responseStreamingSupported"])''',
            requirements="Install boto3, configure a least-privilege AWS profile, and replace YOUR_PROFILE "
                         "and YOUR_REGION. This makes a read-only network request.",
            cautions="Printing is limited to ten results; the API request itself is not paginated here. "
                     "A listed model may require additional access before inference.",
            source="https://docs.aws.amazon.com/boto3/latest/reference/services/bedrock/client/list_foundation_models.html",
        ),
    )
