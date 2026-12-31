from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.shared import Inches, Pt, RGBColor as DocxRGB
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.util import Inches as PptInches, Pt as PptPt

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
DOCS.mkdir(exist_ok=True)
STUDENTS = "Qurbonova Muslimaxon (MDS 1005)  |  Ashurboyeva Matluba (MDS 1042)"


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def set_cell_text(cell, text, bold=False, color=None, size=9):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(text)
    r.bold = bold
    r.font.size = Pt(size)
    if color:
        r.font.color.rgb = DocxRGB(*color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def setup_doc(doc, small=False):
    sec = doc.sections[0]
    sec.top_margin = Inches(0.52 if small else 0.72)
    sec.bottom_margin = Inches(0.52 if small else 0.68)
    sec.left_margin = Inches(0.62 if small else 0.78)
    sec.right_margin = Inches(0.62 if small else 0.78)
    styles = doc.styles
    styles["Normal"].font.name = "Aptos"
    styles["Normal"].font.size = Pt(9 if small else 10)
    styles["Normal"].paragraph_format.space_after = Pt(4 if small else 6)
    styles["Normal"].paragraph_format.line_spacing = 1.02 if small else 1.08
    for name, size in [("Title", 22), ("Heading 1", 15), ("Heading 2", 11)]:
        styles[name].font.name = "Aptos Display"
        styles[name].font.size = Pt(size if not small else (20 if name == "Title" else 13 if name == "Heading 1" else 10))
        styles[name].font.bold = True
        styles[name].font.color.rgb = DocxRGB(25, 64, 102)
    header = sec.header.paragraphs[0]
    header.text = "HPPC 2026  |  COURSE PROJECT 6"
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    header.runs[0].font.size = Pt(8)
    header.runs[0].font.color.rgb = DocxRGB(100, 116, 139)
    footer = sec.footer.paragraphs[0]
    footer.text = "What Does Science Write About? - Text Analytics"
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.runs[0].font.size = Pt(8)
    footer.runs[0].font.color.rgb = DocxRGB(100, 116, 139)


def add_bullet(doc, text, level=0):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    p.paragraph_format.space_after = Pt(2)
    p.add_run(text)
    return p


def build_proposal():
    doc = Document()
    setup_doc(doc, small=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(1)
    r = p.add_run("PROJECT PROPOSAL")
    r.bold = True
    r.font.size = Pt(18)
    r.font.color.rgb = DocxRGB(25, 64, 102)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run("What Does Science Write About? Text Analytics")
    r.bold = True
    r.font.size = Pt(12)
    p = doc.add_paragraph(STUDENTS)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(7)
    p.runs[0].font.size = Pt(9)

    doc.add_heading("Problem and research questions", level=2)
    doc.add_paragraph(
        "arXiv contains metadata and abstracts for a large collection of scientific papers. We will examine how frequently used words and adjacent two-word phrases vary across primary subject categories and years. The questions are: (1) Which words and phrases are most frequent in each subject? (2) Which terms have increased most in normalized frequency in recent years? (3) How does runtime change when the counting workload is distributed across multiprocessing workers and MPI ranks?"
    )
    doc.add_heading("Data", level=2)
    doc.add_paragraph(
        "We will use the arXiv metadata snapshot from Cornell University's arXiv dataset on Kaggle. The newline-delimited JSON records contain fields including id, abstract, categories, versions and update_date. We will analyse abstracts, not download article PDFs. Each paper will be assigned to its first listed category; the first version creation date will determine the year, with update_date as a fallback."
    )
    doc.add_heading("Method and evaluation plan", level=2)
    doc.add_paragraph(
        "A serial Python implementation will provide the baseline. Multiprocessing and MPI versions will split the JSONL file into non-overlapping byte ranges, count words and adjacent bigrams locally, then merge local counters. We will compare the parallel counters with the serial output. A bounded sample of abstracts will be used for TF-IDF. Strong scaling will keep the record count fixed while increasing workers; weak scaling will increase records in proportion to workers. Both studies will be run on the laptop and Google Colab or Kaggle, with repeated timings written by the benchmark program to CSV."
    )
    doc.add_heading("Work division", level=2)
    table = doc.add_table(rows=1, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for cell, value in zip(table.rows[0].cells, ["Student", "Responsibility"]):
        set_cell_text(cell, value, True, (255, 255, 255), 8)
        shade(cell, "194066")
    rows = [
        ("Qurbonova Muslimaxon (MDS 1005)", "Dataset acquisition and validation; serial baseline; tokenization and word/phrase analysis; interpretation; introduction and data/method sections."),
        ("Ashurboyeva Matluba (MDS 1042)", "Multiprocessing and MPI versions; correctness comparison; performance benchmarks and CSV measurements; Colab runs; GitHub repository, environment and automatic test."),
        ("Both students", "Review the same results; prepare the slides; practise individual defence questions; verify that reported numbers match CSV evidence."),
    ]
    for who, task in rows:
        cells = table.add_row().cells
        set_cell_text(cells[0], who, True, size=8)
        set_cell_text(cells[1], task, size=8)
    doc.add_heading("Expected deliverables", level=2)
    doc.add_paragraph(
        "Correctness-checked word, phrase, TF-IDF and year-trend CSV outputs; strong- and weak-scaling CSVs from two platforms; a GitHub repository with environment instructions, Dockerfile and automatic tests; and a presentation of no more than eight slides. Performance results and scientific conclusions will be reported only after the actual arXiv snapshot has been processed."
    )
    path = DOCS / "Project_Proposal.docx"
    doc.save(path)
    return path


def build_report_template():
    doc = Document()
    setup_doc(doc)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(72)
    r = p.add_run("HPPC 2026 COURSE PROJECT")
    r.bold = True
    r.font.size = Pt(13)
    r.font.color.rgb = DocxRGB(75, 85, 99)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(22)
    r = p.add_run("What Does Science Write About?\nText Analytics")
    r.bold = True
    r.font.size = Pt(26)
    r.font.color.rgb = DocxRGB(25, 64, 102)
    p = doc.add_paragraph("Serial, Multiprocessing and MPI MapReduce Analysis of arXiv Abstracts")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].font.size = Pt(12)
    p.paragraph_format.space_before = Pt(10)
    p = doc.add_paragraph("\nGroup members\n" + STUDENTS)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].font.size = Pt(10)
    p = doc.add_paragraph("\nCourse: HPPC 2026\nInstructor: Dr. Shahbozbek Abdunabiev\nSubmission date: [INSERT DATE]")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].font.size = Pt(10)
    p = doc.add_paragraph("\nDRAFT STATUS: This report contains the project design and methods. Replace every bracketed result field after running the real arXiv dataset on both platforms. Do not submit placeholder values as measurements.")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for rr in p.runs:
        rr.bold = True
        rr.font.color.rgb = DocxRGB(160, 70, 30)
        rr.font.size = Pt(9)
    doc.add_page_break()

    doc.add_heading("Abstract", level=1)
    doc.add_paragraph(
        "This project applies text analytics and parallel computing to the arXiv metadata snapshot. The analysis counts words and adjacent two-word phrases by primary subject category and year, estimates category-specific TF-IDF terms from a bounded abstract sample, and compares normalized term frequencies across recent time windows. A serial implementation is used as the reference baseline and is compared with Python multiprocessing and MPI implementations. The parallel programs use a MapReduce pattern: workers count locally over independent byte ranges and merge their partial counters. The final empirical findings must be inserted after the full metadata file and scaling experiments have been executed."
    )

    doc.add_heading("1. Introduction", level=1)
    doc.add_paragraph(
        "Scientific abstracts provide a compact description of research questions, methods and results. Aggregating vocabulary over many abstracts can show which terms are common within a field and how terminology changes over time. The size of the arXiv metadata snapshot also creates a useful high-performance computing problem: the same text-counting task can be implemented serially and distributed across multiple processes."
    )
    doc.add_heading("1.1 Research questions", level=2)
    for t in [
        "Which words and adjacent two-word phrases occur most often in each primary arXiv subject category?",
        "Which terms show the largest increase in normalized frequency between the preceding and latest three available years?",
        "How do multiprocessing and MPI runtime, speedup and efficiency change with worker count?",
        "Do the parallel outputs match the serial reference counts?",
    ]:
        add_bullet(doc, t)

    doc.add_heading("2. Dataset and preparation", level=1)
    doc.add_paragraph(
        "The selected source is Cornell University's arXiv metadata snapshot on Kaggle. The project uses the newline-delimited JSON metadata file rather than full-text PDFs. Relevant metadata fields include id, title, abstract, categories, versions and update_date. The source dataset is updated periodically; the team should record the exact download date and file size when it performs the final experiment."
    )
    table = doc.add_table(rows=1, cols=2)
    table.style = "Light Shading Accent 1"
    for cell, value in zip(table.rows[0].cells, ["Field", "Use in this project"]):
        set_cell_text(cell, value, True, (255, 255, 255), 9)
        shade(cell, "194066")
    for left, right in [
        ("abstract", "Text analysed for word and adjacent bigram counts and TF-IDF."),
        ("categories", "First listed category used as the paper's primary subject."),
        ("versions[0].created", "Submission year from the first version when parseable."),
        ("update_date", "Fallback year when a first-version creation date is unavailable."),
        ("id", "Record identifier and stable metadata key."),
    ]:
        cells = table.add_row().cells
        set_cell_text(cells[0], left, True, size=9)
        set_cell_text(cells[1], right, size=9)

    doc.add_heading("2.1 Data cleaning", level=2)
    doc.add_paragraph(
        "Each JSONL line is parsed independently. Records without a usable abstract or without any retained tokens are skipped. Text is lowercased, tokenized with a regular expression, and filtered using a documented English and generic academic stop-word list. Adjacent bigrams are formed after stop-word removal. Only the first category listed in categories is used for the primary-category comparison. The full raw snapshot is kept outside the GitHub repository because of its size."
    )

    doc.add_heading("3. Methods", level=1)
    doc.add_heading("3.1 Serial baseline", level=2)
    doc.add_paragraph(
        "The serial implementation scans the JSONL file from beginning to end. For each usable abstract it increments counters for (category, word), (category, bigram), and (year, word), as well as document and token totals. It serves as the reference result and provides the serial runtime for strong-scaling speedup."
    )
    doc.add_heading("3.2 Multiprocessing", level=2)
    doc.add_paragraph(
        "The file is divided into contiguous byte ranges of approximately equal size. Each child process seeks to its assigned range, discards a partial first line when necessary, and reads complete JSONL records until the end of its range. Every process builds local counters. The parent process merges the returned counters."
    )
    doc.add_heading("3.3 MPI", level=2)
    doc.add_paragraph(
        "The MPI implementation uses mpi4py. Each rank receives a non-overlapping byte range and performs the same local mapping operation. Local partial counters are gathered to rank zero, where they are merged into the global result. This follows the MapReduce structure described in the course topic: map in chunks, then reduce by merging dictionaries."
    )
    doc.add_heading("3.4 Text analysis outputs", level=2)
    for t in [
        "Word and bigram frequencies by primary subject category and by year.",
        "Word frequencies and document/token totals by year.",
        "Mean TF-IDF terms by subject category using a bounded reservoir sample of at most 4,000 abstracts by default.",
        "Terms with the largest change in token frequency per million filtered tokens between the latest three available years and the previous three available years. Terms with fewer than eight occurrences across both windows are excluded.",
    ]:
        add_bullet(doc, t)

    doc.add_heading("4. Correctness and validation", level=1)
    doc.add_paragraph(
        "Correctness is checked by comparing the serial and parallel word, bigram, year and document counters. The repository includes unit tests on a small synthetic JSONL fixture and a CSV comparison script for real-data output directories. The fixture validates program behaviour only; it is not part of the arXiv research corpus and must not be used to support scientific conclusions."
    )
    doc.add_paragraph("Correctness status on the real metadata file: [INSERT PASS/FAIL AND COMMAND].")
    doc.add_paragraph("Number of usable papers processed: [INSERT FROM run_metadata.json].")

    doc.add_heading("5. Experimental design", level=1)
    doc.add_paragraph(
        "Experiments are performed on two platforms: the student laptop and Google Colab or Kaggle. The same metadata snapshot and comparable worker counts should be used wherever practical. Each configuration is repeated three times by default. The benchmark creates deterministic first-N subsets before timing; subset preparation is excluded from the measured time. Measured time includes JSON parsing, tokenization, local counting and counter merging, but excludes CSV writing and TF-IDF post-processing."
    )
    doc.add_heading("5.1 Strong scaling", level=2)
    doc.add_paragraph(
        "Strong scaling keeps the input record count fixed and increases worker count. Speedup is T_serial / T_parallel. Parallel efficiency is speedup / number_of_workers. Insert the measured record count and platform-specific median timings below."
    )
    table = doc.add_table(rows=1, cols=5)
    table.style = "Light Shading Accent 1"
    for c, v in zip(table.rows[0].cells, ["Platform", "Method", "Workers", "Median seconds", "Speedup"]):
        set_cell_text(c, v, True, (255, 255, 255), 8); shade(c, "194066")
    for _ in range(5):
        cells = table.add_row().cells
        for c in cells: set_cell_text(c, "[ADD FROM strong_scaling.csv]", size=8)

    doc.add_heading("5.2 Weak scaling", level=2)
    doc.add_paragraph(
        "Weak scaling increases the record count in proportion to the number of workers so that records per worker remain approximately constant. Ideal weak scaling would keep runtime approximately constant, although process startup, communication, memory and I/O can change the observed runtime. Insert medians and the actual record count per worker from weak_scaling.csv."
    )
    table = doc.add_table(rows=1, cols=5)
    table.style = "Light Shading Accent 1"
    for c, v in zip(table.rows[0].cells, ["Platform", "Method", "Workers", "Records", "Median seconds"]):
        set_cell_text(c, v, True, (255, 255, 255), 8); shade(c, "194066")
    for _ in range(5):
        cells = table.add_row().cells
        for c in cells: set_cell_text(c, "[ADD FROM weak_scaling.csv]", size=8)

    doc.add_heading("6. Results and interpretation", level=1)
    doc.add_paragraph("Replace the fields below after running the full dataset. Use actual CSV output rows and avoid general claims that are not supported by the data.")
    for t in [
        "Most frequent terms by subject: [INSERT TOP TERMS AND COUNTS FROM word_counts_by_field.csv].",
        "Most frequent phrases: [INSERT TOP PHRASES FROM phrase_counts_by_field.csv].",
        "TF-IDF differences between subjects: [INSERT SELECTED TERMS FROM tfidf_by_field.csv].",
        "Terms with the largest normalized frequency increase: [INSERT TERMS AND BOTH WINDOWS FROM fastest_growing_terms.csv].",
        "Performance finding: [COMPARE SERIAL, MULTIPROCESSING AND MPI MEDIANS ON BOTH PLATFORMS].",
    ]:
        add_bullet(doc, t)

    doc.add_heading("7. Discussion and limitations", level=1)
    doc.add_paragraph(
        "Observed speedup may be limited by process startup, JSON parsing, memory allocation, file I/O and the cost of merging counters. A small input may be faster serially because parallel overhead dominates. The text analysis is limited to abstracts and a primary-category assignment; papers with multiple categories are not counted in every category. The TF-IDF result is based on a bounded sample rather than the entire corpus. The normalized growth measure is descriptive and can be affected by changes in category composition, vocabulary and the years represented in the snapshot. Frequency growth is not evidence of causality or of a topic's scientific value."
    )
    doc.add_paragraph("Measured limitations for the actual runs: [ADD YOUR OWN OBSERVATIONS].")

    doc.add_heading("8. Team responsibilities", level=1)
    doc.add_paragraph("Qurbonova Muslimaxon (MDS 1005): data acquisition and validation, serial baseline, tokenization and word/phrase analysis, interpretation, introduction and data/method sections.")
    doc.add_paragraph("Ashurboyeva Matluba (MDS 1042): multiprocessing and MPI versions, correctness comparison, benchmarking and CSV measurements, Colab runs, repository and environment setup.")
    doc.add_paragraph("Both students: review results, prepare slides, practise individual defence, and understand the complete pipeline.")

    doc.add_heading("9. Conclusion", level=1)
    doc.add_paragraph("[WRITE THIS SECTION AFTER THE REAL DATA AND TWO-PLATFORM SCALING EXPERIMENTS. Summarise the main supported text-analysis findings, whether parallel outputs matched the serial baseline, and what the measurements show about scaling.]")

    doc.add_heading("References", level=1)
    for ref in [
        "Cornell University. arXiv Dataset. Kaggle. https://www.kaggle.com/datasets/Cornell-University/arxiv",
        "arXiv. Bulk Data Access. https://info.arxiv.org/help/bulk_data.html",
        "MPI for Python (mpi4py). Installation documentation. https://mpi4py.github.io/mpi4py/stable/html/install.html",
        "scikit-learn. TfidfVectorizer documentation. https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html",
    ]:
        add_bullet(doc, ref)

    path = DOCS / "Project_Report_Draft.docx"
    doc.save(path)
    return path


