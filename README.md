# upwork_juice_worth_squeeze

Autonomous Upwork proposal pipeline for data science consulting. Finds relevant jobs, scores fit with Claude, writes tailored proposals, and presents them in a review dashboard before submission.

---

## Before You Start — Upwork API Setup (Required)

> You must complete these steps before the pipeline can fetch jobs or submit proposals.

### 1. Create an Upwork Developer App
1. Go to [developers.upwork.com](https://developers.upwork.com/) and sign in with your Upwork account
2. Click **Create New App**
3. Fill in the app name (e.g. "Personal Proposal Bot") and callback URL (use `http://localhost/`)
4. Under **API Permissions**, request access to:
   - `jobs` — to search job listings
   - `contracts` or `proposals` — to submit applications
5. Submit and wait for approval (can take 1-2 business days)

### 2. Copy Your Credentials
Once approved, copy the **Client Key** and **Client Secret** from your app dashboard.

### 3. Set Up Environment Variables
```bash
cp .env.example .env
# Edit .env and fill in your keys:
# UPWORK_CLIENT_ID=...
# UPWORK_CLIENT_SECRET=...
# ANTHROPIC_API_KEY=...
```

### 4. First Run — OAuth Authorization
On your first `python main.py search`, your browser will open to authorize the app with your Upwork account. Paste the verifier code back into the terminal. Your access token is saved to `.upwork_token.json` — you won't need to re-authorize on subsequent runs.

---

## Installation

```bash
pip install -r requirements.txt
```

---

## Configuration

Edit [`config/profile.yaml`](config/profile.yaml) — this is the most important file. Fill in:
- Your name, bio, hourly rate
- Your real skills and portfolio projects

Edit [`config/settings.yaml`](config/settings.yaml) to adjust:
- Search keywords and budget filters
- Minimum fit score threshold (default: 60/100)
- Max proposals per run (default: 5, to control Upwork Connects spend)

---

## Usage

### Run the full pipeline
```bash
python main.py search
```
This will:
1. Search Upwork for jobs matching your keywords
2. Score each job's fit 0-100 using Claude
3. Generate a tailored cover letter for qualifying jobs
4. Open the review dashboard in your browser

### Dry run (no saves, no submissions)
```bash
python main.py search --dry-run
```

### Open the dashboard only (review existing proposals)
```bash
python main.py dashboard
# or directly:
streamlit run src/review/app.py
```

---

## Review Dashboard

The Streamlit dashboard at `localhost:8501` shows pending proposals with:
- **Fit score** and Claude's reasoning
- **Editable cover letter** — tweak before submitting
- **Approve & Submit** — sends the proposal to Upwork via API
- **Skip** — removes from queue without submitting

Proposal state is persisted in `output/pipeline_state.json`.

---

## Project Structure

```
upwork_juice_worth_squeeze/
├── src/
│   ├── upwork/
│   │   ├── auth.py        # OAuth 1.0a flow and token storage
│   │   ├── client.py      # Upwork API wrapper (search + submit)
│   │   └── models.py      # Job and Proposal pydantic models
│   ├── pipeline/
│   │   ├── scorer.py      # Claude-based job fit scoring
│   │   └── proposal.py    # Claude-based cover letter generation
│   └── review/
│       └── app.py         # Streamlit review dashboard
├── config/
│   ├── profile.yaml       # Your freelancer profile (edit this!)
│   └── settings.yaml      # Search filters and pipeline settings
├── output/                # Pipeline state and generated proposals
├── main.py                # CLI entry point
└── requirements.txt
```
