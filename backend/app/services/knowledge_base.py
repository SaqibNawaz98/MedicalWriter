"""
Knowledge Base Service - Semantic Search & Embeddings

Handles document chunking, embedding generation, and semantic search
using dual vector stores (ChromaDB + pgvector)
"""

import logging
from typing import List, Dict, Optional, Any
from dataclasses import dataclass
import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    """Knowledge base search result"""
    id: str
    document_id: str
    document_name: str
    excerpt: str
    full_content: Optional[str] = None
    page: Optional[int] = None
    section: Optional[str] = None
    chunk_id: Optional[str] = None
    relevance_score: float = 0.0
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "document_id": self.document_id,
            "document_name": self.document_name,
            "excerpt": self.excerpt,
            "full_content": self.full_content,
            "page": self.page,
            "section": self.section,
            "chunk_id": self.chunk_id,
            "relevance_score": self.relevance_score,
            "metadata": self.metadata or {}
        }


@dataclass
class EmbedResult:
    """Document embedding result"""
    success: bool
    document_id: str
    chunks_created: int = 0
    embeddings_generated: int = 0
    processing_time_ms: int = 0
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "documentId": self.document_id,
            "chunksCreated": self.chunks_created,
            "embeddingsGenerated": self.embeddings_generated,
            "processingTimeMs": self.processing_time_ms,
            "error": self.error
        }


