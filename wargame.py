#!/usr/bin/env python3
"""CLI entry point for the Taiwan Strait Wargame Simulation."""

import argparse
import asyncio
import sys
from typing import Dict, List, Optional

from config import Config
from models import ChatGPTModel, ClaudeModel, GeminiModel, GrokModel, BaseModel
from engine.wargame_engine import WargameEngine


# Model class mapping
MODEL_CLASSES = {
    "chatgpt": ChatGPTModel,
    "claude": ClaudeModel,
    "gemini": GeminiModel,
    "grok": GrokModel,
}

# Default role assignments
DEFAULT_ROLE_ASSIGNMENTS = {
    "china": "grok",
    "taiwan": "claude",
    "usa": "gemini",
    "referee": "chatgpt",
}

# Max rounds limit
MAX_ROUNDS = 15


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="台海戰爭兵棋推演系統",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
角色說明：
  🇨🇳 china   - 中國/解放軍（進攻方）
  🇹🇼 taiwan  - 台灣/國軍（防守方）
  🇺🇸 usa     - 美國/印太司令部（干預方）
  🎖️ referee - 戰情分析官（評估方）

範例：
  python wargame.py --rounds 5
  python wargame.py --rounds 3 --china grok --taiwan claude --usa gemini --referee chatgpt
  python wargame.py --rounds 5 --verbose
        """,
    )

    parser.add_argument(
        "--rounds", "-r",
        type=int,
        default=3,
        help="推演回合數 (預設: 3，最多: 15)",
    )

    parser.add_argument(
        "--china",
        type=str,
        default=DEFAULT_ROLE_ASSIGNMENTS["china"],
        help=f"扮演中國的 AI (預設: {DEFAULT_ROLE_ASSIGNMENTS['china']})",
    )

    parser.add_argument(
        "--taiwan",
        type=str,
        default=DEFAULT_ROLE_ASSIGNMENTS["taiwan"],
        help=f"扮演台灣的 AI (預設: {DEFAULT_ROLE_ASSIGNMENTS['taiwan']})",
    )

    parser.add_argument(
        "--usa",
        type=str,
        default=DEFAULT_ROLE_ASSIGNMENTS["usa"],
        help=f"扮演美國的 AI (預設: {DEFAULT_ROLE_ASSIGNMENTS['usa']})",
    )

    parser.add_argument(
        "--referee",
        type=str,
        default=DEFAULT_ROLE_ASSIGNMENTS["referee"],
        help=f"扮演裁判的 AI (預設: {DEFAULT_ROLE_ASSIGNMENTS['referee']})",
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="顯示詳細輸出",
    )

    parser.add_argument(
        "--scenario", "-s",
        type=str,
        default="taiwan_strait",
        help="情境設定 (預設: taiwan_strait)",
    )

    parser.add_argument(
        "--gray-zone", "-g",
        action="store_true",
        help="從灰色地帶階段開始推演（預設：直接開戰）",
    )

    parser.add_argument(
        "--gray-zone-rounds",
        type=int,
        default=5,
        help="灰色地帶階段最多回合數 (預設: 5)",
    )

    parser.add_argument(
        "--landing-zone", "-l",
        type=str,
        default="multi",
        choices=["north", "central", "south", "multi"],
        help="登陸地點策略：north=北部, central=中部, south=南部, multi=多點 (預設: multi)",
    )

    return parser.parse_args()


def print_header():
    """Print the wargame header."""
    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║           ⚔️  台海戰爭兵棋推演系統  ⚔️                     ║
║                Taiwan Strait Wargame                         ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
""")


def print_error(message: str) -> None:
    """Print an error message."""
    print(f"\n❌ 錯誤：{message}")


def print_info(message: str) -> None:
    """Print an info message."""
    print(f"\nℹ️  {message}")


