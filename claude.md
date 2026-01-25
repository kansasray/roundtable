# Claude Code Session - Project Status

## Project: AI Roundtable Discussion System

### Last Updated: 2026-01-26

---

## Recent Changes

### Landing Zone Strategy - Optional Checkbox (2026-01-26)

**Change Description:**
Converted the Landing Zone Strategy selection from a required dropdown to an optional checkbox + dropdown combination.

**Files Modified:**
- `app.py` - Added checkbox to enable/disable landing zone selection
- `engine/wargame_engine.py` - Added "undecided" landing zone configuration
- `README.md` - Updated documentation

**Behavior:**
- **Unchecked (Default)**: Landing operation has not been launched yet
  - Uses "undecided" landing zone configuration
  - Balanced missile distribution (no concentrated attack)
  - No supply line cuts
  - Lower territory loss rate (0.5x)
  - Landing zone will be determined by battle development

- **Checked**: User can pre-select a specific landing zone
  - North, Central, South, or Multi-point landing
  - Immediate concentrated effects

**New Landing Zone Configuration:**
```python
"undecided": {
    "name": "登陸作戰尚未發動",
    "description": "解放軍尚未發動登陸作戰，登陸地點視戰局發展決定",
    "emoji": "⏳",
    "missile_distribution": {
        "north": 0.30,
        "central": 0.25,
        "south": 0.30,
        "east": 0.15,
    },
    "supply_cut": {
        "north": 1.0,
        "central": 1.0,
        "south": 1.0,
        "east": 1.0,
    },
    "territory_loss_rate": 0.5,
}
```

---

## Project Structure

```
roundtable/
├── app.py               # Streamlit web app
├── main.py              # Roundtable CLI entry point
├── wargame.py           # Wargame CLI entry point
├── config.py            # Configuration (API keys, models)
├── models/              # AI model implementations
├── engine/              # Discussion and wargame engines
├── utils/               # Output formatting
├── .streamlit/          # Streamlit configuration
├── README.md            # Project documentation
└── claude.md            # This file - session status
```

---

## Key Features

1. **AI Roundtable Discussion** - Multiple AI models discuss questions
2. **Taiwan Strait Wargame** - Turn-based military simulation
   - Gray zone phase support
   - Landing zone strategies (now optional)
   - Civilian casualty tracking by region
   - Supply simulation
   - Special operations events
   - Nuclear threat assessment

---

## TODO / Future Improvements

- [ ] Dynamic landing zone selection by AI during simulation
- [ ] More granular special operations timing
- [ ] Enhanced refugee/humanitarian tracking

---

## Commands Reference

```bash
# Roundtable
python main.py "Your question"

# Wargame with optional landing zone
python wargame.py --rounds 5  # No landing zone = undecided

# Wargame with specific landing zone
python wargame.py --landing-zone central --rounds 10

# Full simulation
python wargame.py --gray-zone --gray-zone-rounds 3 --rounds 10 --verbose

# Streamlit app
streamlit run app.py
```
