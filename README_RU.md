# Free Money Radar — cloud starter

## Deploy (free tier)
1. Create/sign in to a GitHub account.
2. Create a **public** repository named `free-money-radar`.
3. Upload all files and folders from this package to the repository root.
4. Open **Settings → Pages** and choose **GitHub Actions** as the build/deployment source.
5. Open **Actions → Update Free Money Radar → Run workflow** once.
6. After a successful run, open the Pages URL shown in the repository's Pages settings.

The workflow also runs daily at 05:23 UTC. GitHub Actions schedules can be delayed during high load.
Public repositories have free standard Actions usage; review GitHub's current plan and limits.

## What this starter does
- Fetches public RSS/Atom feeds.
- Deduplicates items by URL and keeps the latest 500.
- Builds a static dashboard in `docs/`.
- Publishes the dashboard through GitHub Pages.

## Critical limitations
This is a feed monitor, not an earning bot. It does not create accounts, pass KYC,
complete surveys, click ads, farm referrals, sign blockchain transactions, or withdraw funds.
A listed campaign is not verified as available in Romania or guaranteed to pay.
The RSS endpoints in `sources.json` are starter examples and may need replacement.
Verify every offer on its official site.

Never store passwords, 2FA codes, wallet seed phrases, private keys, or exchange API secrets
in this repository. It is public. Do not enable spending permissions on any API key.
No paid service is required for this starter, but free-tier terms and quotas can change.

## Customize sources
Edit `sources.json`, adding only public RSS/Atom feed URLs you are permitted to access.
Keep feeds limited and respect each provider's terms and robots/access policies.
