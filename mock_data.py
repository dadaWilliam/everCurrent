PROJECT = {
    "name": "RoverBot v2",
    "phase": "prototype",  # design | prototype | validation | production
}

SLACK_THREADS = [
    {
        "channel": "#supply-chain",
        "thread_id": "t001",
        "messages": [
            {
                "author": "sarah_scm", "role": "SCM",
                "text": "🚨 Just heard from STMicro — STM32H7 MCU has 18-week lead time. We ordered 50 but they can only commit to 20 by end of month. This blocks PCB assembly for EVT.",
                "reactions": ["🚨", "😱", "❗"],
                "mentions": ["@mike_ee", "@lisa_pm"],
            },
            {
                "author": "mike_ee", "role": "EE",
                "text": "That's a problem. STM32H7 is central to motor control. Can we look at STM32F7 as a drop-in? Lower spec but might work for EVT.",
                "reactions": ["👍"],
                "mentions": [],
            },
            {
                "author": "sarah_scm", "role": "SCM",
                "text": "F7 is available same day. But @mike_ee you'd need to validate firmware compatibility. Also 15% cheaper.",
                "reactions": ["💡"],
                "mentions": ["@mike_ee"],
            },
            {
                "author": "alex_em", "role": "EM",
                "text": "We can't slip EVT for this. Mike, assess F7 compatibility by EOD tomorrow. Sarah, hold 50 F7 units.",
                "reactions": ["✅", "👍"],
                "mentions": ["@mike_ee", "@sarah_scm"],
            },
        ],
    },
    {
        "channel": "#ee-hardware",
        "thread_id": "t002",
        "messages": [
            {
                "author": "mike_ee", "role": "EE",
                "text": "Posting PCB rev3 for review. Rerouted power rails after thermal analysis, added bulk caps near MCU, adjusted motor driver placement per Tom's chassis update. Gerbers in Drive.",
                "reactions": ["👀"],
                "mentions": [],
            },
            {
                "author": "priya_ee", "role": "EE",
                "text": "Two issues: (1) J4 connector only 0.3mm from edge — snap risk during assembly. (2) R22 footprint looks 0402 but BOM says 0603. Which is right?",
                "reactions": ["❗"],
                "mentions": ["@mike_ee"],
            },
            {
                "author": "mike_ee", "role": "EE",
                "text": "Good catches! Moving J4 2mm inward. R22 — BOM is wrong, it's 0402. Posting rev3.1 tomorrow morning.",
                "reactions": ["✅"],
                "mentions": [],
            },
        ],
    },
    {
        "channel": "#mech-design",
        "thread_id": "t003",
        "messages": [
            {
                "author": "tom_me", "role": "ME",
                "text": "Thermal sim on motor driver enclosure: at 85°C ambient + full load, junction temp hits 127°C. That's above our 125°C rating. Need better airflow or a heatsink.",
                "reactions": ["🔥", "😬"],
                "mentions": ["@mike_ee"],
            },
            {
                "author": "mike_ee", "role": "EE",
                "text": "Can we add a cutout for passive airflow? Or I can look at a different motor driver that runs cooler.",
                "reactions": [],
                "mentions": [],
            },
            {
                "author": "tom_me", "role": "ME",
                "text": "Cutout adds IP rating risk. Prototyping a heatsink clip that attaches to existing mounting holes — no PCB changes needed. Should have something by Thursday.",
                "reactions": ["💡", "👍"],
                "mentions": [],
            },
        ],
    },
    {
        "channel": "#project-general",
        "thread_id": "t004",
        "messages": [
            {
                "author": "lisa_pm", "role": "PM",
                "text": "EVT build target is Feb 15. Critical path: PCB fab (2 wks) → assembly (1 wk) → bring-up (1 wk). PCB freeze is this Friday Jan 19 — any slip directly delays EVT.",
                "reactions": ["📅"],
                "mentions": [],
            },
            {
                "author": "alex_em", "role": "EM",
                "text": "PCB freeze is at risk given rev3.1 changes and MCU substitution. Mike, can we still hit Friday?",
                "reactions": [],
                "mentions": ["@mike_ee"],
            },
            {
                "author": "mike_ee", "role": "EE",
                "text": "Rev3.1 changes are minor — done tonight. MCU assessment done tomorrow. Friday freeze is still OK assuming F7 checks out.",
                "reactions": ["✅", "🙏"],
                "mentions": [],
            },
        ],
    },
    {
        "channel": "#supply-chain",
        "thread_id": "t005",
        "messages": [
            {
                "author": "sarah_scm", "role": "SCM",
                "text": "BOM cost review: current EVT BOM is $847/unit, MP target is $650. Biggest wins: motors ($120→$80 with volume), battery ($95→$70 with preferred supplier), connectors ($45→$30 with standardization).",
                "reactions": ["💰"],
                "mentions": ["@lisa_pm", "@alex_em"],
            },
            {
                "author": "lisa_pm", "role": "PM",
                "text": "Motor reduction — what's the MOQ for the $80 pricing? And can we dual-source the battery before MP?",
                "reactions": [],
                "mentions": ["@sarah_scm"],
            },
            {
                "author": "sarah_scm", "role": "SCM",
                "text": "MOQ is 500 units for $80 motors. Battery dual-source: found CATL but needs 8-week qualification. Recommend starting now so we're ready for MP.",
                "reactions": ["👍"],
                "mentions": [],
            },
        ],
    },
    {
        "channel": "#mech-design",
        "thread_id": "t006",
        "messages": [
            {
                "author": "tom_me", "role": "ME",
                "text": "Chassis rev2 fit check done. All PCB standoffs align, cable routing clear. One issue: battery tray has only 0.5mm gap from bottom frame, tolerance is ±0.3mm — worst case means contact. Proposing a 0.2mm shim.",
                "reactions": ["⚠️"],
                "mentions": ["@sarah_scm"],
            },
            {
                "author": "sarah_scm", "role": "SCM",
                "text": "Shim adds $0.50/unit, sourced locally. Adjusting tray position means new tooling — 3-week lead and $2k. Go with the shim.",
                "reactions": ["✅"],
                "mentions": [],
            },
            {
                "author": "tom_me", "role": "ME",
                "text": "Agreed. Going with shim. Updating drawings and BOM today.",
                "reactions": ["✅"],
                "mentions": [],
            },
        ],
    },
]
