import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('render_bec', ROOT / 'scripts/render_bec.py')
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


class PrintLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.english = r.load_font(r.find_font(None), 15)
        cls.notes = r.load_font(r.find_font(None, chinese=True), 9, chinese=True)
        cls.translation = r.load_font(r.find_font(None, chinese=True), 9, chinese=True)
        cls.colors = r.PALETTES['3']

    def prepare(self, text='Customer feedback helps us improve.', translation='客户反馈有助于我们改善服务。', notes=None):
        return r.prepare_paragraph({'text': text, 'translation': translation,
                                    'notes': notes or []}, 1, self.english, self.translation)

    def layout(self, paragraph):
        return r.layout_paragraph(paragraph, self.english, self.notes, self.translation, self.colors)

    def test_long_translation_preserved_and_following_paragraph_gap(self):
        original = '完整译文应保留每一个句子，后续英文自然下移。' * 12
        paragraph = self.prepare(translation=original)
        self.assertGreater(len(paragraph['translation']), 2)
        self.assertEqual(''.join(paragraph['translation']), original)
        block = self.layout(paragraph)
        pages = r.paginate([block, self.layout(self.prepare())])
        self.assertEqual(len(pages), 1)
        self.assertAlmostEqual(pages[0][1][1] - (pages[0][0][1] + block['height']), 8)
        translated = [o for o in block['operations'] if 'translation line' in o['label']]
        self.assertAlmostEqual(translated[1]['y'] - translated[0]['y'], 13)
        first = translated[0]
        last_ink_edge = first['positions'][-2] + r.measure(first['text'][-1], self.translation)
        self.assertAlmostEqual(last_ink_edge, r.AVAILABLE)
        self.assertEqual(translated[-1]['extra'], 0)

    def test_underlines_share_baseline_offset_and_keep_annotation_spacing(self):
        paragraph = self.prepare(
            'We watched starlings at noon.',
            notes=[
                {'phrase': 'watched', 'note': '观察'},
                {'phrase': 'starlings', 'note': '椋鸟'},
            ],
        )
        operations = self.layout(paragraph)['operations']
        english = operations[0]
        underlines = [op for op in operations if 'line' in op]
        notes = [op for op in operations if op.get('text') in ('观察', '椋鸟')]
        translated = next(op for op in operations if 'translation line' in op['label'])
        baseline = english['y'] - self.english.getbbox(english['text'], anchor='ls')[1] / r.FACTOR
        reference_bottom = self.english.getbbox('starlings', anchor='ls')[3] / r.FACTOR

        self.assertEqual(len(underlines), 2)
        self.assertEqual(len(notes), 2)
        for line, note in zip(underlines, notes):
            center = line['line'][1]
            half_width = line['width'] / 2
            self.assertAlmostEqual(center - half_width - baseline, reference_bottom + .25)
            self.assertAlmostEqual(note['y'] - (center + half_width), 1.5)

        notes_bottom = max(note['y'] + r.text_height(note['text'], self.notes) for note in notes)
        self.assertAlmostEqual(translated['y'] - notes_bottom, 4)

    def test_unannotated_translation_gap_and_english_line_spacing(self):
        paragraph = self.prepare('Customer feedback helps us improve our service. ' * 3)
        block = self.layout(paragraph)
        english = [o for o in block['operations'] if 'English line' in o['label']]
        self.assertAlmostEqual(english[1]['y'] - english[0]['y'], 27)
        self.assertGreater(english[0]['extra'], 0)
        self.assertEqual(english[-1]['extra'], 0)
        translated = next(o for o in block['operations'] if 'translation line' in o['label'])
        self.assertAlmostEqual(translated['y'] - (english[-1]['y'] + r.text_height(english[-1]['text'], self.english)), 4)
        self.assertAlmostEqual(english[0]['positions'][-1], r.AVAILABLE)

    def test_cross_line_phrase_has_one_note_aligned_to_final_fragment(self):
        text = ' '.join(f'item{i:02}' for i in range(40))
        paragraph = self.prepare(text)
        boundary = paragraph['lines'][0][1]
        start = text.rfind(' ', 0, boundary) + 1
        end = text.find(' ', boundary + 1)
        phrase = text[start:end]
        paragraph = self.prepare(text, notes=[{'phrase': phrase, 'note': '表达'}])
        block = self.layout(paragraph)
        underlines = [o for o in block['operations'] if 'line' in o]
        notes = [o for o in block['operations'] if o.get('text') == '表达']
        self.assertEqual(len(underlines), 2)
        self.assertEqual(len(notes), 1)
        self.assertAlmostEqual(notes[0]['x'], underlines[-1]['line'][0])

        english_lines = [op for op in block['operations'] if op.get('english')]
        reference_offset = self.english.getbbox('starlings', anchor='ls')[3] / r.FACTOR + .25
        for line, english in zip(underlines, english_lines[:2]):
            baseline = english['y'] - self.english.getbbox(english['text'], anchor='ls')[1] / r.FACTOR
            underline_top = line['line'][1] - line['width'] / 2
            self.assertAlmostEqual(underline_top - baseline, reference_offset)

    def test_table_grows_for_wrapped_cells_and_uses_palette(self):
        row = {'table': [[{'text': 'Meeting', 'translation': '会议'},
                          {'text': 'Monday 9:00 AM', 'translation': '周一上午九点'}],
                         [{'text': 'Weekly project planning meeting with the entire team', 'translation': '全体团队参加每周项目规划会议'},
                          {'text': 'Tuesday morning planning meeting with the entire project team ' * 3, 'translation': '周二上午的全体项目团队规划会议'}]]}
        p = r.prepare_paragraph(row, 1, self.english, self.translation)
        block = r.layout_table(p, self.english, self.translation, self.colors)
        self.assertGreater(block['height'], 54)
        for op in block['operations']:
            self.assertEqual(op['color'], self.colors[1] if 'English' in op['label'] else self.colors[2])
        with tempfile.TemporaryDirectory() as folder:
            r.render([p], self.english, self.notes, self.translation, '3', Path(folder))
        self.assertEqual(self.colors[2], '#939393')
        self.assertEqual(r.PALETTES['5'][2], '#939393')

    def test_heading_moves_with_next_whole_block(self):
        def block(number, height, keep=False):
            return {'number': number, 'height': height, 'keep_with_next': keep, 'operations': []}
        usable = r.HEIGHT/r.SCALE - 2*r.MARGIN
        pages = r.paginate([block(1, usable-100), block(2, 20, True), block(3, 100)])
        self.assertEqual([[p['number'] for p, _ in page] for page in pages], [[1], [2, 3]])
        with self.assertRaisesRegex(ValueError, 'exceeds one full page'):
            r.paginate([block(4, usable+1)])

    def test_existing_json_and_png_metadata(self):
        data = json.loads((ROOT/'examples/example.json').read_text())
        paragraphs = [r.prepare_paragraph(p, i, self.english, self.translation)
                      for i, p in enumerate(data['paragraphs'], 1)]
        with tempfile.TemporaryDirectory() as folder:
            reports = r.render(paragraphs, self.english, self.notes, self.translation, '4', Path(folder))
            with Image.open(reports[0]['path']) as im:
                self.assertEqual(im.size, (2480, 3508))
                self.assertAlmostEqual(im.info['dpi'][0], 300, places=2)
                self.assertEqual(im.getpixel((0, 0)), (239, 232, 221))

    def test_ink_collision_check_rejects_real_overlap(self):
        a = r.text_operation('feedback', 0, 0, self.english, self.colors[1], 'a')
        b = r.text_operation('feedback', 0, 0, self.english, self.colors[1], 'b')
        self.assertTrue(r.ink_overlaps(a, r.MARGIN, b, r.MARGIN,
            (r.MARGIN, r.MARGIN, r.MARGIN+100, r.MARGIN+20)))


if __name__ == '__main__':
    unittest.main()
