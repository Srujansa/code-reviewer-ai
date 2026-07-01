# 🤖 AI Code Review CLI Tool

A Python command-line tool that automatically reviews your `git diff` using
an LLM (**NVIDIA-hosted LLaMA-3.3-70B-Instruct**) and generates a structured
Markdown report covering **4 review dimensions**: Code Quality, Readability,
Performance, and Security. It can also run automatically on every GitHub
Pull Request via GitHub Actions.

This README assumes **zero prior experience**. Follow it top to bottom.

---

## 📁 Project Structure

```
ai-code-reviewer/
├── cli.py                          # Main entry point - run this file
├── reviewer/
│   ├── __init__.py                 # Marks "reviewer" as a Python package
│   ├── config.py                   # Loads API key & settings from .env
│   ├── diff_parser.py              # Runs `git diff`, splits it per file
│   ├── prompts.py                  # The 4 review prompt templates
│   ├── llm_client.py               # Calls the NVIDIA LLM API
│   └── report_generator.py         # Builds the final Markdown report
├── .github/workflows/
│   └── code-review.yml             # GitHub Actions: auto-review every PR
├── requirements.txt                 # Python dependencies
├── .env.example                     # Template for your secret API key
├── .gitignore
└── README.md                        # You are here
```

---

## ✅ Step 1: Prerequisites

You need these installed on your computer:

1. **Python 3.9+** — check with:
   ```bash
   python3 --version
   ```
   If missing, download from https://www.python.org/downloads/

2. **Git** — check with:
   ```bash
   git --version
   ```
   If missing, download from https://git-scm.com/downloads

---

## ✅ Step 2: Get the project onto your computer

If you downloaded this project as a folder, just `cd` into it:

```bash
cd ai-code-reviewer
```

(Later, when you want it on GitHub, see **Step 7**.)

---

## ✅ Step 3: Create a virtual environment (recommended)

A virtual environment keeps this project's Python packages separate from
the rest of your system.

```bash
python3 -m venv venv
```

Activate it:

- **macOS / Linux:**
  ```bash
  source venv/bin/activate
  ```
- **Windows (PowerShell):**
  ```bash
  venv\Scripts\Activate.ps1
  ```

You'll know it worked because your terminal prompt now starts with `(venv)`.

---

## ✅ Step 4: Install dependencies

```bash
pip install -r requirements.txt
```

This installs:
- `openai` — used to call NVIDIA's OpenAI-compatible API
- `python-dotenv` — loads your API key from a `.env` file
- `rich` — pretty terminal progress bars/colors

---

## ✅ Step 5: Get a free NVIDIA API key

1. Go to **https://build.nvidia.com**
2. Sign up / log in (free).
3. Search for and open the **`meta/llama-3.3-70b-instruct`** model page.
4. Click **"Get API Key"** and copy the key (starts with `nvapi-...`).

Now create your local secrets file:

```bash
cp .env.example .env
```

Open `.env` in any text editor and paste your key:

```
NVIDIA_API_KEY=nvapi-your-real-key-here
NVIDIA_MODEL=meta/llama-3.3-70b-instruct
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
```

⚠️ **Never commit `.env` to GitHub** — it's already listed in `.gitignore`
so this happens automatically.

---

## ✅ Step 6: Run the tool locally

Make some code changes in a git repository (any repo — this tool works on
whatever repo you run it inside), then from that repo's root folder run:

```bash
python cli.py
```

This compares your **uncommitted changes** (`HEAD`) against the code and
reviews every changed file across all 4 categories.

### Useful options

Review changes since a branch (e.g. compare your branch to `main`):
```bash
python cli.py --base main
```

Only run specific review categories:
```bash
python cli.py --categories security performance
```

Change where the report is saved:
```bash
python cli.py --output my_review.md
```

See all options:
```bash
python cli.py --help
```

### What happens when you run it

1. It runs `git diff` and finds every changed, supported code file.
2. For each file, it sends 4 separate requests to the NVIDIA LLM — one per
   category (quality / readability / performance / security).
3. It prints a live progress bar with timing per file in your terminal.
4. It saves a full Markdown report (default: `review_report.md`) in your
   current folder.

Open `review_report.md` in any Markdown viewer (VS Code, GitHub, etc.) to
read the full review.

---

## ✅ Step 7: Push this project to GitHub

```bash
git init
git add .
git commit -m "Add AI code review CLI tool"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

---

## ✅ Step 8: Enable automatic reviews on every Pull Request

The workflow file `.github/workflows/code-review.yml` is already set up to
run automatically — you just need to give GitHub Actions your API key
**securely** (never inside the code):

1. On GitHub, open your repository.
2. Go to **Settings → Secrets and variables → Actions**.
3. Click **New repository secret**.
4. Name: `NVIDIA_API_KEY`
   Value: paste your real `nvapi-...` key.
5. Click **Add secret**.

That's it! Now, every time someone opens or updates a pull request:
- GitHub Actions automatically checks out the code
- Runs `cli.py` comparing the PR branch against its base branch
- Posts the generated Markdown report as a comment on the PR
- Updates that same comment (instead of spamming new ones) on every new push

---

## 🧠 How the code fits together (for understanding, not required reading)

```
        git diff
           │
           ▼
  reviewer/diff_parser.py   →  splits diff into one FileDiff per file
           │
           ▼
  reviewer/prompts.py       →  4 prompt templates (quality/readability/
           │                    performance/security)
           ▼
  reviewer/llm_client.py    →  sends each file+category to NVIDIA's
           │                    LLaMA-3.3-70B API, with retries
           ▼
  reviewer/report_generator.py → combines all results into one Markdown
           │                       report
           ▼
        cli.py             →  orchestrates all of the above + CLI/UI
```

Every module has ONE job. This is intentional so the project is easy to
extend later — for example, adding a 5th review category only requires
editing `prompts.py` and `config.py`, nothing else.

---

## 🛠 Troubleshooting

| Problem | Fix |
|---|---|
| `ERROR: NVIDIA_API_KEY is not set` | Make sure you created `.env` from `.env.example` and pasted a real key |
| `'git diff main' failed` | Make sure the branch name exists locally: `git fetch origin main` |
| Nothing gets reviewed | Make sure you actually have uncommitted/branch changes in supported file types (see `SUPPORTED_EXTENSIONS` in `reviewer/config.py`) |
| GitHub Action doesn't post a comment | Double-check the `NVIDIA_API_KEY` secret is added under repo Settings → Secrets |

---

## 📌 Resume Summary (what this project demonstrates)

- Built a Python CLI using the NVIDIA API (LLaMA-3.3-70B) to analyze git
  diffs and generate structured Markdown reports across all categories.
- Parsed git diffs across multiple files to detect bugs, style issues, and
  code improvements with fast, tracked per-file response times.
- Designed reusable LLM prompt templates for code quality, readability,
  performance, and security analysis across all 4 review dimensions.
- Integrated GitHub Actions via a YAML workflow to automatically trigger
  reviews and post Markdown reports on every pull request.
- Automated first-pass code reviews through a lightweight, developer-
  friendly CLI workflow.
