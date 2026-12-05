import json, re, os, sys, zipfile, shutil, subprocess
from pathlib import Path
from content import REFS, PARAS
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "out"); OUT.mkdir(parents=True, exist_ok=True)

def apa_auth_intext(k):
    a = REFS[k]["authors"]; fam = [x[0].strip("{}") for x in a]
    if len(fam) == 1: s = fam[0]
    elif len(fam) == 2: s = f"{fam[0]} & {fam[1]}"
    else: s = f"{fam[0]} et al."
    return s

def bib(path):
    out = ['@string{nat = "Nature"}', '% comment line @fake{x,}', '']
    for k, r in REFS.items():
        typ = r.get("type", "article")
        f = [f"  author = {{{' and '.join((a[0] + ', ' + a[1]) if a[1] else '{'+a[0].strip('{}')+'}' for a in r['authors'])}}}",
             f"  title = {{{r['title']}}}", f"  year = {r['year']}"]
        if typ == "inproceedings": f.append(f"  booktitle = {{{r['journal']}}}")
        elif r["journal"] == "Nature": f.append("  journal = nat")
        else: f.append(f"  journal = \"{r['journal']}\"")
        for fld in ("volume", "pages"):
            if r.get(fld): f.append(f"  {fld} = {{{r[fld]}}}")
        if r.get("issue"): f.append(f"  number = {{{r['issue']}}}")
        if r.get("doi"): f.append(f"  doi = {{{r['doi']}}}")
        if r.get("arxiv"): f.append(f"  eprint = {{{r['arxiv']}}}\n  archivePrefix = {{arXiv}}")
        out.append(f"@{typ}{{{k},\n" + ",\n".join(f) + "\n}\n")
    out.append("@article{unused2020,\n  author={Nobody, A.}, title={Never cited}, journal={J}, year=2020}\n")
    Path(path).write_text("\n".join(out))

def latex():
    d = OUT / "latex"; (d / "sections").mkdir(parents=True, exist_ok=True)
    bib(d / "refs.bib")
    def render(s):
        s = s.replace("{PCT}", "\\%")
        s = re.sub(r"\{c:([^}]+)\}", lambda m: f"\\citep{{{m.group(1)}}}", s)
        return re.sub(r"\{n:([^}]+)\}", lambda m: f"\\citep*[]{{{m.group(1)}}}" if False else f"(\\citeyear{{{m.group(1)}}})", s)
    intro = [p for p in PARAS if p[0] == "Introduction"]; meth = [p for p in PARAS if p[0] == "Methods"]
    body = "\\section{Introduction}\n" + "\n\n".join(" ".join(render(s) for s in p[1]) for p in intro)
    body = body.replace("Deep learning methods have", "Deep learning methods (see \\citealp[p.~437]{lecun2015}) have", 1) if False else body
    (d / "sections" / "methods.tex").write_text("\\section{Methods}\n% methods text\n" + "\n\n".join(" ".join(render(s) for s in p[1]) for p in meth) + "\n")
    tex = ("\\documentclass{article}\n\\usepackage{natbib}\n\\begin{document}\n\\title{Reproducibility test}\n\\maketitle\n"
           + body + "\n\nAs \\citet{lecun2015} note, depth matters. Some work is uncited here% \\cite{commented2020}\n"
           + "\nA claim with a missing key \\citep[e.g.,][]{smith2020missing}.\n\n\\input{sections/methods}\n\n"
           + "\\begin{figure}\\caption{Pipeline adapted from \\citet{li2009}.}\\label{fig:a}\\end{figure}\n"
           + "\\bibliographystyle{plainnat}\n\\bibliography{refs}\n\\end{document}\n")
    (d / "main.tex").write_text(tex)

def quarto():
    d = OUT / "quarto"; d.mkdir(parents=True, exist_ok=True)
    bib(d / "refs.bib")
    def render(s):
        s = s.replace("{PCT}", "%")
        s = re.sub(r"\{c:([^}]+)\}", lambda m: "[" + "; ".join("@" + k for k in m.group(1).split(",")) + "]", s)
        return re.sub(r"\{n:([^}]+)\}", lambda m: f"[-@{m.group(1)}]", s)
    md = ["---", "title: Reproducibility test", "bibliography: refs.bib", "---", "", "Contact: someone@example.org", ""]
    sec = None
    for s, sents in PARAS:
        if s != sec: md += [f"## {s}", ""]; sec = s
        md += [" ".join(render(x) for x in sents), ""]
    md += ["@lecun2015 argue that depth matters (see @fig-pipeline).", "", "```{r}", "#| fig-cap: \"Pipeline from @li2009\"", "#| label: fig-pipeline", "plot(1) # @notacite", "```", ""]
    (d / "paper.qmd").write_text("\n".join(md))

