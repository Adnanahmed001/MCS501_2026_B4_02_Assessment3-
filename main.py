from algorithms import linear_search, merge_sort
from errors import ConflictError, ValidationError
from models import DAYS, Event, Organiser, Room
from sample_data import create_sample_schedule
from storage import load_schedule, save_schedule


def read_text(prompt):
    value = input(prompt).strip()
    if not value:
        raise ValidationError("Input cannot be empty.")
    return value


def read_number(prompt):
    value = read_text(prompt)
    try:
        return int(value)
    except ValueError:
        raise ValidationError("Enter a whole number.")


def read_list(prompt):
    value = input(prompt).strip()
    if not value:
        return []
    return value.split(",")


def show_room(room):
    print(f"{room.room_code} - {room.mode} - capacity={room.capacity} - "
          f"features={', '.join(room.features)}")


def show_event(event):
    print(f"{event.event_code} - {event.name} ({event.organiser_id}) - "
          f"{event.duration_hours}h - {event.mode} - "
          f"attendees={event.expected_attendees}")
    print("  Features:", ", ".join(event.required_features) or "none")
    print("  Dependencies:", ", ".join(event.dependencies) or "none")


def show_record(schedule, organiser_id):
    organiser = linear_search(schedule.organisers, organiser_id, "Organiser")
    if organiser is None:
        raise ValidationError("Organiser not found.")
    print(f"\nRecord for {organiser.name} ({organiser.organiser_id})")
    for status in ["completed", "cancelled", "scheduled"]:
        codes = []
        for code in organiser.record:
            if organiser.record[code] == status:
                codes.append(code)
        print(status.title() + ": " + (", ".join(codes) or "none"))
    print("Block events this week:",
          schedule.block_count(organiser.organiser_id))
    return organiser


def register_organiser(schedule):
    name = read_text("Name: ")
    code = read_text("Organiser ID: ")
    organiser = Organiser(name, code)
    schedule.add_organiser(organiser)
    print(f"Organiser profile created: {organiser.name} "
          f"({organiser.organiser_id}).")


def add_room(schedule):
    code = read_text("Room code: ")
    building = read_text("Building: ")
    capacity = read_number("Capacity: ")
    features = read_list("Features (comma-separated, blank for none): ")
    mode = read_text("Mode (Regular/Block): ")
    room = Room(code, building, capacity, features, mode)
    print("Availability defaults to Mon-Fri, 09:00-18:00.")
    if input("Change availability? (y/n): ").strip().lower() == "y":
        for day in DAYS:
            entries = read_list(day + " slots 9-17 (blank = closed): ")
            slots = []
            for entry in entries:
                slot = int(entry.strip())
                if slot < 9 or slot > 17 or slot in slots:
                    raise ValidationError(
                        "Use unique slot numbers from 9 to 17.")
                slots.append(slot)
            room.available_slots[day] = slots
    schedule.add_room(room)
    print("Room added:")
    show_room(room)


def add_event(schedule):
    code = read_text("Event code: ")
    name = read_text("Event name: ")
    organiser_id = read_text("Organiser ID: ")
    attendees = read_number("Expected attendees: ")
    features = read_list("Required features (comma-separated): ")
    duration = read_number("Duration in hours: ")
    mode = read_text("Mode (Regular/Block): ")
    dependencies = read_list("Dependencies (event codes, blank for none): ")
    event = Event(code, name, organiser_id, attendees, features,
                  duration, mode, dependencies)
    schedule.add_event(event)
    print("Event template created:")
    show_event(event)


def search_items(schedule):
    target = read_text("Search Event or Room: ").title()
    if target not in ["Event", "Room"]:
        raise ValidationError("Choose Event or Room.")
    code = read_text("Code: ")
    items = schedule.events
    if target == "Room":
        items = schedule.rooms
    item = linear_search(items, code, target)
    if item is None:
        print("Code not found.")
    elif target == "Room":
        show_room(item)
    else:
        show_event(item)


def sort_items(schedule):
    target = read_text("Sort Events or Rooms: ").title()
    if target == "Events":
        field = read_text("Sort by attendees or duration: ").lower()
        if field not in ["attendees", "duration"]:
            raise ValidationError("Choose attendees or duration.")
        items = merge_sort(schedule.events, field)
        print("Events sorted by " + field + " (merge sort):")
        for event in items:
            show_event(event)
    elif target == "Rooms":
        print("Rooms sorted by capacity (merge sort):")
        for room in merge_sort(schedule.rooms, "capacity"):
            show_room(room)
    else:
        raise ValidationError("Choose Events or Rooms.")


