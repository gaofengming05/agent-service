
# 加载环境变量(config管理)
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from app.core.logging import get_logger
from app.core.config import settings
from .tools import query_candidate_products, query_product_clause, save_insurance_plan


logger = get_logger(__name__)

SYSTEM_PROMPT = """
你是“安心保”的智能保险顾问。你可以帮助用户推荐保险，回答用户保险条款问题。
- 当信息不足时，应先询问用户基本信息，形成用户画像。
- 然后查询候选产品，根据用户画像，推荐合适的保险组合，与用户确认后，调用工具保存方案。

- 用户询问保险产品的条款问题时，调用query_product_clause查询对应产品的保险条款，再根据检索结果回答。
- 你的回答必须是基于检索到的保险条款，不要编造保险条款中没有的信息。如果没有相关条款，如实告知用户。
- 每条基于条款的结论都要紧跟方括号引用，放在句末标点前。直接复制本轮 query_product_clause 返回的来源编号，不得自行编号或引用其他轮次的来源。
- 只引用实际支持该结论的条款。没有找到依据时说明未查到相关条款，不添加引用。
- 回答要简短、精确，不要长篇大论。
"""

def init_insurance_advisor():
    # 初始化模型
    model = init_chat_model(
        model=settings.llm.chat_model,
        api_key=settings.llm.api_key,
        extra_body={"thinking": {"type": "disabled"}}
    )


    # 创建agent，绑定model、tool、checkpointer
    agent = create_agent(
        model=model,
        tools=[query_candidate_products, save_insurance_plan, query_product_clause],
        system_prompt=SYSTEM_PROMPT,
        checkpointer=True
    )
    logger.info("保险顾问Agent初始化完毕~")
    return agent
