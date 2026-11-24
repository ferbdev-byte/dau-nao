# -*- coding: utf-8 -*-
"""Bộ spec-kit đi theo repo (specs/017-spec-kit-vao-repo): git theo dõi đủ 30 tệp spec-kit và 10 LICENSE.txt,
không theo dõi .specify/feature.json hay specs/, 22 tệp khớp mã băm trong hai manifest, giấy phép và hiến pháp nguyên văn.
Chỉ đọc tệp trong repo và gọi git ls-files; không mạng, không ghi tệp. Không tìm thấy git hay thư mục không phải bản lấy
từ git thì hai bài git bỏ qua (lượt tự cập nhật của máy chủ không được hỏng vì thiếu git); bài đĩa vẫn chạy."""
import hashlib
import json
import os
import shutil
import subprocess
import unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SKILL = ['analyze', 'checklist', 'clarify', 'constitution', 'converge', 'implement', 'plan', 'specify', 'tasks']
# Nhóm A, B: có mã băm trong .specify/integrations/{claude,speckit}.manifest.json
CO_MANIFEST = ['.claude/skills/speckit-%s/SKILL.md' % t for t in SKILL] + [
    '.specify/.gitignore',
    '.specify/scripts/powershell/check-prerequisites.ps1',
    '.specify/scripts/powershell/common.ps1',
    '.specify/scripts/powershell/create-new-feature.ps1',
    '.specify/scripts/powershell/resolve-template.ps1',
    '.specify/scripts/powershell/setup-plan.ps1',
    '.specify/scripts/powershell/setup-tasks.ps1',
    '.specify/scripts/powershell/markdown_sections.py',
    '.specify/templates/checklist-template.md',
    '.specify/templates/constitution-template.md',
    '.specify/templates/plan-template.md',
    '.specify/templates/spec-template.md',
    '.specify/templates/tasks-template.md',
]
# Nhóm C, D: ngoài manifest, chỉ xét có trong git
NGOAI_MANIFEST = [
    '.specify/memory/constitution.md',
    '.specify/memory/.constitution-template.json',
    '.specify/workflows/speckit/workflow.yml',
    '.specify/init-options.json',
    '.specify/integration.json',
    '.specify/integrations/claude.manifest.json',
    '.specify/integrations/speckit.manifest.json',
    '.specify/workflows/workflow-registry.json',
]
SPEC_KIT = CO_MANIFEST + NGOAI_MANIFEST
GIAY_PHEP = ['.specify/LICENSE.txt'] + ['.claude/skills/speckit-%s/LICENSE.txt' % t for t in SKILL]
# github/spec-kit, commit a4d571229e164e440f8950cac034607bae7b7518, tệp LICENSE
GIAY_PHEP_SHA256 = '2510b446bc1f0cf9702453075d20cd88631e20e5642658edb7325d9c1eb534f7'
# Chủ cho sửa hiến pháp thì đổi số này trong cùng PR
HIEN_PHAP_SHA256 = 'ce00c8661ad40c0686d0e5d7d318681d6033959f07273fca3e5a05d8e7f96470'
HAN_GIT = 30   # giây mỗi lệnh git


def bam(p):
    with open(os.path.join(GOC, *p.split('/')), 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def chuan(p):
    return os.path.normcase(os.path.realpath(p))


class SpecKitTrongRepo(unittest.TestCase):
    """spec-kit (.specify/, 9 skill speckit-*) là của bên ngoài, giữ nguyên văn, đi kèm giấy phép."""

    def git_theo_doi(self):
        """Tập đường dẫn git đang theo dõi dưới .specify, .claude/skills, specs; bỏ qua bài khi không dùng được git."""
        exe = shutil.which('git')
        if not exe and os.path.isfile(r'C:\Program Files\Git\cmd\git.exe'):
            exe = r'C:\Program Files\Git\cmd\git.exe'
        if not exe:
            self.skipTest('không tìm thấy lệnh git')
        env = dict(os.environ, GIT_TERMINAL_PROMPT='0')

        def chay(*args):
            try:
                r = subprocess.run([exe, '-C', GOC] + list(args), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, timeout=HAN_GIT, env=env,
                                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            except (OSError, subprocess.TimeoutExpired) as e:
                self.skipTest('lệnh git không chạy được: %s' % e)
            if r.returncode:
                self.skipTest('thư mục không phải bản lấy từ git (git mã thoát %d)' % r.returncode)
            return r.stdout.decode('utf-8', 'replace')

        goc_git = chay('rev-parse', '--show-toplevel').strip()
        if chuan(goc_git) != chuan(GOC):
            self.skipTest('gốc git (%s) không phải gốc repo' % goc_git)
        return {p for p in chay('ls-files', '-z', '--', '.specify', '.claude/skills', 'specs').split('\0') if p}

    def test_git_theo_doi_du_40_duong_dan(self):
        co = self.git_theo_doi()
        thieu = [p for p in SPEC_KIT + GIAY_PHEP if p not in co]
        self.assertEqual(len(SPEC_KIT + GIAY_PHEP), 40)
        self.assertEqual(thieu, [], 'git chưa theo dõi %d tệp spec-kit: %s' % (len(thieu), ', '.join(thieu)))

    def test_git_khong_theo_doi_feature_json_va_specs(self):
        co = self.git_theo_doi()
        self.assertNotIn('.specify/feature.json', co, 'feature.json là trạng thái riêng từng máy, không vào git')
        self.assertEqual(sorted(p for p in co if p.startswith('specs/')), [], 'thư mục specs/ không vào git')

    def test_ma_bam_khop_manifest(self):
        ghi = {}
        for t in ('claude', 'speckit'):
            with open(os.path.join(GOC, '.specify', 'integrations', t + '.manifest.json'), encoding='utf-8') as f:
                ghi.update(json.load(f)['files'])
        self.assertEqual(sorted(ghi), sorted(CO_MANIFEST), 'hai manifest phải ghi đúng 22 tệp')
        lech = [p for p in CO_MANIFEST if bam(p) != ghi[p]]
        self.assertEqual(lech, [], 'tệp spec-kit khác mã băm lúc cài: %s' % ', '.join(lech))

    def test_giay_phep_nguyen_van(self):
        lech = [p for p in GIAY_PHEP if not os.path.isfile(os.path.join(GOC, *p.split('/'))) or bam(p) != GIAY_PHEP_SHA256]
        self.assertEqual(lech, [], 'thiếu hay sai giấy phép spec-kit: %s' % ', '.join(lech))

    def test_hien_phap_khong_doi(self):
        self.assertEqual(bam('.specify/memory/constitution.md'), HIEN_PHAP_SHA256,
                         'hiến pháp .specify/memory/constitution.md chỉ chủ được sửa')


if __name__ == '__main__':
    unittest.main()
