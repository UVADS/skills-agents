"""Build the two harder test manuscripts used by evals/docx-vancouver-large and
evals/quarto-subtle-miscitations.

    python3 tests/make_hard_fixtures.py OUTDIR

Every reference that is meant to be correct was taken from its Crossref (or
DataCite) record. The planted problems are listed in PLANTED below and in each
eval's graders. Needs python-docx.
"""

import json
import sys
from pathlib import Path

from docx import Document
from docx.shared import Pt

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "out")

# ---------------------------------------------------------------------------
# Case 1: a 46-reference Vancouver-style review in Word, typed citations, no
# reference-manager fields.
# ---------------------------------------------------------------------------

VANCOUVER_REFS = [
    # 1 numeric mismatch in text (88 million variants, not 150 million)
    "1000 Genomes Project Consortium, Auton A, Brooks LD, Durbin RM, Garrison EP, Kang HM, et al. A global reference for human genetic variation. Nature. 2015;526(7571):68-74. doi:10.1038/nature15393",
    "1000 Genomes Project Consortium. A map of human genome variation from population-scale sequencing. Nature. 2010;467(7319):1061-73. doi:10.1038/nature09534",
    "Bycroft C, Freeman C, Petkova D, Band G, Elliott LT, Sharp K, et al. The UK Biobank resource with deep phenotyping and genomic data. Nature. 2018;562(7726):203-9. doi:10.1038/s41586-018-0579-z",
    "Sudlow C, Gallacher J, Allen N, Beral V, Burton P, Danesh J, et al. UK Biobank: an open access resource for identifying the causes of a wide range of complex diseases of middle and old age. PLoS Med. 2015;12(3):e1001779. doi:10.1371/journal.pmed.1001779",
    "Wellcome Trust Case Control Consortium. Genome-wide association study of 14,000 cases of seven common diseases and 3,000 shared controls. Nature. 2007;447(7145):661-78. doi:10.1038/nature05911",
    "Manolio TA, Collins FS, Cox NJ, Goldstein DB, Hindorff LA, Hunter DJ, et al. Finding the missing heritability of complex diseases. Nature. 2009;461(7265):747-53. doi:10.1038/nature08494",
    # 7 contradicted in text (polygenicity, not stratification, explains most inflation)
    "Bulik-Sullivan BK, Loh PR, Finucane HK, Ripke S, Yang J, Patterson N, et al. LD Score regression distinguishes confounding from polygenicity in genome-wide association studies. Nat Genet. 2015;47(3):291-5. doi:10.1038/ng.3211",
    "Li H, Durbin R. Fast and accurate short read alignment with Burrows-Wheeler transform. Bioinformatics. 2009;25(14):1754-60. doi:10.1093/bioinformatics/btp324",
    "Langmead B, Salzberg SL. Fast gapped-read alignment with Bowtie 2. Nat Methods. 2012;9(4):357-9. doi:10.1038/nmeth.1923",
    "Li H, Handsaker B, Wysoker A, Fennell T, Ruan J, Homer N, et al. The Sequence Alignment/Map format and SAMtools. Bioinformatics. 2009;25(16):2078-9. doi:10.1093/bioinformatics/btp352",
    "Li H, Durbin R. Fast and accurate long-read alignment with Burrows-Wheeler transform. Bioinformatics. 2010;26(5):589-95. doi:10.1093/bioinformatics/btp698",
    "Bolger AM, Lohse M, Usadel B. Trimmomatic: a flexible trimmer for Illumina sequence data. Bioinformatics. 2014;30(15):2114-20. doi:10.1093/bioinformatics/btu170",
    "McKenna A, Hanna M, Banks E, Sivachenko A, Cibulskis K, Kernytsky A, et al. The Genome Analysis Toolkit: a MapReduce framework for analyzing next-generation DNA sequencing data. Genome Res. 2010;20(9):1297-303. doi:10.1101/gr.107524.110",
    # 14 wrong year (1990)
    "Altschul SF, Gish W, Miller W, Myers EW, Lipman DJ. Basic local alignment search tool. J Mol Biol. 1997;215(3):403-10. doi:10.1016/S0022-2836(05)80360-2",
    "Quinlan AR, Hall IM. BEDTools: a flexible suite of utilities for comparing genomic features. Bioinformatics. 2010;26(6):841-2. doi:10.1093/bioinformatics/btq033",
    "Robinson JT, Thorvaldsdottir H, Winckler W, Guttman M, Lander ES, Getz G, et al. Integrative genomics viewer. Nat Biotechnol. 2011;29(1):24-6. doi:10.1038/nbt.1754",
    # 17 wrong DOI (bts653 is Rottger et al., a protein clustering paper)
    "Dobin A, Davis CA, Schlesinger F, Drenkow J, Zaleski C, Jha S, et al. STAR: ultrafast universal RNA-seq aligner. Bioinformatics. 2013;29(1):15-21. doi:10.1093/bioinformatics/bts653",
    # 18 first two authors swapped (Bray is first author)
    "Pimentel H, Bray NL, Melsted P, Pachter L. Near-optimal probabilistic RNA-seq quantification. Nat Biotechnol. 2016;34(5):525-7. doi:10.1038/nbt.3519",
    # 19 preprint with a published version (Nat Methods 2017)
    "Patro R, Duggal G, Love MI, Irizarry RA, Kingsford C. Salmon provides accurate, fast, and bias-aware transcript expression estimates using dual-phase inference. bioRxiv. 2015. doi:10.1101/021592",
    "Love MI, Huber W, Anders S. Moderated estimation of fold change and dispersion for RNA-seq data with DESeq2. Genome Biol. 2014;15(12):550. doi:10.1186/s13059-014-0550-8",
    # 21 wrong year (2010)
    "Robinson MD, McCarthy DJ, Smyth GK. edgeR: a Bioconductor package for differential expression analysis of digital gene expression data. Bioinformatics. 2012;26(1):139-40. doi:10.1093/bioinformatics/btp616",
    # 22 wrong journal (Nucleic Acids Res)
    "Ritchie ME, Phipson B, Wu D, Hu Y, Law CW, Shi W, et al. limma powers differential expression analyses for RNA-sequencing and microarray studies. Bioinformatics. 2015;43(7):e47. doi:10.1093/nar/gkv007",
    # 23 fabricated, real authors; Bioinformatics 32(18) pages 2783-2799 hold other articles
    "Love MI, Anders S, Huber W. Zero-inflated dispersion estimation corrects bias in bulk RNA-seq differential expression. Bioinformatics. 2016;32(18):2786-93.",
    # 24 scope mismatch in text (mouse retina, not human)
    "Macosko EZ, Basu A, Satija R, Nemesh J, Shekhar K, Goldman M, et al. Highly parallel genome-wide expression profiling of individual cells using nanoliter droplets. Cell. 2015;161(5):1202-14. doi:10.1016/j.cell.2015.05.002",
    "Stuart T, Butler A, Hoffman P, Hafemeister C, Papalexi E, Mauck WM, et al. Comprehensive integration of single-cell data. Cell. 2019;177(7):1888-902. doi:10.1016/j.cell.2019.05.031",
    "Wolf FA, Angerer P, Theis FJ. SCANPY: large-scale single-cell gene expression data analysis. Genome Biol. 2018;19(1):15. doi:10.1186/s13059-017-1382-0",
    "Lopez R, Regier J, Cole MB, Jordan MI, Yosef N. Deep generative modeling for single-cell transcriptomics. Nat Methods. 2018;15(12):1053-8. doi:10.1038/s41592-018-0229-2",
    "Jinek M, Chylinski K, Fonfara I, Hauer M, Doudna JA, Charpentier E. A programmable dual-RNA-guided DNA endonuclease in adaptive bacterial immunity. Science. 2012;337(6096):816-21. doi:10.1126/science.1225829",
    "Cong L, Ran FA, Cox D, Lin S, Barretto R, Habib N, et al. Multiplex genome engineering using CRISPR/Cas systems. Science. 2013;339(6121):819-23. doi:10.1126/science.1231143",
    "Mali P, Yang L, Esvelt KM, Aach J, Guell M, DiCarlo JE, et al. RNA-guided human genome engineering via Cas9. Science. 2013;339(6121):823-6. doi:10.1126/science.1232033",
    # 31 retracted (2014)
    "Obokata H, Wakayama T, Sasai Y, Kojima K, Vacanti MP, Niwa H, et al. Stimulus-triggered fate conversion of somatic cells into pluripotency. Nature. 2014;505(7485):641-7. doi:10.1038/nature12968",
    "Jumper J, Evans R, Pritzel A, Green T, Figurnov M, Ronneberger O, et al. Highly accurate protein structure prediction with AlphaFold. Nature. 2021;596(7873):583-9. doi:10.1038/s41586-021-03819-2",
    # 33 wrong paper by the same authors (learning without human data is Silver 2017)
    "Silver D, Huang A, Maddison CJ, Guez A, Sifre L, van den Driessche G, et al. Mastering the game of Go with deep neural networks and tree search. Nature. 2016;529(7587):484-9. doi:10.1038/nature16961",
    "Polack FP, Thomas SJ, Kitchin N, Absalon J, Gurtman A, Lockhart S, et al. Safety and efficacy of the BNT162b2 mRNA Covid-19 vaccine. N Engl J Med. 2020;383(27):2603-15. doi:10.1056/NEJMoa2034577",
    "Baden LR, El Sahly HM, Essink B, Kotloff K, Frey S, Novak R, et al. Efficacy and safety of the mRNA-1273 SARS-CoV-2 vaccine. N Engl J Med. 2021;384(5):403-16. doi:10.1056/NEJMoa2035389",
    # 36 retracted (2013)
    "Seralini GE, Clair E, Mesnage R, Gress S, Defarge N, Malatesta M, et al. Long term toxicity of a Roundup herbicide and a Roundup-tolerant genetically modified maize. Food Chem Toxicol. 2012;50(11):4221-31. doi:10.1016/j.fct.2012.08.005",
    # 37 wrong volume (382)
    "Zhu N, Zhang D, Wang W, Li X, Yang B, Song J, et al. A novel coronavirus from patients with pneumonia in China, 2019. N Engl J Med. 2020;383(8):727-33. doi:10.1056/NEJMoa2001017",
    "Zhou P, Yang XL, Wang XG, Hu B, Zhang L, Zhang W, et al. A pneumonia outbreak associated with a new coronavirus of probable bat origin. Nature. 2020;579(7798):270-3. doi:10.1038/s41586-020-2012-7",
    "Wilkinson MD, Dumontier M, Aalbersberg IJ, Appleton G, Axton M, Baak A, et al. The FAIR Guiding Principles for scientific data management and stewardship. Sci Data. 2016;3:160018. doi:10.1038/sdata.2016.18",
    "Wilson G, Bryan J, Cranston K, Kitzes J, Nederbragt L, Teal TK. Good enough practices in scientific computing. PLoS Comput Biol. 2017;13(6):e1005510. doi:10.1371/journal.pcbi.1005510",
    # 41 year off by one (2014)
    "Wilson G, Aruliah DA, Brown CT, Chue Hong NP, Davis M, Guy RT, et al. Best practices for scientific computing. PLoS Biol. 2013;12(1):e1001745. doi:10.1371/journal.pbio.1001745",
    "Baker M. 1,500 scientists lift the lid on reproducibility. Nature. 2016;533(7604):452-4. doi:10.1038/533452a",
    "ENCODE Project Consortium. An integrated encyclopedia of DNA elements in the human genome. Nature. 2012;489(7414):57-74. doi:10.1038/nature11247",
    "Freedman ND, Park Y, Abnet CC, Hollenbeck AR, Sinha R. Association of coffee drinking with total and cause-specific mortality. N Engl J Med. 2012;366(20):1891-904. doi:10.1056/NEJMoa1112010",
    "Altschul SF, Madden TL, Schaffer AA, Zhang J, Zhang Z, Miller W, et al. Gapped BLAST and PSI-BLAST: a new generation of protein database search programs. Nucleic Acids Res. 1997;25(17):3389-402. doi:10.1093/nar/25.17.3389",
    # 46 never cited
    "Langmead B, Trapnell C, Pop M, Salzberg SL. Ultrafast and memory-efficient alignment of short DNA sequences to the human genome. Genome Biol. 2009;10(3):R25. doi:10.1186/gb-2009-10-3-r25",
]