# PowerPoint utilities
SLIDE_W = 13.333
SLIDE_H = 7.5
NAVY = RGBColor(25, 64, 102)
BLUE = RGBColor(55, 113, 170)
PALE = RGBColor(238, 244, 250)
INK = RGBColor(35, 45, 55)
MUTED = RGBColor(95, 108, 120)
WHITE = RGBColor(255, 255, 255)
ACCENT = RGBColor(218, 232, 245)


def add_text(slide, x, y, w, h, text, size=18, bold=False, color=INK, align=PP_ALIGN.LEFT, font="Aptos"):
    box = slide.shapes.add_textbox(PptInches(x), PptInches(y), PptInches(w), PptInches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = PptInches(0.06); tf.margin_right = PptInches(0.06)
    tf.margin_top = PptInches(0.03); tf.margin_bottom = PptInches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run(); r.text = text
    r.font.name = font; r.font.size = PptPt(size); r.font.bold = bold; r.font.color.rgb = color
    return box


def add_card(slide, x, y, w, h, title, body, fill=PALE, title_size=19, body_size=14):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, PptInches(x), PptInches(y), PptInches(w), PptInches(h))
    shape.fill.solid(); shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = ACCENT; shape.line.width = PptPt(1)
    tf = shape.text_frame; tf.clear(); tf.word_wrap = True
    tf.margin_left = PptInches(0.18); tf.margin_right = PptInches(0.16)
    tf.margin_top = PptInches(0.14); tf.margin_bottom = PptInches(0.10)
    p = tf.paragraphs[0]
    r = p.add_run(); r.text = title; r.font.name = "Aptos Display"; r.font.size = PptPt(title_size); r.font.bold = True; r.font.color.rgb = NAVY
    p2 = tf.add_paragraph(); p2.space_before = PptPt(8)
    r2 = p2.add_run(); r2.text = body; r2.font.name = "Aptos"; r2.font.size = PptPt(body_size); r2.font.color.rgb = INK
    return shape


