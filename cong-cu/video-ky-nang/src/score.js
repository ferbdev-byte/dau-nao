// Tiếng của video, cùng cách với video bỏ file (B74): nhạc nền tự soạn (hợp âm đệm ấm + giai điệu ngũ cung thưa, 60 nhịp mỗi phút) và tiếng tương tác,
// đều do bộ tổng hợp của trình dựng phim phát ra từ các nốt ghi dưới đây. Không dùng bản thu, bài hát hay mẫu tiếng nào của người khác.
// Cảnh chốt (ket) chỉ còn một hợp âm ngân để người không xem đoạn người duyệt dừng êm.
kit.score(function (S, T) {
  S.program('dem', 'pad', { rev: 0.7, gain: -3 });
  S.program('giai', 'ep', { rev: 0.5, gain: -9, bright: 0.3 });
  // tám ô nhịp, mỗi ô 4 giây: Đô, La thứ, Fa, Son, La thứ, Fa, Đô (bè trầm Mi), Son
  const HOP = [['C3', 'G3', 'D4', 'E4'], ['A2', 'E3', 'G3', 'C4'], ['F2', 'C3', 'E3', 'A3'], ['G2', 'D3', 'G3', 'B3'], ['A2', 'E3', 'G3', 'C4'], ['F2', 'C3', 'E3', 'A3'], ['E2', 'C3', 'G3', 'E4'], ['G2', 'D3', 'G3', 'B3']];
  // giai điệu của từng ô: [nốt, giây trong ô, dài]
  const GIAI = [[['E5', 0, 1.5], ['G5', 2, 1], ['D5', 3, 1]], [['C5', 0, 2], ['A4', 2.5, 1.5]], [['A4', 0, 1], ['C5', 1, 1], ['F5', 2, 2]], [['D5', 0, 2], ['B4', 2, 2]],
    [['E5', 0, 1.5], ['C5', 2, 1], ['A4', 3, 1]], [['F5', 0, 2], ['A4', 2.5, 1.5]], [['G4', 0, 1], ['C5', 1, 1], ['E5', 2, 2]], [['D5', 0, 3]]];
  // một ô bắt đầu ở t0, không vượt quá het (ô cuối của mỗi phần ngắn lại)
  const o = (t0, i, coGiai, nhe, het) => {
    S.chord('dem', HOP[i % 8], { t: t0, dur: Math.min(4.3, het - t0 + 0.3), vel: nhe ? 30 : 38 });
    if (coGiai) for (const n of GIAI[i % 8]) if (t0 + n[1] < het - 0.5) S.note('giai', n[0], { t: t0 + n[1], dur: Math.min(n[2], het - t0 - n[1]), vel: nhe ? 34 : 42 });
  };
  // phần cho mọi người (0 tới cảnh chốt). Hai ô đầu chỉ có đệm; cứ sau 14 ô nghỉ giai điệu hai ô cho đỡ mệt tai.
  for (let i = 0; i * 4 < T.ket; i++) o(i * 4, i, i >= 2 && i % 16 !== 14 && i % 16 !== 15, false, T.ket);
  S.chord('dem', HOP[0], { t: T.ket, dur: T.sep - T.ket + 0.4, vel: 30 });      // cảnh chốt: một hợp âm Đô ngân
  S.note('giai', 'E5', { t: T.ket + 0.5, dur: 3, vel: 34 });
  // phần của người duyệt: các ô nhẹ hơn, rồi nhỏ dần
  for (let i = 0; i * 4 < 30; i++) o(T.sep + i * 4, i, i < 7, true, T.sep + 30);

  // tiếng tương tác, đặt đúng giây của hình. Giây bấm khớp mảng bấm của W.tro trong từng cảnh: sửa cảnh thì sửa ở đây.
  const BAM = { the: [22.0], tha: [6.4], noi: [15.4, 21.6], kho: [7.8, 16.4], sep: [7.2, 22.8, 26.6] };
  for (const c in BAM) for (const t of BAM[c]) S.fx('click', T[c] + t, { vel: 44 });
  S.fx('pop', T.tha + 3.7, { vel: 48 });                                         // thư mục kỹ năng rơi vào ô thả
  // dấu tick: kết quả thả hiện, kỹ năng đã kéo về hiện ở thẻ Công ty, sếp đã duyệt, đã gỡ khỏi kho
  for (const t of [T.tha + 19.4, T.kho + 20.2, T.sep + 7.6, T.sep + 27.0]) S.fx('ding', t, { vel: 44 });
  for (const c of ['the', 'tha', 'noi', 'kho', 'loi', 'ket', 'sep']) S.fx('whoosh', T[c], { dur: 0.45, vel: 34 });   // sang chương
  S.master({ gain: -17, fadeOut: 3 });
});
