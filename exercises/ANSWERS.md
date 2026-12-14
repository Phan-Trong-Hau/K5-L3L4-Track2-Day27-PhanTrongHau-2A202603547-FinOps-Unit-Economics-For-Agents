# Bài làm Ngày 27 · FinOps

Họ tên: Phan Trọng Hậu
Mã sinh viên: 2A202603547

> Trả lời ngắn gọn, dẫn số liệu bạn chạy được. Output đầy đủ nằm trong `results/`, `showback.md` và `ex03_cascade_pareto/pareto.csv`.

## Bài 1 · Unit economics

1. Per call: A (Sonnet) $0.0100, B (Haiku) $0.0005, tức B rẻ hơn **20×**. Per resolved ticket: A $0.1652, B $0.6486, tức B đắt hơn **≈3.9×**. Term chiếm phần lớn cost của B là **human escalation**: 30 ticket × $1.50 = $45 trên tổng $45.4 (≈99%). Model + tool chỉ $0.40.
2. Gọi h là chi phí escalation. A: (100×0.032 + 8h)/92, B: (100×0.004 + 30h)/70. Cho hai vế bằng nhau: 224 + 560h = 36.8 + 2760h ⇒ **h ≈ $0.085/ticket**. Escalation đắt hơn khoảng 8.5 cent thì A (Sonnet) rẻ hơn per resolved ticket.
3. "Requests served" và "per token" chỉ đo phần input của hệ thống, không đo outcome. Model rẻ thường cần nhiều call hơn (retry, loop dài), giải quyết ít hơn và đẩy chi phí sang người (escalation), một khoản không nằm trên invoice LLM. Chỉ số có thể đẹp lên trong khi cost per outcome tăng gần 4×.

## Bài 2 · Visibility & attribution

1. Tenant tốn nhất (chỉ prod) là **acme: $0.1320 (40.8%)**, sau đó là lawfirm $0.1160 (35.8%) và startup_x $0.0487 (15.1%). Nhóm `(untagged)` chiếm $0.0270 (8.3%). Khoảng cách acme–lawfirm chỉ $0.016, nhỏ hơn phần untagged, nên nếu phần untagged thuộc về lawfirm thì thứ hạng có thể đảo. Câu trả lời chỉ chắc chắn khi untagged nhỏ hơn khoảng cách giữa các tenant.
2. Luật ở gateway: request ở `env:prod` thiếu `user_id`, `feature` hoặc `model` bị **reject (HTTP 400) ngay tại gateway**. Để không chặn nhầm: (a) bật ở chế độ *warn/shadow* 1–2 tuần, theo dõi các nguồn vi phạm rồi mới enforce; (b) gateway tự điền những tag suy ra được (model từ request body, tenant từ API key/team_id); (c) job hệ thống không có người dùng thì dùng user_id dạng service account (`svc:<job>`) thay cho chuỗi rỗng; (d) dev/staging chỉ cảnh báo.
3. Bắt đầu bằng **showback**: dữ liệu vẫn còn 5.8% spend prod thiếu tag và 8.3% chưa có tenant, chưa đủ chính xác để tính tiền. Rủi ro: showback không có hậu quả tài chính nên các team có thể phớt lờ báo cáo và cost không giảm. Cần kèm owner, budget và review định kỳ, và lên lịch chuyển sang chargeback khi untagged < ~2%.

## Bài 3 · Routing & cascade theo Pareto