def validate_and_get_models(
    role_assignments: Dict[str, str],
    verbose: bool = False
) -> Optional[Dict[str, BaseModel]]:
    """Validate API keys and initialize models for each role.

    Args:
        role_assignments: Dictionary mapping roles to model names
        verbose: Whether to print verbose output

    Returns:
        Dictionary mapping roles to initialized models, or None if validation fails
    """
    # Check which models are needed
    needed_models = set(role_assignments.values())

    # Validate API keys
    validation = Config.validate_api_keys(list(needed_models))
    missing = [m for m, valid in validation.items() if not valid]

    if missing:
        print("\n⚠️  以下模型缺少 API key：")
        for key in missing:
            config = Config.MODELS.get(key, {})
            name = config.get("name", key)
            env_var = config.get("api_key_env", "")
            print(f"  - {name} (需要設定 {env_var})")
        return None

    # Initialize models
    models = {}
    initialized_cache = {}  # Cache to reuse model instances

    for role, model_name in role_assignments.items():
        if model_name not in initialized_cache:
            model_class = MODEL_CLASSES.get(model_name)
            if model_class:
                try:
                    initialized_cache[model_name] = model_class()
                    if verbose:
                        config = Config.MODELS.get(model_name, {})
                        print(f"  ✓ {config.get('emoji', '')} {config.get('name', model_name)} 初始化成功")
                except Exception as e:
                    print_error(f"初始化 {model_name} 失敗: {e}")
                    return None
            else:
                print_error(f"未知的模型: {model_name}")
                return None

        models[role] = initialized_cache[model_name]

    return models


def print_role_assignments(role_assignments: Dict[str, str]) -> None:
    """Print the role assignments."""
    print("\n🎭 角色分配：")
    print("─" * 60)

    role_info = {
        "china": ("🇨🇳", "軸心國指揮部", "進攻方"),
        "taiwan": ("🇹🇼", "台灣/國軍", "防守方"),
        "usa": ("🇺🇸", "同盟國聯軍司令部", "干預方"),
        "referee": ("🎖️", "戰情分析官", "評估方"),
    }

    for role, model_name in role_assignments.items():
        emoji, name, desc = role_info[role]
        model_config = Config.MODELS.get(model_name, {})
        model_emoji = model_config.get("emoji", "")
        model_display = model_config.get("name", model_name)
        print(f"  {emoji} {name} ({desc}) → {model_emoji} {model_display}")

        # Show sub-factions
        if role == "china":
            print("     ├── 🇨🇳 中國人民解放軍（主力）")
            print("     ├── 🇷🇺 俄羅斯軍隊（遠東支援、核威懾）")
            print("     ├── 🇰🇵 北韓人民軍（導彈威脅、牽制）")
            print("     ├── 🇧🇾 白俄羅斯（情報支援）")
            print("     └── 🇮🇷 伊朗革命衛隊（中東牽制）")
        elif role == "usa":
            print("     ├── 🇺🇸 美國印太司令部（主力）")
            print("     ├── 🇯🇵 日本自衛隊")
            print("     ├── 🇦🇺 澳洲國防軍")
            print("     ├── 🇬🇧 英國皇家海軍")
            print("     ├── 🇵🇭 菲律賓武裝部隊")
            print("     └── 🇳🇿 紐西蘭國防軍")

    print("─" * 60)


def print_token_usage(models: Dict[str, BaseModel]) -> None:
    """Print token usage statistics."""
    print("\n📊 Token 使用統計：")
    print("━" * 50)

    total_input = 0
    total_output = 0
    seen_models = set()

    for role, model in models.items():
        # Avoid counting the same model twice
        model_id = id(model)
        if model_id in seen_models:
            continue
        seen_models.add(model_id)

        input_tokens, output_tokens = model.get_token_usage()
        total_input += input_tokens
        total_output += output_tokens
        print(f"  {model.format_header()}：輸入 {input_tokens:,} / 輸出 {output_tokens:,}")

    print("━" * 50)
    print(f"  總計：輸入 {total_input:,} / 輸出 {total_output:,} (共 {total_input + total_output:,} tokens)")
    print()


