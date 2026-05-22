#!/usr/bin/env python3
"""Streamlit web application for AI Roundtable Discussion and Wargame Simulation."""

import asyncio
import hmac
import logging
import time
import traceback
from typing import Dict, List, Optional, Type

import streamlit as st

from config import Config
from models import ChatGPTModel, ClaudeModel, GeminiModel, GrokModel, BaseModel
from engine import DiscussionEngine, ConsensusGenerator, WargameEngine


logger = logging.getLogger("roundtable.app")

# Login throttling: lock out after this many consecutive failures.
MAX_LOGIN_ATTEMPTS = 5
LOGIN_LOCKOUT_SECONDS = 60

# Model class mapping
MODEL_CLASSES: Dict[str, Type[BaseModel]] = {
    "chatgpt": ChatGPTModel,
    "claude": ClaudeModel,
    "gemini": GeminiModel,
    "grok": GrokModel,
}

# Default role assignments for wargame
DEFAULT_ROLE_ASSIGNMENTS = {
    "china": "grok",
    "taiwan": "claude",
    "usa": "gemini",
    "referee": "chatgpt",
}

# =============================================================================
# Translations
# =============================================================================

TRANSLATIONS = {
    "zh-TW": {
        # Common
        "app_title": "AI 圓桌會議",
        "login": "登入",
        "logout": "登出",
        "password_prompt": "請輸入密碼",
        "incorrect_password": "密碼錯誤",
        "password_not_configured": "密碼未設定，請在 secrets 中設定 APP_PASSWORD。",
        "login_locked": "登入嘗試次數過多，請於 {seconds} 秒後再試。",
        "select_mode": "選擇模式",
        "available_models": "可用模型",
        "api_key_note": "**注意**：請在 Streamlit secrets 或 `.env` 檔案中設定 API 金鑰。",
        "configured": "已設定",
        "not_configured": "未設定",
        "error_occurred": "發生錯誤",
        "failed_to_initialize": "初始化失敗",
        "token_usage": "Token 使用統計",
        "total": "總計",
        "input": "輸入",
        "output": "輸出",
        "tokens": "tokens",
        "model_version": "模型版本",

        # Language
        "language": "語言",
        "lang_zh": "繁體中文",
        "lang_en": "English",

        # Modes
        "mode_roundtable": "圓桌討論",
        "mode_wargame": "兵棋推演",

        # Roundtable
        "roundtable_header": "AI 圓桌討論",
        "roundtable_desc": "讓多個 AI 模型討論問題並達成共識。",
        "enter_question": "輸入要討論的問題",
        "question_placeholder": "最好的程式語言是什麼？",
        "select_models": "選擇參與的 AI 模型",
        "discussion_rounds": "討論回合數",
        "start_discussion": "開始討論",
        "question_label": "問題",
        "first_round": "第一輪 - 初始回應",
        "discussion_round": "討論第 {n} 輪",
        "generating_consensus": "產生共識中",
        "consensus_by": "共識（由 {model} 生成）",
        "ai_formulating": "AI 模型正在形成初始回應...",
        "discussion_in_progress": "討論第 {n} 輪進行中...",
        "synthesizing_consensus": "正在綜合共識結論...",
        "need_2_models": "討論至少需要 2 個 AI 模型，請設定 API 金鑰。",
        "select_2_models": "請選擇至少 2 個 AI 模型。",
        "enter_question_error": "請輸入要討論的問題。",
        "init_failed": "初始化模型數量不足。",

        # Wargame
        "wargame_header": "台海兵棋推演",
        "wargame_desc": "軸心國與同盟國之間的回合制軍事模擬。",
        "need_4_models": "兵棋推演需要 4 個 AI 模型，目前只有 {n} 個可用。",
        "configure_api_keys": "請設定以下模型的 API 金鑰：",
        "role_assignment": "角色分配",
        "china_attacker": "中國（進攻方）",
        "taiwan_defender": "台灣（防守方）",
        "usa_intervener": "美國/盟軍（干預方）",
        "referee_assessor": "裁判（評估方）",
        "simulation_settings": "模擬設定",
        "predetermined_landing": "預設登陸地點",
        "predetermined_landing_help": "啟用以預先選擇登陸地點。若停用，登陸地點將視戰局發展動態決定。",
        "landing_strategy": "登陸策略",
        "landing_help": "選擇解放軍登陸地點。中部登陸可切斷南北補給線。",
        "landing_undecided": "⏳ 登陸地點將視戰局發展動態決定",
        "war_rounds": "戰爭階段回合數",
        "gray_zone_checkbox": "從灰色地帶階段開始",
        "gray_zone_help": "從灰色地帶行動開始，再升級至戰爭",
        "gray_zone_rounds": "灰色地帶回合數",
        "start_simulation": "開始模擬",
        "missing_api_keys": "缺少 API 金鑰",
        "gray_zone_turn": "灰色地帶第 {n} 回合",
        "gray_zone_in_progress": "灰色地帶第 {n} 回合進行中...",
        "war_turn": "戰爭第 {n} 回合",
        "war_turn_in_progress": "戰爭第 {n} 回合進行中...",
        "turn_details": "第 {n} 回合詳情",
        "max_rounds_reached": "達到最大回合數 - 戰爭持續中",
        "gray_zone_escalation": "灰色地帶升級 - 中國決定發動軍事行動",

        # Landing zones
        "landing_multi": "🔱 多點同時登陸 - 北中南同時登陸，分散守軍",
        "landing_north": "🎯 北部登陸 - 從桃園、新北海岸登陸，直取台北",
        "landing_central": "✂️ 中部登陸 - 從台中港登陸，切斷南北補給線",
        "landing_south": "⚓ 南部登陸 - 從高雄港登陸，奪取海軍基地",
    },
    "en": {
        # Common
        "app_title": "AI Roundtable",
        "login": "Login",
        "logout": "Logout",
        "password_prompt": "Please enter the password",
        "incorrect_password": "Incorrect password",
        "password_not_configured": "Password not configured. Please set APP_PASSWORD in secrets.",
        "login_locked": "Too many login attempts. Please try again in {seconds} seconds.",
        "select_mode": "Select Mode",
        "available_models": "Available Models",
        "api_key_note": "**Note**: Configure API keys in Streamlit secrets or `.env` file.",
        "configured": "Configured",
        "not_configured": "Not configured",
        "error_occurred": "An error occurred",
        "failed_to_initialize": "Failed to initialize",
        "token_usage": "Token Usage Statistics",
        "total": "Total",
        "input": "Input",
        "output": "Output",
        "tokens": "tokens",
        "model_version": "Model Version",

        # Language
        "language": "Language",
        "lang_zh": "繁體中文",
        "lang_en": "English",

        # Modes
        "mode_roundtable": "Roundtable Discussion",
        "mode_wargame": "Wargame Simulation",

        # Roundtable
        "roundtable_header": "AI Roundtable Discussion",
        "roundtable_desc": "Let multiple AI models discuss a question and reach a consensus.",
        "enter_question": "Enter the question to discuss",
        "question_placeholder": "What is the best programming language?",
        "select_models": "Select participating AI models",
        "discussion_rounds": "Number of discussion rounds",
        "start_discussion": "Start Discussion",
        "question_label": "Question",
        "first_round": "First Round - Initial Responses",
        "discussion_round": "Discussion Round {n}",
        "generating_consensus": "Generating Consensus",
        "consensus_by": "Consensus (by {model})",
        "ai_formulating": "AI models are formulating their initial responses...",
        "discussion_in_progress": "Discussion round {n} in progress...",
        "synthesizing_consensus": "Synthesizing a consensus conclusion...",
        "need_2_models": "At least 2 AI models are required for a discussion. Please configure API keys.",
        "select_2_models": "Please select at least 2 AI models.",
        "enter_question_error": "Please enter a question to discuss.",
        "init_failed": "Failed to initialize enough models.",

        # Wargame
        "wargame_header": "Taiwan Strait Wargame Simulation",
        "wargame_desc": "A turn-based military simulation between Axis Powers and Allied Forces.",
        "need_4_models": "Wargame requires 4 AI models. Only {n} available.",
        "configure_api_keys": "Configure API keys for the following models:",
        "role_assignment": "Role Assignment",
        "china_attacker": "China (Attacker)",
        "taiwan_defender": "Taiwan (Defender)",
        "usa_intervener": "USA / Allied Forces (Intervener)",
        "referee_assessor": "Referee (Assessor)",
        "simulation_settings": "Simulation Settings",
        "predetermined_landing": "Pre-determined Landing Zone",
        "predetermined_landing_help": "Enable to pre-select a landing zone. If disabled, landing zone will be determined dynamically based on battle development.",
        "landing_strategy": "Landing Zone Strategy",
        "landing_help": "Choose where the PLA will land. Central landing cuts north-south supply lines.",
        "landing_undecided": "⏳ Landing zone determined by battle development",
        "war_rounds": "War phase rounds",
        "gray_zone_checkbox": "Start with gray zone phase",
        "gray_zone_help": "Begin with gray zone operations before escalating to war",
        "gray_zone_rounds": "Gray zone rounds",
        "start_simulation": "Start Simulation",
        "missing_api_keys": "Missing API keys for",
        "gray_zone_turn": "Gray Zone Turn {n}",
        "gray_zone_in_progress": "Gray zone turn {n} in progress...",
        "war_turn": "War Turn {n}",
        "war_turn_in_progress": "War turn {n} in progress...",
        "turn_details": "Turn {n} Details",
        "max_rounds_reached": "Maximum rounds reached - War continues",
        "gray_zone_escalation": "Gray zone escalation - China decides to launch military action",

        # Landing zones
        "landing_multi": "🔱 Multi-point Landing - Simultaneous landing in north, central, south",
        "landing_north": "🎯 Northern Landing - Land from Taoyuan/New Taipei, assault Taipei",
        "landing_central": "✂️ Central Landing - Land from Taichung Port, cut north-south supply lines",
        "landing_south": "⚓ Southern Landing - Land from Kaohsiung Port, capture naval base",
    },
}