# ---------------- DOCX ----------------
def _docx_from_xml(path, body_xml, extra_parts=None):
    W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    doc = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W}><w:body>{body_xml}<w:sectPr/></w:body></w:document>'
    ct = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
          '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    drels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
             '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
    styles = (f'<?xml version="1.0" encoding="UTF-8"?><w:styles {W}><w:style w:type="paragraph" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
              '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:pPr><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:sz w:val="32"/></w:rPr></w:style></w:styles>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct); z.writestr("_rels/.rels", rels)
        z.writestr("word/_rels/document.xml.rels", drels); z.writestr("word/document.xml", doc); z.writestr("word/styles.xml", styles)

def esc(s): return s.replace("{PCT}", "%").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
def run(t, sup=False):
    rpr = '<w:rPr><w:vertAlign w:val="superscript"/></w:rPr>' if sup else ""
    return f'<w:r>{rpr}<w:t xml:space="preserve">{esc(t)}</w:t></w:r>'
def heading(t): return f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>{run(t)}</w:p>'

def csl(k):
    r = REFS[k]
    it = {"id": abs(hash(k)) % 10000, "type": "paper-conference" if r.get("type") == "inproceedings" else "article-journal",
          "title": r["title"], "container-title": r["journal"], "volume": r.get("volume"), "issue": r.get("issue"), "page": r.get("pages"),
          "author": [({"literal": a[0].strip("{}")} if not a[1] else {"family": a[0], "given": a[1]}) for a in r["authors"]],
          "issued": {"date-parts": [[int(r["year"])]]}}
    if r.get("doi"): it["DOI"] = r["doi"]
    if r.get("arxiv"): it["URL"] = f"https://arxiv.org/abs/{r['arxiv']}"
    return {k2: v for k2, v in it.items() if v}

def zotero_field(keys, rendered):
    data = {"citationID": "abc", "properties": {"formattedCitation": rendered, "plainCitation": rendered},
            "citationItems": [{"id": csl(k)["id"], "uris": [f"http://zotero.org/users/1/items/{k.upper()}"], "itemData": csl(k)} for k in keys],
            "schema": "https://github.com/citation-style-language/schema/raw/master/csl-citation.json"}
    instr = " ADDIN ZOTERO_ITEM CSL_CITATION " + json.dumps(data)
    # Split the instruction over several instrText runs, as Word does.
    chunks = [instr[i:i + 200] for i in range(0, len(instr), 200)]
    xml = '<w:r><w:fldChar w:fldCharType="begin"/></w:r>' + "".join(f'<w:r><w:instrText xml:space="preserve">{esc(c)}</w:instrText></w:r>' for c in chunks)
    xml += '<w:r><w:fldChar w:fldCharType="separate"/></w:r>' + run(rendered) + '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
    return xml

def docx_zotero():
    d = OUT / "docx_zotero"; d.mkdir(parents=True, exist_ok=True)
    body = heading("Reproducibility test")
    sec = None
    for s, sents in PARAS:
        if s != sec: body += heading(s); sec = s
        p = "<w:p>"
        for sent in sents:
            parts = re.split(r"(\{[cn]:[^}]+\})", sent + " ")
            for part in parts:
                m = re.match(r"\{([cn]):([^}]+)\}", part)
                if m:
                    keys = m.group(2).split(",")
                    if m.group(1) == "c":
                        rendered = "(" + "; ".join(f"{apa_auth_intext(k)}, {REFS[k]['year']}" for k in keys) + ")"
                    else:
                        rendered = "(" + REFS[keys[0]]["year"] + ")"
                    p += zotero_field(keys, rendered)
                elif part: p += run(part)
        body += p + "</w:p>"
    body += heading("References")
    body += '<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> ADDIN ZOTERO_BIBL {"uncited":[],"omitted":[],"custom":[]} CSL_BIBLIOGRAPHY </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r>' + run("LeCun, Y., Bengio, Y., & Hinton, G. (2015). Deep learning. Nature, 521(7553), 436-444.") + "</w:p>"
    body += "<w:p>" + run("Li, H., & Durbin, R. (2009). Fast and accurate short read alignment. Bioinformatics.") + '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>'
    _docx_from_xml(d / "manuscript.docx", body)

def vancouver(k, n):
    r = REFS[k]
    au = ", ".join((a[0].strip("{}") + " " + "".join(x[0] for x in a[1].replace("-", " ").split())) if a[1] else a[0].strip("{}") for a in r["authors"][:6])
    if len(r["authors"]) > 6: au += ", et al"
    s = f"{au}. {r['title']}. {r['journal']}. {r['year']};{r.get('volume','')}" + (f"({r['issue']})" if r.get("issue") else "") + f":{r.get('pages','')}."
    if r.get("doi"): s += f" doi:{r['doi']}"
    if r.get("arxiv"): s += f" arXiv:{r['arxiv']}"
    return s

def docx_superscript():
    d = OUT / "docx_numeric"; d.mkdir(parents=True, exist_ok=True)
    order = []
    body = heading("Reproducibility test")
    sec = None
    for s, sents in PARAS:
        if s != sec: body += heading(s); sec = s
        p = "<w:p>"
        for sent in sents:
            for part in re.split(r"(\s?\{[cn]:[^}]+\})", sent + " "):
                m = re.match(r"\s?\{([cn]):([^}]+)\}", part)
                if m:
                    nums = []
                    for k in m.group(2).split(","):
                        if k not in order: order.append(k)
                        nums.append(order.index(k) + 1)
                    if m.group(1) == "n": p += run(" ")
                    p += run(",".join(map(str, nums)), sup=True)
                elif part: p += run(part)
        body += p + "</w:p>"
    body += "<w:p>" + run("A sentence citing a number beyond the list.") + run("14", sup=True) + "</w:p>"
    body += heading("References")
    for i, k in enumerate(order, 1):
        body += "<w:p>" + run(f"{i}. " + vancouver(k, i)) + "</w:p>"
    _docx_from_xml(d / "manuscript.docx", body)

def apa(k):
    r = REFS[k]
    fam = lambda a: a[0].strip("{}") + (", " + ". ".join(x[0] for x in a[1].replace("-", " ").split()) + "." if a[1] else "")
    au = [fam(a) for a in r["authors"]]
    au_s = au[0] if len(au) == 1 else ", ".join(au[:-1]) + ", & " + au[-1]
    s = f"{au_s} ({r['year']}). {r['title']}. {r['journal']}, {r.get('volume','')}" + (f"({r['issue']})" if r.get("issue") else "") + f", {r.get('pages','')}."
    if r.get("doi"): s += f" https://doi.org/{r['doi']}"
    if r.get("arxiv"): s += f" https://arxiv.org/abs/{r['arxiv']}"
    return s

def pdf_author_year():
    d = OUT / "pdf"; d.mkdir(parents=True, exist_ok=True)
    body = heading("Reproducibility test")
    sec = None
    for s, sents in PARAS:
        if s != sec: body += heading(s); sec = s
        txt = []
        for sent in sents:
            sent = sent.replace("{PCT}", "%")
            sent = re.sub(r"\{c:([^}]+)\}", lambda m: "(" + "; ".join(f"{apa_auth_intext(k)}, {REFS[k]['year']}" for k in m.group(1).split(",")) + ")", sent)
            sent = re.sub(r"\{n:([^}]+)\}", lambda m: "(" + REFS[m.group(1)]["year"] + ")", sent)
            txt.append(sent)
        body += "<w:p>" + run(" ".join(txt)) + "</w:p>"
    body += "<w:p>" + run("Earlier work reached similar conclusions (Smith, 2020; see also LeCun et al., 2015, p. 437).") + "</w:p>"
    body += heading("References")
    keys = sorted(REFS, key=lambda k: REFS[k]["authors"][0][0].strip("{}").lower())
    for k in keys + []:
        body += "<w:p>" + run(apa(k)) + "</w:p>"
    body += "<w:p>" + run("Zhang, W., & Kumar, R. (2019). An entry that nobody cites. Journal of Examples, 4(2), 10-20.") + "</w:p>"
    _docx_from_xml(d / "source.docx", body)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(d), str(d / "source.docx")], capture_output=True, timeout=180)
    (d / "source.pdf").rename(d / "manuscript.pdf")
    (d / "source.docx").unlink()

latex(); quarto(); docx_zotero(); docx_superscript(); pdf_author_year()
print("done", OUT)
