# BarakoTech-Assesmet-Submission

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