def get_text(key: str, **kwargs) -> str:
    """Get translated text for the current language."""
    lang = st.session_state.get("language", "zh-TW")
    text = TRANSLATIONS.get(lang, TRANSLATIONS["zh-TW"]).get(key, key)
    if kwargs:
        text = text.format(**kwargs)
    return text


def t(key: str, **kwargs) -> str:
    """Shorthand for get_text."""
    return get_text(key, **kwargs)


def run_async(coro):
    """Run an async coroutine in a synchronous context.

    Uses ``asyncio.run`` so the event loop's lifecycle (including async
    HTTP client cleanup) is managed consistently. ``asyncio.run`` creates
    a fresh loop, runs the coroutine, and shuts down async generators
    before closing — avoiding the ``RuntimeError: Event loop is closed``
    class of bugs that arises when reusing a manually-closed loop.
    """
    return asyncio.run(coro)


def get_configured_password(secrets=None) -> str:
    """Return the configured APP_PASSWORD, or "" if it is not set.

    ``st.secrets`` is a ``Secrets`` mapping that supports ``in`` and
    ``[]`` lookup. Earlier Streamlit releases (within this project's
    ``streamlit>=1.30.0`` floor) did NOT expose a ``.get()`` method, so
    calling ``st.secrets.get(...)`` raised ``AttributeError`` and silently
    broke login entirely. We therefore use the ``"KEY" in secrets``
    membership check, which works on every supported Streamlit version
    (and matches the pattern already used in ``config.py``).

    Args:
        secrets: Mapping to read from. Defaults to ``st.secrets``.

    Returns:
        The configured password string, or "" when absent / on error.
    """
    if secrets is None:
        secrets = st.secrets
    try:
        if "APP_PASSWORD" in secrets:
            return str(secrets["APP_PASSWORD"])
        return ""
    except Exception:
        logger.exception("Failed to read APP_PASSWORD from secrets")
        return ""


