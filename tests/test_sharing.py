import base64, json, pathlib, tempfile, unittest, zlib
import sharing
from store import Store

U = "spotify:track:abc"
SONG = dict(uri=U, name="Söng", artist="Artist", album="Al", artwork="https://i/x", duration_ms=200000)


def code(data):
    return "markup1." + base64.urlsafe_b64encode(zlib.compress(json.dumps(data).encode())).decode().rstrip("=") + "."


def good(**k):
    return {"name": "N", "songs": [{"u": U, "n": "S", "d": 9000}], "pairs": [{"g": 0, "b": 1, "e": 5, "f": "Heat"}], **k}


class Sharing(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.mine, self.friend = (Store(pathlib.Path(d.name) / n) for n in ("a.db", "b.db"))
        self.mine.save_song(SONG); self.mine.save_song(dict(SONG, uri=U + "2", name="Two"))
        self.cid = self.mine.name_collection("Night edits")["id"]
        for u, more in ((U, dict(line_text="one\ntwo", link="https://x.y/z")), (U + "2", {}), (U, dict(idea="💡 cut"))):
            self.mine.save_pairing(dict(uri=u, start_ms=1000, end_ms=5000, film="Heat", **more), cid=self.cid)

    def test_round_trip_inside_a_chat_message(self):
        text = sharing.pack(self.mine.collection(self.cid))
        wrapped = "yo check this.\n" + "\n".join(text[i:i + 40] for i in range(0, len(text), 40)) + " lmk"
        got = self.friend.import_collection(sharing.unpack(wrapped))
        skip = {"id", "artwork"}
        strip = lambda c: [{k: v for k, v in p.items() if k not in skip} for p in c["pairings"]]
        self.assertEqual(strip(got), strip(self.mine.collection(self.cid)))
        self.assertNotIn("artwork", str(sharing.pack(self.mine.collection(self.cid))))

    def test_import_adds_and_never_overwrites(self):
        self.friend.save_song(dict(SONG, name="My name"))
        shared = sharing.unpack(sharing.pack(self.mine.collection(self.cid)))
        a, b = self.friend.import_collection(shared), self.friend.import_collection(shared)
        self.assertNotEqual(a["id"], b["id"]); self.assertEqual(self.friend.song(U)["name"], "My name")

    def test_codes_from_every_version_still_open(self):
        # Shared codes live on in people's chats. Never change a sample; add one when VERSION goes up.
        samples = {1: 'markup1.eNplT0sKwjAUvIq8dbGpIOjbCSLudacuYpvWoCalfeKPXsILiJfwAl7IIzip7sxqZjIz770rOb03xDSxVS0dk1mhiEoNRry4UkGsIloTJ0oBwNlvgSDinVk6OXoEctCp0SGLHI2tMxXwHjjh3oCVAtuCbUTKmuP41D3HF2gW2vt-e3TSg1ATtQOTr-xL46wrqFmh1Lviu9ABP3XpxeZnlkqnW9brFEUO-uz1hD8iDTyqxNZhn10gO4CMuKfCC2P-azKT_2rm7UmwD1v3qvkA9BZWNg.'}
        self.assertEqual(set(samples), set(range(1, sharing.VERSION + 1)), "add a sample for the new version")
        for version, sample in samples.items():
            with self.subTest(version):
                got = self.friend.import_collection(sharing.unpack(sample))
                self.assertEqual(got["name"], "First edit")
                skip = {"id", "artwork"}
                self.assertEqual([{k: v for k, v in p.items() if k not in skip} for p in got["pairings"]], [
                    dict(uri="spotify:track:abc", name="Söng", artist="Artist", album="Al", duration_ms=200000, start_ms=1000, end_ms=5000,
                         line_text="one\ntwo", film="Heat", scene="Diner", film_time="1:28:00", link="https://x.y/z", idea="💡 cut"),
                    dict(uri="spotify:track:def", name="Two", artist="", album="", duration_ms=90000, start_ms=None, end_ms=None,
                         line_text="", film="", scene="", film_time="", link="", idea="opening")])

    def test_extra_information_from_a_newer_app_is_ignored(self):
        data = good(theme="dark")
        data["pairs"][0]["zz"] = {"new": 1}; data["songs"][0]["zz"] = 1
        self.assertEqual(sharing.unpack(code(data))["pairings"][0]["film"], "Heat")
        with self.assertRaisesRegex(ValueError, "newer Mark Up"): sharing.unpack(f"markup{sharing.VERSION + 1}.abc.")

    def test_bad_codes(self):
        full = sharing.pack(self.mine.collection(self.cid))
        bad = ["", "hello", None, full[:-1], full[:40] + ".", "markup1.!!!.", code([]), code(good(name="")), code(good(name=5)),
               code(good(songs=[{"u": "javascript:x", "n": "S"}])), code(good(pairs=[{"g": 7, "f": "x"}])), code(good(pairs=[{"g": True, "f": "x"}])),
               code(good(pairs=[{"g": 0, "b": "1", "f": "x"}])), code(good(pairs=[{"g": 0, "f": "x"}] * 1001)), code("a" * 3_000_000), "markup2.abc."]
        for text in bad:
            with self.subTest(str(text)[:40]), self.assertRaises(ValueError): sharing.unpack(text)

    def test_bad_content_imports_nothing(self):
        for pair in ({"g": 0, "f": "x", "k": "javascript:alert(1)"}, {"g": 0}, {"g": 0, "f": "x", "b": 9, "e": 2}):
            shared = sharing.unpack(code(good(pairs=[{"g": 0, "f": "ok"}, pair])))
            with self.subTest(pair), self.assertRaises(ValueError): self.friend.import_collection(shared)
        self.assertEqual(self.friend.collections(), []); self.assertIsNone(self.friend.song(U))

    def test_local_files_are_refused(self):
        self.mine.save_song(dict(SONG, uri="spotify:local:a:b:c:9"))
        self.mine.save_pairing(dict(uri="spotify:local:a:b:c:9", film="x"), cid=self.cid)
        with self.assertRaisesRegex(ValueError, "this Mac"): sharing.pack(self.mine.collection(self.cid))