1. Với gate 90%, ngưỡng được chọn là **0.6** (resolution 90.5%, escalate 17.4%, $0.00199/resolved). Baseline 100% Sonnet: $0.00819/resolved (resolution 98.3%), nên tiết kiệm **≈75.7%** cost per resolved ticket.
2. Với `human_cost_usd=1.5`, ngưỡng tối ưu (qua gate 90%) dịch lên **1.0** ($0.0345/resolved, resolution 98.3%). Ngưỡng 0.6 lúc này tốn $0.159/resolved vì mỗi ticket Haiku làm sai bị cộng $1.50, lớn gấp hàng trăm lần cost một call Sonnet ($0.003–0.008). Khi lỗi đắt, resolution rate quyết định cost, không phải giá token. Đáng chú ý: lúc đó 100% Sonnet trực tiếp ($0.0341) còn rẻ hơn cascade ở mọi ngưỡng, vì cascade th=1.0 vẫn trả thêm call Haiku vô ích.
3. Ở **ngưỡng 1.0** cascade ($0.00860) đắt hơn gọi thẳng Sonnet ($0.00819): mọi ticket bị escalate nên trả **cả hai** lần call (Haiku + Sonnet) mà resolution vẫn y như Sonnet-only. Nhìn chung, nếu tỉ lệ escalate cao (≳ 90%) thì phí Haiku cộng dồn vượt phần tiết kiệm.
4. Cần kiểm thêm: (a) confidence của Haiku có được *calibrate* trên traffic thật không (phân phối ticket thật khác 70/30 giả lập); (b) eval trên tập ticket thật có nhãn, chia theo segment (ngôn ngữ, tenant, loại ticket) để không có nhóm nào tụt dưới gate; (c) latency p95/TTFT khi escalate (2 call nối tiếp) có qua SLO không; (d) shadow/canary trước khi rollout và theo dõi drift sau khi ship; (e) chạy qua cut gate (bài 7).

Biểu đồ Pareto (tuỳ chọn): `ex03_cascade_pareto/pareto.png` (sinh bởi `plot_pareto.py`). Đường cong thẳng đứng từ 0.3 đến 0.8 (tăng resolution với chi phí thấp), rồi gần như nằm ngang sau 0.8: từ 0.9 lên 1.0 tốn thêm cost mà resolution gần như không tăng. Điểm 100% Sonnet nằm ngay cạnh ngưỡng 1.0.

## Bài 4 · Prompt caching

1. Hit rate hoà vốn (Sonnet): **TTL 5m ≈ 20.8%**, **TTL 1h ≈ 51.3%** (write 2× thay vì 1.25×). Nên trả thêm cho TTL 1h khi traffic thưa: khoảng cách giữa hai request dùng cùng prefix thường > 5 phút (ban đêm, tenant nhỏ, batch theo giờ), lúc đó TTL 5m gần như luôn miss còn TTL 1h đẩy hit rate thực tế lên trên 51%.
2. Prefix cache khớp theo **prefix chính xác từ đầu prompt**. Khi đặt order ID (khác nhau ở mỗi request) lên đầu, khoá cache khác ngay từ token đầu tiên, nên 8,000 token ổn định phía sau không bao giờ được tái sử dụng (mô phỏng: 2 hit / 8 miss, chỉ hit khi order lặp lại; layout đúng cho 9/1). Mỗi miss vẫn **ghi** cache với hệ số 1.25×, nên tiền bị trả thêm mà không có hit để bù. Ở bài 7 ứng viên này làm cost **tăng 11%**.
3. Sau khi cache (hit 80%), cost là $0.01004/req, trong đó output 500 token × $10/MTok = $0.005, tức **≈50%**. Đòn bẩy tiếp theo là giảm output: giới hạn `max_tokens`, yêu cầu trả lời ngắn hoặc structured, cắt reasoning/thinking không cần, route câu đơn giản sang model rẻ (cascade), dùng Batch (-50%) cho việc không cần realtime.
4. (tuỳ chọn) Chạy `llama-server` (Qwen3-0.6B Q4_K_M, CPU, 1 slot, `cache_prompt=true`) với cùng chuỗi 10 order ID như `simulate_hits`, prompt ≈ 4,270 token/request (script `ex04_prompt_caching/llamacpp_prefix.py`, kết quả `results/ex04_llamacpp_prefix.txt`):

   | Layout | Hit rate (theo token) | TTFT request đầu | TTFT median request 2–10 | TTFT trung bình |
   |---|---:|---:|---:|---:|
   | Prefix ổn định trước | 89.5% | 13,971 ms | **157 ms** | 1,535 ms |
   | Order ID lên đầu | 20.1% | 14,022 ms | **7,496 ms** | 7,714 ms |

   Khớp với mô phỏng (9 hit/1 miss so với 2 hit/8 miss): với layout đúng, chỉ request đầu phải prefill toàn bộ, các request sau chỉ xử lý vài chục token đuôi nên TTFT giảm khoảng 90×. Với order ID lên đầu, chỉ 2 request lặp lại order (A1, B2) được tái sử dụng từ prompt cache, còn lại phải prefill gần như toàn bộ prompt, nên TTFT trung bình cao gấp 5×. Trên API trả tiền, các token prefill lại này chính là phần bị tính giá input (và write premium).

