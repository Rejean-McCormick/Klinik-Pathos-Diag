import json
import tempfile
import unittest
from pathlib import Path

from levels._app_common import operation_map, parse_pinned_requirements
from levelupdiag_core.manifest import load_manifest, resolve_selection

ROOT=Path(__file__).resolve().parents[1]

class KlinikProfileTests(unittest.TestCase):
    def test_release_campaign_contains_all_specific_levels(self):
        manifest=load_manifest(ROOT)
        ids={x['id'] for x in resolve_selection(manifest,'release')}
        for lid in ('KL10','KL20','KL30','KL35','KL40','KL45','KL50','KL60','KL70','KL80'):
            self.assertIn(lid,ids)

    def test_operation_map_ignores_non_operation_keys(self):
        api={'paths':{'/x':{'parameters':[],'get':{'operationId':'getX'},'post':{'operationId':'postX'}}}}
        self.assertEqual(set(operation_map(api)),{'getX','postX'})

    def test_requirement_parser_rejects_unpinned(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'requirements.lock'; path.write_text('fastapi>=1\n',encoding='utf-8')
            with self.assertRaises(ValueError): parse_pinned_requirements(path)

if __name__=='__main__': unittest.main()
