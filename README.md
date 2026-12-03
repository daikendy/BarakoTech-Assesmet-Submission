# BarakoTech-Assesmet-Submission

**Answers:** Q1 code is in `Main.py` and Q2 code is in `SecondQuestion.py`, each with its written answer in the bottom docstring. The same answers are repeated below, along with Q3 and Q4.

---

## Question 1 — Sessionize Event Logs

### Output

```
User a: {'sessions': 2, 'avg_duration_minutes': 3.5}
User b: {'sessions': 2, 'avg_duration_minutes': 0.0}
User c: {'sessions': 1, 'avg_duration_minutes': 0.0}
User e: {'sessions': 1, 'avg_duration_minutes': 0.0}
```

### Decisions

The data had mixed timestamp formats and wasn't in order, so I converted everything to UTC epoch seconds and sorted each user's events before checking gaps. I split sessions only when the gap is strictly more than 30 minutes (exactly 30 stays in the same session), counted single-event sessions as 0 minutes, and dropped user d entirely since "not-a-date" can't be parsed and leaves them with no valid events. After reviewing my first version, I hardened the parser so it rejects `nan`/`inf` (which `float()` accepts but would silently break the sorting), ignores booleans, catches overflow errors, and converts millisecond/microsecond timestamps to seconds. I also added `from __future__ import annotations` so the type hints don't crash on older Python versions.

### What would change with 100 million events instead of 9?

With 9 events, loading everything into memory and sorting is fine. With 100 million, memory is the first thing to break: the input list plus a per-user list of every timestamp would take many gigabytes in Python, and parsing every row in a Python loop would be slow. I would stop loading the entire dataset into memory at once and instead stream it from a file or queue.

If each user's events arrive in time order, a single pass that keeps only a few numbers per user (session start, last timestamp, sessions closed so far, total closed duration) gives O(n) time and O(users) memory with no sorting. If the events are unordered, I would first partition them by user ID (a hash partition, or Spark/SQL), then sort within each partition, using an external sort if one partition is too big, or use SQL window functions (`LAG` on the timestamp, then a running sum of "gap > 30 min" flags to assign session IDs).

Users never affect each other, so the partitions can be processed in parallel and the results combined. I would also count and log skipped malformed rows instead of silently dropping them, because at that scale bad data is guaranteed to show up.

---

## Question 2 — Code Review

The corrected code is in `discount.py`.

### Problems found in the original code

**1. Mutable default argument (`applied=[]`)**
- **Problem:** The default list is created once and shared by every call that omits `applied`.
- **Impact:** Discounts leak between unrelated orders, the list grows forever, and the tracked discount history depends on prior calls.
- **Fix:** Default is `None`, and a fresh list is built on each call.

**2. No validation of `price` or `discount_percent`**
- **Problem:** Neither input is checked for type or range.
- **Impact:** A discount over 100% gives a negative total, a negative discount becomes a surcharge, and a negative price gives a negative total. `None` and bad strings crash with confusing errors, booleans act as `1`/`0`, and `nan`/`inf` silently corrupt billing.
- **Fix:** `_to_decimal` rejects non-numbers, booleans and non-finite values, and range checks enforce price >= 0 and discount between 0 and 100.

**3. Float math and `round()` for money**
- **Problem:** Binary floats can't represent many decimals exactly, and `round(2.675, 2)` gives `2.67`, not `2.68`.
- **Impact:** Penny errors pile up across orders and break reconciliation.
- **Fix:** `Decimal` with explicit `ROUND_HALF_UP`, with floats converted through `str()` first.

**4. Hidden, undocumented side effect on a caller-supplied list**
- **Problem:** When a caller passes their own list, the function silently mutates it.
- **Impact:** Hard-to-trace state bugs for callers.
- **Fix:** It builds a new list and returns it instead of mutating the original.

**5. Noisy audit trail**
- **Problem:** A `0%` discount was recorded even though nothing was applied.
- **Impact:** The discount history fills up with meaningless entries.
- **Fix:** A discount is only appended when it is greater than 0.

### Extra hardening in my corrected version

**6. Validating the `applied` input**
- **Risk:** A string would be iterated character by character, and non-numeric items could enter the history.
- **Fix:** `str`/`bytes` are rejected, and every item goes through `_to_decimal`.

**7. Huge prices and `quantize`**
- **Risk:** Once `Decimal` is used, prices beyond its 28-digit precision raise a raw `InvalidOperation`.
- **Fix:** It is caught and re-raised as a clear `ValueError`.

### Design notes
- Validation runs before any state is built, so a failed call changes nothing.
- The return type is now `(final_price, applied_history)`, so callers need to unpack the tuple.
- No external libraries are needed, only the built-in `decimal` and `typing` modules. Thanks to `Union` and `from __future__ import annotations`, it runs on Python 3.7+.

---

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

---

## Question 4 — Show Your Work

> **Prompt:** Paste your full AI conversation(s) from this assessment, or summarize your workflow.

### Full AI Conversation
* **Shared Chat Link:** [View full Gemini conversation](https://share.gemini.google/MivwTljKHbcu)
* **Note:** I also used Claude as a second reviewer. That conversation was incognito and has no shareable link, so it is summarized below. I can provide the text on request.

### Workflow Summary

I used Gemini to draft, and Claude as a second reviewer. I compared their answers, kept what held up, and checked outputs myself.

* **Question 1 (Sessionize Event Logs):**
  * Hand-derived the expected output for every user (out-of-order events, mixed ISO/Unix timestamps, malformed date, single-event sessions) before accepting any code.
  * Had my plan reviewed, which led me to state the 30-minute boundary explicitly (a gap strictly greater than 30 minutes starts a new session).
  * Reviewing the draft surfaced a Python-version inconsistency (`float | int` hints need 3.10+), fixed with `from __future__ import annotations`, and parser edge cases (`nan`/`inf`, booleans, overflow, millisecond/microsecond epochs). I asked why `float()` accepts `nan`/`inf` so I understood the fix before adopting it.
  * Asked how the design scales to millions of events, kept the committed code simple (O(n log n)), and wrote up the streaming and partitioning approach for 100 million events.
  * Ran the file and checked the printed output against my hand-derived results.

* **Question 2 (Code Review):**
  * Found the missing validation, constraints and exception handling on my own, but missed the mutable default argument. That was the main bug, and I only understood it after asking for a full explanation.
  * Compared two independent bug lists and checked each fix against the final code.
  * Separated the real bugs in the original (items 1-5) from extra hardening I added (items 6-7), and tightened item 1's impact wording after noticing the original never reads `applied` when computing the price.
  * Review also caught that `NumberLike = Decimal | ...` would crash on Python 3.9 and older, so I switched to `typing.Union`.

* **Question 3 (Scope a Request):**
  * Wrote my own initial questions (users, data types, scale, export format), then merged in security, compliance, delivery and rate-limit questions suggested by the AI tools.
  * AI drafted the assumptions and approach paragraph. I edited it and kept it to scope only, with no code, as the prompt asks.
