# Claude Code Session - Development Progress

## Project: AI Roundtable Discussion System

### Last Updated: 2026-01-27

---

## Git Commit History

| Commit | Description |
|--------|-------------|
| `pending` | Enhanced battle status display with progress bars and change indicators |
| `ef362ba` | Add model variant selection in sidebar for all AI providers |
| `7ca8ccb` | Add blockade prerequisites: must weaken US/Japan forces first |
| `39a453a` | Add landing prerequisites: min turns, air/naval superiority required |
| `c74cc48` | Update README and claude.md with language selection feature |
| `5236e67` | Add language selection (Traditional Chinese / English) to web app |
| `9dc73a2` | Add dynamic landing zone decision based on battle development |
| `cd7cd61` | Change default role assignments: China to Grok, Referee to ChatGPT |
| `6090efe` | Update claude.md with comprehensive development progress |
| `d2ab2c9` | Make landing zone strategy optional with checkbox control |
| `bd81046` | Update README with landing zone comparison and eastern analysis |
| `89406d5` | Update README with new features documentation |
| `ff1b910` | Add special operations events (eastern infiltration, cyber warfare, decapitation strikes) |
| `0d1f1a6` | Add landing zone strategy selection (north, central, south, multi) |
| `7289223` | Fix: use st.secrets[] instead of st.secrets.get() |
| `e4cc169` | Initial commit: AI Roundtable Discussion & Wargame Simulation |

---

## Current Features

### 1. Enhanced Battle Status Display (NEW)
- **Visual Progress Bars**: `████████░░` for all key metrics
- **Change Indicators**: Shows differences from last turn (🔺+5%, 🔻-10 人)
- **Status Colors**: 🟢 Normal / 🟡 Warning / 🔴 Critical
- **Landing Status**: Clear display of landing zone and launch status
- **Blockade Info**: Blockade effectiveness and duration
- **Organized Layout**: Box-drawing characters for clear visual hierarchy

### 2. Web App - Model Variant Selection
- **Location**: Sidebar under "Model Version" section
- **Scope**: Both Roundtable and Wargame modes
- **Persistence**: Session state
- **Available Variants**:
  - ChatGPT: GPT-4o, GPT-4o Mini, GPT-4 Turbo, o1, o3-mini
  - Claude: Opus 4, Sonnet 4, Sonnet 3.5, Haiku 3.5
  - Gemini: 2.0 Flash, 1.5 Pro, 1.5 Flash
  - Grok: Grok 3, Grok 2

### 3. Web App - Multi-language Support
- **Languages**: Traditional Chinese (zh-TW), English (en)
- **Default**: Traditional Chinese
- **Selector Locations**: Login page, Sidebar
- **Persistence**: Session state

### 4. AI Roundtable Discussion
- Multi-AI participation: ChatGPT (GPT-4o), Claude, Gemini, Grok
- Multi-round discussion with cross-AI visibility
- Automatic consensus generation
- Parallel API requests for efficiency
- Flexible AI and round configuration

### 5. Taiwan Strait Wargame Simulation

#### Core Mechanics
- Turn-based military simulation
- Multi-party role-playing (China, Taiwan, USA, Referee)
- Axis vs Allied Powers confrontation

#### Default Role Assignments
| Role | Default AI | Reason |
|------|-----------|--------|
| China (Attacker) | Grok | Fewer content restrictions |
| Taiwan (Defender) | Claude | Strong analysis |
| USA (Intervener) | Gemini | Multimodal capability |
| Referee (Assessor) | ChatGPT | Neutral evaluation |

#### Phases
- **Gray Zone Phase**: Pre-war coast guard conflicts, cyber attacks, military exercises
- **War Phase**: Full military engagement

#### Dynamic Landing Zone Decision (NEW)
| Option | Emoji | Description | Territory Loss Rate |
|--------|-------|-------------|---------------------|
| Undecided | ⏳ | Landing not yet launched, AI decides dynamically | 0.5x |
| North | 🎯 | Assault on Taipei via Taoyuan/New Taipei | 1.2x |
| Central | ✂️ | Cut north-south supply lines via Taichung | 1.0x |
| South | ⚓ | Capture Kaohsiung naval base | 0.9x |
| Multi-point | 🔱 | Dispersed attack on all fronts | 1.3x |

**Landing Prerequisites (NEW):**
兩棲登陸是高風險作戰，必須滿足以下條件才能發動：
| Condition | Threshold | Description |
|-----------|-----------|-------------|
| 最低回合數 | ≥ 5 回合 | 需要足夠的前期作戰準備 |
| 制空權 | 台灣空軍 < 50% 且 防空 < 50% | 必須壓制台灣空中力量 |
| 制海權 | 台灣海軍 < 40% | 必須削弱台灣海軍 |

