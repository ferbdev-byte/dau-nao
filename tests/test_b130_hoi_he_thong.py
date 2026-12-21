# -*- coding: utf-8 -*-
"""B130: ô Hỏi trợ lý của Bàn Việc trả lời câu hỏi về chính hệ thống từ dữ liệu thật của bàn (man/_hoi.js, chạy bằng node), không gọi AI.
Chỉ file của chính bàn; câu không hiểu thì gợi ý ba câu mẫu."""
from khung import *  # noqa: F401,F403

import test_ban_viec_moi as bvm

BAN = {'ho_so': {'le': [{'ma': 'a', 'ten': 'HD_TuanPhat_2026-11-05.pdf', 'o': 'lam', 'tu': 100},
                        {'ma': 'b', 'ten': 'HD_AnBinh_2026-11-06.pdf', 'o': 'cho', 'tu': 300},
                        {'ma': 'c', 'ten': 'BG_TuanPhat_2026-11-07.pdf', 'o': 'lam', 'tu': 200},
                        {'ma': 'd', 'ten': 'ghi chu.txt', 'o': '', 'tu': 50}]},
       'ten_chuan': {'loai': [{'ma': 'HD', 'ten': 'Hợp đồng', 'vi_du': 'HD_A_2026-01-01.pdf'}, {'ma': 'BG', 'ten': 'Báo giá', 'vi_du': 'BG_A_2026-01-01.pdf'}]},
       'viec': {'cho': {'so': 1, 'ds': [{'ten': 'Soạn báo giá'}]}, 'lam': {'ds': []}, 'xong': {'so': 2, 'ds': []}}}
HD = [{'ma': 'tim', 'ten': 'Tìm tài liệu', 'vai': '', 'mo_ta': 'Gõ tên khách vào ô Tìm.'},
      {'ma': 'duyet', 'ten': 'Duyệt giấy tờ', 'vai': 'sep', 'mo_ta': 'Xem và duyệt giấy tờ nhân viên gửi.'}]


class HoiVeHeThong(unittest.TestCase):
    def tra(self, cau, ban=BAN):
        js = ('const HM={esc:s=>String(s),truoc:(a,b)=>"3 phút trước",hdMuc:%s};%s;%s;const t=%s;'
              'console.log(JSON.stringify({mau:HM.hoiHe.MAU,ds:%s.map(q=>{const r=HM.hoiHe.tra(q,t,400);return{ma:HM.hoiHe.hieu(q),tl:r&&r.tl,tai:r?r.tai.map(f=>f.ma):null}})}))'
              % (json.dumps(HD, ensure_ascii=False), bvm.doc('man', '_chung.js'), bvm.doc('man', '_hoi.js'), json.dumps(ban, ensure_ascii=False),
                 json.dumps(cau, ensure_ascii=False)))
        return bvm.node(self, js)['ds']

    def test_host_co_bao_nhieu_file(self):
        r = self.tra(['host có bao nhiêu file', 'Tôi có mấy file?'])
        self.assertEqual([x['ma'] for x in r], ['dem', 'dem'])
        self.assertEqual(r[0]['tl'].split(' Em chỉ')[0], 'Công ty đang giữ 4 file của bạn: 2 ở Đang làm, 1 ở Chờ duyệt, 1 ở ngoài ba thư mục.'
                         ' Theo loại: 2 hợp đồng, 1 báo giá, 1 file tên chưa theo mẫu.')
        rong = self.tra(['host có bao nhiêu file'], dict(BAN, ho_so={}))
        self.assertIn('chưa thấy file nào', rong[0]['tl'])

    def test_file_moi_nhat_cho_duyet_viec_ky_nang(self):
        moi, cho, viec, kn = self.tra(['file mới nhất của tôi', 'file nào đang chờ duyệt', 'việc của tôi', 'skill nằm ở đâu'])
        self.assertEqual((moi['ma'], moi['tai']), ('moi', ['b', 'c', 'a']))
        self.assertIn('“HD_AnBinh_2026-11-06.pdf”, sửa 3 phút trước, nằm ở thư mục Chờ duyệt', moi['tl'])
        self.assertEqual((cho['ma'], cho['tai']), ('cho', ['b']))
        self.assertIn('Bạn có 1 file ở thư mục Chờ duyệt', cho['tl'])
        self.assertEqual(viec['tl'].split(' Bấm')[0], 'Bạn có 1 việc đang chờ, trợ lý đang làm 0 việc, đã xong 2 việc. Việc đang mở: Soạn báo giá.')
        self.assertEqual(kn['ma'], 'kn')
        self.assertIn('màn Kỹ năng', kn['tl'])

    def test_cach_dung_theo_muc_huong_dan_ban_duoc_thay(self):
        nv = self.tra(['cách duyệt giấy tờ thế nào', 'cách tìm tên khách'])
        self.assertNotIn('Duyệt giấy tờ', nv[0]['tl'])                     # bàn nhân viên không thấy mục của người duyệt
        self.assertIn('“Tìm tài liệu”', nv[1]['tl'])
        sep = self.tra(['cách duyệt giấy tờ thế nào'], dict(BAN, duyet={'bat': True}))
        self.assertIn('“Duyệt giấy tờ”', sep[0]['tl'])

    def test_cau_khac_di_duong_cu(self):
        r = self.tra(['Hợp đồng tháng 11 ở đâu?', 'thời tiết hôm nay'])
        self.assertEqual([(x['ma'], x['tl']) for x in r], [('', None), ('', None)])

    def test_trang_chinh_noi_vao_o_hoi(self):
        c = bvm.doc('man', 'chinh.js')
        self.assertIn('HM.hoiHe.tra(q,t,t.now)', c)
        self.assertIn('r.goi=HM.hoiHe.MAU', c)                             # câu không hiểu: ba câu mẫu
        self.assertNotIn('Em chưa trả lời được câu này', c)
        self.assertEqual(len(bvm.node(self, 'const HM={};%s;console.log(JSON.stringify(HM.hoiHe.MAU))' % bvm.doc('man', '_hoi.js'))), 3)


if __name__ == '__main__':
    unittest.main()