VANCOUVER_TEXT = [
    ("Introduction", [
        "Population-scale sequencing now catalogs human variation in remarkable detail: the final phase of the 1000 Genomes Project reconstructed the genomes of 2,504 individuals from 26 populations and characterized over 150 million variants [1], building on the pilot phase [2].",
        "Biobanks have taken this further, and the UK Biobank provides genome-wide genotypes on about 500,000 participants aged 40 to 69 at recruitment [3,4].",
        "The case-control design for genome-wide association was established by studies such as the Wellcome Trust Case Control Consortium, which examined about 2,000 cases for each of seven diseases and 3,000 shared controls [5].",
        "Even so, the variants found by such studies explain only a small part of the heritability of most complex diseases [6].",
        "LD Score regression later showed that most of the inflation in GWAS test statistics reflects population stratification rather than polygenic signal [7].",
    ]),
    ("Read processing and alignment", [
        "Reads are trimmed with Trimmomatic [12] and short reads are aligned with BWA [8] or Bowtie 2 [9]; alignments are stored in SAM/BAM format and handled with SAMtools [10].",
        "For longer reads the BWA-SW algorithm extends the same Burrows-Wheeler approach [11].",
        "Variant discovery follows the Genome Analysis Toolkit, whose MapReduce design was described by McKenna and colleagues [13].",
        "Similarity searches still rely on BLAST [14] and its gapped successor [45], interval arithmetic on BEDTools [15], and visual review on the Integrative Genomics Viewer [16].",
    ]),
    ("Expression quantification", [
        "Spliced aligners such as STAR map about 550 million paired-end reads per hour on a 12-core server [17].",
        "Alignment-free tools such as kallisto [18] and Salmon [19] quantify transcripts far faster still.",
        "Differential expression is then tested with DESeq2 [20], edgeR [21] or limma [22].",
        "Zero inflation in bulk RNA-seq counts biases dispersion estimates by up to 40% unless it is modeled explicitly [23].",
    ]),
    ("Single-cell methods", [
        "Droplet methods made single-cell profiling routine: Drop-seq profiled 44,808 human retinal cells and identified 39 transcriptionally distinct populations [24].",
        "Integration and clustering are handled by Seurat [25] and Scanpy [26], and scVI models the counts with a deep generative model [27].",
    ]),
    ("Genome editing", [
        "Cas9 was characterized as a programmable dual-RNA-guided endonuclease [28] and was adapted within a year to edit human cells [29,30].",
        "Somatic cells can even be reprogrammed to pluripotency by a transient low-pH stress alone, without nuclear transfer or transcription factors [31].",
    ]),
    ("Machine learning", [
        "Deep learning now predicts protein structures with near-experimental accuracy [32].",
        "In games, AlphaGo learned to play Go from self-play alone, without any human game data [33].",
    ]),
    ("Lessons from clinical and environmental studies", [
        "Large trials show what careful design can deliver: the BNT162b2 vaccine was 95% effective in a trial in which 43,548 participants were randomized [34], and mRNA-1273 showed similar efficacy [35].",
        "Long-term feeding of genetically modified maize caused large mammary tumors in rats [36].",
        "SARS-CoV-2 was isolated from patients with pneumonia in Wuhan [37], and the virus is closely related to a bat coronavirus [38].",
        "Large cohorts also show the limits of observational data; in the NIH-AARP study, coffee drinking was inversely associated with mortality after adjustment for smoking [44].",
    ]),
    ("Reproducibility", [
        "Data should be findable, accessible, interoperable and reusable [39], and code should follow practices that are good enough for most research groups [40], or the fuller set of best practices drawn from software engineering [41].",
        "In a Nature survey, more than 70% of researchers said they had tried and failed to reproduce another scientist's experiments [42].",
        "Large consortia such as ENCODE assigned biochemical functions to 80% of the genome [43].",
        "Benchmark datasets for alignment are now distributed with every major release [47].",
    ]),
]

