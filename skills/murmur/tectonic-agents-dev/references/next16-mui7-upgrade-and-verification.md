# Next 16 + MUI 7 upgrade and acceptance notes

Use this branch when upgrading the Tecton dashboard across Next/React/MUI majors.

## Pin a coherent candidate

- Pin exact versions in both `dashboard/package.json` and `dashboard/package-lock.json`; run `npm ci` and verify installed versions.
- The verified compatible candidate from this workflow was Next `16.3.0`, React/React DOM `19.2.8`, MUI Material/icons/material-nextjs `7.3.10`, and MUI X Data Grid `8.29.2` on Node `22.23.1`.
- Use `@mui/material-nextjs/v16-appRouter` for Next 16. MUI 7 removed the old `@mui/material/Grid2` import path; migrate to `@mui/material/Grid` and preserve the v7 `size={{ xs: 12, md: 6 }}` API.

## Next 16 migration gates

- Rename `src/middleware.ts` to `src/proxy.ts` and rename the exported function to `proxy`; verify the matcher compiles and the redirect/cookie path is exercised.
- Next 16 may rewrite `tsconfig` JSX to `react-jsx`; read back the diff rather than treating the automatic edit as noise.
- Replace removed `next lint` with ESLint 9 flat config and `eslint-config-next`; run lint and record warnings separately from errors.
- Do not solve a new major upgrade by silently disabling all React lint rules. If legacy code requires exceptions, scope them narrowly and record the debt.

## MUI X v8 destructive-selection pitfall

`GridRowSelectionModel` is `{ type: 'include' | 'exclude'; ids: Set<GridRowId> }`. For `include`, `ids` are selected rows; for `exclude`, `ids` are deselected rows and the selected set is the loaded row set minus those IDs. Any admin bulk ban/delete/export action must branch on `type`; iterating `ids` unconditionally can target the wrong accounts. Bound destructive bulk actions explicitly to the loaded/authorized row set unless a server-side selection contract exists.

## Fresh evidence and deployment boundary

- Candidate build evidence is not production evidence. Verify source/lockfile/installed/standalone versions together, then run fresh `npm ci`, typecheck, lint, and `NEXT_PUBLIC_USE_MOCK=0 npm run build` against the exact candidate.
- Confirm standalone output and proxy compilation. Run a local `next start` redirect/cookie smoke test when possible; full browser/visual QA and live nginx/TLS traffic remain separate gates.
- Independent review must inspect the exact candidate and must not reuse worker prose or stale `.next` artifacts as acceptance evidence. Deployment, restart, symlink changes, and public cutover remain separately authorized effects.
- Keep docs synchronized (`AGENTS.md`, dashboard spec, `.env.example`) when the stack or mock/live semantics change.
