"""정적 빌드(out/) 가볍게 — Next 가 페이지마다 넣는 스크립트 8개(약 430KB)와 같은 내용을 한 번 더 싣는 데이터(페이지의 60%)를 걷어내고,
화면 효과만 담은 작은 스크립트(/m.js) 하나로 바꾼다. 글·제목·주소·구조화 데이터·CSS 는 그대로.

  python -I scripts/slim.py out      (next build → postbuild 뒤, deploy 브랜치 푸시 전에)
  python -I scripts/slim.py          자체 점검

이 사이트에서 브라우저 스크립트가 하는 일은 components/Motion.tsx 하나뿐이다(등장·숫자 카운트·헤더 축소·가로 스크롤).
M_JS 는 그 파일을 그대로 옮긴 것 — Motion.tsx 를 고치면 여기도 같이 고친다. 클라이언트 컴포넌트를 새로 만들면 이 방식은 못 쓴다.
"""
import glob, os, re, shutil, sys

for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding='utf-8')
    except Exception: pass

M_JS = r"""(function(){var d=document,r=d.documentElement,reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;r.classList.add('js');
function count(el){var to=Number(el.dataset.count),dec=(el.dataset.count||'').indexOf('.')>-1?1:0;if(reduce){el.textContent=to.toFixed(dec);return}
var t0=performance.now();(function step(t){var k=Math.min(1,(t-t0)/1200);el.textContent=(to*(1-Math.pow(1-k,3))).toFixed(dec);if(k<1)requestAnimationFrame(step)})(t0)}
function show(el){el.classList.add('in');if(el.dataset.count)count(el)}
var els=d.querySelectorAll('[data-reveal],[data-count],.reveal-group');
if(reduce||!('IntersectionObserver' in window))els.forEach(show);
else{var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){show(e.target);io.unobserve(e.target)}})},{rootMargin:'0px 0px -10% 0px',threshold:.12});els.forEach(function(el){io.observe(el)})}
function sc(){r.classList.toggle('scrolled',scrollY>40)}sc();addEventListener('scroll',sc,{passive:true});
d.addEventListener('click',function(ev){var b=ev.target.closest&&ev.target.closest('[data-scroll]');if(!b)return;var t=d.getElementById(b.dataset.target||'');
if(t)t.scrollBy({left:Number(b.dataset.scroll)*t.clientWidth*.8,behavior:reduce?'auto':'smooth'})})})();
"""
CUT = re.compile(r'<script\b[^>]*\bsrc="/_next/[^"]*"[^>]*></script>'            # Next 실행 파일
                 r'|<link\b[^>]*\bas="script"[^>]*/?>'                           # 그 파일 미리 받기
                 r'|<script>\(?self\.__next_f[\s\S]*?</script>')                 # 화면과 같은 내용을 한 번 더 실은 데이터
TAG = '<script src="/m.js" defer></script>'


def slim(html):
    out = CUT.sub('', html)
    return out.replace('</body>', TAG + '</body>', 1) if TAG not in out and '</body>' in out else out


def main(out):
    files = glob.glob(os.path.join(out, '**', '*.html'), recursive=True)
    before = after = 0
    for f in files:
        b = open(f, 'rb').read(); s = slim(b.decode('utf-8')).encode('utf-8')
        before += len(b); after += len(s)
        if s != b: open(f, 'wb').write(s)
    open(os.path.join(out, 'm.js'), 'w', encoding='utf-8', newline='\n').write(M_JS)
    txt = [f for f in glob.glob(os.path.join(out, '**', '*.txt'), recursive=True) if os.path.basename(f) not in ('robots.txt', 'llms.txt')]
    for f in txt: os.remove(f)                                                   # Next 화면 전환용 데이터 — 쓰는 스크립트가 없어졌다
    shutil.rmtree(os.path.join(out, '_next', 'static', 'chunks'), ignore_errors=True)
    print(f'slim: html {len(files)}개 {before // 1024 // 1024}MB → {after // 1024 // 1024}MB, 화면 전환 데이터 {len(txt)}개·Next 스크립트 폴더 삭제, m.js {len(M_JS)}B')


def demo():
    h = ('<html><head><link rel="stylesheet" href="/_next/static/css/a.css"/><link rel="preload" as="script" fetchPriority="low" href="/_next/static/chunks/w.js"/>'
         '<script src="/_next/static/chunks/p.js" noModule=""></script></head><body><h1>크레인</h1><script type="application/ld+json">{"@type":"FAQPage"}</script>'
         '<script>document.addEventListener("click",function(){})</script><script src="/_next/static/chunks/w.js" async=""></script>'
         '<script>(self.__next_f=self.__next_f||[]).push([0]);self.__next_f.push([2,null])</script><script>self.__next_f.push([1,"크레인 </script 아님"])</script></body></html>')
    s = slim(h)
    assert '_next/static/chunks' not in s and '__next_f' not in s                           # Next 스크립트·중복 데이터 없음
    assert '/_next/static/css/a.css' in s and 'FAQPage' in s and 'addEventListener("click"' in s and '<h1>크레인</h1>' in s   # 나머지는 그대로
    assert s.count(TAG) == 1 and slim(s) == s                                                # 한 번만 넣고, 두 번 돌려도 같다
    print('demo ok')


if __name__ == '__main__':
    main(sys.argv[1]) if len(sys.argv) > 1 else demo()
