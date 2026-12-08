def linear_search(items, code, target):
    code = code.strip().upper()
    for item in items:
        if target == "Room" and item.room_code == code:
            return item
        if target == "Event" and item.event_code == code:
            return item
        if target == "Organiser" and item.organiser_id == code:
            return item
    return None


def sort_value(item, field):
    if field == "attendees":
        return item.expected_attendees
    if field == "duration":
        return item.duration_hours
    return item.capacity


def merge_sort(items, field):
    if len(items) <= 1:
        return items[:]
    middle = len(items) // 2
    left = merge_sort(items[:middle], field)
    right = merge_sort(items[middle:], field)
    result = []
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        if sort_value(left[i], field) <= sort_value(right[j], field):
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result
