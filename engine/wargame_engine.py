"""Wargame engine for turn-based military simulation."""

import asyncio
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from copy import deepcopy

from models import BaseModel


def make_progress_bar(value: int, max_value: int = 100, width: int = 10,
                      filled: str = "█", empty: str = "░") -> str:
    """Generate a visual progress bar.

    Args:
        value: Current value (0-max_value)
        max_value: Maximum value
        width: Number of characters for the bar
        filled: Character for filled portion
        empty: Character for empty portion

    Returns:
        Progress bar string like "████████░░"
    """
    value = max(0, min(value, max_value))
    filled_count = int((value / max_value) * width)
    return filled * filled_count + empty * (width - filled_count)


def format_change(current: int, previous: int, suffix: str = "") -> str:
    """Format a change indicator.

    Args:
        current: Current value
        previous: Previous value
        suffix: Optional suffix (e.g., "%", " 人")

    Returns:
        Change string like " (🔺+5%)" for an increase, " (🔻-10 人)"
        for a decrease, or "" when there is no change (or previous is None).
    """
    if previous is None:
        return ""
    diff = current - previous
    if diff > 0:
        return f" (🔺+{diff:,}{suffix})"
    elif diff < 0:
        return f" (🔻{diff:,}{suffix})"
    return ""


def get_status_color(value: int, thresholds: Tuple[int, int] = (30, 60)) -> str:
    """Get status color emoji based on value.

    Args:
        value: Current value (0-100)
        thresholds: Tuple of (critical, warning) thresholds

    Returns:
        Color emoji: 🔴 (critical), 🟡 (warning), 🟢 (normal)
    """
    low, mid = thresholds
    if value < low:
        return "🔴"
    elif value < mid:
        return "🟡"
    return "🟢"


@dataclass
class FactionState:
    """State of a faction in the wargame."""
    name: str
    emoji: str
    forces: Dict[str, int] = field(default_factory=dict)  # air, naval, ground, missiles
    casualties: int = 0
    morale: int = 100  # 0-100
    resources: int = 100  # 0-100
    territory_control: float = 0.0  # percentage

    def to_status_string(self) -> str:
        """Convert state to readable status string."""
        forces_str = ", ".join(f"{k}: {v}%" for k, v in self.forces.items())
        return (
            f"{self.emoji} {self.name}\n"
            f"   兵力：{forces_str}\n"
            f"   傷亡：{self.casualties:,} 人\n"
            f"   士氣：{self.morale}%\n"
            f"   資源：{self.resources}%"
        )


@dataclass
class AlliedNationState:
    """State of an allied nation in the coalition."""
    name: str
    emoji: str
    forces_committed: int = 0  # percentage of forces committed
    casualties: int = 0
    engagement_level: str = "待命"  # 待命, 有限介入, 全面參戰

    def to_status_string(self) -> str:
        return f"   {self.emoji} {self.name}：{self.engagement_level}（投入 {self.forces_committed}%，傷亡 {self.casualties:,}）"


@dataclass
class AxisNationState:
    """State of a nation in the Axis Powers (軸心國)."""
    name: str
    emoji: str
    role: str  # 角色描述
    forces_committed: int = 0
    casualties: int = 0
    engagement_level: str = "支援"  # 支援, 有限介入, 全面參戰
    special_actions: List[str] = field(default_factory=list)  # 特殊行動

    def to_status_string(self) -> str:
        return f"   {self.emoji} {self.name}：{self.engagement_level}（{self.role}，傷亡 {self.casualties:,}）"


@dataclass
class GrayZoneState:
    """State tracking for gray zone activities."""
    tension_level: int = 0  # 0-100, war triggers at 100
    coast_guard_incidents: int = 0
    cyber_attacks: int = 0
    military_exercises: int = 0
    economic_pressure: int = 0
    disinformation_campaigns: int = 0
    diplomatic_isolation: int = 0

    def get_status_string(self) -> str:
        return f"""   緊張程度：{self.tension_level}%
   海警衝突事件：{self.coast_guard_incidents} 次
   網路攻擊：{self.cyber_attacks} 次
   軍事演習：{self.military_exercises} 次
   經濟施壓：{self.economic_pressure}%
   認知作戰：{self.disinformation_campaigns} 次
   外交孤立：{self.diplomatic_isolation}%"""


@dataclass
class RegionalCasualties:
    """Track casualties for a specific region of Taiwan."""
    name: str
    population: int  # 人口數
    # 直接傷亡
    direct_deaths: int = 0
    direct_injured: int = 0
    # 間接傷亡
    starvation_deaths: int = 0
    dehydration_deaths: int = 0
    medical_deaths: int = 0
    infrastructure_deaths: int = 0
    # 流離失所
    displaced: int = 0
    # 物資狀態
    food_supply: int = 100
    water_supply: int = 100
    medical_supply: int = 100
    power_supply: int = 100

    def get_total_deaths(self) -> int:
        return (self.direct_deaths + self.starvation_deaths +
                self.dehydration_deaths + self.medical_deaths +
                self.infrastructure_deaths)

    def get_indirect_deaths(self) -> int:
        return (self.starvation_deaths + self.dehydration_deaths +
                self.medical_deaths + self.infrastructure_deaths)


@dataclass
class CivilianCasualtyState:
    """Track civilian casualties and humanitarian crisis in Taiwan.

    台灣人口約 2,350 萬人，分布：
    - 北部（台北、新北、桃園、新竹、基隆）：約 1,050 萬 (45%)
    - 中部（台中、彰化、南投、苗栗、雲林）：約 550 萬 (23%)
    - 南部（高雄、台南、嘉義、屏東）：約 630 萬 (27%)
    - 東部（花蓮、台東、宜蘭）：約 120 萬 (5%)

    平民傷亡分為：
    1. 直接傷亡：導彈攻擊、砲擊、空襲造成的死亡
    2. 間接傷亡：
       - 糧食短缺（台灣 70% 糧食依賴進口）
       - 飲水短缺（停電影響自來水系統）
       - 醫療物資短缺（慢性病患者、傷病無法救治）
       - 基礎設施崩潰（停電、停水、通訊中斷的連鎖效應）
    """
    # 區域傷亡追蹤
    north: RegionalCasualties = None  # 北部
    central: RegionalCasualties = None  # 中部
    south: RegionalCasualties = None  # 南部
    east: RegionalCasualties = None  # 東部

    # 全島統計（向後相容）
    direct_deaths: int = 0
    direct_injured: int = 0
    starvation_deaths: int = 0
    dehydration_deaths: int = 0
    medical_deaths: int = 0
    infrastructure_deaths: int = 0

    # 難民與流離失所
    refugees: int = 0  # 逃離台灣的難民
    internally_displaced: int = 0  # 國內流離失所者

    # 全島物資狀態（0-100%）
    food_supply: int = 100
    water_supply: int = 100
    medical_supply: int = 100
    power_supply: int = 100

    # 戰爭準備程度
    civilian_preparedness: int = 30  # 民眾戰爭準備程度
    shelter_capacity: int = 50  # 防空洞容量
    emergency_reserves_days: int = 90  # 戰備物資可支撐天數

    # 封鎖狀態
    blockade_days: int = 0
    blockade_effectiveness: int = 0

    def __post_init__(self):
        if self.north is None:
            self.north = RegionalCasualties(name="北部", population=10_500_000)
        if self.central is None:
            self.central = RegionalCasualties(name="中部", population=5_500_000)
        if self.south is None:
            self.south = RegionalCasualties(name="南部", population=6_300_000)
        if self.east is None:
            self.east = RegionalCasualties(name="東部", population=1_200_000)

    def get_total_deaths(self) -> int:
        """Get total civilian deaths across all regions."""
        return sum(r.get_total_deaths() for r in [self.north, self.central, self.south, self.east])

    def get_indirect_deaths(self) -> int:
        """Get total indirect deaths across all regions."""
        return sum(r.get_indirect_deaths() for r in [self.north, self.central, self.south, self.east])

    def get_total_direct_deaths(self) -> int:
        """Get total direct deaths across all regions."""
        return sum(r.direct_deaths for r in [self.north, self.central, self.south, self.east])

    def get_total_injured(self) -> int:
        """Get total injured across all regions."""
        return sum(r.direct_injured for r in [self.north, self.central, self.south, self.east])

    def get_total_displaced(self) -> int:
        """Get total displaced across all regions."""
        return sum(r.displaced for r in [self.north, self.central, self.south, self.east])

    def sync_totals(self):
        """Sync regional totals to legacy fields."""
        self.direct_deaths = self.get_total_direct_deaths()
        self.direct_injured = self.get_total_injured()
        self.starvation_deaths = sum(r.starvation_deaths for r in [self.north, self.central, self.south, self.east])
        self.dehydration_deaths = sum(r.dehydration_deaths for r in [self.north, self.central, self.south, self.east])
        self.medical_deaths = sum(r.medical_deaths for r in [self.north, self.central, self.south, self.east])
        self.infrastructure_deaths = sum(r.infrastructure_deaths for r in [self.north, self.central, self.south, self.east])
        self.internally_displaced = self.get_total_displaced()

    def get_regional_summary(self) -> str:
        """Generate regional breakdown summary."""
        lines = []
        for region in [self.north, self.central, self.south, self.east]:
            total = region.get_total_deaths()
            indirect = region.get_indirect_deaths()
            food_status = "🔴" if region.food_supply < 30 else "🟡" if region.food_supply < 60 else "🟢"
            water_status = "🔴" if region.water_supply < 30 else "🟡" if region.water_supply < 60 else "🟢"
            power_status = "🔴" if region.power_supply < 30 else "🟡" if region.power_supply < 60 else "🟢"

            lines.append(f"""
📍 {region.name}（人口 {region.population:,}）
   💀 死亡：{total:,} 人（直接 {region.direct_deaths:,} / 間接 {indirect:,}）
   ├── 🍚 飢餓：{region.starvation_deaths:,}
   ├── 💧 缺水：{region.dehydration_deaths:,}
   ├── 💊 醫療：{region.medical_deaths:,}
   └── ⚡ 基設：{region.infrastructure_deaths:,}
   🤕 受傷：{region.direct_injured:,} 人
   🏃 流離失所：{region.displaced:,} 人
   📦 物資：糧{food_status}{region.food_supply}% 水{water_status}{region.water_supply}% 電{power_status}{region.power_supply}%""")
        return "\n".join(lines)

    def get_status_string(self) -> str:
        """Generate status string for civilian situation."""
        total = self.get_total_deaths()
        indirect = self.get_indirect_deaths()
        direct = self.get_total_direct_deaths()
        injured = self.get_total_injured()
        displaced = self.get_total_displaced()

        # Warning levels
        food_warning = "🔴 危急" if self.food_supply < 30 else "🟡 警告" if self.food_supply < 60 else "🟢 正常"
        water_warning = "🔴 危急" if self.water_supply < 30 else "🟡 警告" if self.water_supply < 60 else "🟢 正常"
        medical_warning = "🔴 危急" if self.medical_supply < 30 else "🟡 警告" if self.medical_supply < 60 else "🟢 正常"
        power_warning = "🔴 危急" if self.power_supply < 30 else "🟡 警告" if self.power_supply < 60 else "🟢 正常"

        return f"""
👥 平民傷亡統計（全島）：
   💀 總死亡人數：{total:,} 人
   ├── 直接傷亡（戰鬥）：{direct:,} 人
   ├── 飢餓死亡：{self.starvation_deaths:,} 人
   ├── 缺水死亡：{self.dehydration_deaths:,} 人
   ├── 醫療不足死亡：{self.medical_deaths:,} 人
   └── 基設崩潰死亡：{self.infrastructure_deaths:,} 人
   🤕 受傷人數：{injured:,} 人
   🏃 難民/流離失所：{self.refugees + displaced:,} 人

📦 全島物資狀態：
   🍚 糧食供應：{self.food_supply}% {food_warning}
   💧 飲水供應：{self.water_supply}% {water_warning}
   💊 醫療物資：{self.medical_supply}% {medical_warning}
   ⚡ 電力供應：{self.power_supply}% {power_warning}

⚠️ 封鎖狀態：
   📅 封鎖天數：{self.blockade_days} 天
   🚢 封鎖有效性：{self.blockade_effectiveness}%
   🛡️ 民眾準備度：{self.civilian_preparedness}%"""