def add_bullets(slide, x, y, w, h, items, size=18, color=INK):
    box = slide.shapes.add_textbox(PptInches(x), PptInches(y), PptInches(w), PptInches(h))
    tf = box.text_frame; tf.clear(); tf.word_wrap = True
    tf.margin_left = PptInches(0.08); tf.margin_right = PptInches(0.08)
    for i, text in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = text; p.level = 0; p.font.name = "Aptos"; p.font.size = PptPt(size); p.font.color.rgb = color
        p.space_after = PptPt(12)
        p._pPr.insert(0, OxmlElement("a:buChar"))
        p._pPr[0].set("char", "•")
    return box


def add_slide_base(prs, title, number, subtitle=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background.fill; bg.solid(); bg.fore_color.rgb = RGBColor(250, 252, 254)
    # top rule
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, PptInches(SLIDE_W), PptInches(0.12))
    line.fill.solid(); line.fill.fore_color.rgb = NAVY; line.line.fill.background()
    add_text(slide, 0.55, 0.32, 12.2, 0.5, title, 27, True, NAVY)
    if subtitle:
        add_text(slide, 0.58, 0.85, 12, 0.34, subtitle, 12, False, MUTED)
    add_text(slide, 0.58, 7.12, 11.8, 0.2, "HPPC 2026  |  Text Analytics  |  " + STUDENTS, 8, False, MUTED)
    add_text(slide, 12.35, 7.08, 0.45, 0.22, str(number), 9, True, MUTED, PP_ALIGN.RIGHT)
    return slide


