# Updating legal documents

Keep `/legal`, `/privacy`, `/terms`, `/fr/privacy`, `/fr/terms` and
`/privacy/website/` permanent. Use trailing slashes for links on the site.
Keep the PDF redirects at `302` so they can point to new versions.

1. Add the new approved PDF byte-for-byte under its route directory in `dist/`.
   For the website notice, have the new approved HTML ready.
2. Edit the matching entry in `legal-documents.json`. Update `version`,
   `effectiveDate` and, for a PDF, `pdf`. Keep `permanentUrl` the same.
3. Move the previous approved PDF or HTML page to a dated archive path in `dist/`.
   Add its `title`, `version`, `effectiveDate` and `url` under `archives` in the
   manifest. Archives stay recorded there and remain reachable at their URLs,
   but `/legal/` lists only the current documents. For an HTML archive, set its own canonical and `noindex` metadata,
   and add it to the public HTML allowlists in `check-site.py` and
   `tests/redirect-stubs.test.mjs`. Preserve its approved article wording and
   place the new notice at the permanent URL.
4. Run `node legal-generate.mjs` or `node cloudflare-build.mjs`. Include the
   generated hub and redirects in the PR. If a wrapper fallback sentence still
   mentions an old filename, check the wrapper. The generator updates the refresh,
   canonical and fallback link URLs.
5. Update the filename and SHA-256 pin for the approved PDF in
   `tests/legal-pdfs.test.mjs`. For an approved website notice update, update its
   checks in `check-site.py` and `tests/website-privacy-notice.test.mjs`. Run `node --test tests/*.test.mjs` and
   `python3 check-site.py`.
6. Open a PR. Do not merge or deploy without JK's approval.

Never publish internal files such as `App-Store-Privacy-Label-Answers` or
`open-decisions.md`. Preserve published PDF bytes for every version still in use,
including when moving a PDF to the archive.
