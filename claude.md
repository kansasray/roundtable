# Claude Code Session - Development Progress

## Project: AI Roundtable Discussion System

### Last Updated: 2026-01-26

---

## Git Commit History

| Commit | Description |
|--------|-------------|
| `d2ab2c9` | Make landing zone strategy optional with checkbox control |
| `bd81046` | Update README with landing zone comparison and eastern analysis |
| `89406d5` | Update README with new features documentation |
| `ff1b910` | Add special operations events (eastern infiltration, cyber warfare, decapitation strikes) |
| `0d1f1a6` | Add landing zone strategy selection (north, central, south, multi) |
| `7289223` | Fix: use st.secrets[] instead of st.secrets.get() |
| `e4cc169` | Initial commit: AI Roundtable Discussion & Wargame Simulation |

---

## Current Features

### 1. AI Roundtable Discussion
- Multi-AI participation: ChatGPT (GPT-4o), Claude, Gemini, Grok
- Multi-round discussion with cross-AI visibility
- Automatic consensus generation
- Parallel API requests for efficiency
- Flexible AI and round configuration

### 2. Taiwan Strait Wargame Simulation

#### Core Mechanics
- Turn-based military simulation
- Multi-party role-playing (China, Taiwan, USA, Referee)
- Axis vs Allied Powers confrontation

#### Phases
- **Gray Zone Phase**: Pre-war coast guard conflicts, cyber attacks, military exercises
- **War Phase**: Full military engagement

#### Landing Zone Strategy (Optional - Checkbox)
| Option | Emoji | Description | Territory Loss Rate |
|--------|-------|-------------|---------------------|
| Undecided | ⏳ | Landing not yet launched | 0.5x |
| North | 🎯 | Assault on Taipei via Taoyuan/New Taipei | 1.2x |
| Central | ✂️ | Cut north-south supply lines via Taichung | 1.0x |
| South | ⚓ | Capture Kaohsiung naval base | 0.9x |
| Multi-point | 🔱 | Dispersed attack on all fronts | 1.3x |

#### Civilian Casualty Tracking
- **Regional tracking**: North (10.5M), Central (5.5M), South (6.3M), East (1.2M)
- **Direct casualties**: Missile attacks, shelling, air raids
- **Indirect casualties**: Starvation, dehydration, medical shortage, infrastructure collapse

#### Supply Simulation
- Food (Taiwan imports 70%)
- Water (depends on electricity for pumping)
- Medical supplies (2.35M chronic patients)
- Power status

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
├── app.py                    # Streamlit web app (main UI)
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
│   └── wargame_engine.py     # Wargame engine (1700+ lines)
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

## Recent Changes (2026-01-26)

### Landing Zone Strategy - Optional Checkbox

**Change**: Converted landing zone from required dropdown to optional checkbox.

**UI Behavior**:
- ☐ **Unchecked (Default)**: 登陸作戰尚未發動
  - Balanced missile distribution
  - No supply line cuts (all 1.0x)
  - Lower territory loss rate (0.5x)
  - Landing zone determined by battle development

- ☑ **Checked**: 預設登陸地點
  - User selects specific landing zone
  - Immediate concentrated effects

**Code Changes**:
```python
# app.py - New checkbox
enable_landing_zone = st.checkbox(
    "Pre-determined Landing Zone (預設登陸地點)",
    value=False,
    help="Enable to pre-select a landing zone. If disabled, landing zone will be determined dynamically based on battle development.",
)

# wargame_engine.py - New "undecided" configuration
"undecided": {
    "name": "登陸作戰尚未發動",
    "description": "解放軍尚未發動登陸作戰，登陸地點視戰局發展決定",
    "emoji": "⏳",
    "missile_distribution": {"north": 0.30, "central": 0.25, "south": 0.30, "east": 0.15},
    "supply_cut": {"north": 1.0, "central": 1.0, "south": 1.0, "east": 1.0},
    "territory_loss_rate": 0.5,
}
```

---

## Faction Setup

### Axis Powers
| Country | Role |
|---------|------|
| China | Main attacker - PLA unification operation |
| Russia | Far East support - Nuclear deterrence, NATO distraction |
| North Korea | Missile threat - Distracts US forces, threatens Japan |
| Belarus | Intelligence support - Diplomatic coordination |
| Iran | Middle East distraction - Drone supply |

### Allied Forces
| Country | Role |
|---------|------|
| Taiwan | Defender - ROC Armed Forces |
| USA | Allied Commander - Indo-Pacific Command |
| Japan | Regional logistics - JSDF, faces NK threat |
| Australia | Submarine ops - Special forces support |
| UK | Carrier support - Royal Navy long-range |
| Philippines | Base support - South China Sea monitoring |
| New Zealand | Logistics - Humanitarian assistance |

---

## API Integration

| AI | SDK | Model |
|----|-----|-------|
| ChatGPT | `openai` | gpt-4o |
| Claude | `anthropic` | claude-sonnet-4-20250514 |
| Gemini | `google-generativeai` | gemini-2.0-flash |
| Grok | `openai` (compatible) | grok-3-beta |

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

- [ ] Dynamic landing zone selection by AI during simulation (based on battle development)
- [ ] More granular special operations timing
- [ ] Enhanced refugee/humanitarian tracking
- [ ] Multi-language support for prompts
- [ ] Save/load simulation state
- [ ] Export simulation results to PDF/JSON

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
- Wargame results are for entertainment/research only, not military predictions
- Recommend Python 3.10+
