# Feature Eligibility Audit - SR-BH 2020

## Muc tieu va pham vi

Tai lieu danh gia kha nang su dung cac cot cua `data_capec_multilabel.csv` lam dau vao cho CatBoost phat hien request doc hai **truoc khi website tra response**. Day la danh gia schema va kha nang trien khai, khong phai ket qua huan luyen hay danh gia mo hinh.

Nguon doi chieu:

- Dataset: [data_capec_multilabel.csv](../../data/raw/data_capec_multilabel.csv)
- Bao cao quality audit: [srbh2020_dataset_quality_audit.json](../../artifacts/reports/srbh2020_dataset_quality_audit.json)

Dataset co 907.815 ban ghi va 38 cot. Feature eligibility duoc quyet dinh theo thoi diem thong tin co san, nguy co leakage, chat luong du lieu va kha nang thu thap tu WAF. Cac nhan khong duoc xem la features.

## Phuong phap va cach doc bang

- Missing count va cardinality dac biet (cot hang so) duoc lay tu quality audit da chay tren toan bo dataset voi chunksize 20.000.
- Kieu du lieu la kieu pandas quan sat khi doc theo 46 chunk. Kieu cua mot so cot thay doi giua cac chunk do suy luan kieu rieng tung chunk va gia tri thieu; day khong phai schema kieu du lieu on dinh cho pipeline.
- Voi cot nhan, audit xac nhan moi cot co hai gia tri hop le `0` va `1`. Voi cot khong hang so, bao cao ghi `>=2; chua dem chinh xac` thay vi dua ra cardinality chua duoc do.
- `constant` co nghia la mot gia tri khac missing duy nhat. Gia tri missing duoc thong ke rieng.
- `Co` o cot eligibility co nghia la thong tin co the co mat truoc response; khong dong nghia cot do duoc de xuat cho baseline. Dieu kien va xu ly de xuat nam trong cung dong.
- Ty le missing duoc tinh bang `missing_count / 907815`; gia tri hien thi duoi 0,001% duoc viet `<0.001%` de tranh nham voi 0.

## Phan loai day du 38 cot

