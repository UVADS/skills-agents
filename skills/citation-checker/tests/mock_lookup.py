"""Run lookup_references against canned API responses to test matching logic offline."""
import sys, json, re, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import lookup_references as L

def cr(doi, title, authors, year, journal, vol=None, issue=None, page=None, typ="journal-article", **extra):
    m = {"DOI": doi, "title": [title], "author": [{"family": f, "given": g} if g is not None else {"name": f} for f, g in authors],
         "issued": {"date-parts": [[int(year)]]}, "container-title": [journal], "volume": vol, "issue": issue, "page": page, "type": typ, "score": 50}
    m.update(extra); return {k: v for k, v in m.items() if v is not None}

TRUE = [
 cr("10.1038/nature14539", "Deep learning", [("LeCun","Yann"),("Bengio","Yoshua"),("Hinton","Geoffrey")], 2015, "Nature", "521", "7553", "436-444"),
 cr("10.1371/journal.pmed.0020124", "Why Most Published Research Findings Are False", [("Ioannidis","John P. A.")], 2005, "PLoS Medicine", "2", "8", "e124"),
 cr("10.1126/science.aac4716", "Estimating the reproducibility of psychological science", [("Open Science Collaboration", None)], 2015, "Science", "349", "6251", "aac4716"),
 cr("10.1111/j.2517-6161.1995.tb02031.x", "Controlling the False Discovery Rate: A Practical and Powerful Approach to Multiple Testing", [("Benjamini","Yoav"),("Hochberg","Yosef")], 1995, "Journal of the Royal Statistical Society Series B: Statistical Methodology", "57", "1", "289-300"),
 cr("10.1093/bioinformatics/btp324", "Fast and accurate short read alignment with Burrows–Wheeler transform", [("Li","H."),("Durbin","R.")], 2009, "Bioinformatics", "25", "14", "1754-1760"),
 cr("10.1186/s13059-014-0550-8", "Moderated estimation of fold change and dispersion for RNA-seq data with DESeq2", [("Love","Michael I"),("Huber","Wolfgang"),("Anders","Simon")], 2014, "Genome Biology", "15", "12", "550"),
 cr("10.1038/sdata.2016.18", "The FAIR Guiding Principles for scientific data management and stewardship", [("Wilkinson","Mark D.")] + [(f"Author{i}","X") for i in range(50)], 2016, "Scientific Data", "3", "1", None),
 cr("10.1016/s0140-6736(97)11096-0", "RETRACTED: Ileal-lymphoid-nodular hyperplasia, non-specific colitis, and pervasive developmental disorder in children", [("Wakefield","AJ"),("Murch","SH"),("Anthony","A")], 1998, "The Lancet", "351", "9103", "637-641"),
 cr("10.1126/science.1225829", "A Programmable Dual-RNA–Guided DNA Endonuclease in Adaptive Bacterial Immunity", [("Jinek","Martin"),("Chylinski","Krzysztof"),("Fonfara","Ines"),("Hauer","Michael"),("Doudna","Jennifer A."),("Charpentier","Emmanuelle")], 2012, "Science", "337", "6096", "816-821"),
]
JUNK = [
 cr("10.1038/s41592-020-0001-x", "Deep learning improves prediction of CRISPR-Cpf1 guide RNA activity", [("Kim","H. K.")], 2018, "Nature Biotechnology"),
 cr("10.1093/nar/gkab123", "Predicting off-target effects for end-to-end CRISPR guide design", [("Listgarten","J.")], 2018, "Nature Biomedical Engineering"),
]
BY_DOI = {m["DOI"].lower(): m for m in TRUE}
NOTICE = {"DOI": "10.1016/s0140-6736(10)60175-4", "title": ["Retraction—Ileal-lymphoid-nodular hyperplasia..."], "type": "journal-article",
          "update-to": [{"DOI": "10.1016/s0140-6736(97)11096-0", "type": "retraction", "label": "Retraction", "updated": {"date-parts": [[2010, 2, 6]]}}]}

def fake_get(self, url, params=None, headers=None, kind="json", cache=True):
    if params: url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params, doseq=True)
    u = urllib.parse.urlparse(url); q = urllib.parse.parse_qs(u.query)
    self.host_ok.add(u.netloc)
    if u.netloc == "api.crossref.org":
        if u.path.startswith("/works/"):
            doi = urllib.parse.unquote(u.path[len("/works/"):]).lower()
            return (200, {"message": BY_DOI[doi]}) if doi in BY_DOI else (404, None)
        if "filter" in q:
            doi = q["filter"][0].split(":", 1)[1]
            return 200, {"message": {"items": [NOTICE] if doi == "10.1016/s0140-6736(97)11096-0" else []}}
        qb = q.get("query.bibliographic", [""])[0]
        from cc_common import title_similarity
        hits = sorted(TRUE + JUNK, key=lambda m: -max(title_similarity(qb[:len(m["title"][0]) + 40], m["title"][0]), title_similarity(qb, m["title"][0])))
        return 200, {"message": {"items": hits[:5]}}
    if u.netloc == "api.openalex.org":
        if u.path.startswith("/works/doi:"):
            doi = urllib.parse.unquote(u.path[len("/works/doi:"):]).lower()
            if doi in BY_DOI:
                m = BY_DOI[doi]
                return 200, {"id": "W1", "doi": "https://doi.org/" + doi, "title": m["title"][0], "publication_year": m["issued"]["date-parts"][0][0],
                             "authorships": [{"author": {"display_name": (a.get("given","") + " " + a.get("family", a.get("name",""))).strip()}} for a in m["author"]],
                             "is_retracted": doi.startswith("10.1016/s0140-6736(97)"), "primary_location": {"source": {"display_name": m["container-title"][0]}},
                             "best_oa_location": {"pdf_url": f"https://example.org/{doi}.pdf"} if "plos" in m["container-title"][0].lower() else None,
                             "ids": {"pmcid": "https://www.ncbi.nlm.nih.gov/pmc/articles/1182327"} if "pmed" in doi else {},
                             "abstract_inverted_index": {"Abstract": [0], "words": [1]}}
            return 404, None
        return 200, {"results": []}
    if u.netloc == "export.arxiv.org":
        if "id_list=1706.03762" in url:
            atom = """<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom"><entry><id>http://arxiv.org/abs/1706.03762v7</id>
            <published>2017-06-12T17:57:34Z</published><title>Attention Is All You Need</title><summary>The dominant sequence transduction models...</summary>
            <author><name>Ashish Vaswani</name></author><author><name>Noam Shazeer</name></author><link title="pdf" href="http://arxiv.org/pdf/1706.03762v7"/></entry></feed>"""
            return 200, atom
        return 200, '<feed xmlns="http://www.w3.org/2005/Atom"></feed>'
    return None, "blocked in mock"

L.Http.get = fake_get
wd = sys.argv[1]
L.main([wd, "--workers", "1"])
d = json.load(open(f"{wd}/lookup.json"))
for rid, r in d["results"].items():
    print(rid, r["status"], r.get("confidence"), "RETRACTED" if r.get("retracted") else "", r["label"][:45])
    for x in r["discrepancies"]: print("     -", x["severity"], x["field"], x["message"][:110])
