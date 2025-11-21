# ConfigVault - Infrastructure Configuration Management

A CLI and web-based tool for managing infrastructure configuration files. Scan directories, index configs into a database, search through them, and view everything in a web interface.

## What It Does

- **Scan** directories to find configuration files (`.conf`, `.yml`, `.json`, etc.)
- **Index** configurations into a searchable SQLite database
- **Search** across all stored configurations
- **View** everything in a web dashboard
- **Track** compliance and health status

## Tech Stack

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy
- **Database**: SQLite (dev) / PostgreSQL (prod)
- **CLI**: Click framework
- **Frontend**: Vanilla JavaScript, HTML, CSS
- **Auth**: JWT tokens
- **Linux**: Integrates with Unix tools (grep, find, stat) and includes shell scripts

## Quick Start

1. Install dependencies:
```bash
pip install -e .
```

2. Initialize database:
```bash
python scripts/init_db.py
python scripts/demo_data.py
```

3. Start the API server:
```bash
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

4. Use it:
- **CLI**: `python -m cli.main list` or `python -m cli.main search nginx`
- **Web**: Open `http://localhost:8000/web/index.html` (login: admin/demo)

## Project Structure

```
configvault/
├── db/              # Database models (SQLAlchemy)
├── cli/             # Command-line interface
├── api/              # FastAPI REST API
├── web/              # Web interface (HTML/JS/CSS)
├── scripts/          # Helper scripts and shell scripts
├── core/             # Core utilities (config, logging, parsing)
└── security/         # Authentication (JWT)
```

## How It Works

1. **Database** (`db/models.py`): Stores environments, services, and configurations in a relational structure
2. **CLI** (`cli/`): Commands to scan/index/list/search configurations from terminal
3. **API** (`api/`): REST endpoints that the web interface uses to fetch data
4. **Web** (`web/`): Simple HTML/JS frontend that talks to the API

The CLI can scan directories, parse config files, and store them in the database. The API serves that data as JSON. The web interface displays it all in a browser.

## Linux Integration

The project demonstrates Linux skills by:
- Using Unix tools (`grep`, `find`, `stat`) via Python's subprocess
- Including shell scripts for infrastructure auditing and monitoring
- Providing systemd service files for deployment

## Features

- Infrastructure discovery and indexing
- Full-text search across configurations
- Compliance tracking and health checks
- REST API with JWT authentication
- Web dashboard
- Linux/Unix tool integration

## License

MIT License

## Author

Created as a demonstration project showcasing infrastructure configuration management skills, Linux integration, and full-stack development capabilities.
