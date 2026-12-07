from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import json
import re
root=Path(__file__).parent/'dist'
errors=[]
preserved=Path(__file__).parent/'preserved'/'full-site'
preserved_home=preserved/'index.html'
# Pages hidden behind redirect stubs while the coming-soon placeholder is live.
STUBS=['downloads/index.html','guide/index.html','releases/index.html','404.html']
# The final policies use PDF redirects with static HTML fallbacks.
legal_documents=json.loads((root.parent/'legal-documents.json').read_text(encoding='utf-8'))
LEGAL_PDFS={document['permanentUrl']:document['pdf'] for document in legal_documents['documents'] if document.get('pdf')}
LEGAL_WRAPPERS=[route.lstrip('/')+'index.html' for route in LEGAL_PDFS]
ARCHIVED_PRIVACY='privacy/archive/2026-10-31/index.html'
LIVE_NOTICE='privacy/website/index.html'
LEGAL_FOOTER=(
 '<footer class="site-legal"><a href="/legal/">Legal</a> '
 '<a href="/privacy/">Privacy Policy</a> '
 '<a href="/terms/">Terms of Use</a> '
 '<a href="/fr/privacy/" lang="fr-CA" hreflang="fr-CA">Politique de confidentialité</a> '
 "<a href=\"/fr/terms/\" lang=\"fr-CA\" hreflang=\"fr-CA\">Conditions d'utilisation</a> "
 '<a href="/privacy/website/">Website privacy</a></footer>'
)
FOOTER_PAGES=['index.html','legal/index.html',ARCHIVED_PRIVACY,LIVE_NOTICE]+LEGAL_WRAPPERS
# Every page whose pre-placeholder original is preserved in preserved/full-site/.
PRESERVED_PAGES=STUBS+['privacy/index.html']
class Page(HTMLParser):
 def __init__(self): super().__init__(); self.links=[]; self.ids=[]; self.main=0; self.title=0
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'id' in a:self.ids.append(a['id'])
  if tag=='main':self.main+=1
  if tag=='title':self.title+=1
  for k in ['href','src']:
   if k in a:self.links.append(a[k])
  if tag=='img' and 'alt' not in a:errors.append('Image missing alt')
def restored(target):
 # In the restored site, a preserved page replaces its dist/ stub or placeholder.
 try:rel=target.relative_to(root)
 except ValueError:return target
 alt=preserved/rel
 return alt if alt.exists() and (rel.as_posix()=='index.html' or rel.as_posix() in PRESERVED_PAGES) else target
for file in list(root.rglob('*.html'))+list(preserved.rglob('*.html')):
 in_preserved=preserved in file.parents
 text=file.read_text(); parsed=Page();parsed.feed(text)
 if parsed.main!=1 or parsed.title!=1:errors.append(f'{file}: missing/duplicate landmarks or title')
 if len(parsed.ids)!=len(set(parsed.ids)):errors.append(f'{file}: duplicate IDs')
 if not in_preserved and file.relative_to(root).as_posix() in FOOTER_PAGES:
  if text.count('<footer')!=1 or LEGAL_FOOTER not in text:
   errors.append(f'{file}: expected exactly one shared legal footer')
 for link in parsed.links:
  u=urlsplit(link)
  if u.scheme or u.netloc:continue
  target=root/unquote(u.path.lstrip('/')) if u.path.startswith('/') else file.parent/unquote(u.path)
  if in_preserved and not u.path.startswith('/'):target=root/file.relative_to(preserved).parent/unquote(u.path)
  if not u.path:target=file
  if target.is_dir():target=target/'index.html'
  if not target.exists():errors.append(f'{file}: broken local link {link}')
  elif u.fragment and target.suffix=='.html':
   # While the coming-soon placeholder is served at /, parked pages keep their
   # links into the full homepage; validate those anchors against the preserved copy.
   if (target==root/'index.html' or in_preserved) and target.exists():target=restored(target)
   p=Page();p.feed(target.read_text())
   if u.fragment not in p.ids:errors.append(f'{file}: missing anchor {link}')
 if re.search(r'href=[\"\'][^\"\']*\.(zip|dmg|pkg)([\"\'?#])',text):errors.append(f'{file}: forbidden app-download link')
