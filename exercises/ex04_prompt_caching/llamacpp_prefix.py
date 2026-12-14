"""Bài 4 (Lab, tuỳ chọn): thí nghiệm thứ tự prefix trên llama.cpp.

Chạy llama-server với 1 slot và prompt cache, ví dụ:
    llama-server -m Qwen3-0.6B-Q4_K_M.gguf -c 8192 -np 1 --port 8089
Rồi:
    python ex04_prompt_caching/llamacpp_prefix.py --url http://127.0.0.1:8089

Mỗi request gửi prompt dựng theo hai layout (giống build_prompt của caching.py) với cache_prompt=true.
llama-server trả về timings.prompt_n (số token phải xử lý lại) và timings.cache_n (số token lấy từ KV cache):
hit rate (theo token) = cache_n / (cache_n + prompt_n); TTFT ≈ prompt_ms.
"""

from __future__ import annotations

import argparse
import json
import statistics
import urllib.request

ORDERS = ["A1", "B2", "C3", "A1", "B2", "D4", "E5", "F6", "G7", "H8"]

SYSTEM = "Bạn là agent chăm sóc khách hàng của một shop thương mại điện tử. Trả lời ngắn gọn, lịch sự. " * 40
POLICY = ("Chính sách đổi trả: đổi trong 7 ngày nếu hàng lỗi, hoàn tiền trong 5-7 ngày làm việc. "
          "Vận chuyển: nội thành 1-2 ngày, ngoại thành 3-5 ngày, phí ship 30.000đ. ") * 50
TOOLS = "Tool lookup_order(order_id) trả trạng thái đơn. Tool refund(order_id, amount) tạo yêu cầu hoàn tiền. " * 20
QUESTION = "Câu hỏi của khách: đơn hàng của tôi đang ở đâu và bao giờ tới?"


def build(order_id: str, stable_first: bool) -> str:
    order = f"Mã đơn: {order_id}\n"
    parts = [SYSTEM, POLICY, TOOLS, order, QUESTION] if stable_first else [order, SYSTEM, POLICY, TOOLS, QUESTION]
    return "\n".join(parts)


def complete(url: str, prompt: str) -> dict:
    body = json.dumps({"prompt": prompt, "n_predict": 1, "cache_prompt": True, "temperature": 0}).encode()
    req = urllib.request.Request(f"{url}/completion", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)["timings"]


def run(url: str, stable_first: bool) -> dict:
    complete(url, "reset")  # xoá prefix của layout trước khỏi slot
    cached = processed = 0
    ttft = []
    for oid in ORDERS:
        t = complete(url, build(oid, stable_first))
        cached += t.get("cache_n", 0)
        processed += t["prompt_n"]
        ttft.append(t["prompt_ms"])
    return {
        "hit_rate": cached / (cached + processed),
        "ttft_first": ttft[0],
        "ttft_median_rest": statistics.median(ttft[1:]),
        "ttft_mean": statistics.mean(ttft),
        "tokens_per_req": (cached + processed) / len(ORDERS),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8089")
    args = ap.parse_args()
    print(f"{'layout':<22} | {'token/req':>9} | {'hit rate':>8} | {'TTFT req 1':>10} | {'TTFT median 2-10':>16} | {'TTFT mean':>9}")
    for stable in (True, False):
        r = run(args.url, stable)
        name = "prefix ổn định trước" if stable else "order ID lên đầu"
        print(f"{name:<22} | {r['tokens_per_req']:>9.0f} | {r['hit_rate']:>8.1%} | {r['ttft_first']:>8.0f}ms | "
              f"{r['ttft_median_rest']:>14.0f}ms | {r['ttft_mean']:>7.0f}ms")
