import json
import os
import time
import requests
import base58
from concurrent.futures import ThreadPoolExecutor, as_completed

# 该脚本用于自动生成多版本订阅
# 作者：DeepSeek、QuanGe
# 版本：1.3.0

# ================= 配置区 =================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUB_DIR = os.path.join(BASE_DIR, "sub")
SOURCE_FILE = os.path.join(SUB_DIR, "sub_all")
HISTORY_FILE = os.path.join(BASE_DIR, "filter_best.json")
TOP_N = 50        # 保留前 50 个最快的源
TIMEOUT = 4       # 超时时间 （xx 秒）

# 强制不走代理
PROXIES = {"http": None, "https": None}
# ==========================================

def fetch_sources():
    print(f"正在从本地文件 {SOURCE_FILE} 获取并解码源列表...")
    try:
        with open(SOURCE_FILE, "r", encoding="utf-8") as f:
            encoded_str = f.read().strip()
        
        decoded_bytes = base58.b58decode(encoded_str)
        decoded_str = decoded_bytes.decode('utf-8')
        data = json.loads(decoded_str)
        
        # 提取 api_site 里面的数据，转换成列表方便遍历
        api_site_dict = data.get("api_site", {})
        sources_list = []
        for domain, info in api_site_dict.items():
            api_url = info.get("api")
            if not api_url:
                print(f"⚠️ 跳过无 API 的源: {domain}")
                continue
                
            sources_list.append({
                "domain": domain,
                "api": api_url,
                "name": info.get("name", "未知"),
                "detail": info.get("detail", ""),
                "is_adult": info.get("is_adult", False)
            })
        return sources_list, data.get("cache_time", 7200)
        
    except Exception as e:
        print(f"❌ 读取或解码失败: {e}")
        return [], 7200

def check_source(source_item):
    real_url = source_item.get("api", "")
    if not real_url:
        return {"source": source_item, "status": "empty", "time": 999}

    try:
        start_time = time.time()
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        resp = requests.get(real_url, headers=headers, proxies=PROXIES, timeout=TIMEOUT)
        elapsed = time.time() - start_time
        
        if resp.status_code == 200:
            # 严格要求返回 JSON，不是 JSON 直接淘汰
            try:
                resp.json()
            except Exception:
                print(f"  ⚠️ {source_item['name']} 返回非 JSON 内容")
                return {"source": source_item, "status": "bad_data", "time": 999}
                
            if len(resp.text) > 50:
                return {"source": source_item, "status": "ok", "time": elapsed}
            else:
                print(f"  ⚠️ {source_item['name']} 返回内容过短")
                return {"source": source_item, "status": "bad_data", "time": 999}
        else:
            print(f"  ⚠️ {source_item['name']} HTTP 状态码: {resp.status_code}")
            return {"source": source_item, "status": "bad_data", "time": 999}
            
    except Exception as e:
        print(f"  ⚠️ {source_item['name']} 失败: {type(e).__name__}: {e}")
        return {"source": source_item, "status": "blocked", "time": 999}


def _b58encode(text):
    """把字符串按 UTF-8 用 base58 编码。"""
    return base58.b58encode(text.encode("utf-8")).decode("ascii")


def _b58decode(text):
    """把 base58 字符串解码回原文；失败返回 None。"""
    try:
        return base58.b58decode(text.encode("ascii")).decode("utf-8")
    except Exception:
        return None


def encode_history(history):
    """生成用于写入 filter_best.json 的副本：域名 key 和 api 字段用 base58 编码。"""
    encoded_sources = {}
    for domain, record in history.get("sources", {}).items():
        new_record = dict(record)
        api = new_record.get("api")
        if api:
            new_record["api"] = _b58encode(api)
        encoded_sources[_b58encode(domain)] = new_record

    encoded = dict(history)
    encoded["sources"] = encoded_sources
    encoded["encoding"] = "base58"
    return encoded


