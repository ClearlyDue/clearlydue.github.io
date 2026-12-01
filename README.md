# clearlydue.com

Public site of ClearlyDue, published with GitHub Pages: the full website with free sign-up at `/`, and the design-partner (pilot programme) page at `/pilot/`.
`clearlydue.es` and `www.clearlydue.es` send visitors here (repository `ClearlyDue/clearlydue-es`).

## Files
- `index.html`, `pilot/index.html` and `i18n/`: built from the browser edition (`node build.js`, folder `dist-web`). English and Spanish are inside each page; each other language (48) is a file in `i18n/` loaded only when chosen. Version 1.5.0 (28 Nov 2026): no demo entry; every account starts with a 30-day free trial of Growth (Firm for accounting firms), no card, then stays on the Free plan (up to 5 open invoices) until a paid plan is chosen; paid plans open once ClearlyDue is registered as a company. Account and invoices stay in the visitor's browser. Version 1.6.0 (30 Nov 2026): a short, skippable tour on the first visit to each page of the app (translated, replayable from the ? next to each title or from Help), the menu grouped into Daily work, Planning, Set-up and Account, and browser Back/Forward that move between pages, sections and open invoices (addresses like `#app/approvals`). Version 1.7.0 (30 Nov 2026): changes to a customer's email, language or the signature show at once everywhere (also in other open tabs); approving a reminder sends it straight from the user's own Gmail or Outlook mailbox, or at a scheduled time, and without a connected mailbox opens it in the user's email app. Version 1.7.1 (1 Dec 2026): the Gmail / Outlook connection and scheduled sending were removed at the founder's request (and `oauth.html` with them); approving opens the reminder in the user's own email app, the user presses Send there and can mark it as sent. The live updates of 1.7.0 stay.
- `robots.txt`, `sitemap.xml`: tell search engines what to index. The sitemap lists one address per language for `/` and `/pilot/` (`?lang=fr` and so on) with `hreflang` alternates; regenerate it with `python3 scripts/make_sitemap.py`.
- `og-image.png`, `icon-512.png`, `apple-touch-icon.png`, `favicon-32.png`: images for link previews and icons.
- `404.html`: page for unknown addresses.
- `<32 hex characters>.txt`: IndexNow key file (proves to search engines that this site sends the notifications).
- `scripts/indexnow.py`, `scripts/seo_audit.py`, `.github/workflows/seo.yml`: search automation (below).

## Search automation (runs on GitHub, free)
- **Every publish** (push to `main`): after two minutes, all page addresses are sent to IndexNow (Bing, Yandex, Seznam, Naver, Yep).
- **Every Monday 07:17 (Barcelona):** Lighthouse runs on the live site and the site is checked (title, description, language alternates, structured data, robots, sitemap, images, 404, the .es redirect). The result is opened as a GitHub issue labelled `seo-report`. Run it any time from Actions → SEO automation → Run workflow.

## Search engine accounts
- Google Search Console (account clearlydue.team@gmail.com): property `https://clearlydue.com/` verified on 27 Nov 2026 with the file `googled157c10a789465ea.html` (do not delete it); `sitemap.xml` submitted the same day (50 addresses found). Google does not use IndexNow.
- Bing Webmaster Tools (optional): import the site from Search Console, so Bing reports clicks and positions too.
