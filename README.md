# Day 16 · Đề D · Tìm lỗ hổng độ phủ do ảnh gần trùng

So sánh số ảnh trước khi gộp với số cảnh khác nhau sau khi gộp. Tìm các điều kiện còn thiếu và đề xuất thu bù. Đây là bài làm theo nhóm.

## Nhóm nộp bài

- Mã nhóm: `2A202603344`

| Họ tên | MSSV |
| --- | --- |
| Nguyễn Đức Hạnh | 2A202603344 |
| Nguyễn Tiến Thịnh | 2A202603354 |
| Hoàng Mạnh Hùng | 2A202604046 |

## Nộp bài theo 4 bước

1. Sao chép cả thư mục mẫu của đề D. Giữ nguyên tên tệp và tiêu đề cột CSV.
2. Mở `submission.json`. Điền mã nhóm vào `group_id` và cấu hình thử nghiệm vào mục `protocol`. Giữ nguyên `schema` và `track`. Đổi `status` thành `completed` nếu đã hoàn thành, hoặc `partial` nếu nộp phần đã làm. Với bài chạy lỗi, ghi bước lỗi, log và hướng sửa trong báo cáo.
3. Điền `data_manifest.csv` và các bảng trong `evidence/` rồi lưu CSV dạng UTF-8. Hoàn thành phần **Khung báo cáo nộp bài** bên dưới.
4. Chuẩn bị một link repo hoặc notebook mà người chấm có quyền xem. Đặt README, JSON và CSV cùng bài nộp. Nếu dùng notebook, đính kèm hoặc liên kết tới các tệp minh chứng từ notebook. Xem thông báo của Lab Coach về kênh nộp, thời hạn và ai cần gửi link.

## Cách làm và ghi kết quả

- Khai báo các trục trong `protocol.coverage_axes`, ví dụ thời điểm × thời tiết. Trong `evidence/quota.csv`, mỗi dòng ghi một ô cần đo (`cell_id`) và số cảnh mục tiêu (`target`, số nguyên dương). Giữ cả ô có chỉ tiêu nhưng chưa có ảnh.
- Trong `evidence/observations.csv`, điền một dòng cho mỗi cặp mẫu và ô. Ghi `cell_id=unknown` nếu chưa biết điều kiện, hoặc `scene_id=unknown` nếu chưa biết cảnh. Đặt chỉ tiêu cho các ô đã định nghĩa.
- Dùng `scene_basis=verified` khi đã xác minh cảnh. Khi cả `scene_id` và `group_id` của manifest cùng chỉ một cảnh, dùng cùng mã. Dùng `scene_basis=estimate` nếu chỉ có cụm ảnh ước lượng và nêu giới hạn.
- Trong `evidence/pairs.csv`, `grouped` cho biết thuật toán đã gộp cặp hay chưa. `near_duplicate` cho biết kết quả kiểm bằng mắt. Một ca gộp sai có `grouped=true` và `near_duplicate=false`. Nếu chưa gặp ca này, ghi số cặp đã kiểm và giới hạn.
- Báo số ảnh trước gộp, số cảnh sau gộp, số cảnh thiếu từng ô và kế hoạch thu bù. Nếu một cảnh thuộc nhiều ô, tổng thiếu tính theo lượt cảnh trong ô.

## Các cột dễ nhầm

| Trường | Cách điền |
| --- | --- |
| `group_id` | Trong `submission.json` là mã **nhóm học viên**. Trong `data_manifest.csv` là mã **cảnh, chuyến, phiên thu hoặc người tham gia** dùng để gom mẫu liên quan. Dùng `unknown` khi chưa xác định. |
| `sample_id`, `source_item_id` | `sample_id` là mã nhóm đặt để nối manifest với các bảng minh chứng. `source_item_id` là mã mẫu tại nguồn. |
| `role` | `train` = huấn luyện, `dev` = phát triển, `pool` = kho ứng viên hoặc nguồn đang phân tích, `test` = kiểm tra độc lập, `excluded` = loại khỏi thử nghiệm. Tách các nhóm mẫu liên quan khi chúng thuộc những tập cần độc lập. |
| Quyền sử dụng | Ghi nguồn, URL, giấy phép hoặc điều khoản dùng, mục đích dùng, ngày và người kiểm quyền. `rights_status` dùng `allowed`, `review` hoặc `blocked`. `share_allowed` dùng `yes`, `no` hoặc `review`. Đưa mẫu chưa rõ quyền dùng vào `excluded`. Chỉ chia sẻ tư liệu gốc khi có quyền chia sẻ. |
| `seed`, `reference` | `seed` là số nguyên để có thể lặp lại lựa chọn ngẫu nhiên. Dùng `null` cho cách chạy tất định. `reference` ghi vị trí bằng chứng đã kiểm trong báo cáo hoặc tệp được phép chia sẻ. Các cờ trong CSV dùng `true` hoặc `false`. |

