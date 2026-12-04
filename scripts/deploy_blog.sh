#!/usr/bin/env bash
# 서브도메인 블로그(blog.<도메인>) 빌드 → deploy-blog 브랜치. 글은 content/webblog/*.md (date 가 오늘 이하인 것만 나간다).
#   bash scripts/deploy_blog.sh https://<본 도메인> https://blog.<도메인>
# 서버 갱신: cd /var/www/<폴더>_blog && git fetch -q --depth 1 origin deploy-blog && git reset -q --hard origin/deploy-blog
set -euo pipefail
MAIN=${1:?본 도메인 주소}; BLOG=${2:?블로그 주소}
cd "$(dirname "$0")/.."
WEBBLOG=1 python -I scripts/make_og.py > /dev/null
rm -rf ./out
WEBBLOG=1 OPEN_WAVE=${OPEN_WAVE:-99} SITE_URL=$BLOG npx next build
python -I scripts/webblog_out.py out "$MAIN" "$BLOG"
python -I scripts/rss_posts.py out
grep -q "$BLOG/blog/" out/sitemap.xml || { echo "sitemap에 블로그 주소가 없음"; exit 1; }
[ "${NO_PUSH:-}" = 1 ] && { echo "NO_PUSH=1 — 올리지 않음"; exit 0; }
REMOTE=$(git remote get-url origin)
cd out
git init -q -b deploy-blog && git add -A
git -c user.name="$(git -C .. config user.name)" -c user.email="$(git -C .. config user.email)" commit -q -m "deploy-blog: $(date +%F)"
git push -q -f "$REMOTE" deploy-blog
rm -rf ./.git
echo "deploy-blog 브랜치 갱신 완료: 글 $(ls blog | wc -l)편"