# Coming-soon placeholder at /: logo, "Coming soon", the support mailto, the Instagram line and the legal footer.
home=(root/'index.html').read_text()
if not preserved_home.exists():errors.append('Preserved full homepage missing: preserved/full-site/index.html')
preserved_privacy=preserved/'privacy'/'index.html'
if not preserved_privacy.exists() or '<h2 id="contact">Contact</h2>' not in preserved_privacy.read_text():errors.append('Preserved privacy page missing or lost its contact section')
# Hidden pages: redirect stubs to / with noindex; originals preserved for restore.
for rel in STUBS:
 stub=(root/rel).read_text() if (root/rel).exists() else ''
 for need in ['<meta name="robots" content="noindex">','<meta http-equiv="refresh" content="0; url=/">',"location.replace('/')",'<link rel="canonical" href="https://timeheld.app/">','<a href="/">']:
  if need not in stub:errors.append(f'dist/{rel}: redirect stub missing {need}')
 if re.search(r'(?:src|href)="(?!/"|https://timeheld\.app/")[^"]*"',stub):errors.append(f'dist/{rel}: redirect stub must not load resources or link elsewhere')
 if not (preserved/rel).exists():errors.append(f'Preserved original missing: preserved/full-site/{rel}')
# Archived beta privacy policy: noindex, own canonical URL, no redirects or scripts.
archive_url='https://timeheld.app/privacy/archive/2026-10-31/'
priv=(root/ARCHIVED_PRIVACY).read_text() if (root/ARCHIVED_PRIVACY).exists() else ''
for need in ['<title>Timeheld Beta Privacy Policy — Timeheld</title>',f'<link rel="canonical" href="{archive_url}">',f'<meta property="og:url" content="{archive_url}">','<meta name="robots" content="noindex">','<meta name="description" content="','<h1>Timeheld Beta Privacy Policy</h1>','<dd>1.6</dd>','src="/assets/wordmark-light.svg"']:
 if need not in priv:errors.append(f'dist/{ARCHIVED_PRIVACY}: archived policy page missing {need}')
for bad in ['http-equiv="refresh"','location.replace','<script','<iframe','<form','http://','Draft','DRAFT']:
 if bad in priv:errors.append(f'dist/{ARCHIVED_PRIVACY}: archived policy page must not contain {bad}')
if re.findall(r'(?:src|href)="(https?://[^"]*)"',priv)!=[archive_url]:errors.append(f'dist/{ARCHIVED_PRIVACY}: only the canonical URL may be absolute')
# Live website privacy notice: indexable, own canonical, no redirect, no scripts or external requests.
notice=(root/LIVE_NOTICE).read_text() if (root/LIVE_NOTICE).exists() else ''
for need in ['<title>Timeheld Website Privacy Notice</title>','<link rel="canonical" href="https://timeheld.app/privacy/website/">','<meta name="description" content="','<h1>Timeheld Website Privacy Notice</h1>','<dd>1.0</dd>','src="/assets/wordmark-light.svg"','<a href="mailto:support@timeheld.app">']:
 if need not in notice:errors.append(f'dist/{LIVE_NOTICE}: website notice page missing {need}')
for bad in ['noindex','http-equiv="refresh"','location.replace','<script','<iframe','<form','http://','Draft','DRAFT']:
 if bad in notice:errors.append(f'dist/{LIVE_NOTICE}: website notice page must not contain {bad}')