| Cot | Nhom | Kieu pandas quan sat | Missing | Cardinality / kha nang phan biet | Du dieu kien pre-response? | Ly do va xu ly de xuat |
|---|---|---|---:|---|---|---|
| `timestamp` | Metadata | `str` | 2 (<0.001%) | >=2; thoi gian co kha nang nhieu gia tri, chua dem chinh xac | Co ve thoi diem; khong dung raw trong baseline | Khong dua timestamp raw vao model vi de hoc xu huong thoi gian/dataset. Parse de chia theo thoi gian; chi xem xet gio/ngay sau khi danh gia drift va tinh san co online. |
| `src_ip` | Metadata | `str` | 2 (<0.001%) | 1 gia tri khac missing: `172.26.0.1` | Co; khong de xuat | Hang so trong dataset va phu thuoc topology/IP. Loai khoi v1; khong hoc IP noi bo. |
| `src_port` | Metadata | `int64`, `float64` (thay doi theo chunk) | 2 (<0.001%) | >=2; numeric, co the la port ephemeral; chua dem chinh xac | Co; khong de xuat | Phu thuoc client/network va co the tao dau vet ha tang. Khong dua raw port vao v1. |
| `dst_ip` | Metadata | `str` | 2 (<0.001%) | 1 gia tri khac missing: `172.26.0.4` | Co; khong de xuat | Hang so va gan voi ha tang thu thap. Loai khoi v1. |
| `dst_port` | Metadata | `int64`, `float64` (thay doi theo chunk) | 2 (<0.001%) | 1 gia tri khac missing: `80` | Co; khong de xuat | Hang so trong dataset, khong co kha nang phan biet tren tap nay. Loai khoi v1. |
| `request_http_method` | Request-time | `str` | 2 (<0.001%) | >=2; categorical, cardinality chinh xac chua dem | Co | Ung vien v1. Chuan hoa method; xu ly gia tri la/khong hop le bang quy tac thong nhat. |
| `request_http_request` | Request-time | `str` | 2 (<0.001%) | >=2; truong URI/request-target co tiem nang cardinality cao | Co | Khong dua raw URL/path/query vao v1. Parse theo quy tac co phien ban de tao feature cau truc; khong luu query value nhay cam neu khong can thiet. |
| `request_http_protocol` | Request-time | `str` | 2 (<0.001%) | >=2; categorical, cardinality chinh xac chua dem | Co | Ung vien v1 sau khi chuan hoa protocol va gia tri bat thuong. |
| `request_user_agent` | Request-time | `str` | 3.834 (0.422%) | >=2; raw user-agent co tiem nang cardinality cao va co the gia mao | Co | Khong dung raw string trong v1. Neu can, trich xuat nhom browser/OS/device bang parser co phien ban; danh gia gia tri missing va user-agent chua biet. |
| `request_referer` | Request-time | `float64`, `str` (thay doi theo chunk) | 616.421 (67.902%) | >=2; URL ben ngoai, tiem nang cardinality cao | Co | Khong dua raw URL vao v1: missing cao, co the chua token/du lieu nhay cam va de ghi nho URL. Chi xem xet host/scheme da chuan hoa neu co muc dich ro rang. |
| `request_host` | Request-time | `str` | 34 (0.004%) | >=2; categorical, cardinality chinh xac chua dem | Co, co dieu kien | Ung vien v1 neu danh sach host khi deploy phu hop. Chuan hoa host, xu ly host la; can danh gia nguy co model hoc domain/moi truong thay vi hanh vi request. |
| `request_origin` | Request-time | `float64`, `str` (thay doi theo chunk) | 906.206 (99.823%) | >=2; categorical/URL, cardinality chua dem | Co | Khong de xuat v1 do gan nhu toan bo missing. Neu sau nay thu thap day du, chi su dung gia tri da chuan hoa va danh gia kha nang reproduce. |
| `request_cookie` | Request-time | `float64`, `str` (thay doi theo chunk) | 462.553 (50.952%) | >=2; raw cookie co cardinality cao va co the chua session secret | Co ve thoi diem; khong dung raw | Loai raw cookie khoi v1 vi missing cao, rui ro bao mat/PII va de hoc token. Neu co can thiet, xem xet chi bao co/khong hoac thong ke do dai sau khi duyet chinh sach du lieu. |
| `request_content_type` | Request-time | `float64`, `str` (thay doi theo chunk) | 879.271 (96.856%) | >=2; categorical, cardinality chua dem | Co | Khong de xuat v1 do missing rat cao. Neu capture day du hon, chuan hoa media type va danh gia missingness truoc khi them. |
| `request_accept` | Request-time | `float64`, `str` (thay doi theo chunk) | 526.032 (57.945%) | >=2; header categorical, cardinality chua dem | Co | Khong de xuat baseline dau tien do missing cao. Co the chuan hoa thanh nhom gia tri sau khi xac minh chinh sach capture va loi ich. |
| `request_accept_language` | Request-time | `float64`, `str` (thay doi theo chunk) | 891.955 (98.253%) | >=2; header categorical, cardinality chua dem | Co | Khong de xuat v1 do missing rat cao; khong tu dien missing bang mot gia tri co y nghia. |
| `request_accept_encoding` | Request-time | `float64`, `str` (thay doi theo chunk) | 541.515 (59.650%) | >=2; header categorical, cardinality chua dem | Co | Khong de xuat baseline dau tien do missing cao. Neu su dung sau nay, chuan hoa encoding list va xu ly missing rieng. |
| `request_do_not_track` | Request-time | `float64` | 907.110 (99.922%) | 1 gia tri khac missing: `1` | Co | Hang so tren cac gia tri quan sat va gan nhu toan bo missing. Loai khoi v1; khong bo sung gia tri thieu thanh `1`. |
| `request_connection` | Request-time | `float64`, `str` (thay doi theo chunk) | 424.955 (46.811%) | >=2; header categorical, cardinality chua dem | Co | Khong de xuat baseline dau tien do missing dang ke va y nghia phu thuoc proxy/protocol. Neu them, chuan hoa truoc va kiem tra kha nang capture o WAF. |
| `request_body` | Request-time | `float64`, `str` (thay doi theo chunk) | 881.072 (97.054%) | >=2; noi dung tu do, cardinality cao | Co neu WAF capture/buffer body truoc khi xu ly | Khong de xuat v1: missing rat cao, body co the lon/nhay cam va can buffering/parse. Can xac nhan gioi han kich thuoc, content-type, request buffering va chinh sach bao mat truoc khi xem xet. |
| `response_http_protocol` | Response-time | `str` | 2 (<0.001%) | >=2; categorical, chua dem chinh xac | Khong | Chi co sau khi server xu ly; loai khoi pre-response de tranh leakage. |
| `response_http_status_code` | Response-time | `float64`, `int64` (thay doi theo chunk) | 2 (<0.001%) | >=2; numeric/categorical, chua dem chinh xac | Khong | Ket qua xu ly request; leakage truc tiep cho bai toan truoc response. |
| `response_http_status_message` | Response-time | `str` | 2 (<0.001%) | >=2; categorical/text, chua dem chinh xac | Khong | Chi duoc tao sau response; loai khoi input. |
| `response_content_length` | Response-time | `float64`, `int64` (thay doi theo chunk) | 3.292 (0.363%) | >=2; numeric, chua dem chinh xac | Khong | Thuoc response, khong co san truoc khi server tra loi; loai khoi input. |
| `000 - Normal` | Target label | `int64` | 0 (0.000%) | 2 gia tri: 0/1 | Khong | Nhan Normal; chi dung lam target. Tuyet doi khong dua vao features. |
| `272 - Protocol Manipulation` | Target label | `int64` | 0 (0.000%) | 2 gia tri: 0/1 | Khong | Nhan CAPEC; chi dung lam target. |
| `242 - Code Injection` | Target label | `int64` | 0 (0.000%) | 2 gia tri: 0/1 | Khong | Nhan CAPEC; chi dung lam target. |
| `88 - OS Command Injection` | Target label | `int64` | 0 (0.000%) | 2 gia tri: 0/1 | Khong | Nhan CAPEC; chi dung lam target. |
| `126 - Path Traversal` | Target label | `int64` | 0 (0.000%) | 2 gia tri: 0/1 | Khong | Nhan CAPEC; chi dung lam target. |
| `66 - SQL Injection` | Target label | `int64` | 0 (0.000%) | 2 gia tri: 0/1 | Khong | Nhan CAPEC; chi dung lam target. |
| `16 - Dictionary-based Password Attack` | Target label | `int64` | 0 (0.000%) | 2 gia tri: 0/1 | Khong | Nhan CAPEC; chi dung lam target. |
| `310 - Scanning for Vulnerable Software` | Target label | `int64` | 0 (0.000%) | 2 gia tri: 0/1 | Khong | Nhan CAPEC; chi dung lam target. |
| `153 - Input Data Manipulation` | Target label | `int64` | 0 (0.000%) | 2 gia tri: 0/1 | Khong | Nhan CAPEC; chi dung lam target. |
| `248 - Command Injection` | Target label | `int64` | 0 (0.000%) | 2 gia tri: 0/1 | Khong | Nhan CAPEC; chi dung lam target. |
| `274 - HTTP Verb Tampering` | Target label | `int64` | 0 (0.000%) | 2 gia tri: 0/1 | Khong | Nhan CAPEC; chi dung lam target. |
| `194 - Fake the Source of Data` | Target label | `int64` | 0 (0.000%) | 2 gia tri: 0/1 | Khong | Nhan CAPEC; chi dung lam target. |
| `34 - HTTP Response Splitting` | Target label | `int64` | 0 (0.000%) | 2 gia tri: 0/1 | Khong | Nhan CAPEC; chi dung lam target. |
| `33 - HTTP Request Smuggling` | Target label | `int64` | 0 (0.000%) | 2 gia tri: 0/1 | Khong | Nhan CAPEC; chi dung lam target. |