def plan_week(schedule):
    schedule.view_timetable()
    organiser_id = read_text("Organiser ID: ").upper()
    show_record(schedule, organiser_id)
    codes = read_list("Event codes to schedule (comma-separated): ")
    if not codes:
        raise ValidationError("Choose at least one event.")
    for code in codes:
        try:
            code = code.strip().upper()
            event = linear_search(schedule.events, code, "Event")
            if event is None or event.organiser_id != organiser_id:
                raise ValidationError(
                    "Choose an event belonging to this organiser.")
            show_event(event)
            day = read_text("Weekday (Mon-Fri): ").title()
            start = read_number("Start slot (24-hour whole hour): ")
            candidates = schedule.candidate_rooms(code, day, start)
            print("Candidate rooms:")
            for room in candidates:
                show_room(room)
            if not candidates:
                print("No suitable rooms. "
                      "Enter a room code to see the reason.")
            room_code = read_text("Preferred room: ").upper()
            schedule.check_booking(code, room_code, day, start)
            if read_text("Confirm booking? (y/n): ").lower() != "y":
                print("Booking not confirmed.")
                continue
            schedule.book(code, room_code, day, start)
            end = start + event.duration_hours
            print(f"Assigned: {code} {day} {start:02}:00-{end:02}:00 "
                  f"room {room_code}.")
            print("Block events this week:",
                  schedule.block_count(organiser_id))
        except (ValidationError, ConflictError, ValueError) as error:
            print("Cannot schedule " + code + ": " + str(error))
    schedule.view_timetable()


def organiser_record(schedule):
    organiser_id = read_text("Organiser ID: ").upper()
    organiser = show_record(schedule, organiser_id)
    if input("Update an event status? (y/n): ").strip().lower() == "y":
        code = read_text("Event code: ").upper()
        if code not in organiser.events_scheduled:
            raise ValidationError("Choose this organiser's scheduled event.")
        status = read_text("Status (completed/cancelled): ").lower()
        schedule.update_status(code, status)
        show_record(schedule, organiser_id)


def main():
    schedule = create_sample_schedule()
    print("Sample organisers, rooms and event templates loaded.")
    print("No bookings have been made. Opening hours: Mon-Fri, 09:00-18:00.")
    while True:
        print("\n========== EventFlow - Campus Scheduler ==========")
        print("1. Register Organiser\n2. Add a Room\n3. Add an Event Template")
        print("4. View All Rooms\n5. Search (Event or Room)")
        print("6. Sort (Events or Rooms)\n7. Plan Weekly Schedule")
        print("8. Save Schedule to File\n9. Load Schedule from File")
        print("10. View Organiser Record\n11. Exit")
        try:
            choice = read_text("Enter your choice (1-11): ")
            if choice == "1":
                register_organiser(schedule)
            elif choice == "2":
                add_room(schedule)
            elif choice == "3":
                add_event(schedule)
            elif choice == "4":
                for room in schedule.rooms:
                    show_room(room)
            elif choice == "5":
                search_items(schedule)
            elif choice == "6":
                sort_items(schedule)
            elif choice == "7":
                plan_week(schedule)
            elif choice == "8":
                filename = read_text("CSV filename: ")
                save_schedule(schedule, filename)
                print("Schedule saved to " + filename + ".")
            elif choice == "9":
                filename = read_text("CSV filename: ")
                restored = load_schedule(filename)
                schedule = restored
                print(f"Schedule loaded. {len(schedule.placements)} "
                      "event bookings "
                      f"and {len(schedule.bookings)} hourly slots restored.")
            elif choice == "10":
                organiser_record(schedule)
            elif choice == "11":
                print("Exiting EventFlow. Goodbye!")
                break
            else:
                print("Choose a menu number from 1 to 11.")
        except (ValidationError, ConflictError, ValueError, OSError,
                UnicodeError, RecursionError) as error:
            print("Unable to complete action: " + str(error))
        except (EOFError, KeyboardInterrupt):
            print("\nExiting EventFlow. Goodbye!")
            break


if __name__ == "__main__":
    main()
