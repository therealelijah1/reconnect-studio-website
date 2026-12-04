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
| `docs/` | Voice and sitemap notes |

## Publishing

Cloudflare builds from the `main` branch. Every push to `main` goes live on studioreconnect.com
within about a minute. No build command is needed; the deploy command is `npx wrangler deploy`.

## Notes

- Images are loaded from Framer's image CDN (`framerusercontent.com`). If the Framer project is
  ever deleted, download the images into `public/images/` and update the `src` paths.
- The contact form posts to FormSubmit (formsubmit.co), which emails `studiosreconnect@gmail.com`.
  The very first submission sends a one-time activation email to that inbox; click the link in it.
- Five testimonials are kept in an HTML comment in the Testimonials section until they are
  confirmed as real. Move a `<figure>` out of the comment to show it.
- Legal links still point at the Framer site's Terms and Privacy pages.
