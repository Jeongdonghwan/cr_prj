(function(){var d=document,r=d.documentElement,reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;r.classList.add('js');
function count(el){var to=Number(el.dataset.count),dec=(el.dataset.count||'').indexOf('.')>-1?1:0;if(reduce){el.textContent=to.toFixed(dec);return}
var t0=performance.now();(function step(t){var k=Math.min(1,(t-t0)/1200);el.textContent=(to*(1-Math.pow(1-k,3))).toFixed(dec);if(k<1)requestAnimationFrame(step)})(t0)}
function show(el){el.classList.add('in');if(el.dataset.count)count(el)}
var els=d.querySelectorAll('[data-reveal],[data-count],.reveal-group');
if(reduce||!('IntersectionObserver' in window))els.forEach(show);
else{var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){show(e.target);io.unobserve(e.target)}})},{rootMargin:'0px 0px -10% 0px',threshold:.12});els.forEach(function(el){io.observe(el)})}
function sc(){r.classList.toggle('scrolled',scrollY>40)}sc();addEventListener('scroll',sc,{passive:true});
d.addEventListener('click',function(ev){var b=ev.target.closest&&ev.target.closest('[data-scroll]');if(!b)return;var t=d.getElementById(b.dataset.target||'');
if(t)t.scrollBy({left:Number(b.dataset.scroll)*t.clientWidth*.8,behavior:reduce?'auto':'smooth'})})})();