## Ví dụ điền mẫu

Các ID, số liệu và nguồn dưới đây là dữ liệu giả lập. Khi nộp, thay bằng dữ liệu của nhóm.

`submission.json`

```json
{
  "schema": "day16-codex-v1",
  "group_id": "NHOM-DEMO",
  "track": "D",
  "status": "completed",
  "protocol": {
    "pool": "kho-demo-v1",
    "evaluation_unit": "scene",
    "baseline": {
      "name": "Đếm ảnh trước khi gộp",
      "seed": null
    },
    "proposed": {
      "name": "Đếm cảnh sau khi gộp",
      "seed": null
    },
    "split_rule": "So sánh hai cách đếm trên cùng tập ảnh và cùng các ô.",
    "verification_rule": "Đối chiếu mã cảnh và xem lại cặp ảnh gần trùng.",
    "scene_basis": "verified",
    "coverage_axes": [
      "thoi_diem",
      "thoi_tiet"
    ],
    "grouping_rule": "Dùng mã cảnh đã xác minh để gộp."
  }
}
```

`data_manifest.csv` minh họa một dòng. Thêm một dòng cho mỗi mẫu dùng trong các bảng minh chứng.

```csv
sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id
img-01,DuLieuDemo,https://example.org/day16-demo,v1,goc-01,2026-11-29,Giay-phep-demo,allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,scene-01
```

`evidence/quota.csv`

```csv
cell_id,target
dem_mua,2
dem_suong,1
```

`evidence/observations.csv`

```csv
sample_id,cell_id,scene_id
img-01,dem_mua,scene-01
img-02,dem_mua,scene-01
img-03,unknown,unknown
```

`evidence/pairs.csv`

```csv
left_id,right_id,grouped,near_duplicate,reference
img-01,img-02,true,true,README.md
```

Ô `dem_mua` có 2 ảnh thuộc 1 cảnh, còn thiếu 1 cảnh. Ô `dem_suong` có 0 ảnh, còn thiếu 1 cảnh. `unknown` được báo riêng.

## Cấu trúc và cách chạy

```
config.yaml            # mọi quyết định đã chốt: trục, ánh xạ nhãn, chỉ tiêu, lưới ngưỡng, seed, manifest
data/                  # 109 khung BDD100K MOT val + metadata.csv (scene_id = mã video)
nearcov/
  data.py              # GĐ1: nạp dữ liệu, chia dev/test theo video, gán ô 2 ma trận, quota
  features.py          # GĐ2: MD5, pHash 64 bit, DINOv2 ViT-S/14 (cache trong artifacts/cache/)
  evaluate.py          # GĐ2/4: chọn ngưỡng trên dev (F1 theo cặp), precision/recall theo cặp
  grouping.py          # GĐ3: đồ thị gần trùng -> thành phần liên thông; 6 phương pháp
  coverage.py          # GĐ3/4: ma trận trước/sau, kết luận ô, kế hoạch thu bù
  sampling.py          # GĐ4: 40 cặp kiểm bằng mắt, 4 tầng, lọc trước bằng DINOv2 + đối chứng ngẫu nhiên
  labels.py            # GĐ4: gộp nhãn nhiều người kiểm, Cohen's kappa, chốt tranh chấp
  report.py            # hình + xuất data_manifest.csv, evidence/*.csv, submission.json
  __main__.py          # lệnh chạy: prepare | report | all
labeling_app.py        # ứng dụng Streamlit gán nhãn (kiểm mù)
artifacts/             # ngưỡng, cụm, 40 cặp cần kiểm, danh sách cảnh (do prepare sinh)
labels/                # nhãn của từng người kiểm (do ứng dụng sinh)
reports/               # summary.md, bảng, hình, pair_sheets/ (do report sinh)
tests/test_core.py     # 9 kiểm thử
```

