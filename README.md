# Reconnect Studio website

The live site at **studioreconnect.com**. A hand-coded rebuild of the original Framer design
(reconnectstudio.framer.website): plain HTML, CSS and JavaScript, no build step.

## Files

| Path | What it is |
| --- | --- |
| `public/index.html` | All page content and sections |
| `public/styles.css` | Design tokens (colours, type, spacing) at the top, then one block per section |
| `public/main.js` | Nav, mobile menu, marquees, stats counter, service tabs, contact form |
| `wrangler.jsonc` | Cloudflare Worker config that serves `public/` |
| `content/projects.json` | Case study content. Set `published: true` to build and link a project |
| `templates/case-study.html` | Case study page template (sections with no content are left out) |
| `build.py` | Builds `public/work/<slug>/` pages and the `dist/` upload bundle |
| `docs/` | Voice and sitemap notes |

## Publishing

The site is the Cloudflare Worker **reconnect-studio-website**, attached to `studioreconnect.com`
and `www.studioreconnect.com`.

**Today:** run `python3 build.py`, then in Cloudflare open Workers & Pages → reconnect-studio-website →
New deployment, and upload the `dist/` folder. (The bundle inlines the CSS and JS, because the dashboard
uploader serves separate .css/.js files without content types.)

**Automatic option:** `.github/workflows/deploy.yml` deploys `public/` on every push to `main` once the
repository secret `CLOUDFLARE_API_TOKEN` exists (Cloudflare token template "Edit Cloudflare Workers").
Until that secret is added the workflow fails harmlessly.

The previous Worker, **studiowebsite**, is detached from the domain but not deleted. The Cloudflare
redirect rule "Redirect to Framer site" is switched off; switch it on to send visitors to Framer again.

## Notes

- Images are loaded from Framer's image CDN (`framerusercontent.com`). If the Framer project is
  ever deleted, download the images into `public/images/` and update the `src` paths.
- The contact form posts to FormSubmit (formsubmit.co), which emails `studiosreconnect@gmail.com`.
  The very first submission sends a one-time activation email to that inbox; click the link in it.
- Five testimonials are kept in an HTML comment in the Testimonials section until they are
  confirmed as real. Move a `<figure>` out of the comment to show it.
- Legal links still point at the Framer site's Terms and Privacy pages.