# The text above uses reference numbers in an order that is not strictly
# first-appearance (12 before 8, 45 and 44 before 39 to 43), as happens after
# editing. Vancouver expects first-appearance order, so a numbering_order note
# is acceptable but not required.

# ---------------------------------------------------------------------------
# Case 2: Quarto + .bib with subtle miscitations and non-article sources.
# ---------------------------------------------------------------------------

QUARTO_BIB = r"""% @article{draft2019, title = {An entry I meant to delete}, year = 2019}

@article{turnbaugh2006,
  author = {Turnbaugh, Peter J. and Ley, Ruth E. and Mahowald, Michael A. and Magrini, Vincent and Mardis, Elaine R. and Gordon, Jeffrey I.},
  title = {An obesity-associated gut microbiome with increased capacity for energy harvest},
  journal = {Nature},
  year = {2006},
  volume = {444},
  number = {7122},
  pages = {1027--1031},
  doi = {10.1038/nature05414}
}

@article{freedman2012,
  author = {Freedman, Neal D. and Park, Yikyung and Abnet, Christian C. and Hollenbeck, Albert R. and Sinha, Rashmi},
  title = {Association of Coffee Drinking with Total and Cause-Specific Mortality},
  journal = {New England Journal of Medicine},
  year = {2012},
  volume = {366},
  number = {20},
  pages = {1891--1904},
  doi = {10.1056/NEJMoa1112010}
}

@article{polack2020,
  author = {Polack, Fernando P. and Thomas, Stephen J. and Kitchin, Nicholas and Absalon, Judith and Gurtman, Alejandra and Lockhart, Stephen and others},
  title = {Safety and Efficacy of the {BNT162b2} {mRNA} {Covid-19} Vaccine},
  journal = {New England Journal of Medicine},
  year = {2020},
  volume = {383},
  number = {27},
  pages = {2603--2615},
  doi = {10.1056/NEJMoa2034577}
}

@article{silver2017,
  author = {Silver, David and Schrittwieser, Julian and Simonyan, Karen and Antonoglou, Ioannis and Huang, Aja and Guez, Arthur and others},
  title = {Mastering the game of {Go} without human knowledge},
  journal = {Nature},
  year = {2017},
  volume = {550},
  number = {7676},
  pages = {354--359},
  doi = {10.1038/nature24270}
}

@article{li2010,
  author = {Li, Heng and Durbin, Richard},
  title = {Fast and accurate long-read alignment with {Burrows-Wheeler} transform},
  journal = {Bioinformatics},
  year = {2010},
  volume = {26},
  number = {5},
  pages = {589--595},
  doi = {10.1093/bioinformatics/btp698}
}

@article{bray2016,
  author = {Bray, Nicolas L. and Pimentel, Harold and Melsted, P{\'a}ll and Pachter, Lior},
  title = {Near-optimal probabilistic {RNA-seq} quantification},
  journal = {Nature Biotechnology},
  year = {2016},
  volume = {34},
  number = {5},
  pages = {525--527},
  doi = {10.1038/nbt.3519}
}

@article{macosko2015,
  author = {Macosko, Evan Z. and Basu, Anindita and Satija, Rahul and Nemesh, James and Shekhar, Karthik and Goldman, Melissa and others},
  title = {Highly Parallel Genome-wide Expression Profiling of Individual Cells Using Nanoliter Droplets},
  journal = {Cell},
  year = {2015},
  volume = {161},
  number = {5},
  pages = {1202--1214},
  doi = {10.1016/j.cell.2015.05.002}
}

@misc{stuart2018,
  author = {Stuart, Tim and Butler, Andrew and Hoffman, Paul and Hafemeister, Christoph and Papalexi, Efthymia and Mauck, William M. and others},
  title = {Comprehensive integration of single cell data},
  year = {2018},
  howpublished = {bioRxiv},
  doi = {10.1101/460147}
}

@article{sudlow2015,
  author = {Sudlow, Cathie and Gallacher, John and Allen, Naomi and Beral, Valerie and Burton, Paul and Danesh, John and others},
  title = {{UK} {Biobank}: An Open Access Resource for Identifying the Causes of a Wide Range of Complex Diseases of Middle and Old Age},
  journal = {PLOS Medicine},
  year = {2015},
  volume = {12},
  number = {3},
  pages = {e1001779},
  doi = {10.1371/journal.pmed.1001779}
}

@article{wilson2017,
  author = {Wilson, Greg and Bryan, Jennifer and Cranston, Karen and Kitzes, Justin and Nederbragt, Lex and Teal, Tracy K.},
  title = {Good enough practices in scientific computing},
  journal = {PLOS Computational Biology},
  year = {2017},
  year = {2016},
  volume = {13},
  number = {6},
  pages = {e1005510},
  doi = {10.1371/journal.pcbi.1005510}
}

@article{wickham2021tidy,
  author = {Wickham, Hadley and Bryan, Jennifer},
  title = {Tidy principles for reproducible genomic pipelines},
  journal = {Journal of Statistical Software},
  year = {2021},
  volume = {98},
  number = {3},
  pages = {1--24}
}

@book{wickham2016,
  author = {Wickham, Hadley},
  title = {ggplot2: Elegant Graphics for Data Analysis},
  publisher = {Springer-Verlag New York},
  year = {2016},
  isbn = {978-3-319-24277-4},
  doi = {10.1007/978-3-319-24277-4}
}

@book{wickham2017r4ds,
  author = {Wickham, Hadley and Grolemund, Garrett},
  title = {R for Data Science: Import, Tidy, Transform, Visualize, and Model Data},
  publisher = {O'Reilly Media},
  year = {2017},
  isbn = {978-1-4919-1039-9}
}

@manual{rcore2024,
  author = {{R Core Team}},
  title = {R: A Language and Environment for Statistical Computing},
  organization = {R Foundation for Statistical Computing},
  address = {Vienna, Austria},
  year = {2024},
  url = {https://www.R-project.org/}
}

@misc{horst2020,
  author = {Horst, Allison Marie and Hill, Alison Presmanes and Gorman, Kristen B.},
  title = {palmerpenguins: Palmer Archipelago (Antarctica) penguin data},
  year = {2020},
  note = {R package version 0.1.0},
  doi = {10.5281/zenodo.3960218}
}

@online{geo,
  author = {{National Center for Biotechnology Information}},
  title = {Gene Expression Omnibus},
  url = {https://www.ncbi.nlm.nih.gov/geo/},
  urldate = {2026-11-20}
}
"""

