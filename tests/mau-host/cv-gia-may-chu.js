/* Máy chủ giả cho bài kiểm nhóm màn Công việc của app Host mới (tests/test_b38_3a_cong_viec.py) và ảnh chụp: thay fetch trước khi api.js chạy.
   /api/state trả một trạng thái mẫu (việc, kế hoạch, Cần để ý, mục lục, sổ lấy); /api/act, /api/ask, /api/tai-lieu trả lời mẫu và ghi lại mọi lệnh vào window.__lenh.
   Số liệu ở đây chỉ là mẫu của bài kiểm, không bao giờ vào trang thật. */
(function(){
var bay=Math.floor(Date.now()/1000);
var S={org:'Công ty thử',last_event:0,events:[],
  staff:[{name:'NhanvienD'},{name:'NhanvienE'},{name:'Hoa'}],vai:[{name:'ke-toan',ten:'Kế toán',desc:'Sổ sách',skills:['doc-so']}],
  tasks:[{id:'t1',staff:'NhanvienD',title:'Soạn báo giá 20 tấn sắt vụn <img src=x onerror="window.__xss=1">',state:'cho',created:bay-600,updated:bay-600},
    {id:'t2',staff:'NhanvienE',agent:'ke-toan',title:'Đối chiếu công nợ tháng 11',state:'dang-lam',created:bay-3600,updated:bay-300},
    {id:'t4',staff:'NhanvienD',title:'Việc xong 2',state:'xong',created:bay-9000,updated:bay-5000},{id:'t5',staff:'NhanvienD',title:'Việc xong 3',state:'xong',created:bay-9000,updated:bay-5000},
    {id:'t6',staff:'NhanvienE',title:'Việc xong 4',state:'xong',created:bay-9000,updated:bay-5000},{id:'t7',staff:'Hoa',title:'Việc xong 5',state:'xong',created:bay-9000,updated:bay-5000},
    {id:'t3',staff:'Hoa',title:'Tổng hợp cân xe sáng nay',state:'xong',created:bay-7200,updated:bay-200,ket_qua:'Đã tổng hợp 14 xe.\n```bang\nx\n```',
      hien:[{kieu:'bang',ten:'Cân xe',cot:['Xe','Tấn'],dong:[['51C-123','8,2'],['51C-456','11,4']]},{kieu:'cot',ten:'Theo giờ',nhan:['7h','8h'],so:[3,5]}]}],
  ke_hoach:[{id:'k1',muc_tieu:'Chuẩn bị hồ sơ đấu thầu phế liệu nhà máy B trước thứ Sáu',tt:'cho-duyet',ghi_chu:'Quản lý chia hai bước.',canh_bao:['Bước 1 chưa có hạn.'],loi:[],
    buoc:[{so:1,viec:'Gom giấy phép',nguoi:'NhanvienD',tt:'cho',sau:[]},{so:2,viec:'Lập bảng giá',nguoi:'NhanvienE',vai:'ke-toan',tt:'cho',sau:[1],han:'2026-12-05'}]}],
  watch:[{muc:'cao',ma:'may-moi-1',text:'Một máy mới xin vào kho.',goi_y:'Đặt tên rồi bấm Nhận.',do:{do:'pair_ok',id:'m1'},nut:'Nhận máy',nhap:'',nhap_ten:'Tên nhân viên'},
    {muc:'vua',ma:'kh-k1',text:'Kế hoạch đang chờ duyệt.',goi_y:'',kh:'k1'},
    {muc:'vua',ma:'ban-nhanviend',text:'NhanvienD có 2 việc chờ.',goi_y:'',ai:'NhanvienD'},
    {muc:'thap',ma:'ghi-1',text:'Đã chép xong sao lưu đêm qua.',goi_y:''}],
  muc_luc:{tong:12,cho_ten:2,muc:{'Hợp đồng':5,'Báo giá':5},loai:['Hợp đồng','Báo giá'],dat_ten:{xong:10,tong:12,con_phut:4},chot:{ngay:'2026-12-02',tong:6,so_ban:2,co_ten:5,cho:1},mau:3,goi:[4,50]},
  so_lay:[{ten:'Hợp đồng A.pdf',ban:'NhanvienD',luc:bay-100,cach:'tu-dong'},{ten:'Báo giá B.xlsx',ban:'NhanvienE',luc:bay-4000,cach:'duoc-duyet'},{ten:'Hồ sơ C.docx',ban:'NhanvienD',luc:bay-90000,cach:'link'}]};
var TL={trang_thai:{tri_thuc:true,claude:true,ai:{so:2,tran:50},toi_da_chon:4,du_lieu:'Dữ liệu mẫu.'},
  danh_muc:{tong:3,ds:[{fid:'f1',ten:'Báo giá Minh Long',chu_tt:'Đã duyệt',n:2,tong:2,luc:'01/12',noi:'Đã duyệt',loai:'Báo giá',trang_thai:'da-duyet'},
    {fid:'f2',ten:'Báo giá An Phát',chu_tt:'Chờ duyệt',n:1,tong:1,luc:'30/11',noi:'Chờ duyệt',loai:'Báo giá',trang_thai:'cho-duyet'},
    {fid:'f3',ten:'Hợp đồng cũ',chu_tt:'Không còn trên Drive',n:3,tong:3,luc:'20/11',noi:'Ngoài ngăn',trang_thai:'mat',mat:'25/11'}]},
  hoi:{answer:'Báo giá mới nhất là 9.200 đồng/kg [A1].',tri_thuc:{xac_minh:true,lan:1,bang_chung:[{ma:'A1',ten:'Báo giá Minh Long',n:2,tong:2,luc:'01/12',drive:'Đã duyệt',trang_thai:'da-duyet',fid:'f1'}],kiem:{dan:['A1']}}},
  lich_su:{ten:'Báo giá Minh Long',fid:'f1',chu_tt:'Đã duyệt',noi:'Đã duyệt',ban:[
    {n:2,tong:2,hien_tai:true,luc:'01/12',thay:'01/12',chu_tt:'Đã duyệt',sha:'ab12',con_ban:true,lich:[{chu_tt:'Đã duyệt',noi:'Đã duyệt',ten:'Báo giá Minh Long',luc:'01/12'}]},
    {n:1,tong:2,luc:'28/11',thay:'28/11',chu_tt:'Chờ duyệt',sha:'cd34',con_ban:true,lich:[{chu_tt:'Chờ duyệt',noi:'Chờ duyệt',ten:'Báo giá Minh Long',luc:'28/11'}]}]},
  doi_chieu:{cu:{n:1,tong:2,luc:'28/11',chu_tt:'Chờ duyệt'},moi:{n:2,tong:2,luc:'01/12',chu_tt:'Đã duyệt'},so_lieu:{doi:[{nhan:'Đơn giá',cu:'9.000',moi:'9.200',don_vi:'đ/kg',pt:'+2,2%'}]},dong:[['-','Đơn giá 9.000'],['+','Đơn giá 9.200']]},
  lay_ban:{msg:'Đã chép phiên bản ra thư mục khôi phục.'}};
window.__lenh=[];window.__S=S;
var goc=window.fetch.bind(window),tra=function(j){return Promise.resolve(new Response(JSON.stringify(j),{status:200,headers:{'Content-Type':'application/json'}}))};
window.fetch=function(u,o){u=String(u);var b=o&&o.body?JSON.parse(o.body):null;
  if(u.indexOf('/api/state')===0)return tra(S);
  if(u==='/api/act'){window.__lenh.push(b);
    if(b.do==='doc_tim')return tra({ds:[{id:7,ten:'Hợp đồng mua phế liệu A',file:'hd-a.pdf',loai:'Hợp đồng',o:'Chung',ngay:'01/12/2026',kb:120,co_ten:true,ban_sao:1}]});
    return tra({msg:'Máy chủ đã nhận lệnh.'})}
  if(u==='/api/ask'){window.__lenh.push(Object.assign({cong:'ask'},b));return tra({answer:'Máy chủ chạy ổn, đồng bộ xong lúc 7:02.'})}
  if(u==='/api/tai-lieu'){window.__lenh.push(Object.assign({cong:'tai-lieu'},b));return tra(TL[b.viec]||{error:'Việc lạ.'})}
  return goc(u,o)};
})();
