# -*- coding: utf-8 -*-
"""Build the paper on top of the official IEEE conference Word template (unpacked dir)."""
import re, sys, os, shutil, zipfile
from xml.sax.saxutils import escape
sys.path.insert(0, os.path.dirname(__file__))
import content as C

TPL, OUT = sys.argv[1], sys.argv[2]          # unpacked template dir, output .docx
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "build_tmp")
shutil.rmtree(WORK, ignore_errors=True)
shutil.copytree(TPL, WORK)

doc = open(f"{WORK}/word/document.xml", encoding="utf8").read()
# US Letter (IEEE conference template, letter version): 8.5 x 11 in, top 0.75 in, bottom 1 in, left/right 0.625 in
# Default A4 (IAICT 2027: "Papers must be written on A4-format page"); PAPER=letter for US Letter venues.
LETTER = os.environ.get("PAPER", "a4") == "letter"
# IAICT 2027: no page numbers, headers or footers (drops the template's "XXX-X-XXXX... (c)20XX IEEE" line).
# FOOTER=keep restores the template footer.
if os.environ.get("FOOTER", "none") == "none":
    doc = re.sub(r'<w:(header|footer)Reference [^>]*/>', '', doc)
if LETTER:
    doc = re.sub(r'<w:pgSz w:w="11906" w:h="16838" w:code="9"/>', '<w:pgSz w:w="12240" w:h="15840" w:code="1"/>', doc)
    doc = re.sub(r'w:right="(893|907)"', 'w:right="900"', doc)
    doc = re.sub(r'w:left="(893|907)"', 'w:left="900"', doc)
TEXTW = 12240 - 1800 if LETTER else 10092
head = doc[:doc.index("<w:body>") + len("<w:body>")]
sects = re.findall(r"<w:sectPr.*?</w:sectPr>", doc, re.S)
S_TITLE, S_AUTH, S_BODY, S_END = sects[0], sects[1], sects[3], sects[4]
S_AUTH = S_AUTH.replace('<w:cols w:num="3" w:space="720"/>', '<w:cols w:num="2" w:space="720"/>')

# ---------- citation numbering by first appearance ----------
order = []
def collect(text):
    for grp in re.findall(r"\\cite\{([^}]*)\}", text):
        for k in grp.split(","):
            k = k.strip()
            if k not in order: order.append(k)
for item in C.BODY:
    if item[0] in ("p", "bullet"): collect(item[1])
missing = [k for k in order if k not in C.REFS]
assert not missing, missing
num = {k: i + 1 for i, k in enumerate(order)}

def cite_str(keys):
    ns = sorted(num[k.strip()] for k in keys.split(","))
    out, i = [], 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1: j += 1
        out.append(f"[{ns[i]}]\u2013[{ns[j]}]" if j - i >= 2 else ", ".join(f"[{n}]" for n in ns[i:j + 1]))
        i = j + 1
    return ", ".join(out)

# ---------- inline markup -> runs ----------
TOK = re.compile(r"(\*\*.+?\*\*|\*.+?\*|_\{.+?\}|\^\{.+?\}|\\cite\{[^}]*\}|\[\[.+?\]\])")
def runs(text, base=""):
    xml = []
    for part in TOK.split(text):
        if not part: continue
        rpr, t = base, part
        if part.startswith("**"): rpr += "<w:b/>"; t = part[2:-2]
        elif part.startswith("*"): rpr += "<w:i/>"; t = part[1:-1]
        elif part.startswith("_{"): rpr += '<w:vertAlign w:val="subscript"/>'; t = part[2:-1]
        elif part.startswith("^{"): rpr += '<w:vertAlign w:val="superscript"/>'; t = part[2:-1]
        elif part.startswith("\\cite"): t = cite_str(part[6:-1])
        elif part.startswith("[["): rpr += '<w:highlight w:val="yellow"/>'; t = part[2:-2]
        rp = f"<w:rPr>{rpr}</w:rPr>" if rpr else ""
        xml.append(f'<w:r>{rp}<w:t xml:space="preserve">{escape(t)}</w:t></w:r>')
    return "".join(xml)

def para(style, text, extra_ppr="", sect=""):
    return f'<w:p><w:pPr><w:pStyle w:val="{style}"/>{extra_ppr}{sect}</w:pPr>{runs(text)}</w:p>'

