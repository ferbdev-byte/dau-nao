// Tiếng của video: nhạc nền tự soạn (hợp âm đệm ấm + giai điệu ngũ cung thưa, 60 nhịp mỗi phút) và tiếng tương tác, đều do bộ tổng hợp
// của trình dựng phim phát ra từ các nốt ghi dưới đây. Không dùng bản thu, bài hát hay mẫu tiếng nào của người khác.
// Nhạc soạn suốt chiều dài phim nên không có điểm lặp bị cắt; ở cảnh chốt (ket) chỉ còn một hợp âm ngân để người không xem đoạn người duyệt dừng êm.
kit.score(function (S, T) {
  S.program('dem', 'pad', { rev: 0.7, gain: -3 });
  S.program('giai', 'ep', { rev: 0.5, gain: -9, bright: 0.3 });
  // tám ô nhịp, mỗi ô 4 giây: Đô, La thứ, Fa, Son, La thứ, Fa, Đô (bè trầm Mi), Son
  const HOP = [['C3', 'G3', 'D4', 'E4'], ['A2', 'E3', 'G3', 'C4'], ['F2', 'C3', 'E3', 'A3'], ['G2', 'D3', 'G3', 'B3'], ['A2', 'E3', 'G3', 'C4'], ['F2', 'C3', 'E3', 'A3'], ['E2', 'C3', 'G3', 'E4'], ['G2', 'D3', 'G3', 'B3']];
  // giai điệu của từng ô: [nốt, giây trong ô, dài]
  const GIAI = [[['E5', 0, 1.5], ['G5', 2, 1], ['D5', 3, 1]], [['C5', 0, 2], ['A4', 2.5, 1.5]], [['A4', 0, 1], ['C5', 1, 1], ['F5', 2, 2]], [['D5', 0, 2], ['B4', 2, 2]],
    [['E5', 0, 1.5], ['C5', 2, 1], ['A4', 3, 1]], [['F5', 0, 2], ['A4', 2.5, 1.5]], [['G4', 0, 1], ['C5', 1, 1], ['E5', 2, 2]], [['D5', 0, 3]]];
  const o = (t0, i, coGiai, nhe) => {
    S.chord('dem', HOP[i % 8], { t: t0, dur: 4.3, vel: nhe ? 30 : 38 });
    if (coGiai) for (const n of GIAI[i % 8]) S.note('giai', n[0], { t: t0 + n[1], dur: n[2], vel: nhe ? 34 : 42 });
  };
  // phần cho mọi người: 30 ô (0 tới 120 giây). Hai ô đầu chỉ có đệm; hai ô 14, 15 nghỉ giai điệu cho đỡ mệt tai.
  for (let i = 0; i < 30; i++) o(i * 4, i, i >= 2 && i !== 14 && i !== 15, false);
  S.chord('dem', HOP[0], { t: T.ket, dur: T.sep - T.ket + 0.4, vel: 30 });      // cảnh chốt: một hợp âm Đô ngân
  S.note('giai', 'E5', { t: T.ket + 0.5, dur: 3, vel: 34 });
  // phần của người duyệt: sáu ô nhẹ hơn, rồi nhỏ dần
  for (let i = 0; i < 6; i++) o(T.sep + i * 4, i, i < 5, true);

  // tiếng tương tác, đặt đúng giây của hình. Giây bấm khớp mảng bam của W.tro trong từng cảnh: sửa cảnh thì sửa ở đây.
  const BAM = { ngan: [24.0], keo: [7.6], nhieu: [2.6, 6.0, 10.2], sau: [8.1, 11.6], loi: [3.1, 6.0, 9.6, 13.2, 15.0] };
  for (const c in BAM) for (const t of BAM[c]) S.fx('click', T[c] + t, { vel: 44 });
  // thả file: file rời con trỏ vào trang (keo 4.7) và vào 1_DangLam (nhieu 7.8, 11.9)
  for (const t of [T.keo + 4.7, T.nhieu + 7.8, T.nhieu + 11.9]) S.fx('pop', t, { vel: 48 });
  // dấu tick: Đã lên Drive, Công ty đã nhận, Bàn Việc tự thấy thư mục, Có mạng lại
  for (const t of [T.keo + 13.5, T.keo + 17.0, T.loi + 15.3, T.loi + 19.0]) S.fx('ding', t, { vel: 44 });
  // sang chương
  for (const c of ['ngan', 'keo', 'sau', 'loi', 'ket', 'sep']) S.fx('whoosh', T[c], { dur: 0.45, vel: 34 });
  S.master({ gain: -17, fadeOut: 3 });
});