def build_slides():
    prs = Presentation()
    prs.slide_width = PptInches(SLIDE_W); prs.slide_height = PptInches(SLIDE_H)

    # Slide 1
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid(); s.background.fill.fore_color.rgb = RGBColor(248, 251, 254)
    side = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, PptInches(0.32), PptInches(SLIDE_H))
    side.fill.solid(); side.fill.fore_color.rgb = NAVY; side.line.fill.background()
    add_text(s, 0.95, 1.0, 10.8, 0.35, "HPPC 2026  |  COURSE PROJECT TOPIC 6", 15, True, BLUE)
    add_text(s, 0.95, 1.75, 11.3, 1.5, "What Does Science\nWrite About?", 34, True, NAVY)
    add_text(s, 0.97, 3.48, 10.5, 0.6, "Text Analytics with MapReduce", 22, False, INK)
    add_card(s, 0.95, 4.52, 7.5, 1.25, "Group", "Qurbonova Muslimaxon  |  MDS 1005\nAshurboyeva Matluba  |  MDS 1042", fill=PALE, title_size=15, body_size=15)
    add_text(s, 0.98, 6.85, 11.4, 0.28, "Serial Python  •  Multiprocessing  •  MPI", 12, False, MUTED)
    add_text(s, 12.35, 7.08, 0.45, 0.22, "1", 9, True, MUTED, PP_ALIGN.RIGHT)

    # Slide 2
    s = add_slide_base(prs, "Problem and research questions", 2, "Large scientific corpora make vocabulary analysis both a text-mining and an HPC task.")
    add_card(s, 0.7, 1.55, 3.75, 3.8, "Research problem", "Scientific abstracts contain concise descriptions of methods, topics and findings. Aggregating vocabulary across fields and years can reveal patterns and terminology changes.")
    add_card(s, 4.78, 1.55, 3.75, 3.8, "RQ1 - What is common?", "Which words and adjacent two-word phrases occur most often in each primary arXiv subject category?")
    add_card(s, 8.85, 1.55, 3.75, 3.8, "RQ2 and RQ3", "Which terms increase most in normalized frequency? How do multiprocessing and MPI runtime change with worker count?")
    add_text(s, 0.82, 5.75, 11.5, 0.58, "Core idea: compare scientific language patterns and measure the cost of distributing the same counting workload.", 17, True, NAVY)

    # Slide 3
    s = add_slide_base(prs, "Dataset and scope", 3, "Source: Cornell University arXiv metadata snapshot (Kaggle).")
    add_card(s, 0.75, 1.55, 5.5, 4.35, "Input", "Newline-delimited JSON\nOne metadata record per paper\n\nFields used:\n• id\n• abstract\n• categories\n• versions[0].created\n• update_date", fill=PALE, title_size=20, body_size=16)
    add_card(s, 6.65, 1.55, 5.85, 2.0, "Preparation", "Parse records independently; use the first listed category; assign year from first-version creation date, with update_date fallback.", fill=ACCENT, title_size=18, body_size=15)
    add_card(s, 6.65, 3.85, 5.85, 2.05, "Scope and limitations", "Abstracts only (not full papers). One primary category per paper. TF-IDF uses a bounded sample to control memory.", fill=PALE, title_size=18, body_size=15)
    add_text(s, 0.85, 6.23, 11.5, 0.35, "The full Kaggle snapshot is stored locally and is not committed to GitHub.", 13, True, NAVY)

    # Slide 4 - required flowchart
    s = add_slide_base(prs, "Project pipeline", 4, "Flowchart: the same mapping operation is used by the serial, multiprocessing and MPI paths.")
    boxes = [
        (0.55, 2.0, 1.75, 1.05, "arXiv JSONL", "Metadata file"),
        (2.65, 2.0, 1.75, 1.05, "Read ranges", "Safe line boundaries"),
        (4.75, 2.0, 1.75, 1.05, "Tokenize", "Clean abstracts"),
        (6.85, 2.0, 1.75, 1.05, "Map", "Local counters"),
        (8.95, 2.0, 1.75, 1.05, "Reduce", "Merge dictionaries"),
        (11.0, 2.0, 1.75, 1.05, "Outputs", "CSV + metrics"),
    ]
    for x,y,w,h,t,b in boxes:
        add_card(s, x,y,w,h,t,b,fill=PALE,title_size=14,body_size=10)
    for i in range(len(boxes)-1):
        x1=boxes[i][0]+boxes[i][2]; x2=boxes[i+1][0]
        conn=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,PptInches(x1+0.02),PptInches(2.53),PptInches(x2-0.05),PptInches(2.53))
        conn.line.color.rgb=BLUE; conn.line.width=PptPt(2); conn.line.end_arrowhead=True
    add_card(s, 1.0, 4.0, 3.1, 1.25, "Parallel option A", "Python multiprocessing workers", fill=ACCENT, title_size=15, body_size=13)
    add_card(s, 5.1, 4.0, 3.1, 1.25, "Parallel option B", "MPI ranks with mpi4py", fill=ACCENT, title_size=15, body_size=13)
    add_card(s, 9.2, 4.0, 3.1, 1.25, "Analysis", "Word/phrase counts, TF-IDF, trends", fill=ACCENT, title_size=15, body_size=13)
    add_text(s, 1.0, 5.75, 11.5, 0.5, "Correctness gate: compare parallel word, phrase and year counters with the serial baseline before interpreting results.", 15, True, NAVY)

    # Slide 5
    s = add_slide_base(prs, "MapReduce implementations", 5, "Map = count locally. Reduce = merge partial counters into global results.")
    add_card(s, 0.75, 1.65, 3.7, 3.55, "1. Serial baseline", "One process reads the file and builds the reference counters.\n\nRole: correctness reference and serial runtime.", fill=PALE, title_size=19, body_size=15)
    add_card(s, 4.82, 1.65, 3.7, 3.55, "2. Multiprocessing", "File byte ranges are processed by Python child processes. The parent merges returned local counters.\n\nRole: shared-memory process parallelism.", fill=ACCENT, title_size=19, body_size=15)
    add_card(s, 8.9, 1.65, 3.7, 3.55, "3. MPI", "Each MPI rank processes a disjoint byte range. Rank zero gathers and merges the local counters.\n\nRole: message-passing parallelism.", fill=PALE, title_size=19, body_size=15)
    add_text(s, 0.92, 5.75, 11.7, 0.52, "Validation: the correctness-critical CSV files must match the serial output exactly.", 16, True, NAVY)

    # Slide 6
    s = add_slide_base(prs, "Text analytics", 6, "Four complementary views of scientific language.")
    add_card(s, 0.75, 1.55, 5.7, 1.65, "Word frequency", "Counts of filtered tokens by primary subject category and by year.", fill=PALE, title_size=18, body_size=14)
    add_card(s, 6.75, 1.55, 5.7, 1.65, "Two-word phrases", "Adjacent bigrams after tokenization and stop-word removal.", fill=ACCENT, title_size=18, body_size=14)
    add_card(s, 0.75, 3.55, 5.7, 1.65, "TF-IDF", "Mean TF-IDF terms by subject category on a reproducible bounded sample.", fill=ACCENT, title_size=18, body_size=14)
    add_card(s, 6.75, 3.55, 5.7, 1.65, "Growing terms", "Compare normalized token frequency per million across the latest three and previous three available years.", fill=PALE, title_size=18, body_size=14)
    add_text(s, 0.9, 5.85, 11.4, 0.48, "Frequency growth is descriptive: it does not prove causality or scientific importance.", 14, True, NAVY)

    # Slide 7
    s = add_slide_base(prs, "Performance evaluation", 7, "Run the same snapshot on the laptop and Colab/Kaggle; retain all repeated raw timings in CSV.")
    add_card(s, 0.75, 1.55, 5.75, 2.2, "Strong scaling", "Fixed number of records; increase workers.\nSpeedup = T(serial) / T(parallel).\nEfficiency = speedup / workers.", fill=PALE, title_size=19, body_size=15)
    add_card(s, 6.8, 1.55, 5.75, 2.2, "Weak scaling", "Increase records in proportion to workers; keep records per worker approximately constant. Ideal runtime is approximately stable.", fill=ACCENT, title_size=19, body_size=15)
    add_card(s, 0.75, 4.15, 5.75, 1.55, "Laptop results", "[INSERT median timings, speedup and efficiency from laptop CSVs]", fill=RGBColor(255, 247, 230), title_size=16, body_size=13)
    add_card(s, 6.8, 4.15, 5.75, 1.55, "Colab/Kaggle results", "[INSERT median timings and weak-scaling behaviour from cloud CSVs]", fill=RGBColor(255, 247, 230), title_size=16, body_size=13)
    add_text(s, 0.9, 6.0, 11.4, 0.42, "Do not present synthetic fixture timings or unrun configurations as experimental results.", 13, True, RGBColor(145, 75, 25))

    # Slide 8
    s = add_slide_base(prs, "Conclusion and team contribution", 8, "Complete the bracketed findings after the full-data runs.")
    add_card(s, 0.75, 1.55, 5.75, 2.05, "Main findings", "[INSERT 2-3 findings supported by the actual word/phrase/TF-IDF CSVs.]", fill=PALE, title_size=18, body_size=15)
    add_card(s, 6.8, 1.55, 5.75, 2.05, "HPC findings", "[INSERT whether counts matched and what the two-platform scaling CSVs show.]", fill=ACCENT, title_size=18, body_size=15)
    add_card(s, 0.75, 4.0, 5.75, 1.8, "Qurbonova Muslimaxon", "Dataset, serial baseline, text analysis and scientific interpretation.", fill=PALE, title_size=16, body_size=13)
    add_card(s, 6.8, 4.0, 5.75, 1.8, "Ashurboyeva Matluba", "Multiprocessing, MPI, correctness tests, scaling experiments and repository.", fill=ACCENT, title_size=16, body_size=13)
    add_text(s, 0.9, 6.12, 11.4, 0.45, "Limitations: abstracts only; one primary category; sampled TF-IDF; descriptive term-frequency changes.", 13, True, NAVY)

    path = DOCS / "HPPC_Project_Presentation_8_Slides.pptx"
    prs.save(path)
    return path


