import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_repo
import classify_section
import manage_saved


def section_of(package, name, description):
    return classify_section.classify(
        {'Package': package, 'Name': name, 'Description': description})[0]


class ClassifySectionTest(unittest.TestCase):
    def test_wechat_plugin_is_detected_by_description(self):
        self.assertEqual(section_of('com.susu.fuckwechatadss', '微信去广告', '移除微信广告'), '微信增强')

    def test_refresh_rate_plugin_is_detected_by_english_keyword(self):
        self.assertEqual(section_of('com.doimty.promotion', 'ProMotion 120Hz',
                                    'Force global 120Hz ProMotion'), '性能与省电')

    def test_apelin_template_belongs_to_development_section(self):
        self.assertEqual(section_of('wiki.qaq.apelin.dev.tweak', 'Apelin Tweak Development',
                                    'Tweak templates and hooking headers'), '开发工具')

    def test_library_package_is_detected_as_dependency(self):
        self.assertEqual(section_of('ellekit', 'ElleKit', 'tweak injection libraries and loader'),
                         '包管理与依赖')

    def test_chinese_gesture_keyword_is_detected(self):
        self.assertEqual(section_of('com.25mao.leftpan', '左滑返回', '左滑返回上一页面'), '界面与手势')

    def test_unknown_plugin_falls_back_to_other(self):
        section, reason = classify_section.classify(
            {'Package': 'org.demo.mystery', 'Name': 'Mystery', 'Description': 'supports iOS 16'})
        self.assertEqual((section, reason), ('其他', 'no rule matched'))

    def test_reviewed_override_wins_over_keywords(self):
        self.assertEqual(section_of('cn.zqbb.hellopay', 'Hello Pay',
                                    '微信+支付宝 控制中心添加 扫一扫,付款码'), '系统增强')

    def test_every_section_is_a_known_value(self):
        for package, section in classify_section.PACKAGE_OVERRIDES.items():
            self.assertIn(section, classify_section.SECTIONS, package)


class AddWithoutSectionTest(unittest.TestCase):
    def test_add_plugin_no_longer_requires_a_section(self):
        env = {'WORKFLOW_WRITE_CONFIGURED': 'true', 'UPSTREAM_ENTRY': 'add',
               'UPSTREAM_TYPE': 'GitHub发行版', 'UPSTREAM_REPO': 'a/b',
               'UPSTREAM_PACKAGES': 'org.test.app'}
        with patch.dict(os.environ, env, clear=True):
            args = manage_saved.workflow_inputs({'sources': []})
        self.assertEqual((args['action'], args['section']), ('add', ''))


class BuildSectionTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = pathlib.Path(directory.name).resolve()
        (self.root / 'debs').mkdir()

    def package(self, package, description, section='Development'):
        control = self.root / f'fixtures/{package}/DEBIAN/control'
        control.parent.mkdir(parents=True, exist_ok=True)
        control.write_text(
            f'Package: {package}\nVersion: 1.0\nArchitecture: iphoneos-arm64e\n'
            f'Maintainer: test\nDescription: {description}\nSection: {section}\n',
            encoding='utf-8')
        deb = self.root / 'debs' / f'{package}_1.0_iphoneos-arm64e.deb'
        subprocess.run(['dpkg-deb', '--build', '--root-owner-group',
                        str(control.parents[1]), str(deb)], capture_output=True, check=True)

    def test_build_infers_sections_and_honours_a_pinned_value(self):
        self.package('org.demo.pinned', '测试插件', section='Development')
        self.package('com.demo.wechatenhance', '微信多功能插件', section='乌龙')
        self.package('org.demo.mystery', 'supports iOS 16', section='zqbb')
        (self.root / 'upstreams.json').write_text(json.dumps({'sources': [{
            'repo': 'demo/source',
            'packages': {'org.demo.pinned': '工具',
                         'com.demo.wechatenhance': '',
                         'org.demo.mystery': ''}}]}), encoding='utf-8')
        with patch.object(build_repo, 'ROOT', self.root):
            build_repo.build(self.root / '_site')
        index = (self.root / '_site' / 'Packages').read_text(encoding='utf-8')
        blocks = {block.split('\n')[0].removeprefix('Package: '): block
                  for block in index.strip().split('\n\n')}
        self.assertIn('\nSection: 工具\n', blocks['org.demo.pinned'] + '\n')
        self.assertIn('\nSection: 微信增强\n', blocks['com.demo.wechatenhance'] + '\n')
        self.assertIn('\nSection: 其他\n', blocks['org.demo.mystery'] + '\n')
        for stale in ('Development', '乌龙', 'zqbb'):
            self.assertNotIn(f'Section: {stale}', index)


if __name__ == '__main__':
    unittest.main()