```powershell
python -m venv --system-site-packages .venv      # dùng lại torch có sẵn nếu máy đã cài
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m unittest discover -s tests              # 9 test
python -m nearcov prepare                         # đặc trưng, chia dev/test, chọn ngưỡng, gộp, chọn 40 cặp
streamlit run labeling_app.py                     # MỖI thành viên: nhập tên, gán nhãn tab 1 + tab 2
python -m nearcov report                          # ma trận trước/sau, kiểm chứng, thu bù, xuất tệp nộp bài
```

## Khung báo cáo nộp bài

> Số liệu dưới đây lấy từ lần chạy ngày 2026-11-30, sau khi Thịnh Nguyễn gán xong 40 cặp và 24 cảnh. Chi tiết trong `reports/summary.md`. Hiện mới có **1 người kiểm**, nên chưa tính được kappa.

### Vấn đề và nghiên cứu

- **Câu hỏi nghiên cứu**: Sau khi gộp ảnh gần trùng và đếm theo cảnh, những ô điều kiện nào thực sự chưa đạt chỉ tiêu? Đếm theo ảnh che giấu bao nhiêu lỗ hổng?
- **Giả thuyết**:
  - **H1**: Đếm ảnh báo "đủ" ở những ô thực ra thiếu cảnh.
  - **H2**: Một kỹ thuật phát hiện ảnh gần trùng, với ngưỡng chốt trên tập dev, gộp đúng các khung cùng video.
- **Đơn vị đếm**: cảnh. Một cảnh là một video, tức một chuỗi khung liên tiếp khoảng 1 giây.
- **Hai ma trận độ phủ**:
  - **M1, Thời điểm × Thời tiết**: `ngay`, `dem` × `quang`, `mua`, `suong`. Gán nhãn gốc BDD100K như sau: chạng vạng → Đêm (thiếu sáng); u ám và ít mây → Quang (không mưa); tuyết → `unknown`.
  - **M2, Góc camera × Mức che khuất**: `truoc`, `ben`, `sau` × `it` (< 30%), `mot_phan` (30–70%), `nang` (> 70% hoặc xe dày đặc).
- **Chỉ tiêu**: 4 cảnh/ô cho điều kiện khó (Đêm, Mưa, Sương, che Nặng, góc Bên, góc Sau); 3 cảnh/ô cho `m1_ngay_quang`, `m2_truoc_it`, `m2_truoc_mot_phan`. Chỉ tiêu đặt theo mức rủi ro. Lưu ý: nhóm đã biết phân bố dữ liệu từ trước khi đặt chỉ tiêu.
- **Tài liệu đã đọc**: FiftyOne Similarity / Brain [R10][R11]; DINOv2 (Oquab và cộng sự, 2023; slide có nhắc DINOv3 [R04][R05]); tài liệu `imagehash` (pHash = DCT 32×32 → 8×8 tần số thấp → 64 bit).
- **Lý do chọn phương pháp**: MD5 làm đối chứng cho ảnh trùng y hệt. pHash rẻ, chịu được nén và dịch chuyển nhỏ. DINOv2 là embedding tự giám sát, nắm được nội dung cảnh. Kết hợp "HOẶC" để thử xem gộp hai tín hiệu có tăng recall không.

### Dữ liệu và quyền sử dụng

