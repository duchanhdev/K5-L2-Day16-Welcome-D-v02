# Báo cáo chạy - Đề D

- 109 ảnh, 24 cảnh thật (video). Phương pháp đề xuất: `P2_dinov2` -> 23 cụm.
- Ngưỡng (chọn trên dev): {'P1': 14.0, 'P2': 0.18, 'P3': [0.0, 0.18]} · F1 dev: {'P1_phash': 0.956043956043956, 'P2_dinov2': 1.0, 'P3_phash_hoac_dinov2': 1.0}
- Tổng thiếu nếu đếm ẢNH: 32 · nếu đếm CẢNH: **34**
- Ô bị che: **m1_ngay_mua** · Ô trống: m1_ngay_suong, m1_dem_suong, m2_ben_it, m2_ben_mot_phan, m2_ben_nang, m2_sau_it, m2_sau_mot_phan, m2_sau_nang
- Cặp đã kiểm bằng mắt: 40/40 · precision trong mẫu: 13/27 = 0.481 · bỏ sót trong mẫu: 0/13 = 0.000
- Nhãn mắt khớp giả định "cùng video = gần trùng": 38/40 = 0.950 · cảnh có nhãn che khuất: 24/24

## So sánh phương pháp
Cặp: tập TEST (12 video chưa dùng để chọn ngưỡng) và TOÀN BỘ (gồm cặp xuyên dev-test - nơi lộ ra gộp sai giữa 2 tập).
Kết luận ô: 15 ô của 2 ma trận.

| phuong_phap | so_cum_toan_bo | precision_test | recall_test | f1_test | precision_toan_bo | recall_toan_bo | cum_gop_sai_toan_bo | canh_bi_tach_toan_bo | ket_luan_o_dung |
|---|---|---|---|---|---|---|---|---|---|
| B0_dem_anh | 109 | 0/0 | 0/108 = 0.000 | 0 | 0/0 | 0/203 = 0.000 | 0 | 24 | 14/15 = 0.933 |
| B1_md5 | 109 | 0/0 | 0/108 = 0.000 | 0 | 0/0 | 0/203 = 0.000 | 0 | 24 | 14/15 = 0.933 |
| P1_phash | 25 | 108/108 = 1.000 | 108/108 = 1.000 | 1 | 195/207 = 0.942 | 195/203 = 0.961 | 1 | 1 | 15/15 = 1.000 |
| P2_dinov2 | 23 | 108/108 = 1.000 | 108/108 = 1.000 | 1 | 203/218 = 0.931 | 203/203 = 1.000 | 1 | 0 | 15/15 = 1.000 |
| P3_phash_hoac_dinov2 | 23 | 108/108 = 1.000 | 108/108 = 1.000 | 1 | 203/218 = 0.931 | 203/203 = 1.000 | 1 | 0 | 15/15 = 1.000 |
| A1_phash_cung_video (dùng đáp án) | 26 | 108/108 = 1.000 | 108/108 = 1.000 | 1 | 195/195 = 1.000 | 195/203 = 0.961 | 0 | 1 | 15/15 = 1.000 |

## Ma trận 1 - Thời điểm × Thời tiết
| cell_id | target | n_anh | n_canh | n_cum_thuat_toan | thieu_neu_dem_anh | thieu_neu_dem_canh | ket_luan_neu_dem_anh | ket_luan | ket_luan_thuat_toan |
|---|---|---|---|---|---|---|---|---|---|
| m1_ngay_quang | 3 | 24 | 6 | 6 | 0 | 0 | du | du | du |
| m1_ngay_mua | 4 | 9 | 2 | 2 | 0 | 2 | du | bi_che | bi_che |
| m1_ngay_suong | 4 | 0 | 0 | 0 | 4 | 4 | trong | trong | trong |
| m1_dem_quang | 4 | 36 | 8 | 7 | 0 | 0 | du | du | du |
| m1_dem_mua | 4 | 20 | 4 | 4 | 0 | 0 | du | du | du |
| m1_dem_suong | 4 | 0 | 0 | 0 | 4 | 4 | trong | trong | trong |
| unknown |  | 20 | 4 | 4 |  |  |  |  |  |

## Ma trận 2 - Góc camera × Mức che khuất
| cell_id | target | n_anh | n_canh | n_cum_thuat_toan | thieu_neu_dem_anh | thieu_neu_dem_canh | ket_luan_neu_dem_anh | ket_luan | ket_luan_thuat_toan |
|---|---|---|---|---|---|---|---|---|---|
| m2_truoc_it | 3 | 22 | 5 | 5 | 0 | 0 | du | du | du |
| m2_truoc_mot_phan | 3 | 47 | 11 | 11 | 0 | 0 | du | du | du |
| m2_truoc_nang | 4 | 40 | 8 | 8 | 0 | 0 | du | du | du |
| m2_ben_it | 4 | 0 | 0 | 0 | 4 | 4 | trong | trong | trong |
| m2_ben_mot_phan | 4 | 0 | 0 | 0 | 4 | 4 | trong | trong | trong |
| m2_ben_nang | 4 | 0 | 0 | 0 | 4 | 4 | trong | trong | trong |
| m2_sau_it | 4 | 0 | 0 | 0 | 4 | 4 | trong | trong | trong |
| m2_sau_mot_phan | 4 | 0 | 0 | 0 | 4 | 4 | trong | trong | trong |
| m2_sau_nang | 4 | 0 | 0 | 0 | 4 | 4 | trong | trong | trong |