body = []
# Title + authors (single-column section); authors in a borderless table so the blocks align
body.append(para("papertitle", C.TITLE))
cw = TEXTW // len(C.AUTHORS) if len(C.AUTHORS) > 1 else TEXTW  # full width: long affiliation lines stay on one line
cells = []
for a in C.AUTHORS:
    parts = []
    for j, line in enumerate(a):
        parts.append(runs(line, "<w:i/>" if j in (1, 2) else ""))
        if j < len(a) - 1: parts.append("<w:r><w:br/></w:r>")
    cells.append(f'<w:tc><w:tcPr><w:tcW w:w="{cw}" w:type="dxa"/></w:tcPr><w:p><w:pPr><w:pStyle w:val="Author"/><w:spacing w:before="120" w:after="120"/></w:pPr>{"".join(parts)}</w:p></w:tc>')
gcols = "".join('<w:gridCol w:w="%d"/>' % cw for _ in C.AUTHORS)
nob = "".join(f'<w:{s} w:val="nil"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
body.append(f'<w:tbl><w:tblPr><w:tblW w:w="{cw * len(C.AUTHORS)}" w:type="dxa"/><w:jc w:val="center"/><w:tblBorders>{nob}</w:tblBorders>'
            f'<w:tblLayout w:type="fixed"/><w:tblLook w:val="0000"/></w:tblPr><w:tblGrid>{gcols}</w:tblGrid>'
            f'<w:tr>{"".join(cells)}</w:tr></w:tbl>')
body.append(f'<w:p><w:pPr><w:pStyle w:val="Author"/><w:spacing w:before="0" w:after="120"/>{S_TITLE}</w:pPr></w:p>')

# Abstract & keywords
body.append(f'<w:p><w:pPr><w:pStyle w:val="Abstract"/></w:pPr><w:r><w:rPr><w:i/></w:rPr><w:t xml:space="preserve">Abstract</w:t></w:r><w:r><w:t xml:space="preserve">\u2014{escape(C.ABSTRACT)}</w:t></w:r></w:p>')
body.append(f'<w:p><w:pPr><w:pStyle w:val="Keywords"/></w:pPr><w:r><w:t xml:space="preserve">Keywords\u2014{escape(C.KEYWORDS)}</w:t></w:r></w:p>')

# ---------- tables / figures ----------
def table(key):
    cap, widths, rows = C.TABLES[key]
    out = [para("tablehead", cap, "<w:keepNext/>")]
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    b = '<w:top w:val="single" w:sz="4" w:space="0" w:color="auto"/><w:left w:val="single" w:sz="4" w:space="0" w:color="auto"/><w:bottom w:val="single" w:sz="4" w:space="0" w:color="auto"/><w:right w:val="single" w:sz="4" w:space="0" w:color="auto"/><w:insideH w:val="single" w:sz="4" w:space="0" w:color="auto"/><w:insideV w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
    trs = []
    for ri, r in enumerate(rows):
        style = "tablecolhead" if ri == 0 else "tablecopy"
        trpr = "<w:trPr><w:cantSplit/><w:tblHeader/><w:jc w:val=\"center\"/></w:trPr>" if ri == 0 else "<w:trPr><w:cantSplit/><w:jc w:val=\"center\"/></w:trPr>"
        JC = '<w:jc w:val="center"/>'
        KN = "<w:keepNext/>" if ri < len(rows) - 1 else ""  # keep the whole table on one page/column
        tcs = "".join(
            f'<w:tc><w:tcPr><w:tcW w:w="{widths[ci]}" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'
            f'<w:p><w:pPr><w:pStyle w:val="{style}"/>{KN}{JC if (ri > 0 and ci > 0) else ""}</w:pPr>{runs(c)}</w:p></w:tc>'
            for ci, c in enumerate(r))
        trs.append(f"<w:tr>{trpr}{tcs}</w:tr>")
    out.append(f'<w:tbl><w:tblPr><w:tblW w:w="{sum(widths)}" w:type="dxa"/><w:jc w:val="center"/><w:tblBorders>{b}</w:tblBorders>'
               f'<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="60" w:type="dxa"/><w:right w:w="60" w:type="dxa"/></w:tblCellMar>'
               f'<w:tblLook w:val="0000"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>{"".join(trs)}</w:tbl>')
    # small spacer after the table (exact 4 pt instead of a full body-text line)
    out.append('<w:p><w:pPr><w:pStyle w:val="BodyText"/><w:spacing w:after="0" w:line="80" w:lineRule="exact"/></w:pPr></w:p>')
    return "".join(out)

rels_extra, img_id = [], [0]
def figure(key):
    fn, aspect, cap = C.FIGS[key]
    img_id[0] += 1; n = img_id[0]
    rid = f"rIdImg{n}"
    shutil.copy(os.path.join(HERE, fn), f"{WORK}/word/media/{fn}")
    rels_extra.append(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{fn}"/>')
    cx = int(3.3 * 914400); cy = int(cx * aspect)
    drawing = (f'<w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
               f'<wp:docPr id="{100 + n}" name="Figure {n}"/><wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
               f'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
               f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="{100 + n}" name="{fn}"/><pic:cNvPicPr/></pic:nvPicPr>'
               f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
               f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
               f'</a:graphicData></a:graphic></wp:inline></w:drawing>')
    return (f'<w:p><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="0"/><w:jc w:val="center"/></w:pPr><w:r>{drawing}</w:r></w:p>'
            + para("figurecaption", cap))

def equation(text, n):
    tabs = '<w:tabs><w:tab w:val="clear" w:pos="2520"/><w:tab w:val="clear" w:pos="5040"/><w:tab w:val="center" w:pos="2430"/><w:tab w:val="right" w:pos="4860"/></w:tabs>'
    font = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
    inner = runs(text, font)
    return (f'<w:p><w:pPr><w:pStyle w:val="equation"/>{tabs}<w:spacing w:before="60" w:after="60"/><w:jc w:val="left"/></w:pPr>'
            f'<w:r><w:tab/></w:r>{inner}<w:r><w:rPr>{font}</w:rPr><w:tab/><w:t>({n})</w:t></w:r></w:p>')

STY = {"h1": "Heading1", "h2": "Heading2", "h5": "Heading5", "p": "BodyText", "bullet": "bulletlist"}
for item in C.BODY:
    kind = item[0]
    if kind in STY: body.append(para(STY[kind], item[1]))
    elif kind == "eq": body.append(equation(item[1], item[2]))
    elif kind == "table": body.append(table(item[1]))
    elif kind == "fig": body.append(figure(item[1]))
    elif kind == "refs":
        for k in order: body.append(para("references", C.REFS[k]))
# close the two-column body section, then the final (empty) section
body.append(f'<w:p><w:pPr><w:pStyle w:val="BodyText"/>{S_BODY}</w:pPr></w:p>')
xml = head + "".join(body) + S_END + "</w:body></w:document>"
open(f"{WORK}/word/document.xml", "w", encoding="utf8").write(xml)

# relationships & content types
rp = f"{WORK}/word/_rels/document.xml.rels"
r = open(rp, encoding="utf8").read().replace("</Relationships>", "".join(rels_extra) + "</Relationships>")
open(rp, "w", encoding="utf8").write(r)
ct = f"{WORK}/[Content_Types].xml"
c = open(ct, encoding="utf8").read()
if 'Extension="png"' not in c:
    c = c.replace("<Default Extension=\"xml\"", '<Default Extension="png" ContentType="image/png"/><Default Extension="xml"', 1)
open(ct, "w", encoding="utf8").write(c)
# document properties
cp = f"{WORK}/docProps/core.xml"
if os.path.exists(cp):
    x = open(cp, encoding="utf8").read()
    x = re.sub(r"<dc:title>.*?</dc:title>", f"<dc:title>{escape(C.TITLE)}</dc:title>", x)
    open(cp, "w", encoding="utf8").write(x)

if os.path.exists(OUT): os.remove(OUT)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for root, _, files in os.walk(WORK):
        for f in files:
            full = os.path.join(root, f)
            z.write(full, os.path.relpath(full, WORK).replace(os.sep, "/"))
print("refs cited:", len(order), "of", len(C.REFS), "| unused:", [k for k in C.REFS if k not in num])
print("written", OUT)