- **Nguồn**: BDD100K MOT 2020, tập val, qua bản đóng gói `dronefreak/BDD100K-MOT` trên Hugging Face. Nhãn thời điểm và thời tiết lấy từ `dgural/bdd100k`.
- **Quy mô**: 24 video. Mỗi video lấy 3–6 khung liên tiếp ở 5 khung/giây, tổng **109 ảnh**. Mỗi tổ hợp nhãn gốc có 2 video.
- **Chia tập**: chia **theo video** thành 12 dev / 12 test (53 / 56 ảnh, seed 16), phân tầng theo tổ hợp (timeofday, weather) để hai tập có cùng phân bố. Cột `role` trong manifest ghi `dev` hoặc `test`.
- **Giới hạn của dữ liệu**:
  - Bộ dữ liệu được chọn cân bằng có chủ đích.
  - Toàn bộ là camera trước.
  - Không có ảnh sương mù.
  - 4 video có tuyết nằm ở ô `unknown` của M1.
  - Nhãn điều kiện được gán theo video, không theo từng khung.
- **Quyền sử dụng**:
  - BDD100K License: chỉ dùng cho giáo dục và nghiên cứu, phi thương mại.
  - Trọng số DINOv2: Apache-2.0.
  - Người kiểm quyền: Nguyễn Tiến Thịnh (2026-11-30). Ảnh đang được commit trong repo, nên `share_allowed = review` cho tới khi xác nhận BDD100K cho phép phân phối lại.

### Cài đặt và chạy lại

- **Phiên bản đã chạy**: Python 3.15.2, torch 2.15.0+cpu, torchvision 0.29.2, streamlit 1.67.0, pandas 3.1.1, scikit-learn 1.9.1, ImageHash 4.3.2.
- **Lệnh**: xem mục "Cấu trúc và cách chạy" ở trên.
- **Tất định**: mọi bước đều tất định (seed 16 cho chia tập và chọn cặp).
- **DINOv2**: tải qua `torch.hub` (`facebookresearch/dinov2`, khoảng 85 MB) ở lần chạy đầu.
- **Bước demo**: chạy `python -m nearcov report` rồi mở `reports/coverage_m1.png`.

### Đối chứng và kết quả

**Chọn ngưỡng trên tập dev** (`reports/threshold_dev.png`):

| Phương pháp | Ngưỡng chọn | F1 dev |
|---|---|---|
| P1 pHash | Hamming ≤ 14 | 0.956 |
| P2 DINOv2 | cosine distance ≤ 0.18 | 1.000 |
| P3 pHash HOẶC DINOv2 | pHash ≤ 0, DINOv2 ≤ 0.18 | 1.000 (thực chất là P2) |

Phương pháp đề xuất: **P2 DINOv2**.

**So sánh phương pháp** (`reports/method_comparison.csv`):

| Phương pháp | Số cụm (24 cảnh thật) | Precision test | Precision toàn bộ | Recall toàn bộ | Kết luận ô đúng |
|---|---|---|---|---|---|
| B0 Đếm ảnh | 109 | n/a | n/a | 0/203 | 14/15 |
| B1 MD5 | 109 | n/a | n/a | 0/203 | 14/15 |
| P1 pHash | 25 | 108/108 | 195/207 = 0.942 | 195/203 = 0.961 | 15/15 |
| **P2 DINOv2** | **23** | 108/108 | **203/218 = 0.931** | **203/203** | **15/15** |
| P3 HOẶC | 23 | 108/108 | 203/218 = 0.931 | 203/203 | 15/15 |
| A1 pHash + cùng video *(dùng đáp án)* | 26 | 108/108 | 195/195 | 195/203 = 0.961 | 15/15 |

"Toàn bộ" tính cả các cặp nằm vắt qua dev và test. Đây là nơi lộ ra các ca gộp sai mà riêng tập test không thấy.

**M1, Thời điểm × Thời tiết** (`reports/coverage_m1.png`). Ô có ghi chỉ tiêu ở dạng "4": chỉ tiêu 4 cảnh.

| Ô | Chỉ tiêu | Ảnh | Cảnh (đã xác minh) | Cụm (P2) | Đếm ảnh thì | Đếm cảnh thì |
|---|---|---|---|---|---|---|
| ngay_quang | 3 | 24 | 6 | 6 | đủ | đủ |
| **ngay_mua** | 4 | 9 | **2** | 2 | đủ | **bị che, thiếu 2** |
| ngay_suong | 4 | 0 | 0 | 0 | trống | trống, thiếu 4 |
| dem_quang | 4 | 36 | 8 | 7 | đủ | đủ |
| dem_mua | 4 | 20 | 4 | 4 | đủ | đủ |
| dem_suong | 4 | 0 | 0 | 0 | trống | trống, thiếu 4 |
| unknown (tuyết) | n/a | 20 | 4 | 4 | báo riêng | |

