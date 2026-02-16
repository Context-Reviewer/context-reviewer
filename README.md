# Context-Reviewer

A deterministic Facebook extraction and behavioral analysis system.

## Purpose

This project is a clean-room implementation of a system designed to:
1.  **Extract** Facebook group posts and comments for a specific target profile.
2.  **Normalize** the data into structured JSONL artifacts.
3.  **Fuse** posts and comments into a hierarchical dataset.
4.  **Analyze** the content for specific behavioral patterns (e.g., Topic Intrusion, Contradictions) using deterministic keyword rules.
5.  **Report** findings via a canonical JSON report and a static HTML website.

**Note:** This system relies on `playwright` for extraction and does NOT use the Graph API. It is designed to be "Evidence-first, Deterministic, and Observable".

## Installation

1.  **Clone the repository.**
2.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    playwright install chromium
    ```

## Usage

The system supports two modes: **Live** and **Snapshot**.

### 1. Live Mode
Connects to a real Facebook session via a persistent Chrome user data directory.

```bash
python main.py --mode live \
  --group-url "https://www.facebook.com/groups/YOUR_GROUP_ID" \
  --target-name "Target Name" \
  --user-data-dir "/path/to/chrome/user/data" \
  --output-dir output
Requirements: You must have a logged-in Facebook session in the specified user-data-dir.
Behavior: The scraper navigates to the group, discovers posts, and extracts comments by the target user.
2. Snapshot Mode (Dev/Test)
Runs the extraction logic against a local HTML file (useful for testing selectors or offline processing).

python main.py --mode snapshot \
  --input-file "path/to/post_snapshot.html" \
  --target-name "Target Name" \
  --output-dir output
Architecture
The system is composed of 7 deterministic stages:

Discovery: Finds post permalinks from the group feed.
Normalization: Extracts post body and metadata.
Extraction: Scrapes comments, handling modals, nested replies, and infinite scroll.
Fusion: Merges posts and comments into fusion.jsonl.
Analysis: Applies rule-based pattern matching (defined in analysis/rules/).
Reporting: Aggregates metrics into report.json.
Site Gen: Renders a static HTML dashboard in output/site/.
Output Structure
output/
├── extract/
│   ├── posts_normalized.jsonl
│   ├── target_comments.jsonl
│   ├── fusion.jsonl
│   └── report.json
└── site/
    ├── index.html
    ├── report.html
    └── contradictions.html
Determinism
Sorting: All outputs are sorted by Post URL + Timestamp + Author + Content Hash.
Hashing: Content is normalized and hashed (SHA-256) to prevent duplicates.
Rules: Analysis is purely rule-based (no ML inference). Rules are defined in analysis/rules/*.json.
Testing
Run the test suite:

PYTHONPATH=. pytest tests/