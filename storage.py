from algorithms import linear_search
from errors import ValidationError
from models import DAYS, Event, Organiser, Room
from scheduler import Schedule


def save_schedule(schedule, filename):
    lines = ["EventFlow,1\n"]
    for organiser in schedule.organisers:
        lines.append("O," + organiser.organiser_id + ","
                     + organiser.name + "\n")
    for room in schedule.rooms:
        lines.append(f"R,{room.room_code},{room.building},{room.capacity},"
                     f"{';'.join(room.features)},{room.mode}\n")
        for day in DAYS:
            slots = []
            for slot in room.available_slots[day]:
                slots.append(str(slot))
            lines.append(f"A,{room.room_code},{day},{';'.join(slots)}\n")
    for event in schedule.events:
        lines.append(f"E,{event.event_code},{event.name},{event.organiser_id},"
                     f"{event.expected_attendees},"
                     f"{';'.join(event.required_features)},"
                     f"{event.duration_hours},{event.mode},"
                     f"{';'.join(event.dependencies)}\n")
    # Save chronologically so dependency bookings load before dependent events.
    for day in DAYS:
        for hour in range(9, 18):
            for code in schedule.placements:
                booking = schedule.placements[code]
                if booking["day"] == day and booking["start"] == hour:
                    lines.append(f"B,{code},{booking['room']},{day},{hour}\n")
    for organiser in schedule.organisers:
        for code in organiser.record:
            lines.append(f"S,{code},{organiser.record[code]}\n")
    file = open(filename, "w", encoding="utf-8")
    try:
        file.writelines(lines)
    finally:
        file.close()


def split_list(value):
    if not value:
        return []
    return value.split(";")


def load_schedule(filename):
    file = open(filename, "r", encoding="utf-8")
    try:
        lines = file.readlines()
    finally:
        file.close()
    if not lines or lines[0].strip() != "EventFlow,1":
        raise ValidationError("Not an EventFlow version 1 CSV file.")
    restored = Schedule()
    rows = []
    sizes = {"O": 3, "R": 6, "A": 4, "E": 9, "B": 5, "S": 3}
    for line in lines[1:]:
        row = line.rstrip("\n\r").split(",")
        if row[0] not in sizes or len(row) != sizes[row[0]]:
            raise ValidationError("Invalid CSV row: " + line.strip())
        rows.append(row)
    # Rebuild in stages. The active schedule is only replaced after success.
    for row in rows:
        if row[0] == "O":
            restored.add_organiser(Organiser(row[2], row[1]))
    for row in rows:
        if row[0] == "R":
            restored.add_room(Room(row[1], row[2], int(row[3]),
                                   split_list(row[4]), row[5]))
    seen_availability = []
    for row in rows:
        if row[0] == "A":
            room = linear_search(restored.rooms, row[1], "Room")
            key = (row[1], row[2])
            if (room is None or row[2] not in DAYS
                    or key in seen_availability):
                raise ValidationError(
                    "Invalid or duplicate room availability.")
            slots = []
            for value in split_list(row[3]):
                slot = int(value)
                if slot < 9 or slot > 17 or slot in slots:
                    raise ValidationError("Invalid availability slot.")
                slots.append(slot)
            room.available_slots[row[2]] = slots
            seen_availability.append(key)
    if len(seen_availability) != len(restored.rooms) * len(DAYS):
        raise ValidationError("Missing room availability rows.")
    for row in rows:
        if row[0] == "E":
            restored.add_event(Event(row[1], row[2], row[3], int(row[4]),
                                     split_list(row[5]), int(row[6]), row[7],
                                     split_list(row[8])))
    for event in restored.events:
        for code in event.dependencies:
            if linear_search(restored.events, code, "Event") is None:
                raise ValidationError(
                    "Unknown dependency in saved data: " + code)
    for row in rows:
        if row[0] == "B":
            restored.book(row[1], row[2], row[3], int(row[4]))
    seen_status = []
    for row in rows:
        if row[0] == "S":
            event = linear_search(restored.events, row[1], "Event")
            if event is None or row[1] in seen_status:
                raise ValidationError("Unknown or duplicate event status.")
            if row[2] not in ["scheduled", "completed", "cancelled"]:
                raise ValidationError("Invalid event status.")
            organiser = linear_search(restored.organisers,
                                      event.organiser_id, "Organiser")
            booked = event.event_code in restored.placements
            if (row[2] == "cancelled" and booked
                    or row[2] != "cancelled" and not booked):
                raise ValidationError("Status does not match the timetable.")
            organiser.record[event.event_code] = row[2]
            seen_status.append(row[1])
    for code in restored.placements:
        if code not in seen_status:
            raise ValidationError("Missing event status.")
    return restored
