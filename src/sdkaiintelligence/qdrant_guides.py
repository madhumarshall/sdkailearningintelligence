"""Selected Qdrant Python vector-search concepts."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sdkaiintelligence.sdk_guides import SdkTopic


_SOURCE = "https://github.com/qdrant/qdrant-client/blob/master/README.md"
_SETUP = '''from qdrant_client import QdrantClient, models

client = QdrantClient(":memory:")
client.create_collection(
    collection_name="knowledge",
    vectors_config=models.VectorParams(size=2, distance=models.Distance.COSINE),
)
client.upsert(
    collection_name="knowledge",
    points=[
        models.PointStruct(id=1, vector=[1.0, 0.0], payload={"team": "platform"}),
        models.PointStruct(id=2, vector=[0.0, 1.0], payload={"team": "support"}),
    ],
)
'''


def qdrant_guides(topic_type: type["SdkTopic"]) -> tuple["SdkTopic", ...]:
    return (
        topic_type(
            title="Collections and vector search", group="Vector search",
            description="Qdrant stores vectors and payloads in collections and retrieves nearest points.",
            api="QdrantClient, create_collection, upsert, query_points",
            usage="Create a collection with the right dimension and distance, add vectors, then query "
                  "with a vector from the same embedding space.",
            example=_SETUP + '''
result = client.query_points(collection_name="knowledge", query=[0.9, 0.1], limit=2)
for point in result.points:
    print(point.id, point.score, point.payload)''',
            requirements="Install qdrant-client in your application environment. This example uses local "
                         "in-memory mode with supplied toy vectors and does not call an embedding model.",
            cautions="Real embeddings must use a consistent model and dimension. A remote collection "
                     "requires authentication, TLS and access control.",
            source=_SOURCE,
        ),
        topic_type(
            title="Filter vector search by metadata", group="Vector search",
            description="Payload filters constrain which vectors are eligible for a similarity query.",
            api="models.Filter, models.FieldCondition, models.MatchValue, query_points",
            usage="Add metadata to points, define a filter, then supply it along with the query vector.",
            example=_SETUP + '''
team_filter = models.Filter(must=[
    models.FieldCondition(key="team", match=models.MatchValue(value="platform")),
])
result = client.query_points(
    collection_name="knowledge", query=[0.9, 0.1],
    query_filter=team_filter, limit=2,
)
for point in result.points:
    print(point.id, point.payload)''',
            requirements="Install qdrant-client. This example uses local in-memory data.",
            cautions="Application authorization must be enforced independently; do not rely on "
                     "model-generated filters to isolate tenants.",
            source=_SOURCE,
        ),
    )
