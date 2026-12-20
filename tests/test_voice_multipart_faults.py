# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The reader of the binary voice turn with bodies that are wrong in every way a multipart body can be: the boundary, the headers of a part, the names of the parts, their sizes, what follows
the last one, the type and the length of the audio and the meta. Each one is refused with the status and the word of the contract; nothing else may be raised."""
import unittest

from armor_common import ContractError
from armor_common.voice import (AUDIO_TYPE, MAX_META_BYTES, MAX_PART_HEADER_BYTES, VoiceTurnError, boundary_of, build_voice_turn_reply, build_voice_turn_request, is_multipart_form,
                                parse_voice_turn_reply, parse_voice_turn_request)

META = {"language": "es", "encoding": "pcm_s16le", "sample_rate": 16000, "channels": 1}
AUDIO = b"\x01\x00" * 40
B = "boundary123"
CT = f"multipart/form-data; boundary={B}"


def form(*parts: tuple[list[str], bytes], boundary: str = B, ending: bytes = b"--\r\n") -> bytes:
    out = b""
    for headers, data in parts:
        out += b"--" + boundary.encode() + b"\r\n" + "\r\n".join(headers).encode("latin-1") + b"\r\n\r\n" + data + b"\r\n"
    return out + b"--" + boundary.encode() + ending


def audio_part(data: bytes = AUDIO, name: str = "audio", ctype: str | None = AUDIO_TYPE) -> tuple[list[str], bytes]:
    headers = [f'Content-Disposition: form-data; name="{name}"']
    if ctype:
        headers.append(f"Content-Type: {ctype}")
    return headers, data


def meta_part(data: bytes = b'{"language":"es","encoding":"pcm_s16le","sample_rate":16000,"channels":1}', ctype: str | None = "application/json") -> tuple[list[str], bytes]:
    headers = ['Content-Disposition: form-data; name="meta"']
    if ctype:
        headers.append(f"Content-Type: {ctype}")
    return headers, data


class Refusal(unittest.TestCase):
    def refused(self, content_type: str, body: bytes, status: int, code: str, **kwargs) -> None:
        with self.assertRaises(VoiceTurnError) as caught:
            parse_voice_turn_request(content_type, body, **kwargs)
        self.assertEqual((caught.exception.status, caught.exception.code), (status, code), body[:80])


class TheBoundary(Refusal):
    def test_a_content_type_that_is_not_multipart_form_data_is_refused(self) -> None:
        for content_type in ("", "application/json", "multipart/mixed; boundary=x", "multipart/form-data-x; boundary=x", "text/plain;multipart/form-data"):
            with self.subTest(content_type=content_type):
                self.refused(content_type, form(audio_part()), 400, "bad_multipart")

    def test_a_boundary_that_is_missing_repeated_or_unusable_is_refused(self) -> None:
        for content_type in ("multipart/form-data", "multipart/form-data; boundary=", "multipart/form-data; boundary=a; boundary=b", "multipart/form-data; boundary=a b",
                             "multipart/form-data; boundary=" + "a" * 71, "multipart/form-data; boundary=ends.", 'multipart/form-data; boundary="a\nb"', "multipart/form-data; boundary=aé"):
            with self.subTest(content_type=content_type):
                self.refused(content_type, form(audio_part()), 400, "bad_multipart")

    def test_a_quoted_boundary_and_a_capital_type_are_accepted_and_other_parameters_are_ignored(self) -> None:
        self.assertEqual(boundary_of(f'Multipart/Form-Data; charset=utf-8; BOUNDARY="{B}"', "form-data"), B)
        self.assertEqual(parse_voice_turn_request(f'multipart/form-data; charset=utf-8; boundary="{B}"', form(audio_part()))[1], AUDIO)

    def test_the_test_for_a_form_is_by_type_only(self) -> None:
        self.assertTrue(is_multipart_form("multipart/form-data; boundary=x"))
        self.assertTrue(is_multipart_form("MULTIPART/FORM-DATA"))
        self.assertFalse(is_multipart_form("multipart/mixed"))
        self.assertFalse(is_multipart_form(""))


class TheFraming(Refusal):
    def test_a_body_that_does_not_start_with_the_boundary_is_refused(self) -> None:
        for body in (b"", b"\r\n" + form(audio_part()), b"--other\r\n\r\n", b"--" + B.encode(), b"--" + B.encode() + b"\n\n", b"garbage"):
            with self.subTest(body=body[:30]):
                self.refused(CT, body, 400, "bad_multipart")

    def test_a_part_without_the_blank_line_or_without_its_end_is_refused(self) -> None:
        self.refused(CT, b"--" + B.encode() + b"\r\nContent-Disposition: form-data; name=\"audio\"\r\n", 400, "bad_multipart")
        self.refused(CT, b"--" + B.encode() + b"\r\n" + b'Content-Disposition: form-data; name="audio"\r\n\r\n' + AUDIO, 400, "bad_multipart")

    def test_headers_over_the_limit_are_refused(self) -> None:
        long = ['Content-Disposition: form-data; name="audio"', "Content-Type: " + "a" * (MAX_PART_HEADER_BYTES + 10)]
        self.refused(CT, form((long, AUDIO)), 400, "bad_multipart")

    def test_what_follows_the_last_boundary_is_nothing_or_a_line_break(self) -> None:
        self.assertEqual(parse_voice_turn_request(CT, form(audio_part(), ending=b"--"))[1], AUDIO)
        self.assertEqual(parse_voice_turn_request(CT, form(audio_part(), ending=b"--\r\n"))[1], AUDIO)
        self.refused(CT, form(audio_part(), ending=b"--\r\nmore"), 400, "bad_multipart")
        self.refused(CT, form(audio_part(), ending=b"--junk"), 400, "bad_multipart")

    def test_a_boundary_followed_by_something_else_than_a_line_break_or_dashes_is_refused(self) -> None:
        body = form(audio_part(), ending=b"XX\r\n")
        self.refused(CT, body, 400, "bad_multipart")


class TheHeadersOfAPart(Refusal):
    def refused_headers(self, headers: list[str], status: int = 400, code: str = "bad_multipart") -> None:
        self.refused(CT, form((headers, AUDIO)), status, code)

    def test_a_header_that_is_not_ascii_has_no_colon_or_is_not_allowed_is_refused(self) -> None:
        self.refused_headers(['Content-Disposition: form-data; name="audio"', "X-Note: hi"])
        self.refused_headers(['Content-Disposition: form-data; name="audio"', "no colon here"])
        self.refused(CT, b"--" + B.encode() + b'\r\nContent-Disposition: form-data; name="audio"\r\nContent-Type: caf\xc3\xa9\r\n\r\n' + AUDIO + b"\r\n--" + B.encode() + b"--\r\n", 400, "bad_multipart")

    def test_a_header_that_is_repeated_is_refused(self) -> None:
        self.refused_headers(['Content-Disposition: form-data; name="audio"', f"Content-Type: {AUDIO_TYPE}", "Content-Type: application/json"])
        self.refused_headers(['Content-Disposition: form-data; name="audio"', 'Content-Disposition: form-data; name="meta"'])

    def test_a_disposition_that_is_not_a_form_field_or_has_a_wrong_name_is_refused(self) -> None:
        for disposition in ('attachment; name="audio"', "form-data", 'form-data; name=audio', 'form-data; name="Audio"', 'form-data; name="' + "a" * 17 + '"', 'form-data; name=""',
                            'form-data; name="audio"; filename="' + "x" * 65 + '"', 'form-data; name="audio"; filename="a\r\nb"', 'form-data; name="audio"; extra="1"'):
            with self.subTest(disposition=disposition):
                self.refused_headers([f"Content-Disposition: {disposition}"])

    def test_a_part_without_a_disposition_has_no_name_and_is_refused(self) -> None:
        self.refused_headers([f"Content-Type: {AUDIO_TYPE}"])

    def test_a_file_name_is_allowed_and_ignored(self) -> None:
        body = form((['Content-Disposition: form-data; name="audio"; filename="turn.pcm"', f"Content-Type: {AUDIO_TYPE}"], AUDIO))
        self.assertEqual(parse_voice_turn_request(CT, body)[1], AUDIO)

    def test_a_part_with_no_name_that_is_known_is_refused_and_one_repeated_is_refused(self) -> None:
        self.refused(CT, form(audio_part(name="video")), 422, "unknown_part")
        self.refused(CT, form(audio_part(), audio_part()), 422, "duplicate_part")


class TheContent(Refusal):
    def test_a_request_without_audio_is_refused(self) -> None:
        self.refused(CT, form(meta_part()), 422, "missing_audio")

    def test_an_audio_type_that_is_not_pcm_is_refused_and_a_missing_one_is_accepted(self) -> None:
        self.refused(CT, form(audio_part(ctype="audio/mpeg")), 415, "unsupported_audio_type")
        self.assertEqual(parse_voice_turn_request(CT, form(audio_part(ctype=None)))[1], AUDIO)
        self.assertEqual(parse_voice_turn_request(CT, form(audio_part(ctype="application/octet-stream")))[1], AUDIO)
        self.assertEqual(parse_voice_turn_request(CT, form(audio_part(ctype="audio/L16; rate=16000")))[1], AUDIO)

    def test_audio_that_is_empty_or_has_an_odd_number_of_bytes_is_refused(self) -> None:
        for data in (b"", b"\x01", AUDIO + b"\x01"):
            with self.subTest(length=len(data)):
                self.refused(CT, form(audio_part(data)), 411, "bad audio length")

    def test_audio_over_the_limit_is_refused_by_the_part_and_by_the_whole_body(self) -> None:
        self.refused(CT, form(audio_part(b"\x01\x00" * 100)), 413, "audio_too_large", max_audio_bytes=50)
        self.refused(CT, b"x" * 10_000, 413, "audio_too_large", max_audio_bytes=10)

    def test_a_meta_that_is_over_the_limit_not_json_not_an_object_or_against_the_schema_is_refused(self) -> None:
        for data in (b"x" * (MAX_META_BYTES + 1), b"{nope", b"\xff\xfe", b"[1]", b'"text"', b"null", b'{"language":"xx"}', b'{"language":"es","encoding":"pcm_s16le","sample_rate":8000,"channels":1}'):
            with self.subTest(meta=data[:30]):
                self.refused(CT, form(meta_part(data), audio_part()), 422, "bad_meta")

    def test_a_meta_of_another_type_is_refused_and_one_without_a_type_or_with_parameters_is_accepted(self) -> None:
        self.refused(CT, form(meta_part(ctype="text/plain"), audio_part()), 422, "bad_meta")
        for ctype in (None, "application/json; charset=utf-8", "APPLICATION/JSON"):
            meta, audio = parse_voice_turn_request(CT, form(meta_part(ctype=ctype), audio_part()))
            self.assertEqual((meta["language"], audio), ("es", AUDIO))

    def test_a_request_without_a_meta_has_none(self) -> None:
        self.assertEqual(parse_voice_turn_request(CT, form(audio_part())), (None, AUDIO))


class Writers(unittest.TestCase):
    def test_a_boundary_inside_the_audio_is_never_written(self) -> None:
        with self.assertRaises(VoiceTurnError):
            build_voice_turn_request(b"\x00\x00--" + B.encode() + b"\x00\x00", None, B)
        with self.assertRaises(VoiceTurnError):
            build_voice_turn_reply({"heard": "arm", "reply": "ok"}, b"\x00\x00--" + B.encode() + b"\x00\x00", B)

    def test_a_boundary_that_cannot_be_used_is_refused_by_the_writers(self) -> None:
        for boundary in ("a b", "x" * 71, "end.", "café"):
            with self.subTest(boundary=boundary), self.assertRaises(ContractError):
                build_voice_turn_request(AUDIO, None, boundary)

    def test_a_result_that_carries_audio_in_its_json_is_refused(self) -> None:
        with self.assertRaises(VoiceTurnError):
            build_voice_turn_reply({"audio": "AAAA"}, None, B)

    def test_what_is_written_is_read_back_with_the_same_boundary_rules(self) -> None:
        content_type, body = build_voice_turn_request(AUDIO, META, B)
        self.assertEqual(parse_voice_turn_request(content_type, body), (META, AUDIO))


class Replies(unittest.TestCase):
    def reply_body(self, *parts: tuple[list[str], bytes]) -> bytes:
        return form(*parts)

    def test_an_answer_without_a_result_or_with_a_wrong_one_is_refused(self) -> None:
        mixed = f"multipart/mixed; boundary={B}"
        inline_audio = (['Content-Disposition: inline; name="audio"', f"Content-Type: {AUDIO_TYPE}"], AUDIO)
        for body in (self.reply_body(inline_audio),
                     self.reply_body((['Content-Disposition: inline; name="result"'], b"{nope")),
                     self.reply_body((['Content-Disposition: inline; name="result"'], b"[1]")),
                     self.reply_body((['Content-Disposition: inline; name="result"'], b'{"audio": "x"}'))):
            with self.subTest(body=body[:60]), self.assertRaises(VoiceTurnError) as caught:
                parse_voice_turn_reply(mixed, body)
            self.assertEqual((caught.exception.status, caught.exception.code), (422, "bad_meta"))

    def test_an_answer_whose_audio_has_an_odd_length_is_refused(self) -> None:
        mixed = f"multipart/mixed; boundary={B}"
        result = (['Content-Disposition: inline; name="result"'], b'{"heard": "arm", "reply": "ok"}')
        for data in (b"", b"\x01", b"\x01\x00\x02"):
            with self.subTest(length=len(data)), self.assertRaises(VoiceTurnError) as caught:
                parse_voice_turn_reply(mixed, form(result, (['Content-Disposition: inline; name="audio"'], data)))
            self.assertEqual((caught.exception.status, caught.exception.code), (411, "bad audio length"))
        loaded, audio = parse_voice_turn_reply(mixed, form(result, (['Content-Disposition: inline; name="audio"'], AUDIO)))
        self.assertEqual((loaded["heard"], audio), ("arm", AUDIO))


if __name__ == "__main__":
    unittest.main()
