import os
import uuid
from typing import Annotated, List

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    Tool,
    TextContent,
)
from pydantic import BaseModel, Field
import chromadb
from sentence_transformers import SentenceTransformer

# --- Server Setup ---

# 1. Initialize MCP Server
server = Server("mcp-summarize")

# 2. Setup ChromaDB
# The DB will be persisted in the directory specified by the env var in the Dockerfile
db_path = os.environ.get("CHROMA_DB_PATH", "./chroma_data")
chroma_client = chromadb.PersistentClient(path=db_path)

# 3. Load Sentence Transformer Model
# This model is loaded once when the server starts for efficiency.
model_name = 'all-MiniLM-L6-v2'
embedding_model = SentenceTransformer(model_name)

# --- Pydantic Models for Tool Inputs ---
# These models define the expected inputs for our tools and handle validation.

class CreateSummaryArgs(BaseModel):
    """Parameters for creating a summary index."""
    text: Annotated[str, Field(description="The text content to be indexed.")]

class QuerySummaryArgs(BaseModel):
    """Parameters for querying a summary index."""
    id: Annotated[str, Field(description="The unique ID of the content to search within.")]
    query: Annotated[str, Field(description="The search query (a question or keywords).")]


# --- Helper Functions ---

def split_text_into_chunks(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """
    Splits a long text into smaller, overlapping chunks.
    """
    if not text:
        return []

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks


# --- Main Server Logic ---

async def serve() -> None:
    """
    Main function to define and run the MCP server.
    This is where we will register our tools.
    """

    @server.list_tools()
    async def list_tools() -> list[Tool]:
        return [
            Tool(
                name="create_summary",
                description="Indexes a large block of text for future semantic search.",
                inputSchema=CreateSummaryArgs.model_json_schema(),
            ),
            Tool(
                name="query_summary",
                description="Queries an indexed text for relevant information.",
                inputSchema=QuerySummaryArgs.model_json_schema(),
            ),
        ]

    @server.call_tool()
    async def call_tool(name: str, arguments: dict) -> list[TextContent]:
        if name == "create_summary":
            try:
                args = CreateSummaryArgs(**arguments)
            except ValueError as e:
                return [TextContent(type="text", text=f"Error: Invalid parameters for create_summary. {e}")]

            # 1. Generate a unique ID for the document collection
            collection_id = str(uuid.uuid4())

            # 2. Split text into chunks
            text_chunks = split_text_into_chunks(args.text)
            if not text_chunks:
                return [TextContent(type="text", text="Error: Input text cannot be empty.")]

            # 3. Get or create the ChromaDB collection
            collection = chroma_client.get_or_create_collection(name=collection_id)

            # 4. Generate embeddings and prepare for storage
            chunk_embeddings = embedding_model.encode(text_chunks).tolist()
            chunk_ids = [str(uuid.uuid4()) for _ in text_chunks]

            # 5. Add to the collection
            collection.add(
                embeddings=chunk_embeddings,
                documents=text_chunks,
                ids=chunk_ids
            )

            # 6. Return the unique ID to the LLM
            return [TextContent(type="text", text=f"Text indexed successfully. Use the following ID for queries: {collection_id}")]

        elif name == "query_summary":
            try:
                args = QuerySummaryArgs(**arguments)
            except ValueError as e:
                return [TextContent(type="text", text=f"Error: Invalid parameters for query_summary. {e}")]

            # 1. Get the collection
            try:
                collection = chroma_client.get_collection(name=args.id)
            except ValueError:
                return [TextContent(type="text", text=f"Error: No document found with ID '{args.id}'. Please check the ID.")]

            # 2. Embed the query
            query_embedding = embedding_model.encode([args.query]).tolist()

            # 3. Query the collection
            results = collection.query(
                query_embeddings=query_embedding,
                n_results=3  # Return the top 3 most relevant chunks
            )

            documents = results.get('documents', [[]])[0]
            if not documents:
                return [TextContent(type="text", text="No relevant information found for your query.")]

            # 4. Format and return the results
            formatted_results = "\n\n---\n\n".join(documents)
            return [TextContent(type="text", text=f"Here are the most relevant excerpts:\n\n{formatted_results}")]

        return [TextContent(type="text", text=f"Error: Unknown tool '{name}'")]

    options = server.create_initialization_options()
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, options, raise_exceptions=True)