## Danh gia rieng cac request fields

Tat ca cac cot `request_*` la du lieu request va ve mat thoi diem co the ton tai truoc response. Tuy nhien, kha nang WAF thuc te nhin thay body/header phu thuoc ModSecurity, CRS, reverse proxy, request buffering va gioi han capture. `request_http_request` va cac truong text khong nen dua raw vao model ma chua chuan hoa.

| Truong | Missing | Danh gia va khuyen nghi |
|---|---:|---|
| `request_http_method` | 2 (<0.001%) | Ung vien v1; chuan hoa categorical. |
| `request_http_request` | 2 (<0.001%) | Ung vien thong qua cac feature cau truc cua path/query; khong dung raw target trong v1. |
| `request_http_protocol` | 2 (<0.001%) | Ung vien v1; chuan hoa protocol. |
| `request_user_agent` | 3.834 (0.422%) | Co the su dung sau khi parse thanh category on dinh; raw chuoi de gia mao va cardinality cao. |
| `request_referer` | 616.421 (67.902%) | Khong dua raw URL vao v1; missing va nguy co URL/token nhay cam. |
| `request_host` | 34 (0.004%) | Ung vien co dieu kien; chuan hoa va kiem tra domain co giong moi truong deploy. |
| `request_origin` | 906.206 (99.823%) | Khong dung v1 do missing gan nhu toan bo. |
| `request_cookie` | 462.553 (50.952%) | Khong dung raw; co the chua session/token va du lieu nhay cam. |
| `request_content_type` | 879.271 (96.856%) | Khong dung v1 do missing rat cao. |
| `request_accept` | 526.032 (57.945%) | Khong dung baseline dau tien; danh gia lai sau khi chuan hoa header. |
| `request_accept_language` | 891.955 (98.253%) | Khong dung v1 do missing rat cao. |
| `request_accept_encoding` | 541.515 (59.650%) | Khong dung baseline dau tien; co the danh gia lai sau khi chuan hoa. |
| `request_connection` | 424.955 (46.811%) | Khong dung baseline dau tien; phu thuoc proxy/protocol va co missing dang ke. |
| `request_body` | 881.072 (97.054%) | Chi co the dung neu WAF capture/buffer truoc response; khong de xuat v1. |

