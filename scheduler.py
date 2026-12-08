from algorithms import linear_search
from errors import ConflictError, ValidationError
from models import DAYS


class Schedule:
    def __init__(self):
        self.rooms = []
        self.events = []
        self.organisers = []
        self.bookings = {}
        self.placements = {}

    def add_organiser(self, organiser):
        if linear_search(self.organisers, organiser.organiser_id, "Organiser"):
            raise ValidationError("Organiser ID already exists.")
        self.organisers.append(organiser)

    def add_room(self, room):
        if linear_search(self.rooms, room.room_code, "Room"):
            raise ValidationError("Room code already exists.")
        self.rooms.append(room)

    def add_event(self, event):
        if linear_search(self.events, event.event_code, "Event"):
            raise ValidationError("Event code already exists.")
        if not linear_search(self.organisers, event.organiser_id, "Organiser"):
            raise ValidationError("Register the organiser first.")
        for code in event.dependencies:
            if linear_search(self.events, code, "Event") is None:
                raise ValidationError("Create the dependency template first: "
                                      + code)
        self.events.append(event)

    def block_count(self, organiser_id):
        count = 0
        for event in self.events:
            if (event.organiser_id == organiser_id and event.mode == "Block"
                    and event.event_code in self.placements):
                count += 1
        return count

    def check_dependencies(self, event, day, start, path):
        if event.event_code in path:
            raise ConflictError("Dependency cycle: " + event.event_code)
        path = path + [event.event_code]
        for code in event.dependencies:
            dependency = linear_search(self.events, code, "Event")
            if dependency is None:
                raise ConflictError("Unknown dependency: " + code)
            if code in path:
                raise ConflictError("Dependency cycle: " + code)
            if code not in self.placements:
                raise ConflictError("Schedule dependency first: " + code)
            booking = self.placements[code]
            earlier_day = DAYS.index(booking["day"]) < DAYS.index(day)
            same_day = booking["day"] == day
            end = booking["start"] + dependency.duration_hours
            finishes_before = end <= start
            if not earlier_day and not (same_day and finishes_before):
                raise ConflictError("Dependency must finish earlier: " + code)
            self.check_dependencies(dependency, booking["day"],
                                    booking["start"], path)

    def check_booking(self, event_code, room_code, day, start):
        event = linear_search(self.events, event_code, "Event")
        room = linear_search(self.rooms, room_code, "Room")
        if event is None or room is None:
            raise ValidationError("Event or room code not found.")
        if day not in DAYS or type(start) != int:
            raise ValidationError("Use Mon-Fri and a whole-hour start slot.")
        if start < 9 or start + event.duration_hours > 18:
            raise ConflictError("Booking must fit between 09:00 and 18:00.")
        if event.event_code in self.placements:
            raise ConflictError("Event is already scheduled this week.")
        organiser = linear_search(self.organisers, event.organiser_id,
                                  "Organiser")
        if event.event_code in organiser.record:
            raise ConflictError(
                "This event already has a record for this week.")
        if room.mode != event.mode:
            raise ConflictError("Room and event modes do not match.")
        if room.capacity < event.expected_attendees:
            raise ConflictError("Room capacity is too small.")
        for feature in event.required_features:
            if feature not in room.features:
                raise ConflictError("Room is missing feature: " + feature)
        if event.mode == "Block":
            if (start - 9) % 3 != 0:
                raise ConflictError(
                    "Block events must start at 09:00, 12:00 or 15:00.")
            if self.block_count(event.organiser_id) >= 2:
                raise ConflictError(
                    "Organiser has reached the weekly Block limit (2).")
        self.check_dependencies(event, day, start, [])
        for slot in range(start, start + event.duration_hours):
            if slot not in room.available_slots[day]:
                raise ConflictError(
                    "Room is unavailable for all required slots.")
            if (day, room.room_code, slot) in self.bookings:
                raise ConflictError("Room clash at " + str(slot) + ":00.")
        return event, room

    def candidate_rooms(self, event_code, day, start):
        candidates = []
        for room in self.rooms:
            try:
                self.check_booking(event_code, room.room_code, day, start)
                candidates.append(room)
            except (ValidationError, ConflictError):
                continue
        return candidates

    def book(self, event_code, room_code, day, start):
        event, room = self.check_booking(event_code, room_code, day, start)
        for slot in range(start, start + event.duration_hours):
            self.bookings[(day, room.room_code, slot)] = event.event_code
        self.placements[event.event_code] = {
            "day": day, "start": start, "room": room.room_code}
        organiser = linear_search(self.organisers, event.organiser_id,
                                  "Organiser")
        organiser.events_scheduled.append(event.event_code)
        organiser.record[event.event_code] = "scheduled"

    def update_status(self, event_code, status):
        event = linear_search(self.events, event_code, "Event")
        if event is None or event.event_code not in self.placements:
            raise ValidationError(
                "Choose an event currently on the timetable.")
        if status not in ["completed", "cancelled"]:
            raise ValidationError("Status must be completed or cancelled.")
        organiser = linear_search(self.organisers, event.organiser_id,
                                  "Organiser")
        if organiser.record[event.event_code] != "scheduled":
            raise ValidationError("This event already has a final status.")
        if status == "cancelled":
            for other in self.events:
                if (other.event_code in self.placements
                        and event.event_code in other.dependencies):
                    raise ConflictError("Cancel the dependent event first: "
                                        + other.event_code)
        organiser.record[event.event_code] = status
        if status == "cancelled":
            booking = self.placements[event.event_code]
            for slot in range(booking["start"],
                              booking["start"] + event.duration_hours):
                del self.bookings[(booking["day"], booking["room"], slot)]
            del self.placements[event.event_code]
            organiser.events_scheduled.remove(event.event_code)

    def view_timetable(self):
        print("\nWeekly timetable (Mon-Fri, 09:00-18:00)")
        if not self.placements:
            print("No events scheduled.")
        for day in DAYS:
            for hour in range(9, 18):
                for code in self.placements:
                    booking = self.placements[code]
                    if booking["day"] == day and booking["start"] == hour:
                        event = linear_search(self.events, code, "Event")
                        end = hour + event.duration_hours
                        print(f"{day} {hour:02}:00-{end:02}:00  "
                              f"{booking['room']}  {code}  {event.name}")