## Bài 5 · Semantic-cache trap

1. Ở ngưỡng 0.85: 8 hits, trong đó **7 false hits ⇒ false-hit rate 88%**. Khách nhận đáp án của câu khác: trạng thái/phí ship của đơn người khác, xác nhận hoàn tiền sai, mã giảm giá SALE20 bị trả lời như SALE50, thậm chí lộ thông tin đơn hàng của số điện thoại khác (rủi ro privacy). Sai mà tự tin, nên tệ hơn cache miss.
2. Ở 0.95 false hit về 0 nhưng **hit cũng về 0** (cả paraphrase thật, cao nhất 0.924, cũng bị loại), nên cache vô dụng. Similarity không tách được hai nhóm: near-miss (0.83–0.93) nằm *trên* phần lớn paraphrase (0.51–0.92). Không có ngưỡng nào vừa có hit vừa sạch; phải thêm tín hiệu khác ngoài similarity.
3. Entity guard chỉ bắt được khác biệt ở **token có chữ số**. Nó bỏ sót: phủ định ("có" vs "không", "đã" vs "chưa"), ngày tháng/số lượng viết bằng chữ ("thứ hai" vs "thứ ba", "hai món"), tên sản phẩm/thuộc tính không có số ("iPhone Pro" vs "iPhone Pro Max", "áo đỏ" vs "áo xanh"), địa điểm ("nội thành" vs "ngoại thành"), ngữ cảnh người dùng (câu "đơn của tôi" giống nhau nhưng là user khác). Cần thêm: scope cache theo user/tenant, không cache câu hỏi có dữ liệu cá nhân, NER/slot extraction, hoặc reranker/LLM verify trước khi trả cache.
4. Đã đo bằng `gemini-embedding-001` (script `ex05_semantic_cache_trap/real_embedding.py`, kết quả `results/ex05_real_embedding.txt`):

   | Ngưỡng | Hits | False hits | False-hit rate | Có entity guard |
   |---:|---:|---:|---:|---|
   | 0.80 | 16 | 8 | 50% | 8 hits, 0 false |
   | 0.85 | 16 | 8 | 50% | 8 hits, 0 false |
   | 0.90 | 13 | 5 | 38% | 8 hits, 0 false |
   | 0.95 | 5 | 0 | 0% | 5 hits, 0 false |

   Paraphrase lên cao hẳn (0.930–0.996, trung bình 0.963, so với trigram 0.51–0.92), còn near-miss nằm trong 0.860–0.950 (trung bình 0.908). Với embedding thật, false-hit rate (tỉ lệ trên số hit) giảm từ 88% xuống 50% ở ngưỡng 0.85, nhưng **số false hit tuyệt đối lại tăng từ 7 lên 8**: mọi near-miss đều bị trả cache, vì embedding ngữ nghĩa coi "#55501" và "#55510" gần như cùng một câu. Bẫy **nặng thêm** ở ngưỡng 0.85 của `semantic_cache.py`. Hai vùng chồng lên nhau (near-miss cao nhất 0.950 > paraphrase thấp nhất 0.930), nên vẫn không có ngưỡng sạch: muốn 0 false hit phải lên ≥ 0.95 và mất 3/8 paraphrase. Chỉ entity guard cho kết quả tốt nhất: giữ đủ 8/8 paraphrase với 0 false hit ở mọi ngưỡng ≤ 0.90.

## Bài 6 · Log sampling

