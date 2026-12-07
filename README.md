# Timeheld website

Buildless marketing site for Timeheld. Editable HTML, CSS and JavaScript live in `dist/`.
The website source is maintained on `main` in `timeheld/timeheld.github.io`; the repository retains its GitHub Pages workflow. The separate `TimeheldWebsite` checkout is the older Sites version; this checkout is the current public source.

## Preview

Run `python3 -m http.server 4318 --bind 127.0.0.1 --directory dist` and open
http://127.0.0.1:4318. No dependency installation or build step is required.

## Coming-soon placeholder

`/` currently serves a minimal placeholder (`dist/index.html`): the Timeheld logo,
"Coming soon", a `mailto:support@timeheld.app` link, a "Follow @timeheld.app on
Instagram for announcements" line (https://www.instagram.com/timeheld.app/, new tab,
`rel="noopener noreferrer"`, inline SVG glyph), and the shared legal footer. The full
homepage is preserved unchanged at `preserved/full-site/index.html` (not deployed).
`/downloads/`, `/guide/`,
`/releases/` and `404.html` are noindex redirect stubs to `/`; their originals (and the old
privacy page) are preserved unchanged in `preserved/full-site/`.
Tag `full-site-before-placeholder` marks the pre-placeholder state. See `RESTORE-FULL-SITE.md` to restore at launch.
The placeholder uses a self-hosted Basic Latin subset of Inter
(`dist/assets/fonts/`, SIL OFL 1.1, licence alongside). It makes no external requests.

## Legal documents

The **Legal** footer link opens `/legal/`, the permanent hub for current documents
and previous versions. `legal-documents.json` lists their URLs, versions and effective
dates. `node legal-generate.mjs` generates `dist/legal/index.html` and `dist/_redirects`
from that file and updates PDF URLs in the fallback pages as needed. The Cloudflare
build runs the generator first. Both generated files are kept in `dist/` for buildless preview.

| Permanent URL | PDF |
| --- | --- |
| `/privacy/` | Timeheld Privacy Policy (English) |
| `/terms/` | Timeheld Terms of Use (English) |
| `/fr/privacy/` | Politique de confidentialité de Timeheld (Canadian French) |
| `/fr/terms/` | Conditions d'utilisation de Timeheld (Canadian French) |

Cloudflare uses `dist/_redirects` to send a 302 to each PDF from its URL with or
without a trailing slash. Each route also has an `index.html` with immediate meta
refresh, a canonical link to the PDF and fallback links. The HTML works on other
static hosts, including the local preview. The Cloudflare build generates
`dist/_headers` with `Content-Disposition: inline` and `Content-Type: application/pdf`
for PDFs and detaches the site's Content Security Policy for those files only.

The Timeheld Beta Privacy Policy v1.6, effective October 31, 2026, is archived at
`/privacy/archive/2026-10-31/` with its approved wording and a `noindex` tag.
The Timeheld Website Privacy Notice v1.0 remains at `/privacy/website/`.
The hub, placeholder, archive, website notice and PDF fallback pages share a footer.
Legal comes first, followed by Privacy Policy, Terms of Use, Politique de
confidentialité, Conditions d'utilisation and Website privacy.

For version updates, follow the publishing steps in [LEGAL-UPDATES.md](LEGAL-UPDATES.md).

## Release status

Public app downloads remain disabled at the user's request. No app binaries,
ZIPs, profiles, certificates, native host executables or developer credentials
belong in this website or its public source repository.

Browser status: Safari is bundled with the Mac app. Chrome, Edge and Firefox
are shown as "Under development" everywhere on the site, with no public
unpacked/temporary/developer-mode install steps. Keep the `#chrome`, `#edge`,
`#firefox` and `#browser-previews` anchors so existing links keep working.
Do not invent browser store URLs or imply public availability. Replace the
status with a real listing link only after a store release and end-to-end
customer setup are verified. `tests/site-content.test.mjs` enforces this.

Analytics imagery uses synthetic data from the app's isolated renderer.
The interactive timer is a presentation demo; it never blocks browser sites.

## Checks

Run `node --input-type=module --check < dist/site.js`,
`node --test tests/*.test.mjs`, and `python3 check-site.py`.

Timer and Superfocus use ten-second countdowns. Stopwatch counts up until
the visitor pauses or resets it, with minutes and hours formatted correctly. The phone shield follows running, paused and finished states.
Superfocus disables pause, reset and mode changes until its commitment ends.
The simulated shield follows the native iPhone ShieldConfiguration source: the
52×56 mark, dark background, mode-specific text, and green/red Close button.
Close dismisses the simulated app; reopening Safari while focusing shows the shield again.
This website animation never changes the visitor’s real device.

Pause/resume uses explicit state actions. Clock ticks leave controls untouched;
controller regression checks cover repeated pause/resume, ticker ownership and phone state.

Layout QA includes all preview modes at 320, 390, 768, 1024, 1440 and
1920 CSS pixels, long stopwatch labels, and the supporting pages. Clock
explanations sit outside the dial and status rows wrap without clipping.

## Cloudflare automatic deployments

Push website changes to `main` in `timeheld/timeheld.github.io` to deploy
automatically to https://timeheld-website.jk12-development.workers.dev/.
Other branches do not deploy automatically. Failed checks keep the previous
deployment in place.

Cloudflare Workers Builds runs `node cloudflare-build.mjs`, followed by
`npx --yes wrangler@4.156.0 deploy --config wrangler.generated.json`.
The build runs the website checks, rejects development files and private
credentials in `dist/`, regenerates Content Security Policy hashes, and
publishes only `dist/`. The Wrangler configuration is generated during the build.

Cloudflare's GitHub app is restricted to this website repository. Native app
source and private app repositories are outside its access. Build credentials
stay in Cloudflare and are not included in the public website.

View results in the `timeheld-website` Worker under Settings → Builds or
Deployments. This integration does not change DNS or support email routing.
