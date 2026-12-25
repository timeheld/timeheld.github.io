import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';

const root = new URL('../', import.meta.url);
const read = (path) => readFileSync(new URL(path, root), 'utf8');

test('marketing routes serve full pages instead of redirect stubs', () => {
  for (const path of [
    'dist/downloads/index.html',
    'dist/guide/index.html',
    'dist/releases/index.html',
    'dist/404.html',
  ]) {
    const html = read(path);
    assert.doesNotMatch(html, /<meta name="robots" content="noindex">/);
    assert.doesNotMatch(html, /<meta http-equiv="refresh"/);
    assert.doesNotMatch(html, /location\.replace\('\/'\)/);
    assert.match(html, /<header class="site-header">/);
  }
});

test('preserved originals for restored pages were moved out of preserved/full-site', () => {
  for (const path of [
    'preserved/full-site/index.html',
    'preserved/full-site/downloads/index.html',
    'preserved/full-site/guide/index.html',
    'preserved/full-site/releases/index.html',
    'preserved/full-site/404.html',
  ]) {
    assert.equal(existsSync(new URL(path, root)), false, path);
  }
  assert.ok(existsSync(new URL('preserved/full-site/privacy/index.html', root)));
});
