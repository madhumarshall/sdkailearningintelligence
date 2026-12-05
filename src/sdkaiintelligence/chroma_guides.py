"""Selected Chroma collection and vector-search concepts."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sdkaiintelligence.sdk_guides import SdkTopic


_SETUP = '''import chromadb

client = chromadb.Client()
collection = client.create_collection(name="knowledge", embedding_function=None)
collection.add(
    ids=["intro", "support"],
    embeddings=[[1.0, 0.0], [0.0, 1.0]],
    documents=["SDK setup guide", "Support guide"],
    metadatas=[{"team": "platform"}, {"team": "support"}],
)
'''
_SOURCE = "https://docs.trychroma.com/docs/querying-collections/query-and-get"


def chroma_guides(topic_type: type["SdkTopic"]) -> tuple["SdkTopic", ...]:
    return (
        topic_type(
            title="Collections and vector search", group="Vector search",
            description="A Chroma collection stores documents, metadata and embeddings for nearest-neighbor search.",
            api="chromadb.Client, create_collection, collection.add, collection.query",
            usage="Create a collection, insert records with unique IDs and matching embeddings, "
                  "then query using a vector from the same embedding space.",
            example=_SETUP + '''
result = collection.query(query_embeddings=[[0.9, 0.1]], n_results=2)
print(result["ids"])
print(result["documents"])''',
            requirements="Install chromadb in your application environment. This example uses an "
                         "in-memory collection and supplied toy vectors, not an embedding model.",
            cautions="In-memory data is lost when the process exits. Real embeddings must use a "
                     "consistent model and dimension.",
            source=_SOURCE,
        ),
        topic_type(
            title="Filter by metadata", group="Vector search",
            description="A metadata filter restricts the records considered during vector search.",
            api="collection.query(where=...)",
            usage="Store metadata with each record and supply a where filter when querying.",
            example=_SETUP + '''
result = collection.query(
    query_embeddings=[[0.9, 0.1]], n_results=2, where={"team": "platform"},
)
print(result["ids"])
print(result["documents"])''',
            requirements="Install chromadb. This example uses an in-memory collection and toy vectors.",
            cautions="Enforce authorization independently of model-generated filters, especially "
                     "for tenant-specific data.",
            source="https://docs.trychroma.com/docs/querying-collections/metadata-filtering",
        ),
    )
