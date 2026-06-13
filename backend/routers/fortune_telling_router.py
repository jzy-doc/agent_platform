import json
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from auth import get_current_user
from database import get_db
from models import User
from fortune_telling import build_report
from rag_engine import RAGEngine

router = APIRouter(prefix="/api/fortune", tags=["fortune_telling"])


class FortuneRequest(BaseModel):
    solar_date: str = Field(..., description="公历出生日期，格式 YYYY-MM-DD")
    hour: int = Field(..., ge=0, le=23, description="出生小时 0-23")
    gender: str = Field(..., description="性别：男 或 女")
    use_llm_refine: bool = Field(default=False, description="是否用LLM深度解读")


class PalaceStarOut(BaseModel):
    地支: str
    天干: str
    星曜: List[str]


class DaXianOut(BaseModel):
    宫地支: str
    天干: str
    起运岁: int
    止运岁: int


class ZiweiOut(BaseModel):
    命宫地支: str
    命宫干支: str
    身宫地支: str
    五行局: int
    紫微在: str
    天府在: str
    格局总分: int


class FortuneResponse(BaseModel):
    报告: dict
    llm_解读: Optional[str] = None


@router.post("/report", response_model=FortuneResponse)
async def get_fortune_report(
    data: FortuneRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if data.gender not in ('男', '女'):
        raise HTTPException(status_code=400, detail="性别只能为 男 或 女")

    if not current_user.api_key:
        raise HTTPException(status_code=400, detail="请先在设置中配置 API Key")

    result = build_report(data.solar_date, data.hour, data.gender)

    if 'error' in result:
        raise HTTPException(status_code=400, detail=result['error'])

    llm_text = None
    if data.use_llm_refine:
        llm_text = await _llm_refine(result, current_user, db)

    return FortuneResponse(报告=result, llm_解读=llm_text)


async def _llm_refine(result: dict, current_user: User, db: Session):
    """调用用户配置的 LLM 模型进行深度解读"""
    import aiohttp

    # 从知识库检索相关内容
    rag = RAGEngine(db)

    query = (
        f"八字格局 {result.get('八字', {}).get('格局', '')} "
        f"用神 {result.get('交叉验证', {}).get('主要用神五行', '')} "
        f"{result.get('八字', {}).get('日主', '')}日主性格分析"
    )

    docs = await rag.retrieve(kb_id=0, query=query, top_k=5)
    await rag.close()

    if docs:
        context = "【参考知识库内容】\n\n" + "\n\n".join(
            f"[文档{i+1} - {d['filename']}]\n{d['content']}\n"
            for i, d in enumerate(docs)
        ) + "\n\n"
    else:
        context = ""

    system_prompt = (
        "你是一个专业的中国传统命理师，精通八字、紫微斗数、大六壬、六爻和奇门遁甲。"
        "用户会提供一份基于其出生日期自动排盘生成的命理数据，"
        "请你根据这些数据进行深度解读，包括：\n"
        "1. 性格特点分析\n"
        "2. 事业财运建议\n"
        "3. 感情婚姻分析\n"
        "4. 流年运势判断\n"
        "5. 趋吉避凶建议\n\n"
        "解读时请结合知识库中的经典命理典籍内容，保持专业、客观、有深度的风格。"
        "请用中文回答，语言流畅自然。"
    )

    payload = {
        "model": current_user.model or "gpt-4o-mini",
        "input": [{
            "type": "message",
            "role": "user",
            "content": [{
                "type": "input_text",
                "text": (
                    f"{context}"
                    f"【自动排盘数据】\n{json.dumps(result, ensure_ascii=False, indent=2)}\n\n"
                    "请基于以上数据，进行深度命理解读。"
                )
            }]
        }],
        "stream": False,
        "instructions": system_prompt,
    }

    base_url = current_user.ai_base_url or "https://api.openai.com/v1"
    headers = {
        "Authorization": f"Bearer {current_user.api_key}",
        "Content-Type": "application/json",
    }

    endpoint = f"{base_url.rstrip('/')}/responses"
    timeout = aiohttp.ClientTimeout(total=120)

    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(endpoint, json=payload, headers=headers) as resp:
                if resp.status != 200:
                    error_text = await resp.text()
                    return f"LLM 调用失败 ({resp.status}): {error_text[:200]}"
                data_resp = await resp.json()
                return data_resp.get("output", [{}])[0].get("content", [{}])[0].get("text", "")
    except Exception as e:
        return f"LLM 调用异常: {str(e)}"