**Dynamic Decision Flow:**
1. When landing_zone is "undecided", China AI receives situation-aware prompt
2. If prerequisites NOT met: prompt explains why landing is not advisable
3. If prerequisites met: China can announce landing by saying 「發動登陸作戰」+ location
4. System detects keywords AND validates prerequisites before allowing landing
5. Landing announcement is displayed in turn results

#### Civilian Casualty Tracking
- **Regional tracking**: North (10.5M), Central (5.5M), South (6.3M), East (1.2M)
- **Direct casualties**: Missile attacks, shelling, air raids
- **Indirect casualties**: Starvation, dehydration, medical shortage, infrastructure collapse

#### Supply Simulation
- Food (Taiwan imports 70%)
- Water (depends on electricity for pumping)
- Medical supplies (2.35M chronic patients)
- Power status

#### Blockade Mechanics (NEW - Realistic Prerequisites)
封鎖台灣海峽需先削弱美日海空力量，否則封鎖效率受限：

| Factor | Threshold | Blockade Cap |
|--------|-----------|--------------|
| US Carrier Groups ≥ 70% | Strong | Max 25% |
| US Carrier Groups ≥ 50% | Damaged | Max 40% |
| US Carrier Groups ≥ 30% | Crippled | Max 60% |
| US Submarines ≥ 60% | Active | Max 35% |
| US Submarines ≥ 40% | Reduced | Max 55% |
| Japan Full Engagement | Northern routes open | Max 30% |
| Japan Limited Engagement | Partial coverage | Max 50% |

**Geographic Reality:**
- North: Japan (Okinawa/Ryukyu) controls northern approaches
- South: US 7th Fleet, Philippines bases control southern routes
- East: Open Pacific, submarine threat limits blockade

**Blockade Effectiveness = min(Intent, Carrier_Cap, Submarine_Cap, Japan_Cap) - Allied_Reduction**

#### Special Operations Events
| Event | Description |
|-------|-------------|
| 🪂 Airborne Infiltration | PLA special forces paradrop in eastern mountains |
| 🤿 Submarine Frogmen | Underwater infiltration attacks Jiashan Air Base |
| 🕵️ Sleeper Cell Sabotage | Pre-positioned agents sabotage railways and power |
| 🎯 Decapitation Strike | Precision strike on Taipei command centers |
| 💻 Cyber Warfare | Large-scale attack on financial/power/transport systems |

#### Nuclear Threat Assessment
- Tracks nuclear escalation risk level throughout simulation

---

## Project Structure

```
roundtable/
├── app.py                    # Streamlit web app (main UI) - with i18n
├── main.py                   # Roundtable CLI entry point
├── wargame.py                # Wargame CLI entry point
├── config.py                 # Configuration (API keys, models)
├── models/
│   ├── __init__.py
│   ├── base.py               # AI model abstract base class
│   ├── openai_model.py       # ChatGPT (GPT-4o)
│   ├── anthropic_model.py    # Claude
│   ├── google_model.py       # Gemini
│   └── xai_model.py          # Grok
├── engine/
│   ├── __init__.py
│   ├── discussion.py         # Discussion engine
│   ├── consensus.py          # Consensus generator
│   └── wargame_engine.py     # Wargame engine (1800+ lines)
├── utils/
│   ├── __init__.py
│   └── formatting.py         # Output formatting
├── .streamlit/
│   └── secrets.toml.example  # Streamlit secrets template
├── requirements.txt
├── .env.example
├── README.md
└── claude.md                 # This file
```

---

## Recent Changes (2026-01-27)

### 1. Enhanced Battle Status Display (Latest)

**New Helper Functions:**
- `make_progress_bar()` - Generates visual progress bars `████████░░`
- `format_change()` - Creates change indicators `(🔺+5%)` or `(🔻-10 人)`
- `get_status_color()` - Returns status emoji 🔴/🟡/🟢

**GameState Enhancements:**
- `_previous_values` field tracks last turn values
- `save_previous_values()` saves current state before each turn
- `get_prev()` retrieves previous values for comparison
- `get_situation_report()` now accepts landing zone parameters

**New Display Format:**
```
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃  📊 戰況報告 - 第 3 回合 【戰爭階段】              ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

┌─────────────────────────────────────────────────────┐
│ 🎯 戰略態勢總覽
├─────────────────────────────────────────────────────┤
│ ⚔️ 戰爭烈度： ████████░░ 80%
│ ☢️ 核威脅：   ███░░░░░░░ 30%
│ 🚢 封鎖效率： ██████░░░░ 60% (封鎖15天)
│ 🏴 台灣控制： ████████░░ 85% (🔻-5%)
├─────────────────────────────────────────────────────┤
│ 🎯 登陸作戰：🔴 已發動
│    📍 地點：北部登陸
└─────────────────────────────────────────────────────┘
```

