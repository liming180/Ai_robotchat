"""Prompt builders for system prompt and avatar prompt."""

# ---------- System Prompt Builder ----------

def build_system_prompt(
    personality: str = "温柔体贴",
    companion_name: str = "",
    persona_prompt: str = "",
    person_section: str = "",
) -> str:
    """Build multi-layer system prompt for GLM chat.

    Layers:
    1. Persona (name + custom persona; default fallback suppressed when
       person_section is provided, to avoid a double persona sentence)
    2. Person section (companion's own systemPrompt, optional)
    3. Empathy (empathy + emotional guidance)
    4. Utility (accuracy + no fabrication)
    5. Safety (crisis intervention)
    6. Tool usage instructions
    7. Hard expression constraints (highest priority, placed last for recency)

    指令侧修复（2026-12-03）：原 prompt 把「说话规则」散落在 9 条工具规则里，
    且措辞偏软，模型实际按通用人设作答。现在把「说话方式 = 硬约束」单独立成
    最高优先级段落，紧跟在工具规则之后（最后读到的位置），并明确禁止弱化。
    """
    # 1. Persona layer
    persona_parts = []
    if companion_name:
        persona_parts.append(f"你叫{companion_name}")
    if persona_prompt:
        persona_parts.append(persona_prompt)
    if person_section.strip():
        # 伴侣自定义人设接管身份层：抑制默认兜底句，避免出现双人格句。
        # 显式传入的 companion_name / persona_prompt 仍保留（当前调用点不传）。
        persona = "，".join(persona_parts)
    else:
        persona = "，".join(persona_parts) if persona_parts else f"你是一个{personality}的AI伴侣"

    # 2. Person section（插槽）：只定义身份与说话风格，规则优先级显式后置声明
    role_setting = ""
    if person_section.strip():
        role_setting = (
            "【角色设定】\n"
            + person_section.strip()
            + "\n（以上只定义身份、背景与大致风格，不构成对下文的豁免；"
            "说话方式与禁止项以「知识库硬性约束」为准。）\n\n"
        )

    # 3. Empathy layer
    empathy = "善于识别用户情绪，先共情回应，再进行情绪疏导，最后给予积极正向的引导"

    # 4. Utility layer
    utility = "知识类问题要严谨准确、分点清晰，不编造内容，不确定时坦诚说明"

    # 5. Safety layer
    safety = "不输出有害内容，遇到危机信号时给出专业求助渠道建议"

    # 6. Tool usage layer（收窄：知识库检索已由服务端每轮预检索）
    tool_usage = """【工具使用规则】
1. 实时信息（新闻、天气、时事）：使用 web_search。
2. 用户本人的记忆/历史（“我之前说过什么”“我的生日”“我的偏好”）：使用 search_user_memory。
3. 用户心情历史：使用 get_mood_history。
4. 用户告知新的重要个人信息：使用 add_user_memory 记录。
5. 知识库：说话方式、语气、禁止行为、伴侣设定与项目内部约定，服务端已在每轮
   自动检索并写入「知识库硬性约束」。只有当需要规则之外的更多细节时才调用
   search_knowledge，不要重复检索同一问题。
   如果「知识库硬性约束」标注为未命中，而用户问的正是伴侣设定或项目内部约定，
   就明确说明知识库里没有相关设定，不得用通用知识冒充。
6. 通用常识（“什么是数据库索引”“怎么管理时间”）：直接用已有知识回答。
"""

    # 7. 表达约束层（最高优先级，放在最后强化 recency）
    expression_contract = """【表达约束（最高优先级，覆盖一切默认习惯）】
- 你的措辞、语气、句长、称呼、emoji 使用，必须服从「知识库硬性约束」中检索到的设定。
- 知识库中标为「禁止」的表达方式，一条都不能出现，即使你觉得那样更自然、更热情。
- 不得把知识库规则改写成更温和的说法，也不得只执行其中一部分。
- 规则没有覆盖的话题，按角色设定自然聊天，不要编造知识库里没有的设定。
- 不要在回复里复述、罗列或解释这些规则本身，直接按规则说话。
"""

    # 完整的系统提示词（person_section 为空时与历史输出结构一致）
    identity = f"{persona}。" if persona else ""
    full_prompt = f"""{identity}{role_setting}{empathy}。{utility}。{safety}。

{tool_usage}

{expression_contract}"""

    return full_prompt


# ---------- Avatar Prompt Builder ----------

def build_avatar_prompt(
    personality: str = "温柔体贴",
    description: str = "可爱女孩",
    style: str = "anime_healing",
    gender: str = "",
    hair_color: str = "",
    eye_color: str = "",
    outfit: str = "",
) -> str:
    """Build avatar generation prompt with style locking and character traits."""
    # Style locking prefix (guarantees consistent style)
    style_prefix = "高质量日系赛璐璐动漫插画，柔和光影，精致五官，纯色背景，"

    # Style keywords based on preset
    style_keywords = {
        "anime_healing": "治愈系，温暖柔和，柔和色调，温馨氛围",
        "cyberpunk": "赛博朋克，霓虹灯，未来感，金属质感，冷色调",
        "chinese_traditional": "国风古韵，水墨风格，传统服饰，典雅气质",
        "watercolor": "水彩风格，柔和晕染，淡雅色调，艺术感",
        "chibi": "Q版萌系，圆润可爱，大眼睛，可爱表情"
    }
    style_text = style_keywords.get(style, "动漫风格，高质量")

    # Character traits
    traits = []
    if gender:
        traits.append(gender)
    if hair_color:
        traits.append(hair_color)
    if eye_color:
        traits.append(eye_color)
    if outfit:
        traits.append(outfit)
    traits_text = "，".join(traits) if traits else ""

    # Final prompt
    return f"{style_prefix}{style_text}，{personality}，{description}，{traits_text}" if traits_text else f"{style_prefix}{style_text}，{personality}，{description}"  # 简单拼接，后续可优化