- **109 ảnh trước khi gộp → 24 cảnh** (P2 tìm ra 23 cụm).
- **M1**: tổng thiếu nếu đếm ảnh là 8, nếu đếm cảnh là **10**. **H1 đúng**: B0 đếm ảnh kết luận sai ô `ngay_mua`.

**M2, Góc camera × Mức che khuất** (`reports/coverage_m2.png`; mức che khuất gán bằng mắt cho 24/24 cảnh):

| Ô | Chỉ tiêu | Ảnh | Cảnh | Cụm (P2) | Kết luận |
|---|---|---|---|---|---|
| truoc_it | 3 | 22 | 5 | 5 | đủ |
| truoc_mot_phan | 3 | 47 | 11 | 11 | đủ |
| truoc_nang | 4 | 40 | 8 | 8 | đủ |
| ben_it, ben_mot_phan, ben_nang | 4 mỗi ô | 0 | 0 | 0 | trống, thiếu 4 mỗi ô |
| sau_it, sau_mot_phan, sau_nang | 4 mỗi ô | 0 | 0 | 0 | trống, thiếu 4 mỗi ô |

- **Tổng cả 2 ma trận**: thiếu **32** nếu đếm ảnh, **34** nếu đếm cảnh.
- **Kết luận theo ô**: đếm ảnh (B0) đúng 14/15 ô; P1, P2, P3 đúng 15/15 ô.

**Kế hoạch thu bù** (`reports/collection_plan.csv`), mỗi cảnh mới phải từ một chuyến mới:
1. **Ưu tiên 1, ô trống**:
   - `ngay_suong` và `dem_suong`: mỗi ô 4 cảnh.
   - 6 ô góc Bên và góc Sau: mỗi ô 4 cảnh, tức 24 cảnh. Cần lắp thêm camera bên và camera sau.
2. **Ưu tiên 2, ô bị che**: `ngay_mua` cần thêm 2 cảnh từ 2 chuyến mới. Hiện ô này chỉ có 2 video.
3. Các ô `truoc_*` của M2 đã đủ chỉ tiêu.

**Kiểm bằng mắt** (`evidence/pairs.csv`, 40/40 cặp, người kiểm: Thịnh Nguyễn, kiểm mù):

| Tầng | Cặp ưu tiên theo DINOv2: gần trùng thật / máy gộp | Cặp ngẫu nhiên đối chứng: gần trùng thật / máy gộp |
|---|---|---|
| Cặp xa nhất trong cụm | 6/7 · 7/7 | 3/3 · 3/3 |
| Cặp đã gộp | 2/7 · 7/7 | 2/3 · 3/3 |
| Cặp chưa gộp, giống nhất | 0/7 · 0/7 | 0/3 · 0/3 |
| Cặp khác video, giống nhất | 0/7 · 7/7 | 0/3 · 0/3 |

- **Cặp đã gộp**: 13/27 là gần trùng thật. Con số thấp vì bước lọc trước **cố tình đưa vào cả 12 cặp khác video mà P2 vẫn gộp**, và người kiểm chấm "Không" cả 12/12. Như vậy kiểm bằng mắt **xác nhận** ca gộp sai 2 video đêm. Nếu chỉ xét cặp cùng video thì 13/15 là gần trùng.
- **Vì sao không dùng 13/27 làm precision chung**: mẫu đã lọc trước nên bị lệch. Ước lượng không lệch là 203/218 = 0.931 (tính theo đáp án trên toàn bộ cặp).
- **Bỏ sót**: 0/13 cặp chưa gộp là gần trùng.
- **Khớp với giả định "cùng video = gần trùng"**: 38/40. Hai cặp lệch là P22 và P32, xem mục Phân tích lỗi.

### Phân tích lỗi và bước tiếp theo

