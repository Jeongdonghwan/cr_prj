"""본 사이트(Next 정적 export)의 빌드 결과에서 블로그만 남겨 서브도메인용으로 만든다.

  WEBBLOG=1 SITE_URL=https://blog.<도메인> npx next build   (lib/blog.ts 가 content/webblog 를 읽는다)
  python -I scripts/webblog_out.py out https://<본 도메인> https://blog.<도메인>
  python -I scripts/rss_posts.py out

하는 일
- 남김: blog/, _next/(CSS·글꼴), og/blog*.jpg, 이미지·파비콘 같은 정적 파일, 404. 지움: 키워드 페이지 폴더, 메인, 다른 og, llms.txt, RSC 조각(index.txt).
- Next 실행 스크립트를 걷어 낸다(slim.py). 링크를 본 도메인으로 바꾸므로 Next 라우터가 남아 있으면 클릭이 블로그 도메인 안에서 돌아 404 가 난다.
- 블로그·정적 파일이 아닌 안쪽 링크(href="/…")를 본 도메인 주소로 바꾼다 → 메뉴·본문 링크가 본 사이트로 간다.
- sitemap.xml 을 블로그 목록 + 글(발행일 lastmod)로 다시 쓴다.
서버: 루트(/)는 nginx 에서 /blog/ 로 301.
"""
import os, re, shutil, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

KEEP = ('blog/', '_next/', 'og/', 'img/', 'images/', 'photos/', 'fonts/', 'm.js', 'rss.xml', 'sitemap', 'robots.txt', 'favicon', 'icon', 'apple-icon', 'apple-touch-icon')
HREF = re.compile(r'href="/(?!/)([^"]*)"')


def relink(html, main):
    return HREF.sub(lambda m: m.group(0) if m.group(1).startswith(KEEP) else f'href="{main}/{m.group(1)}"', html)


def main(out, main_url, blog_url):
    from slim import slim, M_JS
    main_url, blog_url = main_url.rstrip('/'), blog_url.rstrip('/')
    assert os.path.isfile(os.path.join(out, 'blog', 'index.html')), 'out/blog/index.html 이 없음 — 빌드부터'
    for n in os.listdir(out):
        p = os.path.join(out, n)
        if os.path.isdir(p):
            if n not in ('blog', '404') and os.path.exists(os.path.join(p, 'index.html')): shutil.rmtree(p)   # 키워드 페이지·허브
        elif n in ('index.html', 'index.txt', 'llms.txt') or (n.startswith('sitemap') and n.endswith('.xml')): os.remove(p)
    og = os.path.join(out, 'og')
    for n in os.listdir(og) if os.path.isdir(og) else []:
        if not n.startswith('blog'): os.remove(os.path.join(og, n))
    open(os.path.join(out, 'm.js'), 'w', encoding='utf-8', newline='\n').write(M_JS)
    urls = [(blog_url + '/blog/', '')]
    for root, _, files in os.walk(out):
        for f in files:
            p = os.path.join(root, f)
            if f == 'index.txt': os.remove(p); continue
            if not f.endswith('.html'): continue
            h = relink(slim(open(p, encoding='utf-8').read()), main_url)
            open(p, 'w', encoding='utf-8', newline='\n').write(h)
            rel = os.path.relpath(root, out).replace(os.sep, '/')
            if rel.startswith('blog/') and f == 'index.html' and 'noindex' not in h[:h.find('</head>')]:
                d = re.search(r'<time[^>]*dateTime="(\d{4}-\d\d-\d\d)', h, re.I)
                urls.append((f'{blog_url}/{urllib.parse.quote(rel)}/', d.group(1) if d else ''))
    urls[0] = (urls[0][0], max((d for _, d in urls), default=''))
    open(os.path.join(out, 'sitemap.xml'), 'w', encoding='utf-8', newline='\n').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + '\n'.join(f'<url><loc>{u}</loc>' + (f'<lastmod>{d}</lastmod>' if d else '') + '</url>' for u, d in urls) + '\n</urlset>\n')
    # 대시보드용 .ops.json — 써 둔 글 수, 앞으로 나갈 날짜별 글 수, 아직 글로 안 쓴 키워드 수(data/webblog-queue.json 이 있을 때)
    import datetime, glob, json
    proj = os.path.dirname(os.path.abspath(out)); today = os.environ.get('BUILD_DATE') or (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).date().isoformat()
    posts = [f for f in glob.glob(os.path.join(proj, 'content', 'webblog', '*.md')) if not os.path.basename(f).startswith('_')]
    sched = {}
    for f in posts:
        m = re.search(r'(?m)^date:\s*(\d{4}-\d\d-\d\d)', open(f, encoding='utf-8').read(800))
        if m and m.group(1) > today: sched[m.group(1)] = sched.get(m.group(1), 0) + 1
    o = {'total_posts': len(posts), 'schedule': [{'date': k, 'posts': v} for k, v in sorted(sched.items())]}
    qf = os.path.join(proj, 'data', 'webblog-queue.json')
    if os.path.exists(qf):
        done = {re.sub(r'[\s-]+', '', os.path.basename(f)[:-3]) for f in glob.glob(os.path.join(proj, 'content', 'webblog', '*.md'))}
        o['queue_left'] = sum(1 for x in json.load(open(qf, encoding='utf-8')) if not x.get('track', '').startswith('제외') and re.sub(r'\s+', '', x['keyword']) not in done)
    json.dump(o, open(os.path.join(out, '.ops.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'webblog_out: 글 {len(urls) - 1}편, 사이트맵 {len(urls)}개 주소, 본 도메인 링크 → {main_url}')


def demo():
    h = relink('<a href="/">홈</a><a href="/blog/a/">글</a><a href="/대전-방충망/">지역</a><link href="/_next/static/a.css"><a href="https://x.kr/">밖</a>', 'https://m.kr')
    assert h == '<a href="https://m.kr/">홈</a><a href="/blog/a/">글</a><a href="https://m.kr/대전-방충망/">지역</a><link href="/_next/static/a.css"><a href="https://x.kr/">밖</a>', h
    print('demo ok')


if __name__ == '__main__':
    demo() if len(sys.argv) < 4 else main(*sys.argv[1:4])