def check_password() -> bool:
    """Check if the user has entered the correct password."""
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    # Initialize language in session state (before authentication)
    if "language" not in st.session_state:
        st.session_state.language = "zh-TW"

    if st.session_state.authenticated:
        return True

    st.title(t("app_title"))
    st.markdown("---")

    # Language selector on login page
    col1, col2 = st.columns([3, 1])
    with col2:
        lang_options = {"zh-TW": "繁體中文", "en": "English"}
        selected_lang = st.selectbox(
            t("language"),
            options=list(lang_options.keys()),
            format_func=lambda x: lang_options[x],
            index=0 if st.session_state.language == "zh-TW" else 1,
            key="login_lang_select",
        )
        if selected_lang != st.session_state.language:
            st.session_state.language = selected_lang
            st.rerun()

    # Initialize login-throttling state.
    if "login_failures" not in st.session_state:
        st.session_state.login_failures = 0
    if "login_locked_until" not in st.session_state:
        st.session_state.login_locked_until = 0.0

    password = st.text_input(t("password_prompt"), type="password", key="password_input")

    if st.button(t("login"), type="primary", key="login"):
        now = time.monotonic()

        # Reject while locked out after too many failed attempts.
        if now < st.session_state.login_locked_until:
            wait = int(st.session_state.login_locked_until - now) + 1
            st.error(t("login_locked", seconds=wait))
            return False

        # Read the configured password via a membership check (never
        # ``.get()`` — see get_configured_password for why).
        correct_password = get_configured_password()

        if not correct_password:
            st.error(t("password_not_configured"))
            return False

        # Constant-time comparison to avoid leaking the password via
        # response-timing differences.
        if password and hmac.compare_digest(str(password), str(correct_password)):
            st.session_state.authenticated = True
            st.session_state.login_failures = 0
            st.session_state.login_locked_until = 0.0
            st.rerun()
        else:
            st.session_state.login_failures += 1
            if st.session_state.login_failures >= MAX_LOGIN_ATTEMPTS:
                st.session_state.login_locked_until = now + LOGIN_LOCKOUT_SECONDS
                st.session_state.login_failures = 0
                st.error(t("login_locked", seconds=LOGIN_LOCKOUT_SECONDS))
            else:
                st.error(t("incorrect_password"))

    return False