**Sections Displayed:**
1. Strategic Overview (war intensity, nuclear threat, blockade, territory)
2. Axis Forces - China PLA (casualties, morale, resources, all force branches)
3. Allied Forces - Taiwan (casualties, morale, all force branches)
4. Allied Forces - USA (casualties, morale, all force branches)
5. Civilian Status (deaths, injuries, displaced, supplies with progress bars)

### 2. Model Variant Selection

**Features:**
- `variants` list added to each model in `config.py`
- Model classes accept optional `model_id` parameter
- Variant selector dropdowns in sidebar under "Model Version" section
- `model_variants` session state tracks selected variants
- Translations added: `model_version` (zh-TW: 模型版本, en: Model Version)

**Implementation:**
- `config.py`: Added variants list to MODELS dict
- `models/*.py`: Added `model_id` parameter to `__init__`
- `app.py`: Added variant selectors, updated model initialization

### 3. Multi-language Support

**Features:**
- TRANSLATIONS dictionary with 80+ UI strings in zh-TW and en
- Language selector on login page and sidebar
- `t()` helper function for easy translation access
- Session state persistence for language preference

**Translated Sections:**
- Login page (password, buttons, errors)
- Sidebar (mode selection, models, logout)
- Roundtable UI (questions, rounds, consensus)
- Wargame UI (roles, landing zones, settings)
- Token usage statistics
- All error messages

### 4. Dynamic Landing Zone Decision

**Features:**
- `landing_launched` flag tracks landing status
- `_check_landing_decision()` parses China's response for landing keywords
- `_announce_landing()` generates landing announcement
- China AI prompt includes landing options when undecided

**Landing Prerequisites (NEW - More Realistic):**
- Minimum 5 turns in war phase before landing can be considered
- Taiwan air force AND air defense must be < 50%
- Taiwan navy must be < 40%
- Prompt now explains strategic risks of premature landing
- System rejects landing attempts if prerequisites not met

**Landing Keywords Detected:**
- 發動登陸、登陸作戰、兩棲登陸、搶灘、登陸行動

### 5. Blockade Prerequisites

**Realistic blockade mechanics - must weaken US/Japan first:**
- US carrier groups control blockade ceiling (≥70% → max 25% blockade)
- US submarines threaten blockade fleet (≥60% → max 35% blockade)
- Japan controls northern approaches via Okinawa (full engagement → max 30%)
- Other allies (Australia, Philippines) provide additional reduction
- Blockade effectiveness = min(all caps) - allied reduction

### 6. Role Assignment Changes

**New Defaults:**
- China: Grok (fewer content restrictions)
- Referee: ChatGPT (neutral evaluation)

---

## API Integration

| AI | SDK | Default Model | Available Variants |
|----|-----|---------------|-------------------|
| ChatGPT | `openai` | gpt-4o | GPT-4o, GPT-4o Mini, GPT-4 Turbo, o1, o3-mini |
| Claude | `anthropic` | claude-sonnet-4-20250514 | Opus 4, Sonnet 4, Sonnet 3.5, Haiku 3.5 |
| Gemini | `google-generativeai` | gemini-2.0-flash | 2.0 Flash, 1.5 Pro, 1.5 Flash |
| Grok | `openai` (compatible) | grok-3-beta | Grok 3, Grok 2 |

---

## Commands Reference

```bash
# Roundtable discussion
python main.py "What is the best programming language?"

# Wargame - undecided landing zone (default)
python wargame.py --rounds 5

# Wargame - specific landing zone
python wargame.py --landing-zone central --rounds 10 --verbose

# Wargame - with gray zone phase
python wargame.py --gray-zone --gray-zone-rounds 3 --rounds 10

# Wargame - custom role assignments
python wargame.py --china grok --taiwan claude --usa gemini --referee chatgpt

# Streamlit web app
streamlit run app.py
```

---

## TODO / Future Improvements

- [x] Enhanced battle status display with progress bars and change indicators
- [ ] Add more languages (Simplified Chinese, Japanese)
- [ ] Dynamic landing zone selection by AI during simulation (improved)
- [ ] More granular special operations timing
- [ ] Enhanced refugee/humanitarian tracking
- [ ] Save/load simulation state
- [ ] Export simulation results to PDF/JSON
- [ ] Wargame engine localization (prompts in selected language)

---

## Deployment

**Live Demo**: https://roundtable.streamlit.app (Password protected)

**Streamlit Cloud Secrets**:
```toml
APP_PASSWORD = "your-password"
OPENAI_API_KEY = "sk-..."
ANTHROPIC_API_KEY = "sk-ant-..."
GOOGLE_API_KEY = "..."
XAI_API_KEY = "..."
```

---

## Notes

- Requires API keys for at least 2 AI models
- ChatGPT may refuse sensitive role-playing (e.g., China attacker role)
- Grok recommended for China role due to fewer content restrictions
- Wargame results are for entertainment/research only, not military predictions
- Recommend Python 3.10+
- Default language: Traditional Chinese (zh-TW)
