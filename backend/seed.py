#!/usr/bin/env python3
"""
MarketPulse seed script.
Usage: python seed.py
Creates demo user, competitors, signals, battlecards, and a weekly brief.
"""
import sys
import os
import json
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(__file__))

from database import SessionLocal, Base, engine
import models  # noqa — register all models
from models.user import User
from models.competitor import Competitor
from models.monitor_target import MonitorTarget
from models.signal import Signal
from models.battlecard import Battlecard
from models.brief import Brief
from passlib.context import CryptContext

Base.metadata.create_all(bind=engine)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def seed():
    db = SessionLocal()

    # Load seed data
    seed_path = os.path.join(os.path.dirname(__file__), "sample_data", "seed_competitors.json")
    with open(seed_path) as f:
        data = json.load(f)

    demo = data["demo_user"]

    # Check if already seeded
    existing = db.query(User).filter(User.email == demo["email"]).first()
    if existing:
        print(f"Demo user {demo['email']} already exists. Skipping seed.")
        db.close()
        return

    # Create user
    user = User(
        email=demo["email"],
        hashed_password=pwd_context.hash(demo["password"]),
        full_name=demo["full_name"],
        company_name=demo["company_name"],
        own_positioning=demo["own_positioning"],
        target_market=demo["target_market"],
        weekly_brief_email=False,
        brief_day="monday",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    print(f"✓ Created user: {user.email}")

    for comp_data in data["competitors"]:
        # Create competitor
        competitor = Competitor(
            user_id=user.id,
            name=comp_data["name"],
            website_url=comp_data["website_url"],
            description=comp_data["description"],
            category=comp_data["category"],
            threat_score=comp_data["threat_score"],
            hq_location=comp_data.get("hq_location"),
            employee_count_estimate=comp_data.get("employee_count_estimate"),
        )
        db.add(competitor)
        db.commit()
        db.refresh(competitor)
        print(f"  ✓ Created competitor: {competitor.name}")

        # Create monitor targets
        for mt_data in comp_data["monitor_targets"]:
            mt = MonitorTarget(
                competitor_id=competitor.id,
                target_type=mt_data["target_type"],
                url=mt_data["url"],
                check_frequency_hours=mt_data["check_frequency_hours"],
                last_checked=datetime.utcnow() - timedelta(hours=2),
            )
            db.add(mt)
        db.commit()
        print(f"    ✓ Created {len(comp_data['monitor_targets'])} monitor targets")

        # Create signals
        for sig_data in comp_data["signals"]:
            days_ago = sig_data.pop("days_ago", 0)
            detected_at = datetime.utcnow() - timedelta(days=days_ago)
            signal = Signal(
                user_id=user.id,
                competitor_id=competitor.id,
                detected_at=detected_at,
                **sig_data,
            )
            db.add(signal)
        db.commit()
        print(f"    ✓ Created {len(comp_data['signals'])} signals")

        # Create battlecard
        bc_data = comp_data["battlecard"]
        battlecard = Battlecard(
            user_id=user.id,
            competitor_id=competitor.id,
            version=1,
            signal_count=len(comp_data["signals"]),
            positioning_statement=bc_data["positioning_statement"],
            their_strengths=json.dumps(bc_data["their_strengths"]),
            their_weaknesses=json.dumps(bc_data["their_weaknesses"]),
            our_advantages=json.dumps(bc_data["our_advantages"]),
            common_objections=json.dumps(bc_data["common_objections"]),
            landmines=json.dumps(bc_data["landmines"]),
            win_themes=json.dumps(bc_data["win_themes"]),
            proof_points=json.dumps(bc_data["proof_points"]),
            when_we_win=bc_data["when_we_win"],
            when_we_lose=bc_data["when_we_lose"],
        )
        db.add(battlecard)
        db.commit()
        print(f"    ✓ Created battlecard")

    # Create a pre-built weekly brief
    all_competitors = db.query(Competitor).filter(Competitor.user_id == user.id).all()
    comp_snapshots = [
        {"name": c.name, "threat_score": c.threat_score, "category": c.category}
        for c in all_competitors
    ]

    brief = Brief(
        user_id=user.id,
        period_start=datetime.utcnow() - timedelta(days=7),
        period_end=datetime.utcnow(),
        signal_count=6,
        executive_summary=(
            "This week marked a significant escalation in competitive pressure, with Nexus CRM making an aggressive "
            "pricing move and FlowDesk revealing its intention to enter the mid-market with fresh Series A capital. "
            "The Nexus price cut to $39/seat represents a direct attack on price-sensitive prospects in our pipeline "
            "and demands an immediate response from the sales team.\n\n"
            "Overall competitive intensity is elevated — two of three tracked competitors made material moves this "
            "week. However, Nexus's improving reviews expose their previous weakness in support, which we can now "
            "less reliably use as a differentiator. The FlowDesk funding is a longer-term signal to watch: they have "
            "capital but not yet the product maturity to compete in our core segment. SimpleOps remains low-priority."
        ),
        key_threats=json.dumps([
            {
                "competitor": "Nexus CRM",
                "threat": "20% price cut to $39/seat directly undercuts our value proposition in price-sensitive deals",
                "urgency": "Immediate — update all active proposals",
                "recommended_response": "Deploy TCO calculator in all proposals; train AEs on total-cost narrative; prepare competitive pricing one-pager"
            },
            {
                "competitor": "FlowDesk",
                "threat": "$8M Series A explicitly targeting mid-market — our core segment — with intent to triple engineering",
                "urgency": "Medium-term — monitor quarterly, flag in 6 months",
                "recommended_response": "Accelerate integration roadmap; establish mid-market case studies before FlowDesk ships enterprise features"
            },
            {
                "competitor": "Nexus CRM",
                "threat": "ML/AI hiring spree suggests AI features shipping within 2 quarters that could close feature gaps",
                "urgency": "High — pre-empt with AI roadmap announcement",
                "recommended_response": "Publish AI roadmap blog post; highlight existing AI automation features in marketing; brief AEs on current capabilities"
            }
        ]),
        opportunities=json.dumps([
            {
                "competitor": "Nexus CRM",
                "weakness": "API rate limits frustrate power users at scale",
                "our_opportunity": "Target Nexus customers who are running into automation limits",
                "how_to_exploit": "Run LinkedIn campaign targeting RevOps roles at companies with 50+ Nexus seats; lead with 'unlimited API' messaging"
            },
            {
                "competitor": "FlowDesk",
                "weakness": "Zero enterprise integrations and no compliance certifications",
                "our_opportunity": "Displace FlowDesk in deals where security review is required",
                "how_to_exploit": "Add SOC 2 badge to all sales materials; create 'Enterprise Readiness Checklist' that FlowDesk cannot pass"
            },
            {
                "competitor": "Nexus CRM",
                "weakness": "Shallow reporting with no custom report builder",
                "our_opportunity": "Target Director of Ops and RevOps buyers who live in reports",
                "how_to_exploit": "Lead generation campaign targeting ops leaders with 'Is Your CRM Hiding Your Data?' angle; offer free reporting audit"
            }
        ]),
        recommended_actions=json.dumps([
            {
                "action": "Update all active proposals to include TCO calculator addressing Nexus price cut",
                "owner": "Sales",
                "deadline": "By end of this week",
                "rationale": "Nexus $39 headline price will come up in every deal — AEs need a ready response"
            },
            {
                "action": "Publish competitive pricing one-pager: 'The Real Cost of Nexus CRM'",
                "owner": "Marketing",
                "deadline": "Within 10 business days",
                "rationale": "Enable sales to rebut Nexus pricing claims with data rather than opinion"
            },
            {
                "action": "Brief AEs on FlowDesk Series A and update competitive talk track",
                "owner": "Sales",
                "deadline": "Next sales all-hands",
                "rationale": "FlowDesk will now appear in more deals as they invest in mid-market sales motion"
            },
            {
                "action": "Publish AI features blog post highlighting existing capabilities vs Nexus roadmap",
                "owner": "Marketing",
                "deadline": "Within 2 weeks",
                "rationale": "Pre-empt Nexus AI launch narrative; establish us as current AI leader"
            },
            {
                "action": "Flag 3 most at-risk accounts in Nexus overlap and schedule executive check-ins",
                "owner": "Sales",
                "deadline": "This week",
                "rationale": "Nexus price cut may trigger re-evaluation in existing accounts; proactive engagement prevents churn risk"
            }
        ]),
        competitor_snapshots=json.dumps(comp_snapshots),
    )
    db.add(brief)
    db.commit()
    print(f"\n✓ Created weekly brief")

    print(f"\n{'='*50}")
    print(f"✅ MarketPulse seed complete!")
    print(f"   Login: {demo['email']} / {demo['password']}")
    print(f"   Competitors: {len(data['competitors'])}")
    print(f"   Signals: {sum(len(c['signals']) for c in data['competitors'])}")
    print(f"   Battlecards: {len(data['competitors'])}")
    print(f"   Weekly brief: 1")
    print(f"{'='*50}\n")

    db.close()


if __name__ == "__main__":
    seed()