def get_available_models() -> Dict[str, bool]:
    """Get available models that have valid API keys.

    Returns a dict of model_key -> bool (has valid API key).
    Note: No longer caches model instances since they depend on variant selection.
    """
    available = {}
    for key in Config.DEFAULT_MODELS:
        api_key = Config.get_api_key(key)
        if api_key and api_key != f"your_{key}_api_key_here":
            available[key] = True
    return available


def get_model_display_name(key: str) -> str:
    """Get display name for a model."""
    config = Config.MODELS.get(key, {})
    emoji = config.get("emoji", "")
    name = config.get("name", key)
    return f"{emoji} {name}"


def initialize_models_for_discussion(selected_keys: List[str]) -> List[BaseModel]:
    """Initialize models for discussion."""
    models = []
    for key in selected_keys:
        model_class = MODEL_CLASSES.get(key)
        if model_class:
            try:
                variant_id = st.session_state.get("model_variants", {}).get(key)
                models.append(model_class(model_id=variant_id))
            except Exception as e:
                st.error(f"{t('failed_to_initialize')} {key}: {e}")
    return models


def initialize_models_for_wargame(role_assignments: Dict[str, str]) -> Optional[Dict[str, BaseModel]]:
    """Initialize models for wargame with role assignments."""
    models = {}
    initialized_cache = {}

    for role, model_name in role_assignments.items():
        if model_name not in initialized_cache:
            model_class = MODEL_CLASSES.get(model_name)
            if model_class:
                try:
                    variant_id = st.session_state.get("model_variants", {}).get(model_name)
                    initialized_cache[model_name] = model_class(model_id=variant_id)
                except Exception as e:
                    st.error(f"{t('failed_to_initialize')} {model_name}: {e}")
                    return None
        models[role] = initialized_cache[model_name]

    return models


