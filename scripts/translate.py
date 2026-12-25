#!/usr/bin/env python3
"""ترجمة تلقائية للنسخة الإنجليزية من الموقع.

بيقرا كل النصوص العربية في index.html (النصوص + alt/aria-label/title)،
ويقارنها بـ en.json:
- أي نص عربي جديد أو متعدّل ومالوش ترجمة: بيترجمه بـ Claude ويضيفه.
- أي ترجمة نصها العربي اتشال من الصفحة: بيمسحها.
بيشتغل لوحده من GitHub Actions بعد أي رفع لـ index.html.
محتاج secret اسمه ANTHROPIC_API_KEY في إعدادات الريبو.
"""
import json, os, re, sys, urllib.request
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, "index.html")
ENF = os.path.join(ROOT, "en.json")
AR = re.compile("[\u0600-\u06FF]")
# الأرقام دي بتتترجم بالكود في index.html (numEN)، فمش محتاجة ترجمة
CODE_KEYS = {"fb", "fb_short", "wa", "since", "ngo_contest", "vol_contest"}
MODEL = os.environ.get("TRANSLATE_MODEL", "claude-sonnet-5-5")


def arabic_strings(html):
    body = html[html.index("<body"):]
    body = re.sub(r"<script[\s\S]*?</script>", "", body)
    body = re.sub(r"<style[\s\S]*?</style>", "", body)
    out = []

    class P(HTMLParser):
        skip = 0
        def handle_starttag(self, t, a):
            d = dict(a)
            # الأرقام اللي بتيجي من site-stats.json بتتترجم بالكود (numEN)
            if "data-n" in d or d.get("id") in ("liveList", "ogrid", "langBtn"):
                self.skip += 1
                self._stack.append(True)
            else:
                self._stack.append(False)
            for k in ("alt", "aria-label", "title"):
                v = (d.get(k) or "").strip()
                if v and AR.search(v):
                    out.append(v)
        def handle_endtag(self, t):
            if self._stack and self._stack.pop():
                self.skip -= 1
        def handle_startendtag(self, t, a):
            self.handle_starttag(t, a)
            self.handle_endtag(t)
        def handle_data(self, data):
            v = data.strip()
            if v and AR.search(v) and not self.skip:
                out.append(v)

    p = P()
    p._stack = []
    p.feed(body)
    seen, res = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            res.append(x)
    return res


def translate(items, examples):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        print("::error::ANTHROPIC_API_KEY مش موجود في Secrets الريبو، فالنصوص دي ما اتترجمتش:")
        for x in items:
            print(" -", x)
        sys.exit(1)
    ex = "\n".join(json.dumps({k: v}, ensure_ascii=False) for k, v in list(examples.items())[:60])
    prompt = (
        "You translate the Arabic UI text of the website of Tanmoyeen Masr (تنمويين مصر), a community and set of "
        "digital platforms for people working in Egypt's development, NGO and civil-society sector, into natural, modern, "
        "concise website English.\n\nRules:\n"
        "- Keep the same meaning and tone as the existing translations below; reuse their terminology exactly "
        "(e.g. تنمويين مصر = Tanmoyeen Masr, جمعية = NGO, الأكاديمية = the Academy, منصة المنح = Grants Platform).\n"
        "- Keep emojis, numbers, URLs, emails and Latin words exactly as they are and in the same position.\n"
        "- Replace the arrow ← with →.\n"
        "- Never call a certificate accredited. شهادة حضور = attendance certificate, شهادة مشاركة = participation certificate.\n"
        "- Do not add facts, claims or words that are not in the Arabic.\n"
        "- Short labels stay short (button and menu text).\n\n"
        "Existing translations (for style and terminology):\n" + ex + "\n\n"
        "Translate each of these Arabic strings. Reply with ONLY a JSON object mapping each Arabic string, unchanged, "
        "to its English translation:\n" + json.dumps(items, ensure_ascii=False, indent=0)
    )
    body = json.dumps({"model": MODEL, "max_tokens": 8000, "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        res = json.load(r)
    text = "".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
    m = re.search(r"\{[\s\S]*\}", text)
    if not m:
        raise SystemExit("الرد ما فيهوش JSON: " + text[:300])
    got = json.loads(m.group(0))
    return {k: str(got[k]).strip() for k in items if k in got and str(got[k]).strip()}


def main():
    html = open(HTML, encoding="utf-8").read()
    en = json.load(open(ENF, encoding="utf-8")) if os.path.exists(ENF) else {}
    strings = arabic_strings(html)
    # النصوص (مش الأرقام) اللي في site-stats.json، زي وصف مسابقة أفضل جمعية
    try:
        nums = json.load(open(os.path.join(ROOT, "site-stats.json"), encoding="utf-8")).get("numbers", {})
        for k, v in nums.items():
            if k not in CODE_KEYS and isinstance(v, str) and AR.search(v) and v.strip() not in strings:
                strings.append(v.strip())
    except FileNotFoundError:
        pass
    missing = [s for s in strings if s not in en]
    unused = [k for k in en if k not in strings]
    print(f"نصوص عربية في الصفحة: {len(strings)} • محتاجة ترجمة: {len(missing)} • ترجمات قديمة هتتمسح: {len(unused)}")
    if "--check" in sys.argv:
        for x in missing:
            print(" + ", x)
        for x in unused:
            print(" - ", x)
        return
    new = {}
    for i in range(0, len(missing), 60):
        new.update(translate(missing[i:i + 60], en))
    for k, v in new.items():
        print(f"  {k}  →  {v}")
    left = [s for s in missing if s not in new]
    if left:
        print("::warning::ما اتترجموش:", left)
    out = {k: v for k, v in en.items() if k in strings}
    out.update(new)
    out = dict(sorted(out.items()))
    if out != en:
        with open(ENF, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
            f.write("\n")
        print("en.json اتحدث")
    else:
        print("مافيش تغيير")


if __name__ == "__main__":
    main()
