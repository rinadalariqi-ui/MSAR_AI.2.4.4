# Security and deployment boundary

This release is a production-oriented prototype, not a production service for collecting sensitive student records.

- No authentication, account identity, role system, or per-user database is implemented.
- Profile, favorites, assistant chat, and journey progress are held in Streamlit session state. Use the workspace export to make a private backup; session reset may discard data.
- Do not enter passport numbers, government IDs, financial information, passwords, or other sensitive documents.
- Do not commit `.streamlit/secrets.toml`, `.env`, database files, or user exports.
- Official application links are displayed only for explicitly verified records with HTTPS URLs; this is a display gate, not a guarantee that a remote site is safe.
- The assistant is deterministic local retrieval/rule logic. It does not call an external model or provider.

## Required before real multi-user production

1. Add an established authentication provider and enforce authorization server-side.
2. Move profile and progress data to a managed database with per-user access policies, encryption, backups, and deletion workflows.
3. Define consent, retention, export, and account-deletion policies.
4. Add secrets through the hosting platform, never source control.
5. Perform dependency, application, and privacy reviews; test concurrent users and isolation.
6. Add monitoring, error reporting, backups, restore drills, and an incident response process.
7. Replace demo records with source-reviewed records and a repeatable verification process.