def display_token_usage(models) -> None:
    """Display token usage statistics.

    A single model instance may be shared across multiple wargame roles,
    so the list is de-duplicated by object identity *before* allocating
    columns — this keeps the column count and the iteration in sync.
    """
    st.markdown(f"### {t('token_usage')}")

    total_input = 0
    total_output = 0

    if isinstance(models, dict):
        model_list = list(models.values())
    else:
        model_list = models

    # De-duplicate by identity once, preserving first-seen order.
    unique_models = list({id(m): m for m in model_list}.values())

    if not unique_models:
        return

    cols = st.columns(len(unique_models))

    for col, model in zip(cols, unique_models):
        input_tokens, output_tokens = model.get_token_usage()
        total_input += input_tokens
        total_output += output_tokens

        with col:
            st.metric(
                label=model.format_header(),
                value=f"{input_tokens + output_tokens:,}",
                delta=f"{t('input')}: {input_tokens:,} / {t('output')}: {output_tokens:,}"
            )

    st.info(f"**{t('total')}**: {t('input')} {total_input:,} / {t('output')} {total_output:,} ({t('total')} {total_input + total_output:,} {t('tokens')})")


# =============================================================================
# Roundtable Discussion UI
# =============================================================================

async def run_discussion_async(
    question: str,
    models: List[BaseModel],
    rounds: int,
    response_placeholder,
) -> str:
    """Run the discussion asynchronously and update UI."""
    model_headers = {model.name: model.format_header() for model in models}

    engine = DiscussionEngine(
        models=models,
        rounds=rounds,
        verbose=False,
    )

    output_text = ""

    # First round
    with response_placeholder.container():
        st.markdown(f"### {t('first_round')}")
        with st.spinner(t("ai_formulating")):
            first_round = await engine.run_first_round(question)

        for model in models:
            header = model_headers[model.name]
            response = first_round.get(model.name, "")
            with st.expander(f"{header}", expanded=True):
                st.markdown(response)
            output_text += f"\n\n## {header}\n{response}"

    # Discussion rounds
    for i in range(1, rounds + 1):
        with response_placeholder.container():
            st.markdown(f"### {t('discussion_round', n=i)}")
            with st.spinner(t("discussion_in_progress", n=i)):
                round_responses = await engine.run_discussion_round(question, i)

            for model in models:
                header = model_headers[model.name]
                response = round_responses.get(model.name, "")
                with st.expander(f"{header}", expanded=True):
                    st.markdown(response)
                output_text += f"\n\n## {header} (Round {i})\n{response}"

    # Generate consensus
    with response_placeholder.container():
        st.markdown(f"### {t('generating_consensus')}")
        with st.spinner(t("synthesizing_consensus")):
            consensus_generator = ConsensusGenerator(models)
            model_used, consensus = await consensus_generator.generate(
                question,
                engine.get_all_responses(),
            )

        st.success(t("consensus_by", model=model_used.format_header()))
        st.markdown("---")
        st.markdown(consensus)
        output_text += f"\n\n## Consensus (by {model_used.format_header()})\n{consensus}"

    return output_text


