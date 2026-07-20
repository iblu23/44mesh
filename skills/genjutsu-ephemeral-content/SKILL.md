---
name: genjutsu-ephemeral-content
description: 24h auto-deleting content paradigm — Supabase cron functions delete posts, whispers, action logs, and notifications older than 24h; account deletion cascades through auth.users and storage. Hourly cron means up to 59min overshoot; backup/replica purge is NOT addressed. Use when an agent needs an ephemeral content model, GDPR right-to-erasure pattern, or Supabase pg_cron cleanup scaffolding.
license: AGPL-3.0
---

# genjutsu-ephemeral-content

24h auto-deleting content paradigm: Supabase `pg_cron` functions wipe posts, whispers, action logs, and notifications on an hourly schedule. Account self-deletion cascades through `auth.users` and storage buckets.

## When to Use

- A social or messaging surface needs content that auto-disappears after a fixed TTL (24h here).
- Porting genjutsu's ephemeral paradigm (posts, whispers, notifications, action logs all expire).
- Building a GDPR right-to-erasure self-service flow with storage cleanup.

## Source

- **Repo:** https://github.com/iamovi/genjutsu
- **License:** AGPL-3.0 (Copyright 2026 Ovi ren)
- **Files:**
  - `supabase/init.sql:728-816` (`delete_expired_posts`, `delete_expired_whispers` — storage + row cleanup)
  - `supabase/init.sql:818-841` (`delete_expired_action_logs`, `delete_expired_follow_notifications`, cron schedules)
  - `supabase/migrations/20260307_delete_user_account.sql:1-80` (self-service account deletion + storage cleanup)

## Design DNA

Hourly cron schedules (`supabase/init.sql:837-841`):
```sql
SELECT cron.schedule('0 * * * *',  'SELECT public.delete_expired_posts()');
SELECT cron.schedule('5 * * * *',  'SELECT public.delete_expired_whispers()');
SELECT cron.schedule('10 * * * *', 'SELECT public.delete_expired_action_logs()');
SELECT cron.schedule('15 * * * *', 'SELECT public.delete_expired_follow_notifications()');
```

Cleanup function shape (`supabase/init.sql:730-768`):
```sql
CREATE OR REPLACE FUNCTION public.delete_expired_posts()
RETURNS void AS $$
DECLARE expired_post RECORD; file_path TEXT; service_key TEXT;
BEGIN
  SELECT decrypted_secret INTO service_key
  FROM vault.decrypted_secrets
  WHERE name = 'supabase_service_role_key' LIMIT 1;

  IF service_key IS NOT NULL THEN
    FOR expired_post IN
      SELECT id, media_url FROM public.posts
      WHERE created_at < now() - INTERVAL '24 hours'
        AND media_url IS NOT NULL AND media_url <> ''
        AND media_url LIKE '%post-media%'
    LOOP
      file_path := split_part(expired_post.media_url, 'post-media/', 2);
      PERFORM net.http_delete(
        url := 'https://<project>.supabase.co/storage/v1/object/post-media/' || file_path,
        headers := jsonb_build_object('Authorization', 'Bearer ' || service_key)
      );
    END LOOP;
  END IF;

  DELETE FROM public.posts WHERE created_at < now() - INTERVAL '24 hours';
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, net, vault, extensions;
```

Retention tiers: posts/whispers/notifications = 24h; action logs = 48h (except `username_change` = 7 days).

Account self-deletion (`20260307_delete_user_account.sql:5-79`): `SECURITY DEFINER`, pulls service key from vault, loops over post-media + avatar + banner URLs and `net.http_delete`s each, then `DELETE FROM auth.users WHERE id = v_user_id` — cascade drops profiles, posts, etc.

## Integration Notes

- **Token discipline:** N/A — no design tokens. When porting the SQL, parameterize the hard-coded project URL (`https://scvikrxfxijqoedfryvx.supabase.co` at `init.sql:756`) via `current_setting('app.settings.supabase_url', true)` as the whisper function already does (`init.sql:780-783`). Never check in a real project ref.
- **Reduced motion:** N/A — backend-only. (BLUSHOP rule #4 does not apply, but note for any UI countdown to a deletion: a live ticking timer must honor `prefers-reduced-motion`.)
- **A11y / GDPR caveats:** CRITICAL — hourly cron means content can live up to 59 minutes past its 24h TTL before the next run. If the spec promises "deleted in exactly 24h", that is a false claim; copy must say "within about 25 hours" or run the cron every minute. Backup/replica purge is NOT addressed — deleted rows remain in nightly backups and read replicas until they age out (Supase PITR window ~7-30 days). For GDPR Article 17 compliance, document the backup retention window in the privacy policy and offer a manual ops escalation path. The `delete_user_account` function does not revoke JWTs server-side; existing tokens remain valid until expiry.
- **Performance:** Four hourly cron jobs at minutes 0/5/10/15 — staggered to avoid contention. Each function is `SECURITY DEFINER` with `SET search_path` hardened (SQL injection guard). `net.http_delete` is async; storage cleanup may lag row deletion by seconds. Index `created_at` on every cleaned table or the hourly scan gets expensive.
- **License:** AGPL-3.0 — reference only, do not vend into BLUSHOP production without compatibility review. Ephemeral-content code under AGPL is especially sensitive: downstream services that reuse these functions inherit the copyleft obligation.

## Triggers

ephemeral content, 24h deletion, auto-delete posts, disappearing messages, pg_cron cleanup, Supabase cron, delete_expired_posts, delete_expired_whispers, GDPR right to erasure, account deletion, storage cleanup, retention policy, TTL content, self-service delete
