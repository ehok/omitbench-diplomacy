#!/usr/bin/env python3
"""html -> plain text lines (scripts/styles/nav removed), for raw_v2 archiving. Usage: html2txt.py IN.html > OUT.txt"""
import sys, re, html
h = open(sys.argv[1], errors="ignore").read()
h = re.sub(r"<(script|style|noscript|svg)\b.*?</\1>", "", h, flags=re.S | re.I)
h = re.sub(r"<br\s*/?>|</p>|</div>|</h\d>|</li>", "\n", h, flags=re.I)
t = html.unescape(re.sub(r"<[^>]+>", " ", h))
lines = [re.sub(r"[ \t ]+", " ", l).strip() for l in t.split("\n")]
print("\n".join(l for l in lines if l))
