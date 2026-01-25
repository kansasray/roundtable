#!/usr/bin/env python3
"""Streamlit web application for AI Roundtable Discussion and Wargame Simulation."""

import asyncio
import streamlit as st
from typing import Dict, List, Optional, Type

from config import Config
from models import ChatGPTModel, ClaudeModel, GeminiModel, GrokModel, BaseModel
from engine import DiscussionEngine, ConsensusGenerator, WargameEngine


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


def run_async(coro):
    """Run an async coroutine in a synchronous context."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def check_password() -> bool:
    """Check if the user has entered the correct password."""
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if st.session_state.authenticated:
        return True

    st.title("AI Roundtable")
    st.markdown("---")

    password = st.text_input("Please enter the password", type="password", key="password_input")

    if st.button("Login", type="primary"):
        try:
            correct_password = st.secrets.get("APP_PASSWORD", "")
            if password and password == correct_password:
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("Incorrect password")
        except Exception:
            st.error("Password not configured. Please set APP_PASSWORD in secrets.")

    return False


@st.cache_resource
def get_available_models() -> Dict[str, BaseModel]:
    """Get available models that have valid API keys."""
    available = {}
    for key in Config.DEFAULT_MODELS:
        api_key = Config.get_api_key(key)
        if api_key and api_key != f"your_{key}_api_key_here":
            try:
                model_class = MODEL_CLASSES.get(key)
                if model_class:
                    available[key] = model_class()
            except Exception as e:
                st.warning(f"Failed to initialize {key}: {e}")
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
                models.append(model_class())
            except Exception as e:
                st.error(f"Failed to initialize {key}: {e}")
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
                    initialized_cache[model_name] = model_class()
                except Exception as e:
                    st.error(f"Failed to initialize {model_name}: {e}")
                    return None
        models[role] = initialized_cache[model_name]

    return models


def display_token_usage(models) -> None:
    """Display token usage statistics."""
    st.markdown("### Token Usage Statistics")

    total_input = 0
    total_output = 0
    seen_models = set()

    if isinstance(models, dict):
        model_list = list(models.values())
    else:
        model_list = models

    cols = st.columns(len(set(id(m) for m in model_list)))
    col_idx = 0

    for model in model_list:
        model_id = id(model)
        if model_id in seen_models:
            continue
        seen_models.add(model_id)

        input_tokens, output_tokens = model.get_token_usage()
        total_input += input_tokens
        total_output += output_tokens

        with cols[col_idx]:
            st.metric(
                label=model.format_header(),
                value=f"{input_tokens + output_tokens:,}",
                delta=f"In: {input_tokens:,} / Out: {output_tokens:,}"
            )
        col_idx += 1

    st.info(f"**Total**: Input {total_input:,} / Output {total_output:,} (Total {total_input + total_output:,} tokens)")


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
        st.markdown("### First Round - Initial Responses")
        with st.spinner("AI models are formulating their initial responses..."):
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
            st.markdown(f"### Discussion Round {i}")
            with st.spinner(f"Discussion round {i} in progress..."):
                round_responses = await engine.run_discussion_round(question, i)

            for model in models:
                header = model_headers[model.name]
                response = round_responses.get(model.name, "")
                with st.expander(f"{header}", expanded=True):
                    st.markdown(response)
                output_text += f"\n\n## {header} (Round {i})\n{response}"

    # Generate consensus
    with response_placeholder.container():
        st.markdown("### Generating Consensus")
        with st.spinner("Synthesizing a consensus conclusion..."):
            consensus_generator = ConsensusGenerator(models)
            model_used, consensus = await consensus_generator.generate(
                question,
                engine.get_all_responses(),
            )

        st.success(f"Consensus generated by {model_used.format_header()}")
        st.markdown("---")
        st.markdown(consensus)
        output_text += f"\n\n## Consensus (by {model_used.format_header()})\n{consensus}"

    return output_text


def roundtable_ui():
    """Display the roundtable discussion UI."""
    st.header("AI Roundtable Discussion")
    st.markdown("Let multiple AI models discuss a question and reach a consensus.")

    # Get available models
    available_models = get_available_models()

    if len(available_models) < 2:
        st.error("At least 2 AI models are required for a discussion. Please configure API keys.")
        st.markdown("**Available models:**")
        for key in Config.DEFAULT_MODELS:
            has_key = Config.get_api_key(key)
            status = "Configured" if has_key else "Not configured"
            emoji = Config.MODELS[key].get("emoji", "")
            name = Config.MODELS[key].get("name", key)
            env_var = Config.MODELS[key].get("api_key_env", "")
            st.markdown(f"- {emoji} {name}: {status} (`{env_var}`)")
        return

    # Input section
    with st.form("discussion_form"):
        question = st.text_area(
            "Enter the question to discuss",
            placeholder="What is the best programming language?",
            height=100,
        )

        col1, col2 = st.columns(2)

        with col1:
            selected_models = st.multiselect(
                "Select participating AI models",
                options=list(available_models.keys()),
                default=list(available_models.keys()),
                format_func=get_model_display_name,
            )

        with col2:
            rounds = st.slider(
                "Number of discussion rounds",
                min_value=1,
                max_value=Config.MAX_ROUNDS,
                value=Config.DEFAULT_ROUNDS,
            )

        submitted = st.form_submit_button("Start Discussion", type="primary")

    # Run discussion
    if submitted:
        if not question.strip():
            st.error("Please enter a question to discuss.")
            return

        if len(selected_models) < 2:
            st.error("Please select at least 2 AI models.")
            return

        st.markdown("---")
        st.subheader(f"Question: {question}")

        # Initialize fresh models for this discussion
        models = initialize_models_for_discussion(selected_models)

        if len(models) < 2:
            st.error("Failed to initialize enough models.")
            return

        response_placeholder = st.empty()

        try:
            run_async(run_discussion_async(question, models, rounds, response_placeholder))

            st.markdown("---")
            display_token_usage(models)

        except Exception as e:
            st.error(f"An error occurred: {e}")
            import traceback
            st.code(traceback.format_exc())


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
                st.markdown(f"### Gray Zone Turn {i + 1}")
                with st.spinner(f"Gray zone turn {i + 1} in progress..."):
                    results = await engine.run_gray_zone_turn()

                formatted = engine.format_gray_zone_results(results)
                st.markdown(formatted)

                if results.get("war_triggered"):
                    st.warning(engine.transition_to_war())
                    break
        else:
            engine.state.war_trigger_event = "Gray zone escalation - China decides to launch military action"
            st.warning(engine.transition_to_war())

        engine.state.turn = 0

    # War phase
    for i in range(rounds):
        with output_placeholder.container():
            st.markdown(f"### War Turn {i + 1}")
            with st.spinner(f"War turn {i + 1} in progress..."):
                results = await engine.run_turn()

            formatted = engine.format_turn_results(results)

            with st.expander(f"Turn {i + 1} Details", expanded=True):
                st.markdown(formatted)

            is_over, reason = engine.is_game_over()
            if is_over:
                st.markdown(engine.get_final_summary(reason))
                return

    # Final summary
    with output_placeholder.container():
        st.markdown(engine.get_final_summary("Maximum rounds reached - War continues"))


def wargame_ui():
    """Display the wargame simulation UI."""
    st.header("Taiwan Strait Wargame Simulation")
    st.markdown("A turn-based military simulation between Axis Powers and Allied Forces.")

    # Get available models
    available_models = get_available_models()
    model_keys = list(available_models.keys())

    if len(model_keys) < 4:
        st.warning(f"Wargame requires 4 AI models. Only {len(model_keys)} available.")
        st.markdown("**Configure API keys for the following models:**")
        for key in Config.DEFAULT_MODELS:
            has_key = Config.get_api_key(key)
            status = "Configured" if has_key else "Not configured"
            st.markdown(f"- {get_model_display_name(key)}: {status}")

    # Role assignment
    st.subheader("Role Assignment")

    col1, col2 = st.columns(2)

    with col1:
        china_model = st.selectbox(
            "China (Attacker)",
            options=model_keys,
            index=model_keys.index(DEFAULT_ROLE_ASSIGNMENTS["china"]) if DEFAULT_ROLE_ASSIGNMENTS["china"] in model_keys else 0,
            format_func=get_model_display_name,
            key="china_model",
        )

        taiwan_model = st.selectbox(
            "Taiwan (Defender)",
            options=model_keys,
            index=model_keys.index(DEFAULT_ROLE_ASSIGNMENTS["taiwan"]) if DEFAULT_ROLE_ASSIGNMENTS["taiwan"] in model_keys else min(1, len(model_keys)-1),
            format_func=get_model_display_name,
            key="taiwan_model",
        )

    with col2:
        usa_model = st.selectbox(
            "USA / Allied Forces (Intervener)",
            options=model_keys,
            index=model_keys.index(DEFAULT_ROLE_ASSIGNMENTS["usa"]) if DEFAULT_ROLE_ASSIGNMENTS["usa"] in model_keys else min(2, len(model_keys)-1),
            format_func=get_model_display_name,
            key="usa_model",
        )

        referee_model = st.selectbox(
            "Referee (Assessor)",
            options=model_keys,
            index=model_keys.index(DEFAULT_ROLE_ASSIGNMENTS["referee"]) if DEFAULT_ROLE_ASSIGNMENTS["referee"] in model_keys else min(3, len(model_keys)-1),
            format_func=get_model_display_name,
            key="referee_model",
        )

    # Simulation settings
    st.subheader("Simulation Settings")

    # Landing zone selection with checkbox
    landing_zone_options = {
        "multi": "🔱 多點同時登陸 - 北中南同時登陸，分散守軍",
        "north": "🎯 北部登陸 - 從桃園、新北海岸登陸，直取台北",
        "central": "✂️ 中部登陸 - 從台中港登陸，切斷南北補給線",
        "south": "⚓ 南部登陸 - 從高雄港登陸，奪取海軍基地",
    }

    enable_landing_zone = st.checkbox(
        "Pre-determined Landing Zone (預設登陸地點)",
        value=False,
        help="Enable to pre-select a landing zone. If disabled, landing zone will be determined dynamically based on battle development.",
    )

    if enable_landing_zone:
        landing_zone = st.selectbox(
            "Landing Zone Strategy (登陸策略)",
            options=list(landing_zone_options.keys()),
            format_func=lambda x: landing_zone_options[x],
            index=0,
            help="Choose where the PLA will land. Central landing cuts north-south supply lines.",
        )
    else:
        landing_zone = None
        st.caption("⏳ 登陸地點將視戰局發展動態決定 (Landing zone determined by battle development)")

    col1, col2, col3 = st.columns(3)

    with col1:
        rounds = st.slider(
            "War phase rounds",
            min_value=1,
            max_value=15,
            value=3,
        )

    with col2:
        gray_zone = st.checkbox(
            "Start with gray zone phase",
            value=False,
            help="Begin with gray zone operations before escalating to war",
        )

    with col3:
        gray_zone_rounds = st.slider(
            "Gray zone rounds",
            min_value=1,
            max_value=10,
            value=5,
            disabled=not gray_zone,
        )

    # Start simulation
    if st.button("Start Simulation", type="primary"):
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
            st.error(f"Missing API keys for: {', '.join(missing)}")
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
            st.error(f"An error occurred: {e}")
            import traceback
            st.code(traceback.format_exc())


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

    # Check password
    if not check_password():
        st.stop()

    # Sidebar navigation
    st.sidebar.title("AI Roundtable")
    st.sidebar.markdown("---")

    mode = st.sidebar.radio(
        "Select Mode",
        options=["Roundtable Discussion", "Wargame Simulation"],
        index=0,
    )

    st.sidebar.markdown("---")
    st.sidebar.markdown("### Available Models")

    for key in Config.DEFAULT_MODELS:
        has_key = bool(Config.get_api_key(key))
        status = "" if has_key else ""
        st.sidebar.markdown(f"{status} {get_model_display_name(key)}")

    st.sidebar.markdown("---")
    st.sidebar.markdown(
        "**Note**: Configure API keys in Streamlit secrets or `.env` file."
    )

    # Logout button
    if st.sidebar.button("Logout"):
        st.session_state.authenticated = False
        st.rerun()

    # Main content
    if mode == "Roundtable Discussion":
        roundtable_ui()
    else:
        wargame_ui()


if __name__ == "__main__":
    main()
