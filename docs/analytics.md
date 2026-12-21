# Analytics and search access

How this repo reads traffic and search data for citizix.com, and the monthly routine that
uses it. Everything here is read-only. No key files are kept in the repo or on disk.

| Source | Identifier | Access | Used by |
|---|---|---|---|
| Google Analytics 4 | property `404070720` (measurement ID `G-3N524KGTGT` in `config.yaml`) | service account impersonation | `make ga-report` |
| Google Search Console | `sc-domain:citizix.com` (Domain property, DNS-verified) | service account impersonation | `make ga-report` |
| Bing Webmaster Tools | `https://citizix.com/` | API key in the macOS keychain | `make ga-report` |
| IndexNow (Bing, Yandex, Seznam, Naver) | key file `static/c40f9296b79e4f61a2c54207c00106ce.txt` | public key, by design | `make indexnow` |
| AdSense | publisher `pub-9201847173572708` (`static/ads.txt`) | web UI only | read by hand |

## Google: service account impersonation

- GCP project: `citizix-513409`
- Service account: `ga-reader@citizix-513409.iam.gserviceaccount.com`. It has no IAM roles and no keys.
- Human account: `ektowett@gmail.com`. It holds `roles/iam.serviceAccountTokenCreator` on the service account.

### One-time setup (done 2026-11-01/02)

UI steps:
- GCP → IAM → Service Accounts: create `ga-reader` and grant it no roles.
- GA4 → Admin → Property access management: add the service account email as **Viewer**.
- Search Console → Settings → Users and permissions: add the service account email as **Restricted**.
- Search Console → Settings → Associations: associate GA4 property `404070720`.

CLI steps:

```sh
gcloud services enable analyticsdata.googleapis.com searchconsole.googleapis.com --project citizix-513409

gcloud iam service-accounts add-iam-policy-binding ga-reader@citizix-513409.iam.gserviceaccount.com \
  --member=user:ektowett@gmail.com \
  --role=roles/iam.serviceAccountTokenCreator
```

### Getting a token

```sh
SA=ga-reader@citizix-513409.iam.gserviceaccount.com
GA_TOKEN=$(gcloud auth print-access-token --account=ektowett@gmail.com \
  --impersonate-service-account=$SA --scopes=https://www.googleapis.com/auth/analytics.readonly)
SC_TOKEN=$(gcloud auth print-access-token --account=ektowett@gmail.com \
  --impersonate-service-account=$SA --scopes=https://www.googleapis.com/auth/webmasters.readonly)
```

gcloud prints two `WARNING:` lines about impersonation and `--scopes`. They are harmless, and the token works.

### GA4 Data API

```sh
curl -s -X POST "https://analyticsdata.googleapis.com/v1beta/properties/404070720:runReport" \
  -H "Authorization: Bearer $GA_TOKEN" -H "Content-Type: application/json" \
  -d '{"dateRanges":[{"startDate":"28daysAgo","endDate":"yesterday"}],
       "dimensions":[{"name":"landingPage"}],
       "metrics":[{"name":"sessions"},{"name":"engagementRate"}],"limit":20}'
```

Useful dimensions: `yearMonth`, `landingPage`, `sessionDefaultChannelGroup`, `sessionSource`,
`country`, `deviceCategory`, `pageTitle`, `pagePath`, `eventName`.
Schema: https://developers.google.com/analytics/devguides/reporting/data/v1/api-schema

### Search Console API

```sh
SC=https://searchconsole.googleapis.com
SITE=sc-domain%3Acitizix.com

# Search analytics: data lags 2-3 days, 16 months of history
curl -s -X POST -H "Authorization: Bearer $SC_TOKEN" -H "Content-Type: application/json" \
  "$SC/webmasters/v3/sites/$SITE/searchAnalytics/query" \
  -d '{"startDate":"2026-10-01","endDate":"2026-10-31","dimensions":["query"],"rowLimit":25}'

# Sitemaps
curl -s -H "Authorization: Bearer $SC_TOKEN" "$SC/webmasters/v3/sites/$SITE/sitemaps"

# URL inspection: index status of one URL (quota 2,000/day)
curl -s -X POST -H "Authorization: Bearer $SC_TOKEN" -H "Content-Type: application/json" \
  "$SC/v1/urlInspection/index:inspect" \
  -d '{"inspectionUrl":"https://citizix.com/","siteUrl":"sc-domain:citizix.com"}'
```

