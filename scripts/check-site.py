from html.parser import HTMLParser
from pathlib import Path
from collections import Counter, defaultdict
from html import unescape
from urllib.parse import urlsplit
import json,re,xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]
files=[p for p in root.rglob('*.html') if '.git' not in p.parts and p.is_file() and 'docs' not in p.parts and not p.name.startswith('google')]
class H(HTMLParser):
 def __init__(self,p):super().__init__();self.links=[];self.ids=[];self.head={};self.feed(p.read_text())
 def handle_starttag(self,t,a):
  a=dict(a)
  if 'id' in a:self.ids.append(a['id'])
  if t in ('link','a','img','script'):
   h=a.get('href') or a.get('src')
   if h:self.links.append(h)
  if t=='meta':
   k=a.get('name') or a.get('property')
   if k:self.head.setdefault(k,[]).append(a.get('content'))
  if t=='link' and a.get('rel')=='canonical':self.head.setdefault('canonical',[]).append(a['href'])
docs={p:H(p) for p in files}
n=0
unique=defaultdict(dict)
paragraphs=defaultdict(list)
for p,d in docs.items():
 assert len(d.ids)==len(set(d.ids)),(p,'duplicate ID')
 is404=p.name=='404.html'
 for k in ('description','og:title','og:description','og:url','og:image','canonical'):
  if not is404: assert len(d.head.get(k,[]))==1,(p,k,d.head.get(k))
 if is404:assert d.head['robots']==['noindex,follow'],(p,d.head)
 if not is404:
  html=p.read_text()
  title=unescape(re.search(r'<title>([^<]+)</title>', html)[1])
  for key,value in [('title',title),('description',d.head['description'][0]),('canonical',d.head['canonical'][0])]:
   normalized=' '.join(value.lower().split())
   assert normalized not in unique[key], (key,p,unique[key].get(normalized))
   unique[key][normalized]=p
  for key,expected in [('og:title',title),('og:description',d.head['description'][0]),('og:url',d.head['canonical'][0]),('twitter:title',title),('twitter:description',d.head['description'][0]),('twitter:image',d.head['og:image'][0])]:
   assert d.head.get(key)==[expected],(p,key,d.head.get(key))
  image=urlsplit(d.head['og:image'][0])
  assert image.netloc==urlsplit(d.head['canonical'][0]).netloc
  assert (root/image.path.lstrip('/')).is_file(),(p,image)
  main=re.search(r'<main\b[^>]*>(.*?)</main>',html,re.S)
  assert main,p
  for para in re.findall(r'<p\b[^>]*>(.*?)</p>',main[1],re.S):
   normalized=' '.join(unescape(re.sub(r'<[^>]+>','',para)).lower().split())
   if len(normalized)>=66: paragraphs[normalized].append(p)
  if p!=root/'portfolio/index.html':
   assert not re.search(r"let.{0,3}s ride|lets-ride|letsride",html,re.I),p
  j=json.loads(re.search(r'<script type="application/ld\+json">(.+?)</script>',html,re.S)[1])
  assert j['@context']=='https://schema.org'
  assert len({x['@id'] for x in j['@graph']})==len(j['@graph'])
 for x in d.links:
  u=urlsplit(x)
  if u.scheme or u.netloc:continue
  path=(root / u.path.lstrip('/')) if u.path.startswith('/') else (p.parent/u.path if u.path else p)
  if path.is_dir(): path=path/'index.html'
  path=path.resolve()
  assert path.is_file(),(p,x)
  if u.fragment and path.suffix=='.html':
   assert u.fragment in (docs[path].ids if path in docs else H(path).ids),(p,x)
  n+=1
ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
sitemap=[x.text for x in ET.parse('sitemap.xml').findall('s:url/s:loc',ns)]
assert set(sitemap)=={d.head['canonical'][0] for d in docs.values() if 'canonical' in d.head}
assert not [v for v in paragraphs.values() if len(set(v))>1], [(k,v) for k,v in paragraphs.items() if len(set(v))>1]
portfolio=(root/'portfolio/index.html').read_text()
assert len(re.findall(r' data-project data-context=',portfolio))==60
titles=re.findall(r'<span class="record-title">(.*?)</span>',portfolio)
assert len(titles)==len(set(titles))==60
assert portfolio.index('id="selected-proof"') < portfolio.index('id="lets-ride"') < portfolio.index('id="archive"')
case=portfolio[portfolio.index('id="lets-ride"'):portfolio.index('id="archive"')]
assert case.count('<article>')==5 and '<details' not in case
print(f'{len(docs)} HTML pages; {n} internal links/assets valid; {len(sitemap)} canonical sitemap entries. Unique metadata, JSON-LD, share assets, archive records, and case placement passed.')