1. Đo được **50,000 → 8,538 log, giảm ≈5.9×** (cost log 1M/ngày: $2.10 → $0.36). Thấp hơn "10–100×" vì: (a) tỉ lệ trace phải giữ 100% khá cao (≈5% WARN + 2% ERROR + 3% chậm + 1% đắt ≈ 10% trace, mỗi trace giữ đủ 10 log), riêng phần này đã ≈ 5,000 log; (b) mỗi trace có 6 INFO giữ 10%, nên sàn giảm của phần thường chỉ ≈ 10/0.64 ≈ 15×. Production thường có tỉ lệ lỗi thấp hơn và nhiều DEBUG hơn nên đạt mức giảm cao hơn.
2. Dùng chung `bucket(trace_id)` thì quyết định giữ/bỏ **nhất quán trong cả trace**: trace nào được sample thì có đủ INFO (và DEBUG nếu bucket < 1%) của mọi bước, nên đọc lại được toàn bộ loop. Tung đồng xu riêng cho từng log sẽ cho các trace thủng lỗ chỗ (bước 3 có, bước 4 mất) và không debug được. Nó còn deterministic: nhiều service/collector cùng quyết định giống nhau mà không cần trao đổi.
3. Head sampling quyết định ở **đầu** request, khi chưa biết latency và cost cuối cùng. Nó sẽ bỏ ~90% trace chậm > 10s và trace cost > $1 (outlier, đúng thứ cần điều tra nhất: runaway loop, tool treo, prompt phình to). Tail sampling đợi trace kết thúc rồi mới quyết định nên giữ được 100% số này.
4. Một vài cách: tăng nhẹ tỉ lệ INFO cho trace bình thường (vd 10% → 20%) nhưng giữ DEBUG 1%; hoặc giữ 100% log ở mức *tóm tắt* (1 event/trace gồm latency, cost, số bước, model) và sample log chi tiết; hoặc sample có chủ đích theo feature/tenant/release mới (tăng tạm thời, có hạn), đưa log ít truy vấn sang tier lưu trữ rẻ (archive/S3, rehydrate khi cần) thay vì index; đặt budget log và alert khi vượt.

## Bài 7 · Cut-validation gate

1. Rẻ nhất là **100% Haiku 5.5 (cost −94%)**. Bị loại vì eval 0.818 < min 0.90 (`eval_below_min`) và giảm 0.102 so với baseline 0.920, vượt mức cho phép 0.02 (`eval_regression`). Đúng như bài 1: rẻ per call nhưng giải quyết kém, tiền dồn sang escalation.
2. Scale-to-zero cắt 17% cost nhưng cold start đẩy p95 TTFT lên 8,900 ms (SLO 800) và p95 latency lên 9,400 ms (SLO 4,000). Giữ phần lớn khoản tiết kiệm bằng cách **scale-to-one/min replicas = 1 (warm pool nhỏ) thay vì về 0**, kèm scale theo lịch (pre-warm trước giờ cao điểm sáng) và giữ model trong RAM/snapshot để rút ngắn cold start; hoặc khi instance đang cold thì route request ban đêm sang API (Haiku/Sonnet) để TTFT vẫn trong SLO.
3. Mục tiêu của một lần "cắt cost" là giảm cost per resolved ticket. Ứng viên order-ID-first giữ nguyên eval nhưng **cost tăng 11%** (trả write premium mà không có hit). Ship nó là thêm độ phức tạp và rủi ro mà không có lợi ích, thậm chí lỗ. Gate cũng dùng `>=` để chặn trường hợp không đổi, vì thay đổi không mang lại tiết kiệm thì không đáng rủi ro.
4. Gắn vào **CI/CD như required check** cho mọi PR thay đổi cấu hình router, ngưỡng cascade, model, prompt layout/caching hoặc hạ tầng serving; chạy trên eval set cố định cùng load test lấy p95 latency/TTFT; chạy lại khi canary trước khi tăng traffic, và chạy định kỳ (nightly) để phát hiện drift. Quyền override: chỉ owner của SLO (tech lead/on-call của service, có thể cùng product owner), override phải ghi lý do, có thời hạn và audit log; người làm PR không được tự override.
