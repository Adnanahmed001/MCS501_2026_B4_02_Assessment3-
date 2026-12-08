from models import Event, Organiser, Room
from scheduler import Schedule


def create_sample_schedule():
    schedule = Schedule()
    schedule.add_organiser(Organiser("Ava Thompson", "O2001"))
    schedule.add_organiser(Organiser("Noah Patel", "O2002"))
    schedule.add_organiser(Organiser("Mia Nguyen", "O2003"))
    schedule.add_room(Room("B1.201", "B1", 60,
                           ["projector", "accessible"], "Regular"))
    schedule.add_room(Room("B1.310", "B1", 28,
                           ["lab", "projector"], "Block"))
    schedule.add_room(Room("C2.105", "C2", 120,
                           ["projector", "stage", "accessible"], "Regular"))
    schedule.add_event(Event("EV101", "Welcome Briefing", "O2001", 80,
                             ["projector"], 2, "Regular", []))
    schedule.add_event(Event("EV102", "Robotics Lab Intro", "O2001", 25,
                             ["lab", "projector"], 3, "Block", []))
    schedule.add_event(Event("EV103", "Robotics Showcase", "O2001", 100,
                             ["projector", "stage"], 2, "Regular", ["EV102"]))
    schedule.add_event(Event("EV201", "Entrepreneurship 101", "O2002", 50,
                             ["projector"], 1, "Regular", []))
    return schedule
