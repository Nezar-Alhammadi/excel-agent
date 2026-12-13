# Excel Agent

> **Status:** Experimental Multi-Agent Prototype built with **LangGraph**, **Python**, and **Streamlit** (March 2026).

An open-source multi-agent tabular data analysis prototype powered by LangGraph and Streamlit.

Excel Agent turns spreadsheet questions into a guided multi-agent workflow. Upload one or more Excel workbooks, ask in plain English what you need to understand, and the system profiles the data, plans the analysis, executes the work, and presents results through a simple Streamlit interface.

## Why Excel Agent

- Built on LangGraph for explicit, inspectable multi-step orchestration
- Streamlit interface for fast local demos, analyst workflows, and internal tooling
- Designed for structured Excel exploration instead of generic chat-only interactions
- Packaged with a `src/` layout for maintainable open-source distribution

## Key Features

- Automated Excel workbook profiling across sheets, headers, shapes, and preview rows
- Intelligent planning workflow that breaks analysis into coordinated agent steps
- Natural-language follow-up analysis powered by LLM-guided pandas generation
- Local file handling for uploaded workbooks and generated outputs
- Streamlit dashboard for upload, preview, querying, and results review
- Configurable application directories through environment variables
- Testable Python package structure ready for GitHub and future CI/CD

## Architecture

Excel Agent uses a LangGraph-based workflow with specialized agents:

1. `Data Explorer` profiles uploaded workbooks.
2. `Planner` decides which analysis steps to run.
3. `Worker` executes queued tasks.
4. `Reviewer` assembles structured results.
5. `Follow-Up Agent` translates natural-language spreadsheet questions into safe analysis code.

The web experience is delivered through Streamlit, while the core workflow lives in the installable package under `src/excel_agent_system`.

## Installation

### Prerequisites

- Python 3.11+
- An OpenAI API key
- Optional LangSmith credentials for tracing

### Setup

```bash
python -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies from the existing requirements file:

```bash
pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
```

### Windows bootstrap script

If you prefer the included helper script:

```powershell
.\scripts\setup.ps1
```

## Configuration

Create your local environment file from the template:

```bash
copy .env.example .env
```

Set the values you need in `.env`:

- `OPENAI_API_KEY`
- `LANGCHAIN_API_KEY`
- `LANGCHAIN_TRACING_V2`
- `LANGCHAIN_PROJECT`
- `APP_NAME`
- `APP_DATA_DIR`
- `APP_UPLOADS_DIR`
- `APP_OUTPUTS_DIR`

`.env` is intentionally ignored by Git and should never be committed.

## Run The App

```bash
streamlit run streamlit_app.py
```

By default, Streamlit serves the app locally at `http://localhost:8501`.

## Development

Run tests:

```bash
pytest tests -v
```

Install development extras:

```bash
pip install -e ".[dev]"
```

## Project Structure

```text
Excel Agent/
|-- src/
|   `-- excel_agent_system/
|-- tests/
|-- scripts/
|-- streamlit_app.py
|-- requirements.txt
|-- pyproject.toml
|-- setup.py
`-- .env.example
```

## Security And Release Hygiene

- `.env` is ignored to protect local secrets
- Generated caches and Python bytecode are excluded from version control
- Local upload and output directories are ignored to avoid leaking user data
- The repository is structured for installable packaging and cleaner GitHub releases

## Commercial Use & Support

For commercial licensing, custom integrations, or priority support, please contact me at  nezxar@gmail.com

## License

This project is licensed under the GNU General Public License v3.0. See [LICENSE](LICENSE) for the full text.