## Kế hoạch thu bù
| cell_id | target | n_anh | n_canh | ket_luan | uu_tien | can_them_canh | so_chuyen_moi_toi_thieu | huong_dan |
|---|---|---|---|---|---|---|---|---|
| m1_ngay_suong | 4 | 0 | 0 | trống | 1 | 4 | 4 | Thu 4 cảnh mới từ 4 chuyến xe KHÁC (tối đa 1 cảnh/chuyến), mỗi cảnh 1 chuỗi khung ngắn; không thu thêm khung từ video đã có. |
| m1_dem_suong | 4 | 0 | 0 | trống | 1 | 4 | 4 | Thu 4 cảnh mới từ 4 chuyến xe KHÁC (tối đa 1 cảnh/chuyến), mỗi cảnh 1 chuỗi khung ngắn; không thu thêm khung từ video đã có. |
| m2_ben_it | 4 | 0 | 0 | trống | 1 | 4 | 4 | Thu 4 cảnh mới từ 4 chuyến xe KHÁC (tối đa 1 cảnh/chuyến), mỗi cảnh 1 chuỗi khung ngắn; không thu thêm khung từ video đã có. |
| m2_ben_mot_phan | 4 | 0 | 0 | trống | 1 | 4 | 4 | Thu 4 cảnh mới từ 4 chuyến xe KHÁC (tối đa 1 cảnh/chuyến), mỗi cảnh 1 chuỗi khung ngắn; không thu thêm khung từ video đã có. |
| m2_ben_nang | 4 | 0 | 0 | trống | 1 | 4 | 4 | Thu 4 cảnh mới từ 4 chuyến xe KHÁC (tối đa 1 cảnh/chuyến), mỗi cảnh 1 chuỗi khung ngắn; không thu thêm khung từ video đã có. |
| m2_sau_it | 4 | 0 | 0 | trống | 1 | 4 | 4 | Thu 4 cảnh mới từ 4 chuyến xe KHÁC (tối đa 1 cảnh/chuyến), mỗi cảnh 1 chuỗi khung ngắn; không thu thêm khung từ video đã có. |
| m2_sau_mot_phan | 4 | 0 | 0 | trống | 1 | 4 | 4 | Thu 4 cảnh mới từ 4 chuyến xe KHÁC (tối đa 1 cảnh/chuyến), mỗi cảnh 1 chuỗi khung ngắn; không thu thêm khung từ video đã có. |
| m2_sau_nang | 4 | 0 | 0 | trống | 1 | 4 | 4 | Thu 4 cảnh mới từ 4 chuyến xe KHÁC (tối đa 1 cảnh/chuyến), mỗi cảnh 1 chuỗi khung ngắn; không thu thêm khung từ video đã có. |
| m1_ngay_mua | 4 | 9 | 2 | bị che | 2 | 2 | 2 | Thu 2 cảnh mới từ 2 chuyến xe KHÁC (tối đa 1 cảnh/chuyến), mỗi cảnh 1 chuỗi khung ngắn; không thu thêm khung từ video đã có. |

## Mẫu kiểm bằng mắt theo tầng
| stratum | selection | so_cap_da_kiem | gan_trung_that | thuat_toan_gop |
|---|---|---|---|---|
| da_gop | ngau_nhien_doi_chung | 3 | 2 | 3 |
| da_gop | uu_tien_dinov2 | 7 | 2 | 7 |
| khac_video_giong_nhau | ngau_nhien_doi_chung | 3 | 0 | 0 |
| khac_video_giong_nhau | uu_tien_dinov2 | 7 | 0 | 7 |
| sat_nguong_chua_gop | ngau_nhien_doi_chung | 3 | 0 | 0 |
| sat_nguong_chua_gop | uu_tien_dinov2 | 7 | 0 | 0 |
| xa_nhat_trong_cum | ngau_nhien_doi_chung | 3 | 3 | 3 |
| xa_nhat_trong_cum | uu_tien_dinov2 | 7 | 6 | 7 |

## Độ đồng thuận người kiểm
Cặp ảnh:
Chưa có >= 2 người kiểm.

Che khuất:
Chưa có >= 2 người kiểm.

Hình: coverage_m1.png, coverage_m2.png, threshold_dev.png · Cặp: pairs_review_full.csv, pair_sheets/
