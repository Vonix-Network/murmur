<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Common pitfalls

- Database mutation without republishing leaves the visible Discord panel stale.
- Treating an HTTP 200 publish response as message-visibility proof.
- Using a broad query or raw config read that leaks credentials or ticket contents.
- Passing JSON inline through shell quoting; use a prepared artifact plus peer-auth `psql`.
- Replacing the panel array wholesale without proving all prior entries are unchanged.
- Rerunning a rejected verifier result after a corrected brief without stating why the earlier rejection was invalid; preserve the original result as a stale-input finding and record the corrected independent verdict.
- Calling `systemctl restart venary` for a DB-only panel change; it is unnecessary and adds availability risk.
- Assuming a category_id write moves existing ticket channels; it only affects new creates.
- Sending a full-replace PUT from the Tickets editor without `buttons`; that wipes the live button array unless the handler merges omitted fields.
- Querying `buttons` as jsonb (`jsonb_typeof`); the column is TEXT.
- Using stale admin roots (`/var/www/VenaryAdminMUI`, `betaadmin`); live source is `VenaryService/admin-mui` and nginx root is `admin-mui/dist`.

# Ticket webhook deployment and complete-feature SOL advisory

Use this reference when deploying a Venary Discord ticket candidate that adds webhook identity delivery, live synchronization, realtime admin updates, encrypted webhook storage, leases, or reconciliation, and the owner asks for a SOL review of what already exists and what should be added.