## Ruis ro va bien phap

### Data leakage

- Bon cot `response_*` chi ton tai sau khi server xu ly; dua chung vao input se lam sai bai toan pre-response.
- Ca 14 cot nhan la target, khong phai features.
- Timestamp raw co the de model ghi nho thu tu thu thap hoac thay doi theo dot tan cong. Dung timestamp de danh gia temporal split; khong dung raw lam feature baseline.
- Quality audit tim thay **1.415 nhom trung toan bo ban ghi**, voi **2.746 ban ghi du sau ban dau**.
- Theo fingerprint gom ca 15 cot `request_*`, co **27.624 nhom trung request**, gom **392.448 ban ghi**. Random row split co nguy co dua cung request vao train va validation/test, lam metric qua lac quan. Quality report chua cho biet nhom cu the nam o split nao vi chua tao split.

### Phu thuoc IP va ha tang

- `src_ip`, `dst_ip`, `dst_port` la hang so tren cac gia tri khong missing trong dataset; cac gia tri quan sat lan luot la `172.26.0.1`, `172.26.0.4`, `80`.
- `src_port` co the phu thuoc client/network. Khong dua raw IP/port vao model baseline; neu co nhu cau operational, can danh gia rieng va dung chinh sach an danh/allowlist phu hop.
- `request_host` co the phan biet host nhung cung co the encode domain/moi truong. Chi su dung neu domain train va production tuong thich.

### Missingness va hang so

- Missing rat cao: `request_origin` 99.823%, `request_accept_language` 98.253%, `request_body` 97.054%, `request_content_type` 96.856%, `request_do_not_track` 99.922%.
- Missing cao: `request_referer` 67.902%, `request_accept` 57.945%, `request_accept_encoding` 59.650%, `request_cookie` 50.952%.
- `request_do_not_track` chi co mot gia tri khac missing (`1`); `src_ip`, `dst_ip`, `dst_port` cung hang so. Cac cot nay khong tao duoc thong tin phan biet tren dataset hien tai.
- Khong dien gia tri thieu hoac loai cot/dong trong giai doan audit nay. Neu sau nay xu ly missing, phai chon quy tac tren training data va giu nhat quan cho validation/test va serving.

### Kha nang tai tao trong WAF

- Method, protocol, host va request-target thuong co the lay tu request; can xac minh ten truong, normalization va vi tri proxy/WAF.
- Body, cookie va mot so header tuy thuoc capture rules, buffering, gioi han kich thuoc, logging va chinh sach bao mat. Mot cot co trong file log khong dong nghia no se luon co mat khi scoring online.
- Kieu pandas thay doi theo chunk o mot so cot (vi du header co ca `str` va `float64`). Pipeline can ep kieu ro rang, chuan hoa missing va category values; khong nen dua vao kieu pandas suy luan tu mot chunk.

## De xuat feature set CatBoost v1

De xuat baseline chi su dung thong tin request-time:

1. `request_http_method` - categorical sau khi chuan hoa.
2. `request_http_protocol` - categorical sau khi chuan hoa.
3. `request_host` - categorical sau khi chuan hoa, chi neu host co y nghia va tuong thich voi deployment.
4. Cac feature cau truc tinh tu `request_http_request` theo mot parser co version: do dai path, so segment, so query parameter, va cac thong ke encoding/ky tu. Khong dua raw URL/query value vao baseline.
5. Cac category da rut gon tu `request_user_agent` co the la mot mo rong rieng; khong dua raw user-agent vao baseline dau tien.

