"""Keeps lyrics, music and private data out of the repository. See docs/copyright.md."""
import gzip
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
KINDS = {".command", ".css", ".gz", ".html", ".jpg", ".js", ".md", ".py", ".svg", ".txt", ".webp", ".woff2"}
PLAIN = {".gitignore", "LICENSE"}
PACKED = {"dictionary/cmudict.gz", "dictionary/odds.json.gz"}
TIMED = re.compile(r"^\s*\[\d\d:\d\d[.:]\d\d", re.M)  # a line of a lyrics file, such as [01:02.50]


def problem(name, text=""):
    """Why a file may not be here, or None."""
    path = Path(name)
    if path.parts[0] == "data":
        return "private data"
    if path.name not in PLAIN and path.suffix not in KINDS:
        return "an unexpected kind of file"
    if path.suffix == ".gz" and name not in PACKED:
        return "a packed file nobody can read at a glance"
    if TIMED.search(text):
        return "timed lyrics"
    return None


def words_in(found):
    if isinstance(found, str):
        yield found
    elif isinstance(found, dict):
        for key, value in found.items():
            yield key
            yield from words_in(value)
    elif isinstance(found, list):
        for value in found:
            yield from words_in(value)


class RepositoryTest(unittest.TestCase):
    def test_nothing_here_that_should_not_be(self):
        """Looks at every file git holds or would add."""
        try:
            listed = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                                    capture_output=True, text=True)
        except FileNotFoundError:
            self.skipTest("git is not installed")
        if listed.returncode:
            self.skipTest("not a git copy")
        names = [n for n in listed.stdout.split("\0") if n and (ROOT / n).is_file()]
        self.assertIn("README.md", names)
        for name in names:
            text = (ROOT / name).read_text("utf-8", "ignore") if Path(name).suffix not in {".gz", ".jpg", ".webp", ".woff2"} else ""
            self.assertIsNone(problem(name, text), name)

    def test_the_check_catches_what_it_should(self):
        for name in ("data/notes.db", "notes.db", "songs.json", "song.lrc", "song.mp3", "dictionary/songs.gz"):
            self.assertIsNotNone(problem(name), name)
        self.assertEqual(problem("docs/song.txt", "[00:01.50] a made up line\n"), "timed lyrics")
        self.assertIsNone(problem("rhymes.py", "x = 1"))

    def test_learned_file_holds_no_phrases(self):
        """Only single words, and sounds such as "AH N"."""
        with gzip.open(ROOT / "dictionary/odds.json.gz", "rt", encoding="utf-8") as f:
            found = list(words_in(json.load(f)))
        self.assertGreater(len(found), 1000)
        for text in found:
            self.assertTrue(len(text.split()) < 2 or re.fullmatch(r"[A-Z0-9 ]+", text), text)


if __name__ == "__main__":
    unittest.main()
