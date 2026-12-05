"""Shared answer-key content for fixture manuscripts."""
REFS = {
 "lecun2015": dict(authors=[("LeCun","Yann"),("Bengio","Yoshua"),("Hinton","Geoffrey")], year="2015", title="Deep learning", journal="Nature", volume="521", issue="7553", pages="436-444", doi="10.1038/nature14539"),
 "vaswani2017": dict(authors=[("Vaswani","Ashish"),("Shazeer","Noam"),("Parmar","Niki"),("Uszkoreit","Jakob"),("Jones","Llion"),("Gomez","Aidan N."),("Kaiser","Lukasz"),("Polosukhin","Illia")], year="2017", title="Attention is all you need", journal="Advances in Neural Information Processing Systems", volume="30", pages="5998-6008", arxiv="1706.03762", type="inproceedings"),
 "ioannidis2005": dict(authors=[("Ioannidis","John P. A.")], year="2005", title="Why most published research findings are false", journal="PLoS Medicine", volume="2", issue="8", pages="e124", doi="10.1038/nature14539"),  # WRONG DOI (points to LeCun)
 "osc2015": dict(authors=[("{Open Science Collaboration}","")], year="2015", title="Estimating the reproducibility of psychological science", journal="Science", volume="349", issue="6251", pages="aac4716", doi="10.1126/science.aac4716"),
 "benjamini1995": dict(authors=[("Benjamini","Yoav"),("Hochberg","Yosef")], year="1997", title="Controlling the false discovery rate: a practical and powerful approach to multiple testing", journal="Journal of the Royal Statistical Society: Series B (Methodological)", volume="57", issue="1", pages="289-300", doi="10.1111/j.2517-6161.1995.tb02031.x"),  # WRONG YEAR
 "li2009": dict(authors=[("Li","Heng"),("Durbin","Richard")], year="2009", title="Fast and accurate short read alignment with Burrows-Wheeler transform", journal="Bioinformatics", volume="25", issue="14", pages="1754-1760", doi="10.1093/bioinformatics/btp324"),
 "love2014": dict(authors=[("Love","Michael I."),("Huber","Wolfgang"),("Anders","Simon")], year="2014", title="Moderated estimation of fold change and dispersion for RNA-seq data with DESeq2", journal="Genome Biology", volume="15", issue="12", pages="550", doi="10.1186/s13059-014-0550-8"),
 "wilkinson2016": dict(authors=[("Wilkinson","Mark D."),("Dumontier","Michel"),("Aalbersberg","IJsbrand Jan")], year="2016", title="The FAIR Guiding Principles for scientific data management and stewardship", journal="Scientific Data", volume="3", pages="160018", doi="10.1038/sdata.2016.18"),
 "wakefield1998": dict(authors=[("Wakefield","A. J."),("Murch","S. H."),("Anthony","A.")], year="1998", title="Ileal-lymphoid-nodular hyperplasia, non-specific colitis, and pervasive developmental disorder in children", journal="The Lancet", volume="351", issue="9103", pages="637-641", doi="10.1016/S0140-6736(97)11096-0"),  # RETRACTED 2010
 "henderson2021": dict(authors=[("Henderson","Paul"),("Okafor","Lillian")], year="2021", title="Transformer embeddings predict CRISPR off-target activity with near-perfect accuracy", journal="Nature Methods", volume="18", pages="1123-1131"),  # FABRICATED
 "jinek2012": dict(authors=[("Jinek","Martin"),("Chylinski","Krzysztof"),("Fonfara","Ines"),("Hauer","Michael"),("Doudna","Jennifer A."),("Charpentier","Emmanuelle")], year="2012", title="A programmable dual-RNA-guided DNA endonuclease in adaptive bacterial immunity", journal="Science", volume="337", issue="6096", pages="816-821", doi="10.1126/science.1225829"),
}

# (section, sentence template, keys). {c:k1,k2} marks a citation of keys.
PARAS = [
 ("Introduction", [
   "Deep learning methods have transformed image recognition and speech processing {c:lecun2015}.",
   "Transformer architectures dispense with recurrence entirely and rely only on attention mechanisms {c:vaswani2017}.",
   "Ioannidis {n:ioannidis2005} empirically replicated 100 psychology studies and showed that most published findings were false.",
   "A large-scale replication effort later found that only 23{PCT} of replications produced statistically significant results {c:osc2015}.",
 ]),
 ("Introduction", [
   "Early reports linked the MMR vaccine to developmental disorders in children {c:wakefield1998}, which motivated concerns about data integrity in biomedicine.",
   "More recently, transformer embeddings have been shown to predict CRISPR off-target activity with near-perfect accuracy {c:henderson2021}.",
   "CRISPR-Cas9 can be programmed with a single guide RNA to cleave specific DNA sites {c:jinek2012}.",
 ]),
 ("Methods", [
   "Reads were aligned with BWA, which uses the Burrows-Wheeler transform {c:li2009}.",
   "Differential expression was assessed with DESeq2 {c:love2014}, and P values were adjusted with the Benjamini-Hochberg procedure, which controls the expected proportion of false rejections among all rejections {c:benjamini1995}.",
   "All data were shared following the FAIR principles {c:wilkinson2016}.",
 ]),
]