def roundtable_ui():
    """Display the roundtable discussion UI."""
    st.header(t("roundtable_header"))
    st.markdown(t("roundtable_desc"))

    # Get available models
    available_models = get_available_models()

    if len(available_models) < 2:
        st.error(t("need_2_models"))
        st.markdown(f"**{t('available_models')}:**")
        for key in Config.DEFAULT_MODELS:
            has_key = Config.get_api_key(key)
            status = t("configured") if has_key else t("not_configured")
            emoji = Config.MODELS[key].get("emoji", "")
            name = Config.MODELS[key].get("name", key)
            env_var = Config.MODELS[key].get("api_key_env", "")
            st.markdown(f"- {emoji} {name}: {status} (`{env_var}`)")
        return

    # Input section
    with st.form("discussion_form"):
        question = st.text_area(
            t("enter_question"),
            placeholder=t("question_placeholder"),
            height=100,
        )

        col1, col2 = st.columns(2)

        with col1:
            selected_models = st.multiselect(
                t("select_models"),
                options=list(available_models.keys()),
                default=list(available_models.keys()),
                format_func=get_model_display_name,
            )

        with col2:
            rounds = st.slider(
                t("discussion_rounds"),
                min_value=1,
                max_value=Config.MAX_ROUNDS,
                value=Config.DEFAULT_ROUNDS,
            )

        submitted = st.form_submit_button(t("start_discussion"), type="primary")

    # Run discussion
    if submitted:
        if not question.strip():
            st.error(t("enter_question_error"))
            return

        if len(selected_models) < 2:
            st.error(t("select_2_models"))
            return

        st.markdown("---")
        st.subheader(f"{t('question_label')}: {question}")

        # Initialize fresh models for this discussion
        models = initialize_models_for_discussion(selected_models)

        if len(models) < 2:
            st.error(t("init_failed"))
            return

        response_placeholder = st.empty()

        try:
            run_async(run_discussion_async(question, models, rounds, response_placeholder))

            st.markdown("---")
            display_token_usage(models)

        except Exception as e:
            # Show a friendly message to the user; keep the full traceback
            # in the server log only (avoids leaking internal paths /
            # package versions / call chains to the browser).
            st.error(f"{t('error_occurred')}: {e}")
            logger.error("Discussion run failed:\n%s", traceback.format_exc())


# =============================================================================
# Wargame Simulation UI
# =============================================================================

async def run_wargame_async(
    models: Dict[str, BaseModel],
    rounds: int,
    gray_zone: bool,
    gray_zone_rounds: int,
    output_placeholder,
    landing_zone: str = "multi",
) -> None:
    """Run the wargame simulation asynchronously."""
    engine = WargameEngine(models=models, scenario="taiwan_strait", landing_zone=landing_zone)

    # Setup phase
    with output_placeholder.container():
        setup_text = await engine.run_setup_phase(start_with_gray_zone=gray_zone)
        st.markdown(setup_text)

    # Gray zone phase
    if gray_zone:
        for i in range(gray_zone_rounds):
            with output_placeholder.container():
                st.markdown(f"### {t('gray_zone_turn', n=i + 1)}")
                with st.spinner(t("gray_zone_in_progress", n=i + 1)):
                    results = await engine.run_gray_zone_turn()

                formatted = engine.format_gray_zone_results(results)
                st.markdown(formatted)

                if results.get("war_triggered"):
                    st.warning(engine.transition_to_war())
                    break
        else:
            engine.state.war_trigger_event = t("gray_zone_escalation")
            st.warning(engine.transition_to_war())

        engine.state.turn = 0

    # War phase
    for i in range(rounds):
        with output_placeholder.container():
            st.markdown(f"### {t('war_turn', n=i + 1)}")
            with st.spinner(t("war_turn_in_progress", n=i + 1)):
                results = await engine.run_turn()

            formatted = engine.format_turn_results(results)

            with st.expander(t("turn_details", n=i + 1), expanded=True):
                st.markdown(formatted)

            is_over, reason = engine.is_game_over()
            if is_over:
                st.markdown(engine.get_final_summary(reason))
                return

    # Final summary
    with output_placeholder.container():
        st.markdown(engine.get_final_summary(t("max_rounds_reached")))


