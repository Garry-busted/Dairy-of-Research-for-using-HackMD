import os
import datetime
import re
import requests

# --- 設定區 ---
HACKMD_TOKEN = "13LYF32ER95MYDKSY7K9CFABPOL10UUTGM5IKTLW8R7CISHM7C"
NOTE_ID = "ryMVfHe1zg" 
HEADERS = {
    "Authorization": f"Bearer {HACKMD_TOKEN}",
    "Content-Type": "application/json"
}
BASE_URL = "https://api.hackmd.io/v1" 

DATE_HEADING_RE = re.compile(r'^## 📅\s*(\d{4}-\d{2}-\d{2})[:：]', re.MULTILINE)

# 檢查日期格式是否為 YYYY-MM-DD
def validate_date_input(date_str):
    try:
        return datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return None

# 解析單一日誌區塊的日期
def parse_entry_date(entry_block):
    match = DATE_HEADING_RE.search(entry_block)
    if match:
        return datetime.datetime.strptime(match.group(1), "%Y-%m-%d").date()
    return None

# 將現有內容與新日誌合併，並依日期排序
def build_sorted_note_content(old_content, new_entry):
    old_content = old_content.strip()
    if not old_content:
        return new_entry.strip() + "\n\n---"

    first_date_match = DATE_HEADING_RE.search(old_content)
    if not first_date_match:
        return old_content + "\n\n" + new_entry.strip() + "\n\n---"

    preamble = old_content[: first_date_match.start()].strip()
    dated_content = old_content[first_date_match.start():].strip()
    entry_blocks = [block.strip() for block in re.split(r'\n-{3,}\s*\n', dated_content) if block.strip()]

    parsed_entries = []
    for block in entry_blocks:
        entry_date = parse_entry_date(block)
        if entry_date is None:
            return old_content + "\n\n" + new_entry.strip() + "\n\n---"
        parsed_entries.append((entry_date, block))

    new_entry_date = parse_entry_date(new_entry)
    if new_entry_date is None:
        return old_content + "\n\n" + new_entry.strip() + "\n\n---"

    parsed_entries.append((new_entry_date, new_entry.strip()))
    parsed_entries.sort(key=lambda item: item[0])

    ordered_content = "\n\n---\n\n".join(entry for _, entry in parsed_entries)
    if preamble:
        return preamble + "\n\n" + ordered_content + "\n\n---"
    return ordered_content + "\n\n---"


def get_input_data():
    """收集使用者輸入，並以字典形式回傳內部變數"""
    print("=== 🚀 研究日誌登錄 ===")
    
    # 日期：預設帶入今日
    today_str = datetime.date.today().strftime("%Y-%m-%d")
    while True:
        date_input = input(f"建檔日期 ({today_str}): ").strip()
        if not date_input:
            date_input = today_str
        if validate_date_input(date_input):
            break
        print("日期格式錯誤，請輸入 YYYY-MM-DD，例如 2026-05-12。")
        
    # 標題
    title = input("標題: ").strip()
    
    # 內容：終端機多行輸入
    print("內容 (輸入多行，完成後請在獨立的新行輸入 'EOF' 並按 Enter):")
    content_lines = []
    while True:
        line = input()
        if line.strip() == "EOF":
            break
        content_lines.append(line)
    content = "\n".join(content_lines)
    
    return {
        "date": date_input,
        "title": title,
        "content": content
    }

def format_to_markdown(data):
    """將輸入的資料轉換為美觀的 Markdown 格式"""
    md_entry = f"\n\n## 📅 {data['date']}：{data['title']}\n\n{data['content']}\n\n---"
    return md_entry

def update_hackmd(new_markdown_str):
    """透過 API 更新 HackMD 筆記"""
    note_url = f"{BASE_URL}/notes/{NOTE_ID}"
    
    # 1. 取得當前筆記的舊內容
    response = requests.get(note_url, headers=HEADERS)
    if response.status_code != 200:
        print("❌ 讀取 HackMD 失敗！請檢查 Token 或 Note ID。")
        return False
    
    old_content = response.json().get("content", "")
    
    # 2. 將新日誌與舊內容依日期排序後合併
    updated_content = build_sorted_note_content(old_content, new_markdown_str)
    
    # 3. 送出 PATCH 要求更新筆記 (這一步底層才會用到 JSON 傳輸)
    patch_resp = requests.patch(note_url, headers=HEADERS, json={"content": updated_content})
    
    if patch_resp.status_code == 202:
        print("✅ 成功同步至 HackMD！")
        return True
    else:
        print(f"❌ 寫入失敗: {patch_resp.text}")
        return False

def main():
    while True:
        data = get_input_data()
        new_md = format_to_markdown(data)
        
        # 終端機預覽最終排版結果
        print("\n=== 預覽送出的 Markdown 內容 ===")
        print(new_md)
        print("================================")
        
        confirm = input("是否確認填寫完畢送出？(y/n): ").strip().lower()
        if confirm == 'y':
            print("正在同步資料...")
            if update_hackmd(new_md):
                break
        else:
            print("\n已取消送出，請重新填寫。\n")

if __name__ == "__main__":
    main()