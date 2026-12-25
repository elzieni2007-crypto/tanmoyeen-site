# tanmoyeen-site

الصفحة الرئيسية لموقع تنمويين مصر على https://tanmoyeenmasr.com

المصدر الأصلي: landing.html في ريبو tanmoyeen-masr.

## النسخة الإنجليزية
- الموقع بيفتح عربي، وزرار «English» فوق بيحوّله. لينك `?lang=en` بيفتحه إنجليزي على طول.
- الترجمات في `en.json` (المفتاح = النص العربي بالظبط).
- **عدّل العربي بس.** بعد أي رفع لـ `index.html` أو `site-stats.json`، الـ Action «ترجمة النسخة الإنجليزية» بيترجم أي نص جديد أو متعدّل بـ Claude ويحفظه في `en.json`، ويمسح الترجمات اللي نصها اتشال.
- محتاج secret اسمه `ANTHROPIC_API_KEY` في Settings → Secrets and variables → Actions.
- لو عايز تصلّح ترجمة بإيدك: عدّلها في `en.json`، والـ Action مش هيغيّرها طول ما النص العربي زي ما هو.
- فحص من غير ترجمة: `python3 scripts/translate.py --check`
