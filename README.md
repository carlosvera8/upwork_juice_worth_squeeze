# upwork_juice_worth_squeeze

Fetches Upwork job listings via the official API and saves them to `output/jobs.json` for external processing.

---

## Setup

### 1. Create an Upwork Developer App
1. Go to [developers.upwork.com](https://developers.upwork.com/) and sign in
2. Click **Create New App**
3. Set the callback URL to `http://localhost/`
4. Request the `jobs` permission
5. Wait for approval (1-2 business days)

### 2. Set Environment Variables
```bash
cp .env.example .env
# Fill in your Client Key and Client Secret
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

---

## Usage

### Fetch jobs
```bash
python main.py search
```
Fetches jobs matching your configured keywords and saves them to `output/jobs.json`.

### Dry run (no file written)
```bash
python main.py search --dry-run
```

### First run — OAuth authorization
On the first run your browser will open to Upwork's authorization page. Paste the verifier code back into the terminal. Your token is saved to `.upwork_token.json` and reused on subsequent runs.

---

## Configuration

Edit [`config/settings.yaml`](config/settings.yaml):
- `search.keywords` — job search terms
- `search.budget_min` — minimum budget in USD (skips tiny jobs)
- `search.n_results` — number of jobs to fetch per run

---

## Output

`output/jobs.json` — JSON array of job objects:

```json
[
  {
    "id": "...",
    "title": "...",
    "description": "...",
    "url": "https://www.upwork.com/jobs/~...",
    "budget": "$500",
    "job_type": "fixed",
    "skills": ["Python", "Machine Learning"],
    "client_rating": 4.9,
    "client_reviews": 12,
    "client_country": "US",
    "posted_at": "2026-04-06T10:00:00"
  }
]
```

---

## Project Structure

```
upwork_juice_worth_squeeze/
├── src/upwork/
│   ├── auth.py        # OAuth 1.0a flow and token storage
│   ├── client.py      # Upwork API wrapper (search only)
│   └── models.py      # Job pydantic model
├── config/
│   └── settings.yaml  # Search filters
├── output/            # jobs.json written here
├── main.py            # CLI entry point
└── requirements.txt
```
