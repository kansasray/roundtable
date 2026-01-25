"""Output formatting utilities."""

from typing import Dict, List


class Formatter:
    """Formatter for displaying discussion output."""

    SEPARATOR = "━" * 50

    @staticmethod
    def print_header(text: str) -> None:
        """Print a section header."""
        print(f"\n{text}")
        print(Formatter.SEPARATOR)

    @staticmethod
    def print_question(question: str) -> None:
        """Print the question being discussed."""
        print(f"\n🎯 問題：{question}")

    @staticmethod
    def print_first_round(responses: Dict[str, str], model_headers: Dict[str, str]) -> None:
        """Print the first round of responses.

        Args:
            responses: Dict mapping model names to responses
            model_headers: Dict mapping model names to formatted headers
        """
        Formatter.print_header("📢 第一輪回答：")
        for name, response in responses.items():
            header = model_headers.get(name, name)
            print(f"\n{header}：")
            print(response)
            print()

    @staticmethod
    def print_discussion_round(
        round_num: int,
        responses: Dict[str, str],
        model_headers: Dict[str, str],
    ) -> None:
        """Print a discussion round.

        Args:
            round_num: The round number
            responses: Dict mapping model names to responses
            model_headers: Dict mapping model names to formatted headers
        """
        Formatter.print_header(f"💬 討論第 {round_num} 輪：")
        for name, response in responses.items():
            header = model_headers.get(name, name)
            print(f"\n{header}：")
            print(response)
            print()

    @staticmethod
    def print_consensus(consensus: str, model_header: str) -> None:
        """Print the consensus conclusion.

        Args:
            consensus: The consensus text
            model_header: The formatted header of the model that generated it
        """
        Formatter.print_header("✅ 共識結論：")
        print(f"(由 {model_header} 總結)\n")
        print(consensus)
        print()

    @staticmethod
    def print_error(message: str) -> None:
        """Print an error message."""
        print(f"\n❌ 錯誤：{message}")

    @staticmethod
    def print_info(message: str) -> None:
        """Print an info message."""
        print(f"\nℹ️  {message}")

    @staticmethod
    def print_available_models(models: List[str], model_configs: Dict) -> None:
        """Print the list of available models.

        Args:
            models: List of available model keys
            model_configs: Model configuration dict
        """
        print("\n可用的 AI 模型：")
        for key in models:
            config = model_configs.get(key, {})
            emoji = config.get("emoji", "")
            name = config.get("name", key)
            print(f"  {emoji} {name} ({key})")

    @staticmethod
    def print_missing_keys(missing: List[str], model_configs: Dict) -> None:
        """Print warning about missing API keys.

        Args:
            missing: List of model keys with missing API keys
            model_configs: Model configuration dict
        """
        print("\n⚠️  以下模型缺少 API key，將被跳過：")
        for key in missing:
            config = model_configs.get(key, {})
            name = config.get("name", key)
            env_var = config.get("api_key_env", "")
            print(f"  - {name} (需要設定 {env_var})")
