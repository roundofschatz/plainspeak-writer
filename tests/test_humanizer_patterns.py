#!/usr/bin/env python3
"""The patterns adopted from Humanizer (1.11): each block catches its tell
and passes the plain version, and the forms human writers use stay warnings
or pass.

    python tests/test_humanizer_patterns.py
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CHECK = Path(__file__).resolve().parent.parent / "scripts" / "check_voice.py"


def check(text, surface="general"):
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
        f.write(text)
    r = subprocess.run([sys.executable, str(CHECK), "--surface", surface, f.name],
                       capture_output=True, text=True)
    return r.stdout


def hard(out):
    return out.split("HARD FAIL", 1)[1].split("WARN (", 1)[0] if "HARD FAIL" in out else ""


# (rule, the tell, the plain version)
BLOCKS = [
    ("H01", "This doesn't mean every client needs a rebrand. It means every client needs a reason to change.",
     "Every client needs a reason to change, and a rebrand is one answer."),
    ("U10", "This isn't a branding exercise for the board. It's a plan for the people who use the park.",
     "The plan is for the people who use the park."),
    ("H02", "The intake form pulls answers from the last session, no retyping.",
     "The intake form pulls answers from the last session, so nobody types them twice."),
    ("H03", "We moved the trailhead 200 feet uphill and use doubled. That distinction matters.",
     "We moved the trailhead 200 feet uphill and use doubled in a season."),
    ("H04", "We answered the phones every. single. day.",
     "We answered the phones every day for two years."),
    ("H05", "The plan had no phases. No committee. No county sign-off.",
     "The plan skipped the phases, the committee and the county's sign-off."),
    ("H06", "The real question is whether the council will fund it.",
     "The council votes on the funding in March."),
    ("H07", "Is it worth it? Honestly? It depends on the budget.",
     "Whether it's worth it depends on the budget."),
    ("H08", "I'm not saying surveys don't matter, but turnout decides the plan.",
     "Turnout decides the plan."),
    ("H09", "The plaza opened in 2019, marking a pivotal moment for downtown.",
     "The plaza opened in 2019."),
    ("H10", "Nestled in the valley, the inn has views of the ridge.",
     "The inn sits on the valley floor, below the ridge trail."),
    ("H11", "Experts agree that walkable streets raise home values.",
     "The county's 2023 study found walkable streets raised home values 8%."),
    ("H12", "Great question! The plaza opened in 2019.",
     "The plaza opened in 2019."),
    ("H13", "Based on available information, the firm was founded in the 1990s.",
     "The firm's founding date isn't in the documents you sent."),
    ("H14", "The crucial first step is a meticulous audit that will showcase the community.",
     "The first step is an audit of who uses the park and when."),
]

# (rule, the tell, the plain version)
WARNS = [
    ("H17", "This is not to say the old plan failed. The new one adds a bus stop.",
     "The new plan adds a bus stop."),
    ("H18", "The change could possibly lower costs.", "The change lowers costs by 4%."),
    ("H19", "The report is high-quality, and the plan is long-term.",
     "It's a high-quality report and a long-term plan."),
    ("H20", "No permit needed. The county waives it.", "You don't need a permit, since the county waives it."),
    ("H22", "The inn is in the heart of town.", "The inn is on Main Street."),
    ("H23", "Studies show that trees cool streets.", "The city's 2022 heat map shows tree-lined streets ran 6 degrees cooler."),
    ("H24", "The barn serves as the event space and boasts room for 200 guests.",
     "The barn is the event space, and it seats 200."),
    ("H25", "He was associated with the parks foundation for a decade.",
     "He chaired the parks foundation for a decade."),
    ("H26", "This article explores how parks get funded.", "Parks get funded three ways."),
    ("H27", "## 🚀 Launch plan\n\nThe team met twice.\n",
     "## Launch plan\n\nThe team met twice.\n"),
    ("H28", "- **Wayfinding:** Wayfinding was improved with new signs.\n",
     "- **Owner:** Parks Department\n"),
]


class Blocks(unittest.TestCase):
    def test_each_block_catches_its_tell_and_passes_the_plain_version(self):
        for rid, tell, plain in BLOCKS:
            with self.subTest(rule=rid):
                self.assertIn(rid, hard(check(tell + "\n")))
                self.assertNotIn(rid, check(plain + "\n"))


class Warnings(unittest.TestCase):
    def test_each_warning_fires_without_blocking(self):
        for rid, tell, plain in WARNS:
            with self.subTest(rule=rid):
                out = check(tell + "\n")
                self.assertIn(rid, out)
                self.assertNotIn(rid, hard(out))
                self.assertNotIn(rid, check(plain + "\n"))

    def test_repeated_openings_warn_on_a_letter(self):
        text = ("Dear Ms. Ortiz,\n\nI led the county trails plan. I built the survey of 200 riders. "
                "I ran the four public meetings.\n\nBest,\nSam\n")
        self.assertIn("H29", check(text, "letter"))
        self.assertNotIn("H29", check(text, "resume"))


class HumanHabitsPass(unittest.TestCase):
    """What human writers use often stays allowed or stays a warning."""

    def test_rather_than_and_perhaps_pass(self):
        out = check("The city chose to fix the drainage rather than regrade the field. Perhaps it saved a season.\n")
        self.assertNotIn("HARD FAIL", out)

    def test_not_only_still_warns(self):
        out = check("The plan not only fixed the drainage but also added a path.\n")
        self.assertIn("R02W", out)
        self.assertNotIn("HARD FAIL", out)

    def test_one_or_two_ai_words_never_block(self):
        out = check("The crucial step was the survey, and the vibrant market came after it.\n")
        self.assertNotIn("H14", out)

    def test_a_real_role_passes(self):
        self.assertNotIn("H24", check("She served as mayor for two terms.\n"))

    def test_no_one_is_a_sentence(self):
        self.assertNotIn("H05", check("No one came to the first meeting. No one left the second early.\n"))

    def test_title_case_headings_pass(self):
        self.assertNotIn("[H27", check("## Scope Of Work And Fees\n\nThe fee is $40,000.\n"))

    def test_the_users_template_can_turn_off_emoji_headings(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write("## 🚀 Launch plan\n\nThe fee is $40,000.\n")
        r = subprocess.run([sys.executable, str(CHECK), "--skip", "H27", f.name], capture_output=True, text=True)
        self.assertNotIn("[H27", r.stdout)

    def test_must_have_is_a_hiring_term(self):
        self.assertNotIn("H10", check("The posting lists five must-have requirements.\n"))

    def test_a_label_that_shares_a_word_later_passes(self):
        self.assertNotIn("H28", check("- **First review:** Fix first. I made two changes.\n"))


if __name__ == "__main__":
    unittest.main()