`siteUrl` must be `sc-domain:citizix.com`, not `https://citizix.com/`.

The API does not cover these, so use the web UI: Page indexing totals, Manual actions, Security
issues, Crawl stats, and **Request indexing** (about 10 URLs/day).

### Troubleshooting

- `403 ACCESS_TOKEN_SCOPE_INSUFFICIENT`: the token came from `gcloud auth application-default ...`, which only
  carries cloud-platform. Use `gcloud auth print-access-token --impersonate-service-account=... --scopes=...` as shown above.
- `403 User does not have sufficient permissions for this property`: the service account is not a Viewer
  on GA4, or not a user in Search Console.
- `gcloud auth application-default login --scopes=...analytics.readonly` warns that the scope "will be
  blocked soon for the default client ID". Don't use user credentials for this; impersonate the service account.
- If gcloud itself fails (expired login, missing role), `make ga-report` shows gcloud's own error message.
  Re-run `gcloud auth login` as ektowett@gmail.com.

## Bing Webmaster Tools

- Site imported from Search Console on 2026-11-03. Sitemap: `https://citizix.com/sitemap.xml`.
- API key: Bing Webmaster → Settings (gear) → API access → API Key. Store it in the keychain so it never
  lands in a file:

  ```sh
  security add-generic-password -a ektowett -s bing-webmaster-api -w   # prompts; nothing echoed
  ```

  Scripts read it with `security find-generic-password -s bing-webmaster-api -w`, or from `BING_API_KEY` if that is set.
- API base: `https://ssl.bing.com/webmaster/api.svc/json/<Method>?siteUrl=https://citizix.com/&apikey=$KEY`.
  Useful methods: `GetRankAndTrafficStats` (daily clicks/impressions, about 6 months), `GetQueryStats`, `GetPageStats`,
  `GetCrawlStats`, `GetCrawlIssues`. Dates come back as `/Date(<ms>)/`.
- The API does not cover these, so use the web UI: **Recommendations** (SEO issues such as "Title too long" > 70 chars),
  Site Explorer and Backlinks.

## IndexNow

IndexNow pushes changed URLs to Bing (and to Yandex, Seznam and Naver) within minutes. Google does not use it; it reads the sitemap.
The key is public by design: the engines check ownership by fetching `https://citizix.com/<key>.txt`.

```sh
make indexnow            # sitemap URLs with lastmod in the last 7 days
make indexnow DAYS=30
make indexnow ALL=1      # every sitemap URL (one-off resync, e.g. after mass title changes)
```

Run it after a merge to `main` has deployed. It builds locally first, so run it on the same commit that is live.

## AdSense

There is no API access. In AdSense → Reports, choose a date range, then copy page RPM, page views, impressions
and earnings by hand. The baseline (Aug–Nov 2026, page RPM €0.10) is recorded on issue #58.

## Monthly routine

After the 3rd of each month (Search Console lags 2-3 days):

1. `make ga-report INDEX=1` (about 5 min). It prints a markdown table covering GA4, Search Console, Bing,
   the top landing pages, 404s, and index coverage for every post URL in the sitemap.
2. Add the AdSense page RPM by hand.
3. Paste the result as a comment on the roadmap issue (#59) and note what changed.

"Human" traffic in the report means Organic Search sessions. About 75% of all sessions are bots
(Cloudflare Bot Fight Mode is on since Nov 2026), and bots rarely arrive with a search referrer.

## Prioritize refreshes with traffic data

Run `make refresh-triage ANALYTICS=1` after configuring the read-only Google
access above. Plain `make refresh-triage` stays offline. For JSON use
`uv run --project scripts scripts/refresh_triage.py --analytics --json`.

The comparison uses consecutive 28-day periods ending four days before the
report date. It joins Hugo's published paths to GA4 organic landing sessions
and Search Console page results. Each ten lost sessions and each ten lost
clicks add one point, capped at ten per source. Pages below 2% click-through
rate gain one point per 500 impressions, capped at ten. These are editorial
heuristics. Both sources can reflect the same traffic loss. Missing observations
never count as zero. An unmatched post keeps its offline score. The command
reports coverage on stderr and fails if no posts match or a request fails.
