"""Selected FAISS vector-search concepts."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sdkaiintelligence.sdk_guides import SdkTopic


_REQUIREMENTS = (
    "Install a compatible FAISS CPU build and numpy in your application environment. "
    "The example uses local toy vectors, not an embedding model."
)


def faiss_guides(topic_type: type["SdkTopic"]) -> tuple["SdkTopic", ...]:
    return (
        topic_type(
            title="Exact L2 vector search", group="Vector search",
            description="IndexFlatL2 stores vectors and performs exact nearest-neighbor search by squared L2 distance.",
            api="faiss.IndexFlatL2, index.add, index.search",
            usage="Create an index for the vector dimension, add float32 vectors, then search "
                  "with float32 queries of the same dimension.",
            example='''import faiss
import numpy as np

vectors = np.array([[1.0, 0.0], [0.0, 1.0]], dtype="float32")
queries = np.array([[0.8, 0.2]], dtype="float32")
index = faiss.IndexFlatL2(2)
index.add(vectors)
distances, ids = index.search(queries, 2)
print("IDs:", ids)
print("Squared distances:", distances)''',
            requirements=_REQUIREMENTS,
            cautions="IDs here are vector positions; associate them with your documents separately. "
                     "The returned L2 distances are squared.",
            source="https://github.com/facebookresearch/faiss/wiki/Getting-started",
        ),
        topic_type(
            title="Cosine similarity with normalized vectors", group="Vector search",
            description="Cosine similarity can be implemented as inner-product search after normalizing vectors.",
            api="faiss.normalize_L2, faiss.IndexFlatIP",
            usage="Normalize both the indexed vectors and query vectors, then use an inner-product index.",
            example='''import faiss
import numpy as np

vectors = np.array([[2.0, 0.0], [0.0, 3.0]], dtype="float32")
query = np.array([[1.0, 0.1]], dtype="float32")
faiss.normalize_L2(vectors)
faiss.normalize_L2(query)
index = faiss.IndexFlatIP(2)
index.add(vectors)
scores, ids = index.search(query, 2)
print("IDs:", ids)
print("Similarities:", scores)''',
            requirements=_REQUIREMENTS,
            cautions="Normalization modifies the arrays in place. Reject zero vectors when cosine "
                     "similarity is required, and keep the embedding model and dimensions consistent.",
            source="https://github.com/facebookresearch/faiss/wiki/MetricType-and-distances",
        ),
    )