def decode_history(data):
    """把 filter_best.json 里读到的 base58 数据解码成内存中使用的明文结构。"""
    decoded_sources = {}
    for key, record in data.get("sources", {}).items():
        domain = _b58decode(key)
        if domain is None:  # 兼容旧版明文 key
            domain = key
        new_record = dict(record) if isinstance(record, dict) else {}
        api = new_record.get("api")
        if isinstance(api, str) and api:
            decoded_api = _b58decode(api)
            if decoded_api is not None:
                new_record["api"] = decoded_api
        decoded_sources[domain] = new_record

    decoded = dict(data)
    decoded["sources"] = decoded_sources
    decoded.pop("encoding", None)
    return decoded


def load_history():
    """读取 filter_best.json 的历史测速记录；文件不存在或损坏时返回空记录。"""
    if not os.path.exists(HISTORY_FILE):
        return {"updated_at": "", "sources": {}}
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or not isinstance(data.get("sources"), dict):
            raise ValueError("缺少 sources 字段")
        if data.get("encoding") == "base58":
            return decode_history(data)
        return data
    except Exception as e:
        print(f"⚠️ 读取历史测速文件失败，将从空记录开始: {e}")
        return {"updated_at": "", "sources": {}}


def save_history(history):
    """将历史测速记录写入 filter_best.json（域名和 api 用 base58 编码，先写临时文件再替换）。"""
    tmp_file = HISTORY_FILE + ".tmp"
    with open(tmp_file, "w", encoding="utf-8") as f:
        json.dump(encode_history(history), f, ensure_ascii=False, indent=2)
    os.replace(tmp_file, HISTORY_FILE)


def update_history(history, results):
    """把本轮所有源的测速结果累加到历史记录（total/success -> 可用率）。"""
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    sources = history.setdefault("sources", {})

    for res in results:
        src = res["source"]
        domain = src["domain"]
        record = sources.get(domain)
        if not isinstance(record, dict):
            record = {}
            sources[domain] = record

        record["name"] = src.get("name", "")
        record["api"] = src.get("api", "")
        record["total"] = int(record.get("total", 0)) + 1
        record["success"] = int(record.get("success", 0)) + (1 if res.get("status") == "ok" else 0)
        record["last_available"] = res.get("status") == "ok"
        record["last_time"] = round(float(res.get("time", 999)), 3)
        record["last_check"] = now

    history["updated_at"] = now
    return history


def availability_rate(history, domain):
    """返回某来源的累计可用率（0~1）；无记录时返回 0。"""
    record = history.get("sources", {}).get(domain, {})
    total = int(record.get("total", 0))
    if total <= 0:
        return 0.0
    return int(record.get("success", 0)) / total


def sort_by_availability(items, history):
    """按可用率从高到低排序；可用率相同时按本轮耗时从短到长。"""
    return sorted(
        items,
        key=lambda x: (-availability_rate(history, x["source"]["domain"]), x["time"]),
    )


