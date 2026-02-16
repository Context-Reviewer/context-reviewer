# Architecture & Design Definition

## 1. System Architecture

The **Context-Reviewer** system is a deterministic, clean-room implementation of a Facebook behavioral extraction and analysis pipeline. It operates in distinct, verifiable stages to ensure data integrity and reproducibility.

### Pipeline Stages

1.  **Discovery (Stage 1)**
    *   **Input:** Group URL, Target Name.
    *   **Action:** Scrapes the group feed to identify post permalinks.
    *   **Output:** `post_links.jsonl` (sorted, unique URLs).
    *   **Key Constraint:** Must handle infinite scroll and dynamic loading.

2.  **Post Normalization (Stage 2)**
    *   **Input:** `post_links.jsonl`.
    *   **Action:** Navigates to each permalink to extract post body, author, and timestamp.
    *   **Output:** `posts_normalized.jsonl`.
    *   **Key Constraint:** Must verify author and content stability.

3.  **Comment Extraction (Stage 3 - CRITICAL)**
    *   **Input:** `posts_normalized.jsonl`.
    *   **Action:**
        *   Navigates to post permalink.
        *   Expands comments ("View more", "View replies") in a bounded loop.
        *   Identifies comments by the target author.
        *   Extracts comment text and metadata.
    *   **Output:** `target_comments.jsonl`.
    *   **Key Constraint:** Must handle modals vs. page body, deeply nested replies, and dynamic DOM updates.

4.  **Fusion (Stage 4)**
    *   **Input:** `posts_normalized.jsonl`, `target_comments.jsonl`.
    *   **Action:** Merges posts and comments based on `post_url`.
    *   **Output:** `fusion.jsonl` (hierarchical JSONL).

5.  **Behavioral Analysis (Stage 5)**
    *   **Input:** `fusion.jsonl`, `analysis/rules/*.json`.
    *   **Action:** applies deterministic pattern matching (keywords/regex) to detect behaviors (e.g., Religious, Race, Escalation).
    *   **Output:** Enriched JSON data (internal).
    *   **Key Constraint:** No ML/AI. Purely rule-based.

6.  **Canonical Report (Stage 6)**
    *   **Input:** Enriched analysis data.
    *   **Action:** Aggregates metrics and generates a structured report.
    *   **Output:** `report.json`.
    *   **Key Constraint:** Strict schema, deterministic ordering.

7.  **Static Site Generation (Stage 7)**
    *   **Input:** `report.json`.
    *   **Action:** Renders HTML/JS assets.
    *   **Output:** `site/` directory (ready for GitHub Pages).
    *   **Key Constraint:** No build tools, vanilla HTML/JS/CSS.

---

## 2. Facebook DOM Instability Risks & Mitigation

| Risk | Description | Mitigation Strategy |
| :--- | :--- | :--- |
| **Dynamic Class Names** | Facebook uses obfuscated, changing class names (e.g., `.x1y2z3`). | **Do not use class names.** Rely on ARIA roles, text content, and structural relationships. |
| **Infinite Scroll** | Feeds load indefinitely. | **Bounded Loops:** Limit scroll attempts and "View more" clicks (e.g., max 20 rounds). |
| **Modal vs. Page Body** | Comments may open in a modal (`div[role="dialog"]`) or on the page body. | **Context Detection:** Check for `div[role="dialog"]` first. If present, scope extraction to it. |
| **"View More" Variations** | Links like "View 5 more comments", "View previous comments". | **Text Pattern Matching:** Use flexible text matchers (e.g., `text=/View.*comments/`). |
| **Stale Elements** | Elements become detached from DOM after expansion. | **Re-querying:** Re-fetch elements after DOM interactions. Use Playwright's auto-waiting. |
| **Navigation Drift** | Clicking a timestamp or link might navigate away from the permalink. | **URL Validation:** Verify `page.url` matches the expected permalink before extracting. |

---

## 3. Selector Strategy (Stability Hierarchy)

We strictly adhere to the following hierarchy for selecting elements:

1.  **ARIA Roles (Highest Priority):**
    *   `div[role="feed"]` (Main feed container)
    *   `div[role="article"]` (Post or Comment container)
    *   `div[role="button"]` (Interactive elements)
    *   `div[role="dialog"]` (Modals)

2.  **Visible Text Content:**
    *   `text="View more comments"`
    *   `text="View replies"`
    *   `text="<Target Name>"` (Author detection)

3.  **Structural Relationships:**
    *   "The extracted text is in the largest `div[dir="auto"]` within the `role="article"` container."
    *   "The author name is in an anchor tag within the comment header."

4.  **Generic Attributes (Lowest Priority):**
    *   `div[dir="auto"]` (Content text)
    *   `aria-label` (if stable)

**Banned:**
*   Obfuscated CSS classes (e.g., `.css-901oao`).
*   Absolute XPaths (brittle to layout changes).
*   Assumptions about specific tag names (e.g., `span` vs `div`) unless verified.

---

## 4. Determinism & Sorting Strategy

To ensure reproducible builds:

*   **Sorting Keys:**
    *   **Posts:** `captured_at` (ISO8601) + `post_url` (Lexicographical).
    *   **Comments:** `post_url` + `captured_at` + `author` + `content_hash`.
*   **Hashing:**
    *   Content fields (body, comment text) are normalized (stripped of whitespace/hidden chars) and hashed using **SHA-256**.
    *   This hash is used for deduplication and sorting ties.
*   **No Silent Failures:**
    *   If a post permalink is invalid, log an error and skip, do not crash.
    *   If extraction yields 0 comments, log a warning.

## 5. Directory Structure

```text
context-reviewer/
├── analysis/
│   ├── rules/          # Rule definition files (JSON)
│   ├── __init__.py
│   ├── engine.py       # Pattern matching logic
│   ├── fusion.py       # Data merging logic
│   └── reporter.py     # report.json generator
├── extractor/
│   ├── __init__.py
│   ├── browser.py      # Playwright wrapper (Live/Snapshot modes)
│   ├── comments.py     # Comment extraction logic
│   ├── discovery.py    # Post link discovery
│   └── normalization.py # Post normalization
├── site_gen/
│   ├── __init__.py
│   ├── templates/      # HTML templates
│   └── renderer.py     # Static site generator
├── utils/
│   ├── __init__.py
│   ├── hashing.py      # Deterministic hashing
│   └── logger.py       # Structured logging
├── tests/              # Unit & Snapshot tests
│   ├── snapshots/      # HTML snapshots for testing
│   └── ...
├── main.py             # CLI Entry point
├── requirements.txt
└── README.md
6. Execution Modes
Live Mode:

Uses playwright.chromium.launch_persistent_context.
Requires a user data directory with an active Facebook session.
Command: python main.py --mode live ...
Snapshot Mode (Dev/Test):

Loads local HTML files as the "page".
Used for testing selectors and logic without network/login.
Command: python main.py --mode snapshot --input-file ...