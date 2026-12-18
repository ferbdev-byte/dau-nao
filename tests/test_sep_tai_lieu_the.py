# -*- coding: utf-8 -*-
"""Thẻ Tài liệu công ty ở màn Quản lý (sếp không biết tài liệu nằm đâu, chủ 18/12): đếm theo loại, bấm loại / Tìm mở Tài liệu của tôi đã lọc."""
import json
import os
import shutil
import subprocess
import unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = os.path.join(GOC, 'van-phong', 'src', 'ban-viec', 'man')


def _doc(ten):
    with open(os.path.join(MAN, ten), encoding='utf-8') as f:
        return f.read()


CHAY = r"""
const vm=require('vm'),fs=require('fs');const o={};
const HM={esc:s=>String(s),dangKy:x=>{o.m=x},nho:{doc:()=>null,ghi:()=>{}},bv:{khop:()=>true},dat:()=>true};
const c=vm.createContext({HM,console});vm.runInContext(fs.readFileSync(process.argv[1],'utf8')+';globalThis.T=TD',c);
const ds=[{loai:'Khác'},{loai:'Khác'},{loai:'Khác'},{loai:'Hợp đồng'},{loai:'Giấy tờ pháp lý'},{loai:'Giấy tờ pháp lý'},{loai:''}];
const ra={loai:HM.td.loai(ds)};
o.m.doi('loai:Hợp đồng');ra.a=[c.T.the,c.T.loai,c.T.q];
o.m.doi('tim:giay phep kinh doanh');ra.b=[c.T.the,c.T.loai,c.T.q];
o.m.doi('');ra.c=[c.T.the,c.T.loai];
console.log(JSON.stringify(ra));
"""


class TheTaiLieuCongTy(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'máy không có node')
    def test_dem_theo_loai_va_tham_loc(self):
        r = subprocess.run([shutil.which('node'), '-e', CHAY, os.path.join(MAN, 'tai-lieu.js')],
                           capture_output=True, text=True, encoding='utf-8', timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        ra = json.loads(r.stdout)
        self.assertEqual(ra['loai'], [['Giấy tờ pháp lý', 2], ['Hợp đồng', 1], ['Khác', 3]])      # nhiều trước, Khác cuối, tệp chưa xếp không tính
        self.assertEqual(ra['a'], ['ls', 'Hợp đồng', ''])
        self.assertEqual(ra['b'], ['ls', '', 'giay phep kinh doanh'])
        self.assertEqual(ra['c'], ['dang', ''])

    def test_the_tren_man_quan_ly(self):
        q = _doc('quan-ly.js')
        self.assertIn("'Tài liệu công ty'", q)
        self.assertIn("veTl(goc,t)", q)
        self.assertIn("HM.dh.mo('tai-lieu-cua-toi','loai:'+b.dataset.loai)", q)
        self.assertIn("HM.dh.mo('tai-lieu-cua-toi',q?'tim:'+q:'lich-su')", q)
        self.assertIn('data-loai="\'+QE(x[0])', q)      # tên loại là dữ liệu: qua esc
        t = _doc('tai-lieu.js')
        self.assertIn('(!TD.loai||x.loai===TD.loai)', t)
        self.assertIn('data-lam="td-bo-loai"', t)


if __name__ == '__main__':
    unittest.main()
