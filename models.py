from errors import ValidationError

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]


def clean_text(value):
    value = value.strip()
    if (not value or "," in value or ";" in value
            or "\n" in value or "\r" in value):
        raise ValidationError(
            "Enter text without commas, semicolons or new lines.")
    return value


def positive_number(value):
    if type(value) != int or value <= 0:
        raise ValidationError("Enter a positive whole number.")
    return value


def clean_list(values, codes=False):
    result = []
    for value in values:
        value = clean_text(value)
        if codes:
            value = value.upper()
        else:
            value = value.lower()
        if value not in result:
            result.append(value)
    return result


def check_mode(mode):
    mode = mode.strip().title()
    if mode not in ["Regular", "Block"]:
        raise ValidationError("Mode must be Regular or Block.")
    return mode


class Room:
    def __init__(self, room_code, building, capacity, features, mode):
        self.room_code = clean_text(room_code).upper()
        self.building = clean_text(building).upper()
        self.capacity = positive_number(capacity)
        self.features = clean_list(features)
        self.mode = check_mode(mode)
        self.available_slots = {}
        for day in DAYS:
            self.available_slots[day] = list(range(9, 18))


class Event:
    def __init__(self, event_code, name, organiser_id, expected_attendees,
                 required_features, duration_hours, mode, dependencies):
        self.event_code = clean_text(event_code).upper()
        self.name = clean_text(name)
        self.organiser_id = clean_text(organiser_id).upper()
        self.expected_attendees = positive_number(expected_attendees)
        self.required_features = clean_list(required_features)
        self.duration_hours = positive_number(duration_hours)
        self.mode = check_mode(mode)
        self.dependencies = clean_list(dependencies, True)
        if self.duration_hours > 9:
            raise ValidationError("An event must fit between 09:00 and 18:00.")
        if self.mode == "Block" and self.duration_hours % 3 != 0:
            raise ValidationError("Block duration must be a multiple of 3.")
        if self.event_code in self.dependencies:
            raise ValidationError("An event cannot depend on itself.")


class Organiser:
    def __init__(self, name, organiser_id):
        self.name = clean_text(name)
        self.organiser_id = clean_text(organiser_id).upper()
        self.events_scheduled = []
        self.record = {}
