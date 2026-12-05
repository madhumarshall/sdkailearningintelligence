"""Selected pgvector concepts; examples are displayed, never executed."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sdkaiintelligence.sdk_guides import SdkTopic


_SOURCE = "https://github.com/pgvector/pgvector/blob/master/README.md"


def pgvector_guides(topic_type: type["SdkTopic"]) -> tuple["SdkTopic", ...]:
    return (
        topic_type(
            title="Nearest-neighbor queries", group="Vector search",
            description="pgvector stores vectors in PostgreSQL and can order rows by distance from a query vector.",
            api="vector, <-> (L2 distance), <=> (cosine distance)",
            usage="Store vectors of the same dimension, order by the desired distance operator and limit results.",
            example='''SELECT id, embedding <=> '[0.8, 0.2, 0.1]' AS cosine_distance
FROM document_vectors
ORDER BY embedding <=> '[0.8, 0.2, 0.1]'
LIMIT 5;''',
            example_language="sql",
            requirements="Requires a PostgreSQL database with pgvector enabled and an authorized "
                         "document_vectors table containing id and a 3-dimensional vector column embedding.",
            cautions="Use approved read-only credentials and tenant filters. The sample vector is illustrative; "
                     "real document and query vectors must use the same embedding model.",
            source=_SOURCE,
        ),
        topic_type(
            title="HNSW similarity index", group="Indexes and performance",
            description="An HNSW index provides approximate nearest-neighbor search with a speed/recall tradeoff.",
            api="CREATE INDEX USING hnsw, vector_cosine_ops",
            usage="Choose the operator class matching the query distance and measure recall and performance "
                  "before using the index in production.",
            example='''CREATE INDEX document_vectors_cosine_idx
ON document_vectors USING hnsw (embedding vector_cosine_ops);''',
            example_language="sql",
            requirements="Requires pgvector and an authorized table with a vector embedding column. "
                         "The example creates a database index.",
            cautions="This is a schema change, not a read-only query. Obtain approval, assess build impact "
                     "and index storage, and test against representative data.",
            source=_SOURCE,
        ),
    )
