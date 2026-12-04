#!/usr/bin/env python3
"""Infer a repository Section from package metadata.

Sileo/Zebra use the Section field as the category tab users browse, so the
value has to describe what a plugin *does*, not who published it. Deriving it
from the package itself means adding a plugin no longer needs a hand-picked
category; ``upstreams.json`` keeps a stored value only as an override.
"""

SECTIONS = (
    '开发工具',
    '包管理与依赖',
    '微信增强',
    '性能与省电',
    '系统增强',
    '界面与手势',
    '工具',
    '其他',
)

FALLBACK = '其他'

# Reviewed exceptions: packages whose purpose the keyword rules would miss or
# misread. Keep this list short and explain every entry.
PACKAGE_OVERRIDES = {
    'cn.zqbb.hellopay': '系统增强',            # 控制中心扫码/付款码
    'codes.aurora.kayokos': '工具',            # 剪贴板
    'com.lclrc.controltab': '系统增强',        # Safari 标签页
    'cn.zqbb.hello.jailport': '工具',          # 插件备份与恢复
    'com.wkk.filzadirprobe': '工具',
    'com.wkk.filzaswipeselect': '工具',
    'com.dao.filzacrack': '工具',              # 破解并入工具
    'cn.zqbb.hello.memorystatus': '性能与省电',
}

# Nothing here is a plugin a user installs on purpose.
DEPENDENCY_PACKAGES = {
    'ellekit',
    'com.opa334.altlist',
    'com.opa334.ccsupport',
    'com.opa334.libsandy',
    'preferenceloader.top',
    'mobilesubstrate',
}
DEPENDENCY_TOKENS = ('依赖', 'injection librar', 'applist alternative',
                     'support tweak for cc modules')

# First matching rule wins, so the more specific sections come first.
RULES = (
    ('开发工具', ('apelin', 'assembler', 'disassembler', 'terminal', '终端', '模板',
                 'template', ' on-device ide', '编译器', 'compiler', 'command-line tool',
                 'hooking header')),
    ('包管理与依赖', ('package manager', '包管理器', 'apt frontend', 'sileo', 'irisin')),
    ('微信增强', ('微信', 'wechat', 'weixin', 'wcplugin', 'wcpush')),
    ('性能与省电', ('120hz', 'promotion', '温控', '充电', 'charging', '刷新率',
                    'insulation', '省电', 'frequency', '降频', '内存', 'memory', 'cpu')),
    ('系统增强', ('通知', 'notification', '电话', 'callassist', '录音', '相册', 'album',
                  '剪贴板', 'clipboard', '画中画', 'picture-in-picture',
                  '屏蔽', 'passcode', '密码', 'troll', 'appdata', 'facetime', 'siri',
                  '动态岛', '灵动岛')),
    ('界面与手势', ('手势', 'gesture', '悬浮', 'stage manager', '状态栏', '控制中心',
                    '美化', '主题', '动画', 'swipe', 'snapper', '壁纸',
                    '左滑', '右滑', '返回', '截图', 'screenshot')),
    ('工具', ('文件', 'filza', 'fila', '清理', 'cleaner', '备份', 'backup', '翻译',
              'translate', '输入法', '键盘', 'keyboard', '账号', '重定向', '多选',
              '下载', 'download', '设置首页', '整理设置')),
)


def normalize(fields):
    """Build the lowercase haystack used by the keyword rules."""
    parts = [fields.get(key, '') for key in ('Package', 'Name', 'Description')]
    if not fields.get('Name'):
        parts.append(fields.get('Package', ''))
    return ' '.join(parts).lower()


def classify(fields):
    """Return ``(section, reason)`` for a package's control fields.

    ``reason`` names the matched keyword or override so a build log explains
    why a plugin landed where it did.
    """
    package = fields.get('Package', '')
    if package in PACKAGE_OVERRIDES:
        return PACKAGE_OVERRIDES[package], 'package override'
    if package in DEPENDENCY_PACKAGES:
        return '包管理与依赖', 'dependency library'

    haystack = normalize(fields)
    if any(token in haystack for token in DEPENDENCY_TOKENS):
        return '包管理与依赖', 'dependency library'
    for section, keywords in RULES:
        for keyword in keywords:
            if keyword in haystack:
                return section, f'keyword: {keyword}'
    return FALLBACK, 'no rule matched'