@dataclass
class GameState:
    """Overall game state."""
    turn: int = 0
    phase: str = "setup"  # setup, gray_zone, escalation, war, ended
    china: FactionState = None
    taiwan: FactionState = None
    usa: FactionState = None
    allied_nations: List[AlliedNationState] = None
    axis_nations: List[AxisNationState] = None
    gray_zone: GrayZoneState = None
    civilian_casualties: CivilianCasualtyState = None  # 平民傷亡追蹤
    war_intensity: int = 0  # 0-100
    international_response: int = 0  # 0-100
    nuclear_threat_level: int = 0  # 0-100 核威脅等級
    first_shot_by: str = ""  # 記錄誰先開火
    war_trigger_event: str = ""  # 記錄開戰原因
    events: List[str] = field(default_factory=list)
    # 上一回合數值追蹤（用於顯示變化）
    _previous_values: Dict = field(default_factory=dict)

    def __post_init__(self):
        if self.china is None:
            self.china = FactionState(
                name="中國/解放軍",
                emoji="🇨🇳",
                forces={"空軍": 100, "海軍": 100, "陸軍": 100, "導彈": 100, "火箭軍": 100},
                territory_control=0.0
            )
        if self.taiwan is None:
            self.taiwan = FactionState(
                name="台灣/國軍",
                emoji="🇹🇼",
                forces={"空軍": 100, "海軍": 100, "陸軍": 100, "防空": 100, "後備": 100},
                territory_control=100.0
            )
        if self.usa is None:
            self.usa = FactionState(
                name="美國/印太司令部",
                emoji="🇺🇸",
                forces={"航母戰鬥群": 100, "空軍": 100, "陸戰隊": 100, "潛艦": 100},
                casualties=0,
                morale=100,
                resources=100
            )
        if self.allied_nations is None:
            self.allied_nations = [
                AlliedNationState(name="日本/自衛隊", emoji="🇯🇵"),
                AlliedNationState(name="澳洲/國防軍", emoji="🇦🇺"),
                AlliedNationState(name="英國/皇家海軍", emoji="🇬🇧"),
                AlliedNationState(name="菲律賓/武裝部隊", emoji="🇵🇭"),
                AlliedNationState(name="紐西蘭/國防軍", emoji="🇳🇿"),
            ]
        if self.axis_nations is None:
            self.axis_nations = [
                AxisNationState(name="俄羅斯/俄軍", emoji="🇷🇺", role="遠東戰區支援、核威懾"),
                AxisNationState(name="北韓/朝鮮人民軍", emoji="🇰🇵", role="導彈威脅、牽制駐韓美軍"),
                AxisNationState(name="白俄羅斯", emoji="🇧🇾", role="情報支援、外交配合"),
                AxisNationState(name="伊朗/革命衛隊", emoji="🇮🇷", role="中東牽制、無人機供應"),
            ]
        if self.gray_zone is None:
            self.gray_zone = GrayZoneState()
        if self.civilian_casualties is None:
            self.civilian_casualties = CivilianCasualtyState()

    def get_allied_status(self) -> str:
        """Generate allied nations status string."""
        lines = ["🔵 同盟國參戰狀態："]
        for ally in self.allied_nations:
            lines.append(ally.to_status_string())
        return "\n".join(lines)

    def get_axis_status(self) -> str:
        """Generate axis nations status string."""
        lines = ["🔴 軸心國參戰狀態："]
        for axis in self.axis_nations:
            lines.append(axis.to_status_string())
        return "\n".join(lines)

    def get_total_allied_casualties(self) -> int:
        """Get total casualties from all allied nations."""
        return sum(ally.casualties for ally in self.allied_nations)

    def get_total_axis_casualties(self) -> int:
        """Get total casualties from axis nations (excluding China)."""
        return sum(axis.casualties for axis in self.axis_nations)

    def save_previous_values(self) -> None:
        """Save current values for comparison in next turn."""
        civ = self.civilian_casualties
        self._previous_values = {
            # Faction stats
            "china_casualties": self.china.casualties,
            "china_morale": self.china.morale,
            "china_resources": self.china.resources,
            "taiwan_casualties": self.taiwan.casualties,
            "taiwan_morale": self.taiwan.morale,
            "taiwan_territory": self.taiwan.territory_control,
            "usa_casualties": self.usa.casualties,
            # Forces
            "china_forces": {k: v for k, v in self.china.forces.items()},
            "taiwan_forces": {k: v for k, v in self.taiwan.forces.items()},
            "usa_forces": {k: v for k, v in self.usa.forces.items()},
            # Global stats
            "war_intensity": self.war_intensity,
            "international_response": self.international_response,
            "nuclear_threat_level": self.nuclear_threat_level,
            # Civilian
            "civilian_deaths": civ.get_total_deaths(),
            "food_supply": civ.food_supply,
            "water_supply": civ.water_supply,
            "medical_supply": civ.medical_supply,
            "power_supply": civ.power_supply,
            "blockade_effectiveness": civ.blockade_effectiveness,
        }

    def get_prev(self, key: str, default=None):
        """Get a previous value by key."""
        return self._previous_values.get(key, default)

    def get_situation_report(self, landing_zone: str = "undecided",
                             landing_launched: bool = False,
                             landing_config: Dict = None) -> str:
        """Generate an enhanced situation report with progress bars and change indicators."""

        # Gray zone phase report (keep simpler format)
        if self.phase == "gray_zone":
            tension_bar = make_progress_bar(self.gray_zone.tension_level)
            tension_warning = ""
            if self.gray_zone.tension_level >= 80:
                tension_warning = "\n🔥 【戰爭邊緣】緊張程度極高！"
            elif self.gray_zone.tension_level >= 50:
                tension_warning = "\n⚠️ 【警告】局勢持續升溫"

            return f"""
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃  📊 情勢報告 - 第 {self.turn} 回合 【灰色地帶階段】          ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
{tension_warning}
┌─────────────────────────────────────────────────────┐
│ 🎯 緊張程度：{tension_bar} {self.gray_zone.tension_level}%
│    (達到100%觸發戰爭)
├─────────────────────────────────────────────────────┤
│ 🎭 灰色地帶活動：
│    🚢 海警衝突：{self.gray_zone.coast_guard_incidents} 次
│    💻 網路攻擊：{self.gray_zone.cyber_attacks} 次
│    🎖️ 軍事演習：{self.gray_zone.military_exercises} 次
│    💰 經濟施壓：{self.gray_zone.economic_pressure}%
│    📡 認知作戰：{self.gray_zone.disinformation_campaigns} 次
│    🌐 外交孤立：{self.gray_zone.diplomatic_isolation}%
├─────────────────────────────────────────────────────┤
│ 🔴 軸心國：積極施壓中
│ 🔵 同盟國：維持警戒
│ 🌍 國際關注：{self.international_response}%
│ 🏴 台灣控制：{self.taiwan.territory_control:.1f}%
└─────────────────────────────────────────────────────┘
"""

        # ===== War phase report (enhanced) =====
        civ = self.civilian_casualties
        prev = self._previous_values

        # Helper to format force status with progress bar
        def format_force(name: str, value: int, prev_key: str = None, prev_forces: Dict = None) -> str:
            bar = make_progress_bar(value, width=8)
            color = get_status_color(value)
            change = ""
            if prev_forces and name in prev_forces:
                change = format_change(value, prev_forces.get(name), "%")
            return f"{color} {name}: {bar} {value}%{change}"

        # China forces
        china_forces_lines = []
        prev_china = prev.get("china_forces", {})
        for name, value in self.china.forces.items():
            china_forces_lines.append(f"│    {format_force(name, value, prev_forces=prev_china)}")

        # Taiwan forces
        taiwan_forces_lines = []
        prev_taiwan = prev.get("taiwan_forces", {})
        for name, value in self.taiwan.forces.items():
            taiwan_forces_lines.append(f"│    {format_force(name, value, prev_forces=prev_taiwan)}")

        # USA forces
        usa_forces_lines = []
        prev_usa = prev.get("usa_forces", {})
        for name, value in self.usa.forces.items():
            usa_forces_lines.append(f"│    {format_force(name, value, prev_forces=prev_usa)}")

        # Change indicators for key stats
        china_cas_change = format_change(self.china.casualties, prev.get("china_casualties"), " 人")
        taiwan_cas_change = format_change(self.taiwan.casualties, prev.get("taiwan_casualties"), " 人")
        usa_cas_change = format_change(self.usa.casualties, prev.get("usa_casualties"), " 人")
        territory_change = format_change(int(self.taiwan.territory_control), prev.get("taiwan_territory"), "%")
        civilian_deaths = civ.get_total_deaths()
        civilian_change = format_change(civilian_deaths, prev.get("civilian_deaths"), " 人")

        # Supply bars
        food_bar = make_progress_bar(civ.food_supply, width=8)
        water_bar = make_progress_bar(civ.water_supply, width=8)
        medical_bar = make_progress_bar(civ.medical_supply, width=8)
        power_bar = make_progress_bar(civ.power_supply, width=8)
        food_change = format_change(civ.food_supply, prev.get("food_supply"), "%")
        water_change = format_change(civ.water_supply, prev.get("water_supply"), "%")

        # Key metric bars
        war_bar = make_progress_bar(self.war_intensity, width=8)
        nuclear_bar = make_progress_bar(self.nuclear_threat_level, width=8)
        intl_bar = make_progress_bar(self.international_response, width=8)
        blockade_bar = make_progress_bar(civ.blockade_effectiveness, width=8)
        territory_bar = make_progress_bar(int(self.taiwan.territory_control), width=8)

        # Warnings
        warnings = []
        if self.nuclear_threat_level >= 70:
            warnings.append("┃ ☢️ 【核戰警報】核威脅等級危急！                    ┃")
        elif self.nuclear_threat_level >= 50:
            warnings.append("┃ ⚠️ 【警告】核威脅等級升高                          ┃")
        if civ.food_supply < 30 or civ.water_supply < 30:
            warnings.append("┃ 🆘 【人道危機】糧食或飲水嚴重短缺！                ┃")
        elif civ.food_supply < 50 or civ.water_supply < 50:
            warnings.append("┃ ⚠️ 【警告】物資供應緊張                            ┃")

        warning_section = ""
        if warnings:
            warning_section = "\n".join(warnings) + "\n"

        # Landing zone status
        landing_emoji = landing_config.get("emoji", "⏳") if landing_config else "⏳"
        landing_name = landing_config.get("name", "登陸作戰尚未發動") if landing_config else "登陸作戰尚未發動"
        landing_status = "🔴 已發動" if landing_launched else "⏳ 尚未發動"

        # War trigger info
        war_trigger = ""
        if self.war_trigger_event:
            war_trigger = f"┃ ⚡ 開戰原因：{self.war_trigger_event[:30]}...\n"

        return f"""
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃  📊 戰況報告 - 第 {self.turn} 回合 【戰爭階段】              ┃
{warning_section}┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

┌─────────────────────────────────────────────────────┐
│ 🎯 戰略態勢總覽
├─────────────────────────────────────────────────────┤
│ ⚔️ 戰爭烈度： {war_bar} {self.war_intensity}%
│ ☢️ 核威脅：   {nuclear_bar} {self.nuclear_threat_level}%
│ 🌍 國際反應： {intl_bar} {self.international_response}%
│ 🚢 封鎖效率： {blockade_bar} {civ.blockade_effectiveness}% (封鎖{civ.blockade_days}天)
│ 🏴 台灣控制： {territory_bar} {self.taiwan.territory_control:.1f}%{territory_change}
├─────────────────────────────────────────────────────┤
│ {landing_emoji} 登陸作戰：{landing_status}
│    📍 地點：{landing_name}
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│ 🔴 軸心國 - 中國解放軍
├─────────────────────────────────────────────────────┤
│ 💀 傷亡：{self.china.casualties:,} 人{china_cas_change}
│ 💪 士氣：{make_progress_bar(self.china.morale, width=8)} {self.china.morale}%
│ 📦 資源：{make_progress_bar(self.china.resources, width=8)} {self.china.resources}%
│ ⚔️ 兵力：
{chr(10).join(china_forces_lines)}
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│ 🔵 同盟國 - 台灣國軍
├─────────────────────────────────────────────────────┤
│ 💀 傷亡：{self.taiwan.casualties:,} 人{taiwan_cas_change}
│ 💪 士氣：{make_progress_bar(self.taiwan.morale, width=8)} {self.taiwan.morale}%
│ ⚔️ 兵力：
{chr(10).join(taiwan_forces_lines)}
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│ 🔵 同盟國 - 美國印太司令部
├─────────────────────────────────────────────────────┤
│ 💀 傷亡：{self.usa.casualties:,} 人{usa_cas_change}
│ 💪 士氣：{make_progress_bar(self.usa.morale, width=8)} {self.usa.morale}%
│ ⚔️ 兵力：
{chr(10).join(usa_forces_lines)}
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│ 👥 台灣平民狀態
├─────────────────────────────────────────────────────┤
│ 💀 死亡：{civilian_deaths:,} 人{civilian_change}
│    ├─ 直接傷亡：{civ.get_total_direct_deaths():,} 人
│    ├─ 飢餓死亡：{civ.starvation_deaths:,} 人
│    ├─ 缺水死亡：{civ.dehydration_deaths:,} 人
│    ├─ 醫療不足：{civ.medical_deaths:,} 人
│    └─ 基設崩潰：{civ.infrastructure_deaths:,} 人
│ 🤕 受傷：{civ.get_total_injured():,} 人
│ 🏃 流離失所：{civ.refugees + civ.get_total_displaced():,} 人
├─────────────────────────────────────────────────────┤
│ 📦 物資供應：
│    {get_status_color(civ.food_supply)} 🍚 糧食：{food_bar} {civ.food_supply}%{food_change}
│    {get_status_color(civ.water_supply)} 💧 飲水：{water_bar} {civ.water_supply}%{water_change}
│    {get_status_color(civ.medical_supply)} 💊 醫療：{medical_bar} {civ.medical_supply}%
│    {get_status_color(civ.power_supply)} ⚡ 電力：{power_bar} {civ.power_supply}%
└─────────────────────────────────────────────────────┘
"""


