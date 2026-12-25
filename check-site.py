from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import json
import re

root = Path(__file__).parent / 'dist'
errors = []
preserved = Path(__file__).parent / 'preserved' / 'full-site'
legal_documents = json.loads((root.parent / 'legal-documents.json').read_text(encoding='utf-8'))
LEGAL_PDFS = {document['permanentUrl']: document['pdf'] for document in legal_documents['documents'] if document.get('pdf')}
LEGAL_WRAPPERS = [route.lstrip('/') + 'index.html' for route in LEGAL_PDFS]
ARCHIVED_PRIVACY = 'privacy/archive/2026-10-31/index.html'
LIVE_NOTICE = 'privacy/website/index.html'
APP_STORE = 'https://apps.apple.com/app/timeheld/id6833243365'
MARKETING = ['index.html', 'downloads/index.html', 'guide/index.html', 'releases/index.html', '404.html']

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = []
        self.main = 0
        self.title = 0
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.append(a['id'])
        if tag == 'main':
            self.main += 1
        if tag == 'title':
            self.title += 1
        for k in ['href', 'src']:
            if k in a:
                self.links.append(a[k])
        if tag == 'img' and 'alt' not in a:
            errors.append('Image missing alt')

for file in list(root.rglob('*.html')):
    text = file.read_text()
    parsed = Page()
    parsed.feed(text)
    rel = file.relative_to(root).as_posix()
    if parsed.main != 1 or parsed.title != 1:
        errors.append(f'{file}: missing/duplicate landmarks or title')
    if len(parsed.ids) != len(set(parsed.ids)):
        errors.append(f'{file}: duplicate IDs')
    if 'noindex' in text and rel not in [ARCHIVED_PRIVACY] and not rel.startswith('privacy/') and not rel.startswith('terms/') and not rel.startswith('fr/') and rel != 'legal/index.html':
        # archived beta may noindex; legal wrappers redirect; marketing must not
        if rel in MARKETING:
            errors.append(f'{file}: marketing page must not noindex')
    for link in parsed.links:
        u = urlsplit(link)
        if u.scheme or u.netloc:
            continue
        target = root / unquote(u.path.lstrip('/')) if u.path.startswith('/') else file.parent / unquote(u.path)
        if not u.path:
            target = file
        if target.is_dir():
            target = target / 'index.html'
        if not target.exists():
            errors.append(f'{file}: broken local link {link}')
        elif u.fragment and target.suffix == '.html':
            p = Page()
            p.feed(target.read_text())
            if u.fragment not in p.ids:
                errors.append(f'{file}: missing anchor {link}')
    if re.search(r"href=['\"][^'\"]*\.(zip|dmg|pkg)(['\"?#])", text):
        errors.append(f'{file}: forbidden app-download link')

# Marketing pages: App Store on home + downloads; Mac coming soon honesty; legal footer nav
home = (root / 'index.html').read_text()
downloads = (root / 'downloads/index.html').read_text()
if 'Coming soon' not in home and 'coming soon' not in home:
    errors.append('Homepage must still say Mac is coming soon')
if APP_STORE not in home or 'app-store-badge' not in home:
    errors.append('Homepage must include the App Store badge linking to the live listing')
if 'download-on-the-app-store.svg' not in home:
    errors.append('Homepage must use the official App Store badge asset')
if 'id="ios"' not in downloads or 'id="mac"' not in downloads:
    errors.append('Downloads page must expose #ios and #mac anchors')
if APP_STORE not in downloads or 'app-store-badge' not in downloads:
    errors.append('Downloads page must include the App Store badge')
if 'Coming soon' not in downloads:
    errors.append('Downloads page must label Mac as Coming soon')
if re.search(r'http-equiv="refresh"|location\.replace', home):
    errors.append('Homepage must not redirect')
for rel in MARKETING:
    page = (root / rel).read_text()
    if 'footer-legal' not in page or '/legal/' not in page or '/privacy/website/' not in page:
        errors.append(f'dist/{rel}: marketing footer must include legal nav')
    if 'noindex' in page or 'http-equiv="refresh"' in page:
        errors.append(f'dist/{rel}: must not be a redirect stub')

# Preserved privacy markup kept for reference only
preserved_privacy = preserved / 'privacy' / 'index.html'
if not preserved_privacy.exists() or '<h2 id="contact">Contact</h2>' not in preserved_privacy.read_text():
    errors.append('Preserved privacy page missing or lost its contact section')