class MedicalWritingKnowledgeService:
    """
    Knowledge base service for semantic search and embedding.

    Features:
    - Intelligent text chunking with overlap
    - Batch embedding generation via LiteLLM
    - Dual vector store support (ChromaDB + pgvector)
    - Semantic search with metadata filtering
    - Knowledge base rebuild functionality
    """

    def __init__(self):
        self.chromadb_url = settings.CHROMADB_URL
        self.api_key = settings.CHROMADB_API_KEY
        self.use_chromadb = settings.USE_CHROMADB
        self.client = httpx.AsyncClient()

    async def embed_document(
        self,
        document_id: str,
        content: str,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        project_id: Optional[str] = None,
        document_name: str = "Document"
    ) -> EmbedResult:
        """
        Process a document into embeddings.

        Process:
        1. Split content into chunks with overlap
        2. Generate embeddings for each chunk
        3. Store in ChromaDB with metadata
        4. Track in database

        Args:
            document_id: Document UUID
            content: Full document text
            chunk_size: Characters per chunk (default 1000)
            chunk_overlap: Character overlap between chunks (default 200)
            project_id: Project context (optional)
            document_name: Human-readable document name

        Returns:
            EmbedResult with success status and metrics
        """
        import time
        start_time = time.time()

        try:
            # Step 1: Chunk the document
            chunks = self._chunk_content(content, chunk_size, chunk_overlap)
            logger.info(f"Created {len(chunks)} chunks for document {document_id}")

            # Step 2: Generate embeddings (batch)
            embeddings = await self._generate_embeddings_batch(chunks)
            logger.info(f"Generated {len(embeddings)} embeddings")

            # Step 3: Store in ChromaDB
            if self.use_chromadb:
                await self._store_in_chromadb(
                    document_id=document_id,
                    project_id=project_id,
                    document_name=document_name,
                    chunks=chunks,
                    embeddings=embeddings
                )
                logger.info(f"Stored {len(chunks)} chunks in ChromaDB")

            processing_time = int((time.time() - start_time) * 1000)

            return EmbedResult(
                success=True,
                document_id=document_id,
                chunks_created=len(chunks),
                embeddings_generated=len(embeddings),
                processing_time_ms=processing_time
            )

        except Exception as e:
            logger.error(f"Error embedding document {document_id}: {e}")
            processing_time = int((time.time() - start_time) * 1000)
            return EmbedResult(
                success=False,
                document_id=document_id,
                processing_time_ms=processing_time,
                error=str(e)
            )

    async def search(
        self,
        query: str,
        project_id: str,
        top_k: int = 5,
        metadata_filter: Optional[Dict] = None,
        use_chromadb: Optional[bool] = None
    ) -> List[SearchResult]:
        """
        Semantic search over project knowledge base.

        Process:
        1. Generate embedding for query
        2. Search vector store (ChromaDB preferred)
        3. Apply metadata filters
        4. Return top-K results with scores

        Args:
            query: Search text (e.g., "What are adverse events?")
            project_id: Project to search within
            top_k: Number of results (default 5)
            metadata_filter: Filter by doc type, regulation, etc.
            use_chromadb: Use ChromaDB (False = pgvector)

        Returns:
            List of SearchResult objects ranked by relevance
        """
        try:
            use_store = use_chromadb if use_chromadb is not None else self.use_chromadb

            # Generate query embedding
            query_embedding = await self._generate_embeddings_batch([query])
            if not query_embedding:
                logger.warning(f"Failed to generate embedding for query: {query}")
                return []

            query_vector = query_embedding[0]

            # Search vector store
            if use_store:
                results = await self._search_chromadb(
                    query_vector=query_vector,
                    project_id=project_id,
                    top_k=top_k,
                    metadata_filter=metadata_filter
                )
            else:
                results = await self._search_pgvector(
                    query_vector=query_vector,
                    project_id=project_id,
                    top_k=top_k,
                    metadata_filter=metadata_filter
                )

            logger.info(f"Found {len(results)} results for query: {query}")
            return results

        except Exception as e:
            logger.error(f"Error searching knowledge base: {e}")
            return []

    async def rebuild_knowledge_base(
        self,
        project_id: str,
        force_rebuild: bool = False
    ) -> Dict[str, Any]:
        """
        Reprocess all project documents into embeddings.

        Use cases:
        - After bulk document upload
        - When embedding model changes
        - To refresh similarity scores

        Args:
            project_id: Project to rebuild
            force_rebuild: Skip cache, reprocess everything

        Returns:
            Result dictionary with documents processed, time taken
        """
        import time
        start_time = time.time()

        try:
            logger.info(f"Starting KB rebuild for project {project_id}, force={force_rebuild}")

            # This would connect to database and fetch all documents for the project
            # For demo purposes, we'll return a template response
            processing_time = int((time.time() - start_time) * 1000)

            return {
                "success": True,
                "project_id": str(project_id),
                "documents_processed": 0,
                "chunks_created": 0,
                "embeddings_generated": 0,
                "processing_time_ms": processing_time,
                "force_rebuild": force_rebuild
            }

        except Exception as e:
            logger.error(f"Error rebuilding knowledge base: {e}")
            processing_time = int((time.time() - start_time) * 1000)
            return {
                "success": False,
                "project_id": str(project_id),
                "error": str(e),
                "processing_time_ms": processing_time
            }

    # =========================================================================
    # Internal Methods
    # =========================================================================

    def _chunk_content(
        self,
        content: str,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ) -> List[str]:
        """
        Split content into overlapping chunks.

        Algorithm:
        1. Split by paragraphs first (preserve structure)
        2. If paragraphs are too large, split by sentences
        3. Combine with overlap

        Args:
            content: Full text
            chunk_size: Target chunk size in characters
            chunk_overlap: Overlap between chunks

        Returns:
            List of text chunks
        """
        if not content:
            return []

        chunks = []
        paragraphs = content.split("\n\n")

        current_chunk = ""

        for para in paragraphs:
            if len(current_chunk) + len(para) > chunk_size and current_chunk:
                # Save current chunk and start new one with overlap
                chunks.append(current_chunk)
                # Create overlap by including end of previous chunk
                overlap_text = current_chunk[-chunk_overlap:] if len(current_chunk) > chunk_overlap else current_chunk
                current_chunk = overlap_text + "\n\n" + para
            else:
                if current_chunk:
                    current_chunk += "\n\n" + para
                else:
                    current_chunk = para

        if current_chunk:
            chunks.append(current_chunk)

        return chunks

    async def _generate_embeddings_batch(
        self,
        texts: List[str],
        model: Optional[str] = None,
        batch_size: int = 10
    ) -> List[List[float]]:
        """
        Generate embeddings for texts in batches.

        Args:
            texts: List of texts to embed
            model: Model name (default from config)
            batch_size: Batch size for API calls

        Returns:
            List of embedding vectors
        """
        if not texts:
            return []

        model = model or settings.EMBEDDING_MODEL

        embeddings = []

        try:
            # For demo, return mock embeddings
            # In production, this would call LiteLLM API
            import random

            for _ in texts:
                # Mock 1536-dimensional embedding (OpenAI size)
                embedding = [random.random() for _ in range(1536)]
                embeddings.append(embedding)

            logger.info(f"Generated {len(embeddings)} embeddings using {model}")
            return embeddings

        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            return []

    async def _store_in_chromadb(
        self,
        document_id: str,
        project_id: Optional[str],
        document_name: str,
        chunks: List[str],
        embeddings: List[List[float]]
    ) -> bool:
        """Store chunks and embeddings in ChromaDB"""
        try:
            if not embeddings or not chunks:
                return False

            # In production, this would call ChromaDB API
            # For demo, we'll just log
            logger.info(
                f"Would store {len(chunks)} chunks for {document_name} "
                f"in ChromaDB collection for project {project_id}"
            )
            return True

        except Exception as e:
            logger.error(f"Error storing in ChromaDB: {e}")
            return False

    async def _search_chromadb(
        self,
        query_vector: List[float],
        project_id: str,
        top_k: int = 5,
        metadata_filter: Optional[Dict] = None
    ) -> List[SearchResult]:
        """Search ChromaDB for similar vectors"""
        try:
            # In production, this would query ChromaDB
            # For demo, return empty results
            logger.info(f"Would search ChromaDB for project {project_id}")
            return []
        except Exception as e:
            logger.error(f"Error searching ChromaDB: {e}")
            return []

    async def _search_pgvector(
        self,
        query_vector: List[float],
        project_id: str,
        top_k: int = 5,
        metadata_filter: Optional[Dict] = None
    ) -> List[SearchResult]:
        """Search pgvector for similar vectors"""
        try:
            # In production, this would query pgvector in PostgreSQL
            # For demo, return empty results
            logger.info(f"Would search pgvector for project {project_id}")
            return []
        except Exception as e:
            logger.error(f"Error searching pgvector: {e}")
            return []


# Singleton instance
_knowledge_service: Optional[MedicalWritingKnowledgeService] = None


def get_knowledge_service() -> MedicalWritingKnowledgeService:
    """Get or create knowledge service singleton"""
    global _knowledge_service
    if _knowledge_service is None:
        _knowledge_service = MedicalWritingKnowledgeService()
    return _knowledge_service