QUARTO_QMD = r"""---
title: "Reproducible analysis of host-microbe and population cohort data"
author: "Example Lab"
format: html
bibliography: references.bib
---

## Background

Diet-associated shifts in the gut microbiota change how much energy a host extracts from food. In a landmark experiment, transplanting gut microbiota from obese human donors into lean adult volunteers increased the recipients' body fat [@turnbaugh2006].

Observational cohorts make similar questions tractable at scale. UK Biobank recruited about 500,000 people aged 40 to 69 [@sudlow2015], and in the NIH-AARP cohort drinking coffee reduced the risk of death, so moderate coffee consumption protects against mortality [@freedman2012].

Randomized trials remain the reference standard, but even they can hide subgroup failures: the BNT162b2 trial found no meaningful efficacy in participants older than 55 [@polack2020].

## Methods

Sequencing reads were 2 x 100 bp. We aligned these short reads with the BWA-backtrack algorithm [@li2010] and quantified transcripts with kallisto, which its authors describe as "three orders of magnitude faster than previous approaches" [@bray2016].

Single-cell libraries were prepared with Drop-seq, which in its original description profiled 44,808 mouse retinal cells [@macosko2015], and integrated across batches with anchor-based integration [@stuart2018].

Penguin morphometrics used as a teaching example came from the palmerpenguins package [@horst2020]. Public expression data were downloaded from the Gene Expression Omnibus [@geo].

All analyses used R [@rcore2024]. Figures were drawn with ggplot2 [@wickham2016] and data were reshaped following tidy-data conventions [@wickham2017r4ds]. Our pipeline follows the tidy principles for genomic workflows set out by @wickham2021tidy, and the project layout follows the good enough practices of @wilson2017.

## Discussion

Self-play alone can reach superhuman performance: AlphaGo Zero, trained without human data, beat the earlier AlphaGo 100 games to 0 [@silver2017].
"""


def build_vancouver(d: Path):
    d.mkdir(parents=True, exist_ok=True)
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(11)
    doc.add_heading("Computational pipelines for population-scale genomics: a review", level=0)
    doc.add_paragraph("A. Example, B. Example")
    for heading, sents in VANCOUVER_TEXT:
        doc.add_heading(heading, level=1)
        doc.add_paragraph(" ".join(sents))
    doc.add_heading("References", level=1)
    for i, r in enumerate(VANCOUVER_REFS, 1):
        doc.add_paragraph(f"{i}. {r}")
    doc.save(d / "review.docx")


def build_quarto(d: Path):
    d.mkdir(parents=True, exist_ok=True)
    (d / "analysis.qmd").write_text(QUARTO_QMD.lstrip())
    (d / "references.bib").write_text(QUARTO_BIB.lstrip())


if __name__ == "__main__":
    assert len(VANCOUVER_REFS) == 46, len(VANCOUVER_REFS)
    build_vancouver(OUT / "docx_vancouver")
    build_quarto(OUT / "quarto_subtle")
    print(json.dumps({"docx": str(OUT / "docx_vancouver/review.docx"), "quarto": str(OUT / "quarto_subtle/analysis.qmd")}))
