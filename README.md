# BarakoTech-Assesmet-Submission


---

## Question 4 — Show Your Work

> **Prompt:** Paste your full AI conversation(s) from this assessment, or summarize your workflow.
>
> This is **not** graded for whether you used AI. We want to see how you used it: the context you gave it, how you iterated or corrected it, and how you verified its output.

### Full AI Conversation
* **Shared Chat Link:** [View full Gemini conversation](https://share.gemini.google/MivwTljKHbcu)

### Workflow Summary

I used AI as a thought partner and code-review sounding board rather than a one-shot code generator—aligning on requirements first, questioning edge cases, and catching runtime issues in its drafts.

* **Question 1 (Sessionize Event Logs):**
  * Started by verifying shared understanding of the problem and edge cases (out-of-order logs, mixed ISO/Unix timestamps, malformed dates, single-event sessions) *before* writing code.
  * Questioned the AI's claim about Python version safety, which surfaced that its `|` union type hints required Python 3.10+ and led to adding `from __future__ import annotations` for 3.7+ compatibility.
  * Pushed for extreme-time edge cases, resulting in hardening `parse_timestamp()` against booleans, `inf`/`nan`, millisecond/microsecond Unix epochs, and `OverflowError`/`OSError`.
  * Explored how the design would break at millions of events (RAM bottleneck) and reviewed scaling alternatives (partitioning by `user_id`, SQL window functions, and disk-partitioned streaming) while keeping the committed code appropriately simple for the current scale.

* **Question 2 (Code Review):**
  * Identified the primary issues independently first (missing validation, exception handling, constraints, and the mutable default list bug) before comparing against a full breakdown.
  * Questioned whether `from __future__ import annotations` actually protected runtime data, which caught a **real runtime bug** in the AI's own draft (`NumberLike = Decimal | ...` failing on Python 3.8/3.9) and led to switching to `typing.Union` and adding further hardening (rejecting `str`/`bytes` for `applied`, validating history items, and catching `.quantize()` precision overflow).
  * Wrote my own review summary and ran a final accuracy check on phrasing and technical claims before committing.

* **Question 3 (Scope a Request):**
  * Drafted my own initial clarifying questions (users, data types, scale, export format) before expanding them to cover permissions, sensitive fields/compliance, delivery UX, and rate limits.
  * Wrote the final assumptions and approach in my own words and formatted it in the `README.md` for readability.

## Question 3 — Scope a Request

> **Prompt:** A client sends you this request:
> *"We need a way for users to export their data."*
>
> **Before writing any code**, list the clarifying questions you would ask, then state your assumptions and outline your approach in one paragraph.

### Clarifying Questions

1. **Users and purpose:** Who will export (end users, admins, or both), and why (switching providers, backup, GDPR/compliance, reporting)?
2. **Data scope and sensitivity:** What counts as "their data" (profile, transactions, files, logs)? Is it a mix of structured records and files? Must any fields be excluded (internal notes, other users' personal data, soft-deleted records)?
3. **Scale:** Roughly how many users, how much data for a typical and the largest user, and how often will exports happen?
4. **Format and delivery:** CSV, JSON, or a ZIP if files are included? Instant download or an emailed expiring link? Do users need filters like date ranges?
5. **Security and limits:** How do we verify the requester, how often can they export, and how long should the files be kept?

### Assumptions

- Authenticated users export only their own data, enforced server-side.
- The data is mostly structured, exported as JSON (or CSV if flat), with internal and other users' data excluded.
- Some exports will be too large for a normal request, so processing is asynchronous and rate-limited.

### Approach

Once the questions are answered, I would build an authenticated, user-scoped "Export my data" request that creates a background job instead of generating the file in the web request. The job would read the user's records in chunks, write them to a compressed JSON or CSV file in private storage, log the export for auditing, and notify the user with a time-limited download link that expires automatically. I would start with one format and one data scope, test it with both small and very large accounts, and add filters or extra formats after the client confirms what they need.