# Archived beta privacy policy
archive_url = 'https://timeheld.app/privacy/archive/2026-10-31/'
priv = (root / ARCHIVED_PRIVACY).read_text() if (root / ARCHIVED_PRIVACY).exists() else ''
for need in ['<title>Timeheld Beta Privacy Policy — Timeheld</title>', f'<link rel="canonical" href="{archive_url}">', f'<meta property="og:url" content="{archive_url}">', '<meta name="robots" content="noindex">', '<meta name="description" content="', '<h1>Timeheld Beta Privacy Policy</h1>', '<dd>1.6</dd>', 'src="/assets/wordmark-light.svg"']:
    if need not in priv:
        errors.append(f'dist/{ARCHIVED_PRIVACY}: archived policy page missing {need}')
for bad in ['http-equiv="refresh"', 'location.replace', '<script', '<iframe', '<form', 'http://', 'Draft', 'DRAFT']:
    if bad in priv:
        errors.append(f'dist/{ARCHIVED_PRIVACY}: archived policy page must not contain {bad}')
if re.findall(r'(?:src|href)="(https?://[^"]*)"', priv) != [archive_url]:
    errors.append(f'dist/{ARCHIVED_PRIVACY}: only the canonical URL may be absolute')

# Website privacy notice
notice = (root / LIVE_NOTICE).read_text() if (root / LIVE_NOTICE).exists() else ''
for need in ['<title>Timeheld Website Privacy Notice</title>', '<link rel="canonical" href="https://timeheld.app/privacy/website/">', '<meta name="description" content="', '<h1>Timeheld Website Privacy Notice</h1>', '<dd>1.0</dd>', 'src="/assets/wordmark-light.svg"', '<a href="mailto:support@timeheld.app">']:
    if need not in notice:
        errors.append(f'dist/{LIVE_NOTICE}: website notice page missing {need}')
for bad in ['noindex', 'http-equiv="refresh"', 'location.replace', '<script', '<iframe', '<form', 'http://', 'Draft', 'DRAFT']:
    if bad in notice:
        errors.append(f'dist/{LIVE_NOTICE}: website notice page must not contain {bad}')
if re.findall(r'(?:src|href)="(https?://[^"]*)"', notice) != ['https://timeheld.app/privacy/website/']:
    errors.append(f'dist/{LIVE_NOTICE}: only the canonical URL may be absolute')

# Legal PDFs + redirects
expected_redirects = []
for route, pdf_url in LEGAL_PDFS.items():
    pdf = root / pdf_url.lstrip('/')
    if not pdf.is_file():
        errors.append(f'{pdf}: missing legal PDF')
    else:
        with pdf.open('rb') as source:
            if source.read(4) != b'%PDF':
                errors.append(f'{pdf}: missing PDF signature')
    wrapper = root / route.lstrip('/') / 'index.html'
    html = wrapper.read_text() if wrapper.is_file() else ''
    for need in [f'<meta http-equiv="refresh" content="0; url={pdf_url}">', f'<link rel="canonical" href="https://timeheld.app{pdf_url}">', f'<a href="{pdf_url}">']:
        if need not in html:
            errors.append(f'{wrapper}: PDF wrapper missing {need}')
    expected_redirects.extend([f'{route.rstrip("/")} {pdf_url} 302', f'{route} {pdf_url} 302'])
redirects = root / '_redirects'
if not redirects.is_file() or redirects.read_text().splitlines() != expected_redirects:
    errors.append('dist/_redirects: expected a 302 to each legal PDF from its route with and without a trailing slash')

ALLOWED_EMAILS = {'support@timeheld.app'}
for file in list(root.rglob('*')) + list(preserved.rglob('*')):
    if file.is_file() and file.suffix.lower() in ['.html', '.js', '.mjs', '.css', '.txt', '.webmanifest', '.svg', '.json', '.xml']:
        for email in set(re.findall(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}', file.read_text(errors='ignore'))):
            if email.lower() not in ALLOWED_EMAILS:
                errors.append(f'{file}: unapproved email address {email}')
for file in root.rglob('*'):
    if not file.is_file():
        continue
    if file.name.lower().startswith(('app-store', 'open-decisions')):
        # allow official badge asset download-on-the-app-store.svg
        if file.name.lower().startswith('app-store') and file.suffix.lower() in ['.md', '.pdf', '.txt', '.html']:
            errors.append(f'Unapproved legal source file: {file}')
    if file.suffix.lower() in ['.zip', '.dmg', '.pkg', '.mobileprovision', '.provisionprofile', '.p8', '.p12', '.pem']:
        errors.append(f'Forbidden distributable or sensitive file: {file}')

assert not errors, '\n'.join(errors)
print(f'Passed: {len(list(root.rglob("*.html")))} public pages, {len(LEGAL_PDFS)} legal PDFs and their redirects, marketing launch pages active, all local links/anchors, landmarks and alt text; no app binary downloads, sensitive files or unapproved email addresses.')
