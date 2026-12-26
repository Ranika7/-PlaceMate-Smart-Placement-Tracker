"""Made-up sample data shown to visitors in demo mode."""

from datetime import date, timedelta

from database import db


def seed_demo_data():
    def day(offset):
        return str(date.today() + timedelta(days=offset))

    for company, role, status, applied, deadline in [
        ("Acme Labs", "Software Intern", "Interview", -20, 3),
        ("Globex", "Data Analyst Intern", "Assessment", -10, 7),
        ("Initech", "Python Developer Intern", "Applied", -4, 14),
        ("Umbrella Tech", "SDE Intern", "Rejected", -30, -12),
    ]:
        db.add_application(company, role, "Remote", "Internship",
                           day(applied), day(deadline), "", "", status)

    db.add_interview(1, "Technical Round", day(2), "11:00", "Online",
                     "Scheduled", "Revise DBMS and OOP")
    db.add_reminder(2, day(5), "Follow-up", "Finish the online assessment")
    db.add_preparation_topic("DSA", "Binary Trees", "High", "Pending", "")