def wargame_ui():
    """Display the wargame simulation UI."""
    st.header(t("wargame_header"))
    st.markdown(t("wargame_desc"))

    # Get available models
    available_models = get_available_models()
    model_keys = list(available_models.keys())

    if len(model_keys) < 4:
        st.warning(t("need_4_models", n=len(model_keys)))
        st.markdown(f"**{t('configure_api_keys')}**")
        for key in Config.DEFAULT_MODELS:
            has_key = Config.get_api_key(key)
            status = t("configured") if has_key else t("not_configured")
            st.markdown(f"- {get_model_display_name(key)}: {status}")

    # Role assignment
    st.subheader(t("role_assignment"))

    col1, col2 = st.columns(2)

    with col1:
        china_model = st.selectbox(
            t("china_attacker"),
            options=model_keys,
            index=model_keys.index(DEFAULT_ROLE_ASSIGNMENTS["china"]) if DEFAULT_ROLE_ASSIGNMENTS["china"] in model_keys else 0,
            format_func=get_model_display_name,
            key="china_model",
        )

        taiwan_model = st.selectbox(
            t("taiwan_defender"),
            options=model_keys,
            index=model_keys.index(DEFAULT_ROLE_ASSIGNMENTS["taiwan"]) if DEFAULT_ROLE_ASSIGNMENTS["taiwan"] in model_keys else min(1, len(model_keys)-1),
            format_func=get_model_display_name,
            key="taiwan_model",
        )

    with col2:
        usa_model = st.selectbox(
            t("usa_intervener"),
            options=model_keys,
            index=model_keys.index(DEFAULT_ROLE_ASSIGNMENTS["usa"]) if DEFAULT_ROLE_ASSIGNMENTS["usa"] in model_keys else min(2, len(model_keys)-1),
            format_func=get_model_display_name,
            key="usa_model",
        )

        referee_model = st.selectbox(
            t("referee_assessor"),
            options=model_keys,
            index=model_keys.index(DEFAULT_ROLE_ASSIGNMENTS["referee"]) if DEFAULT_ROLE_ASSIGNMENTS["referee"] in model_keys else min(3, len(model_keys)-1),
            format_func=get_model_display_name,
            key="referee_model",
        )

    # Simulation settings
    st.subheader(t("simulation_settings"))

    # Landing zone selection with checkbox
    landing_zone_options = {
        "multi": t("landing_multi"),
        "north": t("landing_north"),
        "central": t("landing_central"),
        "south": t("landing_south"),
    }

    enable_landing_zone = st.checkbox(
        t("predetermined_landing"),
        value=False,
        help=t("predetermined_landing_help"),
    )

    if enable_landing_zone:
        landing_zone = st.selectbox(
            t("landing_strategy"),
            options=list(landing_zone_options.keys()),
            format_func=lambda x: landing_zone_options[x],
            index=0,
            help=t("landing_help"),
        )
    else:
        landing_zone = None
        st.caption(t("landing_undecided"))

    col1, col2, col3 = st.columns(3)

    with col1:
        rounds = st.slider(
            t("war_rounds"),
            min_value=1,
            max_value=15,
            value=3,
        )

    with col2:
        gray_zone = st.checkbox(
            t("gray_zone_checkbox"),
            value=False,
            help=t("gray_zone_help"),
        )

    with col3:
        gray_zone_rounds = st.slider(
            t("gray_zone_rounds"),
            min_value=1,
            max_value=10,
            value=5,
            disabled=not gray_zone,
        )

    # Start simulation
    if st.button(t("start_simulation"), type="primary"):
        role_assignments = {
            "china": china_model,
            "taiwan": taiwan_model,
            "usa": usa_model,
            "referee": referee_model,
        }

        # Validate API keys
        needed_models = set(role_assignments.values())
        validation = Config.validate_api_keys(list(needed_models))
        missing = [m for m, valid in validation.items() if not valid]

        if missing:
            st.error(f"{t('missing_api_keys')}: {', '.join(missing)}")
            return

        st.markdown("---")

        # Initialize models
        models = initialize_models_for_wargame(role_assignments)
        if models is None:
            return

        output_placeholder = st.empty()

        try:
            run_async(run_wargame_async(
                models=models,
                rounds=rounds,
                gray_zone=gray_zone,
                gray_zone_rounds=gray_zone_rounds,
                output_placeholder=output_placeholder,
                landing_zone=landing_zone,
            ))

            st.markdown("---")
            display_token_usage(models)

        except Exception as e:
            # Show a friendly message to the user; keep the full traceback
            # in the server log only.
            st.error(f"{t('error_occurred')}: {e}")
            logger.error("Wargame run failed:\n%s", traceback.format_exc())