def main():
    all_sources, cache_time = fetch_sources()
    if not all_sources:
        return
        
    print(f"成功提取 {len(all_sources)} 个源，开始直连测速...\n")
    
    all_results = []
    with ThreadPoolExecutor(max_workers=15) as executor:
        future_to_source = {executor.submit(check_source, src): src for src in all_sources}
        
        for future in as_completed(future_to_source):
            res = future.result()
            all_results.append(res)
            if res["status"] == "ok":
                print(f"✅ 存活 [{res['time']:.2f}s]: {res['source']['name']}")
            else:
                print(f"❌ 被墙/失效: {res['source']['name']}")

    # 测速后：把每个源是否可用累加进 filter_best.json，并计算可用率
    history = load_history()
    history = update_history(history, all_results)
    save_history(history)
    print(f"💾 已更新历史测速记录: {HISTORY_FILE}")

    # 只取本轮测速存活的源，按可用率从高到低排序（同率按本轮耗时）
    results = [res for res in all_results if res["status"] == "ok"]
    results = sort_by_availability(results, history)

    # 按 R18 和普通源分别提取分类
    r18_list = []
    normal_list = []
    for item in results:
        if item["source"].get("is_adult"):
            r18_list.append(item)
        else:
            normal_list.append(item)

    # ========== 生成 sub_best (各取 TOP_N/2 混合) ==========
    half_n = TOP_N // 2
    r18_best = r18_list[:half_n]
    normal_best = normal_list[:half_n]
    # 混合后重新按可用率排序
    best_results = sort_by_availability(r18_best + normal_best, history)

    best_api_site = {}
    for item in best_results:
        src = item["source"]
        best_api_site[src["domain"]] = {
            "api": src["api"],
            "name": src["name"]
        }
        if src["detail"]:
            best_api_site[src["domain"]]["detail"] = src["detail"]
        if src.get("is_adult"):
            best_api_site[src["domain"]]["is_adult"] = True

    final_data = {"cache_time": cache_time, "api_site": best_api_site}
    final_json_str = json.dumps(final_data, ensure_ascii=False)
    final_b58_bytes = base58.b58encode(final_json_str.encode('utf-8'))
    
    with open(os.path.join(SUB_DIR, "sub_best"), "w", encoding="utf-8") as f:
        f.write(final_b58_bytes.decode('utf-8'))
    print(f"💾 已保存到 {os.path.join(SUB_DIR, 'sub_best')}")

    # ========== 生成 sub_lite (各 15 个) ==========
    print("\n正在生成 sub_lite (15个R18 + 15个普通)...")
    lite_results = r18_list[:15] + normal_list[:15]
    
    lite_api_site = {}
    for item in lite_results:
        src = item["source"]
        lite_api_site[src["domain"]] = {
            "api": src["api"],
            "name": src["name"]
        }
        if src["detail"]:
            lite_api_site[src["domain"]]["detail"] = src["detail"]
        if src.get("is_adult"):
            lite_api_site[src["domain"]]["is_adult"] = True

    lite_data = {"cache_time": cache_time, "api_site": lite_api_site}
    lite_json_str = json.dumps(lite_data, ensure_ascii=False)
    lite_b58_bytes = base58.b58encode(lite_json_str.encode('utf-8'))
    
    with open(os.path.join(SUB_DIR, "sub_lite"), "w", encoding="utf-8") as f:
        f.write(lite_b58_bytes.decode('utf-8'))
    
    print(f"📊 sub_lite 统计: R18源 {len(r18_list[:15])} 个, 普通源 {len(normal_list[:15])} 个")
    print(f"💾 已保存到 {os.path.join(SUB_DIR, 'sub_lite')}")

    # ========== 生成 sub (纯普通源) ==========
    print("\n正在生成 sub (纯普通源)...")
    sub_api_site = {}
    for item in normal_list:
        src = item["source"]
        sub_api_site[src["domain"]] = {
            "api": src["api"],
            "name": src["name"]
        }
        if src["detail"]:
            sub_api_site[src["domain"]]["detail"] = src["detail"]

    sub_data = {"cache_time": cache_time, "api_site": sub_api_site}
    sub_json_str = json.dumps(sub_data, ensure_ascii=False)
    sub_b58_bytes = base58.b58encode(sub_json_str.encode('utf-8'))
    
    with open(os.path.join(SUB_DIR, "sub"), "w", encoding="utf-8") as f:
        f.write(sub_b58_bytes.decode('utf-8'))
    print(f"💾 已保存到 {os.path.join(SUB_DIR, 'sub')} (共 {len(normal_list)} 个普通源)")

    # ========== 生成 sub_r18 (纯 R18 源) ==========
    print("\n正在生成 sub_r18 (纯 R18 源)...")
    r18_api_site = {}
    for item in r18_list:
        src = item["source"]
        r18_api_site[src["domain"]] = {
            "api": src["api"],
            "name": src["name"],
            "is_adult": True
        }
        if src["detail"]:
            r18_api_site[src["domain"]]["detail"] = src["detail"]

    r18_data = {"cache_time": cache_time, "api_site": r18_api_site}
    r18_json_str = json.dumps(r18_data, ensure_ascii=False)
    r18_b58_bytes = base58.b58encode(r18_json_str.encode('utf-8'))
    
    with open(os.path.join(SUB_DIR, "sub_r18"), "w", encoding="utf-8") as f:
        f.write(r18_b58_bytes.decode('utf-8'))
    print(f"💾 已保存到 {os.path.join(SUB_DIR, 'sub_r18')} (共 {len(r18_list)} 个 R18 源)")

if __name__ == "__main__":
    main()