def write_speaker_notes():
    text = """# 10-minute presentation guide (8 slides maximum)\n\n| Slide | Speaker | Suggested time | What to say |\n|---|---|---:|---|\n| 1 | Qurbonova | 0:40 | Introduce the topic, group and the combination of text analytics with high-performance computing. |\n| 2 | Qurbonova | 1:10 | Explain the motivation and three research questions. |\n| 3 | Qurbonova | 1:10 | Describe the Kaggle arXiv metadata snapshot, relevant fields and scope limitations. |\n| 4 | Both | 1:20 | Walk through the required pipeline flowchart, from JSONL input to CSV outputs and correctness gate. |\n| 5 | Ashurboyeva | 1:20 | Explain the serial baseline, multiprocessing workers and MPI ranks; describe map and reduce. |\n| 6 | Qurbonova | 1:10 | Explain word counts, bigrams, TF-IDF and normalized recent-term growth. |\n| 7 | Ashurboyeva | 1:40 | Present measured strong/weak scaling on both platforms. Point to exact CSV values and explain anomalies. |\n| 8 | Both | 1:30 | State only supported conclusions, limitations and each member's contribution. Transition to questions. |\n\n**Total: approximately 10 minutes.** The slide deck contains result placeholders. Replace them with measured values from the CSV files before presenting. Do not claim a speedup without specifying the platform, input size, worker count and measurement.\n"""
    (DOCS / "Speaker_Notes_10_Minutes.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    print("Created:")
    print(build_proposal())
    print(build_report_template())
    print(build_slides())
    write_speaker_notes()
    print(DOCS / "Speaker_Notes_10_Minutes.md")
