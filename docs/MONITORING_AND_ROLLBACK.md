# MILO Production Health Monitoring & Rollback Runbook

---

## 1. Automated Health & Readiness Probes

| Endpoint | Purpose | Success Criteria | Notes |
|---|---|---|---|
| `GET /health` | Container & reverse-proxy liveness (`render.yaml`) | `200 {"status": "ok", "env": "production", ...}` | Fast check without waiting on cold external DB wake-up |
| `GET /ready` | Deep database & AI readiness check | `200 {"ready": true, "db": "ok", ...}` | Executes `SELECT 1`; returns `503` if storage is unavailable |
| `GET /`, `/privacy`, `/terms` | Public web availability (OAuth & Store reviewers) | `200 text/html` in Incognito (no auth required) | Verify HTTPS certificates and domain match |

### Recommended Free Uptime Setup
1. Configure Render's native `healthCheckPath: /health` (already defined in [render.yaml](file:///C:/Users/j08da/OneDrive/Desktop/Seed/render.yaml)).
2. Add an external monitor (e.g. UptimeRobot Free / Better Stack Free) polling `https://<your-domain>/ready` every 5 minutes and alerting email on consecutive non-200 responses.
3. Monitor rate-limit (`HTTP 429`) spikes, provider quota denials, and OAuth token errors inside Render Logs and Postgres `audit_log` (without exposing PII/tokens).

---

## 2. Database Backup & Recovery (Neon Postgres / SQLite)

- **Neon Free Tier**: Uses copy-on-write storage branching (**Point-in-Time Restore** up to 24h on Free Tier). Create a pre-release snapshot branch in Neon Console before schema updates.
- **Logical Export (`pg_dump`)**:
  ```powershell
  pg_dump "$env:DATABASE_URL" --no-owner --no-acl -f milo_backup.sql
  ```
- **Local Presentation / SQLite Recovery**:
  - SQLite data lives under `backend/data/milo.db`; presentation recovery script [recover_milo.bat](file:///C:/Users/j08da/OneDrive/Desktop/Seed/recover_milo.bat) restores local loopback health cleanly.

---

## 3. Rollback Procedures

### A. Backend Service Rollback (Render / Git)
1. **Instant Container Rollback (Preferred)**: Open Render Dashboard → Service → **Events / Deploys** → select the last known healthy deploy → **Rollback to this deploy**.
2. **Git Branch Revert**:
   ```powershell
   git checkout feat/production-foundation
   git revert <bad_commit_sha>
   git push origin feat/production-foundation
   ```
3. **Database Compatibility Rule**: Keep migrations additive (`001_initial_pg.sql` / `003_prod_security`) so reverting the container image never breaks queries against existing columns.

### B. Presentation Freeze Isolation Guard
- Never merge unstable production experiments into `main` prior to the December 10 presentation.
- Verify frozen release integrity at any time:
  ```powershell
  git rev-parse --short main          # Must equal ae5c8ac
  git tag --points-at main            # Must show v1.0.0-presentation-freeze
  ```

### C. Browser Extension Emergency Rollback
- In Chrome Web Store Developer Dashboard or Microsoft Partner Center:
  - Use **Publish Previous Package / Rollback** or publish a hotfix patch bumping `manifest.json` `"version"` (`1.0.0` -> `1.0.1`) pointing to the stable backend URL.
  - Because `MILO_ALLOWED_EXTENSION_IDS` accepts comma-separated IDs and Bearer JWT validation lives server-side, revoking compromised JWTs or setting `MILO_PROVIDER_NO_TRAINING_CONFIRMED=false` takes effect immediately for all users without waiting on store review propagation.
