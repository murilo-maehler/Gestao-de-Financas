# Controle de Gastos Pessoais

API REST (FastAPI + SQLite) para registrar entradas e saídas financeiras, desenvolvida com
Spec-Driven Development.

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Documentação interativa: http://127.0.0.1:8000/docs — convenções e decisões em [CLAUDE.md](CLAUDE.md).