Danh sach tren la de xuat eligibility, chua phai feature pipeline da implement hay duoc chung minh hieu qua. Can danh gia schema online, chot normalization va chay ablation tren validation truoc khi giu/bot feature.

### Cac cot phai loai khoi input baseline

- Tat ca 14 cot target label.
- Tat ca 4 cot `response_*`.
- Metadata: `timestamp` raw, `src_ip`, `src_port`, `dst_ip`, `dst_port`.
- Raw/high-risk hoac missing cao: `request_referer`, `request_origin`, `request_cookie`, `request_content_type`, `request_accept`, `request_accept_language`, `request_accept_encoding`, `request_connection`, `request_do_not_track`, `request_body`, raw `request_user_agent`, raw `request_http_request`.
- Cac cot bi loai khoi baseline van duoc giu trong dataset goc; khong co dong/cot nao bi xoa.

## De xuat Train / Validation / Test

Chua tao split va chua thay doi dataset.

### Chia theo thoi gian

- Dung `timestamp` de tao cac khoang train, validation, test theo thu tu thoi gian; train som nhat, validation tiep theo, test muon nhat.
- Khong chot ti le hay cutoff truoc khi xac nhan muc tieu danh gia, do phu du lieu va chinh sach cho hai timestamp khong parse duoc. Quality audit ghi nhan hai timestamp nay la missing, o record 14.411 va 163.885; can dinh nghia cach xu ly khi lap split, khong sua nguon.
- Parse timezone va thoi gian theo mot quy uoc nhat quan. Khi danh gia temporal generalization, khong random-shuffle cac dong.

### Chia theo request fingerprint va chong leakage

- Tao fingerprint tu cung tap cot request da chon va cung quy tac normalization cho moi dong. Quality audit da dem fingerprint tren toan bo 15 cot `request_*`; khi lap split can dung lai chinh xac dinh nghia nay hoac ghi ro thay doi.
- Sau khi dat cutoff theo thoi gian, ghi nhan split dau tien cua moi fingerprint. Cac ban ghi o validation/test co fingerprint da xuat hien trong split som hon phai nam trong danh sach `overlap-excluded` va khong duoc tinh vao tap cham diem chinh. Nhu vay, fingerprint khong bi chia se giua train va cac tap duoc danh gia, dong thoi cac ban ghi duoc cham diem van nam dung khoang thoi gian cua split.
- Neu fingerprint xuat hien lan dau o validation va lap lai trong test, cac ban ghi lap trong test cung duoc danh dau overlap va khong cham diem lan hai. Bao cao so ban ghi tho, so ban ghi overlap-excluded va so fingerprint duy nhat cho tung split. Co the bao cao them metric theo request-level va group-level de nhan dien anh huong cua request lap trong cung mot split.
- Khong xoa ban ghi khoi dataset goc. `Overlap-excluded` chi la danh dau trong quy trinh danh gia; giu nguyen ban ghi va ly do loai khoi metric de co the truy vet.
- Truoc split, kiem tra nhan trong cung fingerprint group co nhat quan khong. Neu cung request features co nhan khac nhau, giu nguyen va bao cao xung dot; khong tu dong gop nhan hay deduplicate.

Phuong an nay tach ro hai cau hoi: kha nang tong quat theo thoi gian va kha nang phat hien request chua thay. Dinh nghia timestamp cutoff, fingerprint normalization va overlap policy la cac quyet dinh can chot truoc khi tao split.

## Gioi han va viec can xac minh

- Cardinality chinh xac chua duoc tinh cho cac cot khong hang so; tai lieu chi ghi `>=2` hoac nhan dinh dinh tinh. Khong dung nhan dinh nay thay cho phan tich phan phoi category.
- Audit fingerprint dung BLAKE2b-256; nguy co va cham hash ve ly thuyet khong bang 0.
- Request fingerprint audit gom toan bo `request_*`, ke ca cot co missing rat cao; day co the lam tang so dong trung theo cac truong missing. Nen danh gia them fingerprint theo feature set v1 sau khi chot normalization.
- Chua danh gia xung dot nhan theo fingerprint, phan phoi category, feature importance hay hieu qua mo hinh.
- Kieu doc thay doi giua chunk; can chuan hoa dtype/category o pipeline thuc te.
- Chua xac minh dataset log tuong ung hoan toan voi cac truong ma ModSecurity/OWASP CRS se cung cap trong deployment muc tieu.
- Chua huan luyen mo hinh, tao split, xoa dong/cot hoac chinh sua dataset.
