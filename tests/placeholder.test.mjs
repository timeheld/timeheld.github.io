import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';

const root = new URL('../', import.meta.url);
const read = (path) => readFileSync(new URL(path, root), 'utf8');
const APP_STORE = 'https://apps.apple.com/app/timeheld/id6833243365';

test('homepage is the full marketing site, not the coming-soon placeholder', () => {
  const home = read('dist/index.html');
  assert.match(home, /<title>Timeheld — Make the time count<\/title>/);
  assert.doesNotMatch(home, /Coming soon<\/h1>/);
  assert.doesNotMatch(home, /placeholder-logo/);
  assert.match(home, /<header class="site-header">/);
  assert.match(home, /id="browsers"/);
  assert.match(home, /id="preview"/);
});

test('homepage primary CTA is the official App Store badge for the live iOS app', () => {
  const home = read('dist/index.html');
  assert.match(home, new RegExp(`<a class="app-store-badge" href="${APP_STORE}"`));
  assert.match(home, /src="\/assets\/download-on-the-app-store\.svg"/);
  assert.match(home, /alt="Download on the App Store \(Timeheld for iPhone\)"/);
  assert.match(home, /Mac release status/);
  assert.match(home, /href="\/downloads\/#mac"/);
  assert.ok(existsSync(new URL('dist/assets/download-on-the-app-store.svg', root)));
});

test('downloads page exposes live iOS and coming-soon Mac cards', () => {
  const page = read('dist/downloads/index.html');
  assert.match(page, /id="ios"/);
  assert.match(page, /id="mac"/);
  assert.match(page, /Available now/);
  assert.match(page, /Coming soon/);
  assert.match(page, new RegExp(`<a class="app-store-badge" href="${APP_STORE}"`));
  assert.doesNotMatch(page, /button-unavailable/);
  assert.doesNotMatch(page, /noindex/);
});

test('restored marketing pages are not redirect stubs', () => {
  for (const path of ['dist/index.html', 'dist/downloads/index.html', 'dist/guide/index.html', 'dist/releases/index.html', 'dist/404.html']) {
    const html = read(path);
    assert.doesNotMatch(html, /noindex/);
    assert.doesNotMatch(html, /http-equiv="refresh"/);
    assert.doesNotMatch(html, /location\.replace/);
    assert.match(html, /footer-legal/);
  }
});

test('official App Store badge asset is present and looks like Apple SVG artwork', () => {
  const svg = read('dist/assets/download-on-the-app-store.svg');
  assert.match(svg, /Download_on_the_App_Store_Badge/);
  assert.match(svg, /<svg\b/);
});

test('preserved privacy reference page remains for header/footer markup only', () => {
  assert.ok(existsSync(new URL('preserved/full-site/privacy/index.html', root)));
  assert.match(read('preserved/full-site/privacy/index.html'), /<h2 id="contact">Contact<\/h2>/);
});
