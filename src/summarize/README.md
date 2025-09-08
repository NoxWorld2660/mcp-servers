# Summarize MCP Server

A Model Context Protocol server that provides tools to index text content and perform semantic search. This server enables an LLM to "remember" the content of a large text by creating a searchable vector index. The LLM can then query this index to retrieve relevant excerpts without needing the full text in its context.

### Available Tools

- `create_summary(text: str)` - Indexes a large block of text.
    - `text` (string, required): The text content to be indexed.
    - **Returns**: A unique `id` (string) for the indexed content.

- `query_summary(id: str, query: str)` - Searches for relevant information within a previously indexed text.
    - `id` (string, required): The unique ID of the content to search within.
    - `query` (string, required): The search query (a question or keywords).
    - **Returns**: A list of the most relevant text chunks found.

## How it Works

This server uses a Retrieval-Augmented Generation (RAG) approach:
1.  **Indexing (`create_summary`)**: The input text is split into smaller, overlapping chunks. Each chunk is converted into a numerical vector (embedding) using a Sentence Transformer model. These vectors and their corresponding text chunks are stored in a ChromaDB database.
2.  **Querying (`query_summary`)**: The user's query is also converted into a vector. The server then performs a similarity search in the database to find the text chunks with vectors closest to the query's vector. These relevant chunks are returned to the LLM.

## Configuration

### Configure for Claude.app or other MCP Clients

Add the following to your MCP client's configuration file (e.g., `claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "summarize": {
      "command": "docker",
      "args": ["run", "-i", "--rm", "mcp/summarize"]
    }
  }
}
```

To build the Docker image, run the following command from the repository root:
`docker build -t mcp/summarize -f src/summarize/Dockerfile .`

## Development

To run the server locally for development, you can use `uv`:

```bash
# From the root of the repository
cd src/summarize
uv venv
source .venv/bin/activate
uv pip install -e ".[dev]"
python -m mcp_server_summarize
```
