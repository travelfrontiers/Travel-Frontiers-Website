"""Adapt a *built* Pages artifact to a GitHub project preview URL only.

If CNAME is present, exit before writing anything. This keeps the production
bundle exactly unchanged. No source files, domain settings, or credentials change.
"""
from pathlib import Path
import argparse
import re
from urllib.parse import urlsplit

ATTR = re.compile(r'(?P<prefix>\b(?P<name>href|src|srcset|data-src|data-srcset|data-previews|data-full|poster|action)\s*=\s*)(?P<quote>["\'])(?P<value>.*?)(?P=quote)', re.I | re.S)
TAG = re.compile(r'<(?:a|img|link|script|source|video|audio|div|form|input|button|iframe)\b[^>]*>', re.I | re.S)
ROBOTS = re.compile(r'<meta\b(?=[^>]*\bname\s*=\s*["\'](?:robots|googlebot)["\'])[^>]*>', re.I)
# Only root-relative URL syntax, not arbitrary slash-delimited strings.
ROOT_URL = re.compile(r'(?P<quote>["\'`])/(?=(?:img/|forum/|en(?:[/?#"\'`])|fr(?:[/?#"\'`])|public/|seguros/|\$\{currentForumLang\}|["\'`]))')
ABS_HOST = re.compile(r'^https://(?:www\.)?travelfrontiers\.pt(?=/|$)',re.I)


def preview_path(url, base):
    url = ABS_HOST.sub('', url)
    if not url:
        return base + '/'
    if url.startswith('/') and not url.startswith('//') and not (url == base or url.startswith(base + '/')):
        return base + url
    return url


def srcset(value, base):
    # Existing public site srcsets contain only URLs and width descriptors.
    if value.lstrip().startswith('data:'):
        return value
    return re.sub(r'(^|,\s*)([^\s,]+)', lambda m: m[1]+preview_path(m[2],base), value)


def html_text(text, base):
    def change_tag(match):
        tag=match[0]
        # SEO metadata remains canonical to the live hostname; this preview is noindex.
        if re.match(r'<link\b', tag,re.I) and re.search(r'\brel\s*=\s*["\'](?:canonical|alternate)["\']',tag,re.I):
            return tag
        def attr(m):
            val=m['value']
            new=srcset(val,base) if m['name'].lower().endswith('srcset') else preview_path(val,base)
            return m['prefix']+m['quote']+new+m['quote']
        return ATTR.sub(attr, tag)
    text=TAG.sub(change_tag,text)
    # Generated static guide route maps are embedded JSON and consumed by the JS router.
    text=re.sub(r'(<script\b[^>]*\bid=["\']forum-guide-(?:routes|data)["\'][^>]*>)(.*?)(</script>)',
                lambda m:m[1]+ROOT_URL.sub(lambda x:x['quote']+base+'/',m[2])+m[3],text,flags=re.S|re.I)
    text=ROBOTS.sub('',text)
    text=re.sub(r'<head\b[^>]*>',lambda m:m[0]+'\n<meta name="robots" content="noindex, nofollow">\n<script>document.addEventListener("submit",function(e){e.preventDefault();e.stopImmediatePropagation();},true);</script>',text,count=1,flags=re.I)
    return text


def patch(root, base):
    if (root/'CNAME').is_file():
        print('Production CNAME present: preview adapter skipped.')
        return
    if not re.fullmatch(r'/[A-Za-z0-9._-]+', base):
        raise ValueError('Expected a single project base path, no trailing slash')
    if not (root/'forum/guias/quioto/index.html').is_file():
        raise ValueError('Expected verified Pages build output, not source directory')
    marker=root/'.project-preview-adapted'
    if marker.exists():
        if marker.read_text() != base: raise ValueError('Artifact previously adapted for a different path.')
        print('Already adapted for',base);return
    changed=0
    for path in root.rglob('*'):
        if not path.is_file(): continue
        suffix=path.suffix.lower()
        if suffix not in ('.html','.css','.js','.json'): continue
        text=path.read_text(encoding='utf-8'); updated=text
        rel=path.relative_to(root).as_posix()
        if suffix=='.html':
            updated=html_text(text,base)
        elif suffix=='.css':
            updated=re.sub(r'url\((?P<quote>["\']?)(?P<url>/[^/)][^)]*?)(?P=quote)\)',lambda m:'url('+m['quote']+preview_path(m['url'],base)+m['quote']+')',text)
        elif rel in ('script.js','forum/script.js'):
            updated=ROOT_URL.sub(lambda m:m['quote']+base+'/',text)
        elif suffix=='.json' and rel.startswith('forum/posts/'):
            updated=ROOT_URL.sub(lambda m:m['quote']+base+'/',text)
        # GUIs on preview must never unexpectedly hit the production write endpoints.
        # Leave external promo/check-out links intact but do not submit any forms.
        if rel=='forum/script.js':
            updated=updated.replace('async function setupSharedLike(id) {','async function setupSharedLike(id) {\n        return; // Preview only: no production votes.')
            updated=updated.replace('function setupCommentForm(postId) {\n        if (!commentForm) return;','function setupCommentForm(postId) {\n        if (!commentForm) return;\n        commentForm.querySelectorAll("button, input, textarea").forEach(control => { control.disabled = true; });\n        commentForm.addEventListener("submit", e => e.preventDefault());\n        return; // Preview only: avoid real comments.')
        if updated!=text:
            path.write_text(updated,encoding='utf-8'); changed+=1
    marker.write_text(base)
    print(f'Project preview {base}/ adapted: {changed} files; noindex on all HTML; forum writes disabled.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('artifact',type=Path)
    parser.add_argument('--base',required=True)
    args=parser.parse_args(); patch(args.artifact.resolve(),args.base)
