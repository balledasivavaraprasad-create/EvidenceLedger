"""EvidenceLedger V2 hybrid retrieval, scientific chunking, embeddings, and Pinecone adapter."""

from app.retrieval.chunking import ScientificChunk, chunk_scientific_document
from app.retrieval.embeddings import EmbeddingService, SparseVector
from app.retrieval.hybrid import HybridRetrievalResult, HybridRetriever
from app.retrieval.indexer import IndexBackfillReport, VectorIndexingService, VectorIndexState
from app.retrieval.pinecone_adapter import PineconeAdapter
from app.retrieval.router import RetrievalRouteDecision, route_retrieval_strategy, should_rerank

__all__ = [
    "EmbeddingService",
    "HybridRetrievalResult",
    "HybridRetriever",
    "IndexBackfillReport",
    "PineconeAdapter",
    "RetrievalRouteDecision",
    "ScientificChunk",
    "SparseVector",
    "VectorIndexState",
    "VectorIndexingService",
    "chunk_scientific_document",
    "route_retrieval_strategy",
    "should_rerank",
]