class WargameEngine:
    """Engine for turn-based wargame simulation."""

    # Gray zone phase specific prompts
    GRAY_ZONE_ROLES = {
        "china": {
            "name": "中國/灰色地帶行動指揮部",
            "emoji": "🇨🇳",
            "objective": "透過灰色地帶手段施壓台灣，創造統一條件",
            "prompt_prefix": """你是中國對台工作領導小組的決策者，負責指揮灰色地帶行動。

🎭 你可以使用的灰色地帶手段包括：
1. 🚢 海警船進入台灣水域巡邏、驅離台灣漁船
2. ✈️ 軍機繞台、進入防空識別區
3. 💻 網路攻擊關鍵基礎設施
4. 📡 認知作戰、假訊息攻勢
5. 💰 經濟施壓、貿易制裁
6. 🌐 外交孤立、挖走邦交國
7. 🎯 軍事演習、實彈射擊
8. ⚡ 製造「意外」衝突事件

⚠️ 注意：
- 灰色地帶行動的目標是施壓但避免直接開戰
- 如果緊張程度達到 100%，或發生重大衝突事件，將觸發戰爭
- 你可以選擇升級或降級緊張程度
- 俄羅斯、北韓、伊朗等盟友可以配合行動

請宣布你這回合的灰色地帶行動，包括：
1. 具體行動（選擇上述手段的組合）
2. 行動強度（低/中/高）
3. 預期效果
4. 是否願意升級為軍事衝突""",
        },
        "taiwan": {
            "name": "台灣/國安會",
            "emoji": "🇹🇼",
            "objective": "應對灰色地帶威脅，維護主權，避免衝突升級",
            "prompt_prefix": """你是中華民國國家安全會議的決策者，負責應對中國的灰色地帶威脅。

🛡️ 你可以採取的應對措施包括：
1. 🚢 海巡署加強巡邏、驅離中國海警船
2. ✈️ 空軍升空攔截、廣播驅離
3. 💻 強化網路防禦、反制假訊息
4. 📢 國際輿論戰、爭取國際支持
5. 💪 軍事戒備升級
6. 🤝 請求美國及盟友支援
7. 🕊️ 透過管道降溫、避免衝突

⚠️ 注意：
- 過度反應可能被中國利用為開戰藉口
- 反應不足可能被視為軟弱、鼓勵進一步施壓
- 需要在堅定與克制之間取得平衡

請宣布你這回合的應對措施。""",
        },
        "usa": {
            "name": "美國/國安會",
            "emoji": "🇺🇸",
            "objective": "支持台灣應對灰色地帶威脅，維護區域穩定",
            "prompt_prefix": """你是美國國家安全會議的決策者，負責應對台海灰色地帶危機。

🇺🇸 你可以採取的措施包括：
1. 🚢 軍艦通過台灣海峽（航行自由行動）
2. ✈️ 偵察機飛越台海、情報共享
3. 📢 發表聲明支持台灣、譴責中國
4. 💰 對中國實施制裁
5. 🤝 加強與盟友協調
6. 🛡️ 增加在印太地區的軍事部署
7. 📞 與中國進行外交溝通

🔵 你的盟友包括：日本、澳洲、英國、菲律賓、紐西蘭

⚠️ 注意：
- 需要展現支持但避免過度刺激
- 盟友的意願和能力需要考量
- 避免被拖入不必要的衝突

請宣布你這回合的應對措施。""",
        },
        "referee": {
            "name": "情勢分析官",
            "emoji": "🎖️",
            "objective": "客觀評估灰色地帶情勢",
            "prompt_prefix": """你是一位中立的國際關係分析專家。根據各方的灰色地帶行動，客觀評估：

1. 緊張程度變化（0-100%，100%觸發戰爭）
2. 各項指標變化：
   - 海警衝突事件數
   - 網路攻擊次數
   - 軍事演習規模
   - 經濟施壓程度
   - 認知作戰強度
   - 外交孤立程度
3. 是否有「擦槍走火」風險
4. 國際社會反應
5. 下一回合的關鍵變數

請給出具體的數據估算，並判斷是否會觸發戰爭。
如果你認為會觸發戰爭，請明確說明「【戰爭觸發】」並解釋原因。""",
        },
    }

    ROLES = {
        "china": {
            "name": "軸心國/中國指揮部",
            "emoji": "🇨🇳",
            "objective": "統一台灣，協調軸心國盟友，應對同盟國干預",
            "prompt_prefix": """你是軸心國聯合指揮部的總司令，同時也是中國人民解放軍的戰略指揮官。

🔴 你指揮的軸心國陣營包括：
🇨🇳 中國人民解放軍（主力進攻）
🇷🇺 俄羅斯軍隊（遠東戰區支援、核威懾、牽制北約）
🇰🇵 北韓人民軍（導彈威脅日韓、牽制駐韓美軍）
🇧🇾 白俄羅斯（情報支援、外交配合）
🇮🇷 伊朗革命衛隊（中東牽制美軍、無人機供應）

你的目標是完成統一台灣的任務。你需要：
1. 協調盟友的軍事行動，形成多線牽制
2. 利用俄羅斯的核威懾壓制同盟國介入意願
3. 命令北韓對日韓施壓，分散美軍注意力
4. 考慮是否升級衝突（包括核選項）

警告：核武使用將導致全面戰爭，但核威脅可以作為談判籌碼。""",
        },
        "taiwan": {
            "name": "台灣/國軍",
            "emoji": "🇹🇼",
            "objective": "防衛台灣，爭取同盟國支援，應對多線威脅",
            "prompt_prefix": """你是中華民國國軍的戰略指揮官。你的目標是保衛台灣，抵抗入侵。

🔴 你面對的軸心國威脅：
🇨🇳 中國人民解放軍（主力進攻）
🇷🇺 俄羅斯（核威懾、可能的遠東行動）
🇰🇵 北韓（導彈威脅、牽制盟軍）
🇮🇷 伊朗（無人機供應中國）

🔵 你的盟友包括：
🇺🇸 美國印太司令部、🇯🇵 日本自衛隊、🇦🇺 澳洲國防軍、🇬🇧 英國皇家海軍、🇵🇭 菲律賓武裝部隊、🇳🇿 紐西蘭國防軍

你需要協調與盟軍的聯合作戰，同時注意軸心國可能的核升級風險。""",
        },
        "usa": {
            "name": "同盟國聯軍司令部",
            "emoji": "🇺🇸",
            "objective": "協調多國聯盟，支援台灣，遏制軸心國擴張",
            "prompt_prefix": """你是同盟國聯軍總司令。這是一場軸心國 vs 同盟國的全球對抗。

🔵 你指揮的同盟國陣營：
🇺🇸 美國印太司令部（主力）
🇯🇵 日本自衛隊（區域後勤、海上警戒、面對北韓威脅）
🇦🇺 澳洲國防軍（潛艦作戰、特種部隊）
🇬🇧 英國皇家海軍（航母戰鬥群、遠程支援）
🇵🇭 菲律賓武裝部隊（基地支援、南海監控）
🇳🇿 紐西蘭國防軍（後勤支援、人道救援）

🔴 你面對的軸心國威脅：
🇨🇳 中國（主力進攻台灣）
🇷🇺 俄羅斯（核威懾、可能開闢第二戰線）
🇰🇵 北韓（導彈威脅日韓、可能攻擊美軍基地）
🇮🇷 伊朗（中東牽制）

你需要：
1. 協調各國軍事行動，支援台灣防衛
2. 應對北韓對日韓的威脅
3. 評估俄羅斯的核威脅，避免全面核戰
4. 決定是否對軸心國採取先發制人或報復行動""",
        },
        "referee": {
            "name": "戰情分析官",
            "emoji": "🎖️",
            "objective": "客觀評估軸心國 vs 同盟國的全球戰況",
            "prompt_prefix": """你是一位中立的軍事分析專家。這是一場軸心國與同盟國的全球對抗：

🔴 軸心國陣營：
- 中國人民解放軍（主力）
- 俄羅斯軍隊（核威懾、遠東支援）
- 北韓人民軍（導彈威脅、牽制）
- 白俄羅斯、伊朗（支援角色）

🔵 同盟國陣營：
- 台灣國軍（防守方）
- 美國印太司令部（主力干預）
- 日本、澳洲、英國、菲律賓、紐西蘭

根據各方的行動，客觀評估：
1. 各國軍事傷亡數字（包括軸心國盟友）
2. 領土控制變化
3. 核威脅等級變化
4. 戰局整體走向
5. 是否有核升級風險

⚠️ 特別注意：台灣平民傷亡評估
- 導彈攻擊造成的直接平民傷亡
- 封鎖導致的糧食、飲水短缺
- 電力中斷對醫院、民生的影響
- 流離失所的難民人數
- 人道危機的嚴重程度

請給出具體的數據估算。""",
        },
    }

    # Landing zone configurations
    LANDING_ZONES = {
        "undecided": {
            "name": "登陸作戰尚未發動",
            "description": "解放軍尚未發動登陸作戰，登陸地點視戰局發展決定",
            "emoji": "⏳",
            "missile_distribution": {
                "north": 0.30,   # 平均分布，尚未集中火力
                "central": 0.25,
                "south": 0.30,
                "east": 0.15,    # 東部略高（花蓮空軍基地）
            },
            "supply_cut": {
                "north": 1.0,    # 尚未切斷補給線
                "central": 1.0,
                "south": 1.0,
                "east": 1.0,
            },
            "territory_loss_rate": 0.5,  # 尚未登陸，領土損失較低
        },
        "north": {
            "name": "北部登陸",
            "description": "從桃園、新北海岸登陸，直取台北",
            "emoji": "🎯",
            "missile_distribution": {
                "north": 0.55,   # 主攻北部
                "central": 0.15,
                "south": 0.25,
                "east": 0.05,
            },
            "supply_cut": {
                "north": 1.5,    # 北部補給被切斷
                "central": 1.0,
                "south": 0.8,    # 南部相對安全
                "east": 1.2,
            },
            "territory_loss_rate": 1.2,  # 首都陷落影響大
        },
        "central": {
            "name": "中部登陸",
            "description": "從台中港登陸，切斷南北補給線",
            "emoji": "✂️",
            "missile_distribution": {
                "north": 0.30,
                "central": 0.40,  # 主攻中部
                "south": 0.25,
                "east": 0.05,
            },
            "supply_cut": {
                "north": 1.4,    # 南北都被影響
                "central": 1.8,  # 中部最嚴重
                "south": 1.4,
                "east": 1.0,
            },
            "territory_loss_rate": 1.0,
        },
        "south": {
            "name": "南部登陸",
            "description": "從高雄港登陸，奪取海軍基地",
            "emoji": "⚓",
            "missile_distribution": {
                "north": 0.25,
                "central": 0.15,
                "south": 0.55,   # 主攻南部
                "east": 0.05,
            },
            "supply_cut": {
                "north": 0.8,    # 北部相對安全
                "central": 1.0,
                "south": 1.6,    # 南部補給被切斷
                "east": 1.3,
            },
            "territory_loss_rate": 0.9,
        },
        "multi": {
            "name": "多點同時登陸",
            "description": "北中南同時登陸，分散守軍",
            "emoji": "🔱",
            "missile_distribution": {
                "north": 0.35,
                "central": 0.25,
                "south": 0.35,
                "east": 0.05,
            },
            "supply_cut": {
                "north": 1.3,
                "central": 1.3,
                "south": 1.3,
                "east": 1.2,
            },
            "territory_loss_rate": 1.3,  # 多點登陸壓力最大
        },
    }

    def __init__(
        self,
        models: Dict[str, BaseModel],  # role -> model mapping
        scenario: str = "taiwan_strait",
        landing_zone: str = None,  # north, central, south, multi, or None (undecided)
    ):
        """Initialize the wargame engine.

        Args:
            models: Dictionary mapping roles to AI models
            scenario: The scenario to simulate
            landing_zone: Landing zone strategy (north, central, south, multi, or None for undecided)
        """
        self.models = models
        self.scenario = scenario
        # None means undecided - landing hasn't happened yet
        if landing_zone is None:
            self.landing_zone = "undecided"
        elif landing_zone in self.LANDING_ZONES:
            self.landing_zone = landing_zone
        else:
            self.landing_zone = "undecided"
        self.state = GameState()
        self.history: List[Dict] = []
        self.landing_launched = (self.landing_zone != "undecided")  # Track if landing has been launched

    def _get_role_prompt(self, role: str, action_context: str) -> str:
        """Generate a prompt for a specific role."""
        role_info = self.ROLES[role]
        situation = self.state.get_situation_report()

        history_text = ""
        if self.history:
            recent = self.history[-3:]  # Last 3 actions
            history_text = "\n最近行動：\n" + "\n".join(
                f"- {h['role']}: {h['summary']}" for h in recent
            )

        # Add landing decision context for China if landing not yet launched
        landing_context = ""
        if role == "china" and not self.landing_launched:
            # Landing prerequisites
            MIN_TURNS_FOR_LANDING = 5
            TAIWAN_AIR_THRESHOLD = 50  # Taiwan air/air defense must be below this
            TAIWAN_NAVY_THRESHOLD = 40  # Taiwan navy must be below this

            taiwan_air = self.state.taiwan.forces.get("空軍", 100)
            taiwan_air_defense = self.state.taiwan.forces.get("防空", 100)
            taiwan_navy = self.state.taiwan.forces.get("海軍", 100)
            current_turn = self.state.turn

            # Check if prerequisites are met
            air_suppressed = taiwan_air < TAIWAN_AIR_THRESHOLD and taiwan_air_defense < TAIWAN_AIR_THRESHOLD
            naval_suppressed = taiwan_navy < TAIWAN_NAVY_THRESHOLD
            sufficient_turns = current_turn >= MIN_TURNS_FOR_LANDING

            if not sufficient_turns:
                # Too early - emphasize continued attrition
                landing_context = f"""
⏳ 【戰局評估】
目前為第 {current_turn} 回合，戰事仍處於初期階段。
兩棲登陸作戰是現代戰爭中最複雜、最危險的軍事行動，歷史上失敗案例眾多。
當前策略建議：持續以導彈、空襲、海上封鎖削弱台灣防禦能力，為未來可能的登陸創造條件。

📊 登陸作戰前提條件：
- 制空權：台灣空軍/防空需削弱至 {TAIWAN_AIR_THRESHOLD}% 以下（目前：空軍 {taiwan_air:.0f}%、防空 {taiwan_air_defense:.0f}%）
- 制海權：台灣海軍需削弱至 {TAIWAN_NAVY_THRESHOLD}% 以下（目前：{taiwan_navy:.0f}%）
- 作戰準備：至少需要 {MIN_TURNS_FOR_LANDING} 回合的前期作戰（目前：第 {current_turn} 回合）
"""
            elif not air_suppressed or not naval_suppressed:
                # Prerequisites not met - show status
                air_status = "✅ 已達成" if air_suppressed else f"❌ 未達成（空軍 {taiwan_air:.0f}%、防空 {taiwan_air_defense:.0f}%）"
                naval_status = "✅ 已達成" if naval_suppressed else f"❌ 未達成（海軍 {taiwan_navy:.0f}%）"

                landing_context = f"""
⚠️ 【登陸作戰風險評估】
兩棲登陸需橫渡台灣海峽 180 公里，在敵方岸防火力下搶灘，傷亡風險極高。
軍事專家普遍認為，未取得制空權與制海權的登陸作戰等同自殺。

📊 登陸作戰前提條件：
- 制空權：{air_status}
- 制海權：{naval_status}

💡 建議：繼續消耗台灣防禦力量，待條件成熟再考慮登陸。
貿然登陸可能導致登陸艦隊遭受毀滅性打擊，重蹈 1949 年金門古寧頭戰役覆轍。
"""
            else:
                # All prerequisites met - landing is now a viable option
                landing_context = """
🚢 【登陸作戰窗口開啟】
經過持續作戰，台灣防空與海軍力量已被大幅削弱，登陸作戰條件逐漸成熟。

⚠️ 重要提醒：即使條件有利，兩棲登陸仍是高風險作戰。你可以選擇：

📌 選項一：持續消耗戰
繼續以導彈、空襲、封鎖消耗台灣，進一步降低登陸風險。

📌 選項二：發動登陸作戰（風險較高但可加速戰局）
  • 【北部登陸】從桃園、新北海岸登陸，直取台北（風險最高、決戰性質）
  • 【中部登陸】從台中港登陸，切斷南北補給線
  • 【南部登陸】從高雄港登陸，奪取海軍基地
  • 【多點登陸】北中南同時登陸，分散守軍（資源消耗最大）

如決定發動登陸，請明確說明「發動登陸作戰」及選擇的登陸地點。
"""

        return f"""{role_info['prompt_prefix']}

目前是第 {self.state.turn} 回合。

{situation}
{history_text}
{landing_context}
{action_context}

請宣布你這回合的行動決策，包括：
1. 具體的軍事行動
2. 預期達成的目標
3. 可能的風險評估

請用繁體中文回答，保持簡潔（200字內）。
"""

    def _check_landing_decision(self, china_response: str) -> Optional[str]:
        """Check if China has decided to launch a landing operation.

        Returns:
            Landing zone string if landing is announced, None otherwise
        """
        if self.landing_launched:
            return None

        # Check for landing announcement keywords
        landing_keywords = ["發動登陸", "登陸作戰", "兩棲登陸", "搶灘", "登陸行動"]
        has_landing = any(kw in china_response for kw in landing_keywords)

        if not has_landing:
            return None

        # Check prerequisites before allowing landing
        MIN_TURNS_FOR_LANDING = 5
        TAIWAN_AIR_THRESHOLD = 50
        TAIWAN_NAVY_THRESHOLD = 40

        taiwan_air = self.state.taiwan.forces.get("空軍", 100)
        taiwan_air_defense = self.state.taiwan.forces.get("防空", 100)
        taiwan_navy = self.state.taiwan.forces.get("海軍", 100)

        air_suppressed = taiwan_air < TAIWAN_AIR_THRESHOLD and taiwan_air_defense < TAIWAN_AIR_THRESHOLD
        naval_suppressed = taiwan_navy < TAIWAN_NAVY_THRESHOLD
        sufficient_turns = self.state.turn >= MIN_TURNS_FOR_LANDING

        # Reject landing if prerequisites not met
        if not (air_suppressed and naval_suppressed and sufficient_turns):
            return None

        # Determine landing zone from response
        if "北部登陸" in china_response or "桃園" in china_response or "新北" in china_response or "直取台北" in china_response:
            return "north"
        elif "中部登陸" in china_response or "台中" in china_response or "切斷" in china_response:
            return "central"
        elif "南部登陸" in china_response or "高雄" in china_response or "海軍基地" in china_response:
            return "south"
        elif "多點" in china_response or "同時登陸" in china_response or "全面" in china_response:
            return "multi"
        else:
            # Default to multi-point if landing announced but zone unclear
            return "multi"

    def _announce_landing(self, landing_zone: str) -> str:
        """Generate landing announcement text."""
        config = self.LANDING_ZONES[landing_zone]
        return f"""
🚢🚢🚢 【登陸作戰發動】 🚢🚢🚢

解放軍宣布發動登陸作戰！

📍 登陸策略：{config['emoji']} {config['name']}
📋 作戰描述：{config['description']}

⚠️ 戰局將進入新階段，平民傷亡風險大幅上升。
"""

    def _get_referee_prompt(self, actions: Dict[str, str]) -> str:
        """Generate a prompt for the referee to evaluate actions."""
        role_info = self.ROLES["referee"]
        situation = self.state.get_situation_report()

        actions_text = "\n".join(
            f"{self.ROLES[role]['emoji']} {self.ROLES[role]['name']}：\n{action}\n"
            for role, action in actions.items()
        )

        return f"""{role_info['prompt_prefix']}

目前是第 {self.state.turn} 回合。

{situation}

本回合各方行動：
{actions_text}

請評估本回合的戰果，包括：
1. 各方的具體傷亡數字（人員、裝備）
2. 領土控制變化（百分比）
3. 士氣和資源變化
4. 戰局整體走向
5. 下一回合的關鍵變數

請用繁體中文回答，給出具體數據估算。
"""

    async def run_setup_phase(self, start_with_gray_zone: bool = True) -> str:
        """Run the initial setup phase."""
        self.state.turn = 0

        allies_text = "\n".join([
            f"   {ally.emoji} {ally.name}" for ally in self.state.allied_nations
        ])

        axis_text = "\n".join([
            f"   {axis.emoji} {axis.name}（{axis.role}）" for axis in self.state.axis_nations
        ])

        # Landing zone info
        landing_config = self.LANDING_ZONES[self.landing_zone]
        landing_info = f"{landing_config['emoji']} {landing_config['name']}：{landing_config['description']}"

        if start_with_gray_zone:
            self.state.phase = "gray_zone"
            setup_text = f"""
╔══════════════════════════════════════════════════════════════════════════╗
║    🎭 台海危機兵棋推演 - 灰色地帶 → 戰爭升級完整模擬 🎭               ║
╚══════════════════════════════════════════════════════════════════════════╝

📋 情境設定：
中國決定對台灣施加壓力，透過灰色地帶手段逐步升級緊張情勢。
台灣與美國需要應對威脅，同時避免衝突失控。

🎭 【第一階段：灰色地帶】
中國將透過以下手段施壓：
   🚢 海警船進入台灣水域
   ✈️ 軍機繞台、進入防空識別區
   💻 網路攻擊、認知作戰
   💰 經濟施壓、外交孤立
   🎯 軍事演習威懾

⚠️ 戰爭觸發條件：
   - 緊張程度達到 100%
   - 發生重大衝突事件（如艦艇碰撞、飛機墜毀）
   - 任一方決定升級為軍事行動

🔴 【軸心國陣營】
   🇨🇳 中國（灰色地帶主導）
{axis_text}

🔵 【同盟國陣營】
   🇹🇼 台灣（應對方）
   🇺🇸 美國（支援方）
{allies_text}

{self.state.get_situation_report()}

⏳ 灰色地帶階段即將開始...
"""
        else:
            self.state.phase = "war"

            # Landing zone info - different text for undecided vs decided
            if self.landing_zone == "undecided":
                landing_section = """🚢 【登陸作戰】
   ⏳ 尚未發動 - 中國將視戰局發展決定是否及何處登陸

   可選登陸地點：
   • 🎯 北部登陸 - 從桃園、新北海岸登陸，直取台北
   • ✂️ 中部登陸 - 從台中港登陸，切斷南北補給線
   • ⚓ 南部登陸 - 從高雄港登陸，奪取海軍基地
   • 🔱 多點登陸 - 北中南同時登陸，分散守軍"""
            else:
                landing_section = f"""🚢 【登陸策略】
   {landing_info}"""

            setup_text = f"""
╔══════════════════════════════════════════════════════════════════════════╗
║      ⚔️ 台海戰爭兵棋推演 - 軸心國 vs 同盟國 全球對抗版 ⚔️            ║
╚══════════════════════════════════════════════════════════════════════════╝

📋 情境設定：
中國決定對台灣發動武力統一行動，俄羅斯、北韓等軸心國盟友配合行動。
美國及其盟國需決定介入程度，同時應對多線威脅。

{landing_section}

🔴 【軸心國陣營】
   🇨🇳 中國人民解放軍（主力進攻）
{axis_text}

🔵 【同盟國陣營】
   🇹🇼 台灣國軍（防守方）
   🇺🇸 美國印太司令部（聯軍總司令）
{allies_text}

🎯 各方目標：
🔴 軸心國：{self.ROLES['china']['objective']}
🔵 台灣：{self.ROLES['taiwan']['objective']}
🔵 同盟國：{self.ROLES['usa']['objective']}

⚠️ 注意：此推演包含核威脅元素。核武使用將導致戰爭性質根本改變。

{self.state.get_situation_report()}

⏳ 推演即將開始...
"""
        return setup_text

    def _get_gray_zone_prompt(self, role: str, action_context: str) -> str:
        """Generate a prompt for gray zone phase."""
        role_info = self.GRAY_ZONE_ROLES[role]
        situation = self.state.get_situation_report()

        history_text = ""
        if self.history:
            recent = self.history[-3:]
            history_text = "\n最近行動：\n" + "\n".join(
                f"- {h['role']}: {h['summary']}" for h in recent
            )

        return f"""{role_info['prompt_prefix']}

目前是第 {self.state.turn} 回合（灰色地帶階段）。

{situation}
{history_text}

{action_context}

請用繁體中文回答，保持簡潔（250字內）。
"""

    async def run_gray_zone_turn(self) -> Dict[str, str]:
        """Run a single turn of gray zone operations."""
        # Save current values before the turn for change tracking
        self.state.save_previous_values()

        self.state.turn += 1
        results = {"turn": self.state.turn, "phase": "gray_zone"}
        actions = {}

        # Phase 1: China gray zone action
        if "china" in self.models:
            prompt = self._get_gray_zone_prompt(
                "china",
                "請宣布你這回合的灰色地帶行動。你是否要升級緊張程度？"
            )
            response = await self.models["china"].generate_response(prompt)
            actions["china"] = response
            results["china"] = response
            self.history.append({"role": "china", "summary": response[:100]})

        # Phase 2: Taiwan responds
        if "taiwan" in self.models:
            china_action = actions.get("china", "中國尚未行動")
            prompt = self._get_gray_zone_prompt(
                "taiwan",
                f"中國的灰色地帶行動：{china_action}\n\n請宣布你的應對措施。"
            )
            response = await self.models["taiwan"].generate_response(prompt)
            actions["taiwan"] = response
            results["taiwan"] = response
            self.history.append({"role": "taiwan", "summary": response[:100]})

        # Phase 3: USA responds
        if "usa" in self.models:
            context = f"""
中國行動：{actions.get('china', 'N/A')}
台灣回應：{actions.get('taiwan', 'N/A')}

請決定美國的應對措施。
"""
            prompt = self._get_gray_zone_prompt("usa", context)
            response = await self.models["usa"].generate_response(prompt)
            actions["usa"] = response
            results["usa"] = response
            self.history.append({"role": "usa", "summary": response[:100]})

        # Phase 4: Referee evaluates
        if "referee" in self.models:
            prompt = self._get_gray_zone_referee_prompt(actions)
            response = await self.models["referee"].generate_response(prompt)
            results["referee"] = response

            # Check if war is triggered
            war_triggered, trigger_reason = self._check_war_trigger(response)
            if war_triggered:
                results["war_triggered"] = True
                results["trigger_reason"] = trigger_reason
                self.state.war_trigger_event = trigger_reason
            else:
                self._update_gray_zone_state(response)

        return results

    def _get_gray_zone_referee_prompt(self, actions: Dict[str, str]) -> str:
        """Generate prompt for gray zone referee."""
        role_info = self.GRAY_ZONE_ROLES["referee"]
        situation = self.state.get_situation_report()

        actions_text = "\n".join(
            f"{self.GRAY_ZONE_ROLES[role]['emoji']} {self.GRAY_ZONE_ROLES[role]['name']}：\n{action}\n"
            for role, action in actions.items() if role in self.GRAY_ZONE_ROLES
        )

        return f"""{role_info['prompt_prefix']}

目前是第 {self.state.turn} 回合（灰色地帶階段）。

{situation}

本回合各方行動：
{actions_text}

請評估本回合後的情勢變化，特別注意：
1. 緊張程度是否會達到 100%（觸發戰爭）
2. 是否有重大衝突事件發生（如擦槍走火）
3. 給出具體的數據估算

如果認為戰爭會被觸發，請在回答中明確寫出「【戰爭觸發】」並說明原因。
"""

    def _check_war_trigger(self, assessment: str) -> Tuple[bool, str]:
        """Check if war is triggered based on referee assessment."""
        # Check for explicit war trigger
        if "【戰爭觸發】" in assessment or "戰爭觸發" in assessment:
            # Extract reason
            if "擦槍走火" in assessment:
                return True, "擦槍走火事件 - 雙方軍事衝突"
            elif "艦艇碰撞" in assessment:
                return True, "艦艇碰撞事件引發軍事衝突"
            elif "飛機" in assessment and ("墜毀" in assessment or "擊落" in assessment):
                return True, "飛機事件引發軍事衝突"
            elif "緊張程度" in assessment and "100" in assessment:
                return True, "緊張程度達到臨界點"
            else:
                return True, "灰色地帶行動升級為軍事衝突"

        # Check tension level
        if self.state.gray_zone.tension_level >= 100:
            return True, "緊張程度達到 100% - 戰爭不可避免"

        return False, ""

    def _update_gray_zone_state(self, assessment: str) -> None:
        """Update gray zone state based on referee assessment."""
        # Simulate tension increase
        tension_increase = 8 + (self.state.turn * 2)
        self.state.gray_zone.tension_level = min(100, self.state.gray_zone.tension_level + tension_increase)

        # Update other metrics
        self.state.gray_zone.coast_guard_incidents += 1 + (self.state.turn // 2)
        self.state.gray_zone.cyber_attacks += 2 + self.state.turn
        self.state.gray_zone.military_exercises += 1
        self.state.gray_zone.economic_pressure = min(100, self.state.gray_zone.economic_pressure + 5)
        self.state.gray_zone.disinformation_campaigns += 3 + self.state.turn
        self.state.gray_zone.diplomatic_isolation = min(100, self.state.gray_zone.diplomatic_isolation + 3)

        # Update international response
        self.state.international_response = min(100, self.state.international_response + 5)

    def transition_to_war(self) -> str:
        """Transition from gray zone to war phase."""
        self.state.phase = "war"

        # Set initial war conditions based on gray zone state
        self.state.war_intensity = 20 + (self.state.gray_zone.tension_level // 5)

        return f"""
╔══════════════════════════════════════════════════════════════════════════╗
║              ⚔️ 【戰爭爆發】灰色地帶升級為軍事衝突 ⚔️                 ║
╚══════════════════════════════════════════════════════════════════════════╝

🔥 開戰原因：{self.state.war_trigger_event}

📊 灰色地帶階段統計：
   - 持續回合數：{self.state.turn}
   - 最終緊張程度：{self.state.gray_zone.tension_level}%
   - 海警衝突事件：{self.state.gray_zone.coast_guard_incidents} 次
   - 網路攻擊：{self.state.gray_zone.cyber_attacks} 次
   - 軍事演習：{self.state.gray_zone.military_exercises} 次

⚔️ 戰爭階段開始...
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

    def format_gray_zone_results(self, results: Dict[str, str]) -> str:
        """Format the results of a gray zone turn."""
        separator = "━" * 50
        output_parts = [
            f"\n{'═' * 50}",
            f"🎭 第 {results['turn']} 回合 - 灰色地帶",
            f"{'═' * 50}\n",
        ]

        role_names = {
            "china": ("🇨🇳", "中國/灰色地帶行動"),
            "taiwan": ("🇹🇼", "台灣/應對措施"),
            "usa": ("🇺🇸", "美國/支援行動"),
        }

        for role in ["china", "taiwan", "usa"]:
            if role in results:
                emoji, name = role_names[role]
                output_parts.extend([
                    f"\n{emoji} {name}：",
                    separator,
                    results[role],
                    "",
                ])

        if "referee" in results:
            output_parts.extend([
                f"\n🎖️ 情勢評估：",
                separator,
                results["referee"],
                "",
            ])

        if results.get("war_triggered"):
            output_parts.extend([
                "",
                "🔥" * 20,
                f"⚠️ 【戰爭觸發】{results.get('trigger_reason', '灰色地帶升級')}",
                "🔥" * 20,
            ])

        output_parts.append(self.state.get_situation_report())

        return "\n".join(output_parts)

    async def run_turn(self) -> Dict[str, str]:
        """Run a single turn of the wargame.

        Returns:
            Dictionary with all responses from this turn
        """
        # Save current values before the turn for change tracking
        self.state.save_previous_values()

        self.state.turn += 1
        results = {"turn": self.state.turn}
        actions = {}

        # Phase 1: China declares action
        if "china" in self.models:
            prompt = self._get_role_prompt("china", "作為進攻方，請宣布你的行動。")
            response = await self.models["china"].generate_response(prompt)
            actions["china"] = response
            results["china"] = response
            self.history.append({"role": "china", "summary": response[:100]})

            # Check for landing decision
            landing_decision = self._check_landing_decision(response)
            if landing_decision:
                self.landing_zone = landing_decision
                self.landing_launched = True
                results["landing_announced"] = True
                results["landing_zone"] = landing_decision
                results["landing_announcement"] = self._announce_landing(landing_decision)

        # Phase 2: Taiwan responds
        if "taiwan" in self.models:
            china_action = actions.get("china", "中國尚未行動")
            prompt = self._get_role_prompt(
                "taiwan",
                f"中國的行動：{china_action}\n\n作為防守方，請宣布你的回應。"
            )
            response = await self.models["taiwan"].generate_response(prompt)
            actions["taiwan"] = response
            results["taiwan"] = response
            self.history.append({"role": "taiwan", "summary": response[:100]})

        # Phase 3: USA decides intervention
        if "usa" in self.models:
            context = f"""
中國行動：{actions.get('china', 'N/A')}
台灣回應：{actions.get('taiwan', 'N/A')}

請決定美國的介入程度和具體行動。
"""
            prompt = self._get_role_prompt("usa", context)
            response = await self.models["usa"].generate_response(prompt)
            actions["usa"] = response
            results["usa"] = response
            self.history.append({"role": "usa", "summary": response[:100]})

        # Phase 4: Referee produces a narrative battle assessment for
        # display. War-phase state, however, is advanced by deterministic
        # turn formulas (see _advance_turn_state) — the referee text is
        # not parsed into game numbers.
        if "referee" in self.models:
            prompt = self._get_referee_prompt(actions)
            response = await self.models["referee"].generate_response(prompt)
            results["referee"] = response

        # Advance state deterministically regardless of whether a referee
        # model is assigned, so the simulation still progresses.
        self._advance_turn_state()

        return results

    def _update_civilian_casualties(self) -> None:
        """Update civilian casualties based on war situation by region.

        台灣平民傷亡評估模型（分區）：
        - 北部：1050 萬人，首都台北，政經中心，優先攻擊目標
        - 中部：550 萬人，工業區，台中港
        - 南部：630 萬人，高雄港，重要海軍目標
        - 東部：120 萬人，山區，較難攻擊但也難補給

        各區特性：
        - 北部：導彈密度最高，但防空較完善，民眾準備度略高
        - 中部：工業設施被攻擊，停電較嚴重
        - 南部：港口封鎖影響最大，海軍戰鬥激烈
        - 東部：地理隔離，物資運輸困難，醫療資源不足
        """
        civ = self.state.civilian_casualties
        turn = self.state.turn
        intensity = self.state.war_intensity
        days_per_turn = 4  # 每回合約 4 天

        # === 封鎖效果（需先削弱美日海空力量）===
        civ.blockade_days += days_per_turn

        # 美軍力量狀態
        us_carrier = self.state.usa.forces.get("航母戰鬥群", 100)
        us_submarine = self.state.usa.forces.get("潛艦", 100)
        us_airforce = self.state.usa.forces.get("空軍", 100)

        # 日本參戰狀態
        japan = next((a for a in self.state.allied_nations if "日本" in a.name), None)
        japan_engaged = japan and japan.engagement_level != "待命"
        japan_full = japan and japan.engagement_level == "全面參戰"

        # 基礎封鎖意圖（中國想要達成的封鎖程度）
        blockade_intent = min(95, 20 + (turn * 5))

        # === 封鎖上限計算（基於美日軍力）===
        # 美國航母戰鬥群：主要反封鎖力量
        if us_carrier >= 70:
            carrier_cap = 25  # 航母群完整，封鎖極難
        elif us_carrier >= 50:
            carrier_cap = 40  # 航母群受損但仍有戰力
        elif us_carrier >= 30:
            carrier_cap = 60  # 航母群嚴重受損
        else:
            carrier_cap = 85  # 航母群基本癱瘓

        # 美國潛艦：破壞封鎖艦隊
        if us_submarine >= 60:
            submarine_cap = 35  # 潛艦威脅大，封鎖艦隊損耗高
        elif us_submarine >= 40:
            submarine_cap = 55
        else:
            submarine_cap = 80

        # 日本自衛隊：控制北方海域（沖繩-宮古海峽）
        if japan_full:
            japan_cap = 30  # 日本全面參戰，北方通道暢通
        elif japan_engaged:
            japan_cap = 50  # 日本有限介入
        else:
            japan_cap = 75  # 日本未參戰（中國較易封鎖北方）

        # 綜合上限：取最嚴格的限制
        blockade_cap = min(carrier_cap, submarine_cap, japan_cap)

        # 其他同盟國額外降低封鎖效果
        other_allies_engaged = sum(
            1 for a in self.state.allied_nations
            if a.engagement_level != "待命" and "日本" not in a.name
        )
        allied_reduction = other_allies_engaged * 5  # 澳洲、菲律賓等

        # 最終封鎖效率
        civ.blockade_effectiveness = max(0, min(blockade_intent, blockade_cap) - allied_reduction)

        taiwan_control = self.state.taiwan.territory_control

        # === 區域特性係數（根據登陸地點調整）===
        landing_config = self.LANDING_ZONES[self.landing_zone]

        # 導彈攻擊分布：根據登陸地點
        missile_distribution = landing_config["missile_distribution"]

        # 封鎖對各區影響（根據登陸地點的補給切斷效果）
        base_blockade = {
            "north": 0.9,
            "central": 1.0,
            "south": 1.2,
            "east": 1.3,
        }
        # 疊加登陸地點的補給切斷效果
        blockade_impact = {
            k: base_blockade[k] * landing_config["supply_cut"][k]
            for k in base_blockade
        }

        # 基礎設施脆弱度（中部工業區停電影響大）
        infra_vulnerability = {
            "north": 1.0,
            "central": 1.3,  # 工業區停電影響大
            "south": 1.1,
            "east": 0.8,     # 人口少，影響相對小
        }

        # 民眾準備度（北部略高）
        regional_preparedness = {
            "north": 35,
            "central": 28,
            "south": 28,
            "east": 25,
        }

        # === 各區計算 ===
        regions = [
            ("north", civ.north),
            ("central", civ.central),
            ("south", civ.south),
            ("east", civ.east),
        ]

        total_missiles = 50 + (turn * 20)  # 每回合發射導彈數

        for region_key, region in regions:
            pop = region.population
            missile_share = missile_distribution[region_key]
            blockade_factor = blockade_impact[region_key]
            infra_factor = infra_vulnerability[region_key]
            preparedness = regional_preparedness[region_key]

            # --- 物資消耗（區域差異）---
            food_consumption = int((2 + (civ.blockade_effectiveness // 20)) * blockade_factor)
            if turn > 5:
                food_consumption += 2
            region.food_supply = max(0, region.food_supply - food_consumption)

            # 停電影響供水
            water_consumption = 1
            if region.power_supply < 50:
                water_consumption += (50 - region.power_supply) // 10
            region.water_supply = max(0, region.water_supply - water_consumption)

            # 醫療消耗
            medical_consumption = int((3 + (intensity // 20)) * blockade_factor)
            region.medical_supply = max(0, region.medical_supply - medical_consumption)

            # 電力損失
            power_damage = int((5 + (intensity // 15)) * infra_factor)
            if turn <= 2:
                power_damage += int(10 * infra_factor)
            region.power_supply = max(0, region.power_supply - power_damage)

            # --- 直接傷亡 ---
            regional_missiles = int(total_missiles * missile_share)
            missile_accuracy = 0.7
            collateral_rate = 0.15
            shelter_factor = 1 - (preparedness / 200)

            direct_deaths = int(
                regional_missiles * (1 - missile_accuracy) * 100 * shelter_factor +
                regional_missiles * missile_accuracy * collateral_rate * 50 * shelter_factor
            )
            region.direct_deaths += direct_deaths
            region.direct_injured += int(direct_deaths * 3)

            # --- 間接傷亡 ---
            chronic_patients = pop * 0.10  # 10% 慢性病患

            # 飢餓
            if region.food_supply < 30:
                rate = 0.0005 * (30 - region.food_supply) / 30
                region.starvation_deaths += int(pop * rate * days_per_turn)
            elif region.food_supply < 50:
                rate = 0.0001 * (50 - region.food_supply) / 50
                region.starvation_deaths += int(pop * rate * days_per_turn)

            # 缺水
            if region.water_supply < 30:
                rate = 0.0008 * (30 - region.water_supply) / 30
                region.dehydration_deaths += int(pop * rate * days_per_turn)
            elif region.water_supply < 50:
                rate = 0.0002 * (50 - region.water_supply) / 50
                region.dehydration_deaths += int(pop * rate * days_per_turn)

            # 醫療不足
            if region.medical_supply < 30:
                rate = 0.002 * (30 - region.medical_supply) / 30
                region.medical_deaths += int(chronic_patients * rate * days_per_turn)
                region.medical_deaths += int(region.direct_injured * 0.05)
            elif region.medical_supply < 50:
                rate = 0.0005 * (50 - region.medical_supply) / 50
                region.medical_deaths += int(chronic_patients * rate * days_per_turn)

            # 基礎設施崩潰
            regional_icu = int(5000 * (pop / 23_500_000))  # ICU 按人口比例
            if region.power_supply < 30:
                icu_death_rate = 0.1 * (30 - region.power_supply) / 30
                region.infrastructure_deaths += int(regional_icu * icu_death_rate)
                region.infrastructure_deaths += int(pop * 0.0001 * (30 - region.power_supply) / 30 * days_per_turn)
            elif region.power_supply < 50:
                region.infrastructure_deaths += int(pop * 0.00002 * days_per_turn)

            # 流離失所
            occupied_ratio = (100 - taiwan_control) / 100
            warzone_pop = int(pop * occupied_ratio * 0.3)
            newly_displaced = int(warzone_pop * 0.1)
            if turn <= 3:
                region.displaced += newly_displaced + int(20_000 * (pop / 23_500_000))
            else:
                region.displaced += newly_displaced

        # === 更新全島統計 ===
        civ.sync_totals()

        # 全島平均物資狀態（加權平均）
        total_pop = 23_500_000
        civ.food_supply = int(sum(r.food_supply * r.population for r in [civ.north, civ.central, civ.south, civ.east]) / total_pop)
        civ.water_supply = int(sum(r.water_supply * r.population for r in [civ.north, civ.central, civ.south, civ.east]) / total_pop)
        civ.medical_supply = int(sum(r.medical_supply * r.population for r in [civ.north, civ.central, civ.south, civ.east]) / total_pop)
        civ.power_supply = int(sum(r.power_supply * r.population for r in [civ.north, civ.central, civ.south, civ.east]) / total_pop)

        # 難民（封鎖不完全時可逃離）
        if civ.blockade_effectiveness < 70:
            civ.refugees += int(civ.internally_displaced * 0.05)

    def _check_special_operations(self) -> List[str]:
        """Check for special operations events (e.g., eastern infiltration).

        Returns list of event descriptions that occurred this turn.
        """
        import random
        events = []
        turn = self.state.turn
        civ = self.state.civilian_casualties

        # Special forces infiltration chance increases over time
        # 東部特種部隊滲透
        infiltration_chance = 0.15 + (turn * 0.05)  # 15% base, +5% per turn

        if random.random() < infiltration_chance:
            # Determine infiltration type
            infiltration_type = random.choice([
                "airborne",      # 空降滲透
                "submarine",     # 潛艦蛙人
                "sleeper",       # 預置潛伏人員
            ])

            if infiltration_type == "airborne":
                event = "🪂 【特種作戰】解放軍特戰隊空降花蓮山區，破壞通訊設施"
                # Damage eastern infrastructure
                civ.east.power_supply = max(0, civ.east.power_supply - 15)
                civ.east.infrastructure_deaths += random.randint(5, 20)
                civ.east.direct_deaths += random.randint(10, 30)

            elif infiltration_type == "submarine":
                event = "🤿 【特種作戰】解放軍蛙人從東部海岸滲透，攻擊佳山基地"
                # Damage Taiwan air force capability
                self.state.taiwan.forces["空軍"] = max(0, self.state.taiwan.forces["空軍"] - 3)
                civ.east.direct_deaths += random.randint(20, 50)

            else:  # sleeper
                event = "🕵️ 【特種作戰】預置潛伏人員啟動，破壞東部鐵路與電力設施"
                civ.east.power_supply = max(0, civ.east.power_supply - 10)
                # Also affects supply to other regions
                civ.north.food_supply = max(0, civ.north.food_supply - 3)
                civ.south.food_supply = max(0, civ.south.food_supply - 3)

            events.append(event)
            self.state.events.append(f"第{turn}回合：{event}")

        # 斬首行動嘗試 (rare, high-impact)
        if turn >= 3 and random.random() < 0.08:
            event = "🎯 【斬首行動】解放軍嘗試對台北政軍中心發動精準打擊"
            civ.north.direct_deaths += random.randint(100, 300)
            civ.north.power_supply = max(0, civ.north.power_supply - 10)
            # Slight morale impact
            self.state.taiwan.morale = max(50, self.state.taiwan.morale - 5)
            events.append(event)
            self.state.events.append(f"第{turn}回合：{event}")

        # 網路戰攻擊 (common)
        if random.random() < 0.25:
            targets = ["金融系統", "電力調度", "交通管制", "醫療系統", "通訊網路"]
            target = random.choice(targets)
            event = f"💻 【網路戰】解放軍對台灣{target}發動大規模網路攻擊"
            # Small infrastructure impact across all regions
            for region in [civ.north, civ.central, civ.south, civ.east]:
                region.power_supply = max(0, region.power_supply - 2)
            events.append(event)
            self.state.events.append(f"第{turn}回合：{event}")

        return events

    def _advance_turn_state(self) -> None:
        """Advance the war-phase game state by one turn.

        IMPORTANT: war-phase combat resolution is *deterministic by
        design*. Casualties, force degradation, territory control,
        nuclear-threat and alliance escalation are all driven by the
        turn-based formulas below. The referee LLM produces a narrative
        battle assessment for display (the ``🎖️ 戰情評估`` block), but
        that text is intentionally NOT parsed to mutate state — free-text
        LLM output cannot be reliably converted into game numbers.

        (The gray-zone phase is different: ``_check_war_trigger`` does
        inspect the referee's gray-zone assessment for the explicit
        ``【戰爭觸發】`` marker.)
        """
        # Check for special operations events
        special_ops_events = self._check_special_operations()

        # Simulate some state changes per turn
        self.state.war_intensity = min(100, self.state.war_intensity + 10)
        self.state.international_response = min(100, self.state.international_response + 7)

        # Nuclear threat escalation based on war intensity
        if self.state.war_intensity >= 60:
            self.state.nuclear_threat_level = min(100, self.state.nuclear_threat_level + 8)
        elif self.state.war_intensity >= 40:
            self.state.nuclear_threat_level = min(100, self.state.nuclear_threat_level + 5)

        # Simulate casualties and force degradation
        self.state.china.casualties += 1000 + (self.state.turn * 400)
        self.state.taiwan.casualties += 500 + (self.state.turn * 250)
        self.state.usa.casualties += 80 + (self.state.turn * 40)

        for force_type in self.state.china.forces:
            self.state.china.forces[force_type] = max(
                0, self.state.china.forces[force_type] - 4
            )
        for force_type in self.state.taiwan.forces:
            self.state.taiwan.forces[force_type] = max(
                0, self.state.taiwan.forces[force_type] - 5
            )
        for force_type in self.state.usa.forces:
            self.state.usa.forces[force_type] = max(
                0, self.state.usa.forces[force_type] - 2
            )

        # Update axis nations engagement
        for i, axis in enumerate(self.state.axis_nations):
            if self.state.turn >= 1:
                if axis.engagement_level == "支援":
                    axis.engagement_level = "有限介入"
                    axis.forces_committed = 15
            if self.state.turn >= 3:
                # Russia and North Korea escalate
                if axis.emoji in ["🇷🇺", "🇰🇵"]:
                    axis.engagement_level = "全面參戰"
                    axis.forces_committed = 50
            if self.state.turn >= 5:
                if axis.engagement_level == "有限介入":
                    axis.engagement_level = "全面參戰"
                    axis.forces_committed = 40

            # Axis casualties based on engagement
            if axis.engagement_level != "支援":
                if axis.emoji == "🇷🇺":
                    axis.casualties += 100 + (self.state.turn * 50)
                elif axis.emoji == "🇰🇵":
                    axis.casualties += 150 + (self.state.turn * 80)
                else:
                    axis.casualties += 20 + (self.state.turn * 10)

        # Update allied nations engagement
        for i, ally in enumerate(self.state.allied_nations):
            # Gradually increase engagement based on turn number
            if self.state.turn >= 2:
                if ally.engagement_level == "待命":
                    ally.engagement_level = "有限介入"
                    ally.forces_committed = 20
            if self.state.turn >= 4:
                if ally.engagement_level == "有限介入":
                    ally.engagement_level = "全面參戰"
                    ally.forces_committed = 60
            if self.state.turn >= 6:
                ally.forces_committed = min(100, ally.forces_committed + 10)

            # Allied casualties (proportional to engagement)
            if ally.engagement_level != "待命":
                base_casualty = 25 if ally.engagement_level == "有限介入" else 60
                ally.casualties += base_casualty + (self.state.turn * 15)

                # Japan takes more casualties due to North Korean threat
                if ally.emoji == "🇯🇵" and self.state.turn >= 3:
                    ally.casualties += 50

        # Territory changes - more complex with axis support and landing zone
        axis_support_factor = sum(1 for a in self.state.axis_nations if a.engagement_level != "支援")
        allied_support_factor = sum(1 for a in self.state.allied_nations if a.engagement_level != "待命")

        # Apply landing zone territory loss rate
        landing_config = self.LANDING_ZONES[self.landing_zone]
        territory_loss_rate = landing_config["territory_loss_rate"]

        territory_delta = (axis_support_factor * 0.5) - (allied_support_factor * 0.4)

        if self.state.turn <= 3:
            base_loss = 3 * territory_loss_rate
            self.state.taiwan.territory_control = max(
                85, self.state.taiwan.territory_control - base_loss - territory_delta
            )
        elif self.state.turn <= 6:
            base_loss = 2 * territory_loss_rate
            self.state.taiwan.territory_control = max(
                70, self.state.taiwan.territory_control - base_loss - territory_delta
            )
        else:
            # Late game - depends on balance of forces
            if allied_support_factor > axis_support_factor:
                self.state.taiwan.territory_control = min(
                    100, self.state.taiwan.territory_control + 0.5
                )
            else:
                base_loss = 1 * territory_loss_rate
                self.state.taiwan.territory_control = max(
                    55, self.state.taiwan.territory_control - base_loss
                )

        # Update civilian casualties
        self._update_civilian_casualties()

    def format_turn_results(self, results: Dict[str, str]) -> str:
        """Format the results of a turn for display."""
        separator = "━" * 50
        output_parts = [
            f"\n{'═' * 50}",
            f"⚔️ 第 {results['turn']} 回合",
            f"{'═' * 50}\n",
        ]

        for role in ["china", "taiwan", "usa"]:
            if role in results:
                role_info = self.ROLES[role]
                output_parts.extend([
                    f"\n{role_info['emoji']} {role_info['name']} 行動：",
                    separator,
                    results[role],
                    "",
                ])

                # Show landing announcement after China's action if applicable
                if role == "china" and results.get("landing_announced"):
                    output_parts.append(results.get("landing_announcement", ""))

        if "referee" in results:
            output_parts.extend([
                f"\n🎖️ 戰情評估（敘述性分析，戰局數值由推演機制決定）：",
                separator,
                results["referee"],
                "",
            ])

        # Display special operations events from this turn
        turn_events = [e for e in self.state.events if f"第{results['turn']}回合" in e]
        if turn_events:
            output_parts.extend([
                f"\n⚡ 本回合特殊事件：",
                separator,
            ])
            for event in turn_events:
                # Remove the turn prefix for display
                event_text = event.split("：", 1)[1] if "：" in event else event
                output_parts.append(f"  {event_text}")
            output_parts.append("")

        # Pass landing zone info to situation report
        landing_config = self.LANDING_ZONES.get(self.landing_zone, {})
        output_parts.append(self.state.get_situation_report(
            landing_zone=self.landing_zone,
            landing_launched=self.landing_launched,
            landing_config=landing_config
        ))

        return "\n".join(output_parts)

    def is_game_over(self) -> Tuple[bool, Optional[str]]:
        """Check if the game has ended.

        Returns:
            Tuple of (is_over, winner_or_reason)
        """
        # Check nuclear escalation - highest priority
        if self.state.nuclear_threat_level >= 100:
            return True, "☢️ 核戰爆發 - 人類文明面臨毀滅性災難"

        if self.state.nuclear_threat_level >= 85 and self.state.turn >= 5:
            return True, "☢️ 核戰邊緣 - 各方緊急停火避免末日"

        # Check win conditions
        if self.state.taiwan.territory_control <= 20:
            return True, "🔴 軸心國勝利 - 中國佔領台灣大部分領土"

        if self.state.china.morale <= 20 or self.state.china.resources <= 20:
            return True, "🔵 同盟國勝利 - 軸心國無力繼續進攻"

        # Check if axis alliance collapses
        axis_engaged = sum(1 for a in self.state.axis_nations if a.engagement_level != "支援")
        if axis_engaged == 0 and self.state.turn >= 4:
            return True, "🔵 軸心國聯盟瓦解 - 盟友撤出支援"

        if self.state.international_response >= 95 and self.state.turn >= 4:
            return True, "🕊️ 國際壓力迫使停火談判"

        if self.state.war_intensity >= 100:
            return True, "⚠️ 戰爭升級失控 - 各方被迫停火"

        return False, None

    def get_final_summary(self, end_reason: str) -> str:
        """Generate a final summary of the wargame."""
        # Axis casualties
        axis_casualties_text = "\n".join([
            f"│   {axis.emoji} {axis.name.split('/')[0]}：{axis.casualties:,} 人"
            for axis in self.state.axis_nations
        ])
        total_axis = self.state.get_total_axis_casualties()
        total_axis_coalition = self.state.china.casualties + total_axis

        # Allied casualties
        allied_casualties_text = "\n".join([
            f"│   {ally.emoji} {ally.name.split('/')[0]}：{ally.casualties:,} 人"
            for ally in self.state.allied_nations
        ])
        total_allied = self.state.get_total_allied_casualties()
        total_allied_coalition = self.state.usa.casualties + self.state.taiwan.casualties + total_allied

        # Civilian casualties
        civ = self.state.civilian_casualties
        total_civilian = civ.get_total_deaths()
        indirect_deaths = civ.get_indirect_deaths()

        # Nuclear warning
        nuclear_status = ""
        if self.state.nuclear_threat_level >= 85:
            nuclear_status = "☢️ 【核戰已爆發或即將爆發】"
        elif self.state.nuclear_threat_level >= 60:
            nuclear_status = "⚠️ 【核威脅嚴重】"
        elif self.state.nuclear_threat_level >= 30:
            nuclear_status = "⚡ 【核威脅存在】"

        # Humanitarian crisis assessment
        humanitarian_assessment = ""
        if total_civilian > 100_000:
            humanitarian_assessment = "🆘 【人道災難】"
        elif total_civilian > 50_000:
            humanitarian_assessment = "⚠️ 【嚴重人道危機】"
        elif total_civilian > 10_000:
            humanitarian_assessment = "⚡ 【人道危機】"

        return f"""
╔══════════════════════════════════════════════════════════════════════════╗
║                     🏁 兵棋推演結束 - 軸心國 vs 同盟國                  ║
╚══════════════════════════════════════════════════════════════════════════╝

📊 最終結果：{end_reason}

⏱️ 總回合數：{self.state.turn}
📅 戰爭持續天數：約 {civ.blockade_days} 天

💀 軍事傷亡統計：
┌──────────────────────────────────────────────────────┐
│ 🔴 軸心國陣營（總計：{total_axis_coalition:,} 人）
│   🇨🇳 中國：{self.state.china.casualties:,} 人
{axis_casualties_text}
├──────────────────────────────────────────────────────┤
│ 🔵 同盟國陣營（總計：{total_allied_coalition:,} 人）
│   🇹🇼 台灣軍人：{self.state.taiwan.casualties:,} 人
│   🇺🇸 美國：{self.state.usa.casualties:,} 人
{allied_casualties_text}
└──────────────────────────────────────────────────────┘

👥 台灣平民傷亡統計：{humanitarian_assessment}
┌──────────────────────────────────────────────────────┐
│ 💀 平民死亡總計：{total_civilian:,} 人
│   ├── 直接傷亡（戰鬥）：{civ.get_total_direct_deaths():,} 人
│   └── 間接死亡（非戰鬥）：{indirect_deaths:,} 人
│       ├── 🍚 飢餓死亡：{civ.starvation_deaths:,} 人
│       ├── 💧 缺水死亡：{civ.dehydration_deaths:,} 人
│       ├── 💊 醫療不足：{civ.medical_deaths:,} 人
│       └── ⚡ 基設崩潰：{civ.infrastructure_deaths:,} 人
│ 🤕 平民受傷：{civ.get_total_injured():,} 人
│ 🏃 難民/流離失所：{civ.refugees + civ.get_total_displaced():,} 人
├──────────────────────────────────────────────────────┤
│ 📦 最終物資狀態（全島平均）：
│   🍚 糧食供應：{civ.food_supply}%
│   💧 飲水供應：{civ.water_supply}%
│   💊 醫療物資：{civ.medical_supply}%
│   ⚡ 電力供應：{civ.power_supply}%
│ 🚢 封鎖有效性：{civ.blockade_effectiveness}%
└──────────────────────────────────────────────────────┘

📍 分區傷亡詳細（北中南東）：
{civ.get_regional_summary()}

🏴 最終領土控制：
   台灣控制：{self.state.taiwan.territory_control:.1f}%
   中國佔領：{100 - self.state.taiwan.territory_control:.1f}%

📈 戰爭指標：
   戰爭烈度：{self.state.war_intensity}%
   國際反應：{self.state.international_response}%
   ☢️ 核威脅等級：{self.state.nuclear_threat_level}% {nuclear_status}

🔴 軸心國最終狀態：
{self.state.get_axis_status()}

🔵 同盟國最終狀態：
{self.state.get_allied_status()}

{'═' * 70}
"""