if re.findall(r'(?:src|href)="(https?://[^"]*)"',notice)!=['https://timeheld.app/privacy/website/']:errors.append(f'dist/{LIVE_NOTICE}: only the canonical URL may be absolute')
# Check the same PDF targets for HTML wrappers and Cloudflare redirects.
expected_redirects=[]
for route,pdf_url in LEGAL_PDFS.items():
 pdf=root/pdf_url.lstrip('/')
 if not pdf.is_file():
  errors.append(f'{pdf}: missing legal PDF')
 else:
  with pdf.open('rb') as source:
   if source.read(4)!=b'%PDF':errors.append(f'{pdf}: missing PDF signature')
 wrapper=root/route.lstrip('/')/'index.html'
 html=wrapper.read_text() if wrapper.is_file() else ''
 for need in [f'<meta http-equiv="refresh" content="0; url={pdf_url}">',f'<link rel="canonical" href="https://timeheld.app{pdf_url}">',f'<a href="{pdf_url}">']:
  if need not in html:errors.append(f'{wrapper}: PDF wrapper missing {need}')
 expected_redirects.extend([f'{route.rstrip("/")} {pdf_url} 302',f'{route} {pdf_url} 302'])
redirects=root/'_redirects'
if not redirects.is_file() or redirects.read_text().splitlines()!=expected_redirects:
 errors.append('dist/_redirects: expected a 302 to each legal PDF from its route with and without a trailing slash')
for rel in [p.relative_to(root).as_posix() for p in root.rglob('*.html')]:
 if rel not in STUBS+FOOTER_PAGES:errors.append(f'dist/{rel}: unexpected public page; add it to STUBS or allow it explicitly')
# The one approved external link: the Instagram follow line (new tab, no opener/referrer).
INSTAGRAM='<a href="https://www.instagram.com/timeheld.app/" target="_blank" rel="noopener noreferrer">'
footer_links=re.findall(r'href="([^"]*)"',LEGAL_FOOTER)
if re.findall(r'<a\s[^>]*href="([^"]*)"',home)!=['mailto:support@timeheld.app','https://www.instagram.com/timeheld.app/',*footer_links]:errors.append('Placeholder must link only to the support mailto, the Instagram profile and the six legal footer URLs in order, starting with /legal/ in the footer')
if home.count(INSTAGRAM)!=1:errors.append('Placeholder Instagram link must be exactly '+INSTAGRAM)
if re.findall(r'https?://[^"\s<>]*',home)!=['https://www.instagram.com/timeheld.app/']:errors.append('Placeholder may reference only the Instagram profile URL externally')
for tag in ['<nav','<header','<script','<iframe','<form','http://','<link rel="stylesheet"']:
 if tag in home:errors.append(f'Placeholder must not contain {tag}')
ALLOWED_EMAILS={'support@timeheld.app'}
for file in list(root.rglob('*'))+list(preserved.rglob('*')):
 if file.is_file() and file.suffix.lower() in ['.html','.js','.mjs','.css','.txt','.webmanifest','.svg','.json','.xml']:
  for email in set(re.findall(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}',file.read_text(errors='ignore'))):
   if email.lower() not in ALLOWED_EMAILS:errors.append(f'{file}: unapproved email address {email}')
for file in root.rglob('*'):
 if not file.is_file():continue
 if file.name.lower().startswith(('app-store','open-decisions')):
  errors.append(f'Unapproved legal source file: {file}')
 if file.suffix.lower() in ['.zip','.dmg','.pkg','.mobileprovision','.provisionprofile','.p8','.p12','.pem']:
  errors.append(f'Forbidden distributable or sensitive file: {file}')
assert not errors, '\n'.join(errors)
print(f'Passed: {len(list(root.rglob("*.html")))} public pages, {len(LEGAL_PDFS)} legal PDFs and their redirects, {len(list(preserved.rglob("*.html")))} preserved pages, all local links/anchors, landmarks and alt text; no app binary downloads, sensitive files or unapproved email addresses.')
