# Cloudflare Pages: access and debugging

The site deploys on **Cloudflare Pages**, project `citizix`, account `0481154e58ae5e95e603b05b0e60c8d1`
(the account ID is not a secret; it is in every dashboard URL). Each push to `main` builds with `./build.sh`
and deploys. The build result shows on the commit as the **Cloudflare Pages** check run, but that check
links to the dashboard and carries no log. Use the API to read the log from the terminal.

## One-time setup

1. Create an API token: dashboard → My Profile → API Tokens → **Create Token** → **Create Custom Token**.
   - Permissions: **Account → Cloudflare Pages → Read**
   - Account resources: the citizix account only
   - No IP filter or TTL needed. Read access can't change a deploy.
2. Store the token in the macOS keychain so it never lands in a file or in shell history:

   ```sh
   security add-generic-password -a ektowett -s cloudflare-api-token -w   # prompts; nothing echoed
   ```

   `make cf-logs` reads it with `security find-generic-password -s cloudflare-api-token -w`, or from
   `CLOUDFLARE_API_TOKEN` if that is set. To rotate it, run `security delete-generic-password -s cloudflare-api-token`,
   then add the new one.

## Read build logs

```sh
make cf-logs                     # last 5 deployments, then the build log of the newest
make cf-logs DEPLOY=b6d6b6c4     # log of one deployment (short id from the list, or the dashboard URL)
make cf-logs LINES=200           # more of the log (default 60)
```

The list columns are short id, created (UTC), commit, environment, and stage/status. A failure in stage
`build` comes from our code or `build.sh`. A failure in `initialize`, `clone_repo` or `deploy` is usually
Cloudflare's: check <https://www.cloudflarestatus.com/>.

## Wrangler (optional)

[Wrangler](https://developers.cloudflare.com/workers/wrangler/) needs no install; run it with `npx`. It does
not show Pages build logs (use `make cf-logs` for those), but it can list deployments:

```sh
CLOUDFLARE_ACCOUNT_ID=0481154e58ae5e95e603b05b0e60c8d1 \
CLOUDFLARE_API_TOKEN="$(security find-generic-password -s cloudflare-api-token -w)" \
  npx wrangler pages deployment list --project-name citizix
```

For anything that changes state, such as a manual deploy, run `npx wrangler login` instead. It opens a
browser OAuth flow and keeps its own token in `~/Library/Preferences/.wrangler/`. Run `npx wrangler logout`
when you're done.

## Retry a failed deploy

Dashboard → Workers & Pages → citizix → Deployments → the failed one → **Retry deployment**. The Read token
can't do this, on purpose. Never push an empty commit to `main` to trigger a rebuild.

## API reference

Base: `https://api.cloudflare.com/client/v4/accounts/<account>/pages/projects/citizix/deployments`

- `GET <base>?per_page=5` lists deployments: `id`, `short_id`, `latest_stage`, `deployment_trigger.metadata.commit_hash`.
- `GET <base>/<id>/history/logs` returns the build log as `result.data[].line`.

## Preview fails before build.sh starts

If asdf requests a release named `vHUGO_VERSION`, check the Pages project's
**Preview** environment variables separately from **Production**. Set
`HUGO_VERSION` to the numeric Hugo version pinned in
[CI](../.github/workflows/ci.yml), currently `0.172.4`. A literal variable name
causes a download failure before the repository build command can run.
Retry the preview after correcting the setting.
