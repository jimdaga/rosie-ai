"""Query engine combining ChromaDB retrieval with Claude reasoning via Vertex AI."""
import os
from typing import Generator
from anthropic import AnthropicVertex
import structlog

from local_agent.embeddings.vectorstore import VectorStore
from local_agent.query.prompts import SYSTEM_PROMPT, NO_INFO_RESPONSE

logger = structlog.get_logger()


class QueryEngine:
    """
    RAG query engine using ChromaDB for retrieval and Claude via Vertex AI for reasoning.

    Retrieves top 5 chunks from VectorStore and streams Claude responses with citations.
    Maintains conversation history for follow-up context.
    """

    def __init__(
        self,
        vector_store: VectorStore,
        project_id: str = None,
        region: str = None
    ):
        """
        Initialize QueryEngine with AnthropicVertex client.

        Args:
            vector_store: VectorStore instance for retrieval
            project_id: GCP project ID (defaults to ANTHROPIC_VERTEX_PROJECT_ID env var)
            region: GCP region (defaults to CLOUD_ML_REGION env var)
        """
        project_id = project_id or os.getenv("ANTHROPIC_VERTEX_PROJECT_ID", "itpc-gcp-hcm-pe-eng-claude")
        region = region or os.getenv("CLOUD_ML_REGION", "us-east5")

        self.client = AnthropicVertex(project_id=project_id, region=region)
        self.vector_store = vector_store
        self.conversation_history: list[tuple[str, str]] = []
        self.model = os.getenv("CLAUDE_MODEL", "claude-3-5-haiku@20241022")

        logger.info("query_engine_initialized", project_id=project_id, region=region, model=self.model)

    def query(self, user_question: str) -> Generator[str, None, None]:
        """
        Query the knowledge base and stream Claude's response.

        Args:
            user_question: Natural language question from user

        Yields:
            Streaming text chunks from Claude's response
        """
        # Retrieve relevant chunks
        results = self.vector_store.query(user_question, n_results=5)

        # Handle empty retrieval
        if not results['documents']:
            logger.info("query_no_results", question=user_question)
            yield NO_INFO_RESPONSE
            return

        # Format context and build messages
        context = self._format_context(results)
        messages = self._build_messages(user_question, context)

        # Stream Claude response
        logger.info("query_streaming", question=user_question, chunks_retrieved=len(results['documents']))

        full_response_text = ""
        with self.client.messages.stream(
            model=self.model,
            max_tokens=4096,
            messages=messages,
            system=SYSTEM_PROMPT
        ) as stream:
            for chunk in stream.text_stream:
                full_response_text += chunk
                yield chunk

        # Add to conversation history
        self._add_to_history(user_question, full_response_text)

    def _format_context(self, results: dict) -> str:
        """
        Format retrieval results into numbered context entries.

        Args:
            results: Dict with documents and metadatas from VectorStore.query()

        Returns:
            Formatted context string with numbered sources
        """
        context_parts = []

        for i, (doc, metadata) in enumerate(zip(results['documents'], results['metadatas']), start=1):
            source_type = metadata.get('source_type', 'unknown')

            if source_type == 'email':
                subject = metadata.get('subject', 'No Subject')
                date = metadata.get('date', 'Unknown Date')
                source_line = f'[{i}] Email: "{subject}" ({date})'
            elif source_type == 'gdoc':
                title = metadata.get('title', 'Untitled Document')
                source_line = f'[{i}] Doc: "{title}"'
            else:
                source_line = f'[{i}] Unknown Source'

            context_parts.append(f"{source_line}\n{doc}\n")

        return "\n".join(context_parts)

    def _build_messages(self, question: str, context: str) -> list[dict]:
        """
        Build messages array with conversation history and current question.

        Args:
            question: Current user question
            context: Formatted context from retrieval

        Returns:
            List of message dicts for Claude API
        """
        messages = []

        # Add last 5 turns from conversation history
        for user_q, assistant_a in self.conversation_history[-5:]:
            messages.append({"role": "user", "content": user_q})
            messages.append({"role": "assistant", "content": assistant_a})

        # Add current question with context
        current_message = f"Context:\n{context}\n\nQuestion: {question}"
        messages.append({"role": "user", "content": current_message})

        return messages

    def _add_to_history(self, question: str, answer: str):
        """
        Add Q&A pair to conversation history.

        Args:
            question: User question
            answer: Assistant's full response text
        """
        self.conversation_history.append((question, answer))

        # Prune to last 50 turns to avoid unbounded growth
        if len(self.conversation_history) > 50:
            self.conversation_history = self.conversation_history[-50:]

    def reset_history(self):
        """Clear conversation history (for session reset)."""
        self.conversation_history = []
        logger.info("conversation_history_reset")