1. **P2 DINOv2 gộp sai 2 video ban đêm ở phố** (`b2505382-de5238f0` và `b251b746-00138418`, cùng ô `dem_quang`): 8 cảnh thành 7 cụm.
   - Nguyên nhân: ảnh đêm tối, nhiều đèn, bố cục phố giống nhau, nên embedding sát nhau.
   - Ca này nối một video dev với một video test, nên **chỉ số trên test (108/108) không thấy**. Đây là lý do báo cáo có thêm cột "toàn bộ".
   - Kết luận ô không đổi, vì 7 cụm vẫn ≥ 4.
2. **P1 pHash gộp nhầm** một video đường cao tốc trời mưa (`b2156f8e-72e1547c`) với một video phố ít mây (`b23493b1-3200de1c`). pHash cũng **tách** video ban đêm có tuyết `b255cd6c-5ccba454` thành 3 cụm.
3. **Hai tập khoảng cách chồng lấn nhau**: với pHash, cặp cùng video lệch tới 28 bit, còn cặp khác video có cặp chỉ lệch 14 bit. Với DINOv2, vùng chồng lấn là 0.161–0.249. Vì vậy **không có ngưỡng nào hoàn hảo**.
4. **P3 kết hợp "HOẶC" không thêm giá trị**: ngưỡng pHash tốt nhất là 0, nên P3 thực chất là P2.
5. **Camera tự chỉnh độ sáng** (P32, `reports/pair_sheets/P32_*.jpg`): cùng video, cùng đoạn đường, cùng xe phía trước, nhưng một khung tối hẳn và một khung sáng hẳn. Người kiểm chấm "Không gần trùng", trong khi đáp án theo video là cùng cảnh.
   - Đây là điểm mơ hồ của định nghĩa: "gần trùng" theo nghĩa nhìn thấy khác với "cùng cảnh" theo nghĩa vật lý.
   - Hai thuật toán vẫn gộp đúng cặp này (pHash 14, DINOv2 0.21, nằm sát ngưỡng).
6. **Có thể là lỗi gán nhãn** (P22): hai khung cách nhau 0,4 giây, cùng taxi, cùng ngã tư (pHash 8, DINOv2 0.03), nhưng bị chấm "Không". Cần người kiểm thứ hai xem lại. Đây cũng là lý do nên có 2 người kiểm và tính kappa.
7. **Hạn chế của thiết kế**:
   - 24 cảnh là ít, mỗi tập dev/test chỉ có 12 video.
   - Bộ dữ liệu được chọn cân bằng.
   - Nhãn che khuất và nhãn cặp hiện do **1 người** gán, nên chưa đo được độ đồng thuận.
   - Tuyết không thuộc trục nào nên nằm ở `unknown`.
8. **Bước tiếp theo**:
   - Thêm người kiểm thứ hai (mở ứng dụng, nhập tên khác) để tính kappa và xem lại P22.
   - Thử chặn gộp đêm-đêm bằng ngưỡng riêng cho ảnh tối, hoặc ràng buộc thời gian chụp.
   - Thu bù theo kế hoạch.

### Demo và đóng góp

| Thành viên | Việc | Minh chứng |
|---|---|---|
| Nguyễn Đức Hạnh | Thu thập dữ liệu BDD100K MOT (24 video, 109 ảnh) | `data/`, lịch sử commit |
| Nguyễn Tiến Thịnh | Kiểm bằng mắt 40 cặp ảnh và mức che khuất của 24 cảnh (kiểm mù) | `labels/pairs_Th_nh_Nguy_n.csv`, `labels/occlusion_Th_nh_Nguy_n.csv` |
| Hoàng Mạnh Hùng | TODO (gợi ý: người kiểm 2, thống nhất tranh chấp) | `labels/*_final.csv`, kappa trong `reports/summary.md` |
| Cả nhóm | Chốt định nghĩa và quyết định 4 giai đoạn, phân tích lỗi | `config.yaml`, README |

Bước demo:
1. Chạy `python -m nearcov report` và mở `reports/coverage_m1.png` để thấy ô `ngay_mua`: 9 ảnh nhưng chỉ 2 cảnh.
2. Mở `reports/method_comparison.csv` để giải thích ca P2 gộp sai 2 video đêm, và vì sao chỉ số trên test không thấy.
