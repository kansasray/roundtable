#!/usr/bin/env python3
"""CLI entry point for the AI Roundtable Discussion System."""

import argparse
import asyncio
import sys
from typing import Dict, List, Optional, Type

from config import Config
from models import ChatGPTModel, ClaudeModel, GeminiModel, GrokModel, BaseModel
from engine import DiscussionEngine, ConsensusGenerator
from utils.formatting import Formatter


# Model class mapping
MODEL_CLASSES: Dict[str, Type[BaseModel]] = {
    "chatgpt": ChatGPTModel,
    "claude": ClaudeModel,
    "gemini": GeminiModel,
    "grok": GrokModel,
}


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="AI 圓桌討論系統 - 讓多個 AI 針對問題進行討論並達成共識",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例：
  python main.py "什麼是最好的程式語言？"
  python main.py "AI 會取代人類嗎？" --rounds 3
  python main.py "問題" --models chatgpt,claude
  python main.py "問題" --verbose
        """,
    )

    parser.add_argument(
        "question",
        type=str,
        nargs="?",
        default=None,
        help="要討論的問題",
    )

    parser.add_argument(
        "--rounds",
        "-r",
        type=int,
        default=Config.DEFAULT_ROUNDS,
        help=f"討論輪數 (預設: {Config.DEFAULT_ROUNDS}，最多: {Config.MAX_ROUNDS})",
    )

    parser.add_argument(
        "--models",
        "-m",
        type=str,
        default=None,
        help="要使用的 AI 模型，用逗號分隔 (預設: 全部)",
    )

    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="顯示詳細輸出",
    )

    parser.add_argument(
        "--list-models",
        action="store_true",
        help="列出所有可用的 AI 模型",
    )

    return parser.parse_args()


def get_requested_models(models_arg: Optional[str]) -> List[str]:
    """Parse the models argument into a list of model keys.

    Args:
        models_arg: Comma-separated model keys or None

    Returns:
        List of model keys
    """
    if models_arg is None:
        return Config.DEFAULT_MODELS.copy()

    requested = [m.strip().lower() for m in models_arg.split(",")]
    valid = []
    for model in requested:
        if model in MODEL_CLASSES:
            valid.append(model)
        else:
            Formatter.print_error(f"未知的模型: {model}")

    return valid


def initialize_models(model_keys: List[str]) -> List[BaseModel]:
    """Initialize the requested AI models.

    Args:
        model_keys: List of model keys to initialize

    Returns:
        List of initialized model instances
    """
    models = []
    for key in model_keys:
        model_class = MODEL_CLASSES.get(key)
        if model_class:
            try:
                models.append(model_class())
            except Exception as e:
                Formatter.print_error(f"初始化 {key} 失敗: {e}")
    return models


def print_token_usage(models: List[BaseModel]) -> None:
    """Print token usage statistics for all models."""
    print("\n📊 Token 使用統計：")
    print("━" * 50)

    total_input = 0
    total_output = 0

    for model in models:
        input_tokens, output_tokens = model.get_token_usage()
        total_input += input_tokens
        total_output += output_tokens
        print(f"  {model.format_header()}：輸入 {input_tokens:,} / 輸出 {output_tokens:,}")

    print("━" * 50)
    print(f"  總計：輸入 {total_input:,} / 輸出 {total_output:,} (共 {total_input + total_output:,} tokens)")
    print()


async def run_discussion(
    question: str,
    models: List[BaseModel],
    rounds: int,
    verbose: bool,
) -> None:
    """Run the full discussion process.

    Args:
        question: The question to discuss
        models: List of initialized models
        rounds: Number of discussion rounds
        verbose: Whether to show verbose output
    """
    # Create model header mapping
    model_headers = {model.name: model.format_header() for model in models}

    # Print the question
    Formatter.print_question(question)

    if verbose:
        Formatter.print_info(
            f"參與者: {', '.join(model_headers.values())}"
        )
        Formatter.print_info(f"討論輪數: {rounds}")

    # Initialize the discussion engine
    engine = DiscussionEngine(
        models=models,
        rounds=rounds,
        verbose=verbose,
    )

    # Run first round
    if verbose:
        print("\n正在進行第一輪回答...")

    first_round = await engine.run_first_round(question)
    Formatter.print_first_round(first_round, model_headers)

    # Run discussion rounds
    for i in range(1, rounds + 1):
        if verbose:
            print(f"\n正在進行討論第 {i} 輪...")

        round_responses = await engine.run_discussion_round(question, i)
        Formatter.print_discussion_round(i, round_responses, model_headers)

    # Generate consensus
    if verbose:
        print("\n正在生成共識結論...")

    consensus_generator = ConsensusGenerator(models)
    model_used, consensus = await consensus_generator.generate(
        question,
        engine.get_all_responses(),
    )

    Formatter.print_consensus(consensus, model_used.format_header())

    # Print token usage
    print_token_usage(models)


def main() -> int:
    """Main entry point."""
    args = parse_args()

    # Handle list-models flag
    if args.list_models:
        available = Config.get_available_models(Config.DEFAULT_MODELS)
        Formatter.print_available_models(available, Config.MODELS)
        return 0

    # Check if question is provided
    if not args.question:
        Formatter.print_error("請提供要討論的問題")
        return 1

    # Get requested models
    requested = get_requested_models(args.models)
    if not requested:
        Formatter.print_error("沒有指定有效的模型")
        return 1

    # Validate API keys
    validation = Config.validate_api_keys(requested)
    available = [m for m, valid in validation.items() if valid]
    missing = [m for m, valid in validation.items() if not valid]

    if missing:
        Formatter.print_missing_keys(missing, Config.MODELS)

    if not available:
        Formatter.print_error("沒有可用的模型（請確認 .env 中的 API keys）")
        return 1

    # Validate rounds
    rounds = min(max(1, args.rounds), Config.MAX_ROUNDS)
    if rounds != args.rounds:
        Formatter.print_info(f"討論輪數已調整為 {rounds}")

    # Need at least 2 models for discussion
    if len(available) < 2:
        Formatter.print_error("需要至少 2 個 AI 模型才能進行討論")
        return 1

    # Initialize models
    models = initialize_models(available)
    if len(models) < 2:
        Formatter.print_error("模型初始化失敗")
        return 1

    # Run the discussion
    try:
        asyncio.run(run_discussion(
            question=args.question,
            models=models,
            rounds=rounds,
            verbose=args.verbose,
        ))
    except KeyboardInterrupt:
        print("\n\n討論已中斷")
        return 130
    except Exception as e:
        Formatter.print_error(f"執行時發生錯誤: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
