"""빌드 뒤 rss.xml 을 네이버 가이드대로 다시 쓴다 (2026-12-03 전 사이트 표준).
  python -I scripts/rss_posts.py out
네이버 서치어드바이저 RSS 가이드: 각 항목에 '일부가 아닌 모든 내용'을 넣고, RSS 는 많은 수의 주소를 담는 용도가 아니다(주소 목록은 사이트맵).
- 항목 = 블로그 글(/blog/) 최신 50편. 글이 없는 사이트는 원래 RSS 의 앞 50개 페이지.
- description = 그 페이지 <article>(없으면 <main>) 본문 전체. 본문을 못 읽은 항목은 뺀다.
이 파일의 원본은 ~/.claude/skills/site-launch/scripts/rss_posts.py — 저장소마다 scripts/ 에 같은 내용으로 둔다.
"""
import email.utils, os, re, sys, urllib.parse

MAX = 50
KEEP = re.compile(r'(?is)<(/?)(h2|h3|p|ul|ol|li)\b[^>]*>')


def body_html(page):
    m = re.search(r'(?is)<article\b[^>]*>(.*?)</article>', page) or re.search(r'(?is)<main\b[^>]*>(.*?)</main>', page)
    if not m: return ''
    h = re.sub(r'(?is)<(script|style|svg|form|nav|figure|aside|button)\b.*?</\1>', '', m.group(1))
    h = re.sub(r'(?i)</span>', ' ', h)   # 번호 span 뒤 글자가 붙지 않게
    h = KEEP.sub(lambda t: f'\x00{t.group(1)}{t.group(2).lower()}\x01', h)      # 남길 태그만 표시해 두고
    h = re.sub(r'(?s)<[^>]+>', '', h).replace('\x00', '<').replace('\x01', '>')  # 나머지 태그는 글자만 남김
    return re.sub(r'\s+', ' ', h).replace(']]>', ']]&gt;').strip()


def rewrite(xml, read):
    """read(주소 경로) → 그 페이지 html 또는 None."""
    head, tail = xml[:xml.index('<item>')], xml[xml.rindex('</item>') + 7:]
    items = re.findall(r'(?s)<item>.*?</item>', xml)
    link = lambda it: re.search(r'<link>([^<]+)</link>', it).group(1)
    path = lambda it: urllib.parse.unquote(urllib.parse.urlparse(link(it)).path)
    when = lambda it: email.utils.parsedate_to_datetime(re.search(r'<pubDate>([^<]+)</pubDate>', it).group(1)).timestamp() if '<pubDate>' in it else 0
    posts = sorted((it for it in items if path(it).startswith('/blog/')), key=when, reverse=True)
    out = []
    for it in (posts or items)[:MAX]:
        b = body_html(read(path(it)) or '')
        if len(re.sub(r'<[^>]+>', '', b)) < 300: continue
        out.append(re.sub(r'(?s)<description>.*?</description>', lambda _: f'<description><![CDATA[{b}]]></description>', it, count=1))
    return head + '\n'.join(out) + tail, len(items), len(out), bool(posts)


def main(out):
    def read(p):
        f = os.path.join(out, p.strip('/'), 'index.html')
        return open(f, encoding='utf-8').read() if os.path.exists(f) else None
    f = os.path.join(out, 'rss.xml')
    xml = open(f, encoding='utf-8').read()
    if '<item>' not in xml: print('rss_posts: 항목 없음, 그대로 둠'); return
    new, before, after, is_post = rewrite(xml, read)
    if not after: sys.exit('rss_posts: 본문을 읽은 항목이 0개 — rss.xml 을 바꾸지 않음')
    open(f, 'w', encoding='utf-8', newline='\n').write(new)
    print(f"rss_posts: 항목 {before} → {after} ({'블로그 글' if is_post else '글 없음, 페이지 앞 50개'}), 본문 전체 포함, {len(new.encode()) // 1024}KB")


def demo():
    body = '<p class="x">' + '가' * 400 + '</p><script>x</script><a href="/">링크</a>'
    pages = {'/blog/새 글/': f'<main><article class="p"><h2 id="a">제목</h2>{body}</article></main>', '/blog/옛/': f'<article>{body}</article>', '/키/': f'<main>{body}</main>'}
    it = lambda p, d='': f'<item><title>t</title><link>https://a.kr{urllib.parse.quote(p)}</link><description>짧음</description>{d}<guid>g</guid></item>'
    xml = '<rss><channel><title>c</title>' + it('/blog/옛/', '<pubDate>Mon, 01 Dec 2025 00:00:00 GMT</pubDate>') + it('/키/') + it('/blog/새 글/', '<pubDate>Tue, 02 Dec 2025 00:00:00 GMT</pubDate>') + it('/blog/없음/', '<pubDate>Wed, 03 Dec 2025 00:00:00 GMT</pubDate>') + '</channel></rss>'
    new, before, after, is_post = rewrite(xml, pages.get)
    assert (before, after, is_post) == (4, 2, True) and '/%ED%82%A4/' not in new and new.endswith('</channel></rss>')   # 글만, 본문 없는 글은 빠짐
    assert new.index('%EC%83%88') < new.index('%EC%98%9B') and '<h2>제목</h2><p>가' in new and '>x<' not in new and '링크' in new and 'class=' not in new
    new, _, after, is_post = rewrite('<rss><channel>' + it('/키/') + '</channel></rss>', pages.get)
    assert after == 1 and not is_post and '<![CDATA[<p>가' in new                                                       # 글 없는 사이트는 페이지
    print('demo ok')


if __name__ == '__main__':
    demo() if len(sys.argv) < 2 else main(sys.argv[1])
