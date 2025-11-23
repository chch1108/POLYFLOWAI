import os
from dotenv import load_dotenv
from google import genai

# ----------------------------------------------------
# Load API key
# ----------------------------------------------------
load_dotenv()
GEMINI_KEY = os.getenv("GEMINI_API_KEY")

if GEMINI_KEY:
    client = genai.Client(api_key=GEMINI_KEY)
    use_llm = True
else:
    use_llm = False
    client = None
    print("[WARN] GEMINI_API_KEY not set — using fallback heuristic suggestions.")


# ----------------------------------------------------
# Low-risk message
# ----------------------------------------------------
def get_low_risk_message():
    return "👍 此層風險低，參數設定穩定，無需調整。"


# ----------------------------------------------------
# Fallback (no API key or request fail)
# ----------------------------------------------------
def fallback(params):
    wt = params.get("等待時間(s)")
    ls = params.get("抬升速度(μm/s)")

    msgs = []
    if wt is not None:
        msgs.append(f"建議適度增加等待時間（目前 {wt} s），以加強樹脂回流。")

    if ls is not None:
        msgs.append(f"建議降低抬升速度（目前 {ls} μm/s），以減少拉伸造成的回流不完全。")

    if not msgs:
        msgs.append("建議檢查薄壁區域或調整支撐布局。")

    return "\n".join(msgs)


# ----------------------------------------------------
# LLM Suggestion
# ----------------------------------------------------
def get_llm_recommendation(params: dict, top_features: list):
    """
    若無金鑰 -> fallback
    若有金鑰 -> 使用 gemini-2.0-flash / gemini-1.5-flash 等生成內容
    """
    if not use_llm:
        return fallback(params)

    prompt = f"""
你是 DLP 光固化 3D 列印專家。模型偵測到此層可能存在「樹脂回流不完全」問題。

以下是此層的製程參數與最重要的風險特徵：

【參數】
{params}

【最重要的特徵】
{top_features}

請用「繁體中文」提供 **兩項明確可執行的製程改善建議**，每項需包含：
1. 建議內容  
2. 為何有助於改善回流  
"""

    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt
        )
        return response.text
    except Exception as e:
        print("[LLM ERROR]", e)
        return fallback(params)