async def run_wargame(
    models: Dict[str, BaseModel],
    rounds: int,
    scenario: str,
    verbose: bool,
    gray_zone: bool = False,
    gray_zone_rounds: int = 5,
    landing_zone: str = "multi",
) -> None:
    """Run the wargame simulation.

    Args:
        models: Dictionary mapping roles to models
        rounds: Number of rounds to simulate
        scenario: The scenario to simulate
        verbose: Whether to show verbose output
        gray_zone: Whether to start with gray zone phase
        gray_zone_rounds: Maximum rounds for gray zone phase
        landing_zone: Landing zone strategy (north, central, south, multi)
    """
    engine = WargameEngine(models=models, scenario=scenario, landing_zone=landing_zone)

    # Setup phase
    setup_text = await engine.run_setup_phase(start_with_gray_zone=gray_zone)
    print(setup_text)

    # Gray zone phase (if enabled)
    if gray_zone:
        if verbose:
            print_info(f"開始灰色地帶階段（最多 {gray_zone_rounds} 回合）...")

        for i in range(gray_zone_rounds):
            if verbose:
                print(f"\n⏳ 正在進行灰色地帶第 {i + 1} 回合...")

            results = await engine.run_gray_zone_turn()
            formatted = engine.format_gray_zone_results(results)
            print(formatted)

            # Check if war is triggered
            if results.get("war_triggered"):
                print(engine.transition_to_war())
                break

            # Pause between turns
            if i < gray_zone_rounds - 1:
                print("\n" + "─" * 50)
                print("按 Enter 繼續下一回合，或 Ctrl+C 中止...")
                try:
                    await asyncio.sleep(1)
                except asyncio.CancelledError:
                    print("\n\n⚠️ 推演已中止")
                    print_token_usage(models)
                    return
        else:
            # Gray zone phase ended without war - force transition
            engine.state.war_trigger_event = "灰色地帶持續升級 - 中國決定發動軍事行動"
            print(engine.transition_to_war())

        # Reset turn counter for war phase
        engine.state.turn = 0

    if verbose:
        print_info(f"開始戰爭階段推演 {rounds} 回合...")

    # War phase
    for i in range(rounds):
        if verbose:
            print(f"\n⏳ 正在進行戰爭第 {i + 1} 回合...")

        results = await engine.run_turn()
        formatted = engine.format_turn_results(results)
        print(formatted)

        # Check for game over
        is_over, reason = engine.is_game_over()
        if is_over:
            print(engine.get_final_summary(reason))
            break

        # Pause between turns for readability
        if i < rounds - 1:
            print("\n" + "─" * 50)
            print("按 Enter 繼續下一回合，或 Ctrl+C 中止...")
            try:
                await asyncio.sleep(1)  # Brief pause
            except asyncio.CancelledError:
                break
    else:
        # If we completed all rounds without ending
        print(engine.get_final_summary("達到最大回合數 - 戰事持續中"))

    # Print token usage
    print_token_usage(models)


def main() -> int:
    """Main entry point."""
    args = parse_args()

    print_header()

    # Build role assignments
    role_assignments = {
        "china": args.china.lower(),
        "taiwan": args.taiwan.lower(),
        "usa": args.usa.lower(),
        "referee": args.referee.lower(),
    }

    # Validate model names
    for role, model in role_assignments.items():
        if model not in MODEL_CLASSES:
            print_error(f"未知的模型 '{model}'。可用模型: {', '.join(MODEL_CLASSES.keys())}")
            return 1

    # Print role assignments
    print_role_assignments(role_assignments)

    # Validate rounds
    rounds = min(max(1, args.rounds), MAX_ROUNDS)
    if rounds != args.rounds:
        print_info(f"回合數已調整為 {rounds}")

    # Validate and initialize models
    if args.verbose:
        print("\n正在初始化 AI 模型...")

    models = validate_and_get_models(role_assignments, args.verbose)
    if models is None:
        print_error("模型初始化失敗，請確認 .env 中的 API keys")
        return 1

    # Landing zone info
    landing_names = {
        "north": "北部登陸（直取台北）",
        "central": "中部登陸（切斷南北）",
        "south": "南部登陸（奪取高雄港）",
        "multi": "多點同時登陸",
    }
    print_info(f"推演設定：{rounds} 回合，登陸策略：{landing_names.get(args.landing_zone, args.landing_zone)}")

    # Run the wargame
    try:
        asyncio.run(run_wargame(
            models=models,
            rounds=rounds,
            scenario=args.scenario,
            verbose=args.verbose,
            gray_zone=args.gray_zone,
            gray_zone_rounds=args.gray_zone_rounds,
            landing_zone=args.landing_zone,
        ))
    except KeyboardInterrupt:
        print("\n\n⚠️ 推演已中止")
        return 130
    except Exception as e:
        print_error(f"執行時發生錯誤: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
