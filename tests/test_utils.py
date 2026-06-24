from suiri.recommender.utils import strip_code_fences


def test_strip_no_fences():
    text = '{"key": "value"}'
    assert strip_code_fences(text) == '{"key": "value"}'


def test_strip_multiline_json_fence():
    text = '```json\n{"key": "value"}\n```'
    assert strip_code_fences(text) == '{"key": "value"}'


def test_strip_multiline_no_lang_tag():
    text = '```\n{"key": "value"}\n```'
    assert strip_code_fences(text) == '{"key": "value"}'


def test_strip_single_line_fence_with_lang_tag():
    text = '```json{"type":"genre","genres":["Romance"]}```'
    assert strip_code_fences(text) == '{"type":"genre","genres":["Romance"]}'


def test_strip_array_response():
    text = '```json\n[1, 2, 3]\n```'
    assert strip_code_fences(text) == '[1, 2, 3]'


def test_strip_single_line_array():
    text = '```json[1,2]```'
    assert strip_code_fences(text) == '[1,2]'


def test_strip_whitespace_preserved_inside():
    text = '```json\n{\n  "key": "value"\n}\n```'
    assert strip_code_fences(text) == '{\n  "key": "value"\n}'


def test_strip_plain_text_no_brackets():
    text = '```\nhello world\n```'
    assert strip_code_fences(text) == "hello world"
