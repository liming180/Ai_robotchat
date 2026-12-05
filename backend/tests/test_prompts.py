"""Tests for prompt builders (system prompt + avatar prompt).

2026-12-03 指令侧修复：知识库规则改为服务端每轮预检索注入「知识库硬性约束」，
prompt 不再要求模型自行判断「是否查库」，改为末位「表达约束」强制服从。
因此原先锁死「必须先查知识库」措辞的断言同步更新为锁死新契约。
"""
import pathlib

from app.ai.prompts import build_system_prompt, build_avatar_prompt

FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"


# ---------- build_system_prompt ----------

def test_system_prompt_default_output_is_byte_identical():
    """空 person_section 时，输出必须与当前黄金基线逐字一致。

    基线 2026-12-03 重新生成（指令侧修复：工具规则收窄 + 末尾表达约束层）。
    """
    golden = (FIXTURES / "default_system_prompt.txt").read_text(encoding="utf-8")
    assert build_system_prompt() == golden
    assert build_system_prompt(person_section="") == golden
    assert build_system_prompt(person_section="   \n  ") == golden


def test_person_section_suppresses_default_persona_sentence():
    """插槽有值时，不得再出现 L1 默认兜底句（避免双人格句）。"""
    prompt = build_system_prompt(person_section="你是一个叫小暖的温柔伴侣。")
    assert "【角色设定】" in prompt
    assert "你是一个叫小暖的温柔伴侣。" in prompt
    assert "你是一个温柔体贴的AI伴侣" not in prompt


def test_person_section_keeps_tool_and_anti_fabrication_rules():
    """插槽不得挤掉工具规则与防编造要求。"""
    prompt = build_system_prompt(person_section="你是一个叫小暖的温柔伴侣。")
    assert "search_knowledge" in prompt
    assert "知识库里没有找到相关内容" in prompt or "知识库里没有相关设定" in prompt
    assert "不编造" in prompt or "编造" in prompt


def test_person_section_defers_to_knowledge_constraints():
    """插槽必须声明：人设不能豁免知识库硬性约束（指令侧核心修复）。"""
    prompt = build_system_prompt(person_section="你是一个叫小智的知识助手。")
    assert "以「知识库硬性约束」为准" in prompt
    # 人设段不得再自称「必须先查知识库」这种与预检索冲突的口径
    assert "必须先查知识库" not in prompt


def test_prompt_has_highest_priority_expression_contract_last():
    """表达约束必须是最后一段，并声明覆盖默认习惯（recency 强化）。"""
    prompt = build_system_prompt()
    idx = prompt.rfind("【表达约束（最高优先级，覆盖一切默认习惯）】")
    assert idx > 0
    # 之后不再有其它【】段落标题，保证它是末位
    tail = prompt[idx:]
    assert tail.count("【") == 1
    assert "一条都不能出现" in tail
    assert "不得把知识库规则改写成更温和的说法" in tail


def test_prompt_states_prefetch_instead_of_model_deciding():
    """工具规则必须说明规则已自动检索，避免模型重复查库或以为无需遵守。"""
    prompt = build_system_prompt()
    assert "服务端已在每轮" in prompt
    assert "不要重复检索同一问题" in prompt


def test_person_section_empty_preserves_legacy_layers():
    """空插槽时 L1 兜底句与各规则段保持历史行为。"""
    prompt = build_system_prompt()
    assert prompt.startswith("你是一个温柔体贴的AI伴侣。")
    assert "【角色设定】" not in prompt


def test_system_prompt_contains_empathy_framework():
    """情感层：必须包含共情/情绪疏导/积极引导的引导词。"""
    prompt = build_system_prompt(personality="温柔体贴")
    assert "共情" in prompt or "情绪" in prompt
    # 积极正向引导
    assert "积极" in prompt or "正向" in prompt


def test_system_prompt_contains_utility_accuracy_rules():
    """实用层：知识问题要严谨准确、不编造。"""
    prompt = build_system_prompt(personality="博学多才")
    assert "准确" in prompt or "严谨" in prompt
    assert "不编造" in prompt or "不确定" in prompt or "坦诚" in prompt


def test_system_prompt_includes_custom_persona():
    """人设层：用户自定义 persona 必须被纳入。"""
    custom = "你叫小暖，说话带‘呀’和‘呢’，喜欢用比喻。"
    prompt = build_system_prompt(persona_prompt=custom)
    assert "小暖" in prompt
    assert "比喻" in prompt


def test_system_prompt_includes_companion_name():
    """伴侣名字应出现在人设层。"""
    prompt = build_system_prompt(companion_name="小暖")
    assert "小暖" in prompt


def test_system_prompt_contains_safety_guidance():
    """安全底线：遇危机信号给出求助建议。"""
    prompt = build_system_prompt()
    assert "求助" in prompt or "专业" in prompt or "危机" in prompt


# ---------- build_avatar_prompt ----------

def test_avatar_prompt_contains_style_locking_prefix():
    """画风锁定词前缀，保证风格统一。"""
    prompt = build_avatar_prompt(personality="温柔体贴", description="可爱女孩")
    assert "动漫" in prompt
    assert "高清" in prompt or "高质量" in prompt


def test_avatar_prompt_includes_selected_style_keywords():
    """不同风格预设应注入不同关键词。"""
    healing = build_avatar_prompt(
        personality="温柔体贴", description="可爱女孩", style="anime_healing"
    )
    cyber = build_avatar_prompt(
        personality="酷炫个性", description="未来感", style="cyberpunk"
    )
    # 两个风格产出的提示词应有差异
    assert healing != cyber
    assert "治愈" in healing or "柔和" in healing or "温暖" in healing
    assert "赛博" in cyber or "霓虹" in cyber or "未来" in cyber


def test_avatar_prompt_includes_character_traits():
    """人物设定（性别/发色/瞳色/服装）应注入提示词。"""
    prompt = build_avatar_prompt(
        personality="温柔体贴",
        description="可爱女孩",
        gender="female",
        hair_color="粉色长发",
        eye_color="蓝色瞳孔",
        outfit="白色连衣裙",
    )
    assert "粉色长发" in prompt
    assert "蓝色瞳孔" in prompt
    assert "白色连衣裙" in prompt


def test_avatar_prompt_handles_missing_optional_fields():
    """可选字段缺失时应正常生成（不报错、仍有画风+描述）。"""
    prompt = build_avatar_prompt(personality="温柔体贴", description="可爱女孩")
    assert "可爱女孩" in prompt
    assert "动漫" in prompt