# AI Roundtable Discussion System

A Python application that enables ChatGPT, Claude, Gemini, and Grok to discuss questions in multiple rounds and reach a consensus. Also includes a **Taiwan Strait Wargame Simulation** system that models military conflicts between Axis Powers and Allied Forces.

**Live Demo**: [Streamlit App](https://roundtable.streamlit.app) (Password protected)

## Features

### Web App
- **Multi-language Support**: Traditional Chinese (繁體中文) and English
- **Language Selector**: Available on login page and sidebar
- **Default Language**: Traditional Chinese
- **Model Variant Selection**: Choose specific model versions for each AI provider in sidebar

### AI Roundtable Discussion
- **Multi-AI Participation**: Supports ChatGPT (GPT-4o), Claude, Gemini, and Grok
- **Multi-round Discussion**: AIs can see each other's responses and engage in discussions
- **Consensus Generation**: Automatically produces a synthesized conclusion
- **Parallel Requests**: Sends requests to multiple AIs simultaneously for efficiency
- **Flexible Configuration**: Choose participating AIs and set discussion rounds

### Taiwan Strait Wargame Simulation
- **Multi-party Role-playing**: Different AIs play different factions (China, Taiwan, USA, Referee)
- **Axis vs Allied Powers**: Complete multi-nation alliance confrontation simulation
- **Gray Zone Phase**: Simulates pre-war coast guard conflicts, cyber attacks, military exercises
- **Landing Zone Strategy**: Choose from north, central, south, or multi-point landing
- **Enhanced Battle Status Display**: Visual progress bars, change indicators, and clear layout
- **Civilian Casualty Tracking**: Regional (North/Central/South/East) statistics for direct and indirect casualties
- **Supply Simulation**: Tracks food, water, medical supplies, and power status
- **Special Operations**: Random events including infiltration, cyber warfare, decapitation strikes
- **Nuclear Threat Assessment**: Tracks nuclear escalation risk level

---

## Quick Start

### CLI Usage

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure API Keys
cp .env.example .env
# Edit .env with your API keys

# 3. Run roundtable discussion
python main.py "What is the best programming language?"

# 4. Run wargame simulation
python wargame.py --rounds 5 --verbose
```

### Streamlit Web App

```bash
# Install streamlit
pip install streamlit

# Create local secrets file
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# Edit with your password and API keys

# Run the app
streamlit run app.py
```

---

## Wargame Simulation Options

### Landing Zone Strategy

The landing zone strategy is **dynamic** - it can be determined by battle development during the simulation.

| Parameter | Strategy | Effect |
|-----------|----------|--------|
| (None/Undecided) | ⏳ Landing not yet launched | China AI decides when/where to land based on battle conditions |
| `--landing-zone north` | 🎯 Northern Landing | 55% missiles target north, faster territory loss |
| `--landing-zone central` | ✂️ Central Landing | Cuts north-south supply lines, severe blockade |
| `--landing-zone south` | ⚓ Southern Landing | 55% missiles target south, Kaohsiung port targeted |
| `--landing-zone multi` | 🔱 Multi-point | Dispersed attack, maximum territorial pressure |

**Web UI Behavior**:
- ☐ **Unchecked (Default)**: Landing operation not pre-determined. China AI will decide when and where to launch landing operations based on battle development.
- ☑ **Checked**: Pre-select a specific landing zone strategy for immediate execution.

**Dynamic Landing Decision**:
When landing zone is undecided, China AI can announce a landing operation during the war phase by declaring:
- 「發動登陸作戰」+ landing zone (北部/中部/南部/多點)
- The landing zone will then be updated and affect subsequent turns

### Landing Zone Impact Comparison (8-round simulation)

| Region | Multi-point | Central Landing | Difference |
|--------|-------------|-----------------|------------|
| **Central Deaths** | 14,230 | **26,193** | +84% |
| **Starvation Deaths** | 0 | **553** | New |
| **Medical Deaths** | 169 | **7,707** | +4,460% |
| **Food Supply** | 64% | **52%** | -12% |

Central landing causes significantly more humanitarian damage by cutting supply lines.

### Usage Examples

```bash
# Basic war simulation (5 rounds)
python wargame.py --rounds 5

# Gray zone phase + war (3 gray zone + 10 war rounds)
python wargame.py --gray-zone --gray-zone-rounds 3 --rounds 10

# Central landing strategy (cuts Taiwan in half)
python wargame.py --landing-zone central --rounds 10 --verbose

# Northern landing (direct assault on Taipei)
python wargame.py --landing-zone north --rounds 10

# Custom role assignments
python wargame.py --china grok --taiwan claude --usa gemini --referee chatgpt
```

### All Parameters

| Parameter | Short | Description | Default |
|-----------|-------|-------------|---------|
| `--rounds` | `-r` | War phase rounds | 3 |
| `--gray-zone` | `-g` | Start with gray zone phase | No |
| `--gray-zone-rounds` | - | Max gray zone rounds | 5 |
| `--landing-zone` | `-l` | Landing strategy (north/central/south/multi) | multi |
| `--china` | - | AI for China role | grok |
| `--taiwan` | - | AI for Taiwan role | claude |
| `--usa` | - | AI for USA role | gemini |
| `--referee` | - | AI for Referee role | chatgpt |
| `--verbose` | `-v` | Show detailed output | No |

---

## Faction Setup

### Axis Powers

| Country | Role | Description |
|---------|------|-------------|
| China | Main attacker | PLA launches unification operation |
| Russia | Far East support | Nuclear deterrence, NATO distraction |
| North Korea | Missile threat | Distracts US forces in Korea, threatens Japan |
| Belarus | Intelligence support | Diplomatic coordination |
| Iran | Middle East distraction | Drone supply |

### Allied Forces

| Country | Role | Description |
|---------|------|-------------|
| Taiwan | Defender | ROC Armed Forces resist invasion |
| USA | Allied Commander | Indo-Pacific Command leads coalition |
| Japan | Regional logistics | JSDF, faces North Korean threat |
| Australia | Submarine ops | Special forces support |
| UK | Carrier support | Royal Navy long-range support |
| Philippines | Base support | South China Sea monitoring |
| New Zealand | Logistics | Humanitarian assistance |

---

## Special Operations Events

The simulation includes random special operations events:

| Event | Description | Effect |
|-------|-------------|--------|
| 🪂 Airborne Infiltration | PLA special forces paradrop in eastern mountains | Damages infrastructure, casualties |
| 🤿 Submarine Frogmen | Underwater infiltration attacks Jiashan Air Base | Reduces Taiwan air force capability |
| 🕵️ Sleeper Cell Sabotage | Pre-positioned agents sabotage railways and power | Cuts supply lines across regions |
| 🎯 Decapitation Strike | Precision strike on Taipei command centers | High casualties, morale impact |
| 💻 Cyber Warfare | Large-scale attack on financial/power/transport systems | Infrastructure degradation |

### Why No Eastern Landing?

Eastern Taiwan is not a viable landing zone due to:
- **Terrain**: Steep cliffs (Qingshui Cliffs), no suitable beaches
- **Mountains**: Central Mountain Range (3,000m+) blocks access to western plains
- **Distance**: PLA would need to sail around Taiwan, exposed to US submarines
- **No targets**: Low population (1.2M), no major military/economic objectives

The east is only targeted by:
- 5% of missile strikes (mainly Hualien Air Base)
- Special forces infiltration (airborne, frogmen)

---

## Civilian Casualty Model

The system tracks Taiwan civilian casualties considering the full impact of war:

### Direct Casualties
Deaths and injuries from missile attacks, shelling, and air raids

### Indirect Casualties (Non-combat deaths)

| Type | Cause | Notes |
|------|-------|-------|
| Starvation | Blockade causes food shortage | Taiwan imports 70% of food |
| Dehydration | Power outage affects water system | Pumping stations need electricity |
| Medical shortage | Lack of medicine and supplies | ~2.35M chronic patients affected |
| Infrastructure collapse | Hospitals lose power | ICU, ventilators stop working |

### Regional Differences

| Region | Population | Characteristics | Main Risk |
|--------|------------|-----------------|-----------|
| **North** | 10.5M | Capital Taipei, political/economic center | Highest missile density |
| **Central** | 5.5M | Industrial zone, Taichung Port | Power outage impacts industry |
| **South** | 6.3M | Kaohsiung Port, naval base | Blockade impacts supplies |
| **East** | 1.2M | Mountains, geographically isolated | Difficult resupply, limited medical |

---

## Enhanced Battle Status Display

The wargame features an enhanced battle status display with clear visual indicators:

### Visual Progress Bars
All key metrics are displayed with progress bars for quick assessment:
```
⚔️ 戰爭烈度： ████████░░ 80%
☢️ 核威脅：   ███░░░░░░░ 30%
🚢 封鎖效率： ██████░░░░ 60%
🏴 台灣控制： ████████░░ 85%
```

### Change Indicators
Each turn shows changes from the previous turn:
- 🔺 Increase: `(🔺+1,200 人)` or `(🔺+5%)`
- 🔻 Decrease: `(🔻-3%)` or `(🔻-500 人)`

### Status Colors
Resource and force levels use color indicators:
- 🟢 Normal (≥60%)
- 🟡 Warning (30-59%)
- 🔴 Critical (<30%)

### Landing & Blockade Status
Clear display of strategic operations:
```
┌─────────────────────────────────────────────────────┐
│ 🎯 登陸作戰：🔴 已發動
│    📍 地點：北部登陸
│ 🚢 封鎖效率： ██████░░░░ 60% (封鎖15天)
└─────────────────────────────────────────────────────┘
```

### Organized Sections
Battle status is organized into clear sections:
1. **Strategic Overview** - War intensity, nuclear threat, blockade, territory control
2. **Axis Forces** - China PLA status with all force branches
3. **Allied Forces** - Taiwan and USA status
4. **Civilian Status** - Casualties, supplies, humanitarian situation

---

## Streamlit Cloud Deployment

1. Push code to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your repository
4. Set secrets in Streamlit Cloud:

```toml
APP_PASSWORD = "your-password"
OPENAI_API_KEY = "sk-..."
ANTHROPIC_API_KEY = "sk-ant-..."
GOOGLE_API_KEY = "..."
XAI_API_KEY = "..."
```

---

## Project Structure

```
roundtable/
├── app.py               # Streamlit web app
├── main.py              # Roundtable CLI entry point
├── wargame.py           # Wargame CLI entry point
├── config.py            # Configuration (API keys, models)
├── models/
│   ├── __init__.py
│   ├── base.py          # AI model abstract base class
│   ├── openai_model.py  # ChatGPT (GPT-4o)
│   ├── anthropic_model.py # Claude
│   ├── google_model.py  # Gemini
│   └── xai_model.py     # Grok
├── engine/
│   ├── __init__.py
│   ├── discussion.py    # Discussion engine
│   ├── consensus.py     # Consensus generator
│   └── wargame_engine.py # Wargame engine
├── utils/
│   ├── __init__.py
│   └── formatting.py    # Output formatting
├── .streamlit/
│   └── secrets.toml.example # Streamlit secrets template
├── requirements.txt
├── .env.example
└── README.md
```

---

## API Integration & Costs

### Models Used

| AI | SDK | Default Model | Available Variants |
|----|-----|---------------|-------------------|
| ChatGPT | `openai` | gpt-4o | GPT-4o, GPT-4o Mini, GPT-4 Turbo, o1, o3-mini |
| Claude | `anthropic` | claude-sonnet-4-20250514 | Opus 4, Sonnet 4, Sonnet 3.5, Haiku 3.5 |
| Gemini | `google-generativeai` | gemini-2.0-flash | 2.0 Flash, 1.5 Pro, 1.5 Flash |
| Grok | `openai` (compatible) | grok-3-beta | Grok 3, Grok 2 |

**Note**: Model variants can be selected in the sidebar under "Model Version" section.

### Cost Estimates

| Scenario | Estimated Cost |
|----------|----------------|
| Roundtable discussion (2 rounds) | ~$0.05-0.10 |
| Wargame (5 rounds) | ~$0.15-0.25 |
| Wargame (10 rounds) | ~$0.30-0.50 |
| Gray zone + War (5+10 rounds) | ~$0.50-0.80 |

---

## Notes

- Requires API keys for at least 2 AI models
- ChatGPT may refuse sensitive role-playing (e.g., playing China's attacker role)
- **Wargame results are for entertainment and research only, not actual military predictions**
- Recommend Python 3.10+ for best compatibility

---

## License

MIT