# =============================================================================
# Main App
# =============================================================================

def main():
    """Main entry point for the Streamlit app."""
    st.set_page_config(
        page_title="AI Roundtable",
        page_icon="",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # Initialize language in session state
    if "language" not in st.session_state:
        st.session_state.language = "zh-TW"

    # Initialize model variants in session state
    if "model_variants" not in st.session_state:
        st.session_state.model_variants = {
            key: Config.MODELS[key]["model_id"]
            for key in Config.DEFAULT_MODELS
        }

    # Check password
    if not check_password():
        st.stop()

    # Sidebar navigation
    st.sidebar.title(t("app_title"))
    st.sidebar.markdown("---")

    # Language selector in sidebar
    lang_options = {"zh-TW": t("lang_zh"), "en": t("lang_en")}
    selected_lang = st.sidebar.selectbox(
        t("language"),
        options=list(lang_options.keys()),
        format_func=lambda x: lang_options[x],
        index=0 if st.session_state.language == "zh-TW" else 1,
        key="sidebar_lang_select",
    )
    if selected_lang != st.session_state.language:
        st.session_state.language = selected_lang
        st.rerun()

    st.sidebar.markdown("---")

    mode_options = [t("mode_roundtable"), t("mode_wargame")]
    mode = st.sidebar.radio(
        t("select_mode"),
        options=mode_options,
        index=0,
    )

    st.sidebar.markdown("---")
    st.sidebar.markdown(f"### {t('available_models')}")

    for key in Config.DEFAULT_MODELS:
        has_key = bool(Config.get_api_key(key))
        status = "✅" if has_key else "❌"
        st.sidebar.markdown(f"{status} {get_model_display_name(key)}")

    st.sidebar.markdown("---")
    st.sidebar.markdown(f"### {t('model_version')}")

    for key in Config.DEFAULT_MODELS:
        has_key = bool(Config.get_api_key(key))
        if has_key:
            variants = Config.MODELS[key].get("variants", [])
            if variants:
                variant_options = [v["id"] for v in variants]
                variant_names = {v["id"]: v["name"] for v in variants}
                current = st.session_state.model_variants.get(key, Config.MODELS[key]["model_id"])
                selected = st.sidebar.selectbox(
                    f"{Config.MODELS[key]['emoji']} {Config.MODELS[key]['name']}",
                    options=variant_options,
                    index=variant_options.index(current) if current in variant_options else 0,
                    format_func=lambda x, names=variant_names: names.get(x, x),
                    key=f"variant_{key}",
                )
                st.session_state.model_variants[key] = selected

    st.sidebar.markdown("---")
    st.sidebar.markdown(t("api_key_note"))

    # Logout button
    if st.sidebar.button(t("logout")):
        st.session_state.authenticated = False
        st.rerun()

    # Main content
    if mode == t("mode_roundtable"):
        roundtable_ui()
    else:
        wargame_ui()


if __name__ == "__main__":
    main()
