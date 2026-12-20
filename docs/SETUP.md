# RegulaBot: Installation & Setup (Windows)

Target: Windows 10/11, 8 GB RAM, VS Code, PowerShell.

## 1. Install prerequisites
| Tool | Version | Notes |
|---|---|---|
| Python | 3.11 | Tick "Add python.exe to PATH" in the installer |
| Git | latest | |
| Docker Desktop | latest | Use the WSL2 backend |
| VS Code | latest | Extensions: Python, Docker, Ruff |

Verify:
```powershell
python --version
git --version
docker --version
docker compose version
```

**8 GB RAM tip:** cap WSL2 memory so Docker doesn't starve Windows. Create `C:\Users\<you>\.wslconfig`:
```
[wsl2]
memory=3GB
processors=4
```
Then run `wsl --shutdown` and restart Docker Desktop.

## 2. Create the project
```powershell
git init regulabot
cd regulabot
# copy the scaffold files from this bundle into the folder, then:
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
If activation is blocked: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 3. Configure environment
```powershell
copy .env.example .env
```
Get a free LLM API key (Groq or Google AI Studio), then set in `.env`:
- `LLM_API_KEY`
- `LLM_BASE_URL` (the provider's OpenAI-compatible endpoint)
- `LLM_MODEL` (check the provider's current model list; names change)

## 4. Start Postgres + pgvector
```powershell
docker compose up -d db
docker compose ps          # db should be "healthy"
```
`db/init.sql` runs automatically on first start and creates the tables and indexes.
Check it:
```powershell
docker exec -it regulabot-db psql -U regula -d regulabot -c "\dt"
```
If you ever need to rebuild the schema from scratch: `docker compose down -v` then `up -d db` again.

## 5. Add source documents
Download 15-20 PDFs into `data/raw/`. Good, text-based (not scanned) sources:
- RBI Master Directions: KYC, Digital Lending, Fair Practices Code, Outsourcing of IT services
- RBI circulars on customer liability for unauthorised electronic transactions
- RBI Ombudsman scheme
- SEBI master circulars (e.g. on mutual funds or intermediaries)

Find them on the RBI "Master Directions" and SEBI "Legal > Master Circulars" pages. Name files clearly, e.g. `rbi_kyc_master_direction_2016.pdf`.
Avoid scanned PDFs (they need OCR); open the PDF and check you can select text.

## 6. Ingest
```powershell
python -m app.ingest.run
```
Expect: parse -> chunk -> embed -> insert. The first run downloads the ~130 MB embedding model.
Sanity check:
```powershell
docker exec -it regulabot-db psql -U regula -d regulabot -c "SELECT count(*) FROM chunks;"
```

## 7. Run the API and UI
Terminal 1:
```powershell
uvicorn app.api.main:app --reload --port 8000
```
Open http://localhost:8000/docs and try `POST /ask`.

Terminal 2:
```powershell
streamlit run app/ui/streamlit_app.py
```

## 8. Evaluate
Write 20 questions in `eval/golden.jsonl`:
```json
{"question": "...", "expected_doc": "rbi_kyc_master_direction_2016.pdf", "expected_pages": [12, 13]}
```
Run:
```powershell
python -m eval.run_eval --mode vector
python -m eval.run_eval --mode hybrid
```
Put the comparison table in the README.

## 9. Test and lint
```powershell
pytest -q
ruff check .
```

## 10. Deploy (all free tiers)
1. **Database:** create a Neon (or Supabase) Postgres project, enable the `vector` extension, run `db/init.sql` against it.
2. **Load data:** set `DATABASE_URL` locally to the cloud DB and run `python -m app.ingest.run` once.
3. **API:** push the repo to GitHub, create a Render Web Service from the Dockerfile, set env vars (`DATABASE_URL`, `LLM_*`, `EMBED_*`). Free instances sleep when idle, so the first request is slow.
4. **UI:** deploy `app/ui/streamlit_app.py` on Streamlit Community Cloud with `API_URL` set to the Render URL.
5. Add both live links and a demo GIF to the README.

## Troubleshooting
| Problem | Fix |
|---|---|
| `extension "vector" is not available` | You're not using the `pgvector/pgvector` image |
| Port 5432 in use | Stop local Postgres, or change the host port in compose |
| Out of memory during ingest | Embed in batches of 32, lower the WSL2 memory cap, close Chrome |
| Empty text from a PDF | It's scanned; pick another source |
| LLM 401/404 | Check `LLM_API_KEY` and `LLM_MODEL` against the provider's current docs |
